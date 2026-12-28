'use strict';
// Outfit studio's 3D stage (Trial, 2026-12-10). Astra XO, GPL-3.0. Lucia or Jason in 3D, wearing the chosen clothes.
//
// Built on Save Garage by NotHGM (https://github.com/NotHGM/save-garage, GPL-3.0 with the additional terms in
// NOTICE-SaveGarage): its 3D viewer, ui/sg3d/viewer3d.js (v1.56.0, unchanged), draws the body and binds each garment
// to the body's bones by name and hides what other pieces cover (the game's layer masks); the way a look is put
// together here (body, garments by item id, the body's own hair unless strand hair is worn, cull, frame) follows its
// ui/app.js w3dApply. three.js 0.170 and meshoptimizer's decoder (MIT) are in ui/vendor, unchanged. See NOTICE.md.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
//
// THE MODELS are Save Garage's, exported from the game's files and hosted at https://savegarage.dev/assets3d/. They
// are never part of this app. Nothing is fetched until the switch (Stage3D.switchEl) is on: a user turns it on, under a
// text that says the models are downloaded from savegarage.dev; the owner's build has it on from the start. The page then asks this editor's own server
// (GET /api/stage3d/..., engine/stage3d.py), which fetches only files the manifest names and checks each one.
//
// Load as a classic script (<script defer src="stage3d.js">): it adds the import map three.js needs before any module
// is loaded. API (window.Stage3D):
//   enabled() / setEnabled(on)       the switch (kept in this browser); 'stage3d-consent' on window when it changes;
//   choice()                         true / false (the user's own choice) or null (never chosen)
//   switchEl({lang})                 a ready switch: <label> with a checkbox and the savegarage.dev text
//   mount(el, {lang, tier, credit, pose})  a stage inside el. tier 'web' (default), 'face' (high-detail body for face and
//                                    hair, normal clothes) or 'hd' (all sharper, about 3x). credit: a source line on the
//                                    stage (default off: sources are in About & credits). pose 'relaxed' (default) | 'rest'
//     .setPose(name)                 'relaxed' (arms down, by code) or 'rest' (the files' own pose, arms out)
//     .setLook(who, pieces, opts)    who 'lucia' | 'jason'; pieces [{item, code, slot}] (item: number or 8 hex digits), up to
//                                    60 (MAX_PIECES). Resolves {ok, who, shown, missing, similar, failed, drawn, bare, seconds,
//                                    bytes, npc, underSkin} (latest call wins); failed: the items whose file did not load this
//                                    time; drawn: the worn pieces on show; bare: {chest, hips} where the grey stand-in is worn
//                                    (never a bare body; Jason's chest is never "bare", accessory pieces whose masks hide the skin
//                                    count as cover). 2026-12-17 (the Look builder): opts.npc, a look id of another person (our
//                                    Characters looks; '' or none: the player's own): that look's own base (head, eyes, teeth,
//                                    body skin) and hair in place of the player's, the clothes on the same skeleton, when the
//                                    site has it (npcLooks); else the player's own. npc: true when that look was drawn;
//                                    underSkin: pieces not drawn because that look's own whole body skin stands for them.
//                                    2.1.3: such a look is worn on the player's own skeleton (npcBones), so the clothes fit it.
//                                    opts.tones {hair, beard}: [root '#rrggbb', tip '#rrggbb' | null] or null (the file's own),
//                                    the barber's colour on the hair and beard pieces (toneHair); toned: the pieces coloured,
//                                    untoned: those whose model has no colour of its own to change (mesh hair).
//                                    2026-12-22 opts.hair {hair, beard, brows, lashes: look ids} (or one look id: the hair): these parts
//                                    from other people on this head (the player's, or the one of opts.npc); hair: those drawn. A piece
//                                    worn for a part (a barber's style) comes first; every other part stays the face's own
//                                    2026-12-23 opts.eyes {look, drawing} (look_parts' eye3d) or null: those eyes on this face (the player's
//                                    or the look's), else the face's own; eyes: true when drawn, false when they could not be had, null not asked
//                                    2026-12-23 opts.cos: the shops' cosmetics worn ([{id, kind, name, group, colour}], engine/cosmetics.py rows), drawn by
//                                    ui/stage3d-cosmetics.js when it is loaded; cos {shown, missing, why, ms} in the answer. View 'teeth': close to the mouth
//                                    2026-12-23 opts.skin '#rrggbb' or {upper, lower} (Match body to face): the colour the game gives the body's skin (stage3d-fit.js
//                                    skin); none: the look's own, from its face down. skin: how many parts were drawn in it
//     .photo({w, h, caption})        a PNG Blob of what is shown (w x h, default the stage's size), caption small at the bottom
//                                    (while a new body loads it waits; failure code 'busy' when it is still loading after 30 s)
//     .view(name)                    'full', 'face', 'eyes' (2026-12-23, close), 'top', 'legs', 'feet', 'hands' or 'back' (a smooth camera move)
//     .big(on)                       the stage over the whole window (a modal <dialog>) or back in its place; its own
//                                    button does the same, and Esc or the button's X takes it back (2026-12-12)
//     .turn(dir)                     -1 | 1: 45 degrees to the left or right, smoothly
//     .hide(ids) / .glow(id | null)  pieces not drawn (a look only) / the piece a row points at shines softly
//     .set({room, light, quality, shape}) / .settings()   kept in this browser. room true | false; light 'studio' | 'soft' |
//                                    'neon'; quality 'normal' (the tier above) | 'sharp' (hd); shape '' (the story's own) |
//                                    'thin' | 'regular' | 'toned' | 'muscle' (Save Garage's body shapes)
//     .setInk(who, [{id, zone}])     2026-12-17 (the Look builder): tattoos on that character's skin, kept for the next bodies too;
//                                    only with mount's opts.ink {load: () => import of stage3d-ink.js, url: id => its picture}.
//                                    2026-12-24: one the game's own list places (ui/stage3d-inkmap.js, nearly all) is drawn just there, the others by zone
//                                    'stage3d-ink' {who, drawn, more} when they are on (more: no room or no picture)
//     .setBody(who, values)          2026-12-22: the body sliders on this figure (ui/stage3d-body.js, loaded after this file): values
//                                    {slider name as in ui/body3d/moves.js: -1..1} or null (the game's own body). Kept per character over every
//                                    later setLook. Resolves {ok, ms, moved}; 'stage3d-body' {who, ok, ms}. While it moves the body the fixed shape
//                                    of View settings is left out (applyPose). Tattoos follow by themselves (their places are the rest points)
//     .dispose()
// The stage draws its own buttons (2026-12-11): the camera row with the two turn buttons, View settings and the room switch;
// 2026-12-12 the big view (the whole window).
//   create(opts) -> {on(name, fn), mount(el), setLook, view, big, turn, hide, glow, set, settings, setPose, dispose}: the same
//                                    stage for a page that mounts
//                                    later (ui/outfit-studio.js); words(lang): this file's texts (ui/stage3d.locales.js)
//   thumb(who, piece, size=256)      a picture of one piece alone (see-through webp, blob: URL kept in memory); only
//                                    while the switch is on; drawn one at a time off screen, after an idle moment
//   hasModel(who, piece)             true / false: the loaded index has a model for it; null: the index is not here yet
//   look3d(who, piece)               2.1.3: {file, tint} (how it is drawn), null without a model, undefined before the index
//   (2.1.11, NPC clothes) a piece only the game's other people wear, which Save Garage's index has no entry for, answers in
//   setLook, thumb, hasModel, isSimilar and look3d with the item of his index that ui/npcwear-art.js names for it (npcWear)
//   (2026-12-17, the Look builder) the looks of the game's other people the site has whole (Save Garage's npc/index.json):
//   npcLooks(who)                    Promise<Map id -> {hash, kind}>, loaded once per character (an empty Map while the switch
//                                    is off or when it can't be had); hasNpc(who, id) true / false, null while not loaded;
//                                    npcInfo(who, id) {hash, kind, hair: the parts its hair file has} | null (not loaded, or no such look)
//   faceUrl(hash)                    at once: that look's face picture (hash: its 8 hex digits, npcInfo) as a blob: URL of this
//                                    page for <img> or <svg image> when it is here, else '' (switch off, not a hash, not on the
//                                    site's list, trouble, or still on its way: asking starts the download). The pictures
//                                    that came: 'stage3d-faces' {hashes} on window (at most one event every 150 ms): draw the
//                                    cards again. face(hash): a Promise of the same answer. An <img> can't send the X-Stage3D
//                                    header the server asks for, so the picture comes like the models do and stays in memory.
//                                    Ask for the faces on screen: two load at a time, the newest asked first
//   (2026-12-16, Outfit Studio 2) how the clothes sit on the body is in ui/stage3d-fit.js (window.Stage3DFit, loaded after this
//   file): hair under hats, clothes over clothes, shoes never taken away, the feet in shoes with a heel, the grey stand-in. Without it the stage
//   draws as before. mount/create opts.notes false: the stage writes no note of its own about pieces without a model.
//   Events on el (CustomEvent, detail): 'stage3d-loading' {who, done, total}; 'stage3d-ready' {who, shown, missing,
//   similar, failed, drawn, bare, seconds, bytes, npc, underSkin, trying}; 'stage3d-miss' {item, code, slot, reason: 'none' | 'bad' | 'offline', again} per piece without a
//   model (again: its site was busy or slow, asking later may bring it; trying: the stage does so by itself, and another 'stage3d-ready' comes); 'stage3d-failed' {reason: 'off' | 'webgl' | 'module' | 'offline' | 'blocked' | 'bad'}. After 'failed' the
//   stage hides itself (el gets class s3d-is-failed): the page shows its flat stage. Never an empty or broken view.
(function () {
  if (window.Stage3D) return;
  const SCRIPT = document.currentScript && document.currentScript.src;
  const BASE = new URL('./', SCRIPT || location.href).href;          // the ui folder
  const API = new URL('api/stage3d/', new URL('/', BASE)).href;       // the editor's server
  const KEY = 'astra.stage3d.on';
  const WHO = ['lucia', 'jason'];
  const BYTES_KEEP = 96 << 20;
  const MAX_PIECES = 60;                        // the studio's own limit (outfit-studio.js MAX_LOOK); game sets hold up to 60
  const HAIR = () => window.Stage3DHair || null;   // ui/stage3d-hair.js (2.2.0): the strands over the skin, their light and sway
  const FIT = () => window.Stage3DFit || null;  // ui/stage3d-fit.js, when the page loaded it
  // 2026-12-22 the parts of a hair file, by the names of its nodes (hair_0, beard_1, brows_2, lashes_3), and the slots of the files: the
  // face's own, and one for each other person whose parts are worn
  const ROLES = ['hair', 'beard', 'brows', 'lashes'], ROLE = /^(hair|beard|brows|lashes)_/, HAIR_OF = 'hair-of:';
  const hairFile = k => k === 'base-hair' || k.startsWith(HAIR_OF), roleOf = o => { const m = ROLE.exec(o.name || ''); return m ? m[1] : 'hair'; };
  const HATS = new Set(['hat', 'mask']);        // the index's slots whose pieces have the hair under them
  // 2026-12-22 and what it files under 'accessory' though it is worn on the head, by layer: ski masks, helmets (hers, his); and
  // bandanas (hers, his) and neck gaiters: the hair lies on those, only a beard is under them. Hair came right through them all
  const HEADWEAR = new Set(['26b75895', 'f2b3d930', 'f0acedc1']), NECKWEAR = new Set(['9effca68', '2aa6e3e0', 'ec3364d2']);
  const TOPS = new Set(['top', 'outer', 'full']);   // long hair lies on these
  const HOODS = new Set(['top', 'outer', 'full', 'accessory']);   // and the ones that may go over the head (a hood, an animal suit: only what covers it counts)
  // the depth of clothes over clothes (metres): each layer under another INSET deeper, at most MOST; jackets (Save Garage part
  // 'outer') OUTER nearer, as since 2026-12-11. Tuned on the fit test's probe outfits (2026-12-16, part E report: Save Garage's
  // 0.6 cm a layer left a hoodie through a jacket on 9-20 % of the jacket, 2 cm on 1.4 %)
  // 2026-12-24 most 6 cm, before 4: under a jacket and a shirt the trousers are 4 cm deeper, and the skin in them was no deeper than they are: it came
  // through in patches (tight jeans 0dcf56da, thighs). Now the skin is a step under every piece; looked at with sandals, trainers, cuffs
  const DEPTH = {inset: 0.02, most: 0.06, outer: 0.035};
  // 2.1.11: the index's slots of small pieces that sit on the skin (glasses, earrings and rings are 'accessory'; a chain, a bracelet, a
  // watch): never drawn deeper for a piece over them (stage3d-fit.js layers, opt.flat), or 2 cm put a pair of glasses behind the face
  // 2.2.0: nor hair, beard, brows and lashes. A top's masks name the hair's layer, and 2 cm deeper the skin of the head was drawn over
  // the hair: only the tail behind the head showed (the owner, 2026-12-22). What a hat covers is taken away by hats() instead
  // 2026-12-23 the most a file of brows or lashes may measure (metres: across, high, deep); the real ones of both are under 12 x 2.5 x 4 cm
  const FACE_HAIR = {brows: [0.16, 0.06, 0.08], lashes: [0.16, 0.05, 0.06]};
  const onFace = (THREE, obj, most) => { const b = new THREE.Box3().setFromObject(obj); if (b.isEmpty()) return false; const d = b.getSize(new THREE.Vector3()); return d.x <= most[0] && d.y <= most[1] && d.z <= most[2]; };
  const CLOTH_RANK = {bottom: 1, top: 2, full: 3, outer: 4};
  // 2026-12-24 five pieces are filed as 'accessory' in the 3D list and are shoes or trousers by their layer (the long boots 5fbc5b9f with a high heel:
  // the feet stood flat beside them)
  const BY_LAYER = {'6593dc29': 'feet', 'bf1f8f5f': 'feet', '64b4d967': 'bottom', 'a9e764eb': 'bottom'};
  const slotIs = g => g.slot === 'accessory' && BY_LAYER[g.layer] || g.slot;
  const STAND_COVER = {bottom: ['e0622b84'], top: ['b4d9d470'], outer: ['b4d9d470'], full: ['b4d9d470', 'e0622b84']};   // (the upper and lower body's layers)
  // 2026-12-24 a garment of its own whose file names no masks (59 models: a sweatshirt with 52 colours, cargo shorts, utility pants, track pants, blazers):
  // nothing told the figure what lies under it, so skin and trousers came through in big patches. It lies over the skin, and over the kinds under it
  // (stage3d-fit.js layers), by its kind; the legs inside trousers and shorts are hidden by their shape, as under a stand-in. Only what hangs on the
  // body, at least so high (metres): small things that sit on the skin stay as they are
  const NO_MASK = 0.3;
  function highOf(obj) { let lo = Infinity, hi = -Infinity; obj.traverse(o => { const g = o.isMesh && o.geometry; if (!g) return; if (!g.boundingBox) g.computeBoundingBox(); if (g.boundingBox) { lo = Math.min(lo, g.boundingBox.min.y); hi = Math.max(hi, g.boundingBox.max.y); } }); return hi - lo; }
  const ON_SKIN = new Set(['accessory', 'neck', 'bracelet', 'watch', 'hair', 'beard', 'brows', 'lashes']), SKIN_LAYER = 'b4d9d470';   // (the upper body's own)
  // the relaxed stand: the upper arm's direction (x outwards, y down, z forwards), the elbow's bend (inwards,
  // forwards), how far the shoulder drops and the share of the arm's turn the shoulder helpers take (share: the upper
  // arm's side, inner: the neck's side; with more there a T-shirt's collar stood up in two spikes, 2026-12-11 review); worked out on the
  // files' own skeletons (2026-12-10)
  const POSES = {relaxed: {arm: [0.25, -1, 0.05], fore: [0.08, 0.3], clav: 0, share: 0.5, inner: 0}};

  // ---- the import map three.js's modules need ('three', 'three/addons/'), and viewer3d.js's own path to the
  // meshopt decoder (it sits beside Save Garage's ui/ as ./vendor/...; here it is ../vendor/...), so viewer3d.js
  // stays byte for byte as Save Garage wrote it. Added now, before any module is loaded (an import map added later
  // is ignored by older Chromium).
  (function importMap() {
    const have = [...document.querySelectorAll('script[type="importmap"]')].some(s => /"three"/.test(s.textContent));
    if (have) return;
    const s = document.createElement('script');
    s.type = 'importmap';
    s.dataset.stage3d = '1';
    s.textContent = JSON.stringify({imports: {
      three: BASE + 'vendor/three/build/three.module.min.js',
      'three/addons/': BASE + 'vendor/three/examples/jsm/',
      [BASE + 'sg3d/vendor/meshoptimizer/']: BASE + 'vendor/meshoptimizer/'}});
    (document.head || document.documentElement).append(s);
  })();

  // ---- words (ui/stage3d.locales.js; English when a language or a word is missing)
  function pageLang() {
    try { const l = localStorage.getItem('gta6-save-editor.language'); if (l) return l; } catch { /* storage off */ }
    return document.documentElement.lang || 'en';
  }
  function words(lang) {
    const all = window.STAGE3D_COPY || {}, en = all.en || {};
    return Object.assign({}, en, all[lang || pageLang()] || {});
  }
  const fill = (s, o) => String(s || '').replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));

  // ---- the switch
  function enabled() { try { return localStorage.getItem(KEY) === '1'; } catch { return false; } }
  // the user's own choice: true (on), false (turned off), null (never chosen: the page's default decides)
  function choice() { try { const v = localStorage.getItem(KEY); return v === '1' ? true : v === '0' ? false : null; } catch { return null; } }
  function setEnabled(on) {
    try { localStorage.setItem(KEY, on ? '1' : '0'); } catch { /* this page only */ }
    window.dispatchEvent(new CustomEvent('stage3d-consent', {detail: {on: !!on}}));
  }
  function switchEl({lang} = {}) {
    style();
    const W = words(lang), label = document.createElement('label');
    label.className = 's3d-switch';
    const box = document.createElement('input');
    box.type = 'checkbox'; box.setAttribute('role', 'switch'); box.checked = enabled();
    box.addEventListener('change', () => setEnabled(box.checked));
    const knob = document.createElement('span'); knob.className = 's3d-knob'; knob.setAttribute('aria-hidden', 'true');
    const text = document.createElement('span'); text.className = 's3d-switch-text';
    const t1 = document.createElement('b'); t1.textContent = W.switchLabel;
    const t2 = document.createElement('small'); t2.textContent = W.switchNote;
    text.append(t1, t2);
    label.append(box, knob, text);
    return label;
  }

  // ---- the view settings (2026-12-11), kept in this browser
  const VKEY = 'astra.stage3d.view';
  // the heavy shape is not offered (2026-12-11 review): the clothes, made for the story's own body, tear open on it
  const CHOICES = {light: ['studio', 'soft', 'neon'], quality: ['normal', 'sharp'], shape: ['', 'thin', 'regular', 'toned', 'muscle']};
  function viewSettings() {
    let j = null;
    try { j = JSON.parse(localStorage.getItem(VKEY) || 'null'); } catch { /* storage off, or not ours */ }
    return cleanSettings(j, {room: null, light: 'studio', quality: 'normal', shape: ''});   // room null: never chosen
  }
  function saveSettings(x) { try { localStorage.setItem(VKEY, JSON.stringify(x)); } catch { /* this page only */ } }
  function cleanSettings(x, was) {
    const out = Object.assign({}, was);
    if (x && typeof x === 'object') {
      if (typeof x.room === 'boolean') out.room = x.room;
      for (const k of Object.keys(CHOICES)) if (CHOICES[k].includes(x[k])) out[k] = x[k];
    }
    return out;
  }

  // ---- styles, once
  function style() {
    if (document.getElementById('s3d-style')) return;
    const s = document.createElement('style');
    s.id = 's3d-style';
    s.textContent = `
.s3d{position:relative;width:100%;height:100%;min-height:320px;overflow:hidden;border-radius:inherit;outline:none;
  background:radial-gradient(120% 85% at 50% 38%,#3a2c52 0%,#1c1430 46%,#0c0818 100%);touch-action:none;user-select:none}
.s3d::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(130% 100% at 50% 45%,transparent 55%,rgba(4,2,10,.55) 100%)}
.s3d:focus-visible{box-shadow:inset 0 0 0 2px rgba(43,228,240,.7)}
.s3d-canvas{position:absolute;inset:0;opacity:0;transition:opacity .5s ease}
.s3d-canvas .s3d-shot{position:absolute;inset:0;pointer-events:none}
.s3d.has-room .s3d-canvas{opacity:1}
.s3d-canvas canvas{display:block;width:100%!important;height:100%!important;cursor:grab}
.s3d-canvas canvas:active{cursor:grabbing}
.s3d.is-shown .s3d-canvas{opacity:1}
.s3d-veil{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none;transition:opacity .35s ease;z-index:2}
.s3d.is-shown .s3d-veil{opacity:0}
.s3d.is-shown:not(.is-busy) .s3d-veil{visibility:hidden;transition:opacity .35s ease,visibility 0s .35s}
.s3d-ring{width:54px;height:54px;border-radius:50%;border:2px solid rgba(255,255,255,.08);border-top-color:#ff8a55;
  border-right-color:#ff2e88;animation:s3dspin 1s linear infinite}
.s3d-veil p{margin:14px 0 0;font:500 12px/1.4 system-ui,sans-serif;color:rgba(255,245,250,.72);text-align:center}
@keyframes s3dspin{to{transform:rotate(360deg)}}
.s3d-wait{position:absolute;left:50%;top:16px;width:20px;height:20px;margin-left:-10px;border-radius:50%;z-index:3;pointer-events:none;
  border:2px solid rgba(255,255,255,.16);border-top-color:#ff8a55;border-right-color:#ff2e88;opacity:0;transition:opacity .2s ease}
.s3d.is-shown.is-slow .s3d-wait{opacity:1;animation:s3dspin .9s linear infinite}
.s3d-bar{position:absolute;left:0;right:0;bottom:0;height:2px;z-index:3;opacity:0;transition:opacity .3s ease}
.s3d-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff2e88,#ff8a55 55%,#2be4f0);
  transition:width .25s ease}
.s3d.is-slow .s3d-bar{opacity:1}
.s3d-cams{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);display:flex;justify-content:center;gap:6px;z-index:4;box-sizing:border-box;
  width:max-content;max-width:calc(100% - 16px);opacity:0;transition:opacity .4s ease}
.s3d.is-shown .s3d-cams,.s3d.is-shown .s3d-top{opacity:1}
.s3d-cams button,.s3d-top button,.s3d-set button{all:unset;box-sizing:border-box;cursor:pointer;font-family:inherit;-webkit-tap-highlight-color:transparent}
.s3d-cams button{flex:0 1 auto;width:80px;min-width:0;height:66px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;padding:0 6px;border-radius:16px;
  font-size:12.5px;font-weight:700;line-height:1;white-space:nowrap;color:rgba(255,242,250,.86);touch-action:manipulation;
  background:linear-gradient(180deg,rgba(52,30,74,.82),rgba(22,11,40,.88));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.13),inset 0 0 0 1px rgba(255,255,255,.07),0 3px 0 rgba(6,2,16,.75),0 12px 22px -12px rgba(0,0,0,.9);
  transition:transform .12s ease,box-shadow .12s ease,background .2s ease,color .2s ease}
.s3d-cams button svg{display:block;width:24px;height:24px;flex:none}
.s3d-cams button.is-turn{width:60px}
.s3d-cams button:hover{color:#fff;background:linear-gradient(180deg,rgba(74,42,102,.9),rgba(34,17,58,.92))}
.s3d-cams button:active,.s3d-cams button.is-held{transform:translateY(3px);box-shadow:inset 0 2px 7px rgba(0,0,0,.55),inset 0 0 0 1px rgba(255,255,255,.06),0 0 0 rgba(6,2,16,.75)}
.s3d-cams button[aria-pressed="true"]{color:#fff;background:linear-gradient(135deg,#ff2e88,#ff7a45);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 3px 0 #8f1c4c,0 10px 26px -8px rgba(255,62,120,.75)}
.s3d-cams button[aria-pressed="true"]:active{box-shadow:inset 0 2px 8px rgba(90,0,40,.6),0 0 0 #8f1c4c}
.s3d-cams button:focus-visible,.s3d-top button:focus-visible,.s3d-set button:focus-visible{outline:2px solid #2be4f0;outline-offset:2px}
.s3d-top{position:absolute;right:12px;top:12px;z-index:5;display:flex;gap:8px;opacity:0;transition:opacity .4s ease}
.s3d-top button{height:42px;display:flex;align-items:center;gap:8px;padding:0 14px;border-radius:999px;font-size:13px;font-weight:700;line-height:1;white-space:nowrap;color:rgba(255,242,250,.9);
  background:rgba(22,11,40,.8);box-shadow:inset 0 1px 0 rgba(255,255,255,.12),inset 0 0 0 1px rgba(255,255,255,.08),0 10px 22px -12px rgba(0,0,0,.9);transition:background .2s ease,transform .12s ease}
.s3d-top button:hover{background:rgba(58,32,84,.9);color:#fff}
.s3d-top button:active{transform:scale(.96)}
.s3d-top svg{width:19px;height:19px;display:block;flex:none}
.s3d-top button[aria-expanded="true"]{background:linear-gradient(135deg,#ff2e88,#ff7a45);color:#fff}
.s3d-top button[aria-expanded="true"] .s3d-x{display:block}
.s3d-tog{position:relative;flex:none;width:30px;height:18px;border-radius:999px;background:rgba(255,255,255,.2);transition:background .2s ease}
.s3d-tog::after{content:"";position:absolute;left:3px;top:3px;width:12px;height:12px;border-radius:50%;background:#fff;transition:transform .2s ease}
[aria-checked="true"]>.s3d-tog{background:linear-gradient(100deg,#ff2e88,#ff7a45)}
[aria-checked="true"]>.s3d-tog::after{transform:translateX(12px)}
.s3d-set{position:absolute;right:12px;top:62px;z-index:6;box-sizing:border-box;width:min(316px,calc(100% - 24px));max-height:calc(100% - 74px);overflow:auto;padding:16px;border-radius:20px;
  display:flex;flex-direction:column;gap:15px;color:#fff4fb;background:linear-gradient(180deg,rgba(38,20,60,.97),rgba(18,9,34,.97));
  box-shadow:inset 0 1px 0 rgba(255,255,255,.12),inset 0 0 0 1px rgba(255,90,150,.28),0 30px 60px -20px rgba(0,0,0,.95);animation:s3dpop .18s ease-out;scrollbar-width:thin}
.s3d-set[hidden]{display:none}
@keyframes s3dpop{from{opacity:0;transform:translateY(-8px) scale(.98)}to{opacity:1;transform:none}}
.s3d-set h6{all:unset;display:block;margin:0 0 8px;font-size:12.5px;font-weight:700;line-height:1.2;color:rgba(255,236,247,.74)}
.s3d-seg{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:4px;padding:4px;border-radius:14px;background:rgba(0,0,0,.34);box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.s3d-seg.is-wrap{grid-auto-flow:row;grid-template-columns:repeat(3,minmax(0,1fr))}
.s3d-set .s3d-seg button{min-height:40px;padding:0 6px;border-radius:11px;text-align:center;font-size:13px;font-weight:700;line-height:1.15;color:rgba(255,240,249,.8);transition:background .2s ease,transform .12s ease}
.s3d-set .s3d-seg button:hover{background:rgba(255,255,255,.08);color:#fff}
.s3d-set .s3d-seg button:active{transform:scale(.96)}
.s3d-set .s3d-seg button[aria-pressed="true"]{color:#fff;background:linear-gradient(135deg,#ff2e88,#ff7a45);box-shadow:inset 0 1px 0 rgba(255,255,255,.3),0 6px 16px -8px rgba(255,62,120,.8)}
.s3d-set small{display:block;margin-top:8px;font-size:12px;line-height:1.4;color:rgba(255,236,247,.6)}
.s3d-set .s3d-line{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:42px;font-size:13.5px;font-weight:700}
.s3d.is-narrow .s3d-cams{gap:4px;bottom:8px}
.s3d.is-narrow .s3d-cams button{height:58px;font-size:10.5px;padding:0 2px;border-radius:13px;gap:5px;width:64px}
.s3d.is-narrow .s3d-cams button.is-turn{width:46px}
.s3d.is-narrow .s3d-cams button svg{width:21px;height:21px}
.s3d.is-narrow .s3d-hint{bottom:73px;padding:6px 10px;font-size:11px;line-height:1.25;box-sizing:border-box;width:max-content;max-width:calc(100% - 16px);white-space:normal;text-align:center}
.s3d.is-tiny .s3d-cams{gap:3px;max-width:calc(100% - 10px)}
.s3d.is-tiny .s3d-cams button{font-size:10px;padding:0}
.s3d.is-tiny .s3d-cams button.is-turn{width:36px}
.s3d.is-narrow .s3d-note{font-size:11px;padding:6px 9px;max-width:calc(50% - 60px);box-sizing:border-box}
.s3d.is-narrow .s3d-top button{padding:0 11px}
.s3d.is-narrow .s3d-top button b{display:none}
.s3d-top button b{font-weight:700}
.s3d-note{position:absolute;left:12px;top:12px;z-index:3;font-weight:500;font-size:12px;line-height:1.35;color:rgba(255,245,250,.82);
  pointer-events:none;max-width:calc(100% - 250px);padding:7px 11px;border-radius:10px;background:rgba(13,7,26,.62)}
.s3d-top.s3d-tl{right:auto;left:12px}
.s3d.has-big .s3d-note{top:62px}
.s3d-full{position:fixed;inset:0;box-sizing:border-box;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;overflow:hidden;
  color:#fff4fb;background:#0c0818;animation:s3dpop .18s ease-out}
.s3d-full::backdrop{background:rgba(4,2,10,.82)}
html:has(dialog.s3d-full[open]){overflow:hidden;scrollbar-gutter:auto}
.s3d.is-big .s3d-tl{opacity:1}
.s3d.is-big .s3d-top button.s3d-bigb{color:#fff;background:linear-gradient(135deg,#ff2e88,#ff7a45)}
@media (prefers-reduced-motion:reduce){.s3d-full{animation:none}}
.s3d-note:empty{display:none}
.s3d-credit{position:absolute;right:12px;bottom:104px;z-index:3;font:500 10.5px/1.3 system-ui,sans-serif;
  color:rgba(255,245,250,.45);pointer-events:none}
.s3d-hint{position:absolute;left:50%;bottom:108px;transform:translateX(-50%);z-index:3;font-size:12px;line-height:1;font-weight:500;white-space:nowrap;
  color:rgba(255,245,250,.74);pointer-events:none;opacity:0;transition:opacity .6s ease;padding:7px 12px;border-radius:999px;background:rgba(13,7,26,.5)}
.s3d.is-shown .s3d-hint:not(.is-gone){opacity:1}
.s3d-hint.is-gone{opacity:0}
.s3d-is-failed > .s3d{display:none}
.s3d-switch{display:inline-flex;align-items:flex-start;gap:10px;cursor:pointer;font:500 13px/1.35 system-ui,sans-serif;color:inherit}
.s3d-switch input{position:absolute;opacity:0;width:1px;height:1px}
.s3d-knob{flex:none;position:relative;width:34px;height:20px;margin-top:1px;border-radius:999px;background:rgba(255,255,255,.16);
  transition:background .2s ease}
.s3d-knob::after{content:"";position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:#fff;
  transition:transform .2s ease}
.s3d-switch input:checked + .s3d-knob{background:linear-gradient(100deg,#ff2e88,#ff7a45)}
.s3d-switch input:checked + .s3d-knob::after{transform:translateX(14px)}
.s3d-switch input:focus-visible + .s3d-knob{box-shadow:0 0 0 2px rgba(43,228,240,.8)}
.s3d-switch-text{display:flex;flex-direction:column;gap:2px}
.s3d-switch-text small{opacity:.7;font-size:11.5px}
@media (prefers-reduced-motion: reduce){.s3d-ring{animation-duration:3s}.s3d-canvas,.s3d-veil{transition:none}.s3d-cams button,.s3d-set{transition:none!important;animation:none}}`;
    document.head.append(s);
  }

  // ---- modules, imported the first time a stage is mounted
  let MODS = null;
  function modules() {
    return MODS ||= Promise.all([import('three'), import(BASE + 'sg3d/viewer3d.js')])
      .then(([THREE, V]) => ({THREE, V}))
      .catch(e => { MODS = null; throw Object.assign(new Error('module'), {code: 'module', cause: e}); });
  }

  // ---- the server: the index of a character, and model bytes (kept for this page, newest last)
  const shapes = new Map();                     // 'who/shape' -> a body shape's numbers
  const indexes = new Map(), bytesKept = new Map(), indexLoaded = new Map();   // indexLoaded: who -> index, for isSimilar
  let kept = 0;
  function failure(code, extra) { return Object.assign(new Error(code), {code}, extra || {}); }
  // 2026-12-11 review: at most NET.max requests to /api/stage3d at a time. The browser keeps 6 connections to this
  // editor, and the page's own state poll and clicks need the rest (with all 6 busy the page went 'offline' and, after
  // 10 minutes without a state poll, the editor closed itself). Each request has a time limit (NET.ms: the engine's
  // own limit for one download and one read, 120 + 30 s) and keeps its place until its answer is read. A request whose
  // caller gave up (its signal) leaves the queue without being sent. No AbortSignal.any or .timeout needed.
  // 2026-12-27 (the owner: "Can't load in 3D right now ... I'm getting on many"; a press on Try again a moment later brought them): a piece whose
  // site is busy or slow at this moment is asked for again by the stage itself, later ms after each try, as long as that look is on
  const NET = {max: 3, ms: 150000, later: [4000, 12000, 30000, 60000]};             // the page test sets short times
  const NO_USE = /stage3d_(denied|redirect|type|encoding|too_large|address)/;      // its site says no, or sends what can't be used: asking again changes nothing
  const TURN = Symbol('asked again');           // setLook's own later tries of the same look: how many there were
  const netWait = [];
  let netOpen = 0;
  const aborted = () => Object.assign(new Error('aborted'), {name: 'AbortError'});
  function netPlace(signal, first) {
    if (signal && signal.aborted) return Promise.reject(aborted());
    if (netOpen < NET.max) { netOpen++; return Promise.resolve(); }
    return new Promise((resolve, reject) => {
      const w = {resolve, signal, gone: () => { const i = netWait.indexOf(w); if (i >= 0) netWait.splice(i, 1); reject(aborted()); }};
      if (signal) signal.addEventListener('abort', w.gone, {once: true});
      if (first) netWait.unshift(w); else netWait.push(w);
    });
  }
  function netLeave() {
    const w = netWait.shift();
    if (!w) { netOpen--; return; }
    if (w.signal) w.signal.removeEventListener('abort', w.gone);
    w.resolve();                                // the place goes to the next one waiting
  }
  // how: 'json' or 'arrayBuffer' (the answer, read); first: ahead of the others waiting (a body)
  async function api(path, signal, how, first) {
    await netPlace(signal, first);
    const ctl = new AbortController(), stop = () => ctl.abort(), timer = setTimeout(stop, NET.ms);
    if (signal) signal.addEventListener('abort', stop, {once: true});
    try {
      let r;
      try {
        if (signal && signal.aborted) throw aborted();
        r = await fetch(API + path, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store', signal: ctl.signal});
        if (r.ok) return await r[how]();
      } catch (e) {
        if (signal && signal.aborted) throw aborted();
        if (e && e.name === 'SyntaxError') throw failure('bad');
        throw failure('offline');               // no answer, a broken one, or none within NET.ms
      }
      let code = '';
      try { code = (await r.json()).error || ''; } catch { /* not ours */ }
      throw failure(r.status === 403 ? 'blocked' : /stage3d_(unknown|missing)/.test(code) ? 'none'
        : /stage3d_bad/.test(code) ? 'bad' : 'offline', {status: r.status, error: code});
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', stop);
      netLeave();
    }
  }
  async function charIndex(who, signal) {
    if (!indexes.has(who)) {
      const p = api('index/' + who, signal, 'json').then(j => {
        if (!j || j.format !== 'astra-stage3d/1' || j.who !== who || !j.base || !j.items) throw failure('bad');
        indexLoaded.set(who, j);
        return j;
      });
      indexes.set(who, p);
      p.catch(() => indexes.delete(who));
    }
    return indexes.get(who);
  }
  // 2.1.11 NPC clothes (Trial; the owner, 2026-12-19: "make the 3D like of the jeans on him ... Make him fit him"): a piece only
  // the game's other people wear (Dook's jeans C3EEC7E4 ...) that Save Garage's index has no entry for is drawn with one of HIS
  // items ui/npcwear-art.js names for it (window.NpcWearArt.d3[who][kit], tools/gen_npcwear_art.py): another colour of the same
  // model, else the nearest model of its kind; the first of them this index has. Its own colour (tint) where that item takes a
  // colour; same false: it counts as a similar model (the page says so). The file comes from his server like any other piece.
  // 2026-12-23 a piece whose file has neither a picture nor a colour (Save Garage's stand-in model for Jason's Tactical Cargos (Earthy
  // Green) aae07af0) was drawn plain white: it takes the colour its name says, the first one named ("Black & White" -> black), else stays as it is
  const COLOURS = {black: [28, 28, 30], white: [226, 226, 222], gray: [120, 120, 122], grey: [120, 120, 122], charcoal: [55, 55, 58], silver: [190, 190, 195],
    green: [74, 92, 52], olive: [86, 86, 42], khaki: [150, 136, 96], camo: [92, 96, 66], brown: [92, 62, 42], tan: [172, 132, 92], beige: [204, 184, 152],
    cream: [232, 222, 196], sand: [192, 172, 132], red: [160, 32, 36], burgundy: [96, 26, 36], maroon: [96, 26, 36], pink: [222, 152, 172], orange: [212, 112, 42],
    yellow: [222, 192, 52], gold: [202, 162, 72], blue: [42, 72, 142], navy: [26, 36, 72], denim: [72, 96, 132], teal: [32, 122, 122], purple: [102, 52, 122]};
  function nameTint(name) {
    const m = /\(([^)]*)\)\s*$/.exec(String(name || '')), words = (m ? m[1] : '').toLowerCase().split(/[^a-z]+/);
    const i = words.findIndex(w => hasKey(COLOURS, w)); if (i < 0) return null;
    const pre = words.slice(Math.max(0, i - 2), i), c = COLOURS[words[i]].slice();
    if (pre.some(w => w === 'light' || w === 'pale' || w === 'pastel')) for (let k = 0; k < 3; k++) c[k] = Math.round(c[k] + (255 - c[k]) * 0.4);
    if (pre.some(w => w === 'dark' || w === 'deep')) for (let k = 0; k < 3; k++) c[k] = Math.round(c[k] * 0.6);
    return c;
  }
  const unpainted = obj => { let any = false, bare = true; obj.traverse(o => { if (!o.isMesh || o.isLineSegments2) return; any = true; for (const m of [].concat(o.material || [])) if (m && (m.map || (m.color && (m.color.r < 0.98 || m.color.g < 0.98 || m.color.b < 0.98)))) bare = false; }); return any && bare; };
  const hasKey = (o, k) => !!o && typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k);
  const rgbOk = t => Array.isArray(t) && t.length === 3 && t.every(v => Number.isInteger(v) && v >= 0 && v < 256);
  function npcWear(j, who, id) {
    const A = window.NpcWearArt, d = A && A.d3 && hasKey(A.d3, who) ? A.d3[who] : null, x = hasKey(d, id) ? d[id] : null;
    if (!x || !Array.isArray(x.use)) return null;
    for (const u of x.use.slice(0, 8)) {
      const g = hasKey(j.items, u) ? j.items[u] : null;
      if (!g || g.hair === true || g.similar === true) continue;
      return Object.assign({}, g, {tint: Array.isArray(g.tint) && rgbOk(x.tint) ? x.tint.slice() : g.tint, similar: x.same !== true, wear: u});
    }
    return null;
  }
  // a piece of index j by its item id: the index's own entry, else an NPC clothes piece's (npcWear), else null
  function itemOf(j, who, id) {
    if (!j || !j.items || !id) return null;
    const g = hasKey(j.items, id) ? j.items[id] : null, M = window.Stage3DMore;                    // 2026-12-24 (ui/stage3d-more.js)
    // the index has one model per item: its basic version, or only a similar one. A version of the list that looks different is drawn with its own shape
    if (g && M && (g.similar === true || (M.other && M.other(id)))) { const x = M.item(who, id); if (x) return x; }
    return g || (M ? M.item(who, id) : null) || npcWear(j, who, id);                               // (the piece itself before a similar one of the index)
  }
  // 2026-12-24 the figure's other shapes (ui/stage3d-more.js, loaded from here): 'more:<name>' files come through more/shape/
  const pathOf = file => (String(file).startsWith('more:') ? 'more/shape/' + String(file).slice(5).split('#')[0] : 'file/' + String(file).split('#')[0]);   // (# colour key: page side only)
  // 2026-12-24 a shape of the list that Save Garage has under another kit's id: its file by the mesh at the end of the name (..._<mesh16>[.n1].glb),
  // in the character's own index first, then the other one's when it is loaded. null: none
  const meshMaps = new WeakMap();
  function sgMesh(mesh, who) {
    if (!/^[0-9a-f]{16}$/.test(String(mesh || ''))) return null;
    for (const w of [who, ...WHO.filter(x => x !== who)]) {
      const j = indexLoaded.get(w);
      if (!j || !j.items) continue;
      let m = meshMaps.get(j);
      if (!m) {
        m = new Map();
        for (const g of Object.values(j.items)) { const f = g && g.src && g.src.web && String(g.src.web.file || ''), hit = f && /[_/]([0-9a-f]{16})(?:\.n1)?\.glb$/.exec(f); if (hit && g.hair !== true && !m.has(hit[1])) m.set(hit[1], g); }
        meshMaps.set(j, m);
      }
      if (m.has(mesh)) return m.get(mesh);
    }
    return null;
  }
  (function moreScript() {
    try {
      if (window.Stage3DMore || typeof document === 'undefined' || document.querySelector('script[data-s3d-more]')) return;
      const me = document.currentScript, s = document.createElement('script');
      s.src = new URL('stage3d-more.js', (me && me.src) || document.baseURI).href; s.defer = true; s.dataset.s3dMore = '1';
      (document.head || document.documentElement).append(s);
    } catch { /* a page without it: the index's pieces only */ }
  })();
  const moreReady = () => (window.Stage3DMore ? window.Stage3DMore.ready().catch(() => null) : null);
  // a body shape's numbers (Save Garage's "poses", through the editor's server), or null when it can't be had
  async function shapeOf(who, name, signal) {
    if (!name) return null;
    const key = who + '/' + name;
    if (!shapes.has(key)) {
      const idx = await charIndex(who, signal);
      if (!(idx.shapes || []).includes(name)) return null;
      const j = await api('shape/' + key, signal, 'json');
      if (!j || !j.bones) return null;
      shapes.set(key, j);
    }
    return shapes.get(key);
  }
  let aheadOn = null;                           // (2026-12-24 Stage3D.ahead: one at a time) {file, ctl}
  const ahead = new Map();   // 2026-12-23 the files prepare() is fetching: a figure asking for one meanwhile waits for it (it was fetched twice)
  async function bytesOf(file, stats, signal, first, head) {      // head: the signal of a head start (ahead), which a press on another piece stops
    const hit = bytesKept.get(file);
    if (hit) { bytesKept.delete(file); bytesKept.set(file, hit); return hit; }
    if (signal && ahead.has(file)) { try { const b = await ahead.get(file); if (b) { if (signal.aborted) throw aborted(); return b; } } catch { if (signal.aborted) throw aborted(); } }
    if (!signal) { const p = api(pathOf(file), head || null, 'arrayBuffer', first); ahead.set(file, p); p.then(() => ahead.delete(file), () => ahead.delete(file)); }
    const buf = await (!signal && ahead.get(file) || api(pathOf(file), signal, 'arrayBuffer', first));
    stats.bytes += buf.byteLength;
    if (buf.byteLength <= BYTES_KEEP / 4) {
      bytesKept.set(file, buf); kept += buf.byteLength;
      for (const [k, b] of bytesKept) { if (kept <= BYTES_KEEP) break; bytesKept.delete(k); kept -= b.byteLength; }
    }
    return buf;
  }
  // viewer3d.js opens {url} with a plain fetch (no header): the stage fetches the bytes itself (with X-Stage3D) and
  // gives the viewer an ArrayBuffer marked meshopt, which viewer3d's open() takes as is (fetchModel) and parses with
  // the meshopt decoder (parse(buf, {meshopt: !!src.meshopt}))
  const asSrc = buf => Object.assign(buf, {meshopt: true});

  // ---- 2026-12-17 (the Look builder, Trial): the look of another person on the figure. Save Garage hosts the whole look of
  // each of the game's other people its Character looks know (npc/index.json): per character and look id, that look's own
  // base (head, eyes, teeth, body skin, every joint) and its default hair. In the game such a look replaces the face, the
  // hair and the body together, so the stage draws that base and hair in place of the player's and binds the clothes to the
  // same skeleton. Through this editor's server: GET /api/stage3d/npc/<who> (checked there; the files through file/, only
  // those that index names). Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage), GPL-3.0 with the
  // additional terms in NOTICE-SaveGarage: readNpc, charFor and underSkin are its ui/wardrobe/viewer-npc.js (1.61.0)
  // readIndex, charFor and underSkin, on the editor's answer.
  const NPC_ID = /^[a-z0-9_]{1,64}$/;
  const NPC_FILE = /^(?!.*\.\.)npc\/(?:hd\/)?(lucia|jason)\/[A-Za-z0-9_][A-Za-z0-9_.-]{0,160}\.glb$/;
  const NPC_MOST = 4000;                         // looks of one character at most (the server's NPC_LOOKS)
  const SKIN_SLOTS = {upper: 'body upper', lower: 'body lower'};   // the outfit's body skin pieces a whole skin stands for
  const NPC_OFF = Symbol('npc off');            // setLook's own second try: the player's own model this time
  const npcIndexes = new Map(), npcLoaded = new Map(), npcBad = new Map();   // who -> Promise<Map>; who -> Map; 'who/id' -> ms
  // the editor's answer read and checked again: Map id -> {hash, kind, base: {web, hd}, hair: {web, roles, as, tones} | null, layers, skin}
  // (as: the site has next to nothing of this hair: the hairstyle drawn in its place, '' a shaved head, null: its own file;
  // tones: the real colours of the hair and beard where they are known, engine/stage3d.py tones);
  // null when it is not one
  function readNpc(j, who) {
    if (!j || typeof j !== 'object' || j.format !== 'astra-npc3d/1' || j.who !== who || !j.looks || typeof j.looks !== 'object' || Array.isArray(j.looks)) return null;
    const file = x => {
      const m = x && typeof x.file === 'string' ? NPC_FILE.exec(x.file) : null;
      return m && m[1] === who && Number.isInteger(x.bytes) && x.bytes > 0 ? {file: x.file, bytes: x.bytes} : null;
    };
    const out = new Map();
    for (const [id, x] of Object.entries(j.looks).slice(0, NPC_MOST)) {
      const web = NPC_ID.test(id) && x && typeof x === 'object' && x.base && typeof x.base === 'object' ? file(x.base.web) : null;
      if (!web) continue;
      const layers = {}, ml = x.layers && typeof x.layers === 'object' ? x.layers : {};
      for (const [g, l] of Object.entries(ml).slice(0, 64)) if (/^[0-9a-f]{16}$/.test(g) && typeof l === 'string' && /^[0-9a-f]{8}$/.test(l)) layers[g] = l;
      const hair = x.hair && typeof x.hair === 'object' ? file(x.hair.web) : null;
      out.set(id, {hash: typeof x.hash === 'string' && /^[0-9a-f]{8}$/.test(x.hash) ? x.hash : '',
        kind: typeof x.kind === 'string' && /^[a-z_]{1,24}$/.test(x.kind) ? x.kind : '',
        base: {web, hd: file(x.base.hd)}, hair: hair ? {web: hair, roles: Array.isArray(x.hair.roles) ? ROLES.filter(r => x.hair.roles.includes(r)) : ['hair'],
          as: typeof x.hair.as === 'string' && /^(?:[0-9a-f]{8})?$/.test(x.hair.as) ? x.hair.as : null, tones: tonesOf(x.hair.tones)} : null, layers,
        skin: [...new Set((Array.isArray(x.skin) ? x.skin : []).filter(r => typeof r === 'string' && Object.prototype.hasOwnProperty.call(SKIN_SLOTS, r)))]});
    }
    return out;
  }
  // one character's looks, loaded once and kept (an index the site doesn't have: an empty Map, kept too); any other
  // trouble is not kept, so it is asked again next time (the server keeps a failure a minute). No caller's signal: the index
  // is shared, a stage that goes away doesn't stop it for another
  function npcIndex(who) {
    if (!npcIndexes.has(who)) {
      const p = api('npc/' + who, null, 'json').then(j => {
        const m = readNpc(j, who);
        if (!m) throw failure('bad');
        npcLoaded.set(who, m);
        return m;
      }, e => {
        if (!(e && e.code === 'none')) throw e;
        const m = new Map();
        npcLoaded.set(who, m);
        return m;
      });
      npcIndexes.set(who, p);
      p.catch(() => { if (npcIndexes.get(who) === p) npcIndexes.delete(who); });
    }
    return npcIndexes.get(who);
  }
  // the character the stage draws (viewer-npc.js charFor): the player's index with the look's base, hair and mesh layers in
  // place; its clothes, their slots and the body shapes stay the player's (the same skeleton's bones). null: no such look
  function charFor(idx, n, id) {
    if (!idx || !n || !n.base || !n.base.web) return null;
    return Object.assign({}, idx, {base: {web: n.base.web, hd: n.base.hd || null}, hair: n.hair || null, layers: n.layers || {},
      skin: n.skin || [], npc: id || true});
  }
  // a piece the look's own whole body skin stands for (viewer-npc.js underSkin): the outfit's body skin of that part. The
  // index keeps no kind for a piece; its slot 'body upper' or 'body lower' is only ever a body part's
  const underSkin = (C, g) => !!(C && C.npc && Array.isArray(C.skin) && g && C.skin.some(r => SKIN_SLOTS[r] === g.slot));

  // ---- 2.1.3 another person's look on the player's own skeleton (the owner: "clothes on top of clothes, and they're not
  // fitting the dummy"). In the game a look is worn on the player's skeleton. Some looks' files carry another one: Lucia's
  // Arnica has eight skeletons, seven copies of the player's (SKEL_Head.1 ... .7) and, first, a child-sized one (its head bone
  // 65 cm under her head) that all her meshes are bound to, while all but her teeth are shaped for the player's body. The
  // stage bound the clothes, made for the player's skeleton, to the first bone of each name: every clothes bone was copied
  // with the player's measures under that skeleton's root, 42 cm too low (the cap on her chest, the hoodie at her hips), and
  // the relaxed arms turned her body around the child's joints (the body torn, holes). Here the look's meshes are bound to the
  // player's own skeleton instead, read from the player's base file (its node tree; the file the player's figure uses when it
  // is kept here). Each joint takes the player's bone of its name (a copy's ".n" left off), else that of its nearest bone above.
  // A mesh shaped for its own bind pose (Arnica's teeth, on the child's head) keeps its own inverse bind matrices and so comes
  // to the player's head; a mesh shaped for the player's body keeps its picture at rest exactly (its bind worked out again for
  // the new bones). Looks whose meshes fit their own skeleton as well as the player's (Vicki and 503 more of Lucia's 512, a
  // monster with its own build) are left exactly as they are. Measured on the files (scratch an/glb, 2026-12-17): Arnica's
  // body skin lies 0.49 m on average from its own bones, 0.05 m from the player's.
  const BONES_EPS = 1e-4;                       // metres (and matrix elements): two bones at rest in the same place
  // the JSON chunk of a GLB (node names, the node tree, the skins), or null
  function glbJson(buf) {
    try {
      if (!(buf instanceof ArrayBuffer) || buf.byteLength < 28) return null;
      const dv = new DataView(buf), n = dv.getUint32(12, true);
      if (dv.getUint32(0, true) !== 0x46546c67 || dv.getUint32(16, true) !== 0x4e4f534a || 20 + n > buf.byteLength) return null;
      const j = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, n)));
      return j && Array.isArray(j.nodes) && Array.isArray(j.skins) ? j : null;
    } catch { return null; }
  }
  const nums = (a, n) => Array.isArray(a) && a.length === n && a.every(Number.isFinite);
  // the player's skeleton from its base file: fresh bones (every joint of its skins and the nodes above them) under one group.
  // {holder, bones: name -> bone (the names GLTFLoader gives)} or null
  function skeletonFrom(THREE, P) {
    const nodes = P && Array.isArray(P.nodes) ? P.nodes : [], par = new Map(), keep = new Set(), joint = new Set(), made = new Map();
    nodes.forEach((x, i) => { for (const c of (x && Array.isArray(x.children) ? x.children : [])) if (Number.isInteger(c)) par.set(c, i); });
    for (const s of (P && Array.isArray(P.skins) ? P.skins : [])) for (const jn of (s && Array.isArray(s.joints) ? s.joints : [])) {
      if (!nodes[jn]) continue;
      joint.add(jn);
      for (let i = jn, n = 0; i != null && nodes[i] && !keep.has(i) && n < 4096; i = par.get(i), n++) keep.add(i);
    }
    const holder = new THREE.Group(), bones = new Map();
    holder.name = 's3d-player-bones';
    const make = (i, depth = 0) => {
      if (made.has(i)) return made.get(i);
      const x = nodes[i], o = joint.has(i) ? new THREE.Bone() : new THREE.Group(), up = par.get(i);
      o.name = THREE.PropertyBinding.sanitizeNodeName(String(x.name || ''));
      if (nums(x.matrix, 16)) new THREE.Matrix4().fromArray(x.matrix).decompose(o.position, o.quaternion, o.scale);
      else {
        if (nums(x.translation, 3)) o.position.fromArray(x.translation);
        if (nums(x.rotation, 4)) o.quaternion.fromArray(x.rotation).normalize();
        if (nums(x.scale, 3)) o.scale.fromArray(x.scale);
      }
      made.set(i, o);
      (up != null && keep.has(up) && depth < 4096 ? make(up, depth + 1) : holder).add(o);
      return o;
    };
    for (const i of keep) make(i);
    holder.traverse(o => { if (o.isBone && o.name && !bones.has(o.name)) bones.set(o.name, o); });
    return bones.has('SKEL_ROOT') ? {holder, bones} : null;
  }
  const nearM = (a, b) => a.elements.every((x, i) => Math.abs(x - b.elements[i]) < BONES_EPS);
  // the skinned meshes of obj onto bones (the player's, by name). json: obj's own file (its joints' names); restOf(bone): a
  // player bone's world matrix at rest; frame: obj's own space to the scene's (null: obj is in the scene). Answers how many
  // meshes were bound again: 0 when the player's skeleton fits them no better than their own (nothing is changed then)
  function rebind(THREE, obj, json, bones, restOf, frame) {
    const san = s => THREE.PropertyBinding.sanitizeNodeName(String(s || ''));
    const names = new Set((json && Array.isArray(json.nodes) ? json.nodes : []).map(x => x && x.name));
    const skins = json && Array.isArray(json.skins) ? json.skins : [], jobs = [];
    obj.updateMatrixWorld(true);
    obj.traverse(o => { if (o.isSkinnedMesh && o.skeleton && o.geometry && !o.userData.s3dStandIn) jobs.push({o}); });
    if (!jobs.length) return 0;
    const M = new THREE.Matrix4(), v = new THREE.Vector3(), q = new THREE.Vector3(), seen = new Map();
    const rest = restOf;
    restOf = c => { let m = seen.get(c); if (!m) seen.set(c, m = rest(c)); return m; };
    let fitOwn = 0, fitPlayer = 0, differ = false;
    for (const J of jobs) {
      const o = J.o, B = o.skeleton.bones, IB = o.skeleton.boneInverses;
      const sk = skins.find(s => s && Array.isArray(s.joints) && s.joints.length === B.length
        && s.joints.every((jn, k) => json.nodes[jn] && B[k] && B[k].name.startsWith(san(json.nodes[jn].name))));
      const orig = new Map(sk ? B.map((b, k) => [b, String(json.nodes[sk.joints[k]].name || '')]) : []);
      const playerOf = b => { const n = orig.has(b) ? orig.get(b) : b.name, m = /^(.+)\.\d+$/.exec(n); return bones.get(san(m && names.has(m[1]) ? m[1] : n)) || null; };
      J.W = B.map(b => (frame ? new THREE.Matrix4().multiplyMatrices(frame, b.matrixWorld) : b.matrixWorld.clone()));
      J.C = []; J.A = [];
      for (const b of B) {
        let a = b, c = playerOf(b);
        for (let n = 0; !c && a.parent && a.parent.isBone && n < 4096; n++) { a = a.parent; c = playerOf(a); }
        if (!c) { a = null; c = bones.get('SKEL_ROOT'); }
        J.C.push(c); J.A.push(a);
      }
      if (J.C.some((c, k) => !nearM(restOf(c), J.W[k]))) differ = true;
      // how far its vertices lie from their main bone: on its own bind pose, and drawn at rest by the player's bones
      const g = o.geometry, pos = g.getAttribute('position'), si = g.getAttribute('skinIndex'), sw = g.getAttribute('skinWeight');
      J.own = J.player = 0;
      if (pos && si && sw) for (let i = 0, step = Math.max(1, Math.floor(pos.count / 1500)); i < pos.count; i += step) {
        let k = 0, w = -1;
        for (let c = 0; c < 4; c++) { const x = sw.getComponent(i, c); if (x > w) { w = x; k = si.getComponent(i, c); } }
        if (!B[k] || !IB[k]) continue;
        v.fromBufferAttribute(pos, i).applyMatrix4(o.bindMatrix);
        J.own += v.distanceTo(q.setFromMatrixPosition(M.copy(IB[k]).invert()));
        v.applyMatrix4(M.multiplyMatrices(J.W[k], IB[k]));
        J.player += v.distanceTo(q.setFromMatrixPosition(restOf(J.C[k])));
      }
      fitOwn += J.own; fitPlayer += J.player;
    }
    // nothing to do: the player's bones are where the file's are, or the meshes are made for their own skeleton
    if (!differ || !(fitPlayer < fitOwn * 0.5)) return 0;
    const out = jobs.map(J => {
      const o = J.o, B = o.skeleton.bones, mine = J.own <= J.player * 1.25 + 1e-3;     // this mesh lies on its own bind pose
      return [o, new THREE.Skeleton(J.C, o.skeleton.boneInverses.map((m0, k) => {
        if (!mine) return new THREE.Matrix4().copy(restOf(J.C[k])).invert().multiply(J.W[k]).multiply(m0);
        const a = J.A[k];
        if (a === B[k]) return m0.clone();
        if (!a) return new THREE.Matrix4().copy(restOf(J.C[k])).invert().multiply(J.W[k]).multiply(m0);
        // a joint the player has not: it moves with its nearest bone above that the player has, as in the file
        const Wa = frame ? new THREE.Matrix4().multiplyMatrices(frame, a.matrixWorld) : a.matrixWorld.clone();
        return Wa.invert().multiply(J.W[k]).multiply(m0);
      }))];
    });
    for (const [o, s] of out) { const old = o.skeleton; o.bind(s, o.bindMatrix); try { old.dispose(); } catch { /* nothing kept */ } }
    return out.length;
  }
  // another person's look just loaded (viewer3d loadBase): its meshes onto the player's skeleton (P: the player's base file,
  // N: the look's), which then is the body's skeleton for the clothes, the pose and the body shapes. The look's own skeleton,
  // used by no mesh now, leaves the scene. Answers {bones} when the body was bound again, else null (nothing changed)
  function npcBones(THREE, v, P, N) {
    const base = v && v.base, root = base && base.root;
    if (!root || !P || !N) return null;
    const sk = skeletonFrom(THREE, P);
    if (!sk) return null;
    root.add(sk.holder);
    root.updateMatrixWorld(true);
    let n = 0;
    try { n = rebind(THREE, root, N, sk.bones, c => c.matrixWorld, null); } catch (e) { n = 0; try { console.warn('3D look:', e); } catch { /* no console */ } }
    if (!n) { root.remove(sk.holder); return null; }
    const bones = new Map(), rest = new Map();
    sk.holder.traverse(o => { if (o.isBone && o.name && !bones.has(o.name)) { bones.set(o.name, o); rest.set(o.name, [o.position.clone(), o.quaternion.clone(), o.scale.clone()]); } });
    base.bones = bones; base.rest = rest;
    const used = new Set();
    root.traverse(o => { if (o.isSkinnedMesh && o.skeleton) for (const b of o.skeleton.bones) used.add(b); });
    for (const c of [...root.children]) {
      if (c === sk.holder) continue;
      let keep = false;
      c.traverse(o => { if (o.isMesh || used.has(o)) keep = true; });
      if (!keep) root.remove(c);
    }
    return {bones};
  }
  // a player bone's world matrix at rest (the body may be posed): from the rest measures up to the first node that is no bone
  function restWorld(THREE, base, b) {
    const M = new THREE.Matrix4(), L = new THREE.Matrix4();
    let o = b;
    for (let n = 0; o && o.isBone && n < 4096; o = o.parent, n++) {
      const r = base.rest.get(o.name);
      if (r && base.bones.get(o.name) === o) L.compose(r[0], r[1], r[2]); else L.compose(o.position, o.quaternion, o.scale);
      M.premultiply(L);
    }
    if (o) { o.updateWorldMatrix(true, false); M.premultiply(o.matrixWorld); }
    return M;
  }
  // 2.1.11 (the owner: "Make him fit him ... work on it properly"): a piece whose file has no skin at all (Save Garage exports some
  // bracelets and rings as plain meshes, placed for the rest pose, arms out) stood in the air where the hand was before the arms
  // came down (seen: Dook's gold chain bracelet). It goes onto the arm bone nearest to it in the rest pose (SKEL_*_UpperArm,
  // Forearm, Hand, Finger..), keeping its place against that bone, so it follows the arm in every pose and body shape. A plain piece
  // that is not at an arm (glasses, a hat: the head does not move) stays where its file puts it. Answers the bone's name or ''
  const ARM_BONE = /^SKEL_[LR]_(?:UpperArm|Forearm|Hand|Finger\d\d)$/;
  function holdRigid(THREE, v, obj) {
    if (!v || !v.base || !obj || !obj.parent || obj.userData.s3dHeld) return '';
    let skinned = false;
    obj.traverse(o => { if (o.isSkinnedMesh) skinned = true; });
    if (skinned) return '';
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj, true);
    if (box.isEmpty()) return '';
    const c = box.getCenter(new THREE.Vector3()), reach = 0.12;   // its middle at most 12 cm from the joint: a wrist, a finger
    let best = null, near = Infinity;
    for (const [name, b] of v.base.bones) {
      if (!ARM_BONE.test(name)) continue;
      const d = new THREE.Vector3().setFromMatrixPosition(restWorld(THREE, v.base, b)).distanceTo(c);
      if (d < near) { near = d; best = b; }
    }
    if (!best || near > reach) return '';
    const local = restWorld(THREE, v.base, best).invert().multiply(obj.matrixWorld);
    obj.parent.remove(obj);
    best.add(obj);
    local.decompose(obj.position, obj.quaternion, obj.scale);
    obj.updateMatrixWorld(true);
    obj.userData.s3dHeld = best.name;
    return best.name;
  }

  // ---- 2.1.3 the hair and beard colour on the figure (the owner: "I'm changing colors. Nothing is working"). The game's hair
  // colours carry no RGB in its files; the page's dots are Save Garage's approximate tones (engine/sgx164/barber.py swatch: a
  // root tone, and a tip tone for highlights, a balayage or an ombre). Strand hair has a colour per point (the file's own,
  // darker at the root): each strand takes the tone instead, its light and dark kept (each point's brightness against the
  // hair's average, within TONE), the tip tone over the strand's outer half. Brows and lashes keep theirs; tone null: the
  // file's own colours again. Hair drawn as a mesh has no colour per point: it is left as it is and named (mesh true), so the
  // page never shows a colour the figure doesn't have. Answers {strands: pieces coloured, mesh}
  const TONE = {low: 0.2, high: 3, tipFrom: 0.35};
  const HEX6 = /^#[0-9a-f]{6}$/i;
  const toneOf = x => (Array.isArray(x) && HEX6.test(x[0] || '') ? [x[0].toLowerCase(), HEX6.test(x[1] || '') ? x[1].toLowerCase() : null] : null);
  const tonesOf = x => ({hair: toneOf(x && x.hair), beard: toneOf(x && x.beard)});
  function toneHair(THREE, root, tone, role = '') {          // role: only that part of a hair file (2026-12-22)
    const out = {strands: 0, mesh: false};
    const a = tone ? new THREE.Color(tone[0]) : null, b = tone && tone[1] ? new THREE.Color(tone[1]) : a, c = new THREE.Color();
    root.traverse(o => {
      if (role && o.isMesh && roleOf(o) !== role) return;
      const g = o.geometry, cs = o.isLineSegments2 && g && g.attributes && g.attributes.instanceColorStart;
      if (!cs && o.isMesh && window.Stage3DMore && window.Stage3DMore.dye && window.Stage3DMore.dye(THREE, o, tone)) { out.strands++; return; }      // (2026-12-24 the list's hair)
      if (!cs) {
        const named = /brow|lash/i.test(o.name || '');
        // 2026-12-25 strands with one colour for all of them (many of the barber's beards): the tone is that colour. The figure kept them dark brown
        const one = o.isLineSegments2 && (!named || role === 'brows') ? [].concat(o.material || []).filter(m => m && m.color && m.color.isColor && !m.vertexColors) : [];
        for (const m of one) { if (m.userData.s3dOwn === undefined) m.userData.s3dOwn = m.color.getHex(); if (a) m.color.copy(a); else m.color.setHex(m.userData.s3dOwn); }
        if (one.length) out.strands++; else if (o.isMesh && !o.isLineSegments2 && !named) out.mesh = true;
        return;
      }
      if (/brow|lash/i.test(o.name || '') && role !== 'brows' || !cs.data || !g.attributes.instanceStart) return;
      out.strands++;
      const key = tone ? tone.join() : '';
      if ((o.userData.s3dToneKey || '') === key) return;          // as it is already: nothing to send to the graphics card
      o.userData.s3dToneKey = key;
      const buf = cs.data, arr = buf.array, own = o.userData.s3dTone || (o.userData.s3dTone = arr.slice());
      if (!a) { arr.set(own); buf.needsUpdate = true; return; }
      const ps = g.attributes.instanceStart.data.array, n = Math.min(arr.length, ps.length) / 6, from = new Uint32Array(n), to = new Uint32Array(n);
      // the strands: a segment that starts where the last one ended goes on with it
      for (let k = 0, s = 0; k < n; k++) {
        if (k && (Math.abs(ps[k * 6] - ps[k * 6 - 3]) > 1e-6 || Math.abs(ps[k * 6 + 1] - ps[k * 6 - 2]) > 1e-6 || Math.abs(ps[k * 6 + 2] - ps[k * 6 - 1]) > 1e-6)) s = k;
        from[k] = s;
      }
      for (let k = n - 1, e = n; k >= 0; k--) { to[k] = e; if (from[k] === k) e = k; }
      let sum = 0;
      for (let i = 0; i + 2 < own.length; i += 3) sum += 0.2126 * own[i] + 0.7152 * own[i + 1] + 0.0722 * own[i + 2];
      const ref = sum / Math.max(1, own.length / 3) || 1;
      for (let k = 0; k < n; k++) {
        const len = Math.max(1, to[k] - from[k]), at = k - from[k];
        for (let e = 0; e < 2; e++) {
          const i = k * 6 + e * 3, lum = 0.2126 * own[i] + 0.7152 * own[i + 1] + 0.0722 * own[i + 2];
          const f = Math.min(TONE.high, Math.max(TONE.low, lum / ref)), t = (at + e) / len;
          const w = t <= TONE.tipFrom ? 0 : (t - TONE.tipFrom) / (1 - TONE.tipFrom);
          c.copy(a).lerp(b, w * w * (3 - 2 * w));
          arr[i] = c.r * f; arr[i + 1] = c.g * f; arr[i + 2] = c.b * f;
        }
      }
      buf.needsUpdate = true;
    });
    return out;
  }

  // 2026-12-22 the colour of a hair file's own hair as a tone (its average; toneHair keeps the light and dark of the strands it is put on)
  function ownTone(THREE, root, role = 'hair') {
    const a = [0, 0, 0];
    let n = 0;
    root.traverse(o => {
      const cs = o.isLineSegments2 && roleOf(o) === role && o.geometry && o.geometry.attributes.instanceColorStart, own = cs && cs.data && (o.userData.s3dTone || cs.data.array);
      for (let i = 0; own && i + 2 < own.length; i += 3, n++) for (let j = 0; j < 3; j++) a[j] += own[i + j];
    });
    return n ? ['#' + new THREE.Color(a[0] / n, a[1] / n, a[2] / n).getHexString(), null] : null;
  }
  // ... and of the brows (and of a beard whose colour nobody knows) beside it: white in the files of the people without a name, so there
  // they take the hair's colour, the brows a darker shade of it; the file's own in all others (null)
  function besideTone(THREE, root, role, hair) {
    const own = hair && ownTone(THREE, root, role), c = own && new THREE.Color(own[0]);
    if (!c || Math.min(c.r, c.g, c.b) < 0.5) return null;
    return role === 'brows' ? ['#' + new THREE.Color(hair[0]).multiplyScalar(0.45).getHexString(), null] : hair;
  }

  // ---- the faces of those people (Save Garage 1.61.0's npcfaces: thumbs/npc/<model hash>.webp), through GET
  // /api/stage3d/face/<hash>. An <img> can't send the X-Stage3D header the server asks for (and the server makes no exception
  // for one), so each picture comes like the models do and is handed out as a blob: URL of this page (kept in memory, never
  // written). faceUrl(hash) answers at once, for a page that draws its cards as text: the URL when the picture is here, else
  // '' (and asking starts its download); the pictures that came are told on window ('stage3d-faces' {hashes}, at most one
  // event every FACE.batch ms), so the page draws its cards again. face(hash): a Promise of the same answer. FACE.open download at
  // a time: the newest drawing of the page first (the cards on screen now), and in it the first card first (2026-12-23, seen live: the
  // top rows of Character Swap got theirs last); at most FACE.wait wait, of more the last cards of the oldest drawing are dropped (asked
  // again when drawn again). A face the site's list hasn't: '' for good; other trouble: '' and asked again after FACE.again ms
  const FACE = {open: 4, wait: 200, again: 60000, batch: 150};
  const faces = new Map(), faceQueue = [], faceNews = [];     // faces: hash -> {h, url (null: not known yet), p, resolve}
  let facesOpen = 0, faceTimer = 0, faceTurn = 0, faceTick = 0;      // faceTurn: one number for all asked in one go (one drawing of the page)
  const faceKey = hash => { const h = String(hash == null ? '' : hash).trim().toLowerCase().replace(/^0x/, ''); return /^[0-9a-f]{8}$/.test(h) ? h : ''; };
  function faceJob(h) {
    let job = faces.get(h);
    if (job) return job;
    if (!faceTick) faceTick = setTimeout(() => { faceTick = 0; faceTurn++; }, 0);
    job = {h, url: null, turn: faceTurn};
    job.p = new Promise(r => { job.resolve = r; });
    faces.set(h, job);
    faceQueue.push(job);
    while (faceQueue.length > FACE.wait) { const n = faceQueue.findIndex(x => x.turn !== faceQueue[0].turn); faceDone(faceQueue.splice((n < 0 ? faceQueue.length : n) - 1, 1)[0], '', 0); }
    faceNext();
    return job;
  }
  function faceUrl(hash) { const h = faceKey(hash); return h && enabled() ? faceJob(h).url || '' : ''; }
  function face(hash) { const h = faceKey(hash); return h && enabled() ? faceJob(h).p : Promise.resolve(''); }
  // ms: when a '' may be asked again (0 at once, -1 never)
  function faceDone(job, url, ms) {
    job.url = url;
    job.resolve(url);
    if (url) { faceNews.push(job.h); if (!faceTimer) faceTimer = setTimeout(faceTell, FACE.batch); return; }
    if (ms < 0) return;
    const drop = () => { if (faces.get(job.h) === job) faces.delete(job.h); };
    if (ms) setTimeout(drop, ms); else drop();
  }
  function faceTell() {
    faceTimer = 0;
    const hashes = faceNews.splice(0);
    if (hashes.length) { try { window.dispatchEvent(new CustomEvent('stage3d-faces', {detail: {hashes}})); } catch { /* no page */ } }
  }
  function faceNext() {
    while (facesOpen < FACE.open && faceQueue.length) {
      const last = faceQueue[faceQueue.length - 1].turn, [job] = faceQueue.splice(faceQueue.findIndex(x => x.turn === last), 1);
      facesOpen++;
      faceGet(job).finally(() => { facesOpen--; faceNext(); });
    }
  }
  // 2026-12-23 the hair on the small picture in the colour the game gives this person (ui/stage3d-hair.js face(): the pictures have the
  // hair files' default colour, black or white). Which look a picture is comes from the lists that are loaded (npcLooks); no list, no known
  // colour, no canvas or any trouble: the picture as it is
  function faceLook(h) {
    for (const who of WHO) for (const x of (npcLoaded.get(who) || new Map()).values()) if (x.hash === h && x.hair && x.hair.tones && (x.hair.tones.hair || x.hair.tones.beard)) return {tones: x.hair.tones, man: who === 'jason'};
    return null;
  }
  async function faceHair(h, blob) {
    try {
      if (npcIndexes.size) await Promise.allSettled([...npcIndexes.values()]);      // the lists on their way: they come first
      const x = faceLook(h), H = HAIR();
      if (!x || !H || !H.face || typeof OffscreenCanvas !== 'function' || typeof createImageBitmap !== 'function') return null;
      const im = await createImageBitmap(blob), w = im.width, k = im.height;
      if (!(w > 31 && k > 31 && w <= 512 && k <= 512)) return null;
      const c = new OffscreenCanvas(w, k), g = c.getContext('2d', {willReadFrequently: true});
      g.drawImage(im, 0, 0);
      const d = g.getImageData(0, 0, w, k);
      if (!H.face(d.data, w, k, x.tones, x.man)) return null;
      g.putImageData(d, 0, 0);
      const out = await c.convertToBlob({type: 'image/webp', quality: 0.9});
      return out && out.size > 0 ? out : null;
    } catch { return null; }
  }
  async function faceGet(job) {
    if (!enabled()) return faceDone(job, '', 0);
    try {
      const b = await api('face/' + job.h, null, 'blob');
      if (!b || !(b.size > 0) || !enabled()) return faceDone(job, '', 0);
      const c = await faceHair(job.h, b);
      if (!enabled()) return faceDone(job, '', 0);
      faceDone(job, URL.createObjectURL(c || b), 0);
    } catch (e) {
      faceDone(job, '', e && e.code === 'none' ? -1 : FACE.again);
    }
  }

  // ---- 2026-12-23 the eyes of others on the figure (the owner: "And what about the eyes? Like to change their eyes"). Each base file
  // (the player's, every look's) draws both eyes with ONE material, named '<drawing>/shader00_89a1cf72', whose colour map is the eye
  // picture (engine/look_parts.py eye3d: the Lucia look whose base file has the wanted picture, and its drawing). Every Jason file has
  // the same grey stand-in, so his eyes come from Lucia's files too (same game picture, EYES report). Only the picture is read from
  // that file (its JSON and the image's bytes; no meshes are made): kept here once per eye (512 x 512, about 1 MB each), the file
  // through the same server path and download queue as the looks (bytesOf). On the figure the own map is cloned with the new picture
  // in it (offset, repeat and the rest of the map stay the file's own); "Mine" or another face gives the own map back.
  const EYE = {mat: /\/shader00_89a1cf72$/, draw: /^[0-9a-f]{16}$/, most: 2048, tile: 64, crop: 0.5};
  const eyeOk = x => (x && typeof x === 'object' && typeof x.look === 'string' && NPC_ID.test(x.look) && typeof x.drawing === 'string' && EYE.draw.test(x.drawing)
    ? {look: x.look, drawing: x.drawing} : null);
  const eyeKey = x => x.look + '/' + x.drawing;
  const eyeSrcs = new Map(), eyeOwn = new WeakMap();      // 'look/drawing' -> Promise<{bitmap, w, h, source, url} | null>; material -> its own map
  // the eye picture of a base file's bytes: the image of the material named '<drawing>/...89a1cf72', as the browser decodes it for
  // three.js (GLTFLoader's ImageBitmapLoader: no flip, no premultiplied alpha). null when the file has none
  async function eyeImage(buf, drawing) {
    const j = glbJson(buf);
    if (!j || !Array.isArray(j.materials)) return null;
    const m = j.materials.find(x => x && typeof x.name === 'string' && x.name.startsWith(drawing + '/') && EYE.mat.test(x.name));
    const ti = m && m.pbrMetallicRoughness && m.pbrMetallicRoughness.baseColorTexture && m.pbrMetallicRoughness.baseColorTexture.index;
    const t = Number.isInteger(ti) && Array.isArray(j.textures) ? j.textures[ti] : null;
    const si = t && (Number.isInteger(t.source) ? t.source : t.extensions && t.extensions.EXT_texture_webp && t.extensions.EXT_texture_webp.source);
    const im = Number.isInteger(si) && Array.isArray(j.images) ? j.images[si] : null, bv = im && Number.isInteger(im.bufferView) && j.bufferViews[im.bufferView];
    if (!bv || bv.extensions || !/^image\/(webp|png|jpeg)$/.test(im.mimeType || '')) return null;
    const dv = new DataView(buf), at = 20 + dv.getUint32(12, true);                     // the BIN chunk after the JSON one
    if (at + 8 > buf.byteLength || dv.getUint32(at + 4, true) !== 0x004e4942) return null;
    const from = at + 8 + (bv.byteOffset || 0), len = bv.byteLength;
    if (!(len > 0) || from + len > Math.min(buf.byteLength, at + 8 + dv.getUint32(at, true))) return null;
    const bitmap = await createImageBitmap(new Blob([new Uint8Array(buf, from, len)], {type: im.mimeType}), {imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none'});
    if (!(bitmap.width > 0 && bitmap.width <= EYE.most && bitmap.height > 0 && bitmap.height <= EYE.most)) { try { bitmap.close(); } catch { /* gone */ } return null; }
    return {bitmap, w: bitmap.width, h: bitmap.height, source: null, url: ''};
  }
  // the picture of one eye of others, loaded once (a look the site hasn't, or a file without it: null, kept; trouble: asked again)
  function eyePicture(x) {
    const k = eyeKey(x);
    if (!eyeSrcs.has(k)) {
      const p = (async () => {
        const looks = await npcIndex('lucia'), n = looks && looks.get(x.look), f = n && n.base && n.base.web;
        if (!f) return null;
        return eyeImage(await bytesOf(f.file, {bytes: 0}, null), x.drawing);
      })();
      eyeSrcs.set(k, p);
      p.catch(() => { if (eyeSrcs.get(k) === p) eyeSrcs.delete(k); });
    }
    return eyeSrcs.get(k);
  }
  // the eye picture r on every eye material under root, or (null) the file's own picture again. The new map is a clone of the own one (its
  // offset, repeat, wrap and colour space) holding the other picture; one THREE.Source per picture, so every figure and body that wears
  // it shares one upload. Answers how many eye materials it found (0: this body has none)
  function eyeMaps(THREE, root, r) {
    if (r && !r.source) r.source = new THREE.Source(r.bitmap);
    const mats = new Set();
    root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) if (m && EYE.mat.test(m.name || '')) mats.add(m); });
    for (const m of mats) {
      if (!eyeOwn.has(m)) eyeOwn.set(m, m.map || null);
      const own = eyeOwn.get(m), cur = m.map;
      if (r ? cur && cur !== own && cur.source === r.source : cur === own) continue;
      let t = own;
      if (r) {
        t = own ? own.clone() : Object.assign(new THREE.Texture(), {flipY: false, colorSpace: THREE.SRGBColorSpace});
        t.userData = {}; t.source = r.source; t.name = 's3d-eyes';
        if (own) { t.offset.copy(own.offset); t.repeat.copy(own.repeat); }
        t.needsUpdate = true;
      }
      m.map = t;
      if (!cur !== !t) m.needsUpdate = true;
      if (cur && !(cur.userData && cur.userData.sgCached)) cur.dispose();   // (its picture leaves the graphics card; the own one comes back by itself)
    }
    return mats.size;
  }
  // a small round picture of its iris (the middle of the picture) for the page's cards: a blob: URL at once when it is here, else ''
  // (asking starts it: one picture at a time, the newest asked first); 'stage3d-eyes' on window when one came
  const eyeAsk = [];
  let eyeBusy = false;
  function eyePic(x0) {
    const x = eyeOk(x0);
    if (!x || !enabled()) return '';
    const p = eyeSrcs.get(eyeKey(x)), r = p && p.done;
    if (r) return r.url || '';
    if (!eyeAsk.includes(eyeKey(x))) { eyeAsk.push(eyeKey(x)); if (eyeAsk.length > 40) eyeAsk.shift(); }
    void eyePicNext();
    return '';
  }
  async function eyePicNext() {
    if (eyeBusy || !eyeAsk.length) return;
    eyeBusy = true;
    const k = eyeAsk.pop(), [look, drawing] = k.split('/'), p = eyePicture({look, drawing});
    try {
      const r = await p;
      if (r && !r.url) {
        const c = document.createElement('canvas'), s = EYE.tile, g = c.getContext('2d'), cw = r.w * EYE.crop, ch = r.h * EYE.crop;
        c.width = c.height = s;
        g.beginPath(); g.arc(s / 2, s / 2, s / 2, 0, Math.PI * 2); g.clip();
        g.drawImage(r.bitmap, (r.w - cw) / 2, (r.h - ch) / 2, cw, ch, 0, 0, s, s);
        const b = await new Promise(res => c.toBlob(res, 'image/png'));
        if (b) r.url = URL.createObjectURL(b);
      }
      p.done = r || {url: ''};
      if (r && r.url) { try { window.dispatchEvent(new CustomEvent('stage3d-eyes', {detail: {look, drawing}})); } catch { /* no page */ } }
    } catch { /* asked again when drawn again */ } finally { eyeBusy = false; void eyePicNext(); }
  }

  const hexItem = item => {
    if (typeof item === 'number' && Number.isInteger(item) && item >= -0x80000000 && item <= 0xffffffff) return (item >>> 0).toString(16).padStart(8, '0');
    const s = String(item == null ? '' : item).trim().toLowerCase().replace(/^0x/, '');
    return /^[0-9a-f]{1,8}$/.test(s) ? s.padStart(8, '0') : /^[0-9a-f]{16}$/.test(s) ? s.slice(0, 8) : '';   // (2026-12-24: an id with its state)
  };
  // 2026-12-24 the state of a piece (8 hex digits: p.state, or the last 8 of a 16-digit item), '' when none: some items wear another model in another
  // state (a hat the other way round); ui/stage3d-more.js keeps the last one asked for each item
  const stateOf = p => { const x = p && typeof p === 'object' ? p : {item: p}, s = String(x.state == null ? '' : x.state).toLowerCase().replace(/^0x/, '');
    if (/^[0-9a-f]{8}$/.test(s)) return s; const i = String(x.item == null ? '' : x.item).trim().toLowerCase().replace(/^0x/, ''); return /^[0-9a-f]{16}$/.test(i) ? i.slice(8) : ''; };
  const stateIs = (id, st) => { if (st && window.Stage3DMore && window.Stage3DMore.state) window.Stage3DMore.state(id, st); };
  const REDUCED = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const lowEnd = () => !!window.LiteMode?.on?.() || typeof matchMedia === 'function' && matchMedia('(max-width: 720px), (pointer: coarse)').matches;

  // ---- the pose (2026-12-10, phase 2). The files' bodies stand in the game's rest pose, arms out. relaxArms turns each
  // upper arm down beside the body and bends the elbow a little, by code, on the skeleton's own bones: on the stage the
  // clothes are bound to the same bones (viewer3d bindToBase), so they follow, and their own copies of body bones follow
  // through viewer3d's setPose (poseGrafted). Returns {pose: {bones: {name: {r}}}, armTurn: {L, R}} or null.
  // REST_ARM: the rest pose's upper arm (left; measured on both bodies), for a piece that lacks the forearm
  const REST_ARM = [0.75, -0.65, 0.1];
  function relaxArms(THREE, bones, rootObj, P) {
    if (!P) return null;
    rootObj.updateMatrixWorld(true);
    const wp = b => b.getWorldPosition(new THREE.Vector3()), wq = b => b.getWorldQuaternion(new THREE.Quaternion());
    const out = {}, armTurn = {};
    // turn bone b in world space by qd, keeping its parent: local' = parent^-1 * qd * world
    const turn = (b, qd) => {
      const pw = b.parent ? wq(b.parent) : new THREE.Quaternion();
      b.quaternion.copy(pw.invert().multiply(qd.clone().multiply(wq(b))));
      b.updateMatrixWorld(true);
      out[b.name] = {r: b.quaternion.toArray()};
    };
    for (const side of ['L', 'R']) {
      const U = bones.get(`SKEL_${side}_UpperArm`), F = bones.get(`SKEL_${side}_Forearm`), H = bones.get(`SKEL_${side}_Hand`);
      if (!U) continue;
      const sx = side === 'L' ? 1 : -1;
      const d1 = F ? wp(F).sub(wp(U)).normalize() : new THREE.Vector3(sx * REST_ARM[0], REST_ARM[1], REST_ARM[2]).normalize();
      const t1 = new THREE.Vector3(sx * P.arm[0], P.arm[1], P.arm[2]).normalize();
      const qa = new THREE.Quaternion().setFromUnitVectors(d1, t1);
      armTurn[side] = qa;
      turn(U, qa);
      if (F && H) {
        const d2 = wp(H).sub(wp(F)).normalize(), t2 = d2.clone().add(new THREE.Vector3(-sx * P.fore[0], 0, P.fore[1])).normalize();
        turn(F, new THREE.Quaternion().setFromUnitVectors(d2, t2));
      }
    }
    return Object.keys(out).length ? {pose: {bones: out}, armTurn} : null;
  }
  // the shoulder's helper bones (deltoid, armpit, trapezius...): in the game, rules that are not in the files move them
  // with the arm. Here they take a share of the arm's turn, on the body and on every piece's own copies, so cloth and
  // skin at the shoulder move together instead of poking through each other (seen: a T-shirt through a biker jacket
  // and skin through a sweatshirt at the shoulder without this). armTurn null: back to rest.
  const HELP = /(Delt|Armpit|ArmPit|Trapezius|Scapula|Teres|Collarbone|BM_[LR]_Clavicle)/;
  const INNER = /(Trapezius|Scapula|Collarbone|BM_[LR]_Clavicle)/;
  function moveHelpers(THREE, root, armTurn, {share = 0.5, inner = 0} = {}) {
    const list = [];
    root.traverse(o => { if (o.isBone && HELP.test(o.name)) list.push(o); });
    for (const b of list) {                     // back to their rest first (a new piece, another pose)
      b.userData.s3dRest ||= b.quaternion.clone();
      b.quaternion.copy(b.userData.s3dRest);
    }
    root.updateMatrixWorld(true);
    if (!armTurn) return;
    for (const b of list) {
      const side = /_L_/.test(b.name) ? 'L' : /_R_/.test(b.name) ? 'R' : '';
      const qa = side && armTurn[side];
      if (!qa || !b.parent) continue;
      const qd = new THREE.Quaternion().slerp(qa, INNER.test(b.name) ? inner : share);
      const pw = b.parent.getWorldQuaternion(new THREE.Quaternion()), bw = b.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pw.invert().multiply(qd.multiply(bw)));
      b.updateMatrixWorld(true);
    }
  }

  // ---- the skin under small pieces (0.9.6; the owner, 2026-12-12: "when i let her wear thong ... look transperant! make
  // her but looks complete"): a worn piece's game masks (hides) take away the skin of whole body regions, for the game's
  // own way of drawing. A thong or a small bikini names regions it lies on only in part, and the viewer showed holes in
  // the skin there. Here a region stays hidden only where the piece covers most of it: its surface within 1.6 cm of the
  // skin, along the skin's normal, on a 5 mm grid. The other regions leave the mask: their skin is drawn, the piece over
  // it. viewer3d.js (Save Garage's file) is unchanged; only the masks it is given change. Measured: each region a thong
  // named was 0-52 % covered (the skin is whole again); thigh-high boots 93-100 % on the legs and a corset 100 % (hidden
  // as before)
  // 2026-12-22 (the owner: "whenever you put clothes on ... nothing is cut"): a region can end below a hem, in a slit or beside an open
  // front, so what a mask hides is asked point by point too (lies): only what the piece really lies on is left out (stage3d-fit.js
  // cull), of the skin and of the clothes under it. deep: a piece further inside than reach (a foot in a tight shoe) counts as
  // lying on that point, so nothing comes through it. loose: the same for clothes under the piece: a wide shirt whose jacket runs
  // up to 8 cm further inside came out through it. over: skin up to 5 mm outside the piece still counts as under it (the depth offsets
  // hide that much)
  // 2026-12-24 long: a piece whose mask names at least so many regions of the lower body (207 in all; long trousers and whole suits 168 to
  // 236, shorts, skirts and boots at most 146) keeps its whole mask. Loose trousers lost the regions they lie on only in part (min), all skin
  // there was drawn, and with a shirt and a jacket on, trousers and skin have the same depth (DEPTH.most): the skin came through in patches
  // (jeans d54afdc2, up to 4 % of the legs). lies still says point by point what is left out, so nothing is cut beside the cloth. leg: in such
  // a piece a point of the leg is under the cloth also when that hangs up to so far away from it, straight out to the side (level: not the top
  // of a foot under a hem); through a hole, a slit and below a hem nothing is met, that skin stays
  // 2026-12-24 upper: the same for a top, a jacket, a dress whose mask names at least so many regions of the upper body (276 in all; tank tops 55 to
  // 76, open jackets 95, shirts 193; bras and swimsuits up to 44): its loose sleeves and sides hang more than reach away, so the skin of the armpits was
  // drawn and came out through the cloth when the arms hang down. hang: how far away such a top may hang; under: the same for the clothes under it
  // (a trouser's waist under a loose shirt came out at the hem). In front of an open jacket, below a hem, out of a sleeve nothing is met: that stays.
  // out: skin the mask does not name, but that stands up to so far out of the top's cloth (Jason's neck at a collar, his chest between two buttons:
  // the game draws it in there): the cloth is seen, not the skin
  const COVER = {cell: 0.005, reach: 0.016, min: 0.75, deep: 0.035, loose: 0.08, over: 0.005, long: 165, leg: 0.12, level: 0.6, upper: 50, hang: 0.1, under: 0.08, out: 0.025, lower: 60, proud: 0.015};
  function maskOf(m) {                          // as viewer3d's maskBits: region n (1-255) is bit n-1 of the hex text
    const out = new Uint8Array(256);
    if (typeof m !== 'string' || !/^[0-9a-f]{1,64}$/i.test(m)) return out;
    for (let n = 1; n < 256; n++) {
      const b = n - 1, i = b >> 2;
      if (i < m.length && (parseInt(m[m.length - 1 - i], 16) >> (b & 3)) & 1) out[n] = 1;
    }
    return out;
  }
  function maskText(bits) {
    const d = new Array(64).fill(0);
    for (let n = 1; n < 256; n++) if (bits[n]) d[(n - 1) >> 2] |= 1 << ((n - 1) & 3);
    return d.map(x => x.toString(16)).reverse().join('').replace(/^0+/, '') || '0';
  }
  // 2026-12-23 closed shoes whose item has no masks (Lucia's ankle boots 8f060446 and fab5de32, her knit trainers 02233ebf: the toes came out):
  // the regions of the foot that lie under them for the most part (COVER.min), as the masks of the other closed shoes name them, also of
  // tights, socks and toenails. Open shoes: null, they stay as they are
  function footHides(THREE, skin, cells, lift) {
    const P = new THREE.Vector3(), Q = new THREE.Vector3(), R = new THREE.Vector3(), N = new THREE.Vector3(), E = new THREE.Vector3(), X = new THREE.Vector3(), all = new Float64Array(256), got = new Float64Array(256);
    for (const o of skin) {
      const up = o.userData.sgLayer === FOOT_SKIN && lift(o), reg = up && o.geometry.getAttribute('color_1');
      if (reg) eachTri(o, (pos, a, b, c) => {
        P.fromBufferAttribute(pos, a).applyMatrix4(o.matrixWorld); Q.fromBufferAttribute(pos, b).applyMatrix4(o.matrixWorld); R.fromBufferAttribute(pos, c).applyMatrix4(o.matrixWorld);
        const n = Math.round(reg.getX(a) * 255), s = N.subVectors(Q, P).cross(E.subVectors(R, P)).length() / 2;
        all[n] += s;
        if (!(s > 0) || !(up.foot[a] && up.foot[b] && up.foot[c])) return;
        N.normalize(); P.add(Q).add(R).multiplyScalar(1 / 3);
        for (let t = -COVER.reach / 2; t <= 0.09; t += COVER.cell / 2) if (cells.has(cellKey(X.copy(P).addScaledVector(N, t)))) { got[n] += s; return; }   // (wide boots, and Jason's claw slippers: up to 9 cm around the foot)
      }, up.pos);
    }
    const bits = new Uint8Array(256);
    for (let n = 1; n < 256; n++) if (got[n] > 0 && got[n] >= COVER.min * all[n]) bits[n] = 1;
    const foot = [FOOT_SKIN, maskText(bits)];
    return toesIn([foot], skin, lift) ? [foot, [TIGHTS, foot[1]], [SOCKS, foot[1]], [NAILS, TOENAILS]] : null;
  }
  // is it closed over the toes: do its masks name them? (sandals: no)
  function toesIn(hides, skin, lift) {
    const h = hides.find(x => x[0] === FOOT_SKIN && realHide(x)), bits = h && maskOf(h[1]);
    let all = 0, hid = 0;
    for (const o of bits ? skin : []) {
      const up = o.userData.sgLayer === FOOT_SKIN && lift(o), reg = up && o.geometry.getAttribute('color_1');
      if (reg) for (let i = 0; i < reg.count; i++) if (up.foot[i] === 2) { all++; hid += bits[Math.round(reg.getX(i) * 255)]; }
    }
    return all > 0 && hid >= all * 0.8;
  }
  // every triangle of a mesh (also those a mask hides now) as its three vertex numbers
  // now: other points for it (the feet as they stand in a shoe with a heel: stage3d-fit.js lifted)
  function eachTri(o, fn, now = null) {
    const g = o.geometry, at = g && g.getAttribute('position'), F = window.Stage3DFit, pos = now || (at && F && F.home ? F.home(at) : at);
    if (!pos) return;
    const idx = o.userData.sgIndex || (g.index && g.index.array), n = idx ? idx.length : pos.count;
    for (let t = 0; t + 2 < n; t += 3) fn(pos, idx ? idx[t] : t, idx ? idx[t + 1] : t + 1, idx ? idx[t + 2] : t + 2);
  }
  const cellKey = p => (Math.floor(p.x / COVER.cell) + 4096) * 67108864 + (Math.floor(p.y / COVER.cell) + 4096) * 8192 + (Math.floor(p.z / COVER.cell) + 4096);
  // the 5 mm cells a piece's surface passes through (the piece at rest, as its file has it)
  const CELLS = new WeakMap();                  // (once a piece: cover, wraps and nearTo ask for the same ones)
  function cellsOf(THREE, root) { let c = CELLS.get(root); if (!c) CELLS.set(root, c = cellsMade(THREE, root)); return c; }
  function cellsMade(THREE, root, take = null, now = null) {      // take(mesh): only these; now: other points for them (eachTri)
    const C = COVER.cell, cells = new Set(), P = new THREE.Vector3(), Q = new THREE.Vector3(), R = new THREE.Vector3(), X = new THREE.Vector3();
    root.updateWorldMatrix(true, true);
    root.traverse(o => {
      if (!o.isMesh || take && !take(o)) return;
      eachTri(o, (pos, a, b, c) => {
        const m = o.matrixWorld;
        P.fromBufferAttribute(pos, a).applyMatrix4(m); Q.fromBufferAttribute(pos, b).applyMatrix4(m); R.fromBufferAttribute(pos, c).applyMatrix4(m);
        const k = Math.min(64, Math.ceil(Math.max(P.distanceTo(Q), Q.distanceTo(R), R.distanceTo(P)) / (C / 2)));
        for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) {
          const u = k ? i / k : 0, w = k ? j / k : 0;
          cells.add(cellKey(X.copy(P).multiplyScalar(1 - u - w).addScaledVector(Q, u).addScaledVector(R, w)));
        }
      }, now);
    });
    return cells;
  }
  // 2026-12-25 does a piece go round the legs, as trousers, shorts and tights do? The share of the lower body's skin between its highest and its lowest point that has the cloth over it
  // (up to 12 cm out, or up to 3.5 cm inside: it stands out of the cloth). Measured on every such shape without a mask: trousers, shorts and tights 92 to 99 %, strings and swimwear 18 to 75 %
  const WRAP = 0.85;
  function wraps(THREE, v, root) {
    const F = window.Stage3DFit, C = COVER.cell, P = new THREE.Vector3(), N = new THREE.Vector3(), X = new THREE.Vector3(), nm = new THREE.Matrix3(), cells = cellsOf(THREE, root), box = new THREE.Box3();
    root.traverse(o => { const g = o.isMesh && o.geometry; if (g) { if (!g.boundingBox) g.computeBoundingBox(); if (g.boundingBox) box.union(g.boundingBox.clone().applyMatrix4(o.matrixWorld)); } });
    const worn = new Set([...v.slots.values()].map(s => s.root)); let all = 0, near = 0;
    const walk = o => {
      if (worn.has(o)) return;
      const nor = o.isMesh && o.userData.sgLayer === FOOT_SKIN && !o.userData.s3dStandIn && o.geometry && o.geometry.getAttribute('normal');
      if (nor) {
        const at = o.geometry.getAttribute('position'), pos = F && F.home ? F.home(at) : at; nm.getNormalMatrix(o.matrixWorld);
        for (let i = 0; i < pos.count; i++) {
          P.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); if (P.y < box.min.y + 0.01 || P.y > box.max.y - 0.01) continue;
          all++; N.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize();
          for (let t = -COVER.deep; t <= COVER.leg; t += C / 2) if (cells.has(cellKey(X.copy(P).addScaledVector(N, t)))) { near++; break; }
        }
      }
      for (const c of o.children) walk(c);
    };
    v.base.root.updateWorldMatrix(true, true); walk(v.base.root);
    return all > 0 && near >= WRAP * all;
  }
  // a worn piece's cloth for nearTo, made once a piece: the cells of its meshes that are not see-through (x, y, z of each), its lowest and highest one; no: its number; loose: trousers that
  // are narrower than the body
  const CLOTHS = new WeakMap(); let clothNo = 0;
  function clothOf(THREE, root) {
    let c = CLOTHS.get(root);
    if (!c) {
      // see-through: by its material, or a trim cut out by its picture (the frayed edge of a rip: little cards, most of them clear) beside the cloth itself
      const all = []; root.traverse(o => { if (o.isMesh && o.geometry) all.push(o); });
      const mats = o => [].concat(o.material || []).filter(Boolean), cut = o => mats(o).some(m => m.alphaTest > 0), size = o => (o.userData.sgIndex || o.geometry.index && o.geometry.index.array || []).length, body = Math.max(0, ...all.filter(o => !cut(o)).map(size));
      const clear = o => mats(o).some(m => m.transparent) || cut(o) && size(o) < body;
      c = {...listOf(all.some(clear) ? cellsMade(THREE, root, o => !clear(o)) : cellsOf(THREE, root)), no: ++clothNo, loose: all.some(o => o.userData.s3dLoose)};
      CLOTHS.set(root, c);
    }
    return c;
  }
  function listOf(cells) {                        // a set of cells -> x, y, z of each, the lowest and the highest
    const lo = [9999, 9999, 9999], hi = [-1, -1, -1], at = new Int16Array(cells.size * 3); let n = 0;
    for (const k of cells) {
      const x = Math.floor(k / 67108864), r = k - x * 67108864, y = r >> 13, z = r & 8191; at[n++] = x; at[n++] = y; at[n++] = z;
      if (x < lo[0]) lo[0] = x; if (x > hi[0]) hi[0] = x; if (y < lo[1]) lo[1] = y; if (y > hi[1]) hi[1] = y; if (z < lo[2]) lo[2] = z; if (z > hi[2]) hi[2] = z;
    }
    return {at, lo, hi};
  }
  // the skin of a mesh of the body as such a block (now: a foot as it stands in its shoe): what lies behind a toe is not the cloth it stands out of
  const SKINS = new WeakMap();
  function skinOf(THREE, o, now) { const k = now || o.geometry.getAttribute('position'); let b = SKINS.get(k); if (!b) SKINS.set(k, b = blockOf([listOf(cellsMade(THREE, o, x => x === o, now))]) || {at: () => -1}); return b; }
  // ... all the cloth worn as one block of cells (1: cloth, 2: loose cloth): at(point) -> 0 to 3, -1: beside it all. In four floors, each as wide as the cloth on it (5 mm cells of a whole
  // outfit in one piece were 14 MB). What stands further than ROOM from the body (wings, a cape) is left out
  const ROOM = [[-1.0, 1.0], [-1.35, 1.15], [-0.7, 0.7]], FLOORS = [-1.35, -0.75, -0.1, 0.4, 1.15];
  function blockOf(list) {
    const C = COVER.cell, cell = x => Math.floor(x / C) + 4096, lo = [0, 1, 2].map(a => Math.max(cell(ROOM[a][0]), Math.min(...list.map(c => c.lo[a])))), hi = [0, 1, 2].map(a => Math.min(cell(ROOM[a][1]), Math.max(...list.map(c => c.hi[a]))));
    if (lo.some((x, a) => hi[a] < x)) return null;
    const up = FLOORS.map(cell), floors = up.slice(0, -1).map((y, i) => ({y0: y, y1: i === up.length - 2 ? y + 1e6 : up[i + 1] - 1, x0: 1e6, x1: -1, z0: 1e6, z1: -1, a: null, ny: 0, nz: 0})), floorOf = y => floors[y < up[1] ? 0 : y < up[2] ? 1 : y < up[3] ? 2 : 3];
    const each = fn => { for (const c of list) for (let i = 0; i < c.at.length; i += 3) { const x = c.at[i], y = c.at[i + 1], z = c.at[i + 2]; if (x >= lo[0] && x <= hi[0] && y >= lo[1] && y <= hi[1] && z >= lo[2] && z <= hi[2]) fn(floorOf(y), x, y, z, c.loose ? 3 : 1); } };
    each((f, x, y, z) => { if (x < f.x0) f.x0 = x; if (x > f.x1) f.x1 = x; if (z < f.z0) f.z0 = z; if (z > f.z1) f.z1 = z; });
    for (const f of floors) if (f.x1 >= f.x0) { f.y0 = Math.max(f.y0, lo[1]); f.y1 = Math.min(f.y1, hi[1]); f.ny = f.y1 - f.y0 + 1; f.nz = f.z1 - f.z0 + 1; f.a = new Uint8Array((f.x1 - f.x0 + 1) * f.ny * f.nz); }
    each((f, x, y, z, v) => { f.a[((x - f.x0) * f.ny + y - f.y0) * f.nz + z - f.z0] |= v; });
    const at = (px, py, pz) => {
      const x = Math.floor(px / C) + 4096, y = Math.floor(py / C) + 4096, z = Math.floor(pz / C) + 4096;
      if (x < lo[0] || x > hi[0] || y < lo[1] || y > hi[1] || z < lo[2] || z > hi[2]) return -1;
      const f = floorOf(y); return !f.a || x < f.x0 || x > f.x1 || z < f.z0 || z > f.z1 || y < f.y0 || y > f.y1 ? 0 : f.a[((x - f.x0) * f.ny + y - f.y0) * f.nz + z - f.z0];
    };
    return {at};
  }
  const CLOSED_SHOE = /(?:^|_)(?:boots(?!novelty)[a-z]*|shoes(?:sneakers|loafers|brogues|oxford|derby|monk|canvas|moccasin|tactical|boat|covers))_/;
  const ROUND = [[.02, 0], [-.02, 0], [0, .02], [0, -.02]];                     // (2 cm round a point, along the skin)
  const INSIDE = [];
  // the points of a triangle on a net of k parts a side, without its corners: about 6 mm from one to the next (the threads across a rip lie 1 to 2 cm apart)
  function inside(k) {
    if (!INSIDE[k]) { INSIDE[k] = []; for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) if (i < k && j < k && i + j > 0) INSIDE[k].push([1 - (i + j) / k, i / k, j / k]); }
    return INSIDE[k];
  }
  // the ways one can look at a point of the skin: round its normal, 35, 60 and 78 degrees from it (x, y: along the skin, z: along the normal)
  const LOOKS = [[35, 5], [60, 7], [78, 8]].flatMap(([a, n], r) => Array.from({length: n}, (_, i) => { const t = a * Math.PI / 180, f = (i + r / 3) / n * 2 * Math.PI; return [Math.sin(t) * Math.cos(f), Math.sin(t) * Math.sin(f), Math.cos(t)]; }));
  // the layers of what lies tight on the foot: the body's lower skin (legs and feet), tights, socks (the closed shoes name the same regions
  // of all three) and nail sets (TOENAILS: the ten toenails, as every closed shoe of the game names them)
  const HEAD_SKIN = 'c31870ed', NECK = 0.62, UPPER_SKIN = 'b4d9d470', ALL_REGIONS = '7' + 'f'.repeat(63);
  const FOOT_SKIN = 'e0622b84', TIGHTS = '9583343f', SOCKS = 'fe838e0e', NAILS = 'edf746ae', SNUG = [FOOT_SKIN, TIGHTS, SOCKS, NAILS], TOENAILS = '3ff00000';
  const realHide = h => Array.isArray(h) && typeof h[1] === 'string' && /[1-9a-f]/i.test(h[1]);
  // hides: a piece's game masks; root: the piece; skin: the body's meshes (those with a layer). The masks for the viewer.
  // cells: the piece's (cellsOf); lies: a Map that takes, for each mesh, 1 or 2 per vertex the piece lies on. whole false (clothes under
  // the piece): only lies is made, the masks stay as the game has them. lift(mesh): the mesh with its feet in this shoe with a heel, or
  // null (stage3d-fit.js lifted): what the shoe's masks name of the foot itself is under it, also a toe wider than a narrow toe box
  // neck: a Map that takes, for a skin model the masks do not name, the points that stand out of the cloth (marks for the cull, not a mask: a piece whose
  // masks name the head is a hat, and the hair goes)
  function coverHides(THREE, hides, root, skin, cells = null, lies = null, whole = true, lift = null, neck = null) {
    if (!Array.isArray(hides) || !hides.some(h => Array.isArray(h) && typeof h[1] === 'string')) return hides;
    const {cell: C, reach: D, min: MIN} = COVER;
    if (!cells) cells = cellsOf(THREE, root);
    const P = new THREE.Vector3(), Q = new THREE.Vector3(), R = new THREE.Vector3(), M = new THREE.Vector3(),
      N = new THREE.Vector3(), E = new THREE.Vector3(), X = new THREE.Vector3();
    const corners = (o, pos, a, b, c) => {
      const m = o.matrixWorld;
      P.fromBufferAttribute(pos, a).applyMatrix4(m); Q.fromBufferAttribute(pos, b).applyMatrix4(m); R.fromBufferAttribute(pos, c).applyMatrix4(m);
    };
    const deep = whole ? COVER.deep : COVER.loose;
    const many = bits => bits.reduce((n, x) => n + x, 0), top = hides.some(h => Array.isArray(h) && h[0] === UPPER_SKIN && many(maskOf(h[1])) >= COVER.upper);
    let far = whole || !top ? 0 : COVER.under, level = whole ? COVER.level : 2;       // (a long piece, a top: how far away it may hang)
    const on = p => {                           // the piece lies on this skin point: a cell of it along the skin's normal. 1: over
      for (let t = -COVER.over; t <= D + 1e-9; t += C / 2) if (cells.has(cellKey(X.copy(p).addScaledVector(N, t)))) return 1;
      for (let t = COVER.over + C / 2; t <= D + 1e-9; t += C / 2) if (cells.has(cellKey(X.copy(p).addScaledVector(N, -t)))) return 2;
      if (far && Math.abs(N.y) < level) for (let t = D + C / 2; t <= far; t += C * .6) if (cells.has(cellKey(X.copy(p).addScaledVector(N, t)))) return 1;
      return 0;                                 // it, 2: a little inside it
    };
    const inside = p => {                       // or the piece runs further inside: the point would come through it
      for (let t = D; t <= deep; t += C / 2) if (cells.has(cellKey(X.copy(p).addScaledVector(N, -t)))) return 1;
      return 0;
    };
    const proud = p => { for (let t = 0; t <= COVER.out; t += C / 2) if (cells.has(cellKey(X.copy(p).addScaledVector(N, -t)))) return 1; return 0; };   // it stands out of the cloth, or right in it
    // a triangle of skin the mask does not name, that stands out of the cloth (at least one corner; the others out of it or right under it): the cloth is seen
    // all: also where it only lies right under it (reach), at a hem one triangle further out stays (F.hem below)
    const stand = (o, pos, a, b, c, at, all = false) => {
      corners(o, pos, a, b, c);
      if (!(N.subVectors(Q, P).cross(E.subVectors(R, P)).length() > 0)) return 0;
      N.normalize();
      const has = far; far = 0;
      const x = [P, Q, R].map(q => (proud(q) ? 2 : on(q))); far = has;
      // (in front, round an open collar, at least two: the neck's edge there was cut in points)
      if (!x[0] || !x[1] || !x[2] || x.filter(w => w === 2).length < (all ? 0 : pos.getZ(a) + pos.getZ(b) + pos.getZ(c) < 0 ? 1 : 2)) return 0;
      [a, b, c].forEach((i, k) => { if (!at[i]) at[i] = all ? x[k] : 2; });
      return 1;
    };
    const mark = (at, i, x, p) => { if (x === 3 || at[i] === 3) at[i] = 3; else if (x === 2 || !x && at[i] !== 2 && inside(p)) at[i] = 2; else if (x && !at[i]) at[i] = 1; };
    const now_ = hides.map(h => {
      if (!Array.isArray(h) || typeof h[1] !== 'string') return h;
      const bits = maskOf(h[1]), area = new Float64Array(256), got = new Float64Array(256), long = !!(whole && lies) && (h[0] === FOOT_SKIN ? many(bits) >= COVER.long : h[0] === UPPER_SKIN && top);
      // (a top, trousers, a skirt, a tight dress: the whole mask stays, point by point, and also what it does not name, where it stands out of the cloth)
      const wide = !!(whole && lies) && (h[0] === UPPER_SKIN ? top : h[0] === FOOT_SKIN && !!neck && many(bits) >= COVER.lower);
      if (whole) { far = !long ? 0 : h[0] === UPPER_SKIN ? COVER.hang : COVER.leg; level = h[0] === UPPER_SKIN ? 2 : COVER.level; }
      for (const o of skin) {
        const reg = o.userData.sgLayer === h[0] && o.geometry.getAttribute('color_1');
        if (!reg) continue;
        const r = i => Math.round(reg.getX(i) * 255);
        let at = lies && lies.get(o);
        if (lies && !at) lies.set(o, at = new Uint8Array(o.geometry.getAttribute('position').count));
        const up = lift && lift(o), now = up && up.pos, foot = up && SNUG.includes(o.userData.sgLayer) ? up.foot : null;
        eachTri(o, (pos, a, b, c) => {
          const n = r(a);
          if (!bits[n] || !bits[r(b)] || !bits[r(c)]) {              // the viewer hides it only with all three in the mask
            if (wide && at) stand(o, pos, a, b, c, at, true);
            return;
          }
          corners(o, pos, a, b, c);
          const s = N.subVectors(Q, P).cross(E.subVectors(R, P)).length() / 2;
          if (!(s > 0)) { if (at) at[a] = at[b] = at[c] = 1; return; }
          N.normalize();
          let p = on(P), q = on(Q), w = on(R);
          if (foot) { if (foot[a] && p !== 1) p = 3; if (foot[b] && q !== 1) q = 3; if (foot[c] && w !== 1) w = 3; }   // (3: a point of the foot out of the shoe)
          if (at) { mark(at, a, p, P); mark(at, b, q, Q); mark(at, c, w, R); }
          if (!whole) return;
          M.copy(P).add(Q).add(R).multiplyScalar(1 / 3);
          area[n] += s;
          got[n] += s * (!!p + !!q + !!w + !!(foot && foot[a] && foot[b] && foot[c] || on(M))) / 4;
        }, now);
        const F = window.Stage3DFit;              // at a hem the skin goes on one triangle further under the cloth
        const all = o.userData.sgIndex || o.geometry.index && o.geometry.index.array;
        if (at && long && all && F && F.spots) F.spots(o.geometry, all, at, (a, b, c) => !!(bits[r(a)] && bits[r(b)] && bits[r(c)]));   // (2026-12-24 a pocket's slit)
        if (at && (whole || foot) && all && F && F.hem) {
          const pos = now || o.geometry.getAttribute('position');
          F.hem(o.geometry, all, at, (a, b, c) => {
            if (bits[r(a)] && bits[r(b)] && bits[r(c)]) return false;                   // the mask names it, and the piece is not on it
            corners(o, pos, a, b, c);
            if (!(N.subVectors(Q, P).cross(E.subVectors(R, P)).length() > 0)) return true;
            N.normalize();
            return !!(on(P) && on(Q) && on(R));
          });
        }
      }
      if (wide) return [h[0], ALL_REGIONS, ...h.slice(2)];                        // (point by point: lies)
      if (!whole || long) return h;
      const keep = new Uint8Array(256);
      let same = true;
      for (let n = 1; n < 256; n++) if (bits[n]) { keep[n] = !(area[n] > 0) || got[n] >= MIN * area[n] ? 1 : 0; if (!keep[n]) same = false; }
      return same ? h : [h[0], maskText(keep), ...h.slice(2)];
    });
    // and the skin models its masks do not name at all, the same way: the head's own (it goes down to the shoulders: the neck round a collar), the hips
    // under a tucked-in shirt, the waist over long trousers
    const low = !top && hides.some(h => Array.isArray(h) && h[0] === FOOT_SKIN && many(maskOf(h[1])) >= COVER.lower);
    if ((top || low) && whole && neck) for (const o of skin) {
      const l = o.userData.sgLayer;
      if (!(l === HEAD_SKIN ? top : l === UPPER_SKIN || l === FOOT_SKIN) || now_.some(h => Array.isArray(h) && h[0] === l && realHide(h)) || !o.geometry.getAttribute('color_1')) continue;
      const at = new Uint8Array(o.geometry.getAttribute('position').count);
      let out = 0;
      eachTri(o, (pos, a, b, c) => { if (l !== HEAD_SKIN || pos.getY(a) < NECK) out += stand(o, pos, a, b, c, at); });
      if (out) neck.set(o, at);
    }
    return now_;
  }

  // ---- the room behind them (2026-12-11; the owner: "in our theme"): a walk-in closet in our colours, drawn here by code:
  // no file, no download. It is a stage set: it turns with the camera, so it always stands behind the body, and it is
  // drawn first, on its own (its own scene and lights), and the body over it. So it can never cover the body, and its
  // lights never touch the clothes' colours. It is out of focus a little more the closer the camera comes. Turning
  // costs nothing: the room's picture is drawn again only when the camera moves nearer, higher or lower.
  function makeRoom(THREE, low) {
    const scene = new THREE.Scene(), set = new THREE.Group(), V = (x, y, z) => new THREE.Vector3(x, y, z);
    scene.background = new THREE.Color(0x07040f);
    scene.add(set);
    let seed = 7;
    const rnd = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * (seed / 2147483647); };
    const col = (h, k = 1) => new THREE.Color(h).multiplyScalar(k), mix = (a, b, k) => a.clone().lerp(b, k);
    // everything of one material in one mesh: the whole room is a handful of draw calls
    const parts = {}, part = n => (parts[n] ||= {p: [], n: [], c: []});
    const at = (x = 0, y = 0, z = 0, ry = 0, rz = 0, rx = 0, s = 1) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), typeof s === 'number' ? V(s, s, s) : s);
    function put(name, geo, m, c) {                        // c: a colour, or fn(point) for a gradient
      const g = geo.index ? geo.toNonIndexed() : geo, P = g.attributes.position, N = g.attributes.normal, b = part(name);
      const nm = new THREE.Matrix3().getNormalMatrix(m), v = V(), w = V();
      for (let i = 0; i < P.count; i++) {
        v.fromBufferAttribute(P, i);
        const k = typeof c === 'function' ? c(v) : c;
        v.applyMatrix4(m); w.fromBufferAttribute(N, i).applyMatrix3(nm).normalize();
        b.p.push(v.x, v.y, v.z); b.n.push(w.x, w.y, w.z); b.c.push(k.r, k.g, k.b);
      }
    }
    const BOX = new THREE.BoxGeometry(1, 1, 1).toNonIndexed(), FLAT = new THREE.PlaneGeometry(1, 1, 1, 6).toNonIndexed();
    const box = (T, w, h, d, x, y, z, c, name = 'solid', ry = 0) => put(name, BOX, T.clone().multiply(at(x, y, z, ry, 0, 0, V(w, h, d))), c);
    const WOOD = col(0x35213f), WOOD2 = col(0x442a4e), WALL = col(0x2b1839), BRASS = col(0xc99a78);
    const PINK = col(0xff2e88), ORANGE = col(0xff8a45), VIOLET = col(0x9a5cff), WARM = col(0xffc596), BLACK = col(0);
    const CLOTH = [0x8d4a66, 0xb9a295, 0x2b2735, 0xa35a3c, 0x75659c, 0x2b3154, 0x5d3148, 0xc7b8ba, 0x3a3140, 0x914257, 0x54527a].map(h => col(h));

    // a garment on a hanger, seen from its narrow side: its outline across the cupboard's depth, some centimetres thick
    const outline = pts => new THREE.ExtrudeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y))), {depth: 0.03, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.012, bevelSegments: 2, curveSegments: 4});
    const both = half => [...half, ...half.slice().reverse().map(([x, y]) => [-x, y])];
    const HUNG = [outline(both([[0.04, 0], [0.19, -0.07], [0.225, -0.2], [0.2, -0.7]])), outline(both([[0.05, 0], [0.2, -0.06], [0.25, -0.55], [0.235, -0.58], [0.19, -0.3], [0.19, -0.82]])),
      outline(both([[0.06, -0.02], [0.13, -0.08], [0.11, -0.38], [0.22, -1.02]]))];
    const thick = {depth: 0.055, bevelEnabled: true, bevelThickness: 0.014, bevelSize: 0.01, bevelSegments: 2, curveSegments: 4};
    const side2 = pts => new THREE.ExtrudeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y))), thick);
    const SNEAKER = side2([[-0.12, 0.012], [0.12, 0.012], [0.125, 0.04], [0.07, 0.06], [0.01, 0.095], [-0.06, 0.1], [-0.07, 0.085], [-0.115, 0.105], [-0.125, 0.03]]);
    const PUMP = side2([[0.02, 0], [0.12, 0], [0.12, 0.018], [0.05, 0.045], [-0.02, 0.07], [-0.09, 0.13], [-0.11, 0.12], [-0.105, 0], [-0.095, 0], [-0.085, 0.075], [-0.03, 0.035]]);
    const HOOK = new THREE.TorusGeometry(0.018, 0.003, 5, 10, 4.2).toNonIndexed(), ROD = new THREE.CylinderGeometry(0.011, 0.011, 1, 10).toNonIndexed();
    const BALL = new THREE.SphereGeometry(1, 14, 10).toNonIndexed(), DISC = new THREE.CylinderGeometry(1, 1, 1, 24).toNonIndexed(), BOW = new THREE.TorusGeometry(0.08, 0.007, 6, 18, Math.PI).toNonIndexed();

    // a cupboard: local x along its width, y up, z from its back (0) to its front (d)
    function closet(T, w, cells) {
      const h = 2.46, d = 0.5, t = 0.028;
      box(T, w, 0.09, d, w / 2, 0.045, d / 2, WOOD2); box(T, w, t, d, w / 2, h, d / 2, WOOD2);
      let x = 0;
      box(T, t, h, d, 0, h / 2, d / 2, WOOD2);
      for (const cell of cells) {
        const cw = cell.w, x0 = x, mid = x + cw / 2;
        x += cw;
        box(T, t, h, d, x, h / 2, d / 2, WOOD2);
        let top = h;
        for (const [height, what] of cell.rows) {
          const y0 = Math.max(0.09, top - height), hh = top - y0;
          if (y0 > 0.1) box(T, cw, t, d, mid, y0, d / 2, WOOD2);
          // the light strip under each shelf, and its light down the back
          box(T, cw - 0.08, 0.008, 0.012, mid, top - 0.02, d - 0.05, WARM.clone().multiplyScalar(2.3), 'strip');
          put('wash', FLAT, T.clone().multiply(at(mid, y0 + hh / 2, 0.012, 0, 0, 0, V(cw, hh, 1))), v => mix(col(0x1d0f20), col(0xb9744f), Math.pow(v.y + 0.5, 2.1) * 0.62));
          if (what === 'rail') rail(T, x0 + 0.05, x - 0.05, top - 0.12, hh);
          else if (what === 'shoes') for (let i = 0, n = Math.max(1, Math.floor(cw / 0.3)); i < n; i++) shoes(T, x0 + cw * (i + 0.5) / n, y0 + 0.016, rnd() < 0.5);
          else if (what === 'fold') for (let i = 0, n = Math.max(1, Math.floor(cw / 0.36)); i < n; i++) fold(T, x0 + cw * (i + 0.5) / n, y0 + 0.016, 3 + Math.floor(rnd(0, 3)));
          else if (what === 'boxes') { box(T, 0.3, 0.13, 0.26, mid - cw * 0.16, y0 + 0.08, d * 0.5, col(0x6d4060)); box(T, 0.27, 0.11, 0.24, mid - cw * 0.16 + 0.01, y0 + 0.2, d * 0.5, col(0xb9a295), 'solid', 0.12); if (cw > 0.6) bag(T, mid + cw * 0.22, y0 + 0.016); }
          else if (what === 'bag') bag(T, mid, y0 + 0.016);
          else if (what === 'hat') hat(T, mid, y0 + 0.016);
          top = y0;
        }
      }
    }
    function rail(T, x0, x1, y, room) {
      put('solid', ROD, T.clone().multiply(at((x0 + x1) / 2, y, 0.26, 0, Math.PI / 2, 0, V(1, x1 - x0, 1))), BRASS);
      let c = CLOTH[Math.floor(rnd(0, CLOTH.length))];
      for (let x = x0 + 0.05; x < x1 - 0.06; x += rnd(0.055, 0.085)) {
        if (rnd() < 0.62) c = CLOTH[Math.floor(rnd(0, CLOTH.length))];
        const kind = room > 1.25 ? Math.floor(rnd(0, 3)) : Math.floor(rnd(0, 2)), s = rnd(0.92, 1.06), turn = Math.PI / 2 + rnd(-0.16, 0.16);
        const M = T.clone().multiply(at(x, y - 0.045, 0.26, turn, 0, 0, V(s, s, rnd(0.8, 1.25))));
        put('solid', HUNG[kind], M, v => c.clone().multiplyScalar(1.08 + v.y * 0.32));
        put('solid', HOOK, T.clone().multiply(at(x, y - 0.012, 0.26, turn, -0.6)), BRASS);
      }
    }
    function fold(T, x, y, n) {
      for (let i = 0; i < n; i++) { const h = rnd(0.034, 0.05); box(T, rnd(0.25, 0.28), h * 0.92, 0.3, x + rnd(-0.006, 0.006), y + h / 2, 0.25, CLOTH[Math.floor(rnd(0, CLOTH.length))], 'solid', rnd(-0.04, 0.04)); y += h; }
    }
    function shoes(T, x, y, heel) {                          // a pair, turned half sideways
      const c = CLOTH[Math.floor(rnd(0, CLOTH.length))], turn = rnd(-0.5, -0.2);
      for (const s of [0, 1]) {
        const M = T.clone().multiply(at(x + s * 0.035 - 0.02, y, 0.2 + s * 0.12, turn));
        put('solid', heel ? PUMP : SNEAKER, M, c);
        if (!heel) box(M, 0.265, 0.018, 0.085, 0, 0.009, 0.04, col(0xcdbfc6));
      }
    }
    function bag(T, x, y) {
      const c = CLOTH[[0, 3, 4, 9][Math.floor(rnd(0, 4))]];
      box(T, 0.27, 0.17, 0.12, x, y + 0.085, 0.27, c); box(T, 0.275, 0.07, 0.125, x, y + 0.14, 0.272, c.clone().multiplyScalar(1.25)); box(T, 0.03, 0.022, 0.01, x, y + 0.11, 0.338, BRASS.clone().multiplyScalar(1.4));
      put('solid', BOW, T.clone().multiply(at(x, y + 0.17, 0.27)), c.clone().multiplyScalar(0.8));
    }
    function hat(T, x, y) {
      const c = CLOTH[[1, 2, 3][Math.floor(rnd(0, 3))]];
      put('solid', DISC, T.clone().multiply(at(x, y + 0.008, 0.26, 0, 0, 0, V(0.17, 0.01, 0.15))), c); put('solid', BALL, T.clone().multiply(at(x, y + 0.012, 0.26, 0, 0, 0, V(0.095, 0.12, 0.105))), c);
      put('solid', DISC, T.clone().multiply(at(x, y + 0.03, 0.26, 0, 0, 0, V(0.099, 0.03, 0.109))), col(0x2b1622));
    }

    // the back wall with its arch, the cupboards left and right of it, two more along the sides, the cornice's light
    const Z = -2.15, NICHE = 0.86, W = 2.62, TOP = 2.95, I = at();
    box(I, 2 * W, TOP, 0.05, 0, TOP / 2, Z - 0.025, WALL);
    closet(at(NICHE, 0, Z), W - NICHE, [{w: 0.84, rows: [[1.42, 'rail'], [0.36, 'fold'], [0.3, 'shoes'], [0.4, 'shoes']]}, {w: W - NICHE - 0.84, rows: [[0.42, 'hat'], [0.42, 'boxes'], [0.4, 'fold'], [0.4, 'bag'], [0.4, 'shoes'], [0.5, 'shoes']]}]);
    closet(at(-W, 0, Z), W - NICHE, [{w: W - NICHE - 0.84, rows: [[0.46, 'bag'], [0.4, 'fold'], [0.4, 'boxes'], [0.4, 'hat'], [0.4, 'shoes'], [0.5, 'boxes']]}, {w: 0.84, rows: [[0.42, 'boxes'], [1.12, 'rail'], [0.42, 'fold'], [0.5, 'shoes']]}]);
    const side = [{w: 0.9, rows: [[1.5, 'rail'], [0.4, 'fold'], [0.5, 'shoes']]}, {w: 0.7, rows: [[0.44, 'boxes'], [0.4, 'fold'], [0.4, 'bag'], [0.4, 'shoes'], [0.4, 'shoes'], [0.4, 'boxes']]}, {w: 1.15, rows: [[1.5, 'rail'], [0.4, 'fold'], [0.5, 'shoes']]}];
    closet(at(W, 0, Z + 0.5, -Math.PI / 2), 2.75, side);
    closet(at(-W, 0, Z + 0.5 + 2.75, Math.PI / 2), 2.75, side);
    box(I, 2 * W, TOP - 2.47, 0.36, 0, (TOP + 2.47) / 2, Z + 0.18, WALL);
    for (const s of [-1, 1]) box(I, 0.36, TOP - 2.47, 4.2, s * (W - 0.18), (TOP + 2.47) / 2, Z + 2.2, WALL);
    box(I, 2 * W - 0.6, 0.012, 0.02, 0, 2.5, Z + 0.4, VIOLET.clone().multiplyScalar(1.7), 'neon');
    put('halo', FLAT, at(0, 2.7, Z + 0.366, 0, 0, 0, V(2 * W - 0.7, 0.42, 1)), v => VIOLET.clone().multiplyScalar(Math.pow(0.5 - v.y, 2) * 0.5));

    // the arch: a soft evening gradient inside, a thin neon line around it (pink, orange, violet)
    const R = 0.63, SPRING = 1.52, path = [];
    for (let i = 0; i <= 14; i++) path.push([-R, 0.02 + (SPRING - 0.02) * i / 14, -1, 0]);
    for (let i = 1; i < 36; i++) { const a = Math.PI - Math.PI * i / 36; path.push([Math.cos(a) * R, SPRING + Math.sin(a) * R, Math.cos(a), Math.sin(a)]); }
    for (let i = 14; i >= 0; i--) path.push([R, 0.02 + (SPRING - 0.02) * i / 14, 1, 0]);
    const along = k => (k < 0.5 ? mix(PINK, ORANGE, k * 2) : mix(ORANGE, VIOLET, (k - 0.5) * 2));
    function ribbon(name, o0, o1, z, c0, c1) {              // a band along the arch from offset o0 to o1, c0 -> c1 times its colour
      const b = part(name), last = path.length - 1;
      const pt = (i, o) => { const q = path[i]; return [q[0] + q[2] * o, q[1] + q[3] * o, z]; };
      for (let i = 0; i < last; i++) {
        const A = along(i / last), B = along((i + 1) / last);
        const quad = [[pt(i, o0), A, c0], [pt(i, o1), A, c1], [pt(i + 1, o1), B, c1], [pt(i, o0), A, c0], [pt(i + 1, o1), B, c1], [pt(i + 1, o0), B, c0]];
        for (const [p, c, k] of (o1 > o0 ? quad : quad.reverse())) { b.p.push(...p); b.n.push(0, 0, 1); b.c.push(c.r * k, c.g * k, c.b * k); }
      }
    }
    { const b = part('panel'), low0 = col(0xb05e5c), low1 = col(0x7d4170), high = col(0x4c2f72);
      const shade = (x, y) => { const k = y / (SPRING + R), c = k < 0.42 ? mix(low0, low1, k / 0.42) : mix(low1, high, (k - 0.42) / 0.58); return c.multiplyScalar(0.74 - 0.3 * Math.pow(Math.abs(x) / R, 3)); };
      for (let j = 0; j < 28; j++) for (let i = 0; i < 10; i++) {
        const ya = (SPRING + R) * j / 28, yb = (SPRING + R) * (j + 1) / 28, half = y => (y <= SPRING ? R : Math.sqrt(Math.max(0, R * R - (y - SPRING) * (y - SPRING))));
        const q = (a, y) => { const x = half(y) * (a / 5 - 1); return [x, y]; }, P = [q(i, ya), q(i + 1, ya), q(i + 1, yb), q(i, ya), q(i + 1, yb), q(i, yb)];
        for (const [x, y] of P) { const c = shade(x, y); b.p.push(x, y, Z + 0.004); b.n.push(0, 0, 1); b.c.push(c.r, c.g, c.b); }
      } }
    ribbon('neon', -0.008, 0.008, Z + 0.03, 2.6, 2.6);
    ribbon('halo', 0.004, 0.24, Z + 0.02, 0.42, 0); ribbon('halo', 0.004, 0.07, Z + 0.021, 0.5, 0);
    ribbon('halo', -0.004, -0.2, Z + 0.02, 0.3, 0); ribbon('halo', -0.004, -0.06, Z + 0.021, 0.5, 0);

    // the floor: dark herringbone with a light polish, and a thin ring of light around the feet
    const cv = document.createElement('canvas'); cv.width = cv.height = 512;
    const g2 = cv.getContext('2d');
    g2.fillStyle = '#1c1020'; g2.fillRect(0, 0, 512, 512);
    const plank = (x, y, w, h) => {                          // in steps of 32; the picture goes on at its edges
      const k = rnd(0.84, 1.1);
      g2.fillStyle = `rgb(${Math.round(84 * k)},${Math.round(54 * k)},${Math.round(76 * k)})`;
      for (const dx of [0, -16, 16]) for (const dy of [0, -16, 16]) g2.fillRect((x + dx) * 32 + 1, (y + dy) * 32 + 1, w * 32 - 2, h * 32 - 2);
    };
    for (let k = 0; k < 16; k++) for (const m of [0, 8]) { plank((k + m) % 16, k, 4, 1); plank((k + 4 + m) % 16, (k + 13) % 16, 1, 4); }
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(15, 15); tex.rotation = Math.PI / 4; tex.anisotropy = 8;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.MeshStandardMaterial({map: tex, roughness: 0.5, metalness: 0, transparent: true, opacity: 0.93}));
    floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, Z + 6);
    const ring = (r0, r1, c0, c1) => { const b = part('ring'), n = 96;
      for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, e = (i + 1) / n * Math.PI * 2, f = x => along(0.5 + 0.5 * Math.sin(x));
        for (const [r, t, k] of [[r0, a, c0], [r1, e, c1], [r1, a, c1], [r0, a, c0], [r0, e, c0], [r1, e, c1]]) { const c = f(t); b.p.push(Math.sin(t) * r, 0.004, Math.cos(t) * r); b.n.push(0, 1, 0); b.c.push(c.r * k, c.g * k, c.b * k); } } };
    ring(0.715, 0.727, 1.5, 1.5); ring(0.727, 0.98, 0.16, 0); ring(0.45, 0.715, 0, 0.12);

    const add = {blending: THREE.AdditiveBlending, transparent: true, depthWrite: false};
    const mats = {solid: new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.74, metalness: 0}), panel: new THREE.MeshBasicMaterial({vertexColors: true}), wash: new THREE.MeshBasicMaterial({vertexColors: true}),
      strip: new THREE.MeshBasicMaterial({vertexColors: true}), neon: new THREE.MeshBasicMaterial({vertexColors: true, side: THREE.DoubleSide}), halo: new THREE.MeshBasicMaterial({vertexColors: true, side: THREE.DoubleSide, ...add}),
      ring: new THREE.MeshBasicMaterial({vertexColors: true, side: THREE.DoubleSide, ...add})};
    const mirror = new THREE.Group();
    mirror.scale.y = -1;                                     // the polished floor shows the room upside down, faintly
    for (const [name, b] of Object.entries(parts)) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(b.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(b.n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(b.c, 3));
      const m = new THREE.Mesh(g, mats[name]);
      m.renderOrder = name === 'ring' ? 3 : name === 'halo' ? 2 : 0;
      set.add(m);
      if (name !== 'ring' && name !== 'strip' && !low) mirror.add(new THREE.Mesh(g, mats[name]));
    }
    floor.renderOrder = 1;
    set.add(mirror, floor);
    for (const g of [BOX, FLAT, HOOK, ROD, BALL, DISC, BOW, SNEAKER, PUMP, ...HUNG]) g.dispose();

    // 2026-12-16: a little more neutral (was 0xb79cff over 0x4a2035): the room's colours stay, its light is less violet
    const sky = new THREE.HemisphereLight(0xc4b6ec, 0x47303a, 0.5), lamps = {};
    set.add(sky);
    for (const [n, c, x, y, z, reach] of [['arch', 0xff5a86, 0, 1.5, Z + 0.45, 4], ['left', 0xffb488, -1.55, 1.75, Z + 1.15, 4], ['right', 0xffb488, 1.55, 1.75, Z + 1.15, 4], ['top', 0xdcc8f4, 0, 2.7, 0.5, 7], ['front', 0xf2dcf6, 0, 1.7, 2.8, 8]]) {
      const p = lamps[n] = new THREE.PointLight(c, 1, reach, 1.8); p.position.set(x, y, z); set.add(p);
    }
    // the same three lights as on the body: studio, soft, neon
    const MODES = {studio: {sky: 0.8, arch: 0.8, left: 2.6, right: 2.6, top: 7, front: 4, neon: 0.5, halo: 0.34, strip: 0.6, wash: 0.85, panel: 1, ring: 0.4, warm: 0xffbe98, up: 0xe8dcf4},
      soft: {sky: 1.5, arch: 0.5, left: 3.2, right: 3.2, top: 10, front: 6, neon: 0.34, halo: 0.16, strip: 0.6, wash: 1.05, panel: 1.35, ring: 0.22, warm: 0xffc8a2, up: 0xffe2cc},
      neon: {sky: 0.5, arch: 3, left: 2.6, right: 2.6, top: 4, front: 2, neon: 1, halo: 0.95, strip: 0.6, wash: 0.6, panel: 0.75, ring: 1.1, warm: 0xff5f9c, up: 0xa874ff}};
    let ver = 0;
    function light(mode) {
      const m = MODES[mode] || MODES.studio;
      sky.intensity = m.sky;
      for (const n of ['arch', 'left', 'right', 'top', 'front']) lamps[n].intensity = m[n];
      lamps.left.color.set(mode === 'neon' ? 0xff4f9a : m.warm); lamps.right.color.set(mode === 'neon' ? 0xff8446 : m.warm); lamps.top.color.set(m.up);
      for (const n of ['neon', 'halo', 'strip', 'panel', 'ring']) mats[n].color.setScalar(m[n]);
      mats.wash.color.set(mode === 'neon' ? 0xe07cff : 0xffffff).multiplyScalar(m.wash);
      ver++;
    }
    light('studio');

    // the room's picture, then the same picture softly out of focus on the stage (a lens: sharp at the body's distance)
    const rt = new THREE.WebGLRenderTarget(4, 4, {type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType)});
    const lens = new THREE.ShaderMaterial({depthTest: false, depthWrite: false, defines: {TAPS: low ? 12 : 26},
      uniforms: {tMap: {value: rt.texture}, tDepth: {value: rt.depthTexture}, texel: {value: new THREE.Vector2()}, near: {value: 0.1}, far: {value: 10}, focus: {value: 4}, power: {value: 1}, most: {value: 10}},
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `varying vec2 vUv; uniform sampler2D tMap, tDepth; uniform vec2 texel; uniform float near, far, focus, power, most;
        float dist(vec2 p){ return near * far / (far - texture2D(tDepth, p).x * (far - near)); }
        float coc(float d){ return clamp(power * abs(1.0 / focus - 1.0 / d), 0.7, most); }
        void main(){
          float r = coc(dist(vUv)), w = 1.0; vec3 c = min(texture2D(tMap, vUv).rgb, vec3(6.0));
          for (int i = 0; i < TAPS; i++) {
            float f = sqrt((float(i) + 0.5) / float(TAPS)) * r, a = float(i) * 2.39996;
            vec2 p = vUv + vec2(cos(a), sin(a)) * f * texel;
            float k = smoothstep(f - 1.5, f + 0.5, coc(dist(p))) + 0.02;
            c += min(texture2D(tMap, p).rgb, vec3(6.0)) * k; w += k;
          }
          gl_FragColor = vec4(c / w, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          gl_FragColor.rgb += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 160.0;
        }`});
    const sheet = new THREE.Scene(), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), lens), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), size = new THREE.Vector2();
    quad.frustumCulled = false; sheet.add(quad);
    let drawn = '', cam = null;
    return {scene, light, get calls() { return Object.keys(parts).length; },
      // the body's floor spot, and the camera's turn: the room stands behind the body from every side
      place(x, y, z) { set.position.set(x, y, z); set.updateMatrixWorld(true); ver++; },
      draw(renderer, camera, target, turn) {
        renderer.getDrawingBufferSize(size);
        const k = Math.min(1, (low ? 700 : 1080) / Math.max(1, size.y)), w = Math.max(2, Math.round(size.x * k)), h = Math.max(2, Math.round(size.y * k));
        const off = camera.position.clone().sub(target), focus = off.length();
        const key = [w, h, ver, camera.aspect, camera.near, camera.far, target.x, target.y, target.z, focus, off.y].map(n => Number(n).toFixed(4)).join();
        if (key !== drawn) {
          if (rt.width !== w || rt.height !== h) rt.setSize(w, h);
          // the room stays where it is and a second camera looks at it as if nobody had turned
          cam ||= camera.clone();
          cam.copy(camera, false);
          const flatR = Math.hypot(off.x, off.z), spot = set.position;
          cam.position.set(target.x - spot.x, target.y, target.z - spot.z).applyAxisAngle(V(0, 1, 0), -turn).add(V(spot.x, off.y, spot.z + flatR));
          cam.lookAt(cam.position.x, target.y, cam.position.z - flatR);
          cam.updateMatrixWorld(true);
          renderer.setRenderTarget(rt);
          renderer.render(scene, cam);
          renderer.setRenderTarget(null);
          const u = lens.uniforms;
          u.texel.value.set(1 / w, 1 / h); u.near.value = camera.near; u.far.value = camera.far; u.focus.value = focus; u.power.value = h * 0.042; u.most.value = h * 0.0135;
          drawn = key;
        }
        renderer.render(sheet, flat);
      },
      dispose() {
        set.traverse(o => { if (o.isMesh) o.geometry.dispose(); });
        for (const m of [...Object.values(mats), floor.material, lens]) m.dispose();
        tex.dispose(); quad.geometry.dispose(); rt.depthTexture.dispose(); rt.dispose();
      }};
  }

  // ---- pictures from the models (phase 2): one piece alone on a see-through background, the same light and angle for
  // every piece, posed like the stage. One at a time (a queue), each after an idle moment, so the stage never waits;
  // kept in memory as blob: URLs, and on this PC (KEPT PICTURES below); only while the 3D switch is on.
  // Polite to savegarage.dev (a free host; review of 2026-12-10): at most THUMB_WAIT pictures wait (the newest win, the
  // oldest waiting are dropped), one starts at most every THUMB_GAP ms, a picture whose card left the page or the view
  // (opts.alive() false) is skipped just before it starts, thumbCancel() empties the queue, a picture made once is kept.
  const THUMB_WAIT = 8, THUMB_GAP = 1000;
  const thumbs = new Map(), waiting = [];
  let thumbV = null, thumbHost = null, pumping = false, lastThumb = -Infinity;
  // 2026-12-11 review: thumbClose() counts up thumbGen and stops the model download on its way (thumbCtl): a picture
  // being drawn then stops after its next step, so no new hidden viewer is made after the close
  let thumbGen = 0, thumbCtl = null;
  const hooks = {draw: (...a) => drawThumb(...a), now: () => Date.now(), sleep: ms => new Promise(r => setTimeout(r, ms))};   // tests replace these
  // 2026-12-22 KEPT PICTURES: a picture made once stays on this PC (the browser's own storage: nothing of the save, nothing leaves the PC), so the
  // next time a shelf has its pictures at once, and savegarage.dev is asked for a model once, not on every visit. The PICS_KEEP newest; without
  // that storage (a private window) it is as before. PICS_V goes up when drawThumb() draws a piece in another way.
  const PICS_V = 1, PICS_KEEP = 4000;
  let picsDb = null, picsN = -1;
  const pics = () => picsDb ||= new Promise(res => {
    try {
      const r = indexedDB.open('axo-piece-pictures', 1);
      r.onupgradeneeded = () => { r.result.createObjectStore('p', {keyPath: 'k'}).createIndex('t', 't'); };
      r.onsuccess = () => res(r.result); r.onerror = r.onblocked = () => res(null);
    } catch { res(null); }
  });
  const inPics = async (mode, fn) => { const db = await pics(); return db ? new Promise(res => { try { const q = fn(db.transaction('p', mode).objectStore('p')); q.onsuccess = () => res(q.result); q.onerror = () => res(null); } catch { res(null); } }) : null; };
  hooks.kept = {
    on: () => { try { return typeof indexedDB !== 'undefined' && !!indexedDB; } catch { return false; } },
    get: async k => (await inPics('readonly', s => s.get(k)))?.b || null,
    async put(k, b) {
      await inPics('readwrite', s => s.put({k, b, t: Date.now()}));
      picsN = picsN < 0 ? await inPics('readonly', s => s.count()) || 0 : picsN + 1;
      if (picsN <= PICS_KEEP + 200) return;
      for (const x of await inPics('readonly', s => s.index('t').getAllKeys(null, picsN - PICS_KEEP)) || []) await inPics('readwrite', s => s.delete(x));   // the oldest go
      picsN = PICS_KEEP;
    }
  };
  // (the file and the colour are in its name: a new model on the server or another colour makes a new picture)
  const patternOf = (id, g) => { try { return window.Stage3DMore?._t?.decoOf?.(id, g.more) || (g.more?.print ? 'print' : ''); } catch { return ''; } };      // (a piece with a painted pattern: its picture made anew when the pattern is another one: 2)
  const picName = (who, id, size, g) => [PICS_V, who, id, size, JSON.stringify(g.src?.web || ''), (g.tint || []).join('.'), ...(patternOf(id, g) ? [patternOf(id, g) + '2'] : [])].join(':');
  async function fromKept(job) {
    const g = itemOf(await charIndex(job.who), job.who, job.id), b = g ? await hooks.kept.get(picName(job.who, job.id, job.size, g)) : null;
    return b ? URL.createObjectURL(b) : '';
  }
  const idle = () => new Promise(r => (typeof requestIdleCallback === 'function' ? requestIdleCallback(() => r(), {timeout: 1200}) : setTimeout(r, 50)));
  function thumb(who, piece, size = 256, opts = {}) {
    if (!enabled()) return Promise.reject(failure('off'));
    if (!WHO.includes(who)) return Promise.reject(new TypeError("who must be 'lucia' or 'jason'"));
    const id = hexItem(piece && typeof piece === 'object' ? piece.item : piece), st = stateOf(piece);
    if (!id) return Promise.reject(failure('none'));
    stateIs(id, st);
    size = Math.max(64, Math.min(512, Math.round(Number(size) || 256)));
    const key = `${who}:${id}:${size}` + (st ? ':' + st : '');
    if (thumbs.has(key)) return thumbs.get(key);
    let job;
    // 2026-12-11 repair: the job keeps the close count from when it was asked (gen): a close while it waits its turn stops it too
    const p = new Promise((resolve, reject) => { job = {who, id, size, gen: thumbGen, resolve, reject, alive: typeof opts.alive === 'function' ? opts.alive : () => true}; });
    thumbs.set(key, p);
    p.catch(() => { if (thumbs.get(key) === p) thumbs.delete(key); });
    const queue = () => { waiting.push(job); while (waiting.length > THUMB_WAIT) waiting.shift().reject(failure('dropped')); void pump(); };
    if (hooks.kept.on()) void fromKept(job).then(url => { if (url) job.resolve(url); else queue(); }, queue); else queue();
    return p;
  }
  const here = job => { const idx = indexLoaded.get(job.who), g = idx ? itemOf(idx, job.who, job.id) : null; return !!g && bytesKept.has(g.src?.web?.file); };
  async function pump() {
    if (pumping) return;
    pumping = true;
    try {
      while (waiting.length) {
        const job = waiting.pop();               // the newest first
        const ok = () => { try { return job.gen === thumbGen && enabled() && job.alive() !== false; } catch { return false; } };
        if (!ok()) { job.reject(failure('gone')); continue; }
        const own = here(job), wait = own ? 0 : lastThumb + THUMB_GAP - hooks.now();   // (2.2.0: a model that is here already asks nobody: no wait)
        if (wait > 0) {
          await hooks.sleep(wait);
          if (!ok()) { job.reject(failure('gone')); continue; }
        }
        if (!own) lastThumb = hooks.now();
        try { job.resolve(await hooks.draw(job.who, job.id, job.size, job.gen)); } catch (e) { job.reject(e); }
      }
    } finally { pumping = false; thumbRest(); }
  }
  // 2026-12-23 ONEFIG (one 3D context on the graphics card, wholly): the hidden picture viewer is a WebGL context of its own beside the figure.
  // Once no picture was asked for THUMB_IDLE ms it goes (its context is given back); the next picture makes it again (pictures made stay)
  const THUMB_IDLE = 6000;
  let thumbIdleT = 0;
  function thumbRest() {
    clearTimeout(thumbIdleT);
    if (!thumbV) return;
    thumbIdleT = setTimeout(() => {
      thumbIdleT = 0;
      if (pumping || waiting.length || !thumbV) return;
      try { thumbV.dispose(); } catch { /* gone */ }
      try { if (thumbHost) thumbHost.remove(); } catch { /* gone */ }
      thumbV = null; thumbHost = null;
    }, THUMB_IDLE);
  }
  function thumbCancel() { while (waiting.length) waiting.shift().reject(failure('dropped')); }
  // the studio closed: the queue goes and the hidden picture viewer frees its WebGL context
  function thumbClose() {
    thumbCancel();
    thumbGen++;
    try { if (thumbCtl) thumbCtl.abort(); } catch { /* done */ }
    thumbCtl = null;
    try { if (thumbV) thumbV.dispose(); } catch { /* gone */ }
    try { if (thumbHost) thumbHost.remove(); } catch { /* gone */ }
    thumbV = null; thumbHost = null;
  }
  async function drawThumb(who, id, size, gen = thumbGen) {
    if (!enabled()) throw failure('off');
    // 2026-12-11 review: after every wait: the studio closed (thumbClose) or 3D was turned off, so this picture stops
    // (gen: the close count when the picture was asked; 2026-12-11 repair)
    if (gen !== thumbGen) throw failure('gone');
    const signal = (thumbCtl ||= new AbortController()).signal, gone = () => gen !== thumbGen || !enabled();
    const goOn = () => { if (gone()) throw failure('gone'); };
    const idx = await charIndex(who); await moreReady();
    const g = itemOf(idx, who, id);   // 2.1.11: an NPC clothes piece too
    goOn();
    if (!g) throw failure('none');
    let buf;
    try { buf = await bytesOf(g.src.web.file, {bytes: 0}, signal); } catch (e) { throw e && e.name === 'AbortError' ? failure('gone') : e; }
    goOn();
    await idle();
    goOn();
    const {THREE, V} = await modules();
    goOn();
    if (!thumbV || !thumbV.renderer) {
      const host = thumbHost = document.createElement('div');
      host.setAttribute('aria-hidden', 'true');
      Object.assign(host.style, {position: 'fixed', left: '-10000px', top: '0', width: '512px', height: '512px', pointerEvents: 'none'});
      document.body.append(host);
      clearTimeout(thumbIdleT); thumbIdleT = 0;   // (ONEFIG: it is in use again)
      thumbV = new V.Viewer(host, {view: [0.42, 0.14, 1], quality: 'web', floor: false, backdrop: null, lights: 'studio'});
      thumbV.ro.disconnect();
      thumbV.renderer.setPixelRatio(1);
      thumbV.renderer.toneMappingExposure = 1.08;
      thumbV.scene.environmentIntensity = 0.85;
      thumbV.key.intensity = 2.0; thumbV.rim.intensity = 1.6;
    }
    const v = thumbV;
    v.renderer.setSize(size, size, false);
    v.camera.aspect = 1; v.camera.updateProjectionMatrix();
    const obj = await v.show(asSrc(buf));
    if (gone()) { try { v.clear(); } catch { /* gone */ } throw failure('gone'); }   // the piece goes too (a closed viewer kept it)
    if (g.more && window.Stage3DMore) { await window.Stage3DMore.dress(THREE, obj, g.more); if (gone()) { try { v.clear(); } catch { /* gone */ } throw failure('gone'); } }
    // 2.1.11: in its own colour, as the figure draws it (a file that leaves its colour to the preset: viewer3d's tint on every material)
    if (rgbOk(g.tint)) {
      const c = new THREE.Color().setRGB(g.tint[0] / 255, g.tint[1] / 255, g.tint[2] / 255, THREE.SRGBColorSpace);
      obj.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) if (m && m.color) { m.color.copy(c); m.needsUpdate = true; } });
    }
    if (window.Stage3DMore && window.Stage3DMore.deco) { try { window.Stage3DMore.deco(obj, id, g.more); } catch (e) { try { console.warn('3D pattern picture:', e); } catch { /* no console */ } } }   // 2026-12-25 the crosses on the Chrome Hearts jeans: in the small picture too
    if (g.hair && HAIR()) { try { HAIR().comb(THREE, v, obj, false); HAIR().light(THREE, v, obj); } catch (e) { try { console.warn('3D hair picture:', e); } catch { /* no console */ } } }
    const bones = new Map();
    obj.traverse(o => { if (o.isBone && !bones.has(o.name)) bones.set(o.name, o); });
    const r = relaxArms(THREE, bones, obj, POSES.relaxed);
    moveHelpers(THREE, obj, r ? r.armTurn : null, POSES.relaxed);
    obj.traverse(o => { if (o.isSkinnedMesh) o.skeleton.update(); });
    obj.updateMatrixWorld(true);
    // framed on the piece as posed; a pair of gloves: on the right glove alone (both would be two specks)
    const box = new THREE.Box3(), p = new THREE.Vector3();
    const all = new THREE.Box3().setFromObject(obj, true), cx = all.getCenter(new THREE.Vector3()).x;
    obj.traverse(o => {
      if (!o.isMesh || !o.visible) return;
      // 2.2.0: strand hair is one small ribbon drawn many times: its position is that ribbon's, not the hair's (the picture was a dot)
      if (o.isLineSegments2) { o.geometry.computeBoundingBox(); if (o.geometry.boundingBox) box.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)); return; }
      const n = o.geometry.getAttribute('position')?.count || 0;
      for (let i = 0; i < n; i++) {
        o.getVertexPosition(i, p); p.applyMatrix4(o.matrixWorld);
        if (g.slot !== 'gloves' || p.x < cx) box.expandByPoint(p);
      }
    });
    if (!box.isEmpty()) {
      const c = box.getCenter(new THREE.Vector3()), r = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 0.02);
      const dist = r / Math.sin(THREE.MathUtils.degToRad(v.camera.fov) / 2) * 1.02;
      v.camera.near = dist / 100; v.camera.far = dist * 10; v.camera.updateProjectionMatrix();
      v.controls.target.copy(c);
      v.camera.position.copy(c).addScaledVector(v.view, dist);
      v.controls.update();
    } else v.frame();
    v.render();
    const blob = await new Promise(res => v.renderer.domElement.toBlob(res, 'image/webp', 0.9));   // the frame as drawn now
    v.clear();
    goOn();                                     // closed while the picture was made: no blob: URL is handed out
    if (!blob) throw failure('bad');
    if (hooks.kept.on()) void hooks.kept.put(picName(who, id, size, g), blob).catch(() => {});
    return URL.createObjectURL(blob);
  }

  // ---- the stage's own buttons (2026-12-11): small line pictures drawn here
  const svg = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const ICONS = {
    full: svg('<circle cx="12" cy="4.2" r="2.2"/><path d="M8.2 9.2h7.6M9.4 9.2v5.3h.9v6.8M14.6 9.2v5.3h-.9v6.8M8.2 9.2 7 14.4M15.8 9.2l1.2 5.2M12 15.5v5.8"/>'),
    face: svg('<path d="M3.5 8V5.5a2 2 0 0 1 2-2H8M16 3.5h2.5a2 2 0 0 1 2 2V8M20.5 16v2.5a2 2 0 0 1-2 2H16M8 20.5H5.5a2 2 0 0 1-2-2V16"/><path d="M8 10.8a4 4.3 0 0 1 8 0V12a4 4.6 0 0 1-8 0z"/><path d="M10.6 13.9c.8.7 2 .7 2.8 0"/>'),
    top: svg('<path d="M8.5 3.5 3.2 6.2l1.7 4.6 2.3-.8v10.5h9.6V10l2.3.8 1.7-4.6-5.3-2.7a3.6 3.6 0 0 1-7 0z"/>'),
    legs: svg('<path d="M7 3.5h10l1.3 17h-4.4L12 10.2l-1.9 10.3H5.7z"/><path d="M6.7 7h10.6"/>'),
    feet: svg('<path d="M3.5 8.2v9.3h17v-1.7c0-1.9-1.5-2.7-3.4-3.1-2-.4-3.3-1.8-4.4-4.2-1.2 1-3.3 1.3-5.2.6z"/><path d="M3.5 14.7h17M11.3 10.7l1.6-.9M13 12.4l1.5-1"/>'),
    left: svg('<path d="M4.2 9.5A8.3 8.3 0 1 1 4 14.2"/><path d="M3.6 4.6l.5 5 5-.6"/>'),
    right: svg('<path d="M19.8 9.5A8.3 8.3 0 1 0 20 14.2"/><path d="M20.4 4.6l-.5 5-5-.6"/>'),
    settings: svg('<path d="M4 7h9M17.5 7H20M4 17h2.5M11 17h9"/><circle cx="15.2" cy="7" r="2.3"/><circle cx="8.8" cy="17" r="2.3"/>'),
    room: svg('<path d="M4 20.5V5.5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v15M2.8 20.5h18.4"/><path d="M12 8.6a1.5 1.5 0 1 1 1.2-2.3M12 8.6v1.3l-5 3.6h10l-5-3.6"/>'),
    big: svg('<path d="M3.8 9V3.8H9M15 3.8h5.2V9M20.2 15v5.2H15M9 20.2H3.8V15"/><path d="M3.8 3.8l5.6 5.6M20.2 3.8l-5.6 5.6M20.2 20.2l-5.6-5.6M3.8 20.2l5.6-5.6"/>'),
    close: svg('<path d="M6 6l12 12M18 6 6 18"/>')};
  // the whole-window view needs a modal <dialog> (it stands over every part of the page, whatever holds the stage)
  const bigOk = () => { try { return typeof document.createElement('dialog').showModal === 'function'; } catch { return false; } };
  const SHOWN_VIEWS = ['full', 'face', 'top', 'legs', 'feet'];
  const KEY_VIEWS = ['full', 'face', 'top', 'legs', 'feet', 'hands', 'back'];   // the number keys 1 to 7
  const PARTS = {head: 'face', shoes: 'feet'};                                   // other words for a view
  const STEP = Math.PI / 4;                                                       // one press of a turn button
  const FIT_H = 0.53;                                                             // Full body: half the share of the height the body takes, 1.06 = 3% room each end
  // a driver that draws in software, or a phone: no room unless the user asks for it
  const slowGpu = name => typeof name === 'string' && /swiftshader|llvmpipe|softpipe|software|basic render/i.test(name);
  // the body's light: the studio (warm key, cool rim), a soft even light, or neon (pink and orange from the sides; the
  // front light stays white, so a colour is still the clothes' own)
  const LIGHTS = {studio: {key: [0xfff0e2, 2.4], fill: [0xe2e6ff, 0.55], rim: [0xb8c8ff, 1.9], env: 0.62, ground: 0.42, roomRim: 0xffc2d6},
    soft: {key: [0xfff4ea, 1.15], fill: [0xfff0f4, 0.9], rim: [0xffe6dc, 0.7], env: 0.98, ground: 0.26},
    neon: {key: [0xfff6ff, 1.5], fill: [0xff3d92, 1.7], rim: [0xff8a3c, 4.2], env: 0.42, ground: 0.46}};
  const cubicOut = k => 1 - Math.pow(1 - k, 3);

  class Stage {
    constructor(el, {lang, tier, credit = false, pose = 'relaxed', notes = true, ink = null} = {}) {
      this.inkOpt = ink;
      style();
      this.el = el;
      this.notes = notes !== false;             // false: the page names pieces without a model itself (Outfit Studio 2)
      this.W = words(lang);
      this.tier = tier === 'hd' || tier === 'face' ? tier : 'web';
      this.pose = POSES[pose] ? pose : 'rest';
      this.opt = viewSettings();
      this.seq = 0;
      this.ctl = new AbortController();
      this.who = '';
      this.bodyFile = ''; this.files = new Map();   // the model file of the body and of each piece on show (a tier change)
      this.hidden = new Set(); this.lit = '';       // pieces not drawn; the piece that shines (8 hex digits)
      this.viewName = 'full'; this.goal = null; this.mute = 0;
      this.bodyFor = 0; this.basing = null;     // 2026-12-11 review: the call whose body is loading; the loadBase running
      this.root = document.createElement('div');
      this.root.className = 's3d';
      this.root.tabIndex = 0;
      this.root.setAttribute('role', 'group');
      this.root.innerHTML = '<div class="s3d-canvas"></div><div class="s3d-veil"><div><div class="s3d-ring"></div><p></p></div></div>'
        + '<div class="s3d-bar"><i></i></div><div class="s3d-wait" aria-hidden="true"></div><div class="s3d-hint"></div><div class="s3d-note" role="status"></div><div class="s3d-credit"></div>'
        + '<div class="s3d-top s3d-tl"></div><div class="s3d-top"></div><div class="s3d-cams" role="toolbar"></div><div class="s3d-set" role="group" hidden></div>';
      this.$ = sel => this.root.querySelector(sel);
      this.$('.s3d-veil p').textContent = this.W.loading;
      this.$('.s3d-hint').textContent = this.W.hint;
      this.$('.s3d-credit').textContent = credit ? this.W.credit : '';
      this.root.setAttribute('aria-label', this.W.credit);
      this.buttons();
      this.root.addEventListener('keydown', e => this.key(e));
      el.classList.remove('s3d-is-failed');
      el.append(this.root);
      this.failed = '';
      if (!enabled()) { this.fail('off'); return; }
      this.ready = this.start();
    }
    emit(type, detail) { try { this.el.dispatchEvent(new CustomEvent(type, {detail, bubbles: true})); } catch { /* gone */ } }
    fail(reason) {
      if (this.failed) return;
      this.failed = reason;
      // back in the page first: the page shows its flat stage there (even when the last picture there fails too)
      if (this.isBig) { try { this.big(false); } catch { /* back in the page; the picture is gone anyway */ } }
      this.el.classList.add('s3d-is-failed');
      queueMicrotask(() => this.emit('stage3d-failed', {reason}));
    }

    // ---- the buttons on the stage: the camera row, the room switch, View settings
    buttons() {
      const W = this.W, make = (cls, html, label) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = cls; b.innerHTML = html;
        if (label) { b.setAttribute('aria-label', label); b.title = label; }
        return b;
      };
      const cams = this.$('.s3d-cams');
      cams.setAttribute('aria-label', W.camera);
      const word = {full: W.camFull, face: W.camFace, top: W.camTop, legs: W.camLegs, feet: W.camShoes};
      this.camBtns = SHOWN_VIEWS.map(v => {
        const b = make('', ICONS[v] + '<span></span>');
        b.dataset.view = v; b.querySelector('span').textContent = word[v];
        b.setAttribute('aria-pressed', String(v === 'full'));
        b.addEventListener('click', () => this.view(v));
        cams.append(b);
        return b;
      });
      for (const dir of [-1, 1]) {
        const b = make('is-turn', ICONS[dir < 0 ? 'left' : 'right'], dir < 0 ? W.turnLeft : W.turnRight);
        // a press turns 45 degrees at once; held, the body goes on turning and stops at the next 45 degrees
        const stop = () => { clearTimeout(this.holdT); b.classList.remove('is-held'); if (this.spin) this.spinEnd(); };
        b.addEventListener('pointerdown', e => {
          if (e.button) return;
          try { b.setPointerCapture(e.pointerId); } catch { /* fine without */ }
          b.classList.add('is-held');
          this.turn(dir);
          clearTimeout(this.holdT);
          this.holdT = setTimeout(() => this.spinStart(dir), 340);
        });
        for (const n of ['pointerup', 'pointercancel', 'lostpointercapture', 'blur']) b.addEventListener(n, stop);
        b.addEventListener('contextmenu', e => e.preventDefault());          // a long press on a phone
        b.addEventListener('click', e => { if (!e.detail) this.turn(dir); });   // the keyboard; a press has turned already
        cams.append(b);
      }
      const top = this.$('.s3d-top:not(.s3d-tl)');   // the bar on the right (the big view's bar on the left comes first)
      this.roomBtn = make('', ICONS.room + '<b></b><span class="s3d-tog" aria-hidden="true"></span>', W.roomTip);
      this.roomBtn.querySelector('b').textContent = W.room;
      this.roomBtn.setAttribute('role', 'switch');
      this.roomBtn.addEventListener('click', () => this.set({room: !this.settings().room}));
      this.setBtn = make('', ICONS.settings + '<b></b>', W.settings);
      this.setBtn.querySelector('b').textContent = W.settings;
      this.setBtn.setAttribute('aria-expanded', 'false');
      this.setBtn.addEventListener('click', () => this.panel(!this.panelOpen));
      top.append(this.roomBtn, this.setBtn);
      // 2026-12-12 (the owner: "a bigger image of the dummy, so people can really see it better"): the 3D view over the
      // whole window, and back with the same button (then an X), or Esc. In the top left corner, apart from the bar on
      // the right (three buttons there reached the head of the body in a narrow stage); the note moves under it. Its bar
      // comes first in the page, so the Tab key reaches it first, as the eye does; while big it always shows (the X)
      if (bigOk()) {
        this.bigBtn = make('s3d-bigb', '', W.bigTip);
        this.bigBtn.addEventListener('click', () => this.big(!this.isBig));
        this.$('.s3d-tl').append(this.bigBtn);
        this.root.classList.add('has-big');
        this.bigMark();
      }
      this.away = e => { if (this.panelOpen && !this.$('.s3d-set').contains(e.target) && !this.setBtn.contains(e.target)) this.panel(false); };
      this.marks();
    }
    // the big view's button: an icon with "Big view", or the X with "Close" while the view fills the window
    bigMark() {
      const b = this.bigBtn, W = this.W, on = !!this.isBig;
      if (!b) return;
      b.innerHTML = (on ? ICONS.close : ICONS.big) + '<b></b>';
      b.querySelector('b').textContent = on ? W.bigClose : W.big;
      b.setAttribute('aria-label', on ? W.bigCloseTip : W.bigTip);
      b.title = on ? W.bigCloseTip : W.bigTip;
    }
    // the stage over the whole window (on) or back in its place on the page (off). A modal <dialog> on the page's body:
    // nothing of the page lies over it or takes the keys, the page behind waits; Esc closes it (the browser's own way,
    // and key() for a key the stage gets first). The viewer, its WebGL picture and the camera stay the same; the body is
    // framed again for the new size, with the same view and turn
    big(on) {
      on = !!on;
      if (on === !!this.isBig || (on && (this.disposed || this.failed || !this.bigBtn))) return;
      const was = this.dlg;
      if (on) {
        const d = document.createElement('dialog');
        if (typeof d.showModal !== 'function') return;
        d.className = 's3d-full';
        d.setAttribute('aria-label', this.W.bigTip);
        d.addEventListener('close', () => { if (this.dlg === d) this.big(false); });   // an earlier dialog's late close event changes nothing
        // the browser's own Esc (the focus outside the stage): back at once; its close event waits for the next frame
        d.addEventListener('cancel', e => { if (this.dlg !== d) return; e.preventDefault(); this.big(false); });
        // the page behind does not scroll under it (the camera's own zoom and the settings' list still do); the style's
        // html:has(dialog.s3d-full[open]) rule holds the page itself still (no scroll bar, no keys) and frees its gutter
        d.addEventListener('wheel', e => { if (!e.target?.closest?.('.s3d-set')) e.preventDefault(); }, {passive: false});
        (document.body || document.documentElement).append(d);
        d.append(this.root);
        this.dlg = d; this.isBig = true;
        try { d.showModal(); } catch { this.dlg = null; this.isBig = false; this.el.append(this.root); d.remove(); return; }
      } else {
        this.dlg = null; this.isBig = false;
        if (this.root.parentNode !== this.el) this.el.append(this.root);
        if (was) { try { if (was.open) was.close(); } catch { /* closed already */ } was.remove(); }
      }
      this.root.classList.toggle('is-big', on);
      this.bigMark();
      if (!this.disposed) { try { this.bigBtn.focus({preventScroll: true}); } catch { /* fine without */ } }
      this.refit();
    }
    // the stage's size changed (the big view): its width classes, the picture and the frame at once, not after a moment
    refit() {
      this.sizeMark();
      const v = this.v;
      if (!v || this.disposed) return;
      this.sizeKey = `${this.root.clientWidth}x${this.root.clientHeight}`;
      try { v.resize(); } catch { /* the viewer's own */ }
      if (v.base) this.frameAgain(); else this.draw();
    }
    sizeMark() { const w = this.root.clientWidth; this.root.classList.toggle('is-narrow', w > 0 && w < 520); this.root.classList.toggle('is-tiny', w > 0 && w < 400); }
    // the small panel over the stage
    panel(open) {
      this.panelOpen = !!open;
      const P = this.$('.s3d-set');
      this.setBtn.setAttribute('aria-expanded', String(this.panelOpen));
      if (open) this.panelDraw();
      P.hidden = !open;
      try { document[open ? 'addEventListener' : 'removeEventListener']('pointerdown', this.away, true); } catch { /* no page */ }
    }
    panelDraw() {
      const W = this.W, P = this.$('.s3d-set'), now = this.settings(), idx = indexLoaded.get(this.who);
      P.setAttribute('aria-label', W.settings);
      P.textContent = '';
      const group = (title, key, list, wrap, note) => {
        const d = document.createElement('div'), h = document.createElement('h6'), s = document.createElement('div');
        h.textContent = title; s.className = 's3d-seg' + (wrap ? ' is-wrap' : ''); s.setAttribute('role', 'group'); s.setAttribute('aria-label', title);
        for (const [v, label] of list) {
          const b = document.createElement('button');
          b.type = 'button'; b.textContent = label; b.dataset.set = key; b.dataset.v = v;
          b.setAttribute('aria-pressed', String(now[key] === v));
          b.addEventListener('click', () => this.set({[key]: v}));
          s.append(b);
        }
        d.append(h, s);
        if (note) { const n = document.createElement('small'); n.textContent = note; d.append(n); }
        P.append(d);
      };
      group(W.light, 'light', [['studio', W.lightStudio], ['soft', W.lightSoft], ['neon', W.lightNeon]]);
      group(W.sharpness, 'quality', [['normal', W.sharpNormal], ['sharp', W.sharpHigh]], false, W.sharpNote);
      const have = (idx && idx.shapes) || [];
      if (have.length) {
        group(W.shape, 'shape', [['', W.shapeOwn], ['thin', W.shapeThin], ['regular', W.shapeRegular], ['toned', W.shapeToned], ['muscle', W.shapeMuscle]]
          .filter(([v]) => !v || have.includes(v)), true, W.shapeNote);
      }
      const b = document.createElement('button'), t = document.createElement('span'), k = document.createElement('span');
      b.type = 'button'; b.className = 's3d-line'; b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', String(now.room)); b.dataset.set = 'room';
      t.textContent = W.roomLong; k.className = 's3d-tog';
      b.append(t, k);
      b.addEventListener('click', () => this.set({room: !this.settings().room}));
      P.append(b);
      if (window.Stage3DBreathe) window.Stage3DBreathe.panel(this, P);   // 2026-12-23 (COSFIG) its switch
    }
    // the buttons show what is set
    marks() {
      const now = this.settings();
      if (this.roomBtn) this.roomBtn.setAttribute('aria-checked', String(now.room));
      for (const b of this.root.querySelectorAll('.s3d-set [data-set]')) {
        if (b.dataset.set === 'room') b.setAttribute('aria-checked', String(now.room)); else b.setAttribute('aria-pressed', String(now[b.dataset.set] === b.dataset.v));
      }
    }
    settings() {
      const o = this.opt;
      return {room: o.room == null ? !this.slow : o.room, light: o.light, quality: o.quality, shape: o.shape};
    }
    set(x) {
      const was = this.settings(), before = this.opt;
      this.opt = cleanSettings(x, this.opt);
      if (JSON.stringify(before) !== JSON.stringify(this.opt)) saveSettings(this.opt);
      const now = this.settings();
      this.marks();
      if (this.v && !this.disposed) {
        if (now.room !== was.room || now.light !== was.light) { const done = this.snap(260); this.lightUp(); this.roomShow(); this.draw(); done(); }
        if (now.shape !== was.shape) void this.reshape();
        if (now.quality !== was.quality && this.look) void this.setLook(this.look.who, this.look.pieces, {npc: this.look.npc, tones: this.look.tones, hair: this.look.hair, eyes: this.look.eyes, cos: this.look.cos, skin: this.look.skin});
      }
      return now;
    }

    async start() {
      try {
        const {THREE, V} = await modules();
        await new Promise(r => setTimeout(r));                              // (the page shows its cards first: the 3D view takes a moment to make)
        if (this.disposed) return false;
        this.THREE = THREE; this.V = V;
        this.v = new V.Viewer(this.$('.s3d-canvas'), {view: [0.32, 0.06, 1], quality: lowEnd() ? 'web' : 'hd',
          lights: 'studio', floor: true, backdrop: null});
        this.slow = lowEnd() || slowGpu(this.v.gpu);
        this.fitCull();
        this.dress();
        this.marks();
        // the stage resized (a narrow column, then a wide one): framed again, so the body never ends up tiny or cut off
        // (sizeKey: the size it was framed for; the big view frames at once, refit)
        this.sizeKey = '';
        this.ro = new ResizeObserver(() => {
          this.sizeMark();
          const now = `${this.root.clientWidth}x${this.root.clientHeight}`;
          if (now === this.sizeKey) return;
          this.sizeKey = now;
          clearTimeout(this.reframe);
          // (2026-12-23: a camera the user put somewhere stays there; a card opening beside the stage changed its size and the view jumped back)
          this.reframe = setTimeout(() => { if (!this.v || !this.v.base || this.disposed) return; if (this.mine) { try { this.v.resize(); } catch { /* the viewer's own */ } this.draw(); } else this.frameAgain(); }, 120);
        });
        this.ro.observe(this.root);
        this.sizeMark();
        return true;
      } catch (e) {
        this.fail(e && e.code === 'webgl' ? 'webgl' : 'module');
        return false;
      }
    }
    // the studio: softer shadow, a floor glow and a contact shadow, damped turning; the room behind it all
    dress() {
      const {THREE} = this, v = this.v;
      v.renderer.toneMappingExposure = 1.06;
      v.rim.position.set(-2.2, 3.2, -3.6);
      v.key.shadow.radius = 6;
      const radial = stops => {
        const c = document.createElement('canvas'); c.width = c.height = 256;
        const g = c.getContext('2d'), r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
        for (const [at, col] of stops) r.addColorStop(at, col);
        g.fillStyle = r; g.fillRect(0, 0, 256, 256);
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
      };
      const disc = (tex, op) => new THREE.Mesh(new THREE.PlaneGeometry(1, 1),
        new THREE.MeshBasicMaterial({map: tex, transparent: true, depthWrite: false, opacity: op, toneMapped: false}));
      this.halo = disc(radial([[0, 'rgba(255,170,140,0.30)'], [0.45, 'rgba(160,110,200,0.12)'], [1, 'rgba(0,0,0,0)']]), 1);
      this.contact = disc(radial([[0, 'rgba(0,0,0,0.75)'], [0.5, 'rgba(0,0,0,0.32)'], [1, 'rgba(0,0,0,0)']]), 0.55);
      for (const m of [this.halo, this.contact]) { m.rotation.x = -Math.PI / 2; m.visible = false; m.renderOrder = -1; v.scene.add(m); }
      const c = v.controls;
      c.enableDamping = true; c.dampingFactor = 0.085; c.rotateSpeed = 0.75; c.zoomSpeed = 0.9;
      c.minPolarAngle = 0.5; c.maxPolarAngle = Math.PI / 2 + 0.02;       // never over the top, never under the floor
      c.addEventListener('start', () => { this.drag = true; this.mine = true; this.tween = null; this.goal = null; this.spin = null; this.loop(); this.$('.s3d-hint').classList.add('is-gone'); });
      c.addEventListener('end', () => { this.drag = false; });
      this.root.addEventListener('wheel', () => { this.mine = true; this.tween = null; this.goal = null; this.loop(); }, {passive: true});
      // every picture goes through here: the lights and the room turn with the camera (the body turns on the spot, as on a
      // turntable, always lit from the same side), then the room, then the body over it
      const plain = v.render.bind(v);
      this.base0 = new THREE.Spherical().setFromVector3(v.view).theta;
      this.sph = new THREE.Spherical(); this.off = new THREE.Vector3();
      v.render = () => {
        if (this.mute || (this.shown && this.who === '')) return;   // (who '': the body in the viewer has no clothes on yet, see undressed)
        const r = v.renderer;
        if (!r || !r.capabilities || v.lost) { plain(); return; }
        this.sph.setFromVector3(this.off.copy(v.camera.position).sub(v.controls.target));
        v.lights.rotation.y = v.scene.environmentRotation.y = this.sph.theta - this.base0;
        this.sink();
        const R = this.room;
        if (!R || !R.on) { plain(); return; }
        try { R.draw(r, v.camera, v.controls.target, this.sph.theta); } catch { R.on = false; r.setRenderTarget(null); this.root.classList.remove('has-room'); plain(); return; }
        r.autoClear = false;
        r.clearDepth();
        r.render(v.scene, v.camera);
        r.autoClear = true;
      };
      this.lightUp();
      this.roomShow();
      if (this.room && this.room.on) {                          // the empty room at once, while the body is on its way
        this.homeAt(new THREE.Vector3(0, 0.86, 0), new THREE.Vector3(0.75, 1.72, 0.4));
        this.draw();
      }
    }
    draw() { if (this.v) this.v.render(); }
    lightUp() {
      const v = this.v, s = this.settings(), L = LIGHTS[s.light];
      v.key.color.set(L.key[0]); v.key.intensity = L.key[1];
      v.fill.color.set(L.fill[0]); v.fill.intensity = L.fill[1];
      v.rim.color.set(s.room && L.roomRim ? L.roomRim : L.rim[0]); v.rim.intensity = L.rim[1];
      v.scene.environmentIntensity = L.env;
      if (v.ground) v.ground.material.opacity = L.ground;
      if (this.room) this.room.light(s.light);
    }
    // the room on or off; made the first time it is wanted. Any trouble with it: the plain background
    roomShow() {
      const on = this.settings().room && !!(this.v.renderer && this.v.renderer.capabilities);
      if (on && !this.room && !this.noRoom) {
        try { this.room = makeRoom(this.THREE, this.slow); this.room.light(this.settings().light); } catch { this.noRoom = true; this.room = null; }
      }
      if (this.room) this.room.on = on;
      this.root.classList.toggle('has-room', !!(this.room && on));
      this.reach();
      if (this.v.base) this.floor();
    }
    // how far away the camera may go: inside the room's walls
    reach() {
      const v = this.v, d = v.home ? v.home.position.distanceTo(v.home.target) : 0;
      if (typeof d === 'number' && d > 0) v.controls.maxDistance = d * (this.room && this.room.on ? 1.3 : 3);
    }
    // the floor pieces under the body, after the viewer framed it
    floor() {
      const v = this.v, g = v.ground;
      if (!g || !g.visible) return;
      const s = g.scale.x, room = !!(this.room && this.room.on);
      this.halo.position.set(g.position.x, g.position.y + 0.001, g.position.z); this.halo.scale.setScalar(s * 1.9);
      this.contact.position.set(g.position.x, g.position.y + 0.002, g.position.z); this.contact.scale.setScalar(s * 0.62);
      this.halo.visible = !room;                                // the room's floor has its own ring of light
      this.contact.visible = true;
      if (this.room) this.room.place(g.position.x, g.position.y, g.position.z);
    }
    // 2026-12-23 other shoes on the same body: the floor goes under their soles (it stayed where the first shoes had it: a high heel, 7 cm lower
    // than a flat shoe, stood in the floor), and by more than 2 cm the view goes with it: the way the camera was going, or the same turn framed
    // again. Once the user has put the camera somewhere it stays there
    soles() {
      const {THREE} = this, v = this.v, g = v && v.base && v.ground, box = this.framed;
      if (!g || !g.visible || !v.home || !box) return;
      const low = this.lowest(), by = low - box.min.y;
      if (!(Math.abs(by) > 0.0005 && Math.abs(by) < 0.5)) return;
      box.min.y = low; g.position.y = low - 0.002;
      this.floor();
      const c = v.controls, at = v.camera.position.clone(), to = c.target.clone();
      this.homeAt(box.getCenter(new THREE.Vector3()), box.getSize(new THREE.Vector3()));
      v.camera.position.copy(at); c.target.copy(to); c.update();
      if (this.mine || this.drag || this.spin || Math.abs(by) <= 0.02) return;
      if (this.tween && this.goal) { this.view(this.viewName || 'full', 'auto'); return; }
      const pose = this.viewPose(this.viewName || 'full') || this.viewPose('full'), s = new THREE.Spherical().setFromVector3(at.sub(to));
      s.radius = pose.position.distanceTo(pose.target);
      c.target.copy(pose.target); v.camera.position.copy(pose.target).add(new THREE.Vector3().setFromSpherical(s)); c.update();
    }
    // the lowest point of the figure that is drawn (metres). Only the points under the ankle at rest are worked out, so it is quick
    lowest() {
      const v = this.v, root = v.base.root, p = new this.THREE.Vector3(), foot = v.base.bones.get('SKEL_L_Foot');
      let low = Infinity;
      root.updateMatrixWorld(true);
      const ankle = foot ? foot.getWorldPosition(p).y : Infinity;
      const look = o => {
        if (!o.visible) return;                    // (a piece the eye switched off, with all that hangs on it)
        const g = o.isMesh && !o.isLineSegments2 && o.geometry, pos = g && g.getAttribute('position'), e = o.matrixWorld.elements;
        if (pos && typeof o.getVertexPosition === 'function') {
          const ix = g.index && g.index.array, n = ix ? Math.min(ix.length, g.drawRange.count) : pos.count, done = new Uint8Array(pos.count);
          for (let q = 0; q < n; q++) {
            const i = ix ? ix[q] : q;
            if (done[i]) continue;
            done[i] = 1;
            if (e[1] * pos.getX(i) + e[5] * pos.getY(i) + e[9] * pos.getZ(i) + e[13] < ankle) low = Math.min(low, o.getVertexPosition(i, p).applyMatrix4(o.matrixWorld).y);
          }
        }
        o.children.forEach(look);
      };
      root.children.forEach(look);
      return low < Infinity ? low : this.framed.min.y;
    }
    // a still picture of the stage over the live one; done() fades it out over the changed stage, so nothing ever
    // flashes and no piece is see-through on the way. Not while the camera moves (the still would lag behind)
    snap(ms) {
      const v = this.v, none = () => {};
      if (!(this.shown || (this.room && this.room.on)) || REDUCED() || this.drag || this.tween || this.mute || (this.shown && this.who === '')) return none;
      try {
        const live = v.renderer.domElement, c = document.createElement('canvas');
        this.draw();
        c.className = 's3d-shot'; c.width = live.width; c.height = live.height;
        c.getContext('2d').drawImage(live, 0, 0);
        this.$('.s3d-canvas').append(c);
        const gone = () => c.remove();
        return () => {
          c.style.transition = `opacity ${ms}ms ease-out`;
          requestAnimationFrame(() => { c.style.opacity = '0'; });
          setTimeout(gone, ms + 80);
        };
      } catch { return none; }
    }

    // drawing while the camera moves (damping, a camera move), then idle again: nothing runs when nothing changes
    loop() {
      if (this.raf || !this.v || this.disposed) return;
      let still = 0;
      const step = () => {
        this.raf = 0;
        if (!this.v || this.disposed) return;
        if (this.tween) this.tween();
        const moved = this.v.controls.update(), sways = this.sway();
        if (this.pulse) this.pulse();
        if (!moved && (this.tween || this.pulse) || sways) this.v.render();
        still = moved || this.tween || this.pulse || sways ? 0 : still + 1;
        if (still < 12) this.raf = requestAnimationFrame(step);
        else this.v.render();
      };
      this.raf = requestAnimationFrame(step);
    }
    // 2.2.0 the loose hair stays a little behind while she is turned, and swings back (stage3d-hair.js turned): true while it moves
    sway() {
      const H = HAIR(), v = this.v;
      if (!H || !v.base || REDUCED()) return false;
      const now = this.off.copy(v.camera.position).sub(v.controls.target), turn = Math.atan2(now.x, now.z);
      let by = this.turnAt == null ? 0 : turn - this.turnAt;
      this.turnAt = turn;
      if (by > Math.PI) by -= 2 * Math.PI; else if (by < -Math.PI) by += 2 * Math.PI;
      return H.turned(v, Math.abs(by) < 1 ? by : 0, performance.now());
    }
    key(e) {
      if (e.key === 'Escape' && this.panelOpen) { this.panel(false); this.setBtn.focus?.(); e.preventDefault(); e.stopPropagation?.(); return; }
      if (e.key === 'Escape' && this.isBig) { this.big(false); e.preventDefault(); e.stopPropagation?.(); return; }   // the settings first, then the big view
      if (!this.v || !this.shown || e.altKey || e.ctrlKey || e.metaKey || e.target?.closest?.('.s3d-set')) return;
      const k = e.key;
      if (/^[1-7]$/.test(k)) { this.view(KEY_VIEWS[Number(k) - 1]); e.preventDefault(); return; }
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '=', '-', '_'].includes(k)) return;
      e.preventDefault();
      this.mine = true; this.tween = null; this.goal = null;
      if (k === 'ArrowLeft' || k === 'ArrowRight') { this.sway(); this.v.rotate(k === 'ArrowLeft' ? -0.18 : 0.18); this.loop(); }
      else if (k === 'ArrowUp' || k === 'ArrowDown') this.v.rotate(0, k === 'ArrowUp' ? 0.12 : -0.12);
      else this.v.zoom(k === '+' || k === '=' ? 0.88 : 1.14);
    }
    pressed(name) { this.viewName = name; for (const b of this.camBtns || []) b.setAttribute('aria-pressed', String(b.dataset.view === name)); if (window.Stage3DCos) window.Stage3DCos.viewed(this, name); }   // (COSFIG: the teeth picture)

    // ---- the pose (2026-12-10, phase 2). The files' bodies stand in the game's rest pose, arms out. 'relaxed' turns
    // each upper arm down beside the body and bends the elbow a little, by code, on the body's own bones: the clothes
    // are bound to the same bones (viewer3d bindToBase), so they follow; their own copies of body bones follow through
    // viewer3d's setPose (poseGrafted). 'rest' is the files' own pose. Returns {bones: {name: {r}}} for setPose.
    relaxedPose(bones, rootObj) {
      const r = relaxArms(this.THREE, bones, rootObj, POSES[this.pose]);
      this.armTurn = r ? r.armTurn : null;
      return r ? r.pose : null;
    }
    // this.body: the body shape chosen (shapeOf's numbers), or null for the story's own body
    applyPose(draw = true) {
      // 2026-12-22: while the body sliders move this body (setBody, ui/stage3d-body.js) the fixed shape of View settings is left out: the sliders are the
      // save's own body, the five shapes only a rough stand-in for it. Back to the game's own body (setBody null), the fixed shape is on again
      const v = this.v, body = this.body && this.body.who === this.who && !(window.Stage3DBody && window.Stage3DBody.active(this)) ? this.body.shape : null;
      if (!v || !v.base) return;
      v.setPose(body, false);                   // the body first, its arms out: the relaxed stand is worked out from it
      let pose = this.pose === 'rest' ? null : this.relaxedPose(v.base.bones, v.base.root);
      if (pose && body) {
        const both = Object.assign({}, body.bones);
        for (const [n, x] of Object.entries(pose.bones)) both[n] = Object.assign({}, both[n], x);
        pose = {bones: both};
      }
      // 2026-12-23 (the user: "all the high heels have a problem"): in shoes with a heel the feet go down and the toes back, as the shoe worn is
      // made (stage3d-fit.js raised, stand); the shoe itself stays. In any pose, over the body shape's own change of those bones
      this.heel = this.heelPose();
      if (this.heel) pose = {bones: FIT().stand(this.THREE, v, this.heel, (pose || body || {}).bones || {})};
      v.setPose(pose || body, false);
      this.under = body ? this.skin() : null;
      this.depthAgain();
      this.forgetRest();
      this.helpers();
      if (draw) { v.cull(false); this.frameAgain(); }
    }
    // 2026-12-23 (clicking fast through the faces): a newer look came while the body of this one was set up. That body stands in the viewer
    // without its clothes until the newer look is on, and the breathing drew it: a bare figure for up to 3 seconds. Nothing draws it now (who ''),
    // the last picture stays; and never bare: the grey stand-in is on it, for whatever draws the scene by itself
    undressed(who) {
      const v = this.v, F = FIT();
      this.who = '';
      if (!v || !v.base || !F || !F.standIn) return;
      try { v.s3dWho = who; this.bare = {chest: who !== 'jason', hips: true}; F.standIn(this.THREE, v, this.bare); } catch (e) { this.fitFail(e); }
    }
    // how far the feet go down in the shoes worn and shown (radians, stage3d-fit.js raised); 0: flat shoes or none
    heelPose() {
      const F = FIT(), v = this.v;
      let a = 0;
      if (F && F.raised) for (const [k, x] of v.slots) if (!x.hidden && x.root && this.slotOf(k) === 'feet') { try { a = Math.max(a, F.raised(this.THREE, v, x.root)); } catch (e) { this.fitFail(e); } }
      return a;
    }
    // the fit (ui/stage3d-fit.js) after any change of what is worn, hidden or posed: the cull (the game's masks; a piece taken
    // away whole cuts nothing; shoes stay), hair under hats, the depth of each layer and the grey stand-in. Without the file,
    // or on any trouble with it: viewer3d's own cull, as before
    fitCull() {
      const v = this.v, F = FIT();
      if (!v || !F || v.s3dCull) return;
      const plain = v.cull.bind(v);
      v.s3dCull = true;
      v.cull = (draw = true) => {
        this.nearEnd = performance.now() + 24; this.nearLeft = false;      // (2026-12-25 nearTo: a slice of its work, the rest in nearMore)
        try { const r = F.cull(this.THREE, v, {whole: k => this.slotOf(k) !== 'feet', near: (o, keys) => this.nearTo(o, keys)}); this.gone = new Set(r.gone); if (this.nearLeft) void this.nearMore(); }
        catch (e) {
          this.fitFail(e); this.gone = new Set();
          // 2026-12-16 review: the fit cull's own index and draw range go back to whole meshes first, then viewer3d's own cull
          try { v.base?.root?.traverse?.(o => { const U = o.userData, g = o.geometry; if (!o.isMesh || !g || !U || !U.sgIndex) return; if (U.s3dCount != null || (g.index && g.index.array.length !== U.sgIndex.length)) { g.setIndex(new this.THREE.BufferAttribute(U.sgIndex.slice(), 1)); g.setDrawRange(0, Infinity); U.s3dCount = null; } }); for (const s of v.slots.values()) s.root?.traverse?.(o => { const U = o.userData, g = o.geometry; if (o.isMesh && g && U && U.sgIndex && U.s3dCount != null) { g.setIndex(new this.THREE.BufferAttribute(U.sgIndex.slice(), 1)); g.setDrawRange(0, Infinity); U.s3dCount = null; } }); } catch { /* as it is */ }
          plain(false); v.s3dWho = this.who; try { F.standIn(this.THREE, v, this.bare || {}); } catch { /* none made */ }
        }
        if (draw) v.render();
      };
    }
    // 2026-12-25 the last word on every hole (stage3d-fit.js cull): may this triangle of the skin be left out? Only where the cloth of the pieces keys lies over it (up to 12 cm out along
    // the skin's normal) or just inside it (up to 3.5 cm, 12 cm for trousers narrower than the body: s3dLoose), and only when nobody can look at it past that cloth: through a rip (torn
    // jeans showed one knee and a dark hole at the other), between the straps of a sandal, in at a hem or an armhole (LOOKS). Asked at its corners and every 6 mm between them
    // (a knee has triangles of 3 cm). Skin that stands out of the cloth further than the figure draws it deeper (2 cm where a piece names that part of the body, else not at all) stays left
    // out: it would come through; and where no piece names that part (the neck at a collar, the waist over trousers) all that stands out of the cloth does. See-through cloth does not count. A foot in its shoe is asked as it stands in it. Each point once for the same pieces
    nearTo(o, keys) {
      const v = this.v, THREE = this.THREE, F = FIT(), g = o.geometry, nor = g.getAttribute('normal'), at = g.getAttribute('position'), layer = o.userData.sgLayer, L = keys.map(k => v.slots.get(k)).filter(s => s && s.root && !s.hair && !s.hidden);
      const all = r => Object.assign(() => r, {move: () => null, at: () => ''});
      if (!nor || !L.length) return all(true);
      const cloth = L.map(s => clothOf(THREE, s.root)).filter(c => c.at.length), key = cloth.map(c => c.no).join(), had = o.userData.s3dNear;
      if (!this.block || this.block.key !== key) this.block = Object.assign({key}, cloth.length ? blockOf(cloth) : null);
      const B = this.block; if (!B.at) return all(false);
      const mem = had && had.key === key && had.at === at ? had : (o.userData.s3dNear = {key, at, is: new Uint8Array(at.count), by: new Float32Array(at.count), tri: new Map()}), {is, by, tri} = mem;      // 0 not asked; COVERED, BARE: nothing there, OUT: it stands out of the cloth (by: so far), EDGE: the same at the edge of the cloth, SEEN: past the cloth
      const COVERED = 1, BARE = 2, OUT = 3, SEEN = 4, EDGE = 5, shoe = L.find(s => s.lift), up = shoe && shoe.lift(o), pos = F && F.home ? F.home(at) : at, nm = new THREE.Matrix3().getNormalMatrix(o.matrixWorld);
      const P = new THREE.Vector3(), N = new THREE.Vector3(), U = new THREE.Vector3(), W = new THREE.Vector3(), p = [0, 1, 2].map(() => new THREE.Vector3()), n = [0, 1, 2].map(() => new THREE.Vector3());
      const named = L.some(s => (s.hides || []).some(h => realHide(h) && h[0] === layer) || (s.noMask || []).includes(layer)), most = named ? COVER.proud : 0.002, C = COVER.cell / 2, far = COVER.leg;
      const point = (i, P, N) => { N.fromBufferAttribute(nor, i).applyMatrix3(nm).normalize(); P.fromBufferAttribute(up && up.foot && up.foot[i] ? up.pos : pos, i).applyMatrix4(o.matrixWorld); };
      // (a toe wider than the toe box: the depth hides 2 cm only from straight in front, from the side it came through; further out there is only the sole's rim or the other shoe; and the
      // box is so round that every point of it looks like an edge. So in a shoe all that stands out of it is left out)
      const boot = SNUG.includes(layer) ? L.find(s => s.kind === 'feet') : null, rim = boot ? (clothOf(THREE, boot.root).hi[1] - 4096) * COVER.cell - 0.02 : -9;
      // a closed shoe by the game's own name of its shape: a boot, a trainer, a loafer; not a sandal, a court shoe or a clog with holes
      const shut = !!boot && CLOSED_SHOE.test(String(boot.more?.n || ''));
      // (there a toe that stands out at the side has the upper over it when one goes in by a few millimetres; what is seen through the opening of the shoe has none)
      const roof = () => { const h = Math.hypot(N.x, N.z) || 1; for (let s = 0; s <= 0.0121; s += 0.004) for (let y = 0.005; y <= 0.06; y += C * 2) if (B.at(P.x - N.x / h * s, P.y + y, P.z - N.z / h * s) > 0) return s; return -1; };
      let deep = 0;                                                               // (how far the point asked last stands out of the cloth)
      const ask = sides => {                                                      // (of P and N; sides: also from the side, LOOKS)
        let out = -1, inn = -1; deep = 0;
        for (let t = 0, behind = false; t <= far; t += C) {
          if (B.at(P.x + N.x * t, P.y + N.y * t, P.z + N.z * t) > 0) { out = t; break; }
          if (inn >= 0 || behind) continue;
          const x = P.x - N.x * t, y = P.y - N.y * t, z = P.z - N.z * t, c = B.at(x, y, z);
          if (c > 0 && (t <= COVER.deep || c > 1)) inn = t; else if (t > 0.008 && (skin ||= skinOf(THREE, o, up && up.pos)).at(x, y, z) > 0) behind = true;      // (the sole behind a toe)
        }
        // a part no piece names is drawn no deeper than the cloth: what is in the cloth or stands out of it goes under its last layer (a collar has two)
        if (!named) { let last = -1; for (let t = 0; t <= COVER.deep && !(last >= 0 && t - last > 0.01); t += C) if (B.at(P.x - N.x * t, P.y - N.y * t, P.z - N.z * t) > 0) last = t; if (last >= 0) { out = -1; inn = Math.max(last + 0.004, most + C); } }
        const shod = P.y <= rim, proud = shod ? 0.002 : most;
        if (shod && inn > proud && out > 0.025) out = -1;
        if (out < 0 && inn < 0) { const s = shod && shut ? roof() : -1; if (s < 0) return BARE; deep = s + 0.004; return OUT; }
        if (out >= 0 && (out <= COVER.over || !sides)) return COVERED;                         // (tight under it)
        U.set(Math.abs(N.x) < 0.8 ? 1 : 0, Math.abs(N.x) < 0.8 ? 0 : 1, 0).cross(N).normalize(); W.crossVectors(N, U);
        if (out < 0 && inn > proud) {                                               // (with cloth all round it: OUT)
          deep = inn;
          if (!shod) for (const [a, b] of ROUND) { let is = false; for (let s = -0.015; s <= 0.015 && !is; s += C) is = B.at(P.x + U.x * a + W.x * b - N.x * (inn + s), P.y + U.y * a + W.y * b - N.y * (inn + s), P.z + U.z * a + W.z * b - N.z * (inn + s)) > 0; if (!is) return EDGE; }
          return OUT;
        }
        if (sides) for (const [a, b, c] of LOOKS) {
          const x = U.x * a + W.x * b + N.x * c, y = U.y * a + W.y * b + N.y * c, z = U.z * a + W.z * b + N.z * c;
          for (let t = C; ; t += C * 2) { const q = t > 0.4 ? -1 : B.at(P.x + x * t, P.y + y * t, P.z + z * t); if (q < 0) return SEEN; if (q > 0) break; }      // (-1: past all the cloth)
        }
        return COVERED;
      };
      let skin = null, asked = 0; const corner = i => { if (!is[i]) { point(i, P, N); is[i] = ask(true); by[i] = deep; } return is[i]; };
      // it stays when one of its corners can be seen (nothing over it, past the cloth, at the edge of the cloth), or more of the points between them than stand out of the cloth.
      // A corner that stands out of the cloth goes in under it (go.move: stage3d-fit.js cull), so the skin runs in at a collar, a hem or a rip: no hole there, and nothing comes through
      const go = (a, b, c) => {
        const k = a * 16777216 + b; let r = tri.get(k);                             // (its first two corners name a triangle)
        if (r === undefined) {
          if (this.nearLeft || !(++asked & 15) && performance.now() > this.nearEnd) { this.nearLeft = true; return true; }      // (time is up for this slice: left out for now, as before)
          const free = q => q === BARE || q === SEEN || q === EDGE; let seen = 0, over = 0;
          r = !(free(corner(a)) || free(corner(b)) || free(corner(c)));
          if (r) {
            [a, b, c].forEach((i, m) => point(i, p[m], n[m]));
            const parts = Math.min(6, Math.max(2, Math.ceil(Math.max(p[0].distanceTo(p[1]), p[1].distanceTo(p[2]), p[2].distanceTo(p[0])) / 0.006)));
            for (const [e, f, h] of inside(parts)) { P.set(0, 0, 0).addScaledVector(p[0], e).addScaledVector(p[1], f).addScaledVector(p[2], h); N.set(0, 0, 0).addScaledVector(n[0], e).addScaledVector(n[1], f).addScaledVector(n[2], h).normalize(); const q = ask(parts > 2); if (free(q)) seen++; else if (q === OUT) over++; }
            r = !(seen > 0 && seen >= over);
          }
          tri.set(k, r);
        }
        return r;
      };
      // how far a corner goes in under the cloth it stands out of (the mesh's own space), or null; at: changes with every triangle asked
      const back = new THREE.Matrix3().setFromMatrix4(o.matrixWorld).invert(), V = new THREE.Vector3();
      go.move = i => { if (is[i] !== OUT && is[i] !== EDGE) return null; point(i, P, N); return V.copy(N).multiplyScalar(-by[i] - 0.004).applyMatrix3(back).toArray(); };
      go.at = () => `${key}|${tri.size}`;
      return go;
    }
    // the rest of nearTo's triangles: a slice of 24 ms at a time with a breath between them (about 50 ms in all on a quick PC), then the picture once more
    async nearMore() {
      if (this.nearBusy) return;
      this.nearBusy = true;
      try {
        for (let n = 0; this.nearLeft && n < 400; n++) { await this.rest(); const v = this.v; if (this.disposed || !v || !v.base) return; if (this.mute || this.basing) { await new Promise(r => setTimeout(r, 30)); continue; } this.quietly(() => v.cull(false)); }
        if (!this.disposed && this.v && this.v.base && !this.mute) this.draw();
      } finally { this.nearBusy = false; }
    }
    onHead(k) { const g = itemOf(indexLoaded.get(this.who), this.who, k); return !!g && (HATS.has(g.slot) || g.slot === 'accessory' && HEADWEAR.has(g.layer)); }
    onNeck(k) { const g = itemOf(indexLoaded.get(this.who), this.who, k); return !!g && g.slot === 'accessory' && NECKWEAR.has(g.layer); }
    // what is never drawn deeper for a piece over it: what sits on the skin, and a mask the game files with the skin itself. Every top names
    // that layer, and 2 cm deeper the ends of the wooden demon mask were gone behind the skin, with a bare band in the hair
    onSkin(k) { return ON_SKIN.has(this.slotOf(k)) || this.onHead(k) && itemOf(indexLoaded.get(this.who), this.who, k).layer === SKIN_LAYER; }
    slotOf(k) { const g = itemOf(indexLoaded.get(this.who), this.who, k); return g ? slotIs(g) : ''; }   // 2.1.11: an NPC clothes piece's too
    // a fit error is kept (fitError) and said once in the console, so it is never silent
    fitFail(e) { this.fitError = e; if (!this.fitSaid) { this.fitSaid = true; try { console.warn('3D fit:', e); } catch { /* no console */ } } }
    // opt.hats false: not the hair under the hats (it is laid on the body only after this: load())
    fitNow(opt = {}) {
      const v = this.v, F = FIT(), THREE = this.THREE;
      if (!v || !v.base) return;
      if (!F) { v.cull(false); return; }
      this.fitCull();   // the fit file came after the viewer was made: its cull from now on (review nit)
      try {
        if (F.feet) F.feet(THREE, v);             // 2026-12-25 the feet of tights and socks hang on the foot's own bones (they stood beside it in a shoe with a heel)
        if (this.heelPose() !== (this.heel || 0)) this.applyPose(false);
        const roots = test => [...v.slots].filter(([k, s]) => !s.hidden && test(k, s)).map(([, s]) => s.root);
        // a hood up is a hat too: the tops are looked at above the middle of the head only (hats() hoods)
        const hairy = (k, s) => hairFile(k) || s.hair || this.slotOf(k) === 'beard', hair = roots(hairy), beards = new Set();
        for (const [k, s] of v.slots) if (hairy(k, s)) s.root.traverse(o => { if (o.isLineSegments2 && (this.slotOf(k) === 'beard' || roleOf(o) === 'beard')) beards.add(o); });
        if (opt.hats !== false) F.hats(THREE, v, {hats: roots(k => this.onHead(k)), hoods: roots(k => HOODS.has(this.slotOf(k)) && !this.onHead(k) && !this.onNeck(k)), faces: roots(k => this.onNeck(k)),
          hair, beards, centre: F.headCentre(THREE, v), lie: this.hairLies()});
        if (F.coverNow) F.coverNow(THREE, v);   // 2026-12-16 review: never the cover of pieces taken off or hidden
        v.cull(false);
        this.layerDepth = F.layers(v, Object.assign({}, DEPTH, {flat: k => this.onSkin(k)}));   // 2.1.11: pieces on the skin stay in front
        // 2026-12-25 the foot always the same step under the shoe worn, as in a shoe alone (the toes were missing in open shoes under tights). The shoe itself is up
        // to 4 cm deep under trousers under a top: a foot 2 cm deep then came through closed shoes
        if (F.footDepth) {
          let shoe = 0;
          for (const s of v.slots.values()) if (s.kind === 'feet' && !s.hidden && s.root) s.root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) shoe = Math.max(shoe, this.layerDepth.get(m) || 0); });
          F.footDepth(THREE, v, {skin: shoe + DEPTH.inset, over: shoe + DEPTH.inset - 0.003});
        }
        this.depthAgain();
        // never bare: what nothing drawn covers gets the grey stand-in. By the slots, the masks and the cover pass (a teddy in
        // the slot 'accessory' covers the chest). Jason's chest is no matter: bare in his game looks (diving, swim shorts)
        // 2026-12-23 a stand-in without masks (coverOnly) covers only by what its shape hides, never by its slot: Lucia's 'trousers' 02dad88b,
        // 5a98b754, 6d3b06ac are Save Garage's model 5631b8cd, a 1 m strap at chest height, and the figure stood bare under it
        const drawn = [...v.slots].filter(([k, s]) => !s.hidden && !(this.gone && this.gone.has(k))).map(([k, s]) => ({slot: s.coverOnly ? '' : this.slotOf(k), s}));
        v.s3dWho = this.who;                         // (2026-12-23 TATTOO: the stand-in's band heights by the body: stage3d-fit bands)
        this.bare = F.bare(THREE, v, {pieces: drawn, parts: this.who === 'jason' ? ['hips'] : ['chest', 'hips']});
        F.standIn(THREE, v, this.bare);
      } catch (e) { this.fitFail(e); try { v.cull(false); } catch { /* viewer3d's own */ } }
    }
    // clothes over clothes where the masks stop short (stage3d-fit.js cover): in small slices after the picture is on show;
    // the stage draws again when what is covered changed. A newer look stops it
    async coverLater(seq) {
      const F = FIT(), v = this.v;
      if (!F || !v || !v.base) return;
      // hidden: a hide() since this pass began starts its own pass; this older one, ending later, must not write what it found
      // for pieces now hidden (review 2026-12-16)
      const hid = this.hideSeq || 0, alive = () => seq === this.seq && hid === (this.hideSeq || 0) && !this.disposed && this.v === v && !!v.base;
      let changed = false;
      try { changed = await F.cover(this.THREE, v, {alive}); } catch (e) { this.fitFail(e); return; }
      if (changed && alive()) { this.quietly(() => this.fitNow()); this.draw(); }
    }
    // the depth offsets of the materials (sink): each layer of clothing (stage3d-fit.js layers) and, with a body shape, the
    // skin under clothes (2.5 cm); without the fit file the jackets as before (3.5 cm nearer)
    depthAgain() {
      const now = new Map(this.layerDepth || []);
      if (this.under) for (const m of this.under) now.set(m, Math.max(now.get(m) || 0, 0.025));
      if (this.over) for (const m of this.over) now.set(m, Math.min(now.get(m) || 0, -DEPTH.outer));
      for (const m of this.depth || []) if (!now.has(m[0])) { m[0].polygonOffset = false; m[0].polygonOffsetUnits = 0; const f = FIT() && FIT().footUp && FIT().footUp(m[0]); if (f) f.u.value = 0; }
      this.depth = now;
    }
    // the skin under small pieces (see COVER): each worn piece's masks keep only the body regions it lies on, worked out
    // once per piece and body. On any trouble the game's own masks stay
    cover() {
      const v = this.v, base = v && v.base && v.base.root;
      if (!base || !this.THREE) return;
      let skin = null;
      const F = FIT();
      for (const [k, s] of v.slots) {
        if (s.coverOf === s.root && s.coverBase === base) continue;
        if (s.coverOf !== s.root) s.gameHides = s.hides;
        s.coverOf = s.root; s.coverBase = base; s.lift = null;
        try {
          let h = s.gameHides;
          s.lies = null; s.cells = null; s.neck = null;
          const shoe = !!(F && F.raised) && this.slotOf(k) === 'feet', heel = shoe ? F.raised(this.THREE, v, s.root) : 0;   // (2026-12-23 a shoe with a heel: the foot as it stands in it)
          if (!shoe && (!Array.isArray(h) || !h.length)) continue;
          if (!skin) {
            const worn = new Set([...v.slots.values()].map(x => x.root)), list = [];
            const walk = o => { if (worn.has(o)) return; if (o.isMesh && o.userData.sgLayer) list.push(o); for (const c of o.children) walk(c); };
            base.updateWorldMatrix(true, true);
            walk(base);
            skin = list;
          }
          const lift = o => F.lifted(this.THREE, v, o, heel);
          if (heel) s.lift = lift;
          if (shoe && !(h || []).some(realHide)) {
            const mine = footHides(this.THREE, skin, s.cells = cellsOf(this.THREE, s.root), lift);
            if (mine) { h = mine; s.lift = lift; } else if (!Array.isArray(h) || !h.length) { s.cells = null; continue; }
          } else if (heel && !h.some(x => x[0] === SOCKS)) {              // (socks in it: under the closed ones, and under the straps of the open ones)
            const foot = h.find(x => x[0] === FOOT_SKIN && realHide(x));
            if (foot && toesIn(h, skin, lift)) h = [...h, [SOCKS, foot[1]]]; else s.coverOnly = [SOCKS];
          } else if (shoe && !heel && toesIn(h, skin, lift)) {            // (a flat closed shoe: its masks hide the toes whole, also a big toe that stands out of a narrow or thin tip)
            s.lift = o => { const up = lift(o); return up && {pos: up.pos, foot: up.foot.map(x => x === 2 ? 2 : 0)}; };
          }
          if (h.some(realHide)) { s.cells = s.cells || cellsOf(this.THREE, s.root); s.lies = new Map(); }
          s.neck = shoe ? null : new Map();                                // (shoes have their own rules: the foot in them)
          s.hides = coverHides(this.THREE, h, s.root, skin, s.cells, s.lies, true, s.lift, s.neck);
          if (heel) { const shut = toesIn(s.hides, skin, lift); s.root.traverse(o => { if (o.isMesh) o.userData.s3dShut = shut; }); }
        } catch { s.hides = s.gameHides; s.lies = null; }
      }
      // and the clothes a piece's masks hide: once per pair of pieces
      const list = [...v.slots.values()].filter(s => s.lies && s.cells);
      for (const s of list) for (const u of v.slots.values()) {
        if (u === s || !u.layer || !s.hides.some(h => realHide(h) && h[0] === u.layer)) continue;
        const under = [];
        u.root.traverse(o => { if (o.isMesh && o.geometry && o.geometry.index && o.userData.sgLayer === u.layer && !s.lies.has(o)) under.push(o); });
        if (!under.length) continue;
        try { u.root.updateWorldMatrix(true, true); coverHides(this.THREE, s.hides, s.root, under, s.cells, s.lies, false, s.lift); } catch { s.lies = null; break; }
      }
      // the neck of the head's model round the collars worn now
      const necks = new Map();
      for (const s of v.slots.values()) if (s.neck) for (const [o, at] of s.neck) { const m = necks.get(o); if (!m) necks.set(o, at); else necks.set(o, m.map((x, i) => x | at[i])); }
      for (const o of this.necks || []) if (!necks.has(o)) o.userData.s3dNeck = null;
      for (const [o, at] of necks) o.userData.s3dNeck = at;
      this.necks = [...necks.keys()];
      // pieces taken off are let go
      for (const s of list) if (s.lies) for (const o of [...s.lies.keys()]) { let p = o; while (p && p !== base) p = p.parent; if (!p) s.lies.delete(o); }
    }
    // clothes are made for the story's own body: on another shape the skin would show through them here and there. The
    // skin under clothes (the meshes with a layer) is then drawn a little behind its place (sink: 2.5 cm)
    skin() {
      const v = this.v, worn = new Set([...v.slots.values()].map(s => s.root)), mats = new Set();
      const walk = o => { if (worn.has(o)) return; if (o.isMesh && o.userData.sgLayer) for (const m of [].concat(o.material || [])) mats.add(m); for (const c of o.children) walk(c); };
      walk(v.base.root);
      return mats;
    }
    sink() {
      const v = this.v, c = v.camera, d = this.sph.radius, unit = c.near / (d * d) * (1 << 24);      // one metre, at the body's distance
      v.s3dFront = this.over ? 2 * DEPTH.outer * c.near / (d * d) : 0;                   // the hair on a jacket goes with it (stage3d-hair.js)
      const up = FIT() && FIT().footUp;
      if (this.depth) for (const [m, metres] of this.depth) {
        m.polygonOffset = metres !== 0; m.polygonOffsetFactor = 0; m.polygonOffsetUnits = Math.round(metres * unit);
        const f = up && up(m); if (!f) continue;
        f.u.value = 2 * Math.max(0, metres - f.most) * unit / (1 << 24);      // (2026-12-25 the foot: stage3d-fit.js footDepth; a unit is the smallest step of the 24 bit depth, half as much in the shader's -1 to 1)
        // its shader program stays with the renderer when the tights are taken off (three.js lets a program nobody uses go; built anew it cost 0.4 s each time)
        if (!f.kept) { const p = v.renderer.properties && v.renderer.properties.get(m).currentProgram; if (p) { f.kept = true; if (!p.s3dKept) { p.s3dKept = true; p.usedTimes++; } } }
      }
      if (window.Stage3DCos?.sink) window.Stage3DCos.sink(this);                          // (2026-12-24: the gold on the teeth, the polish on the nails go with their skin)
    }
    // a jacket over a T-shirt: both are made for the bare body, so the shirt came through the jacket in big patches
    // (2026-12-11 review). The jacket is drawn a little nearer than it is (sink: 3.5 cm; with 2 cm a patch on the back was left)
    outer() {
      const idx = indexLoaded.get(this.who), mats = new Set();
      for (const [k, s] of this.v.slots) { const g = itemOf(idx, this.who, k); if (!s.hidden && g && g.slot === 'outer') s.root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) mats.add(m); }); }
      return mats.size ? mats : null;
    }
    // the shoulder helpers' rest is the pose setPose has just given them (a body shape moves them too)
    forgetRest() {
      const v = this.v, drop = b => { if (b && b.userData) b.userData.s3dRest = null; };
      for (const b of v.base.bones.values()) drop(b);
      for (const s of v.slots.values()) { const own = s.root.userData && s.root.userData.sgGrafted; if (Array.isArray(own)) own.forEach(drop); }
    }
    helpers() {
      if (this.v && this.v.base) moveHelpers(this.THREE, this.v.base.root, this.pose === 'rest' ? null : this.armTurn, POSES[this.pose]);
    }
    setPose(name) {
      this.pose = POSES[name] ? name : 'rest';
      if (this.v && this.v.base) this.applyPose();
    }
    // another body shape: the body changes, the camera stays
    async reshape() {
      const who = this.who, want = this.settings().shape;
      if (!this.v || !this.v.base || !who) return;
      let shape = null;
      try { shape = await shapeOf(who, want, this.ctl.signal); } catch { /* not to be had: the story's own body */ }
      if (this.disposed || !this.v || this.who !== who || this.settings().shape !== want) return;
      this.body = {who, shape};
      const done = this.snap(260);
      this.quietly(() => this.applyPose());
      this.draw();
      done();
    }
    // several changes, one picture at the end
    quietly(fn) { this.mute++; try { fn(); } finally { this.mute--; } }

    // the body's box as drawn (skinned: the bones' pose applied)
    bodyBox() {
      const {THREE} = this, v = this.v, root = v.base.root;
      if (this.beastBox()) return this.beastBox().clone();       // 2026-12-24 a full animal is worn: it is what stands there
      root.updateMatrixWorld(true);
      root.traverse(o => { if (o.isSkinnedMesh && o.visible) o.skeleton.update(); });
      return new THREE.Box3().setFromObject(root, true);
    }
    // the share of the stage's height the camera buttons take
    // 2026-12-23 the shares of the stage's height that bars take at its top and its bottom: whatever lies over the middle of the stage near
    // its top or bottom edge (the stage's own buttons, the page's: Closet, Big view, View settings, the camera row), measured, no fixed
    // numbers; texts and cards further in do not count. A stage not on show: the old guess for the bottom
    bars() {
      const R = this.root, r = R && R.getBoundingClientRect ? R.getBoundingClientRect() : null, H = r ? r.height : 0, W = r ? r.width : 0;
      if (!(H > 60 && W > 60) || typeof getComputedStyle !== 'function') return {top: 0, bottom: this.foot()};
      let scope = R; for (let k = 0; k < 3 && scope.parentElement && scope.parentElement !== document.body; k++) scope = scope.parentElement;   // (the Look builder's camera row sits three levels up)
      const x0 = r.left + W * 0.3, x1 = r.left + W * 0.7, edge = H * 0.15;            // (.bd-views: the Body Sliders' own part buttons, a column beside the figure: 2026-12-24 a phone's figure was 80 px high)
      let top = 0, low = 0;
      // 2026-12-24 the page's sticky foot (the view row, look-builder.css .lkb-figfoot; a small figure's .nlf-figtop goes with it): measured at its place of rest, so the figure's size does not jump while the page scrolls
      const foot = scope.querySelector('.lkb-figfoot'), dy = foot && foot.parentElement && getComputedStyle(foot).position === 'sticky' ? foot.parentElement.getBoundingClientRect().bottom - foot.getBoundingClientRect().bottom : 0;
      for (const el of scope.querySelectorAll('*')) {
        if (el === R || el.contains(R) || el.closest('.s3d-canvas, .s3d-veil, .s3d-set, .s3d-hint, .s3d-note, .s3d-credit, .s3d-bar, .s3d-wait, .bd-views') || el.tagName === 'CANVAS') continue;
        const q0 = el.getBoundingClientRect(), q = dy > .5 && el.closest('.lkb-figfoot, .nlf-figtop') ? {left: q0.left, right: q0.right, width: q0.width, height: q0.height, top: q0.top + dy, bottom: q0.bottom + dy} : q0;
        if (q.width < 4 || q.height < 4 || q.height > H * 0.4 || q.right < x0 || q.left > x1 || q.bottom <= r.top || q.top >= r.bottom) continue;
        const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
        if (q.top - r.top < edge) top = Math.max(top, q.bottom - r.top);
        else if (r.bottom - q.bottom < edge) low = Math.max(low, r.bottom - q.top);
      }
      const gap = 6;                                                                  // (a little air between a bar and the figure)
      return {top: Math.min(0.35, top ? (top + gap) / H : 0), bottom: Math.min(0.35, low ? (low + gap) / H : 0.02)};
    }
    foot() { return Math.min(0.3, (this.root.clientWidth < 520 ? 74 : 90) / Math.max(160, this.root.clientHeight || 0)); }
    // full body: room above the head and more at the feet (the view buttons sit there), the same at any width
    frameBody() {
      const v = this.v;
      if (!v || !v.base) return;
      v.frame();                                // the floor, the shadow camera, near and far
      const box = this.framed = this.bodyBox();
      if (box.isEmpty()) return;
      this.homeAt(box.getCenter(new this.THREE.Vector3()), box.getSize(new this.THREE.Vector3()));
      this.floor();
      v.render();
    }
    homeAt(centre, size) {
      const {THREE} = this, v = this.v;
      const t = Math.tan(THREE.MathUtils.degToRad(v.camera.fov) / 2), a = v.camera.aspect;
      // the view buttons take the bottom of the stage: the body is fitted, with 3% room each end, in what is left
      // (2026-12-12, "a bigger image of the dummy": was 5%; the depth term below keeps the feet clear of the buttons)
      // 2026-12-23 (the owner: "nothing on the dummy is cut"): the bars over the stage (the page's and the stage's own, measured: bars())
      // at the top and at the bottom are left free; the body is fitted and centred in the part between them
      const {top: ft, bottom: fb} = this.bars();
      const dist = Math.max(size.y * FIT_H / (t * (1 - ft - fb)), size.x * 0.62 / (t * a)) + size.z / 2;
      const target = centre.clone();
      target.y -= (fb - ft) * dist * t;         // the body centred in the part between the bars
      v.camera.near = Math.max(dist / 60, 0.02); v.camera.far = dist * 20; v.camera.updateProjectionMatrix();
      v.controls.minDistance = dist * 0.1; v.controls.maxDistance = dist * 3;
      v.controls.target.copy(target);
      v.camera.position.copy(target).addScaledVector(v.view, dist);
      v.controls.update();
      v.home = {target: target.clone(), position: v.camera.position.clone()};
      this.reach();
    }
    // framed again (another size, another body, another shape) with the same view and the same turn as before
    // (was: where the camera stood, when the viewer moved it since)
    frameAgain(was) {
      const {THREE} = this, v = this.v, had = !!v.home && this.shown;
      this.tween = null; this.goal = null; this.spin = null;
      this.mute++;
      try {
        const s = !had ? null : was ? new THREE.Spherical(was.radius, was.phi, was.theta) : new THREE.Spherical().setFromVector3(v.camera.position.clone().sub(v.controls.target));
        this.frameBody();
        if (had) {
          const to = this.viewPose(this.viewName || 'full') || this.viewPose('full');
          s.radius = to.position.distanceTo(to.target);
          v.controls.target.copy(to.target);
          v.camera.position.copy(to.target).add(new THREE.Vector3().setFromSpherical(s));
          v.controls.update();
        }
      } catch { /* the whole body, from the front */ } finally { this.mute--; }
      v.render();
    }
    // where a view looks from: {target, position}; the close views fit a span (metres) at any width
    viewPose(name) {
      const {THREE} = this, v = this.v, B = v.base.bones, box = this.bodyBox();
      const at = n => { const b = B.get(n); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
      // the part of the stage above the view buttons: a close view is centred there too. A part h metres high and w wide:
      // its height fits that part, its width the stage's width (2026-12-12: was h / (the aspect, under 1) / (1 - frac),
      // up to 15% farther than needed in a narrow stage, and Legs farther than Full body in the tall stage of a wide window)
      const {top: ft, bottom: fb} = this.bars(), t = Math.tan(THREE.MathUtils.degToRad(v.camera.fov) / 2);   // (2026-12-23 both bars, see homeAt)
      const fit = (h, w = h) => Math.max(h / 2 / (t * (1 - ft - fb)), w / 2 / (t * v.camera.aspect));
      const wide = () => (box.max.x - box.min.x) * 1.12;   // Top and Legs: the arms beside them, seen a little from the side
      const put = (target, dir, dist) => {
        const d = new THREE.Vector3(...dir).normalize(), tg = target.clone();
        tg.y -= (fb - ft) * dist * t;
        return {target: tg, position: tg.clone().addScaledVector(d, dist)};
      };
      const mid = (a, b) => a.clone().add(b).multiplyScalar(0.5);
      const head = at('SKEL_Head'), hips = at('SKEL_Pelvis'), l = at('SKEL_L_Foot'), r = at('SKEL_R_Foot');
      if (this.beastBox() && name !== 'full' && name !== 'back') return this.beastPose(name, put, fit);
      const own = window.Stage3DCos && window.Stage3DCos.viewPose(this, name, put, fit); if (own) return own;   // 2026-12-23 (COSFIG) 'teeth'
      if (name === 'full') return {target: v.home.target.clone(), position: v.home.position.clone()};
      if (name === 'back') {
        const d = v.home.position.distanceTo(v.home.target), T = v.home.target;
        return {target: T.clone(), position: T.clone().addScaledVector(new THREE.Vector3(-0.25, 0.06, -1).normalize(), d)};
      }
      if (name === 'face') {
        if (!head) return null;
        const top = Math.max(box.max.y, head.y + 0.12);
        return put(new THREE.Vector3(head.x, (head.y + top) / 2 - 0.02, head.z + 0.02), [0.18, 0.04, 1], fit(0.46));
      }
      // 2026-12-23 the eyes, close (the eyes slot of the Look builder): the middle of the eye meshes, else the face view
      if (name === 'eyes') {
        const e = new THREE.Box3();
        v.base.root.traverse(o => { if (o.isMesh && o.visible && [].concat(o.material || []).some(m => m && EYE.mat.test(m.name || ''))) e.union(new THREE.Box3().setFromObject(o, true)); });
        if (e.isEmpty() || e.max.x - e.min.x > 0.3) return this.viewPose('face');
        return put(e.getCenter(new THREE.Vector3()), [0.14, 0.03, 1], fit(0.2, 0.26));
      }
      if (name === 'top') {
        if (!head || !hips) return null;
        const y1 = head.y + 0.04, y0 = hips.y - 0.1;
        return put(new THREE.Vector3(hips.x, (y0 + y1) / 2, hips.z), [0.26, 0.05, 1], fit((y1 - y0) * 1.1, wide()));
      }
      if (name === 'legs') {
        if (!hips) return null;
        const y1 = hips.y + 0.14, y0 = box.min.y;
        return put(new THREE.Vector3(hips.x, (y0 + y1) / 2, hips.z), [0.3, 0.07, 1], fit((y1 - y0) * 1.1, wide()));
      }
      if (name === 'hands') {
        const lh = at('SKEL_L_Hand'), rh = at('SKEL_R_Hand');
        if (!lh || !rh) return null;
        if (v.camera.aspect < 0.9) { rh.y -= 0.04; return put(rh, [-0.45, 0.12, 1], fit(0.42)); }   // narrow: the right hand, closer
        const m = mid(lh, rh);
        m.y -= 0.04;
        return put(m, [0.1, 0.12, 1], fit(Math.abs(lh.x - rh.x) + 0.34));
      }
      if (name === 'feet') {
        if (!l || !r) return null;
        const m = mid(l, r);
        m.y = box.min.y + 0.1; m.z += 0.05;
        return put(m, [0.42, 0.36, 1], fit(Math.max(0.56, Math.abs(l.x - r.x) + 0.34)));
      }
      return null;
    }
    // 2026-12-24 a full animal of the list worn instead of the body (ui/stage3d-more.js after): its box, else null. Its close views: its own head
    // (the head piece that goes on with it, else the front of the body), its upper and lower half, its feet
    beastBox() { const A = this.moreAfter; return A && A.animal && A.box && !A.box.isEmpty() ? A.box : null; }
    beastPose(name, put, fit) {
      const {THREE} = this, B = this.beastBox(), c = B.getCenter(new THREE.Vector3()), z = B.getSize(new THREE.Vector3());
      if (name === 'face' || name === 'eyes' || name === 'teeth') {
        const h = this.moreAfter.head, at = h ? h.getCenter(new THREE.Vector3()) : new THREE.Vector3(c.x, B.max.y - z.y * 0.2, B.max.z - z.z * 0.1), s = h ? h.getSize(new THREE.Vector3()) : z.clone().multiplyScalar(0.35);
        return put(at, [0.62, 0.12, 1], fit(Math.max(s.y, s.x, s.z * 0.7) * 1.35) + s.z / 2);
      }
      const part = {top: [0.45, 1], legs: [0, 0.6], feet: [0, 0.3], hands: [0, 0.3]}[name];
      if (!part) return null;
      const h = z.y * (part[1] - part[0]);
      return put(new THREE.Vector3(c.x, B.min.y + z.y * (part[0] + part[1]) / 2, c.z), [0.62, 0.12, 1], fit(h * 1.1, Math.max(z.x, z.z * 0.8)) + z.z / 2);
    }
    // where the camera is (or is going): {target, radius, phi, theta}
    spot() { return new this.THREE.Spherical().setFromVector3(this.v.camera.position.clone().sub(this.v.controls.target)); }
    here() { if (this.goal) return this.goal; const s = this.spot(); return {target: this.v.controls.target.clone(), radius: s.radius, phi: s.phi, theta: s.theta}; }
    // a smooth camera move to a view of the body
    // 2026-12-23 how: 'user' (a camera button, the default), 'page' (the page opens a part: Shoes -> the feet) or 'auto' (after a pick: the
    // piece's part). Testers: "Head view, then a pick: the view goes back to Body or Top". Once the user has put the camera somewhere (a
    // button, a drag, the wheel, a key) an 'auto' one moves nothing until the page opens another part; answers true when it moves
    view(name, how = 'user') {
      const v = this.v;
      name = PARTS[name] || name;
      if (how === 'auto' && this.mine) return false;
      if (!v || !v.base || !v.home) return false;
      const to = this.viewPose(name);
      if (!to) return false;
      if (how !== 'auto') this.mine = how === 'user';
      this.pressed(name);
      this.$('.s3d-hint').classList.add('is-gone');
      const s1 = new this.THREE.Spherical().setFromVector3(to.position.clone().sub(to.target)), s0 = this.spot(), dt = s1.theta - s0.theta;
      this.go({target: to.target, radius: s1.radius, phi: s1.phi, theta: s0.theta + Math.atan2(Math.sin(dt), Math.cos(dt))}, 720, ease);   // the short way round
      return true;
    }
    // the camera to a goal, from wherever it is now; how: the easing
    go(goal, ms, how) {
      const v = this.v, c = v.controls, t0 = c.target.clone(), s0 = this.spot(), s = new this.THREE.Spherical(), off = new this.THREE.Vector3(), start = performance.now();
      s0.theta += Math.round((goal.theta - s0.theta) / (2 * Math.PI)) * 2 * Math.PI;     // the same place, counted in the goal's round
      this.goal = goal;
      const put = e => {
        c.target.lerpVectors(t0, goal.target, e);
        s.set(s0.radius + (goal.radius - s0.radius) * e, s0.phi + (goal.phi - s0.phi) * e, s0.theta + (goal.theta - s0.theta) * e);
        v.camera.position.copy(c.target).add(off.setFromSpherical(s));
      };
      if (REDUCED()) { this.tween = null; this.goal = null; put(1); c.update(); v.render(); return; }
      this.tween = () => {
        const k = Math.min(1, (performance.now() - start) / ms);
        put(how(k));
        if (k >= 1) { this.tween = null; this.goal = null; c.update(); v.render(); }
      };
      this.loop();
    }
    // 45 degrees round, smoothly; pressed again on the way: 45 more
    turn(dir) {
      if (!this.v || !this.v.base || !this.v.home) return;
      const h = this.here();
      this.$('.s3d-hint').classList.add('is-gone');
      this.go(Object.assign({}, h, {theta: h.theta - (dir < 0 ? -1 : 1) * STEP}), 460, cubicOut);
    }
    // the button held: on and on, and to the next 45 degrees when it is let go
    spinStart(dir) {
      if (!this.v || !this.v.base || REDUCED()) return;
      const h = this.here(), v = this.v, off = new this.THREE.Vector3(), s = new this.THREE.Spherical(h.radius, h.phi, 0), s0 = this.spot();
      let at = s0.theta + Math.round((h.theta - s0.theta) / (2 * Math.PI)) * 2 * Math.PI, last = performance.now(), speed = 0.6;
      this.spin = {dir, h, at: () => at};
      this.goal = null;
      this.tween = () => {
        const now = performance.now(), dt = Math.min(0.05, (now - last) / 1000);
        last = now;
        speed = Math.min(2.1, speed + dt * 4);
        at -= dir * speed * dt;
        s.theta = at;
        v.controls.target.copy(h.target);
        v.camera.position.copy(h.target).add(off.setFromSpherical(s));
      };
      this.loop();
    }
    spinEnd() {
      const p = this.spin;
      this.spin = null;
      if (!p || !this.v) return;
      const steps = Math.max(0, Math.ceil((p.at() - p.h.theta) * -p.dir / STEP - 0.15));
      this.go(Object.assign({}, p.h, {theta: p.h.theta - p.dir * steps * STEP}), 420, cubicOut);
    }

    // ---- pieces not drawn, and the piece a row points at
    hide(ids) {
      const now = new Set((Array.isArray(ids) ? ids : ids instanceof Set ? [...ids] : []).map(hexItem).filter(Boolean));
      const same = now.size === this.hidden.size && [...now].every(k => this.hidden.has(k)), v = this.v;
      this.hidden = now;
      if (same || !v || !this.look) return;
      this.hideSeq = (this.hideSeq || 0) + 1;                                   // a cover pass still running stops (coverLater)
      if (v.base && !this.basing) {                                             // a body on its way takes them along
        const done = this.snap(140);
        this.quietly(() => { this.applyHidden(); this.fitNow(); this.soles(); });
        this.draw();
        done();
        void this.coverLater(this.seq);
      }
    }
    // 2.2.0 the strands as curves over the skin of the head that is on show and over the top at its neck, in the stage's light
    // (stage3d-hair.js); done once per hair file, body and top. On any trouble the strands stay as the file has them
    // what the hair lies on: the tops, and what is around the neck
    hairOn() {
      const of = test => [...this.v.slots].filter(([k, s]) => test(k, s)).map(([, s]) => s.root);
      return {tops: of(k => TOPS.has(this.slotOf(k))), neck: of((k, s) => this.onNeck(k) && !s.hidden)};
    }
    // the same for a ponytail that hangs down the neck from under a hat (hats() lie): null without ui/stage3d-hair.js
    hairLies() {
      const H = HAIR(), {tops, neck} = this.hairOn(), S = H ? H.skin(this.THREE, this.v, neck.length ? [...tops, ...neck] : tops) : null;
      return S && {
        push: (p, low) => { const d = H.over(S, p.x, p.y, p.z); if (d < low) { const c = S.n, N = S.hit.N, up = low - d; p.x += N[c] * up; p.y += N[c + 1] * up; p.z += N[c + 2] * up; } },
        front: (x, y, z) => !!S.front && S.front(x, y, z)
      };
    }
    // answers how many pieces of strands were laid anew
    combHair() {
      const H = HAIR(), v = this.v;
      let n = 0;
      if (!H || !v || !v.base) return n;
      window.Stage3DBreathe?.still?.(this);
      const {tops, neck} = this.hairOn(), front = new Set([...v.slots].filter(([k]) => this.slotOf(k) === 'outer').map(([, s]) => s.root));
      for (const [k, s] of v.slots) if (hairFile(k) || s.hair || this.slotOf(k) === 'beard' || this.slotOf(k) === 'brows' || this.slotOf(k) === 'lashes') { try { n += H.comb(this.THREE, v, s.root, true, tops, this.slotOf(k) === 'beard' ? [] : neck, front) || 0; H.light(this.THREE, v, s.root); } catch (e) { this.fitFail(e); } }
      return n;
    }
    // 2026-12-25 (the owner's own braids over a crop top): the body sliders have moved the body after its hair was laid on it, and long hair went into
    // the chest. Laid anew, with its colours and under its hat; answers false when nothing under the hair moved
    hairAgain() {
      if (!this.v || !this.v.base || !this.combHair()) return false;
      this.dyeHair?.(); this.hairParts(); this.fitNow();
      return true;
    }
    // from ui/stage3d-body.js after every move of the sliders: the hair once they rest and no look is on its way (setLook lays the hair by itself)
    shaped() {
      clearTimeout(this.hairLater);
      this.hairLater = setTimeout(() => { if (this.disposed || !this.v || !this.v.base) return; if (this.loads) { this.shaped(); return; } let is = false; this.quietly(() => { is = this.hairAgain(); }); if (is) this.draw(); }, 200);
    }
    applyHidden() { for (const k of this.v.slots.keys()) this.v.setHidden(k, this.hidden.has(k), false); this.hairParts(); this.over = DEPTH.outer ? this.outer() : null; this.depthAgain(); }
    // 2026-12-22 which file each part of the hair is drawn from: the piece worn for it (not a hidden one), else the other person's
    // asked for, else the face's own. Until now a hairstyle worn took the whole file away, and the brows, lashes and beard with it.
    // What is not drawn is marked for the culls too (sgHidden)
    hairParts() {
      const v = this.v, idx = indexLoaded.get(this.who), from = {};
      for (const [k, s] of v.slots) for (const r of k.startsWith(HAIR_OF) && s.roles || []) from[r] = k;
      const few = v.slots.get(from.hair || 'base-hair');       // a file with next to nothing of its hair: the hairstyle in its place, or none
      if (few && few.thin && (few.thin === 'none' || v.slots.has(few.thin))) from.hair = few.thin;
      for (const [k, s] of v.slots) { const g = s.hidden || hairFile(k) ? null : itemOf(idx, this.who, k); if (g && g.hair && ROLES.includes(g.slot)) from[g.slot] = k; }
      for (const r of this.bald || []) if (!from[r]) from[r] = 'none';
      for (const [k, s] of v.slots) if (hairFile(k)) s.root.traverse(o => { if (o.isMesh) o.visible = !(o.userData.sgHidden = (from[roleOf(o)] || 'base-hair') !== k) && !o.userData.s3dNone; });
    }
    glow(id) {
      const k = id == null ? '' : hexItem(id);
      if (k === this.lit) return;
      this.lit = k;
      this.shine();
    }
    // our own soft light on the piece (viewer3d's highlight keeps and gives back its colours)
    shine() {
      const v = this.v;
      if (!v || !v.base) return;
      const on = this.lit && v.slots.has(this.lit) ? this.lit : null;
      this.pulse = null;
      if (!on && v.lit == null) return;
      v.highlight(on, false);
      if (on) {
        const mats = new Set();
        v.slots.get(on).root.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material || [])) if (m.emissive) mats.add(m); });
        const start = performance.now(), still = REDUCED();
        const at = () => { const t = (performance.now() - start) / 1000; return still || t > 3 ? 0.11 : 0.11 + 0.12 * Math.exp(-t * 0.9) * (1 - Math.cos(t * 4.6)); };
        for (const m of mats) { m.emissive.set(0xff3d8a); m.emissiveIntensity = at(); }
        if (!still) {
          this.pulse = () => { const a = at(); for (const m of mats) m.emissiveIntensity = a; if (performance.now() - start > 3000) this.pulse = null; };
          this.loop();
          return;
        }
      }
      this.draw();
    }

    // the loading line and the small wheel: only when it takes longer than a moment
    busy(done, total) {
      const on = done < total;
      this.busyNow = on;
      this.root.classList.toggle('is-busy', on);
      if (!on) { clearTimeout(this.slowT); this.slowT = 0; this.root.classList.remove('is-slow'); }
      else if (!this.slowT) this.slowT = setTimeout(() => { if (this.busyNow && !this.disposed) this.root.classList.add('is-slow'); }, 300);
      this.$('.s3d-bar i').style.width = total ? `${Math.round(done / total * 100)}%` : '0';
      this.$('.s3d-veil p').textContent = total > 1 ? fill(this.W.loadingN, {n: done, m: total}) : this.W.loading;
    }
    // a new piece's pictures go to the graphics card before it is shown, so the change itself is one quick picture. 2026-12-22: a few
    // at a time (a new body has some 20 of them, 0.8 seconds in one go on a busy PC: the page stood still); alive() false: the rest later
    async warm(objs, alive = () => true) {
      const r = this.v && this.v.renderer, seen = new Set();
      if (!r || !r.initTexture) return;
      for (const o of objs) o.traverse(m => {
        if (!m.isMesh) return;
        for (const x of [].concat(m.material || [])) for (const t of Object.values(x)) if (t && t.isTexture) seen.add(t);
      });
      let since = performance.now();
      for (const t of seen) {
        try { r.initTexture(t); } catch { /* drawn later */ }
        if (performance.now() - since > 12) { await this.rest(); if (!alive()) return; since = performance.now(); }
      }
    }
    // lets the page answer clicks and draw before the work goes on
    rest() { const F = FIT(); return F && F.pause ? F.pause() : new Promise(r => setTimeout(r)); }

    // the same look once more for the pieces that could not be had (setLook asks only for what is not on the figure yet); not when another look came
    async tryAgain(seq, who, pieces, opts, turn) {
      const on = () => seq === this.seq && !this.disposed && !this.failed, M = window.Stage3DMore;
      if (!on()) return;
      try { if (M && M.again) await M.again(); } catch { /* asked all the same */ }      // (the engine keeps a failure for a moment)
      if (on()) await this.setLook(who, pieces, Object.assign({}, opts, {[TURN]: turn}));
    }

    async setLook(who, pieces, opts) {
      const seq = ++this.seq, t0 = performance.now(), stats = {bytes: 0};
      const out = {ok: false, who, shown: [], missing: [], similar: [], failed: [], drawn: 0, bare: null, seconds: 0, bytes: 0, npc: false, hair: [], underSkin: [],
        toned: [], untoned: [], eyes: null};
      if (this.failed) return Object.assign(out, {reason: this.failed});
      if (!WHO.includes(who)) throw new TypeError("who must be 'lucia' or 'jason'");
      const list = (Array.isArray(pieces) ? pieces : []).slice(0, MAX_PIECES).map(p => ({item: p && p.item, code: p && p.code, slot: p && p.slot, id: hexItem(p && p.item), state: stateOf(p), name: p && typeof p.name === 'string' ? p.name.slice(0, 160) : ''}));
      for (const p of list) stateIs(p.id, p.state);
      // 2026-12-17: another person's look (opts.npc), kept with the look, so a redraw (hidden hair, Sharp) keeps it. Not tried
      // when its own body failed in the last minute (npcBad) or on the second try after such a failure (NPC_OFF)
      const npcId = opts && typeof opts.npc === 'string' && NPC_ID.test(opts.npc) ? opts.npc : '';
      const npcTry = !!npcId && !(opts && opts[NPC_OFF]) && !((npcBad.get(who + '/' + npcId) || 0) > Date.now() - 60000);
      // 2.1.3: the hair and beard colour (opts.tones {hair, beard}: [root '#rrggbb', tip '#rrggbb' | null] or null, toneHair)
      const T0 = opts && opts.tones && typeof opts.tones === 'object' ? opts.tones : {}, tones = {hair: toneOf(T0.hair), beard: toneOf(T0.beard)};
      const H0 = opts && typeof opts.hair === 'string' ? {hair: opts.hair} : opts && opts.hair, hair = {};      // 2026-12-22 the parts from other people
      for (const r of ROLES) if (H0 && typeof H0 === 'object' && typeof H0[r] === 'string' && NPC_ID.test(H0[r])) hair[r] = H0[r];
      // 2026-12-24 opts.hair.hair 'own': with another person's look (opts.npc), the character's own hair file stays, not that look's
      const ownHair = hair.hair === 'own';
      const eyes = eyeOk(opts && opts.eyes);      // 2026-12-23 the eyes of others (eyePicture), null: the face's own
      const cos = window.Stage3DCos ? window.Stage3DCos.want(opts && opts.cos) : null;   // 2026-12-23 (COSFIG) the shops' cosmetics worn (ui/stage3d-cosmetics.js)
      const S0 = opts && opts.skin, skin = !S0 ? null : typeof S0 === 'string' ? S0 : {upper: String(S0.upper || ''), lower: String(S0.lower || '')};   // 2026-12-23 Match body to face
      this.look = {who, pieces: list, npc: npcId, tones, hair, eyes, cos: opts && opts.cos, skin};
      this.bald = ROLES.filter(r => hair[r] === 'none');      // (2026-12-24 opts.hair.<role> 'none': nothing there: a bald head, no beard)
      const stale = () => seq !== this.seq || this.disposed;
      const signal = this.ctl.signal;
      // 2026-12-11 review: this look's downloads stop when a newer look comes (its waiting ones leave the queue unsent),
      // so a newer look never waits behind an old one; the character's index, shared, keeps the stage's own signal
      try { if (this.lookCtl) this.lookCtl.abort(); } catch { /* done */ }
      const look = this.lookCtl = new AbortController();
      let unveil = null;
      this.loads = (this.loads || 0) + 1;
      try {
        if (!(await this.ready) || stale()) return Object.assign(out, {reason: this.failed || 'stale'});
        const eyeP = eyes ? eyePicture(eyes).catch(() => null) : null;
        // C: the character drawn. The player's own, or (2026-12-17) another person's look: its base, hair and mesh layers
        // when the site has it (charFor), else the player's own (npc false). Its index comes with the character's, not after
        const npcP = npcTry || Object.keys(hair).length ? npcIndex(who).catch(() => null) : null;
        const v = this.v, idx = await charIndex(who, signal);
        await moreReady();                          // 2026-12-24 the other shapes' list (once)
        if (stale()) return Object.assign(out, {reason: 'stale'});
        let C = idx;
        const others = new Map();                   // look id -> {src: its hair file, roles: the parts drawn from it}
        if (npcP) {
          const looks = await npcP;
          if (stale()) return Object.assign(out, {reason: 'stale'});
          if (npcTry) C = charFor(idx, looks && looks.get(npcId), npcId) || idx;
          out.npc = C !== idx;
          for (const r of Object.keys(hair)) {
            if (hair[r] === 'own' || hair[r] === 'none') continue;
            const x = looks && looks.get(hair[r]);
            if (!x || !x.hair || !x.hair.roles.includes(r)) continue;
            if (!others.has(hair[r])) others.set(hair[r], {src: x.hair, roles: []});
            others.get(hair[r]).roles.push(r); out.hair.push(r);
          }
        }
        // 'face': the body (face, skin) from the hd files, the clothes from the web ones; View settings, Sharp: all hd
        const tier = this.opt.quality === 'sharp' ? 'hd' : this.tier;
        const tierOf = (t, body) => (t ? ((tier === 'hd' || (body && tier === 'face')) && t.hd) || t.web : null);
        // what to wear: each piece with a model, by item id (the slot key, as in Save Garage); the body's own hair file and those of
        // the other people asked for (hairParts: which part of the hair is drawn from which). Another person's look: its own hair,
        // never the player's, and no body skin piece where its own whole skin stands for it
        const want = new Map();
        for (const p of list) {
          const g = itemOf(idx, who, p.id);         // 2.1.11: an NPC clothes piece with the item ui/npcwear-art.js names for it
          if (!g) { out.missing.push({item: p.item, code: p.code, slot: p.slot, reason: 'none'}); continue; }
          if (underSkin(C, g)) { out.underSkin.push(p.item); continue; }
          if (!want.has(p.id)) want.set(p.id, {g, p});
        }
        // 2026-12-24 a face of its own brings its own eyes (ui/stage3d-more.js), unless eyes are picked (opts.eyes or a piece for the eyes)
        for (const [k, x] of [...want]) if (x.g.more && x.g.more.eyes && !eyes && !list.some(p => { const g = itemOf(idx, who, p.id); return g && g.slot === 'eyes'; })) want.set(k + '~eyes', {g: x.g.more.eyes});
        if (cos) for (const id of cos.models) { const g = itemOf(idx, who, hexItem(id)); if (g && !want.has(hexItem(id))) want.set(hexItem(id), {g}); }   // (COSFIG: a piercing the index has a model of)
        const HS = ownHair && idx.hair ? idx.hair : C.hair;      // (2026-12-24 'own': the player's hair on another person's look)
        if (HS) want.set('base-hair', {g: {src: HS, layer: '', hides: []}});
        for (const [id, x] of others) want.set(HAIR_OF + id, {g: {src: x.src, layer: '', hides: []}, roles: x.roles, tones: x.src.tones});
        if (HS) want.get('base-hair').tones = HS.tones;
        for (const [k, h] of [['base-hair', HS], ...[...others].map(([id, x]) => [HAIR_OF + id, x.src])]) {
          if (!h || typeof h.as !== 'string') continue;
          const g = h.as && itemOf(idx, who, h.as), like = g ? HAIR_OF + '=' + h.as : '';
          want.get(k).thin = like || (h.as ? '' : 'none');
          if (g) want.set(like, {g: {src: g.src, layer: '', hides: []}, like: k});
        }
        // 2026-12-11 review: the body in the viewer is known only after loadBase. While an older call's body is still on
        // its way (bodyFor), this call loads its own body too, so the latest call always wins (Lucia -> Jason -> Lucia)
        const bodyFile = tierOf(C.base, true).file, fileOf = x => tierOf(x.g.src).file;
        const newBody = this.bodyFor !== 0 || this.who !== who || this.bodyFile !== bodyFile;
        if (newBody) this.bodyFor = seq;
        const todo = [...want].filter(([k, x]) => newBody || !v.slots.has(k) || this.files.get(k) !== fileOf(x));
        const total = todo.length + (newBody ? 1 : 0);
        if (todo.length && aheadOn && !todo.some(([, x]) => fileOf(x) === aheadOn.file)) aheadOn.ctl.abort();   // 2026-12-27 the head start of another piece makes room
        let done = 0;
        this.emit('stage3d-loading', {who, done, total});
        this.busy(done, total);
        const tick = () => { done++; if (!stale()) this.busy(Math.min(done, total - 1), total); this.emit('stage3d-loading', {who, done, total}); };
        // the body first when it changes (one parse, the old one stays on show until the new is ready)
        let bodyBuf = null;
        const bodyP = newBody ? bytesOf(bodyFile, stats, look.signal, true) : null;
        if (bodyP) bodyP.catch(() => {});                  // awaited below, after the pieces
        // 2.1.3: another person's look is worn on the player's own skeleton (npcBones): the player's base file for its node tree,
        // the one the player's figure uses when it is kept here, else the small web one. No answer: the look as its file has it
        const refFile = out.npc && newBody && idx.base ? ([tierOf(idx.base, true), idx.base.web].map(t => t && t.file).find(f => f && bytesKept.has(f))
          || (idx.base.web && idx.base.web.file) || '') : '';
        const refP = refFile ? bytesOf(refFile, stats, look.signal).then(glbJson, () => null) : null;
        const shape = this.settings().shape, shapeP = newBody && shape ? shapeOf(who, shape, signal).catch(() => null) : null;
        const got = await Promise.all(todo.map(async ([k, x]) => {
          try {
            const buf = await bytesOf(fileOf(x), stats, look.signal);
            if (stale()) return null;
            const obj = await v.parse(buf, {meshopt: true});
            if (x.g.more && window.Stage3DMore) { await window.Stage3DMore.dress(this.THREE, obj, x.g.more, look.signal); if (stale()) return null; }   // 2026-12-24 its colour
            // strand hair throws no shadow: the shadow pass doesn't know its lines and drew one big dark rectangle
            obj.traverse(o => { if (o.isLineSegments2) o.castShadow = false; });
            tick();
            // 2026-12-23 brows and lashes whose file has no brows or lashes in it (Lucia's Cat-eye lashes da4d2c04: a 28 cm bun of hair
            // above and behind the head; her brows 2e50b2e8, Jason's brows 025f155a): not drawn, named as not on the figure; the face keeps its own
            if (x.p && FACE_HAIR[x.g.slot] && !onFace(this.THREE, obj, FACE_HAIR[x.g.slot])) { out.missing.push({item: x.p.item, code: x.p.code, slot: x.p.slot, reason: 'bad'}); return null; }
            return [k, x, obj, hairFile(k) && !x.like && (out.npc || k !== 'base-hair') ? glbJson(buf) : null];     // a look's own hair: its file's joints too
          } catch (e) {
            if (e && e.name === 'AbortError') throw e;
            tick();
            const far = !!e && e.code === 'offline';
            if (x.p) out.missing.push({item: x.p.item, code: x.p.code, slot: x.p.slot, reason: far ? 'offline' : 'bad', again: far && !NO_USE.test(e.error || '')});
            return null;
          }
        }));
        if (newBody) bodyBuf = await bodyP;
        const ref = refP && await refP;
        const body = shapeP && await shapeP;
        const eyeR = eyeP && await eyeP;
        if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
        const coming = got.filter(Boolean), first = !this.shown;
        let hairLate = false;
        let was = null;
        await this.warm(coming.map(x => x[2]), () => !stale() && this.v === v);
        if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
        // the change itself is one picture: the old stage stays on show (a still of it, for a new body) until everything
        // new is in its place, then the new one shows through in a moment. The camera does not move, the turn stays
        if (newBody) {
          // one body load at a time: an older one still running ends first, so the newest body is the one left on show
          if (this.basing) { await this.basing.catch(() => {}); if (stale()) return Object.assign(out, {reason: 'stale'}); }
          while (this.changing) await this.changing;                       // (and no change under way on the old body: the four steps below)
          if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
          unveil = this.snap(first ? 420 : 300);
          if (!first) was = this.here();            // the viewer frames a new body from the front: the turn is kept here
          let npcFit = null;
          this.mute++;
          try {
            const load = this.basing = (async () => {
              await v.loadBase(asSrc(bodyBuf), {meshLayers: C.layers || {}});
              if (stale() || !out.npc) return;
              // 2.1.3: another person's look on the player's own skeleton (npcBones), before the pose and the clothes
              npcFit = ref ? npcBones(this.THREE, v, ref, glbJson(bodyBuf)) : null;
              // 2026-12-22: and its body whole, in one skin colour (stage3d-fit.js whole; the player's own body from the file asked for above)
              const F = FIT();
              if (F && F.whole) {
                try { await F.whole(this.THREE, v, {layers: idx.layers || {}, alive: () => !stale() && this.v === v,
                  own: refFile ? async () => v.parse(await bytesOf(refFile, stats, look.signal), {meshopt: true}) : null}); }
                catch (e) { if (!(e && e.name === 'AbortError')) this.fitFail(e); }
              }
            })();
            try { await load; } finally { if (this.basing === load) this.basing = null; }
            if (!stale() && v.base) await this.warm([v.base.root], () => !stale() && this.v === v);
          } finally { this.mute--; }
          this.files.clear();
          this.bodyFile = '';
          // a newer call came meanwhile: the viewer holds a body no current call asked for, so the next call loads its own
          if (stale()) { this.undressed(who); return Object.assign(out, {reason: 'stale'}); }
          this.who = who; this.bodyFile = bodyFile; this.body = {who, shape: body || null};
          if (this.bodyFor === seq) this.bodyFor = 0;
          this.npcFit = npcFit;
        } else if (todo.length || [...v.slots.keys()].some(k => !want.has(k))) unveil = this.snap(150);
        // 2026-12-22: in four steps with a breath between them (0.9 seconds in one go on a busy PC). Nothing is drawn meanwhile (mute), and
        // one change runs at a time: a newer look waits for the one that has begun
        while (this.changing) await this.changing;
        if (stale() || !this.v) { if (newBody) this.undressed(who); return Object.assign(out, {reason: 'stale'}); }
        let ended = null;
        this.changing = new Promise(r => { ended = r; });
        this.mute++;
        try {
          if (newBody) this.applyPose(false);
          for (const k of [...v.slots.keys()]) if (!want.has(k)) { v.removeSlot(k, false); this.files.delete(k); }
          for (const [k, x, obj, json] of coming) {
            // the look's own hair on the same skeleton as its body (its file may carry the look's own skeleton too)
            if (json && (this.npcFit || k !== 'base-hair') && v.base) {
              try { const base = v.base; rebind(this.THREE, obj, json, base.bones, c => restWorld(this.THREE, base, c), base.root.matrixWorld); }
              catch (e) { try { console.warn('3D look hair:', e); } catch { /* no console */ } }
            }
            if (x.g.more && window.Stage3DMore) { try { window.Stage3DMore.skin(this.THREE, v, obj, x.g.more, c => restWorld(this.THREE, v.base, c)); } catch (e) { this.fitFail(e); } }   // 2026-12-24 joints for a shape without any
            v.putSlot(k, obj, {layer: x.g.layer, hides: x.g.hides, tint: (window.Stage3DCos && window.Stage3DCos.tint ? window.Stage3DCos.tint(who, k, x.g.tint) : x.g.tint) || (x.p && unpainted(obj) ? nameTint(x.p.name) : null), defer: true});   // (2026-12-23 COSFIG: 16 tints against their name)
            const s = v.slots.get(k);
            if (s) s.more = x.g.more || null;     // (2026-12-24 ui/stage3d-more.js faces)
            if (s) s.kind = x.g.slot || '';
            if (s && x.p && window.Stage3DMore && window.Stage3DMore.deco) { try { window.Stage3DMore.deco(s.root, x.p.id, x.g.more); } catch (e) { this.fitFail(e); } }   // (the jeans' crosses)
            if (s) s.hair = x.g.hair === true && x.g.slot === 'hair';
            // 2026-12-23 a stand-in model (Save Garage: 'similar') without any mask of its own: 45 of Jason's (28 tops, 17 trousers: Tactical Cargos
            // (Earthy Green) showed his thighs through big holes) and 21 of Lucia's. The skin right under it is hidden by its shape (stage3d-fit.js
            // cover, coverOnly), never by a mask: what it does not cover stays
            if (s) s.coverOnly = x.g.similar === true && STAND_COVER[x.g.slot] && !(x.g.hides || []).some(h => Array.isArray(h) && /[1-9a-f]/i.test(String(h[1] || ''))) ? STAND_COVER[x.g.slot] : null;
            if (s) s.rank = CLOTH_RANK[slotIs(x.g)] || 0;   // (2026-12-23 stage3d-fit.js overOf: which piece lies over which)
            if (s) s.noMask = STAND_COVER[x.g.slot] && !(x.g.hides || []).some(realHide) && highOf(obj) >= NO_MASK ? STAND_COVER[x.g.slot] : null;   // (2026-12-24 NO_MASK)
            // 2026-12-25 (the owner, with a picture: "Some parts are still like this broken"): only what goes round the legs is taken for trousers. A string with a high waist is as tall
            // as shorts, and a whole band of the hips was cut away round it
            let legs = !!s && x.g.slot === 'bottom' && !!(s.noMask || s.coverOnly); if (legs) { try { legs = wraps(this.THREE, v, s.root); } catch (e) { this.fitFail(e); } }      // (never the whole figure for one piece's sake)
            if (s && s.noMask && legs) s.coverOnly = s.noMask;
            if (s && s.coverOnly && legs) s.root.traverse(o => { if (o.isMesh) o.userData.s3dLoose = true; });   // (stage3d-fit.js covered: loose)
            if (s && s.more && s.more.place && window.Stage3DMore.place) { try { window.Stage3DMore.place(this.THREE, v, k, c => restWorld(this.THREE, v.base, c)); } catch (e) { this.fitFail(e); } }   // (2026-12-24 an animal's part on a person)
            if (s && !s.bound && !hairFile(k) && x.g.slot !== 'hair' && x.g.slot !== 'beard') { try { holdRigid(this.THREE, v, s.root); } catch (e) { this.fitFail(e); } }   // 2.1.11: a plain piece at an arm follows it
            this.files.set(k, fileOf(x));
          }
          for (const [k, x] of want) { const s = hairFile(k) && v.slots.get(k); if (s) Object.assign(s, {roles: x.roles || null, thin: x.thin || '', like: x.like || '', tones: x.tones || null}); }
          v.s3dTheirs = C !== idx;                          // (2026-12-24 another person's own head and teeth)
          if (window.Stage3DMore && window.Stage3DMore.faces) { try { window.Stage3DMore.faces(v); } catch (e) { this.fitFail(e); } }
          if (window.Stage3DMore && window.Stage3DMore.over) { try { this.overMoved = window.Stage3DMore.over(this.THREE, v); } catch (e) { this.fitFail(e); } }
          if (window.Stage3DMore && window.Stage3DMore.wounds) { try { this.woundCut = window.Stage3DMore.wounds(this.THREE, v); } catch (e) { this.fitFail(e); } }   // (2026-12-24 a wound: the limb beyond it away)   // (2026-12-24 straps, armour, badges over the clothes)   // (2026-12-24 the figure's head under a face of its own)
          if (coming.length) this.helpers();
          await this.rest();
          if (this.disposed || !this.v) return Object.assign(out, {reason: 'stale'});
          // 2026-12-25 the body sliders move the body last (below): the hair is laid on it after them, once
          const late = !!(window.Stage3DBody && window.Stage3DBody.active(this));
          hairLate = late;
          if (!late) this.combHair();
          // 2.1.3: the hair colour on the hair (the barber's style or the character's own) and the beard colour on a beard;
          // another person's hair has its real colour (2026-12-22; its file has a default one) unless one is asked for
          const theirs = HS && HS.tones || {}, dye = this.dyeHair = first => { for (const [k, s] of v.slots) {      // (dyeHair: again after hairAgain())
            if (hairFile(k)) {                                                // (each part its own colour)
              const of = s.like && v.slots.get(s.like), its = (of || s).tones || {};       // a hairstyle in another one's place: that one's colour
              const hue = tones.hair || its.hair || (of ? ownTone(this.THREE, of.root) : null), dark = hue || theirs.hair;
              toneHair(this.THREE, s.root, hue, 'hair');
              toneHair(this.THREE, s.root, tones.beard || its.beard || besideTone(this.THREE, s.root, 'beard', dark), 'beard');
              toneHair(this.THREE, s.root, besideTone(this.THREE, s.root, 'brows', dark), 'brows');
              continue;
            }
            const g = itemOf(idx, who, k), kind = g && (g.slot === 'hair' || g.slot === 'beard') ? g.slot : '';
            if (!kind) continue;
            const r = toneHair(this.THREE, s.root, tones[kind] || theirs[kind] || null);
            if (tones[kind] && first === true) (r.strands ? out.toned : r.mesh ? out.untoned : []).push(k);
          } };
          dye(true);
          await this.rest();
          if (this.disposed || !this.v) return Object.assign(out, {reason: 'stale'});
          this.applyHidden();
          this.cover();
          const eyeN = this.eyesOn(eyeR || null);           // 2026-12-23 the eyes asked for, else the face's own again
          out.eyes = eyes ? !!eyeR && eyeN > 0 : null;
          if (window.Stage3DMore && window.Stage3DMore.eyes) { try { window.Stage3DMore.eyes(v); } catch (e) { this.fitFail(e); } }   // (2026-12-24 an eye piece of the list: its picture on these eyes)
          if (FIT() && FIT().skin) { try { out.skin = FIT().skin(this.THREE, v, skin || (window.Stage3DMore && window.Stage3DMore.tone ? window.Stage3DMore.tone(v) || null : null)); } catch (e) { this.fitFail(e); } }   // 2026-12-23 the body's skin as the game has it
          if (window.Stage3DCos) { try { out.cos = window.Stage3DCos.on(this, cos); } catch (e) { this.fitFail(e); } }   // (COSFIG: teeth, nails, piercings)
          await this.rest();
          if (this.disposed || !this.v) return Object.assign(out, {reason: 'stale'});
          this.fitNow(late ? {hats: false} : {});
          if (newBody) { if (first) this.pressed('full'); this.frameAgain(was); } else this.soles();
          if (window.Stage3DMore && window.Stage3DMore.after) { try { this.moreAfter = window.Stage3DMore.after(this.THREE, v); } catch (e) { this.fitFail(e); } }   // (2026-12-24 whole bodies, full animals)
          { const beast = this.beastBox() ? this.moreAfter.id : ''; if (beast !== (this.beast || '')) { this.beast = beast; this.frameAgain(null, 'other'); } }   // another animal, or the person again: the camera takes in what stands there now
        } finally { this.mute--; this.changing = null; ended(); }
        // 2026-12-22: the body sliders (setBody) on the new meshes too, before the new look shows (at most a few seconds)
        if (window.Stage3DBody) { try { await window.Stage3DBody.again(this); } catch (e) { this.fitFail(e); } if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
        }
        if (hairLate) { try { this.quietly(() => { if (this.combHair()) { this.dyeHair?.(); this.hairParts(); } this.fitNow(); }); } catch (e) { this.fitFail(e); } }   // 2026-12-25 the hair on the body as the sliders have it, then the hats
        if (this.lit || v.lit != null) this.shine();
        v.render();
        if (newBody || (this.inkMap && this.inkWant && this.inkWant.list.length)) void this.inkNow();     // (another face: its skin takes the ink too)
        if (unveil) { unveil(); unveil = null; }
        if (window.Stage3DBreathe) window.Stage3DBreathe.start(this);   // 2026-12-23 (COSFIG) the figure breathes a little (ui/stage3d-breathe.js; once a stage)
        if (!this.shown) { this.shown = true; this.root.classList.add('is-shown'); setTimeout(() => this.$('.s3d-hint').classList.add('is-gone'), 5000); }
        this.busy(total, total);
        this.$('.s3d-veil p').textContent = '';   // the model shows: no left-over "Loading … 5 of 5" for screen readers
        // clothes over clothes: worked out in slices while the new look is on show already; 'ready' when it is done
        await this.coverLater(seq);
        if (stale() || !this.v) return Object.assign(out, {reason: 'stale'});
        for (const [k, x] of want) if (x.p && v.slots.has(k)) {
          out.shown.push(x.p.item);
          if (x.g.similar) out.similar.push(x.p.item);
          if (!this.hidden.has(k) && !(this.gone && this.gone.has(k))) out.drawn++;
        }
        out.failed = out.missing.filter(m => m.reason !== 'none').map(m => m.item);
        out.bare = this.bare ? Object.assign({}, this.bare) : null;
        for (const m of out.missing) this.emit('stage3d-miss', m);
        const missing = out.missing.length;
        // 2026-12-24 a piece whose model can't be had now (no internet, its site down): one short line, also where the page writes its own notes;
        // the piece stays worn (and goes into the save) all the same
        const away = out.missing.some(m => m.reason === 'offline'), turn = (opts && opts[TURN]) || 0;
        out.trying = turn < NET.later.length && out.missing.some(m => m.again);      // 2026-12-27 one more try comes by itself
        clearTimeout(this.tryT);
        if (out.trying) this.tryT = setTimeout(() => { this.tryAgain(seq, who, pieces, opts, turn + 1).catch(() => {}); }, NET.later[turn]);
        this.$('.s3d-note').textContent = away && this.W.cantShow ? (out.trying ? this.W.loading : this.W.cantShow) : missing && this.notes ? fill(this.W.missing, {n: missing}) : '';
        if (this.panelOpen && newBody) this.panelDraw();
        Object.assign(out, {ok: true, seconds: Math.round(performance.now() - t0) / 1000, bytes: stats.bytes});
        this.emit('stage3d-ready', out);
        return out;
      } catch (e) {
        if (e && e.name === 'AbortError') return Object.assign(out, {reason: 'stale'});
        if (stale()) return Object.assign(out, {reason: 'stale'});
        // 2026-12-17: another person's look whose own body could not be had (a missing or broken file): the player's own
        // instead (npc false), as for a look the site hasn't; that look is not tried again for a minute
        if (out.npc && !this.disposed) { npcBad.set(who + '/' + npcId, Date.now()); return this.setLook(who, pieces, Object.assign({}, opts, {[NPC_OFF]: true})); }
        // the body or the list could not be had: the page's flat stage
        this.fail(e && ['offline', 'blocked', 'bad', 'none', 'webgl', 'module'].includes(e.code) ? (e.code === 'none' ? 'offline' : e.code) : 'bad');
        return Object.assign(out, {reason: this.failed});
      } finally {
        this.loads--;
        if (unveil) unveil();                     // never a still left over the live stage
        if (this.bodyFor === seq) this.bodyFor = 0;
      }
    }
    // 2026-12-23 the eye picture r (eyePicture) on the eye material of the body on show, or (null) the file's own again (eyeMaps)
    eyesOn(r) { const v = this.v; return v && v.base ? eyeMaps(this.THREE, v.base.root, r) : 0; }
    // 2026-12-24 FRAME (the NPC Editor's Glow, ui/npc-editor.js fig.eyeGlow): the eyes light up a little with their own picture; only on the figure, never in a
    // save. Off: each eye material's own light again. Called again after a new body or another eye picture (the light follows the picture on show)
    eyeGlow(on) {
      this.eyeGlowOn = !!on; const v = this.v; if (!v || !v.base) return 0;
      let n = 0;
      v.base.root.traverse(o => { if (!o.isMesh) return; for (const m of [].concat(o.material || [])) {
        if (!m || !EYE.mat.test(m.name || '') || !m.emissive) continue;
        const ud = m.userData || (m.userData = {});
        if (!ud.s3dGlow) ud.s3dGlow = {c: m.emissive.clone(), map: m.emissiveMap || null, k: m.emissiveIntensity};
        const g = ud.s3dGlow, map = on ? m.map || null : g.map;
        if (on) { m.emissive.setRGB(1, 1, 1); m.emissiveIntensity = 0.9; } else { m.emissive.copy(g.c); m.emissiveIntensity = g.k; }
        if (m.emissiveMap !== map) { m.emissiveMap = map; m.needsUpdate = true; }
        n++;
      } });
      try { this.draw(); } catch { /* drawn with the next picture */ }
      return n;
    }
    // tattoos (2026-12-17, ui/stage3d-ink.js): what is wanted is kept; a body that comes later gets them when it is on show
    setInk(who, list) { this.inkWant = {who, list: Array.isArray(list) ? list : []}; return this.inkNow(); }
    // 2026-12-22 the body sliders on this figure (ui/stage3d-body.js): values {slider name: -1..1} or null; kept over every later setLook
    setBody(who, values) { const B = window.Stage3DBody; return B ? B.set(this, who, values) : Promise.resolve({ok: false, reason: 'off', ms: 0, moved: 0}); }
    async inkNow() {
      const want = this.inkWant, run = this.inkRun = (this.inkRun || 0) + 1, root = this.v && this.v.base && this.v.base.root;
      const on = () => run === this.inkRun && !this.disposed && this.v && this.v.base && this.v.base.root === root && this.who === want.who;
      if (!want || !this.inkOpt || !root || !on() || (!this.ink && !this.inkMap && !want.list.length)) return;
      try {
        // 2026-12-24 (the owner: "everything have to match our dummy ... exactly the same"): where the game has it, for every tattoo its list knows; what it does
        // not know, or a body without that map (another person's own one), goes by the body part as before
        let left = want.list, r = {drawn: [], more: []};
        if (!this.inkMap && want.list.length) { const {InkMap} = await this.inkOpt.load(); if (!on()) return; if (InkMap) this.inkMap ||= new InkMap(this.THREE); }
        if (this.inkMap) {
          const there = want.list.length ? await this.inkMap.ready() : !!this.inkMap.places;
          if (!on()) return;
          const M = this.inkMap, have = there ? M.wear(root, this.v.slots) : [], fits = x => M.known(x.id) && M.places.items[x.id].some(p => have[p[0]]), exact = there ? want.list.filter(fits) : [];
          left = want.list.filter(x => !exact.includes(x) && (x.zone || !there));       // (without a body part there is no other way to draw it)
          const e = there ? await M.set(exact.map(x => x.id)) : r;
          if (!e || !on()) return;
          r = {drawn: e.drawn, more: [...e.more, ...want.list.filter(x => !exact.includes(x) && !left.includes(x)).map(x => x.id)]};
        }
        if (this.ink || left.length) {
          const {GameInk} = await this.inkOpt.load();
          if (!on()) return;
          this.ink ||= new GameInk(this.THREE, this.inkOpt.url);
          this.ink.wear(root, want.who, [...this.v.slots.values()].map(s => s.root));
          const o = await this.ink.set(want.who, left);
          if (!o || !on()) return;
          this.ink.step(1); r = {drawn: [...r.drawn, ...o.drawn], more: [...r.more, ...o.more]};
        }
        this.draw();
        this.emit('stage3d-ink', Object.assign({who: want.who}, r));
      } catch (e) { if (on()) { try { console.warn('3D tattoos:', e); } catch { /* no console */ } this.emit('stage3d-ink', {who: want.who, drawn: [], more: want.list.map(x => x.id)}); } }
    }
    // a picture of what is shown (2026-12-16, Outfit Studio 2: "a picture of the look"): a PNG Blob of w x h pixels (the
    // stage's own size when not given), from the same camera, with the room when it is on; caption: one small line at the
    // bottom. The stage on screen is drawn again as it was
    async photo({w, h, caption} = {}) {
      // a new body is loading (setLook mutes every picture meanwhile): wait for it, else the PNG was empty (review 2026-12-16).
      // Still muted after that (about 30 s): 'busy', the page says try again
      for (let n = 0; (this.mute || this.basing || this.nearLeft) && !this.disposed && n < 300; n++) await (this.basing ? this.basing.catch(() => {}) : new Promise(r => setTimeout(r, this.mute ? 100 : 20)));
      if (this.mute && !this.disposed) throw failure('busy');
      const v = this.v;
      if (!v || !v.base || !this.shown || this.disposed || this.failed) throw failure('off');
      const r = v.renderer, THREE = this.THREE;
      w = Math.max(64, Math.min(4096, Math.round(Number(w) || this.root.clientWidth || 600)));
      h = Math.max(64, Math.min(4096, Math.round(Number(h) || this.root.clientHeight || 800)));
      const size = r.getSize(new THREE.Vector2()), ratio = r.getPixelRatio(), aspect = v.camera.aspect;
      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      try {
        r.setPixelRatio(1); r.setSize(w, h, false);
        v.camera.aspect = w / h; v.camera.updateProjectionMatrix();
        v.render();
        g.drawImage(r.domElement, 0, 0, w, h);    // read at once, before anything else draws
      } finally {
        r.setPixelRatio(ratio); r.setSize(size.x, size.y, false);
        v.camera.aspect = aspect; v.camera.updateProjectionMatrix();
        this.draw();
      }
      const text = String(caption == null ? '' : caption).replace(/\s+/g, ' ').trim().slice(0, 140);
      if (text) {
        const px = Math.max(11, Math.round(h * 0.022)), pad = Math.round(px * 0.8);
        g.fillStyle = 'rgba(8,4,16,.55)'; g.fillRect(0, h - px - pad * 2, w, px + pad * 2);
        g.font = `600 ${px}px system-ui,sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = 'rgba(255,246,251,.92)';
        g.fillText(text, w / 2, h - pad - px / 2, w - pad * 2);
      }
      const blob = await new Promise(res => c.toBlob(res, 'image/png'));
      if (!blob) throw failure('bad');
      return blob;
    }
    dispose() {
      this.disposed = true;
      clearTimeout(this.hairLater); this.dyeHair = null;
      this.seq++;
      try { this.ctl.abort(); if (this.lookCtl) this.lookCtl.abort(); } catch { /* done */ }
      cancelAnimationFrame(this.raf);
      clearTimeout(this.reframe); clearTimeout(this.slowT); clearTimeout(this.holdT); clearTimeout(this.tryT);
      if (this.panelOpen) this.panel(false);
      if (this.isBig) { try { this.big(false); } catch { /* the rest goes all the same */ } }   // the page left: no window-sized view stays behind
      this.ro?.disconnect();
      try { for (const m of [this.halo, this.contact]) if (m) { m.geometry.dispose(); m.material.map?.dispose(); m.material.dispose(); } } catch { /* gone */ }
      try { if (this.room) this.room.dispose(); } catch { /* gone */ }
      try { this.ink?.dispose(); this.inkMap?.dispose(); } catch { /* gone */ }
      try { window.Stage3DBody?.drop(this); } catch { /* gone */ }
      this.room = this.ink = this.inkMap = null;
      try { this.v && this.v.dispose(); } catch { /* gone */ }
      this.v = null;
      this.root.remove();
      this.el.classList.remove('s3d-is-failed');
    }
  }

  // a lost WebGL context (graphics memory ran out): viewer3d tells its host ('sg-3d-lost'); the stage gives up and the
  // page's flat stage shows
  document.addEventListener('sg-3d-lost', e => {
    const st = e.target && e.target.closest && e.target.closest('.s3d');
    if (st && st.__stage) st.__stage.fail('webgl');
  });

  // 2026-12-23 ONEFIG: the figures of create() (see there); but: the one that is coming, never let go here
  const LIVE = new Set();
  function freeParked(but) { for (const x of [...LIVE]) if (x !== but && !x.seen()) { try { x.drop(); } catch { /* gone */ } LIVE.delete(x); } }

  // 2026-12-23 (FIGURE-10, the first show took 5.4 s: 2 s of it the character's index, which the server builds the first time, then the
  // base body behind it): what the first figure needs anyway is asked for beforehand, in an idle moment once a save is open (its Edit page
  // or a figure page is there): three.js and the viewer's code, the index and other people's list of the character, the base body and its
  // hair (kept in bytesKept). No renderer, nothing drawn; never while the 3D switch is off. Lucia first, Jason after her
  const prepared = new Set();
  function prepare(who) {
    if (!enabled() || !WHO.includes(who) || prepared.has(who)) return Promise.resolve(false);
    prepared.add(who);
    return (async () => {
      await modules();
      const j = await charIndex(who);
      npcIndex(who).catch(() => {});
      const files = [j.base && (j.base.hd || j.base.web), j.hair && (j.hair.web || j.hair.hd)].map(t => t && t.file).filter(f => typeof f === 'string' && f);
      for (const f of files) await bytesOf(f, {bytes: 0}, null, false);
      return true;
    })().catch(() => { prepared.delete(who); return false; });
  }
  (function soon() {
    if (typeof document === 'undefined' || typeof document.querySelector !== 'function' || typeof setTimeout !== 'function') return;
    let tries = 0;
    const later = (f, ms) => { const t = setTimeout(f, ms); if (t && typeof t.unref === 'function') t.unref(); };   // (never keeps a test's process alive)
    const look = () => { try { lookNow(); } catch { /* a page without it */ } };
    const lookNow = () => {
      try { if (sessionStorage.getItem('astra.stage3d.noAhead') === '1') return; } catch { /* none */ }   // (the measurement of the time without it)
      if (!enabled() || window.LiteMode?.on?.()) { if (++tries < 900) later(look, 2000); return; }   // (the switch may be turned on later; 2026-12-25 Lite mode: 10 MB for two figures only once one is looked at)
      if (!document.querySelector('[data-cat="lookbuilder"], #lkb-app, #bd-page')) { if (++tries < 900) later(look, 2000); return; }
      const go = () => prepare('lucia').then(() => prepare('jason'));
      if (typeof requestIdleCallback === 'function') requestIdleCallback(go, {timeout: 3000}); else later(go, 300);
    };
    later(look, 1500);
  })();
  window.Stage3D = {
    prepare,
    enabled, setEnabled, switchEl,
    mount(el, opts) {
      if (!el || !el.append) throw new TypeError('mount needs an element');
      const s = new Stage(el, opts);
      s.root.__stage = s;
      return s;
    },
    // the page's way in (ui/outfit-studio.js): create() now, mount(el) when its element exists; on(name, fn) for
    // 'failed', 'ready', 'loading', 'miss' and 'ink' (fn gets the event's detail). Nothing loads while the switch is off.
    // 2026-12-23 ONEFIG (the owner's PC stopped at 1:20 AM: "graphics driver out of resources", many figures at once): ONE live figure.
    // opts.owner names the page, opts.drop() is how that page lets its figure go. Before a new one mounts, every other figure that is
    // not in view (parked: its element out of the page or under [hidden]) is let go; the one in view is never touched. free() does the
    // same for a 3D view of another kind (the Car Studio's car), live() counts them (the page checks)
    create(opts = {}) {
      let st = null, heard = [], el0 = null;    // heard: the stage's events this page listens to, until dispose
      const subs = {}, held = {};               // held: what the page asked before the stage was mounted
      const relay = name => e => { for (const fn of subs[name] || []) { try { fn(e.detail || {}); } catch { /* the page's own */ } } };
      const me = {owner: String(opts.owner || ''), seen: () => !!el0 && el0.isConnected !== false && !(el0.closest && el0.closest('[hidden]')),
        drop: () => { if (typeof opts.drop === 'function') opts.drop(); if (st || LIVE.has(me)) h.dispose(); }};
      const h = {
        on(name, fn) { (subs[name] ||= []).push(fn); return this; },
        mount(el) {
          if (st) return this;
          freeParked(me); LIVE.add(me); el0 = el;
          heard = ['failed', 'ready', 'loading', 'miss', 'ink', 'body'].map(n => { const fn = relay(n); el.addEventListener('stage3d-' + n, fn); return () => el.removeEventListener('stage3d-' + n, fn); });
          st = window.Stage3D.mount(el, opts);
          if (held.hide) st.hide(held.hide);
          if (held.glow != null) st.glow(held.glow);
          for (const [who, x] of Object.entries(held.body || {})) void st.setBody(who, x);
          return this;
        },
        setLook(who, pieces, o) { return st ? st.setLook(who, pieces, o) : Promise.resolve({ok: false, reason: 'off'}); },
        setInk(who, list) { return st ? st.setInk(who, list) : Promise.resolve(); },
        setBody(who, values) { (held.body ||= {})[who] = values; return st ? st.setBody(who, values) : Promise.resolve({ok: false, reason: 'off', ms: 0, moved: 0}); },
        view(name, how) { return st ? st.view(name, how) : false; },
        big(on) { if (st) st.big(on); },
        turn(dir) { if (st) st.turn(dir); },
        hide(ids) { held.hide = ids; if (st) st.hide(ids); },
        glow(id) { held.glow = id; if (st) st.glow(id); },
        set(x) { if (st) return st.set(x); saveSettings(cleanSettings(x, viewSettings())); return this.settings(); },
        settings() { return st ? st.settings() : viewSettings(); },
        setPose(name) { if (st) st.setPose(name); },
        photo(o) { return st ? st.photo(o) : Promise.reject(failure('off')); },
        dispose() { LIVE.delete(me); if (st) st.dispose(); st = null; for (const off of heard) off(); heard = []; },
        get stage() { return st; },
      };
      return h;
    },
    free: () => freeParked(null), live: () => ({all: LIVE.size, seen: [...LIVE].filter(x => x.seen()).length, owners: [...LIVE].map(x => x.owner)}),
    words, choice, lang: pageLang,
    // 2026-12-13: what the Car Studio's 3D view (ui/car3d.js) shares with this stage: the server calls with their places and
    // limits, the models kept for this page, three.js with the viewer, and the stage's styles
    tools: {BASE, API, api, bytesOf, modules, failure, style},
    // a picture thumb() made, as markup for a page that draws with strings (the URL is a blob: of this page)
    thumbImg(url, cls = '') { return /^blob:/.test(String(url)) ? `<img class="s3d-thumb ${String(cls).replace(/[^\w -]/g, '')}" src="${url}" alt="" draggable="false">` : ''; },
    hexItem, thumb, thumbCancel, thumbClose,
    // 2026-12-11 review: true when the loaded index shows this piece with a stand-in model (Save Garage: 'the nearest
    // model of its type'), false for its own model, undefined while the index is not loaded or for a piece without a
    // model. Answers at once and never asks the server (the studio marks its cards with it).
    isSimilar(who, piece) {
      const j = indexLoaded.get(who), id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
      const g = itemOf(j, who, id);           // 2.1.11: an NPC clothes piece drawn with another model counts as similar
      return g ? g.similar === true : undefined;
    },
    // 2026-12-24 ahead(who, piece): the page asks this when the mouse has rested on a card for 0.3 s: that piece's shape (one of the other
    // shapes, ui/stage3d-more.js) and its colour picture are fetched now, one at a time and only when no other is on its way; a press
    // then finds them here. true when it started one. Never waits, never draws
    ahead(who, piece) {
      if (!enabled() || aheadOn || !WHO.includes(who)) return false;
      const j = indexLoaded.get(who), id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
      if (!j || !id) return false;
      stateIs(id, stateOf(piece));
      const g = itemOf(j, who, id), file = g && g.more && g.src && g.src.web && g.src.web.file;
      if (!file || bytesKept.has(file) || ahead.has(file)) return false;
      const M = window.Stage3DMore, mine = aheadOn = {file, ctl: new AbortController()};
      Promise.all([bytesOf(file, {bytes: 0}, null, false, mine.ctl.signal).catch(() => null), M && M.warm ? M.warm(g.more).catch(() => null) : null]).finally(() => { if (aheadOn === mine) aheadOn = null; });
      return true;
    },
    // 2026-12-16 (Outfit Studio 2): true when the loaded index has a model for this piece, false when it has none, null
    // while the index is not loaded (it comes with the first look of that character). Answers at once, never asks the server
    _sgMesh: sgMesh,                             // (ui/stage3d-more.js)
    hasModel(who, piece) {
      const j = indexLoaded.get(who), id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
      if (!j) return null;
      return !!itemOf(j, who, id);              // 2.1.11: an NPC clothes piece has one when ui/npcwear-art.js names one
    },
    // 2.1.3: how a piece is drawn, for a page that must not show a change the figure does not make (two colours of one model
    // file and one colour look the same): {file, tint} (its model file; its colour [r, g, b], or null when the file has its own
    // colours), null without a model, undefined while the index is not loaded. Answers at once, never asks the server
    look3d(who, piece) {
      const j = indexLoaded.get(who), id = hexItem(piece && typeof piece === 'object' ? piece.item : piece);
      if (!j) return undefined;
      const g = itemOf(j, who, id), src = g && g.src && (g.src.web || g.src.hd);
      return g ? {file: src && typeof src.file === 'string' ? src.file : '', tint: Array.isArray(g.tint) ? g.tint.slice(0, 3) : null} : null;
    },
    // 2026-12-17 (the Look builder): the looks of other people the site has whole models of, for setLook's opts.npc. A Map of
    // its own each time: id -> {hash, kind}. Nothing is asked while the switch is off
    npcLooks(who) {
      if (!enabled() || !WHO.includes(who)) return Promise.resolve(new Map());
      return npcIndex(who).then(m => new Map([...m].map(([id, x]) => [id, {hash: x.hash, kind: x.kind}])), () => new Map());
    },
    // at once, never a request: true / false, or null while that character's looks are not loaded
    hasNpc(who, id) { const m = npcLoaded.get(who); return m ? typeof id === 'string' && m.has(id) : null; },
    npcInfo(who, id) { const m = npcLoaded.get(who), x = m && typeof id === 'string' ? m.get(id) : null; return x ? {hash: x.hash, kind: x.kind, hair: x.hair ? x.hair.roles.slice() : []} : null; },
    faceUrl, face,
    // 2026-12-23 a small round picture of the iris of eyes of others ({look, drawing}: look_parts' eye3d) as a blob: URL at once, or ''
    // (asking starts it, one at a time; 'stage3d-eyes' on window when one came). Nothing is asked while the switch is off
    eyePic,
    _eyes: {eyeOk, eyeImage, eyePicture, eyeMaps, EYE},   // the page test's view of the eye rules
    _npc: {read: readNpc, charFor, underSkin, FACE},   // the page test's view of the look rules and the face queue
    _bones: {glbJson, skeletonFrom, rebind, npcBones, restWorld, toneHair, toneOf, ownTone, besideTone, TONE, holdRigid},   // 2.1.3: and of the skeleton and hair colour rules (2.1.11: a plain piece at an arm)
    _npcWear: {npcWear, itemOf},              // 2.1.11: the page test's view of the NPC clothes rule
    MAX_PIECES,
    _depth: DEPTH,                            // the fit test tunes these
    _coverHides: coverHides,                  // the page test's view of the skin rule (COVER)
    _thumbHooks: hooks, _thumbWaiting: () => waiting.length, _thumbOpen: () => !!thumbV,   // the page test's view of the picture queue (ONEFIG: and of the hidden viewer)
    _net: NET,                                // the page test's view of the download limits
    POSES,                                    // the pose numbers (the test page tunes them)
    forget() {
      indexes.clear(); shapes.clear(); indexLoaded.clear(); bytesKept.clear(); kept = 0; for (const p of thumbs.values()) p.then(u => URL.revokeObjectURL(u), () => {}); thumbs.clear();
      npcIndexes.clear(); npcLoaded.clear(); npcBad.clear();
      while (faceQueue.length) faceQueue.pop().resolve('');
      for (const j of faces.values()) if (j.url) URL.revokeObjectURL(j.url);
      faces.clear(); faceNews.length = 0;
      for (const p of eyeSrcs.values()) p.then(r => { if (r && r.url) URL.revokeObjectURL(r.url); }, () => {});
      eyeSrcs.clear(); eyeAsk.length = 0;
    }
  };
})();
