#!/usr/bin/env python3
"""
End-to-end check of the Raphael Mac app, in a real browser.

    python3 tests/app.py

It makes a fresh copy of the app in a temp folder, points it at a fake server,
starts it, opens it in headless Chrome, and does what a person does: send a
message, ask a plain command, open Settings, press Check for updates.

Nothing of yours is touched: the copy, its saved data and the browser profile
all live in a temp folder, and the folder is removed at the end. The app keeps
its own address, 127.0.0.1:17755, so close a running Raphael first.

Needs Google Chrome (or Chromium) and bun. Exit code 0 means every check
passed. 1 means something to fix. 2 means the check could not run here.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_SOURCE = ROOT / "canonraph-macOS.py"
PREPARE = ROOT / "tools" / "prepare-app.py"
DRIVER = ROOT / "tests" / "drive.mjs"
PORT = 17755          # the app's own address, fixed in tools/prepare-app.py
OLD, NEW = "0.9.0", "9.9.9"

CHROME = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]

FAILS = []
SEEN = {"chat": 0, "messages": []}


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (("  -> " + str(detail)) if not ok and detail else ""))
    if not ok:
        FAILS.append(name)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def port_busy(port):
    s = socket.socket()
    try:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


class FakeHost(BaseHTTPRequestHandler):
    """Stands in for raphael-host.onrender.com: the same routes the app uses."""

    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/") or "/"
        if path == "/update.json":
            return self._send(200, {"version": NEW, "notes": "a build from the test",
                                    "page": "https://example.com/download"})
        if path == "/api/version":
            return self._send(200, {"version": "fake-host"})
        if path == "/api/tags":
            return self._send(200, {"models": [{"name": "gemma2:2b", "model": "gemma2:2b"}]})
        if path == "/healthz":
            return self._send(200, {"ok": True, "key": True})
        return self._send(404, {"error": {"message": "no such path"}})

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = self.rfile.read(n)
        except OSError:
            body = b""
        if path == "/api/pull":
            raw = b'{"status":"success"}\n'
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/api/chat":
            SEEN["chat"] += 1
            raw = body.decode("utf-8", "ignore")
            last = ""
            try:
                msgs = json.loads(raw).get("messages") or []
                last = next((str(m.get("content") or "") for m in reversed(msgs)
                             if m.get("role") == "user"), "")
            except Exception:
                pass
            SEEN["messages"].append(last)
            low = last.lower()
            if "slow" in low:
                time.sleep(4)
                content = '{"say":"ok from the slow model","actions":[],"observe":false}'
            elif "example@gmail.com" in low and "saying" in low:
                # The model repeats the text as a subject and a body. The app must
                # drop the subject, because the user said "saying".
                content = json.dumps({"say": "", "observe": False, "actions": [
                    {"tool": "send_email", "args": {"to": "example@gmail.com",
                                                    "subject": "hello", "body": "hello"}}]})
            else:
                content = '{"say":"ok from the fake model","actions":[],"observe":false}'
            return self._send(200, {"message": {"role": "assistant", "content": content}, "done": True})
        return self._send(404, {"error": {"message": "no such path"}})


def wait_up(url, seconds=40):
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=2).read()
            return True
        except urllib.error.HTTPError:
            return True          # a real answer, so the server is up
        except Exception:
            time.sleep(0.2)
    return False


def bun():
    path = os.environ.get("FREEBUFF_BUN") or shutil.which("bun")
    return path if path and Path(path).exists() else ""


def main():
    if not APP_SOURCE.is_file():
        print("FAIL  I cannot find %s" % APP_SOURCE)
        return 1
    chrome = next((p for p in CHROME if Path(p).exists()), "")
    if not chrome:
        print("SKIP  no Chrome, Chromium, Edge or Brave in /Applications")
        return 2
    runner = bun()
    if not runner:
        print("SKIP  bun was not found, and the browser driver needs it")
        return 2
    if port_busy(PORT):
        print("SKIP  something already listens on 127.0.0.1:%d. Close Raphael, then run this again." % PORT)
        return 2

    work = Path(tempfile.mkdtemp(prefix="raphael-app-test-"))
    host_port, debug_port = free_port(), free_port()
    host = ThreadingHTTPServer(("127.0.0.1", host_port), FakeHost)
    host.daemon_threads = True
    threading.Thread(target=host.serve_forever, daemon=True).start()

    home = work / "home"
    (home / ".raphael").mkdir(parents=True)
    env = dict(os.environ, HOME=str(home))
    app, chrome_proc, log = None, None, open(work / "app.log", "w")

    try:
        # 1. A fresh copy, pointed at the fake server and stamped with an old version.
        src = work / "canonraph-macOS.py"
        shutil.copy(APP_SOURCE, src)
        made = subprocess.run(
            [sys.executable, str(PREPARE), str(src), "--url", "http://127.0.0.1:%d" % host_port,
             "--version", OLD, "--in-place"],
            capture_output=True, text=True)
        check("a test copy of the app is made", made.returncode == 0,
              (made.stdout + made.stderr).strip()[-300:])
        if made.returncode != 0:
            return 1

        # 2. Start it, with no browser window and no Ollama.
        app = subprocess.Popen([sys.executable, str(src), "--no-open", "--no-ollama"],
                               env=env, stdout=log, stderr=subprocess.STDOUT)
        started = wait_up("http://127.0.0.1:%d/" % PORT)
        check("the app starts on its own address", started,
              (work / "app.log").read_text()[-400:] if not started else "")
        if not started:
            return 1

        # 3. A browser of its own, so the test cannot touch yours.
        profile = work / "chrome"
        chrome_cmd = [
            chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--user-data-dir=" + str(profile), "--remote-debugging-port=%d" % debug_port,
            "--remote-allow-origins=*", "--window-size=1000,740", "about:blank",
        ]
        chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_up("http://127.0.0.1:%d/json/version" % debug_port):
            check("headless Chrome starts", False, "no answer on port %d" % debug_port)
            return 1
        check("headless Chrome starts", True)

        # 4. Do what a person does.
        drive = subprocess.run(
            [runner, str(DRIVER), str(debug_port), "http://127.0.0.1:%d/?online=1" % PORT],
            capture_output=True, text=True, timeout=180)
        said = [ln for ln in drive.stdout.splitlines() if ln.startswith("{")]
        if not said:
            check("the browser driver runs", False, (drive.stdout + drive.stderr).strip()[-500:])
            return 1
        for item in json.loads(said[-1]).get("checks", []):
            check(item.get("name", "?"), bool(item.get("ok")), item.get("detail", ""))
        msgs = SEEN["messages"]
        check("the model was called once for a normal message", msgs.count("hello from the test") == 1, str(msgs))
        check("a plain command did not call the model", "what can you do" not in msgs, str(msgs))
        check("the instant email did not call the model", "send an email to example@gmail.com, saying hello" not in msgs, str(msgs))
        check("the model handles the other email words", "send an email now to example@gmail.com saying hello" in msgs, str(msgs))
        check("the slow turn reached the model", "slow hello" in msgs, str(msgs))
        check("a cancel did not call the model", "no" not in msgs, str(msgs))
    finally:
        for proc in (chrome_proc, app):
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
        host.shutdown()
        log.close()
        if not FAILS:
            shutil.rmtree(work, ignore_errors=True)
        else:
            print("      The log and the browser profile are in %s" % work)

    print()
    if FAILS:
        print("%d check(s) failed: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
