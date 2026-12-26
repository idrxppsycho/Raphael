"""Everything Raphael can actually do on your machine and the web."""

import html
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path

from . import bridge, mail, web
from .store import new_id, now_ms
from .timeparse import fmt_when, parse_when

RISKY = {"email_send", "power", "close_app", "quit_self"}
CATALOG = [
    ("open_app", "{app}", "Open an installed app, e.g. Chrome, Spotify, Notes."),
    ("close_app", "{app}", "Quit an open app (asks for confirmation first)."),
    ("open_url", "{url}", "Open a website in the browser."),
    ("web_search", "{query}", "Search the web and get current facts."),
    ("weather", "{city?}", "Current weather and today's high/low. Uses home city when omitted."),
    ("news", "{topic?}", "Top headlines, optionally about a topic."),
    ("schedule_add", "{title, when}", "Add a calendar item. 'when' is natural language, e.g. 'tomorrow at 3 pm'."),
    ("schedule_remove", "{query}", "Remove a matching schedule item."),
    ("schedule_list", "{}", "List upcoming schedule items."),
    ("remind", "{what, when}", "Set a reminder. 'when' is natural language like 'in 20 minutes'."),
    ("timer_set", "{minutes?, label?}", "Start a countdown timer."),
    ("timer_cancel", "{query?}", "Cancel active timers."),
    ("take_note", "{text}", "Save a quick note."),
    ("read_notes", "{query?}", "Read recent notes, optionally filtered."),
    ("remember", "{text}", "Store a lasting fact about the person."),
    ("forget", "{query}", "Remove a remembered fact."),
    ("habit_add", "{name}", "Create a daily habit."),
    ("habit_check", "{name?}", "Mark a habit done for today."),
    ("habit_list", "{}", "Show habits and today's progress."),
    ("journal_add", "{text, mood?}", "Add a journal entry. mood: great, good, okay, low or rough."),
    ("journal_read", "{limit?}", "Read recent journal entries."),
    ("focus_start", "{minutes?, label?}", "Start a focus session (default 25 minutes)."),
    ("focus_stop", "{}", "End the current focus session."),
    ("system_info", "{}", "CPU, memory, battery, disk and platform status."),
    ("disk_space", "{path?}", "Free disk space."),
    ("clipboard_read", "{}", "Read the clipboard."),
    ("clipboard_write", "{text}", "Copy text to the clipboard."),
    ("find_files", "{query, folder?}", "Find files by name in Desktop, Documents and Downloads."),
    ("create_document", "{filename, content}", "Write a new .md document on the Desktop."),
    ("screenshot", "{}", "Take a screenshot."),
    ("gmail_unread", "{limit?}", "Read unread Gmail messages (needs Gmail set up)."),
    ("email_send", "{to, subject, body, cc?, bcc?}", "Compose and send an email (asks for confirmation first)."),
    ("power", "{action}", "sleep, lock, restart or shutdown (asks for confirmation first)."),
    ("daily_briefing", "{}", "Greeting plus weather, schedule, habits and inbox summary."),
    ("quit_self", "{}", "Close Raphael (asks for confirmation first)."),
]


def _ok(result, observation=None, data=None):
    text = str(result or "Done.")
    return {"ok": True, "result": text[:600], "observation": str(observation if observation is not None else text)[:9000], "data": data or {}}


def _fail(message):
    text = str(message or "That didn't work.")
    return {"ok": False, "result": text[:600], "observation": text[:9000], "data": {}}


def _arg(args, *names, default=""):
    if not isinstance(args, dict):
        return default
    for name in names:
        if name in args and args[name] is not None:
            value = args[name]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return value
            text = str(value).strip()
            if text:
                return text
    return default


def _num(args, *names, default=None):
    value = _arg(args, *names, default=None)
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _today():
    return time.strftime("%Y-%m-%d")


def _pretty(ms):
    return fmt_when(int(ms))


def _clean_what(text):
    return re.sub(r"^(to|about)\s+", "", str(text or "").strip(), flags=re.I)


class Tools:
    def __init__(self, store, shutdown_cb=None):
        self.store = store
        self.shutdown_cb = shutdown_cb
        self.pending = {}
        self.pending_lock = threading.RLock()

    def catalog(self):
        return "\n".join("- %s(%s): %s" % (name, args, desc) for name, args, desc in CATALOG)

    def make_pending(self, tool, args):
        args = {str(k): v for k, v in (args or {}).items() if v is not None}
        if tool == "email_send":
            email_addr = self.store.full()["settings"].get("gmailEmail", "")
            if not self.store.full()["settings"].get("gmailAppPassword"):
                return None, _fail("Gmail isn't set up yet. Add your address and App Password in Settings → Apps.")
            to = _arg(args, "to", "recipient")
            if not mail.valid_address(to):
                return None, _fail("I need a valid recipient email address first.")
            subject = _arg(args, "subject") or "(no subject)"
            cc = _arg(args, "cc")
            preview = "Send email to %s · %s" % (to, subject)
            if cc:
                preview += " · cc %s" % cc
            say = "I've got that email ready for %s. Want me to send it?" % to
            clean = {"to": to, "subject": _arg(args, "subject"), "body": _arg(args, "body"),
                     "cc": cc, "bcc": _arg(args, "bcc")}
        elif tool == "power":
            action = str(_arg(args, "action", "mode", default="")).lower().strip()
            labels = {"sleep": "Put this computer to sleep", "lock": "Lock the screen",
                      "restart": "Restart this computer", "shutdown": "Shut down this computer"}
            if action not in labels:
                return None, _fail("I can sleep, lock, restart or shut down the computer.")
            preview = labels[action]
            say = "Just to be sure — %s?" % preview.lower()
            clean = {"action": action}
        elif tool == "close_app":
            name = _arg(args, "app", "name", "target")
            if not name:
                return None, _fail("Which app should I close?")
            preview = "Close %s" % name[:100]
            say = "Want me to close %s? Unsaved work might be lost." % name[:100]
            clean = {"app": name[:100]}
        elif tool == "quit_self":
            preview = "Close Raphael"
            say = "Close Raphael for now?"
            clean = {}
        else:
            return None, _fail("Unknown confirmation.")
        pid = new_id("p_")
        item = {"id": pid, "tool": tool, "args": clean, "preview": preview[:500], "say": say[:1000]}
        with self.pending_lock:
            cutoff = now_ms() - 30 * 60 * 1000
            self.pending = {k: v for k, v in self.pending.items() if v.get("_at", 0) >= cutoff}
            item["_at"] = now_ms()
            self.pending[pid] = item
            if len(self.pending) > 12:
                oldest = sorted(self.pending.items(), key=lambda kv: kv[1].get("_at", 0))[:-12]
                for key, _ in oldest:
                    self.pending.pop(key, None)
        public = {k: item[k] for k in ("id", "tool", "args", "preview", "say")}
        return public, None

    def latest_pending(self):
        with self.pending_lock:
            if not self.pending:
                return None
            item = max(self.pending.values(), key=lambda v: v.get("_at", 0))
            return {k: item[k] for k in ("id", "tool", "args", "preview", "say")}

    def confirm(self, pending_id, approve):
        with self.pending_lock:
            item = self.pending.get(pending_id) if pending_id else None
            if item is None and not pending_id and self.pending:
                item = max(self.pending.values(), key=lambda v: v.get("_at", 0))
            if item is None:
                return {"ok": False, "say": "That confirmation expired. Ask me again and I'll set it up.", "expired": True}
            self.pending.pop(item["id"], None)
        if not approve:
            return {"ok": True, "say": "Okay, I won't.", "action": None, "cancelled": True}
        if item["tool"] == "email_send":
            settings = self.store.full()["settings"]
            a = item["args"]
            ok, msg = mail.send(settings.get("gmailEmail", ""), settings.get("gmailAppPassword", ""),
                                a.get("to", ""), a.get("subject", ""), a.get("body", ""), a.get("cc", ""), a.get("bcc", ""))
        elif item["tool"] == "power":
            ok, msg = bridge.power(item["args"].get("action", ""))
        elif item["tool"] == "close_app":
            ok, msg = bridge.close_app(item["args"].get("app", ""))
        elif item["tool"] == "quit_self":
            done = self.execute("quit_self", {}, confirmed=True)
            ok, msg = done["ok"], done["result"]
        else:
            ok, msg = False, "I don't know how to do that anymore."
        action = {"tool": item["tool"], "args": item["args"], "result": msg, "ok": bool(ok)}
        return {"ok": True, "say": msg, "action": action}

    def execute(self, tool, args=None, confirmed=False):
        tool = str(tool or "").strip()
        args = args if isinstance(args, dict) else {}
        if tool in RISKY and not confirmed:
            return _fail("That action needs confirmation first.")
        handler = getattr(self, "_t_" + tool, None)
        if handler is None:
            return _fail("I don't have a tool called %s." % tool)
        try:
            return handler(args)
        except Exception:
            return _fail("That didn't work. Let me know if you want to try a different way.")

    def _t_open_app(self, a):
        ok, msg = bridge.open_app(_arg(a, "app", "name", "target"))
        return _ok(msg) if ok else _fail(msg)

    def _t_close_app(self, a):
        ok, msg = bridge.close_app(_arg(a, "app", "name", "target"))
        return _ok(msg) if ok else _fail(msg)

    def _t_open_url(self, a):
        ok, msg = bridge.open_url(_arg(a, "url", "link", "site"))
        return _ok(msg) if ok else _fail(msg)

    def _t_web_search(self, a):
        query = _arg(a, "query", "q")
        if not query:
            return _fail("What should I search for?")
        try:
            hits = web.web_search(query, 4)
            text = "\n".join("%s — %s" % (h["title"], h["snippet"]) for h in hits)
            return _ok(text[:400], "Search results for \"%s\":\n%s" % (query, text), {"results": hits})
        except web.WebError as e:
            return _fail(str(e))

    def _t_weather(self, a):
        city = _arg(a, "city", "place", "location") or self.store.full()["settings"].get("homeCity", "")
        if not city:
            return _fail("Which city should I check? You can also set a home city in Settings → General.")
        units = self.store.full()["settings"].get("units", "imperial")
        try:
            w = web.get_weather(city, units)
            text = "%s: %d%s and %s (high %d%s, low %d%s)." % (
                w["city"], w["temp"], w["unit"], w["desc"], w["high"], w["unit"], w["low"], w["unit"])
            return _ok(text, text, {"weather": w})
        except web.WebError as e:
            return _fail(str(e))

    def _t_news(self, a):
        topic = _arg(a, "topic", "query")
        try:
            items = web.get_news(topic, 5)
            text = "\n".join("• " + i["title"] + (" (%s)" % i["source"] if i["source"] else "") for i in items)
            return _ok(text[:400], text, {"items": items})
        except web.WebError as e:
            return _fail(str(e))

    def _t_schedule_add(self, a):
        title = _arg(a, "title", "what", "text")
        when_raw = _arg(a, "when", "time", "at")
        if not title:
            return _fail("What should I add to your schedule?")
        ms = parse_when(when_raw) if when_raw else None
        if ms is None:
            return _fail("When should \"%s\" be? Try 'tomorrow at 3 pm' or 'in 2 hours'." % title)
        if ms < now_ms() - 5 * 60 * 1000:
            return _fail("That time is already in the past. What future time did you mean?")
        entry = {"id": new_id("s"), "title": title[:140], "when": ms, "done": False}
        self.store.mutate(lambda s: s["schedule"].append(entry))
        msg = "Added \"%s\" for %s." % (entry["title"], _pretty(ms))
        return _ok(msg, msg, {"event": entry})

    def _t_schedule_remove(self, a):
        query = _arg(a, "query", "title", "id").lower()
        if not query:
            return _fail("Which schedule item should I remove?")

        holder = {}
        def do_remove(state):
            for i, e in enumerate(state["schedule"]):
                if e["id"].lower() == query or query in e["title"].lower():
                    holder["item"] = state["schedule"].pop(i)
                    break
            return state
        self.store.mutate(do_remove)
        item = holder.get("item")
        if not item:
            return _fail("I couldn't find \"%s\" on your schedule." % _arg(a, "query", "title", "id"))
        return _ok("Removed \"%s\" from your schedule." % item["title"])

    def _t_schedule_list(self, a):
        state = self.store.full()
        items = sorted((e for e in state["schedule"] if not e.get("done") and e.get("when", 0) >= now_ms() - 3600000), key=lambda e: e["when"])
        if not items:
            return _ok("Your schedule is clear.", "Nothing upcoming on your schedule.")
        lines = ["• %s — %s" % (e["title"], _pretty(e["when"])) for e in items[:12]]
        text = "Upcoming:\n" + "\n".join(lines)
        return _ok("%d upcoming item%s." % (len(items), "" if len(items) == 1 else "s"), text)

    def _t_remind(self, a):
        what = _clean_what(_arg(a, "what", "text", "title", "reminder"))
        if not what:
            return _fail("What should I remind you about?")
        when_raw = _arg(a, "when", "at", "time")
        ms = parse_when(when_raw) if when_raw else None
        if ms is None:
            mins = _num(a, "minutes", "mins")
            secs = _num(a, "seconds", "secs")
            if mins is not None:
                ms = now_ms() + int(mins * 60000)
            elif secs is not None:
                ms = now_ms() + int(secs * 1000)
        if ms is None:
            return _fail("When should I remind you? Try 'in 20 minutes' or 'tomorrow at 9 am'.")
        if ms <= now_ms():
            return _fail("That reminder time has already passed. When should I remind you?")
        entry = {"id": new_id("t"), "label": what[:60], "what": what[:160], "endsAt": ms, "kind": "reminder"}
        self.store.mutate(lambda s: s["timers"].append(entry))
        msg = "I'll remind you to %s at %s." % (what, _pretty(ms))
        return _ok(msg, msg, {"timer": entry})

    def _t_timer_set(self, a):
        minutes = _num(a, "minutes", "mins")
        seconds = _num(a, "seconds", "secs")
        if minutes is None and seconds is None:
            return _fail("How long should the timer run?")
        total_sec = (minutes or 0) * 60 + (seconds or 0)
        if total_sec <= 0 or total_sec > 24 * 3600:
            return _fail("Pick a timer between 1 second and 24 hours.")
        label = _arg(a, "label", "what", "name") or "Timer"
        ends = now_ms() + int(total_sec * 1000)
        entry = {"id": new_id("t"), "label": label[:60], "what": "", "endsAt": ends, "kind": "timer"}
        self.store.mutate(lambda s: s["timers"].append(entry))
        if total_sec >= 3600 and total_sec % 3600 == 0:
            dur = "%d hour%s" % (total_sec // 3600, "" if total_sec == 3600 else "s")
        elif total_sec >= 60 and total_sec % 60 == 0:
            dur = "%d minute%s" % (total_sec // 60, "" if total_sec == 60 else "s")
        else:
            dur = "%d second%s" % (int(total_sec), "" if int(total_sec) == 1 else "s")
        msg = "Timer set for %s." % dur
        if label != "Timer":
            msg = "Timer set for %s (%s)." % (dur, label)
        return _ok(msg, msg, {"timer": entry})

    def _t_timer_cancel(self, a):
        query = _arg(a, "query", "label", "what").lower()
        holder = {"removed": []}
        def cancel(state):
            keep = []
            for t in state["timers"]:
                hay = (t.get("label", "") + " " + t.get("what", "")).lower()
                if not query or query in hay:
                    holder["removed"].append(t)
                else:
                    keep.append(t)
            state["timers"] = keep
            return state
        self.store.mutate(cancel)
        removed = holder["removed"]
        if not removed:
            return _fail("I couldn't find an active timer or reminder matching that.")
        if len(removed) == 1:
            return _ok("Cancelled \"%s\"." % (removed[0].get("label") or "the timer"))
        return _ok("Cancelled %d timers and reminders." % len(removed))

    def _t_take_note(self, a):
        text = _arg(a, "text", "note", "content")
        if not text:
            return _fail("What should the note say?")
        note = {"id": new_id("n"), "text": text[:4000], "pinned": False, "at": now_ms()}
        self.store.mutate(lambda s: s["notes"].insert(0, note))
        return _ok("Note saved.", "Saved that note.", {"note": note})

    def _t_read_notes(self, a):
        query = _arg(a, "query", "about").lower()
        notes = self.store.full()["notes"]
        if query:
            notes = [n for n in notes if query in n["text"].lower()]
        notes = sorted(notes, key=lambda n: (not n.get("pinned"), -n.get("at", 0)))
        if not notes:
            return _ok("No notes found." if query else "You don't have any notes yet.",
                       "No notes match \"%s\"." % query if query else "You don't have any notes yet.")
        lines = []
        for n in notes[:10]:
            text = re.sub(r"\s+", " ", n["text"])
            lines.append("• %s%s" % (text[:240], " (pinned)" if n.get("pinned") else ""))
        text = "Notes:\n" + "\n".join(lines)
        return _ok(text[:400], text)

    def _t_remember(self, a):
        text = re.sub(r"^(that)\s+", "", _arg(a, "text", "fact", "content"), flags=re.I).strip()
        if not text:
            return _fail("What should I remember?")
        memories = self.store.full()["memory"]
        if any(m["text"].lower() == text.lower() for m in memories):
            return _ok("I already remember that.", "I already remember that — %s." % text)
        entry = {"id": new_id("m"), "text": text[:600], "at": now_ms()}
        self.store.mutate(lambda s: s["memory"].append(entry))
        return _ok("I'll remember that.", "I'll remember that — %s." % text, {"memory": entry})

    def _t_forget(self, a):
        query = re.sub(r"^(that|about)\s+", "", _arg(a, "query", "text"), flags=re.I).strip().lower()
        if not query:
            return _fail("What should I forget?")
        removed = []
        def forget(state):
            keep = []
            for m in state["memory"]:
                if query in m["text"].lower():
                    removed.append(m)
                else:
                    keep.append(m)
            state["memory"] = keep
            return state
        self.store.mutate(forget)
        if not removed:
            return _fail("I couldn't find anything about \"%s\" in my memory." % query)
        return _ok("Forgotten.", "Done — I forgot %s." % ", ".join("\"%s\"" % m["text"][:80] for m in removed[:3]))

    def _t_habit_add(self, a):
        name = _arg(a, "name", "habit", "title")
        if not name:
            return _fail("What habit should I add?")
        habits = self.store.full()["habits"]
        if any(h["name"].lower() == name.lower() for h in habits):
            return _ok("\"%s\" is already a habit." % name)
        entry = {"id": new_id("h"), "name": name[:80], "days": [], "at": now_ms()}
        self.store.mutate(lambda s: s["habits"].append(entry))
        return _ok("Added the habit \"%s\"." % entry["name"], "Added \"%s\" to your habits." % entry["name"], {"habit": entry})

    def _t_habit_check(self, a):
        name = _arg(a, "name", "habit").lower()
        habits = self.store.full()["habits"]
        if not habits:
            return _fail("You don't have any habits yet. Add one first.")
        match = None
        if name:
            match = next((h for h in habits if h["name"].lower() == name), None) or next((h for h in habits if name in h["name"].lower()), None)
            if not match:
                return _fail("I couldn't find a habit called \"%s\"." % _arg(a, "name", "habit"))
        elif len(habits) == 1:
            match = habits[0]
        else:
            return _fail("Which habit did you finish? You have: %s." % ", ".join(h["name"] for h in habits))
        today = _today()
        holder = {"already": False}
        def check(state):
            for h in state["habits"]:
                if h["id"] == match["id"]:
                    if today in h["days"]:
                        holder["already"] = True
                    else:
                        h["days"] = sorted(set(h["days"] + [today]))[-400:]
                    break
            return state
        self.store.mutate(check)
        if holder["already"]:
            return _ok("%s is already checked off today." % match["name"])
        return _ok("Checked off %s for today." % match["name"], "Checked off \"%s\" for today. Nice." % match["name"])

    def _t_habit_list(self, a):
        habits = self.store.full()["habits"]
        if not habits:
            return _ok("No habits yet.", "You don't have any habits yet. Try 'add a habit called Read 10 pages'.")
        today = _today()
        lines = []
        for h in habits:
            done = today in h.get("days", [])
            lines.append("%s %s" % ("✓" if done else "○", h["name"]))
        done_count = sum(1 for h in habits if today in h.get("days", []))
        text = "Habits today (%d/%d):\n%s" % (done_count, len(habits), "\n".join(lines))
        return _ok("%d of %d habits done today." % (done_count, len(habits)), text)

    def _t_journal_add(self, a):
        text = _arg(a, "text", "entry", "content")
        if not text:
            return _fail("What would you like to write in your journal?")
        mood = str(_arg(a, "mood", default="")).lower().strip()
        if mood not in ("great", "good", "okay", "low", "rough"):
            low = text.lower()
            if re.search(r"\b(amazing|awesome|great|wonderful|thrilled|happy|excited)\b", low):
                mood = "great"
            elif re.search(r"\b(good|fine|calm|grateful|proud)\b", low):
                mood = "good"
            elif re.search(r"\b(rough|awful|terrible|horrible|angry|furious|devastated|miserable)\b", low):
                mood = "rough"
            elif re.search(r"\b(sad|down|low|tired|lonely|anxious|stressed|worried|overwhelmed)\b", low):
                mood = "low"
            else:
                mood = "okay"
        entry = {"id": new_id("j"), "mood": mood, "text": text[:5000], "at": now_ms()}
        self.store.mutate(lambda s: s["journal"].insert(0, entry))
        warm = {"great": "Love that for you.", "good": "That sounds good.", "okay": "Thanks for checking in with yourself.",
                "low": "I'm glad you wrote it down. Be gentle with yourself.", "rough": "That sounds heavy. I'm here."}.get(mood, "")
        msg = ("Saved to your journal. " + warm).strip()
        return _ok(msg, msg, {"entry": entry})

    def _t_journal_read(self, a):
        entries = self.store.full()["journal"]
        if not entries:
            return _ok("Your journal is empty.", "Your journal is empty for now.")
        limit = int(max(1, min(10, _num(a, "limit", "count", default=5) or 5)))
        lines = []
        for e in sorted(entries, key=lambda x: -x.get("at", 0))[:limit]:
            when = datetime.fromtimestamp(e["at"] / 1000.0).strftime("%b %d")
            mood = e.get("mood") or "okay"
            lines.append("%s (%s): %s" % (when, mood, re.sub(r"\s+", " ", e["text"])[:300]))
        text = "Recent journal:\n" + "\n".join(lines)
        return _ok(text[:400], text)

    def _t_focus_start(self, a):
        if self.store.full()["focus"].get("active"):
            active = self.store.full()["focus"]["active"]
            return _fail("A focus session is already running (%s). Want me to stop it first?" % active.get("label", "Focus"))
        minutes = int(max(1, min(240, _num(a, "minutes", "mins", default=25) or 25)))
        label = _arg(a, "label", "task", "what") or "Focus"
        now = now_ms()
        active = {"id": new_id("f"), "label": label[:40], "minutes": minutes, "startedAt": now, "endsAt": now + minutes * 60000}
        def start(state):
            state["focus"] = state.get("focus") or {"active": None, "sessions": []}
            state["focus"]["active"] = active
            return state
        self.store.mutate(start)
        msg = "Focus started: %d minutes on %s. I'll be here — go do the thing." % (minutes, label)
        return _ok(msg, msg, {"focus": active})

    def _t_focus_stop(self, a):
        active = self.store.full()["focus"].get("active")
        if not active:
            return _fail("No focus session is running.")
        session = {"id": active.get("id") or new_id("f"), "minutes": active.get("minutes", 25), "endedAt": now_ms()}
        def stop(state):
            state["focus"] = state.get("focus") or {"active": None, "sessions": []}
            state["focus"]["active"] = None
            state["focus"]["sessions"] = (state["focus"].get("sessions") or [])[-499:] + [session]
            return state
        self.store.mutate(stop)
        return _ok("Focus session wrapped. Nice work.", "Ended the focus session (%s, %d minutes logged). Nice work." % (active.get("label", "Focus"), session["minutes"]), {"session": session})

    def _t_system_info(self, a):
        info = bridge.system_info()
        text = "Platform: %s\nCPU: %s\nMemory: %s\nBattery: %s\nDisk: %s\nHost: %s" % (
            info["platform"], info["cpu"], info["memory"], info["battery"], info["disk"], info["hostname"])
        return _ok(text[:400], text, {"system": info})

    def _t_disk_space(self, a):
        ok, msg = bridge.disk_space(_arg(a, "path", "folder", default=None))
        return _ok(msg) if ok else _fail(msg)

    def _t_clipboard_read(self, a):
        ok, msg, text = bridge.clipboard_read()
        if not ok:
            return _fail(msg)
        if not text.strip():
            return _ok("Your clipboard is empty.", "Your clipboard is empty.")
        preview = text.strip()[:1500]
        return _ok("Read the clipboard (%d characters)." % len(text), "Clipboard says:\n" + preview, {"text": text[:20000]})

    def _t_clipboard_write(self, a):
        text = _arg(a, "text", "content")
        if not text:
            return _fail("What should I copy?")
        ok, msg = bridge.clipboard_write(text)
        return _ok(msg) if ok else _fail(msg)

    def _t_find_files(self, a):
        query = _arg(a, "query", "name", "filename")
        folder = _arg(a, "folder", "path", default=None)
        ok, msg, hits = bridge.find_files(query, folder)
        if not ok:
            return _fail(msg)
        return _ok(msg, msg + "\n" + "\n".join(hits[:15]), {"files": hits})

    def _t_create_document(self, a):
        raw_name = _arg(a, "filename", "title", "name") or "Raphael Note"
        content = _arg(a, "content", "text", "body")
        raw_name = os.path.basename(str(raw_name))
        stem, ext = os.path.splitext(raw_name)
        ext = ext.lower() if ext.lower() in (".md", ".txt", ".csv", ".html", ".json") else ".md"
        stem = re.sub(r"[^A-Za-z0-9 _.-]+", "", stem).strip(" .-")[:70] or "Raphael Note"
        folder = _arg(a, "folder", "path", default="")
        if folder:
            target_dir = Path(str(folder)).expanduser()
            if not target_dir.is_dir():
                return _fail("That folder doesn't exist.")
        else:
            desktop = Path.home() / "Desktop"
            docs = Path.home() / "Documents"
            target_dir = desktop if desktop.is_dir() else (docs if docs.is_dir() else Path.home())
        path = target_dir / (stem + ext)
        n = 2
        while path.exists():
            path = target_dir / ("%s-%d%s" % (stem, n, ext))
            n += 1
        try:
            if ext == ".html":
                body = "<!doctype html><meta charset=\"utf-8\"><title>%s</title><pre>%s</pre>\n" % (html.escape(stem), html.escape(content))
            else:
                body = content if content.endswith("\n") else content + "\n"
            path.write_text(body, encoding="utf-8")
        except OSError:
            return _fail("I couldn't write that document.")
        msg = "Created %s." % path
        return _ok(msg, msg, {"path": str(path)})

    def _t_screenshot(self, a):
        ok, msg, path = bridge.screenshot(_arg(a, "path", default=None) or None)
        return _ok(msg, msg, {"path": path}) if ok else _fail(msg)

    def _t_gmail_unread(self, a):
        settings = self.store.full()["settings"]
        if not settings.get("gmailAppPassword") or not settings.get("gmailEmail"):
            return _fail("Gmail isn't set up yet. Open Settings → Apps and add your address and a Google App Password.")
        limit = int(max(1, min(10, _num(a, "limit", "count", default=5) or 5)))
        text = mail.unread_text(settings.get("gmailEmail", ""), settings.get("gmailAppPassword", ""), limit)
        if text.startswith("Gmail isn't set up") or "rejected that login" in text or "couldn't reach" in text or "took too long" in text:
            return _fail(text)
        return _ok(text[:400], text)

    def _t_daily_briefing(self, a):
        state = self.store.full()
        s = state["settings"]
        now = datetime.now()
        hour = now.hour
        greet = "Good morning" if hour < 12 else ("Good afternoon" if hour < 18 else "Good evening")
        name = s.get("userName") or "friend"
        lines = ["%s, %s. It's %s." % (greet, name, now.strftime("%A, %B %d").replace(" 0", " "))]
        city = s.get("homeCity", "")
        if city:
            try:
                w = web.get_weather(city, s.get("units", "imperial"))
                lines.append("Weather in %s: %d%s and %s, high %d%s, low %d%s." % (
                    w["city"], w["temp"], w["unit"], w["desc"], w["high"], w["unit"], w["low"], w["unit"]))
            except web.WebError:
                pass
        upcoming = sorted((e for e in state["schedule"] if not e.get("done") and e.get("when", 0) >= now_ms() - 3600000), key=lambda e: e["when"])
        today = _today()
        todays = [e for e in upcoming if datetime.fromtimestamp(e["when"] / 1000.0).strftime("%Y-%m-%d") == today]
        if todays:
            lines.append("Today: " + "; ".join("%s at %s" % (e["title"], datetime.fromtimestamp(e["when"] / 1000.0).strftime("%I:%M %p").lstrip("0")) for e in todays[:6]) + ".")
        elif upcoming:
            lines.append("Nothing else today. Next up: %s — %s." % (upcoming[0]["title"], _pretty(upcoming[0]["when"])))
        else:
            lines.append("Your schedule is clear today.")
        habits = state["habits"]
        if habits:
            open_habits = [h["name"] for h in habits if today not in h.get("days", [])]
            if open_habits:
                lines.append("Habits still open: " + ", ".join(open_habits[:6]) + ".")
            else:
                lines.append("All your habits are done for today. Lovely.")
        if s.get("gmailAppPassword") and s.get("gmailEmail"):
            summary = mail.unread_text(s["gmailEmail"], s["gmailAppPassword"], 3)
            if "unread email" in summary and "rejected" not in summary and "couldn't reach" not in summary:
                lines.append(summary.split("\n")[0])
        text = "\n".join(lines)
        return _ok(text[:400], text)

    def _t_quit_self(self, a):
        if self.shutdown_cb:
            threading.Timer(1.2, self.shutdown_cb).start()
        return _ok("Shutting Raphael down. See you soon.", "Shutting Raphael down. See you soon.")
