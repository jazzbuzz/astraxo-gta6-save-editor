'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor, issue 32 part 0: the user's view always wins, and a dot changes only its own slider.
//   node ui/body3d/view.test.cjs          or, from ui/selftest.cjs:  await require(path.join(here, 'body3d', 'view.test.cjs'))({check});
// No packages, browser or network: the real view (view.js) and the real page (body-page.js) with a small stand-in for the document,
// the app and the stage. The stage's drawing needs WebGL, so it is not here; how it calls the view is checked in its text.
const fs = require('fs'), path = require('path'), vm = require('vm'), here = __dirname, ui = path.dirname(here);
const read = f => fs.readFileSync(path.join(ui, f), 'utf8');

module.exports = async function viewChecks({check}) {
  const V = await import('data:text/javascript;base64,' + Buffer.from(read('body3d/view.js')).toString('base64')), {View, placeCard, spread, DEG} = V;
  const FULL = {ty: 8, dist: 50, yaw: -14 * DEG, pitch: 5 * DEG, full: 70}, FACE = {ty: 15, dist: 11, yaw: -8 * DEG, pitch: 2 * DEG, full: 70};
  const fresh = (free = true) => { const v = new View(); v.free = free; v.frame(FULL, {auto: true, now: true}); return v; }, run = (v, s = 3) => { for (let i = 0; i < s * 60; i++) v.step(1 / 60); };
  const near = (a, b, e = 1e-6) => Math.abs(a - b) < e, cam = v => { const c = {position: {set: (...p) => { c.p = p; }}, lookAt: (...t) => { c.t = t; }}; v.place(c); return c; };

  // ---- the view alone
  { const v = fresh(); check(!v.held && v.frame(FACE, {auto: true}) && near(v.tyT, 15), 'View: until the user moves it, the page may choose the view'); }
  for (const [name, act] of [['turn', v => v.drag(120, 0)], ['tilt', v => v.tilt(0.2)], ['zoom', v => v.zoom(20)], ['move', v => v.move(40, 10, 700)], ['a turn button', v => v.turn(0.8)], ['a quick view', v => v.side('left')], ['a framing', v => v.frame(FACE)]]) {
    const v = fresh(); act(v); const k = v.key(); check(v.held && v.frame(FULL, {auto: true}) === false && v.key() === k, `View: after ${name} by the user, the page's own wish changes nothing`); }
  { const v = fresh(); v.drag(-200, 40); v.vel = 5; const k = v.key(), y = v.yaw.x; run(v); check(v.key() === k && v.yaw.x === y, 'View: Free view stays exactly where the user stops (no coasting)'); }
  { const v = fresh(); v.side('back'); run(v, 0.15); const at = ['yaw', 'pitch', 'dist', 'ty'].map(a => v[a].x); v.grab(); run(v); check(at.every((x, i) => x === v[['yaw', 'pitch', 'dist', 'ty'][i]].x), 'View: a grab in the middle of a glide stops it there, no jump'); }
  { const v = fresh(); v.drag(0, 5000); check(near(v.pitchT, 85 * DEG), 'View: Free view tilts to 85 degrees from above'); v.free = false; const p = v.pitchT; run(v); check(v.pitchT === p, 'View: switching it off does not tilt back'); v.drag(0, 50); check(v.pitchT === p, 'View: but it does not go further'); v.free = true; v.drag(0, -5000); check(near(v.pitchT, -60 * DEG), 'View: and 60 degrees from below'); }
  { const v = fresh(false); v.drag(0, 5000); check(near(v.pitchT, 38 * DEG), 'View: without Free view the tilt keeps its old limit'); check(v.move(50, 50, 700) === false && v.oxT === 0, 'View: and it cannot be moved'); }
  { let least = 1e9; const v = fresh(); for (let p = -60; p <= 85; p += 5) for (let ty = 0; ty <= 17; ty += 1) for (const o of [-3.5, 0, 3.5]) { v.pitch.x = p * DEG; v.ty.x = ty; v.dist.x = 2.6; v.ox.x = o; const [x, y, z] = cam(v).p; if (y > -0.5 && y < v.tall + 0.9) least = Math.min(least, Math.hypot(x, z - 0.25)); }
    check(least > 1.95, 'View: the camera is never inside the body, however it is tilted, zoomed and moved', least.toFixed(2)); }
  { const v = fresh(), h = 700; v.drag(300, 0); run(v); const wpp = v.perPx(h), a = v.ox.x; v.move(100, 0, h); check(near(a - v.ox.x, 100 * wpp, 1e-9), 'View: the figure follows a move one to one'); const d = v.distT; v.side('right'); check(v.distT === d && v.oxT === v.ox.x, 'View: front, back, left and right keep the zoom and the place'); }
  { const v = fresh(false), k = v.key(); check(!v.show({nx: 0, nz: 1, y: 8, behind: false, out: false}) && v.key() === k, 'View: guided: a part in sight moves nothing'); check(v.show({nx: 0, nz: -1, y: 8, behind: true}) && v.key() !== k, 'View: guided: a part at the back turns the figure'); v.free = true; const k2 = v.key(); check(!v.show({nx: 0, nz: 1, y: 8, behind: true}) && v.key() === k2, 'View: Free view never does'); }
  { const v = fresh(); v.reduced = true; v.side('back'); check(near(Math.abs(v.yaw.x), Math.PI), 'View: reduced motion: at once, no glide'); }
  { const s = {W: 600, H: 780, w: 232, h: 90, dot: {x: 360, y: 340}, fig: {x0: 210, x1: 390, y0: 90, y1: 720}, face: {x0: 270, x1: 330, y0: 80, y1: 160}, off: [{x0: 0, y0: 0, x1: 470, y1: 60}]}, p = placeCard(s);
    check(p.x >= 0 && p.y >= 60 && p.x + s.w <= 600 && p.y + s.h <= 780 && !(s.dot.x > p.x - 20 && s.dot.x < p.x + s.w + 20 && s.dot.y > p.y - 20 && s.dot.y < p.y + s.h + 20), 'Card: inside the stage, not over its dot or the buttons', JSON.stringify(p)); }
  { const s = {W: 600, H: 783, w: 232, h: 96, dot: {x: 273, y: 378}, fig: {x0: 185, x1: 415, y0: 90, y1: 700}, face: {x0: 260, x1: 340, y0: 80, y1: 170}, off: [{x0: 0, y0: 0, x1: 470, y1: 60}, {x0: 0, y0: 60, x1: 115, y1: 240}]}, p = placeCard(s);
    check(p.x > s.dot.x + 60 && p.y < s.dot.y && p.y + s.h > s.dot.y, 'Card: seen from the back it opens beside its dot, not down at the feet', JSON.stringify(p)); }
  { const p = [{x: 10, y: 10}, {x: 12, y: 10}, {x: 10, y: 10}, {x: 200, y: 200}], o = spread(p, 25), q = p.map((a, i) => ({x: a.x + o[i].x, y: a.y + o[i].y})); let least = 1e9; for (let i = 0; i < 4; i++) for (let j = 0; j < i; j++) least = Math.min(least, Math.hypot(q[i].x - q[j].x, q[i].y - q[j].y));
    check(least > 22 && !o[3].x && !o[3].y, 'Dots on each other move apart, the others stay', least.toFixed(1)); }

  // ---- the page with a stage that has the real view
  const SL = [['b1', 'Weight: belly', -1], ['b2', 'Weight: obliques', -1], ['b3', 'Weight: butt', -1], ['b4', 'Butt: shape', 0], ['b5', 'Weight: hip', -1]].map(([id, name, lo]) => ({id, name, label: name, help: name, opts: Array.from({length: lo ? 21 : 11}, (_, i) => { const a = Math.round((lo + i / 10) * 10) / 10; return [a, id + '@' + a]; })}));
  const make = async (store = {}) => {
    const els = new Map(), on = {}, heard = {}, focus = [];
    const el = (id = '') => ({id, dataset: {}, style: {setProperty() {}}, classList: {add() {}, remove() {}, toggle() {}}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, focus() { doc.activeElement = this; }, scrollIntoView() {}, closest: () => null, querySelector: () => null, remove() {}, getBoundingClientRect: () => ({left: 0, top: 0, right: 600, bottom: 700, width: 600, height: 700})});
    const doc = {activeElement: null, getElementById: id => { if (id === 'bd-pop-r') return doc.pop || null; if (!els.has(id)) els.set(id, el(id)); return els.get(id); }, querySelectorAll: () => [], querySelector: () => null, createElement: () => { const e = doc.card = el(); e.querySelector = s => s === 'input' ? doc.pop ||= el('bd-pop-r') : doc.popOut ||= el('bd-pop-v'); return e; }, documentElement: el()};
    const view = new View(), box = doc.getElementById('bd-stage-host');
    const st = {el: Object.assign(el(), {parentNode: null}), calls: [], card: (e, n) => { st.cardName = e ? n : null; if (doc.pop) doc.pop.gone = !e; }, focus: (n, o = {}) => { focus.push([n, !!o.turn]); if (n && o.turn) view.show({nx: 0, nz: -1, y: 8, behind: true}); },
      view: (n, o = {}) => view.frame(n === 'face' ? FACE : FULL, o), free: b => { view.free = b; }, side: n => view.side(n), reset: () => { view.held = false; view.frame(FULL, {auto: true}); }, turn: d => view.turn(-d * DEG), mount: p => { st.el.parentNode = p; }, set: v => { st.vals = {...v}; }, on: (n, f) => { on[n] = f; }};
    for (const k of ['who', 'before', 'compare', 'pose', 'dots', 'tape', 'sculpt', 'hair', 'beard', 'brows', 'value', 'spin', 'live', 'avoid', 'pad']) st[k] = (...a) => { st.calls.push([k, ...a]); };
    const last = {}, win = {UI_COPY: {en: {}}, addEventListener: (t, f) => (last[t] ||= []).push(f), BODY_STAGE_CREATE: async () => st};
    const kits = [{}, {}], sets = [];
    const body = {table: () => SL, kit: (n, id) => kits[n][id] || '', saved: () => ({}), amountOf: (id, k) => Number(k.split('@')[1]), text: (id, k) => k.split('@')[1], why: () => '', notes: () => [], changes: () => [], moved: () => false, lookHas: () => null, presets: () => [], look: () => '', lookNow: () => '', sent: () => ({}), canReset: () => true, resetText: () => '', code: () => '',
      snap: n => ({...kits[n]}), restore: (n, s) => { kits[n] = {...s}; draw(); }, undo: () => true, reset: () => true, set: (n, k, all) => { sets.push(k); kits[n] = {...(all ? {} : kits[n]), ...k}; draw(); return true; }};
    const host = {lang: () => 'en', esc: String, t: k => k, tv: k => k, ch: () => ({body}), who: ['Lucia', 'Jason'], face: () => '', trial: () => '', trialTag: () => '', blocked: () => false, hair: () => new Map(), hairAll() {}, hairWhy: () => '', barber: () => ({}), loadBarber() {}, base: () => null, render: () => draw(), paint: () => draw()};
    const root = {addEventListener: (t, f) => (heard[t] ||= []).push(f), contains: e => !e?.gone}, saved = new Map(Object.entries(store));
    const box2 = {window: win, document: doc, localStorage: {getItem: k => saved.get(k) ?? null, setItem: (k, v) => saved.set(k, String(v))}, performance, setTimeout, clearTimeout, URL, console};
    vm.runInNewContext(read('body-page.js'), box2); const P = win.BodyPage; let html = '';
    function draw() { html = P.pane(host); P.after(root, host); }
    draw(); for (let i = 0; i < 6; i++) await new Promise(r => setImmediate(r)); draw(); st.el.parentNode = box; draw();
    const row = (id, kind) => { const r = {dataset: {[kind]: id}, disabled: false, min: '-1', max: '1', style: {setProperty() {}}, value: '0'}; r.closest = s => s.includes('[data-bd-row]') && !s.includes('.bd-right') ? {dataset: {bdRow: kind === 'bdMaster' ? 'm-' + id : id}, classList: {add() {}, remove() {}}} : s.includes('data-bd-') || s.includes('#bd-page') ? r : null; return r; };
    const fire = (t, target, o = {}) => { for (const f of heard[t] || []) f({target, preventDefault() {}, clientX: 5, clientY: 5, detail: 1, ...o}); };
    const act = (a, data = {}) => P.action(a, {dataset: data}, host), slide = (r, v) => { r.value = String(v); P.input(r, host); }, letGo = async r => { P.change(r, host); await new Promise(x => setTimeout(x, 0)); };
    const press = (key, target) => { const e = {key, target, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }}; if (root.contains(target)) P.key(e, host); for (const f of last.keydown || []) f(e); };   // as in the browser: the page, then the window
    return {P, st, view, on, focus, sets, kits, saved, row, fire, act, slide, letGo, press, draw, html: () => html, card: () => doc.card?.innerHTML || '', pop: () => doc.pop, host};
  };
  { const g = await make(), v = g.view, belly = g.row('waist', 'bdMaster'), butt = g.row('butt', 'bdMaster');
    check(v.free === true && !v.held, 'Page: Free view is on at the start');
    v.drag(-250, 30); const k = v.key(), same = () => { run(v, 1); return v.key() === k; };
    for (const r of [belly, butt]) { g.fire('pointerover', r); g.fire('focusin', r); } check(same() && g.focus.length >= 2 && g.focus.every(f => !f[1]), 'Page: after a user turn, the mouse over a slider lights its part and turns nothing', JSON.stringify(g.focus));
    g.slide(belly, 0.33); g.slide(belly, 0.62); check(same() && Math.abs(g.st.vals['Weight: belly'] - 0.62) < 1e-9, 'Page: after a user turn, a moving slider changes the figure and not the view');
    await g.letGo(belly); check(same() && g.kits[0].b1 === 'b1@0.6', 'Page: let go: the size is picked, the view stays');
    g.fire('click', butt); check(same(), 'Page: Free view: a click on a slider moves nothing either');
    for (let i = 0; i < 3; i++) g.draw(); check(same(), 'Page: after a user turn, a redraw changes nothing');
    g.st.el.parentNode = null; g.draw(); check(same(), 'Page: nor another page and back (the stage is put in again)');
    g.act('bdUndo'); check(same() && !g.kits[0].b1, 'Page: nor Undo'); g.act('bdRedo'); check(same(), 'Page: nor Redo');
    for (const t of ['hair', 'body', 'saved', 'body']) g.act('bdTab', {tab: t}); check(same(), 'Page: nor another tab');
    g.act('bdAdv'); g.act('bdGroup', {group: 'hips'}); check(same(), 'Page: nor Advanced editing and an opened group'); g.act('bdGroup', {group: 'hips'}); g.act('bdAdv');
    g.act('bdResetView'); check(!v.held, 'Page: Reset view gives the view back'); }
  // a dot
  { const g = await make(), v = g.view; v.drag(100, 0); const k = v.key();
    g.on.dot({name: 'Weight: butt', part: 'butt', key: false}); check(g.st.cardName === 'Weight: butt' && g.sets.length === 0 && Object.keys(g.kits[0]).length === 0 && v.key() === k, 'Dot: a click opens its slider beside the figure; nothing changes yet, the view stays');
    const pop = g.row('butt', 'bdMaster'); g.slide(pop, 0.5); await g.letGo(pop); const ids = Object.keys(g.kits[0]).sort().join(); check(ids === 'b3,b4' && v.key() === k, 'Dot: its slider changes only its own controls (Butt: two of them)', ids); }
  // every dot: the slider that its card really holds is its own, and it changes nothing else. Simple: an easy slider and its controls; Advanced: one control
  for (const [adv, dots] of [[false, {'Weight: belly': 'master waist b1,b2', 'Weight: butt': 'master butt b3,b4', 'Weight: hip': 'master hips b5'}], [true, Object.fromEntries(SL.map(s => [s.name, `sl ${s.id} ${s.id}`]))]])
    for (const [name, want] of Object.entries(dots)) {
      const g = await make(adv ? {'axo.bodyEditor.advanced.v1': '1'} : {}), v = g.view; v.drag(100, 0); const k = v.key(); g.on.dot({name}); const [, kind, id] = /<input [^>]*data-bd-(sl|master)="([^"]+)"/.exec(g.card()) || [];
      const r = g.row(id, kind === 'sl' ? 'bdSl' : 'bdMaster'); g.slide(r, 0.5); await g.letGo(r); const got = `${kind} ${id} ${Object.keys(g.kits[0]).sort()}`;
      check(got === want && g.st.cardName === name && v.key() === k, `Dot ${name}${adv ? ', Advanced editing' : ''}: its card holds its own slider, which changes only its own part`, got); }
  { const g = await make(), v = g.view; v.drag(100, 0); const k = v.key(), seen = []; let total = 0;
    for (let i = 0; i < 40; i++) { total += 0.01; g.on.sculpt({name: 'Weight: hip', part: 'hip', delta: 0.01, total, done: false}); seen.push(g.st.vals['Weight: hip']); } const mid = g.sets.length; g.on.sculpt({name: 'Weight: hip', part: 'hip', delta: 0, total, done: true});
    check(mid === 0 && seen.every((x, i) => near(x, (i + 1) / 100, 1e-6)), 'Dot dragged: the size follows smoothly, step by step', seen.slice(-1)[0]); check(g.sets.length === 1 && JSON.stringify(g.kits[0]) === '{"b5":"b5@0.4"}' && v.key() === k, 'Dot dragged: let go, one pick, only its own slider, the view stays', JSON.stringify(g.kits[0]));
    g.on.sculpt({name: 'Weight: hip', delta: 5, total: 5, done: false}); g.on.sculpt({name: 'Weight: hip', delta: -0.1, total: 4.9, done: false}); check(near(g.st.vals['Weight: hip'], 0.9), 'Dot dragged past the biggest size: back works at once'); g.on.sculpt({name: 'Weight: hip', delta: 0, total: 4.9, done: true}); g.act('bdUndo'); check(g.kits[0].b5 === 'b5@0.4', 'Dot dragged: one Undo for one drag'); }
  { const g = await make({'axo.bodyEditor.advanced.v1': '1'}); g.on.sculpt({name: 'Weight: hip', delta: 5, done: false}); g.on.sculpt({name: 'Weight: hip', delta: -0.1, done: false}); check(near(g.st.vals['Weight: hip'], 0.9), 'Dot dragged past the biggest size, Advanced editing: back works at once', g.st.vals['Weight: hip']);
    g.on.sculpt({name: 'Weight: hip', delta: 0, done: true}); check(JSON.stringify(g.kits[0]) === '{"b5":"b5@0.9"}', 'Dot dragged, Advanced editing: only its own control', JSON.stringify(g.kits[0])); }
  // Escape: one press, one thing. The card first, then the big view, wherever the focus is
  for (const where of ['on the card\'s slider', 'nowhere']) { const g = await make({'axo.bodyEditor.advanced.v1': '1'}), big = () => /id="bd-stagebox"[^>]*\bbig\b|class="[^"]*\bbig\b[^"]*" id="bd-stagebox"/.test(g.html()), out = {gone: true}, seen = []; g.act('bdBig'); g.on.dot({name: 'Weight: hip'}); seen.push(`${!!g.st.cardName} ${big()}`);
    g.press('Escape', where === 'nowhere' ? out : g.pop()); seen.push(`${!!g.st.cardName} ${big()}`); g.press('Escape', out); seen.push(`${!!g.st.cardName} ${big()}`); check(seen.join() === 'true true,false true,false false', `Escape, the focus ${where}: the card closes first, the big view with the next press`, seen.join()); }
  // Free view off, remembered; the dots' switch
  { const g = await make(), v = g.view, butt = g.row('butt', 'bdMaster'); g.act('bdFree'); check(v.free === false && g.saved.get('axo.bodyEditor.freeView.v1') === '0', 'Page: Free view off is kept on this PC');
    const k = v.key(); g.fire('pointerover', butt); check(v.key() === k, 'Free view off: the mouse over a slider still turns nothing');
    g.fire('pointerdown', butt); g.fire('click', butt, {clientX: 80}); check(v.key() === k, 'Free view off: a slider that was dragged turns nothing'); g.fire('pointerdown', butt); g.fire('click', butt); check(v.key() !== k, 'Free view off: a click on a slider shows its part');
    const h = await make({'axo.bodyEditor.freeView.v1': '0', 'axo.bodyEditor.dots.v1': '0'}); check(h.view.free === false && h.st.calls.filter(c => c[0] === 'dots').every(c => c[1] === null), 'Page: both choices are there again next time'); }

  { const g = await make(); g.act('bdAdv'); g.act('bdSculpt'); check(/class="bd-how">bdSculptHint</.test(g.html()), 'Page: Sculpt says what it does in the line under the figure'); g.act('bdSculpt'); check(/class="bd-how">bdHow</.test(g.html()), 'Page: else that line says how to move the view'); }

  // a module is read as a whole before its imports are looked for: only a SyntaxError means that the browser could not read it
  for (const f of ['body3d/stage.js', 'body3d/view.js']) { let bad = ''; try { await import('data:text/javascript;base64,' + Buffer.from(read(f)).toString('base64')); } catch (e) { if (e?.name === 'SyntaxError') bad = e.message; } check(!bad, `Files: ${f} can be read by the browser`, bad); }

  // ---- the stage's own methods that touch the view or light a part (they need no WebGL), taken from stage.js, on a real view
  { const s = read('body3d/stage.js'), names = ['who', 'seeInk', 'view', 'measureTall', 'free', 'side', 'reset', 'moved', 'turn', 'focus', 'live', 'lit', 'pad', 'refit'];
    const text = n => { const a = s.indexOf(`\n  ${n}(`) + 1, line = s.slice(a, s.indexOf('\n', a)); return line.split('{').length === line.split('}').length ? line : s.slice(a, s.indexOf('\n  }\n', a) + 4); };
    const own = vm.runInNewContext(`({${names.map(text).join(',\n')}})`, {clamp: V.clamp, wrapPi: V.wrapPi, DEG, WHO: ['lucia', 'jason'], VIEWS: ['full', 'face', 'upper', 'waist', 'legs', 'arms', 'back']});
    const stage = (free = true) => { const calls = [], view = new View(), tall = {lucia: 17, jason: 18.6}, fig = w => ({b: {mark: {head: tall[w]}}, floor: 0, group: {}, setFade() {}, setPose() {}, w});
      const st = Object.assign(Object.create(own), {cam: view, calls, cur: 'lucia', viewName: 'full', home: 'full', aspect: 0.77, focusName: null, el: {classList: {toggle() {}}}, fig, figs: {lucia: fig('lucia'), jason: fig('jason')}, syncBefore() {}, kick() { calls.push('kick'); }, renderDots() { calls.push('dots'); }, glow: {name: [null, null], slot: 0}, setGlowTarget() { calls.push('light ' + this.focusName); this.glow.name[0] = this.focusName; }, emit: (n, d) => calls.push(`${n} ${d.name} ${d.held}`),
        framed(n, asp, f) { const F = n === 'face' ? FACE : FULL, k = ((f?.w || this.cur) === 'jason' ? 1.09 : 1) / (1 - (this.padTop || 0) / 1000); return {...F, ty: F.ty * k, dist: F.dist * k, full: F.full * k}; }});
      st.free(free); st.view('full', {auto: true, now: true}); calls.length = 0; return st; };
    { const st = stage(); st.cam.drag(90, 0); const k = st.cam.key(); st.focus('Weight: butt'); check(['light Weight: butt', 'dots', 'kick'].every(c => st.calls.includes(c)) && st.cam.key() === k && !st.focusTurn, 'Stage: pointing at a slider lights its part, and the view stays', st.calls.join());
      st.calls.length = 0; st.focus(null); check(st.calls.includes('light null'), 'Stage: and the light goes when the mouse leaves'); st.focus('Weight: butt', {turn: true}); check(!st.focusTurn, 'Stage: with Free view no slider may turn the figure, not even by a click'); const g = stage(false); g.focus('Weight: butt', {turn: true}); check(g.focusTurn === true, 'Stage: without it a click may'); }
    { const st = stage(), on = []; st.focus('Weight: butt'); on.push(st.lit()); st.live(true); on.push(st.lit()); st.live(false); st.focus('Weight: butt'); on.push(st.lit()); st.focus(null); on.push(st.lit()); st.focus('Weight: butt'); on.push(st.lit()); check(on.join() === '1,0,0,0,1', 'Stage: the light says which part, and goes while its size changes, until the part is pointed at again', on.join()); }
    { const st = stage(); check(st.view('face', {auto: true}) === true && st.viewName === 'face', 'Stage: the page chooses the view until the user does'); st.turn(20); const k = st.cam.key(); st.calls.length = 0;
      check(st.view('full', {auto: true}) === false && st.cam.key() === k && !st.calls.some(c => /^moved/.test(c)) && st.seeInk('any', {auto: true}) === false && st.cam.key() === k, 'Stage: after a user turn the page gets no for its views and tattoos');
      st.pad(120); check(st.cam.key() === k, 'Stage: a taller row of buttons (another language) does not move it either'); st.reset(); check(!st.cam.held && st.home === 'full' && near(st.cam.tyT, FULL.ty / (1 - 0.12)), 'Stage: Reset view goes to the view of the open tab, below the buttons'); }
    { const st = stage(), a = st.cam.distT; st.pad(120); check(st.cam.distT > a * 1.1, 'Stage: while the user has no view of his own, the figure makes room for the buttons'); }
    { const st = stage(); st.cam.drag(200, 20); run(st.cam); const c = st.cam, at = ['yaw', 'pitch', 'dist', 'ty', 'ox', 'oy'].map(n => c[n].x), turn = [c.yawT, c.pitchT, c.oxT, c.oyT].join(); st.who(1); check(at.every((x, i) => x === c[['yaw', 'pitch', 'dist', 'ty', 'ox', 'oy'][i]].x) && [c.yawT, c.pitchT, c.oxT, c.oyT].join() === turn && c.held, 'Stage: Lucia to Jason: no jump, the turn stays');
      let most = 0; for (let i = 0; i < 120; i++) { const y = c.ty.x; c.step(1 / 60); most = Math.max(most, Math.abs(c.ty.x - y)); } check(near(c.ty.x, c.tyT, 1e-3) && most < 0.06, 'Stage: and it glides to his height', most.toFixed(3)); }
    for (const v of ['front', 'back', 'left', 'right']) { const st = stage(); check(st.side(v) === true && st.cam.held && st.calls.includes('moved full true'), `Stage: ${v}: a view the user chose`); } }

  // ---- how the stage uses the view, and the words
  { const s = read('body3d/stage.js'), p = read('body-page.js');
    check(!/turn: true/.test(p.replace(/if \(name\) stage\.focus\(name, \{turn: true\}\);/, '')) && /ui\.free \|\| r\.disabled\) return;/.test(p), 'Text: the page asks for a turn in one place only: a click, Free view off');
    check((p.match(/stage\.view\(ui\.home, \{auto: true\}\)/g) || []).length === 1 && (p.match(/\bstage\??\.view\(/g) || []).length === 2, 'Text: a view without auto comes only from the framing buttons');
    const own = s.match(/\b(C|cam)\.(yaw|pitch|dist|ty|ox|oy)T?(\.x)? [-+]?= [^;]*;/g) || [];
    check(own.length === 1 && s.includes(`if (this.spinOn) { ${own[0]}`) && /C\.place\(cam\)/.test(s), 'Text: the stage changes the view only through view.js (but for its slow spin)', own.join(' '));
    check((p.match(/\.spin\??\.?\(/g) || []).length === 1 && /stage\.spin\(false\)/.test(p), 'Text: and the page never starts that spin'); }
  { const box = {window: {UI_COPY: Object.fromEntries(['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'].map(l => [l, {}]))}}; vm.runInNewContext(read('body-page.locales.js'), box); const T = box.window.UI_COPY, keys = ['bdViewBar', 'bdFree', 'bdFreeSay', 'bdHow', 'bdHowTouch', 'bdSide_front', 'bdSide_back', 'bdSide_left', 'bdSide_right', 'bdResetView', 'bdPopClose'];
    for (const l of Object.keys(T)) check(keys.every(k => typeof T[l][k] === 'string' && T[l][k].trim() && !/—/.test(T[l][k]) && (l === 'en' || T[l][k] !== T.en[k])), `Words: ${l}: all ${keys.length}, in its own language`); }
};

if (require.main === module) {
  let n = 0, bad = 0; const check = (ok, text, more = '') => { n++; if (!ok) { bad++; console.log('FAIL ' + text + (more !== '' ? ' [' + more + ']' : '')); } };
  module.exports({check}).then(() => { console.log(`${bad ? 'FAIL' : 'PASS'} Body Editor, the view and the dots: ${n - bad} of ${n} checks`); process.exit(bad ? 1 : 0); }, e => { console.log('FAIL ' + (e.stack || e)); process.exit(1); });
}
