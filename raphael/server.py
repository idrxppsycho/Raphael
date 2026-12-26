"""Local HTTP server that serves the Raphael HUD and its API."""

import hmac
import html
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import MODEL_NAME, __version__, bridge, desktop, instant, mail, web
from .brain import Brain
from .config import DEFAULT_SETTINGS, VIEWS
from .store import Store
from .tools import Tools

DEFAULT_PORT = 8765
MAX_BODY = 8 * 1024 * 1024
WINDOW_EMPTY_GRACE = 5.0  # seconds after the last window closes before Raphael quits
WINDOW_STALE_AFTER = 180.0  # seconds without a ping before a dead window is forgotten
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
       "media-src 'self' data: blob:; object-src 'none'; base-uri 'none'; "
       "frame-ancestors 'none'; form-action 'none'")
STATIC_FILES = {
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/orb.js": ("orb.js", "application/javascript; charset=utf-8"),
    "/aura.js": ("aura.js", "application/javascript; charset=utf-8"),
}
YES_RE = re.compile(r"^(yes|yeah|yep|yup|sure|okay|ok|do it|go ahead|send it|confirm|yes please|sounds good|please do)\b[!. ]*$", re.I)
NO_RE = re.compile(r"^(no|nope|nah|cancel|don't|dont|do not|stop|never ?mind|no thanks|not now)\b[!. ]*$", re.I)


def platform_name():
    if sys.platform == "darwin":
        return "macOS"
    if os.name == "nt":
        return "Windows"
    return "Linux"


def _ui_dir():
    here = Path(__file__).resolve().parent / "ui"
    if here.is_dir():
        return here
    base = getattr(sys, "_MEIPASS", None)
    if base:
        for cand in (Path(base) / "raphael" / "ui", Path(base) / "ui"):
            if cand.is_dir():
                return cand
    return here


def _version_tuple(text):
    nums = []
    for piece in re.split(r"[^0-9]+", str(text or "")):
        if piece.isdigit():
            nums.append(int(piece))
    return tuple(nums) if nums else (0,)


def _update_url():
    return os.environ.get("RAPHAEL_UPDATE_URL", "https://raphael-host.onrender.com/update.json")


def _default_port():
    try:
        return int(os.environ.get("RAPHAEL_PORT", str(DEFAULT_PORT)))
    except ValueError:
        return DEFAULT_PORT


# ---- updates ----
_UPDATE_HOSTS = ("github.com", "objects.githubusercontent.com", "raphael-host.onrender.com")
UPDATE_MAX_BYTES = 300 * 1024 * 1024
UPDATE_REPO = "idrxppsycho/Raphael"


def _github_update_manifest():
    """The newest GitHub release, as a second source. The hosted update file can
    be old, or the server can be asleep; the release page is still right."""
    url = "https://api.github.com/repos/%s/releases/latest" % UPDATE_REPO
    req = urllib.request.Request(url, headers={"User-Agent": "Raphael/%s" % __version__,
                                                "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=6) as res:
            data = json.loads(res.read(500000).decode("utf-8", "replace"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    version = str(data.get("tag_name") or "").strip().lstrip("vV")
    if not version:
        return None
    assets = [a for a in (data.get("assets") or []) if isinstance(a, dict) and a.get("browser_download_url")]

    def pick(pattern, fallback=""):
        for asset in assets:
            if re.search(pattern, str(asset.get("name") or ""), re.I):
                return str(asset["browser_download_url"])
        return fallback

    latest_dl = "https://github.com/%s/releases/latest/download/" % UPDATE_REPO
    return {
        "version": version,
        "notes": str(data.get("body") or "").strip(),
        "page": str(data.get("html_url") or ("https://github.com/%s/releases/latest" % UPDATE_REPO)),
        "mac": pick(r"\.dmg$", latest_dl + "Raphael.dmg"),
        "win": pick(r"^raphael\.exe$") or pick(r"\.exe$") or (latest_dl + "Raphael.exe"),
        "win_setup": pick(r"setup.*\.exe$"),
    }


def _update_host_ok(url, manifest_url=""):
    try:
        u = urllib.parse.urlparse(str(url or ""))
        m = urllib.parse.urlparse(str(manifest_url or ""))
    except ValueError:
        return False
    host = (u.hostname or "").lower()
    if u.scheme == "https":
        return host in _UPDATE_HOSTS or (bool(host) and host == (m.hostname or "").lower())
    if u.scheme == "http" and host in ("127.0.0.1", "localhost"):
        return m.scheme == "http" and (m.hostname or "").lower() in ("127.0.0.1", "localhost")
    return False


def _is_frozen():
    return bool(getattr(sys, "frozen", False))


def _app_bundle():
    if not _is_frozen():
        return ""
    p = os.path.abspath(sys.executable)
    for _ in range(4):
        p = os.path.dirname(p)
        if p.endswith(".app") and os.path.isdir(p):
            return p
    return ""


def _install_target():
    bundle = _app_bundle()
    if bundle:
        return bundle
    if sys.platform == "darwin":
        home_app = os.path.join(os.path.expanduser("~"), "Applications", "Raphael.app")
        sys_app = "/Applications/Raphael.app"
        if os.path.isdir(sys_app) and os.access(sys_app, os.W_OK):
            return sys_app
        if os.path.isdir(home_app) and os.access(home_app, os.W_OK):
            return home_app
        if os.path.isdir("/Applications") and os.access("/Applications", os.W_OK):
            return sys_app
        return home_app
    if os.name == "nt":
        return os.path.abspath(sys.executable) if _is_frozen() else "setup"
    return ""


def _download_update(url, dest, limit=UPDATE_MAX_BYTES, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "Raphael/%s" % __version__})
    total = 0
    with urllib.request.urlopen(req, timeout=timeout) as res, open(dest + ".part", "wb") as out:
        while True:
            chunk = res.read(1 << 20)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise RuntimeError("The update file is too large.")
            out.write(chunk)
    if total < 1024:
        raise RuntimeError("The update file was empty.")
    os.replace(dest + ".part", dest)
    return total


def _valid_update_file(path, plat):
    try:
        size = os.path.getsize(path)
        if size < 4096:
            return False
        with open(path, "rb") as f:
            head = f.read(8)
            if plat == "Windows":
                return head[:2] == b"MZ"
            f.seek(max(0, size - 512))
            tail = f.read(512)
        return b"koly" in tail or head[:2] == b"BZ" or head[:6] == b"\xfd7zXZ\x00"
    except OSError:
        return False


def _launch_helper(cmd, workdir):
    kwargs = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
              "cwd": workdir, "close_fds": True}
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200
    else:
        kwargs["start_new_session"] = True
    return subprocess.Popen(cmd, **kwargs)


_MAC_INSTALLER = r'''#!/bin/bash
# Raphael update helper: stops the old app, replaces it with the new one, then opens it.
PID="$1"; VERSION="$2"; DMG="$3"; DEST="$4"
LOG="${TMPDIR:-/tmp}/raphael-update.log"
exec >>"$LOG" 2>&1
echo "=== Raphael update $VERSION ==="
MNT=""
finish() {
  if [ -n "$MNT" ]; then hdiutil detach "$MNT" -force >/dev/null 2>&1; rmdir "$MNT" >/dev/null 2>&1; fi
  rm -f "$DMG" "$0"
  rmdir "$(dirname "$0")" >/dev/null 2>&1
}
trap finish EXIT

# Give the app time to show its reply, then stop the old copy.
sleep 2
if kill -0 "$PID" 2>/dev/null && ps -p "$PID" -o command= 2>/dev/null | grep -qi "raphael"; then
  kill "$PID" 2>/dev/null
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    kill -0 "$PID" 2>/dev/null || break
    sleep 0.3
  done
  if kill -0 "$PID" 2>/dev/null && ps -p "$PID" -o command= 2>/dev/null | grep -qi "raphael"; then
    kill -9 "$PID" 2>/dev/null
    sleep 0.5
  fi
fi

MNT="$(mktemp -d "${TMPDIR:-/tmp}/raphael-mnt.XXXXXX")" || exit 1
hdiutil attach -nobrowse -noautoopen -mountpoint "$MNT" "$DMG" >/dev/null 2>&1 || { echo "could not mount $DMG"; exit 1; }
SRC=""
for a in "$MNT"/*.app; do
  if [ -d "$a" ]; then SRC="$a"; break; fi
done
[ -n "$SRC" ] || { echo "no app in disk image"; exit 1; }
NEWVER="$(/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$SRC/Contents/Info.plist" 2>/dev/null || true)"
echo "new version: $NEWVER"
if [ -n "$VERSION" ] && [ "$NEWVER" != "$VERSION" ]; then echo "version mismatch"; exit 1; fi

try_install() {
  local dest="$1" parent stage
  parent="$(dirname "$dest")"
  mkdir -p "$parent" || return 1
  [ -w "$parent" ] || return 1
  stage="$parent/.Raphael-new.$$"
  rm -rf "$stage"
  ditto "$SRC" "$stage" || { rm -rf "$stage"; return 1; }
  rm -rf "$dest" || { rm -rf "$stage"; return 1; }
  mv "$stage" "$dest" || { rm -rf "$stage"; return 1; }
  return 0
}
if [ -z "$DEST" ] || ! try_install "$DEST"; then
  DEST="$HOME/Applications/Raphael.app"
  try_install "$DEST" || { echo "could not install to $DEST"; exit 1; }
fi
echo "installed: $DEST"
[ "${RAPHAEL_UPDATE_NO_OPEN:-}" = "1" ] || open -n "$DEST"
exit 0
'''

_WIN_INSTALLER = r'''param(
  [int]$WaitPid = 0,
  [string]$Version = "",
  [string]$Installer = "",
  [string]$Target = ""
)
$ErrorActionPreference = "Stop"
$Log = Join-Path $env:TEMP "raphael-update.log"
try { Start-Transcript -Path $Log -Force | Out-Null } catch {}
try {
  Start-Sleep -Seconds 2
  if ($WaitPid -gt 0) {
    $proc = Get-Process -Id $WaitPid -ErrorAction SilentlyContinue
    if ($proc -and $proc.ProcessName -match "raphael") {
      Stop-Process -Id $WaitPid -Force -ErrorAction SilentlyContinue
      try { [void]$proc.WaitForExit(5000) } catch {}
    }
  }
  if ($Target -and ($Target -match "\.exe$")) {
    $parent = Split-Path -Parent $Target
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    $old = "$Target.old"
    Remove-Item -Force $old -ErrorAction SilentlyContinue
    if (Test-Path $Target) { Move-Item -Force $Target $old }
    Move-Item -Force $Installer $Target
    Remove-Item -Force $old -ErrorAction SilentlyContinue
    Start-Process -FilePath $Target
  } elseif ($Installer -match "setup.*\.exe$") {
    Start-Process -FilePath $Installer -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/FORCECLOSEAPPLICATIONS" -Wait
    $cands = @(
      (Join-Path $env:LOCALAPPDATA "Programs\Raphael\Raphael.exe"),
      (Join-Path $env:ProgramFiles "Raphael\Raphael.exe"),
      (Join-Path ${env:ProgramFiles(x86)} "Raphael\Raphael.exe")
    )
    foreach ($c in $cands) { if ($c -and (Test-Path $c)) { Start-Process -FilePath $c; break } }
  } else {
    $dir = Join-Path $env:LOCALAPPDATA "Programs\Raphael"
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $dest = Join-Path $dir "Raphael.exe"
    Remove-Item -Force $dest -ErrorAction SilentlyContinue
    Move-Item -Force $Installer $dest
    Start-Process -FilePath $dest
  }
} catch {
  try { $_ | Out-String | Add-Content -Path $Log } catch {}
} finally {
  try { Stop-Transcript | Out-Null } catch {}
  Remove-Item -Recurse -Force (Split-Path -Parent $MyInvocation.MyCommand.Path) -ErrorAction SilentlyContinue
}
'''


class _HTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"


class RaphaelApp:
    def __init__(self, data_dir=None):
        self.store = Store(data_dir)
        self.tools = Tools(self.store, shutdown_cb=self.stop)
        self.brain = Brain(self.store, self.tools)
        self.token = secrets.token_urlsafe(24)
        self.ui_dir = _ui_dir()
        self.httpd = None
        self.thread = None
        self.port = None
        self.url = ""
        self.existing = False
        self._stop_event = threading.Event()
        self._windows = {}
        self._windows_lock = threading.Lock()
        self._seen_window = False
        self._last_window_ping = 0.0
        self._empty_timer = None

    # ---- lifecycle ----
    def _existing_instance(self, port):
        url = "http://127.0.0.1:%d/" % port
        req = urllib.request.Request(url + "api/version", headers={"User-Agent": "Raphael/%s" % __version__, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=1.0) as res:
                data = json.loads(res.read(50000).decode("utf-8", "replace"))
        except Exception:
            return ""
        if isinstance(data, dict) and data.get("model") == MODEL_NAME and data.get("version") == __version__:
            return url
        return ""

    def start(self, port=0, open_browser=False):
        if self.httpd is not None or self.existing:
            return self.url
        self._stop_event.clear()
        port = int(port)
        if port > 0:
            running = self._existing_instance(port)
            if running:
                self.existing = True
                self.port = port
                self.url = running
                if open_browser:
                    self._open_browser()
                return self.url
        try:
            self.httpd = _HTTPServer(("127.0.0.1", port), Handler)
        except OSError:
            if port == 0:
                raise
            self.httpd = _HTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.app = self
        self.port = self.httpd.server_address[1]
        self.url = "http://127.0.0.1:%d/" % self.port
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.2}, name="raphael-http", daemon=True)
        self.thread.start()
        if open_browser:
            threading.Timer(0.25, lambda: self._open_browser()).start()
        return self.url

    def _open_browser(self):
        # Used only when the app window is unavailable (source runs without
        # pywebview, or --browser was passed). The built apps use Raphael's own window.
        try:
            webbrowser.open(self.url, new=2)
        except Exception:
            pass

    def stop(self):
        self._stop_event.set()
        with self._windows_lock:
            timer, self._empty_timer = self._empty_timer, None
            self._seen_window = False
            self._last_window_ping = 0.0
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass
        httpd = self.httpd
        self.httpd = None
        if httpd is not None:
            try:
                httpd.shutdown()
            except Exception:
                pass
            try:
                httpd.server_close()
            except Exception:
                pass
        # Quitting from inside the app ("close Raphael") closes its own window
        # too, so the app does not stay open on a dead page.
        try:
            desktop.close()
        except Exception:
            pass

    def wait(self, poll=1.0):
        # Quit if every window vanished without a goodbye (a crashed or killed
        # browser tab), as well as when stop() is called directly.
        while not self._stop_event.wait(poll):
            with self._windows_lock:
                seen = self._seen_window
                last = self._last_window_ping
            if seen and last and time.time() - last > WINDOW_STALE_AFTER:
                self.stop()
                break

    # ---- window presence ----
    # Each Raphael window pings while it is open. Closing the last window quits
    # Raphael, the same as saying "close Raphael".
    def window_ping(self, client_id):
        now = time.time()
        with self._windows_lock:
            self._windows[str(client_id)[:40]] = now
            self._seen_window = True
            self._last_window_ping = now
            timer, self._empty_timer = self._empty_timer, None
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass

    def window_bye(self, client_id):
        with self._windows_lock:
            self._windows.pop(str(client_id)[:40], None)
            arm = not self._windows and self._seen_window and self._empty_timer is None
            if arm:
                timer = threading.Timer(WINDOW_EMPTY_GRACE, self._stop_if_no_windows)
                timer.daemon = True
                self._empty_timer = timer
        if arm:
            timer.start()

    def _stop_if_no_windows(self):
        with self._windows_lock:
            self._empty_timer = None
            empty = not self._windows
            seen = self._seen_window
        if empty and seen:
            self.stop()

    def window_count(self, fresh=WINDOW_STALE_AFTER):
        now = time.time()
        with self._windows_lock:
            for key in [k for k, seen in self._windows.items() if now - seen > fresh]:
                del self._windows[key]
            return len(self._windows)

    def wait_for_windows(self, poll=0.4):
        while self.window_count() > 0:
            time.sleep(poll)

    # ---- pages ----
    def _modelfile_cmd(self):
        path = self.ui_dir.parent.parent / "models" / "raphllm" / "Modelfile"
        if path.is_file():
            return 'ollama create raphllm:2.0 -f "%s"' % path
        return "ollama create raphllm:2.0 -f models/raphllm/Modelfile"

    def render_index(self):
        template = (self.ui_dir / "index.html").read_text(encoding="utf-8")
        return (template.replace("__TOKEN__", self.token)
                        .replace("__VERSION__", html.escape(__version__))
                        .replace("__PLATFORM__", html.escape(platform_name()))
                        .replace("__MODELFILE_CMD__", html.escape(self._modelfile_cmd(), quote=False)))

    def state_response(self):
        return {"ok": True, "state": self.store.public(),
                "meta": {"version": __version__, "platform": platform_name(), "model": MODEL_NAME}}

    def _update_manifest(self):
        hosted = None
        error = "Update check failed. Try again."
        try:
            req = urllib.request.Request(_update_url(), headers={"User-Agent": "Raphael/%s" % __version__, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=6) as res:
                data = json.loads(res.read(300000).decode("utf-8", "replace"))
            if isinstance(data, dict) and data.get("version"):
                hosted = data
            else:
                error = "The update service sent back something unexpected."
        except Exception:
            pass
        latest = _github_update_manifest()
        if latest and (hosted is None or _version_tuple(latest.get("version")) > _version_tuple(hosted.get("version"))):
            return latest, ""
        if hosted is None:
            return None, error
        return hosted, ""

    def _update_link(self, data):
        plat = platform_name()
        link = data.get("page") or ""
        if plat == "macOS":
            link = data.get("mac") or link
        elif plat == "Windows":
            link = data.get("win_setup") or data.get("win") or link
        return str(link)

    def _update_file(self, data, install=False):
        plat = platform_name()
        if plat == "macOS":
            return str(data.get("mac") or "")
        if plat == "Windows":
            if install and _is_frozen():
                return str(data.get("win") or data.get("win_setup") or "")
            return str(data.get("win_setup") or data.get("win") or "")
        return ""

    def check_update(self):
        data, error = self._update_manifest()
        if data is None:
            return {"ok": False, "error": error}
        latest = str(data.get("version"))
        newer = _version_tuple(latest) > _version_tuple(__version__)
        file_url = self._update_file(data)
        trusted = bool(file_url) and _update_host_ok(file_url, _update_url())
        return {"ok": True, "current": __version__, "latest": latest, "newer": newer,
                "notes": str(data.get("notes") or ""), "link": self._update_link(data),
                "file": file_url,
                "canInstall": bool(newer and trusted and platform_name() in ("macOS", "Windows"))}

    def install_update(self, payload=None):
        data, error = self._update_manifest()
        if data is None:
            return {"ok": False, "error": error}
        latest = str(data.get("version"))
        if _version_tuple(latest) <= _version_tuple(__version__):
            return {"ok": False, "error": "You already have the newest version (%s)." % __version__}
        plat = platform_name()
        url = self._update_file(data, install=True)
        if plat not in ("macOS", "Windows") or not url:
            return {"ok": False, "error": "Automatic install is not available here. Open the download page instead."}
        if not _update_host_ok(url, _update_url()):
            return {"ok": False, "error": "That download address is not one I trust."}
        work = tempfile.mkdtemp(prefix="raphael-update-")
        safe = re.sub(r"[^0-9A-Za-z._-]", "", latest)[:24] or "new"
        dest = os.path.join(work, "Raphael-" + safe + (".exe" if plat == "Windows" else ".dmg"))
        try:
            _download_update(url, dest)
            if not _valid_update_file(dest, plat):
                raise RuntimeError("The file that came back is not a Raphael installer.")
            target = _install_target()
            if plat == "macOS":
                if not target:
                    target = os.path.join(os.path.expanduser("~"), "Applications", "Raphael.app")
                script = os.path.join(work, "install_update.sh")
                with open(script, "w", encoding="utf-8") as f:
                    f.write(_MAC_INSTALLER)
                os.chmod(script, 0o755)
                cmd = ["/bin/bash", script, str(os.getpid()), latest, dest, target]
            else:
                script = os.path.join(work, "install_update.ps1")
                with open(script, "w", encoding="utf-8") as f:
                    f.write(_WIN_INSTALLER)
                cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                       "-File", script, "-WaitPid", str(os.getpid()), "-Version", latest,
                       "-Installer", dest, "-Target", target or "setup"]
            _launch_helper(cmd, work)
        except Exception as exc:
            shutil.rmtree(work, ignore_errors=True)
            detail = str(exc)[:140] or "unknown error"
            return {"ok": False, "error": "The update failed: %s" % detail}
        timer = threading.Timer(1.0, self.stop)
        timer.daemon = True
        timer.start()
        return {"ok": True, "version": latest, "restarting": True,
                "say": "Downloaded Raphael %s. Installing now; Raphael will reopen." % latest}

    def chat(self, payload):
        messages = payload.get("messages")
        clean = []
        if isinstance(messages, list):
            for m in messages[-20:]:
                if isinstance(m, dict) and m.get("role") in ("user", "assistant"):
                    clean.append({"role": m["role"], "content": str(m.get("content") or "")[:9000]})
        last_user = next((m["content"].strip() for m in reversed(clean) if m["role"] == "user"), "")
        view = payload.get("view") if payload.get("view") in VIEWS else "chat"
        if not last_user:
            return {"ok": False, "say": "No message received. Send it again.", "error": "empty", "actions": [], "state": self.store.public()}

        pending = self.tools.latest_pending()
        if pending and len(last_user) <= 48:
            approve = None
            if YES_RE.match(last_user):
                approve = True
            elif NO_RE.match(last_user):
                approve = False
            if approve is not None:
                result = self.tools.confirm(pending["id"], approve)
                out = {"ok": bool(result.get("ok", True)), "say": result.get("say") or ("Done." if approve else "Cancelled."),
                       "actions": [result["action"]] if result.get("action") else [], "state": self.store.public()}
                if result.get("expired"):
                    out["error"] = "expired"
                return out

        if self.store.full()["settings"].get("instantCommands", True):
            try:
                quick = instant.handle(last_user, self.store, self.tools)
            except Exception:
                quick = None
            if quick is not None:
                quick.setdefault("actions", [])
                quick["state"] = self.store.public()
                return quick

        result = self.brain.chat(clean, view)
        result["state"] = self.store.public()
        result.setdefault("actions", [])
        return result


class _BodyError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Raphael/2.1"
    sys_version = ""

    def log_message(self, fmt, *args):
        pass

    @property
    def app(self):
        return self.server.app

    def _allowed_hosts(self):
        port = self.app.port
        hosts = {"127.0.0.1:%d" % port, "localhost:%d" % port}
        if port == 80:
            hosts |= {"127.0.0.1", "localhost"}
        return hosts

    def _allowed_origins(self):
        port = self.app.port
        origins = {"http://127.0.0.1:%d" % port, "http://localhost:%d" % port}
        if port == 80:
            origins |= {"http://127.0.0.1", "http://localhost"}
        return origins

    def _host_ok(self):
        host = (self.headers.get("Host") or "").strip().lower()
        return host in self._allowed_hosts()

    def _origin_ok(self):
        origin = (self.headers.get("Origin") or "").strip().rstrip("/")
        return not origin or origin.lower() in self._allowed_origins()

    def _auth_ok(self):
        token = self.headers.get("X-Raphael-Token") or ""
        return hmac.compare_digest(token, self.app.token)

    def _send(self, code, body, ctype, extra=None, cache="no-store"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", CSP)
        if extra:
            for key, value in extra.items():
                self.send_header(key, value)
        self.end_headers()
        if body:
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "application/json; charset=utf-8")

    def _bad(self, code, message, extra=None):
        payload = {"ok": False, "error": message, "message": message}
        if extra:
            payload.update(extra)
        self._json(code, payload)

    def _unauthorized(self):
        self._bad(401, "Your Raphael session expired. Reload the page to reconnect.")

    def _read_json(self):
        if (self.headers.get("Transfer-Encoding") or "").lower() == "chunked":
            raise _BodyError(400, "Unsupported request encoding.")
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            return {}
        try:
            length = int(raw_len)
        except ValueError:
            raise _BodyError(400, "Bad request length.")
        if length < 0:
            raise _BodyError(400, "Bad request length.")
        if length > MAX_BODY:
            raise _BodyError(413, "That request is too large.")
        raw = self.rfile.read(length) if length else b""
        if not raw.strip():
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise _BodyError(400, "That wasn't valid JSON.")
        if not isinstance(data, dict):
            raise _BodyError(400, "Expected a JSON object.")
        return data

    def do_OPTIONS(self):
        if not self._host_ok() or not self._origin_ok():
            return self._bad(403, "Local requests only.")
        self.send_response(204)
        origin = (self.headers.get("Origin") or "").strip().rstrip("/")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Raphael-Token")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def do_GET(self):
        try:
            if not self._host_ok():
                return self._bad(403, "Local requests only.")
            parts = urllib.parse.urlsplit(self.path)
            path = parts.path
            if path == "/favicon.ico":
                return self._send(204, b"", "image/x-icon")
            if path in ("/", "/index.html"):
                return self._send(200, self.app.render_index(), "text/html; charset=utf-8")
            if path in STATIC_FILES:
                name, ctype = STATIC_FILES[path]
                try:
                    data = (self.app.ui_dir / name).read_bytes()
                except OSError:
                    return self._bad(404, "That file is missing.")
                return self._send(200, data, ctype, cache="no-cache")
            if path.startswith("/api/"):
                if not self._origin_ok():
                    return self._bad(403, "Unexpected origin.")
                if path.rstrip("/") == "/api/version":
                    return self._json(200, {"ok": True, "version": __version__, "platform": platform_name(), "model": MODEL_NAME})
                if not self._auth_ok():
                    return self._unauthorized()
                return self._get_api(path.rstrip("/"), urllib.parse.parse_qs(parts.query))
            return self._bad(404, "Not found.")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            try:
                self._bad(500, "Something went wrong on Raphael's side.")
            except Exception:
                pass

    def do_POST(self):
        try:
            if not self._host_ok():
                return self._bad(403, "Local requests only.")
            if not self._origin_ok():
                return self._bad(403, "Unexpected origin.")
            if (self.headers.get("Transfer-Encoding") or "").lower() == "chunked":
                raise _BodyError(400, "Unsupported request encoding.")
            parts = urllib.parse.urlsplit(self.path)
            path = parts.path.rstrip("/")
            if not path.startswith("/api/"):
                return self._bad(404, "Not found.")
            if not self._auth_ok():
                return self._unauthorized()
            if path not in ("/api/state", "/api/settings", "/api/gmail", "/api/gmail/test", "/api/chat",
                            "/api/confirm", "/api/restore", "/api/reset", "/api/update/install",
                            "/api/window/ping", "/api/window/bye"):
                return self._bad(404, "Unknown endpoint.")
            payload = self._read_json()
            return self._post_api(path, payload)
        except _BodyError as e:
            try:
                self._bad(e.code, e.message)
            except Exception:
                pass
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            try:
                self._bad(500, "Something went wrong on Raphael's side.")
            except Exception:
                pass

    def _get_api(self, path, query):
        app = self.app
        if path == "/api/state":
            return self._json(200, app.state_response())
        if path == "/api/brain/status":
            deep = str((query.get("deep") or [""])[0]) == "1"
            return self._json(200, app.brain.status(deep=deep))
        if path == "/api/system":
            try:
                info = bridge.system_info()
            except Exception:
                info = {"ok": False, "error": "System info failed."}
            return self._json(200, info)
        if path == "/api/weather":
            city = (query.get("city") or [""])[0].strip()
            if not city:
                return self._json(200, {"ok": False, "error": "Tell me your home city first."})
            units = app.store.full()["settings"].get("units", "imperial")
            try:
                data = web.get_weather(city, units)
                return self._json(200, data)
            except web.WebError as e:
                return self._json(200, {"ok": False, "error": str(e)})
            except Exception:
                return self._json(200, {"ok": False, "error": "Weather lookup failed."})
        if path == "/api/update":
            return self._json(200, app.check_update())
        if path == "/api/backup":
            return self._json(200, {"ok": True, "backup": app.store.backup()})
        return self._bad(404, "Unknown endpoint.")

    def _post_api(self, path, payload):
        app = self.app
        if path == "/api/window/ping":
            wid = payload.get("id")
            if isinstance(wid, str) and wid:
                app.window_ping(wid)
            return self._json(200, {"ok": True, "windows": app.window_count()})
        if path == "/api/window/bye":
            wid = payload.get("id")
            if isinstance(wid, str) and wid:
                app.window_bye(wid)
            return self._json(200, {"ok": True, "windows": app.window_count()})
        if path == "/api/update/install":
            return self._json(200, app.install_update(payload))
        if path == "/api/state":
            state = app.store.update_collections(payload)
            return self._json(200, {"ok": True, "state": state})
        if path == "/api/settings":
            clean = {k: v for k, v in payload.items() if k in DEFAULT_SETTINGS and k not in ("gmailEmail", "gmailAppPassword")}
            state = app.store.update_settings(clean)
            return self._json(200, {"ok": True, "state": state})
        if path == "/api/gmail":
            if payload.get("clear"):
                return self._json(200, {"ok": True, "state": app.store.set_gmail(clear=True)})
            email_addr = payload.get("email")
            password = payload.get("appPassword")
            if email_addr is None and not password:
                return self._bad(400, "Add a Gmail address first.")
            if email_addr is not None:
                email_addr = str(email_addr).strip()
                if email_addr and not mail.valid_address(email_addr):
                    return self._bad(400, "That doesn't look like a valid Gmail address.")
            state = app.store.set_gmail(email=email_addr, app_password=password if password else None)
            return self._json(200, {"ok": True, "state": state})
        if path == "/api/gmail/test":
            s = app.store.full()["settings"]
            email_addr = s.get("gmailEmail", "")
            password = s.get("gmailAppPassword", "")
            if not email_addr or not password:
                return self._json(200, {"ok": False, "detail": "Gmail isn't set up yet. Add your address and App Password first."})
            ok, detail = mail.test_connection(email_addr, password)
            return self._json(200, {"ok": bool(ok), "detail": detail})
        if path == "/api/chat":
            return self._json(200, app.chat(payload))
        if path == "/api/confirm":
            pid = payload.get("id")
            pid = pid if isinstance(pid, str) else None
            result = app.tools.confirm(pid, payload.get("approve") is True)
            out = {"ok": bool(result.get("ok", True)), "say": result.get("say") or "Done.", "state": app.store.public()}
            if result.get("action"):
                out["action"] = result["action"]
            if result.get("expired"):
                out["error"] = "expired"
            return self._json(200, out)
        if path == "/api/restore":
            backup = payload.get("backup")
            if not isinstance(backup, dict) or not any(k in backup for k in ("settings", "notes", "memory", "schedule", "habits", "journal", "focus", "timers", "chats")):
                return self._bad(400, "That file doesn't look like a Raphael backup.")
            try:
                state = app.store.restore(backup)
            except ValueError as e:
                return self._bad(400, str(e))
            return self._json(200, {"ok": True, "state": state})
        if path == "/api/reset":
            if payload.get("confirm") is not True:
                return self._bad(400, "Confirm the reset first.")
            return self._json(200, {"ok": True, "state": app.store.reset()})
        return self._bad(404, "Unknown endpoint.")


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(prog="raphael", description="Raphael 2.1 local assistant")
    parser.add_argument("--port", type=int, default=_default_port(), help="Local port (0 picks a free one)")
    parser.add_argument("--data-dir", default=None, help="Folder for Raphael's local data")
    parser.add_argument("--no-browser", action="store_true", help="Run the local server without opening the app window or a browser")
    parser.add_argument("--browser", action="store_true", help="Open the HUD in your web browser instead of Raphael's own window")
    parser.add_argument("--version", action="store_true", help="Print the version and exit")
    args = parser.parse_args(argv)
    if args.version:
        try:
            if sys.stdout is not None:
                print("Raphael %s" % __version__)
        except Exception:
            pass
        return 0
    app = RaphaelApp(data_dir=args.data_dir)
    app.start(port=args.port, open_browser=False)
    try:
        if sys.stdout is not None:
            if app.existing:
                print("Raphael is already running at %s" % app.url, flush=True)
            else:
                print("Raphael %s is running at %s" % (__version__, app.url), flush=True)
    except Exception:
        pass
    if not args.no_browser and not args.browser and desktop.available():
        wid = secrets.token_hex(6)
        if desktop.open_window(app.url, data_dir=str(app.store.dir), window_id=wid):
            if app.existing:
                return 0
            app.window_bye(wid)
            app.wait_for_windows()
            app.stop()
            return 0
    if args.no_browser:
        if app.existing:
            return 0
    else:
        app._open_browser()
        if app.existing:
            return 0
    try:
        app.wait()
    except KeyboardInterrupt:
        pass
    finally:
        app.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
