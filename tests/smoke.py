#!/usr/bin/env python3
"""
End-to-end check of host/app.py.

It starts a fake AI provider, starts the gateway against it, then sends the
same requests that the Raphael app sends. Run it with:

    python3 tests/smoke.py
"""

import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATEWAY = ROOT / "host" / "app.py"

SEEN = {}
FAILS = []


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


class FakeProvider(BaseHTTPRequestHandler):
    """Pretends to be OpenRouter / any OpenAI-style chat endpoint."""

    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        SEEN.clear()
        SEEN.update(body)
        SEEN["_auth"] = self.headers.get("Authorization", "")

        last = (body.get("messages") or [{}])[-1].get("content", "")
        if last == "fail-now":
            raw = json.dumps({"error": {"message": "bad key"}}).encode()
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        content = '{"say":"ok","actions":[],"observe":false}'

        raw = json.dumps({
            "choices": [{"message": {"role": "assistant", "content": content},
                         "finish_reason": "stop"}]
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def post(url, body, headers=None, timeout=20):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Content-Type": "application/json", **(headers or {})})
    return urllib.request.urlopen(req, timeout=timeout)


def get(url, headers=None, timeout=20):
    req = urllib.request.Request(url, headers=headers or {})
    return urllib.request.urlopen(req, timeout=timeout)


def head(url, timeout=20):
    req = urllib.request.Request(url, method="HEAD")
    return urllib.request.urlopen(req, timeout=timeout)


def post_raw(url, data, headers=None, timeout=20):
    """Send bytes as they are, so a broken body can be tested."""
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/json", **(headers or {})})
    return urllib.request.urlopen(req, timeout=timeout)


def wait_up(url, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        try:
            get(url, timeout=2).read()
            return True
        except Exception:
            time.sleep(0.15)
    return False


def main():
    fake_port, gate_port = free_port(), free_port()
    fake = ThreadingHTTPServer(("127.0.0.1", fake_port), FakeProvider)
    fake.daemon_threads = True
    threading.Thread(target=fake.serve_forever, daemon=True).start()

    env = dict(os.environ,
               PORT=str(gate_port),
               UPSTREAM_URL="http://127.0.0.1:%d/v1" % fake_port,
               UPSTREAM_KEY="test-key",
               UPSTREAM_MODEL="test/model",
               ADVERTISE_MODEL="gemma2:2b",
               MAX_TOKENS="700")
    log = open(os.devnull, "w")
    proc = subprocess.Popen([sys.executable, str(GATEWAY)], env=env,
                            stdout=log, stderr=log)
    base = "http://127.0.0.1:%d" % gate_port

    try:
        if not wait_up(base + "/healthz"):
            check("gateway started", False)
            return 1

        # 1. the app checks the version
        j = json.loads(get(base + "/api/version").read())
        check("/api/version answers", "version" in j, j)

        # 1b. the desktop apps check for a newer build
        j = json.loads(get(base + "/update.json").read())
        check("/update.json answers", "version" in j, j)

        # 2. the app checks that the model is installed
        j = json.loads(get(base + "/api/tags").read())
        names = [m["name"] for m in j.get("models", [])]
        check("/api/tags lists the app's model first and keeps the old names",
              names[:1] == ["gemma2:2b"] and "deepseek-v4.1-flash-1214" in names, names)

        # 3. the browser asks for permission first (CORS preflight)
        req = urllib.request.Request(base + "/api/chat", method="OPTIONS",
                                     headers={"Origin": "http://127.0.0.1:17655",
                                              "Access-Control-Request-Headers": "content-type"})
        with urllib.request.urlopen(req, timeout=10) as r:
            check("preflight returns 204", r.status == 204, r.status)
            check("preflight allows any origin",
                  r.headers.get("Access-Control-Allow-Origin") == "*",
                  r.headers.get("Access-Control-Allow-Origin"))
            check("preflight allows Content-Type",
                  "content-type" in (r.headers.get("Access-Control-Allow-Headers") or "").lower())

        # 4. the exact body the app sends for a normal chat
        body = {
            "model": "gemma2:2b",
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": "Reply with one JSON object."},
                {"role": "user", "content": "hello"},
            ],
        }
        with post(base + "/api/chat", body) as r:
            check("chat allows the app's origin",
                  r.headers.get("Access-Control-Allow-Origin") == "*")
            j = json.loads(r.read())
        check("chat returns an Ollama-style message",
              j.get("message", {}).get("role") == "assistant", j)
        check("chat returns the model text",
              j.get("message", {}).get("content") == '{"say":"ok","actions":[],"observe":false}', j)
        check("chat says it is done", j.get("done") is True, j)
        check("gateway sends its own key upstream", SEEN.get("_auth") == "Bearer test-key", SEEN.get("_auth"))
        check("gateway maps the model name", SEEN.get("model") == "test/model", SEEN.get("model"))
        check("gateway asks for JSON output",
              SEEN.get("response_format") == {"type": "json_object"}, SEEN.get("response_format"))
        check("gateway passes the temperature",
              abs(float(SEEN.get("temperature", -1)) - 0.2) < 1e-6, SEEN.get("temperature"))
        check("gateway passes the system prompt",
              (SEEN.get("messages") or [{}])[0].get("role") == "system", SEEN.get("messages"))
        check("gateway keeps the token limit", SEEN.get("max_tokens") == 700, SEEN.get("max_tokens"))

        # 5. a bad key upstream becomes a friendly error, not a crash
        try:
            post(base + "/api/chat", dict(body, messages=[{"role": "user", "content": "fail-now"}]))
            check("bad upstream key is reported", False, "no error raised")
        except urllib.error.HTTPError as e:
            j = json.loads(e.read())
            msg = (j.get("error") or {}).get("message", "")
            check("bad upstream key returns 502", e.code == 502, e.code)
            check("bad upstream key explains the key", "key" in msg.lower(), msg)

        # 6. the page a person sees in the browser
        page = get(base + "/").read().decode()
        check("the page opens", "Raphael is online" in page, page[:80])
        check("the page shows the real model", "test/model" in page)
        check("the page shows the app's model", "gemma2:2b" in page)
        check("the page fills every slot", not re.search(r"__[A-Z][A-Z_]*__", page),
              re.findall(r"__[A-Z][A-Z_]*__", page))
        check("the page has the orb", "class=\"orb\"" in page)
        check("the page can copy the address", "id=\"copy\"" in page and "id=\"url\"" in page)

        # 7. a secret path prefix works as a simple password
        j = json.loads(get(base + "/s3cret/api/tags").read())
        check("secret prefix route works", len(j.get("models", [])) > 0, j)
        page2 = get(base + "/s3cret/").read().decode()
        check("the page opens at the secret path", "Raphael is online" in page2)
        check("the copied address keeps the secret path", "127.0.0.1:%d/s3cret/" % gate_port in page2,
              page2[page2.find('id="url"'):][:120])
        check("the page checks the right address", '"/s3cret/api/version"' in page2 or "'/s3cret/api/version'" in page2)

        # 8. the model pull step never blocks setup
        with post(base + "/api/pull", {"model": "gemma2:2b", "stream": True}) as r:
            lines = [json.loads(x) for x in r.read().decode().splitlines() if x.strip()]
        check("pull reports success", lines and lines[-1].get("status") == "success", lines)

        # 9. no key configured -> clear message, server still alive
        proc.terminate()
        proc.wait(timeout=10)
        env2 = dict(env, UPSTREAM_KEY="")
        proc = subprocess.Popen([sys.executable, str(GATEWAY)], env=env2,
                                stdout=log, stderr=log)
        if not wait_up(base + "/healthz"):
            check("gateway restarts without a key", False)
        else:
            j = json.loads(get(base + "/api/tags").read())
            check("setup still passes without a key", len(j.get("models", [])) > 0, j)
            try:
                post(base + "/api/chat", body)
                check("chat without a key is reported", False, "no error")
            except urllib.error.HTTPError as e:
                msg = (json.loads(e.read()).get("error") or {}).get("message", "")
                check("chat without a key explains the key", e.code == 503 and "key" in msg.lower(),
                      "%s %s" % (e.code, msg))

        # 10. MAX_TOKENS=0 means no cap, so the gateway sends no max_tokens
        proc.terminate()
        proc.wait(timeout=10)
        proc = subprocess.Popen([sys.executable, str(GATEWAY)],
                                env=dict(env, MAX_TOKENS="0"),
                                stdout=log, stderr=log)
        if not wait_up(base + "/healthz"):
            check("gateway starts with no token cap", False)
        else:
            post(base + "/api/chat", body).read()
            check("MAX_TOKENS=0 sends no cap upstream",
                  SEEN.get("max_tokens") is None, SEEN.get("max_tokens"))

        # 11. Odd requests never break the server, and the update file is the
        #     one in the repo.
        with head(base + "/update.json") as r:
            check("HEAD /update.json answers", r.status == 200, r.status)
            check("HEAD /update.json sends no body", not r.read(), "a body was sent")
            check("HEAD /update.json is JSON",
                  "application/json" in (r.headers.get("Content-Type") or ""))
        j = json.loads(get(base + "/s3cret/update.json").read())
        check("the secret path serves /update.json too", "version" in j, j)
        local = json.loads((ROOT / "host" / "latest.json").read_text(encoding="utf-8"))
        check("/update.json is host/latest.json", j.get("version") == local.get("version"),
              "%s != %s" % (j.get("version"), local.get("version")))
        for label, fun, want in (
            ("an unknown page is a 404", lambda: get(base + "/api/nope"), 404),
            ("a file request is not the page", lambda: get(base + "/favicon.ico"), 404),
            ("no messages is a 400", lambda: post(base + "/api/chat", {"model": "gemma2:2b"}), 400),
            ("a broken body is a 400", lambda: post_raw(base + "/api/chat", b"{oops"), 400),
            ("a JSON list is a 400", lambda: post_raw(base + "/api/chat", b"[1,2,3]"), 400),
            ("a 3 MB body is a 413", lambda: post_raw(base + "/api/chat", b"{\"x\":\"" + b"a" * 3_000_000 + b"\"}"), 413),
        ):
            try:
                fun()
                check(label, False, "no error raised")
            except urllib.error.HTTPError as e:
                raw = e.read()
                ok = e.code == want
                try:
                    ok = ok and "message" in (json.loads(raw).get("error") or {})
                except ValueError:
                    ok = False
                check(label, ok, "%s %s" % (e.code, raw[:80]))
        alive = json.loads(get(base + "/healthz").read())
        check("the server is still awake after odd requests", alive.get("ok") is True, alive)
        blank = get(base + "/?utm=x").read().decode()
        check("the page still opens with a query string", "Raphael is online" in blank)

        # 12. ALLOWED_ORIGINS with a list lets one site in and keeps others out.
        proc.terminate()
        proc.wait(timeout=10)
        proc = subprocess.Popen([sys.executable, str(GATEWAY)],
                                env=dict(env, ALLOWED_ORIGINS="http://one.example, http://two.example"),
                                stdout=log, stderr=log)
        if not wait_up(base + "/healthz"):
            check("gateway starts with a list of sites", False)
        else:
            req = urllib.request.Request(base + "/api/tags", headers={"Origin": "http://one.example"})
            with urllib.request.urlopen(req, timeout=10) as r:
                check("a listed site is allowed",
                      r.headers.get("Access-Control-Allow-Origin") == "http://one.example",
                      r.headers.get("Access-Control-Allow-Origin"))
                check("an allowed site gets Vary: Origin",
                      "origin" in (r.headers.get("Vary") or "").lower(), r.headers.get("Vary"))
            req = urllib.request.Request(base + "/api/tags", headers={"Origin": "http://evil.example"})
            with urllib.request.urlopen(req, timeout=10) as r:
                check("a site that is not listed gets no permission",
                      r.headers.get("Access-Control-Allow-Origin") is None,
                      r.headers.get("Access-Control-Allow-Origin"))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        fake.shutdown()
        log.close()

    print()
    if FAILS:
        print("%d check(s) failed: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
