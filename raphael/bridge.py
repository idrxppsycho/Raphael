"""Small, careful bridge to macOS and Windows desktop features."""

import os
import platform
import re
import shutil
import socket
import subprocess
import time
import urllib.parse
import webbrowser
from pathlib import Path

SYSTEM = platform.system()
IS_MAC = SYSTEM == "Darwin"
IS_WIN = SYSTEM == "Windows"

APP_ALIASES = {
    "chrome": (["Google Chrome"], ["chrome.exe"]),
    "google chrome": (["Google Chrome"], ["chrome.exe"]),
    "safari": (["Safari"], []),
    "firefox": (["Firefox"], ["firefox.exe"]),
    "edge": (["Microsoft Edge"], ["msedge.exe"]),
    "microsoft edge": (["Microsoft Edge"], ["msedge.exe"]),
    "notes": (["Notes"], ["notepad.exe"]),
    "notepad": (["Notes"], ["notepad.exe"]),
    "calendar": (["Calendar"], ["outlookcal.exe"]),
    "mail": (["Mail"], ["outlook.exe"]),
    "messages": (["Messages"], []),
    "slack": (["Slack"], ["slack.exe"]),
    "discord": (["Discord"], ["discord.exe"]),
    "spotify": (["Spotify"], ["spotify.exe"]),
    "music": (["Music"], ["spotify.exe"]),
    "terminal": (["Terminal"], ["wt.exe", "cmd.exe"]),
    "calculator": (["Calculator"], ["calc.exe"]),
    "settings": (["System Settings", "System Preferences"], ["ms-settings:"]),
    "system settings": (["System Settings", "System Preferences"], ["ms-settings:"]),
    "finder": (["Finder"], ["explorer.exe"]),
    "explorer": (["Finder"], ["explorer.exe"]),
    "file explorer": (["Finder"], ["explorer.exe"]),
    "word": (["Microsoft Word"], ["winword.exe"]),
    "excel": (["Microsoft Excel"], ["excel.exe"]),
    "powerpoint": (["Microsoft PowerPoint"], ["powerpnt.exe"]),
    "vscode": (["Visual Studio Code"], ["code.cmd", "code.exe"]),
    "visual studio code": (["Visual Studio Code"], ["code.cmd", "code.exe"]),
    "preview": (["Preview"], []),
    "photos": (["Photos"], ["explorer.exe"]),
    "camera": (["Photo Booth"], []),
    "steam": (["Steam"], ["steam.exe"]),
    "obsidian": (["Obsidian"], ["obsidian.exe"]),
    "notion": (["Notion"], ["notion.exe"]),
    "facetime": (["FaceTime"], []),
    "zoom": (["zoom.us"], ["zoom.exe"]),
}


def _run(cmd, timeout=8, input_text=None):
    kwargs = {"capture_output": True, "text": True, "timeout": timeout}
    if IS_WIN:
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        p = subprocess.run(cmd, input=input_text, **kwargs)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except FileNotFoundError:
        return 127, "", "command not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timed out"
    except Exception as e:
        return 1, "", str(e)


def _ps(script, timeout=10):
    return _run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=timeout)


def _clean_app_name(name):
    return re.sub(r"\s+", " ", str(name or "").strip())[:80]


def open_app(name):
    name = _clean_app_name(name)
    if not name:
        return False, "Which app should I open?"
    key = name.lower().replace(".app", "")
    aliases = APP_ALIASES.get(key)
    if IS_MAC:
        targets = (aliases[0] if aliases else []) + [name]
        for target in targets:
            code, _, err = _run(["open", "-a", target], timeout=10)
            if code == 0:
                return True, "Opened %s." % target
        if Path(name).expanduser().exists():
            code, _, _ = _run(["open", str(Path(name).expanduser())], timeout=10)
            if code == 0:
                return True, "Opened %s." % name
        return False, "I couldn't find an app called %s." % name
    if IS_WIN:
        targets = (aliases[1] if aliases else []) + [name]
        pretty = aliases[0][0] if aliases else name
        tried = set()
        for target in targets:
            if not target or target in tried:
                continue
            tried.add(target)
            if target.startswith("ms-settings:"):
                try:
                    os.startfile(target)
                    return True, "Opened Settings."
                except OSError:
                    continue
            exe = target if target.lower().endswith((".exe", ".cmd")) else target + ".exe"
            script = "Start-Process -FilePath '%s' -ErrorAction Stop" % exe.replace("'", "''")
            code, _, _ = _ps(script, timeout=10)
            if code == 0:
                return True, "Opened %s." % pretty
        try:
            os.startfile(name)
            return True, "Opened %s." % name
        except OSError:
            return False, "I couldn't find an app called %s." % name
    if shutil.which(key):
        subprocess.Popen([key], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, "Opened %s." % name
    return False, "Opening apps is only wired up on macOS and Windows."


def close_app(name):
    name = _clean_app_name(name)
    if not name:
        return False, "Which app should I close?"
    key = name.lower().replace(".app", "")
    aliases = APP_ALIASES.get(key)
    if IS_MAC:
        targets = (aliases[0] if aliases else []) + [name]
        for target in targets:
            script = 'tell application "%s" to quit' % target.replace('"', '\\"')
            code, _, err = _run(["osascript", "-e", script], timeout=8)
            if code == 0:
                return True, "Closed %s." % target
        return False, "I couldn't close %s. It may not be open." % name
    if IS_WIN:
        exes = (aliases[1] if aliases else []) + [name if name.lower().endswith(".exe") else name + ".exe"]
        for exe in exes:
            if not exe or exe.startswith("ms-"):
                continue
            code, out, err = _run(["taskkill", "/IM", exe, "/F"], timeout=8)
            if code == 0:
                return True, "Closed %s." % name
        return False, "I couldn't close %s. It may not be open." % name
    code, _, _ = _run(["pkill", "-i", key], timeout=6)
    return (True, "Closed %s." % name) if code == 0 else (False, "I couldn't close %s." % name)


def open_url(url):
    raw = str(url or "").strip()
    if not raw:
        return False, "Which site should I open?"
    if not re.match(r"^[a-z][a-z0-9+.-]*://", raw, re.I):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "I can only open web links."
    if not parsed.netloc:
        return False, "That link doesn't look complete."
    try:
        if IS_MAC:
            code, _, _ = _run(["open", raw], timeout=8)
            if code != 0:
                raise OSError("open failed")
        elif IS_WIN:
            os.startfile(raw)
        else:
            if not webbrowser.open(raw):
                raise OSError("no browser")
        return True, "Opened %s." % parsed.netloc
    except Exception:
        return False, "I couldn't open that link."


def _send_keys_windows(keys):
    taps = "; ".join("[R.K]::keybd_event(%d,0,0,[UIntPtr]::Zero); [R.K]::keybd_event(%d,0,2,[UIntPtr]::Zero)" % (k, k) for k in keys)
    script = ("Add-Type -Namespace R -Name K -MemberDefinition '[DllImport(\"user32.dll\")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);'; " + taps)
    return _ps(script, timeout=8)[0] == 0


def _mac_key(code):
    return _run(["osascript", "-e", "tell application \"System Events\" to key code %d" % code], timeout=6)[0] == 0


def _app_running_mac(names):
    for app in names:
        code, out, _ = _run(["osascript", "-e", 'application "%s" is running' % app], timeout=5)
        if code == 0 and out.strip().lower() == "true":
            return app
    return None


def set_volume(action="", value=None):
    action = str(action or "").lower().strip()
    if IS_MAC:
        if action in ("mute", "unmute", "toggle"):
            if action == "mute":
                _run(["osascript", "-e", "set volume output muted true"], timeout=5)
                return True, "Muted."
            if action == "unmute":
                _run(["osascript", "-e", "set volume output muted false"], timeout=5)
                return True, "Unmuted."
            _, out, _ = _run(["osascript", "-e", "output muted of (get volume settings)"], timeout=5)
            new = "false" if out.strip() == "true" else "true"
            _run(["osascript", "-e", "set volume output muted %s" % new], timeout=5)
            return True, "Muted." if new == "true" else "Unmuted."
        if action in ("up", "down"):
            _, out, _ = _run(["osascript", "-e", "output volume of (get volume settings)"], timeout=5)
            try:
                cur = int(float(out.strip()))
            except ValueError:
                cur = 50
            new = max(0, min(100, cur + (10 if action == "up" else -10)))
            _run(["osascript", "-e", "set volume output volume %d" % new], timeout=5)
            return True, "Volume %d%%." % new
        if action == "set":
            try:
                level = max(0, min(100, int(float(value))))
            except (TypeError, ValueError):
                return False, "Give me a volume between 0 and 100."
            _run(["osascript", "-e", "set volume output volume %d" % level], timeout=5)
            _run(["osascript", "-e", "set volume output muted false"], timeout=5)
            return True, "Volume %d%%." % level
        return False, "I can raise, lower, mute or set the volume."
    if IS_WIN:
        if action == "mute":
            _send_keys_windows([0xAD])
            return True, "Muted."
        if action in ("unmute", "toggle"):
            _send_keys_windows([0xAD])
            return True, "Toggled mute."
        if action in ("up", "down"):
            _send_keys_windows([0xAF if action == "up" else 0xAE] * 4)
            return True, "Turned the volume %s." % action
        if action == "set":
            try:
                level = max(0, min(100, int(float(value))))
            except (TypeError, ValueError):
                return False, "Give me a volume between 0 and 100."
            steps = max(1, int(round(abs(level - 50) / 2)))
            _send_keys_windows([0xAF if level > 50 else 0xAE] * steps)
            return True, "Adjusted the volume toward %d%%." % level
        return False, "I can raise, lower, mute or set the volume."
    return False, "Volume control is only wired up on macOS and Windows."


def media(action="playpause"):
    action = str(action or "playpause").lower().strip()
    action = {"pause": "playpause", "play": "playpause", "next": "next", "previous": "previous", "prev": "previous"}.get(action, action)
    if action not in ("playpause", "next", "previous", "stop"):
        return False, "I can play, pause, skip or go back."
    if IS_MAC:
        running = _app_running_mac(["Spotify", "Music"])
        if running:
            verb = {"playpause": "playpause", "next": "next track", "previous": "previous track", "stop": "pause"}[action]
            code, _, _ = _run(["osascript", "-e", 'tell application "%s" to %s' % (running, verb)], timeout=6)
            if code == 0:
                return True, {"playpause": "Toggled playback.", "next": "Next track.", "previous": "Previous track.", "stop": "Paused."}[action]
        codes = {"playpause": 16, "next": 17, "previous": 18, "stop": 16}
        if _mac_key(codes[action]):
            return True, "Done."
        return False, "I couldn't reach the media controls. Check Accessibility permissions for Raphael."
    if IS_WIN:
        keys = {"playpause": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}
        if _send_keys_windows([keys[action]]):
            return True, "Done."
        return False, "I couldn't reach the media controls."
    return False, "Media controls are only wired up on macOS and Windows."


def clipboard_read():
    if IS_MAC:
        code, out, _ = _run(["pbpaste"], timeout=5)
    elif IS_WIN:
        code, out, _ = _ps("Get-Clipboard -Raw", timeout=6)
    else:
        if shutil.which("xclip"):
            code, out, _ = _run(["xclip", "-selection", "clipboard", "-o"], timeout=5)
        elif shutil.which("xsel"):
            code, out, _ = _run(["xsel", "-b", "-o"], timeout=5)
        else:
            return False, "Clipboard access isn't available here.", ""
    if code != 0:
        return False, "The clipboard is empty or unavailable.", ""
    return True, "Read the clipboard.", out[:20000]


def clipboard_write(text):
    text = str(text or "")
    if IS_MAC:
        code, _, _ = _run(["pbcopy"], timeout=5, input_text=text)
    elif IS_WIN:
        encoded = text.replace("'", "''")
        code, _, _ = _ps("Set-Clipboard -Value '%s'" % encoded[:10000], timeout=6)
    elif shutil.which("xclip"):
        code, _, _ = _run(["xclip", "-selection", "clipboard"], timeout=5, input_text=text)
    else:
        return False, "Clipboard access isn't available here."
    return (True, "Copied to the clipboard.") if code == 0 else (False, "I couldn't write to the clipboard.")


def screenshot(path=None):
    if not path:
        desktop = Path.home() / "Desktop"
        folder = desktop if desktop.is_dir() else Path.home()
        path = str(folder / ("Raphael-%s.png" % time.strftime("%Y-%m-%d-%H%M%S")))
    if IS_MAC:
        code, _, err = _run(["screencapture", "-x", path], timeout=12)
        if code != 0:
            return False, "The screenshot didn't work (%s)." % (err or "screen recording permission may be needed"), ""
    elif IS_WIN:
        script = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; " +
                  "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; " +
                  "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; " +
                  "$g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); " +
                  "$bmp.Save('%s');" % path.replace("'", "''"))
        code, _, err = _ps(script, timeout=15)
        if code != 0:
            return False, "The screenshot didn't work.", ""
    elif shutil.which("gnome-screenshot"):
        code, _, err = _run(["gnome-screenshot", "-f", path], timeout=10)
        if code != 0:
            return False, "The screenshot didn't work.", ""
    else:
        return False, "Screenshots are only wired up on macOS and Windows.", ""
    return True, "Screenshot saved to %s." % path, path


def _disk_str(used, total):
    def gb(n):
        return "%.1f GB" % (n / (1024.0 ** 3))
    pct = int(round(100.0 * used / total)) if total else 0
    return "%s free of %s (%d%% used)" % (gb(total - used), gb(total), pct)


def _mac_battery():
    code, out, _ = _run(["pmset", "-g", "batt"], timeout=5)
    if code != 0:
        return "No battery info"
    m = re.search(r"(\d+)%", out)
    if not m:
        return "Plugged in" if "AC Power" in out else "No battery info"
    state = "charging" if "charging" in out.lower() and "discharging" not in out.lower() else ("on battery" if "discharging" in out.lower() else "plugged in")
    return "%s%% (%s)" % (m.group(1), state)


def _win_battery():
    code, out, _ = _ps("(Get-CimInstance Win32_Battery | Select-Object -First 1).EstimatedChargeRemaining", timeout=8)
    m = re.search(r"(\d+)", out)
    return "%s%%" % m.group(1) if (code == 0 and m) else "No battery info"


def system_info():
    cpu = platform.processor() or platform.machine() or "Unknown"
    mem_total = mem_free = None
    win_battery_value = None
    try:
        if IS_WIN:
            script = ("$o=Get-CimInstance Win32_OperatingSystem; "
                      "$c=Get-CimInstance Win32_Processor | Select-Object -First 1; "
                      "$b=Get-CimInstance Win32_Battery | Select-Object -First 1; "
                      "Write-Output $c.Name; Write-Output (\"{0} {1}\" -f $o.TotalVisibleMemorySize,$o.FreePhysicalMemory); "
                      "Write-Output $b.EstimatedChargeRemaining")
            code, out, _ = _ps(script, timeout=8)
            lines = [line.strip() for line in out.splitlines()]
            if code == 0 and len(lines) >= 1 and lines[0]:
                cpu = lines[0]
            if code == 0 and len(lines) >= 2:
                parts = lines[1].split()
                if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
                    mem_total, mem_free = int(parts[0]) * 1024, int(parts[1]) * 1024
            if code == 0 and len(lines) >= 3 and lines[2].isdigit():
                win_battery_value = "%s%%" % lines[2]
        elif IS_MAC:
            code, out, _ = _run(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=5)
            if code == 0 and out:
                cpu = out
            code, out, _ = _run(["sysctl", "-n", "hw.memsize"], timeout=5)
            if code == 0 and out.isdigit():
                mem_total = int(out)
                code, vm, _ = _run(["vm_stat"], timeout=5)
                if code == 0:
                    page = 4096
                    m = re.search(r"page size of (\d+)", vm)
                    if m:
                        page = int(m.group(1))
                    free = sum(int(x) for x in re.findall(r"Pages (?:free|inactive):\s+(\d+)", vm))
                    mem_free = free * page
        else:
            mem_total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
            mem_free = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_AVPHYS_PAGES")
            with open("/proc/cpuinfo", "r") as f:
                for line in f:
                    if line.lower().startswith("model name"):
                        cpu = line.split(":", 1)[1].strip()
                        break
    except Exception:
        pass
    if mem_total and mem_free is not None:
        mem_str = "%.1f GB total, %.1f GB free" % (mem_total / (1024.0 ** 3), mem_free / (1024.0 ** 3))
    elif mem_total:
        mem_str = "%.1f GB total" % (mem_total / (1024.0 ** 3))
    else:
        mem_str = "Unknown"
    try:
        usage = shutil.disk_usage(str(Path.home()))
        disk = _disk_str(usage.used, usage.total)
    except OSError:
        disk = "Unknown"
    if IS_MAC:
        battery = _mac_battery()
    elif IS_WIN:
        battery = win_battery_value or _win_battery()
    else:
        battery = "No battery info"
        for p in ("/sys/class/power_supply/BAT0/capacity", "/sys/class/power_supply/BAT1/capacity"):
            if Path(p).exists():
                try:
                    battery = Path(p).read_text().strip() + "%"
                except OSError:
                    pass
                break
    label = "macOS" if IS_MAC else ("Windows" if IS_WIN else platform.system() or "Linux")
    return {"ok": True, "platform": "%s %s" % (label, platform.release()), "cpu": cpu.strip(),
            "memory": mem_str, "battery": battery, "disk": disk, "hostname": socket.gethostname()}


def disk_space(path=None):
    target = Path(str(path or "~")).expanduser()
    if not target.exists():
        target = Path.home()
    try:
        u = shutil.disk_usage(str(target))
    except OSError:
        return False, "I couldn't read disk space for that path."
    return True, "%s: %s free of %s (%d%% used)." % (target, "%.1f GB" % ((u.total - u.used) / (1024.0 ** 3)),
                                                     "%.1f GB" % (u.total / (1024.0 ** 3)), int(round(100.0 * u.used / u.total)))


def find_files(query, folder=None, limit=15):
    query = str(query or "").strip().lower()
    if not query:
        return False, "What file name should I look for?", []
    roots = []
    if folder:
        root = Path(str(folder)).expanduser()
        if root.exists():
            roots = [root]
    if not roots:
        home = Path.home()
        for sub in ("Desktop", "Documents", "Downloads"):
            p = home / sub
            if p.is_dir():
                roots.append(p)
        if not roots:
            roots = [home]
    skip = {"node_modules", ".git", ".venv", "venv", "__pycache__", "Library", "AppData", "$RECYCLE.BIN", "System Volume Information"}
    hits = []
    deadline = time.time() + 2.5
    for root in roots:
        if time.time() > deadline or len(hits) >= limit:
            break
        for dirpath, dirnames, filenames in os.walk(str(root)):
            if time.time() > deadline or len(hits) >= limit:
                break
            depth = dirpath[len(str(root)):].count(os.sep)
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in skip and depth < 5]
            for name in filenames:
                if query in name.lower():
                    hits.append(os.path.join(dirpath, name))
                    if len(hits) >= limit:
                        break
    if not hits:
        return False, "I didn't find any files matching \"%s\" in Desktop, Documents or Downloads." % query, []
    return True, "Found %d file%s." % (len(hits), "" if len(hits) == 1 else "s"), hits


def power(action):
    action = str(action or "").lower().strip()
    if action not in ("sleep", "lock", "restart", "shutdown"):
        return False, "I can sleep, lock, restart or shut down."
    if IS_MAC:
        if action == "sleep":
            code, _, err = _run(["pmset", "sleepnow"], timeout=6)
            return (code == 0), "Going to sleep." if code == 0 else ("Couldn't sleep: %s" % err)
        if action == "lock":
            code, _, err = _run(["osascript", "-e", 'tell application "System Events" to keystroke "q" using {control down, command down}'], timeout=6)
            if code != 0:
                _run(["pmset", "displaysleepnow"], timeout=6)
            return True, "Locked the screen."
        verb = "restart" if action == "restart" else "shut down"
        code, _, err = _run(["osascript", "-e", 'tell application "System Events" to %s' % verb], timeout=6)
        return (code == 0), ("Your Mac is %s." % ("restarting" if action == "restart" else "shutting down")) if code == 0 else ("Couldn't %s: %s" % (verb, err))
    if IS_WIN:
        if action == "sleep":
            code, _, err = _run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], timeout=6)
            return (code == 0), "Going to sleep." if code == 0 else "Couldn't sleep."
        if action == "lock":
            code, _, _ = _run(["rundll32.exe", "user32.dll,LockWorkStation"], timeout=6)
            return (code == 0), "Locked the screen."
        flag = "/r" if action == "restart" else "/s"
        code, _, err = _run(["shutdown", flag, "/t", "30"], timeout=6)
        return (code == 0), ("Your PC will %s in 30 seconds. Run 'shutdown /a' to cancel." % ("restart" if action == "restart" else "shut down")) if code == 0 else ("Couldn't %s: %s" % (action, err))
    return False, "Power controls are only wired up on macOS and Windows."
