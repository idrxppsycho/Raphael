#!/usr/bin/env python3
"""
Will Render build this repo?

    python3 tools/check-repo.py                    # the folder this file is in
    python3 tools/check-repo.py ~/Desktop/Raphael  # any copy
    python3 tools/check-repo.py Raphael            # a fresh git clone

Render builds from your GitHub repo, not from your computer. If a file is
missing there, the build stops with one line, such as

    failed to read dockerfile: open Dockerfile: no such file or directory

Only two files must be at the top of the repo for the server to run:
render.yaml and host/app.py. Without host/page.py the page still opens, plain.
requirements.txt is not read at all.

This script checks those files. It also names the common upload mistake (every
file one folder too deep), reads the runtime out of render.yaml, and looks for
a key that must never be in the repo.

Exit code 0 means Render can build it. 1 means something to fix.
Plain Python 3, no packages, no key.
"""

import json
import re
import sys
from pathlib import Path

PASS, FAIL, NOTE = "PASS", "FAIL", "NOTE"
FAILLIST = []
NOTELIST = []

# Without these two, the build stops or nothing starts.
NEEDED = [
    ("render.yaml", "Render reads this to create the service."),
    ("host/app.py", "The server itself."),
]

# The server starts without these. A missing one is a note, not a stop.
SOFT = [
    ("host/page.py", "the page looks plain without it"),
    ("requirements.txt", "Render runs no pip install, so it is not read"),
]

# Good to have, but Render does not read them. A missing one is only a note.
EXTRAS = [
    ("tools/prepare-app.py", "points the app at the server"),
    ("tools/release.py", "starts a new version in one step"),
    ("tools/check-server.py", "checks the live server"),
    ("tests/smoke.py", "tests the server code"),
    ("tests/app.py", "tests the Mac app in a real browser"),
    ("tests/drive.mjs", "drives the browser for tests/app.py"),
    ("packaging/build-macos.sh", "builds the .dmg"),
    ("packaging/build-windows.ps1", "builds the .exe"),
    ("packaging/windows-installer.iss", "the Windows setup file rules"),
    (".github/workflows/build-apps.yml", "builds both apps in the cloud"),
    (".github/workflows/keepalive.yml", "keeps the free server awake"),
    ("README.md", "the instructions"),
    (".gitignore", "keeps build output and keys out of the repo"),
]

APP_FILES = [
    (("canonraph-*.py", "Raphael-*.py"), "the macOS app"),
    (("canonraph-*.ps1", "Raphael-*.ps1"), "the Windows app"),
]

SECRET = re.compile(r"sk-or-v1-[A-Za-z0-9]{8,}|sk-ant-[A-Za-z0-9_-]{8,}")


def say(kind, name, detail=""):
    print(("%-4s  %s%s" % (kind, name, ("  " + detail) if detail else "")).rstrip())
    if kind == FAIL:
        FAILLIST.append(name)
    elif kind == NOTE:
        NOTELIST.append(name)


def text_of(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def nested_folder(root, missing):
    """A child folder that holds the files the top of the repo should hold."""
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if sum(1 for name in missing if (child / name).exists()) >= 2:
            return child
    return None


def check_server_files(root):
    for name, why in NEEDED:
        path = root / name
        if path.is_file() and path.stat().st_size > 0:
            say(PASS, name, "%d bytes" % path.stat().st_size)
        elif path.is_file():
            say(FAIL, name, "the file is empty. " + why)
        else:
            say(FAIL, name, "missing. " + why)
    for name, why in SOFT:
        path = root / name
        if path.is_file() and path.stat().st_size > 0:
            say(PASS, name, "%d bytes" % path.stat().st_size)
        else:
            say(NOTE, name, "missing. The server runs anyway: " + why + ".")


def check_nesting(root):
    """Return True when everything sits one folder too deep."""
    missing = [name for name, _ in NEEDED if not (root / name).exists()]
    if not missing:
        return False
    child = nested_folder(root, missing)
    if not child:
        return False
    say(FAIL, "files one folder too deep",
        "'%s/' holds them. The top of the repo must hold them." % child.name)
    print("      Fix: in Render, Settings -> Build & Deploy -> Root Directory: %s" % child.name)
    print("      Fix: or move '%s/*' up one level in the repo, then push." % child.name)
    return True


def check_extras(root):
    missing = [name for name, _ in EXTRAS if not (root / name).is_file()]
    if missing:
        say(NOTE, "not in the repo", ", ".join(missing) + ". Render does not read these.")
    else:
        say(PASS, "the rest of the repo", "all %d support files are here" % len(EXTRAS))
    for patterns, what in APP_FILES:
        found = [p.name for pattern in patterns for p in sorted(root.glob(pattern)) if p.is_file()]
        if not found:
            say(NOTE, what + " file", "not here. You need it to build the download, not to deploy.")
        elif len(found) > 1:
            say(NOTE, what + " file", "more than one: " + ", ".join(found))
        else:
            say(PASS, what + " file", found[0])
    if not (root / "Dockerfile").is_file():
        say(NOTE, "Dockerfile", "not here. That is fine now: Render runs host/app.py.")


def check_updates(root):
    """The desktop apps read host/latest.json through the server. An old
    server file without the route is the one fault this check has seen."""
    manifest = root / "host" / "latest.json"
    if not manifest.is_file():
        say(FAIL, "host/latest.json", "missing. The apps have no update file to read.")
    else:
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            version = str((data or {}).get("version") or "").strip()
            if version:
                say(PASS, "host/latest.json", "version " + version)
            else:
                say(FAIL, "host/latest.json", "has no version. The apps ignore it.")
        except (ValueError, AttributeError):
            say(FAIL, "host/latest.json", "is not valid JSON.")
    app = text_of(root / "host" / "app.py")
    if app and "/update.json" not in app:
        say(FAIL, "host/app.py", "has no /update.json route. Push the newer server file.")
    elif app:
        say(PASS, "host/app.py", "serves /update.json")


def check_model_names(root):
    """The server and the app must ask for the same model. The server default is
    in host/app.py and the app default is in tools/prepare-app.py, so a rename
    can miss one. This check stops that."""
    app = text_of(root / "host" / "app.py")
    prep = text_of(root / "tools" / "prepare-app.py")
    a = re.search(r'os\.environ\.get\("ADVERTISE_MODEL",\s*"([^"]+)"\)', app)
    p = re.search(r"HOSTED_MODEL = '([^']+)'", prep)
    if not a or not p:
        say(NOTE, "model names", "not stated in both files, so there is nothing to compare")
    elif a.group(1) == p.group(1):
        say(PASS, "model names agree", a.group(1))
    else:
        say(FAIL, "model names differ", "server says '%s', app says '%s'" % (a.group(1), p.group(1)))


def check_blueprint(root):
    """Read the runtime out of render.yaml, without a YAML parser."""
    text = text_of(root / "render.yaml")
    if not text:
        return
    runtime = re.search(r"(?m)^\s*runtime:\s*(\w+)", text)
    start = re.search(r"(?m)^\s*startCommand:\s*(\S.*?)\s*$", text)
    if not runtime:
        say(NOTE, "render.yaml runtime", "not stated. Render then guesses.")
        return
    if runtime.group(1) != "python":
        say(NOTE, "render.yaml runtime", runtime.group(1) +
            ". This repo is set up for the python runtime.")
        return
    say(PASS, "render.yaml runtime", "python")
    if not start:
        say(FAIL, "render.yaml startCommand", "missing. Add: startCommand: python host/app.py")
        return
    say(PASS, "render.yaml start", start.group(1))
    # A start command that names a file which is not here cannot start.
    named = re.match(r"(?:python3?|py)\s+(-\S+\s+)?(\S+)", start.group(1))
    target = named.group(2) if named else ""
    if target.endswith(".py") and not (root / target).is_file():
        say(FAIL, "the file in startCommand", target + " is not here")


def check_secrets(root):
    """A key in the repo is a leak. It belongs in Render's settings only."""
    hits = []
    for path in root.rglob("*"):
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        parts = path.relative_to(root).parts
        if any(p in (".git", "dist", "build", "__pycache__", ".build-venv") for p in parts):
            continue
        if SECRET.search(text_of(path)):
            hits.append(str(path.relative_to(root)))
    if hits:
        say(FAIL, "no key in the repo", "found one in: " + ", ".join(hits))
        print("      Fix: remove it, change the key at openrouter.ai/keys, and put the")
        print("      new one in Render's UPSTREAM_KEY only.")
    else:
        say(PASS, "no key in the repo", "")


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else
                Path(__file__).resolve().parent.parent).expanduser().resolve()
    print("Raphael repo check: %s" % root)
    print("")
    if not root.is_dir():
        print("FAIL  this folder does not exist: %s" % root)
        return 1

    deep = check_nesting(root)
    if not deep:
        check_server_files(root)
    check_extras(root)
    check_updates(root)
    check_model_names(root)
    check_blueprint(root)
    check_secrets(root)

    print("")
    if FAILLIST:
        print("%d to fix: %s" % (len(FAILLIST), ", ".join(FAILLIST)))
        print("Push the fix, then press 'Manual sync' in Render, or deploy again.")
        return 1
    print("Render can build this repo.")
    if NOTELIST:
        print("%d note(s): %s" % (len(NOTELIST), ", ".join(NOTELIST)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
