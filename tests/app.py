#!/usr/bin/env python3
"""Browser end-to-end test for the Raphael 2.0 HUD against a local fake raphLLM."""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raphael import server

DRIVER = ROOT / "tests" / "drive.mjs"
CHROME = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]
FAILS = []
SEEN = {"calls": []}


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (("  -> " + str(detail)[:400]) if not ok and detail else ""))
    if not ok:
        FAILS.append(name)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wait_up(url, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=2).read()
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:
            time.sleep(0.15)
    return False


def wait_for(fn, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if fn():
                return True
        except Exception:
            pass
        time.sleep(0.1)
    return False


def bun():
    path = os.environ.get("FREEBUFF_BUN") or shutil.which("bun")
    return path if path and Path(path).exists() else ""


class FakeEngine:
    def __init__(self):
        engine = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _send(self, code, obj):
                raw = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                path = self.path.split("?")[0].rstrip("/") or "/"
                if path == "/api/tags":
                    return self._send(200, {"models": [{"name": "raphllm:2.0", "model": "raphllm:2.0"}]})
                if path == "/healthz":
                    return self._send(200, {"ok": True, "key": True, "model": "raphllm:2.0", "engine": "test-upstream",
                                            "fallbacks": ["google/gemma-4-31b-it:free", "prime-intellect/intellect-4:free"], "version": "2.0"})
                if path == "/update.json":
                    return self._send(200, {
                        "version": "9.9.9", "notes": "A newer Raphael is ready.",
                        "page": "https://example.com/download", "mac": "https://example.com/Raphael.dmg",
                        "win": "https://example.com/Raphael.exe", "win_setup": "https://example.com/RaphaelSetup.exe",
                    })
                return self._send(404, {"error": "no such path"})

            def do_POST(self):
                path = self.path.split("?")[0].rstrip("/")
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b"{}"
                if path != "/api/chat":
                    return self._send(404, {"error": "no such path"})
                try:
                    body = json.loads(raw.decode("utf-8"))
                except ValueError:
                    return self._send(400, {"error": "bad json"})
                result = engine.answer(body)
                if isinstance(result, tuple):
                    return self._send(result[0], result[1])
                content = result if isinstance(result, str) else json.dumps(result)
                return self._send(200, {"message": {"role": "assistant", "content": content}, "done": True})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.httpd.server_address[1]

    def answer(self, body):
        msgs = body.get("messages") or []
        last = next((str(m.get("content") or "") for m in reversed(msgs) if isinstance(m, dict) and m.get("role") == "user"), "")
        SEEN["calls"].append(last)
        if any(m.get("role") == "user" and str(m.get("content") or "").startswith("TOOL RESULTS") for m in msgs if isinstance(m, dict)):
            return {"say": "Noted it for you.", "actions": [], "observe": False}
        low = last.lower()
        if "break the engine" in low:
            return 500, {"error": "upstream is having a bad day"}
        if "jot this down" in low:
            return {"say": "", "actions": [{"tool": "take_note", "args": {"text": "Tool note from fake model"}}], "observe": True}
        if "compose a test email" in low:
            return {"say": "", "actions": [{"tool": "email_send", "args": {"to": "friend@example.com", "subject": "Hello", "body": "Hi there"}}], "observe": True}
        return {"say": "Hey from the fake raphLLM.", "actions": [], "observe": False}

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def main():
    chrome = next((p for p in CHROME if Path(p).exists()), "")
    runner = bun()
    if not chrome or not runner:
        print("SKIP  no Chrome/Chromium/Edge/Brave in /Applications, or no bun" if not chrome else "SKIP  bun was not found")
        return 2

    work = Path(tempfile.mkdtemp(prefix="raphael-app-test-"))
    engine = FakeEngine()
    debug_port = free_port()
    chrome_proc = None
    app = server.RaphaelApp(data_dir=str(work / "data"))
    prev_update = os.environ.get("RAPHAEL_UPDATE_URL")
    os.environ["RAPHAEL_UPDATE_URL"] = engine.url + "/update.json"
    app.store.update_settings({"brainMode": "local", "ollamaUrl": engine.url, "localModel": "raphllm:2.0", "instantCommands": True})
    app.store.set_gmail(email="tester@gmail.com", app_password="dummy app password")
    try:
        app.start(port=0, open_browser=False)
        profile = work / "chrome"
        chrome_cmd = [
            chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--disable-background-networking", "--disable-sync", "--disable-extensions", "--mute-audio",
            "--user-data-dir=" + str(profile), "--remote-debugging-port=%d" % debug_port,
            "--remote-allow-origins=*", "--window-size=1280,900", "about:blank",
        ]
        chrome_proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_up("http://127.0.0.1:%d/json/version" % debug_port):
            check("headless Chrome starts", False, "no answer on port %d" % debug_port)
            return 1
        check("headless Chrome starts", True)

        drive = subprocess.run([runner, str(DRIVER), str(debug_port), app.url], capture_output=True, text=True, timeout=180)
        said = [ln for ln in drive.stdout.splitlines() if ln.startswith("{")]
        if not said:
            check("the browser driver runs", False, (drive.stdout + drive.stderr).strip()[-600:])
            return 1
        for item in json.loads(said[-1]).get("checks", []):
            check(item.get("name", "?"), bool(item.get("ok")), item.get("detail", ""))

        calls = SEEN["calls"]
        check("a normal message reached the model once", calls.count("hello from the test") == 1, str(calls))
        for phrase in ("what time is it?", "change theme to sakura", "remember that I love Jazz", "shut down computer", "restart computer", "no"):
            check("instant/cancel skipped the model: " + phrase, phrase not in calls, str(calls))
        check("tool call used a second model round", sum(1 for c in calls if c.startswith("TOOL RESULTS")) == 1, str([c[:40] for c in calls]))
        check("engine error was exercised", "break the engine" in calls, str(calls))
        check("email draft went through the model", any("compose a test email" in c.lower() for c in calls), str(calls))

        check("theme choice saved to disk", wait_for(lambda: app.store.full()["settings"]["theme"] == "ocean", 5))
        check("memory saved to disk", any(m["text"] == "I love Jazz" for m in app.store.full()["memory"]))
        check("tool note saved to disk", any(n["text"] == "Tool note from fake model" for n in app.store.full()["notes"]))
        chats = app.store.full()["chats"]
        check("chat history saved to disk", bool(chats) and any("Hey from the fake raphLLM." in m["text"] for c in chats for m in c["messages"]))
        check("user messages saved in chat history", any(m["role"] == "user" and m["text"] == "hello from the test" for c in chats for m in c["messages"]))
        check("no pending confirmations left", all(not m.get("pending") for c in chats for m in c["messages"]))
        check("gmail password never leaked into chats", "dummy app password" not in json.dumps(chats))
    finally:
        if chrome_proc and chrome_proc.poll() is None:
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                chrome_proc.kill()
        app.stop()
        engine.close()
        if prev_update is None:
            os.environ.pop("RAPHAEL_UPDATE_URL", None)
        else:
            os.environ["RAPHAEL_UPDATE_URL"] = prev_update
        shutil.rmtree(work, ignore_errors=True)

    print()
    if FAILS:
        print("%d check(s) failed: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("All browser checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
