"""Alfred launcher for the macOS Grok Build and Cursor editors."""
import json
import os
from pathlib import Path
import shlex
import sqlite3
import subprocess
import sys
from unicodedata import normalize
from urllib.parse import unquote, urlsplit

HOME = Path.home()
APPLICATIONS = (Path("/Applications"), HOME / "Applications")
SUPPORT = HOME / "Library/Application Support"
HISTORY = "history.recentlyOpenedPathsList"
FINDER = '''tell application "Finder"
    if (count of Finder windows) is 0 then return ""
    return POSIX path of (target of front Finder window as alias)
end tell'''
NOTIFY = '''on run argv
    display notification (item 1 of argv) with title "Cursor / Grok Build"
end run'''


class LauncherError(Exception):
    pass


def editor():
    order = ["Grok Build", "Cursor"]
    if os.getenv("preferred_editor") == "Cursor":
        order.reverse()
    for name in order:
        for root in APPLICATIONS:
            app = root / (name + ".app")
            for command in ("grok-build" if name == "Grok Build" else "cursor", "code"):
                binary = app / "Contents/Resources/app/bin" / command
                if binary.is_file() and os.access(binary, os.X_OK):
                    return name, binary
    raise LauncherError("Install Grok Build or Cursor in Applications.")


def local_path(raw):
    if not isinstance(raw, str) or not raw or "\0" in raw:
        return None
    if raw.startswith("file:"):
        uri = urlsplit(raw)
        if uri.netloc not in ("", "localhost"):
            return None
        raw = unquote(uri.path)
    if not raw.startswith("/") or "\0" in raw:
        return None
    return Path(raw)


def entries(directory):
    db = directory / "state.vscdb"
    if db.is_file():
        # Read the live WAL when available. Never create a database or sidecars.
        live = all(Path(str(db) + suffix).is_file() for suffix in ("-wal", "-shm"))
        uri = db.as_uri() + ("?mode=ro" if live else "?mode=ro&immutable=1")
        try:
            con = sqlite3.connect(uri, uri=True, timeout=0.25)
            try:
                row = con.execute("SELECT value FROM ItemTable WHERE key = ?", (HISTORY,)).fetchone()
            finally:
                con.close()
            if row:
                records = json.loads(row[0]).get("entries")
                if isinstance(records, list):
                    return records
        except (sqlite3.Error, ValueError, TypeError, AttributeError):
            pass
    try:
        data = json.loads((directory / "storage.json").read_text(encoding="utf-8"))
        records = data.get(HISTORY, {})
        if isinstance(records, str):
            records = json.loads(records)
        records = records.get("entries", [])
        return records if isinstance(records, list) else []
    except (OSError, ValueError, TypeError, AttributeError):
        return []


def search_text(value):
    return normalize("NFC", value).casefold()


def name_rank(item, query, terms):
    name = search_text(item["title"])
    if name == query:
        return 0
    if name.startswith(query):
        return 1
    if all(term in name for term in terms):
        return 2
    return 3


def recent(query=""):
    name, _ = editor()
    query = search_text(query.strip())
    terms = query.split()
    # Rebranded Grok Build versions use Cursor's global storage.
    stores = ["Cursor"] if name == "Cursor" else ["Grok Build", "Cursor"]
    seen = set()
    items = []
    for store in stores:
        for entry in entries(SUPPORT / store / "User/globalStorage"):
            if not isinstance(entry, dict) or entry.get("remoteAuthority"):
                continue
            workspace = entry.get("workspace")
            raw = entry.get("folderUri") or entry.get("fileUri")
            if not raw and isinstance(workspace, dict):
                raw = workspace.get("configPath")
            try:
                path = local_path(raw)
                if path is None or path in seen or not path.exists():
                    continue
                kind = "Folder" if path.is_dir() else "Workspace" if path.suffix == ".code-workspace" else "File"
            except (ValueError, OSError):
                continue
            seen.add(path)
            title = path.name or "/"
            # Searching the absolute home prefix would match "user" in /Users/.
            label = str(Path("~") / path.relative_to(HOME)) if path.is_relative_to(HOME) else str(path)
            if terms:
                searchable = search_text(label)
                if not all(term in searchable for term in terms):
                    continue
            items.append({"title": title, "subtitle": f"{kind}  ·  {label}", "arg": str(path),
                          "icon": {"type": "fileicon", "path": str(path)},
                          "quicklookurl": str(path)})
    if terms:
        if not items:
            return [{"title": "No matching recent projects or files", "valid": False,
                     "subtitle": "Try another name or path, or clear the search."}]
        items.sort(key=lambda item: name_rank(item, query, terms))
    return items or [{"title": "No recent local projects or files", "valid": False,
                      "subtitle": "Use the file search or open a folder from Finder."}]


def target(raw, allow_finder):
    if not raw and allow_finder:
        result = subprocess.run(["/usr/bin/osascript", "-e", FINDER], capture_output=True, text=True)
        if result.returncode:
            raise LauncherError("Cannot read Finder. Check Automation permissions or enter a full path.")
        raw = result.stdout.removesuffix("\n")
        if not raw:
            raise LauncherError("Open a Finder window or enter a full path.")
    if not raw:
        raise LauncherError("Select a file or folder.")
    if allow_finder:
        # Preserve literal filenames before trying shell-quoted or dragged paths.
        if not os.path.exists(os.path.expanduser(raw)):
            try:
                parts = shlex.split(raw)
                if len(parts) == 1:
                    raw = parts[0]
            except ValueError:
                pass
        if not raw.startswith(("/", "~", "file:")):
            raw = str(HOME / raw)
    path = local_path(os.path.expanduser(raw))
    if path is None or not path.exists():
        raise LauncherError("The selected local file or folder is unavailable.")
    return str(path)


def perform(action, source, raw):
    path = None if source == "new" else target(raw, source == "path")
    if action == "copy":
        subprocess.run(["/usr/bin/pbcopy"], input=path.encode("utf-8"), check=True)
    elif action == "reveal":
        subprocess.run(["/usr/bin/open", "-R", path], check=True)
    else:
        _, command = editor()
        flag = {"ide": "--classic", "agent": "--glass"}[action]
        args = [str(command), flag, path if path is not None else "--new-window"]
        env = os.environ.copy()
        env.pop("VSCODE_IPC_HOOK_CLI", None)
        subprocess.run(args, env=env, check=True, stdout=subprocess.DEVNULL)


def main(args):
    listing = args[0] == "recent"
    try:
        if listing:
            query = args[1] if len(args) > 1 else ""
            print(json.dumps({"items": recent(query)}, ensure_ascii=False))
        else:
            perform(args[0], args[1], args[2] if len(args) > 2 else "")
    except (LauncherError, OSError, subprocess.CalledProcessError, ValueError) as exc:
        message = str(exc) if isinstance(exc, LauncherError) else "Unable to complete this action. Check the path and editor installation."
        if listing:
            print(json.dumps({"items": [{"title": message, "valid": False}]}))
        else:
            print(message, file=sys.stderr)
            subprocess.run(["/usr/bin/osascript", "-e", NOTIFY, message], check=False)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
