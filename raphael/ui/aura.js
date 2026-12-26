/* Raphael's background aura: the classic radiant scene from older versions.
   Ink-teal sky, a golden orb, rotating ring text, light rays, bokeh, drifting
   feathers and the twin HUD digit strips down the edges. */
(() => {
  "use strict";

  const STATES = new Set(["idle", "listening", "thinking", "speaking"]);
  const PHRASE = "RAPHAEL · DEUS SANAT · LUX ETERNA · ";
  const MATH_FONT = "'Cambria Math','STIX Two Math','STIXGeneral','Apple Symbols','Segoe UI Symbol',serif";
  const PLAIN_FONT = "Georgia,'Times New Roman',serif";
  const FRAKTUR_A = String.fromCodePoint(0x1D56C);
  const FRAKTUR_B = String.fromCodePoint(0x1D586 + 8);

  function parseColor(value) {
    const text = String(value || "").trim();
    let m = text.match(/^#([0-9a-f]{3})$/i);
    if (m) return m[1].split("").map((x) => parseInt(x + x, 16));
    m = text.match(/^#([0-9a-f]{6})$/i);
    if (m) {
      const n = parseInt(m[1], 16);
      return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    }
    m = text.match(/^rgba?\(([^)]+)\)$/i);
    if (m) {
      const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
      if (p.length >= 3) return [p[0], p[1], p[2]];
    }
    return null;
  }

  function rgba(color, alpha) {
    const a = Math.max(0, Math.min(1, alpha));
    return `rgba(${Math.round(color[0])},${Math.round(color[1])},${Math.round(color[2])},${a.toFixed(3)})`;
  }

  function mix(p, q, k) {
    return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k];
  }

  function frakturize(text) {
    return [...text].map((ch) => {
      const code = ch.charCodeAt(0);
      return code >= 65 && code <= 90 ? String.fromCodePoint(0x1D56C + code - 65) : ch;
    }).join("");
  }

  const rnd = (a, b) => a + Math.random() * (b - a);

  class RaphaelAura {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d", { alpha: false });
      this.W = 0;
      this.H = 0;
      this.DPR = 1;
      this.orbR = 110;
      this.cx = 0;
      this.cy = 0;
      this.intensity = 1;
      this.boost = 0;
      this.t = 0;
      this.last = 0;
      this.state = "idle";
      this.animated = true;
      this.running = false;
      this.raf = 0;
      this.q = 0;
      this.slow = 0;
      this.ema = 16.7;
      this.tgV = null;
      this.tgN = 0;
      this.bgKey = "";
      this.bgG = null;
      this.themeKey = 0;
      this.rings = [];
      this.bokeh = [];
      this.rays = [];
      this.rayGroups = [];
      this.feathers = [];
      this.palette = {};
      this.fraktur = false;
      this.hudL = document.querySelector(".hud.l");
      this.hudR = document.querySelector(".hud.r");
      this.reduce = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
      this.measure();
      this.readTheme();
      this.detectFraktur();
      this.buildArt();
      this.cx = this.W / 2;
      this.cy = this.H * 0.42;

      let resizeTimer = 0;
      window.addEventListener("resize", () => {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => this.resize(), 150);
      });
      if (this.reduce && this.reduce.addEventListener) {
        this.reduce.addEventListener("change", () => {
          if (this.reduce.matches && this.running) this.stop();
          if (!this.reduce.matches && this.animated) this.start();
          this.render(true);
        });
      }
      document.addEventListener("visibilitychange", () => {
        this.last = 0;
        if (document.hidden) this.stop();
        else if (this.animated && !(this.reduce && this.reduce.matches)) this.start();
        this.render(true);
      });
      this.hudTimer = setInterval(() => this.tickHud(), 500);
      this.tickHud();
      this.render(true);
      if (this.animated && !(this.reduce && this.reduce.matches)) this.start();
    }

    measure() {
      this.W = Math.max(1, window.innerWidth || 1280);
      this.H = Math.max(1, window.innerHeight || 800);
      this.DPR = Math.min(window.devicePixelRatio || 1, 1.5);
      this.canvas.width = Math.round(this.W * this.DPR);
      this.canvas.height = Math.round(this.H * this.DPR);
      this.orbR = Math.max(52, Math.min(100, Math.min(this.W, this.H) * 0.112));
    }

    readTheme() {
      const cs = getComputedStyle(document.documentElement);
      const pick = (name, fallback) => {
        const value = (cs.getPropertyValue(name) || "").trim();
        return parseColor(value) || fallback;
      };
      this.palette = {
        bg: pick("--bg", [3, 7, 13]),
        bg2: pick("--bg-2", [10, 31, 31]),
        accent: pick("--accent", [240, 200, 96]),
        deep: pick("--accent-deep", [217, 138, 31]),
        accent2: pick("--accent-2", [255, 227, 161]),
        orb1: pick("--orb-1", [240, 200, 96]),
        orb2: pick("--orb-2", [255, 240, 184]),
        orb3: pick("--orb-3", [217, 138, 31]),
        ring2: pick("--ring-2", [111, 227, 196]),
        text: pick("--text", [248, 240, 220]),
      };
      const bg = this.palette.bg;
      this.light = (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) > 140;
      this.bgKey = "";
      this.themeKey += 1;
    }

    detectFraktur() {
      try {
        const probe = this.ctx;
        probe.save();
        probe.font = "24px " + MATH_FONT;
        this.fraktur = probe.measureText(FRAKTUR_A).width !== probe.measureText(FRAKTUR_B).width;
        probe.restore();
      } catch (_) {
        this.fraktur = false;
      }
    }

    ring(radius, px, fill, glow, density) {
      const size = Math.ceil((radius + px * 1.7) * 2);
      const sprite = document.createElement("canvas");
      sprite.width = sprite.height = Math.ceil(size * density);
      const x = sprite.getContext("2d");
      x.scale(density, density);
      x.translate(size / 2, size / 2);
      const chars = [...(this.fraktur ? frakturize(PHRASE) : PHRASE)];
      const count = Math.max(24, Math.floor((2 * Math.PI * radius) / Math.max(1, px * 0.8)));
      x.font = `${px}px ${this.fraktur ? MATH_FONT : PLAIN_FONT}`;
      x.textAlign = "center";
      x.textBaseline = "middle";
      x.fillStyle = rgba(fill, 0.95);
      x.strokeStyle = rgba(mix(fill, [255, 246, 222], 0.45), this.light ? 0.4 : 0.42);
      x.lineWidth = Math.max(0.5, px * 0.03);
      x.shadowColor = rgba(glow, this.light ? 0.28 : 0.85);
      x.shadowBlur = px * (this.light ? 0.16 : 0.45);
      for (let i = 0; i < count; i++) {
        x.save();
        x.rotate((i / count) * Math.PI * 2);
        x.translate(0, -radius);
        const ch = chars[i % chars.length];
        x.fillText(ch, 0, 0);
        x.strokeText(ch, 0, 0);
        x.restore();
      }
      return { c: sprite, size };
    }

    blob(color) {
      const sprite = document.createElement("canvas");
      sprite.width = sprite.height = 128;
      const x = sprite.getContext("2d");
      const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
      gr.addColorStop(0, rgba(color, 0.55));
      gr.addColorStop(0.7, rgba(color, 1));
      gr.addColorStop(1, rgba(color, 0));
      x.fillStyle = gr;
      x.fillRect(0, 0, 128, 128);
      return sprite;
    }

    buildArt() {
      const R = this.orbR;
      const c = this.palette;
      const L = this.light;
      const density = Math.min(this.DPR, 1.25);
      const glowA = L ? mix(c.deep, c.bg, 0.4) : c.deep;
      const glowB = L ? mix(c.ring2, c.bg, 0.5) : mix(c.ring2, c.bg, 0.4);
      this.rings = [
        { s: this.ring(R * 1.9, R * 0.3, L ? mix(c.deep, c.accent, 0.35) : mix(c.accent, c.deep, 0.45), glowA, density), spd: 0.045, a: L ? 0.86 : 0.78 },
        { s: this.ring(R * 2.75, R * 0.16, L ? mix(c.ring2, c.bg, 0.18) : mix(c.ring2, c.bg, 0.12), glowB, density), spd: -0.03, a: L ? 0.5 : 0.36 },
        { s: this.ring(R * 3.4, R * 0.3, mix(c.ring2, c.bg, L ? 0.46 : 0.42), mix(glowB, c.bg, 0.2), Math.min(density, 1)), spd: 0.018, a: L ? 0.32 : 0.22 },
      ];
      const palette = L
        ? [c.deep, c.accent, c.ring2, mix(c.ring2, c.bg, 0.4), c.orb1, mix(c.orb3, c.bg, 0.2)]
        : [c.accent, c.deep, c.ring2, mix(c.ring2, c.bg, 0.3), c.orb1, mix(c.orb1, c.text, 0.4)];
      const sprites = palette.map((color) => this.blob(color));
      if (this.bokeh.length) {
        this.bokeh.forEach((b, i) => { b.s = sprites[i % sprites.length]; });
      } else {
        this.bokeh = Array.from({ length: 26 }, (_, i) => ({
          x: Math.random(), y: Math.random(), r: rnd(14, 62), s: sprites[i % sprites.length],
          a: rnd(0.05, 0.14), vx: rnd(-0.004, 0.004), vy: rnd(-0.003, 0.003), ph: rnd(0, 6.28),
        }));
      }
      if (!this.rays.length) {
        this.rays = Array.from({ length: 64 }, () => ({ a: rnd(0, 6.283), l: rnd(0.2, 4), sp: rnd(-0.025, 0.025) }));
        this.rayGroups = Array.from({ length: 8 }, (_, k) => ({
          w: k < 4 ? rnd(0.5, 0.9) : rnd(1.3, 2), al: rnd(0.08, 0.32), ph: rnd(0, 6.28),
        }));
        this.feathers = Array.from({ length: 10 }, () => ({
          x: Math.random(), y: Math.random(), s: rnd(8, 20), r: rnd(0, 6.28), vy: rnd(0.012, 0.03), ph: rnd(0, 6.28),
        }));
      }
      this.bgKey = "";
    }

    resize() {
      this.measure();
      this.buildArt();
      this.render(true);
    }

    setTheme() {
      this.readTheme();
      this.detectFraktur();
      this.buildArt();
      this.render(true);
    }

    setAnimated(on) {
      this.animated = !!on;
      if (this.animated && !(this.reduce && this.reduce.matches)) this.start();
      else { this.stop(); this.render(true); }
    }

    setState(next) {
      this.state = STATES.has(next) ? next : "idle";
      if (!this.running) this.render(true);
    }

    start() {
      if (this.running || !this.animated) return;
      if (this.reduce && this.reduce.matches) return;
      this.running = true;
      this.last = 0;
      this.raf = requestAnimationFrame((now) => this.frame(now));
    }

    stop() {
      this.running = false;
      cancelAnimationFrame(this.raf);
    }

    tickHud() {
      if (document.hidden) return;
      const s = Date.now();
      const digits = (n, seed) => Array.from({ length: n }, (_, i) => Math.abs(Math.floor(Math.sin(seed * 0.001 + i * 7.31) * 10000)) % 10).join("");
      if (this.hudL) this.hudL.textContent = "( " + String(s).slice(-13) + " ) " + digits(10, s);
      if (this.hudR) this.hudR.textContent = "( " + digits(12, s / 3) + " ) " + (s % 100000);
    }

    target() {
      if (this.tgV && (this.tgN++ % 8)) return this.tgV;
      const view = document.querySelector(".view.on");
      const isChat = !!view && view.id === "view-chat";
      const spacer = document.querySelector("#empty .empty-orb");
      if (isChat && spacer && spacer.getClientRects().length) {
        const r = spacer.getBoundingClientRect();
        if (r.width > 0) return (this.tgV = { x: r.left + r.width / 2, y: r.top + r.height / 2, i: 0.9 });
      }
      const main = document.querySelector(".chat-main");
      if (isChat && main) {
        const r = main.getBoundingClientRect();
        return (this.tgV = { x: r.left + r.width / 2, y: Math.max(160, r.top + r.height * 0.42), i: 0.34 });
      }
      return (this.tgV = { x: this.W / 2, y: this.H * 0.4, i: 0.2 });
    }

    frame(now) {
      if (!this.running) return;
      const prev = this.last;
      const dt = prev ? now - prev : 16.7;
      this.last = now;
      if (dt < 250) {
        this.ema += (dt - this.ema) * 0.12;
        if (this.q < 1 && this.ema > 30) { if (++this.slow > 45) { this.q = 1; this.slow = 0; this.ema = 16.7; } } else this.slow = 0;
      }
      const step = Math.min(0.05, dt / 1000);
      this.t += step;
      const tg = this.target();
      const k = 0.08;
      this.cx += (tg.x - this.cx) * k;
      this.cy += (tg.y - this.cy) * k;
      this.intensity += (tg.i - this.intensity) * 0.06;
      const wantBoost = this.state === "thinking" ? 1 : this.state === "listening" ? 0.6 : this.state === "speaking" ? 0.72 : 0;
      this.boost += (wantBoost - this.boost) * 0.08;
      this.render();
      this.raf = requestAnimationFrame((n) => this.frame(n));
    }

    render(still) {
      const ctx = this.ctx;
      if (!ctx || !this.W) return;
      const t = still ? 3 : this.t;
      const W = this.W, H = this.H, R = this.orbR, c = this.palette;
      const I = Math.max(0, Math.min(1, this.intensity));
      const L = this.light;
      const blend = L ? "source-over" : "lighter";
      const cx = this.cx, cy = this.cy, boost = this.boost;
      ctx.setTransform(this.DPR, 0, 0, this.DPR, 0, 0);
      ctx.globalCompositeOperation = "source-over";
      ctx.globalAlpha = 1;

      const key = (cx | 0) + "," + (cy | 0) + "," + W + "," + H + "," + this.themeKey;
      if (key !== this.bgKey) {
        this.bgKey = key;
        const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.85);
        g.addColorStop(0, rgba(mix(c.bg2, c.accent, 0.14), 1));
        g.addColorStop(0.45, rgba(c.bg2, 1));
        g.addColorStop(1, rgba(c.bg, 1));
        this.bgG = g;
      }
      ctx.fillStyle = this.bgG;
      ctx.fillRect(0, 0, W, H);
      ctx.globalCompositeOperation = blend;

      const step = 1 + this.q;
      for (let i = 0; i < this.bokeh.length; i += step) {
        const b = this.bokeh[i];
        const x = (((b.x + t * b.vx) % 1) + 1) % 1 * W;
        const y = (((b.y + t * b.vy) % 1) + 1) % 1 * H;
        const a = b.a * (0.6 + 0.4 * Math.sin(t * 0.6 + b.ph)) * (0.35 + 0.65 * I) * (L ? 0.6 : 1);
        ctx.globalAlpha = Math.max(0, Math.min(1, a));
        ctx.drawImage(b.s, x - b.r, y - b.r, b.r * 2, b.r * 2);
      }
      if (!this.q) {
        ctx.fillStyle = rgba(L ? c.deep : c.text, 1);
        for (const f of this.feathers) {
          const y = ((f.y + t * f.vy) % 1) * (H + 60) - 30;
          const x = (f.x + Math.sin(t * 0.4 + f.ph) * 0.03) * W;
          ctx.globalAlpha = (L ? 0.12 : 0.16) * (0.4 + 0.6 * I);
          ctx.beginPath();
          ctx.ellipse(x, y, f.s, f.s * 0.18, f.r + Math.sin(t * 0.7 + f.ph) * 0.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.globalAlpha = 1;

      const r0 = R * 0.92, sp = 1 + boost * 4;
      for (let k = 0; k < 8; k++) {
        const rg = this.rayGroups[k];
        ctx.strokeStyle = rgba(L ? c.deep : c.accent, (L ? 0.72 : 1) * rg.al * (0.28 + 0.72 * I) * (0.85 + 0.15 * Math.sin(t * 2 + rg.ph * 9) + boost * 0.35));
        ctx.lineWidth = rg.w;
        ctx.beginPath();
        for (let i = k; i < this.rays.length; i += 8) {
          const ray = this.rays[i];
          const a = ray.a + t * ray.sp * sp;
          const cs = Math.cos(a), sn = Math.sin(a);
          ctx.moveTo(cx + cs * r0, cy + sn * r0);
          ctx.lineTo(cx + cs * R * (1.1 + ray.l * 4), cy + sn * R * (1.1 + ray.l * 4));
        }
        ctx.stroke();
      }

      ctx.lineWidth = 1;
      for (const m of [1.32, 1.5, 2.2, 3.05]) {
        ctx.strokeStyle = rgba(L ? c.deep : c.accent, (m < 2 ? (L ? 0.32 : 0.42) : (L ? 0.17 : 0.22)) * (0.4 + 0.6 * I));
        ctx.beginPath();
        ctx.arc(cx, cy, R * m, 0, Math.PI * 2);
        ctx.stroke();
      }

      for (const ring of this.rings) {
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * ring.spd * (1 + boost * 3));
        ctx.globalAlpha = ring.a * (0.3 + 0.7 * I);
        ctx.drawImage(ring.s.c, -ring.s.size / 2, -ring.s.size / 2, ring.s.size, ring.s.size);
        ctx.restore();
      }
      ctx.globalAlpha = 1;

      /* orb glow, then the golden sphere with a warm shaded rim */
      const pulse = 1 + Math.sin(t * 1.7) * 0.02 + boost * 0.035;
      const rr = R * pulse;
      ctx.globalCompositeOperation = blend;
      ctx.globalAlpha = (L ? 0.75 : 1) * (0.3 + 0.7 * I);
      const glowR = rr * (2.0 + boost * 0.5);
      const glow = ctx.createRadialGradient(cx, cy, rr * 0.5, cx, cy, glowR);
      glow.addColorStop(0, rgba(c.orb1, (L ? 0.2 : 0.3) + boost * 0.1));
      glow.addColorStop(0.5, rgba(c.deep, (L ? 0.08 : 0.11) + boost * 0.04));
      glow.addColorStop(1, rgba(c.deep, 0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, glowR, 0, Math.PI * 2);
      ctx.fill();

      ctx.globalCompositeOperation = "source-over";
      const sph = ctx.createRadialGradient(cx - rr * 0.3, cy - rr * 0.34, rr * 0.03, cx + rr * 0.06, cy + rr * 0.1, rr * 1.08);
      if (L) {
        sph.addColorStop(0, "#fff1c8");
        sph.addColorStop(0.2, rgba(c.orb2, 1));
        sph.addColorStop(0.55, rgba(c.orb1, 1));
        sph.addColorStop(0.88, rgba(c.orb3, 1));
        sph.addColorStop(1, rgba(mix(c.orb3, [70, 36, 10], 0.3), 1));
      } else {
        sph.addColorStop(0, "#fffbe9");
        sph.addColorStop(0.18, rgba(c.orb2, 1));
        sph.addColorStop(0.5, rgba(c.orb1, 1));
        sph.addColorStop(0.84, rgba(c.orb3, 1));
        sph.addColorStop(1, rgba(mix(c.orb3, [18, 10, 2], 0.45), 1));
      }
      ctx.fillStyle = sph;
      ctx.shadowColor = rgba(c.orb1, L ? 0.3 : 0.5);
      ctx.shadowBlur = rr * (L ? 0.2 : 0.32);
      ctx.beginPath();
      ctx.arc(cx, cy, rr, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;

      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, rr * 1.01, 0, Math.PI * 2);
      ctx.clip();
      ctx.globalCompositeOperation = blend;
      for (let g = 0; g < 4; g++) {
        ctx.strokeStyle = rgba(g < 2 ? c.orb2 : (L ? c.deep : c.accent2), (L ? 0.14 : 0.16) + 0.26 * Math.abs(Math.sin(g * 1.7 + t)) + 0.1 * boost);
        ctx.lineWidth = Math.max(0.8, rr * 0.012);
        ctx.beginPath();
        for (let i = g; i < 56; i += 4) {
          const a = i * 2.399 + t * 0.12;
          const l = rr * (0.2 + 0.68 * ((Math.sin(i * 12.9 + t * 1.5) + 1) / 2));
          ctx.moveTo(cx + Math.cos(a) * rr * 0.05, cy + Math.sin(a) * rr * 0.05);
          ctx.lineTo(cx + Math.cos(a) * l, cy + Math.sin(a) * l);
        }
        ctx.stroke();
      }
      const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, rr * 0.42);
      if (L) {
        core.addColorStop(0, "rgba(255,244,214,.58)");
        core.addColorStop(0.55, "rgba(255,226,140,.2)");
      } else {
        core.addColorStop(0, "rgba(255,250,226,.8)");
        core.addColorStop(0.55, "rgba(255,226,140,.32)");
      }
      core.addColorStop(1, "rgba(255,222,128,0)");
      ctx.fillStyle = core;
      ctx.beginPath();
      ctx.arc(cx, cy, rr * 0.42, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      ctx.strokeStyle = rgba(mix(c.orb3, [20, 10, 2], L ? 0.25 : 0.3), L ? 0.5 : 0.55);
      ctx.lineWidth = rr * 0.1;
      ctx.beginPath();
      ctx.arc(cx, cy, rr * 0.93, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = `rgba(255,244,206,${L ? 0.5 : 0.62})`;
      ctx.lineWidth = rr * 0.03;
      ctx.beginPath();
      ctx.arc(cx, cy, rr * 0.86, 0, Math.PI * 2);
      ctx.stroke();
      const hl = ctx.createRadialGradient(cx - rr * 0.34, cy - rr * 0.4, 0, cx - rr * 0.34, cy - rr * 0.4, rr * 0.52);
      hl.addColorStop(0, `rgba(255,255,255,${L ? 0.26 : 0.38})`);
      hl.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = hl;
      ctx.beginPath();
      ctx.arc(cx, cy, rr, 0, Math.PI * 2);
      ctx.fill();

      if (boost > 0.2 && I > 0.5) {
        ctx.globalCompositeOperation = blend;
        for (let j = 0; j < 3; j++) {
          const ph = (t * 0.8 + j / 3) % 1;
          ctx.strokeStyle = rgba(L ? c.deep : c.accent, (1 - ph) * (L ? 0.5 : 0.42) * boost);
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(cx, cy, rr * (1.06 + ph * 1.05), 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = "source-over";
    }
  }

  window.RaphaelAura = RaphaelAura;
})();
