// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// AI Detection's page checks (ui/ai-detect.js, 2026-12-22). No browser, no network, no model: the page runs in a node vm with the demo's
// stand-in finder (ui/ai-detect.demo.js, window.SaveDemoDetect) and the engine's own cards in it. Run alone: node ui/selftest.ai-detect.cjs
// From ui/selftest.cjs: const aiDetectChecks = () => require('./selftest.ai-detect.cjs')(check);   ...   await aiDetectChecks();
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), assert = require('node:assert/strict');
const here = __dirname;
const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
const read = f => fs.readFileSync(path.join(here, f), 'utf8');
const flush = async (n = 30) => { for (let i = 0; i < n; i++) await new Promise(r=>setImmediate(r)); };
const decode = s => String(s).replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const text = html => decode(html.replace(/<title>[\s\S]*?<\/title>/g, ' ').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();

function make(opts = {}) {
  const page = {html:''}, calls = [], toasts = [];
  const doc = {listeners:{}, addEventListener(type, fn) { (this.listeners[type] ||= []).push(fn); }, getElementById:id=>id === 'ad-page' && page.html.includes('id="ad-page"') ? {} : null};
  let urls = 0;
  const sb = {console, setTimeout, clearTimeout, setImmediate, document:doc, navigator:{}, AbortController, Promise,
    URL:{createObjectURL:()=>'blob:demo-' + (++urls), revokeObjectURL:()=>{}},
    createImageBitmap:async f=>{ if (f.bad) throw new Error('not a picture'); return {width:f.w ?? 1280, height:f.h ?? 720, close(){}}; }};
  sb.window = sb;
  if (opts.credit) sb.CharactersTab = {credit:opts.credit};          // (characters.js's credit lines of the story pictures)
  vm.createContext(sb);
  for (const f of ['i18n.js', 'locales.js', ...(opts.parts ? ['look-parts.locales.js'] : []), 'ai-detect.locales.js', 'ai-detect.demo.js', 'ai-detect.js']) vm.runInContext(read(f), sb, {filename:f});
  const lang = {v:opts.lang || 'en'};
  const t = k => sb.UI_COPY[lang.v][k];
  const tv = (k, v = {}) => String(t(k) ?? k).replace(/\{(\w+)\}/g, (m, x)=>Object.hasOwn(v, x) ? String(v[x]) : m);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const blocked = {v:false};
  let AD;
  const render = () => { page.html = AD.page(); };
  AD = sb.AIDetect({esc, t, tv, render, icon:n=>`<svg class="ico" data-i="${n}"></svg>`, MOCK:true, lang:lang.v, who:()=>1, blocked:()=>blocked.v,
    request:async ()=>{ throw new Error('no request in the demo'); }, toast:(s, k)=>toasts.push([s, k]), core:()=>null, face:opts.face || (()=>''), ...(opts.faces ? {faces:opts.faces} : {}),
    picBox:(kind, o)=>`<div class="pic-box" data-pic="${esc(o.pic || '')}" data-sg="${esc(o.sg || '')}"></div>`,
    npc:{use:(w, i, o)=>{ calls.push(['use', w, i, o]); return opts.use || {ok:true}; }, copy:async c=>{ calls.push(['copy', c]); return true; }}, wear:(n, u, it)=>calls.push(['wear', n, u, it]), open:p=>calls.push(['open', p])});
  render();
  const Q = sel => { const m = new RegExp(`<[a-z]+[^>]*\\bid="${sel}"[^>]*>`).exec(page.html); return m ? m[0] : null; };
  const data = tag => Object.fromEntries([...tag.matchAll(/data-([a-z-]+)="([^"]*)"/g)].map(m=>[m[1].replace(/-([a-z])/g, (_, c)=>c.toUpperCase()), decode(m[2])]));
  const press = id => { const tag = Q(id); assert.ok(tag, 'no #' + id); const a = /data-action="([^"]+)"/.exec(tag)[1]; return AD.click(a, {dataset:data(tag)}); };
  return {sb, AD, page, calls, toasts, Q, press, lang, blocked, demo:sb.SaveDemoDetect, render, html:()=>page.html, say:()=>text(page.html)};
}
const file = (o = {}) => ({name:'shot.jpg', type:'image/jpeg', size:300000, ...o});

module.exports = async function aiDetectChecks(check = (v, m)=>assert.ok(v, m)) {
  // A. the files: words in ten languages with the same keys and {marks}; the rules every page file keeps
  const sb0 = {}; sb0.window = sb0; vm.createContext(sb0);
  vm.runInContext(read('ai-detect.locales.js'), sb0);
  const W = sb0.AIDetectWords, en = W.en, keys = Object.keys(en), marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
  check(LANGS.every(l=>W[l] && Object.keys(W[l]).sort().join() === keys.slice().sort().join()), 'AI Detection: the same words in all ten languages');
  check(LANGS.every(l=>keys.every(k=>typeof W[l][k] === 'string' && W[l][k].trim() && marks(W[l][k]) === marks(en[k]))), 'AI Detection: every word filled, with the same {marks}');
  check(LANGS.filter(l=>l !== 'en').every(l=>keys.filter(k=>W[l][k] === en[k]).length <= 6), 'AI Detection: every language is translated (a few words like Piercing may stay)');
  const js = read('ai-detect.js'), loc = read('ai-detect.locales.js'), demo = read('ai-detect.demo.js'), css = read('ai-detect.css');
  check(!/<img/i.test(js) && !/<img/i.test(demo) && !/\bfetch\(/.test(js) && !/https?:/.test(js.replace(/^\s*\/\/.*$/gm, '')), 'AI Detection: no <img>, no fetch( and no web address in the page');
  check(!/save garage|nothgm|lottews/i.test(loc) && !/customer/i.test(loc), 'AI Detection: the words name no other app and say "user"');
  // 2026-12-22 (the owner: the makers whose data we use are named on GitHub only, NOTICE.md and README): none in the page, its words or
  // the demo's cards; GTABase, which wants its name shown, stays where its words are (part D)
  const MAKERS = /six\.mics|mic scripts|\bMic\b|xeno|save garage|nothgm/i, code = f => f.replace(/^\s*\/\/.*$/gm, '');
  check(!MAKERS.test(code(js)) && !MAKERS.test(loc) && !MAKERS.test(code(demo)), 'AI Detection: no maker named in the page, its words or the demo');
  check(/prefers-reduced-motion/.test(css) && /forced-colors/.test(css) && /max-width:520px/.test(css), 'AI Detection: the looks keep reduced motion, forced colours and the phone width');

  // B. the empty page: the drop box, the buttons, the private line, paste; in every language without a missing word
  let h = make();
  check(h.Q('ad-drop') && h.Q('ad-file') && /accept="image/.test(h.Q('ad-file')) && h.Q('ad-cam') && /capture="environment"/.test(h.Q('ad-cam')), 'AI Detection: drop box, Choose photo and the phone camera');
  check(h.say().includes('Drop a photo of any NPC, outfit or item') && h.say().includes('Your photo stays on this PC.') && h.say().includes('Ctrl+V'), 'AI Detection: the drop box words');
  check(/trial-chip/.test(h.html()), 'AI Detection: the Trial chip');
  check(['change', 'paste', 'drop', 'dragover', 'pointerdown', 'pointermove', 'pointerup'].every(k=>h.sb.document.listeners[k]?.length), 'AI Detection: file box, paste, drop and drawing are wired on the document');

  // C. a photo by the file box: boxes, the best face (high), the other faces, then the card
  check(h.AD.input({id:'ad-file', files:[file()], value:'x'}) === true, 'AI Detection: the file box takes the photo');
  await flush();
  const S = h.AD._state;
  check(S.photo && S.photo.w === 1280 && S.boxes.length === 5 && S.boxes[0].face && S.sel === 0, 'AI Detection: the photo with a face and four clothes boxes, the face picked');
  check((h.html().match(/class="ad-box/g) || []).length === 6 && /<image href="blob:demo-1"/.test(h.html()) && /id="ad-chip-4"/.test(h.html()), 'AI Detection: the boxes over the photo (an SVG image from the blob address), a chip each');
  check(h.say().includes('This is very likely Dook.') && /id="ad-say"[^>]*>/.test(h.html()) && /class="ad-say high"/.test(h.html()), 'AI Detection: high: "This is very likely Dook."');
  check(!/100\s*%/.test(h.say()) && (h.html().match(/class="ad-mini"/g) || []).length === 7, 'AI Detection: never 100 %, and 7 other faces as small cards');
  check(/class="ad-chip maybe"[^>]*id="ad-chip-1"/.test(h.html()) && h.say().includes('Look for glasses here') && !/>Glasses</.test(h.html()) && /class="ad-box maybe"/.test(h.html()), 'AI Detection: a glasses place only measured from the face is a quiet "Look for glasses here", never "Glasses" as if found (2026-12-23)');
  { const gl = make(); gl.AD.drop([file()]); await flush(); gl.press('ad-chip-1'); await flush(); await flush();
    check(gl.say().includes('Look for glasses here') && gl.demo.matches.at(-1).kind === 'eyewear', 'AI Detection: ... a click on it still searches that place');
    const gs = make(); gs.demo.seen = true; gs.AD.drop([file()]); await flush(); gs.press('ad-chip-1'); await flush(); await flush();
    check(!gs.say().includes('Look for glasses here') && !/class="ad-chip maybe/.test(gs.html()), 'AI Detection: ... and when its match passes the measured limit, it is shown as found'); }
  check(h.Q('ad-tab-who') && h.Q('ad-tab-clothes') && h.Q('ad-tab-hair') && !h.Q('ad-tab-more'), 'AI Detection: the tabs the finder has sets for (no "Everything else" without them)');
  check(h.demo.matches.at(-1).set === 'faces' && h.demo.matches.at(-1).box.join() === S.boxes[0].box.join(), 'AI Detection: the face box was compared');
  h.press('ad-open-best'); await flush();
  let say = h.say();
  check(/id="ad-card"/.test(h.html()) && say.includes('Dook') && /XONPC1-/.test(say) && !/AXNPC1-/.test(say) /* 2026-12-24 rule 14: the NPC code given out has our head XONPC1 (engine/share_route.py); AXNPC1 is only read */ && say.includes('Copy the NPC code') === false && /aria-label="Copy the NPC code"/.test(h.html()), 'AI Detection: Dook\'s card with the NPC code and its Copy');
  check(/id="ad-use"[^>]*class="ad-btn main"|class="ad-btn main"[^>]*id="ad-use"/.test(h.html()) && say.includes('Put this NPC on Jason') && say.includes('Only the face and body') && say.includes('Only the hair') && say.includes('Only the clothes') && (h.html().match(/data-action="adWear"/g) || []).length === h.demo.data.cards['jason/dook'].wears.length, 'AI Detection: Put this NPC on Jason, Only the face and body / hair / clothes and a Wear per piece');
  check(say.includes('One click: face, hair, body and clothes go on Jason and into your changes.') && say.includes(h.sb.UI_COPY.en.adPutNext ? h.sb.UI_COPY.en.adPutNext.replace('{button}', h.sb.UI_COPY.en.generate) : '') /* 2026-12-24 the big button is named by its word (generate: Send to PS5) */, 'AI Detection: the card says what the click does and what comes after');
  check(say.includes('Jason can wear it as NPC clothes (Trial).') && say.includes('Full beard 01 · wavy') && say.includes('Closest barber hair: Induction Cut, Jet Black'), 'AI Detection: what Jason can wear, the beard and the barber line');
  check(say.includes('Not known in our lists.') && say.includes('No missions known in our lists.'), 'AI Detection: no story line: "Not known in our lists", never a guess');
  // copy, use, only the hair, only the clothes, one piece
  h.press('ad-copy-npc'); await flush();
  check(h.calls.at(-1)[0] === 'copy' && h.calls.at(-1)[1] === h.demo.data.cards['jason/dook'].codes.npc && h.toasts.at(-1)[0] === 'Copied.', 'AI Detection: Copy the NPC code copies it and says so');
  h.press('ad-use');
  check(h.calls.at(-1).slice(0, 3).join() === 'use,jason,dook' && h.calls.at(-1)[3].name === 'Dook' && !h.calls.at(-1)[3].only, 'AI Detection: Put this NPC on Jason hands the whole look on');
  h.press('ad-only-face');
  check(h.calls.at(-1).slice(0, 3).join() === 'use,jason,dook' && h.calls.at(-1)[3].only === 'face', 'AI Detection: Only the face and body: without the clothes');
  h.press('ad-only-hair');
  check(h.calls.at(-1)[0] === 'wear' && h.calls.at(-1)[1] === 1 && h.calls.at(-1)[2] === 'hair' && h.calls.at(-1)[3].ids.join() === h.demo.data.cards['jason/dook'].codes.hair.join(), 'AI Detection: Only the hair hands on the hair ids');
  h.press('ad-only-clothes');
  check(h.calls.at(-1)[2] === 'clothes' && h.calls.at(-1)[3].kits.length === 7, 'AI Detection: Only the clothes hands on the pieces Jason can wear');
  h.press('ad-pw-3');
  check(h.calls.at(-1)[2] === 'piece' && h.calls.at(-1)[3].id === '4928ba55' && h.calls.at(-1)[3].can === 'npc', 'AI Detection: Wear one piece');
  h.blocked.v = true; h.render();
  check(/id="ad-use"[^>]*disabled/.test(h.html()) && /id="ad-pw-0"[^>]*disabled/.test(h.html()) && h.say().includes('Open one of your saves first and wait until it is ready.'), 'AI Detection: no save to change: the buttons are off and the page says why');
  h.blocked.v = false;
  h.press('ad-back'); await flush();
  check(!/id="ad-card"/.test(h.html()) && h.say().includes('This is very likely Dook.'), 'AI Detection: back to the results');
  check(/id="ad-use-best"/.test(h.html()) && (h.html().match(/data-action="adUse"/g) || []).length === 8, 'AI Detection: every answer has its own one click: the best match and the 7 others');
  h.press('ad-m-0-use');
  check(h.calls.at(-1).slice(0, 3).join() === 'use,jason,raul' && !h.AD._state.card, 'AI Detection: one click on another match puts that one on, without its card');

  // C2. every NPC by name, without a photo: under the drop box; what is typed last is asked; one click; a person of whom only the clothes are known
  {
    const f = make(); await flush();
    const all = f.demo.data.people.length, asked = () => f.demo.asked.filter(b=>b.find !== undefined);
    check(f.Q('ad-find-q') && asked().length === 1 && f.say().includes(`No photo? All ${all} NPCs are in this list.`) && (f.html().match(/class="ad-mini"/g) || []).length === 8, 'AI Detection: the list by name stands under the drop box, the first people in it');
    check((f.html().match(/<li>/g) || []).length === 3 && f.say().includes('Press “Put this NPC on Jason”. A woman goes on Lucia.') && f.say().includes('load the save twice'), 'AI Detection: how it works in three steps');
    f.press('ad-find-more'); await flush();
    check((f.html().match(/class="ad-mini"/g) || []).length === all && !f.Q('ad-find-more') && asked().at(-1).start === 8, 'AI Detection: Show more adds the rest, nobody twice');
    check(new Set([...f.html().matchAll(/class="ad-mini-open"[^>]*data-id="([^"]+)"/g)].map(m=>m[1])).size === all, 'AI Detection: each person once');
    // three letters typed at once: the first is asked, then the newest text only
    const was = asked().length;
    for (const q of ['d', 'do', 'dook']) check(f.AD.input({id:'ad-find-q', value:q}) === true, 'AI Detection: the name box is the page\'s');
    await flush();
    check(asked().length === was + 2 && asked().at(-1).find === 'dook' && (f.html().match(/class="ad-mini"/g) || []).length === 1 && f.say().includes('Dook') && /id="ad-find-q"[^>]*value="dook"/.test(f.html()), 'AI Detection: typing asks the newest text, one question at a time');
    f.press('ad-f-0-use');
    check(f.calls.at(-1).slice(0, 3).join() === 'use,jason,dook' && f.calls.at(-1)[3].name === 'Dook', 'AI Detection: one click in the list puts the person on');
    f.press('ad-f-0'); await flush();
    check(/id="ad-card"/.test(f.html()) && !f.Q('ad-drop') && !f.Q('ad-find-q') && f.say().includes('NPC code'), 'AI Detection: the card of a person from the list stands alone');
    f.press('ad-back');
    check(f.Q('ad-drop') && /id="ad-find-q"[^>]*value="dook"/.test(f.html()), 'AI Detection: Back shows the list again, as it was');
    f.AD.input({id:'ad-find-q', value:'zzz <b>'}); await flush();
    check(f.say().includes('Nobody found for “zzz <b>”.') && !f.html().includes('zzz <b>'), 'AI Detection: nobody found: plain words, the text escaped');
    f.AD.input({id:'ad-find-q', value:''}); await flush();
    f.press('ad-find-w-lucia'); await flush();
    check(asked().at(-1).who === 'lucia' && f.html().includes('data-who="lucia"') && !/class="ad-mini-open"[^>]*data-who="jason"/.test(f.html()) && f.say().includes('Put this NPC on Lucia'), 'AI Detection: For Lucia: only the women, their button says Lucia');
    f.press('ad-find-w-lucia'); await flush(); f.press('ad-find-p-story'); await flush();
    check(asked().at(-1).who === '' && asked().at(-1).part === 'story' && /id="ad-find-p-story"[^>]*aria-pressed="true"/.test(f.html()), 'AI Detection: one kind of people');
    // only the clothes known: the card says so, and the clothes go on
    f.AD.input({id:'ad-find-q', value:'missy'}); await flush();
    const chuck = f.demo.data.people.find(p=>p.only === 'clothes');
    check(f.say().includes('Put the clothes on ' + (chuck.who === 'jason' ? 'Jason' : 'Lucia')), 'AI Detection: only the clothes are known: the button says so');
    f.press('ad-f-0-use'); await flush();
    const got = f.calls.at(-1), cc = f.demo.data.cards[chuck.who + '/' + chuck.id];
    check(got[0] === 'wear' && got[2] === 'clothes' && got[3].rows === cc.wears && got[3].name === chuck.name, 'AI Detection: ... and hands on the pieces of the card');
    f.press('ad-f-0'); await flush();
    check(f.say().includes('Only the clothes are known, not the face.') && !f.Q('ad-npc-code') && !f.Q('ad-only-face') && (f.html().match(/class="ad-piece/g) || []).length === cc.wears.length, 'AI Detection: ... its card: no face, no NPC code, every piece');
    f.press('ad-back');
    // a hash code typed in the same box: whom it leads to, large, with the one click; the codes with Copy; what is no NPC in plain words
    for (const v of ['0xFDADEBBB', 'fdadebbb', '0xC2BDC94330BA6E27', 'cs_dook']) {
      f.AD.input({id:'ad-find-q', value:v}); await flush();
      check(asked().at(-1).find === v && f.say().includes('This is the code of Dook.') && /id="ad-code-say"[^>]*data-kind="npc"/.test(f.html()) && f.Q('ad-find-one') && !f.Q('ad-find-list') && !f.Q('ad-find-p-all'), `AI Detection: ${v} is Dook's code: he stands there, large, without the kinds of people`);
    }
    check(['0xFDADEBBB', '0xC2BDC94330BA6E27', 'cs_dook'].every(v=>f.say().includes(v) && f.html().includes(`data-code="${v}"`)) && f.say().includes('Code') && f.say().includes('Long code') && f.say().includes('Name in the game') && !/hash/i.test(f.say()), 'AI Detection: ... with the short code, the long code and the name in the game, each with Copy (2026-12-23: "code", never "hash code")');
    f.press('ad-fc-hash'); await flush();
    check(f.calls.at(-1)[0] === 'copy' && f.calls.at(-1)[1] === '0xFDADEBBB', 'AI Detection: ... Copy takes the hash code');
    f.press('ad-f-0-use');
    check(f.calls.at(-1).slice(0, 3).join() === 'use,jason,dook' && f.calls.at(-1)[3].name === 'Dook', 'AI Detection: ... one click puts him on Jason');
    f.press('ad-f-0'); await flush();
    check(/id="ad-card"/.test(f.html()) && /id="ad-hashes"/.test(f.html()) && f.say().includes('0xFDADEBBB') && f.say().includes('cs_dook') && f.Q('ad-h-hash') && f.Q('ad-h-hashlong') && f.Q('ad-h-model'), 'AI Detection: every card tells the NPC\'s own codes, each with Copy');
    f.press('ad-back');
    f.AD.input({id:'ad-find-q', value:'023b0260'}); await flush();
    check(f.say().includes('This is the code of a face. It belongs to:') && f.Q('ad-find-one'), 'AI Detection: the code of a face: whose it is');
    f.AD.input({id:'ad-find-q', value:'0xC3EEC7E4'}); await flush();
    check(f.say().includes('This is the code of a piece: Jeans. NPCs who have it: 2') && (f.html().match(/class="ad-mini"/g) || []).length === 2 && !f.Q('ad-find-one'), 'AI Detection: the code of a piece: who wears it');
    f.AD.input({id:'ad-find-q', value:'cs_rafanavarro'}); await flush();
    check(f.say().includes('This NPC is in the game, but their face data is not known yet.') && !f.Q('ad-f-0-use') && f.say().includes('0xF48EC9B2'), 'AI Detection: an NPC nobody has the face of: said, no button, the codes');
    f.AD.input({id:'ad-find-q', value:'player_story000_01'}); await flush();
    check(f.say().includes('This is Jason, your own character.') && !f.Q('ad-f-0-use'), 'AI Detection: Jason\'s own code');
    f.AD.input({id:'ad-find-q', value:'0xDEADBEEF'}); await flush();
    check(f.say().includes('No NPC with this code is known. Check every letter and number.') && /class="ad-say mid"/.test(f.html()) && !f.say().includes('Nobody found'), 'AI Detection: a code nobody has: plain words');
    f.demo.data.codes['5555aaaa'] = {total:3, list:[{who:'lucia', id:'andy', look:'andy', name:'<b>Andy', part:'story'}], parts:{}, code:{kind:'npc', total:3, h8:'5555aaaa', model:'x_<i>', name:null}};
    f.AD.input({id:'ad-find-q', value:'0x5555AAAA'}); await flush();
    check(f.say().includes('3 people share this code. Pick one:') && f.Q('ad-find-list') && f.Q('ad-find-more') && !/<b>Andy|x_<i>/.test(f.html()), 'AI Detection: one code of several people: the list, Show more, every text escaped');
    f.AD.input({id:'ad-find-q', value:'npc.5=cs_dook|look:3,' + '=12345678:44E21C90,'.repeat(900)}); await flush();
    check(asked().at(-1).find.length === 8000 && !new RegExp('=12345678.{200}').test(f.say()), 'AI Detection: a whole mod menu line fits the box, and is not said back');
    f.AD.input({id:'ad-find-q', value:'dook'}); await flush();
    check(!/id="ad-code-say"/.test(f.html()) && f.Q('ad-find-p-all') && f.Q('ad-find-list'), 'AI Detection: a name again: the list as before');
    // the list does not load: plain words and Try again
    f.demo.mode = 'fail'; f.AD.input({id:'ad-find-q', value:'raul'}); await flush();
    check(f.say().includes('The list could not load. Try again.') && f.Q('ad-find-again'), 'AI Detection: the list does not load: plain words');
    f.demo.mode = 'high'; f.press('ad-find-again'); await flush();
    check(f.say().includes('Raul') && !f.Q('ad-find-again'), 'AI Detection: Try again reads it');
    // with a photo: behind "Not the right one?"
    f.AD.input({id:'ad-find-q', value:''}); await flush(); f.AD.drop([file()]); await flush();
    check(f.Q('ad-find-open') && !f.Q('ad-find-q') && f.say().includes('Not the right one? Find them by name'), 'AI Detection: with a photo the list waits behind "Not the right one?"');
    f.press('ad-find-open'); await flush();
    check(f.Q('ad-find-q') && /id="ad-find-open"[^>]*aria-expanded="true"/.test(f.html()), 'AI Detection: ... and opens under the answers');
    f.press('ad-reset'); f.blocked.v = true; f.render(); const n = f.calls.length;
    f.AD.click('adUse', {dataset:{who:'jason', id:'dook'}}); await flush();
    check(f.calls.length === n && /id="ad-f-0-use"[^>]*disabled/.test(f.html()), 'AI Detection: nothing goes on while the save is not ready');
    // what stops it is said
    const no = make({use:{ok:false, why:'This face can’t be put on now.'}}); await flush(); no.AD.click('adUse', {dataset:{who:'jason', id:'dook'}}); await flush();
    check(no.toasts.at(-1)?.join() === 'This face can’t be put on now.,error', 'AI Detection: a refusal is told');
  }

  // D. a card with missions behind the spoiler button, a piece the game can't show, a look not in our lists
  h.AD.click('adOpen', {dataset:{who:'jason', id:'raul'}}); await flush();
  check(h.say().includes('Show missions (spoilers)') && !h.say().includes('The Cartel Heist') && h.say().includes('Where: Crosstown'), 'AI Detection: missions hidden behind "Show missions (spoilers)"; the place');
  h.press('ad-spoil');
  check(h.say().includes('The Cartel Heist') && h.say().includes('Chapter 3') && h.say().includes('Hide missions'), 'AI Detection: the missions with their chapters after the click');
  check(h.say().includes('(c) GTABase.com') && !/six\.mics|mic scripts|\bMic\b|xeno|save garage|nothgm/i.test(h.html()), 'AI Detection: GTABase named with its words, no other maker on the card');
  h.AD.click('adOpen', {dataset:{who:'lucia', id:'andy'}}); await flush();
  check(/class="ad-piece no"/.test(h.html()) && h.say().includes('The game can’t show this on Lucia.') && /id="ad-pw-0"[^>]*disabled/.test(h.html()) && h.demo.data.cards['lucia/andy'].wears.every(w=>w.can === 'no') && h.demo.data.cards['lucia/andy'].wears.some(w=>w.like.length) && !/id="ad-only-clothes"[^>]*disabled/.test(h.html()), 'AI Detection: a piece the game can\'t show says so, its Wear is off; Only the clothes stays on for the closest pieces (2.2.0)');
  { const bare = make(), c = bare.demo.data.cards['lucia/andy'], kept = c.wears; c.wears = kept.map(w=>({...w, like:[]})); bare.AD.click('adOpen', {dataset:{who:'lucia', id:'andy'}}); await flush();
    check(/id="ad-only-clothes"[^>]*disabled/.test(bare.html()), 'AI Detection: ... with nothing like them either, Only the clothes is off'); c.wears = kept; }
  h.AD.click('adOpen', {dataset:{who:'jason', id:'nobody_here'}}); await flush();
  check(h.say().includes('This look is not in our lists.'), 'AI Detection: a look the engine does not know: plain words');
  h.press('ad-back');

  // E. clothes: the tab, the pieces with name, place, who it is for, the code, Wear; a style without a code
  h.press('ad-tab-clothes'); await flush(); await flush();
  say = h.say();
  check(S.tab === 'clothes' && !S.boxes[S.sel].face && h.demo.matches.at(-1).set === 'clothes', 'AI Detection: Clothes picks a clothes box and compares it');
  check(h.demo.matches.at(-1).who === 1, 'AI Detection: ... among the clothes of the side the face is sure of (Dook: Jason)');
  check(say.includes('This is very likely this piece.') && say.includes('Jeans') && say.includes('Pants · Made for Jason') && say.includes('4928BA55') && say.includes('Worn by: Dook'), 'AI Detection: a piece with name, place, body, code and wearers');
  { const lo = make(); lo.demo.mode = 'low'; lo.AD.drop([file()]); await flush(); lo.press('ad-tab-clothes'); await flush(); await flush(); const ls = lo.say();
    check(ls.includes('Looks like one of these. Not sure: compare the pictures.') && ls.includes('Draw a box around the piece yourself.') && !ls.includes('very likely') && ls.includes('Jeans') && ls.includes('4928BA55') && lo.Q('ad-w-0'), 'AI Detection: clothes found "not sure": "Looks like", the closest with names, codes and Wear, draw your own box');
    check(!/data-credit|six\.mics|Mic Scripts/i.test(lo.html()), 'AI Detection: no label on the clothes pictures');
    check(lo.demo.matches.at(-1).set === 'clothes' && lo.demo.matches.at(-1).who === undefined, 'AI Detection: an unsure face does not choose whose clothes'); }
  // 2026-12-23 #21: a piece the person can't wear goes to the end (not away); a piece of the other side after the own side's; readable names
  { const so = make(); so.demo.data.pieces['4928ba55'] = {...so.demo.data.pieces['4928ba55'], can:{lucia:'no', jason:'no'}}; so.demo.data.pieces['6c1832c8'] = {...so.demo.data.pieces['6c1832c8'], name:'garment_s01_jacketcardigan_mr1_000_001'};
    so.AD.drop([file()]); await flush(); so.press('ad-tab-clothes'); await flush(); await flush(); await flush();
    const order = [...so.html().matchAll(/<code title="Item code">([0-9A-F]{8})<\/code>/g)].map(m=>m[1]);
    check(order.length === 6 && order.at(-1) === '4928BA55' && order[0] === 'C3EEC7E4' && !so.say().includes('very likely'), 'AI Detection: clothes: a piece that can\'t be worn goes to the end, the next one is not called sure');
    so.press('ad-side-lucia'); await flush(); await flush(); await flush();
    check(so.demo.matches.at(-1).set === 'clothes' && so.demo.matches.at(-1).who === 0 && /id="ad-side-lucia"[^>]*aria-pressed="true"/.test(so.html()), 'AI Detection: clothes: "For Lucia" asks for Lucia\'s clothes');
    so.press('ad-side-lucia'); await flush(); await flush(); await flush();
    check(so.demo.matches.at(-1).who === 1 && /id="ad-side-lucia"[^>]*aria-pressed="false"/.test(so.html()), 'AI Detection: ... a second press goes back to the face\'s side');
    check(so.say().includes('Cardigan jacket') && !/Jacketcardigan|garment_s01/i.test(so.say()), 'AI Detection: clothes: glued game words made readable ("Cardigan jacket")'); }
  check(!say.includes('demo_style') && (say.match(/No exact code is known/g) || []).length === 1, 'AI Detection: a hit with its code is a piece, though the finder names its style too');
  check(say.includes('Style: Jeans. No exact code is known.') && /data-sg="jason\/5f02af5b"/.test(h.html()), 'AI Detection: a style without a code says so; pictures by id');
  h.press('ad-w-2');
  check(h.calls.at(-1)[2] === 'piece' && h.calls.at(-1)[3].id === '5f02af5b' && h.calls.at(-1)[3].can === 'shop', 'AI Detection: Wear from the clothes results');
  h.press('ad-tab-hair'); await flush(); await flush();
  const hb = h.demo.matches.at(-1);
  check(hb.set === 'hair' && S.boxes[S.sel] && hb.box[3] >= S.boxes[S.sel].box[3], 'AI Detection: Hair compares the box (a face box grown for the hair)');

  // F. the user's own box (drawn with mouse or finger)
  h.press('ad-tab-clothes'); await flush();
  const before = h.demo.matches.length;
  check(h.AD._own([100, 200, 300, 260]) === true, 'AI Detection: an own box is taken');
  await flush();
  check(h.say().includes('Your box') && S.boxes.at(-1).own && h.demo.matches.length > before && h.demo.matches.at(-1).box.join() === '100,200,300,260', 'AI Detection: the own box is compared on the open tab');
  check(h.AD._own([5, 5, 4, 4]) === false && S.boxes.filter(b=>b.own).length === 1, 'AI Detection: a tiny box is not taken; one own box at a time');

  // F2. 2026-12-23 (first-time users): a box drawn on a plain wall or on a hoodie holds no face: said so, no NPC to put on, the clothes of
  // that same box one click away, the box stays chosen on every tab; the closest faces only on a quiet click
  {
    const w = make(); w.demo.mode = 'wall'; w.AD.drop([file()]); await flush();
    const S2 = w.AD._state;
    check(/data-err="no_face"/.test(w.html()) && S2.tab === 'who' && !S2.boxes.length, 'AI Detection: a plain picture: no face, no box');
    w.AD._own([100, 100, 300, 300]); await flush();
    check(w.say().includes('No face in this box.') && /id="ad-say"[^>]*data-noface="1"/.test(w.html()) && !/data-action="adUse"/.test(w.html()) && !/class="ad-mini"/.test(w.html()) && !/id="ad-rate"/.test(w.html()) && w.Q('ad-own-clothes') && w.Q('ad-anyway'), 'AI Detection: a drawn box with no face: "No face in this box", no NPC and no Put button');
    w.press('ad-own-clothes'); await flush(); await flush();
    check(S2.tab === 'clothes' && S2.boxes[S2.sel].own && w.demo.matches.at(-1).set === 'clothes' && w.demo.matches.at(-1).box.join() === '100,100,300,300' && w.say().includes('Jeans'), 'AI Detection: ... "Look for clothes here" looks for clothes in that same box');
    w.press('ad-tab-who'); await flush();
    check(S2.boxes[S2.sel].own && w.say().includes('No face in this box.'), 'AI Detection: ... the drawn box stays chosen on the other tab');
    w.press('ad-tab-clothes'); await flush();
    check(S2.boxes[S2.sel].own && w.demo.matches.at(-1).box.join() === '100,100,300,300', 'AI Detection: ... and on Clothes again (no jump to another box)');
    w.press('ad-tab-who'); await flush(); w.press('ad-anyway'); await flush();
    check(w.say().includes('Not sure. Closest faces:') && (w.html().match(/class="ad-mini"/g) || []).length === 8, 'AI Detection: ... the closest faces anyway, said "Not sure"');
    w.AD._own([50, 50, 200, 200]); await flush();
    check(w.say().includes('No face in this box.'), 'AI Detection: ... a new drawn box asks again');
    const hf = make(); hf.AD.drop([file()]); await flush(); hf.AD._own([500, 50, 200, 200]); await flush();
    check(!hf.say().includes('No face in this box.') && hf.say().includes('This is very likely Dook.'), 'AI Detection: a drawn box with a face in it is compared as before');
  }

  // G. mid and low, no face, nothing found, the finder does not load, not a picture, too small, too big, paste and drop
  for (const [mode, line] of [['mid', 'Could be Dook.'], ['low', 'Not sure. Closest faces:']]) {
    const g = make(); g.demo.mode = mode; g.AD.drop([file()]); await flush();
    check(g.say().includes(line) && new RegExp(`class="ad-say ${mode}"`).test(g.html()) && !g.say().includes('very likely'), `AI Detection: ${mode}: "${line}", never "very likely"`);
    check((g.html().match(/id="ad-rate"/g) || []).length === 1 && g.say().includes('In our tests on 70 game photos, the first name was right 64 times in 100'), `AI Detection: ${mode}: how often we were right, said once`);
    if (mode === 'low') check(!/id="ad-open-best"/.test(g.html()) && (g.html().match(/class="ad-mini"/g) || []).length === 8, 'AI Detection: low: no "best" card, the closest faces to compare');
  }
  let g = make(); g.demo.mode = 'noface'; g.AD.input({id:'ad-cam', files:[file()]}); await flush();
  check(/data-err="no_face"/.test(g.html()) && g.say().includes('No face found.') && g.say().includes('draw a box around the face') && g.AD._state.tab === 'clothes' && g.say().includes('Jeans'), 'AI Detection: no face: the tips, and the clothes are still found');
  g = make(); g.demo.mode = 'nothing'; g.AD.drop([file()]); await flush();
  check(g.say().includes('Nothing was found. Draw a box') && /data-err="no_face"/.test(g.html()), 'AI Detection: nothing found: draw a box');
  g = make(); g.demo.mode = 'fail'; g.AD.drop([file()]); await flush();
  check(/data-err="detect_load"/.test(g.html()) && g.say().includes('The detector could not load.') && /id="ad-retry"/.test(g.html()), 'AI Detection: the finder does not load: plain words and Try again');
  g.demo.mode = 'high'; g.press('ad-retry'); await flush();
  check(!g.AD._state.err && g.say().includes('This is very likely Dook.'), 'AI Detection: Try again works');
  g = make(); g.AD.drop([file({type:'text/plain', name:'a.txt'})]); await flush();
  check(/data-err="not_picture"/.test(g.html()) && g.say().includes('This file is not a picture.'), 'AI Detection: not a picture');
  g = make(); g.AD.drop([file({bad:true})]); await flush();
  check(/data-err="not_picture"/.test(g.html()), 'AI Detection: a file that does not open as a picture');
  g = make(); g.AD.drop([file({w:40, h:30})]); await flush();
  check(/data-err="too_small"/.test(g.html()) && g.say().includes('too small'), 'AI Detection: a picture too small');
  g = make(); g.AD.drop([file({size:30 * 1024 * 1024})]); await flush();
  check(/data-err="too_big"/.test(g.html()), 'AI Detection: a picture too big');
  g = make(); let stopped = false;
  check(g.AD.paste({clipboardData:{items:[{kind:'string', type:'text/plain'}, {kind:'file', type:'image/png', getAsFile:()=>file({type:'image/png'})}]}, preventDefault:()=>{ stopped = true; }}) === true && stopped, 'AI Detection: Ctrl+V with a picture');
  await flush();
  check(g.AD._state.photo && g.say().includes('This is very likely Dook.'), 'AI Detection: the pasted picture is looked at');
  check(g.AD.paste({clipboardData:{items:[{kind:'string', type:'text/plain'}]}}) === false, 'AI Detection: Ctrl+V with text is left to the rest of the page');
  g.press('ad-reset');
  check(!g.AD._state.photo && /id="ad-drop"/.test(g.html()), 'AI Detection: New photo starts over');
  check(g.AD.click('nwPick', {dataset:{}}) === false && g.AD.click('adNothing', {dataset:{}}) === false, 'AI Detection: other pages\' clicks are not taken');

  // I. 2026-12-22 the picture of the person you get: the 3D face, else the story picture with its credit, else the initials
  {
    const hashOf = id => h.demo.data.cards['jason/' + id]?.hash;
    const p3 = make({face:x=>x === hashOf('dook') ? 'blob:face-dook' : '', credit:f=>f === 'characters/raul.webp' ? '(c) GTABase.com' : ''}); p3.AD.drop([file()]); await flush();
    const best = /<figure class="ad-cmp"><span class="ad-face big[^"]*" data-pic="([a-z0-9]+)"/g, kinds = [...p3.html().matchAll(best)].map(m=>m[1]);
    check(kinds[0] === '3d' && /<image href="blob:face-dook"/.test(p3.html()), 'AI Detection: the 3D face of the best match when there');
    check(/data-id="raul"[^>]*>.{0,40}<span class="ad-face" data-pic="story">.*?<image href="characters\/raul\.webp"/.test(p3.html()) && /ad-pic-credit">\(c\) GTABase\.com/.test(p3.html()), 'AI Detection: else the story picture, with its credit line');
    check(/data-id="kordell"[^>]*>.{0,40}<span class="ad-face" data-pic="none"><b>K<\/b><\/span>/.test(p3.html()) && /data-id="cal"[^>]*>.{0,40}<span class="ad-face" data-pic="story">/.test(p3.html()), 'AI Detection: else the initials (Kordell has no picture; Cal\'s own picture shows, 2026-12-23)');
    const c = h.demo.data.cards['jason/dook'];
    const p4 = make({face:x=>x === c.hash ? 'blob:face-dook' : '', credit:f=>f === c.pic ? '(c) GTABase.com' : ''}); p4.demo.data.cards['jason/dook'].no3d = true; p4.AD.drop([file()]); await flush();
    check(!/blob:face-dook/.test(p4.html()) && c.pic && p4.html().includes(`href="${c.pic}"`), 'AI Detection: a 3D face that is not the look\'s head is never shown: the story picture instead');
    // 2026-12-23 (lead): our own picture of the person is shown also where no credit line is known (JOH Hostess showed only "JH")
    const p5 = make({credit:null}); p5.AD.drop([file()]); await flush();
    check(/characters\/[a-z_]+\.webp/.test(p5.html()) && !/ad-pic-credit/.test(p5.html()), 'AI Detection: our own picture also without a known credit line, then without a line');
    const jh = p5.sb.AIDetectPic({pic:'characters/joh_hostess.webp'}, ()=>'');
    check(jh.kind === 'story' && jh.url === 'characters/joh_hostess.webp' && !jh.credit, 'AI Detection: the JOH Hostess shows her picture');
    // the Look builder's faces use the same helper (window.AIDetectPic)
    const P = p3.sb.AIDetectPic({hash:'x', pic:'characters/raul.webp'}, ()=>''), Q3 = p3.sb.AIDetectPic({hash:'x', no3d:true, pic:'https://x/y.webp'}, ()=>'blob:z');
    check(P.kind === 'story' && P.credit === '(c) GTABase.com' && Q3.kind === '' && !Q3.url, 'AI Detection: one helper for the pictures; only our own files, never a web address');
    // one face, several looks: shown as one, "Same face, as close", the user picks
    const sm = make(); sm.demo.mode = 'same'; sm.AD.drop([file()]); await flush(); await flush();
    check(sm.say().includes('Same face, as close:') && sm.Q('ad-also-best-0') && sm.Q('ad-also-best-1') && sm.say().includes('This is very likely Dook.'), 'AI Detection: two looks of one face are shown together, with their names');
    sm.press('ad-also-best-1'); await flush();
    check(sm.say().includes('This is very likely Raul.') && /id="ad-also-best-1"[^>]*aria-pressed="true"/.test(sm.html()) && !/data-id="raul"[^>]*id="ad-m-/.test(sm.html()), 'AI Detection: ... the user picks which one, and it is not shown twice');
    sm.press('ad-use-best');
    check(sm.calls.at(-1).slice(0, 3).join() === 'use,jason,raul', 'AI Detection: ... and puts that one on');
    // the card says which other looks have the same face
    const cd = make(), dk = cd.demo.data.cards['jason/dook'], keep = dk.same; dk.same = [{id:'raul', look:'raul', name:'Raul'}];
    cd.AD.click('adOpen', {dataset:{who:'jason', id:'dook'}}); await flush();
    check(cd.say().includes('The same face also on: Raul') && cd.Q('ad-same-0'), 'AI Detection: the card names the other looks with the same face'); dk.same = keep;
  }

  // J. 2026-12-23 first-time users' small things: plain "code", no Ctrl+V on a phone, the photo at most half the window, names from the
  // start ("Comparing…" until they are here), compare only with a picture, one name on both sides told apart
  {
    const HASH = /hash|哈希|雜湊|ハッシュ|해시|хеш/i;
    check(LANGS.every(l=>!HASH.test(Object.values(W[l]).join(' '))), 'AI Detection: "code", never "hash code", in all ten languages');
    const p0 = make();
    check(/class="ad-small ad-paste"/.test(p0.html()) && /@media \(pointer:coarse\) and \(hover:none\)\{\.ad-paste\{display:none\}\}/.test(css), 'AI Detection: the Ctrl+V line is hidden on touch phones');
    check(/\.ad-stage\{[^}]*max-height:50vh/.test(css), 'AI Detection: the photo is at most half the window high');
    const nw = make(), real = nw.demo.card, held = [];
    nw.demo.card = body=>body && body.who && body.id ? new Promise(res=>held.push(()=>res(real(body)))) : real(body);
    nw.AD.drop([file()]); await flush();
    check(nw.say().includes('Comparing…') && /id="ad-names-wait"/.test(nw.html()) && !/data-action="adUse"/.test(nw.html()) && !nw.say().includes('cal'), 'AI Detection: no raw names while the names come: "Comparing…"');
    held.splice(0).forEach(f=>f()); await flush();
    check(!/id="ad-names-wait"/.test(nw.html()) && nw.say().includes('This is very likely Dook.') && nw.say().includes('Raul'), 'AI Detection: ... then the names at once');
    const off = make({faces:{on:()=>false, show(){}}}); off.demo.data.cards['jason/dook'].pic = null; off.AD.drop([file()]); await flush();
    check(off.Q('ad-compare-off') && off.say().includes('Press “Show the face pictures” to compare the faces.') && !off.say().includes('Compare the two pictures yourself.'), 'AI Detection: no face picture yet: how to get one, not "compare"');
    const on = make({face:()=>'blob:any'}); on.AD.drop([file()]); await flush();
    check(on.say().includes('Compare the two pictures yourself.') && !on.Q('ad-compare-off'), 'AI Detection: ... with the picture: "Compare the two pictures yourself."');
    const tw = make(), ppl = tw.demo.data.people, a = ppl.find(p=>p.who === 'jason');
    ppl.push({...a, id:'twin_l', look:'twin_l', who:'lucia', name:'Twin Name', words:' twin name'}, {...a, id:'twin_j', look:'twin_j', name:'Twin Name', words:' twin name'});
    tw.AD.input({id:'ad-find-q', value:'twin'}); await flush();
    check(tw.say().includes('Twin Name (woman)') && tw.say().includes('Twin Name (man)'), 'AI Detection: one name on both sides: (man) and (woman)');
    ppl.splice(-2);
    const sd = make(); await flush(); sd.press('ad-find-w-lucia'); await flush(); sd.AD.input({id:'ad-find-q', value:'0xFDADEBBB'}); await flush();
    check(sd.say().includes('This is a man: he goes on Jason.') && sd.say().includes('Put this NPC on Jason') && sd.Q('ad-f-0-use'), 'AI Detection: a man\'s code while "For Lucia" is chosen: whose it is, and the button goes to Jason');
    sd.press('ad-f-0-use');
    check(sd.calls.at(-1).slice(0, 3).join() === 'use,jason,dook', 'AI Detection: ... and puts him on Jason');
  }

  // K. 2026-12-23 (lead): tattoos and make-up by the game's own place; the place word beside each code (look-parts.locales.js)
  { const tp = make({parts:true}), dk = tp.demo.data.cards['jason/dook'];
    dk.makeup = [{id:'4ddc4266', state:'44e21c90', name:null, part:'lipstick'}]; dk.tattoos = [{id:'8cfc7d07', state:'44e21c90', name:null, part:'rhand'}, {id:'12345678', state:'44e21c90', name:null, part:'x<y'}];
    tp.AD.click('adOpen', {dataset:{who:'jason', id:'dook'}}); await flush();
    const lip = tp.sb.UI_COPY.en.lpP_lipstick, hand = tp.sb.UI_COPY.en.lpP_rhand;
    check(lip && hand && /4DDC4266<\/code><small class="ad-tp">/.test(tp.html()) && tp.say().includes(lip) && tp.say().includes(hand) && !/x&lt;y|x<y/.test(tp.html()), 'AI Detection: the card names the place of each tattoo and make-up (only known place words)'); }

  // L. 2026-12-23 a second picture of the same person (measured: right more often in both halves): offered when the answer is not
  // "very likely", added as a chip with x, the list drawn from both, the measured rate for two; a picture without a face says so
  { const tw = make(); tw.demo.mode = 'low'; tw.AD.drop([file()]); await flush();
    check(tw.say().includes('Have another picture of the same person? Two pictures are right more often.') && tw.Q('ad-file2') && /for="ad-file2"/.test(tw.html()), 'AI Detection: not sure: one quiet line and a button for a second picture');
    check(tw.AD.input({id:'ad-file2', files:[file({name:'b.jpg'})], value:'x'}) === true, 'AI Detection: ... the second file box takes it'); await flush(); await flush();
    check(tw.demo.manys.length === 1 && tw.demo.manys[0].length === 2 && tw.Q('ad-more-off') && (tw.html().match(/class="ad-more-chip"/g) || []).length === 2 && !tw.Q('ad-file2'), 'AI Detection: ... both pictures together, as two chips, one with x');
    check(tw.say().includes('With two pictures of the same person in our tests (26 people), the first name was right 81 times in 100') && !tw.say().includes('64 times'), 'AI Detection: ... the measured rate for two pictures');
    tw.demo.player = true; tw.AD._state.res.clear(); tw.AD.click('adBox', {dataset:{i:'0'}}); await flush(); await flush();
    check(tw.Q('ad-more-off'), 'AI Detection: ... the x stays when the two pictures say "your own character" (live, 2026-12-23)'); tw.demo.player = false;
    tw.press('ad-more-off'); await flush(); await flush();
    check(!tw.Q('ad-more-off') && tw.Q('ad-file2') && tw.say().includes('64 times in 100') && tw.demo.manys.length === 2, 'AI Detection: ... x takes it out, the one-picture answer again');
    const hi = make(); hi.AD.drop([file()]); await flush();
    check(!hi.Q('ad-file2') && hi.say().includes('This is very likely Dook.'), 'AI Detection: "very likely": no second picture asked');
    const nf = make(); nf.demo.mode = 'low'; nf.AD.drop([file()]); await flush(); nf.demo.mode = 'noface'; nf.AD.input({id:'ad-file2', files:[file()]}); await flush(); await flush();
    check(nf.say().includes('No face found in the second picture. Try another one.') && !nf.Q('ad-more-off') && nf.demo.manys.length === 0, 'AI Detection: a second picture without a face: said, not used'); }

  // M. 2026-12-23 not "very likely": the best one of the other side, when close, as a full card with its picture and the one click
  { const ot = make(); ot.demo.mode = 'low'; ot.demo.close = true; ot.AD.drop([file()]); await flush(); await flush();
    check(ot.Q('ad-other') && ot.say().includes('Or is it a woman? The closest one:') && ot.say().includes('Put this NPC on Lucia') && ot.Q('ad-use-other') && !/data-id="andy"[^>]*id="ad-m-/.test(ot.html()), 'AI Detection: a man first, not sure: the closest woman as a full card, not twice');
    ot.press('ad-use-other'); await flush();
    check(ot.calls.at(-1).slice(0, 3).join() === 'use,lucia,andy', 'AI Detection: ... its one click puts her on Lucia');
    const sh = make(); sh.demo.close = true; sh.AD.drop([file()]); await flush();
    check(!sh.Q('ad-other'), 'AI Detection: "very likely": no other-side card');
    const far = make(); far.demo.mode = 'low'; far.AD.drop([file()]); await flush();
    check(!far.Q('ad-other'), 'AI Detection: ... nor when the other side is not close'); }

  // N. 2026-12-23 a street person players exported (a crowd code): the one click when every piece is known; else why, and the look
  // with the same head ("Looks like")
  { const cr = make(); await flush(); const D = cr.demo.data;
    D.codes['0d709010c326ec67'] = {total:1, list:[], parts:{}, code:{kind:'npc', total:1, h16:'0d709010c326ec67', name:'Club guest 16 (0d70)', people:[{who:'lucia', id:'x_0d709010c326ec67_16', name:'Club guest 16 (0d70)', offer:true, shares:'andy', missing:[]}]}};
    D.codes['77958696'] = {total:1, list:[], parts:{}, code:{kind:'npc', total:1, h8:'77958696', name:'Club dancer 0', people:[{who:'lucia', id:'x_77958696_0', name:'Club dancer 0', offer:false, shares:'andy', missing:[['head', '46f0c4f9', 'private']]}]}};
    cr.AD.input({id:'ad-find-q', value:'0x0D709010C326EC67'}); await flush();
    check(cr.Q('ad-cr-0-use') && cr.say().includes('Club guest 16 (0d70)'), 'AI Detection: a street person of the players\' lists: shown with the one click');
    cr.press('ad-cr-0-use'); await flush();
    check(cr.calls.at(-1).slice(0, 3).join() === 'use,lucia,x_0d709010c326ec67_16', 'AI Detection: ... it puts exactly that person on');
    cr.AD.input({id:'ad-find-q', value:'0x77958696'}); await flush(); await flush();
    check(cr.say().includes("Club dancer 0 can't be put on: some of their pieces are not known to us.") && cr.say().includes('Looks like (the same face):') && cr.Q('ad-cr-like-0-use') && !cr.Q('ad-cr-0-use'), 'AI Detection: ... one that can\'t: why, and the look with the same head'); }

  // O. 2026-12-23 the longest wait says what it does: the files at 100 %, then the PC's own test is named, not "100 %" standing still
  { const ld = make(); let go; ld.demo.ready = async p => { p({loaded:2, total:2}); await new Promise(r=>{ go = r; }); return {version:'x', sets:{faces:1, clothes:1, hair:1}}; };
    ld.AD.drop([file()]); await flush();
    check(ld.say().includes('Almost ready: a quick test of this PC (only the first time)…') && !ld.say().includes('100 %'), 'AI Detection: at 100 % the wait says the PC is tested');
    go(); await flush(); }

  // H. ten languages: the results and a card draw with no missing word
  for (const l of LANGS) {
    const q = make({lang:l}); await flush(); const z = q.html();
    check(!/undefined|null|NaN|\{\w+\}/.test(text(z)) && q.say().includes('Dook'), 'AI Detection: ' + l + ': the steps and the list by name with every word');
    q.AD.drop([file()]); await flush();
    const a = q.html(); q.AD.click('adOpen', {dataset:{who:'jason', id:'raul'}}); await flush(); q.press('ad-spoil');
    const b = q.html(); q.press('ad-back'); q.press('ad-tab-clothes'); await flush(); await flush();
    const c = q.html();
    check(![a, b, c].some(x=>/undefined|null|NaN/.test(text(x))) && q.say().length > 40, 'AI Detection: ' + l + ': results, card and clothes with every word');
  }
};

if (require.main === module) {
  let n = 0;
  module.exports((v, m)=>{ n++; assert.ok(v, m); }).then(()=>console.log(`PASS: AI Detection, ${n} checks`), e=>{ console.error(e); process.exit(1); });
}
