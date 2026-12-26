#!/usr/bin/env python3
"""End-to-end checks for the raphLLM gateway."""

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
LATEST = json.loads((ROOT / "host" / "latest.json").read_text(encoding="utf-8"))
FAILS = []
UPSTREAM_CALLS = []
PROCS = []
FORBIDDEN_ENV = {
    "PORT", "UPSTREAM_URL", "UPSTREAM_KEY", "OPENROUTER_API_KEY", "UPSTREAM_MODEL", "UPSTREAM_FALLBACKS",
    "ADVERTISE_MODEL", "MAX_TOKENS", "UPSTREAM_TIMEOUT", "JSON_MODE", "ALLOWED_ORIGINS",
}
PRIMARY = "z-ai/glm-5.3:free"
FALLBACK1 = "google/gemma-4-31b-it:free"
FALLBACK2 = "prime-intellect/intellect-4:free"


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (("  -> " + str(detail)[:300]) if not ok and detail != "" else ""))
    if not ok:
        FAILS.append(name)


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class FakeProvider(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except OSError:
            pass

    def _chat(self, content):
        self._send(200, {"choices": [{
            "message": {"role": "assistant", "content": content},
            "finish_reason": "stop",
        }]})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        if not self.path.endswith("/chat/completions"):
            return self._send(404, {"error": {"message": "not found"}})
        UPSTREAM_CALLS.append({"body": body, "auth": self.headers.get("Authorization", "")})
        messages = body.get("messages") or []
        last = str(messages[-1].get("content", "")) if messages else ""
        model = str(body.get("model") or "")
        if last == "bad-key":
            return self._send(401, {"error": {"message": "bad key"}})
        if last == "bad-billing":
            return self._send(402, {"error": {"message": "no credit"}})
        if last == "bad-forbidden":
            return self._send(403, {"error": {"message": "forbidden"}})
        if last == "slow-primary":
            if model == PRIMARY:
                time.sleep(1.5)
                return self._chat('{"say":"slow primary","actions":[],"observe":false}')
            return self._chat('{"say":"fallback after timeout","actions":[],"observe":false}')
        if last == "busy":
            return self._send(429, {"error": {"message": "rate limit"}})
        if last == "fallback-one":
            if model == PRIMARY:
                return self._send(503, {"error": {"message": "primary down"}})
            return self._chat('{"say":"fallback one","actions":[],"observe":false}')
        if last == "fallback-two":
            if model in (PRIMARY, FALLBACK1):
                return self._send(429, {"error": {"message": "rate limit"}})
            return self._chat('{"say":"fallback two","actions":[],"observe":false}')
        if last == "fallback-order":
            if model == PRIMARY:
                return self._send(404, {"error": {"message": "model not found"}})
            if model == FALLBACK1:
                return self._send(500, {"error": {"message": "upstream down"}})
            return self._chat('{"say":"fallback order","actions":[],"observe":false}')
        if last == "five":
            return self._send(500, {"error": {"message": "upstream down"}})
        if last == "bad-json":
            return self._chat("not json at all")
        if last == "empty-text":
            return self._chat("")
        if last == "retry-json":
            if "response_format" in body:
                return self._send(400, {"error": {"message": "response_format is not supported"}})
            return self._chat('{"say":"retried","actions":[],"observe":false}')
        return self._chat('{"say":"ok","actions":[],"observe":false}')


def clean_env(extra=None):
    env = {key: value for key, value in os.environ.items() if key not in FORBIDDEN_ENV}
    env.update({"UPSTREAM_KEY": "test-key", "UPSTREAM_TIMEOUT": "10"})
    if extra:
        env.update(extra)
    return env


def start_gateway(fake_port, **overrides):
    port = free_port()
    env = clean_env({
        "PORT": str(port),
        "UPSTREAM_URL": "http://127.0.0.1:%d/v1" % fake_port,
    })
    env.update(overrides)
    proc = subprocess.Popen(
        [sys.executable, "-u", str(GATEWAY)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    PROCS.append(proc)
    base = "http://127.0.0.1:%d" % port
    deadline = time.time() + 12
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("gateway exited with code %s" % proc.returncode)
        try:
            with urllib.request.urlopen(base + "/healthz", timeout=1) as resp:
                resp.read()
            return proc, base, port
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("gateway did not start at " + base)


def stop_gateway(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def call(method, url, body=None, headers=None, timeout=20):
    data = None
    request_headers = {"Content-Type": "application/json"}
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    if headers:
        request_headers.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=request_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def as_json(raw):
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def chat_body(last="hello", **overrides):
    body = {
        "model": "gemma2:2b",
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2},
        "messages": [
            {"role": "system", "content": "Reply with one JSON object."},
            {"role": "user", "content": last},
        ],
    }
    body.update(overrides)
    return body


def main():
    fake_port = free_port()
    fake = ThreadingHTTPServer(("127.0.0.1", fake_port), FakeProvider)
    fake.daemon_threads = True
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    proc = None
    try:
        proc, base, gate_port = start_gateway(fake_port, MAX_TOKENS="700")

        status, _, raw = call("GET", base + "/api/version")
        check("/api/version answers", status == 200 and as_json(raw) == {"version": "raphael-host 2.0"}, (status, raw[:100]))

        status, _, raw = call("GET", base + "/api/tags")
        data = as_json(raw) or {}
        models = data.get("models") or []
        names = [item.get("name") for item in models]
        need = {"raphllm:2.0", "raphllm", "raphllm:latest", "glm-5.3", "glm-5.3:latest"}
        check("/api/tags lists the raphLLM identity and aliases", status == 200 and need.issubset(set(names)), names)
        check("/api/tags has no duplicate names", len(names) == len(set(names)), names)
        first = models[0] if models else {}
        check("/api/tags items have Ollama fields",
              first.get("name") == first.get("model") == "raphllm:2.0"
              and first.get("size") == 0 and first.get("digest") == "hosted"
              and bool(first.get("modified_at"))
              and (first.get("details") or {}).get("family") == "hosted", first)

        status, _, raw = call("GET", base + "/healthz")
        health = as_json(raw) or {}
        check("/healthz reports raphLLM, its primary and two fallbacks",
              status == 200 and health.get("ok") is True and health.get("key") is True
              and health.get("model") == "raphllm:2.0"
              and health.get("engine") == PRIMARY
              and health.get("fallbacks") == [FALLBACK1, FALLBACK2]
              and health.get("version") == "2.0", health)

        status, headers, raw = call("GET", base + "/update.json")
        update = as_json(raw) or {}
        check("/update.json serves host/latest.json",
              status == 200 and update == LATEST and update.get("version") == "2.0.0", update)
        check("release links point at v2.0.0",
              all(("v2.0.0/" + name) in update.get(key, "")
                  for key, name in (("mac", "Raphael.dmg"), ("win", "Raphael.exe"), ("win_setup", "RaphaelSetup.exe"))),
              update)
        status, headers, raw = call("HEAD", base + "/update.json")
        check("HEAD /update.json answers with no body",
              status == 200 and raw == b"" and "application/json" in (headers.get("Content-Type") or ""), (status, raw[:30]))
        status, _, raw = call("GET", base + "/s3cret/update.json")
        check("secret path serves update.json", status == 200 and (as_json(raw) or {}).get("version") == "2.0.0", raw[:80])

        status, headers, raw = call("GET", base + "/")
        page = raw.decode("utf-8", "replace")
        check("status page opens", status == 200 and "text/html" in (headers.get("Content-Type") or ""), status)
        check("status page names raphLLM, primary, fallbacks and provider",
              "raphLLM is awake" in page and "raphllm:2.0" in page
              and PRIMARY in page and FALLBACK1 in page and FALLBACK2 in page
              and "Fallback 1" in page and "Fallback 2" in page
              and ("127.0.0.1:%d" % fake_port) in page,
              "missing page facts")
        check("status page explains raphLLM, privacy and quota honestly",
              "not trained weights" in page.lower() and "qwen3.5:4b" in page
              and "hosted upstream with two fallbacks" in page and "a weight-trained raphLLM is the goal one day" in page
              and "daily cap" in page.lower() and "Local mode" in page,
              "page copy missing honest claims")
        check("status page links the repository", "github.com/idrxppsycho/Raphael" in page)
        check("status page fills every placeholder", not re.search(r"__[A-Z][A-Z_]*__", page),
              re.findall(r"__[A-Z][A-Z_]*__", page))

        opt_headers = {"Origin": "http://127.0.0.1:17755", "Access-Control-Request-Headers": "content-type"}
        status, headers, raw = call("OPTIONS", base + "/api/chat", headers=opt_headers)
        check("preflight returns 204", status == 204, status)
        check("preflight allows any origin", headers.get("Access-Control-Allow-Origin") == "*", headers.get("Access-Control-Allow-Origin"))
        check("preflight announces methods and headers",
              "POST" in (headers.get("Access-Control-Allow-Methods") or "")
              and "content-type" in (headers.get("Access-Control-Allow-Headers") or "").lower(),
              dict(headers))

        UPSTREAM_CALLS.clear()
        body = chat_body("hello")
        status, headers, raw = call("POST", base + "/api/chat", body, headers={"Origin": "http://127.0.0.1:17755"})
        reply = as_json(raw) or {}
        check("chat allows the app origin", headers.get("Access-Control-Allow-Origin") == "*", headers.get("Access-Control-Allow-Origin"))
        check("chat returns an Ollama-style raphLLM message",
              status == 200 and reply.get("model") == "raphllm:2.0"
              and (reply.get("message") or {}).get("role") == "assistant"
              and (reply.get("message") or {}).get("content") == '{"say":"ok","actions":[],"observe":false}'
              and reply.get("done") is True and reply.get("done_reason") == "stop", reply)
        sent = UPSTREAM_CALLS[0] if UPSTREAM_CALLS else {"body": {}, "auth": ""}
        check("gateway makes exactly one upstream call", len(UPSTREAM_CALLS) == 1, len(UPSTREAM_CALLS))
        check("gateway sends its key upstream", sent.get("auth") == "Bearer test-key", sent.get("auth"))
        check("gateway maps to the primary upstream model",
              sent["body"].get("model") == PRIMARY, sent["body"].get("model"))
        check("gateway asks for JSON mode", sent["body"].get("response_format") == {"type": "json_object"},
              sent["body"].get("response_format"))
        check("gateway passes temperature and token cap",
              abs(float(sent["body"].get("temperature", -1)) - 0.2) < 1e-6
              and sent["body"].get("max_tokens") == 700, sent["body"])
        check("gateway passes system and user messages",
              [m.get("role") for m in sent["body"].get("messages", [])] == ["system", "user"]
              and sent["body"]["messages"][0].get("content") == "Reply with one JSON object.",
              sent["body"].get("messages"))

        UPSTREAM_CALLS.clear()
        mixed = {
            "format": "json",
            "options": {"temperature": 9},
            "messages": [
                {"role": "system", "content": "sys"},
                {"role": "tool", "content": "not a real role"},
                {"role": "user", "content": {"nested": 1}},
            ],
        }
        status, _, raw = call("POST", base + "/api/chat", mixed)
        sent = UPSTREAM_CALLS[0]["body"] if UPSTREAM_CALLS else {}
        check("chat cleans roles, stringifies content and clamps temperature",
              status == 200
              and [m.get("role") for m in sent.get("messages", [])] == ["system", "user", "user"]
              and sent["messages"][1].get("content") == "not a real role"
              and sent["messages"][2].get("content") == '{"nested": 1}'
              and sent.get("temperature") == 2.0, sent)

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="retry-json"))
        reply = as_json(raw) or {}
        check("JSON mode retries once without response_format on HTTP 400",
              status == 200 and (reply.get("message") or {}).get("content") == '{"say":"retried","actions":[],"observe":false}'
              and len(UPSTREAM_CALLS) == 2
              and "response_format" in UPSTREAM_CALLS[0]["body"]
              and "response_format" not in UPSTREAM_CALLS[1]["body"]
              and all(c["body"].get("model") == PRIMARY for c in UPSTREAM_CALLS),
              (status, [c["body"].get("model") for c in UPSTREAM_CALLS], reply))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="fallback-one"))
        reply = as_json(raw) or {}
        check("a down primary falls back to fallback 1 in order",
              status == 200 and (reply.get("message") or {}).get("content") == '{"say":"fallback one","actions":[],"observe":false}'
              and [c["body"].get("model") for c in UPSTREAM_CALLS] == [PRIMARY, FALLBACK1],
              (status, [c["body"].get("model") for c in UPSTREAM_CALLS], reply))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="fallback-two"))
        reply = as_json(raw) or {}
        check("a busy primary and fallback 1 fall through to fallback 2",
              status == 200 and (reply.get("message") or {}).get("content") == '{"say":"fallback two","actions":[],"observe":false}'
              and [c["body"].get("model") for c in UPSTREAM_CALLS] == [PRIMARY, FALLBACK1, FALLBACK2],
              (status, [c["body"].get("model") for c in UPSTREAM_CALLS], reply))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="fallback-order"))
        reply = as_json(raw) or {}
        check("404 and 5xx both fall through to the next engine",
              status == 200 and (reply.get("message") or {}).get("content") == '{"say":"fallback order","actions":[],"observe":false}'
              and [c["body"].get("model") for c in UPSTREAM_CALLS] == [PRIMARY, FALLBACK1, FALLBACK2],
              (status, [c["body"].get("model") for c in UPSTREAM_CALLS], reply))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="bad-json"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("invalid JSON tries every engine, then gives a friendly 502",
              status == 502 and "JSON" in msg and "tried all 3" in msg and len(UPSTREAM_CALLS) == 3,
              (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="busy"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("all engines busy returns one friendly 502 after three tries",
              status == 502 and ("busy" in msg.lower() or "limit" in msg.lower())
              and "tried all 3" in msg and len(UPSTREAM_CALLS) == 3,
              (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="bad-key"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("an upstream 401 explains the key and does not fall back",
              status == 502 and "key" in msg.lower() and len(UPSTREAM_CALLS) == 1,
              (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="bad-billing"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("an upstream 402 does not fall back",
              status == 502 and len(UPSTREAM_CALLS) == 1, (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="bad-forbidden"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("an upstream 403 explains the key and does not fall back",
              status == 502 and "key" in msg.lower() and len(UPSTREAM_CALLS) == 1,
              (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="five"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("an upstream 5xx tries every engine, then gives a friendly 502",
              status == 502 and "problem" in msg.lower() and "tried all 3" in msg and len(UPSTREAM_CALLS) == 3,
              (status, msg, len(UPSTREAM_CALLS)))

        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="empty-text"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("empty model text tries every engine, then gives a friendly 502",
              status == 502 and "no text" in msg.lower() and "tried all 3" in msg and len(UPSTREAM_CALLS) == 3,
              (status, msg, len(UPSTREAM_CALLS)))

        for label, payload, want in (
            ("no messages is a 400", {"model": "raphllm:2.0"}, 400),
            ("broken JSON is a 400", b"{oops", 400),
            ("a JSON list is a 400", b"[1,2,3]", 400),
            ("a 3 MB body is a 413", b'{"x":"' + b"a" * 3_000_000 + b'"}', 413),
        ):
            status, _, raw = call("POST", base + "/api/chat", payload)
            err = as_json(raw) or {}
            check(label, status == want and isinstance((err.get("error") or {}).get("message"), str), (status, raw[:100]))

        status, _, raw = call("GET", base + "/api/nope")
        check("unknown API path is a 404", status == 404 and "error" in (as_json(raw) or {}), status)
        status, _, raw = call("GET", base + "/favicon.ico")
        check("a file request is not the page", status == 404, status)

        status, _, raw = call("GET", base + "/s3cret/api/tags")
        names = [item.get("name") for item in ((as_json(raw) or {}).get("models") or [])]
        check("secret prefix reaches API routes", status == 200 and "raphllm:2.0" in names, names)
        status, _, raw = call("GET", base + "/s3cret/")
        secret_page = raw.decode("utf-8", "replace")
        check("secret prefix page uses its own API path",
              status == 200 and 'data-api="/s3cret/api/version"' in secret_page
              and ("127.0.0.1:%d/s3cret/" % gate_port) in secret_page, "bad secret page")
        status, _, raw = call("POST", base + "/s3cret/api/chat", chat_body("hello"))
        check("secret prefix serves chat", status == 200 and (as_json(raw) or {}).get("model") == "raphllm:2.0", raw[:100])

        status, headers, raw = call("POST", base + "/api/pull", {"model": "raphllm:2.0", "stream": True})
        lines = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
        check("/api/pull streams manifest then success",
              status == 200 and len(lines) >= 2
              and lines[0].get("status") == "pulling manifest" and lines[-1].get("status") == "success"
              and lines[-1].get("completed") == 100, lines)
        status, headers, raw = call("GET", base + "/healthz")
        check("server is alive after odd requests", status == 200 and (as_json(raw) or {}).get("ok") is True, raw[:80])

        stop_gateway(proc)
        proc, base, gate_port = start_gateway(
            fake_port, MAX_TOKENS="0", ALLOWED_ORIGINS="https://one.example, https://two.example")
        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body("hello"))
        sent = UPSTREAM_CALLS[0]["body"] if UPSTREAM_CALLS else {}
        check("MAX_TOKENS=0 sends no token cap", status == 200 and "max_tokens" not in sent, sent.get("max_tokens"))
        status, headers, raw = call("GET", base + "/healthz", headers={"Origin": "https://one.example"})
        check("a listed origin is allowed",
              headers.get("Access-Control-Allow-Origin") == "https://one.example"
              and "origin" in (headers.get("Vary") or "").lower(), dict(headers))
        status, headers, raw = call("GET", base + "/healthz", headers={"Origin": "https://evil.example"})
        check("an unlisted origin gets no permission", headers.get("Access-Control-Allow-Origin") is None,
              headers.get("Access-Control-Allow-Origin"))

        stop_gateway(proc)
        proc, base, gate_port = start_gateway(fake_port, UPSTREAM_FALLBACKS="")
        status, _, raw = call("GET", base + "/healthz")
        health = as_json(raw) or {}
        check("UPSTREAM_FALLBACKS='' disables fallbacks", status == 200 and health.get("fallbacks") == [], health)
        status, _, raw = call("GET", base + "/")
        page = raw.decode("utf-8", "replace")
        check("status page shows no fallbacks when disabled",
              "hosted upstream with no fallbacks" in page and "<b>none</b>" in page
              and "Fallbacks <b>0</b>" in page and "If an engine is busy" not in page,
              "missing zero fallback facts")
        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="busy"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("with fallbacks disabled a busy engine is tried once",
              status == 502 and len(UPSTREAM_CALLS) == 1 and "tried all" not in msg,
              (status, msg, len(UPSTREAM_CALLS)))

        stop_gateway(proc)
        proc, base, gate_port = start_gateway(fake_port, UPSTREAM_FALLBACKS=FALLBACK1)
        status, _, raw = call("GET", base + "/healthz")
        health = as_json(raw) or {}
        check("UPSTREAM_FALLBACKS can set one custom fallback", status == 200 and health.get("fallbacks") == [FALLBACK1], health)
        status, _, raw = call("GET", base + "/")
        page = raw.decode("utf-8", "replace")
        check("status page reflects a custom fallback count",
              "hosted upstream with one fallback" in page and "Fallback 1" in page
              and FALLBACK1 in page and "Fallback 2" not in page, "bad one fallback facts")
        UPSTREAM_CALLS.clear()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="fallback-one"))
        check("a custom fallback chain answers under the same identity",
              status == 200 and [c["body"].get("model") for c in UPSTREAM_CALLS] == [PRIMARY, FALLBACK1]
              and (as_json(raw) or {}).get("model") == "raphllm:2.0",
              (status, [c["body"].get("model") for c in UPSTREAM_CALLS], raw[:100]))

        stop_gateway(proc)
        proc, base, gate_port = start_gateway(fake_port, UPSTREAM_TIMEOUT="0.5")
        UPSTREAM_CALLS.clear()
        began = time.time()
        status, _, raw = call("POST", base + "/api/chat", chat_body(last="slow-primary"))
        elapsed = time.time() - began
        reply = as_json(raw) or {}
        check("a stalled primary times out and hands off to fallback 1",
              status == 200 and (reply.get("message") or {}).get("content") == '{"say":"fallback after timeout","actions":[],"observe":false}'
              and [c["body"].get("model") for c in UPSTREAM_CALLS] == [PRIMARY, FALLBACK1]
              and 0.4 <= elapsed < 1.2,
              (status, round(elapsed, 2), [c["body"].get("model") for c in UPSTREAM_CALLS], reply))

        stop_gateway(proc)
        proc, base, gate_port = start_gateway(fake_port, UPSTREAM_KEY="", OPENROUTER_API_KEY="")
        status, _, raw = call("GET", base + "/healthz")
        health = as_json(raw) or {}
        check("server starts without a key and says so", status == 200 and health.get("key") is False, health)
        status, _, raw = call("POST", base + "/api/chat", chat_body("hello"))
        msg = ((as_json(raw) or {}).get("error") or {}).get("message", "")
        check("chat without a key gives a clear 503",
              status == 503 and "key" in msg.lower(), (status, msg))
    finally:
        for item in PROCS:
            stop_gateway(item)
        fake.shutdown()
        fake.server_close()

    print()
    if FAILS:
        print("%d check(s) failed: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
