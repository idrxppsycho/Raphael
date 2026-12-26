/* Raphael's orb: the classic golden light, wrapped in rotating ring text. */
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
    return [240, 200, 96];
  }

  function rgba(color, alpha) {
    const c = Array.isArray(color) ? color : parseColor(color);
    const a = Math.max(0, Math.min(1, alpha));
    return `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${a.toFixed(3)})`;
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

  class RaphaelOrb {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.state = "idle";
      this.level = 0;
      this.t = 0;
      this.last = 0;
      this.running = false;
      this.raf = 0;
      this.animated = true;
      this.w = 0;
      this.h = 0;
      this.dpr = 1;
      this.R = 40;
      this.palette = {};
      this.rings = [];
      this.fraktur = false;
      this.light = false;
      this.reduce = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
      if (this.reduce && this.reduce.addEventListener) {
        this.reduce.addEventListener("change", () => {
          if (this.reduce.matches && this.running) this.stop();
          if (!this.reduce.matches && this.animated) this.start();
          this.render();
        });
      }
      if (window.ResizeObserver) {
        this.observer = new ResizeObserver(() => this.resize());
        this.observer.observe(canvas);
      } else {
        window.addEventListener("resize", () => this.resize());
      }
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) this.stop();
        else if (this.animated && !(this.reduce && this.reduce.matches)) this.start();
        this.render();
      });
      this.readTheme();
      this.resize();
    }

    get colors() { return this.palette; }

    readTheme() {
      const cs = getComputedStyle(document.documentElement);
      const pick = (name, fallback) => (cs.getPropertyValue(name) || "").trim() || fallback;
      this.palette = {
        orb1: pick("--orb-1", "#f0c860"),
        orb2: pick("--orb-2", "#fff0b8"),
        orb3: pick("--orb-3", "#d98a1f"),
        accent: pick("--accent", "#f0c860"),
        accent2: pick("--accent-2", "#ffe3a1"),
        deep: pick("--accent-deep", "#d98a1f"),
        ring2: pick("--ring-2", "#6fe3c4"),
        bg: pick("--bg", "#03070d"),
        text: pick("--text", "#f8f0dc"),
      };
      const bg = parseColor(this.palette.bg);
      this.light = (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) > 140;
      this.fraktur = this.detectFraktur();
    }

    detectFraktur() {
      const ctx = this.ctx;
      if (!ctx) return false;
      try {
        ctx.save();
        ctx.font = "24px " + MATH_FONT;
        const ok = ctx.measureText(FRAKTUR_A).width !== ctx.measureText(FRAKTUR_B).width;
        ctx.restore();
        return ok;
      } catch (_) {
        return false;
      }
    }

    makeRing(radius, px, fill, glow, density) {
      const size = Math.ceil((radius + px * 1.7) * 2);
      const sprite = document.createElement("canvas");
      sprite.width = sprite.height = Math.ceil(size * density);
      const x = sprite.getContext("2d");
      x.scale(density, density);
      x.translate(size / 2, size / 2);
      const chars = [...(this.fraktur ? frakturize(PHRASE) : PHRASE)];
      const count = Math.max(20, Math.floor((2 * Math.PI * radius) / Math.max(1, px * 0.78)));
      x.font = `${px}px ${this.fraktur ? MATH_FONT : PLAIN_FONT}`;
      x.textAlign = "center";
      x.textBaseline = "middle";
      x.fillStyle = rgba(fill, 0.95);
      x.strokeStyle = rgba(mix(fill, [255, 246, 224], 0.45), this.light ? 0.45 : 0.42);
      x.lineWidth = Math.max(0.4, px * 0.03);
      x.shadowColor = rgba(glow, this.light ? 0.28 : 0.85);
      x.shadowBlur = px * (this.light ? 0.16 : 0.42);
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

    buildRings() {
      if (!this.ctx) return;
      const w = this.w || 260;
      const h = this.h || w;
      const R = Math.max(9, Math.min(w, h) * 0.17);
      this.R = R;
      const c = this.palette;
      const density = Math.min(Math.max(this.dpr || 1, 1), 2);
      const L = this.light;
      const gold = mix(parseColor(c.accent), parseColor(c.deep), L ? 0.5 : 0.4);
      const teal = parseColor(c.ring2);
      const bg = parseColor(c.bg);
      this.rings = [
        {
          s: this.makeRing(R * 1.78, R * 0.3, gold, L ? mix(parseColor(c.deep), bg, 0.4) : parseColor(c.orb3), density),
          spd: 0.16, dir: 1, a: L ? 0.96 : 0.92,
        },
        {
          s: this.makeRing(R * 2.42, R * 0.155, L ? mix(teal, bg, 0.12) : teal, L ? mix(teal, bg, 0.55) : mix(teal, bg, 0.4), density),
          spd: 0.1, dir: -1, a: L ? 0.76 : 0.56,
        },
      ];
    }

    setTheme() {
      this.readTheme();
      this.buildRings();
      this.render();
    }

    setAnimated(on) {
      this.animated = !!on;
      if (this.animated && !(this.reduce && this.reduce.matches)) this.start();
      else { this.stop(); this.render(); }
    }

    setState(next) {
      this.state = STATES.has(next) ? next : "idle";
      if (!this.running) this.render();
    }

    resize() {
      const rect = this.canvas.getBoundingClientRect();
      const size = Math.max(1, Math.round(rect.width || this.canvas.clientWidth || 200));
      this.dpr = Math.min(2.5, window.devicePixelRatio || 1);
      this.w = size;
      this.h = Math.round(rect.height || size);
      this.canvas.width = Math.round(this.w * this.dpr);
      this.canvas.height = Math.round(this.h * this.dpr);
      this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
      this.readTheme();
      this.buildRings();
      this.render();
    }

    start() {
      if (this.running || !this.animated) return;
      if (this.reduce && this.reduce.matches) return;
      this.running = true;
      this.last = performance.now();
      this.raf = requestAnimationFrame((now) => this.frame(now));
    }

    stop() {
      this.running = false;
      cancelAnimationFrame(this.raf);
    }

    frame(now) {
      if (!this.running) return;
      const dt = Math.min(0.05, (now - this.last) / 1000 || 0);
      this.last = now;
      this.t += dt;
      const target = this.state === "idle" ? 0 : this.level;
      this.level += (target - this.level) * Math.min(1, dt * 6);
      if (this.state === "listening" && !this.level) this.level = 0.35;
      this.render();
      this.raf = requestAnimationFrame((n) => this.frame(n));
    }

    render() {
      const ctx = this.ctx;
      const w = this.w, h = this.h;
      if (!ctx || !w || !h) return;
      ctx.clearRect(0, 0, w, h);
      const cx = w / 2, cy = h / 2;
      const R = this.R || Math.min(w, h) * 0.17;
      const c = this.palette;
      const state = this.state;
      const t = this.t;
      const energy = state === "thinking" ? 1 : state === "listening" ? Math.max(0.55, this.level + 0.4)
        : state === "speaking" ? 0.55 + this.level * 0.45 : 0.42;
      const pulse = state === "listening" ? 1 + Math.sin(t * 4.2) * 0.03
        : state === "speaking" ? 1 + this.level * 0.07 + Math.sin(t * 9) * 0.01
        : 1 + Math.sin(t * (state === "thinking" ? 3 : 1.6)) * 0.02;
      const rr = R * pulse;
      const L = this.light;
      const blend = L ? "source-over" : "lighter";

      ctx.save();
      ctx.globalCompositeOperation = blend;

      /* halo */
      const haloR = rr * 2.2;
      const halo = ctx.createRadialGradient(cx, cy, rr * 0.4, cx, cy, haloR);
      halo.addColorStop(0, rgba(c.orb1, (L ? 0.18 : 0.26) + energy * (L ? 0.08 : 0.12)));
      halo.addColorStop(0.55, rgba(c.deep, (L ? 0.06 : 0.1) + energy * 0.05));
      halo.addColorStop(1, rgba(c.deep, 0));
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(cx, cy, haloR, 0, Math.PI * 2);
      ctx.fill();

      /* thin light rays */
      ctx.lineWidth = 1;
      for (let g = 0; g < 4; g++) {
        ctx.strokeStyle = rgba(L ? c.deep : c.accent2, ((L ? 0.2 : 0.1) + (L ? 0.16 : 0.14) * energy) * (0.72 + 0.28 * Math.sin(t * 1.8 + g * 1.7)));
        ctx.beginPath();
        for (let i = g; i < 40; i += 4) {
          const a = (i / 40) * Math.PI * 2 + t * (state === "thinking" ? 0.34 : 0.1) + i * 0.37;
          ctx.moveTo(cx + Math.cos(a) * rr * 1.42, cy + Math.sin(a) * rr * 1.42);
          ctx.lineTo(cx + Math.cos(a) * rr * 2.02, cy + Math.sin(a) * rr * 2.02);
        }
        ctx.stroke();
      }

      /* concentric circles */
      for (const m of [1.28, 1.56, 2.12, 2.62]) {
        ctx.strokeStyle = rgba(L ? c.deep : c.accent, (m < 2 ? (L ? 0.3 : 0.22) : (L ? 0.18 : 0.13)) * (0.5 + energy * 0.5));
        ctx.beginPath();
        ctx.arc(cx, cy, rr * m, 0, Math.PI * 2);
        ctx.stroke();
      }

      /* rotating text rings wrapped around the orb */
      const spin = state === "thinking" ? 3.1 : state === "listening" ? 1.7 : state === "speaking" ? 1.9 : 1;
      for (const ring of this.rings) {
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * ring.spd * ring.dir * spin);
        ctx.globalAlpha = ring.a * (L ? 0.88 + 0.12 * energy : 0.55 + 0.45 * energy);
        ctx.drawImage(ring.s.c, -ring.s.size / 2, -ring.s.size / 2, ring.s.size, ring.s.size);
        ctx.restore();
      }
      ctx.globalAlpha = 1;

      /* the orb itself: a warm shaded sphere with an inner burst, like the first Raphael */
      ctx.globalCompositeOperation = "source-over";
      const sphere = ctx.createRadialGradient(cx - rr * 0.3, cy - rr * 0.34, rr * 0.03, cx + rr * 0.06, cy + rr * 0.1, rr * 1.08);
      if (L) {
        sphere.addColorStop(0, "#fff1c8");
        sphere.addColorStop(0.2, c.orb2);
        sphere.addColorStop(0.55, c.orb1);
        sphere.addColorStop(0.88, c.orb3);
        sphere.addColorStop(1, rgba(mix(parseColor(c.orb3), [70, 36, 10], 0.3), 1));
      } else {
        sphere.addColorStop(0, "#fffbe9");
        sphere.addColorStop(0.18, c.orb2);
        sphere.addColorStop(0.5, c.orb1);
        sphere.addColorStop(0.84, c.orb3);
        sphere.addColorStop(1, rgba(mix(parseColor(c.orb3), [18, 10, 2], 0.45), 1));
      }
      ctx.fillStyle = sphere;
      ctx.shadowColor = rgba(c.orb1, L ? 0.3 : 0.5 + energy * 0.15);
      ctx.shadowBlur = rr * (L ? 0.2 : 0.3 + energy * 0.16);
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
        ctx.strokeStyle = rgba(g < 2 ? c.orb2 : (L ? c.deep : c.accent2), (L ? 0.2 : 0.16) + 0.28 * Math.abs(Math.sin(g * 1.7 + t * 1.4)) + energy * 0.1);
        ctx.lineWidth = Math.max(0.8, rr * 0.014);
        ctx.beginPath();
        for (let i = g; i < 56; i += 4) {
          const a = i * 2.399 + t * 0.12;
          const l = rr * (0.2 + 0.68 * ((Math.sin(i * 12.9 + t * 1.5) + 1) / 2));
          ctx.moveTo(cx + Math.cos(a) * rr * 0.05, cy + Math.sin(a) * rr * 0.05);
          ctx.lineTo(cx + Math.cos(a) * l, cy + Math.sin(a) * l);
        }
        ctx.stroke();
      }
      const core = ctx.createRadialGradient(cx, cy, 0, cx, cy, rr * 0.4);
      core.addColorStop(0, L ? "rgba(255,244,214,.55)" : "rgba(255,250,226,.8)");
      core.addColorStop(0.55, L ? "rgba(255,226,140,.2)" : "rgba(255,226,140,.3)");
      core.addColorStop(1, "rgba(255,222,128,0)");
      ctx.fillStyle = core;
      ctx.beginPath();
      ctx.arc(cx, cy, rr * 0.4, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      ctx.strokeStyle = rgba(mix(parseColor(c.orb3), [20, 10, 2], L ? 0.25 : 0.3), L ? 0.5 : 0.55);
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

      ctx.globalCompositeOperation = blend;
      if (state === "listening") {
        for (let i = 0; i < 3; i++) {
          const p = (t * 0.55 + i / 3) % 1;
          ctx.strokeStyle = rgba(L ? c.deep : c.accent2, (1 - p) * (L ? 0.4 : 0.34));
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.arc(cx, cy, rr * (1.08 + p * 0.9), 0, Math.PI * 2);
          ctx.stroke();
        }
      }
      if (state === "thinking") {
        for (let i = 0; i < 3; i++) {
          const a = t * 1.9 + i * (Math.PI * 2 / 3);
          const x = cx + Math.cos(a) * rr * 1.56;
          const y = cy + Math.sin(a) * rr * 1.56;
                          const dot = ctx.createRadialGradient(x, y, 0, x, y, rr * 0.14);
                dot.addColorStop(0, rgba(L ? c.deep : c.accent2, 0.95));
                dot.addColorStop(1, rgba(L ? c.deep : c.accent2, 0));
          ctx.fillStyle = dot;
          ctx.beginPath();
          ctx.arc(x, y, rr * 0.14, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.restore();
    }
  }

  window.RaphaelOrb = RaphaelOrb;
})();
