'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-24 Custom Build, the NPC Editor (Trial): THE PLACES ON THE LEFT AND THE SHELF OF CARDS. The big list of parts (window.NpcData.parts:
// 126 places, 6,106 cards) joined with the Look builder's own slots (ui/look-builder.js), so nothing of ours is lost:
//   merge(A, h, n, slots) -> the slots in the new order (his ten groups, ours in between) | null (no big list: today's page, unchanged)
//     A card whose code (or its 's' ref) is one of our tiles becomes that tile and gives the tile its place; our tiles without a card go where
//     most tiles of their old slot went; an old slot with no match stays as it is. An old key (w:tops:, w:under:bras ...) opens its new place.
//   cards(A, h, n, slot, own) -> the cards of a place: ours (own(slot)) with the exact photo, then his that go on (best first), then the ones
//     "Not checked yet" (u: shown in a closed group at the end of the shelf, kept in the draft as look.raw, never written)
//   rail(A, h, n, all) -> html of the places, in groups with headings: a small picture, the name, the number, a blue dot when something is on
//   press(h, n, card, k) -> Promise({ok, why}): puts a card on, the one way of BUILD-DESIGN section 4 (take / any_piece / look.raw)
//   placeName(h, key), placeIcon(key), cardOf(h, id), chips(A, h, n, s), foot(A, h, n, s, list), key(ev, h), action(name, el, h), input(el, h), after(root, h)
// Nothing here writes a save: everything goes on through LookBuilder.api.take (ui/look-builder.js) and the engine's own checks.
(() => {
  const HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90', HOW = 'gfpscu', STEP = 90, MOST_RAW = 40;
  const GROUPS = ['head', 'masks', 'monsters', 'tops', 'bottoms', 'gear', 'hands', 'skin', 'damage', 'animals', 'bodyhair', 'npc'];
  const EN_GROUP = {head:'Head', masks:'Masks & headgear', monsters:'Bodies & monsters', tops:'Tops', bottoms:'Bottoms & feet', gear:'Armour & gear', hands:'Hands & jewellery',
    skin:'Skin & tattoos', damage:'Battle damage', animals:'Animal parts', bodyhair:'Body hair', npc:'Other characters’ clothes'};
  const KEEP = 'axo.npcPlaces.folds.v2';                  // (2026-12-24, the owner: every group is closed at the start, one opens at a time)
  // his places that are one of our own slots: that slot keeps its key and its cards, his cards join it
  const OURS = {'x:faces-heads':'faces', 'x:eyes':'eyes', 'x:hair':'hair', 'x:beards':'beard', 'x:brows':'brows', 'x:lashes':'lashes', 'x:teeth':'cos:teeth', 'x:nails':'cos:nails', 'x:toe-nails':'cos:toenails', 'x:piercings':'cos:piercings'};
  const OURS_BACK = Object.fromEntries(Object.entries(OURS).map(([a, b])=>[b, a]));
  // our slots that are no clothes: their group, and the place they stand after (or before: -)
  const NEAR = {face:['head', '-x:faces-heads'], haircolour:['head', 'x:hair'], 'cos:makeup':['head', 'x:lashes'], lpmakeup:['head', 'x:lashes'], monster:['monsters', ''], animals:['monsters', ''], nails:['hands', 'x:nails']};
  const SEC_CAT = {hats:'masks', masks:'masks', glasses:'masks', tops:'tops', jackets:'tops', full:'tops', under:'tops', bottoms:'bottoms', shoes:'bottoms', jewellery:'hands', gloves:'hands', gear:'gear'};
  const GROUP_CAT = {head:'', masks:'hats', monsters:'', tops:'tops', bottoms:'bottoms', gear:'gear', hands:'jewellery', damage:'', animals:'', bodyhair:''};
  const VIEW = {head:'face', masks:'face', monsters:'full', tops:'top', bottoms:'legs', gear:'full', hands:'top', skin:'top', damage:'full', animals:'full', bodyhair:'full', npc:'full'};
  const FEET = /^(boots|shoes|socks|anklets|toe-nails)$/;
  // a place's little picture when no photo of it is here (the names of ui/look-wear.js's and the app's icons)
  const ICON = [[/hair|wigs|stubble|chops|moustache/, 'hair'], [/beard/, 'beard'], [/brow-p|lip-p|nose|ear-bar|piercing|earring/, 'earring'], [/brows|lashes/, 'brow'], [/eyes/, 'eye'], [/teeth|grills|tongue/, 'tooth'],
    [/faces|heads|whole|bodies|torsos|special|costumes|demon|shoulder/, 'user'], [/mask|balaclava|helmet|horns|antler/, 'mask'], [/hats|caps|bandana|camera/, 'cap'], [/shades|glasses|goggles|eye-covers/, 'glasses'],
    [/headphones/, 'headphones'], [/jackets|coats|vests/, 'jacket'], [/dresses|full-outfits|swimsuits|bodysuits|aprons|corsets|lingerie|outfits/, 'onepiece'], [/bras|underwear/, 'briefs'],
    [/shirts|tops|hoodies|sweat/, 'shirt'], [/pants|shorts|skirts|leggings|leg-/, 'trousers'], [/boots|shoes|socks|anklets|toe/, 'shoe'], [/armour|holsters|belt|buckles|tanks|straps|suspenders|badges|tags|patches|pins|rope|lights|slings|bandages|towels/, 'shield'],
    [/gloves|nails/, 'glove'], [/watches/, 'watch'], [/bracelets|bangles/, 'clock'], [/rings/, 'ring'], [/necklaces|ties|chains/, 'gem'], [/damage/, 'alert'], [/feather|tail|gill|jelly|collar|neck-items|extras|animal/, 'paw']];
  // 2026-12-24 (the owner: "the rings more the arm with the ring, the necklace more to the neck, the bracelet to the arm, the gloves to the hands"): a place's little
  // picture shows the place itself: a render of a model, zoomed to where it is worn (model, left, top, size in a picture of 256). For Female and Male; a
  // place without one has its drawn icon. (Only renders of the models: a photo that needs its maker's name under it is on the cards, not here)
  const PICS = [{
      'faces':'piercingshoop_fr1_007_ear_c_ws00_full 84 42 92', 'eyes':'piercingshoop_fr1_007_ear_c_ws00_full 104 80 44', 'hair':'piercingshoop_fr1_007_ear_c_ws00_full 92 34 84',
      'brows':'piercingshoop_fr1_007_ear_c_ws00_full 100 72 46', 'cos:makeup':'piercingshoop_fr1_007_ear_c_ws00_full 104 104 44', 'masks':'masksdust_fr1_000_fc_un_full 82 40 100',
      'helmets':'helmetmotor_fr1_004_large_ws00_full 74 30 120', 'special-helmets':'schelmetgeneric_fr1_000_regular_ws00_full 0 0 256', 'horns':'schornsdemon_fr1_001_regular_ws00_full 36 0 204',
      'balaclavas-wraps':'wrapbandana_fr1_000_regular_ws00_full 80 40 110', 'hats':'hatcowboy_fr1_000_regular_ws00_full 52 22 150', 'bandanas':'bandanaheadband_fr1_000_small_ws01_full 78 36 112',
      'shades':'shadesround_fr1_001_regular_ws00_full 86 48 86', 'glasses':'specsbutterfly_fr1_001_small_ws00_full 86 48 86', 'goggles':'gogglessports_fr1_000_regular_ws00_full 80 42 92',
      'headphones':'headphonesover_fr1_004_large_ws00_full 78 34 110', 'hair-pieces':'hairaccsband_fr1_000_large_ws00_full 66 24 128', 'head-camera':'camerahelmet_fr1_000_regular_ws00_full 66 0 150',
      'caps-lamps':'fittedshowercap_fr1_000_full 70 20 126', 'eye-covers':'eyecapsgeneric_fr1_000_regular_ws00_full 100 72 56', 'shoulder-pieces':'scupperaccsdemon_fr1_002_regular_ws00_full 66 6 132',
      'demon-garments':'scuppergarmentdemon_fr1_000_regular_ws00_full 76 92 136', 'demon-waist-tails':'scloweraccsdemon_mr1_000_regular_ws00_full 0 0 240',
      'shirts':'shirtdress_mb1_004_regular_c_cc_tu_long_full 0 0 256', 't-shirts':'tshirtscoop_fr1_000_slim_cc_tu_short_full 66 62 124', 'tank-tops':'tanktopsports_mb1_000_slim_un_full 0 0 256',
      'hoodies':'hoodiezip_fr1_004_loose_o_hu_long_full 64 20 136', 'sweatshirts':'sweatshirtvneck_fr1_000_regular_cc_un_long_full 62 54 140', 'jackets':'jacketbomber_fr1_000_regular_c_hl_long_full 62 54 142',
      'coats':'coattrench_fb1_000_regular_c_hl_full 0 0 256', 'vests':'vestnolapel_mb1_007_regular_c_full 0 0 256', 'tactical-vests':'gilethivis_fr1_000_regular_c_full 66 60 132',
      'base-tops':'basetopstights_fr1_000_compression_cc_un_long_full 62 60 136', 'full-outfits':'fullbodyoveralls_mo1_000_regular_ws00_full 0 0 256', 'dresses':'dressblouson_fr1_004_slim_mid_full 60 44 146',
      'corsets':'bodicecorset_fr1_000_large_ws00_full 72 66 112', 'bras':'brabalcony_fb1_004_regular_ws00_full 0 0 256', 'swimsuits':'swimsuithalter_fr1_001_compression_ws00_full 72 54 130',
      'bodysuits':'bodysuitsport_fr1_000_regular_ws00_full 50 0 176', 'aprons':'apronbib_fr1_000_regular_knee_ws00_full 52 40 184', 'pants':'pantsjeans_fr1_028_slim_mw_mid_full 46 36 190',
      'shorts':'shortsboard_fr1_007_regular_hw_mid_full 72 70 116', 'skirts':'skirtpencil_fr1_002_slim_hw_long_full 60 56 150', 'underwear-swim':'undiesswimming_fo1_022_slim_hw_full 0 0 256',
      'leggings':'pantsleggings_fb1_007_compression_hw_long_full 0 0 256', 'boots':'bootslogger_fr1_000_mid_fh_full 126 128 124', 'shoes':'shoescourts_fr1_009_low_hh_full 126 130 122',
      'socks':'sockssports_fr1_000_mid_ws00_full 120 110 130', 'anklets':'ankletsweights_fr1_000_regular_ws00_full 148 76 104', 'body-armour':'armortorsolaw_fb1_000_light_ws00_full 0 0 256',
      'leg-armour':'armorlegswat_fr1_000_regular_ws01_full 64 70 140', 'arm-armour':'armorarmswat_fr1_000_regular_ws02_full 40 60 176', 'armour-loadout':'armorloadoutswat_fr1_001_regular_ws00_full 66 66 122',
      'belt-gear':'beltattachmentfannypack_fr1_004_regular_ws01_full 78 84 100', 'buckles':'beltbucklesplate_fr1_002_regular_mw_full 86 90 76', 'leg-holsters':'holsterslegtactical_fr1_000_slim_ws00_full 60 84 96',
      'shoulder-holsters':'holstersshoulderpolice_fr1_000_regular_ws01_full 80 72 102', 'waist-holsters':'holsterswaistpolice_fr1_000_regular_ws02_full 68 86 88',
      'backpack-tanks':'backpacktank_fr1_000_regular_ws00_full 86 30 124', 'bag-straps':'bagstrapbackpack_fr1_000_regular_ws00_full 80 70 104', 'suspenders':'suspendersclip_fr1_001_large_ws00_full 72 66 116',
      'badges':'badgepoliceofficer_fr1_001_shirt_ws02_full 86 96 74', 'name-tags':'tagname_fr1_001_tshirt_ws00_full 60 40 150', 'lights':'lightssports_fr1_000_regular_ws02_full 94 38 110',
      'towels':'towelshower_fr1_000_medium_ws00_full 52 34 164', 'bandages':'medicaldressing_fr1_004_regular_ws01_full 92 56 84', 'gloves':'gloveswrap_fr1_000_regular_long_full 140 92 116',
      'watches':'watchsmart_fr1_000_regular_ws00_full 0 0 256', 'bracelets':'braceletwoven_fr1_007_regular_ws00_full 2 72 98', 'bangles':'braceletdiamond_fr1_001_regular_ws00_full 168 88 88',
      'rings':'ringssignet_fr1_009_regular_ws00_full 186 92 68', 'necklaces':'necklaceriviere_fr1_000_large_ws04_full 86 78 98', 'ties-neckwear':'neckweartie_fr1_000_regular_t_un_long_full 80 72 110',
      'body-chains':'bodychainsjeweled_fr1_000_full_ws00_full 72 72 112', 'piercings':'piercingsdrop_fr1_004_ear_c_ws00_full 116 78 66', 'earring-studs':'piercinginvearlobesmulti_fr1_000_regular_base_full 118 72 66',
      'lip-piercings':'piercinginvliphoop_fr1_001_regular_base_full 98 96 54', 'nails':'fingernailsbeauty_fr1_001_long_ws00_full 194 98 60', 'toe-nails':'shoesflipflops_fr1_002_slider_fh_full 126 140 112',
      'tt:head':'necklacechain_fr1_012_regular_ws02_full 84 48 104', 'tt:torso':'bodychainsjeweled_fr1_000_full_ws00_full 72 72 112', 'tt:larm':'ringssignet_fr1_001_regular_ws00_full 140 0 116',
      'tt:rarm':'ringsassort_fr1_002_regular_ws00_full 0 20 150', 'tt:lleg':'ankletschain_fr1_000_small_ws00_full 140 0 110', 'tt:rleg':'ankletschain_fr1_000_small_ws00_full 4 0 110',
      'tt:legs':'shoesflipflops_fr1_002_slider_fh_full 20 0 220'
    }, {
      'faces':'piercingshoop_mr1_017_ear_l_ws01_full 80 38 96', 'eyes':'piercingshoop_mr1_017_ear_l_ws01_full 98 76 48', 'hair':'piercingshoop_mr1_017_ear_l_ws01_full 86 38 80',
      'brows':'piercingshoop_mr1_017_ear_l_ws01_full 84 62 58', 'moustaches':'piercingshoop_mr1_017_ear_l_ws01_full 92 90 50', 'chops':'piercingshoop_mr1_017_ear_l_ws01_full 106 74 52', 'stubble':'piercingshoop_mr1_017_ear_l_ws01_full 84 84 70', 'beard':'piercingshoop_mr1_017_ear_l_ws01_full 86 86 66', 'masks':'masksnovelty_mr1_048_fc_un_full 60 4 140',
      'helmets':'helmettactical_mr1_002_large_ws00_full 66 24 130', 'special-helmets':'schelmetdemon_mr1_000_regular_ws00_full 70 24 130', 'horns':'schornsdemon_mr1_000_regular_ws00_full 20 0 212',
      'balaclavas-wraps':'wrapbalaclava_mr1_002_large_ws00_full 78 40 104', 'hats':'hatfedora_mr1_005_regular_ws00_full 56 26 130', 'bandanas':'bandanaheadband_mr1_000_small_ws01_full 76 40 106',
      'shades':'shadesaviators_mr1_004_regular_ws00_full 80 44 92', 'glasses':'specssafety_mr1_002_regular_ws00_full 80 44 92', 'goggles':'gogglessports_mr1_000_regular_ws00_full 78 42 98',
      'headphones':'headphonesover_mr1_004_large_ws00_full 72 34 116', 'caps-lamps':'lightssports_mr1_000_regular_ws02_full 92 42 112', 'eye-covers':'eyecapsgeneric_mr1_000_regular_ws00_full 96 72 56',
      'costumes-tails':'costumetail_mr1_000_compression_ws00_full 24 56 200', 'demon-waist-tails':'scloweraccsdemon_mr1_000_regular_ws00_full 0 0 240',
      'shoulder-pieces':'scupperaccsdemon_mr1_001_regular_ws00_full 34 14 184', 'special':'sc_boss_demon_scmouth_mr1_000_full 76 60 116', 'shirts':'shirttactical_mr1_000_regular_o_oc_un_mid_full 60 48 136',
      't-shirts':'tshirtpolo_mr1_009_disheveled_oc_un_short_full 60 48 138', 'tank-tops':'tanktopsports_mr1_001_regular_tu_full 64 54 130', 'hoodies':'hoodiezip_mr1_002_regular_h_hu_long_full 60 34 142',
      'sweatshirts':'sweatshirtzipneck_mr1_000_regular_cc_un_long_full 58 50 142', 'jackets':'jackettrack_mr1_008_regular_o_hl_long_full 50 46 150', 'coats':'coatmedical_mr1_000_regular_o_hl_full 50 34 190',
      'vests':'vestnolapel_mb1_007_regular_c_full 0 0 256', 'tactical-vests':'giletbiker_mr1_001_regular_o_full 62 58 138', 'base-tops':'basetopssports_mr1_001_compression_cc_un_roll_full 58 50 142',
      'full-outfits':'fullbodyboilersuit_mr1_000_regular_ws00_full 40 0 196', 'dresses':'dresshospital_mr1_000_loose_mid_full 50 30 190', 'bras':'brabalcony_fb1_004_regular_ws00_full 0 0 256',
      'swimsuits':'swimsuitsport_mr1_001_compression_ws00_full 50 18 186', 'aprons':'apronbib_mr1_000_regular_knee_ws00_full 50 14 196', 'pants':'pantsjeans_mr1_001_slim_lw_long_full 40 66 180',
      'shorts':'shortsjeans_mr1_002_disheveled_mw_mid_full 70 102 108', 'skirts':'cs_mister_mangrove_skirtcustom_mr1_000_regular_mw_mid_full 68 98 112',
      'underwear-swim':'undiesjammers_mb1_000_compression_lw_full 0 0 256', 'leggings':'pantsleggings_fb1_007_compression_hw_long_full 0 0 256', 'boots':'bootshiking_mr1_000_slider_fh_full 124 132 122',
      'shoes':'shoescanvas_mr1_003_low_fh_full 122 134 120', 'socks':'sockssports_mr1_000_mid_ws00_full 120 120 126', 'anklets':'ankletscuff_mr1_000_large_ws00_full 136 80 120',
      'body-armour':'armortorsolaw_fb1_000_light_ws00_full 0 0 256', 'leg-armour':'armorlegswat_mr1_000_regular_ws01_full 54 56 156', 'arm-armour':'armorarmswat_mr1_000_regular_ws00_full 138 72 116',
      'armour-loadout':'armorloadoutswat_mr1_001_regular_ws00_full 70 78 120', 'belt-gear':'beltattachmentmilitary_mr1_000_regular_ws00_full 74 92 102', 'buckles':'beltbucklesplate_mr1_000_regular_mw_full 86 94 68',
      'leg-holsters':'holsterslegtactical_mr1_000_slim_ws00_full 66 110 96', 'shoulder-holsters':'holstersshoulderpolice_mr1_000_regular_ws01_full 84 70 112',
      'waist-holsters':'holsterswaistpolice_mr1_000_regular_ws02_full 70 94 88', 'backpack-tanks':'backpacktank_mr1_001_regular_ws00_full 68 54 134', 'bag-straps':'bagstrapbackpack_mr1_000_regular_ws00_full 78 64 112',
      'suspenders':'suspendersclip_mr1_001_large_ws00_full 74 70 116', 'badges':'badgepoliceofficer_mr1_001_shirt_ws02_full 86 102 70', 'name-tags':'tagname_mr1_005_jacket_ws01_full 70 90 110',
      'patches':'patchswatgeneric_mr1_000_armor_ws01_full 82 90 88', 'pins':'pinsmilitary_mr1_000_shirt_ws00_full 110 82 76', 'rope-cases':'specialcasegeneric_mr1_000_regular_ws00_full 62 70 112',
      'lights':'lightssports_mr1_000_regular_ws02_full 92 44 112', 'towels':'towelneck_mr1_000_small_ws00_full 70 56 126', 'bandages':'medicaldressing_mr1_000_regular_ws01_full 82 54 88',
      'slings':'slingsmedical_mr1_000_regular_l_full 132 90 122', 'gloves':'glovessports_mr1_001_short_full 192 96 64', 'watches':'watchmedici_mr1_000_regular_ws00_full 0 0 256',
      'bracelets':'braceletbangle_mr1_006_large_ws00_full 4 76 102', 'bangles':'braceletbangle_mr1_002_large_ws00_full 164 82 92', 'rings':'ringssignet_mr1_005_large_ws00_full 172 90 78',
      'necklaces':'necklacebead_mr1_001_regular_ws00_full 82 76 96', 'ties-neckwear':'neckweartie_mr1_001_regular_t_un_long_full 72 60 120', 'piercings':'piercingsmulti_mr1_014_combo_c_ws00_full 118 66 64',
      'earring-studs':'piercinginvearlobeshoop_mr1_003_regular_base_full 118 66 64', 'ear-bars':'piercinginvupearrtbar_mr1_000_regular_base_full 122 56 66',
      'nose-studs':'piercinginvnosestud_mr1_000_regular_base_full 94 78 56', 'nails':'fingernailsnatural_mr1_000_short_ws00_full 200 96 56', 'tt:head':'necklacependant_mr1_046_regular_ws02_full 80 44 112',
      'tt:torso':'gloveswrap_mr1_000_regular_long_full 30 10 120', 'tt:larm':'ringssignet_mr1_002_regular_ws00_full 140 0 116', 'tt:rarm':'ringssignet_mr1_004_regular_ws00_full 0 16 170',
      'tt:lleg':'bootshiking_mr1_000_slider_fh_full 130 30 110', 'tt:rleg':'bootshiking_mr1_000_slider_fh_full 10 30 110', 'tt:legs':'bootshiking_mr1_000_slider_fh_full 20 20 220'
    }];
  // the picture of a group: one of its places, or an icon
  const GROUP_PIC = {head:'faces', masks:'hats', monsters:'shoulder-pieces', tops:'jackets', bottoms:'pants', gear:'body-armour', hands:'bracelets', skin:'ink', damage:'alert', animals:'paw', bodyhair:'x:chest-hair', npc:'user'};
  // drawn icons for the places of the animals (the app's own icons have one paw for all of them)
  const DRAWN = {antler:'<path d="M9 21c1.5-5 .5-7.5-1.5-10M7.5 11C4.5 10 3 7.5 3 4M7.5 11C8.5 9 8.5 6.5 7.5 4M15 21c-1.5-5-.5-7.5 1.5-10M16.5 11c3-1 4.5-3.5 4.5-7M16.5 11c-1-2-1-4.5 0-7M9 21h6"/>',
    horn:'<path d="M4 4c0 9 4 15 11 16 3 0 5-2 5-5-7 0-13-4-16-11zM8 10.5l3.5-1.5M11.5 14l3-3"/>', feather:'<path d="M20 4C11 4 6 9 6 17c8 0 14-5 14-13zM4 21l9-10M9.5 14.5H14M12.5 11.5H17"/>',
    tail:'<path d="M3 19c7 1 5-9 10-9 4 0 3 5 6 4 2.5-1 2-6-1.5-9"/>', wing:'<path d="M3 6c7 0 13 1 18 4-3 1-5 1-7 1 1 1.5 2.5 2 4 2-2 2-5 2-7 1 0 1.5 1 2.5 2 3-4 1-9-1-10-11z"/>', tongue:'<path d="M3 8c5 3 13 3 18 0M8 9.7V16a4 4 0 0 0 8 0V9.7M12 11v5"/>',
    fish:'<path d="M3 12c4-6 10-6 14-1l4-3v8l-4-3c-4 5-10 5-14-1zM7.5 11h.01M10.5 9c1.3 2 1.3 4 0 6"/>', jelly:'<path d="M5 11a7 7 0 0 1 14 0zM8 11c0 3-1.5 4-.5 8.5M12 11v9.5M16 11c0 3 1.5 4 .5 8.5"/>',
    collar:'<path d="M3 8c4 4 14 4 18 0v3.5c-4 4-14 4-18 0zM12 14.5v2"/><circle cx="12" cy="18.7" r="2.2"/>', chest:'<path d="M5 4c0 5-1 7-1 9 0 4 3 7 8 7s8-3 8-7c0-2-1-4-1-9M12 8v5M9 10.5l3 2.5 3-2.5M9 14l3 2.5 3-2.5"/>'};
  const DRAWN_OF = [[/antler/, 'antler'], [/horn/, 'horn'], [/wing/, 'wing'], [/feather/, 'feather'], [/bird-tail|tails?$/, 'tail'], [/tongue/, 'tongue'], [/gill/, 'fish'], [/jelly/, 'jelly'], [/collar|neck-items/, 'collar'], [/chest-hair|body-hair/, 'chest']];
  const S = {plan:[null, null], other:false, nonpc:false, stack:false, more:{}, open:null, said:null};
  const api = () => window.LookBuilder?.api || null;
  const data = () => window.NpcData || null;
  const lang = h => { const l = h?.lang?.(); return typeof l === 'string' && l ? l : 'en'; };
  const t = (h, k, o) => { const W = window.NpcPlacesWords, s = W?.[lang(h)]?.[k] ?? W?.en?.[k] ?? k; return String(s).replace(/\{(\w+)\}/g, (m, x)=>o && x in o ? String(o[x]) : m); };
  const shared = (h, k, en) => { const s = h?.t?.(k); return s && s !== k ? s : en; };   // the words all files share (ui/npc-editor.locales.js)
  const folds = () => S.open || (S.open = (()=>{ try { const v = JSON.parse(window.sessionStorage?.getItem(KEEP) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } })());
  const keepFolds = () => { try { window.sessionStorage?.setItem(KEEP, JSON.stringify(S.open || {})); } catch { /* private mode: for this visit only */ } };
  const slug = key => String(key || '').replace(/^x:/, '');

  // ---- names and pictures of the places (all 126, the ten groups) ------------------------------------------------------------------
  function placeName(h, key) {
    const k = OURS_BACK[key] || key, s = slug(k), W = window.NpcPlacesWords;
    const own = W?.[lang(h)]?.['p_' + s.replace(/-/g, '_')] ?? W?.en?.['p_' + s.replace(/-/g, '_')];
    if (own) return own;
    const P = h ? data()?.parts?.(h) : null, p = P?.places.find(x=>x.key === k);
    if (p) return p.label;
    const A = api(), sl = h && A ? A.slots(h, A.S.n).find(x=>x.key === key) : null;
    return sl?.label || s;
  }
  const groupName = (h, g) => { const s = t(h, 'g_' + g); return s !== 'g_' + g ? s : EN_GROUP[g] || g; };
  function placeIcon(key) {
    const k = slug(OURS_BACK[key] || key);
    for (const [re, ic] of ICON) if (re.test(k)) return ic;
    return 'hanger';
  }
  // the picture of a row or of a group: a zoomed render, a drawn icon, or the app's icon
  function place(h, A, n, key, icon) {
    const p = PICS[n]?.[key] || PICS[n]?.[slug(OURS_BACK[key] || key)], [m, x, y, s] = p ? p.split(' ') : [], ph = m ? data()?.photo?.('', m) : null;
    if (ph) return {ph:true, html:`<svg viewBox="${x} ${y} ${s} ${s}" aria-hidden="true"><image href="${h.esc(ph.href)}" width="256" height="256"/></svg>`};
    const d = DRAWN_OF.find(([re])=>re.test(slug(key)))?.[1];
    return {ph:false, html:d ? `<svg class="ico nlp-own" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${DRAWN[d]}</svg>` : A.ico(h, icon)};
  }
  // one group open at a time (the column stays short)
  function only(sec, on = true) { const F = folds(); for (const k of Object.keys(F)) if (k.startsWith('g:')) delete F[k]; if (on && sec) F['g:' + sec] = true; keepFolds(); }
  const cardOf = (h, id) => data()?.parts?.(h)?.byCode?.get(String(id || '').toLowerCase().replace(/^0x/, '')) || null;
  const byI = (h, i) => { const P = data()?.parts?.(h); if (!P) return null; const c = P.cards[i]; return c && c.i === Number(i) ? c : P.cards.find(x=>x.i === Number(i)) || null; };

  // ---- the plan: which card is which of our tiles, the places' cards (kept while the lists are the same) ----------------------------------
  function plan(A, h, n) {
    const D = data(), P = D?.parts?.(h); if (!P) return null;
    const X = A.C(h, n) || null, adult = !!D.adult?.(), old = S.plan[n];
    if (old && old.P === P && old.X === X && old.adult === adult) return old;
    const fit = P.cards.filter(c=>D.fits(c, n, true)), tileCard = new Map(), votes = new Map(), extra = new Map(), pics = new Map();
    const tileOfId = id => X?.map?.get(id)?.t || null;
    for (const c of fit) {
      let tl = null;
      for (const x of c.codes) { tl = tileOfId(x.id) || (x.how === 's' && x.ref ? tileOfId(x.ref) : null); if (tl) break; }
      if (tl) {
        if (!tileCard.has(tl)) tileCard.set(tl, c);
        const v = votes.get(tl) || new Map(); v.set(c.place, (v.get(c.place) || 0) + 1); votes.set(tl, v);
      } else {
        if (!extra.has(c.place)) extra.set(c.place, {go:[], u:[]});
        const E = extra.get(c.place); (c.best === 'u' ? E.u : E.go).push(c);
      }
    }
    const tilePlace = new Map(), top = v => [...v.entries()].sort((a, b)=>b[1] - a[1] || a[0] - b[0])[0][0];
    for (const [tl, v] of votes) tilePlace.set(tl, top(v));
    // our tiles of no card: the place of his cards of the same shape (the model's style: tshirtcrewneck_fr1_033), else of the same kind (tshirtcrewneck)
    const styles = new Map(), kinds = new Map(), vote = (m, k, p) => { if (!k) return; const v = m.get(k) || new Map(); v.set(p, (v.get(p) || 0) + 1); m.set(k, v); };
    for (const c of fit) { const m = String(c.model || '').toLowerCase().split('_'); if (m.length < 3) continue; vote(styles, m.slice(0, 3).join('_'), c.place); vote(kinds, m[0], c.place); }
    for (const tl of X?.order || []) {
      if (tilePlace.has(tl)) continue;
      const m = String(String(tl.k || '').split(':')[1] || tl.pic || '').toLowerCase().split('_'), v = styles.get(m.slice(0, 3).join('_')) || kinds.get(m[0]);
      if (v) tilePlace.set(tl, top(v));
    }
    const rank = c => HOW.indexOf(c.best);
    for (const E of extra.values()) E.go.sort((a, b)=>rank(a) - rank(b) || (a.flags & 2) - (b.flags & 2));
    const M = S.plan[n] = {P, X, adult, n, fit, tileCard, tilePlace, extra, pics, picsDone:false, alias:new Map()};
    picsAgain(h, M);
    return M;
  }
  // the rail's little pictures: the first card of a place that has a photo (the pictures are read after the lists: looked for again once)
  function picsAgain(h, M) {
    const D = data(); if (M.picsDone || !D?.pics?.(h) || !D.photo) return;
    M.picsDone = true;
    // (the picture of the model alone first: a small square shows the piece, a photo of the whole figure would show a person)
    for (const c of M.fit) { if (M.pics.has(c.place) || c.flags & 1) continue; const ph = D.photo('', c.model); if (ph) M.pics.set(c.place, ph); }
    for (const c of M.fit) { if (M.pics.has(c.place) || c.flags & 1) continue; for (const x of c.codes.slice(0, 6)) { const ph = D.photo(x.id, c.model); if (ph) { M.pics.set(c.place, ph); break; } } }
  }

  // ---- merge: the slots in the new order ---------------------------------------------------------------------------------------------
  function merge(A, h, n, L) {
    if (!Array.isArray(L)) return null;
    const M = plan(A, h, n); if (!M) return null;
    picsAgain(h, M);
    const places = M.P.places, at = new Map(places.map((p, i)=>[p.key, i])), inPlace = new Map(), alias = new Map(), outs = [], keep = new Set(L.map(s=>s.key));
    const add = (p, tl) => { if (!inPlace.has(p)) inPlace.set(p, {tiles:[], no:[], cat:new Map()}); inPlace.get(p).tiles.push(tl); };
    for (const s of L) {
      if (s.kind !== 'wear' || String(s.key).startsWith('n:') || !Array.isArray(s.tiles)) continue;
      const count = new Map(), rest = [];
      for (const tl of s.tiles) { const p = M.tilePlace.get(tl); if (p === undefined) { rest.push(tl); continue; } add(p, tl); count.set(p, (count.get(p) || 0) + 1); const I = inPlace.get(p); I.cat.set(s.cat, (I.cat.get(s.cat) || 0) + 1); }
      const most = [...count.entries()].sort((a, b)=>b[1] - a[1] || a[0] - b[0])[0]?.[0];
      if (most === undefined) { outs.push({...s, sec:SEC_CAT[s.cat] || 'tops', rk:9000}); continue; }   // no card for any of its tiles: it stays as it is
      for (const tl of rest) add(most, tl);
      if (s.no?.length) inPlace.get(most).no.push(...s.no);
      alias.set(s.key, most);
    }
    for (const s of L) {
      if (s.kind === 'wear' && !String(s.key).startsWith('n:') && Array.isArray(s.tiles)) continue;
      if (String(s.key).startsWith('n:')) { outs.push({...s, sec:'npc', rk:0}); continue; }
      if (s.kind === 'tat' || s.key === 'tattoos') { outs.push({...s, sec:'skin', rk:s.key === 'tattoos' ? 900 : 0}); continue; }
      const mine = OURS_BACK[s.key];
      if (mine && at.has(mine)) { const p = at.get(mine); outs.push({...s, sec:places[p].sec, label:placeName(h, mine), xp:p, rk:p * 10}); continue; }
      const near = NEAR[s.key];
      if (near) { const back = near[1].startsWith('-'), p = at.get(near[1].replace(/^-/, '')); outs.push({...s, sec:near[0], rk:p === undefined ? 9000 : p * 10 + (back ? -1 : 1), hide:s.key === 'face'}); continue; }
      outs.push({...s, sec:s.kind === 'cos' ? 'hands' : s.sec === 'skin' ? 'skin' : s.sec === 'bodies' ? 'monsters' : s.sec === 'hands' ? 'hands' : 'head', rk:8000});
    }
    places.forEach((p, i)=>{
      if (OURS[p.key] && keep.has(OURS[p.key])) return;
      const I = inPlace.get(i), E = M.extra.get(i), mine = c => S.other || !'LJ'.includes(c.body), nE = E ? E.go.filter(mine).length + E.u.filter(mine).length : 0;   // (a place of the other body types only: with that chip)
      if (!I && !nE) return;
      const cat = (I ? [...I.cat.entries()].sort((a, b)=>b[1] - a[1])[0]?.[0] : '') || GROUP_CAT[p.sec] || '';
      const view = p.sec === 'bottoms' && FEET.test(slug(p.key)) ? 'feet' : VIEW[p.sec] || 'full';
      outs.push({key:p.key, sec:p.sec, label:placeName(h, p.key), kind:'wear', cat, view, tiles:I?.tiles || [], merged:true, xp:i, rk:i * 10, ...(I?.no.length ? {no:I.no} : {})});
    });
    const list = outs.map((s, i)=>({s, i, r:GROUPS.indexOf(s.sec) * 100000 + s.rk})).sort((a, b)=>a.r - b.r || a.i - b.i).map(x=>{ const {rk, ...s} = x.s; return s; });
    const keys = new Set(list.map(s=>s.key)), aliasKeys = new Map();
    for (const [k, p] of alias) { const to = list.find(s=>s.xp === p)?.key; if (to && !keys.has(k)) aliasKeys.set(k, to); }
    M.alias = aliasKeys;
    const S0 = A.S; if (S0 && !keys.has(S0.slot) && aliasKeys.has(S0.slot)) S0.slot = aliasKeys.get(S0.slot);   // an old key (Search, Help, the boxes, Paste) opens its new place
    return list;
  }

  // ---- the cards of a place ---------------------------------------------------------------------------------------------------------
  // (its colours in words, in English and the page's language: "red", "brown"; the words of the Look builder's own colours)
  let FIND = new WeakMap(), FINDL = '';
  const findOf = (A, h, c) => {
    const l = h.lang?.() || h.lang || document.documentElement?.lang || ''; if (l !== FINDL) { FIND = new WeakMap(); FINDL = l; }
    let f = FIND.get(c);
    if (!f) { f = `${c.name} ${c.label || ''} ${c.model || ''} ${c.codes.map(x=>x.id).join(' ')} ${[...new Set(c.codes.map(x=>x.tone).filter(Boolean).map(x=>A.colourWords?.(h, x[0] === '#' ? x : '#' + x) || ''))].join(' ')}`; FIND.set(c, f); }
    return f; };
  function onIds(A, h, n) {
    const W = A.worn(h, n), L = A.S.look[n], out = new Set(W.all.map(x=>x.id));
    for (const r of L.raw || []) out.add(r[0]);
    for (const v of Object.values(L.hair || {})) if (v && typeof v === 'object' && HEX8.test(v.id || '')) out.add(v.id);
    return out;
  }
  const nameOf = (h, c) => c.name || c.label || `${placeName(h, c.key)} ${c.i}`;
  const showCode = c => c.codes.find(x=>x.how === c.best) || c.codes[0];
  const okCard = c => (S.other || !'LJ'.includes(c.body)) && (!S.nonpc || (c.flags & 2));
  function hisCard(A, h, n, c, on, s) {
    const D = data(), x = showCode(c), ph = D?.art?.(h, x.id, c.model) || '';
    const near = c.best === 's' || c.best === 'c', u = c.best === 'u';
    const mk = u ? {cls:'nlp-u', text:t(h, 'uShort'), tip:shared(h, 'nlUnprovenTip', shared(h, 'nlUnproven', 'Not checked yet'))} : near ? {cls:'nlp-near', text:t(h, 'nearShort'), tip:t(h, 'nearTag')} : null;   // (one short word: what the user needs to know)
    const L = A.S.look[n], isOn = c.codes.some(y=>on.has(y.id) || (y.how !== 'u' && HEX8.test(y.ref) && on.has(y.ref) && c.best !== 'u')) || (c.best === 'f' && !!L.face && c.codes.some(y=>y.ref === L.face));
    return {key:'x:' + c.i, name:nameOf(h, c), find:findOf(A, h, c), code:x.id, on:isOn, act:'nlpPress', data:`data-i="${c.i}"`, fav:'x:' + c.i, pic:ph, t3:x.how === 'g' ? x.id : (HEX8.test(x.ref) ? x.ref : ''),
      badge:c.codes.length > 1 ? A.w('styles', {n:c.codes.length}) : '', mk, x:c, u, xs:s?.key || ''};
  }
  function cards(A, h, n, s, own) {
    if (!s || s.xp === undefined) return null;
    const M = plan(A, h, n); if (!M) return null;
    const base = s.kind === 'wear' && !s.tiles?.length ? [] : own(s), D = data();
    for (const c of base) {
      if (!c.t) continue;
      const k = M.tileCard.get(c.t); if (!k) continue;
      const ph = D?.art?.(h, c.v?.id, k.model) || ''; if (ph) c.pic = ph;
      c.xf = k.flags; c.xk = k;
    }
    const E = M.extra.get(s.xp), mine = S.nonpc ? base.filter(c=>(c.xf || 0) & 2) : base;
    if (!E) return mine;
    // his cards that are one of ours already (a face of our looks, a hairstyle of the barber, a piercing of the shop) stay out: one card a thing
    const have = new Set(); if (s.kind !== 'wear') for (const c of base) for (const k of [c.o?.id, c.l?.id, c.look, c.code, String(c.key || '').split(':').pop(), c.v?.id, ...(c.lp?.kits || [])]) if (k) have.add(String(k).toLowerCase());
    const fresh = c => !have.size || !c.codes.some(x=>have.has(x.id) || (x.ref && have.has(x.ref)));
    const on = onIds(A, h, n);
    return [...mine, ...E.go.filter(c=>okCard(c) && fresh(c)).map(c=>hisCard(A, h, n, c, on, s)), ...E.u.filter(c=>okCard(c) && fresh(c)).map(c=>hisCard(A, h, n, c, on, s))];
  }
  // how many cards a place has (the rail's number): ours and his, for this character
  function count(A, h, n, s) {
    if (s.xp === undefined) return null;
    const E = plan(A, h, n)?.extra.get(s.xp), his = E ? E.go.filter(okCard).length + E.u.filter(okCard).length : 0;
    return s.kind === 'wear' ? (s.tiles?.length || 0) + his : A.cards(h, n, s).length;
  }

  // ---- the rail ---------------------------------------------------------------------------------------------------------------------
  function dotOf(A, h, n, s, on, cardsOf = x=>A.cards(h, n, x)) {
    const L = A.S.look[n];
    if (s.kind === 'hair') return !!L.hair?.[s.key];
    if (s.kind === 'eyes') return !!L.eyes;
    if (s.kind === 'tone') return !!(L.hair?.colour || L.hair?.beardColour);
    if (s.key === 'faces') return !!L.face && A.onlyFace(h, n, A.lookOf(h, n, L.face));
    if (s.kind === 'wear') {
      if ((s.tiles || []).some(tl=>tl.v.some(v=>on.has(v.id)))) return true;
      const E = s.xp !== undefined ? plan(A, h, n)?.extra.get(s.xp) : null;
      return !!E && (E.go.some(c=>c.codes.some(x=>on.has(x.id))) || E.u.some(c=>c.codes.some(x=>on.has(x.id))));
    }
    if (s.kind === 'look') return false;
    return cardsOf(s).some(c=>c.on);
  }
  function rail(A, h, n, all) {
    const M = plan(A, h, n); if (!M || !all.some(s=>s.xp !== undefined)) return null;
    const e = h.esc, S0 = A.S, q = String(S0.q || '').trim(), F = folds(), on = onIds(A, h, n), hits = q ? new Map() : null;
    if (hits) for (const c of A.shelfList(h, n, null)) hits.set(c.slot.key, (hits.get(c.slot.key) || 0) + 1);
    const cur = all.find(s=>s.key === S0.slot);
    // every group is closed at the start; a place that a box, the search or a pasted piece opens later opens its group
    if (S.atWho !== n || S.at === undefined) { S.atWho = n; S.at = S0.slot; } else if (S.at !== S0.slot) { S.at = S0.slot; if (cur && F['g:' + cur.sec] !== true) only(cur.sec); }
    const memo = new Map(), cardsOf = s => { if (!memo.has(s.key)) memo.set(s.key, A.cards(h, n, s)); return memo.get(s.key); };   // (each place's cards once a drawing)
    let out = '';
    const favs = A.favs(), favN = favs.size ? all.flatMap(s=>s.hide ? [] : cardsOf(s)).filter(c=>favs.has(A.WHO_KEY[n] + ':' + c.fav)).length : 0;
    if (favN) out += `<button type="button" class="lkb-slot nlp-row special${S0.filt === 'fav' && !q ? ' on' : ''}" id="lkb-s-favs" data-action="lkbFilt" data-filt="fav"><span class="nlp-pic">${A.star(true)}</span><span class="lkb-sl">${e(A.w('favs'))}</span><span class="lkb-n">${favN}</span></button>`;
    const secs = new Map();
    for (const s of all) { if (s.hide) continue; if (!secs.has(s.sec)) secs.set(s.sec, []); secs.get(s.sec).push(s); }
    for (const [sec, list] of secs) {
      const rows = list.map(s=>({s, k:hits ? hits.get(s.key) || 0 : s.kind === 'wear' ? count(A, h, n, s) ?? (s.tiles?.length || 0) : cardsOf(s).length, d:dotOf(A, h, n, s, on, cardsOf)}));
      const shut = F['g:' + sec] !== true && !(hits && rows.some(r=>r.k)), dot = rows.some(r=>r.d), gp = place(h, A, n, GROUP_PIC[sec] || 'user', GROUP_PIC[sec] || 'user'), here = cur?.sec === sec;
      out += `<div class="nlp-group${shut ? ' shut' : ''}${cur?.sec === sec ? ' here' : ''}" id="nlp-g-${e(sec)}"><h3 class="nlp-gh"><button type="button" class="nlp-ghb" id="nlp-gh-${e(sec)}" data-action="nlpGroup" data-g="${e(sec)}" aria-expanded="${!shut}">`
        + `<i class="nlp-pic${gp.ph ? ' ph' : ''}">${gp.html}${shut && dot ? '<i class="nlp-dot" aria-hidden="true"></i>' : ''}</i><span>${e(groupName(h, sec))}${shut && here ? `<em>${e(cur.label)}</em>` : ''}</span>${h.icon('chevron', 'nlp-chev')}</button></h3>`;
      if (!shut) out += `<div class="nlp-rows" role="group" aria-labelledby="nlp-gh-${e(sec)}">` + rows.map(({s, k, d})=>{
        const sel = s.key === S0.slot && !q && S0.filt !== 'fav', {ph, html:pic} = place(h, A, n, s.key, s.xp !== undefined && s.kind === 'wear' ? placeIcon(M.P.places[s.xp]?.key || s.key) : A.slotIcon(s));
        return `<button type="button" class="lkb-slot nlp-row${sel ? ' on' : ''}${s.locked ? ' locked' : ''}${hits && !k ? ' nohit' : ''}" id="lkb-s-${e(s.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="lkbSlot" data-slot="${e(s.key)}" aria-current="${sel}"${d ? ` title="${e(t(h, 'dotTip'))}"` : ''}>`
          + `<span class="nlp-pic${ph ? ' ph' : ''}">${pic}${d ? '<i class="nlp-dot" aria-hidden="true"></i>' : ''}</span><span class="lkb-sl">${e(s.label)}</span><span class="lkb-n">${k}</span></button>`;
      }).join('') + `</div>`;
      out += `</div>`;
    }
    return `<div class="nlp-rail" data-who="${A.WHO_KEY[n]}">${out}</div>`;
  }

  // ---- the shelf's own parts: chips, one line, the closed group "Not checked yet" -----------------------------------------------------
  function chips(A, h, n, s) {
    if (!plan(A, h, n)) return '';
    const e = h.esc, b = (id, on, label, tip = '') => `<button type="button" class="lkb-chip nlp-chip${on ? ' on' : ''}" id="nlp-f-${id}" data-action="nlpChip" data-f="${id}" aria-pressed="${!!on}"${tip ? ` title="${e(tip)}"` : ''}>${e(label)}</button>`;
    return b('nonpc', S.nonpc, t(h, 'noNpc'), t(h, 'noNpcTip')) + b('other', S.other, t(h, 'other'), t(h, 'otherTip')) + b('stack', S.stack, t(h, 'stack'), t(h, 'stackTip'))
      + `<button type="button" class="lkb-chip nlp-chip" id="nlp-f-tattoos" data-action="nlpTattoos">${e(t(h, 'tattoos'))}</button>`;
  }
  function note(A, h, n) {
    return S.stack && plan(A, h, n) ? `<p class="lkb-note nlp-note" id="nlp-stack-note" role="status">${h.esc(t(h, 'stackNote'))}</p>` : '';
  }
  // the cards "Not checked yet" of the open place, in their own closed group at the end of the shelf (open or closed is remembered)
  function foot(A, h, n, s, U) {
    if (!U?.length) return '';
    const e = h.esc, open = folds().u === true, k = S.more['u:' + (s?.key || '')] || STEP, shown = open ? U.slice(0, k) : [];
    return `<div class="nlp-ufold${open ? ' open' : ''}" id="nlp-ufold"><button type="button" class="nlp-ufh" id="nlp-ufh" data-action="nlpUFold" aria-expanded="${open}" title="${e(shared(h, 'nlUnprovenTip', ''))}">`
      + `${h.icon('chevron', 'nlp-chev')}<span>${e(shared(h, 'nlUnproven', 'Not checked yet'))} (${U.length})</span></button>`
      + (open ? `<p class="lkb-note nlp-unote">${e(shared(h, 'nlUnprovenTip', ''))}</p><div class="lkb-grid nlp-ugrid" id="nlp-ugrid">${shown.map(c=>A.tile(h, n, c, c.slot || s)).join('')}</div>`
        + (U.length > shown.length ? `<button type="button" class="lkb-btn lkb-more" id="nlp-umore" data-action="nlpUMore" data-slot="${e(s?.key || '')}">${e(A.w('more', {n:U.length - shown.length}))}</button>` : '') : '') + `</div>`;
  }

  // ---- putting a card on (BUILD-DESIGN 4: one way for everything) -----------------------------------------------------------------------
  const str = (v, k = 80) => typeof v === 'string' ? v.slice(0, k) : '';
  const hx = v => HEX8.test(String(v || '')) ? String(v) : '';
  const ask = (h, text, n) => { const body = {text, who:n, limit:4, save:h.selected?.() || ''}; return h.MOCK ? Promise.resolve(window.SaveDemoAnyPiece?.(body) || null) : h.request('any_piece', body); };
  // one row of a part as ui/any-piece.js reads it (its cleanRow): what the Look builder's takeParts takes
  const partRow = x => ({kind:str(x.kind, 20), who:x.who === 0 || x.who === 1 ? x.who : null, how:['bb', 'lp', 'ink', 'body', 'cos'].includes(x.how) ? x.how : '', id:/^[a-z0-9-]{1,48}$/.test(String(x.id || '')) ? x.id : '', name:str(x.name),
    from:(Array.isArray(x.from) ? x.from : []).map(y=>str(y, 60)).filter(Boolean).slice(0, 3), more:0, look:/^[a-z0-9_]{1,64}$/.test(String(x.look || '')) ? x.look : '', shape:null, n:0, whole:false,
    what:['tattoo', 'makeup'].includes(x.what) ? x.what : '', part:/^[a-z]+$/.test(String(x.part || '')) ? x.part : ''});
  const say = (n, kind, text) => { const A = api(); if (!A) return; A.S.msg = {n, kind, text}; A.redraw(); };
  async function wearId(h, n, A, id, state, name) {
    const x = A.C(h, n)?.map.get(id);
    if (x && A.canV(x.v)) return A.take(h, n, 'piece', {id, state:state || x.v.state || BASE, name});
    // not on this shelf: the engine says what it is here (the tested way of a pasted code), and its closest piece goes on when it can't
    let r = null; try { r = await ask(h, '0x' + id.toUpperCase(), n); } catch { r = null; }
    const items = Array.isArray(r?.items) ? r.items : [], it = items.find(y=>y && hx(y.id) === id) || items[0];
    const can = it && ['shop', 'npc'].includes(it.way) && hx(it.id) ? {id:it.id, state:hx(it.use?.id === it.id && it.use.state) || hx(it.state) || BASE, name:str(it.name) || name}
      : it?.use && hx(it.use.id) ? {id:it.use.id, state:hx(it.use.state) || BASE, name:str(it.use.name) || name, near:true} : null;
    if (!can) return {ok:false, why:t(h, 'cantNow', {name})};
    const got = await A.take(h, n, 'piece', can);
    if (got?.ok && can.near) say(n, 'ok', t(h, 'closest', {name:can.name}));
    return got;
  }
  async function press(h, n, card, k) {
    const A = api(); if (!A || !h || !card) return {ok:false, why:''};
    n = n === 1 ? 1 : 0;
    if (A.S.n !== n) window.LookBuilder?.side?.(n);
    const code = Number.isInteger(k) && card.codes[k] ? card.codes[k] : showCode(card), name = card.name, how = code.how;
    if (how === 'u') return raw(h, n, A, card, code);
    if (how === 'f' && code.ref) return A.take(h, n, 'person', {look:code.ref, take:['face'], name});
    if (how === 'p') {
      let r = null; try { r = await ask(h, '0x' + code.id.toUpperCase(), n); } catch { r = null; }
      const rows = (Array.isArray(r?.parts) ? r.parts : []).flatMap(p=>Array.isArray(p?.rows) ? p.rows : []).map(partRow).filter(x=>x.how && (x.who === null || x.who === n));
      if (!rows.length) return wearId(h, n, A, code.id, code.state, name);
      return A.take(h, n, 'parts', {rows:[rows[0]]});
    }
    if ((how === 's' || how === 'c') && HEX8.test(code.ref)) {
      const r = await wearId(h, n, A, code.ref, '', name);
      if (r?.ok) say(n, 'ok', t(h, 'closest', {name:A.full?.(A.about(h, n, code.ref)) || A.about(h, n, code.ref)?.name || name}));
      return r;
    }
    return wearId(h, n, A, code.id, code.state, name);
  }
  // a piece "Not checked yet": kept in the draft (look.raw), shown in Your look and on the figure when a model of it exists; never written.
  // A second press takes it off again
  function raw(h, n, A, card, code) {
    const L = A.S.look[n], id = code.id, has = (L.raw || []).some(r=>r[0] === id);
    if (!has && (L.raw || []).length >= MOST_RAW) return Promise.resolve({ok:false, why:t(h, 'rawFull', {n:MOST_RAW})});
    const step = A.step(l=>{ l.raw = (l.raw || []).filter(r=>r[0] !== id); if (!has) l.raw.push([id, code.state || BASE, nameOf(h, card), card.key, card.model || '']); });
    say(n, 'ok', t(h, has ? 'rawOff' : 'rawOn', {name:nameOf(h, card)}));
    return Promise.resolve({ok:true, step, raw:!has});
  }
  function rawOff(h, id) {
    const A = api(); if (!A) return false;
    const changed = A.step(l=>{ l.raw = (l.raw || []).filter(r=>r[0] !== id); });
    A.redraw(); return changed;
  }

  // ---- buttons, fields, keys ----------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    const A = api(), d = el?.dataset || {}; if (!A) return false;
    const n = A.S.n;
    switch (name) {
      case 'nlpPress': { if (h.blocked?.()) return true; const c = byI(h, d.i); if (!c) return true; const k = d.k !== undefined ? Number(d.k) : undefined;
        void press(h, n, c, k).then(r=>{ if (r && !r.ok && r.why) say(n, 'bad', r.why); else A.redraw(); }, ()=>A.redraw()); return true; }
      case 'nlpRawOff': rawOff(h, String(d.id || '')); return true;
      case 'nlpGroup': { const g = String(d.g || ''), F = folds(); only(g, F['g:' + g] !== true); A.redraw(); railView(h); h.find?.('#nlp-gh-' + g)?.focus?.({preventScroll:true}); return true; }
      case 'nlpUFold': { const F = folds(); F.u = F.u !== true; keepFolds(); A.redraw(); h.find?.('#nlp-ufh')?.focus?.({preventScroll:true}); return true; }
      case 'nlpUMore': { const k = 'u:' + String(d.slot || ''); S.more[k] = (S.more[k] || STEP) + STEP; A.redraw(); return true; }
      case 'nlpChip': { const f = String(d.f || ''); if (f === 'other') S.other = !S.other; else if (f === 'nonpc') S.nonpc = !S.nonpc; else if (f === 'stack') S.stack = !S.stack; A.S.more = 0; A.redraw(); return true; }
      // 2026-12-24 (a phone, one column): the section's name opens the list of places in its stead; a place picked closes it
      case 'nlpRail': S.rail = !S.rail; A.redraw(); railView(h); h.find?.(S.rail ? '#lkb-rail .nlp-row.on' : '#nlp-open')?.focus?.({preventScroll:true}); return true;
      case 'nlpTattoos': { if (window.NpcWindows?.open?.(h, 'tattoos')) return true;   // (no window yet: the parlours' tattoos of the rail)
        const s = A.slots(h, n).find(x=>x.kind === 'tat' || x.key === 'tattoos'); if (s) { A.S.slot = s.key; A.S.q = ''; A.S.more = 0; A.redraw(); } return true; }
    }
    return false;
  }
  const input = () => false;
  // the arrows left and right try the next piece of the open shelf (not in a field); up and down go through the places of the rail
  function key(ev) {
    const k = ev?.key, el = ev?.target, A = api(); if (!A || !k || ev.ctrlKey || ev.metaKey || ev.altKey || typeof document === 'undefined') return false;
    if (el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName || '') || el.isContentEditable)) return false;
    if ((k === 'ArrowUp' || k === 'ArrowDown') && (el?.classList?.contains('nlp-row') || el?.classList?.contains('nlp-ghb'))) {
      const all = [...(el.closest('.nlp-rail')?.querySelectorAll('.nlp-row, .nlp-ghb') || [])], to = all[all.indexOf(el) + (k === 'ArrowUp' ? -1 : 1)];
      if (to) { ev.preventDefault?.(); to.focus({preventScroll:false}); } return !!to;
    }
    if (k !== 'ArrowLeft' && k !== 'ArrowRight') return false;
    if (el?.closest?.('.lkb-stagebox, .lkb-views, [role="slider"], .nlw, .lkb-chips')) return false;
    const grid = document.getElementById('lkb-grid'); if (!grid) return false;
    const picks = [...grid.querySelectorAll('.lkb-tile > .lkb-pick:not(:disabled)')]; if (!picks.length) return false;
    const now = picks.indexOf(el) >= 0 ? picks.indexOf(el) : picks.findIndex(b=>b.closest('.lkb-tile')?.classList.contains('chosen'));
    const to = picks[now < 0 ? (k === 'ArrowRight' ? 0 : picks.length - 1) : (now + (k === 'ArrowRight' ? 1 : -1) + picks.length) % picks.length];
    if (!to) return false;
    ev.preventDefault?.(); const id = to.id; to.click();
    void Promise.resolve().then(()=>{ const b = id ? document.getElementById(id) : null; b?.focus?.({preventScroll:true}); b?.scrollIntoView?.({block:'nearest'}); });
    return true;
  }
  // the open place is in view in the column of places (a box or the search opened it): only the column moves, never the page
  function railView(h) {
    const r = h?.find?.('#lkb-rail'), b = r?.querySelector?.('.nlp-row.on') || r?.querySelector?.('.nlp-group:not(.shut) .nlp-ghb, .nlp-group.here .nlp-ghb'); if (!b?.getBoundingClientRect || !r.clientHeight || r.scrollHeight <= r.clientHeight + 1) return;
    const R = r.getBoundingClientRect(), B = b.getBoundingClientRect(); if (B.top < R.top + 4) r.scrollTop += B.top - R.top - 40; else if (B.bottom > R.bottom - 26) r.scrollTop += B.bottom - R.bottom + 60;
  }
  function after(root, h) { const A = api(), k = A ? A.S.n + ':' + A.S.slot : ''; if (h && k !== S.railAt) { S.railAt = k; railView(h); } }
  const step = () => S.plan.some(Boolean) ? STEP : null;   // (90 at a time with the big list; without it the page stays as it was)
  const reset = () => { S.plan = [null, null]; S.more = {}; };
  window.NpcPlaces = Object.freeze({merge, cards, rail, chips, note, foot, press, placeName, placeIcon, groupName, cardOf, count, action, input, key, after, step, reset, rawOff, view:railView, openGroup:sec=>only(String(sec || '')), showAll:()=>{ S.nonpc = false; }, GROUPS, _state:S});
})();
