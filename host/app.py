#!/usr/bin/env python3
"""
Raphael model gateway.

The Raphael app talks to an Ollama server on the local machine. This small
server does the same job, but it answers with a hosted model, so nobody has to
install Ollama or download a 1.6 GB model.

It speaks the parts of the Ollama API that the app uses:

    GET  /api/version   the app checks that the model server is alive
    GET  /api/tags      the app checks that the model is installed
    POST /api/pull      the app asks for the model (always "success" here)
    POST /api/chat      the real work

Start it:

    UPSTREAM_KEY=sk-... python3 app.py

Only Python 3.9+ is needed. There is nothing to install.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

try:                       # when this file is imported as part of a package
    from .page import render as render_page
except (ImportError, SyntaxError):   # when it is run as a plain script
    try:
        from page import render as render_page
    except (ImportError, SyntaxError):   # page.py missing or half sent
        def render_page(model="", **_):
            """A plain page, so a missing page.py cannot stop the server."""
            esc = (str(model).replace("&", "&amp;").replace("<", "&lt;")
                   .replace(">", "&gt;").replace('"', "&quot;"))
            return (
                "<!doctype html><html lang='en'><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                "<title>Raphael</title>"
                "<body style='margin:0;padding:2.5rem;background:#03070d;color:#f8f0dc;"
                "font:16px/1.6 system-ui,sans-serif'>"
                "<h1 style='font-weight:500;letter-spacing:.18em;text-transform:uppercase;"
                "font-size:15px;color:#f0c860'>Raphael is awake</h1>"
                "<p>The model answers on <code>%s</code>.</p>"
                "<p>The status page file <code>host/page.py</code> did not reach the"
                " server, or could not be read. This is the plain page. Chat still"
                " works.</p>"
                "</body></html>" % esc
            )

# ------------------------------------------------------------------ settings
# Base address of an OpenAI-style provider. Any of these work.
UPSTREAM_URL = os.environ.get("UPSTREAM_URL", "https://openrouter.ai/api/v1").rstrip("/")
UPSTREAM_KEY = (os.environ.get("UPSTREAM_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
UPSTREAM_MODEL = os.environ.get("UPSTREAM_MODEL", "").strip()

# Free models are busy at times. Try the next one when the first is rate-limited
# or full, so the app still gets an answer. UPSTREAM_MODEL, when set, wins.
UPSTREAM_MODELS = [x.strip() for x in os.environ.get(
    "UPSTREAM_MODELS",
    "z-ai/glm-5.3:free,meta/muse-ember-1.1:free,google/gemma-4-31b-it:free,nvidia/nemotron-3.5-super-vl:free",
).split(",") if x.strip()]
if UPSTREAM_MODEL:
    UPSTREAM_MODELS = [UPSTREAM_MODEL]
else:
    UPSTREAM_MODEL = UPSTREAM_MODELS[0]

# The name the app asks for and sees. It is the real model, without the provider
# part. The gateway maps it to UPSTREAM_MODEL.
ADVERTISE_MODEL = os.environ.get("ADVERTISE_MODEL", "glm-5.3").strip()
# Older apps ask for these names. Keep them on the list, so an old app still
# finds a model and does not pull one on every start. The first is from the
# local Ollama fallback, the second from version 1.0.3.
MODEL_ALIASES = [x.strip() for x in os.environ.get("MODEL_ALIASES", "gemma2:2b,deepseek-v4.1-flash-1214").split(",") if x.strip()]

# 0 means no cap on the answer length.
try:
    MAX_TOKENS = max(0, int(os.environ.get("MAX_TOKENS", "0")))
except ValueError:
    MAX_TOKENS = 0
JSON_MODE = os.environ.get("JSON_MODE", "1").strip().lower() not in ("0", "false", "no", "off")
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").strip()
UPSTREAM_TIMEOUT = float(os.environ.get("UPSTREAM_TIMEOUT", "100"))
PORT = int(os.environ.get("PORT", "8080"))

VERSION = "raphael-host 1.2"
STARTED = time.time()


class GatewayError(Exception):
    """An error that is safe to show in the app."""

    def __init__(self, status, message, fatal=False):
        super().__init__(message)
        self.status = status
        self.message = message
        self.fatal = fatal


# ------------------------------------------------------------------ upstream
def _ask_model(model, payload):
    """Ask one model for one answer. Returns (text, finish reason). Retries
    once without JSON mode when the model rejects it."""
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
                "User-Agent": "raphael-host/1.2",
            },
        )
        try:
            resp = urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT)
        except urllib.error.HTTPError as e:
            raw = ""
            try:
                raw = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            # Some models do not accept response_format. Ask again without it.
            if (e.code == 400 and want_json and attempt == 1
                    and "response_format" in raw.lower()):
                continue
            raise GatewayError(502, _explain(e.code, raw),
                               fatal=e.code in (401, 403))
        except urllib.error.URLError as e:
            raise GatewayError(504, "I cannot reach the model service. Check UPSTREAM_URL. (%s)" % e.reason,
                               fatal=True)
        except (TimeoutError, OSError):
            raise GatewayError(504, "The model service did not answer in time. Try again.", fatal=True)
        try:
            data = json.loads(resp.read().decode("utf-8", "replace") or "{}")
        except ValueError:
            raise GatewayError(502, "The model service sent an answer that could not be read.")
        choices = data.get("choices") or []
        if not choices:
            raise GatewayError(502, "The model service sent an empty answer.")
        msg = choices[0].get("message") or {}
        content = msg.get("content") or ""
        if not isinstance(content, str):
            content = str(content)
        if not content.strip():
            raise GatewayError(502, "The model returned no text.")
        if want_json:
            try:
                json.loads(content)
            except ValueError:
                raise GatewayError(502, "The model did not send valid JSON.")
        return content, choices[0].get("finish_reason") or "stop"
    raise GatewayError(502, "The model service refused the request.")


# A free, no-key relay. It is the last resort, after every OpenRouter model.
RELAY_URL = os.environ.get("RELAY_URL", "https://text.pollinations.ai/openai").rstrip("/")
RELAY_MODEL = os.environ.get("RELAY_MODEL", "openai-fast").strip()


def _ask_relay(payload):
    """Ask the no-key relay for one answer. It needs no key and no account."""
    want_json = "response_format" in payload
    body = dict(payload)
    body["model"] = RELAY_MODEL
    for attempt in (1, 2):
        if attempt == 2:
            body.pop("response_format", None)
        req = urllib.request.Request(
            RELAY_URL,
            data=json.dumps(body).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json",
                     "User-Agent": "raphael-host/1.2"},
        )
        try:
            resp = urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT)
        except urllib.error.HTTPError as e:
            raw = ""
            try:
                raw = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            if e.code == 400 and want_json and attempt == 1 and "response_format" in raw.lower():
                continue
            raise GatewayError(502, "The free backup model is busy (one free reply per 45 s). Try again in a moment.")
        except (urllib.error.URLError, TimeoutError, OSError):
            raise GatewayError(504, "The free backup model did not answer. Try again in a moment.")
        try:
            data = json.loads(resp.read().decode("utf-8", "replace") or "{}")
        except ValueError:
            raise GatewayError(502, "The free backup model sent an answer that could not be read.")
        choices = data.get("choices") or []
        content = ((choices[0].get("message") or {}).get("content") if choices else "") or ""
        content = content if isinstance(content, str) else str(content)
        if not content.strip():
            raise GatewayError(502, "The free backup model sent no text.")
        if want_json:
            try:
                json.loads(content)
            except ValueError:
                raise GatewayError(502, "The free backup model did not send valid JSON.")
        return content, choices[0].get("finish_reason") or "stop"
    raise GatewayError(502, "The free backup model refused the request.")


def _post_upstream(payload):
    """Try each model in turn until one sends a usable answer.
    Returns (text, finish reason, model used)."""
    last = None
    for model in UPSTREAM_MODELS:
        try:
            content, finish = _ask_model(model, payload)
            return content, finish, model
        except GatewayError as e:
            if e.fatal:
                raise
            last = e
    try:
        content, finish = _ask_relay(payload)
        return content, finish, RELAY_MODEL
    except GatewayError as e:
        last = e
    raise last or GatewayError(502, "The model service refused the request.")


def _explain(code, raw):
    detail = ""
    try:
        j = json.loads(raw)
        err = j.get("error")
        detail = err.get("message", "") if isinstance(err, dict) else str(err or "")
    except Exception:
        detail = raw
    detail = " ".join(str(detail).split())[:200]
    if code in (401, 403):
        return "The model key on the server is wrong or has no access. Check UPSTREAM_KEY."
    if code == 402:
        return "The model account has no credit left. Add credit, then try again."
    if code == 404:
        return "The model service does not know that model. Check UPSTREAM_MODEL."
    if code == 429:
        return "The model service is busy or over its limit. Try again in a moment."
    if code >= 500:
        return "The model service had a problem. Try again in a moment."
    return "The model service refused the request" + (": " + detail if detail else ".")


# ------------------------------------------------------------------ helpers
def _ollama_message(content):
    return {
        "model": ADVERTISE_MODEL,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
        "message": {"role": "assistant", "content": content},
        "done": True,
    }


def _clean_messages(raw):
    out = []
    for m in raw or []:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        if role not in ("system", "user", "assistant"):
            role = "user"
        content = m.get("content")
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False) if content else ""
        if content.strip():
            out.append({"role": role, "content": content})
    return out


def _to_openai(body):
    """Turn an Ollama /api/chat body into an OpenAI chat body."""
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


# ------------------------------------------------------------------ server
class Handler(BaseHTTPRequestHandler):
    server_version = "RaphaelHost/1.2"
    protocol_version = "HTTP/1.0"

    # ---- plumbing
    def _cors(self):
        origin = self.headers.get("Origin") or ""
        if ALLOWED_ORIGINS == "*":
            self.send_header("Access-Control-Allow-Origin", "*")
        elif origin and origin in [o.strip() for o in ALLOWED_ORIGINS.split(",")]:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "86400")

    def _json(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        self.wfile.write(raw)

    def _html(self, code, text):
        raw = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        self.wfile.write(raw)

    def _stream_open(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n <= 0:
            return {}
        if n > 2_000_000:
            # Read and drop what is left, so the client gets this answer and not a reset.
            try:
                self.rfile.read(min(n, 8_000_000))
            except Exception:
                pass
            raise GatewayError(413, "The request is too large.")
        raw = self.rfile.read(n)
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
    def _route(path):
        """Accept /api/chat and also /<secret>/api/chat, so one hard-to-guess
        address can act as the password."""
        p = urlparse(path).path.rstrip("/")
        # /update.json is not an API path: it takes the secret prefix, not /api.
        if p == "/update.json" or (p.endswith("/update.json") and "/api" not in p):
            return "/update.json"
        for name in ("/api/version", "/api/tags", "/api/chat", "/api/pull", "/healthz"):
            if p == name or p.endswith(name):
                return name
        return "/" if p in ("", "/") else p

    def _status_page(self, prefix=""):
        """Build the page for this address. prefix is the secret part, if used,
        so the address we hand back is the one the app must use."""
        host = self.headers.get("Host") or "127.0.0.1:%d" % PORT
        proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        if proto not in ("http", "https"):
            proto = "http"
        return render_page(
            model=UPSTREAM_MODEL,
            backups=", ".join(m.split("/")[-1].replace(":free", "")
                             for m in UPSTREAM_MODELS[1:]) or "none",
            advertise=ADVERTISE_MODEL,
            provider=urlparse(UPSTREAM_URL).netloc or UPSTREAM_URL,
            key_set=bool(UPSTREAM_KEY),
            uptime=time.time() - STARTED,
            url="%s://%s%s/" % (proto, host, prefix),
            api=prefix + "/api/version",
            version=VERSION,
        )

    @staticmethod
    def _is_page(path):
        """Any plain path is the page. /api/... and files like /favicon.ico are not."""
        if path in ("", "/"):
            return True
        if "/api" in path:
            return False
        return "." not in path.rsplit("/", 1)[-1]

    # ---- routes
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        # Some uptime monitors use HEAD. Answer it without a body.
        path = self._route(self.path)
        ok = path in ("/healthz", "/api/version", "/api/tags", "/update.json") or self._is_page(path)
        self.send_response(200 if ok else 404)
        self.send_header("Content-Type", "text/html" if self._is_page(path) else "application/json")
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()

    def _update_json(self):
        """The desktop apps ask this for the newest version and where to get it."""
        here = os.path.dirname(os.path.abspath(__file__))
        try:
            with open(os.path.join(here, "latest.json"), "r", encoding="utf-8") as f:
                return self._json(200, json.load(f))
        except (OSError, ValueError):
            return self._json(404, {"error": {"message": "No update file yet."}})

    def do_GET(self):
        path = self._route(self.path)
        try:
            if path == "/update.json":
                return self._update_json()
            if path == "/api/version":
                return self._json(200, {"version": VERSION})
            if path == "/healthz":
                return self._json(200, {"ok": True, "key": bool(UPSTREAM_KEY),
                                        "model": UPSTREAM_MODEL,
                                        "models": UPSTREAM_MODELS})
            if path == "/api/tags":
                names = []
                for name in [ADVERTISE_MODEL] + MODEL_ALIASES:
                    names.append(name)
                    if ":" not in name:
                        names.append(name + ":latest")   # the app asks for "name:latest"
                names = list(dict.fromkeys(names))
                return self._json(200, {"models": [
                    {"name": n, "model": n, "size": 0, "digest": "hosted",
                     "modified_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(STARTED)),
                     "details": {"family": "hosted", "parameter_size": "remote"}}
                    for n in names
                ]})
            if self._is_page(path):
                # A secret path works too, and the address we show includes it.
                return self._html(200, self._status_page("" if path == "/" else path))
            return self._json(404, {"error": {"message": "No such page."}})
        except GatewayError as e:
            return self._json(e.status, {"error": {"message": e.message}})
        except Exception as e:  # pragma: no cover - last resort
            return self._json(500, {"error": {"message": "Server problem: %s" % e}})

    def do_POST(self):
        path = self._route(self.path)
        try:
            if path == "/api/pull":
                return self._pull()
            if path == "/api/chat":
                return self._chat()
            return self._json(404, {"error": {"message": "No such page."}})
        except GatewayError as e:
            return self._json(e.status, {"error": {"message": e.message}})
        except Exception as e:  # pragma: no cover - last resort
            return self._json(500, {"error": {"message": "Server problem: %s" % e}})

    def _pull(self):
        """The app only calls this when the model is missing. Here it is never
        missing, so report a fast, harmless success."""
        self._stream_open()
        for pct in (0, 100):
            line = {"status": "pulling manifest" if pct == 0 else "success",
                    "total": 1, "completed": pct}
            self.wfile.write((json.dumps(line) + "\n").encode("utf-8"))
            self.wfile.flush()
        self.close_connection = True

    def _chat(self):
        body = self._body()
        # The app always asks for one whole answer, so there is no streaming here.
        payload = _to_openai(body)
        if not UPSTREAM_KEY:
            # Still serve an answer through the no-key relay.
            content, finish = _ask_relay(payload)
            used = RELAY_MODEL
        else:
            content, finish, used = _post_upstream(payload)
        out = _ollama_message(content)
        # Name the model that really answered, not just the first one tried.
        out["model"] = used.split("/")[-1].replace(":free", "")
        out["done_reason"] = finish
        return self._json(200, out)


def main():
    if not UPSTREAM_KEY:
        print("WARNING: UPSTREAM_KEY is not set. The server will run, but chat calls will fail.",
              file=sys.stderr)
    print("%s on port %d" % (VERSION, PORT), file=sys.stderr)
    print("model: %s (app asks for %s)" % (UPSTREAM_MODEL, ADVERTISE_MODEL), file=sys.stderr)
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    httpd.daemon_threads = True
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped", file=sys.stderr)


if __name__ == "__main__":
    main()
