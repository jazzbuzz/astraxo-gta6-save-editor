'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Save to PC (Trial, ui/pccopy.js; the owner, 2026-12-27: "when people edit and finish, then they have an option to save it, so it will
// convert to PC. Don't make a section for PC only"): the button at the end of editing for a PS5 and an Xbox save, its page, Saved with
// Put back; Open a PC save in My saves, its list, the editor's line, back to the PC or to a PS5; against the demo's PC game (?mock=1&xbox=1,
// mock.js SaveDemoPc) in ten languages, its refusals and where they lead, and the same way through a stand-in of the engine's
// POST /api/pccopy (the real transport: what is sent, Astra XO's left part sends nothing, saves given back when a console is chosen).
// Never where it can't work: no PC part in the engine (Mac, Linux), the phone, without pccopy.js; and never a section of its own. Its
// words: every pcc word in 10 languages, translated and used; every task step and refusal of the engine (CONTRACT.md, and the engine's
// own files when they are there) with words and a next step; French vous, Russian вы; no names of others.
// ui/selftest.cjs calls it: const pcCopyChecks = () => require('./selftest.pccopy.cjs')({createHarness, check});
const fs = require('fs'), path = require('path');
const UI = __dirname, ENG = path.join(__dirname, '..', 'engine');
const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
const FILES = ['xbox.locales.js', 'xbox.js', 'pccopy.locales.js', 'pccopy.js'];
// the contract with the engine (pc-copy-mode CONTRACT.md, 2026-12-24): the task steps (app.stage) and the refusals; pc_pack_failed
// is the plan's (SPEC 2.5) for an edited save that does not pack; pc_zip_only came with the lead's review (VIctory, Leonida)
const STAGES = ['pc_opening', 'pc_open_ready', 'pc_packing', 'pc_backing_up', 'pc_writing', 'pc_checking', 'pc_written', 'pc_putting_back', 'pc_put_back',
  'pc_reading_ps5', 'pc_reading_saves', 'pc_making_files', 'pc_files_ready', 'pc_emptied', 'pc_swap_ready'];
const CODES = ['pc_no_folder', 'pc_copy_only', 'pc_bad_slot', 'pc_no_save', 'pc_damaged', 'pc_legacy', 'pc_unreadable', 'pc_running', 'pc_running_unknown', 'pc_changed',
  'pc_packaged', 'pc_write_denied', 'pc_write_readonly', 'pc_write_locked', 'pc_disk_full', 'pc_write_failed', 'pc_not_removed', 'pc_verify_failed', 'pc_backup_failed',
  'pc_blobs_unknown', 'pc_version_full', 'pc_not_open', 'pc_no_change', 'pc_confirm_needed', 'pc_no_backup', 'pc_pack_failed', 'pc_zip_only',
  'pc_save_here',          // 2026-12-27: a save of the PC game under My saves' "Open a save file" (engine/app.py job_swap_folder)
  // 2026-12-27 PS5 <-> PC (engine/pcps5.py and pccopy.py's ps5* actions)
  'pc_ps5_none', 'pc_ps5_zip', 'pc_ps5_no_editor', 'pc_ps5_no_place', 'pc_ps5_no_plan', 'pc_files_failed', 'pc_files_gone', 'pc_newer_there'];
const SHARED = ['busy', 'xbox_keys_missing', 'xbox_keys_download', 'xbox_keys_unknown', 'invalid_recovery_file', 'xbox_windows_required'];
// the engine's own steps and refusals, read from its files when they are there (engine/pccopy.py, pcsave.py, pcplaces.py, pczip.py)
function engineSays() {
  const src = ['pccopy.py', 'pcsave.py', 'pcplaces.py', 'pczip.py', 'pcps5.py'].map(f => path.join(ENG, f)).filter(f => fs.existsSync(f)).map(f => fs.readFileSync(f, 'utf8')).join('\n');
  const all = re => [...new Set([...src.matchAll(re)].map(m => m[1]))];
  return {codes:[...all(/(?:PcError|Ps5Error|Fail)\(\s*'(pc_[a-z0-9_]+)'/g), ...all(/return False, '(pc_[a-z0-9_]+)'/g)], stages:all(/stage\(\s*'(pc_[a-z0-9_]+)'/g), files:src.length > 0};
}
const sentences = s => (String(s).match(/[.!?](\s|$)|[。！？]/g) || []).length;

module.exports = async ({createHarness, check}) => {
  const flush = () => new Promise(resolve => setImmediate(resolve)), settle = async (n = 6) => { for (let i = 0; i < n; i++) await flush(); };
  const read = f => fs.readFileSync(path.join(UI, f), 'utf8'), bare = s => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  const deep = el => !el ? '' : (el.textContent || '') + ' ' + el.children.map(deep).join(' '), say = el => deep(el).replace(/\s+/g, ' ').trim();
  const cls = el => (el?.attrs.class || '').split(/\s+/);
  const marks = s => (String(s).match(/\{\w+\}/g) || []).sort().join(), bad = s => /undefined|\bnull\b|\{\w+\}|NaN|\[object/.test(s);
  const ph = (query = '&xbox=1', storage = new Map([['axo.platform', 'xbox']]), files = FILES) => createHarness(true, storage, false, query, false, [], files);
  const UIC = ph().sandbox.UI_COPY, EN = UIC.en;
  // My saves, Open a PC save: the way to the saves of the PC game
  const toList = async h => { h.click('#nav-mysaves'); await settle(2); h.click('#ms-openpc'); await settle(2); };
  const lit = h => { const s = h.root.querySelector('.xb-switch'); return [cls(s).includes('is-pc'), ...(s?.querySelectorAll('.xb-plat.on') || []).map(x => say(x.querySelector('.xb-plat-n')))].join(); };   // which console is lit
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => k in v ? String(v[k]) : m);

  // ---- 1. the files: loaded right after xbox.js and before the last words and app.js; no network, timer, picture or eval; calm; our lines
  { const html = read('index.html'), js = bare(read('pccopy.js')), css = read('pccopy.css'), at = f => html.indexOf(`<script defer src="${f}"></script>`), link = f => html.indexOf(`<link rel="stylesheet" href="${f}">`);
    check(at('xbox.locales.js') > 0 && at('xbox.js') > at('xbox.locales.js') && at('pccopy.locales.js') > at('xbox.js') && at('pccopy.js') > at('pccopy.locales.js') && at('error-words.locales.js') > at('pccopy.js') && at('app.js') > at('error-words.locales.js')
      && link('xbox.css') > 0 && link('pccopy.css') > link('xbox.css') && html.split('pccopy.js').length === 2 && html.split('pccopy.locales.js').length === 2 && html.split('pccopy.css').length === 2,
      'PC copy: index.html loads its looks after the Xbox looks, its words and then its page right after xbox.js, each once, all before error-words.locales.js and app.js');
    check(!/fetch\(|XMLHttpRequest|setInterval|setTimeout|requestAnimationFrame|<img|https?:|\son[a-z]+="|innerHTML|eval\(|new Function|import\(/.test(js) && !/url\(|@import|https?:/i.test(css),
      'PC copy: no network, timer, picture, inline handler or eval of its own (the engine reads and writes the folder)');
    check(/prefers-reduced-motion:reduce/.test(css) && /forced-colors:active/.test(css) && !/font(-size)?:[^;}]*(?<![\d.])(\d|1[01])(\.\d+)?px/.test(css.replace(/\/\d+(\.\d+)?/g, '')),
      'PC copy: calm with reduced motion, forced colours, no text under 12 px');
    const OURS = ["'use strict';", '// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN',
      '// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.'];
    check(['pccopy.js', 'pccopy.locales.js', 'selftest.pccopy.cjs'].every(f => read(f).split('\n').slice(0, 3).join('\n') === OURS.join('\n'))
      && css.split('\n')[0] === '/* Astra XO by JazzBuzz. GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps this line. */',
      'PC copy: our two lines on top of its page, words and checks, the short line on its looks'); }

  // ---- 2. the words: every pcc word in 10 languages, translated, used, with the same {marks}; every engine step and refusal said, with a next step
  { const keys = Object.keys(EN).filter(k => /^pcc[A-Z]/.test(k)), src = ['pccopy.js', 'mysaves.js', 'app.js'].map(f => bare(read(f))).join('\n');
    const wrong = LANGS.flatMap(l => keys.filter(k => typeof UIC[l][k] !== 'string' || !UIC[l][k].trim() || marks(UIC[l][k]) !== marks(EN[k]) || (l !== 'en' && UIC[l][k] === EN[k])).map(k => l + ':' + k));
    const idle = keys.filter(k => !new RegExp(`'${k}'`).test(src));
    const lits = [...new Set([...src.matchAll(/'(pcc[A-Z][A-Za-z]*)'/g)].map(m => m[1]))], miss = lits.filter(k => !EN[k]);
    const shared = [...new Set([...src.matchAll(/'(xb[A-Z][A-Za-z]*|trialTag|device|askRestoreOk|msName)'/g)].map(m => m[1]))].filter(k => !/^xbPc/.test(k) && typeof EN[k] === 'string');
    const noShared = LANGS.flatMap(l => shared.filter(k => typeof UIC[l][k] !== 'string' || !UIC[l][k].trim()).map(k => l + ':' + k));
    check(keys.length >= 60 && lits.length === keys.length && !wrong.length && !idle.length && !miss.length && shared.length >= 10 && !noShared.length,
      `PC copy: all ${keys.length} words in 10 languages, translated, used in pccopy.js, with the same {marks}; the ${shared.length} shared words it uses are there: ` + [...wrong, ...idle, ...miss, ...noShared].slice(0, 12).join(' '));
    const eng = engineSays(), stages = [...new Set([...STAGES, ...eng.stages])], codes = [...new Set([...CODES, ...eng.codes])];
    const sub = LANGS.flatMap(l => [...stages.filter(k => !UIC[l].stages?.[k] || (l !== 'en' && UIC[l].stages[k] === EN.stages[k])).map(k => l + ':stages.' + k),
      ...codes.filter(k => !UIC[l].errors?.[k] || UIC[l].errors[k] === UIC[l].errors.internal || (l !== 'en' && UIC[l].errors[k] === EN.errors[k])).map(k => l + ':errors.' + k)]);
    const next = codes.filter(k => sentences(EN.errors[k]) < 2);
    check(!sub.length && !next.length && (!eng.files || eng.codes.length >= 10),
      `PC copy: the ${stages.length} task steps and the ${codes.length} refusals of the engine (${eng.files ? eng.codes.length + ' read from its files' : 'its files are not there yet: the contract\'s'}) have their own words in 10 languages, translated, and every refusal says what to do next: ` + [...sub, ...next].slice(0, 12).join(' '));
    check(LANGS.every(l => SHARED.every(c => UIC[l].errors?.[c])), 'PC copy: the shared refusals it passes on (busy, the save key, an unreadable save) have their words in 10 languages');
    const texts = l => [...keys.map(k => UIC[l][k]), ...stages.map(k => UIC[l].stages[k]), ...codes.map(k => UIC[l].errors[k])].map(String);
    const tu = texts('fr').filter(s => /(^|[^\p{L}’'])(tu|toi|ton|ta|tes|t’|t')(?![\p{L}])/iu.test(s)), ty = texts('ru').filter(s => /(^|[^\p{L}])(ты|тебя|тебе|тобой|твой|твоя|твоё|твое|твои|твоих|твоего|твоей|твоим)(?![\p{L}])/iu.test(s));
    const vous = texts('fr').filter(s => /\bvous\b|\bvotre\b|\bvos\b|-vous\b|-les\b|-le\b|-la\b/i.test(s)).length, vy = texts('ru').filter(s => /(^|[^\p{L}])(вы|вас|вам|ваш|ваша|ваши|ваших|вашей)(?![\p{L}])/iu.test(s)).length;
    check(!tu.length && !ty.length && vous >= 20 && vy >= 10, 'PC copy: French says vous and Russian вы, never tu or ты: ' + [...tu, ...ty].slice(0, 4).join(' | '));
    const dash = [...keys.map(k => EN[k]), ...stages.map(k => EN.stages[k]), ...codes.map(k => EN.errors[k])].filter(s => /[—–]/.test(s));
    const named = LANGS.flatMap(l => texts(l).filter(s => /save ?garage|nothgm|lottews|noamb15|save converter/i.test(s)));
    check(!dash.length && !named.length, 'PC copy: no dash in the English words; no name of others in any language: ' + [...dash, ...named].slice(0, 4).join(' | ')); }

  // ---- 3. never where it can't work: no PC part in the engine (Mac, Linux), the phone, without pccopy.js; and no section of its own anywhere:
  // the consoles are PS5 and Xbox, as before
  { const X = ph().sandbox.PcCopyFlow, on = {pcCopy:{supported:true}};
    check(X.can(on, false) === true && X.can(on, true) === false && X.can({pcCopy:{supported:false}}, false) === false && X.can({}, false) === false && X.where() === 'cloud' && X.on(on, false) === false,
      'Save to PC: it can work only where the engine says so, never on the phone; no PC save is open at first');
    const base = (s = 'connect') => ph().sandbox.SaveDemo.create(s).state, XD = ph().sandbox.SaveDemoXbox, PD = ph().sandbox.SaveDemoPc;
    const real = (E, query, storage, files = FILES) => { const h = createHarness(false, storage, false, query, false, [], files);
      h.sandbox.fetch = async (url, o = {}) => ({ok:true, status:200, json:async()=>JSON.parse(JSON.stringify((o.method || 'GET') === 'GET' && url === '/api/state' ? E : {}))}); return h; };
    const pollOnce = async h => { const due = h.timeouts.filter(x => x.fn.name === 'poll'); for (const x of due) h.timeouts.splice(h.timeouts.indexOf(x), 1); for (const x of due) await x.fn(); await settle(); };
    const page = async (E, query = '', plat = 'ps5', files = FILES) => { const h = real(E, query, new Map([['axo.platform', plat], ['gta6-save-editor.language', 'en']]), files); await settle(); await pollOnce(h); return h; };
    const E = (pc = PD.copy(), s = 'edit') => ({...base(s), xboxCloud:XD.cloud(), pcCopy:pc}), NONE = {supported:false, trial:true};
    const at = async h => { const Q = s => h.root.querySelector(s), bar = !!Q('[data-action="xbPcBarToPc"]'); h.click('#nav-mysaves'); await settle(4); return [bar, !!Q('#ms-openpc')].join(); };
    const got = {here:await at(await page(E())), mac:await at(await page(E(NONE))), phone:!!(await page(E(), '&phone=1')).root.querySelector('[data-action="xbPcBarToPc"]'),
      noJs:!!(await page(E(), '', 'ps5', FILES.filter(f => !/pccopy/.test(f)))).root.querySelector('[data-action="xbPcBarToPc"]')};
    check(got.here === 'true,true' && got.mac === 'false,false' && !got.phone && !got.noJs, 'Save to PC: on Edit save and in My saves (Open a PC save) with the engine\'s PC part; nowhere without it (Mac, Linux), on the phone, or without pccopy.js', got);
    const x = await page(E(PD.copy(), 'connect'), '', 'xbox'), p5 = await page(E(PD.copy(), 'connect')), menus = [x, p5].map(h => h.root.querySelectorAll('.nav-item').map(say).join(' | '));
    const plats = [x, p5].map(h => h.root.querySelectorAll('.xb-switch .xb-plat').map(b => say(b.querySelector('.xb-plat-n'))).join());
    check(say(x.root.querySelector('#screen-title')) === EN.xbConnectTitle && !!x.root.querySelector('#xb-ack') && !x.root.querySelector('.pcc-page') && !x.root.querySelector('.pcc-card') && plats.every(s => s === 'PS5,Xbox')
      && menus.every(m => m && !/\bPC\b/.test(m.replace(EN.atPhone || '', ''))) && !/pcps5|bridgePage|navItem|xb-pc-where/.test(read('pccopy.js') + read('app.js') + read('xbox.js') + read('mysaves.js')),
      'Save to PC: no PC section anywhere: the consoles are PS5 and Xbox, the Xbox Connect page is the Xbox cloud\'s, no PC entry in the left menu', {plats, menus}); }

  // ---- 4. the whole way of a PC save, in every language: My saves, Open a PC save, the folder, Choose folder and Forget, Your saves (ticks, a save that can't be
  // opened, the Autosave the game may be writing, the older layout), Open in the editor, its line, back to the saves, Save to your PC copy
  // (the ask), Saved (new version, the copy kept, Put back with its ask), leave (PS5 chosen: the PC saves are given back)
  { const off = [];
    for (const l of LANGS) {
      const storage = new Map([['axo.platform', 'ps5']]), h = ph('&xbox=1', storage), Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), T = UIC[l], F = h.sandbox.PcCopyFlow, asked = [];
      const step = () => say(Q('.steps .step.active .step-name')), main = () => say(Q('.main-card')), toast = () => say(h.root.querySelectorAll('.toast').at(-1));
      // each step names the parts of it that are not as they should be
      const need = (name, parts) => { const miss = Object.entries(parts).filter(([, ok]) => !ok).map(([k]) => k); if (miss.length) off.push(`${l}:${name}(${miss.join(',')})`); };
      const ticks = () => A('#pcc-saves input').filter(x => x.checked).map(x => x.attrs['data-slot']).join(), tick = async (slot, on) => { const x = A('#pcc-saves input').find(y => y.attrs['data-slot'] === slot); x.checked = on; h.dispatch('change', x); await settle(1); };
      const real = h.sandbox.SaveDemoPc, acts = []; h.sandbox.SaveDemoPc = {...real, act:(s, b) => { acts.push(b.action); return real.act(s, b); }};   // what the demo's engine is asked
      h.sandbox.confirm = text => { asked.push(text); return true; };
      h.language(l); h.scenario('edit'); await settle(2);
      const before = lit(h);
      h.click('#nav-mysaves'); await settle(2);
      const open0 = Q('#ms-openpc');
      need('my saves', {button:!!open0 && say(open0) === T.pccMine && !open0.disabled && !!open0.closest('.ms-tools') && !!Q('#ms-openfile'), words:!bad(main())});
      h.click('#ms-openpc'); await settle(2);
      need('list', {title:say(Q('#screen-title')) === T.pccSavesTitle, lit:before === 'false,PS5' && lit(h) === 'true', back:say(Q('[data-action="xbPcMineBack"]')).includes(T.msName)});
      h.click('[data-action="xbPcFolders"]'); await settle(2);
      need('folder', {kept:storage.get('axo.xbox.where') === 'pc' && F.where() === 'pc', title:say(Q('#screen-title')) === T.pccFolderTitle, lit:lit(h) === 'true',
        one:A('#pcc-folders .pcc-folder').length === 1, vodka:say(Q('#pcc-folders')).includes('VODKA'), inUse:say(Q('.pcc-folder.on')).includes(T.pccInUse), path:say(Q('.pcc-folder.on')).includes('app.skuza.vodka'),
        found:say(Q('.pcc-folder.on')).includes(T.pccHowFound), closed:say(Q('.pcc-game')) === T.pccClosed, pick:!!Q('[data-action="xbPcPick"]'), hint:say(Q('.pcc-hint')) === T.pccPickHint,
        noForget:!Q('[data-action="xbPcForget"]'), step:step() === T.steps[0], coach:say(Q('.coach')).includes(T.pccCoachSavesT), card:say(Q('.pcc-card')).includes(T.pccPc) && say(Q('.pcc-card')).includes('VODKA') && !!Q('.pcc-card .trial-chip'),
        noCloud:!Q('#xb-ack') && !A('.xb-card').some(e => !cls(e).includes('pcc-card')), noPs5:!Q('[data-action="discover"]'), words:!bad(main())});
      h.click('[data-action="xbPcPick"]'); await settle(2);
      const picked = {two:A('#pcc-folders .pcc-folder').length === 2, inUse:say(Q('.pcc-folder.on')).includes('D:\\Games\\VODKA\\data'), mine:say(Q('.pcc-folder.on')).includes(T.pccHowPicked),
        forget:!!Q('[data-action="xbPcForget"]'), use:!!Q('[data-action="xbPcUse"]')};
      h.click('[data-action="xbPcForget"]'); await settle(2);
      need('pick', {...picked, forgot:A('#pcc-folders .pcc-folder').length === 1 && !Q('[data-action="xbPcForget"]') && say(Q('.pcc-folder.on')).includes('app.skuza.vodka')});
      h.click('[data-action="xbPcSaves"]'); await settle(2);
      const rows = A('#pcc-saves .pcc-save'), shut = rows.find(r => cls(r).includes('off')), torn = rows.find(r => !!r.querySelector('.pcc-torn'));
      need('saves', {title:say(Q('#screen-title')) === T.pccSavesTitle, three:rows.length === 3, shut:!!shut && say(shut).includes(T.pccCantOpen) && say(shut.querySelector('code')) === 'trailing' && shut.querySelector('input').disabled,
        torn:!!torn && say(torn).includes(T.pccTorn) && say(torn).includes(T.xbAuto), pct:say(Q('#pcc-saves')).includes('49.5%'), ver:say(Q('#pcc-saves')).includes(fill(T.pccVer, {n:12})),
        slot:say(Q('#pcc-saves')).includes(fill(T.xbManual, {n:3})), legacy:say(Q('.pcc-legacy')).includes(T.pccLegacy) && say(Q('.pcc-legacy')).includes(fill(T.xbManual, {n:8})),
        at:!!Q('.pcc-at .trial-chip') && say(Q('.pcc-at')).includes('VODKA'), manual:ticks() === 'SARC0002', step:step() === T.steps[1], coach:say(Q('.coach')).includes(T.xbCoachOpenT),
        key:say(Q('.xb-keynote')) === T.xbKeyNote, open:!Q('[data-action="xbPcOpen"]')?.disabled, words:!bad(main())});
      await tick('SARC0015', true); const both = ticks() === 'SARC0002,SARC0015';
      await tick('SARC0002', false); await tick('SARC0015', false);
      const empty = ticks() === '' && !!Q('[data-action="xbPcOpen"]')?.disabled && say(Q('#pcc-tick-why')) === T.pccTickFirst;
      await tick('SARC0002', true); await tick('SARC0015', true);
      need('ticks', {both, empty, again:ticks() === 'SARC0002,SARC0015'});
      h.click('[data-action="xbPcOpen"]'); await settle();
      const line = Q('.pcc-editline');
      need('editor', {line:!!line && say(line).includes(T.pccEditAs) && say(line).includes(T.pccEditStay), tag:say(line?.querySelector('.pcc-tag')) === 'VODKA', trial:!!line?.querySelector('.trial-chip'),
        prepare:!!Q('[data-action="patch"]'), noCloud:!Q('#xb-ack'), step:step() === T.steps[2], toast:toast().includes(T.pccToastOpen), view:F.state().view === '', words:!bad(main())});
      h.click('.steps [data-step="1"]'); await settle(2);
      const back = {title:say(Q('#screen-title')) === T.pccSavesTitle, now:say(Q('.pcc-opennow')).includes(fill(T.xbManual, {n:3})) && say(Q('.pcc-opennow')).includes(T.xbAuto), lead:cls(Q('[data-action="xbPcEdit"]')).includes('primary')};
      h.click('[data-action="xbPcEdit"]'); await settle(2);
      need('back to editor', {...back, editor:!!Q('.pcc-editline')});
      h.scenario('upload'); await settle(2);          // the demo's prepared change (Manual save 3), the PC saves still open
      const up = A('#pcc-up .xb-save');
      need('save', {title:say(Q('#screen-title')) === T.pccSaveTitle, one:up.length === 1 && say(up[0]).includes('Back to the Coast') && say(up[0]).includes(fill(T.xbManual, {n:3})), close:say(Q('.pcc-close')) === T.pccCloseFirst,
        copy:say(Q('.pcc-backup')) === fill(T.pccBackupFirst, {folder:'C:\\Users\\Demo\\GTA6SaveEditor\\pc-copy\\backups'}), undo:say(Q('[data-action="xbPcUndo"]')) === T.xbUndo, save:!!Q('[data-action="xbPcSave"]') && !Q('[data-action="xbPcSave"]').disabled,
        back:!!Q('[data-action="editAgain"]'), trial:!!Q('.pcc-at .trial-chip') && say(Q('.pcc-at')).includes('VODKA') && !Q('[data-action="xbPcFolders"]'), step:step() === T.steps[3], coach:say(Q('.coach')).includes(T.pccSaveTitle), noXbox:!Q('#xb-ban') && !Q('#deleted'), words:!bad(main())});
      h.click('[data-action="xbPcSave"]'); await settle();
      const done = A('#pcc-done .pcc-done-row');
      need('done', {asked:asked[0] === T.pccSaveAsk, title:say(Q('#screen-title')) === T.pccDoneTitle, line:say(Q('.xb-done')).includes(T.pccDoneLine) && !!Q('.xb-done .trial-chip'),
        version:done.length === 1 && say(done[0]).includes(fill(T.pccVerFromTo, {from:12, to:13})), kept:say(Q('.pcc-kept')).includes(T.pccBackupAt) && say(Q('.pcc-kept')).includes('pc-copy\\backups\\2026-12-24'),
        putBack:!!Q('[data-action="xbPcPutBack"][data-slot="SARC0002"]'), backups:!!Q('[data-action="xbPcFolder"][data-which="backups"]'), toast:toast().includes(T.pccDoneTitle), step:step() === T.steps[3],
        coach:say(Q('.coach')).includes(T.pccCoachDoneT), words:!bad(main())});
      h.click('[data-action="xbPcPutBack"]'); await settle();
      const row2 = A('#pcc-done .pcc-done-row')[0];
      need('put back', {asked:asked[1] === fill(T.pccPutBackAsk, {name:fill(T.xbManual, {n:3})}), back:!!row2 && say(row2).includes(T.pccIsBack), once:!Q('[data-action="xbPcPutBack"]'), title:say(Q('#screen-title')) === T.pccDoneTitle,
        toast:toast().includes(T.pccToastBack), lead:cls(Q('[data-action="xbPcSaves"]')).includes('primary'), state:F.state().back.join() === 'SARC0002'});
      h.click('[data-action="xbPcSaves"]'); await settle(2);
      const v14 = say(A('#pcc-saves .pcc-save').find(r => r.querySelector('input').attrs['data-slot'] === 'SARC0002')).includes(fill(T.pccVer, {n:14}));
      if (!ticks().includes('SARC0002')) await tick('SARC0002', true);
      h.click('[data-action="xbPcOpen"]'); await settle();
      const open = !!Q('.pcc-editline');
      const none = lit(h) === 'true';
      h.click('#xb-plat-ps5'); await settle(2);         // leave: PS5 chosen in the left menu gives the PC saves back
      need('leave', {v14, open, none, gone:!Q('.pcc-editline') && !Q('.pcc-page') && !Q('.pcc-card'), ps5:storage.get('axo.platform') === 'ps5' && lit(h) === 'false,PS5' && storage.get('axo.xbox.where') === 'cloud',
        asked:acts.join() === 'scan,choose,forget,open,write,putback,open,leave'});   // (2026-12-27: the page looks for the folders anew when it opens)
      h.click('#nav-mysaves'); await settle(2); h.click('#ms-openpc'); await settle(2);
      const there = say(Q('#screen-title')) === T.pccSavesTitle; h.click('[data-action="xbPcMineBack"]'); await settle(2);
      need('back to my saves', {there, title:say(Q('#screen-title')) === T.msName, ps5:lit(h) === 'false,PS5'});
    }
    check(!off.length, 'Open a PC save: the whole way in every language (My saves, neither console lit while it is open, the folder, Choose folder and Forget, Your saves with ticks, the reason a save can\'t be opened, the Autosave the game may be writing, the older layout, Open in the editor, its line, back to the saves, Save to your PC copy with "Is the game closed?", Saved with the new version and the copy kept, Put back with its ask, leave, back to My saves): ' + off.join(' '), off); }

  // ---- 4b. Save to PC (2026-12-27), in every language and for both consoles: the button at the end of editing and on the last step; its page
  // (the save, the PC game folder saved in last first and another one to use, what it replaces there, Close the game first, the copy);
  // Saved with where to load it and Put back; back to the editor, the save still open for its console; a refusal leads back to its page
  { const off = [];
    for (const l of LANGS) for (const plat of ['ps5', 'xbox']) {
      const storage = new Map([['axo.platform', plat]]), h = ph('&xbox=1', storage), Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), T = UIC[l], asked = [];
      const main = () => say(Q('.main-card')), toast = () => say(A('.toast').at(-1)), now = lit(h);
      const need = (name, parts) => { const miss = Object.entries(parts).filter(([, ok]) => !ok).map(([k]) => k); if (miss.length) off.push(`${l}:${plat}:${name}(${miss.join(',')})`); };
      const real = h.sandbox.SaveDemoPc, acts = [], stop = {on:''};
      h.sandbox.SaveDemoPc = {...real, act:(s, b) => { acts.push(b.action + (b.action === 'ps5source' ? ':' + b.from : '')); if (b.action === 'ps5put' && stop.on) { const code = stop.on; stop.on = '';
        return {...JSON.parse(JSON.stringify(s)), job:{id:99000, kind:'pccopy-ps5put', status:'error', stage:'pc_writing', error:{code, detail:'[demo]'}, log:[]}}; } return real.act(s, b); }};
      h.sandbox.confirm = text => { asked.push(text); return true; };
      h.language(l);
      if (plat === 'xbox') { h.scenario('connect'); await settle(2); const ack = Q('#xb-ack'); if (ack) { ack.checked = true; h.dispatch('change', ack); await settle(1); }
        for (const a of ['xbSignin', 'xbConfirm', 'xbDownload', 'xbOpen']) { const b = Q(`[data-action="${a}"]`); if (b && !b.disabled) { h.click(`[data-action="${a}"]`); await settle(8); } } }
      else { h.scenario('edit'); await settle(2); }
      const btn = Q('[data-action="xbPcBarToPc"]'), consoleOn = lit(h);
      need('bar', {edit:!!Q('[data-action="patch"]'), button:!!btn && say(btn) === T.pccBarToPc && !btn.disabled && !!btn.closest('.action-bar'), noPsv:!Q('[data-action="xbPcBarToPsv"]'), lit:consoleOn === (plat === 'xbox' ? 'false,Xbox' : 'false,PS5')});
      h.click('[data-action="xbPcBarToPc"]'); await settle(10);
      const into = A('#pcc-into .pcc-folder'), slot = h.sandbox.PcCopyFlow.state().slot, name = slot === 'SARC0015' ? T.xbAuto : fill(T.xbManual, {n:Number(slot.slice(4)) + 1}), had = real.copy().saves.find(r => r.slot === slot);
      need('page', {title:say(Q('#screen-title')) === T.pccBarToPc, desc:main().includes(T.pccPutD), save:A('#pcc-put .xb-save').length === 1 && say(Q('#pcc-put')).includes(name) && !!Q('#pcc-put .trial-chip'),
        into:into.length === 2 && say(into[0]).includes('VODKA') && say(into[0]).includes(T.pccInUse) && say(into[1]).includes('VehicleForge') && !!into[1].querySelector('[data-action="xbPcTarget"]'),
        does:say(Q('.pcc-does')) === (had ? fill(T.pccPlanReplace, {name, title:had.title, n:had.version}) : fill(T.pccPlanNew, {name})), close:say(Q('.pcc-close')) === T.pccPsvClose, copy:say(Q('.pcc-backup')).includes('pc-copy\\backups'),
        put:!!Q('[data-action="xbPcPut"]') && !Q('[data-action="xbPcPut"]').disabled, back:say(Q('[data-action="xbPcBackEdit"]')).includes(T.xbBackToEdit), sent:acts.join().endsWith(`ps5source:${plat === 'xbox' ? 'xbox' : 'editor'},ps5plan`), words:!bad(main())});
      h.click('[data-action="xbPcTarget"]'); await settle(4);
      const other = say(A('#pcc-into .pcc-folder')[1]).includes(T.pccInUse) && say(Q('.pcc-does')) === fill(T.pccPlanNew, {name});
      h.click('#pcc-into [data-action="xbPcTarget"]'); await settle(4);
      need('another folder', {other, again:say(A('#pcc-into .pcc-folder')[0]).includes(T.pccInUse)});
      stop.on = 'pc_running';
      h.click('[data-action="xbPcPut"]'); await settle(4);
      const errPage = main().includes(T.errors.pc_running) && Q('[data-action="recover"]')?.attrs['data-recovery'] === 'xbPcToPut';
      h.click('[data-action="recover"]'); await settle(6);
      need('refused', {errPage, back:say(Q('#screen-title')) === T.pccBarToPc, says:say(Q('.pcc-lasterr')).includes(T.errors.pc_running), again:!!Q('[data-action="xbPcPut"]') && !Q('[data-action="xbPcPut"]').disabled});
      h.click('[data-action="xbPcPut"]'); await settle(10);
      const row = A('#pcc-done .pcc-done-row');
      need('saved', {sent:acts.at(-1) === 'ps5put', noAsk:!asked.length, title:say(Q('#screen-title')) === T.pccDoneTitle, desc:main().includes(T.pccDoneDesc), one:row.length === 1 && say(row[0]).includes(name), line:say(Q('.xb-done')).includes(T.pccDoneLine), why:say(Q('.pcc-loadnote')) === T.pccPsvLoadWhy,
        put:!!Q(`[data-action="xbPcPutBack"][data-slot="${slot}"]`), lead:cls(Q('[data-action="xbPcBackEdit"]')).includes('primary'), noList:!Q('[data-action="xbPcSaves"]'), toast:toast().includes(T.pccDoneTitle), noErr:!Q('.pcc-lasterr'), words:!bad(main())});
      h.click('[data-action="xbPcPutBack"]'); await settle(6);
      need('put back', {asked:asked.length === 1 && asked[0] === fill(had ? T.pccPutBackAsk : T.pccEmptyAsk, {name}), shown:say(A('#pcc-done .pcc-done-row')[0]).includes(had ? T.pccIsBack : T.pccIsEmpty), sent:acts.at(-1) === 'putback', title:say(Q('#screen-title')) === T.pccDoneTitle});
      h.click('[data-action="xbPcBackEdit"]'); await settle(4);
      need('back', {edit:!!Q('[data-action="patch"]') && !!Q('[data-action="xbPcBarToPc"]'), lit:lit(h) === consoleOn, noList:!Q('.pcc-page')});
      // the last step (a change prepared): beside Send to PS5 or Send to Xbox
      if (plat === 'ps5') { h.scenario('upload'); await settle(2);
        need('last step', {upload:!!Q('[data-action="upload"]'), or:say(Q('#pcc-or')).startsWith(T.pccOr) && say(Q('#pcc-or [data-action="xbPcBarToPc"]')) === T.pccBarToPc}); }
    }
    check(!off.length, 'Save to PC in every language, for a PS5 and an Xbox save: the button at the end of editing and on the last step, its page (the save, the folder saved in last and another one, what it replaces, close the game, the copy first), '
      + 'one press and no more question, a refusal back to that page with its words, Saved with where to load it and Put back, back to the editor with the save still open: ' + off.join(' '), off); }

  // ---- 4b2. Save to PC into any folder (2026-12-28; a player whose own backup folder was refused: "save it to any folder we choose, and then we can transfer it across
  // ourselves"), in every language: Choose folder takes any folder; the save goes into a new folder there; where it is, the three steps to the game, that it is a backup;
  // no PC game on this PC at all; a refusal; the game's own folder chosen is still used as such; an open PC save, too
  { const off = [], MINE = 'D:\\My backups', GAME = 'D:\\Games\\VODKA\\data';
    for (const l of LANGS) for (const none of l === 'en' || l === 'ru' ? [false, true] : [false]) {
      const h = ph('&xbox=1', new Map([['axo.platform', 'ps5']])), Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), T = UIC[l], real = h.sandbox.SaveDemoPc, acts = [], stop = {on:''}, pick = {is:MINE};
      const main = () => say(Q('.main-card')), need = (name, parts) => { const miss = Object.entries(parts).filter(([, ok]) => !ok).map(([k]) => k); if (miss.length) off.push(`${l}:${none ? 'no game' : 'game'}:${name}(${miss.join(',')})`); };
      h.sandbox.SaveDemoPc = {...real, pick:() => pick.is, copy:() => none ? {...real.copy(), folders:[], targets:[], chosen:null, game:false, saves:[], legacy:[]} : real.copy(),
        act:(s, b) => { acts.push([b.action, b.source, (b.slots || []).join('+'), b.dest || b.folder].filter(Boolean).join('|')); if (b.action === 'pcfiles' && stop.on) { const code = stop.on; stop.on = '';
          return {...JSON.parse(JSON.stringify(s)), job:{id:99100, kind:'pccopy-pcfiles', status:'error', stage:'pc_writing', error:{code, detail:'[demo]'}, log:[]}}; } return real.act(none ? {...s, pcCopy:{...(s.pcCopy || {}), folders:[], targets:[], chosen:null, game:false, saves:[]}} : s, b); }};
      h.language(l); h.scenario('edit'); await settle(2);
      h.click('[data-action="xbPcBarToPc"]'); await settle(10);
      const slot = h.sandbox.PcCopyFlow.state().slot, name = slot === 'SARC0015' ? T.xbAuto : fill(T.xbManual, {n:Number(slot.slice(4)) + 1});
      need('page', {title:say(Q('#screen-title')) === T.pccBarToPc, hint:say(Q('.pcc-anyhint')) === T.pccAnyHint, place:none ? say(Q('.pcc-none')) === T.pccPsvNoPlace && cls(Q('[data-action="xbPcPutPick"]')).includes('primary') && !Q('[data-action="xbPcPut"]') : A('#pcc-into .pcc-folder').length === 2 && !!Q('[data-action="xbPcPut"]')});
      h.click('[data-action="xbPcPutPick"]'); await settle(6);
      need('any folder', {row:say(Q('#pcc-any')).includes(MINE) && say(Q('#pcc-any')).includes(T.pccAnyRow) && main().includes(T.pccAnyNote) && !main().includes(T.pccPutD) && say(Q('#pcc-any')).includes(T.pccInUse), go:!!Q('[data-action="xbPcPutAny"]') && !Q('[data-action="xbPcPutAny"]').disabled && !Q('[data-action="xbPcPut"]'),
        noClose:!Q('.pcc-close') && !Q('.pcc-does') && !Q('.pcc-backup'), others:none || (A('#pcc-into [data-action="xbPcTarget"]').length === 2), noErr:!Q('.pcc-lasterr') && !acts.some(x => x.startsWith('choose')), words:!bad(main())});
      stop.on = 'pc_folder_failed'; h.click('[data-action="xbPcPutAny"]'); await settle(4);
      const errPage = main().includes(T.errors.pc_folder_failed) && Q('[data-action="recover"]')?.attrs['data-recovery'] === 'xbPcToPut'; h.click('[data-action="recover"]'); await settle(6);
      need('refused', {errPage, back:say(Q('#screen-title')) === T.pccBarToPc, says:say(Q('.pcc-lasterr')).includes(T.errors.pc_folder_failed), kept:say(Q('#pcc-any')).includes(MINE)});
      h.click('[data-action="xbPcPutAny"]'); await settle(10);
      const at = say(Q('#pcc-any-at')), steps = A('#pcc-how li').map(say);
      need('done', {sent:acts.at(-1) === `pcfiles|ps5|${slot}|${MINE}`, title:say(Q('#screen-title')) === T.pccAnyDoneT, desc:main().includes(T.pccAnyDoneD), at:at.startsWith(MINE + '\\GTA VI PC save '), steps:steps.length === 3 && steps[0].includes(T.pccAnyClose) && steps[1].includes('7952987A') && steps[2].includes(name),
        vodka:say(Q('.pcc-vodka')).includes('%APPDATA%\\app.skuza.vodka\\data'), backup:say(Q('.pcc-anybackup')).includes(T.msName) && say(Q('.pcc-anybackup')).includes(T.pccMine), open:Q('[data-action="xbPcFolder"]')?.attrs['data-which'] === 'pcfiles', words:!bad(main())});
      h.click('[data-action="xbPcFolder"]'); await settle(2); const opened = acts.at(-1) === 'folder';
      h.click('[data-action="xbPcBackEdit"]'); await settle(4);
      need('back', {opened, edit:!!Q('[data-action="patch"]') && !!Q('[data-action="xbPcBarToPc"]'), noPage:!Q('.pcc-page')});
      // the next time that folder is still the place; the game's own folder is one press away, or chosen in the window
      h.click('[data-action="xbPcBarToPc"]'); await settle(10); const still = say(Q('#pcc-any')).includes(MINE);
      if (!none) { h.click('#pcc-into [data-action="xbPcTarget"]'); await settle(4); need('the game again', {still, row:!Q('#pcc-any') && !!Q('[data-action="xbPcPut"]') && !Q('[data-action="xbPcPut"]').disabled && !!Q('.pcc-close')}); }
      pick.is = GAME; h.click('[data-action="xbPcPutPick"]'); await settle(8);
      need('the folder of a game', {chosen:acts.includes('choose|' + GAME), noAny:!Q('#pcc-any')});
      pick.is = ''; h.click('[data-action="xbPcPutPick"]'); await settle(4); need('window shut', {same:!Q('#pcc-any') && say(Q('#screen-title')) === T.pccBarToPc});
      // a PC save that is open, with its change: from its Save page
      if (l === 'en' && !none) { h.click('[data-action="xbPcBackEdit"]'); await settle(3); h.click('#nav-mysaves'); await settle(2); h.click('#ms-openpc'); await settle(4);
        if (!A('.pcc-saves input').some(x => x.checked)) { const b = Q('#xb-pc-slot-0') || Q('.pcc-saves input'); b.checked = true; h.dispatch('change', b); await settle(2); }
        h.click('[data-action="xbPcOpen"]'); await settle(8); pick.is = MINE;
        h.scenario('upload'); await settle(2);          // the demo's prepared change, the PC save still open
        const b = Q('[data-action="xbPcAnyOpen"]'); need('an open PC save', {button:!!b && say(b) === T.pccAnyBtn, page:say(Q('#screen-title')) === T.pccSaveTitle});
        if (b) { h.click('[data-action="xbPcAnyOpen"]'); await settle(10); need('an open PC save, done', {sent:acts.at(-1) === `pcfiles|open|${MINE}`, title:say(Q('#screen-title')) === T.pccAnyDoneT, back:!!Q('[data-action="xbPcEdit"]')}); } }
    }
    check(!off.length, 'Save to PC into any folder, in every language: any folder is taken (none refused), a new folder in it, where it is, the three steps to the game and that it is a backup; with no PC game here; a refusal back to its page; the folder of a game still used as such; an open PC save too: ' + off.join(' '), off); }

  // ---- 4c. a PC save back to the PC, or to a PS5, in every language: its bar (Save to PC once something is changed, Send to PS5 with one ask, its
  // PS5 form in Save Swap, PS5 lit again); with no PS5 download here: as files (whose account files, the folder window, where they are)
  { const off = [];
    for (const l of LANGS) {
      const storage = new Map([['axo.platform', 'ps5']]), h = ph('&xbox=1', storage), Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), T = UIC[l], asked = [];
      const step = () => say(Q('.steps .step.active .step-name')), main = () => say(Q('.main-card')), toast = () => say(A('.toast').at(-1));
      const need = (name, parts) => { const miss = Object.entries(parts).filter(([, ok]) => !ok).map(([k]) => k); if (miss.length) off.push(`${l}:${name}(${miss.join(',')})`); };
      const real = h.sandbox.SaveDemoPc, acts = []; h.sandbox.SaveDemoPc = {...real, act:(s, b) => { acts.push(b.action + (b.action === 'ps5files' ? ':' + b.source + ':' + b.template : '')); return real.act(s, b); }};
      h.sandbox.confirm = text => { asked.push(text); return true; };
      h.language(l); h.scenario('edit'); await settle(2); await toList(h);
      h.click('[data-action="xbPcOpen"]'); await settle();
      const save = Q('[data-action="xbPcBarSave"]'), toPs5 = Q('[data-action="xbPcBarToPsv"]');
      need('pc bar', {save:!!save && say(save) === T.pccBarToPc && save.disabled, toPs5:!!toPs5 && say(toPs5) === T.pccBarToPsv && !toPs5.disabled, noToPc:!Q('[data-action="xbPcBarToPc"]'), lit:lit(h) === 'true'});
      h.click('[data-action="xbPcBarToPsv"]'); await settle(10);
      need('send to ps5', {asked:asked.length === 1 && asked[0] === fill(T.pccSwapAsk, {name:fill(T.xbManual, {n:3})}), sent:acts.slice(-2).join() === 'ps5swapplan,ps5swap',
        ps5:storage.get('axo.platform') === 'ps5' && lit(h) === 'false,PS5', toast:toast().includes(T.pccSwapDone), swap:!!Q('#swap-box')});
      // no PS5 download on this PC: as files
      await toList(h); h.click('[data-action="xbPcOpen"]'); await settle();
      h.sandbox.SaveDemoPc = {...h.sandbox.SaveDemoPc, act:(s, b) => { acts.push(b.action + (b.action === 'ps5files' ? ':' + b.source + ':' + b.template : '')); const out = real.act(s, b); if (b.action === 'ps5swapplan') out.pcCopy.swapPlan.ps5 = false; return out; }};
      h.click('[data-action="xbPcBarToPsv"]'); await settle(6);
      need('files', {title:say(Q('#screen-title')) === T.pccFilesTitle, trial:!!Q('.pcc-files .trial-chip'), which:say(Q('.pcc-files-which')).includes(fill(T.xbManual, {n:3})), acc:main().includes(T.pccFilesAcc), step:step() === T.steps[3],
        editor:cls(Q('[data-action="xbPcTpl"][data-tpl="editor"]')).includes('primary'), pick:say(Q('[data-action="xbPcTpl"][data-tpl="pick"]')) === T.pccFilesAccPick,
        none:say(Q('[data-action="xbPcTpl"][data-tpl="none"]')) === T.pccFilesAccNone, why:say(Q('.pcc-hint')) === T.pccFilesWhy, go:!!Q('[data-action="xbPcFilesGo"]'), coach:say(Q('.coach')).includes(T.pccCoachFiles), words:!bad(main())});
      h.click('[data-action="xbPcFilesGo"]'); await settle();
      need('files done', {sent:acts.at(-1) === 'ps5files:open:editor', title:say(Q('#screen-title')) === T.pccFilesTitle, done:say(Q('.xb-done')).includes(T.pccFilesDoneT) && !!Q('.xb-done .trial-chip'),
        at:say(Q('#pcc-files-at')).includes('GTA VI for PS5'), dec:say(Q('.pcc-files-dec')) === T.pccFilesDec, imp:say(Q('.pcc-files-imp')) === fill(T.pccFilesImp, {folder:'PPSA01547'}),
        open:!!Q('[data-action="xbPcFolder"][data-which="files"]'), swap:say(Q('[data-action="xbPcFilesSwap"]')) === T.pccFilesSwap, coach:say(Q('.coach')).includes(T.pccCoachFilesDone), words:!bad(main())});
      h.click('[data-action="xbPcFilesSwap"]'); await settle();
      need('swap', {asked:asked.at(-1) === T.pccFilesSwapAsk, toast:toast().includes(T.pccFilesSwapDone)});
      // the Save page of an open PC save has it too, without the user's own account files this time
      h.click('[data-action="xbPcToSave"]'); await settle(1); h.scenario('upload'); await settle(2);
      h.click('[data-action="xbPcFiles"]'); await settle(2);
      h.click('[data-action="xbPcTpl"][data-tpl="none"]'); await settle(1);
      h.click('[data-action="xbPcFilesGo"]'); await settle();
      need('files none', {sent:acts.at(-1) === 'ps5files:open:none', noImp:say(Q('.pcc-files-imp')) === T.pccFilesNoImp, back:!!Q('[data-action="xbPcToSave"]')});
    }
    check(!off.length, 'Open a PC save, on to the PC or to a PS5, in every language: its bar, Send to PS5 through Save Swap with one ask, or as files when no PS5 download is here (whose account files, the folder window), the files made, the import form or why there is none: ' + off.join(' '), off); }

  // ---- 5. the PC saves are given back when a console is chosen (Xbox here); Undo my changes
  { const storage = new Map([['axo.platform', 'xbox']]), h = ph('&xbox=1', storage), Q = s => h.root.querySelector(s), st = () => h.sandbox.PcCopyFlow, sent = [];
    const P = () => h.sandbox.SaveDemoPc, real = P();
    h.sandbox.SaveDemoPc = {...real, act:(s, b) => { sent.push(b.action); return real.act(s, b); }};
    h.scenario('connect'); await settle(2); await toList(h); h.click('[data-action="xbPcOpen"]'); await settle();
    const opened = !!Q('.pcc-editline');
    h.scenario('upload'); await settle(2);
    const was = !!Q('[data-action="xbPcSave"]');
    h.click('[data-action="xbPcUndo"]'); await settle(2);
    const undone = was && !!Q('.pcc-editline') && !Q('[data-action="xbPcSave"]') && !!Q('[data-action="patch"]');
    const none = lit(h) === 'true'; h.click('#xb-plat-xbox'); await settle(2);
    const cloud = storage.get('axo.xbox.where') === 'cloud' && say(Q('#screen-title')) === EN.xbConnectTitle && sent.at(-1) === 'leave' && !Q('.pcc-editline') && lit(h) === 'false,Xbox';
    check(opened && undone && none && cloud && st().state().where === 'cloud',
      'Open a PC save: Undo my changes drops the edits waiting in the editor and shows it again; Xbox chosen in the left menu gives the PC saves back (leave) and shows the Xbox Connect page', {opened, undone, none, cloud, sent}); }

  // ---- 6. a refusal says why and leads on: a save that changed or does not read -> the saves, looked at anew; the wrong folder -> Your PC
  // copy; the game still open (or Windows refused) -> Back to the Save page, or to Saved after a Put back; anything else -> back to the editor
  { const h = ph(), Q = s => h.root.querySelector(s), real = h.sandbox.SaveDemoPc, out = {};
    const fail = (code, stage = 'pc_opening', info) => { h.sandbox.SaveDemoPc = {...real, act:(s, b) => ['open', 'write', 'putback'].includes(b.action) ? {...JSON.parse(JSON.stringify(s)), job:{id:9000 + Object.keys(out).length, kind:'pccopy-' + b.action, status:'error', stage, error:{code, detail:'[demo]', ...(info ? {info} : {})}, log:[]}} : real.act(s, b)}; };
    const refused = async (code, button, stage, info) => { fail(code, stage, info); h.click(button); await settle(2); const r = Q('[data-action="recover"]'), text = say(Q('.main-card'));
      h.sandbox.SaveDemoPc = real; if (r) h.click('[data-action="recover"]'); await settle(2); return {text:text.includes(EN.errors[code]), to:r?.attrs['data-recovery'], label:say(r), gone:!Q('[data-action="recover"]'), title:say(Q('#screen-title'))}; };
    h.scenario('connect'); await settle(2); await toList(h);
    const a = await refused('pc_changed', '[data-action="xbPcOpen"]');
    out.changed = a.text && a.to === 'xbPcSaves' && a.label === EN.pccToSaves && a.gone && a.title === EN.pccSavesTitle;
    const b = await refused('pc_unreadable', '[data-action="xbPcOpen"]');
    out.unreadable = b.text && b.to === 'xbPcSaves' && b.gone && b.title === EN.pccSavesTitle;
    h.click('[data-action="xbPcOpen"]'); await settle(); h.scenario('upload'); await settle(2);
    const c = await refused('pc_running', '[data-action="xbPcSave"]', 'pc_writing');
    out.running = c.text && c.to === 'xbPcToSave' && c.label === EN.xbBack && c.gone && c.title === EN.pccSaveTitle && !!Q('[data-action="xbPcSave"]') && !Q('[data-action="xbPcSave"]').disabled;
    const d = await refused('pc_disk_full', '[data-action="xbPcSave"]', 'pc_writing');
    out.disk = d.text && d.to === 'xbPcToSave' && d.title === EN.pccSaveTitle && !Q('.pcc-lasterr-at') && say(Q('.pcc-lasterr')) === EN.errors.pc_disk_full;
    const LOCKED = 'C:\\Users\\Demo\\AppData\\Roaming\\app.skuza.vodka\\data\\7952987A\\saves', NEW = LOCKED + '\\SARC0002~f3a9b2e1a0576930\\v13';
    const w = await refused('pc_write_locked', '[data-action="xbPcSave"]', 'pc_writing', {path:LOCKED, programFiles:false});
    out.path = w.text && w.to === 'xbPcToSave' && w.title === EN.pccSaveTitle && say(Q('.pcc-lasterr')).includes(EN.errors.pc_write_locked) && say(Q('.pcc-lasterr-at')) === EN.pccWhere + ' ' + LOCKED;
    const nr = await refused('pc_not_removed', '[data-action="xbPcSave"]', 'pc_checking', {folder:NEW, path:LOCKED});
    out.byHand = nr.text && nr.to === 'xbPcToSave' && nr.title === EN.pccSaveTitle && say(Q('.pcc-lasterr-at')) === EN.pccHandDelete + ' ' + NEW;
    const e = await refused('pc_copy_only', '[data-action="xbPcSave"]', 'pc_writing');
    out.copy = e.text && e.to === 'xbPcFolders' && e.label === EN.pccToFolder && e.title === EN.pccFolderTitle;
    h.click('.steps [data-step="3"]'); await settle(2);
    const f = await refused('pc_no_change', '[data-action="xbPcSave"]', 'pc_writing');
    out.nothing = f.text && f.to === 'dismiss' && f.label === EN.xbBack && !!Q('.pcc-editline');
    h.click('[data-action="toUpload"]'); await settle(2); h.click('[data-action="xbPcSave"]'); await settle();
    const saved = say(Q('#screen-title')) === EN.pccDoneTitle && !Q('.pcc-lasterr');     // a Save that went well: the refusal before it is gone
    const g = await refused('pc_running', '[data-action="xbPcPutBack"]', 'pc_putting_back');
    out.putBack = saved && g.text && g.to === 'xbPcToSave' && g.title === EN.pccDoneTitle && !!Q('[data-action="xbPcPutBack"]');
    check(Object.values(out).every(Boolean), 'PC copy: a refusal in its own words; a save that changed or does not read: See my saves (looked at anew); the game still open, the disk full, a file in use or a version left to delete: Back to the Save page (to Saved after a Put back), which says it again with the folder (written to, or to delete by hand); a copy, not the game\'s folder: Choose the folder; nothing changed: back to the editor', out); }

  // ---- 7. what the page shows of the engine's other answers: a copy (read only, Save off with why), the game open (Save off, Look again),
  // can't tell, nothing found, a folder with no story save, damaged folders, one folder of saves at a time
  { const h = ph(), Q = s => h.root.querySelector(s), A = s => h.root.querySelectorAll(s), X = h.sandbox.PcCopyFlow, base = h.sandbox.SaveDemoPc.copy();
    h.scenario('connect'); await settle(2); await toList(h); h.click('[data-action="xbPcFolders"]'); await settle(2);
    // the engine answers Look again with this PC copy (the demo's, changed)
    const set = async pc => { const next = {...JSON.parse(JSON.stringify(h.sandbox.SaveDemo.create('connect').state)), xboxCloud:h.sandbox.SaveDemoXbox.cloud(), pcCopy:{...base, ...pc}};
      h.sandbox.SaveDemoPc = {...h.sandbox.SaveDemoPc, act:() => next}; h.click('[data-action="xbPcScan"]'); await settle(2); };
    await set({folders:[], chosen:null, saves:[], running:null});
    const none = say(Q('#screen-title')) === EN.pccFolderTitle && say(Q('.pcc-none')) === EN.pccNone && cls(Q('[data-action="xbPcPick"]')).includes('primary') && !Q('.pcc-game') && say(Q('.coach')).includes(EN.pccCoachFindT) && !Q('[data-action="xbPcSaves"]');
    const copy = {folders:[{path:'C:\\Users\\Demo\\Desktop\\GTA VI saves', runners:[], how:'picked', game:false}], chosen:'C:\\Users\\Demo\\Desktop\\GTA VI saves', game:false, writable:false, why:'pc_copy_only',
      saves:base.saves.map(r => ({...r, provider:''})), running:null};
    await set(copy);
    const copied = say(Q('.pcc-folder.on')).includes(EN.pccCopyNote) && say(Q('.pcc-folder.on')).includes(EN.pccHowPicked) && say(Q('.pcc-game')) === EN.pccRunningUnknown && !!Q('[data-action="xbPcForget"]');
    h.click('[data-action="xbPcSaves"]'); await settle(2);
    const copySaves = say(Q('.pcc-copy')) === EN.pccCopyNote && A('#pcc-saves .pcc-save').length === 3;
    await set({saves:[], legacy:[], damaged:['SARC0003', 'SARC0009']});
    const empty = say(Q('.pcc-nosaves')) === EN.pccNoSaves && say(Q('.pcc-damaged')).includes(EN.pccDamaged) && say(Q('.pcc-damaged')).includes('Manual save 4, Manual save 10') && Q('[data-action="xbPcOpen"]').disabled && !Q('#pcc-tick-why');
    const two = base.saves.map(r => ({...r})).concat([{...base.saves[0], provider:'0009000000000002/00000000-0000-0000-0000-00007952987a', title:'Other player'}]);
    await set({saves:two, legacy:[]});
    const other = A('#pcc-saves input').find(x => x.attrs['data-prov'].startsWith('0009000000000002')); other.checked = true; h.dispatch('change', other); await settle(1);
    const mine = A('#pcc-saves input').find(x => x.attrs['data-slot'] === 'SARC0015' && !x.attrs['data-prov'].startsWith('0009000000000002'));
    const alone = !mine.checked && A('#pcc-saves input').filter(x => x.checked).length === 1 && new Set(A('#pcc-saves input').map(x => x.attrs.id)).size === 4;
    const other2 = {path:'D:\\Games\\VODKA\\data', runners:['vodka'], how:'picked', game:true};   // another folder (its own ticks), where the Autosave is the only save that opens: it is ticked at first
    await set({folders:[other2, ...base.folders], chosen:other2.path, saves:[{...base.saves[2], newerTorn:false}, {...base.saves[1]}]});
    const auto = A('#pcc-saves input').filter(x => x.checked).map(x => x.attrs['data-slot']).join() === 'SARC0015';
    await set({...base, writable:false, why:'pc_zip_only'});
    h.click('[data-action="xbPcFolders"]'); await settle(2);
    const zip0 = say(Q('.pcc-cant')) === EN.errors.pc_zip_only && !!Q('[data-action="xbPcSaves"]');
    h.click('[data-action="xbPcSaves"]'); await settle(2);
    const zip1 = say(Q('.pcc-cant')) === EN.errors.pc_zip_only && !Q('.pcc-copy') && A('#pcc-saves .pcc-save').length === 3;
    const OLD = 'D:\\Old games\\VODKA\\data';
    await set({folders:base.folders, chosen:OLD, game:false, writable:false, why:'pc_no_folder', saves:[], legacy:[]});
    const lost = say(Q('#screen-title')) === EN.pccFolderTitle && say(Q('.pcc-folder.on')).includes(OLD) && say(Q('.pcc-folder.on')).includes(EN.pccHowPicked) && !say(Q('.pcc-folder.on')).includes(EN.pccCopyNote)
      && say(Q('.pcc-cant')) === EN.errors.pc_no_folder && cls(Q('[data-action="xbPcPick"]')).includes('primary') && !!Q('[data-action="xbPcForget"]') && !Q('[data-action="xbPcSaves"]') && !Q('.pcc-game')
      && say(Q('.coach')).includes(EN.pccCoachFindT) && say(Q('.steps .step.active .step-name')) === EN.steps[0] && !X.canGo({pcCopy:{...base, chosen:OLD, game:false, writable:false, why:'pc_no_folder'}}, 1);
    check(zip0 && zip1 && lost, 'PC copy: Your PC copy and Your saves say why Save can\'t write into a PC copy that takes saves only through its Import; a picked folder that is gone stays chosen, says it was not found and leads to Choose folder or Forget', {zip0, zip1, lost});
    check(none && copied && copySaves && empty && alone && auto, 'PC copy: nothing found says so and offers Choose folder; a picked copy says it is read only and can be forgotten, the game "can\'t tell" says close it; an empty folder and damaged folders say so; the ticks keep to one folder of saves; the Autosave is ticked first only when no manual save opens', {none, copied, copySaves, empty, alone, auto});
    // the Save page where it can't write, or with the game open; and with nothing changed
    const st = mods => ({...JSON.parse(JSON.stringify(h.sandbox.SaveDemo.create('upload').state)), xboxCloud:h.sandbox.SaveDemoXbox.cloud(), ...mods});
    const savePage = s => { const box = {t:k => EN[k], tv:(k, v) => fill(EN[k], v), esc:x => String(x), icon:() => '', button:(label, a, c, dis, x = '') => `<button data-action="${a}" class="${c}" ${dis ? 'disabled' : ''} ${x}>${label}</button>`,
      heading:t => `<h1>${t}</h1>`, logs:() => '', state:() => s, blocked:() => false, running:() => false, pending:() => false, when:() => '', mock:true, phone:false};
      return X.send(box); };
    const readOnly = savePage(st({pcCopy:{...base, open:{provider:'', slots:['SARC0002'], changed:['SARC0002']}, writable:false, why:'pc_copy_only'}}));
    const running = savePage(st({pcCopy:{...base, open:{provider:'', slots:['SARC0002'], changed:['SARC0002']}, running:true}}));
    const nothing = savePage(st({slots:[], pcCopy:{...base, open:{provider:'', slots:['SARC0002'], changed:[]}}}));
    const saveOff = html => /data-action="xbPcSave" class="primary" disabled/.test(html);
    const zip = savePage(st({pcCopy:{...base, open:{provider:'', slots:['SARC0002'], changed:['SARC0002'], root:'E:\\VIctory\\data'}, writable:false, why:'pc_zip_only'}}));
    check(saveOff(zip) && zip.includes(EN.errors.pc_zip_only) && zip.includes('E:\\VIctory\\data') && !zip.includes(base.chosen),
      'PC copy: a PC copy that takes saves only through its own Import: Save is off with why; the Save page names the folder the open saves came from (open.root)');
    check(saveOff(readOnly) && readOnly.includes(EN.errors.pc_copy_only) && saveOff(running) && running.includes(EN.pccRunning) && running.includes('data-action="xbPcScan"') && saveOff(nothing) && nothing.includes(EN.pccNothing),
      'PC copy: Save to my PC copy is off with the reason where it can\'t write (a copy: the engine\'s words), while the game is open (with Look again) and with nothing changed'); }

  // ---- 7b. no leave while a task runs (the engine answers busy then): a console chosen gives nothing back yet
  { const X = ph().sandbox.PcCopyFlow, sent = [], st = {pcCopy:{supported:true, chosen:'C:\\x', open:{provider:'', slots:['SARC0002'], changed:[]}}, xboxCloud:{supported:true, open:false}, job:{id:1, kind:'patch', status:'running'}};
    const host = running => ({state:()=>st, running:()=>running, pending:()=>false, mock:false, phone:false, side:false, perform:(a, b)=>{ sent.push(a + ':' + (b?.action || '')); return Promise.resolve(); },
      request:(a, b)=>{ sent.push('request ' + a + ':' + (b?.action || '')); return Promise.resolve(); }, leaveViews:()=>{}, render:()=>{}, t:k=>EN[k], tv:k=>EN[k], toast:()=>{}});
    X.away(host(true)); X.toCloud(host(true)); const busy = !sent.length && X.where() === 'cloud';
    X.away(host(false)); const after = sent.join() === 'pccopy:leave';
    check(busy && after, 'Open a PC save: while a task runs no leave is sent (PS5 or Xbox chosen): the engine would answer busy; once it ended, PS5 chosen gives the PC saves back', sent); }

  // ---- 8. the real transport (a stand-in of engine/pccopy.py's answers): what is sent for each button; Astra XO's left part sends nothing;
  // Save to PC from a PS5 save; a page on a console gives the PC saves back once; the next start is on the console again
  { const XD = ph().sandbox.SaveDemoXbox, PD = ph().sandbox.SaveDemoPc, base = () => ph().sandbox.SaveDemo.create('connect').state;
    const engine = E => { const posts = [];
      const serve = (h, who) => { h.sandbox.fetch = async (url, o = {}) => {
        if ((o.method || 'GET') === 'GET') return {ok:true, status:200, json:async()=>JSON.parse(JSON.stringify(url === '/api/state' ? E : h.sandbox.SaveDemo.create('edit').state))};
        const body = JSON.parse(o.body || '{}'); if (!/mysaves/.test(url)) posts.push(`${who}:${url}:${body.action || ''}` + (url === '/api/pccopy' && body.action === 'open' ? `:${body.provider}:${(body.slots || []).join('+')}:${body.fetchKeys}` : '')
          + (url === '/api/pccopy' && ['write', 'putback'].includes(body.action) ? `:${body.slot || ''}:${body.confirmed}` : '') + (url === '/api/pccopy' && ['choose', 'folder'].includes(body.action) ? `:${body.folder || body.which}` : '')
          + (url === '/api/pccopy' && body.action === 'ps5source' ? `:${body.from}` : '') + (url === '/api/pccopy' && body.action === 'ps5plan' ? `:${body.folder}:${(body.slots || []).join('+')}` : '') + (url === '/api/pccopy' && body.action === 'ps5put' ? `:${body.confirmed}:${body.fetchKeys}` : ''));
        if (url === '/api/pick_folder') return {ok:true, status:200, json:async()=>({path:'D:\\Games\\VODKA\\data'})};
        if (url === '/api/xbox') { E = XD.act(E, body); return {ok:true, status:200, json:async()=>({job:E.job.id})}; }
        if (url === '/api/restore') { E = PD.undo(E); return {ok:true, status:200, json:async()=>({job:E.job.id})}; }
        if (url !== '/api/pccopy') return {ok:false, status:409, json:async()=>({error:'bad_request'})};
        E = PD.act(E, body);
        const answer = ['open', 'write', 'putback', 'ps5source', 'ps5put'].includes(body.action) ? {job:E.job.id} : body.action === 'folder' ? {opened:true} : E.pcCopy;
        return {ok:true, status:200, json:async()=>JSON.parse(JSON.stringify(answer))}; }; return h; };
      return {serve, posts, get E() { return E; }, set E(v) { E = v; }}; };
    const pollOnce = async h => { const due = h.timeouts.filter(x => x.fn.name === 'poll'); for (const x of due) h.timeouts.splice(h.timeouts.indexOf(x), 1); for (const x of due) await x.fn(); await settle(); };
    { const storage = new Map([['gta6-save-editor.language', 'en'], ['axo.platform', 'xbox']]), eng = engine({...base(), xboxCloud:XD.cloud(), pcCopy:PD.copy()});
      const side = eng.serve(createHarness(false, storage, false, '&part=side', false, [], FILES), 'side'), main = eng.serve(createHarness(false, storage, false, '', false, [], FILES), 'main'), asked = [];
      main.sandbox.confirm = t => { asked.push(t); return true; };
      const M = s => main.root.querySelector(s), S2 = s => side.root.querySelector(s);
      await settle(); await pollOnce(side); await pollOnce(main);
      await toList(main); await settle(8); main.click('[data-action="xbPcFolders"]'); await settle(4);
      main.click('[data-action="xbPcPick"]'); await settle(10);
      const chose = eng.E.pcCopy.chosen === 'D:\\Games\\VODKA\\data';
      main.click('[data-action="xbPcForget"]'); await settle(10);
      main.click('[data-action="xbPcSaves"]'); await settle(4);
      main.click('[data-action="xbPcScan"]'); await settle(6);
      main.click('[data-action="xbPcFolder"][data-which="saves"]'); await settle(6);
      main.click('[data-action="xbPcOpen"]'); await settle(10);
      const opened = !!M('.pcc-editline') && !!eng.E.pcCopy.open;
      for (let i = 0; i < 3; i++) { await pollOnce(side); await pollOnce(main); }
      const kept = !!eng.E.pcCopy.open && !!M('.pcc-editline') && say(S2('.steps .step.active .step-name')) === EN.steps[2] && !!S2('.pcc-card');
      const E2 = JSON.parse(JSON.stringify(eng.E)); E2.slots[0].modified = true; E2.slots[0].changes = [{kind:'money'}]; E2.readyToUpload = true; eng.E = E2;
      await pollOnce(main);
      main.click('[data-action="xbPcSave"]'); await settle(10);
      const saved = say(M('#screen-title')) === EN.pccDoneTitle && asked[0] === EN.pccSaveAsk;
      main.click('[data-action="xbPcPutBack"]'); await settle(10);
      main.click('[data-action="xbPcFolder"][data-which="backups"]'); await settle(6);
      main.click('[data-action="xbPcSaves"]'); await settle(4);
      main.click('[data-action="xbPcOpen"]'); await settle(10);
      main.click('#xb-plat-ps5'); await settle(10);
      // (2026-12-27: the page looks for the folders anew when it opens: the first scan)
      const want = ['main:/api/pccopy:scan', 'main:/api/pick_folder:', 'main:/api/pccopy:choose:D:\\Games\\VODKA\\data', 'main:/api/pccopy:forget', 'main:/api/pccopy:scan', 'main:/api/pccopy:folder:saves',
        'main:/api/pccopy:open:0009000000000001/00000000-0000-0000-0000-00007952987a:SARC0002:true', 'main:/api/pccopy:write::true', 'main:/api/pccopy:putback:SARC0002:true', 'main:/api/pccopy:folder:backups',
        'main:/api/pccopy:open:0009000000000001/00000000-0000-0000-0000-00007952987a:SARC0002:true', 'main:/api/pccopy:leave'];
      check(chose && opened && kept && saved && JSON.stringify(eng.posts) === JSON.stringify(want) && !eng.E.pcCopy.open && storage.get('axo.platform') === 'ps5',
        'Open a PC save (real transport): Choose folder asks the PC\'s folder window, then choose; Forget, Look again, Open folder (saves, backups), Open in the editor {provider, slots, fetchKeys}, Save {confirmed}, Put back {slot, confirmed}, PS5 chosen: leave; Astra XO\'s left part sends nothing and shows Edit save: '
          + JSON.stringify({chose, opened, kept, saved, posts:eng.posts})); }
    // Save to PC with a PS5 save: read, planned for the folder saved in last, put in with the one press; Astra XO's left part sends nothing
    { const storage = new Map([['gta6-save-editor.language', 'en'], ['axo.platform', 'ps5']]), eng = engine({...ph().sandbox.SaveDemo.create('edit').state, pcCopy:PD.copy()});
      const side = eng.serve(createHarness(false, storage, false, '&part=side', false, [], FILES), 'side'), main = eng.serve(createHarness(false, storage, false, '', false, [], FILES), 'main'), M = s => main.root.querySelector(s), asked = [];
      main.sandbox.confirm = x => { asked.push(x); return true; };
      await settle(); await pollOnce(side); await pollOnce(main);
      main.click('[data-action="xbPcBarToPc"]'); await settle(12); await pollOnce(side); await pollOnce(main); await settle(6);
      const page = say(M('#screen-title')) === EN.pccBarToPc && !M('[data-action="xbPcPut"]').disabled, slot = main.sandbox.PcCopyFlow.state().slot, root = PD.copy().targets[0].path;
      main.click('[data-action="xbPcPut"]'); await settle(12); await pollOnce(side); await pollOnce(main); await settle(6);
      const saved = say(M('#screen-title')) === EN.pccDoneTitle, want = ['main:/api/pccopy:ps5source:editor', `main:/api/pccopy:ps5plan:${root}:${slot}`, 'main:/api/pccopy:ps5put:true:true'];
      check(page && saved && !asked.length && JSON.stringify(eng.posts) === JSON.stringify(want), 'Save to PC (real transport): the PS5 save open is read, planned for the folder saved in last, and goes in with one press, no question; Astra XO\'s left part sends nothing: ' + JSON.stringify({page, saved, asked, posts:eng.posts})); }
    // My saves, "Open a save file" with a save of the PC game (2026-12-27, a user: "it doesn't seem to recognize saves" VODKA made): the PC's list opens
    // on that folder with that save ticked. A PS5 folder, an engine without the look and a save alone go the PS5's way; its answer has the button to the list
    { const run = async place => { const storage = new Map([['gta6-save-editor.language', 'en'], ['axo.platform', 'ps5']]), eng = engine({...base(), xboxCloud:XD.cloud(), pcCopy:PD.copy()}), sent = [];
        const h = eng.serve(createHarness(false, storage, false, '', false, [], FILES), 'page'), was = h.sandbox.fetch, Q = s => h.root.querySelector(s);
        h.sandbox.fetch = async (url, o = {}) => { const body = (o.method || 'GET') === 'GET' ? {} : JSON.parse(o.body || '{}'), ok = v => ({ok:true, status:200, json:async()=>v});
          if (url === '/api/pccopy' && body.action === 'place') { sent.push('look'); return place ? ok(place) : {ok:false, status:409, json:async()=>({error:'bad_request'})}; }
          if (url === '/api/mysaves_file') { sent.push('ps5'); eng.E = {...JSON.parse(JSON.stringify(eng.E)), job:{id:77, kind:'mysaves_file', status:'error', error:{code:place?.alone ? 'pc_save_here' : 'no_story_slot', detail:''}}}; return ok({job:77}); }
          return was(url, o); };
        await settle(); await pollOnce(h); h.click('#nav-mysaves'); await settle(6); h.click('#ms-openfile'); await settle(14); await pollOnce(h); await settle(8);
        const ticks = h.root.querySelectorAll('.pcc-save.on input').map(x => x.attrs['data-slot']).join('+'), title = say(Q('#screen-title'));
        return {h, Q, sent:sent.join(), ticks, title, posts:eng.posts.filter(x => !/scan/.test(x)).join(), lit:lit(h)}; };
      const folder = 'D:\\Games\\VODKA\\data', one = await run({folder, slot:'SARC0015'}), all = await run({folder, slot:''}), gone = await run({folder, slot:'SARC0009'});
      const same = x => x.title === EN.pccSavesTitle && x.sent === 'look' && x.posts === `page:/api/pick_folder:,page:/api/pccopy:choose:${folder}` && x.lit === 'true';
      check(same(one) && one.ticks === 'SARC0015' && same(all) && all.ticks === 'SARC0002' && same(gone) && gone.ticks === 'SARC0002',
        'Open a save file (real transport) with a save VODKA made: the list of the PC saves opens on its folder with exactly that save ticked (a whole folder or a save that is gone: the newest manual save), nothing goes the PS5\'s way: '
          + JSON.stringify([one, all, gone].map(({title, sent, ticks, posts, lit}) => ({title, sent, ticks, posts, lit}))));
      const ps5 = await run({folder:'', slot:''}), old = await run(null), alone = await run({folder:'', slot:'', alone:true});
      const words = say(alone.h.root), btn = alone.Q('[data-action="recover"]'); if (btn) { alone.h.click('[data-action="recover"]'); await settle(10); }
      check(ps5.sent === 'look,ps5' && old.sent === 'look,ps5' && alone.sent === 'look,ps5' && !ps5.posts.includes('choose') && words.includes(EN.errors.pc_save_here) && say(btn) === EN.pccMine && say(alone.Q('#screen-title')) === EN.pccSavesTitle,
        'Open a save file: a PS5 folder goes the PS5\'s way as before, also with an engine that can\'t look; the files of one PC save alone say what they are, and the button leads to the PC saves: '
          + JSON.stringify({ps5:ps5.sent, old:old.sent, alone:alone.sent, btn:say(btn), then:say(alone.Q('#screen-title'))})); }
    { const storage = new Map([['gta6-save-editor.language', 'en'], ['axo.platform', 'ps5'], ['axo.xbox.where', 'pc']]);
      const E = PD.act({...base(), xboxCloud:XD.cloud(), pcCopy:PD.copy()}, {action:'open', provider:'0009000000000001/00000000-0000-0000-0000-00007952987a', slots:['SARC0002']}), eng = engine(E);
      const side = eng.serve(createHarness(false, storage, false, '&part=side', false, [], FILES), 'side');
      await settle(); for (let i = 0; i < 3; i++) await pollOnce(side);
      const sideQuiet = !eng.posts.length && !!eng.E.pcCopy.open;
      const page = eng.serve(createHarness(false, storage, false, '', false, [], FILES), 'page');
      await settle(); for (let i = 0; i < 3; i++) await pollOnce(page);
      const once = eng.posts.join() === 'page:/api/pccopy:leave' && !eng.E.pcCopy.open;
      // the editor was closed with PC saves on the page: the next start is on the console it came from, never on a list of PC saves
      const start = async was => { const st = new Map([['gta6-save-editor.language', 'en'], ['axo.platform', 'xbox'], ['axo.xbox.where', 'pc'], ['axo.xbox.was', was]]), e2 = engine({...base(), xboxCloud:XD.cloud(), pcCopy:PD.copy()});
        const h = e2.serve(createHarness(false, st, false, '', false, [], FILES), 'next'); await settle(); for (let i = 0; i < 3; i++) await pollOnce(h);
        return [st.get('axo.xbox.where'), st.get('axo.platform'), lit(h), !h.root.querySelector('.pcc-page'), e2.posts.length].join(); };
      const next = [await start('ps5'), await start('xbox')];
      check(sideQuiet && once && next[0] === 'cloud,ps5,false,PS5,true,0' && next[1] === 'cloud,xbox,false,Xbox,true,0',
        'Open a PC save: on PS5 Astra XO\'s left part never gives PC saves back, the page itself does, once; after a restart the editor is on the console again (PS5 or Xbox, as before): ' + JSON.stringify({sideQuiet, once, posts:eng.posts, next})); } }
  // ---- 9. the names of others are never in its files (the credits stand on GitHub only), nor "customer"
  check(![read('pccopy.js'), read('pccopy.locales.js'), read('pccopy.css')].some(s => /save ?garage|nothgm|lottews|noamb15|save converter|customer/i.test(s)),
    'PC copy: no Save Garage, NotHGM, LotteWS, Noamb15 or "save converter" in its files (credits are on GitHub only), and never "customer"');
  console.log('PASS: Save to PC (Trial): the button at the end of editing for PS5 and Xbox, its page, Saved with Put back; Open a PC save, its list, the editor, back to the PC or to a PS5, refusals and where they lead, the real transport, 10 languages.');
};
