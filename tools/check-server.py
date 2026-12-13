#!/usr/bin/env python3
"""
Check a deployed Raphael server before you build the app.

    python3 tools/check-server.py https://raphael-host.onrender.com

It sends the same requests that the app sends, in the same order:

    1. the setup screen: is the server awake, is the model listed
    2. the browser: may the app's page call the server
    3. the chat: does the model answer in the app's JSON format

Give the full address, including the secret path if you set one.


Exit code 0 means every check passed. 1 means something to fix.
Plain Python 3, no packages, no key.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

APP_ORIGIN = "http://127.0.0.1:17655"   # the address the app's page runs on
DEFAULT_MODEL = "gemma2:2b"
SYSTEM = ('Reply with exactly one JSON object and nothing else: '
          '{"say": "your answer", "actions": [], "observe": false}')
QUESTION = "Say hello in a few words."

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"


class Fail(Exception):
    def __init__(self, message, hint=""):
        super().__init__(message)
        self.message = message
        self.hint = hint


def http(url, data=None, method=None, headers=None, timeout=30):
    """One request. Returns (status, headers, body) and never raises on 4xx/5xx."""
    body = None if data is None else json.dumps(data).encode("utf-8")
    head = {"Origin": APP_ORIGIN, "User-Agent": "raphael-check/1.0"}
    head.update(headers or {})
    if body is not None:
        head.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(
        url, data=body, method=method or ("POST" if body is not None else "GET"), headers=head)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.getcode(), r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()
    except Exception as e:
        raise Fail("cannot reach %s" % url, str(e))


def explain(code, raw):
    """Turn a failed answer into a short reason and a hint."""
    text = raw.decode("utf-8", "replace").strip()
    message, hint = text, ""
    try:
        j = json.loads(text)
        err = j.get("error")
        if isinstance(err, dict):
            message = err.get("message") or text
        elif isinstance(err, str):
            message = err
    except ValueError:
        pass
    if text.startswith("<"):
        # A proxy or a host page answered, not our server.
        return ("this address answered with a web page, not with the Raphael server",
                "Check the address. It must point at the server you deployed.")
    message = " ".join(str(message).split())[:300] or "status %d" % code
    if code in (401, 403):
        hint = "The key on the server is wrong. Check UPSTREAM_KEY in the server settings."
    elif code == 404:
        hint = "That address has no Raphael server. Check for a typo, and add your secret path if you set one."
    elif code == 429:
        hint = "The AI account is over its rate limit. Wait a little, then run this again."
    elif code == 503:
        hint = "The server has no key yet. Set UPSTREAM_KEY, then try again."
    elif code >= 500 and len(message) < 40:
        # A short or empty error. The server had nothing useful to say.
        hint = "Try again in a moment. If it keeps failing, read the server's log."
    return message, hint


def parse_app_json(text):
    """The same lenient read the app does: find the object, check its shape."""
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        obj = json.loads(text[a:b + 1])
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    if not isinstance(obj.get("say", ""), str):
        return None
    if "actions" in obj and not isinstance(obj["actions"], list):
        return None
    return obj


def wake(base, wait):
    """Wait for the server. Only a connection error is worth retrying: if
    something answers, we judge that answer instead of waiting."""
    started = time.time()
    quiet = True
    while True:
        try:
            code, _, raw = http(base + "/healthz", timeout=8)
        except Fail as e:
            if time.time() - started >= wait:
                raise Fail("cannot reach %s" % base,
                           "Check the address. A free server can sleep: try --wait 120. (%s)" % e.hint)
            if quiet:
                print("  ...  waking the server")
                quiet = False
            time.sleep(2)
            continue

        if code == 404:
            raise Fail("that address has no Raphael server",
                       "Check for a typo. If you set a secret path, add it to the address.")
        text = raw.decode("utf-8", "replace").strip()
        if text.startswith("<"):
            raise Fail("this address answered with a web page, not with the Raphael server",
                       "Check the address. It must point at the server you deployed.")
        try:
            info = json.loads(text or "{}")
        except ValueError:
            info = None
        if code != 200:
            message, hint = explain(code, raw)
            raise Fail(message, hint)
        if not isinstance(info, dict):
            raise Fail("the server answered, but not like a Raphael server",
                       "Check the address. It must point at the server you deployed.")
        return info, time.time() - started


def run(base, model, wait, timeout):
    results = []

    def report(state, label, note=""):
        results.append(state == FAIL)
        print("  %-4s %-20s %s" % (state, label, note))

    def fail(label, code, raw):
        message, hint = explain(code, raw)
        report(FAIL, label, message)
        if hint:
            print("       " + hint)

    # 1. Is the server awake? A free server can sleep, so retry a connection
    #    error. Any HTTP answer means it is up, and we judge that answer.
    info, took = wake(base, wait)
    report(PASS, "server awake", "%.1f s" % took)
    if not info.get("key"):
        print("       The server has no key yet. Chat will fail until you set UPSTREAM_KEY.")

    # 2. The version, which the app's own launcher asks for.
    code, _, raw = http(base + "/api/version", timeout=15)
    if code != 200:
        fail("version", code, raw)
        return results
    try:
        version = json.loads(raw).get("version", "")
    except ValueError:
        version = ""
    report(PASS, "version", version)

    # 3. The model list. This is the first thing the setup screen reads.
    code, _, raw = http(base + "/api/tags", timeout=20)
    names = []
    if code != 200:
        fail("model listed", code, raw)
        return results
    try:
        names = [m.get("name", "") for m in json.loads(raw).get("models") or []]
    except ValueError:
        names = []
    if not names:
        report(FAIL, "model listed", "the server lists no model")
    else:
        report(PASS, "model listed", ", ".join(n for n in names if n))

    # 4. The model download. The app only asks when the model is missing.
    if names and model not in names:
        code, _, raw = http(base + "/api/pull", {"model": model, "stream": True}, timeout=60)
        if code == 200 and b"success" in raw:
            report(PASS, "model download", "the app will fetch %s here" % model)
        else:
            fail("model download", code, raw)
    else:
        report(SKIP, "model download", "not needed: %s is there" % model)

    # 5. Can the app's page call this server? The browser asks first.
    code, headers, raw = http(base + "/api/chat", method="OPTIONS", headers={
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"}, timeout=20)
    allow = (headers.get("Access-Control-Allow-Origin") if headers else "") or ""
    if code in (200, 204) and allow:
        report(PASS, "browser may call it", allow)
    else:
        report(FAIL, "browser may call it", "no permission for the page")
        print("       The app runs in a browser, so the server must allow it. Set ALLOWED_ORIGINS=*.")

    # 6. The chat, twice: the first answer warms the server, the second one
    #    shows the speed the user will feel.
    body = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.7},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": QUESTION}],
    }
    for label in ("chat", "chat, warm"):
        began = time.time()
        code, headers, raw = http(base + "/api/chat", body, timeout=timeout)
        seconds = time.time() - began
        if code != 200:
            fail(label, code, raw)
            return results
        if label == "chat":
            # The page must be allowed to read the answer, not only to ask.
            allow = (headers.get("Access-Control-Allow-Origin") if headers else "") or ""
            if allow:
                report(PASS, "browser may read it", allow)
            else:
                report(FAIL, "browser may read it", "no permission on the answer")
                print("       The page can ask but cannot read the answer. Set ALLOWED_ORIGINS=*.")
        try:
            data = json.loads(raw)
        except ValueError:
            report(FAIL, label, "the server did not send JSON")
            return results
        content = ((data.get("message") or {}).get("content") or "").strip()
        if not content:
            report(FAIL, label, "the model sent no text")
            print("       The model may be thinking before it answers. Use a model that replies directly.")
            return results
        answer = parse_app_json(content)
        if answer is None:
            report(FAIL, label, "the model did not use the app's JSON format")
            print("       It said: %s" % " ".join(content.split())[:200])
            return results
        report(PASS, label, "%.1f s  say: %s" % (seconds, json.dumps(answer.get("say", ""))[:56]))
    return results


def main(argv):
    parser = argparse.ArgumentParser(
        prog="check-server.py",
        description="Check a deployed Raphael server before you build the app.",
        epilog="Exit code 0 means every check passed. 1 means something to fix.")
    parser.add_argument("address", help="the full address, including a secret path if you set one")
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help="the model name the app asks for (default: %(default)s)")
    parser.add_argument("--wait", type=float, default=60.0, metavar="SECONDS",
                        help="how long to wait for a sleeping server (default: %(default)s)")
    parser.add_argument("--timeout", type=float, default=120.0, metavar="SECONDS",
                        help="how long to wait for one chat (default: %(default)s)")
    args = parser.parse_args(argv[1:])

    base, model = args.address.strip(), args.model
    wait, timeout = args.wait, args.timeout
    if not base.startswith(("http://", "https://")):
        base = "https://" + base
    base = base.rstrip("/")

    print("Raphael server check")
    print("Address  %s" % base)
    print("Model    %s" % model)
    print()
    try:
        results = run(base, model, wait, timeout)
    except Fail as e:
        print("  FAIL  %s" % e.message)
        if e.hint:
            print("        %s" % e.hint)
        results = [True]
    print()
    bad = sum(1 for r in results if r)
    if bad:
        print("%d of %d checks failed. Fix the server before you build the app." % (bad, len(results)))
        return 1
    print("%d checks passed. Your app can use this address." % len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
