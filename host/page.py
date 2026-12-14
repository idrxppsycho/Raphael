"""
The one page the gateway shows.

It is kept apart from the routing in app.py so the server file stays about
requests, and the look of the page stays in one place.

The look follows the Raphael app: the same gold, the same dark glass, the same
serif letterspacing, and an orb lit from inside.
"""

import html
import time

STATUS_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#03070d">
<title>Raphael &middot; online</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.35' cy='.3'%3E%3Cstop offset='0' stop-color='white'/%3E%3Cstop offset='.45' stop-color='%23f0c860'/%3E%3Cstop offset='1' stop-color='%23d98a1f'/%3E%3C/radialGradient%3E%3C/defs%3E%3Ccircle cx='16' cy='16' r='14' fill='url(%23g)'/%3E%3C/svg%3E">
<style>
:root{
  --a:#f0c860; --b:#d98a1f; --ink:#03070d;
  --glass:rgba(6,20,22,.82); --line:rgba(240,200,96,.30);
  --text:#f8f0dc; --dim:#a9b9b0;
  --disp:"Optima","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;
}
*{box-sizing:border-box}
html,body{min-height:100%}
body{
  margin:0; background:var(--ink); color:var(--text);
  font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  display:grid; grid-template-columns:minmax(0,1fr); place-items:center;
  padding:44px 20px; overflow-x:hidden;
}
body::after{
  content:""; position:fixed; inset:0; z-index:0; pointer-events:none;
  background:radial-gradient(ellipse at 50% 36%,transparent 36%,rgba(0,0,0,.74) 100%);
}
#aura{position:fixed; inset:0; width:100%; height:100%; z-index:0; pointer-events:none}

.hud{
  position:fixed; top:50%; z-index:1; writing-mode:vertical-rl;
  font:10.5px/1 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  letter-spacing:.34em; color:rgba(120,235,215,.42); white-space:nowrap;
  pointer-events:none; text-shadow:0 0 10px rgba(60,200,180,.45);
}
.hud.l{left:8px; transform:translateY(-50%) rotate(180deg)}
.hud.r{right:8px; transform:translateY(-50%)}
@media(max-width:840px){.hud{display:none}}

main{position:relative; z-index:2; width:min(560px,100%); min-width:0; text-align:center}

/* ---- the orb: lit from inside, the same gold as the app ---- */
.orb{position:relative; width:118px; height:118px; margin:0 auto 22px}
.orb .core{
  position:absolute; inset:15px; border-radius:50%;
  background:
    radial-gradient(circle at 34% 28%,
      #fffdf2 0%, #fff0b4 12%, var(--a) 40%, var(--b) 70%, #6d3b05 100%);
  box-shadow:
    inset 0 -7px 20px rgba(120,60,0,.55),
    inset 0 9px 18px rgba(255,255,255,.5),
    0 0 34px rgba(240,200,96,.55),
    0 0 92px rgba(217,138,31,.32),
    0 0 170px rgba(240,200,96,.16);
  animation:breathe 6.5s ease-in-out infinite;
}
.orb .core::after{
  content:""; position:absolute; left:17%; top:13%; width:47%; height:35%;
  border-radius:50%; filter:blur(3px);
  background:radial-gradient(circle,rgba(255,255,255,.9),transparent 70%);
}
.orb .ring{position:absolute; inset:0; border-radius:50%; border:1px solid var(--line); box-shadow:inset 0 0 24px rgba(240,200,96,.16)}
.orb .ring.two{inset:-13px; border-color:rgba(240,200,96,.13); animation:halo 9s ease-in-out infinite}
@keyframes breathe{0%,100%{transform:scale(1); filter:brightness(1)}50%{transform:scale(1.035); filter:brightness(1.08)}}
@keyframes halo{0%,100%{transform:scale(1); opacity:.9}50%{transform:scale(1.045); opacity:.55}}

h1{
  margin:0; font:600 clamp(24px,4.2vw,36px)/1.15 var(--disp);
  letter-spacing:.2em; word-spacing:-.06em; text-transform:uppercase;
  background:linear-gradient(180deg,#fff7d8,var(--a) 48%,var(--b));
  -webkit-background-clip:text; background-clip:text; color:transparent;
  filter:drop-shadow(0 0 28px rgba(240,200,96,.34));
}
.lede{margin:11px auto 0; max-width:470px; color:var(--dim); font-size:14.5px}
.lede b{color:var(--text); font-weight:500}

.pill{
  display:inline-flex; align-items:center; gap:9px; margin-top:16px;
  border:1px solid var(--a); border-radius:99px; padding:5px 15px;
  font-size:12px; letter-spacing:.14em; text-transform:uppercase; color:var(--a);
  background:var(--glass); box-shadow:0 0 22px rgba(240,200,96,.16);
}
.pill .dot{width:7px; height:7px; border-radius:50%; background:var(--a); box-shadow:0 0 10px var(--a); animation:blink 1.8s ease-in-out infinite}
.pill.bad{border-color:#ff6a7f; color:#ffb6c0; box-shadow:0 0 22px rgba(255,106,127,.18)}
.pill.bad .dot{background:#ff6a7f; box-shadow:0 0 10px #ff6a7f}
@keyframes blink{50%{opacity:.32}}

.panel{
  margin:24px 0 0; text-align:left; border-radius:16px; padding:2px 18px;
  background:var(--glass); border:1px solid var(--line);
  box-shadow:inset 0 0 26px rgba(240,200,96,.06), 0 18px 50px rgba(0,0,0,.45);
  backdrop-filter:blur(10px);
}
.row{display:flex; justify-content:space-between; align-items:baseline; gap:18px; padding:10px 0; border-bottom:1px solid rgba(240,200,96,.12); font-size:13.5px}
.row:last-child{border-bottom:0}
.row span{flex:0 0 auto; color:var(--dim); font-size:10.5px; letter-spacing:.17em; text-transform:uppercase; white-space:nowrap}
.row b{flex:1 1 auto; min-width:0; font-weight:500; text-align:right; overflow-wrap:anywhere}
.ok{color:var(--a)}
.warn{color:#ffb6c0}

.addr{margin-top:18px; text-align:left}
.addr .lbl{display:block; margin-bottom:8px; color:var(--dim); font-size:10.5px; letter-spacing:.17em; text-transform:uppercase}
.addr .box{display:flex; align-items:center; gap:8px; padding:8px 8px 8px 15px; border-radius:12px; background:#ffffff0a; border:1px solid var(--line)}
.addr code{flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; color:var(--text)}
.addr button{
  flex:none; border:0; border-radius:9px; padding:7px 15px; cursor:pointer;
  background:linear-gradient(135deg,var(--a),var(--b)); color:#1c1000;
  font-family:inherit; font-size:13px; font-weight:600; line-height:1.5; letter-spacing:.04em;
  box-shadow:0 0 18px rgba(240,200,96,.32);
}
.addr button:hover{filter:brightness(1.07)}
.addr button:active{transform:translateY(1px)}
.addr .hint{margin:8px 0 0; color:var(--dim); font-size:12px}

footer{margin-top:20px; color:#6f847d; font-size:11px; letter-spacing:.22em; text-transform:uppercase}

@media(prefers-reduced-motion:reduce){
  .orb .core,.orb .ring.two,.pill .dot{animation:none}
}
/* Short windows: keep everything on one screen. */
@media(max-height:880px){
  body{padding:20px 18px}
  .orb{width:86px; height:86px; margin-bottom:12px}
  .orb .core{inset:11px}
  .orb .ring.two{inset:-9px}
  h1{font-size:clamp(22px,4vw,30px)}
  .lede{font-size:13px; margin-top:7px}
  .pill{margin-top:12px; padding:4px 13px}
  .panel{margin-top:16px; padding:0 16px}
  .row{padding:6px 0}
  .addr{margin-top:12px}
  footer{display:none}
}
/* Very narrow phones: let the long model name shrink. */
@media(max-width:360px){
  .row{gap:12px}
  .row b{font-size:13px}
  .addr .box{padding-left:12px}
  .addr button{padding:7px 11px}
}
</style>
</head>
<body>
<canvas id="aura" aria-hidden="true"></canvas>
<div class="hud l" aria-hidden="true">RAPHAEL &middot; MODEL GATEWAY</div>
<div class="hud r" aria-hidden="true"><span id="hudState">ONLINE</span> &middot; __VERSION__</div>

<main>
  <div class="orb" aria-hidden="true">
    <div class="ring two"></div><div class="ring"></div><div class="core"></div>
  </div>

  <h1>Raphael is online</h1>
  <p class="lede">Your assistant's mind lives here now. <b>No Ollama. No downloads.</b></p>
  <div class="pill" id="status" aria-live="polite"><span class="dot"></span>Checking</div>

  <section class="panel">
    <div class="row"><span>Thinking with</span><b>__MODEL__</b></div>
    <div class="row"><span>Free backups</span><b>__BACKUPS__</b></div>
    <div class="row"><span>App asks for</span><b>__ADVERTISE__</b></div>
    <div class="row"><span>Provider</span><b>__PROVIDER__</b></div>
    <div class="row"><span>AI key</span><b class="__KEYCLASS__">__KEY__</b></div>
    <div class="row"><span>Round trip</span><b id="rtt">&mdash;</b></div>
    <div class="row"><span>Awake for</span><b>__UPTIME__</b></div>
  </section>

  <div class="addr">
    <span class="lbl">Paste this in the app</span>
    <div class="box">
      <code id="url">__HOST__</code>
      <button id="copy" type="button" aria-label="Copy the address">Copy</button>
    </div>
    <p class="hint">Settings &rarr; model server address. If you set a secret path, add it.
      Keep the address to yourself: it works as the password.</p>
  </div>

  <footer>Raphael &middot; your assistant, hosted</footer>
</main>

<script>
/* A slow aura behind the page: drifting gold motes and one breathing glow.
   It stops on its own for people who ask for less motion. */
(function () {
  var cv = document.getElementById('aura');
  if (!cv) return;
  var ctx = cv.getContext('2d');
  var quiet = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var W = 0, H = 0, motes = [], t = 0;

  function spawn(anywhere) {
    return {
      x: Math.random() * W,
      y: anywhere ? Math.random() * H : H + 12,
      r: 0.6 + Math.random() * 1.7,
      s: 0.10 + Math.random() * 0.30,
      a: 0.05 + Math.random() * 0.20,
      ph: Math.random() * Math.PI * 2
    };
  }

  function resize() {
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    W = cv.clientWidth; H = cv.clientHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.max(24, Math.min(64, Math.round(W * H / 26000)));
    motes = [];
    for (var i = 0; i < n; i++) motes.push(spawn(true));
  }

  function frame(now) {
    t = now / 1000;
    ctx.clearRect(0, 0, W, H);

    var cx = W / 2, cy = Math.min(H * 0.32, 210);
    var breathe = 1 + Math.sin(t * 0.55) * 0.05;
    var glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.55 * breathe);
    glow.addColorStop(0, 'rgba(240,200,96,.13)');
    glow.addColorStop(0.42, 'rgba(217,138,31,.05)');
    glow.addColorStop(1, 'rgba(3,7,13,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, W, H);

    for (var i = 0; i < motes.length; i++) {
      var m = motes[i];
      if (!quiet) {
        m.y -= m.s;
        m.x += Math.sin(t * 0.5 + m.ph) * 0.12;
        if (m.y < -12) motes[i] = m = spawn(false);
      }
      var tw = 0.55 + 0.45 * Math.sin(t * 1.1 + m.ph);
      ctx.beginPath();
      ctx.fillStyle = 'rgba(240,200,96,' + (m.a * tw).toFixed(3) + ')';
      ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2);
      ctx.fill();
    }
    if (!quiet) requestAnimationFrame(frame);
  }

  window.addEventListener('resize', function () { resize(); if (quiet) frame(0); });
  resize();
  requestAnimationFrame(frame);
})();

/* Say hello to the server and time the answer. */
(function () {
  var pill = document.getElementById('status');
  var rtt = document.getElementById('rtt');
  var hud = document.getElementById('hudState');
  if (!pill) return;
  var start = performance.now();
  fetch('__API__', { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function () {
      var ms = Math.round(performance.now() - start);
      pill.innerHTML = '<span class="dot"></span>Online';
      if (rtt) rtt.textContent = ms + ' ms';
    })
    .catch(function () {
      pill.className = 'pill bad';
      pill.innerHTML = '<span class="dot"></span>Not answering';
      if (hud) hud.textContent = 'NO ANSWER';
      if (rtt) { rtt.textContent = 'no answer'; rtt.className = 'warn'; }
    });
})();

/* One click puts the address on the clipboard. */
(function () {
  var btn = document.getElementById('copy');
  var code = document.getElementById('url');
  if (!btn || !code) return;
  btn.addEventListener('click', function () {
    var text = code.textContent.trim();
    var done = function () {
      var old = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(function () { btn.textContent = old; }, 1400);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else {
      fallback();
    }
    function fallback() {
      var range = document.createRange();
      range.selectNode(code);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      try { document.execCommand('copy'); } catch (e) {}
      done();
    }
  });
})();
</script>
</body>
</html>
"""


def human_time(seconds):
    """Turn seconds into words a person reads quickly."""
    s = int(max(0, seconds))
    if s < 60:
        return "%d second%s" % (s, "" if s == 1 else "s")
    minutes = s // 60
    if minutes < 60:
        return "%d minute%s" % (minutes, "" if minutes == 1 else "s")
    hours = minutes // 60
    if hours < 24:
        return "%d hour%s %d min" % (hours, "" if hours == 1 else "s", minutes % 60)
    days = hours // 24
    return "%d day%s %d hr" % (days, "" if days == 1 else "s", hours % 24)


def render(model, advertise, provider, key_set, uptime, url, api, version, backups="none"):
    """Fill the page with this server's facts. Every value is escaped."""
    e = html.escape
    return (
        STATUS_PAGE
        .replace("__API__", e(str(api)))
        .replace("__MODEL__", e(str(model)))
        .replace("__BACKUPS__", e(str(backups)))
        .replace("__ADVERTISE__", e(str(advertise)))
        .replace("__PROVIDER__", e(str(provider)))
        .replace("__KEY__", "set" if key_set else "missing")
        .replace("__KEYCLASS__", "ok" if key_set else "warn")
        .replace("__UPTIME__", e(human_time(uptime)))
        .replace("__HOST__", e(str(url)))
        .replace("__VERSION__", e(str(version)))
    )
