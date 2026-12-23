// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// The page rests (2026-12-22, the owner: "why are you using like 100% of the CPU?"). The endless decorations (glows, shines, turning
// rings, the night sky) kept a whole processor core busy on a fast screen: 0.94 of a core at 186 pictures a second, 0.09 without them.
// After 20 seconds without mouse, keys, wheel or touch they stand still where they are; the first move starts them again.
// Only the decorations named here ever stop. Whatever is not named (loading, copying, waiting, a new one) goes on, so nothing that
// is at work can look stuck.
(() => {
  const LOOK = new Set(('abGlow chevBob chevRing cmPing cmSheen dcbob dclive dcshine dcwFloat dcwPulse dcwRing dcwStar dcwText ddHotDot ddHotFrame ddHotGlow docCta doneBreath '
    + 'doneTwinkle ecatGlow faBill faBob faBreath faClip faCoin faDrive faDrop faEcg faGrid faLid faPing faPlus faPt faRack faRise faShim faSlide faSpin faSway faSweep faSwing faZoom '
    + 'frGlow frTwinkle frWaveA frWaveB glowSpin guidePulse headlight keyChipPulse keyHereNudge libRing libText maxSheen mbGlow mbWave mnyCoin mnySway mnySway2 mnySweep mnyWave moreGlow '
    + 'npShine npSpark npWiggle ozGlow ps5Aura ps5Float ps5Floor ps5Sheen qrGlow ringSpin scEdge sdBeat sdEcg sdGlow sdPing sdShine sdSpin sfGlow shxGlow shxRing siGlow swName toolGlow '
    + 'tsBubble tsGlow tsKnob tsNeedle tsPulse tsTurn tzCall tzPulse tzSpin wnGlow').split(' '));
  const AFTER = 20000, LOOKS = 4000, doc = window.document, root = doc.documentElement; let last = Date.now(), held = new Set(), resting = false;
  const still = () => { for (const a of doc.getAnimations()) if (LOOK.has(a.animationName) && a.playState === 'running') { a.pause(); held.add(a); } };
  const rest = () => { resting = true; root.classList.add('resting'); still(); };                        // galaxy.js watches the class
  const wake = () => { last = Date.now(); if (!resting) return; resting = false; root.classList.remove('resting'); for (const a of held) if (a.playState === 'paused') a.play(); held = new Set(); };
  const look = () => { if (doc.hidden) return; if (resting) still(); else if (Date.now() - last >= AFTER) rest(); };   // resting: what the page drew since then too
  if (typeof doc.getAnimations !== 'function') return;                                                      // a browser without it: as before
  for (const e of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart']) window.addEventListener(e, wake, {passive:true, capture:true});
  window.addEventListener('focus', wake); window.setInterval(look, LOOKS);
  window.PageRest = {LOOK, wake, look, state:() => ({resting, held:held.size})};
})();
