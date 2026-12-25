'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 Paste anything (Trial, ui/any-piece.js): the page's checks, called from ui/selftest.cjs's main() with its own helpers:
//   async function anyPieceChecks() { await require('./selftest.any-piece.cjs')({createHarness, check, Element}); }
// Its files and their rules, its words in the ten languages, and what the box does with a stand-in of app.js's ctx in the demo
// (window.SaveDemoAnyPiece: never a request): cards, colours, putting on (at once for the character open, after a question for the
// other one), Put all on, Copy, Catch what I copy (never while off; once a focus; only a clothes code; a browser that refuses), a
// drop from the site, every language.
const fs = require('node:fs');
const path = require('node:path');
const here = __dirname;

module.exports = async function anyPieceChecks({createHarness, check, Element}) {
  // 2026-12-24 Custom Build (rule 14, the owner: "Only they can copy XO codes"): what Copy code gives is our own code. head: the pieces read out of an XO1 code
  // (its bits as ui/xo-codes.js writes them: 5 how many, 1 named, 1 a look, then each piece's id and its state)
  const xoPieces = code => { const m = /^XO1-[LJ]-([0-9A-Z-]+)$/.exec(code || ''), ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'; if (!m) return null;
    const bits = [...m[1].replace(/-/g, '')].map(z=>ABC.indexOf(z).toString(2).padStart(5, '0')).join(''); let at = 0; const num = k => { const v = parseInt(bits.slice(at, at + k) || '0', 2); at += k; return v; };
    const n = num(5); num(1); if (num(1)) return null; const out = []; for (let i = 0; i < n; i++) { out.push(num(32).toString(16).padStart(8, '0')); if (num(1)) { if (num(4) === 15) num(32); } } return out; };
  const read = f => fs.readFileSync(path.join(here, f), 'utf8');
  const flush = () => new Promise(resolve=>setImmediate(resolve));
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], marks = s => (String(s).match(/\{\w+\}/g) || []).sort().join();
  const FILES = ['any-piece.js', 'any-piece.locales.js', 'any-piece.css'];

  // ---- the files
  { const html = read('index.html'), at = f => html.indexOf(`src="${f}"`);
    check(/<link rel="stylesheet" href="any-piece\.css">/.test(html) && at('any-piece.locales.js') > at('locales.js') && at('any-piece.locales.js') < at('any-piece.js') && at('any-piece.js') < at('app.js') && at('any-piece.js') > 0,
      'Paste anything: index.html loads its stylesheet, its words and any-piece.js before app.js');
    check(FILES.every(f=>/Astra XO by JazzBuzz/.test(read(f).split(/\r?\n/).slice(0, 3).join('\n')) && /GPL-3\.0/.test(read(f).split(/\r?\n/).slice(0, 3).join('\n'))),
      'Paste anything: every file of it starts with our name and the licence');
    const code = read('any-piece.js').replace(/^\s*\/\/.*$/gm, '');
    check(!/fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(|new Function|innerHTML|setTimeout|setInterval|<img/i.test(code),
      'Paste anything: no network of its own, no timers, no <img> written as text, no innerHTML or eval');
    const urls = [...code.matchAll(/https?:\/\/[^\s'"`)]+/g)].map(m=>m[0]);
    check(urls.length && urls.every(u=>/^https:\/\/six\.mics\.dev(?:\/|\\\/|$)/.test(u)), 'Paste anything: the only web address is six.mics.dev (the clothes site, credited)', urls);
    check((code.match(/\.readText\(/g) || []).length === 2 && /if \(!catching \|\| clipBusy \|\| !armed\) return;/.test(code) && !/localStorage\?\.setItem\((?!KEY)/.test(code),
      'Paste anything: the clipboard is read in two places only (the Paste button, and Catch what I copy when it is on); nothing but the switch is kept');
    check(!/url\(|@import/.test(read('any-piece.css')) && /prefers-reduced-motion/.test(read('any-piece.css')) && /forced-colors/.test(read('any-piece.css')),
      'Paste anything: its stylesheet loads nothing, and is calm with reduced motion and in forced colours');
  }

  // ---- the words
  const base = createHarness().sandbox, UI = base.UI_COPY, EN = UI.en, keys = Object.keys(EN).filter(k=>/^ap[A-Z]/.test(k));
  { const same = new Set(['es:apNo']);   // the same word there
    const bad = LANGS.flatMap(l=>keys.filter(k=>typeof UI[l]?.[k] !== 'string' || !UI[l][k].trim() || marks(UI[l][k]) !== marks(EN[k]) || (l !== 'en' && UI[l][k] === EN[k] && !same.has(l + ':' + k))).map(k=>l + ':' + k));
    check(keys.length >= 45 && !bad.length, `Paste anything: all ${keys.length} words in the 10 languages, translated, with the same {marks}` + (bad.length ? ': ' + bad.slice(0, 8).join() : ''));
    const src = read('any-piece.js'), used = new Set([src, read('look-builder.js')].flatMap(s=>[...s.matchAll(/'(ap[A-Z][A-Za-z0-9]+)'/g)]   /* 2026-12-24: a word's name may end in a number (apUnknown1) */.map(m=>m[1])));   // (the Look builder says two of them: takeParts)
    const actions = new Set(['apRead', 'apPaste', 'apClear', 'apCatch', 'apColour', 'apLike', 'apUse', 'apWear', 'apAll', 'apYes', 'apNo', 'apCopy', 'apSet', 'apWith', 'apClose', 'apUndo', 'apOutfit', 'apWorked', 'apList', 'apMove']);
    const miss = [...used].filter(k=>!actions.has(k) && !(k in EN)), left = keys.filter(k=>!used.has(k));
    check(!miss.length && !left.length, 'Paste anything: every word the page asks for exists, and none is left over' + (miss.length || left.length ? ': ' + [...miss, ...left].join() : ''));
    const all = read('any-piece.locales.js');
    check(!/save garage|nothgm|lottews/i.test(all) && LANGS.every(l=>!/customer|kunde|cliente|клиент|顾客|顧客|고객/i.test(keys.map(k=>UI[l][k]).join(' '))) && !/\b(hash|hashes|kits?|engine|JSON)\b/i.test(keys.map(k=>EN[k]).join(' ')),
      'Paste anything: plain words (no hash, kit or engine), no word for customer, no other maker named in its words');
    // 2026-12-23 SHELF (#36): the tip's button does not sound like saving; no "drawing data"
    check(EN.apOk === 'OK' && LANGS.every(l=>!/keep|保留|このまま|그대로|dejar|manter|behalten|garder|остав/i.test(UI[l].apOk)) && !/drawing data/i.test(EN.apNpc) && /different/.test(EN.apNpc),
      'Paste anything: “OK” closes the tip (not “Keep it”), an NPC piece says it may look different, no technical words');
  }

  // ---- the box, with a stand-in of app.js's ctx (the demo's answers)
  function make({side = 0, blocked = false, store = new Map(), clip = null, lang = 'en', answer = null, more = {}} = {}) {
    const h = createHarness(true, store), sb = h.sandbox, worn = [], toasts = [], opened = [], sent = [];
    let renders = 0;
    sb.navigator.clipboard = clip;
    const t = k => sb.UI_COPY[lang][k], tv = (k, v) => String(t(k)).replace(/\{(\w+)\}/g, (m, x)=>x in v ? String(v[x]) : m);
    const esc = s => String(s ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
    const ctx = {esc, t, tv, icon:n=>`<svg data-i="${n}"></svg>`, render:()=>{ renders++; }, request:async (path_, body)=>{ if (!answer) throw new Error('NO REQUEST IN THE DEMO'); sent.push([path_, body]); return answer(body); }, blocked:()=>blocked,
      toast:(x, k)=>toasts.push([x, k]), MOCK:!answer, lang:()=>lang, who:['Lucia', 'Jason'], face:()=>'', errorText:e=>String(e?.code || e), file:()=>'SARC0001', find:()=>null,
      picBox:(k, o)=>`<span class="pb" data-pic="${esc(o.pic)}" data-credit="${esc(o.credit)}"></span>`, credit:'via six.mics.dev (Mic Scripts)', open:()=>opened.push(1), shown:()=>true,
      side:()=>side, wear:async (n, use, item)=>{ worn.push([n, use.id, item.id, use.state]); return {ok:true}; }, ...more};
    const asked = [], demo = sb.SaveDemoAnyPiece;
    sb.SaveDemoAnyPiece = body=>{ asked.push(body.text); return demo(body); };
    const AP = sb.AnyPiece(ctx);
    const dom = () => { const el = new Element('div', {}, h.doc); el.innerHTML = ctx.tip ? AP.tip()?.html || '' : AP.bar(); return el; };
    const raw = el => el ? el.textContent + ' ' + el.children.map(raw).join(' ') : '', text = el => raw(el).replace(/\s+/g, ' ').trim();
    const press = (action, data = {}) => AP.click(action, new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, h.doc));
    return {h, sb, AP, dom, text, press, worn, toasts, asked, opened, sent, ctx, renders:()=>renders};
  }
  { const k = make(), {AP, dom, text, press, worn, h} = k;
    const f0 = h.fetches.length;
    let el = dom();
    check(el.querySelector('#ap-bar') && el.querySelector('#ap-text') && el.querySelector('#ap-site')?.attrs.href === 'https://six.mics.dev/clothes' && el.querySelector('#ap-site')?.attrs.target === '_blank'
      && /six\.mics\.dev/.test(text(el.querySelector('#ap-site'))) && !/via /.test(text(el.querySelector('#ap-site'))) && el.querySelector('.ap-trial') && !el.querySelector('#ap-catch')?.checked,
      'Paste anything: one box, a Trial chip, "Open the clothes site" with its address (a new tab), Catch what I copy off at first');
    check(el.querySelector('#ap-read')?.disabled, 'Paste anything: Show waits for a text');
    AP.input({id:'ap-text', value:'look at this 0x11FE2CA2 and 0xC3EEC7E4'}); await flush(); await flush();
    el = dom();
    const cards = el.querySelectorAll('.ap-card');
    check(cards.length === 2 && k.asked.length === 1, 'Paste anything: a pasted text is read at once (the demo answer), each piece a card', cards.length);
    const c0 = text(cards[0]), c1 = text(cards[1]);
    check(/Court shoes|Shoes/.test(c0) && /For Lucia/.test(c0) && /0x11FE2CA2/.test(c0) && /The game can’t show/.test(c0) && cards[0].querySelectorAll('.ap-col').length >= 2
      && cards[0].querySelector('.pb')?.attrs['data-credit'] === 'via six.mics.dev' && !cards[0].querySelector('.ap-credit') && !/via /.test(c0),
      'Paste anything: the court shoes card: name, for Lucia, the code, the honest line with the closest that shows, its colours, the picture, no maker\'s name', c0);
    check(/For Jason/.test(c1) && /NPC piece \(Trial\)/.test(c1) && cards[1].querySelector('#ap-wear-1') && /^\s*Put on\s*$/.test(text(cards[1].querySelector('#ap-wear-1'))),
      'Paste anything: Dook\'s jeans: for Jason, "NPC piece (Trial)", Put on', c1);
    check(/Put the closest on/.test(text(cards[0].querySelector('#ap-wear-0'))) && cards[0].querySelector('#ap-use-0'), 'Paste anything: a piece that can\'t show offers the closest that does, one click');
    const id0 = AP._state().res.items[0].id, col = cards[0].querySelectorAll('.ap-col').find(b=>b.attrs['aria-pressed'] === 'false');
    press('apColour', {i:0, k:col.attrs['data-k']}); await flush();
    check(AP._state().res.items[0].id !== id0 && AP._state().res.items[0].id === AP._state().res.items[0].colours[Number(col.attrs['data-k'])].id, 'Paste anything: a click on another colour is that colour\'s code');
    press('apWear', {i:0}); await flush();
    check(worn.length === 1 && worn[0][0] === 0 && !AP._state().ask && /It’s on\./.test(text(dom().querySelector('#ap-c-0'))), 'Paste anything: a piece for the character open goes on at once (the Look builder\'s own way)', worn);
    press('apWear', {i:1}); await flush();
    el = dom();
    check(worn.length === 1 && el.querySelector('#ap-yes') && /This piece is for Jason\. Put it on Jason\?/.test(text(el.querySelector('.ap-ask'))), 'Paste anything: a piece for the other character asks first ("This piece is for Jason. Put it on Jason?")');
    press('apNo'); await flush();
    check(worn.length === 1 && !dom().querySelector('#ap-yes'), 'Paste anything: No puts nothing on');
    press('apWear', {i:1}); await flush(); press('apYes', {i:1}); await flush();
    check(worn.length === 2 && worn[1][0] === 1 && worn[1][1] === 'c3eec7e4', 'Paste anything: Yes puts it on that character', worn);
    worn.length = 0;
    press('apAll'); await flush();
    check(!worn.length && dom().querySelector('#ap-yes')?.attrs['data-all'] === '1', 'Paste anything: Put all on asks first when a piece is for the other character');
    press('apYes', {all:1}); await flush(); await flush();
    check(worn.length === 2 && worn.map(x=>x[0]).join() === '0,1' && /2 pieces put on/.test(text(dom())), 'Paste anything: then every piece goes on its own character', worn);
    let copied = '';
    k.sb.navigator.clipboard = {writeText:async s=>{ copied = s; }};
    press('apCopy', {i:1}); await flush();
    check(/^XO1-J-[0-9A-Z]+(?:-[0-9A-Z]+)+$/.test(copied) && JSON.stringify(xoPieces(copied)) === '["c3eec7e4"]' && String(k.toasts.at(-1)?.[0] || '').includes(copied) && !/0x[0-9A-F]{8}|SG[A-Z]*\d*-/i.test(copied),
      'Paste anything: Copy code copies our own XO1 code of that piece (Dook’s jeans, for Jason), and the message holds it', [copied, k.toasts.at(-1)]);
    check(h.fetches.length === f0, 'Paste anything: the demo never asks the network');
    AP.reset();
    check(!dom().querySelector('.ap-card'), 'Paste anything: another save clears what was found');
  }
  { const k = make({blocked:true}); k.AP.input({id:'ap-text', value:'0x9D37F3EF hunting cargos'}); await flush(); await flush();
    k.press('apWear', {i:0}); await flush();
    check(!k.worn.length && /Wait until the page is ready/.test(k.text(k.dom())), 'Paste anything: while the page is busy nothing goes on, and it says why'); }
  { const k = make(); k.AP.input({id:'ap-text', value:'thanks bro, nice fit'}); await flush(); await flush();
    check(!k.dom().querySelector('.ap-card') && /Nothing found/.test(k.text(k.dom())), 'Paste anything: a text with no piece says so'); }

  // ---- the open save (2.2.0): a mission's piece goes on only where the save has it; a piece goes on in the way the engine says
  { const it = (id, way, use, more = {}) => ({in:'0x' + id.toUpperCase(), as:'item', id, state:'44e21c90', named:true, model:null, style:null, name:'Piece ' + id, body:'lucia', who:0, place:{cat:'tops', slot:'025dd593'},
      colour:null, template:false, pic:null, credit:null, url:null, way, why:way === 'owned' ? 'story_garment' : null, use, colours:[], like:[], ...more});
    const own = {id:'5c535057', state:'44e21c90', src:'shop', name:'Black Vest', c:['#111111']}, has = new Set();
    const k = make({answer:b=>({ok:true, items:[b.text.includes('5C535057') ? it('5c535057', has.has(b.save) ? 'shop' : 'owned', has.has(b.save) ? own : {...own, id:'aabbccdd', name:'Plain Vest'}) : it('cc156889', 'shop', {id:'cc156889', state:'d0e9dcbf', src:'shop', name:'Shirt', c:[]})], more:0, said:[], unknown:[], npc:[]})});
    k.AP.input({id:'ap-text', value:'0x5C535057 a vest'}); await flush(); await flush();
    const text0 = k.text(k.dom());
    check(k.sent.length === 1 && k.sent[0][0] === 'any_piece' && k.sent[0][1].save === 'SARC0001' && k.sent[0][1].who === 0, 'Paste anything: the open save goes with the question, so its own pieces count', k.sent[0]);
    check(/From a mission or a hideout/.test(text0) && /closest is .*Plain Vest|Plain Vest/.test(text0) && /Put the closest on/.test(text0) && k.AP._state().res.items[0].why === 'story_garment', "Paste anything: a mission's piece the save doesn't have: said plainly, with the closest that goes on", text0.slice(0, 400));
    k.press('apWear', {i:0}); await flush();
    check(k.worn.at(-1)?.[1] === 'aabbccdd', 'Paste anything: then the closest goes on', k.worn);
    has.add('SARC0001'); k.AP.reset(); k.AP.input({id:'ap-text', value:'0x5C535057 a vest again'}); await flush(); await flush(); k.press('apWear', {i:0}); await flush();
    check(k.worn.at(-1)?.[1] === '5c535057' && !/From a mission/.test(k.text(k.dom())), 'Paste anything: where the save has it, the piece itself goes on', k.worn);
    k.AP.reset(); k.AP.input({id:'ap-text', value:'0xCC156889.0x44E21C90'}); await flush(); await flush(); k.press('apWear', {i:0}); await flush();
    check(k.worn.at(-1)?.[1] === 'cc156889' && k.worn.at(-1)?.[3] === 'd0e9dcbf', 'Paste anything: a piece goes on in the way the engine says it is worn, whatever the text said', k.worn.at(-1));
  }
  // ---- 2026-12-25 a card of the big list that fits both of them (a fox's head: who null, "another body"): its code was read and had no button; and a man's piece in a code made on Lucia
  { const fox = {in:'0x3CA64163', as:'item', id:'3ca64163', state:'44e21c90', named:true, model:'crm_fox_redamerican_m_00_head_00', style:null, name:'red fox', body:'other', who:null, place:{cat:'x:animal-heads', slot:null, where:'Animal heads'},
      colour:null, template:false, pic:null, credit:null, url:null, way:'npc', why:null, use:{id:'3ca64163', state:'44e21c90', src:'npc', name:'red fox', c:[]}, colours:[], like:[]};
    const suit = {...fox, in:'0x6515CECD', id:'6515cecd', name:'Animal suit', body:'jason', who:1, place:{cat:'x:costumes-tails', slot:null, where:'Costumes'}, use:{id:'6515cecd', state:'44e21c90', src:'npc', name:'Animal suit', c:[]}, here:0};
    const sets = [], k = make({answer:b=>({ok:true, items:/3CA64163/i.test(b.text) ? [fox] : [], outfits:/XO1-L/.test(b.text) ? [{code:'XO1-L-CAT', who:0, name:'Cat', look:null, items:[suit, {...suit, id:'6515cece', use:{...suit.use, id:'6515cece'}, here:null}], left:0, problem:null}] : [],
      more:0, said:[], unknown:[], npc:[]}), more:{tip:true, wearSet:async (n, v)=>{ sets.push([n, v]); return {ok:true, n:v.list.length}; }, placeName:key=>key === 'x:animal-heads' ? 'Animal heads' : ''}});
    await k.AP.paste('0x3CA64163.0x44E21C90', {ask:true}); await flush();
    check(k.dom().querySelector('#xt-wear-0') && /Animal heads/.test(k.text(k.dom())) && !/Another body/.test(k.text(k.dom())), 'A piece that fits both: its place by name, and a button', k.text(k.dom()));
    k.press('apWear', {i:0}); await flush(); check(k.worn.at(-1)?.[0] === 0 && k.worn.at(-1)?.[1] === '3ca64163', 'A piece that fits both goes on whoever is open', k.worn.at(-1));
    await k.AP.paste('XO1-L-CAT', {}); await flush(); const tiles = k.dom().querySelectorAll('.ap-tile').map(x=>/\b(ok|near|no)\b/.exec(x.attrs.class)[1]).join();
    check(tiles === 'ok,no', "A man's piece in Lucia's code goes on her where the engine says so (here), another one stays out", tiles);
    k.press('apSet', {k:0}); await flush(); check(sets.length === 1 && sets[0][0] === 0 && sets[0][1].list.map(x=>x.id).join() === '6515cecd', '... and that very piece is put on', sets);
  }

  // ---- 2.2.0 an outfit's code, and the tip that pops up by the figure's box ("he will just click on the shirt and paste it. It will pop up
  // for him straight away, like a tip, and he will wear it")
  { const it = (id, way, who = 0, more = {}) => ({in:'0x' + id.toUpperCase(), as:'item', id, state:'44e21c90', named:true, model:null, style:null, name:'Piece ' + id.slice(0, 4), body:who ? 'jason' : 'lucia', who, place:{cat:'tops', slot:'025dd593'},
      colour:null, template:false, pic:null, credit:null, url:null, way, why:null, use:way === 'near' ? {id:'bb' + id.slice(2), state:'d0e9dcbf', src:'shop', name:'Close ' + id.slice(0, 4), c:[]} : null, colours:[], like:[], ...more});
    const none = it('aa000009', 'none'), SET = {code:'XO1-L-TEST', who:0, name:'Beach <b>night</b>', look:{id:'mandy', name:'Mandy'}, lookGone:false, items:[it('aa000001', 'shop'), it('aa000002', 'near'), it('aa000003', 'npc'), none], left:2, problem:null};
    const ANSWERS = {ONE:{items:[it('aa000001', 'shop')]}, JASON:{items:[it('cc000001', 'shop', 1)]}, NEAR:{items:[it('aa000002', 'near')]}, SET:{items:[], outfits:[SET]}, BAD:{items:[], outfits:[{code:'XO1-L-BAD', who:null, name:'', look:null, items:[], left:0, problem:'share_checksum'}]},
      TWO:{items:[it('aa000001', 'shop'), it('cc000001', 'shop', 1), it('aa000003', 'npc')]}, CAR:{items:[], said:['car']}, NPC:{items:[it('aa000001', 'shop')], unknown:['0x12345678', '0x12345679', '0x1234567A']}, ODD:{items:[it('aa000001', 'shop')], unknown:['0x12345678']}};
    const answer = b => ({ok:true, items:[], outfits:[], more:0, said:[], unknown:[], npc:[], ...ANSWERS[Object.keys(ANSWERS).find(k=>b.text.includes(k)) || '']});
    const sets = [], undone = [], sides = [], hub = [];
    const more = {tip:true, wearSet:async (n, v)=>{ sets.push([n, v]); return {ok:true, n:v.list.length}; }, hasLook:(n, id)=>id === 'mandy', lookOwn:()=>null, boxOf:(n, id)=>id.startsWith('aa') ? 'top' : 'jacket', boxNow:()=>'top',
      undo:(s, n)=>{ undone.push(s); sides.push(n); }, toHub:text=>hub.push(text), why:code=>'WHY ' + code, keep:()=>'Apply to my save'};
    const k = make({answer, more}), {AP, dom, text, press, worn} = k;
    check(AP.tip() === null && !AP.isOpen() && /id="xt-in"/.test(AP.field()) && /data-ap-tip/.test(AP.field()) && /id="xt-paste"/.test(AP.field()), 'The tip: nothing until something is pasted; the open box has its own small paste field');
    await AP.paste('ONE', {box:'neck'}); await flush();
    check(worn.length === 1 && worn[0][1] === 'aa000001' && AP.tip().box === 'top' && /It’s on\. Press Apply to my save to keep it\./.test(text(dom())) && dom().querySelector('#xt-ok') && dom().querySelector('#xt-undo'),
      'The tip: one piece the game shows, for the character open, is on at once; the tip stands by the box it belongs to, with Keep it and Undo', text(dom()));
    press('apUndo'); check(undone.join() === '1' && !AP.isOpen(), 'The tip: Undo takes it back (one step) and closes the tip');
    worn.length = 0; await AP.paste('JASON', {box:'top'}); await flush();
    check(!worn.length && /This piece is for Jason\. Put it on Jason\?/.test(text(dom())) && dom().querySelector('#xt-yes'), 'The tip: a piece for the other character asks first', text(dom()));
    press('apYes', {i:0}); await flush(); check(worn.length === 1 && worn[0][0] === 1 && /It’s on\./.test(text(dom())), 'The tip: Yes puts it on that character', worn);
    worn.length = 0; await AP.paste('NEAR', {box:'top'}); await flush();
    check(!worn.length && /Put the closest on/.test(text(dom())), "The tip: a piece the game can't show never goes on by itself: its closest one asks for a click", text(dom()));
    press('apWear', {i:0}); await flush(); check(worn.at(-1)?.[1] === 'bb000002' && worn.at(-1)?.[3] === 'd0e9dcbf', 'The tip: then the closest goes on, in the way it is worn');
    worn.length = 0; await AP.paste('ONE', {ask:true}); await flush();
    check(!worn.length && dom().querySelector('#xt-wear-0'), 'The tip: what "Catch what I copy" brings waits for a click (nobody pasted it)');
    // the outfit
    await AP.paste('SET'); await flush();
    let el = dom(); const card = el.querySelector('.ap-set'), tiles = el.querySelectorAll('.ap-tile');
    check(!sets.length && card && AP.tip().box === '' && /Beach <b>night<\/b>/.test(text(card).replace(/&lt;/g, '<').replace(/&gt;/g, '>')) && !card.querySelector('.ap-sett b b') && /4 pieces/.test(text(card)) && tiles.length === 4,
      "The tip: an outfit's code is one card in the middle: its name (as text, never as markup), its pieces", text(card || el));
    check(tiles.map(x=>/\b(ok|near|no)\b/.exec(x.attrs.class)[1]).join() === 'ok,near,ok,no' && /can’t show 1 of them/.test(text(card)) && /Stays out[^.]*Piece aa00, 2 codes we do not know/.test(text(card)), 'The tip: what goes on as itself, what as its closest piece, what stays out by name', text(card));
    check(/Also become Mandy/.test(text(card)) && card.querySelector('#xt-with-0')?.checked !== false && /Put everything on/.test(text(card.querySelector('#xt-set-0'))), 'The tip: the character it was made on comes along, with a tick box; one button puts everything on');
    press('apSet', {k:0}); await flush();
    check(sets.length === 1 && sets[0][0] === 0 && sets[0][1].look === 'mandy' && sets[0][1].list.map(x=>x.id).join() === 'bb000002,aa000001,aa000003' && sets[0][1].left.map(x=>x.id).join() === 'aa000009' && /3 pieces put on\. Press Apply to my save/.test(text(dom())),
      'The tip: everything goes on at once: closest pieces first (never over a real one), with the character', sets[0]);
    sets.length = 0; await AP.paste('SET'); await flush(); press('apWith', {k:0}); press('apSet', {k:0}); await flush();
    check(sets.length === 1 && sets[0][1].look === '', 'The tip: the box unticked, the clothes go on without the character');
    // 2026-12-23 SHARE: a whole look (XO2): its hair, shop items and NPC from IDs go along, what this version lacks is named; "Everything" / "Only the clothes"
    { const W2 = {code:'XO2-L-TEST', who:0, name:'', look:null, lookGone:false, items:[it('aa000001', 'shop')], left:0, problem:null,
        parts:[{code:'0xAABBCCDD', rows:[{kind:'hair', who:0, how:'bb', id:'aabbccdd', name:'Wavy Cut', from:[]}]}, {code:'0x11223344', rows:[{kind:'teeth', who:0, how:'cos', id:'11223344', name:'Gold Grill', from:[]}]}],
        npc:{face:[['aa00ff01', '44e21c90']], hair:[], body:[], outfit:[], dressed:false}, leftNames:[{how:'ink', kind:'', id:'99d36c78', name:''}]};
      const ans2 = b => b.text.includes('WHOLE') ? {ok:true, items:[], outfits:[W2], more:0, said:[], unknown:[], npc:[]} : answer(b);
      const marks = new Map(), K = make({answer:ans2, more:{...more, parts:async ()=>({ok:true}), worked:(c, v)=>{ if (v === true || v === false) marks.set(c, v); return !!marks.get(c); }}});
      sets.length = 0; await K.AP.paste('WHOLE'); await K.flush?.(); await flush();
      let c2 = K.dom().querySelector('.ap-set');
      check(c2 && K.dom().querySelector('#xt-plain-0-0')?.attrs['aria-pressed'] === 'true' && K.dom().querySelector('#xt-plain-0-1') && /Everything/.test(K.text(c2)) && /Only the clothes/.test(K.text(c2))
        && /NPC from IDs/.test(K.text(c2)) && /Wavy Cut/.test(K.text(c2)) && /Gold Grill/.test(K.text(c2)) && /0x99D36C78/.test(K.text(c2)), 'The tip: a whole look shows its parts, its NPC, what this version lacks by name, and the choice Everything / Only the clothes', K.text(c2 || K.dom()));
      K.press('apSet', {k:0}); await flush();
      check(K.dom().querySelector('#xt-worked-0')?.attrs['aria-pressed'] === 'false', 'The tip: a whole look put on has the quiet mark "Worked in my game"');
      K.press('apWorked', {k:0}); check(marks.get('XO2-L-TEST') === true && K.dom().querySelector('#xt-worked-0')?.attrs['aria-pressed'] === 'true', 'The tip: the user sets the mark himself (kept by its code)');
      check(sets.length === 1 && sets[0][1].parts?.length === 2 && sets[0][1].parts.map(x=>x.how).join() === 'bb,cos' && sets[0][1].npc?.face?.length === 1 && sets[0][1].left.some(x=>/0x99D36C78/.test(x.name)), 'The tip: Everything hands the parts, the NPC and the names of what stays out to the Studio', sets[0]?.[1]);
      sets.length = 0; await K.AP.paste('WHOLE'); await flush(); K.press('apWith', {k:0, plain:1}); K.press('apSet', {k:0}); await flush();
      check(sets.length === 1 && !sets[0][1].parts && !sets[0][1].npc && sets[0][1].list.length === 1, 'The tip: Only the clothes hands the clothes alone', sets[0]?.[1]);
      // 2026-12-23 (the lead's live try: a friend's code with Mandy in it said "Outfit for Lucia" and never that Lucia becomes Mandy): the card has
      // her name and face, a line says that she comes along, and after the press who became whom; her own clothes count too. Only the
      // clothes, or only parts of her: none of it
      { const W3 = {...W2, code:'XO2-L-PERSON', look:{id:'mandy', name:'Mandy'}, npc:null, leftNames:[], items:[it('aa000001', 'shop'), it('aa000003', 'npc')]}, P3 = {...W3, code:'XO2-L-HERHAIR', without:['face', 'body', 'clothes']};
        const K3 = make({answer:b=>b.text.includes('PERSON') ? {ok:true, items:[], outfits:[W3], more:0, said:[], unknown:[], npc:[]} : b.text.includes('HERHAIR') ? {ok:true, items:[], outfits:[P3], more:0, said:[], unknown:[], npc:[]} : answer(b),
          more:{...more, facePic:(n, id)=>id === 'mandy' ? '<i class="mandyface"></i>' : '', lookOwn:(n, id)=>id === 'mandy' ? new Set(['aa000003']) : null, parts:async ()=>({ok:true}), wearSet:async (n, v)=>({ok:true, n:v.list.length + (v.parts || []).length})}});
        await K3.AP.paste('PERSON'); await flush();
        const card = () => K3.dom().querySelector('.ap-set'), head = () => K3.text(card().querySelector('.ap-seth'));
        check(/^\s*Mandy\b/.test(head()) && card().querySelector('.ap-setf .mandyface') && /Also become Mandy: face, hair and body/.test(K3.text(card().querySelector('#xt-also-0'))) && !card().querySelector('#xt-with-0'), 'The tip: a whole look with a person in it has her name and face, and says that she comes along', K3.text(card()));
        K3.press('apWith', {k:0, plain:1}); check(/Outfit for Lucia/.test(head()) && !card().querySelector('#xt-also-0') && !card().querySelector('.mandyface'), 'The tip: ... Only the clothes: no word of her', K3.text(card()));
        K3.press('apWith', {k:0, plain:0}); K3.press('apSet', {k:0}); await flush(); await flush();
        check(/Mandy is on\. 4 pieces put on\./.test(K3.text(card())) && !card().querySelector('#xt-also-0'), 'The tip: after the press it says who is on, and the clothes that came with her count', K3.text(card()));
        await K3.AP.paste('HERHAIR'); await flush(); check(/Outfit for Lucia/.test(head()) && !card().querySelector('#xt-also-0'), 'The tip: only parts of a person: the card is not hers', K3.text(card()));
        K3.press('apSet', {k:0}); await flush(); await flush(); check(!/Mandy is on/.test(K3.text(card())), 'The tip: ... and nobody becomes her', K3.text(card())); }
      // pasted into the wrong box: one line says where it went
      worn.length = 0; await K.AP.paste('ONE', {box:'neck'}); await flush();
      check(/it went on Top, not on Neck/.test(K.text(K.dom())), 'The tip: a piece pasted into another box says where it went', K.text(K.dom()));
      await K.AP.paste('ONE', {box:'top'}); await flush();
      check(!/it went on/.test(K.text(K.dom())), 'The tip: ... and says nothing when it is the right box');
      // 2026-12-23 SHARE (the lead's live try): a mixed code says the same three groups by name before and after the press: goes on now / costume
      // pieces (on the figure, in the save only with "Save as an outfit") / stays out; the costume pieces bring the button "Save as an outfit"
      { const MIX = {code:'XO1-J-MIX', who:0, name:'', look:null, lookGone:false, items:[it('aa000001', 'shop', 0, {name:'Mask'}), it('aa000003', 'npc', 0, {name:'Cape'}), it('aa000009', 'none', 0, {name:'Bondage Suit'})], left:0, problem:null};
        const sent = [], outfit = [], M = make({answer:b=>b.text.includes('MIX') ? {ok:true, items:[], outfits:[MIX], more:0, said:[], unknown:[], npc:[]} : answer(b),
          more:{...more, costume:(n, id)=>id === 'aa000003', saveOutfit:()=>outfit.push(1), wearSet:async (n, v)=>{ sent.push(v); return {ok:true, n:1, costume:['Cape'], miss:['Bondage Suit']}; }}});
        await M.AP.paste('MIX'); await flush();
        const before = M.text(M.dom().querySelector('.ap-set'));
        check(/1 go on now/.test(before) && /Costume pieces[^.]*Save as an outfit[^.]*Cape/.test(before) && /Stays out[^.]*Bondage Suit/.test(before), 'The tip: before the press, three groups by name: goes on now, costume pieces, stays out', before);
        M.press('apSet', {k:0}); await flush(); await flush();
        const after = M.text(M.dom().querySelector('.ap-set'));
        check(sent.length === 1 && sent[0].list.length === 2 && /Costume pieces[^.]*Cape/.test(after) && /Stays out[^.]*Bondage Suit/.test(after) && !/2 pieces put on/.test(after) && M.dom().querySelector('#xt-outfit-0'),
          'The tip: after the press the same groups, the number is what really went in, and "Save as an outfit" is there', after);
        M.press('apOutfit', {k:0}); check(outfit.length === 1, 'The tip: "Save as an outfit" hands it to the studio’s own way'); }
      // codes nobody has a record of: what players call them, and honestly why they can't go on yet; the others as before
      const {tip:_tip, ...bm} = more, Hd = make({answer:b=>b.text.includes('HEARD') ? {ok:true, items:[it('aa000001', 'shop')], outfits:[], more:0, said:[], unknown:['0x99D36C78', '0xC3EEC734', '0x12345678'], npc:[],
        heard:[{code:'0x99D36C78', said:'spider web chest tattoos', why:'norecord', like:''}, {code:'0xC3EEC734', said:'', why:'typo', like:'0xC3EEC7E4'}, {code:'<b>', said:'x', why:'norecord'}]} : answer(b), more:bm});
      Hd.AP.input({id:'ap-text', value:'see 0x99D36C78 HEARD'}); await flush(); await flush(); if (!/Players call/.test(Hd.text(Hd.dom()))) { Hd.press('apRead'); for (let q = 0; q < 6; q++) await flush(); }
      const ht = Hd.text(Hd.dom());
      check(/Players call 0x99D36C78: “spider web chest tattoos”\. It can’t go on yet/.test(ht) && /0xC3EEC734 This looks like a typo of 0xC3EEC7E4/.test(ht) && /Codes we do not know: 0x12345678/.test(ht) && !/<b>/.test(ht),
        'Paste anything: a code players named says what they call it and why it can’t go on yet; the rest stay "Codes we do not know"', ht);
    }
    await AP.paste('BAD'); await flush(); check(/WHY share_checksum/.test(text(dom())) && !dom().querySelector('#xt-set-0'), 'The tip: a broken code says why, and offers nothing');
    sets.length = 0; await AP.paste('TWO'); await flush();
    check(dom().querySelectorAll('.ap-set').length === 2 && dom().querySelector('#xt-s-0').attrs['data-who'] === '0' && dom().querySelector('#xt-s-1').attrs['data-who'] === '1', 'The tip: a list of pieces for both characters: one card each, the open one first');
    // each card is on its own: its Undo takes its own character back, "Keep it" and "No" only put that card away, the x closes all
    undone.length = 0; sides.length = 0; press('apSet', {k:0}); await flush(); press('apSet', {k:1}); await flush();
    check(sets.length === 2 && /Piece cc00/.test(text(dom().querySelector('#xt-s-1 .ap-name'))) && /It’s on\. Press Apply to my save to keep it\./.test(text(dom().querySelector('#xt-s-1'))) && !/\b1 pieces/.test(text(dom())), 'The tip: one thing for a character has its own name and is no "1 pieces"', text(dom()));
    check(dom().querySelector('#xt-undo')?.attrs['data-u'] === 's1' && dom().querySelector('#xt-undo-s0')?.attrs['data-u'] === 's0' && dom().querySelector('#xt-ok')?.attrs['data-u'] === 's1', 'The tip: both on: each card has its own Undo and Keep it, the newest one is the keyboard’s');
    press('apUndo', {u:'s0'}); check(undone.join() === '1' && sides.join() === '0' && AP.isOpen() && dom().querySelector('#xt-set-0') && !dom().querySelector('#xt-set-1') && dom().querySelector('#xt-undo')?.attrs['data-u'] === 's1', 'The tip: Undo on one card takes only its own character back, the other stays on', [undone, sides]);
    press('apClose', {u:'s1'}); check(AP.isOpen() && !dom().querySelector('#xt-s-1') && dom().querySelector('#xt-set-0'), 'The tip: Keep it on one card: the other one still waits');
    press('apSet', {k:0}); await flush(); press('apUndo', {u:'s0'}); check(undone.join() === '1,1' && sides.join() === '0,0' && !AP.isOpen(), 'The tip: Undo on the last card closes the tip, and what was kept stays', [undone, sides]);
    await AP.paste('TWO'); await flush(); press('apClose', {u:'s0'}); check(AP.isOpen() && !dom().querySelector('#xt-s-0'), 'The tip: No on one card, the other stays'); press('apClose', {u:'s1'}); check(!AP.isOpen(), 'The tip: No on the last one closes it');
    await AP.paste('TWO'); await flush(); press('apClose'); check(!AP.isOpen(), 'The tip: the x closes all cards'); sets.length = 0; undone.length = 0;
    await AP.paste('CAR'); check(hub.join() === 'CAR' && !AP.isOpen(), 'The tip: a code that is no clothing (a car) goes to the window of Paste a code');
    await AP.paste('NPC'); check(hub.length === 2 && !AP.isOpen(), "The tip: a character's whole list of IDs goes there too"); hub.length = 0;
    worn.length = 0; await AP.paste('ODD'); await flush(); check(!hub.length && worn.length === 1 && /Codes we do not know: 0x12345678/.test(text(dom())), 'The tip: a piece and one code nobody knows: the piece goes on, the code is named', text(dom())); AP.close(); worn.length = 0;
    await AP.paste('NPC', {box:'top'}); await flush(); check(!hub.length && AP.isOpen(), 'The tip: with a box open the piece itself is meant');
    // an NPC's hash code (engine/npc_code.py): who it is, and one click puts the whole person on
    { const P = (x = {}) => ({kind:'npc', model:'cs_dook', name:'Dook', same:false, total:1, rows:[{who:'jason', look:'dook', id:'dook', name:'Dook'}], ...x}), put = [];
      let says = {ok:true};
      const codes = {H1:P(), H2:P({name:null, model:'s_f_x_00', total:12, rows:Array.from({length:12}, (_, i)=>({who:'lucia', look:'l' + i, name:'<b>Girl ' + i}))}), H3:P({kind:'known', model:'cs_rafanavarro', name:'Rafa', total:0, rows:[]}),
        H4:P({kind:'player', name:'Lucia', rows:[]}), H5:P({kind:'left', name:null, model:null, rows:[]}), H6:P({kind:'face'}), H7:P({kind:'list'}), H8:{...P(), kind:'<x>'}, H9:P({rows:[{who:'jason', look:'a"b', name:'x'}, {who:'jason'}, null]})};
      const answer2 = b => { if (/LINK3/.test(b.text)) return {ok:true, items:[], outfits:[], more:0, said:[], unknown:[], npc:[{model:'cs_vicki', label:'Vicki', outfit:3}, {model:'cs_vicki', label:'Vicki', outfit:null}], person:P({model:'cs_vicki', name:'Vicki', rows:[{who:'lucia', look:'vicki', name:'Vicki'}]})};
        const h = Object.keys(codes).find(k=>b.text.includes(k)); return {ok:true, items:/ONE/.test(b.text) ? [it('aa000001', 'shop')] : [], outfits:[], more:0, said:[], unknown:h === 'H7' ? ['0x12345678'] : [], npc:[], person:h ? codes[h] : null}; };
      const pmore = {...more, person:async (n, look, o)=>{ put.push([n, look, o?.name]); return says; }}, q = make({answer:answer2, more:pmore});
      worn.length = 0; hub.length = 0;
      await q.AP.paste('H1', {box:'top'}); await flush();
      check(!put.length && !hub.length && /This is the code of Dook\./.test(q.text(q.dom())) && q.dom().querySelector('#xt-person')?.attrs['data-kind'] === 'npc' && /Put this NPC on/.test(q.text(q.dom().querySelector('#xt-npc-0'))),
        "The tip: an NPC's hash code says who it is and waits for one click", q.text(q.dom()));
      says = {ok:false, why:'NOT THIS ONE'}; q.press('apNpc', {k:0}); await flush();
      check(put.length === 1 && put[0].join() === '1,dook,Dook' && q.AP.isOpen() && /NOT THIS ONE/.test(q.text(q.dom())), 'The tip: a refusal is told in the tip, which stays open', q.text(q.dom()));
      says = {ok:true}; q.press('apNpc', {k:0}); await flush(); check(put.length === 2 && !q.AP.isOpen(), "The tip: put on: the tip closes, the Look builder's own line says it");
      await q.AP.paste('H1 ONE', {box:'top'}); await flush();
      check(!q.worn.length && q.dom().querySelector('#xt-npc-0') && q.dom().querySelector('#xt-wear-0'), 'The tip: an NPC and one piece in one text: nothing goes on by itself, both wait for a click');
      await q.AP.paste('H2'); await flush();
      check(/12 people share this code\. Pick one:/.test(q.text(q.dom())) && q.dom().querySelectorAll('.ap-prow').length === 8 && !q.dom().querySelector('.ap-prow b b'), 'The tip: one code of a crowd: up to eight faces to pick from, names as text');
      q.press('apNpc', {k:7}); await flush(); check(put.at(-1).slice(0, 2).join() === '0,l7', 'The tip: the picked one of them goes on, on Lucia'); q.press('apNpc', {k:99}); await flush(); check(put.length === 3, 'The tip: no such row, nothing happens');
      for (const [h, re] of [['H3', /This NPC is in the game, but their face data is not known yet\./], ['H4', /This is Lucia, your own character\./], ['H5', /./], ['H6', /This is the code of a face\. It belongs to:/]]) {
        await q.AP.paste(h); await flush(); check(re.test(q.text(q.dom().querySelector('#xt-person'))) && !!q.dom().querySelector('#xt-npc-0') === (h === 'H6'), `The tip: ${codes[h].kind}: told in plain words, a button only where there is somebody to put on`, q.text(q.dom())); }
      await q.AP.paste('H8'); await flush(); check(!q.dom()?.querySelector?.('#xt-person'), 'The tip: an answer of another shape is never shown');
      await q.AP.paste('H9'); await flush(); check(!q.dom().querySelector('#xt-npc-0'), 'The tip: a row without a proper look has no button');
      await q.AP.paste('LINK3'); await flush();
      check(/This is the code of Vicki\./.test(q.text(q.dom())) && /Vicki, outfit 3/.test(q.text(q.dom())) && !/Character: Vicki/.test(q.text(q.dom())), "The tip: a link to an NPC's third outfit: the person, and which outfit was meant", q.text(q.dom()));
      hub.length = 0; await q.AP.paste('H7'); await flush(); check(hub.join() === 'H7', "The tip: a person's whole list goes to the window that builds exactly that person");
      const {tip:_, ...bar} = pmore, B2 = make({answer:answer2, more:bar}); B2.AP.input({id:'ap-text', value:'the NPC H1 !'}); await flush(); await flush();
      check(/This is the code of Dook\./.test(B2.text(B2.dom())) && B2.dom().querySelector('#ap-npc-0'), "Paste anything: an NPC's hash code in the bar: the same card");
      B2.press('apNpc', {k:0}); await flush(); check(/It’s on\./.test(B2.text(B2.dom().querySelector('#ap-person'))), 'Paste anything: and its button says it is done');
      const B3 = make({answer:answer2, more:{...bar}, blocked:true}); B3.AP.input({id:'ap-text', value:'the NPC H1 !'}); await flush(); await flush(); const n0 = put.length; B3.press('apNpc', {k:0}); await flush();
      check(put.length === n0, 'Paste anything: while the page is busy nobody goes on');
      const d = make(); d.AP.input({id:'ap-text', value:'0xFDADEBBB'}); await flush(); await flush(); check(/This is the code of Dook\./.test(d.text(d.dom())), "Paste anything: the demo knows Dook's code");
      for (const lang of LANGS) for (const h of Object.keys(codes)) { const L = make({answer:answer2, more:bar, lang}); L.AP.input({id:'ap-text', value:'npc ' + h}); await flush(); await flush();
        const out = L.AP.bar().replace(/data-[a-z]+="[^"]*"/g, ''); check(!/undefined|null|NaN|\{\w+\}/.test(out), `Paste anything (${lang}, ${h}): every word there`); }
      hub.length = 0; }
    // a code that is no clothes (engine/part_code.py): hair, a beard, a tattoo, body sliders go on like a piece; the rest says what it is
    { const R = (kind, who, how, id, x = {}) => ({kind, who, how, id, name:'', from:[], more:0, at:null, look:'', ...x}), Q = (code, ...rows) => ({code, rows}), put = [], back = [], who = [];
      const HAIR = Q('0x332BB5D4', R('hair', 0, 'bb', '332bb5d4', {name:'Long <b>braid</b>'})), BEARD = Q('0x0796BBB2', R('beard', 1, 'lp', 'j-beard-0796bbb2', {from:['The Destroyer'], more:2})), INK = Q('0x5F0F2930', R('tattoo', 0, 'ink', '5f0f2930', {name:'Fire'}));
      const BARS = Q('', R('sliders', null, 'body', '', {name:'Butt: shape', shape:{c3f0ff7d:'e3a5b95a', evil:'x', aaaaaaaa:'"><b>'}, n:3})), EYES = Q('0x02396304', R('body', 0, null, 'eyes', {from:['Vicki'], look:'vicki'})), PLACE = Q('0xEA24B45E', R('layer', null, null, 'ea24b45e'));
      const TEXTS = {P1:{parts:[HAIR]}, P2:{parts:[BEARD]}, P3:{parts:[BARS]}, P4:{parts:[EYES]}, P5:{parts:[PLACE]}, P6:{items:[it('aa000001', 'shop')], parts:[HAIR, INK, BEARD, BARS]}, P7:{parts:[EYES, Q('0x99999999', R('body', 0, null, 'hands', {from:['Vicki']}))]},
        P8:{parts:[HAIR, EYES], items:[it('aa000001', 'shop')]}, P9:{parts:[{code:'0x12345678', rows:[{kind:'<x>'}, null]}, 7]}, PA:{parts:[Q('0xA0247E2D', R('slider', null, null, 'a0247e2d', {name:'Weight: chest'}))]}, PB:{parts:[HAIR], unknown:['0x12345678']},
        WHOLE1:{said:['SGBODY1-ok']}, WHOLE2:{said:['AXBODY1-OK']}, WHOLE3:{said:['SGBODY1-bad']},
        PC:{parts:[Q('0x02851771', R('colour', 0, 'bb', '02851771', {name:'Copper'}), R('colour', 1, 'bb', '02851771', {name:'Copper J'}))]},
        QT:{parts:[Q('0xAB12CD34', R('skin', 0, 'lp', 'l-skin-ab12cd34', {from:['Bones'], what:'tattoo', part:'rforearm'}))]}, QM:{parts:[Q('0xCD34AB12', R('tattoos', 0, 'lp', 'l-tattoos-cd34ab12', {from:['Camila'], what:'makeup', part:'lipstick'}))]}};
      const answer3 = b => ({ok:true, items:[], outfits:[], more:0, said:[], unknown:[], npc:[], person:null, ...TEXTS[Object.keys(TEXTS).find(k=>b.text.includes(k)) || 'P9']});
      let says = null; const pm = {...more, parts:async (n, rows)=>{ put.push([n, rows.map(x=>x.kind).join('+')]); return says || (rows.some(x=>x.how === 'body') ? {ok:true, step:false, text:'BODY TEXT', undo:()=>back.push(1)} : {ok:true}); },
        bodyCode:t=>/SGBODY1-ok/.test(t) ? {kind:'sg', who:null, shape:{c3f0ff7d:'e3a5b95a', e740422f:'aabbccdd'}, hair:null, tattoos:[], name:'', n:2} : /AXBODY1-OK/.test(t) ? {kind:'ax', who:1, shape:{c3f0ff7d:'e3a5b95a', e740422f:'aabbccdd', bad:'x'}, hair:{style:'1db87671', beard:'43987b75', evil:'11111111'}, tattoos:['5f0f2930', 'zz'], name:'My <i>gym</i> guy', n:2} : null,
        partName:(n, x)=>x.how === 'lp' ? x.from[0] + '’s ' + x.kind : '', partPic:(n, x)=>x.how === 'bb' ? '<i class="hp"></i>' : '', person:async (n, look)=>{ who.push([n, look]); return {ok:true}; }};
      const q = make({answer:answer3, more:pm}), tx = () => q.text(q.dom());
      undone.length = 0; hub.length = 0;
      await q.AP.paste('P1', {box:'top'}); await flush();
      check(put.join() === '0,hair' && q.AP.tip().box === '' && /Long <b>braid<\/b>/.test(tx().replace(/&lt;/g, '<').replace(/&gt;/g, '>')) && !q.dom().querySelector('.ap-name b') && /It’s on\. Press Apply to my save to keep it\./.test(tx()) && q.dom().querySelector('.hp') && q.dom().querySelector('#xt-undo'),
        'The tip: a hairstyle’s code, for the character open: it is on at once, with its picture, its name as text, Keep it and Undo', tx());
      q.press('apUndo'); check(undone.join() === '1' && !back.length && !q.AP.isOpen(), 'The tip: Undo takes the hair back like a piece');
      put.length = 0; await q.AP.paste('P2'); await flush();
      check(!put.length && /The Destroyer’s beard/.test(tx()) && /This is for Jason\. Put it on Jason\?/.test(tx()) && q.dom().querySelector('#xt-yes')?.attrs['data-q'] === '0' && q.dom().querySelector('.ap-pic .ap-ico') && !/No picture/i.test(tx()), 'The tip: a beard of the other character asks first (no picture of it: its icon, no words over it)', tx());
      q.press('apYes', {q:0}); await flush(); check(put.join() === '1,beard' && /It’s on\./.test(tx()), 'The tip: Yes puts it on him');
      undone.length = 0; put.length = 0; await q.AP.paste('P3'); await flush();
      check(put.join() === '0,sliders' && /BODY TEXT/.test(tx()) && Object.keys(q.AP._state().res.parts[0].rows[0].shape).join() === 'c3f0ff7d', 'The tip: positions of the body sliders go on, only real codes of them; the Look builder’s own words say it is in the changes', tx());
      q.press('apUndo'); check(back.length === 1 && !undone.length, 'The tip: their Undo gives the body back, and no step of the look');
      put.length = 0; await q.AP.paste('P4'); await flush();
      check(!put.length && !hub.length && /A part of the face or body of Vicki\. It only comes with the whole character\./.test(tx()) && /Put this NPC on/.test(tx()) && !/undefined|null/.test(tx()), 'The tip: eyes say whose they are, and offer the whole character', tx());
      q.press('apWear', {q:0}); await flush(); check(who.join() === '0,vicki' && !q.AP.isOpen(), 'The tip: one click puts that character on');
      await q.AP.paste('P5'); await flush(); check(/is a place on the body, not a piece/.test(tx()) && !q.dom().querySelector('.ap-btn.main'), 'The tip: a place’s number says so, with no button', tx());
      await q.AP.paste('PA'); await flush(); check(/number of a body slider: Weight: chest/.test(tx()) && !q.dom().querySelector('.ap-btn.main'), 'The tip: a slider’s own number says so', tx());
      put.length = 0; sets.length = 0; await q.AP.paste('P6'); await flush();
      const cards6 = q.dom().querySelectorAll('.ap-set');
      check(!put.length && cards6.length === 2 && q.dom().querySelectorAll('#xt-s-0 .ap-tile').length === 4 && q.dom().querySelectorAll('#xt-s-1 .ap-tile').length === 1 && !q.dom().querySelector('.ap-part'), 'The tip: a shirt, hair, a tattoo, sliders and a beard in one text: one card a character, everything in it', q.dom().querySelectorAll('.ap-tile').length);
      q.press('apSet', {k:0}); await flush(); check(sets.length === 1 && sets[0][1].list.length === 1 && sets[0][1].parts.map(x=>x.kind).join() === 'hair,tattoo,sliders', 'The tip: one button puts all of it on that character', sets[0]);
      await q.AP.paste('P7'); check(hub.join() === 'P7' && !q.AP.isOpen(), 'The tip: several parts of a face or body: a whole person, for the window that builds exactly that one');
      hub.length = 0; await q.AP.paste('P8'); check(hub.join() === 'P8', 'The tip: clothes, hair and eyes with no box open: a whole person too'); hub.length = 0;
      await q.AP.paste('PB'); await flush(); check(!hub.length && put.at(-1)?.join() === '0,hair' && /Codes we do not know: 0x12345678/.test(tx()), 'The tip: hair and a code nobody knows: the hair goes on, the other is named', tx());
      await q.AP.paste('P9'); await flush(); check(!q.dom().querySelector('.ap-part') && !/undefined|<x>/.test(tx()), 'The tip: an answer of another shape is never shown', tx());
      // 2026-12-23 SHELF (part_code.py what / part): a tattoo or make-up of another character says what and where, not "Tattoos and skin marks"
      { if (!q.sb.UI_COPY.en.lpP_rforearm) new Function('window', read('look-parts.locales.js'))(q.sb);   // (the words of ui/look-parts.locales.js, as index.html loads them)
        const U0 = q.sb.UI_COPY.en, rr = [], tt = [];
        for (const k of ['QT', 'QM']) { await q.AP.paste(k); await flush(); rr.push(q.AP._state().res?.parts?.[0]?.rows?.[0] || null); tt.push(tx()); }
        check(rr[0]?.what === 'tattoo' && rr[0]?.part === 'rforearm' && rr[1]?.what === 'makeup' && rr[1]?.part === 'lipstick', 'Paste anything: a part row keeps what it is and where (part_code.py)', JSON.stringify(rr));
        if (U0.lpP_rforearm && U0.lpP_lipstick) check(tt[0].includes(U0.apPartTat.replace('{part}', U0.lpP_rforearm)) && tt[1].includes(U0.lpP_lipstick.charAt(0).toUpperCase() + U0.lpP_lipstick.slice(1)),
          'Paste anything: “Tattoo: right forearm” and “Lipstick”, not the kind’s word', tt.join(' || '));
        else console.log('any-piece: lpP_ words are not on this page (look-parts.locales.js not loaded here): the words were not checked'); }
      // a whole body as text: ours with hair and tattoos, Save Garage's with the body alone; one with a mistake goes to the window that says which
      put.length = 0; back.length = 0; await q.AP.paste('WHOLE1 SGBODY1-ok'); await flush();
      check(!hub.length && put.join() === '0,sliders' && q.AP._state().res.parts[0].rows[0].whole === true && q.AP._state().res.said.length === 0 && /2 body sliders/.test(tx()) && q.dom().querySelector('.ap-ico'), 'The tip: a whole body code goes on at once, for the character open', tx());
      q.press('apUndo'); check(back.length === 1, 'The tip: and Undo gives the old body back');
      sets.length = 0; await q.AP.paste('WHOLE2 AXBODY1-OK'); await flush();
      check(!hub.length && q.dom().querySelectorAll('.ap-set').length === 1 && q.dom().querySelectorAll('.ap-tile').length === 4 && /My <i>gym<\/i> guy · 2 body sliders/.test(tx().replace(/&lt;/g, '<').replace(/&gt;/g, '>')) && !q.dom().querySelector('.ap-tile i:not(.hp)'), 'The tip: our own body code: body, hairstyle, beard and tattoo on one card, its name as text', tx());
      q.press('apSet', {k:0}); await flush(); check(sets.length === 1 && sets[0][0] === 1 && sets[0][1].parts.map(x=>x.kind + (x.whole ? '!' : '')).join() === 'sliders!,hair,beard,tattoo' && Object.keys(sets[0][1].parts[0].shape).length === 2, 'The tip: one button puts all of it on the character it was made for', sets[0]);
      await q.AP.paste('WHOLE3 SGBODY1-bad'); check(hub.join() === 'WHOLE3 SGBODY1-bad', 'The tip: a body code with a mistake goes to the window that says what is wrong', hub); hub.length = 0;
      put.length = 0; await q.AP.paste('PC'); await flush(); const j = make({side:1, answer:answer3, more:pm}); await j.AP.paste('PC'); await flush(); check(put.join('|') === '0,colour|1,colour', 'The tip: a colour both characters can have goes on the one that is open', put);
      says = {ok:false, why:'NO BEARD THERE'}; await q.AP.paste('P1'); await flush(); check(/NO BEARD THERE/.test(tx()) && !q.dom().querySelector('#xt-undo'), 'The tip: a refusal is told, with nothing to undo', tx()); says = null;
      const {tip:_t, ...bar} = pm, B4 = make({answer:answer3, more:bar}); put.length = 0; B4.AP.input({id:'ap-text', value:'all of it: P6'}); await flush(); await flush();
      check(B4.dom().querySelectorAll('.ap-card').length === 5 && B4.dom().querySelector('#ap-all') && B4.dom().querySelector('#ap-part-0') && /Hairstyle/.test(B4.text(B4.dom().querySelector('#ap-q-0'))), 'Paste anything: in the box each of them is a card, with Put all on');
      B4.press('apAll'); await flush(); check(!put.length && B4.dom().querySelector('#ap-yes'), 'Paste anything: Put all on asks first when one is for the other character'); B4.press('apYes', {all:1}); await flush(); await flush();
      check(put.map(x=>x.join()).join('|') === '0,hair|0,tattoo|1,beard|0,sliders' && /5 pieces put on/.test(B4.text(B4.dom())), 'Paste anything: then each goes on its own character', put);
      let copied = ''; B4.sb.navigator.clipboard = {writeText:async s=>{ copied = s; }}; B4.press('apCopy', {q:0}); await flush(); check(/^XO2-L-[0-9A-Z]+(?:-[0-9A-Z]+)+$/.test(copied) && !/0x[0-9A-F]{8}|SG[A-Z]*\d*-/i.test(copied), 'Paste anything: Copy code copies a part’s code too: our own XO2 code of it (2026-12-24 rule 14)', copied);
      const B5 = make({answer:answer3, more:bar, blocked:true}); put.length = 0; B5.AP.input({id:'ap-text', value:'the hair P1'}); await flush(); await flush(); B5.press('apWear', {q:0}); await flush(); check(!put.length && /Wait until the page is ready/.test(B5.text(B5.dom())), 'Paste anything: while the page is busy no hair goes on');
      const d = make({more:{parts:async ()=>({ok:true})}}); d.AP.input({id:'ap-text', value:'a187dec1 43987b75 e3a5b95a ea24b45e'}); await flush(); await flush(); check(d.dom().querySelectorAll('.ap-part').length === 4 && /Chapter 2 waves/.test(d.text(d.dom())), 'Paste anything: the demo knows a hairstyle, a beard and a slider');
      for (const lang of LANGS) { const L = make({answer:answer3, more:bar, lang}), T = make({answer:answer3, more:pm, lang}); for (const h of Object.keys(TEXTS)) {
        L.AP.input({id:'ap-text', value:'some codes ' + h}); await flush(); await flush(); const a = L.AP.bar(); check(L.AP._state().res?.parts?.length !== undefined && (h === 'P9' || h === 'WHOLE3' || L.AP._state().res.parts.length), `Paste anything (${lang}, ${h}): read`); L.press('apWear', {q:0}); await flush(); await T.AP.paste(h); await flush();
        const out = (a + L.AP.bar() + (T.AP.tip()?.html || '')).replace(/data-[a-z]+="[^"]*"/g, ''); check(!/undefined|null|NaN|\{\w+\}/.test(out), `Paste anything (${lang}, ${h}): every word there`, out.match(/.{30}(?:undefined|null|NaN|\{\w+\}).{10}/)?.[0]); } }
      hub.length = 0; undone.length = 0; }
    // 2026-12-24 BODYCODE (the owner: "it depends if it's for male or female. It will tell us something smart"): a whole body pasted, with the real
    // ui/body-code.js, the Body Sliders page's own names and amounts (BodyPage.list), two bodies kept apart, and the studio that turns to the one it goes on
    { const D = JSON.parse(/const CH_BODY = (\{.*\});/.exec(read('mock.js'))[1]), TB = D.sliders, PB = [0, 1].map(n=>D.presets.filter(p=>p.inv === n));
      const OWNER = 'SGBODY1-2aa94b1d.0a1e6220.530fa87a.8418f394.e0b6a8d3.f10db4ee.effbd5b5.e48058f0.d760c515.49683ef3.b74d436f.46370feb.cd69fc43.4cd94fab.66a13844.14d7cb92.951ec607.62f1a97c.e0ca00f5.715e8f1f.917f47d3.e50b1137.e619434a.8dcf88df';
      const kitOf = (name, a) => { const s = TB.find(x=>x.name === name); return [s.id, s.opts.find(o=>Math.abs(o[0] - a) < 1e-9)[1]]; };
      const ODD = 'SGBODY1-' + [kitOf('Weight: belly', -0.6), kitOf('Weight: thigh', -0.6), kitOf('Weight: hip', -0.4), kitOf('Muscle: calf', 0.4), kitOf('Chest: lift', 0.2)].map(x=>x[1]).join('.');   // nobody's body
      const SG1J = {code:'SG1-J-TEST', who:1, name:'', look:null, lookGone:false, items:[{in:'0xCC000001', as:'item', id:'cc000001', state:'44e21c90', named:true, model:null, style:null, name:'Piece cc00', body:'jason', who:1, place:{cat:'tops', slot:'025dd593'}, way:'shop', use:null, colours:[], like:[]}], left:0, problem:''};
      const answerB = b => ({ok:true, items:[], outfits:/SG1-J-TEST/.test(b.text) ? [SG1J] : [], more:0, said:[...b.text.matchAll(/(?<![A-Za-z0-9_\/-])(?:SG|XO|AX)(?:BODY|NPC)\d-[^\s]{0,6000}/gi)].map(m=>m[0]), unknown:[], npc:[], person:null, parts:[]});
      const START = [{[kitOf('Weight: belly', 0.2)[0]]:kitOf('Weight: belly', 0.2)[1]}, {[kitOf('Muscle: back', 0.4)[0]]:kitOf('Muscle: back', 0.4)[1]}];
      const box = ({side = 0, lang = 'en', full = true, tip = true} = {}) => { let k = null; const cur = {side}, bodies = START.map(x=>({...x})), log = [];
        const host = {lang:()=>lang, esc:s=>String(s), ch:()=>({body:{table:()=>TB, amountOf:(id, kit)=>TB.find(s=>s.id === id)?.opts.find(o=>o[1] === kit)?.[0] ?? null}})};
        const {tip:_x, ...noTip} = more;
        const mB = {...(tip ? more : noTip), side:()=>cur.side,
          parts:async (n, rows)=>{ log.push(n + ',' + rows.map(x=>x.kind + (x.whole ? '!' : '')).join('+')); cur.side = n; const b = rows.find(x=>x.how === 'body'); if (!b) return {ok:true};
            const was = JSON.stringify(bodies[n]); bodies[n] = {...b.shape}; return {ok:true, step:false, text:`The body of ${['Lucia', 'Jason'][n]} has changed.`, undo:()=>{ bodies[n] = JSON.parse(was); }}; },
          bodyCode:t=>{ const B = k.sb.BodyCode, r = B.takes(t) ? B.read(t, TB) : null; return r && !r.error ? {...r, n:B.count(r.shape)} : null; },
          ...(full ? {bodyWhose:(r, t, c)=>k.sb.BodyCode.whose(r, t, c, {table:TB, presets:PB}), bodyList:shape=>k.sb.BodyPage.list(host, shape)} : {})};
        k = make({answer:answerB, more:mB, lang, side}); new Function('window', 'module', read('body-code.js'))(k.sb, undefined);
        return {...k, cur, bodies, log, tx:()=>k.text(k.dom())}; };
      const same = (b, i) => JSON.stringify(b.bodies[i]) === JSON.stringify(START[i]);
      // the owner's own code, alone, with Lucia open: it is Jason's "YN", it goes on Jason at once and the studio turns to him
      { const b = box(), Y = k => b.sb.BodyCode.read(OWNER, TB).shape;
        await b.AP.paste(OWNER); await flush(); const card = b.dom().querySelector('.ap-bodyc'), t = b.tx();
        check(b.log.join('|') === '1,sliders!' && b.cur.side === 1 && JSON.stringify(b.bodies[1]) === JSON.stringify(Y()) && same(b, 0) && !b.dom().querySelector('#xt-yes') && !hub.length,
          'Body code (the owner’s code): it goes on Jason at once, with Lucia open, and the studio turns to Jason; Lucia’s body stays', b.log.join('|'));
        check(card && /^YN\b/.test(b.text(card.querySelector('.ap-name'))) && t.includes('We know this body: “YN”, for Jason.') && t.includes('24 body sliders') && t.includes('In short: very muscular.') && t.includes('Muscles +80 everywhere')
          && /Butt roundness \+100/.test(t) && /Chest lift \+80/.test(t) && /Chest height \+20/.test(t) && !/Muscle: |Weight: /.test(t) && card.querySelectorAll('.ap-bbar').length === 11 && b.dom().querySelector('#xt-ok') && b.dom().querySelector('#xt-undo')
          && /Put it on Lucia instead/.test(b.text(b.dom().querySelector('#xt-other'))), 'Body code (the owner’s code): the card says “YN”, for Jason, in plain words, and lists every slider with its amount (Muscles +80 everywhere), OK, Undo, Put it on Lucia instead', t);
        b.press('apList', {q:0}); await flush(); const shut = b.dom(); b.press('apList', {q:0}); await flush();
        check(shut.querySelector('#xt-list-0')?.attrs['aria-expanded'] === 'false' && !shut.querySelector('.ap-bl') && b.dom().querySelector('#xt-list-0')?.attrs['aria-expanded'] === 'true' && b.dom().querySelector('.ap-bl'), 'Body code: its list closes and opens');
        b.press('apMove', {q:0}); await flush(); await flush();
        check(b.log.join('|') === '1,sliders!|0,sliders!' && same(b, 1) && JSON.stringify(b.bodies[0]) === JSON.stringify(Y()) && b.cur.side === 0 && /It’s on Lucia now\./.test(b.tx()) && /Put it on Jason instead/.test(b.tx()),
          'Body code: “Put it on Lucia instead”: Jason’s body is exactly as before, Lucia has it, the studio turns to her', b.tx());
        b.press('apUndo', {u:'q0'}); await flush();
        check(same(b, 0) && same(b, 1) && !b.AP.isOpen() && !undone.length, 'Body code: then Undo gives both bodies back exactly as they were, and the tip closes'); }
      // a word in the message, several languages: on that one, even when the other one is open
      for (const [text, n, side] of [['my Lucia build: ' + OWNER, 0, 1], ['ルシア用 ' + OWNER, 0, 1], ['cuerpo de mujer ' + OWNER, 0, 1], ['Джейсон: ' + OWNER, 1, 0], ['für Männer ' + OWNER, 1, 0], ['남캐 ' + OWNER, 1, 0]]) {
        const b = box({side}); await b.AP.paste(text); await flush();
        check(b.log.join() === n + ',sliders!' && b.cur.side === n && b.tx().includes(`The message says it’s for ${['Lucia', 'Jason'][n]}.`) && /YN/.test(b.text(b.dom().querySelector('.ap-bodyc .ap-name'))),
          `Body code: “${text.slice(0, 18)}…”: the message says it is for ${['Lucia', 'Jason'][n]}, so it goes on ${['Lucia', 'Jason'][n]}`, b.tx()); }
      // a body nobody knows: on the one who is open, and the card says plainly that the code doesn't tell; the other button and Undo
      { const b = box({side:1}); await b.AP.paste('look at this ' + ODD); await flush(); const t = b.tx();
        check(b.log.join() === '1,sliders!' && b.cur.side === 1 && t.includes('The code doesn’t say for whom. It’s on Jason now.') && /^5 body sliders/.test(b.text(b.dom().querySelector('.ap-bodyc .ap-name'))) && t.includes('In short: muscular, slim.')
          && /Belly size −60/.test(t) && /Calf muscle \+40/.test(t) && b.dom().querySelector('.ap-bodyc .ap-way.warn') && /Put it on Lucia instead/.test(b.text(b.dom().querySelector('#xt-other'))), 'Body code: a body nobody knows goes on the one who is open, and the card says the code doesn’t tell (no guess)', t);
        b.press('apMove', {q:0}); await flush(); await flush();
        check(same(b, 1) && b.cur.side === 0 && b.log.join('|') === '1,sliders!|0,sliders!' && b.tx().includes('The code doesn’t say for whom. It’s on Lucia now.'), 'Body code: and “Put it on Lucia instead” moves it', b.tx());
        b.press('apUndo', {u:'q0'}); await flush(); check(same(b, 0) && same(b, 1), 'Body code: Undo after the move: both bodies exactly as before'); }
      // our own XOBODY1: it holds its person and its name
      { const X = box().sb, code = 'here: ' + (await (async () => { const B = box(); return B.sb.BodyCode.PLAYERS[6]; })()), b = box(); await b.AP.paste(code); await flush();
        check(b.log.join() === '1,sliders!' && b.tx().includes('This body is for Jason.') && /^Slim athletic/.test(b.text(b.dom().querySelector('.ap-bodyc .ap-name'))) && b.tx().includes('12 body sliders'), 'Body code: our XOBODY1: for Jason, as the code says, with its name', b.tx()); void X; }
      // an XONPC1 code goes to the window "Paste a code", as before
      { const b = box(); hub.length = 0; await b.AP.paste('my npc XONPC1-E5F2-RHEH-10AR-Y4YG'); await flush(); check(hub.length === 1 && !b.log.length && !b.AP.isOpen(), 'Body code: an XONPC1 code goes to the window that builds that person', hub); hub.length = 0; }
      // a body with an outfit for Jason: two cards; the body is for Jason because everything else is, and waits for its own click
      { const b = box(); sets.length = 0; await b.AP.paste('SG1-J-TEST and the body ' + ODD); await flush(); const d = b.dom(), t = b.tx();
        check(!b.log.length && d.querySelectorAll('.ap-set').length === 1 && d.querySelectorAll('.ap-bodyc').length === 1 && !d.querySelector('.ap-set .ap-bodyc') && t.includes('The other things in the message are for Jason, so this body is too.') && /Put on/.test(b.text(d.querySelector('#xt-part-0'))),
          'Body code: a body beside an SG1 outfit for Jason: a card of its own, for Jason too, each waits for its click', t);
        b.press('apWear', {q:0}); await flush(); check(b.log.join() === '1,sliders!' && b.cur.side === 1, 'Body code: its button puts it on Jason'); b.press('apSet', {k:0}); await flush(); check(sets.length === 1 && sets[0][0] === 1, 'Body code: and the outfit’s button the outfit'); sets.length = 0; }
      // without bodyWhose and bodyList (an older ctx): it still goes on, on the one who is open, and says so
      { const b = box({full:false}); await b.AP.paste(OWNER); await flush(); check(b.log.join() === '0,sliders!' && b.tx().includes('The code doesn’t say for whom. It’s on Lucia now.') && !b.dom().querySelector('.ap-bl') && /^24 body sliders$/.test(b.text(b.dom().querySelector('.ap-bodyc .ap-name'))), 'Body code: without its two helpers it still goes on the open one and says the code doesn’t tell', b.tx());
        const c = box({full:false, side:1}); await c.AP.paste('for Lucia ' + OWNER); await flush(); check(c.log.join() === '0,sliders!' && c.tx().includes('The message says it’s for Lucia.'), 'Body code: and the words of the message still count'); }
      // in the box (no tip): the same card, with its put button, nothing goes on by itself
      { const b = box({tip:false}); b.AP.input({id:'ap-text', value:'Lucia ' + OWNER}); await flush(); await flush(); const d = b.dom();
        check(!b.log.length && d.querySelector('.ap-bodyc') && /The message says it’s for Lucia\./.test(b.text(d)) && /Put on/.test(b.text(d.querySelector('#ap-part-0'))) && d.querySelector('.ap-bl'), 'Body code: in the box it is the same card, with its own button', b.text(d));
        b.press('apWear', {q:0}); await flush(); check(b.log.join() === '0,sliders!', 'Body code: its button puts it on Lucia'); }
      // ten languages: every word there, no {mark} left, the amounts as numbers
      for (const lang of LANGS) { const b = box({lang}), c = box({lang, side:1}); await b.AP.paste(OWNER); await flush(); const h1 = b.AP.tip().html; b.press('apMove', {q:0}); await flush(); await flush(); await c.AP.paste('SG1-J-TEST ' + ODD); await flush();
        const out = (h1 + b.AP.tip().html + c.AP.tip().html).replace(/data-[a-z]+="[^"]*"/g, ''), U = b.sb.UI_COPY[lang];
        check(!/undefined|null|NaN|\{\w+\}/.test(out) && out.includes(U.apBodyPlayers.replace('{name}', 'YN').replace('{who}', 'Jason')) && out.includes(U.apBodyOn.replace('{who}', 'Lucia')) && out.includes(U.apBodyWith.replace('{who}', 'Jason')) && out.includes(U.apBodyAllM.replace('{v}', '+80')) && out.includes(U.bdG_chest),
          `Body code (${lang}): the card in this language, every word there`, out.match(/.{30}(?:undefined|null|NaN|\{\w+\}).{10}/)?.[0]); }
      // the rule above all, in the files: no slider decides for whom
      { const ap = (read('any-piece.js').split('function whoseBody')[1] || '').split('const cleanPart')[0], bc = (read('body-code.js').split('function whom(')[1] || '').split('const api')[0];
        check(ap.length > 200 && bc.length > 500 && ![ap, bc].some(s=>/Chest|Breast|Butt|Hip|Muscle|Weight|ORDER|opts|amount|\.a\b|[0-9a-f]{8}/.test(s)), 'Body code: nothing that decides for whom looks at a slider or an amount (names, words, bodies we know only)'); }
      // the frozen list and the words of whose() are body-code.js's own test (ui/selftest.body-code.cjs)
      require('./selftest.body-code.cjs')({check});
      hub.length = 0; undone.length = 0; }
    // the keyboard and Ctrl+V
    let kept = 0; const ev = (over) => ({type:'paste', target:{tagName:'BODY'}, clipboardData:{getData:()=>'0xAA000001 ONE'}, preventDefault:()=>{ kept++; }, ...over});
    check(AP.key({key:'Escape', preventDefault(){}}) === true && !AP.isOpen() && AP.key({key:'Escape', preventDefault(){}}) === false, 'The tip: Escape closes it; a second Escape is left to the page');
    // 2026-12-23 "Wear now" of the window "Paste a code" (take): that click was the yes, so all of it goes on, for its own character, with Undo
    { const all = async t => { AP.close(); worn.length = sets.length = hub.length = 0; await AP.take(t); await flush(); return dom(); };
      let d = await all('ONE'); check(worn.length === 1 && worn[0][0] === 0 && d.querySelector('#xt-undo'), 'Wear now: one piece is on at once, with Undo in the tip', worn);
      d = await all('JASON'); check(worn.length === 1 && worn[0][0] === 1 && !d.querySelector('#xt-yes'), 'Wear now: a piece for the other character goes on that one, and nothing asks again', worn);
      d = await all('NEAR'); check(!worn.length && /Put the closest on/.test(text(d)), "Wear now: a piece the game can't show still asks before its closest one goes on", text(d));
      d = await all('SET'); check(sets.length === 1 && sets[0][0] === 0 && sets[0][1].look === 'mandy' && sets[0][1].left.length === 1 && /3 pieces put on/.test(text(d)) && /Stays out/.test(text(d)) && d.querySelector('#xt-undo'), 'Wear now: an outfit with its character, and what stays out is named', text(d));
      await all('TWO'); check(sets.length === 2 && sets.map(x=>x[0]).join() === '0,1', 'Wear now: pieces for both characters: each on its own', sets);
      await all('NPC'); check(!hub.length && AP.isOpen(), 'Wear now: the text never goes back to the window it came from', hub);
      AP.close(); worn.length = sets.length = hub.length = 0; }
    check(AP.pasted(ev()) === true && kept === 1, 'Ctrl+V on the page with a clothes code opens the tip'); await flush(); await flush(); check(AP.isOpen(), 'Ctrl+V: the tip is there'); AP.close();
    check(!AP.pasted(ev({target:{tagName:'INPUT', id:'lkb-q'}})) && !AP.pasted(ev({clipboardData:{getData:()=>'see you at 6'}})) && kept === 1, 'Ctrl+V: another text box keeps its paste, and words that are no code are left alone');
    check(AP.pasted(ev({target:{tagName:'INPUT', id:'xt-in'}}), 'neck') === true && kept === 2, "Ctrl+V: the box's own field reads it"); await flush(); AP.close();
    check(AP.key({key:'Enter', target:{id:'xt-in', value:'ONE'}, preventDefault(){}}) === true, "Enter in the box's field reads what is typed"); await flush(); await flush(); check(AP.isOpen() && AP.tip().box === 'top', 'Enter: the tip is there');
    AP.reset(); check(!AP.isOpen() && AP.tip() === null, 'The tip: another save closes it');
    const b = make({answer, more, blocked:true}); await b.AP.paste('ONE'); await flush(); check(!b.worn.length && /Wait until the page is ready/.test(b.text(b.dom())), 'The tip: while the page is busy nothing goes on');
    // the bar above shows the same card
    const {tip, ...barMore} = more, B = make({answer, more:barMore}); sets.length = 0; B.AP.input({id:'ap-text', value:'here: SET'}); await flush(); await flush();
    check(B.dom().querySelector('.ap-sets #ap-s-0') && !B.dom().querySelector('#xt-no') && B.AP.pasted(ev()) === false && B.AP.key({key:'Escape'}) === false, "Paste anything: an outfit's code in the box is the same card; Ctrl+V and the keys are the tip's alone");
    B.press('apSet', {k:0}); await flush(); check(sets.length === 1, 'Paste anything: and its button puts everything on');
    for (const lang of LANGS) { const L = make({answer, more, lang}); await L.AP.paste('SET'); await flush(); const h1 = L.AP.tip().html; L.press('apSet', {k:0}); await flush();
      check(!/undefined|null|NaN|\{\w+\}/.test((h1 + L.AP.tip().html).replace(/data-[a-z]+="[^"]*"/g, '')), `The tip (${lang}): every word there`); }
  }

  // ---- Catch what I copy
  { const store = new Map(); let reads = 0, clipText = 'Court shoes: 0x11FE2CA2';
    const clip = {readText:async()=>{ reads++; return clipText; }};
    const k = make({store, clip}), {AP, dom, press, h} = k;
    check(typeof h.winListeners.focus?.[0] === 'function' && typeof h.winListeners.blur?.[0] === 'function', 'Catch what I copy: it listens for the page getting the focus back');
    await AP.tick(); await flush();
    check(reads === 0 && !k.asked.length, 'Catch what I copy: while it is off the clipboard is never read');
    press('apCatch'); await flush();
    check(store.get('axo.anyPiece.catch.v1') === '1' && dom().querySelector('#ap-catch')?.checked, 'Catch what I copy: the switch is kept (localStorage)');
    await AP.tick(); await flush(); await flush();
    check(reads === 1 && dom().querySelectorAll('.ap-card').length === 1, 'Catch what I copy: on, the page getting the focus back reads the clipboard once and shows the piece');
    await AP.tick(); await flush();
    check(reads === 1, 'Catch what I copy: once a focus (no read again until the page was left)');
    for (const f of h.winListeners.blur) f(); await AP.tick(); await flush();
    check(reads === 2 && k.asked.length === 1, 'Catch what I copy: the same text again is not read again');
    clipText = 'see you tomorrow at 6'; for (const f of h.winListeners.blur) f(); await AP.tick(); await flush();
    check(reads === 3 && k.asked.length === 1, 'Catch what I copy: a copied text that is no clothes code is never sent anywhere');
    const k2 = make({store, clip:{readText:async()=>{ throw new Error('denied'); }}});
    await k2.AP.tick(); await flush();
    check(/does not let us read/.test(k2.text(k2.dom())) && k2.dom().querySelector('#ap-text'), 'Catch what I copy: a browser that refuses: it says so, and the box stays');
    const k3 = make({store:new Map([['axo.anyPiece.catch.v1', '1']]), clip:{readText:async()=>'0xC3EEC7E4'}});
    k3.press('apCatch'); await k3.AP.tick(); await flush();
    check(!k3.asked.length, 'Catch what I copy: switched off again, nothing is read');
  }
  // ---- a drop from the site
  { const k = make(), drop = k.h.doc.listeners.drop?.at(-1), over = k.h.doc.listeners.dragover?.at(-1);
    let prevented = 0;
    const dt = {getData:t=>t === 'text/uri-list' ? 'https://six.mics.dev/img/renders/clothes/shoescourts_fr1_021_slider_sh_full_t.webp' : '', dropEffect:''};
    const ev = {target:{closest:()=>({})}, dataTransfer:dt, preventDefault:()=>{ prevented++; }};
    over?.(ev); drop?.(ev); await flush(); await flush();
    check(typeof drop === 'function' && prevented === 2 && k.asked.at(-1)?.includes('shoescourts') && k.dom().querySelectorAll('.ap-card').length === 1, 'Paste anything: a picture dragged from the site onto the box is read like a paste');
    const before = k.asked.length;
    drop?.({target:{closest:()=>null}, dataTransfer:dt, preventDefault:()=>{ prevented++; }});
    check(k.asked.length === before, 'Paste anything: a drop elsewhere on the page is left alone');
    const dt2 = {getData:t=>t === 'text/html' ? '<a href="/clothes?item=pantstactical_mb1_005_regular_mw_long_full&amp;x=1"><img src="x"></a>' : ''};
    drop?.({target:{closest:()=>({})}, dataTransfer:dt2, preventDefault(){}}); await flush(); await flush();
    check(/^https:\/\/six\.mics\.dev\/clothes\?item=pantstactical_mb1_005/.test(k.asked.at(-1) || '') && /Made for another body/.test(k.text(k.dom())), 'Paste anything: a card dragged from the site (its link in the html): read, "Made for another body"', k.asked.at(-1));
  }
  // ---- every language: every word there, no {mark} left
  for (const lang of LANGS) {
    const k = make({lang});
    k.AP.input({id:'ap-text', value:'0x11FE2CA2 0xC3EEC7E4 0x9D37F3EF pantstactical_mb1_005_regular_mw_long_full'}); await flush(); await flush();
    k.press('apWear', {i:1}); await flush();
    const out = k.AP.bar();
    check(!/undefined|null|NaN|\{(?:who|name|n|button|code|ids)\}/.test(out.replace(/data-[a-z]+="[^"]*"/g, '')) && (out.match(/class="ap-card /g) || []).length === 4, `Paste anything (${lang}): four cards and a question, every word there`);
  }
  // ---- app.js has the box (its AP) and passes its clicks
  { const h = createHarness(), sb = h.sandbox;
    check(typeof sb.AnyPiece === 'function' && typeof sb.SaveDemoAnyPiece === 'function' && /const AP = typeof window\.AnyPiece === 'function'/.test(read('app.js')) && /XT : AP\)\?\.click\(action, el\)/.test(read('app.js')),
      'Paste anything: app.js makes the box and hands its buttons to it');
    const r = sb.SaveDemoAnyPiece({text:'hello'});
    check(r.ok && !r.items.length, 'Paste anything: the demo answers nothing for a text with no piece');
    check(sb.SaveDemoAnyPiece({text:'XO1-J-15GQ-ASZ4-308'}).items[0]?.who === 1 && sb.SaveDemoAnyPiece({text:'XO1-L-9447-CWHD-Z847-5JZ0-PM2R'}).outfits[0]?.items.length > 1, 'Paste anything: the demo knows our own codes, one piece and an outfit');
    const app = read('app.js');
    check(/const XT = typeof window\.AnyPiece === 'function'/.test(app) && /\[data-ap-tip\]'\) \? XT : AP\)\?\.click\(action, el\)/.test(app) && /XT\?\.input\(el\)/.test(app) && /AP\?\.reset\(\); XT\?\.reset\(\)/.test(app) && /edCat === 'lookbuilder' && XT\?\.pasted\(event/.test(app),
      'The tip: app.js makes it, hands it its buttons, its field and Ctrl+V on the Look builder, and empties it with another save'); }
  console.log('PASS: Paste anything (ui/any-piece.js)');
};
