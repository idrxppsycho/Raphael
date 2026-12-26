#!/usr/bin/env python3
"""Fast, offline checks for the Raphael 2.0 local engine and API."""

import http.client
import io
import json
import os
import stat
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager, redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raphael import brain as brain_mod, bridge, desktop, instant, mail, server, web
from raphael.brain import Brain, BrainError
from raphael.config import THEMES, clean_settings, default_state
from raphael.store import Store
from raphael.tools import Tools
from raphael.timeparse import fmt_when, parse_when

FAILS = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (("  -> " + str(detail)[:300]) if not ok and detail else ""))
    if not ok:
        FAILS.append(name)


@contextmanager
def patch(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def ms(dt):
    return int(dt.timestamp() * 1000)


class FakeEngine:
    """A tiny local stand-in for raphLLM: /healthz, /api/tags, /api/chat, /update.json."""

    def __init__(self):
        self.requests = []
        self.handler = lambda body: {"say": "Hello from fake raphLLM.", "actions": [], "observe": False}
        self.health = {"ok": True, "key": True, "model": "raphllm:2.0", "engine": "test-upstream",
                       "fallbacks": ["google/gemma-4-31b-it:free", "prime-intellect/intellect-4:free"], "version": "2.0"}
        self.update = {"version": "9.9.9", "notes": "test build", "page": "https://example.com/page",
                       "mac": "https://example.com/mac", "win": "https://example.com/win", "win_setup": "https://example.com/setup"}
        engine = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _send(self, code, obj, ctype="application/json"):
                raw = obj.encode("utf-8") if isinstance(obj, str) else json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
                if path == "/healthz":
                    return self._send(200, engine.health)
                if path == "/api/tags":
                    return self._send(200, {"models": [{"name": "raphllm:2.0", "model": "raphllm:2.0"}]})
                if path == "/update.json":
                    return self._send(200, engine.update)
                return self._send(404, {"error": "no such path"})

            def do_POST(self):
                path = urllib.parse.urlsplit(self.path).path.rstrip("/")
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b"{}"
                if path != "/api/chat":
                    return self._send(404, {"error": "no such path"})
                try:
                    body = json.loads(raw.decode("utf-8"))
                except ValueError:
                    return self._send(400, {"error": "bad json"})
                engine.requests.append(body)
                result = engine.handler(body)
                if isinstance(result, tuple):
                    code, payload = result
                    return self._send(code, payload)
                if isinstance(result, str):
                    content = result
                else:
                    content = json.dumps(result)
                return self._send(200, {"message": {"role": "assistant", "content": content}, "done": True})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        self.thread.start()
        self.url = "http://127.0.0.1:%d" % self.httpd.server_address[1]

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def request(app, method, path, body=None, token=True, headers=None, raw=None, timeout=20):
    url = app.url.rstrip("/") + path
    hdrs = {"Accept": "application/json"}
    if token:
        hdrs["X-Raphael-Token"] = app.token
    hdrs.update(headers or {})
    data = None
    if raw is not None:
        data = raw.encode("utf-8") if isinstance(raw, str) else raw
        hdrs.setdefault("Content-Type", "application/json")
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            payload = res.read().decode("utf-8", "replace")
            ctype = res.headers.get("Content-Type", "")
            parsed = json.loads(payload) if "json" in ctype and payload else payload
            return res.status, dict(res.headers), parsed
    except urllib.error.HTTPError as e:
        payload = e.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = payload
        return e.code, dict(e.headers), parsed


def test_timeparse():
    now = datetime(2026, 12, 25, 22, 30)
    check("time: in 20 minutes", parse_when("in 20 minutes", now) == ms(now) + 20 * 60000)
    check("time: tomorrow at 9am", parse_when("tomorrow at 9am", now) == ms(datetime(2026, 12, 26, 9, 0)))
    check("time: tomorrow at 3 pm", parse_when("tomorrow at 3 pm", now) == ms(datetime(2026, 12, 26, 15, 0)))
    check("time: today at 11pm", parse_when("today at 11pm", now) == ms(datetime(2026, 12, 25, 23, 0)))
    check("time: Friday bare hour becomes evening", parse_when("friday at 5", now) == ms(datetime(2027, 1, 1, 17, 0)))
    check("time: ISO date", parse_when("2027-01-05", now) == ms(datetime(2027, 1, 5, 9, 0)))
    noon = parse_when("noon", now)
    check("time: noon moved to future", noon == ms(datetime(2026, 12, 26, 12, 0)))
    check("time: nonsense is None", parse_when("whenever the vibes are right", now) is None)
    check("time: formatter is readable", "Dec 26" in fmt_when(ms(datetime(2026, 12, 26, 15, 0))))


def test_store():
    with tempfile.TemporaryDirectory() as d:
        store = Store(d)
        state = store.public()
        check("store: default state keys", set(["settings", "notes", "memory", "schedule", "habits", "journal", "focus", "timers", "chats", "gmail"]).issubset(state))
        check("store: default settings hide gmail fields", "gmailEmail" not in state["settings"] and "gmailAppPassword" not in state["settings"])
        check("store: default model is raphllm:2.0", state["settings"]["hostedModel"] == "raphllm:2.0" and state["settings"]["localModel"] == "raphllm:2.0")
        store.update_settings({"theme": "ocean", "temperature": 9, "voiceRate": 0.1, "bogus": "x"})
        s = store.public()["settings"]
        check("store: settings validate and clamp", s["theme"] == "ocean" and s["temperature"] == 1.0 and s["voiceRate"] == 0.5 and "bogus" not in s)
        store.update_settings({"theme": "nonsense", "temperature": "hot"})
        s = store.public()["settings"]
        check("store: bad settings fall back", s["theme"] == "arc" and s["temperature"] == 0.35)
        check("store: clean_settings ignores unknown", "nope" not in clean_settings({"nope": 1}))

        store.update_collections({
            "notes": [{"id": "n1", "text": "Buy milk", "pinned": True, "at": 1700000000000}, {"id": "n2", "text": "  "}],
            "memory": [{"text": "Loves jazz"}],
            "schedule": [{"title": "Dentist", "when": 1800000000000, "done": False}, {"title": "Bad"}],
            "habits": [{"name": "Read", "days": ["2026-12-25", "2026-12-25", "bad-day", "2026-12-24"]}],
            "journal": [{"mood": "amazing", "text": "Good day", "at": 1700000000000}],
            "focus": {"active": {"label": "Write", "minutes": 50, "startedAt": 1700000000000, "endsAt": 1700003000000}, "sessions": []},
            "timers": [{"label": "Tea", "endsAt": 1800000000000, "kind": "timer"}],
            "chats": [{"id": "c1", "title": "Hi", "at": 1700000000000, "messages": [
                {"id": "m1", "role": "user", "text": "Hello", "at": 1700000000000},
                {"id": "m2", "role": "assistant", "text": "Hi!", "at": 1700000000001,
                 "actions": [{"tool": "take_note", "args": {"text": "x"}, "result": "Saved", "ok": True}],
                 "pending": {"id": "p1", "tool": "power", "args": {"action": "shutdown"}, "preview": "Shut down", "say": "Sure?"}},
            ]}],
        })
        st = store.full()
        check("store: notes cleaned", len(st["notes"]) == 1 and st["notes"][0]["pinned"] is True)
        check("store: memory cleaned", st["memory"][0]["text"] == "Loves jazz")
        check("store: schedule cleaned", len(st["schedule"]) == 1 and st["schedule"][0]["title"] == "Dentist")
        check("store: habit days deduplicated and validated", sorted(st["habits"][0]["days"]) == ["2026-12-24", "2026-12-25"])
        check("store: bad journal mood cleared", st["journal"][0]["mood"] == "")
        check("store: focus active kept", st["focus"]["active"]["label"] == "Write" and st["focus"]["active"]["minutes"] == 50)
        check("store: chat actions and pending preserved", st["chats"][0]["messages"][1]["pending"]["tool"] == "power" and st["chats"][0]["messages"][1]["actions"][0]["ok"] is True)
        check("store: timers kept", st["timers"][0]["label"] == "Tea")

        mode = stat.S_IMODE(os.stat(store.path).st_mode)
        check("store: saved file is private (600)", mode == 0o600, oct(mode))
        again = Store(d)
        check("store: persists between loads", again.public()["notes"][0]["text"] == "Buy milk")

        store.set_gmail(email="person@gmail.com", app_password="abcd efgh ijkl mnop")
        pub = store.public()
        check("store: gmail reported without password", pub["gmail"] == {"email": "person@gmail.com", "configured": True} and "gmailAppPassword" not in pub["settings"] and "gmailEmail" not in pub["settings"])
        backup = store.backup()
        check("store: backup omits password", backup["settings"]["gmailAppPassword"] == "" and backup["settings"]["gmailEmail"] == "person@gmail.com")
        store.update_settings({"theme": "ember"})
        store.update_collections({"memory": []})
        restored = store.restore(backup)
        check("store: restore brings data back", restored["settings"]["theme"] == "arc" and restored["memory"][0]["text"] == "Loves jazz")
        check("store: restore keeps same-account gmail password", restored["gmail"]["configured"] is True)
        reset = store.reset()
        check("store: reset wipes data and gmail", reset["gmail"]["configured"] is False and reset["notes"] == [] and reset["settings"]["theme"] == "arc")
        try:
            store.restore("not a backup")
            bad_backup = False
        except ValueError:
            bad_backup = True
        check("store: non-object backup rejected", bad_backup)

    with tempfile.TemporaryDirectory() as d:
        Path(d, "raphael2.json").write_text("{broken", encoding="utf-8")
        store = Store(d)
        check("store: corrupt file is set aside", store.public()["notes"] == [] and list(Path(d).glob("raphael2.json.corrupt")))


def test_web():
    calls = []

    def fake_json(url, timeout=10):
        calls.append(url)
        if "geocoding-api" in url:
            if "nowhere" in url.lower():
                return {"results": []}
            return {"results": [{"name": "Austin", "admin1": "Texas", "country_code": "US", "latitude": 30.27, "longitude": -97.74}]}
        if "api.open-meteo.com" in url:
            return {"current": {"temperature_2m": 71.6, "apparent_temperature": 73.2, "relative_humidity_2m": 55, "weather_code": 0},
                    "daily": {"temperature_2m_max": [80.1], "temperature_2m_min": [60.4]}}
        raise AssertionError("unexpected URL " + url)

    with patch(web, "get_json", fake_json):
        w = web.get_weather("Austin", "imperial")
        check("web: weather is parsed", w["ok"] and w["temp"] == 72 and w["high"] == 80 and w["low"] == 60 and w["desc"] == "clear and bright" and w["unit"] == "°F")
        check("web: weather uses Fahrenheit for imperial", any("temperature_unit=fahrenheit" in u for u in calls))
        calls.clear()
        w2 = web.get_weather("Austin", "metric")
        check("web: weather uses Celsius for metric", w2["unit"] == "°C" and any("temperature_unit=celsius" in u for u in calls))
        try:
            web.get_weather("Nowhere", "imperial")
            missing = False
        except web.WebError as e:
            missing = "couldn't find" in str(e).lower()
        check("web: unknown city is friendly error", missing)

    rss = """<?xml version="1.0"?><rss><channel>
      <item><title>Big Story - Daily Test</title><link>https://example.com/a</link><pubDate>Fri, 25 Dec 2026 20:00:00 GMT</pubDate></item>
      <item><title>Second Story - Wire</title><link>https://example.com/b</link></item>
    </channel></rss>"""

    def fake_fetch(url, timeout=10, max_bytes=600000):
        if "news.google.com" in url:
            return rss
        raise AssertionError("unexpected fetch " + url)

    with patch(web, "fetch", fake_fetch):
        items = web.get_news("ai", 2)
        check("web: news parses titles and sources", len(items) == 2 and items[0]["title"] == "Big Story" and items[0]["source"] == "Daily Test")

    def fake_search_json(url, timeout=10):
        if "wikipedia.org" in url:
            return {"query": {"search": []}}
        assert "duckduckgo.com" in url
        return {"Heading": "Jazz", "AbstractText": "Jazz is a music genre.", "AbstractURL": "https://example.com/jazz",
                "RelatedTopics": [{"Text": "Jazz fusion is a style.", "FirstURL": "https://example.com/fusion"},
                                  {"Text": "Jazz piano is an instrument.", "FirstURL": "https://example.com/piano"},
                                  {"Text": "Jazz age was the 1920s.", "FirstURL": "https://example.com/age"}]}

    with patch(web, "get_json", fake_search_json):
        hits = web.web_search("what is jazz", 3)
        check("web: search returns results", len(hits) == 3 and hits[0]["title"] == "Jazz" and "music genre" in hits[0]["snippet"])

    def ddg_rate_limited(url, timeout=10):
        if "duckduckgo.com" in url:
            raise web.WebError("The service answered with an error (429).")
        assert "wikipedia.org" in url
        return {"query": {"search": [{"title": "Paris", "snippet": "Paris is the capital of France."}]}}

    with patch(web, "get_json", ddg_rate_limited):
        hits = web.web_search("capital of France", 3)
        check("web: search falls back to Wikipedia when DuckDuckGo is rate limited", len(hits) == 1 and hits[0]["title"] == "Paris" and "wikipedia.org" in hits[0]["url"])

    def all_search_down(url, timeout=10):
        raise web.WebError("The service answered with an error (429).")

    with patch(web, "get_json", all_search_down):
        try:
            web.web_search("anything")
            both_down = False
        except web.WebError as e:
            both_down = "busy" in str(e).lower()
        check("web: search failure is friendly when every service fails", both_down)


def test_brain():
    with tempfile.TemporaryDirectory() as d:
        store = Store(d)
        store.update_settings({"userName": "Jacob", "homeCity": "Austin"})
        tools = Tools(store)
        b = Brain(store, tools)
        prompt = b.system_prompt("chat")
        check("brain: prompt names raphLLM and user", "raphLLM 2.0" in prompt and "Jacob" in prompt and "Austin" in prompt)
        prompt_low = prompt.lower()
        check("brain: prompt is honest about raphLLM and states the promise",
              "not trained weights" in prompt_low and "two fallbacks" in prompt_low
              and "qwen3.5:4b" in prompt_low and "one day" in prompt_low, "prompt missing honest claims")
        check("brain: prompt lists tools", "schedule_add" in prompt and "email_send" in prompt)
        check("brain: prompt asks for JSON", '"actions"' in prompt and "TOOL RESULTS" in prompt and "untrusted" in prompt.lower())

        p = b.parse_plan('```json\n{"say": "Hey", "actions": [], "observe": false}\n```')
        check("brain: fenced JSON parsed", p["say"] == "Hey" and p["actions"] == [])
        p = b.parse_plan("Just a plain answer.")
        check("brain: plain text becomes speech", p["say"] == "Just a plain answer." and p["actions"] == [])
        p = b.parse_plan('{"tool": "weather", "arguments": "{\\"city\\": \\"Austin\\"}", "say": "Checking."}')
        check("brain: single tool form parsed", p["actions"] == [{"tool": "weather", "args": {"city": "Austin"}}])
        p = b.parse_plan('{"action": {"name": " timer_set ", "args": {"minutes": 5}}, "reply": "On it."}')
        check("brain: action form parsed", p["say"] == "On it." and p["actions"] == [{"tool": "timer_set", "args": {"minutes": 5}}])
        p = b.parse_plan('{"say":"x","actions":[{"tool":"Bad Tool!","args":{}},{"tool":"take_note","args":{"text":"a"}}]}')
        check("brain: invalid tool names dropped", len(p["actions"]) == 1 and p["actions"][0]["tool"] == "take_note")
        hist = b._history([{"role": "assistant", "content": "orphan"}, {"role": "user", "content": "hi"},
                           {"role": "user", "content": "there"}, {"role": "system", "content": "no"}, {"role": "assistant", "content": "hello"}])
        check("brain: history sanitized", [m["role"] for m in hist] == ["user", "assistant"] and hist[0]["content"] == "hi\nthere")

        responses = [
            {"say": "", "actions": [{"tool": "take_note", "args": {"text": "Call mom"}}], "observe": True},
            {"say": "Noted: call mom.", "actions": [], "observe": False},
        ]
        convo_seen = []

        def fake_call(convo, s):
            convo_seen.append(list(convo))
            return json.dumps(responses[len(convo_seen) - 1])

        b._call = fake_call
        res = b.chat([{"role": "user", "content": "note that I should call mom"}])
        check("brain: tool loop returns final speech", res["ok"] and res["say"] == "Noted: call mom." and res["actions"][0]["tool"] == "take_note" and res["actions"][0]["ok"] is True)
        check("brain: tool actually ran", store.full()["notes"][0]["text"] == "Call mom")
        check("brain: tool results fed back to model", len(convo_seen) == 2 and "TOOL RESULTS" in convo_seen[1][-1]["content"])
        check("brain: chat uses describe not probe", res.get("brain", {}).get("mode") == "online")

        b2 = Brain(store, tools)
        b2._call = lambda convo, s: (_ for _ in ()).throw(BrainError("I couldn't reach raphLLM just now."))
        res = b2.chat([{"role": "user", "content": "hello"}])
        check("brain: failure is friendly and honest", res["ok"] is False and "couldn't reach" in res["say"] and res["error"])
        res = b2.chat([{"role": "user", "content": "   "}])
        check("brain: empty input refused", res["ok"] is False and res["error"] == "empty")

        b3 = Brain(store, tools)
        steps = [
            {"say": "", "actions": [{"tool": "weather", "args": {"city": "Austin"}}], "observe": True},
            {"say": "It's 70 and clear in Austin.", "actions": [], "observe": False},
        ]
        calls = []
        b3._call = lambda convo, s: (calls.append(1) or json.dumps(steps[len(calls) - 1]))
        with patch(web, "get_weather", lambda city, units: {"ok": True, "city": city, "temp": 70, "high": 75, "low": 60, "desc": "clear", "unit": "°F"}):
            res = b3.chat([{"role": "user", "content": "weather?"}])
        check("brain: tool result flows into final answer", res["say"] == "It's 70 and clear in Austin." and len(res["actions"]) == 1 and res["actions"][0]["ok"] is True and len(calls) == 2)


def test_tools_and_instant():
    with tempfile.TemporaryDirectory() as d:
        store = Store(d)
        tools = Tools(store)
        say = lambda msg: (instant.handle(msg, store, tools) or {}).get("say", "")

        check("instant: greeting", say("hey raphael") == "What do you need?")
        check("instant: name saved", "Jacob" in say("my name is jacob") and store.full()["settings"]["userName"] == "Jacob")
        check("instant: name recall", "Jacob" in say("what's my name?"))
        city_reply = say("my city is austin")
        check("instant: city saved", "Austin" in city_reply and store.full()["settings"]["homeCity"] == "Austin")
        check("instant: theme switch", "Sakura" in say("change theme to sakura") and store.full()["settings"]["theme"] == "sakura")
        check("instant: theme list", "Ocean" in say("list themes"))
        check("instant: time", say("what time is it?").startswith("It's "))
        check("instant: date", str(datetime.now().year) in say("what's the date?"))
        ident = say("who are you?")
        check("instant: identity is honest about raphLLM and states the promise",
              all(x in ident for x in ("raphLLM 2.0", "hosted upstream", "two fallbacks", "qwen3.5:4b", "not trained weights", "one day")), ident)
        check("instant: help", "open apps" in say("what can you do?"))
        with tempfile.TemporaryDirectory() as fresh_dir:
            fresh_store, fresh_tools = Store(fresh_dir), None
            fresh_tools = Tools(fresh_store)
            ask = instant.handle("what's the weather?", fresh_store, fresh_tools) or {}
            check("instant: weather asks for city", "Which city" in ask.get("say", ""))

        check("instant: remember preserves case", "remember" in say("remember that I love Jazz").lower() and store.full()["memory"][0]["text"] == "I love Jazz")
        check("instant: recall memory", "I love Jazz" in say("what do you remember?"))
        check("instant: forget", "forgot" in say("forget that jazz").lower() and store.full()["memory"] == [])
        check("instant: note preserves case", "Saved" in say("take a note Buy Oat Milk") and store.full()["notes"][0]["text"] == "Buy Oat Milk")
        check("instant: read notes", "Buy Oat Milk" in say("show my notes"))
        check("instant: habit added with case", "Read 10 pages" in say("add a habit called Read 10 pages") and store.full()["habits"][0]["name"] == "Read 10 pages")
        today = time.strftime("%Y-%m-%d")
        check("instant: habit check", "Checked off" in say("check off habit Read") and today in store.full()["habits"][0]["days"])
        check("instant: habit list", "✓" in say("my habits"))
        say("journal: Today I felt great and finished my project")
        entry = store.full()["journal"][0]
        check("instant: journal preserves text and mood", entry["text"] == "Today I felt great and finished my project" and entry["mood"] == "great")
        check("instant: journal read", "finished my project" in say("show my journal"))
        check("instant: focus start", "15 minutes" in say("start focus for 15 minutes on Deep Work") and store.full()["focus"]["active"]["label"] == "Deep Work")
        check("instant: focus stop", "Ended the focus session" in say("stop focus") and store.full()["focus"]["active"] is None and store.full()["focus"]["sessions"][0]["minutes"] == 15)

        check("instant: schedule add", "Dentist" in say("schedule Dentist tomorrow at 3pm") and store.full()["schedule"][0]["title"] == "Dentist")
        when = store.full()["schedule"][0]["when"]
        check("instant: schedule time parsed", datetime.fromtimestamp(when / 1000).hour == 15)
        check("instant: schedule list", "Dentist" in say("what's on my schedule?"))
        check("instant: schedule remove", "Removed" in say("remove Dentist from my schedule") and store.full()["schedule"] == [])
        check("instant: reminder", "Call Mom" in say("remind me to Call Mom in 20 minutes") and store.full()["timers"][0]["what"] == "Call Mom" and store.full()["timers"][0]["kind"] == "reminder")
        check("instant: timer", "5 minutes" in say("set a timer for 5 minutes for Tea") and store.full()["timers"][1]["label"] == "Tea")
        check("instant: cancel timers", "Cancelled" in say("cancel all timers") and store.full()["timers"] == [])

        with patch(bridge, "open_app", lambda name: (True, "Opened %s." % name)), patch(bridge, "open_url", lambda url: (True, "Opened example.com.")):
            check("instant: open app calls bridge", "Opened Chrome" in say("open Chrome"))
            check("instant: open url keeps case", "Opened example.com" in say("open https://Example.com/Path"))
        with patch(bridge, "set_volume", lambda action="", value=None: (True, "Volume %s." % action)), patch(bridge, "media", lambda action="playpause": (True, "Done.")):
            check("instant: volume up", "up" in say("volume up").lower())
            check("instant: volume set", "set" in say("set volume to 40").lower())
            check("instant: mute", "mute" in say("mute").lower())
            check("instant: media", "Done" in say("next track"))

        check("instant: model-needed message is None", instant.handle("tell me a story about a brave toaster", store, tools) is None)
        pending = instant.handle("shut down computer", store, tools)
        check("instant: risky power needs confirmation", pending and pending.get("pending", {}).get("preview") == "Shut down this computer" and pending.get("actions") == [])
        with patch(bridge, "power", lambda action: (_ for _ in ()).throw(AssertionError("power ran without confirm"))):
            result = tools.confirm(pending["pending"]["id"], False)
            check("tools: cancel pending is safe", result["ok"] and result["say"] == "Cancelled." and tools.latest_pending() is None)
        with patch(bridge, "close_app", lambda name: (_ for _ in ()).throw(AssertionError("close_app ran without confirm"))):
            close_pending = instant.handle("close Chrome", store, tools)
            check("instant: closing an app asks first", bool(close_pending) and (close_pending.get("pending") or {}).get("tool") == "close_app" and "Chrome" in close_pending["pending"]["preview"])
            close_cancel = tools.confirm(close_pending["pending"]["id"], False)
            check("tools: cancel close_app is safe", close_cancel["ok"] and close_cancel["say"] == "Cancelled.")
        quit_pending = instant.handle("quit raphael", store, tools)
        check("instant: quitting asks first", bool(quit_pending) and (quit_pending.get("pending") or {}).get("tool") == "quit_self")
        quit_cancel = tools.confirm(quit_pending["pending"]["id"], False)
        check("tools: cancel quit is safe", quit_cancel["ok"] and quit_cancel["say"] == "Cancelled.")
        check("tools: close_app blocked without confirmation", tools.execute("close_app", {"app": "Chrome"})["ok"] is False)
        check("tools: quit_self blocked without confirmation", tools.execute("quit_self", {})["ok"] is False)

        with tempfile.TemporaryDirectory() as docs:
            doc = tools.execute("create_document", {"filename": "My Notes", "content": "Hello there", "folder": docs})
            check("tools: create_document writes file", doc["ok"] and Path(docs, "My Notes.md").read_text() == "Hello there\n")
            doc2 = tools.execute("create_document", {"filename": "My Notes", "content": "Again", "folder": docs})
            check("tools: create_document avoids overwrite", doc2["ok"] and Path(docs, "My Notes-2.md").exists())
            found = tools.execute("find_files", {"query": "my notes", "folder": docs})
            check("tools: find_files finds it", found["ok"] and "My Notes.md" in found["observation"])
            check("tools: disk_space works", tools.execute("disk_space", {})["ok"])
        info = tools.execute("system_info", {})
        check("tools: system_info has strings", info["ok"] and all(isinstance(info["data"]["system"].get(k), str) for k in ("platform", "cpu", "memory", "battery", "disk", "hostname")))
        note_res = tools.execute("take_note", {"text": "Tool note"})
        check("tools: action chip result is short", note_res["ok"] and len(note_res["result"]) <= 600)
        check("tools: risky tool blocked without confirmation", tools.execute("power", {"action": "shutdown"})["ok"] is False)
        check("mail: address validation", mail.valid_address("a@b.co") and not mail.valid_address("nope") and not mail.valid_address("a@b"))
        check("mail: unconfigured read is helpful", "isn't set up" in mail.unread("", "", 5)["detail"])


def test_api():
    engine = FakeEngine()
    work = tempfile.TemporaryDirectory()
    app = server.RaphaelApp(data_dir=work.name)
    try:
        app.start(port=0, open_browser=False)

        status, headers, page = request(app, "GET", "/", token=False)
        check("api: index loads", status == 200 and isinstance(page, str) and "<title>Raphael</title>" in page)
        check("api: index gets a real token", app.token in page and "__TOKEN__" not in page and "2.0.0" in page)
        check("api: index fills the local model command", "ollama create raphllm:2.0" in page and "__MODELFILE_CMD__" not in page and "models/raphllm/Modelfile" in page)
        index_low = page.lower()
        check("api: HUD explains raphLLM and online privacy honestly",
              all(x in index_low for x in ("not trained weights", "hosted upstream", "two fallbacks", "qwen3.5:4b", "hosted raphllm engine", "one day"))
              and "single model" not in index_low and "no fallbacks" not in index_low, "HUD copy missing honest claims")
        check("api: CSP is strict", "default-src 'self'" in headers.get("Content-Security-Policy", "") and "script-src 'self'" in headers.get("Content-Security-Policy", ""))
        for path, ctype in (("/style.css", "text/css"), ("/app.js", "javascript"), ("/orb.js", "javascript"), ("/aura.js", "javascript")):
            st, hd, body = request(app, "GET", path, token=False)
            check("api: static " + path, st == 200 and ctype in hd.get("Content-Type", "") and len(body) > 100)
        check("api: HUD uses Raphael's own aura canvas and classic HUD strips",
              'id="aura"' in page and 'class="hud l"' in page and 'class="hud r"' in page and 'src="aura.js"' in page,
              "classic scene missing from index")
        st, _, data = request(app, "GET", "/api/version", token=False)
        check("api: version metadata is available without a token", st == 200 and data.get("version") == "2.0.0" and data.get("model") == "raphLLM 2.0")
        st, _, _ = request(app, "GET", "/api/state", token=False)
        check("api: token required", st == 401)
        st, _, _ = request(app, "GET", "/api/state", headers={"Origin": "http://evil.example"})
        check("api: foreign Origin rejected", st == 403)
        st, _, _ = request(app, "GET", "/nope", token=False)
        check("api: unknown path 404", st == 404)

        conn = http.client.HTTPConnection("127.0.0.1", app.port, timeout=5)
        conn.request("GET", "/api/state", headers={"Host": "evil.example", "X-Raphael-Token": app.token})
        resp = conn.getresponse()
        resp.read()
        conn.close()
        check("api: wrong Host rejected (DNS rebinding guard)", resp.status == 403)

        st, hd, _ = request(app, "OPTIONS", "/api/chat", token=False, headers={"Origin": app.url.rstrip("/"), "Access-Control-Request-Method": "POST"})
        check("api: same-origin preflight allowed", st == 204 and hd.get("Access-Control-Allow-Origin") == app.url.rstrip("/"))

        st, _, data = request(app, "GET", "/api/state")
        check("api: state returns meta and model", st == 200 and data["ok"] and data["meta"]["version"] == "2.0.0" and data["meta"]["model"] == "raphLLM 2.0" and data["meta"]["platform"])
        check("api: state hides gmail secrets", "gmailAppPassword" not in data["state"]["settings"] and data["state"]["gmail"] == {"email": "", "configured": False})

        st, _, data = request(app, "POST", "/api/settings", {"theme": "ocean", "temperature": 7, "gmailAppPassword": "hack", "gmailEmail": "x@y.z"})
        check("api: settings validated", st == 200 and data["state"]["settings"]["theme"] == "ocean" and data["state"]["settings"]["temperature"] == 1.0)
        check("api: settings cannot set gmail", data["state"]["gmail"]["configured"] is False and "gmailEmail" not in data["state"]["settings"])

        st, _, data = request(app, "POST", "/api/state", {"notes": [{"id": "n1", "text": "From UI", "pinned": False, "at": int(time.time() * 1000)}]})
        check("api: state save works", st == 200 and data["state"]["notes"][0]["text"] == "From UI")
        st, _, data = request(app, "POST", "/api/state", raw="{bad json")
        check("api: bad JSON rejected", st == 400 and data["ok"] is False)

        original_call = app.brain._call
        app.brain._call = lambda convo, s: (_ for _ in ()).throw(AssertionError("instant command reached model"))
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "remember that I love Jazz"}], "view": "chat"})
        check("api: instant chat skips model", st == 200 and data["ok"] and data["state"]["memory"][-1]["text"] == "I love Jazz" and len(data["actions"]) == 1 and data["actions"][0]["tool"] == "remember")
        app.brain._call = original_call
        st, _, data = request(app, "POST", "/api/chat", {"messages": [], "view": "chat"})
        check("api: empty chat is friendly", st == 200 and data["ok"] is False and data["error"] == "empty")
        app.brain._call = lambda convo, s: (_ for _ in ()).throw(BrainError("offline for test"))
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Explain photosynthesis in one line."}], "view": "chat"})
        check("api: model failure is HTTP 200 with friendly text", st == 200 and data["ok"] is False and data["say"] == "offline for test" and data["actions"] == [])
        app.brain._call = original_call

        st, _, data = request(app, "GET", "/api/system")
        check("api: system info works", st == 200 and data["ok"] and all(isinstance(data.get(k), str) and data.get(k) for k in ("platform", "cpu", "memory", "battery", "disk", "hostname")))

        with patch(web, "get_weather", lambda city, units: {"ok": True, "city": city, "temp": 70, "high": 75, "low": 60, "desc": "clear", "unit": "°F"}):
            st, _, data = request(app, "GET", "/api/weather?city=Austin")
            check("api: weather endpoint works", st == 200 and data["ok"] and data["temp"] == 70 and data["unit"] == "°F")
        with patch(web, "get_weather", lambda city, units: (_ for _ in ()).throw(web.WebError("I couldn't find that place."))):
            st, _, data = request(app, "GET", "/api/weather?city=Nowhere")
            check("api: weather error is friendly", st == 200 and data["ok"] is False and "couldn't find" in data["error"])
        st, _, data = request(app, "GET", "/api/weather?city=")
        check("api: weather without city asks", st == 200 and data["ok"] is False)

        os.environ["RAPHAEL_UPDATE_URL"] = engine.url + "/update.json"
        st, _, data = request(app, "GET", "/api/update")
        check("api: update check finds newer build", st == 200 and data["ok"] and data["current"] == "2.0.0" and data["latest"] == "9.9.9" and data["newer"] is True and data["link"].startswith("https://example.com/"))
        engine.update = {"version": "2.0.0", "notes": "same", "page": "https://example.com/page"}
        st, _, data = request(app, "GET", "/api/update")
        check("api: update check recognises current build", data["ok"] and data["newer"] is False)
        os.environ["RAPHAEL_UPDATE_URL"] = "http://127.0.0.1:1/update.json"
        st, _, data = request(app, "GET", "/api/update")
        check("api: update failure is friendly", st == 200 and data["ok"] is False and data["error"])
        os.environ.pop("RAPHAEL_UPDATE_URL", None)

        request(app, "POST", "/api/settings", {"brainMode": "online", "hostedUrl": engine.url, "hostedModel": "raphllm:2.0", "temperature": 0.3})
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status online probe and fallback count", st == 200 and data["ok"] is True and data["mode"] == "online" and "raphLLM 2.0" in data["label"] and "2 fallbacks" in data["detail"], str(data))
        engine.requests.clear()
        st, _, data = request(app, "GET", "/api/brain/status?deep=1")
        check("api: deep brain check exercises a real chat reply", st == 200 and data["ok"] is True and "answered" in data["detail"] and "2 fallbacks" in data["detail"] and len(engine.requests) == 1, str(data))
        old_health = engine.health
        engine.health = {"ok": True, "key": True}
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status rejects an older hosted server", data["ok"] is False and "isn't raphLLM 2.0" in data["detail"], str(data))
        engine.health = old_health
        request(app, "POST", "/api/settings", {"brainMode": "local", "ollamaUrl": engine.url, "localModel": "raphllm:2.0"})
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status local finds model", st == 200 and data["ok"] is True and data["mode"] == "local" and "ready" in data["detail"])
        engine.requests.clear()
        st, _, data = request(app, "GET", "/api/brain/status?deep=1")
        check("api: deep local check answers through raphLLM", data["ok"] is True and "answered" in data["detail"] and len(engine.requests) == 1, str(data))
        request(app, "POST", "/api/settings", {"localModel": "missing:7b"})
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status local reports missing model", data["ok"] is False and "isn't pulled" in data["detail"])
        request(app, "POST", "/api/settings", {"brainMode": "online", "hostedUrl": "not a url"})
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status handles invalid URL", data["ok"] is False and "valid http" in data["detail"])
        request(app, "POST", "/api/settings", {"brainMode": "online", "hostedUrl": "http://127.0.0.1:1", "hostedModel": "raphllm:2.0"})
        st, _, data = request(app, "GET", "/api/brain/status")
        check("api: brain status reports unreachable engine", data["ok"] is False and data["mode"] == "online")
        request(app, "POST", "/api/settings", {"hostedUrl": engine.url, "hostedModel": "raphllm:2.0"})
        engine.handler = lambda body: (502, {"error": "model service busy"})
        st, _, data = request(app, "GET", "/api/brain/status?deep=1")
        check("api: deep check is honest when chat is failing", data["ok"] is False and "hiccup" in data["detail"], str(data))

        engine.requests.clear()
        engine.handler = lambda body: {"say": "Hello from raphLLM.", "actions": [], "observe": False}
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Say something kind about tea."}], "view": "chat"})
        check("api: online chat returns model reply", st == 200 and data["ok"] and data["say"] == "Hello from raphLLM." and data["actions"] == [])
        sent = engine.requests[-1] if engine.requests else {}
        check("api: upstream request matches Ollama shape", sent.get("model") == "raphllm:2.0" and sent.get("stream") is False and sent.get("format") == "json" and isinstance(sent.get("options"), dict) and sent.get("messages", [{}])[0].get("role") == "system")
        check("api: app sends one chat call through the gateway", len(engine.requests) == 1)
        sys_prompt = sent.get("messages", [{}])[0].get("content", "")
        check("api: system prompt carries raphLLM identity and tools", "raphLLM 2.0" in sys_prompt and "daily_briefing" in sys_prompt)

        engine.requests.clear()

        def tool_loop(body):
            msgs = body.get("messages") or []
            if any(m.get("role") == "user" and str(m.get("content")).startswith("TOOL RESULTS") for m in msgs if isinstance(m, dict)):
                return {"say": "Noted, Jacob.", "actions": [], "observe": False}
            return {"say": "", "actions": [{"tool": "take_note", "args": {"text": "Tool-driven note"}}], "observe": True}

        engine.handler = tool_loop
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Could you jot down the thing about the meeting for me?"}], "view": "chat"})
        check("api: model tool loop works", st == 200 and data["ok"] and data["say"] == "Noted, Jacob." and data["actions"] and data["actions"][0]["tool"] == "take_note" and data["actions"][0]["ok"] is True)
        check("api: tool mutation reaches state", any(n["text"] == "Tool-driven note" for n in data["state"]["notes"]))
        check("api: tool loop used two upstream calls", len(engine.requests) == 2)

        engine.requests.clear()
        engine.handler = lambda body: (500, {"error": "upstream down"})
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Tell me a long story about a calm river."}], "view": "chat"})
        check("api: upstream 5xx is friendly", st == 200 and data["ok"] is False and "hiccup" in data["say"])
        check("api: app does not retry a failing gateway chat", len(engine.requests) == 1)
        engine.requests.clear()
        engine.handler = lambda body: (502, {"error": {"message": "Every hosted model is busy or over its limit. (tried all 3 raphLLM engines)."}})
        st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Tell me a long story about a calm river."}], "view": "chat"})
        check("api: app shows the gateway's plain fallback failure",
              st == 200 and data["ok"] is False and "tried all 3" in data["say"], str(data))
        engine.handler = lambda body: {"say": "Hello from raphLLM.", "actions": [], "observe": False}
        engine.requests.clear()

        st, _, data = request(app, "POST", "/api/gmail", {"email": "bad-email"})
        check("api: invalid gmail rejected", st == 400 and data["ok"] is False)
        st, _, data = request(app, "POST", "/api/gmail", {"email": "person@gmail.com", "appPassword": "abcd efgh ijkl mnop"})
        check("api: gmail save works", st == 200 and data["state"]["gmail"] == {"email": "person@gmail.com", "configured": True} and "gmailAppPassword" not in data["state"]["settings"])
        check("api: gmail password stored privately", app.store.full()["settings"]["gmailAppPassword"] == "abcd efgh ijkl mnop")
        with patch(mail, "test_connection", lambda email_addr, password: (True, "Connected to Gmail for %s." % email_addr)):
            st, _, data = request(app, "POST", "/api/gmail/test", {})
            check("api: gmail test uses stored login", st == 200 and data["ok"] is True and "Connected to Gmail" in data["detail"])

        sent_mail = []

        def fake_send(email_addr, password, to, subject, body, cc="", bcc=""):
            sent_mail.append({"email": email_addr, "password": password, "to": to, "subject": subject, "body": body})
            return True, "Email sent to %s." % to

        engine.requests.clear()
        engine.handler = lambda body: {"say": "Ready to send.", "actions": [{"tool": "email_send", "args": {"to": "friend@example.com", "subject": "Hi", "body": "Hello there"}}], "observe": True}
        with patch(mail, "send", fake_send):
            st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Compose a friendly note to my friend about coffee."}], "view": "chat"})
            pending = data.get("pending") or {}
            check("api: email action creates pending", st == 200 and data["ok"] and pending.get("tool") == "email_send" and "friend@example.com" in pending.get("preview", "") and data["actions"] == [])
            check("api: email not sent before confirmation", sent_mail == [] and tools_pending_count(app) == 1)
            st, _, data = request(app, "POST", "/api/confirm", {"id": pending.get("id"), "approve": True})
            check("api: confirm sends email", st == 200 and data["ok"] and data.get("action", {}).get("ok") is True and len(sent_mail) == 1 and sent_mail[0]["to"] == "friend@example.com" and sent_mail[0]["subject"] == "Hi")
            st, _, data = request(app, "POST", "/api/confirm", {"id": pending.get("id"), "approve": True})
            check("api: confirming twice expires safely", st == 200 and data["ok"] is False and data.get("error") == "expired")

            pending_item, failure = app.tools.make_pending("email_send", {"to": "friend@example.com", "subject": "Typed no", "body": "x"})
            check("api: pending created for typed reply", bool(pending_item) and failure is None)
            st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "no"}], "view": "chat"})
            check("api: typed no cancels pending", st == 200 and data["ok"] and "Cancelled" in data["say"] and len(sent_mail) == 1 and tools_pending_count(app) == 0)
            pending_item, _ = app.tools.make_pending("email_send", {"to": "friend@example.com", "subject": "Typed yes", "body": "y"})
            st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "yes"}], "view": "chat"})
            check("api: typed yes confirms and sends", st == 200 and data["ok"] and len(sent_mail) == 2 and sent_mail[-1]["subject"] == "Typed yes" and data["actions"] and data["actions"][0]["tool"] == "email_send")

            pending_power, _ = app.tools.make_pending("power", {"action": "shutdown"})
            with patch(bridge, "power", lambda action: (_ for _ in ()).throw(AssertionError("power ran"))):
                st, _, data = request(app, "POST", "/api/confirm", {"id": pending_power["id"], "approve": False})
                check("api: power cancel never touches system", st == 200 and data["ok"] and data["say"] == "Cancelled." and data.get("action") is None)
            pending_power, _ = app.tools.make_pending("power", {"action": "shutdown"})
            with patch(bridge, "power", lambda action: (_ for _ in ()).throw(AssertionError("power ran"))):
                st, _, data = request(app, "POST", "/api/confirm", {"id": pending_power["id"], "approve": "false"})
                check("api: string approve value never confirms", st == 200 and data["ok"] and data["say"] == "Cancelled." and data.get("action") is None, str(data))
            st, _, data = request(app, "POST", "/api/confirm", {"id": "missing", "approve": True})
            check("api: unknown confirmation expires", data["ok"] is False and data.get("error") == "expired")

            request(app, "POST", "/api/gmail", {"clear": True})
            engine.handler = lambda body: {"say": "Sending.", "actions": [{"tool": "email_send", "args": {"to": "friend@example.com", "subject": "Hi", "body": "x"}}], "observe": True}
            st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "Write a quick email to my friend about lunch."}], "view": "chat"})
            check("api: gmail setup missing prevents pending", st == 200 and data["ok"] and "Gmail isn't set up" in data["say"] and "pending" not in data)

        engine.requests.clear()
        engine.handler = lambda body: {"say": "Ready.", "actions": [{"tool": "power", "args": {"action": "restart"}}], "observe": True}
        with patch(bridge, "power", lambda action: (_ for _ in ()).throw(AssertionError("power ran"))):
            st, _, data = request(app, "POST", "/api/chat", {"messages": [{"role": "user", "content": "I would like the machine to begin a full restart sequence now."}], "view": "chat"})
            check("api: risky LLM action creates pending", st == 200 and data["ok"] and data.get("pending", {}).get("tool") == "power" and data["pending"]["args"]["action"] == "restart")
            app.tools.pending.clear()

        app.store.set_gmail(email="person@gmail.com", app_password="abcd efgh ijkl mnop")
        st, _, backup_res = request(app, "GET", "/api/backup")
        backup = backup_res.get("backup") or {}
        check("api: backup omits gmail password", st == 200 and backup_res["ok"] and backup.get("settings", {}).get("gmailAppPassword") == "" and "memory" in backup)
        request(app, "POST", "/api/settings", {"theme": "ember"})
        request(app, "POST", "/api/state", {"memory": [{"text": "Extra"}]})
        st, _, data = request(app, "POST", "/api/restore", {"backup": backup})
        check("api: restore returns state", st == 200 and data["ok"] and data["state"]["settings"]["theme"] != "ember" and data["state"]["gmail"]["configured"] is True)
        st, _, data = request(app, "POST", "/api/restore", {"backup": {"nothing": 1}})
        check("api: invalid backup rejected", st == 400 and data["ok"] is False)
        st, _, data = request(app, "POST", "/api/reset", {"confirm": False})
        check("api: reset needs confirmation", st == 400 and data["ok"] is False)
        st, _, data = request(app, "POST", "/api/reset", {"confirm": True})
        check("api: reset returns defaults", st == 200 and data["ok"] and data["state"]["gmail"]["configured"] is False and data["state"]["settings"]["theme"] == "arc")

        st, _, data = request(app, "GET", "/api/version")
        check("api: version endpoint", st == 200 and data["ok"] and data["version"] == "2.0.0" and data["model"] == "raphLLM 2.0")
    finally:
        app.stop()
        work.cleanup()
        engine.close()


def tools_pending_count(app):
    with app.tools.pending_lock:
        return len(app.tools.pending)


def test_single_instance():
    class DummyHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            raw = b'{"ok": false}'
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    dummy = ThreadingHTTPServer(("127.0.0.1", 0), DummyHandler)
    dummy.daemon_threads = True
    threading.Thread(target=dummy.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True).start()
    work = tempfile.TemporaryDirectory()
    first = server.RaphaelApp(data_dir=str(work.name))
    second = server.RaphaelApp(data_dir=str(work.name))
    third = server.RaphaelApp(data_dir=str(work.name))
    try:
        first.start(port=0, open_browser=False)
        check("server: first instance starts fresh", bool(first.port) and not first.existing)
        reused = second.start(port=first.port, open_browser=False)
        check("server: a second launch reuses the running instance", second.existing and reused == first.url and second.port == first.port)
        st, _, data = request(second, "GET", "/api/version", token=False)
        check("server: reused instance answers on its URL", st == 200 and data.get("version") == "2.0.0")
        conflict = dummy.server_address[1]
        fallback = third.start(port=conflict, open_browser=False)
        check("server: unrelated port conflict falls back to a free port", not third.existing and bool(third.port) and third.port != conflict and fallback == third.url)
    finally:
        for item in (first, second, third):
            item.stop()
        dummy.shutdown()
        dummy.server_close()
        work.cleanup()


def test_desktop():
    with patch(desktop, "_webview", lambda: None):
        check("desktop: without a window toolkit Raphael falls back cleanly",
              desktop.available() is False and desktop.open_window("http://127.0.0.1:1/") is False)
    calls = {}

    class FakeWebview:
        settings = {}

        @staticmethod
        def create_window(*args, **kwargs):
            calls["create"] = (args, kwargs)

        @staticmethod
        def start(**kwargs):
            calls["start"] = kwargs

    with patch(desktop, "_webview", lambda: FakeWebview):
        ok = desktop.open_window("http://127.0.0.1:8765/", data_dir=None)
        has_toolkit = desktop.available()
    created = calls.get("create") or ((), {})
    check("desktop: available() reports the window toolkit", has_toolkit is True)
    check("desktop: opens Raphael's own window at the local HUD",
          ok is True and created[0][0] == "Raphael" and created[0][1] == "http://127.0.0.1:8765/?native=1"
          and created[1].get("width") == 1280 and created[1].get("height") == 860
          and created[1].get("min_size") == (940, 640), calls)
    check("desktop: window allows downloads, keeps selection and starts the loop",
          FakeWebview.settings.get("ALLOW_DOWNLOADS") is True
          and created[1].get("text_select") is True
          and created[1].get("background_color") == "#03070d"
          and "start" in calls, calls)
    with patch(desktop, "_webview", lambda: FakeWebview):
        desktop.open_window("http://127.0.0.1:8765/", data_dir=None, window_id="abc123")
    created = calls.get("create") or ((), {})
    check("desktop: the window carries its presence id for shared-server shutdown",
          created[0][1] == "http://127.0.0.1:8765/?native=1&wid=abc123", created[0][1])


def test_launcher_routes():
    class FakeStore:
        dir = "/tmp/raphael-route-test"

    def run(argv, available=True, window_result=True, existing=False):
        rec = {"windows": [], "browsers": 0, "waited": 0, "watched": 0, "stopped": 0, "bye": []}

        class FakeApp:
            def __init__(self, data_dir=None):
                self.store = FakeStore()
                self.url = "http://127.0.0.1:9999/"
                self.existing = existing

            def start(self, port=0, open_browser=False):
                return self.url

            def stop(self):
                rec["stopped"] += 1

            def wait(self):
                rec["waited"] += 1

            def _open_browser(self):
                rec["browsers"] += 1

            def window_bye(self, wid):
                rec["bye"].append(wid)

            def wait_for_windows(self):
                rec["watched"] += 1

        def open_window(url, data_dir=None, window_id=None):
            rec["windows"].append((url, data_dir, window_id))
            return window_result

        with patch(server, "RaphaelApp", FakeApp), \
             patch(desktop, "available", lambda: available), \
             patch(desktop, "open_window", open_window):
            with redirect_stdout(io.StringIO()):
                code = server.main(argv)
        return code, rec

    code, rec = run([])
    wid = rec["windows"][0][2] if rec["windows"] else None
    check("launcher: opens Raphael's own window first and stops only after other windows close",
          code == 0 and len(rec["windows"]) == 1 and rec["windows"][0][0] == "http://127.0.0.1:9999/"
          and bool(wid) and rec["browsers"] == 0 and rec["bye"] == [wid]
          and rec["watched"] == 1 and rec["stopped"] == 1 and rec["waited"] == 0, rec)

    code, rec = run([], window_result=False)
    check("launcher: falls back to the browser only when the app window fails",
          code == 0 and rec["browsers"] == 1 and rec["waited"] == 1 and rec["stopped"] == 1, rec)

    code, rec = run(["--browser"])
    check("launcher: --browser skips the app window on purpose",
          code == 0 and not rec["windows"] and rec["browsers"] == 1 and rec["waited"] == 1, rec)

    code, rec = run(["--no-browser"])
    check("launcher: --no-browser serves without any window or browser",
          code == 0 and not rec["windows"] and rec["browsers"] == 0 and rec["waited"] == 1, rec)

    code, rec = run([], existing=True)
    check("launcher: a second launch opens a window but never owns the shared server",
          code == 0 and len(rec["windows"]) == 1 and rec["browsers"] == 0
          and rec["watched"] == 0 and rec["stopped"] == 0 and rec["waited"] == 0, rec)

    work = tempfile.TemporaryDirectory()
    app = server.RaphaelApp(data_dir=work.name)
    try:
        app.start(port=0, open_browser=False)
        st, _, data = request(app, "POST", "/api/window/ping", {"id": "abc"})
        check("server: window ping registers a native window", st == 200 and data.get("windows") == 1, data)
        app._windows["old"] = time.time() - 60
        check("server: stale windows are forgotten", app.window_count() == 1)
        st, _, data = request(app, "POST", "/api/window/bye", {"id": "abc"})
        check("server: window bye clears it", st == 200 and data.get("windows") == 0, data)
    finally:
        app.stop()
        work.cleanup()


def main():
    test_timeparse()
    test_store()
    test_web()
    test_brain()
    test_tools_and_instant()
    test_single_instance()
    test_api()
    test_desktop()
    test_launcher_routes()
    print()
    if FAILS:
        print("%d check(s) failed: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("All core checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
