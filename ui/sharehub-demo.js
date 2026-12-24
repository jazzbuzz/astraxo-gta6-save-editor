// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
//
// 2.1.8 Trial: the demo's answers for ui/sharehub.js (?mock=1 only; the real page asks the engine): the shapes of
// POST /api/share_detect, /api/share_card_code and /api/share_car_parts (engine/share_route.py), and (2.1.19)
// /api/share_outfit_codes (engine/sharecodes.py). Codes are read by the demo's
// own Share codes reader (window.SaveDemoShare in ui/mock.js), so a code made in the demo reads here as there. Nothing here
// is sent anywhere.
window.SaveDemoShareHub = (() => {
  const D = () => window.SaveDemoShare;
  const item = (kind, x) => ({kind, who:null, name:'', n:0, go:'', also:'', code:'', read:null, problem:'', detail:'', ...x});
  const HEADS = /(?<![A-Za-z0-9_/-])(?:SG(?:V|P)?\d{1,3}-(?:[LJ]-)?|XO(?:CAR|PARTS|FIT)?\d{1,3}-(?:[LJ]-)?|(?:SG|AX|XO)BODY\d-|(?:AX|XO)NPC\d{1,3}-)/gi;
  const clean = s => String(s || '').replace(/[*_`~|>#]/g, ' ').replace(/\s+/g, ' ').replace(/[:\-–—]+\s*$/, '').trim().slice(0, 60);
  function one(seg, title) {
    if (/^(?:AX|XO)NPC/i.test(seg)) return item('look', {who:0, name:title || 'Mandy', n:29, go:'characters', code:seg.trim(), read:{card:'mandy', dressed:true, match:{id:'mandy', name:'Mandy', same:true}}});
    if (/^(?:SG|AX|XO)BODY/i.test(seg)) return item('body', {name:title, go:'body', code:seg.trim(), read:{format:seg.slice(0, 7).toUpperCase()}});
    let r;
    try { r = D().read(seg); } catch (e) { if (/^(?:SGP|XOPARTS)\d/i.test(seg)) return item('parts', {name:title || 'Car parts', n:1, go:'parts', code:seg.trim(), read:{}});   // (the demo reads only its own two parts codes; the engine checks every one)
      return item('bad', {name:title, problem:String(e?.code || 'share_bad_code')}); }
    if (r.kind === 'outfit') return item('outfit', {who:r.nth === 1 || r.who === 'jason' ? 1 : 0, name:title || (r.label !== 'cbe62f7c' ? r.labelName || '' : ''), n:(r.kits || []).length, go:'outfits', also:'wear', code:r.code, read:r});
    if (r.kind === 'vehicle') return item('car', {name:title || r.game || r.name || '', n:Number(r.n) || 0, go:r.pick ? 'cars' : '', code:r.code, read:r, problem:r.pick ? '' : String(r.pickWhy || 'share_unsupported')});
    if (r.kind === 'parts') return item('parts', {name:title || r.name || '', n:Number(r.n) || 0, go:'parts', code:r.code, read:r});
    return item('bad', {name:title, problem:'share_bad_code'});
  }
  const PIECE = {id:'404d9e19', ok:true, kind:'card', name:'Casual cap (Black)', pic:null, slot:'5d1a0d38', place:'head', cat:'headwear', sub:'caps', state:'44e21c90', made:'lucia', trial:true};
  function detect(text, who) {
    const t = String(text ?? '');
    if (!t.trim()) throw {code:'share_empty'};
    if (t.length > 32000) throw {code:'share_too_long'};
    const flat = t.replace(/[‐-―−]/g, '-'), heads = [...flat.matchAll(HEADS)];
    if (heads.length) {
      const items = heads.map((m, i) => {
        const seg = flat.slice(m.index, i + 1 < heads.length ? heads[i + 1].index : flat.length).split(/\s{2,}|\n/)[0];
        const line = flat.slice(flat.lastIndexOf('\n', m.index) + 1, m.index);
        return one(seg, clean(line));
      });
      return {kind:'paste', trial:true, n:items.length, more:0, items};
    }
    const ids = [...t.matchAll(/(?<![0-9A-Za-z])(?:0[xX])?([0-9a-fA-F]{8})(?![0-9A-Za-z])/g)].map(m=>m[1].toLowerCase());
    if (ids.length === 1) return {kind:'paste', trial:true, n:1, more:0, items:[ids[0] === PIECE.id ? item('piece', {who:who === 1 ? 1 : 0, name:PIECE.name, n:1, go:'wardrobe', also:'wear', code:'0x' + ids[0].toUpperCase(), read:{...PIECE}})
      : item('unknown', {who:0, code:'0x' + ids[0].toUpperCase(), go:'create', problem:'unknown_id', read:{id:ids[0]}})]};
    if (ids.length > 1) return {kind:'paste', trial:true, n:1, more:0, items:[item('pieces', {who:0, name:clean(t.split('\n')[0].replace(/0x[0-9a-f]{8}/ig, '')), n:ids.length, go:'outfits', also:'wear', code:'SG1-L-demo',
      read:{kind:'outfit', code:'SG1-L-demo', who:'lucia', nth:0, label:'cbe62f7c', labelName:'Outfit', flag:0, kits:ids.map(id=>({item:id, name:null, known:true, state:'44e21c90'}))}})]};
    return {kind:'paste', trial:true, n:1, more:0, items:[item('bad', {problem:'share_not_code'})]};
  }
  const CARDS = {mandy:'Mandy', vicki:'Vicki'};
  function card(who, look) {
    const name = CARDS[look] || look, seed = [...(who + look)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
    let x = seed, code = '';
    for (let i = 0; i < 48; i++) { x = (x * 1103515245 + 12345) >>> 0; code += '0123456789ABCDEFGHJKMNPQRSTVWXYZ'[(x >>> 16) % 32]; }
    const ids = ['da41b1ae', '9342c964', '4f8b73eb', '18661102', '806b7d17', '57a36742', '2c18c2c9'], groups = ['face', 'face', 'hair', 'hair', 'body', 'outfit', 'outfit'];
    const names = ['Head', 'Eyes', 'Hair, long waves', 'Hair colour', 'Hands', 'Slides, pink', 'Cargo pants, green'];
    return {code:'XONPC1-' + code.match(/.{4}/g).join('-'), who, look, name, n:ids.length, dressed:true, pieces:ids.map((id, i)=>({id, group:groups[i], name:names[i]})), trial:true};
  }
  // (2026-12-24 our own codes: the first one and the whole are the demo's two parts codes, the two others are made up)
  const PARTS = () => [['Rims', 'Street 002', D().give('SGP3-08J9K-7P3N9-4F3H9-R0Z6H-A9AKA-DJRG0-0005G')], ['Spoiler', 'Carbon Wing', 'XOPARTS1-1BX4K7P3N94F3H9R0Z6HQQ2KADJRG00007A'], ['Paint job', 'Neon Tide', 'XOPARTS1-2CT8M7P3N94F3H9R0Z6HZT4KADJRG00009C']];
  const share_car_parts = () => ({code:D().give('SGP3-NY34Q-BT35N-8J2HA-G0C7K-SCTDJ-RG000-076SD-FGM00-2KCPQ-RA009-9PBBW-5008C-V5NY2-G0K7'), name:'Progen Emerus', id:'emerus', model:'4ee74355', n:PARTS().length,
    parts:PARTS().map(([label, name, code])=>({slot:label.toLowerCase(), label, name, code})), trial:true});
  const share_car_code = b => D().carCode ? D().carCode(b) : {code:'', short:null};
  // 2.1.19 Copy all my outfits: every saved outfit of the demo's Outfit editor, each with the code the demo's Copy code makes
  function share_outfit_codes(b) {
    const nth = b?.who === 1 || b?.who === 'jason' ? 1 : 0, ch = window.SaveDemo.outfitEditor().characters[nth], want = Array.isArray(b?.outfits) ? new Set(b.outfits) : null;
    const one = s => { try { const r = D().outfitCode({who:nth, outfit:s.slot}); return {slot:s.slot, listed:s.listed !== false, label:r.label, labelName:r.labelName, n:r.kits.length, code:r.code, short:r.short || null, mayRefuse:[], problem:''}; }
      catch (e) { return {slot:s.slot, listed:s.listed !== false, label:s.label, labelName:s.labelName, n:s.kits.length, code:'', short:null, mayRefuse:[], problem:String(e?.code || 'not_offered')}; } };
    return {who:nth ? 'jason' : 'lucia', nth, trial:true, outfits:ch.slots.filter(s=>s.kits.length && (!want || want.has(s.slot))).map(one)};
  }
  return Object.freeze({detect, card, share_car_parts, share_car_code, share_outfit_codes});
})();
