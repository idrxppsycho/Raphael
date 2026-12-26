(() => {
  const STATES = new Set(["idle", "listening", "thinking", "speaking"]);

  function rgba(color, alpha) {
    const c = String(color || "").trim();
    let m = c.match(/^#([0-9a-f]{3})$/i);
    if (m) {
      const [r, g, b] = m[1].split("").map((x) => parseInt(x + x, 16));
      return `rgba(${r},${g},${b},${alpha})`;
    }
    m = c.match(/^#([0-9a-f]{6})$/i);
    if (m) {
      const n = parseInt(m[1], 16);
      return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`;
    }
    m = c.match(/^rgba?\(([^)]+)\)$/i);
    if (m) {
      const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
      if (p.length >= 3) return `rgba(${p[0]},${p[1]},${p[2]},${alpha})`;
    }
    return `rgba(240,90,90,${alpha})`;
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
      this.palette = {};
      this.particles = Array.from({ length: 54 }, (_, i) => ({
        a: (i / 54) * Math.PI * 2 + Math.sin(i * 2.7) * 0.5,
        b: 0.92 + ((i * 37) % 100) / 100 * 0.62,
        r: 0.8 + ((i * 53) % 100) / 100 * 1.5,
        s: 0.7 + ((i * 29) % 100) / 100 * 1.4,
        z: Math.sin(i * 1.9) * 0.9,
      }));
      this.sparks = Array.from({ length: 9 }, (_, i) => ({
        o: i / 9 * Math.PI * 2,
        r: 1.28 + (i % 3) * 0.11,
        s: 0.5 + (i % 4) * 0.18,
        size: 1.2 + (i % 3) * 0.55,
      }));
      this.reduce = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
      if (this.reduce && this.reduce.addEventListener) {
        this.reduce.addEventListener("change", () => {
          if (this.reduce.matches && this.running) this.stop();
          if (!this.reduce.matches && this.animated) this.start();
          this.render(0);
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
        this.render(0);
      });
      this.setTheme();
      this.resize();
    }

    get colors() { return this.palette; }

    setTheme() {
      const cs = getComputedStyle(document.documentElement);
      const pick = (name, fallback) => (cs.getPropertyValue(name) || "").trim() || fallback;
      this.palette = {
        orb1: pick("--orb-1", "#ff6b57"),
        orb2: pick("--orb-2", "#ffb25c"),
        orb3: pick("--orb-3", "#7d4bff"),
        accent: pick("--accent", "#f05a5a"),
        accent2: pick("--accent-2", "#f2c66d"),
        text: pick("--text", "#f5efe4"),
        track: pick("--track", "rgba(255,255,255,.09)"),
      };
      this.render(0);
    }

    setAnimated(on) {
      this.animated = !!on;
      if (this.animated) this.start();
      else { this.stop(); this.render(0); }
    }

    setState(next) {
      this.state = STATES.has(next) ? next : "idle";
      if (!this.running) this.render(0);
    }

    setLevel(value) {
      this.level = Math.max(0, Math.min(1, Number(value) || 0));
      if (!this.running) this.render(0);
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
      this.render(0);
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
      if (this.state === "idle") {
        for (let i = 0; i < this.particles.length; i++) this.particles[i].a += dt * 0.06 * this.particles[i].s;
      } else {
        const speed = this.state === "thinking" ? 0.55 : this.state === "listening" ? 0.26 : 0.34;
        for (let i = 0; i < this.particles.length; i++) this.particles[i].a += dt * speed * this.particles[i].s;
      }
      this.render(dt);
      this.raf = requestAnimationFrame((n) => this.frame(n));
    }

    render() {
      const ctx = this.ctx;
      const w = this.w, h = this.h;
      if (!ctx || !w || !h) return;
      ctx.clearRect(0, 0, w, h);
      const cx = w / 2, cy = h / 2;
      const base = Math.min(w, h) * 0.245;
      const c = this.colors;
      const state = this.state;
      const t = this.t;
      const breathe = 1 + Math.sin(t * (state === "thinking" ? 3.2 : 1.7)) * 0.018;
      const pulse = state === "listening" ? 1 + Math.sin(t * 4.2) * 0.035 : state === "speaking" ? 1 + this.level * 0.075 + Math.sin(t * 9) * 0.012 : breathe;
      const R = base * pulse;
      const energy = state === "thinking" ? 1 : state === "listening" ? Math.max(0.55, this.level + 0.35) : state === "speaking" ? 0.55 + this.level * 0.45 : 0.42;

      ctx.save();
      ctx.globalCompositeOperation = "lighter";
      const glowR = R * (2.35 + energy * 0.25);
      const glow = ctx.createRadialGradient(cx, cy, R * 0.25, cx, cy, glowR);
      glow.addColorStop(0, rgba(c.orb1, 0.34 + energy * 0.08));
      glow.addColorStop(0.45, rgba(c.orb3, 0.13 + energy * 0.04));
      glow.addColorStop(1, rgba(c.orb3, 0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(cx, cy, glowR, 0, Math.PI * 2);
      ctx.fill();

      if (state === "listening") {
        for (let i = 0; i < 3; i++) {
          const p = ((t * 0.55 + i / 3) % 1);
          const rr = R * (1.12 + p * 0.85);
          ctx.strokeStyle = rgba(c.accent2, (1 - p) * 0.32);
          ctx.lineWidth = 1.1;
          ctx.beginPath();
          ctx.arc(cx, cy, rr, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      const rotBase = state === "thinking" ? t * 1.5 : state === "listening" ? t * 0.7 : state === "speaking" ? t * 0.9 : t * 0.22;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rotBase);
      ctx.strokeStyle = rgba(c.accent2, 0.34);
      ctx.lineWidth = 1.2;
      const ringR = R * 1.52;
      for (let i = 0; i < 3; i++) {
        ctx.beginPath();
        ctx.arc(0, 0, ringR, i * (Math.PI * 2 / 3) + 0.18, i * (Math.PI * 2 / 3) + 0.66);
        ctx.stroke();
      }
      ctx.strokeStyle = rgba(c.orb2, 0.22);
      ctx.setLineDash([2, 7]);
      ctx.beginPath();
      ctx.arc(0, 0, R * 1.72, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      if (state === "thinking") {
        ctx.strokeStyle = rgba(c.accent2, 0.55);
        for (let i = 0; i < 12; i++) {
          const a = i * Math.PI / 6;
          const r1 = R * 1.74, r2 = R * (i % 3 === 0 ? 1.86 : 1.8);
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1);
          ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2);
          ctx.stroke();
        }
      }
      ctx.restore();

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-rotBase * 0.62);
      ctx.strokeStyle = rgba(c.orb1, 0.35);
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(0, 0, R * 1.32, R * 0.46, 0.55, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = rgba(c.orb3, 0.3);
      ctx.beginPath();
      ctx.ellipse(0, 0, R * 1.36, R * 0.4, -0.72, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      for (const s of this.sparks) {
        const a = s.o + t * s.s * (state === "thinking" ? 1.9 : 0.5);
        const rr = R * s.r;
        const x = cx + Math.cos(a) * rr;
        const y = cy + Math.sin(a) * rr * 0.72;
        const alpha = 0.35 + 0.35 * Math.sin(a * 2 + t * 2);
        ctx.fillStyle = rgba(c.accent2, Math.max(0.12, alpha * energy + 0.12));
        ctx.beginPath();
        ctx.arc(x, y, s.size, 0, Math.PI * 2);
        ctx.fill();
      }

      for (const p of this.particles) {
        const depth = (Math.sin(p.z + t * 0.45 + p.a) + 1) / 2;
        const x = cx + Math.cos(p.a) * R * p.b;
        const y = cy + Math.sin(p.a) * R * p.b * 0.62;
        const size = p.r * (0.55 + depth * 0.65);
        ctx.fillStyle = rgba(depth > 0.55 ? c.orb2 : c.orb3, 0.12 + depth * 0.32 * (0.55 + energy * 0.55));
        ctx.beginPath();
        ctx.arc(x, y, size, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      ctx.save();
      const sx = cx - R * 0.34, sy = cy - R * 0.36;
      const sphere = ctx.createRadialGradient(sx, sy, R * 0.05, cx + R * 0.08, cy + R * 0.1, R * 1.16);
      sphere.addColorStop(0, "#fff8ea");
      sphere.addColorStop(0.14, c.orb2);
      sphere.addColorStop(0.48, c.orb1);
      sphere.addColorStop(0.82, c.orb3);
      sphere.addColorStop(1, rgba(c.orb3, 0.26));
      ctx.fillStyle = sphere;
      ctx.shadowColor = rgba(c.orb1, 0.65);
      ctx.shadowBlur = R * 0.55 * (0.7 + energy * 0.5);
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;
      const rim = ctx.createRadialGradient(cx, cy, R * 0.82, cx, cy, R);
      rim.addColorStop(0, rgba(c.orb3, 0));
      rim.addColorStop(1, rgba("#000000", 0.24));
      ctx.fillStyle = rim;
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.fill();
      const hl = ctx.createRadialGradient(cx - R * 0.38, cy - R * 0.42, 0, cx - R * 0.38, cy - R * 0.42, R * 0.42);
      hl.addColorStop(0, "rgba(255,255,255,.55)");
      hl.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = hl;
      ctx.beginPath();
      ctx.arc(cx, cy, R, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      if (state === "thinking") {
        ctx.save();
        ctx.globalCompositeOperation = "lighter";
        for (let i = 0; i < 3; i++) {
          const a = t * 2.1 + i * (Math.PI * 2 / 3);
          const rr = R * 1.34;
          const x = cx + Math.cos(a) * rr, y = cy + Math.sin(a) * rr * 0.7;
          const dot = ctx.createRadialGradient(x, y, 0, x, y, 8);
          dot.addColorStop(0, rgba(c.accent2, 0.95));
          dot.addColorStop(1, rgba(c.accent2, 0));
          ctx.fillStyle = dot;
          ctx.beginPath();
          ctx.arc(x, y, 8, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }
      ctx.restore();
    }
  }

  window.RaphaelOrb = RaphaelOrb;
})();
