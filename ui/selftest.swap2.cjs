// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-23 SWAP PAGE (the owner: "why I have to get all these texts ... and then I will see the characters ... Why don't you make them like very
// like in a small tabs? We can click them, they will show"): the row of small tabs (ui/info-tabs.js) and Character Swap built around the cards
// (ui/characters.js): the switch Lucia | Jason, one row, the cards, the slim bar of whoever is picked; the clothes tick and the clothes switch as
// one, what stays of the user's own (sliders, pieces) with its way out, a name found on the other side. ui/selftest.cjs calls it:
//   const swapPageChecks = () => require('./selftest.swap2.cjs')({createHarness, check, Element, STUDIO_JS});
const fs = require('fs'), path = require('path');
module.exports = async function swapPageChecks({createHarness, check, Element, STUDIO_JS}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 14) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim();
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k)=>v[k] ?? m), J = JSON.stringify, hid = e => !!e && (typeof e.hidden === 'boolean' ? e.hidden : 'hidden' in e.attrs);
  const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');

  // ---- 1. the small tabs by themselves
  { const h = createHarness(), IT = h.sandbox.InfoTabs, host = new Element('div', {}, h.doc), Q = s=>host.querySelector(s);
    const list = (o = {}) => [{k:'a', icon:'<i class="x"></i>', title:'What & why', body:'<p>First text</p>'}, {k:'b', title:'How to', body:'<p>Second text</p>', hot:!!o.hot}, {k:'c', title:'Empty', body:''}];
    const draw = (o, id = 'one') => { host.innerHTML = IT.html(id, list(o), {label:'About "this"'}); }, open = () => host.querySelectorAll('.it-tab').filter(b=>b.attrs['aria-expanded'] === 'true').map(b=>b.attrs['data-info-tab']).join();
    const shown = () => host.querySelectorAll('.it-body').filter(b=>!hid(b)).map(txt).join('|');
    h.doc.querySelectorAll = s=>host.querySelectorAll(s); const byId = h.doc.getElementById; h.doc.getElementById = id=>host.querySelector('#' + id) || byId(id);
    const press = k => { const b = Q(`[data-info-tab="${k}"]`); for (const f of h.doc.listeners.click || []) f({target:b, preventDefault(){}}); }, esc = target => { let stopped = 0; for (const f of h.doc.listeners.keydown || []) f({key:'Escape', target, defaultPrevented:false, preventDefault(){}, stopPropagation(){ stopped++; }}); return stopped; };
    draw();
    check(host.querySelectorAll('.it-tab').length === 2 && open() === '' && shown() === '' && host.querySelectorAll('.it-tab').every(b=>b.tagName === 'BUTTON' && b.attrs['aria-controls'] && hid(Q('#' + b.attrs['aria-controls'])))
      && Q('.it-row').attrs.role === 'group' && Q('.it-row').attrs['aria-label'] === 'About "this"' && txt(Q('#it-one-a')) === 'What & why' && Q('#it-one-a').querySelector('.x'),
      'Small tabs: a row of buttons, all closed, each names the text it opens; a tab without a text is left out');
    check(IT.html('none', []) === '' && IT.html('none', [{k:'a', title:'A', body:''}]) === '', 'Small tabs: nothing to say, no row');
    press('a'); check(open() === 'a' && shown() === 'First text' && IT.now('one') === 'a', 'Small tabs: a press opens that text', [open(), shown()]);
    press('b'); check(open() === 'b' && shown() === 'Second text', 'Small tabs: another tab closes the first', [open(), shown()]);
    draw(); check(open() === 'b' && shown() === 'Second text', 'Small tabs: what is open stays open when the page draws itself again');
    press('b'); check(open() === '' && shown() === '' && IT.now('one') === '', 'Small tabs: a second press closes it');
    draw({hot:true}); check(open() === 'b' && /\bhot\b/.test(Q('#it-one-b').attrs.class), 'Small tabs: a text that is needed now opens by itself and has a dot');
    press('b'); draw({hot:true}); check(open() === '', '... once: closed by hand it stays closed');
    draw(); draw({hot:true}); check(open() === 'b', '... and opens again when it is needed again');
    { const st = esc(Q('#it-one-b-p').children[0]); check(open() === '' && st === 1 && h.doc.activeElement?.id === 'it-one-b', 'Small tabs: Esc closes the text (nothing behind it) and the focus is on its tab', [open(), st, h.doc.activeElement?.id]); }
    check(esc(Q('#it-one-a')) === 0, '... with nothing open Esc is for whatever is behind it');
    IT.open('two', 'a'); draw({}, 'two'); check(open() === 'a' && IT.now('one') === '', 'Small tabs: every row keeps its own'); IT.shut('two'); check(open() === '', 'Small tabs: a page can close it'); }
  check(read('index.html').includes('info-tabs.js') && read('index.html').includes('info-tabs.css'), 'Small tabs: the page loads them');

  // ---- the page itself, in the demo; row: more fields for Lucia's row of the first save; looks: a change of the demo's looks; studio: the Studio
  // was open before (its host has the page's own object: next(n) is what the page hands to Prepare)
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'npc-parts.locales.js', 'npc-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  // (2026-12-23 the owner: "let's remove the characters swap": it has no tab any more; every way to it (Characters > All NPCs, a link, the search) opens it in the studio)
  const toPage = g => g.root.querySelector('#cat-characters') ? g.click('#cat-characters') : g.dispatch('click', new Element('button', {'data-action':'edCat', 'data-cat':'characters'}, g.doc));
  async function make({row = null, looks = null, lang = 'en', scene = 'edit', parts = true, studio = false} = {}) {
    const g = createHarness(true, new Map(), false, '&ch=1', false, [], parts ? [...STUDIO_JS.filter(f=>!CS.includes(f)), ...CS] : undefined), D = g.sandbox.SaveDemo;
    g.sandbox.SaveDemo = {...D, create:id=>{ const f = {...D.create(id)}; f.state = JSON.parse(J(f.state)); const r = f.state.slots?.[0]?.items?.find(i=>i.kind === 'characters' && i.inv === 0); if (r && row) Object.assign(r, row); if (looks && f.state.characters?.looks) looks(f.state.characters.looks); return f; }};
    g.language(lang);
    g.scenario(scene); await settle(); if (studio) { g.click('#cat-lookbuilder'); await settle(); } toPage(g); await settle();
    const el = id=>g.doc.getElementById(id), Q = s=>g.root.querySelector(s), force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
    const tick = async (id, on) => { const c = el(id); c.checked = on; g.dispatch('change', c); await settle(); };
    const sent = async () => { g.sandbox.SaveDemoSent = null; g.click('[data-action="patch"]'); await settle(); return (g.sandbox.SaveDemoSent?.changes || []).filter(x=>x.src === 'characters'); };   // the real press (the page goes on to Upload)
    return {g, el, Q, force, tick, sent, next:n=>g.sandbox.LookBuilder._state.h.ch().change(n), C:g.sandbox.CharactersTab.COPY[lang], T:g.sandbox.UI_COPY[lang], pane:() => el('ecat-pane-characters'), on:id=>el(id)?.attrs['aria-pressed'] === 'true', press:async sel=>{ g.click(sel); await settle(); }, rl:() => txt(el('review-list'))};
  }

  // ---- 2. the cards come first: every text is in a closed tab
  { const X = await make({looks:l=>{ l.find(y=>y.id === 'andrea').try = true; }}), {g, el, Q, C, T, pane} = X, all = []; (function walk(e) { for (const c of e.children) { all.push(c); walk(c); } })(pane());
    const at = s=>all.indexOf(pane().querySelector(s)), W = g.sandbox.ShareHub.words('en'), bodies = pane().querySelectorAll('.it-body'), body = k=>txt(el(`it-chswap-${k}-p`));
    check(at('.ch-sides') >= 0 && at('.ch-sides') < at('.it-row') && at('.it-row') < at('.ch-tools') && at('.ch-tools') < at('.ch-card'), 'Swap page: the switch and the small tabs, one row, then the cards', ['.ch-sides', '.it-row', '.ch-tools', '.ch-card'].map(at));
    const open = all.slice(at('.ch-sides'), at('.ch-card')).filter(e=>/^(P|OL|LI)$/.test(e.tagName) || /\bbanner\b/.test(e.attrs.class || '')).filter(e=>{ for (let p = e; p; p = p.parent) if (hid(p)) return false; return true; });
    check(bodies.length === 6 && bodies.every(hid) && !open.length, 'Swap page: not one text stands open before the first card', [bodies.length, open.map(txt)]);
    check(body('what').includes(C.intro) && body('what').includes(T.chWhat) && body('keep').includes(C.warn) && body('keep').includes(C.warnText) && body('share').includes(W.lkNone) && el('it-chswap-how-p').querySelectorAll('li').length === 5 && body('marks').includes(C.legGame) && body('marks').includes(C.legWork) && !!el('it-chswap-try-p').querySelector('#ch-try-0'),
      'Swap page: nothing is lost: what the page does, Share a look, the backup, the steps, the marks and the untried clothes are in the tabs', bodies.map(b=>[b.attrs.id, txt(b).slice(0, 60)]));
    check(['what', 'share', 'keep', 'how', 'marks', 'try'].map(k=>txt(el('it-chswap-' + k))).join('|') === [C.tabWhat, W.lkTitle, C.tabKeep, C.tabHow, C.tabMarks, C.tabTry].join('|') && !el('it-chswap-game'), 'Swap page: a tab is one to three words; "In the game" is there only with somebody picked or on');
    const css = read('styles.css');
    check(/\.ecat-characters>\.ecat-pane-head p,\.ecat-characters>\.shx-lookbar\{display:none\}/.test(css), 'Swap page: the head’s lines and the Share bar do not stand there a second time');
    await X.press('#ch-0-vicki');
    check(!hid(el('it-chswap-game')) && hid(el('it-chswap-game-p')) && el('it-chswap-game-p').querySelectorAll('li').length === 3 && body('game').includes(C.twTitle) && !txt(el('ch-part-0')).includes(C.twTitle), 'Swap page: somebody picked: "load it two times" is one press away, and does not push the cards down', body('game'));
    check(txt(el('it-chswap-share-p')).includes(fill(W.lkShare, {name:'Vicki'})) && el('it-chswap-share-p').querySelector('[data-action="shxShareLook"][data-who="0"]'), 'Swap page: Share a look names whoever is picked'); }

  // ---- 3. Lucia | Jason: one is in view, the other one's pick stays and shows on the switch
  { const X = await make(), {el, Q, press, on, C, rl} = X;
    check(!hid(el('ch-part-0')) && hid(el('ch-part-1')) && on('ch-side-0') && !on('ch-side-1') && el('ch-part-1').querySelectorAll('.ch-card').length > 5, 'Swap page: Lucia is in view first, Jason’s cards wait');
    await press('#ch-0-vicki'); check(txt(el('ch-next-0')) === '→ Vicki' && !el('ch-next-1'), 'Swap page: the switch says who is picked', txt(el('ch-side-0')));
    await press('#ch-side-1'); check(hid(el('ch-part-0')) && !hid(el('ch-part-1')) && on('ch-side-1') && !on('ch-side-0'), 'Swap page: one press and Jason is in view, no scrolling past Lucia’s cards');
    await press('#ch-1-castro');
    check(txt(el('ch-next-0')) === '→ Vicki' && txt(el('ch-next-1')) === '→ Castro' && rl().includes('Lucia → Vicki') && rl().includes('Jason → Castro'), 'Swap page: the pick of the other one stays, and both show on the switch', rl().slice(0, 200));
    check(txt(el('ch-side-0')).includes(fill(C.nowOwn, {who:'Lucia'})) && txt(el('ch-side-1')).includes(fill(C.nowOwn, {who:'Jason'})), 'Swap page: who is on now stands on the switch too');
    X.force('chPick', {who:0, look:'mandy'}); await settle(); check(!hid(el('ch-part-0')) && on('ch-0-mandy'), 'Swap page: a pick made for the other one (a search, AI Detection) brings that one into view'); }
  { const X = await make({studio:true}), {el, press, on} = X, view = () => [0, 1].filter(n=>!hid(el('ch-part-' + n)) && on('ch-side-' + n)).join();
    const first = view(), to = async () => { toPage(X.g); await settle(); }, top = () => X.g.sandbox.LookBuilder._state.n; await press('#cat-lookbuilder'); await press('#lkb-who-1'); await to();
    check(first === '0' && view() === '1', 'Swap page: Jason chosen in the Character Studio: this page opens on Jason as well', [first, view()]);
    await press('#ch-side-0'); const both = [view(), top()]; await press('#cat-lookbuilder'); await to();
    check(both.join() === '0,0' && view() === '0' && top() === 0, '... and a character chosen here is the Studio’s too: never two switches that say different things', [both, view(), top()]); }

  // ---- 4. the bar of whoever is picked, and its x
  { const X = await make(), {el, press, on, C, rl, g} = X, W = g.sandbox.ShareHub.words('en');
    check(!g.root.querySelector('.ch-bar'), 'Swap page: nobody picked, no bar');
    await press('#ch-0-vicki'); const b = el('ch-bar-0');
    check(b && !el('ch-bar-1') && txt(b).includes('Lucia → Vicki') && b.querySelectorAll('.np-tick').length === 4 && b.querySelector('.np-all') && b.querySelector('.np-face') && txt(b.querySelector('#ch-dress-0')) === C.dressBtn && txt(b.querySelector('#ch-share-0')) === fill(W.lkShare, {name:'Vicki'}), 'Swap page: picked: one bar with the name, what of them comes, Dress this character and Share', txt(b));
    check(b.parent.children.at(-1) === b && /\.ch-bar\{position:sticky;bottom:/.test(read('styles.css')), 'Swap page: the bar stays in view while the cards move under it');
    check(!el('ch-part-0').querySelector('.ch-tools').querySelector('#ch-dress-0') && g.root.querySelectorAll('#ch-dress-0').length === 1, 'Swap page: Dress this character stands there once');
    await press('#ch-off-0'); check(!el('ch-bar-0') && !on('ch-0-vicki') && !rl().includes('Vicki') && g.doc.activeElement?.id === 'ch-0-vicki', 'Swap page: its x takes the person out again, and the keyboard goes on at the card', [rl().slice(0, 100), g.doc.activeElement?.id]); }

  // ---- 5. the x on whoever is on
  { const X = await make({row:{now:'mandy', clothes:true}}), {el, press, on, C, rl} = X, x = el('ch-0-own');
    check(x && x.tagName === 'BUTTON' && x.closest('.ch-side') && /\bch-x\b/.test(x.attrs.class) && String(x.attrs.title).includes(fill(C.back, {who:'Lucia'})) && txt(el('ch-side-0')).includes('Mandy') && !el('ch-1-own'), 'Swap page: somebody is on: an x right beside the name, with what it does on the mouse', x?.attrs.title);
    check(el('it-chswap-game') && el('ch-part-0').querySelector('.ch-tools').querySelector('#ch-dress-0'), 'Swap page: somebody is on: what to do in the game is in its tab, Dress this character in the row');
    await press('#ch-0-own'); check(on('ch-0-own') && rl().includes(fill(C.back, {who:'Lucia'})) && txt(el('ch-next-0')) === '→ ' + C.ownLook && txt(el('ch-bar-0')).includes(fill(C.back, {who:'Lucia'})) && !el('ch-bar-0').querySelector('.np-row'), 'Swap page: one press takes them off (Back to Lucia), and the bar says what comes back', txt(el('ch-bar-0')));
    await press('#ch-0-own'); check(!on('ch-0-own') && !el('ch-bar-0') && !rl().includes(fill(C.back, {who:'Lucia'})), 'Swap page: a second press leaves them on'); }

  // ---- 6. the tick "Clothes" and the switch "With ...'s clothes" are one thing
  { const X = await make({studio:true}), {el, press, tick, sent, next, on, C} = X, box = p=>el('np-0-' + p), sw = () => el('ch-clothes-0').checked, ticks = () => ['face', 'hair', 'body', 'clothes'].filter(p=>on('np-0-' + p)).join();
    await press('#ch-0-vicki'); check(sw() && ticks() === 'face,hair,body,clothes', 'Swap page: Vicki picked: everything of her, the clothes switch on');
    await tick('ch-clothes-0', false); check(!sw() && ticks() === 'face,hair,body' && on('ch-0-vicki'), 'Swap page: the switch off: the tick goes off with it', ticks());
    { const c = next(0); check(c && c.look === 'vicki' && c.clothes === false && c.take === undefined, '... and Prepare gets the whole person without the clothes', c); }
    await press('#np-0-clothes'); check(sw() && ticks() === 'face,hair,body,clothes', 'Swap page: the tick on: the switch goes on with it', [sw(), ticks()]);
    { const c = next(0); check(c && c.clothes === true && c.take === undefined, '... and Prepare gets everything', c); }
    await press('.np-face'); check(!sw() && ticks() === 'face', 'Swap page: only the face: the switch says that the clothes stay home', [sw(), ticks()]);
    { const c = next(0); check(c && J(c.take) === '["face"]', '... and Prepare gets the face', c); }
    await tick('ch-clothes-0', true); check(sw() && ticks() === 'face,clothes', 'Swap page: the switch on: the clothes come too', ticks());
    await tick('ch-clothes-0', false); await press('#ch-off-0'); await press('#ch-0-valentina');
    check(!sw() && ticks() === 'face,hair,body', 'Swap page: "With their clothes" off counts for the next person too, tick and switch alike', [sw(), ticks()]);
    check(box('clothes') && txt(el('ch-switch') || el('ch-part-0').querySelector('.ch-switch')).startsWith(fill(C.clothesOf, {name:'Valentina'})), '... and names whose clothes they are');
    { const c = await sent(); check(c.length === 1 && c[0].look === 'valentina' && c[0].clothes === false && c[0].take === undefined, '... and the real Prepare sends exactly that', c); } }

  // ---- 7. sliders moved before, then a person (the owner: "Which one will work? ... it's a conflict, no?")
  { const X = await make({studio:true}), {el, press, sent, next, C, g} = X, D = g.sandbox.SaveDemo.create('edit').state.characters, sl = D.body.sliders[0], inp = el('ch-sl-0-' + sl.id);
    check(el('ch-fold-b-0').attrs['aria-expanded'] === 'false' && hid(el('ch-fold-p-0')) && inp, 'Swap page: the Body sliders are one closed row under the cards');
    await press('#ch-fold-b-0'); check(el('ch-fold-b-0').attrs['aria-expanded'] === 'true' && !hid(el('ch-fold-p-0')), '... that a press opens');
    const move = el('ch-sl-0-' + sl.id); move.value = String(sl.opts.length); g.dispatch('change', move); await settle();
    check(!el('ch-slkeep-0'), 'Swap page: sliders without a person: nothing to say');
    await press('#ch-0-vicki'); const note = el('ch-slkeep-0');
    check(note && note.closest('.ch-bar') && txt(note).includes(fill(C.slStay, {name:'Vicki', n:1})) && txt(el('ch-slown-0')) === fill(C.slOwn, {name:'Vicki'}), 'Swap page: a slider moved, then Vicki: the bar says that it stays on her', txt(note));
    { const c = next(0); check(c && c.look === 'vicki' && c.shape && Object.keys(c.shape).length === 1, '... which is what Prepare gets', c); }
    await press('#ch-slown-0'); check(!el('ch-slkeep-0') && el('ch-bar-0'), 'Swap page: "Use Vicki’s own body": the slider is out, she stays');
    { const c = (await sent())[0]; check(c && c.look === 'vicki' && c.shape === undefined, '... and Prepare gets her own body', c); }
    // sliders of an EARLIER edit: in the save already, part of the body that goes
    const kit = sl.opts.at(-1)[1], Y = await make({studio:true, row:{shape:{[sl.id]:kit}, lookShape:{}}}), yt = id=>txt(Y.el(id));
    check(!Y.el('ch-slgone-0'), 'Swap page: sliders of an earlier edit, nobody picked: nothing to say');
    await Y.press('#ch-0-vicki'); check(yt('ch-slgone-0').includes(fill(C.slGone, {name:'Vicki', n:1})) && !Y.el('ch-slkeep-0') && Y.next(0).shape === undefined, 'Swap page: then Vicki: her own body comes and the bar says that they come off', [yt('ch-slgone-0'), Y.next(0)]);
    await Y.press('#ch-slmine-0'); check(!Y.el('ch-slgone-0') && yt('ch-slkeep-0').includes(fill(C.slStay, {name:'Vicki', n:1})) && J(Y.next(0).shape) === J({[sl.id]:kit}), '... "Keep my sliders": Prepare gets them, on her', Y.next(0));
    await Y.press('#ch-slown-0'); check(!!Y.el('ch-slgone-0') && !Y.el('ch-slkeep-0') && Y.next(0).shape === undefined, '... and the way back');
    await Y.press('.np-face'); check(!Y.el('ch-slgone-0') && !Y.el('ch-slkeep-0'), '... only her face: the own body stays with its sliders, nothing to say');
    const Z = await make({row:{now:'viper', shape:{[sl.id]:kit}, lookShape:{[sl.id]:kit}}}); await Z.press('#ch-0-vicki'); check(!Z.el('ch-slgone-0'), '... and the body of whoever is on now is not the user’s sliders'); }

  // ---- 7b. 2026-12-24: another person is on, and the next one brings no body (a street person, only a face): the own body is under it, as in the save
  { const h = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS.filter(f=>!CS.includes(f)), ...CS]); await settle(2); const S = h.sandbox, st = S.SaveDemo.create('edit').state;
    const looks = st.characters.looks.filter(y=>y.inv === 0), sl = st.characters.body.sliders[0], [K1, K2, K3] = [sl.opts[0][1], sl.opts.at(-1)[1], sl.opts[1][1]]; let row = null, kept = null;
    Object.assign(looks.find(y=>y.id === 'mandy'), {body:true, shape:{[sl.id]:K3}}); const none = looks.find(y=>y.body === false && y.id !== 'mandy') || Object.assign(looks.find(y=>y.id === 'andrea'), {body:false}), own = st.slots[0].items.find(i=>i.kind === 'characters' && i.inv === 0);
    const ctx = {esc:String, icon:()=>'', face:()=>'', who:['Lucia', 'Jason'], blocked:()=>false, lang:()=>'en', trial:()=>'', trialTag:()=>'', looks:()=>st.characters.looks, body:()=>st.characters.body, folk:()=>[], redraw:()=>{}, changed:()=>{}, row:n=>n ? null : row, seen:()=>false, wearsNow:()=>0, kept:()=>kept, marks:()=>false};
    const page = S.CharactersTab(new Proxy(ctx, {get:(o, k)=>k in o ? o[k] : ()=>null})), click = (a, d = {})=>page.click(a, {dataset:{who:'0', ...d}}), at = ()=>(page.body.base(0) || {})[sl.id] || '';
    const pick = (id, take) => { page.clear?.(0); S.NpcParts.clear(0); if (id) { click('chPick', {look:id}); if (take) { S.NpcParts.pick(0, looks.find(y=>y.id === id), take); } } };
    const on = (now, took = null, again = false) => { row = {...own, now, took, again, clothes:false, shape:{[sl.id]:K1}, lookShape:{}}; }, K = {at:1795332060, slot:'x', here:true, same:false, shape:{[sl.id]:K2}}, got = [];
    for (const [now, took, copy, id, take, want, again] of [['own', null, null, 'mandy', ['face'], K1], ['own', null, null, none.id, null, K1], ['vicki', null, K, 'mandy', ['face'], K2], ['vicki', null, K, none.id, null, K2], ['vicki', null, K, 'mandy', null, K3], ['vicki', null, K, 'own', null, K2],
      ['vicki', null, null, 'mandy', ['face'], ''], ['vicki', null, K, 'vicki', ['face'], K2], [none.id, null, K, none.id, null, K1, true], ['mixed', {look:'vicki', parts:['body']}, K, 'mandy', ['face'], K2], ['mandy', {look:'mandy', parts:['face']}, K, 'mandy', ['face'], K1], ['mixed', null, K, none.id, null, K2]]) {
      kept = copy; on(now, took, !!again); pick(id, take); if (at() !== want || page.pick(0) !== id) got.push([now, took?.parts, !!copy, id, take, 'gives', at(), 'wanted', want, page.pick(0)]); }
    check(!got.length && new Set([K1, K2, K3]).size === 3, 'Swap page: another person is on and the next one brings no body: the figure stands on the own body, as the save will', got); }
  { const X = await make({studio:true}), {press, next, g} = X, L = () => g.sandbox.LookBuilder._state.look[0], to = async () => { await press('#cat-lookbuilder'); return [L().face, L().dressed, J(L().take)]; };
    await press('#ch-0-vicki'); const c1 = next(0), whole = await to(); X.force('edCat', {cat:'characters'}); await settle(); await press('.np-face'); const c2 = next(0), face = await to();
    check(c1.clothes === true && whole.join() === 'vicki,true,null' && J(c2.take) === '["face"]' && face.join('|') === 'vicki|false|["face"]', 'Swap page: only the face of Vicki: on the figure too the own clothes stay on', [c1, whole, c2, face]); }

  // ---- 8. pieces picked before, then a person; whom the note does not concern (a small page of its own: who, what is worn, what they bring)
  { const h = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS.filter(f=>!CS.includes(f)), ...CS]); await settle(2); let worn = 2, blocked = false; const S = h.sandbox, st = S.SaveDemo.create('edit').state, C = S.CharactersTab.COPY.en;
    const esc = v => String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c])), rows = [0, 1].map(n=>st.slots[0].items.find(i=>i.kind === 'characters' && i.inv === n));
    const base = {esc, icon:k=>`<svg class="ico ${k}"></svg>`, face:()=>'<span class="who-face"></span>', who:['Lucia', 'Jason'], blocked:()=>blocked, lang:()=>'en', trial:()=>'Trial', trialTag:()=>'trial', looks:()=>st.characters.looks, body:()=>st.characters.body, folk:()=>[], redraw:()=>{}, changed:()=>{}, row:n=>rows[n], seen:()=>false, wearsNow:()=>worn, kept:()=>null, marks:()=>false};
    const page = S.CharactersTab(new Proxy(base, {get:(o, k)=>k in o ? o[k] : ()=>null})), host = new Element('div', {}, h.doc), draw = () => { host.innerHTML = page.pane(); return host; }, Q = s=>draw().querySelector(s), click = (a, d = {})=>page.click(a, {dataset:{who:'0', ...d}});
    click('chPick', {look:'vicki'}); const c = Q('#ch-clkeep-0');
    check(c && txt(c).includes(fill(C.clStay, {n:2})) && Q('#ch-clout-0').attrs['data-action'] === 'revDrop' && Q('#ch-clout-0').attrs['data-rev'] === 'lw:0' && txt(Q('#ch-clout-0')) === C.clOut, 'Swap page: pieces picked before, then Vicki: the bar says that they stay on, with the button that takes them out', txt(c));
    worn = 0; check(!Q('#ch-clkeep-0'), '... no pieces, no line'); worn = 2;
    page.click('npcParts', {dataset:{action:'npcParts', who:'0', part:'clothes'}}); check(!Q('#ch-clkeep-0'), '... her clothes stay home: the own pieces are simply on, no line'); page.click('npcParts', {dataset:{action:'npcParts', who:'0', part:'clothes'}});
    click('chPick', {look:'own'}); check(!Q('#ch-clkeep-0') && !Q('#ch-slkeep-0'), '... nobody picked, no line');
    // a problem in the save: that side says so, and the page opens on the other one when there is no row at all
    const was = rows[0]; rows[0] = {...was, problem:'layout'}; check(Q('#ch-none-0') && Q('#ch-side-0') && !Q('#ch-now-0') && Q('#ch-1-castro'), 'Swap page: a layout this editor does not know: that side says so'); rows[0] = null;
    check(!Q('#ch-side-0') && Q('#ch-side-1').attrs['aria-pressed'] === 'true' && !hid(Q('#ch-part-1')), 'Swap page: a save with one of them only opens on that one'); rows[0] = was; blocked = true;
    check(draw().querySelectorAll('.ch-side-b').every(b=>!b.disabled) && host.querySelectorAll('.ch-card').every(b=>b.disabled), 'Swap page: while a job runs the cards wait, the switch still works'); }

  // ---- 9. a name that only the other one has
  { const many = l => { for (let k = 0; k < 40; k++) for (const n of [0, 1]) l.push({...l.find(y=>y.inv === n && y.id === (n ? 'castro' : 'andrea')), id:`extra_${n}_${k}`, name:`${n ? 'Bruno' : 'Berta'} ${k}`, sure:'game', seen:''}); for (const y of l) if (y.sure === undefined) y.sure = 'game'; };
    const X = await make({looks:many}), {el, C, g, press} = X, type = async (n, q)=>{ const b = el('ch-q-' + n); b.value = q; g.dispatch('input', b); await settle(); };
    await type(0, 'castro'); const line = el('ch-away-0');
    check(line && txt(line).includes(fill(C.otherName, {other:'Jason', n:1})) && txt(el('ch-away-go-0')) === fill(C.otherShow, {other:'Jason'}), 'Swap page: a name that only Jason’s side has: one line says so, with a button', txt(line));
    await press('#ch-away-go-0'); check(!hid(el('ch-part-1')) && el('ch-q-1').attrs.value === 'castro' && el('ch-1-castro') && txt(el('ch-count-1')) === C.found1.replace('{n}', '1'), 'Swap page: ... that goes there with the same words', [el('ch-q-1').attrs.value, txt(el('ch-count-1'))]);
    await type(1, 'nobodyhasthisname'); check(!el('ch-away-1') && el('ch-none-1'), 'Swap page: nobody on either side: no line about the other one'); }

  // ---- 10. a card: the picture, the name, one short line; the rest on the mouse
  { const X = await make({looks:l=>{ for (const y of l) y.sure = y.id === 'vicki' ? 'game' : ''; Object.assign(l.find(y=>y.id === 'mandy'), {seen:'part'}); }}), {el, C, g} = X, c = el('ch-0-vicki'), one = c.querySelector('.ch-one'), info = c.querySelector('.ch-info'), css = read('styles.css');
    check(c.querySelector('.ch-name').attrs.title === 'Vicki' && one.querySelectorAll('.ch-sure').length === 1 && one.querySelector('.ch-ok').attrs.title === C.saves && !txt(one).includes(C.saves) && txt(info).includes(C.saves), 'Swap page: a card has its pill and one small sign; the long words are over the picture on the mouse', [txt(one), txt(info)]);
    check(/\bch-fault\b/.test(el('ch-0-mandy').querySelector('.ch-ok').attrs.class) && el('ch-0-mandy').querySelector('.ch-ok').attrs.title === C.part && !el('ch-0-andrea').querySelector('.ch-ok'), 'Swap page: "works for some" has a warning sign, "never tried" none');
    check(/\.ch-info\{[^}]*opacity:0/.test(css) && /\.ch-page \.ch-card:hover \.ch-info[^{]*\{opacity:1\}/.test(css) && !c.querySelector('.ch-credit, .pic-by') && !/ch-credit/.test(css), 'Swap page: the long words come with the mouse; no maker’s name stands on a photo (the owner, 2026-12-24: the credits are on GitHub)');
    const rules = css.slice(css.indexOf('/* 2026-12-23 SWAP PAGE'), css.indexOf('/* SWAP PAGE end */')).replace(/\/\*[\s\S]*?\*\//g, ''), loose = [...rules.matchAll(/(?:^|[{}])\s*([^{}@]*\.(?:ch-card|ch-grid|ch-pic|ch-name|ch-mark|ch-tag|ch-tick|ch-more|ch-q|ch-held|ch-switch)\b[^{}]*)\{/g)].flatMap(m=>m[1].split(',')).map(s=>s.trim()).filter(s=>/\.(?:ch-card|ch-grid|ch-pic|ch-name|ch-mark|ch-tag|ch-tick|ch-more|ch-q|ch-held|ch-switch)\b/.test(s) && !/\.ch-(?:page|tools|bar|b-|side|info|fold|part)|\.ecat-characters/.test(s));
    check(rules.length > 2000 && !loose.length, 'Swap page: its rules do not touch the same cards on other pages', loose); }

  // ---- 11. ten languages, and nothing sticks when a build has no parts row or no small tabs
  { const h = createHarness(), CT = h.sandbox.CharactersTab.COPY, K = ['tabWhat', 'tabKeep', 'tabHow', 'tabMarks', 'tabTry', 'tabGame', 'tabsSay', 'barX', 'slStay', 'slOwn', 'slGone', 'slKeep', 'clStay', 'clOut', 'otherName', 'dressShort'], L = Object.keys(h.sandbox.UI_LANGUAGES);
    check(L.length === 10 && L.every(l=>K.every(k=>typeof CT[l][k] === 'string' && CT[l][k].trim() && (l === 'en' || CT[l][k] !== CT.en[k]))) && L.every(l=>K.filter(k=>/^tab(?!sSay)/.test(k)).every(k=>CT[l][k].split(/\s+/).length <= 4 && CT[l][k].length <= 24)), 'Swap page: its words in ten languages, the tabs short', L.flatMap(l=>K.filter(k=>/^tab(?!sSay)/.test(k) && CT[l][k].length > 24).map(k=>l + ' ' + CT[l][k])));
    check(!L.some(l=>K.some(k=>/customer|\btu as\b|\bты\b|\bтвои\b/i.test(CT[l][k]))) && /^Vos /.test(CT.fr.slStay) && /^Vos /.test(CT.fr.slGone) && /^Ваши /.test(CT.ru.slStay) && /^Ваши /.test(CT.ru.slGone), 'Swap page: "vous" in French, "вы" in Russian'); }
  { const X = await make({parts:false}), {el, press, C} = X; delete X.g.sandbox.InfoTabs; await press('#ch-0-vicki');
    check(txt(el('ch-bar-0')).includes('Lucia → Vicki') && !X.g.root.querySelector('.np-row') && txt(X.pane()).includes(C.intro) && txt(X.pane()).includes(C.warnText), 'Swap page: without the parts row and the small tabs the page still says everything'); }
  { const X = await make({lang:'ru'}), {el, press, C} = X; await press('#ch-0-vicki'); check(txt(el('it-chswap-what')) === C.tabWhat && String(el('ch-off-0').attrs.title) === fill(C.barX, {name:'Vicki'}) && txt(el('ch-bar-0')).includes('Vicki'), 'Swap page: in Russian too', el('ch-off-0')?.attrs.title); }
  console.log('PASS: 2026-12-23 Character Swap built around the cards: the small tabs (one part for every page), Lucia | Jason, one row, the cards, the slim bar of whoever is picked with its x, the x on whoever is on, the clothes tick and switch as one, what stays of the own sliders and pieces, a name found on the other side, ten languages.');
};
