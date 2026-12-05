'use strict';
// Pure fixtures: no timers, storage, fetch, or console side effects.
window.SaveDemo = (() => {
  const stages = {
    pair: ['pair_waiting_console', 'pair_reading', 'paired'],
    download: ['connecting', 'need_power', 'reading_list', 'downloading', 'decrypting', 'ready'],
    patch: ['patching', 'encrypting', 'importing', 'ready_to_upload'],
    upload: ['preparing', 'waiting_console', 'console_connected', 'transferring', 'uploaded']
  };
  const errors = ['garlic_unreachable','not_paired','power_timeout','console_rejected','no_gta_save','no_story_slot','pair_failed','save_layout_changed','save_verify_failed','save_stale_item','no_change','port_in_use','upload_failed','download_failed','tool_failed','internal','busy','no_console','no_session','nothing_to_upload','console_not_found','request_failed','saves_off','saves_none','saves_offline','saves_bad_answer','saves_old_loader','saves_signin','saves_not_ready','no_key','key_rejected','save_unreadable','upload_changed',
    // 0.4.0 (notes\contract-0.4.0.md sections 8 and 9): the save writer's codes that reach the page (save_ + code) and the
    // engine's own; save_phone_not_enabled, save_trial_not_allowed and save_catalog_missing arrive as the engine's codes
    'save_not_in_catalog','save_phone_duplicate','save_phone_full','save_items_limit','save_no_flying_name','save_no_street_vehicle','save_pool_untested','save_no_spare_item','save_slot_twice','save_duplicate_pick','save_too_many','save_wear_unclear','save_kit_layout','save_owned_parts','save_no_outfit_slot',
    'not_released','trial_not_allowed','catalog_missing','no_credit_page','no_test_account','bad_kind','bad_slot'];
  const consoleData = {host:'192.168.1.20',name:'PS5 · Living Room',hostId:'DEMO00000001',firmware:'14230000',sameSubnet:true};
  const slots = [
    {file:'sdimg_SAVEDATASARC0001',title:'PPSA01547',region:'NA / EU',subtitle:'Fresh Start',revision:'102',garageFree:2,items:[{src:'trophyset',inv:0,idx:0,kind:'trophyset',name:'Achievements',value:31,max:54},{src:'trophyset',inv:0,idx:1,kind:'trophyset',name:'Action awards',value:9,max:16},{src:'trophyset',inv:0,idx:2,kind:'trophyset',name:'Cheat unlocks',value:30,max:62},{src:'trophyset',inv:0,idx:3,kind:'trophyset',name:'Challenge set 1',value:10,max:10},{src:'trophyset',inv:0,idx:4,kind:'trophyset',name:'Challenge set 2',value:4,max:10},{src:'outfit',inv:0,idx:0,kind:'outfit',name:'Outfit 1',item:'1f3c29c6',value:0,max:1},{src:'outfit',inv:0,idx:1,kind:'outfit',name:'Outfit 2',item:'00875c50',value:1,max:1},{src:'outfit',inv:0,idx:2,kind:'outfit',name:'Outfit 3',item:'f559ff05',value:0,max:1},{src:'outfit',inv:1,idx:0,kind:'outfit',name:'Outfit 1',item:'e77a393f',value:0,max:1},{src:'wardrobe',inv:0,idx:0,kind:'wardrobe',name:'Lucia’s wardrobe',value:58,max:2060},{src:'wardrobe',inv:1,idx:0,kind:'wardrobe',name:'Jason’s wardrobe',value:51,max:1971},{src:'gun',inv:0,idx:0,kind:'gun',name:'Military pistol',cls:'Pistols',parts:4,value:1,max:1},{src:'gun',inv:0,idx:1,kind:'gun',name:'Polymer pistol',cls:'Pistols',parts:7,value:0,max:1},{src:'gun',inv:0,idx:2,kind:'gun',name:'Assault rifle',cls:'Assault rifles',parts:9,value:0,max:1},{src:'gun',inv:0,idx:3,kind:'gun',name:'RPG',cls:'Launchers',parts:1,value:0,max:1},{src:'gun',inv:0,idx:4,kind:'gun',name:'Frag grenade',cls:'Throwables',parts:0,value:0,max:1},{src:'gun',inv:0,idx:5,kind:'gun',name:'Machete',cls:'Melee',parts:2,value:0,max:1},{src:'gun',inv:1,idx:0,kind:'gun',name:'Civilian pistol',cls:'Pistols',parts:6,value:1,max:1},{src:'gun',inv:1,idx:1,kind:'gun',name:'Pump shotgun',cls:'Shotguns',parts:4,value:0,max:1},{src:'gun',inv:1,idx:2,kind:'gun',name:'Heavy sniper rifle',cls:'Sniper rifles',parts:2,value:0,max:1},{src:'gun',inv:1,idx:3,kind:'gun',name:'Molotov',cls:'Throwables',parts:0,value:0,max:1},{src:'ammotypes',inv:0,idx:0,kind:'ammotypes',name:'Lucia’s ammo types',value:9,max:21},{src:'ammotypes',inv:1,idx:0,kind:'ammotypes',name:'Jason’s ammo types',value:9,max:21},{src:'fog',inv:0,idx:0,kind:'fog',name:'Map revealed (fog cleared)',value:42,max:888},{src:'tracker',inv:0,idx:0,kind:'tracker',name:'Advanced trackers removable',value:0,max:1,state:'available'},{src:'variants',inv:0,idx:0,kind:'variants',name:'Weapon variants shown in game',value:0,max:1,hidden:37,owned:130,unlisted:2},{src:'goldcamo',inv:0,idx:0,kind:'goldcamo',name:'Gold plating + camo unlocked',value:0,max:1,gold:3,camo:3,listed:6},{"src":"properties","inv":0,"idx":0,"kind":"properties","name":"Garages & properties","value":12,"max":18,"garages":[{"id":"3ce76600","name":"Mitchell Auto Center","owned":true,"how":"buy","area":"Historic Route 628, Kelly County","spots":1,"get":"Real Estate app, $4,000"},{"id":"846ae545","name":"Persistence Road Garage","owned":true,"how":"buy","area":"Belville, Leonard County","spots":1,"get":"Real Estate app, $7,600"},{"id":"d11302f8","name":"7th Avenue Garage","owned":true,"how":"buy","area":"Salton, Vice City","spots":1,"get":"Real Estate app, $12,000"},{"id":"4b6dc92f","name":"Store n' Bolt","owned":true,"how":"buy","area":"Ambrosia, Kelly County","spots":1,"get":"Real Estate app, $16,800"},{"id":"7223969a","name":"Wyatt Motors","owned":true,"how":"buy","area":"Allied Crystal, Ambrosia","spots":1,"get":"Real Estate app, $21,600"},{"id":"4035403b","name":"Vela Rota Drive Garage","owned":true,"how":"buy","area":"Capri, Mariana County","spots":1,"get":"Real Estate app, $24,000"},{"id":"1d2920c4","name":"Bonita Court Garage","owned":true,"how":"buy","area":"Vice Beach","spots":1,"get":"Real Estate app, $34,000"},{"id":"25797657","name":"Atlantic Court Garage","owned":true,"how":"buy","area":"Ocean Beach, Vice Beach","spots":1,"get":"Real Estate app, $40,000"},{"id":"6b73f22b","name":"Port Gellhorn Station Garage","owned":true,"how":"story","area":"Port Gellhorn, Kelly County","spots":1,"get":"Story: chapter 2, \"Daily Driver\""},{"id":"72254fb4","name":"Thompson Court Garage","owned":true,"how":"story","area":"Ocean Beach, Vice Beach","spots":2,"get":"Story: chapter 4, \"Company Cars\""},{"id":"bb1c2bf6","name":"NE 15th Street Garage","owned":true,"how":"story","area":"Stockyard, Vice City","spots":2,"get":"Story: chapter 5, \"Operation Savage Glory\""},{"id":"82398b06","name":"Shore Court Garage","owned":false,"how":"bonus","area":"Ocean Beach, Vice Beach","spots":2,"get":"Pre-order bonus"},{"id":"03a8c82a","name":"Del Rio Boulevard Garage","owned":false,"how":"reward","area":"La Perle, Vice City","spots":1,"get":"Chapter 3: code 92665 from Vanessa's laptop"},{"id":"6a1e2fa5","name":"Southside Storage","owned":false,"how":"reward","area":"Salton, Vice City","spots":1,"get":"Find all 5 1010 murals"},{"id":"242f09fb","name":"Domestic Timbers (likely)","owned":true,"how":"reward","area":"Balsero, Vice City","spots":1,"get":"Randy's Wish List (after Randy's missions)"},{"id":"ba1ca319","name":"Garage #8","owned":false,"how":"unknown","area":"","spots":1,"get":"Seen only after Randy's mission Dale Mamba"},{"id":"3bb3ec12","name":"Garage #10","owned":false,"how":"unknown","area":"","spots":1,"get":""},{"id":"1d285cdb","name":"Ocean Beach Garage","owned":false,"how":"unknown","area":"Ocean Beach, Vice Beach","spots":2,"get":""}]},{"src":"upgrades","inv":0,"idx":0,"kind":"upgrades","name":"Car upgrades: Turbo, Transmission, Nitrous","value":20,"max":39,"cars":[{"key":"c313c4af","name":"Gallivanter Baller ST-D","garage":1,"place":"Port Gellhorn Station Garage","plate":"DEMO 001","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"ac6a97cd","name":"'72 Declasse Tulip","garage":2,"place":"Thompson Court Garage","plate":"DEMO 002","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"eb73638f","name":"Pegassi Toros","garage":2,"place":"Thompson Court Garage","plate":"DEMO 003","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"7d2fa6e4","name":"Pegassi Vitello","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 004","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"bb543995","name":"Dinka Chavos XS","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 005","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"f45103c8","name":"'85 Dinka Blista","garage":1,"place":"Domestic Timbers (likely)","plate":"DEMO 006","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"68a6655d","name":"Truffade Thrax","garage":1,"place":"7th Avenue Garage","plate":"DEMO 007","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"4de388af","name":"Granforma Zorrusso","garage":1,"place":"Vela Rota Drive Garage","plate":"DEMO 008","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"177da9b7","name":"Progen Emerus","garage":1,"place":"Persistence Road Garage","plate":"DEMO 009","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"8b54c13c","name":"'92 Willard Grouse","garage":1,"place":"Wyatt Motors","plate":"DEMO 010","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"9a445ab4","name":"Pegassi Tempesta","garage":1,"place":"Bonita Court Garage","plate":"DEMO 011","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"bec48521","name":"Grotti Carbonizzare","garage":1,"place":"Atlantic Court Garage","plate":"DEMO 012","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"3f9f79e7","name":"Vapid Caracara 4x4","garage":1,"place":"Store n' Bolt","plate":"DEMO 013","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]}]},{src:'profile',inv:0,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-25},{src:'profile',inv:1,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-49.87},{src:'health',inv:0,idx:0,kind:'health',name:'Lucia’s health',value:130,max:240},{src:'armour',inv:0,idx:0,kind:'armour',name:'Lucia’s body armor',value:0,max:150},{src:'armour',inv:1,idx:0,kind:'armour',name:'Jason’s body armor',value:150,max:150},{src:'focus',inv:0,idx:0,kind:'focus',name:'Lucia’s Focus meter',value:50,max:100},{src:'focus',inv:1,idx:0,kind:'focus',name:'Jason’s Focus meter',value:100,max:100},{src:'relationship',inv:0,idx:0,kind:'relationship',name:'Jason & Lucia relationship',value:50,max:100,level:1},{src:'record',inv:0,idx:0,kind:'record',name:'Death & arrest record cleared',value:0,max:1,deaths:10,arrests:2},{src:'clean',inv:0,idx:0,kind:'clean',name:'Scars & grime removed',value:0,max:1,marks:12,dirt:752},{src:'collect',inv:0,idx:0,kind:'collect',name:'Collectibles found',value:44,max:1607},{src:'carfix',inv:0,idx:0,kind:'carfix',name:'Added cars: garage and spot repaired',value:0,max:1,cars:1},{src:'car',inv:0,idx:2,kind:'car',name:'Cheetah 2',model:'cheetah2',value:0,max:1,rec:true},{src:'car',inv:0,idx:7,kind:'car',name:'Emerus',model:'emerus',value:1,max:1,rec:true},{src:'car',inv:0,idx:19,kind:'car',name:'Thrax',model:'thrax',value:0,max:1,rec:true},{src:'car',inv:0,idx:20,kind:'car',name:'Toros',model:'toros',value:0,max:1,rec:true},{src:'phone',inv:0,idx:0,kind:'phonecars',name:'Vehicles for the phone list',value:35,max:40,rows:35,cars:33,pending:2,roomRows:5,roomCars:7,rule:'rows',room:5,why:null,itemsNow:5786,itemsMax:5832,itemsOver:false,placement:'personal',placementTrial:false},{src:'gunkit',inv:0,idx:0,kind:'gunkits',name:'Lucia’s weapon parts & finishes',value:14,max:120},{src:'gunkit',inv:1,idx:0,kind:'gunkits',name:'Jason’s weapon parts & finishes',value:12,max:120},{src:'preset',inv:0,idx:0,kind:'presets',name:'Lucia’s saved outfits',value:15,max:17,free:2,freeByKind:{set:0,activity:2}},{src:'preset',inv:1,idx:0,kind:'presets',name:'Jason’s saved outfits',value:16,max:16,free:0,freeByKind:{set:1,activity:0}},{src:'outfitwear',inv:0,idx:0,kind:'outfitwear',name:'Lucia’s outfit worn',value:0,max:1},{src:'outfitwear',inv:1,idx:0,kind:'outfitwear',name:'Jason’s outfit worn',value:0,max:1},{src:'garment',inv:0,idx:0,kind:'garments',name:'Lucia’s more clothing',value:1,max:17,first:2060,trials:15},{src:'garment',inv:1,idx:0,kind:'garments',name:'Jason’s more clothing',value:0,max:10,first:1971,trials:7},{inv:0,idx:329,kind:'bank',value:5000},{inv:0,idx:303,kind:'cash',value:20000},{inv:1,idx:303,kind:'cash',value:12500},{inv:0,idx:332,kind:'other',value:5000}],ledger:{amount:-30000,balance:5000},modified:false,changes:[]},
    {file:'sdimg_SAVEDATASARC0002',title:'PPSA01547',region:'NA / EU',subtitle:'Back to the Coast',revision:'99',items:[{src:'variants',inv:0,idx:0,kind:'variants',name:'Weapon variants shown in game',value:0,max:1,hidden:12,owned:40,unlisted:0},{src:'trophyset',inv:0,idx:0,kind:'trophyset',name:'Achievements',value:31,max:54},{src:'trophyset',inv:0,idx:1,kind:'trophyset',name:'Action awards',value:9,max:16},{src:'trophyset',inv:0,idx:2,kind:'trophyset',name:'Cheat unlocks',value:30,max:62},{src:'trophyset',inv:0,idx:3,kind:'trophyset',name:'Challenge set 1',value:10,max:10},{src:'trophyset',inv:0,idx:4,kind:'trophyset',name:'Challenge set 2',value:4,max:10},{src:'outfit',inv:0,idx:0,kind:'outfit',name:'Outfit 1',item:'1f3c29c6',value:0,max:1},{src:'outfit',inv:0,idx:1,kind:'outfit',name:'Outfit 2',item:'00875c50',value:1,max:1},{src:'outfit',inv:0,idx:2,kind:'outfit',name:'Outfit 3',item:'f559ff05',value:0,max:1},{src:'outfit',inv:1,idx:0,kind:'outfit',name:'Outfit 1',item:'e77a393f',value:0,max:1},{inv:0,idx:329,kind:'bank',value:3200},{inv:0,idx:303,kind:'cash',value:8400},{inv:0,idx:330,kind:'savings',value:7000,max:999999999},{src:'skill',inv:0,idx:0,kind:'skill',name:'Health',value:65,max:100},{inv:0,idx:40,kind:'ammo',name:'Pistol',value:81,max:100},{inv:1,idx:41,kind:'ammo',name:'Rifle',value:300,max:300}],ledger:null,swappedFrom:{user:'Friend_99',subtitle:'(Autosave) Back to the Coast',file:'memory.dat',progress:99.6},modified:true,changes:[{kind:'swap',from:0,to:1}]}
  ];
  function base(level = 'edit') {
    const n = ['connect','pair','download','edit','upload'].indexOf(level);
    return {version:'0.1.0-demo',phone:{available:true,on:false,seen:0},news:{phone:false},console:n > 0 ? {...consoleData} : null,paired:n > 1,network:{ok:true,proxy:false},hasSession:n > 2,exportDir:n > 2 ? 'C:\\Users\\demo\\Documents\\GTA VI Saves\\2026-11-28 16-26 - Player' : null,user:n > 2 ? {id:'demo',name:'Player'} : null,title:'PPSA01547',readyToUpload:n > 3,slots:n > 2 ? JSON.parse(JSON.stringify(slots)) : [],garlic:{hasKey:true,login:{status:null}},limits:{mode:'limited',limit:20,used:8,left:12},accounts:n > 2 ? [{entryId:1,owner:'demo',name:'Player',saved:1795643199,downloaded:true},{entryId:2,owner:'friend',name:'Friend_99',saved:1795409000,downloaded:false},{entryId:null,owner:'newbie',name:'NewUser',saved:0,downloaded:false,noSave:true,new:true}] : [],job:{id:1,kind:'',status:'idle',stage:'',needPower:false,progress:null,hint:null,error:null,log:[]}};
  }
  function stageState(kind, stage) {
    const s = base({pair:'pair',download:'download',patch:'edit',upload:'upload'}[kind]);
    Object.assign(s.job,{kind,stage,status:'running',started:Math.floor(Date.now() / 1000) - 75,log:[{t:1795400000,m:`[demo] ${kind}: ${stage}`}]});
    if (stage === 'need_power') s.job.needPower = true;
    if (['downloading','transferring'].includes(stage)) s.job.progress = {files:2,total:5};
    // 0.3.3, the GarlicSaves wait (job.garlicJob) as the engine reports it: a quick decrypt and a quick encrypt
    const now = Math.floor(Date.now() / 1000);
    if (stage === 'decrypting') Object.assign(s.job,{progress:{done:0,total:2,percent:0},garlicJob:{op:'decrypt',since:now - 9,step:'work',n:1,of:2,stepSince:now - 2,backup:null}});
    if (stage === 'encrypting') s.job.garlicJob = {op:'encrypt',since:now - 14,step:'fetch',n:null,of:null,stepSince:now - 6,backup:null};
    if (['paired','ready','ready_to_upload','uploaded'].includes(stage)) {
      s.job.status = 'done';
      if (stage === 'paired') s.paired = true;
      if (stage === 'ready') Object.assign(s,{hasSession:true,slots:JSON.parse(JSON.stringify(slots)),user:{id:'demo',name:'Player'}});
      if (stage === 'ready_to_upload') s.readyToUpload = true;
      if (stage === 'uploaded') s.readyToUpload = false;
    }
    return s;
  }
  const scenarios = ['offline','quit_done','quit_busy','connect','empty','network','unchecked','pair','subnet_connect','download','subnet_download','edit','empty_slots','upload','subnet_upload','subnet_unknown','subnet_waiting','subnet_retry'].map(id=>({id,type:'screen'}));
  for (const [kind,list] of Object.entries(stages)) for (const stage of list) scenarios.push({id:stage,type:'stage',kind});
  scenarios.push({id:'hint',type:'screen'},{id:'garlic_wait',type:'screen'},{id:'unknown_progress',type:'screen'},{id:'restore',type:'screen'},{id:'choose',type:'screen'},{id:'login',type:'screen'},{id:'key_connect',type:'screen'},{id:'key_wait',type:'screen'},{id:'key_error',type:'screen'},{id:'key_ready',type:'screen'},{id:'saves_none',type:'screen'},{id:'saves_off',type:'screen'},{id:'saves_free',type:'screen'},{id:'saves_off_free',type:'screen'},{id:'no_limits',type:'screen'},{id:'no_ipv6',type:'screen'},{id:'history',type:'screen'},{id:'upload_changed_none',type:'screen'},{id:'account_error',type:'screen'},{id:'garlic_slow',type:'screen'},{id:'garlic_backup',type:'screen'});
  // 0.4.0 catalog scenes: the phone list (room 5; full), a weapon's parts & finish, saved outfits, clothes by name, a list
  // that could not be read, a user build with nothing released yet, the owner's Test mode (on; the Tools page), About &
  // credits, and the Done page after vehicles went to the phone list
  scenarios.push(...['vehicles','vehicles_full','weapon_kit','outfit_presets','clothing_names','catalog_error','user_locked','test_mode','test_mode_tool','about','done_phone'].map(id=>({id,type:'screen'})));
  for (const code of errors) scenarios.push({id:`error:${code}`,type:'error',code});
  // Fixtures for the History and Health check pages (the real app asks /api/history and /api/diagnose).
  // The first two lines are as the user build under Astra XO writes them (0.3.2): paid (the upload used a save) and notOwn
  // (files that were not the PS5's own, with no edit made here); the older three have neither and show as before.
  function history() {
    return {items:[
      {t:1795812400,console:'PS5 · Living Room',host:'192.168.1.20',account:'Player',owner:'demo',restored:false,paid:true,notOwn:['sdimg_SAVEDATASARC0003'],slots:[]},
      {t:1795790000,console:'PS5 · Living Room',host:'192.168.1.20',account:'Player',owner:'demo',restored:false,paid:true,notOwn:[],slots:[{file:'sdimg_SAVEDATASARC0001',subtitle:'Fresh Start',changes:[{kind:'cash',from:12500,to:20000},{kind:'bank',from:5000,to:85000}]}]},
      {t:1795709598,console:'PS5 · Living Room',host:'192.168.1.20',account:'Player',owner:'demo',restored:false,slots:[{file:'sdimg_SAVEDATASARC0001',subtitle:'Fresh Start',changes:[{kind:'bank',from:5000,to:999999999},{kind:'savings',from:7000,to:999999999},{kind:'cash',from:8400,to:20000},{kind:'skill',from:65,to:100}]}]},
      {t:1795643199,console:'PS5 · Living Room',host:'192.168.1.20',account:'Friend_99',owner:'friend',restored:false,slots:[{file:'sdimg_sce_sdmemory',subtitle:'(Autosave) Back to the Coast',changes:[{kind:'bank',from:3200,to:4000000}]}]},
      {t:1795409000,console:'PS5 · Living Room',host:'192.168.1.20',account:'Player',owner:'demo',restored:true,slots:[]}
    ]};
  }
  function health() {
    return {t:1795400000,checks:[
      {id:'internet',title:'Internet and GarlicSaves',status:'ok',detail:'garlicsaves.com answers',fix:''},
      {id:'key',title:'GarlicSaves key',status:'ok',detail:'Personal key saved on this PC',fix:''},
      {id:'console',title:'PS5 answers on the network',status:'ok',detail:'PS5 · Living Room answers at 192.168.1.20',fix:''},
      {id:'paired',title:'Paired with this PS5',status:'ok',detail:'Pairing saved',fix:''},
      {id:'network',title:'Same network as the PS5',status:'ok',detail:'This PC and the PS5 share a network',fix:''},
      {id:'apps',title:'No other PS5 transfer app open',status:'warn',detail:'NinjaSaves is open',fix:'Close NinjaSaves before you download or upload: it uses the same PS5 transfer connection.'},
      {id:'disk',title:'Free disk space',status:'ok',detail:'1044 GB free',fix:''},
      {id:'app',title:'App',status:'info',detail:'Version 0.1.0-demo',fix:''}
    ]};
  }
  // Save Swap list: decrypted saves on this PC from any PS5 user (the real app asks /api/swap_sources).
  function swapSources() {
    return {items:[
      {id:'demo-swap-1',title:'PPSA38500',region:'AU / NZ',user:'Friend_99',subtitle:'(Autosave) Back to the Coast',file:'memory.dat',where:'20261128-162559',saved:1795643199,progress:99.6,gameSaved:1795642000},
      {id:'demo-swap-2',title:'PPSA01547',region:'NA / EU',user:'Friend_99',subtitle:'Back to the Coast',file:'SARC0002',where:'20261128-162559',saved:1795640000,progress:66,gameSaved:1795630000},
      {id:'demo-swap-3',title:'PPSA01547',region:'NA / EU',user:'Player',subtitle:'Fresh Start',file:'SARC0001',where:'20261127-110315',saved:1795409000,progress:3.4,gameSaved:1795400000}
    ]};
  }
  // ---- 0.4.0 catalog (notes\contract-0.4.0.md): the engine's answers for this demo save. Names, makers, classes, picture
  // stems and credit labels are engine\neon's own; the pictures themselves come from the engine's /pic route, so the demo
  // opened as a file shows the drawn class icons instead.
  const CATALOG = {ok:true,version:'f02b157f',vehicles:194,weapons:114,garments:2699,presets:50};
  const ALL = {phonecars:true,gunkits:true,presets:true,outfitwear:true,garments:true,gunrows:false};
  const NONE = {phonecars:false,gunkits:false,presets:false,outfitwear:false,garments:false,gunrows:false};
  // The policy as public_state sends it: 'user' = a user build once every kind passed its PS5 test (trials still locked),
  // 'locked' = nothing released yet (the first 0.4.0 for users), 'owner' = the owner build, Test mode off or on.
  function policyFor(kind = 'user') {
    const p = {owner:false,testMode:{available:false,on:false,account:true},release:{...ALL},trials:false,phone:{rule:'rows',maxCars:40,maxRows:40},items:{rule:'new',max:5832},presetKinds:['activity'],bodySets:false};
    if (kind === 'locked') Object.assign(p,{release:{...NONE},presetKinds:[]});
    if (kind === 'owner' || kind === 'test') Object.assign(p,{owner:true,testMode:{available:true,on:false,account:true}});
    return kind === 'test' ? testPolicy(p, true) : p;
  }
  // What the owner's Test mode turns on for his own PS5 user (and off again: the owner build follows tested.json then).
  function testPolicy(p, on) {
    const q = JSON.parse(JSON.stringify(p || policyFor('owner')));
    if (!q.testMode?.available) return q;
    if (on) return Object.assign(q,{testMode:{...q.testMode,on:true},release:{...ALL,gunrows:true},trials:true,phone:{rule:'cars',maxCars:40,maxRows:null},items:{rule:'warn',max:5832},presetKinds:['set','activity']});
    return Object.assign(policyFor('owner'),{testMode:{...q.testMode,on:false}});
  }
  // The phone list (neon_vehicles.phone_state under the policy): 35 rows / 33 cars, room 5; full: 40 rows; Test mode
  // counts cars (room 7) with no Items ceiling.
  function phoneFor(scene, policy) {
    const full = scene === 'vehicles_full', rows = full ? 40 : 35, cars = full ? 38 : 33, released = !!policy?.release?.phonecars;
    const rule = policy?.phone?.rule === 'cars' ? 'cars' : 'rows', max = policy?.items?.rule === 'warn' ? null : 5832, now = 5786;
    const list = 40 - (rule === 'cars' ? cars : rows), room = released ? Math.max(0, Math.min(list, max === null ? list : max - now)) : 0;
    return {released,rows,cars,pending:rows - cars,orphans:0,limit:40,rule,room,why:released && !room ? (list <= 0 ? 'full' : 'items') : null,
      itemsNow:now,itemsMax:max,itemsTested:5832,itemsOver:false,street:true,placement:'personal',placementTrial:false};
  }
  const V = (id,name,maker,cls,clsData,group,pic,credit,trial,garage) => ({id,name,maker,cls,clsData,group,pic,credit,trial,flags:trial ? [trial] : [],garage});
  const VEHICLES = [
    V('akane','Declasse Akane','Declasse','compact','Compact','Cars','akane','via GTA Wiki',null,null),
    V('avarus','LCC Avarus','LCC','motorcycle','Motorcycle','Bikes','avarus','via GTA Wiki',null,null),
    V('alvinov1','Principe Alvino V1','Principe','motorcycle','Motorcycle','Bikes','alvinov1','via GTA Wiki',null,null),
    V('buccaneer',"'65 Albany Buccaneer",'Albany','muscle','Muscle','Cars','buccaneer','via XenoKing',null,null),
    V('montagne_police','Vapid Montagne (police)','Vapid','emergency','Police','Police','montagne_police','via GTA Wiki','police',null),
    V('chino',"'65 Dundreary Chino",'Dundreary','muscle','Muscle','Cars','chino','via GTA Wiki','shared',null),
    V('cheetah2',"'95 Grotti Cheetah",'Grotti','sportsclassic','Sports classic','Cars','cheetah2','via XenoKing','shared',2),
    V('comet7','Pfister Comet S2','Pfister','sports','Sports','Cars','comet7','via GTA Wiki','shared',3),
    V('thrax','Truffade Thrax','Truffade','super','Super','Cars','thrax','via GTA Wiki','shared',19),
    V('toros','Pegassi Toros','Pegassi','suv','SUV','Cars','toros','via GTA Wiki','shared',20),
    V('baller8','Gallivanter Baller ST-D','Gallivanter','suv','SUV','Cars','baller8','via GTA Wiki','shared',0),
    V('emerus','Progen Emerus','Progen','super','Super','Cars','emerus','via XenoKing','shared',7),
    V('dodo','Mammoth Dodo','Mammoth','plane','Plane','Aircraft','dodo','via GTA Wiki','aircraft',null),
    V('polmav','Buckingham Police Maverick','Buckingham','helicopter','Helicopter','Aircraft','polmav','via GTA Wiki','aircraft',29),
    V('riot','Brute Police Riot','Brute','emergency','Emergency','Emergency','riot','via XenoKing','police',26),
    V('pulsebike','Pulsebike',null,'motorcycle','Motorcycle','Bikes',null,null,null,null)
  ];
  const GARAGE = [{i:2,model:'cheetah2',id:'cheetah2',name:"'95 Grotti Cheetah",pic:'cheetah2',credit:'via XenoKing'},{i:7,model:'emerus',id:'emerus',name:'Progen Emerus',pic:'emerus',credit:'via XenoKing'},
    {i:19,model:'thrax',id:'thrax',name:'Truffade Thrax',pic:'thrax',credit:'via GTA Wiki'},{i:20,model:'toros',id:'toros',name:'Pegassi Toros',pic:'toros',credit:'via GTA Wiki'}];
  function vehicles(scene, policy) {
    const phone = phoneFor(scene, policy), owned = new Set(['emerus']);
    const items = phone.released ? VEHICLES.map(v=>({...v,flags:[...v.flags],owned:owned.has(v.id),locked:!!v.trial && !owned.has(v.id) && !policy?.trials})) : [];
    const n = {};
    for (const v of items) n[v.cls] = (n[v.cls] || 0) + 1;
    return {kind:'vehicles',ok:true,version:CATALOG.version,phone,classes:Object.entries(n),items,garage:GARAGE.map(g=>({...g}))};
  }
  const P = (slot,name,stock,options) => ({slot,name,stock,options:options.map(([id,n,trial])=>({id,name:n,trial:!!trial}))});
  const F = (id,name,trial,game,owned,worn) => ({id,name,owned:!!owned,worn:!!worn,trial:!!trial,game:!!game});
  const W = o => ({variant:null,kindData:null,pic:null,credit:null,owned:false,gun:null,kit:'game',kitTrial:false,kitOk:true,addable:false,parts:[],finishes:[],...o});
  const WEAPONS = [[   // Lucia: her six 'gun' rows, and weapons only the catalog has (built from their stock kit)
    W({id:'pistol_military_default',name:'Girardi ES9',kind:'pistol',kindData:'Pistol',owned:true,gun:'gun:0:0',finishes:[F('f823d5f4','Quarter Mile ES9',true,true),F('026f10c5','Sand Storm ES9',false,true,true)]}),
    W({id:'pistol_polymer_default',name:'Klose K17',kind:'pistol',kindData:'Pistol',gun:'gun:0:1',addable:true,parts:[P('8a374cc4','Magazine','fa32dec2',[['d65eec71','Long']])],finishes:[F('97e22c2f','PTT Youngin$ K17',true,true)]}),
    W({id:'autorifle_assault_default',name:'Kozlov KZ-59',kind:'assault',kindData:'Assault rifle',pic:'autorifle_assault_default',credit:'(c) GTABase.com',gun:'gun:0:2',addable:true,
      parts:[P('fa402287','Barrel','aaed2f06',[['993f8bab','Regular 2'],['0671660d','Regular 3']]),P('39adfa62','Muzzle','68f95d4f',[['bf1579ad','Suppressor'],['af9edac0','Suppressor 2',true]]),P('5d7ce839','Optic',null,[['06f68de5','Holo'],['18c1b17b','Holo 2']])],
      finishes:[F('2c65966e',"Pete's KZ-59",false,true),F('ec0bdc6a','Drug Mule KZ-59',true,false)]}),
    W({id:'launched_rpg_default',name:'Hauners H-AT',kind:'launcher',kindData:'Launcher',pic:'launched_rpg_default',credit:'(c) GTABase.com',gun:'gun:0:3',kit:'editor',kitTrial:true,addable:true}),
    W({id:'thrown_grenade_default',name:'Frag Grenade',kind:'thrown',kindData:'Thrown',pic:'thrown_grenade_default',credit:'(c) GTABase.com',gun:'gun:0:4',kit:null,kitOk:false}),
    W({id:'melee_machete_default',name:'Machete',kind:'melee',kindData:'Melee',gun:'gun:0:5',kit:'seen',addable:true}),
    W({id:'pistol_tactical_default',name:'Schlamm DRX',kind:'pistol',kindData:'Pistol',pic:'pistol_tactical_default',credit:'(c) GTABase.com',addable:true,
      parts:[P('b4e331e4','Accessory',null,[['e9b02634','Flash'],['d87983c7','Flash 2']]),P('567ab941','Magazine','54b980cf',[['d1e4afc3','Extended'],['5c94611c','Long']])],finishes:[F('20f85842','Rogue Alpha DRX',true,true)]}),
    W({id:'autorifle_carbine_default',name:'Duke 556',kind:'assault',kindData:'Assault rifle',addable:true,parts:[P('d63df56e','Barrel','276d19eb',[['eda1a655','Regular 2'],['3bf0c2f2','Regular 3']])],finishes:[F('2d4b3165',"Raul's CQB 556",true,true),F('00e292b5','GRX 556',true,true)]}),
    W({id:'melee_golfclub_default',name:'Golf Club',variant:'Iron',kind:'melee',kindData:'Melee',pic:'melee_golfclub_default',credit:'(c) GTABase.com',kit:null,kitOk:false}),
    W({id:'sports_golf_putter_default',name:'Golf Club',variant:'Putter',kind:'sports',kindData:'Sports',kit:null,kitOk:false})
  ], [                 // Jason
    W({id:'pistol_civilian_default',name:'Scorpio Nipper .38',kind:'pistol',kindData:'Pistol',owned:true,gun:'gun:1:0',finishes:[F('b1ac303b','Assassin Nipper .38',false,true,true,true),F('e467d276','Turnt Nipper .38',false,false,true),F('f71dd6de','Low Point Nipper .38',true,false)]}),
    W({id:'shotgun_pumpaction_default',name:'Fortune & Son Moreland 850',kind:'shotgun',kindData:'Shotgun',gun:'gun:1:1',addable:true,finishes:[F('a0bb0fa6','Gutterball Moreland 850',true,true)]}),
    W({id:'sniper_heavy_default',name:'Fairview FF-50',kind:'sniper',kindData:'Sniper rifle',gun:'gun:1:2',addable:true,parts:[P('f169c2c6','Muzzle','449bb9d2',[['565d5d55','Regular 2'],['5af60acd','Suppressor']]),P('ad6b960d','Sight',null,[['11d93ed2','Regular']])],finishes:[F('811509a3','Island Poacher FF-50',true,true)]}),
    W({id:'thrown_molotov_default',name:'Molotov',kind:'thrown',kindData:'Thrown',pic:'thrown_molotov_default',credit:'(c) GTABase.com',gun:'gun:1:3',kit:null,kitOk:false}),
    W({id:'revolver_long_default',name:'Hawk & Little Morgan',kind:'revolver',kindData:'Revolver',addable:true,parts:[P('f7fbd35c','Barrel','3f69a34e',[['0574a516','Heavy']])]}),
    W({id:'pistol_tactical_default',name:'Schlamm DRX',kind:'pistol',kindData:'Pistol',pic:'pistol_tactical_default',credit:'(c) GTABase.com',addable:true,
      parts:[P('b4e331e4','Accessory',null,[['e9b02634','Flash'],['d87983c7','Flash 2']])],finishes:[F('fa45f3cf','The Patriarch DRX',true,false)]})
  ]];
  function weapons(inv, policy) {
    const kits = !!policy?.release?.gunkits;
    const items = (WEAPONS[inv] || []).map(w=>({...w,parts:kits && !w.owned ? w.parts.map(s=>({...s,options:s.options.map(o=>({...o}))})) : [],finishes:kits && (w.owned || w.kit) ? w.finishes.map(f=>({...f})) : [],addable:kits && w.addable && !w.owned,locked:!!w.kitTrial && !policy?.trials}));
    return {kind:'weapons',ok:true,version:CATALOG.version,inv,kits,why:null,items};
  }
  const O = (i,name,detail,pieces,trial,have) => ({i,name,detail,pieces,bodySet:false,have:!!have,slot:null,trial:trial ? 'outfit' : null});
  const OUTFITS = [[O(3,'Diving gear','Mask, tank, vest, lamp, swimsuit and flippers',6,true),O(5,'Workout','Sports bra, sports bottoms and sneakers',3,false),O(6,'Beach','Sports swimsuit, wrap shades and flip-flops',3,true),O(17,'Crop top and cargo pants',null,4,false,true),O(22,null,'7 garments',7,true)],
    [O(32,'T-shirt and track shorts',null,3,true),O(38,'Tank top and jeans','With sneakers, bandana and shades',6,true),O(45,'T-shirt and cargo shorts',null,6,true)]];
  function outfits(inv, scene, policy) {
    if (!policy?.release?.presets) throw {code:'not_released'};
    const kinds = policy.presetKinds || [], free = inv === 0 ? ['85cfe63f','d7dcbfc1'].map(slot=>({slot,kind:'activity'})).filter(x=>kinds.includes(x.kind)) : kinds.includes('set') ? [{slot:'13cbed55',kind:'set'}] : [];
    const worn = scene === 'outfit_presets' && inv === 0 ? 1 : 0;
    return {kind:'outfits',ok:true,version:CATALOG.version,inv,room:free.length,free,active:'9d26590d',preferred:worn ? '85cfe63f' : '9d26590d',main:'9d26590d',outfitwear:worn,
      items:(OUTFITS[inv] || []).map(o=>({...o,locked:!!o.trial && !policy.trials}))};
  }
  function catalog(kind, inv, scene, policy) {
    const p = policy || policyFor('user');
    if (scene === 'catalog_error' && kind === 'weapons') throw {code:'catalog_missing'};
    if (kind === 'vehicles') { const v = vehicles(scene, p); (v.items || []).forEach((x,k)=>{ x.own = x.owned && k % 5 !== 4 ? [{k:'0000a1b2',plate:'BOB RU',rim:'rim_street_002',paint:null,mods:{}},{k:'0000c3d4',plate:'HRP RB9',rim:'rim_street_003',paint:null,mods:{}}].slice(0, k % 2 + 1) : []; x.studio = {rim:k % 5 === 4 ? null : 'rim_street_00' + (k % 6 + 1),paints:k % 3 ? ['a1b2c301','a1b2c302','a1b2c303','a1b2c304'].slice(0, k % 4 + 1) : [],paintNow:null,mods:k % 2 ? {} : {'Spoiler':{now:null,opts:[['5f0a0001','furia_spoiler_histr_12','Spoiler 12'],['5f0a0002','furia_spoiler_histr_30','Spoiler 30']],pics:['furia_spoiler_histr_12','furia_spoiler_histr_30'],spots:{'furia_spoiler_histr_12':[62,24,84,38]}},'Splitter':{now:'5f0a0011',opts:[['5f0a0011','furia_splitter_histr_03','Splitter 3'],['5f0a0012','furia_splitter_histr_21','Splitter 21']],pics:['furia_splitter_histr_03','furia_splitter_histr_21']},'Roof Attachments':{now:null,opts:[['5f0a0021','furia_roof_att_offr_mnt_02','Roof rack 2']],pics:[]}},car:k % 4 === 3 ? null : [{pic:'buffalo',w:[56.2,61.9],b:[4.5,25.2,95.8,74.8],w2:[14.2,45.9],d:17.1,body:true,rf:[51.5,55.8,61.0,68.0],rr:[11.0,40.8,17.5,51.0]},{pic:'akane',w:[52.9,67.7],b:[4.2,19.0,95.8,81.2],w2:[11.1,50.4],d:17.2,body:true,rf:[48.2,61.5,57.5,73.8],rr:[8.0,45.2,14.2,55.5]},{pic:'sultan',w:[46.0,73.5],b:[8.2,30.0,81.8,84.2],w2:[75.0,54.5],d:11.8},{pic:'dominator',w:[55.0,65.2],b:[9.8,30.5,83.2,78.5],w2:[77.2,54.2],d:4.8},{pic:'bison',w:[43.8,72.8],b:[11.0,31.0,82.5,80.2],w2:[75.0,52.5],d:11.8}][k % 5]}; }); const own = (v.items || []).filter(x=>x.id !== 'pulsebike'), where = ['garage','personal','garage','pool','exclusive','garage','impound'];
      v.mine = own.slice(0, 14).map((x,k)=>({g:String(9007199254740000 + k * 7),id:x.id,name:x.name,where:where[k % where.length],garage:where[k % where.length] === 'garage' ? 'Vinewood house' : null,plate:k % 3 === 2 ? '' : ['BOB RU','HRP RB9','LUC 22','JSN 7','VC 101'][k % 5],pending:k === 9,k:x.own?.[0]?.k || '',swap:k !== 6,last:where[k % where.length] === 'personal',spot:where[k % where.length] === 'garage'}));
      v.replace = true; return v; }   // Car Studio (demo); Your cars and Replace (demo)
    if (kind === 'weapons') return weapons(inv === 1 ? 1 : 0, p);
    if (kind === 'outfits') return outfits(inv === 1 ? 1 : 0, scene, p);
    throw {code:'bad_kind'};
  }
  // /api/wardrobe_list: today's pieces (category and number); with the catalog, also names, groups, style, colour and
  // cut, and from 'first' on the Neon Tide garments the 0.3.x list lacks (a few never seen in a save: trial).
  const WARD_TYPES = {0:[['Sneakers','shoes','shoessneakers_fr1','Shoes',5,4,null],['Crop top','tops','topscrop_fr1','Tops',4,5,'cropped, short sleeves'],['Cargo pants','bottoms','bottomscargo_fr1','Bottoms',3,4,'mid waist'],['Baseball cap','headwear','hatcapcasual_fr1','Hats & headwear',4,3,null],['Aviators','glasses','glassesaviator_fr1','Eyewear',2,4,null],['Hoodie','outerwear','jackethoodie_fr1','Outer layer',3,4,'loose fit'],['Bikini top','underwear','swimtopbikini_fr1','Other',2,5,null],[null,'jewellery','jewelearrings_fr1','Accessories',2,3,null]],
    1:[['Sneakers','shoes','shoessneakers_mr1','Shoes',4,4,null],['T-shirt','tops','tshirtcrewneck_mr1','Tops',5,4,'regular fit'],['Track shorts','bottoms','shortstrack_mr1','Bottoms',3,4,null],['Bandana','headwear','bandanapirate_mr1','Hats & headwear',2,4,null],['Wrap shades','glasses','glasseswrap_mr1','Eyewear',2,3,null],[null,'other','misc_mr1','Other',2,3,null]]};
  const WARD_EXTRAS = {0:[['Sun hat','headwear','hatsun_fr1',false],['Cap','headwear','hatcapcasual_fr1_004',false],['Flip-flops','shoes','shoesflipflop_fr1',true],['Leggings','bottoms','leggings_fr1',true],['Tank top','tops','toptank_fr1',false]],
    1:[['Swim shorts','bottoms','shortsswim_mr1',true],['Hiking boots','shoes','bootshiking_mr1',false]]};
  function wardrobe(n, state) {
    const items = (state?.slots || []).flatMap(s=>s.items || []);
    if (!state?.catalog?.ok) {    // today's list: no names
      const cats = ['Tops','Bottoms','Shoes','Hats & headwear','Eyewear','Outer layer','Accessories','Other'], lab = {'Tops':'Top','Bottoms':'Bottoms','Shoes':'Shoes','Hats & headwear':'Headwear','Eyewear':'Eyewear','Outer layer':'Outer layer','Accessories':'Accessory','Other':'Piece'}, c = {};
      return Array.from({length:180},(_,i)=>{ const cat = cats[i % cats.length]; c[cat] = (c[cat] || 0) + 1; return {i, cat, label:`${lab[cat]} ${String(c[cat]).padStart(4,'0')}`, owned:i % 7 === 0}; });
    }
    const first = items.find(i=>i.kind === 'garments' && i.inv === n)?.first ?? items.find(i=>i.kind === 'wardrobe' && i.inv === n)?.max ?? 2060;
    const out = [], c = {};
    let i = 0;
    for (const [name, group, code, cat, styles, colours, cut] of WARD_TYPES[n] || []) for (let s = 1; s <= styles; s++) for (let k = 1; k <= colours; k++) {
      c[cat] = (c[cat] || 0) + 1;
      out.push({i, cat, label:`${cat} ${String(c[cat]).padStart(4,'0')}`, owned:i % 6 === 0, name, group, style:s, colour:k, cut, code:`${code}_${String(s).padStart(3,'0')}_${String(k).padStart(3,'0')}`, item:(0x5fad1b6c + i * 7919 >>> 0).toString(16).padStart(8,'0'), trial:false, pic:name === 'Sneakers' ? `${code}_${String(s).padStart(3,'0')}` : null});
      i++;
    }
    (WARD_EXTRAS[n] || []).forEach(([name, group, code, trial], k)=>out.push({i:first + k, cat:'Other', label:`Piece ${String(k + 1).padStart(4,'0')}`, owned:n === 0 && k === 0, name, group, style:k + 1, colour:2, cut:null, code:`${code}_00${k + 1}_002`, item:(0x1e2f0834 + k * 104729 >>> 0).toString(16).padStart(8,'0'), trial}));
    return out;
  }
  // The rows the engine sends for the kinds the policy releases (public_state leaves out the others), with the phone
  // list's numbers of the scene.
  function withPolicy(s, scene, policy) {
    s.catalog = {...CATALOG}; s.policy = policy;
    const phone = phoneFor(scene, policy), worn = scene === 'outfit_presets';
    for (const slot of s.slots || []) {
      slot.items = slot.items.filter(i=>!['phonecars','gunkits','presets','outfitwear','garments'].includes(i.kind) || policy.release[i.kind]);
      for (const i of slot.items) if (i.kind === 'phonecars') Object.assign(i,{value:phone.rows,max:phone.rows + phone.room,rows:phone.rows,cars:phone.cars,pending:phone.pending,rule:phone.rule,room:phone.room,why:phone.why,itemsMax:phone.itemsMax});
      if (worn) for (const i of slot.items) if (i.kind === 'outfitwear' && i.inv === 0) i.value = 1;   // Lucia wears an outfit this editor put in
      if (policy.presetKinds?.includes('set')) for (const i of slot.items) if (i.kind === 'presets' && i.inv === 1) Object.assign(i,{max:i.value + 1,free:1});
    }
    return s;
  }
  function create(id) {
    const entry = scenarios.find(x=>x.id === id);
    if (!entry) throw new Error(`Unknown demo scenario: ${id}`);
    let s, view = '', tab = '', load = null, picks = null;
    if (entry.type === 'stage') s = stageState(entry.kind,id);
    else if (entry.type === 'error') {
      const code = entry.code;
      const kind = /pair/.test(code) || code === 'console_rejected' ? 'pair' : /upload|^saves_/.test(code) ? 'upload' : /^save_|no_change|tool_failed|^(not_released|trial_not_allowed|catalog_missing|no_credit_page|no_test_account|bad_kind|bad_slot)$/.test(code) ? 'patch' : 'download';   // save_unreadable: Save Swap, a patch job; 0.4.0: the catalog codes come from Prepare
      s = stageState(kind,stages[kind][0]);
      Object.assign(s.job,{status:'error',error:{code,detail:`[demo] ${code}`},needPower:false});
      if (code === 'no_key') s.garlic = {hasKey:false,login:{status:null,code:null,url:null,error:null}};   // the engine's answer to a GarlicSaves call without a key
      if (code === 'upload_changed') s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; });   // only a free upload (nothing edited here) is checked as it goes
    } else {
      s = base(['connect','pair','download','edit','upload'].includes(id) ? id : 'edit');
      if (id === 'empty') s = base('connect');
      if (id === 'quit_busy') s = stageState('upload','transferring');
      if (id === 'network') s.network.ok = false;
      if (id === 'unchecked') s.network = null;
      if (id === 'empty_slots') s.slots = [];
      if (id === 'hint') { s = stageState('upload','waiting_console'); s.job.hint = 'console_has_save'; }
      if (id === 'garlic_wait') { s = stageState('download','connecting'); Object.assign(s.job,{hint:'garlic_wait',waitUntil:Math.round(Date.now() / 1000) + 45}); }
      if (id === 'unknown_progress') { s = stageState('upload','transferring'); s.job.progress = {files:2,total:0}; }
      // after Restore original: no slot is marked edited any more and no swap waits (as job_restore leaves them)
      if (id === 'restore') { s = base('upload'); Object.assign(s.job,{kind:'restore',status:'done',stage:'ready_to_upload'}); s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; }); }
      if (id === 'choose') { s = stageState('download','reading_list'); Object.assign(s.job,{stage:'choose_account',choice:{accounts:[{owner:'demo',name:'Player',saved:1795709598},{owner:'friend',name:'Friend_99',saved:1795643199}],others:[{owner:'newbie',name:'NewUser',new:true}],default:'demo',deadline:1795400000 + 120}}); }
      // GarlicSaves key (0.3.2): no key on this PC (Download, and Connect on a first start), the login waiting for its code to
      // be approved, a login that did not finish, and the key just arrived (the card turns green)
      const noKey = status => ({hasKey:false,login:{status,code:status ? 'WDJB-MJHT' : null,url:'',error:status === 'error' ? 'expired_token' : null}});
      if (id === 'login') { s = base('download'); s.garlic = noKey(null); }
      if (id === 'key_connect') { s = base('connect'); s.garlic = noKey(null); }
      if (id === 'key_wait') { s = base('download'); s.garlic = noKey('pending'); }
      if (id === 'key_error') { s = base('download'); s.garlic = noKey('error'); }
      if (id === 'key_ready') { s = base('download'); s.garlic = {hasKey:true,login:{status:'done',code:null,url:null,error:null}}; }
      // Astra XO save limits on the upload page: none left, switched off, and a free upload (nothing edited) with none left
      if (id === 'saves_none') { s = base('upload'); s.limits = {mode:'limited',limit:20,used:20,left:0}; }
      if (id === 'saves_off') { s = base('upload'); s.limits = {mode:'off',limit:0,used:0,left:0}; }
      if (id === 'saves_free') { s = base('upload'); s.limits = {mode:'limited',limit:20,used:20,left:0}; s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; }); Object.assign(s.job,{kind:'restore',status:'done',stage:'ready_to_upload'}); }
      // 0.3.2: an account that is Off, right after Restore original: only the PS5's own saves can go (the engine refuses
      // anything else with saves_off), and that upload is free
      if (id === 'saves_off_free') { s = base('upload'); s.limits = {mode:'off',limit:0,used:0,left:0}; s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; }); Object.assign(s.job,{kind:'restore',status:'done',stage:'ready_to_upload'}); }
      // The owner's own copy inside Astra XO: no save limits (limits null), so an edited save uploads with no saves line
      if (id === 'no_limits') { s = base('upload'); s.limits = null; s.host = 'astraxo'; }
      // 0.3.2: the PS5 asked for its saves over IPv6 and this PC's adapter for it has no IPv6 address (the upload waits on)
      if (id === 'no_ipv6') { s = stageState('upload','waiting_console'); s.job.hint = 'no_ipv6'; }
      // the History page with the two kinds of line the user build writes (1 save used; changed outside the editor)
      if (id === 'history') { s = base('edit'); view = 'history'; }
      // 0.3.2 merge review: upload_changed for an account with no save left: the changed file cannot go, so Restore original
      // is the one way on (an account that is Off gets the same page)
      if (id === 'upload_changed_none') { s = stageState('upload','preparing'); Object.assign(s.job,{status:'error',error:{code:'upload_changed',detail:'[demo] upload_changed'},needPower:false}); s.limits = {mode:'limited',limit:20,used:20,left:0}; s.slots.forEach(x=>{ x.modified = false; x.changes = []; delete x.swappedFrom; }); }
      // an account's saves did not finish unlocking before a restart: the engine resumes that as an 'account' job
      // (restore_session) and here it failed; the page does not know which account it was, so it offers Choose account
      if (id === 'account_error') { s = base('edit'); Object.assign(s,{user:null,slots:[],readyToUpload:false}); Object.assign(s.job,{kind:'account',status:'error',stage:'decrypting',error:{code:'garlic_busy',detail:'[demo] garlic_busy'}}); }
      // 0.3.3: a GarlicSaves console that sits on "Downloading files..." (2026-12-01), and the backup job that went out then
      if (id === 'garlic_slow' || id === 'garlic_backup') {
        s = stageState('download','decrypting'); const now = Math.floor(Date.now() / 1000); s.job.started = now - 180;
        s.job.garlicJob = id === 'garlic_slow' ? {op:'decrypt',since:now - 99,step:'fetch',n:null,of:null,stepSince:now - 83,backup:null}
          : {op:'decrypt',since:now - 140,step:'work',n:1,of:2,stepSince:now - 4,backup:'sent'};
      }
      // 0.4.0 catalog scenes: the tab they open, the lists they read (as a tab click does) and the picks they start with
      const user = policyFor('user');
      if (['vehicles','vehicles_full','weapon_kit','outfit_presets','clothing_names','catalog_error','about'].includes(id)) s = withPolicy(base('edit'), id, user);
      if (id === 'vehicles') { tab = 'vehicles'; load = [['vehicles',0]]; picks = {veh:['akane','avarus']}; }
      if (id === 'vehicles_full') { tab = 'vehicles'; load = [['vehicles',0]]; }
      if (id === 'weapon_kit') { tab = 'weapons'; load = [['weapons',0]]; picks = {guns:[[0,'autorifle_assault_default',{parts:{fa402287:'993f8bab'},finish:'2c65966e',wear:true}]],kit:[0,'autorifle_assault_default']}; }
      if (id === 'outfit_presets') { tab = 'presets'; load = [['outfits',0]]; picks = {presets:[[0,5,true]]}; }
      if (id === 'clothing_names') { tab = 'wardrobe'; load = [['wardrobe',0]]; picks = {ward:[[0,[1,2,3,2061,2064]]]}; }
      if (id === 'catalog_error') { tab = 'weapons'; load = [['weapons',0]]; }
      if (id === 'about') view = 'about';
      if (id === 'user_locked') { s = withPolicy(base('edit'), id, policyFor('locked')); tab = 'vehicles'; load = [['vehicles',0]]; }
      if (id === 'test_mode') { s = withPolicy(base('edit'), id, policyFor('test')); tab = 'vehicles'; load = [['vehicles',0]]; picks = {veh:['akane','chino','dodo']}; }
      if (id === 'test_mode_tool') { s = withPolicy(base('edit'), id, policyFor('owner')); view = 'testmode'; }
      if (id === 'done_phone') { s = withPolicy(stageState('upload','uploaded'), id, user); Object.assign(s.slots[0],{modified:true,changes:[{kind:'phonecars',from:35,to:37},{kind:'gunkits',from:14,to:15}]}); }
      if (id.startsWith('subnet_')) {
        s = id === 'subnet_waiting' ? stageState('upload','waiting_console') : base(id === 'subnet_connect' ? 'pair' : id === 'subnet_download' ? 'download' : 'upload');
        s.console.sameSubnet = id === 'subnet_unknown' ? null : false;
        if (id === 'subnet_retry') Object.assign(s.job,{kind:'upload',status:'error',error:{code:'upload_failed',detail:'[demo] upload_failed'}});
      }
    }
    if (!s.policy) withPolicy(s, id, policyFor('user'));   // every other scene: a user build with every kind released
    return {state:s,consoles:id === 'empty' ? [] : [{...consoleData}],view,tab,load,picks};
  }
  // Use on phone (demo): the PC page's status, and the phone's folder browser over a made-up PC
  const DEMO_QR = ["111111100101010111010111101111111", "100000100011001100000110101000001", "101110101101101110001111001011101", "101110101001101101000010101011101", "101110101000000110110001001011101", "100000101001001111001100101000001", "111111101010101010101010101111111", "000000001000001110011100000000000", "101111100001001101111000001111100", "100111000111110110010001111101101", "110110101011011110000110010010110", "010100011010001010110110100011110", "011011110110000001010010110101011", "111100011110000110101001000001111", "111010110011011101101010000000110", "011100001110101110101100010011100", "100011101001101101111001000110001", "001000000011111000010011111101101", "100000100000001100001010110010100", "110010001011010100010111010011111", "000011101010111101000001110111011", "100000011110100110101101100101101", "100001110010001110101100001011110", "100011000111010110101111010011101", "101100111001000011101001111110011", "000000001011011011010000100010100", "111111100011101110000111101010110", "100000101001101010010110100010110", "101110101000110001000110111111011", "101110101100111000101000000111011", "101110101101111110100010111101100", "100000100000100010001100111111100", "111111101011110001101001110110010"];
  function phone(on) {
    return on ? {on:true,available:true,url:'http://192.168.1.23:47201/p/DEMO',address:'192.168.1.23:47201',since:Math.round(Date.now()/1000)-120,seen:Math.round(Date.now()/1000)-30,phones:1,qr:DEMO_QR} : {on:false,available:true};
  }
  function fsList(path) {
    const now = Math.round(Date.now()/1000);
    if (!path) return {path:'',parent:null,places:[{name:'Desktop',path:'C:\\Users\\Player\\Desktop'},{name:'Documents',path:'C:\\Users\\Player\\Documents'},{name:'Downloads',path:'C:\\Users\\Player\\Downloads'},{name:'GTA VI Saves',path:'C:\\Users\\Player\\Documents\\GTA VI Saves'},{name:'C: drive',path:'C:\\'}],dirs:[],files:[]};
    const name = path.split('\\').pop();
    return {path,name,parent:path.split('\\').slice(0,-1).join('\\'),places:[],
      dirs:[{name:'FULL SAVE GTA 6 VC',path:path+'\\FULL SAVE GTA 6 VC'},{name:'Mods',path:path+'\\Mods'}],
      files:[{name:'100 percent save.zip',path:path+'\\100 percent save.zip',size:2391040,time:now-3600,kind:'zip'},{name:'SARC0004',path:path+'\\SARC0004',size:2309712,time:now-86400,kind:'save'}]};
  }
  // Car Studio (demo): a few rims of each family (no pictures here), the source label
  function studio() {
    const fams = ['Street','Race','Muscle','Lowrider','High end','Retro','Hot rod','Donk','Off-road'];
    const rims = [];
    fams.forEach((f,k)=>{ for (let i = 1; i <= 6; i++) rims.push({m:`rim_${f.toLowerCase().replace(/[^a-z]/g,'')}_00${i}`,h:(0x10000000 + k * 16 + i).toString(16),l:`${f} 00${i}`,f}); });
    return {ok:true,families:fams.concat(['Universal','Other']),label:'via six.mics.dev (Mic Scripts)',rims};
  }
  // Save Swap: the cars in one source save (the real app asks /api/swap_cars)
  function swapCars(id) {
    const ids = ['akane','avarus','buccaneer','emerus','alvinov1','chino','pulsebike','dodo','akane','comets2','buffalo'], where = ['personal','garage','garage','exclusive','pool','garage','impound'];
    const n = String(id).length % 2 ? 11 : 5;
    return {id, cars:ids.slice(0, n).map((x,k)=>({name:x === 'pulsebike' ? 'Pulsebike' : x.charAt(0).toUpperCase() + x.slice(1), where:where[k % where.length], garage:null, plate:k % 3 ? 'DEMO ' + k : '', pending:k === 4, id:x, pic:x === 'pulsebike' ? null : x, cls:'sports'})),
      summary:{money:{bank:1250000,cash:20000,savings:500000},garage:{cars:n,garages:6,spots:9,free:2},chars:[{weapons:{v:62,max:114},variants:{v:40,max:125},clothes:{v:900,max:2271},outfits:{v:5,max:23},skills:{full:2,of:4}},{weapons:{v:58,max:114},variants:{v:31,max:125},clothes:{v:850,max:2204},outfits:{v:4,max:23},skills:{full:1,of:4}}],progress:{map:{v:520,max:888},collectibles:{v:300,max:1607},records:{v:80,max:212}}}};
  }
  // /api/wardrobe_lookup (2026-12-04 trial): what a typed clothing code is. Demo: a code of the list is 'catalog',
  // a6e45ac6 is known to six.mics.dev (tactical goggles, Lucia), 54c397b0 known but made for Jason, anything else unknown.
  const CODE_SLOTS = [["a037e99f","Headwear 1"],["31ef8d0c","Headwear 2"],["54c8d2be","Headwear 3"],["671df70d","Glasses"],["1078a25f","Headphones"],["1023711e","One-pieces"],["025dd593","Tops 1"],["f3c4b861","Tops 2"],["106d71ba","Outerwear 1"],["022bd537","Outerwear 2"],["f3d6b88d","Outerwear 3"],["7b3af719","Bottoms"],["74b680fb","Socks"],["85fc2386","Shoes"],["3edc3c10","Underwear 1"],["75eb6957","Underwear 2"],["a94cdcc3","Jewellery 1"],["5f8d7725","Jewellery 2"],["01add2ee","Jewellery 3"],["0c065c44","Jewellery 4"],["259c49af","Jewellery 5"],["f5da1b9e","Gloves"],["9fd13851","Armour"]].map(([slot, label])=>({slot, label}));
  function lookup(n, hex) {
    const base = {q:hex, item:hex, slots:CODE_SLOTS};
    const w = wardrobe(n, create('clothing_names').state);
    const hit = w.find(x=>x.item === hex);
    if (hit) return {...base, state:hit.owned ? 'owned' : 'catalog', i:hit.i, name:hit.name};
    if (hex === 'a6e45ac6') return {...base, state:'known', name:'Tactical goggles', code:'gogglestactical', made:'Lucia', suggest:'671df70d', pic:null};
    if (hex === '54c397b0') return {...base, state:'known', name:'Belt Attachment Military', code:'beltattachmentmilitary', made:'Jason', suggest:null, pic:null};
    return {...base, state:'unknown'};
  }
  return Object.freeze({scenarios,stages,errors,create,history,health,swapSources,swapCars,catalog,wardrobe,lookup,testPolicy,phone,fsList,studio});
})();
