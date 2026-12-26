"""Local JSON store for everything Raphael knows."""

import copy
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from .config import clean_settings, default_state


def now_ms():
    return int(time.time() * 1000)


def new_id(prefix=""):
    return (str(prefix) if prefix else "") + secrets.token_hex(5)


def _as_ms(value, fallback=None):
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return now_ms() if fallback is None else fallback
    if number < 100000000000:
        number *= 1000
    return number


def _text(value, limit):
    return str("" if value is None else value).strip()[:limit]


def _clean_action(item):
    if not isinstance(item, dict):
        return None
    tool = _text(item.get("tool"), 40)
    if not tool:
        return None
    out = {"tool": tool, "ok": bool(item.get("ok", True))}
    args = item.get("args")
    if isinstance(args, dict):
        out["args"] = _json_safe(args, 2)
    result = item.get("result")
    if result is not None:
        out["result"] = _text(result, 800)
    return out


def _json_safe(value, depth=0):
    if depth > 3:
        return None
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        return value if value == value else None
    if isinstance(value, str):
        return value[:4000]
    if isinstance(value, list):
        return [_json_safe(v, depth + 1) for v in value[:40]]
    if isinstance(value, dict):
        return {str(k)[:60]: _json_safe(v, depth + 1) for k, v in list(value.items())[:40]}
    return None


def _clean_note(x):
    if not isinstance(x, dict) or not _text(x.get("text"), 1):
        return None
    return {"id": _text(x.get("id"), 60) or new_id("n"), "text": _text(x.get("text"), 4000),
            "pinned": bool(x.get("pinned")), "at": _as_ms(x.get("at"))}


def _clean_memory(x):
    if not isinstance(x, dict) or not _text(x.get("text"), 1):
        return None
    return {"id": _text(x.get("id"), 60) or new_id("m"), "text": _text(x.get("text"), 600),
            "at": _as_ms(x.get("at"))}


def _clean_schedule(x):
    if not isinstance(x, dict) or not _text(x.get("title"), 1):
        return None
    try:
        when = _as_ms(x.get("when"), 0)
    except Exception:
        when = 0
    if not when:
        return None
    return {"id": _text(x.get("id"), 60) or new_id("s"), "title": _text(x.get("title"), 140),
            "when": when, "done": bool(x.get("done"))}


def _clean_habit(x):
    if not isinstance(x, dict) or not _text(x.get("name"), 1):
        return None
    days = x.get("days") if isinstance(x.get("days"), list) else []
    clean_days = []
    seen = set()
    for day in days[:400]:
        day = str(day)
        if re.match(r"^\d{4}-\d{2}-\d{2}$", day) and day not in seen:
            seen.add(day)
            clean_days.append(day)
    return {"id": _text(x.get("id"), 60) or new_id("h"), "name": _text(x.get("name"), 80),
            "days": clean_days, "at": _as_ms(x.get("at"))}


def _clean_journal(x):
    if not isinstance(x, dict) or not _text(x.get("text"), 1):
        return None
    mood = _text(x.get("mood"), 12).lower()
    if mood not in ("great", "good", "okay", "low", "rough"):
        mood = ""
    return {"id": _text(x.get("id"), 60) or new_id("j"), "mood": mood,
            "text": _text(x.get("text"), 5000), "at": _as_ms(x.get("at"))}


def _clean_timer(x):
    if not isinstance(x, dict):
        return None
    try:
        ends = _as_ms(x.get("endsAt"), 0)
    except Exception:
        ends = 0
    if not ends:
        return None
    kind = x.get("kind") if x.get("kind") in ("timer", "reminder") else "timer"
    label = _text(x.get("label"), 80) or ("Reminder" if kind == "reminder" else "Timer")
    return {"id": _text(x.get("id"), 60) or new_id("t"), "label": label,
            "what": _text(x.get("what"), 160), "endsAt": ends, "kind": kind}


def _clean_focus(raw):
    out = {"active": None, "sessions": []}
    if not isinstance(raw, dict):
        return out
    active = raw.get("active")
    if isinstance(active, dict) and active:
        try:
            minutes = max(1, min(240, int(float(active.get("minutes") or 25))))
        except (TypeError, ValueError):
            minutes = 25
        started = _as_ms(active.get("startedAt"))
        ends = _as_ms(active.get("endsAt"), started + minutes * 60000)
        item = {"id": _text(active.get("id"), 60) or new_id("f"),
                "label": _text(active.get("label"), 40) or "Focus", "minutes": minutes,
                "startedAt": started, "endsAt": ends}
        if active.get("pausedAt"):
            item["pausedAt"] = _as_ms(active.get("pausedAt"))
        out["active"] = item
    sessions = raw.get("sessions") if isinstance(raw.get("sessions"), list) else []
    for s in sessions[:500]:
        if not isinstance(s, dict):
            continue
        try:
            minutes = max(1, min(240, int(float(s.get("minutes") or 25))))
        except (TypeError, ValueError):
            minutes = 25
        out["sessions"].append({"id": _text(s.get("id"), 60) or new_id("f"),
                                "minutes": minutes, "endedAt": _as_ms(s.get("endedAt"))})
    return out


def _clean_message(m):
    if not isinstance(m, dict) or m.get("role") not in ("user", "assistant"):
        return None
    out = {"id": _text(m.get("id"), 60) or new_id("x"), "role": m.get("role"),
           "text": _text(m.get("text"), 8000), "at": _as_ms(m.get("at"))}
    actions = m.get("actions")
    if isinstance(actions, list) and actions:
        out["actions"] = [a for a in (_clean_action(x) for x in actions[:12]) if a]
    pending = m.get("pending")
    if isinstance(pending, dict) and pending.get("id"):
        out["pending"] = {"id": _text(pending.get("id"), 80), "tool": _text(pending.get("tool"), 40),
                          "args": _json_safe(pending.get("args") if isinstance(pending.get("args"), dict) else {}, 2),
                          "preview": _text(pending.get("preview"), 500), "say": _text(pending.get("say"), 1000)}
    if m.get("error"):
        out["error"] = True
    return out


def _clean_chat(c):
    if not isinstance(c, dict) or not c.get("id"):
        return None
    messages = c.get("messages") if isinstance(c.get("messages"), list) else []
    clean_msgs = [m for m in (_clean_message(x) for x in messages[-60:]) if m]
    return {"id": _text(c.get("id"), 60), "title": _text(c.get("title"), 100) or "New chat",
            "at": _as_ms(c.get("at")), "messages": clean_msgs}


def clean_collections(payload):
    out = {}
    if not isinstance(payload, dict):
        return out
    lists = {
        "notes": (_clean_note, 500), "memory": (_clean_memory, 500),
        "schedule": (_clean_schedule, 500), "habits": (_clean_habit, 100),
        "journal": (_clean_journal, 500), "timers": (_clean_timer, 100),
    }
    for key, (cleaner, limit) in lists.items():
        if key in payload and isinstance(payload[key], list):
            out[key] = [x for x in (cleaner(v) for v in payload[key][:limit]) if x]
    if "focus" in payload and isinstance(payload["focus"], dict):
        out["focus"] = _clean_focus(payload["focus"])
    if "chats" in payload and isinstance(payload["chats"], list):
        out["chats"] = [x for x in (_clean_chat(c) for c in payload["chats"][:20]) if x]
    return out


class Store:
    def __init__(self, data_dir=None):
        base = data_dir or os.environ.get("RAPHAEL_HOME") or str(Path.home() / ".raphael")
        self.dir = Path(base).expanduser()
        self.dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(str(self.dir), 0o700)
        except OSError:
            pass
        self.path = self.dir / "raphael2.json"
        self.lock = threading.RLock()
        self.state = self._load()

    def _load(self):
        if not self.path.exists():
            return default_state()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                raise ValueError("not an object")
        except (OSError, ValueError):
            try:
                self.path.replace(self.path.with_name(self.path.name + ".corrupt"))
            except OSError:
                pass
            return default_state()
        state = default_state()
        state["settings"] = clean_settings(raw.get("settings") if isinstance(raw.get("settings"), dict) else {})
        state.update(clean_collections(raw))
        return state

    def _save_locked(self):
        tmp = self.path.with_name(self.path.name + ".tmp")
        raw = json.dumps(self.state, ensure_ascii=False, indent=1)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(raw)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        try:
            os.chmod(str(tmp), 0o600)
        except OSError:
            pass
        os.replace(str(tmp), str(self.path))

    def full(self):
        with self.lock:
            return copy.deepcopy(self.state)

    def public(self):
        with self.lock:
            out = copy.deepcopy(self.state)
        settings = out.get("settings", {})
        password = settings.pop("gmailAppPassword", "")
        email = settings.pop("gmailEmail", "")
        out["gmail"] = {"email": email, "configured": bool(password)}
        return out

    def mutate(self, fn):
        with self.lock:
            result = fn(self.state)
            if result is not None:
                self.state = result
            self._save_locked()
            return self.public()

    def update_settings(self, partial):
        with self.lock:
            self.state["settings"] = clean_settings(partial, self.state["settings"])
            self._save_locked()
            return self.public()

    def update_collections(self, payload):
        with self.lock:
            clean = clean_collections(payload)
            self.state.update(clean)
            self._save_locked()
            return self.public()

    def set_gmail(self, email=None, app_password=None, clear=False):
        with self.lock:
            settings = self.state["settings"]
            if clear:
                settings["gmailEmail"] = ""
                settings["gmailAppPassword"] = ""
            else:
                if email is not None:
                    settings["gmailEmail"] = _text(email, 200)
                if app_password:
                    settings["gmailAppPassword"] = str(app_password).strip()
            self._save_locked()
            return self.public()

    def backup(self):
        with self.lock:
            data = copy.deepcopy(self.state)
            data["settings"]["gmailAppPassword"] = ""
            return data

    def restore(self, backup):
        if not isinstance(backup, dict):
            raise ValueError("Backup must be a JSON object.")
        with self.lock:
            current = self.state
            new = default_state()
            new["settings"] = clean_settings(backup.get("settings") if isinstance(backup.get("settings"), dict) else {})
            new.update(clean_collections(backup))
            old_settings = current.get("settings", {})
            if not new["settings"].get("gmailAppPassword") and old_settings.get("gmailAppPassword"):
                if new["settings"].get("gmailEmail") == old_settings.get("gmailEmail"):
                    new["settings"]["gmailAppPassword"] = old_settings["gmailAppPassword"]
            self.state = new
            self._save_locked()
            return self.public()

    def reset(self):
        with self.lock:
            self.state = default_state()
            self._save_locked()
            return self.public()

    def context(self):
        state = self.full()
        s = state["settings"]
        now = time.localtime()
        today = time.strftime("%Y-%m-%d", now)
        lines = []
        name = s.get("userName") or "unknown"
        lines.append("Person's name: %s" % name)
        if s.get("homeCity"):
            lines.append("Home city: %s" % s["homeCity"])
        if state.get("memory"):
            lines.append("Remembered facts: " + "; ".join(m["text"] for m in state["memory"][-20:]))
        upcoming = sorted((e for e in state["schedule"] if not e.get("done") and e.get("when", 0) >= now_ms() - 3600000), key=lambda e: e["when"])[:6]
        if upcoming:
            items = []
            for e in upcoming:
                try:
                    when = time.strftime("%a %b %d %I:%M %p", time.localtime(e["when"] / 1000.0))
                except (OSError, ValueError):
                    when = "soon"
                items.append("%s at %s" % (e["title"], when))
            lines.append("Upcoming schedule: " + "; ".join(items))
        else:
            lines.append("Upcoming schedule: none")
        habits = state.get("habits", [])
        if habits:
            done = [h["name"] for h in habits if today in h.get("days", [])]
            pending = [h["name"] for h in habits if h["name"] not in done]
            parts = []
            if done:
                parts.append("done today: " + ", ".join(done))
            if pending:
                parts.append("still open: " + ", ".join(pending))
            lines.append("Habits: " + "; ".join(parts))
        active = state.get("focus", {}).get("active")
        if active:
            lines.append("Focus session running: %s for %s minutes" % (active.get("label", "Focus"), active.get("minutes", 25)))
        return "\n".join(lines)
