"""Gmail over IMAP and SMTP with an app password."""

import email
import imaplib
import re
import smtplib
import socket
import ssl
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import formataddr, parseaddr

IMAP_HOST = "imap.gmail.com"
SMTP_HOST = "smtp.gmail.com"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def valid_address(email_addr):
    return bool(EMAIL_RE.match(str(email_addr or "").strip()))


def _decode(value):
    try:
        return str(make_header(decode_header(value or "")))
    except Exception:
        return str(value or "")


def _friendly_imap(err):
    text = str(err or "")
    if "AUTHENTICATIONFAILED" in text.upper() or "Invalid credentials" in text or "LOGIN" in text.upper():
        return "Gmail rejected that login. Use a 16-character Google App Password (Google Account → Security → App passwords), not your normal password."
    if isinstance(err, socket.timeout) or "timed out" in text.lower():
        return "Gmail took too long to answer. Check your connection and try again."
    return "I couldn't reach Gmail right now. Check your connection and app password."


def _connect_imap(email_addr, password, timeout=15):
    client = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=timeout, ssl_context=ssl.create_default_context())
    client.login(str(email_addr).strip(), str(password).replace(" ", ""))
    return client


def test_connection(email_addr, password):
    if not valid_address(email_addr):
        return False, "That Gmail address doesn't look right."
    if not password:
        return False, "Add a Google App Password first."
    client = None
    try:
        client = _connect_imap(email_addr, password)
        client.select("INBOX", readonly=True)
        return True, "Connected to Gmail for %s." % email_addr.strip()
    except imaplib.IMAP4.error as e:
        return False, _friendly_imap(e)
    except Exception as e:
        return False, _friendly_imap(e)
    finally:
        if client:
            try:
                client.logout()
            except Exception:
                pass


def unread(email_addr, password, limit=5):
    if not password or not valid_address(email_addr):
        return {"ok": False, "detail": "Gmail isn't set up yet. Add your address and App Password in Settings → Apps."}
    client = None
    try:
        client = _connect_imap(email_addr, password)
        client.select("INBOX", readonly=True)
        status, data = client.search(None, "UNSEEN")
        if status != "OK":
            return {"ok": False, "detail": "Gmail wouldn't show the inbox just now."}
        ids = (data[0] or b"").split()
        total = len(ids)
        messages = []
        for msg_id in reversed(ids[-max(1, int(limit)):]):
            status, fetched = client.fetch(msg_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if status != "OK" or not fetched:
                continue
            raw = None
            for part in fetched:
                if isinstance(part, tuple) and part[1]:
                    raw = part[1]
                    break
            if not raw:
                continue
            parsed = email.message_from_bytes(raw)
            sender = _decode(parsed.get("From", ""))
            name, addr = parseaddr(sender)
            sender = name or addr or "Someone"
            subject = _decode(parsed.get("Subject", "")) or "(no subject)"
            messages.append({"from": sender, "address": addr, "subject": subject, "date": parsed.get("Date", "")})
        return {"ok": True, "count": total, "messages": messages,
                "detail": ("%d unread email%s." % (total, "" if total == 1 else "s")) if total else "Inbox zero — no unread email."}
    except imaplib.IMAP4.error as e:
        return {"ok": False, "detail": _friendly_imap(e)}
    except Exception as e:
        return {"ok": False, "detail": _friendly_imap(e)}
    finally:
        if client:
            try:
                client.logout()
            except Exception:
                pass


def unread_text(email_addr, password, limit=5):
    result = unread(email_addr, password, limit)
    if not result.get("ok"):
        return result.get("detail", "Gmail isn't available.")
    if not result["count"]:
        return result["detail"]
    lines = ["%d unread email%s." % (result["count"], "" if result["count"] == 1 else "s")]
    for m in result["messages"]:
        lines.append("• %s — %s" % (m["from"], m["subject"]))
    return "\n".join(lines)


def send(email_addr, password, to, subject, body, cc="", bcc=""):
    if not valid_address(email_addr) or not password:
        return False, "Gmail isn't set up yet. Add your address and App Password in Settings → Apps."
    recipients = []
    for field in (to, cc, bcc):
        for piece in re.split(r"[;,]", str(field or "")):
            piece = piece.strip()
            if piece:
                if not valid_address(piece):
                    return False, "\"%s\" doesn't look like a valid email address." % piece
                recipients.append(piece)
    if not recipients:
        return False, "Who should I send it to?"
    msg = EmailMessage()
    msg["From"] = formataddr(("", email_addr.strip()))
    msg["To"] = ", ".join(p.strip() for p in re.split(r"[;,]", str(to or "")) if p.strip())
    if cc:
        msg["Cc"] = cc.strip()
    msg["Subject"] = str(subject or "").strip() or "(no subject)"
    msg.set_content(str(body or "").strip() or " ")
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=18, context=ssl.create_default_context()) as server:
            server.login(email_addr.strip(), str(password).replace(" ", ""))
            server.send_message(msg, from_addr=email_addr.strip(), to_addrs=recipients)
        return True, "Email sent to %s." % ", ".join(recipients[:3])
    except smtplib.SMTPAuthenticationError:
        return False, "Gmail rejected that login. Use a Google App Password in Settings → Apps."
    except (smtplib.SMTPException, socket.timeout, OSError):
        return False, "Gmail didn't accept the message just now. Check your connection and try again."
