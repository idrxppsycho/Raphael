# Raphael: online AI, one download

Raphael now runs its AI on a server, not on the user's computer. Nobody has to
install Ollama or download a 1.6 GB model. The app becomes a small download that
opens like a normal program.

## Quick start

You need two things first: this folder on your computer, and your server
address. If you do not have an address, do Step 2.

Python 3 must be on the computer that prepares the app. Windows: get it from
python.org. macOS: run `python3 --version`; if it is missing, run
`xcode-select --install`.

1. Put your app file in this folder.
2. Prepare the app. This writes a `-ready` copy and leaves the original alone:

   ```bash
   python3 tools/prepare-app.py canonraph-macOS.py --url https://your-server
   ```

3. Run the copy:

   ```bash
   python3 canonraph-macOS-ready.py
   ```

   On Windows:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\canonraph-Windows-ready.ps1
   ```

The app opens in the chat. Type a message. If it answers, your server works.

To make a file you can send to other people, go to Step 5. It builds
`Raphael.exe` and `Raphael.dmg`.

## What I added

| Part | What it does |
| --- | --- |
| `host/app.py` | The online model server. It answers the app in place of Ollama. |
| `requirements.txt` | Says the server needs no packages. Render does not read it now. |
| `tools/prepare-app.py` | Points your existing file at that server and makes the app-side changes. One command. |
| `tools/check-server.py` | Asks your live server every question the app asks. |
| `tools/check-repo.py` | Finds a missing file in your GitHub repo before Render builds. |
| `packaging/` | Turns your existing files into `Raphael.exe` and `Raphael.dmg`. |
| `.github/workflows/build-apps.yml` | Builds both apps in the cloud. No Mac or Windows PC needed. |
| `tests/smoke.py` | Checks the server against the exact requests the app sends. |

Your app files stay as they are. I did not rewrite them. They are the app: the
window, the voice, the timers, the notes, and every tool that acts on the user's
computer. The tool makes an edited copy; the original is never touched.

## How it fits together

The app already talks to a "model server" over HTTP. By default that address is
`http://localhost:11434`, which is Ollama. I wrote a server that uses the same
address format and the same replies, so the app cannot tell the difference. The
tool also fixes the screens that still talk about a local model.

```
Raphael app  --->  your server (host/app.py)  --->  hosted model
 (on the PC)        (online, holds the key)        (OpenRouter, etc.)
```

The tools still run on the user's computer. That is correct. Opening apps and
setting the volume must happen on the device, so the app keeps those.

The app already opens in its own window, not a tab, when Chrome, Edge, Brave or
Chromium is installed. On Windows it uses Edge, which is always there.

## No limits

The server code has no message limit, no rate limit and no user limit. Every
request goes straight to the model.

| The limit people ask about | Status |
| --- | --- |
| Number of messages | None. Send as many as you like. |
| Messages per minute | None in this server. |
| Answer length | None. `MAX_TOKENS` is `0`, which means no cap. |
| A free server that sleeps | Solved. The keep-alive workflow pings it every 10 minutes. |
| Number of people | None. There are no accounts that can run out. |

One real limit is left: the AI provider charges for each token, and a busy key
can hit the provider's rate limit. That belongs to the provider's account, not
to this code. Pay as you go for no cap, or pick a plan with a fixed cap if you
want a fixed bill.

**Keep it awake, free**

A free Render server sleeps after 15 minutes with no traffic. The workflow in
`.github/workflows/keepalive.yml` pings `/healthz` every 10 minutes, so it stays
up. It reads the same `RAPHAEL_URL` variable as the app build. If you use Fly.io
with the config here, the machine never stops by itself.

- The repository must be **public**. Scheduled runs are free there. On a private
  repository GitHub bills one minute per run: about 4,300 minutes a month,
  against 2,000 free minutes.
- If the repository must stay private, delete the workflow and point a free
  outside pinger (cron-job.org or UptimeRobot) at `https://your-server/healthz`
  every 10 minutes.
- One always-on free service uses about 730 of Render's 750 free instance hours
  a month. Do not run a second free service in the same workspace.
- GitHub pauses a scheduled workflow after 60 days with no activity in the
  repository. Push any change, or press Run workflow, to start it again.

## Step 1: get a model key

1. Make an account with OpenRouter. One key works with many models, and you pay
   as you go. Other choices: Baseten, Together, Groq.
2. Copy the API key.
3. Copy the model name exactly, for example `deepseek/deepseek-chat`.

Any provider that speaks the OpenAI chat format works. Change `UPSTREAM_URL` and
`UPSTREAM_MODEL` to match.

## Step 2: put the server online

Render's free plan is the free host for this. No card is needed. It gives 750
instance hours a month, which covers one service that stays awake all month.

**The easy way, with Render**

1. Put this folder in a GitHub repository. Everything is already inside it:
   your two app files, the server and the build scripts.
   Finder hides the `.github` folder. Press Cmd + Shift + . to see it. It holds
   the two workflows, so upload it too. GitHub Desktop always includes it.
2. In Render: New -> Blueprint -> pick the repository. It reads `render.yaml`
   and runs the server with Python. There is no install step, so a missing
   package file cannot stop it.
3. Paste `UPSTREAM_KEY` when Render asks. The other values are already set.
4. Wait for the green "Live". Your address looks like
   `https://raphael-host.onrender.com`.

Render runs `python host/app.py`. The `Dockerfile` in this folder is only for
Fly.io or another Docker host.

**If the build stops with "no such file or directory"**

Render builds from your GitHub repo, not from this folder. Your repo is
private, so I cannot look inside it. Look at the repo page first.

1. Open `https://github.com/your-name/Raphael`. The top of that page must show
   `render.yaml` and the `host` folder. The build log also lists them: it
   prints the top of the repo, then installs nothing.
2. If it shows one folder instead, such as `Raphael/`, the files are one level
   too deep. Set Root Directory to `Raphael` in Render (Settings -> Build &
   Deploy), or move the files up in the repo.
3. If the files are already there, push this folder and press "Manual sync" in
   Render. This `render.yaml` starts the server with Python, so no Dockerfile
   is read.

| What the build said | Why |
| --- | --- |
| `open Dockerfile: no such file or directory` | The old `render.yaml` built with Docker, and the repo has no `Dockerfile`. |
| `Could not open requirements file: … 'requirements.txt'` | The old `render.yaml` ran `pip install`, and the repo has no `requirements.txt`. |
| `can't open file 'host/app.py'` | `host/app.py` is missing, or the files sit one folder too deep. |
| `render.yaml` not found | The repo has no `render.yaml` at the top. In a browser upload, press Cmd + Shift + . so `.github` goes too. |

A service that started as Docker may refuse to become Python. If the sync
fails, delete the service (Settings -> Delete Web Service), then New ->
Blueprint -> pick the repo. A new service can get a new address. If it does,
put the new one in `RAPHAEL_URL` and build the app again.

If you made the service by hand (New -> Web Service), it does not read
`render.yaml` at all. Make a new one with New -> Blueprint.

On a clone, this prints the same list that Render sees:

```bash
git clone https://github.com/your-name/Raphael
python3 tools/check-repo.py Raphael
```

**Always-on way, with Fly.io**

```bash
fly launch --no-deploy --copy-config --name raphael-host
fly secrets set UPSTREAM_KEY=your-key
fly deploy
```

Fly costs about $2 a month for one small machine. Use it if you do not want the
first message of the day to wait for a wake-up.

**All the server settings**

Set these where you host the server. `host/app.py` holds the same defaults.

| Setting | Default | What it does |
| --- | --- | --- |
| `UPSTREAM_KEY` | none | Your model provider key. It stays on the server. |
| `UPSTREAM_URL` | `https://openrouter.ai/api/v1` | Where the model really runs. |
| `UPSTREAM_MODEL` | `deepseek/deepseek-chat` | The model name at the provider. |
| `ADVERTISE_MODEL` | `gemma2:2b` | The name the app asks for. |
| `MAX_TOKENS` | `0` | The longest answer. `0` means no cap. |
| `JSON_MODE` | `1` | Ask for strict JSON. Leave it on. |
| `ALLOWED_ORIGINS` | `*` | Which pages may call the server. |
| `PORT` | `8080` | The port the server listens on. `render.yaml` pins `10000`. |

**Test it** at any time: open the address in a browser. You must see this page,
with your own model name. If the key is missing, the page still opens; only chat
fails, with a clear message.

## Step 3: check the server

Before you build anything, run this against your address:

```bash
python3 tools/check-server.py https://raphael-host.onrender.com
```

It sends the same requests the app sends, in the same order, and prints what
works:

```
  PASS server awake         2.1 s
  PASS version              raphael-host 1.0
  PASS model listed         gemma2:2b
  SKIP model download       not needed: gemma2:2b is there
  PASS browser may call it  *
  PASS chat                 2.4 s  say: "Hello!"
  PASS browser may read it  *
  PASS chat, warm           1.3 s  say: "Hello again."
```

- `--model <name>` checks a different model name.
- `--wait 120` waits longer for a sleeping free server.
- It exits with code 1 when a check fails, so a script can stop there.

The chat check is the real test. It asks for an answer in the exact JSON shape
the app expects. If that passes, the app will talk to the server. If it fails,
the script prints the server's own words and what to do.

## Step 4: point the app at the server

Skip this if you only want the download. Step 5 does it for you.

One command. It writes a new file and keeps the old one:

```bash
python3 tools/prepare-app.py canonraph-macOS.py --url https://raphael-host.onrender.com
python3 tools/prepare-app.py canonraph-Windows.ps1 --url https://raphael-host.onrender.com
```

Use your own file names; `Raphael-*` works too. Then run the new `-ready` file
as before. That is all.

It makes these changes:

| Change | Why |
| --- | --- |
| Adds "Raphael server (online)" as the first Brain choice | That is the normal way to run now. |
| Makes it the default | The first run opens in the chat, with no setup screen. |
| Renames Ollama to "Ollama (this computer)" | It is still there, as a fallback you pick yourself. |
| Renames "Ollama address" to "Server address" | The field now holds your server. |
| Replaces the privacy line | "Nothing leaves your PC" is no longer true. |
| Shows the address panel for both brains | One panel, two uses. |
| Hides the local re-check button for the online brain | It only checks Ollama, so it would do nothing. |
| Puts the cursor in the chat box on first run | You can type at once. |
| Drops creativity from 0.7 to 0.3 | Steadier JSON, so commands fire more often. |
| Says "AI server" instead of "Ollama" in one error | Accuracy. |
| Puts your address in the app settings | No typing on first run. |
| Adds a byte-order mark to the Windows file | Without it, Windows PowerShell reads ” and — as rubbish. |
| Fixes the file's own header text | It still said the app installs Ollama on first run. |

It stops and writes nothing if a line it needs is missing. That means your file
is a different version, and I need to see it.

The local Ollama helper keeps its own address, so the fallback still works.

Notes:

- The app asks for `gemma2:2b`. Your server maps that name to the real model, so
  the model list in Settings keeps working.
- Do not put the model key in the app. It stays on the server.
- **If you used Raphael before on that computer**, the app remembers the old
  brain and address and ignores the new defaults. Open Settings once, pick
  "Raphael server (online)", and put your address in Server address. After that
  it stays.
- Your server address is the password. Keep it to yourself, or use a long,
  hard-to-guess one. Set `ALLOWED_ORIGINS` if you want to be stricter.

## Step 5: build the download

The build prepares the app first, then packs it. Give it your server address so
the app starts with it. There is no manual edit.

**Windows, on any Windows PC**

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1 -ModelUrl https://raphael-host.onrender.com
```

That makes `dist\Raphael.exe`. It uses ps2exe, which packs the script and
PowerShell into one program. Python 3 is needed for the preparing step.

**macOS, on any Mac**

```bash
bash packaging/build-macos.sh --model-url https://raphael-host.onrender.com
```

That makes `dist/Raphael.app` and `dist/Raphael.dmg`. It uses PyInstaller inside
a private `.build-venv` folder, so your system Python stays clean.

**Both, without owning both computers**

1. Put this folder in a GitHub repository. Your two app files are already in
   it.
2. Repository Settings -> Secrets and variables -> Actions -> Variables -> New
   variable. Name it `RAPHAEL_URL`, and paste your server address.
3. Actions tab -> "Build Raphael apps" -> Run workflow.
4. To get a public download page, push a tag:
   `git tag v1.0.0 && git push --tags`. The release page then holds
   `Raphael.exe` and `Raphael.dmg`.

The build scripts find `Raphael-*.py`, `canonraph-*.py`, `Raphael-*.ps1` and
`canonraph-*.ps1` by themselves. You can also pass `--source` / `-Source`.

Both builds refuse to hide a problem: if the app still points at
`localhost:11434`, they print a warning that users get no answer until they type
an address in Settings.

**About the warning on first open**

Both builds are unsigned, so the systems warn about an unknown developer.

- Windows: "More info" -> "Run anyway". To remove it, buy a code-signing
  certificate.
- macOS: right-click the app -> Open. Or run
  `xattr -dr com.apple.quarantine /Applications/Raphael.app`. To remove it, join
  the Apple Developer Program ($99 a year) and notarize the app.

## Good to know

- **Cost:** you pay for tokens, not for a GPU. A short command costs a fraction
  of a cent at today's prices. Check the price page, and set a spend limit on
  the provider's dashboard.
- **Privacy:** the app sends the text of each request to your server, and your
  server sends it to the provider. Timers, notes, schedule and memory stay on
  the user's computer.
- **Quality:** a large hosted model follows the app's JSON format better than a
  2B model that runs on a laptop. Answers get better, not just faster.

## What I checked

- `python3 tests/smoke.py` passes. It sends the same requests the app sends:
  the setup check, the model list, the browser permission check, a normal chat,
  a wrong key, a model pull, and a missing key.
- `python3 -m py_compile` passes for every Python file.
- `bash -n packaging/build-macos.sh` passes.
- `tools/prepare-app.py` changed every line in both of your app files, the
  older one and the newer one. A second run changed nothing. A new `--url`
  replaced the old address. It refused a file that was missing one line, and it
  left the local Ollama helper's address alone. The Windows copy keeps its line
  endings and gets a byte-order mark.
- The status page opens and looks right. It shows the model
  name, the provider, the round trip and whether the key is set. It never shows
  the key. It fits a laptop window (1366 x 768 and up) and phones from 360 px
  wide, with no scrolling. The oldest, smallest phones scroll a little.
- `tools/check-repo.py` passed on this folder. It named a copy with the files
  one folder too deep, a copy with no `host/app.py`, a copy whose start command
  named a file that was not there, and a copy with a fake key in `README.md`.
  A missing test file or app file is a note, not a stop.
- The server runs without `host/page.py`, or with half of it: I hid that file,
  then cut it short, and both times the chat address answered, on a plain page
  that says why.
- `render.yaml` parses, and its start command works. Run from the folder root,
  `python host/app.py` answered `/healthz`, `/api/version` and `/` with 200.
- `tools/check-server.py` passed against a local server with a fake provider.
  It also gave the right advice for an address with nothing on it, and for a
  server with a bad key.

## What I could not check

- I could not look inside your GitHub repo. It is private, so the Render build
  log is my only view of it. Run `python3 tools/check-repo.py <clone>` on a
  clone to see the same list that Render sees.
- I did not open the app. It puts a window on your screen, so that check is
  yours. I did run `tools/prepare-app.py` on both of your files: every change
  lands once, and the result compiles. The new Settings panel and the first-run
  screen still need your eyes. Run one ready file and look.
- I did not build the `.exe` or the `.dmg`. Those builds need Windows and macOS.
  The GitHub Action is written for them, but I could not run it here. Before you
  publish, build once on each system and open the result.
- I did not call a real model provider, because there is no key here. The smoke
  test uses a fake provider that speaks the same protocol.

## Next, if you want it

1. Add accounts, so the server can keep each user's notes and memory online.
   This needs a database and a change to where the app stores notes and memory.
   Do it with a backup of your notes, and test it on your computer first.

