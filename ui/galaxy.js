// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Leonida night sky (standalone page only): twinkling stars above the static CSS sunset scene, and the odd shooting star.
// Kept light on purpose: nothing runs inside any frame (Astra XO shows the static scene only), about 30 frames a second,
// pixel ratio capped at 1.5, paused while the window is hidden or the page uses its embedded look (the canvas is hidden
// then), one still frame (and one per resize) for reduced motion. No per-star strings per frame: the stars are grouped by
// tint and only their alpha changes.
(() => {
  const canvas = document.getElementById('galaxy');
  if (!canvas || !canvas.getContext || !window.requestAnimationFrame) return;
  if (window.top !== window.self) return;    // inside Astra XO: no animation at all
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const reduce = !!(window.LiteMode && window.LiteMode.on()) || !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const FILLS = ['rgb(255,255,255)', 'rgb(255,214,236)', 'rgb(200,236,255)', 'rgb(255,226,180)'];
  const root = document.documentElement;
  const embedded = () => root.classList.contains('embedded') || root.classList.contains('resting');   // rest.js: nobody touches the page
  let w = 0, h = 0, hz = 84, stars = [], meteor = null, nextMeteor = 4, last = 0, dirty = true, looping = false;

  function build() {                         // sizes, then a fresh star field above the horizon
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    w = window.innerWidth; h = window.innerHeight;
    canvas.width = Math.max(1, Math.round(w * dpr)); canvas.height = Math.max(1, Math.round(h * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    hz = Math.max(84, Math.min(200, h * 0.17));            // mirrors --hz in styles.css
    const count = Math.round(Math.min(150, w * h / 9000));
    stars = Array.from({length: count}, () => ({
      x: Math.random() * w, y: Math.pow(Math.random(), 1.5) * (h - hz) * 0.85,
      s: 0.8 + Math.random() * 1.6, k: (Math.random() * FILLS.length) | 0,
      tw: 0.5 + Math.random() * 1.5, ph: Math.random() * 6.283
    })).sort((a, b) => a.k - b.k);                         // one fillStyle change per tint
    dirty = false;
  }

  function launch() {                        // from the upper sky, down and to the right
    meteor = {x: Math.random() * w * 0.7, y: Math.random() * (h - hz) * 0.35, vx: 480 + Math.random() * 160, vy: 140 + Math.random() * 60, life: 0, max: 0.9};
  }

  function draw(t, dt) {
    ctx.clearRect(0, 0, w, h);
    let k = -1;
    for (const s of stars) {
      if (s.k !== k) { k = s.k; ctx.fillStyle = FILLS[k]; }
      ctx.globalAlpha = reduce ? 0.75 : 0.3 + 0.7 * (0.5 + 0.5 * Math.sin(t * s.tw + s.ph));
      ctx.fillRect(s.x, s.y, s.s, s.s);
    }
    ctx.globalAlpha = 1;
    if (reduce) return;
    if (!meteor) { nextMeteor -= dt; if (nextMeteor <= 0) { launch(); nextMeteor = 7 + Math.random() * 8; } }
    if (meteor) {
      const m = meteor;
      m.life += dt; m.x += m.vx * dt; m.y += m.vy * dt;
      const a = Math.max(0, 1 - m.life / m.max), tx = m.x - m.vx * 0.14, ty = m.y - m.vy * 0.14;
      const g = ctx.createLinearGradient(m.x, m.y, tx, ty);
      g.addColorStop(0, `rgba(255,255,255,${a.toFixed(3)})`); g.addColorStop(1, 'rgba(255,120,190,0)');
      ctx.strokeStyle = g; ctx.lineWidth = 1.4; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(m.x, m.y); ctx.lineTo(tx, ty); ctx.stroke();
      if (m.life >= m.max) meteor = null;
    }
  }

  function frame(now) {
    if (document.hidden || embedded()) { looping = false; return; }   // resumes on visibilitychange or when the class changes
    // 2026-12-27 SMOOTH: the next picture is asked for when it is due (30 a second). Asking at every picture of the screen and skipping most of them woke the whole page
    // 240 times a second on a fast screen, and every other movement of it with it.
    if (!reduce) setTimeout(() => requestAnimationFrame(frame), 30);
    else looping = false;
    if (dirty) build();
    const dt = Math.min(0.1, last ? (now - last) / 1000 : 0);
    last = now;
    draw(now / 1000, dt);
  }

  function start() { if (looping || document.hidden || embedded()) return; looping = true; last = 0; requestAnimationFrame(frame); }

  window.addEventListener('resize', () => { dirty = true; if (reduce) start(); }, {passive: true});   // rebuilt in the next frame
  document.addEventListener('visibilitychange', () => { if (!document.hidden) start(); });   // reduced motion: one still frame
  if (window.MutationObserver) new MutationObserver(() => start()).observe(root, {attributes: true, attributeFilter: ['class']});   // the embedded look ended
  start();
})();
