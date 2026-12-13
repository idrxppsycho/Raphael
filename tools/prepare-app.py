#!/usr/bin/env python3
"""
Prepare an existing Raphael app file for the online brain.

    python3 tools/prepare-app.py canonraph-macOS.py --url https://your-server
    python3 tools/prepare-app.py canonraph-Windows.ps1 --url https://your-server

It writes a new file next to the old one, named ...-ready.py / ...-ready.ps1.
The old file is never touched unless you pass --in-place. Run it again on a
-ready file and it updates that same file, so a second run is safe.

What it changes:

  1. The Brain list gets "Raphael server (online)" first. Ollama becomes
     "Ollama (this computer)", a fallback you pick yourself.
  2. The default brain is the online server, so the first run opens in chat.
  3. The address field and its hint tell the truth about where messages go.
  4. Creativity starts at 0.3, which keeps the JSON answers steady.
  5. The settings panel shows the address for both brains, and hides the local
     re-check button for the online brain.
  6. Your server address replaces the local one in the app settings.
  7. The file's own header stops saying that it installs Ollama on first run.

The local Ollama helper keeps its own address, so the fallback still works.

If a required line is missing, it stops and writes nothing. That means your
file is a different version, and I need to see it.
"""

import argparse
import pathlib
import re
import sys

# (name, required, old, new). A required miss stops the run.
CHANGES = (
    ("online brain", True,
     '<option value="ollama">Ollama (local, private)</option>',
     '<option value="hosted">Raphael server (online)</option>'
     '<option value="ollama">Ollama (this computer)</option>'),
    ("address label", True,
     '<label>Ollama address<input data-key="url" spellcheck="false"></label>',
     '<label>Server address<input data-key="url" spellcheck="false"></label>'),
    ("privacy line", True,
     '<p class="hint">Runs on your PC, nothing leaves it. '
     'Raphael installs Ollama and downloads the model for you.</p>',
     '<p class="hint">Your messages go to this server, and the server sends them '
     'to the AI provider. Timers, notes and memory stay on this computer.</p>'),
    ("creativity", True,
     "temperature: 0.7, accent: 'gold',",
     "temperature: 0.3, accent: 'gold',"),
    ("settings panel", True,
     "document.querySelectorAll('[data-for]').forEach((d) => "
     "(d.hidden = d.dataset.for !== s.backend));",
     "document.querySelectorAll('[data-for]').forEach((d) => "
     "(d.hidden = d.dataset.for !== (s.backend === 'hosted' ? 'ollama' : s.backend)));\n"
     "$('recheckBtn').hidden = s.backend === 'hosted';"),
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
    for name, required, old, new in CHANGES:
        if eol != "\n":
            new = new.replace("\n", eol)
        if new in text:
            done.append((name, "already"))
            continue
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new)
            done.append((name, "changed"))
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
