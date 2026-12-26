#!/usr/bin/env python3
"""raphLLM gateway: one identity, a hosted primary, and two fallbacks. Standard-library Python only."""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

try:
    from .page import render as render_page
except (ImportError, SyntaxError):
    try:
        from page import render as render_page
    except (ImportError, SyntaxError):
        def render_page(model="", engine="", provider="", key_set=False, uptime=0,
                        url="", api="", version="", fallbacks=None):
            return "<!doctype html><title>raphLLM</title><p>%s</p>" % (model or engine)

UPSTREAM_URL = os.environ.get("UPSTREAM_URL", "https://openrouter.ai/api/v1").rstrip("/")
UPSTREAM_KEY = (os.environ.get("UPSTREAM_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
UPSTREAM_MODEL = os.environ.get("UPSTREAM_MODEL", "z-ai/glm-5.3:free").strip() or "z-ai/glm-5.3:free"
DEFAULT_FALLBACKS = ("google/gemma-4-31b-it:free", "prime-intellect/intellect-4:free")
if "UPSTREAM_FALLBACKS" in os.environ:
    _fallback_list = [part.strip() for part in os.environ.get("UPSTREAM_FALLBACKS", "").split(",") if part.strip()]
else:
    _fallback_list = list(DEFAULT_FALLBACKS)
UPSTREAM_FALLBACKS = [name for name in dict.fromkeys(_fallback_list) if name != UPSTREAM_MODEL]
UPSTREAM_MODELS = [UPSTREAM_MODEL] + UPSTREAM_FALLBACKS
ADVERTISE_MODEL = os.environ.get("ADVERTISE_MODEL", "raphllm:2.0").strip() or "raphllm:2.0"

try:
    MAX_TOKENS = max(0, int(os.environ.get("MAX_TOKENS", "0")))
except ValueError:
    MAX_TOKENS = 0
try:
    UPSTREAM_TIMEOUT = max(1.0, float(os.environ.get("UPSTREAM_TIMEOUT", "15")))
except ValueError:
    UPSTREAM_TIMEOUT = 15.0
try:
    PORT = int(os.environ.get("PORT", "8080"))
except ValueError:
    PORT = 8080

JSON_MODE = os.environ.get("JSON_MODE", "1").strip().lower() not in ("0", "false", "no", "off")
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").strip()
VERSION = "raphael-host 2.1"
STARTED = time.time()
RELEASE_PAGE = "https://github.com/idrxppsycho/Raphael/releases/latest"


class GatewayError(Exception):
    def __init__(self, status, message, retryable=False):
        super().__init__(message)
        self.status = status
        self.message = message
        self.retryable = retryable


def _clean_messages(raw):
    out = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        if role not in ("system", "user", "assistant"):
            role = "user"
        content = item.get("content")
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False) if content else ""
        if content.strip():
            out.append({"role": role, "content": content})
    return out


def _to_openai(body):
    messages = _clean_messages(body.get("messages"))
    if not messages:
        raise GatewayError(400, "The request had no messages.")
    options = body.get("options") if isinstance(body.get("options"), dict) else {}
    try:
        temperature = float(options.get("temperature", 0.7))
    except (TypeError, ValueError):
        temperature = 0.7
    temperature = max(0.0, min(2.0, temperature))
    payload = {
        "model": UPSTREAM_MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if MAX_TOKENS > 0:
        payload["max_tokens"] = MAX_TOKENS
    if body.get("format") == "json" and JSON_MODE:
        payload["response_format"] = {"type": "json_object"}
    return payload


def _explain(code, raw):
    detail = ""
    try:
        data = json.loads(raw)
        err = data.get("error")
        detail = err.get("message", "") if isinstance(err, dict) else str(err or "")
    except Exception:
        detail = raw
    detail = " ".join(str(detail).split())[:200]
    if code in (401, 403):
        return "The model key on the server is wrong or has no access. Check UPSTREAM_KEY."
    if code == 402:
        return "The model account has no credit left. Add credit, then try again."
    if code == 404:
        return "The model service does not know that model. Check UPSTREAM_MODEL or UPSTREAM_FALLBACKS."
    if code == 429:
        return "Every hosted model is busy, rate-limited, or out of free daily quota. Try again later, or switch to Local mode in Settings \u2192 Advanced."
    if code >= 500:
        return "The model service had a problem. Try again in a moment."
    return "The model service refused the request" + (": " + detail if detail else ".")


def _ask_one(model, payload):
    want_json = "response_format" in payload
    for attempt in (1, 2):
        body = dict(payload)
        body["model"] = model
        if attempt == 2:
            body.pop("response_format", None)
        req = urllib.request.Request(
            UPSTREAM_URL + "/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": "Bearer " + UPSTREAM_KEY,
                "User-Agent": "raphael-host/2.1",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")
            except Exception:
                pass
            if (exc.code == 400 and want_json and attempt == 1
                    and "response_format" in detail.lower()):
                continue
            retryable = exc.code not in (401, 402, 403)
            raise GatewayError(502, _explain(exc.code, detail), retryable=retryable)
        except urllib.error.URLError as exc:
            raise GatewayError(504, "I cannot reach the model service. Check UPSTREAM_URL. (%s)" % exc.reason, retryable=True)
        except (TimeoutError, OSError):
            raise GatewayError(504, "The model service did not answer in time. Try again.", retryable=True)
        try:
            data = json.loads(raw or "{}")
        except ValueError:
            raise GatewayError(502, "The model service sent an answer that could not be read.", retryable=True)
        choices = data.get("choices") or []
        if not choices:
            raise GatewayError(502, "The model service sent an empty answer.", retryable=True)
        first = choices[0] if isinstance(choices[0], dict) else {}
        message = first.get("message") if isinstance(first.get("message"), dict) else {}
        content = message.get("content")
        if content is None:
            content = ""
        if not isinstance(content, str):
            content = str(content)
        if not content.strip():
            raise GatewayError(502, "The model returned no text.", retryable=True)
        if want_json:
            try:
                json.loads(content)
            except ValueError:
                raise GatewayError(502, "The model did not send valid JSON.", retryable=True)
        return content, first.get("finish_reason") or "stop"
    raise GatewayError(502, "The model service refused the request.")


def _ask_upstream(payload):
    last = None
    tried = 0
    for model in UPSTREAM_MODELS:
        tried += 1
        try:
            return _ask_one(model, payload)
        except GatewayError as exc:
            last = exc
            if not exc.retryable:
                raise
    if tried > 1:
        raise GatewayError(last.status, "%s (tried all %d raphLLM engines)." % (last.message, tried))
    raise last


def _model_names():
    names = [ADVERTISE_MODEL]
    if ":" not in ADVERTISE_MODEL:
        names.append(ADVERTISE_MODEL + ":latest")
    names.extend(["raphllm", "raphllm:latest", "glm-5.3", "glm-5.3:latest"])
    return list(dict.fromkeys(names))


class Handler(BaseHTTPRequestHandler):
    server_version = "RaphaelHost/2.1"
    protocol_version = "HTTP/1.0"

    def _cors(self):
        origin = self.headers.get("Origin") or ""
        if ALLOWED_ORIGINS == "*":
            self.send_header("Access-Control-Allow-Origin", "*")
            return
        allowed = [item.strip() for item in ALLOWED_ORIGINS.split(",") if item.strip()]
        if origin and origin in allowed:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _send(self, code, raw, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self._cors()
        self.end_headers()
        if raw:
            self.wfile.write(raw)

    def _json(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(code, raw, "application/json; charset=utf-8")

    def _html(self, code, text):
        self._send(code, text.encode("utf-8"), "text/html; charset=utf-8")

    def _error(self, exc):
        self._json(exc.status, {"error": {"message": exc.message}})

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        if length > 2_000_000:
            try:
                self.rfile.read(min(length, 8_000_000))
            except Exception:
                pass
            raise GatewayError(413, "The request is too large.")
        raw = self.rfile.read(length)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            raise GatewayError(400, "The request was not valid JSON.")
        if not isinstance(body, dict):
            raise GatewayError(400, "The request was not a JSON object.")
        return body

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    @staticmethod
    def _split(path):
        p = urlparse(path).path.rstrip("/") or "/"
        if p == "/update.json" or (p.endswith("/update.json") and "/api" not in p):
            prefix = p[:-len("/update.json")]
            return "/update.json", prefix.rstrip("/")
        for name in ("/api/version", "/api/tags", "/api/chat", "/api/pull", "/healthz"):
            if p == name:
                return name, ""
            if p.endswith(name):
                prefix = p[:-len(name)]
                if prefix and "/api" not in prefix:
                    return name, prefix.rstrip("/")
        if p == "/":
            return "/", ""
        if "/api" in p or "." in p.rsplit("/", 1)[-1]:
            return p, ""
        return "/", p

    def _status_page(self, prefix=""):
        host = self.headers.get("Host") or "127.0.0.1:%d" % PORT
        proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        if proto not in ("http", "https"):
            proto = "http"
        return render_page(
            model=ADVERTISE_MODEL,
            engine=UPSTREAM_MODEL,
            fallbacks=UPSTREAM_FALLBACKS,
            provider=urlparse(UPSTREAM_URL).netloc or UPSTREAM_URL,
            key_set=bool(UPSTREAM_KEY),
            uptime=time.time() - STARTED,
            url="%s://%s%s/" % (proto, host, prefix),
            api=prefix + "/api/version",
            version=VERSION,
        )

    def _update_json(self):
        here = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(here, "latest.json"), "r", encoding="utf-8") as handle:
                return self._json(200, json.load(handle))
        except (OSError, ValueError):
            return self._json(404, {"error": {"message": "No update file yet."}})

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        route, _ = self._split(self.path)
        is_page = route == "/"
        ok = route in ("/healthz", "/api/version", "/api/tags", "/update.json") or is_page
        self.send_response(200 if ok else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8" if is_page else "application/json; charset=utf-8")
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()

    def do_GET(self):
        route, prefix = self._split(self.path)
        try:
            if route == "/update.json":
                return self._update_json()
            if route == "/api/version":
                return self._json(200, {"version": VERSION})
            if route == "/healthz":
                return self._json(200, {
                    "ok": True,
                    "key": bool(UPSTREAM_KEY),
                    "model": ADVERTISE_MODEL,
                    "engine": UPSTREAM_MODEL,
                    "fallbacks": UPSTREAM_FALLBACKS,
                    "version": "2.0",
                })
            if route == "/api/tags":
                stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(STARTED))
                return self._json(200, {"models": [
                    {
                        "name": name,
                        "model": name,
                        "size": 0,
                        "digest": "hosted",
                        "modified_at": stamp,
                        "details": {"family": "hosted", "parameter_size": "remote"},
                    }
                    for name in _model_names()
                ]})
            if route == "/":
                return self._html(200, self._status_page(prefix))
            return self._json(404, {"error": {"message": "No such page."}})
        except GatewayError as exc:
            return self._error(exc)
        except Exception as exc:
            return self._json(500, {"error": {"message": "Server problem: %s" % exc}})

    def do_POST(self):
        route, _ = self._split(self.path)
        try:
            if route == "/api/pull":
                return self._pull()
            if route == "/api/chat":
                return self._chat()
            return self._json(404, {"error": {"message": "No such page."}})
        except GatewayError as exc:
            return self._error(exc)
        except Exception as exc:
            return self._json(500, {"error": {"message": "Server problem: %s" % exc}})

    def _pull(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self._cors()
        self.end_headers()
        for pct, status in ((0, "pulling manifest"), (100, "success")):
            line = {"status": status, "total": 1, "completed": pct}
            self.wfile.write((json.dumps(line) + "\n").encode("utf-8"))
            self.wfile.flush()
        self.close_connection = True

    def _chat(self):
        body = self._body()
        if not UPSTREAM_KEY:
            raise GatewayError(503, "The server has no model key yet. Set UPSTREAM_KEY in the server settings, then try again.")
        payload = _to_openai(body)
        content, finish = _ask_upstream(payload)
        return self._json(200, {
            "model": ADVERTISE_MODEL,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            "message": {"role": "assistant", "content": content},
            "done": True,
            "done_reason": finish,
        })


def main():
    if not UPSTREAM_KEY:
        print("WARNING: UPSTREAM_KEY is not set. Set it in the server settings to answer chats.", file=sys.stderr)
    print("%s on port %d" % (VERSION, PORT), file=sys.stderr)
    fallbacks = ", ".join(UPSTREAM_FALLBACKS) or "none"
    print("model: %s -> %s (fallbacks: %s) (%s)" % (ADVERTISE_MODEL, UPSTREAM_MODEL, fallbacks, UPSTREAM_URL), file=sys.stderr)
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    httpd.daemon_threads = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped", file=sys.stderr)


if __name__ == "__main__":
    main()
