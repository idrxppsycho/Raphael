"""Raphael's own desktop window.

The built Raphael apps bundle pywebview, so the HUD opens in a real Raphael
window (WKWebView on macOS, WebView2 on Windows) with no browser tabs, no
address bar and no separate Chrome or Edge window. If pywebview is not
installed (for example when running from source), ``available()`` is False
and the launcher falls back to the normal web browser.
"""

import sys
from pathlib import Path

APP_TITLE = "Raphael"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 860
MIN_WIDTH = 940
MIN_HEIGHT = 640
BACKGROUND = "#03070d"


def _webview():
    try:
        import webview  # type: ignore
    except Exception:
        return None
    return webview


def available():
    return _webview() is not None


def open_window(url, data_dir=None, window_id=None):
    """Open the HUD in Raphael's own window. Return True after it closes."""
    webview = _webview()
    if webview is None:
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
    start_url = str(url)
    params = ["native=1"]
    if window_id:
        params.append("wid=" + str(window_id))
    start_url += ("&" if "?" in start_url else "?") + "&".join(params)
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
        webview.start(**kwargs)
        return True
    except Exception as exc:
        try:
            sys.stderr.write("Raphael could not open its app window: %s\n" % (exc,))
        except Exception:
            pass
        return False
