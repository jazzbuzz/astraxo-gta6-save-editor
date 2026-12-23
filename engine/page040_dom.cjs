// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// engine/test_page040_dom.py runs this in Electron: a hidden window opens ui-040/index.html as a local file and checks the
// rendered 0.4.0 catalog prototype the way ui/selftest.cjs checks the editor. No network: every http, https and ws request
// is cancelled and counted (there must be none). Results go to stdout as one line: RESULTS <json>.
// Settings from the environment: P040_PAGE (the index.html path), P040_UD (a scratch profile folder), P040_NEON (engine/neon,
// read for the picture owners and their credits) and P040_UNLOCKS (engine/unlocks.json, read for the wardrobe indexes).
'use strict';
const { app, BrowserWindow, session } = require('electron');
const fs = require('fs');
const url = require('url');
const path = require('path');

const PAGE = process.env.P040_PAGE, UD = process.env.P040_UD;
app.setPath('userData', UD);
app.commandLine.appendSwitch('force-device-scale-factor', '1');
const results = [], web = [], files = [], failed = [], errors = [], warnings = [];
const check = (name, ok, detail) => results.push({ name, ok: !!ok, detail: ok ? '' : JSON.stringify(detail === undefined ? '' : detail).slice(0, 700) });
const pause = ms => new Promise(r => setTimeout(r, ms));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const ROOT = path.dirname(PAGE).replace(/\\/g, '/').toLowerCase();

// The data the pictures and the clothing must agree with, read from engine/neon and engine/unlocks.json, not from the page.
const NEON = process.env.P040_NEON, VJ = JSON.parse(fs.readFileSync(path.join(NEON, 'vehicles.json'), 'utf8'));
const WINDEX = JSON.parse(fs.readFileSync(path.join(NEON, 'pictures', 'weapons', 'index.json'), 'utf8'));
const WARD = JSON.parse(fs.readFileSync(process.env.P040_UNLOCKS, 'utf8')).wardrobe;
const stemOf = p => (p ? path.basename(p, path.extname(p)) : null);
const OWN_PIC = Object.fromEntries(VJ.models.map(m => [m.id, stemOf(m.picture)]));             // a model's own picture
const STEM_CREDIT = { v: {}, w: {} };                                                           // a picture's own label
VJ.models.forEach(m => { if (m.picture && m.picture_credit) STEM_CREDIT.v[stemOf(m.picture)] = m.picture_credit; });
Object.keys(WINDEX).forEach(k => { STEM_CREDIT.w[k] = '(c) GTABase.com'; });   // the label pictures/weapons/CREDITS.txt promises

// the chip order the draft plan gives (road cars | bikes | aircraft | boats | emergency | military | work | other)
const CLASS_ORDER = ['super', 'sports', 'sportsclassic', 'muscle', 'coupe', 'sedan', 'compact', 'suv', 'offroad', 'pickup', 'van',
  'motorcycle', 'bicycle', 'plane', 'helicopter', 'boat', 'emergency', 'military', 'work', 'other'];
// The phone list's texts, written out here on their own (not taken from the page), and what each phone scene must show.
const FULL = 'The phone list is full (40 of 40).';
const ROOM = n => `Room for ${n} more on the phone list (it holds 40)`;
const ROWS = n => (n === 1 ? '1 row without a vehicle counts toward the 40.' : `${n} rows without a vehicle count toward the 40.`);
const ITEMS = (now, after) => `Items for Lucia: ${now} → ${after} (the most seen loading in the game: 5,832)`;
const NO_ITEMS = 'This save already holds close to the most items a save is known to load, so no vehicle can be added.';
const NO_STREET = 'This save has no vehicle out of a garage to place new ones beside. Drive one out in the game, save, and download again.';
const NO_LAYOUT = 'This save’s vehicle list is not laid out the way the editor knows, so no vehicle can be added.';
const NO_CATALOG = 'The editor’s lists are missing. Install the editor again.';
const NO_POOL = 'This save’s vehicle out of a garage stands in the unnamed garage pool. Adding vehicles beside it opens after that is tested in the game.';
const POOL = 'New vehicles go beside one that stands in the unnamed garage pool, not tried in the game yet: every pick here is a trial.';
const AT_MOST = 'This save is at the most items a save is known to load (5,832): each vehicle goes past it.';
const OVER = 'This goes past the most items a save is known to load (5,832). Pick fewer.';
// used: the meter's count (rows or cars, as the rule says); room: the text before any pick; can: how many picks fit;
// end: the text once they are in; warn / warnEnd: the Items warning (owner build, no ceiling) before and after; pool: the
// untested-placement note (every pick a trial)
const SCENES = {
  donor: { used: 21, room: NO_ITEMS, rows: ROWS(1), items: 5832, can: 0 },
  donorOwner: { used: 20, room: ROOM(20), rows: '', items: 5832, can: 20, end: FULL, warn: AT_MOST, warnEnd: OVER },
  sarc5: { used: 20, room: ROOM(20), rows: ROWS(1), items: 5786, can: 20, end: FULL },
  memoryRows: { used: 40, room: FULL, rows: ROWS(21), items: 4439, can: 0 },
  memoryCars: { used: 19, room: ROOM(21), rows: '', items: 4439, can: 21, end: FULL },
  over41: { used: 41, room: 'The phone list already holds 41, more than the 40 it is known to hold.', rows: ROWS(22), items: 4438, can: 0 },
  over41Cars: { used: 19, room: ROOM(21), rows: '', items: 4438, can: 21, end: FULL, pool: true },
  pool: { used: 5, room: NO_POOL, rows: ROWS(1), items: 4511, can: 0 },
  noStreet: { used: 0, room: NO_STREET, rows: '', items: 120, can: 0 },
  itemsNear: { used: 20, room: 'Room for 3 more: this save is close to the most items a save is known to load (5,832).', rows: ROWS(1), items: 5829, can: 3,
    end: 'No more vehicles: with these picks this save reaches 5,832 items, the most a save is known to load.' },
  layout: { used: 20, room: NO_LAYOUT, rows: ROWS(1), items: 5786, can: 0 },
  catalog: { used: 20, room: NO_CATALOG, rows: ROWS(1), items: 5786, can: 0, tiles: 0 },
  roomCut: { used: 20, room: ROOM(2), rows: ROWS(1), items: 5786, can: 2, end: 'No more vehicles can be added to this save.' },
  unknownWhy: { used: 20, room: 'No vehicle can be added to this save (future_reason).', rows: ROWS(1), items: 5786, can: 0 }
};

// Facts about the page the checks below compare; run inside the page.
const FACTS = `(() => {
  const M = window.MOCK_040, q = s => [...document.querySelectorAll(s)];
  const visible = q('.unlock-pane:not([hidden])').map(p => p.id);
  const boxes = q('.unlock-pane:not([hidden]) .pic-box').map(b => {
    const tile = b.closest('[data-tile]'), credit = b.querySelectorAll('.pic-credit');
    return { tile: tile ? tile.dataset.tile : (b.closest('.kit-pic') ? 'kit' : '?'), image: b.querySelectorAll('image').length,
      href: (b.querySelector('image') || { getAttribute: () => '' }).getAttribute('href'), credits: credit.length,
      credit: credit[0] ? credit[0].textContent : '', creditId: credit[0] ? credit[0].dataset.kind + ':' + credit[0].dataset.id : '',
      none: (b.querySelector('.pic-none') || {}).textContent || '' };
  });
  const loose = q('image').filter(i => !i.closest('.pic-box') && !i.closest('svg.brand-logo')).length;
  const ids = q('[id]').map(e => e.id), dup = ids.filter((x, i) => ids.indexOf(x) !== i);
  const unlabelled = q('input, select, textarea').filter(e => !(e.getAttribute('aria-label') || e.closest('label') ||
    (e.id && document.querySelector('label[for="' + e.id + '"]')))).map(e => e.id || e.outerHTML.slice(0, 80));
  const bad = /\\b(undefined|NaN|null)\\b/;
  const attrs = q('*').flatMap(e => [...e.attributes].map(a => a.value)).filter(v => bad.test(v));
  const send = document.getElementById('proto-send');
  return { visible, boxes, loose, dup, unlabelled, badText: bad.test(document.body.innerText) ? document.body.innerText.match(bad)[0] : '',
    badAttrs: attrs.slice(0, 5), html: document.documentElement.outerHTML, switches: q('[role="switch"]').length,
    tiles: q('.unlock-pane:not([hidden]) [data-tile]').map(e => e.dataset.tile),
    toasts: q('#toasts .toast').map(e => e.textContent),
    send: send ? JSON.parse(send.textContent) : null,
    review: q('#review-list li').map(li => [...li.childNodes].map(n => n.textContent).join(' ').replace(/\\s+/g, ' ').trim()).join('\\n') };
})()`;

// The credit label of every picture in the open pane (the kit panel's big picture included) is shown in full and as the
// data has it: not hidden (display, visibility, opacity, content-visibility, clip-path), at least 11px, drawn as written
// (no text-transform, no small caps, no ::before/::after text, innerText = the text), its colour solid (alpha >= 0.9, the
// text fill too) with contrast >= 4.5 against its own background laid over white and over black (a light or dark
// picture), no filter and no blend mode on it or above it, inside its picture, not cut, the top thing at its centre, its
// text as wide as the font draws it. Ancestors' opacity is reported apart (owned 0.8 and locked 0.55 tiles are fine).
const CREDITS_SEEN = `(() => {
  if (!document.getElementById('cv-off')) { const s = document.createElement('style'); s.id = 'cv-off';
    s.textContent = '.pic-tile{content-visibility:visible!important}'; document.head.appendChild(s); }
  const rgba = v => { const m = String(v).match(/rgba?\\(([^)]+)\\)/); if (!m) return null;
    const p = m[1].split(/[\\s,\\/]+/).filter(Boolean).map(x => x.endsWith('%') ? parseFloat(x) / 100 : Number(x)); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const lum = c => 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2]);
  const over = (c, base) => [0, 1, 2].map(i => c[i] * c[3] + base[i] * (1 - c[3]));
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const ctx = document.createElement('canvas').getContext('2d');
  const out = [], ops = [];
  let kit = 0;
  for (const c of document.querySelectorAll('.unlock-pane:not([hidden]) .pic-credit')) {
    c.scrollIntoView({ block: 'center' });
    if (c.closest('#kit-panel')) kit++;
    const box = c.closest('.pic-box').getBoundingClientRect(), r = c.getBoundingClientRect(), s = getComputedStyle(c);
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    const why = [];
    if (s.display === 'none' || s.visibility !== 'visible' || Number(s.opacity) < 0.99 || s.contentVisibility === 'hidden') why.push('hidden');
    if (s.clipPath && s.clipPath !== 'none') why.push('clip-path ' + s.clipPath);
    if (parseFloat(s.fontSize) < 11) why.push('font ' + s.fontSize);
    if (s.textTransform !== 'none') why.push('text-transform ' + s.textTransform);
    if (s.fontVariantCaps !== 'normal') why.push('font-variant ' + s.fontVariantCaps);
    if (c.innerText !== c.textContent) why.push('shown as "' + c.innerText + '"');
    for (const pe of ['::before', '::after']) { const v = getComputedStyle(c, pe).content; if (v && v !== 'none' && v !== 'normal') why.push(pe + ' ' + v); }
    const col = rgba(s.color), fill = rgba(s.webkitTextFillColor || s.color), bg = rgba(s.backgroundColor) || [0, 0, 0, 0];
    if (!col || col[3] < 0.9) why.push('colour ' + s.color);
    if (!fill || fill[3] < 0.9) why.push('text fill ' + s.webkitTextFillColor);
    if (fill) { const worst = Math.min(...[[255, 255, 255], [0, 0, 0]].map(base => { const b = over(bg, base); return ratio(over(fill, b), b); }));
      if (worst < 4.5) why.push('contrast ' + worst.toFixed(2)); }
    let op = 1;
    for (let e = c; e && e !== document.documentElement; e = e.parentElement) {
      const es = getComputedStyle(e);
      if (es.filter !== 'none') why.push('filter ' + es.filter + ' on ' + (e === c ? 'the label' : e.className || e.tagName));
      if (es.mixBlendMode !== 'normal') why.push('blend ' + es.mixBlendMode + ' on ' + (e === c ? 'the label' : e.className || e.tagName));
      if (e !== c) op *= Number(es.opacity);
    }
    ops.push(Number(op.toFixed(3)));
    if (op < 0.5) why.push('ancestors opacity ' + op.toFixed(2));
    if (r.left < box.left - 0.5 || r.right > box.right + 0.5 || r.top < box.top - 0.5 || r.bottom > box.bottom + 0.5) why.push('outside its picture');
    if (c.scrollWidth > c.clientWidth + 1) why.push('cut');
    if (!hit || !(hit === c || c.contains(hit))) why.push('covered by ' + (hit ? hit.className || hit.tagName : 'nothing'));
    if (r.width < 20 || r.height < 12) why.push('too small ' + r.width + 'x' + r.height);
    const range = document.createRange(); range.selectNodeContents(c);
    const tr = range.getBoundingClientRect(); ctx.font = s.font;
    const want = ctx.measureText(c.textContent).width;
    if (tr.width < want * 0.85 || tr.width > want * 1.25 || tr.left < r.left - 0.5 || tr.right > r.right + 0.5 || tr.height < 8) why.push('text drawn ' + tr.width.toFixed(1) + ' wide, font draws ' + want.toFixed(1));
    if (why.length) out.push(c.dataset.id + ': ' + why.join(', '));
  }
  document.getElementById('cv-off').remove();
  window.scrollTo(0, 0);
  return { n: document.querySelectorAll('.unlock-pane:not([hidden]) .pic-credit').length, bad: out, kit,
    minOpacity: ops.length ? Math.min(...ops) : 1, opacities: [...new Set(ops)].sort() };
})()`;

app.whenReady().then(async () => {
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] }, (d, cb) => { web.push(d.url); cb({ cancel: true }); });
  session.defaultSession.webRequest.onCompleted({ urls: ['file://*/*'] }, d => files.push(d.url));
  session.defaultSession.webRequest.onErrorOccurred({ urls: ['<all_urls>'] }, d => { if (!/^https?:|^wss?:/.test(d.url)) failed.push(d.url + ' ' + d.error); });
  const win = new BrowserWindow({ show: false, width: 1500, height: 950, useContentSize: true, paintWhenInitiallyHidden: true,
    backgroundColor: '#05040a', webPreferences: { sandbox: true, contextIsolation: true, backgroundThrottling: false } });
  win.webContents.on('console-message', (_e, level, msg) => { (level >= 3 ? errors : level === 2 ? warnings : []).push(msg); });
  win.webContents.on('render-process-gone', (_e, d) => errors.push('renderer gone: ' + d.reason));
  const js = code => win.webContents.executeJavaScript(code, true);
  const open = async (query = '') => { await win.loadURL(url.pathToFileURL(PAGE).href + query); await pause(450); };
  const facts = () => js(FACTS);
  const M = async () => js('window.MOCK_040');
  const click = sel => js(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return false; e.click(); return true; })()`);
  const type = (id, value) => js(`(() => { const e = document.getElementById(${JSON.stringify(id)}); e.value = ${JSON.stringify(value)};
    e.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
  const pick = (selValue, sel) => js(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e.value = ${JSON.stringify(selValue)};
    e.dispatchEvent(new Event('change', { bubbles: true })); return e.value; })()`);
  // A change event on a box the page has disabled, ticked by force: the handler itself must refuse it.
  const force = sel => js(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return 'missing'; if (!e.disabled) return 'not disabled';
    e.checked = true; e.dispatchEvent(new Event('change', { bubbles: true })); return 'sent'; })()`);
  const text = sel => js(`(document.querySelector(${JSON.stringify(sel)}) || {}).textContent || ''`);
  const num = async () => (await text('#veh-bar .cat-num')).replace(/\s/g, '');
  const sendOf = (f, src, inv) => (f.send || []).filter(c => c.src === src && (inv === undefined || c.inv === inv));
  let data = null;
  const itemOf = tile => { const [k, id] = tile.split(':'); return k === 'v' ? data.vehicles.items.find(c => c.id === id) : null; };
  const common = (f, where, who = 0) => {
    check(where + ': no img element and no web address in the page markup', !/<img|http/i.test(f.html), (f.html.match(/.{40}(<img|http).{40}/i) || [''])[0]);
    check(where + ': unique ids', f.dup.length === 0, f.dup);
    check(where + ': every input and select is labelled', f.unlabelled.length === 0, f.unlabelled);
    check(where + ': no undefined, NaN or null in the text or attributes', !f.badText && !f.badAttrs.length, [f.badText, f.badAttrs]);
    check(where + ': no role=switch', f.switches === 0);
    check(where + ': every picture is in a picture box (the brand mark aside)', f.loose === 0, f.loose);
    for (const b of f.boxes) {
      if (b.image) check(`${where}: ${b.tile} shows its picture with exactly one credit`, b.credits === 1 && b.credit.length > 0, b);
      else check(`${where}: ${b.tile} has no picture, no credit, and says No picture yet`, b.credits === 0 && b.none === 'No picture yet', b);
    }
    // the picture belongs to its tile: the item's own file stem, and the label is that same picture's credit (F4)
    const wrong = [];
    for (const b of f.boxes.filter(x => x.image)) {
      const [k, id] = b.creditId.split(':');
      const item = k === 'v' ? data.vehicles.items.find(c => c.id === id) : data.weapons.lists[who].items.find(g => g.id === id);
      const tileId = b.tile === 'kit' ? id : b.tile.slice(2);
      const own = k === 'v' ? OWN_PIC[tileId] : (WINDEX[tileId] ? tileId : null);
      const want = item && `pic/${k}/${item.pic}.webp`;
      if (!item || id !== tileId || item.pic !== own || b.href !== want || b.href !== `pic/${k}/${own}.webp` || b.credit !== STEM_CREDIT[k][own] || b.credit !== item.credit)
        wrong.push({ tile: b.tile, href: b.href, credit: b.credit, own, ownCredit: STEM_CREDIT[k][own] });
    }
    check(`${where}: each picture is its own item's (href pic/<kind>/<own stem>.webp) under that picture's own credit`, wrong.length === 0, wrong);
  };

  try {
    data = await (async () => { await open(); return M(); })();
    const cars = data.vehicles.items, guns = data.weapons.lists[0].items;
    const carCredit = Object.fromEntries(cars.map(c => [c.id, c.credit]));

    // ---------------- A. the page as it opens: the Vehicles tab
    let f = await facts();
    common(f, 'A');
    check('A: three tabs, Vehicles, Weapons, Outfits, each with a pane in the page, one open',
      same(await js(`[...document.querySelectorAll('[data-action="unlockTab"]')].map(b => b.dataset.tab)`), ['vehicles', 'weapons', 'outfits'])
      && (await js(`document.querySelectorAll('.unlock-pane').length`)) === 3 && same(f.visible, ['pane-vehicles']), f.visible);
    check('A: every car of the mock is a tile (32, one page of 48)', f.tiles.length === cars.length && cars.length === 32, f.tiles.length);
    const vehBoxes = f.boxes.filter(b => b.tile.startsWith('v:'));
    check('A: 30 tiles show a picture; pulsebike (no picture) and buffalo (picture sent without its credit) the drawn placeholder',
      vehBoxes.filter(b => b.image).length === 30 && same(vehBoxes.filter(b => !b.image).map(b => b.tile).sort(), ['v:buffalo', 'v:pulsebike']),
      vehBoxes.filter(b => !b.image).map(b => b.tile));
    const buf = cars.find(c => c.id === 'buffalo');
    check('A: the mock sends buffalo with a picture stem and no credit, and the page draws no image for it (no credit, no picture)',
      buf && buf.pic === 'buffalo' && buf.credit === null && (await js(`document.querySelectorAll('[data-tile="v:buffalo"] image').length`)) === 0);
    check('A: each credit label is the data\'s, verbatim', vehBoxes.filter(b => b.image).every(b => b.credit === carCredit[b.tile.slice(2)]),
      vehBoxes.filter(b => b.image && b.credit !== carCredit[b.tile.slice(2)]));
    check('A: 24 labels read via GTA Wiki and 6 via XenoKing', vehBoxes.filter(b => b.credit === 'via GTA Wiki').length === 24
      && vehBoxes.filter(b => b.credit === 'via XenoKing').length === 6);
    const decoded = await js(`Promise.all([...new Set([...document.querySelectorAll('.pic-box image')].map(i => i.getAttribute('href')))].map(h =>
      new Promise(res => { const im = new Image(); im.onload = () => res([h, im.naturalWidth]); im.onerror = () => res([h, 0]); im.src = h; })))`);
    const named = cars.filter(c => c.pic && c.credit).length + guns.filter(g => g.pic && g.credit).length;   // the hidden Weapons pane is in the page too
    check(`A: Chromium decodes every picture the page names (${named}: cars and weapons)`, decoded.length === named && decoded.every(d => d[1] > 0),
      [decoded.length, decoded.filter(d => !d[1])]);
    const trialTags = await js(`[...document.querySelectorAll('[data-tile^="v:"]')].map(e => [e.dataset.tile.slice(2), (e.querySelector('.tag.trial') || {}).textContent || '', (e.querySelector('.tag.trial') || {}).title || ''])`);
    const want = Object.fromEntries(cars.map(c => [c.id, c.trial && !c.owned ? 'Trial' + ({ aircraft: ' · Aircraft', police: ' · Police', shared: ' · Shared' }[c.trial] || '') : '']));
    check('A: trial badges on exactly the trial cars, with the reason (14)', trialTags.every(([id, tag]) => tag === want[id]) && trialTags.filter(x => x[1]).length === 14,
      trialTags.filter(([id, tag]) => tag !== want[id]));
    check('A: every trial badge says why in its title', trialTags.filter(x => x[1]).every(x => x[2].startsWith('Trial: ')));
    const emerus = cars.find(c => c.id === 'emerus');
    const em = await js(`(() => { const t = document.querySelector('[data-tile="v:emerus"]'), i = document.getElementById('nv-emerus');
      return [t.classList.contains('owned'), !!t.querySelector('.tag.ok'), !!t.querySelector('.tag.trial'), i.checked, i.disabled]; })()`);
    check('A: the owned car (emerus, sent with trial "shared" as the engine sends it) is ticked, locked, Owned and carries no trial badge',
      emerus.owned && emerus.trial === 'shared' && same(em, [true, true, false, true, true]), [emerus.trial, em]);
    const chips = await js(`[...document.querySelectorAll('#veh-chips .car-chip')].map(b => [b.dataset.cls, Number(b.querySelector('small').textContent)])`);
    const counts = {}; cars.forEach(c => { counts[c.cls] = (counts[c.cls] || 0) + 1; });
    check('A: chips are built from the data: All 32, then one per class that has cars, in the plan\'s order',
      same(chips, [['all', cars.length], ...CLASS_ORDER.filter(k => counts[k]).map(k => [k, counts[k]])]), chips);
    check('A: 3 group separators between road cars, bikes, aircraft and the rest', (await js(`document.querySelectorAll('#veh-chips .cat-sep').length`)) >= 3);
    check('A: the bar reads 35 / 40 (rows, as the phone object\'s rule says) and room for 5', (await num()) === '35/40'
      && (await text('#veh-bar .cat-room')) === ROOM(5), [await num(), await text('#veh-bar .cat-room')]);
    check('A: the bar says the pending row counts toward the 40, and the Items now and the most seen', (await text('#veh-bar .cat-rows')) === ROWS(1)
      && (await text('#veh-bar .cat-items')) === ITEMS('5,786', '5,786'), [await text('#veh-bar .cat-rows'), await text('#veh-bar .cat-items')]);

    // credit labels shown in full at three window sizes and three zoom levels (Windows 100 %, 125 %, 150 %)
    for (const [w, h] of [[1500, 950], [1100, 800], [820, 900]]) {
      win.setContentSize(w, h);
      for (const z of [1, 1.25, 1.5]) {
        win.webContents.setZoomFactor(z); await pause(220);
        const r = await js(CREDITS_SEEN);
        check(`A: at ${w}x${h} and ${Math.round(z * 100)} %, all ${r.n} vehicle credit labels show in full, as written, solid and legible`, r.n === 30 && r.bad.length === 0, r.bad);
      }
    }
    win.webContents.setZoomFactor(1); win.setContentSize(1500, 950); await pause(200);
    const op = await js(CREDITS_SEEN);
    check('A: the labels\' own opacity is 1; the tiles above them are at most dimmed to 0.8 (owned) or 0.55 (locked)', op.minOpacity >= 0.5, op.opacities);

    // ---------------- B. Hide trials, picks up to the 40 limit, the basket, the change guard
    await click('[data-action="hideTrials"]');
    f = await facts();
    check('B: Hide trials is a chip with aria-pressed and leaves the 18 cars that are not trial picks, the owned Emerus among them',
      (await js(`document.querySelector('[data-action="hideTrials"]').getAttribute('aria-pressed')`)) === 'true'
      && f.tiles.length === 18 && f.tiles.includes('v:emerus') && (await text('[data-action="hideTrials"] small')) === '14', [f.tiles.length, await text('[data-action="hideTrials"] small')]);
    await click('[data-action="hideTrials"]');
    for (const id of ['akane', 'avarus', 'zorrusso', 'dodo', 'riot']) await click('#nv-' + id);
    f = await facts();
    check('B: five picks fill the room: the bar reads 40 / 40 and says the phone list is full', (await num()) === '40/40'
      && (await text('#veh-bar .cat-room')) === FULL);
    const locked = await js(`[...document.querySelectorAll('[data-nv]')].filter(i => !i.checked).map(i => [i.dataset.nv, i.disabled, i.closest('[data-tile]').title])`);
    check('B: every other tile is locked, titled The phone list is full (40 of 40).', locked.length === 26 && locked.every(x => x[1] && x[2] === FULL), locked.filter(x => !x[1] || x[2] !== FULL));
    check('B: the trial note counts 3 trial picks', (await text('#veh-bar .cat-trial')) === '3 of your picks are trials. Try them on your own save first.');
    check('B: the tab and the panel line count the picks', (await text('#tab-vehicles small')) === '5 picked' && (await text('.cat-picked')) === 'Picked: 5 vehicles');
    const line = f.review.split('\n').find(l => l.startsWith('Vehicles to the phone list')) || '';
    check('B: the basket lists Vehicles to the phone list +5, trial picks marked', /\+5/.test(line) && (line.match(/\(trial\)/g) || []).length === 2 && line.includes('Declasse Akane'), line);
    check('B: the basket says the phone list after this: 40 / 40, and the Items after it', f.review.includes('Phone list after this · 35 on the list now 40 / 40')
      && f.review.includes(ITEMS('5,786', '5,791')), f.review);
    check('B: the basket summary counts 5 picks', (await text('#review-sum')) === 'Basket: 5 picks');
    check('B: the change list sends the phone pick', same(sendOf(f, 'phone').map(c => c.pick.sort()), [['akane', 'avarus', 'dodo', 'riot', 'zorrusso']]), f.send);
    const forced = await force('[data-nv]:disabled:not(:checked)');
    check('B: a change event on a locked tile adds nothing (the handler checks the room itself)', forced === 'sent' && (await num()) === '40/40'
      && (await text('#review-sum')) === 'Basket: 5 picks', [forced, await num()]);
    const ownForced = await js(`(() => { const e = document.getElementById('nv-emerus'); e.checked = false;
      e.dispatchEvent(new Event('change', { bubbles: true })); return document.getElementById('nv-emerus').checked; })()`);
    check('B: a change event on the owned car changes nothing', ownForced === true && (await text('#review-sum')) === 'Basket: 5 picks', ownForced);
    await click('#nv-riot');
    check('B: taking one out frees one place and unlocks the tiles', (await text('#veh-bar .cat-room')) === ROOM(1)
      && (await js(`[...document.querySelectorAll('[data-nv]')].filter(i => !i.checked && !i.disabled).length`)) === 27);

    // ---------------- B2. the phone object as the engine gives it: every why, 41 rows, 40 rows / 19 cars under both rules
    const sceneNames = Object.keys(data.vehicles.phoneScenes);
    check('B2: the mock has a phone scene for each why (items, full, no_street, pool_untested, layout, catalog, none), 41 rows, and 40 rows / 19 cars under both rules',
      ['items', 'full', 'no_street', 'pool_untested', 'layout', 'catalog', null].every(w => sceneNames.some(k => data.vehicles.phoneScenes[k].phone.why === w))
      && data.vehicles.phoneScenes.over41.phone.rows === 41 && data.vehicles.phoneScenes.memoryRows.phone.rule === 'rows'
      && data.vehicles.phoneScenes.memoryCars.phone.rule === 'cars' && same(Object.keys(SCENES).sort(), sceneNames.slice().sort()), sceneNames);
    for (const name of sceneNames) {
      const S = SCENES[name], P = data.vehicles.phoneScenes[name].phone;
      if (!S) continue;
      await open('?phone=' + name);
      const head = `B2 ${name}:`;
      f = await facts();
      common(f, head);
      check(`${head} the bar counts ${P.rule} (${S.used} / 40) and tells the room or the reason as it is`, (await num()) === `${S.used}/40`
        && (await text('#veh-bar .cat-room')) === S.room, [await num(), await text('#veh-bar .cat-room')]);
      check(`${head} rows without a vehicle are told only when they count (rule rows)`, (await text('#veh-bar .cat-rows')) === S.rows, await text('#veh-bar .cat-rows'));
      const now = S.items.toLocaleString('en-US');
      check(`${head} the Items line shows Lucia's Items now`, (await text('#veh-bar .cat-items')) === ITEMS(now, now), await text('#veh-bar .cat-items'));
      check(`${head} the Items warning (owner build: no ceiling) shows only when the next vehicle goes past the most seen`,
        (await text('#veh-bar .cat-warn')) === (S.warn || ''), await text('#veh-bar .cat-warn'));
      check(`${head} the untested pool placement is told${S.pool ? '' : ' only where it applies'}`, (await text('#veh-bar .cat-pool')) === (S.pool ? POOL : ''), await text('#veh-bar .cat-pool'));
      if (S.tiles === 0) { check(`${head} no list, no tiles`, f.tiles.length === 0, f.tiles.length); continue; }
      if (!S.can) {
        const lk = await js(`[...document.querySelectorAll('[data-nv]')].filter(i => !i.checked).map(i => [i.disabled, i.closest('[data-tile]').title])`);
        check(`${head} every tile is locked, titled with that reason`, lk.length === 31 && lk.every(x => x[0] && x[1] === S.room), lk.filter(x => !x[0] || x[1] !== S.room).slice(0, 3));
        continue;
      }
      let n = 0;
      while (n < 45 && await click('[data-nv]:not(:checked):not(:disabled)')) n++;
      f = await facts();
      const after = `${S.used + S.can} / 40`;
      check(`${head} exactly ${S.can} picks fit, and the bar then reads ${after} and says why no more`, n === S.can && (await num()) === after.replace(/\s/g, '')
        && (await text('#veh-bar .cat-room')) === S.end, [n, await num(), await text('#veh-bar .cat-room')]);
      check(`${head} the Review never passes what the room allows: Phone list after this ${after}`, f.review.includes(`Phone list after this · ${S.used} on the list now ${after}`)
        && !/Phone list after this · \d+ on the list now (4[1-9]|[5-9]\d) \/ 40/.test(f.review), f.review);
      check(`${head} '(40 of 40)' only when the list itself is full`, S.end === FULL ? S.used + S.can === 40 : !f.review.includes('40 of 40') && !(await text('#veh-bar')).includes('40 of 40'));
      check(`${head} the Items after the picks${S.warnEnd ? ', with the warning' : ''}`, (await text('#veh-bar .cat-items')) === ITEMS(now, (S.items + S.can).toLocaleString('en-US'))
        && (await text('#veh-bar .cat-warn')) === (S.warnEnd || ''), [await text('#veh-bar .cat-items'), await text('#veh-bar .cat-warn')]);
      const trialsWant = S.pool ? S.can : [...await js(`[...document.querySelectorAll('[data-nv]:checked:not(:disabled)')].map(i => i.dataset.nv)`)]
        .filter(id => { const c = data.vehicles.items.find(x => x.id === id); return c.trial && !c.owned; }).length;
      const note = await text('#veh-bar .cat-trial:not(.cat-pool)');
      check(`${head} the trial note counts ${S.pool ? 'every pick (untested placement)' : 'the trial cars picked'}`,
        note === (trialsWant ? `${trialsWant} of your picks are trials. Try them on your own save first.` : ''), [note, trialsWant]);
    }

    // ---------------- C. search (words ANDed over name, maker, id and class in every script; only the grid is repainted)
    await open();
    await click('[data-action="vehClass"][data-cls="super"]');
    await js(`window.__search = document.getElementById('veh-search'); document.getElementById('veh-search').focus(); true`);
    const found = async q => { await type('veh-search', q); return (await facts()).tiles.map(x => x.slice(2)); };
    check('C: GROTTI gives the three Grotti cars, in name order', same(await found('GROTTI'), ['carbonizzare', 'cheetah2', 'italirsx']));
    check('C: typing sets the class chip back to All', (await js(`document.querySelector('#veh-chips .car-chip.on').dataset.cls`)) === 'all');
    check('C: the search box is the same element after typing, and keeps the focus',
      (await js(`document.getElementById('veh-search') === window.__search && document.activeElement === window.__search`)) === true);
    check("C: '95 finds the three '95 cars (punctuation dropped)", same(await found("'95"), ['impaler5', 'cheetah2', 'trotter']));
    check('C: helicopter (the class) finds the police helicopter', same(await found('helicopter'), ['polmav']));
    check('C: two words are ANDed: declasse akane', same(await found('declasse akane'), ['akane']));
    check('C: a class label in the page\'s words: classics', same(await found('classics'), ['cheetah2', 'coquette2']));
    check('C: the matches count follows', (await text('#veh-matches')) === '2 of 32');
    for (const q of ['zzz', 'ヘリ', 'вертолет', '!!!', '・・', '  ¿?  ']) {
      const r = await found(q);
      check(`C: "${q}" matches nothing and says so (a query of other letters or of punctuation never matches everything)`, r.length === 0
        && (await text('#veh-grid')).includes('Nothing matches. Clear the search or pick another group.') && (await text('#veh-matches')) === '0 of 32', r.length);
    }
    await found('');
    for (const [lang, qs] of [['ru', ['вертолет', 'вертолёт', 'ВЕРТОЛЁТЫ', 'helicopter']], ['ja', ['ヘリ', 'ヘリコプター', 'helicopter']]]) {
      await open('?lang=' + lang);
      for (const q of qs) check(`C ${lang}: "${q}" finds the police helicopter by its class in that language`, same(await found(q), ['polmav']));
      check(`C ${lang}: the chips carry that language's class words`, (await text('[data-action="vehClass"][data-cls="helicopter"]')).startsWith(lang === 'ru' ? 'Вертолёты' : 'ヘリコプター'));
    }
    await open();

    // ---------------- D. a credit click: a toast, no request, the tile stays as it was
    const before = web.length, tick = await js(`document.getElementById('nv-akane').checked`);
    await click('.pic-credit[data-id="akane"]');
    let toasts = (await facts()).toasts;
    check('D: a credit click shows one toast naming the label, and asks for nothing', toasts.length === 1 && toasts[0].includes('via GTA Wiki') && web.length === before, toasts);
    check('D: a credit click does not tick or untick the tile', (await js(`document.getElementById('nv-akane').checked`)) === tick);
    await click('.pic-credit[data-id="akane"]');
    check('D: a second click within 1.5 s does nothing', (await facts()).toasts.length === 1);

    // ---------------- E. weapons: pictures, owned, not addable, trial kit, parts & finish, an owned gun's finishes
    await click('[data-action="unlockTab"][data-tab="weapons"]');
    f = await facts();
    common(f, 'E');
    const wb = f.boxes.filter(b => b.tile.startsWith('w:'));
    check('E: 6 weapon pictures, each labelled (c) GTABase.com; 3 without a picture', wb.filter(b => b.image).length === 6
      && wb.filter(b => b.image).every(b => b.credit === '(c) GTABase.com') && wb.filter(b => !b.image).length === 3, wb);
    const st = await js(`Object.fromEntries([...document.querySelectorAll('[data-gw]')].map(i => [i.dataset.gw, [i.checked, i.disabled, !!i.closest('[data-tile]').querySelector('.tag.trial')]]))`);
    check('E: Lucia owns the Schlamm DRX and the Machete: ticked and locked', same(st.pistol_tactical_default.slice(0, 2), [true, true]) && same(st.melee_machete_default.slice(0, 2), [true, true]));
    check('E: the melee Golf Club cannot be added (no gun row, no kit) and says so', st.melee_golfclub_default[1] === true && (await text('[data-tile="w:melee_golfclub_default"]')).includes('Not addable'));
    check('E: the SM-69 is a trial (Neon Tide\'s stock kit was not seen)', st.sniper_hunter_default[2] === true && Object.values(st).filter(x => x[2]).length === 1);
    for (const [w, h] of [[1500, 950], [1100, 800]]) {
      win.setContentSize(w, h); await pause(200);
      const r = await js(CREDITS_SEEN);
      check(`E: at ${w}x${h} all weapon credit labels show in full, as written, solid and legible`, r.n === 6 && !r.bad.length, r.bad);
    }
    win.setContentSize(1500, 950);
    await click('[data-action="gunKit"][data-id="autorifle_assault_default"]');
    f = await facts();
    common(f, 'E kit');
    check('E: Parts & finish opens the kit panel with the big picture and its credit', f.boxes.some(b => b.tile === 'kit' && b.image && b.credit === '(c) GTABase.com'));
    for (const [w, h, z] of [[1500, 950, 1], [1100, 800, 1.25], [820, 900, 1.5]]) {
      win.setContentSize(w, h); win.webContents.setZoomFactor(z); await pause(220);
      const r = await js(CREDITS_SEEN);
      check(`E kit: at ${w}x${h} and ${Math.round(z * 100)} %, the big picture's credit (#kit-panel) shows in full too`, r.kit === 1 && r.n === 7 && !r.bad.length, [r.kit, r.n, r.bad]);
    }
    win.webContents.setZoomFactor(1); win.setContentSize(1500, 950); await pause(150);
    check('E: the finish list is Stock finish and the 6 named finishes, each a trial', (await js(`[...document.querySelectorAll('.kit-opt')].map(l => l.textContent)`)).join('|')
      === "Stock finish|Pete's KZ-59Trial|Drug Mule KZ-59Trial|La Polilla Negra KZ-59Trial|Marabunta Grande KZ-59Trial|San4San KZ-59Trial|Nightmare KZ-59Trial");
    await js(`[...document.querySelectorAll('.kit-opt')].find(l => l.textContent.startsWith("Pete's")).querySelector('input').click(); true`);
    check('E: picking a finish ticks Add', (await js(`document.getElementById('gw-autorifle_assault_default').checked`)) === true);
    const slots = await js(`[...document.querySelectorAll('.kit-part')].map(p => p.querySelector('span').textContent)`);
    check('E: one list per part slot (Barrel, Handguard, Magazine, Muzzle, Grip, Sight, Stock, Accessory, Optic)', same(slots,
      ['Barrel', 'Handguard', 'Magazine', 'Muzzle', 'Grip', 'Sight', 'Stock', 'Accessory', 'Optic']), slots);
    const muzzle = await js(`[...document.querySelectorAll('.kit-part')].find(p => p.textContent.startsWith('Muzzle')).querySelector('select').id`);
    await pick(await js(`[...document.getElementById('${muzzle}').options].find(o => o.text === 'Suppressor').value`), '#' + muzzle);
    check('E: the tile tells the kit: Pete\'s KZ-59 · 1 part changed', (await text('[data-tile="w:autorifle_assault_default"] .pic-foot .tag')) === "Pete's KZ-59 · 1 part changed");
    const barrel = await js(`[...document.querySelectorAll('.kit-part')].find(p => p.textContent.startsWith('Barrel')).querySelector('select').id`);
    await pick(await js(`[...document.getElementById('${barrel}').options].find(o => o.text.startsWith('Regular 4')).value`), '#' + barrel);
    check('E: a part not seen in a game-written save shows Trial', (await js(`!!document.getElementById('${barrel}').closest('.kit-part').querySelector('.tag.trial')`)) === true);
    await click('#kit-wear');
    f = await facts();
    check('E: the basket lists the new weapon with its finish (worn) and parts, marked trial', f.review.includes("Weapons for Lucia · Kozlov KZ-59 (Pete's KZ-59 (worn), 2 parts) (trial) +1"), f.review);
    const kitSend = sendOf(f, 'gunkit', 0)[0];
    check('E: the change list sends it as a gunkit pick with its parts, finish and wear', kitSend && kitSend.pick.length === 1 && kitSend.pick[0].w === 'autorifle_assault_default'
      && kitSend.pick[0].parts.length === 2 && kitSend.pick[0].finish && kitSend.pick[0].wear === true, f.send);
    await click('[data-action="kitReset"]');
    check('E: Back to stock clears finish and parts, the weapon stays picked', (await js(`document.getElementById('gw-autorifle_assault_default').checked`)) === true
      && !(await text('[data-tile="w:autorifle_assault_default"] .pic-foot .tag')));
    check('E: a plain Add on a gun with today\'s gun row is sent as that row', same(sendOf(await facts(), 'gun').map(c => c.key), ['gun:0:13']), (await facts()).send);
    await click('[data-action="gunKit"][data-id="pistol_tactical_default"]');
    check('E: an owned gun whose kit is not laid out as the game writes it (kitOk false) shows the line and no choices',
      (await text('#kit-panel')).includes('This weapon’s parts are not laid out the way the game writes them, so it cannot be changed.')
      && (await js(`document.querySelectorAll('#kit-panel input, #kit-panel select').length`)) === 0);
    await click('[data-action="kitDone"]');
    // Jason has the KZ-59: finishes only; one in use, one owned; a new finish is no new weapon
    await click('[data-action="gunClear"]');
    await click('[data-action="gunWho"][data-who="1"]');
    await click('[data-action="gunKit"][data-id="autorifle_assault_default"]');
    check('E: on a weapon the character owns (Jason\'s KZ-59) the panel offers the finish only', (await js(`document.querySelectorAll('#kit-panel select').length`)) === 0
      && (await text('#kit-panel')).includes('parts for it will come later'));
    const fins = await js(`[...document.querySelectorAll('.kit-opt')].map(l => [l.querySelector('span').textContent, l.querySelector('input').disabled, (l.querySelector('.tag') || {}).textContent || ''])`);
    check('E: the finish Jason uses is marked In use and cannot be picked; the one he has is marked Owned', same(fins[2], ['Drug Mule KZ-59', true, 'In use'])
      && same(fins[4], ['Marabunta Grande KZ-59', false, 'Owned']) && same(fins[1], ["Pete's KZ-59", false, 'Trial']), fins);
    await js(`[...document.querySelectorAll('.kit-opt')].find(l => l.textContent.startsWith("Pete's")).querySelector('input').click(); true`);
    f = await facts();
    check('E: a finish for an owned weapon is listed as Parts & finishes, never as a weapon to add', f.review.includes("Parts & finishes for Jason · Kozlov KZ-59: Pete's KZ-59 (trial) +1")
      && !f.review.includes('Weapons for Jason'), f.review);
    check('E: the panel line counts it as a finish and the tab as a pick', (await text('.cat-picked')) === 'Picked: 1 finish' && (await text('#tab-weapons small')) === '1 picked',
      [await text('.cat-picked'), await text('#tab-weapons small')]);
    await js(`[...document.querySelectorAll('.kit-opt')].find(l => l.textContent.startsWith('Marabunta')).querySelector('input').click(); true`);
    check('E: picking a finish Jason has can only put it to use: Use this finish is ticked and locked',
      (await js(`(() => { const w = document.getElementById('kit-wear'); return !!w && w.checked && w.disabled; })()`)) === true
      && (await facts()).review.includes('Kozlov KZ-59: Marabunta Grande KZ-59 (worn)'));
    await js(`document.querySelector('.kit-opt input[data-finish=""]').click(); true`);
    f = await facts();
    check('E: picking Stock again empties the pick: no phantom +1 is left in the basket', f.review === 'Nothing picked yet.' && (await text('#tab-weapons small')) === '9'
      && !(f.send || []).length, [f.review, await text('#tab-weapons small')]);
    const worn = await force('.kit-opt input:disabled');
    check('E: a change event on the finish in use adds nothing', worn === 'sent' && (await facts()).review === 'Nothing picked yet.', worn);
    await click('[data-action="kitDone"]');
    const bat = await force('#gw-melee_bat_default');
    check('E: a change event on a weapon Jason owns adds nothing', bat === 'sent' && (await facts()).review === 'Nothing picked yet.', bat);
    await click('[data-action="gunWho"][data-who="0"]');
    const golf = await force('#gw-melee_golfclub_default');
    check('E: a change event on a weapon that cannot be added adds nothing', golf === 'sent' && (await facts()).review.split('\n').every(l => !l.includes('Golf Club')), golf);

    // ---------------- F. outfits: saved outfits within the free slots, wearing; clothing rows by wardrobe index
    await click('[data-action="unlockTab"][data-tab="outfits"]');
    common(await facts(), 'F');
    const pres = await js(`[...document.querySelectorAll('[data-preset]')].map(i => [Number(i.dataset.preset), i.disabled, i.checked, (i.closest('.preset-pick').querySelector('.tag') || {}).textContent])`);
    check('F: Lucia\'s 27 saved outfits: 3 body sets locked and tagged Body set, Beach (in her outfits already) Owned and locked, the others Trial', pres.length === 27
      && pres.filter(p => p[3] === 'Body set').length === 3 && pres.filter(p => p[3] === 'Body set').every(p => p[1])
      && same(pres.filter(p => p[3] === 'Owned').map(p => [p[0], p[1], p[2]]), [[6, true, true]]) && pres.filter(p => p[3] === 'Trial').every(p => !p[1])
      && pres.filter(p => p[3] === 'Trial').length === 23, pres.filter(p => p[3] !== 'Trial'));
    // a change event on the outfit Lucia has already (Beach), while there is room: the handler refuses it itself
    const haveSent = await js(`(() => { const e = document.getElementById('op-6'); if (!e || !e.disabled) return 'not locked';
      e.checked = true; e.dispatchEvent(new Event('change', { bubbles: true })); return 'sent'; })()`);
    f = await facts();
    check('F: a change event on the saved outfit Lucia already has adds nothing, even with free slots', haveSent === 'sent'
      && (await text('#outfit-bar .cat-num')).replace(/\s/g, '') === '0/3' && !sendOf(f, 'preset', 0).length, [haveSent, f.send]);
    for (const i of pres.filter(p => !p[1]).slice(0, 3).map(p => p[0])) await click('#op-' + i);
    check('F: three picks take the 3 free slots; the rest lock', (await js(`[...document.querySelectorAll('[data-preset]')].filter(i => !i.checked && !i.disabled).length`)) === 0
      && (await text('#outfit-bar .cat-room')) === 'Every free saved-outfit slot is taken.');
    // a change event on an outfit locked only because the slots are taken (a Trial one, not a body set, not owned)
    const preForced = await js(`(() => { const e = [...document.querySelectorAll('[data-preset]')].find(i => i.disabled && !i.checked
      && i.closest('.preset-pick').querySelector('.tag.trial')); if (!e) return 'missing'; e.checked = true;
      e.dispatchEvent(new Event('change', { bubbles: true })); return 'sent'; })()`);
    check('F: a change event on a saved outfit locked by the full slots adds nothing (the handler checks the free slots itself)', preForced === 'sent'
      && (await js(`document.querySelectorAll('[data-preset]:checked:not(:disabled)').length`)) === 3 && sendOf(await facts(), 'preset', 0)[0]?.pick.length === 3, preForced);
    const first = pres.filter(p => !p[1])[0][0];
    await click(`#ow-0-${first}`);
    f = await facts();
    check('F: Wear it when the save loads marks one picked outfit (worn) and is sent as wear', /Saved outfits for Lucia · [^\n]*\(worn\)/.test(f.review)
      && sendOf(f, 'preset', 0)[0]?.wear === first, [f.review, f.send]);
    check('F: Lucia wears her main outfit: no Wear the main outfit again', (await js(`!document.querySelector('[data-wearmain]')`)) === true);
    await click('[data-action="outWho"][data-who="1"]');
    await click('#owm-1');
    f = await facts();
    check('F: Jason wears an outfit an editor put in: Wear the main outfit again is offered and sent as outfitwear 1 -> 0',
      f.review.includes('Main outfit back on for Jason') && same(sendOf(f, 'outfitwear', 1), [{ src: 'outfitwear', inv: 1, idx: 0, value: 1, newValue: 0 }]), f.send);
    await click('[data-action="outWho"][data-who="0"]');
    await click('[data-action="outWay"][data-way="clothing"]');
    const lrows = data.clothing.rows.filter(r => r.who === 0).length;
    check(`F: clothing for Lucia: 30 of ${lrows} rows, then Show more (${lrows - 30} left)`, (await js(`document.querySelectorAll('.type-row').length`)) === 30
      && (await text('[data-action="wardMore"]')) === `Show more (${lrows - 30} left)`);
    await type('ward-search', 'sneakers');
    check('F: sneakers gives one row', (await js(`document.querySelectorAll('.type-row').length`)) === 1 && (await text('.type-name')).startsWith('Sneakers'));
    const sneakers = data.clothing.rows.find(r => r.who === 0 && r.name === 'Sneakers'), free = sneakers.pieces.filter(p => !p[5]).length;
    await click('[data-action="wardRowAdd"]');
    f = await facts();
    check(`F: Add all puts the row's ${free} unowned pieces in the basket`, f.review.includes('Clothing for Lucia · Sneakers ×' + free) && f.review.includes('+' + free + ' pieces'), f.review);
    await click('[data-action="wardRowOpen"]');
    const boxes = await js(`[...document.querySelectorAll('[data-ward]')].map(i => [i.dataset.ward, i.disabled, i.checked])`);
    check('F: Show pieces lists every piece, the owned ones ticked and locked', boxes.length === 188 && boxes.filter(b => b[1]).every(b => b[2]));
    // the key of every piece is its wardrobe_list index: below first[0] it is unlocks.json wardrobe['0'][i], the very item
    const keyed = boxes.map(b => b[0].split(':').map(Number));
    const byI = new Map(sneakers.pieces.map(p => [p[0], p]));
    const bad = keyed.filter(([w, i]) => w !== 0 || !byI.has(i) || (i < data.clothing.first[0] ? ((WARD['0'][i][0] >>> 0).toString(16).padStart(8, '0') !== byI.get(i)[1]) : false));
    check('F: each piece box is keyed by its wardrobe index, which holds that piece\'s item in unlocks.json wardrobe (what money._add_wardrobe takes)',
      bad.length === 0 && keyed.every(([, i]) => i < data.clothing.first[0]), bad.slice(0, 5));
    f = await facts();
    const ward = sendOf(f, 'wardrobe', 0)[0];
    check('F: the change list sends exactly those indexes as the wardrobe pick', ward && same(ward.pick, sneakers.pieces.filter(p => !p[5]).map(p => p[0]).sort((a, b) => a - b))
      && !sendOf(f, 'garment', 0).length, f.send);
    const ownBox = await force('[data-ward]:disabled');
    check('F: a change event on an owned piece adds nothing', ownBox === 'sent' && (await facts()).review.includes('+' + free + ' pieces'), ownBox);
    // a garment only Neon Tide has (from first[0] on) is a trial piece and goes as the 'garment' pick
    const extraRow = data.clothing.rows.find(r => r.who === 0 && r.name && r.pieces.some(p => p[6] && !p[5]));
    const extra = extraRow.pieces.find(p => p[6] && !p[5]);
    await type('ward-search', extraRow.name);
    const ri = await js(`[...document.querySelectorAll('.type-row')].findIndex(r => r.querySelector('.type-name').firstChild.textContent === ${JSON.stringify(extraRow.name)})`);
    await js(`document.querySelectorAll('.type-row')[${ri}].querySelector('[data-action="wardRowOpen"]').click(); true`);
    const tagged = await js(`(() => { const i = document.querySelector('[data-ward="0:${extra[0]}"]'); return !!i && !!i.closest('.piece').querySelector('.tag.trial'); })()`);
    await click(`[data-ward="0:${extra[0]}"]`);
    f = await facts();
    check('F: a piece no game-written save holds shows Trial, counts as a trial pick and is sent as the garment pick (index >= first)', tagged
      && extra[0] >= data.clothing.first[0] && same(sendOf(f, 'garment', 0).map(c => c.pick), [[extra[0]]]) && /Clothing for Lucia · [^\n]*\(trial\) ×1/.test(f.review), [tagged, f.send]);
    await type('ward-search', 'unnamed tops');
    const unnamed = await js(`(() => { const r = [...document.querySelectorAll('.type-row')].find(x => x.querySelector('.type-name').firstChild.textContent === 'Unnamed pieces');
      if (!r) return null; r.querySelector('[data-action="wardRowOpen"]').click(); return true; })()`);
    const code = await js(`(() => { const r = [...document.querySelectorAll('.type-row')].find(x => x.querySelector('.type-name').firstChild.textContent === 'Unnamed pieces');
      return r ? r.querySelector('.piece span').textContent : ''; })()`);
    check('F: pieces without a name form one Unnamed pieces row per group, each piece shown by its code', unnamed === true && /^Code [0-9A-F]{8}$/.test(code), code);

    // ---------------- G. Undo all, with picks for both characters (Jason's weapon kit, saved outfit and clothes too)
    await click('[data-action="unlockTab"][data-tab="vehicles"]');
    await click('#nv-akane');
    await click('[data-action="unlockTab"][data-tab="weapons"]');
    await click('[data-action="gunWho"][data-who="1"]');
    await click('[data-action="gunKit"][data-id="autorifle_carbine_default"]');
    await js(`[...document.querySelectorAll('.kit-opt input')][1].click(); true`);
    await click('[data-action="gunKit"][data-id="autorifle_assault_default"]');
    await js(`[...document.querySelectorAll('.kit-opt input')][1].click(); true`);
    await click('[data-action="unlockTab"][data-tab="outfits"]');
    await click('[data-action="outWho"][data-who="1"]');
    await click('[data-action="outWay"][data-way="presets"]');
    await click('[data-preset]:not(:disabled)');
    await click('[data-action="outWay"][data-way="clothing"]');
    await click('[data-action="wardRowAdd"]');
    f = await facts();
    const both = ['phone', 'gunkit', 'preset', 'outfitwear', 'wardrobe', 'garment'].map(s => [s, [0, 1].filter(w => (f.send || []).some(c => c.src === s && (s === 'phone' || c.inv === w)))]);
    check('G: before Undo all the basket holds picks of both characters: Jason\'s weapon kit and finish, saved outfit, main outfit and clothes',
      sendOf(f, 'gunkit', 1)[0]?.pick.length === 2 && sendOf(f, 'preset', 1).length === 1 && sendOf(f, 'outfitwear', 1).length === 1
      && sendOf(f, 'wardrobe', 1).length === 1 && sendOf(f, 'wardrobe', 0).length === 1 && sendOf(f, 'preset', 0).length === 1, both);
    await click('[data-action="resetAll"]');
    f = await facts();
    check('G: Undo all empties every basket of both characters', f.review.trim() === 'Nothing picked yet.' && (await text('#review-sum')) === 'Basket: nothing picked yet'
      && same(f.send, []) && (await text('#tab-vehicles small')) === '32' && (await text('#tab-weapons small')) === '9' && !(await text('#tab-outfits small')).includes('picked'), [f.review, f.send]);
    check('G: and Jason\'s clothing switch shows no pick left', (await text('[data-action="outWho"][data-who="1"] small')) === `${data.clothing.rows.filter(r => r.who === 1).reduce((a, r) => a + r.pieces.filter(p => p[5]).length, 0).toLocaleString('en-US')}/${data.clothing.rows.filter(r => r.who === 1).reduce((a, r) => a + r.pieces.length, 0).toLocaleString('en-US')}`);

    // ---------------- H. every prototype view renders cleanly, with every credit shown in full
    for (const s of ['vehicles', 'search', 'basket', 'kit', 'outfits', 'clothing']) {
      await open('?state=' + s);
      common(await facts(), 'H ' + s);
      await js(`document.getElementById('review').open = false; true`);    // the Review drawer lies over the page while it is open
      await pause(100);
      const r = await js(CREDITS_SEEN);
      check(`H ${s}: every credit label in the open pane shows in full, as written, solid and legible${s === 'kit' ? ' (the kit panel\'s too)' : ''}`,
        !r.bad.length && (s !== 'kit' || r.kit === 1) && (['outfits', 'clothing'].includes(s) ? r.n === 0 : r.n > 0), [r.n, r.kit, r.bad]);
    }
    await open('?state=basket');
    check('H basket: the drawer is open on the summary with 5 vehicles at 40 / 40 and 7 trials', (await js(`document.getElementById('review').open`)) === true
      && (await text('#review-list')).includes('7 of your picks are trials') && (await text('#review-list')).includes('40 / 40'));
    // loading and failed lists (the plan's catLoading / catFailed / catRetry, scene catalog_error)
    await open('?list=failed');
    check('H list failed: the Vehicles list could not be read: the text and Try again, no tiles', (await text('#pane-vehicles')).includes('The list could not be read.')
      && (await js(`document.querySelectorAll('#pane-vehicles [data-tile]').length`)) === 0);
    await click('[data-action="listRetry"]');
    check('H list failed: Try again reads it (mock: at once)', (await js(`document.querySelectorAll('#pane-vehicles [data-tile]').length`)) === 32);
    await open('?list=loading&tab=weapons');
    check('H list loading: Reading the list… while the Weapons list is read', (await text('#pane-weapons')).includes('Reading the list…') && (await js(`document.querySelectorAll('#pane-weapons [data-tile]').length`)) === 0);
    await open('?list=failed&tab=outfits&way=clothing');
    check('H list failed: the clothing list could not be read', (await text('#pane-outfits')).includes('The list could not be read.'));

    // ---------------- I. names that are markup show as text everywhere (tile, aria-label, kit, saved outfit, clothing, Review)
    await open('?state=escape');
    f = await facts();
    const bad2 = '<b id="xss-b">\'&amp;"</b><svg onload="window.__xss=1">';
    const esc1 = await js(`({ el: !!document.getElementById('xss-b'), run: window.__xss === 1, onload: document.querySelectorAll('[onload]').length,
      tile: document.querySelector('[data-tile="v:akane"] .pic-name').textContent, aria: document.getElementById('nv-akane').getAttribute('aria-label'),
      kit: (document.querySelector('#kit-panel h3') || {}).textContent || '' })`);
    check('I: a hostile name makes no element and runs nothing', !esc1.el && !esc1.run && esc1.onload === 0, esc1);
    check('I: the name shows as written in the tile, its label and the Review', esc1.tile.startsWith(bad2) && esc1.aria === 'Add to the phone list: ' + bad2 + ' Declasse Akane'
      && f.review.includes(bad2 + ' Declasse Akane'), [esc1.tile, esc1.aria]);
    await click('[data-action="unlockTab"][data-tab="weapons"]');
    check('I: the weapon\'s name shows as written in the kit panel', (await text('#kit-panel h3')).startsWith(bad2) && !(await js(`!!document.getElementById('xss-b')`)));
    await click('[data-action="unlockTab"][data-tab="outfits"]');
    check('I: the saved outfit\'s name shows as written', (await js(`[...document.querySelectorAll('.preset-pick .gun-name')].some(e => e.textContent.startsWith(${JSON.stringify(bad2)}))`))
      && !(await js(`!!document.getElementById('xss-b')`)));
    await click('[data-action="outWay"][data-way="clothing"]');
    await type('ward-search', 'sneakers');
    check('I: the clothing row\'s name shows as written, and nothing ran', (await text('.type-name')).startsWith(bad2) && !(await js(`!!document.getElementById('xss-b') || window.__xss === 1`)));
    common(await facts(), 'I');
  } catch (e) {
    check('the checks ran to the end', false, String(e && e.stack || e));
  }
  check('Z: no web request of any kind (http, https, ws)', web.length === 0, web);
  check('Z: every file the page loads is inside ui-040', files.length > 0 && files.every(u => decodeURIComponent(url.fileURLToPath(u)).replace(/\\/g, '/').toLowerCase().startsWith(ROOT + '/')),
    files.filter(u => !decodeURIComponent(url.fileURLToPath(u)).replace(/\\/g, '/').toLowerCase().startsWith(ROOT + '/')));
  check('Z: no file failed to load', failed.length === 0, failed);
  check('Z: no console error', errors.length === 0, errors);
  process.stdout.write('RESULTS ' + JSON.stringify({ results, files: files.length, warnings }) + '\n');
  app.exit(0);
});
