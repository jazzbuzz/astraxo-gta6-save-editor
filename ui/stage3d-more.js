'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// The figure's other shapes (Trial, 2026-12-24, the owner: "Everything have to render on our dummy"): every piece of the list that Save
// Garage's index has no file of is drawn with its own shape, through this editor's server (engine/moreshapes.py: /api/stage3d/more/...,
// fetched once and kept on this PC). ui/stage3d.js loads this file itself and asks it at five places:
//   ready()                    the list of shapes (once; resolves also when it can't be had: then nothing more is drawn)
//   item(who, id8)             a piece of the index's form {src: {web: {file: 'more:<name>'}}, slot, layer, hides, tint: null, more} or null.
//                              What piece: window.NpcData.shape(id8) (the page's list: {model, m | g, a, cs, col, slot, deco ...})
//   dress(THREE, obj, more)    after the file is parsed: its colour (the colour picture, coloured here for the piece's three colours, or its
//                              one plain colour), metal for jewellery, gloss for nails; resolves when the picture is on (or without one)
//   skin(THREE, v, obj)        a shape without joints of its own (nails, some jewellery) takes the body's: every point the joints of the body's
//                              nearest point, so it moves with the arms like the body does
//   key(more)                  what makes two colours of one shape look different (look3d)
// Pictures: at most two downloads at a time; the newest ask first. A picture that can't be had: the piece in its plain colour.
(function () {
  if (window.Stage3DMore) return;
  const API = new URL('api/stage3d/more/', new URL('/', document.baseURI)).href;
  const ID8 = /^[0-9a-f]{8}$/, NAME = /^[a-z0-9_]{1,120}$/, MAP = /^[0-9a-f]{16}$/, HEX6 = /^[0-9a-f]{6}$/i;
  let doc = null, docP = null, byM = null;
  // 2026-12-24 how clothes hang on the bones (engine/others/rig.bin, a small map per body: cells of 4 cm of cloth with the bones that move it there,
  // measured from the clothes whose files say it). A garment whose own file has no usable joints takes those of the cloth next to each of its points;
  // before, the nearest bones: a shirt's sleeves stayed out in the air while the arms hung down
  let rig = null;
  function readRig(buf) {
    const d = new DataView(buf), u = new Uint8Array(buf); if (String.fromCharCode(...u.subarray(0, 6)) !== 'XRIG1\n') return null;
    const hl = d.getUint32(6, true), h = JSON.parse(new TextDecoder().decode(u.subarray(10, 10 + hl))), base = 10 + hl, out = {}, pad = x => x + (4 - x % 4) % 4;
    for (const [g, b] of Object.entries(h.bodies)) {
      const n = b.n; let at = base + b.at; const pos = new Int16Array(buf.slice(at, at + n * 6)); at += pad(n * 6); const nor = new Int8Array(buf.slice(at, at + n * 3)); at += pad(n * 3);
      const idx = u.slice(at, at + n * 4); at += n * 4; const w = u.slice(at, at + n * 4), P = new Float32Array(n * 3), grid = new Map();
      for (let i = 0; i < n * 3; i++) P[i] = pos[i] * h.scale;
      for (let i = 0; i < n; i++) { const k = rigKey(Math.floor(P[i * 3] / RIG), Math.floor(P[i * 3 + 1] / RIG), Math.floor(P[i * 3 + 2] / RIG)); let l = grid.get(k); if (!l) grid.set(k, l = []); l.push(i); }
      out[g] = {n, P, N: nor, idx, w, grid, bones: b.bones, up: b.up};
    }
    return out;
  }
  const RIG = 0.04, rigKey = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + (z + 512);
  // 2026-12-25 the prints of the clothes (ui/stage3d-prints.js) and the colours of their parts (ui/stage3d-parts.js), both loaded from here: their lists come along with this one
  function script(name, file) {
    try {
      if (window[name] || typeof document === 'undefined' || !document.createElement || document.querySelector?.(`script[data-s3d="${name}"]`)) return null;
      const me = document.currentScript, s = document.createElement('script');
      s.src = new URL(file, (me && me.src) || document.baseURI).href; s.defer = true; s.dataset.s3d = name;
      const p = new Promise(done => { s.onload = s.onerror = () => done(); });
      (document.head || document.documentElement).append(s); return p;
    } catch { return null; /* a page without it: plain cloth */ }
  }
  const printsIn = script('Stage3DPrints', 'stage3d-prints.js'), partsIn = script('Stage3DParts', 'stage3d-parts.js'), clothIn = script('Stage3DCloth', 'stage3d-cloth.js');      // (2026-12-28 the cloths of the customs)
  const listOf = async (name, inn) => { try { await inn; return await window[name]?.ready?.(); } catch { return false; } };
  const prints = () => Promise.all([listOf('Stage3DPrints', printsIn), listOf('Stage3DParts', partsIn)]);
  const coloursOf = (id, n) => { try { return window.Stage3DParts?.of?.(id, n) || ''; } catch { return ''; } };
  const printOf = id => { try { return window.Stage3DPrints?.key?.(id) || ''; } catch { return ''; } };
  function ready() {
    if (doc) return Promise.resolve(doc);
    if (!docP) {
      const printsP = prints();
      const rigP = rig ? null : fetch(API + 'rig', {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'}).then(r => (r.ok ? r.arrayBuffer() : null)).then(b => { if (b) rig = readRig(b); }).catch(() => null);
      docP = fetch(API + 'index', {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'})
        .then(r => (r.ok ? r.json() : null)).then(async j => {
          await rigP; await printsP;
          if (j && j.format === 'astra-more/1' && j.shapes && Array.isArray(j.dirs) && Array.isArray(j.hides)) { doc = j; byM = null; }
          return doc;
        }).catch(() => null).finally(() => { if (!doc) setTimeout(() => { docP = null; }, 30000); });
    }
    return docP;
  }
  const own = (o, k) => !!o && Object.prototype.hasOwnProperty.call(o, k);
  function mOf(n, x) { const d = doc.dirs[x[0]] || ''; return d + '/' + (x[1][0] === '/' ? x[1].slice(1) : n + '_' + x[1]); }
  function nameOf(info) {
    if (!info) return '';
    if (typeof info.model === 'string' && NAME.test(info.model) && own(doc.shapes, info.model)) return info.model;
    if (typeof info.m === 'string') {
      if (!byM) { byM = new Map(); for (const n of Object.keys(doc.shapes)) byM.set(mOf(n, doc.shapes[n]), n); }
      return byM.get(info.m) || '';
    }
    return '';
  }
  const WHOLE = new Set(['8821ab7c', 'ac82ad6b']);
  const CLOTH = new Set(['top', 'outer', 'full', 'bottom']);      // what hangs as clothes do (skin)
  // an animal's own parts (cr?_ models) and the places of the list that are worn on a person's head, at the tail or on the back
  const ANIMAL = /^cr[a-z]_/;
  const WORN_AT = Object.fromEntries([...['ea24b45e', '80c8c1af', '6eb0499e', '343822c2', '378ad10c', '96edae5c', '478a748c', 'b7921b46', 'e89cacb1', '9925c067', 'e971437f', 'b1579928'].map(c => [c, 'head']),
    ...['7cbe434c', '72e9572f'].map(c => [c, 'tail']), ...['09b9b68b', '1d257212'].map(c => [c, 'back'])]);
  const PLACE_BONE = {head: 'SKEL_Head', tail: 'SKEL_Pelvis', back: 'SKEL_Spine3', wrist: 'SKEL_L_Hand'};   // a whole body, a whole animal: the figure's own body and head go while it is worn
  const SLOT_OF = {Nails: 'nails', 'Toe nails': 'nails'};
  const states = new Map();                      // item -> the state last asked for it (the page's list answers per state)
  function state(id8, st) { const id = String(id8 || '').toLowerCase(); if (ID8.test(id) && ID8.test(String(st || ''))) { states.delete(id); states.set(id, String(st).toLowerCase()); if (states.size > 400) states.delete(states.keys().next().value); } }
  // true when the version last asked for looks different from the item's basic version (NpcData.plain), or the index's one file of the item is another
  // model altogether (doc.basic): then that file is not it
  let odd = null;
  function other(id8) { const id = String(id8 || '').toLowerCase(), at = states.get(id) || ''; if (doc && Array.isArray(doc.basic)) { if (!odd) odd = new Set(doc.basic); if (odd.has(id)) return true; } try { return !!at && typeof window.NpcData?.plain === 'function' && window.NpcData.plain(id, at) === false; } catch { return false; } }
  // the colour of a card's version: its map (only one the list has), the map's three colours, or one plain colour
  function coat(info) {
    const a = typeof info.a === 'string' && MAP.test(info.a) && own(doc.tex, info.a) ? info.a : '';
    const cs = a && typeof info.cs === 'string' && /^[0-9a-f]{6}(,[0-9a-f]{6}){0,2}$/i.test(info.cs) ? info.cs.toLowerCase() : '';
    const col = typeof info.col === 'string' && HEX6.test(info.col.replace(/^#/, '').split(':')[0]) ? info.col.replace(/^#/, '').split(':')[0].toLowerCase() : '';
    return {a, cs, col};
  }
  const theirFile = (who, look) => { try { const f = window.Stage3D && window.Stage3D.npcInfo; return typeof f !== 'function' || !!f(who, look); } catch { return true; } };
  function item(who, id8, st) {
    const id = String(id8 || '').toLowerCase();
    if (!doc || !ID8.test(id)) return null;
    const D = window.NpcData, at = ID8.test(String(st || '')) ? String(st).toLowerCase() : states.get(id) || '';
    let info = null;
    try { info = D && typeof D.shape === 'function' ? (at ? D.shape(id, at) : D.shape(id)) : null; } catch { info = null; }
    // a face without a person of ours: its own head shape (hm) with the face's colour picture, and its own eyes (eyes {model, a, ef})
    // a face of a person of ours: the page draws that person (opts.npc), when the figure has a file of them. 2026-12-24 (Kent Paul, the alien, the demons and 40 more stood
    // there with Jason's own face): 50 of our looks have none; their face is drawn from the list as any other
    if (info && typeof info.look === 'string' && info.look && theirFile(who, info.look)) return null;
    if (info && ((typeof info.hm === 'string' && info.hm) || (info.eyes && typeof info.eyes === 'object'))) return faceItem(info, who);
    const n = nameOf(info);
    if (!n) return null;
    const x = doc.shapes[n], flags = String(x[6] || ''), hides = doc.hides[x[5]] || [];
    const {a, cs, col} = coat(info);
    const label = String(info.label || info.kind || (Array.isArray(info.place) ? info.place[1] : '') || '');
    const more = {n, a, cs, col, flat: flags.includes('f'), est: flags.includes('e'), gen: !!x[2], slot: x[3], label,
      metal: /Watches|Bracelets|Bangles|Rings|Necklaces|Ties|Body chains|Piercings|studs|bars|Badges/i.test(label) || /^(necklace|bracelet|bangle|ring|earring|piercing|watch)/.test(n),
      nails: SLOT_OF[label] || (/^(fingernails|toenails)/.test(n.replace(/^cs_[a-z]+_[a-z]+_/, '')) ? 'nails' : ''),
      deco: typeof info.deco === 'string' && info.deco ? info.deco : null, place: '', anchor: null,
      // a whole body (8821ab7c) or a full ANIMAL (an animal's model at ac82ad6b) replaces the figure; people's full outfits at ac82ad6b keep
      // head, hair and arms by their own hides
      whole: String(info.cat || '').toLowerCase() === '8821ab7c' || (String(info.cat || '').toLowerCase() === 'ac82ad6b' && ANIMAL.test(n)), cat: String(info.cat || '').toLowerCase()};
    if (more.cat === '378ad10c' && !ANIMAL.test(n)) more.slot = 'head';
    if (printOf(id)) more.print = id;
    if (typeof info.cloth === 'string' && /^c\d{1,4}$/.test(info.cloth)) more.cloth = info.cloth;      // (2026-12-28 a custom of a cloth: each part has its own look, ui/stage3d-cloth.js)
    else if (!a) { const p = coloursOf(id, n); if (p) more.parts = p; }      // (2026-12-25 its sole, belt, collar ... each in its colour; a piece with a picture of its own has them in it)
    // an eye card (the place Eyes): its own balls, each moved into the figure's socket (its picture on our own eyes came out black: another
    // layout); the figure's own eyes are hidden meanwhile
    if (more.cat === 'ea24b45e' && !ANIMAL.test(n)) { more.animalEyes = true; more.place = 'head'; }   // a face of the list (its own picture on a head shape): it takes the figure's head's place
    // an animal's part worn on a person: where on the person (head, tail, back) and, for a known head, the point that goes to our head or eyes
    // (a part whose place the list does not say goes by its name: feathers and wings on the back, tails at the tail, the rest on the head)
    const byName = /tail/.test(n) ? 'tail' : /feather|wing|scapular|primar|secondar/.test(n) ? 'back' : /head|horn|antler|ear|beak|tongue|teeth|eye|gill/.test(n) ? 'head' : '';
    if (ANIMAL.test(n) && !more.whole && (WORN_AT[more.cat] || (byName && more.cat !== 'ac82ad6b'))) {
      more.place = WORN_AT[more.cat] || byName;
      more.headSwap = more.cat === '343822c2';                // an animal's head: the person's own head goes
      more.animalEyes = more.cat === 'ea24b45e';              // an animal's eyes: each ball into the person's own eye socket (place)
      const sp = (/^(cr[a-z]_.+?_[mf])(?:_\d\d)?_/.exec(n) || [])[1], an = sp && doc.anchors && own(doc.anchors, sp) ? doc.anchors[sp] : null;
      if (an && Array.isArray(an.p) && an.p.length === 3 && an.p.every(Number.isFinite)) more.anchor = {k: an.k === 'eye' ? 'eye' : 'head', p: an.p.slice()};
    }
    // Save Garage has this very shape under another kit: its file (meshopt, its own material), with this card's slot, hides and colour
    return {src: srcOf(n, more, who), slot: more.slot === 'head' ? 'head' : x[3], layer: x[4] || '', hides: hides.map(h => h.slice()), tint: null,
      hair: x[3] === 'hair' || x[3] === 'beard', similar: false, more};
  }
  // a shape's file: Save Garage's when it has this very mesh (shapes[n][7]), else the list's own ('more:')
  function srcOf(n, more, who) {
    const x = doc.shapes[n], sg = x && x[7] && !more.parts && !more.cloth && window.Stage3D && window.Stage3D._sgMesh ? window.Stage3D._sgMesh(x[7], who) : null, tag = '#' + key(more);
    if (sg && sg.src && sg.src.web && sg.src.web.file) { more.sg = true; return {web: {file: sg.src.web.file + tag, bytes: 0}, hd: sg.src.hd && sg.src.hd.file ? {file: sg.src.hd.file + tag, bytes: 0} : null}; }
    return {web: {file: 'more:' + n + tag, bytes: 0}, hd: null};
  }
  function faceItem(info, who) {
    const shapeOf = name => (typeof name === 'string' && NAME.test(name) && own(doc.shapes, name) ? name : '');
    // the face's own head shape (hm), else the card's model itself (an animal's head, a base head with its own picture)
    const hm = shapeOf(info.hm) || shapeOf(info.model), e = info.eyes && typeof info.eyes === 'object' ? info.eyes : null, em = e ? shapeOf(e.model) : '';
    if (!hm && !em) return null;
    const pic = a => (typeof a === 'string' && MAP.test(a) && own(doc.tex, a) ? a : '');
    const mk = (n, a, extra) => ({n, a, cs: '', col: '', flat: false, est: false, gen: false, slot: doc.shapes[n][3], label: 'Faces & heads', metal: false, nails: '', deco: null, ...extra});
    const g = (more, slot) => ({src: srcOf(more.n, more, who), slot, layer: '', hides: [], tint: null, hair: false, similar: false, more});
    const beast = ANIMAL.test(hm || em || ''), sp = (/^(cr[a-z]_.+?_[mf])(?:_\d\d)?_/.exec(hm || em || '') || [])[1], an = beast && sp && doc.anchors && own(doc.anchors, sp) ? doc.anchors[sp] : null;
    const animal = beast ? {place: 'head', headSwap: true, anchor: an ? {k: an.k === 'eye' ? 'eye' : 'head', p: an.p.slice()} : null} : {};   // an animal's face on a person: as an animal's head
    // a face on the shared head shape (head_*_base_*): its eyes go ball by ball into the figure's own sockets (they were made for the face's own
    // head and sat too deep or too far out); on a head shape of its own they stay where that head has them
    const onBase = /_base_/.test(hm || info.model || '');
    const eyes = em ? g(mk(em, pic(e.a), {ef: Number.isFinite(Number(e.ef)) ? Math.max(-8, Math.min(8, Number(e.ef))) : 0, ...animal, headSwap: false, animalEyes: beast || onBase,
      ...(onBase && !beast ? {place: 'head'} : {})}), 'eyes') : null;
    if (!hm) return eyes;
    const head = g(mk(hm, pic(info.a), {...coat(info), ...animal, ...(beast ? {} : {slot: 'head'})}), 'head');      // (2026-12-24 the list calls the shared head shapes, the alien's and the demons' an accessory: Jason's own head stayed under them)
   // (an animal's fur: three colours over its map)
    head.more.eyes = eyes;
    return head;
  }
  // the figure's own head and eyes under a face of its own: hidden while one is worn (viewer3d's cull leaves out a mesh marked sgHidden)
  const HEAD_LAYER = 'c31870ed', HEAD_SKIN = /379efcef$/, HEAD_EYES = /89a1cf72$/;
  function faces(v) {
    if (!v || !v.base) return {head: false, eyes: false};
    const on = {head: false, eyes: false, whole: false};
    for (const s of v.slots.values()) if (s.more && !s.hidden && s.more.whole) on.whole = true;
    for (const s of v.slots.values()) if (s.more && !s.hidden && s.more.headSwap) on.head = on.eyes = on.animal = true;
    for (const s of v.slots.values()) if (s.more && !s.hidden && s.more.animalEyes) on.eyes = true;
    for (const s of v.slots.values()) if (s.more && !s.hidden) { if (s.more.slot === 'face' || s.more.slot === 'head') on.head = true;   /* (a face of the list on the shared head shape too) */ if (s.more.slot === 'face eyes') on.eyes = true; }
    const worn = new Set([...v.slots.values()].map(s => s.root));
    // 2026-12-24 (the alien: its belly came out of Jason's): a torso or legs of another body stand in the place of the own ones
    const other = cat => [...v.slots.values()].some(s => s.more && !s.hidden && s.more.cat === cat), gone = {b4d9d470: other('3817131d'), e0622b84: other('44925bfd')};
    const walk = o => {
      if (worn.has(o)) return;
      if (!on.whole && o.isMesh && !o.userData.s3dStandIn && o.userData.sgLayer in gone) {
        if (gone[o.userData.sgLayer]) { if (o.userData.sgHidden !== true) { o.userData.sgHidden = true; o.userData.s3dBodyHid = true; } }
        else if (o.userData.s3dBodyHid) { delete o.userData.sgHidden; delete o.userData.s3dBodyHid; }
      }
      if (o.isMesh && !o.userData.s3dStandIn) {                // a whole body or animal: every mesh of the figure's own (the stand-in has its own rule)
        if (on.whole) { if (o.userData.sgHidden !== true) { o.userData.sgHidden = true; o.userData.s3dWholeHid = true; } }
        else if (o.userData.s3dWholeHid) { delete o.userData.sgHidden; delete o.userData.s3dWholeHid; }
      }
      if (!on.whole && o.isMesh && o.userData.sgLayer === HEAD_LAYER) {
        const name = String([].concat(o.material || [])[0]?.name || '');
        if (!HEAD_SKIN.test(name) && !HEAD_EYES.test(name)) o.userData.sgHidden = on.head || undefined;   // (the mouth's inside, the teeth: they go with the head)
        if (HEAD_SKIN.test(name)) o.userData.sgHidden = on.head || undefined;
        if (HEAD_EYES.test(name)) o.userData.sgHidden = on.eyes || undefined;
      }
      for (const c of o.children) walk(c);
    };
    walk(v.base.root);
    // the figure's own hair file (hair, beard, brows, lashes) under a face of its own, an animal's head or a whole body: away too; the page
    // sends the hair it wants as pieces
    // an animal's head or a whole body: the hair pieces too (hair, beard, brows, lashes: ui/stage3d.js marks each slot's kind)
    const HAIRY = new Set(['hair', 'beard', 'brows', 'lashes', 'body hair']);
    for (const [k, x] of v.slots) {
      const off = k === 'base-hair' ? on.head || on.whole : (on.animal || on.whole) && HAIRY.has(x.kind) && !(x.more && (x.more.place || x.more.whole));
      if (k !== 'base-hair' && !HAIRY.has(x.kind) && !x.root.userData.s3dMoreOff) continue;
      if (off && x.root.visible !== false) { x.root.visible = false; x.root.userData.s3dMoreOff = true; }
      else if (!off && x.root.userData.s3dMoreOff) { x.root.visible = true; delete x.root.userData.s3dMoreOff; }
    }
    // the teeth of the list are made for the mouth of Lucia's or Jason's own head: behind the closed lips of another face they are not seen, and in some faces they
    // came out through the lips (2026-12-24, an old man with a sunken mouth). Another person's head has its own
    for (const x of v.slots.values()) if (x.more && x.more.slot === 'teeth') { const off = on.head || !!v.s3dTheirs; if (off || x.root.userData.s3dTeethOff) { x.root.visible = !off; x.root.userData.s3dTeethOff = off; } }
    // a mask over the mouth (Masks, Balaclavas & wraps): the beard under it goes (it came through the mask in strands)
    const masked = [...v.slots.values()].some(x => x.more && !x.hidden && (x.more.cat === '7505ef42' || x.more.cat === 'bf718b3a'));
    for (const [k, x] of v.slots) {
      const beardy = o => (o.isLineSegments2 || o.isMesh) && (x.kind === 'beard' || /^(beard|moustache|chops|goatee|stubble)/i.test(o.name || ''));
      x.root.traverse(o => {
        if (!beardy(o)) return;
        if (masked && o.visible !== false) { o.visible = false; o.userData.s3dMaskOff = true; }
        else if (!masked && o.userData.s3dMaskOff) { o.visible = true; delete o.userData.s3dMaskOff; }
      });
    }
    on.masked = masked;
    // a cap that tucks the hair in (its record hides region 111 of the head layer: shower caps, beanies, army caps): the hair under it goes
    // (the pony tail hung out below a shower cap); brows and lashes stay
    on.tucked = tuckHair(v);
    const hair = v.slots.get('base-hair');
    on.hair = !!(hair && hair.root.userData.s3dMoreOff);
    return on;
  }
  // an eye piece of the list (the place Eyes): its picture on the figure's own eyes, which sit right in this face; its own balls are made for
  // another face and are not drawn. Taken off: the eyes' own picture again
  function eyes(v) {
    if (!v || !v.base) return false;
    let pic = null;
    for (const s of v.slots.values()) {
      if (!s.more || s.more.slot !== 'eyes' || s.hidden || s.more.place) continue;
      s.root.traverse(o => { if (!o.isMesh) return; o.userData.sgHidden = true; o.visible = false; const m = [].concat(o.material || [])[0]; if (!pic && m && m.map) pic = m.map; });
    }
    const worn = new Set([...v.slots.values()].map(s => s.root));
    const walk = o => {
      if (worn.has(o)) return;
      if (o.isMesh) for (const m of [].concat(o.material || [])) {
        if (!m || !HEAD_EYES.test(String(m.name || ''))) continue;
        const ud = m.userData || (m.userData = {});
        if (pic) {
          if (!ud.s3dEyeOwn) ud.s3dEyeOwn = {map: m.map || null};
          // the picked iris over the figure's own eye (its white, its wet look): the same layout, the iris in the middle
          const own = ud.s3dEyeOwn.map, key = pic.uuid;
          if (ud.s3dEyeKey !== key) {
            const raw = pic.userData && pic.userData.s3dRaw || pic.image, t = pic.clone();
            if (!(raw && raw.raw)) { t.image = overWhite(raw, own && own.image); t.needsUpdate = true; }
            if (m.map && m.map !== own && m.map.userData && m.map.userData.s3dEyeMix) m.map.dispose();
            t.userData = {s3dEyeMix: true}; m.map = t; ud.s3dEyeKey = key; m.needsUpdate = true;
          }
        }
        else if (ud.s3dEyeOwn) { if (m.map && m.map.userData && m.map.userData.s3dEyeMix) m.map.dispose(); m.map = ud.s3dEyeOwn.map; delete ud.s3dEyeOwn; delete ud.s3dEyeKey; m.needsUpdate = true; }
      }
      for (const c of o.children) walk(c);
    };
    walk(v.base.root);
    return !!pic;
  }
  // a piece worn over other clothes (straps, holsters, armour, badges, buckles ...) lies on them, not inside: each point that has cloth of
  // another piece just outside it (along its own normal, within 4 cm) is moved out past that cloth by 3 mm. In the shapes' common rest space,
  // again at every look (the points as the file has them are kept). Answers {piece key: share of points moved}
  // 2026-12-24 (seen: a shirt in seven parts, its upper back 3 cm away from the rest, skin in the gaps): never a shirt, trousers, a dress, shoes (they lie over and
  // under one another by their masks), and the parts of a piece that touch each other are one part: they move by one step, not each by its own
  const SKIP_OVER = new Set(['hair', 'beard', 'brows', 'lashes', 'eyes', 'face', 'face eyes', 'head', 'teeth', 'body hair']), LIES_ITSELF = new Set(['top', 'bottom', 'full', 'feet']);
  // 2026-12-24 (seen on a guard of the people window: her cap over her eyes): the covers of the eyes, which every one of the game's people has, are a part of the face:
  // nothing lies over them. And what is worn on the head only moves when a real part of it is under something: a few points at the brow had pulled the whole cap 3 cm down
  const EYE_COVER = s => !!s.more && (s.more.cat === 'f87ba513' || /^eyecaps/.test(s.more.n || '')), ON_HEAD = new Set(['hat', 'mask', 'glasses']);
  function partsOf(meshes) {                       // the meshes in groups: two that share at least three points are one part
    const at = new Map(), up = meshes.map((_, i) => i), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, both = new Map();
    meshes.forEach((o, m) => {
      const R = o.userData.s3dRest, mine = new Set();
      for (let i = 0; i < R.length; i += 3) {
        const k = Math.round(R[i] * 2000) + ',' + Math.round(R[i + 1] * 2000) + ',' + Math.round(R[i + 2] * 2000);
        if (mine.has(k)) continue; mine.add(k);
        const l = at.get(k); if (!l) { at.set(k, [m]); continue; }
        for (const x of l) { const q = x * 4096 + m, n = (both.get(q) || 0) + 1; both.set(q, n); if (n === 3) up[root(m)] = root(x); }
        l.push(m);
      }
    });
    const out = new Map(); meshes.forEach((o, i) => { const g = root(i); if (!out.has(g)) out.set(g, []); out.get(g).push(o); });
    return [...out.values()];
  }
  // 2026-12-24 (seen on the people of the list: a duty belt under a polo shirt, a chain half in a T-shirt): what lies around the body is soft or a ring, one step for all
  // of it changes nothing. Each point goes out as the skin under it faces, as far as the cloth over it asks for (3 mm more), and takes its neighbours of 6 cm with it,
  // less and less: so nothing tears. Stiff things (a holster, a badge, a tank) keep moving as one
  const SOFT = new Set(['Belt gear', 'Necklaces', 'Ties & neckwear', 'Body chains', 'Suspenders', 'Shoulder holsters', 'Bag straps', 'Slings', 'Body armour', 'Tactical vests', 'Towels']);
  // ... and who lies over whom: a tie and a chain over the shirt (a jacket stays over them), the armour over those, its pouches and the belt over the armour, straps over all
  // that; the stiff things last. (An armour and its pouches each went out over the other, and half of the pouches were gone)
  const LAYER = {'Ties & neckwear': 1, Necklaces: 2, 'Body chains': 2, Suspenders: 3, 'Body armour': 4, 'Tactical vests': 5, 'Belt gear': 5, Slings: 6, 'Bag straps': 6, 'Shoulder holsters': 6, Towels: 7};
  const layerOf = s => LIES_ITSELF.has(s.kind) || (s.more && LIES_ITSELF.has(s.more.slot)) || s.kind === 'outer' ? 0 : s.more && s.more.label in LAYER ? LAYER[s.more.label] : s.kind === 'neck' ? 2 : 8;
  const under = (s2, s) => { const a = layerOf(s2), b = layerOf(s); return a ? a < b || (b === 8 && a === 8) : !(s2.kind === 'outer' && b <= 2); };
  function lay(THREE, v, meshes, grid, out, key) {
    const B = bodyOf(THREE, v, v.s3dRestOf); if (!B) return false;
    const {P, N: SN} = B, C = 0.02, REACH = 0.06, keyOf = (x, y, z) => x + ',' + y + ',' + z, need = new Map(), near = new Float64Array(6), hit = new Int32Array(6);
    const face = (x, y, z, o) => {                        // the way the skin under this point faces (away from the body's middle where none is near)
      const cx = Math.floor(x / CELL), cy = Math.floor(y / CELL), cz = Math.floor(z / CELL); let k = 0;
      for (let r = 1; r <= 4 && k < 4; r++) { k = 0;
        for (let a = cx - r; a <= cx + r; a++) for (let b = cy - r; b <= cy + r; b++) for (let c = cz - r; c <= cz + r; c++) { const l = B.grid.get(cellOf(a, b, c)); if (l) for (const j of l) { const d = (P[j * 3] - x) ** 2 + (P[j * 3 + 1] - y) ** 2 + (P[j * 3 + 2] - z) ** 2;
          if (k < 6) { near[k] = d; hit[k++] = j; } else { let m = 0; for (let e = 1; e < 6; e++) if (near[e] > near[m]) m = e; if (d < near[m]) { near[m] = d; hit[m] = j; } } } } }
      let nx = 0, ny = 0, nz = 0; for (let e = 0; e < k; e++) { const f = 1 / (Math.sqrt(near[e]) + 0.005), j = hit[e] * 3; nx += SN[j] * f; ny += SN[j + 1] * f; nz += SN[j + 2] * f; }
      let l = Math.hypot(nx, ny, nz); if (l < 1e-6) { nx = x; ny = 0; nz = z; l = Math.hypot(nx, nz) || 1; }
      o[0] = nx / l; o[1] = ny / l; o[2] = nz / l;
    };
    let all = 0, moved = 0; const o = [0, 0, 0], total = meshes.reduce((a, m) => a + m.userData.s3dRest.length / 3, 0), step = Math.max(1, Math.floor(total / 6000));
    for (const m of meshes) { const R = m.userData.s3dRest;
      for (let i = 0; i < R.length / 3; i += step) {
        const px = R[i * 3], py = R[i * 3 + 1], pz = R[i * 3 + 2]; all++; face(px, py, pz, o); let push = 0;
        const cx = Math.floor(px / C), cy = Math.floor(py / C), cz = Math.floor(pz / C);
        for (let x = cx - 2; x <= cx + 2; x++) for (let y = cy - 2; y <= cy + 2; y++) for (let z = cz - 2; z <= cz + 2; z++) { const q = grid.get(keyOf(x, y, z)); if (q) for (let j = 0; j < q.length; j += 3) {
          const dx = q[j] - px, dy = q[j + 1] - py, dz = q[j + 2] - pz, t = dx * o[0] + dy * o[1] + dz * o[2]; if (t <= 0 || t > 0.04) continue;
          if (Math.hypot(dx - t * o[0], dy - t * o[1], dz - t * o[2]) < 0.012 && t + 0.003 > push) push = t + 0.003; } }
        if (push > 0) { moved++; const kk = keyOf(Math.floor(px / REACH), Math.floor(py / REACH), Math.floor(pz / REACH)), l = need.get(kk); if (l) l.push(px, py, pz, push, o[0], o[1], o[2]); else need.set(kk, [px, py, pz, push, o[0], o[1], o[2]]); }
      } }
    for (const m of meshes) { const R = m.userData.s3dRest, F = new Float32Array(R), g = m.geometry;
      if (moved > all * 0.004) for (let i = 0; i < F.length; i += 3) {
        const x = R[i], y = R[i + 1], z = R[i + 2], cx = Math.floor(x / REACH), cy = Math.floor(y / REACH), cz = Math.floor(z / REACH); let most = 0, sx = 0, sy = 0, sz = 0;
        for (let a = cx - 1; a <= cx + 1; a++) for (let b = cy - 1; b <= cy + 1; b++) for (let c = cz - 1; c <= cz + 1; c++) { const l = need.get(keyOf(a, b, c)); if (l) for (let j = 0; j < l.length; j += 7) {
          const r2 = ((l[j] - x) ** 2 + (l[j + 1] - y) ** 2 + (l[j + 2] - z) ** 2) / (REACH * REACH); if (r2 >= 1) continue;
          const f = (1 - r2) ** 2 * l[j + 3]; if (f > most) most = f; sx += l[j + 4] * f; sy += l[j + 5] * f; sz += l[j + 6] * f; } }
        const l = Math.hypot(sx, sy, sz); if (most > 0 && l > 1e-9) { F[i] += sx / l * most; F[i + 1] += sy / l * most; F[i + 2] += sz / l * most; }
      }
      g.setAttribute('position', new THREE.BufferAttribute(F, 3)); g.computeBoundingBox(); g.computeBoundingSphere(); }
    out[key] = all ? Math.round(moved / all * 100) / 100 : 0;
    return true;
  }
  function over(THREE, v) {
    const out = {};
    if (!v || !v.base) return out;
    const mine = [...v.slots].filter(([, s]) => s.more && !s.hidden && !EYE_COVER(s) && !s.more.place && !s.more.whole && !s.more.nails && !SKIP_OVER.has(s.more.slot) && !SKIP_OVER.has(s.kind) && !LIES_ITSELF.has(s.more.slot) && !LIES_ITSELF.has(s.kind));
    if (!mine.length) return out;
    const C = 0.02, keyOf = (x, y, z) => x + ',' + y + ',' + z;
    for (const [k, s] of mine) {
      const grid = new Map();
      for (const [k2, s2] of v.slots) {
        if (k2 === k || s2.hidden || EYE_COVER(s2) || SKIP_OVER.has(s2.kind) || (s2.more && (s2.more.place || SKIP_OVER.has(s2.more.slot))) || !s2.bound || !under(s2, s)) continue;
        s2.root.traverse(o => {
          if (!o.isMesh || o.isLineSegments2 || !o.geometry || o.visible === false) return;
          const pos = o.userData.s3dRest ? null : o.geometry.getAttribute('position'), src = o.userData.s3dRest || null;
          const cnt = src ? src.length / 3 : pos.count, step = Math.max(1, Math.floor(cnt / 12000));
          for (let i = 0; i < cnt; i += step) {
            const x = src ? src[i * 3] : pos.getX(i), y = src ? src[i * 3 + 1] : pos.getY(i), z = src ? src[i * 3 + 2] : pos.getZ(i);
            const kk = keyOf(Math.floor(x / C), Math.floor(y / C), Math.floor(z / C));
            if (!grid.has(kk)) grid.set(kk, []);
            grid.get(kk).push(x, y, z);
          }
        });
      }
      let all = 0, moved = 0;
      const meshes = [];
      s.root.traverse(o => {
        if (!o.isMesh || o.isLineSegments2 || !o.geometry || !o.geometry.getAttribute('normal')) return;
        const pos = o.geometry.getAttribute('position');
        if (!o.userData.s3dRest) { const R = new Float32Array(pos.count * 3); for (let i = 0; i < pos.count; i++) { R[i * 3] = pos.getX(i); R[i * 3 + 1] = pos.getY(i); R[i * 3 + 2] = pos.getZ(i); } o.userData.s3dRest = R; }
        meshes.push(o);
      });
      if (SOFT.has(s.more.label) && lay(THREE, v, meshes, grid, out, k)) continue;
      for (const part of partsOf(meshes)) {
       let mx = 0, my = 0, mz = 0, mn = 0, points = 0;
       for (const o of part) {
        const pos = o.geometry.getAttribute('position'), nor = o.geometry.getAttribute('normal'), R = o.userData.s3dRest, need = new Float32Array(pos.count), NN = new Float32Array(pos.count * 3);
        for (let i = 0; i < pos.count; i++) {
          const px = R[i * 3], py = R[i * 3 + 1], pz = R[i * 3 + 2];
          let nx = nor.getX(i), ny = nor.getY(i), nz = nor.getZ(i); const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
          let push = 0;
          const cx = Math.floor(px / C), cy = Math.floor(py / C), cz = Math.floor(pz / C);
          for (let x = cx - 2; x <= cx + 2; x++) for (let y = cy - 2; y <= cy + 2; y++) for (let z = cz - 2; z <= cz + 2; z++) {
            const q = grid.get(keyOf(x, y, z)); if (!q) continue;
            for (let j = 0; j < q.length; j += 3) {
              const dx = q[j] - px, dy = q[j + 1] - py, dz = q[j + 2] - pz, along = dx * nx + dy * ny + dz * nz;
              if (along <= 0 || along > 0.04) continue;
              const side = Math.hypot(dx - along * nx, dy - along * ny, dz - along * nz);
              if (side < 0.012 && along + 0.003 > push) push = along + 0.003;
            }
          }
          all++;
          need[i] = push; NN[i * 3] = nx; NN[i * 3 + 1] = ny; NN[i * 3 + 2] = nz;
          if (push > 0) moved++;
        }
        points += pos.count;
        for (let i = 0; i < pos.count; i++) if (need[i] > 0) { mx += NN[i * 3] * need[i]; my += NN[i * 3 + 1] * need[i]; mz += NN[i * 3 + 2] * need[i]; mn++; }
       }
       // the whole part moved by one step, the mean of what its points under cloth need: point by point (or along each normal) it tore thin
       // pieces apart (a lanyard like torn cloth, a bow tie's ends pulled down)
       if (mn < points * 0.1 && (ON_HEAD.has(s.kind) || ON_HEAD.has(s.more.slot))) { mn = 0; mx = my = mz = 0; }
       if (mn) { mx /= mn; my /= mn; mz /= mn; }
       const len = Math.hypot(mx, my, mz), k = len > 0.03 ? 0.03 / len : 1;
       for (const o of part) {
        const g = o.geometry, F = new Float32Array(o.userData.s3dRest);
        if (mn) for (let i = 0; i < F.length; i += 3) { F[i] += mx * k; F[i + 1] += my * k; F[i + 2] += mz * k; }
        g.setAttribute('position', new THREE.BufferAttribute(F, 3));
        g.computeBoundingBox(); g.computeBoundingSphere();
       }
      }
      out[k] = all ? Math.round(moved / all * 100) / 100 : 0;
    }
    return out;
  }
  // a cap that tucks the hair in (its record hides region 111 of the head layer: shower caps, beanies, army caps): the hair under it goes
  // (the pony tail hung out below a shower cap); brows and lashes stay. Again after the figure's own fitting (it shows hair under hats again)
  function tuckHair(v) {
    const tuck = h => Array.isArray(h) && h[0] === HEAD_LAYER && typeof h[1] === 'string' && h[1].length >= 28 && ((parseInt(h[1][h[1].length - 28], 16) >> 2) & 1) === 1;
    // the slot's own rows, and for a piece of Save Garage's index the game's record of its model as our list has it (its index writes 0 there)
    const listed = k => { try { const i = window.NpcData && window.NpcData.shape && /^[0-9a-f]{8}$/.test(k) ? window.NpcData.shape(k, states.get(k) || undefined) : null, x = i && doc && own(doc.shapes, i.model) ? doc.shapes[i.model] : null; return x ? doc.hides[x[5]] || [] : []; } catch { return []; } };
    const tucked = [...v.slots].some(([k, x]) => !x.hidden && ((x.hides || []).some(tuck) || listed(k).some(tuck)));   /* (Save Garage's caps too) */
    for (const [k, x] of v.slots) {
      const hairy = o => (o.isLineSegments2 || o.isMesh) && (x.kind === 'hair' || ((k === 'base-hair' || !x.kind) && /^hair/i.test(o.name || '')));
      x.root.traverse(o => {                                // (by its material: the figure's own fitting sets the hair's visible again later)
        if (!hairy(o)) return;
        for (const m of [].concat(o.material || [])) {
          if (!m) continue;
          if (tucked && !m.userData.s3dTuckOff) { m.userData.s3dTuckOff = {was: m.visible}; m.visible = false; }
          else if (!tucked && m.userData.s3dTuckOff) { m.visible = m.userData.s3dTuckOff.was; delete m.userData.s3dTuckOff; }
        }
      });
    }
    return tucked;
  }
  // after the figure's own fitting (ui/stage3d.js, after fitNow): a whole body or a full animal: no grey stand-in over it; a full animal and its
  // parts (head, eyes, teeth, tail, as the page sends them) stand on the floor in the middle, and the camera takes in the whole animal once
  // when it comes. Answers {whole, animal}
  const FLOOR_Y = -1.02;
  function after(THREE, v) {
    const out = {whole: false, animal: false};
    if (!v || !v.base) return out;
    out.tucked = tuckHair(v);
    const wholes = [...v.slots.values()].filter(x => x.more && !x.hidden && x.more.whole);
    out.whole = wholes.length > 0;
    v.base.root.traverse(o => { if (o.isMesh && o.userData.s3dStandIn && out.whole) o.visible = false; });
    const beasts = [...v.slots.values()].filter(x => x.more && !x.hidden && ANIMAL.test(x.more.n));
    out.animal = wholes.some(x => ANIMAL.test(x.more.n));
    if (!out.animal) return out;
    for (const x of beasts) {
      const u = x.root.userData, f = u.s3dPlacedFrom;
      if (f && u.s3dHeld && f.parent) {                     // placed on the person before the full animal came: back into the animal's own space
        x.root.parent.remove(x.root); f.parent.add(x.root); x.root.position.copy(f.p); x.root.quaternion.copy(f.q); x.root.scale.copy(f.s);
        delete u.s3dHeld; delete u.s3dPlacedFrom;
      }
      if (!u.s3dHome) u.s3dHome = x.root.position.clone(); x.root.position.copy(u.s3dHome);
    }
    v.root.updateMatrixWorld(true);
    const box = new THREE.Box3();
    for (const x of beasts) box.union(new THREE.Box3().setFromObject(x.root, true));
    if (box.isEmpty()) return out;
    const c = box.getCenter(new THREE.Vector3()), shift = new THREE.Vector3(-c.x, FLOOR_Y - box.min.y, -c.z);
    for (const x of beasts) x.root.position.add(shift);
    box.translate(shift);
    const id = wholes.map(x => x.more.n).join('|');
    // the camera takes it in when it comes (ui/stage3d.js beastBox): its box, its own head's
    out.box = box; out.id = id;
    const head = beasts.find(x => x.more.cat === '343822c2' || /_head_/.test(x.more.n));
    if (head) { head.root.updateMatrixWorld(true); out.head = new THREE.Box3().setFromObject(head.root, true); }
    return out;
  }
  // WOUNDS (Damage pieces: gore_<l|r>_<hand|forearm|shoulder|calf|foot>_*, goreh_*): in the game the limb is gone. What hangs beyond the wound
  // is taken away from the figure and from every piece worn there, by the bones: the triangles whose three points move most with a bone at or
  // beyond the wound's bone. The head: the head with its hair, eyes, brows and beard. Again at every look; nothing worn: all back. Answers the
  // bones cut ['SKEL_L_Hand', ...]
  const WOUND = {hand: 'Hand', forearm: 'Forearm', shoulder: 'UpperArm', calf: 'Calf', foot: 'Foot'};
  function wounds(THREE, v) {
    if (!v || !v.base) return [];
    const roots = [];
    for (const s of v.slots.values()) {
      if (!s.more || s.hidden) continue;
      const m = /^gore_([lr])_(hand|forearm|shoulder|calf|foot)_/.exec(s.more.n);
      if (m) roots.push('SKEL_' + m[1].toUpperCase() + '_' + WOUND[m[2]]);
      else if (/^goreh_/.test(s.more.n)) roots.push('SKEL_Head');
    }
    const cut = new Set();
    for (const r of roots) { const b = v.base.bones.get(r); if (b) b.traverse(o => { if (o.isBone) cut.add(o.name); }); }
    const head = roots.includes('SKEL_Head'), gore = new Set([...v.slots.values()].filter(s => s.more && /^gore/.test(s.more.n)).map(s => s.root));
    const apply = o => {
      if (!o.isMesh || !o.geometry || o.isLineSegments2 || o.userData.s3dStandIn) return;
      const g = o.geometry, ud = o.userData;
      if (!g.index) return;
      if (!ud.s3dWoundAll) { if (!cut.size) return; ud.s3dWoundAll = (ud.sgIndex || g.index.array).slice(); }
      const all = ud.s3dWoundAll;
      // 2026-12-25 (the owner's torn grey suit): the drawn list is always a copy. It was the whole list itself, so the next cut under a tight dress
      // (stage3d-fit.js cull) was written into the whole list: the body, and the suit made from it, had holes from then on
      if (!cut.size || !o.isSkinnedMesh) { ud.sgIndex = all.slice(); g.setIndex(new THREE.BufferAttribute(all.slice(), 1)); delete ud.s3dWoundAll; return; }
      const si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight'), bones = o.skeleton.bones;
      if (!si || !sw) return;
      const gone = new Uint8Array(si.count);
      for (let i = 0; i < si.count; i++) { let k = 0; for (let c = 1; c < 4; c++) if (sw.getComponent(i, c) > sw.getComponent(i, k)) k = c; const b = bones[si.getComponent(i, k)]; gone[i] = b && cut.has(b.name) ? 1 : 0; }
      const keep = [];
      for (let t = 0; t < all.length; t += 3) if (!(gone[all[t]] && gone[all[t + 1]] && gone[all[t + 2]])) keep.push(all[t], all[t + 1], all[t + 2]);
      ud.sgIndex = new (all.constructor)(keep);
      g.setIndex(new THREE.BufferAttribute(ud.sgIndex.slice(), 1));
    };
    v.base.root.traverse(o => { let p = o; while (p) { if (gore.has(p)) return; p = p.parent; } apply(o); });
    for (const s of v.slots.values()) if (!gore.has(s.root)) s.root.traverse(apply);
    // the head: its hair too
    const HAIRY = new Set(['hair', 'beard', 'brows', 'lashes']);
    for (const [k, s] of v.slots) {
      if (k !== 'base-hair' && !HAIRY.has(s.kind)) continue;
      if (head && s.root.visible !== false) { s.root.visible = false; s.root.userData.s3dWoundOff = true; }
      else if (!head && s.root.userData.s3dWoundOff) { s.root.visible = true; delete s.root.userData.s3dWoundOff; }
    }
    return [...cut];
  }
  function key(more) { return more ? [more.n, more.a, more.cs || '', more.col || '', ...(more.print ? [printOf(more.print)] : []), ...(more.parts ? ['parts', more.parts] : []), ...(more.cloth ? ['cloth', more.cloth] : [])].join('.') : ''; }

  // ---- the colour pictures: a plain one as it is; the basis one (red, green and blue at half strength: each colour's share) coloured here
  const pics = new Map(), PICS_MAX = 24;           // url key -> Promise<ImageBitmap | canvas>
  const queue = [];
  let running = 0;
  function pump() {
    while (running < 2 && queue.length) {
      const job = queue.pop();                     // the newest first
      running++;
      fetch(API + 'tex/' + job.a + '/' + job.k, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'})
        .then(r => { if (!r.ok) throw new Error('tex ' + r.status); return r.blob(); })
        .then(b => createImageBitmap(b, RAW)).then(job.resolve, job.reject).finally(() => { running--; pump(); });
    }
  }
  function source(a, k) {
    const id = a + '/' + k;
    if (pics.has(id)) { const p = pics.get(id); pics.delete(id); pics.set(id, p); return p; }
    const p = new Promise((resolve, reject) => { queue.push({a, k, resolve, reject}); pump(); });
    pics.set(id, p);
    p.catch(() => pics.delete(id));
    while (pics.size > PICS_MAX) pics.delete(pics.keys().next().value);
    return p;
  }
  const rgb = h => [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  // 2026-12-24 round 3: the pictures' fourth channel is often not see-through (0 on the white of an eye, other things on cloth): read without
  // multiplying the colour by it (a 2D canvas and a plain createImageBitmap do, and the colour under alpha 0 was gone: black eyes)
  const RAW = {premultiplyAlpha: 'none', colorSpaceConversion: 'none'};
  let glRead = null;
  function rawPixels(img) {
    try {
      if (!glRead) { const c = document.createElement('canvas'); c.width = c.height = 1; glRead = c.getContext('webgl', {premultipliedAlpha: false, preserveDrawingBuffer: false}); }
      const gl = glRead; if (!gl) return null;
      const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      const w = img.width, h = img.height, out = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, out);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb); gl.deleteTexture(t);
      return {data: out, width: w, height: h};
    } catch { return null; }
  }
  // a picture that is cut out (feathers, lace, fur): under its see-through parts it is stored nearly white, and made smaller that white mixes into
  // the edges (a macaw's tail came out pale). Those parts take the colour of what lies next to them; how much is seen stays as it is
  const full = new WeakMap();
  function bleed(img) {
    if (!img || full.has(img)) return img ? full.get(img) : img;
    const px = img.raw ? img : rawPixels(img); let out = img;
    if (px) {
      const {width: w, height: h} = px, d = px.data, SEEN = 76, up = []; let gone = 0;
      for (let i = 3; i < d.length; i += 4) if (d[i] < SEEN) gone++;
      if (gone > d.length / 400 && gone < d.length / 4) {
        let W = Math.max(1, w >> 1), H = Math.max(1, h >> 1), a = new Float32Array(W * H * 4);
        for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) if (d[i + 3] >= SEEN) { const k = (Math.min(H - 1, y >> 1) * W + Math.min(W - 1, x >> 1)) * 4; a[k] += d[i]; a[k + 1] += d[i + 1]; a[k + 2] += d[i + 2]; a[k + 3]++; }
        up.push({W, H, a});
        while (W > 1 || H > 1) {
          const W2 = Math.max(1, W >> 1), H2 = Math.max(1, H >> 1), b = new Float32Array(W2 * H2 * 4);
          for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) { const k = (Math.min(H2 - 1, y >> 1) * W2 + Math.min(W2 - 1, x >> 1)) * 4; b[k] += a[i]; b[k + 1] += a[i + 1]; b[k + 2] += a[i + 2]; b[k + 3] += a[i + 3]; }
          W = W2; H = H2; a = b; up.push({W, H, a});
        }
        for (let l = up.length - 1; l >= 0; l--) {
          const t = up[l], p = up[l + 1];
          for (let y = 0, i = 0; y < t.H; y++) for (let x = 0; x < t.W; x++, i += 4) {
            if (t.a[i + 3] > 0) { const n = t.a[i + 3]; t.a[i] /= n; t.a[i + 1] /= n; t.a[i + 2] /= n; }
            else if (p) { const k = (Math.min(p.H - 1, y >> 1) * p.W + Math.min(p.W - 1, x >> 1)) * 4; t.a[i] = p.a[k]; t.a[i + 1] = p.a[k + 1]; t.a[i + 2] = p.a[k + 2]; }
          }
        }
        const e = new Uint8Array(d), t = up[0];
        for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) if (d[i + 3] < SEEN) { const k = (Math.min(t.H - 1, y >> 1) * t.W + Math.min(t.W - 1, x >> 1)) * 4; e[i] = t.a[k]; e[i + 1] = t.a[k + 1]; e[i + 2] = t.a[k + 2]; }
        out = {data: e, width: w, height: h, raw: true};
      }
    }
    full.set(img, out); return out;
  }
  // 2026-12-25 (the owner: Fishnet Tights (Black) 5d61ba5b showed white threads and dark holes): some see-through pieces' pictures are no colour at
  // all but the cut itself, white thread on black, with no see-through channel (e8a4acd014ab43a0: its fourth channel 255 everywhere). Such a
  // picture (opaque, grey, both dark and bright parts) becomes how much is seen (its lightness), in the piece's own colour (else a near black):
  // dark threads, the skin seen through the holes. The list's other tights, stockings and mesh pictures carry their own see-through channel
  const MASK = {opaque: 250, grey: 12, dark: 0.15, bright: 0.05, ink: [22, 22, 24]}, masks = new WeakMap();
  function maskOf(img, col) {
    if (!img) return null;
    const id = col || '';
    if (masks.has(img) && masks.get(img).has(id)) return masks.get(img).get(id);
    const px = img.raw ? img : rawPixels(img); let out = null;
    if (px) {
      const d = px.data, n = d.length / 4; let lo = 0, hi = 0, sat = 0, ok = true;
      for (let i = 0; i < d.length; i += 4) { if (d[i + 3] < MASK.opaque) { ok = false; break; } const l = (d[i] + d[i + 1] + d[i + 2]) / 3; if (l < 40) lo++; else if (l > 200) hi++; sat += Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]); }
      if (ok && sat / n <= MASK.grey && lo >= n * MASK.dark && hi >= n * MASK.bright) {
        const c = col && HEX6.test(col) ? rgb(col) : MASK.ink, e = new Uint8Array(d.length);
        for (let i = 0; i < d.length; i += 4) { e[i] = c[0]; e[i + 1] = c[1]; e[i + 2] = c[2]; e[i + 3] = Math.round((d[i] + d[i + 1] + d[i + 2]) / 3); }
        out = {data: e, width: px.width, height: px.height, raw: true};
      }
    }
    if (!masks.has(img)) masks.set(img, new Map());
    masks.get(img).set(id, out);
    return out;
  }
  function coloured(img, cs) {
    const px = rawPixels(img);
    if (px) { paint(px.data, cs); px.raw = true; return px; }      // {data, width, height}: a THREE.DataTexture is made of it (dress)
    const c = document.createElement('canvas');
    c.width = img.width; c.height = img.height;
    const g = c.getContext('2d', {willReadFrequently: true});
    g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height);
    paint(d.data, cs);
    g.putImageData(d, 0, 0);
    return c;
  }
  // the basis picture's red, green and blue are each colour's share at half strength (BASIS of engine/moreshapes.py): the piece in its colours
  // is the sum of the three colours by their shares (checked against the host's own coloured pictures: 3.3 of 255 apart on average)
  function paint(p, cs) {
    const [c0, c1 = c0, c2 = c1] = cs.split(',').map(rgb);
    for (let i = 0; i < p.length; i += 4) {
      const r = p[i] / 128, gg = p[i + 1] / 128, b = p[i + 2] / 128;
      p[i] = Math.min(255, r * c0[0] + gg * c1[0] + b * c2[0]);            // (a plain byte array starts again at 0 above 255: white fur came out blue)
      p[i + 1] = Math.min(255, r * c0[1] + gg * c1[1] + b * c2[1]);
      p[i + 2] = Math.min(255, r * c0[2] + gg * c1[2] + b * c2[2]);
    }
    return p;
  }
  const painted = new Map();                       // a + cs -> canvas (the same colours of one picture are coloured once)
  async function picture(more) {
    if (!more.a) return null;
    const mode = (doc.tex[more.a] & 2) && more.cs ? 'b' : (doc.tex[more.a] & 1) ? 'p' : '';
    if (!mode) return null;
    const img = await source(more.a, mode);
    if (mode === 'p') return img;
    const id = more.a + '/' + more.cs;
    if (painted.has(id)) return painted.get(id);
    const c = coloured(img, more.cs);
    painted.set(id, c);
    while (painted.size > 12) painted.delete(painted.keys().next().value);
    return c;
  }
  // a natural tone for a piece whose colour the game's shader makes (as the list's pictures show them)
  const TONES = [[/boot|shoe/i, 0x4a3a30], [/pants|short|skirt|legging/i, 0x4c5462], [/armou?r|vest|holster|belt|bag|backpack|suspender|sling|buckle|rope|gear/i, 0x4b4e48],
    [/helmet|mask|balaclava|goggle|shade|glass|headphone|wrap/i, 0x3a3c42], [/hat|cap|bandana/i, 0x6b5a48], [/jacket|coat|hoodie|sweat/i, 0x55524d],
    [/glove|strap|tie|neck/i, 0x3d3a37], [/sock|underwear|bra|swim|towel/i, 0xb9b2a8], [/animal|feather|fur|tail|antler|horn/i, 0x8b7766]];
  const tone = place => (TONES.find(([w]) => w.test(place || '')) || [0, 0x968f86])[1], PLAIN_SKIN = 0xb07f66, METAL = 0xd8cdb4;

  // a piece whose list entry names no colour: the picture its own file names beside it (engine/moreshapes.py own), once per picture
  const owns = new Map();
  function ownPicture(n, pic) {
    const id = n + '/' + pic;
    if (!owns.has(id)) {
      const p = fetch(API + 'own/' + id, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'})
        .then(r => { if (!r.ok) throw new Error('own ' + r.status); return r.blob(); }).then(b => createImageBitmap(b, RAW));
      owns.set(id, p); p.catch(() => owns.delete(id));
      while (owns.size > 16) owns.delete(owns.keys().next().value);
    }
    return owns.get(id);
  }
  function overWhite(img, under) {
    try {
      const c = document.createElement('canvas'); c.width = img.width || 512; c.height = img.height || 512;
      const g = c.getContext('2d');
      if (under) g.drawImage(under, 0, 0, c.width, c.height); else { g.fillStyle = '#ece6dc'; g.fillRect(0, 0, c.width, c.height); }
      g.drawImage(img, 0, 0, c.width, c.height);
      return c;
    } catch { return img; }
  }
  // the relief of a piece, its folds and seams (engine/moreshapes.py relief): two directions, the second pointing down; the third is made here.
  // image/webp: the small form, the two directions side by side in grey; image/png: a host's plain picture, red and green
  const reliefs = new Map();
  function relief(n, pic) {
    if (!reliefs.has(pic)) {
      const p = fetch(API + 'relief/' + n + '/' + pic, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'})
        .then(r => { if (!r.ok) throw new Error('relief ' + r.status); return r.blob(); })
        .then(async b => {
          const px = rawPixels(await createImageBitmap(b, RAW)); if (!px) throw new Error('relief');
          const two = /webp/.test(b.type), w = two ? px.width >> 1 : px.width, h = px.height, s = px.data, out = new Uint8Array(w * h * 4);
          for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
            const i = (y * px.width + x) * 4, o = (y * w + x) * 4, u = s[i], v = 255 - (two ? s[i + w * 4] : s[i + 1]), a = u / 127.5 - 1, c = v / 127.5 - 1;
            out[o] = u; out[o + 1] = v; out[o + 2] = 127.5 + 127.5 * Math.sqrt(Math.max(0, 1 - a * a - c * c)); out[o + 3] = 255;
          }
          return {data: out, width: w, height: h};
        });
      reliefs.set(pic, p); p.catch(() => reliefs.delete(pic));
      while (reliefs.size > 24) reliefs.delete(reliefs.keys().next().value);
    }
    return reliefs.get(pic);
  }
  // the skin colour of a face picture: the plain skin beside the face (most face pictures have it at the same place), else the cheek; the body
  // takes it under a face of its own (ui/stage3d.js: Match body to face), so there is no seam at the neck
  function skinOf(img) {
    try {
      const c = document.createElement('canvas'); c.width = c.height = 64;
      const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(img, 0, 0, 64, 64);
      const read = (x, y, w, h) => { const d = g.getImageData(x, y, w, h).data; return [0, 1, 2, 3].map(k => { const v = []; for (let i = k; i < d.length; i += 4) v.push(d[i]); v.sort((a, b) => a - b); return v[v.length >> 1]; }); };
      let skin = read(1, 3, 7, 38);
      const cheek = read(22, 28, 5, 5), light = q => q[0] * 0.3 + q[1] * 0.59 + q[2] * 0.11;
      if (light(cheek) - light(skin) > 22) skin = cheek;
      return skin[3] < 250 ? '' : '#' + skin.slice(0, 3).map(n => n.toString(16).padStart(2, '0')).join('');
    } catch { return ''; }
  }
  function faceTone(v) {
    for (const s of (v && v.slots ? v.slots.values() : [])) if (s.more && !s.hidden && (s.more.slot === 'face' || s.more.slot === 'head') && !s.more.headSwap && s.more.tone) return s.more.tone;
    return '';
  }
  function steady(m, img) {
    const w = (img && img.width) || 512, h = (img && img.height) || 512;
    m.onBeforeCompile = sh => {
      sh.fragmentShader = sh.fragmentShader.replace('#include <alphatest_fragment>', `#ifdef USE_MAP
  { vec2 s3dT = vMapUv * vec2(${w.toFixed(1)}, ${h.toFixed(1)}), s3dX = dFdx(s3dT), s3dY = dFdy(s3dT);
    float s3dL = max(0.0, 0.5 * log2(max(dot(s3dX, s3dX), dot(s3dY, s3dY)) + 1e-8)); diffuseColor.a *= 1.0 + s3dL * 0.16; }
#endif
#include <alphatest_fragment>`);
    };
    m.customProgramCacheKey = () => 's3d-cut-' + w + 'x' + h;
  }
  async function dress(THREE, obj, more, signal) {
    let img = null;
    try { img = await picture(more); } catch { img = null; }
    if (img && (more.slot === 'face' || more.slot === 'head') && !more.headSwap) more.tone = skinOf(img);
    // (2026-12-25 one hat of 153 pieces without a picture of their own: the black fur hat's file has the blue one's picture; its colour is known, black)
    if (!img && !more.gen && !more.cloth && !(more.col && /^hatbucket_fr1_007_/.test(more.n))) {      // the file's own colour picture goes before a plain colour: the card's picture shows it
      let pic = '';
      obj.traverse(o => { if (!pic && o.isMesh) for (const m of [].concat(o.material || [])) if (m && m.userData && /^[0-9a-f]{16}$/.test(String(m.userData.own || ''))) pic = m.userData.own; });
      if (pic) { try { img = await ownPicture(more.n, pic); } catch { img = null; } }
    }
    const folds = new Map();
    if (!more.gen && !more.sg) {
      const names = new Set(); obj.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) { const w = String((m && m.userData && m.userData.relief) || ''); if (/^[0-9a-f]{16}$/.test(w)) names.add(w); } });
      await Promise.all([...names].map(w => relief(more.n, w).then(x => folds.set(w, x), () => { /* drawn without it */ })));
    }
    if (signal && signal.aborted) return false;
    const meshes = [];
    obj.traverse(o => { if (o.isMesh && !o.isLineSegments2) meshes.push(o); });
    for (const o of meshes) {
      const list = [].concat(o.material || []).map(m0 => {
        const shader = String((m0.userData && m0.userData.shader_name) || '');
        const m = new THREE.MeshPhysicalMaterial({roughness: /eye/.test(shader) ? 0.25 : 0.82, metalness: 0, side: THREE.DoubleSide});
        m.name = m0.name;
        m.toneMapped = false;                             // its colours as they are: the film look of the stage made strong ones pale (measured against 224 card pictures: 5.1 away with it, 3.4 without)
        m.userData = Object.assign({}, m0.userData, {s3dMore: true});
        // the fourth channel: OPAQUE in the file: it is something else than cover, ignored. Cut-outs and strands (also what the file calls BLEND:
        // clear lenses, lace): cut at 0.3, drawn solid. Tights alone are really sheer
        const skin = /skin|_head$/.test(shader), cut = m0.alphaTest > 0 || !!m0.transparent || /hair|lash|brow|fur|feather/.test(shader), sheer = /^basebottomstights/.test(more.n);
        if (skin) m.roughness = 0.72;
        if (more.gen) {                                   // generated strands: their own colours, only lit here
          m.color.copy(m0.color); m.vertexColors = m0.vertexColors; m.map = m0.map || null; m.roughness = 0.78;
          if (more.col) m.color.set('#' + more.col);
          // drawn hair as on the cards: a deep matte tone (its base colour under our studio light came out a light wet ginger); the dark cap under
          // the strands a little darker still, so no scalp shows between them
          m.color.multiplyScalar(/_cap$/.test(shader) ? 0.45 : 0.62); m.sheen = 0.4; m.sheenRoughness = 0.6; m.sheenColor.copy(m.color);
          m.userData.s3dGen = {rgb: [m.color.r, m.color.g, m.color.b], cap: /_cap$/.test(shader), of: more.col ? 1 : 0};      // (what dye() goes back to)
        } else if (img) {
          // an eye's picture is the iris alone, the white of the eye see-through (the game lays it over its own white): drawn over a white here,
          // else the white came out black (the black sockets)
          const mask = (cut || sheer) && !/eye/.test(shader) ? maskOf(img, more.col) : null;   // (2026-12-25 a picture that is only the cut: maskOf)
          const pic = mask || (cut && !sheer ? bleed(img) : img);
          const t = pic.raw ? new THREE.DataTexture(pic.data, pic.width, pic.height, THREE.RGBAFormat) : new THREE.Texture(pic);
          if (pic.raw) { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; }
          t.premultiplyAlpha = false;
          t.userData.s3dRaw = img;
          t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true;
          m.map = t;
          if (sheer || mask) { m.transparent = true; m.alphaTest = 0.04; m.userData.s3dSheer = true; }   // (a net from afar darkens the skin a little, as its threads do; cut at 0.3 they came and went)
          else if (cut) { m.alphaTest = 0.3; steady(m, img); }
        } else if (more.sg && m0.map && !more.col) {               // a Save Garage file without a colour of the card: its own picture
          m.map = m0.map; if (m0.normalMap) m.normalMap = m0.normalMap;
        } else {
          m.color.set(more.col ? '#' + more.col : more.metal ? METAL : skin ? PLAIN_SKIN : tone(more.label));
          if (more.metal) Object.assign(m, {roughness: 0.32, metalness: 0.45});
        }
        if (more.nails) Object.assign(m, {roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.08});   // nails: a polished shine
        const fold = !/eye/.test(shader) && !cut && folds.get(String(m0.userData && m0.userData.relief || ''));
        if (fold) {
          const t = new THREE.DataTexture(fold.data, fold.width, fold.height, THREE.RGBAFormat);
          t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4;
          t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true;
          m.normalMap = t;
        }
        if (/^cs_ghost_/.test(more.n)) { Object.assign(m, {transparent: false, alphaTest: 0}); m.emissive.set(0x17333f); }   // the ghosts: pale and solid
        if (m.color && m.userData) m.userData.sgBase = m.color.clone();
        if (more.sg && m0.normalMap && !m.normalMap) { m.normalMap = m0.normalMap; m.normalScale = m0.normalScale; }   // (Save Garage's own surface detail)
        if (m0.map && m0.map !== m.map && m0.map !== m.normalMap) m0.map.dispose();
        m0.dispose();
        return m;
      });
      o.material = Array.isArray(o.material) ? list : list[0];
      if (list.some(m => m.userData.s3dSheer)) o.renderOrder = -1;   // 2026-12-25 sheer tights lie under everything: drawn before the see-through parts of a shoe (the clear upper of 92d3d2bd showed the net on top of it)
      o.userData.sgOwn = true;
      // these files carry no regions (Save Garage's COLOR_1; their _COLOR0 is another colour, checked on the jeans both have): the viewer's
      // layer rule leaves the piece whole, and its own hides still take away the body's skin under it
      const g = o.geometry;
      if (g && g.getAttribute('_color0') && !more.parts && !more.cloth) g.deleteAttribute('_color0');
      if (g && more.ef && g.getAttribute('position')) { g.translate(0, 0, more.ef / 1000); }   // a face's eyes: moved forward as its list says (mm)
    }
    if (more.parts) { try { window.Stage3DParts.paint(THREE, obj, more.parts); } catch (e) { try { console.warn('3D parts:', e); } catch { /* no console */ } } for (const o of meshes) o.geometry?.deleteAttribute?.('_color0'); }      // (the marks of the parts have done their work)
    if (more.cloth) { try { await clothIn; await window.Stage3DCloth.lay(THREE, obj, more.cloth); } catch (e) { try { console.warn('3D cloth:', e); } catch { /* no console */ } } for (const o of meshes) o.geometry?.deleteAttribute?.('_color0'); }
    if (more.print) { try { await window.Stage3DPrints.lay(THREE, obj, more.print); } catch (e) { try { console.warn('3D print:', e); } catch { /* no console */ } } }      // (its print on the cloth: a print that can't be drawn never keeps a piece away)
    return !(signal && signal.aborted);
  }

  // an animal's skinned part as a plain shape in its rest place (its skeleton is the animal's, not ours)
  function rigid(THREE, obj, only) {
    const list = only || [];
    if (!only) obj.traverse(o => { if (o.isSkinnedMesh) list.push(o); });
    for (const o of list) {
      const m = new THREE.Mesh(o.geometry, o.material);
      m.name = o.name; m.userData = o.userData; m.castShadow = o.castShadow; m.receiveShadow = o.receiveShadow; m.frustumCulled = false;
      o.updateWorldMatrix(true, false);
      obj.updateWorldMatrix(true, false);
      m.applyMatrix4(obj.matrixWorld.clone().invert().multiply(o.matrixWorld));   // (at rest a skinned shape is drawn where its node is)
      o.parent.remove(o); obj.add(m);
    }
    return list.length;
  }
  // the person's head as drawn (a face of the list, or the figure's own head skin) in the body's own space, or null
  function headBox(THREE, v) {
    const box = new THREE.Box3(), add = o => { if (!o.isMesh || !o.geometry) return; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox.clone()); };
    for (const s of v.slots.values()) if (s.more && !s.hidden && (s.more.slot === 'face' || s.more.slot === 'head') && !s.more.whole) s.root.traverse(add);
    if (box.isEmpty()) {
      const worn = new Set([...v.slots.values()].map(s => s.root));
      const walk = o => { if (worn.has(o)) return; if (o.isMesh && o.userData.sgLayer === HEAD_LAYER && HEAD_SKIN.test(String([].concat(o.material || [])[0]?.name || ''))) add(o); for (const c of o.children) walk(c); };
      walk(v.base.root);
    }
    return box.isEmpty() || box.max.y - box.min.y > 0.5 ? null : box;
  }
  function eyeBox(THREE, v) {
    const box = new THREE.Box3(), worn = new Set([...v.slots.values()].map(s => s.root));
    const add = o => { if (!o.isMesh || !o.geometry) return; if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox.clone()); };
    for (const s of v.slots.values()) if (s.more && !s.hidden && s.more.slot === 'face eyes') s.root.traverse(add);
    if (box.isEmpty()) { const walk = o => { if (worn.has(o)) return; if (o.isMesh && HEAD_EYES.test(String([].concat(o.material || [])[0]?.name || ''))) add(o); for (const c of o.children) walk(c); }; walk(v.base.root); }
    return box.isEmpty() || box.max.x - box.min.x > 0.15 ? null : box;
  }
  // each ball of an animal's eye pair into the person's own socket: the points of each side moved and scaled onto that side's own eye ball
  // (the figure's own eyes are hidden meanwhile: faces). true when both sides were found
  function fitEyes(THREE, v, root, back) {
    const own = [];
    const worn = new Set([...v.slots.values()].map(s => s.root));
    const walk = o => { if (worn.has(o)) return; if (o.isMesh && HEAD_EYES.test(String([].concat(o.material || [])[0]?.name || ''))) own.push(o); for (const c of o.children) walk(c); };
    walk(v.base.root);
    const side = pts => { const out = [[], []]; for (const p of pts) out[p.x >= 0 ? 0 : 1].push(p); return out.map(l => { if (!l.length) return null; const b = new THREE.Box3().setFromPoints(l); return {c: b.getCenter(new THREE.Vector3()), r: Math.max(1e-4, (b.max.x - b.min.x + b.max.y - b.min.y) / 4)}; }); };
    const ownPts = [];
    for (const o of own) { const pos = o.geometry.getAttribute('position'); for (let i = 0; i < pos.count; i++) ownPts.push(new THREE.Vector3().fromBufferAttribute(pos, i)); }
    const ours = side(ownPts);
    if (!ours[0] || !ours[1]) return false;
    const meshes = [];
    root.traverse(o => { if (o.isMesh && o.geometry && o.geometry.getAttribute('position')) meshes.push(o); });
    const mPts = [];
    for (const o of meshes) { const rel = back.clone().multiply(o.matrixWorld), pos = o.geometry.getAttribute('position'); for (let i = 0; i < pos.count; i++) mPts.push(new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(rel)); }
    const theirs = side(mPts);
    if (!theirs[0] || !theirs[1]) return false;
    for (const o of meshes) {
      const rel = back.clone().multiply(o.matrixWorld), inv = rel.clone().invert(), pos = o.geometry.getAttribute('position'), F = new Float32Array(pos.count * 3), p = new THREE.Vector3();
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i).applyMatrix4(rel);
        const k = p.x >= 0 ? 0 : 1, a = theirs[k], b = ours[k];
        p.sub(a.c).multiplyScalar(b.r / a.r * 1.01).add(b.c).applyMatrix4(inv);
        F[i * 3] = p.x; F[i * 3 + 1] = p.y; F[i * 3 + 2] = p.z;
      }
      o.geometry.setAttribute('position', new THREE.BufferAttribute(F, 3));
      o.geometry.computeBoundingBox(); o.geometry.computeBoundingSphere();
    }
    return true;
  }
  const HUMAN_HEAD = [[-0.09, 0.42, -0.08], [0.09, 0.71, 0.13]], FLOOR = -1.02;
  // an animal's part worn on a person (more.place): moved so that its head point sits at our head (a known head: its eyes at our eyes), its
  // tail at our lower back, a back piece between the shoulders; then tied to our head, pelvis or upper spine bone, so it moves with them.
  // restOf(bone): that bone's place in the rest pose (ui/stage3d.js restWorld). Answers the bone's name or ''
  function place(THREE, v, k, restOf) {
    const s = v && v.base && v.slots.get(k), more = s && s.more;
    if (!more || !more.place || s.root.userData.s3dHeld) return '';
    if ([...v.slots.values()].some(x => x.more && !x.hidden && x.more.whole && ANIMAL.test(x.more.n))) return '';   // with a full animal: its parts stay on it (after)
    if (!s.root.userData.s3dPlacedFrom) s.root.userData.s3dPlacedFrom = {parent: s.root.parent, p: s.root.position.clone(), q: s.root.quaternion.clone(), s: s.root.scale.clone()};
    const root = s.root, hb = headBox(THREE, v) || new THREE.Box3(new THREE.Vector3(...HUMAN_HEAD[0]), new THREE.Vector3(...HUMAN_HEAD[1]));
    const size = hb.getSize(new THREE.Vector3()), tall = hb.max.y - FLOOR;
    // our eyes: the middle of the figure's own eye balls (the head skin reaches down the neck, its box sat 6 cm too low); the head's middle
    // from there as on a standard head (4 cm lower, 7 cm further back)
    const eb = eyeBox(THREE, v), eye = eb ? eb.getCenter(new THREE.Vector3()).setX(0) : new THREE.Vector3(0, hb.min.y + size.y * 0.64, hb.max.z - 0.035);
    const spots = {head: new THREE.Vector3(0, eye.y - 0.041, eye.z - 0.07), eye,
      tail: new THREE.Vector3(0, FLOOR + tall * 0.5, -0.12), back: new THREE.Vector3(0, FLOOR + tall * 0.72, -0.12)};
    root.updateMatrixWorld(true);
    const parent = root.parent, back = parent ? parent.matrixWorld.clone().invert() : new THREE.Matrix4();
    const animalHead = [...v.slots.values()].some(x => x.more && !x.hidden && x.more.headSwap);
    if (more.place === 'wrist') {                            // the watch onto the back of the left wrist, as the game does
      const hand = v.base.bones.get('SKEL_L_Hand'), elbow = v.base.bones.get('SKEL_L_Forearm');
      if (!hand || !elbow || typeof restOf !== 'function') return '';
      const wrist = new THREE.Vector3().setFromMatrixPosition(restOf(hand)).applyMatrix4(back), el = new THREE.Vector3().setFromMatrixPosition(restOf(elbow)).applyMatrix4(back);
      const arm = wrist.clone().sub(el).normalize(), out = new THREE.Vector3(0.7, 0.7, 0), face = out.addScaledVector(arm, -out.dot(arm)).normalize();
      root.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(arm, face.clone().cross(arm), face));
      root.position.copy(wrist).addScaledVector(arm, -0.02).sub(new THREE.Vector3(0, -1, 0).applyQuaternion(root.quaternion));
      return tie(THREE, v, root, 'wrist', restOf);
    }
    if (more.animalEyes && !animalHead && fitEyes(THREE, v, root, back)) return tie(THREE, v, root, 'head', restOf);
    const mine = new THREE.Box3().setFromObject(root, true).applyMatrix4(back);
    if (mine.isEmpty()) return '';
    const c = mine.getCenter(new THREE.Vector3());
    const from = more.place === 'tail' ? new THREE.Vector3(0, c.y, mine.max.z) : more.place === 'back' ? c.clone()
      : more.anchor ? new THREE.Vector3(...more.anchor.p) : c.clone().setX(0);
    const to = more.anchor && more.anchor.k === 'eye' && more.place === 'head' ? spots.eye : spots[more.place];
    // horns and antlers of a big animal on a person: at most about twice a head's width (a cow's horns stood far out beside the head)
    const wide = mine.max.x - mine.min.x, most = more.place === 'head' && !more.headSwap ? 0.42 : Infinity, sk = wide > most ? most / wide : 1;
    if (sk < 1) { root.scale.multiplyScalar(sk); root.position.copy(to).sub(from.clone().multiplyScalar(sk)); }
    else root.position.add(to.clone().sub(from));
    return tie(THREE, v, root, more.place, restOf);
  }
  // the piece onto the bone of its place, keeping where it is now
  function tie(THREE, v, root, where, restOf) {
    root.updateMatrixWorld(true);
    const parent = root.parent, bone = v.base.bones.get(PLACE_BONE[where]);
    if (!bone || typeof restOf !== 'function') return '';
    const local = restOf(bone).invert().multiply(root.matrixWorld);
    parent.remove(root); bone.add(root);
    local.decompose(root.position, root.quaternion, root.scale);
    root.updateMatrixWorld(true);
    root.userData.s3dHeld = bone.name;
    return bone.name;
  }

  // ---- the figure's own skin at rest, read once per body: its points in cells of 2 cm, the way each faces, its joints of the main skeleton, and by how
  // much the body's own shape moves it (2026-12-24): Lucia's hips and thighs and Jason's arms and shoulders are made wider by small helper bones of the
  // body (up to 20 mm), a piece held by the main bones stayed narrow there, and the skin came through trousers and sleeves
  const CELL = 0.02, cellOf = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512;
  const ARMS = /(Arm|Hand|Finger|Thumb|Forearm|Elbow|Wrist|Clavicle|Collarbone|Scapula|Acromion)/;   // (the shoulder moves with the arm too: a badge on it stretched)
  // 2026-12-24 (seen on the people of the list: shoes torn to the middle between the feet): some people's files hold a second, small skeleton (SKEL_ROOT8, SKEL_Head8 ... at
  // the height of the knees); only the one under SKEL_ROOT is the body's
  const ofBody = b => { for (let x = b; x; x = x.parent) if (x.name === 'SKEL_ROOT') return true; return false; };
  const bodies = new WeakMap(), homeOf = a => (window.Stage3DFit && window.Stage3DFit.home ? window.Stage3DFit.home(a) : a);
  function bodyOf(THREE, v, restOf) {
    const body = [], worn = new Set([...v.slots.values()].map(s => s.root)), rests = typeof restOf === 'function' && !!v.base.bones;
    const walk = o => { if (worn.has(o) || (o.isMesh && o.userData.s3dStandIn)) return;   /* (the body's root keeps the stand-in's list under the same name) */ if (o.isSkinnedMesh && o.geometry.getAttribute('skinIndex')) body.push(o); for (const c of o.children) walk(c); };
    walk(v.base.root);
    if (!body.length) return null;
    const key = rests + '|' + body.map(b => b.uuid + b.geometry.uuid).join(), old = bodies.get(v.base.root);
    if (old && old.key === key) return old;
    const P = [], N = [], J = [], W = [], D = [], arm = [], bones = [], inv = [], boneAt = new Map(), grid = new Map(), p = new THREE.Vector3(), q = new THREE.Vector3(), sum = new THREE.Vector3();
    v.base.root.updateMatrixWorld(true);
    const back = new THREE.Matrix3().setFromMatrix4(v.base.root.matrixWorld).invert();
    // 2026-12-24 round 3: every joint is the figure's own bone (by name), its rest place from the base (restOf), never a copy one body mesh keeps
    // of it (a hat's brim on such a copy flew 2 m away: strips hanging down)
    for (const b of body) {
      const pos = homeOf(b.geometry.getAttribute('position')), nor = b.geometry.getAttribute('normal'), si = b.geometry.getAttribute('skinIndex'), sw = b.geometry.getAttribute('skinWeight');
      const step = Math.max(1, Math.floor(pos.count / 20000)), mains = new Map(), shaped = new Map(), shape = rests && b.userData.sgLayer !== HEAD_LAYER;
      const main = at => {
        if (mains.has(at)) return mains.get(at);
        // the main skeleton only (SKEL_*): helper bones (BM_, EarRig_, MH_ ...) are moved by the figure's own fitting (ears under a hat, tucks)
        // and took a piece's points with them (a hat's brim hung down to the shoulder)
        const raw = b.skeleton.bones[at];
        let canon = raw && v.base.bones && v.base.bones.get(raw.name);
        while (canon && !/^SKEL_/.test(canon.name) && canon.parent && canon.parent.isBone) canon = canon.parent;
        if (canon && !/^SKEL_/.test(canon.name)) canon = null;
        if (canon && !ofBody(canon)) { const first = v.base.bones.get(canon.name.replace(/\d$/, '')); if (first && ofBody(first)) canon = first; }
        const bone = canon || (v.base.bones ? null : raw);
        let n = -1;                             // (a bone the figure itself has not: no joint of a piece)
        if (bone) { n = boneAt.has(bone) ? boneAt.get(bone) : -1; if (n < 0) { n = bones.length; bones.push(bone); inv.push(rests && v.base.bones.get(bone.name) === bone ? restOf(bone).invert() : b.skeleton.boneInverses[at].clone()); boneAt.set(bone, n); } }
        mains.set(at, n); return n;
      };
      const move = at => { let m = shaped.get(at); if (!m) { const raw = b.skeleton.bones[at]; m = raw ? restOf(raw).multiply(b.skeleton.boneInverses[at]) : new THREE.Matrix4(); shaped.set(at, m); } return m; };
      for (let i = 0; i < pos.count; i += step) {
        const js = [], ws = [];
        let top = 0;
        for (let c = 0; c < 4; c++) {
          const w = sw.getComponent(i, c), n = w > 0 ? main(si.getComponent(i, c)) : -1;
          if (n < 0) { js.push(0); ws.push(0); continue; }
          if (w > ws[top] || c === 0) top = c;
          js.push(n); ws.push(w);
        }
        if (!ws.some(x => x > 0)) continue;
        const k = P.length / 3;
        P.push(pos.getX(i), pos.getY(i), pos.getZ(i)); J.push(...js); W.push(...ws); arm.push(ARMS.test(bones[js[top]] ? bones[js[top]].name : ''));
        if (nor) N.push(nor.getX(i), nor.getY(i), nor.getZ(i)); else N.push(0, 0, 0);
        sum.set(0, 0, 0);
        if (shape) {
          p.fromBufferAttribute(pos, i).applyMatrix4(b.bindMatrix);
          for (let c = 0; c < 4; c++) { const w = sw.getComponent(i, c); if (w > 0) sum.addScaledVector(q.copy(p).applyMatrix4(move(si.getComponent(i, c))), w); }
          sum.sub(p).applyMatrix3(back); if (!(sum.lengthSq() < 0.0025)) sum.set(0, 0, 0);       // (over 5 cm: no shape, a file with another rest pose)
        }
        D.push(sum.x, sum.y, sum.z);
        const c0 = cellOf(Math.floor(P[k * 3] / CELL), Math.floor(P[k * 3 + 1] / CELL), Math.floor(P[k * 3 + 2] / CELL)), l = grid.get(c0);
        if (l) l.push(k); else grid.set(c0, [k]);
      }
    }
    const out = {key, P, N, J, W, D: D.some(x => Math.abs(x) > 3e-4) ? D : null, arm, bones, inv, boneAt, grid, bind: rests ? null : body[0].bindMatrix};
    bodies.set(v.base.root, out);
    return out;
  }

  // ---- joints for a shape without any: the nearest point of the body's skin gives its joints and weights
  // 2026-12-24 shoes with a heel (the user: "all the high heels have a problem"): the list's shapes have no helper bone at the ball of the raised foot, by which
  // ui/stage3d-fit.js raised knows how far the foot goes down in a shoe. The game says it in the shape's own name: hh a high heel (its sole 6 cm lower than a flat
  // one), sh a high one on a platform (11 cm: the foot stands as in the high one), mh a middle one (3.5 cm). In radians, as measured on Save Garage's files
  // (39.8 and 24.2 degrees). One pair is called mh and has a flat sole: the casual boots
  const heelOf = n => { const m = /(?:shoes|boots)[a-z]+_[a-z]+\d_\d+_[a-z]+_(hh|sh|mh)_/.exec(String(n || '')); return !m || /bootscasual_fr1_000/.test(n) ? 0 : m[1] === 'mh' ? .4224 : .6946; };
  function skin(THREE, v, obj, more, restOf) {
    if (!v || !v.base || !obj) return 0;
    obj.userData.s3dHeelIs = more ? heelOf(more.n) : 0;
    v.s3dRestOf = restOf;                                   // (over() reads the same skin)
    if (more && more.whole && ANIMAL.test(more.n)) obj.userData.s3dHeld = 'whole';      // (stage3d.js holdRigid leaves it alone)
    if (more && (more.place || (more.whole && ANIMAL.test(more.n)))) return rigid(THREE, obj);   // an animal's part on a person, a full animal: placed whole
    // a piece whose joints are loose helper bones with no place of their own (bracelets: MH_L_BraceletSec at the origin, no parent): bound so it
    // stayed where the file has it, arms out, 10 cm beside the hand. It takes the body's joints instead, like a piece without any
    const loose = [];
    obj.traverse(o => { if (o.isSkinnedMesh && o.skeleton && ((o.skeleton.bones.length <= 4 && o.skeleton.bones.every(b => !(b.parent && b.parent.isBone))) || !o.skeleton.bones.some(b => /^SKEL_/.test(b.name)))) loose.push(o); /* (also a skeleton of helpers only: a headband's HatBand*, placed by the game) */ });
    if (loose.length) rigid(THREE, obj, loose);
    // a watch: the game builds it at floor level and straps it to the left wrist itself (small, low, in the middle): the same here (place 'wrist')
    if (more) {
      obj.updateMatrixWorld(true);
      const box = new THREE.Box3();
      obj.traverse(o => { if (o.isMesh && o.geometry) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); box.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)); } });
      const size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
      if (!box.isEmpty() && Math.max(size.x, size.y, size.z) <= 0.12 && mid.y < -0.9 && Math.abs(mid.x) < 0.05) { more.place = 'wrist'; return rigid(THREE, obj); }
    }
    const plain = [];
    obj.traverse(o => { if (o.isMesh && !o.isSkinnedMesh && !o.isLineSegments2 && o.geometry && o.geometry.getAttribute('position')) plain.push(o); });
    if (!plain.length) return 0;
    const skinOf = bodyOf(THREE, v, restOf);
    if (!skinOf) return 0;
    // 2026-12-25 A PIECE MADE FOR THE OTHER BODY (a man's fur suit on Lucia: its sleeves stood 10 cm beside her arms, the cat's head too high): its points were made round
    // the other figure's bones at rest (doc.rests, our own two figures measured). Each point is moved from those bones to the wearer's own, by its own weights, before it is
    // bound: from there on it is a piece like any other (arms, covers, body sliders)
    const mine_ = v.s3dWho === 'lucia' ? 'f' : 'm', made = more ? (/(?:^|_)([mf])[a-z]\d_/.exec(more.n) || [])[1] || mine_ : mine_;
    const RO = made !== mine_ && typeof restOf === 'function' && v.base.bones && doc.rests && doc.rests[made] ? doc.rests[made] : null, fromOther = new Map();
    const restRel = b => { const a = RO && own(RO, b.name) ? RO[b.name] : null, m = new THREE.Matrix4(); return a ? m.set(a[0], a[3], a[6], a[9], a[1], a[4], a[7], a[10], a[2], a[5], a[8], a[11], 0, 0, 0, 1) : m.copy(v.base.root.matrixWorld).invert().multiply(restOf(b)); };
    const toMine = b => { let m = fromOther.get(b); if (!m) { m = new THREE.Matrix4(); if (own(RO, b.name)) m.copy(v.base.root.matrixWorld).invert().multiply(restOf(b)).multiply(restRel(b).invert()); fromOther.set(b, m); } return m; };
    const {P, N: SN, J, W, D: SD, arm, grid} = skinOf, bones = skinOf.bones.slice(), inv = skinOf.inv.slice(), boneAt = new Map(skinOf.boneAt);
    // (2026-12-24: a piece in the middle of the body takes no arm or hand joint; what reaches onto the arms follows them: gloves, arm plates)
    obj.updateMatrixWorld(true);
    const pieceBox = new THREE.Box3().setFromObject(obj, true), central = !pieceBox.isEmpty() && Math.abs(pieceBox.getCenter(new THREE.Vector3()).x) < 0.3 && Math.max(-pieceBox.min.x, pieceBox.max.x) < 0.33;
    const bind = typeof restOf === 'function' ? v.base.root.matrixWorld.clone() : skinOf.bind ? skinOf.bind.clone() : v.base.root.matrixWorld.clone();
    // 2026-12-24 round 3: with the figure's rest places at hand, each point follows the two nearest bones of the main skeleton by distance to their
    // segments (bone to its next main bone): a hat's brim far out from the skin took a back bone and swung 20 cm down when the figure stands (strips)
    let seg = null;
    if (typeof restOf === 'function' && v.base.bones) {
      const toBase = v.base.root.matrixWorld.clone().invert(), list = [];
      for (const [name, b] of v.base.bones) {
        if (!/^SKEL_/.test(name) || name === 'SKEL_ROOT' || !ofBody(b)) continue;
        const a = RO ? new THREE.Vector3().setFromMatrixPosition(restRel(b)) : new THREE.Vector3().setFromMatrixPosition(restOf(b)).applyMatrix4(toBase);
        const kid = b.children.find(c => c.isBone && /^SKEL_/.test(c.name));
        const e = kid ? (RO ? new THREE.Vector3().setFromMatrixPosition(restRel(kid)) : new THREE.Vector3().setFromMatrixPosition(restOf(kid)).applyMatrix4(toBase)) : a.clone();
        let k = boneAt.get(b);
        if (k == null) { k = bones.length; bones.push(b); inv.push(restOf(b).invert()); boneAt.set(b, k); }
        list.push({k, a, d: e.clone().sub(a), l2: e.distanceToSquared(a) || 1e-9, arm: ARMS.test(name)});
      }
      if (list.length) seg = list;
    }
    // a small piece (a bracelet, a badge, a buckle: under 20 cm) is held whole by the one bone nearest its middle: blended between two bones
    // it stretched when the hand turned against the forearm
    const pc = pieceBox.getCenter(new THREE.Vector3()), small = !pieceBox.isEmpty() && pieceBox.getSize(new THREE.Vector3()).length() < 0.2;
    const segFit = (p0, si, sw, i) => {
      const p = small ? pc : p0;
      let b1 = null, d1 = Infinity, b2 = null, d2 = Infinity;
      for (const sg of seg) {
        if (central && sg.arm) continue;
        const t = Math.max(0, Math.min(1, ((p.x - sg.a.x) * sg.d.x + (p.y - sg.a.y) * sg.d.y + (p.z - sg.a.z) * sg.d.z) / sg.l2));
        const dx = sg.a.x + sg.d.x * t - p.x, dy = sg.a.y + sg.d.y * t - p.y, dz = sg.a.z + sg.d.z * t - p.z, d = dx * dx + dy * dy + dz * dz;
        if (d < d1) { b2 = b1; d2 = d1; b1 = sg; d1 = d; } else if (d < d2) { b2 = sg; d2 = d; }
      }
      if (!b1) return false;
      const r1 = Math.sqrt(d1), r2 = b2 ? Math.sqrt(d2) : Infinity, w1 = small || !b2 ? 1 : Math.min(1, Math.max(0.5, 0.5 + (r2 - r1) / 0.06));
      si[i * 4] = b1.k; sw[i * 4] = w1;
      if (b2 && w1 < 1) { si[i * 4 + 1] = b2.k; sw[i * 4 + 1] = 1 - w1; }
      return true;
    };
    // 2026-12-24 clothes: the bones of the cloth of the map next to each point (its own body's map: a man's shirt on her too), by place and by the
    // way it faces (the inside of a sleeve is no side of the chest). A bone this figure has not: the main one above it
    const RG = rig && more && CLOTH.has(more.slot) && typeof restOf === 'function' && v.base.bones ? rig[(/(?:^|_)([mf])[a-z]\d_/.exec(more.n) || [])[1] || (v.s3dWho === 'lucia' ? 'f' : 'm')] : null;
    const rgBone = RG ? RG.bones.map((nm, i) => { const b = v.base.bones.get(nm) || v.base.bones.get(RG.up[i]); if (!b) return -1; let k = boneAt.get(b); if (k == null) { k = bones.length; bones.push(b); inv.push(restOf(b).invert()); boneAt.set(b, k); } return k; }) : null;
    const near = new Float64Array(8), hit = new Int32Array(8), take = new Map();
    const rigFit = (p, nx, ny, nz, si, sw, i) => {
      const cx = Math.floor(p.x / RIG), cy = Math.floor(p.y / RIG), cz = Math.floor(p.z / RIG); let k = 0;
      for (let r = 1; r <= 4; r++) {
        k = 0;
        for (let x = cx - r; x <= cx + r; x++) for (let y = cy - r; y <= cy + r; y++) for (let z = cz - r; z <= cz + r; z++) {
          const l = RG.grid.get(rigKey(x, y, z)); if (!l) continue;
          for (const j of l) {
            const a = j * 3, dx = RG.P[a] - p.x, dy = RG.P[a + 1] - p.y, dz = RG.P[a + 2] - p.z, ex = RG.N[a] / 127 - nx, ey = RG.N[a + 1] / 127 - ny, ez = RG.N[a + 2] / 127 - nz;
            const d = dx * dx + dy * dy + dz * dz + 9e-4 * (ex * ex + ey * ey + ez * ez);
            if (k < 8) { near[k] = d; hit[k++] = j; } else { let m = 0; for (let c = 1; c < 8; c++) if (near[c] > near[m]) m = c; if (d < near[m]) { near[m] = d; hit[m] = j; } }
          }
        }
        if (k >= 4) break;
      }
      if (!k) return false;
      take.clear();
      for (let c = 0; c < k; c++) { const j = hit[c] * 4, f = 1 / (Math.sqrt(near[c]) + .008) ** 2; for (let e = 0; e < 4; e++) { const w = RG.w[j + e], b = w ? rgBone[RG.idx[j + e]] : -1; if (b >= 0) take.set(b, (take.get(b) || 0) + w * f); } }
      const L = [...take].sort((a, b) => b[1] - a[1]).slice(0, 4), sum = L.reduce((a, b) => a + b[1], 0); if (!(sum > 0)) return false;
      L.forEach(([b, w], c) => { si[i * 4 + c] = b; sw[i * 4 + c] = w / sum; });
      return true;
    };
    // 2026-12-24 a hood that is up sits on the head: from the neck on the head's own bone holds it, more and more (the map knows no raised hoods: one corner hung
    // on an arm and stuck out like a horn)
    const spot = nm => { const b = RG && v.base.bones.get(nm); return b ? new THREE.Vector3().setFromMatrixPosition(restRel(b)) : null; };
    const headAt = spot('SKEL_Head'), neckAt = headAt && spot('SKEL_Neck1'), hood = !!neckAt && pieceBox.max.y > headAt.y + 0.1, headK = hood ? boneAt.get(v.base.bones.get('SKEL_Head')) : null;
    const onHead = (y, si, sw, i) => {
      const t = Math.min(1, Math.max(0, (y - neckAt.y) / (headAt.y + 0.03 - neckAt.y))), w = t * t * (3 - 2 * t); if (!(w > 0) || headK == null) return;
      let m = 0, sum = 0; for (let c = 0; c < 4; c++) if (si[i * 4 + c] === headK && sw[i * 4 + c] > 0) { m = c; break; } else if (sw[i * 4 + c] < sw[i * 4 + m]) m = c;
      const had = si[i * 4 + m] === headK ? sw[i * 4 + m] : 0;
      for (let c = 0; c < 4; c++) { sw[i * 4 + c] = c === m ? w + had * (1 - w) : sw[i * 4 + c] * (1 - w); sum += sw[i * 4 + c]; }
      si[i * 4 + m] = headK; for (let c = 0; c < 4; c++) sw[i * 4 + c] /= sum;
    };
    // a pair of gloves lies on the hand's own skin: its joints, finger by finger (the four nearest points of the body)
    const onSkin = !RG && !RO && more && more.slot === 'gloves';
    const skinFit = (p, si, sw, i) => {
      const cx = Math.floor(p.x / CELL), cy = Math.floor(p.y / CELL), cz = Math.floor(p.z / CELL); let k = 0;
      for (let r = 1; r <= 5; r++) {
        k = 0;
        for (let x = cx - r; x <= cx + r; x++) for (let y = cy - r; y <= cy + r; y++) for (let z = cz - r; z <= cz + r; z++) {
          const cell = grid.get(cellOf(x, y, z)); if (!cell) continue;
          for (const j of cell) { if (central && arm[j]) continue; const d = (P[j * 3] - p.x) ** 2 + (P[j * 3 + 1] - p.y) ** 2 + (P[j * 3 + 2] - p.z) ** 2; if (k < 4) { near[k] = d; hit[k++] = j; } else { let m = 0; for (let c = 1; c < 4; c++) if (near[c] > near[m]) m = c; if (d < near[m]) { near[m] = d; hit[m] = j; } } }
        }
        if (k >= 4) break;
      }
      if (!k) return false;
      take.clear();
      for (let c = 0; c < k; c++) { const f = 1 / (Math.sqrt(near[c]) + .002) ** 2; for (let e = 0; e < 4; e++) { const w = W[hit[c] * 4 + e]; if (w > 0) take.set(J[hit[c] * 4 + e], (take.get(J[hit[c] * 4 + e]) || 0) + w * f); } }
      const L = [...take].sort((a, b) => b[1] - a[1]).slice(0, 4), sum = L.reduce((a, b) => a + b[1], 0); if (!(sum > 0)) return false;
      L.forEach(([b, w], c) => { si[i * 4 + c] = b; sw[i * 4 + c] = w / sum; });
      return true;
    };
    // what the body's own shape moves the skin under a point by: whole up to 3 cm from the skin, nothing from 8 cm on (a wide leg, a coat's hem); by place
    // and by the way both face, as the map is read. A small piece moves whole, as its middle does
    const wear = SD && more && !SKIP_OVER.has(more.slot) ? new THREE.Vector3() : null;
    const shapeAt = (p, nx, ny, nz) => {
      const cx = Math.floor(p.x / CELL), cy = Math.floor(p.y / CELL), cz = Math.floor(p.z / CELL); let k = 0;
      for (let r = 1; r <= 4; r++) {
        k = 0;
        for (let x = cx - r; x <= cx + r; x++) for (let y = cy - r; y <= cy + r; y++) for (let z = cz - r; z <= cz + r; z++) {
          const cell = grid.get(cellOf(x, y, z)); if (!cell) continue;
          for (const j of cell) {
            const a = j * 3, ex = SN[a] - nx, ey = SN[a + 1] - ny, ez = SN[a + 2] - nz, d = (P[a] - p.x) ** 2 + (P[a + 1] - p.y) ** 2 + (P[a + 2] - p.z) ** 2 + 9e-4 * (ex * ex + ey * ey + ez * ez);
            if (k < 6) { near[k] = d; hit[k++] = j; } else { let m = 0; for (let c = 1; c < 6; c++) if (near[c] > near[m]) m = c; if (d < near[m]) { near[m] = d; hit[m] = j; } }
          }
        }
        if (k >= 6) break;
      }
      wear.set(0, 0, 0); if (!k) return wear;
      let all = 0, far = Infinity;
      for (let c = 0; c < k; c++) { const a = hit[c] * 3, f = 1 / (Math.sqrt(near[c]) + .004) ** 2; all += f; wear.x += SD[a] * f; wear.y += SD[a + 1] * f; wear.z += SD[a + 2] * f; far = Math.min(far, (P[a] - p.x) ** 2 + (P[a + 1] - p.y) ** 2 + (P[a + 2] - p.z) ** 2); }
      return wear.multiplyScalar(Math.max(0, Math.min(1, 1.6 - Math.sqrt(far) / .05)) / all);
    };
    const whole = wear && small ? shapeAt(pc, 0, 0, 0).clone() : null;
    let n = 0;
    obj.updateWorldMatrix(true, true);
    const back = obj.matrixWorld.clone().invert();
    for (const o of plain) {
      // the shape in the piece's own space, as plain numbers: generated hair keeps small whole numbers and a scale on its node
      // (the skinning would leave that scale out), so it is put into the points here and the mesh then sits at the piece's root
      const rel = back.clone().multiply(o.matrixWorld), src = o.geometry.getAttribute('position'), F = new Float32Array(src.count * 3);
      for (let i = 0; i < src.count; i++) { F[i * 3] = src.getX(i); F[i * 3 + 1] = src.getY(i); F[i * 3 + 2] = src.getZ(i); }
      o.geometry.setAttribute('position', new THREE.BufferAttribute(F, 3));
      const nor = o.geometry.getAttribute('normal');
      if (nor && (nor.normalized || !(nor.array instanceof Float32Array) || nor.isInterleavedBufferAttribute)) {
        const N = new Float32Array(nor.count * 3);
        for (let i = 0; i < nor.count; i++) { N[i * 3] = nor.getX(i); N[i * 3 + 1] = nor.getY(i); N[i * 3 + 2] = nor.getZ(i); }
        o.geometry.setAttribute('normal', new THREE.BufferAttribute(N, 3));
      }
      o.geometry.applyMatrix4(rel);
      const pos = o.geometry.getAttribute('position'), sI = new Uint16Array(pos.count * 4), sW = new Float32Array(pos.count * 4);
      const p = new THREE.Vector3(), nr = o.geometry.getAttribute('normal');
      for (let i = 0; i < pos.count; i++) {
        p.fromBufferAttribute(pos, i);
        if (RG && rigFit(p, nr ? nr.getX(i) : 0, nr ? nr.getY(i) : 0, nr ? nr.getZ(i) : 0, sI, sW, i)) { if (hood && p.y > neckAt.y) onHead(p.y, sI, sW, i); continue; }
        if (onSkin && skinFit(p, sI, sW, i)) continue;
        if (seg && segFit(p, sI, sW, i)) continue;
        const cx = Math.floor(p.x / CELL), cy = Math.floor(p.y / CELL), cz = Math.floor(p.z / CELL);
        let best = -1, d0 = Infinity;
        for (let r = 1; r <= 4 && best < 0; r++) {
          for (let x = cx - r; x <= cx + r; x++) for (let y = cy - r; y <= cy + r; y++) for (let z = cz - r; z <= cz + r; z++) {
            const cell = grid.get(cellOf(x, y, z)); if (!cell) continue;
            for (const k of cell) { if (central && arm[k]) continue; const d = (P[k * 3] - p.x) ** 2 + (P[k * 3 + 1] - p.y) ** 2 + (P[k * 3 + 2] - p.z) ** 2; if (d < d0) { d0 = d; best = k; } }
          }
        }
        if (best < 0) continue;
        for (let c = 0; c < 4; c++) { sI[i * 4 + c] = J[best * 4 + c]; sW[i * 4 + c] = W[best * 4 + c]; }
      }
      const g = o.geometry;
      if (RO) {                                               // (the other body's piece: its points and the way they face, moved onto these bones)
        const q = new THREE.Vector3(), s = new THREE.Vector3(), t = new THREE.Vector3();
        for (let i = 0; i < pos.count; i++) {
          p.fromBufferAttribute(pos, i); s.set(0, 0, 0); t.set(0, 0, 0); let all = 0; if (nr) q.fromBufferAttribute(nr, i);
          const a = p.clone(), b = nr ? q.clone() : null;
          for (let c = 0; c < 4; c++) { const w = sW[i * 4 + c]; if (!(w > 0)) continue; const m = toMine(bones[sI[i * 4 + c]]); s.addScaledVector(p.copy(a).applyMatrix4(m), w); if (b) t.addScaledVector(q.copy(b).transformDirection(m), w); all += w; }
          if (!(all > 0)) continue;
          pos.setXYZ(i, s.x / all, s.y / all, s.z / all); if (b && t.lengthSq() > 1e-8) { t.normalize(); nr.setXYZ(i, t.x, t.y, t.z); }
        }
        g.computeBoundingBox(); g.computeBoundingSphere();
      }
      if (wear && window.Stage3DFit && window.Stage3DFit.shape) {      // (the piece's own places stay its home: covers, masks and patterns are read there)
        const B = new Float32Array(pos.count * 3); let some = false;
        for (let i = 0; i < pos.count; i++) { const m = whole || shapeAt(p.fromBufferAttribute(pos, i), nr ? nr.getX(i) : 0, nr ? nr.getY(i) : 0, nr ? nr.getZ(i) : 0); if (m.x || m.y || m.z) { B[i * 3] = m.x; B[i * 3 + 1] = m.y; B[i * 3 + 2] = m.z; some = true; } }
        if (some) window.Stage3DFit.shape(pos, B);
      }
      g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(sI, 4));
      g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sW, 4));
      const sm = new THREE.SkinnedMesh(g, o.material);
      sm.name = o.name; sm.userData = o.userData;

      sm.castShadow = o.castShadow; sm.receiveShadow = o.receiveShadow; sm.frustumCulled = false;
      sm.bind(new THREE.Skeleton(bones.slice(), inv.map(m => m.clone())), bind.clone());
      o.parent.remove(o); obj.add(sm);
      n++;
    }
    return n;
  }

  try { if (window.Stage3D && window.Stage3D.enabled && window.Stage3D.enabled() && !window.LiteMode?.on?.()) ready(); } catch { /* asked with the first look (in Lite mode always: 1.2 MB) */ }
  // ---- painted patterns (the owner: "the Chrome jeans ... black crosses"). The game keeps the crosses of these jeans in a picture that can't be
  // read, so they are painted here in the garment's own space (metres, +y up, the front +z), on the front only (the shape: s3dCross below).
  // The places are measured from game pictures (credits: NOTICE.md); 'crosses': the loose jeans pantsjeans_mr1_011 and Dook's jeans C3EEC7E4
  // (drawn with a jeans model of the same shape), 'crosses_sleeve': the two silver ones on the left sleeve of Randy's V-neck tee
  const PATCHES = {
    crosses: {ink: [0.010, 0.010, 0.010], at: [[-0.162, -0.229, 0.046, -6], [-0.188, -0.382, 0.040, 18], [-0.153, -0.511, 0.049, -5], [-0.191, -0.662, 0.036, 12],
      [-0.157, -0.709, 0.043, 4], [0.163, -0.227, 0.040, 10], [0.157, -0.389, 0.047, -18], [0.179, -0.593, 0.037, -3], [0.144, -0.654, 0.040, 4], [0.190, -0.707, 0.036, -24]]},
    crosses_sleeve: {ink: [0.50, 0.52, 0.55], at: [[0.2404, 0.3889, 0.022, 20], [0.2666, 0.3373, 0.024, 12]]},
  };
  const OWN_DECO = {c3eec7e4: 'crosses'};
  function decoOf(id8, more) {
    if (printOf(id8)) return '';                                                  // (2026-12-25 the game's own print of it is known now: ui/stage3d-prints.js)
    if (more && typeof more.deco === 'string' && PATCHES[more.deco]) return more.deco;
    const id = String(id8 || '').toLowerCase();
    let info = null;
    try { info = window.NpcData && typeof window.NpcData.shape === 'function' && ID8.test(id) ? window.NpcData.shape(id, states.get(id) || undefined) : null; } catch { info = null; }
    const d = info && typeof info.deco === 'string' ? info.deco : '';
    return PATCHES[d] ? d : OWN_DECO[id] || '';
  }
  const f4 = n => Number(n).toFixed(4);
  // each patch kept inside the garment's own front at its height: measured from its points (front-facing, same side, within 2 cm of the
  // patch's height); a patch that would reach past the leg's edge is moved in, and made smaller where the leg is narrower than it
  // 2026-12-25 geos: every part of the garment together (the jeans have eight: fitted part by part, a cross at a seam was drawn twice, a little beside itself, and cut)
  function fitPatches(geos, list) {
    const parts = [].concat(geos || []).map(g => ({pos: g && g.getAttribute('position'), nor: g && g.getAttribute('normal')})).filter(x => x.pos && x.nor);
    if (!parts.length) return list;
    return list.map(([x, y, size, turn]) => {
      let lo = Infinity, hi = -Infinity;
      for (const {pos, nor} of parts) for (let i = 0; i < pos.count; i++) {
        if (nor.getZ(i) < 0.3 || Math.abs(pos.getY(i) - y) > 0.02 || Math.sign(pos.getX(i)) !== Math.sign(x)) continue;
        const px = pos.getX(i); if (px < lo) lo = px; if (px > hi) hi = px;
      }
      if (!(hi > lo)) return [x, y, size, turn];
      const room = (hi - lo) / 2 * 0.9, sz = Math.min(size, room), m = sz * 0.85;
      return [Math.max(lo + m, Math.min(hi - m, x)), y, sz, turn];
    });
  }
  function decoCode(name, at) {
    const P = PATCHES[name], ink = 'vec3(' + P.ink.map(f4).join(', ') + ')';
    const calls = (at || P.at).map(([x, y, size, turn]) => { const t = turn * Math.PI / 180; return `s3dCrossAt(vS3dDecoP.xy, vec2(${f4(x)}, ${f4(y)}), ${f4(size)}, vec2(${Math.cos(t).toFixed(5)}, ${Math.sin(t).toFixed(5)}), s3dInk);`; });
    return `{ float s3dInk = 0.0;\n  ${calls.join('\n  ')}\n  s3dInk *= smoothstep(0.25, 0.55, vS3dDecoN.z);\n  diffuseColor.rgb = mix(diffuseColor.rgb, ${ink}, s3dInk); }`;
  }
  // the cross as the photo of the loose jeans 052E6D72 has it (2026-12-25; until then a guess, with broad flared arms): in units where an arm's tip is 1 from the
  // middle, each arm thin (0.09 to each side) and ending in a small spear head, broadest (0.29) at 0.72, down to a point at its tip
  const DECO_GLSL = `varying vec3 vS3dDecoP;\nvarying vec3 vS3dDecoN;
float s3dCross(vec2 p) {
  p = abs(p); if (p.y > p.x) p = p.yx;              // one arm, along +x
  float a = clamp((p.x - 0.52) / 0.20, 0.0, 1.0), b = clamp((1.0 - p.x) / 0.28, 0.0, 1.0);
  float hw = min(0.09 + 0.20 * a * a, 0.29 * pow(b, 0.8));
  return max(p.x - 1.0, p.y - hw);
}
void s3dCrossAt(vec2 p, vec2 at, float size, vec2 turn, inout float ink) {
  vec2 q = p - at; q = vec2(turn.x * q.x + turn.y * q.y, -turn.y * q.x + turn.x * q.y) / size;
  float d = s3dCross(q), e = max(fwidth(d), 1e-4);
  ink = max(ink, 1.0 - smoothstep(-e, e, d));
}`;
  function deco(obj, id8, more) {
    const name = decoOf(id8, more);
    if (!name || !obj) return '';
    const all = []; obj.traverse(o => { if (o.isMesh && !o.isLineSegments2 && o.geometry) all.push(o.geometry); });
    const fitted = fitPatches(all, PATCHES[name].at);
    obj.traverse(o => {
      if (!o.isMesh || o.isLineSegments2) return;
      for (const m of [].concat(o.material || [])) {
        if (!m || m.userData.s3dDeco === name) continue;
        const code = decoCode(name, fitted), tag = fitted.map(p => p.map(n => Math.round(n * 1000)).join('.')).join('_');
        const before = m.onBeforeCompile, key0 = m.customProgramCacheKey;
        m.onBeforeCompile = (sh, r) => {
          if (before) before.call(m, sh, r);
          sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vS3dDecoP;\nvarying vec3 vS3dDecoN;')
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvS3dDecoP = position;\nvS3dDecoN = normal;');
          sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + DECO_GLSL).replace('#include <color_fragment>', '#include <color_fragment>\n' + code);
        };
        m.customProgramCacheKey = () => (key0 ? key0.call(m) : '') + '|s3d-deco-' + name + '-' + tag;
        m.userData.s3dDeco = name;
        m.needsUpdate = true;
      }
    });
    return name;
  }
  const warm = more => (more && more.a ? picture(more) : Promise.resolve(null));   // (Stage3D.ahead: the picture before the press)
  // 2026-12-24 the hair colour on the list's drawn hair and beards (one plain colour in the file, not one a point as Save Garage's strands): the tone
  // [root, tip or null] picked or worn, null: the file's own again. true: this mesh is such hair. A second tone (highlights, an ombre): a part of it
  function dye(THREE, o, tone) {
    let hit = false;
    for (const m of [].concat(o.material || [])) {
      const own = m && m.userData && m.userData.s3dGen; if (!own || own.of) continue;
      hit = true;
      if (!tone) m.color.setRGB(...own.rgb);
      else { m.color.set(tone[0]); if (tone[1]) m.color.lerp(new THREE.Color(tone[1]), 0.4); m.color.multiplyScalar(own.cap ? 0.6 : 0.85); }
      if (m.sheenColor) m.sheenColor.copy(m.color);
    }
    return hit;
  }

  // 2026-12-24 the user's own "Try again": the engine waits a moment before it asks for a piece again that could not be had; a press does not wait
  const again = () => fetch(API + 'again', {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'}).then(r => r.ok, () => false);
  window.Stage3DMore = {again, ready, item, state, dye, other, dress, skin, place, faces, over, after, wounds, tone: faceTone, eyes, deco, key, warm, _t: {coloured, paint, maskOf, decoOf: (id, m) => decoOf(id, m), nameOf: x => (doc ? nameOf(x) : ''), doc: () => doc}};
})();
