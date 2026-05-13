# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A single-file personal tool that uploads all PDFs from its own folder to a reMarkable account, then deletes them after confirming upload. The deployable artifact is **"Push to Remarkable.command"** — double-clicking it opens Terminal on macOS and runs the tool.

## Running the tool

Double-click `Push to Remarkable.command` in Finder, or from Terminal:
```bash
bash "Push to Remarkable.command"
```

To test changes during development, run the Python source directly:
```bash
/Library/Frameworks/Python.framework/Versions/3.10/bin/python3 push2remarkable.py
```

## Architecture

The `.command` file is the single distributable artifact. It embeds the entire Python program as a heredoc, writes it to a temp file at runtime, and executes it — passing the `.command` file's own directory as `sys.argv[1]`. This allows the file to be moved anywhere and always operate on PDFs in its current folder.

`push2remarkable.py` is the development copy of the same Python logic. When editing the program, edit both files in sync (or edit `.py` and copy the content back into the heredoc in `.command`).

The device token is stored permanently at `~/.push2remarkable/config.json`. The user token is fetched fresh on every run (expires in ~24h).

## reMarkable API endpoints

- **Auth host**: `https://webapp-prod.cloud.remarkable.engineering`
  - Device registration: `POST /token/json/2/device/new` — one-time setup, returns permanent device token
  - User token: `POST /token/json/2/user/new` — called every run
- **Upload**: `POST https://internal.cloud.remarkable.com/doc/v2/files`
  - Body: raw PDF bytes
  - Headers: `Content-Type: application/pdf`, `rm-meta: base64({"file_name": "..."})`, `rm-source: RoR-Browser`
  - Returns `{"docID": "...", "hash": "..."}`

The one-time code for first-time device registration comes from: `https://my.remarkable.com/device/browser/connect`

> **Note**: The old `my.remarkable.com/token/json/2/device/new` endpoint returns 405. Always use `webapp-prod.cloud.remarkable.engineering`.

## Rebuilding the binary (optional)

`push2remarkable` and `build.sh` are leftovers from an earlier approach using PyInstaller. They are not needed — the `.command` file is the complete tool. If you rebuild anyway:
```bash
bash build.sh
```
Requires Python 3.10 at `/Library/Frameworks/Python.framework/Versions/3.10/bin/`.
