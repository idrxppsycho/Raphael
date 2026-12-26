#!/usr/bin/env python3
"""Check the Raphael 2.0 repo layout, release files and secrets."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).expanduser().resolve()
SKIP = {".git", "dist", "build", "__pycache__", ".build-venv", ".build-venv-win", ".raphael", "node_modules"}
SECRET = re.compile(r"sk-or-v1-[A-Za-z0-9]{8,}|sk-ant-[A-Za-z0-9_-]{8,}")
REQUIRED = [
    "raphael/__init__.py", "raphael/__main__.py", "raphael/server.py", "raphael/brain.py",
    "raphael/tools.py", "raphael/instant.py", "raphael/store.py", "raphael/bridge.py",
    "raphael/web.py", "raphael/mail.py", "raphael/config.py", "raphael/timeparse.py",
    "raphael/desktop.py", "raphael/ui/index.html", "raphael/ui/style.css", "raphael/ui/orb.js",
    "raphael/ui/aura.js", "raphael/ui/app.js",
    "models/raphllm/Modelfile", "host/app.py", "host/page.py", "host/latest.json",
    "packaging/build-macos.sh", "packaging/build-windows.ps1", "packaging/raphael_entry.py",
    "packaging/windows-installer.iss", "packaging/sign-macos.sh",
    "packaging/macos-entitlements.plist", ".github/workflows/build-apps.yml",
    "Raphael.icns", "Raphael.ico", "Raphael.command", "Raphael.cmd",
    "render.yaml", "Dockerfile", ".gitignore", "tests/smoke.py", "tests/core.py",
    "tests/app.py", "tests/drive.mjs", "tools/check-all.py", "tools/check-repo.py",
]
OBSOLETE = ["tools/prepare-app.py", "tools/check-server.py", "tools/release.py", "tools/make-icons.py",
            "canonraph-macOS.py", "canonraph-Windows.ps1"]


def text_of(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def main():
    fails = []

    def check(ok, name, detail=""):
        print(("PASS  " if ok else "FAIL  ") + name + (("  " + detail) if detail else ""))
        if not ok:
            fails.append(name)

    if not ROOT.is_dir():
        print("FAIL  no folder at %s" % ROOT)
        return 1
    print("Raphael 2.0 repo check: %s\n" % ROOT)
    for rel in REQUIRED:
        path = ROOT / rel
        check(path.is_file() and path.stat().st_size > 0, rel)
    for rel in OBSOLETE:
        check(not (ROOT / rel).exists(), "removed: " + rel)

    readmes = [p for p in ROOT.rglob("*") if p.is_file() and "readme" in p.name.lower()
               and not (set(p.relative_to(ROOT).parts) & SKIP)]
    check(readmes == [ROOT / "README.md"], "only README.md exists", ", ".join(str(p.relative_to(ROOT)) for p in readmes))
    readme = ROOT / "README.md"
    readme_text = text_of(readme).lower()
    check(readme.is_file() and readme.stat().st_size > 1000, "README.md is written", "%d bytes" % (readme.stat().st_size if readme.is_file() else 0))
    for phrase in ("not trained weights", "z-ai/glm-5.3:free", "google/gemma-4-31b-it:free",
                   "prime-intellect/intellect-4:free", "qwen3.5:4b", "online mode sends chat text", "one day",
                   "50 requests per day", "00:00 utc"):
        check(phrase in readme_text, "README explains: " + phrase)

    latest = {}
    try:
        latest = json.loads(text_of(ROOT / "host" / "latest.json"))
    except ValueError:
        pass
    init = text_of(ROOT / "raphael" / "__init__.py")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', init)
    version = m.group(1) if m else ""
    check(bool(version) and latest.get("version") == version, "versions match", "%s / %s" % (version, latest.get("version")))

    host = text_of(ROOT / "host" / "app.py")
    check("/update.json" in host, "host serves /update.json")
    check("glm-5.3:free" in host, "host default primary is z-ai/glm-5.3:free")
    check("raphllm:2.0" in host, "host advertises raphllm:2.0")
    check("google/gemma-4-31b-it:free" in host and "prime-intellect/intellect-4:free" in host,
          "host defaults to two live fallbacks")
    check("UPSTREAM_FALLBACKS" in host, "host fallback chain is configurable")

    status_page = text_of(ROOT / "host" / "page.py").lower()
    check("not trained weights" in status_page and "qwen3.5:4b" in status_page
          and "__fallback_phrase__" in status_page and "__fallback_rows__" in status_page,
          "status page explains raphLLM honestly and derives the fallback count")
    check("no fallbacks, no noise" not in status_page and "single model" not in status_page,
          "status page drops old single-model claims")

    render = text_of(ROOT / "render.yaml")
    check("runtime: python" in render, "render runtime is python")
    check("startCommand: python host/app.py" in render, "render start command")
    check("UPSTREAM_FALLBACKS" in render and "google/gemma-4-31b-it:free" in render
          and "prime-intellect/intellect-4:free" in render, "render blueprint sets both fallbacks")

    installer = text_of(ROOT / "packaging" / "windows-installer.iss")
    check("replacesameversion" not in installer, "Windows installer flags work in Inno Setup 6")

    desktop = text_of(ROOT / "raphael" / "desktop.py")
    server_py = text_of(ROOT / "raphael" / "server.py")
    check("create_window" in desktop and "webview.start" in desktop and "ALLOW_DOWNLOADS" in desktop,
          "desktop.py opens a native window with pywebview", "desktop window module missing")
    check("desktop.available()" in server_py and "desktop.open_window" in server_py
          and "--browser" in server_py and "_open_browser" in server_py,
          "launcher prefers Raphael's own window and keeps a browser fallback",
          "launcher does not open the app window first")
    mac_build = text_of(ROOT / "packaging" / "build-macos.sh")
    win_build = text_of(ROOT / "packaging" / "build-windows.ps1")
    check("pywebview" in mac_build and "--collect-all webview" in mac_build and "NSAllowsLocalNetworking" in mac_build,
          "macOS builder bundles pywebview in the app")
    check("pywebview" in win_build and "--collect-all" in win_build and "webview" in win_build
          and "webview.platforms.edgechromium" in win_build,
          "Windows builder bundles pywebview in the app")

    ui_css = text_of(ROOT / "raphael" / "ui" / "style.css")
    ui_index = text_of(ROOT / "raphael" / "ui" / "index.html")
    ui_aura = text_of(ROOT / "raphael" / "ui" / "aura.js")
    ui_orb = text_of(ROOT / "raphael" / "ui" / "orb.js")
    check('id="aura"' in ui_index and 'class="hud l"' in ui_index and 'class="hud r"' in ui_index
          and "Optima" in ui_css and "--accent: #f0c860" in ui_css,
          "HUD carries the classic ink-and-gold style and aura scene", "classic style markers missing")
    check("DEUS SANAT" in ui_orb and "DEUS SANAT" in ui_aura
          and "makeRing" in ui_orb and "ring(" in ui_aura,
          "orb and aura are wrapped in the old ring text", "ring text missing")
    ui_app = text_of(ROOT / "raphael" / "ui" / "app.js")
    check("native=1" in desktop and "native=1" in ui_app and "IS_NATIVE" in ui_app
          and "SpeechRecognition" in ui_app,
          "desktop window marks the HUD as native so voice copy stays honest")
    check("this.light" in ui_aura and "this.light" in ui_orb
          and "window_count" in server_py and "/api/window/ping" in server_py,
          "light themes draw with ink blending and shared windows keep the server alive")

    modelfile = text_of(ROOT / "models" / "raphllm" / "Modelfile")
    modelfile_low = modelfile.lower()
    check("FROM qwen3.5:4b" in modelfile, "local raphLLM base model is qwen3.5:4b")
    check("not trained weights" in modelfile_low and "one day" in modelfile_low,
          "local Modelfile is honest and states the promise")
    check("__TOKEN__" in ui_index and "__VERSION__" in ui_index, "HUD placeholders present")
    ui_low = ui_index.lower()
    for phrase in ("not trained weights", "hosted upstream", "two fallbacks", "qwen3.5:4b",
                   "hosted raphllm engine", "one day"):
        check(phrase in ui_low, "HUD explains: " + phrase)
    check("single model" not in ui_low and "no fallbacks" not in ui_low,
          "HUD drops old single-model claims")

    hits = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        parts = path.relative_to(ROOT).parts
        if any(p in SKIP or p.startswith(".build-venv") for p in parts):
            continue
        if SECRET.search(text_of(path)):
            hits.append(str(path.relative_to(ROOT)))
    check(not hits, "no API keys in repo", ", ".join(hits))

    print()
    if fails:
        print("%d failed: %s" % (len(fails), ", ".join(fails)))
        return 1
    print("Repo is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
