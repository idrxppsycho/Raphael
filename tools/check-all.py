#!/usr/bin/env python3
"""
Run every check in this repo, in one command.

    python3 tools/check-all.py

It compiles every Python file, reads the shell and PowerShell scripts for
syntax errors, checks the repo for Render, tests the server, and tests the Mac
app in a headless browser. Each part prints its own lines. At the end you get
one line per part.

It keeps going after a failure, so one run shows every problem. Exit code 0
means every part passed. 1 means something to fix. The app test is skipped when
it cannot run here (no Chrome, no bun, or a Raphael is already running); a skip
is not a failure.

Nothing on your computer is changed: the app test works in a temp folder.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "dist", "build", ".build-venv", "__pycache__", "node_modules"}


def files(suffix):
    return sorted(p for p in ROOT.rglob("*" + suffix)
                  if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS))


def run(label, cmd):
    shown = " ".join(Path(c).name if i == 0 else str(c) for i, c in enumerate(cmd))
    print("\n== %s ==" % label)
    print("   " + shown)
    done = subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True)
    out = (done.stdout + done.stderr).strip()
    if out:
        for line in out.splitlines():
            print("   " + line)
    return done.returncode


def main():
    results = []

    pythons = files(".py")
    bad = []
    for path in pythons:
        done = subprocess.run([sys.executable, "-m", "py_compile", str(path)],
                              capture_output=True, text=True)
        if done.returncode != 0:
            bad.append((path, (done.stderr or "").strip()))
    print("== Python compiles ==")
    print("   %d file(s)%s" % (len(pythons), "" if not bad else ", %d with an error" % len(bad)))
    for path, why in bad:
        print("   FAIL %s: %s" % (path.relative_to(ROOT), " ".join(why.split())[:200]))
    results.append(("Python compiles", not bad))

    shells = files(".sh")
    bash = shutil.which("bash")
    if not bash or not shells:
        print("\n== Shell syntax ==")
        print("   SKIP  no bash, or no shell script")
        results.append(("Shell syntax", None))
    else:
        bad = []
        for path in shells:
            done = subprocess.run([bash, "-n", str(path)], capture_output=True, text=True)
            if done.returncode != 0:
                bad.append((path, (done.stderr or "").strip()))
        print("\n== Shell syntax ==")
        print("   %d file(s)%s" % (len(shells), "" if not bad else ", %d with an error" % len(bad)))
        for path, why in bad:
            print("   FAIL %s: %s" % (path.relative_to(ROOT), " ".join(why.split())[:200]))
        results.append(("Shell syntax", not bad))

    ps1 = files(".ps1")
    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    print("\n== PowerShell syntax ==")
    if not ps1:
        print("   SKIP  no PowerShell script")
        results.append(("PowerShell syntax", None))
    elif not pwsh:
        print("   SKIP  no pwsh on this computer. The Windows build checks it.")
        results.append(("PowerShell syntax", None))
    else:
        bad = []
        for path in ps1:
            code = ("$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$null,[ref]$e);"
                    " if ($e.Count) { $e | %% { Write-Host $_.Message }; exit 1 }" % path)
            done = subprocess.run([pwsh, "-NoProfile", "-Command", code], capture_output=True, text=True)
            if done.returncode != 0:
                bad.append((path, (done.stdout + done.stderr).strip()))
        print("   %d file(s)%s" % (len(ps1), "" if not bad else ", %d with an error" % len(bad)))
        for path, why in bad:
            print("   FAIL %s: %s" % (path.relative_to(ROOT), " ".join(why.split())[:200]))
        results.append(("PowerShell syntax", not bad))

    results.append(("Repo check", run("Repo check", [sys.executable, ROOT / "tools" / "check-repo.py", ROOT]) == 0))
    results.append(("Server tests", run("Server tests", [sys.executable, ROOT / "tests" / "smoke.py"]) == 0))

    print("\n== App tests ==")
    done = subprocess.run([sys.executable, str(ROOT / "tests" / "app.py")],
                          cwd=str(ROOT), capture_output=True, text=True)
    out = (done.stdout + done.stderr).strip()
    for line in out.splitlines():
        print("   " + line)
    if done.returncode == 2:
        results.append(("App tests", None))          # could not run here
    else:
        results.append(("App tests", done.returncode == 0))

    print("\n== Summary ==")
    for name, ok in results:
        print("   %-18s %s" % (name, "PASS" if ok else "SKIP" if ok is None else "FAIL"))
    if any(ok is False for _, ok in results):
        print("\nSomething to fix. Read the lines above the summary.")
        return 1
    print("\nEverything that can run here passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
