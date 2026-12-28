// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-22 The smart Review (the owner: "it have to put him what's wrong, which item is defected or a note like it's
// duplicated"). One list of what stops Prepare changes, item by item (blocks: the picture, the name, the place, the reason in
// plain words and the buttons that repair it); the Review's broken rows first, a small x on every other row, the rows in groups
// (Lucia, Jason, Cars, Money, Other); and the engine's own check before Prepare (/api/prepare_check: it makes the same edit in
// its memory and writes nothing). A refusal of the engine (that check, or a Prepare that failed) is shown as the row it is about,
// and the user's picks stay. app.js gives the host (prepHost there): the picks and their removers are its own.
//   const PC = window.PrepCheck(host)
//   PC.blocks()            [{key, who, item:{name, pic, id}|null, place, why, text, fix:[{label, action?, data?, run?}], from, stop, ref}]
//   PC.list(html)          the Review's list: the broken rows first, then the rows of html (tagged by PC.tag) in their groups
//   PC.tag(ref, grp, html) every <li> of html gets its group, and its x (ref: what app.js's remover takes out; '' none)
//   PC.sum(n)              the Review's title ("43 ready, 1 to fix"), or '' when nothing is broken
//   PC.bar()               the bar's lines (what stops Prepare, with its button); PC.cover() the "not ready" press over Prepare
//   PC.tick()              after a redraw: ask the engine again 1.5 s after the last change, while the Review is open
//   PC.press()             Prepare was pressed: true when it may go on (the engine's check said yes, or could not be asked)
//   PC.click(action, el)   its buttons (revFix, revDrop, revLeave, prepWhy); PC.errorBox(error) the item on an error page
//   PC.lateLine(late)      the pieces that show but may come off after the next save in the game (engine/stay_on.py), a line for each
//                          character: in the Review once the engine's check said yes, and on the Upload step (slot.late)
//   PC.lostLine(lost)      the clothes worn before a swap that do not go on again (notAgain, slot.notAgain), the same way (2026-12-23)
(() => {
  const HEX8 = /^[0-9a-f]{8}$/, WAIT = 1500;
  const GROUPS = ['lucia', 'jason', 'cars', 'money', 'other'];
  // which part of a Prepare a refusal is about when the engine did not say it (kind): from its code
  const KIND_OF = [[/^outfit_refused$|^(save_)?(outfit_blocked|hidden_place|list_full|not_shown)$/, 'outfit'], [/^npcdress_refused$/, 'dress'], [/^npcwear_refused$/, 'npcwear'], [/^wearnow_refused$/, 'wearnow'],
    [/^save_playas_|^look_not_kept$/, 'look'], [/^parts_/, 'parts'], [/^(save_)?(plate_|phone_full|phone_duplicate|garage_full|vehicle_)/, 'car'], [/^tattoo/, 'tattoos'], [/^barber|^hair_/, 'hair'], [/^pocket_/, 'pocket']];
  // the reasons that have words already: NPC clothes' (nwWhy*) and the Outfit editor's (ostWhy_*); the others are pcWhy_<code> (prep-check.locales.js)
  const NW_WHY = {no_cache_room:'nwWhyRoom', items_limit:'nwWhyItems', cache_conflict:'nwWhyCache', row_conflict:'nwWhyRow', too_many:'nwWhyMany', verify_failed:'nwWhyCheck'};
  const OST_WHY = {items_limit:'ostWhy_item_limit', layout:'ostWhy_items_layout', looks_layout:'ostWhy_items_layout'};
  // the parts whose refusals are about clothes (the reasons of the Outfit editor and of NPC clothes fit them); a part not named: clothes too, as before
  const CLOTHES = new Set(['outfit', 'dress', 'npcwear', 'wearnow', 'look', null, undefined]);
  const codeOf = e => String(e?.code || e?.error || '');
  // a refusal of the edit (an item can be named, or at least the part of it), not a lost connection or a busy engine
  const refusal = e => !!e && typeof e === 'object' && !!(e.who || e.kind || e.slot || e.piece || e.why || e.row || /_refused$/.test(codeOf(e)) || KIND_OF.some(([re])=>re.test(codeOf(e))));
  function norm(e) {
    const code = codeOf(e), d = String(e.detail || ''), w = String(e.who ?? '').toLowerCase(), low = x => String(x || '').toLowerCase();
    const named = /\b(lucia|jason)\b/i.exec(d)?.[1].toLowerCase();
    const who = w === 'lucia' || w === '0' ? 0 : w === 'jason' || w === '1' ? 1 : named ? (named === 'jason' ? 1 : 0) : null;
    // the shop cosmetics' refusal names its own kind (piercings, teeth ...): the part is 'cosmetics' (2026-12-22)
    const kind = /^cosmetics_/.test(code) ? 'cosmetics' : e.kind || KIND_OF.find(([re])=>re.test(code))?.[1] || null;
    const slot = HEX8.test(low(e.slot)) ? low(e.slot) : low(/\boutfit (?:lucia|jason):([0-9a-f]{8})\b/i.exec(d)?.[1]) || null;
    const piece = HEX8.test(low(e.piece)) ? low(e.piece) : low((/\bpiece ([0-9a-f]{8})\b/i.exec(d) || (['npcwear', 'dress', 'wearnow'].includes(kind) ? /\b([0-9a-f]{8})\b/.exec(d) : null) || [])[1]) || null;
    const why = e.why || /^(?:Outfit editor|Wear now over a look|Wear it now|NPC clothes) \((?:[^,)]*, )?([a-z_]+)\)/.exec(d)?.[1] || null;
    // the change of the list it is about, as the page keys its rows ('src:inv:idx')
    const R = e.row, row = R && typeof R === 'object' && Number.isInteger(R.inv) && Number.isInteger(R.idx) ? `${R.src || 'inv'}:${R.inv}:${R.idx}` : '';
    const fix = e.fix && typeof e.fix === 'object' && typeof e.fix.do === 'string' ? e.fix : null;   // 2026-12-22 the engine's repair (engine/autofix.py)
    const pid = typeof e.pid === 'string' && /^[lj]-[a-z]+-[0-9a-z]{1,40}$/.test(e.pid) ? e.pid : null;   // 2026-12-23 a part of another character (its id)
    return {code, detail:d, who, kind, slot, piece, why, row, car:e.car && typeof e.car === 'object' ? e.car : null, fix, ckind:/^cosmetics_/.test(code) ? e.kind || null : null, pid};
  }
  // the look's own parts the engine names by their role (stay_on.late): one word for each kind
  const LATE = {teeth:'pcLateTeeth', feet:'pcLateFeet', lashes:'pcLateLashes', overlay:'pcLateSkin', decal:'pcLateSkin', complexion:'pcLateSkin', skinset:'pcLateSkin', tattoo:'pcLateTattoos', makeup:'pcLateMakeup',
    haircolour:'pcLateBody', shape:'pcLateBody', build:'pcLateBody', head:'pcLateFace', eyes:'pcLateFace', eyecaps:'pcLateFace', hair:'pcLateFace', brows:'pcLateFace', hands:'pcLateFace', bodydecal:'pcLateFace'};
  window.PrepCheck = h => {
    const {esc, t} = h, tv = (k, v) => h.tv(k, v);
    // eng: the engine's last refusal {x (norm), raw, sig, from:'check'|'job'}; sent: the edit Prepare sent last (its job's error is
    // about it); ok: the edit the engine said yes to; asked: the edit a wait or a question is for
    const S = {eng:null, sent:'', ok:'', asked:'', run:null, again:false, timer:null, press:false, late:[], lost:[], keep:[], places:[], at:''};   // keep: 2026-12-27 Keep it on; lost: 2026-12-23 (REVIEW-8) notAgain
    const reviewEl = () => document.getElementById('review');
    const open = () => !!reviewEl()?.open;
    const words = (k, v = {}) => (t(k) ? tv(k, v) : '');
    // ---- what stops Prepare
    function whyOf(x) {
      const w = x.why, who = h.who[x.who ?? 0] || '';
      if (x.code === 'cosmetics_two_of_kind' && x.piece && t('fxWhyCosTwo')) return tv('fxWhyCosTwo', {name:h.item(x)?.name || tv('pcPiece', {id:x.piece})});   // 2026-12-23 (first-time users #4)
      const two = x.why === 'clash' && Array.isArray(x.fix?.pieces) && x.fix.pieces.length === 2 ? x.fix.pieces : null;   // 2026-12-23 Wear it now + NPC clothes
      if (two && t('fxWhyClash')) return tv('fxWhyClash', {a:two[0].name || tv('pcPiece', {id:two[0].piece}), b:two[1].name || tv('pcPiece', {id:two[1].piece})});
      if (x.why === 'two_hairs' && x.fix?.pieces?.[0]?.name && t('fxWhyTwoHairs')) return tv('fxWhyTwoHairs', {who, name:x.fix.pieces[0].name});   // 2026-12-23
      if (x.code === 'cosmetics_worn_unknown' && x.fix?.old?.name && t('fxWhyCosOld')) return tv('fxWhyCosOld', {who, old:x.fix.old.name, name:h.item(x)?.name || tv('pcPiece', {id:x.piece})});
      if (x.code === 'cosmetics_look_face' && x.piece && t('fxWhyCosFace')) return tv('fxWhyCosFace', {name:h.item(x)?.name || tv('pcPiece', {id:x.piece}), who});
      // 2026-12-23 (REVIEW-1): a part's own words first (pcWhy_<part>_<why>: tattoos, hair, parts ... are no clothes, so the clothes'
      // words ostWhy_ / pcWhy_ are only for the clothes' parts); a text that names the character only when the engine named one (before, Lucia
      // was guessed): else the part's general line
      const mine = k => t(k) && (x.who === 0 || x.who === 1 || !/\{who\}/.test(t(k))) ? k : '';
      const own = w && (mine(`pcWhy_${x.kind}_${w}`) || (x.kind === 'gameoutfits' ? mine('nlgWhy_' + w) : '') || (CLOTHES.has(x.kind) ? '' : mine('pcWhy_' + w) || mine('pcWhy_any_' + w)));   // (pcWhy_<why>: a reason only that part has, e.g. barber_no_kind)
      const k = !w ? '' : own || (!CLOTHES.has(x.kind) ? '' : mine(x.kind === 'npcwear' && NW_WHY[w] ? NW_WHY[w] : OST_WHY[w] || (t('ostWhy_' + w) ? 'ostWhy_' + w : t('pcWhy_' + w) ? 'pcWhy_' + w : '')));
      return (k && words(k, {who, code:w, max:10})) || h.errorText(x.raw || x);
    }
    // the engine's refusal as a row: the item it names (app.js finds its name, picture and place), the reason, and its buttons
    function engineBlock(E) {
      const x = {...E.x, raw:E.raw}, it = h.item(x) || {}, ref = h.refOf(x);
      const fix = [{label:t('pcShow'), run:()=>h.show({kind:x.kind, who:x.who, slot:x.slot, piece:x.piece, row:x.row, car:x.car})}];
      if (ref) fix.push({label:t('pcRemove'), run:()=>{ h.drop(ref); S.eng = null; }, leave:true});
      else if (E.sig === '*demo*') fix.push({label:t('pcRemove'), run:()=>{ S.eng = null; }, leave:true});   // the demo's refusal is of no pick: Remove only shows the way
      fix.push({label:t('pcRetry'), run:()=>{ S.eng = null; S.ok = ''; S.sent = ''; }, free:true});
      return {key:'engine', fx:fxOf(x), who:x.who, item:it.name || it.pic ? {name:it.name || '', pic:it.pic || '', id:x.piece || null} : null, place:it.place || '', why:x.why || x.code, text:whyOf(x), fix, from:'engine', stop:true, ref, counted:!!ref};
    }
    // 2026-12-22 Fix it for me (ui/fixit.js): which repair a refusal gets: the engine's (x.fix), a shop cosmetic left out, or more than fit
    function fxOf(x) {
      if (x.fix?.do) return {code:'fix:' + x.fix.do, data:x};
      if (x.kind === 'cosmetics' && /items_limit/.test(x.code)) return {code:'fix:fewer', data:{...x, fix:{do:'fewer', part:'cosmetics', who:x.who}}};
      if (x.kind === 'cosmetics' && x.piece) return {code:'cos:out', data:x};
      return null;
    }
    function engineNow() {
      if (S.eng && (S.eng.sig === '*demo*' || S.eng.sig === h.sig())) return S.eng;
      if (S.eng) S.eng = null;
      const j = h.job();   // a Prepare the engine refused: about the edit sent then, as long as it is still the same edit
      if (!h.MOCK && S.sent && j?.kind === 'patch' && j.status === 'error' && refusal(j.error)) { const s = h.sig(); if (s === S.sent) return {x:norm(j.error), raw:j.error, sig:s, from:'job'}; }
      return null;
    }
    function blocks() {
      const out = [];
      // no engine or no network: every button of the page waits already (blocked()); listed, it stops nothing of its own
      if (h.offline()) out.push({key:'offline', text:t('offline') || '', fix:[], from:'page', stop:false, quiet:true});
      // 2026-12-23 HOOKS (EDITAGAIN): the save that went up opens again without a download (h.sentAgain), else a new download as before
      if (h.upOld()) { const a = h.sentAgain?.(); out.push({key:'upold', text:a ? a.text : t('upWhy'), fix:[a ? {label:a.label, action:a.action, data:a.data} : {label:t('ssDownload'), action:'cmDownload', data:{to:'edit'}}], from:'page', stop:true}); }
      // the Outfit editor's outfits that can't be saved: each piece it names, with its reason (outfit-studio.js blockedOutfits: bad)
      const OS = h.studio();
      for (const b of OS?.blocked?.() || []) {
        const place = b.name || t('ozOne'), ref = `oe:${b.who}:${b.slot}`, said = tv('ozFixWhy', {who:h.who[b.who], place});
        (b.bad?.length ? b.bad : [null]).forEach((p, k)=>{
          const why = p?.code && t('ostWhy_' + p.code) ? tv('ostWhy_' + p.code, {who:h.who[b.who], code:p.code, max:10}) : p?.text || said;
          const fix = [{label:t('ozFix'), action:'oeFix', data:{who:b.who, slot:b.slot}}, p?.id ? {label:t('pcTakeOff'), run:()=>h.pieceOff(b.who, b.slot, p.id), leave:true} : {label:t('pcRemove'), run:()=>h.drop(ref), leave:true}];
          out.push({key:`oe:${b.who}:${b.slot}:${p?.id || k}`, fx:p?.id ? {code:'oe:off', data:{who:b.who, slot:b.slot, piece:p.id, name:p.name || ''}} : null, who:b.who, item:p?.id ? {name:p.name || p.id, pic:h.pic('oe', b.who, p.id), id:p.id} : null, place, why:p?.code || 'outfit', text:why, fix, from:'page', stop:true, ref, counted:true, bar:k === 0 ? b : null});
        });
      }
      if (OS?.busy?.()) out.push({key:'busy', text:t('pcChecking'), fix:[], from:'page', stop:true, wait:true});
      // the same piece twice in one outfit, two pieces for one place (the engine refuses both): found here, before the engine
      for (const d of h.twins()) {
        const ref = `oe:${d.who}:${d.slot}`, base = {who:d.who, place:d.place, from:'page', stop:true, ref, counted:true};
        if (d.twice) out.push({...base, key:`twice:${d.who}:${d.slot}:${d.a.id}`, fx:{code:'oe:twice', data:{who:d.who, slot:d.slot, a:d.a}}, item:{name:d.a.name, pic:h.pic('oe', d.who, d.a.id), id:d.a.id}, why:'twice', text:tv('pcWhyTwice', {name:d.a.name}),
          fix:[{label:t('pcKeepOne'), run:()=>h.keepOnly(d.who, d.slot, d.a.id, d.a.id), leave:true}, {label:t('pcRemove'), run:()=>h.drop(ref)}]});
        else out.push({...base, key:`same:${d.who}:${d.slot}:${d.a.id}:${d.b.id}`, fx:{code:'oe:same', data:{who:d.who, slot:d.slot, a:d.a, b:d.b}}, item:{name:`${d.a.name} · ${d.b.name}`, pic:h.pic('oe', d.who, d.a.id) + h.pic('oe', d.who, d.b.id), id:d.a.id}, why:'same', text:tv('pcWhySame', {a:d.a.name, b:d.b.name}),
          fix:[{label:tv('pcKeep', {name:d.a.name}), run:()=>h.keepOnly(d.who, d.slot, d.a.id, d.b.id), leave:true}, {label:tv('pcKeep', {name:d.b.name}), run:()=>h.keepOnly(d.who, d.slot, d.b.id, d.a.id)}]});
      }
      // a wrong number in any box, with its name: it stays in the Review (before 2026-12-22 the row left the list)
      for (const w of h.wrong()) out.push({key:'value:' + w.key, fx:{code:'value', data:{key:w.key}}, who:w.who, item:{name:w.name, pic:'', id:null}, place:w.where || '', why:'value', icon:'edit',
        text:w.max != null ? tv('pcWhyValue', {max:w.max}) : t('pcWhyValueAny'), fix:[{label:t('pcShow'), run:()=>h.show({kind:'value', key:w.key})}, {label:t('pcUndo'), run:()=>h.drop('row:' + w.key), leave:true}], from:'page', stop:true, ref:'row:' + w.key});
      const phone = h.phone(), plate = h.plate();
      if (phone) out.push({key:'phone', fx:{code:'phone', data:{}}, item:null, place:'', why:'phone_full', icon:'car', text:phone, fix:[{label:t('pcShow'), run:()=>h.show({kind:'car'})}], from:'page', stop:true});
      else if (plate) out.push({key:'plate', fx:{code:'plate:new', data:{key:plate.key}}, item:{name:plate.car || '', pic:'', id:null}, place:plate.plate || '', why:'plate_taken', icon:'car', text:tv('stPlateClash', plate), fix:[{label:t('pcShow'), run:()=>h.show({kind:'plate', key:plate.key})}], from:'page', stop:true});   // fx: 2026-12-23 New plate
      const E = engineNow();
      if (E) out.push(engineBlock(E));
      if (h.nothing()) out.push({key:'nothing', text:t('pcNothing'), fix:[], from:'page', stop:true, quiet:true});   // (barNothing had no words: 2026-12-23)
      return out;
    }
    const shown = list => list.filter(b=>!b.quiet);
    const stops = () => blocks().filter(b=>b.stop);
    // ---- the Review
    const attrs = d => Object.entries(d || {}).map(([k, v])=>`data-${k}="${esc(v)}"`).join(' ');
    function btn(b, f, k) {
      const off = h.blocked() && !f.free;
      return f.action ? h.button(f.label, f.action, 'row-btn rev-btn', off, attrs(f.data))
        : h.button(f.label, 'revFix', 'row-btn rev-btn' + (k === 0 ? ' primary' : ''), off, `data-k="${esc(b.key)}" data-i="${k}"`);
    }
    // the one main button "Fix it for me" and its line of what it will do ('' when no repair can: the row's own buttons then)
    const fxHost = () => h.fx?.() || null;
    const fxBtn = b => b.fx && window.FixIt && fxHost() ? window.FixIt.button(b.fx.code, b.fx.data, fxHost()) : '';
    const fixable = list => list.filter(b=>b.fx && window.FixIt && fxHost() && window.FixIt.can(b.fx.code, b.fx.data, fxHost()));
    function badRow(b, i) {
      const pic = b.item?.pic ? `<span class="rev-pic">${b.item.pic}</span>` : `<span class="rev-ic" aria-hidden="true">${h.icon(b.wait ? 'clock' : b.icon || 'alert')}</span>`;
      const where = [b.who === 0 || b.who === 1 ? h.who[b.who] : '', b.place].filter(Boolean).join(' · ');
      const name = b.item?.name ? `<strong class="rev-name">${esc(b.item.name)}</strong>` : '';
      const go = fxBtn(b), btns = b.fix.map((f, k)=>btn(b, f, k)).join('');
      return `<li class="rev-bad${b.wait ? ' rev-wait' : ''}" id="rev-bad-${i}" data-bad="${esc(b.key)}" tabindex="-1">${pic}<span class="rev-body">${name}${where ? `<small class="rev-place">${esc(where)}</small>` : ''}<span class="rev-why">${esc(b.text)}</span>${go || btns ? `<span class="rev-btns">${go}${go ? btns.replace(/ primary"/g, '"') : btns}</span>` : ''}</span></li>`;
    }
    // every <li> of a part of the Review: its group, and (not the notes: items, Trial, Test mode, warnings) what its x takes out
    function tag(ref, grp, html) {
      return String(html || '').replace(/<li\b([^>]*)>([\s\S]*?)<\/li>/g, (all, at, inner)=>{
        const note = /class="[^"]*\b(basket-items|basket-trial|basket-test|basket-wear|tt-warn|muted)\b/.test(at);
        const x = ref && !note ? `<button type="button" class="rev-x" data-action="revDrop" data-rev="${esc(ref)}" aria-label="${esc(t('pcDrop'))}" title="${esc(t('pcDrop'))}"${h.blocked() ? ' disabled' : ''}>${h.icon('x')}</button>` : '';
        return `<li${at} data-grp="${esc(grp)}"${ref && !note ? ` data-rev="${esc(ref)}"` : ''}>${inner}${x}</li>`;
      });
    }
    function list(html) {
      const lis = [...String(html || '').matchAll(/<li\b[^>]*>[\s\S]*?<\/li>/g)].map(m=>m[0]);
      const grp = li => /^<li\b[^>]*\bdata-grp="([a-z]+)"/.exec(li)?.[1] || '', rows = lis.filter(li=>GROUPS.includes(grp(li))), x = li => /^<li\b[^>]*\bdata-rev=/.test(li);
      const used = GROUPS.filter(g=>rows.some(li=>grp(li) === g)), heads = used.length > 1 && rows.filter(x).length >= 5;
      const head = g => heads ? `<li class="rev-group" role="presentation">${esc(g === 'lucia' ? h.who[0] : g === 'jason' ? h.who[1] : t(g === 'cars' ? 'pcGrpCars' : g === 'money' ? 'pcGrpMoney' : 'pcGrpOther'))}</li>` : '';
      const top = lis.filter(li=>!grp(li) && /basket-test/.test(li)), end = lis.filter(li=>!grp(li) && !/basket-test/.test(li));
      const bad = shown(stops());
      const leave = bad.length && bad.every(b=>b.fix.some(f=>f.leave)) && rows.some(x);
      const many = fixable(bad).length, done = window.FixIt && fxHost() ? window.FixIt.doneHtml(fxHost()) : '';
      const fixHead = bad.length ? `<li class="rev-fixhead" role="presentation"><span class="rev-fixsay">${h.icon('alert')}<span>${esc(t('pcFixHead'))}</span></span>${many > 1 ? h.button(tv('fxAll', {n:many}), 'fixAll', 'row-btn primary rev-fixall', h.blocked()) : ''}${leave ? h.button(t('pcLeave'), 'revLeave', 'row-btn rev-leave', h.blocked()) : ''}</li>` : '';
      const late = S.late.length && S.ok && S.ok === h.sig() ? S.late : [], lost = S.lost.length && S.ok && S.ok === h.sig() ? S.lost : [];
      // 2026-12-23 round 4: while the editor is busy or can't be reached every button here is grey: one line says why
      const off = h.blocked() && (h.offline() || h.running?.()) && (lis.length || bad.length) ? `<li class="rev-off muted" role="status">${h.icon('info')}<span>${esc(t(h.offline() ? 'pcOffline' : 'pcBusy'))}</span></li>` : '';
      return off + done + fixHead + bad.map(badRow).join('') + top.join('') + used.map(g=>head(g) + rows.filter(li=>grp(li) === g).join('')).join('') + lateSaid(late, true).map(x=>`<li class="rev-late muted" role="note">${x}</li>`).join('')
        + lostSaid(lost, true).map(x=>`<li class="rev-late rev-lost" role="note">${x}</li>`).join('')
        + (S.keep.length && S.ok && S.ok === h.sig() ? h.keepSaid?.(S.keep) || [] : []).map(x=>`<li class="rev-late rev-keep" role="note">${x}</li>`).join('') + end.join('');   // (rev-keep: 2026-12-27)
    }
    const nameOf = k => k?.place && h.placeName?.(k.place) || (k?.name ? h.pieceName?.(k.kit) || String(k.name) : t(LATE[k?.role] || 'pcLateClothes'));
    function lateSaid(late, btns = false) {
      return (Array.isArray(late) ? late : []).slice(0, 2).map(x=>{
        const n = x?.who === 'jason' || x?.who === 1 ? 1 : 0, one = h.person?.(n) || '',      // (2026-12-24: one of the game's people is on whole: their name, and what to do then. seen false: nobody sees it go)
          all = (Array.isArray(x?.kits) ? x.kits : []).filter(k=>k?.seen !== false).map(nameOf);
        // 2026-12-23 (first-time users #9): a button that takes one of these off, when it is one of the picks (its drawing place is free then)
        const off = btns && !one && window.FixIt && fxHost() ? (x.kits || []).map(k=>/^[0-9a-f]{8}$/.test(k?.kit || '') ? window.FixIt.button('late:off', {who:n, piece:k.kit}, fxHost()) : '').find(Boolean) || '' : '';
        return !all.length ? '' : one ? `${h.icon('info')}<span>${esc(tv('pcLateOne', {name:one, pieces:[...new Set(all)].join(', ')}))}</span>` : `${h.icon('info')}<span>${esc(tv('pcLate', {who:h.who[n], pieces:[...new Set(all)].join(', ')}))} ${esc(t('pcLateWhy'))}</span>${off}`;
      }).filter(Boolean);
    }
    const lateLine = late => lateSaid(late).map(x=>`<p class="muted small cars-skipped" role="note">${x}</p>`).join('');
    // 2026-12-23 (REVIEW-8, the owner: nothing put on is lost without a word): clothes worn before a swap that the engine could not put on
    // again with the new look (its check's 'notAgain', the slot's after Prepare): a line for each character, by name, with "Fix it for me"
    // that puts the first of them on again with Wear it now (the engine's check then says whether it can go there)
    function lostSaid(lost, btns = false) {
      const by = [0, 1].map(n=>(Array.isArray(lost) ? lost : []).filter(x=>(x?.who === 'jason' || x?.who === 1 ? 1 : 0) === n && x && (x.name || x.piece)));
      return by.map((xs, n)=>{
        if (!xs.length) return '';
        const go = btns && window.FixIt && fxHost() ? xs.map(x=>HEX8.test(x.piece || '') ? window.FixIt.button('again:on', {who:n, piece:x.piece, name:String(x.name || '')}, fxHost()) : '').find(Boolean) || '' : '';
        return `${h.icon('alert')}<span>${esc(tv('pcAgain', {who:h.who[n], pieces:[...new Set(xs.map(x=>String(x.name || x.piece)))].join(', ')}))}</span>${go}`;
      }).filter(Boolean);
    }
    const lostLine = lost => lostSaid(lost).map(x=>`<p class="small cars-skipped" role="note">${x}</p>`).join('');
    // 2026-12-23 HOOKS (BRIDGE, first-time users #9): the same lines for one character, with their button, as soon as the quiet check knows them
    const lateNow = n => lateSaid((S.late.length && S.ok && S.ok === h.sig() ? S.late : []).filter(x=>(x?.who === 'jason' || x?.who === 1 ? 1 : 0) === n), true);
    // 2026-12-28 the box "Modded pieces" of Custom Build (ui/npc-look.js): the engine's count for character n in this very edit (its check's 'places'): {row, now: true, false while the
    // engine still looks, null when the edit was refused (the foot says why)}; null without an edit: then the numbers of the save count
    const placesNow = n => { if (!mayAsk() || h.nothing?.()) return null; const s = h.sig(); return {row:S.at === h.slot() ? S.places.find(x=>x?.inv === n) || null : null, now:S.ok === s ? true : S.eng?.sig === s ? null : false}; };
    function sum(n) {
      const bad = shown(stops());
      if (!bad.length) return '';
      return tv('pcSum', {ok:Math.max(0, n - new Set(bad.filter(b=>b.counted).map(b=>b.ref)).size), bad:bad.length});
    }
    // ---- the bar: a line for each thing that stops Prepare and has no line of its own (a wrong box has #amount-error, the phone
    // list and a plate #cat-error). One outfit that can't be saved says it as before (ozFixWhy, with Fix it)
    function bar() {
      const bs = blocks(), up = bs.find(b=>b.key === 'upold');
      if (up) return `${h.icon('alert')}<span>${esc(up.text)}</span>${h.button(up.fix[0].label, up.fix[0].action, 'row-btn', h.blocked(), attrs(up.fix[0].data))}`;
      const line = (text, b, f) => `<span class="bar-line">${h.icon(b.wait ? 'clock' : 'alert')}<span>${esc(text)}</span>${f ? btn(b, f, 1) : ''}</span>`;
      const oe = bs.filter(b=>b.bar), first = oe[0]?.bar, fixIt = o => ({label:t('ozFix'), action:'oeFix', data:{who:o.who, slot:o.slot}});
      const one = first ? `${h.icon('alert')}<span>${esc(tv('ozFixWhy', {who:h.who[first.who], place:first.name || t('ozOne')}))}</span>${btn({}, fixIt(first), 1).replace(' rev-btn', '')}` : '';
      if (S.press) return line(t('pcCheckAll'), {wait:true}, null);
      const more = oe.slice(1).map(b=>line(tv('ozFixWhy', {who:h.who[b.bar.who], place:b.bar.name || t('ozOne')}), b, fixIt(b.bar)))
        .concat(bs.filter(b=>b.key === 'busy' || b.key === 'engine' || /^(twice|same):/.test(b.key)).map(b=>line((b.item?.name ? b.item.name + ': ' : '') + b.text, b, b.wait ? null : {label:t('pcShow'), action:'prepWhy'})));
      return one + more.join('');
    }
    // Prepare stays a button while something stops it (the owner: "they can't click because prepare changes it's not highlighted,
    // it's off"): it is still off and sends nothing, and this press over it opens the Review at the first broken row
    // 2026-12-23 round 4 (the owner: "when they can't click, because Prepare changes is not highlighted, it has to show him what's wrong"):
    // Prepare is never grey without words: nothing picked yet, the editor busy with a step, no connection to the editor: one plain line
    const idle = say => `<button type="button" class="prep-cover idle" data-action="prepWhy" aria-label="${esc(say)}" title="${esc(say)}" data-n=""><span class="prep-say">${esc(say)}</span></button>`;
    function cover() {
      if (h.blocked()) return h.offline() ? idle(t('pcOffline')) : h.running?.() ? idle(t('pcBusy')) : '';   // (a short request of the page: no line)
      if (S.press) return `<button type="button" class="prep-cover wait" data-action="prepWhy" aria-label="${esc(t('pcCheckAll'))}" title="${esc(t('pcCheckAll'))}" data-n="…"></button>`;   // Prepare was pressed: the engine looks at the edit first
      const bad = shown(stops());
      if (!bad.length) return stops().some(b=>b.key === 'nothing') ? idle(t('pcNothing')) : '';
      const wait = bad.every(b=>b.wait), say = wait ? t('pcChecking') : tv('pcNotReady', {n:bad.length});
      return `<button type="button" class="prep-cover${wait ? ' wait' : ''}" data-action="prepWhy" aria-label="${esc(say)}" title="${esc(say)}" data-n="${wait ? '…' : bad.length}"><span class="prep-say">${esc(say)}</span></button>`;   // 2026-12-22 the words on the page, not only a tip
    }
    function reveal() {
      const d = reviewEl(); if (!d) return;
      d.open = true;
      const li = d.querySelector('.rev-bad');
      li?.scrollIntoView?.({block:'nearest'}); li?.focus?.({preventScroll:true});
    }
    // ---- the engine's check (never in the demo, never for a library save: nothing of the Character Studio goes there)
    const mayAsk = () => !h.MOCK && !h.lib() && !!h.slot();
    const pageStops = () => blocks().some(b=>b.stop && b.from === 'page');
    function settle(s, r) {
      if (r?.thrown) { const e = r.thrown; if (refusal(e)) S.eng = {x:norm(e), raw:e, sig:s, from:'check'}; return; }   // no such route, no engine, busy: go on without it
      if (r?.ok === true) { S.ok = s; S.places = Array.isArray(r.places) ? r.places : []; S.at = h.slot(); S.late = Array.isArray(r.late) ? r.late : []; S.lost = Array.isArray(r.notAgain) ? r.notAgain : []; S.keep = Array.isArray(r.keep) ? r.keep : []; if (S.eng?.sig === s) S.eng = null; return; }
      if (r && r.ok === false && codeOf(r)) { const e = {...r, code:codeOf(r)}; S.eng = {x:norm(e), raw:e, sig:s, from:'check'}; }
    }
    async function ask() {
      if (S.run) { S.again = true; return S.run; }
      const body = h.body(), s = JSON.stringify(body);
      S.asked = s;
      S.run = (async () => { try { return await h.ask(body); } catch (e) { return {thrown:e}; } })();
      let r; try { r = await S.run; } finally { S.run = null; }
      if (h.sig() === s) settle(s, r);   // an answer for an edit that changed meanwhile is dropped
      h.refresh();
      if (S.again) { S.again = false; if (h.sig() !== s && open()) void ask(); }
      return r;
    }
    // (2026-12-23 HOOKS, BRIDGE: also while the Character Studio is open, h.csLive(): its foot says at once what can't go together)
    const watch = () => open() || !!h.csLive?.();
    function tick() {
      if (!mayAsk() || !watch() || pageStops() || h.nothing?.()) return;
      const s = h.sig();
      if (s === S.asked || s === S.ok) return;
      S.asked = s;   // one wait for this edit; a later change starts it again
      if (S.timer) clearTimeout(S.timer);
      S.timer = setTimeout(()=>{ S.timer = null; if (watch() && h.sig() === s) void ask(); else S.asked = ''; }, WAIT);
    }
    // 2026-12-23 ONE PRESS (the owner: "it's taking time when I press preparing"): on every edit page, once the picks rest, the engine looks at the
    // edit, so the press on Prepare finds the answer there. Asked from the page's own clock (app.js poll, once a second)
    function rest() {
      const s = reviewEl() && !watch() && h.rest?.() && mayAsk() && !h.nothing?.() && !pageStops() ? h.sig() : '';
      if (s !== S.rest) { S.rest = s; S.since = Date.now(); return; }
      if (s && s !== S.asked && s !== S.ok && !S.run && Date.now() - S.since >= WAIT) void ask();
    }
    // the browser has shown what was drawn last (150 ms at most: a window out of view draws nothing); without a browser (the page's self-test): nothing to wait for
    const seen = () => typeof requestAnimationFrame !== 'function' ? null : new Promise(r=>{ setTimeout(r, 150); requestAnimationFrame(()=>requestAnimationFrame(r)); });
    // 2026-12-23 ONE PRESS: the window over the page from the press until the task's own page: what happens now, and that one press is enough;
    // Cancel only while the engine looks at the edit (nothing is sent yet)
    function wait(step) {
      return `<div class="prep-scrim"></div><section class="prep-card" role="alertdialog" aria-modal="true" aria-labelledby="prep-title" aria-describedby="prep-say"><span class="prep-spin" aria-hidden="true"></span><div class="prep-words"><h2 id="prep-title">${esc(t('atPreparing'))}</h2><p id="prep-say" role="status">${esc(t(step === 'make' ? 'prepMaking' : 'pcCheckAll'))}</p><small>${esc(t('prepOnce'))}</small></div><span class="prep-line" aria-hidden="true"><i></i></span>${step === 'make' ? '' : `<div class="actions">${h.button(t('askCancel'), 'prepStop', 'ghost small-btn')}</div>`}</section>`;
    }
    async function press() {
      if (!mayAsk()) return true;
      if (S.press) return false;
      S.press = true;
      try {
        const s = h.sig();
        if (S.ok !== s) { h.refresh(); while (S.run) await S.run; if (h.sig() !== s) return false; if (S.ok !== s && S.eng?.sig !== s) await ask(); if (h.sig() !== s) return false; }   // changed meanwhile: that edit was not asked about
        if (S.eng && S.eng.sig === h.sig()) { if (!h.quiet?.()) reveal(); return false; }   // (2026-12-23 HOOKS BRIDGE: in the Character Studio its foot says it)
        S.sent = h.sig();
        return true;
      } finally { S.press = false; }
    }
    // ---- the buttons
    function click(action, el) {
      if (action === 'prepWhy' && S.press) return true;
      if (action === 'prepWhy' && el?.classList?.contains?.('idle')) return true;   // (its words are the help: nothing to open)
      if (action === 'prepWhy') { if (!reviewEl()) h.toEdit(); reveal(); return true; }
      if (action === 'fixAll') {   // every problem that has a repair, one after the other (each one looked at again after the one before)
        if (!h.blocked() && window.FixIt && fxHost()) void window.FixIt.all(fixable(shown(stops())).map(b=>({key:b.key, code:b.fx.code, data:b.fx.data})), fxHost()).then(()=>h.after());
        return true;
      }
      if (!['revFix', 'revDrop', 'revLeave'].includes(action)) return false;
      if (h.blocked() && action !== 'revFix') return true;
      if (action === 'revDrop') { const ref = el?.dataset?.rev || ''; if (ref) { h.drop(ref); if (S.eng && h.refOf(S.eng.x) === ref) S.eng = null; h.after(); } return true; }
      if (action === 'revFix') {
        const b = blocks().find(x=>x.key === el?.dataset?.k), f = b?.fix[Number(el?.dataset?.i)];
        if (f?.run && (f.free || !h.blocked())) { f.run(); h.after(); }
        return true;
      }
      // Leave these out: every broken item out, each its own way (a wrong box goes back to its number), then Prepare the rest
      for (let k = 0; k < 40; k++) { const b = shown(stops()).find(x=>x.fix.some(f=>f.leave)); if (!b) break; b.fix.find(f=>f.leave).run(); }
      h.after();
      if (!shown(stops()).length) void h.patch();
      return true;
    }
    // the error page of a refused Prepare: which item, the reason, and the way to it in the Review (the picks stay)
    function errorBox(error) {
      if (!refusal(error)) return '';
      const x = {...norm(error), raw:error}, it = h.item(x) || {};
      if (!it.name && x.who === null) return '';
      const where = [x.who === 0 || x.who === 1 ? h.who[x.who] : '', it.place].filter(Boolean).join(' · ');
      return `<div class="rev-err" id="rev-err" role="note">${it.pic ? `<span class="rev-pic">${it.pic}</span>` : `<span class="rev-ic" aria-hidden="true">${h.icon('alert')}</span>`}<span class="rev-body"><small>${esc(t('pcErrItem'))}</small>${it.name ? `<strong class="rev-name">${esc(it.name)}</strong>` : ''}${where ? `<small class="rev-place">${esc(where)}</small>` : ''}${x.why ? `<span class="rev-why">${esc(whyOf(x))}</span>` : ''}<span class="rev-btns">${h.button(t('pcShowReview'), 'prepWhy', 'row-btn primary', false)}</span></span></div>`;
    }
    // the demo (?mock=1&review=1): the Review open with a refusal as the engine gives it (the demo never asks the engine)
    function demo(e) { S.eng = e ? {x:norm(e), raw:e, sig:'*demo*', from:'check'} : null; }
    document.addEventListener?.('toggle', ev=>{ if (ev.target?.id === 'review' && ev.target.open) tick(); }, true);
    const api = {asks:mayAsk, wait, seen, rest, now:()=>h.sig(), fxOf, fixable, blocks, stops, list, tag, sum, bar, cover, tick, press, click, errorBox, lateLine, lostLine, lateNow, placesNow, nameOf, reveal, demo, refusal, norm, whyOf, _state:S, _host:h};   // _host: the page's self-test
    window.PrepCheck.it = api;   // the page's self-test reads it
    return api;
  };
})();
