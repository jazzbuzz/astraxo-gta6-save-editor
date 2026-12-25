'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// The 3D figure of ui/stage3d.js breathes a little (2026-12-23, CHARACTER-STUDIO-PLAN: "the body breathes and moves a little, can be turned
// off"). Load as a classic script after ui/stage3d.js; the stage calls start(stage) once its body shows and panel(stage, el) when View settings
// is drawn. The chest and the collar bones turn by less than a degree, slowly (one breath in about 4.5 s), drawn at most 12 times a second,
// only while the figure is on screen, the page is seen, nothing else changes the body, the user's system does not ask for reduced motion,
// and the switch in View settings is on (kept in this browser). Clothes and tattoos follow the bones by themselves, strands of hair by ride().
//
//   start(stage)    begins (once per stage; it ends by itself when the stage is gone)
//   panel(stage, el) the switch "The figure breathes" in View settings
//   still(stage)    the bones without the breath of now, until the next one
//   on() / set(on)  the switch (localStorage 'astra.stage3d.breathe', default on)
(function () {
  if (window.Stage3DBreathe) return;
  const KEY = 'astra.stage3d.breathe', FPS = 12, PERIOD = 4500;
  // bone -> [axis 'x' | 'z' in the figure's frame, degrees at the top of a breath]; the chest lifts, the shoulders rise a hair
  const MOVE = [['SKEL_Spine5', 'x', -0.55], ['SKEL_Spine6', 'x', -0.45], ['SKEL_L_Clavicle', 'z', 0.9], ['SKEL_R_Clavicle', 'z', -0.9]];
  // 2026-12-24 FRAME (the NPC Editor's Alive, ui/npc-editor.js): besides breathing the weight goes slowly from one leg to the other and the head turns
  // now and then: [bone, axis 'x' | 'y' | 'z', degrees at the far end, the time of one whole move in ms]; the move goes both ways (-1 .. 1)
  const ALIVE = [['SKEL_Pelvis', 'z', 1.6, 7400], ['SKEL_Spine2', 'z', -1.1, 7400], ['SKEL_Neck1', 'y', 4.5, 11300], ['SKEL_Head', 'y', 5.5, 11300], ['SKEL_Head', 'x', 1.2, 8900]];
  const AKEY = 'astra.stage3d.alive';
  let alive = (() => { try { return localStorage.getItem(AKEY) === '1'; } catch { return false; } })();
  function setAlive(x) { alive = !!x; try { localStorage.setItem(AKEY, alive ? '1' : '0'); } catch { /* this session only */ } for (const f of listeners) f(); }
  const REDUCED = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const states = new WeakMap();
  function on() { try { return localStorage.getItem(KEY) !== '0'; } catch { return true; } }
  function set(x) { try { localStorage.setItem(KEY, x ? '1' : '0'); } catch { /* this session only */ } for (const f of listeners) f(); }
  const listeners = new Set();
  const words = () => (window.Stage3DCos && window.Stage3DCos.words ? window.Stage3DCos.words() : {});
  // is the figure seen: the page shown, the stage in the document with a size, a part of it inside the window
  function seen(stage) {
    if (typeof document !== 'undefined' && document.hidden) return false;
    const el = stage.root; if (!el || !el.isConnected) return false;
    const r = el.getBoundingClientRect ? el.getBoundingClientRect() : null; if (!r || r.width < 2 || r.height < 2) return false;
    const H = window.innerHeight || 0, W = window.innerWidth || 0;
    return r.bottom > 0 && r.right > 0 && (!H || r.top < H) && (!W || r.left < W);
  }
  // 2026-12-25 the strands of hair, beards, brows and lashes hang on no bone (they are laid on the head as it stands): with Alive on they stood still while the head turned
  // under them, up to 10 degrees. Every such piece gets the very turn of the head, from the head as the pose has it; off again with the bones (rest)
  const loose = o => { for (let p = o; p; p = p.parent) if (p.isBone) return false; return true; };
  function strands(v) {
    const out = [];
    for (const x of v.slots ? v.slots.values() : []) {
      const r = x && x.root; if (!r || typeof r.traverse !== 'function' || x.hidden || !loose(r)) continue;
      let k = x.s3dLines; if (!k || k.root !== r) { let line = false, skin = false; r.traverse(o => { if (o.isLineSegments2) line = true; else if (o.isSkinnedMesh) skin = true; }); x.s3dLines = k = {root: r, on: line && !skin}; }
      if (k.on) out.push(r);
    }
    return out;
  }
  function ride(stage, s, head) {
    const v = stage.v, THREE = stage.THREE, L = strands(v); if (!L.length) { s.rode?.clear?.(); return; }
    v.base.root.updateWorldMatrix(true, true);
    const M = head.matrixWorld.clone().multiply(s.head.clone().invert()), up = new THREE.Matrix4(); s.rode ||= new Set();
    for (const r of L) {
      r.updateMatrix(); up.identity(); if (r.parent) { r.parent.updateWorldMatrix(true, false); up.copy(r.parent.matrixWorld); }
      r.matrix.premultiply(up.clone().invert().multiply(M).multiply(up)); r.matrixAutoUpdate = false; r.updateMatrixWorld(true); s.rode.add(r);
    }
  }
  function unride(s) { for (const r of s.rode || []) { r.matrixAutoUpdate = true; r.updateMatrix(); r.updateMatrixWorld(true); } s.rode?.clear?.(); }
  // the turn of one breath on the bones: each bone's own rest of now (what the stage set) times a small turn about the figure's axis
  function apply(stage, s, k, now) {
    const v = stage.v, THREE = stage.THREE, B = v && v.base && v.base.bones; if (!B) return false;
    let moved = false;
    // (2026-12-24 Alive: the moves of one bone add up; the rest of each bone is taken once per drawing)
    const list = MOVE.map(([name, ax, deg]) => [name, ax, deg * k]);
    if (alive && now != null) for (const [name, ax, deg, ms] of ALIVE) list.push([name, ax, deg * Math.sin((now - s.t0) / ms * 2 * Math.PI)]);
    // 2026-12-24 a garment whose file has another rest for a bone wears its own copy of it (viewer3d.js bindToBase, sgGrafted): the copy takes
    // the same turn. Without it trousers stood still while the hips in them swayed: the skin came through, up to 2.6 cm off at the feet
    const copies = new Map(list.map(([name]) => [name, []]));
    for (const x of v.slots ? v.slots.values() : []) for (const b of (x.root && x.root.userData && x.root.userData.sgGrafted) || []) if (copies.has(b.name) && b.parent && b !== B.get(b.name)) copies.get(b.name).push(b);
    const fresh = new Set(), all = list.flatMap(([name]) => [B.get(name), ...copies.get(name)]).filter(Boolean), head = B.get('SKEL_Head');
    // every bone as the pose has it first (the stage set a new pose meanwhile: that is the rest now), and the head there
    let anew = !s.head;
    for (const b of all) if (!fresh.has(b)) {
      let x = s.bones.get(b); if (!x || !b.quaternion.equals(x.set)) { x = {base: b.quaternion.clone(), set: b.quaternion.clone()}; s.bones.set(b, x); anew = true; }
      b.quaternion.copy(x.base); fresh.add(b);
    }
    if (head && (anew || s.of !== head)) { v.base.root.updateWorldMatrix(true, true); s.head = head.matrixWorld.clone(); s.of = head; }
    for (const [name, ax, turn] of list) for (const b of [B.get(name), ...copies.get(name)]) {
      if (!b) continue;
      const x = s.bones.get(b);
      const a = THREE.MathUtils.degToRad(turn), q = new THREE.Quaternion();
      // the axis in the bone's parent space: the figure's own x (left-right) or z (front-back)
      const world = new THREE.Vector3(ax === 'x' ? 1 : 0, ax === 'y' ? 1 : 0, ax === 'z' ? 1 : 0), pq = new THREE.Quaternion();
      if (b.parent) b.parent.getWorldQuaternion(pq); const rq = v.base.root.getWorldQuaternion(new THREE.Quaternion());
      world.applyQuaternion(rq).applyQuaternion(pq.invert());
      q.setFromAxisAngle(world.normalize(), a);
      b.quaternion.copy(q.multiply(b.quaternion)); x.set.copy(b.quaternion); moved = true;
    }
    for (const [b, x] of s.bones) if (!fresh.has(b)) { if (b.quaternion.equals(x.set)) b.quaternion.copy(x.base); s.bones.delete(b); }   // (Alive switched off, a piece taken off)
    if (head) ride(stage, s, head);
    return moved;
  }
  function rest(stage, s) {
    for (const [b, x] of s.bones) if (b.quaternion.equals(x.set)) b.quaternion.copy(x.base);
    s.bones.clear(); s.head = null; unride(s);
  }
  function start(stage) {
    if (!stage || states.has(stage)) return;
    const s = {bones: new Map(), timer: 0, t0: performance.now(), moving: false};
    states.set(stage, s);
    const tick = () => {
      s.timer = 0;
      if (stage.disposed || !stage.v) { listeners.delete(again); return; }
      const go = on() && !REDUCED() && seen(stage) && stage.shown && !stage.mute && !stage.changing && !stage.basing;
      if (go) {
        const k = (1 - Math.cos((performance.now() - s.t0) / PERIOD * 2 * Math.PI)) / 2;   // 0 .. 1 .. 0
        try { if (apply(stage, s, k, performance.now())) { stage.v.render(); s.moving = true; } } catch { rest(stage, s); }
        s.timer = setTimeout(tick, 1000 / FPS);
      } else {
        if (s.moving) { rest(stage, s); s.moving = false; try { stage.v.render(); } catch { /* drawn later */ } }
        s.timer = setTimeout(tick, 700);                    // asleep: a look now and then (nothing is drawn)
      }
    };
    const again = () => { if (!s.timer) return; clearTimeout(s.timer); s.timer = 0; tick(); };
    listeners.add(again);
    s.timer = setTimeout(tick, 1000);
  }
  // the bones as the pose has them, without the breath of now (the next breath turns them again): for what is worked out from the body as it stands (the hair on it,
  // 2026-12-25: the same body gives the same places, so a hair laid once is found again)
  function still(stage) { const s = states.get(stage); if (s && s.bones.size) { rest(stage, s); stage.v?.base?.root?.updateMatrixWorld?.(true); } }
  function panel(stage, P) {
    if (!P || typeof document === 'undefined') return;
    const W = words(), b = document.createElement('button'), t = document.createElement('span'), k = document.createElement('span');
    b.type = 'button'; b.className = 's3d-line'; b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', String(on())); b.dataset.set = 'breathe';
    t.textContent = W.breathe || 'The figure breathes'; k.className = 's3d-tog';
    b.append(t, k);
    b.addEventListener('click', () => { set(!on()); b.setAttribute('aria-checked', String(on())); });
    P.append(b);
  }
  // alive() -> on or off; alive(on): the weight and the head move too (kept in this browser, off at first)
  const aliveFn = x => { if (x === undefined) return alive; setAlive(x); return alive; };
  window.Stage3DBreathe = {start, panel, on, set, still, alive: aliveFn, _t: {apply, rest, seen, MOVE, ALIVE, states}};
})();
