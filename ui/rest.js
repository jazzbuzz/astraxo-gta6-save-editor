// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// The page rests (2026-12-22, the owner: "why are you using like 100% of the CPU?"). The endless decorations (glows, shines, turning
// rings, the night sky) kept a whole processor core busy on a fast screen: 0.94 of a core at 186 pictures a second, 0.09 without them.
// After 20 seconds without mouse, keys, wheel or touch they stand still where they are; the first move starts them again.
// Only the decorations named here ever stop. Whatever is not named (loading, copying, waiting, a new one) goes on, so nothing that
// is at work can look stuck.
(() => {
  const LOOK = new Set(('abGlow chipRun glowPulse ddHotRun chevBob chevRing cmPing cmSheen dcbob dclive dcshine dcwFloat dcwPulse dcwRing dcwStar dcwText ddHotDot docCta doneBreath '
    + 'doneTwinkle ecatGlow faBill faBob faBreath faClip faCoin faDrive faDrop faEcg faGrid faLid faPing faPlus faPt faRack faRise faShim faSlide faSpin faSway faSweep faSwing faZoom '
    + 'frGlow frTwinkle frWaveA frWaveB glowSpin guidePulse headlight keyChipPulse keyHereNudge libRing libText maxSheen mbGlow mbWave mnyCoin mnySway mnySway2 mnySweep mnyWave moreGlow '
    + 'npShine npSpark npWiggle ozGlow ps5Aura ps5Float ps5Floor ps5Sheen qrGlow ringSpin scEdge sdBeat sdEcg sdGlow sdPing sdShine sdSpin sfGlow siGlow swName toolGlow '
    + 'tsBubble tsGlow tsKnob tsNeedle tsPulse tsTurn tzCall tzPulse tzSpin wnGlow').split(' '));
  const AFTER = 20000, LOOKS = 4000, doc = window.document, root = doc.documentElement; let last = Date.now(), held = new Set(), resting = false;
  const still = () => { for (const a of doc.getAnimations()) if (LOOK.has(a.animationName) && a.playState === 'running') { a.pause(); held.add(a); } };
  const rest = () => { resting = true; root.classList.add('resting'); still(); };                        // galaxy.js watches the class
  // 2026-12-27 SMOOTH (the owner: "buttery smooth"): only what is in view moves. What stands past the edges of the window gets no layer of the graphics card, so the page itself
  // had to move it on every picture of the screen: one Trial label 6,000 px further down kept 14% of a processor core busy, and every click waited behind it.
  const met = new WeakSet(), ofEl = new WeakMap(), away = new WeakSet();
  const eyes = typeof window.IntersectionObserver !== 'function' ? null : new window.IntersectionObserver(list => { for (const e of list) for (const a of ofEl.get(e.target) || []) {
    if (!e.isIntersecting) { if (a.playState === 'running') { a.pause(); away.add(a); } }
    else if (away.has(a)) { away.delete(a); if (resting) held.add(a); else if (a.playState === 'paused') a.play(); } } }, {rootMargin:'200px'});
  const meet = () => { if (!eyes || doc.hidden) return; for (const a of doc.getAnimations()) { if (met.has(a) || a.effect?.getTiming?.().iterations !== Infinity) continue; met.add(a);
    const el = a.effect.target; if (!el) continue; ofEl.set(el, [...(ofEl.get(el) || []).filter(x=>x.playState !== 'idle'), a]); eyes.unobserve(el); eyes.observe(el); } };
  let soon = 0; const meetSoon = () => { window.clearTimeout?.(soon); soon = window.setTimeout?.(meet, 350); };      // (after a click the page has drawn something new)
  // 2026-12-27 SMOOTH: behind an open window nothing moves (page: what stands behind it, null: it is free again). It was a style rule for every part of the page
  let back = new Set(), hind = null; const behind = page => { hind = page; if (!page) { for (const a of back) if (a.playState === 'paused') { if (resting) held.add(a); else if (!away.has(a)) a.play(); } back = new Set(); return; }
    for (const a of doc.getAnimations()) if (a.playState === 'running' && a.effect?.target && page.contains(a.effect.target)) { a.pause(); back.add(a); } };
  const wake = () => { last = Date.now(); if (!resting) return; resting = false; root.classList.remove('resting'); for (const a of held) if (a.playState === 'paused') { if (hind?.contains?.(a.effect?.target)) back.add(a); else a.play(); } held = new Set(); };
  const look = () => { if (doc.hidden) return; meet(); if (resting) still(); else if (Date.now() - last >= AFTER) rest(); };   // resting: what the page drew since then too
  if (typeof doc.getAnimations !== 'function') return;                                                      // a browser without it: as before
  for (const e of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart']) window.addEventListener(e, wake, {passive:true, capture:true});
  if (eyes) { for (const e of ['pointerup', 'keyup']) window.addEventListener(e, meetSoon, {passive:true, capture:true}); meetSoon(); }
  window.addEventListener('focus', wake); window.setInterval(look, LOOKS);
  window.PageRest = {LOOK, wake, look, behind, state:() => ({resting, held:held.size})};
})();
