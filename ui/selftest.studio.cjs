// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-22 Character Studio (ui/studio.js, its hooks in ui/app.js): its own checks. ui/selftest.cjs calls them with
// its harness: const characterStudioChecks = () => require('./selftest.studio.cjs')({createHarness, check, Element, STUDIO_JS});
// What is checked: the words (ten languages, the same {marks}, translated) and the files' order; the menu (one entry, the Wardrobe row
// hidden but in the page); every function of the five old pages reachable in the studio (the table of the report); every old way in
// (the hidden menu buttons, Hair and Tattoos, outfitsGo, Review's categories) lands in the studio at the right place; both characters
// follow one switch; the one search (words: the Look builder's search and "also in"; a code: put on with Enter); Old pages and back;
// the doors to Body sliders and Character Swap and back; no word is missing in ten languages; the demo asks nothing; the layout rules
// for 1720, 1280, 1024 and 760 px are in its styles (the real widths are looked at in a browser, see the report)
const fs = require('fs'), path = require('path');
module.exports = async function characterStudioChecks({createHarness, check, Element, STUDIO_JS}) {
  const here = __dirname, flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', {spelled} = require('./selftest.smooth.cjs'), read = f => { const s = fs.readFileSync(path.join(here, f), 'utf8'); return f.endsWith('.css') ? spelled(s) : s; };      // (2026-12-27: a style sheet with the marks of ui/has.js as the conditions they stand for)
  // the studio is loaded here only: the page's other checks run on the old pages (the link "Old pages"), which are the very pages the studio holds
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js'];
  const SAME = new Set(['es:csG_extras', 'pt-BR:csG_extras', 'fr:csG_extras', 'de:csG_extras', 'de:csG_start', 'de:csC_outfits', 'de:csP_gangs', 'fr:csP_gangs', 'fr:csP_police']);   // the same word in that language
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];

  // ---- 1. words and files
  { const h = createHarness(true, new Map(), false, '', false, [], CS), U = h.sandbox.UI_COPY, keys = Object.keys(U.en).filter(k=>/^cs[A-Z]/.test(k)), marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
    const bad = LANGS.flatMap(l=>keys.filter(k=>typeof U[l][k] !== 'string' || !U[l][k].trim() || marks(U[l][k]) !== marks(U.en[k]) || (l !== 'en' && U[l][k] === U.en[k] && !SAME.has(l + ':' + k))).map(k=>l + ':' + k));
    const html = read('index.html'), at = f => html.indexOf(`<script defer src="${f}"></script>`), js = read('studio.js'), css = read('studio.css');
    check(keys.length >= 60 && !bad.length, 'Studio: its ' + keys.length + ' words in all ten languages, the same {marks}, translated: ' + bad.join(' '));
    check(html.includes('<link rel="stylesheet" href="studio.css">') && at('look-builder.js') < at('studio.locales.js') && at('studio.locales.js') < at('studio.js') && at('studio.js') < at('app.js'),
      'Studio: index.html links its styles and loads its words, then the page, after the Look builder and before app.js');
    check(!/\bfetch\(|https?:\/\/|<img\b/i.test(js.replace(/\/\/[^\n]*/g, '')) && !/http|@import|url\(/i.test(css) && !/xeno|nothgm|whiteshark|loomirr|save garage|lottews/i.test(js + css + read('studio.locales.js')),
      'Studio: asks no other host, no <img>, no maker’s name');
    check(/@container sto \(max-width:1100px\)/.test(css) && /@container sto \(max-width:760px\)/.test(css) && /prefers-reduced-motion/.test(css) && /forced-colors/.test(css),
      'Studio: its layout for wide (1720, 1280: three columns), 1100 px and less (1024: the categories in a row) and 760 px (one column); calm motion and forced colours');
    // 2026-12-23 FRAME, the first-time users' faults (the real sizes: FRAME's measure of every button by elementFromPoint, see its report)
    const lwc = read('look-wear.css'), cs = css.replace(/\/\*[\s\S]*?\*\//g, '');
    check(/\.sto-figcol \.lkb-build\{grid-area:build;[^}]*\}/.test(cs) && /"fig cats build"/.test(cs) && /"fig build"/.test(cs) && /\.sto-figcol \.lkb-foot\{position:static\}/.test(cs)
      && /@media \(min-height:720px\)\{@container sto \(min-width:801px\)\{[^]*?\.sto-figcol \.lkb-build\{grid-area:fig;[^}]*position:sticky;top:calc\(var\(--sto-top\) \+ var\(--sto-fig\) \+ 12px\)[^}]*max-height:var\(--sto-look\)[^}]*overflow-y:auto/.test(cs)
      && /\.sto-figcol \.lkb-stagebox\{margin-bottom:calc\(var\(--sto-look\) \+ 24px\)\}/.test(cs) && /--sto-room:calc\(100vh - var\(--sto-top\) - 84px\)/.test(cs) && /max-height:var\(--sto-room\)/.test(cs),
      'Studio (#18): Your look never lies under the sticky figure: a tall window has figure and list in its height (the list scrolls in itself), a lower one puts it under the cards; nothing under the page bar');
    // 2026-12-23 SIZES (the owner: "make the hair icons a bit smaller ... we need more space for the dummy")
    check((cs.match(/--sto-card:112px/g) || []).length === 1 && /\.sto \.lkb-grid,\.sto-page \.bx-grid\{grid-template-columns:repeat\(var\(--sto-n\),minmax\(0,1fr\)\)/.test(cs) && !/\.bx-grid\{[^}]*--bx-w/.test(cs) && /\.sto-work\{container:[^}]*grid-template-columns:minmax\(500px,1fr\) 168px var\(--sto-shelf\)/.test(cs),
      'Studio (SIZES): one card size for every shelf and every page in it, set in one place; the shelf as wide as its cards, the figure gets the rest');
    check(/:is\(\.lkb-art,\.lkb-rart,\.lkg-pic\) \.bb-alike\{[^}]*width:100%;height:100%/.test(read('look-builder.css')) && /\.lkb-art \.bb-alike::after\{content:'≈'/.test(read('look-builder.css')) && /\.sto \.lkb-cam-lock>span\{display:none\}/.test(cs),
      'Studio (SIZES): the look-alike of a hair style as big as any picture, with its mark; the camera row has room for Lock view (its lock alone where it is narrow)');
    check(/\.sto-figcol \.lkb-foot \.lkb-apply,\.sto-figcol \.lkb-foot \.lkb-next\{display:none\}/.test(cs), 'Studio: Review changes once (the bar), not again under Your look');
    check(/@container lkbstage \(max-width:520px\) and \(min-height:800px\)/.test(cs) && /:has\(\.lkg>\.lkg-box:nth-child\(12\)\)\{--rows:12/.test(cs) && /@container lkbstage \(max-width:430px\)\{\.lkg-card\{/.test(lwc) && !/@container lkbstage \(max-width:620px\)\{[^}]*\.lkg-card\{width/.test(lwc)
      && /CAM_OF = \{hat:'face'/.test(js) && /LB\(\)\?\.action\('lkbCam'/.test(js),
      'Studio (#17, LIVE F11): one box column only where all rows fit; a box card opens beside the boxes (over them only on a phone) and the camera turns to that part');
    check(!/data-more="1"\]\) \.sto-figcol \.lkb-bar\{display:none\}/.test(cs) && /\.sto-figcol \.lkb-bar\{grid-area:tools;/.test(cs), 'Studio (LOOKBUILDER-6): the tool row is not folded into More');
    check(/@container sto \(max-width:1100px\)\{\s*\.sto-work\{grid-template-columns:118px [^}]*grid-template-areas:[^}]*\"cats fig khead\"[^]*?\.sto-cats\{[^}]*overflow-y:auto/.test(cs) && /@container sto \(max-width:800px\)\{[^]*?\.sto-cats\{position:static;flex-direction:row;flex-wrap:nowrap;[^}]*overflow-x:auto;[^}]*mask-image/.test(cs) && /\.sto\{[^}]*--sto-fig:clamp\(400px,calc\(100vh - 350px\),880px\)/.test(cs) && /--sto-fig:clamp\(370px,calc\(100vh - 281px\),880px\)/.test(cs) && /\.sto-cats\{[^}]*mask-image:linear-gradient\(180deg/.test(cs) && /\.sto-page \.oz-what>span\{[^}]*white-space:nowrap;text-overflow:ellipsis/.test(cs) && /function wardNow\(h\)/.test(js) && /\.prep-cover\.idle \.prep-say\{top:50%/.test(read('prep-check.css')) && /\.sto-page \.cl \.bx-cat\{flex:0 0 auto\}/.test(cs)
      && /addEventListener\('wheel'/.test(js) && /closest\?\.\('#sto-cats, #sto-app \.lkb-bar, #sto-khead \.sto-kinds'\)/.test(js),
      'Studio (#16, the lead\'s walk): 801-1100 px three columns (the categories a narrow column, the figure as high as the window leaves), 760-800 and a phone one line of categories with a fade that the wheel moves; the Clothes shop keeps its group words');
    check(/\.sto \.sto-apply\{flex:1 1 100%;/.test(cs) && /\.lkb-stage canvas\{touch-action:pan-y\}/.test(cs) && /STUDIO_CATS = new Set\(\['lookbuilder'/.test(js) && /function toView\(/.test(js),
      'Studio (#31): on a phone Review changes has its own line, a finger on the figure scrolls the page, the studio comes into view when its tab opens');
    check(/@media \(pointer:coarse\)\{[^]*?\.sto \.lkg-x,\.sto \.lkg-plus\{[^}]*width:24px;height:24px[^]*?\.sto \.lkg-x::before\{inset:-6px[^]*?\.sto \.lkb-sw\{width:28px;height:28px\}/.test(cs) && !/\.lkg-x\{display:none\}/.test(cs), 'Studio (#32): finger-sized buttons on touch screens, the x of a box too (the owner, 2026-12-23: every worn box has its x)');
    check(/Promise\.resolve\(h\.paste\(q\)\)\.then\(r=>\{ if \(r === null/.test(js) && /return XT\?\.paste\(text, \{\}\); \}/.test(read('app.js')), 'Studio (#37): a code nothing could be read from stays in the search bar (it empties after a good read)');
    check(/\.sto-figcol \.lkb-bar \.lkb-lookno input\{field-sizing:content;width:auto;min-width:9ch/.test(cs) && !/\.lkb-lookno input\{[^}]*width:\d+px/.test(cs), 'Studio: the look number field shows its whole word at every width');
    check(/\.lkb-say \.lkb-msg,\.lkb-say \.lkb-msg:is\(\.ok,\.bad\)\{padding:0;background:none;box-shadow:none\}/.test(read('look-builder.css')), 'Studio (USERTEST2 F3): a line on the figure has one frame, its words never touch a second one');
    check(/st\.msg = \{n:st\.n, kind:'ok', text:h\.t\('csCleared'\)\}/.test(js) && /setAttribute\('title', h\.t\('csClearTip'\)\)/.test(js), 'Studio (USERTEST2 F4): Clear says on its tip and after the press that the save\'s own clothes stay on');
    check(/\.sto-page \.oz \.bx-top\{flex-wrap:nowrap\}/.test(cs) && /\.sto-page \.oz-head\{flex-wrap:nowrap;/.test(cs) && /class="bx-head oz-head"\$\{sub \? ` title=/.test(read('outfits.js')), 'Studio (round 6): the Outfits search row and a group header in one line each (the header\'s sentence as its title)');
    check(/\.sto \.lkb-say \.lkb-msg,\.sto \.lkb-lines>p\{display:-webkit-box;-webkit-line-clamp:2;/.test(cs) && /\.sto \.lkb-lines\{bottom:calc\(var\(--vh,36px\) \+ 18px\)\}/.test(cs) && /\.lkb-figfoot\{position:sticky;bottom:var\(--nl-low,78px\);[^}]*height:0;/.test(read('look-builder.css')) && /<div class="lkb-figfoot">\$\{words\}\$\{none \? '' : `<div class="lkb-views"/.test(read('look-builder.js')) && /setProperty\('--vh', vh \+ 'px'\)/.test(read('look-builder.js')) && /low !== S\.lowSet\) \{ S\.lowSet = low; measures\(\); \}/.test(js) && /\.lkb-figfoot,\.nlf-figtop\{--nl-low:\$\{S\.lowSet\}px\}/.test(js) && /@property --nl-low\{syntax:"<length>";inherits:false;initial-value:78px\}/.test(read('npc-editor.css')),
      'Studio (round 6; 2026-12-24): the lines on the figure stand low, just over the view row (its own height), two lines at most (whole on pointing or focus); the row and the lines stand in a sticky foot over the page\'s bottom bar');
    { const st = read('styles.css'); check(/@media \(max-width:560px\)\{[^]*?\.action-bar>details\.review\{flex:1 1 0;min-width:0\}[^]*?\[data-action="resetAll"\]\{display:none\}[^]*?:has\(\.review\[open\]\)[^]*?\.action-bar>\.picks-warn-line\{display:none\}/.test(st) && /class="banner warn picks-warn" id="picks-warn" role="alert" tabindex="0"/.test(read('app.js')), 'Studio (round 6, F2): the phone\'s bottom bar is one low line, Undo all in the open Review, the prepared warning once and folded'); }
    check(/const says = \(h, c, ks\)/.test(js) && /title="\$\{e\(says\(h, c, by\.get\(c\)\)\)\}"/.test(js), 'Studio (#27, #40): a category says only what is in it (its kinds)'); }

  // ---- 2. the menu and the frame
  const g = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]), Q = s=>g.root.querySelector(s), QA = s=>g.root.querySelectorAll(s), U = g.sandbox.UI_COPY;
  const force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
  const app = () => Q('#sto-app'), cat = () => app()?.attrs['data-cat'] || '', mode = () => app()?.attrs['data-mode'] || '';
  g.language('en'); g.scenario('edit'); await settle();
  const looks = QA('#mn-sub-looks .mn-stab').map(b=>b.id);
  check(looks.includes('cat-lookbuilder') && deep(Q('#cat-lookbuilder')).includes(U.en.csName) && Q('#cat-lookbuilder .trial-chip') && Q('#mn-wardrobe')?.attrs.hidden !== undefined
    && ['cat-outfits-make', 'cat-clothing', 'cat-outfits', 'cat-npcclothes'].every(id=>Q('#' + id)) && Q('#mn-sub-wardrobe').attrs.hidden !== undefined,
    'Studio: ONE menu entry “Character Studio” (Trial) in Looks; the Wardrobe row is in the page but hidden', looks.join());
  // 2026-12-23 (the owner: "let's remove the characters swipe ... put character studio at the beginning and then body slider next ... AI detection, maybe you can leave it")
  check(looks.filter(id=>id !== 'cat-aidetect').join() === 'cat-lookbuilder,cat-bodyed' && (!looks.includes('cat-aidetect') || looks.at(-1) === 'cat-aidetect') && !Q('#cat-characters') && deep(Q('#mn-looks')).includes('Custom Build'), 'Studio: under Custom Build: Character Studio first, then Body sliders, then AI Detection; no Character Swap', looks.join());
  g.click('#cat-lookbuilder'); await settle();
  check(app() && Q('#cs-q') && Q('#cs-who-0') && Q('#cs-who-1') && Q('#cs-undo') && Q('#cs-redo') && Q('#cs-share') && Q('#cs-more') && Q('#cs-apply') && Q('#cs-trial') && Q('#cs-paste') && Q('#cs-old') && Q('#sto-cats') && Q('#lkb-app') && Q('#lkb-stage-host, .lkb-stage'),
    'Studio: ONE bar (Trial chip, Lucia | Jason, one search, Undo, Redo, Share, More, Review changes), More holds How it works, Paste anything, Old pages; the figure; the categories');
  const groups = QA('#sto-cats .sto-gh').map(x=>deep(x).trim()), catIds = QA('#sto-cats .sto-cat').map(b=>b.attrs['data-cat']);
  check(groups.slice(0, 3).join('|') === [U.en.csG_start, U.en.lbxSec_head || U.en.csG_head, U.en.lbxSec_body || U.en.csG_body].join('|') && ['outfits', 'shop', 'people', 'face', 'tops', 'bottoms', 'shoes'].every(c=>catIds.includes(c))
    && catIds.indexOf('outfits') < catIds.indexOf('face') && catIds.indexOf('face') < catIds.indexOf('tops'), 'Studio: categories in groups: Start, then the Look builder’s own sections (Head, Body, ...)', catIds.join());
  check(Q('#cat-lookbuilder').attrs['aria-selected'] === 'true' && Q('#mn-looks').attrs['aria-selected'] === 'true', 'Studio: the menu marks it while any of its pages is open');

  // ---- 3. nothing lost: every slot of the Look builder is a kind of exactly one category, and every old page's parts are inside
  const kindsOf = c => { force('csGo', {cat:c}); return QA('#sto-khead .sto-kind').map(b=>b.attrs['data-slot'] || b.attrs['data-tab'] || b.attrs['data-to'] || b.attrs['data-lb'] || b.attrs['data-host']); };
  const all = new Map(); for (const c of catIds) { const ks = kindsOf(c); await settle(4); all.set(c, ks); }
  const rail = QA('#lkb-rail .lkb-slot').map(b=>b.attrs['data-slot']).filter(Boolean), inKinds = [...all.values()].flat();
  const lone = catIds.filter(c=>all.get(c).length === 0);   // one kind only: no row of kinds; that kind is the category itself
  const more = [...all.entries()].filter(([c, ks])=>c === 'more' && ks.length);
  check(!more.length, 'Studio: nothing known lands in More: ' + JSON.stringify(more));
  check(rail.length > 5 && rail.every(k=>inKinds.includes(k) || lone.some(c=>{ force('csGo', {cat:c}); return g.sandbox.LookBuilder._state.slot === k; })) && new Set(inKinds.filter(k=>rail.includes(k))).size === inKinds.filter(k=>rail.includes(k)).length,
    'Studio: every slot of the Look builder’s rail is in exactly one category: ' + rail.filter(k=>!inKinds.includes(k)).join());
  // the Look builder's own parts (plan part 9): faces, hair, beards, brows, lashes, tattoos, skin, monsters, Build from IDs, Look #, Surprise me, Non-stop, Wild ideas, My looks, lock, favourites, photo
  force('csGo', {cat:'face'}); await settle();
  check(mode() === 'lb' && cat() === 'face' && Q('#lkb-shelf') && ['lkb-fromnow', 'lkb-ids', 'lkb-surprise', 'lkb-nonstop', 'lkb-ideas', 'lkb-mine', 'lkb-lookno', 'lkb-lookgo', 'lkb-photo', 'lkb-make', 'lkb-help', 'lkb-f-fav', 'lkb-f-cos'].every(id=>Q('#' + id)),
    'Studio: the Look builder’s tools are all there: Start from now, Build from IDs, Surprise me, Non-stop, Wild ideas, My looks, Look #, Photo, Review changes, How it works, Favourites, Costume pieces');
  // 2026-12-23 FRAME (wish LOOKBUILDER-6): the ideas are seen without More: Surprise me works straight from the studio's tool row
  { const L = g.sandbox.LookBuilder._state, was = JSON.stringify(L.look[L.n]); check(Q('#sto-app').attrs['data-more'] !== '1', 'Studio: More is closed here');
    g.click('#lkb-surprise'); await settle(); check(JSON.stringify(L.look[L.n]) !== was && Q('#sto-app .lkb-bar #lkb-surprise'), 'Studio (LOOKBUILDER-6): Surprise me, pressed with More closed, changes the look');
    force('lkbUndo', {}); await settle();
    check(Q('#sto-app .lkb-views #lkb-cam-photo')?.attrs['data-action'] === 'lkbPhoto', 'Studio (LOOKBUILDER-7): Photo stands in the camera row under the figure'); }
  force('csGo', {cat:'people'}); await settle();
  check(cat() === 'people' && Q('#cs-k-page-npcclothes') && Q('#lkb-grid .lkb-pick'), 'Studio: Characters holds the people (the faces slot), NPC clothes and Build from IDs');
  // 2026-12-23 FRAME (plan part 4): the kinds of people, each with its count, only kinds with somebody in them; unproven people are not among them
  { force('csSlot', {slot:'face'}); await settle(); const S0 = {pc:g.sandbox.Studio._state.pc.face}, chips = QA('#sto-khead .sto-pk .sto-kind').map(b=>b.attrs['data-pk']);
    check(cat() === 'people' && chips[0] === 'all' && S0.pc && chips.every(k=>S0.pc.count[k] > 0) && Object.entries(S0.pc.count).every(([k, v])=>!v || chips.includes(k)), 'Studio: the kinds of people with a count, none empty: ' + chips.join());
    const cards = () => QA('#lkb-grid [data-action="lkbLook"]').length, all = cards();
    check(all === S0.pc.count.all, 'Studio: Everyone shows as many people as it says (' + all + '/' + S0.pc.count.all + ')');
    const other = chips.find(k=>k !== 'all'); if (other) { force('csPk', {pk:other}); await settle(); check(cards() === S0.pc.count[other] && cards() < all && Q('#cs-pk-' + other)?.attrs['aria-pressed'] === 'true', 'Studio: a kind of people shows only them (' + other + ' ' + cards() + ')'); force('csPk', {pk:'all'}); await settle(); }
    if (S0.pc.count.raw) { force('csPk', {pk:'raw'}); await settle(); check(chips.at(-1) === 'raw' && cards() === S0.pc.count.raw && cards() > 0, 'Studio: Not checked yet is the last kind and shows the people nobody proved (' + cards() + ')'); force('csPk', {pk:'all'}); await settle(); check(cards() === all, '... and they are not among Everyone'); }
    const js = read('studio.js'); check(/const proven = l => !\(l\.sure === '' && !l\.seen\)/.test(js) && /base = list\.filter\(proven\)/.test(js) && /h\.isOld\?\.\(\)/.test(js), 'Studio: a person nobody proved is only in Not checked yet, as in Character Swap; the old pages show all'); }
  force('csLb', {lb:'lkbIds'}); await settle(); check(g.sandbox.LookBuilder._state.pop === 'ids' && Q('#sto-app .lkb-pop, #lkb-app [id^="lkb-ids"]'), 'Studio: Build from IDs opens');
  g.click('#lkb-close'); await settle();
  force('csLb', {lb:'lkbMine'}); await settle(); check(g.sandbox.LookBuilder._state.pop === 'mine', 'Studio: My looks opens (Outfits > My looks)'); g.click('#lkb-close'); await settle();
  // Outfits: ready outfits, my wardrobe (the 10 places: wear now, remove, share), Create your outfit (with its rules, code box, owned only ...)
  force('csGo', {cat:'outfits'}); await settle();
  check(cat() === 'outfits' && mode() === 'page' && Q('#sto-page #oz-page') && g.sandbox.OutfitsPage._state.tab === 'looks' && Q('#sto-page #oz-list') && Q('#lkb-stage-host, .lkb-stage'),
    'Studio: Outfits opens the ready outfits (the Outfits page itself), the figure stays');
  force('csOz', {tab:'mine'}); await settle();
  check(g.sandbox.OutfitsPage._state.tab === 'mine' && Q('#sto-page .oz-places') && Q('#cs-k-oz-mine').attrs['aria-selected'] === 'true', 'Studio: My wardrobe: the 10 places with their buttons');
  force('csOz', {tab:'make'}); await settle();
  check(g.sandbox.OutfitsPage._state.tab === 'make' && Q('#sto-page .oz-make') && deep(Q('#sto-page .oz-make')).trim().length > 20 && Q('#cat-lookbuilder').attrs['aria-selected'] === 'true',
    'Studio: Create your outfit is inside (the Outfit studio as it was)');
  check(Q('#sto-page #oz-paste'), 'Studio: the Outfits page’s “Paste a code” is there');
  // Clothes shop: owned / not owned, tick to add, wear it now, take out
  force('csGo', {cat:'shop'}); await settle();
  check(cat() === 'shop' && Q('#sto-page #ecat-pane-clothing') && Q('#sto-page #ward-search'), 'Studio: Clothes shop is the Clothes page itself (owned or not, tick, Wear it now, take out)');
  // NPC clothes: put on, room, free a place, search by character or code
  force('csCat', {to:'npcclothes'}); await settle();
  check(cat() === 'people' && Q('#sto-page #ecat-pane-npcclothes') && Q('#sto-page #nw-q') && Q('#cs-k-page-npcclothes').attrs['aria-selected'] === 'true', 'Studio: NPC clothes is inside Characters, the page itself');
  // tattoos in the save ("Put all on", the tattoo set card) and parts of other characters
  force('csGo', {cat:'tattoos'}); await settle();
  if (QA('#sto-khead .sto-kind').some(b=>b.attrs['data-host'] === 'tats')) { force('csHost', {host:'tats'}); await settle(); check(mode() === 'page' && Q('#sto-tats') && cat() === 'tattoos', 'Studio: the tattoos of the save (Put all on, the tattoo set) are a kind of Tattoos'); }
  force('csGo', {cat:'hair'}); await settle();
  // 2026-12-23 (lead, seen live: the chip opened a closed fold with an old list without pictures): the shelf's own cards, all kinds together, a
  // chip for each kind; one press puts it on; the next chip (Beards) is the whole Beards shelf again
  { const LBS = g.sandbox.LookBuilder._state, ids = () => QA('#lkb-grid .lkb-pick').map(b=>b.id).filter(x=>x.startsWith('lkb-c-')), lpWas = LBS.lp;
    const part = (w, kind, k, name, look) => ({id:`${w}-${kind}-${k}`, kind, kits:[k], names:[name], looks:[look], colours:[], seen:'look', called:''});
    LBS.lp = {for:LBS.h.selected(), error:'', d:{offer:{lucia:[part('l', 'hair', '0a0a0a01', 'Vicki', 'vicki'), part('l', 'lashes', '0a0a0a02', 'Bae-Luxe', 'bae_luxe')],
      jason:[part('j', 'hair', '0a0a0a03', 'Raul', 'raul'), part('j', 'beard', '0a0a0a04', 'Billy', 'billy')]}, characters:['lucia', 'jason'].map(who=>({who, on:[], also:[]}))}};
    check(QA('#sto-khead .sto-kind').some(b=>b.attrs['data-action'] === 'csOthers'), 'Studio: "From other characters" is a kind of Hair');
    force('csOthers', {}); await settle();
    check(mode() === 'lb' && cat() === 'hair' && Q('#cs-k-lb-others')?.attrs['aria-selected'] === 'true' && LBS.filt === 'lp', 'Studio: "From other characters" is open and marked', [mode(), cat(), LBS.filt, QA('#sto-khead .sto-kind').map(b=>b.id + ':' + b.attrs['aria-selected']).join(' ')]);
    check(ids().length > 0 && ids().every(x=>x.startsWith('lkb-c-lp-')) && QA('.lkb-subs .lkb-sub').length === 3, 'Studio: only parts of other characters are on that shelf, as cards, with a chip for each kind', [ids().slice(0, 6), QA('.lkb-subs .lkb-sub').map(b=>b.textContent)]);
    const id = ids()[0], was = JSON.stringify(LBS.look[LBS.n].hair); g.click('#' + id); await settle();
    check(JSON.stringify(LBS.look[LBS.n].hair) !== was && Object.values(LBS.look[LBS.n].hair).some(x=>x?.src === 'lp' && id.endsWith(x.id)), 'Studio: one press puts that part on', LBS.look[LBS.n].hair);
    force('csUndo', {}); await settle(); check(JSON.stringify(LBS.look[LBS.n].hair) === was, 'Studio: Undo takes it off again');
    force('csSlot', {slot:'hair'}); await settle(); check(LBS.filt === 'all' && Q('#cs-k-slot-hair')?.attrs['aria-selected'] === 'true' && ids().some(x=>!x.startsWith('lkb-c-lp-')), 'Studio: Hair shows the whole shelf again', ids().slice(0, 5));
    LBS.lp = lpWas; force('csSlot', {slot:'hair'}); await settle(); }

  // ---- 4. the old ways in land in the studio, at the right place
  const ways = [['#cat-clothing', 'shop'], ['#cat-outfits', 'outfits'], ['#cat-outfits-make', 'outfits'], ['#cat-npcclothes', 'people']];
  for (const [sel, want] of ways) { force('csGo', {cat:'face'}); await settle(); g.click(sel); await settle(); check(app() && cat() === want, 'Studio: the old button ' + sel + ' lands in the studio, in ' + want, cat()); }
  force('csGo', {cat:'face'}); g.click('#cat-outfits-make'); await settle(); check(g.sandbox.OutfitsPage._state.tab === 'make', 'Studio: “Create your outfit” lands on Create your outfit');
  for (const [to, want] of [['tattoos', 'tattoos'], ['styles', 'hair']]) { force('edCat', {cat:'money'}); await settle(); force('edCat', {cat:to}); await settle();
    if (Q('#ecat-pane-' + to) && !app()) continue;   // a save where the Look builder can't open keeps the old page
    check(app() && cat() === want, 'Studio: the way to ' + to + ' (bodyFor) lands in ' + want, cat()); }
  force('edCat', {cat:'money'}); await settle(); force('edCat', {cat:'lookbuilder'}); await settle();
  check(app() && mode() === 'lb', 'Studio: the menu entry opens the studio');
  force('csGo', {cat:'outfits'}); await settle(); force('edCat', {cat:'money'}); await settle(); g.click('#cat-lookbuilder'); await settle();
  check(cat() === 'outfits', 'Studio: away and back by the menu: where it was left');

  // ---- 5. both characters, one switch
  force('csWho', {who:1}); await settle();
  check(app().attrs['data-who'] === 'jason' && g.sandbox.LookBuilder._state.n === 1 && Q('#cs-who-1').attrs['aria-pressed'] === 'true' && /who-j/.test(Q('#oz-page')?.attrs.class || ''), 'Studio: Jason: the figure and the Outfits page follow');
  force('csGo', {cat:'shop'}); await settle(); force('csWho', {who:0}); await settle();
  check(app().attrs['data-who'] === 'lucia' && g.sandbox.LookBuilder._state.n === 0, 'Studio: back to Lucia on the Clothes shop');
  force('csWho', {who:1}); await settle(); force('csGo', {cat:'face'}); await settle(); check(g.sandbox.LookBuilder._state.n === 1 && app().attrs['data-who'] === 'jason', 'Studio: Jason stays when the category changes');
  force('csWho', {who:0}); await settle();

  // ---- 6. the one search
  const type = async v => { const i = Q('#cs-q'); i.value = v; g.dispatch('input', i); await settle(); };
  force('csGo', {cat:'outfits'}); await settle(); await type('cap');
  check(g.sandbox.LookBuilder._state.q === 'cap' && mode() === 'lb' && deep(Q('#sto-khead')).includes('cap') && Q('#cs-also-outfits') && Q('#cs-also-clothing'),
    'Studio: words in the one search show the results on every slot at once, with “also in” the outfits and the shop');
  force('csAlso', {to:'clothing'}); await settle(); check(cat() === 'shop' && Q('#ward-search')?.attrs.value === 'cap', 'Studio: “also in” the shop searches there');
  await type(''); await settle(); force('csClear'); await settle();
  // 2026-12-23 SHARE (wish #37 with the paste listener): a code pasted with Ctrl+V that can't be read comes back whole into the box (not cut at its length), a good one empties it
  { const paste = async (text, id = 'cs-q') => { for (const fn of g.doc.listeners.paste || []) fn({type:'paste', target:Q('#' + id), clipboardData:{getData:()=>text}, preventDefault(){}, stopPropagation(){}}); for (let k = 0; k < 4; k++) await settle(); };
    const BAD = 'my look XO2-L-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ-ZZZZ (typo)';
    await paste(BAD);
    check((g.doc.listeners.paste || []).length && Q('#cs-q')?.value === BAD, 'Studio: a pasted code that can’t be read comes back whole into the search (to be put right), never cut', Q('#cs-q')?.value);
    force('csClear'); await settle(); }
  await type('2013'); check(!Q('#cs-puton'), 'Studio: a short number in the search is a word');
  await type('-590560844'); check(Q('#cs-puton'), 'Studio: a piece as a plain number, a mod menu\'s, is a code');
  await type('1705998352, 1860105296'); check(Q('#cs-puton'), 'Studio: so are two of them');
  await type('XO1-L-ABCDEFGH'); check(Q('#sto-also.code, #sto-also') && deep(Q('#sto-also')).includes(U.en.csCode) && Q('#cs-puton'), 'Studio: a code in the search: “Press Enter to put it on”');
  force('csClear'); await settle(); check(!g.sandbox.LookBuilder._state.q && Q('#cs-q').attrs.value === '', 'Studio: Clear empties the search');
  // 2026-12-24 BODYCODE (the owner: "can I just copy paste it in our loader ... it depends if it's for male or female"): a body code pasted into the one search goes
  // on the right one: his own SGBODY1 code is Jason's "YN" (Lucia open: the studio turns to Jason); "Put it on Lucia instead", Undo; XOBODY1 is a code; XONPC1 goes to "Paste a code"
  { new Function('window', 'module', read('body-code.js'))(g.sandbox, undefined);
    const paste = async text => { const i = Q('#cs-q'); for (const fn of g.doc.listeners.paste || []) fn({type:'paste', target:i, clipboardData:{getData:()=>text}, preventDefault(){}, stopPropagation(){}}); for (let k = 0; k < 6; k++) await settle(); };
    const OWNER = 'SGBODY1-2aa94b1d.0a1e6220.530fa87a.8418f394.e0b6a8d3.f10db4ee.effbd5b5.e48058f0.d760c515.49683ef3.b74d436f.46370feb.cd69fc43.4cd94fab.66a13844.14d7cb92.951ec607.62f1a97c.e0ca00f5.715e8f1f.917f47d3.e50b1137.e619434a.8dcf88df';
    const LS = () => g.sandbox.LookBuilder._state, BD = () => LS().h?.ch?.()?.body, kits = n => { const b = BD(); return b ? b.table().map(s=>b.kit(n, s.id)).join() : ''; };
    force('csWho', {who:0}); await settle(); await paste('XO1-L-ABCD'); force('csClear'); await settle();      // (the host is known: its bodies before)
    const was = [kits(0), kits(1)];
    await paste(OWNER); const tip = () => deep(Q('#xt-tip')).replace(/\s+/g, ' ');
    check(LS().n === 1 && BD()?.kit(1, 'c3f0ff7d') === '2aa94b1d' && BD()?.kit(1, '1f4b44fb') === '8dcf88df' && kits(0) === was[0] && /We know this body: “YN”, for Jason\./.test(tip()) && Q('#cs-q').value === '' && Q('#xt-other') && Q('#xt-undo'),
      'Studio: the owner’s SGBODY1 code pasted in the search, Lucia open: it is Jason’s “YN”, it goes on Jason and the studio turns to him', tip().slice(0, 300));
    g.dispatch('click', Q('#xt-other')); await settle(); await settle();
    check(LS().n === 0 && kits(1) === was[1] && BD()?.kit(0, 'c3f0ff7d') === '2aa94b1d' && /It’s on Lucia now\./.test(tip()), 'Studio: “Put it on Lucia instead”: Jason’s body is as before, Lucia has it', tip().slice(0, 300));
    g.dispatch('click', Q('#xt-undo')); await settle(); await settle();
    check(kits(0) === was[0] && kits(1) === was[1], 'Studio: Undo gives back both bodies exactly as they were');
    await paste('for Lucia: ' + OWNER); check(LS().n === 0 && BD()?.kit(0, 'c3f0ff7d') === '2aa94b1d' && /The message says it’s for Lucia\./.test(tip()), 'Studio: a word in the message (“for Lucia”) puts the same code on Lucia', tip().slice(0, 300));
    g.dispatch('click', Q('#xt-undo')); await settle(); await settle(); check(kits(0) === was[0] && kits(1) === was[1], 'Studio: and its Undo too');
    const XO = g.sandbox.BodyCode.PLAYERS[6];
    await type(XO); check(Q('#sto-also') && deep(Q('#sto-also')).includes(U.en.csCode) && Q('#cs-puton'), 'Studio: our XOBODY1 code in the search is a code: “Press Enter to put it on”'); force('csClear'); await settle();
    await paste('here ' + XO); check(LS().n === 1 && /This body is for Jason\./.test(tip()) && /Slim athletic/.test(tip()), 'Studio: pasted, it goes on Jason as the code says, with its name', tip().slice(0, 300));
    g.dispatch('click', Q('#xt-undo')); await settle(); await settle(); check(kits(0) === was[0] && kits(1) === was[1], 'Studio: Undo of it');
    const NPC = 'XONPC1-E5F2-RHEH-10AR-Y4YG-BXJE-GRYX-GN7A-G8DP';
    await type(NPC); check(Q('#cs-puton'), 'Studio: an XONPC1 code in the search is a code too'); force('csClear'); await settle();
    const SH = g.sandbox.ShareHub, hubbed = [];      // (the window itself is ui/sharehub.js's, not loaded here: what it is handed)
    g.sandbox.ShareHub = {...(SH || {}), take:(h, text)=>{ hubbed.push(text); return true; }, why:SH?.why || (()=>'')};
    await paste(NPC); check(hubbed.join() === NPC && !Q('#xt-tip') && kits(0) === was[0] && kits(1) === was[1], 'Studio: a pasted XONPC1 code goes to the window “Paste a code”, which builds that person; nothing else changes', hubbed.join());
    g.sandbox.ShareHub = SH; force('csClear'); await settle(); force('csWho', {who:0}); await settle(); }
  // FIGURE-9 (2026-12-23 SEARCH2: the camera stays where the user put it): a stage that moves as stage3d.js view() does (how 'auto' moves nothing
  // once the user moved it); the user's Face view, then a tattoo picked from a search: the camera is not moved again
  { const LS = g.sandbox.LookBuilder._state, moves = [], st = {stage:{mine:false}}, was = LS.st;
    st.view = (name, how) => { if (how === 'auto' && st.stage.mine) return false; moves.push(name + ':' + how); if (how !== 'auto') st.stage.mine = how === 'user'; return true; };
    LS.st = st; force('lkbCam', {cam:'face'}); await settle(); await type('mandy'); await settle();
    // (a whole person from a search: the Look builder's take() turns the camera to the full figure, now only with "auto")
    const before = moves.length; await g.sandbox.LookBuilder.take(g.sandbox.LookBuilder._state.h, 0, 'person', {look:'mandy', name:'Mandy'}); await settle(); await LS.h && g.sandbox.LookBuilder.settle(); await settle();
    check(before === 1 && moves.length === 1 && moves[0] === 'face:user' && LS.look[0].face === 'mandy', 'Studio (FIGURE-9): the user’s view stays after a pick from a search (the pick asks the camera with “auto”) ' + moves.join(' ') + ' ' + LS.look[0].face);
    force('lkbUndo'); await settle(); LS.st = was; force('csClear'); await settle(); }

  // ---- 7. Old pages and back; the doors
  force('csOld'); await settle();
  check(!app() && Q('#sto-oldbar') && Q('#mn-wardrobe').attrs.hidden === undefined && Q('#cat-lookbuilder') && !deep(Q('#cat-lookbuilder')).includes(U.en.csName), 'Studio: Old pages: the old menu and pages, with a way back');
  g.click('#cs-old-back'); await settle(); check(app() && Q('#mn-wardrobe').attrs.hidden !== undefined, 'Studio: back to the studio');
  g.click('#cat-bodyed'); await settle(); check(!app() && Q('#ecat-pane-bodyed') && Q('#cs-back'), 'Studio: Body sliders (its menu entry) has a door back');
  g.click('#cs-back'); await settle(); check(app(), 'Studio: and back');
  force('csGo', {cat:'people'}); await settle(); { const all = Q('#sto-khead [data-to="characters"]'); if (all) g.dispatch('click', all); await settle();
    check(all && app() && mode() === 'page' && cat() === 'people' && Q('#sto-page .ch-page') && !Q('#cs-back'), 'Studio: all NPCs (what Character Swap was) are a page of the studio, in Characters', [!!all, mode(), cat()]); }
  force('edCat', {cat:'characters'}); await settle(); check(app() && Q('#sto-page .ch-page'), 'Studio: a link to Character Swap opens that page too');
  force('csOld'); await settle(); check(Q('#cat-characters'), 'Studio: on the old pages Character Swap has its entry'); g.click('#cs-old-back'); await settle();

  // ---- 8. ten languages: every category, no word missing; the demo asks nothing
  for (const l of LANGS) { g.language(l); await settle();
    for (const c of ['outfits', 'shop', 'face', 'hair', 'tattoos']) { force('csGo', {cat:c}); await settle(4);
      const txt = deep(app()); check(!/\bundefined\b|\bnull\b/.test(txt) && deep(Q('#cs-title')).includes(U[l].csName) && deep(Q('#sto-cats')).includes(U[l].csC_outfits), 'Studio: ' + l + ' ' + c + ': every word there'); } }
  g.language('en'); await settle();
  check(!g.fetches.length, 'Studio: the demo asks nothing of the network');
  check(g.sandbox.Studio.catOf({kind:'cos', ck:'piercings', sec:'hands'}) === 'ears' && g.sandbox.Studio.catOf({kind:'cos', ck:'nails', sec:'hands'}) === 'nails' && g.sandbox.Studio.catOf({key:'face', kind:'look', sec:'head'}) === 'people',
    'Studio (FRAME-5): piercings beside the earrings, nails in Gloves and nails, the faces of people in Characters');

  // ---- 9. 2026-12-23 ONEFIG: ONE live 3D figure (the owner's PC stopped at 1:20 AM, "graphics driver out of resources", with many at once)
  // (a) the rule itself, the real Stage3D.create() of ui/stage3d.js in a small sandbox (the Stage that needs WebGL is a stand-in)
  { const vm = require('vm'), mkEl = () => ({attrs:{}, dataset:{}, kids:[], parent:null, isConnected:false, style:{}, addEventListener() {}, removeEventListener() {}, setAttribute() {}, querySelector() { return mkEl(); },
      classList:{add() {}, remove() {}, toggle() {}, contains:()=>false}, closest(sel) { for (let x = this; x; x = x.parent) if (sel === '[hidden]' && x.attrs.hidden !== undefined) return x; return null; },
      append(...k) { for (const c of k) { c.parent = this; c.isConnected = this.isConnected; this.kids.push(c); } }, appendChild(c) { this.append(c); return c; }, remove() { if (this.parent) this.parent.kids.splice(this.parent.kids.indexOf(this), 1); this.parent = null; this.isConnected = false; }});
    const doc = {addEventListener() {}, createElement:mkEl, head:mkEl(), body:mkEl(), documentElement:mkEl(), querySelector:()=>null, querySelectorAll:()=>[], getElementById:()=>null};
    const sb = {document:doc, localStorage:{getItem:()=>null, setItem() {}}, navigator:{hardwareConcurrency:8}, location:{href:'http://127.0.0.1/', origin:'http://127.0.0.1'}, console, setTimeout, clearTimeout, URL, performance:{now:()=>Date.now()},
      matchMedia:()=>({matches:false, addEventListener() {}}), ResizeObserver:class { observe() {} disconnect() {} }, requestAnimationFrame:f=>setTimeout(f, 16), cancelAnimationFrame:clearTimeout, CustomEvent:class { constructor(n, o) { this.type = n; this.detail = o?.detail; } }};
    sb.window = sb; vm.createContext(sb); new vm.Script(read('stage3d.js'), {filename:'stage3d.js'}).runInContext(sb);
    const S3 = sb.Stage3D, page = mkEl(), drops = []; page.isConnected = true; S3.mount = () => ({dispose() {}, hide() {}, glow() {}, setBody:()=>Promise.resolve()});
    const a = S3.create({owner:'look', drop:()=>{ drops.push('look'); a.dispose(); }}), ea = mkEl(); a.mount(ea); page.appendChild(ea);
    const one = S3.live().all === 1 && S3.live().seen === 1; ea.remove();
    const b = S3.create({owner:'body', drop:()=>{ drops.push('body'); b.dispose(); }}), eb = mkEl(); b.mount(eb); page.appendChild(eb);
    const swap = drops.join() === 'look' && S3.live().owners.join() === 'body';
    const c = S3.create({owner:'outfit'}), ec = mkEl(); c.mount(ec); page.appendChild(ec); const both = S3.live().all === 2 && drops.join() === 'look';
    const hid = mkEl(); hid.attrs.hidden = ''; page.appendChild(hid); eb.remove(); hid.appendChild(eb); S3.free(); const freed = S3.live().owners.join() === 'outfit' && drops.join() === 'look,body';
    c.dispose();
    check(one && swap && both && freed && S3.live().all === 0, 'Studio, one figure (stage3d.js): a parked figure is let go before a new one mounts, one in view is never touched, free() lets go of one under [hidden] too, dispose takes it off the list', JSON.stringify({one, swap, both, freed, drops})); }
  // (h) FIGURE-9: the camera stays where the user put it: the real view() of ui/stage3d.js on a stand-in stage ('auto' is a pick's own wish)
  { const src = read('stage3d.js'), at = src.indexOf("    view(name, how = 'user') {"), end = src.indexOf('\n    }\n', at), V = new Function('PARTS', 'ease', 'return function ' + src.slice(at + 4, end + 6).trim())({head:'face', shoes:'feet'}, x=>x);
    const vec = () => ({clone() { return this; }, sub() { return this; }}), moves = [], st = {v:{base:{}, home:{}}, mine:false, viewPose:()=>({position:vec(), target:vec()}), pressed() {}, $:()=>({classList:{add() {}}}),
      THREE:{Spherical:class { setFromVector3() { this.theta = 0; this.phi = 1; this.radius = 2; return this; } }}, spot:()=>({theta:0}), go(x) { moves.push(x); }};
    const r = [V.call(st, 'head', 'user'), st.mine, V.call(st, 'top', 'auto'), moves.length, V.call(st, 'full', 'page'), st.mine, V.call(st, 'legs', 'auto'), moves.length];
    const lb = read('look-builder.js');
    check(at > 0 && JSON.stringify(r) === JSON.stringify([true, true, false, 1, true, false, true, 3]) && /function cam\(name, how = 'page'\) \{ if \(how === 'auto' && S\.st\?\.stage\?\.mine\) return;/.test(lb) && /cam\(v, 'auto'\)/.test(lb),
      'Studio, FIGURE-9: after the user turns the camera (Head), a pick does not move it (its view is only a wish); a view the page chose itself still follows the picks', JSON.stringify(r)); }
  { const js = read('look-builder.js'), bp = read('body-page.js'), os = read('outfit-studio.js'), car = read('car3d.js');
    check(/Stage3D\.create\(\{owner:'look', drop:drop3d,/.test(js) && /Stage3D\.create\(\{owner: 'body', drop:/.test(bp) && /Stage3D\.create\(\{owner:'outfit', drop:\(\)=>drop3d\(false\),/.test(os) && /S3\(\)\.free\?\.\(\)/.test(car) && /window\.Stage3D\?\.free\?\.\(\)/.test(bp),
      'Studio, one figure: every page that makes a figure tells Stage3D how to let it go (Look builder, Body sliders, Create your outfit); the car’s 3D view and the sports figure let a parked one go first'); }
  // (b) the pages: a Stage3D stand-in with the same rule, which counts the figures that live
  { const f = createHarness(true, new Map([['astra.stage3d.on', '1']]), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]), sb = f.sandbox, log = {made:[], looks:[], hides:[], glows:[], live:new Set()};
    f.doc.createElement = tag=>new Element(tag, {}, f.doc); sb.BODY_STAGE_CREATE = async () => { throw new Error('module'); };   // (Body sliders: only its dressed figure is used here)
    const inPage = el => { for (let x = el; x; x = x.parent) { if (x.attrs?.hidden !== undefined) return false; if (x === f.root) return true; } return false; };
    sb.Stage3D = {choice:()=>true, enabled:()=>true, setEnabled() {}, words:()=>({}), hasModel:()=>true, isSimilar:()=>false, thumbImg:()=>'', faceUrl:()=>'', thumb:()=>Promise.reject(Object.assign(new Error('none'), {code:'none'})), thumbCancel() {}, thumbClose() {},
      npcInfo:()=>null, npcLooks:()=>Promise.resolve(new Map()), hasNpc:()=>null, eyePic:()=>'', look3d:()=>undefined, free() { for (const x of [...log.live]) if (!x.seen()) x.drop(); }, live:()=>({all:log.live.size}), tools:{},
      create(o) { const me = {owner:o.owner || '?', el:null, seen:()=>!!me.el && inPage(me.el)}; log.made.push(me.owner);
        const st = {on() { return this; }, mount(el) { for (const x of [...log.live]) if (x !== me && !x.seen()) x.drop(); log.live.add(me); me.el = el; return this; }, dispose() { log.live.delete(me); },
          setLook(who, pieces) { log.looks.push([me.owner, who, pieces.map(p=>p.item)]); return Promise.resolve({ok:true}); }, setBody:()=>Promise.resolve({ok:true}), setInk:()=>Promise.resolve(), hide(l) { log.hides.push([me.owner, [...l]]); }, glow(id) { log.glows.push([me.owner, id]); },
          view() {}, turn() {}, big() {}, photo:()=>Promise.resolve(null), stage:{v:{base:{}}, slow:false}};
        me.drop = () => { if (typeof o.drop === 'function') o.drop(); else st.dispose(); log.live.delete(me); };
        return st; }};
    const Q = s=>f.root.querySelector(s), go = (action, data = {}) => f.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, f.doc));
    const L = () => sb.LookBuilder._state, owners = () => [...log.live].map(x=>x.owner).join(), lastLook = () => log.looks.filter(x=>x[0] === 'look').at(-1)?.[2] || [];
    f.language('en'); f.scenario('edit'); await settle(); f.click('#cat-lookbuilder'); await settle();
    const seen = [];
    for (const [act, data] of [['csGo', {cat:'face'}], ['csGo', {cat:'outfits'}], ['csOz', {tab:'mine'}], ['csOz', {tab:'make'}], ['csGo', {cat:'shop'}], ['csCat', {to:'npcclothes'}], ['csGo', {cat:'tattoos'}], ['csGo', {cat:'hair'}], ['csOz', {tab:'make'}], ['csWho', {who:1}], ['csWho', {who:0}]]) {
      go(act, data); await settle(); seen.push(act + ':' + Object.values(data)[0] + '=' + owners()); }
    check(seen.every(x=>x.endsWith('=look')) && !log.made.includes('outfit') && log.made.filter(x=>x === 'look').length === 1, 'Studio, one figure: on every page of the studio exactly one live figure, the Look builder’s, made once; Create your outfit makes none', seen.join(' | ') + ' made ' + log.made.join());
    // (c) Create your outfit inside: no stage of its own, the line in its place; its outfit on the studio's figure (a look only), back when left
    go('csGo', {cat:'face'}); await settle(); const draft = lastLook().join(), look0 = JSON.stringify(L().look[0]);
    go('csOz', {tab:'make'}); await settle(); await settle();
    const D = sb.SaveDemoOutfitStudio(0), all3 = D.tiles.flatMap(t=>t.v), i3 = id=>all3.find(v=>v.id === id)?.item3d || id, want = sb.OutfitStudio._look(0).map(i3);
    check(Q('#ost-app.cs') && Q('.ost-figline') && !Q('#ost-stage-host') && !Q('.ost-3d-card') && !Q('[data-action="ostBig"]') && !Q('.ost-3d-switch') && deep(Q('.ost-figline')).includes(U.en.ostFigNote.replace(' {wear}.', '')),
      'Studio, Create your outfit: no figure of its own (no stage, no 3D card, no full screen, no 3D switch); one line says the figure shows this outfit');
    check(L().pv?.n === 0 && want.length > 0 && want.every(x=>lastLook().includes(x)) && JSON.stringify(L().look[0]) === look0, 'Studio, Create your outfit: its outfit shows on the studio’s figure; what is worn (the draft) stays as it was', JSON.stringify({want, got:lastLook()}));
    const cl = Q('[data-action="ostCat"][data-cat="looks"]'); if (cl) { f.dispatch('click', cl); await settle(); }
    const g0 = D.looks.find(l=>l.kind === 'game' && f.root.querySelectorAll('[data-action="ostLook"]').some(b=>b.attrs['data-id'] === l.id));
    if (g0) { f.dispatch('click', f.root.querySelectorAll('[data-action="ostLook"]').find(b=>b.attrs['data-id'] === g0.id)); await settle(); await settle(); }
    check(g0 && (g0.kits.map(k=>i3(k[0])).every(x=>lastLook().includes(x)) && JSON.stringify(L().look[0]) === look0), 'Studio, Create your outfit: another outfit picked there: the figure shows it at once, the draft stays', JSON.stringify(lastLook()));
    const eye = f.root.querySelectorAll('[data-action="ostEye"]')[0], eid = eye?.attrs['data-id']; if (eye) { f.dispatch('click', eye); await settle(); }
    check(eye && (log.hides.at(-1)?.[0] === 'look' && log.hides.at(-1)[1].includes(i3(eid))), 'Studio, Create your outfit: its eye button hides the piece on the studio’s figure', JSON.stringify(log.hides.at(-1)));
    if (eye) { f.dispatch('click', f.root.querySelectorAll('[data-action="ostEye"]').find(b=>b.attrs['data-id'] === eid)); await settle(); }
    go('csOz', {tab:'looks'}); await settle();
    check(L().pv === null && lastLook().join() === draft && !(log.hides.at(-1)?.[1] || []).length, 'Studio, Create your outfit left (Ready outfits): the figure shows what is worn again', JSON.stringify({pv:L().pv, got:lastLook(), draft}));
    go('csOz', {tab:'make'}); await settle(); go('csGo', {cat:'face'}); await settle();
    check(L().pv === null && lastLook().join() === draft, 'Studio, Create your outfit left (another category): the figure shows what is worn again');
    // 2026-12-23 (seen in the pictures of the tabs): at the tattoos the figure stands without its clothes, with a line about it; on the pages beside the
    // figure (Clothes shop, NPC clothes, Outfits) they are back on and the line is gone
    { const note = () => Q('#lkb-miss') ? deep(Q('#lkb-miss')) : '', got = [];
      for (const [act, data] of [['csGo', {cat:'tattoos'}], ['csGo', {cat:'shop'}], ['csGo', {cat:'tattoos'}], ['csCat', {to:'npcclothes'}], ['csGo', {cat:'tattoos'}], ['csGo', {cat:'outfits'}]]) {
        go(act, data); await settle(); await settle(); got.push([L().slot, lastLook().join(), note().includes('while you pick tattoos')]); }
      check(draft && got.every(([slot, on, said], i)=>slot.startsWith('tt:') && (i % 2 ? on === draft && !said : on.split(',').length < draft.split(',').length && said)), 'Studio: from the tattoos to the Clothes shop, NPC clothes or Outfits: the figure has its clothes on again, and the line about them is gone', JSON.stringify({draft, got})); }
    // (d) Wear it now: the Look builder's way, onto the one figure and into the changes once
    go('csOz', {tab:'make'}); await settle(); await settle();
    let op = null; for (const slot of f.root.querySelectorAll('[data-action="ostPick"]').map(b=>b.attrs['data-slot']).filter(x=>x && x !== 'now').slice(0, 8)) {   // an outfit of the save that can be worn
      const b = f.root.querySelectorAll('[data-action="ostPick"]').find(x=>x.attrs['data-slot'] === slot); if (!b || b.disabled) continue; f.dispatch('click', b); await settle(); await settle();
      const w = Q('[data-action="ostWear"]'); if (w && !w.disabled) { op = slot; break; } }
    const wb = Q('[data-action="ostWear"]'), pick = sb.OutfitStudio._look(0);
    if (wb && !wb.disabled) { f.dispatch('click', wb); await settle(); await settle(); await sb.LookBuilder.settle(); await settle(); await settle(); }
    const rl = deep(f.doc.getElementById('review-list')).replace(/\s+/g, ' '), worn = new Set((L().look[0].wear || []).map(k=>k[0]));
    check(op && wb && !wb.disabled && pick.length > 0 && pick.some(id=>worn.has(id)) && (rl.match(/Wear now: Lucia/g) || []).length === 1 && log.made.filter(x=>x === 'look').length === 1 && owners() === 'look',
      'Studio, Create your outfit: Wear it now puts the outfit on the one figure (the Look builder’s draft) and into the changes once; still one figure', JSON.stringify({pick, worn:[...worn], rl:rl.slice(0, 400)}));
    // (g) FRAME-3: a box pointed at or focused lights its piece on the figure, leaving it darkens it again
    go('csGo', {cat:'face'}); await settle();
    const fire = (type, el, rel = null) => { for (const fn of f.doc.listeners[type] || []) fn({target:el, relatedTarget:rel}); };
    const lit = f.root.querySelectorAll('.lkg-box.on .lkg-b')[0], g0n = log.glows.length;
    if (lit) { fire('pointerover', lit); fire('pointerout', lit); fire('focusin', lit); fire('focusout', lit); }
    const gl = log.glows.slice(g0n);
    check(lit && gl.length === 4 && gl.every(x=>x[0] === 'look') && /^[0-9a-f]{8}$/.test(gl[0][1]) && gl[1][1] === null && gl[2][1] === gl[0][1] && gl[3][1] === null,
      'Studio, FRAME-3: pointing at a box with a piece (or its keyboard focus) lights that piece on the figure; leaving it darkens it again', JSON.stringify({box:lit?.attrs.id, gl}));
    // (e) Body sliders and back: one live figure all the way, the parked studio figure goes when that page makes its own
    f.click('#cat-bodyed'); await settle(); await settle(); await settle();
    const atBody = owners(), lent = !!L().lent, bodyIn = !!f.root.querySelector('#bd-stage-host .lkb-3d'), bodyLooks = log.looks.length; f.click('#cs-back'); await settle(); await settle();
    check(atBody === 'look' && lent && bodyIn && !log.made.includes('body') && log.made.filter(x=>x === 'look').length === 1 && owners() === 'look' && !L().lent && f.root.querySelector('#lkb-stage-host .lkb-3d'),
      'Studio, one figure: Body sliders borrows the studio’s own figure (nothing new is made, nothing loads again) and gives it back to the studio', JSON.stringify({atBody, lent, bodyIn, back:owners(), made:log.made, looks:log.looks.length - bodyLooks}));
    check(!f.fetches.length, 'Studio, one figure: the demo asks nothing of the network'); }
  // (i) 2026-12-23 ONEFIG (the lead, seen live: "Back to Jason" picked while Bush was on: the made save right, the figure drew Bush's clothes and hair):
  // with the own look picked while another one is on, the figure and the boxes show what that Prepare gives (the engine's /api/own_now, here its
  // demo), and what Prepare sends for the own look plus one pick on top is the same with and without it
  { const run = async (withOwn, cid) => {
      const q = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]), sb = q.sandbox, D = sb.SaveDemo;
      sb.SaveDemo = {...D, create:id=>{ const x = {...D.create(id)}; x.state = JSON.parse(JSON.stringify(x.state)); const r = x.state.slots?.[0]?.items.find(i=>i.kind === 'characters' && i.inv === 0); if (r) Object.assign(r, {now:'mandy', clothes:true}); return x; }};
      const T = sb.SaveDemoOutfitStudio(0), ids = T.tiles.flatMap(t=>t.v).filter(v=>v.owned).slice(0, 3), worn = ids.map(v=>[v.id, v.state, T.tiles.find(t=>t.v.includes(v)).slot || null]);
      if (withOwn) sb.SaveDemoOwnNow = n => n === 0 ? {who:0, other:true, look:'mandy', worn, barber:{}, tattoos:null} : null;
      const go = (action, data = {}) => q.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, q.doc));
      q.language('en'); q.scenario('edit'); await settle(); go('edCat', {cat:'characters'}); await settle(); go('chPick', {who:0, look:'own'}); await settle();
      q.click('#cat-lookbuilder'); await settle(); go('csWho', {who:0}); await settle(); go('csGo', {cat:'tops'}); await settle(); await settle();
      const LB = sb.LookBuilder, fig = (LB.figure(null, 0)?.pieces || []).map(p=>p.item), want = ids.map(v=>v.item3d || v.id);
      const card = q.root.querySelectorAll('#lkb-grid .lkb-pick').find(b=>cid ? b.attrs.id === cid : !b.disabled && b.attrs['aria-pressed'] !== 'true' && !ids.some(v=>v.id === b.attrs['data-id']) && /^[0-9a-f]{8}$/.test(b.attrs['data-id'] || ''));   // (the same card both times)
      if (card) { q.dispatch('click', card); await settle(); } await LB.settle(); await settle();
      go('patch'); await settle(); await settle();
      return {fig, want, own:!!LB._state.ownNow?.[0]?.d, sent:JSON.stringify(sb.SaveDemoSent || null), card:card?.attrs.id || ''};
    };
    const b = await run(false), a = await run(true, b.card);
    check(a.own && a.want.length > 0 && a.want.every(x=>a.fig.includes(x)) && a.card && a.sent !== 'null' && a.sent === b.sent && !b.own,
      'Studio, own look back (ONEFIG): with "Back to Lucia" picked while another look is on, the figure wears what that Prepare gives (/api/own_now); Prepare sends the same for it and one pick on top as before',
      JSON.stringify({own:a.own, want:a.want, fig:a.fig.slice(0, 12), card:a.card, same:a.sent === b.sent, sentA:a.sent.slice(0, 300), sentB:b.sent.slice(0, 300)})); }
  // (f) OUTFITS-10 smooth: one page of the studio to another draws only the studio's part (a mark outside it stays), the whole page as before otherwise
  { const v = createHarness(true, new Map(), false, '&ch=1', true, [], [...STUDIO_JS, ...CS]), Q = s=>v.root.querySelector(s);
    const go = (action, data = {}) => v.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, x])=>['data-' + k, String(x)]))}, v.doc));
    const mark = () => { const e = Q('#ed-cats'); if (e) e.attrs['data-onefig'] = '1'; return !!e; }, marked = () => Q('#ed-cats')?.attrs['data-onefig'] === '1';
    v.language('en'); v.scenario('edit'); await settle(); v.click('#cat-lookbuilder'); await settle(); go('csGo', {cat:'outfits'}); await settle();
    const steps = [], walk = [['csGo', {cat:'shop'}, '#sto-page #ecat-pane-clothing'], ['csCat', {to:'npcclothes'}, '#sto-page #ecat-pane-npcclothes'], ['csOz', {tab:'make'}, '#sto-page .oz-make'], ['csGo', {cat:'shop'}, '#sto-page #ecat-pane-clothing'], ['csOz', {tab:'looks'}, '#sto-page #oz-list']];
    for (const [act, data] of walk) { go(act, data); await settle(); }   // (once first: a page's list read the first time draws the page when it comes)
    for (const [act, data, want] of walk) {
      const m = mark(); go(act, data); await settle(); steps.push([act, Object.values(data)[0], m && marked(), !!Q(want)]); }
    go('csGo', {cat:'shop'}); await settle(); const m1 = mark(); go('csGo', {cat:'hair'}); await settle();   // (OUTFITS-10: and back to a box of the Look builder; Hair: FRAME moved the faces to Characters, a save may have no Face kinds left)
    steps.push(['csGo', 'hair', m1 && marked(), Q('#sto-app')?.attrs['data-mode'] === 'lb' && Q('#sto-app')?.attrs['data-cat'] === 'hair' && !Q('#sto-page #ecat-pane-clothing') && !!Q('#lkb-app'), Q('#sto-app')?.attrs['data-mode'], Q('#sto-app')?.attrs['data-cat'], !!Q('#sto-page #ecat-pane-clothing'), !!Q('#lkb-app')]);
    const m2 = mark(); v.click('#cat-money'); await settle(); const full = m2 && !marked();
    check(steps.every(x=>x[2] && x[3]) && full, 'Studio, smooth: Outfits, Clothes shop, NPC clothes and Create your outfit open inside the studio, and back to a box of the Look builder, without drawing the whole page (only the studio’s part); another page draws the whole page as before', JSON.stringify({steps, full})); }
  // (i) (lead, seen live: Outfits pressed after Characters did nothing) from any shelf Outfits and the Clothes shop open at the first press and stay
  // open when a list has come and the whole page is drawn again; a box's + pressed there still leads to its shelf
  { const v = createHarness(true, new Map(), false, '&ch=1', true, [], [...STUDIO_JS, ...CS]), Q = s=>v.root.querySelector(s), LBS = () => v.sandbox.LookBuilder._state;
    const go = cat => v.dispatch('click', new Element('button', {'data-action':'csGo', 'data-cat':cat}, v.doc)), whole = async () => { LBS().h.render(); await settle(); };
    v.language('en'); v.scenario('edit'); await settle(); v.click('#cat-lookbuilder'); await settle(); await whole();
    const at = () => [Q('#sto-app')?.attrs['data-cat'], Q('#sto-app')?.attrs['data-mode']].join('/'), out = [];
    for (const [a, b] of [['people', 'outfits'], ['hair', 'shop'], ['tattoos', 'outfits'], ['shoes', 'shop'], ['people', 'shop']]) {
      go(a); await settle(); const x = at(); go(b); await settle(); const y = at(); await whole(); out.push([a, b, x, y, at()]); }
    check(out.every(([a, b, x, y, z])=>x === a + '/lb' && y === b + '/page' && z === y), 'Studio: from any shelf Outfits and the Clothes shop open at the first press and stay open when their list comes', JSON.stringify(out));
    v.sandbox.LookBuilder.action('lkbSlot', {dataset:{slot:'head'}}, LBS().h); await settle(); await whole();
    check(/\/lb$/.test(at()), 'Studio: ... a box of the figure pressed there leads to its shelf', at()); }
};

// 2026-12-23 FRAME (plan part 9, "nothing may get lost"): every function of the five old pages (Look builder, Create your outfit, Clothes,
// Outfits, NPC clothes), for Lucia and for Jason, is found in the studio. The list of the old pages' functions is read from the pages
// themselves (every data-action, every field with an id), so a new one is caught too. ui/selftest.cjs: studioNothingLostChecks
module.exports.nothingLost = async function studioNothingLostChecks({createHarness, check, Element, STUDIO_JS, report}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js'];
  const g = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]), Q = s=>g.root.querySelector(s), QA = s=>g.root.querySelectorAll(s);
  const force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
  const S = () => g.sandbox.Studio._state, app = () => Q('#sto-app');
  // the functions in a part of the page: its actions, and its fields that do something by typing or choosing (by id)
  const grab = (root, into, where) => { const walk = el => { if (!el) return; const a = el.attrs?.['data-action'];
      if (a) into.has('a:' + a) || into.set('a:' + a, where);
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName) && el.attrs?.id && !el.attrs?.['data-action'] && el.attrs?.type !== 'hidden') { const k = 'f:' + el.attrs.id.replace(/(-\d+)+$/, '');   /* (one field a row: pw-0-2064 is the field 'pw' of a row) */ into.has(k) || into.set(k, where); }
      for (const c of el.children || []) walk(c); }; walk(root); };
  g.language('en'); g.scenario('edit'); await settle();
  g.click('#cat-lookbuilder'); await settle();
  // ---- the old pages, as they were (the link "Old pages")
  const OLD = new Map();
  force('csOld'); await settle();
  for (const n of [0, 1]) {
    for (const [cat, tabs] of [['lookbuilder', ['']], ['outfits', ['looks', 'mine', 'make']], ['clothing', ['']], ['npcclothes', ['']]]) {
      force('edCat', {cat}); await settle();
      if (cat === 'lookbuilder') { force('lkbWho', {who:n}); await settle(); for (const s of QA('#lkb-rail [data-slot]').map(b=>b.attrs['data-slot']).filter(Boolean)) { force('lkbSlot', {slot:s}); await settle(4); grab(Q('#ecat-pane-lookbuilder'), OLD, 'Look builder'); } continue; }
      for (const tab of tabs) { if (tab) { force('ozTab', {tab}); await settle(); }
        const who = QA(`#ecat-pane-${cat} [data-who="${n}"], #ecat-pane-${cat} [data-n="${n}"]`).find(b=>/who|Who|person/i.test(b.attrs['data-action'] || ''));
        if (who) { g.dispatch('click', who); await settle(); }
        grab(Q('#ecat-pane-' + cat), OLD, {outfits:tab === 'make' ? 'Create your outfit' : 'Outfits (' + tab + ')', clothing:'Clothes', npcclothes:'NPC clothes'}[cat]); } }
  }
  force('csOld'); await settle();
  check(app() && OLD.size > 40, 'Studio, nothing lost: the old pages are read (' + OLD.size + ' functions)');
  // ---- the studio: every category, every kind, both characters
  const NEW = new Map();
  for (const n of [0, 1]) {
    force('csWho', {who:n}); await settle();
    const cats = QA('#sto-cats .sto-cat').map(b=>b.attrs['data-cat']);
    for (const c of cats) { force('csGo', {cat:c}); await settle(); grab(app(), NEW, c);
      const kinds = QA('#sto-khead .sto-kind').map(b=>({a:b.attrs['data-action'], d:Object.fromEntries(Object.entries(b.attrs).filter(([k])=>k.startsWith('data-') && k !== 'data-action').map(([k, v])=>[k.slice(5), v])), name:(b.textContent || '').trim()}));
      for (const k of kinds) { if (!k.a || k.a === 'csPk') continue; force(k.a, k.d); await settle(); grab(app(), NEW, c + ' > ' + (k.d.slot || k.d.tab || k.d.to || k.d.lb || k.d.host || ''));
        if (k.a === 'csLb') { g.click('#lkb-close'); await settle(); } }
      if (c === 'outfits') for (const tab of ['looks', 'mine', 'make']) { force('csOz', {tab}); await settle(); grab(app(), NEW, 'outfits > ' + tab); } }
    force('csMore'); await settle(); grab(app(), NEW, 'More'); force('csMore'); await settle();
  }
  // the studio's own frame takes over a few: the same function under its own name there
  const SAME = {'a:lkbWho':'a:csWho', 'f:lkb-q':'f:cs-q', 'a:ozWho':'a:csWho', 'a:clWho':'a:csWho', 'a:nwWho':'a:csWho', 'a:ozTab':'a:csOz', 'a:lkbSlot':'a:csSlot', 'a:edCat':'a:csGo', 'a:lkbSec':'a:csGo', 'a:lkbMake':'a:csApply', 'a:lkbReview':'a:csApply', 'a:lkbShare':'a:csShare', 'a:ostPlace':'a:lkbGear', 'a:lkbUndo':'a:csUndo', 'a:lkbRedo':'a:csRedo'};
  // what the demo can't show and was seen live (FRAME's live try, 2026-12-23): the Clothes shop's "Wear it now" ticks in the studio come from
  // the figure's own wear data, which the demo has none of (live at 1600x1000: 13 of 13 rows have it)
  // Create's full screen (ostBig) is the studio figure's own Big view, which Stage3D draws on the figure (no figure in the demo; ONEFIG, 6272524d)
  const LIVE = {'f:pw':'shop (Wear it now; seen live: 13 of 13 rows)', 'a:ostBig':'the figure (its own Big view button, drawn by Stage3D)'};
  const rows = [...OLD].map(([k, from])=>{ const at = NEW.get(k) || (SAME[k] && NEW.get(SAME[k]) ? NEW.get(SAME[k]) + ' (as ' + SAME[k].slice(2) + ')' : '') || LIVE[k] || ''; return {fn:k.slice(2), kind:k[0] === 'a' ? 'button' : 'field', from, at}; });
  if (typeof report === 'function') report(rows);
  const lost = rows.filter(r=>!r.at);
  check(!lost.length, 'Studio, nothing lost: every function of the old pages is in the studio (' + (rows.length - lost.length) + '/' + rows.length + '); missing: ' + lost.map(r=>r.fn + ' [' + r.from + ']').join(', '));
};
