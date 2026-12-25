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


 37. Icons: every emoji and symbol in the app is a custom-made PNG from
     assets/icons, drawn by tools/make-icons.py. Line icons take the theme
     color; the habit and mood pictures are full color.
 38. Chat recovery: on startup Raphael asks whether to recover the last
     conversation or start fresh. Recover restores the messages and the chat
     history; Start fresh clears them. It no longer keeps a chat silently.
 39. Theme at startup: the look is saved beside the other browser data and
     applied before the first paint, so a new chat or reload never flashes
     the default theme.


The email, calendar and news services are Python, so only the Mac file gets
them. The Windows file gets their buttons, and says they work on Mac only.

The local Ollama helper keeps its own address, so the fallback still works.

If a required line is missing, it stops and writes nothing. That means your
file is a different version, and I need to see it.
"""

import argparse
import base64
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
.swatches{flex-wrap:wrap}
.swatches button.on{border-color:#fff;box-shadow:0 0 14px var(--c)}
.user .bubble,.primary,#nav button.on,.tabs button.on,#devLock .lockrow button,.send,.qs-chip.on{color:var(--on)}
#quickstart{margin-top:18px;display:flex;flex-direction:column;gap:10px;align-items:center;padding:14px 18px;background:var(--glass);border:1px solid var(--line);border-radius:18px;max-width:min(640px,92vw);box-shadow:0 10px 34px rgba(0,0,0,.22)}
#quickstart[hidden]{display:none}
.qs-row{display:flex;align-items:center;gap:10px;flex-wrap:wrap;justify-content:center}
.qs-label{font:600 10px var(--disp);letter-spacing:.22em;text-transform:uppercase;color:var(--a);min-width:44px;text-align:right}
#qsThemes{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}
#qsThemes button{width:22px;height:22px;border-radius:50%;border:2px solid transparent;background:radial-gradient(circle at 35% 30%,#fff,var(--c) 55%);cursor:pointer;padding:0}
#qsThemes button.on{border-color:var(--text);box-shadow:0 0 10px var(--c)}
#qsVoices{display:flex;gap:6px;flex-wrap:wrap;justify-content:center}
.qs-chip{background:none;border:1px solid var(--line);border-radius:99px;padding:4px 12px;font-size:12px;cursor:pointer;color:var(--dim);transition:.16s}
.qs-chip:hover{color:var(--text);border-color:var(--a)}
.qs-chip.on{background:linear-gradient(135deg,var(--a),var(--b));border-color:transparent;font-weight:600}
.qs-links{gap:14px;margin-top:2px}
.qs-link{background:none;border:0;padding:2px 0;font-size:12px;color:var(--dim);text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.qs-link:hover{color:var(--a)}
html[data-theme=daylight]{color-scheme:light}
html[data-theme=daylight] body{background:#e2e9f1;color:#16212d}
html[data-theme=daylight] #empty p{text-shadow:none}
html[data-theme=daylight] #empty h1{text-shadow:0 0 24px color-mix(in srgb,var(--a) 25%,transparent)}
html[data-theme=daylight] .gold{background:linear-gradient(180deg,var(--a),var(--b));-webkit-background-clip:text;background-clip:text;color:transparent}
html[data-theme=daylight] .hud{color:rgba(22,33,45,.32);text-shadow:none}
html[data-theme=daylight] #drawer{background:linear-gradient(180deg,rgba(250,252,255,.97),rgba(230,237,246,.97));box-shadow:-30px 0 80px rgba(30,45,70,.22)}
html[data-theme=daylight] #drawer input:not([type=range]):not([type=checkbox]),html[data-theme=daylight] #drawer textarea,html[data-theme=daylight] #drawer select{background:rgba(255,255,255,.92);border-color:rgba(22,33,45,.16);color:#16212d}
html[data-theme=daylight] #drawer label.check{border-color:rgba(22,33,45,.12);background:rgba(255,255,255,.6)}
html[data-theme=daylight] #drawer .hint{color:#526274}
html[data-theme=daylight] .bot .bubble{box-shadow:0 4px 18px rgba(30,45,70,.12)}
html[data-theme=daylight] .bubble.err{color:#b42318;border-color:#e5484d}
html[data-theme=daylight] .swatches button.on{border-color:#16212d;box-shadow:0 0 0 2px #fff,0 0 10px var(--c)}
html[data-theme=daylight] #qsThemes button.on{border-color:#16212d}
html[data-theme=daylight] .icon{color:#9a3412}
html[data-theme=daylight] .drawer-actions button{background:rgba(255,255,255,.72)}
html[data-theme=daylight] .chip{background:rgba(255,255,255,.78)}
html[data-theme=daylight] .hint code{background:rgba(22,33,45,.08)}
html[data-theme=daylight] #composer{box-shadow:0 6px 24px rgba(30,45,70,.12)}
html[data-theme=daylight] textarea::placeholder,html[data-theme=daylight] input::placeholder{color:#7a8a9c}
html[data-theme=daylight] #timers .timer{box-shadow:0 2px 10px rgba(30,45,70,.12)}
html[data-theme=daylight] #quickstart{box-shadow:0 10px 30px rgba(30,45,70,.14)}
html[data-theme=daylight] .whatsnew{color:#16212d}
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

def _gm_headers(raw):
    import email as emaillib
    from email.header import decode_header, make_header
    m = emaillib.message_from_bytes(raw or b'')
    subj = str(make_header(decode_header(m.get('Subject') or '(no subject)'))).strip() or '(no subject)'
    frm = str(make_header(decode_header(m.get('From') or ''))).strip()
    name = frm.split('<')[0].strip().strip('"') or frm
    return subj, name, frm

def _gm_body(raw):
    import email as emaillib, html as _html
    m = emaillib.message_from_bytes(raw or b'')
    parts = []
    if m.is_multipart():
        for p in m.walk():
            if p.get_content_type() == 'text/plain' and 'attachment' not in str(p.get('Content-Disposition') or ''):
                try: parts.append(p.get_payload(decode=True).decode(p.get_content_charset() or 'utf-8', 'replace'))
                except Exception: pass
        if not parts:
            for p in m.walk():
                if p.get_content_type() == 'text/html':
                    try: parts.append(p.get_payload(decode=True).decode(p.get_content_charset() or 'utf-8', 'replace')); break
                    except Exception: pass
    else:
        try: parts.append(m.get_payload(decode=True).decode(m.get_content_charset() or 'utf-8', 'replace'))
        except Exception: pass
    txt = re.sub(r'<(script|style)\b.*?</\1>', ' ', ' '.join(parts), flags=re.S | re.I)
    txt = re.sub(r'<[^>]+>', ' ', txt)
    return re.sub(r'\s+', ' ', _html.unescape(txt)).strip()

def _gm_err(e):
    s = str(e)
    if re.search(r'535|authentication|credentials|Username and Password not accepted', s, re.I):
        return 'Gmail did not accept the saved login. Make a new app password in your Google account, then save it under Settings, Apps, Gmail.'
    if re.search(r'timed? ?out|timeout|getaddrinfo|Name or service|nodename', s, re.I):
        return "I couldn't reach Gmail. Check your internet connection."
    return s[:120]

def _gm_headers(raw):
    import email as emaillib
    from email.header import decode_header, make_header
    m = emaillib.message_from_bytes(raw or b'')
    subj = str(make_header(decode_header(m.get('Subject') or '(no subject)'))).strip() or '(no subject)'
    frm = str(make_header(decode_header(m.get('From') or ''))).strip()
    name = frm.split('<')[0].strip().strip('"') or frm
    return subj, name, frm

def _gm_body(raw):
    import email as emaillib, html as _html
    m = emaillib.message_from_bytes(raw or b'')
    parts = []
    if m.is_multipart():
        for p in m.walk():
            if p.get_content_type() == 'text/plain' and 'attachment' not in str(p.get('Content-Disposition') or ''):
                try: parts.append(p.get_payload(decode=True).decode(p.get_content_charset() or 'utf-8', 'replace'))
                except Exception: pass
        if not parts:
            for p in m.walk():
                if p.get_content_type() == 'text/html':
                    try: parts.append(p.get_payload(decode=True).decode(p.get_content_charset() or 'utf-8', 'replace')); break
                    except Exception: pass
    else:
        try: parts.append(m.get_payload(decode=True).decode(m.get_content_charset() or 'utf-8', 'replace'))
        except Exception: pass
    txt = re.sub(r'<(script|style)\b.*?</\1>', ' ', ' '.join(parts), flags=re.S | re.I)
    txt = re.sub(r'<[^>]+>', ' ', txt)
    return re.sub(r'\s+', ' ', _html.unescape(txt)).strip()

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
    except Exception as e: return R(False, 'Gmail did not accept that address and app password. Check both and try again. (' + _gm_err(e) + ')')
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
    to = str(a.get('to') or '').strip().replace(',', ''); subject = str(a.get('subject') or '').strip(); body = str(a.get('body') or '').strip()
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
    except Exception as e: return R(False, "Gmail did not send it: " + _gm_err(e))
    return R(True, 'Sent to %s%s.' % (to, (': ' + subject) if subject else ''))

def _osascript_error(e, app):
    if re.search(r'not authoriz|not allowed|assistive|-1743|-25211', e, re.I): return "macOS blocked %s. Open System Settings > Privacy & Security > Automation, and turn on the switch for the app that runs Raphael under %s." % (app, app)
    if re.search(r'not running|isn.t running|-600|-1728', e, re.I): return '%s is not open. Open it once, then ask me again.' % app
    return "I couldn't reach %s: %s" % (app, (e[:140] or 'unknown error'))

def t_email_inbox(a):
    q = str(a.get('query') or '').strip()
    c = _gm_creds()
    if c:
        try:
            import imaplib
            M = imaplib.IMAP4_SSL('imap.gmail.com', 993, timeout=20); M.login(c[0], c[1]); M.select('INBOX')
            if q:
                raw_q = ('from:' + q) if re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', q) else q
                typ, data = M.search(None, 'X-GM-RAW', '"%s"' % raw_q.replace('"', ''))
            else:
                typ, data = M.search(None, 'UNSEEN')
            all_ids = data[0].split() if data and data[0] else []
            rows = []
            for i in reversed(all_ids[-8:]):
                typ, d = M.fetch(i, '(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM)])')
                raw = d[0][1] if d and d[0] else b''
                subj, name, frm = _gm_headers(raw)
                rows.append((subj, name))
            M.logout()
            if q:
                if not rows: return R(True, 'No Gmail matches "%s".' % q[:60], True)
                shown = ['%s — %s' % (s, n) if n else s for s, n in rows[:6]]
                return R(True, '%d Gmail match%s for "%s". Latest: %s' % (len(all_ids), '' if len(all_ids) == 1 else 'es', q[:60], '; '.join(shown)), True)
            if not rows: return R(True, 'No unread Gmail in your inbox.', True)
            shown = ['%s — %s' % (s, n) if n else s for s, n in rows[:5]]
            return R(True, 'You have %d unread Gmail%s. Latest: %s' % (len(all_ids), '' if len(all_ids) == 1 else 's', '; '.join(shown)), True)
        except Exception as e: return R(False, 'Gmail did not answer: ' + _gm_err(e))
    if q: return R(False, 'Email search needs your Gmail login. Add it under Settings, Apps, Gmail, with a Google app password.')
    r = sh(['osascript', '-e', 'tell application "Mail"\nset text item delimiters to linefeed\nset subs to (subject of messages of inbox whose read status is false)\nreturn subs as text\nend tell'], 25)
    if r.returncode != 0: return R(False, _osascript_error((r.stderr or '').strip(), 'Mail'))
    subs = [x.strip() for x in r.stdout.strip().splitlines() if x.strip()]
    if not subs: return R(True, 'No unread email in your inbox.', True)
    return R(True, 'You have %d unread email%s. Latest: %s' % (len(subs), '' if len(subs) == 1 else 's', '; '.join(subs[:5])), True)

def t_email_read(a):
    q = str(a.get('query') or '').strip()
    if not q: return R(False, 'Which email should I read? Try: read the email from Sam.')
    c = _gm_creds()
    if not c: return R(False, 'Reading Gmail needs your Gmail login. Add it under Settings, Apps, Gmail, with a Google app password.')
    try:
        import imaplib
        M = imaplib.IMAP4_SSL('imap.gmail.com', 993, timeout=20); M.login(c[0], c[1]); M.select('INBOX')
        raw_q = ('from:' + q) if re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', q) else q
        typ, data = M.search(None, 'X-GM-RAW', '"%s"' % raw_q.replace('"', ''))
        all_ids = data[0].split() if data and data[0] else []
        if not all_ids: M.logout(); return R(False, 'I could not find an email matching "%s".' % q[:60])
        typ, d = M.fetch(all_ids[-1], '(BODY.PEEK[])')
        raw = b''
        for part in (d or []):
            if isinstance(part, tuple) and len(part) > 1: raw = part[1]; break
        M.logout()
        subj, name, frm = _gm_headers(raw)
        text = _gm_body(raw)
        if len(text) > 700: text = text[:700].rsplit(' ', 1)[0] + '…'
        return R(True, 'From %s — %s%s' % (name or frm or 'someone', subj, (': ' + text) if text else ' (no text)'), True)
    except Exception as e: return R(False, 'Gmail did not answer: ' + _gm_err(e))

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

_UPDATE_HOSTS = ('github.com', 'objects.githubusercontent.com', 'raphael-host.onrender.com')

def _update_dest(url, version):
    u = urllib.parse.urlparse(url)
    ok = u.scheme == 'https' and (u.hostname or '').lower() in _UPDATE_HOSTS
    if not ok: return None, "That download address is not one I trust."
    ext = '.exe' if u.path.lower().endswith('.exe') else '.dmg'
    safe = re.sub(r'[^0-9A-Za-z._-]', '', version)[:24] or 'new'
    d = os.path.join(os.path.expanduser('~'), 'Downloads'); os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'Raphael-' + safe + ext), None

def _update_fetch(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'raphael-update/1.0'})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest + '.part', 'wb') as f:
        n = 0
        while True:
            b = r.read(1 << 20)
            if not b: break
            n += len(b)
            if n > 300 * 1024 * 1024: raise RuntimeError('The update file is too large.')
            f.write(b)
    os.replace(dest + '.part', dest)

def _app_bundle():
    if not getattr(sys, 'frozen', False): return ''
    p = os.path.abspath(sys.executable)
    for _ in range(3): p = os.path.dirname(p)
    return p if p.endswith('.app') and os.path.isdir(p) else ''

def _install_dmg(dmg, bundle):
    mnt = tempfile.mkdtemp(prefix='raphael-update-')
    old = ''
    try:
        if sh(['hdiutil', 'attach', '-nobrowse', '-noautoopen', '-mountpoint', mnt, dmg], 60).returncode != 0: return False
        apps = [x for x in os.listdir(mnt) if x.endswith('.app')]
        if not apps: return False
        new = bundle + '.new'
        shutil.rmtree(new, ignore_errors=True)
        if sh(['ditto', os.path.join(mnt, apps[0]), new], 180).returncode != 0 or not os.path.isdir(new):
            shutil.rmtree(new, ignore_errors=True); return False
        old = bundle + '.old'
        shutil.rmtree(old, ignore_errors=True)
        os.rename(bundle, old); os.rename(new, bundle)
        return True
    except Exception:
        return False
    finally:
        sh(['hdiutil', 'detach', mnt, '-force'], 30); shutil.rmtree(mnt, ignore_errors=True)
        if old and os.path.isdir(old):
            if not os.path.isdir(bundle):
                try: os.rename(old, bundle)
                except OSError: pass
            if os.path.isdir(old): shutil.rmtree(old, ignore_errors=True)
        if os.path.isdir(bundle): shutil.rmtree(bundle + '.new', ignore_errors=True)

def t_update_install(a):
    url = str(a.get('url') or '').strip(); version = str(a.get('version') or '').strip()
    dest, err = _update_dest(url, version)
    if not dest: return R(False, err)
    try: _update_fetch(url, dest)
    except Exception as e: return R(False, 'The download failed: ' + str(e)[:120])
    if sys.platform == 'darwin':
        bundle, is_dmg = _app_bundle(), dest.lower().endswith('.dmg')
        if bundle and is_dmg and _install_dmg(dest, bundle):
            def relaunch():
                try: subprocess.Popen(['open', '-n', bundle])
                finally: os._exit(0)
            threading.Timer(1.8, relaunch).start()
            return R(True, 'Updated to %s. Raphael is restarting now.' % (version or 'the new version'))
        subprocess.Popen(['open', dest])
        return R(True, 'Downloaded to Downloads and opened the disk image. Drag Raphael into Applications to finish.')
    subprocess.Popen(['open', '-R', dest])
    return R(True, 'Downloaded to Downloads.')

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
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(to)) return bad('I need an email address. Try: email sam@example.com about the trip.');
    if (!body) return bad('I need the text of the email.');
    emailPending = { to, subject, body, at: Date.now() };
    return ok(`Send this email?\nTo: ${to}\nSubject: ${subject || '(none)'}\n\n${body}\n\nReply yes to send it, or no to cancel. Any other message cancels it.`, true);
  } },
  read_inbox: { desc: "List unread Gmail subjects and senders, or search Gmail for a sender, subject or word (query is optional text)", args: ['query'], fn: ({ query }) => nat('email_inbox', query && String(query).trim() ? { query: String(query).trim() } : {}, true) },
  read_email: { desc: "Read the newest Gmail message that matches a sender, subject or word; query is text", args: ['query'], fn: ({ query }) => nat('email_read', { query: String(query || '').trim() }, true) },
  calendar_today: { desc: "List the user's calendar events for today", args: [], fn: () => nat('calendar', {}, true) },
  news: { desc: 'Top world news headlines', args: [], fn: () => nat('news', {}, true) },
  help: { desc: 'List what Raphael can do', args: [], fn: async () => helpText() },"""

HELP_TEXT = r'''function helpText() {
  return ok('Here are a few things I can do. Apps: open Chrome, close Slack, search the web. System: volume, brightness, battery, memory, sleep, lock. Files: find a file, tidy Downloads, screenshot, clipboard. Time: timers, reminders, snooze, schedule. Today: what is on your plate. Focus: start a focus session, pause focus. Habits: add a habit, check off a habit, how are my habits. Journal: write in my journal, read my journal. Notes: take a note, pin a note. Memory: remember a fact. Web: weather, YouTube, top news. Calendar: what is on today. Gmail: read unread mail, search your inbox, read a message, send one after I read it back. Music: play, pause, next. Crunchyroll: new episodes, what to watch. Steam: launch a game. Game helper: play Geometry Dash, stop playing Geometry Dash. Data: export my data. Settings: pick a theme and a voice, press Ctrl K to search everything. Say the words, or type them below.', true);
}
window.__raphPlat = PLAT;
'''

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
  if (/^(?:open|go to|launch|show|check)\s+(?:my\s+)?gmail(?:\s+inbox|\s+mail)?$/i.test(s)) return [{ tool: 'open_url', args: { url: 'https://mail.google.com/' } }];
  if (/^(?:read|check|any|show|what(?:'s| is) in)\s+(?:my\s+)?(?:e-?mail|inbox|mail)(?:\s+(?:for me|now))?$/i.test(s) || /^any new (?:e-?mail|mail)$/i.test(s)) return [{ tool: 'read_inbox', args: {} }];
  if ((m = s.match(/^(?:read|open|show|check)\s+(?:me\s+)?(?:the\s+)?(?:e-?mail|message|mail)\s+(?:from|about|with\s+subject|titled|saying)\s+(.+)$/i))) return [{ tool: 'read_email', args: { query: m[1].trim() } }];
  if ((m = s.match(/^(?:find|search|look\s+in|look\s+through|check)\s+(?:my\s+)?(?:e-?mail|inbox|gmail|mail)(?:\s+for)?\s+(.+)$/i))) return [{ tool: 'read_inbox', args: { query: m[1].trim() } }];
  if ((m = s.match(/^(?:any|show|read|check|see)?\s*(?:new\s+)?(?:e-?mails?|mail|messages)\s+from\s+(.+)$/i))) return [{ tool: 'read_inbox', args: { query: 'from:' + m[1].trim() } }];
  if (/^(?:open|go\s+to|launch)\s+(?:the\s+)?crunchyroll(?:\s+(?:website|site|page))?$/i.test(s)) return [{ tool: 'open_url', args: { url: 'https://www.crunchyroll.com/' } }];
  if (/^(?:open|go\s+to|launch|check)\s+(?:my\s+)?gmail(?:\s+inbox|\s+mail)?$/i.test(s)) return [{ tool: 'open_url', args: { url: 'https://mail.google.com/' } }];
  if ((m = s.match(/^jump\s+(more\s+sensitive|less\s+sensitive|sensitive|careful)$/i))) return [{ tool: 'gd_tune', args: { direction: m[1].toLowerCase() } }];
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
    const pick = (re) => { const a = ((j && j.assets) || []).find((x) => re.test(String((x && x.name) || ''))); return a && a.browser_download_url ? a.browser_download_url : ''; };
    const dl = (name) => 'https://github.com/' + UPDATE_REPO + '/releases/latest/download/' + name;
    return { version: v, page: (j && j.html_url) || 'https://github.com/' + UPDATE_REPO + '/releases/latest', mac: pick(/\.dmg$/i) || dl('Raphael.dmg'), win: pick(/^raphael\.exe$/i) || pick(/\.exe$/i) || dl('Raphael.exe'), win_setup: pick(/setup.*\.exe$/i) };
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
  const file = String((PLAT === 'darwin' ? j.mac : (j.win_setup || j.win)) || j.mac || j.win || '');
  const link = String(j.page || (PLAT === 'darwin' ? j.mac : j.win) || j.mac || j.win || '');
  if (quiet) { try { addMsg('bot', notice('A new version of Raphael is ready: ' + latest + '. Open Settings, General, then Check for updates.')); } catch (e) {} }
  return { text: 'Version ' + latest + ' is ready. You have ' + APP_VERSION + '.', link, latest, file, notes: String((j && j.notes) || '') };
};
try { const seen = Number(ls.get('updateAt') || 0); if (Date.now() - seen > 86400000) setTimeout(() => updateCheck(true), 6000); } catch (e) {}
"""

UPDATE_UI = r"""    <div class="drawer-actions"><button id="updateBtn" class="ghost">Check for updates</button><span class="hint" id="verNow"></span></div>
    <p class="hint" id="updateOut"></p>
    <div id="installWrap" hidden><div class="drawer-actions"><button id="installBtn">Download and install</button></div></div>
    <h3 class="sub">Game helper</h3>
    <p class="hint">Geometry Dash: park your mouse on the front edge of the cube. Raphael taps jump for you. In Advanced, say “jump earlier”, “jump later”, “jump more sensitive” or “jump less sensitive” to tune it.</p>
    <div class="drawer-actions"><button id="gdPlayBtn" class="ghost">Play Geometry Dash</button><button id="gdStopBtn" class="ghost">Stop playing</button></div>
    <p class="hint" id="gdOut"></p>"""

DRAWER_HANDLERS = r"""const upOut = $('updateOut'), upNow = $('verNow'), upWrap = $('installWrap'), upBtn = $('installBtn');
if (upNow && api.appVersion) upNow.textContent = 'Version ' + api.appVersion + '.';
if ($('updateBtn')) $('updateBtn').onclick = async () => {
  upOut.textContent = 'Checking…'; if (upWrap) upWrap.hidden = true;
  const r = await api.updateCheck(false);
  upOut.textContent = r.text || '';
  if (r.latest && r.file && upWrap && upBtn) {
    upWrap.hidden = false;
    upBtn.disabled = false;
    upBtn.textContent = 'Download and install ' + r.latest;
    upBtn.onclick = async () => {
      upBtn.disabled = true; upOut.textContent = 'Downloading Raphael ' + r.latest + '…';
      const res = await api.installUpdate({ url: r.file, version: r.latest });
      upOut.textContent = res.text || (res.ok ? 'Done.' : 'The update did not finish.');
      if (!res.ok) upBtn.disabled = false;
    };
  }
  if (r.link) { const a = document.createElement('a'); a.href = r.link; a.target = '_blank'; a.rel = 'noopener'; a.textContent = ' Open the download page.'; upOut.append(a); }
  if (r.notes) { const n = document.createElement('div'); n.textContent = r.notes; upOut.append(n); }
};
const gdSay = (r) => ((r && r.replies) || []).map((x) => x.text).join(' ') || '';
if ($('gdPlayBtn')) $('gdPlayBtn').onclick = async () => { $('gdOut').textContent = 'Getting ready…'; const r = await api.send({ text: 'play geometry dash', history: [] }); $('gdOut').textContent = gdSay(r); };
if ($('gdStopBtn')) $('gdStopBtn').onclick = async () => { const r = await api.send({ text: 'stop playing geometry dash', history: [] }); $('gdOut').textContent = gdSay(r); };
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

WELCOME_JS = r"""const THEMES = {
  midnight: { name: 'Midnight Gold', a: '#f0c860' }, sakura: { name: 'Sakura', a: '#ffb7d5' }, ember: { name: 'Ember', a: '#ffb26b' }, amethyst: { name: 'Amethyst', a: '#c9a6ff' },
  ocean: { name: 'Ocean', a: '#7fd6ff' }, matcha: { name: 'Matcha', a: '#c7e77a' }, graphite: { name: 'Graphite', a: '#e6e9ee' }, daylight: { name: 'Daylight', a: '#8f4c1e' },
};
const THEME_OLD = { gold: 'midnight', teal: 'matcha', azure: 'ocean', rose: 'sakura' };
const curTheme = () => (S && THEMES[S.theme]) ? S.theme : (THEME_OLD[S && S.accent] || 'midnight');
function saveChat() { try { localStorage.setItem('rph_chat', JSON.stringify(chatHist.slice(-40))); } catch (e) {} }
function restoreChat() {
  try {
    const h = JSON.parse(localStorage.getItem('rph_chat') || '[]');
    if (!Array.isArray(h)) return;
    for (const m of h.slice(-40)) if (m && (m.role === 'user' || m.role === 'assistant') && m.content) addMsg(m.role === 'user' ? 'user' : 'bot', String(m.content));
  } catch (e) {}
}
function renderQuickstart() {
  const qs = $('quickstart'); if (!qs) return;
  if (S.welcomed || !$('empty')) { qs.hidden = true; return; }
  qs.hidden = false;
  const th = $('qsThemes');
  if (th && !th.dataset.ready) {
    th.dataset.ready = '1';
    th.innerHTML = Object.keys(THEMES).map((k) => `<button type="button" data-theme="${k}" title="${THEMES[k].name}" style="--c:${THEMES[k].a}"></button>`).join('');
    th.querySelectorAll('button').forEach((b) => (b.onclick = async () => { fill(await api.setSettings({ theme: b.dataset.theme })); renderQuickstart(); }));
  }
  const vs = $('qsVoices');
  if (vs && !vs.dataset.ready) {
    vs.dataset.ready = '1';
    const keys = Object.keys(CASTS);
    vs.innerHTML = keys.map((k) => `<button type="button" class="qs-chip" data-cast="${k}">${k === 'system' ? 'System' : CASTS[k].name.split(' ')[0]}</button>`).join('');
    vs.querySelectorAll('button').forEach((b) => (b.onclick = async () => { fill(await api.setSettings({ voiceCast: b.dataset.cast })); previewVoice(); renderQuickstart(); }));
  }
  const qg = $('qsGmail'); if (qg) qg.onclick = () => { openSettings(true); const tb = document.querySelector('#tabs button[data-tab="apps"]'); if (tb) tb.click(); };
  const qc = $('qsCrunchy'); if (qc) qc.onclick = () => { openSettings(true); const tb = document.querySelector('#tabs button[data-tab="apps"]'); if (tb) tb.click(); };
  const qd = $('qsDone'); if (qd) qd.onclick = async () => { fill(await api.setSettings({ welcomed: true })); qs.hidden = true; };
  th.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.theme === curTheme()));
  vs.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.cast === (CASTS[S.voiceCast] ? S.voiceCast : 'system')));
}
if ($('voiceTest')) $('voiceTest').onclick = () => previewVoice();
"""

VOICE_JS = r'''const DEFAULT_VOICE_LINE = "Hi, I'm Raphael. This is how I sound.";
/* Every cast says the same default line. The settings only change how it sounds,
   never the words, so a cast never sounds like a different character on the
   welcome card. Rates and pitches stay close to natural speech. */
const CASTS = {
  system: { name: 'System default', rate: 1, pitch: 1, sample: DEFAULT_VOICE_LINE, voices: [] },
  shonen: { name: 'Shonen Hero', rate: 1.03, pitch: 1.04, sample: DEFAULT_VOICE_LINE, voices: ['Alex', 'Aaron', 'Guy', 'Andrew', 'Daniel', 'Brian', 'Google UK English Male', 'Fred', 'Arthur'] },
  tsundere: { name: 'Tsundere Rival', rate: 1.02, pitch: 1.08, sample: DEFAULT_VOICE_LINE, voices: ['Ava', 'Samantha', 'Jenny', 'Aria', 'Zoe', 'Karen', 'Emma', 'Moira', 'Kate'] },
  kuudere: { name: 'Kuudere Ace', rate: 0.98, pitch: 0.99, sample: DEFAULT_VOICE_LINE, voices: ['Serena', 'Allison', 'Sonia', 'Samantha', 'Libby', 'Karen', 'Tessa', 'Ava'] },
  genki: { name: 'Genki Friend', rate: 1.06, pitch: 1.1, sample: DEFAULT_VOICE_LINE, voices: ['Zoe', 'Ava', 'Jenny', 'Aria', 'Samantha', 'Maisie', 'Emma', 'Zira'] },
  mentor: { name: 'Veteran Mentor', rate: 0.95, pitch: 0.94, sample: DEFAULT_VOICE_LINE, voices: ['Daniel', 'Arthur', 'Rishi', 'Christopher', 'Brian', 'Guy', 'Oliver', 'Alex'] },
  mystic: { name: 'Spirit Sage', rate: 0.93, pitch: 0.92, sample: DEFAULT_VOICE_LINE, voices: ['Oliver', 'Rishi', 'Arthur', 'Daniel', 'Steffan', 'Serena', 'Moira'] },
  rival: { name: 'Cool Rival', rate: 1, pitch: 0.98, sample: DEFAULT_VOICE_LINE, voices: ['Andrew', 'Eric', 'Aaron', 'Alex', 'Ryan', 'Daniel', 'Guy', 'Fred'] },
  ninja: { name: 'Shadow Ninja', rate: 1, pitch: 0.97, sample: DEFAULT_VOICE_LINE, voices: ['Alex', 'Aaron', 'Daniel', 'Rishi', 'Guy', 'Steffan', 'Fred'] },
  mecha: { name: 'Mecha Pilot', rate: 0.96, pitch: 0.94, sample: DEFAULT_VOICE_LINE, voices: ['Brian', 'Christopher', 'Guy', 'Alex', 'Daniel', 'Roger', 'Arthur'] },
};
function castVoice() {
  const all = speechSynthesis.getVoices(), c = CASTS[(S && S.voiceCast) || 'system'] || CASTS.system;
  const en = all.filter((v) => !v.lang || /^en/i.test(v.lang)), vs = en.concat(all.filter((v) => v.lang && !/^en/i.test(v.lang)));
  const flat = (x) => ' ' + String(x).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim() + ' ';
  const pick = (name) => { const n = flat(name); return vs.find((v) => flat(v.name) === n) || vs.find((v) => flat(v.name).includes(n)); };
  for (const n of [S && S.voiceName].concat(c.voices || [])) { if (!n) continue; const v = pick(n); if (v) return v; }
  return vs.find((v) => v.default) || vs[0] || null;
}
function syncCast() {
  const c = CASTS[(S && S.voiceCast) || 'system'] || CASTS.system, h = $('castHint');
  if (!h) return;
  if (c === CASTS.system) { h.textContent = 'System default. Pick a cast for a little character; every voice says the same line.'; return; }
  const v = castVoice();
  h.textContent = '“' + DEFAULT_VOICE_LINE + '” ' + (v ? 'Uses ' + v.name + ' on this device.' : 'No matching voice was found here, so the default voice is used.');
}
function fillVoices() {
  const sel = $('voiceSel'), cast = $('voiceCast'), vs = speechSynthesis.getVoices();
  if (sel) { sel.innerHTML = '<option value="">Best for the chosen cast (automatic)</option>' + vs.map((v) => `<option value="${String(v.name).replace(/"/g, '&quot;')}">${v.name}</option>`).join(''); sel.value = (S && S.voiceName) || ''; }
  if (cast) { cast.innerHTML = Object.keys(CASTS).map((k) => `<option value="${k}">${CASTS[k].name}</option>`).join(''); cast.value = S && CASTS[S.voiceCast] ? S.voiceCast : 'system'; }
  syncCast();
}
speechSynthesis.onvoiceschanged = fillVoices;
function speak(text, force) {
  if (!text) return;
  const c = CASTS[(S && S.voiceCast) || 'system'] || CASTS.system;
  const clean = String(text).replace(/[*_`#]/g, '').replace(/\s+/g, ' ').trim();
  if (!clean) return;
  const u = new SpeechSynthesisUtterance(clean);
  const v = castVoice(); if (v) { u.voice = v; if (v.lang) u.lang = v.lang; }
  u.rate = Math.max(0.75, Math.min(1.25, c.rate || 1)); u.pitch = Math.max(0.7, Math.min(1.25, c.pitch || 1)); u.volume = 1;
  u.onend = () => (quietUntil = Date.now() + 800);
  u.onerror = () => (quietUntil = Date.now() + 500);
  speechSynthesis.cancel(); speechSynthesis.speak(u);
}
function previewVoice() { speak(DEFAULT_VOICE_LINE, true); }
'''

WIN_MAIL = r"""$script:MailDir = Join-Path $env:LOCALAPPDATA 'Raphael'
$script:MailFile = Join-Path $script:MailDir 'gmail-login.json'
function Gm-Plain($s) { try { return (New-Object System.Net.NetworkCredential('', (ConvertTo-SecureString ([string]$s)))).Password } catch { return '' } }
function Gm-Remember($email, $pw) {
  New-Item -ItemType Directory -Force $script:MailDir | Out-Null
  $enc = ConvertFrom-SecureString (ConvertTo-SecureString ([string]$pw) -AsPlainText -Force)
  (@{ email = [string]$email; pw = $enc } | ConvertTo-Json -Compress) | Set-Content -Path $script:MailFile -Encoding UTF8
}
function Gm-Cred {
  if (-not (Test-Path $script:MailFile)) { return $null }
  try { $l = Get-Content -Raw -Path $script:MailFile -Encoding UTF8 | ConvertFrom-Json } catch { return $null }
  if (-not $l -or -not $l.email -or -not $l.pw) { return $null }
  $pw = Gm-Plain $l.pw
  if (-not $pw) { return $null }
  return @{ email = [string]$l.email; pw = $pw }
}
function Gm-Why($e) {
  $m = [string]$e
  if ($m -match '535|5\.7\.8|Invalid credentials|AUTHENTICATIONFAILED|authentication') { return 'Gmail did not accept the saved login. Make a new app password in your Google account, then save it under Settings, Apps, Gmail.' }
  if ($m -match 'timed out|timeout|No such host|refused|unreachable|active refusal') { return "I couldn't reach Gmail. Check your internet connection." }
  return ($m -replace '\s+', ' ')
}
function Gm-Open {
  $tcp = New-Object System.Net.Sockets.TcpClient
  $tcp.ReceiveTimeout = 25000; $tcp.SendTimeout = 25000
  $tcp.Connect('imap.gmail.com', 993)
  $ssl = New-Object System.Net.Security.SslStream($tcp.GetStream(), $false, [System.Net.Security.RemoteCertificateValidationCallback]{ param($a, $b, $c, $d) return $true })
  $ssl.AuthenticateAsClient('imap.gmail.com')
  return @{ tcp = $tcp; ssl = $ssl; rd = (New-Object IO.StreamReader($ssl, [Text.Encoding]::UTF8)); wr = (New-Object IO.StreamWriter($ssl, [Text.Encoding]::UTF8)) }
}
function Gm-Close($m) {
  try { $m.wr.WriteLine('z9 LOGOUT'); $m.wr.Flush() } catch {}
  try { $m.ssl.Dispose() } catch {}
  try { $m.tcp.Close() } catch {}
}
function Gm-Ask($m, $tag, $line) {
  $m.wr.WriteLine($line); $m.wr.Flush()
  $out = New-Object System.Collections.ArrayList
  while ($true) {
    $l = $m.rd.ReadLine()
    if ($null -eq $l) { break }
    [void]$out.Add($l)
    if ($l.StartsWith($tag + ' ')) { break }
  }
  return $out.ToArray()
}
function Gm-Login($m, $email, $pw) {
  $null = $m.rd.ReadLine()
  $r = @(Gm-Ask $m 'a1' ('a1 LOGIN "' + ([string]$email).Replace('"', '') + '" "' + [string]$pw + '"'))
  if ($r.Count -eq 0 -or -not ($r[$r.Count - 1] -match '^a1 OK')) { return $false }
  $null = Gm-Ask $m 'a2' 'a2 SELECT "INBOX"'
  return $true
}
function Gm-Dec($s) {
  $t = [string]$s
  $rx = New-Object System.Text.RegularExpressions.Regex '=\?([^?]+)\?([bBqQ])\?([^?]*)\?='
  foreach ($m in $rx.Matches($t)) {
    $plain = $m.Groups[3].Value
    try {
      if ($m.Groups[2].Value.ToUpper() -eq 'B') { $plain = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($plain)) }
      else {
        $plain = $plain.Replace('_', ' '); $q2 = ''
        for ($i = 0; $i -lt $plain.Length; $i++) {
          if ($plain[$i] -eq '=' -and $i + 2 -lt $plain.Length) { $q2 += [char][Convert]::ToInt32($plain.Substring($i + 1, 2), 16); $i += 2 } else { $q2 += $plain[$i] }
        }
        $plain = $q2
      }
    } catch {}
    $t = $t.Replace($m.Value, $plain)
  }
  return $t.Trim()
}
function Gm-Head($lines) {
  $head = [string]::Join("`n", [string[]]$lines)
  $subj = ''; $from = ''
  $sm = [regex]::Match($head, '(?im)^Subject:\s*(.*)$')
  if ($sm.Success) { $subj = Gm-Dec ($sm.Groups[1].Value.Trim()) }
  $fm = [regex]::Match($head, '(?im)^From:\s*(.*)$')
  if ($fm.Success) { $from = Gm-Dec ($fm.Groups[1].Value.Trim()) }
  if ($from -match '^(.*?)\s*<') { $from = $matches[1].Trim().Trim('"') }
  if (-not $from) { $from = 'someone' }
  if (-not $subj) { $subj = '(no subject)' }
  return @{ subj = $subj; from = $from }
}
function Gm-Search($m, $q) {
  if ($q) {
    if ($q -match '^from:') { $gq = $q } elseif ($q -match '^[^@\s]+@[^@\s]+\.[^@\s]+$') { $gq = 'from:' + $q } else { $gq = $q }
    $s = @(Gm-Ask $m 'a3' ('a3 SEARCH X-GM-RAW "' + $gq.Replace('"', '') + '"'))
  } else { $s = @(Gm-Ask $m 'a3' 'a3 SEARCH UNSEEN') }
  $ids = @()
  foreach ($ln in $s) { if ($ln -match '^\* SEARCH (.*)$') { $ids = @($matches[1] -split '\s+' | Where-Object { $_ }) } }
  return $ids
}
function Gm-Body($lines) {
  $join = [string]::Join("`n", [string[]]$lines)
  $cut = $join.IndexOf("`n`n")
  if ($cut -lt 0) { $head = $join; $raw = '' } else { $head = $join.Substring(0, $cut); $raw = $join.Substring($cut + 2) }
  $txt = ''
  if ($head -match '(?im)^Content-Type:\s*multipart/') {
    $b = [regex]::Match($head, 'boundary="?([^"\r\n;]+)')
    if ($b.Success) {
      $parts = $raw -split [regex]::Escape('--' + $b.Groups[1].Value.Trim())
      foreach ($p in $parts) {
        if ($p -match '(?im)^Content-Type:\s*text/plain') {
          $pc = $p.IndexOf("`n`n")
          if ($pc -ge 0) { $head = $p.Substring(0, $pc); $raw = $p.Substring($pc + 2) }
          break
        }
      }
    }
  }
  if ($head -match '(?im)^Content-Transfer-Encoding:\s*base64') {
    try {
      $b64 = $raw -replace '[^A-Za-z0-9+/=]', ''
      $txt = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64))
    } catch {}
  } elseif ($head -match '(?im)^Content-Transfer-Encoding:\s*quoted-printable') {
    $raw = [regex]::Replace($raw, '=\r?\n', '')
    for ($i = 0; $i -lt $raw.Length; $i++) {
      if ($raw[$i] -eq '=' -and $i + 2 -lt $raw.Length) {
        try { $txt += [char][Convert]::ToInt32($raw.Substring($i + 1, 2), 16); $i += 2; continue } catch {}
      }
      $txt += $raw[$i]
    }
  } elseif ($raw) { $txt = $raw }
  $txt = [regex]::Replace($txt, '(?s)<(script|style)\b.*?</\1>', ' ')
  $txt = [regex]::Replace($txt, '<[^>]+>', ' ')
    $txt = $txt.Replace('&nbsp;', ' ').Replace('&amp;', '&').Replace('&lt;', '<').Replace('&gt;', '>').Replace('&quot;', '"').Replace('&#39;', "'")
  $txt = [regex]::Replace($txt, '\s+', ' ').Trim()
  if ($txt.Length -gt 700) { $txt = $txt.Substring(0, 700) + '…' }
  return $txt
}"""

WIN_CASES = r"""    'gmail_status' {
      $c = Gm-Cred
      return (Res $true '' @{ email = $(if ($c) { $c.email } else { $null }) })
    }
    'gmail_save' {
      $email = ([string]$p.email).Trim(); $pw = ([string]$p.password) -replace '\s+', ''
      if ($email -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$') { return (Res $false 'Enter your Gmail address, like you@gmail.com.') }
      if ($pw.Length -lt 12) { return (Res $false 'That does not look like a Google app password. It has 16 letters. Make one in your Google account, then paste it here.') }
      $m = $null
      try {
        $m = Gm-Open
        if (-not (Gm-Login $m $email $pw)) { return (Res $false 'Gmail did not accept that address and app password. Check both and try again.') }
      } catch { return (Res $false ('Gmail did not accept that login: ' + (Gm-Why $_.Exception.Message))) }
      finally { if ($m) { Gm-Close $m } }
      Gm-Remember $email $pw
      return (Res $true 'Saved. The Gmail login works.')
    }
    'gmail_clear' {
      Remove-Item $script:MailFile -ErrorAction SilentlyContinue
      return (Res $true 'Forgot the saved Gmail login.')
    }
    'email_send' {
      $to = ([string]$p.to).Trim().TrimEnd(','); $subject = ([string]$p.subject).Trim(); $body = ([string]$p.body).Trim()
      if ($to -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$') { return (Res $false 'I need an email address. Try: email sam@example.com about the trip.') }
      if (-not $body) { return (Res $false 'I need the text of the email.') }
      $c = Gm-Cred
      if (-not $c) { return (Res $false 'I need your Gmail login first. Open Settings, Apps, then the Gmail section. Use a Google app password, not your normal password.') }
      try {
        $msg = New-Object System.Net.Mail.MailMessage($c.email, $to, $subject, $body)
        $smtp = New-Object System.Net.Mail.SmtpClient('smtp.gmail.com', 587)
        $smtp.EnableSsl = $true
        $smtp.Credentials = New-Object System.Net.NetworkCredential($c.email, $c.pw)
        $smtp.Send($msg)
        $smtp.Dispose(); $msg.Dispose()
      } catch { return (Res $false ('Gmail did not send it: ' + (Gm-Why $_.Exception.Message))) }
      return (Res $true ('Sent to ' + $to + $(if ($subject) { ': ' + $subject } else { '' }) + '.'))
    }
    'email_inbox' {
      $q = ([string]$p.query).Trim()
      $c = Gm-Cred
      if (-not $c) { return (Res $false 'I need your Gmail login first. Open Settings, Apps, then the Gmail section. Use a Google app password, not your normal password.') }
      $m = $null
      try {
        $m = Gm-Open
        if (-not (Gm-Login $m $c.email $c.pw)) { return (Res $false 'Gmail did not accept the saved login. Make a new app password in your Google account, then save it under Settings, Apps, Gmail.') }
        $ids = @(Gm-Search $m $q)
        if ($ids.Count -eq 0) {
          if ($q) { return (Res $true ('No Gmail matches "' + $q + '".') $true) }
          return (Res $true 'No unread Gmail in your inbox.' $true)
        }
        $total = $ids.Count
        $take = @($ids | Select-Object -Last 8)
        [array]::Reverse($take)
        $rows = @(); $n = 4
        foreach ($id in $take) {
          $fl = @(Gm-Ask $m ('a' + $n) ('a' + $n + ' FETCH ' + $id + ' (BODY.PEEK[HEADER.FIELDS (SUBJECT FROM)])'))
          $h = Gm-Head $fl
          if ($h.from -and $h.from -ne 'someone') { $rows += ($h.subj + ' — ' + $h.from) } else { $rows += $h.subj }
          $n++
        }
        if ($q) { return (Res $true ([string]$total + ' Gmail match' + $(if ($total -eq 1) { '' } else { 'es' }) + ' for "' + $q + '". Latest: ' + (($rows | Select-Object -First 6) -join '; ')) $true) }
        return (Res $true ('You have ' + $total + ' unread Gmail' + $(if ($total -eq 1) { '' } else { 's' }) + '. Latest: ' + (($rows | Select-Object -First 5) -join '; ')) $true)
      } catch { return (Res $false ('Gmail did not answer: ' + (Gm-Why $_.Exception.Message))) }
      finally { if ($m) { Gm-Close $m } }
    }
    'email_read' {
      $q = ([string]$p.query).Trim()
      if (-not $q) { return (Res $false 'Which email should I read? Try: read the email from Sam.') }
      $c = Gm-Cred
      if (-not $c) { return (Res $false 'Reading Gmail needs your Gmail login. Add it under Settings, Apps, Gmail, with a Google app password.') }
      $m = $null
      try {
        $m = Gm-Open
        if (-not (Gm-Login $m $c.email $c.pw)) { return (Res $false 'Gmail did not accept the saved login. Make a new app password in your Google account, then save it under Settings, Apps, Gmail.') }
        $ids = @(Gm-Search $m $q)
        if ($ids.Count -eq 0) { return (Res $false ('I could not find an email matching "' + $q + '".')) }
        $id = $ids[$ids.Count - 1]
        $fl = @(Gm-Ask $m 'a4' ('a4 FETCH ' + $id + ' (BODY.PEEK[])'))
        $h = Gm-Head $fl
        $txt = Gm-Body $fl
        $out = 'From ' + $h.from + ' — ' + $h.subj + $(if ($txt) { ': ' + $txt } else { ' (no text)' })
        return (Res $true $out $true)
      } catch { return (Res $false ('Gmail did not answer: ' + (Gm-Why $_.Exception.Message))) }
      finally { if ($m) { Gm-Close $m } }
    }
    'calendar' {
      try {
        $ol = New-Object -ComObject Outlook.Application
        $ns = $ol.GetNamespace('MAPI'); $cal = $ns.GetDefaultFolder(9)
        $items = $cal.Items; $items.IncludeRecurrences = $true; $items.Sort('[Start]')
        $d0 = (Get-Date).Date; $d1 = $d0.AddDays(1)
        $rows = @(); $seenN = 0
        foreach ($it in $items) {
          $seenN++; if ($seenN -gt 400) { break }
          try { $st = [datetime]$it.Start; if ($st -ge $d0 -and $st -lt $d1) { $rows += ($st.ToString('h:mm tt') + ' ' + [string]$it.Subject) } } catch {}
          if ($rows.Count -ge 8) { break }
        }
        if (-not $rows.Count) { return (Res $true 'Nothing on your Outlook calendar today.' $true) }
        return (Res $true ('Today on your calendar: ' + ($rows -join '; ') + '.') $true)
      } catch { return (Res $false "I couldn't read your calendar. The calendar works with the Outlook desktop app on Windows.") }
    }
    'news' {
      try {
        $wc = New-Object System.Net.WebClient
        $wc.Encoding = [Text.Encoding]::UTF8
        $xml = [xml]$wc.DownloadString('https://feeds.bbci.co.uk/news/world/rss.xml')
        $titles = @()
        foreach ($it in $xml.rss.channel.item) { $t = ([string]$it.title).Trim(); if ($t -and ($titles -notcontains $t)) { $titles += $t } }
        if (-not $titles.Count) { return (Res $false "I couldn't read the news feed.") }
        $seenFile = Join-Path $script:MailDir 'news-seen.json'
        $seen = @()
        if (Test-Path $seenFile) { try { $seen = @(Get-Content -Raw -Path $seenFile -Encoding UTF8 | ConvertFrom-Json) } catch {} }
        $fresh = @($titles | Where-Object { $seen -notcontains $_ })
        if (-not $fresh.Count) { $seen = @(); $fresh = $titles }
        $pick = @($fresh | Select-Object -First 4)
        try { New-Item -ItemType Directory -Force $script:MailDir | Out-Null; (@($seen + $pick) | Select-Object -Last 20 | ConvertTo-Json -Compress) | Set-Content -Path $seenFile -Encoding UTF8 } catch {}
        return (Res $true ('Top world news: ' + ($pick -join '; ') + '.') $true)
      } catch { return (Res $false "I couldn't reach the news: " + $_.Exception.Message) }
    }
    'update_install' {
      $url = ([string]$p.url).Trim(); $ver = ([string]$p.version).Trim()
      $u = $null
      try { $u = [uri]$url } catch { return (Res $false 'That update address is not valid.') }
      if ($u.Scheme -ne 'https' -or @('github.com', 'objects.githubusercontent.com', 'raphael-host.onrender.com') -notcontains $u.Host.ToLower()) { return (Res $false 'That download address is not one I trust.') }
      $safe = ($ver -replace '[^0-9A-Za-z._-]', ''); if (-not $safe) { $safe = 'new' }
      $dir = Join-Path $env:USERPROFILE 'Downloads'; New-Item -ItemType Directory -Force $dir | Out-Null
      $ext = if ($u.AbsolutePath.ToLower().EndsWith('.exe')) { '.exe' } else { '.dmg' }
      $dest = Join-Path $dir ('Raphael-' + $safe + $ext)
      try {
        $wc = New-Object System.Net.WebClient
        $wc.Headers.Add('User-Agent', 'raphael-update/1.0')
        $wc.DownloadFile($url, ($dest + '.part'))
        Move-Item -Force ($dest + '.part') $dest
      } catch { return (Res $false ('The download failed: ' + $_.Exception.Message)) }
      try { Start-Process -FilePath $dest } catch { return (Res $false ('Downloaded to Downloads, but could not start it: ' + $_.Exception.Message)) }
      return (Res $true ('Updated to ' + $(if ($ver) { $ver } else { 'the new version' }) + '. The installer is starting now.'))
    }
    'rescan_apps' { $script:AppList = $null; return (Res $true ([string]@(Get-Apps).Count)) }"""

UPGRADE_CSS = r'''
/* ===== Tabs, homepages, sleek lists, settings, overlays ===== */
:root{--card:color-mix(in srgb,var(--glass) 86%,transparent);--softline:color-mix(in srgb,var(--a) 18%,transparent);--card-shadow:0 10px 30px rgba(0,0,0,.2)}
#bar{gap:8px;padding:0 14px}
#nav{flex:1;min-width:0;justify-content:center;overflow-x:auto;scrollbar-width:none;padding:2px}
#nav::-webkit-scrollbar{display:none}
#nav button{padding:5px 11px;font-size:10.5px;letter-spacing:.1em;white-space:nowrap;flex:none}
#nav button.on{box-shadow:0 0 12px color-mix(in srgb,var(--a) 30%,transparent)}
@media(max-width:1020px){.brand span.gold{display:none}}
@media(max-width:760px){#nav{justify-content:flex-start}}
.vpage{flex:1;min-height:0;overflow-y:auto;width:100%;padding:4px 0 28px}
.vwrap{width:min(860px,calc(100% - 36px));margin:0 auto;display:flex;flex-direction:column;gap:14px}
.vwrap.narrow{width:min(720px,calc(100% - 36px))}
.hero{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:24px;background:var(--card);padding:22px 24px;box-shadow:var(--card-shadow);isolation:isolate}
.hero::before{content:"";position:absolute;inset:0;z-index:-1;background:radial-gradient(120% 140% at 0% 0%,color-mix(in srgb,var(--a) 17%,transparent),transparent 56%),radial-gradient(90% 120% at 100% 0%,color-mix(in srgb,var(--b) 13%,transparent),transparent 62%)}
.hero .eyebrow,.card-head .eyebrow{font:600 10px var(--disp);letter-spacing:.26em;text-transform:uppercase;color:var(--a)}
.hero h1{margin:6px 0 0;font:600 clamp(24px,3.2vw,34px)/1.15 var(--disp);letter-spacing:.05em;color:var(--text);text-shadow:none}
.hero p.sub{margin:8px 0 0;color:var(--dim);max-width:560px;line-height:1.55}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px 18px;box-shadow:0 4px 16px rgba(0,0,0,.1)}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px}
.card-head h3{margin:0;font:600 15px var(--disp);letter-spacing:.1em;text-transform:uppercase;color:var(--text)}
.mini-link{background:none;border:0;color:var(--dim);font-size:11.5px;cursor:pointer;text-decoration:underline;text-underline-offset:3px;padding:2px 0;font-family:inherit}
.mini-link:hover{color:var(--a)}
.mini-link.remove{opacity:.75}
.mini-link.remove:hover{color:#ff8fa3;opacity:1}
.mini-icon{background:none;border:0;cursor:pointer;color:var(--dim);font-size:15px;line-height:1;padding:4px 6px;border-radius:8px}
.mini-icon:hover,.mini-icon.on{color:var(--a);background:color-mix(in srgb,var(--a) 12%,transparent)}
.pill-count{font:600 11px/1 var(--disp);letter-spacing:.08em;color:var(--a);border:1px solid var(--softline);padding:5px 10px;border-radius:99px;white-space:nowrap;background:color-mix(in srgb,var(--a) 7%,transparent)}
.tool-row{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.searchbox{flex:1;min-width:0;background:var(--card);border:1px solid var(--line);border-radius:99px;padding:9px 16px;outline:0;color:var(--text);font-size:13.5px;transition:.16s;font-family:inherit}
.searchbox:focus{border-color:var(--a);box-shadow:0 0 0 3px color-mix(in srgb,var(--a) 14%,transparent)}
.searchbox::placeholder{color:var(--dim)}
.addrow textarea{flex:1;min-width:0;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:10px 14px;color:var(--text);outline:0;resize:vertical;font-size:14px;font-family:inherit}
.addrow textarea:focus{border-color:var(--a)}
.lists{display:flex;flex-direction:column;gap:10px}
.empty-note{color:var(--dim);font-size:13.5px;text-align:center;padding:18px 8px;border:1px dashed var(--softline);border-radius:14px;margin:0}
/* Today */
.hero-today{background:linear-gradient(135deg,color-mix(in srgb,var(--a) 14%,var(--card)),var(--card) 55%,color-mix(in srgb,var(--b) 12%,var(--card)))}
.hero-today::after{content:"";position:absolute;right:-64px;top:-92px;width:250px;height:250px;border-radius:50%;border:1px solid var(--softline);box-shadow:0 0 0 26px color-mix(in srgb,var(--a) 5%,transparent),0 0 0 54px color-mix(in srgb,var(--b) 4%,transparent);pointer-events:none}
.today-top{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;position:relative;z-index:1}
.today-badge{font:600 13px var(--disp);letter-spacing:.12em;text-transform:uppercase;color:var(--a);border:1px solid var(--line);padding:8px 14px;border-radius:14px;background:var(--glass);white-space:nowrap;line-height:1.35}
.today-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin-top:18px;position:relative;z-index:1}
.stat{display:flex;flex-direction:column;gap:3px;align-items:flex-start;background:color-mix(in srgb,var(--glass) 60%,transparent);border:1px solid var(--line);border-radius:14px;padding:10px 13px;cursor:pointer;color:var(--text);text-align:left;transition:.16s;font-family:inherit}
.stat:hover{border-color:var(--a);transform:translateY(-1px)}
.stat small{font-size:9.5px;text-transform:uppercase;letter-spacing:.16em;color:var(--dim)}
.stat b{font:600 22px/1.1 var(--disp);color:var(--a)}
.today-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:700px){.today-stats{grid-template-columns:repeat(2,1fr)}.today-grid{grid-template-columns:1fr}}
.next-time{display:flex;gap:8px;align-items:baseline}
.next-time b{font:600 22px var(--disp);color:var(--a)}
.next-time small{color:var(--dim);font-size:11.5px}
.next-title{margin-top:4px;font-size:15px}
.today-habits{display:flex;flex-direction:column;gap:6px}
.today-habit{display:flex;align-items:center;gap:9px;background:none;border:1px solid var(--line);border-radius:11px;padding:8px 11px;cursor:pointer;color:var(--text);text-align:left;font-family:inherit;font-size:13.5px}
.today-habit.on{border-color:var(--a);background:color-mix(in srgb,var(--a) 10%,transparent)}
.today-habit em{font-style:normal;color:var(--a)}
.today-habit i{margin-left:auto;font-style:normal;color:var(--a);font-weight:700}
.today-tip{margin-top:10px;color:var(--dim);font-size:12.5px;line-height:1.55}
.quick-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.qa{display:flex;align-items:center;gap:8px;background:color-mix(in srgb,var(--glass) 65%,transparent);border:1px solid var(--line);border-radius:12px;padding:10px 12px;cursor:pointer;color:var(--text);font-family:inherit;font-size:13px;text-align:left;transition:.16s}
.qa:hover{border-color:var(--a);transform:translateY(-1px)}
.qa span{color:var(--a);flex:none}
/* Focus */
.hero-focus{text-align:center;padding:26px 22px}
.focus-ring-wrap{position:relative;width:min(238px,66vw);aspect-ratio:1;margin:14px auto 6px}
.focus-ring{width:100%;height:100%;transform:rotate(-90deg)}
.fring-bg{fill:none;stroke:color-mix(in srgb,var(--a) 16%,transparent);stroke-width:9}
.fring-fg{fill:none;stroke:var(--a);stroke-width:9;stroke-linecap:round;transition:stroke-dashoffset .3s linear;filter:drop-shadow(0 0 8px color-mix(in srgb,var(--a) 50%,transparent))}
.focus-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px}
.focus-time{font:600 clamp(40px,7.6vw,56px)/1 var(--disp);letter-spacing:.04em;color:var(--text);font-variant-numeric:tabular-nums}
.focus-label{font-size:10.5px;letter-spacing:.24em;text-transform:uppercase;color:var(--a)}
.focus-modes{display:flex;gap:7px;justify-content:center;flex-wrap:wrap;margin-top:12px}
.focus-modes button{background:none;border:1px solid var(--line);border-radius:99px;padding:6px 14px;font-size:12px;letter-spacing:.06em;color:var(--dim);cursor:pointer;transition:.16s;font-family:inherit}
.focus-modes button:hover{color:var(--text);border-color:var(--a)}
.focus-modes button.on{color:var(--on);background:linear-gradient(135deg,var(--a),var(--b));border-color:transparent;font-weight:600}
.focus-actions{display:flex;gap:8px;align-items:center;justify-content:center;flex-wrap:wrap;margin-top:16px}
.focus-actions .primary{border:0;border-radius:99px;padding:10px 30px;cursor:pointer;font-weight:700;letter-spacing:.05em;background:linear-gradient(135deg,var(--a),var(--b));color:var(--on);box-shadow:0 6px 18px color-mix(in srgb,var(--a) 28%,transparent);font-family:inherit}
.focus-actions .ghost{background:none;border:1px solid var(--line);border-radius:99px;padding:10px 16px;color:var(--dim);cursor:pointer;font-family:inherit}
.focus-actions .ghost:hover{color:var(--text);border-color:var(--a)}
.focus-custom{display:inline-flex;gap:6px;align-items:center}
.focus-custom input{width:68px;background:var(--card);border:1px solid var(--line);border-radius:99px;padding:9px 12px;color:var(--text);outline:0;font-family:inherit}
.focus-dots{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px}
.fdot{width:11px;height:11px;border-radius:50%;border:1px solid var(--softline);background:transparent}
.fdot.on{background:var(--a);border-color:transparent;box-shadow:0 0 8px color-mix(in srgb,var(--a) 55%,transparent)}
'''
UPGRADE_CSS += r'''
/* Habits */
.hero-habits{display:flex;gap:22px;align-items:center;flex-wrap:wrap;padding:22px 24px}
.habit-hero-ring{position:relative;width:110px;height:110px;flex:none}
.habit-hero-ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.habit-hero-ring>div{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:600 19px var(--disp);color:var(--a)}
.habit-hero-copy{flex:1;min-width:230px}
.habit-hero-copy .addrow{margin:14px 0 0}
.habit-card{display:flex;flex-direction:column;gap:12px}
.habit-main{display:flex;align-items:center;gap:12px}
.habit-icon{width:38px;height:38px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:18px;background:color-mix(in srgb,var(--a) 12%,transparent);border:1px solid var(--softline);flex:none}
.habit-copy{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.habit-copy b{font-weight:600;font-size:14.5px;word-break:break-word}
.habit-copy small{color:var(--dim);font-size:11.5px}
.habit-check{width:34px;height:34px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--on);font-size:15px;cursor:pointer;flex:none;display:flex;align-items:center;justify-content:center;transition:.16s}
.habit-check:hover{border-color:var(--a)}
.habit-check.on{background:linear-gradient(135deg,var(--a),var(--b));border-color:transparent;box-shadow:0 0 12px color-mix(in srgb,var(--a) 35%,transparent)}
.habit-days{display:flex;gap:6px;justify-content:space-between;border-top:1px solid var(--softline);padding-top:10px}
.hday{display:flex;flex-direction:column;align-items:center;gap:3px;flex:1;color:var(--dim)}
.hday em{font-style:normal;font-size:10px;letter-spacing:.08em;text-transform:uppercase}
.hday b{font-size:13px;font-weight:400;color:var(--dim)}
.hday.on b{color:var(--a)}
.hday.today em{color:var(--a);font-weight:700}
/* Journal */
.hero-journal{padding:0;background:linear-gradient(180deg,color-mix(in srgb,var(--a) 7%,var(--card)),var(--card))}
.journal-paper{padding:24px 26px;background-image:repeating-linear-gradient(180deg,transparent 0,transparent 31px,color-mix(in srgb,var(--a) 9%,transparent) 32px);border-radius:24px}
.mood-row{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}
.mood-row button{display:flex;flex-direction:column;align-items:center;gap:3px;background:none;border:1px solid var(--line);border-radius:14px;padding:8px 14px;color:var(--dim);cursor:pointer;font-size:15px;transition:.16s;min-width:58px;font-family:inherit}
.mood-row button span{font-size:9.5px;letter-spacing:.1em;text-transform:uppercase}
.mood-row button:hover{color:var(--text);border-color:var(--a)}
.mood-row button.on{color:var(--a);border-color:var(--a);background:color-mix(in srgb,var(--a) 10%,transparent);box-shadow:0 0 12px color-mix(in srgb,var(--a) 16%,transparent)}
#journalText{width:100%;margin-top:14px;background:color-mix(in srgb,var(--glass) 45%,transparent);border:1px solid var(--line);border-radius:14px;padding:12px 14px;color:var(--text);font-family:inherit;font-size:15px;line-height:1.65;outline:0;resize:vertical;min-height:110px}
#journalText:focus{border-color:var(--a)}
.row-actions{display:flex;flex-direction:row;align-items:center;gap:12px;margin-top:12px;flex-wrap:wrap}
.row-actions .primary{border:0;border-radius:12px;padding:10px 18px;cursor:pointer;font-weight:600;background:linear-gradient(135deg,var(--a),var(--b));color:var(--on);font-family:inherit}
.journal-tools{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.journal-list{display:flex;flex-direction:column;gap:10px}
.journal-entry p{margin:8px 0 0;white-space:pre-wrap;line-height:1.65;font-size:14px;word-break:break-word}
.je-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.je-mood{font:600 10.5px var(--disp);letter-spacing:.1em;text-transform:uppercase;color:var(--a);border:1px solid var(--softline);border-radius:99px;padding:4px 10px}
.je-date{color:var(--dim);font-size:11.5px;flex:1}
/* Schedule */
.hero-schedule{display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.cal-badge{display:flex;flex-direction:column;align-items:center;justify-content:center;width:74px;height:78px;border-radius:18px;border:1px solid var(--line);background:color-mix(in srgb,var(--glass) 65%,transparent);flex:none}
.cal-badge span{font:600 10px var(--disp);letter-spacing:.2em;color:var(--a)}
.cal-badge b{font:600 32px/1.05 var(--disp);color:var(--text)}
.hero-schedule .hero-copy{flex:1;min-width:220px}
.hero-schedule p.sub{font-size:14px}
.timeline{display:flex;flex-direction:column;gap:14px}
.tl-group{display:flex;flex-direction:column;gap:8px}
.tl-head{display:flex;align-items:center;gap:10px;font:600 10.5px var(--disp);letter-spacing:.22em;text-transform:uppercase;color:var(--a)}
.tl-head i{flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
.tl-item{display:flex;align-items:center;gap:12px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 14px;animation:in .3s ease}
.tl-dot{width:9px;height:9px;border-radius:50%;background:var(--a);box-shadow:0 0 10px color-mix(in srgb,var(--a) 55%,transparent);flex:none}
.tl-time{display:flex;flex-direction:column;min-width:92px}
.tl-time b{font:600 14px var(--disp);color:var(--a)}
.tl-time small{color:var(--dim);font-size:11px}
.tl-title{flex:1;word-break:break-word}
.tl-item.done{opacity:.58}
.tl-item.done .tl-dot{background:var(--dim);box-shadow:none}
.tl-item.done .tl-title{text-decoration:line-through}
@media(max-width:560px){.tl-item{flex-wrap:wrap}}
/* Notes */
.hero-notes{display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.notes-stack{position:relative;width:64px;height:72px;flex:none}
.notes-stack span{position:absolute;inset:0;border-radius:12px;border:1px solid var(--line);background:color-mix(in srgb,var(--glass) 60%,transparent)}
.notes-stack span:nth-child(1){transform:translate(8px,8px) rotate(4deg);opacity:.45}
.notes-stack span:nth-child(2){transform:translate(4px,4px) rotate(2deg);opacity:.7}
  .notes-stack span:nth-child(3){background:linear-gradient(160deg,color-mix(in srgb,var(--a) 18%,var(--glass)),var(--glass))}
  .notes-stack span:nth-child(3)::after{content:"";position:absolute;inset:0}
.hero-notes .hero-copy{flex:1;min-width:220px}
.hero-notes .addrow{flex:1 1 100%;margin:14px 0 0}
.note-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.note-card{position:relative;display:flex;flex-direction:column;gap:8px;padding:14px 15px 12px;border-left:3px solid var(--nc,var(--a))}
.note-card.nc-0{--nc:#f0c860}.note-card.nc-1{--nc:#ff9f6e}.note-card.nc-2{--nc:#6fe3c4}.note-card.nc-3{--nc:#c9a6ff}.note-card.nc-4{--nc:#9bd3ff}
.note-card.pinned{box-shadow:0 0 0 1px var(--softline),var(--card-shadow)}
.note-top{display:flex;align-items:center;gap:6px}
.note-time{flex:1;color:var(--dim);font-size:11px}
.note-tools{display:flex}
.note-text{margin:0;white-space:pre-wrap;line-height:1.55;font-size:14px;word-break:break-word}
.note-card .remove{align-self:flex-start}
/* Memory */
.hero-memory{padding-right:130px}
.orbit-dots{position:absolute;right:26px;top:26px;width:92px;height:92px;pointer-events:none;opacity:.65}
.orbit-dots i{position:absolute;width:7px;height:7px;border-radius:50%;background:var(--a);opacity:.6;box-shadow:0 0 8px var(--a)}
.orbit-dots i:nth-child(1){left:8%;top:18%}.orbit-dots i:nth-child(2){right:8%;top:36%;width:5px;height:5px}.orbit-dots i:nth-child(3){left:34%;bottom:6%;width:9px;height:9px}.orbit-dots i:nth-child(4){left:52%;top:40%;width:4px;height:4px}
.orbit-dots::before{content:"";position:absolute;right:14px;top:20px;width:56px;height:56px;border:1px solid var(--softline);border-radius:50%}
.hero-memory .addrow{margin:14px 0 0}
@media(max-width:620px){.hero-memory{padding-right:24px}.orbit-dots{display:none}}
.mem-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:11px}
.mem-card{display:flex;flex-direction:column;gap:8px;padding:14px 15px;border-radius:16px;background:var(--card);border:1px solid var(--line)}
.mem-tag{display:inline-flex;align-items:center;gap:5px;align-self:flex-start;font:600 9.5px var(--disp);letter-spacing:.16em;text-transform:uppercase;color:var(--a);border:1px solid var(--softline);border-radius:99px;padding:3px 9px;background:color-mix(in srgb,var(--a) 7%,transparent)}
.mem-card p{margin:0;line-height:1.55;font-size:14px;word-break:break-word}
.mem-card .remove{align-self:flex-start}
'''
UPGRADE_CSS += r'''
/* Settings drawer: one panel, a look per tab */
#drawer{width:412px;padding:20px 22px 26px;gap:13px;background:linear-gradient(180deg,rgba(8,22,24,.96),rgba(4,11,13,.97));border-left:1px solid var(--line);box-shadow:-30px 0 80px rgba(0,0,0,.5)}
.drawer-head{padding-bottom:11px;border-bottom:1px solid color-mix(in srgb,var(--a) 16%,transparent)}
.drawer-head h2{font-size:13.5px;letter-spacing:.34em}
.drawer-head .drawer-sub{display:block;margin-top:5px;font:400 9.5px/1.4 var(--disp);letter-spacing:.16em;text-transform:uppercase;color:var(--dim)}
.tabs{display:flex;flex-wrap:wrap;gap:4px;padding:4px;border:1px solid color-mix(in srgb,var(--a) 16%,transparent);border-radius:16px;background:color-mix(in srgb,var(--glass) 55%,transparent)}
.tabs button{flex:1 1 auto;border:0;border-radius:11px;background:none;color:var(--dim);padding:7px 8px;font-size:9.5px;letter-spacing:.1em;transition:.18s;display:inline-flex;align-items:center;justify-content:center;gap:4px}
.tabs button:hover{color:var(--text)}
.tabs button.on{color:var(--on);background:linear-gradient(135deg,var(--a),var(--b));box-shadow:0 5px 14px color-mix(in srgb,var(--a) 26%,transparent);font-weight:600}
#devTab{display:none}
body.dev #devTab{display:inline-flex}
.tab-intro{display:flex;gap:11px;align-items:center;padding:11px 13px;border-radius:14px;border:1px solid color-mix(in srgb,var(--ta,var(--a)) 22%,transparent);background:linear-gradient(120deg,color-mix(in srgb,var(--ta,var(--a)) 12%,transparent),transparent 65%);animation:fade .2s ease}
.tab-intro[hidden]{display:none}
.tab-intro .ti-icon{width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:15px;color:var(--ta,var(--a));border:1px solid color-mix(in srgb,var(--ta,var(--a)) 32%,transparent);background:color-mix(in srgb,var(--glass) 65%,transparent);flex:none}
.tab-intro b{display:block;font:600 10.5px var(--disp);letter-spacing:.2em;text-transform:uppercase;color:var(--ta,var(--a))}
.tab-intro small{display:block;margin-top:2px;font-size:11.5px;line-height:1.45;color:var(--dim)}
.ti-voice{--ta:#ff9fb8}.ti-look{--ta:#c9a6ff}.ti-apps{--ta:#7fd6ff}.ti-data{--ta:#6fe3c4}.ti-dev{--ta:#9fe870}
#drawer section{gap:13px;padding:15px 14px;border-radius:18px;border:1px solid color-mix(in srgb,var(--a) 12%,transparent);background:color-mix(in srgb,var(--glass) 42%,transparent);animation:fade .22s ease}
#drawer[data-tab="general"] section[data-tab="general"]{border-left:3px solid color-mix(in srgb,var(--a) 45%,transparent)}
#drawer[data-tab="voice"] section[data-tab="voice"]{background:linear-gradient(160deg,color-mix(in srgb,#ff9fb8 8%,var(--glass)),color-mix(in srgb,var(--glass) 45%,transparent) 60%);border-color:color-mix(in srgb,#ff9fb8 22%,transparent)}
#drawer[data-tab="look"] section[data-tab="look"]{background:linear-gradient(150deg,color-mix(in srgb,#c9a6ff 9%,var(--glass)),color-mix(in srgb,var(--glass) 42%,transparent) 62%);border-color:color-mix(in srgb,#c9a6ff 22%,transparent)}
#drawer[data-tab="look"] .swatches{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:6px 2px}
#drawer[data-tab="look"] .swatches button{width:100%;aspect-ratio:1;height:auto;max-width:52px;border-radius:16px;background:radial-gradient(circle at 32% 28%,#fff,var(--c) 58%);box-shadow:0 4px 12px color-mix(in srgb,var(--c) 25%,transparent),inset 0 0 0 1px rgba(255,255,255,.25);transition:.16s}
#drawer[data-tab="look"] .swatches button:hover{transform:translateY(-2px) scale(1.04)}
#drawer[data-tab="look"] .swatches button.on{border-color:var(--text);box-shadow:0 0 0 2px var(--glass),0 0 0 4px var(--a),0 6px 16px color-mix(in srgb,var(--c) 35%,transparent)}
#drawer[data-tab="apps"] section[data-tab="apps"]{background:linear-gradient(160deg,color-mix(in srgb,#7fd6ff 8%,var(--glass)),color-mix(in srgb,var(--glass) 42%,transparent) 60%);border-color:color-mix(in srgb,#7fd6ff 20%,transparent);border-left:3px solid color-mix(in srgb,#7fd6ff 55%,transparent)}
#drawer[data-tab="data"] section[data-tab="data"]{background:linear-gradient(160deg,color-mix(in srgb,#6fe3c4 8%,var(--glass)),color-mix(in srgb,var(--glass) 42%,transparent) 60%);border-color:color-mix(in srgb,#6fe3c4 22%,transparent);border-left:3px dashed color-mix(in srgb,#6fe3c4 55%,transparent)}
#drawer[data-tab="ai"] section[data-tab="ai"]{background:linear-gradient(170deg,rgba(4,10,8,.9),rgba(6,14,11,.82));border-color:color-mix(in srgb,#9fe870 22%,transparent);border-left:3px solid color-mix(in srgb,#9fe870 55%,transparent)}
#drawer[data-tab="ai"] section[data-tab="ai"] label,#drawer[data-tab="ai"] section[data-tab="ai"] .field{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;letter-spacing:.06em;color:#b9c9b0}
#drawer[data-tab="ai"] section[data-tab="ai"] .hint{color:#93a48a}
#drawer[data-tab="ai"] section[data-tab="ai"] h3.sub{color:#9fe870}
#drawer[data-tab="ai"] section[data-tab="ai"] input:not([type=range]):not([type=checkbox]),#drawer[data-tab="ai"] section[data-tab="ai"] textarea,#drawer[data-tab="ai"] section[data-tab="ai"] select{border-radius:8px;background:rgba(0,0,0,.34);border-color:rgba(159,232,112,.24)}
#drawer[data-tab="ai"] section[data-tab="ai"] select option{background:#101812}
/* Settings widgets */
.data-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.dstat{display:flex;flex-direction:column;gap:2px;border:1px solid var(--softline);border-radius:12px;padding:9px 10px;background:color-mix(in srgb,var(--glass) 55%,transparent)}
.dstat b{font:600 18px var(--disp);color:var(--a)}
.dstat small{font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.dstat.wide{grid-column:1/-1}
#devLab{margin-top:8px;padding-top:12px;border-top:1px dashed color-mix(in srgb,#9fe870 26%,transparent);display:flex;flex-direction:column;gap:10px}
#devLab input,#devLab textarea,#devLab button{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
#devLab h3.sub{margin-top:8px}
.dev-row{display:flex;gap:8px;align-items:flex-end}
.dev-row.wrap{flex-wrap:wrap;align-items:center}
.dev-row .dev-conf{flex:0 0 96px}
.dev-grid{display:grid;grid-template-columns:1fr 1fr;gap:7px}
.dev-row .ghost,#devLab .drawer-actions button,.dev-grid button{border:1px solid rgba(159,232,112,.26);background:rgba(159,232,112,.06);border-radius:9px;padding:8px 10px;color:#cfe6c2;cursor:pointer;font-size:11.5px;font-family:inherit}
.dev-row .ghost:hover,#devLab .drawer-actions button:hover,.dev-grid button:hover{border-color:#9fe870;color:#eaffdf}
.dev-grid button.danger,.dev-row .ghost.danger{border-color:rgba(255,120,140,.4);color:#ffb3c0;background:rgba(255,120,140,.06)}
.dev-log{display:flex;flex-direction:column;gap:5px;max-height:190px;overflow:auto;padding:8px;border:1px solid rgba(159,232,112,.16);border-radius:10px;background:rgba(0,0,0,.24);font:11px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:#b9c9b0}
.dev-log:empty{display:none}
.dev-stats{display:flex;flex-direction:column;gap:2px}
.drow{display:flex;justify-content:space-between;gap:8px;padding:4px 2px;border-bottom:1px dashed rgba(159,232,112,.12);font:10.5px ui-monospace,Menlo,monospace;color:#a8baa0}
.drow code{font:inherit;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.vlog{display:flex;flex-direction:column;gap:1px;padding:5px 7px;border-radius:6px;background:rgba(159,232,112,.05);border-left:2px solid rgba(159,232,112,.3)}
.vlog.asked{border-left-color:#ffd166;background:rgba(255,209,102,.06)}
.vlog.gave-up{border-left-color:#ff8fa3;background:rgba(255,143,163,.06)}
.vlog.confirmed,.vlog.guessed{border-left-color:#6fe3c4}
.vlog time{font-size:9px;color:#7e8f78}
.vlog .vt{color:#e3f1da}
.vlog small{color:#8ea086}
.diag-line{display:flex;gap:6px;font-size:11px;line-height:1.5}
.diag-line.pass{color:#a8e6a1}.diag-line.fail{color:#ffb3c0}
#devInspect{width:100%;font-size:10.5px;line-height:1.5;border-radius:10px}
/* Overlays */
.overlay{position:fixed;inset:0;z-index:130;display:flex;align-items:flex-start;justify-content:center;padding:11vh 18px 24px;background:rgba(3,7,9,.62);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);animation:fade .16s ease}
.overlay[hidden]{display:none}
.palette-card{width:min(620px,100%);max-height:72vh;display:flex;flex-direction:column;border:1px solid var(--line);border-radius:20px;background:linear-gradient(180deg,color-mix(in srgb,var(--glass) 96%,#000 4%),var(--glass));box-shadow:0 30px 90px rgba(0,0,0,.55);overflow:hidden}
.palette-head{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid var(--softline)}
.palette-icon{color:var(--a);font-size:17px}
.palette-head input{flex:1;min-width:0;background:none;border:0;outline:0;color:var(--text);font-size:15.5px;font-family:inherit}
.palette-head input::placeholder{color:var(--dim)}
.palette-head kbd,#shortcuts kbd{font:10px ui-monospace,Menlo,monospace;color:var(--dim);border:1px solid var(--line);border-radius:6px;padding:3px 6px;background:color-mix(in srgb,var(--glass) 60%,transparent)}
.palette-list{overflow-y:auto;padding:8px;display:flex;flex-direction:column;gap:3px;min-height:60px}
.palette-item{display:flex;align-items:center;gap:10px;padding:9px 11px;border-radius:11px;cursor:pointer;background:none;border:1px solid transparent;color:var(--text);text-align:left;font-family:inherit;font-size:13.5px}
.palette-item:hover,.palette-item.sel{background:color-mix(in srgb,var(--a) 12%,transparent);border-color:var(--softline)}
.palette-item .pi-icon{width:24px;height:24px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:12px;color:var(--a);border:1px solid var(--softline);flex:none}
.palette-item .pi-kind{margin-left:auto;font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);flex:none}
.palette-empty{padding:16px;text-align:center;color:var(--dim);font-size:13px}
.palette-foot{display:flex;gap:14px;padding:9px 14px;border-top:1px solid var(--softline);color:var(--dim);font-size:10.5px;letter-spacing:.06em}
.shortcuts-card{width:min(540px,100%)}
.shortcuts-card .palette-head b{flex:1;font:600 12px var(--disp);letter-spacing:.2em;text-transform:uppercase;color:var(--a)}
.shortcut-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px 18px;padding:16px 18px;overflow-y:auto}
.sc-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:5px 0;border-bottom:1px dashed var(--softline);font-size:12.5px}
.sc-row kbd{font:10px ui-monospace,Menlo,monospace;color:var(--a);border:1px solid var(--softline);border-radius:6px;padding:3px 7px;background:color-mix(in srgb,var(--a) 8%,transparent);white-space:nowrap}
@media(max-width:560px){.shortcut-grid{grid-template-columns:1fr}}
#toasts{position:fixed;right:18px;bottom:18px;z-index:140;display:flex;flex-direction:column;gap:8px;max-width:min(360px,calc(100vw - 36px));pointer-events:none}
.toast{pointer-events:auto;border:1px solid var(--line);border-radius:16px;background:linear-gradient(180deg,color-mix(in srgb,var(--glass) 96%,#000 4%),var(--glass));box-shadow:0 16px 44px rgba(0,0,0,.4);padding:12px 14px;display:flex;flex-direction:column;gap:8px;animation:toastIn .24s ease}
@keyframes toastIn{from{opacity:0;transform:translateY(10px)}}
.toast-text{font-size:13.5px;line-height:1.45;color:var(--text)}
.toast-actions{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.toast-actions button{border:1px solid var(--line);background:color-mix(in srgb,var(--a) 10%,transparent);border-radius:99px;padding:5px 11px;font-size:11.5px;cursor:pointer;color:var(--text);font-family:inherit}
.toast-actions button:hover{border-color:var(--a)}
.toast-actions .toast-x{margin-left:auto;border-color:transparent;background:none;color:var(--dim)}
'''
UPGRADE_CSS += r'''
/* ===== Daylight: soft paper, warm ink, calm and natural ===== */
html[data-theme=daylight]{color-scheme:light}
html[data-theme=daylight] body{background:var(--bg1);color:var(--text)}
html[data-theme=daylight] body::after{background:radial-gradient(ellipse at 50% 0%,rgba(255,255,255,.65),transparent 64%)}
html[data-theme=daylight] .hud{color:rgba(120,104,82,.16);text-shadow:none}
html[data-theme=daylight] #empty p,html[data-theme=daylight] #setup p{text-shadow:none;color:var(--dim)}
html[data-theme=daylight] #empty h1,html[data-theme=daylight] #setup h1{text-shadow:none}
html[data-theme=daylight] .gold{background:linear-gradient(160deg,#6f3a12,#8f4c1e 52%,#b87434);-webkit-background-clip:text;background-clip:text;color:transparent}
html[data-theme=daylight] .brand span{color:var(--text)}
html[data-theme=daylight] #nav button{color:#7a6d5e}
html[data-theme=daylight] #nav button:hover{color:#2d2620;border-color:rgba(125,92,58,.24)}
html[data-theme=daylight] #nav button.on{color:var(--on);background:linear-gradient(135deg,var(--a),var(--b));box-shadow:0 4px 12px rgba(120,80,40,.22)}
html[data-theme=daylight] .chip{background:rgba(255,253,249,.8);border-color:rgba(125,92,58,.18);box-shadow:0 2px 8px rgba(90,70,45,.06);color:var(--text)}
html[data-theme=daylight] .chip:hover{border-color:var(--a);box-shadow:0 4px 14px rgba(120,80,40,.15)}
html[data-theme=daylight] .bot .bubble{background:rgba(255,253,249,.86);border-color:rgba(125,92,58,.16);box-shadow:0 2px 10px rgba(90,70,45,.08);color:var(--text)}
html[data-theme=daylight] .bubble.err{color:#a4262c;border-color:#d96a70}
html[data-theme=daylight] .user .bubble{color:var(--on);background:linear-gradient(135deg,var(--a),var(--b));box-shadow:0 4px 14px rgba(150,95,45,.22)}
html[data-theme=daylight] #composer{background:rgba(255,253,249,.92);border-color:rgba(125,92,58,.2);box-shadow:0 6px 22px rgba(90,70,45,.1)}
html[data-theme=daylight] #composer textarea{color:var(--text)}
html[data-theme=daylight] textarea::placeholder,html[data-theme=daylight] input::placeholder{color:#9a8d7e}
html[data-theme=daylight] #pill{background:rgba(255,253,249,.9);box-shadow:0 2px 8px rgba(90,70,45,.08)}
html[data-theme=daylight] .timer{background:rgba(255,253,249,.9);box-shadow:0 2px 10px rgba(90,70,45,.1)}
html[data-theme=daylight] .icon{color:#8a5a2b}
html[data-theme=daylight] .icon:hover{background:rgba(143,76,30,.08)}
html[data-theme=daylight] .orb.big{filter:none}
html[data-theme=daylight] .hero{background:linear-gradient(135deg,rgba(255,253,249,.92),rgba(248,241,231,.9));border-color:rgba(125,92,58,.18);box-shadow:0 8px 26px rgba(90,70,45,.09)}
html[data-theme=daylight] .hero::before{background:radial-gradient(120% 140% at 0% 0%,rgba(143,76,30,.09),transparent 56%),radial-gradient(90% 120% at 100% 0%,rgba(184,116,52,.1),transparent 62%)}
html[data-theme=daylight] .card,html[data-theme=daylight] .tl-item,html[data-theme=daylight] .mem-card{background:rgba(255,253,249,.88);border-color:rgba(125,92,58,.16);box-shadow:0 3px 12px rgba(90,70,45,.07)}
html[data-theme=daylight] .stat,html[data-theme=daylight] .qa,html[data-theme=daylight] .today-habit,html[data-theme=daylight] .searchbox,html[data-theme=daylight] .addrow input,html[data-theme=daylight] .addrow textarea,html[data-theme=daylight] .focus-modes button,html[data-theme=daylight] .mood-row button,html[data-theme=daylight] .focus-custom input,html[data-theme=daylight] #journalText{background:rgba(255,253,249,.82);border-color:rgba(125,92,58,.18);color:var(--text)}
html[data-theme=daylight] .today-habit.on,html[data-theme=daylight] .mood-row button.on,html[data-theme=daylight] .stat:hover{background:rgba(143,76,30,.08);border-color:var(--a)}
html[data-theme=daylight] .addrow input:focus,html[data-theme=daylight] .searchbox:focus,html[data-theme=daylight] #journalText:focus{border-color:var(--a);box-shadow:0 0 0 3px rgba(143,76,30,.12)}
html[data-theme=daylight] .hero-today{background:linear-gradient(135deg,rgba(255,248,238,.95),rgba(252,244,232,.92) 55%,rgba(235,242,238,.95))}
html[data-theme=daylight] .hero-journal{background:linear-gradient(180deg,rgba(250,244,235,.9),rgba(255,253,249,.9))}
html[data-theme=daylight] .journal-paper{background-image:repeating-linear-gradient(180deg,transparent 0,transparent 31px,rgba(143,76,30,.07) 32px)}
html[data-theme=daylight] .cal-badge,html[data-theme=daylight] .today-badge,html[data-theme=daylight] .pill-count{background:rgba(255,253,249,.8);border-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .habit-icon,html[data-theme=daylight] .mem-tag,html[data-theme=daylight] .je-mood{background:rgba(143,76,30,.07);border-color:rgba(143,76,30,.18)}
html[data-theme=daylight] .fring-bg{stroke:rgba(143,76,30,.14)}
html[data-theme=daylight] .hday,html[data-theme=daylight] .tl-time small,html[data-theme=daylight] .note-time,html[data-theme=daylight] .je-date,html[data-theme=daylight] .habit-copy small,html[data-theme=daylight] .next-time small{color:#7d6f60}
html[data-theme=daylight] .tl-head i{background:linear-gradient(90deg,rgba(125,92,58,.24),transparent)}
html[data-theme=daylight] .note-card.nc-0{--nc:#c99a2e}.note-card.nc-1{--nc:#c9662e}
html[data-theme=daylight] .note-card.nc-2{--nc:#2e9e80}
html[data-theme=daylight] .note-card.nc-3{--nc:#8662c9}
html[data-theme=daylight] .note-card.nc-4{--nc:#3f8fc9}
html[data-theme=daylight] .notes-stack span{background:rgba(255,253,249,.8);border-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .notes-stack span:nth-child(3){background:linear-gradient(160deg,rgba(250,236,220,.95),rgba(255,253,249,.9))}
html[data-theme=daylight] .empty-note{border-color:rgba(125,92,58,.22)}
html[data-theme=daylight] #drawer{background:linear-gradient(180deg,rgba(255,253,248,.985),rgba(244,237,227,.985));box-shadow:-24px 0 60px rgba(70,55,35,.16);border-left-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .drawer-head h2{color:var(--a)}
html[data-theme=daylight] .drawer-head{border-bottom-color:rgba(125,92,58,.16)}
html[data-theme=daylight] .tabs{background:rgba(143,76,30,.05);border-color:rgba(125,92,58,.16)}
html[data-theme=daylight] .tabs button{color:#7a6d5e}
html[data-theme=daylight] .tabs button:hover{color:var(--text)}
html[data-theme=daylight] .tabs button.on{color:var(--on);background:linear-gradient(135deg,var(--a),var(--b));box-shadow:0 4px 12px rgba(120,80,40,.2)}
html[data-theme=daylight] #drawer section{background:rgba(255,255,255,.52);border-color:rgba(125,92,58,.14);color:var(--text)}
html[data-theme=daylight] #drawer[data-tab="general"] section[data-tab="general"]{background:rgba(255,253,249,.66);border-left-color:rgba(143,76,30,.4)}
html[data-theme=daylight] #drawer[data-tab="voice"] section[data-tab="voice"]{background:linear-gradient(160deg,rgba(255,243,246,.75),rgba(255,253,249,.55) 60%);border-color:rgba(200,90,120,.2)}
html[data-theme=daylight] #drawer[data-tab="look"] section[data-tab="look"]{background:linear-gradient(150deg,rgba(246,241,255,.8),rgba(255,253,249,.55) 62%);border-color:rgba(130,95,200,.2)}
html[data-theme=daylight] #drawer[data-tab="apps"] section[data-tab="apps"]{background:linear-gradient(160deg,rgba(238,247,255,.8),rgba(255,253,249,.55) 60%);border-color:rgba(60,130,180,.2);border-left-color:rgba(60,130,180,.5)}
html[data-theme=daylight] #drawer[data-tab="data"] section[data-tab="data"]{background:linear-gradient(160deg,rgba(238,250,245,.8),rgba(255,253,249,.55) 60%);border-color:rgba(30,140,110,.2);border-left-color:rgba(30,140,110,.5)}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"]{background:linear-gradient(170deg,#1d2620,#161d18);border-color:rgba(159,232,112,.22);border-left-color:rgba(159,232,112,.55);color:#dfe9da}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] label,html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] .field{color:#b9c9b0}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] .hint{color:#93a48a}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] h3.sub{color:#9fe870}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] input:not([type=range]):not([type=checkbox]),html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] textarea,html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] select{background:rgba(0,0,0,.34);border-color:rgba(159,232,112,.24);color:#e6f1df}
html[data-theme=daylight] #drawer[data-tab="ai"] section[data-tab="ai"] select option{background:#101812;color:#e6f1df}
html[data-theme=daylight] #drawer .hint{color:#7a6d5e}
html[data-theme=daylight] #drawer input:not([type=range]):not([type=checkbox]),html[data-theme=daylight] #drawer textarea,html[data-theme=daylight] #drawer select{background:rgba(255,255,255,.92);border-color:rgba(125,92,58,.2);color:var(--text)}
html[data-theme=daylight] #drawer select option{background:#fffdf8;color:var(--text)}
html[data-theme=daylight] #drawer label,html[data-theme=daylight] #drawer .field{color:#7a6d5e}
html[data-theme=daylight] #drawer label.check{color:var(--text);background:rgba(255,255,255,.6);border-color:rgba(125,92,58,.12)}
html[data-theme=daylight] #drawer label.check:hover{border-color:rgba(143,76,30,.35);background:rgba(255,255,255,.86)}
html[data-theme=daylight] #drawer .drawer-actions button{background:rgba(255,255,255,.72);border-color:rgba(125,92,58,.2);color:var(--text)}
html[data-theme=daylight] #drawer .drawer-actions button.ghost{background:rgba(143,76,30,.05);color:#6d5f50}
html[data-theme=daylight] #drawer .drawer-actions button:hover{border-color:var(--a)}
html[data-theme=daylight] .tab-intro{background:linear-gradient(120deg,rgba(143,76,30,.07),transparent 65%);border-color:rgba(125,92,58,.16)}
html[data-theme=daylight] .tab-intro small{color:#7a6d5e}
html[data-theme=daylight] .dstat{background:rgba(255,255,255,.7);border-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .palette-card,html[data-theme=daylight] .toast{background:linear-gradient(180deg,rgba(255,253,249,.98),rgba(246,239,229,.98));border-color:rgba(125,92,58,.2);box-shadow:0 24px 70px rgba(70,55,35,.24)}
html[data-theme=daylight] .overlay{background:rgba(52,42,30,.34)}
html[data-theme=daylight] .palette-item:hover,html[data-theme=daylight] .palette-item.sel{background:rgba(143,76,30,.08);border-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .toast-actions button{background:rgba(143,76,30,.08);border-color:rgba(125,92,58,.2);color:var(--text)}
html[data-theme=daylight] #scrim{background:rgba(52,42,30,.28)}
html[data-theme=daylight] .swatches button.on{border-color:var(--a)}
html[data-theme=daylight] #quickstart{background:rgba(255,253,249,.86);box-shadow:0 8px 24px rgba(90,70,45,.1);border-color:rgba(125,92,58,.18)}
html[data-theme=daylight] .fill{background:linear-gradient(90deg,var(--b),var(--a));box-shadow:none}
html[data-theme=daylight] #timers .timer{box-shadow:0 2px 10px rgba(90,70,45,.1)}
html[data-theme=daylight] #empty p{color:#4b3a28;font-weight:500;text-shadow:0 0 10px var(--bg0),0 0 18px var(--bg0),0 0 26px var(--bg0)}
'''
UPGRADE_NAV = '''  <nav id="nav">
    <button data-view="chat" class="on">Chat</button><button data-view="today">Today</button>
    <button data-view="focus">Focus</button><button data-view="habits">Habits</button>
    <button data-view="journal">Journal</button><button data-view="schedule">Schedule</button>
    <button data-view="notes">Notes</button><button data-view="memory">Memory</button>
  </nav>'''

VIEW_EXTRA = '''<main id="v-today" class="screen view" hidden><div class="vpage"><div class="vwrap">
  <section class="hero hero-today">
    <div class="today-top">
      <div><div class="eyebrow">Your day at a glance</div><h1>Good <span id="todayGreet">morning</span>, <span class="gold" id="todayName">friend</span>.</h1><p class="sub" id="todayLine">Here is what today looks like.</p></div>
      <div class="today-badge" id="todayDate"></div>
    </div>
    <div class="today-stats">
      <button class="stat" data-act="goto" data-view="schedule"><b id="statEvents">0</b><small>upcoming</small></button>
      <button class="stat" data-act="goto" data-view="habits"><b id="statHabits">0/0</b><small>habits done</small></button>
      <button class="stat" data-act="goto" data-view="focus"><b id="statFocus">0</b><small>focus sessions</small></button>
      <button class="stat" data-act="goto" data-view="notes"><b id="statNotes">0</b><small>notes saved</small></button>
    </div>
  </section>
  <div class="today-grid">
    <section class="card">
      <div class="card-head"><h3>Up next</h3><button class="mini-link" data-act="goto" data-view="schedule">Open schedule</button></div>
      <div id="todayNext"></div>
    </section>
    <section class="card">
      <div class="card-head"><h3>Habits today</h3><button class="mini-link" data-act="goto" data-view="habits">All habits</button></div>
      <div id="todayHabits" class="today-habits"></div>
    </section>
  </div>
  <section class="card">
    <div class="card-head"><h3>Jump back in</h3><span class="eyebrow">One tap</span></div>
    <div class="quick-grid">
      <button class="qa" data-act="focus-start"><span>&#9719;</span>Start a 25 minute focus session</button>
      <button class="qa" data-act="goto" data-view="journal"><span>&#9998;</span>Write in your journal</button>
      <button class="qa" data-act="goto" data-view="notes"><span>&#9636;</span>Add a note</button>
      <button class="qa" data-act="goto" data-view="habits"><span>&#10022;</span>Check off a habit</button>
      <button class="qa" data-act="palette"><span>&#8984;</span>Search everything</button>
      <button class="qa" data-act="export"><span>&#8681;</span>Export as Markdown</button>
    </div>
  </section>
</div></div></main>
<main id="v-focus" class="screen view" hidden><div class="vpage"><div class="vwrap narrow">
  <section class="hero hero-focus">
    <div class="eyebrow">Focus timer</div>
    <h1>Make room for <span class="gold">one thing</span>.</h1>
    <div class="focus-ring-wrap">
      <svg class="focus-ring" viewBox="0 0 240 240" aria-hidden="true"><circle class="fring-bg" cx="120" cy="120" r="104"/><circle class="fring-fg" id="focusRing" cx="120" cy="120" r="104" stroke-dasharray="653.45" stroke-dashoffset="0"/></svg>
      <div class="focus-center"><div class="focus-time" id="focusTime">25:00</div><div class="focus-label" id="focusLabel">Ready</div></div>
    </div>
    <div class="focus-modes" id="focusModes">
      <button data-mode="focus" class="on">Focus 25</button><button data-mode="short">Short break 5</button><button data-mode="long">Long break 15</button>
    </div>
    <div class="focus-actions">
      <button class="primary" id="focusToggle">Start focus</button>
      <button class="ghost" id="focusReset">Reset</button>
      <span class="focus-custom"><input id="focusCustom" type="number" min="1" max="180" placeholder="Min"><button class="ghost" id="focusSet">Set</button></span>
    </div>
  </section>
  <section class="card">
    <div class="card-head"><h3>Today's sessions</h3><button class="mini-link" id="focusTodayReset">Clear count</button></div>
    <div class="focus-dots" id="focusDots"></div>
    <p class="hint" id="focusCount" style="margin:0">No sessions yet today. Start when you are ready.</p>
  </section>
</div></div></main>
<main id="v-habits" class="screen view" hidden><div class="vpage"><div class="vwrap">
  <section class="hero hero-habits">
    <div class="habit-hero-ring">
      <svg viewBox="0 0 110 110" aria-hidden="true"><circle class="fring-bg" cx="55" cy="55" r="46"/><circle class="fring-fg" id="habitRing" cx="55" cy="55" r="46" stroke-dasharray="289.03" stroke-dashoffset="289.03"/></svg>
      <div id="habitPct">0%</div>
    </div>
    <div class="habit-hero-copy">
      <div class="eyebrow">Habits</div>
      <h1>Small steps, <span class="gold">every day</span>.</h1>
      <p class="sub" id="habitLine">Add a habit you want to keep. Check it off each day and watch the streak grow.</p>
      <form class="addrow" id="addHabit"><input id="habitText" placeholder="e.g. Drink a glass of water" required><button class="primary sm">Add habit</button></form>
    </div>
  </section>
  <div id="habitList" class="lists"></div>
</div></div></main>
<main id="v-journal" class="screen view" hidden><div class="vpage"><div class="vwrap narrow">
  <section class="hero hero-journal">
    <div class="journal-paper">
      <div class="eyebrow">Journal</div>
      <h1>A quiet page for <span class="gold">your thoughts</span>.</h1>
      <p class="sub">How did today feel? Pick a mood and write a few lines.</p>
      <div class="mood-row" id="journalMoods">
        <button type="button" data-mood="great">&#9786;<span>Great</span></button>
        <button type="button" data-mood="good" class="on">&#9788;<span>Good</span></button>
        <button type="button" data-mood="okay">&#9728;<span>Okay</span></button>
        <button type="button" data-mood="low">&#9730;<span>Low</span></button>
        <button type="button" data-mood="rough">&#9748;<span>Rough</span></button>
      </div>
      <textarea id="journalText" placeholder="Write as much or as little as you like..."></textarea>
      <div class="row-actions"><button class="primary" id="journalSave">Save entry</button><span class="hint" id="journalHint" style="margin:0"></span></div>
    </div>
  </section>
  <div class="journal-tools"><input class="searchbox" id="journalFilter" placeholder="Search your journal..."><span class="pill-count" id="journalCount">0 entries</span></div>
  <div id="journalList" class="journal-list"></div>
</div></div></main>'''

VIEW_SCHEDULE = '''<main id="v-schedule" class="screen view" hidden><div class="vpage"><div class="vwrap">
  <section class="hero hero-schedule">
    <div class="cal-badge"><span id="schMonth">DEC</span><b id="schDay">25</b></div>
    <div class="hero-copy"><div class="eyebrow">Schedule</div><h1>Your time, <span class="gold">laid out</span>.</h1><p class="sub" id="schSub">Appointments, reminders and plans live here. Ask Raphael to add one in plain words.</p>
      <form class="addrow" id="addSchedule"><input id="schTitle" placeholder="Appointment title" required><input id="schWhen" type="datetime-local" required><button class="primary sm">Add</button></form>
    </div>
  </section>
  <div class="tool-row"><input class="searchbox" id="schFilter" placeholder="Search schedule..."><span class="pill-count" id="schCount">0</span></div>
  <div id="schList" class="timeline"></div>
</div></div></main>'''

VIEW_NOTES = '''<main id="v-notes" class="screen view" hidden><div class="vpage"><div class="vwrap">
  <section class="hero hero-notes">
    <div class="notes-stack" aria-hidden="true"><span></span><span></span><span></span></div>
    <div class="hero-copy"><div class="eyebrow">Notes</div><h1>Little thoughts, <span class="gold">kept safe</span>.</h1><p class="sub">Jot something down before it slips away. Pin the ones you need close.</p></div>
    <form class="addrow" id="addNote"><input id="noteText" placeholder="Take a note..." required><button class="primary sm">Add</button></form>
  </section>
  <div class="tool-row"><input class="searchbox" id="noteFilter" placeholder="Search notes..."><span class="pill-count" id="noteCount">0</span></div>
  <div id="noteList" class="note-grid"></div>
</div></div></main>'''

VIEW_MEMORY = '''<main id="v-memory" class="screen view" hidden><div class="vpage"><div class="vwrap">
  <section class="hero hero-memory">
    <div class="orbit-dots" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
    <div class="eyebrow">Memory</div><h1>Things Raphael <span class="gold">remembers</span>.</h1><p class="sub">Facts you tell Raphael to keep: the small things that make answers feel personal.</p>
    <form class="addrow" id="addMem"><input id="memText" placeholder="e.g. My dentist is Dr. Lee" required><button class="primary sm">Add</button></form>
  </section>
  <div class="tool-row"><input class="searchbox" id="memFilter" placeholder="Search memory..."><span class="pill-count" id="memCount">0</span></div>
  <div id="memList" class="mem-grid"></div>
</div></div></main>'''
START_TAB_UI = '''    <label>Wake word<input data-key="wakeWord" spellcheck="false"></label>
    <label>Tab to open first<select data-key="startTab"><option value="chat">Chat</option><option value="today">Today</option><option value="focus">Focus</option><option value="habits">Habits</option><option value="journal">Journal</option><option value="schedule">Schedule</option><option value="notes">Notes</option><option value="memory">Memory</option></select></label>'''

VOICE_EXTRA_UI = '''    <p class="hint">Offline Whisper is a small speech model that runs on your PC (one-time ~150 MB download). Nothing you say leaves your computer.</p>
    <label class="check"><input type="checkbox" data-key="voiceClarity"> Ask me to repeat when speech is unclear</label>
    <p class="hint">If a word is muffled or the microphone is not sure, Raphael reads it back or asks you to say it again. Names like “Raphael” and “Rafael” count as the same name.</p>
    <label>Clarity threshold <span class="hint" id="vthVal" style="text-transform:none;letter-spacing:0"></span><input type="range" min="0.35" max="0.95" step="0.01" data-key="voiceThreshold"></label>'''

LOOK_CHIMES_UI = '''    <label class="check"><input type="checkbox" data-key="animated"> Animated background (turn off to save battery)</label>
    <label class="check"><input type="checkbox" data-key="chimes"> Gentle chimes for focus and reminders</label>
    <p class="hint">Soft tones made inside the app. No sound files are downloaded.</p>
    <div class="drawer-actions"><button id="chimeTest" class="ghost">Play a test chime</button></div>'''

DATA_TAB_UI = '''  <section data-tab="data" hidden>
    <p class="hint">Everything Raphael keeps lives on this computer. Take it with you or clear it any time.</p>
    <div class="data-stats" id="dataStats"></div>
    <div class="drawer-actions"><button id="exportMd">Export as Markdown</button><button id="exportJson" class="ghost">Save backup file</button></div>
    <div class="drawer-actions"><button id="copySummary" class="ghost">Copy a text summary</button></div>
    <p class="hint">Markdown opens in any notes app. The backup file brings everything back through Import data in Advanced.</p>
    <p class="hint" id="dataOut"></p>
  </section>
'''

DEV_LAB_UI = '''    <div id="backupOut" class="hint"></div>
    <div id="devLab">
      <h3 class="sub">Developer lab</h3>
      <p class="hint">Tools for testing and tuning. Everything here stays on this computer.</p>
      <h3 class="sub">Test a spoken phrase</h3>
      <div class="dev-row"><label>Phrase<input id="devVoiceText" placeholder="close rafael" spellcheck="false"></label><label class="dev-conf">Confidence<input id="devVoiceConf" type="number" min="0" max="1" step="0.05" value="0.5"></label></div>
      <div class="dev-row"><label class="check"><input type="checkbox" id="devVoiceSim"> Dry run only (do not run the command)</label></div>
      <div class="drawer-actions"><button id="devVoiceRun">Send test phrase</button><button id="devVoiceClear" class="ghost">Clear log</button></div>
      <div class="dev-log" id="devVoiceLog"></div>
      <h3 class="sub">Run a command</h3>
      <div class="dev-row"><label style="flex:1">Command<input id="devCmd" placeholder="e.g. start a focus session" spellcheck="false"></label></div>
      <div class="drawer-actions"><button id="devCmdRun">Run command</button><button id="devCmdSay" class="ghost">Run and speak</button></div>
      <h3 class="sub">Inspect and copy</h3>
      <div class="drawer-actions"><button id="devInspectBtn" class="ghost">Show saved data</button><button id="devCopyState" class="ghost">Copy all data</button></div>
      <textarea id="devInspect" rows="3" readonly hidden></textarea>
      <h3 class="sub">Storage</h3>
      <div class="dev-stats" id="devStorage"></div>
      <h3 class="sub">Self-test</h3>
      <div class="drawer-actions"><button id="devSelfTest">Run self-test</button><button id="devCopyDiag" class="ghost">Copy results</button></div>
      <div class="dev-stats" id="devDiag"></div>
      <h3 class="sub">Quick checks</h3>
      <div class="dev-row wrap"><label style="flex:1">Clarity threshold <span class="hint" id="devThrVal" style="text-transform:none;letter-spacing:0"></span><input type="range" min="0.35" max="0.95" step="0.01" data-key="voiceThreshold"></label></div>
      <div class="dev-row wrap"><input id="devWake" placeholder="Wake word" data-key="wakeWord" spellcheck="false" style="flex:1;min-width:120px"><button id="devRemind" class="ghost">Test reminder</button></div>
      <h3 class="sub">Reset and reload</h3>
      <div class="dev-grid">
        <button id="devClearChat" class="ghost">Clear chat history</button>
        <button id="devResetSettings" class="ghost">Reset settings</button>
        <button id="devReload" class="ghost">Reload window</button>
        <button id="devWipe" class="ghost danger">Wipe everything</button>
      </div>
      <p class="hint" id="devLabOut"></p>
    </div>
  </section>'''

OVERLAYS_UI = '''<div id="palette" class="overlay" hidden>
  <div class="palette-card" role="dialog" aria-label="Search Raphael">
    <div class="palette-head"><span class="palette-icon">&#8984;</span><input id="paletteInput" placeholder="Search tabs, notes, memory, actions..." autocomplete="off" spellcheck="false"><kbd>Esc</kbd></div>
    <div class="palette-list" id="paletteList"></div>
    <div class="palette-foot"><span>&#8593;&#8595; move</span><span>&#8629; open</span><span>Ctrl K to open anywhere</span></div>
  </div>
</div>
<div id="shortcuts" class="overlay" hidden>
  <div class="palette-card shortcuts-card" role="dialog" aria-label="Keyboard shortcuts">
    <div class="palette-head"><b>Keyboard shortcuts</b><kbd>Esc</kbd></div>
    <div class="shortcut-grid">
      <div class="sc-row"><span>Search everything</span><kbd>Ctrl / Cmd + K</kbd></div>
      <div class="sc-row"><span>Developer options</span><kbd>Tap the circle in the top left 7 times</kbd></div>
      <div class="sc-row"><span>This cheat sheet</span><kbd>?</kbd></div>
      <div class="sc-row"><span>Close a panel or palette</span><kbd>Esc</kbd></div>
      <div class="sc-row"><span>Send a message</span><kbd>Enter</kbd></div>
    </div>
  </div>
</div>
<div id="toasts" aria-live="polite"></div>
'''
UPGRADE_JS = r'''
/* ================= New tabs, homepages, voice clarity, dev lab ================= */
const MOODS = { great: { label: 'Great', emoji: '☺' }, good: { label: 'Good', emoji: '☼' }, okay: { label: 'Okay', emoji: '☀' }, low: { label: 'Low', emoji: '☂' }, rough: { label: 'Rough', emoji: '☔' } };
const HABIT_EMOJIS = ['✦', '💧', '📖', '🏃', '🧘', '🥗', '😴', '✍️', '🎯', '🌿', '💪', '🎵'];
const escH = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let noteQuery = '', memQuery = '', schQuery = '', journalQuery = '';
let journalMood = 'good', habitEmojiIndex = 0;
let pendingClarify = null;
const voiceLog = [];
function dayKey(d) { d = d ? new Date(d) : new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
function dayOffset(n) { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + n); return dayKey(d); }
function prettyDay(t) { const d = new Date(t), n = new Date(), diff = Math.round((new Date(dayKey(d)) - new Date(dayKey(n))) / 864e5); if (diff === 0) return 'Today'; if (diff === 1) return 'Tomorrow'; if (diff === -1) return 'Yesterday'; return d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); }
function prettyTime(t) { return new Date(t).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); }
function fmtAgo(t) { const d = Date.now() - t; if (d < 60000) return 'just now'; if (d < 3600000) return Math.floor(d / 60000) + 'm ago'; if (d < 86400000) return Math.floor(d / 3600000) + 'h ago'; if (d < 7 * 86400000) return Math.floor(d / 86400000) + 'd ago'; return new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); }
function fmtLeft(ms) { const s = Math.max(0, Math.ceil(ms / 1000)); return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0'); }
/* Gentle chimes, made with the built-in audio engine. */
let audioCtx = null;
const CHIME_NOTES = { focus: [[523.25, 0], [659.25, 0.14], [783.99, 0.28]], done: [[783.99, 0], [659.25, 0.16], [523.25, 0.32]], soft: [[440, 0], [554.37, 0.12]] };
function chime(kind, force) {
  if (!force && S && S.chimes === false) return;
  try {
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    if (!audioCtx) audioCtx = new AC();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const t0 = audioCtx.currentTime + 0.02, notes = CHIME_NOTES[kind] || CHIME_NOTES.soft;
    for (const pair of notes) {
      for (const lvl of [[1, 0.11], [2, 0.03]]) {
        const o = audioCtx.createOscillator(), g = audioCtx.createGain();
        o.type = 'sine'; o.frequency.value = pair[0] * lvl[0];
        g.gain.setValueAtTime(0.0001, t0 + pair[1]); g.gain.exponentialRampToValueAtTime(lvl[1], t0 + pair[1] + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t0 + pair[1] + 0.9);
        o.connect(g); g.connect(audioCtx.destination); o.start(t0 + pair[1]); o.stop(t0 + pair[1] + 0.95);
      }
    }
  } catch (e) {}
}
/* Small corner messages with optional actions. */
function toast(text, actions, ms) {
  const box = $('toasts'); if (!box) return null;
  const el = document.createElement('div'); el.className = 'toast';
  const p = document.createElement('div'); p.className = 'toast-text'; p.textContent = text; el.append(p);
  const rw = document.createElement('div'); rw.className = 'toast-actions';
  (actions || []).forEach((a) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = a.label; b.onclick = () => { try { a.run(); } catch (e) {} if (!a.keep) el.remove(); }; rw.append(b); });
  const x = document.createElement('button'); x.type = 'button'; x.className = 'toast-x'; x.textContent = 'Dismiss'; x.onclick = () => el.remove(); rw.append(x);
  el.append(rw); box.append(el);
  if (ms !== 0) setTimeout(() => { try { el.remove(); } catch (e) {} }, ms || 9000);
  return el;
}
function showReminder(title) {
  title = String(title || 'Reminder').trim() || 'Reminder';
  window.__raphReminderToast = toast('Reminder: ' + title, [
    { label: 'Got it', run: () => {} },
    { label: 'Snooze 5 min', run: () => __raphSnooze(5) },
    { label: 'Snooze 10 min', run: () => __raphSnooze(10) },
  ], 0);
  chime('done');
  window.__raphLastReminder = { title, at: Date.now() };
}
async function __raphSnooze(min) {
  const m = Math.max(1, Math.round(Number(min) || 5));
  if (!window.__raphLastReminder || !window.__raphLastReminder.title) return { ok: false, error: 'There is no reminder to snooze right now.' };
  const title = 'Snoozed: ' + window.__raphLastReminder.title;
  try { await api.addData('schedule', { title, when: Date.now() + m * 60000 }); toast('Snoozed for ' + m + ' minutes.'); } catch (e) {}
  window.__raphLastReminder = null;
  return { ok: true, text: 'Okay, I will remind you again in ' + m + ' minutes.', show: true };
}
async function copyText(text) {
  try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(text); return true; } } catch (e) {}
  try { const ta = document.createElement('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.append(ta); ta.select(); const good = document.execCommand('copy'); ta.remove(); return good; } catch (e) { return false; }
}
function downloadText(name, text, type) {
  try { const blob = new Blob([text], { type: type || 'text/plain;charset=utf-8' }); const a = document.createElement('a'); const url = URL.createObjectURL(blob); a.href = url; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1500); return true; } catch (e) { return false; }
}
function buildMarkdown() {
  const L = [];
  L.push('# Raphael backup', '', 'Saved ' + new Date().toLocaleString('en-US'), '');
  L.push('## Schedule', '');
  const sched = [...(data.schedule || [])].sort((a, b) => a.when - b.when);
  if (sched.length) sched.forEach((e) => L.push('- [' + (e.done ? 'x' : ' ') + '] ' + prettyDay(e.when) + ' ' + prettyTime(e.when) + ' - ' + e.title)); else L.push('Nothing scheduled.');
  L.push('', '## Notes', '');
  if ((data.notes || []).length) (data.notes || []).forEach((n) => { L.push('### ' + new Date(n.at || Date.now()).toLocaleString('en-US') + (n.pinned ? ' (pinned)' : ''), '', String(n.text || '').trim(), ''); }); else L.push('No notes yet.');
  L.push('', '## Memory', '');
  if ((data.memory || []).length) (data.memory || []).forEach((m) => L.push('- ' + m.text)); else L.push('Nothing saved.');
  L.push('', '## Habits', '');
  const habits = data.habits || [];
  if (habits.length) habits.forEach((h) => { const hist = h.history || {}, keys = Object.keys(hist).filter((k) => hist[k]).sort(); L.push('- ' + (h.emoji || '') + ' ' + h.name + ' - ' + keys.length + ' check-in' + (keys.length === 1 ? '' : 's') + (keys.length ? ' (' + keys.slice(-10).join(', ') + ')' : '')); }); else L.push('No habits yet.');
  L.push('', '## Journal', '');
  const jr = [...(data.journal || [])].sort((a, b) => (b.at || 0) - (a.at || 0));
  if (jr.length) jr.forEach((e) => { const m = MOODS[e.mood] || MOODS.good; L.push('### ' + new Date(e.at || Date.now()).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }) + ' - ' + m.label, '', String(e.text || '').trim(), ''); }); else L.push('No journal entries yet.');
  return L.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n';
}
async function exportMarkdown(opts) {
  const md = buildMarkdown(), name = 'raphael-' + dayKey() + '.md', dl = !(opts && opts.noDownload);
  if (dl) downloadText(name, md, 'text/markdown;charset=utf-8');
  window.__raphMarkdown = md; window.__raphExport = { name, at: Date.now(), size: md.length, downloaded: dl };
  const out = $('dataOut'); if (out) out.textContent = 'Markdown ready (' + md.length + ' characters)' + (dl ? '. Check your Downloads folder.' : '.');
  if (!(opts && opts.silent)) toast(dl ? 'Saved ' + name + ' to your Downloads.' : 'Markdown ready.', [{ label: 'Copy', run: () => copyText(md) }], 6000);
  return { ok: true, text: 'Saved your notes, memory, schedule, habits and journal as ' + name + '.', markdown: md, name, downloaded: dl };
}
async function downloadJsonBackup() {
  try { const j = await api.dumpAll(); downloadText('raphael-backup-' + dayKey() + '.json', JSON.stringify(j, null, 2), 'application/json'); const out = $('dataOut'); if (out) out.textContent = 'Backup saved to your Downloads.'; toast('Backup saved to your Downloads.'); } catch (e) { toast('Could not save the backup.'); }
}
async function copySummary() {
  const d = dataObjClient(); const good = await copyText('Raphael summary (' + new Date().toLocaleString('en-US') + ')\n' + (d.schedule || []).length + ' appointments, ' + (d.notes || []).length + ' notes, ' + (d.memory || []).length + ' memories, ' + (d.habits || []).length + ' habits, ' + (d.journal || []).length + ' journal entries.');
  if (good) toast('Summary copied.'); else toast('Could not copy. Your browser blocked the clipboard.');
}
const dataObjClient = () => ({ schedule: data.schedule || [], notes: data.notes || [], memory: data.memory || [], habits: data.habits || [], journal: data.journal || [] });
'''
UPGRADE_JS += r'''
/* ---- Focus timer ---- */
const FOCUS_MODES = { focus: { label: 'Focus', mins: 25 }, short: { label: 'Short break', mins: 5 }, long: { label: 'Long break', mins: 15 } };
let focusMode = 'focus', focusCustomMins = null;
let focusState = (() => { try { const j = JSON.parse(localStorage.getItem('rph_focus') || '{}'); return { date: j.date || dayKey(), sessions: j.sessions || {}, running: !!j.running, mins: Number(j.mins) || 25, endsAt: Number(j.endsAt) || 0, remaining: Number(j.remaining) || 0, label: j.label || 'Focus' }; } catch (e) { return { date: dayKey(), sessions: {}, running: false, mins: 25, endsAt: 0, remaining: 0, label: 'Focus' }; } })();
function saveFocus() { try { localStorage.setItem('rph_focus', JSON.stringify(focusState)); } catch (e) {} }
function focusTodayCount() { return Number((focusState.sessions || {})[dayKey()]) || 0; }
function focusSetMode(mode) {
  if (!FOCUS_MODES[mode]) return;
  focusMode = mode; focusCustomMins = null;
  if (!focusState.running) { focusState.mins = FOCUS_MODES[mode].mins; focusState.remaining = focusState.mins * 60000; focusState.label = FOCUS_MODES[mode].label; saveFocus(); }
  renderFocus();
}
function focusSetMinutes(min) {
  const m = Math.round(Number(min) || 0);
  if (!(m >= 1 && m <= 180)) { toast('Pick a length between 1 and 180 minutes.'); return false; }
  focusCustomMins = m; focusMode = 'focus';
  if (!focusState.running) { focusState.mins = m; focusState.remaining = m * 60000; focusState.label = 'Focus'; saveFocus(); }
  renderFocus();
  return true;
}
function focusStart(minutes) {
  if (minutes != null && minutes !== '') { if (!focusSetMinutes(minutes)) return false; }
  if (focusState.running) return true;
  if (!focusState.remaining) focusState.remaining = (focusState.mins || 25) * 60000;
  focusState.running = true; focusState.endsAt = Date.now() + focusState.remaining; saveFocus(); chime('focus'); renderFocus(); renderToday();
  return true;
}
function focusStop(silent) {
  if (!focusState.running) return;
  focusState.remaining = Math.max(0, focusState.endsAt - Date.now()); focusState.running = false; saveFocus();
  if (!silent) chime('soft');
  renderFocus(); renderToday();
}
function focusReset() {
  const mode = focusCustomMins ? 'focus' : focusMode, mins = focusCustomMins || (FOCUS_MODES[focusMode] || FOCUS_MODES.focus).mins;
  focusState.running = false; focusState.mins = mins; focusState.remaining = mins * 60000; focusState.label = mode === 'focus' ? 'Focus' : (FOCUS_MODES[mode] || FOCUS_MODES.focus).label; focusState.endsAt = 0; saveFocus(); renderFocus(); renderToday();
}
function focusToggle() { if (focusState.running) focusStop(false); else focusStart(); }
function focusDone() {
  focusState.running = false; focusState.remaining = 0; focusState.endsAt = 0;
  const k = dayKey(); focusState.date = k; focusState.sessions = focusState.sessions || {}; focusState.sessions[k] = (Number(focusState.sessions[k]) || 0) + 1;
  const wasBreak = /break/i.test(focusState.label || ''), nextMode = wasBreak ? 'focus' : 'short';
  focusState.mins = FOCUS_MODES[nextMode].mins; focusState.remaining = focusState.mins * 60000; focusState.label = FOCUS_MODES[nextMode].label;
  focusMode = nextMode; focusCustomMins = null;
  saveFocus(); chime(wasBreak ? 'focus' : 'done'); renderFocus(); renderToday();
  const msg = wasBreak ? 'Break is over. Ready for another focus session?' : 'Focus session complete. Nice work. Take a 5 minute break.';
  toast(msg, [{ label: wasBreak ? 'Start focus' : 'Start break', run: () => { view('focus'); focusSetMode(nextMode); focusStart(); } }], 0);
  if (S && S.speakMode !== 'never') { try { speak(msg); } catch (e) {} }
  window.__raphLastFocus = { at: Date.now(), count: focusState.sessions[k] };
}
function focusTick() {
  if (!focusState.running) return;
  const left = focusState.endsAt - Date.now();
  if (left <= 0) { focusDone(); return; }
  focusState.remaining = left;
  const t = $('focusTime'), ring = $('focusRing');
  if (t) t.textContent = fmtLeft(left);
  if (ring) { const total = Math.max(1, (focusState.mins || 25) * 60000); ring.style.strokeDashoffset = String(653.45 * (1 - Math.max(0, Math.min(1, left / total)))); }
}
function renderFocus() {
  const t = $('focusTime'); if (!t) return;
  const left = focusState.running ? Math.max(0, focusState.endsAt - Date.now()) : focusState.remaining;
  t.textContent = fmtLeft(left);
  const lbl = $('focusLabel'); if (lbl) lbl.textContent = focusState.running ? (focusState.label || 'Focus') : ((focusState.label || 'Focus') + ' · ready');
  const ring = $('focusRing'); if (ring) { const total = Math.max(1, (focusState.mins || 25) * 60000); ring.style.strokeDashoffset = String(653.45 * (1 - Math.max(0, Math.min(1, left / total)))); }
  const btn = $('focusToggle'); if (btn) btn.textContent = focusState.running ? 'Pause' : (focusState.remaining && focusState.remaining < (focusState.mins || 25) * 60000 ? 'Resume' : 'Start focus');
  document.querySelectorAll('#focusModes button').forEach((b) => b.classList.toggle('on', b.dataset.mode === focusMode && !focusCustomMins));
  const n = focusTodayCount(), dots = $('focusDots');
  if (dots) dots.innerHTML = Array.from({ length: Math.max(4, Math.min(n + 1, 12)) }, (_, i) => `<span class="fdot${i < n ? ' on' : ''}"></span>`).join('');
  const cnt = $('focusCount'); if (cnt) cnt.textContent = n ? `${n} session${n === 1 ? '' : 's'} today. ${n >= 4 ? 'That is a strong day.' : 'Keep going at your own pace.'}` : 'No sessions yet today. Start when you are ready.';
}
/* ---- Habits ---- */
function habitStreak(h) {
  const hist = h.history || {};
  if (hist[dayOffset(0)]) { let n = 0; for (let i = 0; n < 3660 && hist[dayOffset(-i)]; i++) n++; return n; }
  let n = 0; for (let i = 1; n < 3660 && hist[dayOffset(-i)]; i++) n++; return n;
}
function renderHabits() {
  const box = $('habitList'); if (!box) return;
  const list = data.habits || [], k = dayKey();
  const dayList = [-3, -2, -1, 0, 1, 2, 3].map((o) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + o); return { key: dayKey(d), wd: d.toLocaleDateString('en-US', { weekday: 'short' }).slice(0, 2), num: d.getDate(), today: o === 0 }; });
  const doneToday = list.filter((h) => (h.history || {})[k]).length, pct = list.length ? Math.round(doneToday / list.length * 100) : 0;
  const pctEl = $('habitPct'); if (pctEl) pctEl.textContent = pct + '%';
  const ring = $('habitRing'); if (ring) ring.style.strokeDashoffset = String(289.03 * (1 - pct / 100));
  const line = $('habitLine'); if (line) line.textContent = list.length ? `${doneToday} of ${list.length} done today.${pct === 100 ? ' Every habit checked. Lovely.' : ''}` : 'Add a habit you want to keep. Check it off each day and watch the streak grow.';
  box.innerHTML = list.length ? list.map((h) => {
    const hist = h.history || {}, on = !!hist[k], streak = habitStreak(h), cells = dayList.map((d) => `<span class="hday${hist[d.key] ? ' on' : ''}${d.today ? ' today' : ''}"><em>${d.today ? 'Today' : d.wd}</em><b>${hist[d.key] ? '✓' : d.num}</b></span>`).join('');
    return `<div class="card habit-card${on ? ' done' : ''}"><div class="habit-main"><span class="habit-icon">${escH(h.emoji || '✦')}</span><div class="habit-copy"><b>${escH(h.name)}</b><small>${streak ? streak + ' day streak' : 'No streak yet'}</small></div><button class="habit-check${on ? ' on' : ''}" data-act="habit" data-id="${escH(h.id)}" title="${on ? 'Uncheck' : 'Check off'}">${on ? '✓' : ''}</button><button class="mini-link remove" data-k="habits" data-id="${escH(h.id)}">Remove</button></div><div class="habit-days">${cells}</div></div>`;
  }).join('') : '<p class="empty-note">No habits yet. Start with one small thing, like drinking a glass of water.</p>';
}
/* ---- Journal ---- */
function renderJournal() {
  const box = $('journalList'); if (!box) return;
  const q = journalQuery.trim().toLowerCase(), all = data.journal || [];
  const shown = all.filter((e) => !q || String(e.text || '').toLowerCase().includes(q) || (MOODS[e.mood] || MOODS.good).label.toLowerCase().includes(q));
  const c = $('journalCount'); if (c) c.textContent = (q ? shown.length + ' of ' + all.length : all.length) + (all.length === 1 ? ' entry' : ' entries');
  document.querySelectorAll('#journalMoods button').forEach((b) => b.classList.toggle('on', b.dataset.mood === journalMood));
  box.innerHTML = shown.length ? shown.map((e) => { const m = MOODS[e.mood] || MOODS.good, d = new Date(e.at); return `<article class="card journal-entry mood-${escH(e.mood || 'good')}"><div class="je-head"><span class="je-mood">${m.emoji} ${m.label}</span><span class="je-date">${d.toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })} · ${prettyTime(e.at)}</span><button class="mini-link remove" data-k="journal" data-id="${escH(e.id)}">Delete</button></div><p>${escH(e.text || '')}</p></article>`; }).join('') : `<p class="empty-note">${q ? 'No entries match that search.' : 'Your journal is empty. Write your first entry above.'}</p>`;
}
/* ---- Schedule ---- */
function renderSchedule() {
  const box = $('schList'); if (!box) return;
  const q = schQuery.trim().toLowerCase(), all = [...(data.schedule || [])].sort((a, b) => a.when - b.when), now = Date.now();
  const shown = all.filter((e) => !q || String(e.title || '').toLowerCase().includes(q) || prettyDay(e.when).toLowerCase().includes(q));
  const open = all.filter((e) => !e.done && e.when >= now - 60000).length;
  const c = $('schCount'); if (c) c.textContent = (q ? shown.length + ' shown' : all.length + ' total') + ' · ' + open + ' upcoming';
  const today = new Date(), mo = $('schMonth'), dy = $('schDay'); if (mo) mo.textContent = today.toLocaleDateString('en-US', { month: 'short' }).toUpperCase(); if (dy) dy.textContent = String(today.getDate());
  const sub = $('schSub'); if (sub) { const next = all.find((e) => !e.done && e.when >= now - 60000); sub.textContent = next ? `Next up: ${next.title} · ${prettyDay(next.when)} at ${prettyTime(next.when)}.` : 'Appointments, reminders and plans live here. Ask Raphael to add one in plain words.'; }
  if (!shown.length) { box.innerHTML = `<p class="empty-note">${q ? 'Nothing matches that search.' : 'Nothing scheduled yet. Add something above, or just ask Raphael.'}</p>`; return; }
  const groups = []; let cur = null;
  for (const e of shown) { const g = e.done ? 'Done' : prettyDay(e.when); if (!cur || cur.title !== g) { cur = { title: g, items: [] }; groups.push(cur); } cur.items.push(e); }
  box.innerHTML = groups.map((g) => `<div class="tl-group"><div class="tl-head">${escH(g.title)}<i></i></div>${g.items.map((e) => `<div class="tl-item${e.done ? ' done' : ''}"><span class="tl-dot"></span><span class="tl-time"><b>${prettyTime(e.when)}</b><small>${escH(prettyDay(e.when))}</small></span><span class="tl-title">${escH(e.title)}</span><button class="mini-icon" data-act="done" data-id="${escH(e.id)}" title="${e.done ? 'Mark as not done' : 'Mark as done'}">${e.done ? '↺' : '✓'}</button><button class="mini-link remove" data-k="schedule" data-id="${escH(e.id)}">Remove</button></div>`).join('')}</div>`).join('');
}
/* ---- Notes ---- */
function renderNotes() {
  const box = $('noteList'); if (!box) return;
  const q = noteQuery.trim().toLowerCase(), all = data.notes || [];
  const shown = all.filter((n) => !q || String(n.text || '').toLowerCase().includes(q)).sort((a, b) => (Number(!!b.pinned) - Number(!!a.pinned)) || ((b.at || 0) - (a.at || 0)));
  const c = $('noteCount'); if (c) c.textContent = (q ? shown.length + ' of ' + all.length : all.length) + (all.length === 1 ? ' note' : ' notes');
  box.innerHTML = shown.length ? shown.map((n) => `<article class="card note-card nc-${(Number(n.color) || 0) % 5}${n.pinned ? ' pinned' : ''}"><div class="note-top"><span class="note-time">${fmtAgo(n.at || Date.now())}</span><span class="note-tools"><button class="mini-icon${n.pinned ? ' on' : ''}" data-act="pin" data-id="${escH(n.id)}" title="${n.pinned ? 'Unpin' : 'Pin'}">${n.pinned ? '★' : '☆'}</button><button class="mini-icon" data-act="color" data-id="${escH(n.id)}" title="Change color">●</button></span></div><p class="note-text">${escH(n.text || '')}</p><button class="mini-link remove" data-k="notes" data-id="${escH(n.id)}">Delete</button></article>`).join('') : `<p class="empty-note">${q ? 'No notes match that search.' : 'No notes yet. Say “take a note ...” to Raphael, or add one above.'}</p>`;
}
/* ---- Memory ---- */
function renderMemory() {
  const box = $('memList'); if (!box) return;
  const q = memQuery.trim().toLowerCase(), all = data.memory || [];
  const shown = all.filter((m) => !q || String(m.text || '').toLowerCase().includes(q));
  const c = $('memCount'); if (c) c.textContent = (q ? shown.length + ' of ' + all.length : all.length) + (all.length === 1 ? ' fact' : ' facts');
  box.innerHTML = shown.length ? shown.map((m) => `<article class="mem-card"><span class="mem-tag">Remembered</span><p>${escH(m.text || '')}</p><button class="mini-link remove" data-k="memory" data-id="${escH(m.id)}">Forget</button></article>`).join('') : `<p class="empty-note">${q ? 'Nothing in memory matches that.' : 'Nothing yet. Say “remember that ...” to Raphael, or add a fact above.'}</p>`;
}
/* ---- Today ---- */
function renderToday() {
  const h = new Date().getHours(), greet = h < 5 ? 'evening' : h < 12 ? 'morning' : h < 18 ? 'afternoon' : 'evening';
  const g = $('todayGreet'); if (g) g.textContent = greet;
  const dateEl = $('todayDate'); if (dateEl) dateEl.textContent = new Date().toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  const sched = [...(data.schedule || [])].filter((e) => !e.done).sort((a, b) => a.when - b.when), now = Date.now();
  const next = sched.find((e) => e.when >= now - 60000), habits = data.habits || [], hk = dayKey(), doneH = habits.filter((x) => (x.history || {})[hk]).length;
  const focus = focusTodayCount(), notes = (data.notes || []).length, journal = data.journal || [];
  const set = (id, v) => { const e = $(id); if (e) e.textContent = v; };
  set('statEvents', String(sched.filter((e) => e.when >= now - 60000).length)); set('statHabits', doneH + '/' + habits.length); set('statFocus', String(focus)); set('statNotes', String(notes));
  const line = $('todayLine'); if (line) { const bits = []; if (next) bits.push(`next up is ${next.title} at ${prettyTime(next.when)}`); if (habits.length) bits.push(`${doneH} of ${habits.length} habits done`); if (focus) bits.push(`${focus} focus session${focus === 1 ? '' : 's'}`); if (journal.length && dayKey(journal[0].at) === hk) bits.push('you wrote in your journal today'); line.textContent = bits.length ? `Here is where things stand: ${bits.join(', ')}.` : 'A fresh page. Here is what today looks like.'; }
  const nx = $('todayNext'); if (nx) nx.innerHTML = next ? `<div class="next-time"><b>${prettyTime(next.when)}</b><small>${escH(prettyDay(next.when))}</small></div><div class="next-title">${escH(next.title)}</div><p class="today-tip">${sched.length > 1 ? `${sched.length - 1} more coming up after that.` : 'That is the only thing on the list.'}</p>` : '<p class="empty-note">Nothing scheduled. Ask Raphael to add an appointment, or add one on the Schedule tab.</p>';
  const th = $('todayHabits'); if (th) th.innerHTML = habits.length ? habits.map((x) => { const on = !!(x.history || {})[hk]; return `<button class="today-habit${on ? ' on' : ''}" data-act="habit" data-id="${escH(x.id)}"><em>${escH(x.emoji || '✦')}</em>${escH(x.name)}<i>${on ? '✓' : ''}</i></button>`; }).join('') + '<p class="today-tip">Tap a habit to check it off. Open the Habits tab to see the week.</p>' : '<p class="empty-note">No habits yet. Add one on the Habits tab.</p>';
}
async function toggleHabit(id) {
  const h = (data.habits || []).find((x) => x.id === id); if (!h) return;
  const k = dayKey(), hist = Object.assign({}, h.history || {}), on = !hist[k]; if (on) hist[k] = true; else delete hist[k];
  if (on) chime('soft');
  await api.updateData('habits', id, { history: hist });
  if (on) toast('Checked off ' + h.name + '.');
}
function renderAll() { renderSchedule(); renderNotes(); renderMemory(); renderHabits(); renderJournal(); renderFocus(); renderToday(); }
function __raphToday() {
  const now = Date.now(), sched = [...(data.schedule || [])].filter((e) => !e.done && e.when >= now - 60000).sort((a, b) => a.when - b.when);
  const habits = data.habits || [], k = dayKey(), done = habits.filter((h) => (h.history || {})[k]), focus = focusTodayCount();
  const parts = [];
  if (sched.length) parts.push('Next up: ' + sched[0].title + ' ' + prettyDay(sched[0].when) + ' at ' + prettyTime(sched[0].when) + (sched.length > 1 ? `, plus ${sched.length - 1} more later` : ''));
  parts.push(habits.length ? `Habits: ${done.length} of ${habits.length} done today` : 'No habits set up yet');
  parts.push(focus + ' focus session' + (focus === 1 ? '' : 's') + ' today');
  parts.push((data.notes || []).length + ' notes and ' + (data.journal || []).length + ' journal entries saved');
  return { ok: true, text: 'Here is your day. ' + parts.join('. ') + '.', show: true };
}
function __raphTab(name) {
  const raw = String(name || '').toLowerCase().trim().replace(/^the\s+/, '').replace(/\s+tab$/, '').trim(), bare = raw.replace(/(?:es|s)$/, '');
  const map = { today: 'today', home: 'today', dashboard: 'today', focus: 'focus', pomodoro: 'focus', timer: 'focus', habit: 'habits', journal: 'journal', diary: 'journal', schedule: 'schedule', calendar: 'schedule', note: 'notes', memory: 'memory', memorie: 'memory', chat: 'chat', setting: 'settings', data: 'data' };
  const dest = map[raw] || map[bare];
  if (dest === 'settings') { openSettings(true); return { ok: true, text: 'Opening settings.', show: true }; }
  if (dest === 'data') { openSettings(true); const t = document.querySelector('#tabs button[data-tab="data"]'); if (t) t.click(); return { ok: true, text: 'Opening settings on the Data tab.', show: true }; }
  if (!dest) return { ok: false, error: 'I could not find that tab. Try Today, Focus, Habits, Journal, Schedule, Notes, Memory or Chat.' };
  view(dest);
  return { ok: true, text: 'Opening the ' + dest.charAt(0).toUpperCase() + dest.slice(1) + ' tab.', show: true };
}
window.__habitEmoji = () => HABIT_EMOJIS[habitEmojiIndex++ % HABIT_EMOJIS.length];
window.__raphExportMd = (opts) => exportMarkdown(opts);
window.__raphFocusStart = (m) => {
  view('focus');
  if (focusState.running) return { ok: true, text: 'A focus session is already running: ' + fmtLeft(focusState.endsAt - Date.now()) + ' left.', show: true };
  const mins = (m == null || m === '') ? null : Math.round(Number(m));
  if (mins != null && !(mins >= 1 && mins <= 180)) return { ok: false, error: 'Pick a length between 1 and 180 minutes.' };
  focusStart(mins);
  return { ok: true, text: mins != null ? 'Focus timer set for ' + mins + ' minutes. Starting now.' : 'Starting a ' + (focusState.mins || 25) + ' minute focus session.', show: true };
};
window.__raphFocusStop = () => {
  if (!focusState.running) return { ok: true, text: 'No focus session is running right now.', show: true };
  focusStop(false);
  return { ok: true, text: 'Focus timer paused with ' + fmtLeft(focusState.remaining) + ' left. Say “start focus” to continue.', show: true };
};
'''
UPGRADE_JS += r'''
/* ---- Voice clarity: repair names, check confidence, ask when unsure ---- */
const VOICE_NAME_FIX = [[/\brafael'?s\b/gi, "Raphael's"], [/\brafael\b/gi, 'Raphael'], [/\braffael\b/gi, 'Raphael'], [/\brhaph?ael\b/gi, 'Raphael'], [/\brafayel\b/gi, 'Raphael'], [/\brafale\b/gi, 'Raphael'], [/\brafiel\b/gi, 'Raphael'], [/\braphiel\b/gi, 'Raphael'], [/\braphial\b/gi, 'Raphael'], [/\braphayel\b/gi, 'Raphael'], [/\braphail\b/gi, 'Raphael'], [/\brafail\b/gi, 'Raphael'], [/\brofael\b/gi, 'Raphael'], [/\braphael'?s\b/gi, "Raphael's"]];
function fixVoiceText(t) { let s = String(t == null ? '' : t); for (const pair of VOICE_NAME_FIX) s = s.replace(pair[0], pair[1]); return s.replace(/\s+/g, ' ').trim(); }
function voiceClarity(text, conf) {
  const s = fixVoiceText(text).toLowerCase().replace(/[^a-z0-9' ]+/g, ' ').replace(/\s+/g, ' ').trim();
  if (!s) return { clear: false, score: 0, why: 'empty' };
  const th = Math.min(0.95, Math.max(0.35, Number(S.voiceThreshold) || 0.68));
  const c = conf == null || isNaN(Number(conf)) || Number(conf) <= 0 ? 0.9 : Math.max(0, Math.min(1, Number(conf)));
  const fixed = fixVoiceText(text);
  if (/^(?:yes|no|yeah|yep|nope|okay|ok|sure|right|correct|what|huh|pardon|again|repeat)\b/.test(s) && s.split(' ').length <= 3) return { clear: true, score: Math.max(c, th + 0.05), why: 'short answer' };
  if (isSelfName(fixed) || /(?:^|\s)raphael(?:'s)?(?:\s|$)/.test(fixed.toLowerCase())) return { clear: true, score: Math.max(c, th + 0.05), why: 'name' };
  if (instant(fixed)) return { clear: c >= th - 0.12, score: c, why: 'command' };
  const words = s.split(' '); let score = c;
  for (const w of words) {
    if (w.length <= 2) continue;
    if (!/[aeiouy]/.test(w)) score -= 0.12;
    if (/[bcdfghjklmnpqrstvwxz]{5,}/.test(w)) score -= 0.1;
    if (w.length >= 3 && /(.)\1\1/.test(w)) score -= 0.08;
  }
  if (words.length <= 2 && words.every((w) => w.length <= 4)) score -= 0.08;
  if (s.length <= 2) score -= 0.2;
  score = Math.max(0, Math.min(1, score));
  return { clear: score >= th, score, why: 'confidence' };
}
function logVoice(kind, text, conf, note, simulated) {
  const t = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  voiceLog.unshift({ t, kind, text: String(text == null ? '' : text), conf: conf == null || isNaN(Number(conf)) ? null : Math.round(Number(conf) * 100) / 100, note: note || '', simulated: !!simulated });
  if (voiceLog.length > 40) voiceLog.length = 40;
  try { renderVoiceLog(); } catch (e) {}
}
function renderVoiceLog() {
  const box = $('devVoiceLog'); if (!box) return;
  box.innerHTML = voiceLog.length ? voiceLog.map((l) => `<div class="vlog ${escH(l.kind)}"><time>${l.t}${l.simulated ? ' · dry run' : ''}${l.conf != null ? ' · ' + Math.round(l.conf * 100) + '%' : ''}</time><span class="vt">${escH(l.text)}</span>${l.note ? `<small>${escH(l.kind + ': ' + l.note)}</small>` : ''}</div>`).join('') : '<span style="color:#7e8f78">Nothing heard yet. Send a test phrase above.</span>';
}
function sayBack(text) {
  const clean = String(text || '').trim(); if (!clean) return;
  addMsg('bot', clean);
  try { chatHist.push({ role: 'assistant', content: notice(clean) }); saveChat(); } catch (e) {}
  chime('soft');
  if (!S || S.speakMode !== 'never') { try { speak(clean); } catch (e) {} }
}
function askClarify(raw, conf, options, prevTries, simulated) {
  if (simulated) { logVoice('dry-run', raw, conf, options && options.length ? 'would ask: did you mean ' + options[0].label + '?' : 'would ask to repeat', true); return { ok: true, simulated: true }; }
  if (options && options.length) {
    pendingClarify = { kind: 'choice', options, text: raw, conf, until: Date.now() + 30000 };
    const label = options[0].label;
    sayBack(`I heard “${raw}”. Did you mean “${label}”? Say yes, or say it again.`);
    logVoice('asked', raw, conf, 'did you mean ' + label, simulated);
    return;
  }
  const tries = (Number(prevTries) || 0) + 1;
  if (tries > 2) {
    pendingClarify = null;
    sayBack("Sorry, I am still not catching that. Try typing it below, or say it once more a little slower.");
    logVoice('gave-up', raw, conf, 'still unclear', simulated);
    return;
  }
  pendingClarify = { kind: 'repeat', tries, text: raw, conf, until: Date.now() + 30000 };
  sayBack(tries === 1 ? "Sorry, I didn't quite catch that. Could you say it again?" : "I still didn't quite catch that. One more time, a little slower?");
  logVoice('asked', raw, conf, 'asked to repeat', simulated);
}
function runVoiceCommand(phrase, opts = {}) {
  const fixed = fixVoiceText(String(phrase || '').trim()); if (!fixed) return;
  if (opts.simulate) {
    const acts = typeof instant === 'function' ? instant(fixed) : null;
    const what = acts && acts.length ? 'would run: ' + acts.map((a) => a.tool).join(', ') : 'would send to Raphael';
    logVoice('dry-run', fixed, opts.conf != null ? opts.conf : null, what, true);
    return { ok: true, fixed, actions: acts || [] };
  }
  pendingClarify = null;
  return submit(fixed, true);
}
function routeVoiceFresh(raw, conf, simulated, prevTries, alts) {
  const fixed = fixVoiceText(raw);
  if (typeof S !== 'undefined' && S.voiceClarity === false) { logVoice('clear', raw, conf, 'clarifier off', simulated); return runVoiceCommand(fixed, { simulate: simulated }); }
  const cl = voiceClarity(fixed, conf);
  if (cl.clear) {
    pendingClarify = null;
    if (simulated) logVoice('heard', raw, conf, 'would be clear', true); else logVoice('clear', raw, cl.score, cl.why, false);
    return runVoiceCommand(fixed, { simulate: simulated });
  }
  const acts = typeof instant === 'function' ? instant(fixed) : null;
  const options = [];
  if (acts && acts.length) options.push({ label: fixed.charAt(0).toUpperCase() + fixed.slice(1), phrase: fixed, args: acts });
  else {
    for (const alt of (Array.isArray(alts) ? alts : [])) {
      const t = fixVoiceText(alt); if (!t) continue;
      const a = typeof instant === 'function' ? instant(t) : null;
      if (a && a.length) { options.push({ label: t.charAt(0).toUpperCase() + t.slice(1), phrase: t, args: a }); break; }
    }
  }
  return askClarify(raw, cl.score, options, prevTries, simulated);
}
function routeVoice(rawText, opts = {}) {
  const raw = String(rawText == null ? '' : rawText).trim(); if (!raw) return;
  const simulated = !!opts.simulate;
  const alts = Array.isArray(opts.alternatives) ? opts.alternatives : [];
  const conf = opts.confidence == null || isNaN(Number(opts.confidence)) || Number(opts.confidence) <= 0 ? 0.9 : Number(opts.confidence);
  if (pendingClarify && Date.now() >= pendingClarify.until) pendingClarify = null;
  if (pendingClarify) {
    const p = pendingClarify, low = raw.toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
    if (/^(?:y|yes|yeah|yep|yup|sure|ok|okay|do it|please do|correct|right)(?: please)?$/.test(low)) {
      if (p.kind === 'choice') { pendingClarify = null; const pick = p.options[0]; logVoice('confirmed', raw, conf, 'ran ' + pick.phrase, simulated); return runVoiceCommand(pick.phrase, { simulate: simulated }); }
      pendingClarify = null; logVoice('answered', raw, conf, 'yes', simulated); sayBack('Okay. What would you like to do?'); return;
    }
    if (/^(?:what|huh|pardon|sorry|again|come again|say that again|repeat|repeat that|what did you say|one more time)\b/.test(low)) {
      pendingClarify = Object.assign({}, p, { until: Date.now() + 30000 });
      logVoice('asked', raw, conf, 'asked again', simulated);
      sayBack(p.kind === 'choice' ? `I asked if you meant “${p.options[0].label}”. Say yes, no, or tell me again.` : 'Of course. Could you say it a little clearer?'); return;
    }
    if (/^(?:n|no|nope|nah|wrong|not that|cancel|forget it|never mind|nevermind)$/.test(low)) {
      pendingClarify = null; logVoice('cancelled', raw, conf, '', simulated);
      sayBack('Okay, never mind. What would you like to do?'); return;
    }
    const prevTries = p.kind === 'repeat' ? (p.tries || 0) : 0;
    pendingClarify = null;
    const flat = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
    const fixedLow = flat(fixVoiceText(raw));
    if (p.kind === 'choice') {
      const hit = p.options.find((o) => { const L = flat(o.label), P = flat(o.phrase); return (L && (fixedLow === L || fixedLow.includes(L))) || (P && (fixedLow === P || fixedLow.includes(P) || (fixedLow.length > 3 && P.includes(fixedLow)))); });
      if (hit) { logVoice('confirmed', raw, conf, 'ran ' + hit.phrase, simulated); return runVoiceCommand(hit.phrase, { simulate: simulated }); }
    }
    return routeVoiceFresh(raw, conf, simulated, prevTries, alts);
  }
  return routeVoiceFresh(raw, conf, simulated, Number(opts.tries) || 0, alts);
}
function consumeClarify(text) {
  const p = pendingClarify; if (!p || Date.now() > p.until) { pendingClarify = null; return false; }
  const low = String(text).toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
  const yes = /^(?:y|yes|yeah|yep|yup|sure|ok|okay|do it|please do|correct|right)(?: please)?$/.test(low), no = /^(?:n|no|nope|nah|wrong|not that|cancel|forget it|never mind|nevermind)$/.test(low);
  if (yes && p.kind === 'choice') { pendingClarify = null; logVoice('confirmed', text, 1, 'typed yes', false); runVoiceCommand(p.options[0].phrase, {}); return true; }
  if (yes || no) { pendingClarify = null; logVoice(no ? 'cancelled' : 'answered', text, 1, 'typed', false); sayBack(no ? 'Okay, never mind. What would you like to do?' : 'Okay. Could you tell me what you wanted?'); return true; }
  pendingClarify = null; return false;
}
window.__voice = { heard: (t, o) => routeVoice(t, o || {}), clarity: voiceClarity, fix: fixVoiceText, pending: () => pendingClarify, reset: () => { pendingClarify = null; } };
'''
UPGRADE_JS += r'''
/* ---- Settings: intro per tab, data tab, value labels ---- */
const TAB_INFO = {
  general: { icon: '◈', title: 'General', blurb: 'Wake word, first tab, updates and the everyday switches.', cls: 'general' },
  voice: { icon: '◉', title: 'Voice', blurb: 'How Raphael listens, speaks and asks you to repeat.', cls: 'voice' },
  look: { icon: '✦', title: 'Look', blurb: 'Themes, motion and soft chimes. Make the app feel like yours.', cls: 'look' },
  apps: { icon: '▦', title: 'Apps', blurb: 'Your own app names, Crunchyroll and Gmail.', cls: 'apps' },
  data: { icon: '◫', title: 'Data', blurb: 'Export, back up and see what lives on this computer.', cls: 'data' },
  ai: { icon: '⌘', title: 'Advanced', blurb: 'Server, model, tests and the developer lab.', cls: 'dev' },
};
function renderDataStats() {
  const box = $('dataStats'); if (!box) return;
  let used = 0; try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); used += (k.length + String(localStorage.getItem(k) || '').length) * 2; } } catch (e) {}
  const rows = [['Notes', (data.notes || []).length], ['Memory', (data.memory || []).length], ['Schedule', (data.schedule || []).length], ['Habits', (data.habits || []).length], ['Journal', (data.journal || []).length], ['Focus sessions today', focusTodayCount()]];
  box.innerHTML = rows.map((r) => `<div class="dstat"><b>${r[1]}</b><small>${r[0]}</small></div>`).join('') + `<div class="dstat wide"><b>${(used / 1024).toFixed(1)} KB</b><small>saved on this computer</small></div>`;
}
function syncSettingsTab() {
  const drawer = $('drawer'); if (!drawer) return;
  const on = document.querySelector('#tabs button.on'), key = on ? on.dataset.tab : 'general', info = TAB_INFO[key] || TAB_INFO.general, box = $('tabIntro');
  drawer.dataset.tab = key;
  if (box) { box.hidden = false; box.className = 'tab-intro ti-' + info.cls; box.innerHTML = `<span class="ti-icon">${info.icon}</span><div><b>${info.title}</b><small>${info.blurb}</small></div>`; }
  if (key === 'data' || key === 'ai') { renderDevStorage(); renderVoiceLog(); }
  if (key === 'data') renderDataStats();
}
function syncUpgradeSettings() {
  const v = Math.round((Number(S.voiceThreshold) || 0.68) * 100) + '%';
  const a = $('vthVal'), b = $('devThrVal'); if (a) a.textContent = v; if (b) b.textContent = v;
  renderVoiceLog();
}
function startTab() {
  const t = S && S.startTab, allowed = ['chat', 'today', 'focus', 'habits', 'journal', 'schedule', 'notes', 'memory'];
  return allowed.indexOf(t) >= 0 ? t : 'chat';
}
function onViewChange(name) {
  if (name === 'today') renderToday();
  else if (name === 'focus') renderFocus();
  else if (name === 'habits') renderHabits();
  else if (name === 'journal') renderJournal();
  else if (name === 'schedule') renderSchedule();
  else if (name === 'notes') renderNotes();
  else if (name === 'memory') renderMemory();
  const on = document.querySelector('#nav button.on'); if (on && on.scrollIntoView) { try { on.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) {} }
}
/* ---- Developer lab ---- */
function devLabSay(text) { const o = $('devLabOut'); if (o) o.textContent = text; }
function renderDevStorage() {
  const box = $('devStorage'); if (!box) return;
  const rows = [], info = [['Theme', S.theme], ['Start tab', startTab()], ['Voice cast', (CASTS[S.voiceCast] || CASTS.system).name], ['Speech engine', S.speechEngine], ['Clarifier', S.voiceClarity === false ? 'off' : 'on'], ['Threshold', Math.round((Number(S.voiceThreshold) || 0.68) * 100) + '%'], ['Backend', S.backend]];
  try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i), v = String(localStorage.getItem(k) || ''); rows.push(`<div class="drow"><code>${escH(k)}</code><span>${v.length >= 1024 ? (v.length / 1024).toFixed(1) + ' KB' : v.length + ' B'}</span></div>`); } } catch (e) { rows.push('<div class="drow"><code>local storage blocked</code></div>'); }
  box.innerHTML = info.map((r) => `<div class="drow"><span>${escH(r[0])}</span><code>${escH(r[1] == null ? '' : r[1])}</code></div>`).join('') + (rows.length ? `<div class="drow" style="margin-top:4px"><span>Saved keys</span><code>${rows.length}</code></div>` + rows.join('') : '');
}
async function runSelfTest() {
  const rows = [], add = (name, pass) => rows.push({ name, pass: !!pass });
  const tryI = (t) => { try { return instant(t); } catch (e) { return null; } };
  add('page ready', !!document.getElementById('composer'));
  add('local storage works', (() => { try { localStorage.setItem('rph_selftest', '1'); localStorage.removeItem('rph_selftest'); return true; } catch (e) { return false; } })());
  add('8 tabs present', document.querySelectorAll('#nav button').length >= 8);
  add('parser: time', (() => { const a = tryI('what time is it'); return a && a[0].tool === 'time'; })());
  add('parser: close rafael', (() => { const a = tryI('close rafael'); return a && a[0].tool === 'quit_self'; })());
  add('parser: focus', (() => { const a = tryI('start a focus session'); return a && a[0].tool === 'focus_start'; })());
  add('parser: habit', (() => { const a = tryI('add a habit: drink water'); return a && a[0].tool === 'habit_add'; })());
  add('parser: journal', (() => { const a = tryI('write in my journal: hello'); return a && a[0].tool === 'journal_add'; })());
  add('parser: open tab', (() => { const a = tryI('open the habit tab'); return a && a[0].tool === 'open_tab'; })());
  add('parser: snooze', (() => { const a = tryI('snooze for 10 minutes'); return a && a[0].tool === 'snooze'; })());
  add('voice repair', fixVoiceText('close rafael') === 'close Raphael');
  add('clarifier ready', !!(window.__voice && window.__voice.heard && window.__voice.clarity('garbled noise', 0.2).clear === false));
  add('clear speech passes', window.__voice.clarity('what time is it', 0.95).clear === true);
  add('all casts share one line', Object.values(CASTS).every((c) => c.sample === DEFAULT_VOICE_LINE));
  add('data arrays', Array.isArray(data.notes) && Array.isArray(data.memory) && Array.isArray(data.schedule) && Array.isArray(data.habits) && Array.isArray(data.journal));
  add('speech voices', !!(window.speechSynthesis && window.speechSynthesis.getVoices));
  window.__raphDiag = rows;
  const box = $('devDiag'); if (box) box.innerHTML = rows.map((r) => `<div class="diag-line ${r.pass ? 'pass' : 'fail'}"><span>${r.pass ? '✓' : '✗'}</span><span>${escH(r.name)}</span></div>`).join('');
  devLabSay('Self-test: ' + rows.filter((r) => r.pass).length + ' of ' + rows.length + ' checks passed.');
  return rows;
}
async function wipeAllData() {
  try {
    chatHist.length = 0; $('log').innerHTML = ""; const cur = await api.dumpAll();
    const keep = Object.assign({}, cur, { notes: [], memory: [], schedule: [], habits: [], journal: [], timers: [] });
    keep.settings = Object.assign({}, cur.settings, { openaiKey: '', anthropicKey: '' });
    await api.loadAll(keep);
    try { localStorage.removeItem('rph_focus'); focusState = { date: dayKey(), sessions: {}, running: false, mins: 25, endsAt: 0, remaining: 0, label: 'Focus' }; } catch (e) {}
    saveChat(); renderAll(); devLabSay('Everything was wiped from this computer.'); toast('All saved data was wiped.');
  } catch (e) { devLabSay('Could not wipe everything.'); }
}
function bindDevLab() {
  const vr = $('devVoiceRun'); if (vr) vr.onclick = () => {
    const t = ($('devVoiceText').value || '').trim(); if (!t) { devLabSay('Type a phrase to test first.'); return; }
    const c = $('devVoiceConf').value, sim = $('devVoiceSim').checked, cf = c === '' ? 0.5 : Number(c);
    const res = window.__voice.heard(t, { confidence: cf, simulate: sim });
    devLabSay('Tested “' + t + '”' + (sim ? ' (dry run).' : '.'));
    window.__raphLastVoiceTest = { text: t, simulate: sim, confidence: cf, result: res, pending: window.__voice.pending() };
  };
  const vc = $('devVoiceClear'); if (vc) vc.onclick = () => { voiceLog.length = 0; renderVoiceLog(); devLabSay('Voice log cleared.'); };
  const runCmd = async (say) => { const cmd = ($('devCmd').value || '').trim(); if (!cmd) { devLabSay('Type a command first.'); return; } devLabSay('Running: ' + cmd); try { await submit(cmd, say); devLabSay('Sent: ' + cmd); } catch (e) { devLabSay('Command failed: ' + (e && e.message ? e.message : e)); } };
  const cr = $('devCmdRun'); if (cr) cr.onclick = () => runCmd(false);
  const cs = $('devCmdSay'); if (cs) cs.onclick = () => runCmd(true);
  const ib = $('devInspectBtn'); if (ib) ib.onclick = async () => {
    const ta = $('devInspect'); if (!ta) return;
    if (!ta.hidden) { ta.hidden = true; ib.textContent = 'Show saved data'; return; }
    try { ta.value = JSON.stringify(await api.dumpAll(), null, 2); ta.hidden = false; ta.rows = Math.min(10, ta.value.split('\n').length); ib.textContent = 'Hide saved data'; window.__raphInspect = ta.value; } catch (e) { devLabSay('Could not read saved data.'); }
  };
  const cp = $('devCopyState'); if (cp) cp.onclick = async () => { try { const okc = await copyText(JSON.stringify(await api.dumpAll(), null, 2)); devLabSay(okc ? 'Copied all saved data.' : 'Clipboard blocked.'); } catch (e) { devLabSay('Could not copy.'); } };
  const st = $('devSelfTest'); if (st) st.onclick = () => runSelfTest();
  const cd = $('devCopyDiag'); if (cd) cd.onclick = async () => { const rows = window.__raphDiag || []; if (!rows.length) { devLabSay('Run the self-test first.'); return; } const okc = await copyText(rows.map((r) => (r.pass ? 'PASS ' : 'FAIL ') + r.name).join('\n')); devLabSay(okc ? 'Copied self-test results.' : 'Clipboard blocked.'); };
  const tr = $('devRemind'); if (tr) tr.onclick = () => { showReminder('Time to stretch and take a breath'); devLabSay('Test reminder shown.'); };
  const cc = $('devClearChat'); if (cc) cc.onclick = () => { try { chatHist.length = 0; $('log').innerHTML = ''; saveChat(); } catch (e) {} devLabSay('Chat history cleared.'); };
  const rs = $('devResetSettings'); if (rs) rs.onclick = async () => { try { const d = await api.defaults(); delete d.openaiKey; delete d.anthropicKey; const fresh = await api.setSettings(d); fill(fresh); devLabSay('Settings reset to defaults.'); } catch (e) { devLabSay('Could not reset settings.'); } };
  const rl = $('devReload'); if (rl) rl.onclick = () => location.reload();
  const wp = $('devWipe'); if (wp) wp.onclick = () => {
    if (!wp.dataset.armed) { wp.dataset.armed = '1'; wp.textContent = 'Tap again to wipe everything'; devLabSay('This clears notes, memory, schedule, habits, journal, chat and settings on this computer.'); setTimeout(() => { if (wp) { wp.dataset.armed = ''; wp.textContent = 'Wipe everything'; } }, 5000); return; }
    wp.dataset.armed = ''; wp.textContent = 'Wipe everything'; wipeAllData();
  };
}
'''
UPGRADE_JS += r'''
/* ---- Command palette (Ctrl/Cmd + K) and shortcuts ---- */
const TAB_LIST = [['chat', 'Chat', '◈'], ['today', 'Today', '☀'], ['focus', 'Focus', '◷'], ['habits', 'Habits', '✦'], ['journal', 'Journal', '✎'], ['schedule', 'Schedule', '▦'], ['notes', 'Notes', '▤'], ['memory', 'Memory', '◉']];
const PALETTE_ACTIONS = [
  { icon: '◷', label: 'Start a 25 minute focus session', run: () => { view('focus'); focusSetMode('focus'); focusStart(); } },
  { icon: '✎', label: 'Write a journal entry', run: () => { view('journal'); setTimeout(() => { try { $('journalText').focus(); } catch (e) {} }, 80); } },
  { icon: '＋', label: 'Add a habit', run: () => { view('habits'); setTimeout(() => { try { $('habitText').focus(); } catch (e) {} }, 80); } },
  { icon: '▤', label: 'Add a note', run: () => { view('notes'); setTimeout(() => { try { $('noteText').focus(); } catch (e) {} }, 80); } },
  { icon: '▦', label: 'Add an appointment', run: () => { view('schedule'); setTimeout(() => { try { $('schTitle').focus(); } catch (e) {} }, 80); } },
  { icon: '⇩', label: 'Export everything as Markdown', run: () => exportMarkdown() },
  { icon: '⌘', label: 'Keyboard shortcuts', run: () => openShortcuts(true) },
  { icon: '⚙', label: 'Open settings', run: () => openSettings(true) },
  { icon: '⟳', label: 'Check for updates', run: () => { openSettings(true); const b = $('updateBtn'); if (b) b.click(); } },
];
let paletteItems = [], paletteSel = 0;
function paletteResults(q) {
  q = String(q || '').trim().toLowerCase(); const out = [], hit = (s) => !q || String(s == null ? '' : s).toLowerCase().includes(q);
  for (const t of TAB_LIST) if (hit(t[1]) || hit(t[0]) || (q && ('open ' + t[1].toLowerCase()).includes(q))) out.push({ icon: t[2], label: 'Open ' + t[1], kind: 'Tab', run: () => view(t[0]) });
  for (const a of PALETTE_ACTIONS) if (hit(a.label)) out.push({ icon: a.icon, label: a.label, kind: 'Action', run: a.run });
  (data.notes || []).forEach((n) => { if (hit(n.text)) out.push({ icon: '▤', label: String(n.text || '').slice(0, 90), kind: 'Note', run: () => { noteQuery = ''; const f = $('noteFilter'); if (f) f.value = ''; view('notes'); renderNotes(); } }); });
  (data.memory || []).forEach((m) => { if (hit(m.text)) out.push({ icon: '◉', label: String(m.text || '').slice(0, 90), kind: 'Memory', run: () => { memQuery = ''; const f = $('memFilter'); if (f) f.value = ''; view('memory'); renderMemory(); } }); });
  (data.schedule || []).forEach((s) => { if (hit(s.title)) out.push({ icon: '▦', label: s.title + ' · ' + prettyDay(s.when), kind: 'Schedule', run: () => view('schedule') }); });
  (data.journal || []).forEach((j) => { if (hit(j.text) || hit((MOODS[j.mood] || {}).label)) out.push({ icon: '✎', label: String(j.text || '').slice(0, 90), kind: 'Journal', run: () => { journalQuery = ''; const f = $('journalFilter'); if (f) f.value = ''; view('journal'); renderJournal(); } }); });
  (data.habits || []).forEach((h) => { if (hit(h.name)) out.push({ icon: h.emoji || '✦', label: h.name, kind: 'Habit', run: () => view('habits') }); });
  if (q) out.push({ icon: '↵', label: 'Ask Raphael: “' + q + '”', kind: 'Ask', run: () => { closePalette(); submit(q); } });
  return out.slice(0, 24);
}
function openPalette() {
  const p = $('palette'); if (!p) return; p.hidden = false;
  const i = $('paletteInput'); if (i) i.value = ''; renderPalette('');
  setTimeout(() => { try { i.focus(); } catch (e) {} }, 30);
}
function closePalette() { const p = $('palette'); if (p) p.hidden = true; }
function renderPalette(q) {
  paletteItems = paletteResults(q); paletteSel = 0; const box = $('paletteList'); if (!box) return;
  box.innerHTML = paletteItems.length ? paletteItems.map((it, i) => `<button class="palette-item${i === 0 ? ' sel' : ''}" data-pi="${i}"><span class="pi-icon">${it.icon}</span><span>${escH(it.label)}</span><span class="pi-kind">${it.kind}</span></button>`).join('') : '<div class="palette-empty">Nothing matches that yet. Press Enter to ask Raphael.</div>';
}
function markPaletteSel() { document.querySelectorAll('#paletteList .palette-item').forEach((el, i) => { el.classList.toggle('sel', i === paletteSel); if (i === paletteSel && el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest' }); } catch (e) {} } }); }
function runPalette(i) { const it = paletteItems[i]; if (!it) return; closePalette(); try { it.run(); } catch (e) {} }
function openShortcuts(show) { const s = $('shortcuts'); if (s) s.hidden = !show; }
function upgradeKeys(e) {
  const pal = $('palette'), sc = $('shortcuts'), ae = document.activeElement, tag = ae ? ae.tagName : '', type = ae ? ae.type : '';
  const inField = /^(?:INPUT|TEXTAREA|SELECT)$/.test(tag) && type !== 'checkbox' && type !== 'range' && type !== 'button';
  if (pal && !pal.hidden) {
    if (e.key === 'Escape') { e.preventDefault(); closePalette(); return; }
    if (e.key === 'ArrowDown') { e.preventDefault(); paletteSel = Math.min(paletteItems.length - 1, paletteSel + 1); markPaletteSel(); return; }
    if (e.key === 'ArrowUp') { e.preventDefault(); paletteSel = Math.max(0, paletteSel - 1); markPaletteSel(); return; }
    if (e.key === 'Enter') { e.preventDefault(); runPalette(paletteSel); return; }
  }
  if (sc && !sc.hidden) { if (e.key === 'Escape' || e.key === '?') { e.preventDefault(); openShortcuts(false); return; } }
  const mod = e.ctrlKey || e.metaKey, key = String(e.key || '').toLowerCase();
  if (mod && !e.shiftKey && !e.altKey && key === 'k') { e.preventDefault(); openPalette(); return; }
  if (!inField && !mod && (e.key === '?' || (e.key === '/' && e.shiftKey))) { e.preventDefault(); openShortcuts(true); return; }
}
function initUpgrade() {
  if (window.__upgradeReady) return; window.__upgradeReady = true;
  if (api.onData) api.onData(() => { renderAll(); renderDataStats(); });
  renderAll(); renderDataStats();
  const head = document.querySelector('.drawer-head'); if (head && !head.querySelector('.drawer-sub')) { const h = head.querySelector('h2'); if (h) { const s = document.createElement('span'); s.className = 'drawer-sub'; s.textContent = 'Make Raphael yours'; h.append(s); } }
  const bind = (id, fn) => { const el = $(id); if (el && !el.dataset.bound) { el.dataset.bound = '1'; el.addEventListener('input', () => fn(el.value)); } };
  bind('noteFilter', (v) => { noteQuery = v; renderNotes(); });
  bind('memFilter', (v) => { memQuery = v; renderMemory(); });
  bind('schFilter', (v) => { schQuery = v; renderSchedule(); });
  bind('journalFilter', (v) => { journalQuery = v; renderJournal(); });
  const ah = $('addHabit'); if (ah && !ah.dataset.bound) { ah.dataset.bound = '1'; ah.onsubmit = async (e) => { e.preventDefault(); const name = ($('habitText').value || '').trim(); if (!name) return; const emoji = HABIT_EMOJIS[habitEmojiIndex++ % HABIT_EMOJIS.length]; await api.addData('habits', { name, emoji }); e.target.reset(); toast('Habit added: ' + name); }; }
  document.querySelectorAll('#journalMoods button').forEach((b) => { if (!b.dataset.bound) { b.dataset.bound = '1'; b.onclick = () => { journalMood = b.dataset.mood; renderJournal(); }; } });
  const js = $('journalSave'); if (js) js.onclick = async () => {
    const ta = $('journalText'), text = (ta.value || '').trim(), hint = $('journalHint');
    if (!text) { if (hint) hint.textContent = 'Write a line or two first.'; ta.focus(); return; }
    await api.addData('journal', { text, mood: journalMood }); ta.value = ''; if (hint) hint.textContent = 'Saved.'; toast('Saved to your journal.');
    setTimeout(() => { const h = $('journalHint'); if (h) h.textContent = ''; }, 2500);
  };
  document.querySelectorAll('#focusModes button').forEach((b) => { if (!b.dataset.bound) { b.dataset.bound = '1'; b.onclick = () => { if (focusState.running) { toast('Finish or pause the current session first.'); return; } focusSetMode(b.dataset.mode); }; } });
  if ($('focusToggle')) $('focusToggle').onclick = focusToggle;
  if ($('focusReset')) $('focusReset').onclick = focusReset;
  if ($('focusSet')) $('focusSet').onclick = () => { const v = $('focusCustom').value; if (v) { focusSetMinutes(v); $('focusCustom').value = ''; } else toast('Type how many minutes first.'); };
  if ($('focusTodayReset')) $('focusTodayReset').onclick = () => { focusState.sessions = {}; saveFocus(); renderFocus(); renderToday(); toast('Cleared today’s focus count.'); };
  if ($('exportMd')) $('exportMd').onclick = () => exportMarkdown();
  if ($('exportJson')) $('exportJson').onclick = () => downloadJsonBackup();
  if ($('copySummary')) $('copySummary').onclick = () => copySummary();
  if ($('chimeTest')) $('chimeTest').onclick = () => { chime('focus', true); toast('That is the focus chime.'); };
  const pin = $('paletteInput'); if (pin && !pin.dataset.bound) { pin.dataset.bound = '1'; pin.addEventListener('input', () => renderPalette(pin.value)); }
  if (!document.documentElement.dataset.actBound) {
    document.documentElement.dataset.actBound = '1';
    document.addEventListener('click', (e) => {
      const b = e.target.closest('[data-act]'); if (!b) return; const act = b.dataset.act;
      if (act === 'goto') view(b.dataset.view);
      else if (act === 'palette') openPalette();
      else if (act === 'export') exportMarkdown();
      else if (act === 'focus-start') { view('focus'); focusSetMode('focus'); focusStart(); }
      else if (act === 'habit') toggleHabit(b.dataset.id);
      else if (act === 'pin') { const n = (data.notes || []).find((x) => x.id === b.dataset.id); if (n) api.updateData('notes', n.id, { pinned: !n.pinned }); }
      else if (act === 'color') { const n = (data.notes || []).find((x) => x.id === b.dataset.id); if (n) api.updateData('notes', n.id, { color: ((Number(n.color) || 0) + 1) % 5 }); }
      else if (act === 'done') { const sc = (data.schedule || []).find((x) => x.id === b.dataset.id); if (sc) api.updateData('schedule', sc.id, { done: !sc.done }); }
      else if (act === 'snooze') __raphSnooze(b.dataset.min);
      else if (act === 'close-palette') closePalette();
    });
    document.addEventListener('click', (e) => {
      const pi = e.target.closest('#paletteList [data-pi]'); if (pi) runPalette(Number(pi.dataset.pi));
      const ov = e.target.closest('.overlay'); if (ov && e.target === ov) { if (ov.id === 'palette') closePalette(); else if (ov.id === 'shortcuts') openShortcuts(false); }
    });
  }
  document.querySelectorAll('#tabs button').forEach((b) => { if (!b.dataset.sync) { b.dataset.sync = '1'; b.addEventListener('click', () => setTimeout(syncSettingsTab, 0)); } });
  const drawer = $('drawer');
  if (drawer && !drawer.dataset.obs) { drawer.dataset.obs = '1'; try { new MutationObserver(() => { if (drawer.classList.contains('open')) syncSettingsTab(); }).observe(drawer, { attributes: true, attributeFilter: ['class'] }); } catch (e) {} }
  document.addEventListener('keydown', upgradeKeys);
  if (!window.__upgradeTimers) {
    window.__upgradeTimers = true;
    setInterval(() => { try { focusTick(); } catch (e) {} }, 250);
    setInterval(() => { try { const t = $('v-today'); if (t && !t.hidden) renderToday(); } catch (e) {} }, 30000);
  }
  bindDevLab();
  syncSettingsTab();
  renderAll();
  syncUpgradeSettings();
}
'''
# ===== Custom PNG icons, chat recovery, and a theme ready before first paint =====

THEME_BOOT = (
    "<script>/* Apply the saved look before the first paint, so a reload or a new chat never flashes the default theme. */\n"
    "try{var t=JSON.parse(localStorage.getItem('rph_theme')||'null');"
    "if(!t){var st=JSON.parse(localStorage.getItem('rph_settings')||'null');t=st&&st.theme;}"
    "if(/^[a-z][a-z0-9-]{0,29}$/.test(t||'')){document.documentElement.dataset.theme=t;window.__raphThemeAtBoot=t;}"
    "else{window.__raphThemeAtBoot='midnight';}}catch(e){window.__raphThemeAtBoot='midnight';}\n</script>"
)

RECOVER_MARKUP = (
    '<div id="recover" class="overlay" hidden>\n'
    '  <div class="recover-card" role="dialog" aria-modal="true" aria-labelledby="recoverTitle">\n'
    '    <div class="rc-orb" aria-hidden="true"></div>\n'
    '    <h2 id="recoverTitle">Welcome back</h2>\n'
    '    <p>Do you want to recover your last conversation?</p>\n'
    '    <p class="rc-count" id="recoverCount"></p>\n'
    '    <div class="rc-actions">\n'
    '      <button type="button" class="primary" id="recoverYes">Recover conversation</button>\n'
    '      <button type="button" class="ghost" id="recoverNo">Start fresh</button>\n'
    '    </div>\n'
    '    <span class="rc-note">Starting fresh clears the saved chat from this computer.</span>\n'
    '  </div>\n'
    '</div>\n'
)

RECOVER_CHAT_JS = r"""function saveChat() { try { localStorage.setItem('rph_chat', JSON.stringify(chatHist.slice(-40))); } catch (e) {} }
function savedChat() {
  try {
    const h = JSON.parse(localStorage.getItem('rph_chat') || '[]');
    return Array.isArray(h) ? h.slice(-40).filter((m) => m && (m.role === 'user' || m.role === 'assistant') && m.content) : [];
  } catch (e) { return []; }
}
function restoreChat() {
  const h = savedChat();
  if (!h.length) return;
  chatHist = chatHist.concat(h.map((m) => ({ role: m.role === 'user' ? 'user' : 'assistant', content: String(m.content) }))).slice(-40);
  for (const m of h) addMsg(m.role === 'user' ? 'user' : 'bot', String(m.content));
  renderQuickstart();
}
function recoverOpen() { const r = $('recover'); return !!(r && !r.hidden); }
function offerRecover() {
  const h = savedChat();
  if (!h.length) { try { localStorage.removeItem('rph_chat'); } catch (e) {} return false; }
  const box = $('recover'), cnt = $('recoverCount'), yes = $('recoverYes'), no = $('recoverNo');
  if (!box) return false;
  if (cnt) cnt.textContent = h.length + (h.length === 1 ? ' message is' : ' messages are') + ' saved from your last session.';
  box.hidden = false;
  const finish = (recover) => {
    box.hidden = true;
    if (recover) { restoreChat(); return; }
    chatHist = [];
    try { localStorage.removeItem('rph_chat'); } catch (e) {}
    renderQuickstart();
  };
  box.onkeydown = (e) => {
    if (e.key !== 'Tab') return;
    const f = [yes, no].filter(Boolean);
    if (!f.length) return;
    e.preventDefault();
    const i = f.indexOf(document.activeElement);
    const next = f[(i + (e.shiftKey ? -1 : 1) + f.length) % f.length];
    try { next.focus(); } catch (err) {}
  };
  if (yes) yes.onclick = () => finish(true);
  if (no) no.onclick = () => finish(false);
  setTimeout(() => { try { yes && yes.focus(); } catch (e) {} }, 40);
  return true;
}"""

ASSET_START = "/* __RAPHAEL_ASSET_CSS_START__ */"
ASSET_END = "/* __RAPHAEL_ASSET_CSS_END__ */"
ASSET_CSS = r"""
/* ===== Custom PNG icon pack (drawn by tools/make-icons.py) ===== */
:root{__ICON_VARS__}
.ic{display:inline-block;width:1em;height:1em;flex:none;vertical-align:-.14em;background-position:center;background-repeat:no-repeat;background-size:contain}
.ic.mask{background-color:currentColor;-webkit-mask-image:var(--ic);-webkit-mask-position:center;-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain;mask-image:var(--ic);mask-position:center;mask-repeat:no-repeat;mask-size:contain}
.ic.art{background-image:var(--ic)}
__ICON_CLASSES__
.icon,.mic,.send,.lockx,.mini-icon{display:inline-flex;align-items:center;justify-content:center}
.icon .ic{font-size:18px}
#closeSettings .ic{font-size:16px}
.mic .ic{font-size:19px}
.send .ic{font-size:18px}
.lockx .ic{font-size:13px}
.timer .ic{font-size:14px}
.timer button{padding:3px 4px;display:inline-flex;align-items:center;justify-content:center}
.timer button .ic{font-size:11px;opacity:.85}
.item button .ic{font-size:11px;opacity:.85}
.habit-icon .ic{font-size:26px}
.habit-check .ic{font-size:15px}
.hday .ic{font-size:12px;vertical-align:-.2em}
.today-habit em{display:inline-flex;align-items:center;flex:none}
.today-habit em .ic{font-size:20px}
.today-habit i{display:inline-flex;align-items:center}
.today-habit i .ic{font-size:15px}
.mood-row button .ic{font-size:27px;letter-spacing:0;text-transform:none}
.je-mood{display:inline-flex;align-items:center;gap:5px}
.je-mood .ic{font-size:15px;letter-spacing:0}
.mini-icon .ic{font-size:14px}
.note-card .mini-icon[data-act="color"]{color:var(--nc,var(--a))}
.qa .ic{font-size:16px}
.palette-icon{display:inline-flex;align-items:center}
.palette-icon .ic{font-size:18px}
.palette-item .pi-icon .ic{font-size:14px}
.palette-item .pi-icon .ic.art{font-size:19px}
.palette-item .pi-icon:has(.ic.art){border-color:transparent;background:none}
.tab-intro .ti-icon .ic{font-size:17px}
.diag-line>span:first-child{display:inline-flex;align-items:center}
.diag-line .ic{font-size:12px}
.notes-stack span:nth-child(3)::after{content:"";background-color:var(--a);-webkit-mask-image:var(--ic-pencil);-webkit-mask-position:center;-webkit-mask-repeat:no-repeat;-webkit-mask-size:26px 26px;mask-image:var(--ic-pencil);mask-position:center;mask-repeat:no-repeat;mask-size:26px 26px}
.tabs button::before{content:"";width:11px;height:11px;display:inline-block;flex:none;background-color:currentColor;-webkit-mask-image:var(--tab-ic);-webkit-mask-position:center;-webkit-mask-repeat:no-repeat;-webkit-mask-size:contain;mask-image:var(--tab-ic);mask-position:center;mask-repeat:no-repeat;mask-size:contain;opacity:.9}
.tabs button[data-tab]::before{content:""}
.tabs button[data-tab="general"]{--tab-ic:var(--ic-sliders)}
.tabs button[data-tab="voice"]{--tab-ic:var(--ic-voice)}
.tabs button[data-tab="look"]{--tab-ic:var(--ic-look)}
.tabs button[data-tab="apps"]{--tab-ic:var(--ic-apps)}
.tabs button[data-tab="data"]{--tab-ic:var(--ic-data)}
.tabs button[data-tab="ai"]{--tab-ic:var(--ic-advanced)}
/* ===== Recover last conversation prompt ===== */
#recover.overlay{align-items:center;padding:24px;z-index:150}
.recover-card{width:min(440px,100%);border:1px solid var(--line);border-radius:24px;background:linear-gradient(180deg,color-mix(in srgb,var(--glass) 96%,#000 2%),var(--glass));box-shadow:0 30px 90px rgba(0,0,0,.5);padding:26px 24px 22px;display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center;animation:recIn .22s ease}
@keyframes recIn{from{opacity:0;transform:translateY(10px) scale(.98)}}
.recover-card .rc-orb{width:44px;height:44px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff6d6,var(--a) 55%,var(--b));box-shadow:0 0 26px color-mix(in srgb,var(--a) 55%,transparent);margin-bottom:2px}
.recover-card h2{margin:0;font:600 15px var(--disp);letter-spacing:.18em;text-transform:uppercase;color:var(--a)}
.recover-card p{margin:0;color:var(--dim);font-size:13px;line-height:1.6;max-width:330px}
.recover-card .rc-count{color:var(--text);font-size:12.5px}
.recover-card .rc-actions{display:flex;flex-direction:column;gap:8px;width:100%;margin-top:8px}
.recover-card .rc-actions button{border-radius:12px;padding:11px 14px;cursor:pointer;font-family:inherit;font-size:13.5px;font-weight:600;letter-spacing:.02em;border:1px solid var(--line);transition:.16s}
.recover-card .rc-actions .primary{border:0;background:linear-gradient(135deg,var(--a),var(--b));color:var(--on);box-shadow:0 8px 22px color-mix(in srgb,var(--a) 30%,transparent)}
.recover-card .rc-actions .primary:hover{filter:brightness(1.07)}
.recover-card .rc-actions .ghost{background:none;color:var(--dim)}
.recover-card .rc-actions .ghost:hover{color:var(--text);border-color:var(--a)}
.recover-card .rc-note{font-size:11px;color:var(--dim);opacity:.8}
html[data-theme=daylight] .recover-card{background:linear-gradient(180deg,rgba(255,253,249,.99),rgba(246,239,229,.99));border-color:rgba(125,92,58,.2);box-shadow:0 24px 70px rgba(70,55,35,.24)}
html[data-theme=daylight] .recover-card .rc-orb{box-shadow:0 0 20px rgba(143,76,30,.3)}
"""

MAC_ONLY = {"urllib parse", "services"}
CHANGES = (
    # The online app used to ask for "gemma2:2b" while the server ran another
    # model. Now it asks for the real name, and the Ollama fallback keeps its
    # own small model. The server still answers to the old name for old apps.
    ("hosted model name", True,
     "const DEFAULTS = {",
     "const HOSTED_MODEL = 'glm-5.3';   // the real model behind the online server\n"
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
     "throw new Error('Unexpected reply from the server.');"),
    ("macOS header", False,
     "(installs Ollama + gemma2:2b first if missing)",
     "(Raphael runs online, so there is nothing to install)"),
    ("Windows header", False,
     "On first run it installs Ollama and downloads gemma2:2b if they are missing.",
     "On first run it opens in the chat. Raphael runs online, so there is nothing to install."),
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
     '<button data-tab="apps">Apps</button><button data-tab="data">Data</button>'
     '<button data-tab="ai" id="devTab" hidden>Advanced</button></div>\n'
     '  <div class="tab-intro" id="tabIntro" hidden></div>'),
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
     '  send_email: /\\b(e-?mail|mail)\\b/i, read_inbox: /\\b(e-?mail|inbox|mail)\\b/i, read_email: /\\b(e-?mail|inbox|mail|message)\\b/i,\n'
     '  calendar_today: /calendar|appointments?|meetings?/i, news: /\\bnews\\b|headlines/i, help: /help|what can you do|commands/i,'),
    ("email optional", True,
     "const OPTIONAL = { schedule_list: ['day'] };",
     "const OPTIONAL = { schedule_list: ['day'], send_email: ['subject', 'body'], read_inbox: ['query'] };"),
    ("chips", True,
     '        <button class="chip">Set a 5 minute timer</button><button class="chip">What\'s on my schedule?</button>\n'
     '        <button class="chip">Add lunch with Sam tomorrow at noon</button><button class="chip">Turn the volume up</button>\n'
     '        <button class="chip">Remember that my favorite color is blue</button><button class="chip">What\'s the weather?</button><button class="chip">Give me my daily briefing</button>',
     '        <button class="chip">Set a 5 minute timer</button><button class="chip">What can you do?</button>\n'
     '        <button class="chip">What\'s on my schedule?</button><button class="chip">What\'s on my calendar today?</button>\n'
     '        <button class="chip">Turn the volume up</button><button class="chip">What\'s the weather?</button>\n'
     '        <button class="chip">Check Crunchyroll</button><button class="chip">What anime should I watch?</button>\n'
     '        <button class="chip">What\'s the news?</button><button class="chip">Start a focus session</button>\n'
     '        <button class="chip">What\'s on my plate today?</button><button class="chip">Add a habit: drink water</button>\n'
     '        <button class="chip">Write in my journal: today was a good day</button>'),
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
     "new MutationObserver(() => { if ($('drawer').classList.contains('open')) gmRefresh(); }).observe($('drawer'), { attributes: true, attributeFilter: ['class'] });"),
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
     UPDATE_JS + "api.appVersion = APP_VERSION;\napi.updateCheck = updateCheck;\napi.installUpdate = (a) => native('update_install', a);\nwindow.raphael = api;"),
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
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(to)) return bad('I need an email address. Try: email sam@example.com about the trip.');""",
     r"""    to = String(to || '').trim(); subject = String(subject || '').trim(); body = String(body || '').trim();
    const said = String(window.__raphLastUser || '');
    if (subject && body && !/\bsubject\b/i.test(said) && /(?:\bsaying|\bto say|\bthat says)\b/i.test(said)) {
      const flat = (x) => String(x).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
      const s2 = flat(subject), b2 = flat(body);
      if (s2 && b2 && (s2 === b2 || (' ' + b2 + ' ').includes(' ' + s2 + ' '))) subject = '';   // the model repeated the text as a subject
    }"""),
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
    ("theme root", True,
     ':root{--a:#f0c860;--b:#d98a1f;--ink:#03070d;--glass:rgba(6,20,22,.82);--line:rgba(240,200,96,.30);--text:#f8f0dc;--dim:#a9b9b0;--disp:"Optima","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;--orbD:200px}',
     ':root{--a:#f0c860;--b:#d98a1f;--ink:#03070d;--bg0:#0e2d2b;--bg1:#071519;--bg2:#03070d;--vig:rgba(0,0,0,.6);--on:#1c1000;--glass:rgba(6,20,22,.82);--line:rgba(240,200,96,.30);--text:#f8f0dc;--dim:#a9b9b0;--disp:"Optima","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;--orbD:200px}'),
    ("theme vig", True,
     'body::after{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;background:radial-gradient(ellipse at center,transparent 50%,rgba(0,0,0,.6) 100%)}',
     'body::after{content:"";position:fixed;inset:0;z-index:0;pointer-events:none;background:radial-gradient(ellipse at center,transparent 50%,var(--vig) 100%)}'),
    ("theme list", True,
     '[data-accent=teal]{--a:#6fe3c4;--b:#1f9d86}[data-accent=azure]{--a:#9bd3ff;--b:#3f7dff}[data-accent=rose]{--a:#ffb0c0;--b:#d9567e}',
     'html[data-theme=sakura]{--a:#ffb7d5;--b:#e0568f;--bg0:#3a1a2b;--bg1:#241020;--bg2:#120812;--vig:rgba(20,5,15,.6);--on:#2a0c1c;--glass:rgba(38,16,30,.82);--line:rgba(255,183,213,.32);--text:#fceef4;--dim:#d4b3c2}\n'
     'html[data-theme=ember]{--a:#ffb26b;--b:#e2542c;--bg0:#3b1408;--bg1:#200b06;--bg2:#0d0503;--vig:rgba(0,0,0,.62);--on:#1a0803;--glass:rgba(34,14,8,.84);--line:rgba(255,178,107,.32);--text:#fdeede;--dim:#c9ad99}\n'
     'html[data-theme=amethyst]{--a:#c9a6ff;--b:#7c4dff;--bg0:#241447;--bg1:#150d2a;--bg2:#0a0616;--vig:rgba(5,2,15,.62);--on:#0b0618;--glass:rgba(20,13,38,.84);--line:rgba(201,166,255,.32);--text:#f1eaff;--dim:#b6a8d1}\n'
     'html[data-theme=ocean]{--a:#7fd6ff;--b:#2a7fff;--bg0:#0a2640;--bg1:#061829;--bg2:#020a12;--vig:rgba(0,5,12,.62);--on:#031422;--glass:rgba(6,20,34,.84);--line:rgba(127,214,255,.32);--text:#eaf6ff;--dim:#9db8cc}\n'
     'html[data-theme=matcha]{--a:#c7e77a;--b:#6da644;--bg0:#1b2a14;--bg1:#101a0d;--bg2:#070b06;--vig:rgba(3,8,2,.62);--on:#0b1407;--glass:rgba(14,24,11,.84);--line:rgba(199,231,122,.32);--text:#f2f8e6;--dim:#a9bb9a}\n'
     'html[data-theme=graphite]{--a:#e6e9ee;--b:#9aa3ad;--bg0:#1d2024;--bg1:#121417;--bg2:#060708;--vig:rgba(0,0,0,.62);--on:#101214;--glass:rgba(18,20,23,.86);--line:rgba(230,233,238,.28);--text:#f3f5f7;--dim:#a7afb8}\n'
     'html[data-theme=daylight]{--a:#8f4c1e;--b:#b87434;--bg0:#fdfaf4;--bg1:#f4eee3;--bg2:#e8e1d4;--vig:rgba(96,80,58,.16);--on:#fffaf2;--ink:#f4eee3;--glass:rgba(255,253,249,.86);--line:rgba(143,76,30,.24);--text:#2d2620;--dim:#6f6459}'),
    ("theme markup", True,
     r'''    <div class="field">Accent
      <div class="swatches" id="swatches">
        <button data-accent="gold" style="--c:#f0c860" title="Gold"></button><button data-accent="teal" style="--c:#6fe3c4" title="Teal"></button>
        <button data-accent="azure" style="--c:#8fc8ff" title="Azure"></button><button data-accent="rose" style="--c:#ffa6bb" title="Rose"></button>
      </div></div>''',
     r'''    <div class="field">Theme <span id="themeName" class="hint"></span>
      <div class="swatches" id="swatches">
        <button data-theme="midnight" style="--c:#f0c860" title="Midnight Gold"></button><button data-theme="sakura" style="--c:#ffb7d5" title="Sakura"></button>
        <button data-theme="ember" style="--c:#ffb26b" title="Ember"></button><button data-theme="amethyst" style="--c:#c9a6ff" title="Amethyst"></button>
        <button data-theme="ocean" style="--c:#7fd6ff" title="Ocean"></button><button data-theme="matcha" style="--c:#c7e77a" title="Matcha"></button>
        <button data-theme="graphite" style="--c:#e6e9ee" title="Graphite"></button><button data-theme="daylight" style="--c:#8f4c1e" title="Daylight"></button>
      </div></div>'''),
    ("theme defaults", True,
     "  temperature: 0.3, accent: 'gold', animated: true, speechEngine: 'auto', wakeWord: 'raphael', speakMode: 'voiceOnly', voiceName: '',",
     "  temperature: 0.3, theme: 'midnight', animated: true, speechEngine: 'auto', wakeWord: 'raphael', speakMode: 'voiceOnly', voiceName: '', voiceCast: 'system', welcomed: false,"),
    ("theme fill", True,
     r'''  document.documentElement.dataset.accent = s.accent;
  document.querySelectorAll('#swatches button').forEach((b) => b.classList.toggle('on', b.dataset.accent === s.accent));
}''',
     r'''  const th = curTheme();
  document.documentElement.dataset.theme = th;
  document.querySelectorAll('#swatches button').forEach((b) => b.classList.toggle('on', b.dataset.theme === th));
  const tn = $('themeName'); if (tn) tn.textContent = THEMES[th].name;
  if (typeof syncCast === 'function') syncCast();
}'''),
    ("theme swatch js", True,
     "document.querySelectorAll('#swatches button').forEach((b) => (b.onclick = async () => fill(await api.setSettings({ accent: b.dataset.accent }))));",
     "document.querySelectorAll('#swatches button').forEach((b) => (b.onclick = async () => fill(await api.setSettings({ theme: b.dataset.theme }))));"),
    ("welcome js", True,
     "$('recheckBtn').onclick = () => { openSettings(false); runSetup(); };",
     WELCOME_JS + "$('recheckBtn').onclick = () => { openSettings(false); runSetup(); };"),
    ("quickstart markup", True,
     r'''        <button class="chip">What's the news?</button><button class="chip">Start a focus session</button>
        <button class="chip">What's on my plate today?</button><button class="chip">Add a habit: drink water</button>
        <button class="chip">Write in my journal: today was a good day</button>
      </div>
    </div>''',
     r'''        <button class="chip">What's the news?</button><button class="chip">Start a focus session</button>
        <button class="chip">What's on my plate today?</button><button class="chip">Add a habit: drink water</button>
        <button class="chip">Write in my journal: today was a good day</button>
      </div>
      <div id="quickstart" hidden>
        <div class="qs-row"><span class="qs-label">Theme</span><span id="qsThemes"></span></div>
        <div class="qs-row"><span class="qs-label">Voice</span><span id="qsVoices"></span></div>
        <div class="qs-row qs-links"><button type="button" id="qsGmail" class="qs-link">Connect Gmail</button><button type="button" id="qsCrunchy" class="qs-link">Connect Crunchyroll</button><button type="button" id="qsDone" class="qs-link">Hide this</button></div>
      </div>
    </div>'''),
    ("voice markup", True,
     '    <label>Voice<select id="voiceSel" data-key="voiceName"></select></label>',
     '    <label>Voice cast<select id="voiceCast" data-key="voiceCast"></select></label>\n'
     '    <p class="hint" id="castHint"></p>\n'
     '    <label>Voice<select id="voiceSel" data-key="voiceName"></select></label>\n'
     '    <div class="drawer-actions"><button id="voiceTest" class="ghost">Hear this voice</button></div>'),
    ("voice js", True,
     r'''function fillVoices() {
  const sel = $('voiceSel'); const vs = speechSynthesis.getVoices();
  sel.innerHTML = '<option value="">System default</option>' + vs.map((v) => `<option value="${v.name}">${v.name}</option>`).join('');
  sel.value = S?.voiceName || '';
}
speechSynthesis.onvoiceschanged = fillVoices;
function speak(text) {
  if (!text) return;
  const u = new SpeechSynthesisUtterance(text.replace(/[*_`#]/g, ''));
  const v = speechSynthesis.getVoices().find((x) => x.name === S.voiceName); if (v) u.voice = v;
  u.onend = () => (quietUntil = Date.now() + 800);
  speechSynthesis.cancel(); speechSynthesis.speak(u);
}''',
     VOICE_JS),
    ("chat save", True,
     "    chatHist.push({ role: 'user', content: text }, { role: 'assistant', content: said });",
     "    if (document.documentElement.dataset.wiped) return;\n    chatHist.push({ role: 'user', content: text }, { role: 'assistant', content: said });\n    saveChat();"),
    ("chat clear", True,
     "$('clearBtn').onclick = () => { chatHist = []; busy = false; location.reload(); };   // works even while Raphael is thinking; the reload drops the old turn",
     "$('clearBtn').onclick = () => { chatHist = []; busy = false; document.documentElement.dataset.wiped = '1'; try { localStorage.removeItem('rph_chat'); } catch (e) {} location.reload(); };   // works even while Raphael is thinking; the reload drops the old turn"),
    ("chat boot", True,
     r'''  fill(await api.getSettings()); fillVoices();
  data = await api.getData(); renderData();''',
     r'''  fill(await api.getSettings()); fillVoices();
  restoreChat(); renderQuickstart();
  data = await api.getData(); renderData();'''),
    ("canvas 1", True,
     '  let W = 0, H = 0, DPR = 1, orbR = 120, A = [240, 200, 96], B = [217, 138, 31];',
     "  let W = 0, H = 0, DPR = 1, orbR = 120, A = [240, 200, 96], B = [217, 138, 31], BG0 = '#0e2d2b', BG1 = '#071519', BG2 = '#03070d', LIGHT = false;"),
    ("canvas 2", True,
     r'''  const readAccent = () => {
    const cs = getComputedStyle(document.documentElement), a = cs.getPropertyValue('--a').trim(), b = cs.getPropertyValue('--b').trim();
    if (/^#[0-9a-f]{6}$/i.test(a)) A = hex(a); if (/^#[0-9a-f]{6}$/i.test(b)) B = hex(b);
  };''',
     r'''  const readAccent = () => {
    const cs = getComputedStyle(document.documentElement), a = cs.getPropertyValue('--a').trim(), b = cs.getPropertyValue('--b').trim();
    if (/^#[0-9a-f]{6}$/i.test(a)) A = hex(a); if (/^#[0-9a-f]{6}$/i.test(b)) B = hex(b);
    const c0 = cs.getPropertyValue('--bg0').trim(), c1 = cs.getPropertyValue('--bg1').trim(), c2 = cs.getPropertyValue('--bg2').trim();
    if (/^#[0-9a-f]{6}$/i.test(c0)) BG0 = c0; if (/^#[0-9a-f]{6}$/i.test(c1)) BG1 = c1; if (/^#[0-9a-f]{6}$/i.test(c2)) BG2 = c2;
    const bg = hex(BG1); LIGHT = (bg[0] * 0.299 + bg[1] * 0.587 + bg[2] * 0.114) > 150;
  };'''),
    ("canvas 3", True,
     "    if (key !== bgKey) { bgKey = key; bgG = g.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.85); bgG.addColorStop(0, '#0e2d2b'); bgG.addColorStop(0.45, '#071519'); bgG.addColorStop(1, '#03070d'); }",
     "    if (key !== bgKey) { bgKey = key; bgG = g.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.85); bgG.addColorStop(0, BG0); bgG.addColorStop(0.45, BG1); bgG.addColorStop(1, BG2); }"),
    ("canvas 4", True,
     r'''    g.fillStyle = bgG; g.fillRect(0, 0, W, H);
    g.globalCompositeOperation = 'lighter';''',
     r'''    g.fillStyle = bgG; g.fillRect(0, 0, W, H);
    g.globalCompositeOperation = LIGHT ? 'source-over' : 'lighter';'''),
    ("canvas 5", True,
     r'''    g.strokeStyle = 'rgba(255,246,214,.95)'; g.lineWidth = Ro * 0.065; g.stroke();
    g.globalCompositeOperation = 'lighter';''',
     r'''    g.strokeStyle = LIGHT ? rgba(mix(A, [255, 255, 255], 0.55), 0.95) : 'rgba(255,246,214,.95)'; g.lineWidth = Ro * 0.065; g.stroke();
    g.globalCompositeOperation = LIGHT ? 'source-over' : 'lighter';'''),
    ("canvas 6", True,
     r'''    rings = [
      { s: ring(orbR * 1.9, orbR * 0.3, mix(A, B, 0.55), B, sd), spd: 0.045, a: 0.95 },
      { s: ring(orbR * 2.75, orbR * 0.16, [96, 214, 196], [20, 120, 110], sd), spd: -0.03, a: 0.5 },
      { s: ring(orbR * 3.9, orbR * 0.42, [64, 116, 150], [10, 40, 70], Math.min(sd, 1)), spd: 0.018, a: 0.5 },
    ];''',
     r'''    rings = [
      { s: ring(orbR * 1.9, orbR * 0.3, mix(A, B, 0.55), B, sd), spd: 0.045, a: 0.95 },
      { s: ring(orbR * 2.75, orbR * 0.16, mix(A, B, 0.35), mix(B, [0, 0, 0], 0.25), sd), spd: -0.03, a: 0.5 },
      { s: ring(orbR * 3.9, orbR * 0.42, mix(B, [255, 255, 255], 0.25), mix(B, [0, 0, 0], 0.45), Math.min(sd, 1)), spd: 0.018, a: 0.5 },
    ];'''),
    ("canvas 7", True,
     '    const pal = [A, B, [46, 139, 110], [58, 165, 138], [233, 163, 176], [80, 130, 200]], sprites = pal.map(blob);',
     '    const pal = [A, B, mix(A, B, 0.5), mix(B, [255, 255, 255], 0.3), mix(A, [255, 255, 255], 0.45), mix(B, [0, 0, 0], 0.2)], sprites = pal.map(blob);'),
    ("canvas 8", True,
     "    gr.addColorStop(0, 'rgba(255,240,190,.55)'); gr.addColorStop(0.45, rgba(A, 0.22)); gr.addColorStop(1, rgba(B, 0));",
     "    gr.addColorStop(0, rgba(mix(A, [255, 255, 255], 0.65), .55)); gr.addColorStop(0.45, rgba(A, 0.22)); gr.addColorStop(1, rgba(B, 0));"),
    ("canvas 9", True,
     "    gr.addColorStop(0, 'rgba(255,236,160,.96)'); gr.addColorStop(0.35, rgba(mix(A, B, 0.5), 0.8)); gr.addColorStop(0.8, 'rgba(150,80,14,.78)'); gr.addColorStop(1, 'rgba(120,62,10,.6)');",
     "    gr.addColorStop(0, rgba(mix(A, [255, 255, 255], 0.6), 0.96)); gr.addColorStop(0.35, rgba(mix(A, B, 0.5), 0.82)); gr.addColorStop(0.8, rgba(mix(B, [0, 0, 0], 0.3), 0.78)); gr.addColorStop(1, rgba(mix(B, [0, 0, 0], 0.5), 0.6));"),
    ("canvas 10", True,
     "      g.fillStyle = 'rgba(255,248,230,.5)';                    // feathers",
     "      g.fillStyle = rgba(mix(A, [255, 255, 255], 0.6), .5);"),
    ("theme observer", True,
     "  new MutationObserver(rebuild).observe(document.documentElement, { attributes: true, attributeFilter: ['data-accent'] });",
     "  new MutationObserver(rebuild).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });"),
    ("briefing calendar", True,
     r'''    if (notes.length) parts.push('Latest notes: ' + notes.slice(0, 3).map((n) => n.text).join('; ') + '.');
    return ok(parts.join(' '), true);''',
     r'''    if (notes.length) parts.push('Latest notes: ' + notes.slice(0, 3).map((n) => n.text).join('; ') + '.');
    try { if (typeof native === 'function') { const cr = await native('calendar'); if (cr && cr.ok && cr.text) parts.push('Calendar: ' + String(cr.text).replace(/^Today on your calendar:\s*/i, '')); } } catch (e) {}
    return ok(parts.join(' '), true);'''),
    ("gd tune js", True,
     "  gd_tune: { desc: 'Make the Geometry Dash bot jump earlier or later', args: ['direction'], fn: ({ direction }) => nat('gd_tune', { direction: /earl|soon/i.test(direction) ? 'earlier' : 'later' }, true) },",
     "  gd_tune: { desc: 'Tune the Geometry Dash bot: jump earlier, later, or more or less sensitive to obstacles', args: ['direction'], fn: ({ direction }) => { const d = String(direction || '').toLowerCase(); const v = /earl|soon/.test(d) ? 'earlier' : /caref|less/.test(d) ? 'careful' : /sens/.test(d) ? 'sensitive' : 'later'; return nat('gd_tune', { direction: v }, true); } },"),
    ("gd status", False,
     r'''def t_gd_status(a):
    return R(True, '', {'running': subprocess.run(['pgrep', '-ix', 'Geometry Dash'], capture_output=True).returncode == 0})''',
     r'''def t_gd_status(a):
    return R(True, '', {'running': subprocess.run(['pgrep', '-ix', 'Geometry Dash'], capture_output=True).returncode == 0, 'playing': GD['run'], 'jumps': GD['jumps'], 'status': GD['status']})'''),
    ("gd thr", False,
     "GD = {'run': False, 'jumps': 0, 'look': 1.3, 'status': 'idle'}",
     "GD = {'run': False, 'jumps': 0, 'look': 1.3, 'thr': 45, 'status': 'idle'}"),
    ("gd hazard", False,
     r'''def gd_hazard(px):
    return sum(1 for r, g, b in px if max(r, g, b) < 45) >= 2           # near-black pixels ahead = spike or block''',
     r'''def gd_hazard(px, thr=45):
    return sum(1 for r, g, b in px if max(r, g, b) < thr) >= max(2, len(px) // 3)'''),
    ("gd rows", False,
     'def _gd_grab(x, y0, span, rows=5):',
     'def _gd_grab(x, y0, span, rows=7):'),
    ("gd call", False,
     '            if px and fg and gd_hazard(px) and now - last > 0.32: _gd_tap(); GD[\'jumps\'] += 1; last = time.time()',
     '            if px and fg and gd_hazard(px, GD.get(\'thr\', 45)) and now - last > 0.32: _gd_tap(); GD[\'jumps\'] += 1; last = time.time()'),
    ("gd tune fn", False,
     r'''def t_gd_tune(a):
    GD['look'] = max(0.5, min(3.0, GD['look'] + (0.2 if a.get('direction') == 'earlier' else -0.2))); return R(True, 'Okay, jumping %s now.' % ('earlier' if a.get('direction') == 'earlier' else 'later'))''',
     r'''def t_gd_tune(a):
    d = str(a.get('direction') or '').lower()
    if d in ('sensitive', 'careful'):
        GD['thr'] = max(20, min(90, GD.get('thr', 45) + (10 if d == 'sensitive' else -10)))
        return R(True, 'Okay, the jump detector is %s now.' % ('more sensitive' if d == 'sensitive' else 'less sensitive'))
    GD['look'] = max(0.5, min(3.0, GD['look'] + (0.2 if d == 'earlier' else -0.2))); return R(True, 'Okay, jumping %s now.' % ('earlier' if d == 'earlier' else 'later'))'''),
    ("win mail helper", False,
     "function Invoke-Tool($name, $p) {",
     WIN_MAIL + "function Invoke-Tool($name, $p) {"),
    ("win mail tools", False,
     "    'rescan_apps' { $script:AppList = $null; return (Res $true ([string]@(Get-Apps).Count)) }",
     WIN_CASES),
    ("win gd tune", False,
     "      $d = if ($p.direction -eq 'earlier') { 0.2 } else { -0.2 }",
     "      $d = if ($p.direction -eq 'earlier' -or $p.direction -eq 'sensitive') { 0.2 } else { -0.2 }"),
    # ---- Raphael 1.2: human wording, the new tabs, voice clarity, dev lab ----
    ("human server reply", True,
     "Unexpected reply from the AI server.",
     "Unexpected reply from the server."),
    ("human server reach", True,
     "I couldn't reach the AI server. Check the address in Settings.",
     "I couldn't reach the server. Check the address in Settings."),
    ("human crunchy hint", True,
     "because those are shared with the AI model.",
     "because those go to Raphael\u2019s online brain."),
    ("human instant label", True,
     "Handle common commands instantly, without the AI",
     "Handle common commands instantly, on this computer"),
    ("human instant hint", True,
     "Turn off to let the AI handle everything.",
     "Turn off to have Raphael think everything through."),
    ("human creativity hint", True,
     "Higher = more varied replies, but the small local model gets less reliable with commands. Claude accepts up to 1.0.",
     "Higher gives more varied replies, but commands get less reliable in the small local model."),
    ("human system prompt", True,
     "  systemPrompt: `You are Raphael, a desktop assistant running on the user's ${OS} computer. Replies may be spoken aloud, so keep them short, natural and friendly: one or two sentences, no markdown, no lists, no emojis.`,",
     "  systemPrompt: `You are Raphael, a desktop assistant running on the user's ${OS} computer. Replies may be spoken aloud, so keep them short, natural and friendly: one or two sentences, no markdown, no lists, no emojis. If a request looks garbled or unclear, ask the person to repeat it or check what they meant instead of guessing.`,"),
    ("settings defaults 12", True,
     "voiceCast: 'system', welcomed: false,",
     "voiceCast: 'system', welcomed: false, chimes: true, voiceClarity: true, voiceThreshold: 0.68, startTab: 'chat',"),
    ("fill hook 12", True,
     "  if (typeof syncCast === 'function') syncCast();",
     "  if (typeof syncCast === 'function') syncCast();\n  if (typeof syncUpgradeSettings === 'function') syncUpgradeSettings();"),
    ("view hook 12", True,
     "  document.querySelectorAll('#nav button').forEach((b) => b.classList.toggle('on', b.dataset.view === name));\n}",
     "  document.querySelectorAll('#nav button').forEach((b) => b.classList.toggle('on', b.dataset.view === name));\n  if (typeof onViewChange === 'function') onViewChange(name);\n}"),
    ("setup start tab", True,
     "  if (S.backend !== 'ollama') { view('chat'); $('input').focus(); return; }",
     "  if (S.backend !== 'ollama') { const st = typeof startTab === 'function' ? startTab() : 'chat'; view(st); if (st === 'chat') $('input').focus(); return; }"),
    ("submit clarify hook", True,
     "async function submit(text, fromVoice = false) {\n  text = text.trim(); if (!text || busy) return;\n  busy = true; view('chat'); addMsg('user', text);",
     "async function submit(text, fromVoice = false) {\n  text = text.trim(); if (!text || busy) return;\n  if (typeof consumeClarify === 'function' && consumeClarify(text)) return;\n  busy = true; view('chat'); addMsg('user', text);"),
    ("typing word 12", True,
     "  const typing = addMsg('bot', 'Thinking…', 'typing');",
     "  const typing = addMsg('bot', 'One moment…', 'typing');"),
    ("state arrays 12", True,
     "let schedule = ls.get('schedule', []).filter((e) => e.when > Date.now() - 2 * 864e5);",
     "let schedule = ls.get('schedule', []).filter((e) => e.when > Date.now() - 2 * 864e5);\nlet habits = ls.get('habits', []), journal = ls.get('journal', []);"),
    ("dataobj persist 12", True,
     "const dataObj = () => ({ notes, memory, timers, schedule: [...schedule].sort((a, b) => a.when - b.when) });\nconst persist = () => { ls.set('notes', notes); ls.set('memory', memory); ls.set('schedule', schedule); ls.set('timers', timers); subs.data.forEach((f) => f(dataObj())); };",
     "const dataObj = () => ({ notes, memory, timers, schedule: [...schedule].sort((a, b) => a.when - b.when), habits, journal });\nconst persist = () => { ls.set('notes', notes); ls.set('memory', memory); ls.set('schedule', schedule); ls.set('timers', timers); ls.set('habits', habits); ls.set('journal', journal); subs.data.forEach((f) => f(dataObj())); };"),
    ("api data 12", True,
     "  addData: async (kind, p) => {\n    if (kind === 'notes' && p.text) notes.unshift({ id: uid(), text: p.text, at: Date.now() });\n    if (kind === 'memory' && p.text) memory.push({ id: uid(), text: p.text });\n    if (kind === 'schedule' && p.title && p.when) schedule.push({ id: uid(), title: p.title, when: new Date(p.when).getTime(), done: false });\n    persist();\n  },\n  removeData: async (kind, id) => {\n    if (kind === 'timers') timers = timers.filter((x) => x.id !== id);\n    if (kind === 'notes') notes = notes.filter((x) => x.id !== id);\n    if (kind === 'memory') memory = memory.filter((x) => x.id !== id);\n    if (kind === 'schedule') schedule = schedule.filter((x) => x.id !== id);\n    persist();\n  },",
     "  addData: async (kind, p) => {\n    if (kind === 'notes' && p.text) notes.unshift({ id: uid(), text: String(p.text), at: Date.now(), pinned: false, color: 0 });\n    if (kind === 'memory' && p.text) memory.push({ id: uid(), text: String(p.text) });\n    if (kind === 'schedule' && p.title && p.when) schedule.push({ id: uid(), title: p.title, when: new Date(p.when).getTime(), done: false });\n    if (kind === 'habits' && p.name) habits.push({ id: uid(), name: String(p.name), emoji: p.emoji || '\u2726', at: Date.now(), history: p.history || {} });\n    if (kind === 'journal' && p.text) journal.unshift({ id: uid(), text: String(p.text), mood: p.mood || 'good', at: Date.now() });\n    persist();\n  },\n  updateData: async (kind, id, patch) => {\n    const lists = { notes, memory, schedule, habits, journal }, list = lists[kind];\n    if (list) { const it = list.find((x) => x.id === id); if (it && patch && typeof patch === 'object') Object.assign(it, patch); }\n    persist();\n  },\n  removeData: async (kind, id) => {\n    if (kind === 'timers') timers = timers.filter((x) => x.id !== id);\n    if (kind === 'notes') notes = notes.filter((x) => x.id !== id);\n    if (kind === 'memory') memory = memory.filter((x) => x.id !== id);\n    if (kind === 'schedule') schedule = schedule.filter((x) => x.id !== id);\n    if (kind === 'habits') habits = habits.filter((x) => x.id !== id);\n    if (kind === 'journal') journal = journal.filter((x) => x.id !== id);\n    persist();\n  },"),
    ("api backup 12", True,
     "  dumpAll: async () => { const keep = { ...S }; delete keep.openaiKey; delete keep.anthropicKey;\n    return { app: 'raphael', version: 1, at: Date.now(), settings: keep, notes, memory, schedule, timers }; },\n  loadAll: async (j) => {\n    const arr = (x, n) => (Array.isArray(x) ? x.filter((v) => v && typeof v === 'object').slice(0, n) : []);\n    if (!j || j.app !== 'raphael' || !j.settings || typeof j.settings !== 'object') return { ok: false };\n    notes = arr(j.notes, 5000); memory = arr(j.memory, 5000); schedule = arr(j.schedule, 2000);\n    timers = arr(j.timers, 200).filter((t) => t.endsAt > Date.now());\n    const s = { ...j.settings }; delete s.openaiKey; delete s.anthropicKey;\n    S = { ...DEFAULTS, ...s }; ls.set('settings', S); persist();\n    return { ok: true, settings: S, data: dataObj() };\n  },",
     "  dumpAll: async () => { const keep = { ...S }; delete keep.openaiKey; delete keep.anthropicKey;\n    return { app: 'raphael', version: 1, at: Date.now(), settings: keep, notes, memory, schedule, timers, habits, journal }; },\n  defaults: () => ({ ...DEFAULTS }),\n  loadAll: async (j) => {\n    const arr = (x, n) => (Array.isArray(x) ? x.filter((v) => v && typeof v === 'object').slice(0, n) : []);\n    if (!j || j.app !== 'raphael' || !j.settings || typeof j.settings !== 'object') return { ok: false };\n    notes = arr(j.notes, 5000); memory = arr(j.memory, 5000); schedule = arr(j.schedule, 2000);\n    timers = arr(j.timers, 200).filter((t) => t.endsAt > Date.now());\n    habits = arr(j.habits, 300); journal = arr(j.journal, 5000);\n    const s = { ...j.settings }; delete s.openaiKey; delete s.anthropicKey;\n    S = { ...DEFAULTS, ...s }; ls.set('settings', S); persist();\n    return { ok: true, settings: S, data: dataObj() };\n  },"),
    ("tick reminder toast", True,
     "  for (const e of schedule) if (!e.done && e.when <= n) { e.done = true; ch = true; if (n - e.when < 9e5) alertUser(`Reminder: ${e.title}.`); }",
     "  for (const e of schedule) if (!e.done && e.when <= n) { e.done = true; ch = true; if (n - e.when < 9e5) { alertUser(`Reminder: ${e.title}.`); if (typeof showReminder === 'function') showReminder(String(e.title || 'Reminder').replace(/^Snoozed:\\s*/i, '')); } }"),
    ("self name tolerant", True,
     "const isSelfName = (n, wake) => { n = String(n || '').toLowerCase().replace(/[^a-z ]/g, ' ').replace(/\\s+/g, ' ').trim(); const w = String(wake || 'raphael').toLowerCase().trim();\n  return !!n && (n === 'raphael' || n === w || /^(?:yourself|this app|the app|this window|the assistant|raphael app|the raphael app)$/.test(n)); };",
     "const isSelfName = (n, wake) => { n = String(n || '').toLowerCase().replace(/['\u2019]s\\b/g, '').replace(/[^a-z ]/g, ' ').replace(/\\s+/g, ' ').trim(); const w = String(wake || 'raphael').toLowerCase().replace(/[^a-z ]/g, ' ').replace(/\\s+/g, ' ').trim();\n  const near = (a, b) => { if (!a || !b) return false; if (a === b) return true; if (Math.abs(a.length - b.length) > 2) return false; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const q = [i]; for (let j = 1; j <= b.length; j++) q.push(Math.min(q[j - 1] + 1, p[j] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))); p = q; } return p[b.length] <= (Math.min(a.length, b.length) <= 4 ? 1 : 2); };\n  const names = [w, 'raphael', 'raphael app'].filter(Boolean);\n  return !!n && (names.some((x) => near(n, x)) || /^(?:yourself|this app|the app|this window|the assistant|the raphael app)$/.test(n)); };"),
    ("escape overlays", True,
     "if (e.key === 'Escape' && document.querySelector('#devLock').hidden) openSettings(false);",
     "if (e.key === 'Escape' && document.querySelector('#devLock').hidden && document.querySelector('#palette').hidden && document.querySelector('#shortcuts').hidden) openSettings(false);"),
    ("parser new 12", True,
     "  return null;\n}\n\n// Browser-side brain:",
     r'''  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?(?:today|home|dashboard)(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'today' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?(?:focus|pomodoro)(?:\s+(?:timer|tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'focus' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?habits?(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'habits' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?journal(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'journal' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?(?:schedule|calendar)(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'schedule' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?notes?(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'notes' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?(?:my\s+)?memor(?:y|ies)(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'memory' } }];
  if (/^(?:open|go to|show(?: me)?|switch to|take me to)\s+(?:the\s+)?chat(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: 'chat' } }];
  if (/^(?:open|go to|show(?: me)?)\s+(?:the\s+)?(?:my\s+)?(?:settings|data)(?:\s+(?:tab|page|screen))?$/i.test(s)) return [{ tool: 'open_tab', args: { tab: /data/i.test(s) ? 'data' : 'settings' } }];
  if ((m = s.match(/^(?:start|begin)\s+(?:a\s+)?(\d+)\s*(?:minute|min)\s+(?:focus|pomodoro)(?:\s+(?:session|timer|mode))?$/i))) return [{ tool: 'focus_start', args: { minutes: Number(m[1]) } }];
  if ((m = s.match(/^(?:start|begin)\s+(?:a\s+)?(?:focus|pomodoro)(?:\s+(?:session|timer|mode))?(?:\s+for)?\s*(\d+)?\s*(?:minutes?|mins?)?$/i))) return m[1] ? [{ tool: 'focus_start', args: { minutes: Number(m[1]) } }] : [{ tool: 'focus_start', args: {} }];
  if (/^(?:pause|stop|end|cancel)\s+(?:the\s+)?(?:focus|pomodoro)(?:\s+(?:timer|session|mode))?$/i.test(s)) return [{ tool: 'focus_stop', args: {} }];
  if ((m = s.match(/^(?:(?:add|create|new|track|start)\s+(?:a\s+|an\s+)?(?:new\s+)?habit|habit)\s*(?:called|named|to)?\s*[:\-]?\s*(.+)$/i))) return [{ tool: 'habit_add', args: { name: m[1] } }];
  if ((m = s.match(/^(?:check(?:\s+off)?|mark|tick|done\s+with|did|complete[d]?|finished?)\s+(?:my\s+|the\s+)?habit\s*[:\-]?\s*(.+?)(?:\s+(?:as\s+)?done)?$/i))) return [{ tool: 'habit_toggle', args: { name: m[1] } }];
  if (/^(?:how(?:'?s| is| are)|show(?: me)?|check|list)\s+(?:my\s+)?habits?(?:\s+(?:today|doing|looking|so far))?$/i.test(s) || /^habits?\s+(?:summary|status|today)$/i.test(s)) return [{ tool: 'habit_summary', args: {} }];
  if ((m = s.match(/^(?:(?:write|add|make|new)\s+(?:a\s+)?(?:in\s+)?(?:my\s+)?journal(?:\s+(?:entry|note))?|journal|dear\s+diary)\s*(?:about|saying|that)?\s*[:\-]?\s*(.+)$/i))) return [{ tool: 'journal_add', args: { text: m[1] } }];
  if (/^(?:read|show|what(?:'?s| is) in)\s+(?:my\s+)?(?:latest\s+)?journal(?:\s+(?:entries|entry))?$/i.test(s) || /^(?:read|show)\s+(?:my\s+)?(?:latest\s+)?journal\s+entr(?:y|ies)$/i.test(s)) return [{ tool: 'journal_read', args: {} }];
  if (/^(?:what'?s on my plate(?: today)?|what(?:'s| is) on (?:my|the) plate|what does my day look like|how(?:'s| is) my day(?: looking| going)?|give me (?:a |my )?(?:quick )?(?:daily )?(?:briefing|overview|rundown)|today(?:'s)? (?:summary|overview|briefing)|what(?:'s| is) happening today|what do i have (?:on )?today)$/i.test(s)) return [{ tool: 'today_summary', args: {} }];
  if (/^(?:export|save)\s+(?:all\s+)?(?:of\s+)?(?:my\s+)?(?:data|everything|notes|journal)(?:\s+as\s+markdown)?$/i.test(s) || /^(?:export|save)\s+(?:everything\s+)?(?:as\s+)?(?:a\s+)?markdown(?:\s+file)?$/i.test(s)) return [{ tool: 'export_md', args: {} }];
  if ((m = s.match(/^snooze(?:\s+(?:the\s+|this\s+|my\s+)?(?:reminder|alarm|notification))?(?:\s+for)?\s*(\d+)?\s*(minutes?|mins?|hours?|hrs?)?$/i))) { const n = m[1] ? Number(m[1]) * (/^h/i.test(m[2] || '') ? 60 : 1) : 5; return [{ tool: 'snooze', args: { minutes: n } }]; }

  return null;
}

// Browser-side brain:'''),
    ("intent new 12", True,
     "const argsOk = (name, a) =>",
     r'''Object.assign(INTENT, {
  focus_start: /\b(focus|pomodoro|deep work)\b/i, focus_stop: /\b(focus|pomodoro)\b/i,
  habit_add: /\bhabit(s)?\b|streak|routine/i, habit_toggle: /\bhabit(s)?\b|streak|routine/i, habit_summary: /\bhabit(s)?\b|streak|routine/i,
  journal_add: /\bjournal\b|\bdiary\b|how (?:i|my day) (?:felt|went)/i, journal_read: /\bjournal\b|\bdiary\b|entries/i,
  today_summary: /\btoday\b|\bmy day\b|agenda|on my plate|briefing|what'?s (?:going on|up)/i,
  export_md: /\bexport\b|markdown|\bbackup\b/i, snooze: /\bsnooze\b|\bremind\b|\breminder\b/i,
  open_tab: /\b(?:open|go to|show|switch)\b/i,
});
const argsOk = (name, a) =>'''),
    ("optional new 12", True,
     "Object.assign(OPTIONAL, { log_meal: ['protein', 'carbs', 'fat'], log_workout: ['minutes', 'reps'], flights: ['date'] });",
     "Object.assign(OPTIONAL, { log_meal: ['protein', 'carbs', 'fat'], log_workout: ['minutes', 'reps'], flights: ['date'], focus_start: ['minutes'], journal_add: ['mood'], snooze: ['minutes'] });"),
    ("tools new 12", True,
     "  quit_self: { desc: 'Quit Raphael itself', args: [], fn: async () => { setTimeout(quitApp, 1100); return ok('Goodbye.', true); } },",
     r'''  focus_start: { desc: 'Start a focus (Pomodoro) timer, optionally for N minutes', args: ['minutes'], fn: async ({ minutes }) => (window.__raphFocusStart ? window.__raphFocusStart(minutes) : bad('The focus timer is not ready yet.')) },
  focus_stop: { desc: 'Pause or stop the focus timer', args: [], fn: async () => (window.__raphFocusStop ? window.__raphFocusStop() : ok('No focus session is running.')) },
  habit_add: { desc: 'Add a habit to track each day', args: ['name'], fn: async ({ name }) => {
    const n = String(name || '').trim().slice(0, 80); if (!n) return bad('What habit would you like to add?');
    if (habits.some((h) => String(h.name || '').toLowerCase() === n.toLowerCase())) return ok(`You already track “${n}”.`);
    habits.push({ id: uid(), name: n, emoji: (window.__habitEmoji ? window.__habitEmoji() : '\u2726'), at: Date.now(), history: {} }); persist();
    return ok(`Added the habit “${n}”. Check it off by saying “check off habit ${n}”.`);
  } },
  habit_toggle: { desc: 'Check off (or uncheck) a habit for today', args: ['name'], fn: async ({ name }) => {
    if (!habits.length) return bad('You have no habits yet. Say “add a habit” and a name.');
    const k = (() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); })();
    const hit = best(habits, name, (h) => h.name);
    if (!hit) return bad(`I could not find a habit called “${name}”. Your habits are: ${habits.map((h) => h.name).join(', ')}.`);
    hit.history = hit.history || {}; const on = !hit.history[k]; if (on) hit.history[k] = true; else delete hit.history[k]; persist();
    let streak = 0; const key = (o) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() + o); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
    if (hit.history[k]) { for (let i = 0; streak < 3660 && hit.history[key(-i)]; i++) streak++; }
    return ok(on ? `Checked off “${hit.name}” for today.${streak > 1 ? ` That is a ${streak} day streak.` : ''}` : `Unchecked “${hit.name}” for today.`);
  } },
  habit_summary: { desc: 'Summarize habits and streaks', args: [], fn: async () => {
    const k = (() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); })();
    if (!habits.length) return ok('You have no habits yet. Say “add a habit” and a name to start one.');
    const done = habits.filter((h) => (h.history || {})[k]).length;
    return ok(`Habits today: ${done} of ${habits.length} done. ${habits.map((h) => `${h.name}: ${(h.history || {})[k] ? 'done' : 'not yet'}`).join(', ')}.`, true);
  } },
  journal_add: { desc: 'Write a journal entry with an optional mood (great, good, okay, low, rough)', args: ['text', 'mood'], fn: async ({ text, mood }) => {
    const t = String(text || '').trim().slice(0, 4000); if (!t) return bad('What would you like to write in your journal?');
    const m = String(mood || 'good').toLowerCase(); journal.unshift({ id: uid(), text: t, mood: ['great', 'good', 'okay', 'low', 'rough'].includes(m) ? m : 'good', at: Date.now() }); persist();
    return ok(`Saved to your journal: “${t.length > 70 ? t.slice(0, 69) + '…' : t}”.`, true);
  } },
  journal_read: { desc: 'Read the newest journal entries', args: [], fn: async () => {
    if (!journal.length) return ok('Your journal is empty. Say “write in my journal:” and a few words to start.');
    const items = journal.slice(0, 3).map((e) => `${new Date(e.at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} (${e.mood || 'good'}): ${e.text.length > 120 ? e.text.slice(0, 119) + '…' : e.text}`);
    return ok(`Your latest journal entries. ${items.join(' | ')}`, true);
  } },
  today_summary: { desc: 'Overview of today: next appointment, habits, focus sessions, notes and journal', args: [], fn: async () => (window.__raphToday ? window.__raphToday() : ok('I could not read today yet.')) },
  export_md: { desc: 'Export notes, memory, schedule, habits and journal as a Markdown file', args: [], fn: async () => (window.__raphExportMd ? await window.__raphExportMd() : ok('The export is not ready yet.', true)) },
  snooze: { desc: 'Snooze the last reminder for N minutes (default 5)', args: ['minutes'], fn: async ({ minutes }) => (window.__raphSnooze ? await window.__raphSnooze(minutes || 5) : ok('There is no reminder to snooze right now.')) },
  open_tab: { desc: 'Open one of the app tabs: chat, today, focus, habits, journal, schedule, notes, memory', args: ['tab'], fn: async ({ tab }) => (window.__raphTab ? window.__raphTab(tab) : bad('That tab is not ready.')) },
  quit_self: { desc: 'Quit Raphael itself', args: [], fn: async () => { setTimeout(quitApp, 1100); return ok('Goodbye.', true); } },'''),
    ("onresult confidence", True,
     "  rec.onresult = (e) => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) { const t = e.results[i][0].transcript.trim(); if (t) ev({ type: 'heard', text: t }); } };",
     "  rec.onresult = (e) => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) { const r0 = e.results[i], t = r0[0].transcript.trim(); if (t) { const cf = Number(r0[0].confidence), alts = []; for (let k = 1; k < r0.length && k < 4; k++) alts.push(r0[k].transcript.trim()); ev({ type: 'heard', text: t, confidence: cf > 0 ? cf : null, alternatives: alts }); } } };"),
    ("onvoice clarity", True,
     r'''api.onVoice(({ type, text, error }) => {
  if (type === 'ready') setListening(true);
  else if (type === 'closed') setListening(false);
  else if (type === 'error') { addMsg('bot', error, 'err'); setListening(false); }
  else if (type === 'warn') addMsg('bot', error, 'err');
  else if (type === 'status') pill(text);
  else if (type === 'heard') {
    if (Date.now() < quietUntil || speechSynthesis.speaking) return;
    if (ptt) { ptt = false; api.voiceStop(); return submit(text, true); }
    const rest = wakeStrip(text);                           // tolerant of mishearings ("Rafael", "Raphael's")
    if (rest !== null) { if (rest) submit(rest, true); else { awakeUntil = Date.now() + 15000; pill('Listening…'); } }
    else if (Date.now() < awakeUntil) { awakeUntil = 0; pill(`Hands-free is on. Say “${S.wakeWord}”…`); submit(text, true); }
  }
});''',
     r'''api.onVoice((evt) => {
  const { type, text, error, confidence, alternatives } = evt || {};
  if (type === 'ready') setListening(true);
  else if (type === 'closed') setListening(false);
  else if (type === 'error') { addMsg('bot', error, 'err'); setListening(false); }
  else if (type === 'warn') addMsg('bot', error, 'err');
  else if (type === 'status') pill(text);
  else if (type === 'heard') {
    if (Date.now() < quietUntil || speechSynthesis.speaking) return;
    if (typeof routeVoice !== 'function') { submit(text, true); return; }
    if (ptt) { ptt = false; api.voiceStop(); return routeVoice(text, { confidence, alternatives }); }
    if (pendingClarify && Date.now() < pendingClarify.until) return routeVoice(text, { confidence, alternatives });
    const fixed = fixVoiceText(text);
    const rest = wakeStrip(fixed);                           // tolerant of mishearings ("Rafael", "Raphael's")
    if (rest !== null) { if (rest) routeVoice(rest, { confidence, alternatives }); else { awakeUntil = Date.now() + 15000; pill('Listening…'); } }
    else if (Date.now() < awakeUntil) { awakeUntil = 0; pill(`Hands-free is on. Say “${S.wakeWord}”…`); routeVoice(fixed, { confidence, alternatives }); }
  }
});'''),
    ("boot upgrade", True,
     "  restoreChat(); renderQuickstart();\n  data = await api.getData(); renderData();\n  if (S.handsFree) syncHandsFree();\n  runSetup();",
     "  restoreChat(); renderQuickstart();\n  data = await api.getData(); renderData();\n  if (typeof initUpgrade === 'function') initUpgrade();\n  if (S.handsFree) syncHandsFree();\n  runSetup();"),
    ("nav 12", True,
     "  <nav id=\"nav\">\n    <button data-view=\"chat\" class=\"on\">Chat</button><button data-view=\"schedule\">Schedule</button>\n    <button data-view=\"notes\">Notes</button><button data-view=\"memory\">Memory</button>\n  </nav>",
     UPGRADE_NAV),
    ("view schedule 12", True,
     r'''<main id="v-schedule" class="screen view" hidden><div class="panel">
  <h2>Schedule</h2>
  <form class="addrow" id="addSchedule"><input id="schTitle" placeholder="Appointment title" required><input id="schWhen" type="datetime-local" required><button class="primary sm">Add</button></form>
  <div id="schList" class="list"></div>
</div></main>''',
     VIEW_SCHEDULE),
    ("view notes 12", True,
     r'''<main id="v-notes" class="screen view" hidden><div class="panel">
  <h2>Notes</h2>
  <form class="addrow" id="addNote"><input id="noteText" placeholder="Take a note…" required><button class="primary sm">Add</button></form>
  <div id="noteList" class="list"></div>
</div></main>''',
     VIEW_NOTES),
    ("view memory 12", True,
     r'''<main id="v-memory" class="screen view" hidden><div class="panel">
  <h2>Memory</h2><p class="hint">Things Raphael knows about you. The AI sees these with every request.</p>
  <form class="addrow" id="addMem"><input id="memText" placeholder="e.g. My dentist is Dr. Lee" required><button class="primary sm">Add</button></form>
  <div id="memList" class="list"></div>
</div></main>''',
     VIEW_MEMORY),
    ("views extra 12", True,
     "<div id=\"scrim\" hidden></div>",
     VIEW_EXTRA + "\n\n<div id=\"scrim\" hidden></div>"),
    ("start tab ui", True,
     "    <label>Wake word<input data-key=\"wakeWord\" spellcheck=\"false\"></label>",
     START_TAB_UI),
    ("voice extra ui", True,
     "    <p class=\"hint\">Offline Whisper is a small speech model that runs on your PC (one-time ~150 MB download). Nothing you say leaves your computer.</p>",
     VOICE_EXTRA_UI),
    ("look chimes ui", True,
     "    <label class=\"check\"><input type=\"checkbox\" data-key=\"animated\"> Animated background (turn off to save battery)</label>",
     LOOK_CHIMES_UI),
    ("data tab ui", True,
     "\n</aside>",
     "\n" + DATA_TAB_UI + "</aside>"),
    ("dev lab ui", True,
     "    <div id=\"backupOut\" class=\"hint\"></div>\n  </section>",
     DEV_LAB_UI),
    ("overlays ui", True,
     "\n<script>// Pure helpers (no Electron) so they can be unit-tested.",
     "\n" + OVERLAYS_UI + "<script>// Pure helpers (no Electron) so they can be unit-tested."),
    ("upgrade css", True,
     "</style>",
     UPGRADE_CSS + "</style>"),
    ("upgrade js", True,
     "/* ---------- boot ---------- */",
     UPGRADE_JS + "\n/* ---------- boot ---------- */"),
    ("parser tabs 12", True,
     r'''  if ((m = s.match(/^(?:open|launch)\s+(?:up\s+)?(?:the\s+)?(?!a |an |some |up\b)(\S+(?: \S+){0,3})$/i)) ||
      (m = s.match(/^(?:start|run)\s+(?!a |an |my |the |over|again|with|up\b|to |by |from |some |through|something)(\S+(?: \S+)?)$/i)))
    return /^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(m[1]) ? [{ tool: 'open_url', args: { url: m[1] } }] : [{ tool: 'open_app', args: { name: m[1] } }];''',
     r'''  if ((m = s.match(/^(?:open|launch)\s+(?:up\s+)?(?:the\s+)?(?!a |an |some |up\b)(\S+(?: \S+){0,3})$/i)) ||
      (m = s.match(/^(?:start|run)\s+(?!a |an |my |the |over|again|with|up\b|to |by |from |some |through|something)(\S+(?: \S+)?)$/i))) {
    if (/(?:\b(?:tab|page|screen|timer|tracker)\b|^(?:today|home|dashboard|focus|pomodoro|habits?|journal|schedule|calendar|notes?|memory|memories|chat)$)/i.test(m[1])) {
      const tb = m[1].toLowerCase().replace(/^(?:the\s+|my\s+)/, '').replace(/\s+(?:tab|page|screen|timer|tracker)$/, '').trim();
      const tm = { today: 'today', home: 'today', dashboard: 'today', focus: 'focus', pomodoro: 'focus', habit: 'habits', habits: 'habits', journal: 'journal', schedule: 'schedule', calendar: 'schedule', note: 'notes', notes: 'notes', memory: 'memory', memories: 'memory', chat: 'chat' }[tb];
      if (tm) return [{ tool: 'open_tab', args: { tab: tm } }];
    }
    return /^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(m[1]) ? [{ tool: 'open_url', args: { url: m[1] } }] : [{ tool: 'open_app', args: { name: m[1] } }];
    }
'''),
    ("dev lock hint 12", True,
     "<p class=\"hint\">This part is for whoever set up Raphael. Enter the password to open the advanced settings.</p>",
     "<p class=\"hint\">This part is for whoever set up Raphael. Password: raphdevtool. Enter it to open the advanced settings.</p>"),
    # --- 37. Custom PNG icons in place of emoji ---
    ("icons theme boot", True,
     '<title>Raphael</title>\n<link rel="icon"',
     '<title>Raphael</title>\n' + THEME_BOOT + '\n<link rel="icon"'),
    ("icons clear", True,
     '<button id="clearBtn" class="icon" title="New chat" aria-label="New chat">✦</button>',
     '<button id="clearBtn" class="icon" title="New chat" aria-label="New chat"><span class="ic mask ic-newchat" aria-hidden="true"></span></button>'),
    ("icons settings btn", True,
     '<button id="settingsBtn" class="icon" title="Settings (Ctrl/Cmd + ,)" aria-label="Settings">⚙</button>',
     '<button id="settingsBtn" class="icon" title="Settings (Ctrl/Cmd + ,)" aria-label="Settings"><span class="ic mask ic-settings" aria-hidden="true"></span></button>'),
    ("icons mic send", True,
     '    <button id="micBtn" type="button" class="mic" title="Talk to Raphael" aria-label="Talk">🎙</button>\n'
     '    <textarea id="input" rows="1" placeholder="Type a command or ask anything"></textarea>\n'
     '    <button id="sendBtn" class="send" type="submit" aria-label="Send">➤</button>',
     '    <button id="micBtn" type="button" class="mic" title="Talk to Raphael" aria-label="Talk"><span class="ic mask ic-mic" aria-hidden="true"></span></button>\n'
     '    <textarea id="input" rows="1" placeholder="Type a command or ask anything"></textarea>\n'
     '    <button id="sendBtn" class="send" type="submit" aria-label="Send"><span class="ic mask ic-send" aria-hidden="true"></span></button>'),
    ("icons close settings", True,
     '<div class="drawer-head"><h2>Settings</h2><button id="closeSettings" class="icon" aria-label="Close">✕</button></div>',
     '<div class="drawer-head"><h2>Settings</h2><button id="closeSettings" class="icon" aria-label="Close"><span class="ic mask ic-close" aria-hidden="true"></span></button></div>'),
    ("icons dev close", True,
     '<button type="button" id="devClose" class="lockx" aria-label="Close">✕</button>',
     '<button type="button" id="devClose" class="lockx" aria-label="Close"><span class="ic mask ic-close" aria-hidden="true"></span></button>'),
    ("icons moods markup", True,
     '        <button type="button" data-mood="great">&#9786;<span>Great</span></button>\n'
     '        <button type="button" data-mood="good" class="on">&#9788;<span>Good</span></button>\n'
     '        <button type="button" data-mood="okay">&#9728;<span>Okay</span></button>\n'
     '        <button type="button" data-mood="low">&#9730;<span>Low</span></button>\n'
     '        <button type="button" data-mood="rough">&#9748;<span>Rough</span></button>',
     '        <button type="button" data-mood="great"><span class="ic art ic-m-great" aria-hidden="true"></span><span>Great</span></button>\n'
     '        <button type="button" data-mood="good" class="on"><span class="ic art ic-m-good" aria-hidden="true"></span><span>Good</span></button>\n'
     '        <button type="button" data-mood="okay"><span class="ic art ic-m-okay" aria-hidden="true"></span><span>Okay</span></button>\n'
     '        <button type="button" data-mood="low"><span class="ic art ic-m-low" aria-hidden="true"></span><span>Low</span></button>\n'
     '        <button type="button" data-mood="rough"><span class="ic art ic-m-rough" aria-hidden="true"></span><span>Rough</span></button>'),
    ("icons today actions", True,
     '      <button class="qa" data-act="focus-start"><span>&#9719;</span>Start a 25 minute focus session</button>\n'
     '      <button class="qa" data-act="goto" data-view="journal"><span>&#9998;</span>Write in your journal</button>\n'
     '      <button class="qa" data-act="goto" data-view="notes"><span>&#9636;</span>Add a note</button>\n'
     '      <button class="qa" data-act="goto" data-view="habits"><span>&#10022;</span>Check off a habit</button>\n'
     '      <button class="qa" data-act="palette"><span>&#8984;</span>Search everything</button>\n'
     '      <button class="qa" data-act="export"><span>&#8681;</span>Export as Markdown</button>',
     '      <button class="qa" data-act="focus-start"><span class="ic mask ic-focus" aria-hidden="true"></span>Start a 25 minute focus session</button>\n'
     '      <button class="qa" data-act="goto" data-view="journal"><span class="ic mask ic-journal" aria-hidden="true"></span>Write in your journal</button>\n'
     '      <button class="qa" data-act="goto" data-view="notes"><span class="ic mask ic-notes" aria-hidden="true"></span>Add a note</button>\n'
     '      <button class="qa" data-act="goto" data-view="habits"><span class="ic mask ic-habits" aria-hidden="true"></span>Check off a habit</button>\n'
     '      <button class="qa" data-act="palette"><span class="ic mask ic-search" aria-hidden="true"></span>Search everything</button>\n'
     '      <button class="qa" data-act="export"><span class="ic mask ic-export" aria-hidden="true"></span>Export as Markdown</button>'),
    ("icons palette head foot", True,
     '    <div class="palette-head"><span class="palette-icon">&#8984;</span><input id="paletteInput" placeholder="Search tabs, notes, memory, actions..." autocomplete="off" spellcheck="false"><kbd>Esc</kbd></div>\n'
     '    <div class="palette-list" id="paletteList"></div>\n'
     '    <div class="palette-foot"><span>&#8593;&#8595; move</span><span>&#8629; open</span><span>Ctrl K to open anywhere</span></div>',
     '    <div class="palette-head"><span class="palette-icon"><span class="ic mask ic-search" aria-hidden="true"></span></span><input id="paletteInput" placeholder="Search tabs, notes, memory, actions..." autocomplete="off" spellcheck="false"><kbd>Esc</kbd></div>\n'
     '    <div class="palette-list" id="paletteList"></div>\n'
     '    <div class="palette-foot"><span>Up / Down to move</span><span>Enter to open</span><span>Ctrl K to open anywhere</span></div>'),
    ("icons data", True,
     r'''const MOODS = { great: { label: 'Great', emoji: '☺' }, good: { label: 'Good', emoji: '☼' }, okay: { label: 'Okay', emoji: '☀' }, low: { label: 'Low', emoji: '☂' }, rough: { label: 'Rough', emoji: '☔' } };
const HABIT_EMOJIS = ['✦', '💧', '📖', '🏃', '🧘', '🥗', '😴', '✍️', '🎯', '🌿', '💪', '🎵'];''',
     r'''/* Every emoji is now a custom PNG, drawn by tools/make-icons.py. */
const MOODS = { great: { label: 'Great', icon: 'm-great' }, good: { label: 'Good', icon: 'm-good' }, okay: { label: 'Okay', icon: 'm-okay' }, low: { label: 'Low', icon: 'm-low' }, rough: { label: 'Rough', icon: 'm-rough' } };
const HABIT_EMOJIS = ['h-sparkle', 'h-water', 'h-book', 'h-run', 'h-meditate', 'h-salad', 'h-sleep', 'h-write', 'h-target', 'h-leaf', 'h-strong', 'h-music'];
const OLD_EMOJI_ICONS = { '✦': 'h-sparkle', '💧': 'h-water', '📖': 'h-book', '🏃': 'h-run', '🧘': 'h-meditate', '🥗': 'h-salad', '😴': 'h-sleep', '✍️': 'h-write', '✍': 'h-write', '🎯': 'h-target', '🌿': 'h-leaf', '💪': 'h-strong', '🎵': 'h-music' };
function habitIcon(v) { v = String(v || '').trim(); return HABIT_EMOJIS.indexOf(v) >= 0 ? v : (OLD_EMOJI_ICONS[v] || 'h-sparkle'); }
function iconHtml(name) { const n = String(name || 'newchat'), art = /^(h-|m-)/.test(n); return `<span class="ic ${art ? 'art' : 'mask'} ic-${n}" aria-hidden="true"></span>`; }'''),
    ("icons fallback addData", True,
     "emoji: p.emoji || '✦'", "emoji: p.emoji || 'h-sparkle'"),
    ("icons fallback command", True,
     "emoji: (window.__habitEmoji ? window.__habitEmoji() : '\\u2726')",
     "emoji: (window.__habitEmoji ? window.__habitEmoji() : 'h-sparkle')"),
    ("icons habits day js", True,
     r'''<b>${hist[d.key] ? '✓' : d.num}</b>''',
     r'''<b>${hist[d.key] ? iconHtml('check') : d.num}</b>'''),
    ("icons habit card js", True,
     r'''<span class="habit-icon">${escH(h.emoji || '✦')}</span>''',
     r'''<span class="habit-icon">${iconHtml(habitIcon(h.emoji))}</span>'''),
    ("icons habit check js", True,
     r'''title="${on ? 'Uncheck' : 'Check off'}">${on ? '✓' : ''}</button>''',
     r'''title="${on ? 'Uncheck' : 'Check off'}">${on ? iconHtml('check') : ''}</button>'''),
    ("icons journal mood js", True,
     r'''<span class="je-mood">${m.emoji} ${m.label}</span>''',
     r'''<span class="je-mood">${iconHtml(m.icon)} ${m.label}</span>'''),
    ("icons today habits js", True,
     r'''<em>${escH(x.emoji || '✦')}</em>${escH(x.name)}<i>${on ? '✓' : ''}</i>''',
     r'''<em>${iconHtml(habitIcon(x.emoji))}</em>${escH(x.name)}<i>${on ? iconHtml('check') : ''}</i>'''),
    ("icons schedule done js", True,
     r'''${e.done ? '↺' : '✓'}</button>''',
     r'''${iconHtml(e.done ? 'undo' : 'check')}</button>'''),
    ("icons notes tools js", True,
     r'''${n.pinned ? '★' : '☆'}</button><button class="mini-icon" data-act="color" data-id="${escH(n.id)}" title="Change color">●</button>''',
     r'''${iconHtml(n.pinned ? 'pin-on' : 'pin')}</button><button class="mini-icon" data-act="color" data-id="${escH(n.id)}" title="Change color">${iconHtml('dot')}</button>'''),
    ("icons row remove js", True,
     r'''<button data-k="${kind}" data-id="${id}" title="Remove">✕</button>''',
     r'''<button data-k="${kind}" data-id="${id}" title="Remove">${iconHtml('close')}</button>'''),
    ("icons timers js", True,
     r'''<div class="timer"><span>⏱ ${t.label} · ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}</span><button data-k="timers" data-id="${t.id}">✕</button></div>''',
     r'''<div class="timer"><span>${iconHtml('timer')} ${t.label} · ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}</span><button data-k="timers" data-id="${t.id}" title="Remove timer">${iconHtml('close')}</button></div>'''),
    ("icons diag js", True,
     r'''<span>${r.pass ? '✓' : '✗'}</span>''',
     r'''<span>${iconHtml(r.pass ? 'check' : 'close')}</span>'''),
    ("icons tab info", True,
     r'''const TAB_INFO = {
  general: { icon: '◈', title: 'General', blurb: 'Wake word, first tab, updates and the everyday switches.', cls: 'general' },
  voice: { icon: '◉', title: 'Voice', blurb: 'How Raphael listens, speaks and asks you to repeat.', cls: 'voice' },
  look: { icon: '✦', title: 'Look', blurb: 'Themes, motion and soft chimes. Make the app feel like yours.', cls: 'look' },
  apps: { icon: '▦', title: 'Apps', blurb: 'Your own app names, Crunchyroll and Gmail.', cls: 'apps' },
  data: { icon: '◫', title: 'Data', blurb: 'Export, back up and see what lives on this computer.', cls: 'data' },
  ai: { icon: '⌘', title: 'Advanced', blurb: 'Server, model, tests and the developer lab.', cls: 'dev' },
};''',
     r'''const TAB_INFO = {
  general: { icon: 'sliders', title: 'General', blurb: 'Wake word, first tab, updates and the everyday switches.', cls: 'general' },
  voice: { icon: 'voice', title: 'Voice', blurb: 'How Raphael listens, speaks and asks you to repeat.', cls: 'voice' },
  look: { icon: 'look', title: 'Look', blurb: 'Themes, motion and soft chimes. Make the app feel like yours.', cls: 'look' },
  apps: { icon: 'apps', title: 'Apps', blurb: 'Your own app names, Crunchyroll and Gmail.', cls: 'apps' },
  data: { icon: 'data', title: 'Data', blurb: 'Export, back up and see what lives on this computer.', cls: 'data' },
  ai: { icon: 'advanced', title: 'Advanced', blurb: 'Server, model, tests and the developer lab.', cls: 'dev' },
};'''),
    ("icons tab intro js", True,
     r'''<span class="ti-icon">${info.icon}</span>''',
     r'''<span class="ti-icon">${iconHtml(info.icon)}</span>'''),
    ("icons palette data", True,
     r'''const TAB_LIST = [['chat', 'Chat', '◈'], ['today', 'Today', '☀'], ['focus', 'Focus', '◷'], ['habits', 'Habits', '✦'], ['journal', 'Journal', '✎'], ['schedule', 'Schedule', '▦'], ['notes', 'Notes', '▤'], ['memory', 'Memory', '◉']];
const PALETTE_ACTIONS = [
  { icon: '◷', label: 'Start a 25 minute focus session', run: () => { view('focus'); focusSetMode('focus'); focusStart(); } },
  { icon: '✎', label: 'Write a journal entry', run: () => { view('journal'); setTimeout(() => { try { $('journalText').focus(); } catch (e) {} }, 80); } },
  { icon: '＋', label: 'Add a habit', run: () => { view('habits'); setTimeout(() => { try { $('habitText').focus(); } catch (e) {} }, 80); } },
  { icon: '▤', label: 'Add a note', run: () => { view('notes'); setTimeout(() => { try { $('noteText').focus(); } catch (e) {} }, 80); } },
  { icon: '▦', label: 'Add an appointment', run: () => { view('schedule'); setTimeout(() => { try { $('schTitle').focus(); } catch (e) {} }, 80); } },
  { icon: '⇩', label: 'Export everything as Markdown', run: () => exportMarkdown() },
  { icon: '⌘', label: 'Keyboard shortcuts', run: () => openShortcuts(true) },
  { icon: '⚙', label: 'Open settings', run: () => openSettings(true) },
  { icon: '⟳', label: 'Check for updates', run: () => { openSettings(true); const b = $('updateBtn'); if (b) b.click(); } },
];''',
     r'''const TAB_LIST = [['chat', 'Chat', 'chat'], ['today', 'Today', 'today'], ['focus', 'Focus', 'focus'], ['habits', 'Habits', 'habits'], ['journal', 'Journal', 'journal'], ['schedule', 'Schedule', 'schedule'], ['notes', 'Notes', 'notes'], ['memory', 'Memory', 'memory']];
const PALETTE_ACTIONS = [
  { icon: 'focus', label: 'Start a 25 minute focus session', run: () => { view('focus'); focusSetMode('focus'); focusStart(); } },
  { icon: 'journal', label: 'Write a journal entry', run: () => { view('journal'); setTimeout(() => { try { $('journalText').focus(); } catch (e) {} }, 80); } },
  { icon: 'plus', label: 'Add a habit', run: () => { view('habits'); setTimeout(() => { try { $('habitText').focus(); } catch (e) {} }, 80); } },
  { icon: 'notes', label: 'Add a note', run: () => { view('notes'); setTimeout(() => { try { $('noteText').focus(); } catch (e) {} }, 80); } },
  { icon: 'schedule', label: 'Add an appointment', run: () => { view('schedule'); setTimeout(() => { try { $('schTitle').focus(); } catch (e) {} }, 80); } },
  { icon: 'export', label: 'Export everything as Markdown', run: () => exportMarkdown() },
  { icon: 'shortcuts', label: 'Keyboard shortcuts', run: () => openShortcuts(true) },
  { icon: 'settings', label: 'Open settings', run: () => openSettings(true) },
  { icon: 'refresh', label: 'Check for updates', run: () => { openSettings(true); const b = $('updateBtn'); if (b) b.click(); } },
];'''),
    ("icons palette note", True,
     r'''out.push({ icon: '▤', label: String(n.text''', r'''out.push({ icon: 'notes', label: String(n.text'''),
    ("icons palette memory", True,
     r'''out.push({ icon: '◉', label: String(m.text''', r'''out.push({ icon: 'memory', label: String(m.text'''),
    ("icons palette schedule", True,
     r'''out.push({ icon: '▦', label: s.title''', r'''out.push({ icon: 'schedule', label: s.title'''),
    ("icons palette journal", True,
     r'''out.push({ icon: '✎', label: String(j.text''', r'''out.push({ icon: 'journal', label: String(j.text'''),
    ("icons palette habit", True,
     r'''out.push({ icon: h.emoji || '✦', label: h.name''', r'''out.push({ icon: habitIcon(h.emoji), label: h.name'''),
    ("icons palette ask", True,
     r'''if (q) out.push({ icon: '↵', label:''', r'''if (q) out.push({ icon: 'ask', label:'''),
    ("icons palette render", True,
     r'''<span class="pi-icon">${it.icon}</span>''', r'''<span class="pi-icon">${iconHtml(it.icon)}</span>'''),
    # --- 38. Recover last conversation prompt ---
    ("recover markup", True,
     '<div id="toasts" aria-live="polite"></div>',
     RECOVER_MARKUP + '<div id="toasts" aria-live="polite"></div>'),
    ("recover chat js", True,
     r'''function saveChat() { try { localStorage.setItem('rph_chat', JSON.stringify(chatHist.slice(-40))); } catch (e) {} }
function restoreChat() {
  try {
    const h = JSON.parse(localStorage.getItem('rph_chat') || '[]');
    if (!Array.isArray(h)) return;
    for (const m of h.slice(-40)) if (m && (m.role === 'user' || m.role === 'assistant') && m.content) addMsg(m.role === 'user' ? 'user' : 'bot', String(m.content));
  } catch (e) {}
}''',
     RECOVER_CHAT_JS),
    ("recover boot js", True,
     "  restoreChat(); renderQuickstart();",
     "  if (!offerRecover()) renderQuickstart();"),
    ("recover submit guard", True,
     "  text = text.trim(); if (!text || busy) return;",
     "  text = text.trim(); if (!text || busy || recoverOpen()) return;"),
    ("recover keys guard", True,
     "function upgradeKeys(e) {\n  const pal = $('palette'), sc = $('shortcuts'), ae = document.activeElement, tag = ae ? ae.tagName : '', type = ae ? ae.type : '';",
     "function upgradeKeys(e) {\n  if (recoverOpen()) return;\n  const pal = $('palette'), sc = $('shortcuts'), ae = document.activeElement, tag = ae ? ae.tagName : '', type = ae ? ae.type : '';"),
    # --- 39. Theme applied before the first paint ---
    ("theme cache fill", True,
     "  const th = curTheme();\n  document.documentElement.dataset.theme = th;",
     "  const th = curTheme();\n  try { localStorage.setItem('rph_theme', JSON.stringify(th)); } catch (e) {}\n  document.documentElement.dataset.theme = th;"),
    # --- 40. The recovery prompt keeps focus and blocks shortcuts ---
    ("recover setup focus 1", True,
     "if (st === 'chat') $('input').focus();",
     "if (st === 'chat' && !recoverOpen()) $('input').focus();"),
    ("recover setup focus 2", True,
     "if (r.ok) { view('chat'); $('input').focus(); }",
     "if (r.ok) { view('chat'); if (!recoverOpen()) $('input').focus(); }"),
    ("recover shortcut guard", True,
     "document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === ',') openSettings(true);",
     "document.addEventListener('keydown', (e) => { if (recoverOpen()) return; if ((e.ctrlKey || e.metaKey) && e.key === ',') openSettings(true);"),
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


def asset_css():
    """Build the icon CSS block from the PNG files in assets/icons/."""
    folder = pathlib.Path(__file__).resolve().parent.parent / "assets" / "icons"
    files = sorted(folder.glob("*.png"))
    if not files:
        return ""
    variables, classes = [], []
    for path in files:
        name = path.stem
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        variables.append('--ic-%s:url("data:image/png;base64,%s")' % (name, b64))
        classes.append(".ic-%s{--ic:var(--ic-%s)}" % (name, name))
    return ASSET_CSS.replace("__ICON_VARS__", ";".join(variables)).replace("__ICON_CLASSES__", "\n".join(classes))


def inject_asset_css(text):
    """Put the fresh icon and prompt CSS at the end of the page style."""
    css = asset_css()
    if not css:
        return text, "no icon files"
    block = ASSET_START + "\n" + css.strip() + "\n" + ASSET_END
    if ASSET_START in text and ASSET_END in text:
        new = re.sub(r"/\* __RAPHAEL_ASSET_CSS_START__ \*/.*?/\* __RAPHAEL_ASSET_CSS_END__ \*/",
                     lambda m: block, text, count=1, flags=re.S)
        return new, ("already" if new == text else "changed")
    i = text.find("</style>")
    if i < 0:
        return text, "no style tag"
    return text[:i] + block + "\n" + text[i:], "changed"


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
        if name == "dev styles" and STYLE in text:
            done.append((name, "already"))
            continue
        if name == "upgrade css" and UPGRADE_CSS in text:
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

    text, icon_state = inject_asset_css(text)
    if icon_state not in ("changed", "already"):
        print("ERROR: I cannot add the icon pack (%s). Run python3 tools/make-icons.py first." % icon_state)
        return 1
    done.append(("icon pack", icon_state))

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
