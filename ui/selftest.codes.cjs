'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-23 (REVIEW-4) EVERY "NO" OF THE ENGINE HAS WORDS: the owner: "No errors that people get stuck and have to come to me". This check
// reads the engine's source and collects every code it can answer with (Prepare, the check before it, Wear, Paste and the other pages):
// Fail('x') in engine/app.py, 'save_' + each SaveError('x') of the modules whose errors pass as they are, and the prefixed codes the wrappers
// build (money.py 'tracker_%s', 'properties_%s' ... from each module's own Error('x'), app.py 'cosmetics_' + ..., 'trophy_' + ..., 'lab_' + ...,
// Fail(e.code) of xboxsave, axo_limits, npc_card, community). For each code: its own words in the ten languages as the page has them (every
// *.locales.js of ui/index.html, in its order), never errors.internal ("Something went wrong"), translated, and a next step: the words say what
// to do (a second sentence) or Help & errors has its steps (ui/help.js). Exempt only what no user can reach, each with its reason, and the
// reason is checked where the source can show it. Then the refusals of the Review: every reason (why) the Review rows can get for a part
// (WHY below) has its own words there (ui/prep-check.js whyOf), not only the part's general line.
// ui/selftest.cjs calls it: const codesChecks = () => require('./selftest.codes.cjs')({check}); alone: node ui/selftest.codes.cjs [-v]
const fs = require('fs'), path = require('path'), vm = require('vm');
const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
const UI = __dirname, ENG = path.join(__dirname, '..', 'engine');
// 2026-12-23 (PAPERS): the public source has no owner-only module (tools/export_source.py LEFT_OUT): there, and only for these, no file = no codes
const OWNER_ONLY = new Set(['axo_limits.py', 'members.py', 'claude_lab.py']);
const read = f => OWNER_ONLY.has(f) && !fs.existsSync(path.join(ENG, f)) ? '' : fs.readFileSync(path.join(ENG, f), 'utf8');
// [module, its error's literal, the prefixes the code reaches the page with]
const WRAP = [
  ['neon_tracker.py', /TrackerError\('([a-z0-9_]+)'/g, ['save_tracker_']], ['save_doctor.py', /DoctorError\('([a-z0-9_]+)'/g, ['save_tracker_']],
  ['neon_properties.py', /PropertyError\('([a-z0-9_]+)'/g, ['save_properties_']], ['neon_upgrades.py', /UpgradeError\('([a-z0-9_]+)'/g, ['save_upgrades_']],
  ['neon_variants.py', /VariantError\('([a-z0-9_]+)'/g, ['save_variants_']], ['neon_goldcamo.py', /GoldCamoError\('([a-z0-9_]+)'/g, ['save_goldcamo_', 'save_clothesshown_']],
  ['neon_medals.py', /MedalError\('([a-z0-9_]+)'/g, ['save_medals_']], ['neon_profile.py', /ProfileError\('([a-z0-9_]+)'/g, ['save_profile_']],
  ['play_as.py', /PlayAsError\('([a-z0-9_]+)'/g, ['save_playas_']], ['characters.py', /PlayAsError\('([a-z0-9_]+)'/g, ['save_playas_']], ['characters.py', /_bad\('[^']*',\s*'([a-z0-9_]+)'/g, ['save_playas_']],
  ['explore_trials.py', /ExploreError\('([a-z0-9_]+)'/g, ['save_explore_']], ['bank.py', /BankError\('([a-z0-9_]+)'/g, ['save_']],
  ['cosmetics.py', /CosmeticsError\('([a-z0-9_]+)'/g, ['cosmetics_']], ['trophies.py', /TrophyError\('([a-z0-9_]+)'/g, ['trophy_']], ['claude_lab.py', /LabError\('([a-z0-9_]+)'/g, ['lab_']],
  ['xboxsave.py', /XboxSaveError\('([a-z0-9_]+)'/g, ['']], ['axo_limits.py', /LimitError\('([a-z0-9_]+)'/g, ['']], ['npc_card.py', /CardError\('([a-z0-9_]+)'/g, ['']],
  ['community.py', /CommError\('([a-z0-9_]+)'/g, ['']],
  // 2026-12-24 PC copy (Trial): the refusals of the PC copies' saves (pcsave.PcError) and of its route (pccopy.py)
  ['pcsave.py', /PcError\('([a-z0-9_]+)'/g, ['']], ['pccopy.py', /PcError\('([a-z0-9_]+)'/g, ['']], ['pccopy.py', /Fail\('([a-z0-9_]+)'/g, ['']],
  // 2026-12-27 PS5 <-> PC (Trial): the refusals of the PS5 saves read and the files made for a PS5 (pcps5.Ps5Error)
  ['pcps5.py', /Ps5Error\('([a-z0-9_]+)'/g, ['']]];
// the modules whose SaveError('x') reaches the page as 'save_x' (app.py _list_pass and the catalog routes)
const PLAIN = ['money.py', 'neon_vehicles.py', 'neon_outfits.py', 'neon_learn.py', 'play_as.py', 'explore_trials.py'];
// no user can reach these: [code (or /re/), reason, a check of the reason on the source (true = holds)]
const EXEMPT = [
  [/^sg_/, 'the Save Garage bridge: BRIDGE_OK = False in engine/app.py, its switch is off in every build', () => /^BRIDGE_OK = False\b/m.test(read('app.py'))],
  [/^lab_/, 'Claude Lab: the owner copy only (lab_api refuses everyone else with not_found)', () => /def lab_api\(path, body\):\n {4}if not OWNER_BUILD or claude_lab is None:\n {8}raise Fail\('not_found'/.test(read('app.py'))],
  ['libedit_owner', 'raised only in a build that is not the owner copy, whose page has no library editor', () => /if not OWNER_BUILD:\n {8}raise Fail\('libedit_owner'/.test(read('app.py'))]];
// own words, but no next step can be given: [code, why]
const NO_STEP = {
  invalid_recovery_file: 'Xbox: this file is no Xbox save the editor can read; there is nothing to repair', xbox_windows_required: 'Xbox: the words name what it needs (Windows and the Xbox app)',
  xbox_too_big: 'Xbox: a save too big for the Xbox cloud; nothing can make it smaller', not_in_catalog: 'AI Detection: a look not in the lists gets no card; nothing to do',
  npc_hidden: 'AI Detection: a look the page never shows (18+ or underwear only); nothing to do'};
// codes only one page shows, in its own words (its key in UI_COPY): [code]: key, checked in 10 languages like the others
const PAGE_WORDS = {share_bad_code: 'shcErr_share_bad_code', npc_hidden: 'adErr_npc_hidden', not_in_catalog: 'adErr_not_in_catalog'};
const APP = {not_released: 'not_released', phone_not_enabled: 'not_released', trial_not_allowed: 'trial_not_allowed', catalog_missing: 'catalog_missing'};   // engine/app.py APP_CODES
// the reasons (why) a part's refusal carries to the Review (engine/app.py sets e.why; 2026-12-23 also for parts, tattoos, takeout, pocket and
// the items rule): [part (prep-check.js kind), its code, its reasons from the engine's source]; each gets its own Review words from whyOf
const SAY = (src, name) => { const m = new RegExp('^' + name + ' = \\{([\\s\\S]*?)\\n\\S', 'm').exec(src); return m ? [...m[1].matchAll(/'([a-z_]+)':/g)].map(x => x[1]) : []; };
const WHY = () => { const app = read('app.py'), lits = (f, re) => [...new Set([...read(f).matchAll(re)].map(m => m[1]))];
  return [['tattoos', 'tattoo_refused', SAY(app, 'TATTOO_SAY')], ['parts', 'parts_refused', SAY(app, 'PARTS_SAY')], ['hair', 'barber_refused', SAY(app, 'BARBER_SAY')],
    ['takeout', 'takeout_refused', SAY(app, 'TAKE_SAY').concat(SAY(read('take_out.py'), 'WHY_SAY'))], ['pocket', 'pocket_refused', SAY(app, 'POCKET_SAY')],
    ['npcwear', 'npcwear_refused', lits('npcwear.py', /NpcWearError\('([a-z_]+)'/g)], ['dress', 'npcdress_refused', lits('npc_dress.py', /DressError\('([a-z_]+)'/g)],
    ['wearnow', 'wearnow_refused', lits('wear_now.py', /WearError\('([a-z_]+)'/g)]]; };

function codes() {
  const out = new Map(), add = (c, src) => { c = APP[c.replace(/^save_/, '')] || c; if (!out.has(c)) out.set(c, src); };
  const lits = (f, re) => [...new Set([...read(f).matchAll(re)].map(m => m[1]))];
  for (const c of lits('app.py', /Fail\(\s*'([a-z0-9_]*[a-z0-9])'/g)) add(c, 'app.py');
  for (const [f, re, pre] of WRAP) for (const c of lits(f, re)) for (const p of pre) add(p + c, f);
  for (const f of PLAIN) for (const c of lits(f, /SaveError\('([a-z0-9_]+)'/g)) add('save_' + c, f);
  // DOCTOR_CODES: the Save Doctor's codes as the page gets them
  for (const m of (/DOCTOR_CODES = \{([^}]*)\}/.exec(read('app.py')) || [, ''])[1].matchAll(/:\s*'([a-z0-9_]+)'/g)) add(m[1], 'app.py DOCTOR_CODES');
  return out;
}
// the page's words as index.html loads them (every locales file in its order), and Help & errors
function page() {
  const html = fs.readFileSync(path.join(UI, 'index.html'), 'utf8');
  const files = [...html.matchAll(/<script defer src="([^"]+)"/g)].map(m => m[1]).filter(f => /^i18n\.js$|locales\.js$/.test(f));
  const sb = {console}; sb.window = sb; vm.createContext(sb);
  sb.document = {addEventListener() {}};
  for (const f of files.concat('help.js', 'prep-check.js')) new vm.Script(fs.readFileSync(path.join(UI, f), 'utf8'), {filename: f}).runInContext(sb);
  return {T: sb.UI_COPY, HP: sb.HelpPage, PrepCheck: sb.PrepCheck, files};
}
const sentences = s => (String(s).match(/[.!?](\s|$)|[。！？]/g) || []).length;

module.exports = ({check}) => {
  const all = codes(), {T, HP, files} = page(), exempt = c => EXEMPT.find(([k]) => typeof k === 'string' ? k === c : k.test(c));
  check(files.includes('error-words.locales.js') && files.indexOf('error-words.locales.js') === files.length - 1, 'The words of every engine code load after all other words, before app.js');
  for (const [k, why, holds] of EXEMPT) check(holds(), `Exempt from words (${k}): the reason still holds: ${why}`);
  // more than 200 codes, the wrappers of money.py among them (the 27 that showed "Something went wrong" until today)
  const need = ['save_tracker_too_early', 'save_properties_story_first', 'save_upgrades_guid_room', 'save_variants_layout', 'save_goldcamo_verify_failed', 'save_medals_missing',
    'save_clothesshown_layout', 'save_profile_verify_failed', 'cosmetics_items_limit', 'trophy_map_open', 'save_playas_take', 'comm_bad_photo', 'xbox_bad_lz4', 'doctor_stale'];
  check(all.size > 200 && need.every(c => all.has(c)), `The check reads every code of the engine (${all.size}; ${need.filter(c => !all.has(c))})`);
  const bad = [], same = [], step = [], gone = [];
  for (const [c, src] of all) {
    if (exempt(c)) continue;
    const w = LANGS.map(l => PAGE_WORDS[c] ? T[l]?.[PAGE_WORDS[c]] : T[l]?.errors?.[c]);
    if (w.some(x => !x) || LANGS.some((l, i) => w[i] === T[l].errors.internal)) { bad.push(`${c} (${src}: ${LANGS.filter((l, i) => !w[i] || w[i] === T[l].errors.internal)})`); continue; }
    if (LANGS.some((l, i) => i && w[i] === w[0]) && !/^[\x20-\x7e]*\b(PS5|Xbox|ID)\b[\x20-\x7e]*$/.test(w[0])) same.push(c);
    if (sentences(w[0]) < 2 && !(HP.entry(T.en, 'c-' + c)?.steps.length) && !NO_STEP[c]) step.push(c);
  }
  for (const c of Object.keys(NO_STEP)) if (!all.has(c)) gone.push(c);
  for (const c of Object.keys(PAGE_WORDS)) if (!all.has(c)) gone.push(c);
  check(!bad.length, `Every code of the engine has its own words in 10 languages, never "Something went wrong" (${bad.length}: ${bad.join(', ')})`);
  check(!same.length, `Every code's words are translated (${same.join(', ')})`);
  check(!step.length, `Every code says what to do next: in its words or in Help & errors (${step.join(', ')})`);
  check(!gone.length, `The lists of codes without a next step and with a page's own words name only codes the engine has (${gone.join(', ')})`);
  // the codes of today's words, one by one: their own words, with what happened and what to do
  const today = ['save_tracker_too_early', 'save_tracker_bad_id', 'save_tracker_cannot_fix', 'save_properties_layout', 'save_properties_guid_room', 'save_properties_unknown',
    'save_properties_not_in_game', 'save_properties_mission_first', 'save_properties_one_home', 'save_properties_story_first', 'save_properties_verify_failed', 'save_upgrades_layout',
    'save_upgrades_unknown', 'save_upgrades_guid_room', 'save_upgrades_verify_failed', 'save_variants_layout', 'save_variants_verify_failed', 'save_goldcamo_layout', 'save_goldcamo_verify_failed',
    'save_clothesshown_layout', 'save_clothesshown_verify_failed', 'save_medals_layout', 'save_medals_missing', 'save_medals_nodata', 'save_medals_verify_failed', 'save_profile_layout',
    'save_profile_verify_failed', 'cancelled', 'libedit_in_use'];
  const thin = LANGS.flatMap(l => today.filter(c => sentences(T[l].errors[c]) < 3 || /\b(hash|kit|engine|mesh|guid|layout)\b/i.test(T[l].errors[c])).map(c => l + ':' + c));
  check(!thin.length, `The 29 new texts say what happened, that nothing changed and what to do, without technical words, in 10 languages (${thin})`);
  // the Review's words for each reason: its own (never only the part's general line), in 10 languages, the character filled in
  const W = WHY(), pc = page().PrepCheck, plain = [], left = [];
  check(W.every(([, , ws]) => ws.length >= 4) && W.reduce((a, [, , ws]) => a + ws.length, 0) > 70, `The check reads the reasons of 8 parts from the engine (${W.map(([k, , ws]) => k + ' ' + ws.length)})`);
  for (const l of LANGS) {
    const C = T[l], tv = (k, v) => String(C[k] || '').replace(/\{(\w+)\}/g, (m, n) => v[n] ?? m);
    const R = pc({t: k => C[k] || '', tv, esc: x => x, who: ['Lucia', 'Jason'], item: () => null, errorText: () => '*general*'});
    for (const [kind, code, ws] of W) for (const w of ws) for (const who of ['lucia', null]) {
      const said = R.whyOf(R.norm({code, kind, why: w, ...(who ? {who} : {})}));
      const named = !who && /Lucia/.test(R.whyOf(R.norm({code, kind, why: w, who: 'lucia'})));   // (words that name the character: the general line when nobody is named)
      if (said === '*general*' && !named) plain.push(`${l}:${kind}:${w}${who ? '' : ' (nobody named)'}`);
      else if (/\{\w+\}|undefined/.test(said) || (!who && /Lucia/.test(said))) left.push(`${l}:${kind}:${w}: ${said}`);
    }
  }
  check(!plain.length, `Every reason of a refusal has its own words in the Review, in 10 languages (${plain.length}: ${plain.slice(0, 20)})`);
  check(!left.length, `The Review's reasons name the character only when the engine named one, nothing left unfilled (${left.slice(0, 8)})`);
  // a part that is no clothes never gets the clothes' words (before 2026-12-23 a hair row over the items rule said "No room for more clothes")
  const R0 = pc({t: k => T.en[k] || '', tv: (k, v) => String(T.en[k] || '').replace(/\{(\w+)\}/g, (m, n) => v[n] ?? m), esc: x => x, who: ['Lucia', 'Jason'], item: () => null, errorText: () => '*general*'});
  const say = (kind, code, why) => R0.whyOf(R0.norm({code, kind, why, who: 'jason'}));
  check(/tattoos/.test(say('tattoos', 'tattoo_refused', 'item_limit')) && /hair/i.test(say('hair', 'barber_refused', 'item_limit')) && !/clothes|outfit/i.test(say('hair', 'barber_refused', 'item_limit') + say('hair', 'barber_refused', 'not_offered'))
    && /Jason’s own look back/.test(say('parts', 'parts_refused', 'whole_look')) && /Download/.test(say('dress', 'npcdress_refused', 'equip_layout')) && /clothes/.test(say('outfit', 'outfit_refused', 'item_limit')),
    'Each part says its reason in its own words: tattoos, hair, parts of others, a save layout of clothes over a look; the clothes keep theirs', [say('hair', 'barber_refused', 'item_limit'), say('dress', 'npcdress_refused', 'equip_layout')]);
  return {codes: all, exempt: EXEMPT, noStep: NO_STEP};
};

if (require.main === module) {
  let n = 0, bad = 0;
  const r = module.exports({check: (ok, msg) => { n++; if (!ok) { bad++; console.log('FAIL ' + msg); } else if (process.argv.includes('-v')) console.log('ok   ' + msg); }});
  if (process.argv.includes('-v')) for (const [c, src] of r.codes) console.log(`  ${c}  (${src})`);
  console.log(`${bad ? 'FAIL' : 'PASS'}: ${n - bad}/${n} (${r.codes.size} codes)`); process.exit(bad ? 1 : 0);
}
