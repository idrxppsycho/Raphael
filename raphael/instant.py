"""Fast, reliable replies for clear commands that don't need the model."""

import re
import time
from datetime import datetime
from pathlib import Path

from . import bridge
from .config import THEMES
from .timeparse import parse_when

THEME_NAMES = {
    "arc": "Arc", "midnight": "Midnight", "sakura": "Sakura", "ember": "Ember",
    "amethyst": "Amethyst", "ocean": "Ocean", "matcha": "Matcha", "graphite": "Graphite", "daylight": "Daylight",
}
THEME_ALIASES = {"light": "daylight", "light mode": "daylight", "dark": "midnight", "dark mode": "midnight"}
GREETINGS = re.compile(r"^(hi|hello|hey|yo|hiya|howdy|sup|what's up|whats up|good morning|good afternoon|good evening|good night)( there| raphael)?[!. ]*$", re.I)
THANKS = re.compile(r"^(thanks|thank you|thanks a lot|thank you so much|thx|ty|appreciate it|cheers)( raphael)?[!. ]*$", re.I)


def _result(say, actions=None, pending=None):
    out = {"ok": True, "say": str(say or "").strip()[:4000], "actions": actions or []}
    if pending:
        out["pending"] = pending
    return out


def _run(tools, tool, args, say=None):
    res = tools.execute(tool, args)
    action = {"tool": tool, "args": args, "result": res["result"][:400], "ok": res["ok"]}
    text = say if say is not None else (res["observation"] if res["ok"] else res["result"])
    return _result(text[:4000], [action])


def _ask(tools, tool, args):
    pending, failure = tools.make_pending(tool, args)
    if failure:
        return _result(failure["result"])
    return _result(pending["say"], pending=pending)


def _strip_address(text):
    s = re.sub(r"^(?:hey|hi|hello|ok|okay|yo)\b[\s,!:.-]*", "", text, flags=re.I)
    s = re.sub(r"^raphael\b[\s,!:.-]*", "", s, flags=re.I)
    s = re.sub(r"^(?:please|can you|could you|would you|will you)\b[\s,]+", "", s, flags=re.I)
    s = re.sub(r"\s+please[!.?]*$", "", s, flags=re.I)
    return s.strip()


def _pick(options, seed=""):
    return options[int(time.time() // 60 + len(seed)) % len(options)]


def _m(pattern, text):
    return re.match(pattern, text, flags=re.I)


def _fmt_time(dt):
    hour = dt.hour % 12 or 12
    return "%d:%02d %s" % (hour, dt.minute, "AM" if dt.hour < 12 else "PM")


def _split_when(text):
    pattern = (r"\s+(?=(?:in\s+\d|at\s+|@|tomorrow\b|today\b|tonight\b|next\s+\w|this\s+(?:morning|afternoon|evening)|"
               r"on\s+(?:mon|tue|wed|thu|fri|sat|sun)|for\s+(?:tomorrow|today|tonight|\d+\s*(?:min|hour|sec|second|minute))))")
    m = re.search(pattern, text, flags=re.I)
    if not m:
        return text.strip(), ""
    what = text[:m.start()].strip(" ,")
    when = text[m.start():].strip()
    when = re.sub(r"^for\s+(?=\d)", "", when, flags=re.I)
    if re.match(r"^\d+(?:\.\d+)?\s*(?:minutes?|mins?|hours?|hrs?|seconds?|secs?)$", when, flags=re.I):
        when = "in " + when
    return what, when


def handle(text, store, tools):
    raw = re.sub(r"\s+", " ", str(text or "").strip())
    if not raw:
        return None
    low = raw.lower()
    bare = low.strip(" ?!.,")
    settings = store.full()["settings"]
    user = settings.get("userName", "")
    hour = datetime.now().hour
    time_greet = "Good morning" if hour < 12 else ("Good afternoon" if hour < 18 else "Good evening")

    if GREETINGS.match(bare):
        if "good night" in bare:
            return _result("Good night%s. Sleep well." % (", " + user if user else ""))
        if "good morning" in bare:
            return _result(_pick(["%s%s. What are we getting into today?" % (time_greet, ", " + user if user else ""),
                                  "Morning%s! Coffee first, or are we diving in?" % (", " + user if user else "")], bare))
        if "good afternoon" in bare or "good evening" in bare:
            return _result("%s%s. What can I do for you?" % (time_greet, ", " + user if user else ""))
        return _result(_pick(["Hey%s. What's on your mind?" % (", " + user if user else ""),
                              "Hi%s — good to see you." % (", " + user if user else ""),
                              "Hey there%s. What do you need?" % (", " + user if user else "")], bare))
    if THANKS.match(bare):
        return _result(_pick(["Anytime%s." % (", " + user if user else ""), "You're welcome. I've got you.", "Happy to help."], bare))
    if re.match(r"^(how are you( doing| today)?|how's it going|how are things|how have you been|you good|you okay)[?!. ]*$", bare):
        return _result("Running clean and glad to be here. How are you feeling?")
    if re.match(r"^(who are you|what are you|tell me about yourself|what's your name|what is your name|who is raphael|what model are you|which model are you|are you raphllm)[?!. ]*$", bare):
        return _result("I'm Raphael — your corner-of-the-screen companion. My mind is raphLLM 2.0: a hosted upstream (the default gateway has two fallbacks), or a local Ollama Modelfile built on qwen3.5:4b. I'm not trained weights yet — a weight-trained raphLLM is the goal one day. I chat, remember what matters, and actually get things done on your computer.")
    if re.match(r"^(help|what can you do|what do you do|commands|your commands|capabilities|what are your features|show me what you can do)[?!. ]*$", bare):
        return _result("I can chat naturally, open apps and sites, check weather and news, search the web, set reminders and timers, keep notes and memories, run focus sessions, track habits, journal with you, manage your schedule, check Gmail, and look after your computer. Just ask the way you'd ask a friend.")

    cmd = _strip_address(raw).strip(" ?!.")
    if not cmd:
        return None
    c = cmd.lower()

    m = _m(r"^(?:my name is|call me|set my name to|you can call me)\s+(.{1,40})$", cmd)
    if m:
        new_name = m.group(1).strip(" .").title()[:80]
        store.update_settings({"userName": new_name})
        return _result("Nice to meet you, %s. I'll remember that." % new_name)
    if re.match(r"^(what's my name|what is my name|who am i|do you know my name)$", c):
        return _result("You're %s — of course I remember." % user if user else "I don't know your name yet. Tell me \"my name is …\" and I'll keep it.")
    m = _m(r"^(?:my city is|i live in|set (?:my )?(?:home )?city to|home city is)\s+(.{1,60})$", cmd)
    if m:
        city = m.group(1).strip(" .").title()[:80]
        store.update_settings({"homeCity": city})
        return _result("Got it — %s is home now. I'll use it for weather and your briefing." % city)
    if re.match(r"^(where do i live|what's my (home )?city|what is my (home )?city)$", c):
        return _result("%s is your home city." % settings.get("homeCity") if settings.get("homeCity") else "You haven't told me your city yet. Say \"my city is …\".")
    m = (re.match(r"^(?:change|set|switch|use)\s+(?:the\s+)?theme\s+to\s+([a-z ]+)$", c)
         or re.match(r"^switch\s+to\s+([a-z ]+?)(?:\s+theme)?$", c)
         or re.match(r"^use\s+(?:the\s+)?([a-z ]+?)\s+theme$", c)
         or re.match(r"^(?:theme|change theme to)\s+([a-z ]+)$", c))
    if m:
        wanted = m.group(1).strip()
        wanted = THEME_ALIASES.get(wanted, wanted)
        if wanted in THEMES:
            store.update_settings({"theme": wanted})
            action = {"tool": "theme", "args": {"theme": wanted}, "result": "Theme: %s" % wanted, "ok": True}
            return _result("Switched to the %s theme." % THEME_NAMES[wanted], [action])
        return _result("I have these themes: %s. Which one sounds good?" % ", ".join(THEME_NAMES[t] for t in THEMES))
    if re.match(r"^(list|show|what are)( the| my)? themes$", c):
        return _result("Themes: %s. Say \"change theme to Sakura\" to switch." % ", ".join(THEME_NAMES[t] for t in THEMES))

    if re.match(r"^(what time is it|what's the time|what is the time|tell me the time|current time|time)$", c):
        return _result("It's %s." % _fmt_time(datetime.now()))
    if re.match(r"^(what's the date|what is the date|what's today's date|what is today's date|what day is it|what day is today|today's date|date)$", c):
        now = datetime.now()
        return _result("Today is %s, %s %d, %d." % (now.strftime("%A"), now.strftime("%B"), now.day, now.year))

    if re.match(r"^(daily )?briefing$|^brief me$|^catch me up$|^morning briefing$|^evening briefing$|^what's my day( look like)?$|^what is my day( look like)?$|^how's my day( looking| shaping up)?$|^what do i have today$", c):
        return _run(tools, "daily_briefing", {})

    m = (_m(r"^(?:what's|what is|how's|how is|tell me)\s+(?:the\s+)?weather(?:\s+like)?(?:\s+(?:in|for)\s+(.+?))?$", cmd)
         or _m(r"^weather(?:\s+(?:in|for)\s+(.+?))?$", cmd)
         or _m(r"^(?:will it|is it going to|is it gonna)\s+rain(?:\s+(?:in|for)\s+(.+?))?(?:\s+today)?$", cmd))
    if m:
        city = (m.group(1) or "").strip() if m.lastindex else ""
        city = re.sub(r"\s+(?:right now|today|tonight|tomorrow|outside|this week)$", "", city, flags=re.I).strip()
        city = re.sub(r"^the\s+", "", city, flags=re.I)
        city = city or settings.get("homeCity", "")
        if not city:
            return _result("Which city should I check? You can also set your home city in Settings → General.")
        return _run(tools, "weather", {"city": city})

    m = (_m(r"^(?:tell me |give me |show me )?(?:the )?(news|headlines|top stories|latest news)(?:\s+(?:about|on)\s+(.+))?$", cmd)
         or _m(r"^what's (?:in |on )?the news(?:\s+(?:about|on)\s+(.+))?$", cmd)
         or _m(r"^what is (?:in |on )?the news(?:\s+(?:about|on)\s+(.+))?$", cmd))
    if m:
        topic = ""
        if m.lastindex:
            topic = next((g for g in reversed(m.groups()) if g and g not in ("news", "headlines", "top stories", "latest news")), "") or ""
        return _run(tools, "news", {"topic": topic.strip()})

    m = _m(r"^(?:search(?:\s+the\s+web)?(?:\s+for)?|google|look up|lookup|web search(?:\s+for)?)\s+(?!my\s+(?:notes|memory|journal|schedule|habits|gmail|email|inbox|files)\b)(.+)$", cmd)
    if m:
        query = m.group(1).strip(" ?.")
        if query:
            return _run(tools, "web_search", {"query": query})

    m = _m(r"^(?:schedule|add to (?:my )?schedule|put on (?:my )?schedule|add to (?:my )?calendar)\s*[:\-]?\s+(.+)$", cmd)
    if m:
        what, when = _split_when(m.group(1))
        if when and what:
            if parse_when(when) is None:
                return _result("I couldn't pin down that time. Try something like \"tomorrow at 3 pm\" or \"in 2 hours\".")
            return _run(tools, "schedule_add", {"title": what, "when": when})
        if what and not when:
            return _result("When should I schedule \"%s\"? Add a time like \"tomorrow at 3 pm\"." % what)
    m = _m(r"^(?:remove|delete|cancel)\s+(.+?)\s+from\s+my\s+(?:schedule|calendar)$", cmd)
    if m:
        return _run(tools, "schedule_remove", {"query": m.group(1).strip()})
    if re.match(r"^(?:what's|what is|show(?: me)?|list|tell me)\s+(?:on\s+)?my\s+(?:schedule|calendar|events|agenda)$|^my schedule$|^upcoming events?$|^what do i have (?:tomorrow|coming up|on my schedule)$|^(?:what's|what is) on my (?:schedule|calendar|agenda)$|^schedule$", c):
        return _run(tools, "schedule_list", {})

    m = _m(r"^(?:take (?:a )?note|note that|note this|make a note(?: that| of)?|add (?:a )?note)(?:[:\s]+)(.+)$", cmd) or _m(r"^note\s*[:\-]\s*(.+)$", cmd)
    if m:
        return _run(tools, "take_note", {"text": m.group(1).strip()})
    m = re.match(r"^(?:show|read|what are|list|see)\s+(?:me\s+)?my\s+notes(?:\s+(?:about|with|mentioning)\s+(.+))?$|^my notes$", c)
    if m:
        query = (m.group(1) or "").strip() if m.lastindex else ""
        return _run(tools, "read_notes", {"query": query})

    m = _m(r"^(?:remember|keep in mind|don't forget|dont forget)\s+(?!to\b)(?:that\s+)?(.+)$", cmd)
    if m:
        return _run(tools, "remember", {"text": m.group(1).strip()})
    if re.match(r"^what do you (?:remember|know)(?: about me)?$|^what have you remembered$", c):
        memories = store.full()["memory"]
        if not memories:
            return _result("I don't have anything saved yet. Tell me \"remember that …\".")
        return _result("Here's what I remember: " + "; ".join(x["text"] for x in memories[-10:]) + ".")
    m = _m(r"^forget\s+(?!it$|about it$|that$)(?:that\s+|about\s+)?(.+)$", cmd)
    if m:
        return _run(tools, "forget", {"query": m.group(1).strip()})

    m = _m(r"^remind me\s+(in\s+.+?|at\s+.+?)\s+to\s+(.+)$", cmd)
    if m:
        return _run(tools, "remind", {"what": m.group(2).strip(), "when": m.group(1).strip()})
    m = _m(r"^remind me\s+(?:to\s+|about\s+)?(.+)$", cmd)
    if m:
        what, when = _split_when(m.group(1))
        if not when:
            return _result("When should I remind you to %s? Try \"remind me to %s in 20 minutes\"." % (what, what))
        return _run(tools, "remind", {"what": what, "when": when})
    m = _m(r"^(?:set|create|add)\s+(?:a\s+)?reminder\s+(?:to\s+|about\s+)?(.+)$", cmd)
    if m:
        what, when = _split_when(m.group(1))
        if not when:
            return _result("When should I remind you to %s?" % what)
        return _run(tools, "remind", {"what": what, "when": when})

    m = (_m(r"^(?:set|start)\s+(?:a\s+|me\s+a\s+)?timer(?:\s+for)?\s+(\d+(?:\.\d+)?)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)\b(?:\s+(?:for|on|called|named)?\s*(.*))?$", cmd)
         or _m(r"^(\d+(?:\.\d+)?)[- ]?(second|minute|hour)s?\s+timer(?:\s+(?:for|on|called|named)?\s*(.*))?$", cmd))
    if m:
        n = float(m.group(1))
        unit = m.group(2)
        label = (m.group(3) or "").strip(" .") if m.lastindex and m.lastindex >= 3 else ""
        if unit.startswith("s"):
            args = {"seconds": n}
        elif unit.startswith("h"):
            args = {"minutes": n * 60}
        else:
            args = {"minutes": n}
        if label:
            args["label"] = label
        return _run(tools, "timer_set", args)
    m = re.match(r"^(?:cancel|stop|clear|remove)\s+(?:my\s+|the\s+|all\s+)?(timers?|reminders?)(?:\s+(.+))?$", c)
    if m:
        return _run(tools, "timer_cancel", {"query": (m.group(2) or "").strip()})

    m = _m(r"^(?:add|create|new|track)\s+(?:a\s+)?(?:new\s+)?habit(?:\s+(?:called|named|to|for))?\s*[:\-]?\s*(.+)$", cmd)
    if m:
        return _run(tools, "habit_add", {"name": m.group(1).strip(" .")})
    m = _m(r"^(?:i\s+)?(?:did|finished|completed|checked(?: off)?)\s+(?:my\s+)?habit(?:\s+(?:called|named)?)?\s*(.+)$", cmd) or _m(r"^done with (?:my )?habit (.+)$", cmd)
    if m:
        return _run(tools, "habit_check", {"name": m.group(1).strip(" .")})
    m = _m(r"^(?:check|mark|tick)\s+(?:off\s+)?(?:my\s+)?habit(?:\s+(?:called|named)?)?\s*(.+)$", cmd)
    if m:
        return _run(tools, "habit_check", {"name": m.group(1).strip(" .")})
    m = _m(r"^(?:check|mark)\s+(?:off\s+)?(.+?)(?:\s+as\s+done|\s+done)?$", cmd)
    if m and (store.full()["habits"] and any(m.group(1).strip(" .").lower() in h["name"].lower() for h in store.full()["habits"])):
        return _run(tools, "habit_check", {"name": m.group(1).strip(" .")})
    if re.match(r"^(?:show(?: me)?|list|what are)\s+my\s+habits$|^my habits$|^habits$|^habit (?:status|list|progress)$|^how are my habits(?: doing)?$", c):
        return _run(tools, "habit_list", {})

    m = _m(r"^log (?:my )?mood(?: as|:)?\s*(great|good|okay|low|rough)\b(?:[:\-]\s*(.+))?$", cmd)
    if m:
        mood = m.group(1)
        entry = (m.group(2) or "").strip() or "Feeling %s today." % mood
        return _run(tools, "journal_add", {"text": entry, "mood": mood})
    m = _m(r"^(?:journal|dear diary|write in my journal|journal entry|log in my journal)[:\s]+(.+)$", cmd)
    if m:
        return _run(tools, "journal_add", {"text": m.group(1).strip()})
    if re.match(r"^(?:show|read|open|see)\s+(?:me\s+)?my\s+journal(?:\s+entries)?$|^my journal$|^journal entries$", c):
        return _run(tools, "journal_read", {"limit": 5})

    m = _m(r"^(?:start|begin)(?:\s+a)?\s+focus(?:\s+session|\s+timer)?(?:\s+for)?\s+(\d+)\s*(?:minutes?|mins?|m)\b(?:\s+(?:on|for)\s+(.+))?$", cmd)
    if m:
        args = {"minutes": int(m.group(1))}
        if m.group(2):
            args["label"] = m.group(2).strip(" .")
        return _run(tools, "focus_start", args)
    m = _m(r"^(?:start|begin)(?:\s+a)?\s+focus(?:\s+session|\s+timer)?(?:\s+(?:on|for)\s+(.+))?$", cmd)
    if m:
        label = (m.group(1) or "").strip(" .")
        minutes = 25
        lm = re.search(r"\s+(?:for\s+)?(\d+)\s*(?:minutes?|mins?|m)$", label, flags=re.I)
        if lm:
            minutes = int(lm.group(1))
            label = label[:lm.start()].strip(" .")
        args = {"minutes": minutes}
        if label:
            args["label"] = label
        return _run(tools, "focus_start", args)
    if re.match(r"^(?:stop|end|finish|cancel)(?:\s+my)?\s+focus(?:ing|(?:\s+session|\s+timer))?$", c):
        return _run(tools, "focus_stop", {})

    if re.match(r"^(?:check|read|show|see|open|any|what's in|what is in)\s+(?:my\s+)?(?:gmail|email|e-?mail|inbox|unread(?:\s+(?:emails?|messages?))?)(?:\s+(?:please|now))?$|^(?:any\s+)?unread\s+(?:emails?|messages?|gmail)$|^new emails\??$", c):
        return _run(tools, "gmail_unread", {"limit": 5})

    m = _m(r"^(?:open|go to|visit|launch)\s+((?:https?://|www\.)\S+|\S+\.(?:com|org|net|io|dev|ai|co|app|gov|edu)(?:/\S*)?)$", cmd)
    if m:
        return _run(tools, "open_url", {"url": m.group(1)})
    m = _m(r"^(?:open|launch)\s+(?:the\s+)?(.+?)(?:\s+app)?$", cmd)
    if m:
        target = m.group(1).strip()
        key = target.lower().replace(".app", "")
        known = key in bridge.APP_ALIASES or target.endswith(".app") or (Path("/Applications") / (target + ".app")).exists()
        if key in ("google", "google.com"):
            return _run(tools, "open_url", {"url": "https://google.com"})
        if known:
            return _run(tools, "open_app", {"app": target})
    m = _m(r"^(?:close|quit|exit|kill)\s+(?:the\s+)?(.+?)(?:\s+app)?$", cmd)
    if m:
        target = m.group(1).strip()
        key = target.lower().replace(".app", "")
        if key in bridge.APP_ALIASES and not key.startswith(("finder", "explorer", "file explorer")):
            return _ask(tools, "close_app", {"app": target})

    if re.match(r"^(?:system info|system status|check my (?:system|computer|pc|mac)|how's my (?:computer|pc|mac)(?: doing)?|how is my (?:computer|pc|mac)(?: doing)?|battery(?: status)?|how's the battery|how is the battery|device info)$", c):
        return _run(tools, "system_info", {})
    if re.match(r"^(?:disk space|storage|check (?:my )?(?:disk|storage)|how much (?:disk|storage) space(?: do i have| is left)?)$", c):
        return _run(tools, "disk_space", {})
    if re.match(r"^(?:take\s+)?(?:a\s+)?screenshot(?:\s+of\s+(?:my|the)\s+screen)?$", c):
        return _run(tools, "screenshot", {})
    if re.match(r"^(?:what's|what is)\s+(?:in|on)\s+my\s+clipboard$|^read (?:my )?clipboard$", c):
        return _run(tools, "clipboard_read", {})
    m = _m(r"^copy\s+(.+?)\s+to\s+(?:my\s+|the\s+)?clipboard$", cmd)
    if m:
        return _run(tools, "clipboard_write", {"text": m.group(1).strip()})
    m = _m(r"^(?:find|locate)\s+(?:the\s+|a\s+)?file(?:s)?\s+(?:called|named|with name|matching)?\s*(.+)$", cmd)
    if m:
        return _run(tools, "find_files", {"query": m.group(1).strip(" .")})

    m = (re.match(r"^(?:turn\s+)?(?:the\s+)?(?:volume|sound)\s+(up|down)$", c)
         or re.match(r"^(increase|raise|turn up)\s+(?:the\s+)?(?:volume|sound)$", c)
         or re.match(r"^(decrease|lower|turn down)\s+(?:the\s+)?(?:volume|sound)$", c))
    if m:
        direction = "up" if m.group(1).lower() in ("up", "increase", "raise", "turn up") else "down"
        ok, msg = bridge.set_volume(direction)
        return _result(msg, [{"tool": "volume", "args": {"action": direction}, "result": msg[:400], "ok": ok}])
    m = re.match(r"^(?:set\s+)?(?:the\s+)?volume\s+(?:to\s+)?(\d{1,3})\s*%?$|^volume\s+(\d{1,3})\s*%?$", c)
    if m:
        level = int(m.group(1) or m.group(2))
        ok, msg = bridge.set_volume("set", level)
        return _result(msg, [{"tool": "volume", "args": {"action": "set", "value": level}, "result": msg[:400], "ok": ok}])
    m = re.match(r"^(mute|unmute)(?:\s+(?:the\s+)?(?:volume|sound))?$|^toggle\s+(?:the\s+)?(?:volume|sound|mute)$", c)
    if m:
        action = m.group(1) or "toggle"
        ok, msg = bridge.set_volume(action)
        return _result(msg, [{"tool": "volume", "args": {"action": action}, "result": msg[:400], "ok": ok}])
    m = re.match(r"^(pause|resume|play)(?:\s+(?:the\s+)?(?:music|song|track|playback))?$", c)
    if m:
        ok, msg = bridge.media("playpause")
        return _result(msg, [{"tool": "media", "args": {"action": "playpause"}, "result": msg[:400], "ok": ok}])
    m = re.match(r"^(?:next|skip)(?:\s+(?:this\s+)?(?:song|track))?$|^previous(?:\s+(?:song|track))?$|^go back a (?:song|track)$", c)
    if m:
        action = "previous" if ("previous" in c or "go back" in c) else "next"
        ok, msg = bridge.media(action)
        return _result(msg, [{"tool": "media", "args": {"action": action}, "result": msg[:400], "ok": ok}])

    if re.match(r"^(?:shut ?down|power off)(?:\s+(?:my|the|this))?\s*(?:computer|pc|mac|laptop|system)?$|^(?:restart|reboot)(?:\s+(?:my|the|this))?\s*(?:computer|pc|mac|laptop|system)?$", c):
        action = "restart" if re.match(r"^(?:restart|reboot)", c) else "shutdown"
        return _ask(tools, "power", {"action": action})
    if re.match(r"^(?:lock|sleep)(?:\s+(?:my|the|this))?\s*(?:screen|computer|pc|mac|laptop|system)$|^lock screen$|^put (?:the|my) computer to sleep$", c):
        action = "sleep" if "sleep" in c else "lock"
        return _ask(tools, "power", {"action": action})
    if re.match(r"^(?:quit|exit|close|shut ?down)\s+raphael$|^shut (?:yourself|down yourself) down$", c):
        return _ask(tools, "quit_self", {})
    return None
