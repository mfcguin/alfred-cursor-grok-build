<img src="workflow/icon.png" width="80" height="80" alt="">

# Cursor / Grok Build for Alfred

[简体中文](README.zh-CN.md) · [Download the workflow](https://github.com/mfcguin/alfred-cursor-grok-build/releases/latest/download/Cursor-Grok-Build.alfredworkflow) · [Releases](https://github.com/mfcguin/alfred-cursor-grok-build/releases)

Open a project in the **classic IDE** with **Return**, or hold **Option** to open the **Agent Window**. Search recent projects, find a file anywhere Alfred can search, or open the folder in your front Finder window.

## Install

1. On macOS, make sure you have Alfred with Powerpack, Grok Build or Cursor, and Python 3.9 or later at `/usr/bin/python3`.
2. Download [Cursor-Grok-Build.alfredworkflow](https://github.com/mfcguin/alfred-cursor-grok-build/releases/latest/download/Cursor-Grok-Build.alfredworkflow) and double-click it to import into Alfred.
3. Type `curr` in Alfred, select a recent project and press **Return**.

The workflow uses the editor's bundled CLI. It looks in `/Applications` and `~/Applications` and prefers Grok Build by default. If your preferred editor is missing, it tries the other one. Window selection requires a build that supports `--classic` and `--glass`.

## Keywords

| Type in Alfred | Action |
| --- | --- |
| `cur` | Open a new window. |
| `curr` or `curr api` | Browse recent local folders, workspaces and files, optionally filtering by name or path. |
| `curf README` | Find files and folders using Alfred's file search. |
| `curp` | Open the folder shown in the front Finder window. |
| `curp ~/Projects/My App` | Open a specific path. Relative paths start in your home folder. |

**Search recent items.** Type `curr api client` to find entries containing both words in the displayed path, in any order. Search ignores case and the hidden home directory prefix. Exact names come first, followed by name prefixes, other name matches and parent folder matches. Clear the query to restore recent order.

| Shortcut | Action |
| --- | --- |
| **↩ Return** | Open in the classic IDE. |
| **⌥ Option + ↩** | Open in the Agent Window. |
| **⌘ Command + ↩** | Reveal the selected path in Finder. |
| **⌃ Control + ↩** | Copy the full path to the clipboard. |

The last two shortcuts require a file or folder. To change keywords or the preferred editor, open **Alfred Settings → Workflows → Cursor / Grok Build → Configure Workflow**. If another workflow already uses `cur`, try `curi` for **New window**.

## Local data and permissions

- `curr` reads the recent-items list from the editor's local SQLite database in read-only mode, with a JSON fallback. Some Grok Build versions use Cursor's storage. Missing paths and remote workspaces are skipped.
- `curp` without a path asks Finder for its front folder. If macOS requests Automation permission, you can allow Finder access or supply an explicit path instead.
- The launcher makes no network requests, installs no CLI tools and does not change editor preferences. It passes the selected path to the editor, Finder or clipboard. The editor's own network and history behavior still applies.

## Build and test

From the repository root, run the following commands with Python 3.9+ on macOS. Only the Python standard library is required.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B build.py
```

The tests use temporary files and mock external commands. The build writes `dist/Cursor-Grok-Build.alfredworkflow` and prints its SHA-256 digest. Only [info.plist](workflow/info.plist), [launcher.py](workflow/launcher.py) and [icon.png](workflow/icon.png) go into the package.

Independent community workflow. Unaffiliated with Alfred, Cursor or xAI.
