"""Raphael's own desktop window.

The built Raphael apps bundle pywebview, so the HUD opens in a real Raphael
window (WKWebView on macOS, WebView2 on Windows) with no browser tabs, no
address bar and no separate Chrome or Edge window. When pywebview is not
installed (for example when running from source), an installed Chrome, Edge
or Chromium opens the HUD in its own app window instead. Only when neither is
available does the launcher fall back to the normal web browser.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

APP_TITLE = "Raphael"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 860
MIN_WIDTH = 940
MIN_HEIGHT = 640
BACKGROUND = "#03070d"

_lock = threading.Lock()
_active = None


def _webview():
    try:
        import webview  # type: ignore
    except Exception:
        return None
    return webview


def _app_browser():
    """Path to a Chromium-based browser that can open an app window."""
    candidates = []
    if sys.platform == "darwin":
        home = Path.home()
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            str(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    elif os.name == "nt":
        roots = [
            os.environ.get("PROGRAMFILES", ""),
            os.environ.get("PROGRAMFILES(X86)", ""),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        rels = (
            ("Google", "Chrome", "Application", "chrome.exe"),
            ("Microsoft", "Edge", "Application", "msedge.exe"),
            ("BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
        )
        for root in roots:
            if not root:
                continue
            for parts in rels:
                candidates.append(str(Path(root).joinpath(*parts)))
        for name in ("chrome.exe", "msedge.exe", "brave.exe"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
    for path in candidates:
        try:
            if path and Path(path).is_file():
                return path
        except OSError:
            pass
    return ""


def available():
    return _webview() is not None or bool(_app_browser())


def _start_url(url, native, window_id):
    params = []
    if native:
        params.append("native=1")
    if window_id:
        params.append("wid=" + str(window_id))
    if not params:
        return str(url)
    return str(url) + ("&" if "?" in str(url) else "?") + "&".join(params)


def _open_app_browser(exe, url, data_dir=None, window_id=None):
    folder = Path(data_dir) if data_dir else Path(tempfile.gettempdir()) / "raphael-window"
    profile = folder / "window-chrome"
    try:
        profile.mkdir(parents=True, exist_ok=True)
    except OSError:
        profile = Path(tempfile.gettempdir()) / "raphael-window"
        profile.mkdir(parents=True, exist_ok=True)
    # An app window has no tabs or address bar. Chrome keeps speech input, so
    # native=1 is not set here. A private profile gives it its own process: when
    # the window closes, the process ends and Raphael can quit.
    start_url = _start_url(url, False, window_id)
    cmd = [
        exe,
        "--app=" + start_url,
        "--user-data-dir=" + str(profile),
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-mode",
        "--window-size=%d,%d" % (WINDOW_WIDTH, WINDOW_HEIGHT),
    ]
    if sys.platform != "darwin":
        cmd.append("--class=Raphael")
    kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    proc = subprocess.Popen(cmd, **kwargs)
    global _active
    with _lock:
        _active = ("browser", proc)
    try:
        proc.wait()
        return True
    except Exception as exc:
        try:
            sys.stderr.write("Raphael could not open its app window: %s\n" % (exc,))
        except Exception:
            pass
        return False
    finally:
        with _lock:
            if _active and _active[1] is proc:
                _active = None


def open_window(url, data_dir=None, window_id=None):
    """Open the HUD in Raphael's own window. Return True after it closes."""
    webview = _webview()
    if webview is None:
        exe = _app_browser()
        if not exe:
            return False
        try:
            return _open_app_browser(exe, url, data_dir=data_dir, window_id=window_id)
        except Exception as exc:
            try:
                sys.stderr.write("Raphael could not open its app window: %s\n" % (exc,))
            except Exception:
                pass
            return False
    storage = None
    if data_dir:
        storage = str(Path(data_dir) / "window")
        try:
            Path(storage).mkdir(parents=True, exist_ok=True)
        except OSError:
            storage = None
    for key, value in (("ALLOW_DOWNLOADS", True), ("OPEN_EXTERNAL_LINKS_IN_BROWSER", True)):
        try:
            webview.settings[key] = value
        except Exception:
            pass
    # native=1 tells the HUD it runs in Raphael's own window (no SpeechRecognition).
    start_url = _start_url(url, True, window_id)
    try:
        webview.create_window(
            APP_TITLE,
            start_url,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            min_size=(MIN_WIDTH, MIN_HEIGHT),
            background_color=BACKGROUND,
            text_select=True,
            zoomable=True,
            confirm_close=False,
        )
        kwargs = {}
        if storage:
            kwargs["private_mode"] = False
            kwargs["storage_path"] = storage
        global _active
        with _lock:
            _active = ("webview", webview)
        try:
            webview.start(**kwargs)
        finally:
            with _lock:
                if _active and _active[0] == "webview":
                    _active = None
        return True
    except Exception as exc:
        try:
            sys.stderr.write("Raphael could not open its app window: %s\n" % (exc,))
        except Exception:
            pass
        return False


def close():
    """Close Raphael's own window, if it is open. Used when the app quits."""
    global _active
    with _lock:
        active, _active = _active, None
    if not active:
        return
    kind, target = active
    if kind == "webview":
        try:
            for win in list(target.windows):
                try:
                    win.destroy()
                except Exception:
                    pass
        except Exception:
            pass
    elif kind == "browser":
        proc = target
        if proc.poll() is not None:
            return
        try:
            proc.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=2.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
