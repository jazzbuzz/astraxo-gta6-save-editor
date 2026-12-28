// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 the owner's first try of the Character Studio on his PC (ui/look-builder.js, ui/look-wear.js, ui/studio.js).
// ui/selftest.cjs calls it with its harness:
//   const studioFaceChecks = () => require('./selftest.studio2.cjs')({createHarness, check, Element, STUDIO_JS, handOver});
// What is checked: 1. a click on a box opens its shelf and no card, the dots and the right click open the card, a press elsewhere and Escape close it;
// 2. Lock view: nothing the page does moves the camera, the view buttons do, kept after a restart, the same part of another body in the picture, the
// photo of My looks is the whole figure; 3. the x on the name of whoever is on (picked, from IDs, on in the save, one no card knows, a part of a
// person) and its Undo; 4. a person the figure has no 3D model of; what stays on from before (nextNow, staysOver) and nothing over the Demon;
// 5. hairstyles without a 3D model in a closed group at the end, the headbands left out; 6. another colour of a piece says nothing; 7. Face: faces
// first, then Masks, Make-up, Teeth, only the face goes on; the eye colours in their own category Eyes; 8. the words in ten languages, the styles for touch screens
const fs = require('fs'), path = require('path');
module.exports = async function studioFaceChecks({createHarness, check, Element, STUDIO_JS, handOver}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim(), read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'npc-parts.locales.js', 'npc-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], LOCK = 'axo.lookBuilder.camLock.v1';
  const three = require('node:url').pathToFileURL(path.join(__dirname, 'vendor', 'three', 'build', 'three.module.min.js')).href, THREE = await import(three);

  // a stage as ui/stage3d.js has it, as far as the camera goes: framed again for each body, the bars over it take a part of its height
  function stage(log) {
    const cam = new THREE.PerspectiveCamera(30, .9, .1, 100), at = new THREE.Vector3(), V = (x, y, z) => new THREE.Vector3(x, y, z);
    const g = {THREE, shown:true, mine:false, bars:.2, body:{h:1.72, w:.7, d:.4}, v:{base:{}, view:V(.32, .06, 1).normalize(), camera:cam, controls:{target:at, update() {}}, home:null, render() { log.drawn = (log.drawn || 0) + 1; }}, draw() {},
      bodyBox() { const b = g.body; return new THREE.Box3(V(-b.w / 2, 0, -b.d / 2), V(b.w / 2, b.h, b.d / 2)); },
      homeAt(c, s) { const t = Math.tan(Math.PI / 12), d = Math.max(s.y * .53 / (t * (1 - g.bars)), s.x * .62 / (t * cam.aspect)) + s.z / 2; at.copy(c); cam.position.copy(c).addScaledVector(g.v.view, d); g.v.home = {target:c.clone(), position:cam.position.clone()}; },
      frameAgain() { const b = g.bodyBox(); g.homeAt(b.getCenter(V()), b.getSize(V())); },
      here() { const s = new THREE.Spherical().setFromVector3(cam.position.clone().sub(at)); return {target:at.clone(), radius:s.radius, phi:s.phi, theta:s.theta}; },
      viewPose:() => ({target:g.v.home.target.clone(), position:g.v.home.position.clone()}),
      // where a height of the body (a share of it) stands in the picture, and how big the whole body is there: what the user sees
      look() { cam.lookAt(at); cam.updateMatrixWorld(true); cam.updateProjectionMatrix(); const y = k => V(0, g.body.h * k, 0).project(cam).y; return [y(0), y(.5), y(1)].map(x=>Math.round(x * 1e4) / 1e4); }};
    return g;
  }
  // one studio of the demo (its first save, Lucia). row: more fields for her row (who is on now); models: false: no 3D at all, else what the figure
  // has: {npc: the people, hair: the hairstyles it does NOT have}; state: a change to the demo's state before the page reads it
  async function make({row = null, models = false, store = [], state = null} = {}) {
    const kept = new Map([...(models ? [['astra.stage3d.on', '1']] : []), ...store]);
    const g = createHarness(true, kept, false, '&ch=3', false, [], [...STUDIO_JS.filter(f=>!CS.includes(f)), ...CS]), sb = g.sandbox, log = {views:[], looks:[]}; g.language('en');
    sb.requestIdleCallback = () => {}; g.doc.createElement = tag=>new Element(tag, {}, g.doc);
    const D = sb.SaveDemo; if (row || state) sb.SaveDemo = {...D, create:id=>{ const f = {...D.create(id)}; f.state = JSON.parse(JSON.stringify(f.state)); const r = f.state.slots?.[0]?.items?.find(i=>i.kind === 'characters' && i.inv === 0); if (r && row) Object.assign(r, row); state?.(f.state); return f; }};
    if (models) {
      const st = {stage:stage(log), on() { return st; }, mount() { return st; }, dispose() {}, setLook(who, list, o) { log.looks.push({who, items:list.map(p=>p.item), npc:o?.npc || ''}); return Promise.resolve({ok:true}); }, setBody:()=>Promise.resolve({ok:true}), setInk:()=>Promise.resolve(), hide() {}, glow() {},
        view(name, how) { log.views.push([name, how]); }, turn() {}, big() {}, photo() { log.photo = st.stage.look(); return Promise.resolve(null); }};
      sb.Stage3D = {choice:()=>true, enabled:()=>true, setEnabled() {}, words:()=>({}), hasModel:(who, id)=>!(models.hair || []).includes(id), isSimilar:()=>false, thumbImg:()=>'', faceUrl:()=>'', thumb:()=>Promise.reject(Object.assign(new Error('none'), {code:'none'})), thumbCancel() {}, thumbClose() {},
        npcInfo:()=>null, npcLooks:()=>Promise.resolve(new Map((models.npc || []).map(id=>[id, {}]))), hasNpc:()=>null, eyePic:()=>'', look3d:()=>undefined, free() {}, live:()=>({all:0}), tools:{}, create:()=>st}; log.st = st; }
    g.scenario('clothing_names'); await settle(); g.click('#cat-lookbuilder'); await settle();
    const S = sb.LookBuilder._state; for (let k = 0; k < 40 && !S.wear[0]?.C?.map; k++) await settle(); await settle();
    const Q = s=>g.root.querySelector(s), QA = s=>g.root.querySelectorAll(s);
    const force = async (action, data = {}) => { g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc)); await settle(); };
    const fire = (type, el, more = {}) => { const ev = {type, target:el, stopped:0, preventDefault() { ev.stopped++; }, stopPropagation() {}, ...more}; for (const fn of g.doc.listeners[type] || []) fn(ev); return ev; };
    const press = async el => { fire('pointerdown', el); fire('click', el); await settle(); };                 // (a real press as the document hears it; the page's own click is g.click)
    const box = id => { const b = Q('#lkg-b-' + id); return b && (b.closest('.lkg-box') || null); }, has = (el, c) => String(el?.attrs.class || '').split(/\s+/).includes(c);
    return {g, S, LB:sb.LookBuilder, Q, QA, force, fire, press, box, has, log, sb, kept, hand:() => handOver(g, settle), ch:() => S.h.ch(), rl:() => txt(Q('#review-list')), kinds:() => QA('#sto-khead .sto-kinds').slice(0, 1).flatMap(x=>x.querySelectorAll('.sto-kind')).map(b=>b.attrs['data-slot'] || b.attrs['data-host'] || b.attrs['data-lb'] || b.attrs['data-action']),
      tiles:() => QA('#lkb-grid .lkb-tile').map(t=>t.querySelector('.lkb-pick')?.attrs), W:sb.LookBuilder.words('en'), pieces:() => (sb.LookBuilder.figure(S.h, 0)?.pieces || []).map(p=>p.item)};
  }
  const chipX = X => X.Q('#lkb-person-off');

  // ---- 1. boxes without a pop-up (the owner: "Whenever I click on something, I get this like copy code, take off, lock ... how can we fix it so it doesn't keep popping out")
  { const X = await make(), {g, S, LB, Q, fire, press, box, has} = X;
    g.click('#lkg-b-shoes'); await settle();
    check(!Q('#lkg-card') && !S.gear && /^w:shoes/.test(S.slot) && has(box('shoes'), 'sel') && Q('#sto-app').attrs['data-cat'] === 'shoes', 'Boxes: a click on the Shoes box opens the shoes shelf and marks the box, nothing pops up', [S.gear, S.slot, box('shoes')?.attrs.class]);
    check(LB.at.boxNow() === 'shoes', '... and a pasted code goes to that box', LB.at.boxNow());
    g.click('#lkg-b-shoes'); await settle();
    check(!Q('#lkg-card') && has(box('shoes'), 'sel'), '... a second click opens no card either');
    g.click('#lkg-b-hat'); await settle();
    check(!Q('#lkg-card') && has(box('hat'), 'sel') && !has(box('shoes'), 'sel') && X.QA('.lkg-box.sel').length === 1 && LB.at.boxNow() === 'hat', '... one box is marked at a time', LB.at.boxNow());
    await X.force('csGo', {cat:'tops'});
    check(!X.QA('.lkg-box.sel').length && LB.at.boxNow() === '', '... another category: no box is marked, a pasted code goes where it belongs');
    // 2026-12-23 (the owner: "make them more functional ... a small X on top ... there will be like a plus button ... 3 dots, yes, down below"; "remove the body from the tabs")
    const boxes = X.QA('.lkg-box'), full = boxes.filter(b=>has(b, 'on')), empty = boxes.filter(b=>!has(b, 'on')), OWN = ['hair', 'eyes'], idOf = b => b.attrs.id.replace('lkg-', '');
    check(boxes.length === 21 && !boxes.some(b=>idOf(b) === 'body') && full.length > 3 && boxes.every(b=>b.querySelector('.lkg-m')?.attrs['aria-label']), 'Boxes: 21 for Lucia, no Body box; each has its three dots for the card', [boxes.length, full.length, X.QA('.lkg-m').length]);
    check(full.every(b=>!!b.querySelector('.lkg-x') !== OWN.includes(idOf(b)) && !b.querySelector('.lkg-plus')) && empty.length > 3 && empty.every(b=>b.querySelector('.lkg-plus') && !b.querySelector('.lkg-x')), 'Boxes: a worn one has its x (the own hair and eyes can’t come off), an empty one its plus', [full.map(idOf), empty.map(idOf)]);
    g.click('#lkg-m-legs'); await settle();
    check(Q('#lkg-card') && S.gear === 'legs' && LB.at.boxNow() === 'legs', 'Boxes: the dots open the card', S.gear);
    await press(Q('#lkg-card').querySelector('input') || Q('#lkg-card'));
    check(Q('#lkg-card') && S.gear === 'legs', '... work in it keeps it open (the paste field)');
    fire('pointerdown', Q('#lkg-card')); fire('click', Q('#sto-khead')); await settle();
    check(Q('#lkg-card'), '... a press that began in it keeps it open too, wherever it ends (marking its code with the mouse)');
    await press(Q('#sto-khead'));
    check(!Q('#lkg-card') && !S.gear, '... a press anywhere else closes it', S.gear);
    const ev = fire('contextmenu', Q('#lkg-b-glasses')); await settle();
    check(ev.stopped === 1 && Q('#lkg-card') && S.gear === 'glasses', 'Boxes: a right click opens the card, not the browser’s menu', [ev.stopped, S.gear]);
    fire('keydown', Q('#lkg-b-glasses'), {key:'Escape'}); await settle();
    check(!Q('#lkg-card') && !S.gear, '... Escape closes it', S.gear);
    // the x takes the piece off, the box is empty then with its plus; the plus opens that place; one Undo puts the piece on again
    { const was = JSON.stringify(S.look[0]), h0 = S.hist[0].length, x = Q('#lkg-legs .lkg-x'), n0 = X.pieces().length; await X.force('csGo', {cat:'hair'}); g.dispatch('click', Q('#lkg-legs .lkg-x')); await settle();
      check(x && !has(box('legs'), 'on') && box('legs').querySelector('.lkg-plus') && !box('legs').querySelector('.lkg-x') && X.pieces().length === n0 - 1 && S.hist[0].length === h0 + 1, 'Boxes: the x takes the piece off, the box has a plus then', [box('legs')?.attrs.class, X.pieces().length, n0]);
      g.click('#lkg-b-legs'); await settle(); check(/^w:bottoms/.test(S.slot) && has(box('legs'), 'sel'), 'Boxes: the plus opens that place', S.slot);
      await X.force('lkbUndo'); check(JSON.stringify(S.look[0]) === was && has(box('legs'), 'on'), '... one Undo puts the piece on again', S.look[0].off); }
    // several pieces in one box: the x takes all of them off at once, one Undo brings all back
    { const map = S.wear[0].C.map, all = [...map.values()].filter(x=>/^jewellery/.test(x.t.cat) && !x.v.why && !x.v.npcw && !x.v.allow && x.v.o !== 'no'), seen = {}; for (const x of all) { const b = LB.at.boxOf(S.h, 0, x.v.id); (seen[b] ||= new Map()).set(x.t.slot || x.t.k, x); }
      const g2 = Object.keys(seen).find(k=>seen[k].size > 1 && !has(box(k), 'on')), two = g2 ? [...seen[g2].values()].slice(0, 2) : []; for (const x of two) await X.force('lkbWear', {id:x.v.id});
      if (g2 && S.look[0].wear.length > 1) { const b = box(g2), xx = b.querySelector('.lkg-x'), h1 = S.hist[0].length, was = JSON.stringify(S.look[0]);
        check(txt(b.querySelector('.lkg-n')) === '2' && xx?.attrs['data-action'] === 'lkbGearOff' && two.every(x=>xx.attrs.title.includes(x.t.name)), 'Boxes: two pieces in one box: the number, and one x that names both', [g2, xx?.attrs]);
        g.dispatch('click', xx); await settle(); check(!has(box(g2), 'on') && !S.look[0].wear.length && S.hist[0].length === h1 + 1, '... pressed: both are off, in one step', [S.look[0].wear, S.hist[0].length - h1]);
        await X.force('lkbUndo'); check(JSON.stringify(S.look[0]) === was, '... one Undo brings both back'); await X.force('lkbClear'); }
      else console.log('  (the demo has no box with two pieces at two places: the x of several is checked with the piercings)'); }
    // Body sliders: no box, a button under the figure that opens our own Body Sliders
    const bb = Q('#lkb-stagebox #lkb-body'); check(bb && bb.attrs['data-action'] === 'lkbBody' && txt(bb).includes('Body Sliders'), 'Body sliders: a button under the figure', bb && txt(bb));
    if (bb) { g.dispatch('click', bb); await settle(); check(!!Q('#ecat-pane-bodyed') && !Q('#lkb-app'), '... it opens our Body Sliders', !!Q('#ecat-pane-bodyed')); g.click('#cs-back'); await settle(); await settle(); }
    // a piece with colours: the card stays open for a colour and for Lock, which stands beside the other buttons; and no "took the place" for a colour (6.)
    const t = [...new Set([...S.wear[0].C.map.values()].map(x=>x.t))].find(t=>t.v.filter(v=>!v.why && !v.npcw && !v.allow && v.o !== 'no').length > 1 && /shoes|bottoms|tops/.test(t.cat)), vs = t?.v.filter(v=>!v.why && !v.npcw && !v.allow && v.o !== 'no') || [];
    if (t) { await X.force('lkbWear', {id:vs[0].id}); const gd = X.QA('.lkg-box').map(b=>b.querySelector('.lkg-b')).find(b=>String(b.attrs.title).includes(t.name))?.attrs['data-g'];
      check(!/took the place/.test(txt(Q('#lkb-build')) + txt(Q('#lkb-stagebox'))) || S.msg, 'Boxes: a piece picked', gd);
      g.click('#lkg-m-' + gd); await settle(); const lock = Q('#lkg-card .lkg-acts [data-action="lkbLock"]'), sw = X.QA('#lkg-card .lkg-extra [data-action="lkbTone"]');
      check(lock && has(lock, 'lkb-btn') && Q('#lkg-card .lkg-acts [data-action="lkbTakeOff"], #lkg-card .lkg-acts [data-action="lkbWearDrop"], #lkg-card .lkg-acts .lkb-btn') && sw.length === vs.length, 'Boxes: Lock stands beside the card’s other buttons, the colours under them', [txt(Q('#lkg-card')).slice(0, 200), sw.length, vs.length]);
      if (lock) { fire('pointerdown', lock); g.dispatch('click', lock); fire('click', lock); await settle(); }
      check(Q('#lkg-card') && Q('#lkg-card .lkg-acts [data-action="lkbLock"]')?.attrs['aria-pressed'] === 'true', '... Lock pressed: on, the card stays');
      const other = X.QA('#lkg-card .lkg-extra [data-action="lkbTone"]').find(b=>b.attrs['aria-pressed'] !== 'true'); if (other) { fire('pointerdown', other); g.dispatch('click', other); fire('click', other); await settle(); }
      const on = (S.look[0].wear || []).map(k=>k[0]);
      check(other && Q('#lkg-card') && on.includes(other.attrs['data-to']) && !on.includes(vs[0].id) && !/took the place/.test(txt(g.root)), '... a colour pressed: that colour is on, the card stays, and nobody says it “took the place” of itself', [on, other?.attrs['data-to'], S.msg]);
      const third = vs.find(v=>v.id !== other?.attrs['data-to']); await X.force('lkbWear', {id:third.id});
      check(!/took the place/.test(txt(g.root)), 'Another colour picked on the shelf: no “took the place of” the same piece', S.msg); }
    else check(false, 'Boxes: the demo has no piece with two colours'); }

  // ---- 2. Lock view (the owner: "How can I lock my view like always outside? ... Whatever I click, it will always stay like stable")
  { const X = await make({models:{npc:['mandy', 'vicki']}}), {g, S, Q, force, log, has} = X, g0 = log.st.stage, btn = () => Q('#lkb-cam-lock');
    g0.frameAgain();
    // 2026-12-24 (the owner: "it always have to be on the body and lock view when he starts ... For the male and the female"): on and Body at the start
    check(btn() && btn().attrs['aria-pressed'] === 'true' && has(btn(), 'on') && txt(btn()) === X.W.camLocked && !btn().disabled && X.QA('.lkb-cam').at(-1) === btn() && S.cam === 'full' && has(Q('#lkb-cam-full'), 'on'), 'Lock view: its button is the last of the view buttons, ON at the start, and the view is Body', [txt(btn()), X.QA('.lkb-cam').length, S.cam]);
    g.click('#lkg-b-shoes'); await settle();
    check(!log.views.length, 'Lock view on at the start: a box does not move the camera', log.views);
    g.click('#lkb-cam-lock'); await settle();
    check(btn().attrs['aria-pressed'] === 'false' && txt(btn()) === X.W.camLock && X.kept.get(LOCK) === undefined, 'Lock view: one press switches it off (for this visit only: nothing kept in the browser)', [txt(btn()), X.kept.get(LOCK)]);
    g.click('#lkg-b-hat'); await settle(); g.click('#lkg-b-shoes'); await settle(); const free = log.views.length;
    check(free > 0 && log.views.every(v=>v[1] !== 'user'), 'Lock view off: a box turns the figure to its part, as before', log.views);
    g.click('#lkb-cam-lock'); await settle(); log.views.length = 0;
    check(btn().attrs['aria-pressed'] === 'true' && has(btn(), 'on') && txt(btn()) === X.W.camLocked && X.kept.get(LOCK) === undefined, 'Lock view: pressed again, it says so (nothing kept: every start is locked anyway)', [txt(btn()), X.kept.get(LOCK)]);
    for (const [a, d] of [['lkbGearGo', {g:'hat'}], ['lkbGear', {g:'shoes'}], ['csGo', {cat:'face'}], ['csGo', {cat:'shoes'}], ['csGo', {cat:'hair'}], ['lkbLook', {id:'mandy'}], ['lkbFaceOnly', {id:'vicki'}], ['csGo', {cat:'tattoos'}], ['lkbUndo', {}]]) await force(a, d);
    const slot = X.S.wear[0].C.slots?.find?.(s=>s.tiles?.length) || null, any = [...S.wear[0].C.map].find(([, x])=>!x.v.why && !x.v.npcw && x.t.cat === 'shoes'); if (any) await force('lkbWear', {id:any[0]});
    check(!log.views.length, 'Lock view on: boxes, categories, a person, a pair of shoes, Undo: nothing moves the camera', [log.views, !!slot]);
    await force('lkbCam', {cam:'face'});
    check(log.views.length === 1 && log.views[0].join() === 'face,user', '... a view button still does', log.views);
    // the stage frames the figure again by itself: heels (nothing moves), another body (the same part of it, as big), and back again
    const at = () => { const h = g0.here(); return [h.target.x, h.target.y, h.target.z, h.radius, h.phi, h.theta].map(x=>Math.round(x * 1e6) / 1e6).join(); };
    g0.v.camera.position.set(.6, .55, 1.4); g0.v.controls.target.set(0, .42, .02); const a0 = at(), see0 = g0.look(), Mandy = {h:1.72, w:.7, d:.4}, tall = {h:1.8, w:.74, d:.42}, giant = {h:2.6, w:1.4, d:.7};
    const body = b => { const was = g0.here(); g0.body = b; g0.frameAgain(was); };
    g0.bars = .33; g0.body = {...Mandy, h:1.8}; g0.frameAgain();
    check(at() === a0, 'Lock view: heels on: the camera stands where it was', [a0, at()]);
    g0.body = Mandy; g0.frameAgain(); body(tall); g0.bars = .1; const a1 = at(); body(Mandy);
    check(a1 === a0 && at() === a0, '... another person, whatever bars lie over the figure: it does not move', [a0, a1, at()]);
    const full = g0.viewPose(); g0.v.controls.target.copy(full.target); g0.v.camera.position.copy(full.position); const b0 = at(), f0 = g0.look(); body(giant); const f1 = g0.look();
    check(f0[0] > -1 && f0[2] < 1 && f1[0] > -1 && f1[2] < 1 && at() !== b0, '... the whole figure in the picture and a much bigger body comes: it steps back, nothing is cut', [f0, f1]);
    g0.bars = .33; body(Mandy); check(at() === b0, '... and with the first body again the view is just where it was', [b0, at()]);
    g0.v.camera.position.set(.6, .55, 1.4); g0.v.controls.target.set(0, .42, .02);
    // the photo of My looks: the whole figure, and the user's view back after it
    await force('lkbLook', {id:'mandy'}); log.photo = null; g.click('#lkb-save'); await settle(); await settle();
    check(log.photo && log.photo[0] > -1 && log.photo[2] < 1 && at() === a0 && (see0[2] > 1 || see0[0] < -1), 'Lock view: the photo kept in My looks shows the whole figure, the view on the page stays', [log.photo, see0, at() === a0]);
    await force('lkbCamLock'); log.views.length = 0; await force('csGo', {cat:'shoes'}); await force('lkbGearGo', {g:'hat'});
    check(log.views.length > 0 && X.kept.get(LOCK) === undefined, 'Lock view off again: the page turns the figure as before', log.views);
    // another person (Lucia -> Jason): the Body view again, the stage frames the new body itself while the user has not moved it; the lock stays as set
    log.views.length = 0; await force('lkbWho', {who:1});
    check(S.n === 1 && S.cam === 'full' && log.views.at(-1)?.join() === 'full,page' && S.fresh === true && btn().attrs['aria-pressed'] === 'false', 'Another person: the view goes to Body, the lock stays as the user set it', [S.n, S.cam, log.views, S.fresh]);
    await force('lkbCamLock'); g0.v.camera.position.set(.6, .55, 1.4); g0.v.controls.target.set(0, .42, .02); { const was = g0.here(); g0.body = tall; g0.frameAgain(was); }
    const home = g0.v.home, framed = g0.v.controls.target.distanceTo(home.target) + g0.v.camera.position.distanceTo(home.position) < 1e-6;
    check(framed && S.fresh === false, '... locked, the new body comes: it is framed whole as the stage does it (Body), once', [framed, S.fresh]);
    { const was = g0.here(), a2 = at(); g0.body = Mandy; g0.frameAgain(was); check(at() === a2, '... the next body after that: locked, the camera holds again', [a2, at()]); }
    await force('lkbWho', {who:0}); await force('lkbCam', {cam:'face'});
    check(S.fresh === false && S.cam === 'face', '... a view button pressed by the user: the stage no longer frames by itself', [S.fresh, S.cam]);
    const src = read('stage3d.js'), own = ['    frameAgain(was', '    homeAt(centre, size', '    here()', '    bodyBox()', '    viewPose(name'].filter(x=>!src.includes('\n' + x));
    check(!own.length && /this\.homeAt\(box\.getCenter\(/.test(src) && /this\.shown\b/.test(src), 'Lock view: the stage (ui/stage3d.js) still has what the lock holds on to: ' + own.join());
    const Y = await make({models:{npc:['mandy']}, store:[[LOCK, 'false']]}); Y.log.views.length = 0; await Y.force('csGo', {cat:'shoes'});
    check(Y.Q('#lkb-cam-lock').attrs['aria-pressed'] === 'true' && !Y.log.views.length && Y.S.cam === 'full', 'Lock view: on again at every start, Body, even with “off” kept from an older version', [Y.log.views, Y.S.cam]);
    Y.S.camLock = false; Y.S.cam = 'feet'; Y.LB.reset(); await Y.settle?.(); check(Y.S.camLock === true && Y.S.cam === 'full', 'Lock view: another save (reset): locked again and Body', [Y.S.camLock, Y.S.cam]); }

  // ---- 3. the x on the name (the owner: "Easy way to remove any NPC we switched"; "if I want to remove the demon, how can I remove the demon?")
  { const X = await make(), {g, S, Q, force, hand, ch} = X, say = (k, o) => String(X.W[k]).replace(/\{(\w+)\}/g, (m, x)=>o[x] ?? m);
    check(!chipX(X) && !Q('.lkb-facechip') && !X.has(X.box('face'), 'on'), 'The x on the name: nobody else is on: no name, no x', txt(Q('.lkb-facechip')));
    await force('lkbLook', {id:'mandy'}); await hand();
    check(txt(Q('.lkb-facechip')).startsWith('M Mandy') && chipX(X) && chipX(X).attrs.title.includes('Mandy') && ch().pick(0) === 'mandy' && String(Q('#lkg-b-face').attrs.title).includes('Mandy'), 'A person picked: the name with its x beside the figure, and in the box Face', [txt(Q('.lkb-facechip')), Q('#lkg-b-face').attrs.title]);
    g.click('#lkb-person-off'); await settle();
    check(!S.look[0].face && !chipX(X) && S.msg?.text === say('personBack', {who:'Lucia'}) && txt(g.root).includes('Lucia comes back.'), '... pressed: the person is out, and the page says Lucia comes back', [S.look[0].face, S.msg]);
    await hand(); check(!ch().pick(0), '... out of the changes too', ch().pick(0));
    await force('lkbUndo'); check(S.look[0].face === 'mandy' && chipX(X), '... Undo brings the person back', S.look[0].face); await force('lkbOffLook'); await hand();
    S.look[0].face = 'npc'; S.look[0].npc = {name:'My own mix', face:[['00000001', '00000002']], hair:[], body:[], outfit:[]}; await force('csGo', {cat:'face'});
    check(txt(Q('.lkb-facechip')).includes('My own mix') && chipX(X), 'An NPC from IDs: the name with its x', txt(Q('.lkb-facechip')));
    g.click('#lkb-person-off'); await settle(); check(!S.look[0].face && !S.look[0].npc && !chipX(X), '... pressed: out', S.look[0].face); }
  { const X = await make({row:{now:'vicki', clothes:true}}), {g, S, LB, Q, force, hand, ch} = X; S.npc[0] = new Map([['vicki', {}]]); await force('csGo', {cat:'tops'});
    check(txt(Q('#lkb-nowchip')).includes('Vicki') && txt(Q('#lkb-nowchip')).includes('On now') && chipX(X) && LB.figure(S.h, 0)?.npc === 'vicki', 'Vicki is on in the save: her name with its x beside the figure', txt(Q('#lkb-nowchip')));
    check(txt(Q('#lkb-own')) === 'Back to Lucia', '... and the big button “Back to Lucia” stays', txt(Q('#lkb-own')));
    g.click('#lkb-person-off'); await settle(); await hand();
    check(ch().pick(0) === 'own' && S.look[0].own === true && !Q('#lkb-nowchip') && LB.figure(S.h, 0)?.npc === '' && X.rl().includes('Back to Lucia') && /Lucia comes back\./.test(txt(g.root)), '... the x pressed: “Back to Lucia” is in the changes, the figure is Lucia, and the page says so', [ch().pick(0), S.look[0].own, LB.figure(S.h, 0)?.npc]);
    await force('lkbUndo'); await hand();
    check(!ch().pick(0) && Q('#lkb-nowchip') && !X.rl().includes('Back to Lucia') && LB.figure(S.h, 0)?.npc === 'vicki', '... Undo: Vicki stays on, the change is gone', [ch().pick(0), txt(Q('#lkb-nowchip'))]);
    await force('lkbRedo'); await hand(); check(ch().pick(0) === 'own' && !Q('#lkb-nowchip'), '... Redo: Lucia again', ch().pick(0));
    await force('lkbLook', {id:'mandy'}); await hand(); await force('lkbPersonOff'); await hand();
    check(ch().pick(0) === 'own' && !Q('#lkb-nowchip') && /Lucia comes back\./.test(txt(g.root)), '... then somebody tried and taken off again: Lucia, not Vicki', [ch().pick(0), S.msg]); }
  { const X = await make({row:{now:'vicki', clothes:true}}), {g, S, Q, force, hand, ch} = X; await force('lkbLook', {id:'mandy'}); await hand(); g.click('#lkb-person-off'); await settle(); await hand();
    check(!ch().pick(0) && txt(Q('#lkb-nowchip')).includes('Vicki') && S.msg?.text === 'Mandy is off again.', 'Vicki on in the save, Mandy tried and taken off: Vicki is still on, and the words say only that Mandy is off', [ch().pick(0), S.msg]); }
  { const X = await make({row:{now:'nobody_we_know', took:null, nowName:'', clothes:true}}), {Q, g, ch, hand} = X, c = Q('#lkb-nowchip');
    check(c && chipX(X) && txt(c).includes('On now'), 'Somebody no card knows is on in the save: a name with its x all the same', txt(c));
    if (chipX(X)) { g.click('#lkb-person-off'); await settle(); await hand(); } check(ch().pick(0) === 'own', '... pressed: “Back to Lucia” is in the changes', ch().pick(0)); }
  { const X = await make({row:{now:'mixed', took:{look:'vicki', name:'Vicki', parts:['hair', 'body']}, clothes:false}}), c = X.Q('#lkb-nowchip');
    check(c && chipX(X) && txt(c).includes('On now · Hair, Body') && !String(X.Q('#lkg-b-face').attrs.title).includes('Vicki'), 'Only the hair and body of a person are on: the name says which parts, with the x; the box Face keeps the own face', [txt(c), X.Q('#lkg-b-face').attrs.title]); }

  // 2026-12-24 (seen live with a save that wears Roxy Rashad: the chip said “Shanese”, whose arms she has): one of the game's people by codes, the row's 'person'
  { const row = {now:'mixed', took:{look:'vicki', name:'Vicki', parts:['body']}, person:{id:10273, name:'Roxy Rashad (Real Dimez)', look:'', own:false, parts:[]}, clothes:false}, X = await make({row}), {g, S, LB, Q, force, hand, ch} = X, P = LB.api.personOn(S.h, 0);
    check(P?.src === 'now' && P.name === 'Roxy Rashad (Real Dimez)' && P.person === true && P.part === '' && txt(Q('#lkb-nowchip')).includes('Roxy Rashad (Real Dimez)') && !txt(Q('#lkb-nowchip')).includes('Vicki') && chipX(X), 'One of the game’s people is on in the save: named by the save, whole, with the x', [P, txt(Q('#lkb-nowchip'))]);
    check(String(Q('#lkg-b-face').attrs.title).includes('Roxy Rashad'), '... and in the box Face', Q('#lkg-b-face').attrs.title);
    g.click('#lkb-person-off'); await settle(); await hand(); check(ch().pick(0) === 'own' && !Q('#lkb-nowchip'), '... the x: Lucia comes back', ch().pick(0)); }
  { const X = await make({row:{now:'mixed', took:null, person:{id:10273, name:'Roxy Rashad (Real Dimez)', look:'', own:false, parts:['face', 'hair']}, clothes:false}}), P = X.LB.api.personOn(X.S.h, 0);
    check(P?.name === 'Roxy Rashad (Real Dimez)' && P.part === 'Face, Hair' && txt(X.Q('#lkb-nowchip')).includes('On now · Face, Hair'), 'Only face and hair of one of them: the name says which parts', [P?.part, txt(X.Q('#lkb-nowchip'))]); }
  // the head pieces the save has on that are somebody else's, one by one (look_parts' codes, own, mine)
  { const X = await make({row:{now:'mixed', took:null, person:{id:10273, name:'Roxy Rashad (Real Dimez)', look:'', own:false, parts:[]}, clothes:false}}), {S, LB, sb} = X, A = LB.api, B = '44e21c90';
    S.lp = {for:S.h.selected(), d:{characters:[{who:'lucia', on:[], also:[], codes:{'378ad10c':['281f7b5a', B], '864b03ae':['aeab521e', B], '7c50ad43':['8e800746', B], '96edae5c':['9a20772d', B], '83bc550a':['ab69479f', B], a228cc57:['1058a252', B], '44d2709f':null},
      own:{'864b03ae':['c3705dc9', B], '7c50ad43':['2e50b2e8', B], a228cc57:['1058a252', B]}, mine:['96edae5c']}]}, error:''};
    const L = A.headOn(S.h, 0), F = A.headOn(S.h, 0, true);
    check(L.map(x=>x.place + ' ' + x.id).join() === '7c50ad43 8e800746,864b03ae aeab521e' && L.every(x=>!x.keep && !x.why), 'Their brows and hair are pieces of their own that come off; the own teeth, the own body hair and the hair colour are not named', L);
    check(F.length === 3 && F[0].place === '378ad10c', '... with the face for a share code', F);
    S.look[0].off = ['aeab521e']; check(A.headOn(S.h, 0).find(x=>x.id === 'aeab521e')?.why === 'off', '... taken off in this edit: it says so'); S.look[0].off = [];
    S.look[0].face = 'mandy'; check(!A.headOn(S.h, 0).length, '... with a look picked nothing of it is named (that look brings its own)'); S.look[0].face = ''; }
  // the pieces of one outfit of the list stay together, others still take each other's place; in the request as 'suit'
  { const X = await make(), LW = X.sb.LookWear, fit = {never:[{a:'3edc3c10', b:'025dd593'}], one:[]}, bra = {id:'01dc7195', slot:'3edc3c10', place:'a997270c'}, tee = {id:'ff4cb83a', slot:'025dd593', place:'b7174333'};
    check(LW.hits(bra, tee, fit) === 'never' && LW.hits({...bra, one:true}, {...tee, one:true}, fit) === '' && LW.hits(bra, {...tee, one:true}, fit) === 'never', 'Pieces of one outfit never push each other off, one of another outfit still does');
    const B = LW({esc:String, t:k=>k, tv:k=>k, who:['Lucia', 'Jason']}), on = [['01dc7195', '44e21c90'], ['ff4cb83a', 'cf0f312f']]; B.set(0, {on, off:[], only:true, suit:['01dc7195', 'ff4cb83a', 'dead0000']});
    check(JSON.stringify(B.body()[0].suit) === '["01dc7195","ff4cb83a"]' && JSON.stringify(B.get(0).suit) === '["01dc7195","ff4cb83a"]', 'The request names them (suit), only pieces that go on', B.body()); B.drop(0, 'ff4cb83a'); check(!('suit' in B.body()[0]), '... one left: no suit', B.body());
    const o = LW.over([{id:'aa000001', slot:'7b3af719'}, {id:'aa000002', slot:'022bd537'}], [{id:'aa000003', slot:'85fc2386'}], {only:true, hold:['aa000001'], fit:{}}); check(o.stay.map(x=>x.id).join() === 'aa000001' && o.gone.map(x=>x.id).join() === 'aa000002', 'Somebody without trousers of their own: the own ones stay on under “only these clothes”', o); }

  // ---- 4. no 3D model of the person; what stays on from before
  { const say = (X, k, o) => String(X.W[k]).replace(/\{(\w+)\}/g, (m, x)=>o[x] ?? m), X = await make({row:{now:'vicki', clothes:true}, models:{npc:['mandy']}}), {g, S, Q, force} = X; await settle(); await force('csGo', {cat:'tops'});
    const line = say(X, 'noFig', {name:'Vicki', who:'Lucia'}), all = () => txt(Q('#lkb-app'));
    check(all().split(line).length === 2 && !Q('#lkb-nomodel'), 'The person on in the save has no 3D model: one short line says the figure shows Lucia, and that it is Vicki in the game', all().slice(0, 300));
    await force('lkbLook', {id:'celine'});
    check(Q('#lkb-nomodel') && txt(Q('#lkb-nomodel')).includes('Celine') && txt(Q('#lkb-nomodel')).includes(X.W.noModel) && !all().includes(line) && X.QA('#lkb-person-off').length === 1, 'A person without a 3D model picked: the card says it, and has the way out', txt(Q('#lkb-nomodel')));
    g.click('#lkb-person-off'); await settle(); check(!Q('#lkb-nomodel') && !S.look[0].face && all().includes(line), '... pressed: the figure again', S.look[0].face);
    await force('lkbLook', {id:'mandy'}); check(!all().includes(line) && !Q('#lkb-nomodel') && !all().includes(X.W.noFig.slice(0, 11)), 'A person the figure has: no such line');
    const Y = await make({row:{now:'vicki', clothes:true}}); check(!txt(Y.Q('#lkb-app')).includes(line), '... and none while 3D is off (nobody knows it then)');
    const Z = await make({row:{now:'mixed', took:{look:'vicki', name:'Vicki', parts:['body']}, clothes:false}, models:{npc:['mandy']}}); await settle(); await Z.force('csGo', {cat:'tops'});
    check(txt(Z.Q('#lkb-nowchip')).includes('Vicki') && !txt(Z.Q('#lkb-app')).includes(line), 'Only the body of a person is on: the own face is on the figure and in the game, so no such line', txt(Z.Q('#lkb-nowchip'))); }
  { // nextNow and staysOver (the engine's stay_on: wear.theirs, wear.stays {id: 2 stays also over a person who brings clothes, 1 only over one without}); nothing over the Demon
    const X = await make({row:{now:'vicki', clothes:true}, state:s=>s.characters.looks.push({id:'demon_save', inv:0, name:'Demon', seen:'saves', clothes:true, try:true, body:true, kind:'monster', pic:null})}), {S, sb, force} = X, M = S.wear[0].C.map;
    const by = {}; for (const [id, x] of M) if (!x.v.why && !x.v.npcw && x.t.slot && !by[x.t.slot]) by[x.t.slot] = id; const P = Object.entries(by).filter(([s])=>['025dd593', '7b3af719', '85fc2386', 'a037e99f', '671df70d', 'a94cdcc3', '01add2ee', 'f5da1b9e'].includes(s)), st = id => M.get(id).v.state || M.get(id).v.s || '1e2f0834';
    const item = id => M.get(id).v.item3d || id, on = P.slice(0, 4).map(([s, id])=>[id, st(id), s]), [[s0, over], [s1, soft], [s2, theirs]] = P;
    const own = Object.entries(by).filter(([s])=>![s0, s1].includes(s)).slice(0, 2).map(([s])=>[...M].find(([id, x])=>x.t.slot === s && id !== by[s] && !x.v.why)?.[0] || by[s]).filter(Boolean);
    sb.SaveDemoOwnNow = n => n === 0 ? {who:0, other:true, look:'vicki', worn:own.map(id=>[id, st(id), M.get(id).t.slot]), barber:{}, tattoos:null} : null;
    const W = S.wear[0].d.wear; Object.assign(W, {on:[[over, st(over), s0], [soft, st(soft), s1], [theirs, st(theirs), s2]], theirs:true, stays:{[over]:2, [soft]:1}}); S.key3d = ''; await force('csGo', {cat:'tops'});
    check([over, soft, theirs].every(id=>X.pieces().includes(item(id))), 'What stays on: nobody picked: the figure wears what the save has on', [on.length, X.pieces()]);
    await force('lkbLook', {id:'story_face_36'}); await settle(); await settle(); const a = X.pieces();
    check(S.look[0].face === 'story_face_36' && a.includes(item(over)) && a.includes(item(soft)) && own.every(id=>a.includes(item(id)) || id === theirs) && !a.includes(item(theirs)), 'What stays on (nextNow): a face without clothes picked over Vicki in her own clothes: Lucia’s own clothes come back under what was put on over Vicki; Vicki’s are gone', JSON.stringify({over, soft, theirs, own, a}));
    await force('lkbLook', {id:'demon_save'}); await settle(); const d = X.pieces();
    check(S.look[0].face === 'demon_save' && S.look[0].dressed && ![over, soft, theirs].some(id=>d.includes(item(id))), 'What stays on (staysOver): the Demon picked: his clothes are his body, nothing of before stays over him', JSON.stringify({d, dressed:S.look[0].dressed, over:item(over), soft:item(soft), theirs:item(theirs)}));
    await force('lkbLook', {id:'vicki'}); await settle(); const v = X.pieces(); check([over, soft, theirs].every(id=>v.includes(item(id))) || S.look[0].dressed, 'What stays on: Vicki picked again, whom the save has on: she stays as she is', JSON.stringify(v)); }

  { // 2026-12-24 a person of whose clothes the save gets only a part (Kodak: his chain; engine characters.looks 'puts'): the figure keeps the own clothes too
    const puts = ['CHAIN'], X = await make({state:s=>s.characters.looks.push({id:'chain_only', inv:0, name:'Chain Only', seen:'part', clothes:true, body:true, kind:'story', get puts() { return puts; }, pic:null})}), {S, sb, force} = X, M = S.wear[0].C.map;
    const by = {}; for (const [id, x] of M) if (!x.v.why && !x.v.npcw && x.t.slot) (by[x.t.slot] ||= []).push(id); const item = id => M.get(id).v.item3d || id, st = id => M.get(id).v.state || M.get(id).v.s || '1e2f0834';
    const [top, his] = by['025dd593'], [legs] = by['7b3af719'], two = p => by[p]?.find(id=>item(id) !== item(by[p][0])), at = ['a94cdcc3', '671df70d', '01add2ee', 'a037e99f'].find(two), old = by[at]?.[0], chain = two(at), W = S.wear[0].d.wear;   // (a place where the demo has two models)
    puts[0] = chain; sb.SaveDemoDetect = {...(sb.SaveDemoDetect || {}), card:async ()=>({card:{wears:[his, chain].map(id=>({id, state:st(id), name:'x', slot:M.get(id).t.slot, can:'no'}))}})};
    Object.assign(W, {on:[[top, st(top), '025dd593'], [legs, st(legs), '7b3af719'], [old, st(old), at]]}); S.key3d = ''; await force('csGo', {cat:'tops'}); const a = X.pieces();
    await force('lkbLook', {id:'chain_only'}); await settle(); if (!S.look[0].dressed) { S.look[0].dressed = true; S.key3d = ''; await force('csGo', {cat:'tops'}); } await settle(); const b = X.pieces();
    check(chain && a.includes(item(old)) && S.look[0].face === 'chain_only' && b.includes(item(top)) && b.includes(item(legs)) && b.includes(item(chain)) && !b.includes(item(old)) && !b.includes(item(his)), 'What stays on: a person who brings only a chain (Kodak): the own clothes stay, his chain takes the place of the own one, his other clothes are not on the figure', JSON.stringify({top, his, legs, old, chain, a, b})); }

  // ---- 5. hairstyles without a 3D model (the owner: "I'm clicking on them, but no hair is coming ... why they are there?")
  { const band = {id:'08fe0e70', name:'Leopard Print', source:'barber', row:true, model:'08fe0e70', wears:'08fe0e70'}, X = await make({models:{npc:['mandy'], hair:['254bc70b', '08fe0e70']}}), {g, S, Q, force} = X, offer = S.h.barber()?.data?.offer?.lucia?.style;
    if (offer && !offer.some(o=>o.id === band.id)) offer.unshift(band); await force('csGo', {cat:'hair'}); await force('lkbSlot', {slot:'hair'});
    const ids = () => X.tiles().map(a=>a?.['data-id']), G = () => Q('#lkb-nofig'), sum = () => txt(G()?.querySelector('summary'));
    check(offer?.length > 4 && ids().includes('04978c49') && !ids().includes('254bc70b') && G() && G().attrs.open === undefined && sum() === X.W.noFigHair.replace('{n}', G().querySelector('summary') ? sum().match(/\d+/)?.[0] : ''), 'Hair: a style the figure has no 3D model of is not among the others; a closed group at the end holds them', [ids(), sum()]);
    check(!txt(Q('#lkb-app')).includes('Leopard Print'), 'Hair: a style that is a headband only (a bald head on the PS5) is not offered', ids());
    g.click('#lkb-nofig summary'); await settle(); const inside = () => G().querySelectorAll('.lkb-tile'), t = inside().find(x=>x.querySelector('.lkb-pick')?.attrs['data-id'] === '254bc70b');
    check(G().attrs.open !== undefined && t && txt(t).includes(X.W.no3dTag) && Number(sum().match(/\d+/)[0]) === inside().length, '... pressed: open, each card says “no 3D yet”, as many as the group says', [sum(), inside().length, txt(t)]);
    if (t) { g.dispatch('click', t.querySelector('.lkb-pick')); await settle(); } check(S.look[0].hair.hair?.id === '254bc70b' && G()?.attrs.open !== undefined, '... one can still be picked (it goes into the save), the group stays open', S.look[0].hair);
    const Y = await make(), of2 = Y.S.h.barber()?.data?.offer?.lucia?.style; if (of2 && !of2.some(o=>o.id === band.id)) of2.unshift(band); await Y.force('csGo', {cat:'hair'}); await Y.force('lkbSlot', {slot:'hair'});
    check(Y.tiles().some(a=>a?.['data-id'] === '254bc70b') && !Y.Q('#lkb-nofig') && !txt(Y.Q('#lkb-app')).includes('Leopard Print'), 'Hair with 3D off: nobody knows which have a model: all on the shelf, no group; the headbands stay out', Y.tiles().map(a=>a?.['data-id'])); }

  // ---- 7. the category Face (the owner: "when I click face ... I'm seeing only the eyes colors ... Faces have to be faces, no? ... We put the masks in faces")
  { const X = await make(), {g, S, LB, Q, force, hand, ch, has} = X, cat = () => Q('#sto-app').attrs['data-cat'];
    await force('csGo', {cat:'face'}); const K = X.kinds(), want = ['faces', 'w:masks:', 'cos:makeup', 'lpmakeup', 'cos:teeth'], rank = k => want.findIndex(x=>k === x || x.endsWith(':') && k.startsWith(x));
    check(S.slot === 'faces' && K[0] === 'faces' && K.every(k=>rank(k) >= 0) && K.every((k, i)=>!i || rank(k) >= rank(K[i - 1])) && !K.includes('eyes') && K.includes('cos:teeth') && K.some(k=>k.startsWith('w:masks:')), 'Face: it opens on the faces; then Masks, Make-up, Teeth, in that order', [S.slot, K]);
    await force('csGo', {cat:'eyes'}); check(cat() === 'eyes' && S.slot === 'eyes' && Q('#cs-c-eyes') && Q('#sto-app [data-action="lkbEyes"]'), 'Eyes: a category of its own right under Faces & heads (the owner: "name them eyes"), with the eye colours', [cat(), S.slot]); await force('csGo', {cat:'face'});
    const cards = X.tiles().map(a=>a || {}); check(cards.length > 8 && cards.every(a=>a['data-action'] === 'lkbFaceOnly') && cards.some(a=>a['data-id'] === 'mandy') && !['alien', 'demon_boss', 'merman', 'npc_ghost'].some(id=>cards.some(a=>a['data-id'] === id)), 'Face: people’s faces as cards, no monsters (they come only whole)', cards.slice(0, 5));
    check(txt(Q('#lkb-app')).includes(X.W.facesNote), '... with one short line: only the face changes');
    await force('csGo', {cat:'hats'}); check(!X.kinds().some(k=>String(k).startsWith('w:masks:')) && /^w:hats:/.test(S.slot), 'Hats: only hats, the masks went to Face', [X.kinds(), S.slot]);
    g.click('#lkg-b-face'); await settle(); check(S.slot === 'faces' && cat() === 'face' && has(X.box('face'), 'sel') && !Q('#lkg-card'), 'The box Face beside the figure opens the same shelf', [S.slot, cat()]);
    g.click('#lkg-b-mask'); await settle(); check(/^w:masks:/.test(S.slot) && cat() === 'face' && has(X.box('mask'), 'sel'), 'The box Mask opens the masks, in Face', [S.slot, cat()]);
    // only the face goes on
    await force('csGo', {cat:'hats'}); await force('csGo', {cat:'face'}); check(S.slot === 'faces', '... from another category, Face opens on the faces again', S.slot);
    g.dispatch('click', X.QA('#lkb-grid .lkb-pick').find(b=>b.attrs['data-id'] === 'mandy')); await settle();
    check(S.look[0].face === 'mandy' && JSON.stringify(S.look[0].take) === '["face"]' && !S.look[0].dressed && txt(Q('.lkb-facechip')).includes('Only the face'), 'A face pressed in Face: only the face is picked, the name beside the figure says so', [S.look[0].take, txt(Q('.lkb-facechip'))]);
    await hand(); const c = ch().change(0); check(c?.look === 'mandy' && JSON.stringify(c.take) === '["face"]' && !c.clothes, '... and the changes take only the face', c);
    await force('csGo', {cat:'people'}); const inP = X.QA('#lkb-grid .lkb-tile').find(t=>t.querySelector('.lkb-pick')?.attrs['data-id'] === 'mandy');
    check(inP && inP.querySelector('.lkb-pick').attrs['aria-pressed'] !== 'true' && inP.querySelector('.lkb-pick').attrs['data-action'] === 'lkbLook', '... in Characters the same person is not marked: that is the whole person', inP?.querySelector('.lkb-pick').attrs);
    g.dispatch('click', inP.querySelector('.lkb-pick')); await settle(); await hand(); const c2 = ch().change(0);
    check(S.look[0].face === 'mandy' && !S.look[0].take && c2?.look === 'mandy' && !c2.take && !txt(Q('.lkb-facechip')).includes('Only the face'), '... pressed there: the whole person', [S.look[0].take, c2]);
    await force('lkbFaceOnly', {id:'mandy'}); await force('lkbFaceOnly', {id:'mandy'}); await hand(); check(!S.look[0].face && !ch().pick(0), 'The same face pressed once more: off', [S.look[0].face, ch().pick(0)]);
    await force('lkbLook', {id:'vicki'}); await hand(); check(!ch().change(0)?.take, '... the next person comes whole again (the ticks do not stay)', ch().change(0));
    // kept in My looks and used again: only the face; the whole person kept: the whole person
    await force('lkbFaceOnly', {id:'mandy'}); await hand(); await force('lkbSave'); const m1 = S.mine[0].at; await force('lkbLook', {id:'mandy'}); await hand(); S.mine[0].at = m1 - 1; await force('lkbSave'); const m2 = S.mine[0].at;
    await force('lkbUse', {at:m1 - 1}); await hand(); const u1 = JSON.stringify(ch().change(0)?.take || null); await force('lkbUse', {at:m2}); await hand(); const u2 = JSON.stringify(ch().change(0)?.take || null);
    check(u1 === '["face"]' && u2 === 'null' && ch().pick(0) === 'mandy', 'My looks: only the face kept, only the face comes back; the whole person kept, the whole person', [u1, u2, m1, m2, S.mine.map(x=>[x.at, x.look.face, x.look.take])]);
    await force('lkbOffLook'); await hand();
    // one search finds a person once
    const q = Q('#cs-q'); q.value = 'mandy'; g.dispatch('input', q); await settle(); await settle(); const hits = X.QA('#lkb-app .lkb-pick').filter(b=>b.attrs['data-id'] === 'mandy' && /^lkb(Look|FaceOnly)$/.test(b.attrs['data-action']));
    check(hits.length === 1 && hits[0].attrs['data-action'] === 'lkbLook', 'The search finds a person once, as the whole person', [hits.map(b=>b.attrs['data-action']), S.q, X.QA('#lkb-app .lkb-pick').length]);
    q.value = ''; g.dispatch('input', q); await settle(); }

  // ---- 9. 2026-12-24 the versions of a worn piece, as his list writes them (ui/npc-look.js): "n · colour · its name in the game · code / state", the one worn
  // chosen; one shoe of a pair is not a line of its own; the arrows go only through the forms the game uses, the dots one a colour (the list's own marks)
  { const X = await make(), sb = X.sb, h = X.S.h, calls = [], pd = sb.NpcData, pp = sb.NpcPlaces, vm = require('vm'), B = '44e21c90';
    for (const f of ['npc-look.locales.js', 'npc-look.js']) if (!sb.NpcLook) new vm.Script(read(f), {filename:f}).runInContext(sb);
    if (!sb.NpcData) new vm.Script(read('npc-data.js'), {filename:'npc-data.js'}).runInContext(sb);
    const NL = sb.NpcLook, real = sb.NpcData;
    const v = (k, id, state, col, more) => ({k, id, state, key:id + state, name:'', a:'', cs:'', col, tone:col, u:0, side:'', deco:'', dot:false, how:'g', ref:'', ...more});
    const card = {name:'Test Jeans', key:'x:pants', body:'b', codes:[v(0, 'aa000001', B, '1f3b6e', {name:'Rolled Jeans (Navy)', dot:true}), v(1, 'aa000001', '6fa34840', '1f3b6e', {side:'l'}), v(2, 'aa000003', B, '000000', {u:5}),
      v(3, 'aa000004', '69b66474', 'd0d0d0', {dot:true}), v(4, 'aa000005', B, ''), v(5, 'aa000006', 'b8ccc339', '', {side:'r'}), v(6, 'aa000007', B, '', {u:3})]};
    const other = {name:'Turned', key:'x:hats', body:'b', codes:[v(0, 'cc000001', B, ''), v(1, 'cc000002', B, '')]}, turned = {name:'Turned back', key:'x:hats', body:'b', codes:[v(0, 'cc000001', '1e2f0834', ''), v(1, 'cc000003', B, ''), v(2, 'cc000004', B, '')]};
    [card, other, turned].forEach((c, i)=>Object.assign(c, {i, n:c.codes.length}));
    const all = [card, other, turned], at = (id, state) => { for (const c of all) { const k = c.codes.findIndex(x=>x.id === id && x.state === (state || B)); if (k >= 0) return {card:c, k, v:c.codes[k]}; } const c = all.find(x=>x.codes.some(y=>y.id === id)); return c ? {card:c, k:0, v:c.codes[0]} : null; };
    sb.NpcData = {...real, parts:()=>({byCode:new Map(), cards:all, places:[], at}), art:()=>''};
    sb.NpcPlaces = {...(pp || {}), placeName:()=>'', press:(hh, n, c, k)=>{ calls.push([c.name, k]); return Promise.resolve({ok:true}); }};
    const lines = m => [...m.matchAll(/<option value="(\d+)"( selected)?[^>]*>([^<]*)</g)].map(x=>[x[1], !!x[2], x[3].replace(/&#183;|&middot;/g, '·')]), m = NL.verMenu(h, 0, 'aa000001', B, 0), opts = lines(m);
    check(opts.map(o=>o[0]).join() === '0,2,3,4,5,6' && opts[0][1] && /^1 · Navy · Rolled Jeans · aa000001 \/ 44e21c90$/.test(opts[0][2]) && /^4 · .+ · aa000004 \/ 69b66474$/.test(opts[2][2]) && opts[3][2] === '5 · aa000005 / 44e21c90' && /^6 · .+ · aa000006 \/ b8ccc339$/.test(opts[4][2]) && /id="nl-l-ver-w0"/.test(m),
      'Versions: one list of all of them, as his page writes them (n · colour · name · code / state), the one worn chosen; one shoe of a pair is no line of its own, one that has no pair says so', opts);
    check(lines(NL.verMenu(h, 0, 'aa000001', '6fa34840', 1)).some(o=>o[0] === '1' && o[1]), 'Versions: one shoe of a pair that is worn has its line', NL.verMenu(h, 0, 'aa000001', '6fa34840', 1).length);
    check(lines(NL.verMenu(h, 0, 'cc000001', '1e2f0834', 1)).length === 3 && lines(NL.verMenu(h, 0, 'cc000001', B, 1)).length === 2 && NL.verMenu(h, 0, 'dd000001', '', 2) === '', 'Versions: a code of two cards: its state says which; a piece of no card has no list');
    const step = async (id, dir, state = '') => { calls.length = 0; NL.action('nllStep', {dataset:{id, dir:String(dir), state}}, h); await settle(); return calls.map(c=>c[1]); };
    const f1 = await step('aa000001', 1, B), b1 = await step('aa000001', -1, B), f4 = await step('aa000004', 1, '69b66474');
    check(f1.join() === '3' && b1.join() === '4' && f4.join() === '4', 'Versions: the arrows go to the next form the game uses (not a blank or unused one, not one shoe), round the end', [f1, b1, f4]);
    calls.length = 0; NL.action('nllPress', {dataset:{id:'aa000001', state:B, k:'3'}}, h); NL.action('nllPress', {dataset:{id:'aa000001', state:B, k:'0'}}, h); await settle();
    check(calls.length === 1 && calls[0][1] === 3, 'Versions: a colour dot puts that version on; the dot of the one worn does nothing', calls);
    calls.length = 0; NL.input({id:'nl-l-ver-w0', value:'4', dataset:{id:'aa000001', state:B, card:'1'}}, h); await settle();
    check(calls.length === 1 && calls[0][1] === 4, 'Versions: a version picked in the list goes on (in place of the one worn)', calls);
    check(/, ver = x\.why \? '' : window\.NpcLook\?\.verMenu\?\.\(h, n, x\.id, x\.state, i\)/.test(read('look-builder.js')), 'Versions: the rows of “… wears now” have the list too (a piece taken off: none)');
    sb.NpcData = pd; sb.NpcPlaces = pp; }

  // ---- 10. 2026-12-28 the box "Modded pieces" (ui/npc-look.js; the owner: "it should fit, room for ... take out"): the engine's numbers, what takes the room, Take off
  { const X = await make(), sb = X.sb, vm = require('vm'), K = k => 'aa00000' + k;
    for (const f of ['npc-look.locales.js', 'npc-look.js']) if (!sb.NpcLook) new vm.Script(read(f), {filename:f}).runInContext(sb);
    const NL = sb.NpcLook, U = sb.UI_COPY.en, on = [{id:K(1)}, {id:K(2)}, {id:K(3), keep:true}], names = {[K(1)]:'Red hat', [K(2)]:'Lace bra'}; let Q = null, worn = on;
    const h = {...X.S.h, places:()=>Q, placeSaid:x=>({hair:'Hair', teeth:'Teeth'}[x.role] || 'clothes')}, A = {S:{wear:[{d:{wear:{room:null}}}, null]}, ADULT:/bra\b/i, worn:()=>({all:worn}), about:(hh, n, id)=>({name:names[id] || id.toUpperCase()}), full:a=>a.name};
    const row = (k, what, stays = true, role = '') => ({kit:K(k), what, stays, role}), box = (n = 0) => NL.roomBox(A, h, n, false), count = (s, x) => s.split(x).length - 1, R = (max, list) => ({inv:0, max, used:list.length, free:Math.max(0, max - list.length), late:list.filter(x=>!x.stays).length, list});
    const base = [row(1, 'worn'), row(2, 'worn'), row(3, 'worn', true, 'hair'), row(4, 'look', true, 'teeth'), row(5, 'look', true, 'teeth')];
    const none = [box(), box(1)]; A.S.wear[0].d.wear.room = R(18, []); none.push(box());
    check(none.join('|') === '||', 'Modded pieces: no box before the numbers are here, and none without such a piece', none);
    A.S.wear[0].d.wear.room = R(18, base); NL._state.room = false; const shut = box();
    check(shut.includes('>5 of 18<') && shut.includes(U.nllRoomFits) && shut.includes('Room for 13 more.') && shut.includes('--w:28%') && /id="nll-roombtn" aria-expanded="false"/.test(shut) && !shut.includes('nll-rrow'), 'Modded pieces: the room of the save as it is, the list shut', shut);
    NL.action('nllRoom', {dataset:{}}, h); const open = box();
    check(count(open, 'data-action="lkbTakeOff"') === 2 && open.indexOf(`data-id="${K(1)}"`) < open.indexOf(`data-id="${K(2)}"`) && open.includes('<b>Red hat</b>') && !open.includes('Lace bra') && open.includes('<b>Part of the look (3)</b><small>Hair, Teeth</small>') && !open.includes('nll-rrow goes') && open.includes(U.nllRoomNote),
      'Modded pieces: the list: Take off for each piece that can come off, the face and hair in one line, no adult name', open);
    Q = {row:R(3, [row(1, 'worn'), row(3, 'worn', true, 'hair'), row(4, 'look', true, 'teeth'), row(2, 'worn', false), row(6, 'saved', false)]), now:true}; const many = box();
    check(many.includes('nll-room many') && many.includes('>5 of 3<') && many.includes(U.nllRoomMany) && many.includes('2 too many.') && count(many, 'nll-rrow goes') === 2 && count(many, U.nllRoomGoes) === 2 && many.includes('<b>In a saved outfit (1)</b>') && many.includes('--w:100%'), 'Modded pieces: too many: how many, and which ones come off', many);
    Q = {row:R(5, base), now:true}; const full = box(); check(full.includes(U.nllRoomFull) && full.includes(U.nllRoomFits), 'Modded pieces: full, and still all of them stay', full);
    Q = {row:R(9, [row(1, 'worn'), row(2, 'worn', false), row(4, 'look', false, 'teeth')]), now:true}; const loose = box();
    check(loose.includes('2 sit in a bad place') && loose.includes('nll-room many') && !loose.includes(U.nllRoomFits) && !loose.includes(U.nllRoomMany) && count(loose, U.nllRoomGoes) === 2, 'Modded pieces: room is left, but some sit where the game drops them: never "Fits"', loose);
    Q = {row:R(5, base), now:true}; worn = on.slice(1); Q = {row:Q.row, now:false}; const wait = box();
    check(wait.includes('nll-room wait') && wait.includes(U.nllRoomWait) && wait.includes('>4 of 5<') && !wait.includes(K(1)) && !wait.includes('Red hat') && wait.includes('<b>Part of the look (3)</b><small>Hair, Teeth</small>') && count(wait, 'data-action="lkbTakeOff"') === 1, 'Modded pieces: a piece just taken off leaves the list at once, while the engine still counts', wait);
    NL.action('nllRoom', {dataset:{}}, h); check(!box().includes('nll-rrow'), 'Modded pieces: Hide the list'); }

  // ---- 8. words in ten languages, and the styles
  { const X = await make(), U = X.sb.UI_COPY, LB = X.LB, EN = LB.words('en'), marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
    const mine = ['tatAllOff', 'tatAllDone', 's_faces', 'camLock', 'camLocked', 'camLockTip', 'noFig', 'noFigHair', 'personBack', 'personOut', 'facesNote', 'facesBody'], page = ['wnMenu', 'wnMenuBtn', 'wnG_face', 'lbxS_masks', 'lbxS_hats', 'csC_hats', 'csH_face', 'csH_hats'];
    const bad = LANGS.flatMap(l=>[...mine.filter(k=>{ const v = l === 'en' ? EN[k] : X.sb.LookBuilderWords?.[l]?.[k]; return typeof v !== 'string' || !v.trim() || marks(v) !== marks(EN[k]) || l !== 'en' && v === EN[k]; }), ...page.filter(k=>{ const v = U[l]?.[k]; return typeof v !== 'string' || !v.trim() || marks(v) !== marks(U.en[k]); })].map(k=>l + ':' + k));
    check(!bad.length, 'The new words in all ten languages, the same {marks}: ' + bad.join(' '));
    const css = read('look-wear.css').replace(/\s+/g, ' ');
    check(/@media ?\(hover: ?none\), ?\(pointer: ?coarse\) ?\{[^@]*\.lkg-m/.test(css) && /\.lkg-box\.sel/.test(css) && /\.lkb-offx/.test(css) && /@container [\w-]* ?\(max-width: ?\d+px\) ?\{[^@]*\.lkb-cam-lock ?>? ?span ?\{ ?display: ?none/.test(css), 'The styles: the dots are always there on a touch screen, the marked box has its ring, Lock view shows only its picture where the row is narrow'); }
};
