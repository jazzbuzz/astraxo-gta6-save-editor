'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 ONE SEARCH FOR EVERY LIST (the owner: "They can have a search bar and equip anything"). Players did not find pieces we have:
// "how do i find the jeans on astra xo??" (ours: "Chrome Hearts jeans (cross patches)"), "serial killer's glasses" ("Square glasses,
// style 7"), "earpods" (earbuds). Every search of the page asks this module (window.SearchWords) instead of "the name includes the
// text": the Look builder and the studio's bar, the window NPCs (once Character Swap), Outfits, the Clothes shop, NPC clothes; AI Detection's list is searched
// by the engine with the same words (engine/search_words.py reads the two JSON tables of this file and of ui/search-names.js).
//   norm(s)                        the text as it is compared: small letters, no accents, "2x" -> "2", "style2" -> "style 2", "Dook's" -> "dook"
//   rank(list, q, how)             the items of list that fit q, the best first; how {name(x), text(x), codes(x), kind(x)}; the answer has .how
//                                  ('' | 'typo' | 'part') and .said (the words really searched when a typing mistake was mended)
//   match(text, q) / score(name, text, q, codes)   one item (no typing mistakes: those count only when nothing else fits)
//   near(list, q, how, n)          the n names most like q (for "nothing found"); isCode(q): the text looks like a code
//   none(q, near, esc, t, input)   the "nothing found" line: the nearest names as buttons (a click searches for that name), "Paste a code"
// The order of a result: the whole name, a name that starts so, every word at the start of a word of the name, the words found in
// what else the item has (who wears it, its kind, colours), words for the same thing (cap = hat, earpods = earbuds), and last a
// typing mistake (one letter wrong for words of 4-7 letters, two for longer ones), only when nothing fits without one.
(() => {
  // ---- words for the same thing ----------------------------------------------------------------------------------------------
  // [typed, data]: a typed word (or phrase: '_' joins its words) also finds the data's words (a comma between alternatives, all
  // words of one must fit). The main kinds of clothes, the colours and the body places in the page's ten languages (en, zh, zh-TW,
  // ja, ko, es, pt-BR, de, fr, ru). The first rows are those of the outfit studio's search (ui/outfit-catalog.js SYN_SRC, measured
  // there); then what players wrote in the Discord forum (2026-12-14..22): earpods, grillz, plate carrier, NOOSE, tac, kutte, thigh highs, gun belt,
  // "rat man" (answered there: "costume part ... is colossal", the Colossus costume), 919 (Nine1Nine), JOH (Jack of Hearts).
  const SYN = JSON.parse(String.raw`/*JSON*/[
  ["nvg nvgs nods nightvision night_goggles night_vision_goggles nachtsicht vision_nocturna vision_nocturne visao_noturna visao_nocturna ночного_видения ночное_видение пнв 夜视 夜視 暗視 暗視ゴーグル ナイトビジョン 야간_투시 야간투시경", "night vision"],
  ["cop cops policeman policewoman policeofficer sheriff deputy trooper police_officer law_enforcement polizei polizist policia policial policier gendarme полиция полицейский 警察 ポリス 경찰", "police, officer"],
  ["officer officers", "police, officer"],
  ["noose", "swat, tactical, police"],
  ["swat special_forces", "swat, tactical"],
  ["tac tacti tactic", "tactical"],
  ["army military soldier soldiers troops militar militaire militär militaer soldat soldado армия военный солдат 军 軍 軍隊 士兵 兵士 군대 군인", "army, military, soldier, camo, combat"],
  ["balaclava balaklava balaclavas skimask ski_mask ski_masks pasamontanas passe_montagne cagoule balaclava_mask sturmhaube балаклава 巴拉克拉法帽 头套 頭套 目出し帽 바라클라바 복면", "balaclava, ski mask"],
  ["beanie toque woolly_hat wooly_hat knit_hat beanie_hat strickmutze strickmuetze wollmutze gorro_de_lana bonnet touca шапка 毛线帽 毛線帽 ニット帽 비니", "beanie"],
  ["jordans jordan kicks trainers trainer runners sneaks sneaker sneakers tennis_shoes running_shoes turnschuhe sportschuhe zapatillas deportivas baskets tenis tenis_de_corrida кроссовки кеды 运动鞋 運動鞋 球鞋 スニーカー 운동화 스니커즈", "sneakers, trainers, runners, high tops"],
  ["trackies tracksuit sweats joggers sweatpants trackpants track_suit track_pants jogginghose chandal survetement agasalho спортивки 运动裤 運動褲 ジャージ 트레이닝복", "track, joggers, sweatpants"],
  ["singlet wifebeater cami camisole tanktop tank_top tank tanks vest_top camiseta_de_tirantes debardeur regata майка タンクトップ 나시 背心", "tank, singlet, camisole"],
  ["vest vests waistcoat weste chaleco gilet gilets colete жилет 马甲 馬甲 ベスト 조끼", "vest, gilet, armour, armor"],
  ["kutte kuttes", "gilet, vest"],
  ["bulletproof kevlar flak armor armour armored armoured body_armor body_armour bullet_proof plate_carrier plate_carriers carrier schutzweste antibalas chaleco_antibalas pare_balles gilet_pare_balles colete_a_prova_de_balas бронежилет броня 防弹衣 防彈衣 防弾 방탄", "body armor, body armour, swat vest, police vest, armour, armor"],
  ["tie necktie bowtie neck_tie bow_tie krawatte corbata cravate gravata галстук 领带 領帶 ネクタイ 넥타이", "necktie, bowtie, neckwear, tie"],
  ["chain chains bling gold_chain cadena chaine corrente kette цепь цепочка 链子 鏈子 チェーン 체인", "chain, necklace, pendant"],
  ["necklace necklaces halskette collier colar ожерелье 项链 項鍊 ネックレス 목걸이", "necklace, chain, pendant, choker"],
  ["pendant pendants anhanger anhänger colgante pendentif pingente кулон 吊坠 吊墜 ペンダント 펜던트", "pendant"],
  ["specs spectacles eyeglasses eyewear glasses brille brillen gafas lentes anteojos lunettes oculos очки 眼镜 眼鏡 メガネ めがね 안경", "glasses, shades, sunglasses, goggles"],
  ["shades sunnies sunglasses sun_glasses sonnenbrille sonnenbrillen gafas_de_sol lentes_de_sol anteojos_de_sol lunettes_de_soleil oculos_de_sol солнечные_очки солнечные 墨镜 太阳镜 墨鏡 太陽眼鏡 サングラス 선글라스", "shades, sunglasses, aviators"],
  ["flipflops jandals flip_flops flip_flop slides sliders sandals sandal sandalen chanclas sandalias sandales chinelos сандалии шлепанцы 凉鞋 拖鞋 涼鞋 サンダル 샌들 슬리퍼", "flip, slides, sandals"],
  ["heels stilettos pumps high_heels tacones talons saltos каблуки 高跟鞋 ハイヒール 하이힐", "stilettos, heel, pumps, courts"],
  ["hoody hooded hoodie hoodies kapuzenpullover sudadera capuche moletom толстовка худи 连帽衫 連帽衫 パーカー 후드 후드티 후디", "hoodie, hood"],
  ["jumper sweater pullover sueter свитер 毛衣 セーター 스웨터", "sweater, sweat, jumper, pullover"],
  ["pants trousers slacks pantalon pantalones calca calcas брюки штаны 裤子 褲子 ズボン 바지", "pants, trousers, chinos, slacks, jeans, cargos, joggers"],
  ["jeans denims vaqueros jean джинсы 牛仔裤 牛仔褲 ジーンズ 청바지", "jeans, denim"],
  ["shorts bermuda pantalones_cortos kurze_hose short_pants шорты 短裤 短褲 ショートパンツ 반바지", "shorts, cutoffs"],
  ["jorts jort", "denim shorts, jean shorts"],
  ["baggy baggies", "loose, loose fit, relaxed fit, wide leg"],
  ["skirt falda jupe saia юбка 裙子 裙 スカート 치마 스커트", "skirt"],
  ["dress gown kleid vestido платье 连衣裙 連衣裙 ドレス ワンピース 드레스 원피스", "dress, gown"],
  ["mask masks maske mascara masque маска 面具 口罩 マスク 가면 마스크", "mask, balaclava"],
  ["earrings earring hoops studs ohrringe pendientes aretes boucles brincos серьги 耳环 耳環 イヤリング 귀걸이", "earring, hoop, stud"],
  ["piercing piercings ピアス 피어싱 穿孔 пирсинг", "piercing, stud, earring"],
  ["earbuds earbud earpods earpod airpods airpod earphones earphone in_ears ohrhorer kopfhorer_klein auriculares ecouteurs fones_de_ouvido наушники 耳机 耳機 イヤホン 이어폰", "earbuds, earpiece, headphones"],
  ["headphones headphone headset headsets kopfhorer cascos casque fone 头戴式耳机 耳罩 ヘッドホン ヘッドフォン 헤드폰", "headphones, headset"],
  ["watch watches rolex wristwatch uhr armbanduhr reloj montre relogio часы 手表 手錶 腕時計 時計 시계", "watch, crowex"],
  ["bracelet bracelets bangle bangles wristband armband pulsera bracelete pulseira браслет 手镯 手链 手鐲 手鍊 ブレスレット 팔찌", "bracelet, bangle"],
  ["ring rings anillo bague anel кольцо 戒指 指輪 リング 반지", "ring"],
  ["bag bags backpack rucksack purse handbag tasche bolso mochila sac bolsa сумка рюкзак 包 背包 バッグ 가방", "bag, backpack, purse"],
  ["belt belts gurtel guertel cinturon ceinture cinto ремень пояс 腰带 腰帶 皮带 皮帶 ベルト 벨트", "belt"],
  ["gun_belt gunbelt", "duty belt, holster, military belt"],
  ["underwear undies boxers briefs unterwasche ropa_interior sous_vetements roupa_interior cueca нижнее_белье трусы 内衣 內衣 下着 속옷", "underwear, briefs, boxers"],
  ["swimsuit swimwear bathing_suit one_piece badeanzug banador traje_de_bano maillot maio купальник 泳衣 泳装 水着 수영복", "swimsuit, swim"],
  ["socks sock socken calcetines chaussettes meias носки 袜子 襪子 靴下 ソックス 양말", "socks, sock"],
  ["thigh_highs thigh_high thighhighs stockings strumpfe medias bas meias_altas чулки 长筒袜 長筒襪 ストッキング 스타킹", "tights, stockings, thigh high"],
  ["suit tux tuxedo formal anzug traje terno костюм 西装 西裝 スーツ 정장 수트", "suit, blazer, tuxedo"],
  ["helmet helmets helm casco casque capacete шлем 头盔 頭盔 ヘルメット 헬멧", "helmet"],
  ["uniform uniforme uniformes униформа форма 制服 ユニフォーム 유니폼", "uniform"],
  ["goggles schutzbrille gafas_protectoras 护目镜 護目鏡 ゴーグル 고글", "goggles"],
  ["gloves glove mittens handschuhe guantes gants luvas перчатки перчатка 手套 手袋 グローブ 장갑 글러브", "gloves"],
  ["hat hats cap caps hut mutze muetze mütze kappe sombrero gorra chapeau casquette chapeu шляпа кепка 帽子 帽 キャップ ハット 모자 캡", "hat, cap, beanie"],
  ["shoes shoe schuhe zapatos chaussures sapatos туфли обувь 鞋 靴 シューズ 신발 구두", "shoe, sneakers, boots, sandals, stilettos, loafers, trainers"],
  ["boots boot stiefel botas bottes ботинки сапоги 靴子 ブーツ 부츠", "boots, boot"],
  ["jacket jackets coat overcoat trench jacke chaqueta veste jaqueta casaco mantel abrigo manteau куртка пиджак пальто 夹克 外套 夾克 大衣 ジャケット コート 재킷 자켓 코트", "jacket, coat, blazer, bomber, windbreaker"],
  ["puffer parka winter_jacket down_jacket", "puffer, parka, padded"],
  ["shirt shirts hemd camisa chemise рубашка 衬衫 襯衫 シャツ 셔츠", "shirt, top"],
  ["tee tees tshirt tshirts t_shirt t_shirts camiseta футболка t恤 tシャツ 티셔츠", "t shirt, tee"],
  ["top tops oberteil blusa haut topo верх 上衣 トップス 상의", "top, shirt, tank, crop"],
  ["leggings tights mallas collant legging леггинсы колготки 打底裤 內搭褲 レギンス 레깅스", "leggings, tights"],
  ["overalls dungarees coveralls onesie jumpsuit jumpsuits boiler_suit overall mono combinaison macacao комбинезон 连体衣 連身衣 つなぎ 점프슈트", "jumpsuit, overall, boiler, coverall, romper, onesie"],
  ["scrubs doctor nurse medic paramedic hospital medical", "scrubs, doctor, nurse, medical"],
  ["cowboy western rodeo", "cowboy, western"],
  ["hazmat biohazard chemical_suit", "hazmat, chemical"],
  ["diver diving scuba wetsuit wet_suit tauchanzug neopreno combinaison_de_plongee гидрокостюм 潜水服 潛水服 ウェットスーツ 잠수복", "diving, scuba, wetsuit, air tank"],
  ["heist robber robbery burglar", "heist, balaclava, tactical"],
  ["biker motorcycle motorbike moto motocross dirt_bike", "biker, motocross, motorcycle, racing, dirt bike"],
  ["gym workout fitness athletic", "gym, sports, workout, track"],
  ["pyjamas pajamas pjs sleepwear", "pyjamas, pajamas"],
  ["fbi cia agent vcia", "vcia, fbi, agent"],
  ["camo camouflage tarn camuflaje camouflage camuflado камуфляж 迷彩", "camo"],
  ["leder cuero cuir couro кожа кожаный кожаная кожаное кожаные 皮革 真皮 革 レザー 가죽 레더", "leather"],
  ["lederjacke chaqueta_de_cuero cazadora_de_cuero veste_en_cuir blouson_en_cuir jaqueta_de_couro кожанка 皮夹克 皮夾克 皮衣 革ジャン レザージャケット 가죽재킷 가죽자켓", "leather jacket"],
  ["bandana bandanna bandanas durag headscarf du_rag pañuelo", "bandana, headband"],
  ["grillz grillzz grills grill gold_teeth fronts teeth tooth zahne zaehne dientes dents dentes зубы 牙齿 牙齒 歯 이빨 치아 金牙", "grill"],
  ["face_paint facepaint makeup make_up maquillage maquillaje maquiagem schminke макияж 化妆 化妝 メイク 화장", "make up, makeup"],
  ["lipstick lipsticks lippenstift pintalabios labial batom rouge_a_levres помада 口红 口紅 リップ 口紅 립스틱", "lipstick"],
  ["eyeshadow eye_shadow lidschatten sombra_de_ojos sombra_de_olhos fard_a_paupieres тени_для_век тени 眼影 アイシャドウ アイシャドー 아이섀도 아이섀도우", "eye shadow, eyeshadow"],
  ["eyeliner eye_liner delineador lidstrich подводка подводка_для_глаз 眼线 眼線 アイライナー 아이라이너", "eyeliner"],
  ["blusher blush colorete rouge fard_a_joues румяна 腮红 腮紅 チーク 블러셔", "blush"],
  ["nails nail nagel nagellack unas uñas ongles unhas ногти 指甲 ネイル 爪 네일 손톱", "nails, nail"],
  ["tattoo tattoos tat tats tatt tattoos tatowierung taetowierung tatuaje tatuajes tatouage tatuagem тату татуировка 纹身 紋身 刺青 タトゥー 타투 문신", "tattoo"],
  ["hair haar pelo cabello cheveux cabelo волосы 头发 頭髮 髪 머리카락", "hair"],
  ["hairstyle haircut frisur peinado corte coiffure penteado прическа стрижка 发型 髮型 髪型 헤어스타일", "hair, style, cut"],
  ["beard beards bart barba barbe борода 胡子 鬍子 ひげ 髭 수염", "beard, stubble, goatee, moustache"],
  ["dreads dreadlocks dreadlock dread rastas дреды дредлоки 脏辫 髒辮 ドレッド ドレッドヘア 드레드", "locs, dreads, wicks, freeforms, barrels"],
  ["locs loc wicks", "locs, dreads, wicks"],
  ["braids braid braided cornrows cornrow plaits plait trenzas trenza trancas tranca zopfe zopf tresses tresse косички коса 辫子 辮子 脏辫子 三つ編み 編み込み 브레이드 땋은머리", "braids, braided, cornrows, plaits"],
  ["afro afros афро 爆炸头 爆炸頭 アフロ 아프로", "afro"],
  ["mohawk mohican mohicano moicano irokese iroquoise ирокез 莫西干 莫西幹 モヒカン 모히칸", "mohawk"],
  ["fade fades taper", "fade, taper"],
  ["moustache moustaches mustache mustaches stache tache bigote bigode schnurrbart schnauzer усы 小胡子 小鬍子 口ひげ 口髭 콧수염", "moustache, mustache"],
  ["goatee goatees perilla cavanhaque spitzbart bouc эспаньолка бородка 山羊胡 山羊鬍 ヤギひげ あごひげ 염소수염", "goatee, chin strip, soul patch, van dyke"],
  ["sideburns sideburn muttonchops mutton_chops chops patillas costeletas koteletten favoris rouflaquettes бакенбарды 鬓角 鬢角 もみあげ 구레나룻", "mutton chops, sideburns"],
  ["eyes eye augen ojos yeux olhos глаза 眼睛 目 눈", "eyes"],
  ["head kopf cabeza tete cabeca голова 头 頭 머리", "head"],
  ["face gesicht cara visage rosto лицо 脸 臉 顔 얼굴", "face"],
  ["neck hals cuello cou pescoco шея 脖子 首 목", "neck"],
  ["chest brust pecho poitrine peito грудь 胸 가슴", "chest"],
  ["back rucken ruecken espalda costas спина 背 背中 등", "back"],
  ["arm arms brazo braco рука руки 手臂 胳膊 腕 팔", "arm"],
  ["hand hands mano mao кисть 手 손", "hand"],
  ["wrist handgelenk muneca poignet pulso запястье 手腕 手首 손목", "wrist"],
  ["leg legs bein beine pierna jambe perna нога ноги 腿 脚 다리", "leg"],
  ["foot feet fuss pie pied pe стопа 足 발", "foot, shoes"],
  ["ear ears ohr oreja oreille orelha ухо 耳朵 耳 귀", "ear"],
  ["stomach belly bauch estomago ventre barriga живот 肚子 お腹 배", "stomach"],
  ["woman women female girl lady frau mujer chica femme fille mulher menina женщина девушка 女 女人 女性 女の人 여자 여성", "f"],
  ["man men male guy dude mann hombre chico homme homem мужчина парень 男 男人 男性 男の人 남자 남성", "m"],
  ["ratman rat_man", "colossus"],
  ["mister", "mr"],
  ["mr", "mister"],
  ["joh", "jack of hearts"],
  ["jack_of_hearts", "joh"],
  ["919 nine_one_nine nine_1_nine", "nine1nine"],
  ["schwarz negro negra preto preta noir noire чёрный черный черная чёрная 黑 黑色 黒 ブラック 검정 검은 까만 블랙", "black"],
  ["weiss weiß blanco blanca branco branca blanc blanche белый белая 白 白色 ホワイト 흰 흰색 하얀 화이트", "white"],
  ["rot rojo roja vermelho vermelha rouge красный красная 红 红色 紅 紅色 赤 レッド 빨강 빨간 빨간색 레드", "red"],
  ["blau azul bleu синий синяя голубой 蓝 蓝色 藍 藍色 青 ブルー 파랑 파란 파란색 블루", "blue"],
  ["grun gruen verde vert зелёный зеленый зеленая 绿 绿色 綠 綠色 緑 グリーン 초록 초록색 그린", "green"],
  ["gelb amarillo amarilla amarelo amarela jaune жёлтый желтый 黄 黄色 黃 黃色 イエロー 노랑 노란 노란색", "yellow"],
  ["rosa rose розовый 粉 粉色 粉红色 粉紅色 ピンク 핑크 분홍", "pink"],
  ["naranja laranja оранжевый 橙 橙色 オレンジ 주황", "orange"],
  ["lila violett morado morada roxo roxa violet фиолетовый 紫 紫色 パープル 보라", "purple"],
  ["braun marron marrom brun коричневый 棕 棕色 咖啡色 茶色 ブラウン 갈색", "brown"],
  ["gray grey grau gris cinza серый 灰 灰色 グレー 회색", "grey, gray"],
  ["golden gold dorado dorada dourado dourada dore золотой 金 金色 ゴールド 금", "gold"],
  ["silber plateado plateada prata argente серебряный 银 银色 銀 銀色 シルバー 은", "silver"],
  ["beige бежевый 米色 ベージュ 베이지", "beige"],
  ["navy marineblau dunkelblau marino marinho тёмносиний темносиний 海军蓝 海軍藍 紺 네이비", "navy"],
  ["creme crema cremefarben кремовый 奶油色 クリーム 크림", "cream"]
]/*END*/`.replace(/^\/\*JSON\*\/|\/\*END\*\/$/g, ''));
  // words that say nothing about which piece (a search "police outfit" means the police pieces): dropped when other words remain
  const FILL = new Set('the a an of for with my his her their and all on in to from at by set sets kit kits pack look der die das den dem des ein eine el la los las un una del le les du des de et o os as um uma do da dos das e outfit outfits fit fits clothes clothing piece pieces item items code codes hash npc npcs ped peds astra xo find how get where'.split(' '));

  // ---- the text as it is compared ---------------------------------------------------------------------------------------------
  const CJK = /[぀-ヿ㐀-鿿가-힯]/, HEX = /^(?:0x)?(?:[0-9a-f]{8}|[0-9a-f]{16})$/;
  const norm = s => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').normalize('NFC').toLowerCase().replace(/ß/g, 'ss')
    .replace(/['’`]s\b/g, '').replace(/['’`]/g, '').replace(/\b(\d+)x\b|\bx(\d+)\b/g, '$1$2')
    .replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim().split(' ').map(w=>HEX.test(w) ? w.replace(/^0x/, '') : w.replace(/(\p{L})(\d)/gu, '$1 $2').replace(/(\d)(\p{L})/gu, '$1 $2')).join(' ');
  const words = s => { const t = norm(s); return t ? t.split(' ') : []; };
  // a word without its ending (English plurals, the endings of the colour words of German, Spanish, Portuguese, French, Russian)
  function stem(w) {
    if (w.length < 4 || /\d/.test(w) || CJK.test(w)) return w;
    if (/[Ѐ-ӿ]/.test(w)) { const s = w.replace(/(ами|ями|ого|его|ому|ему|ыми|ими|ах|ях|ые|ие|ый|ий|ой|ая|яя|ое|ее|ую|юю|ых|их|ом|ем|ам|ям|ы|и|а|я|о|е|у|ю|ь)$/, ''); return s.length >= 3 ? s : w; }
    let s = w;
    if (s.length >= 6 && /[^e]ed$/.test(s)) s = s.slice(0, -2);   // pleated, ripped: "pleats" finds "Pleated"
    else if (/ies$/.test(s)) s = s.slice(0, -3) + 'y';
    else if (/(ss|sh|ch|x|z)es$/.test(s)) s = s.slice(0, -2);
    else if (/[^su]s$/.test(s)) s = s.slice(0, -1);
    return s.length >= 3 ? s : w;
  }
  // [typed] -> [[words of one alternative], ...]; phrases are found by up to three typed words
  const MAP = new Map();
  for (const [typed, data] of SYN) {
    const alts = String(data).split(',').map(norm).filter(Boolean).map(a=>a.split(' '));
    for (const part of typed.split(' ')) {
      const k = norm(part.replace(/_/g, ' ')); if (!k) continue;
      const was = MAP.get(k) || [];
      MAP.set(k, [...was, ...alts.filter(a=>!was.some(b=>b.join(' ') === a.join(' ')))]);
      if (!k.includes(' ') && stem(k) !== k && !MAP.has(stem(k))) MAP.set(stem(k), MAP.get(k));
    }
  }
  const KNOWN_CJK = [...MAP.keys()].filter(k=>CJK.test(k) && !k.includes(' ')).sort((a, b)=>b.length - a.length);
  // Chinese and Japanese are written without spaces: "黒い手袋" -> 黒, 手袋 (known words only; kana between them is dropped)
  function segment(w) {
    if (!CJK.test(w) || MAP.has(w)) return [w];
    const out = []; let i = 0, rest = '';
    while (i < w.length) { const k = KNOWN_CJK.find(x=>w.startsWith(x, i)); if (k) { if (rest && !/^[぀-ゟ]+$/.test(rest)) out.push(rest); rest = ''; out.push(k); i += k.length; } else rest += w[i++]; }
    if (rest && !/^[぀-ゟ]+$/.test(rest)) out.push(rest);
    return out.length ? out : [w];
  }
  // the names players gave single pieces and people (ui/search-names.js), by code
  const NAMES = new Map();
  const names = code => { const m = window.SearchNames; if (!m) return []; if (!NAMES.size) for (const [k, v] of Object.entries(m)) NAMES.set(k.toLowerCase(), v.map(words)); return NAMES.get(String(code || '').toLowerCase().replace(/^0x/, '')) || []; };

  // ---- the words of a search --------------------------------------------------------------------------------------------------
  // [{w: typed words, alts: [[words]], whole: the typed word must be a whole word (it has other words: "cop" is not "copper")}]
  const QC = new Map();
  function terms(q) {
    const k = String(q ?? ''); if (QC.has(k)) return QC.get(k);
    const raw = words(k).flatMap(segment);
    let list = [];
    for (let i = 0; i < raw.length;) {
      let n = Math.min(3, raw.length - i);
      for (; n > 1; n--) if (MAP.has(raw.slice(i, i + n).join(' '))) break;
      const self = raw.slice(i, i + n), key = self.join(' '); i += n;
      const alts = MAP.get(key) || (n === 1 && MAP.get(stem(key))) || [];
      const al = alts.filter(a=>a.join(' ') !== key);
      list.push({w:self, alts:al, whole:alts.length > 0 && n === 1, q:self.map(qw), qa:al.map(a=>a.map(qw))});
    }
    const kept = list.filter(t=>t.w.length > 1 || !FILL.has(t.w[0])); if (kept.length) list = kept;   // ("chaqueta de cuero" is a phrase first)
    if (QC.size > 400) QC.clear();
    QC.set(k, list); return list;
  }

  // ---- one item ---------------------------------------------------------------------------------------------------------------
  // its words: the name, the names players gave it, its kind (the slot or section it is in: "Hats and masks", "Chest & stomach"),
  // and all else (who wears it, colours ...), each with the stems and the joined pairs ("wet suit" -> "wetsuit", "t shirt" -> "tshirt")
  const IC = new Map();
  const field = ws => { const set = new Set(); for (let i = 0; i < ws.length; i++) { set.add(ws[i]); set.add(stem(ws[i])); if (i + 1 < ws.length) { const j = ws[i] + ws[i + 1]; set.add(j); set.add(stem(j)); } } return {ws, set, str:' ' + ws.join(' ') + ' ', cjk:CJK.test(ws.join(''))}; };
  // (2026-12-23 Round 5: work counted, not time: how many items had their words read anew; a letter typed again over the same lists reads none)
  const WORK = {prep:0, item:0};
  function prep(name, text, codes, kind) {
    const key = name + '\u0001' + (text || '') + '\u0001' + (codes || '') + '\u0001' + (kind || ''); let P = IC.get(key); if (P) return P;
    WORK.prep++;
    const al = []; for (const c of String(codes || '').split(/[\s,|]+/)) for (const a of names(c)) al.push(a);
    P = {name:field(words(name)), alias:al.map(field), kind:field(words(kind)), text:field(words(text))};
    P.all = [['name', P.name], ...P.alias.map(a=>['alias', a]), ['kind', P.kind], ['text', P.text]].filter(x=>x[1].ws.length);
    P.any = field(P.all.flatMap(x=>[...x[1].ws, '\u0000']));   // every word at once: an item no typed word fits is passed over at once
    if (IC.size > 40000) IC.clear();
    IC.set(key, P); return P;
  }
  // a typed word, ready: itself, its stem, whether it may be the start of a word
  const QW = new Map();
  const qw = w => { let x = QW.get(w); if (!x) { x = {w, s:stem(w), pre:w.length > 1 || /\d/.test(w), cjk:CJK.test(w), sp:' ' + w}; if (QW.size > 4000) QW.clear(); QW.set(w, x); } return x; };
  // how well one typed word fits a field: 3 the same word, 2 the start of a word (or inside a Chinese/Japanese/Korean one), 0 not
  function fitW(F, x, whole) {
    if (F.set.has(x.w) || F.set.has(x.s)) return 3;
    if (whole) return 0;
    if (x.cjk) return F.str.includes(x.w) ? 2 : 0;
    return x.pre && F.str.includes(x.sp) ? 2 : 0;
  }
  // one alternative (all its words); a typed phrase of two words also fits as one joined word ("wet suit": "Wetsuit")
  function fitAll(F, ws, whole) {
    let m = 3;
    for (const w of ws) { const f = fitW(F, w, whole && ws.length === 1); if (!f) return ws.length === 2 ? fitW(F, qw(ws[0].w + ws[1].w), false) : 0; if (f < m) m = f; }
    return m;
  }
  // one term in one field: 3/2 by its own words, 1 by a word for the same thing, 0.5 by a mended typing mistake
  function fitT(F, t) {
    const own = fitAll(F, t.q, t.whole); if (own) return own;
    for (let i = 0; i < t.qa.length; i++) if (fitAll(F, t.qa[i], true)) return 1 - Math.min(i, 4) * 0.05;   // (2026-12-23: a one-word one as a whole word: "camiseta" is a tee, not "Teeth")   // the first word for the same thing a little before the others (earpods: earbuds, then headphones)
    if (t.typo) for (const y of t.typo) if (fitW(F, qw(y), true)) return 0.5;
    return 0;
  }
  // the points of one item, 0 when a typed word fits nowhere. A word of its kind (its slot, its section) counts a little more than
  // one of its name ("tattoos", "문신": the tattoos before "Tattoo Patron"), and more again when the name has it too ("帽子": a cap of
  // the hat slot before its antlers). part: the words that fit are marked in got (the part search ranks by them)
  const PTS = {name:[0, 4, 20, 30, 25], alias:[0, 3, 18, 28, 23], kind:[0, 4, 21, 32, 27], text:[0, 2, 8, 15, 12]};
  function points(P, T, q, got) {
    let sum = 0, inName = 0;
    if (!got) for (const t of T) if (!fitT(P.any, t)) return 0;
    for (let i = 0; i < T.length; i++) {
      const t = T[i]; let b = 0, bk = '', named = false, nameFit = false;
      for (let j = 0; j < P.all.length; j++) {
        const k = P.all[j][0], f = fitT(P.all[j][1], t); if (!f) continue;
        const p = f === 0.5 ? PTS[k][1] : f <= 1 ? PTS[k][2] - (1 - f) * 10 : PTS[k][f === 3 ? 3 : 4];
        if (p > b) { b = p; bk = k; }
        if (k === 'name') nameFit = true;
        if ((k === 'name' || k === 'kind') && f >= 2) named = true;
      }
      if (bk === 'kind' && nameFit) b += 3;   // the kind's word, and the name has it too: "Caricature Mask" before "Antlers" for "mask"
      if (!b && !got) return 0;
      if (got) got[i] = b > 0;
      if (named) inName++;
      sum += b;
    }
    if (!sum) return 0;
    const qs = ' ' + q + ' ', whole = P.name.str === qs || P.alias.some(a=>a.str === qs), start = P.name.str.startsWith(qs) || P.alias.some(a=>a.str.startsWith(qs));
    // (2026-12-23: a piece with no name of its own, "Police costume piece", after the named ones of the same points: Jason's "police" showed
    // seven of them before the Police duty belt)
    return (whole ? 400 : start ? 200 : 0) + (inName >= T.length ? 60 : 0) + sum / T.length * 4 - Math.min(P.name.ws.length, 12) * 0.5 - (P.name.str.endsWith(' costume piece ') ? 1.5 : 0) + (got ? 0 : 100000);
  }
  // an item's words, kept with the item itself while its texts stay the same (a list is searched again at every letter typed)
  const OC_ = new WeakMap(), OI_ = new WeakMap();
  function item(x, how) {
    // (2026-12-23, speed: a page that makes its cards anew at every letter gives how.id, the card's own data that stays: its words are kept with
    // that, while the name and the kind (the slot's words, in the page's language) stay the same; the other texts are not even made then)
    const id = typeof how?.id === 'function' && x && typeof x === 'object' ? how.id(x) : null;
    if (id && typeof id === 'object') {
      const n = textOf(how, x, 'name'), k = textOf(how, x, 'kind'), o = OI_.get(id); if (o && o.n === n && o.k === k) return o.P;
      WORK.item++; const P = prep(n, textOf(how, x, 'text'), textOf(how, x, 'codes'), k); OI_.set(id, {n, k, P}); return P;
    }
    const n = textOf(how, x, 'name'), t = textOf(how, x, 'text'), c = textOf(how, x, 'codes'), k = textOf(how, x, 'kind');
    if (x === null || typeof x !== 'object') return prep(n, t, c, k);
    const o = OC_.get(x); if (o && o.n === n && o.t === t && o.c === c && o.k === k) return o.P;
    WORK.item++; const P = prep(n, t, c, k); OC_.set(x, {n, t, c, k, P}); return P;
  }
  const textOf = (how, x, k) => { const f = how?.[k]; const v = typeof f === 'function' ? f(x) : k === 'name' ? (typeof x === 'string' ? x : x?.name) : ''; return Array.isArray(v) ? v.join(' ') : String(v ?? ''); };

  // ---- a list -----------------------------------------------------------------------------------------------------------------
  // the hits of q, the best first (the same points keep the list's own order). Typing mistakes and the part search are tried
  // only when nothing fits: first a word mended to one of the list's own words, then the items that hold the most of the words
  function rank(list, q, how) {
    const arr = Array.isArray(list) ? list : [...(list || [])], T0 = terms(q), qn = norm(q);
    if (!T0.length) { const all = arr.slice(); all.how = ''; all.said = []; return all; }
    const P = arr.map(x=>item(x, how));
    // the part search: the items that hold the most of the words; of those, the ones whose words are rare in this list first ("jeremy
    // hair": Jeremy before every hairstyle; "raymond's tattoos" in the window NPCs: Raymond)
    const run = (T, part) => {
      const s = [];
      if (!part) { for (let i = 0; i < arr.length; i++) { const p = points(P[i], T, qn, null); if (p > 0) s.push([p, i]); } }
      else {
        const G = [], df = T.map(()=>0); let most = 0;
        // (a word counts here only when it fits well: the start of a word only for 4 letters and more; and at least half the words fit,
        // so "zzzz no such name" still finds nothing: half, rounded down)
        const ok = (F, t) => { const n = t.w.join('').length, f = n < 3 ? 0 : fitT(F, t); return f > 0.5 && (f !== 2 || n >= 4); };   // (no word of 1-2 letters, no mended mistake)
        for (let i = 0; i < arr.length; i++) { const g = T.map(t=>ok(P[i].any, t)), n = g.filter(Boolean).length; if (!n) continue; g.forEach((x, k)=>{ if (x) df[k]++; }); if (n > most) most = n; G.push([n, i, g]); }
        if (most < Math.max(1, Math.floor(T.length / 2))) return s;
        for (const [n, i, g] of G) if (n === most) { const p = points(P[i], T, qn, []); if (p > 0) s.push([n * 1000 + g.reduce((a, x, k)=>a + (x ? 300 / (1 + Math.log2(1 + df[k])) : 0), 0) + p / 10, i]); }
      }
      s.sort((a, b)=>b[0] - a[0] || a[1] - b[1]); return s;
    };
    let s = run(T0, false), how_ = '', said = [];
    // (2026-12-23: two words typed apart that are one word in the list: "dre quan" is Dre'Quan, "san 4 san"; tried before a typing mistake)
    if (!s.length && T0.length > 1) { const ws = words(q); for (let i = 0; i + 1 < ws.length && !s.length; i++) { const j = [...ws.slice(0, i), ws[i] + ws[i + 1], ...ws.slice(i + 2)].join(' '); s = run(terms(j), false); } }
    if (!s.length) {
      const vocab = vocabOf(P);
      const any = t => P.some(p=>fitT(p.any, t));
      const T1 = T0.map(t=>{ if (t.w.length !== 1 || any(t)) return t; const w = t.w[0], fix = mend(w, vocab); return fix.length ? {...t, typo:fix} : t; });
      if (T1.some((t, i)=>t !== T0[i])) { s = run(T1, false); if (s.length) { how_ = 'typo'; said = T1.map(t=>t.typo ? t.typo[0] : t.w.join(' ')); } }
      if (!s.length && T0.length > 1) { s = run(T0, true); if (s.length) how_ = 'part'; }   // ("no such thing": not "thong", nothing)
    }
    const out = s.map(x=>arr[x[1]]); out.how = how_; out.said = said; return out;
  }
  // every word of a list, for typing mistakes: kept while the same list is searched again (each letter typed)
  let VOC = null;
  function vocabOf(P) {
    if (VOC && VOC.n === P.length && VOC.a === P[0] && VOC.b === P[P.length >> 1] && VOC.c === P[P.length - 1]) return VOC.v;
    const v = new Set(); for (const p of P) for (const w of p.any.ws) if (w.length >= 3 && !/\d/.test(w)) v.add(w);
    VOC = {n:P.length, a:P[0], b:P[P.length >> 1], c:P[P.length - 1], v}; return v;
  }
  // a typed word against the words of the list: one letter off for 4-7 letters, two for 8 and more (never a code or a number)
  function mend(w, vocab) {
    if (w.length < 4 || /\d/.test(w) || HEX.test(w) || CJK.test(w)) return [];
    const most = w.length >= 8 ? 2 : 1, out = [];
    for (const y of vocab) { if (Math.abs(y.length - w.length) > most) continue; const d = dist(w, y, most); if (d > 0 && d <= most) out.push([d, y]); }
    out.sort((a, b)=>a[0] - b[0] || a[1].localeCompare(b[1]));
    return out.slice(0, 6).map(x=>x[1]);
  }
  // letters to change, add, drop or swap (two side by side), stopping early above most
  function dist(a, b, most) {
    const m = a.length, n = b.length; let p2 = null, p = Array.from({length:n + 1}, (_, j)=>j);
    for (let i = 1; i <= m; i++) {
      const c = [i]; let low = i;
      for (let j = 1; j <= n; j++) {
        let v = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (p2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, p2[j - 2] + 1);
        c.push(v); if (v < low) low = v;
      }
      if (low > most) return most + 1;
      p2 = p; p = c;
    }
    return p[n];
  }
  const match = (text, q) => { const T = terms(q); return !T.length || points(prep(String(text ?? ''), '', '', ''), T, norm(q), null) > 0; };
  const score = (name, text, q, codes, kind) => { const T = terms(q); return T.length ? Math.max(0, points(prep(String(name ?? ''), String(text ?? ''), String(codes ?? ''), String(kind ?? '')), T, norm(q), null)) : 1; };
  // the n names of the list most like the text: by its words and their letters (for "nothing found")
  function near(list, q, how, n = 3) {
    const Q = words(q).filter(w=>!FILL.has(w)); if (!Q.length) return [];
    const seen = new Map();
    for (const x of list || []) {
      const nm = textOf(how, x, 'name').trim(); if (!nm || seen.has(nm.toLowerCase())) continue;
      const W = words(nm); let s = 0;
      for (const w of Q) { let b = 0; for (const y of W) { if (y.startsWith(w) || w.startsWith(y) && y.length >= 3) { b = Math.max(b, 1); continue; } const d = dist(w, y, 3); if (d <= 3) b = Math.max(b, 1 - d / Math.max(w.length, y.length)); } s += b; }
      if (s > 0) seen.set(nm.toLowerCase(), [s / Q.length - W.length * 0.01, nm]);
    }
    return [...seen.values()].sort((a, b)=>b[0] - a[0]).slice(0, n).filter(x=>x[0] > 0.3).map(x=>x[1]);
  }
  // a code a player pastes: an item or model code (8 or 16 hex, 0x or not), a model name, an NPC line, any code of ours (XO1-, XO2-,
  // XOFIT1-, XOCAR1-, XOPARTS1-, XOBODY1-, XONPC1-, the AX ones of before), or another tool's code (SG1-, SG2-, SGV2-, SGBODY1- ...)
  const isCode = q => { const s = String(q ?? '').trim(); return !!s && (/^(?:0x)?[0-9a-f]{8}(?:[0-9a-f]{8})?$/i.test(s) || /^(?:SG[A-Z]*\d|XO[A-Z]*\d|AX[A-Z]+\d)-/i.test(s) || /^[a-z][a-z0-9]*_[a-z0-9_]+(?:\|look:\d+)?$/i.test(s) || /^npc\.\d+=\S+$/i.test(s)); };
  // the line under an empty result: the nearest names as buttons (a click searches for it in the box input), and "Paste a code"
  // when the text looks like one (it goes to the page's own paste: the Look builder opens Paste a code). t: the page's t()
  function none(q, list, esc, t, input) {
    const e = typeof esc === 'function' ? esc : s=>String(s).replace(/[&<>"']/g, c=>`&#${c.charCodeAt(0)};`), say = k => (typeof t === 'function' ? t(k) : '') || '';
    const code = isCode(q), N = code ? [] : Array.isArray(list) && list.every(x=>typeof x === 'string') ? list : [];
    if (!N.length && !code) return '';
    return `<p class="sw-none" role="status">${N.length ? `<span>${e(say('swNear'))}</span>${N.map(x=>`<button type="button" class="sw-near" data-sw-near="${e(x)}" data-sw-for="${e(input || '')}">${e(x)}</button>`).join('')}` : ''}`
      + `${code ? `<button type="button" class="sw-near sw-paste" data-sw-paste="${e(String(q).trim())}">${e(say('swPaste'))}</button>` : ''}</p>`;
  }
  // a click on one of those buttons: the name goes into the search box and the page searches as if typed; a code is pasted
  if (typeof document !== 'undefined' && document.addEventListener) document.addEventListener('click', ev=>{
    const b = ev.target?.closest?.('[data-sw-near],[data-sw-paste]'); if (!b) return;
    if (b.dataset.swPaste !== undefined) {
      try { const d = new DataTransfer(); d.setData('text/plain', b.dataset.swPaste); window.dispatchEvent(new ClipboardEvent('paste', {clipboardData:d, bubbles:true, cancelable:true})); } catch { /* an old browser: nothing */ }
      return;
    }
    let box = b.dataset.swFor ? document.getElementById(b.dataset.swFor) : null;
    for (let el = b.parentElement; !box && el; el = el.parentElement) box = el.querySelector?.('input[type="search"]') || null;
    if (!box) return;
    box.value = b.dataset.swNear; box.dispatchEvent(new Event('input', {bubbles:true})); box.focus?.({preventScroll:true});
  });
  window.SearchWords = Object.freeze({norm, terms, stem, rank, match, score, near, isCode, none, names, mend, dist, SYN, FILL, work:WORK});
})();
