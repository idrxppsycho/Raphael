"""Status page for the raphLLM gateway."""

import html

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#06080f">
<title>raphLLM is awake &middot; Raphael 2.1</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.36' cy='.3'%3E%3Cstop offset='0' stop-color='%23fff7e0'/%3E%3Cstop offset='.35' stop-color='%23ff6b6b'/%3E%3Cstop offset='.72' stop-color='%23b7243d'/%3E%3Cstop offset='1' stop-color='%235c0d20'/%3E%3C/radialGradient%3E%3C/defs%3E%3Crect width='64' height='64' rx='16' fill='%2306080f'/%3E%3Ccircle cx='32' cy='32' r='21' fill='url(%23g)'/%3E%3Ccircle cx='32' cy='32' r='26' fill='none' stroke='%23f3c969' stroke-opacity='.5'/%3E%3C/svg%3E">
<style>
:root{
  --ink:#05070d; --ink2:#0a0d18;
  --panel:rgba(15,19,32,.74); --glass:rgba(17,21,36,.56);
  --line:rgba(243,201,105,.17); --line2:rgba(255,107,107,.2);
  --text:#f8f1e3; --dim:#a8a6b3; --faint:#74758a;
  --gold:#f3c969; --ember:#ff6b6b; --crimson:#d83a52; --green:#7fe0b0;
  --disp:"Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --shadow:0 28px 80px rgba(0,0,0,.5);
}
@media(prefers-color-scheme:light){
  :root{
    --ink:#f7f1e6; --ink2:#fffaf1;
    --panel:rgba(255,252,246,.86); --glass:rgba(255,252,246,.7);
    --line:rgba(126,72,30,.18); --line2:rgba(176,52,68,.2);
    --text:#251b15; --dim:#6d6058; --faint:#93877d;
    --gold:#9b5620; --ember:#b63245; --crimson:#8d2336; --green:#1e7a55;
    --shadow:0 22px 58px rgba(90,66,40,.14);
  }
}
*{box-sizing:border-box}
html,body{min-height:100%}
body{
  margin:0; overflow-x:hidden; color:var(--text); background:var(--ink);
  font:15px/1.6 var(--sans);
  display:flex; flex-direction:column; align-items:center;
  padding:44px 20px 30px; position:relative;
}
body::before{
  content:""; position:fixed; inset:0; z-index:-3;
  background:
    radial-gradient(ellipse 55% 42% at 50% 8%,rgba(216,58,82,.22),transparent 65%),
    radial-gradient(ellipse 40% 38% at 82% 28%,rgba(243,201,105,.08),transparent 70%),
    radial-gradient(ellipse 48% 50% at 16% 64%,rgba(94,62,160,.10),transparent 72%),
    linear-gradient(180deg,var(--ink) 0%,var(--ink2) 62%,var(--ink) 100%);
}
body::after{
  content:""; position:fixed; inset:0; z-index:-2; pointer-events:none; opacity:.5;
  background-image:
    linear-gradient(rgba(255,255,255,.02) 1px,transparent 1px),
    linear-gradient(90deg,rgba(255,255,255,.02) 1px,transparent 1px);
  background-size:64px 64px;
  mask-image:radial-gradient(ellipse 70% 58% at 50% 22%,#000 20%,transparent 78%);
  -webkit-mask-image:radial-gradient(ellipse 70% 58% at 50% 22%,#000 20%,transparent 78%);
}
.rail{
  position:fixed; top:50%; z-index:1; writing-mode:vertical-rl; pointer-events:none;
  font:10px/1 var(--mono); letter-spacing:.36em; color:var(--faint); opacity:.62;
}
.rail.l{left:10px; transform:translateY(-50%) rotate(180deg)}
.rail.r{right:10px; transform:translateY(-50%)}
@media(max-width:1040px){.rail{display:none}}
main{width:min(840px,100%); position:relative; z-index:2}

.hero{text-align:center; padding-top:4px}
.orb{width:124px; height:124px; margin:0 auto 22px; position:relative}
.orb .halo{
  position:absolute; inset:-28px; border-radius:50%;
  background:radial-gradient(circle,rgba(255,107,107,.28) 0%,rgba(216,58,82,.10) 42%,transparent 70%);
  filter:blur(8px); animation:breathe 7s ease-in-out infinite;
}
.orb .ring{position:absolute; inset:0; border-radius:50%; border:1px solid var(--line); box-shadow:inset 0 0 26px rgba(243,201,105,.08)}
.orb .ring.two{inset:-13px; border-style:dashed; border-color:var(--line2); opacity:.62; animation:spin 44s linear infinite}
.orb .ring.three{inset:-25px; border-color:rgba(243,201,105,.12); opacity:.5}
.orb .core{
  position:absolute; inset:18px; border-radius:50%;
  background:
    radial-gradient(circle at 36% 28%,#fff9e8 0%,#ffe3b0 9%,#ff8f83 24%,var(--ember) 40%,var(--crimson) 66%,#4b0c1c 100%);
  box-shadow:
    inset 0 -10px 24px rgba(45,0,12,.55),
    inset 0 8px 18px rgba(255,255,255,.34),
    0 0 30px rgba(255,107,107,.45),
    0 0 90px rgba(216,58,82,.28);
  animation:breathe 7s ease-in-out infinite;
}
.orb .core::after{
  content:""; position:absolute; left:18%; top:12%; width:44%; height:32%; border-radius:50%;
  background:radial-gradient(circle,rgba(255,255,255,.92),transparent 70%); filter:blur(3px);
}
.orb .spark{position:absolute; inset:-6px; border-radius:50%; border:1px solid transparent; border-top-color:var(--gold); border-right-color:rgba(243,201,105,.25); opacity:.6; animation:spin 18s linear infinite reverse}
@keyframes breathe{0%,100%{transform:scale(1); filter:brightness(1)}50%{transform:scale(1.035); filter:brightness(1.07)}}
@keyframes spin{to{transform:rotate(360deg)}}
.eyebrow{font:600 10px var(--mono); letter-spacing:.28em; text-transform:uppercase; color:var(--gold); opacity:.9}
h1{
  margin:10px 0 0; font:600 clamp(29px,4.8vw,44px)/1.08 var(--disp);
  letter-spacing:.035em; text-wrap:balance;
}
h1 em{font-style:normal; color:var(--gold)}
.lede{max-width:560px; margin:12px auto 0; color:var(--dim); font-size:14.5px}
.lede b{color:var(--text); font-weight:500}
.quota-note{max-width:560px; margin:9px auto 0; color:var(--faint); font-size:12px}
.pill{
  display:inline-flex; align-items:center; gap:9px; margin-top:18px;
  border:1px solid var(--line); border-radius:99px; padding:6px 15px;
  background:var(--glass); color:var(--gold);
  font:600 10.5px var(--mono); letter-spacing:.16em; text-transform:uppercase;
  box-shadow:0 0 22px rgba(243,201,105,.07);
}
.pill .dot{width:7px; height:7px; border-radius:50%; background:var(--green); box-shadow:0 0 12px var(--green); animation:pulse 2.2s ease-in-out infinite}
.pill.bad{border-color:var(--line2); color:var(--ember)}
.pill.bad .dot{background:var(--ember); box-shadow:0 0 12px var(--ember)}
@keyframes pulse{50%{opacity:.35}}

.grid{display:grid; grid-template-columns:1.05fr .95fr; gap:14px; margin-top:28px}
.card{
  border:1px solid var(--line); border-radius:20px; padding:20px 21px;
  background:linear-gradient(160deg,var(--panel),var(--glass));
  box-shadow:var(--shadow); backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);
}
.card h2{margin:5px 0 0; font:600 19px/1.25 var(--disp); letter-spacing:.02em}
.card p.sub{margin:7px 0 0; color:var(--dim); font-size:13.5px}
.identity{display:flex; gap:14px; align-items:center; margin-top:15px}
.mark{
  width:50px; height:50px; flex:none; border-radius:15px; display:grid; place-items:center;
  border:1px solid var(--line); background:radial-gradient(circle at 35% 28%,rgba(255,131,131,.95),rgba(150,25,52,.92) 62%,rgba(55,8,22,.95));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.28),0 0 26px rgba(216,58,82,.28);
  font:700 24px var(--disp); color:#fff5e2;
}
.identity b{display:block; font:600 17px var(--disp); letter-spacing:.02em}
.identity small{display:block; margin-top:2px; color:var(--dim); font-size:12.5px}
.chips{display:flex; flex-wrap:wrap; gap:7px; margin-top:15px}
.chip{font:600 10px var(--mono); letter-spacing:.09em; text-transform:uppercase; color:var(--dim); border:1px solid var(--line); border-radius:99px; padding:5px 9px; background:rgba(255,255,255,.025)}
.chip b{color:var(--gold); font-weight:600}

.facts{margin-top:14px; padding:6px 21px}
.row{display:flex; justify-content:space-between; align-items:baseline; gap:16px; padding:11px 0; border-bottom:1px solid var(--line); font-size:13.5px; min-width:0}
.row:last-child{border-bottom:0}
.row span{flex:0 0 auto; color:var(--faint); font:600 9.5px var(--mono); letter-spacing:.16em; text-transform:uppercase; white-space:nowrap}
.row b{flex:1 1 auto; min-width:0; font-weight:500; text-align:right; overflow-wrap:anywhere; font-family:var(--mono); font-size:12.5px; color:var(--text)}
.ok{color:var(--green)!important}.warn{color:var(--ember)!important}

.addr{margin-top:14px}
.addr .lbl{display:flex; justify-content:space-between; gap:10px; margin-bottom:8px; color:var(--faint); font:600 9.5px var(--mono); letter-spacing:.17em; text-transform:uppercase}
.addr .box{display:flex; align-items:center; gap:8px; padding:8px 8px 8px 15px; border-radius:14px; background:var(--panel); border:1px solid var(--line); box-shadow:var(--shadow)}
.addr code{flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font:12.5px/1.5 var(--mono); color:var(--text)}
.addr .hint{margin:8px 0 0; color:var(--dim); font-size:12.5px}
button,.btn{
  flex:none; border:0; border-radius:10px; padding:8px 15px; cursor:pointer; display:inline-flex; align-items:center; justify-content:center; gap:7px; text-decoration:none;
  background:linear-gradient(135deg,var(--gold),#e7a54b); color:#241404 !important;
  font:600 12.5px var(--sans); line-height:1.5; letter-spacing:.01em;
  box-shadow:0 8px 22px rgba(243,201,105,.14); transition:transform .16s ease, filter .16s ease;
}
button:hover,.btn:hover{filter:brightness(1.07); transform:translateY(-1px)}
button:focus-visible,.btn:focus-visible{outline:2px solid var(--gold); outline-offset:2px}
.ghost{background:rgba(255,255,255,.035)!important; color:var(--text)!important; border:1px solid var(--line); box-shadow:none}
.ghost:hover{border-color:var(--gold)}
.actions{display:flex; flex-wrap:wrap; gap:9px; margin-top:15px}
footer{margin-top:24px; text-align:center; color:var(--faint); font:600 9.5px var(--mono); letter-spacing:.24em; text-transform:uppercase}
footer a{color:var(--dim); text-decoration:none; border-bottom:1px solid var(--line)}
@media(max-width:760px){
  .grid{grid-template-columns:1fr}
  body{padding:34px 15px 26px}
  .orb{width:104px;height:104px}
}
@media(prefers-reduced-motion:reduce){
  .orb .core,.orb .halo,.orb .ring.two,.orb .spark,.pill .dot{animation:none}
  button,.btn{transition:none}
}
</style>
</head>
<body data-api="__API__">
<div class="rail l" aria-hidden="true">RAPHAEL &middot; TWO POINT ONE</div>
<div class="rail r" aria-hidden="true"><span id="railState">ONLINE</span> &middot; raphLLM</div>
<main>
  <header class="hero">
    <div class="orb" aria-hidden="true">
      <div class="halo"></div><div class="ring three"></div><div class="ring two"></div><div class="ring"></div>
      <div class="spark"></div><div class="core"></div>
    </div>
    <div class="eyebrow">Raphael 2.1 &middot; hosted gateway</div>
    <h1>raphLLM is <em>awake</em>.</h1>
    <p class="lede">A direct mind. <b>raphLLM 2.0 is a hosted upstream with __FALLBACK_PHRASE__, or a local Ollama Modelfile built on qwen3.5:4b.</b> It is not trained weights yet &mdash; a weight-trained raphLLM is the goal one day.</p>
    <div class="pill" id="status" role="status" aria-live="polite"><span class="dot"></span>Checking the line</div>
    <p class="quota-note">Free hosted models share a daily cap. If every engine is rate-limited, switch to Local mode in the advanced settings.</p>
  </header>

  <section class="grid" aria-label="raphLLM status">
    <div class="card">
      <div class="eyebrow">The mind</div>
      <h2>raphLLM 2.0</h2>
      <p class="sub">Raphael's own voice and reasoning, served through a hosted upstream with __FALLBACK_PHRASE__.__FALLBACK_DETAIL__ Not trained weights yet.</p>
      <div class="identity">
        <div class="mark" aria-hidden="true">R</div>
        <div>
          <b>__MODEL__</b>
          <small>Identity shown to the app</small>
        </div>
      </div>
      <div class="chips">
        <span class="chip">Primary <b>__ENGINE__</b></span>
        <span class="chip">Fallbacks <b>__FALLBACK_COUNT__</b></span>
        <span class="chip">Shape <b>JSON ready</b></span>
      </div>
      <div class="actions">
        <a class="btn" id="releaseLink" href="https://github.com/idrxppsycho/Raphael/releases/latest">Download Raphael 2.1</a>
        <a class="btn ghost" href="https://github.com/idrxppsycho/Raphael">View on GitHub</a>
      </div>
    </div>

    <div class="card facts" aria-label="Server facts">
      <div class="row"><span>Model</span><b>__MODEL__</b></div>
      <div class="row"><span>Primary</span><b>__ENGINE__</b></div>
      __FALLBACK_ROWS__<div class="row"><span>Provider</span><b>__PROVIDER__</b></div>
      <div class="row"><span>Key</span><b class="__KEYCLASS__">__KEY__</b></div>
      <div class="row"><span>Awake for</span><b>__UPTIME__</b></div>
      <div class="row"><span>Round trip</span><b id="rtt">&mdash;</b></div>
      <div class="row"><span>Gateway</span><b>__VERSION__</b></div>
      <div class="row"><span>Latest app</span><b id="latestVer">2.1.1</b></div>
    </div>
  </section>

  <section class="addr" aria-label="Server address">
    <div class="lbl"><span>Server address</span><span id="tryIt" hidden></span></div>
    <div class="box">
      <code id="url">__HOST__</code>
      <button id="copy" type="button" aria-label="Copy the server address">Copy</button>
    </div>
    <p class="hint" id="newNote">Use this address in Raphael under the advanced settings (tap the top-left orb seven times).</p>
  </section>

  <footer>Raphael 2.1 &middot; <a href="https://github.com/idrxppsycho/Raphael">github.com/idrxppsycho/Raphael</a></footer>
</main>
<script>
(function () {
  var body = document.body;
  var api = body.getAttribute('data-api') || '/api/version';
  var pill = document.getElementById('status');
  var rtt = document.getElementById('rtt');
  var rail = document.getElementById('railState');
  var start = performance.now();
  fetch(api, { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (j) {
      var ms = Math.round(performance.now() - start);
      pill.innerHTML = '<span class="dot"></span>Awake and listening';
      if (rtt) rtt.textContent = ms + ' ms';
      if (rail) rail.textContent = 'ONLINE';
    })
    .catch(function () {
      pill.className = 'pill bad';
      pill.innerHTML = '<span class="dot"></span>Not answering';
      if (rail) rail.textContent = 'NO ANSWER';
      if (rtt) { rtt.textContent = 'no answer'; rtt.className = 'warn'; }
    });
})();
(function () {
  var btn = document.getElementById('copy'), code = document.getElementById('url');
  if (!btn || !code) return;
  btn.addEventListener('click', function () {
    var text = code.textContent.trim();
    function done() {
      var old = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(function () { btn.textContent = old; }, 1500);
    }
    function fallback() {
      var range = document.createRange();
      range.selectNodeContents(code);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      try { document.execCommand('copy'); } catch (e) {}
      done();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else {
      fallback();
    }
  });
})();
(function () {
  var api = document.body.getAttribute('data-api') || '/api/version';
  var url = api.replace(/api\/version$/, 'update.json');
  var note = document.getElementById('newNote');
  fetch(url, { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (j) {
      if (!j || !j.version) return;
      var ver = document.getElementById('latestVer');
      if (ver) ver.textContent = j.version;
      var link = document.getElementById('releaseLink');
      if (link && j.page) link.href = j.page;
      if (note) note.textContent = 'Use the address above in Raphael under the advanced settings (tap the top-left orb seven times).' + (j.notes ? ' New in ' + j.version + ': ' + j.notes : '');
    })
    .catch(function () {});
})();
</script>
</body>
</html>
"""


def human_time(seconds):
    total = int(max(0, seconds))
    if total < 60:
        return "%d second%s" % (total, "" if total == 1 else "s")
    minutes = total // 60
    if minutes < 60:
        return "%d minute%s" % (minutes, "" if minutes == 1 else "s")
    hours = minutes // 60
    if hours < 24:
        return "%d hour%s %d min" % (hours, "" if hours == 1 else "s", minutes % 60)
    days = hours // 24
    return "%d day%s %d hr" % (days, "" if days == 1 else "s", hours % 24)


def fallback_phrase(count):
    words = {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    return "%s fallback%s" % (words.get(count, str(count)), "" if count == 1 else "s")


def render(model, engine, provider, key_set, uptime, url, api, version, fallbacks=None):
    escape = html.escape
    fallback_list = list(fallbacks or [])
    count = len(fallback_list)
    phrase = fallback_phrase(count)
    detail = (" If an engine is busy or down, the next answers under the same raphLLM identity."
              if count else " It answers under the same raphLLM identity.")
    rows = "".join(
        '<div class="row"><span>Fallback %d</span><b>%s</b></div>\n      ' % (i + 1, escape(str(name)))
        for i, name in enumerate(fallback_list)
    ) or '<div class="row"><span>Fallbacks</span><b>none</b></div>\n      '
    return (
        PAGE
        .replace("__MODEL__", escape(str(model)))
        .replace("__ENGINE__", escape(str(engine)))
        .replace("__FALLBACK_COUNT__", escape(str(count)))
        .replace("__FALLBACK_PHRASE__", escape(phrase))
        .replace("__FALLBACK_DETAIL__", escape(detail))
        .replace("__FALLBACK_ROWS__", rows)
        .replace("__PROVIDER__", escape(str(provider)))
        .replace("__KEYCLASS__", "ok" if key_set else "warn")
        .replace("__KEY__", "set" if key_set else "missing")
        .replace("__UPTIME__", escape(human_time(uptime)))
        .replace("__HOST__", escape(str(url)))
        .replace("__API__", escape(str(api)))
        .replace("__VERSION__", escape(str(version)))
    )
