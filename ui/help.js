'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2.1.5 Help & errors (the owner, 2026-12-18: "a place so they can read everything, like everything, all errors ... the
// general errors we get from pairing and stuff, so they can check it"). A page of the left menu (Fix and restore) and the
// "What does this mean?" link of every error page, which opens the answer for that error's code. Only words and links: it
// writes no save and asks the engine nothing. Its words are in ui/help.locales.js (all ten languages, in window.UI_COPY):
//   faqQ_<id> / faqM_<id> / faqA_<id>: a topic's question, what it means, and its steps (one step a line)
//   faqR_<recipe>: the steps for an error code of the editor; faqE_<code>: the meaning of an engine code with no page words
// The meaning of the editor's own codes is the error page's own text (UI_COPY[lang].errors, Testing's tsErr_), so the two
// always say the same. ui/selftest.cjs (helpChecks) checks that every code the page knows has an entry in every language.
(() => {
  // the sections, in their order, with their icon (app.js ICONS)
  const SECS = [['first', 'bolt'], ['look', 'users'], ['pair', 'key'], ['dl', 'download'], ['edit', 'edit'], ['up', 'upload'], ['key', 'key'], ['vty', 'sparkle'],
    ['net', 'plug'], ['ps5', 'console'], ['saves', 'save'], ['unix', 'info'], ['codes', 'alert']];
  // the topics: id, section, the PS5's own codes, words of the log or of the PS5 that point here (lower case), see also
  const TOPICS = [
    {id: 'tips', sec: 'first', see: ['order', 'net_private', 'key_off']},
    {id: 'order', sec: 'first', see: ['ce112025']},
    // 2026-12-22 Characters and outfits (Character Studio, Custom Build and its window NPCs, AI Detection; 2026-12-24 Character Swap is the
    // window NPCs of Custom Build now): words: the page's own words each answer names (UI_COPY keys, also the nl* words of npc-*.locales.js; ch: CharactersTab.COPY, np: NPC_PARTS_COPY, SH: SHARE_HUB_COPY, lb: the Look builder's own, rev: the Review's name), checked by helpChecks
    {id: 'look_where', sec: 'look', logs: ['where code', 'where do i put', 'enter the code', 'outfit code', 'paste', 'ctrl+v', 'xo1-', 'sg2-'], see: ['look_code', 'look_id', 'look_order'], words: ['SH:bLook', 'SH:title', 'apOk', 'apWearSet', 'csName', 'csSearch', 'generate']},
    {id: 'look_wardrobe', sec: 'look', logs: ['wardrobe', 'save slots', 'my looks', 'apply to slot', 'edit slot', 'save as a file', 'drop a save', 'dropped'], see: ['look_where', 'look_prepare'], words: ['nlrLooks', 'nlrSlots', 'nlrEdit', 'nlrApply', 'nlrFileBtn', 'generate']},   // 2026-12-24 Custom Build
    {id: 'look_swap', sec: 'look', logs: ['character swap', 'characters tab', 'swap tab', 'where is the swap', 'where did the swap'], see: ['look_npc', 'look_parts', 'look_back'], words: ['mnLooks', 'nlfNpcs', 'nlFemale', 'nlMale', 'nlnFaceOnly', 'nlnFaceHair', 'nlnNoClothes', 'nlfOutfits', 'nlnTabFaces', 'nlnBack', 'nlnNowOn']},   // 2026-12-24 Character Swap is the window NPCs of Custom Build
    {id: 'look_npc', sec: 'look', logs: ['could not be applied', 'nothing spawns', 'whole npc', 'whole person'], see: ['look_kinds', 'look_twice', 'look_parts', 'look_photo'], words: ['mnLooks', 'nlfNpcs', 'nlFemale', 'nlMale', 'nlnFindNpc', 'nlnFaceOnly', 'nlnFaceHair', 'nlnNoClothes', 'generate', 'upload']},
    {id: 'look_kinds', sec: 'look', logs: ['face only', 'only the face', 'body sliders'], see: ['look_npc', 'look_parts', 'look_skin'], words: ['nlfNpcs', 'nlnFaceOnly', 'nlnFaceHair', 'nlnNoClothes', 'nlfOutfits', 'mnBody']},
    {id: 'look_twice', sec: 'look', logs: ['start face', 'load the save twice', 'load two times', 'took the look off', 'still see lucia', 'still see jason'], see: ['look_npc', 'look_trial'], words: ['mnLooks', 'nlfNpcs', 'nlnAgain', 'ch:st1', 'ch:st2', 'ch:st3', 'ch:tw1']},
    {id: 'look_order', sec: 'look', logs: ['order', 'many changes', 'body sliders do not save', 'do not save', 'slider', 'chains after'], see: ['look_twice', 'look_back', 'look_trial'], words: ['mnLooks', 'nlfNpcs', 'csK_ids', 'csName', 'download', 'generate', 'mnBody', 'upload']},
    {id: 'look_parts', sec: 'look', logs: ['take from', 'come alone', 'only whole', 'tick face', 'tick body'], see: ['look_kinds', 'look_npc'], words: ['mnLooks', 'nlfNpcs', 'nlnFaceOnly', 'nlnFaceHair', 'nlnNoClothes', 'generate', 'upload']},
    {id: 'look_code', sec: 'look', logs: ['xo1-', 'xo2-', 'xofit1', 'xonpc1', 'xobody1', 'xocar1', 'xoparts1', 'sg1-', 'sg2-', 'axnpc1', 'axbody1', 'not a code we know', 'share code', 'copy code', 'is for lucia', 'is for jason'], see: ['look_where', 'look_id', 'look_prepare'], words: ['SH:sCopy', 'nlnCode', 'nlfNpcs', 'apOk', 'apYes', 'csName', 'csSearch', 'csShare', 'generate']},
    {id: 'look_paste', sec: 'look', logs: ['replace with a code', 'put on with a code', 'one place', 'one box', 'three dots', 'please check the code'], see: ['look_code', 'look_where'], words: ['wnReplaceCode', 'wnPutCode', 'wnReplaceGo', 'apCheck', 'generate']},   // 2026-12-24 a code on a box beside the figure (ui/any-piece.js)
    {id: 'look_friend', sec: 'look', logs: ['friend\u2019s save', "friend's save", 'someone else', 'other save', 'out of a save'], see: ['look_code'], words: ['msName', 'msOpenFile', 'msEditFile', 'msEdit', 'csName', 'csShare', 'lb:cyPut', 'apWearSet', 'generate']},   // 2026-12-23 SHARE: a look out of a friend's save
    {id: 'look_id', sec: 'look', logs: ['item id', 'this colour', 'this color', 'codes we do not know', 'nothing found'], see: ['look_code', 'look_clothes'], words: ['apOk', 'apShop', 'apWearUse', 'csName', 'csSearch', 'generate', 'upload']},
    {id: 'look_photo', sec: 'look', logs: ['no face found', 'very likely', 'closest faces', 'detector', 'ai detection'], see: ['look_npc', 'look_trial'], words: ['adChoose', 'adName', 'adPut', 'adSureHigh', 'adSureLow', 'adSureMid', 'generate', 'mnLooks']},
    {id: 'look_clothes', sec: 'look', logs: ['may come off', 'drawing places', 'no drawing data', 'npc piece', 'can show', 'don\'t show', 'not showing'], see: ['look_prepare', 'look_twice', 'ed_npcclothes'], words: ['nlfNpcs', 'csC_shop', 'csName', 'generate', 'rev']},
    {id: 'look_camo', sec: 'look', logs: ['camo', 'cargo shorts', 'pants', 'jeans', 'changes back', 'chrome'], see: ['look_clothes', 'look_twice'], words: ['apNpc', 'csName', 'generate', 'rev']},
    {id: 'look_mask', sec: 'look', logs: ['disappears', 'disappear', 'mask', 'helmet', 'vest', 'trunk'], see: ['look_clothes', 'look_twice'], words: ['csName', 'generate']},
    {id: 'look_tattoo', sec: 'look', logs: ['tattoo'], see: ['look_back', 'look_trial'], words: ['nlnBack', 'nlfNpcs', 'csC_tattoos', 'csK_saved', 'csName', 'generate']},
    {id: 'look_face', sec: 'look', logs: ['teeth', 'grill', 'make-up', 'makeup', 'nail', 'piercing', 'eyes of'], see: ['look_prepare', 'look_trial'], words: ['csC_ears', 'csC_face', 'csC_nails', 'csName', 'generate', 'lbxS_eyes', 'lbxS_makeup', 'lbxS_nails', 'lbxS_piercings', 'lbxS_teeth', 'lbxS_toenails', 'lpKnails']},
    {id: 'look_skin', sec: 'look', logs: ['skin colour', 'skin color', 'body colour', 'body color', 'body stays white', 'match body', 'same skin'], see: ['look_npc', 'look_kinds', 'look_trial'], words: ['csName', 'generate', 'np:csSkinMatch']},   // 2026-12-23
    {id: 'look_animals', sec: 'look', logs: ['animal', 'monster', 'mascot', 'mask list', 'demon'], see: ['look_npc', 'look_trial'], words: ['mnLooks', 'nlfNpcs', 'nlnG_demons', 'csC_monsters', 'csName', 'generate', 'lbxS_animals']},
    {id: 'look_prepare', sec: 'look', logs: ['not ready', 'to fix', 'fix these first', 'leave these out', 'prepare changes', 'saved-outfit slot', 'no free place', 'nothing was changed'], see: ['ed_refused', 'look_clothes', 'look_back'], words: ['csName', 'faqWhy', 'generate', 'pcKeepOne', 'pcLeave', 'pcRemove']},
    {id: 'look_file', sec: 'look', logs: ['save as a file', 'saved as a file', 'as a file', 'save to file', 'save file', 'keep a copy'], see: ['look_wardrobe', 'look_prepare'], words: ['mnLooks', 'nlrFileBtn', 'generate', 'upload']},   // 2026-12-24
    {id: 'look_unproven', sec: 'look', logs: ['not checked yet', 'not checked', 'unproven', 'left out', 'not written'], see: ['look_prepare', 'look_clothes', 'look_trial'], words: ['nlUnproven', 'generate', 'nlfNpcs']},   // 2026-12-24
    {id: 'look_back', sec: 'look', logs: ['back to lucia', 'back to jason', 'own look', 'start look'], see: ['look_tattoo', 'sv_restore'], words: ['mnLooks', 'nlfNpcs', 'nlnNowOn', 'nlnBack', 'csName', 'csUndo', 'generate', 'restoreBtn', 'upload']},
    {id: 'look_trial', sec: 'look', logs: ['trial'], see: ['ed_trial', 'sv_restore', 'look_back'], words: ['restoreBtn']},
    {id: 'fix_key', sec: 'pair', also: ['key', 'vty'], logs: ['no ps5 transfer key'], see: ['key_what', 'vty_what', 'pair_how']},
    {id: 'pair_how', sec: 'pair', see: ['order', 'key_what', 'vty_what']},
    {id: 'pair_eof', sec: 'pair', logs: ['eoferror', '0/40', 'pairing stopped'], see: ['key_off', 'vty_cert', 'key_down']},
    {id: 'pair_again', sec: 'pair', logs: ['identity changed'], see: ['pair_how']},
    {id: 'pair_power', sec: 'pair', logs: ['power button'], see: ['dl_how']},
    {id: 'pair_userdata', sec: 'pair', logs: ['console settings', 'user data'], see: ['up_how']},
    {id: 'dl_how', sec: 'dl', see: ['sv_manual', 'pair_power']},
    {id: 'dl_nostory', sec: 'dl', logs: ['no story save', 'no_story_slot'], see: ['key_off', 'sv_manual', 'sv_restore']},
    {id: 'dl_user', sec: 'dl', see: ['dl_how']},
    {id: 'ed_trial', sec: 'edit', see: ['sv_restore']},
    {id: 'ed_refused', sec: 'edit', logs: ['nothing was changed'], see: ['ed_trial']},
    {id: 'ed_back', sec: 'edit', see: ['sv_load']},
    // 2.1.17: the How to of a look with its clothes and of NPC clothes (the same steps as on their pages)
    {id: 'ed_lookclothes', sec: 'edit', logs: ['no drawing data', 'their clothes did not'], see: ['ed_npcclothes', 'sv_load']},
    {id: 'ed_npcclothes', sec: 'edit', logs: ['npc clothes'], see: ['ed_lookclothes', 'sv_load']},
    {id: 'ed_eyes', sec: 'edit', see: ['ed_kerosene', 'ed_trial', 'sv_load']},   // 2.1.17 the How to of Build from IDs (the same lines there)
    {id: 'ed_kerosene', sec: 'edit', logs: ['saved_npcs'], see: ['ed_eyes', 'sv_load']},
    {id: 'up_how', sec: 'up', see: ['sv_delete', 'sv_sync', 'order']},
    {id: 'up_zero', sec: 'up', logs: ['nothing to transfer', '0 of '], see: ['ce120064', 'net_private', 'net_ipv6']},
    {id: 'up_old', sec: 'up', see: ['sv_load', 'sv_sync']},
    {id: 'key_what', sec: 'key', logs: ['no_key'], see: ['key_off', 'vty_what']},
    {id: 'key_off', sec: 'key', logs: ['api job creation is disabled', 'disabled for this worker key', 'invalid api key', 'worker key', 'key_rejected'], see: ['key_what', 'dl_nostory']},
    {id: 'key_down', sec: 'key', logs: ['502', 'bad gateway', 'garlicsaves is down', 'slow down', 'garlic_busy', 'garlic_down'], see: ['vty_what']},
    {id: 'vty_what', sec: 'vty', see: ['key_what']},
    {id: 'vty_cert', sec: 'vty', logs: ['certificate', 'ssl'], see: ['fix_key', 'vty_down']},
    {id: 'vty_down', sec: 'vty', logs: ['vty.dev', 'velocity_unreachable'], see: ['net_vpn']},
    {id: 'net_private', sec: 'net', logs: ['public network'], see: ['net_fw']},
    {id: 'net_fw', sec: 'net', logs: ['firewall', '1004', '1005', '1006'], see: ['net_private']},
    {id: 'net_mac', sec: 'net', logs: ['local network'], see: ['ux_update']},
    {id: 'net_linux', sec: 'net', logs: ['permission denied', 'ip_unprivileged_port_start', 'port_denied'], see: ['net_fw']},
    {id: 'net_same', sec: 'net', logs: ['different networks', 'subnet'], see: ['net_vpn', 'net_hotspot']},
    {id: 'net_vpn', sec: 'net', logs: ['vpn', 'guest', 'isolation'], see: ['net_hotspot']},
    {id: 'net_hotspot', sec: 'net', logs: ['hotspot'], see: ['net_same']},
    {id: 'ce112025', sec: 'ps5', ps5: ['CE-112025-1'], logs: ['find your other console'], see: ['order', 'net_private', 'net_same', 'net_hotspot']},
    {id: 'ce120064', sec: 'ps5', ps5: ['CE-120064-3'], see: ['sv_delete', 'sv_sync']},
    {id: 'ce112069', sec: 'ps5', ps5: ['CE-112069-9'], logs: ['can\'t transfer data', 'cannot transfer data'], see: ['net_ipv6', 'pair_userdata']},
    {id: 'nw102232', sec: 'ps5', ps5: ['NW-102232-0'], see: ['net_ipv6']},
    {id: 'ce107174', sec: 'ps5', ps5: ['CE-107174-0'], see: ['sv_sync']},
    {id: 'ce100028', sec: 'ps5', ps5: ['CE-100028-1'], see: ['sv_restore']},
    {id: 'corrupt', sec: 'ps5', logs: ['corrupted'], see: ['sv_restore', 'ed_refused']},
    {id: 'net_ipv6', sec: 'ps5', logs: ['ipv6', 'ps5 connected', 'no_ipv6'], see: ['net_hotspot']},
    {id: 'sv_manual', sec: 'saves', logs: ['autosave'], see: ['sv_load']},
    {id: 'sv_load', sec: 'saves', see: ['sv_manual']},
    {id: 'sv_sync', sec: 'saves', logs: ['auto-sync', 'cloud'], see: ['sv_delete']},
    {id: 'sv_delete', sec: 'saves', see: ['up_how']},
    {id: 'sv_restore', sec: 'saves', see: ['corrupt']},
    {id: 'ux_update', sec: 'unix', logs: ['mac', 'linux'], see: ['net_mac', 'net_linux']}
  ];
  const TOPIC = Object.fromEntries(TOPICS.map(x => [x.id, x]));
  // 2.1.5 (the owner, from users): a new GarlicSaves key fixes most pairing failures (2.1.23: with Automatic). These answers carry that
  // tip in a box of its own (faqTipT, faqR_newkey); the topic fix_key says it in full
  const TIP = new Set(['t-pair_how', 't-pair_eof', 't-pair_again', 't-key_what', 't-key_off', 't-vty_what', 't-vty_cert', 't-vty_down', 't-ce112025',
    'c-pair_failed', 'c-key_rejected', 'c-no_key', 'c-login_failed', 'c-velocity_unreachable', 'c-console_rejected']);
  // 2.1.11: the answers where Windows may keep the PS5 out carry the page's Allow local network access box (app.js lanBox,
  // through the host: Windows only, nothing elsewhere)
  const LAN = new Set(['c-pair_failed', 't-net_fw', 't-ce112025']);
  // the editor's own codes: where they stand (a group of Editor error codes), the steps (faqR_), and topics to read next
  const GROUPS = ['ps5', 'key', 'dl', 'edit', 'up', 'axo', 'comm', 'other'];
  const CODE = {
    console_changed: ['ps5', 'pair', 'pair_again'], not_paired: ['ps5', 'pair', 'pair_how'], pair_failed: ['ps5', 'pair', 'fix_key', 'pair_eof', 'ce112025', 'tips'],
    console_rejected: ['ps5', 'pair', 'fix_key', 'pair_again'], console_not_found: ['ps5', 'find', 'net_same', 'net_private'], no_console: ['ps5', 'find', 'net_same'],
    power_timeout: ['ps5', 'home', 'pair_power'], port_in_use: ['ps5', 'ports', 'net_fw'], port_denied: ['ps5', 'linux', 'net_linux'],
    console_settings: ['ps5', 'settings', 'pair_userdata'], bad_account: ['ps5', 'account', 'dl_user'],
    garlic_busy: ['key', 'wait', 'key_down'], key_rejected: ['key', 'key', 'fix_key', 'key_off'], garlic_unreachable: ['key', 'net', 'key_down', 'net_vpn'],
    garlic_down: ['key', 'wait', 'key_down'], no_key: ['key', 'key', 'fix_key', 'key_what'], login_failed: ['key', 'key', 'fix_key', 'key_what'],
    velocity_unreachable: ['key', 'net', 'fix_key', 'vty_down', 'vty_cert'],
    unlock_failed: ['dl', 'wait', 'key_down', 'vty_what'], lock_failed: ['edit', 'wait', 'key_down', 'vty_what'], service_failed: ['key', 'wait', 'key_down', 'vty_what'],   // 2.1.23: the smart connection's
    no_gta_save: ['dl', 'game', 'sv_manual', 'sv_restore'], no_story_slot: ['dl', 'game', 'dl_nostory', 'key_off'], download_failed: ['dl', 'home', 'dl_how', 'tips'],
    save_layout_changed: ['dl', 'update'], save_verify_failed: ['dl', 'update'], unexpected_save_layout: ['dl', 'update'], save_stale_item: ['dl', 'again'],
    save_tracker_stale_item: ['dl', 'again'], save_vehicle_not_found: ['dl', 'again'], save_download_old: ['dl', 'again'], no_session: ['dl', 'again', 'dl_how'],
    bad_slot: ['dl', 'again'], save_unreadable: ['dl', 'choose', 'sv_restore'], backup_failed: ['dl', 'space'], backup_gone: ['dl', 'choose', 'sv_restore'],
    no_export: ['dl', 'again'], no_folder_dialog: ['dl', 'folder'], not_offered: ['dl', 'again'], doctor_stale: ['dl', 'reload'],
    cancelled: ['dl', 'again'], libedit_in_use: ['edit', 'choose'],   // 2026-12-23 (REVIEW2): their words are in error-words.locales.js
    no_change: ['edit', 'change'], file_too_big: ['edit', 'pick'], look_not_kept: ['edit', 'space'], not_released: ['edit', 'later', 'ed_trial'],
    trial_not_allowed: ['edit', 'pick', 'ed_trial'], catalog_missing: ['edit', 'update'], bad_kind: ['edit', 'reload'], bad_request: ['edit', 'reload'],
    barber_no_hair: ['edit', 'ownhair', 'look_npc', 'look_prepare'],   // 2026-12-23 the words are in fixit.locales.js
    no_credit_page: ['edit', 'choose'], no_test_account: ['edit', 'again'], share_unsupported: ['edit', 'choose'], bad_ids: ['edit', 'pick'], no_choice: ['edit', 'choose'],
    save_no_street_vehicle: ['edit', 'game'], save_vehicle_active: ['edit', 'game'], save_pool_untested: ['edit', 'game'], save_car_out: ['edit', 'game'],
    save_explore_locked: ['edit', 'game'], save_stall_locked: ['edit', 'game'],
    ngplus_empty: ['edit', 'again'], no_point: ['edit', 'choose'], plan_changed: ['edit', 'again'], testing_other: ['edit', 'busy'],
    upload_failed: ['up', 'upload', 'up_how', 'ce112025', 'net_ipv6'], upload_stalled: ['up', 'upload', 'net_ipv6', 'ce112069'],
    upload_unconfirmed: ['up', 'check', 'up_old', 'sv_load'], upload_changed: ['up', 'restore'], nothing_to_upload: ['up', 'change'],
    internal: ['other', 'reload', 'tips'], tool_failed: ['other', 'again', 'tips'], request_failed: ['other', 'reload'], busy: ['other', 'busy'], not_found: ['other', 'reload'],
    // 2.1.8 Trial: My saves (ui/mysaves.js; its steps faqR_mscheck are in ui/mysaves.locales.js)
    mysaves_ps5: ['ps5', 'find', 'net_same'], mysaves_check: ['up', 'mscheck'], mysaves_unfinished: ['dl', 'choose'], mysaves_disk: ['dl', 'space'], mysaves_copy: ['dl', 'space'],
    mysaves_stale: ['up', 'reload']   // 2.1.10 Skip the check: the page showed another copy or time than the engine has: reload, look, press again
  };
  // codes by their kind (a new code of these kinds has its entry at once)
  // 2026-12-22 the shop's teeth, nails, make-up and piercings (engine/cosmetics.py raises Fail('cosmetics_<code>'), the page has no words
  // for them: the error page says "Something went wrong"): one meaning (faqE_cosmetics) and its steps (faqR_cosmetics) for all of them
  const COS = ['cosmetics_layout', 'cosmetics_bad_request', 'cosmetics_not_offered', 'cosmetics_two_of_kind', 'cosmetics_look_face', 'cosmetics_several_rows',
    'cosmetics_verify_failed', 'cosmetics_guid_overflow', 'cosmetics_items_limit', 'cosmetics_kit_state', 'cosmetics_worn_unknown'];
  const RULES = [[/^cosmetics_/, 'edit', 'cosmetics', 'look_face', 'look_prepare'], [/^comm_login/, 'comm', 'login'], [/^(comm|friend)_too_many/, 'comm', 'later'], [/^(comm|friend)_/, 'comm', 'comm'], [/^saves_/, 'axo', 'axo'],
    [/^phone_/, 'other', 'phone'], [/^(save|trophy|oz|wear)_|_refused$/, 'edit', 'pick', 'ed_refused']];
  // engine codes with no words on the error page (it says "Something went wrong" and shows the engine's detail): their own
  // meaning here (faqE_). Not here: the owner copy's own pages (Claude Lab, library saves) and the switched-off bridge (sg_*)
  const OWN = ['bad_account', 'bad_ids', 'login_failed', 'no_choice', 'no_export', 'no_folder_dialog', 'not_found', 'not_offered', 'phone_empty',
    'phone_no_folder', 'phone_no_network', 'phone_no_port', 'phone_too_big', 'share_unsupported', 'unexpected_save_layout'];
  const TS = ['ngplus_empty', 'no_point', 'plan_changed', 'testing_other'];   // the Testing page's codes: its own words (tsErr_)
  const S = {q: '', look: '', sec: '', code: '', detail: '', go: ''};
  const info = code => { const c = String(code || ''); if (Object.hasOwn(CODE, c)) return CODE[c]; const r = RULES.find(([re]) => re.test(c)); return r ? r.slice(1) : null; };
  const meaning = (C, code) => (C.errors || {})[code] || (TS.includes(code) ? C['tsErr_' + code] : '') || (OWN.includes(code) ? C['faqE_' + code] : '') || (COS.includes(code) ? C.faqE_cosmetics : '') || '';
  const lines = s => String(s || '').split('\n').map(x => x.trim()).filter(Boolean);
  const first = s => (/^[\s\S]*?(?:[.!?](?=\s|$)|[。！？])/.exec(String(s)) || [String(s)])[0];   // the first sentence (CJK: no space after it)
  // every code that has an entry: the page's error words, the engine codes with words here, the Testing codes
  function codesOf(C) {
    const all = new Set([...Object.keys(C.errors || {}), ...OWN, ...TS, ...COS]);
    return [...all].filter(c => info(c) && meaning(C, c)).sort((a, b) => GROUPS.indexOf(info(a)[0]) - GROUPS.indexOf(info(b)[0]) || a.localeCompare(b));
  }
  // one entry in the words of a language: a topic ('t-<id>') or a code ('c-<code>')
  function entry(C, key) {
    if (key.startsWith('t-')) {
      const x = TOPIC[key.slice(2)];
      return x ? {key, sec: x.sec, ps5: x.ps5 || [], logs: x.logs || [], see: x.see || [], title: C['faqQ_' + x.id] || '', meaning: C['faqM_' + x.id] || '', steps: lines(C['faqA_' + x.id])} : null;
    }
    const code = key.slice(2), i = info(code), m = i && meaning(C, code);
    if (!m) return null;
    return {key, sec: 'codes', group: i[0], code, ps5: [], logs: [code], see: i.slice(2), title: first(m), meaning: m, steps: lines(C['faqR_' + i[1]])};
  }
  const keys = C => [...TOPICS.map(x => 't-' + x.id), ...codesOf(C).map(c => 'c-' + c)];
  const EN = () => window.UI_COPY.en;
  function hay(C, key) {
    const a = entry(C, key), b = entry(EN(), key) || a;
    return [a.title, a.meaning, ...a.steps, b.title, b.meaning, ...b.steps, a.code || '', ...a.ps5, ...a.ps5.map(c => c.replace(/-/g, '')), ...a.logs].join(' \n ').toLowerCase();
  }
  // Search: every word must be in the entry (its words in this language and in English, its codes, the log words)
  function search(C, q) {
    const words = String(q || '').toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return keys(C).filter(k => { const h = hay(C, k); return words.every(w => h.includes(w)); });
  }
  // Error code lookup: a PS5 code (CE-112025-1), one of the editor's codes (pair_failed) or words of the log
  function lookup(C, text) {
    const s = String(text || '').toLowerCase(), hits = new Set(), unknown = [];
    for (const m of s.matchAll(/\b([a-z]{2})-?(\d{6})-?(\d)\b/g)) {
      const c = `${m[1]}-${m[2]}-${m[3]}`.toUpperCase(), x = TOPICS.find(t => (t.ps5 || []).includes(c));
      if (x) hits.add('t-' + x.id); else if (!unknown.includes(c)) unknown.push(c);
    }
    const known = new Set(codesOf(C));
    for (const w of s.match(/[a-z][a-z0-9]*(?:_[a-z0-9]+)+/g) || []) if (known.has(w)) hits.add('c-' + w);
    for (const x of TOPICS) if ((x.logs || []).some(l => s.includes(l))) hits.add('t-' + x.id);
    return {hits: [...hits], unknown};
  }
  function itemHtml(h, C, key, place, open) {
    const e = entry(C, key);
    if (!e) return '';
    const id = `faq-${place}-${key}`, chip = e.code ? `<span class="faq-code mono">${h.esc(e.code)}</span>` : e.ps5.map(c => `<span class="faq-code ps5 mono">${h.esc(c)}</span>`).join('');
    const see = e.see.filter(s => TOPIC[s]).map(s => `<button type="button" class="faq-link" data-action="faqGo" data-key="t-${s}">${h.esc(C['faqQ_' + s])}</button>`).join('');
    const tip = TIP.has(key) ? `<div class="faq-tip">${h.icon('sparkle')}<div><strong>${h.esc(C.faqTipT)}</strong><ol>${lines(C.faqR_newkey).map(x => `<li>${h.esc(x)}</li>`).join('')}</ol></div></div>` : '';
    const last = e.code ? `<p class="faq-last">${h.icon('chat')}<span>${h.esc(C.faqLast)}</span></p>` : '';
    return `<details class="faq-item${e.code ? ' faq-err' : ''}${S.go === key && place === 'l' ? ' faq-hit' : ''}" id="${id}"${open ? ' open' : ''}><summary>${chip}<span class="faq-q">${h.esc(e.title)}</span>${h.icon('chevron')}</summary>`
      + `<div class="faq-a"><p class="faq-m">${h.esc(e.meaning)}</p>${LAN.has(key) && h.lan ? h.lan() : ''}${tip}<div class="faq-do">${h.esc(C.faqSteps)}</div><ol class="faq-steps">${e.steps.map(x => `<li>${h.esc(x)}</li>`).join('')}</ol>${last}`
      + `${see ? `<div class="faq-see"><span>${h.esc(C.faqSee)}</span>${see}</div>` : ''}</div></details>`;
  }
  // the whole list: by section (a section chip shows one), or what the search finds
  function listHtml(h) {
    const C = h.copy(), q = S.q.trim();
    if (q) {
      const found = search(C, q);
      return `<p class="faq-count" role="status">${h.esc(found.length ? h.tv('faqFound', {n: found.length}) : C.faqNoHit)}</p>${found.map(k => itemHtml(h, C, k, 'l', found.length <= 3)).join('')}`;
    }
    const codes = codesOf(C);
    return SECS.filter(([id]) => !S.sec || S.sec === id).map(([id, ic]) => {
      const body = id === 'codes'
        ? GROUPS.map(g => { const in_ = codes.filter(c => info(c)[0] === g); return in_.length ? `<h3 class="faq-group">${h.esc(C['faqG_' + g])} <small>${in_.length}</small></h3>${in_.map(c => itemHtml(h, C, 'c-' + c, 'l', S.go === 'c-' + c)).join('')}` : ''; }).join('')
        : TOPICS.filter(x => x.sec === id || (x.also || []).includes(id)).map(x => x.sec === id ? itemHtml(h, C, 't-' + x.id, 'l', S.go === 't-' + x.id || (id === 'first' && x.id === 'tips'))
          : itemHtml(h, C, 't-' + x.id, 'l' + id, false)).join('');   // a topic shown in another section too: its own id there
      return `<section class="faq-sec faq-sec-${id}" id="faq-s-${id}" aria-labelledby="faq-h-${id}"><h2 id="faq-h-${id}">${h.icon(ic)}<span>${h.esc(C['faqS_' + id])}</span>${id === 'codes' ? `<small>${codes.length}</small>` : ''}</h2>${body}</section>`;
    }).join('');
  }
  function lookHtml(h) {
    const C = h.copy(), text = S.look.trim();
    if (!text) return '';
    const {hits, unknown} = lookup(C, text), more = hits.length ? [] : search(C, text).slice(0, 6), shown = [...hits, ...more].slice(0, 8);
    const head = unknown.length && !hits.length ? h.tv('faqLookUnknown', {code: unknown.join(', ')}) : shown.length ? C.faqLookHits : C.faqLookNone;
    const list = shown.length ? shown : unknown.length ? ['t-tips'] : [];
    return `<p class="faq-count" role="status">${h.esc(head)}</p>${list.map(k => itemHtml(h, C, k, 'k', list.length <= 3)).join('')}`;
  }
  // the box on top when the page came from an error: the answer for its code, and topics its details point to
  function yourHtml(h) {
    if (!S.code) return '';
    const C = h.copy(), code = info(S.code) && meaning(C, S.code) ? S.code : 'internal', more = lookup(C, S.detail).hits.filter(k => k !== 'c-' + code).slice(0, 3);
    return `<section class="faq-your" id="faq-your" aria-labelledby="faq-your-h"><h2 id="faq-your-h">${h.icon('alert')}<span>${h.esc(C.faqYour)}</span></h2>${itemHtml(h, C, 'c-' + code, 'y', true)}${more.map(k => itemHtml(h, C, k, 'y', false)).join('')}</section>`;
  }
  function page(h) {
    const C = h.copy();
    const chips = [['', C.faqAll], ...SECS.map(([id]) => [id, C['faqS_' + id]])].map(([id, label]) => `<button type="button" class="faq-chip${S.sec === id ? ' on' : ''}" data-action="faqSec" data-sec="${id}" aria-pressed="${S.sec === id}">${h.esc(label)}</button>`).join('');
    return `<header class="card-head"><h1 id="screen-title" tabindex="-1">${h.esc(C.faqTitle)}</h1><p>${h.esc(C.faqIntro)}</p></header><div class="card-body faq-page" id="faq-page">`
      + `<div class="actions toolbar">${h.button(C.toolBack, 'closeView', 'ghost back-btn')}${S.code ? '' : h.button(C.faqHealth, 'openView', 'ghost small-btn', false, 'data-view="health" id="faq-health"')}</div>${yourHtml(h)}`
      + `<div class="faq-tools"><div class="faq-field"><label for="faq-q">${h.icon('search')}<span>${h.esc(C.faqSearch)}</span></label><input class="text-input" id="faq-q" type="search" autocomplete="off" spellcheck="false" placeholder="${h.esc(C.faqSearchPh)}" value="${h.esc(S.q)}"></div>`
      + `<div class="faq-field faq-lookf"><label for="faq-look">${h.icon('alert')}<span>${h.esc(C.faqLook)}</span></label><input class="text-input" id="faq-look" type="text" autocomplete="off" spellcheck="false" placeholder="${h.esc(C.faqLookPh)}" value="${h.esc(S.look)}"></div></div>`
      + `<div class="faq-look-out" id="faq-look-out" aria-live="polite">${lookHtml(h)}</div><div class="faq-chips" role="group" aria-label="${h.esc(C.faqSections)}">${chips}</div><div class="faq-list" id="faq-list">${listHtml(h)}</div></div>`;
  }
  // from the menu: open(''); from an error page: open(code, detail), the answer for it on top; from a page's help link (2026-12-22):
  // open('', '', to) with to a section id (that section alone) or a topic key 't-<id>' (all sections, that answer open and in view)
  function open(code, detail, to) {
    const t = String(to || ''), sec = SECS.some(([id]) => id === t) ? t : '', go = /^t-/.test(t) && TOPIC[t.slice(2)] ? t : '';
    Object.assign(S, {code: String(code || ''), detail: String(detail || ''), go, q: '', look: '', sec});
  }
  function action(a, el, h) {
    if (a === 'faqSec') { S.sec = el.dataset.sec || ''; S.q = ''; S.go = ''; h.render(); return true; }
    if (a === 'faqGo') { S.go = el.dataset.key || ''; S.q = ''; S.sec = ''; h.render(); return true; }
    return false;
  }
  function input(el, h) {
    if (el.id === 'faq-q') { S.q = String(el.value || '').slice(0, 80); S.go = ''; h.paint('faq-list', listHtml(h)); return true; }
    if (el.id === 'faq-look') { S.look = String(el.value || '').slice(0, 400); h.paint('faq-look-out', lookHtml(h)); return true; }
    return false;
  }
  // after a draw: a "see also" answer that was picked comes into view, open
  function after(h) {
    if (!S.go) return;
    const el = h.find(`#faq-l-${S.go}`);
    if (!el) return;
    el.open = true; el.scrollIntoView?.({block: 'center'}); el.querySelector?.('summary')?.focus?.();
    S.go = '';
  }
  const state = () => ({...S});
  window.HelpPage = Object.freeze({tips: [...TIP], page, open, action, input, after, state, info, keys, entry, search, lookup, codesOf, sections: SECS.map(s => s[0]), topics: TOPICS.map(x => x.id),
    words: id => [...(TOPIC[id]?.words || [])], cosmetics: [...COS]});
})();
