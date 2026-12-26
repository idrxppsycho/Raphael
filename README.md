# Raphael 2.0

Raphael is a warm, fast personal assistant that lives in the corner of your computer. It chats, remembers what matters, and gets things done: notes, schedule, habits, journal, focus timer, weather, search, mail, files, apps and desktop actions.

Raphael 2.0 is free and local-first. It runs on macOS and Windows, uses only the Python standard library for the app and gateway, and needs no account.

## What raphLLM 2.0 is

raphLLM 2.0 is the mind inside Raphael. **It is not trained weights yet.** Raphael 2.0 ships it in two honest forms:

### Online mode: hosted upstream (2 fallbacks by default)

The app talks to the hosted raphLLM gateway. By default the gateway sends each request to a primary upstream model and automatically falls back to two more upstream models when the primary is busy, rate-limited, unavailable, unreachable, or sends an empty or invalid answer. All three answer under the same `raphllm:2.0` identity.

| Role | Upstream model | Provider |
| --- | --- | --- |
| Primary | `z-ai/glm-5.3:free` | Decart (via OpenRouter) |
| Fallback 1 | `google/gemma-4-31b-it:free` | Google AI Studio |
| Fallback 2 | `prime-intellect/intellect-4:free` | PrimeIntellect |

Auth and billing errors (HTTP 401, 402, 403) do not fall back, so a bad key is reported clearly instead of being hidden. The chain is configured in `host/app.py` and can be changed with `UPSTREAM_MODEL` and `UPSTREAM_FALLBACKS`.

### Local mode: Ollama Modelfile on qwen3.5:4b

Local mode uses `models/raphllm/Modelfile`. It starts with `FROM qwen3.5:4b` and adds Raphael's system prompt and sampling settings. **It is an Ollama Modelfile built on Qwen 3.5 4B, not trained weights.**

```bash
ollama pull qwen3.5:4b
ollama create raphllm:2.0 -f models/raphllm/Modelfile
```

Then open **Settings → Advanced**, set **raphLLM brain** to **raphLLM local (Ollama)**, and keep the local model as `raphllm:2.0`.

### The promise

A weight-trained raphLLM is the goal one day. Until then, the HUD, the Modelfile, the system prompt, the hosted status page and these docs say what actually runs underneath.

## Privacy

- **Your data stays on your computer.** Notes, memory, schedule, habits, journal, timers, focus sessions, chats and settings are saved in a local JSON data file. No account, no analytics and no telemetry. The file is created with private permissions (0600) on macOS and Linux. A Gmail app password, if you add one, is stored only in that local file and is never included in backups.
- **Online mode sends chat text to the hosted engine.** When Raphael needs the model, the app sends your chat text and relevant context to the hosted raphLLM gateway: the system prompt (including your name, home city, personality, remembered facts, upcoming schedule, today's habits, any active focus session and the tool list), recent chat messages, and any tool results needed for that turn. The gateway forwards that request to the hosted upstream model listed above. The gateway itself is stateless and does not store chats. The upstream provider's privacy terms apply.
- **Local mode keeps model calls on your computer.** With Ollama, chat text and context go only to `http://127.0.0.1:11434`. Nothing leaves your computer for the model call.
- **Instant commands skip the model.** Time, notes, timers, habit check-offs, volume, media keys and other simple actions are handled locally.
- **Some features use their own services.** Weather and city lookup use Open-Meteo, news uses Google News RSS, web search uses DuckDuckGo and Wikipedia, the update check reads GitHub, and Gmail uses Google's mail servers only if you configure it. These requests do not go through the raphLLM gateway.

## Features

- **Chat** with raphLLM 2.0, streaming-style status, action chips, chat history and confirmations before sensitive actions.
- **Today**: weather, upcoming schedule, habits and a quick ask box.
- **Focus**: 25/5/15-minute timer with a calm ring and session count.
- **Habits**, **Journal**, **Schedule**, **Notes** (with Markdown export) and **Memory**.
- **HUD extras**: nine themes, command palette, speech replies and hands-free wake word (in a browser that supports microphone speech recognition; Raphael's own window has no speech input, so type or use your computer's dictation), gentle chimes, full screen, and a core panel with live system stats.
- **Classic Raphael look**: ink-and-gold palette, serif display headings, a golden orb wrapped in rotating ring text, the full-screen aura with light rays, bokeh, drifting feathers and HUD digit strips down the edges.
- **Raphael's own window**: the desktop app opens in a Raphael window (WKWebView on macOS, WebView2 on Windows). It does not bounce open a browser tab or a separate Chrome or Edge window.
- **Tools with guardrails**: opening apps and sites, creating documents, finding files, clipboard, screenshot, disk and system info, web search, news and mail. Sensitive actions — sending email, power actions, closing apps and quitting Raphael — need explicit confirmation before they run.
- **Single instance**: a second launch reuses the local Raphael server already running on port 8765. Its window shares the same data, and the server stays up until every Raphael window is closed.

## Quick start

Run from source with Python 3 (the app and gateway use only the standard library; `pywebview` is optional for the app window):

```bash
python3 -m pip install pywebview   # optional: opens Raphael in its own window
python3 -m raphael
```

Or use the launchers in the repo root:

- macOS: double-click `Raphael.command`, or run `./Raphael.command`
- Windows: double-click `Raphael.cmd`

Raphael starts its local server at `http://127.0.0.1:8765` and opens its own app window. If `pywebview` is not installed, it falls back to your default web browser; pass `--browser` to choose the browser on purpose, or `--no-browser` to run only the local server. The built desktop apps bundle `pywebview`, so they always open the Raphael window. The defaults point online mode at `https://raphael-host.onrender.com`, with local mode available at `http://127.0.0.1:11434`. Change either in **Settings → Advanced**.

The hosted status page at `https://raphael-host.onrender.com` is the only public website: it shows which raphLLM engines are live, confirms the gateway is awake, and links the downloads. The app itself is a local program, not a website.

### Build the desktop apps

```bash
# macOS: builds Raphael.app and Raphael.dmg (unsigned)
bash packaging/build-macos.sh --version 2.0.0 --out dist

# Windows (PowerShell): builds Raphael.exe and RaphaelSetup.exe (unsigned)
powershell -ExecutionPolicy Bypass -File packaging\build-windows.ps1 -Version 2.0.0
```

The builders install and bundle `pywebview` so each app opens in its own window: WebKit (WKWebView) on macOS and Microsoft Edge WebView2 on Windows. macOS builds add `NSAllowsLocalNetworking` so the window can load the local HUD, and downloads (backups and Markdown exports) use the native save dialog. Windows needs the Microsoft Edge WebView2 Runtime, which ships with Windows 11 and current Windows 10. The GitHub workflow `.github/workflows/build-apps.yml` builds both apps on a `v*` tag and attaches them to the release. Local builds are unsigned, so macOS Gatekeeper and Windows SmartScreen will warn until the apps are signed.

## Host the raphLLM gateway

The gateway lives in `host/app.py` and is plain Python with no install step:

```bash
UPSTREAM_KEY=your-openrouter-key python3 host/app.py
```

It listens on `0.0.0.0:$PORT` (default `8080`). The repo includes `render.yaml` for Render and `fly.toml` for Fly.io. On Render, set `UPSTREAM_KEY` as a secret; the blueprint already sets the primary and the two fallbacks. A free Render web service sleeps after 15 minutes without traffic, so the first message may wait for a wake-up. `.github/workflows/keepalive.yml` can ping it every 10 minutes when the repository variable `RAPHAEL_URL` is set.

| Variable | Default | Purpose |
| --- | --- | --- |
| `UPSTREAM_KEY` | none (required) | OpenRouter API key. `OPENROUTER_API_KEY` is also accepted. |
| `UPSTREAM_URL` | `https://openrouter.ai/api/v1` | OpenAI-compatible base URL. |
| `UPSTREAM_MODEL` | `z-ai/glm-5.3:free` | Primary upstream model. |
| `UPSTREAM_FALLBACKS` | `google/gemma-4-31b-it:free,prime-intellect/intellect-4:free` | Comma-separated fallback chain in order. Set it to an empty string to disable fallbacks. |
| `ADVERTISE_MODEL` | `raphllm:2.0` | Identity returned to the app. |
| `PORT` | `8080` | Listen port. |
| `MAX_TOKENS` | `0` | Token cap; `0` sends no cap. |
| `UPSTREAM_TIMEOUT` | `15` | Seconds to wait for one upstream call. Three engines at 15 seconds fit inside the app's 60-second chat timeout. |
| `JSON_MODE` | `1` | Ask upstream for JSON mode. If an upstream rejects `response_format` with an HTTP 400 whose error mentions `response_format`, the gateway retries once without it. |
| `ALLOWED_ORIGINS` | `*` | Comma-separated CORS origins, or `*` for any. |

Gateway routes:

- `POST /api/chat` — Ollama-style chat endpoint used by Raphael; maps the raphLLM identity to the upstream chain.
- `GET /healthz` — reports `ok`, `key`, `model`, `engine`, `fallbacks`, `version`.
- `GET /api/version` — returns `{"version": "raphael-host 2.0"}`.
- `GET /api/tags` — lists the `raphllm:2.0` identity and aliases.
- `POST /api/pull` — streams a small manifest so the app's pull flow works.
- `GET /` — public status page with the primary, both fallbacks and the honest raphLLM explanation.
- `GET /update.json` — latest app release metadata from `host/latest.json`.

The gateway has no database and keeps no chat history. It relays each request and keeps only in-memory uptime for the status page.

## Tests

```bash
python3 tools/check-all.py
```

This compiles every Python file, checks shell syntax (and PowerShell syntax when `pwsh` is available), runs the repo checks, the gateway smoke tests (`tests/smoke.py`), the offline engine and API tests (`tests/core.py`), and the browser HUD test (`tests/app.py`, which uses headless Chrome plus `bun`; it skips when either is missing).

Individual checks:

```bash
python3 tools/check-repo.py
python3 tests/smoke.py     # gateway fallback chain, health, status page and API
python3 tests/core.py      # store, brain prompt, tools, instant commands and local API
python3 tests/app.py       # headless browser HUD checks
```

The gateway smoke tests include the primary success path, fallback to fallback 1, fallback through to fallback 2, a stalled primary timing out into fallback 1, the all-engines-fail message, no fallback on 401/402/403, JSON-mode retry, empty/invalid JSON fallback, and disabling fallbacks with `UPSTREAM_FALLBACKS=""`.

## Project layout

```
raphael/            local app: server, desktop window, brain, tools, instant commands, store, UI
raphael/ui/         vanilla HUD (HTML, CSS, JS, classic aura, golden orb, ring text)
models/raphllm/     Ollama Modelfile built on qwen3.5:4b
host/               hosted raphLLM gateway and public status page
packaging/          macOS and Windows app builders
tests/              gateway, core and browser checks
tools/              repo and full check runners
render.yaml         Render blueprint for the gateway
fly.toml            Fly.io config for the gateway
Raphael.command     macOS launcher
Raphael.cmd         Windows launcher
```

## Honest limits

- raphLLM is not trained weights yet. Online quality and availability depend on the free upstream models; local quality depends on `qwen3.5:4b` running in Ollama.
- Fallbacks share the same OpenRouter key and free-tier limits. OpenRouter's `:free` models allow 20 requests per minute and 50 requests per day (1,000 per day once the account has bought at least $10 of credits in total). Failed attempts count, and the daily cap resets at 00:00 UTC. Two fallbacks help when one upstream is busy or broken; they do not add separate quota. If all three engines are busy, rate-limited, or out of quota, Raphael says so plainly and suggests Local mode instead of pretending to answer. Adding $10 of OpenRouter credits once raises the free daily cap to 1,000 requests; separate provider keys would be needed for truly independent quota.
- Desktop builds produced from source are unsigned. Sign and notarize them before sharing widely.
- The desktop apps open in Raphael's own window through `pywebview` (WKWebView on macOS, WebView2 on Windows). Running from source without `pywebview` falls back to your default browser. Speech input (microphone recognition and hands-free wake word) is not available inside Raphael's WebKit window; it works in Chrome or Edge. Speech output works where the web view offers system voices.
- Windows builds are produced by PowerShell or GitHub Actions and must be tested on Windows; the Windows app needs the Microsoft Edge WebView2 Runtime.
