'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-24 SAME AS HIS: Custom Build's big list against the yardstick (testdata/custom-build/yardstick.json, made by tools/custom_build_yardstick.cjs
// from XENO's page files; his permission of 2026-12-23, credit in NOTICE.md and README.md). The owner: "our list = his list".
//   node ui/selftest.sameashis.cjs [--who 0|1] [--max N] [--json <file>]
// Our list is read the way the page reads it: engine/others/allparts.json as engine/allparts.py parts(adult=False) sends it, through ui/npc-data.js
// (NpcData.parts and NpcData.fits, the 18+ switch off, no "other body types"). For the woman and for the man it must have his sections in his order,
// in each his categories in his order, and in each his cards in his order: the same card text, the same ids in the same order, the same start variant
// (ours: card.start when the list carries one, else its first id). Left out on purpose (LEFT_OUT below, each with its reason) is not counted.
// Every other difference fails and is named. Without the yardstick (a copy without test data) the test says so in one line and ends with 0.
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.join(__dirname, '..');
const YARD = path.join(ROOT, 'testdata', 'custom-build', 'yardstick.json'), LIST = path.join(ROOT, 'engine', 'others', 'allparts.json');
// 2026-12-24 (L): the FIXED list of his codes that nobody has the game's drawing record of (5,391, tools/gen_allparts.py 'his codes that cannot go on'):
// they can't go into a save (never an invented record), so they are taken out of his cards before the comparison; a card left with none is left out
const NO_RECORD = path.join(ROOT, 'testdata', 'custom-build', 'no-record.json');
// and the FIXED list of his pictures that are the very same picture as another file of his (tools/parts_pictures.py keeps one file of the two)
const SAME_PIC = path.join(ROOT, 'testdata', 'custom-build', 'same-picture.json');
// 2026-12-25 (the owner: "add them all"): what came to our list later, another FIXED list of codes: such a colour or card may stand beside his; every one of the yardstick must
// still be there, in his order, start with the same version and show the same picture
const LATER = path.join(ROOT, 'testdata', 'custom-build', 'added-2026-12-25.json');
// a card with a name of the owner's own wish (2026-12-25: "the Chrome genes ... I can't find it")
const NAMED = {pantsjeans_mr1_011_loose_mw_long_full: 'Chrome Hearts jeans (black crosses)'};
const BASE = '44e21c90';
// his section titles -> our group keys (tools/gen_allparts.py SECTION)
const SECTION = {'Head': 'head', 'Masks & headgear': 'masks', 'Bodies & monsters': 'monsters', 'Tops': 'tops', 'Bottoms & feet': 'bottoms', 'Armour & gear': 'gear',
  'Hands & jewellery': 'hands', 'Battle damage': 'damage', 'Animal parts (experimental)': 'animals', 'Animal parts': 'animals', 'Body hair': 'bodyhair'};
// WHAT IS LEFT OUT ON PURPOSE: [test on his card (file name, category), why]. Keep it short; each line is a rule of the owner's.
const LEFT_OUT = [
  [c => c.cat === 'Adult body parts', 'bare body parts: never a bare figure (rule 9)'],
  [c => /bodygenitals|bodynipples|bodyhairgenitals|genitalhair|pasties|_teat_/.test(c.file), 'bare body part: never a bare figure (rule 9)'],
  [c => /^brabondage|^costumebondage|^masksnovelty_mr1_(?:044|067)|^gogglesnovelty_mr1_000|^glovesnovelty_mr1_003/.test(c.file), 'bondage piece: left out for good'],
  [c => /^invisible_|_invisible_/.test(c.file), 'see-through piece: never a bare figure (rule 9)'],
  [c => /^bodypiercingsmulti|^piercingsmulti_\w+_026_combo_c|^scupperaccsgeneric_mr1_004/.test(c.file), 'piece on bare skin: left out for good'],
  [c => /gstring|thong|lingerie/.test(c.file), 'behind our 18+ switch (off at every start, rule 9)'],
];
const PICS = path.join(ROOT, 'engine', 'rims', 'parts');
let picFiles = null;
const DRAWN = path.join(ROOT, 'engine', 'rims', 'drawn');      // (or our own figure's picture of the version it starts with)
const havePic = pic => (picFiles || (picFiles = new Set([PICS, DRAWN].flatMap(d => (fs.existsSync(d) ? fs.readdirSync(d) : []))))).has(pic + '.webp') || !fs.existsSync(PICS);
const code = (id, state) => (!state || state === BASE ? id : id + ':' + state);

function ours() {
  const doc = JSON.parse(fs.readFileSync(LIST, 'utf8')), D = doc.names || doc;
  // engine/allparts.py parts(adult=False): the places (their game slots without the wardrobe words: the page's order does not need them), the word tables, the cards
  const answer = {trial: true, places: D.PLACES.map(([key, sec, label, cats]) => [key, sec, label, cats.map(c => [c, '', ''])]), states: D.STATES, maps: D.MAPS, tones: D.TONES, names: D.NAMES,
    cards: D.CARDS.map((c, i) => [i, ...c]).filter(c => !(c[6] & 1)), adult: D.CARDS.filter(c => c[5] & 1).length};
  const window = {NpcDemo: {all_parts: () => answer}};
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, 'ui', 'npc-data.js'), 'utf8'), {window, console, Map, Set, Promise, JSON, Date});
  return new Promise((ok, bad) => {
    const t = setTimeout(() => bad(new Error('ui/npc-data.js did not answer parts() in 5 s')), 5000);
    const done = P => { clearTimeout(t); ok({P, fits: window.NpcData.fits, text: window.NpcData.text, raw: D}); };
    const h = {MOCK: true, render: () => { const P = window.NpcData.parts(h); if (P) done(P); }};
    const P = window.NpcData.parts(h);
    if (P) done(P);
  });
}

// 2026-12-24 NO DEAD ENDS: the versions no save takes for this character unless it has the piece (CLOSED, engine/anywear.py closed(): a mission's own ...). A card whose
// first version on his page is one of these starts with the next one that goes on: at most as many cards as MOVED, each named
function shutOf(D, n) {
  const out = new Set();
  for (const [i, ...ks] of D.CLOSED?.[n] || []) { const v = D.CARDS[i][8]; for (const k of ks.length ? ks : Array.from({length: v.length / 6}, (_, j) => j)) out.add(code(v[k * 6].toString(16).padStart(8, '0'), D.STATES[v[k * 6 + 1]])); }
  return out;
}
const MOVED = 14;
function compare(yard, O, n, max, none = new Set(), same = new Map(), files = null, later = new Set()) {
  const shut = O.raw ? shutOf(O.raw, n) : new Set(), moved = [];
  const errs = [], left = [], say = (kind, text) => errs.push([kind, text]);
  // his: sections, categories, cards (left out on purpose taken away first)
  const his = [];
  for (const [sec, cats] of yard.who[n]) for (const [cat, count, cards] of cats) {
    const keep = [];
    for (const [name, file, start, ids, art] of cards) {
      const why = LEFT_OUT.find(([t]) => t({cat, file}));
      const all = ids.split(' '), ok = all.filter(x => !none.has(x));
      if (why) left.push([cat, name, why[1]]);
      else if (!ok.length) left.push([cat, name, 'no version with a game record (no-record.json)']);
      else keep.push({name, file, art, start: none.has(start) ? null : start, ids: ok});   // (his start without a record: ours may start with another one)
    }
    if (keep.length) his.push({sec, key: SECTION[sec] || '?' + sec, cat, count: keep.length, shown: count, cards: keep});
  }
  // ours: the places in their order, each with the cards that are this character's (NpcData.fits), in the list's order
  const mine = [];
  O.P.places.forEach((pl, at) => {
    const cards = O.P.cards.filter(c => c.place === at && !(c.flags & 4) && O.fits(c, n, false));   // (flag 4: never on the shelf, as on the page)
    // (what came later is taken away before the comparison; a card of only later versions is counted, not compared)
    if (cards.length) mine.push({key: pl.sec, cat: pl.label, cards: cards.map(c => ({name: O.text ? O.text(c) : c.label, art: c.pic ? code(c.pic.slice(0, 8), c.pic.slice(8)) : '', pic: c.pic || '', file: c.model, start: typeof c.start === 'string' ? c.start : (x => code(x.id, x.state))(c.codes[c.start] || c.codes[0]), ids: c.codes.map(x => code(x.id, x.state))}))});
  });
  const drawnToo = files ? mine.flatMap(M => M.cards.filter(m => !m.pic || !(files(m.pic) || files(m.start.replace(':', '') + (m.start.length > 8 ? '' : BASE)))).map(m => `${M.cat} "${m.name}" ${m.pic || 'none'}`)) : [];   // (every card has its picture file: never an empty box)
  if (drawnToo.length) say('picture file', `${drawnToo.length} cards without a picture, e.g. ${drawnToo.slice(0, max).join('; ')}`);
  let newCards = 0, newIds = 0;
  for (const M of mine) M.cards = M.cards.filter(m => { const old = m.ids.filter(x => !later.has(x)); newIds += m.ids.length - old.length; m.ids = old; if (!old.length) newCards++; return old.length > 0; });
  // 1. the sections, in order
  const order = list => list.reduce((a, x) => (a[a.length - 1] === x.key ? a : [...a, x.key]), []);
  const hs = order(his), ms = order(mine);
  if (hs.join() !== ms.join()) say('sections', `his ${hs.join(' > ')} | ours ${ms.join(' > ')}`);
  // 2. the categories, in order, in each section
  for (const key of new Set([...hs, ...ms])) {
    const a = his.filter(x => x.key === key).map(x => x.cat), b = mine.filter(x => x.key === key).map(x => x.cat);
    for (const c of a) if (!b.includes(c)) say('category missing', `${key}: "${c}" (his ${his.find(x => x.cat === c && x.key === key).count} cards) is not in our list`);
    for (const c of b) if (!a.includes(c)) say('category extra', `${key}: "${c}" (${mine.find(x => x.cat === c && x.key === key).cards.length} cards) is not on his page`);
    const both = a.filter(c => b.includes(c)), ob = b.filter(c => a.includes(c));
    if (both.join('|') !== ob.join('|')) say('category order', `${key}: his ${both.join(', ')} | ours ${ob.join(', ')}`);
  }
  // 3. the cards of each category
  for (const H of his) {
    const M = mine.find(x => x.key === H.key && x.cat === H.cat);
    if (!M) continue;
    // a card is its model; a model with a card for each variant (the faces) is model + its one id
    const twice = l => l.filter((c, i) => l.findIndex(x => x.file === c.file) !== i).map(c => c.file);
    const many = new Set([...twice(H.cards), ...twice(M.cards)]), head = many.size > 0;
    const k = c => c.file + (many.has(c.file) ? '|' + c.ids[0] : '');
    const mk = new Map(M.cards.map(c => [k(c), c])), hk = new Set(H.cards.map(k));
    const where = `${H.key} / ${H.cat}`;
    const miss = H.cards.filter(c => !mk.has(k(c))), extra = M.cards.filter(c => !hk.has(k(c)));
    if (H.cards.length !== M.cards.length) say('count', `${where}: his ${H.cards.length}${H.shown !== H.cards.length ? ' (his rail ' + H.shown + ')' : ''}, ours ${M.cards.length}`);
    if (miss.length) say('card missing', `${where}: ${miss.length} of his cards not in ours, e.g. ${miss.slice(0, max).map(c => `"${c.name}" ${c.file}`).join('; ')}`);
    if (extra.length) say('card extra', `${where}: ${extra.length} cards not on his page, e.g. ${extra.slice(0, max).map(c => `"${c.name}" ${c.file}`).join('; ')}`);
    const a = H.cards.filter(c => mk.has(k(c))), b = M.cards.filter(c => hk.has(k(c)));
    const firstOff = a.findIndex((c, i) => k(c) !== k(b[i]));
    if (firstOff >= 0) say('card order', `${where}: from card ${firstOff + 1} on: his "${a[firstOff].name}" (${a[firstOff].file}), ours "${b[firstOff].name}" (${b[firstOff].file})`);
    const names = [], ids = [], starts = [], pics = [];
    for (const c of a) {
      const m = mk.get(k(c));
      if (m.name !== c.name && m.name !== NAMED[c.file]) names.push(`his "${c.name}" ours "${m.name}"`);
      if (m.ids.join(' ') !== c.ids.join(' ')) {
        const set = new Set(m.ids), lost = c.ids.filter(x => !set.has(x)), plus = m.ids.filter(x => !c.ids.includes(x));
        ids.push(`"${c.name}": his ${c.ids.length}, ours ${m.ids.length}` + (lost.length ? `, missing ${lost.slice(0, 3).join(' ')}` : '') + (plus.length ? `, extra ${plus.slice(0, 3).join(' ')}` : '') + (!lost.length && !plus.length ? ', other order' : ''));
      }
      if (c.art !== undefined && m.art !== (same.get(c.art) || c.art || '')) pics.push(`"${c.name}": his ${c.art || 'hanger'}, ours ${m.art || 'none'}`);   // (the picture: his very file)
      if (!head && c.start !== null && m.start !== c.start && shut.has(c.start) && !shut.has(m.start)) moved.push(`${where} "${c.name}"`);
      else if (!head && c.start !== null && m.start !== c.start) starts.push(`"${c.name}": his ${c.start}, ours ${m.start}`);
    }
    if (names.length) say('card text', `${where}: ${names.length} cards, e.g. ${names.slice(0, max).join('; ')}`);
    if (ids.length) say('card ids', `${where}: ${ids.length} cards, e.g. ${ids.slice(0, max).join('; ')}`);
    if (pics.length) say('picture', `${where}: ${pics.length} cards, e.g. ${pics.slice(0, max).join('; ')}`);
    if (starts.length) say('start variant', `${where}: ${starts.length} cards, e.g. ${starts.slice(0, max).join('; ')}`);
  }
  if (moved.length > MOVED) say('start variant', `${moved.length} cards start with another version than his because his can't go into a save (at most ${MOVED}): ${moved.join('; ')}`);
  return {errs, left, his, mine, moved, newCards, newIds};
}

// the comparison itself is checked first: the yardstick against itself has no difference, and a list with two cards swapped, a card text changed,
// one id gone and one category gone is caught in each of these four ways
function selfCheck(yard) {
  const as = (n, spoil) => {
    const places = [], cards = [];
    for (const [sec, cats] of yard.who[n]) for (const [cat, , list] of cats) {
      places.push({key: 'x', sec: SECTION[sec], label: cat});
      for (const [name, file, start, ids, art] of list) cards.push({place: places.length - 1, label: name, model: file, start, pic: art ? art.slice(0, 8) + (art.slice(9) || BASE) : '', codes: ids.split(' ').map(x => ({id: x.slice(0, 8), state: x.slice(9) || BASE}))});
    }
    spoil?.(places, cards);
    return {P: {places, cards}, fits: () => true};
  };
  const kinds = n => new Set(compare(yard, as(n, (pl, c) => { [c[10], c[11]] = [c[11], c[10]]; c[20].label += ' x'; c[30].pic = 'deadbeef' + BASE; c.find(x => x.codes.length > 2).codes.pop(); c.splice(0, c.length, ...c.filter(x => x.place !== pl.length - 1)); }), n, 1).errs.map(e => e[0]));
  const bad = [0, 1].flatMap(n => [compare(yard, as(n), n, 1).errs.length ? `the yardstick of ${n ? 'the man' : 'the woman'} against itself has differences` : '',
    ...['card order', 'card text', 'card ids', 'category missing', 'picture'].filter(k => !kinds(n).has(k)).map(k => `a spoilt list of ${n ? 'the man' : 'the woman'} is not caught as "${k}"`)]).filter(Boolean);
  return bad;
}

async function main() {
  const arg = (name, d) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : d; };
  if (!fs.existsSync(YARD)) { console.log('sameashis: testdata/custom-build/yardstick.json is not here (a copy without test data): skipped'); return 0; }
  if (!fs.existsSync(LIST)) { console.log('sameashis: FAIL engine/others/allparts.json is not here: the big list is missing'); return 1; }
  const yard = JSON.parse(fs.readFileSync(YARD, 'utf8')), O = await ours(), max = Number(arg('--max', 3)), only = arg('--who', null);
  if (!fs.existsSync(NO_RECORD)) { console.log('sameashis: FAIL testdata/custom-build/no-record.json is not here'); return 1; }
  const none = new Set(JSON.parse(fs.readFileSync(NO_RECORD, 'utf8')).codes), same = new Map(fs.existsSync(SAME_PIC) ? JSON.parse(fs.readFileSync(SAME_PIC, 'utf8')).same : []);
  if (!fs.existsSync(LATER)) { console.log('sameashis: FAIL testdata/custom-build/added-2026-12-25.json is not here'); return 1; }
  const later = new Set(JSON.parse(fs.readFileSync(LATER, 'utf8')).codes), in24 = yard.who.flatMap(w => w.flatMap(([, cats]) => cats.flatMap(([, , cards]) => cards.flatMap(c => c[3].split(' '))))).find(x => later.has(x));
  if (in24) { console.log('sameashis: FAIL the test itself: ' + in24 + ' is on the yardstick and on the list of what came later'); return 1; }
  for (const x of none) later.add(x);      // (without a record then, with one now: they came later too)
  const broken = selfCheck(yard);
  if (broken.length) { for (const b of broken) console.log('sameashis: FAIL the test itself: ' + b); return 1; }
  console.log(`sameashis: the comparison checked (the yardstick of his page ${yard.version || ''} made ${yard.made}: against itself 0 differences, a spoilt copy caught 5 ways)`);
  let bad = 0; const report = {};
  for (const n of only === null ? [0, 1] : [Number(only)]) {
    const who = n ? 'man' : 'woman', R = compare(yard, O, n, max, none, same, havePic, later);
    const cards = R.his.reduce((a, x) => a + x.cards.length, 0), mineN = R.mine.reduce((a, x) => a + x.cards.length, 0);
    console.log(`sameashis ${who}: his ${R.his.length} categories / ${cards} cards, ours ${R.mine.length} / ${mineN}; left out on purpose ${R.left.length}` +
      (R.left.length ? ' (' + [...new Set(R.left.map(x => x[2]))].join('; ') + ')' : '') + `; came later ${R.newIds} colours, ${R.newCards} cards; differences ${R.errs.length}`);
    const kinds = {};
    for (const [kind] of R.errs) kinds[kind] = (kinds[kind] || 0) + 1;
    if (R.errs.length) console.log('  by kind: ' + Object.entries(kinds).map(([k, v]) => `${k} ${v}`).join(', '));
    for (const [kind, text] of R.errs) console.log(`  FAIL ${who} ${kind}: ${text}`);
    bad += R.errs.length;
    report[who] = {errors: R.errs, leftOut: R.left};
  }
  const out = arg('--json', null);
  if (out) fs.writeFileSync(out, JSON.stringify(report, null, 1));
  console.log(bad ? `sameashis: FAILED, ${bad} differences from his page` : 'sameashis: PASS, our list is his list (woman and man)');
  return bad ? 1 : 0;
}
if (require.main === module) main().then(code => { process.exitCode = code; }, e => { console.log('sameashis: FAIL ' + (e && e.stack || e)); process.exitCode = 1; });
module.exports = {compare, ours, LEFT_OUT};
