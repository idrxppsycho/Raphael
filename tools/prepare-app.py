#!/usr/bin/env python3
"""
Prepare an existing Raphael app file for the online brain.

    python3 tools/prepare-app.py canonraph-macOS.py --url https://your-server
    python3 tools/prepare-app.py canonraph-Windows.ps1 --url https://your-server
    python3 tools/prepare-app.py canonraph-macOS.py --version 1.2.0

It writes a new file next to the old one, named ...-ready.py / ...-ready.ps1.
The old file is never touched unless you pass --in-place. Run it again on a
-ready file and it updates that same file, so a second run is safe.

What it changes:

  1. The Brain list gets "Raphael server (online)" first. Ollama becomes
     "Ollama (this computer)", a fallback you pick yourself.
  2. The default brain is the online server, so the first run opens in chat.
  3. The model field and the address field show only when Ollama is picked.
  4. Creativity starts at 0.3, which keeps the JSON answers steady.
  5. The Brain list keeps two choices: your server and Ollama.
  6. Your server address replaces the local one in the app settings.
  7. The file's own header stops saying that it installs Ollama on first run.
  8. A saved local brain and the local address are replaced by the server on
     every load, so an old saved setting cannot win.
  9. The window opens at a new address, so a window that the browser restored
     cannot show old code.
 10. The app listens on its own address, 127.0.0.1:17755, so an old window and
     its old saved data cannot reach the new one. The notebook there starts
     empty, and the old data stays on the computer under the old address.
 11. One copy at a time: when another Raphael is already running, the file says
     so and stops. It used to open the old copy, which looked like no change.
 12. Settings is split into General, Voice, Look and Apps. Each group has its
     own page, so no page is long.
 13. The advanced settings are hidden. Tap the circle in the top left seven
     times, then type the password raphdevtool. Advanced holds the brain, the
     creativity, the personality, Test connection and Reset to defaults.
 14. The panel has a new style: pill tabs, rounded fields and small captions.
 15. The password card stays until its close X is pressed. A click on the dimmed
     page and the Escape key do nothing. Leaving the Advanced tab locks it again.
 16. Crunchyroll: the check signs in through "Log in with password". The site's
     login page now puts "Get a one-time login code" first, and the old click
     took that button. The check browser is a normal window parked off the
     screen, because the site blocks headless Chrome.
 17. App names: common short names (vs code, word, browser) are mapped, and a
     fuzzy answer that shares no word with the request is refused, so "slack"
     no longer opens Clock.
 18. Speech recognition has two choices instead of four. The engine still falls
     back to the browser voice when Whisper is not ready.
 19. Backup and restore in Advanced: save notes, memory, reminders and settings
     to a JSON file, and load them back later or on another computer.
 20. Gmail: "email sam@example.com about the trip" reads the person, the
     subject and the text back, and sends only after a yes. It sends through
     Gmail with a saved app password, so no mail window opens. A subject is
     added only when you say one, or when you say what the email is about;
     "saying ..." gives the text only. "read my email"
     lists unread Gmail, or unread mail in the Mail app when no Gmail login is
     saved.
 21. Calendar: "what's on my calendar today" lists the Mac Calendar app.
     "what's on my schedule" still means the app's own list.
 22. News: "what's the news" reads the BBC world news feed, and the next ask
     brings other stories.
 23. "What can you do?" lists the things Raphael can do, without the AI.
 24. Crunchyroll picks: "what anime should I watch" names titles from the
     site's own For You rows and leaves out the watchlist.
 25. The starter buttons now use the exact words the real commands need.
 26. The Gmail login sits under Apps, below the Crunchyroll login, with its own
     subsection and Save and Forget buttons. The Crunchyroll check uses only the
     saved password: a one-time email code page stops it, and the window opens
     for you to sign in by hand.
  27. Updates: the app shows its version under Settings, General, asks the
     server for /update.json when it starts (once a day) and on a button,
     and names a newer build. --version stamps the number; a second build on a
     ready file keeps it up to date. The server reads the manifest from
     host/latest.json.
 29. Full screen keeps the top bar, so Settings, New chat and the tabs are
     always one click away.
 30. New chat works while Raphael is thinking, and a failed turn no longer
     locks the chat.
 31. Email: "saying hello" is the text only. The subject stays empty, even
     when the model fills both with the same words.
 32. Crunchyroll check: the episode count runs six shows at a time with a
     timeout on every request, so the check answers sooner. The check no longer
     opens a page by itself: Settings, Apps, Crunchyroll has Open login page.
  33. Email: a comma after the address is dropped, so "name@x.com, saying hello"
     sends to name@x.com.
  34. News: each ask brings the next stories, not the same four. "whats the news"
     works without the apostrophe.
  35. Updates: the app also reads the newest release from GitHub, so a new build
     shows up even when the server's update file is old or the server is asleep.
  36. Model: the online app asks for the real model the server runs, by name. The
     local Ollama fallback keeps its own small model.
  28. This device: Settings, General starts with the operating system and
     browser, a microphone test, an allow-notifications button and a copy
     button for a short report. A new browser profile gets one quiet chat
     line that points to it.


The email, calendar and news services are Python, so only the Mac file gets
them. The Windows file gets their buttons, and says they work on Mac only.

The local Ollama helper keeps its own address, so the fallback still works.

If a required line is missing, it stops and writes nothing. That means your
file is a different version, and I need to see it.
"""

import argparse
import pathlib
import re
import sys

# The settings panel gets a little more polish. Added in one block, so the
# app's own CSS is not touched.
STYLE = """
/* ---- settings: a cleaner panel ---- */
#drawer{width:396px;padding:20px 22px;gap:15px;background:linear-gradient(180deg,rgba(7,20,22,.94),rgba(4,11,12,.96));box-shadow:-30px 0 80px #000b}
.drawer-head{padding-bottom:12px;border-bottom:1px solid #ffffff12}
.drawer-head h2{font-size:14px;letter-spacing:.34em;color:var(--a)}
.tabs{gap:3px;padding:4px;border:1px solid #ffffff12;border-radius:99px;background:#ffffff07}
.tabs button{flex:1;border:0;border-radius:99px;background:none;color:var(--dim);padding:7px 6px;font-size:10.5px;letter-spacing:.1em;transition:.18s}
.tabs button:hover{color:var(--text)}
.tabs button.on{color:#1a0f00;background:linear-gradient(135deg,var(--a),var(--b));box-shadow:0 6px 18px color-mix(in srgb,var(--a) 28%,transparent);font-weight:600}
#devTab{display:none}
body.dev #devTab{display:block}
#drawer section{gap:16px;padding-top:2px;animation:fade .22s ease}
@keyframes fade{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
#drawer section>.hint:first-child{margin:0 0 -4px}
#drawer label,.field{font-size:10.5px;letter-spacing:.16em;gap:7px}
#drawer input:not([type=range]):not([type=checkbox]),#drawer textarea,#drawer select{border-radius:11px;padding:10px 12px;background:#ffffff09;border:1px solid #ffffff17;transition:.16s}
#drawer input:focus,#drawer textarea:focus,#drawer select:focus{border-color:var(--line);box-shadow:0 0 0 3px color-mix(in srgb,var(--a) 15%,transparent);background:#ffffff0e}
#drawer label.check{font-size:13px;line-height:1.45;padding:10px 12px;border:1px solid #ffffff10;border-radius:12px;background:#ffffff05;cursor:pointer;transition:.16s}
#drawer label.check:hover{border-color:var(--line);background:#ffffff0a}
#drawer label.check input{width:15px;height:15px;margin-top:1px;accent-color:var(--a)}
#drawer .hint{font-size:11.5px;line-height:1.55;letter-spacing:.005em;color:#93a49b}
#drawer h3.sub{margin:4px 0 0;font:600 10.5px var(--disp);letter-spacing:.24em;text-transform:uppercase;color:var(--a)}
.drawer-actions{gap:9px}
.drawer-actions button{border-radius:11px;transition:.16s}
.drawer-actions button:hover{background:#ffffff12}
.drawer-actions .ghost{font-size:12.5px}
#devLock{position:fixed;inset:0;z-index:120;display:flex;align-items:center;justify-content:center;padding:24px;background:rgba(3,7,8,.68);backdrop-filter:blur(9px);-webkit-backdrop-filter:blur(9px);animation:fade .18s ease}
#devLock[hidden]{display:none}
#devLock .lockcard{position:relative;width:min(340px,100%);display:flex;flex-direction:column;gap:11px;padding:22px;border:1px solid #ffffff1c;border-radius:18px;background:linear-gradient(180deg,#0b1718,#070f10);box-shadow:0 30px 80px #000c}
#devLock .locktitle{font:600 12px var(--disp);letter-spacing:.26em;text-transform:uppercase;color:var(--a)}
#devLock .lockcard .hint{margin:0}
#devLock .lockcard input{width:100%;border-radius:11px;padding:11px 12px;background:#ffffff09;border:1px solid #ffffff17;color:var(--text);font:inherit;letter-spacing:.04em}
#devLock .lockcard input::placeholder{color:var(--dim)}
#devLock .lockcard input:focus{outline:none;border-color:var(--line);box-shadow:0 0 0 3px color-mix(in srgb,var(--a) 15%,transparent);background:#ffffff0e}
#devLock .lockrow{display:flex;gap:8px;margin-top:3px}
#devLock .lockrow button{flex:1;border-radius:11px;border:1px solid var(--line);padding:11px;cursor:pointer;background:linear-gradient(135deg,var(--a),var(--b));color:#1a0f00;font-weight:600;letter-spacing:.04em;transition:.16s}
#devLock .lockrow button:hover{filter:brightness(1.08)}
#devLock .lockx{position:absolute;top:12px;right:12px;width:30px;height:30px;border-radius:9px;border:1px solid transparent;background:none;color:var(--dim);font-size:13px;line-height:1;cursor:pointer;transition:.16s}
#devLock .lockx:hover{color:var(--text);border-color:#ffffff1c;background:#ffffff0a}
#devLock #devMsg{color:var(--dim)}
"""

# Email, calendar and news: the basics a helper should have. Mail and Calendar
# use macOS automation, so the errors point at the exact switch to turn on.
NEW_SERVICES = r"""GM_EMAIL = os.path.join(os.path.expanduser('~/.raphael'), 'gmail-email.txt')

def _gm_creds():
    try: email = open(GM_EMAIL).read().strip()
    except OSError: email = ''
    r = subprocess.run(['security', 'find-generic-password', '-a', 'raphael', '-s', 'raphael-gmail', '-w'], capture_output=True, text=True)
    if not email or r.returncode != 0: return None
    return email, r.stdout.rstrip('\n')

def t_gmail_status(a):
    c = _gm_creds()
    return R(True, '', {'email': c[0] if c else None})

def t_gmail_save(a):
    email = str(a.get('email') or '').strip(); pw = re.sub(r'\s+', '', str(a.get('password') or ''))
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email): return R(False, 'Enter your Gmail address, like you@gmail.com.')
    if len(pw) < 12: return R(False, 'That does not look like a Google app password. It has 16 letters. Make one in your Google account, then paste it here.')
    try:
        import smtplib, ssl
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=20, context=ssl.create_default_context()) as s:
            s.login(email, pw)
    except Exception as e: return R(False, 'Gmail did not accept that address and app password. Check both and try again. (' + str(e)[:90] + ')')
    r = subprocess.run(['security', 'add-generic-password', '-a', 'raphael', '-s', 'raphael-gmail', '-w', pw, '-U'], capture_output=True, text=True)
    if r.returncode != 0: return R(False, "I couldn't save it to the Keychain: " + (r.stderr.strip() or 'unknown error'))
    os.makedirs(os.path.dirname(GM_EMAIL), exist_ok=True); open(GM_EMAIL, 'w').write(email); os.chmod(GM_EMAIL, 0o600)
    return R(True, 'Saved. The Gmail login works.')

def t_gmail_clear(a):
    subprocess.run(['security', 'delete-generic-password', '-a', 'raphael', '-s', 'raphael-gmail'], capture_output=True)
    try: os.remove(GM_EMAIL)
    except OSError: pass
    return R(True, 'Forgot the saved Gmail login.')

def t_email_send(a):
    to = str(a.get('to') or '').strip(); subject = str(a.get('subject') or '').strip(); body = str(a.get('body') or '').strip()
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', to): return R(False, 'I need an email address. Try: email sam@example.com about the trip.')
    if not body: return R(False, 'I need the text of the email.')
    c = _gm_creds()
    if not c: return R(False, 'I need your Gmail login first. Open Settings, Apps, then the Gmail section. Use a Google app password, not your normal password.')
    try:
        import smtplib, ssl
        from email.message import EmailMessage
        m = EmailMessage(); m['From'] = c[0]; m['To'] = to
        if subject: m['Subject'] = subject
        m.set_content(body)
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=25, context=ssl.create_default_context()) as s:
            s.login(c[0], c[1]); s.send_message(m)
    except Exception as e: return R(False, "Gmail did not send it: " + str(e)[:110])
    return R(True, 'Sent to %s%s.' % (to, (': ' + subject) if subject else ''))

def _osascript_error(e, app):
    if re.search(r'not authoriz|not allowed|assistive|-1743|-25211', e, re.I): return "macOS blocked %s. Open System Settings > Privacy & Security > Automation, and turn on the switch for the app that runs Raphael under %s." % (app, app)
    if re.search(r'not running|isn.t running|-600|-1728', e, re.I): return '%s is not open. Open it once, then ask me again.' % app
    return "I couldn't reach %s: %s" % (app, (e[:140] or 'unknown error'))

def t_email_inbox(a):
    c = _gm_creds()
    if c:
        try:
            import imaplib, email as emaillib
            from email.header import decode_header, make_header
            M = imaplib.IMAP4_SSL('imap.gmail.com', 993, timeout=20); M.login(c[0], c[1]); M.select('INBOX')
            typ, data = M.search(None, 'UNSEEN'); ids = data[0].split()[-8:]
            subs = []
            for i in reversed(ids):
                typ, d = M.fetch(i, '(BODY.PEEK[HEADER.FIELDS (SUBJECT)])')
                raw = d[0][1] if d and d[0] else b''
                subj = str(make_header(decode_header(emaillib.message_from_bytes(raw).get('Subject') or '(no subject)'))).strip()
                subs.append(subj or '(no subject)')
            M.logout()
            if not subs: return R(True, 'No unread Gmail in your inbox.', True)
            return R(True, 'You have %d unread Gmail%s. Latest: %s' % (len(subs), '' if len(subs) == 1 else 's', '; '.join(subs[:5])), True)
        except Exception as e: return R(False, 'Gmail did not answer: ' + str(e)[:100])
    r = sh(['osascript', '-e', 'tell application "Mail"\nset text item delimiters to linefeed\nset subs to (subject of messages of inbox whose read status is false)\nreturn subs as text\nend tell'], 25)
    if r.returncode != 0: return R(False, _osascript_error((r.stderr or '').strip(), 'Mail'))
    subs = [x.strip() for x in r.stdout.strip().splitlines() if x.strip()]
    if not subs: return R(True, 'No unread email in your inbox.', True)
    return R(True, 'You have %d unread email%s. Latest: %s' % (len(subs), '' if len(subs) == 1 else 's', '; '.join(subs[:5])), True)

def t_calendar(a):
    script = 'set out to ""\nset d to current date\nset startD to d - (time of d)\nset endD to startD + 86400\ntell application "Calendar"\nrepeat with c in calendars\nrepeat with e in (every event of c whose start date is greater than or equal to startD and start date is less than endD)\nset out to out & (time string of (start date of e)) & " " & (summary of e) & linefeed\nend repeat\nend repeat\nend tell\nreturn out'
    r = sh(['osascript', '-e', script], 30)
    if r.returncode != 0: return R(False, _osascript_error((r.stderr or '').strip(), 'Calendar'))
    rows = [re.sub(r'\s+', ' ', x).strip() for x in r.stdout.splitlines() if x.strip()]
    if not rows: return R(True, "Nothing on your calendar today.", True)
    return R(True, 'Today on your calendar: ' + '; '.join(rows[:6]) + '.', True)

def t_news(a):
    req = urllib.request.Request('https://feeds.bbci.co.uk/news/world/rss.xml', headers={'User-Agent': 'Mozilla/5.0 Raphael'})
    try: xml = urllib.request.urlopen(req, timeout=8).read().decode('utf-8', 'ignore')
    except Exception as e: return R(False, "I couldn't reach the news: " + str(e)[:80])
    if not xml: return R(False, "I couldn't reach the news: the feed was empty")
    import html as _html
    titles = []
    for it in re.findall(r'<item\b.*?</item>', xml, re.S)[:20]:
        m = re.search(r'<title>(.*?)</title>', it, re.S)
        if not m: continue
        t = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', m.group(1))
        t = re.sub(r'\s+', ' ', _html.unescape(t)).strip()
        if t and t not in titles: titles.append(t)
    if not titles: return R(False, "I couldn't read the news feed.")
    # Asking again should bring other stories, not the same four. Remember the
    # last titles shown and take the next four, so the answer changes until the
    # feed itself moves on.
    seen_path = os.path.join(os.path.expanduser('~/.raphael'), 'news-seen.json')
    try: seen = [str(x) for x in json.load(open(seen_path)) if isinstance(x, str)]
    except Exception: seen = []
    fresh = [t for t in titles if t not in seen]
    if not fresh: seen, fresh = [], titles       # a full cycle is done, so start again
    if len(fresh) < 4: fresh = fresh + [t for t in titles if t not in fresh]
    pick = fresh[:4]
    try:
        os.makedirs(os.path.dirname(seen_path), exist_ok=True)
        json.dump((seen + pick)[-20:], open(seen_path, 'w'))   # remember the whole feed, so the cycle is 20 stories
    except Exception: pass
    return R(True, 'Top world news: ' + '; '.join(pick) + '.', True)

TOOLS = {k[2:]: v for k, v in globals().items() if k.startswith('t_')}"""

# App lookup: exact name, then a small alias list, then the fuzzy matcher with a
# check that the answer shares a word with the request. Without that check,
# "slack" opened Clock and "word" opened Passwords.
APP_FIND = r"""_APP_ALIAS = {'vs code': 'visual studio code', 'vscode': 'visual studio code', 'visual studio': 'visual studio code',
              'chrome': 'google chrome', 'edge': 'microsoft edge', 'brave': 'brave browser',
              'word': 'microsoft word', 'excel': 'microsoft excel', 'powerpoint': 'microsoft powerpoint', 'ppt': 'microsoft powerpoint',
              'outlook': 'microsoft outlook', 'teams': 'microsoft teams', 'onenote': 'microsoft onenote', 'one note': 'microsoft onenote'}
def _app_query(q):
    s = norm(q)
    for w in ('the ', 'my ', 'a ', 'an '):
        while s.startswith(w): s = s[len(w):]
    return re.sub(r'\b(app|application)\b', '', s).strip()
def _app_pick(q):
    names = apps()
    if not q: return None
    for n in names:
        if norm(n) == q: return n
    want = _APP_ALIAS.get(q)
    if want:
        for n in names:
            if norm(n) == want: return n
        for n in names:
            if want in norm(n): return n
    if q in ('browser', 'web browser', 'internet'):
        for n in ('Google Chrome', 'Microsoft Edge', 'Brave Browser', 'Safari'):
            if n in names: return n
    n = best(names, q)
    if n and not (set(q.split()) & set(norm(n).split())) and lev(q, norm(n)) > 1: n = None
    return n
def t_open_app(a):
    name = _app_pick(_app_query(a.get('name', '')))
    if not name: return R(False, "I couldn't find an app called %s." % a.get('name'))
    subprocess.Popen(['open', '-a', name]); return R(True, 'Opening %s.' % name)
"""

# Backup and restore. The data sits in the browser, not in a file, so a cleared
# browser or a new computer loses it.
# Crunchyroll moved its login to sso.crunchyroll.com and that page has TWO submit
# buttons: "Get a one-time login code" first, "Log in with password" second.
# The old picker took the first one, so it mailed a code instead of signing in.
# New tools for the assistant, and the help list that names them.
NEW_TOOLS_JS = r"""  crunchy_recommend: { desc: "Suggest anime from Crunchyroll's own For You and popular rows (runs in a hidden browser window)", args: [], fn: () => crunchyRecommend() },
  send_email: { desc: "Send an email through the user's Gmail after they say yes; to is an address, subject and body are text", args: ['to', 'subject', 'body'], fn: ({ to, subject, body }) => {
    to = String(to || '').trim(); subject = String(subject || '').trim(); body = String(body || '').trim();
    if (PLAT !== 'darwin') return bad('Email works on Mac only for now.');
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(to)) return bad('I need an email address. Try: email sam@example.com about the trip.');
    if (!body) return bad('I need the text of the email.');
    emailPending = { to, subject, body, at: Date.now() };
    return ok(`Send this email?\nTo: ${to}\nSubject: ${subject || '(none)'}\n\n${body}\n\nReply yes to send it, or no to cancel. Any other message cancels it.`, true);
  } },
  read_inbox: { desc: "Read the subjects of unread email in the user's Gmail, or their Mail app", args: [], fn: () => PLAT !== 'darwin' ? bad('Reading the inbox works on Mac only for now.') : nat('email_inbox', {}, true) },
  calendar_today: { desc: "List the user's calendar events for today", args: [], fn: () => PLAT !== 'darwin' ? bad('The calendar works on Mac only for now.') : nat('calendar', {}, true) },
  news: { desc: 'Top world news headlines', args: [], fn: () => PLAT !== 'darwin' ? bad('The news works on Mac only for now.') : nat('news', {}, true) },
  help: { desc: 'List what Raphael can do', args: [], fn: async () => helpText() },"""

HELP_TEXT = r"""function helpText() {
  const extra = PLAT === 'darwin' ? ' Email: send a message after I read it back, read unread Gmail. Calendar: what is on today. Web: news.' : '';
  return ok('Here are a few things I can do. Apps: open Chrome, close Slack, search the web. System: volume, brightness, battery, memory, sleep, lock. Files: find a file, tidy Downloads, screenshot, clipboard. Time: timers, reminders, schedule. Web: weather, YouTube.' + extra + ' Music: play, pause, next. Notes: take a note, remember a fact. Crunchyroll: new episodes, what to watch. Steam: launch a game. Say the words, or type them below.', true);
}
window.__raphPlat = PLAT;
if (PLAT !== 'darwin') setTimeout(() => document.querySelectorAll('.chip').forEach((b) => { if (/calendar|news/i.test(b.textContent)) b.remove(); }), 0);
"""

# Crunchyroll "for you": read the site's own recommendation rows in the same
# signed-in browser, and leave out anything already on the watchlist.
CR_REC_FN = r"""async function crunchyRecommend() {
  const l = await native('cr_launch');
  if (!l.ok) return bad(l.text || "I couldn't start the hidden browser.");
  let r;
  try { r = await Promise.race([crRun(l.data.ws, S.crProfile, true), new Promise((_, rej) => setTimeout(() => rej(new Error('it took too long')), 180000))]); }
  catch (e) { r = { error: 'fail', msg: e.message }; }
  await native('cr_close', { wait: true });
  if (r.needProfile) { crPending = r.needProfile; return ok((r.unknown ? `I couldn't find a profile called "${r.unknown}". ` : '') + `Your Crunchyroll account has these profiles: ${r.needProfile.map((n, i) => `${i + 1}. ${n}`).join(', ')}. Which one should I use?`, true); }
  if (r.error === 'nocreds') { openCrSettings(); return bad('I need your Crunchyroll login first. I opened Settings: add it under Apps → Crunchyroll.'); }
  if (r.error === 'badlogin') { openCrSettings(); return bad("Crunchyroll didn't accept the saved login. Update it in Settings under Apps → Crunchyroll."); }
  if (r.error === 'stuck') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Signing in didn't go through, so I opened a window. Sign in there once, close it, then ask me again."); }
  if (r.error === 'challenge') { await native('cr_visible', { url: crBase() + '/login' }); return bad('Crunchyroll showed a security check. I opened a window: sign in there once, close it, then ask me again.'); }
  if (r.shows) {
    const recs = r.recs || [];
    if (!recs.length) return ok('I read your watchlist (' + r.total + ' shows), but the For You rows did not come through this time. Ask me again in a minute.', true);
    return ok("From the site's For You and popular rows, you may like: " + recs.slice(0, 5).map((x) => x.title).join(', ') + '.', true);
  }
  return bad("I couldn't read Crunchyroll this time" + (r.msg ? ' (' + r.msg + ')' : '') + '. Try again in a moment.');
}
"""

# Instant commands for the new services. They work with the local brain off.
PARSER_NEW = r"""  if (/^(?:what can you do|help|commands|what do you do|list your (?:skills|features))$/i.test(s)) return [{ tool: 'help', args: {} }];
  if (/^(?:read|check|any|show|what(?:'s| is) in)\s+(?:my\s+)?(?:e-?mail|inbox|mail)(?:\s+(?:for me|now))?$/i.test(s) || /^any new (?:e-?mail|mail)$/i.test(s)) return [{ tool: 'read_inbox', args: {} }];
  if ((m = s.match(/^(?:send\s+(?:an?\s+)?e-?mail\s+(?:to\s+)?|e-?mail\s+(?:to\s+)?)([^@\s]+@[^@\s]+\.[^@\s]+)(.*)$/i))) {
    const rest = String(m[2] || '').trim();
    const sb = rest.match(/^(?:with\s+)?subject\s+(.+?)(?=\s+(?:and\s+)?body\b|$)/i);
    const bb = rest.match(/\b(?:and\s+)?body\s+(.+)$/i);
    let subject = sb ? sb[1].trim() : '', body = bb ? bb[1].trim() : '';
    const ab = rest.match(/^\s*(?:about\s+|saying\s+|to\s+say\s+|that\s+says\s+)(.+)$/i);
    if (!body && (!sb || /^\s*about\b/i.test(rest))) body = (ab ? ab[1] : rest.replace(/^that\b/i, '')).trim();   // subject alone gives no body
    if (!subject && /^\s*about\b/i.test(rest)) subject = body.length > 48 ? body.slice(0, 48).replace(/\s+\S*$/, '') + '…' : body;   // a topic is a reason; saying is only the text
    return [{ tool: 'send_email', args: { to: m[1], subject, body } }];
  }
  if (/^(?:(?:what(?:'s|s| is)?|give me|tell me|show me|read me)\s+(?:in\s+)?(?:the\s+)?(?:world\s+|latest\s+)?news(?:\s+today)?|(?:any|latest|today'?s)\s+news(?:\s+today)?|news(?:\s+today)?|headlines|top\s+(?:news|stories)|what(?:'s|s| is)?\s+happening(?:\s+in\s+the\s+world)?)$/i.test(s)) return [{ tool: 'news', args: {} }];
  if (/^(?:what(?:'s| is) on my calendar(?: today)?|what(?:'s| is) on (?:the )?calendar(?: today)?|my calendar(?: today)?|calendar(?: today)?|what do i have (?:on )?(?:today|my calendar))$/i.test(s)) return [{ tool: 'calendar_today', args: {} }];
  if (/^(?:what|which)\s+anime\s+(?:should i watch|do you recommend|would i like)/i.test(s) || /^(?:recommend|suggest)\s+(?:me\s+)?(?:some\s+)?anime$/i.test(s) || /^(?:what|which)\s+(?:anime|shows?)\s+(?:are good|is good|should i watch)$/i.test(s) || /^anime for me$/i.test(s) || /^what(?:'s| is) good on crunchyroll$/i.test(s)) return [{ tool: 'crunchy_recommend', args: {} }];
"""

CR_FIELD = r"""const crField = (kind) => `(() => { try { const vis = (x) => !!(x && x.offsetParent !== null && !x.disabled && !x.readOnly);
  const pw = [...document.querySelectorAll('input[type=password]')].find(vis), scope = (pw && pw.form) || document;
  const q = 'input[type=email],input[name=username],input[name=email],input[autocomplete=username],input[type=text]';
  const el = ${kind === 'pass' ? 'pw' : '([...scope.querySelectorAll(q)].find(vis) || [...document.querySelectorAll(q)].find(vis))'};
  if (!vis(el)) return false; el.scrollIntoView({ block: 'center' }); el.focus(); try { el.select(); } catch (e) {} return document.activeElement === el; } catch (e) { return false; } })()`;"""

CR_CLICK = r"""const crClick = `(() => { const vis = (x) => !!(x && x.offsetParent !== null && !x.disabled);
  const p = [...document.querySelectorAll('input[type=password]')].find(vis), scope = (p && p.form) || document;
  const bs = [...scope.querySelectorAll('button,input[type=submit]')].filter(vis);
  const name = (x) => ((x.textContent || x.value || '') + '').trim();
  const b = bs.find((x) => /log ?in|sign ?in|password/i.test(name(x)) && !/one.?time|code/i.test(name(x)))
    || bs.find((x) => x.type === 'submit') || bs[bs.length - 1];
  if (b) { b.click(); return true; } if (p && p.form) { p.form.requestSubmit(); return true; } return false; })()`;"""

CR_PREP = r"""const CR_PREP = `(() => { const vis = (el) => !!(el && el.offsetParent !== null && !el.disabled && !el.readOnly);
  for (const b of document.querySelectorAll('button,[role=button]')) {
    if (vis(b) && /^(allow all|accept all|accept|ok|got it|agree)$/i.test((b.textContent || '').trim())
      && b.closest('[class*=cookie],[class*=consent],[id*=cookie],[id*=consent],[class*=ot-]')) b.click();
  }
  const pw = [...document.querySelectorAll('input[type=password]')].find(vis);
  if (pw) return 'ready';
  for (const b of document.querySelectorAll('button,[role=button],a')) {
    if (vis(b) && /log ?in with password|use (a )?password|password instead/i.test((b.textContent || '').trim())) { b.click(); return 'password-step'; }
  }
  return 'wait'; })()`;"""

BACKUP_JS = r"""
/* ---- backup and restore: your data lives only in this browser ---- */
$('backupBtn').onclick = async () => {
  const d = await api.dumpAll();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' }));
  a.download = 'raphael-backup-' + new Date().toISOString().slice(0, 10) + '.json';
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  $('backupOut').textContent = 'Saved ' + (d.notes.length + d.memory.length + d.schedule.length) + ' items. Keep the file somewhere safe.';
};
$('restoreBtn').onclick = () => $('restoreFile').click();
$('restoreFile').onchange = async (e) => {
  const f = e.target.files && e.target.files[0]; e.target.value = ''; if (!f) return;
  let j = null;
  try { j = JSON.parse(await f.text()); } catch { j = null; }
  const r = j ? await api.loadAll(j) : { ok: false };
  if (!r.ok) { $('backupOut').textContent = 'That file is not a Raphael backup. Nothing changed.'; return; }
  fill(r.settings); fillVoices(); if (S.handsFree) syncHandsFree(); runSetup();
  $('backupOut').textContent = 'Restored ' + (r.data.notes.length + r.data.memory.length + r.data.schedule.length) + ' items from the file.';
};
"""

# (name, required, old, new). A required miss stops the run.
# The Python services live only in the Mac file; the Windows file has its own
# PowerShell actions, so those patches do not apply there.
# Remote updates: the desktop apps ask the server for the newest build. The
# manifest is host/latest.json, served at /update.json.
UPDATE_JS = r"""/* ---- updates: ask the server for the newest desktop build ---- */
const APP_VERSION = '__VERSION__';
const vNum = (v) => String(v || '').replace(/^v/i, '').split(/[.\-+ ]/).map((x) => parseInt(x, 10) || 0);
const vNewer = (a, b) => { const x = vNum(a), y = vNum(b); for (let i = 0; i < Math.max(x.length, y.length); i++) { if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); } return false; };
const UPDATE_REPO = 'idrxppsycho/Raphael';
/* The newest release on GitHub, as a second source. The server's update file can
   be old, or the server can be asleep; the release page is still right. */
const ghLatest = async () => {
  try {
    const r = await fetch('https://api.github.com/repos/' + UPDATE_REPO + '/releases/latest', { headers: { Accept: 'application/vnd.github+json' }, cache: 'no-store', signal: AbortSignal.timeout(8000) });
    if (!r.ok) return null;
    const j = await r.json();
    const v = String((j && j.tag_name) || '').replace(/^v/i, '').trim();
    if (!v) return null;
    const dl = (ext) => {
      const a = ((j && j.assets) || []).find((x) => String((x && x.name) || '').toLowerCase().endsWith(ext));
      return a && a.browser_download_url ? a.browser_download_url : 'https://github.com/' + UPDATE_REPO + '/releases/latest/download/Raphael' + ext;
    };
    return { version: v, page: (j && j.html_url) || 'https://github.com/' + UPDATE_REPO + '/releases/latest', mac: dl('.dmg'), win: dl('.exe') };
  } catch (e) { return null; }
};
const updateCheck = async (quiet) => {
  const base = String((S && S.url) || '').replace(/\/+$/, '');
  let j = null, why = '';
  if (!/^https?:\/\//.test(base)) why = 'there is no server address';
  else try {
    const r = await fetch(base + '/update.json?t=' + Date.now(), { cache: 'no-store', signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error('the server answered ' + r.status);
    j = await r.json();
  } catch (e) {
    why = e && e.name === 'TimeoutError' ? 'the server did not answer in time' : (e && e.message ? e.message : '');
  }
  const g = await ghLatest();
  if (g && (!j || !String(j.version || '').trim() || vNewer(g.version, j.version))) j = g;
  if (!j) return { text: "I couldn't check for updates" + (why ? ' (' + why + ')' : '') + '.', error: true };
  try { ls.set('updateAt', Date.now()); } catch (e) {}
  const latest = String((j && j.version) || '').trim();
  if (!latest) return { text: 'The update file has no version yet.', error: true };
  if (!vNewer(latest, APP_VERSION)) return { text: 'You have the newest version (' + APP_VERSION + ').' };
  const link = String(j.page || (PLAT === 'darwin' ? j.mac : j.win) || j.mac || j.win || '');
  if (quiet) { try { addMsg('bot', notice('A new version of Raphael is ready: ' + latest + '. Open Settings, General, then Check for updates.')); } catch (e) {} }
  return { text: 'Version ' + latest + ' is ready. You have ' + APP_VERSION + '.', link, latest };
};
try { const seen = Number(ls.get('updateAt') || 0); if (Date.now() - seen > 86400000) setTimeout(() => updateCheck(true), 6000); } catch (e) {}
"""

UPDATE_UI = r"""    <div class="drawer-actions"><button id="updateBtn" class="ghost">Check for updates</button><span class="hint" id="verNow"></span></div>
    <p class="hint" id="updateOut"></p>"""

DRAWER_HANDLERS = r"""const upOut = $('updateOut'), upNow = $('verNow');
if (upNow && api.appVersion) upNow.textContent = 'Version ' + api.appVersion + '.';
if ($('updateBtn')) $('updateBtn').onclick = async () => {
  upOut.textContent = 'Checking…';
  const r = await api.updateCheck(false);
  upOut.textContent = r.text || '';
  if (r.link) { const a = document.createElement('a'); a.href = r.link; a.target = '_blank'; a.rel = 'noopener'; a.textContent = ' Open the download page.'; upOut.append(a); }
};
"""

DEVICE_UI = r"""    <h3 class="sub">This device</h3>
    <p class="hint" id="devOs">Checking this device…</p>
    <div class="drawer-actions"><button id="devMic" class="ghost">Test microphone</button><button id="devNotif" class="ghost">Allow notifications</button><button id="devCopy" class="ghost">Copy device info</button></div>
    <p class="hint" id="devOut"></p>
    <p class="hint" id="devTip" hidden></p>
"""

DEVICE_HANDLERS = r"""const devOut = $('devOut'), devOs = $('devOs');
const devOS = () => (window.__raphPlat === 'darwin' ? 'Mac' : window.__raphPlat === 'win32' ? 'Windows' : (window.__raphPlat || 'This device'));
const devBrowser = () => { const ua = navigator.userAgent; if (/Edg\//.test(ua)) return 'Edge'; if (/OPR\//.test(ua)) return 'Opera'; if (/Firefox\//.test(ua)) return 'Firefox'; if (/Chrome\//.test(ua)) return 'Chrome'; if (/Safari\//.test(ua)) return 'Safari'; return 'browser'; };
const devSay = (t) => { if (devOut) devOut.textContent = t; };
const devNotifState = () => { const p = window.Notification ? Notification.permission : 'unsupported'; return p === 'granted' ? 'on' : p === 'denied' ? 'off' : p === 'default' ? 'not asked yet' : 'not supported'; };
const devVer = (re) => { const m = navigator.userAgent.match(re); return m ? m[1] : ''; };
const devOSFull = () => { if (window.__raphPlat === 'darwin') { const v = devVer(/Mac OS X (\d+[._]\d+(?:[._]\d+)?)/); return 'macOS' + (v ? ' ' + v.replace(/_/g, '.') : ''); } if (window.__raphPlat === 'win32') { const v = devVer(/Windows NT ([\d.]+)/); return 'Windows' + (v ? ' NT ' + v : ''); } return devOS(); };
const devBrowserFull = () => { const m = navigator.userAgent.match(/(?:Edg|OPR|Chrome|Firefox|Version)\/([\d.]+)/); return devBrowser() + (m ? ' ' + m[1] : ''); };
const devDraw = () => {
  if (devOs) devOs.textContent = devOS() + ' · ' + devBrowser() + ' · notifications ' + devNotifState();
  const nb = $('devNotif');
  if (nb) nb.textContent = !window.Notification ? 'No notifications' : Notification.permission === 'granted' ? 'Notifications are on' : Notification.permission === 'denied' ? 'Notifications are off' : 'Allow notifications';
};
devDraw();
if (window.__raphPlat === 'darwin' && $('devTip')) { $('devTip').hidden = false; $('devTip').textContent = 'Crunchyroll needs Screen Recording. The first time it reads the site, allow Chrome in System Settings, Privacy & Security, Screen Recording.'; }
if ($('devMic')) $('devMic').onclick = async () => {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { devSay('This browser cannot use a microphone.'); return; }
  devSay('Asking for the microphone…');
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
    devSay('The microphone works. The mic button and hands-free will work too.');
  } catch (e) {
    devSay(window.__raphPlat === 'darwin'
      ? 'The microphone is blocked. Allow Chrome in System Settings, Privacy & Security, Microphone. Then test again.'
      : 'The microphone is blocked. Allow desktop apps in Windows Settings, Privacy & security, Microphone. Then test again.');
  }
};
if ($('devNotif')) $('devNotif').onclick = async () => {
  if (!window.Notification) { devSay('This browser has no notifications.'); return; }
  if (Notification.permission === 'denied') { devSay('Notifications are blocked. Click the lock icon in the address bar, choose Notifications, then Allow. Then reload this window.'); return; }
  try { await Notification.requestPermission(); } catch (e) {}
  devDraw();
  devSay(Notification.permission === 'granted' ? 'Notifications are on. Raphael can warn you while you are away.' : 'Notifications are off. Click the lock icon in the address bar, then Notifications, then Allow.');
};
if ($('devCopy')) $('devCopy').onclick = async () => {
  const text = ['Raphael ' + (api.appVersion || 'unknown'), devOSFull() + ' · ' + devBrowserFull(), 'Notifications: ' + devNotifState(), 'Address: ' + location.origin].join('\n');
  try { await navigator.clipboard.writeText(text); devSay('Copied. Paste it into a message if you need help.'); return; } catch (e) {}
  const ta = document.createElement('textarea'); ta.value = text; document.body.append(ta); ta.select();
  try { document.execCommand('copy'); devSay('Copied. Paste it into a message if you need help.'); }
  catch (e) { devSay(text); }
  ta.remove();
};
"""

# One quiet line, once per browser profile, so a new device knows where to look.
DEVICE_NOTICE = r"""try {
  if (!ls.get('deviceSeen')) {
    ls.set('deviceSeen', '1');
    setTimeout(() => { try { addMsg('bot', notice('Tip: test the microphone and notifications in Settings, General.')); } catch (e) {} }, 2500);
  }
} catch (e) {}
"""

MAC_ONLY = {"urllib parse", "services"}
CHANGES = (
    # The online app used to ask for "gemma2:2b" while the server ran another
    # model. Now it asks for the real name, and the Ollama fallback keeps its
    # own small model. The server still answers to the old name for old apps.
    ("hosted model name", True,
     "const DEFAULTS = {",
     "const HOSTED_MODEL = 'deepseek-v4.1-flash-1214';   // the real model behind the online server\n"
     "const DEFAULTS = {"),
    ("hosted chat model", True,
     "{ model: S.model, stream: false,",
     "{ model: S.backend === 'hosted' ? HOSTED_MODEL : S.model, stream: false,"),
    ("hosted tags model", True,
     "    const want = S.model.includes(':') ? S.model : S.model + ':latest';",
     "    const wantModel = S.backend === 'hosted' ? HOSTED_MODEL : S.model;\n"
     "    const want = wantModel.includes(':') ? wantModel : wantModel + ':latest';"),
    ("hosted pull name 1", True,
     "      prog(`Downloading ${S.model}…`, 0);",
     "      prog(`Downloading ${wantModel}…`, 0);"),
    ("hosted pull name 2", True,
     "body: JSON.stringify({ model: S.model, stream: true })",
     "body: JSON.stringify({ model: wantModel, stream: true })"),
    ("hosted pull name 3", True,
     "error: `Could not download ${S.model}.`",
     "error: `Could not download ${wantModel}.`"),
    ("hosted pull name 4", True,
     "          prog(`Downloading ${S.model}…`, o.total ? o.completed / o.total : null);",
     "          prog(`Downloading ${wantModel}…`, o.total ? o.completed / o.total : null);"),
    ("online brain", True,
     '<option value="ollama">Ollama (local, private)</option>',
     '<option value="hosted">Raphael server (online)</option>'
     '<option value="ollama">Ollama (this computer)</option>'),
    ("creativity", True,
     "temperature: 0.7, accent: 'gold',",
     "temperature: 0.3, accent: 'gold',"),
    ("first-run focus", True,
     "if (S.backend !== 'ollama') return view('chat');",
     "if (S.backend !== 'ollama') { view('chat'); $('input').focus(); return; }"),
    ("error wording", True,
     "throw new Error('Unexpected Ollama reply.');",
     "throw new Error('Unexpected reply from the AI server.');"),
    ("macOS header", False,
     "(installs Ollama + gemma2:2b first if missing)",
     "(the AI runs online, so there is nothing to install)"),
    ("Windows header", False,
     "On first run it installs Ollama and downloads gemma2:2b if they are missing.",
     "On first run it opens in the chat. The AI runs online, so there is nothing to install."),
    # A saved setting wins over a new default. Anyone who ran the app before has
    # the local brain saved, so the new default would be ignored. Fix it on every
    # load: an old page can write the old value back at any time.
    ("server every time", False,
     "let S = { ...DEFAULTS, ...ls.get('settings', {}) };",
     r"""let S = { ...DEFAULTS, ...ls.get('settings', {}) };
// An old local setup must not win. This build runs on the server, so a saved
// local brain and the local address go back to the server on every load. Notes,
// memory and timers stay as they are.
if (DEFAULTS.backend === 'hosted' && (S.backend === 'anthropic' || S.backend === 'openai' || (S.backend === 'ollama' && /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/?$/.test(String(S.url || ''))))) {
  S = { ...S, backend: DEFAULTS.backend, url: DEFAULTS.url };
  ls.set('settings', S);
}"""),
    # A window that Chrome restored shows the page it loaded days ago, with old
    # code. A new address opens a new window and loads the page fresh.
    ("fresh window", False,
     "URL = 'http://127.0.0.1:%d/' % PORT",
     "URL = 'http://127.0.0.1:%d/?online=1' % PORT"),
    # An old window, and the old saved settings, belong to the old address. A
    # clean address means the old copy cannot show itself or write over the
    # new one. The local Ollama helper keeps its own address.
    ("own address", False,
     "PORT, MODEL, OLLAMA = 17655, 'gemma2:2b', 'http://localhost:11434'",
     "PORT, MODEL, OLLAMA = 17755, 'gemma2:2b', 'http://localhost:11434'"),
    # An old copy that is still running owns the port, so this file stops. It
    # used to open the old copy's window, which looked like nothing changed.
    ("one app at a time", False,
     "except OSError: print('Raphael is already running - opening its window.'); return open_window()",
     "except OSError:\n"
     "        print('Another Raphael is already running on this computer, so this file stopped.')\n"
     "        print('If its window shows the old, local brain, close that window, or press')\n"
     "        print('Ctrl+C in the window that started it. Then run this file again.')\n"
     "        sys.exit(1)"),
    # ---- a cleaner settings panel ------------------------------------------
    # Two brains only: your server, and this computer. The other two providers
    # are not offered, so their panels go too.
    ("fewer brains", True,
     '<option value="anthropic">Claude (Anthropic API)</option>'
     '<option value="openai">OpenAI-compatible server (LM Studio…)</option>',
     ''),
    ("no dead panels", True,
     '    <div data-for="anthropic" hidden>\n'
     '      <label>Model<input data-key="anthropicModel" spellcheck="false"></label>\n'
     '      <label>API key<input data-key="anthropicKey" type="password" placeholder="sk-ant-…"></label>\n'
     '      <p class="hint">Stored only in this app’s browser profile on this computer (not encrypted). Haiku is fastest, which suits voice; Sonnet reasons better.</p>\n'
     '    </div>\n'
     '    <div data-for="openai" hidden>\n'
     '      <label>Server address<input data-key="openaiURL" spellcheck="false"></label>\n'
     '      <label>Model<input data-key="openaiModel" spellcheck="false"></label>\n'
     '      <label>API key (optional for local servers)<input data-key="openaiKey" type="password"></label>\n'
     '    </div>\n',
     ''),
    # The model name and the address belong to the local brain only. The
    # hosted brain holds its address in the app settings, so the fields hide.
    ("local fields", True,
     '      <p class="hint">Runs on your PC, nothing leaves it. '
     'Raphael installs Ollama and downloads the model for you.</p>\n',
     ''),
    # ---- four tabs, not one long page --------------------------------------
    ("tabs", True,
     '  <div class="tabs" id="tabs"><button data-tab="general" class="on">General</button>'
     '<button data-tab="ai">AI</button><button data-tab="apps">Apps</button></div>',
     '  <div class="tabs" id="tabs"><button data-tab="general" class="on">General</button>'
     '<button data-tab="voice">Voice</button><button data-tab="look">Look</button>'
     '<button data-tab="apps">Apps</button>'
     '<button data-tab="ai" id="devTab" hidden>Advanced</button></div>'),
    # The tabs are made by closing the long General section and opening a new
    # one after each group. No markup moves, so nothing can be duplicated.
    ("voice open", True,
     '    <label>Speak replies',
     '  </section>\n\n'
     '  <section data-tab="voice" hidden>\n'
     '    <p class="hint">How Raphael listens and speaks.</p>\n'
     '    <label>Speak replies'),
    ("voice close", True,
     '    <p class="hint">Offline Whisper is a small speech model that runs on your PC (one-time ~150 MB download). Nothing you say leaves your computer.</p>\n',
     '    <p class="hint">Offline Whisper is a small speech model that runs on your PC (one-time ~150 MB download). Nothing you say leaves your computer.</p>\n'
     '  </section>\n\n'
     '  <section data-tab="general">\n'),
    ("look open", True,
     '    <label class="check"><input type="checkbox" data-key="animated"> Animated background (turn off to save battery)</label>',
     '  </section>\n\n'
     '  <section data-tab="look" hidden>\n'
     '    <p class="hint">The look of the app.</p>\n'
     '    <label class="check"><input type="checkbox" data-key="animated"> Animated background (turn off to save battery)</label>'),
    ("look close", True,
     '    <label class="check"><input type="checkbox" data-key="animated"> Animated background (turn off to save battery)</label>\n',
     '    <label class="check"><input type="checkbox" data-key="animated"> Animated background (turn off to save battery)</label>\n'
     '  </section>\n\n'
     '  <section data-tab="general">\n'),
    ("advanced note", True,
     '  <section data-tab="ai" hidden>',
     '  <section data-tab="ai" hidden>\n'
     '    <p class="hint">Advanced setup. Most people never need this.</p>'),
    ("reset out", True,
     '\n  <div class="drawer-actions foot"><button id="resetBtn" class="ghost">Reset to defaults</button></div>\n',
     ''),
    ("reset in advanced", True,
     '    <div class="drawer-actions"><button id="testBtn">Test connection</button><div id="testOut" class="hint"></div></div>',
     '    <div class="drawer-actions"><button id="testBtn">Test connection</button><div id="testOut" class="hint"></div></div>\n'
     '    <div class="drawer-actions foot"><button id="resetBtn" class="ghost">Reset to defaults</button></div>'),
    # ---- the hidden developer panel ---------------------------------------
    ("dev markup", True,
     '</aside>',
     '</aside>\n\n'
     '<div id="devLock" hidden>\n'
     '  <form id="devForm" class="lockcard">\n'
     '    <button type="button" id="devClose" class="lockx" aria-label="Close">\u2715</button>\n'
     '    <div class="locktitle">Developer options</div>\n'
     '    <p class="hint">This part is for whoever set up Raphael. Enter the password to open the advanced settings.</p>\n'
     '    <input id="devPass" type="password" placeholder="Password" autocomplete="off" spellcheck="false">\n'
     '    <div class="lockrow"><button type="submit">Unlock</button></div>\n'
     '    <p class="hint" id="devMsg">Enter the password.</p>\n'
     '  </form>\n'
     '</div>'),
    ("dev styles", True,
     '</style>',
     STYLE + '</style>'),
    ("dev unlock", True,
     "document.querySelectorAll('#tabs button').forEach((b) => (b.onclick = () => {\n"
     "  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('on', x === b));\n"
     "  document.querySelectorAll('#drawer section').forEach((s) => (s.hidden = s.dataset.tab !== b.dataset.tab));\n"
     "}));",
     "document.querySelectorAll('#tabs button').forEach((b) => (b.onclick = () => {\n"
     "  document.querySelectorAll('#tabs button').forEach((x) => x.classList.toggle('on', x === b));\n"
     "  document.querySelectorAll('#drawer section').forEach((s) => (s.hidden = s.dataset.tab !== b.dataset.tab));\n"
     "  document.querySelector('#devLock').hidden = true;\n"
     "  if (b.dataset.tab !== 'ai' && document.body.classList.contains('dev')) window.relockDev();\n"
     "}));\n"
     "/* ---- developer panel: seven taps on the top-left orb ---- */\n"
     "(() => {\n"
     "  const orb = document.querySelector('.brand .mini-orb');\n"
     "  const lock = document.querySelector('#devLock'), pass = document.querySelector('#devPass');\n"
     "  const msg = document.querySelector('#devMsg'), form = document.querySelector('#devForm');\n"
     "  if (!orb || !lock || !form) return;\n"
     "  const openLock = () => { openSettings(true); lock.hidden = false; pass.value = ''; msg.textContent = 'Enter the password.'; setTimeout(() => pass.focus(), 40); };\n"
     "  const closeLock = () => { lock.hidden = true; };\n"
     "  const relock = () => {\n"
     "    const on = document.querySelector('#tabs button.on');\n"
     "    document.body.classList.remove('dev');\n"
     "    document.querySelector('#devTab').hidden = true;\n"
     "    if (on && on.dataset.tab === 'ai') document.querySelector('#tabs button[data-tab=general]').click();\n"
     "  };\n"
     "  window.relockDev = relock;\n"
     "  document.querySelector('#devClose').onclick = () => { closeLock(); openSettings(false); };\n"
     "  let taps = 0, timer = 0;\n"
     "  orb.addEventListener('click', () => {\n"
     "    clearTimeout(timer); timer = setTimeout(() => (taps = 0), 1400);\n"
     "    if (++taps < 7) return;\n"
     "    taps = 0;\n"
     "    if (document.body.classList.contains('dev')) { document.querySelector('#devTab').click(); return; }\n"
     "    openLock();\n"
     "  });\n"
     "  form.addEventListener('submit', (e) => {\n"
     "    e.preventDefault();\n"
     "    if (pass.value.trim() !== 'raphdevtool') { msg.textContent = 'Wrong password.'; pass.value = ''; pass.focus(); return; }\n"
     "    document.body.classList.add('dev');\n"
     "    document.querySelector('#devTab').hidden = false;\n"
     "    closeLock();\n"
     "    document.querySelector('#devTab').click();\n"
     "  });\n"
     "})();\n"
     "/* ---- look tab: the accent picker belongs with the look settings ---- */\n"
     "(() => {\n"
     "  const look = document.querySelector('#drawer section[data-tab=\"look\"]');\n"
     "  const sw = document.querySelector('#swatches');\n"
     "  if (look && sw) look.appendChild(sw.closest('.field'));\n"
     "})();"),
    # Closing the drawer puts the advanced tab away again, so a passer-by cannot
    # open it later without the password.
    ("settings relock", True,
     "const openSettings = (o) => { $('drawer').classList.toggle('open', o); $('scrim').hidden = !o; $('drawer').setAttribute('aria-hidden', String(!o)); };",
     "const openSettings = (o) => { $('drawer').classList.toggle('open', o); $('scrim').hidden = !o; $('drawer').setAttribute('aria-hidden', String(!o)); if (!o && window.relockDev) window.relockDev(); if (!o) { const l = document.getElementById('devLock'); if (l) l.hidden = true; } };"),
    # Two speech choices, not four. The Windows one and the browser one were dead
    # ends on a Mac, and the engine picks them by itself when they are needed.
    ("speech two", True,
     '      <select data-key="speechEngine"><option value="auto">Best available (recommended)</option><option value="whisper">Offline Whisper (most accurate)</option><option value="windows">Windows built-in (basic, Windows only)</option><option value="browser">Browser (online)</option></select></label>',
     '      <select data-key="speechEngine"><option value="auto">Best available (recommended)</option><option value="whisper">Offline Whisper (most accurate)</option></select></label>'),
    # macOS only: the Windows file resolves names in PowerShell, not Python.
    ("app find", False,
     'def t_open_app(a):\n'
     '    name = best(apps(), a.get(\'name\', \'\'))\n'
     '    if not name: return R(False, "I couldn\'t find an app called %s." % a.get(\'name\'))\n'
     '    subprocess.Popen([\'open\', \'-a\', name]); return R(True, \'Opening %s.\' % name)',
     APP_FIND),
    # Headless Chrome now meets a Cloudflare wall on crunchyroll.com. A normal
    # window, parked off the screen, passes it and stays out of sight.
    ("cr offscreen", True, "'--headless=new', ", "'--window-position=4000,3000', "),
    ("cr hint", True,
     'in a hidden browser window and lists shows with new episodes.',
     'in a browser window that stays off your screen and lists shows with new episodes.'),
    ("backup markup", True,
     '    <div class="drawer-actions foot"><button id="resetBtn" class="ghost">Reset to defaults</button></div>',
     '    <div class="drawer-actions foot"><button id="resetBtn" class="ghost">Reset to defaults</button></div>\n'
     '    <h3 class="sub">Backup</h3>\n'
     '    <p class="hint">Notes, memory, reminders and settings live only in this browser. Save a copy, or move them to another computer.</p>\n'
     '    <div class="drawer-actions"><button id="backupBtn">Save a backup</button><button id="restoreBtn" class="ghost">Restore a backup</button><input id="restoreFile" type="file" accept="application/json,.json" hidden></div>\n'
     '    <div id="backupOut" class="hint"></div>'),
    # A saved "browser" or "windows" speech choice has no option any more. Show it
    # as the default, so the box is never blank.
    # The user asked for the card to stay until its X. Escape must not close the
    # drawer behind it.
    ("escape guard", True,
     "document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === ',') openSettings(true); if (e.key === 'Escape') openSettings(false); });",
     "document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === ',') openSettings(true); if (e.key === 'Escape' && document.querySelector('#devLock').hidden) openSettings(false); });"),
    ("speech old value", True,
     "  document.querySelectorAll('[data-key]').forEach((el) => { const v = s[el.dataset.key]; if (el.type === 'checkbox') el.checked = !!v; else if (document.activeElement !== el) el.value = v ?? ''; });",
     "  document.querySelectorAll('[data-key]').forEach((el) => { let v = s[el.dataset.key]; if (el.dataset.key === 'speechEngine' && (v === 'browser' || v === 'windows')) v = 'auto'; if (el.type === 'checkbox') el.checked = !!v; else if (document.activeElement !== el) el.value = v ?? ''; });"),
    # The brain keeps the real arrays in its own scope; the panel keeps a copy.
    # These two calls are the only way to read and write the whole set.
    ("data bridge", True,
     '  getData: async () => dataObj(), onData: (cb) => subs.data.push(cb), onAlert: (cb) => subs.alert.push(cb),',
     '  getData: async () => dataObj(), onData: (cb) => subs.data.push(cb), onAlert: (cb) => subs.alert.push(cb),\n'
     "  dumpAll: async () => { const keep = { ...S }; delete keep.openaiKey; delete keep.anthropicKey;\n"
     "    return { app: 'raphael', version: 1, at: Date.now(), settings: keep, notes, memory, schedule, timers }; },\n"
     "  loadAll: async (j) => {\n"
     "    const arr = (x, n) => (Array.isArray(x) ? x.filter((v) => v && typeof v === 'object').slice(0, n) : []);\n"
     "    if (!j || j.app !== 'raphael' || !j.settings || typeof j.settings !== 'object') return { ok: false };\n"
     "    notes = arr(j.notes, 5000); memory = arr(j.memory, 5000); schedule = arr(j.schedule, 2000);\n"
     "    timers = arr(j.timers, 200).filter((t) => t.endsAt > Date.now());\n"
     "    const s = { ...j.settings }; delete s.openaiKey; delete s.anthropicKey;\n"
     "    S = { ...DEFAULTS, ...s }; ls.set('settings', S); persist();\n"
     "    return { ok: true, settings: S, data: dataObj() };\n"
     "  },"),
    ("cr field", True,
     'const crField = (kind) => `(() => { try { const pw = document.querySelector(\'input[type=password]\'), scope = (pw && pw.form) || document;\n'
     '  const el = ${kind === \'pass\' ? \'pw\' : "scope.querySelector(\'input[type=email],input[name=username],input[name=email],input[autocomplete=username],input[type=text]\')"};\n'
     '  if (!el || el.disabled || el.readOnly) return false; el.scrollIntoView({ block: \'center\' }); el.focus(); try { el.select(); } catch (e) {} return document.activeElement === el; } catch (e) { return false; } })()`;',
     CR_FIELD),
    ("cr click", True,
     'const crClick = `(() => { const p = document.querySelector(\'input[type=password]\'), scope = (p && p.form) || document;\n'
     '  const b = scope.querySelector(\'button[type=submit],input[type=submit]\') || [...scope.querySelectorAll(\'button\')].filter((x) => !x.disabled).pop();\n'
     '  if (b) { b.click(); return true; } if (p && p.form) { p.form.requestSubmit(); return true; } return false; })()`;',
     CR_CLICK),
    ("cr prep", True,
     'const CR_BLOCK = /something went wrong|unexpected error|access denied|been blocked|too many (attempts|requests)|unusual activity|rate limit|captcha|try again later/i;',
     'const CR_BLOCK = /something went wrong|unexpected error|access denied|been blocked|too many (attempts|requests)|unusual activity|rate limit|captcha|try again later/i;\n' + CR_PREP),
    ("cr prep call", True,
     "      if (s !== 'login') return required ? 'noform' : '';\n",
     "      if (s !== 'login') return required ? 'noform' : '';\n      await ev(CR_PREP); await sleep(700);\n"),
    ("cr haspw", True,
     "    const hasPw = async () => (await ev(\"!!document.querySelector('input[type=password]')\")) === true;",
     "    const hasPw = async () => (await ev(\"[...document.querySelectorAll('input[type=password]')].some((x) => x.offsetParent !== null)\")) === true;"),
    # --- Jarvis basics: email, calendar, news, help, anime picks ---
    ("urllib parse", True,
     'import base64, json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request',
     'import base64, json, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.request, urllib.parse'),
    ("services", True,
     "TOOLS = {k[2:]: v for k, v in globals().items() if k.startswith('t_')}",
     NEW_SERVICES),
    ("tools js", True,
     '  crunchy_check: { desc: "Check the user\'s Crunchyroll watchlist for new episodes (runs in a hidden browser window)", args: [], fn: () => crunchyCheck() },',
     '  crunchy_check: { desc: "Check the user\'s Crunchyroll watchlist for new episodes (runs in a hidden browser window)", args: [], fn: () => crunchyCheck() },\n' + NEW_TOOLS_JS),
    ("help fn", True,
     'const crRefresh = async () => {',
     CR_REC_FN + HELP_TEXT + 'const crRefresh = async () => {'),
    ("cr cap", True,
     "  const cap = { bodies: [], ids: new Set(), token: '', acct: '', loaded: false };",
     "  const cap = { bodies: [], ids: new Set(), railIds: new Set(), rails: [], railGo: false, token: '', acct: '', loaded: false };"),
    ("cr rails", True,
     "    } else if (ev.method === 'Network.responseReceived') {\n"
     "      const m = /\\/content\\/v2\\/discover\\/([^/?]+)\\/watchlist/.exec((p.response && p.response.url) || '');\n"
     "      if (m) { cap.acct = m[1]; cap.ids.add(p.requestId); if (!cap.wlUrl) cap.wlUrl = p.response.url; }\n"
     "    } else if (ev.method === 'Network.loadingFinished' && cap.ids.has(p.requestId)) {\n"
     "      send('Network.getResponseBody', { requestId: p.requestId }).then((r) => {\n"
     "        try { cap.bodies.push(JSON.parse(r.base64Encoded ? new TextDecoder().decode(Uint8Array.from(atob(r.body), (ch) => ch.charCodeAt(0))) : r.body)); } catch {}\n"
     "      }).catch(() => {});",
     "    } else if (ev.method === 'Network.responseReceived') {\n"
     "      const url = (p.response && p.response.url) || '';\n"
     "      const m = /\\/content\\/v2\\/discover\\/([^/?]+)\\/watchlist/.exec(url);\n"
     "      if (m) { cap.acct = m[1]; cap.ids.add(p.requestId); if (!cap.wlUrl) cap.wlUrl = url; }\n"
     "      else if (/\\/content\\/v2\\//.test(url) && !/watchlist|\\/seasons?\\/|\\/episodes?\\/|streams|playheads/.test(url) && cap.railGo && /json/i.test((p.response && p.response.mimeType) || '')) cap.railIds.add(p.requestId);\n"
     "    } else if (ev.method === 'Network.loadingFinished' && (cap.ids.has(p.requestId) || cap.railIds.has(p.requestId))) {\n"
     "      send('Network.getResponseBody', { requestId: p.requestId }).then((r) => {\n"
     "        try { const j = JSON.parse(r.base64Encoded ? new TextDecoder().decode(Uint8Array.from(atob(r.body), (ch) => ch.charCodeAt(0))) : r.body); (cap.ids.has(p.requestId) ? cap.bodies : cap.rails).push(j); } catch {}\n"
     "      }).catch(() => {});"),
    ("cr sig", True,
     'async function crRun(wsUrl, wantProfile) {',
     'async function crRun(wsUrl, wantProfile, wantRails) {'),
    ("cr return", True,
     '    return { shows: found, total: items.length, profile: profileName };',
     '    if (wantRails) {\n'
     '      cap.railGo = true; cap.rails.length = 0; cap.railIds.clear();   // only rows fetched after this point count\n'
     "      await nav(base + '/');\n"
     '      for (let i = 0; i < 24 && cap.rails.length < 3; i++) await sleep(500);\n'
     '      const titleOf = (x) => { const p = (x && x.panel) || {}, em = p.episode_metadata || {}, sm = p.series_metadata || {}; return String(em.series_title || sm.series_title || p.title || (x && x.title) || \'\').trim(); };\n'
     '      const seenR = new Set(items.map((x) => titleOf(x).toLowerCase()).concat(found.map((f) => String(f.title || \'\').toLowerCase())).filter(Boolean)), recs = [];   // the whole watchlist stays out\n'
     '      for (const b of cap.rails) {\n'
     '        const rows = b && (Array.isArray(b.data) ? b.data : Array.isArray(b.items) ? b.items : []);\n'
     '        for (const it of rows) {\n'
     '          const p2 = it.panel || {}, em2 = p2.episode_metadata || {}, sm = p2.series_metadata || {};\n'
     '          const title = String(em2.series_title || sm.series_title || p2.title || it.title || \'\').trim();\n'
     '          if (!title || seenR.has(title.toLowerCase())) continue;\n'
     '          seenR.add(title.toLowerCase()); recs.push({ title });\n'
     '          if (recs.length >= 8) break;\n'
     '        }\n'
     '        if (recs.length >= 8) break;\n'
     '      }\n'
     '      return { shows: found, total: items.length, profile: profileName, recs };\n'
     '    }\n'
     '    return { shows: found, total: items.length, profile: profileName };'),
    # Before the schedule rules, so "what's on my calendar" means Calendar.app
    # and "what's on my schedule" still means the app's own list.
    ("parse new", True,
     "  if ((m = s.match(new RegExp(\"^(?:what'?s|what is|show|read|check|list|tell me)",
     PARSER_NEW + "  if ((m = s.match(new RegExp(\"^(?:what'?s|what is|show|read|check|list|tell me)"),
    ("intent new", True,
     '  crunchy_check: /crunchyroll|watchlist|new (episodes?|anime)/i, crunchy_login: /crunchyroll/i, crunchy_forget: /crunchyroll/i, crunchy_profile: /profile/i,',
     '  crunchy_check: /crunchyroll|watchlist|new (episodes?|anime)/i, crunchy_login: /crunchyroll/i, crunchy_forget: /crunchyroll/i, crunchy_profile: /profile/i,\n'
     '  crunchy_recommend: /anime|crunchyroll|watch/i,\n'
     '  send_email: /\\b(e-?mail|mail)\\b/i, read_inbox: /\\b(e-?mail|inbox|mail)\\b/i,\n'
     '  calendar_today: /calendar|appointments?|meetings?/i, news: /\\bnews\\b|headlines/i, help: /help|what can you do|commands/i,'),
    ("email optional", True,
     "const OPTIONAL = { schedule_list: ['day'] };",
     "const OPTIONAL = { schedule_list: ['day'], send_email: ['subject', 'body'] };"),
    ("chips", True,
     '        <button class="chip">Set a 5 minute timer</button><button class="chip">What\'s on my schedule?</button>\n'
     '        <button class="chip">Add lunch with Sam tomorrow at noon</button><button class="chip">Turn the volume up</button>\n'
     '        <button class="chip">Remember that my favorite color is blue</button><button class="chip">What\'s the weather?</button><button class="chip">Give me my daily briefing</button>',
     '        <button class="chip">Set a 5 minute timer</button><button class="chip">What can you do?</button>\n'
     '        <button class="chip">What\'s on my schedule?</button><button class="chip">What\'s on my calendar today?</button>\n'
     '        <button class="chip">Turn the volume up</button><button class="chip">What\'s the weather?</button>\n'
     '        <button class="chip">Check Crunchyroll</button><button class="chip">What anime should I watch?</button>\n'
     '        <button class="chip">What\'s the news?</button>'),
    ("cr buttons", True,
     '    <div class="drawer-actions"><button id="crSave">Save login</button><button id="crTest">Check my watchlist now</button><button id="crClear" class="ghost">Forget saved login</button></div>',
     '    <div class="drawer-actions"><button id="crSave">Save login</button><button id="crTest">Check watchlist</button><button id="crRec">What should I watch?</button><button id="crClear" class="ghost">Forget login</button></div>'),
    ("cr button js", True,
     "$('crClear').onclick = async () => { await native('cr_creds_clear'); await crRefresh(); };\n"
     "$('crTest').onclick = async () => { $('crStatus').textContent = 'Checking\u2026 (this can take up to a minute)'; const r = await crunchyCheck(); $('crStatus').textContent = r.text; };",
     "$('crClear').onclick = async () => { const r = await native('cr_creds_clear'); await crRefresh(); $('crStatus').textContent = r.ok ? 'Forgot the saved Crunchyroll login.' : (r.text || 'Could not forget the login.'); };\n"
     "$('crTest').onclick = async () => { $('crStatus').textContent = 'Checking your watchlist\u2026 (this can take a few minutes)'; const r = await crunchyCheck(); $('crStatus').textContent = r.text; };\n"
     "$('crRec').onclick = async () => { $('crStatus').textContent = 'Reading your For You rows\u2026 (this can take a few minutes)'; const r = await crunchyRecommend(); $('crStatus').textContent = r.text; };"),
    # --- Gmail login beside the Crunchyroll one, and a yes/no before any send ---
    ("gmail ui", True,
     "  </section>\n</aside>",
     '    <div id="gmBox">\n'
     '    <h3 class="sub">Gmail</h3>\n'
     '    <label>Gmail address<input id="gmEmail" type="email" autocomplete="off" spellcheck="false"></label>\n'
     '    <label>App password<input id="gmPass" type="password" autocomplete="off" placeholder="16 letters from your Google account"></label>\n'
     '    <p class="hint" id="gmStatus"></p>\n'
     '    <div class="drawer-actions"><button id="gmSave">Save Gmail login</button><button id="gmClear" class="ghost">Forget Gmail login</button></div>\n'
     '    <p class="hint">Raphael sends through Gmail only after you reply yes to a short summary of the person, subject and text. It never types in a mail window. To get an app password: Google Account, Security, 2-Step Verification, App passwords.</p>\n'
     '    </div>\n'
     "  </section>\n</aside>"),
    ("gmail js", True,
     "new MutationObserver(() => { if ($('drawer').classList.contains('open')) crRefresh(); }).observe($('drawer'), { attributes: true, attributeFilter: ['class'] });",
     "new MutationObserver(() => { if ($('drawer').classList.contains('open')) crRefresh(); }).observe($('drawer'), { attributes: true, attributeFilter: ['class'] });\n"
     "const gmRefresh = async () => {\n"
     "  if (!$('gmBox')) return;\n"
     "  const r = await native('gmail_status'), el = $('gmStatus'); if (!el) return;\n"
     "  el.textContent = r.ok && r.data && r.data.email ? 'Saved login: ' + r.data.email + '.' : 'No Gmail login saved. Raphael sends nothing until you add one.';\n"
     "};\n"
     "$('gmSave').onclick = async () => {\n"
     "  const email = $('gmEmail').value.trim(), password = $('gmPass').value.replace(/\\s+/g, '');\n"
     "  if (!email || !password) { $('gmStatus').textContent = 'Enter your Gmail address and app password.'; return; }\n"
     "  $('gmStatus').textContent = 'Checking with Gmail\u2026';\n"
     "  const r = await native('gmail_save', { email, password });\n"
     "  if (r.ok) { $('gmPass').value = ''; $('gmEmail').value = ''; await gmRefresh(); }\n"
     "  else $('gmStatus').textContent = r.text || 'Could not save the Gmail login.';\n"
     "};\n"
     "$('gmClear').onclick = async () => { const r = await native('gmail_clear'); await gmRefresh(); if (!r.ok) $('gmStatus').textContent = r.text || 'Could not forget the Gmail login.'; };\n"
     "new MutationObserver(() => { if ($('drawer').classList.contains('open')) gmRefresh(); }).observe($('drawer'), { attributes: true, attributeFilter: ['class'] });\n"
     "if (window.__raphPlat !== 'darwin') { const gb = $('gmBox'); if (gb) gb.remove(); }   // Gmail uses macOS tools only\n"),
    ("email pending var", True,
     "let crPending = null;                                         // profile names we just asked the user to choose from",
     "let crPending = null;                                         // profile names we just asked the user to choose from\nlet emailPending = null;                                      // an email waiting for a yes or a no"),
    ("email pending", True,
     "  if (S.instantCommands) {",
     "  if (emailPending) {\n"
     "    const t0 = text.trim().toLowerCase();\n"
     "    const fresh = Date.now() - (emailPending.at || 0) < 300000;   // five minutes at most\n"
     "    const yes = fresh && /^(?:y|yes|yeah|yep|send|send it|confirm)$/.test(t0);\n"
     "    const no = /^(?:n|no|nope|cancel|stop|don'?t|do not)$/.test(t0);\n"
     "    if (yes || no) {\n"
     "      const p = emailPending; emailPending = null;\n"
     "      if (no) return wrap([{ text: notice('Okay, I did not send the email to ' + p.to + '.'), error: false }]);\n"
     "      const r = await native('email_send', p);\n"
     "      return wrap([{ text: notice(r.text || 'Done.'), error: !r.ok }]);\n"
     "    }\n"
     "    emailPending = null;   // any other message cancels it, so a stray \"ok\" can never send\n"
     "  }\n"
     "  if (S.instantCommands) {"),
    ("cr has code", True,
     "    const hasPw = async () => (await ev(\"[...document.querySelectorAll('input[type=password]')].some((x) => x.offsetParent !== null)\")) === true;",
     "    const hasPw = async () => (await ev(\"[...document.querySelectorAll('input[type=password]')].some((x) => x.offsetParent !== null)\")) === true;\n"
     "    const hasCode = async () => (await ev(\"!!document.querySelector('input[autocomplete=one-time-code],input[name*=code],input[id*=code],input[name*=otp],input[id*=otp],input[inputmode=numeric]')\")) === true;"),
    ("cr otp early", True,
     "      await ev(CR_PREP); await sleep(700);\n      if (!(await typeInto('user', cr.data.email))) return 'noform';",
     "      await ev(CR_PREP); await sleep(700);\n      if (!(await hasPw()) && (await hasCode())) return 'otp';   // the page moved to an email code: never use it\n      if (!(await typeInto('user', cr.data.email))) return 'noform';"),
    ("cr otp wait", True,
     "        if (!(await hasPw())) return (await ev(CR_STATE)) === 'challenge' ? 'challenge' : 'noform';",
     "        if (!(await hasPw())) return (await hasCode()) ? 'otp' : ((await ev(CR_STATE)) === 'challenge' ? 'challenge' : 'noform');"),
    ("cr otp after", True,
     "        await sleep(750); if (cap.bodies.length) return '';",
     "        await sleep(750); if (cap.bodies.length) return '';\n"
     "        { const o2 = await ev(\"(() => ({ pw: !!document.querySelector('input[type=password]') }))()\"); if (o2 && !o2.pw && (await hasCode())) return 'otp'; }   // a code form after the password: never use it"),
    ("cr otp msg 1", True,
     '  if (r.error === \'challenge\') { await native(\'cr_visible\', { url: crBase() + \'/login\' }); return bad("Crunchyroll showed a security check that can\'t',
     '  if (r.error === \'otp\') { await native(\'cr_visible\', { url: crBase() + \'/login\' }); return bad("Crunchyroll asked for a one-time email code. I never use that code. I sign in with the saved password only. I opened a window: sign in with the password there once, close it, then ask me again."); }\n'
     '  if (r.error === \'challenge\') { await native(\'cr_visible\', { url: crBase() + \'/login\' }); return bad("Crunchyroll showed a security check that can\'t'),
    ("cr otp msg 2", True,
     "  if (r.error === 'challenge') { await native('cr_visible', { url: crBase() + '/login' }); return bad('Crunchyroll showed a security check. I opened",
     "  if (r.error === 'otp') { await native('cr_visible', { url: crBase() + '/login' }); return bad(\"Crunchyroll asked for a one-time email code. I never use that code. I sign in with the saved password only. I opened a window: sign in with the password there once, close it, then ask me again.\"); }\n"
     "  if (r.error === 'challenge') { await native('cr_visible', { url: crBase() + '/login' }); return bad('Crunchyroll showed a security check. I opened"),
    ("email stale yes", True,
     "  history = history.map((m) => ({ role: m.role, content: stripNotice(m.content).slice(0, 300) }));",
     "  if (!emailPending && /^(?:y|yes|yeah|yep|send|send it|confirm)$/i.test(text.trim())) return wrap([{ text: notice('There is no email waiting to be sent. Ask me to email someone first.'), error: false }]);\n"
     "  history = history.map((m) => ({ role: m.role, content: stripNotice(m.content).slice(0, 300) }));"),
    ("update js", True,
     "window.raphael = api;",
     UPDATE_JS + "api.appVersion = APP_VERSION;\napi.updateCheck = updateCheck;\nwindow.raphael = api;"),
    ("update ui", True,
     '    <p class="hint">Apps, timers, notes, volume and similar commands skip the model so they respond immediately. Turn off to let the AI handle everything.</p>',
     '    <p class="hint">Apps, timers, notes, volume and similar commands skip the model so they respond immediately. Turn off to let the AI handle everything.</p>\n' + UPDATE_UI),
    ("drawer handlers", True,
     "$('resetBtn').onclick = async () => { fill(await api.resetSettings()); fillVoices(); };",
     DRAWER_HANDLERS + DEVICE_HANDLERS + "$('resetBtn').onclick = async () => { fill(await api.resetSettings()); fillVoices(); };"),
    ("device ui", True,
     '<section data-tab="general">\n    <label>Wake word',
     '<section data-tab="general">\n' + DEVICE_UI + '    <label>Wake word'),
    ("device notice", True,
     "api.updateCheck = updateCheck;",
     DEVICE_NOTICE + "api.updateCheck = updateCheck;"),
    ("backup js", True,
     "$('testBtn').onclick = async () => { $('testOut').textContent = 'Testing…'; const r = await api.testAI(); $('testOut').textContent = r.text; };",
     "$('testBtn').onclick = async () => { $('testOut').textContent = 'Testing…'; const r = await api.testAI(); $('testOut').textContent = r.text; };\n" + BACKUP_JS),
    # ---- overnight fixes: full screen, chat refresh, email subject, anime check ----
    # The top bar used to tuck away in full screen, so Settings and New chat were
    # out of reach. It now stays where it is.
    ("fullscreen bar", True,
     r"""// Full screen: button, F11, and a header that tucks away (hover the top edge to bring it back).
(() => {
  const bar = $('bar'), btn = $('fsBtn'), ico = $('fsIco'); let fs = false, hideT = 0;
  const OUT = 'M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4', IN = 'M6 2v4H2M14 6h-4V2M10 14v-4h4M2 10h4v4';
  const detect = () => !!document.fullscreenElement || (innerWidth >= screen.width - 1 && innerHeight >= screen.height - 1 && screen.height > 400);
  const show = (on) => { clearTimeout(hideT); bar.classList.toggle('show', on); };
  const sync = () => {
    const f = detect(); if (f === fs) return; fs = f;
    document.body.classList.toggle('fs', f); ico.setAttribute('d', f ? IN : OUT);
    btn.title = f ? 'Exit full screen (F11 / Esc)' : 'Full screen (F11)';
    if (f) { show(true); hideT = setTimeout(() => { if (!bar.matches(':hover') && !bar.contains(document.activeElement)) show(false); }, 2200); } else show(false);
  };
  const toggle = () => { try { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); } catch (e) {} };
  btn.onclick = toggle;
  document.addEventListener('keydown', (e) => { if (e.key === 'F11') { e.preventDefault(); toggle(); } });
  document.addEventListener('fullscreenchange', sync); addEventListener('resize', sync);
  document.addEventListener('mousemove', (e) => { if (!fs) return; if (e.clientY <= 8) show(true); else if (e.clientY > 80 && !bar.contains(document.activeElement)) show(false); }, { passive: true });
  bar.addEventListener('focusin', () => { if (fs) show(true); });
  sync();
})();""",
     r"""// Full screen: the button and F11 switch it. The top bar stays where it is,
// so Settings, New chat and the tabs are always one click away.
(() => {
  const btn = $('fsBtn'), ico = $('fsIco'); let fs = false;
  const OUT = 'M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4', IN = 'M6 2v4H2M14 6h-4V2M10 14v-4h4M2 10h4v4';
  const sync = () => {
    const f = !!document.fullscreenElement; if (f === fs) return; fs = f;
    document.body.classList.toggle('fs', f); ico.setAttribute('d', f ? IN : OUT);
    btn.title = f ? 'Exit full screen (F11 / Esc)' : 'Full screen (F11)';
  };
  const toggle = () => { try { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); } catch (e) {} };
  btn.onclick = toggle;
  document.addEventListener('keydown', (e) => { if (e.key === 'F11') { e.preventDefault(); toggle(); } });
  document.addEventListener('fullscreenchange', sync);
  sync();
})();"""),
    # "New chat" did nothing while Raphael was thinking. Now it always works: the
    # reload drops the old turn, which is what a new chat means.
    ("new chat anytime", True,
     r"""$('clearBtn').onclick = () => { if (!busy) { chatHist = []; location.reload(); } };""",
     r"""$('clearBtn').onclick = () => { chatHist = []; busy = false; location.reload(); };   // works even while Raphael is thinking; the reload drops the old turn"""),
    # A failed turn left busy=true, so the chat stayed locked. Release it, and say
    # what happened.
    ("chat unlock", True,
     r"""async function submit(text, fromVoice = false) {
  text = text.trim(); if (!text || busy) return;
  busy = true; view('chat'); addMsg('user', text);
  const typing = addMsg('bot', 'Thinking…', 'typing');
  const r = await api.send({ text, history: chatHist.slice(-10) });
  typing.remove();
  r.replies.forEach((x) => addMsg('bot', x.text, x.error ? 'err' : ''));
  const said = r.replies.map((x) => x.text).join(' ');
  chatHist.push({ role: 'user', content: text }, { role: 'assistant', content: said });
  if (S.speakMode === 'always' || (S.speakMode === 'voiceOnly' && fromVoice)) speak(said);
  busy = false;
}""",
     r"""async function submit(text, fromVoice = false) {
  text = text.trim(); if (!text || busy) return;
  busy = true; view('chat'); addMsg('user', text);
  const typing = addMsg('bot', 'Thinking…', 'typing');
  try {
    const r = await api.send({ text, history: chatHist.slice(-10) });
    typing.remove();
    (r.replies || []).forEach((x) => addMsg('bot', x.text, x.error ? 'err' : ''));
    const said = (r.replies || []).map((x) => x.text).join(' ');
    chatHist.push({ role: 'user', content: text }, { role: 'assistant', content: said });
    if (S.speakMode === 'always' || (S.speakMode === 'voiceOnly' && fromVoice)) speak(said);
  } catch (e) {
    typing.remove();
    addMsg('bot', 'I could not finish that: ' + (e && e.message ? e.message : e), 'err');
  } finally { busy = false; }   // a failed turn must not lock the chat
}"""),
    # "name@x.com, saying hello" put the comma into the body. Drop it.
    ("email comma", True,
     r"""    const rest = String(m[2] || '').trim();""",
     r"""    const rest = String(m[2] || '').replace(/^\s*[,;:]\s*/, '').trim();   // "saying hello" can come after a comma too"""),
    # "saying hello" is the text of the email, never the subject.
    ("email saying", True,
     r"""    if (!subject && /^\s*about\b/i.test(rest)) subject =""",
     r"""    if (/^\s*(?:saying|to\s+say|that\s+says)\b/i.test(rest)) subject = '';   // "saying ..." is the text only, never a subject
    if (!subject && /^\s*about\b/i.test(rest)) subject ="""),
    # The model sometimes fills both subject and body with the same words. When
    # the user said "saying ...", keep the subject empty.
    ("email tool subject", True,
     r"""    to = String(to || '').trim(); subject = String(subject || '').trim(); body = String(body || '').trim();
    if (PLAT !== 'darwin') return bad('Email works on Mac only for now.');""",
     r"""    to = String(to || '').trim(); subject = String(subject || '').trim(); body = String(body || '').trim();
    const said = String(window.__raphLastUser || '');
    if (subject && body && !/\bsubject\b/i.test(said) && /(?:\bsaying|\bto say|\bthat says)\b/i.test(said)) {
      const flat = (x) => String(x).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
      const s2 = flat(subject), b2 = flat(body);
      if (s2 && b2 && (s2 === b2 || (' ' + b2 + ' ').includes(' ' + s2 + ' '))) subject = '';   // the model repeated the text as a subject
    }
    if (PLAT !== 'darwin') return bad('Email works on Mac only for now.');"""),
    ("exec remembers text", True,
     r"""async function exec(actions, userText = null) {          // userText set => LLM-proposed actions, so gate them
  const out = []; let dropped = 0;""",
     r"""async function exec(actions, userText = null) {          // userText set => LLM-proposed actions, so gate them
  window.__raphLastUser = userText || '';                 // send_email reads it, to tell "saying ..." from a subject
  const out = []; let dropped = 0;"""),
    # The Crunchyroll check counted episodes one show after another, so fifteen
    # shows took a long time. Six at a time, and no request can hang.
    ("cr faster count", True,
     r"""    // How many? Count aired, unwatched episodes of that season from the episode you're up to (best effort).
    if (cap.token && cap.acct) for (const f of found.slice(0, 15)) {
      try {
        if (!f.season) continue;
        const eps = await get(`/content/v2/cms/seasons/${encodeURIComponent(f.season)}/episodes?locale=en-US`);
        const list = (eps && Array.isArray(eps.data)) ? eps.data : []; if (!list.length) continue;
        const ph = await get(`/content/v2/${encodeURIComponent(cap.acct)}/playheads?content_ids=${list.map((e) => e.id).join(',')}&locale=en-US`);
        const done = new Set(((ph && ph.data) || []).filter((x) => x.fully_watched).map((x) => x.content_id));
        const aired = list.filter((e) => { const d = Date.parse(e.episode_air_date || e.availability_starts || ''); return !d || d <= Date.now(); });
        const todo = aired.filter((e) => !done.has(e.id) && (!isFinite(f.from) || !isFinite(Number(e.sequence_number)) || Number(e.sequence_number) >= f.from));
        f.count = Math.max(1, todo.length);
      } catch {}
    }""",
     r"""    // How many? Count aired, unwatched episodes of that season from the episode you're up to (best effort).
    // Six shows at a time. One after another, fifteen shows made the check feel stuck.
    if (cap.token && cap.acct) {
      const shows = found.slice(0, 15), one = async (f) => {
        try {
          if (!f.season) return;
          const eps = await get(`/content/v2/cms/seasons/${encodeURIComponent(f.season)}/episodes?locale=en-US`);
          const list = (eps && Array.isArray(eps.data)) ? eps.data : []; if (!list.length) return;
          const ph = await get(`/content/v2/${encodeURIComponent(cap.acct)}/playheads?content_ids=${list.map((e) => e.id).join(',')}&locale=en-US`);
          const done = new Set(((ph && ph.data) || []).filter((x) => x.fully_watched).map((x) => x.content_id));
          const aired = list.filter((e) => { const d = Date.parse(e.episode_air_date || e.availability_starts || ''); return !d || d <= Date.now(); });
          const todo = aired.filter((e) => !done.has(e.id) && (!isFinite(f.from) || !isFinite(Number(e.sequence_number)) || Number(e.sequence_number) >= f.from));
          f.count = Math.max(1, todo.length);
        } catch {}
      };
      for (let i = 0; i < shows.length; i += 6) await Promise.all(shows.slice(i, i + 6).map(one));
    }"""),
    ("cr get timeout", True,
     r"""    const get = (path) => ev(`fetch(${JSON.stringify(base + path)}, { headers: { Authorization: ${JSON.stringify(cap.token)} } }).then((r) => r.ok ? r.json() : null).catch(() => null)`);""",
     r"""    const get = (path) => ev(`fetch(${JSON.stringify(base + path)}, { headers: { Authorization: ${JSON.stringify(cap.token)} }, signal: AbortSignal.timeout(7000) }).then((r) => r.ok ? r.json() : null).catch(() => null)`);"""),
    ("cr faster settle", True,
     r"""    const settle = async (ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (cap.bodies.length) return 'ok'; const s = await ev(CR_STATE); if (s) return s; await sleep(500); } return 'timeout'; };""",
     r"""    const settle = async (ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (cap.bodies.length) return 'ok'; const s = await ev(CR_STATE); if (s) return s; await sleep(250); } return 'timeout'; };"""),
    ("cr faster close", True,
     r"""  } finally { try { await Promise.race([c.send('Browser.close'), new Promise((r) => setTimeout(r, 3000))]); } catch {} c.close(); }   // clean exit so the sign-in cookie is saved""",
     r"""  } finally { try { await Promise.race([c.send('Browser.close'), new Promise((r) => setTimeout(r, 1200))]); } catch {} c.close(); }   // clean exit so the sign-in cookie is saved"""),
    ("cr test text", True,
     r"""(this can take a few minutes)'; const r = await crunchyCheck();""",
     r"""(usually well under a minute)'; const r = await crunchyCheck();"""),
    ("cr nodata text", True,
     r"""  return bad("I couldn't read your Crunchyroll watchlist this time" + (r.msg ? ' (' + r.msg + ')' : '') + '. Try again in a moment.');""",
     r"""  if (r.error === 'nodata') return bad("Crunchyroll's watchlist page did not finish loading this time, so I stopped. Try again in a moment. If it keeps happening, sign in once in Settings, Apps, Crunchyroll.");
  return bad("I couldn't read your Crunchyroll watchlist this time" + (r.msg ? ' (' + r.msg + ')' : '') + '. Try again in a moment.');"""),
    # The counting step becomes a small function, so it can be tested with made-up
    # shows and no network.
    ("cr count fn", True,
     r"""    // How many? Count aired, unwatched episodes of that season from the episode you're up to (best effort).
    // Six shows at a time. One after another, fifteen shows made the check feel stuck.
    if (cap.token && cap.acct) {
      const shows = found.slice(0, 15), one = async (f) => {
        try {
          if (!f.season) return;
          const eps = await get(`/content/v2/cms/seasons/${encodeURIComponent(f.season)}/episodes?locale=en-US`);
          const list = (eps && Array.isArray(eps.data)) ? eps.data : []; if (!list.length) return;
          const ph = await get(`/content/v2/${encodeURIComponent(cap.acct)}/playheads?content_ids=${list.map((e) => e.id).join(',')}&locale=en-US`);
          const done = new Set(((ph && ph.data) || []).filter((x) => x.fully_watched).map((x) => x.content_id));
          const aired = list.filter((e) => { const d = Date.parse(e.episode_air_date || e.availability_starts || ''); return !d || d <= Date.now(); });
          const todo = aired.filter((e) => !done.has(e.id) && (!isFinite(f.from) || !isFinite(Number(e.sequence_number)) || Number(e.sequence_number) >= f.from));
          f.count = Math.max(1, todo.length);
        } catch {}
      };
      for (let i = 0; i < shows.length; i += 6) await Promise.all(shows.slice(i, i + 6).map(one));
    }""",
     r"""    // How many? Count aired, unwatched episodes of that season from the episode you're up to (best effort).
    if (cap.token && cap.acct) await crCountShows(found, cap.acct, get);"""),
    ("cr count helper", True,
     r"""async function crRun(wsUrl, wantProfile, wantRails) {""",
     r"""// Count aired, unwatched episodes for up to fifteen shows, six at a time. One
// after another, fifteen shows made the check feel stuck.
async function crCountShows(found, acct, get) {
  const shows = found.slice(0, 15), one = async (f) => {
    try {
      if (!f.season) return;
      const eps = await get(`/content/v2/cms/seasons/${encodeURIComponent(f.season)}/episodes?locale=en-US`);
      const list = (eps && Array.isArray(eps.data)) ? eps.data : []; if (!list.length) return;
      const ph = await get(`/content/v2/${encodeURIComponent(acct)}/playheads?content_ids=${list.map((e) => e.id).join(',')}&locale=en-US`);
      const done = new Set(((ph && ph.data) || []).filter((x) => x.fully_watched).map((x) => x.content_id));
      const aired = list.filter((e) => { const d = Date.parse(e.episode_air_date || e.availability_starts || ''); return !d || d <= Date.now(); });
      const todo = aired.filter((e) => !done.has(e.id) && (!isFinite(f.from) || !isFinite(Number(e.sequence_number)) || Number(e.sequence_number) >= f.from));
      f.count = Math.max(1, todo.length);
    } catch {}
  };
  for (let i = 0; i < shows.length; i += 6) await Promise.all(shows.slice(i, i + 6).map(one));
}
async function crRun(wsUrl, wantProfile, wantRails) {"""),
    ("cr count exposed", True,
     r"""window.__cr = { refresh: crRefresh, check: crunchyCheck, native, pending: () => crPending, take: (text) => { const n = crPending; crPending = null; return n ? crPick(text, n) : null; } };""",
     r"""window.__cr = { refresh: crRefresh, check: crunchyCheck, count: crCountShows, native, pending: () => crPending, take: (text) => { const n = crPending; crPending = null; return n ? crPick(text, n) : null; } };"""),
    # The base style hid the bar in full screen; the new style overrode it. One
    # owner is enough, so the old rules go.
    ("fullscreen css", True,
     r"""body.fs #bar{position:fixed;left:0;right:0;top:0;z-index:4;background:linear-gradient(180deg,rgba(3,7,13,.95),rgba(3,7,13,.78));transform:translateY(-102%);transition:transform .22s ease}
body.fs #bar.show{transform:none}""",
     r"""/* In full screen the top bar stays in place, so Settings and New chat are always there. */"""),
    # "example@gmail.com, saying hello" kept the comma in the address.
    ("email to strip", True,
     r"""    to = String(to || '').trim(); subject = String(subject || '').trim(); body = String(body || '').trim();""",
     r"""    to = String(to || '').trim().replace(/^[,;:]+|[,;:]+$/g, ''); subject = String(subject || '').trim(); body = String(body || '').trim();   // a comma after the address is not part of it"""),
    # The check used to open a Crunchyroll page by itself. Now it points to a
    # button in Settings, so no page appears unless the user asks for it.
    ("cr signin helper", True,
     r"""const openCrSettings = () => { openSettings(true); const t = document.querySelector('#tabs button[data-tab="apps"]'); if (t) t.click(); };""",
     r"""const openCrSettings = () => { openSettings(true); const t = document.querySelector('#tabs button[data-tab="apps"]'); if (t) t.click(); };
const crSignInFirst = (why) => { openCrSettings(); return bad(why + ' Open Settings, Apps, Crunchyroll, press Open login page, and sign in there once. Then ask me again.'); };"""),
    ("cr login button", True,
     r"""    <div class="drawer-actions"><button id="crSave">Save login</button><button id="crTest">Check watchlist</button><button id="crRec">What should I watch?</button><button id="crClear" class="ghost">Forget login</button></div>""",
     r"""    <div class="drawer-actions"><button id="crSave">Save login</button><button id="crTest">Check watchlist</button><button id="crRec">What should I watch?</button></div>
    <div class="drawer-actions"><button id="crLogin" class="ghost">Open login page</button><button id="crClear" class="ghost">Forget login</button></div>"""),
    ("cr login js", True,
     r"""$('crTest').onclick = async () => { $('crStatus').textContent = 'Checking your watchlist… (usually well under a minute)'; const r = await crunchyCheck(); $('crStatus').textContent = r.text; };""",
     r"""$('crTest').onclick = async () => { $('crStatus').textContent = 'Checking your watchlist… (usually well under a minute)'; const r = await crunchyCheck(); $('crStatus').textContent = r.text; };
$('crLogin').onclick = async () => {
  $('crStatus').textContent = 'Opening the Crunchyroll login page...';
  const r = await native('cr_visible', { url: crBase() + '/login' });
  $('crStatus').textContent = r.ok ? 'Sign in with your saved password, close that window, then press Check watchlist.' : (r.text || 'Could not open the login page.');
};"""),
    ("cr no window 1", True,
     r"""  if (r.error === 'stuck') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Signing in to Crunchyroll didn't go through in the background (it may be blocking automated sign-ins), so I opened a window. Sign in there once, close it, then ask me again."); }
  if (r.error === 'otp') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Crunchyroll asked for a one-time email code. I never use that code. I sign in with the saved password only. I opened a window: sign in with the password there once, close it, then ask me again."); }
  if (r.error === 'challenge') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Crunchyroll showed a security check that can't be passed in the background, so I opened a window. Sign in there once, close it, then ask me again."); }""",
     r"""  if (r.error === 'stuck') return crSignInFirst("Signing in to Crunchyroll didn't go through in the background.");
  if (r.error === 'otp') return crSignInFirst('Crunchyroll asked for a one-time email code. I never use that code; I sign in with the saved password only.');
  if (r.error === 'challenge') return crSignInFirst('Crunchyroll showed a security check that cannot be passed in the background.');"""),
    ("cr no window 2", True,
     r"""  if (r.error === 'stuck') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Signing in didn't go through, so I opened a window. Sign in there once, close it, then ask me again."); }
  if (r.error === 'otp') { await native('cr_visible', { url: crBase() + '/login' }); return bad("Crunchyroll asked for a one-time email code. I never use that code. I sign in with the saved password only. I opened a window: sign in with the password there once, close it, then ask me again."); }
  if (r.error === 'challenge') { await native('cr_visible', { url: crBase() + '/login' }); return bad('Crunchyroll showed a security check. I opened a window: sign in there once, close it, then ask me again.'); }""",
     r"""  if (r.error === 'stuck') return crSignInFirst("Signing in didn't go through.");
  if (r.error === 'otp') return crSignInFirst('Crunchyroll asked for a one-time email code. I never use that code; I sign in with the saved password only.');
  if (r.error === 'challenge') return crSignInFirst('Crunchyroll showed a security check.');"""),
)

# The app settings line. It is the only line with the brain, the model and the
# address together: the file also has url: '...' inside browser tools, and the
# Python helper keeps its own local address.
SETTINGS = re.compile(
    r"(?m)^(?P<indent>[ \t]*)backend: '(?P<backend>[a-z]+)', "
    r"model: '(?P<model>[^']*)', url: '(?P<url>[^']*)'")


def read_text(path):
    """Read a file and remember its encoding. PowerShell files are often UTF-16."""
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def main(argv):
    parser = argparse.ArgumentParser(
        prog="prepare-app.py",
        description="Prepare an existing Raphael app file for the online brain.",
        epilog="It writes a new file next to the old one. The old file is not touched.")
    parser.add_argument("file", help="canonraph-macOS.py or canonraph-Windows.ps1")
    parser.add_argument("--url", default="",
                        help="your server address, for example https://name.onrender.com")
    parser.add_argument("--in-place", action="store_true",
                        help="change the file itself, with no copy")
    parser.add_argument("--version", default="",
                        help="the version the app shows and offers to update from, for example 1.2.0")
    parser.add_argument("--print-output", action="store_true",
                        help="print only the path of the new file, for scripts")
    args = parser.parse_args(argv[1:])

    src = pathlib.Path(args.file)
    if not src.is_file():
        print("ERROR: I cannot find %s" % src)
        return 1
    url = args.url.strip().rstrip("/")
    if url and not url.startswith(("http://", "https://")):
        print("ERROR: the address must start with http:// or https://")
        return 1
    if url.startswith("http://") and not url.startswith(("http://localhost", "http://127.")):
        print("WARNING: this address is not https. Others on the network can read the traffic.")

    try:
        text, encoding = read_text(src)
    except Exception as e:
        print("ERROR: I cannot read %s (%s)" % (src, e))
        return 1

    # 1. The screens and the header. A required miss stops everything.
    missing, done = [], []
    eol = "\r\n" if "\r\n" in text else "\n"
    is_ps1 = src.suffix.lower() == ".ps1"
    for name, required, old, new in CHANGES:
        if is_ps1 and name in MAC_ONLY:
            done.append((name, "Mac only"))
            continue
        # The update block carries the version, and the step below stamps it, so
        # its own text changes. Use a marker instead of an exact match.
        if name == "update js" and "api.updateCheck = updateCheck" in text:
            done.append((name, "already"))
            continue
        # Later entries edit lines inside this block (the OTP line, the chip
        # filter), so the block text never matches again. Use its first line.
        if name == "help fn" and "async function crunchyRecommend" in text:
            done.append((name, "already"))
            continue
        if eol != "\n":
            old = old.replace("\n", eol)
            new = new.replace("\n", eol)
        if new and new in text:
            done.append((name, "already"))
            continue
        count = text.count(old)
        if not new and count == 0:
            done.append((name, "already gone"))
        elif count == 1:
            text = text.replace(old, new)
            done.append((name, "changed" if new else "removed"))
        elif required:
            missing.append((name, count))
        else:
            done.append((name, "not in this file"))

    # 2. The settings line: the online brain becomes the default, and a new
    #    address replaces the old one. One change owns the whole line.
    m = SETTINGS.search(text)
    if not m:
        missing.append(("app settings", 0))
    else:
        old_url = m.group("url")
        new_url = url or old_url
        # A local address is Ollama on this computer, so say so.
        brain = "ollama" if new_url.startswith(("http://localhost", "http://127.", "http://[::1]")) else "hosted"
        line = "%sbackend: '%s', model: '%s', url: '%s'" % (
            m.group("indent"), brain, m.group("model"), new_url)
        done.append(("online default", "already" if line == m.group(0) else "changed"))
        text = text[:m.start()] + line + text[m.end():]
        if not url:
            address = ("kept", new_url)
        elif old_url == new_url:
            address = ("already", new_url)
        else:
            address = ("changed", new_url)

    # 3. Stamp the version. A rebuild on a ready file updates the old number.
    version = (args.version or "1.0.0").strip().lstrip("vV") or "1.0.0"
    m = re.search(r"(?m)^const APP_VERSION = '([^']*)';", text)
    if not m:
        missing.append(("app version", 0))
    else:
        if m.group(1) != version:
            text = text[:m.start(1)] + version + text[m.end(1):]
        done.append(("app version", version))

    if missing:
        print("ERROR: this file is not the version I know. Nothing was written.")
        for name, count in missing:
            print("  %-16s found %d time(s), expected 1" % (name, count))
        return 1

    stem = src.stem[:-6] if src.stem.endswith("-ready") else src.stem
    out = src if args.in_place else src.with_name(stem + "-ready" + src.suffix)

    # Windows PowerShell 5.1 reads a .ps1 with no byte-order mark as ANSI, so
    # quotes and dashes come out garbled. The mark fixes it, and PowerShell 7
    # and Python ignore it.
    data = text.encode(encoding)
    written = encoding
    if out.suffix.lower() == ".ps1" and encoding == "utf-8" and any(ord(c) > 127 for c in text):
        data = b"\xef\xbb\xbf" + data
        written = "utf-8 with a byte-order mark, for Windows PowerShell"
    out.write_bytes(data)

    if args.print_output:
        print(out)
        return 0

    print("Wrote %s (%s)" % (out, written))
    for name, state in done:
        print("  %-16s %s" % (name, state))
    print("  %-16s %s %s" % ("server address", address[0], address[1]))
    print()
    if url:
        print("Next: run the new file. It opens in the chat, with no setup screen.")
    else:
        print("No --url given, so the app keeps its address: %s" % address[1])
        if address[1].startswith(("http://localhost", "http://127.")):
            print("Add your address in Settings, or run this again with --url.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
