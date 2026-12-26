"""Defaults and validation for Raphael 2.1."""

import os
import re

DEFAULT_HOSTED_URL = os.environ.get("RAPHAEL_HOSTED_URL", "https://raphael-host.onrender.com").rstrip("/")
DEFAULT_HOSTED_MODEL = "raphllm:2.0"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_LOCAL_MODEL = "raphllm:2.0"
DEFAULT_PERSONALITY = "You are raphLLM 2.0, the cold, terse, efficient mind inside Raphael."
LEGACY_PERSONALITY = "You are raphLLM 2.0, the warm, sharp, humanlike mind inside Raphael."

THEMES = ["arc", "midnight", "sakura", "ember", "amethyst", "ocean", "matcha", "graphite", "daylight"]
VIEWS = ["chat", "today", "focus", "habits", "journal", "schedule", "notes", "memory"]
SPEAK_MODES = ["voiceOnly", "always", "never"]
UNITS = ["imperial", "metric"]
BRAIN_MODES = ["online", "local"]

DEFAULT_SETTINGS = {
    "userName": "",
    "theme": "arc",
    "animated": True,
    "chimes": True,
    "speakMode": "voiceOnly",
    "voiceName": "",
    "voiceRate": 1.0,
    "voicePitch": 1.0,
    "handsFree": False,
    "wakeWord": "raphael",
    "instantCommands": True,
    "homeCity": "",
    "units": "imperial",
    "brainMode": "online",
    "hostedUrl": DEFAULT_HOSTED_URL,
    "hostedModel": DEFAULT_HOSTED_MODEL,
    "ollamaUrl": DEFAULT_OLLAMA_URL,
    "localModel": DEFAULT_LOCAL_MODEL,
    "temperature": 0.35,
    "personality": DEFAULT_PERSONALITY,
    "startView": "chat",
    "gmailEmail": "",
    "gmailAppPassword": "",
}

BOOL_KEYS = {"animated", "chimes", "handsFree", "instantCommands"}
FLOAT_KEYS = {"voiceRate": (0.5, 2.0), "voicePitch": (0.0, 2.0), "temperature": (0.0, 1.0)}
TEXT_KEYS = {
    "userName": 80, "voiceName": 120, "wakeWord": 24, "homeCity": 80,
    "hostedUrl": 300, "hostedModel": 120, "ollamaUrl": 300, "localModel": 120,
    "personality": 2000, "gmailEmail": 200,
}
ENUM_KEYS = {
    "theme": THEMES, "speakMode": SPEAK_MODES, "units": UNITS,
    "brainMode": BRAIN_MODES, "startView": VIEWS,
}


def default_state():
    return {
        "version": 2,
        "settings": dict(DEFAULT_SETTINGS),
        "notes": [],
        "memory": [],
        "schedule": [],
        "habits": [],
        "journal": [],
        "focus": {"active": None, "sessions": []},
        "timers": [],
        "chats": [],
    }


def _clamp(value, lo, hi, fallback):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return fallback
    if number != number:
        return fallback
    return max(lo, min(hi, number))


def clean_settings(partial, base=None):
    out = dict(DEFAULT_SETTINGS if base is None else base)
    if not isinstance(partial, dict):
        return out
    for key, value in partial.items():
        if key not in DEFAULT_SETTINGS:
            continue
        if key in BOOL_KEYS:
            out[key] = bool(value)
        elif key in FLOAT_KEYS:
            lo, hi = FLOAT_KEYS[key]
            out[key] = _clamp(value, lo, hi, DEFAULT_SETTINGS[key])
        elif key in ENUM_KEYS:
            out[key] = value if value in ENUM_KEYS[key] else DEFAULT_SETTINGS[key]
        elif key in TEXT_KEYS:
            if value is None:
                value = ""
            text = str(value).strip()
            if key == "wakeWord" and not text:
                text = "raphael"
            out[key] = text[:TEXT_KEYS[key]]
        elif key == "gmailAppPassword":
            out[key] = str(value or "")
    if out.get("wakeWord"):
        out["wakeWord"] = out["wakeWord"][:24]
    if out.get("personality") == LEGACY_PERSONALITY:
        out["personality"] = DEFAULT_PERSONALITY
    return out


def valid_http_url(url):
    return isinstance(url, str) and bool(re.match(r"^https?://[^\s/]+", url.strip(), re.I))
