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
If Ollama is installed on that computer, the app looks for it first. Add
`--no-ollama` to skip that check: `python3 canonraph-macOS-ready.py --no-ollama`.

**If the old Raphael opens**

The old window is a page that the browser kept. This build uses a new address,
`127.0.0.1:17755`, so the old window cannot show it. Close the old window once.
If it shows a page that cannot load, that is the old one: close it.

There are two app files in the folder. Open `Raphael.command`, or the `-ready`
file. `canonraph-macOS.py` is the old, unedited app, and it still uses this
computer.

1. Close the old Raphael window, or press Ctrl+C in the window that started it.
2. Start the new one: double-click `Raphael.command`, or run the line above.
3. If a Raphael window stayed open, press Cmd + R in it to load the new page.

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
| `Raphael.command` | Double-click to start the app. It offers to stop an old copy first. |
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
git clone https://github.com/idrxppsycho/Raphael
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
| Keeps two Brain choices | Your server, and Ollama on this computer. The other two did not work, so they are gone. |
| Shows the model and address only for Ollama | On the server brain nobody needs them, so they stay out of sight. |
| Splits Settings into General, Voice, Look and Apps | Each group has its own page, so no page is long. |
| Hides the advanced settings behind seven taps | Tap the circle in the top left seven times, then type the password. |
| Puts Reset to defaults in Advanced | A normal user cannot wipe the app by mistake. |
| Restyles the panel | Pill tabs, rounded fields and small captions, like a finished app. |
| Keeps the developer card until its X | Clicks on the dimmed page and the Escape key no longer close it. |
| Re-locks Advanced when you leave the tab | The tab goes away as soon as another tab is picked or the drawer closes. |
| Fixes the Crunchyroll check | It signs in with "Log in with password" in a Chrome window kept off the screen. Headless Chrome is blocked by the site, and the old click sent a one-time code instead. It uses only the saved password, and stops if the site asks for an email code. |
| Fixes app names | "vs code", "word" and "the browser" now find the right app, and a bad guess is refused instead of opening the wrong one. |
| Cuts speech recognition to two choices | The Windows and browser engines are still used when they are the right ones. |
| Adds backup and restore | Saves notes, memory, reminders and settings to a file, and loads them back. Provider keys stay out of the file. |
| Adds Gmail sending | Raphael reads the person, subject and text back, and sends through Gmail only after you reply yes. No mail window opens. Any other reply cancels the draft. A subject is added only when you give one or say what the email is about. |
| Puts Gmail under Apps | A Gmail subsection sits below the Crunchyroll login, with its own Save and Forget buttons. |
| Keeps Crunchyroll on the saved password | If the site asks for a one-time email code, Raphael stops and opens a window for you. It never uses the code. |
| Adds a version and an update check | Settings, General shows the version. When it starts, and on a button, Raphael asks your server whether a newer build is ready. |
| Adds `/update.json` to the server | One small file, `host/latest.json`, says the newest version and where to get it. |
| Adds a "This device" check | Settings, General names the system and browser, tests the microphone, asks for notifications, and copies a short report. |
| Reads your calendar | "what's on my calendar today" lists today's events from the Mac Calendar app. |
| Adds world news | "what's the news" reads the BBC world news feed. |
| Adds "What can you do?" | A short list of what Raphael can do, without using the AI. |
| Adds anime picks | "what anime should I watch" names titles from Crunchyroll's own For You rows and leaves out your watchlist. |
| Keeps the top bar in full screen | Settings, New chat and the tabs used to slide away in full screen and come back only near the top edge. They now stay in place. |
| Makes New chat work while Raphael thinks | The button did nothing during a reply. It now starts a new chat at once. A failed reply also releases the chat instead of locking it. |
| Stops the email subject repeating the text | "email example@gmail.com saying hello" gave a subject and a body of "hello". The subject now stays empty when you say "saying ...", even if the AI fills both with the same words. |
| Keeps the email address clean | A comma after the address, as in "email example@gmail.com, saying hello", used to become part of the address. The comma is now dropped. |
| Stops the check opening a page | The Crunchyroll check no longer opens a browser window by itself when the site asks for a code or a security check. Settings, Apps, Crunchyroll has an **Open login page** button, so the window opens only when you press it. |
| Speeds up the Crunchyroll check | The episode count ran one show after another. It now runs six at a time, and no request can hang. |
| Updates the starter buttons | Nine buttons, each the exact words a real command needs. |
| Puts the cursor in the chat box on first run | You can type at once. |
| Drops creativity from 0.7 to 0.3 | Steadier JSON, so commands fire more often. |
| Says "AI server" instead of "Ollama" in one error | Accuracy. |
| Puts your address in the app settings | No typing on first run. |
| Starts on your server every time | The app saves its brain. Without this, an old saved local brain wins. |
| Uses its own address | An old window and its old settings belong to the old address, so they cannot come back. |
| Opens a fresh window | Chrome can reuse an old window with old code. A new address loads the page again. |
| Adds a byte-order mark to the Windows file | Without it, Windows PowerShell reads ” and — as rubbish. |
| Fixes the file's own header text | It still said the app installs Ollama on first run. |

To add Gmail: make an app password in your Google account (Security, 2-Step
Verification, App passwords), then paste your address and the 16 letters under
Apps, Gmail. Save checks the login with Gmail before it keeps it.

It stops and writes nothing if a line it needs is missing. That means your file
is a different version, and I need to see it.

The local Ollama helper keeps its own address, so the fallback still works.

Notes:

- The app asks for `gemma2:2b`. Your server maps that name to the real model, so
  the model list in Settings keeps working.
- Do not put the model key in the app. It stays on the server.
- **If you used Raphael before on that computer**, the app saved the old local
  brain, and a saved setting wins over a new default. Your prepared file puts
  the server back on every load, so the old local brain cannot win.
- The prepared app uses its own address, `127.0.0.1:17755`. An old window and
  its old saved data belong to the old address, so they cannot show up again.
  The other side of that: the new address starts with an empty notebook and the
  starter settings. Your old notes, memory and settings are still on this
  computer, under the old address. Tell me if you need them moved across.
- To use the local model, open the unedited `canonraph-macOS.py` and start
  Ollama.
- The app checks for a local model when it starts. It does not need one. Add
  `--no-ollama` to skip that check and open the window at once.
- Your server address is the password. Keep it to yourself, or use a long,
  hard-to-guess one. Set `ALLOWED_ORIGINS` if you want to be stricter.

## Step 5: build the download

The build prepares the app first, then packs it. Give it your server address so
the app starts with it. There is no manual edit.

**Windows, on any Windows PC**

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1 -ModelUrl https://raphael-host.onrender.com
```

That makes `dist\Raphael.exe` and `dist\RaphaelSetup.exe`. It uses ps2exe, which
packs the script and PowerShell into one program, then Inno Setup, which builds
the setup file. Python 3 is needed for the preparing step.

Install Inno Setup once on the Windows PC. It is free:
```powershell
winget install JRSoftware.InnoSetup
```

If Inno Setup is not there, the build still makes `Raphael.exe` and prints a
warning. Run it again after the install. Put `Raphael.ico` next to
`canonraph-Windows.py` to give the app and the setup file your picture. Add
`-NoInstaller` to make only the `.exe`.

**What `RaphaelSetup.exe` does**

- Installs Raphael in the user's own folder, so no admin password is needed.
- Adds a Start Menu entry and a desktop icon.
- Offers "Start Raphael when I sign in". It is not picked by default.
- Adds Raphael to Apps and features, so Windows can remove it.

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

Both builds now give the app a server address on their own. The Mac build uses
the address saved in `canonraph-macOS-ready.py`, then
`https://raphael-host.onrender.com`. The Windows build does the same with its
ready file. So a normal build does not point at `localhost:11434`.

If a build still prints "this app points at a local server", that file came from
tools/prepare-app.py without an address. Do not send it.

**About the warning on first open**

Both builds are unsigned, so the systems warn about an unknown developer.

- Windows: "More info" -> "Run anyway". To remove it, buy a code-signing
  certificate.
- macOS: right-click the app -> Open. Or run
  `xattr -dr com.apple.quarantine /Applications/Raphael.app`. To remove it, join
  the Apple Developer Program ($99 a year) and notarize the app.

## Give it to a friend, unsigned (free)

You are sharing with people who trust you, so skip the paid certificates for
now. An unsigned app still works. Each friend does one small step the first
time. Every new version needs the same step again.

**The friend on a Mac**

1. Open `Raphael.dmg`. A window shows **Raphael** on the left and
   **Applications** on the right, with a gold arrow between them. Drag Raphael
   onto Applications.
2. Open Applications, hold Control and click `Raphael`, then choose **Open**.
3. A window says macOS cannot check the app. Press **Open** in that window.

On macOS 15 and later, the window has no Open button. Then open System Settings,
**Privacy & Security**, scroll down, and press **Open Anyway**. Type your password.
After that, Raphael opens like any other app.

If the app still will not open, your friend can run this one line in Terminal:
```
xattr -dr com.apple.quarantine /Applications/Raphael.app
```

**The friend on Windows**

1. Open `RaphaelSetup.exe`. SmartScreen says **Windows protected your PC**.
2. Press **More info**, then **Run anyway**.
3. A browser download may also warn. Choose **Keep**.
4. The setup window opens. Press **Install**, then **Finish**.

The friend can uninstall Raphael later in Settings, Apps, Installed apps.

**What to send them**

- Two files: `Raphael.dmg` for a Mac, `RaphaelSetup.exe` for Windows.
- One sentence: "Unsigned app. On Mac, press Open Anyway, as in the README."
- `Raphael.exe` on its own also works. Tell the friend to keep it in one folder,
  because it saves its settings next to itself.

**When signing becomes worth it**

When the warnings start costing you trust, or you want the App Store. That is the
section below. Nothing you do now needs changing for it.

## Sign the apps before you share them

Signing removes the warnings. It needs paid accounts:

| Account | Where | Rough cost |
| --- | --- | --- |
| Apple Developer Program | developer.apple.com | about $99 a year |
| Windows certificate | a certificate seller, or Azure Trusted Signing | a yearly fee |

### Mac, once

1. Join the Apple Developer Program. It can take a day to confirm.
2. Open developer.apple.com, then **Certificates, Identifiers and Profiles**.
3. Press **+**, pick **Developer ID Application**, follow the steps, download the
   `.cer` file.
4. Double-click the `.cer` file. The certificate goes into your login keychain.
5. Read the exact name:
   ```
   security find-identity -v -p codesigning
   ```
   It looks like `Developer ID Application: Your Name (ABCDE12345)`.
6. Make a notary profile. Apple asks for an app-specific password, made at
   appleid.apple.com under **Sign-In and Security**. Do not use your real
   password.
   ```
   xcrun notarytool store-credentials raphael-notary \
     --apple-id you@example.com --team-id ABCDE12345 \
     --password xxxx-xxxx-xxxx-xxxx
   ```
7. Check both pieces:
   ```
   bash packaging/sign-macos.sh --check \
     --identity "Developer ID Application: Your Name (ABCDE12345)" \
     --notary-profile raphael-notary
   ```
8. Build, sign, notarize and staple in one command:
   ```
   bash packaging/build-macos.sh --version 1.1.0 \
     --identity "Developer ID Application: Your Name (ABCDE12345)" \
     --notary-profile raphael-notary
   ```
   The script has PyInstaller sign every file inside the app, adds the usage
   strings, re-signs the app, signs the disk image, sends the image to Apple,
   waits, and staples the answer on. It stops with a clear message if a step
   fails.
9. Check the result:
   ```
   spctl -a -t open --context context:primary-signature -v dist/Raphael.dmg
   spctl -a -vvv -t exec dist/Raphael.app
   ```
   The disk image must say `accepted` and `source=Notarized Developer ID`.

The entitlements file says what the app may do: microphone, AppleScript and
the two keys PyInstaller needs. Keep it short; every key is a hole.

### Windows, once

1. Buy a code-signing certificate (OV is cheaper, EV is stricter and needs a
   hardware token or cloud signing), or use Azure Trusted Signing. Most sellers
   give you a `.pfx` file and a password. Some install the certificate into
   Windows instead; then you sign with its thumbprint, not a file.
2. Build and sign with the file:
   ```
   powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1 -Version 1.1.0 -CertPath C:\keys\raphael.pfx -CertPass "the password"
   ```
   Or with a certificate already in Windows:
   ```
   powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1 -Version 1.1.0 -CertThumbprint ABCD1234...
   ```
   Azure Trusted Signing uses its own signing tool, so sign the built `dist\Raphael.exe`
   with that tool after the build.
3. Check it:
   ```
   signtool verify /pa dist\Raphael.exe
   ```
   Explorer then shows your name under **Digital Signatures**.

Never commit the `.pfx` file or the password. The build script reads the
password from the command line, so use a private computer, or sign on a
machine that holds the certificate.

### Start it in one step

The first half of the checklist is one command:

```bash
python3 tools/release.py --show              # what is released right now
python3 tools/release.py 1.1.0 --notes "Faster start and a new update button"
```

It makes both app files again with the new number and the address they already
had, then sets the version and the notes in `host/latest.json`. It refuses a
number that is not newer, and a version where the app would point at
localhost. Then it prints the rest of the checklist.

It builds nothing, uploads nothing and deploys nothing. The old files are never
changed: it writes `...-ready`, then updates that file next time.

### Release checklist

Do these in order, every time:

1. Pick the new number, for example `1.1.0`.
2. Build and sign on a Mac, with `--version 1.1.0 --identity ... --notary-profile ...`.
3. Build and sign on Windows, with `-Version 1.1.0 -CertPath ...`.
4. Check both: `spctl` on the Mac, `signtool verify` on Windows.
5. Attach `Raphael.dmg` and `RaphaelSetup.exe` to a GitHub release. Keep those
   exact names: the links in `host/latest.json` end with them. Add
   `Raphael.exe` too if you also send the plain program.
6. Set `"version"` to `"1.1.0"` in `host/latest.json` (`tools/release.py` does
   this for you), then deploy the server yourself, when you decide the release
   is ready. Nothing does this for you.

Before step 5, run both tests: `python3 tests/smoke.py` and
`python3 tests/app.py`. The second one opens the app in a headless Chrome and
uses it. Close a running Raphael first: the app keeps its own address.

Without certificates, do steps 1, 5 and 6 only, and tell your friends to repeat
the unsigned step each time.

### Without your own computers

The GitHub task builds both files on GitHub's computers. Signing there needs
the certificate and password as repository secrets, which is a later step.
Until then, build and sign on a Mac and a Windows PC.

## Updates, without a reinstall

The desktop apps check your server for a newer build. Settings, General shows
the version you run, a **Check for updates** button, and the answer.

**How a release works**

1. Bump the version: set `"version"` in `host/latest.json` to the new number.
   Set `"page"` to your release page (for example
   `https://github.com/you/raphael/releases/latest`).
2. Build with that version:
   `bash packaging/build-macos.sh --version 1.2.0` and
   `powershell -File .\packaging\build-windows.ps1 -Version 1.2.0`.
   The GitHub Action reads the tag: `git tag v1.2.0 && git push --tags` builds
   both files as 1.2.0.
3. Attach both builds to the release, then deploy the server with the new
   `host/latest.json`.

The next time someone opens the app, it says a new version is ready, and the
button opens your download page. The app does not replace itself yet: you download and open the
new build. Sign the Mac app and the Windows program before you share them, or
the system shows a warning.

If you do not want the notice, leave `"version"` as it is, or set it lower than
the build. Raphael only speaks when the server has a newer number.

## Stores, later

The desktop apps stay as they are. Phone stores need a new front end, because
iPhone and Android cannot run Python, PowerShell, AppleScript or Chrome control.
The plan:

1. A shared page for chat, notes, reminders, timers, weather, news and settings.
2. Accounts on the server, so the same data appears on every device.
3. A thin phone wrapper (for example Capacitor) around that page for the App
   Store and Play. The store then sends updates.
4. Desktop keeps the full powers. The phone hides them.

This is a separate build, not a setting. It needs accounts, a database and two
store reviews. Nothing in this folder does it yet.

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
  a wrong key, a model pull, and a missing key. It also sends odd requests:
  a 3 MB body, broken JSON, a JSON list, a file request, a secret-path update
  file, and a site that is not on the allowed list. Each gets a clear answer
  and the server stays awake.
- `python3 tests/app.py` passes. It makes a fresh copy of the Mac app in a temp
  folder, points it at a fake server, starts it, and uses it in a headless
  Chrome: a message goes to the model and comes back, a plain command answers
  with no model, Settings opens and names the version, This device names the
  Mac and the browser, and Check for updates finds the newer build and its
  link. To be sure the test can fail, I ran it once with an update file that
  offered the same version: it failed, as it should.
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
- `tools/prepare-app.py` now puts the server back on every load. I ran that
  code on its own: a saved local setting came back as your server, and a saved
  server setting was left alone.
- I loaded the prepared page in a real Chrome, with the old local setting
  written in. It came up on "Raphael server (online)" and stayed there after a
  reload. The new build now uses its own address, `127.0.0.1:17755`.
- In that same Chrome, a message sent from the app came back with an answer
  from your server: "Hello there friend."
- In headless Chrome, the new Settings panel showed five tabs: General, Voice,
  Look, Apps and a hidden Advanced. The Brain list had two choices. The model
  and address stayed hidden on the server brain and appeared when I picked
  Ollama. Seven taps on the top-left circle opened the password card, a wrong
  password said "Wrong password.", and `raphdevtool` opened Advanced. A second
  message sent from the app came back from the server. I looked at screenshots
  of every tab.
- The prepared Windows file kept its line endings, got one byte-order mark, and
  ended up with the same five tabs and one password card.
- The password card stayed open after a click on the dimmed page and after
  Escape. Its X closed both the card and the drawer. Leaving Advanced hid the
  tab at once, and seven taps brought the card back.
- The backup button wrote a file and said how many items it saved. A restore
  brought back one note, one memory and the teal accent, and they were still
  there after a reload. A random JSON file was refused with nothing changed.
- The Crunchyroll launch opened a Chrome window parked off the screen and gave
  back its control address. A headless Chrome met a "Just a moment" wall on
  crunchyroll.com; the off-screen window passed it. On the live sign-in page the
  new click picks "Log in with password", not "Get a one-time login code".
- The app-name lookup was run against the real app list. "chrome" and "the
  browser" found Google Chrome, "my music" found Music, and "slack" or "word"
  now give no app instead of Clock or Passwords.
- A backup made after setting a test provider key did not contain the key, and a
  restore file with a key in it did not put the key back. A saved "browser" or
  "windows" speech choice shows as the default instead of a blank box.
- The launcher stops an old Raphael on the old address without asking, and asks
  first for one on the new address.
- When an old copy is still running, the new file now says so and stops. Before,
  it opened the old window, which looked like nothing had changed.
- `render.yaml` parses, and its start command works. Run from the folder root,
  `python host/app.py` answered `/healthz`, `/api/version` and `/` with 200.
- `tools/check-server.py` passed against a local server with a fake provider.
  It also gave the right advice for an address with nothing on it, and for a
  server with a bad key.
- In headless Chrome on the new build, "what can you do" answered with the new
  help list, "what's the news" listed real BBC headlines, and "what's on my
  schedule" still answered from the app's own list. The calendar, email, anime
  and news sentences each match their own command.
- "Email bob@example.com about dinner." answered with the person, the subject and the text, then the yes or no question, without the AI. "Send an email to test@example.com with subject Hello and body Nice to meet you." did the same.
- "Send an email to jn27221@rsu10.org saying woah that's cool" showed `Subject: (none)` and the text as the body. A subject appears only when you give one, or when you say what the email is about.
- "email sam@example.com with subject Quarterly report" asked for the text, and did not invent a body from the subject. "email sam@example.com to say hello" used "hello" as the text.
- "no" answered "Okay, I did not send the email to test@example.com." and nothing was sent. Any other message cancelled the draft: a later "yes" answered "There is no email waiting to be sent."
- A "yes" ran the send step. With no saved Gmail login it stopped with a message that names the Gmail section, and nothing was sent.
- The signing tools stop with a clear message and a fix when the identity is missing or not in the keychain. This Mac has no Apple certificate, so I did not run a real sign, notarize or staple.
- A new device got one chat line that points to Settings, General. The device line read "Mac · Chrome · notifications not asked yet". With a microphone, the test said it works; with a blocked one it named the exact setting to change. Notifications asked once, then said they were on. The copy button put the report on the clipboard. A second visit made no new chat line.
- The update check was run against a local test file. A newer 9.9.9 showed the notice in the chat at once and "Version 9.9.9 is ready. You have 1.2.0" on the button. An older 0.0.1 said "You have the newest version (1.2.0)". A bad or missing file gave a short error and no crash.
- The server answered `/update.json`, and also `/secret/update.json`, with the file from `host/latest.json`.
- `prepare-app.py --version 1.2.0` stamped the version, and a second build on the ready file kept it.
- A fake Gmail app password was refused, and no login was saved.
- The anime-pick step was run on made-up Crunchyroll rows: it named the new
  titles, left out the title already on the watchlist, and removed a duplicate.
- The nine starter buttons show the new words, and the Crunchyroll panel has
  "Check watchlist" and "What should I watch?".
- The full-screen button was pressed in headless Chrome: the page entered full
  screen, the top bar stayed at the top, and leaving full screen worked. Settings
  showed the new **Open login page** button.
- "New chat" was pressed while a slow reply was still coming: the page reloaded,
  the chat was empty, and the next message answered. A failed reply also left
  the chat usable.
- "send an email to example@gmail.com, saying hello" made the draft without the
  AI, with `To: example@gmail.com`, `Subject: (none)` and `hello` as the body. A
  phrase the app leaves to the AI made the same draft, even when the model set
  both subject and body to "hello". "no" cancelled it and nothing was sent.
- The Crunchyroll count was run on 13 made-up shows: 12 with seasons, one
  without, and one broken answer. It found the unwatched episode, kept the other
  counts, and finished in about half a second. The old one-at-a-time loop would
  have taken about three seconds. This is a fake list, not a live check:
  Crunchyroll needs your saved login and blocks test browsers.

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
- The Windows file gets the same settings, lock and backup changes, but its app
  name lookup is PowerShell. There is no PowerShell on this Mac, so I left that
  one alone rather than change code I could not run.
- I did not finish a Crunchyroll sign-in. That needs your account password, and
  I will not type it. I checked the launch, the security wall and the button it
  picks. If the site asks for a one-time code after the password, that step is
  yours. The live For You rows are unchecked for the same reason: the pick step
  was run on made-up rows only.
- I did not send a real email. That needs your Gmail address and a Google app
  password. The app checked the address and the app password with Gmail before
  it saved a fake one, and it refused. Your first real send is the last step.
- The update file still has a placeholder download address. Put your real
  release page in `host/latest.json` before you deploy.
- I did not replace a running app with a downloaded build. The app opens the
  download page; it does not install the new version by itself.
- I did not open Mail or Calendar from the app, so the unread Mail fallback and
  the calendar events are unchecked. The first use of Mail asks for permission
  in System Settings, Privacy & Security, Automation. Say yes to Raphael there.
- I did not meet a live Crunchyroll one-time code page. The stop for that page
  was checked by reading the code, not by a sign-in.

## Next, if you want it

1. Add accounts, so the server can keep each user's notes and memory online.
   This needs a database and a change to where the app stores notes and memory.
   Do it with a backup of your notes, and test it on your computer first.

