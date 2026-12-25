'use strict';
// 2026-12-16 Body Editor (Trial, 1.2.7; the owner: "butter smooth dummy that can be customized and can go in save", "better than
// Save Garage's", "a dot on the body so we can see what we are adjusting, something advanced"). A category of its own after
// Characters. Left: the live 3D figure (ui/body3d/stage.js, loaded when the page opens; the real Lucia and Jason, or an empty stage). Right:
// Lucia | Jason, and the tabs Body, Hair, Beard (Jason), Saved.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
//
// One truth: the body is Characters' own picks (ui/characters.js, CH.body: its small API) and the hair is the Hair editor's
// basket.hair (through the host); nothing here keeps a copy of them. Prepare changes sends them with the existing code.
// What this page keeps: which tab and groups are open, the stage's switches, Undo / Redo of its own steps, and "My bodies"
// (localStorage, this PC only).
//
// Butter smooth: while a slider is dragged the page is not drawn again; the figure follows every input event (stage.set,
// soft springs in core.js) and the number shows the amount that will be written. On release the thumb glides to that amount
// and only then is it picked (one draw of the page, a morph: scroll, focus and the stage stay).
//
// The user's view always wins (issue 32): the page asks the stage for a view only with {auto: true}, which never moves a view the
// user chose; the mouse over a slider only lights its part. A click on a dot opens its slider beside the figure (ui.pop).
//
//   window.BodyPage.pane(host)            the category's HTML      .after(root, host)  after each draw: mount and feed the stage
//   .action(action, el, host) -> bool     its bd* buttons          .input / .change(el, host), .key(event, host) -> bool
//   .count(host)  picks for the tile      .reset()                 another save: its own Undo history goes
(() => {
  const HEX8 = /^[0-9a-f]{8}$/, HEX6 = /^#[0-9a-f]{6}$/i, WHO_KEY = ['lucia', 'jason'];   // the stage's pictures name the figure
  const MINE_KEY = 'axo.bodyEditor.mine.v1', MINE_MOST = 40;
  // the body part groups, each with its sliders (the engine's English names), the camera and the slider a click on the figure focuses
  const GROUPS = [
    {id: 'chest', view: 'upper', main: 'Chest: volume', names: ['Chest: volume', 'Weight: chest', 'Other: control b0eae798', 'Chest: lift', 'Chest: height', 'Other: control 2651eb30', 'Muscle: chest']},
    {id: 'waist', view: 'waist', main: 'Weight: belly', names: ['Weight: belly', 'Other: control 7de8f05d', 'Weight: obliques', 'Muscle: belly', 'Muscle: obliques']},
    {id: 'hips', view: 'waist', main: 'Weight: hip', names: ['Weight: hip', 'Weight: butt', 'Butt: shape', 'Hip: height', 'Muscle: hip', 'Muscle: butt']},
    {id: 'legs', view: 'legs', main: 'Weight: thigh', names: ['Weight: thigh', 'Thigh: upper width', 'Weight: calf', 'Muscle: thigh', 'Muscle: calf']},
    {id: 'arms', view: 'arms', main: 'Weight: upper arm', names: ['Weight: shoulder', 'Weight: upper arm', 'Weight: forearm', 'Muscle: shoulder', 'Muscle: upper arm', 'Muscle: biceps', 'Muscle: triceps', 'Muscle: forearm']},
    {id: 'back', view: 'back', main: 'Weight: back', names: ['Weight: back', 'Weight: neck', 'Muscle: back', 'Muscle: neck']},
    {id: 'extra', view: 'upper', main: '', names: []}                                  // (2026-12-24 only for a control a later table brings: the three late ones stand with the chest and the belly)
  ];
  // the figure's own regions (data.bodies[who].region) and the group a click on each opens
  const REGION = {back: 'back', belly: 'waist', butt: 'hips', calf: 'legs', chest: 'chest', forearm: 'arms', hip: 'hips', neck: 'back', obliques: 'waist', shoulder: 'arms', thigh: 'legs', 'upper arm': 'arms'};
  // the engine's table got names for these three later: the figure, the groups and the words here know them by the game's own number, found by the slider's id
  const LATE = {e6ddd8d7: '2651eb30', '7adb761f': '7de8f05d', '1f4b44fb': 'b0eae798'}, LATE_NAME = {'2651eb30': 'bdLate1', '7de8f05d': 'bdLate2', 'b0eae798': 'bdLate3'};
  const VIEWS = ['full', 'face', 'upper', 'waist', 'legs', 'arms', 'back'], CHIPS = ['full', 'upper', 'waist', 'legs', 'arms'], SIDES = ['front', 'back', 'left', 'right'], POSES = ['relaxed', 'strong', 'proud', 'open'];
  const WEIGHTS = ['back', 'belly', 'butt', 'calf', 'chest', 'forearm', 'hip', 'neck', 'obliques', 'shoulder', 'thigh', 'upper arm'].map(p => 'Weight: ' + p);
  const MUSCLES = ['back', 'belly', 'biceps', 'butt', 'calf', 'chest', 'forearm', 'hip', 'neck', 'obliques', 'shoulder', 'thigh', 'triceps', 'upper arm'].map(p => 'Muscle: ' + p);
  // The simple view (the owner, 2026-12-16: "too many customizations at once is too much ... like in advanced, they can press
  // advanced editing"): at most 8 easy sliders with everyday names. Each moves the game's controls of its part together, every
  // part keeping its own difference. Its number is the middle of its ±1 controls (a 0..1 control only follows: it cannot go
  // below 0). dot: the control whose dot on the figure stands for it (none for the whole body).
  const UP = /^Muscle: |^Butt: shape$|^Thigh: upper width$/;                      // the controls that only go up (0..1)
  const E = (key, names, dot) => { const lo = names.some(y => !UP.test(y)) ? -1 : 0; return {key, names, dot, lo, hi: 1, step: lo < 0 ? 0.1 : 0.2, core: lo < 0 ? names.filter(y => !UP.test(y)) : names}; };
  const EASY = [
    [E('weight', WEIGHTS, null), E('muscle', MUSCLES, null), E('chest', ['Chest: volume', 'Weight: chest'], 'Chest: volume'), E('waist', ['Weight: belly', 'Weight: obliques'], 'Weight: belly'),
      E('hips', ['Weight: hip'], 'Weight: hip'), E('butt', ['Weight: butt', 'Butt: shape'], 'Weight: butt'), E('legs', ['Weight: thigh', 'Weight: calf', 'Thigh: upper width'], 'Weight: thigh'),
      E('arms', ['Weight: upper arm', 'Weight: forearm', 'Weight: shoulder'], 'Weight: upper arm')],
    [E('weight', WEIGHTS, null), E('muscle', MUSCLES, null), E('chest', ['Weight: chest', 'Muscle: chest'], 'Weight: chest'), E('belly', ['Weight: belly', 'Weight: obliques'], 'Weight: belly'),
      E('shoulders', ['Weight: shoulder', 'Muscle: shoulder'], 'Weight: shoulder'), E('arms', ['Weight: upper arm', 'Weight: forearm', 'Muscle: biceps', 'Muscle: triceps', 'Muscle: upper arm', 'Muscle: forearm'], 'Weight: upper arm'),
      E('legs', ['Weight: thigh', 'Weight: calf', 'Muscle: thigh', 'Muscle: calf'], 'Weight: thigh'), E('back', ['Weight: back', 'Muscle: back'], 'Weight: back')]
  ];
  const md = (n, key) => EASY[n].find(e => e.key === key) || null;                // a slider that moves many: 'weight' and 'muscle' are the whole body
  // 2026-12-24 (the owner: "each details ... more rounded, up, down ... super amazing customization and control", "then you can put numbers"): the fine
  // sliders under an easy slider (its Details: closed at first, one part open at a time). All 35 controls of the game are in one of them; a control that
  // shapes two parts (the hips and the butt) stands in both: it is the same control. view: what the figure may show then (never over the user's own view)
  const ARM = ['Weight: upper arm', 'Weight: forearm', 'Muscle: upper arm', 'Muscle: biceps', 'Muscle: triceps', 'Muscle: forearm'], SHOULDER = ['Weight: shoulder', 'Muscle: shoulder', 'Weight: neck', 'Muscle: neck'], BACK = ['Weight: back', 'Muscle: back'];
  const HIP = ['Weight: hip', 'Hip: height', 'Thigh: upper width', 'Muscle: hip'], BUTT = ['Weight: butt', 'Butt: shape', 'Muscle: butt'], LEG = ['Weight: thigh', 'Thigh: upper width', 'Weight: calf', 'Muscle: thigh', 'Muscle: calf'];
  const part = (view, names) => ({view, names}), CHEST = part('upper', GROUPS[0].names), BELLY = part('waist', GROUPS[1].names);
  const FINE = [
    {chest: CHEST, waist: BELLY, hips: part('waist', HIP), butt: part('back', [...BUTT, ...HIP]), legs: part('legs', LEG), arms: part('arms', [...ARM, ...SHOULDER, ...BACK])},
    {chest: CHEST, belly: BELLY, shoulders: part('upper', SHOULDER), arms: part('arms', ARM), legs: part('legs', [...LEG, ...HIP.filter(y => !LEG.includes(y)), ...BUTT]), back: part('back', BACK)}
  ];
  // what the two ends of a control do, in a few words (bdFh_...)
  const ENDS = {'Chest: volume': 'size', 'Weight: butt': 'size', 'Weight: belly': 'size', 'Butt: shape': 'round', 'Other: control b0eae798': 'round', 'Other: control 7de8f05d': 'round', 'Chest: lift': 'lift', 'Chest: height': 'high', 'Hip: height': 'high',
    'Other: control 2651eb30': 'apart', 'Weight: hip': 'wide', 'Weight: obliques': 'wide', 'Weight: shoulder': 'wide', 'Thigh: upper width': 'top'};
  const endsOf = name => 'bdFh_' + (ENDS[name] || (/^Muscle: /.test(name) ? 'muscle' : 'full'));
  const ADV_KEY = 'axo.bodyEditor.advanced.v1', FREE_KEY = 'axo.bodyEditor.freeView.v1', DOTS_KEY = 'axo.bodyEditor.dots.v1', MODE_KEY = 'axo.bodyEditor.mode.v1';
  // Quick shapes: our own picks, inside the game's steps (each is snapped to an amount the game has); checked by picture
  const W = (v, more = {}) => ({...Object.fromEntries(WEIGHTS.map(n => [n, v])), ...more}), M = (v, more = {}) => ({...Object.fromEntries(MUSCLES.map(n => [n, v])), ...more});
  const QUICK = [
    [{id: 'slim', v: W(-0.5, {'Weight: chest': -0.3, 'Weight: butt': -0.3, 'Weight: hip': -0.3})},
      {id: 'fit', v: {...W(-0.2, {'Weight: belly': -0.5, 'Weight: obliques': -0.4}), ...M(0.4, {'Muscle: belly': 0.6})}},
      {id: 'curvy', v: W(0.05, {'Weight: hip': 0.45, 'Weight: butt': 0.45, 'Weight: thigh': 0.3, 'Weight: chest': 0.3, 'Weight: obliques': -0.2, 'Weight: belly': -0.1, 'Chest: volume': 0.4, 'Butt: shape': 0.4, 'Thigh: upper width': 0.3})},
      {id: 'hourglass', v: W(-0.15, {'Weight: hip': 0.5, 'Weight: butt': 0.45, 'Weight: thigh': 0.2, 'Weight: chest': 0.35, 'Weight: obliques': -0.6, 'Weight: belly': -0.5, 'Chest: volume': 0.45, 'Chest: lift': 0.3, 'Butt: shape': 0.45, 'Thigh: upper width': 0.3, 'Hip: height': 0.1})},
      {id: 'strong', v: {...W(0.1, {'Weight: belly': -0.3}), ...M(0.6, {'Muscle: belly': 0.8, 'Muscle: shoulder': 0.8, 'Muscle: back': 0.8})}},
      {id: 'full', v: W(0.7, {'Weight: chest': 0.6, 'Weight: belly': 0.8, 'Chest: volume': 0.4, 'Butt: shape': 0.3, 'Thigh: upper width': 0.4})}],
    [{id: 'slim', v: W(-0.6, {'Weight: neck': -0.4})},
      {id: 'fit', v: {...W(-0.2, {'Weight: belly': -0.5, 'Weight: obliques': -0.4}), ...M(0.4)}},
      {id: 'athletic', v: {...W(-0.1, {'Weight: belly': -0.4, 'Weight: obliques': -0.3}), ...M(0.6, {'Muscle: belly': 0.8, 'Muscle: shoulder': 0.8})}},
      {id: 'bodybuilder', v: {...W(0.2, {'Weight: belly': -0.5, 'Weight: obliques': -0.4, 'Weight: shoulder': 0.4, 'Weight: chest': 0.4}), ...M(1)}},
      {id: 'strongman', v: {...W(0.6, {'Weight: belly': 0.6, 'Weight: neck': 0.6}), ...M(0.6)}},
      {id: 'heavy', v: W(0.9, {'Weight: shoulder': 0.6, 'Weight: neck': 0.7})}]
  ];
  // the figure and its words stay for everybody (the plan's rule): a preset whose name in the engine's data is not, is not offered here
  const ROUGH = /booty|boob|thicc|\u{1F351}|\u{1F346}/iu;
  // Lucia's own hair of before the story's haircut: the style and the colour the game itself gives her there (385 saves read)

  // ---- this page's own state (the picks themselves are Characters' and the Hair editor's)
  const ui = {who: 0, tab: 'body', open: new Set(), view: 'full', home: 'full', free: true, pop: null, pose: 'relaxed', compare: 'off', dots: true, tape: false, sculpt: false, big: false, presetsAll: false, presetQ: '',
    code: '', codeBad: false, codeOk: '', mineName: '', mineGone: null, saySaved: '', peek: false,
    fine: '',                                                                         // the easy slider whose Details are open
    typing: null, numSay: null};                                                      // a number being typed {id, n, text}; the short line under a slider after one {id, n, text}
  // 2026-12-22 (the owner: "Remove them. Just keep the body slider"): hair, beard and tattoos are the Look builder's only (app.js bodyFor)
  const TABS = ['body', 'saved'];
  try { ui.adv = localStorage.getItem(ADV_KEY) === '1'; } catch { ui.adv = false; }   // the simple view first; the choice is kept on this PC
  try { ui.free = localStorage.getItem(FREE_KEY) !== '0'; ui.dots = localStorage.getItem(DOTS_KEY) !== '0'; } catch { /* Free view and the dots start on */ }
  // 2026-12-22 (the owner: "If a person finished his outfit, whatever he put on the guy, it will show in the body slider"): what the figure wears.
  // 'look': the same dressed person the Look builder shows (its draft, else the save; a woman's look on Lucia, a man's on Jason), on ui/stage3d.js
  // with the sliders' moves (ui/stage3d-body.js); 'sport': the Body Editor's own figure in sports clothes, with the dots, the tape and Compare
  try { ui.mode = localStorage.getItem(MODE_KEY) === 'sport' ? 'sport' : 'look'; } catch { ui.mode = 'look'; }
  const keep = (key, on) => { try { localStorage.setItem(key, on ? '1' : '0'); } catch { /* this page only */ } };
  const hist = [[], []], fut = [[], []];
  let stage = null, stageErr = '', stageLoading = false, stageSent = {}, hooked = false, hostNow = null;
  let wheelOn = false;                                                                 // the figure was clicked: the wheel zooms it
  const pics = new Map(), picQueue = [];   // quick shape pictures: `${who}:${id}:${figure}` -> blob URL
  const picKey = (n, id) => n + ':' + id + ':' + (stage?.shows?.() || '');
  let live = null;                         // a slider being dragged: {id | master, n, values (figure), start}
  let glide = 0, glideStop = null;                                                   // a thumb gliding to its amount, and how to stop it

  // ---- words: ui/body-page.locales.js (bd...), the Characters body words (chb_...), and the app's own
  const words = (host, key) => { const T = window.UI_COPY || {}, l = host.lang(); return T[l]?.[key] ?? T.en?.[key] ?? key; };
  const say = (host, key, vars = {}) => String(words(host, key)).replace(/\{(\w+)\}/g, (m, k) => Object.hasOwn(vars, k) ? String(vars[k]) : m);
  const x = (host, key, vars) => host.esc(say(host, key, vars));
  const api = host => host.ch()?.body || null;
  const qa = sel => typeof document.querySelectorAll === 'function' ? [...document.querySelectorAll(sel)] : [];
  const figName = name => String(name).replace(/^Other: control /, 'Other: ');
  const amt = a => { const v = Math.round(a * 100); return v === 0 ? '0' : (v > 0 ? '+' : '−') + Math.abs(v); };   // 2026-12-24 the page speaks in 100s: the game's 1.0 is 100
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const less = () => { try { return !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches; } catch { return false; } }, reduced = () => !!window.LiteMode?.on?.() || less();   // (Lite mode: the page jumps, the figure moves as always)

  const touch = () => { try { return !!window.matchMedia?.('(pointer: coarse)').matches; } catch { return false; } };

  let tcache = null;                                                                  // the table of this draw (a slider moving reads it each frame)
  function table(host) {
    const B = api(host); if (!B) return [];
    if (tcache && tcache.lang === host.lang() && tcache.B === B) return tcache.list;
    const list = B.table().map(s0 => {
      const late = LATE[s0.id], own = 'bdF_' + s0.id, named = words(host, own), s = late ? {...s0, name: 'Other: control ' + late, label: say(host, LATE_NAME[late])} : named === own ? s0 : {...s0, label: named};   // (an everyday name, one for each control)
      const am = s.opts.map(o => o[0]), lo = Math.min(0, ...am), hi = Math.max(...am), g = GROUPS.find(y => y.names.includes(s.name))?.id || 'extra';
      return {...s, lo, hi, group: g, fig: figName(s.name), late: !!late};
    });
    tcache = {lang: host.lang(), B, list};
    return list;
  }
  const byId = (host, id) => table(host).find(s => s.id === id) || null;
  // the figure's values: {figure name: amount} of the body after the edit (not set: 0), or of the save (before)
  function figValues(host, n, kits = null) {
    const B = api(host), out = {};
    for (const s of table(host)) { const k = kits ? kits[s.id] || '' : B.kit(n, s.id), a = k ? B.amountOf(s.id, k) : null; out[s.fig] = a ?? 0; }
    return out;
  }
  const nearest = (s, v) => s.opts.reduce((b, o) => !b || Math.abs(o[0] - v) < Math.abs(b[0] - v) ? o : b, null);
  const amountNow = (host, n, s) => { const k = api(host).kit(n, s.id); return k ? api(host).amountOf(s.id, k) : null; };
  const redraw = host => { if (host) (host.paint || host.render)(); };              // this page's own part (nothing Prepare sends changed)
  const why = (host, n) => api(host) ? api(host).why(n) : 'none';
  const off = (host, n) => !!why(host, n) || host.blocked();

  // ---- Undo / Redo of this page's steps: the body picks and the hair picks of one character, as they were
  const snapNow = (host, n) => ({body: api(host).snap(n), hair: [...(host.hair(n) || new Map())], ink: host.tatSnap?.(n) || null});
  function step(host, n, fn) {                                                       // a change: remember the state before it
    const before = snapNow(host, n), was = fut[n].splice(0);                         // remembered first: the change draws the page (Undo on)
    hist[n].push(before);
    const done = fn();
    if (done) { const now = snapNow(host, n); for (const k of ['hair', 'ink']) if (JSON.stringify(now[k]) === JSON.stringify(before[k])) delete before[k]; }   // a body code may bring hair and tattoos; else Undo leaves them alone (the Look builder's picks)
    if (!done) { hist[n].pop(); fut[n].push(...was); } else if (hist[n].length > 60) hist[n].shift();
    return done;
  }
  function back(host, n, from, to) {
    const s = from[n].pop(); if (!s) return false;
    const cur = snapNow(host, n); for (const k of ['hair', 'ink']) if (!s[k]) delete cur[k];
    to[n].push(cur);
    if (s.hair) host.hairAll(n, s.hair); if (s.ink) host.tatAll?.(n, s.ink); api(host).restore(n, s.body);
    return true;
  }
  // the tabs with files of their own (ui/body-tattoos.js, ui/body-share.js), and what they get from this page
  const TAT = () => window.BodyTattoos || null, SHARE = () => window.BodyShare || null;
  const PAGE = {who: () => ui.who, picksShow: () => picksShow(), step, off, stage: () => stage && {seeInk: id => stage.seeInk?.(id, {auto: !askedInk})}, redraw: host => (host.paint || host.render)(), again: () => redraw(hostNow), soft: host => (host.soft || host.render)(),
    feed: () => { if (hostNow) feed(hostNow); }, view: v => { if (VIEWS.includes(v)) goHome(v); }};
  // the view this tab would like (Reset view goes there); the stage takes it only while the user has not chosen one
  const goHome = v => { ui.home = v; stageSent.view = null; };
  let askedInk = false;                                                               // "Show it on the body" was clicked: the user asks for that view

  // ---- the stage (ui/body3d/stage.js), made once and kept; the page's HTML is drawn again often, the stage never
  function stageWords(host) {                                                          // the stage's own keys (stage.js WORDS), and ours
    const out = {stage: say(host, 'bdStageLabel') + '. ' + say(host, 'bdDrag'), before: say(host, 'bdBefore'), after: say(host, 'bdAfter'), split: say(host, 'bdSplit'), waist: say(host, 'bdWaist'),
      hips: say(host, 'bdHips'), chest: say(host, 'bdChestM'), thigh: say(host, 'bdThigh'), arm: say(host, 'bdArm'), height: say(host, 'bdHeight'), cm: say(host, 'bdCm'), onFigure: say(host, 'bdOnFigure'), lucia: host.who[0], jason: host.who[1]};
    for (const k of ['bdStageLabel', 'bdDrag', 'bdLoading']) out[k] = say(host, k);
    return out;
  }
  // the real Lucia and Jason (issue 32): the stage loads them the way the Look builder does (ui/stage3d.js), only while the user has that 3D
  // switch on. Until then, and when they cannot load, the stage is empty and says why: the old dummy is never shown (the owner, 2026-12-22)
  const live3d = () => { try { return window.Stage3D?.enabled?.() === true ? window.Stage3D.tools || null : null; } catch { return null; } };
  const isReal = n => !!stage && (!stage.shows || stage.shows(n) === 'real');            // the real figure of this character stands there
  const picksShow = () => !!stage && stage.picks !== false;                                    // may the figure wear a hair style, a beard or a tattoo that is only picked?
  let bad3d = {};                                                                     // whose real figure could not be had: {lucia, jason}
  // the dressed figure: the stage of the Look builder (ui/stage3d.js) behind the few calls this page makes; what it has no use for does nothing
  const VIEW3 = {full: 'full', face: 'face', upper: 'top', waist: 'top', legs: 'legs', arms: 'top', back: 'back'};
  const dressedOk = () => ui.mode === 'look' && !!live3d() && !!window.Stage3D?.create && !!window.LookBuilder?.figure;
  function makeDressed() {
    let n = 0, alive = true, a = null;
    // 2026-12-23 ONEFIG: ONE figure for everything: the studio's own figure (LookBuilder.lend) when it is there, so nothing loads again either way;
    // else one of this page's own, which another figure starting lets go when it is out of view (Stage3D.create's owner/drop)
    const lent = window.LookBuilder?.lend?.() || null, el = lent ? lent.el : document.createElement('div'); if (!lent) el.className = 'bd-dressed';
    const st = lent ? lent.st : window.Stage3D.create({owner: 'body', drop: () => { if (a && stage === a) dropStage(); else st.dispose(); }, tier: 'face', notes: false, ink: {load: () => import('./stage3d-ink.js'), url: id => hostNow?.tatUrl?.(id) || ''}});
    st.on('failed', () => { if (!alive) return; ui.mode = 'sport'; newStage(); });   // (no dressed figure: the sports one)
    if (!lent) st.mount(el);
    let asked = false;                                                              // the first framing is the page's; after it the page only asks ('auto')
    const none = () => {}; a = {kind: 'look', el, st, picks: true, card: null, snapshot: o => st.photo({w: o?.w, h: o?.h}),
      who(k) { n = k === 1 ? 1 : 0; }, shows: () => 'look', measure: () => null, mount(box) { box.appendChild(el); },
      set(values) { return st.setBody(WHO_KEY[n], values); }, look(f) { return st.setLook(WHO_KEY[n], f.pieces, {npc: f.npc, tones: f.tones, hair: f.hair, eyes: f.eyes || null, cos: f.cos || null, skin: f.skin || null}); }, ink(list) { return st.setInk(WHO_KEY[n], list); },
      view(v) { st.view(VIEW3[v] || 'full'); }, home(v) { const go = st.view(VIEW3[v] || 'full', asked ? 'auto' : 'page'); asked = true; return go; }, reset() { st.view('full', 'page'); }, turn(d) { st.turn(d < 0 ? -1 : 1); },
      side(v) { st.view(v === 'back' ? 'back' : 'full'); if (v === 'left' || v === 'right') { const d = v === 'left' ? -1 : 1; st.turn(d); setTimeout(() => { if (alive) st.turn(d); }, 480); } },
      dispose() { alive = false; if (lent) window.LookBuilder.giveBack(); else { st.dispose(); el.remove(); } }};   // (a borrowed one goes back to the studio)
    for (const k of ['before', 'focus', 'compare', 'pad', 'free', 'pose', 'dots', 'live', 'tape', 'sculpt', 'value', 'hair', 'beard', 'brows', 'seeInk', 'spin', 'avoid', 'on']) a[k] = none;
    return a;
  }
  // what the dressed figure shows: the Look builder's figure of this character (pieces, face, hair, tattoos) and this page's body, live
  function feedLook(host) {
    const n = ui.who, f = window.LookBuilder?.figure?.(null, n); if (!f) return;
    send('who', n, () => stage.who(n));
    send('look', [n, f.pieces, f.npc, f.tones, f.hair, f.eyes || null, (f.cos || []).map(c=>c.id), f.skin || null], () => { void stage.look(f); });   // (2026-12-23 and the eyes)
    send('lookInk', [n, f.ink], () => { void stage.ink(f.ink); });
    if (!live && !ui.peek) send('set', [n, figValues(host, n)], () => { void stage.set(figValues(host, n)); });
    send('view', ui.home, () => { if (stage.home(ui.home) === true) onMoved({name: ui.home}); });   // (the framing this tab would like; the user's own view stays: the outfit stage keeps it)
  }
  // the page left, or the other figure asked for: this one goes (one heavy 3D figure at a time on this PC: the Look builder's goes when its page is left)
  function dropStage() { if (!stage) return; closePop(); try { stage.spin(false); stage.dispose?.(); } catch { /* gone */ } stage = null; stageSent = {}; live = null; }
  function newStage() { bad3d = {}; if (!stage) return; closePop(); try { stage.dispose?.(); } catch { /* gone */ } stage = null; stageErr = ''; stageSent = {}; redraw(hostNow); }
  async function makeStage(host) {
    if (stage || stageLoading || stageErr) return;
    stageLoading = true;
    try {
      if (host.owner?.() && window.Stage3D?.tools && window.Stage3D.choice?.() === null) window.Stage3D.setEnabled(true);   // the owner's build: on from the start, as in the Look builder (kept like a click)
      const base = host.base();
      if (!base && typeof window.BODY_STAGE_CREATE !== 'function') throw new Error('module');
      if (dressedOk()) { stage = makeDressed(); stageSent = {}; stageLoading = false; redraw(hostNow); return; }
      try { window.Stage3D?.free?.(); } catch { /* an older stage */ }   // 2026-12-23 ONEFIG: the sports figure too: a parked figure goes first
      const make = typeof window.BODY_STAGE_CREATE === 'function' ? window.BODY_STAGE_CREATE : (await import(window.BODY_STAGE_URL || new URL('body3d/stage.js', base).href)).create;
      const s = await make({base, words: stageWords(host), reduced: less() ? true : null, tattoo: id => hostNow?.tatUrl?.(id) || '', live: live3d()});
      stage = s; stageSent = {};
      s.on?.('pick', e => onPick(e)); s.on?.('hover', e => onHover(e)); s.on?.('sculpt', e => onSculpt(e)); s.on?.('dot', e => onDot(e)); s.on?.('moved', e => onMoved(e)); s.avoid?.(covered); s.on?.('lost', () => { stageSent = {}; }); s.on?.('live', e => { if (e?.who) bad3d[e.who] = e.ok === false; redraw(hostNow); });
    } catch (e) {
      const m = String(e?.message || e); stageErr = m === 'webgl' || m === 'data' ? m : 'module';
    }
    stageLoading = false;
    redraw(hostNow);
  }
  const send = (key, value, fn) => { const v = JSON.stringify(value); if (stageSent[key] === v) return; stageSent[key] = v; try { fn(); } catch { /* the stage's own problem: the page goes on */ } };
  function feed(host) {                                                               // what the stage shows: only what changed
    if (!stage) return;
    if (stage.kind === 'look') { if (api(host)) feedLook(host); return; }
    const n = ui.who, B = api(host); if (!B) return;
    send('who', n, () => stage.who(n));
    if (!live && !ui.peek) send('set', figValues(host, n), () => stage.set(figValues(host, n)));
    send('before', [n, B.saved(n)], () => stage.before(figValues(host, n, B.saved(n))));   // the stage keeps a before shape per figure: again after who()
    send('place', [n, ui.tab, ui.adv], () => { if (!live) stage.focus(null); });      // another figure, tab or view: no label of the last one stays
    const cmp = ui.adv ? ui.compare : 'off', tape = ui.adv && ui.tape, sculpt = ui.adv && ui.sculpt && !off(host, n);
    send('compare', cmp, () => stage.compare(cmp));
    stage.pad?.(topPad);
    send('free', ui.free, () => stage.free?.(ui.free));
    send('view', ui.home, () => stage.view(ui.home, {auto: true}));
    send('pose', ui.pose, () => stage.pose(ui.pose));
    const dl = ui.dots && ui.tab === 'body' ? dotList(host) : null;      // the dots are the body's: not on the hair tabs
    send('dots', dl, () => stage.dots(dl));
    stage.live?.(!!live); feedPop(host);
    send('tape', tape, () => stage.tape(tape));
    send('sculpt', sculpt, () => stage.sculpt(sculpt));
    if (!picksShow()) return;
    const h = hairSpec(host, n);
    send('hair', h.hair, () => stage.hair(h.hair)); send('beard', h.beard, () => stage.beard(h.beard)); if (h.brows) send('brows', h.brows, () => stage.brows(h.brows));
    const ink = TAT()?.ink(host, n, ui.peek); if (ink) send('ink', [n, ink], () => { stage.ink?.(ink)?.then?.(r => TAT()?.drawn(r, PAGE), () => {}); });
  }
  // the dots: the open groups' sliders, or one dot for each group (its main slider) when none is open
  function dotList(host) {
    const n = ui.who, B = api(host), T = table(host);
    const one = s => ({name: s.fig, label: s.label, value: B.kit(n, s.id) ? B.text(s.id, B.kit(n, s.id)) : say(host, 'bdAsGame'), side: 0, on: !!B.kit(n, s.id)});
    if (!ui.adv && FINE[n][ui.fine]) return FINE[n][ui.fine].names.map(y => T.find(s => s.name === y)).filter(Boolean).map(one);
    if (!ui.adv) return EASY[n].filter(e => e.dot && T.some(s => s.name === e.dot)).map(e => { const v = masterValue(host, n, e.key) ?? 0, on = T.some(s => e.names.includes(s.name) && B.kit(n, s.id));
      return {name: figName(e.dot), label: say(host, 'bdE_' + e.key), value: on ? amt(Math.round(v * 10) / 10) : say(host, 'bdAsGame'), side: 0, on}; });
    if (ui.open.size) return T.filter(s => ui.open.has(s.group)).map(one);
    return GROUPS.map(g => T.find(s => s.name === g.main && s.group === g.id)).filter(Boolean).map(s => ({...one(s), label: say(host, 'bdG_' + s.group)}));
  }
  function hairSpec(host, n) {
    const d = host.barber()?.data, c = charOf(d, n), out = {hair: null, beard: null, brows: null};
    if (!c) return out;
    const id = kind => host.hair(n)?.get(kind) || c.current?.[kind]?.id || c.was?.[kind]?.id || '';   // (was: with a look picked, the save's own on the sketch)
    const tone = kind => { const sw = (d.swatches?.[id(kind)] || []).filter(v => HEX6.test(v || '')); return sw.length ? {root: sw[0], tip: sw[1] || sw[0]} : {root: '#2a1d17', tip: '#3b2a20'}; };
    if (id('style')) out.hair = {id: id('style'), ...tone('colour')};
    if (n === 1 && id('beard')) out.beard = {id: id('beard'), ...tone('beardColour')};
    if (n === 0 && id('brows')) out.brows = {id: id('brows'), ...tone('colour')};
    return out;
  }

  // ---- the stage's events
  function easyOf(n, e) {                                                             // simple view: the easy slider of a body part
    const s = e?.name ? String(e.name).replace(/^Other: (?!control)/, 'Other: control ') : '', w = e?.part ? 'Weight: ' + e.part : '';
    const own = EASY[n].filter(y => y.key !== 'weight' && y.key !== 'muscle');
    return own.find(y => y.names.includes(s)) || own.find(y => FINE[n][y.key]?.names.includes(s)) || own.find(y => y.names.includes(w)) || (/^Muscle: /.test(s) ? md(n, 'muscle') : s || w ? md(n, 'weight') : null);
  }
  // the fine slider of a dot, while its part's Details are open
  const fineOf = (host, n, e) => { const F = !ui.adv && FINE[n][ui.fine], s = F && e?.name ? table(host).find(y => y.fig === e.name || y.name === e.name) : null; return s && F.names.includes(s.name) ? s : null; };
  function onHover(e) {
    const host = hostNow; if (!host) return;
    if (!ui.adv) { for (const r of qa('.bd-sl.hot')) r.classList?.remove('hot'); const y = e && easyOf(ui.who, e); if (y) document.getElementById('bd-row-m-' + y.key)?.classList?.add('hot'); return; }
    const s = e?.name ? table(host).find(y => y.fig === e.name || y.name === e.name) : null, g = s?.group || REGION[e?.part] || '';
    for (const r of qa('.bd-sl.hot,.bd-grp.hot')) r.classList?.remove('hot');
    if (s) document.getElementById('bd-row-' + s.id)?.classList?.add('hot');
    if (g) document.getElementById('bd-g-' + g)?.classList?.add('hot');
  }
  function onPick(e) {
    const host = hostNow; if (!host) return;
    if (!ui.adv) {                                                                    // simple view: its easy slider gets the focus
      const y = easyOf(ui.who, e); if (!y) return;
      if (ui.tab !== 'body') { ui.tab = 'body'; redraw(host); }
      const el = document.getElementById('bd-m-' + y.key);
      if (el) { closePop(); el.focus({preventScroll: true}); el.closest('.bd-sl')?.scrollIntoView?.({block: 'nearest', behavior: reduced() ? 'auto' : 'smooth'}); if (y.dot) stage?.focus(figName(y.dot)); }   // the part was clicked, so it is in sight: no turn
      return;
    }
    const s = e?.name ? table(host).find(y => y.fig === e.name || y.name === e.name) : null, g = GROUPS.find(y => y.id === (s?.group || REGION[e?.part]));
    if (!g) return;
    ui.tab = 'body'; ui.open.add(g.id); closePop();
    const t = s || table(host).find(y => y.name === g.main) || table(host).find(y => y.group === g.id);
    redraw(host);
    const el = t && document.getElementById('bd-sl-' + t.id);
    if (el) { el.focus({preventScroll: true}); el.closest('.bd-sl')?.scrollIntoView?.({block: 'nearest', behavior: reduced() ? 'auto' : 'smooth'}); stage?.focus(t.fig); }
  }
  // Sculpt, or a dot being dragged. Simple view: the easy slider of that part. Past the end there is no dead way back
  function onSculpt(e) {
    const host = hostNow, n = ui.who; if (!host || !e?.name || off(host, n)) return;
    const f = fineOf(host, n, e), m = ui.adv || f ? null : easyOf(n, e), s = f || (m ? null : table(host).find(y => y.fig === e.name || y.name === e.name)); if (!m && !s) return;
    const by = Number(e.delta) || 0;
    if (m) {
      if (live?.master !== m.key) live = null;
      const start = live?.start || startOf(host, n, m), acc = clamp(start.mean + (live?.acc || 0) + by, m.lo, m.hi) - start.mean;
      if (!e.done || live) { liveMaster(host, n, m.key, start.mean + acc); live.acc = acc; }
      if (e.done) { live = null; const kits = Math.abs(acc) >= 0.05 ? masterKits(host, n, m.key, start.mean + acc, start) : {}; if (!Object.keys(kits).length || !commit(host, n, kits)) { stageSent.set = null; redraw(host); } }
      return;
    }
    if (!live || live.id !== s.id) live = {id: s.id, n, start: amountNow(host, n, s) ?? 0, values: figValues(host, n), acc: 0};
    const v = clamp(live.start + live.acc + by, s.lo, s.hi), o = nearest(s, v); live.acc = v - live.start;
    live.values[s.fig] = v; stage.set(live.values); stage.value(s.fig, o ? amt(o[0]) : '');
    showValue(host, s, v);
    if (e.done) { const moved = Math.abs(live.acc) >= 0.05; live = null; if (!(moved && o && commit(host, n, {[s.id]: o[1]}))) { stageSent.set = null; redraw(host); } }   // a click without a drag changes nothing
  }
  // the view changed: which framing is shown (none after the user's own zoom or move)
  function onMoved(e) {
    ui.view = e?.name || '';
    for (const b of qa('.bd-top [data-view]')) { const on = b.dataset.view === ui.view; b.classList?.toggle('on', on); b.setAttribute('aria-pressed', String(on)); }
  }
  // a dot was clicked: its slider opens beside the figure; the view and the page stay where they are
  function onDot(e) {
    const host = hostNow; if (!host || !stage?.card) { onPick(e); return; }
    const n = ui.who, f = fineOf(host, n, e), m = ui.adv || f ? null : easyOf(n, e), s = f || (m ? null : table(host).find(y => y.fig === e?.name || y.name === e?.name)); if (!m && !s) return;
    const id = m ? 'm-' + m.key : s.id;
    ui.pop = {id, n, adv: ui.adv, name: e.name, key: !!e.key}; feedPop(host); stage.focus(e.name);
    popEl?.querySelector?.('input')?.focus?.({preventScroll: true});
  }
  let popEl = null, popSig = '';
  function closePop() { if (!ui.pop) return; ui.pop = null; popSig = ''; stage?.card?.(null); }
  // what the slider of a card (or of a row) is: its range, its amount and its words; id: 'm-<key>' for one that moves many
  function popNow(host, id, n) {
    const m = /^m-/.test(id) ? md(n, id.slice(2)) : null, s = m ? null : byId(host, id), B = api(host);
    if (m) { const v = masterValue(host, n, m.key); return v === null ? null : {label: say(host, 'bdE_' + m.key), v, lo: m.lo, hi: m.hi, text: amt(Math.round(v * 10) / 10), box: amt(Math.round(v * 10) / 10), at: `data-bd-master="${m.key}"`}; }
    if (!s) return null;
    const kit = B.kit(n, s.id); return {label: s.label, v: kit ? B.amountOf(s.id, kit) ?? 0 : 0, lo: s.lo, hi: s.hi, text: kit ? B.text(s.id, kit) : say(host, 'bdAsGame'), box: kit ? B.text(s.id, kit) : '', at: `data-bd-sl="${s.id}"`};
  }
  function feedPop(host) {                                                             // the card follows the picks; it is drawn anew only for another slider
    const p = ui.pop; if (!p) return;
    if (!ui.dots || ui.tab !== 'body' || p.n !== ui.who || p.adv !== ui.adv || !stage?.card) { closePop(); return; }
    if (live) return;
    const c = popNow(host, p.id, p.n); if (!c) { closePop(); return; }
    const dis = off(host, p.n), sig = [p.id, p.n, host.lang(), dis].join('|'), pct = v => ((v - c.lo) / (c.hi - c.lo)).toFixed(4);
    if (popSig !== sig) {
      popSig = sig; popEl ||= document.createElement('div'); popEl.className = 'bd-pop';
      popEl.innerHTML = `<div class="bd-pop-in" role="group" aria-label="${host.esc(c.label)}" data-bd-row="${p.id}"><div class="bd-pop-h"><label for="bd-pop-r">${soft(host.esc(c.label))}</label><output id="bd-pop-v" for="bd-pop-r"></output>`
        + `<button type="button" class="bd-pop-x" id="bd-pop-x" data-action="bdPopClose" aria-label="${x(host, 'bdPopClose')}" title="${x(host, 'bdPopClose')}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>`
        + `<input type="range" class="bd-range big" id="bd-pop-r" ${c.at} min="${c.lo}" max="${c.hi}" step="any" value="${c.v}" style="--z:${pct(0)};--p:${pct(c.v)}" ${dis ? 'disabled' : ''}>${numBox(host, p.n, p.id, c, dis, 'bd-pop')}</div>`;
      stage.card(popEl, p.name);
    }
    const r = popEl.querySelector?.('input'), out = popEl.querySelector?.('output'), box = document.getElementById('bd-pop-n-' + p.id);
    if (box && !(ui.typing?.id === p.id)) box.value = c.box;
    for (const [k, end] of [['l', c.v <= c.lo], ['m', c.v >= c.hi]]) { const b = document.getElementById(`bd-pop-${k}-${p.id}`); if (b) b.disabled = dis || end; }
    if (r) { r.value = String(c.v); r.style?.setProperty?.('--p', pct(c.v)); r.setAttribute('aria-valuetext', c.text); } if (out) out.textContent = c.text;
  }
  const soft = name => name.replace(/(Oberschenkel|Unterschenkel|Unterarm|Oberarm)(?=[a-zäöüß]{4})/g, '$1&shy;');   // a long German name may break there, with a hyphen
  // how much of the stage's top the buttons take: the view bar, and the framings when they stand in a row that reaches the head (a
  // phone). From the layout, not from the screen: the page may just be sliding in
  function topPad() {
    const top = qa('.bd-top')[0], b = qa('.bd-vbar')[0], v = qa('.bd-views')[0], w = stage?.el?.offsetWidth; if (!w || !b?.offsetHeight) return 0;
    const last = v && top.offsetLeft + v.offsetWidth > w * 0.42 ? v : b, own = document.getElementById('bd-stage-host')?.offsetTop || 0;   // 2026-12-24 its box begins under them already (--bd-top): only what is left
    return Math.max(0, top.offsetTop + last.offsetTop + last.offsetHeight - own);
  }
  // the places over the figure the card must keep free: the buttons (in the stage's own pixels)
  function covered() {
    const o = stage?.el?.getBoundingClientRect?.(); if (!o) return [];
    return qa('.bd-top>*,.bd-tools,.bd-bottom>*,.bd-tape').map(e => e.getBoundingClientRect()).filter(r => r.width && r.height).map(r => ({x0: r.left - o.left - 6, y0: r.top - o.top - 6, x1: r.right - o.left + 6, y1: r.bottom - o.top + 6}));
  }

  // ---- drawing
  // 2026-12-23 SMALL TABS (the owner: "why I have to get all these texts ... Why don't you make them like very like in a small tabs? We can click them, they will show"): ui/info-tabs.js, closed: how the page works, and the notes that matter (they stood at the bottom)
  function tabsHtml(host, n) {
    const p = (k, of) => `<p>${of ? `<b>${x(host, of)}:</b> ` : ''}${x(host, k)}</p>`, adv = ui.adv && ui.tab !== 'saved', ic = host.icon || (() => '');
    const list = [{k: 'how', icon: ic('info'), title: say(host, 'ostHow'), body: p('bdIntro') + (ui.tab === 'saved' ? '' : adv ? p('bdPartsNote', 'bdParts') + p('bdGameNote', 'bdGame') : p('bdEasyNote', 'bdEasy') + p('bdFineNote', 'bdFine'))},
      {k: 'good', icon: ic('alert'), title: say(host, 'tsWarn'), body: `<ul class="bd-notes">${notesOf(host, n).map(t => `<li>${host.esc(t)}</li>`).join('')}</ul>`}];
    return window.InfoTabs ? window.InfoTabs.html('body', list, {label: say(host, 'bdName')}) : list.map(y => y.body).join('');
  }
  // 2026-12-24 Custom Build (the owner: "name Lucia and Jason like female and male, yeah, in the editor. Better."): Female / Male on the two cards and in the list of changes
  const sex = (h, w) => { const v = h.t(w ? 'nlMale' : 'nlFemale'); return typeof v === 'string' && v && !/^nl(?:Fe)?[Mm]ale$/.test(v) ? v : h.who[w]; };
  function pane(host) {
    hostNow = host; tcache = null;
    const B = api(host);
    if (!B) return `<p class="muted">${x(host, 'bdNone')}</p>`;
    const n = ui.who, T = table(host);
    // 2.0.0: the Body tab (the sliders) is no Trial any more (the owner tried them on his PS5); saved bodies are
    const head = `<div class="bd-head"><div><h2>${x(host, 'bdName')}${trialTab() ? ` <em class="trial-chip">${host.esc(host.trial())}</em>` : ''}</h2></div>${tabsHtml(host, n)}</div>`;
    // 2.0.2 (the owner, 2026-12-17: "jason and lucia their photos are so small make the tabs premium"): two character cards, a big
    // photo in a ring, the name and what is picked for that one; the open one glows in its colour (Lucia pink, Jason blue)
    const who = `<div class="bd-who" role="group" aria-label="${x(host, 'bdWho')}">${[0, 1].map(w => { const k = whoCount(host, w);
      return `<button type="button" class="bd-wcard bd-w${w}${w === n ? ' on' : ''}" id="bd-who-${w}" data-action="bdWho" data-who="${w}" aria-pressed="${w === n}"><span class="bd-wpic">${host.face(w)}</span>`
        + `<span class="bd-wt"><b>${host.esc(sex(host, w))}</b>${k ? `<small>${host.esc(host.tv('tabPicked', {n: k}))}</small>` : ''}</span></button>`; }).join('')}</div>`;
    const tabBar = `<div class="bd-tabs" role="tablist" aria-label="${x(host, 'bdTabs')}">${TABS.map(k => `<button type="button" role="tab" class="bd-tab${ui.tab === k ? ' on' : ''}" id="bd-tab-${k}" data-action="bdTab" data-tab="${k}" aria-selected="${ui.tab === k}" aria-controls="bd-panel"><span>${x(host, 'bdTab_' + k)}</span>${k === 'body' && whoCount(host, n) ? `<small>${whoCount(host, n)}</small>` : ''}</button>`).join('')}</div>`;
    const body = ui.tab === 'saved' ? savedTab(host, n) : bodyTab(host, n, T);
    // 2026-12-24 (the owner: "I need only this section to scroll down, not all my page"): only #bd-panel scrolls; the figure, Female / Male, the tabs and Undo stay
    return `<div class="bd-page${ui.big ? ' is-big' : ''}" id="bd-page"><div class="bd-grid"><div class="bd-left">${stageBox(host, n)}</div>`
      + `<div class="bd-right">${head}<div class="bd-pick">${who}${tabBar}</div><div class="bd-panel" id="bd-panel" role="tabpanel" aria-labelledby="bd-tab-${ui.tab}">${body}${changesBox(host, n)}</div>${footer(host, n)}</div></div></div>`;
  }
  // the real figure is asked for once, with what it means: its models come from the internet. The words and the switch are ui/stage3d.js's own.
  // Nothing else stands there until then, so this card cannot be closed
  function real3d(host, n) {                                                          // (the page is drawn before the stage changes to the other character: ask for this one)
    if (stage?.shows?.(n) !== 'none') return '';
    const S3 = window.Stage3D, W = S3?.tools && S3.words?.(host.lang()); if (!W?.show) return `<p class="bd-msg" role="status">${x(host, 'bdNoFigure')}</p>`;
    const t = s => host.esc(String(s).replace(/\{who\}/g, host.who[n])), on = S3.enabled?.() === true; if (on && !bad3d[WHO_KEY[n]]) return '';
    return `<div class="bd-real" role="group" aria-label="${t(W.show)}"><p>${t(on ? W.failed : W.askNote)}</p><button type="button" class="btn primary" id="bd-real-go" data-action="bdReal">${t(on ? W.retry : W.show)}</button></div>`;
  }
  function stageBox(host, n) {
    const msg = stageErr ? `<p class="bd-msg" role="status">${x(host, stageErr === 'webgl' ? 'bdNoWebgl' : 'bdNoFigure')}</p>` : !stage ? `<p class="bd-msg bd-wait" role="status"><span class="bd-spin" aria-hidden="true"></span>${x(host, 'bdLoading')}</p>` : '';
    const dis = stage ? '' : 'disabled', look = stage?.kind === 'look';   // (the dressed figure: no dots, tape, sculpt, ghost or split; Before works)
    const chip = v => `<button type="button" class="bd-chip${ui.view === v ? ' on' : ''}" id="bd-view-${v}" data-action="bdView" data-view="${v}" aria-pressed="${ui.view === v}" ${dis}>${x(host, 'bdView_' + v)}</button>`;
    const views = `<div class="bd-views" role="group" aria-label="${x(host, 'bdCamera')}">${CHIPS.map(chip).join('')}</div>`;
    // the view bar: Free view, the quick views, Reset view (issue 32)
    const bar = `<div class="bd-vbar" role="group" aria-label="${x(host, 'bdViewBar')}"><button type="button" class="bd-chip bd-sw bd-freesw${ui.free ? ' on' : ''}" id="bd-free" data-action="bdFree" aria-pressed="${ui.free}" title="${x(host, 'bdFreeSay')}" ${dis}><i aria-hidden="true"></i>${x(host, 'bdFree')}</button>`
      + `<span class="bd-quickv">${SIDES.map(v => `<button type="button" class="bd-chip" id="bd-side-${v}" data-action="bdSide" data-side="${v}" ${dis}>${x(host, 'bdSide_' + v)}</button>`).join('')}${chip('face')}</span>`
      + `<button type="button" class="bd-chip bd-resetv" id="bd-resetv" data-action="bdResetView" ${dis}>${x(host, 'bdResetView')}</button></div>`;
    const ico = (action, icon, label, more = '', on = null) => `<button type="button" class="bd-ibtn${on ? ' on' : ''}" id="bd-${action.slice(2).toLowerCase()}" data-action="${action}" ${more} aria-label="${host.esc(label)}" title="${host.esc(label)}"${on === null ? '' : ` aria-pressed="${!!on}"`} ${dis}>${icon}</button>`;
    const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${d}"/></svg>`;
    const tools = `<div class="bd-tools">${ico('bdTurnL', svg('M9 7H4V2M4.6 7A9 9 0 1 1 3 12'), say(host, 'bdTurnL'))}${ico('bdTurnR', svg('M15 7h5V2M19.4 7A9 9 0 1 0 21 12'), say(host, 'bdTurnR'))}`
      + (!ui.adv || look ? '</div>' : '') + (!ui.adv || look ? '' : `<label class="bd-pose"><span class="sr">${x(host, 'bdPose')}</span><select id="bd-pose" data-bd-pose="1" aria-label="${x(host, 'bdPose')}" title="${x(host, 'bdPose')}" ${dis}>${POSES.map(p => `<option value="${p}" ${ui.pose === p ? 'selected' : ''}>${x(host, 'bdPose_' + p)}</option>`).join('')}</select></label>`
      + `${ico('bdBig', svg(ui.big ? 'M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5' : 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5'), say(host, ui.big ? 'bdBigOff' : 'bdBig'), '', ui.big)}</div>`);
    const sw = (action, key, on, id = key) => `<button type="button" class="bd-chip bd-sw${on ? ' on' : ''}" id="bd-${id}" data-action="${action}" aria-pressed="${!!on}" ${dis}><i aria-hidden="true"></i>${x(host, 'bdSw_' + key)}</button>`;
    const cmp = `<div class="bd-cmp" role="group" aria-label="${x(host, 'bdCompare')}"><button type="button" class="bd-chip bd-before" id="bd-before" data-action="bdBefore" aria-pressed="${ui.peek}" title="${x(host, 'bdBeforeHold')}" ${dis}>${x(host, 'bdBefore')}</button>${(ui.adv && !look ? ['off', 'ghost', 'split'] : []).map(k => `<button type="button" class="bd-chip${ui.compare === k ? ' on' : ''}" id="bd-cmp-${k}" data-action="bdCompare" data-cmp="${k}" aria-pressed="${ui.compare === k}" ${dis}>${x(host, 'bdCmp_' + k)}</button>`).join('')}</div>`;
    const bottom = look ? `<div class="bd-bottom">${cmp}</div>` : `<div class="bd-bottom">${cmp}${ui.adv ? `<div class="bd-sws" role="group" aria-label="${x(host, 'bdShow')}">${sw('bdDots', 'dots', ui.dots)}${sw('bdTape', 'tape', ui.tape)}${sw('bdSculpt', 'sculpt', ui.sculpt)}</div>` : ui.tab === 'body' ? `<div class="bd-sws">${sw('bdDots', 'dots', ui.dots, 'dotsw')}</div>` : ''}</div>`;
    const tape = ui.tape && ui.adv && isReal(n) && !look ? `<div class="bd-tape" id="bd-tapebox" aria-live="polite"></div>` : '';            // (after() fills it)
    const mode = `<div class="bd-mode" role="group" aria-label="${x(host, 'bdMode')}" title="${x(host, 'bdModeSay')}">${['look', 'sport'].map(m => `<button type="button" class="bd-chip${ui.mode === m ? ' on' : ''}" id="bd-mode-${m}" data-action="bdMode" data-mode="${m}" aria-pressed="${ui.mode === m}">${x(host, 'bdMode_' + m)}</button>`).join('')}</div>` + (ui.mode === 'sport' ? `<p class="bd-sportnote" id="bd-sportnote">${x(host, 'bdSportNote')}</p>` : '');
    return `<div class="bd-stagebox${ui.big ? ' big' : ''}${ui.adv ? ' adv' : ''}" id="bd-stagebox" role="region" aria-label="${x(host, 'bdStageLabel')}"><div class="bd-stage-host" id="bd-stage-host"></div>${msg}<div class="bd-top">${mode}${bar}${views}</div>${tools}${tape}${real3d(host, n)}${bottom}`
      + `<p class="bd-how">${x(host, ui.sculpt && ui.adv && stage ? 'bdSculptHint' : !ui.free ? 'bdDrag' : touch() ? 'bdHowTouch' : 'bdHow')}</p></div>`;
  }
  function tapeHtml(host) {
    let m = null; try { m = stage?.measure?.(); } catch { m = null; }
    const now = m?.after || m;                                                        // the stage gives the after figure's numbers and .before
    if (!now || !Number.isFinite(Number(now.waist))) return '';
    const row = k => { const a = Number(now[k]), b = Number(m.before?.[k]); if (!Number.isFinite(a)) return ''; const d = Number.isFinite(b) ? Math.round(a - b) : 0;
      return `<li><span>${x(host, {waist: 'bdWaist', hips: 'bdHips', chest: 'bdChestM', thigh: 'bdThigh', arm: 'bdArm', height: 'bdHeight'}[k])}</span><b>${Math.round(a)} ${x(host, 'bdCm')}</b>${d ? `<small class="${d > 0 ? 'up' : 'down'}">${d > 0 ? '+' : '−'}${Math.abs(d)}</small>` : ''}</li>`; };
    return `<p>${x(host, 'bdOnFigure')}</p><ul>${['chest', 'waist', 'hips', 'thigh', 'arm', 'height'].map(row).join('')}</ul>`;
  }
  function whyLine(host, n) {
    const w = why(host, n), who = host.who[n];
    if (host.blocked()) return `<p class="bd-why" role="status">${x(host, 'bdBusy')}</p>`;
    if (w === 'own') return `<p class="bd-why" role="status">${host.esc(api(host).notes(n)[0] || '')}</p>`;
    if (w === 'layout') return `<p class="bd-why" role="status">${x(host, 'bdLayout', {who})}</p>`;
    if (w === 'none') return `<p class="bd-why" role="status">${x(host, 'bdNoRow', {who})}</p>`;
    return '';
  }
  // the big, clear switch between the simple view and Advanced editing (the same button, in every tab)
  function advButton(host, tab) {
    const a = ui.adv, ico = a ? 'M4 6h16M4 12h10M4 18h6' : 'M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1M15 4v4M9 10v4M17 16v4';
    return `<button type="button" class="bd-adv${a ? ' on' : ''}" id="bd-adv" data-action="bdAdv" aria-pressed="${a}"><span class="bd-adv-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="${ico}"/></svg></span>`
      + `<span class="bd-adv-t"><b>${x(host, a ? 'bdSimple' : 'bdAdv')}</b><small>${x(host, a ? 'bdSimpleSub' : 'bdAdvSub_' + tab)}</small></span><svg class="bd-adv-go" viewBox="0 0 24 24" aria-hidden="true"><path d="${a ? 'm15 6-6 6 6 6' : 'm9 6 6 6-6 6'}"/></svg></button>`;
  }
  // 2026-12-24 the number of a slider: - and + go one amount of the game, the box takes a typed number (typeNum). pre: 'bd' in the lists, 'bd-pop' on the card
  const PLUS = 'M12 5v14M5 12h14', MINUS = 'M5 12h14';
  function numBox(host, n, id, c, dis, pre = 'bd') {
    const typed = ui.typing?.id === id && ui.typing.n === n ? ui.typing.text : c.box;
    const b = (k, dir, key, d, end) => { const t = x(host, key, {name: c.label}); return `<button type="button" class="bd-nb" id="${pre}-${k}-${id}" data-action="bdStep" data-id="${id}" data-dir="${dir}" aria-label="${t}" title="${t}" ${dis || end ? 'disabled' : ''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg></button>`; };
    return `<span class="bd-num">${b('l', -1, 'bdNumLess', MINUS, c.v <= c.lo)}<input type="text" class="bd-nbox" id="${pre}-n-${id}" data-bd-num="${id}" inputmode="numeric" autocomplete="off" spellcheck="false" maxlength="6" value="${host.esc(typed)}" placeholder="0" aria-label="${x(host, 'bdNumFor', {name: c.label})}" ${dis ? 'disabled' : ''}>${b('m', 1, 'bdNumMore', PLUS, c.v >= c.hi)}</span>`;
  }
  const numSay = (host, n, id) => ui.numSay?.id === id && ui.numSay.n === n ? `<p class="bd-numsay" id="bd-ns-${id}" role="status">${host.esc(ui.numSay.text)}</p>` : '';
  // a slider: name, what it does, the live amount, a mark at 0, its number box, its own Undo; filled from 0 towards the amount
  function slider(host, n, s) {
    const B = api(host), kit = B.kit(n, s.id), a = kit ? B.amountOf(s.id, kit) ?? 0 : 0, dis = off(host, n), moved = B.moved(n, s.id), has = B.lookHas(n, s.id);
    const pct = v => ((v - s.lo) / (s.hi - s.lo)).toFixed(4), z = pct(0), p = pct(a);
    const text = kit ? B.text(s.id, kit) : say(host, 'bdAsGame');
    const more = `${has != null ? `<span class="bd-lookhas">${x(host, 'bdLookHas', {v: has ? B.text(s.id, has) : say(host, 'bdAsGame')})}</span> ` : ''}${B.twice?.(n, s.id) ? `<span class="bd-likely">${x(host, 'bdTwice')}</span>` : ''}`;
    return `<div class="bd-sl bd-line${kit ? '' : ' unset'}${moved ? ' moved' : ''}" id="bd-row-${s.id}" data-bd-row="${s.id}"><div class="bd-sl-top"><label for="bd-sl-${s.id}">${soft(host.esc(s.label))}</label><small class="bd-help" id="bd-h-${s.id}">${x(host, endsOf(s.name))}</small>`
      + `<output class="bd-v${kit ? '' : ' as'}" id="bd-v-${s.id}" for="bd-sl-${s.id}">${host.esc(text)}</output></div>`
      + `<input type="range" class="bd-range" id="bd-sl-${s.id}" data-bd-sl="${s.id}" min="${s.lo}" max="${s.hi}" step="any" value="${a}" style="--z:${z};--p:${p}" aria-describedby="bd-h-${s.id}" aria-valuetext="${host.esc(text)}" ${dis ? 'disabled' : ''}>`
      + numBox(host, n, s.id, {label: s.label, v: a, lo: s.lo, hi: s.hi, box: kit ? text : ''}, dis)
      + `<span class="bd-sl-end">${moved ? `<button type="button" class="bd-undo1" id="bd-u-${s.id}" data-action="bdUndo1" data-id="${s.id}" aria-label="${x(host, 'bdUndoOne', {name: s.label})}" title="${x(host, 'bdUndoOne', {name: s.label})}" ${dis ? 'disabled' : ''}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/></svg></button>` : ''}</span>${more ? `<p class="bd-sl-more">${more}</p>` : ''}${numSay(host, n, s.id)}</div>`;
  }
  // a slider that moves many: its controls now, and its number (the middle of its ±1 controls)
  function startOf(host, n, m) {
    const parts = {}, T = table(host).filter(s => m.names.includes(s.name)), C = T.filter(s => m.core.includes(s.name));
    for (const s of T) parts[s.id] = amountNow(host, n, s) ?? 0;
    return {parts, mean: C.length ? clamp(C.reduce((a, s) => a + parts[s.id], 0) / C.length, m.lo, m.hi) : 0, any: T.length > 0};
  }
  function masterValue(host, n, key) { const m = md(n, key); if (!m) return null; const st = startOf(host, n, m); return st.any ? st.mean : null; }
  function master(host, n, key, easy = false) {
    const m = md(n, key), v = masterValue(host, n, key); if (v === null) return '';
    const pct = y => ((y - m.lo) / (m.hi - m.lo)).toFixed(4), dis = off(host, n), text = amt(Math.round(v * 10) / 10), [L, H] = easy ? ['bdE_', 'bdEH_'] : ['bdM_', 'bdMH_'];
    const set = table(host).some(s => m.names.includes(s.name) && api(host).kit(n, s.id));
    const F = easy ? FINE[n][key] : null, open = !!F && ui.fine === key, name = say(host, L + key);
    const det = F ? `<button type="button" class="bd-det${open ? ' on' : ''}" id="bd-det-${key}" data-action="bdFine" data-key="${key}" aria-expanded="${open}" aria-controls="bd-fine-${key}" aria-label="${x(host, 'bdFineOf', {name})}"><span>${x(host, 'bdFine')}</span><svg class="bd-chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button>` : '';
    return `<div class="bd-sl bd-line bd-master${easy ? ' bd-easy' : ''}${open ? ' open' : ''}${set ? '' : ' unset'}" id="bd-row-m-${key}" data-bd-row="m-${key}"><div class="bd-sl-top"><label for="bd-m-${key}">${host.esc(name)}</label><small class="bd-help" id="bd-mh-${key}">${x(host, H + key)}</small><output class="bd-v" id="bd-v-m-${key}" for="bd-m-${key}">${host.esc(text)}</output></div>`
      + `<input type="range" class="bd-range big" id="bd-m-${key}" data-bd-master="${key}" min="${m.lo}" max="${m.hi}" step="any" value="${v}" style="--z:${pct(0)};--p:${pct(v)}" aria-describedby="bd-mh-${key}" aria-valuetext="${host.esc(text)}" ${dis ? 'disabled' : ''}>`
      + numBox(host, n, 'm-' + key, {label: name, v, lo: m.lo, hi: m.hi, box: text}, dis) + `<span class="bd-sl-end">${det}</span>${numSay(host, n, 'm-' + key)}</div>`
      + (open ? `<div class="bd-fine" id="bd-fine-${key}" role="group" aria-label="${x(host, 'bdFineOf', {name})}">${F.names.map(y => table(host).find(s => s.name === y)).filter(Boolean).map(s => slider(host, n, s)).join('')}</div>` : '');
  }
  function bodyTab(host, n, T) {
    const B = api(host), dis = off(host, n), q = QUICK[n];
    const kitsOf = v => { const out = {}; for (const s of T) if (Object.hasOwn(v, s.name)) { const o = nearest(s, v[s.name]); if (o) out[s.id] = o[1]; } return out; };
    const same = kits => T.every(s => (kits[s.id] || '') === B.kit(n, s.id));
    const quick = `<section class="bd-sec" aria-labelledby="bd-q-h"><h3 id="bd-q-h">${x(host, 'bdQuick')}</h3><div class="bd-quick">${q.map(y => { const on = same(kitsOf(y.v)), pic = pics.get(picKey(n, y.id));
      return `<button type="button" class="bd-qs${on ? ' on' : ''}" id="bd-qs-${y.id}" data-action="bdQuick" data-id="${y.id}" aria-pressed="${on}" ${dis ? 'disabled' : ''}>${stage?.shows?.() === 'none' ? '' : `<span class="bd-qs-pic" aria-hidden="true">${pic ? `<img src="${pic}" alt="">` : shapeIcon(n, y.v)}</span>`}<span class="bd-qs-name">${x(host, 'bdQ_' + y.id)}</span></button>`; }).join('')}</div></section>`;
    // 2026-12-24 (the owner: "Everything have to be favored"): the star of a ready body, kept with the Look builder's favourites; the starred ones come first
    const LBA = window.LookBuilder?.api, favK = p => (n ? 'jason' : 'lucia') + ':body:' + p.id, F = LBA?.favs?.(), isFav = p => !!F?.has(favK(p));
    const P = B.presets(n).filter(p => !p.sameAs && !ROUGH.test(p.name)).sort((a, b) => isFav(b) - isFav(a)), qq = ui.presetQ.trim().toLowerCase(), hit = P.filter(p => !qq || p.name.toLowerCase().includes(qq)), show = ui.presetsAll || qq ? hit : hit.slice(0, 10);
    const presets = P.length ? `<section class="bd-sec" aria-labelledby="bd-p-h"><h3 id="bd-p-h">${x(host, 'bdGame')} <small class="muted">${P.length}</small></h3>`
      + (P.length > 10 ? `<input type="search" class="ch-q bd-q" id="bd-preset-q" maxlength="40" autocomplete="off" spellcheck="false" value="${host.esc(ui.presetQ)}" placeholder="${x(host, 'bdSearchBody')}" aria-label="${x(host, 'bdSearchBody')}">` : '')
      + `<div class="bd-presets">${show.map(p => `<span class="bd-precell"><button type="button" class="bd-pre${p.on ? ' on' : ''}" id="bd-pre-${host.esc(p.id)}" data-action="bdPreset" data-id="${host.esc(p.id)}" aria-pressed="${p.on}" ${dis ? 'disabled' : ''}><b>${host.esc(p.name)}</b><small class="${p.tried ? 'ok' : ''}">${x(host, p.tried ? 'bdSeen' : 'bdNotTried')}</small></button>${LBA?.starBtn?.(host, favK(p), p.name, {cls: 'bd-fav', act: 'bdFav', id: 'bd-fav-' + p.id}) || ''}</span>`).join('')}</div>`
      + (!qq && P.length > 10 ? `<button type="button" class="bd-link" id="bd-pre-all" data-action="bdPresetsAll">${x(host, ui.presetsAll ? 'bdFewer' : 'bdAllN', {n: P.length})}</button>` : '') + (qq && !hit.length ? `<p class="muted small">${x(host, 'bdNoMatch')}</p>` : '') + `</section>` : '';
    const whole = `<section class="bd-sec" aria-labelledby="bd-w-h"><h3 id="bd-w-h">${x(host, 'bdWhole')}</h3>${master(host, n, 'weight')}${master(host, n, 'muscle')}</section>`;
    const groups = GROUPS.map(g => { const list = [...g.names.map(y => T.find(s => s.name === y)).filter(Boolean), ...T.filter(s => s.group === g.id && !g.names.includes(s.name))]; if (!list.length) return '';
      const open = ui.open.has(g.id), ch = list.filter(s => B.kit(n, s.id) !== (B.saved(n)[s.id] || '')).length;
      return `<section class="bd-grp${open ? ' open' : ''}" id="bd-g-${g.id}"><button type="button" class="bd-grp-h" id="bd-gh-${g.id}" data-action="bdGroup" data-group="${g.id}" aria-expanded="${open}" aria-controls="bd-gb-${g.id}"><span>${x(host, 'bdG_' + g.id)}</span><small>${ch ? x(host, 'bdChanged', {n: ch}) : x(host, 'bdNSliders', {n: list.length})}</small><svg class="bd-chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button>`
        + `<div class="bd-grp-b" id="bd-gb-${g.id}"${open ? '' : ' hidden'}>${g.id === 'extra' ? `<p class="bd-note small">${x(host, 'bdExtraNote')}</p>` : ''}${open ? list.map(s => slider(host, n, s)).join('') : ''}</div></section>`; }).join('');
    const build = B.build?.(n), fit = build ? `<p class="bd-note small" id="bd-build">${x(host, 'bdBuild', {v: build.value})}</p>` : '';
    if (!ui.adv) return whyLine(host, n) + quick + `<section class="bd-sec bd-easybox" aria-labelledby="bd-e-h"><h3 id="bd-e-h">${x(host, 'bdEasy')}</h3>${EASY[n].map(e => master(host, n, e.key, true)).join('')}</section>` + advButton(host, 'body');
    return advButton(host, 'body') + whyLine(host, n) + fit + quick + presets + whole + `<section class="bd-sec" aria-labelledby="bd-parts-h"><h3 id="bd-parts-h">${x(host, 'bdParts')}</h3>${groups}</section>`;
  }

  // ---- the hair of the save and what is picked for it (/api/barber), for the figure
  const charOf = (d, n) => Array.isArray(d?.characters) ? d.characters.find(c => c.key === ['lucia', 'jason'][n]) || null : null;
  // what is picked for one character on this page: its body (its card says it)
  // 2026-12-23 (#8 / #38: "8 rows + 10 more, the Review says 12"): one number everywhere (the tab, the card, Before -> after, the save bar,
  // the Review), counted as the user sees sliders: the game controls one easy slider moves together count once (Chest: weight and muscle
  // of the chest), every other control once; a reset is one
  function slidersOf(T, n, s) {
    if (s === 'reset') return 1; if (!s || typeof s !== 'object') return 0;
    const seen = new Set(); T = Array.isArray(T) ? T : [];
    for (const id of Object.keys(s)) { const name = T.find(y => y.id === id)?.name, e = name && EASY[n].find(m => m.key !== 'weight' && m.key !== 'muscle' && m.names.includes(name)); seen.add(e ? 'e:' + e.key : 'k:' + id); }
    return seen.size;
  }
  function whoCount(host, n) { return slidersOf(table(host), n, api(host)?.sent(n)); }
  // ---- Saved: My bodies (this PC), the body code, a picture
  function mine() { try { const v = JSON.parse(localStorage.getItem(MINE_KEY) || '[]'); return Array.isArray(v) ? v.filter(b => b && typeof b.id === 'string' && typeof b.name === 'string' && (b.who === 0 || b.who === 1) && typeof b.code === 'string') : []; } catch { return []; } }
  function keepMine(list) { try { localStorage.setItem(MINE_KEY, JSON.stringify(list.slice(0, MINE_MOST))); return true; } catch { return false; } }
  const mineAbout = (host, b) => { const r = SHARE()?.read(host, b.code); return r && !r.error ? ' · ' + SHARE().about(host, r).join(' · ') : ''; };
  function savedTab(host, n) {
    const B = api(host), dis = off(host, n), code = B.code(n), list = mine().filter(b => b.who === n), when = at => { try { return new Date(at).toLocaleDateString(host.lang(), {day: 'numeric', month: 'short', year: 'numeric'}); } catch { return ''; } };
    const gone = ui.mineGone && ui.mineGone.who === n ? `<p class="bd-gone" role="status">${x(host, 'bdDeleted', {name: ui.mineGone.name})} <button type="button" class="bd-link" id="bd-mine-undo" data-action="bdMineUndo">${x(host, 'bdUndo')}</button></p>` : '';
    const items = list.map(b => `<li class="bd-mine" id="bd-mine-${host.esc(b.id)}"><span class="bd-mine-pic" aria-hidden="true">${/^data:image\/(png|webp|jpeg);base64,[A-Za-z0-9+/=]+$/.test(b.pic || '') ? `<img src="${b.pic}" alt="">` : ''}</span>`
      + `<span class="bd-mine-t"><input type="text" class="bd-mine-name" id="bd-mine-name-${host.esc(b.id)}" data-bd-mine="${host.esc(b.id)}" maxlength="40" value="${host.esc(b.name)}" aria-label="${x(host, 'bdRename')}"><small>${host.esc(when(b.at))}${b.code ? host.esc(mineAbout(host, b)) : ' · ' + x(host, 'bdAllGame')}</small></span>`
      + `<span class="bd-mine-b"><button type="button" class="ch-more" id="bd-mine-load-${host.esc(b.id)}" data-action="bdMineLoad" data-id="${host.esc(b.id)}" ${dis ? 'disabled' : ''}>${x(host, 'bdLoad')}</button><button type="button" class="bd-ibtn small" id="bd-mine-del-${host.esc(b.id)}" data-action="bdMineDel" data-id="${host.esc(b.id)}" aria-label="${x(host, 'bdDelete', {name: b.name})}" title="${x(host, 'bdDelete', {name: b.name})}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg></button></span></li>`).join('');
    const save = `<div class="bd-row"><input type="text" class="ch-q" id="bd-mine-new" maxlength="40" autocomplete="off" value="${host.esc(ui.mineName)}" placeholder="${x(host, 'bdNameIt', {who: host.who[n]})}" aria-label="${x(host, 'bdNameIt', {who: host.who[n]})}"><button type="button" class="ch-more" id="bd-mine-save" data-action="bdMineSave">${x(host, 'bdKeep')}</button></div>`;
    const pic = `<section class="bd-sec" aria-labelledby="bd-pic-h"><h3 id="bd-pic-h">${x(host, 'bdPicture')}</h3><p class="muted small">${x(host, 'bdPictureNote')}</p><button type="button" class="ch-more" id="bd-pic" data-action="bdPicture" aria-busy="${!!ui.picBusy}" ${isReal(n) && !ui.picBusy ? '' : 'disabled'}>${ui.picBusy ? '<span class="bd-spin" aria-hidden="true"></span> ' : ''}${x(host, 'bdSavePic')}</button></section>`;
    return (ui.adv ? advButton(host, 'saved') : '') + `<section class="bd-sec" aria-labelledby="bd-mine-h"><h3 id="bd-mine-h">${x(host, 'bdMine')}</h3><p class="muted small">${x(host, 'bdMineNote')}</p>${save}${ui.saySaved ? `<p class="bd-ok small" role="status">${host.esc(ui.saySaved)}</p>` : ''}${gone}${items ? `<ul class="bd-mines">${items}</ul>` : `<p class="muted small">${x(host, 'bdMineNone')}</p>`}</section>`
      + (SHARE() ? SHARE().html(host, n, PAGE) + pic + (ui.adv ? '' : advButton(host, 'saved')) : ''
      + (!ui.adv ? pic + advButton(host, 'saved') : `<section class="bd-sec" aria-labelledby="bd-code-h"><h3 id="bd-code-h">${x(host, 'bdCode')}</h3><p class="muted small">${x(host, 'bdCodeNote')}</p>`
      + `<div class="bd-row"><input type="text" class="ch-q mono" id="bd-code-out" readonly value="${host.esc(code)}" placeholder="${x(host, 'bdNoCode')}" aria-label="${x(host, 'bdCodeNow')}"><button type="button" class="ch-more" id="bd-code-copy" data-action="bdCopy" ${code ? '' : 'disabled'}>${x(host, 'bdCopy')}</button></div>`
      + `<label class="bd-lab" for="bd-code-in">${x(host, 'bdPaste')}</label><input type="text" class="ch-q mono" id="bd-code-in" maxlength="${8 + 64 * 9}" autocomplete="off" spellcheck="false" placeholder="SGBODY1-…" value="${host.esc(ui.code)}">`
      + `<div class="bd-row"><button type="button" class="ch-more" id="bd-code-rep" data-action="bdCodeUse" data-how="replace" ${dis || !ui.code ? 'disabled' : ''}>${x(host, 'bdReplace')}</button><button type="button" class="ch-more" id="bd-code-add" data-action="bdCodeUse" data-how="add" ${dis || !ui.code ? 'disabled' : ''}>${x(host, 'bdAdd')}</button></div>`
      + (ui.codeBad ? `<p class="ch-held small" role="alert">${x(host, 'bdCodeBad')}</p>` : '') + (ui.codeOk ? `<p class="bd-ok small" role="status">${host.esc(ui.codeOk)}</p>` : '') + `</section>` + pic));
  }

  // ---- under every tab: Undo, Redo, Surprise me, Reset body; Before -> after; the notes that matter
  const trialTab = () => ui.tab !== 'body';     // 2.0.0: the tabs that are still Trial
  function notesOf(host, n) {
    const B = api(host), notes = [...(trialTab() ? [say(host, 'bdN_backup')] : []), say(host, 'bdN_load'), say(host, 'bdN_model')], look = B.look(n), lookNow = B.lookNow(n);
    if (look) notes.push(say(host, 'bdN_lookPick', {who: host.who[n], name: look})); else if (lookNow) notes.push(say(host, 'bdN_lookOn', {who: host.who[n], name: lookNow}));
    for (const t of B.notes(n)) if (!(why(host, n) === 'own' && t === B.notes(n)[0])) notes.push(t);
    return notes;
  }
  function changesBox(host, n) {                                                       // Before -> after, at the end of what scrolls
    const B = api(host), ch = B.changes(n), T = table(host);
    const rows = ch.map(y => { const s = T.find(z => z.id === y.id); return s ? `<li><span>${host.esc(s.label)}</span><span class="mono">${host.esc(y.from ? B.text(s.id, y.from) : say(host, 'bdAsGame'))} → ${host.esc(y.to ? B.text(s.id, y.to) : say(host, 'bdAsGame'))}</span></li>` : ''; }).filter(Boolean);
    const list = rows.length ? `<ul class="bd-ba">${rows.slice(0, 8).join('')}${rows.length > 8 ? `<li class="muted">${x(host, 'bdMoreN', {n: rows.length - 8})}</li>` : ''}</ul>` : `<p class="muted small">${x(host, 'bdNoChange')}</p>`;
    return `<section class="bd-sec bd-ba-box" id="bd-ba" aria-labelledby="bd-ba-h" aria-live="polite"><h3 id="bd-ba-h">${x(host, 'bdBA')} <small class="muted">${host.esc(sex(host, n))}${whoCount(host, n) ? ' · ' + x(host, 'bdNSliders', {n: whoCount(host, n)}) : ''}</small></h3>${list}</section>`;
  }
  function footer(host, n) {
    const B = api(host), dis = off(host, n);
    const arrow = {undo: 'M8 5 3.5 9.5 8 14M4 9.5h10.5a5 5 0 0 1 0 10H9', redo: 'M16 5l4.5 4.5L16 14M20 9.5H9.5a5 5 0 0 0 0 10H15'};   // 2026-12-24 a narrow column shows the arrow alone: the words broke in the middle
    const btn = (action, key, ok, more = '') => `<button type="button" class="ch-more bd-act${arrow[key] ? ' bd-arrow' : ''}" id="bd-${key}" data-action="${action}" ${ok ? '' : 'disabled'} ${arrow[key] ? `title="${x(host, 'bdA_' + key)}"` : more}>${arrow[key] ? `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${arrow[key]}"/></svg>` : ''}<span>${x(host, 'bdA_' + key)}</span></button>`;
    const acts = `<div class="bd-acts">${btn('bdUndo', 'undo', !host.blocked() && hist[n].length > 0)}${btn('bdRedo', 'redo', !host.blocked() && fut[n].length > 0)}${btn('bdRandom', 'random', !dis)}${btn('bdReset', 'reset', !dis && B.canReset(n), `title="${host.esc(B.resetText(n))}"`)}</div>`;
    return `<div class="bd-foot">${acts}`
      + (trialTab() ? `<p class="bd-credits small"><span class="trial">${host.esc(host.trialTag())}</span></p>` : '') + '</div>';
  }

  // ---- changing: one step, remembered for Undo
  function commit(host, n, kits, replace = false) {                                  // only this page is drawn now, the rest a moment later (host.soft)
    const B = api(host); if (!B || off(host, n)) return false;
    const done = step(host, n, () => B.mute ? B.mute(() => B.set(n, kits, replace)) : B.set(n, kits, replace));
    if (done && B.mute) (host.soft || host.render)();
    return done;
  }
  function showValue(host, s, v) {                                                   // a moving slider's number, fill and label: no draw of the page
    const o = nearest(s, v), text = o ? amt(o[0]) : '';
    moverText('bd-sl-' + s.id, 'bd-v-' + s.id, s.id, (v - s.lo) / (s.hi - s.lo), v, text);
  }
  function moverText(input, output, id, part, v, text) {
    const pop = ui.pop?.id === id;
    for (const [i, o] of [[input, output], ...(pop ? [['bd-pop-r', 'bd-pop-v']] : [])]) {
      const el = document.getElementById(i), out = document.getElementById(o);
      if (el) { el.style?.setProperty?.('--p', part.toFixed(4)); el.setAttribute('aria-valuetext', text); if (pop && el !== document.activeElement) el.value = String(v); el.closest?.('.bd-sl')?.classList?.remove('unset'); }
      if (out && out.textContent !== text) { out.textContent = text; out.classList?.remove('as'); }
    }
    for (const b of [document.getElementById('bd-n-' + id), pop ? document.getElementById('bd-pop-n-' + id) : null]) if (b && b !== document.activeElement) b.value = text;
  }
  // ---- 2026-12-24 numbers. One amount of the game up or down (the arrow keys, the - and + beside a slider); id: a slider's, or 'm-<key>' for one that moves many
  function stepBy(host, n, id, dir, end = '') {
    if (off(host, n)) return;
    const m = /^m-/.test(id) ? md(n, id.slice(2)) : null;
    if (m) {
      const start = startOf(host, n, m), kits = masterKits(host, n, m.key, clamp(start.mean + dir * m.step, m.lo - 1, m.hi + 1), start);
      if (Object.keys(kits).length) commit(host, n, kits);
      return;
    }
    const s = m ? null : byId(host, id); if (!s) return;
    const a = amountNow(host, n, s), at = a === null ? -1 : s.opts.findIndex(o => o[0] === a), z = s.opts.reduce((b, o, i) => Math.abs(o[0]) < Math.abs(s.opts[b][0]) ? i : b, 0);
    let to = end === 'Home' ? 0 : end === 'End' ? s.opts.length - 1 : at >= 0 ? at + dir : dir > 0 ? (s.opts[z][0] > 0 ? z : z + 1) : (s.opts[z][0] < 0 ? z : z - 1);
    to = clamp(to, 0, s.opts.length - 1);
    if (to !== at) commit(host, n, {[s.id]: s.opts[to][1]});
  }
  // what was typed, as an amount of the game: 40 is 0.4 (0.4, the way the numbers were written before, too); '': nothing; NaN: no number
  function readNum(text) {
    const t = String(text ?? '').trim().replace(/[\u2212\u2013\u2014]/g, '-').replace(/[%+\s]/g, '').replace(',', '.');
    if (t === '') return ''; if (!/^-?(\d+\.?\d*|\.\d+)$/.test(t)) return NaN;
    const v = Number(t); return t.includes('.') && Math.abs(v) <= 1 ? v : v / 100;
  }
  // a number was typed: the nearest amount the game has is the pick, and a line says so when it is another one; past the ends: the end, with the range.
  // An empty box is "As the game has it"
  function typeNum(host, n, id, text) {
    const m = /^m-/.test(id) ? md(n, id.slice(2)) : null, s = m ? null : byId(host, id); ui.typing = null; ui.numSay = null;
    if (!m && !s || off(host, n)) { redraw(host); return; }
    const {lo, hi} = m || s, v = readNum(text), tell = (key, vars) => { ui.numSay = {id, n, text: say(host, key, vars)}; };
    if (Number.isNaN(v)) { tell('bdNumBad'); redraw(host); return; }
    if (v === '') { if (!s || !api(host).kit(n, s.id) || !commit(host, n, {[s.id]: ''})) redraw(host); return; }
    const to = clamp(v, lo, hi); if (to !== v) tell('bdNumEnd', {lo: amt(lo), hi: amt(hi)});
    let kits = {};
    if (m) kits = masterKits(host, n, m.key, to, startOf(host, n, m));
    else { const o = nearest(s, to); if (to === v && Math.abs(o[0] - v) > 0.004) tell('bdNumStep', {n: amt(o[0])}); if (amountNow(host, n, s) !== o[0]) kits[s.id] = o[1]; }
    if (!Object.keys(kits).length || !commit(host, n, kits)) redraw(host);
    if (m && to === v) { const now = masterValue(host, n, m.key) ?? to; if (Math.abs(now - v) > 0.004) { tell('bdNumStep', {n: amt(now)}); redraw(host); } }
  }
  function glideTo(el, from, to, done) {                                             // the thumb settles on the amount the game knows
    glideStop?.();
    if (reduced() || Math.abs(from - to) < 1e-3 || typeof requestAnimationFrame !== 'function') { el.value = String(to); done(); return; }
    const t0 = performance.now(), D = 140, lo = Number(el.min), hi = Number(el.max);
    let over = false;
    const stop = () => { over = true; cancelAnimationFrame(glide); clearTimeout(late); glideStop = null; };
    const end = () => { if (over) return; stop(); el.value = String(to); done(); };
    const f = now => { if (over) return; const k = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - k, 3), v = from + (to - from) * e; el.value = String(v); el.style?.setProperty?.('--p', ((v - lo) / (hi - lo)).toFixed(4));
      if (k < 1) glide = requestAnimationFrame(f); else end(); };
    const late = setTimeout(end, D + 120);                                            // a page in the background draws no frames: the pick still counts
    glideStop = stop; glide = requestAnimationFrame(f);
  }
  function masterKits(host, n, key, v, start) {                                      // every part keeps its own difference
    const m = md(n, key), out = {}, d = v - start.mean; if (!m) return out;
    for (const s of table(host).filter(y => m.names.includes(y.name))) {
      const a0 = start.parts[s.id] ?? 0, was = amountNow(host, n, s), to = clamp(a0 + d, s.lo, s.hi), o = nearest(s, to);
      if (!o) continue;
      if (was === null && Math.abs(to - a0) < 0.05) continue;                         // not set, and this part did not move (a 0..1 part pushed below 0)
      if (was === null || o[0] !== was) out[s.id] = o[1];
    }
    return out;
  }
  function liveMaster(host, n, key, v) {
    const m = md(n, key); if (!m) return;
    if (!live || live.master !== key) { live = {master: key, n, start: startOf(host, n, m), values: figValues(host, n)}; if (m.dot) stage?.focus(figName(m.dot), {turn: false}); stage?.live?.(true); }
    const d = v - live.start.mean;
    for (const s of table(host).filter(y => m.names.includes(y.name))) live.values[s.fig] = clamp(live.start.parts[s.id] + d, s.lo, s.hi);
    stage?.set(live.values);
    const text = amt(Math.round(v * 10) / 10);
    moverText('bd-m-' + key, 'bd-v-m-' + key, 'm-' + key, (v - m.lo) / (m.hi - m.lo), v, text);
    if (m.dot && live.text !== text) { live.text = text; stage?.value(figName(m.dot), text); }
  }
  function surprise(host, n) {                                                         // a believable body: one build, small differences per part
    const T = table(host), r = () => Math.random(), pick = arr => arr[Math.floor(r() * arr.length)];
    const base = pick(QUICK[n]).v, w = (r() - 0.45) * 0.5, m = r() * 0.3, v = {};
    for (const s of T) {
      if (s.late || s.group === 'extra') continue;
      const b = Object.hasOwn(base, s.name) ? base[s.name] : null;
      if (WEIGHTS.includes(s.name)) v[s.name] = clamp((b ?? 0) + w + (r() - 0.5) * 0.3, -0.9, 0.9);
      else if (MUSCLES.includes(s.name)) v[s.name] = clamp((b ?? 0.2) + m + (r() - 0.5) * 0.3, 0, 1);
      else if (b !== null) v[s.name] = clamp(b + (r() - 0.5) * 0.4, s.lo, s.hi);
      else if (r() < 0.5) v[s.name] = s.lo + (s.hi - s.lo) * (0.35 + r() * 0.3);
    }
    const out = {}; for (const s of T) if (Object.hasOwn(v, s.name)) { const o = nearest(s, v[s.name]); if (o) out[s.id] = o[1]; }
    return out;
  }
  async function picture(host, n) {                                                   // a PNG of the figure with its body code under it
    if (!stage?.snapshot) return;
    const code = SHARE()?.make(host, n) || api(host).code(n), W0 = 900, H0 = 1200;
    const blob = await stage.snapshot({w: W0, h: H0, who: WHO_KEY[n], values: figValues(host, n), hair: hairSpec(host, n).hair, beard: hairSpec(host, n).beard, ink: TAT()?.ink(host, n) || [], view: 'full'});
    const img = await createImageBitmap(blob), cv = document.createElement('canvas'), lines = code ? code.match(/.{1,64}/g) : [say(host, 'bdAllGame')];
    cv.width = W0; cv.height = H0 + 60 + lines.length * 26; const g = cv.getContext('2d');
    const bg = g.createLinearGradient(0, 0, 0, cv.height); bg.addColorStop(0, '#211340'); bg.addColorStop(1, '#0b0820'); g.fillStyle = bg; g.fillRect(0, 0, cv.width, cv.height); g.drawImage(img, 0, 0, W0, H0);
    g.fillStyle = '#fff5fa'; g.font = '600 22px system-ui, sans-serif'; g.fillText(`${host.who[n]} · AstraXO Body Editor`, 28, H0 + 34);
    g.fillStyle = '#e7dcf6'; g.font = '18px ui-monospace, Consolas, monospace'; lines.forEach((l, i) => g.fillText(l, 28, H0 + 66 + i * 26));
    cv.toBlob(b => { if (!b) return; const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `${host.who[n].toLowerCase()}-body.png`; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }, 'image/png');
  }
  async function smallPic(host, n) {
    if (!stage?.snapshot) return '';
    try { const hs = hairSpec(host, n), b = await stage.snapshot({w: 120, h: 160, who: WHO_KEY[n], values: figValues(host, n), hair: hs.hair, beard: hs.beard, brows: hs.brows, ink: TAT()?.ink(host, n) || [], view: 'full', transparent: true});
      return await new Promise(res => { const f = new FileReader(); f.onload = () => res(String(f.result || '')); f.onerror = () => res(''); f.readAsDataURL(b); }); } catch { return ''; }
  }
  // 2026-12-23 testers: "the six Quick shape tiles are empty boxes" (the dressed figure makes no pictures of other shapes, and until the plain
  // figure's pictures come there was only a shimmer): each tile draws its shape from its own numbers, a picture replaces it when one comes
  function shapeIcon(n, v) {
    const g = k => Number(v[k]) || 0, man = n === 1, c = 30;
    const sh = (man ? 17 : 14.5) + 2.5 * g('Weight: shoulder') + 2.5 * g('Muscle: shoulder') + 1.2 * g('Muscle: back');
    const ch = (man ? 15.5 : 13.5) + 2.5 * g('Weight: chest') + (man ? 1.5 * g('Muscle: chest') : 1.8 * g('Chest: volume'));
    const wa = (man ? 13 : 10.5) + 2.2 * g('Weight: belly') + 1.6 * g('Weight: obliques');
    const hp = (man ? 13.5 : 14.5) + 2.6 * g('Weight: hip') + 1.6 * g('Weight: butt') + g('Butt: shape');
    const th = 6.5 + 1.8 * g('Weight: thigh') + g('Thigh: upper width') + g('Muscle: thigh');
    const R = [[3, 17], [sh, 22], [ch, 31], [wa, 43], [hp, 53], [hp - 0.5, 60], [th + 1.5, 76], [3.8, 93], [1.2, 93], [1, 62]];
    const pts = [...R.map(([x, y]) => [c + x, y]), [c, 61], ...R.slice().reverse().map(([x, y]) => [c - x, y])].map(([x, y]) => x.toFixed(1) + ',' + y).join(' ');
    return `<svg class="bd-qs-svg" viewBox="0 0 60 96" aria-hidden="true"><circle cx="30" cy="9.5" r="6.5"/><polygon points="${pts}"/></svg>`;
  }
  async function quickPics(host) {                                                    // the Quick shapes' pictures, one at a time
    if (!stage?.snapshot || picQueue.running || (stage.shows && stage.shows() !== 'real')) return;    // (the figure is on its way: its pictures come after it)
    picQueue.running = true; const from = stage, kind = stage.shows?.() || '', first = ui.who;
    for (const n of kind === 'real' ? [first] : [first, 1 - first]) for (const q of QUICK[n]) {
      if (stage !== from || (stage.shows?.() || '') !== kind) break;                // another figure is shown now: its own pictures come with the next draw
      const key = picKey(n, q.id); if (pics.has(key)) continue;
      const T = table(host), kits = {}; for (const s of T) if (Object.hasOwn(q.v, s.name)) { const o = nearest(s, q.v[s.name]); if (o) kits[s.id] = o[1]; }
      try { const b = await stage.snapshot({w: 150, h: 200, who: WHO_KEY[n], values: figValues(host, n, kits), view: 'full', transparent: true, calm: true}); if (b) pics.set(key, URL.createObjectURL(b)); } catch { pics.set(key, ''); }
      if (n === ui.who) { const im = document.querySelector(`#bd-qs-${q.id} .bd-qs-pic`); if (im && pics.get(key)) im.innerHTML = `<img src="${pics.get(key)}" alt="">`; }
    }
    picQueue.running = false;
  }

  // ---- the page's listeners on the app's root (once): hover and focus light the dot, double-click = not set, Before is held
  // 2026-12-23 testers: "the view buttons lie over the figure's face" (3 rows in German, Right and Face off the phone's screen). The figure
  // starts under the buttons at the top of the stage: its drawing area begins below them (--bd-top), whatever their height in a language
  let topRO = null;
  function fitTop() {
    const box = document.getElementById('bd-stagebox'), bars = typeof box?.querySelectorAll === 'function' ? [...(box.querySelectorAll('.bd-top>.bd-mode, .bd-top>.bd-vbar, .bd-top>.bd-views') || [])] : null;
    if (!box || !bars?.length || typeof box.style?.setProperty !== 'function') return;
    const fit = () => { const b0 = box.getBoundingClientRect().top; let low = 0;
      for (const el of bars) { if (el.classList.contains('bd-views') && getComputedStyle(el).flexDirection !== 'row') continue; low = Math.max(low, el.getBoundingClientRect().bottom - b0); }
      box.style.setProperty('--bd-top', Math.ceil(low + 4) + 'px'); box.parentElement?.style?.setProperty?.('--bd-top-h', Math.ceil(low + 4) + 'px'); };
    fit(); topRO?.disconnect?.(); if (typeof ResizeObserver === 'function') { topRO = new ResizeObserver(fit); for (const el of bars) topRO.observe(el); }
  }
  // 2026-12-24 the height the page may take, so that the figure and the sliders stand between the app's bar at the top and its bar at the bottom: measured (a
  // longer language, a taller bar), written only when it changed. body-page.css reads --bd-over; the same as the studio's room() (ui/studio.js)
  let over = 0, lowWas = 78;
  const pageBar = () => { const p = document.querySelector?.('html.phone .phone-bar')?.offsetHeight || 0; return p ? p + 56 : 64; };   // the slim bar of the categories; a phone has its own bar above it
  function room() {
    const a = document.getElementById('ecat-pane-bodyed'), w = document.querySelector?.('#bd-page>.bd-grid'); if (typeof a?.getBoundingClientRect !== 'function' || typeof w?.getBoundingClientRect !== 'function' || typeof innerHeight !== 'number') return;
    const A = a.getBoundingClientRect(), T = w.getBoundingClientRect(); if (!A.width || !T.width) return;
    const bar = document.querySelector('.action-bar'), open = bar?.querySelector?.('details[open]'), low = open ? lowWas : lowWas = (bar?.offsetHeight || 58) + 20;
    const o = Math.round(pageBar() + 6 + (T.top - A.top) + low + 14); if (Math.abs(o - over) < 3) return;
    over = o; document.documentElement?.style?.setProperty?.('--bd-over', o + 'px');
  }
  // its tab was clicked: the page stands right under the app's bar, so all of it is in view (as the studio does). The window got another size: the page goes
  // back to that place, unless somebody scrolled away from it
  let placed = null;
  const stayed = () => { const y = window.scrollY; return placed != null && (Math.abs(y - placed) < 3 || (placed > y && y + window.innerHeight >= document.documentElement.scrollHeight - 3)); };   // (or: the page got shorter, and the window is at its end)
  function sized() { room(); if (stayed() && document.getElementById('bd-page')?.getBoundingClientRect?.().width) toView(0, true); }
  function toView(tries = 60, still = false) {
    const a = document.getElementById('bd-page')?.closest?.('.ecat-pane'); if (!a) { if (tries > 0 && typeof requestAnimationFrame === 'function') requestAnimationFrame(() => toView(tries - 1)); return; }
    room(); const top = a.getBoundingClientRect().top, bar = pageBar(); if (top >= bar - 8 && top <= bar + 24) { placed = window.scrollY; return; }
    placed = Math.max(0, window.scrollY + top - bar - 6); window.scrollTo({top: placed, behavior: still || reduced() ? 'auto' : 'smooth'});
  }
  // a part's Details were opened: they come into view in the box that scrolls, the easy slider above them still seen
  function partInView(key) {
    const row = document.getElementById('bd-row-m-' + key), f = document.getElementById('bd-fine-' + key); if (typeof f?.getBoundingClientRect !== 'function' || !row) return;
    const box = scroller(f); if (!box) return;
    const B = box.getBoundingClientRect(), R = row.getBoundingClientRect(), low = f.getBoundingClientRect().bottom + 6 - B.bottom, by = Math.min(low, R.top - B.top - 4);
    if (by > 1) box.scrollTo?.({top: box.scrollTop + by, behavior: reduced() ? 'auto' : 'smooth'});
  }
  // the box around el that scrolls (the sliders' own; on a phone everything under the figure), or null: the window does
  function scroller(el) { let p = el.parentElement; while (p && p !== document.body && !(p.scrollHeight > p.clientHeight + 4 && /(auto|scroll)/.test(getComputedStyle(p).overflowY))) p = p.parentElement; return p && p !== document.body ? p : null; }
  // the element el back to `top` pixels from the window's top, in the box around it that scrolls: never lower than that box's first line, so what comes
  // under it is seen. Nothing scrolls there: all of it is in view, and the page itself never moves (2026-12-24)
  function keepAt(el, top) {
    const p = scroller(el); if (!p) return;
    const d = el.getBoundingClientRect().top - Math.min(top, p.getBoundingClientRect().top + 14); if (Math.abs(d) >= 2) p.scrollTop += d;
  }
  function hook(root) {
    if (hooked || !root?.addEventListener) return;
    hooked = true; window.addEventListener?.('stage3d-consent', newStage);             // the 3D switch was turned on or off: the figure changes with it
    window.addEventListener?.('resize', sized);
    root.addEventListener('click', e => {
      if (e.target.closest?.('[data-action="edCat"][data-cat="bodyed"]') && typeof requestAnimationFrame === 'function') requestAnimationFrame(() => toView());
      const b = e.target.closest?.('[data-bd-num]'); if (b && !ui.typing && b.selectionStart === b.selectionEnd) b.select?.();   // a click on a number marks all of it: typing replaces it
    });
    root.addEventListener('focusout', e => { const b = e.target.closest?.('[data-bd-num]'); if (b && ui.typing?.id === b.dataset.bdNum) ui.typing = null; });   // (typed and put back: no change came)
    // 2026-12-23 testers: "the wheel over the figure zooms instead of scrolling the page". The wheel zooms only after a click on the figure;
    // a click anywhere else and the wheel scrolls the page again (the touch screen's two fingers are not this)
    root.addEventListener('pointerdown', e => { wheelOn = !!e.target?.closest?.('#bd-stage-host'); }, true);
    root.addEventListener('wheel', e => { if (!wheelOn && e.target?.closest?.('#bd-stage-host') && !e.ctrlKey) e.stopPropagation(); }, {capture: true, passive: true});
    const rowOf = el => el?.closest?.('[data-bd-row]');
    const focusRow = el => { const host = hostNow, r = rowOf(el); if (!host || !stage) return; const id = r?.dataset.bdRow, s = id && byId(host, id), m = /^m-/.test(id || '') ? md(ui.who, id.slice(2)) : null;
      for (const y of qa('.bd-sl.hot')) if (y !== r) y.classList?.remove('hot');
      if (s) { r.classList?.add('hot'); stage.focus(s.fig); } else if (m) { r.classList?.add('hot'); if (!live) stage.focus(m.dot ? figName(m.dot) : null); } else if (!live) stage.focus(null); };
    root.addEventListener('pointerover', e => { if (e.target.closest?.('#bd-page .bd-right')) focusRow(e.target); });
    root.addEventListener('focusin', e => { if (e.target.closest?.('#bd-page')) focusRow(e.target); });
    root.addEventListener('pointerout', e => { const from = e.target.closest?.('#bd-page .bd-right'); if (from && !e.relatedTarget?.closest?.('#bd-page .bd-right') && !live && stage && document.activeElement?.closest?.('[data-bd-row]') == null) { stage.focus(null); for (const y of qa('.bd-sl.hot')) y.classList?.remove('hot'); } });
    window.addEventListener('keydown', e => { if (e.key !== 'Escape' || !hostNow || e.defaultPrevented || root.contains(e.target)) return; if (ui.pop) closePop(); else if (ui.big) { ui.big = false; redraw(hostNow); } });   // nothing on the page has the focus: the same order
    let downX = 0, downY = 0;
    root.addEventListener('pointerdown', e => { downX = e.clientX; downY = e.clientY; });
    root.addEventListener('click', e => {                                             // Free view off: a click on a slider (not a drag) shows its part
      const r = e.target.closest?.('.bd-right [data-bd-sl],.bd-right [data-bd-master]'), host = hostNow; if (!r || !host || !stage || ui.free || r.disabled) return;
      if (e.detail && Math.hypot(e.clientX - downX, e.clientY - downY) > 4) return;
      const s = r.dataset.bdSl !== undefined ? byId(host, r.dataset.bdSl) : null, m = r.dataset.bdMaster !== undefined ? md(ui.who, r.dataset.bdMaster) : null, name = s ? s.fig : m?.dot ? figName(m.dot) : null;
      if (name) stage.focus(name, {turn: true});
    });
    root.addEventListener('dblclick', e => { const el = e.target.closest?.('[data-bd-sl]'), host = hostNow; if (!el || !host || el.disabled) return; e.preventDefault(); glideStop?.(); live = null; commit(host, ui.who, {[el.dataset.bdSl]: ''}); });
    const peek = on => { const host = hostNow; if (!host || !stage || ui.peek === on) return; ui.peek = on; const B = api(host); stage.set(figValues(host, ui.who, on ? B.saved(ui.who) : null)); stageSent.set = null; const bi = TAT()?.ink(host, ui.who, on); if (bi) { stageSent.ink = null; void stage.ink?.(bi); } document.getElementById('bd-before')?.setAttribute('aria-pressed', String(on)); document.getElementById('bd-stagebox')?.classList?.toggle('peek', on); };
    root.addEventListener('pointerdown', e => { if (e.target.closest?.('#bd-before')) { e.preventDefault(); peek(true); } if (e.target.closest?.('[data-bd-sl],[data-bd-master]')) { glideStop?.(); pressing = true; } });
    for (const t of ['pointerup', 'pointercancel']) window.addEventListener(t, () => { pressing = false; peek(false); });
    root.addEventListener('keyup', e => { if (e.target.closest?.('#bd-before') && (e.key === ' ' || e.key === 'Enter')) peek(false); });
    root.addEventListener('keydown', e => { if (e.target.closest?.('#bd-before') && (e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); peek(true); } });
  }

  function goTab(t) {                                                                  // a tab, with the camera where it works
    if (!TABS.includes(t) || t === ui.tab) return;
    TAT()?.leave(); SHARE()?.leave();
    goHome('full');                                                                   // a view the user chose stays
    ui.tab = t;
  }

  let lateT = 0, pressing = false;
  window.BodyPage = {
    who: () => ui.who,
    side(n) { if ((n === 0 || n === 1) && ui.who !== n) { ui.who = n; ui.code = ''; ui.codeBad = false; ui.codeOk = ''; ui.saySaved = ''; } },   // 2026-12-23 HOOKS: the character looked at in the Character Studio
    // the app's whole draw, once the figure has settled (null: drop it); never while a slider is held: that draw would put its thumb back
    later(fn) { if (lateT && typeof clearTimeout === "function") clearTimeout(lateT); const go = () => { if (live || pressing) { lateT = setTimeout(go, 250); return; } lateT = 0; fn(); }; lateT = fn ? setTimeout(go, 450) : 0; },
    words: (host, key, vars) => say(host, key, vars),
    quick: n => QUICK[n === 1 ? 1 : 0].map(y => y.id),                                 // 2026-12-23 HOOKS (SEARCH2): the Quick shapes for the studio's one search (ui/search-all.js)
    stage: () => stage,                                                               // for the self-tests and pictures: the stage in use (or null)
    count(host) { const B = api(host); if (!B) return 0; return whoCount(host, 0) + whoCount(host, 1); },
    sliders(n, s, rows) { return slidersOf(rows, n === 1 ? 1 : 0, s); },   // 2026-12-23 the Review's number (characters.js review: its table)
    // 2026-12-24 a pasted body's list (ui/any-piece.js bodyCard): its sliders by this page's groups, with this page's names and amounts.
    // shape {layer: kit} -> {groups: [{g, name, rows: [{id, name, a, kind: 'muscle'|'weight'|''}]}], all: {muscle, weight} (how many the table has)}
    list(host, shape) {
      const B = api(host), T = B ? table(host) : [], s = shape && typeof shape === 'object' ? shape : {}, kind = y => /^Muscle: /.test(y.name) ? 'muscle' : /^Weight: /.test(y.name) ? 'weight' : '';
      const groups = GROUPS.map(g => ({g: g.id, name: say(host, 'bdG_' + g.id), rows: T.filter(y => y.group === g.id && s[y.id]).sort((a, b) => g.names.indexOf(a.name) - g.names.indexOf(b.name))
        .map(y => ({id: y.id, name: y.label || y.name, a: B.amountOf(y.id, s[y.id]), kind: kind(y)})).filter(r => Number.isFinite(r.a))})).filter(g => g.rows.length);
      return {groups, all: {muscle: T.filter(y => kind(y) === 'muscle').length, weight: T.filter(y => kind(y) === 'weight').length}};
    },
    reset() { for (const n of [0, 1]) { hist[n].length = 0; fut[n].length = 0; } ui.code = ''; ui.codeBad = false; ui.codeOk = ''; ui.mineGone = null; ui.saySaved = ''; live = null; TAT()?.reset(); SHARE()?.reset(); },
    // a body code from another page (Share codes): the Saved tab with the code in its box; the caller opens this page
    paste(text) { SHARE()?.take(text); ui.tab = 'saved'; try { document.querySelector('[data-action="edCat"][data-cat="bodyed"]')?.click(); } catch { /* the page is not there */ } },
    pane,
    after(root, host) {
      hostNow = host; hook(root); TAT()?.hook(root, PAGE);
      const box = document.getElementById('bd-stage-host');
      // 2026-12-22: away from this page its figure goes (one heavy 3D figure at a time: memory); it comes back with the page
      if (!box) { dropStage(); if (ui.big) { ui.big = false; document.documentElement.classList?.remove('bd-big-on'); } return; }
      if (!host.barber()) host.loadBarber();                                        // the hair the save has, on the figure from the start
      if (TAT() && !host.tats?.()) host.loadTats?.();                               // and the tattoos
      if (!stage) { void makeStage(host); return; }
      if (stage.el.parentNode !== box) { stage.mount(box); stageSent = {}; }
      fitTop(); feed(host);                                                         // (first its box, then the figure: it asks how much room is left)
      const tb = ui.tape && document.getElementById('bd-tapebox'); if (tb) tb.innerHTML = tapeHtml(host);   // now the figure is this character's, with the picked sizes
      if (ui.tab === 'body') void quickPics(host);
      fitTop(); room();
      document.documentElement.classList?.toggle('bd-big-on', ui.big);
    },
    action(action, el, host) {
      hostNow = host;
      const n = ui.who, B = api(host);
      if (!B) return false;
      if (/^bdTat/.test(action) && TAT()) { askedInk = action === 'bdTatSee'; try { return TAT().action(action, el, host, PAGE); } finally { askedInk = false; } }
      if (SHARE()?.action(action, el, host, PAGE)) return true;
      if (action !== 'bdPopClose') ui.numSay = null;                                // the line after a typed number goes with the next step
      switch (action) {
        case 'bdStep': ui.typing = null; stepBy(host, n, String(el.dataset.id || ''), Number(el.dataset.dir) < 0 ? -1 : 1); return true;
        case 'bdFine': {                                                            // Details: one part open at a time; the figure may show that part
          const k = String(el.dataset.key || ''), F = FINE[n][k]; if (!F) return true;
          ui.fine = ui.fine === k ? '' : k; goHome(ui.fine ? F.view : 'full'); stageSent.dots = null; (host.paint || host.render)();
          if (ui.fine) partInView(k); return true;
        }
        case 'bdWho': { const w = Number(el.dataset.who); if (w === 0 || w === 1) { ui.who = w; ui.code = ''; ui.codeBad = false; ui.codeOk = ''; ui.saySaved = ''; } break; }
        case 'bdTab': goTab(el.dataset.tab); break;
        case 'bdView': if (VIEWS.includes(el.dataset.view)) { ui.view = el.dataset.view; stage?.view(ui.view); } break;
        case 'bdSide': if (SIDES.includes(el.dataset.side)) stage?.side?.(el.dataset.side); return true;
        case 'bdResetView': stage?.reset?.(); return true;
        case 'bdFree': ui.free = !ui.free; keep(FREE_KEY, ui.free); break;
        case 'bdMode': { const m = el.dataset.mode === 'sport' ? 'sport' : 'look'; if (m === ui.mode) return true; ui.mode = m; bad3d = {}; try { localStorage.setItem(MODE_KEY, m); } catch { /* this page only */ } dropStage(); break; }
        case 'bdPopClose': { const p = ui.pop, dot = p?.key ? qa('.b3-dot').find(b => b.dataset.name === p.name) : null; closePop(); dot?.focus?.({preventScroll: true}); return true; }
        case 'bdReal': if (window.Stage3D?.enabled?.() === true) newStage(); else window.Stage3D?.setEnabled?.(true); return true;
        case 'bdTurnL': stage?.turn(-45); return true;
        case 'bdTurnR': stage?.turn(45); return true;
        case 'bdBig': ui.big = !ui.big; break;
        case 'bdAdv': {                                                             // simple view <-> Advanced editing: nothing picked changes
          ui.adv = !ui.adv; if (!ui.adv) ui.big = false;
          try { localStorage.setItem(ADV_KEY, ui.adv ? '1' : '0'); } catch { /* this page only */ }
          // 2026-12-23 testers: "Advanced editing moved the page up about 560 px". The button stood low and the page scrolled to it at the top:
          // now what the user goes to (the Advanced sliders, or the button back in the simple view) comes where the button was
          const was = document.getElementById('bd-adv')?.getBoundingClientRect?.().top;
          stageSent.dots = null; (host.paint || host.render)();
          const b = document.getElementById('bd-adv'), to = document.getElementById(ui.adv ? 'bd-parts-h' : 'bd-e-h') || b;
          b?.focus?.({preventScroll: true}); if (to && Number.isFinite(was)) keepAt(to, was);
          return true;
        }
        case 'bdBefore': return true;                                               // held (pointerdown / Space): see hook()
        case 'bdCompare': if (['off', 'ghost', 'split'].includes(el.dataset.cmp)) ui.compare = el.dataset.cmp; break;
        case 'bdDots': ui.dots = !ui.dots; keep(DOTS_KEY, ui.dots); break;
        case 'bdTape': ui.tape = !ui.tape; break;
        case 'bdSculpt': ui.sculpt = !ui.sculpt; break;
        case 'bdGroup': { const g = el.dataset.group; if (!GROUPS.some(y => y.id === g)) return true; if (ui.open.has(g)) ui.open.delete(g); else ui.open.add(g); break; }
        case 'bdQuick': { const q = QUICK[n].find(y => y.id === el.dataset.id); if (!q) return true; const kits = {}; for (const s of table(host)) { if (Object.hasOwn(q.v, s.name)) { const o = nearest(s, q.v[s.name]); if (o) kits[s.id] = o[1]; } } commit(host, n, kits, true); return true; }
        case 'bdPreset': { const p = B.presets(n).find(y => y.id === el.dataset.id); if (p) commit(host, n, Object.fromEntries(Object.entries(p.shape).filter(([id, k]) => byId(host, id) && HEX8.test(k))), true); return true; }
        case 'bdFav': { const k = String(el.dataset.key || ''), A = window.LookBuilder?.api, F = A?.favs?.(); if (!F || !/^\w+:body:./.test(k)) return true; if (F.has(k)) F.delete(k); else F.add(k); A.keepFavs?.(); (host.paint || host.render)(); document.getElementById(el.id)?.focus?.({preventScroll: true}); return true; }
        case 'bdPresetsAll': ui.presetsAll = !ui.presetsAll; break;
        case 'bdUndo1': { const id = el.dataset.id; if (byId(host, id)) step(host, n, () => B.undo(n, id)); return true; }
        case 'bdUndo': if (!host.blocked()) back(host, n, hist, fut); return true;
        case 'bdRedo': if (!host.blocked()) back(host, n, fut, hist); return true;
        case 'bdRandom': commit(host, n, surprise(host, n), true); return true;
        case 'bdReset': if (!off(host, n)) step(host, n, () => B.reset(n)); return true;
        case 'bdCopy': { const c = B.code(n); if (!c) return true; const done = () => { ui.codeOk = say(host, 'bdCopied'); redraw(host); };
          // 2026-12-24 (rule 14: only our codes are copied): through the page's copy (ui/app.js shareCopy asks the engine first about a code of another tool)
          const pick = () => { document.getElementById('bd-code-out')?.select?.(); };
          try { Promise.resolve(host.copy ? host.copy(c) : navigator.clipboard.writeText(c)).then(done, pick); } catch { pick(); } return true; }
        case 'bdCodeUse': {
          const got = B.readCode(ui.code); ui.codeOk = '';
          if (!got) { ui.codeBad = true; break; }
          if (commit(host, n, got, el.dataset.how === 'replace')) { ui.code = ''; ui.codeBad = false; ui.codeOk = say(host, el.dataset.how === 'replace' ? 'bdCodeReplaced' : 'bdCodeAdded'); }
          break;
        }
        case 'bdMineSave': {
          const list = mine(), name = (ui.mineName.trim() || say(host, 'bdNameDefault', {who: host.who[n], k: list.filter(b => b.who === n).length + 1})).slice(0, 40);
          const item = {id: 'b' + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36), name, who: n, code: SHARE()?.make(host, n, {name: ui.mineName.trim()}) || B.code(n), pic: '', at: Date.now()};
          if (list.length >= MINE_MOST) { ui.saySaved = say(host, 'bdMineFull', {n: MINE_MOST}); break; }
          ui.saySaved = keepMine([item, ...list]) ? say(host, 'bdKept', {name}) : say(host, 'bdNoStore'); ui.mineName = '';
          void smallPic(host, n).then(pic => { if (!pic) return; const l = mine(), b = l.find(y => y.id === item.id); if (b) { b.pic = pic; keepMine(l); redraw(hostNow); } });
          break;
        }
        case 'bdMineLoad': { const b = mine().find(y => y.id === el.dataset.id); if (!b) return true; if (!b.code) { commit(host, n, {}, true); return true; }
          if (!SHARE()) { const g0 = B.readCode(b.code); if (g0) commit(host, n, g0, true); else { ui.codeBad = true; break; } return true; }
          const got = SHARE()?.read(host, b.code); if (!got || got.error) { ui.saySaved = say(host, 'bcErr_' + (got?.error || 'bad')); break; }
          const r = SHARE().use(host, n, got, 'replace', PAGE, {body: true, hair: true, ink: true, bare: true}); ui.saySaved = r.left.length ? say(host, 'bcLeft', {list: [...new Set(r.left)].join(', ')}) : ''; PAGE.soft(host); return true; }
        case 'bdMineDel': { const l = mine(), k = l.findIndex(y => y.id === el.dataset.id); if (k < 0) return true; ui.mineGone = {...l[k], at0: k}; l.splice(k, 1); keepMine(l); ui.saySaved = ''; break; }
        case 'bdMineUndo': { const g = ui.mineGone; if (g) { const l = mine(), {at0, ...b} = g; l.splice(Math.min(at0, l.length), 0, b); keepMine(l); ui.mineGone = null; } break; }
        case 'bdPicture': if (ui.picBusy) return true; ui.picBusy = true; void picture(host, n).catch(() => {}).finally(() => { ui.picBusy = false; redraw(hostNow); }); break;
        default: return false;
      }
      (host.paint || host.render)();
      return true;
    },
    input(el, host) {
      hostNow = host;
      if (TAT()?.input(el, host, PAGE) || SHARE()?.input(el, host, PAGE)) return true;
      if (el?.dataset?.bdNum !== undefined) { ui.typing = {id: el.dataset.bdNum, n: ui.who, text: String(el.value).slice(0, 6)}; return true; }   // (kept over a draw; it counts with Enter or when the box is left)
      if (el?.dataset?.bdSl !== undefined || el?.dataset?.bdMaster !== undefined) ui.typing = null;
      if (el?.dataset?.bdSl !== undefined) {                                         // a slider moving: the figure and its number only
        const s = byId(host, el.dataset.bdSl), n = ui.who; if (!s || off(host, n)) return true;
        const v = clamp(Number(el.value), s.lo, s.hi);
        if (!live || live.id !== s.id) { live = {id: s.id, n, values: figValues(host, n)}; stage?.focus(s.fig, {turn: false}); stage?.live?.(true); }
        live.values[s.fig] = v; stage?.set(live.values); const o = nearest(s, v), t = o ? amt(o[0]) : '';
        if (live.text !== t) { live.text = t; stage?.value(s.fig, t); }
        showValue(host, s, v); return true;
      }
      if (el?.dataset?.bdMaster !== undefined) { const key = el.dataset.bdMaster; if (md(ui.who, key) && !off(host, ui.who)) liveMaster(host, ui.who, key, Number(el.value)); return true; }
      if (el?.id === 'bd-code-in') { ui.code = String(el.value).slice(0, 8 + 64 * 9); ui.codeBad = false; ui.codeOk = '';
        for (const id of ['bd-code-rep', 'bd-code-add']) { const b = document.getElementById(id); if (b) b.disabled = !ui.code || off(host, ui.who); } return true; }
      if (el?.id === 'bd-mine-new') { ui.mineName = String(el.value).slice(0, 40); return true; }
      if (el?.id === 'bd-preset-q') { ui.presetQ = String(el.value).slice(0, 40); (host.paint || host.render)(); return true; }
      return false;
    },
    change(el, host) {
      hostNow = host;
      if (SHARE()?.change(el, host, PAGE)) return true;
      if (el?.dataset?.bdNum !== undefined) { typeNum(host, ui.who, el.dataset.bdNum, el.value); return true; }
      if (el?.dataset?.bdSl !== undefined || el?.dataset?.bdMaster !== undefined) ui.numSay = null;
      if (el?.dataset?.bdSl !== undefined) {                                         // let go: glide to the amount, then it is the pick
        const s = byId(host, el.dataset.bdSl), n = ui.who; if (!s || off(host, n)) return true;
        const v = clamp(Number(el.value), s.lo, s.hi), o = nearest(s, v); if (!o) return true;
        glideTo(el, v, o[0], () => { live = null; if (amountNow(host, n, s) === o[0]) { (host.soft || host.render)(); return; } commit(host, n, {[s.id]: o[1]}); });
        return true;
      }
      if (el?.dataset?.bdMaster !== undefined) {
        const key = el.dataset.bdMaster, n = ui.who; if (!md(n, key) || off(host, n)) return true;
        const v = Number(el.value), start = live?.master === key ? live.start : null; live = null;
        if (start) { const kits = masterKits(host, n, key, v, start); if (Object.keys(kits).length) commit(host, n, kits); else (host.soft || host.render)(); }
        return true;
      }
      if (el?.dataset?.bdPose !== undefined) { if (POSES.includes(el.value)) { ui.pose = el.value; (host.paint || host.render)(); } return true; }
      if (el?.dataset?.bdMine !== undefined) { const l = mine(), b = l.find(y => y.id === el.dataset.bdMine), name = String(el.value).trim().slice(0, 40); if (b && name) { b.name = name; keepMine(l); } redraw(host); return true; }
      return false;
    },
    // the keyboard: a slider goes amount by amount (Delete: not set), Escape leaves the big view
    key(event, host) {
      hostNow = host;
      const el = event.target;
      if (event.key === 'Escape' && ui.pop) { event.preventDefault?.(); this.action('bdPopClose', el, host); return true; }   // the card first, then the big view: one press, one thing
      if (event.key === 'Escape' && ui.big) { ui.big = false; redraw(host); return true; }
      const id = el?.dataset?.bdSl, mk = el?.dataset?.bdMaster, box = el?.dataset?.bdNum;
      if (box !== undefined) {                                                      // a number box: up and down go one amount, Escape puts the number back; every other key types
        const d = {ArrowUp: 1, ArrowDown: -1, PageUp: 3, PageDown: -3}[event.key];
        if (event.key === 'Escape' && ui.typing) { event.preventDefault?.(); ui.typing = null; redraw(host); return true; }
        if (!d) return false;
        event.preventDefault?.(); ui.typing = null; ui.numSay = null; stepBy(host, ui.who, box, d); return true;
      }
      if (id === undefined && mk === undefined) return false;
      const n = ui.who, k = event.key, dir = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 3, PageDown: -3}[k];
      if (!dir && !['Home', 'End', 'Delete', 'Backspace'].includes(k)) return false;
      event.preventDefault?.();
      if (off(host, n)) return true;
      ui.numSay = null;
      if (mk !== undefined) { if (dir) stepBy(host, n, 'm-' + mk, dir); return true; }
      const s = byId(host, id); if (!s) return true;
      if (k === 'Delete' || k === 'Backspace') { if (api(host).kit(n, s.id)) commit(host, n, {[s.id]: ''}); return true; }
      stepBy(host, n, s.id, dir || 0, dir ? '' : k);
      return true;
    }
  };
})();
