// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 Match body to face (Trial; the owner: "you put a face of a black dude, but the body stays white"): the
// button beside the face on the figure and over the faces (ui/look-builder.js), in Character Swap (ui/characters.js, ui/npc-parts.js), what
// Prepare sends ('skinMatch'), the Review's line, Undo, the next face, no face, and the face that is on now in the save. ui/selftest.cjs calls it:
//   const matchSkinChecks = () => require('./selftest.skin.cjs')({createHarness, check, Element, STUDIO_JS});
module.exports = async function matchSkinChecks({createHarness, check, Element, STUDIO_JS}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim();
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'npc-parts.locales.js', 'npc-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  // one studio of the demo; row: more fields for Jason's row of the first save (who is on now, the engine's word on the skin)
  async function make(row = null) {
    const g = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS.filter(f=>!CS.includes(f)), ...CS]); g.language('en');
    const D = g.sandbox.SaveDemo; g.sandbox.requestIdleCallback = () => {};
    if (row) g.sandbox.SaveDemo = {...D, create:id=>{ const f = {...D.create(id)}; f.state = JSON.parse(JSON.stringify(f.state)); const r = f.state.slots?.[0]?.items?.find(i=>i.kind === 'characters' && i.inv === 1); if (r) Object.assign(r, row); return f; }};
    g.scenario('clothing_names'); await settle(); g.click('#cat-lookbuilder'); await settle(); g.click('#cs-who-1'); await settle();
    const S = g.sandbox.LookBuilder._state; for (let k = 0; k < 30 && !S.wear[1]?.C?.map; k++) await settle();
    S.npc[1] = new Map([['story_face_35', {}], ['drequan', {}]]);   // (their 3D heads: the figure's own list of them needs the live files)
    const Q = s=>g.root.querySelector(s), force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
    const due = async () => { const T = g.timeouts.filter(t=>t.ms === 450 && /settle/.test(String(t.fn))).at(-1); g.timeouts.length = 0; if (T) T.fn(); await settle(); await settle(); return !!T; };
    const sent = async () => { g.sandbox.SaveDemoSent = null; g.click('[data-action="patch"]'); await settle(); return (g.sandbox.SaveDemoSent?.changes || []).filter(c=>c.src === 'characters'); };
    return {g, S, Q, force, due, sent, fig:() => g.sandbox.LookBuilder.figure(S.h, 1), look:id=>force('lkbLook', {id}), rl:() => txt(Q('#review-list')), btn:() => Q('#lkb-skin'), T:g.sandbox.NPC_PARTS_COPY.en};
  }
  const cls = b => String(b?.attrs?.class || ''), tip = b => String(b?.attrs?.title || '');

  // ---- 1. the studio: a dark face without a body of its own on Jason
  { const X = await make(), {S, Q, force, due, sent, fig, look, rl, btn, T} = X;
    check(!btn() && !Q('#lkb-skinrow'), 'Match body to face: no button without another person’s face');
    force('csGo', {cat:'people'}); await settle(); look('story_face_35'); await settle();
    // 2026-12-24 (the owner: "when the face is black, the body has to be the same color ... Apply to all"): on by itself
    check(S.look[1].skin === null && btn() && /\bon\b/.test(cls(btn())) && !/\bfar\b/.test(cls(btn())) && tip(btn()).includes(T.csSkinLike) && fig()?.skin === '#5f4238', 'Match body to face: a dark face: on by itself, and the figure’s body has the face’s colour', [S.look[1].skin, cls(btn()), fig()?.skin]);
    check(Q('#lkb-skinrow') && txt(Q('#lkb-skinrow')).includes(T.csSkinMatch) && txt(Q('#lkb-skinrow')).includes(T.csSkinLike), '... and it is over the faces too, with its line', txt(Q('#lkb-skinrow')));
    await due();
    check(rl().includes(T.csSkinMatch), '... the Review names it', rl().slice(0, 300));
    force('lkbSkin'); await settle();
    check(S.look[1].skin === false && btn() && /\bfar\b/.test(cls(btn())) && !/\bon\b/.test(cls(btn())) && tip(btn()).includes(T.csSkinDark) && /--c:#ad826e.*--c:#5f4238/i.test(btn().children.map(c=>c.children.map(i=>i.attrs.style).join(' ')).join(' ')),
      'Match body to face: pressed: off, the button shines, says the face is darker, and shows both colours', [S.look[1].skin, cls(btn()), tip(btn())]);
    check(JSON.stringify(fig()?.skin) === JSON.stringify({upper:'#ad826e', lower:'#9b7361'}), '... the figure shows the body as the game has it then: Jason’s own colour', fig()?.skin);
    await due(); check(!rl().includes(T.csSkinMatch), '... the Review names it no more', rl().slice(0, 300));
    force('lkbUndo'); await settle(); await due();
    check(S.look[1].skin === null && S.look[1].face === 'story_face_35' && /\bon\b/.test(cls(btn())), '... Undo: on again, the face stays', [S.look[1].skin, S.look[1].face]);
    const c = (await sent()).find(x=>x.inv === 1);
    check(c && c.look === 'story_face_35' && c.skinMatch === true, '... and Prepare sends it with the face (skinMatch)', c); }

  { const Y = await make(); Y.look('story_face_35'); await settle(); Y.force('lkbSkin'); await settle(); await Y.due(); const c = (await Y.sent()).find(x=>x.inv === 1);
    check(c && c.look === 'story_face_35' && !c.skinMatch, 'Match body to face: switched off, Prepare sends the face without it', c); }

  // ---- 2. every next face is matched by itself, also after it was switched off for one; not a whole person, and not without a face
  { const X = await make(), {S, Q, force, due, look, btn, g} = X, NP = g.sandbox.NpcParts;
    look('story_face_35'); await settle(); force('lkbSkin'); await settle(); await due();
    look('drequan'); await settle(); await due();
    check(!btn() && S.look[1].face === 'drequan', 'Match body to face: a whole person brings the own body: no button', [S.look[1].face, cls(btn())]);
    look('story_face_35'); await settle(); await due();
    check(S.look[1].skin === null && /\bon\b/.test(cls(btn())) && NP.skinWant(1) === null, '... the next face is matched by itself again', [S.look[1].skin, NP.skinWant(1)]);
    force('lkbOffLook'); await settle(); await due();
    check(!btn() && S.look[1].skin === null && NP.skinWant(1) === null, '... with no face it is gone', [S.look[1].skin, NP.skinWant(1)]); }

  // ---- 3. Character Swap and the studio are one: pressed there, on here
  { const X = await make(), {S, Q, force, g, btn, sent} = X;
    force('edCat', {cat:'characters'}); await settle(); force('chPick', {who:1, look:'story_face_35'}); await settle();   // (2026-12-23: no tab of its own any more)
    check(Q('#np-skin-1') && !Q('#ch-skin-1') && /\bon\b/.test(cls(Q('#np-skin-1'))) && Q('#np-skin-1').attrs['aria-pressed'] === 'true', 'Match body to face (Character Swap): one button under the picked card, on by itself', cls(Q('#np-skin-1')));
    force('npcParts', {who:1, part:'skin'}); await settle();
    check(!/\bon\b/.test(cls(Q('#np-skin-1'))) && Q('#np-skin-1').attrs['aria-pressed'] === 'false', '... pressed: off', cls(Q('#np-skin-1')));
    g.click('#cat-lookbuilder'); await settle(); g.click('#cs-who-1'); await settle();
    check(S.look[1].face === 'story_face_35' && S.look[1].skin === false && !/\bon\b/.test(cls(btn())), '... and off for the studio’s figure', [S.look[1].face, S.look[1].skin, cls(btn())]);
    force('lkbSkin'); await settle(); await X.due(); check(S.look[1].skin === null && /\bon\b/.test(cls(btn())) && g.sandbox.NpcParts.skinWant(1) === null, '... pressed there: on again in both', [S.look[1].skin, g.sandbox.NpcParts.skinWant(1)]);
    const c = (await sent()).find(x=>x.inv === 1); check(c?.skinMatch === true && c.look === 'story_face_35', '... and Prepare sends it', c); }

  // ---- 4. the face is on in the save already: only the body’s colour changes
  { const X = await make({now:'story_face_35', clothes:false, skin:{can:true, on:false, tone:'#5f4238', worn:null}}), {S, Q, force, due, sent, rl, btn, fig, g, T} = X;
    // 2026-12-25 (the owner's own save: a dark face from an earlier version on a light body: "when the face is black, the body has to be the same color ... Apply to all"):
    // it is on by itself now, a line in the Review as every change; a press takes it back, and that is remembered for this face
    const told = async x => { for (const t of x.g.timeouts.filter(t=>t.ms === 0)) t.fn(); await settle(); };      // (the page is told right after the first drawing: one more change)
    await told(X); await due(); check(/\bon\b/.test(cls(btn())) && fig()?.skin === '#5f4238' && rl().includes(T.csSkinRev.replace('{who}', 'Jason')), 'Match body to face (the face is on already): on by itself, on the figure and as one line in the Review', [cls(btn()), fig()?.skin, rl().slice(0, 200)]);
    const c = (await sent()).find(x=>x.inv === 1);
    check(c && c.look === null && c.skinMatch === true && c.skinAuto === true && c.now === 'story_face_35' && !('shape' in c), '... and Prepare sends only that, marked as the tool’s own (no new person, no new body shape)', c);
    const Y = await make({now:'story_face_35', clothes:false, skin:{can:true, on:false, tone:'#5f4238', worn:null}}); await told(Y); await Y.due();
    Y.force('lkbSkin'); await settle(); await Y.due();
    check(!/\bon\b/.test(cls(Y.btn())) && Y.fig()?.skin?.upper === '#ad826e' && !Y.rl().includes('Jason:') && !Y.rl().includes(T.csSkinRev.replace('{who}', 'Jason')) && JSON.parse(Y.g.sandbox.localStorage.getItem('gse_skin_own') || '[]').includes('1|story_face_35'),
      '... pressed: the own body colour, nothing is left to do, and it stays off for this face', [cls(Y.btn()), Y.fig()?.skin, Y.rl().slice(0, 200), Y.g.sandbox.localStorage.getItem('gse_skin_own')]);
    Y.force('lkbSkin'); await settle(); await Y.due(); const d = (await Y.sent()).find(x=>x.inv === 1);
    check(d?.skinMatch === true && JSON.parse(Y.g.sandbox.localStorage.getItem('gse_skin_own') || '[]').length === 0, '... pressed once more: on again', d); }

  // ---- 5. ... and the matched skin is on in the save: the button is on, pressed the own colour comes back
  { const {Q, force, due, sent, rl, btn, fig, T} = await make({now:'story_face_35', clothes:false, skin:{can:true, on:true, tone:'#5f4238', worn:'#5f4238'}});
    check(/\bon\b/.test(cls(btn())) && fig()?.skin === '#5f4238', 'Match body to face (on in the save): the button is on, the figure has the colour', [cls(btn()), fig()?.skin]);
    force('lkbSkin'); await settle(); await due();
    check(!/\bon\b/.test(cls(btn())) && rl().includes(T.csSkinRevOff.replace('{who}', 'Jason')), '... pressed: the own body colour comes back, said in the Review', [cls(btn()), rl().slice(0, 200)]);
    const c = (await sent()).find(x=>x.inv === 1); check(c && c.look === null && c.skinMatch === false, '... and Prepare sends it (skinMatch: false)', c); }

  // ---- 5b. (whole rounds played live, 2026-12-23) the figure's chip names who is on now; only the face of a person taken is that person's face too;
  // the picks kept from before are forgotten once the save has them all, so what is taken off later is not offered again
  { const {Q, btn} = await make({now:'story_face_35', clothes:false, skin:{can:true, on:true, tone:'#5f4238', worn:'#5f4238'}}), c = Q('#lkb-nowchip');
    check(c && btn() && txt(c).includes('On now') && txt(c).length > 'On now'.length + 2, 'Who is on now: the chip on the figure says the name, beside the button', txt(c)); }
  { const {Q, btn, fig} = await make({now:'mixed', took:{look:'drequan', name:'Dre’Quan', parts:['face', 'hair']}, clothes:false, skin:{can:true, on:true, tone:'#5f4238', worn:'#5f4238'}}), f = fig(), c = Q('#lkb-nowchip');
    check(f?.npc === 'drequan' && f.skin === '#5f4238' && /\bon\b/.test(cls(btn())) && txt(c).includes('Dre'), 'Only the face of a person is on in the save: the figure has that face with the body in its colour, and the chip names them', [f?.npc, f?.skin, cls(btn()), txt(c)]); }
  // (2026-12-23 the owner: "Easy way to remove any NPC we switched": also one of whom only the body is on is named there, with that part and the x)
  { const {Q, fig} = await make({now:'mixed', took:{look:'drequan', name:'Dre’Quan', parts:['body']}, clothes:false, skin:null}), c = Q('#lkb-nowchip');
    check(!fig()?.npc && c && txt(c).includes('Dre’Quan') && txt(c).includes('On now · Body') && !Q('#lkg-b-face')?.attrs.title.includes('Dre'), '... only their body: the own face stays on the figure (and in the Face box), the chip names them with that part', [fig()?.npc, txt(c), Q('#lkg-b-face')?.attrs.title]); }
  { const one = {sides:[{n:1, kits:[], parts:[{how:'skin'}], shape:null, face:'story_face_35', npc:null, count:2, code:''}], at:5, slot:''}, on = {can:true, on:true, tone:'#5f4238', worn:'#5f4238'};
    const see = async row => { const X = await make(row), K = X.S; K.kept = JSON.parse(JSON.stringify(one)); K.keptMin = null; X.force('csGo', {cat:'hats'}); await settle(); return {line:!!X.Q('#lkb-kept'), kept:X.S.kept}; };
    const a = await see({now:'story_face_35', clothes:false, skin:on}), b = await see({now:'story_face_35', clothes:false, skin:{...on, on:false, worn:null}});
    check(!a.line && a.kept === null, 'Your picks from before: all of them are in the save (Match body to face too): no line, and they are forgotten', [a.line, a.kept]);
    check(!b.line, '... and without the body colour in the save it goes on by itself, so no line asks for it (2026-12-25, the owner’s page: "Your picks from before are still here (1)")', [b.line, !!b.kept]);
    // (seen live: Undo all, the shared code pasted back, and the line still asked) the same things picked again: no line; one of them off: it is back
    const X = await make(), K = X.S, line = () => !!X.Q('#lkb-kept'); K.kept = JSON.parse(JSON.stringify(one)); K.keptMin = null; X.force('csGo', {cat:'people'}); await settle(); const l0 = line();
    X.look('story_face_35'); await settle(); const l1 = line(); X.force('lkbSkin'); await settle(); await X.due(); const l2 = line(); X.force('lkbSkin'); await settle(); await X.due(); const l3 = line();   // (the face brings the colour by itself; pressed: off, on)
    check(l0 && !l1 && l2 && !l3 && K.kept, '... the same things picked again: the line goes; one of them taken off: it is back', [l0, l1, l2, l3, !!K.kept]); }

  // ---- 5c. (seen live 2026-12-23) the tattoos of another person: picked, the figure can't draw them and says so; on in the save, the Tattoos box has them
  { const X = await make(), {S, Q, force} = X, id = 'j-tattoos-00000000aa', e = {id, kind:'tattoos', what:'tattoo', names:['Alex'], looks:[], kits:['11111111', '22222222'], zones:[], parts:[]};
    const put = on => { S.lp = {for:S.h.selected(), d:{offer:{lucia:[], jason:[e]}, characters:[{who:'lucia', on:[]}, {who:'jason', on}]}, error:''}; };
    const W = X.g.sandbox.LookBuilder.words(), name = () => X.g.sandbox.LookParts.title(S.h, e);
    const st = {on() { return this; }, mount() {}, setLook:async()=>({}), setInk() {}, view() {}, dispose() {}}; X.g.sandbox.Stage3D = {create:()=>st, choice:()=>true, setEnabled() {}, words:()=>({})};   // a stand-in for the 3D figure
    put([]); S.look[1].sets.tattoos.push(id); force('csGo', {cat:'tattoos'}); await settle();
    check(txt(Q('#lkb-miss')).includes(name()) && txt(Q('#lkb-miss')).includes(W.inkNoPic.split('{list}')[0].trim()), 'Another person’s tattoos picked: the figure can’t draw them and says so', txt(Q('#lkb-miss')));
    // (seen live under a ready outfit: "Piece 1aca4373, Piece 524db099 ...") pieces nobody has a name for are counted, not read out
    const miss = l => { S.miss3d = l; S.h.render(); return txt(Q('#lkb-miss')); }, some = miss(['Tactical Vest', 'Piece 1aca4373', '524DB099']), none = miss(['Piece 1aca4373', 'Piece 524db099']), one = miss(['Piece 1aca4373']); S.miss3d = [];
    check(some.includes('Tactical Vest ' + W.andMore.replace('{n}', '2')) && none.includes(W.no3d.replace('{list}', '2 pieces')) && one.includes(W.no3d.replace('{list}', '1 piece')) && ![some, none, one].some(x=>/1aca4373|524db099/i.test(x)),
      'Pieces the figure has no 3D model for: known ones by name, nameless ones counted', [some, none, one]);
    // 2026-12-25 (the owner: "why all these texts"): the x closes the lines shown for good; the box comes back only with a line that says something else, and that one alone
    { const line = l => miss(l), first = line(['Tactical Vest']), ink = txt(Q('#lkb-miss')).includes(name()); X.r ? X.r.click('#lkb-miss-x') : Q('#lkb-miss-x').onclick?.(); force('lkbMissX', {}); await settle();
      const shut = !Q('#lkb-miss'), same = line(['Tactical Vest']), other = line(['Desert Boots']), kept = JSON.parse(X.g.sandbox.localStorage.getItem('gse_lkb_miss_off') || '[]'); S.miss3d = [];
      check(first.includes('Tactical Vest') && ink && shut && same === '' && other.includes('Desert Boots') && !other.includes('Tactical Vest') && !other.includes(name()) && kept.length >= 2 && kept.every(k=>k.startsWith('1|')),
        'The lines over the figure: closed ones stay closed, a new one shows alone, and this browser keeps it', [first, shut, same, other, kept]);
      S.missOff.clear(); }
    S.look[1].sets.tattoos.length = 0; put([{id, kind:'tattoos', look:false}]); force('lkbGear', {g:'tattoos'}); await settle();
    const a = txt(Q('#lkg-card')); check(a.includes(name()) && a.includes('Worn now'), '... on in the save: the Tattoos box has them, worn now', a.slice(0, 300));
    put([{id, kind:'tattoos', look:true}]); force('csGo', {cat:'hats'}); await settle(); force('lkbGear', {g:'tattoos'}); await settle();
    check(!txt(Q('#lkg-card')).includes(name()), '... those of the person on now are not listed apart'); }

  // ---- 5d. (seen live 2026-12-23) "Only the face" picked: the figure and the Hair box keep the own hairstyle, as the save will have it; the beard
  // goes with the face. While another person is on in the save the own one comes from the engine (own_now)
  for (const on of ['own', 'mandy']) { const X = await make(on === 'own' ? null : {now:on}), {S, Q, force, fig, look, g} = X, NP = g.sandbox.NpcParts, P = {id:'drequan', has:['face', 'hair', 'body']};
    const b = () => S.h.barber()?.data?.characters?.find(c=>c.key === 'jason')?.current || {}, own = on === 'own' ? b().style?.id : (S.h.barber()?.data?.offer?.jason?.style || []).find(x=>x.id !== b().style?.id)?.id, cur = () => S.h.hairOver(1, 'drequan')?.current || {};
    if (on !== 'own') g.sandbox.SaveDemoOwnNow = () => ({who:1, other:true, look:on, worn:[], barber:{style:{id:own, name:'His own'}, colour:{id:'09002d44', name:'Jet Black'}, beard:{id:'673142a6', name:'Chevron Mustache'}}, tattoos:null});
    force('csGo', {cat:'people'}); await settle(); look('drequan'); await settle();
    check(own && !cur().style && !cur().beard, `A person with everything (${on} on now): his own hair and beard, none of Jason’s`, [own, cur()]);
    NP.pick(1, P, ['face']); S.h.render(); cur(); await settle(); await settle();
    check(cur().style?.id === own && !cur().beard && S.h.hairOver(1, 'drequan').lookHair === null, `... “Only the face” (${on} on now): Jason’s own hairstyle stays, the beard is of the face`, cur());
    force('csGo', {cat:'hats'}); await settle();
    // (seen live 2026-12-23: the own hair on the figure, "+" in its box, and a share code without it)
    const nm = S.h.barber()?.data?.offer?.jason?.style?.find(x=>x.id === own)?.name || '', box = () => { force('lkbGear', {g:'hair'}); const t = txt(Q('#lkg-card')); force('lkbGear', {g:'hair'}); return t; };
    const code = () => { force('lkbShare'); const L = (g.sandbox.ShareHub._state.sh?.pieces || []).map(p=>p.part).filter(Boolean); force('shxClose'); return L; };
    check(nm && box().includes(nm), `... and the Hair box has it (${on} on now)`, [nm, box().slice(0, 300)]);
    { const L = code(); check(L.some(p=>p.how === 'bb' && p.kind === 'style' && p.id === own) && !L.some(p=>p.kind === 'beard'), '... and the share code: his face with Jason’s own hair', L); }
    const o = S.h.barber()?.data?.offer?.jason?.style?.find(x=>x.id === own), on3 = () => fig().pieces.some(p=>o && [o.model, o.wears].includes(p.item));
    if (on === 'own') { check(o?.model && fig()?.npc === 'drequan' && on3(), '... and the figure wears it, with that face', [o, fig()?.npc, fig()?.pieces]); NP.pick(1, P, ['face', 'hair', 'body']); check(!on3(), '... with everything of his it does not'); NP.pick(1, P, ['face']); }
    NP.pick(1, P, ['face', 'hair']); check(!cur().style, '... face and hair: his hair again', cur());
    NP.pick(1, P, ['hair']); check(!cur().style && (on !== 'own' || !b().beard || cur().beard?.id === b().beard.id), '... only the hair: the own beard stays', cur()); }

  // ---- 5e. (seen live 2026-12-23) another person's hair is on in the save (Alex's on Jason, loaded again): the figure, the Hair box, its card and a
  // share code have it; the hair's reader names only its kit ({id, look: true}). Another hairstyle picked: that one
  for (const on of ['own', 'story_face_35']) { const X = await make(on === 'own' ? null : {now:on, clothes:false}), {S, Q, force, fig, g} = X, id = 'j-hair-28e22ab5';
    const e = {id, kind:'hair', names:['Alex'], looks:['alex'], kits:['28e22ab5'], zones:[], parts:[]}, me = S.h.barber()?.data?.characters?.find(c=>c.key === 'jason');
    const st = {on() { return this; }, mount() {}, setLook:async()=>({}), setInk() {}, view() {}, dispose() {}};
    g.sandbox.Stage3D = {create:()=>st, choice:()=>true, setEnabled() {}, words:()=>({}), npcInfo:(who, i)=>i === 'alex' ? {hair:['hair']} : null};
    S.lp = {for:S.h.selected(), d:{offer:{lucia:[], jason:[e]}, characters:[{who:'lucia', on:[]}, {who:'jason', on:[{id, kind:'hair', look:false, colour:'its'}]}]}, error:''};
    const style = me.current.style; me.current = {...me.current, style:{id:'28e22ab5', name:null, look:true}};
    const box = () => { force('lkbGear', {g:'hair'}); const t = txt(Q('#lkg-card')); force('lkbGear', {g:'hair'}); return t; };
    force('csGo', {cat:'hats'}); await settle();
    check(box().includes('Alex') && box().includes('Worn now'), `Another person’s hair on in the save (${on} on now): the Hair box has it, worn now`, box().slice(0, 300));
    check(fig().hair.hair === 'alex' && fig().tones.hair === null, '... and the figure wears it in its own colour', [fig().hair, fig().tones]);
    force('lkbShare'); await settle(); const L = (g.sandbox.ShareHub._state.sh?.pieces || []).map(p=>p.part).filter(Boolean); force('shxClose'); await settle();
    check(L.some(p=>p.how === 'lp' && p.kind === 'hair' && p.id === id), '... and a share code takes it along', L);
    const o = S.h.barber().data.offer.jason.style.find(x=>x.id !== style?.id && x.model); S.look[1].hair.hair = {src:'bb', id:o.id}; S.h.render(); await settle();
    check(!fig().hair.hair && fig().pieces.some(p=>[o.model, o.wears].includes(p.item)), '... another hairstyle picked: that one is on the figure', [fig().hair, o]); }

  // ---- 6. the own face, a whole person, a face whose colour is not known: no button
  { const {btn, Q} = await make({now:'drequan', clothes:true}); check(!btn() && !Q('#lkb-skinrow'), 'Match body to face: with a whole person on there is no button'); }
  { const {btn} = await make({now:'story_face_35', clothes:false, skin:{can:false, on:false, tone:null, worn:null}}); check(!btn(), '... nor for a face whose colour is not known'); }

  // ---- 7. (SHARE 2026-12-23) a shared look carries it: the share window names it and its code holds it; pasted (as the paste box hands a whole
  // look to the studio) the draft has it with the face, and Prepare sends skinMatch
  { const X = await make(), {S, Q, force, due, sent, look, g, T} = X, SH = g.sandbox.ShareHub, XO = g.sandbox.XOCodes;
    look('story_face_35'); await settle(); await due();
    force('lkbShare'); for (let k = 0; k < 6; k++) await settle();
    const sh = SH._state.sh || {}, win = txt(Q('#shx-dlg')), kits = (sh.pieces || []).filter(p=>!p.part).map(p=>[p.id, p.state]);
    const plain = XO.make(1, kits, {look:'story_face_35', parts:(sh.pieces || []).filter(p=>p.part && p.part.how !== 'skin').map(p=>p.part)});
    check((sh.pieces || []).some(p=>p.part?.how === 'skin') && win.includes(T.csSkinMatch) && /^XO2-J-/.test(sh.code || '') && sh.code !== plain, 'Match body to face: the share window lists it and the look’s code holds it', [win.slice(0, 300), sh.code]);
    force('shxClose'); await settle();
    force('lkbClear'); await settle(); await due();
    check(S.look[1].skin !== true, '... cleared');
    const r = await g.sandbox.LookBuilder.take(S.h, 1, 'set', {list:[], left:[], ids:[], look:'story_face_35', name:'', skin:true}); await settle(); await due();
    check(r?.ok && S.look[1].face === 'story_face_35' && S.look[1].skin === true, 'Match body to face: a pasted whole look with it puts the face on with the body in its colour', [r, S.look[1].face, S.look[1].skin]);
    const c = (await sent()).find(x=>x.inv === 1); check(c && c.look === 'story_face_35' && c.skinMatch === true, '... and Prepare sends skinMatch', c); }

  // ---- 8. (SHARE 2026-12-23) Take from this NPC in a code: only the face of a person + Match body to face, shared, cleared, pasted: the same parts
  { const X = await make(), {S, Q, force, due, sent, look, g} = X, SH = g.sandbox.ShareHub, NP = g.sandbox.NpcParts;
    look('story_face_35'); await settle(); await due();   // (its face is picked in Characters first; then its ticks, as a user does)
    const L = (S.h.chLooks?.() || []).find(x=>x.id === 'story_face_35' && x.inv === 1), has = L ? NP.has(L) : [];
    NP.pick(1, L, ['face']); S.h.render(); await settle(); await due();
    force('lkbShare'); for (let k = 0; k < 6; k++) await settle();
    const sh = SH._state.sh || {}, want = has.filter(p=>p !== 'face' && p !== 'clothes');
    check(L && has.length > 1 && JSON.stringify((sh.without || []).slice().sort()) === JSON.stringify(want.slice().sort()) && /: /.test(sh.look?.name || '') && /^XO2-J-/.test(sh.code || ''),
      'Take from this NPC: the share code holds which parts of the person do not come, and the window names the parts that do', [has, sh.without, sh.look?.name, sh.code]);
    force('shxClose'); await settle(); force('lkbClear'); await settle(); await due();
    const r = await g.sandbox.LookBuilder.take(S.h, 1, 'set', {list:[], left:[], ids:[], look:'story_face_35', name:'', skin:true, without:sh.without || []}); await settle(); await due();
    const v = NP.value(1, L);
    check(r?.ok && S.look[1].face === 'story_face_35' && S.look[1].skin === true && JSON.stringify(v) === JSON.stringify(has.filter(p=>!want.includes(p))), 'Take from this NPC: pasted, the face comes with the same ticks and the body in the face’s colour', [r, v, S.look[1].skin]);
    const c = (await sent()).find(x=>x.inv === 1);
    check(c && c.look === 'story_face_35' && JSON.stringify(c.take) === JSON.stringify(v) && c.skinMatch === true, '... and Prepare sends the look, take and skinMatch', c); }
};
