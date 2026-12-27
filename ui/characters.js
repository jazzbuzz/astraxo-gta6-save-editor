'use strict';
// 2026-12-11 Characters (Trial, the owner's build only; he: "we need a category only for [NPC] to switch, like Mandy to
// switch it to Lucia or whatever, all his characters"). One category, two parts, On Lucia and On Jason: a card for each look
// (engine/characters.py), one pick for each character, "With their clothes", and the way back to the own look.
// app.js asks for this file only when the engine sends the looks (state.characters), gives its helpers (ctx), draws pane()
// in the category and sends change(n) with the row's 0 -> 1 change in /api/patch:
//   {src: 'characters', inv, idx: 0, value: 0, newValue: 1, now, look: an id | 'own', clothes: true | false}
// A card says only what is known of its look ('seen' from the engine). Its picture is a file of this build (pic from the
// engine); without one it shows the first letters on a tile, and a file that does not load never shows a broken picture
// (app.js PIC_SEEN). What the words say about the kept copy comes from state.characters.kept ('here': this save slot's own
// copy, 'same': the save has that very look on now); the copy stays in the engine.
// 2026-12-14 (the owner: "Yes, add them"): Save Garage's other looks too, 482 for Lucia and 764 for Jason. A long list
// gets a search, four filters and "Show more" (STEP cards at a time, the best known first); the look that is on and the one
// picked are always drawn. Clothes that nobody has seen work ('try') go on only with the second switch, off at first.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
// 2026-12-15 (1.2.6, Trial; the owner: "Make it better then him and more advanced!"): a Body part under the looks, Save Garage's
// Body sliders by NotHGM (credit on the page): the game's 35 body controls, body presets of looks known to show, Reset body,
// Undo per slider and for all, Before -> after, his body codes (SGBODY1-), and notes where a look and the sliders meet.
// 2026-12-16 (the owner: "adding aliens, swapping them with characters like Lucia or Jason"): the alien and other monsters, with
// a filter. One with a body of its own ('ownBody') keeps the player's clothes; a switch of its own, off at first, takes them off
// (nobody has tried that). With a look there are the steps in the game: two loads before a save, because the game took faces
// off that were saved after the first one. 'fell': the look that the game took off, with a button to put it on again.
// 2.1.17 (Trial): a look whose clothes nobody has seen work brings only those with drawing data (engine/characters.py LOOK CLOTHES
// THAT SHOW): one line under the clothes switch says how many can show (looks()' 'fit'); none: the switch is off for it. A "How to"
// box on top gives the steps (the owner: "So this do this, then do this, then do that ... so people know what to do").
(() => {
  const COPY = {
    en: {name: 'Character Swap', hint: 'Be Mandy, Vicki and more', intro: 'Lucia or Jason gets the look of another character: face, hair, body and clothes. One pick each, and a way back. Hair and beard get the nearest colour the barber has.',
      warn: 'New: keep a backup of your save.', warnText: 'Only the look changes. The voice and the story stay Lucia’s and Jason’s. In the game, load the save as Jason first, then switch to Lucia. If the look does not show, do not save: load the save once more.',
      on: 'On {who}', nowOwn: 'Now: {who}’s own look', nowLook: 'Now: {name}', nowDressed: 'Now: {name}, with their clothes', nowMixed: 'Now: parts of another look', clothes: 'With their clothes',
      ps5: 'Tested on a PS5', saves: 'Seen working in players’ saves', never: 'Never tried', bare: 'Not tried without their clothes', face: 'only face and hair', onNow: 'On now', dress: 'Add the clothes', undress: 'Take the clothes off',
      back: 'Back to {who}', backCopy: '{who}’s own look was kept on this PC on {date}. It comes back exactly, clothes too.', backOther: '{who} gets the face, hair and body kept on this PC from {slot}, {date}, and keeps the clothes worn now.',
      backStart: '{who}’s own look is not kept on this PC. {who} gets the look the game starts with and keeps the clothes worn now.', noTattoos: 'Tattoos of {who} do not come back either.', loadIt: '{name}: in the game, open Load Game and pick this save by hand. After a normal start {who} may show instead.', kept: '{who}’s own look was kept on this PC on {date}. This save has it now.',
      layout: 'This save keeps the look of {who} in a way this page does not know, so no look can be picked here.',
      picksOut: 'Your saved outfits and “Wear it now” picks for {who} are out of this edit: they cannot go with a look. They come back when you take the look off again.',
      offSave: '{who} has the look of {name} in this save.', offPick: 'The look of {name} is picked for {who} in this edit.', offBack: '“Back to {who}” is picked in this edit.',
      offTail: 'Saved outfits and “Wear it now” do not go with a look, so they are off for {who} here. The other outfit tabs and the clothes still work.', offMixed: 'another character',
      ownFirst: 'To wear saved outfits again, put {who}’s own look back first: “Back to {who}”.',
      again: 'Put it on again', againText: 'The look of {name} is not written here the way this version does it. If it does not show in the game, pick it once more.', riskText: 'Some pieces of {name} can come off after the next save in the game{list}. Pick it once more, and they stay.', tries: 'Also clothes nobody has tried', tryMark: 'Clothes never tried', whole: 'comes with clothes',
      players: 'Players saw it work', one: 'One player saw it work', part: 'Works for some, with faults', fAll: 'All', fSeen: 'Seen working', fStory: 'Story people', fPeople: 'Street people', search: 'Name or code', sureGame: 'Checked', fChecked: 'Checked', sureGameTip: 'The code, the face and a real game picture show the same person.', sureCode: 'Face checked', sureCodeTip: 'The face comes from this code. No game picture yet.', sureNone: 'Not checked yet', sureNoneTip: 'We could not prove yet that this face is exactly this person.', codeMany: 'Many people share this code. Pick the face.', codeNone: 'No look with this code here.', found: '{n} looks', none: 'No look with that name here.', more: 'Show {n} more', found1: '1 look',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Press here to take {name} out of this edit.', otherOn: '{name} has this code and goes on {other}.', otherGo: 'Pick {name} for {other}', otherMany: 'This code is for {other}: {n} looks there.', otherShow: 'Show them on {other}', legGame: 'exactly this person: code, face and a game picture', legCode: 'the right face, no game picture yet', legNone: 'not proven yet', legWork: 'Somebody saw it work in the game. Point at a card, or pick it, for more.', keptRow: 'Picked or on now, not in this search:',
      newLook: 'new look', ownLook: 'own look', dressed: 'with their clothes', undressed: 'without their clothes',
      // 2026-12-16 the monsters, the steps in the game, a look that the game took off
      fMonsters: 'Monsters', ownBody: 'its own body', inClothes: 'in {who}’s clothes', nowBody: 'Now: {name}, its own body', nowFell: 'Now: {who}’s start face',
      bodyText: '{name} has a body of its own and keeps the clothes {who} wears now.', bodyShow: 'Take the clothes off: show its own body', bodyWarn: 'Nobody has tried this yet. The game may put a top and shorts on.', bodyOff: 'Show its own body', bodyOn: 'Put {who}’s clothes on',
      twTitle: 'Next steps: sometimes the save has to load two times', tw1: 'Upload the save.', stTitle: 'Then in the game', st1: 'Open Load Game and pick this save by hand.', st2: 'Do you still see {who}? Do not save. Load the same save once more.', st3: 'Do you see {name}? Then save the game by hand.', fellText: 'The game took {name} off again and gave {who} a start face.',
      // 2026-12-23 SWAP PAGE: the small tabs, the bar of the person picked, a name found on the other side
      dressShort: 'Dress', tabWhat: 'What it does', tabKeep: 'Backup first', tabHow: 'How to', tabMarks: 'The marks', tabTry: 'Untried clothes', tabGame: 'In the game', tabsSay: 'About this page', barX: 'Take {name} out again', slStay: 'Your body sliders stay on {name} ({n}).', slOwn: 'Use {name}’s own body', slGone: 'Your body sliders from before come off ({n}): {name} has their own body.', slKeep: 'Keep my sliders', clStay: 'The pieces you picked stay on ({n}).', clOut: 'Take them out', otherName: 'On {other}: {n} found.',
      looseWhy: 'Many street people share one game model: the face you get can differ from the card.',
      folkTitle: 'Street people from players’ lists', folkSub: 'You get their face, hair and hands. Body and clothes stay yours.', folkSure: 'Exactly this person', folkTip: 'Every piece fits: checked with the list a player took from the game.', folkNoPic: 'No picture yet',
      dressBtn: 'Dress this character', dressTip: 'Opens Character Studio with {name}: add clothes, jewellery and tattoos there.',
      putAgain: 'Put {name} on again',
      npcPicked: '{who} → {name}, an NPC from IDs', npcAbout: 'Built in the Character Studio from {n} pieces. Nobody has tried it in the game yet.', npcOff: 'Take it out of this edit', npcTag: 'NPC from IDs', npcNoBody: 'Body Sliders do not go with an NPC from IDs. Take the NPC out first.', npcNever: '{n} never seen (used anyway)', hoText: 'Her face, long light blonde hair, a fit body, no tattoos.', hoBack: 'Tested on the owner’s PS5. “Back to {who}” brings it all back; without a kept copy the tattoos stay off.', hairLine: 'Hair: {v}', beardLine: 'Beard: {v}', clothesOf: 'With {name}’s clothes', clothesHis: 'His own clothes, made for his body.', clothesHer: 'Her own clothes, made for her body.', clothesYours: 'Your clothes stay. They may not fit this body.', bodyOf: 'Show {name}’s own body',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'Their clothes: all can show ({m}).', fitSome: 'Their clothes: {n} of {m} can show. No drawing data for the rest ({left}), so your own clothes stay there.', fitNone: 'Their clothes: none can show ({m} without drawing data), so you keep your own clothes.', howTitle: 'How to: a character with their clothes', how1: 'Open “Custom Build” and press “NPCs” in the row of buttons at the top.', how2: 'Pick “Female” or “Male”. Type a name in “Search: name, number or code”, or open a group.', how3: 'Press the person’s card: the whole person goes on, with face, hair and clothes. Only a part? Press “Face only”, “Face and hair” or “No clothes” on the card.', how4: 'Press “Send to PS5”, then “Start upload”.', how5: 'In the game, open “Load Game” and pick this save by hand.'},
    zh: {name: '角色互换', hint: '变成 Mandy、Vicki 等角色', intro: '让 Lucia 或 Jason 换上其他角色的外观：脸、头发、身体和衣服。每人选一个，也可以变回来。头发和胡子会用理发店里最接近的颜色。',
      warn: '新功能：请保留存档备份。', warnText: '只有外观会变，声音和剧情仍是 Lucia 和 Jason 的。在游戏里先以 Jason 载入存档，再切换到 Lucia。如果外观没有出现，先不要保存，请再载入一次存档。',
      on: '{who} 的外观', nowOwn: '现在：{who} 自己的外观', nowLook: '现在：{name}', nowDressed: '现在：{name}，带衣服', nowMixed: '现在：混有其他外观', clothes: '带上角色的衣服',
      ps5: '已在 PS5 上测试', saves: '在玩家的存档中有效', never: '从未试过', bare: '不带衣服没有试过', face: '只有脸和头发', onNow: '现在使用', dress: '加上衣服', undress: '去掉衣服',
      back: '变回 {who}', backCopy: '{who} 自己的外观已于 {date} 保存在这台电脑上，会原样恢复，衣服也一样。', backOther: '{who} 会恢复这台电脑上从 {slot}（{date}）保存的脸、头发和身体，并保留现在穿的衣服。',
      backStart: '这台电脑上没有保存 {who} 自己的外观。{who} 会得到游戏开始时的外观，并保留现在穿的衣服。', noTattoos: '{who} 的纹身也不会回来。', loadIt: '{name}：请在游戏里打开“载入游戏”，手动选择这个存档。正常启动后可能显示的仍是 {who}。', kept: '{who} 自己的外观已于 {date} 保存在这台电脑上。这个存档现在用的就是它。',
      layout: '这个存档保存 {who} 外观的方式是本页不认识的，所以这里不能选外观。',
      picksOut: '你为 {who} 选的保存套装和“现在穿上”已从这次编辑中取出：它们不能和外观一起使用。取消外观后会回来。',
      offSave: '这个存档里 {who} 用的是 {name} 的外观。', offPick: '这次编辑为 {who} 选了 {name} 的外观。', offBack: '这次编辑选了“变回 {who}”。',
      offTail: '保存的套装和“现在穿上”不能和外观一起使用，所以在这里对 {who} 关闭。其他套装标签和衣服仍可使用。', offMixed: '其他角色',
      ownFirst: '要再次穿上保存的套装，请先变回 {who} 自己的外观：“变回 {who}”。',
      again: '重新换上', againText: '{name} 的外观在这个存档里不是按本版本的方式写入的。如果游戏里没有显示，请再选一次。', riskText: '{name} 的一些部件在游戏下次存档后可能会掉{list}。再选一次，它们就会保留。', tries: '也带上没人试过的衣服', tryMark: '衣服从未试过', whole: '自带衣服',
      players: '玩家确认有效', one: '一位玩家确认有效', part: '对部分玩家有效，有问题', fAll: '全部', fSeen: '确认有效', fStory: '剧情人物', fPeople: '街头路人', search: '名字或代码', sureGame: '已核实', fChecked: '已核实', sureGameTip: '代码、脸和真实的游戏图片显示的是同一个人。', sureCode: '脸已核实', sureCodeTip: '脸来自这个代码。还没有游戏图片。', sureNone: '尚未核实', sureNoneTip: '还无法证明这张脸就是这个人。', codeMany: '很多人共用这个代码。请选脸。', codeNone: '这里没有这个代码的外观。', found: '{n} 个外观', none: '这里没有这个名字的外观。', more: '再显示 {n} 个', found1: '1 个外观',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: '点这里，把 {name} 从这次编辑中拿掉。', otherOn: '这个代码是 {name}，要放在 {other} 身上。', otherGo: '为 {other} 选 {name}', otherMany: '这个代码属于 {other}：那边有 {n} 个外观。', otherShow: '在 {other} 那边显示', legGame: '就是这个人：代码、脸和游戏图片一致', legCode: '脸是对的，还没有游戏图片', legNone: '还没有证实', legWork: '有人在游戏里看到它有效。把鼠标移到卡片上，或选中它，可看到更多。', keptRow: '已选或正在使用，不在这次搜索里：',
      newLook: '新外观', ownLook: '自己的外观', dressed: '带衣服', undressed: '不带衣服',
      fMonsters: '怪物', ownBody: '自己的身体', inClothes: '穿着 {who} 的衣服', nowBody: '现在：{name}，自己的身体', nowFell: '现在：{who} 的初始脸',
      bodyText: '{name} 有自己的身体，会穿着 {who} 现在的衣服。', bodyShow: '脱掉衣服，显示自己的身体', bodyWarn: '还没有人试过。游戏可能会给它穿上上衣和短裤。', bodyOff: '显示自己的身体', bodyOn: '穿上 {who} 的衣服',
      twTitle: '接下来：有时存档要载入两次', tw1: '上传存档。', stTitle: '然后在游戏里', st1: '打开“载入游戏”，手动选择这个存档。', st2: '看到的还是 {who}？不要保存，再载入一次同一个存档。', st3: '看到 {name} 了？现在手动保存游戏。', fellText: '游戏又去掉了 {name} 的外观，并给了 {who} 一张初始脸。',
      dressShort: '换装', tabWhat: '这页做什么', tabKeep: '先备份', tabHow: '怎么做', tabMarks: '标记说明', tabTry: '没试过的衣服', tabGame: '在游戏里', tabsSay: '关于这一页', barX: '把 {name} 再拿掉', slStay: '你的身体滑块会留在 {name} 身上（{n} 个）。', slOwn: '用 {name} 自己的身体', slGone: '你以前的身体滑块会去掉（{n} 个）：{name} 有自己的身体。', slKeep: '保留我的滑块', clStay: '你选的 {n} 件会留着。', clOut: '把它们拿掉', otherName: '{other} 那边找到 {n} 个。',
      looseWhy: '很多街头人物共用一个游戏模型：你得到的脸可能和卡片上的不一样。',
      folkTitle: '玩家名单里的街头人物', folkSub: '你会得到他们的脸、头发和手。身体和衣服还是你的。', folkSure: '就是这个人', folkTip: '每一件都对：已和玩家从游戏里取得的名单核对。', folkNoPic: '还没有图片',
      dressBtn: '给这个角色换装', dressTip: '打开角色工作室并换上 {name}：在那里添加衣服、首饰和纹身。',
      putAgain: '重新换上 {name}',
      npcPicked: '{who} → {name}（用 ID 制作的 NPC）', npcAbout: '在角色工作室里用 {n} 个部件制作。还没有人在游戏里试过。', npcOff: '从这次编辑中拿掉', npcTag: '用 ID 制作的 NPC', npcNoBody: '身体滑块不能和用 ID 制作的 NPC 一起用。请先拿掉这个 NPC。', npcNever: '{n} 个从没见过（仍然使用）', hoText: '她的脸、浅金色长发、健美身材、去掉纹身。', hoBack: '开发者已在自己的 PS5 上测试过。“变回 {who}”会全部恢复；没有保存的副本时，纹身不会回来。', hairLine: '发型：{v}', beardLine: '胡子：{v}', clothesOf: '穿上{name}的衣服', clothesHis: '他自己的衣服，为他的身体而做。', clothesHer: '她自己的衣服，为她的身体而做。', clothesYours: '你的衣服保留，但可能不合这个身体。', bodyOf: '显示{name}自己的身体',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: '他们的衣服：{m} 件都能显示。', fitSome: '他们的衣服：{m} 件中有 {n} 件能显示。另外 {left} 件没有绘制数据，那里会保留你自己的衣服。', fitNone: '他们的衣服：{m} 件都不能显示（没有绘制数据），所以你保留自己的衣服。', howTitle: '怎么做：让角色带上衣服', how1: '打开“自定义角色”，按上面一排按钮里的“NPC”。', how2: '选“女性”或“男性”。在“搜索：名字、编号或代码”里输入名字，或打开一个分组。', how3: '点这个人的卡片：整个人都会换上，包括脸、头发和衣服。只要一部分？在卡片上按“只要脸”、“脸和头发”或“不要衣服”。', how4: '按“发送到 PS5”，然后按“开始传回”。', how5: '在游戏里打开“载入游戏”，手动选择这个存档。'},
    'zh-TW': {name: '角色互換', hint: '變成 Mandy、Vicki 等角色', intro: '讓 Lucia 或 Jason 換上其他角色的外觀：臉、頭髮、身體和衣服。每人選一個，也可以變回來。頭髮和鬍子會用理髮店裡最接近的顏色。',
      warn: '新功能：請保留存檔備份。', warnText: '只有外觀會變，聲音和劇情仍是 Lucia 和 Jason 的。在遊戲裡先以 Jason 載入存檔，再切換到 Lucia。如果外觀沒有出現，先不要儲存，請再載入一次存檔。',
      on: '{who} 的外觀', nowOwn: '現在：{who} 自己的外觀', nowLook: '現在：{name}', nowDressed: '現在：{name}，帶衣服', nowMixed: '現在：混有其他外觀', clothes: '帶上角色的衣服',
      ps5: '已在 PS5 上測試', saves: '在玩家的存檔中有效', never: '從未試過', bare: '不帶衣服沒有試過', face: '只有臉和頭髮', onNow: '現在使用', dress: '加上衣服', undress: '去掉衣服',
      back: '變回 {who}', backCopy: '{who} 自己的外觀已於 {date} 儲存在這台電腦上，會原樣恢復，衣服也一樣。', backOther: '{who} 會恢復這台電腦上從 {slot}（{date}）儲存的臉、頭髮和身體，並保留現在穿的衣服。',
      backStart: '這台電腦上沒有儲存 {who} 自己的外觀。{who} 會得到遊戲開始時的外觀，並保留現在穿的衣服。', noTattoos: '{who} 的紋身也不會回來。', loadIt: '{name}：請在遊戲裡打開「載入遊戲」，手動選擇這個存檔。正常啟動後可能顯示的仍是 {who}。', kept: '{who} 自己的外觀已於 {date} 儲存在這台電腦上。這個存檔現在用的就是它。',
      layout: '這個存檔保存 {who} 外觀的方式是本頁不認識的，所以這裡不能選外觀。',
      picksOut: '你為 {who} 選的儲存套裝和「現在穿上」已從這次編輯中取出：它們不能和外觀一起使用。取消外觀後會回來。',
      offSave: '這個存檔裡 {who} 用的是 {name} 的外觀。', offPick: '這次編輯為 {who} 選了 {name} 的外觀。', offBack: '這次編輯選了「變回 {who}」。',
      offTail: '儲存的套裝和「現在穿上」不能和外觀一起使用，所以在這裡對 {who} 關閉。其他套裝標籤和衣服仍可使用。', offMixed: '其他角色',
      ownFirst: '要再次穿上儲存的套裝，請先變回 {who} 自己的外觀：「變回 {who}」。',
      again: '重新換上', againText: '{name} 的外觀在這個存檔裡不是按本版本的方式寫入的。如果遊戲裡沒有顯示，請再選一次。', riskText: '{name} 的一些部件在遊戲下次存檔後可能會掉{list}。再選一次，它們就會保留。', tries: '也帶上沒人試過的衣服', tryMark: '衣服從未試過', whole: '自帶衣服',
      players: '玩家確認有效', one: '一位玩家確認有效', part: '對部分玩家有效，有問題', fAll: '全部', fSeen: '確認有效', fStory: '劇情人物', fPeople: '街頭路人', search: '名字或代碼', sureGame: '已核實', fChecked: '已核實', sureGameTip: '代碼、臉和真實的遊戲圖片顯示的是同一個人。', sureCode: '臉已核實', sureCodeTip: '臉來自這個代碼。還沒有遊戲圖片。', sureNone: '尚未核實', sureNoneTip: '還無法證明這張臉就是這個人。', codeMany: '很多人共用這個代碼。請選臉。', codeNone: '這裡沒有這個代碼的外觀。', found: '{n} 個外觀', none: '這裡沒有這個名字的外觀。', more: '再顯示 {n} 個', found1: '1 個外觀',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: '點這裡，把 {name} 從這次編輯中拿掉。', otherOn: '這個代碼是 {name}，要放在 {other} 身上。', otherGo: '為 {other} 選 {name}', otherMany: '這個代碼屬於 {other}：那邊有 {n} 個外觀。', otherShow: '在 {other} 那邊顯示', legGame: '就是這個人：代碼、臉和遊戲圖片一致', legCode: '臉是對的，還沒有遊戲圖片', legNone: '還沒有證實', legWork: '有人在遊戲裡看到它有效。把滑鼠移到卡片上，或選取它，可看到更多。', keptRow: '已選或正在使用，不在這次搜尋裡：',
      newLook: '新外觀', ownLook: '自己的外觀', dressed: '帶衣服', undressed: '不帶衣服',
      fMonsters: '怪物', ownBody: '自己的身體', inClothes: '穿著 {who} 的衣服', nowBody: '現在：{name}，自己的身體', nowFell: '現在：{who} 的初始臉',
      bodyText: '{name} 有自己的身體，會穿著 {who} 現在的衣服。', bodyShow: '脫掉衣服，顯示自己的身體', bodyWarn: '還沒有人試過。遊戲可能會給它穿上上衣和短褲。', bodyOff: '顯示自己的身體', bodyOn: '穿上 {who} 的衣服',
      twTitle: '接下來：有時存檔要載入兩次', tw1: '上傳存檔。', stTitle: '然後在遊戲裡', st1: '打開「載入遊戲」，手動選擇這個存檔。', st2: '看到的還是 {who}？不要儲存，再載入一次同一個存檔。', st3: '看到 {name} 了？現在手動儲存遊戲。', fellText: '遊戲又去掉了 {name} 的外觀，並給了 {who} 一張初始臉。',
      dressShort: '換裝', tabWhat: '這頁做什麼', tabKeep: '先備份', tabHow: '怎麼做', tabMarks: '標記說明', tabTry: '沒試過的衣服', tabGame: '在遊戲裡', tabsSay: '關於這一頁', barX: '把 {name} 再拿掉', slStay: '你的身體滑桿會留在 {name} 身上（{n} 個）。', slOwn: '用 {name} 自己的身體', slGone: '你以前的身體滑桿會拿掉（{n} 個）：{name} 有自己的身體。', slKeep: '保留我的滑桿', clStay: '你選的 {n} 件會留著。', clOut: '把它們拿掉', otherName: '{other} 那邊找到 {n} 個。',
      looseWhy: '很多街頭人物共用一個遊戲模型：你得到的臉可能和卡片上的不一樣。',
      folkTitle: '玩家名單裡的街頭人物', folkSub: '你會得到他們的臉、頭髮和手。身體和衣服還是你的。', folkSure: '就是這個人', folkTip: '每一件都對：已和玩家從遊戲裡取得的名單核對。', folkNoPic: '還沒有圖片',
      dressBtn: '幫這個角色換裝', dressTip: '打開角色工作室並換上 {name}：在那裡加衣服、首飾和刺青。',
      putAgain: '重新換上 {name}',
      npcPicked: '{who} → {name}（用 ID 製作的 NPC）', npcAbout: '在角色工作室裡用 {n} 個部件製作。還沒有人在遊戲裡試過。', npcOff: '從這次編輯中拿掉', npcTag: '用 ID 製作的 NPC', npcNoBody: '身體滑桿不能和用 ID 製作的 NPC 一起用。請先拿掉這個 NPC。', npcNever: '{n} 個從沒見過（仍然使用）', hoText: '她的臉、淺金色長髮、健美身材、去掉紋身。', hoBack: '開發者已在自己的 PS5 上測試過。「變回 {who}」會全部恢復；沒有保存的副本時，紋身不會回來。', hairLine: '髮型：{v}', beardLine: '鬍子：{v}', clothesOf: '穿上{name}的衣服', clothesHis: '他自己的衣服，為他的身體而做。', clothesHer: '她自己的衣服，為她的身體而做。', clothesYours: '你的衣服保留，但可能不合這個身體。', bodyOf: '顯示{name}自己的身體',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: '他們的衣服：{m} 件都能顯示。', fitSome: '他們的衣服：{m} 件中有 {n} 件能顯示。另外 {left} 件沒有繪製資料，那裡會保留你自己的衣服。', fitNone: '他們的衣服：{m} 件都不能顯示（沒有繪製資料），所以你保留自己的衣服。', howTitle: '怎麼做：讓角色帶上衣服', how1: '打開「自訂角色」，按上面一排按鈕裡的「NPC」。', how2: '選「女性」或「男性」。在「搜尋：名字、編號或代碼」裡輸入名字，或打開一個分組。', how3: '點這個人的卡片：整個人都會換上，包括臉、頭髮和衣服。只要一部分？在卡片上按「只要臉」、「臉和頭髮」或「不要衣服」。', how4: '按「傳送到 PS5」，然後按「開始傳回」。', how5: '在遊戲裡打開「載入遊戲」，手動選擇這個存檔。'},
    ja: {name: 'キャラクター入れ替え', hint: 'Mandy や Vicki などになる', intro: 'Lucia または Jason を別のキャラクターの見た目にします。顔、髪、体、服が変わります。1 人に 1 つ選べて、元にも戻せます。髪とひげは、理髪店にある一番近い色になります。',
      warn: '新機能：セーブのバックアップを残してください。', warnText: '変わるのは見た目だけで、声とストーリーは Lucia と Jason のままです。ゲームでは先に Jason でセーブを読み込み、それから Lucia に切り替えてください。見た目が出ないときは、セーブせずに、もう一度読み込んでください。',
      on: '{who} の見た目', nowOwn: '今：{who} 本人の見た目', nowLook: '今：{name}', nowDressed: '今：{name}（服も）', nowMixed: '今：別の見た目が混ざっています', clothes: 'そのキャラクターの服も',
      ps5: 'PS5 でテスト済み', saves: 'プレイヤーのセーブで動作', never: 'まだ試していません', bare: '服なしは試していません', face: '顔と髪だけ', onNow: '使用中', dress: '服も着る', undress: '服をやめる',
      back: '{who} に戻す', backCopy: '{who} 本人の見た目は {date} にこの PC に保存済みです。服も含めて、そのまま戻ります。', backOther: 'この PC に {slot}（{date}）から保存した {who} の顔、髪、体に戻ります。今着ている服はそのままです。',
      backStart: 'この PC に {who} 本人の見た目は保存されていません。{who} はゲーム開始時の見た目になり、今着ている服はそのままです。', noTattoos: '{who} のタトゥーも戻りません。', loadIt: '{name}：ゲームの「ゲームをロード」を開き、このセーブを手動で選んでください。普通に起動すると {who} のまま表示されることがあります。', kept: '{who} 本人の見た目は {date} にこの PC に保存済みです。このセーブは今その見た目です。',
      layout: 'このセーブは {who} の見た目をこのページが知らない形で保存しているため、ここでは選べません。',
      picksOut: '{who} に選んだ保存コーデと「今すぐ着る」は、見た目と一緒に使えないため、この編集から外しました。見た目をやめると戻ります。',
      offSave: 'このセーブの {who} は {name} の見た目です。', offPick: 'この編集で {who} に {name} の見た目を選んでいます。', offBack: 'この編集で「{who} に戻す」を選んでいます。',
      offTail: '保存コーデと「今すぐ着る」は見た目と一緒に使えないため、ここでは {who} には使えません。ほかのコーデのタブと服は使えます。', offMixed: '別のキャラクター',
      ownFirst: '保存コーデをまた着るには、先に {who} 自身の見た目に戻してください：「{who} に戻す」。',
      again: 'もう一度つける', againText: 'このセーブの {name} の見た目は、このバージョンの書き方と違います。ゲームに出ないときは、もう一度選んでください。', riskText: '{name} の一部のパーツは、ゲームで次にセーブすると外れることがあります{list}。もう一度選ぶと、そのまま残ります。', tries: '誰も試していない服も', tryMark: '服は未確認', whole: '服つき',
      players: 'プレイヤーが動作を確認', one: 'プレイヤー 1 人が動作を確認', part: '一部のプレイヤーで動作、問題あり', fAll: 'すべて', fSeen: '動作確認済み', fStory: 'ストーリーの人物', fPeople: '街の人', search: '名前またはコード', sureGame: '確認済み', fChecked: '確認済み', sureGameTip: 'コード、顔、実際のゲーム画像が同じ人物を示しています。', sureCode: '顔は確認済み', sureCodeTip: '顔はこのコードのものです。ゲーム画像はまだありません。', sureNone: '未確認', sureNoneTip: 'この顔がこの人物そのものだとは、まだ確かめられていません。', codeMany: '多くの人がこのコードを共有しています。顔を選んでください。', codeNone: 'このコードの見た目はここにありません。', found: '{n} 件', none: 'その名前の見た目はここにありません。', more: 'あと {n} 件を表示', found1: '1 件',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'ここを押すと、{name} をこの編集から外します。', otherOn: 'このコードは {name} です。{other} に使います。', otherGo: '{other} に {name} を選ぶ', otherMany: 'このコードは {other} 用です：{n} 件あります。', otherShow: '{other} の側で見る', legGame: 'まさにこの人：コード、顔、ゲーム画像が一致', legCode: '顔は正しい、ゲーム画像はまだ', legNone: 'まだ確かめられていない', legWork: 'ゲームで動いたのを見た人がいます。カードに重ねるか選ぶと、詳しく出ます。', keptRow: '選択中または使用中（この検索の外）：',
      newLook: '新しい見た目', ownLook: '本人の見た目', dressed: '服も', undressed: '服なし',
      fMonsters: 'モンスター', ownBody: '専用の体', inClothes: '{who} の服を着たまま', nowBody: '今：{name}（専用の体）', nowFell: '今：{who} の初期の顔',
      bodyText: '{name} には専用の体があります。{who} が今着ている服はそのままです。', bodyShow: '服を脱がせて、専用の体を見せる', bodyWarn: 'まだ誰も試していません。ゲームがトップスとショートパンツを着せることがあります。', bodyOff: '専用の体を見せる', bodyOn: '{who} の服を着せる',
      twTitle: '次の手順：セーブを 2 回読み込むことがあります', tw1: 'セーブをアップロードします。', stTitle: 'このあとゲームで', st1: '「ゲームをロード」を開き、このセーブを手動で選びます。', st2: 'まだ {who} のままですか？セーブせずに、同じセーブをもう一度読み込んでください。', st3: '{name} になりましたか？ここで手動でセーブしてください。', fellText: 'ゲームが {name} の見た目を外し、{who} を初期の顔にしました。',
      dressShort: '着せる', tabWhat: 'できること', tabKeep: '先にバックアップ', tabHow: 'やり方', tabMarks: 'マークの意味', tabTry: '未確認の服', tabGame: 'ゲームで', tabsSay: 'このページについて', barX: '{name} を外す', slStay: '体のスライダーは {name} にもそのまま付きます（{n}）。', slOwn: '{name} 本人の体を使う', slGone: '前に動かした体のスライダーは外れます（{n}）：{name} には本人の体があります。', slKeep: '自分のスライダーを残す', clStay: '選んだ服はそのまま残ります（{n}）。', clOut: 'それらを外す', otherName: '{other} の側に {n} 件あります。',
      looseWhy: '多くの街の人が 1 つのゲームモデルを共有しています。実際の顔がカードと違うことがあります。',
      folkTitle: 'プレイヤーのリストにある街の人', folkSub: '顔、髪、手がその人になります。体と服はそのままです。', folkSure: 'まさにこの人', folkTip: 'すべてのパーツが、プレイヤーがゲームから取ったリストと合っています。', folkNoPic: '写真はまだありません',
      dressBtn: 'このキャラクターに着せる', dressTip: '{name} の姿でキャラクタースタジオを開きます。服、アクセサリー、タトゥーを足せます。',
      putAgain: '{name} をもう一度つける',
      npcPicked: '{who} → {name}（ID から作った NPC）', npcAbout: 'キャラクタースタジオで {n} 個のパーツから作りました。まだ誰もゲームで試していません。', npcOff: 'この編集から外す', npcTag: 'ID から作った NPC', npcNoBody: 'ボディスライダーは ID から作った NPC と一緒に使えません。先に NPC を外してください。', npcNever: '{n} 個は見たことがありません（それでも使用）', hoText: '彼女の顔、明るいブロンドのロングヘア、引き締まった体、タトゥーなし。', hoBack: '開発者が自分の PS5 で試しました。「{who} に戻す」で全部戻ります。保存したコピーがないときは、タトゥーは戻りません。', hairLine: '髪型：{v}', beardLine: 'ひげ：{v}', clothesOf: '{name}の服を着る', clothesHis: '彼自身の服。彼の体に合わせて作られています。', clothesHer: '彼女自身の服。彼女の体に合わせて作られています。', clothesYours: '今の服のままです。この体に合わないことがあります。', bodyOf: '{name}自身の体を見せる',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'このキャラクターの服：{m} 点すべて表示できます。', fitSome: 'このキャラクターの服：{m} 点中 {n} 点が表示できます。残りの {left} 点は描画データがないので、そこはあなたの服のままです。', fitNone: 'このキャラクターの服：{m} 点とも表示できません（描画データがありません）。服はあなたのままです。', howTitle: 'やり方：キャラクターを服ごと着せる', how1: '「カスタムビルド」を開き、上のボタンの列の「NPC」を押します。', how2: '「女性」か「男性」を選びます。「検索：名前・番号・コード」に名前を入力するか、グループを開きます。', how3: 'その人のカードを押すと、顔・髪・服ごと、その人まるごとになります。一部だけなら、カードの「顔だけ」「顔と髪」「服なし」を押します。', how4: '「PS5 に送る」を押し、次に「転送開始」を押します。', how5: 'ゲームで「ゲームをロード」を開き、このセーブを手動で選びます。'},
    ko: {name: '캐릭터 교체', hint: 'Mandy, Vicki 등으로 변신', intro: 'Lucia나 Jason이 다른 캐릭터의 외형이 돼요. 얼굴, 머리, 몸, 옷이 바뀌어요. 한 명에 하나씩 고르고, 되돌릴 수도 있어요. 머리와 수염은 이발소에 있는 가장 가까운 색이 돼요.',
      warn: '새 기능: 세이브 백업을 남겨 두세요.', warnText: '외형만 바뀌고 목소리와 이야기는 Lucia와 Jason 그대로예요. 게임에서 먼저 Jason으로 세이브를 불러온 뒤 Lucia로 바꾸세요. 외형이 보이지 않으면 저장하지 말고 세이브를 한 번 더 불러오세요.',
      on: '{who}의 외형', nowOwn: '지금: {who} 본래 외형', nowLook: '지금: {name}', nowDressed: '지금: {name}, 옷 포함', nowMixed: '지금: 다른 외형이 섞여 있음', clothes: '그 캐릭터의 옷도',
      ps5: 'PS5에서 시험함', saves: '플레이어 세이브에서 작동함', never: '아직 해 본 적 없음', bare: '옷 없이는 해 본 적 없음', face: '얼굴과 머리만', onNow: '사용 중', dress: '옷도 입기', undress: '옷 벗기',
      back: '{who}(으)로 돌아가기', backCopy: '{who} 본래 외형은 {date}에 이 PC에 저장했어요. 옷까지 그대로 돌아와요.', backOther: '이 PC에 {slot}({date})에서 저장한 {who}의 얼굴, 머리, 몸으로 돌아가요. 지금 입은 옷은 그대로예요.',
      backStart: '이 PC에 저장된 {who} 본래 외형이 없어요. {who}은(는) 게임을 시작할 때의 외형이 되고, 지금 입은 옷은 그대로예요.', noTattoos: '{who}의 문신도 돌아오지 않아요.', loadIt: '{name}: 게임에서 “게임 불러오기”를 열고 이 세이브를 직접 고르세요. 그냥 시작하면 {who}이(가) 보일 수 있어요.', kept: '{who} 본래 외형은 {date}에 이 PC에 저장했어요. 이 세이브는 지금 그 외형이에요.',
      layout: '이 세이브는 {who}의 외형을 이 페이지가 모르는 방식으로 저장하고 있어서 여기서는 고를 수 없어요.',
      picksOut: '{who}에게 고른 저장 코디와 “지금 입기”는 외형과 함께 쓸 수 없어서 이번 편집에서 뺐어요. 외형을 끄면 다시 돌아와요.',
      offSave: '이 세이브의 {who}은(는) {name}의 외형이에요.', offPick: '이번 편집에서 {who}에게 {name}의 외형을 골랐어요.', offBack: '이번 편집에서 “{who}(으)로 돌아가기”를 골랐어요.',
      offTail: '저장 코디와 “지금 입기”는 외형과 함께 쓸 수 없어서 여기서는 {who}에게 쓸 수 없어요. 다른 코디 탭과 옷은 쓸 수 있어요.', offMixed: '다른 캐릭터',
      ownFirst: '저장 코디를 다시 입으려면 먼저 {who} 자신의 외형으로 돌리세요: “{who}(으)로 돌아가기”.',
      again: '다시 입히기', againText: '이 세이브의 {name} 외형은 이 버전의 방식으로 쓰여 있지 않습니다. 게임에 안 나오면 한 번 더 고르세요.', riskText: '{name}의 일부 부분은 게임에서 다음에 저장하면 벗겨질 수 있습니다{list}. 한 번 더 고르면 그대로 남습니다.', tries: '아무도 해 보지 않은 옷도', tryMark: '옷은 해 본 적 없음', whole: '옷 포함',
      players: '플레이어들이 작동 확인', one: '플레이어 한 명이 작동 확인', part: '일부 플레이어에게 작동, 문제 있음', fAll: '전체', fSeen: '작동 확인됨', fStory: '스토리 인물', fPeople: '거리의 사람들', search: '이름 또는 코드', sureGame: '확인됨', fChecked: '확인됨', sureGameTip: '코드, 얼굴, 실제 게임 사진이 같은 사람이에요.', sureCode: '얼굴 확인됨', sureCodeTip: '얼굴은 이 코드에서 나와요. 아직 게임 사진은 없어요.', sureNone: '아직 확인 안 됨', sureNoneTip: '이 얼굴이 바로 이 사람인지 아직 확인하지 못했어요.', codeMany: '여러 사람이 이 코드를 같이 써요. 얼굴을 고르세요.', codeNone: '이 코드의 외형이 여기에 없어요.', found: '외형 {n}개', none: '그 이름의 외형이 여기에 없습니다.', more: '{n}개 더 보기', found1: '외형 1개',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: '여기를 누르면 {name}을(를) 이번 편집에서 빼요.', otherOn: '이 코드는 {name}의 것이고 {other}에게 들어가요.', otherGo: '{other}에게 {name} 고르기', otherMany: '이 코드는 {other}용이에요: 외형 {n}개가 있어요.', otherShow: '{other} 쪽에서 보기', legGame: '바로 이 사람: 코드, 얼굴, 게임 사진이 같아요', legCode: '얼굴은 맞아요, 게임 사진은 아직 없어요', legNone: '아직 확인 못 했어요', legWork: '게임에서 작동하는 걸 본 사람이 있어요. 카드에 마우스를 올리거나 고르면 더 보여요.', keptRow: '고른 것 또는 지금 사용 중 (이 검색 밖):',
      newLook: '새 외형', ownLook: '본래 외형', dressed: '옷 포함', undressed: '옷 없이',
      fMonsters: '몬스터', ownBody: '자기 몸', inClothes: '{who} 옷 그대로', nowBody: '지금: {name}, 자기 몸', nowFell: '지금: {who} 시작 얼굴',
      bodyText: '{name}은(는) 자기 몸이 있어요. {who}이(가) 지금 입은 옷은 그대로예요.', bodyShow: '옷을 벗기고 자기 몸 보이기', bodyWarn: '아직 아무도 해 보지 않았어요. 게임이 상의와 반바지를 입힐 수 있어요.', bodyOff: '자기 몸 보이기', bodyOn: '{who} 옷 입히기',
      twTitle: '다음 단계: 세이브를 두 번 불러와야 할 때가 있어요', tw1: '세이브를 업로드하세요.', stTitle: '그다음 게임에서', st1: '“게임 불러오기”를 열고 이 세이브를 직접 고르세요.', st2: '아직 {who}이(가) 보이나요? 저장하지 말고 같은 세이브를 한 번 더 불러오세요.', st3: '{name}이(가) 보이나요? 이제 게임을 직접 저장하세요.', fellText: '게임이 {name} 외형을 빼고 {who}에게 시작 얼굴을 줬어요.',
      dressShort: '입히기', tabWhat: '무엇을 하나요', tabKeep: '먼저 백업', tabHow: '방법', tabMarks: '표시 설명', tabTry: '안 해 본 옷', tabGame: '게임에서', tabsSay: '이 페이지 안내', barX: '{name} 다시 빼기', slStay: '내 몸 슬라이더는 {name}에게도 그대로 남아요 ({n}개).', slOwn: '{name}의 본래 몸 쓰기', slGone: '전에 바꾼 몸 슬라이더는 빠져요 ({n}개): {name}의 본래 몸이 와요.', slKeep: '내 슬라이더 유지', clStay: '고른 옷은 그대로 입어요 ({n}개).', clOut: '그 옷 빼기', otherName: '{other} 쪽에 {n}개가 있어요.',
      looseWhy: '많은 거리 사람이 게임 모델 하나를 같이 써요. 실제 얼굴이 카드와 다를 수 있어요.',
      folkTitle: '플레이어 목록의 거리 사람들', folkSub: '얼굴, 머리, 손이 그 사람 것이 돼요. 몸과 옷은 그대로예요.', folkSure: '바로 이 사람', folkTip: '모든 부분이 맞아요: 플레이어가 게임에서 가져온 목록과 확인했어요.', folkNoPic: '아직 사진이 없어요',
      dressBtn: '이 캐릭터 꾸미기', dressTip: '{name} 모습으로 캐릭터 스튜디오를 엽니다. 옷, 장신구, 문신을 더할 수 있어요.',
      putAgain: '{name} 다시 입히기',
      npcPicked: '{who} → {name} (ID로 만든 NPC)', npcAbout: '캐릭터 스튜디오에서 {n}개 부품으로 만들었어요. 아직 아무도 게임에서 해 보지 않았어요.', npcOff: '이번 편집에서 빼기', npcTag: 'ID로 만든 NPC', npcNoBody: '몸 슬라이더는 ID로 만든 NPC와 함께 쓸 수 없어요. 먼저 NPC를 빼세요.', npcNever: '{n}개는 본 적 없음 (그래도 사용)', hoText: '그녀의 얼굴, 밝은 금발 긴 머리, 탄탄한 몸, 타투 없음.', hoBack: '개발자가 자기 PS5에서 테스트했어요. “{who}(으)로 돌아가기”로 전부 돌아와요. 저장된 복사본이 없으면 타투는 돌아오지 않아요.', hairLine: '헤어: {v}', beardLine: '수염: {v}', clothesOf: '{name}의 옷 입기', clothesHis: '그의 옷이에요. 그의 몸에 맞게 만들어졌어요.', clothesHer: '그녀의 옷이에요. 그녀의 몸에 맞게 만들어졌어요.', clothesYours: '지금 옷은 그대로예요. 이 몸에 맞지 않을 수 있어요.', bodyOf: '{name}의 몸 그대로 보이기',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: '그 캐릭터의 옷: {m}개 모두 보일 수 있어요.', fitSome: '그 캐릭터의 옷: {m}개 중 {n}개가 보일 수 있어요. 나머지 {left}개는 그리기 데이터가 없어서 그 자리에는 내 옷이 그대로 남아요.', fitNone: '그 캐릭터의 옷: {m}개 모두 보일 수 없어요(그리기 데이터 없음). 내 옷이 그대로예요.', howTitle: '방법: 캐릭터를 옷까지 입히기', how1: '“커스텀 빌드”를 열고 위쪽 버튼 줄에서 “NPC”를 누르세요.', how2: '“여성”이나 “남성”을 고르세요. “검색: 이름, 번호, 코드”에 이름을 입력하거나 그룹을 여세요.', how3: '그 사람의 카드를 누르면 얼굴, 머리, 옷까지 그 사람 전체가 들어가요. 일부만 원하면 카드의 “얼굴만”, “얼굴과 머리”, “옷 없이”를 누르세요.', how4: '“PS5로 보내기”를 누른 다음 “전송 시작”을 누르세요.', how5: '게임에서 “게임 불러오기”를 열고 이 세이브를 직접 고르세요.'},
    es: {name: 'Cambio de personaje', hint: 'Sé Mandy, Vicki y más', intro: 'Lucia o Jason toma el aspecto de otro personaje: cara, pelo, cuerpo y ropa. Una elección para cada uno, y se puede volver atrás. El pelo y la barba llevan el color más parecido que tiene la barbería.',
      warn: 'Nuevo: guarda una copia de tu partida.', warnText: 'Solo cambia el aspecto. La voz y la historia siguen siendo de Lucia y Jason. En el juego, carga la partida primero como Jason y luego cambia a Lucia. Si el aspecto no aparece, no guardes: carga la partida otra vez.',
      on: 'En {who}', nowOwn: 'Ahora: el propio aspecto de {who}', nowLook: 'Ahora: {name}', nowDressed: 'Ahora: {name}, con su ropa', nowMixed: 'Ahora: partes de otro aspecto', clothes: 'Con su ropa',
      ps5: 'Probado en una PS5', saves: 'Visto funcionando en partidas de jugadores', never: 'Nunca probado', bare: 'No probado sin su ropa', face: 'solo cara y pelo', onNow: 'Puesto ahora', dress: 'Añadir la ropa', undress: 'Quitar la ropa',
      back: 'Volver a {who}', backCopy: 'El propio aspecto de {who} se guardó en este PC el {date}. Vuelve exactamente igual, con su ropa.', backOther: '{who} recupera la cara, el pelo y el cuerpo guardados en este PC de {slot}, {date}, y conserva la ropa que lleva.',
      backStart: 'El propio aspecto de {who} no está guardado en este PC. {who} recibe el aspecto con el que empieza el juego y conserva la ropa que lleva.', noTattoos: 'Los tatuajes de {who} tampoco vuelven.', loadIt: '{name}: en el juego, abre Cargar partida y elige esta partida a mano. Con un inicio normal puede verse a {who}.', kept: 'El propio aspecto de {who} se guardó en este PC el {date}. Esta partida lo tiene ahora.',
      layout: 'Esta partida guarda el aspecto de {who} de una forma que esta página no conoce, así que aquí no se puede elegir ninguno.',
      picksOut: 'Los conjuntos guardados y «Ponérselo ya» que elegiste para {who} salen de esta edición: no pueden ir con un aspecto. Vuelven cuando quites el aspecto.',
      offSave: '{who} tiene el aspecto de {name} en esta partida.', offPick: 'El aspecto de {name} está elegido para {who} en esta edición.', offBack: '«Volver a {who}» está elegido en esta edición.',
      offTail: 'Los conjuntos guardados y «Ponérselo ya» no van con un aspecto, así que aquí están desactivados para {who}. Las otras pestañas de conjuntos y la ropa siguen funcionando.', offMixed: 'otro personaje',
      ownFirst: 'Para volver a ponerte conjuntos guardados, primero devuelve a {who} su propio aspecto: «Volver a {who}».',
      again: 'Ponerlo otra vez', againText: 'El aspecto de {name} no está escrito aquí como lo hace esta versión. Si no se ve en el juego, elígelo otra vez.', riskText: 'Algunas piezas de {name} se pueden perder tras el próximo guardado en el juego{list}. Elígelo otra vez y se quedan.', tries: 'También ropa que nadie ha probado', tryMark: 'Ropa nunca probada', whole: 'viene con ropa',
      players: 'Jugadores lo vieron funcionar', one: 'Un jugador lo vio funcionar', part: 'Funciona a algunos, con fallos', fAll: 'Todos', fSeen: 'Visto funcionando', fStory: 'Gente de la historia', fPeople: 'Gente de la calle', search: 'Nombre o código', sureGame: 'Comprobado', fChecked: 'Comprobados', sureGameTip: 'El código, la cara y una imagen real del juego muestran a la misma persona.', sureCode: 'Cara comprobada', sureCodeTip: 'La cara sale de este código. Aún no hay imagen del juego.', sureNone: 'Aún sin comprobar', sureNoneTip: 'Aún no pudimos probar que esta cara sea exactamente esta persona.', codeMany: 'Muchas personas comparten este código. Elige la cara.', codeNone: 'Aquí no hay ningún aspecto con ese código.', found: '{n} aspectos', none: 'Aquí no hay ningún aspecto con ese nombre.', more: 'Mostrar {n} más', found1: '1 aspecto',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Pulsa aquí para quitar a {name} de esta edición.', otherOn: 'Este código es de {name}, que va en {other}.', otherGo: 'Elegir a {name} para {other}', otherMany: 'Este código es para {other}: hay {n} aspectos allí.', otherShow: 'Verlos en {other}', legGame: 'exactamente esta persona: código, cara e imagen del juego', legCode: 'la cara correcta, aún sin imagen del juego', legNone: 'aún sin probar', legWork: 'Alguien lo vio funcionar en el juego. Pasa el ratón por una tarjeta, o elígela, para ver más.', keptRow: 'Elegido o puesto ahora, fuera de esta búsqueda:',
      newLook: 'aspecto nuevo', ownLook: 'su propio aspecto', dressed: 'con su ropa', undressed: 'sin su ropa',
      fMonsters: 'Monstruos', ownBody: 'con su propio cuerpo', inClothes: 'con la ropa de {who}', nowBody: 'Ahora: {name}, con su propio cuerpo', nowFell: 'Ahora: {who} con la cara del inicio',
      bodyText: '{name} tiene su propio cuerpo y conserva la ropa que lleva {who}.', bodyShow: 'Quitar la ropa: ver su propio cuerpo', bodyWarn: 'Nadie lo ha probado todavía. El juego puede ponerle una camiseta y pantalones cortos.', bodyOff: 'Ver su propio cuerpo', bodyOn: 'Poner la ropa de {who}',
      twTitle: 'Siguientes pasos: a veces hay que cargar la partida dos veces', tw1: 'Sube la partida.', stTitle: 'Después, en el juego', st1: 'Abre Cargar partida y elige esta partida a mano.', st2: '¿Sigues viendo a {who}? No guardes. Carga la misma partida otra vez.', st3: '¿Ves a {name}? Ahora guarda la partida a mano.', fellText: 'El juego quitó el aspecto de {name} y le puso a {who} la cara del inicio.',
      dressShort: 'Vestir', tabWhat: 'Qué hace', tabKeep: 'Antes, una copia', tabHow: 'Cómo se hace', tabMarks: 'Las marcas', tabTry: 'Ropa sin probar', tabGame: 'En el juego', tabsSay: 'Sobre esta página', barX: 'Quitar a {name} otra vez', slStay: 'Tus deslizadores de cuerpo siguen en {name} ({n}).', slOwn: 'Usar el cuerpo de {name}', slGone: 'Tus deslizadores de cuerpo de antes se quitan ({n}): {name} trae su propio cuerpo.', slKeep: 'Conservar mis deslizadores', clStay: 'Las prendas que elegiste siguen puestas ({n}).', clOut: 'Quitarlas', otherName: 'En {other}: {n} encontrados.',
      looseWhy: 'Mucha gente de la calle comparte un modelo del juego: la cara que recibes puede ser distinta de la de la tarjeta.',
      folkTitle: 'Gente de la calle de las listas de jugadores', folkSub: 'Recibes su cara, su pelo y sus manos. El cuerpo y la ropa siguen siendo los tuyos.', folkSure: 'Exactamente esta persona', folkTip: 'Todas las piezas coinciden: comprobado con la lista que un jugador sacó del juego.', folkNoPic: 'Aún sin foto',
      dressBtn: 'Vestir a este personaje', dressTip: 'Abre el Estudio de personaje con {name}: ahí añades ropa, joyas y tatuajes.',
      putAgain: 'Poner a {name} otra vez',
      npcPicked: '{who} → {name}, un NPC hecho con IDs', npcAbout: 'Hecho en el Estudio de personaje con {n} piezas. Nadie lo ha probado aún en el juego.', npcOff: 'Quitarlo de esta edición', npcTag: 'NPC hecho con IDs', npcNoBody: 'Los Controles del cuerpo no van con un NPC hecho con IDs. Quita primero el NPC.', npcNever: '{n} nunca vistas (usadas igualmente)', hoText: 'Su cara, pelo largo rubio claro, cuerpo en forma, sin tatuajes.', hoBack: 'Probado en la PS5 del creador. “Volver a {who}” lo devuelve todo; sin copia guardada, los tatuajes no vuelven.', hairLine: 'Pelo: {v}', beardLine: 'Barba: {v}', clothesOf: 'Con la ropa de {name}', clothesHis: 'Su propia ropa, hecha para su cuerpo.', clothesHer: 'Su propia ropa, hecha para su cuerpo.', clothesYours: 'Tu ropa se queda. Puede que no le quede bien a este cuerpo.', bodyOf: 'Mostrar el cuerpo de {name}',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'Su ropa: se ve toda ({m}).', fitSome: 'Su ropa: se puede ver una parte ({n} de {m}). Sin datos de dibujo para el resto ({left}), así que ahí se queda tu propia ropa.', fitNone: 'Su ropa: no se puede ver nada ({m} sin datos de dibujo), así que te quedas con tu propia ropa.', howTitle: 'Cómo hacerlo: un personaje con su ropa', how1: 'Abre “Personaje a medida” y pulsa “NPC” en la fila de botones de arriba.', how2: 'Elige “Mujer” u “Hombre”. Escribe un nombre en “Buscar: nombre, número o código” o abre un grupo.', how3: 'Pulsa la tarjeta de la persona: se pone la persona entera, con cara, pelo y ropa. ¿Solo una parte? Pulsa “Solo la cara”, “Cara y pelo” o “Sin ropa” en la tarjeta.', how4: 'Pulsa «Enviar a PS5» y luego «Iniciar envío».', how5: 'En el juego, abre «Cargar partida» y elige esta partida a mano.'},
    'pt-BR': {name: 'Troca de personagem', hint: 'Seja Mandy, Vicki e mais', intro: 'Lucia ou Jason fica com o visual de outro personagem: rosto, cabelo, corpo e roupas. Uma escolha para cada um, e dá para voltar. Cabelo e barba ficam com a cor mais próxima que o barbeiro tem.',
      warn: 'Novo: guarde um backup do seu save.', warnText: 'Só o visual muda. A voz e a história continuam de Lucia e Jason. No jogo, carregue o save primeiro como Jason e depois troque para Lucia. Se o visual não aparecer, não salve: carregue o save mais uma vez.',
      on: 'Em {who}', nowOwn: 'Agora: o próprio visual de {who}', nowLook: 'Agora: {name}', nowDressed: 'Agora: {name}, com as roupas', nowMixed: 'Agora: partes de outro visual', clothes: 'Com as roupas do personagem',
      ps5: 'Testado em um PS5', saves: 'Visto funcionando em saves de jogadores', never: 'Nunca testado', bare: 'Não testado sem as roupas', face: 'só rosto e cabelo', onNow: 'Em uso', dress: 'Pôr as roupas', undress: 'Tirar as roupas',
      back: 'Voltar a ser {who}', backCopy: 'O próprio visual de {who} foi guardado neste PC em {date}. Ele volta exatamente igual, com as roupas.', backOther: '{who} recebe de volta o rosto, o cabelo e o corpo guardados neste PC de {slot}, {date}, e mantém as roupas de agora.',
      backStart: 'O próprio visual de {who} não está guardado neste PC. {who} fica com o visual do começo do jogo e mantém as roupas de agora.', noTattoos: 'As tatuagens de {who} também não voltam.', loadIt: '{name}: no jogo, abra Carregar jogo e escolha este save à mão. Num início normal pode aparecer {who}.', kept: 'O próprio visual de {who} foi guardado neste PC em {date}. Este save está com ele agora.',
      layout: 'Este save guarda o visual de {who} de um jeito que esta página não conhece, então nenhum visual pode ser escolhido aqui.',
      picksOut: 'Os conjuntos salvos e o “Vestir agora” que você escolheu para {who} saíram desta edição: eles não combinam com um visual. Eles voltam quando você tirar o visual.',
      offSave: '{who} está com o visual de {name} neste save.', offPick: 'O visual de {name} está escolhido para {who} nesta edição.', offBack: '“Voltar a ser {who}” está escolhido nesta edição.',
      offTail: 'Os conjuntos salvos e o “Vestir agora” não vão junto com um visual, então aqui ficam desligados para {who}. As outras abas de conjuntos e as roupas continuam funcionando.', offMixed: 'outro personagem',
      ownFirst: 'Para vestir conjuntos salvos de novo, primeiro volte {who} ao próprio visual: “Voltar a ser {who}”.',
      again: 'Pôr de novo', againText: 'O visual de {name} não está gravado aqui do jeito desta versão. Se ele não aparecer no jogo, escolha de novo.', riskText: 'Algumas peças de {name} podem sair depois do próximo salvamento no jogo{list}. Escolha de novo e elas ficam.', tries: 'Também roupas que ninguém testou', tryMark: 'Roupas nunca testadas', whole: 'vem com roupas',
      players: 'Jogadores viram funcionar', one: 'Um jogador viu funcionar', part: 'Funciona para alguns, com falhas', fAll: 'Todos', fSeen: 'Visto funcionando', fStory: 'Gente da história', fPeople: 'Gente da rua', search: 'Nome ou código', sureGame: 'Verificado', fChecked: 'Verificados', sureGameTip: 'O código, o rosto e uma imagem real do jogo mostram a mesma pessoa.', sureCode: 'Rosto verificado', sureCodeTip: 'O rosto vem deste código. Ainda sem imagem do jogo.', sureNone: 'Ainda não verificado', sureNoneTip: 'Ainda não conseguimos provar que este rosto é exatamente esta pessoa.', codeMany: 'Muitas pessoas usam este código. Escolha o rosto.', codeNone: 'Nenhum visual com esse código aqui.', found: '{n} visuais', none: 'Nenhum visual com esse nome aqui.', more: 'Mostrar mais {n}', found1: '1 visual',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Toque aqui para tirar {name} desta edição.', otherOn: 'Este código é de {name}, que vai em {other}.', otherGo: 'Escolher {name} para {other}', otherMany: 'Este código é para {other}: há {n} visuais lá.', otherShow: 'Ver em {other}', legGame: 'exatamente esta pessoa: código, rosto e imagem do jogo', legCode: 'o rosto certo, ainda sem imagem do jogo', legNone: 'ainda não comprovado', legWork: 'Alguém viu funcionar no jogo. Passe o mouse em um cartão, ou escolha-o, para ver mais.', keptRow: 'Escolhido ou em uso agora, fora desta busca:',
      newLook: 'visual novo', ownLook: 'próprio visual', dressed: 'com as roupas', undressed: 'sem as roupas',
      fMonsters: 'Monstros', ownBody: 'com o próprio corpo', inClothes: 'com as roupas de {who}', nowBody: 'Agora: {name}, com o próprio corpo', nowFell: 'Agora: {who} com o rosto do começo',
      bodyText: '{name} tem um corpo próprio e fica com as roupas que {who} usa agora.', bodyShow: 'Tirar as roupas: mostrar o próprio corpo', bodyWarn: 'Ninguém testou isto ainda. O jogo pode pôr uma camiseta e um short.', bodyOff: 'Mostrar o próprio corpo', bodyOn: 'Pôr as roupas de {who}',
      twTitle: 'Próximos passos: às vezes é preciso carregar o save duas vezes', tw1: 'Envie o save.', stTitle: 'Depois, no jogo', st1: 'Abra Carregar jogo e escolha este save à mão.', st2: 'Ainda aparece {who}? Não salve. Carregue o mesmo save mais uma vez.', st3: 'Apareceu {name}? Agora salve o jogo à mão.', fellText: 'O jogo tirou o visual de {name} e deu a {who} o rosto do começo.',
      dressShort: 'Vestir', tabWhat: 'O que faz', tabKeep: 'Backup antes', tabHow: 'Como fazer', tabMarks: 'As marcas', tabTry: 'Roupas sem teste', tabGame: 'No jogo', tabsSay: 'Sobre esta página', barX: 'Tirar {name} de novo', slStay: 'Seus controles de corpo continuam em {name} ({n}).', slOwn: 'Usar o corpo de {name}', slGone: 'Seus controles de corpo de antes saem ({n}): {name} traz o próprio corpo.', slKeep: 'Manter meus controles', clStay: 'As peças que você escolheu continuam ({n}).', clOut: 'Tirar essas peças', otherName: 'Em {other}: {n} encontrados.',
      looseWhy: 'Muitas pessoas da rua dividem um modelo do jogo: o rosto que você recebe pode ser diferente do cartão.',
      folkTitle: 'Pessoas da rua das listas de jogadores', folkSub: 'Você recebe o rosto, o cabelo e as mãos. O corpo e as roupas continuam seus.', folkSure: 'Exatamente esta pessoa', folkTip: 'Todas as peças batem: conferido com a lista que um jogador tirou do jogo.', folkNoPic: 'Ainda sem foto',
      dressBtn: 'Vestir este personagem', dressTip: 'Abre o Estúdio de personagem com {name}: lá você coloca roupas, joias e tatuagens.',
      putAgain: 'Pôr {name} de novo',
      npcPicked: '{who} → {name}, um NPC feito com IDs', npcAbout: 'Feito no Estúdio de personagem com {n} peças. Ninguém testou no jogo ainda.', npcOff: 'Tirar desta edição', npcTag: 'NPC feito com IDs', npcNoBody: 'Os controles do corpo não vão com um NPC feito com IDs. Tire o NPC primeiro.', npcNever: '{n} nunca vistas (usadas mesmo assim)', hoText: 'O rosto dela, cabelo longo loiro claro, corpo em forma, sem tatuagens.', hoBack: 'Testado no PS5 do criador. “Voltar a ser {who}” traz tudo de volta; sem cópia guardada, as tatuagens não voltam.', hairLine: 'Cabelo: {v}', beardLine: 'Barba: {v}', clothesOf: 'Com as roupas de {name}', clothesHis: 'As roupas dele, feitas para o corpo dele.', clothesHer: 'As roupas dela, feitas para o corpo dela.', clothesYours: 'Suas roupas ficam. Elas podem não servir neste corpo.', bodyOf: 'Mostrar o corpo de {name}',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'As roupas: tudo pode aparecer ({m}).', fitSome: 'As roupas: uma parte pode aparecer ({n} de {m}). Sem dados de desenho para o resto ({left}), então ali ficam as suas roupas.', fitNone: 'As roupas: nada pode aparecer ({m} sem dados de desenho), então você fica com as suas roupas.', howTitle: 'Como fazer: um personagem com as roupas dele', how1: 'Abra “Personagem sob medida” e toque em “NPCs” na fileira de botões no alto.', how2: 'Escolha “Mulher” ou “Homem”. Digite um nome em “Buscar: nome, número ou código” ou abra um grupo.', how3: 'Toque no cartão da pessoa: entra a pessoa inteira, com rosto, cabelo e roupas. Só uma parte? Toque em “Só o rosto”, “Rosto e cabelo” ou “Sem roupas” no cartão.', how4: 'Aperte “Enviar ao PS5” e depois “Iniciar envio”.', how5: 'No jogo, abra “Carregar jogo” e escolha este save à mão.'},
    de: {name: 'Charaktertausch', hint: 'Sei Mandy, Vicki und mehr', intro: 'Lucia oder Jason bekommt das Aussehen eines anderen Charakters: Gesicht, Haare, Körper und Kleidung. Eine Wahl pro Person, und es gibt einen Weg zurück. Haare und Bart bekommen die ähnlichste Farbe, die der Friseur hat.',
      warn: 'Neu: Behalte ein Backup deines Spielstands.', warnText: 'Nur das Aussehen ändert sich. Stimme und Geschichte bleiben die von Lucia und Jason. Lade den Spielstand im Spiel zuerst als Jason und wechsle dann zu Lucia. Wenn das Aussehen nicht erscheint, speichere nicht, sondern lade den Spielstand noch einmal.',
      on: 'Für {who}', nowOwn: 'Jetzt: eigenes Aussehen von {who}', nowLook: 'Jetzt: {name}', nowDressed: 'Jetzt: {name}, mit Kleidung', nowMixed: 'Jetzt: Teile eines anderen Aussehens', clothes: 'Mit der Kleidung des Charakters',
      ps5: 'Auf einer PS5 getestet', saves: 'Läuft in Spielständen von Spielern', never: 'Nie getestet', bare: 'Ohne Kleidung nicht getestet', face: 'nur Gesicht und Haare', onNow: 'Jetzt an', dress: 'Kleidung dazu', undress: 'Kleidung weg',
      back: 'Zurück zu {who}', backCopy: 'Das eigene Aussehen von {who} wurde am {date} auf diesem PC gesichert. Es kommt genau so zurück, mit der Kleidung.', backOther: '{who} bekommt Gesicht, Haare und Körper zurück, so wie sie auf diesem PC aus {slot} ({date}) gesichert sind, und behält die Kleidung von jetzt.',
      backStart: 'Das eigene Aussehen von {who} ist nicht auf diesem PC gesichert. {who} bekommt das Aussehen vom Spielbeginn und behält die Kleidung von jetzt.', noTattoos: 'Auch die Tattoos von {who} kommen nicht zurück.', loadIt: '{name}: Öffne im Spiel „Spiel laden“ und wähle diesen Spielstand von Hand. Nach einem normalen Start kann {who} zu sehen sein.', kept: 'Das eigene Aussehen von {who} wurde am {date} auf diesem PC gesichert. Dieser Spielstand hat es jetzt.',
      layout: 'Dieser Spielstand speichert das Aussehen von {who} auf eine Art, die diese Seite nicht kennt. Hier kann keines gewählt werden.',
      picksOut: 'Deine gespeicherten Outfits und „Jetzt tragen“ für {who} sind aus dieser Bearbeitung genommen: Sie passen nicht zu einem anderen Aussehen. Sie kommen zurück, wenn du das Aussehen wieder abwählst.',
      offSave: '{who} hat in diesem Spielstand das Aussehen von {name}.', offPick: 'Für {who} ist in dieser Bearbeitung das Aussehen von {name} gewählt.', offBack: '„Zurück zu {who}“ ist in dieser Bearbeitung gewählt.',
      offTail: 'Gespeicherte Outfits und „Jetzt tragen“ gehen nicht zusammen mit einem anderen Aussehen, deshalb sind sie hier für {who} aus. Die anderen Outfit-Tabs und die Kleidung gehen weiter.', offMixed: 'einem anderen Charakter',
      ownFirst: 'Um wieder gespeicherte Outfits zu tragen, gib {who} zuerst das eigene Aussehen zurück: „Zurück zu {who}“.',
      again: 'Noch einmal anlegen', againText: 'Das Aussehen von {name} ist hier nicht so geschrieben, wie es diese Version macht. Wenn es im Spiel nicht zu sehen ist, wähle es noch einmal.', riskText: 'Einige Teile von {name} können nach dem nächsten Speichern im Spiel fehlen{list}. Wähle es noch einmal, dann bleiben sie.', tries: 'Auch Kleidung, die niemand getestet hat', tryMark: 'Kleidung nie getestet', whole: 'kommt mit Kleidung',
      players: 'Spieler sahen es funktionieren', one: 'Ein Spieler sah es funktionieren', part: 'Läuft bei manchen, mit Fehlern', fAll: 'Alle', fSeen: 'Läuft nachweislich', fStory: 'Leute der Story', fPeople: 'Leute der Straße', search: 'Name oder Code', sureGame: 'Geprüft', fChecked: 'Geprüft', sureGameTip: 'Code, Gesicht und ein echtes Spielbild zeigen dieselbe Person.', sureCode: 'Gesicht geprüft', sureCodeTip: 'Das Gesicht kommt aus diesem Code. Noch kein Spielbild.', sureNone: 'Noch nicht geprüft', sureNoneTip: 'Noch nicht bewiesen, dass dieses Gesicht genau diese Person ist.', codeMany: 'Viele Personen teilen diesen Code. Wähle das Gesicht.', codeNone: 'Hier gibt es keinen Look mit diesem Code.', found: '{n} Looks', none: 'Hier gibt es keinen Look mit diesem Namen.', more: '{n} weitere zeigen', found1: '1 Look',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Drück hier, um {name} aus dieser Bearbeitung zu nehmen.', otherOn: '{name} hat diesen Code und gehört zu {other}.', otherGo: '{name} für {other} wählen', otherMany: 'Dieser Code ist für {other}: Dort gibt es {n} Looks.', otherShow: 'Bei {other} zeigen', legGame: 'genau diese Person: Code, Gesicht und Spielbild', legCode: 'das richtige Gesicht, noch kein Spielbild', legNone: 'noch nicht bewiesen', legWork: 'Jemand hat es im Spiel laufen sehen. Zeige auf eine Karte oder wähle sie, dann steht mehr da.', keptRow: 'Gewählt oder jetzt an, nicht in dieser Suche:',
      newLook: 'neues Aussehen', ownLook: 'eigenes Aussehen', dressed: 'mit Kleidung', undressed: 'ohne Kleidung',
      fMonsters: 'Monster', ownBody: 'mit eigenem Körper', inClothes: 'in der Kleidung von {who}', nowBody: 'Jetzt: {name}, mit eigenem Körper', nowFell: 'Jetzt: {who} mit dem Startgesicht',
      bodyText: '{name} hat einen eigenen Körper und behält die Kleidung, die {who} jetzt trägt.', bodyShow: 'Kleidung ausziehen und den eigenen Körper zeigen', bodyWarn: 'Das hat noch niemand getestet. Das Spiel zieht vielleicht ein Oberteil und Shorts an.', bodyOff: 'Eigenen Körper zeigen', bodyOn: 'Kleidung von {who} anziehen',
      twTitle: 'Nächste Schritte: Manchmal muss der Spielstand zweimal geladen werden', tw1: 'Lade den Spielstand hoch.', stTitle: 'Danach im Spiel', st1: 'Öffne „Spiel laden“ und wähle diesen Spielstand von Hand.', st2: 'Siehst du noch {who}? Speichere nicht. Lade denselben Spielstand noch einmal.', st3: 'Siehst du {name}? Speichere jetzt von Hand.', fellText: 'Das Spiel hat das Aussehen von {name} wieder entfernt und {who} ein Startgesicht gegeben.',
      dressShort: 'Anziehen', tabWhat: 'Was es macht', tabKeep: 'Erst ein Backup', tabHow: 'So geht’s', tabMarks: 'Die Zeichen', tabTry: 'Ungetestete Kleidung', tabGame: 'Im Spiel', tabsSay: 'Über diese Seite', barX: '{name} wieder herausnehmen', slStay: 'Deine Körper-Regler bleiben an {name} ({n}).', slOwn: 'Den Körper von {name} nehmen', slGone: 'Deine Körper-Regler von vorher gehen weg ({n}): {name} bringt den eigenen Körper mit.', slKeep: 'Meine Regler behalten', clStay: 'Deine gewählten Teile bleiben an ({n}).', clOut: 'Herausnehmen', otherName: 'Bei {other}: {n} gefunden.',
      looseWhy: 'Viele Leute von der Straße teilen ein Spielmodell: Das Gesicht im Spiel kann anders sein als auf der Karte.',
      folkTitle: 'Leute von der Straße aus Spielerlisten', folkSub: 'Du bekommst Gesicht, Haare und Hände. Körper und Kleidung bleiben deine.', folkSure: 'Genau diese Person', folkTip: 'Jedes Teil passt: geprüft mit der Liste, die ein Spieler aus dem Spiel geholt hat.', folkNoPic: 'Noch kein Bild',
      dressBtn: 'Diesen Charakter anziehen', dressTip: 'Öffnet das Charakter-Studio mit {name}: dort kommen Kleidung, Schmuck und Tattoos dazu.',
      putAgain: '{name} noch einmal anlegen',
      npcPicked: '{who} → {name}, ein NPC aus IDs', npcAbout: 'Im Charakter-Studio aus {n} Teilen gebaut. Noch niemand hat es im Spiel probiert.', npcOff: 'Aus dieser Bearbeitung nehmen', npcTag: 'NPC aus IDs', npcNoBody: 'Körper-Regler gehen nicht mit einem NPC aus IDs. Nimm zuerst den NPC heraus.', npcNever: '{n} nie gesehen (trotzdem benutzt)', hoText: 'Ihr Gesicht, lange hellblonde Haare, ein sportlicher Körper, keine Tattoos.', hoBack: 'Auf der PS5 des Entwicklers getestet. „Zurück zu {who}“ bringt alles zurück; ohne gespeicherte Kopie bleiben die Tattoos weg.', hairLine: 'Haare: {v}', beardLine: 'Bart: {v}', clothesOf: 'Mit der Kleidung von {name}', clothesHis: 'Seine eigene Kleidung, für seinen Körper gemacht.', clothesHer: 'Ihre eigene Kleidung, für ihren Körper gemacht.', clothesYours: 'Deine Kleidung bleibt. Sie passt vielleicht nicht zu diesem Körper.', bodyOf: 'Den eigenen Körper von {name} zeigen',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'Die Kleidung: Alles kann zu sehen sein ({m}).', fitSome: 'Die Kleidung: Teilweise zu sehen ({n} von {m}). Für den Rest ({left}) gibt es keine Zeichendaten, dort bleibt deine eigene Kleidung.', fitNone: 'Die Kleidung: Nichts davon kann zu sehen sein ({m} ohne Zeichendaten), deine eigene Kleidung bleibt.', howTitle: 'So geht’s: ein Charakter mit seiner Kleidung', how1: 'Öffne „Eigener Charakter“ und drück oben in der Reihe der Knöpfe „NPCs“.', how2: 'Wähl „Weiblich“ oder „Männlich“. Gib einen Namen in „Suche: Name, Nummer oder Code“ ein oder öffne eine Gruppe.', how3: 'Drück die Karte der Person: Die ganze Person kommt drauf, mit Gesicht, Haaren und Kleidung. Nur ein Teil? Drück auf der Karte „Nur Gesicht“, „Gesicht und Haare“ oder „Ohne Kleidung“.', how4: 'Drück „Zur PS5 senden“, dann „Übertragung starten“.', how5: 'Öffne im Spiel „Spiel laden“ und wähle diesen Spielstand von Hand.'},
    fr: {name: 'Échange de personnage', hint: 'Devenez Mandy, Vicki et d’autres', intro: 'Lucia ou Jason prend l’apparence d’un autre personnage : visage, cheveux, corps et vêtements. Un choix pour chacun, et un retour possible. Les cheveux et la barbe prennent la couleur la plus proche chez le barbier.',
      warn: 'Nouveau : gardez une copie de votre sauvegarde.', warnText: 'Seule l’apparence change. La voix et l’histoire restent celles de Lucia et de Jason. Dans le jeu, chargez d’abord la sauvegarde avec Jason, puis passez à Lucia. Si l’apparence ne s’affiche pas, ne sauvegardez pas : chargez la sauvegarde encore une fois.',
      on: 'Sur {who}', nowOwn: 'Maintenant : la propre apparence de {who}', nowLook: 'Maintenant : {name}', nowDressed: 'Maintenant : {name}, avec ses vêtements', nowMixed: 'Maintenant : des parties d’une autre apparence', clothes: 'Avec ses vêtements',
      ps5: 'Testé sur une PS5', saves: 'Vu en marche dans des sauvegardes de joueurs', never: 'Jamais essayé', bare: 'Pas essayé sans ses vêtements', face: 'visage et cheveux seulement', onNow: 'En place', dress: 'Ajouter les vêtements', undress: 'Enlever les vêtements',
      back: 'Revenir à {who}', backCopy: 'La propre apparence de {who} a été gardée sur ce PC le {date}. Elle revient à l’identique, avec ses vêtements.', backOther: '{who} retrouve le visage, les cheveux et le corps gardés sur ce PC depuis {slot}, {date}, et garde les vêtements portés maintenant.',
      backStart: 'La propre apparence de {who} n’est pas gardée sur ce PC. {who} reçoit l’apparence du début du jeu et garde les vêtements portés maintenant.', noTattoos: 'Les tatouages de {who} ne reviennent pas non plus.', loadIt: '{name} : dans le jeu, ouvrez Charger une partie et choisissez cette sauvegarde à la main. Après un démarrage normal, {who} peut s’afficher.', kept: 'La propre apparence de {who} a été gardée sur ce PC le {date}. Cette sauvegarde l’a maintenant.',
      layout: 'Cette sauvegarde garde l’apparence de {who} d’une façon que cette page ne connaît pas : aucune apparence ne peut être choisie ici.',
      picksOut: 'Vos tenues enregistrées et « Porter maintenant » pour {who} sont retirées de cette modification : elles ne vont pas avec une apparence. Elles reviennent quand vous enlevez l’apparence.',
      offSave: '{who} a l’apparence de {name} dans cette sauvegarde.', offPick: 'L’apparence de {name} est choisie pour {who} dans cette modification.', offBack: '« Revenir à {who} » est choisi dans cette modification.',
      offTail: 'Les tenues enregistrées et « Porter maintenant » ne vont pas avec une apparence, elles sont donc désactivées ici pour {who}. Les autres onglets de tenues et les vêtements marchent toujours.', offMixed: 'un autre personnage',
      ownFirst: 'Pour porter à nouveau des tenues enregistrées, remettez d’abord l’apparence de {who} : « Revenir à {who} ».',
      again: 'Remettre', againText: 'L’apparence de {name} n’est pas écrite ici comme cette version le fait. Si elle ne se voit pas dans le jeu, choisissez-la encore une fois.', riskText: 'Certaines pièces de {name} peuvent disparaître après la prochaine sauvegarde dans le jeu{list}. Choisissez-la encore une fois et elles restent.', tries: 'Aussi des vêtements que personne n’a essayés', tryMark: 'Vêtements jamais essayés', whole: 'vient avec ses vêtements',
      players: 'Des joueurs l’ont vue marcher', one: 'Un joueur l’a vue marcher', part: 'Marche pour certains, avec des défauts', fAll: 'Toutes', fSeen: 'Vues en marche', fStory: 'Gens de l’histoire', fPeople: 'Gens de la rue', search: 'Nom ou code', sureGame: 'Vérifié', fChecked: 'Vérifiées', sureGameTip: 'Le code, le visage et une vraie image du jeu montrent la même personne.', sureCode: 'Visage vérifié', sureCodeTip: 'Le visage vient de ce code. Pas encore d’image du jeu.', sureNone: 'Pas encore vérifié', sureNoneTip: 'Nous n’avons pas encore prouvé que ce visage est exactement cette personne.', codeMany: 'Plusieurs personnes partagent ce code. Choisissez le visage.', codeNone: 'Aucune apparence avec ce code ici.', found: '{n} apparences', none: 'Aucune apparence de ce nom ici.', more: 'En montrer {n} de plus', found1: '1 apparence',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Appuyez ici pour retirer {name} de cette modification.', otherOn: 'Ce code est celui de {name}, qui va sur {other}.', otherGo: 'Choisir {name} pour {other}', otherMany: 'Ce code est pour {other} : {n} apparences là-bas.', otherShow: 'Les voir chez {other}', legGame: 'exactement cette personne : code, visage et image du jeu', legCode: 'le bon visage, pas encore d’image du jeu', legNone: 'pas encore prouvé', legWork: 'Quelqu’un l’a vu marcher dans le jeu. Passez sur une carte, ou choisissez-la, pour en savoir plus.', keptRow: 'Choisi ou en place, hors de cette recherche :',
      newLook: 'nouvelle apparence', ownLook: 'sa propre apparence', dressed: 'avec ses vêtements', undressed: 'sans ses vêtements',
      fMonsters: 'Monstres', ownBody: 'avec son propre corps', inClothes: 'avec les vêtements de {who}', nowBody: 'Maintenant : {name}, avec son propre corps', nowFell: 'Maintenant : {who} avec le visage du début',
      bodyText: '{name} a son propre corps et garde les vêtements que porte {who}.', bodyShow: 'Enlever les vêtements et montrer son propre corps', bodyWarn: 'Personne ne l’a encore essayé. Le jeu peut mettre un haut et un short.', bodyOff: 'Montrer son propre corps', bodyOn: 'Mettre les vêtements de {who}',
      twTitle: 'Étapes suivantes : il faut parfois charger la sauvegarde deux fois', tw1: 'Envoyez la sauvegarde.', stTitle: 'Ensuite, dans le jeu', st1: 'Ouvrez Charger une partie et choisissez cette sauvegarde à la main.', st2: 'Vous voyez encore {who} ? Ne sauvegardez pas. Chargez la même sauvegarde encore une fois.', st3: 'Vous voyez {name} ? Sauvegardez maintenant la partie à la main.', fellText: 'Le jeu a retiré l’apparence de {name} et donné à {who} un visage du début.',
      dressShort: 'Habiller', tabWhat: 'Ce que ça fait', tabKeep: 'D’abord une copie', tabHow: 'Comment faire', tabMarks: 'Les marques', tabTry: 'Vêtements non testés', tabGame: 'Dans le jeu', tabsSay: 'À propos de cette page', barX: 'Retirer {name}', slStay: 'Vos réglages du corps restent sur {name} ({n}).', slOwn: 'Prendre le corps de {name}', slGone: 'Vos réglages du corps d’avant partent ({n}) : {name} a son propre corps.', slKeep: 'Garder mes réglages', clStay: 'Les pièces que vous avez choisies restent ({n}).', clOut: 'Les retirer', otherName: 'Chez {other} : {n} trouvés.',
      looseWhy: 'Beaucoup de gens de la rue partagent un modèle du jeu : le visage obtenu peut différer de celui de la carte.',
      folkTitle: 'Gens de la rue des listes de joueurs', folkSub: 'Vous obtenez leur visage, leurs cheveux et leurs mains. Le corps et les vêtements restent les vôtres.', folkSure: 'Exactement cette personne', folkTip: 'Chaque pièce correspond : vérifié avec la liste qu’un joueur a tirée du jeu.', folkNoPic: 'Pas encore d’image',
      dressBtn: 'Habiller ce personnage', dressTip: 'Ouvre le Studio de personnage avec {name} : ajoutez-y vêtements, bijoux et tatouages.',
      putAgain: 'Remettre {name}',
      npcPicked: '{who} → {name}, un PNJ fait d’ID', npcAbout: 'Créé dans le Studio de personnage avec {n} pièces. Personne ne l’a encore essayé en jeu.', npcOff: 'Le retirer de cette modification', npcTag: 'PNJ fait d’ID', npcNoBody: 'Les curseurs du corps ne vont pas avec un PNJ fait d’ID. Retirez d’abord le PNJ.', npcNever: '{n} jamais vues (utilisées quand même)', hoText: 'Son visage, de longs cheveux blond clair, un corps sportif, sans tatouages.', hoBack: 'Testé sur la PS5 du créateur. « Revenir à {who} » rend tout ; sans copie gardée, les tatouages ne reviennent pas.', hairLine: 'Cheveux : {v}', beardLine: 'Barbe : {v}', clothesOf: 'Avec les vêtements de {name}', clothesHis: 'Ses propres vêtements, faits pour son corps.', clothesHer: 'Ses propres vêtements, faits pour son corps.', clothesYours: 'Vos vêtements restent. Ils peuvent ne pas aller à ce corps.', bodyOf: 'Montrer le corps de {name}',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'Ses vêtements : tout peut s’afficher ({m}).', fitSome: 'Ses vêtements : une partie peut s’afficher ({n} sur {m}). Pas de données d’affichage pour le reste ({left}), donc vos vêtements restent à leur place.', fitNone: 'Ses vêtements : rien ne peut s’afficher ({m} sans données d’affichage), vous gardez donc vos vêtements.', howTitle: 'Comment faire : un personnage avec ses vêtements', how1: 'Ouvrez « Perso sur mesure » et appuyez sur « PNJ » dans la rangée de boutons en haut.', how2: 'Choisissez « Femme » ou « Homme ». Tapez un nom dans « Chercher : nom, numéro ou code », ou ouvrez un groupe.', how3: 'Appuyez sur la carte de la personne : toute la personne est mise, avec visage, cheveux et vêtements. Seulement une partie ? Appuyez sur « Visage seul », « Visage et cheveux » ou « Sans vêtements » sur la carte.', how4: 'Appuyez sur « Envoyer sur PS5 », puis sur « Lancer l’envoi ».', how5: 'Dans le jeu, ouvrez « Charger une partie » et choisissez cette sauvegarde à la main.'},
    ru: {name: 'Смена персонажа', hint: 'Станьте Mandy, Vicki и другими', intro: 'Lucia или Jason получает внешность другого персонажа: лицо, волосы, тело и одежду. Один выбор для каждого, и всё можно вернуть. Волосы и борода получают самый близкий цвет, который есть у парикмахера.',
      warn: 'Новое: держите копию сохранения.', warnText: 'Меняется только внешность. Голос и сюжет остаются Lucia и Jason. В игре сначала загрузите сохранение за Jason, потом переключитесь на Lucia. Если внешность не появилась, не сохраняйтесь: загрузите сохранение ещё раз.',
      on: 'Для {who}', nowOwn: 'Сейчас: {who}, своя внешность', nowLook: 'Сейчас: {name}', nowDressed: 'Сейчас: {name}, с одеждой', nowMixed: 'Сейчас: части другой внешности', clothes: 'С одеждой персонажа',
      ps5: 'Проверено на PS5', saves: 'Работает в сохранениях игроков', never: 'Никто не пробовал', bare: 'Без одежды не пробовали', face: 'только лицо и волосы', onNow: 'Сейчас', dress: 'Добавить одежду', undress: 'Убрать одежду',
      back: 'Вернуть {who}', backCopy: '{who}: своя внешность сохранена на этом ПК {date}. Она вернётся точно такой же, вместе с одеждой.', backOther: '{who}: вернутся лицо, волосы и тело, сохранённые на этом ПК из {slot}, {date}. Надетая сейчас одежда останется.',
      backStart: '{who}: своя внешность на этом ПК не сохранена. Будет внешность из начала игры, а надетая сейчас одежда останется.', noTattoos: '{who}: татуировки тоже не вернутся.', loadIt: '{name}: в игре откройте «Загрузить игру» и выберите это сохранение вручную. При обычном запуске может показаться {who}.', kept: '{who}: своя внешность сохранена на этом ПК {date}. Сейчас в этом сохранении именно она.',
      layout: 'В этом сохранении внешность {who} записана так, как эта страница не знает, поэтому выбрать ничего нельзя.',
      picksOut: 'Выбранные для {who} сохранённые комплекты и «Надеть сейчас» убраны из этой правки: с другой внешностью они не работают. Они вернутся, когда вы отмените внешность.',
      offSave: 'В этом сохранении у {who} внешность {name}.', offPick: 'В этой правке для {who} выбрана внешность {name}.', offBack: 'В этой правке выбрано «Вернуть {who}».',
      offTail: 'Сохранённые комплекты и «Надеть сейчас» не работают с другой внешностью, поэтому здесь они для {who} выключены. Остальные вкладки и одежда работают.', offMixed: 'другого персонажа',
      ownFirst: 'Чтобы снова носить сохранённые комплекты, сначала верните {who} свою внешность: «Вернуть {who}».',
      again: 'Надеть ещё раз', againText: 'Внешность {name} записана здесь не так, как это делает эта версия. Если в игре её не видно, выберите её ещё раз.', riskText: 'Некоторые части образа {name} могут пропасть после следующего сохранения в игре{list}. Выберите его ещё раз, и они останутся.', tries: 'И одежду, которую никто не пробовал', tryMark: 'Одежду не пробовали', whole: 'вместе с одеждой',
      players: 'Игроки видели, что работает', one: 'Один игрок видел, что работает', part: 'Работает у части игроков, с огрехами', fAll: 'Все', fSeen: 'Точно работают', fStory: 'Люди из сюжета', fPeople: 'Люди с улиц', search: 'Имя или код', sureGame: 'Проверено', fChecked: 'Проверенные', sureGameTip: 'Код, лицо и настоящий кадр из игры показывают одного и того же человека.', sureCode: 'Лицо проверено', sureCodeTip: 'Лицо взято из этого кода. Кадра из игры пока нет.', sureNone: 'Ещё не проверено', sureNoneTip: 'Пока не доказано, что это лицо — именно этот человек.', codeMany: 'Этот код у многих людей. Выберите лицо.', codeNone: 'Здесь нет облика с таким кодом.', found: 'Обликов: {n}', none: 'Здесь нет облика с таким именем.', more: 'Показать ещё {n}', found1: '1 облик',
      // 2026-12-23 first-time users: the way back takes a pick out, a code of the other character, what the three proof pills mean
      takeOut: 'Нажмите здесь, чтобы убрать {name} из этой правки.', otherOn: 'Это код персонажа {name}, он для {other}.', otherGo: 'Выбрать {name} для {other}', otherMany: 'Этот код для {other}: обликов там: {n}.', otherShow: 'Показать у {other}', legGame: 'именно этот человек: код, лицо и кадр из игры', legCode: 'лицо верное, кадра из игры пока нет', legNone: 'пока не доказано', legWork: 'Кто-то видел, что это работает в игре. Наведите на карточку или выберите её, чтобы узнать больше.', keptRow: 'Выбрано или надето сейчас, не из этого поиска:',
      newLook: 'новая внешность', ownLook: 'своя внешность', dressed: 'с одеждой', undressed: 'без одежды',
      fMonsters: 'Монстры', ownBody: 'со своим телом', inClothes: 'в одежде {who}', nowBody: 'Сейчас: {name}, со своим телом', nowFell: 'Сейчас: {who}, начальное лицо',
      bodyText: 'У {name} своё тело. Одежда, которую сейчас носит {who}, останется.', bodyShow: 'Снять одежду и показать своё тело', bodyWarn: 'Этого ещё никто не пробовал. Игра может надеть верх и шорты.', bodyOff: 'Показать своё тело', bodyOn: 'Надеть одежду {who}',
      twTitle: 'Дальше: иногда сохранение нужно загрузить два раза', tw1: 'Отправьте сохранение.', stTitle: 'Потом в игре', st1: 'Откройте «Загрузить игру» и выберите это сохранение вручную.', st2: 'Всё ещё видите {who}? Не сохраняйтесь. Загрузите то же сохранение ещё раз.', st3: 'Видите {name}? Теперь сохраните игру вручную.', fellText: 'Игра сняла внешность {name} и дала {who} начальное лицо.',
      dressShort: 'Одеть', tabWhat: 'Что это делает', tabKeep: 'Сначала копия', tabHow: 'Как сделать', tabMarks: 'Что значат метки', tabTry: 'Непроверенная одежда', tabGame: 'В игре', tabsSay: 'Об этой странице', barX: 'Снова убрать {name}', slStay: 'Ваши ползунки тела остаются у персонажа {name} ({n}).', slOwn: 'Взять тело персонажа {name}', slGone: 'Ваши прежние ползунки тела снимутся ({n}): у персонажа {name} своё тело.', slKeep: 'Оставить мои ползунки', clStay: 'Выбранные вещи остаются ({n}).', clOut: 'Убрать их', otherName: 'У {other} найдено: {n}.',
      looseWhy: 'Много людей с улицы используют одну модель игры: лицо в игре может отличаться от карточки.',
      folkTitle: 'Люди с улицы из списков игроков', folkSub: 'Вы получите лицо, волосы и руки. Тело и одежда останутся вашими.', folkSure: 'Именно этот человек', folkTip: 'Все части совпадают: проверено по списку, который игрок получил из игры.', folkNoPic: 'Пока без картинки',
      dressBtn: 'Одеть этого персонажа', dressTip: 'Откроется Студия персонажа с {name}: там добавьте одежду, украшения и татуировки.',
      putAgain: 'Надеть {name} ещё раз',
      npcPicked: '{who} → {name}, NPC из ID', npcAbout: 'Собран в студии персонажа из {n} деталей. В игре его ещё никто не пробовал.', npcOff: 'Убрать из этой правки', npcTag: 'NPC из ID', npcNoBody: 'Ползунки тела не работают с NPC из ID. Сначала уберите NPC.', npcNever: '{n} ни разу не видели (всё равно используются)', hoText: 'Её лицо, длинные светлые волосы, спортивное тело, без татуировок.', hoBack: 'Проверено на PS5 разработчика. «Вернуть {who}» возвращает всё; без сохранённой копии татуировки не вернутся.', hairLine: 'Волосы: {v}', beardLine: 'Борода: {v}', clothesOf: 'В одежде персонажа {name}', clothesHis: 'Его собственная одежда, сделанная для его тела.', clothesHer: 'Её собственная одежда, сделанная для её тела.', clothesYours: 'Ваша одежда остаётся. Она может не подойти этому телу.', bodyOf: 'Показать тело персонажа {name}',
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of a look’s clothes can show; the How to box
      fitAll: 'Одежда персонажа: отображаться могут все вещи ({m}).', fitSome: 'Одежда персонажа: можно показать {n} из {m}. Для остальных ({left}) нет данных отрисовки, поэтому там остаётся ваша одежда.', fitNone: 'Одежда персонажа: ни одна вещь ({m}) не может отображаться, нет данных отрисовки. Ваша одежда остаётся.', howTitle: 'Как сделать: персонаж с его одеждой', how1: 'Откройте «Свой персонаж» и нажмите «NPC» в ряду кнопок вверху.', how2: 'Выберите «Женщина» или «Мужчина». Введите имя в «Поиск: имя, номер или код» или откройте группу.', how3: 'Нажмите на карточку человека: он встанет целиком, с лицом, волосами и одеждой. Нужна только часть? Нажмите на карточке «Только лицо», «Лицо и волосы» или «Без одежды».', how4: 'Нажмите «Отправить на PS5», затем «Начать передачу».', how5: 'В игре откройте «Загрузить игру» и выберите это сохранение вручную.'}
  };
  window.CharactersTab = ctx => {
    const {esc, icon} = ctx;
    const PIC = /^(?:playas-mandy|characters\/[a-z0-9_]{2,24})\.webp$/;              // the only files a card may show
    // 2026-12-22 (the owner: "If we have images, it's gonna be even better"): pictures of the story people from three sites that agreed on
    // 2026-12-18, with credit: on GitHub since 2026-12-24 (NOTICE.md names every picture and its site; the owner wants no names on the cards) (Desktop\Astra XO\pictures-staging, mapping.json 'exact' and 'close'; each one looked at:
    // the right person, dressed, no child, nothing sexual). By the id of the card's file; other files of this build have no line
    // 2026-12-22 (helper PROOF; the owner: the picture must be exactly this NPC): pictures that showed somebody else (Andrew, Hector,
    // Maleek) or where the face can't be told, and second cards with another face of the same model, came out (engine/look_proof_data.py
    // BAD_PICS, UNSURE_PICS): those cards show the 3D face when the 3D switch is on, else the plain card. Jaylah's picture is cut again
    // everybody else: the face picture the 3D figures have (Stage3D, the switch on; as the Look builder shows it), loaded while the
    // page is open and kept in memory only; asked once a character, the page drawn again when faces arrive
    const S3 = () => typeof window === 'object' && window.Stage3D?.choice?.() === true ? window.Stage3D : null;
    const asked = [false, false, false];                                             // Lucia, Jason, the event
    function sgFace(n, l) {
      const S = S3();
      if (!S?.npcInfo || !S.faceUrl || l.kind === 'monster') return '';
      if (!asked[n] && S.npcLooks) { asked[n] = true; Promise.resolve(S.npcLooks(n ? 'jason' : 'lucia')).then(() => ctx.redraw(), () => {}); }
      if (!asked[2] && window.addEventListener) { asked[2] = true; window.addEventListener('stage3d-faces', () => ctx.redraw()); }
      const info = S.npcInfo(n ? 'jason' : 'lucia', l.face3d || l.id), url = info?.hash ? S.faceUrl(info.hash) || '' : '';   // (2026-12-22: face3d, the 3D figures' id where it is another)
      return /^blob:/.test(url) ? url : '';
    }
    const say = (key, vars = {}) => String((COPY[ctx.lang()] || COPY.en)[key] ?? COPY.en[key]).replace(/\{(\w+)\}/g, (m, k) => Object.hasOwn(vars, k) ? String(vars[k]) : m);
    const x = (key, vars) => esc(say(key, vars));
    // 1.2.6 Body sliders: their words are in ui/locales.js (chb_...), with the credit line, as the other parts from Save Garage
    const sayB = (key, vars = {}) => { const T = window.UI_COPY || {}, k = 'chb_' + key; return String(T[ctx.lang()]?.[k] ?? T.en?.[k] ?? key).replace(/\{(\w+)\}/g, (m, y) => Object.hasOwn(vars, y) ? String(vars[y]) : m); };
    const xb = (key, vars) => esc(sayB(key, vars));
    const when = at => new Date(at * 1000).toLocaleString(ctx.lang(), {day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'});

    let P = [null, null];                                                            // the pick of each character: a look's id, 'own', or null
    const dress = [true, true];                                                      // "With their clothes"
    const tries = [false, false];                                                    // "Also clothes nobody has tried"
    const bodies = [false, false];                                                   // a body of its own without the player's clothes
    // 2.1.9 (the owner, 2026-12-19: Farm Monster Man on Jason without its clothes: his denim shirt poked through the big body): until
    // the switches of a character are used, the app decides. A look that brings a body of its own (body kits: the monsters and the
    // other bigger or different bodies) comes with its own clothes, or shows its own body; a look of face and hair as before
    const chose = [{clothes: false, bare: false}, {clothes: false, bare: false}];
    // 2.1.3 Build from IDs (Trial): a look the Look builder built from ids, picked like a card ('npc'): {name, face, hair, body,
    // outfit ([[id, state]] each), dressed}. The engine checks every piece again (engine/npc_ids.py) and writes it with the same
    // writer as the cards (characters.apply, look 'npc'); the page never sends anything else for it
    const NPC = [null, null];
    // 2026-12-23 SWAP PAGE (the owner, 4:43 PM, with a picture of this page: "why I have to get all these texts, everything ... and then I will see the
    // characters ... Why don't you make them like very like in a small tabs? We can click them, they will show"). From the top now:
    //   sides()  the switch Lucia | Jason: who is on, who is picked in this edit, and an x that takes whoever is on off again (chPick 'own')
    //   tabs()   every text of the page, in small closed tabs (ui/info-tabs.js)
    //   part(n)  the character in view: one row (search, filters, the clothes switch), then the cards at once; the other one waits, hidden
    //   bar(n)   the person picked, in one slim bar that stays in view: what of them comes, what stays of yours, Dress this character, Share
    let side = 0;                                                                    // the character in view; a pick or a search for the other one brings it
    let asIn = 0;                                                                    // the Character Studio's character when this page last looked: changed there, changed here
    const inStudio = () => window.LookBuilder?._state?.n === 1 ? 1 : 0;
    const folds = [false, false];                                                    // the Body sliders under the cards: one closed row
    const redo = [null, null];                                                       // wears(): a look put on again (an older version wrote it) with its clothes asked for
    const STEP = 36, KINDS = {fAll: () => true, fSeen: l => !!l.seen, fChecked: l => l.sure === 'game', fMonsters: l => l.kind === 'monster', fStory: l => l.kind !== 'people' && l.kind !== 'monster', fPeople: l => l.kind === 'people'};
    const find = [0, 1].map(() => ({q: '', kind: 'fAll', n: STEP, code: null}));     // the search, the filter and how many cards are drawn
    // 2026-12-22 (helper PROOF): the search also takes a hash code or a model name (8 or 16 digits, 0x or not, model|look:N, a mod menu's
    // line); the engine finds the looks (POST /api/npc_card {find, who}, engine/npc_find.py, as ui/ai-detect.js asks) and only those show.
    // code: {q, ids, many} of the last answer, or {q, wait: true}. A code that many people share says so: they all show, to pick the face
    const CODE = /^\s*(?:(?:0x)?[0-9a-f]{8}(?:[0-9a-f]{8})?|[a-z][a-z0-9]*_[a-z0-9_]+(?:\|look:\d+)?|npc\.\d+=\S+)\s*$/i, Q_MAX = 200;
    const looks = n => ctx.looks().filter(l => l.inv === n && !l.only), lookOf = (n, id) => ctx.looks().find(l => l.inv === n && l.id === id) || null;     // (2.2.0 l.only: a head that stands in the Studio's Faces & heads alone)
    const isOn = r => !!r?.now && r.now !== 'own';                                   // another look, or parts of one, is in the save
    const nameOf = (n, id) => id === 'npc' ? NPC[n]?.name || say('npcTag') : lookOf(n, id)?.name || say('offMixed');
    // 2.1.17 LOOK CLOTHES THAT SHOW (engine/characters.py): of a look whose clothes nobody has seen work only those with drawing data
    // go on ('fit' {show, of} of looks()); a look none of whose clothes can show keeps the player's: no clothes to pick there
    const noFit = l => !!l?.fit && !(Number(l.fit.show) > 0);
    const dressed = (n, l) => l.ownBody ? (chose[n].bare ? bodies[n] : true)
      : !!l.clothes && !noFit(l) && (l.whole === true || (chose[n].clothes ? dress[n] && (!l.try || tries[n]) : l.body !== false || dress[n] && !l.try));
    const tryOn = n => chose[n].clothes ? tries[n] && dress[n] : true;              // what "Also clothes nobody has tried" shows
    // what a pick of l sends: on again (an older version wrote it) repairs the look as it is, with or without its clothes
    // (2026-12-23 'risk' of the engine: on as an older version wrote it, some pieces come off after the next save in the game: the same button)
    const again = r => !!r && (r.again === true || Array.isArray(r.risk) && r.risk.length > 0);
    // (2026-12-23: with ticks of "Take from this NPC" they say it, as the engine reads them)
    const wears = (n, l) => { const v = P[n] && P[n] === l.id ? window.NpcParts?.value?.(n, l) : null, r = ctx.row(n); return Array.isArray(v) ? v.includes('clothes') : again(r) && r.now === l.id && redo[n] !== l.id ? r.clothes === true : dressed(n, l); };
    // 2026-12-23 one truth for the clothes of the person picked: the tick "Clothes" (Take from this NPC) and the switch "With ...'s clothes" were two
    // controls for one thing. The engine goes by the ticks, so with the tick on and the switch off the clothes came although the switch said they
    // stay off. Now a press on one moves the other (follow: the tick goes where the switch says; ticked: the switch goes where the tick says)
    const tickable = l => { const NP = window.NpcParts; return !!l && !l.hostess && l.split !== false && !!NP?.pick && !!NP.has && NP.has(l).includes('clothes'); };
    function follow(n, want) {
      const l = lookOf(n, P[n]);
      if (!tickable(l)) return;
      const NP = window.NpcParts, all = NP.has(l), v = NP.value(n, l) || all, bare = all.filter(p => p !== 'clothes'), why = ctx.row(n)?.clothesAlone;
      if (v.includes('clothes') === want) return;
      const next = want ? [...v, ...(l.needs?.clothes === 'body' && !v.includes('body') ? ['body'] : []), 'clothes'] : v.filter(p => p !== 'clothes');
      const alone = want && !next.includes('face') && !next.includes('body');        // (clothes without a face or a body: not every person, not every save)
      NP.pick(n, l, alone && (!(Number(l.alone?.clothes) > 0) || why && why !== 'saved_differs') ? all : next.length ? next : bare);
    }
    function ticked(n) {
      const l = lookOf(n, P[n]), v = l ? window.NpcParts.value(n, l) : null;
      if (!tickable(l) || v && !v.includes('clothes')) return;
      if (again(ctx.row(n))) redo[n] = l.id;
      if (dressed(n, l)) return;
      if (l.ownBody) { chose[n].bare = true; bodies[n] = true; } else { chose[n].clothes = true; dress[n] = true; if (l.try) tries[n] = true; }
      if (!dressed(n, l)) follow(n, false);                                          // (none of the clothes can show)
    }
    // what Prepare gets of the person: null for all of them; everything but the clothes is the whole person with 'clothes' false (the engine
    // writes the same, characters._take_of)
    function sentParts(n, l) {
      const v = l ? window.NpcParts?.value?.(n, l) || null : null;
      return v && tickable(l) && !v.includes('clothes') && v.length === window.NpcParts.has(l).length - 1 ? null : v;
    }
    // the save has exactly this already; without a kept copy of its own the own clothes are not known (another save's copy brings
    // only face, hair and body), so "off" would change nothing either
    const idle = (n, l) => { const r = ctx.row(n); return r.now === l.id && !again(r) && !r.took && (r.clothes === dressed(n, l) || !dressed(n, l) && !ctx.kept(n)?.here); };   // (2026-12-22 Take from this NPC: parts of the person on are not the whole one)
    // "Back to Lucia" has something to do: another look is on, or the save's own kept copy is not the look it has now
    const canBack = n => { const k = ctx.kept(n); return isOn(ctx.row(n)) || !!k?.here && !k.same; };

    // ---- 1.2.6 Body sliders (Trial; Save Garage's by NotHGM). The engine sends the table (ctx.body(): 'sliders' [{id (the
    // layer), name (his English one), opts [[amount, kit]]}], 'presets' [{id, inv, name, seen, shape}]) and each row's 'shape'
    // {layer: kit} of the save, 'shapeSame', 'wornShape', 'lookShape'. A pick is {layer: kit or ''} of the sliders moved, sent
    // with the row's change as 'shape' (or 'reset'), and 'shapeNow' (the row's: a save with other sliders makes it stale).
    // The sliders show the body the character has after the edit: a picked look's own body (looks()' 'shape'), else the save's.
    const B = [0, 1].map(() => ({picks: {}, reset: false, group: 'gShape', code: '', bad: false}));
    const HEX8 = /^[0-9a-f]{8}$/, GROUPS = ['gShape', 'gWeight', 'gMuscle', 'gOther'];
    const PARTS = {back: 'back', belly: 'belly', biceps: 'biceps', butt: 'butt', calf: 'calf', chest: 'chest', forearm: 'forearm', hip: 'hip', neck: 'neck', obliques: 'obliques', shoulder: 'shoulder', thigh: 'thigh', triceps: 'triceps', 'upper arm': 'upperArm'};
    const SPECIAL = {'Chest: height': ['chestHeight', 'hHeight'], 'Chest: lift': ['chestLift', 'hLift'], 'Chest: volume': ['chestVolume', 'hVolume'], 'Hip: height': ['hipHeight', 'hHeight'], 'Butt: shape': ['buttShape', 'hButt'], 'Thigh: upper width': ['thighWidth', 'hWidth']};
    const table = () => { const t = ctx.body?.(); return (Array.isArray(t?.sliders) ? t.sliders : []).filter(s => s && HEX8.test(s.id) && Array.isArray(s.opts)); };
    const optsOf = s => s.opts.filter(o => Array.isArray(o) && typeof o[0] === 'number' && HEX8.test(o[1]));
    const bodyPresets = n => { const t = ctx.body?.(); return (Array.isArray(t?.presets) ? t.presets : []).filter(p => p && p.inv === n && p.shape && typeof p.shape === 'object'); };
    function about(s) {                                                              // the slider's group, its name and what it changes
      const m = /^(Weight|Muscle): (.+)$/.exec(s.name || '');
      if (m && PARTS[m[2]]) return {g: m[1] === 'Weight' ? 'gWeight' : 'gMuscle', label: sayB(m[1] === 'Weight' ? 'lWeight' : 'lMuscle', {part: sayB('p_' + PARTS[m[2]])}), help: sayB(m[1] === 'Weight' ? 'hWeight' : 'hMuscle')};
      if (SPECIAL[s.name]) return {g: 'gShape', label: sayB(SPECIAL[s.name][0]), help: sayB(SPECIAL[s.name][1])};
      return {g: 'gOther', label: sayB('lOther', {id: (/[0-9a-f]{8}$/.exec(s.name || '') || [s.id])[0]}), help: sayB('hOther')};
    }
    const amt = a => { const v = Math.round(a * 100); return v === 0 ? '0' : (v > 0 ? '+' : '−') + Math.abs(v); };   // 2026-12-24 in 100s, as on the Body Sliders page (the game's 1.0 is 100)
    const valueOf = (s, kit) => { const o = kit ? optsOf(s).find(y => y[1] === kit) : null; return o ? amt(o[0]) : sayB('bAsIs'); };
    const bodyOn = n => { const r = ctx.row(n); return !!r && !r.problem && P[n] !== 'own' && P[n] !== 'npc' && table().length > 0; };   // 2.1.3: not with an NPC from IDs
    // 2026-12-22 Take from this NPC: the picked person's body comes with the pick (no ticks: the whole person)
    const takesBody = n => { const v = P[n] && P[n] !== 'npc' ? window.NpcParts?.value(n, lookOf(n, P[n])) : null; return !v || v.includes('body'); };
    // the body before the sliders: the one a picked look brings (a look of face and hair only keeps the save's), else the save's
    function base(n) {
      const r = ctx.row(n), l = P[n] && P[n] !== 'own' ? lookOf(n, P[n]) : null;
      const mine = () => ctx.kept(n)?.shape && typeof ctx.kept(n).shape === 'object' ? ctx.kept(n).shape : {};   // 1.2.7: what "Back to" brings (engine: kept.shape)
      if (P[n] === 'own') return mine();
      if (l && l.body !== false && takesBody(n)) return l.shape || l.shapeRead || {};   // 1.2.7 shapeRead: what a two-kit look shows
      return l && r && !asOn(n, r, l) ? mine() : r?.shape || {};
    }
    // 2026-12-24: for one who brings no body (a street person, only a face): is it there as it is, or does another person (or other parts) come off first?
    // Then the own body is under it, as with "Back to" (engine: characters._one, off); the figure went on in the sliders of whoever was on
    function asOn(n, r, l) {
      const t = r.took, v = window.NpcParts?.value(n, l) || null, all = p => [...(p || [])].sort().join();
      return r.now === 'own' && !t || (t ? t.look : r.crowd || r.now) === l.id && (v ? !!t && all(v) === all(t.parts) : !t);
    }
    // what "Reset body" gives, or null where there is nothing to go back to (parts of a look; a look with two kits on one layer)
    function resetTo(n) {
      const r = ctx.row(n);
      if (P[n] && P[n] !== 'own') { const l = lookOf(n, P[n]); return !l || l.noShape && takesBody(n) ? null : l.body !== false && takesBody(n) ? l.shape || {} : {}; }
      return !r || r.now === 'mixed' || r.lookShape == null || typeof r.lookShape !== 'object' ? null : r.lookShape;
    }
    const after = (n, id) => { const b = B[n]; if (b.reset) return (resetTo(n) || {})[id] || ''; return Object.hasOwn(b.picks, id) ? b.picks[id] : base(n)[id] || ''; };
    const sameAs = (n, shape) => table().every(s => (shape[s.id] || '') === after(n, s.id));
    // what Prepare sends: 'reset', {layer: kit or ''} of the sliders moved, or null
    function sent(n) {
      if (!bodyOn(n)) return null;
      const b = B[n], r = ctx.row(n);
      if (b.reset) return resetTo(n) && !(P[n] ? false : sameAs(n, r.shape || {}) && r.shapeSame !== false) ? 'reset' : null;
      const bs = base(n), out = {};
      for (const [id, k] of Object.entries(b.picks)) if ((bs[id] || '') !== k) out[id] = k;
      return Object.keys(out).length ? out : null;
    }
    const code = n => { const k = table().map(s => after(n, s.id)).filter(Boolean); return k.length ? 'SGBODY1-' + k.join('.') : ''; };
    function readCode(text) {                                                        // Save Garage's body code, checked as strictly as his
      const t = String(text || '').trim(), m = t.length <= 8 + 64 * 9 ? /^SGBODY1-([0-9a-f]{8}(?:\.[0-9a-f]{8})*)$/i.exec(t) : null;
      if (!m) return null;
      const layer = new Map(), out = {};
      for (const s of table()) for (const o of optsOf(s)) if (o[0] >= -1 && o[0] <= 1) layer.set(o[1], s.id);
      const kits = m[1].toLowerCase().split('.');
      if (kits.length > table().length) return null;
      for (const k of kits) { const l = layer.get(k); if (!l || Object.hasOwn(out, l)) return null; out[l] = k; }
      return out;
    }
    function unreset(n) {                                                            // a slider moved after "Reset body": the reset as picks
      const b = B[n];
      if (!b.reset) return;
      const to = resetTo(n) || {};
      b.picks = Object.fromEntries(table().map(s => [s.id, to[s.id] || ''])); b.reset = false;
    }
    function slide(n, id, at) {                                                      // at: 0 = no kit on that layer, 1.. = the table's amounts
      const s = table().find(y => y.id === id), o = s ? optsOf(s) : [];
      if (!s || !(at >= 0 && at <= o.length) || !bodyOn(n) || ctx.blocked()) return false;
      unreset(n);
      B[n].picks[id] = at ? o[at - 1][1] : '';
      return true;
    }
    function bodyPart(n) {
      const r = ctx.row(n), who = ctx.who[n], b = B[n], on = bodyOn(n), off = !on || ctx.blocked(), SL = table();
      if (!r || r.problem || !SL.length) return '';
      const lookNow = P[n] && P[n] !== 'own' ? lookOf(n, P[n]) : r.now !== 'own' ? lookOf(n, r.now) : null;
      const lookShape = lookNow && lookNow.body !== false ? lookNow.shape || lookNow.shapeRead || {} : null, to = resetTo(n);
      const notes = [];
      if (P[n] === 'own') notes.push(xb('bOwnPick', {who}));
      if (!P[n] && r.now === 'mixed') notes.push(xb('bNoReset', {who}));
      if (!P[n] && r.shapeSame === false) notes.push(xb('bNotSame'));
      const worn = Object.keys(r.wornShape || {}).length;
      if (worn && (!P[n] || P[n] === r.now)) notes.push(xb('bWorn', {n: worn}));
      const rows = SL.map(s => ({s, a: about(s)})), groups = GROUPS.filter(g => rows.some(y => y.a.g === g)), g = groups.includes(b.group) ? b.group : groups[0];
      const changed = rows.filter(({s}) => (r.shape?.[s.id] || '') !== after(n, s.id));
      const slider = ({s, a}) => {
        const o = optsOf(s), kit = after(n, s.id), at = kit ? o.findIndex(y => y[1] === kit) + 1 : 0, moved = (base(n)[s.id] || '') !== kit || b.reset && (r.shape?.[s.id] || '') !== kit;
        const theirs = lookShape && (lookShape[s.id] || '') !== kit ? ` <span class="ch-sl-look">${xb('bLookHas', {v: valueOf(s, lookShape[s.id] || '')})}</span>` : '';
        return `<div class="ch-sl${moved ? ' moved' : ''}"><label for="ch-sl-${n}-${s.id}">${esc(a.label)}</label><input type="range" id="ch-sl-${n}-${s.id}" data-ch-sl="${n}" data-layer="${s.id}" min="0" max="${o.length}" step="1" value="${Math.max(0, at)}" aria-describedby="ch-slh-${n}-${s.id}" ${off ? 'disabled' : ''}><output id="ch-slv-${n}-${s.id}" for="ch-sl-${n}-${s.id}">${esc(valueOf(s, kit))}</output>`
          + `${moved && !b.reset && Object.hasOwn(b.picks, s.id) ? `<button type="button" class="ch-sl-undo" id="ch-slu-${n}-${s.id}" data-action="chSlUndo" data-who="${n}" data-layer="${s.id}" ${off ? 'disabled' : ''}>${xb('bUndo')}</button>` : ''}<small class="ch-sl-help muted" id="ch-slh-${n}-${s.id}">${esc(a.help)}${theirs}</small></div>`;
      };
      const presets = bodyPresets(n), resetText = P[n] && P[n] !== 'own' ? xb('bResetLook', {name: lookOf(n, P[n])?.name || ''}) : r.now === 'own' ? xb('bResetOwn', {who}) : xb('bResetLook', {name: nameOf(n, r.now)});
      const canReset = on && !!to && !(b.reset && !sent(n)) && !sameAs(n, to);
      // 2.0.0: the body sliders are no Trial any more (the owner tried them in the game on his PS5, 2026-12-16: "sliders are working!")
      return `<div class="ch-body" id="ch-body-${n}" role="group" aria-labelledby="ch-bh-${n}"><h4 id="ch-bh-${n}">${xb('bTitle')}</h4>`
        + `<p class="muted small">${xb('bIntro', {who})}</p>${n ? `<p class="ch-held small" id="ch-bnote-${n}">${xb('bBeard')}</p>` : ''}`
        + notes.map(t => `<p class="ch-held small">${t}</p>`).join('')
        + (presets.length ? `<p class="ch-bsub">${xb('bPresets')}</p><p class="muted small">${xb('bPresetNote')}</p><div class="ch-kinds ch-bpresets" role="group">${presets.map(p => `<button type="button" id="ch-bp-${n}-${esc(p.id)}" data-action="chBodyPreset" data-who="${n}" data-preset="${esc(p.id)}" aria-pressed="${!b.reset && sameAs(n, p.shape)}" ${off ? 'disabled' : ''}>${xb('bBodyOf', {name: p.name})}</button>`).join('')}</div>` : '')
        + `<div class="ch-kinds ch-bgroups" role="group">${groups.map(k => `<button type="button" id="ch-bg-${n}-${k}" data-action="chBodyGroup" data-who="${n}" data-group="${k}" aria-pressed="${k === g}">${xb(k)}</button>`).join('')}</div>`
        + `<p class="muted small">${xb('bScale')}</p><div class="ch-sliders">${rows.filter(y => y.a.g === g).map(slider).join('')}</div>`
        + `<div class="ch-bcompare" id="ch-bcmp-${n}" aria-live="polite"><p class="ch-bsub">${xb('bCompare')}</p>${changed.length ? `<ul>${changed.map(({s, a}) => `<li>${esc(a.label)}: <span class="mono">${esc(valueOf(s, r.shape?.[s.id] || ''))} → ${esc(valueOf(s, after(n, s.id)))}</span></li>`).join('')}</ul>` : `<p class="muted small">${xb('bNoChange')}</p>`}</div>`
        + `<div class="ch-bactions"><button type="button" class="ch-more" id="ch-breset-${n}" data-action="chBodyReset" data-who="${n}" title="${esc(resetText)}" ${canReset && !ctx.blocked() ? '' : 'disabled'}>${xb('bReset')}</button><button type="button" class="ch-more" id="ch-bundo-${n}" data-action="chBodyUndo" data-who="${n}" ${(b.reset || Object.keys(b.picks).length) && !ctx.blocked() ? '' : 'disabled'}>${xb('bUndoAll')}</button></div>`
        + (to ? `<p class="muted small" id="ch-breset-say-${n}">${resetText}</p>` : '')
        + `<div class="ch-bcode"><label for="ch-bcode-${n}">${xb('bCode')}</label><input type="text" class="ch-q" id="ch-bcode-${n}" maxlength="${8 + 64 * 9}" autocomplete="off" spellcheck="false" placeholder="SGBODY1-…" value="${esc(b.code || code(n))}" ${off ? 'disabled' : ''}><button type="button" class="ch-more" id="ch-bcode-use-${n}" data-action="chBodyCode" data-who="${n}" ${off ? 'disabled' : ''}>${xb('bCodeUse')}</button>${b.bad ? `<p class="ch-held small" role="alert">${xb('bCodeBad')}</p>` : ''}<p class="muted small">${xb('bCodeHint')}</p></div>`
        + `</div>`;
    }
    function bodyClick(action, el) {
      const n = Number(el?.dataset?.who), b = B[n];
      if (!b) return false;
      if (action === 'chBodyGroup') { if (GROUPS.includes(el.dataset.group)) b.group = el.dataset.group; ctx.redraw(); return true; }
      if (ctx.blocked() || !bodyOn(n) && action !== 'chBodyUndo') return true;
      if (action === 'chBodyPreset') {
        const p = bodyPresets(n).find(y => y.id === el.dataset.preset);
        if (p) { b.picks = Object.fromEntries(table().map(s => [s.id, HEX8.test(p.shape[s.id] || '') ? p.shape[s.id] : ''])); b.reset = false; b.code = ''; b.bad = false; }
      } else if (action === 'chBodyReset') { if (resetTo(n)) { b.picks = {}; b.reset = true; b.code = ''; b.bad = false; } }
      else if (action === 'chBodyUndo') { b.picks = {}; b.reset = false; b.code = ''; b.bad = false; }
      else if (action === 'chSlUndo') { delete b.picks[el.dataset.layer]; b.code = ''; }
      else if (action === 'chBodyCode') {
        const got = readCode(b.code);
        if (got) { unreset(n); Object.assign(b.picks, got); b.code = ''; b.bad = false; } else b.bad = true;
      } else return false;
      ctx.changed();
      return true;
    }

    // 2026-12-23 (players: "her face, but the body of ..."): one person goes on at a time, so a second one took the first one off and the page
    // said nothing. With only the face of one and the body of the other wanted, one press makes it: the first person without the body, and the
    // other one's body shape on Body Sliders. was: the pick before this one and its parts (Take from this NPC)
    const was = [null, null], mixed = [null, null];                                  // mixed: {f, b} the two ids of the last press, said while it is so
    const shapeOf = l => l && l.body !== false && Object.values(l.shape || l.shapeRead || {}).some(Boolean) ? l.shape || l.shapeRead : null;
    function mixOf(n) {
      const w = was[n], NP = window.NpcParts, now = P[n] && P[n] !== 'own' && P[n] !== 'npc' ? lookOf(n, P[n]) : null, old = w && lookOf(n, w.id);
      if (!NP?.pick || !now || !old || !table().length) return null;
      const all = NP.has(now), mine = NP.value(n, now) || all, his = w.take || NP.has(old);
      const f = his.includes('face') && !his.includes('body') || mine.includes('body') && !mine.includes('face') ? old : his.includes('body') && !his.includes('face') ? now : null, b = f === old ? now : old;
      if (!f || f.split === false || !shapeOf(b)) return null;
      const parts = (f === old ? his : mine).filter(p => p !== 'body' && !(p === 'clothes' && f.needs?.clothes === 'body'));
      return parts.includes('face') ? {f, b, parts} : null;
    }
    function mix(n) {
      const m = mixOf(n);
      if (!m) return false;
      const kits = Object.fromEntries(table().map(s => [s.id, HEX8.test(shapeOf(m.b)[s.id] || '') ? shapeOf(m.b)[s.id] : '']));
      muted = true;
      try { if (P[n] !== m.f.id) set(n, m.f.id); was[n] = null; window.NpcParts.pick(n, m.f, m.parts); bodyApi.set(n, kits, true); mixed[n] = {f: m.f.id, b: m.b.id}; } finally { muted = false; }
      ctx.changed();
      return true;
    }
    function mixNow(n) {                                                             // "Raul's face with Kordell's body shape", as long as the picks are that
      const m = mixed[n], f = m && P[n] === m.f && !takesBody(n) ? lookOf(n, m.f) : null, b = f && lookOf(n, m.b);
      return b && shapeOf(b) && sameAs(n, shapeOf(b)) ? `<p class="np-line ch-mixed" id="ch-mixed-${n}">${icon('check')}<span>${esc(window.NpcParts.say({lang: ctx.lang}, 'mixNow', {a: f.name, b: b.name, button: (window.UI_COPY?.[ctx.lang()] || window.UI_COPY?.en || {}).generate || ''}))}</span></p>` : '';
    }
    // 2026-12-23 MATCH BODY TO FACE (Trial; the owner: "you put a face of a black dude, but the body stays white"; ui/npc-parts.js, engine/look_skin.py):
    // the face picked here, else the face that is on in the save (the row's 'skin' {can, on, tone, worn}), with the character's own body: its body
    // can get a skin of the face's colour. id and want: the studio's draft, before it is in the changes (else the pick here and its switch).
    // 2026-12-24: want null = on for every new face, as the save has it for the face that is on (same: the own body has the colour already).
    // null: nothing to match (their own face, a whole person). fig: the colour the body has then on the figure ({upper, lower} or '#rrggbb'),
    // null: the picture's own. SKIN_OWN: Lucia's and Jason's own body skin, measured on the game's pictures
    const SKIN_OWN = [{upper: '#9d7a63', lower: '#91705c'}, {upper: '#ad826e', lower: '#9b7361'}];
    // 2026-12-25 BY ITSELF (the owner, their own save: a dark face from an earlier version on Lucia's light body: "when the face is black, the body has to be the
    // same color ... Apply to all"): a face that is in the save already without its body colour gets it too, as soon as the character was looked at (the
    // studio's page asks skin()); it stands in the Review as every change and the button takes it back (kept on this PC for that face: SKIN_NO)
    const SKIN_NO = 'gse_skin_own', looked = [false, false];
    const listFace = n => { try { const l = window.LookBuilder?.api?.S?.look?.[n]; return !!l && (!!l.person || !!l.npc || !!l.face || (l.wear || []).some(k => window.NpcData?.shape?.(k[0], k[1])?.cat === '378ad10c')); } catch { return false; } };   // (another face goes on there: it brings its own colour)
    const skinNo = () => { try { const v = JSON.parse(localStorage.getItem(SKIN_NO) || '[]'); return Array.isArray(v) ? v.map(String) : []; } catch { return []; } };
    const skinKeep = (key, off) => { try { const L = skinNo().filter(x => x !== key); if (off) L.push(key); localStorage.setItem(SKIN_NO, JSON.stringify(L.slice(-60))); } catch { /* private mode: for this visit only */ } };
    function skinAsk(n, id = P[n], want = window.NpcParts?.skinWant?.(n) ?? null) {
      const r = ctx.row(n), NP = window.NpcParts, own = SKIN_OWN[n];
      if (!r || r.problem || !NP?.bodyOwn || id === 'own') return null;
      const out = (can, on, tone, x = {}) => ({can, on: can && on, tone: tone || '', own: own.upper, like: false, now: false, was: false, name: '', fig: can && on && tone ? tone : own, ...x});
      if (id === 'npc') { const p = NPC[n]; return p ? {...out(!!p.skinTone, want !== false, p.skinTone, {like: true, name: p.name}), fig: want !== false && p.skinTone || null} : null; }
      const onNow = r.took?.look || (isOn(r) ? r.now : ''), face = !r.took || (r.took.parts || []).includes('face');
      if (id && !(id === onNow && face && P[n] !== id)) {
        const l = lookOf(n, id);
        return l && (P[n] === id ? NP.bodyOwn(n, l) : l.split !== false && !NP.has(l).includes('body')) ? out(l.skin === true, want !== false, l.skinTone, {like: l.skinLike === true, same: l.skinSame === true, name: l.name}) : null;
      }
      // the face on now in the save
      const s = r.skin && typeof r.skin === 'object' ? r.skin : null, l = lookOf(n, onNow);
      if (r.now === 'own' && !r.took || l && !r.took && NP.has(l).includes('body') || r.took && (r.took.parts || []).includes('body')) return null;
      const was = s?.on === true, key = n + '|' + (onNow || r.now || ''), auto = !was && s?.can === true && looked[n] && !listFace(n) && !skinNo().includes(key), on = want === null ? was || auto : want === true;
      return {...out(s?.can === true, on, s?.tone, {like: l?.skinLike === true, name: r.took?.name || l?.name || '', now: true, was, auto, key}), ...(want === null && s?.worn ? {fig: s.worn} : {})};
    }
    // the switch for the face that is on now, without a new person: true | false to send, null: as the save has it
    const skinNow = n => { const a = P[n] ? null : skinAsk(n); return a && a.now && a.can && a.on !== a.was ? a.on : null; };
    function skinSet(n, v) {
      if (!(n === 0 || n === 1) || !window.NpcParts?.skinSet || ctx.blocked()) return false;
      const a = skinAsk(n), now = window.NpcParts.skinWant(n), next = a && v === (a.now ? a.was || a.auto : true) ? null : typeof v === 'boolean' ? v : null;
      if (a?.now && !a.was && a.can && typeof v === 'boolean') skinKeep(a.key, !v);      // (their own body colour with this face: remembered)
      if (now !== next) { window.NpcParts.skinSet(n, next); told(); }
      return true;
    }
    const skinSay = (key, vars) => window.NpcParts.say({lang: ctx.lang}, key, vars);
    const mixRow = n => { const m = mixOf(n), done = m ? '' : mixNow(n); return done ? done : m ? `<div class="ch-dress ch-mix" id="ch-mix-row-${n}" role="note"><span class="small">${esc(window.NpcParts.say({lang: ctx.lang}, 'mixLine'))}</span><button type="button" class="ch-more" id="ch-mix-${n}" data-action="chMix" data-who="${n}" ${ctx.blocked() ? 'disabled' : ''}>${icon('users')}<span>${esc(window.NpcParts.say({lang: ctx.lang}, 'mixBtn', {a: m.f.name, b: m.b.name}))}</span></button></div>` : ''; };

    function set(n, id) {
      const had = P[n];
      was[n] = had && id && had !== id && ![had, id].some(y => y === 'own' || y === 'npc') ? {id: had, take: window.NpcParts?.value?.(n, lookOf(n, had)) || null} : null;
      P[n] = id;
      if (id) { side = n; asIn = inStudio(); }                                       // (picked on another page: this one opens on that character)
      if (id !== 'npc') NPC[n] = null;
      if (had !== id) { window.NpcParts?.clear(n); redo[n] = null; }   // 2026-12-22 Take from this NPC: the ticks are of the pick
      if (had !== id && id) { const l = lookOf(n, id); if (l) follow(n, wears(n, l)); }      // (2026-12-23: the switch off, the tick off)
      if (!had && id) ctx.hold(n);                                                   // saved outfits never go with a look: out, and kept
      if (had && !id) ctx.release(n);                                                // ... until the look is taken off again
      told();
    }
    // 2026-12-23 (first-time users: "Back to Lucia" stayed grey while Mandy was picked): with her own look on, the way back takes the pick out
    const undoable = n => !canBack(n) && !!P[n] && P[n] !== 'own';
    // ... and the same for the look the save has on (2026-12-23, the lead's live try: Mandy on, "Back to Lucia" or Bella picked, then Mandy again:
    // her card did nothing, the other pick stayed and went into the save): it takes the other pick out, and the save stays as it is
    const stays = (n, l) => !!P[n] && P[n] !== l.id && idle(n, l);
    const pickName = n => P[n] === 'own' ? '“' + say('back', {who: ctx.who[n]}) + '”' : nameOf(n, P[n]);
    function toggle(n, id) {
      const r = ctx.row(n), l = lookOf(n, id);
      if (r && !r.problem && (id === 'own' ? undoable(n) : !!l && stays(n, l))) { set(n, null); return; }
      if (!r || r.problem || (id === 'own' ? !canBack(n) : !l || idle(n, l))) return;
      set(n, P[n] === id ? null : id);
    }

    // ---- drawing
    const letters = (name, people) => !people && /\d+$/.exec(name)?.[0] || String(name).split(/\s+/).slice(0, 2).map(w => /^[A-Z]{2}$/.test(w) ? w : [...w][0] || '').join('').slice(0, 2);
    // 2026-12-22 C4 (helper PROOF; engine/look_proof.py 'sure'): is this exactly the NPC? A pill under the name, apart from the line of
    // what was seen working: 'game' Checked (code, face and a real game picture agree), 'code' Face checked, else a faint Not checked yet
    const SURE = {game: ['sureGame', 'sureGameTip', 'shield'], code: ['sureCode', 'sureCodeTip', 'user']};
    function sure(l) {
      const s = SURE[l.sure];
      return s ? `<small class="ch-sure ch-sure-${esc(l.sure)}" title="${x(s[1])}">${icon(s[2])}<span>${x(s[0])}</span></small>` : `<small class="ch-sure ch-sure-none" title="${x('sureNoneTip')}"><span>${x('sureNone')}</span></small>`;
    }
    const kindOf = (n, l) => (l.seen === 'ps5' || l.seen === 'saves') && l.clothes && !l.ownBody && !dress[n] ? 'bare'   // what is known of the four is known with their clothes
      : ['ps5', 'saves', 'players', 'one', 'part'].includes(l.seen) ? l.seen : 'never';
    // 2026-12-23 SWAP PAGE: the same in one small sign beside the pill; its words (mark) show on the mouse, and in the bar once picked
    const sign = (n, l) => { const k = kindOf(n, l); return k === 'never' || k === 'bare' ? '' : `<i class="ch-ok ch-${k === 'part' ? 'fault' : k}" title="${x(k)}" aria-hidden="true">${icon(k === 'part' ? 'alert' : 'check')}</i>`; };
    function mark(n, l) {
      const kind = kindOf(n, l);
      const more = (l.body === false ? ' · ' + x('face') : '') + (l.whole ? ' · ' + x('whole') : '') + (l.ownBody ? ' · ' + x(kind === 'never' ? 'ownBody' : 'inClothes', {who: ctx.who[n]})
        : kind !== 'never' && l.try && wears(n, l) ? ' · ' + x('tryMark') : '');
      return `<small class="ch-mark ch-${kind === 'part' ? 'fault' : kind}">${kind === 'bare' || kind === 'never' ? '' : icon('check')}<span>${x(kind)}${more}</span></small>`;
    }
    // a look's picture, one of the files above (PIC), in the one place this file draws pictures: its card, and (2.1.8) its face on
    // the outfit pages (face)
    const picSvg = pic => pic ? `<svg class="fa-pimg" viewBox="0 0 64 64"><image href="${pic}" width="64" height="64" preserveAspectRatio="xMidYMid slice"/></svg>` : '';
    // 2.1.9 (Trial): the barber's hair a look gets, in one line (engine/characters.py BARBER HAIR: the barber's hairstyle and colour,
    // on Jason also the beard, as rows; the look's own hair kit drew as a bald head with a bandana on the owner's PS5). Bold and white
    // with a soft glow, as the owner wants such lines (one neat line, no walls of text; Jason's beard on a line of its own under it);
    // the names are the barber's own
    // the line names only what goes into this save: a colour, beard or beard colour only where the save has that barber row (the
    // engine's 'hairRows'; a row it does not have is not added, so the look keeps the player's own there)
    const hairLine = (l, r) => {
      const h = l.hair, p = h && h.parts, have = Array.isArray(r?.hairRows) ? r.hairRows : null;
      if (!h || !h.hair) return '';
      const pick = (...ks) => ks.filter(k => p[k] && (k === 'style' || have.includes(k))).map(k => p[k]).join(', ');
      const hair = p && have ? pick('style', 'colour') : h.hair, beard = p && have ? pick('beard', 'beardColour') : h.beard;
      return `<small class="ch-hair">${x('hairLine', {v: hair})}${beard ? `<span class="ch-beard">${x('beardLine', {v: beard})}</span>` : ''}</small>`;
    };
    function card(n, l, k) {
      const r = ctx.row(n), now = r.now === l.id, on = P[n] === l.id, off = idle(n, l), undo = off && stays(n, l), file = PIC.test(l.pic || '') ? l.pic : '', pic = file || sgFace(n, l);
      const tag = now ? off ? x('onNow') : x(again(r) ? 'again' : l.ownBody ? dressed(n, l) ? 'bodyOff' : 'bodyOn' : dressed(n, l) ? 'dress' : 'undress', {who: ctx.who[n]}) : '';
      return `<button type="button" class="ch-card${on ? ' on' : ''}${now ? ' now' : ''}" id="ch-${n}-${esc(l.id)}" data-action="chPick" data-who="${n}" data-look="${esc(l.id)}" aria-pressed="${on}" ${ctx.blocked() || off && !undo ? 'disabled' : ''}><span class="feature-pic ch-pic ch-c${k % 6}${pic && ctx.seen(pic) ? ' pic-ok' : ''}" aria-hidden="true"><b class="ch-letter">${esc(letters(l.name, l.kind === 'people'))}</b>${picSvg(esc(pic))}</span>${on ? `<span class="ch-tick" aria-hidden="true">${icon('check')}</span>` : ''}${tag ? `<em class="ch-tag">${tag}</em>` : ''}<strong class="ch-name" title="${esc(l.name)}">${esc(l.name)}</strong><span class="ch-one">${sure(l)}${sign(n, l)}</span><span class="ch-info">${undo ? `<small class="ch-out"><b class="ch-undo">${x('takeOut', {name: pickName(n)})}</b></small>` : ''}${mark(n, l)}${hairLine(l, r)}</span></button>`;
    }
    // "Back to Lucia": while another look is on, and whenever this save's own copy is kept. (A copy of another save says nothing about a save with
    // its own look on.) 2026-12-23 SWAP PAGE (the owner: "easy way to remove any NPC we switched"): the x beside whoever is on takes them off, a press
    // on it again leaves them; with somebody picked over the own look it takes the pick out; a kept copy that is not the look on now: an arrow back.
    // What comes back stands on the mouse, for a screen reader and, once pressed, in the bar. With that very copy on there is nothing to
    // press: it says so in the tab "Backup first" (keptCard)
    const backVars = n => { const k = ctx.kept(n), who = ctx.who[n]; return k ? {who, date: when(k.at), slot: ctx.slotName(k.slot)} : {who}; };
    const backHelp = n => { const k = ctx.kept(n), v = backVars(n), off = !canBack(n); return x(off ? 'kept' : k ? k.here ? 'backCopy' : 'backOther' : 'backStart', v) + (!off && !k && !ctx.marks(n) && lookOf(n, ctx.row(n).now)?.whole ? ' ' + x('noTattoos', v) : ''); };
    const backText = n => `<strong>${x('back', backVars(n))}${canBack(n) ? '' : ` <em class="ch-tag">${x('onNow')}</em>`}</strong> <small>${backHelp(n)}${undoable(n) ? ` <b class="ch-undo" id="ch-undo-${n}">${x('takeOut', {name: nameOf(n, P[n])})}</b>` : ''}</small>`;
    const backAttrs = n => `id="ch-${n}-own" data-action="chPick" data-who="${n}" data-look="own" aria-pressed="${P[n] === 'own'}" ${ctx.blocked() || !canBack(n) && !undoable(n) ? 'disabled' : ''}`;
    const hasBack = n => { const r = ctx.row(n); return !!r && !r.problem && (isOn(r) || !!ctx.kept(n)?.here); };
    function backBtn(n) {
      if (!hasBack(n) || !canBack(n) && !undoable(n)) return '';
      return `<button type="button" class="ch-back ch-x${P[n] === 'own' ? ' on' : ''}" ${backAttrs(n)} title="${undoable(n) ? x('takeOut', {name: nameOf(n, P[n])}) : x('back', backVars(n)) + '\n' + backHelp(n)}">${icon(isOn(ctx.row(n)) || undoable(n) ? 'x' : 'back')}<span class="ch-back-text sr-only">${backText(n)}</span></button>`;
    }
    const keptCard = n => hasBack(n) && !canBack(n) && !undoable(n) ? `<button type="button" class="ch-back now" ${backAttrs(n)}>${ctx.face(n)}<span class="ch-back-text">${backText(n)}</span></button>` : '';
    // the cards of one character: what the search and the filter leave, STEP at a time; the look that is on and the pick come
    // first when they are not among them. A list that fits in one go has no search, as before
    const plain = v => String(v).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’']/g, '').toLowerCase();
    // 2026-12-23 the owner, about the people nothing proves yet (engine/look_proof.py): "don't put them in the character NPC ... so we don't
    // have like a lot"; "you can still put them ... just a tab, not checked yet. When you press it, it will drop down all". So the list has the
    // checked ones (and those players saw working); all others are in one closed tab at its end, story people and monsters first. It opens
    // by itself when a search finds people only there. A code still shows them at once (the user asked for exactly that one)
    const loose = l => l.sure === '' && !l.seen;
    // 2026-12-23 (first-time users: "Hitmen" found nobody; that card is named Niko Bellic, its id is 'hitman'): the words of a look's id count too
    const also = l => `${l.aka || ''} ${String(l.id || '').replace(/_/g, ' ')}`;
    function looseTab(n, words, alone, ranked) {
      const f = find[n], hit = ranked ? ranked.filter(loose) : looks(n).filter(l => loose(l) && KINDS[f.kind](l) && words.every(w => plain(`${l.name} ${also(l)}`).includes(w)));
      if (!hit.length) return '';
      const open = f.loose ?? (alone && !!words.length), all = ranked ? hit : [...hit.filter(l => l.kind !== 'people'), ...hit.filter(l => l.kind === 'people')], show = all.slice(0, f.ln || STEP), left = all.length - show.length;
      return `<div class="ch-folk ch-loose" id="ch-loose-${n}"><button type="button" class="ch-folk-h" id="ch-loose-b-${n}" data-action="chLoose" data-who="${n}" aria-expanded="${!!open}">${icon('user')}<span>${x('sureNone')}</span><b>${all.length}</b>${icon('chevron')}</button>`
        + (open ? `<p class="small muted">${x('looseWhy')}</p><div class="ch-grid">${show.map((y, k) => card(n, y, k)).join('')}</div>${left > 0 ? `<button type="button" class="ch-more" id="ch-loose-more-${n}" data-action="chLooseMore" data-who="${n}">${x('more', {n: Math.min(STEP * 2, left)})}</button>` : ''}` : '') + '</div>';
    }
    function list(n) {
      const f = find[n], r = ctx.row(n), every = looks(n), all = every.filter(l => !loose(l));       // (2026-12-23: the JOH Hostess is a card like the others, the first one)
      if (every.length <= STEP) return {find: '', below: `<div class="ch-grid">${every.map((y, k) => card(n, y, k)).join('')}</div>`};
      const c = f.code && f.code.q === f.q && !f.code.wait ? f.code : null, words = plain(f.q).split(/\s+/).filter(Boolean);
      const SW = window.SearchWords;                                                // 2026-12-22 HOOK (SEARCH): ui/search-words.js, the best first
      const ranked = !c && SW && words.length ? SW.rank(every.filter(l => KINDS[f.kind](l)), f.q, {name: l => l.name, text: also, codes: l => l.id}) : null;   // (the list and the tab below it: one ranking, so a typing mistake is only guessed when nobody fits)
      const hit = c ? every.filter(l => c.ids.includes(l.id)) :
                  ranked ? ranked.filter(l => !loose(l)) :
                      all.filter(l => KINDS[f.kind](l) && words.every(w => plain(`${l.name} ${also(l)}`).includes(w)));
      const show = hit.slice(0, f.n), first = every.filter(l => (l.id === P[n] || l.id === r.now) && !show.includes(l)), left = hit.length - show.length;
      // 2026-12-23 (first-time users: "Duke" said "1 looks" over 2 cards): the pick and the look on that the search does not find stand apart,
      // with a line that says why; the count is the cards it found
      const firstIn = first.filter(l => hit.includes(l)), firstOut = first.filter(l => !hit.includes(l));
      const other = c && !hit.length && Array.isArray(c.other) && c.other.length ? c.other : null, o = 1 - n, oName = ctx.who[o];
      const tab = c ? '' : looseTab(n, words, !hit.length, ranked);
      // 2026-12-23 SWAP PAGE: one character is in view, so a name that only the other one has says so (as a code of the other one does)
      const away = c || hit.length || tab || !words.length ? 0 : looks(o).filter(l => words.every(w => plain(`${l.name} ${also(l)}`).includes(w))).length;
      return {find: `<div class="ch-find"><input type="search" id="ch-q-${n}" class="ch-q" maxlength="${Q_MAX}" autocomplete="off" spellcheck="false" value="${esc(f.q)}" placeholder="${x('search')}" aria-label="${x('search')}"><div class="ch-kinds" role="group">${Object.keys(KINDS).filter(k => k !== 'fMonsters' || all.some(KINDS[k])).map(k => `<button type="button" id="ch-kind-${n}-${k}" data-action="chKind" data-who="${n}" data-kind="${k}" aria-pressed="${f.kind === k}">${x(k)}</button>`).join('')}</div><span class="ch-count muted small" id="ch-count-${n}" role="status">${x(hit.length === 1 ? 'found1' : 'found', {n: hit.length})}</span></div>`,
      below: (c?.many && hit.length > 1 ? `<p class="ch-many" id="ch-many-${n}" role="status">${x('codeMany')}</p>` : '')
        + (other ? otherBox(n, o, oName, other) : '')
        + (away ? `<div class="ch-held ch-other" id="ch-away-${n}" role="status"><p>${x('otherName', {other: oName, n: away})}</p><button type="button" class="ch-more" id="ch-away-go-${n}" data-action="chAway" data-who="${n}">${x('otherShow', {other: oName})}</button></div>` : '')
        + (hit.length || other || tab ? '' : `<p class="ch-none muted" id="ch-none-${n}">${x(c ? 'codeNone' : 'none')}</p>${!c && SW ? SW.none(f.q, SW.near(every, f.q, {name: l => l.name}), esc, k => window.UI_COPY?.[ctx.lang()]?.[k], `ch-q-${n}`) : ''}`)
        + (firstOut.length ? `<p class="small muted ch-keptrow" id="ch-keptrow-${n}">${x('keptRow')}</p><div class="ch-grid" id="ch-kept-${n}">${firstOut.map(y => card(n, y, Math.max(0, all.indexOf(y)))).join('')}</div>` : '')
        + `<div class="ch-grid">${[...firstIn, ...show].map(y => card(n, y, Math.max(0, all.indexOf(y)))).join('')}</div>`
        + (left > 0 ? `<button type="button" class="ch-more" id="ch-more-${n}" data-action="chMore" data-who="${n}">${x('more', {n: Math.min(STEP * 2, left)})}</button>` : '')
        + tab};
    }
    // 2026-12-23 (first-time users: what the pills mean was only in a tooltip): the three pills and the two signs beside them, a line each (tabs)
    const legend = () => `<p class="ch-legend" id="ch-legend-0">${['game', 'code', ''].map(k => `<span class="ch-leg">${sure({sure: k})}<span>${x(k === 'game' ? 'legGame' : k === 'code' ? 'legCode' : 'legNone')}</span></span>`).join(' ')} <span class="ch-leg"><i class="ch-ok ch-saves" aria-hidden="true">${icon('check')}</i><span>${x('legWork')}</span></span> <span class="ch-leg"><i class="ch-ok ch-fault" aria-hidden="true">${icon('alert')}</i><span>${x('part')}</span></span></p>`;
    // 2026-12-23 (first-time users: Dook's code on Lucia's side said only "No look with this code here"): the code is of the other character:
    // one line and a button that goes there and picks that look (several: shows them there)
    const otherBox = (n, o, oName, ids) => { const one = ids.length === 1 ? lookOf(o, ids[0]) : null; return `<div class="ch-held ch-other" id="ch-other-${n}" role="status"><p>${one ? x('otherOn', {name: one.name, other: oName}) : x('otherMany', {other: oName, n: ids.length})}</p><button type="button" class="ch-more" id="ch-other-go-${n}" data-action="chOther" data-who="${n}" ${ctx.blocked() ? 'disabled' : ''}>${one ? x('otherGo', {name: one.name, other: oName}) : x('otherShow', {other: oName})}</button></div>`; };
    // 2026-12-23 the exact street people of the players' lists (engine/crowd.py cards()): one model has many people, so each is a card of
    // their own with every piece known (face, hair, hands). A pick is the page's "NPC from IDs" pick with that person's pieces. Folded:
    // open under "Street people", while one of them is picked or on, and when the search finds one (a name, or the model's code)
    const folkOf = n => (ctx.folk?.() || []).filter(y => y.inv === n), folkOn = n => P[n] === 'npc' && NPC[n]?.crowd || '';
    function folk(n) {
      const all = folkOf(n), f = find[n], r = ctx.row(n);
      if (!all.length) return '';
      const words = plain(f.q).split(/\s+/).filter(Boolean), code = CODE.test(f.q) ? f.q.trim().toLowerCase().replace(/^0x/, '').split('|')[0] : '', look = /\|look:(\d+)\s*$/i.exec(f.q)?.[1];
      const hit = all.filter(y => code ? y.codes.includes(code) && (look === undefined || String(y.n) === look) : words.every(w => plain(`${y.name} ${y.aka}`).includes(w)));
      if (!hit.length || !(f.kind === 'fAll' || f.kind === 'fPeople')) return '';
      const on = folkOn(n), open = f.folk ?? (f.kind === 'fPeople' || !!words.length || !!on || !!r?.crowd);
      // 2026-12-23 HOOKS (crowd): the drawn head of exactly this person's face where the 3D figures have it (engine crowd.face3d), else the number
      const cardOf = y => { const picked = on === y.id, now = r?.crowd === y.id, fp = y.face3d ? sgFace(n, {id: y.face3d}) : ''; return `<button type="button" class="ch-card ch-folkcard${picked ? ' on' : ''}${now ? ' now' : ''}" id="ch-${n}-${esc(y.id)}" data-action="chFolk" data-who="${n}" data-look="${esc(y.id)}" aria-pressed="${picked}" ${ctx.blocked() || now ? 'disabled' : ''}><span class="feature-pic ch-pic ch-c${y.n % 6}${fp ? ' pic-ok' : ''}" aria-hidden="true"><b class="ch-letter">${esc(String(y.n))}</b>${picSvg(esc(fp))}</span>${picked ? `<span class="ch-tick" aria-hidden="true">${icon('check')}</span>` : ''}${now ? `<em class="ch-tag">${x('onNow')}</em>` : ''}<strong class="ch-name">${esc(y.name)}</strong><small class="ch-sure ch-sure-code" title="${x('folkTip')}">${icon('user')}<span>${x('folkSure')}</span></small>${fp ? '' : `<small class="ch-sure ch-sure-none"><span>${x('folkNoPic')}</span></small>`}</button>`; };
      return `<div class="ch-folk" id="ch-folk-${n}"><button type="button" class="ch-folk-h" id="ch-folk-b-${n}" data-action="chFolkOpen" data-who="${n}" aria-expanded="${!!open}">${icon('user')}<span>${x('folkTitle')}</span><b>${hit.length}</b>${icon('chevron')}</button>${open ? `<p class="small muted">${x('folkSub')}</p><div class="ch-grid">${hit.map(cardOf).join('')}</div>` : ''}</div>`;
    }
    // the look that the game took off when it loaded this save (the engine's 'fell'), or null
    const fallen = n => { const r = ctx.row(n); return r && !r.problem && r.fell && (r.now === 'own' || r.now === 'mixed') ? lookOf(n, r.fell) : null; };
    function fell(n, who) {
      const l = fallen(n);
      if (!l) return '';
      const on = P[n] === l.id;
      return `<div class="ch-held ch-fell" id="ch-fell-${n}" role="note"><p>${x('fellText', {name: l.name, who})}</p><button type="button" class="ch-more ch-refit${on ? ' on' : ''}" id="ch-refit-${n}" data-action="chPick" data-who="${n}" data-look="${esc(l.id)}" aria-pressed="${on}" ${ctx.blocked() ? 'disabled' : ''}>${on ? icon('check') : ''}${x('putAgain', {name: l.name})}</button></div>`;
    }
    // a character with a body of its own, picked or on: what it wears, and the switch that takes the clothes off
    function bodyBox(n, l, who) {
      const on = l?.ownBody && wears(n, l);             // 2.1.9: its own body unless the switch was used; one line says what that means
      return l?.ownBody ? `<div class="ch-held ch-own" id="ch-own-${n}"><label class="ch-try"><input type="checkbox" id="ch-bare-${n}" data-ch-bare="${n}" ${on ? 'checked' : ''} ${ctx.blocked() ? 'disabled' : ''}><span>${x('bodyOf', {name: l.name})}<small class="ch-cline" id="ch-bline-${n}">${x(on ? 'bodyWarn' : 'clothesYours')}</small></span></label></div>` : '';
    }
    // 2.1.9: the switch of the clothes, named with the look picked (one with clothes of its own, not a body of its own), and one short
    // line that says what the choice means: its own clothes, made for its body, or the player's, which may not fit it (2026-12-23: that line and
    // the next one stand in the bar, where they say something the switch does not)
    const wearsOwn = n => { const l = P[n] && P[n] !== 'own' && P[n] !== 'npc' ? lookOf(n, P[n]) : null; return l && l.clothes && !l.ownBody && !l.whole ? l : null; };
    function clothesSwitch(n) {
      const l = wearsOwn(n);
      return `<label class="ch-switch"><input type="checkbox" id="ch-clothes-${n}" data-ch-clothes="${n}" ${(l ? wears(n, l) : dress[n]) ? 'checked' : ''} ${ctx.blocked() || noFit(l) ? 'disabled' : ''}><span>${l ? x('clothesOf', {name: l.name}) : x('clothes')}</span></label>`;
    }
    function clothesNote(n) {
      const l = wearsOwn(n);
      if (!l) return '';
      // all of them go on: the switch says it. With the ticks their own line says what stays; a person without a piece that can show: the greyed tick
      const on = wears(n, l), some = on && Number(l.fit?.of) > Number(l.fit?.show);
      return `<p class="ch-note${some || !on && !window.NpcParts ? '' : ' sr-only'}"><small class="ch-cline${some ? ' sr-only' : ''}" id="ch-cline-${n}">${x(on ? n ? 'clothesHis' : 'clothesHer' : 'clothesYours')}</small> ${fitLine(n, l)}</p>`;
    }
    // 2.1.17: one plain line under the switch: how many of the picked look's clothes can show, and what stays where they can't
    function fitLine(n, l) {
      const m = Number(l?.fit?.of) || 0, k = Math.min(m, Number(l?.fit?.show) || 0);
      return m > 0 ? `<small class="ch-cline ch-fit" id="ch-fit-${n}">${x(k >= m ? 'fitAll' : k > 0 ? 'fitSome' : 'fitNone', {n: k, m, left: m - k})}</small>` : '';
    }
    // 2.1.17 (the owner, 2026-12-20: "we need explanation ... do this, then do this"): the steps for a character with their clothes,
    // the real button names in quotes, the game's step last
    const howTo = () => `<div class="ch-steps ch-howto" id="ch-howto"><p class="ch-bsub">${x('howTitle')}</p><ol>${['how1', 'how2', 'how3', 'how4', 'how5'].map(k => `<li>${x(k)}</li>`).join('')}</ol>${helpLink()}</div>`;
    // 2026-12-22 HELP: the answer "How do I turn Lucia or Jason into an NPC?" of Help & errors, and the others of its section from there
    const helpLink = () => { const T = window.UI_COPY?.[ctx.lang()] || window.UI_COPY?.en || {}; return window.HelpPage && T.faqNav && T.faqQ_look_npc ? `<p class="ch-bsub"><button type="button" class="btn link-btn" id="ch-help-more" data-action="openView" data-view="faq" data-faq="t-look_npc">${esc(T.faqNav + ': ' + T.faqQ_look_npc)}</button></p>` : ''; };
    // what to do in the game, with a look picked or on (Niko Bellic's recipe has its own line, loadIt). 2026-12-22 (the owner: "sometimes
    // you need to load 2 times. It have to be mentioned, so people can know"): one step list right under the character's name, the
    // first thing under it once a look is picked: upload, load, still the old character: do not save, load it a second time
    // (twice(): the same words for the Upload step and the Look builder)
    function steps(n, l, who) {
      return !l || l.whole ? '' : `<div class="ch-steps ch-twice" id="ch-steps-${n}" role="note"><p class="ch-bsub">${icon('alert')}${x('twTitle')}</p><ol>${['tw1', 'st1', 'st2'].map(k => `<li>${x(k, {name: l.name, who})}</li>`).join('')}</ol><p class="small ch-tw-ok">${x('st3', {name: l.name, who})}</p></div>`;
    }
    // 2026-12-22 (plan v4): "Dress this character": the person picked here, or on now, goes on the Look builder's figure (its 'person', the
    // way AI Detection uses), so clothes, jewellery and tattoos are added there. Only where their face comes along (Take from this NPC).
    function dressAsk(n) {
      const r = ctx.row(n), id = P[n] || (r && isOn(r) ? r.now : ''), l = id && id !== 'own' && id !== 'npc' ? lookOf(n, id) : null;
      if (typeof ctx.dress !== 'function' || !r || r.problem || !l || l.hostess) return null;
      const take = P[n] ? window.NpcParts?.value(n, l) : null;
      return take && !take.includes('face') ? null : {l, only: dressed(n, l) && (!take || take.includes('clothes')) ? '' : 'face'};
    }
    const riskList = r => { const v = [...new Set(r.risk.filter(y => typeof y === 'string' && y))]; return v.length ? ` (${v.slice(0, 4).join(', ')}${v.length > 4 ? ' …' : ''})` : ''; };
    const dressBtn = n => { const a = dressAsk(n); return a ? `<button type="button" class="ch-more ch-go" id="ch-dress-${n}" data-action="chDress" data-who="${n}" title="${x('dressTip', {name: a.l.name})}" ${ctx.blocked() ? 'disabled' : ''}>${icon('user')}<span data-short="${x('dressShort')}">${x('dressBtn')}</span></button>` : ''; };

    // ---- 2026-12-23 SWAP PAGE: the switch, the small tabs, the character in view, the bar of the person picked (what each is: at `side` above)
    const partsHost = n => ({esc, lang: ctx.lang, row: ctx.row(n), ownTone: SKIN_OWN[n].upper});
    function nowOf(n) {                                                              // who is on in the save, one line (safe html; '' where it can't be read)
      const r = ctx.row(n), who = ctx.who[n];
      if (!r || r.problem) return '';
      const l = lookOf(n, r.now), took = window.NpcParts && r.took ? esc(window.NpcParts.now(partsHost(n), r.took)) : '', y = r.crowd ? folkOf(n).find(z => z.id === r.crowd) : null;   // (took: 2026-12-22 Take from this NPC)
      return fallen(n) ? x('nowFell', {who}) : r.person && !r.person.parts.length ? x('nowDressed', {name: r.person.name}) : r.person ? x('nowLook', {name: r.person.name}) : took || (r.now === 'own' ? x('nowOwn', {who}) : l ? x(r.clothes ? l.ownBody ? 'nowBody' : 'nowDressed' : 'nowLook', {name: l.name}) : y ? x('nowLook', {name: y.name}) : x('nowMixed'));
    }
    // 2026-12-24 Custom Build (the owner: "name Lucia and Jason like female and male"): Female / Male on the buttons; a sentence may still say Lucia or Jason
    const sexOf = n => String(window.UI_COPY?.[ctx.lang?.()]?.[n ? 'nlMale' : 'nlFemale'] || window.UI_COPY?.en?.[n ? 'nlMale' : 'nlFemale'] || ctx.who[n]);
    function sides() {
      return `<div class="ch-sides" role="group" aria-label="${esc(ctx.who.join(' / '))}">${[0, 1].filter(n => ctx.row(n)).map(n => {
        const now = nowOf(n), to = P[n] === 'own' ? x('ownLook') : P[n] ? esc(nameOf(n, P[n])) : '';
        return `<div class="ch-side ch-who-${n}${n === side ? ' on' : ''}"><button type="button" class="ch-side-b" id="ch-side-${n}" data-action="chSide" data-who="${n}" aria-pressed="${n === side}" title="${esc(ctx.who[n])}">${ctx.face(n)}<span class="ch-side-t"><b>${esc(sexOf(n))}${to ? ` <i class="ch-next" id="ch-next-${n}">→ ${to}</i>` : ''}</b>${now ? `<small title="${now}" id="ch-now-${n}">${now}</small>` : ''}</span></button>${backBtn(n)}</div>`; }).join('')}</div>`;
    }
    // the words of Share a look (ui/sharehub.js; its button's press goes there): of whoever is picked, or on now
    function shareOf(n, id) {
      const W = window.ShareHub?.words?.(ctx.lang()), r = ctx.row(n), who = P[n] && P[n] !== 'own' ? P[n] : r?.now && !['own', 'mixed'].includes(r.now) ? r.now : '';
      const text = (t, v) => esc(String(t || '').replace(/\{(\w+)\}/g, (m, k) => v[k] ?? m));
      return !W?.lkShare ? '' : who ? `<button type="button" class="ch-more ch-go" id="${id}-${n}" data-action="shxShareLook" data-who="${n}" title="${text(W.lkShare, {name: nameOf(n, who)})}">${icon('share')}<span>${text(W.lkShare, {name: nameOf(n, who)})}</span></button>` : `<span class="small muted">${text(W.lkOwn, {who: ctx.who[n]})}</span>`;
    }
    const loadLine = (n, l) => l?.whole ? `<p class="ch-note" id="ch-load-${n}">${x('loadIt', {name: l.name, who: ctx.who[n]})}</p>` : '';
    function tabs() {
      const rows = [0, 1].filter(n => ctx.row(n)), can = rows.filter(n => !ctx.row(n).problem), W = window.ShareHub?.words?.(ctx.lang()), what = (window.UI_COPY?.[ctx.lang()] || window.UI_COPY?.en || {}).chWhat;
      const seen = n => n === side || !can.includes(side) ? '' : ' hidden';          // (what is of one character: the one in view)
      const game = can.map(n => { const l = lookOf(n, ctx.row(n).now), next = P[n] ? lookOf(n, P[n]) : l, html = steps(n, P[n] === 'npc' ? {name: NPC[n].name} : next, ctx.who[n]) + (P[n] ? '' : loadLine(n, l)); return html ? `<div${seen(n)}>${html}</div>` : ''; }).join('');
      const tries2 = can.filter(n => looks(n).some(y => y.try)).map(n => `<label class="ch-try"${seen(n)}><input type="checkbox" id="ch-try-${n}" data-ch-try="${n}" ${tryOn(n) ? 'checked' : ''} ${ctx.blocked() || !dress[n] ? 'disabled' : ''}><span>${x('tries')}</span></label>`).join('');
      const list = [
        {k: 'what', icon: icon('info'), title: say('tabWhat'), body: `<p>${x('intro')}</p>${what ? `<p>${esc(what)}</p>` : ''}`},
        ...(W?.lkTitle ? [{k: 'share', icon: icon('share'), title: W.lkTitle, body: `<p>${esc(W.lkNone || '')}</p><p class="ch-b-go">${can.map(n => shareOf(n, 'ch-shlook')).join(' ')}</p>`}] : []),
        {k: 'keep', icon: icon('shield'), title: say('tabKeep'), body: `<div class="banner warn ch-warn" role="note">${icon('alert')}<span><strong>${x('warn')}</strong> ${x('warnText')}</span></div>${rows.map(keptCard).join('')}`},
        {k: 'how', icon: icon('list'), title: say('tabHow'), body: howTo()},
        {k: 'marks', icon: icon('check'), title: say('tabMarks'), body: legend()},
        {k: 'try', icon: icon('hanger'), title: say('tabTry'), body: tries2},
        {k: 'game', icon: icon('console'), title: say('tabGame'), body: game}
      ];
      return window.InfoTabs ? window.InfoTabs.html('chswap', list, {label: say('tabsSay')}) : list.map(t => t.body).join('');
    }
    // the old Body sliders of this page: one closed row under the cards (the Body Sliders page has them with the figure)
    const fold = n => { const b = bodyPart(n); return b ? `<div class="ch-folk ch-fold" id="ch-fold-${n}"><button type="button" class="ch-folk-h" id="ch-fold-b-${n}" data-action="chFold" data-who="${n}" aria-expanded="${folds[n]}" aria-controls="ch-fold-p-${n}">${icon('user')}<span>${xb('bTitle')}</span>${icon('chevron')}</button><div id="ch-fold-p-${n}"${folds[n] ? '' : ' hidden'}>${b}</div></div>` : ''; };
    function part(n) {
      const r = ctx.row(n), who = ctx.who[n];
      if (!r) return '';
      const open = `<section class="ch-part ch-who-${n}" id="ch-part-${n}" aria-labelledby="ch-h-${n}"${n === side ? '' : ' hidden'}><h3 class="sr-only" id="ch-h-${n}">${x('on', {who})} <em class="trial-chip">${esc(ctx.trial())}</em></h3>`;
      if (r.problem) return open + `<p class="ch-none muted" id="ch-none-${n}">${x('layout', {who})}</p></section>`;
      const L = list(n), l = lookOf(n, r.now), sk = P[n] ? null : skinAsk(n);       // (sk: 2026-12-23 Match body to face, the face on now)
      return open + `<div class="ch-tools">${L.find}${clothesSwitch(n)}${P[n] ? '' : dressBtn(n)}</div>`
        + fell(n, who) + (ctx.keepNote?.(n) || '') + (l && again(r) && P[n] !== 'npc' ? `<p class="ch-held small" id="ch-again-${n}">${r.again ? x('againText', {name: l.name}) : x('riskText', {name: l.name, list: riskList(r)})}</p>` : '')
        + (P[n] ? '' : bodyBox(n, l, who)) + skinRow(n, sk) + L.below + folk(n) + fold(n) + bar(n) + '</section>';
    }
    const skinRow = (n, a) => a?.can ? `<div class="ch-skin" id="ch-skin-${n}">${window.NpcParts.skinBox(partsHost(n), n, a, {id: 'ch-skinb-' + n, action: 'chSkin'})}</div>` : '';
    // 2026-12-23 (the owner: "imagine I put a slider and outfits on something, and then I ... put Vicky ... Which one will work? ... it's a conflict,
    // no?"): both do. Body sliders moved in this edit go on over the body of the person picked, pieces picked in this edit keep their place over
    // the person's clothes (engine: characters.py shape, wear_now.py). The bar says so, each with the button that leaves only the person's own.
    // Sliders of an EARLIER edit are part of the body in the save, and that body goes (shown with the engine on four real saves: none of three was
    // left): the bar says that too, and "Keep my sliders" moves them again, in this edit
    function before(n) {
      const r = ctx.row(n), of = r?.lookShape, b = B[n], bs = base(n);
      if (!b || b.reset || !r?.shape || !of || typeof of !== 'object' || r.now === 'mixed' || !takesBody(n) || !bodyOn(n)) return {};
      return Object.fromEntries(table().map(s => [s, r.shape[s.id]]).filter(([s, k]) => k && (of[s.id] || '') !== k && (bs[s.id] || '') !== k && !Object.hasOwn(b.picks, s.id) && optsOf(s).some(o => o[1] === k)).map(([s, k]) => [s.id, k]));
    }
    function staysNote(n, l) {
      if (!l || l.split === false) return '';
      const count = o => window.BodyPage?.sliders?.(n, o, table()) || Object.keys(o).length;
      const sl = l.body !== false && takesBody(n) ? sent(n) : null, k = sl && typeof sl === 'object' ? count(sl) : 0, old = l.body !== false ? count(before(n)) : 0;
      const wn = l.clothes && !l.ownBody && wears(n, l) ? ctx.wearsNow?.(n) || 0 : 0, off = ctx.blocked() ? 'disabled' : '';
      return (k ? `<p class="ch-note ch-keeps" id="ch-slkeep-${n}">${icon('info')}<span>${x('slStay', {name: l.name, n: k})}</span><button type="button" class="ch-more ch-go" id="ch-slown-${n}" data-action="chOwnBody" data-who="${n}" ${off}>${x('slOwn', {name: l.name})}</button></p>` : '')
        + (old ? `<p class="ch-note ch-keeps" id="ch-slgone-${n}">${icon('info')}<span>${x('slGone', {name: l.name, n: old})}</span><button type="button" class="ch-more ch-go" id="ch-slmine-${n}" data-action="chKeepBody" data-who="${n}" ${off}>${x('slKeep')}</button></p>` : '')
        + (wn ? `<p class="ch-note ch-keeps" id="ch-clkeep-${n}">${icon('info')}<span>${x('clStay', {n: wn})}</span><button type="button" class="ch-more ch-go" id="ch-clout-${n}" data-action="revDrop" data-rev="lw:${n}" ${off}>${x('clOut')}</button></p>` : '');   // (the Review's own x of the "Wear it now" row)
    }
    function bar(n) {
      const id = P[n], r = ctx.row(n), who = ctx.who[n], NP = window.NpcParts;
      if (!id || !r || r.problem) return '';
      const own = id === 'own', npc = id === 'npc' ? NPC[n] : null, l = own || npc ? null : lookOf(n, id), name = own ? say('back', {who}) : nameOf(n, id);
      const y = npc?.crowd ? folkOf(n).find(z => z.id === npc.crowd) : null, file = l && PIC.test(l.pic || '') ? l.pic : '', pic = file || (l ? sgFace(n, l) : y?.face3d ? sgFace(n, {id: y.face3d}) : '');
      const face = own ? ctx.face(n) : `<span class="feature-pic ch-pic ch-c0${pic && (y || ctx.seen(pic)) ? ' pic-ok' : ''}" aria-hidden="true"><b class="ch-letter">${esc(y ? String(y.n) : letters(name))}</b>${picSvg(esc(pic))}</span>`;
      const pieces = npc ? ['face', 'hair', 'body'].reduce((a, g) => a + npc[g].length, 0) + (npc.dressed ? npc.outfit.length : 0) : 0;   // 2.1.3 an NPC from IDs
      const title = own ? x('back', {who}) : npc ? x('npcPicked', {who, name}) : `${esc(who)} → ${esc(name)}`, say1 = npc ? x('npcOff') : x('barX', {name: pickName(n)});
      const sub = own ? `<small>${backHelp(n)}</small>` : npc ? `<small>${x('npcAbout', {n: pieces})}</small>` : l ? mark(n, l) + (l.hostess ? ` <small>${x('hoText')}</small>` : ' ' + hairLine(l, r)) : '';
      const go = own ? '' : dressBtn(n) + shareOf(n, 'ch-share');
      const notes = (ctx.held(n) ? `<p class="ch-note" id="ch-held-${n}" role="status">${x('picksOut', {who})}</p>` : '') + staysNote(n, l) + clothesNote(n) + bodyBox(n, l, who) + (npc ? skinRow(n, skinAsk(n)) : '') + mixRow(n) + loadLine(n, l) + (l?.hostess ? `<p class="ch-note">${x('hoBack', {who})}</p>` : '');
      return `<div class="ch-bar${own ? ' own' : ''}" id="ch-bar-${n}" role="region" aria-label="${title}"><div class="ch-b-row"><div class="ch-b-who"${npc ? ` id="ch-npc-${n}"` : ''}>${face}<p class="ch-b-text"><strong title="${title}">${title}${npc ? ` <em class="trial-chip">${esc(ctx.trial())}</em>` : ''}</strong><span class="ch-b-sub">${sub}</span></p>`
        + `<button type="button" class="ch-x" id="${npc ? 'ch-npc-off' : 'ch-off'}-${n}" data-action="${npc ? 'chNpcOff' : 'chOff'}" data-who="${n}" title="${say1}" ${ctx.blocked() ? 'disabled' : ''}>${icon('x')}<span class="sr-only">${say1}</span></button></div>`
        + (l && NP && !l.hostess ? NP.row(partsHost(n), n, l) : '') + (go ? `<div class="ch-b-go">${go}</div>` : '') + `</div>${notes ? `<div class="ch-b-notes">${notes}</div>` : ''}</div>`;
    }
    // the bar goes with its x: the keyboard goes on at the card of whoever was in it (only when nothing else has the focus by then)
    function toCard(n, id) {
      const go = () => { const d = typeof document === 'object' ? document : null, a = d?.activeElement; if (d?.getElementById && (!a || a === d.body)) d.getElementById(`ch-${n}-${id}`)?.focus?.({preventScroll: true}); };
      go(); if (typeof window === 'object' && window.requestAnimationFrame) window.requestAnimationFrame(go);
    }

    // ---- 1.2.7 Body Editor (Trial, ui/body-page.js): the same picks (B and P), read and changed through this small API, so both
    // pages show one truth and Prepare sends what sent() and change() make. A kit '' is "not set": no kit on that layer.
    const amountOf = (s, kit) => { const o = kit ? optsOf(s).find(y => y[1] === kit) : null; return o ? o[0] : null; };
    const kitAt = (s, amount) => { const o = optsOf(s); let best = null; for (const y of o) if (!best || Math.abs(y[0] - amount) < Math.abs(best[0] - amount)) best = y; return best ? best[1] : ''; };
    function bodyWhy(n) {                                                            // '' when the body can change, else why not
      const r = ctx.row(n);
      if (!r) return 'none';
      if (r.problem) return 'layout';
      if (!table().length) return 'none';
      if (P[n] === 'own' || P[n] === 'npc') return 'own';                            // (2.1.3: its note says why: npcNoBody)
      if (ctx.blocked()) return 'blocked';
      return '';
    }
    let muted = false;                                                               // mute(): the Body Editor draws its own part first
    const told = () => { if (!muted) ctx.changed(); };
    const bodyApi = {
      mute(fn) { muted = true; try { return fn(); } finally { muted = false; } },
      table: () => table().map(s => ({id: s.id, name: s.name, opts: optsOf(s).map(o => [o[0], o[1]]), ...about(s)})),
      why: bodyWhy,
      kit: (n, id) => after(n, id),
      amount(n, id) { const s = table().find(y => y.id === id); return s ? amountOf(s, after(n, id)) : null; },
      saved(n) { const r = ctx.row(n); return {...(r?.shape || {})}; },                // the body in the save now {layer: kit}
      base: n => ({...base(n)}),
      kitAt(id, amount) { const s = table().find(y => y.id === id); return s ? kitAt(s, amount) : ''; },
      amountOf(id, kit) { const s = table().find(y => y.id === id); return s ? amountOf(s, kit) : null; },
      text(id, kit) { const s = table().find(y => y.id === id); return s ? valueOf(s, kit) : ''; },
      // 2026-12-22 the dressed 3D figure (ui/stage3d-body.js, its setBody): this body as {slider name as in ui/body3d/moves.js: amount}; kits: other
      // picks ({layer: kit}, e.g. saved(n)) in place of the ones now. The three late names go by the game's own number (as in ui/body-page.js)
      values(n, kits = null) { const late = {e6ddd8d7: '2651eb30', '7adb761f': '7de8f05d', '1f4b44fb': 'b0eae798'}, out = {}; if (!B[n]) return out; for (const s of table()) { const k = kits ? kits[s.id] || '' : after(n, s.id), a = k ? amountOf(s, k) : null; out[late[s.id] ? 'Other: ' + late[s.id] : String(s.name).replace(/^Other: control /, 'Other: ')] = a ?? 0; } return out; },
      moved: (n, id) => !!B[n] && !B[n].reset && Object.hasOwn(B[n].picks, id),       // its own Undo has something to do
      snap: n => B[n] ? {picks: {...B[n].picks}, reset: B[n].reset} : null,
      restore(n, s) { if (!B[n] || !s || bodyWhy(n)) return false; B[n].picks = {...s.picks}; B[n].reset = !!s.reset; B[n].code = ''; B[n].bad = false; told(); return true; },
      // kits: {layer: kit or ''}; replace: every other layer goes to "not set" (a whole body: a preset, a code, a quick shape)
      set(n, kits, replace = false) {
        if (bodyWhy(n) || !kits || typeof kits !== 'object') return false;
        const ok = new Map(table().map(s => [s.id, new Set(optsOf(s).map(o => o[1]))]));
        if (Object.entries(kits).some(([id, k]) => !ok.has(id) || k !== '' && !ok.get(id).has(k))) return false;
        unreset(n);
        if (replace) B[n].picks = Object.fromEntries(table().map(s => [s.id, kits[s.id] || '']));
        else Object.assign(B[n].picks, kits);
        B[n].code = ''; B[n].bad = false; told(); return true;
      },
      undo(n, id) { if (!B[n] || B[n].reset || !Object.hasOwn(B[n].picks, id)) return false; delete B[n].picks[id]; told(); return true; },
      undoAll(n) { if (!B[n]) return false; Object.assign(B[n], {picks: {}, reset: false, code: '', bad: false}); told(); return true; },
      canReset(n) { const to = resetTo(n), b = B[n]; return !bodyWhy(n) && !!to && !(b.reset && !sent(n)) && !sameAs(n, to); },
      reset(n) { if (!bodyApi.canReset(n)) return false; Object.assign(B[n], {picks: {}, reset: true, code: '', bad: false}); told(); return true; },
      resetText(n) { const r = ctx.row(n), who = ctx.who[n]; return !r ? '' : P[n] && P[n] !== 'own' ? sayB('bResetLook', {name: lookOf(n, P[n])?.name || ''}) : r.now === 'own' ? sayB('bResetOwn', {who}) : sayB('bResetLook', {name: nameOf(n, r.now)}); },
      code, readCode,
      presets: n => bodyPresets(n).map(p => ({id: p.id, name: p.name, seen: p.seen, tried: typeof p.tried === 'boolean' ? p.tried : ['ps5', 'saves', 'players', 'one', 'part'].includes(p.seen), kind: p.kind || '', sameAs: p.sameAs || '', shape: {...p.shape}, on: !B[n].reset && sameAs(n, p.shape)})),
      // what changes against the save: [{id, from, to}] (kits)
      // (2026-12-23 BODY2 #8: against what the picked person brings, as sent() does; a reset against the save)
      changes(n) { const r = ctx.row(n); if (!r) return []; const from = B[n].reset ? r.shape || {} : base(n); return table().filter(s => (from[s.id] || '') !== after(n, s.id)).map(s => ({id: s.id, from: from[s.id] || '', to: after(n, s.id)})); },
      lookHas(n, id) { const r = ctx.row(n); if (!r) return null; const l = P[n] && P[n] !== 'own' ? lookOf(n, P[n]) : r.now !== 'own' ? lookOf(n, r.now) : null; const sh = l && l.body !== false ? l.shape || l.shapeRead || {} : null; return sh && (sh[id] || '') !== after(n, id) ? sh[id] || '' : null; },
      // 1.2.7: a look that writes two or three kits on this control (engine: shapeTwice); its game handling is not known
      twice(n, id) { const r = ctx.row(n); if (!r) return false; const l = P[n] && P[n] !== 'own' ? lookOf(n, P[n]) : r.now !== 'own' ? lookOf(n, r.now) : null; return !!l && Array.isArray(l.shapeTwice?.[id]); },
      build: n => { const b = ctx.row(n)?.build; return b && typeof b === 'object' && Number.isFinite(b.value) ? {value: b.value, kit: String(b.kit || '')} : null; },   // the save's fitness build (engine: row.build)
      // the notes the Characters page shows over its sliders (plain text)
      notes(n) {
        const r = ctx.row(n), who = ctx.who[n], out = [];
        if (!r || r.problem) return out;
        if (P[n] === 'npc') out.push(say('npcNoBody'));                                // 2.1.3
        if (P[n] === 'own') out.push(sayB('bOwnPick', {who}));
        if (!P[n] && r.now === 'mixed') out.push(sayB('bNoReset', {who}));
        if (!P[n] && r.shapeSame === false) out.push(sayB('bNotSame'));
        const worn = Object.keys(r.wornShape || {}).length;
        if (worn && (!P[n] || P[n] === r.now)) out.push(sayB('bWorn', {n: worn}));
        return out;
      },
      look: n => P[n] && P[n] !== 'own' ? lookOf(n, P[n])?.name || '' : '',   // the look picked in this edit ('' for none)
      lookNow: n => { const r = ctx.row(n); return r && r.now && r.now !== 'own' ? r.person?.name || r.took?.name || nameOf(n, r.now) : ''; },
      sent: n => sent(n)
    };

    return {
      body: bodyApi,
      name: () => say('name'), hint: () => say('hint'), intro: () => x('intro'),
      // 2.1.8: the picture of look `id` of character n for its face on the outfit pages ('' when its card has none)
      face(n, id) { const l = looks(n).find(y => y.id === id); return picSvg(l && PIC.test(l.pic || '') ? l.pic : ''); },
      ownShape: n => ({...(ctx.kept(n)?.shape || {})}),        // 2026-12-24 the body sliders of the own look kept on this PC (Custom Build: a person after a person)
      pick: n => P[n], npcOf: n => P[n] === 'npc' && NPC[n] ? JSON.parse(JSON.stringify(NPC[n])) : null,
      // 2026-12-24 Custom Build (ui/npc-people.js, the window NPCs): the street people of the players' lists of character n (read only), and the look
      // on in the save that the game took off or may drop after the next save ({look, name}, else null): "Put it on again"
      folk: n => folkOf(n),
      againOf: n => { const r = ctx.row(n); return r && !r.problem && again(r) && r.now && r.now !== 'own' && lookOf(n, r.now) ? {look: r.now, name: nameOf(n, r.now)} : null; },
      // 2026-12-23 "Back to Lucia" for the Character Studio's figure (a click on it there is chPick 'own', as on the card here): {can, on, text, help}
      back(n) {
        const r = n === 0 || n === 1 ? ctx.row(n) : null; if (!r || r.problem) return null;
        const k = ctx.kept(n), v = k ? {who: ctx.who[n], date: when(k.at), slot: ctx.slotName(k.slot)} : {who: ctx.who[n]};
        // npc: somebody else, or a part of them, is on in the save, whoever it is ('name'), also one no card knows (2026-12-23 the x on the name there)
        const npc = isOn(r) || !!r.took;
        return {can: canBack(n), on: P[n] === 'own', text: say('back', v), help: say(k ? k.here ? 'backCopy' : 'backOther' : 'backStart', v), npc, name: !npc ? '' : r.person?.name || r.took?.name || nameOf(n, r.now), person: r.person || null};   // (person: 2026-12-24 one of the game's people)
      },
      // 2.1.3 Build from IDs: the Look builder's NPC as this page's pick (null takes it out again). {name, face, hair, body, outfit,
      // dressed}: lists of [id, state] of 8 hex digits each; anything else is refused here, and the engine checks it all again
      npc(n, p) {
        const r = ctx.row(n), ok = l => Array.isArray(l) && l.length <= 64 && l.every(y => Array.isArray(y) && y.length === 2 && y.every(z => HEX8.test(z)));
        if (!(n === 0 || n === 1)) return false;
        if (!p) { if (P[n] === 'npc') set(n, null); return true; }
        if (!r || r.problem || ctx.blocked() || !['face', 'hair', 'body', 'outfit'].every(g => ok(p[g])) || !p.face.length) return false;
        const ids = new Set(['face', 'hair', 'body', 'outfit'].flatMap(g => p[g].map(y => y[0])));
        const any = p.anyway && typeof p.anyway === 'object' ? Object.entries(p.anyway) : [];   // 2.1.4 Use anyway: {id: part}, never-seen pieces
        if (any.length > 8 || !any.every(([k, v]) => HEX8.test(k) && ids.has(k) && typeof v === 'string' && /^[a-z]{3,12}$/.test(v))) return false;
        NPC[n] = {name: String(p.name || '').replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, 40) || say('npcTag'), dressed: !!p.dressed && p.outfit.length > 0,
          ...Object.fromEntries(['face', 'hair', 'body', 'outfit'].map(g => [g, p[g].map(y => [y[0], y[1]])])), ...(any.length ? {anyway: Object.fromEntries(any)} : {}), ...(typeof p.crowd === 'string' && /^x_[0-9a-z]{4,40}_\d{1,3}$/.test(p.crowd) ? {crowd: p.crowd} : {}),   // (crowd: the card of an exact street person)
          ...(typeof p.skinTone === 'string' && /^#[0-9a-f]{6}$/i.test(p.skinTone) ? {skinTone: p.skinTone} : {})};   // (2026-12-23 Match body to face: the engine knows a body skin of this face's colour)
        if (P[n] === 'npc') ctx.changed(); else set(n, 'npc');
        return true;
      },
      count: () => P.filter(Boolean).length + [0, 1].filter(n => !P[n] && (sent(n) || skinNow(n) !== null)).length,
      trials: () => P.filter(Boolean).length + [0, 1].filter(n => skinNow(n) !== null).length,     // 2.0.0: the looks are Trial picks; the body sliders alone are not any more
      bodyPick: n => !!sent(n) || skinNow(n) !== null,                                                       // 1.2.6: Body sliders picked (with a look or alone)
      skin: (n, ...x) => { const first = (n === 0 || n === 1) && !looked[n]; if (first) { looked[n] = true; if (skinAsk(n)?.auto) setTimeout(told, 0); } return skinAsk(n, ...x); }, skinWant: n => window.NpcParts?.skinWant?.(n) ?? null,         // 2026-12-23 Match body to face: how it stands, and the switch (the studio's button)
      skinSet,
      autos: () => [0, 1].filter(n => skinNow(n) !== null && skinAsk(n)?.auto && !sent(n) && window.NpcParts?.skinWant?.(n) == null).length,      // (2026-12-25 the body colour of its own accord: nobody loses a pick with it, so no question when another save is opened)
      clear() { P = [null, null]; NPC[0] = NPC[1] = was[0] = was[1] = mixed[0] = mixed[1] = null; window.NpcParts?.clear(); for (const b of B) Object.assign(b, {picks: {}, reset: false, code: '', bad: false}); },                                                  // another save, or Undo all; the switches stay
      pane() { if (asIn !== inStudio()) side = asIn = inStudio(); if (!ctx.row(side) && ctx.row(1 - side)) side = 1 - side; return `<div class="ch-page">${sides()}${tabs()}${[0, 1].map(part).join('')}</div>`; },
      // what Prepare sends besides the row's own fields; now: the look the choice was made on (the engine refuses another one)
      change: n => {
        const r = ctx.row(n), out = P[n] ? {now: r?.now ?? null, look: P[n], clothes: P[n] === 'own' ? dress[n] : P[n] === 'npc' ? !!NPC[n]?.dressed : wears(n, lookOf(n, P[n]) || {})} : {}, s = sent(n);
        const take = P[n] && P[n] !== 'own' && P[n] !== 'npc' ? sentParts(n, lookOf(n, P[n])) : null;   // 2026-12-22 Take from this NPC
        if (take) out.take = take;
        if (P[n] && skinAsk(n)?.on) out.skinMatch = true;   // 2026-12-23 Match body to face (npc-parts.js, look_skin.py)
        if (P[n] === 'npc' && NPC[n]) out.npc = {name: NPC[n].name, face: NPC[n].face, hair: NPC[n].hair, body: NPC[n].body, outfit: NPC[n].outfit,   // 2.1.3
          ...(NPC[n].anyway ? {anyway: NPC[n].anyway} : {})};   // 2.1.4 Use anyway: the parts picked for never-seen pieces
        const k = skinNow(n);                                                         // (... for the face that is on now: no new person)
        return s || k !== null ? {now: r?.now ?? null, look: null, clothes: r?.clothes === true, ...out, ...(s ? {shape: s, shapeNow: r?.shape || {}} : {}), ...(k !== null ? {skinMatch: k, ...(k && skinAsk(n)?.auto && window.NpcParts?.skinWant?.(n) == null ? {skinAuto: true} : {})} : {})} : out;   // 1.2.6 Body sliders (skinAuto: by itself, never a reason to stop)
      },
      review(n) {
        const l = lookOf(n, P[n]), own = P[n] === 'own', who = ctx.who[n], s = sent(n), k = skinNow(n);
        const skinLi = k === null ? '' : `<li><span>${esc(skinSay(k ? 'csSkinRev' : 'csSkinRevOff', {who}))} <small><span class="trial">${esc(ctx.trialTag())}</span></small></span><span class="mono"><b>${xb('rBodyTag')}</b></span></li>`;   // 2026-12-23 Match body to face
        const body = skinLi + (s ? `<li><span>${xb(s === 'reset' ? 'rReset' : 'rBody', {who, n: window.BodyPage?.sliders?.(n, s, table()) || Object.keys(s).length})}</span><span class="mono"><b>${xb('rBodyTag')}</b></span></li>` : '');
        if (!P[n]) return body;
        // 2026-12-22 HOOK (DEADA): the person's clothes that come along as the Wear it now list, said in one plain sentence (ctx.lookSay)
        const wn = ctx.lookSay ? ctx.wearsNow?.(n) || 0 : 0, say = name => ctx.lookSay(n, name, wn);
        const skn = P[n] === 'npc' && skinAsk(n)?.on ? ` · ${esc(skinSay('csSkinMatch'))}` : '';
        if (P[n] === 'npc' && ctx.lookSay && !NPC[n]?.dressed) return body + `<li><span>${esc(say(NPC[n]?.name || ''))} <small>· ${x('npcTag')}${skn} <span class="trial">${esc(ctx.trialTag())}</span>${(k => k ? ` · <span class="trial ch-rev-never">${x('npcNever', {n: k})}</span>` : '')(Object.keys(NPC[n]?.anyway || {}).length)}</small></span><span class="mono"><b>${x('newLook')}</b></span></li>`;
        if (P[n] === 'npc') return body + `<li><span>${esc(who)} → ${esc(NPC[n]?.name || '')} <small>· ${x('npcTag')}${skn} · ${x(NPC[n]?.dressed ? 'dressed' : 'undressed')} <span class="trial">${esc(ctx.trialTag())}</span>${(k => k ? ` · <span class="trial ch-rev-never">${x('npcNever', {n: k})}</span>` : '')(Object.keys(NPC[n]?.anyway || {}).length)}</small></span><span class="mono"><b>${x('newLook')}</b></span></li>`;
        const take = !own && l ? sentParts(n, l) : null, tk = !own && window.NpcParts && (take || !window.NpcParts.value?.(n, l)) ? window.NpcParts.review({esc, lang: ctx.lang}, n, l) : '';     // 2026-12-22 Take from this NPC
        const bare = Array.isArray(take) && !take.includes('clothes');   // 2026-12-23 (first-time users #5): what is sent: Take from this NPC without Clothes is no clothes
        const cl = !own && l?.clothes && !l.ownBody && (bare || !wears(n, l)) && wn > 0 && ctx.withSay ? ctx.withSay(n, wn) : '';   // the person's clothes do come along, as the Wear it now list
        if (cl) return body + `<li><span>${esc(who)} → ${esc(l?.name || '')}${tk ? ` · ${esc(tk)}` : ''} <small>· ${esc(cl)} <span class="trial">${esc(ctx.trialTag())}</span></small></span><span class="mono"><b>${x('newLook')}</b></span></li>`;
        return body + `<li><span>${own ? x('back', {who}) : `${esc(who)} → ${esc(l?.name || '')}`}${tk ? ` · ${esc(tk)}` : ''} <small>${l?.ownBody ? `· ${x(wears(n, l) ? 'ownBody' : 'inClothes', {who})} ` : l?.clothes ? `· ${x(wears(n, l) && !bare ? 'dressed' : 'undressed')} ` : ''}<span class="trial">${esc(ctx.trialTag())}</span></small></span><span class="mono"><b>${x(own ? 'ownLook' : 'newLook')}</b></span></li>`;
      },
      // why saved outfits and "Wear it now" are off for this character (plain text)
      offText(n) {
        const who = ctx.who[n], r = ctx.row(n);
        return (P[n] === 'own' ? say('offBack', {who}) : P[n] ? say('offPick', {who, name: nameOf(n, P[n])}) : say('offSave', {who, name: nameOf(n, r?.now)})) + ' ' + say('offTail', {who});
      },
      // 2026-12-12: another look is on in this save and stays (the way back is not picked): how to wear saved outfits again
      // (plain text; '' when not). The Outfits page shows it under its note that the look stays when the save loads
      ownFirst(n) {
        const r = ctx.row(n);
        return r && isOn(r) && !r.problem && P[n] !== 'own' ? say('ownFirst', {who: ctx.who[n]}) : '';
      },
      click(action, el) {
        const n = Number(el?.dataset?.who), f = find[n];
        if (action === 'chKind' && f && KINDS[el.dataset.kind]) { f.kind = el.dataset.kind; f.n = f.ln = STEP; f.folk = undefined; ctx.redraw(); return true; }
        if (action === 'chMore' && f) { f.n += STEP * 2; ctx.redraw(); return true; }
        if (/^ch(Body|Sl)/.test(action || '')) return bodyClick(action, el);
        if (action === 'chSide') { if (find[n] && ctx.row(n)) { side = n; if (ctx.turn?.(n)) asIn = inStudio(); ctx.redraw(); } return true; }   // 2026-12-23 SWAP PAGE: Lucia | Jason (as a page of the studio: the studio's too)
        if (action === 'chOff') { const was1 = P[n]; if (!ctx.blocked() && was1) { set(n, null); toCard(n, was1); } return true; }   // ... the x of the bar
        if (action === 'chKeepBody') { if (!ctx.blocked()) bodyApi.set(n, before(n)); return true; }                          // "Keep my sliders": the ones in the save, moved again in this edit
        if (action === 'chOwnBody') { if (!ctx.blocked()) bodyApi.undoAll(n); return true; }                                 // ... "Use Vicki's own body": the sliders of this edit out
        if (action === 'chFold') { if (n in folds) { folds[n] = el.getAttribute ? el.getAttribute('aria-expanded') !== 'true' : !folds[n]; ctx.redraw(); } return true; }
        if (action === 'chAway' && f) {                                                                                      // ... the name found on the other side
          const o = 1 - n; Object.assign(find[o], {q: f.q, n: STEP, ln: STEP, kind: 'fAll', folk: undefined, loose: undefined, code: null}); side = o; ctx.redraw();
          if (typeof document === 'object') document.getElementById?.(`ch-q-${o}`)?.focus?.({preventScroll: true});
          return true;
        }
        if (action === 'npcParts') { if (!ctx.blocked() && window.NpcParts?.click(el)) { ticked(n); ctx.changed(); } return true; }   // 2026-12-22 Take from this NPC
        if (action === 'chSkin') { const a = skinAsk(n); if (a?.can) skinSet(n, !a.on); return true; }   // 2026-12-23 Match body to face, the face on now
        if (action === 'chDress') { const a = dressAsk(n); if (a && !ctx.blocked()) void ctx.dress(n, a.l.id, a.only ? {only: a.only, name: a.l.name} : {name: a.l.name}); return true; }   // 2026-12-22 Dress this character
        if (action === 'chMix') { if (!ctx.blocked()) mix(n); return true; }   // 2026-12-23 the face of one person, the body of another
        if (action === 'chNpcOff') { if (!ctx.blocked() && P[n] === 'npc') set(n, null); return true; }   // 2.1.3
        if (action === 'chLoose' && f) { f.loose = el.getAttribute ? el.getAttribute('aria-expanded') !== 'true' : !f.loose; f.ln = STEP; ctx.redraw(); return true; }
        if (action === 'chLooseMore' && f) { f.ln = (f.ln || STEP) + STEP * 2; ctx.redraw(); return true; }
        if (action === 'chFolkOpen') { const f = find[n]; f.folk = el.getAttribute ? el.getAttribute('aria-expanded') !== 'true' : !f.folk; ctx.redraw(); return true; }   // 2026-12-23 the street people of the lists
        if (action === 'chFolk') {
          const y = folkOf(n).find(z => z.id === el.dataset.look);
          if (y && !ctx.blocked() && ctx.row(n)?.crowd !== y.id) this.npc(n, folkOn(n) === y.id ? null : {...y.npc, name: y.name, outfit: [], dressed: false, crowd: y.id});
          return true;
        }
        if (action === 'chOther' && f) {                                                // 2026-12-23 a code of the other character: go there
          const o = 1 - n, g = find[o], ids = Array.isArray(f.code?.other) ? f.code.other : [];
          if (!ids.length || !g) return true;
          side = o;
          Object.assign(g, {q: f.q, n: STEP, ln: STEP, kind: 'fAll', folk: undefined, loose: undefined, code: {q: f.q, ids, many: ids.length > 1}});
          const l = ids.length === 1 ? lookOf(o, ids[0]) : null, r = ctx.row(o);
          if (l && r && !r.problem && !ctx.blocked() && P[o] !== l.id && (!idle(o, l) || P[o])) set(o, idle(o, l) ? null : l.id); else ctx.redraw();
          const go = () => { const to = typeof document === 'object' ? document.getElementById(l ? `ch-${o}-${l.id}` : `ch-q-${o}`) : null; to?.focus?.({preventScroll: true}); to?.scrollIntoView?.({block: 'center'}); };
          go(); if (typeof window === 'object' && window.requestAnimationFrame) window.requestAnimationFrame(go);   // (once more after the page's own redraw)
          return true;
        }
        if (action !== 'chPick') return false;
        if (!ctx.blocked()) toggle(n, el.dataset.look);
        return true;
      },
      input(el) {                                                                    // the search
        const c = /^ch-bcode-([01])$/.exec(el?.id || '')?.[1];                       // 1.2.6: the body code's box
        if (c !== undefined) { B[c].code = String(el.value).slice(0, 8 + 64 * 9); B[c].bad = false; return true; }
        if (el?.dataset?.chSl !== undefined) {                                       // a slider moving: its value only, the page stays
          const k = Number(el.dataset.chSl), s = table().find(y => y.id === el.dataset.layer);
          if (s && slide(k, s.id, Number(el.value))) { const o = typeof document === 'object' ? document.getElementById(`ch-slv-${k}-${s.id}`) : null; if (o) o.textContent = valueOf(s, after(k, s.id)); }
          return true;
        }
        const n = /^ch-q-([01])$/.exec(el?.id || '')?.[1];
        if (n === undefined) return false;
        const f = find[n], q = String(el.value).slice(0, Q_MAX);
        side = Number(n);                                                            // (the one search of the page types here for the other character too)
        f.q = q; f.n = f.ln = STEP; f.folk = f.loose = undefined;
        if (CODE.test(q) && ctx.request) {                                           // 2026-12-22: a code: the engine says whose it is
          f.code = {q, wait: true};
          Promise.resolve(ctx.request('npc_card', {find: q.trim(), who: n === '1' ? 'jason' : 'lucia'})).then(r => {
            if (f.q !== q) return;                                                   // (typed on meanwhile)
            const got = r?.found, list = Array.isArray(got?.list) ? got.list : [];
            const ids = [...new Set(list.filter(y => y && y.look && y.who === (n === '1' ? 'jason' : 'lucia')).map(y => y.look))];
            const other = [...new Set(list.filter(y => y && y.look && y.who === (n === '1' ? 'lucia' : 'jason')).map(y => y.look))].filter(id => lookOf(1 - n, id));   // (2026-12-23: a code of the other character)
            f.code = {q, ids, other, many: !!got?.code && ids.length > 1};
            ctx.redraw();
          }, () => { if (f.q === q) { f.code = {q, ids: [], many: false}; ctx.redraw(); } });
        } else f.code = null;
        ctx.redraw();
        return true;
      },
      toggled(el) {                                                                  // the switch "With their clothes"
        if (el?.dataset?.chSl !== undefined) {                                       // 1.2.6: a slider let go: the pick counts
          const k = Number(el.dataset.chSl);
          if (B[k]) { slide(k, el.dataset.layer, Number(el.value)); ctx.changed(); }
          return true;
        }
        const at = el?.dataset?.chClothes ?? el?.dataset?.chTry ?? el?.dataset?.chBare, n = Number(at);        // ... "Also clothes nobody has tried", the own body
        if (at === undefined || !(n in dress)) return false;
        if (!ctx.blocked()) {
          const bare = el.dataset.chBare !== undefined, c = chose[n];
          if (bare && !c.bare) { c.bare = true; bodies[n] = true; }                   // (what the page showed until now: the app's)
          if (!bare && !c.clothes) { c.clothes = true; dress[n] = true; tries[n] = true; }
          (bare ? bodies : el.dataset.chClothes === undefined ? tries : dress)[n] = el.checked === true;
          if (!bare && el.dataset.chClothes !== undefined && el.checked === true && lookOf(n, P[n])?.try) tries[n] = true;   // the picked look's own
        }
        const l = lookOf(n, P[n]);
        if (l && idle(n, l)) set(n, null);                                            // the pick would change nothing any more
        else {
          const cl = el.dataset.chClothes !== undefined;
          if (l && !ctx.blocked() && (cl || (l.ownBody ? el.dataset.chBare !== undefined : l.try))) { if (cl && el.checked === true) redo[n] = l.id; follow(n, dressed(n, l)); }   // (the tick goes with it)
          ctx.changed();
        }
        return true;
      }
    };
  };
  window.CharactersTab.COPY = COPY;                                                // for ui/selftest.cjs
  // 2026-12-22: the steps after a swap as plain text, for the Upload step and the Look builder: {title, steps: [3 lines], done: the
  // line for when the new look shows}. lang: one of COPY's; who: 'Lucia' or 'Jason'; name: the look's name
  window.CharactersTab.twice = (lang, who, name) => {
    const T = COPY[lang] || COPY.en, say = k => String(T[k] ?? COPY.en[k]).replace(/\{(\w+)\}/g, (m, v) => v === 'who' ? String(who ?? '') : v === 'name' ? String(name ?? '') : m);
    return {title: say('twTitle'), steps: ['tw1', 'st1', 'st2'].map(say), done: say('st3')};
  };
})();
