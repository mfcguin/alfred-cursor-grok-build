import json
import os
import plistlib
import shlex
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import build
from workflow import launcher


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.apps = self.home / "Applications"
        self.support = self.home / "Library/Application Support"
        for context in (
            patch.multiple(launcher, HOME=self.home, APPLICATIONS=(self.apps,), SUPPORT=self.support),
            patch.dict(os.environ, HOME=str(self.home), preferred_editor="Grok Build"),
            patch.object(launcher.subprocess, "run"),
        ):
            context.start()
            self.addCleanup(context.stop)
        self.run_command = launcher.subprocess.run
        self.grok = self.install("Grok Build", "grok-build")
        self.folder = self.home / "示例 $(echo test) & ' # %"
        self.folder.mkdir()

    def install(self, name, cli):
        binary = self.apps / (name + ".app") / "Contents/Resources/app/bin" / cli
        binary.parent.mkdir(parents=True)
        binary.touch(mode=0o755)
        return binary

    def test_preference_and_fallback(self):
        cursor = self.install("Cursor", "cursor")
        self.assertEqual(launcher.editor()[1], self.grok)
        with patch.dict(os.environ, preferred_editor="Cursor"):
            self.assertEqual(launcher.editor()[1], cursor)
        self.grok.unlink()
        self.assertEqual(launcher.editor()[1], cursor)
        cursor.unlink()
        with self.assertRaises(launcher.LauncherError):
            launcher.editor()

    def test_history(self):
        store = self.support / "Cursor/User/globalStorage"
        store.mkdir(parents=True)
        file = self.folder / "README.md"
        workspace = self.home / "Example.code-workspace"
        file.touch()
        workspace.touch()
        records = [
            {"folderUri": self.folder.as_uri()},
            {"fileUri": file.as_uri()},
            {"workspace": {"configPath": workspace.as_uri()}},
            {"fileUri": file.as_uri()},
            {"fileUri": (self.home / "missing").as_uri()},
            {"folderUri": "vscode-remote://example/project"},
            {"folderUri": self.folder.as_uri(), "remoteAuthority": "example"},
        ]
        (store / "storage.json").write_text(json.dumps({launcher.HISTORY: {"entries": records}}))
        expected = [str(self.folder), str(file), str(workspace)]
        self.assertEqual([i["arg"] for i in launcher.recent()], expected)
        db = store / "state.vscdb"
        self.assertFalse(db.exists())
        con = sqlite3.connect(db)
        try:
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("CREATE TABLE ItemTable(key TEXT, value TEXT)")
            con.execute("INSERT INTO ItemTable VALUES (?, ?)",
                        (launcher.HISTORY, json.dumps({"entries": records[1:3]})))
            con.commit()
            paths = (db, Path(str(db) + "-wal"))
            before = [p.read_bytes() for p in paths]
            self.assertEqual([i["arg"] for i in launcher.recent()], expected[1:])
            self.assertEqual([p.read_bytes() for p in paths], before)
        finally:
            con.close()
        self.assertEqual([i["arg"] for i in launcher.recent()], expected[1:])

    def test_recent_search(self):
        home = self.home / "Users" / "example"
        names = ["unrelated", "user_portal", "enduser", "user", "user-tools/app"]
        paths = [home / "示例" / name for name in names]
        for path in paths:
            path.mkdir(parents=True)
        history = [{"folderUri": path.as_uri()} for path in paths]

        def titles(query):
            return [item["title"] for item in launcher.recent(query) if "arg" in item]

        with patch.object(launcher, "HOME", home), patch.object(launcher, "entries", return_value=history):
            self.assertEqual(titles("  "), [p.name for p in paths])
            self.assertEqual(titles("UsEr"), ["user", "user_portal", "enduser", "app"])
            self.assertEqual(titles("portal   示例"), ["user_portal"])
            self.assertEqual(titles("示例/user-t"), ["app"])
            self.assertEqual(titles("example"), [])
            self.assertFalse(launcher.recent("absent")[0]["valid"])
            self.assertEqual(launcher.recent("user")[0]["arg"], str(paths[3]))
        self.run_command.assert_not_called()

    def test_finder_and_paths(self):
        self.run_command.return_value.returncode = 0
        self.run_command.return_value.stdout = str(self.folder) + "/\n"
        self.assertEqual(launcher.target("", True), str(self.folder))
        self.run_command.return_value.stdout = "\n"
        with self.assertRaises(launcher.LauncherError):
            launcher.target("", True)
        self.run_command.reset_mock()
        for raw in (shlex.quote(str(self.folder)), self.folder.as_uri(), "~/" + self.folder.name):
            self.assertEqual(launcher.target(raw, True), str(self.folder))
        with self.assertRaises(launcher.LauncherError):
            launcher.perform("ide", "path", str(self.home / "missing"))
        self.run_command.assert_not_called()

    def test_package_and_all_routes(self):
        package = build.build()
        with ZipFile(package) as archive:
            self.assertEqual(archive.namelist(), ["info.plist", "launcher.py", "icon.png"])
            self.assertIsNone(archive.testzip())
            for item in archive.infolist():
                self.assertFalse(item.extra or item.comment)
                self.assertEqual(archive.read(item), (build.SOURCE / item.filename).read_bytes())
            plist = plistlib.loads(archive.read("info.plist"))
        config = {entry["variable"]: entry["config"]["default"]
                  for entry in plist["userconfigurationconfig"]}
        objects = {o["uid"]: o["config"] for o in plist["objects"]}
        recent = next(c for c in objects.values() if c.get("keyword") == "{var:recent_keyword}")
        self.assertFalse(recent["alfredfiltersresults"])
        self.assertEqual(recent["scriptargtype"], 1)
        self.assertTrue(recent["script"].endswith('launcher.py recent "$1"'))
        inputs = {config[objects[key]["keyword"][5:-1]]: links
                  for key, links in plist["connections"].items()}
        self.assertEqual(set(inputs), {"cur", "curr", "curf", "curp"})
        for key, links in inputs.items():
            modifiers = {0, 524288}
            if key != "cur":
                modifiers.update({1048576, 262144})
            self.assertEqual({link["modifiers"] for link in links}, modifiers)
            for link in links:
                with self.subTest(key=key, modifier=link["modifiers"]):
                    self.check_action(key, link, objects)

    def check_action(self, key, link, objects):
        script = objects[link["destinationuid"]]["script"]
        self.assertTrue(script.startswith("exec /usr/bin/python3 -I -B launcher.py "))
        self.assertTrue(script.endswith(' "$1"'))
        raw = "" if key == "cur" else str(self.folder)
        self.run_command.reset_mock()
        self.assertEqual(launcher.main(shlex.split(script)[5:-1] + [raw]), 0)
        modifier = link["modifiers"]
        if modifier == 1048576:
            self.run_command.assert_called_once_with(["/usr/bin/open", "-R", raw], check=True)
        elif modifier == 262144:
            self.run_command.assert_called_once_with(["/usr/bin/pbcopy"], input=raw.encode(), check=True)
        else:
            flag = "--glass" if modifier == 524288 else "--classic"
            self.run_command.assert_called_once()
            self.assertEqual(self.run_command.call_args.args[0], [str(self.grok), flag, raw or "--new-window"])


if __name__ == "__main__":
    unittest.main()
