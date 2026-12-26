#!/usr/bin/env python3
"""Run every Raphael check: compile, repo, host, core and browser tests."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", "dist", "build", "__pycache__", "node_modules", ".build-venv", ".build-venv-win"}


def files(suffix):
    return sorted(p for p in ROOT.rglob("*" + suffix)
                  if p.is_file() and not any(part in SKIP or part.startswith(".build-venv") for part in p.relative_to(ROOT).parts))


def run(label, cmd, skip_codes=()):
    print("\n== %s ==" % label)
    done = subprocess.run([str(c) for c in cmd], cwd=str(ROOT), capture_output=True, text=True)
    out = (done.stdout + done.stderr).strip()
    if out:
        print("\n".join("   " + line for line in out.splitlines()))
    if done.returncode in skip_codes:
        return None
    return done.returncode == 0


def main():
    results = []
    pythons = files(".py")
    bad = []
    for path in pythons:
        done = subprocess.run([sys.executable, "-m", "py_compile", str(path)], capture_output=True, text=True)
        if done.returncode != 0:
            bad.append((path, (done.stderr or "").strip()))
    print("== Python compiles ==")
    print("   %d file(s)%s" % (len(pythons), "" if not bad else ", %d with an error" % len(bad)))
    for path, why in bad:
        print("   FAIL %s: %s" % (path.relative_to(ROOT), " ".join(why.split())[:200]))
    results.append(("Python compiles", not bad))

    bash = shutil.which("bash")
    shells = files(".sh")
    if bash and shells:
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
    else:
        results.append(("Shell syntax", None))

    ps1 = files(".ps1")
    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    if ps1 and pwsh:
        bad = []
        for path in ps1:
            code = ("$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$null,[ref]$e);"
                    " if ($e.Count) { $e | %% { Write-Host $_.Message }; exit 1 }" % path)
            done = subprocess.run([pwsh, "-NoProfile", "-Command", code], capture_output=True, text=True)
            if done.returncode != 0:
                bad.append((path, (done.stdout + done.stderr).strip()))
        print("\n== PowerShell syntax ==")
        print("   %d file(s)%s" % (len(ps1), "" if not bad else ", %d with an error" % len(bad)))
        for path, why in bad:
            print("   FAIL %s: %s" % (path.relative_to(ROOT), " ".join(why.split())[:200]))
        results.append(("PowerShell syntax", not bad))
    else:
        results.append(("PowerShell syntax", None))

    results.append(("Repo check", run("Repo check", [sys.executable, ROOT / "tools" / "check-repo.py", ROOT])))
    results.append(("Host tests", run("Host tests", [sys.executable, ROOT / "tests" / "smoke.py"])))
    results.append(("Core tests", run("Core tests", [sys.executable, ROOT / "tests" / "core.py"])))
    results.append(("Browser tests", run("Browser tests", [sys.executable, ROOT / "tests" / "app.py"], skip_codes=(2,))))

    print("\n== Summary ==")
    for name, ok in results:
        print("   %-18s %s" % (name, "SKIP" if ok is None else ("PASS" if ok else "FAIL")))
    if any(ok is False for _, ok in results):
        return 1
    print("\nEverything that can run here passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
