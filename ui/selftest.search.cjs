'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 The one search (ui/search-words.js, ui/search-names.js): its own checks. ui/selftest.cjs calls them:
// const searchWordsChecks = () => require('./selftest.search.cjs')({check}); alone: node ui/selftest.search.cjs [-v] (prints every phrase).
// THE TEST IS WHAT PLAYERS WROTE: PHRASES (testdata/search/phrases.json) are words of real posts of the Discord forum (read 2026-12-14..22, post ids in the
// last column; no player names) and of our notes, each with the piece, group or person that must come up. Each is searched in the
// lists the page searches (testdata/search/corpus.json: what the safe box's page held for test saves 5 and 6, made by the SEARCH
// helper's corpus.py), once the old way ("every word is inside the text", in the list's own order) and once with SearchWords.rank;
// a phrase counts when the right thing is among the first five cards. The numbers before and after are printed; the check holds the
// after-number to what was measured (a later change that loses phrases fails), and the old way to its number (the measure is honest).
// Then: the words of the ten languages, typing mistakes only when nothing else fits, the order of a result, codes, speed (30 ms).
const fs = require('fs'), path = require('path');
const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
// [phrase, who (l Lucia, j Jason), where (st: the studio's one search = the Look builder's, cs: Character Swap, ai: AI Detection's list,
//  nw: NPC clothes), what must come up (8 hex: a piece's code; p:id[|id]: a person; /re/: a card's name; cos:kind: a shop cosmetic), post]
// 2026-12-23 (PAPERS): the players' phrases live in testdata/search/phrases.json (PHRASES and STRANGER), test data like corpus.json:
// the public source has neither, and then this part says so in one line and the rest of the checks run.
const PLAYERS = (f => fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {PHRASES: [], STRANGER: [], missing: true})(path.join(__dirname, '..', 'testdata', 'search', 'phrases.json'));
const PHRASES = PLAYERS.PHRASES;
// basic words in the ten languages (not posts: the page's languages), each must find its kind in the studio's list
const WORDS10 = [['schwarze jacke', 'de', 'j', '/jacket|coat|blazer|bomber|windbreaker/'], ['chaqueta de cuero', 'es', 'j', '/leather/'], ['lunettes de soleil', 'fr', 'j', '/sunglasses|shades|aviator/'],
  ['óculos', 'pt-BR', 'l', '/glasses|shades|sunglasses|goggles/'], ['кроссовки', 'ru', 'j', '/sneakers|trainers|runners|high tops/'], ['帽子', 'zh', 'j', '/hat|cap|beanie/'], ['手套', 'zh-TW', 'l', '/gloves/'],
  ['黒い手袋', 'ja', 'j', '/gloves/'], ['청바지', 'ko', 'j', '/jeans|denim/'], ['gorra roja', 'es', 'l', '/cap|hat/'], ['Halskette', 'de', 'l', '/necklace|chain|pendant|choker/'], ['ремень', 'ru', 'l', '/belt/'],
  ['bottes', 'fr', 'l', '/boot/'], ['camisa branca', 'pt-BR', 'j', '/shirt/'], ['イヤホン', 'ja', 'j', '/earbuds|earpiece|headphones/'], ['문신', 'ko', 'l', 'tat:any'], ['纹身', 'zh', 'l', 'tat:any'],
  ['Tätowierung Rücken', 'de', 'l', 'tat:back'], ['tatuaje brazo', 'es', 'j', 'tat:arm'], ['tatouage', 'fr', 'j', 'tat:any']];

// 2026-12-23 ten phrases a language, as players type them where the game's English word is used anyway or their own: names typed, plurals,
// without accents, other letters (not posts: SEARCH2's own list; each must find its thing in the first five cards the page shows)
const LANG10 = {
  en: [["hoodies", "j", "st", "/hoodie/"], ["sunglases", "j", "st", "/sunglasses|shades/"], ["swat vest", "j", "st", "/swat.*vest/"], ["Dook", "j", "cs", "p:dook"], ["Vicky’s", "l", "cs", "p:vicki"], ["tank tops", "l", "st", "/tank/"], ["sneakers", "j", "st", "/sneakers|trainers|runners/"], ["police boots", "j", "st", "/police.*boots/"], ["chrome hearts", "j", "st", "c3eec7e4"], ["bucket hats", "l", "st", "/bucket hat/"]],
  de: [["Lederjacke", "j", "st", "/leather/"], ["Sonnenbrillen", "j", "st", "/sunglasses|shades|aviator/"], ["Polizei Weste", "l", "st", "/police vest/"], ["schwarze Jeans", "j", "st", "/jeans/"], ["Mütze", "j", "st", "/cap|hat|beanie/"], ["Mutze", "j", "st", "/cap|hat|beanie/"], ["Turnschuhe", "l", "st", "/sneakers|trainers|runners/"], ["Hoodie", "j", "st", "/hoodie/"], ["Kette gold", "j", "st", "/chain/"], ["Badeanzug", "l", "st", "/swimsuit|bikini|one-piece/"]],
  fr: [["veste en cuir", "j", "st", "/leather/"], ["lunettes", "l", "st", "/glasses|shades|sunglasses/"], ["casquette", "j", "st", "/cap/"], ["baskets", "l", "st", "/sneakers|trainers|runners/"], ["jean noir", "j", "st", "/jeans/"], ["gilet police", "l", "st", "/police vest/"], ["sweat a capuche", "j", "st", "/hoodie/"], ["bottes", "j", "st", "/boot/"], ["collier", "l", "st", "/necklace|chain|choker|pendant/"], ["chapeau", "l", "st", "/hat|cap/"]],
  es: [["chaqueta de cuero", "j", "st", "/leather/"], ["gorras", "j", "st", "/cap/"], ["lentes de sol", "l", "st", "/sunglasses|shades/"], ["pantalon", "j", "st", "/pants|trousers|jeans|cargo|chinos/"], ["policia", "j", "st", "/police/"], ["zapatillas", "l", "st", "/sneakers|trainers|runners/"], ["sudadera", "j", "st", "/hoodie|sweatshirt/"], ["cadena", "j", "st", "/chain/"], ["botas", "l", "st", "/boot/"], ["vaqueros", "j", "st", "/jeans/"]],
  "pt-BR": [["jaqueta de couro", "j", "st", "/leather/"], ["oculos", "l", "st", "/glasses|shades|sunglasses/"], ["camiseta", "j", "st", "/t-shirt|tee|shirt/"], ["tenis", "l", "st", "/sneakers|trainers|runners/"], ["calca jeans", "j", "st", "/jeans/"], ["policia", "j", "st", "/police/"], ["moletom", "j", "st", "/hoodie|sweatshirt/"], ["corrente", "j", "st", "/chain/"], ["botas", "l", "st", "/boot/"], ["bermuda", "j", "st", "/shorts/"]],
  ru: [["кожаная куртка", "j", "st", "/leather/"], ["очки", "l", "st", "/glasses|shades|sunglasses/"], ["кепка", "j", "st", "/cap/"], ["кроссовки", "l", "st", "/sneakers|trainers|runners|high tops/"], ["джинсы", "j", "st", "/jeans/"], ["полиция", "j", "st", "/police/"], ["худи", "j", "st", "/hoodie/"], ["цепь", "j", "st", "/chain/"], ["ботинки", "l", "st", "/boot/"], ["шорты", "j", "st", "/shorts/"]],
  ja: [["レザージャケット", "j", "st", "/leather/"], ["サングラス", "l", "st", "/sunglasses|shades/"], ["キャップ", "j", "st", "/cap/"], ["スニーカー", "l", "st", "/sneakers|trainers|runners/"], ["ジーンズ", "j", "st", "/jeans/"], ["警察", "j", "st", "/police/"], ["パーカー", "j", "st", "/hoodie/"], ["ネックレス", "l", "st", "/necklace|chain|choker|pendant/"], ["ブーツ", "l", "st", "/boot/"], ["ショートパンツ", "j", "st", "/shorts/"]],
  ko: [["가죽 재킷", "j", "st", "/leather/"], ["선글라스", "l", "st", "/sunglasses|shades/"], ["모자", "j", "st", "/cap|hat|beanie/"], ["운동화", "l", "st", "/sneakers|trainers|runners/"], ["청바지", "j", "st", "/jeans/"], ["경찰", "j", "st", "/police/"], ["후드티", "j", "st", "/hoodie/"], ["목걸이", "l", "st", "/necklace|chain|choker|pendant/"], ["부츠", "l", "st", "/boot/"], ["반바지", "j", "st", "/shorts/"]],
  zh: [["皮夹克", "j", "st", "/leather/"], ["墨镜", "l", "st", "/sunglasses|shades/"], ["帽子", "j", "st", "/cap|hat|beanie/"], ["运动鞋", "l", "st", "/sneakers|trainers|runners/"], ["牛仔裤", "j", "st", "/jeans/"], ["警察", "j", "st", "/police/"], ["连帽衫", "j", "st", "/hoodie/"], ["项链", "l", "st", "/necklace|chain|choker|pendant/"], ["靴子", "l", "st", "/boot/"], ["短裤", "j", "st", "/shorts/"]],
  "zh-TW": [["皮夾克", "j", "st", "/leather/"], ["墨鏡", "l", "st", "/sunglasses|shades/"], ["帽子", "j", "st", "/cap|hat|beanie/"], ["運動鞋", "l", "st", "/sneakers|trainers|runners/"], ["牛仔褲", "j", "st", "/jeans/"], ["警察", "j", "st", "/police/"], ["連帽衫", "j", "st", "/hoodie/"], ["項鍊", "l", "st", "/necklace|chain|choker|pendant/"], ["靴子", "l", "st", "/boot/"], ["短褲", "j", "st", "/shorts/"]],
};
// 2026-12-23 ROUND5: hair and beards by the names players use (dreads, braids, stache ...), 25 in English and 5 in other languages:
// [words, who, the right thing: hair:/beard: and its name]. Each must find it in the first five cards the page shows
const HAIR25 = [["dreads", "j", "hair:wicks|locs|dread|freeform|barrel"], ["dreadlocks", "j", "hair:wicks|locs|dread|freeform|barrel"], ["locs", "j", "hair:locs"], ["wicks", "j", "hair:wicks"], ["braids", "j", "hair:braid|cornrow|plait"], ["cornrows", "j", "hair:cornrow"], ["plaits", "j", "hair:plait"], ["afro", "j", "hair:afro"], ["mohawk", "j", "hair:mohawk"], ["fade", "j", "hair:fade|taper"], ["buzz cut", "j", "hair:buzz"], ["mullet", "j", "hair:mullet"], ["moustache", "j", "beard:moustache"], ["mustache", "j", "beard:moustache"], ["stache", "j", "beard:moustache"], ["goatee", "j", "beard:goatee"], ["sideburns", "j", "beard:mutton"], ["mutton chops", "j", "beard:mutton"], ["stubble", "j", "beard:stubble"], ["braids", "l", "hair:braid|cornrow"], ["afro", "l", "hair:afro"], ["bun", "l", "hair:bun"], ["cornrows", "l", "hair:cornrow"], ["buzz cut", "l", "hair:buzz"], ["thick wicks", "j", "hair:thick wicks"], ["trenzas", "l", "hair:braid|cornrow"], ["Zöpfe", "l", "hair:braid|cornrow"], ["усы", "j", "beard:moustache"], ["ドレッド", "j", "hair:wicks|locs|dread|freeform|barrel"], ["콧수염", "j", "beard:moustache"]];
// 2026-12-23 USERTEST2 Q2: a colour or pattern word finds the piece in that colour and its card SHOWS that colour ("camo trousers": Hunting
// Cargos in Forest Camo). [words, who, tone:kind:colour]; first five cards the page shows, measured before (no colour shown) and after
const COLOUR20 = [["camo trousers", "j", "tone:cargo|pants|trousers:camo"], ["red jacket", "j", "tone:jacket:red"], ["black boots", "j", "tone:boot:black"], ["white sneakers", "j", "tone:sneaker|trainer|runner:white"], ["camo shorts", "j", "tone:shorts:camo"], ["leopard print", "l", "tone:.:leopard"], ["black leather jacket", "j", "tone:leather.*jacket|jacket:black"], ["blue jeans", "j", "tone:jeans:blue"], ["green hoodie", "j", "tone:hoodie:green"], ["pink top", "l", "tone:top|tee|shirt:pink"], ["white tank top", "l", "tone:tank:white"], ["gold chain", "j", "tone:chain:gold"], ["red cap", "j", "tone:cap:red"], ["black cap", "l", "tone:cap:black"], ["grey hoodie", "j", "tone:hoodie:gr[ae]y"], ["navy shorts", "j", "tone:shorts:navy"], ["brown boots", "j", "tone:boot:brown"], ["khaki cargos", "j", "tone:cargo:khaki"], ["purple dress", "l", "tone:dress:purple"], ["olive jacket", "j", "tone:jacket:olive"]];
// 2026-12-23 ROUND4: 60 searches as a stranger would type them, from the Discord posts nobody used yet (reports\DISCORD3-codes.json and its
// OUTFIT posts, Dec 20-23): [words, who, list (st shelf, cs Character Swap, oz ready-made outfits), the right thing]. Measured: the first card the
// page shows right, or in the first five. 10 of them ask for what no list has (short locs, curly afro, Lavinia, the biker vest code ...)
const STRANGER = PLAYERS.STRANGER;     // 2026-12-23: in testdata/search/phrases.json (players' words: not in the public source)
function load() {
  const f = path.join(__dirname, '..', 'testdata', 'search', 'corpus.json');
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : null;
}
// the cards of each list, in the list's own order, with the text the old search looked through and what SearchWords gets
function lists(C, who) {
  const TT = {head:'Head & neck', torso:'Chest & stomach', back:'Back', larm:'Left arm', rarm:'Right arm', lleg:'Left leg', rleg:'Right leg', legs:'Both legs', '':'Place not known'};
  const KL = {makeup:'Make-up', teeth:'Teeth', nails:'Nails', toenails:'Toenails', piercings:'Piercings'}, HL = {style:'Hair', beard:'Beards', brows:'Brows', lashes:'Lashes', colour:'Hair colour'};
  const SLOT = {masks:'Masks', hats:'Hats', glasses:'Glasses', tops:'Tops', jackets:'Jackets', full:'Dresses and jumpsuits', bottoms:'Bottoms', shoes:'Shoes', jewellery:'Jewellery', gloves:'Gloves', other:'Gear', under:'Underwear', bags:'Bags'};
  // what the hooks give SearchWords: the card's name, its old search text, its codes, and its slot and section (look-builder.js shelfList)
  // (2026-12-23: a person's sure and seen, for Character Swap's closed "Not checked yet" tab; a clothes card's costume mark, for the shelf's order)
  const people = C.people[who].map(([id, name, aka, kind, sure, seen])=>({kind:'p', id, name, old:`${name} ${aka} ${kind}`, text:`${name} ${aka} ${kind}`, codes:id, slot:'Characters Head', loose:sure === '' && !seen}));
  const hair = C.hair[who].map(([k, name, id])=>({kind:'h', id, name, old:`${name} ${HL[k] || k}`, text:name, codes:id, slot:(HL[k] || k) + ' Head', hk:k === 'beard' ? 'beard' : k === 'style' ? 'hair' : k}));
  // 2026-12-23 hair and beards of other characters with their own names (look_parts e.called: "Thick Wicks · San4San and 1 other"), as the Hair
  // and Beards slots offer them (look-builder.js lpFind, LookParts.title)
  const hairs = (C.hairs?.[who] || []).map(([id, kind, called, names])=>{ const nm = names[0] || id, base = called ? (called.includes(nm) ? called : `${called} · ${nm}`) : `${nm}’s ${kind}`;
    return {kind:'lh', id, hk:kind, called, names, name:names.length > 2 ? `${base} and ${names.length - 1} others` : names.length > 1 ? `${base} and 1 other` : base, old:'', text:`${called} ${names.join(' ')}`, codes:'', slot:(kind === 'beard' ? 'Beards' : 'Hair') + ' Head'}; });
  const cos = C.cos[who].map(([k, name, group, id])=>({kind:'c', ck:k, id, name, old:`${name} ${group} ${KL[k] || k}`, text:`${name} ${group}`, codes:id, slot:KL[k] || k}));
  const order = Object.keys(SLOT), clothes = C.clothes[who].map(([name, sub, cat, wordsT, by, v], i)=>{ const find = [name, sub, ...(wordsT ? [wordsT] : []), by.replace(/ \| /g, ' '), ...v.map(x=>x[1])].join(' ');
    return {kind:'w', name, ids:v.map(x=>x[0]), cat, i, old:find + ' ' + (SLOT[cat] || cat), text:find + ' ' + (C.clothes[who][i][7] || ''), codes:v.map(x=>x[0]).join(' '), slot:`${SLOT[cat] || cat} ${sub}`, costume:!!v[0]?.[2],
      own:[sub, wordsT, C.clothes[who][i][7] || '', ...v.map(x=>x[1])].join(' '), tones:v.map(x=>x[1] || ''), tone:v[0]?.[1] || ''}; })   // (Round 5: its own kind, "jeans", "shorts", as look-builder.js SW_HOW kind)
    .sort((a, b)=>(order.indexOf(a.cat) + 1 || 99) - (order.indexOf(b.cat) + 1 || 99) || a.i - b.i);
  // (2026-12-23 look-builder.js twins(): cards of one slot with the same name say their colour, "Ankle Strap Stilettos · Gold")
  { const key = c => c.cat + '\u0001' + c.name.toLowerCase(), by = new Map(); for (const c of clothes) by.set(key(c), (by.get(key(c)) || 0) + 1);
    const tone = c => String(C.clothes[who][c.i][5].find(x=>x[1])?.[1] || '').split(',')[0].trim(), many = new Map(), seen = new Map();
    for (const c of clothes) if (by.get(key(c)) > 1) { const y = key(c) + '\u0001' + tone(c).toLowerCase(); many.set(y, (many.get(y) || 0) + 1); }
    for (const c of clothes) if (by.get(key(c)) > 1) { const tn = tone(c), y = key(c) + '\u0001' + tn.toLowerCase(), i = (seen.get(y) || 0) + 1; seen.set(y, i); c.name = `${c.name} · ${tn && many.get(y) < 2 ? tn : (tn ? tn + ' ' : '') + '#' + i}`; } }
  const tats = C.tats[who].map(([name, zone, id])=>({kind:'t', zone, id, name, old:`${name} ${TT[zone] || TT['']}`, text:name, codes:id, slot:`${TT[zone] || TT['']} Tattoos and skin`}));
  // the studio's one search (the Look builder's): the rail's order, from the head down: faces, hair, face cosmetics, clothes, hand cosmetics, tattoos
  // 2026-12-23 the tattoos and make-up of other characters (look_parts, one card a set and one a piece), at the end of the rail: their words
  // as the page gives them to the search (ui/search-all.js partText, English words; the old search had no such cards: old '')
  const lpH = {t:k=>global.window?.UI_COPY?.en?.[k] || ''};
  const lp = (C.parts?.[who] || []).map(([id, kind, what, names, kits, parts, zones])=>{ const e = {id, kind, what, names, kits:Array(kits).fill(''), parts, zones};
    const U = global.window?.UI_COPY?.en || {}, fill = (k, v) => String(U[k] || '').replace(/\{(\w+)\}/g, (x, y)=>v[y] ?? x), part = kits === 1 && /^[a-z]+$/.test(parts[0] || '') ? U['lpP_' + parts[0]] || '' : '';
    const base = part ? fill(what === 'tattoo' ? 'lpOneTattoo' : 'lpOne', {name:names[0], part}) : fill('lpOf' + ({makeup:'makeup', tattoo:'tattoos'}[what] || 'marks'), {name:names[0]});   // (look-parts.js title())
    return {kind:'lp', id, what, parts, names, name:names.length > 1 ? fill('lpOthers', {what:base, n:names.length - 1}) : base, old:'', text:names.join(' '), codes:'', zones, slot:global.window?.SearchAll?.partText?.(lpH, e) || ''}; });
  const st = [...people, ...hair, ...hairs, ...cos.filter(c=>c.ck === 'makeup' || c.ck === 'teeth'), ...clothes, ...cos.filter(c=>c.ck !== 'makeup' && c.ck !== 'teeth'), ...tats, ...lp];
  // (Character Swap reads a look's id words too since 2026-12-23, characters.js also(): "Hitmen" finds the card 'hitman')
  const cs = people.map(p=>({...p, old:`${p.name} ${C.people[who].find(x=>x[0] === p.id)[2]}`, text:`${C.people[who].find(x=>x[0] === p.id)[2]} ${p.id.replace(/_/g, ' ')}`, slot:''}));
  const ai = C.find[who].map(([id, name, w, part])=>({kind:'p', id, name, old:w, text:w, codes:id, words:w, slot:''}));
  const nw = C.npcwear[who].map(([kit, name, wearers, slot, group])=>({kind:'w', name, ids:[kit], old:[name, kit, wearers.replace(/ \| /g, ' '), slot, group].join(' '), text:[kit, wearers].join(' '), codes:kit, slot:`${slot} ${group}`}));
  // 2026-12-23 the ready-made outfits of the Outfits page (testdata: engine neon_outfits.outfit_list of test save 5, what ui/outfits.js model() reads)
  const oz = (C.outfits?.[who] || []).map(([id, name, words, group, ids])=>({kind:'o', id, name, ids, text:words, codes:'', slot:group}));
  return {st, cs, ai, nw, oz};
}
const plain = s => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, '').toLowerCase();
// the old searches, as they were in each file before 2026-12-22: look-builder.js hit() (OutfitCatalog.norm, every word inside), characters.js
// (plain, every word inside name + aka), npc_find.find (every word starts a word of its words, the name first), npcwear.js hits()
function oldHits(where, list, q) {
  if (where === 'ai') {
    const f = plain(q).replace(/[()\-,./#&:_"]/g, ' ').split(/\s+/).filter(Boolean), fq = f.join(' ');
    return list.filter(r=>f.every(x=>(' ' + r.words).includes(' ' + x))).map((r, i)=>[r, i, (' ' + r.name.toLowerCase()) === ' ' + fq ? 0 : plain(r.name).startsWith(fq) ? 1 : f.every(x=>(' ' + plain(r.name)).includes(' ' + x)) ? 2 : 3])
      .sort((a, b)=>a[2] - b[2] || a[1] - b[1]).map(x=>x[0]);
  }
  const N = s => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/ß/g, 'ss').replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim();
  if (where === 'st') { const w = N(q).split(' ').filter(Boolean); return list.filter(c=>{ const t = ' ' + N(c.old); return w.every(x=>t.includes(x)); }); }
  if (where === 'cs') { const w = plain(q).split(/\s+/).filter(Boolean); return list.filter(l=>w.every(x=>plain(l.old).includes(x))); }
  const w = String(q).toLowerCase().split(/\s+/).map(x=>x.replace(/^0x/, '')).filter(Boolean);
  return list.filter(p=>w.every(x=>p.old.toLowerCase().includes(x)));
}
const HOW = {name:c=>c.name, text:c=>c.text, codes:c=>c.codes, kind:c=>c.slot};
// 2026-12-23 what the page then shows of the ranked hits, in its order: the studio's shelf puts the clothes and the shop's items first, then
// costume pieces, then faces, hair, tattoos (look-builder.js clothesFirst); Character Swap shows the checked people and keeps the others in
// its closed "Not checked yet" tab, which opens by itself only when nobody else fits (characters.js looseTab). -> the cards the user sees
function onPage(where, ranked, q, SW, all = []) {
  if (where === 'st') {
    // (as look-builder.js clothesFirst0, USERTEST2: Q3 part of the words and the last fits nothing: nothing; Q1 two words: only the cards that hold
    // them all themselves, not by who wears them; Q2 a colour word: the card shows the style of that colour)
    const last = SW.norm(q).split(' ').filter(w=>w.length > 2 && !SW.FILL.has(w)).pop();
    const fitsLast = c => SW.score(c.name, c.text, last, c.codes, c.slot) > 0;
    if (ranked.how === 'part' && last && !ranked.some(fitsLast) && !all.some(fitsLast)) return [];
    if (!ranked.how && SW.norm(q).split(' ').filter(w=>w.length > 1 && !SW.FILL.has(w)).length > 1) {
      const own = c => c.kind === 'w' ? c.own : c.kind === 'lh' || c.kind === 'lp' ? '' : c.text, strong = ranked.filter(c=>SW.score(c.name, own(c), q, c.codes, c.slot) > 0);
      if (strong.length) { const how = ranked.how; ranked = strong; ranked.how = how; } }
    { const ws = SW.norm(q).split(' ').filter(w=>w.length > 2), fit = t => ws.some(w=>(' ' + SW.norm(t) + ' ').includes(' ' + w + ' '));
      const how = ranked.how; ranked = ranked.map(c=>c.kind === 'w' && c.tones && !fit(c.tone) && c.tones.some(fit) ? {...c, tone:c.tones.find(fit)} : c); ranked.how = how; }
    if (ranked.how === 'part') { const ws = SW.norm(q).split(' ').filter(w=>w.length > 2);
      return ranked.map((c, i)=>[(last && fitsLast(c) ? 0 : 2) + ((c.kind === 'w' || c.kind === 'c') && ws.some(w=>SW.score(c.name, '', w, c.codes) > 0) ? 0 : 1), i, c]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(x=>x[2]); }   // (look-builder.js clothesFirst as of 2026-12-23: a costume piece is set back only when named "... costume piece"; bare tattoo words: others' after the parlour's)
    const bare = SW.score('tattoo tattoos make up makeup ink', '', q) > 0, qn = SW.norm(q), pairs = qn.split(' ').flatMap((w, i, W)=>i + 1 < W.length ? [w + W[i + 1]] : []), short = qn.split(' ').filter(w=>w.length <= 3 && /^[a-z]+$/.test(w)), weak = c => short.some(w=>{ const t = ' ' + SW.norm(c.name) + ' '; return !t.includes(' ' + w + ' ') && !t.includes(' ' + w + 's ') && t.includes(' ' + w) && !pairs.some(j=>t.includes(' ' + j)); }),
      band = c => SW.norm(c.name) === qn ? 0 : c.kind === 'w' ? (weak(c) ? 3.5 : c.costume && /\bcostume piece\b/i.test(c.name) ? 2 : 1) : c.kind === 'c' ? 1 : c.kind === 'lp' && bare ? 4 : 3;
    return ranked.map((c, i)=>[band(c), i, c]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(x=>x[2]); }
  if (where === 'cs') { const shown = ranked.filter(c=>!c.loose); return shown.length ? shown : ranked.filter(c=>c.loose); }
  return ranked;
}
function right(c, want) {
  if (want.startsWith('tone:')) { const [, kind, col] = want.split(':'); return c.kind === 'w' && new RegExp(kind, 'i').test(c.name.split(' · ')[0]) && new RegExp(col, 'i').test(c.tone || ''); }   // (a piece of that kind, SHOWN in that colour)
  if (want.includes('||')) return want.split('||').some(w=>right(c, w));   // (2026-12-23: either one is right)
  // (2026-12-23 Round 5: the hair or beard OF a person, "jeremy hair": another character's hair whose people include that name)
  if (/^(hair|beard)of:/.test(want)) { const [k, who] = want.split(':'); return c.kind === 'lh' && c.hk === k.slice(0, -2) && c.names?.some(x=>x.toLowerCase().includes(who)); }
  if (/^[0-9a-f]{8}$/.test(want)) return (c.ids || [c.id]).includes(want);
  if (want.startsWith('p:')) return c.kind === 'p' && want.slice(2).split('|').includes(c.id);
  if (want.startsWith('hair:') || want.startsWith('beard:')) { const [k, re] = [want.slice(0, want.indexOf(':')), want.slice(want.indexOf(':') + 1)];   // (Round 5: any hair or beard card of that name, others' or the barber's)
    return (c.kind === 'lh' || c.kind === 'h') && c.hk === k && new RegExp(re, 'i').test(c.kind === 'lh' ? c.called : c.name); }
  if (want.startsWith('lp:')) { const [, what, x] = want.split(':'); return c.kind === 'lp' && c.what === what && (c.parts.some(p=>p.includes(x)) || c.names.some(nm=>nm.toLowerCase().includes(x))); }
  if (want === 'cos:makeup' && c.kind === 'lp' && c.what === 'makeup') return true;   // (2026-12-23: others' make-up is make-up too, the studio offers it)
  if (want.startsWith('cos:')) return c.kind === 'c' && c.ck === want.slice(4);
  // (2026-12-23: a tattoo of another character at that place is a right answer too, since the studio offers them: look_parts what 'tattoo')
  if (want.startsWith('tat:')) { const z = want.slice(4), at = x => z === 'any' || x === z || (z === 'arm' && /arm$/.test(x));
    return (c.kind === 't' && at(c.zone)) || (c.kind === 'lp' && c.what === 'tattoo' && (c.zones || []).some(at)); }
  const m = /^\/(.*)\/$/.exec(want); return !!m && new RegExp(m[1], 'i').test(c.name);
}

// 2026-12-23 SEARCH2: the studio's one search finds everything (ui/search-all.js) in the page harness of ui/selftest.cjs (the demo save):
// its groups, Wear now through the Look builder, Show all, both characters, nothing found, the words of the ten languages
async function everythingChecks({check, createHarness, Element, STUDIO_JS}, debug) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js', 'search-names.js', 'search-words.locales.js', 'search-words.js', 'search-all.js'];
  const g = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]), Q = s=>g.root.querySelector(s), QA = s=>g.root.querySelectorAll(s), U = g.sandbox.UI_COPY;
  const force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
  g.language('en'); g.scenario('edit'); await settle();
  force('edCat', {cat:'lookbuilder'}); await settle();
  const type = async v => { const i = Q('#cs-q'); i.value = v; g.dispatch('input', i); await settle(); await settle(); };
  const groups = () => QA('#sa-groups .sa-g').map(s=>s.attrs.id.replace('sa-g-', '')), LB = () => g.sandbox.LookBuilder, st = () => LB()._state;
  const wear = async k => { force('csFound', {k}); await settle(); await LB().settle(); await settle(); };
  const seen = {};
  const look = async q => { await type(q); seen[q] = groups(); if (debug) seen[q + ' text'] = deep(Q('#sto-also')).replace(/\s+/g, ' ').slice(0, 500); return seen[q]; };
  // a group with its cards: a picture, a name, Wear now; Show all with its number; the Look builder's own search runs too
  await look('police');
  const oz = Q('#sa-g-outfits');
  check(oz && QA('#sa-g-outfits .sa-card').length >= 1 && Q('#sa-w-outfits-0') && (Number(deep(Q('#sa-h-outfits small'))) > 3 ? /Show all \d/ : /Open/).test(deep(Q('#cs-also-outfits'))) && Q('#cs-also-outfits').attrs['data-action'] === 'csAlso' && st().q === 'police',
    'Search everything: “police” shows the ready-made Police outfit as a group (picture, name, Wear now, Show all N or Open), beside the Look builder’s own hits', seen.police);
  force('csPaste'); await settle();   // (what Enter in the search does: studio.js find())
  check(g.doc.activeElement?.attrs?.id === 'sa-w-outfits-0', 'Search everything: words and Enter go to the first Wear now (one word, one Enter, one click)', g.doc.activeElement?.attrs?.id);
  const before = JSON.stringify(st().look[0].wear || []);
  await wear('outfits:0');
  // (the demo's outfit pieces are not in the demo's Look builder list: the Look builder says so in its own words, as for any piece it can't draw)
  check(st().msg?.n === 0 && /Police/.test(st().msg?.text || ''), 'Search everything: Wear now hands the outfit to the Look builder (it puts on what it can and says what not)', JSON.stringify(st().msg));
  force('lkbUndo'); await settle(); await LB().settle(); await settle();
  // the best group first; one group for each kind of thing
  await look('cap');
  check(seen.cap[0] === 'shop' && seen.cap.includes('outfits'), 'Search everything: “cap”: the Clothes shop first (names that start so), then the outfits', seen.cap);
  const w0 = JSON.stringify(st().look[0].wear || []); await wear('shop:0');
  if (debug) seen.shopWear = [st().msg, st().look[0].wear];
  check(st().msg?.n === 0 && /Cap 2/.test(st().msg?.text || ''), 'Search everything: Wear now of a shop piece hands that piece to the Look builder (the demo has no drawing data for it: it says so)', JSON.stringify(st().msg));
  force('lkbUndo'); await settle(); await LB().settle(); await settle(); await look('cap');
  check(QA('#sa-g-shop .sa-card').length === 3 && Number(deep(Q('#sa-h-shop small')).trim()) > 3 && /Show all \d/.test(deep(Q('#cs-also-clothing'))), 'Search everything: three cards a group, the rest behind Show all', deep(Q('#sa-g-shop')));
  await look('mandy');
  check(seen.mandy.includes('people') && /Mandy/.test(deep(Q('#sa-g-people'))), 'Search everything: a person of Character Swap', seen.mandy);
  await wear('people:0');
  check(st().look[0].face === 'mandy', 'Search everything: Wear now puts the whole person on (as AI Detection’s Use does)', st().look[0].face);
  force('lkbUndo'); await settle(); await LB().settle(); await settle();
  await look('skinny');
  const BP = g.sandbox.BodyPage, was = BP.action; let asked = null; BP.action = (a, el, host)=>{ asked = [a, el?.dataset?.id]; return was.call(BP, a, el, host); };
  check(seen.skinny.includes('shapes') && /Slim/.test(deep(Q('#sa-g-shapes'))), 'Search everything: “skinny” finds the Quick shape Slim', seen.skinny);
  await wear('shapes:0'); BP.action = was;
  check(asked && asked[0] === 'bdQuick' && asked[1] === 'slim', 'Search everything: Use gives the shape by Body sliders’ own Quick shape', JSON.stringify(asked));
  // Jason: his own lists
  await look('bodybuilder'); const lucia = seen.bodybuilder;
  force('csWho', {who:1}); await settle(); await look('bodybuilder');
  check(st().n === 1 && !lucia.includes('shapes') && seen.bodybuilder.includes('shapes') && /Bodybuilder/i.test(deep(Q('#sa-g-shapes'))), 'Search everything: Jason gets his own lists (his Quick shape Bodybuilder; Lucia has none)', JSON.stringify([lucia, seen.bodybuilder]));
  force('csWho', {who:0}); await settle();
  // Show all of Character Swap: its page with the same words (2026-12-23: in the studio, it has no tab of its own any more)
  await look('mandy'); force('csFoundAll', {to:'characters'}); await settle();
  // (its search box is there with more than 36 people; the demo has fewer: then all of them show)
  check(Q('#sto-page .ch-part.ch-who-0') && Q('#sto-app').attrs['data-mode'] === 'page' && (!Q('#ch-q-0') || Q('#ch-q-0').value === 'mandy' || Q('#ch-q-0').attrs.value === 'mandy'), 'Search everything: Show all of Character Swap opens it (with the same words in its search)');
  force('edCat', {cat:'lookbuilder'}); await settle();
  // nothing anywhere: Ask in Discord (the sidebar's own button); a code: no groups, Enter puts it on
  await look('zzqqx');
  check(!seen.zzqqx.length && Q('#sa-ask')?.attrs['data-action'] === 'openDiscord' && !Q('#cs-also-outfits'), 'Search everything: nothing found anywhere: “Ask in Discord”, no empty groups', deep(Q('#sto-also')));
  // (Round 5) work, not time: a letter typed does not read the names of the slots' tiles anew (look-builder.js twins(): once a list of tiles)
  { await look('blac'); const t0 = st().work || 0; for (const q of ['black', 'black ', 'black j', 'black ja', 'black jac']) await look(q); const t1 = st().work || 0;
    check(t0 > 0 && t1 === t0, `Search everything: typing reads the slots' names once (${t0} lists), not at each letter (+${t1 - t0})`); }
  // (a player's ask, 2026-12-23) camouflage face paint comes only with Jason's outfit Bird in the Hand: one line first with its button; on Lucia it
  // says it is Jason's and switches to him
  { await look('camo face paint'); const l1 = deep(Q('#sa-lead')), b1 = deep(Q('#sa-lead-go'));
    force('csFoundAll', {to:'lead'}); await settle(); await settle();
    const oz = g.sandbox.OutfitsPage?._state;
    check(/Jason/.test(l1) && /Bird in the Hand/.test(l1) && /Switch to Jason/.test(b1) && st().n === 1 && oz?.q === 'Bird in the Hand' && oz?.tab === 'looks', 'Search everything: “camo face paint” on Lucia: Jason’s, part of Bird in the Hand; its button opens that outfit on Jason', l1 + ' / ' + b1 + ' / ' + oz?.q);
    force('edCat', {cat:'lookbuilder'}); await settle(); await look('war paint');
    check(/Bird in the Hand/.test(deep(Q('#sa-lead'))) && /Open the outfit/.test(deep(Q('#sa-lead-go'))) && deep(Q('#sto-also')).trim().startsWith('Camouflage'), 'Search everything: “war paint” on Jason: the line comes first, “Open the outfit” ' + deep(Q('#sto-also')).slice(0, 200) + ' ' + st().n + ' ' + Q('#sto-app')?.attrs['data-cat']);
    force('csWho', {who:0}); await settle(); }
  // (USERTEST2 Q5) "blue eyes", "green eyes": the eyes of that colour first, not Cat Eye Shades (the demo: Sam Billysgang's are blue, Roxy's green)
  { const firstEye = async q => { await look(q); const t = QA('#lkb-grid .lkb-tile, #lkb-dots .lkb-dotpick')[0]; return t ? (t.attrs.title || t.querySelector?.('.lkb-pick')?.attrs?.title || deep(t)).trim() : ''; };
    const blue = await firstEye('blue eyes'), green = await firstEye('green eyes');
    check(/Sam Billysgang/.test(blue) && /Roxy/.test(green), 'Search everything: “blue eyes” and “green eyes” bring the eyes of that colour first', blue + ' | ' + green); }
  // OLD-3 (2026-12-23): the shelf's "Did you mean" names and the / key go to the studio's own bar (the shelf's box is hidden there)
  await look('cpaaa'); const near = QA('#lkb-app [data-sw-near]');
  check(near.length && near.every(b=>b.attrs['data-sw-for'] === 'cs-q'), 'Search everything: the shelf’s “Did you mean” names write into the studio’s bar', near.map(b=>b.attrs['data-sw-for']).join());
  g.doc.activeElement = null; for (const fn of g.doc.listeners.keydown || []) fn({key:'/', target:Q('#lkb-app'), preventDefault() {}});
  check(g.doc.activeElement?.attrs?.id === 'cs-q', 'Search everything: the / key goes to the studio’s bar', g.doc.activeElement?.attrs?.id);
  // (2026-12-23, the owner's rule) every search and shelf: 1. can go on, with a name; 2. can go on, no name yet; 3. can't go on (folded at the end,
  // behind "Show the others"); no card's name is a bare code
  const groupsOf = () => [...QA('#lkb-grid .lkb-tile'), ...QA('#lkb-dots .lkb-dotpick')].map(t=>{ const nm = t.attrs.title || deep(t.querySelector?.('.lkb-pick') || t); return [/\bgrey\b/.test(t.attrs.class || '') || t.attrs.disabled !== undefined && /lkb-dotpick/.test(t.attrs.class || '') ? 2 : /no name yet/i.test(nm) ? 1 : 0, nm.trim()]; });
  const order3 = [];
  for (const who of [0, 1]) { force('csWho', {who}); await settle();
    for (const q of ['nails', 'make-up', 'tattoos', 'hair', 'chains']) { await look(q); const G = groupsOf(); const bad = G.some(([g], i)=>i && g < G[i - 1][0]) || G.some(([, nm])=>/^(?:0x)?[0-9a-f]{8}$/i.test(nm)) || G.some(([g])=>g === 2);
      if (bad) order3.push(who + ':' + q + ' ' + G.slice(0, 12).map(x=>x[0] + x[1].slice(0, 20)).join(',')); } }
  force('csWho', {who:0}); await settle();
  check(!order3.length, 'Search everything: named first, then the ones with no name yet, what can’t go on folded away; no bare code as a name (nails, make-up, tattoos, hair, chains; Lucia and Jason)', order3.join(' | '));
  await look('0x12345678');
  check(!Q('#sa-groups') && Q('#cs-puton'), 'Search everything: a code shows no groups (Enter puts it on)');
  force('csClear'); await settle();
  check(!Q('#sa-groups') && !st().q, 'Search everything: Clear empties it');
  // CODES-2 (2026-12-23): a save where Lucia wears an old make-up the game's reader doesn't know (vehicles/save02; the answer's blocked.makeup):
  // her make-up cards are greyed with the reason in plain words before Prepare, a pasted one's row says why and it is not in the changes
  { const g2 = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS, 'fixit.locales.js']), Q2 = s=>g2.root.querySelector(s), QA2 = s=>g2.root.querySelectorAll(s);
    const D = g2.sandbox.SaveDemoCosmetics; g2.sandbox.SaveDemoCosmetics = () => { const d = D(); d.characters.lucia.blocked = {makeup:{id:'6f7e211c', name:'Subtle Natural', why:'worn_unknown'}}; return d; };
    g2.language('en'); g2.scenario('edit'); await settle();
    g2.dispatch('click', new Element('button', {'data-action':'edCat', 'data-cat':'lookbuilder'}, g2.doc)); await settle();
    const i = Q2('#cs-q'); i.value = 'make-up'; g2.dispatch('input', i); await settle(); await settle();
    const cards = [...QA2('#lkb-grid .lkb-tile'), ...QA2('#lkb-others li')].map(deep).filter(t=>/Everyday|Smoke & Gloss/.test(t)), U2 = g2.sandbox.UI_COPY.en;
    const said = cards.length && cards.every(t=>/Subtle Natural/.test(t) && /Take Subtle Natural off in the game/.test(t));
    const LB2 = g2.sandbox.LookBuilder; LB2._state.look[0].cos = {on:['ee5091b3'], off:[]}; g2.sandbox.LookBuilder.touch?.(0); await LB2.settle(); await settle();
    check(said && typeof U2.fxWhyCosOld === 'string' && !(LB2.cosmetics?.()?.lucia?.on || []).includes('ee5091b3'), 'Search everything (CODES-2): an old make-up the editor can’t take off: Lucia’s make-up cards say why and what to do, a pasted one is not sent', cards.join(' | ').slice(0, 400)); }
  if (debug) require('fs').writeFileSync(process.env.SA_DEBUG, JSON.stringify(seen, null, 1));
  return seen;
}
module.exports = async function searchWordsChecks({check, createHarness, Element, STUDIO_JS}, verbose) {
  if (createHarness) await everythingChecks({check, createHarness, Element, STUDIO_JS}, !!process.env.SA_DEBUG);
  const win = {}, ctx = {window:win};
  global.window = win;   // the two page files put their objects on window (plain JS)
  win.UI_COPY = Object.fromEntries(LANGS.map(l=>[l, {}])); for (const f of ['search-names.js', 'search-words.js', 'look-parts.locales.js', 'search-all.js']) new Function('window', 'document', fs.readFileSync(path.join(__dirname, f), 'utf8'))(win, undefined);
  const SW = win.SearchWords; void ctx;
  // ---- the words
  check(SW && typeof SW.rank === 'function' && win.SearchNames && Object.keys(win.SearchNames).length >= 20, 'Search: SearchWords and SearchNames are on window');
  check(SW.norm("Dook's Cross-Patch JEANS 2x Style2 0xC3EEC7E4 Ñandú") === 'dook cross patch jeans 2 style 2 c3eec7e4 nandu', 'Search: norm() (case, accents, possessive, hyphens, 2x, style2, a code)', SW.norm("Dook's Cross-Patch JEANS 2x Style2 0xC3EEC7E4 Ñandú"));
  const all = ['Clef Earbuds', 'Baseball Cap', 'Body Armor', 'Balaclava', 'Wetsuit', 'Crewneck T-Shirt', 'Chain necklace', 'Full Grill Set (Gold Panels)', 'Copper Cuff', 'Police vest'];
  const top = q => SW.rank(all, q)[0];
  for (const [q, want] of [['earpods', 'Clef Earbuds'], ['airpods', 'Clef Earbuds'], ['hat', 'Baseball Cap'], ['plate carrier', 'Body Armor'], ['ski mask', 'Balaclava'], ['wet suit', 'Wetsuit'],
    ['tshirt', 'Crewneck T-Shirt'], ['t shirt', 'Crewneck T-Shirt'], ['necklace', 'Chain necklace'], ['grillz', 'Full Grill Set (Gold Panels)'], ['gold teeth', 'Full Grill Set (Gold Panels)'], ['cop', 'Police vest'], ['officer', 'Police vest']])
    check(top(q) === want, `Search: “${q}” finds “${want}” first`, top(q));
  check(['Body Armor', 'Police vest'].includes(top('bulletproof vest')), 'Search: “bulletproof vest” finds an armour vest first', top('bulletproof vest'));
  check(!SW.rank(all, 'cop').includes('Copper Cuff'), 'Search: a word for the same thing counts as a whole word only (“cop” is not “copper”)');
  // every basic kind of clothes, colour and body place has its word in all ten languages
  const KINDS = {hat:'帽子 帽子 帽子 모자 gorra chapeu mutze chapeau шляпа', jacket:'夹克 夾克 ジャケット 재킷 chaqueta jaqueta jacke veste куртка', shoes:'鞋 鞋 シューズ 신발 zapatos sapatos schuhe chaussures обувь', gloves:'手套 手套 手袋 장갑 guantes luvas handschuhe gants перчатки',
    pants:'裤子 褲子 ズボン 바지 pantalones calcas hose pantalon брюки', black:'黑 黑 黒 검정 negro preto schwarz noir черный', white:'白 白 白 흰 blanco branco weiss blanc белый', red:'红 紅 赤 빨강 rojo vermelho rot rouge красный',
    blue:'蓝 藍 青 파랑 azul azul blau bleu синий', arm:'手臂 手臂 腕 팔 brazo braco arm bras рука', back:'背 背 背中 등 espalda costas rucken dos спина', leg:'腿 腿 脚 다리 pierna perna bein jambe нога', tattoo:'纹身 紋身 タトゥー 문신 tatuaje tatuagem tatowierung tatouage тату'};
  const findsKind = (w, k) => SW.terms(w).some(t=>t.w.join(' ') === k || t.alts.some(a=>a.some(x=>SW.stem(x) === SW.stem(k))));
  const lack = Object.entries(KINDS).flatMap(([k, ws])=>ws.split(' ').filter(w=>!['hose', 'bras', 'dos', 'arm'].includes(w) && !findsKind(w, k)).map(w=>k + ':' + w));
  check(!lack.length, 'Search: the basic kinds, colours and body places in the ten languages (' + LANGS.join(', ') + ')', lack.join(' '));
  // a typing mistake only when nothing fits without it; one letter for 4-7 letters, two for longer
  const list2 = ['Balaclava', 'Gloves', 'Sunglasses', 'Glove box'];
  check(SW.rank(list2, 'glvoes')[0] === 'Gloves' && SW.rank(list2, 'glvoes').how === 'typo', 'Search: “glvoes” (one letter) finds Gloves as a typing mistake');
  check(SW.rank(list2, 'balaclvaa')[0] === 'Balaclava', 'Search: two letters off in a long word');
  check(!SW.rank(list2, 'gxxves').length, 'Search: three letters off: nothing');
  check(SW.rank(['Glove', 'Glove box', 'Love Heart Tee'], 'glove').every(x=>x !== 'Love Heart Tee'), 'Search: no typing mistake when the word fits as it is');
  // the order: the whole name, the start of the name, every word at a word's start, other words, words for the same thing
  const L3 = ['Racer Jacket Pro', 'Jacket', 'Leather Racer Jacket', 'Quilted Jacket', 'Motocross jersey (racer)'];
  const r3 = SW.rank(L3, 'racer jacket', {name:x=>x.replace(/ \(.*\)/, ''), text:x=>(/\((.*)\)/.exec(x) || [])[1] || ''});
  check(r3[0] === 'Racer Jacket Pro' && r3[1] === 'Leather Racer Jacket' && !r3.includes('Quilted Jacket'), 'Search: the order of a result (a name that starts so, all words, nothing that lacks a word)', r3.join(' | '));
  check(SW.rank(['Square glasses, style 7', 'Square glasses, style 11'], "serial killer's glasses", {codes:x=>x.endsWith('7') ? '62660514' : 'dcd78bb8'})[0] === 'Square glasses, style 7', 'Search: a name players gave one piece (ui/search-names.js) finds it');
  check(SW.isCode('0xC3EEC7E4') && SW.isCode('c3eec7e4') && SW.isCode('SG2-J-94BKV-R002C') && SW.isCode('s_f_y_aa_dancernine1nine_00|look:16') && !SW.isCode('serial killer'), 'Search: a code is told from words');
  const html = SW.none('glsses', SW.near(['Sunglasses', 'Glasses', 'Gloves', 'Jeans'], 'glsses'), null, k=>({swNear:'Did you mean:', swPaste:'Paste a code'})[k], 'x-q');
  check(/data-sw-near="Glasses"/.test(html) && /data-sw-for="x-q"/.test(html) && !/swPaste|Paste a code/.test(html), 'Search: nothing found: the nearest names as buttons', html);
  check(/data-sw-paste="0x12345678"/.test(SW.none('0x12345678', [], null, k=>k, 'x')), 'Search: nothing found and the text is a code: “Paste a code”');
  // the words of the page: ten languages, the same marks
  { const U = {}; new Function('window', fs.readFileSync(path.join(__dirname, 'search-words.locales.js'), 'utf8'))({UI_COPY:U});
    const marks = v => [...String(v).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join(), SAME = new Set(['de:saCode', 'fr:saCode']);   // ("Code" is the German and French word too)
    const bad = LANGS.flatMap(l=>Object.keys(U.en).filter(k=>typeof U[l]?.[k] !== 'string' || !U[l][k].trim() || marks(U[l][k]) !== marks(U.en[k]) || (l !== 'en' && U[l][k] === U.en[k] && !SAME.has(l + ':' + k))).map(k=>l + ':' + k));
    check(!bad.length && Object.keys(U.en).length >= 20, 'Search: its ' + Object.keys(U.en).length + ' words in all ten languages, the same {marks}, translated', bad.join(' '));
    check(!/save garage|nothgm|lottews|xeno|mic scripts/i.test(fs.readFileSync(path.join(__dirname, 'search-words.locales.js'), 'utf8')), 'Search: its words name nobody'); }
  { const js = fs.readFileSync(path.join(__dirname, 'search-all.js'), 'utf8').split('\n').slice(3).join('\n');
    check(!/\bfetch\(|https?:\/\/|<img\b|setTimeout|save garage|nothgm|xeno|mic scripts/i.test(js), 'Search everything (ui/search-all.js): asks no other host, no <img>, no timer, names nobody'); }
  // ---- the real phrases
  const C = load();
  if (!C || PLAYERS.missing) { console.log('search: testdata/search/' + (C ? 'phrases.json' : 'corpus.json') + ' is not here (a copy without test data): the players\' phrases are skipped'); return null; }
  const L = {l:lists(C, 'lucia'), j:lists(C, 'jason')}, rows = [];
  let before = 0, after = 0, page = 0;
  for (const [q, who, where, want, post] of PHRASES) {
    const list = L[who][where], o = oldHits(where, list, q).slice(0, 5), r = SW.rank(list, q, HOW), n = r.slice(0, 5), pg = onPage(where, r, q, SW, list).slice(0, 5);
    const a = o.some(c=>right(c, want)), b = n.some(c=>right(c, want)), have = list.some(c=>right(c, want)), c = pg.some(x=>right(x, want));
    before += a; after += b; page += c; rows.push({q, who, where, want, post, a, b, c, have, first:n.slice(0, 3).map(x=>x.name)});
  }
  // 2026-12-23 the studio's one search shows besides its shelf the best three of the ready-made outfits, Character Swap and NPC clothes
  // (ui/search-all.js): a studio phrase counts when the right thing is in the shelf's first five or in a group's first three
  let studio = 0, studioOf = 0; const inGroups = [];
  for (const r of rows.filter(x=>x.where === 'st')) {
    const G = [['oz', 3], ['cs', 3], ['nw', 3]].map(([w, k])=>{ let hits = SW.rank(L[r.who][w], r.q, HOW); if (hits.how === 'part') hits = []; if (w === 'cs') hits = [...hits.filter(c=>!c.loose), ...hits.filter(c=>c.loose)]; return hits.slice(0, k); }).flat();
    const ok = r.c || G.some(c=>right(c, r.want)); studio += ok; studioOf++; if (ok && !r.c) inGroups.push(r.q);
  }
  { const bad = HAIR25.filter(([q, who, want])=>!onPage('st', SW.rank(L[who].st, q, HOW), q, SW, L[who].st).slice(0, 5).some(c=>right(c, want))).map(([q, who])=>who + ':' + q);
    check(HAIR25.length === 30 && !bad.length, `Search: hair and beards by players' words (dreads, braids, stache ...): ${HAIR25.length - bad.length} of ${HAIR25.length}`, bad.join(', ')); }
  { let before = 0, after = 0; const bad = [];
    for (const [q, who, want] of COLOUR20) { const r = SW.rank(L[who].st, q, HOW); before += r.slice(0, 5).some(c=>right(c, want)); const a = onPage('st', r, q, SW, L[who].st).slice(0, 5).some(c=>right(c, want)); after += a; if (!a) bad.push(who + ':' + q); }
    console.log(`search: ${COLOUR20.length} colour phrases, the piece shown in that colour in the first five: before ${before}, after ${after}`);
    check(after >= 19, `Search: colour words show the piece in that colour (${after} of ${COLOUR20.length}, before ${before})`, bad.join(', ')); }
  // the 60 searches of a stranger (ROUND4): the first card right, and in the first five
  let sFirst = 0, sFive = 0; for (const [q, who, where, want] of STRANGER) { const r = onPage(where, SW.rank(L[who][where], q, HOW), q, SW, L[who][where]); sFirst += !!r[0] && right(r[0], want); sFive += r.slice(0, 5).some(c=>right(c, want)); }
  console.log(`search: ${STRANGER.length} searches of a stranger: the first card right ${sFirst}, in the first five ${sFive}`);
  check(STRANGER.length === 60 && sFirst >= 50 && sFive >= 51, `Search: a stranger's 60 searches: ${sFirst} right first, ${sFive} in the first five`);
  // the brief's two: Jason's "police" shows the Police duty belt and the (police) Uniform cap among the first nine cards of the
  // shelf; "duke" in Character Swap shows Jermaine Dukes, the one person of that name, from its "Not checked yet" tab (which opens by itself)
  const firstOf = (who, where, q, k) => onPage(where, SW.rank(L[who][where], q, HOW), q, SW, L[who][where]).slice(0, k);
  // (Round 5) the two that were wrong: "baggy jeans" a pair of jeans first, not the shorts; "mandy bikini" a bikini before Mandy's look
  { const bj = firstOf('j', 'st', 'baggy jeans', 1)[0], mb = firstOf('l', 'st', 'mandy bikini', 1)[0];
    check(/jeans/i.test(bj?.name || '') && !/shorts/i.test(bj?.name || '') && /bikini/i.test(mb?.name || ''), 'Search: “baggy jeans” shows jeans first, “mandy bikini” a bikini first', `${bj?.name} | ${mb?.name}`); }
  const pol = firstOf('j', 'st', 'police', 9);
  check(pol.some(c=>c.ids?.includes('03b49e0f')) && pol.some(c=>c.ids?.includes('c8d69f59')), 'Search: Jason’s “police”: the Police duty belt and the uniform cap among the first nine cards', pol.map(c=>c.name).join(' | '));
  // (the lead, 2026-12-23) a name alone, "bones": his look first, then his tattoos as ONE set, the single pieces below it
  const bones = firstOf('j', 'st', 'bones', 7), bk = bones.map(c=>c.kind === 'p' ? 'look' : c.kind === 'lp' ? (c.parts.length > 1 ? 'set' : 'piece') : c.kind);
  check(bk[0] === 'look' && bk[1] === 'set' && bk.slice(2).every(k=>k === 'piece') && bones.slice(1).every(c=>c.names?.includes('Bones')), 'Search: “bones”: his look, then his tattoos as one set, then the single pieces', bones.map(c=>c.name).join(' | '));
  // ... in every language: the page's own words of the parts (look-parts.locales.js lpP_*), as a player of that language types them
  { const bad = []; for (const [lang, q, who, want] of [['de', 'Lippenstift', 'lucia', 'lipstick'], ['ja', '口紅', 'lucia', 'lipstick'], ['ru', 'помада', 'lucia', 'lipstick'], ['es', 'pintalabios', 'lucia', 'lipstick'],
      ['fr', 'rouge à lèvres', 'lucia', 'lipstick'], ['ko', '립스틱', 'lucia', 'lipstick'], ['zh', '口红', 'lucia', 'lipstick'], ['pt-BR', 'batom', 'lucia', 'lipstick'], ['zh-TW', '口紅', 'lucia', 'lipstick']]) {
      const H = {t:k=>win.UI_COPY[lang]?.[k] || ''}, cards = (C.parts[who] || []).map(([id, kind, what, names, kits, parts, zones])=>({id, what, parts, name:names[0], kind:win.SearchAll.partText(H, {id, kind, what, names, parts, zones})}));
      const top = SW.rank(cards, q, {name:c=>c.name, kind:c=>c.kind}).slice(0, 5); if (!top.length || !top.every(c=>c.what === 'makeup' && c.parts.includes(want))) bad.push(lang + ' ' + q); }
    check(!bad.length, 'Search: others’ make-up by its word in nine languages (Lippenstift, 口紅, помада ...)', bad.join(', ')); }
  // (ROUND4) a bare "tattoos": the parlour's first, the others' after them; "pink rat man", "black tactical belt" in the page's order too
  { const names = L.l.st.filter(c=>c.kind === 'w').map(c=>c.cat + ':' + c.name.toLowerCase()); check(new Set(names).size === names.length, 'Search: no two cards of a slot share a name (twins say their colour)', names.filter((x, i)=>names.indexOf(x) !== i).slice(0, 5).join(', ')); }
  const tt = firstOf('j', 'st', 'tattoos', 5); check(tt.every(c=>c.kind === 't'), 'Search: “tattoos”: the parlour’s tattoos first', tt.map(c=>c.name).join(' | '));
  check(['pink rat man', 'black tactical belt'].every(q=>rows.find(r=>r.q === q)?.c), 'Search: “pink rat man” and “black tactical belt” in the first five the page shows');
  const duke = firstOf('j', 'cs', 'duke', 5);
  check(duke[0]?.id === 'jermaine_dukes' && duke[0].loose, 'Search: “duke” in Character Swap: Jermaine Dukes, in its own “Not checked yet” tab', duke.map(c=>c.name).join(' | '));
  let w10 = 0; const w10bad = []; for (const [q, , who, want] of WORDS10) if (SW.rank(L[who].st, q, HOW).slice(0, 5).some(c=>right(c, want))) w10++; else w10bad.push(q + ' [' + SW.rank(L[who].st, q, HOW).slice(0, 3).map(c=>c.name).join(' | ') + ']');
  const l10 = {}; for (const [lang, list] of Object.entries(LANG10)) l10[lang] = list.filter(([q, who, where, want])=>onPage(where, SW.rank(L[who][where], q, HOW), q, SW, L[who][where]).slice(0, 5).some(c=>right(c, want))).length;
  check(Object.keys(LANG10).length === 10 && Object.values(LANG10).every(l=>l.length === 10) && Object.values(l10).every(n=>n === 10), 'Search: ten phrases in each of the ten languages find their thing: ' + Object.entries(l10).map(([l, n])=>l + ' ' + n).join(', '));
  // speed: one search over every shop piece and person of both characters (the biggest list the page searches)
  const big = [...L.l.st, ...L.j.st, ...L.l.ai, ...L.j.ai]; SW.rank(big, 'warm up', HOW); SW.rank(big, 'wrm', HOW);   // (the first typing mistake on a list reads its words once: about 45 ms)
  // (2026-12-23: each search the best of three tries: the slowest search, not the other programs of a busy PC; once 32 ms with 14 test jobs at once)
  const best = fn => { fn(); let b = Infinity; for (let k = 0; k < 5; k++) { const t0 = process.hrtime.bigint(); fn(); b = Math.min(b, Number(process.hrtime.bigint() - t0) / 1e6); } return b; };
  let ms = 0; for (const q of ['black leather jacket', 'earpods', 'serial killer glasses', 'bella', 'glvoes']) ms = Math.max(ms, best(()=>SW.rank(big, q, HOW)));
  const phrases = new Set(PHRASES.map(p=>p[0])).size, missing = rows.filter(r=>!r.b);
  console.log(`search: ${PHRASES.length} checks of ${phrases} real phrases: right thing in the first 5 cards before ${before}, after ${after} (${page} in the page's own order; the studio's ${studioOf}: ${studio} with its groups); ${rows.filter(r=>!r.have).length} ask for what no list has; ten languages ${w10}/${WORDS10.length} words, ${Object.values(l10).reduce((a, b)=>a + b, 0)}/100 phrases; slowest search over ${big.length} items ${ms.toFixed(1)} ms`);
  if (verbose) console.log('studio phrases found by a group only: ' + (inGroups.join(', ') || 'none'));
  if (verbose) for (const r of rows) console.log(`${r.a ? 'Y' : '-'}${r.b ? 'Y' : '-'}${r.c ? 'Y' : '-'}${r.have ? ' ' : '!'} ${r.where} ${r.who} ${JSON.stringify(r.q)} -> ${r.want}  [${r.first.join(' | ')}]`);
  check(phrases >= 150, 'Search: at least 150 real phrases', phrases);
  check(before === 131 && after >= 217, `Search: the real phrases: ${before} before, ${after} after (of ${PHRASES.length}); not found: ${missing.map(r=>r.q).join(', ')}`);
  check(page >= 218 && studio >= 127, `Search: in the page's own order ${page} (of ${PHRASES.length}); the studio's ${studioOf} phrases with its groups ${studio}`);
  // speed of one letter in the studio (2026-12-23): its shelf (every slot of one character) and the five groups (outfits, the shop's garments,
  // Character Swap, NPC clothes; the shapes are ten), the biggest character, each letter of a word typed
  let one = 0; for (const who of ['l', 'j']) { const G = [L[who].st, L[who].oz, L[who].st.filter(c=>c.kind === 'w'), L[who].cs, L[who].nw]; for (const l of G) SW.rank(l, 'warm', HOW);
    for (const q of ['p', 'po', 'pol', 'poli', 'polic', 'police', 'black leather jacket', 'bella', 'glvoes']) one = Math.max(one, best(()=>{ for (const l of G) { const r = SW.rank(l, q, HOW); onPage('st', r, q, SW); } })); }
  // (Round 5) the time, the best of five after a warm-up, so a busy PC can't make it red; and the WORK, which no busy PC changes: a letter typed
  // again over the same lists reads no item's words anew (SearchWords.work). The measure itself is checked: lists made anew at every letter,
  // as the page did before the cards' own data was kept (and as the old twins() did with its names), are counted at once
  check(one < 30, `Search: one letter in the studio, its shelf and all its groups: under 30 ms (${one.toFixed(1)} ms, the best of three)`);
  { const G = [L.l.st, L.l.oz, L.l.cs, L.l.nw], W = SW.work; for (const l of G) SW.rank(l, 'warm', HOW);
    const w0 = W.item + W.prep; for (const q of ['b', 'bl', 'bla', 'blac', 'black', 'black j']) for (const l of G) SW.rank(l, q, HOW); const again = W.item + W.prep - w0;
    const n = G.reduce((a, l)=>a + l.length, 0), w1 = W.item; for (const q of ['p', 'po']) for (const l of G) SW.rank(l.map(c=>({...c})), q, HOW); const fresh = W.item - w1;
    check(again === 0 && fresh >= n, `Search: work a letter: ${again} items read anew over ${n} (0 is right); a program that makes its lists anew is seen (${fresh} reads for 2 letters)`); }
  check(rows.every(r=>r.b || !r.a), 'Search: no phrase the old search found is lost', rows.filter(r=>r.a && !r.b).map(r=>r.q).join(', '));
  check(w10 === WORDS10.length, `Search: ${w10} of ${WORDS10.length} words of the ten languages find their kind`, w10bad.join(', '));
  check(ms < 30, `Search: under 30 ms over ${big.length} items (${ms.toFixed(1)} ms)`);
  return {before, after, page, studio, one, total:PHRASES.length, phrases, ms, rows};
};
if (require.main === module) {
  let n = 0; const check = (ok, msg, more) => { n++; if (!ok) { console.log('FAIL: ' + msg + (more !== undefined ? ' :: ' + String(more).slice(0, 600) : '')); process.exitCode = 1; } };
  module.exports({check}, process.argv.includes('-v')).then(()=>console.log(process.exitCode ? 'FAILED' : `PASS: ${n} assertions`));
}
