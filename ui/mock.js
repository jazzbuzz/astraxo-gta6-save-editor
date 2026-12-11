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
    'save_not_in_catalog','save_phone_duplicate','save_phone_full','save_items_limit','save_no_flying_name','save_no_street_vehicle','save_pool_untested','save_no_spare_item','save_slot_twice','save_duplicate_pick','save_too_many','save_wear_unclear','save_kit_layout','save_owned_parts','save_no_outfit_slot','save_plate_not_editable','save_plate_taken','save_garment_dropped',
    'not_released','trial_not_allowed','catalog_missing','no_credit_page','no_test_account','bad_kind','bad_slot',
    'doctor_stale'];   // 2026-12-05 Save Doctor: its list is out of date (scan again)
  const consoleData = {host:'192.168.1.20',name:'PS5 · Living Room',hostId:'DEMO00000001',firmware:'14230000',sameSubnet:true};
  const slots = [
    {file:'sdimg_SAVEDATASARC0001',title:'PPSA01547',region:'NA / EU',progress:57.3,gameSaved:1795418520,subtitle:'Fresh Start',revision:'102',garageFree:2,items:[{src:'trophyset',inv:0,idx:0,kind:'trophyset',name:'Achievements',value:31,max:54},{src:'trophyset',inv:0,idx:1,kind:'trophyset',name:'Action awards',value:9,max:16},{src:'trophyset',inv:0,idx:2,kind:'trophyset',name:'Cheat unlocks',value:30,max:62},{src:'trophyset',inv:0,idx:3,kind:'trophyset',name:'Challenge set 1',value:10,max:10},{src:'trophyset',inv:0,idx:4,kind:'trophyset',name:'Challenge set 2',value:4,max:10},{src:'outfit',inv:0,idx:0,kind:'outfit',name:'Outfit 1',item:'1f3c29c6',value:0,max:1},{src:'outfit',inv:0,idx:1,kind:'outfit',name:'Outfit 2',item:'00875c50',value:1,max:1},{src:'outfit',inv:0,idx:2,kind:'outfit',name:'Outfit 3',item:'f559ff05',value:0,max:1},{src:'outfit',inv:1,idx:0,kind:'outfit',name:'Outfit 1',item:'e77a393f',value:0,max:1},{src:'wardrobe',inv:0,idx:0,kind:'wardrobe',name:'Lucia’s wardrobe',value:58,max:2060},{src:'wardrobe',inv:1,idx:0,kind:'wardrobe',name:'Jason’s wardrobe',value:51,max:1971},{src:'gun',inv:0,idx:0,kind:'gun',name:'Military pistol',cls:'Pistols',parts:4,value:1,max:1},{src:'gun',inv:0,idx:1,kind:'gun',name:'Polymer pistol',cls:'Pistols',parts:7,value:0,max:1},{src:'gun',inv:0,idx:2,kind:'gun',name:'Assault rifle',cls:'Assault rifles',parts:9,value:0,max:1},{src:'gun',inv:0,idx:3,kind:'gun',name:'RPG',cls:'Launchers',parts:1,value:0,max:1},{src:'gun',inv:0,idx:4,kind:'gun',name:'Frag grenade',cls:'Throwables',parts:0,value:0,max:1},{src:'gun',inv:0,idx:5,kind:'gun',name:'Machete',cls:'Melee',parts:2,value:0,max:1},{src:'gun',inv:1,idx:0,kind:'gun',name:'Civilian pistol',cls:'Pistols',parts:6,value:1,max:1},{src:'gun',inv:1,idx:1,kind:'gun',name:'Pump shotgun',cls:'Shotguns',parts:4,value:0,max:1},{src:'gun',inv:1,idx:2,kind:'gun',name:'Heavy sniper rifle',cls:'Sniper rifles',parts:2,value:0,max:1},{src:'gun',inv:1,idx:3,kind:'gun',name:'Molotov',cls:'Throwables',parts:0,value:0,max:1},{src:'ammotypes',inv:0,idx:0,kind:'ammotypes',name:'Lucia’s ammo types',value:9,max:21},{src:'ammotypes',inv:1,idx:0,kind:'ammotypes',name:'Jason’s ammo types',value:9,max:21},{src:'fog',inv:0,idx:0,kind:'fog',name:'Map revealed (fog cleared)',value:42,max:888},{src:'tracker',inv:0,idx:0,kind:'tracker',name:'Remove car trackers',value:0,max:1,state:'available',cars:2,fixable:1,carNames:['Dinka Chavos XS']},{src:'variants',inv:0,idx:0,kind:'variants',name:'Weapon variants + clothes shown in game',value:0,max:1,hidden:37,owned:130,unlisted:2,clothes:13},{src:'goldcamo',inv:0,idx:0,kind:'goldcamo',name:'Gold plating + camo unlocked',value:0,max:1,gold:3,camo:3,listed:6},{src:'medals',inv:0,idx:0,kind:'medals',name:'Gold medals: shooting range',value:4,max:42},{"src":"properties","inv":0,"idx":0,"kind":"properties","name":"Garages & properties","value":12,"max":18,"garages":[{"id":"3ce76600","name":"Mitchell Auto Center","owned":true,"how":"buy","area":"Historic Route 628, Kelly County","spots":1,"get":"Real Estate app, $4,000"},{"id":"846ae545","name":"Persistence Road Garage","owned":true,"how":"buy","area":"Belville, Leonard County","spots":1,"get":"Real Estate app, $7,600"},{"id":"d11302f8","name":"7th Avenue Garage","owned":true,"how":"buy","area":"Salton, Vice City","spots":1,"get":"Real Estate app, $12,000"},{"id":"4b6dc92f","name":"Store n' Bolt","owned":true,"how":"buy","area":"Ambrosia, Kelly County","spots":1,"get":"Real Estate app, $16,800"},{"id":"7223969a","name":"Wyatt Motors","owned":true,"how":"buy","area":"Allied Crystal, Ambrosia","spots":1,"get":"Real Estate app, $21,600"},{"id":"4035403b","name":"Vela Rota Drive Garage","owned":true,"how":"buy","area":"Capri, Mariana County","spots":1,"get":"Real Estate app, $24,000"},{"id":"1d2920c4","name":"Bonita Court Garage","owned":true,"how":"buy","area":"Vice Beach","spots":1,"get":"Real Estate app, $34,000"},{"id":"25797657","name":"Atlantic Court Garage","owned":true,"how":"buy","area":"Ocean Beach, Vice Beach","spots":1,"get":"Real Estate app, $40,000"},{"id":"6b73f22b","name":"Port Gellhorn Station Garage","owned":true,"how":"story","area":"Port Gellhorn, Kelly County","spots":1,"get":"Story: chapter 2, \"Daily Driver\""},{"id":"72254fb4","name":"Thompson Court Garage","owned":true,"how":"story","area":"Ocean Beach, Vice Beach","spots":2,"get":"Story: chapter 4, \"Company Cars\""},{"id":"bb1c2bf6","name":"NE 15th Street Garage","owned":true,"how":"story","area":"Stockyard, Vice City","spots":2,"get":"Story: chapter 5, \"Operation Savage Glory\""},{"id":"82398b06","name":"Shore Court Garage","owned":false,"how":"bonus","area":"Ocean Beach, Vice Beach","spots":2,"get":"Pre-order bonus"},{"id":"03a8c82a","name":"Del Rio Boulevard Garage","owned":false,"how":"reward","area":"La Perle, Vice City","spots":1,"get":"Chapter 3: code 92665 from Vanessa's laptop"},{"id":"6a1e2fa5","name":"Southside Storage","owned":false,"how":"reward","area":"Salton, Vice City","spots":1,"get":"Find all 5 1010 murals"},{"id":"242f09fb","name":"Domestic Timbers (likely)","owned":true,"how":"reward","area":"Balsero, Vice City","spots":1,"get":"Randy's Wish List (after Randy's missions)"},{"id":"ba1ca319","name":"Garage #8","owned":false,"how":"unknown","area":"","spots":1,"get":"Seen only after Randy's mission Dale Mamba"},{"id":"3bb3ec12","name":"Garage #10","owned":false,"how":"unknown","area":"","spots":1,"get":""},{"id":"1d285cdb","name":"Ocean Beach Garage","owned":false,"how":"unknown","area":"Ocean Beach, Vice Beach","spots":2,"get":""}]},{"src":"upgrades","inv":0,"idx":0,"kind":"upgrades","name":"Car upgrades: Turbo, Transmission, Nitrous","value":20,"max":39,"cars":[{"key":"c313c4af","name":"Gallivanter Baller ST-D","garage":1,"place":"Port Gellhorn Station Garage","plate":"DEMO 001","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"ac6a97cd","name":"'72 Declasse Tulip","garage":2,"place":"Thompson Court Garage","plate":"DEMO 002","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"eb73638f","name":"Pegassi Toros","garage":2,"place":"Thompson Court Garage","plate":"DEMO 003","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"7d2fa6e4","name":"Pegassi Vitello","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 004","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"bb543995","name":"Dinka Chavos XS","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 005","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"f45103c8","name":"'85 Dinka Blista","garage":1,"place":"Domestic Timbers (likely)","plate":"DEMO 006","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"68a6655d","name":"Truffade Thrax","garage":1,"place":"7th Avenue Garage","plate":"DEMO 007","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"4de388af","name":"Granforma Zorrusso","garage":1,"place":"Vela Rota Drive Garage","plate":"DEMO 008","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"177da9b7","name":"Progen Emerus","garage":1,"place":"Persistence Road Garage","plate":"DEMO 009","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"8b54c13c","name":"'92 Willard Grouse","garage":1,"place":"Wyatt Motors","plate":"DEMO 010","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"9a445ab4","name":"Pegassi Tempesta","garage":1,"place":"Bonita Court Garage","plate":"DEMO 011","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"bec48521","name":"Grotti Carbonizzare","garage":1,"place":"Atlantic Court Garage","plate":"DEMO 012","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"3f9f79e7","name":"Vapid Caracara 4x4","garage":1,"place":"Store n' Bolt","plate":"DEMO 013","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]}]},{src:'profile',inv:0,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-25},{src:'profile',inv:1,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-49.87},{src:'health',inv:0,idx:0,kind:'health',name:'Lucia’s health',value:130,max:240},{src:'armour',inv:0,idx:0,kind:'armour',name:'Lucia’s body armor',value:0,max:150},{src:'armour',inv:1,idx:0,kind:'armour',name:'Jason’s body armor',value:150,max:150},{src:'focus',inv:0,idx:0,kind:'focus',name:'Lucia’s Focus meter',value:50,max:100},{src:'focus',inv:1,idx:0,kind:'focus',name:'Jason’s Focus meter',value:100,max:100},{src:'relationship',inv:0,idx:0,kind:'relationship',name:'Jason & Lucia relationship',value:50,max:100,level:1},{src:'record',inv:0,idx:0,kind:'record',name:'Death & arrest record cleared',value:0,max:1,deaths:10,arrests:2},{src:'clean',inv:0,idx:0,kind:'clean',name:'Scars & grime removed',value:0,max:1,marks:12,dirt:752},{src:'collect',inv:0,idx:0,kind:'collect',name:'Collectibles found',value:44,max:1607},{src:'carfix',inv:0,idx:0,kind:'carfix',name:'Added cars: garage and spot repaired',value:0,max:1,cars:1},{src:'car',inv:0,idx:2,kind:'car',name:'Cheetah 2',model:'cheetah2',value:0,max:1,rec:true},{src:'car',inv:0,idx:7,kind:'car',name:'Emerus',model:'emerus',value:1,max:1,rec:true},{src:'car',inv:0,idx:19,kind:'car',name:'Thrax',model:'thrax',value:0,max:1,rec:true},{src:'car',inv:0,idx:20,kind:'car',name:'Toros',model:'toros',value:0,max:1,rec:true},{src:'phone',inv:0,idx:0,kind:'phonecars',name:'Vehicles for the phone list',value:35,max:40,rows:35,cars:33,pending:2,roomRows:5,roomCars:7,rule:'rows',room:5,why:null,itemsNow:5786,itemsMax:5832,itemsOver:false,placement:'personal',placementTrial:false},{src:'gunkit',inv:0,idx:0,kind:'gunkits',name:'Lucia’s weapon parts & finishes',value:14,max:120},{src:'gunkit',inv:1,idx:0,kind:'gunkits',name:'Jason’s weapon parts & finishes',value:12,max:120},{src:'preset',inv:0,idx:0,kind:'presets',name:'Lucia’s saved outfits',value:15,max:17,free:2,freeByKind:{set:0,activity:2},activeKind:null,activeSafe:false},{src:'preset',inv:1,idx:0,kind:'presets',name:'Jason’s saved outfits',value:16,max:16,free:0,freeByKind:{set:1,activity:0},activeKind:'activity',activeSafe:true},{src:'outfitwear',inv:0,idx:0,kind:'outfitwear',name:'Lucia’s outfit worn',value:0,max:1},{src:'outfitwear',inv:1,idx:0,kind:'outfitwear',name:'Jason’s outfit worn',value:0,max:1},{src:'named',inv:0,idx:0,kind:'named',name:'Lucia’s Saved Outfits list',value:3,max:10,free:7,clearable:2},{src:'named',inv:1,idx:0,kind:'named',name:'Jason’s Saved Outfits list',value:11,max:11,free:0,clearable:9},{src:'garment',inv:0,idx:0,kind:'garments',name:'Lucia’s more clothing',value:1,max:17,first:2060,trials:15},{src:'garment',inv:1,idx:0,kind:'garments',name:'Jason’s more clothing',value:0,max:10,first:1971,trials:7},{inv:0,idx:329,kind:'bank',value:5000},{inv:0,idx:303,kind:'cash',value:20000},{inv:1,idx:303,kind:'cash',value:12500},{inv:0,idx:332,kind:'other',value:5000}],ledger:{amount:-30000,balance:5000},modified:false,changes:[]},
    // 0.7.0: the Autosave (what Continue loads), for the Autosave warning under the save picker
    {file:'sdimg_sce_sdmemory',title:'PPSA01547',region:'NA / EU',progress:57.3,gameSaved:1795414920,subtitle:'(Autosave) Fresh Start',revision:'102',garageFree:2,items:[{src:'trophyset',inv:0,idx:0,kind:'trophyset',name:'Achievements',value:31,max:54},{src:'trophyset',inv:0,idx:1,kind:'trophyset',name:'Action awards',value:9,max:16},{src:'trophyset',inv:0,idx:2,kind:'trophyset',name:'Cheat unlocks',value:30,max:62},{src:'trophyset',inv:0,idx:3,kind:'trophyset',name:'Challenge set 1',value:10,max:10},{src:'trophyset',inv:0,idx:4,kind:'trophyset',name:'Challenge set 2',value:4,max:10},{src:'outfit',inv:0,idx:0,kind:'outfit',name:'Outfit 1',item:'1f3c29c6',value:0,max:1},{src:'outfit',inv:0,idx:1,kind:'outfit',name:'Outfit 2',item:'00875c50',value:1,max:1},{src:'outfit',inv:0,idx:2,kind:'outfit',name:'Outfit 3',item:'f559ff05',value:0,max:1},{src:'outfit',inv:1,idx:0,kind:'outfit',name:'Outfit 1',item:'e77a393f',value:0,max:1},{src:'wardrobe',inv:0,idx:0,kind:'wardrobe',name:'Lucia’s wardrobe',value:58,max:2060},{src:'wardrobe',inv:1,idx:0,kind:'wardrobe',name:'Jason’s wardrobe',value:51,max:1971},{src:'gun',inv:0,idx:0,kind:'gun',name:'Military pistol',cls:'Pistols',parts:4,value:1,max:1},{src:'gun',inv:0,idx:1,kind:'gun',name:'Polymer pistol',cls:'Pistols',parts:7,value:0,max:1},{src:'gun',inv:0,idx:2,kind:'gun',name:'Assault rifle',cls:'Assault rifles',parts:9,value:0,max:1},{src:'gun',inv:0,idx:3,kind:'gun',name:'RPG',cls:'Launchers',parts:1,value:0,max:1},{src:'gun',inv:0,idx:4,kind:'gun',name:'Frag grenade',cls:'Throwables',parts:0,value:0,max:1},{src:'gun',inv:0,idx:5,kind:'gun',name:'Machete',cls:'Melee',parts:2,value:0,max:1},{src:'gun',inv:1,idx:0,kind:'gun',name:'Civilian pistol',cls:'Pistols',parts:6,value:1,max:1},{src:'gun',inv:1,idx:1,kind:'gun',name:'Pump shotgun',cls:'Shotguns',parts:4,value:0,max:1},{src:'gun',inv:1,idx:2,kind:'gun',name:'Heavy sniper rifle',cls:'Sniper rifles',parts:2,value:0,max:1},{src:'gun',inv:1,idx:3,kind:'gun',name:'Molotov',cls:'Throwables',parts:0,value:0,max:1},{src:'ammotypes',inv:0,idx:0,kind:'ammotypes',name:'Lucia’s ammo types',value:9,max:21},{src:'ammotypes',inv:1,idx:0,kind:'ammotypes',name:'Jason’s ammo types',value:9,max:21},{src:'fog',inv:0,idx:0,kind:'fog',name:'Map revealed (fog cleared)',value:42,max:888},{src:'tracker',inv:0,idx:0,kind:'tracker',name:'Remove car trackers',value:0,max:1,state:'available',cars:2,fixable:1,carNames:['Dinka Chavos XS']},{src:'variants',inv:0,idx:0,kind:'variants',name:'Weapon variants + clothes shown in game',value:1,max:1,hidden:37,owned:130,unlisted:2,clothes:13},{src:'goldcamo',inv:0,idx:0,kind:'goldcamo',name:'Gold plating + camo unlocked',value:0,max:1,gold:3,camo:3,listed:6},{src:'medals',inv:0,idx:0,kind:'medals',name:'Gold medals: shooting range',value:4,max:42},{"src":"properties","inv":0,"idx":0,"kind":"properties","name":"Garages & properties","value":12,"max":18,"garages":[{"id":"3ce76600","name":"Mitchell Auto Center","owned":true,"how":"buy","area":"Historic Route 628, Kelly County","spots":1,"get":"Real Estate app, $4,000"},{"id":"846ae545","name":"Persistence Road Garage","owned":true,"how":"buy","area":"Belville, Leonard County","spots":1,"get":"Real Estate app, $7,600"},{"id":"d11302f8","name":"7th Avenue Garage","owned":true,"how":"buy","area":"Salton, Vice City","spots":1,"get":"Real Estate app, $12,000"},{"id":"4b6dc92f","name":"Store n' Bolt","owned":true,"how":"buy","area":"Ambrosia, Kelly County","spots":1,"get":"Real Estate app, $16,800"},{"id":"7223969a","name":"Wyatt Motors","owned":true,"how":"buy","area":"Allied Crystal, Ambrosia","spots":1,"get":"Real Estate app, $21,600"},{"id":"4035403b","name":"Vela Rota Drive Garage","owned":true,"how":"buy","area":"Capri, Mariana County","spots":1,"get":"Real Estate app, $24,000"},{"id":"1d2920c4","name":"Bonita Court Garage","owned":true,"how":"buy","area":"Vice Beach","spots":1,"get":"Real Estate app, $34,000"},{"id":"25797657","name":"Atlantic Court Garage","owned":true,"how":"buy","area":"Ocean Beach, Vice Beach","spots":1,"get":"Real Estate app, $40,000"},{"id":"6b73f22b","name":"Port Gellhorn Station Garage","owned":true,"how":"story","area":"Port Gellhorn, Kelly County","spots":1,"get":"Story: chapter 2, \"Daily Driver\""},{"id":"72254fb4","name":"Thompson Court Garage","owned":true,"how":"story","area":"Ocean Beach, Vice Beach","spots":2,"get":"Story: chapter 4, \"Company Cars\""},{"id":"bb1c2bf6","name":"NE 15th Street Garage","owned":true,"how":"story","area":"Stockyard, Vice City","spots":2,"get":"Story: chapter 5, \"Operation Savage Glory\""},{"id":"82398b06","name":"Shore Court Garage","owned":false,"how":"bonus","area":"Ocean Beach, Vice Beach","spots":2,"get":"Pre-order bonus"},{"id":"03a8c82a","name":"Del Rio Boulevard Garage","owned":false,"how":"reward","area":"La Perle, Vice City","spots":1,"get":"Chapter 3: code 92665 from Vanessa's laptop"},{"id":"6a1e2fa5","name":"Southside Storage","owned":false,"how":"reward","area":"Salton, Vice City","spots":1,"get":"Find all 5 1010 murals"},{"id":"242f09fb","name":"Domestic Timbers (likely)","owned":true,"how":"reward","area":"Balsero, Vice City","spots":1,"get":"Randy's Wish List (after Randy's missions)"},{"id":"ba1ca319","name":"Garage #8","owned":false,"how":"unknown","area":"","spots":1,"get":"Seen only after Randy's mission Dale Mamba"},{"id":"3bb3ec12","name":"Garage #10","owned":false,"how":"unknown","area":"","spots":1,"get":""},{"id":"1d285cdb","name":"Ocean Beach Garage","owned":false,"how":"unknown","area":"Ocean Beach, Vice Beach","spots":2,"get":""}]},{"src":"upgrades","inv":0,"idx":0,"kind":"upgrades","name":"Car upgrades: Turbo, Transmission, Nitrous","value":20,"max":39,"cars":[{"key":"c313c4af","name":"Gallivanter Baller ST-D","garage":1,"place":"Port Gellhorn Station Garage","plate":"DEMO 001","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"ac6a97cd","name":"'72 Declasse Tulip","garage":2,"place":"Thompson Court Garage","plate":"DEMO 002","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"eb73638f","name":"Pegassi Toros","garage":2,"place":"Thompson Court Garage","plate":"DEMO 003","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"7d2fa6e4","name":"Pegassi Vitello","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 004","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"bb543995","name":"Dinka Chavos XS","garage":2,"place":"NE 15th Street Garage","plate":"DEMO 005","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"f45103c8","name":"'85 Dinka Blista","garage":1,"place":"Domestic Timbers (likely)","plate":"DEMO 006","installed":["nitrous"],"canAdd":["turbo","transmission"],"blocked":[]},{"key":"68a6655d","name":"Truffade Thrax","garage":1,"place":"7th Avenue Garage","plate":"DEMO 007","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"4de388af","name":"Granforma Zorrusso","garage":1,"place":"Vela Rota Drive Garage","plate":"DEMO 008","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"177da9b7","name":"Progen Emerus","garage":1,"place":"Persistence Road Garage","plate":"DEMO 009","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"8b54c13c","name":"'92 Willard Grouse","garage":1,"place":"Wyatt Motors","plate":"DEMO 010","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"9a445ab4","name":"Pegassi Tempesta","garage":1,"place":"Bonita Court Garage","plate":"DEMO 011","installed":[],"canAdd":["turbo","transmission","nitrous"],"blocked":[]},{"key":"bec48521","name":"Grotti Carbonizzare","garage":1,"place":"Atlantic Court Garage","plate":"DEMO 012","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]},{"key":"3f9f79e7","name":"Vapid Caracara 4x4","garage":1,"place":"Store n' Bolt","plate":"DEMO 013","installed":["turbo","transmission","nitrous"],"canAdd":[],"blocked":[]}]},{src:'profile',inv:0,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-25},{src:'profile',inv:1,idx:0,kind:'profile',name:'Criminal profile: Professional',value:0,max:1,profile:-49.87},{src:'health',inv:0,idx:0,kind:'health',name:'Lucia’s health',value:130,max:240},{src:'armour',inv:0,idx:0,kind:'armour',name:'Lucia’s body armor',value:0,max:150},{src:'armour',inv:1,idx:0,kind:'armour',name:'Jason’s body armor',value:150,max:150},{src:'focus',inv:0,idx:0,kind:'focus',name:'Lucia’s Focus meter',value:50,max:100},{src:'focus',inv:1,idx:0,kind:'focus',name:'Jason’s Focus meter',value:100,max:100},{src:'relationship',inv:0,idx:0,kind:'relationship',name:'Jason & Lucia relationship',value:50,max:100,level:1},{src:'record',inv:0,idx:0,kind:'record',name:'Death & arrest record cleared',value:0,max:1,deaths:10,arrests:2},{src:'clean',inv:0,idx:0,kind:'clean',name:'Scars & grime removed',value:0,max:1,marks:12,dirt:752},{src:'collect',inv:0,idx:0,kind:'collect',name:'Collectibles found',value:44,max:1607},{src:'carfix',inv:0,idx:0,kind:'carfix',name:'Added cars: garage and spot repaired',value:0,max:1,cars:1},{src:'car',inv:0,idx:2,kind:'car',name:'Cheetah 2',model:'cheetah2',value:0,max:1,rec:true},{src:'car',inv:0,idx:7,kind:'car',name:'Emerus',model:'emerus',value:1,max:1,rec:true},{src:'car',inv:0,idx:19,kind:'car',name:'Thrax',model:'thrax',value:0,max:1,rec:true},{src:'car',inv:0,idx:20,kind:'car',name:'Toros',model:'toros',value:0,max:1,rec:true},{src:'phone',inv:0,idx:0,kind:'phonecars',name:'Vehicles for the phone list',value:35,max:40,rows:35,cars:33,pending:2,roomRows:5,roomCars:7,rule:'rows',room:5,why:null,itemsNow:5786,itemsMax:5832,itemsOver:false,placement:'personal',placementTrial:false},{src:'gunkit',inv:0,idx:0,kind:'gunkits',name:'Lucia’s weapon parts & finishes',value:14,max:120},{src:'gunkit',inv:1,idx:0,kind:'gunkits',name:'Jason’s weapon parts & finishes',value:12,max:120},{src:'preset',inv:0,idx:0,kind:'presets',name:'Lucia’s saved outfits',value:15,max:17,free:2,freeByKind:{set:0,activity:2},activeKind:null,activeSafe:false},{src:'preset',inv:1,idx:0,kind:'presets',name:'Jason’s saved outfits',value:16,max:16,free:0,freeByKind:{set:1,activity:0},activeKind:'activity',activeSafe:true},{src:'outfitwear',inv:0,idx:0,kind:'outfitwear',name:'Lucia’s outfit worn',value:0,max:1},{src:'outfitwear',inv:1,idx:0,kind:'outfitwear',name:'Jason’s outfit worn',value:0,max:1},{src:'named',inv:0,idx:0,kind:'named',name:'Lucia’s Saved Outfits list',value:3,max:10,free:7,clearable:2},{src:'named',inv:1,idx:0,kind:'named',name:'Jason’s Saved Outfits list',value:11,max:11,free:0,clearable:9},{src:'garment',inv:0,idx:0,kind:'garments',name:'Lucia’s more clothing',value:1,max:17,first:2060,trials:15},{src:'garment',inv:1,idx:0,kind:'garments',name:'Jason’s more clothing',value:0,max:10,first:1971,trials:7},{inv:0,idx:329,kind:'bank',value:5000},{inv:0,idx:303,kind:'cash',value:20000},{inv:1,idx:303,kind:'cash',value:12500},{inv:0,idx:332,kind:'other',value:5000}],ledger:{amount:-30000,balance:5000},modified:false,changes:[]},
    {file:'sdimg_SAVEDATASARC0002',title:'PPSA01547',region:'NA / EU',progress:100,gameSaved:1795332060,subtitle:'Back to the Coast',revision:'99',items:[{src:'variants',inv:0,idx:0,kind:'variants',name:'Weapon variants + clothes shown in game',value:0,max:1,hidden:12,owned:40,unlisted:0,clothes:0},{src:'trophyset',inv:0,idx:0,kind:'trophyset',name:'Achievements',value:31,max:54},{src:'trophyset',inv:0,idx:1,kind:'trophyset',name:'Action awards',value:9,max:16},{src:'trophyset',inv:0,idx:2,kind:'trophyset',name:'Cheat unlocks',value:30,max:62},{src:'trophyset',inv:0,idx:3,kind:'trophyset',name:'Challenge set 1',value:10,max:10},{src:'trophyset',inv:0,idx:4,kind:'trophyset',name:'Challenge set 2',value:4,max:10},{src:'outfit',inv:0,idx:0,kind:'outfit',name:'Outfit 1',item:'1f3c29c6',value:0,max:1},{src:'outfit',inv:0,idx:1,kind:'outfit',name:'Outfit 2',item:'00875c50',value:1,max:1},{src:'outfit',inv:0,idx:2,kind:'outfit',name:'Outfit 3',item:'f559ff05',value:0,max:1},{src:'outfit',inv:1,idx:0,kind:'outfit',name:'Outfit 1',item:'e77a393f',value:0,max:1},{inv:0,idx:329,kind:'bank',value:3200},{inv:0,idx:303,kind:'cash',value:8400},{inv:0,idx:330,kind:'savings',value:7000,max:999999999},{src:'skill',inv:0,idx:0,kind:'skill',name:'Health',value:65,max:100},{inv:0,idx:40,kind:'ammo',name:'Pistol',value:81,max:100},{inv:1,idx:41,kind:'ammo',name:'Rifle',value:300,max:300}],ledger:null,swappedFrom:{user:'Friend_99',subtitle:'(Autosave) Back to the Coast',file:'memory.dat',progress:99.6},modified:true,changes:[{kind:'swap',from:0,to:1}],skipped:['Banshee','Schafter V12']}
  ];
  // 0.6.3 demo of the owner's new members card, list and popup: ?mock=1&mb=1 (without mb=1 the page never shows it)
  function membersDemo() {
    if (typeof location !== 'object' || !/[?&]mb=1/.test(location.search || '')) return null;
    const t = Math.floor(Date.now() / 1000), day = n => new Date((t - n * 86400) * 1000).toISOString().slice(0,10);
    const latest = [['NeonRider',40],['ViceKid88',260],['LuciaFan',1900],['Jas0n_V',5200],['PalmBeach',9100],['GTAqueen',14000],['Leonida7',30000],['Kortz',52000]].map(([name,ago],i)=>({id:92 - i,name,at:t - ago}));
    return {on:true,today:18,days:[0,0,0,21,18,12,18].map((n,i)=>({d:day(6 - i),n})),total:92,latest,new:latest.slice(0,2).reverse(),newCount:2,newTop:92,at:t};
  }
  function base(level = 'edit') {
    const n = ['connect','pair','download','edit','upload'].indexOf(level);
    return {version:'0.1.0-demo',lab:true,uploadOnlyOk:true,uploadOnly:false,phone:{available:true,on:false,seen:0},news:{phone:false},members:membersDemo(),console:n > 0 ? {...consoleData} : null,paired:n > 1,network:{ok:true,proxy:false},hasSession:n > 2,exportDir:n > 2 ? 'C:\\Users\\demo\\Documents\\GTA VI Saves\\2026-11-28 16-26 - Player' : null,user:n > 2 ? {id:'demo',name:'Player'} : null,title:'PPSA01547',readyToUpload:n > 3,slots:n > 2 ? JSON.parse(JSON.stringify(slots)) : [],garlic:{hasKey:true,login:{status:null}},limits:{mode:'limited',limit:20,used:8,left:12},accounts:n > 2 ? [{entryId:1,owner:'demo',name:'Player',saved:1795643199,downloaded:true},{entryId:2,owner:'friend',name:'Friend_99',saved:1795409000,downloaded:false},{entryId:null,owner:'newbie',name:'NewUser',saved:0,downloaded:false,noSave:true,new:true}] : [],job:{id:1,kind:'',status:'idle',stage:'',needPower:false,progress:null,hint:null,error:null,log:[]}};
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
  scenarios.push({id:'hint',type:'screen'},{id:'garlic_wait',type:'screen'},{id:'unknown_progress',type:'screen'},{id:'restore',type:'screen'},{id:'choose',type:'screen'},{id:'login',type:'screen'},{id:'key_connect',type:'screen'},{id:'key_wait',type:'screen'},{id:'key_error',type:'screen'},{id:'key_ready',type:'screen'},{id:'key_change',type:'screen'},{id:'key_changed',type:'screen'},{id:'saves_none',type:'screen'},{id:'saves_off',type:'screen'},{id:'saves_free',type:'screen'},{id:'saves_off_free',type:'screen'},{id:'no_limits',type:'screen'},{id:'no_ipv6',type:'screen'},{id:'history',type:'screen'},{id:'upload_changed_none',type:'screen'},{id:'account_error',type:'screen'},{id:'garlic_slow',type:'screen'},{id:'garlic_backup',type:'screen'});
  // 0.4.0 catalog scenes: the phone list (room 5; full), a weapon's parts & finish, saved outfits, clothes by name, a list
  // that could not be read, a user build with nothing released yet, the owner's Test mode (on; the Tools page), About &
  // credits, and the Done page after vehicles went to the phone list
  scenarios.push(...['vehicles','vehicles_full','weapon_kit','outfit_presets','outfit_replace','clothing_names','catalog_error','user_locked','test_mode','test_mode_tool','about','done_phone'].map(id=>({id,type:'screen'})));
  // Save Doctor (2026-12-05 Trial): problems found, the scan running, a healthy save, and before / after a fix
  scenarios.push(...['doctor','doctor_scan','doctor_healthy','doctor_fixed'].map(id=>({id,type:'screen'})));
  // Community saves (2026-12-05 Trial): the list, one save open, and the Share tab with a save picked
  scenarios.push(...['community','community_item','community_share','community_admin','community_login'].map(id=>({id,type:'screen'})));
  // Share with Friends (2026-12-06 Trial): the three options, From my PS5 with a save picked, a code made, Receive, an import running
  scenarios.push(...['friends','friends_ps5','friends_code','friends_get','friends_receive'].map(id=>({id,type:'screen'})));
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
      // 0.5.6: an older download of the same PS5 user: hidden behind "Show older downloads" until asked for
      {id:'demo-swap-4',title:'PPSA01547',region:'NA / EU',user:'Friend_99',subtitle:'Back to the Coast',file:'SARC0002',where:'20261126-101500',saved:1795400500,progress:51.2,gameSaved:1795390000},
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
    if (on) return Object.assign(q,{testMode:{...q.testMode,on:true},release:{...ALL,gunrows:true},trials:true,phone:{rule:'rows',maxCars:40,maxRows:40},items:{rule:'warn',max:5832},presetKinds:['set','activity']});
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
  const SUBS = {tempesta_police:'super',polmav:'air',buffalo6_pv7:'slicktop',stanierg2_pv6:'patrol'};   // 0.6.5 neon_vehicles.police_sub
  const V = (id,name,maker,cls,clsData,group,pic,credit,trial,garage) => ({id,name,maker,cls,clsData,group,pic,credit,trial,flags:trial ? [trial] : [],garage,sub:SUBS[id] || null,police:null});
  const VEHICLES = [
    V('akane','Declasse Akane','Declasse','compact','Compact','Cars','akane','via GTA Wiki',null,null),
    V('avarus','LCC Avarus','LCC','motorcycle','Motorcycle','Bikes','avarus','via GTA Wiki',null,null),
    V('alvinov1','Principe Alvino V1','Principe','motorcycle','Motorcycle','Bikes','alvinov1','via GTA Wiki',null,null),
    V('buccaneer',"'65 Albany Buccaneer",'Albany','muscle','Muscle','Cars','buccaneer','via XenoKing',null,null),
    V('tempesta_police','Pegassi Tempesta (police)','Pegassi','police','Police','Police','tempesta_police','via GTA Wiki','police',null),
    V('chino',"'65 Dundreary Chino",'Dundreary','muscle','Muscle','Cars','chino','via GTA Wiki','shared',null),
    V('cheetah2',"'95 Grotti Cheetah",'Grotti','sportsclassic','Sports classic','Cars','cheetah2','via XenoKing','shared',2),
    V('comet7','Pfister Comet S2','Pfister','sports','Sports','Cars','comet7','via GTA Wiki','shared',3),
    V('thrax','Truffade Thrax','Truffade','super','Super','Cars','thrax','via GTA Wiki','shared',19),
    V('toros','Pegassi Toros','Pegassi','suv','SUV','Cars','toros','via GTA Wiki','shared',20),
    V('baller8','Gallivanter Baller ST-D','Gallivanter','suv','SUV','Cars','baller8','via GTA Wiki','shared',0),
    V('emerus','Progen Emerus','Progen','super','Super','Cars','emerus','via XenoKing','shared',7),
    V('dodo','Mammoth Dodo','Mammoth','plane','Plane','Aircraft','dodo','via GTA Wiki','aircraft',null),
    V('polmav','Buckingham Police Maverick','Buckingham','police','Helicopter','Aircraft','polmav','via GTA Wiki','aircraft',29),
    V('ambulance','Declasse Ambulance','Declasse','emergency','Emergency','Emergency','ambulance','via GTA Wiki','untried',26),
    // 0.6.5 two of the game's police configurations (Save Garage 1.51.0 data): one PS5-tested upstream
    {...V('buffalo6_pv7',"'19 Bravado Buffalo (police slicktop, config 7)",'Bravado','police','Police','Police','buffalo6_police','via GTA Wiki','police',null),
     police:{key:'28a11052',config:7,kind:'police',slicktop:true,standout:null,roofBar:[],ps5:'savegarage',base:'buffalo6'}},
    {...V('stanierg2_pv6','Vapid Stanier G2 (police, config 6)','Vapid','police','Police','Police','stanierg2_police','via GTA Wiki','police',null),
     police:{key:'854b47c9',config:6,kind:'police',slicktop:false,standout:null,roofBar:['cmn_siren_roofbar1_02'],ps5:null,base:'stanierg2'}},
    V('pulsebike','Pulsebike',null,'motorcycle','Motorcycle','Bikes',null,null,null,null)
  ];
  const GARAGE = [{i:2,model:'cheetah2',id:'cheetah2',name:"'95 Grotti Cheetah",pic:'cheetah2',credit:'via XenoKing'},{i:7,model:'emerus',id:'emerus',name:'Progen Emerus',pic:'emerus',credit:'via XenoKing'},
    {i:19,model:'thrax',id:'thrax',name:'Truffade Thrax',pic:'thrax',credit:'via GTA Wiki'},{i:20,model:'toros',id:'toros',name:'Pegassi Toros',pic:'toros',credit:'via GTA Wiki'}];
  function vehicles(scene, policy) {
    const phone = phoneFor(scene, policy), owned = new Set(['emerus']);
    const items = phone.released ? VEHICLES.map(v=>({...v,flags:[...v.flags],owned:owned.has(v.id),ownedBase:v.id === 'buffalo6_pv7',...(v.id === 'emerus' ? {own:[{k:'0a1b2c3d',plate:'DEMO 01 ',plateWhy:null,rim:null,paint:null,mods:{}}]} : {}),   // 0.7.7: only the normal Buffalo owned
      locked:!!v.trial && !owned.has(v.id) && !policy?.trials})) : [];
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
  const O = (i,name,detail,pieces,trial,have,unc) => ({i,name,detail,pieces,bodySet:false,have:!!have,slot:null,trial:trial ? 'outfit' : null,uncensored:!!unc});
  const OUTFITS = [[O(3,'Diving gear','Mask, tank, vest, lamp, swimsuit and flippers',6,true),O(5,'Workout','Sports bra, sports bottoms and sneakers',3,false),O(6,'Beach','Sports swimsuit, wrap shades and flip-flops',3,true),O(17,'Crop top and cargo pants',null,4,false,true),O(22,null,'7 garments',7,true),O(21,'Thong',null,2,true,false,true),O(12,'G-string',null,2,true,false,true),{...O(0,'+18 Lucia Full Body','Body only, no clothes',48,true,true,true),bodySet:true,wearing:true}],
    [{...O(56,'Jason Police',null,8,true),pic:'jason_police',own:true},O(32,'T-shirt and track shorts',null,3,true),O(38,'Tank top and jeans','With sneakers, bandana and shades',6,true),O(45,'T-shirt and cargo shorts',null,6,true),O(35,'Boxers',null,1,true,false,true)]];
  // 0.6.5 the game's outfit list (engine neon_outfits.named_state + the named outfits offered): Lucia 3 in use, Jason full (11)
  const NS = (slot, pos, state, name, extra) => ({slot,pos,hidden:pos === 6,state,name:name || null,variant:null,named:null,pieces:state === 'outfit' ? 6 : 0,worn:false,clear:state === 'outfit',...extra});
  const LKEYS = ['563e915a','6d89bedc','880274e1','9c0b9d3b','9dc7a0b3','a1205245','b8a05664','ca6379ea','e251a9c6','fd375f91','fefd631d'];
  const NX = (n, name, variant, pieces, ps5, have, src) => ({n,name,variant:variant || null,pieces,src:src || 'leonida',ps5:!!ps5,have:have || null,trial:'outfit'});
  const NAMED = [{limit:10,inUse:3,room:7,
      slots:LKEYS.map((k,j)=>j === 0 ? NS(k,1,'outfit','Police',{named:0,pieces:7}) : j === 1 ? NS(k,2,'outfit','Outfit') : j === 2 ? NS(k,3,'outfit','Jumpsuit',{worn:true,clear:false}) : j === 3 ? NS(k,4,'leftover','Soldier') : NS(k,j + 1,'empty')),
      items:[NX(0,'Police',null,7,false,'563e915a','both'),NX(3,null,null,6,false,null,'modded'),NX(4,'Jumpsuit',null,4,true),NX(5,'Mall Rats',null,5,true),NX(7,'Prologue','hood up',7,true),NX(10,"Dealer's Choice",null,5,true),NX(29,'Overnight Charges','bunny pyjamas',5,true,null,'game'),NX(1005,'Workout',null,3,false,null,'preset')]},
    {limit:10,inUse:11,room:0,
      slots:LKEYS.map((k,j)=>NS(k,j + 1,'outfit',['Soldier','Jumpsuit','Outfit',null,'Police'][j % 5],j === 8 ? {worn:true,clear:false} : {})),
      items:[NX(13,'The Cartel Heist',null,13,true),NX(14,'VCIA Takedown',null,8,true),NX(17,'Soldier',null,19,true),NX(1,null,null,5,false,null,'modded'),
        // 2026-12-06: the owner's PS5 photos (engine rims/outfits.json 'photos') on the outfits with exactly those garments
        {...NX(6,'SWAT',null,12,true),pic:'jason_list_swat'},{...NX(8,'Nudist',null,9,true),pic:'jason_list_nudist'},
        // 2026-12-07: our copy of a photographed look ('preset', a plain name): the Look book shows the photo's name
        {...NX(1050,'8 garments',null,8,false,null,'preset'),pic:'jason_list_dirt_bike'}]}];
  const PHOTOS = [{base:null,adult:['jason_list_nudist','jason_list_officer_xxx']},
    {base:{pic:'jason_base',name:'Hawaiian Shirt, Tank & Pants'},adult:['jason_list_nudist','jason_list_officer_xxx'],
      names:{jason_list_swat:'SWAT',jason_list_nudist:'Nudist',jason_list_dirt_bike:'Dirt Bike'},
      // 2026-12-07 Look book: the game's own outfits (his PS5 photos, Wardrobe -> Outfits n / 50)
      game:[{n:2,name:'Hawaiian Shirt, Tank & Pants',pic:'jason_base',group:'everyday',note:null,base:true},
        {n:3,name:'Pastel Linen Suit & Slip-Ons',pic:'jason_game_03_pastel_linen_suit_slip_ons',group:'everyday',note:'Part of Vintage Vice City Pack',base:false},
        {n:17,name:'Big Shots Workwear',pic:'jason_game_17_big_shots_workwear',group:'work',note:null,base:false},
        {n:31,name:'Stock 305 Fit',pic:'jason_game_31_stock_305_fit',group:'brands',note:'Part of Ultimate Edition',base:false},
        {n:37,name:'Eris Elite Gear',pic:'jason_game_37_eris_elite_gear',group:'brands',note:null,base:false},
        {n:48,name:'Bathrobe',pic:'jason_game_48_bathrobe',group:'home',note:'Loungewear for use in safehouse',base:false}]}];
  function outfits(inv, scene, policy) {
    if (!policy?.release?.presets) throw {code:'not_released'};
    const kinds = policy.presetKinds || [], free = inv === 0 ? ['85cfe63f','d7dcbfc1'].map(slot=>({slot,kind:'activity'})).filter(x=>kinds.includes(x.kind)) : kinds.includes('set') ? [{slot:'13cbed55',kind:'set'}] : [];
    const worn = scene === 'outfit_presets' && inv === 0 ? 1 : 0;
    if (scene === 'outfit_replace' && inv === 0) {   // 2026-12-05 outfit replace: every safe slot full, two of them ours
      const mine = {7:'548503aa',12:'85cfe63f'}, list = [O(7,'Bikini',null,2,false,true,true), ...OUTFITS[0].filter(o=>o.i !== 12 && o.i !== 0), {...O(12,'G-string',null,2,false,true,true),saved:true}, {...O(0,'+18 Lucia Full Body','Body only, no clothes',48,false,true,true),bodySet:true,wearing:true,slot:'a714bf1a',dropWorn:true}];
      return {kind:'outfits',ok:true,version:CATALOG.version,inv,room:0,free:[],drops:2,active:'a714bf1a',preferred:'a714bf1a',main:'9d26590d',outfitwear:1,named:namedFor(inv, policy),photos:PHOTOS[inv],
        items:list.map(o=>({...o,...(mine[o.i] ? {slot:mine[o.i],drop:true} : {}),locked:!!o.trial && !policy.trials}))};
    }
    return {kind:'outfits',ok:true,version:CATALOG.version,inv,room:free.length,free,active:'9d26590d',preferred:worn ? '85cfe63f' : '9d26590d',main:'9d26590d',outfitwear:worn,named:namedFor(inv, policy),photos:PHOTOS[inv],
      items:(OUTFITS[inv] || []).map(o=>({...o,locked:!!o.trial && !policy.trials}))};
  }
  function namedFor(inv, policy) { const N = NAMED[inv]; return {...N,slots:N.slots.map(s=>({...s})),items:N.items.map(x=>({...x,locked:!!x.trial && !policy.trials}))}; }
  function catalog(kind, inv, scene, policy) {
    const p = policy || policyFor('user');
    if (scene === 'catalog_error' && kind === 'weapons') throw {code:'catalog_missing'};
    if (kind === 'vehicles') { const v = vehicles(scene, p); (v.items || []).forEach((x,k)=>{ x.own = x.owned && k % 5 !== 4 ? [{k:'0000a1b2',plate:'BOB  RU',plateWhy:'no_plate',rim:'rim_street_002',paint:null,mods:{}},{k:'0000c3d4',plate:'HRP  RB9',plateWhy:null,rim:'rim_street_003',paint:null,mods:{}}].slice(0, k % 2 + 1) : []; x.studio = {rim:k % 5 === 4 ? null : 'rim_street_00' + (k % 6 + 1),paints:k % 3 ? ['a1b2c301','a1b2c302','a1b2c303','a1b2c304'].slice(0, k % 4 + 1) : [],paintNow:null,mods:k % 2 ? {} : {'Spoiler':{now:null,opts:[['5f0a0001','furia_spoiler_histr_12','Spoiler 12'],['5f0a0002','furia_spoiler_histr_30','Spoiler 30']],pics:['furia_spoiler_histr_12','furia_spoiler_histr_30'],spots:{'furia_spoiler_histr_12':[62,24,84,38]}},'Splitter':{now:'5f0a0011',opts:[['5f0a0011','furia_splitter_histr_03','Splitter 3'],['5f0a0012','furia_splitter_histr_21','Splitter 21']],pics:['furia_splitter_histr_03','furia_splitter_histr_21']},'Roof Attachments':{now:null,opts:[['5f0a0021','furia_roof_att_offr_mnt_02','Roof rack 2']],pics:[]}},car:k % 4 === 3 ? null : [{pic:'buffalo',w:[56.2,61.9],b:[4.5,25.2,95.8,74.8],w2:[14.2,45.9],d:17.1,body:true,rf:[51.5,55.8,61.0,68.0],rr:[11.0,40.8,17.5,51.0]},{pic:'akane',w:[52.9,67.7],b:[4.2,19.0,95.8,81.2],w2:[11.1,50.4],d:17.2,body:true,rf:[48.2,61.5,57.5,73.8],rr:[8.0,45.2,14.2,55.5]},{pic:'sultan',w:[46.0,73.5],b:[8.2,30.0,81.8,84.2],w2:[75.0,54.5],d:11.8},{pic:'dominator',w:[55.0,65.2],b:[9.8,30.5,83.2,78.5],w2:[77.2,54.2],d:4.8},{pic:'bison',w:[43.8,72.8],b:[11.0,31.0,82.5,80.2],w2:[75.0,52.5],d:11.8}][k % 5]}; }); const own = (v.items || []).filter(x=>x.id !== 'pulsebike'), where = ['garage','personal','garage','pool','exclusive','garage','impound'];
      v.mine = own.slice(0, 14).map((x,k)=>({g:String(9007199254740000 + k * 7),id:x.id,name:x.name,where:where[k % where.length],garage:where[k % where.length] === 'garage' ? 'Vinewood house' : null,plate:k % 3 === 2 ? '' : ['BOB RU','HRP RB9','LUC 22','JSN 7','VC 101'][k % 5],pending:k === 9,k:x.own?.[0]?.k || '',plateWhy:where[k % where.length] === 'garage' ? null : 'not_parked',swap:k !== 6,last:where[k % where.length] === 'personal',street:['personal','pool'].includes(where[k % where.length]),drive:k === 3 ? ['p'] : [],driveN:k === 3 ? {p:1} : {},spot:where[k % where.length] === 'garage'}));
      // 0.8.5: the Vehicles scenes have a garage (neon_vehicles.garage_map): the garage cars of Your cars and 2 free spots
      if (['vehicles','test_mode'].includes(scene)) { const inG = v.mine.filter(c=>c.spot).map(c=>c.g);
        v.garages = [{g:'7700000000000001',prop:'a1b20000',name:'Vinewood house',spots:inG.length + 2,cars:Object.fromEntries(inG.map((g,k)=>[String(k), g]))}]; }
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
    (WARD_TYPES[n] || []).forEach(([name, group, code, cat, styles, colours, cut], ty) => { for (let s = 1; s <= styles; s++) for (let k = 1; k <= colours; k++) {
      c[cat] = (c[cat] || 0) + 1;
      out.push({i, cat, label:`${cat} ${String(c[cat]).padStart(4,'0')}`, owned:i % 6 === 0 || (ty < 3 && s === 1 && k === 1), name, group, style:s, colour:k, cut, code:`${code}_${String(s).padStart(3,'0')}_${String(k).padStart(3,'0')}`, item:(0x5fad1b6c + i * 7919 >>> 0).toString(16).padStart(8,'0'), trial:false, pic:name === 'Sneakers' ? `${code}_${String(s).padStart(3,'0')}` : null,
        slot:(0x7a3c0000 + ty).toString(16), worn:ty < 3 && s === 1 && k === 1,   // 2026-12-05: body slot; the first of shoes, top, bottoms is worn
        story:i % 41 === 5, watch:i % 53 === 7, dropped:false});   // 0.6.5: "select all" leaves story pieces and watches out
      i++;
    } });
    (WARD_EXTRAS[n] || []).forEach(([name, group, code, trial], k)=>out.push({i:first + k, cat:'Other', label:`Piece ${String(k + 1).padStart(4,'0')}`, owned:n === 0 && k === 0, name, group, style:k + 1, colour:2, cut:null, code:`${code}_00${k + 1}_002`, item:(0x1e2f0834 + k * 104729 >>> 0).toString(16).padStart(8,'0'), trial, slot:(0x7a3c0010 + k).toString(16), worn:false}));
    return out;
  }
  // The rows the engine sends for the kinds the policy releases (public_state leaves out the others), with the phone
  // list's numbers of the scene.
  function withPolicy(s, scene, policy) {
    s.catalog = {...CATALOG}; s.policy = policy;
    const phone = phoneFor(scene, policy), worn = scene === 'outfit_presets';
    for (const slot of s.slots || []) {
      slot.items = slot.items.filter(i=>!['phonecars','gunkits','presets','outfitwear','garments','named'].includes(i.kind) || policy.release[i.kind === 'named' ? 'presets' : i.kind]);
      for (const i of slot.items) if (i.kind === 'phonecars') Object.assign(i,{value:phone.rows,max:phone.rows + phone.room,rows:phone.rows,cars:phone.cars,pending:phone.pending,rule:phone.rule,room:phone.room,why:phone.why,itemsMax:phone.itemsMax});
      if (worn) for (const i of slot.items) if (i.kind === 'outfitwear' && i.inv === 0) i.value = 1;   // Lucia wears an outfit this editor put in
      if (policy.presetKinds?.includes('set')) for (const i of slot.items) if (i.kind === 'presets' && i.inv === 1) Object.assign(i,{max:i.value + 1,free:1});
    }
    return s;
  }
  function create(id) {
    const entry = scenarios.find(x=>x.id === id);
    if (!entry) throw new Error(`Unknown demo scenario: ${id}`);
    let s, view = '', tab = '', load = null, picks = null, doc = null, comm, friends;
    if (entry.type === 'stage') s = stageState(entry.kind,id);
    else if (entry.type === 'error') {
      const code = entry.code;
      const kind = /pair/.test(code) || code === 'console_rejected' ? 'pair' : /upload|^saves_/.test(code) ? 'upload' : /^save_|no_change|tool_failed|^(not_released|trial_not_allowed|catalog_missing|no_credit_page|no_test_account|bad_kind|bad_slot|doctor_stale)$/.test(code) ? 'patch' : 'download';   // save_unreadable: Save Swap, a patch job; 0.4.0: the catalog codes come from Prepare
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
      if (id === 'key_change') { s = base('edit'); s.garlic = {...noKey('pending'),hasKey:true}; }      // 0.8.9: a new key for a PC that has one
      if (id === 'key_changed') { s = base('edit'); s.garlic = {hasKey:true,login:{status:'done',code:null,url:null,error:null,replaced:'new'}}; }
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
      if (['vehicles','vehicles_full','weapon_kit','outfit_presets','outfit_replace','clothing_names','catalog_error','about'].includes(id)) s = withPolicy(base('edit'), id, user);
      if (id === 'vehicles') { tab = 'vehicles'; load = [['vehicles',0]]; picks = {veh:['akane','avarus']}; }
      if (id === 'vehicles_full') { tab = 'vehicles'; load = [['vehicles',0]]; }
      if (id === 'weapon_kit') { tab = 'weapons'; load = [['weapons',0]]; picks = {guns:[[0,'autorifle_assault_default',{parts:{fa402287:'993f8bab'},finish:'2c65966e',wear:true}]],kit:[0,'autorifle_assault_default']}; }
      if (id === 'outfit_presets') { tab = 'presets'; load = [['outfits',0]]; picks = {presets:[[0,5,true]]}; }
      if (id === 'outfit_replace') { tab = 'presets'; load = [['outfits',0]]; picks = {drops:[[0,'548503aa']],presets:[[0,5,false]]};   // 2026-12-05: all safe slots full, Bikini makes room
        const r = s.slots[0].items.find(i=>i.kind === 'presets' && i.inv === 0); if (r) Object.assign(r, {value:r.max, free:0, freeByKind:{set:0,activity:0}}); }
      if (id === 'clothing_names') { tab = 'wardrobe'; load = [['wardrobe',0]]; picks = {ward:[[0,[1,2,3,2061,2064]]]}; }
      if (id === 'catalog_error') { tab = 'weapons'; load = [['weapons',0]]; }
      if (id === 'about') view = 'about';
      if (id.startsWith('doctor')) {
        const slot = id === 'doctor_healthy' ? 'sdimg_SAVEDATASARC0002' : 'sdimg_SAVEDATASARC0001', fixIds = ['story:ch5start:0','tracker:bb543995'];
        view = 'doctor';
        if (id === 'doctor_fixed') { s = base('upload'); Object.assign(s.slots[0],{modified:true,changes:[{kind:'doctor',from:0,to:2}]}); }
        doc = id === 'doctor_scan' ? {slot,data:doctor(slot),at:Date.now(),revealed:false}
          : id === 'doctor_fixed' ? {slot,before:doctor(slot),data:doctor(slot, fixIds),revealed:true,after:true,fixIds,mockFixed:fixIds}
          : {slot,data:doctor(slot),revealed:true};
      }
      if (id.startsWith('community')) {
        view = 'community';
        const open = id === 'community_item' || id === 'community_admin' ? 'c0ffee000001' : '', admin = id === 'community_admin';
        CM_LIVE = {}; CM_ME = {name:admin ? 'boss' : 'Player',admin};
        if (id === 'community_login') { s.commLogin = true; s.commUser = null; }   // 0.7.1: the free GTA app asks its own sign-in
        const items = community('comm_list',{admin}).items, th = open ? community('comm_comments',{id:open}) : null;
        comm = {tab:id === 'community_share' ? 'share' : 'get',items,me:{id:7,name:admin ? 'boss' : 'Player',admin},at:Date.now(),open,
          th:th ? {id:open,items:th.items,more:false,loading:false,error:'',count:th.count,text:'',sending:false,del:0} : null,vu:open ? '96' : '',vd:open ? '3' : '',
          share:id === 'community_share' ? {source:'demo-swap-1',card:community('comm_card',{source:'demo-swap-1'}),title:'Lucia 100% + every car',body:'Everything done, all cars in the garage.',tags:new Set(['100%','cars'])} : undefined};
      }
      if (id.startsWith('friends')) {
        view = 'friends';
        const now = Math.floor(Date.now() / 1000), items = FR_SENT.map((x,i)=>({...x,exp:now + 86400 - 3600 * (i * 5 + 2),made:now - 3600 * (i * 5 + 2)}));
        friends = {items,itemsAt:Date.now(),mode:{friends_ps5:'ps5',friends_code:'ps5',friends_get:'get',friends_receive:'get'}[id] || '',slot:'sdimg_SAVEDATASARC0002'};
        if (id === 'friends_code') friends.sent = {code:'K7QM4XPA',exp:now + 86400,label:'Back to the Coast',progress:99.6,made:now};
        if (id === 'friends_get') friends.code = 'H3RT9WNB';
        if (id === 'friends_receive') { s = stageState('patch','friend_check'); Object.assign(s.job,{kind:'friend',stage:'friend_check',progress:null}); }
      }
      if (id === 'user_locked') { s = withPolicy(base('edit'), id, policyFor('locked')); tab = 'vehicles'; load = [['vehicles',0]]; }
      if (id === 'test_mode') { s = withPolicy(base('edit'), id, policyFor('test')); tab = 'vehicles'; load = [['vehicles',0]]; picks = {veh:['akane','chino','dodo']}; }
      // 0.8.5: the garage planner's row (money.garage_move_rows) in the Vehicles scenes, so Your garages shows
      if (id === 'vehicles' || id === 'test_mode') s.slots[0].items.push({src:'garagemove',inv:0,idx:0,kind:'garagemove',name:'Cars moved between garages',value:0,max:1,garages:1});
      if (id === 'test_mode_tool') { s = withPolicy(base('edit'), id, policyFor('owner')); view = 'testmode'; }
      if (id === 'done_phone') { s = withPolicy(stageState('upload','uploaded'), id, user); Object.assign(s.slots[0],{modified:true,changes:[{kind:'phonecars',from:35,to:37},{kind:'gunkits',from:14,to:15}]}); }
      if (id.startsWith('subnet_')) {
        s = id === 'subnet_waiting' ? stageState('upload','waiting_console') : base(id === 'subnet_connect' ? 'pair' : id === 'subnet_download' ? 'download' : 'upload');
        s.console.sameSubnet = id === 'subnet_unknown' ? null : false;
        if (id === 'subnet_retry') Object.assign(s.job,{kind:'upload',status:'error',error:{code:'upload_failed',detail:'[demo] upload_failed'}});
      }
    }
    if (!s.policy) withPolicy(s, id, policyFor('user'));   // every other scene: a user build with every kind released
    return {way:['vehicles','vehicles_full','test_mode','user_locked','done_phone'].includes(id) ? 'phone' : undefined,state:s,consoles:id === 'empty' ? [] : [{...consoleData}],view,tab,load,picks,doctor:doc,community:comm,friends,
      presetTab:['outfit_presets','outfit_replace'].includes(id) ? 'normal' : undefined};   // 0.6.5: these two scenes show the Wear now tab
  }
  // Community saves (2026-12-05 Trial): what the engine answers (engine/app.py comm_*), with demo saves shared by players.
  // No photos in the demo (they come from the Astra XO server through the engine's /pic/k route).
  const SUM = (bank, cars, w, v, o, map) => ({money:{bank,cash:Math.round(bank / 40)},garage:{cars,garages:6,spots:60,free:60 - cars},chars:[{weapons:{v:w,max:24},variants:{v,max:130},outfits:{v:o,max:60}},{weapons:{v:w - 2,max:24},variants:{v:v - 10,max:130},outfits:{v:o - 5,max:60}}],progress:{map:{v:map,max:100},collectibles:{v:Math.round(map * .9),max:90},records:{v:Math.round(map / 2),max:50}}});
  const COMM = [
    {id:'c0ffee000001',title:'Lucia 100% + every car',body:'Story done, all 130 variants, every car in the garage.\nHave fun!',tags:['100%','cars','weapons'],info:{v:1,mission:'The End of the Road',progress:100,size:2565888,summary:SUM(950000000,58,24,130,60,100)},size:2565888,sha256:'a'.repeat(64),photos:0,checked:true,downloads:412,ups:96,downs:3,comments:4,author:'ViceKing',created_at:1796470000,mine:false,vote:'up',got:false},
    {id:'c0ffee000002',title:'Jason police outfit',body:'The full police kit on Jason.',tags:['outfits'],info:{v:1,mission:'Back to the Coast',progress:66,size:2309712,summary:SUM(12000000,14,18,40,22,64)},size:2309712,sha256:'b'.repeat(64),photos:0,checked:true,downloads:188,ups:54,downs:1,comments:2,author:'Player',created_at:1796460000,mine:true,vote:'',got:false},
    {id:'c0ffee000003',title:'Rich start: $999M at mission 5',body:'',tags:['money','story'],info:{v:1,mission:'Fresh Start',progress:12,size:1712256,summary:SUM(999000000,6,9,12,8,15)},size:1712256,sha256:'c'.repeat(64),photos:0,checked:false,downloads:96,ups:12,downs:5,comments:1,author:'Leonida_Lu',created_at:1796400000,mine:false,vote:'up',got:true},
    {id:'c0ffee000004',title:'All gold + camo weapons',body:'Gold and camo on every gun for both.',tags:['weapons'],info:{v:1,mission:'Back to the Coast',progress:71,size:2113632,summary:SUM(40000000,22,24,130,30,70)},size:2113632,sha256:'d'.repeat(64),photos:0,checked:true,downloads:57,ups:20,downs:0,comments:0,author:'GunRunner',created_at:1796300000,mine:false,vote:'',got:false},
    {id:'c0ffee000005',title:'Lucia beach looks',body:'',tags:['outfits','18+'],info:{v:1,mission:'Back to the Coast',progress:48,size:2111008,summary:SUM(3000000,9,12,30,44,40)},size:2111008,sha256:'e'.repeat(64),photos:0,checked:false,downloads:33,ups:9,downs:2,comments:1,author:'Miami_Nights',created_at:1796200000,mine:false,vote:'',got:false},
    {id:'c0ffee000006',title:'Garage full of supercars',body:'Every garage spot filled.',tags:['cars'],info:{v:1,mission:'The End of the Road',progress:93,size:2334928,summary:SUM(250000000,60,20,90,35,93)},size:2334928,sha256:'f'.repeat(64),photos:0,checked:true,downloads:21,ups:7,downs:0,comments:0,author:'Ocelot',created_at:1796100000,mine:false,vote:'',got:false},
  ];
  // the thread of each demo save (oldest first); op: written by its sharer
  const CMTS = {
    c0ffee000001:[{n:11,author:'Leonida_Lu',body:'Works perfectly, thank you! All cars are there.',created_at:1796471000,op:false,mine:false,admin:false},
      {n:12,author:'ViceKing',body:'Glad you like it. Upload it and restart the game once.',created_at:1796472000,op:true,mine:false,admin:false},
      {n:13,author:'Miami_Nights',body:'Is the money safe to use in story mode?',created_at:1796476000,op:false,mine:false,admin:false},
      {n:14,author:'boss',body:'Yes. Keep your backup, and enjoy!',created_at:1796478000,op:false,mine:false,admin:true}],
    c0ffee000002:[{n:21,author:'GunRunner',body:'Love this outfit!',created_at:1796461000,op:false,mine:false,admin:false},{n:22,author:'Player',body:'Thanks!',created_at:1796462000,op:true,mine:true,admin:false}],
    c0ffee000003:[{n:31,author:'Ocelot',body:'Nice start.',created_at:1796401000,op:false,mine:false,admin:false}],
    c0ffee000005:[{n:51,author:'ViceKing',body:'Cool looks.',created_at:1796201000,op:false,mine:false,admin:false}],
  };
  // the demo keeps what you write / delete until the next scene (cmLive), as the server would; me: who writes
  let CM_LIVE = {}, CM_ME = {name:'Player',admin:false};
  const cmLive = id => CM_LIVE[id] || (CM_LIVE[id] = (CMTS[id] || []).map(c=>({...c})));
  // Share with Friends in the demo: codes are made up here and nothing leaves the page
  const FR_SENT = [{code:'P4ZD8KQM',label:'Lucia 100% + every car',progress:100},{code:'W2NC6RTA',label:'Manual save 2',progress:61.3}];
  let frDemo = 0;
  function community(action, body = {}) {
    if (action === 'friend_send') { const now = Math.floor(Date.now() / 1000), abc = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789', code = Array.from({length:8},(_,i)=>abc[(frDemo * 7 + i * 13 + 5) % abc.length]).join(''); frDemo++;
      return {code,exp:now + 86400,label:body.slot ? 'Back to the Coast' : 'Folder save',progress:99.6,made:now}; }
    if (action === 'friend_sent') { const now = Math.floor(Date.now() / 1000); return {items:FR_SENT.map((x,i)=>({...x,exp:now + 86400 - 3600 * (i * 5 + 2),made:now - 3600 * (i * 5 + 2)}))}; }
    if (action === 'friend_delete') return {ok:true};
    if (action === 'comm_signin') return {name:String(body.username || 'player').trim().toLowerCase(),made:body.create === true};   // demo: any name and password
    if (action === 'comm_signout') return {ok:true};
    if (action === 'comm_list') {
      const q = String(body.q || '').toLowerCase();
      let items = COMM.filter(i=>!q || [i.title,i.body,i.author,...i.tags].join(' ').toLowerCase().includes(q));
      if (body.sort === 'mine') items = items.filter(i=>i.mine);
      if (body.sort === 'top') items = [...items].sort((a,b)=>b.downloads - a.downloads);
      if (body.sort === 'best') items = [...items].sort((a,b)=>(b.ups - b.downs) - (a.ups - a.downs));
      return {items:items.map(i=>({...i,tags:[...i.tags],info:i.info,...(body.admin ? {real:{ups:i.ups,downs:i.downs},reports:i.id === 'c0ffee000005' ? 2 : 0,hidden:i.id === 'c0ffee000005'} : {})})),more:false,me:{id:7,name:body.admin ? 'boss' : 'Player',admin:body.admin === true}};
    }
    if (action === 'comm_card') return {id:body.source,user:'Friend_99',subtitle:'(Autosave) Back to the Coast',file:'memory.dat',size:2565888,info:{v:1,mission:'(Autosave) Back to the Coast',progress:99.6,size:2565888,summary:SUM(950000000,58,24,130,60,100)},
      doctor:{ok:true,count:2,tips:0,fixable:2,problems:[{id:'story:ch5start:0',kind:'story',level:'problem',fix:true,auto:true,who:0,n:3,of:12},{id:'tracker:bb543995',kind:'tracker',level:'problem',fix:true,auto:true,car:'Pegassi Toros'}]}};
    if (action === 'comm_share') return {id:'c0ffee0000ff',checked:true};
    if (action === 'comm_vote') { const i = COMM.find(x=>x.id === body.id) || {}, was = i.vote || '', v = body.vote === 'none' ? '' : body.vote;
      return {ok:true,ups:i.ups - (was === 'up' ? 1 : 0) + (v === 'up' ? 1 : 0),downs:i.downs - (was === 'down' ? 1 : 0) + (v === 'down' ? 1 : 0),vote:v}; }
    if (action === 'comm_votes') return {ok:true,ups:body.ups,downs:body.downs};
    if (action === 'comm_comments') { const l = cmLive(body.id).map(c=>({...c})); return {ok:true,items:l,more:false,count:l.length}; }
    if (action === 'comm_comment') { const l = cmLive(body.id), op = COMM.find(x=>x.id === body.id)?.author === CM_ME.name;
      const c = {n:Math.max(900, ...l.map(x=>x.n)) + 1,author:CM_ME.name,body:String(body.body || ''),created_at:1796484000,op,mine:true,admin:CM_ME.admin};
      l.push(c); return {ok:true,comment:{...c},count:l.length}; }
    if (action === 'comm_comment_del') { const l = cmLive(body.id), k = l.findIndex(x=>x.n === body.n); if (k >= 0) l.splice(k, 1); return {ok:true,count:l.length}; }
    if (action === 'comm_report') return {ok:true,hidden:false};
    if (action === 'comm_moderate') return {ok:true,hidden:body.action === 'hide'};
    return {ok:true};
  }
  // Save Doctor (2026-12-05 Trial): what /api/doctor answers for a demo save (engine/save_doctor.py scan). The first save has
  // two problems Fix all covers, a car it cannot change (not parked in a garage) and a tip; the second is healthy. fixed:
  // the ids fixed already (they are gone from the answer, as after a real fix).
  const DOC_MISSIONS = [['thrillbillies','Thrillbillies'],['creditcheck','Credit Check'],['hiddencharges','Hidden Charges'],['toomuchbaggage','Too Much Baggage'],['birdinthehand','Bird in the Hand'],['cellerichain','Climbing the Cellerichain']];
  // Claude Lab (owner copy only): two requests, one answered, one save back from Claude
  function lab() {
    const now = Math.round(Date.now() / 1000);
    return {folder:'C:\Users\demo\Documents\Astra XO Lab',
      requests:[{id:'2026-12-05 21-40-10 Back to the Coast',note:'Change Lucia outfit to the beach one and check why the closet looks empty.',sent:now - 600,source:{user:'Player',subtitle:'Back to the Coast',file:'SARC0002'},file:'SARC0002',reply:null,replied:null},
        {id:'2026-12-05 19-02-44 Fresh Start',note:'Why does the mod shop not take my Chavos?',sent:now - 9000,source:{user:'Player',subtitle:'Fresh Start',file:'SARC0001'},file:'SARC0001',reply:'It has an advanced tracker. I took it out. The fixed save is in Save Swap as Claude: Fresh Start (no tracker).',replied:now - 8000}],
      results:[{id:'c1',user:'Claude',subtitle:'Fresh Start (no tracker)',file:'SARC0001',progress:57.3,saved:now - 8000}],
      sources:[{id:'s1',user:'Player',subtitle:'Back to the Coast',file:'SARC0002',progress:100,saved:now - 3600},{id:'s2',user:'Player',subtitle:'Fresh Start',file:'SARC0001',progress:57.3,saved:now - 7200},{id:'s3',user:'Folder: Mods',subtitle:'Max save',file:'memory.dat',progress:100,saved:now - 86400}]};
  }
  function doctor(slot, fixed = []) {
    const sick = slot !== 'sdimg_SAVEDATASARC0002';
    const all = sick ? [
      {id:'broken:registry:0',kind:'broken',level:'problem',who:0,inv:0,what:'registry',n:2,fix:true,auto:true},
      {id:'story:ch5start:0',kind:'story',level:'problem',who:0,set:'ch5start',mission:'birdinthehand',gate:'startingfromzero',blocks:['birdinthehand'],n:13,of:13,fix:true,auto:true,take:12,kept:1,keptWhy:['worn'],items:[]},
      {id:'hidden:0',kind:'hidden',level:'problem',who:0,n:48,owned:2296,fix:true,auto:true,take:0,kept:0,items:[]},   // 2026-12-06: bought clothes the wardrobe hides
      {id:'tracker:bb543995',kind:'tracker',level:'problem',who:null,car:'Dinka Chavos XS',carId:'chavosxs',plate:'DEMO 005',where:'garage',garage:2,garageName:'NE 15th Street Garage',trackerKind:'advanced',words:1,rows:1,fix:true,auto:true,why:null},
      {id:'tracker:eb73638f',kind:'tracker',level:'problem',who:null,car:'Pegassi Toros',carId:'toros',plate:'DEMO 003',where:'personal',garage:null,garageName:null,trackerKind:'integrated',words:1,rows:0,fix:false,auto:false,why:'not_parked'},
      {id:'watch:1',kind:'watch',level:'tip',who:1,n:3,fix:true,auto:false,take:3,kept:0,keptWhy:[],items:[]}
    ] : [];
    const problems = all.filter(p=>!fixed.includes(p.id)).map(p=>({...p}));
    const done = sick ? {slamdunk:true,thrillbillies:true,creditcheck:true,hiddencharges:true,toomuchbaggage:true,deliverymethod:true,startingfromzero:false,birdinthehand:false,cellerichain:null}
      : {slamdunk:true,thrillbillies:true,creditcheck:false,hiddencharges:false,toomuchbaggage:false,deliverymethod:false,startingfromzero:false,birdinthehand:false,cellerichain:null};
    const of = kind => problems.filter(p=>p.kind === kind).map(p=>p.id);
    const stuck = [...DOC_MISSIONS.map(([key,name])=>({key,kind:'mission',name,done:done[key],ids:problems.filter(p=>p.kind === 'story' && p.blocks.includes(key)).map(p=>p.id)})),
      {key:'other',kind:'mission',name:null,done:null,ids:of('story')},{key:'modshop',kind:'situation',name:null,done:null,ids:of('tracker')},
      {key:'hideout',kind:'situation',name:null,done:null,ids:of('watch')},{key:'wardrobe',kind:'situation',name:null,done:null,ids:of('hidden')},{key:'load',kind:'situation',name:null,done:null,ids:[...of('broken'), ...of('size')]}];
    // as engine/save_doctor.py: CHECKS and _score
    const checks = [['structure',['broken']],['story',['story']],['wardrobe',['hidden']],['variants',['variants']],['cars',['tracker']],['wheels',['wheels']],['watch',['watch']],['size',['size']]]
      .map(([key,kinds])=>({key,n:problems.filter(p=>kinds.includes(p.kind)).length,bad:problems.filter(p=>kinds.includes(p.kind) && p.level === 'problem').length}));
    const score = Math.max(5, 100 - [...new Set(problems.map(p=>p.kind))].reduce((a,k)=>{ const bad = problems.filter(p=>p.kind === k && p.level === 'problem').length; return a + (bad ? Math.min(30, 18 + 2 * bad) : 5); }, 0));
    return {ok:true,size:sick ? 1710962 : 1468416,room:31457280,problems,checks,score,count:problems.filter(p=>p.level === 'problem').length,tips:problems.filter(p=>p.level === 'tip').length,
      fixable:problems.filter(p=>p.auto).length,missions:done,missionsKnown:true,trackerRemoval:'available',stuck,slot,prepared:fixed.length > 0,trial:true};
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
  // 2026-12-07 Trial: /api/car_looks, two saved looks (a car this save has not, a car it has)
  function carLooks() {
    return {looks:[{id:'look00000001',model:'buccaneer',name:'Leopard Buccaneer',car:"'65 Albany Buccaneer",n:172,from:'JazzBuzz69 · The End of the Road',plate:'FUN',added:1796000000,parts:'0000000a'.repeat(172)},
      {id:'look00000002',model:'emerus',name:'Progen Emerus',car:'Progen Emerus',n:150,from:'Friend_99 · Manual save 2',plate:'ZOOM',added:1795900000,parts:'0000000b'.repeat(150)}]};
  }
  function swapCars(id) {
    const ids = ['akane','avarus','buccaneer','emerus','alvinov1','chino','pulsebike','dodo','akane','comets2','buffalo'], where = ['personal','garage','garage','exclusive','pool','garage','impound'];
    const n = String(id).length % 2 ? 11 : 5;
    return {id, cars:ids.slice(0, n).map((x,k)=>({name:x === 'pulsebike' ? 'Pulsebike' : x.charAt(0).toUpperCase() + x.slice(1), where:where[k % where.length], garage:null, plate:k % 3 ? 'DEMO ' + k : '', pending:k === 4, id:x, pic:x === 'pulsebike' ? null : x, cls:'sports', look:k === 4 ? null : ('0000000' + (k + 1)).slice(-8), lookId:k === 4 ? null : 'demo' + ('0000000' + (k + 1)).slice(-8)})),
      summary:{money:{bank:1250000,cash:20000,savings:500000},garage:{cars:n,garages:6,spots:9,free:2,limit:40,cut:0,cutNames:[]},chars:[{weapons:{v:62,max:114},variants:{v:40,max:125},clothes:{v:900,max:2271},outfits:{v:5,max:23},skills:{full:2,of:4}},{weapons:{v:58,max:114},variants:{v:31,max:125},clothes:{v:850,max:2204},outfits:{v:4,max:23},skills:{full:1,of:4}}],progress:{map:{v:520,max:888},collectibles:{v:300,max:1607},records:{v:80,max:212}}}};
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
  // 0.7.6 Outfit editor (Trial): /api/outfit_editor's shape (Save Garage's outfiteditor.read + the page's piece list), sample pieces
  function outfitEditor() {
    const P = (id, label, cat, slot) => ({id, state:'44e21c90', name:null, label, labelParts:null, slot, slotName:null, cat, catalog:'mine', owned:true, worn:false, seen:true});
    const L = [P('a5ac3cfb','Baggy Jeans (Medium Faded Indigo), style 44, colour 31','bottoms','7b3af719'), P('06ac526e','Sessanta Nove Romper (Black Monogrammed Twill), style 8, colour 1','tops','7b3af719'),
      P('2beab321','Twisted Strap Stilettos (Pale Gold), style 2, colour 1','shoes','85fc2386'), P('7c0f552b','Double Bridge Aviators (Gold & Black Lens), style 1, colour 1','glasses','671df70d'),
      P('3afc6f73','Raffia Panama Hat (Light with Black Band), style 1, colour 1','hats','a037e99f'), P('11aa22bb','Crewneck T-shirt (White), style 35, colour 24','tops','1c2d3e4f'), P('22bb33cc','High-Top Sneakers (Red), style 3, colour 2','shoes','85fc2386')];
    const J = [P('33cc44dd','Cargo Shorts (Khaki), style 5, colour 1','bottoms','7b3af719'), P('44dd55ee','Tank Top (Black), style 2, colour 1','tops','1c2d3e4f'), P('55ee66ff','Flip-Flops (Blue), style 1, colour 3','shoes','85fc2386')];
    const slots = (kits, worn) => ['880274e1','563e915a','11111111','22222222','33333333','44444444','55555555','66666666','77777777','88888888','99999999'].map((slot, i)=>({slot, empty:!kits[i], leftover:false, label:kits[i] ? 'cbe62f7c' : '00000000', labelName:kits[i] ? 'Outfit' : null, flag:0, kits:kits[i] || [], listed:slot !== '66666666'}));
    const ch = (key, list, kits, cur) => ({key, problem:null, problemDetail:null, current:{slot:'9d26590d', preferred:'9d26590d', kits:cur, wornElsewhere:[], takeOff:[]}, slots:slots(kits), labels:[{hash:'cbe62f7c', name:'Outfit'}, {hash:'5f04e6e1', name:'Bird in the Hand'}], states:[{hash:'44e21c90', name:'base'}], owned:list.map(p=>p.id), pieces:list});
    return {feature:'outfit_editor', maxKits:60, generic:'cbe62f7c', risk:'experimental', characters:[ch('lucia', L, [[L[1], L[2], L[3]]], [L[0], L[2]]), ch('jason', J, [], [J[0], J[1]])]};
  }
  // 2026-12-08 Pocket items (Trial): /api/pocket's shape (Save Garage's consumables.read)
  function pocket() {
    const C = [['adrenaline','consumable_pocket_bullshark_001','Adrenaline',3],['zombix','consumable_pocket_pills_001','Zombix',5],['cigarettes','consumable_pocket_cigarettes_001','Cigarettes',40],['cigar','consumable_pocket_cigars_001','Macizo Cigar',3]];
    const ch = (key, name, have) => ({key,name,problem:null,items:4000,itemsFree:1328,consumables:C.map(([k,nm,label,max],j)=>{ const v = have[j] || 0; return {id:(0x10000000 + j).toString(16),key:k,name:nm,label,value:v,max,state:!v ? 'add' : v < max ? 'raise' : v === max ? 'full' : 'over'}; })});
    return {feature:'consumables',risk:'experimental',itemLimit:4095,itemMax:5328,characters:[ch('lucia','Lucia',[1,0,40,0]),ch('jason','Jason',[3,2,0,0])]};
  }
  return Object.freeze({scenarios,stages,errors,create,history,health,swapSources,swapCars,carLooks,catalog,wardrobe,lookup,testPolicy,phone,fsList,studio,doctor,community,lab,outfitEditor,pocket});
})();
