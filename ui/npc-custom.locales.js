'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-28 Custom Build: the words of the customs (ui/npc-custom.js) in the ten languages of ui/locales.js. One row a word, the languages in this order: en, zh, zh-TW, ja, ko,
// es, pt-BR, de, fr, ru. Short and simple: many users are no native speakers. window.NpcCustomWords[lang][key]
(() => {
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
  const ROWS = {
    mix: ['Mix your own', '自己搭配', '自己搭配', '自分で作る', '직접 만들기', 'Crea la tuya', 'Crie a sua', 'Selbst mischen', 'Créer la tienne', 'Собери сам'],
    crosses: ['Crosses', '十字图案', '十字圖案', '十字', '십자가', 'Cruces', 'Cruzes', 'Kreuze', 'Croix', 'Кресты'],
    sets: ['Premium sets', '精选套装', '精選套裝', 'プレミアムセット', '프리미엄 세트', 'Conjuntos premium', 'Conjuntos premium', 'Premium-Sets', 'Ensembles premium', 'Премиум-комплекты'],
    trial: ['Trial: nobody has seen these in the game yet. Keep your original save.', '试用：还没有人在游戏里看到过。请保留原存档。', '試用：還沒有人在遊戲裡看過。請保留原存檔。', 'お試し：まだゲーム内で確認されていません。元のセーブは残してください。', '시험판: 아직 게임에서 확인되지 않았습니다. 원본 세이브를 보관하세요.', 'Prueba: nadie los ha visto aún en el juego. Guarda tu partida original.', 'Teste: ninguém viu isso no jogo ainda. Guarde seu save original.', 'Test: Noch niemand hat sie im Spiel gesehen. Behalte deinen Original-Spielstand.', 'Essai : personne ne les a encore vus en jeu. Garde ta sauvegarde d’origine.', 'Пробная версия: в игре их ещё никто не видел. Сохрани исходное сохранение.'],
    steps: ['Three steps', '三步', '三步', '3ステップ', '세 단계', 'Tres pasos', 'Três passos', 'Drei Schritte', 'Trois étapes', 'Три шага'],
    piece: ['Piece', '衣物', '衣物', 'アイテム', '아이템', 'Prenda', 'Peça', 'Teil', 'Pièce', 'Вещь'],
    lookS: ['Look', '图案', '圖案', '柄', '무늬', 'Diseño', 'Visual', 'Muster', 'Motif', 'Узор'],
    print: ['Print', '印花', '印花', 'プリント', '프린트', 'Estampado', 'Estampa', 'Aufdruck', 'Imprimé', 'Принт'],
    choose: ['Choose', '选择', '選擇', '選ぶ', '선택', 'Elegir', 'Escolher', 'Wählen', 'Choisir', 'Выбрать'],
    noPrint: ['No print', '无印花', '無印花', 'プリントなし', '프린트 없음', 'Sin estampado', 'Sem estampa', 'Ohne Aufdruck', 'Sans imprimé', 'Без принта'],
    dice: ['Surprise me', '随机来一个', '隨機來一個', 'おまかせ', '아무거나', 'Sorpréndeme', 'Me surpreenda', 'Überrasch mich', 'Surprends-moi', 'Удиви меня'],
    all: ['Same look on all', '全部同款图案', '全部同款圖案', '全部同じ柄に', '모두 같은 무늬', 'Mismo diseño en todo', 'Mesmo visual em tudo', 'Alles im selben Muster', 'Même motif partout', 'Один узор на всём'],
    allTip: ['Every custom piece you wear gets this look.', '你穿的每件定制都会换成这个图案。', '你穿的每件客製都會換成這個圖案。', '着ているカスタムが全部この柄になります。', '입고 있는 모든 커스텀이 이 무늬로 바뀝니다.', 'Todas tus prendas custom reciben este diseño.', 'Todas as peças custom que você usa ganham este visual.', 'Jedes Custom-Teil, das du trägst, bekommt dieses Muster.', 'Toutes tes pièces custom prennent ce motif.', 'Все надетые кастомы получат этот узор.'],
    pics: ['Pictures', '图片', '圖片', '画像', '그림', 'Imágenes', 'Imagens', 'Bilder', 'Images', 'Картинки'],
    cloths: ['Cloths', '布料', '布料', '生地', '원단', 'Telas', 'Tecidos', 'Stoffe', 'Tissus', 'Ткани'],
    crossT: ['Crosses', '十字', '十字', '十字', '십자가', 'Cruces', 'Cruzes', 'Kreuze', 'Croix', 'Кресты'],
    paint: ['Paint', '配色', '配色', 'カラー', '색 조합', 'Colores', 'Cores', 'Farben', 'Couleurs', 'Цвета'],
    qPiece: ['Search pieces, e.g. hoodie', '搜索衣物，例如 hoodie', '搜尋衣物，例如 hoodie', 'アイテムを検索（例: hoodie）', '아이템 검색, 예: hoodie', 'Buscar prendas, p. ej. hoodie', 'Buscar peças, ex.: hoodie', 'Teile suchen, z. B. hoodie', 'Chercher une pièce, ex. hoodie', 'Поиск вещей, напр. hoodie'],
    qPic: ['Search pictures, e.g. tiger', '搜索图片，例如 tiger', '搜尋圖片，例如 tiger', '画像を検索（例: tiger）', '그림 검색, 예: tiger', 'Buscar imágenes, p. ej. tiger', 'Buscar imagens, ex.: tiger', 'Bilder suchen, z. B. tiger', 'Chercher une image, ex. tiger', 'Поиск картинок, напр. tiger'],
    qCloth: ['Search cloths, e.g. leopard', '搜索布料，例如 leopard', '搜尋布料，例如 leopard', '生地を検索（例: leopard）', '원단 검색, 예: leopard', 'Buscar telas, p. ej. leopard', 'Buscar tecidos, ex.: leopard', 'Stoffe suchen, z. B. leopard', 'Chercher un tissu, ex. leopard', 'Поиск тканей, напр. leopard'],
    qPrint: ['Search prints, e.g. skull', '搜索印花，例如 skull', '搜尋印花，例如 skull', 'プリントを検索（例: skull）', '프린트 검색, 예: skull', 'Buscar estampados, p. ej. skull', 'Buscar estampas, ex.: skull', 'Aufdrucke suchen, z. B. skull', 'Chercher un imprimé, ex. skull', 'Поиск принтов, напр. skull'],
    crossP: ['Printed crosses', '印花十字', '印花十字', 'プリントの十字', '프린트 십자가', 'Cruces estampadas', 'Cruzes estampadas', 'Gedruckte Kreuze', 'Croix imprimées', 'Кресты принтом'],
    crossC: ['Cross cloths', '十字布料', '十字布料', '十字の生地', '십자가 원단', 'Telas de cruces', 'Tecidos de cruzes', 'Kreuz-Stoffe', 'Tissus à croix', 'Ткани с крестами'],
    crossOld: ['The game’s own crosses, on plain colours. One press puts on trousers and a top.', '游戏自带的十字，配纯色。点一下就穿上裤子和上衣。', '遊戲自帶的十字，配純色。點一下就穿上褲子和上衣。', 'ゲーム本来の十字を無地に。1回押すとパンツとトップスを着ます。', '게임의 십자가를 단색 옷에. 한 번 누르면 바지와 상의를 입습니다.', 'Las cruces del propio juego, en colores lisos. Un toque pone pantalón y parte de arriba.', 'As cruzes do próprio jogo, em cores lisas. Um toque veste calça e blusa.', 'Die Kreuze des Spiels auf einfarbigem Stoff. Ein Klick zieht Hose und Oberteil an.', 'Les croix du jeu, sur des couleurs unies. Un clic met le pantalon et le haut.', 'Кресты самой игры на однотонной ткани. Одно нажатие надевает штаны и верх.'],
    crossNew: ['New: crosses in every colour. Nobody has seen these cloths in the game yet. If they do not show, tell us.', '新：各种颜色的十字。还没有人在游戏里看到过这些布料。如果不显示，请告诉我们。', '新：各種顏色的十字。還沒有人在遊戲裡看過這些布料。如果不顯示，請告訴我們。', '新：全色の十字。この生地はまだゲーム内で確認されていません。表示されなければ教えてください。', '새 기능: 모든 색의 십자가. 아직 게임에서 확인되지 않은 원단입니다. 안 보이면 알려 주세요.', 'Nuevo: cruces de todos los colores. Nadie ha visto aún estas telas en el juego. Si no salen, avísanos.', 'Novo: cruzes de todas as cores. Ninguém viu esses tecidos no jogo ainda. Se não aparecerem, avise.', 'Neu: Kreuze in jeder Farbe. Noch niemand hat diese Stoffe im Spiel gesehen. Wenn sie nicht erscheinen, sag uns Bescheid.', 'Nouveau : des croix de toutes les couleurs. Personne n’a encore vu ces tissus en jeu. S’ils n’apparaissent pas, dis-le-nous.', 'Новое: кресты всех цветов. Эти ткани в игре ещё никто не видел. Если их не видно, напиши нам.'],
    setsNote: ['50 finished looks. One press puts on the whole set.', '50 套成品造型。点一下穿上整套。', '50 套成品造型。點一下穿上整套。', '完成コーデ50種。1回押すとセットを全部着ます。', '완성된 룩 50개. 한 번 누르면 세트 전체를 입습니다.', '50 looks listos. Un toque pone el conjunto entero.', '50 looks prontos. Um toque veste o conjunto inteiro.', '50 fertige Looks. Ein Klick zieht das ganze Set an.', '50 tenues prêtes. Un clic met tout l’ensemble.', '50 готовых образов. Одно нажатие надевает весь комплект.'],
    noCloth: ['This piece takes pictures only.', '这件衣物只能用图片。', '這件衣物只能用圖片。', 'このアイテムは画像だけ使えます。', '이 아이템은 그림만 쓸 수 있습니다.', 'Esta prenda solo admite imágenes.', 'Esta peça só aceita imagens.', 'Dieses Teil nimmt nur Bilder.', 'Cette pièce n’accepte que des images.', 'Эта вещь принимает только картинки.'],
    noLogo: ['No print fits this piece.', '没有适合这件衣物的印花。', '沒有適合這件衣物的印花。', 'このアイテムに合うプリントはありません。', '이 아이템에 맞는 프린트가 없습니다.', 'Ningún estampado va con esta prenda.', 'Nenhuma estampa serve nesta peça.', 'Kein Aufdruck passt auf dieses Teil.', 'Aucun imprimé ne va sur cette pièce.', 'К этой вещи не подходит ни один принт.'],
    none: ['Nothing found.', '没有找到。', '沒有找到。', '見つかりません。', '찾을 수 없습니다.', 'No se encontró nada.', 'Nada encontrado.', 'Nichts gefunden.', 'Rien trouvé.', 'Ничего не найдено.'],
    wait: ['The customs are loading…', '正在加载定制…', '正在載入客製…', 'カスタムを読み込み中…', '커스텀 불러오는 중…', 'Cargando los customs…', 'Carregando os customs…', 'Customs werden geladen…', 'Chargement des customs…', 'Кастомы загружаются…'],
    noMix: ['This mix is not possible. Try another one.', '这个搭配做不了，换一个试试。', '這個搭配做不了，換一個試試。', 'この組み合わせはできません。別のものを試してください。', '이 조합은 만들 수 없습니다. 다른 걸 골라 보세요.', 'Esta mezcla no es posible. Prueba otra.', 'Esta mistura não é possível. Tente outra.', 'Diese Mischung geht nicht. Probier eine andere.', 'Ce mélange n’est pas possible. Essaie-en un autre.', 'Такое сочетание невозможно. Попробуй другое.'],
    printOff: ['The print does not go with this look, so it is off.', '这个印花和图案不搭，已去掉。', '這個印花和圖案不搭，已去掉。', 'このプリントは柄と合わないため外しました。', '이 프린트는 무늬와 맞지 않아 뺐습니다.', 'El estampado no va con este diseño, así que se quitó.', 'A estampa não combina com este visual, então foi tirada.', 'Der Aufdruck passt nicht zu diesem Muster und ist weg.', 'L’imprimé ne va pas avec ce motif, il est retiré.', 'Принт не подходит к этому узору, он снят.'],
    otherPiece: ['Another piece was chosen, one that takes this cloth.', '已换成能用这种布料的衣物。', '已換成能用這種布料的衣物。', 'この生地が使える別のアイテムに替えました。', '이 원단을 쓸 수 있는 다른 아이템으로 바꿨습니다.', 'Se eligió otra prenda que admite esta tela.', 'Foi escolhida outra peça que aceita este tecido.', 'Ein anderes Teil wurde gewählt, das diesen Stoff nimmt.', 'Une autre pièce a été choisie, qui prend ce tissu.', 'Выбрана другая вещь, которая принимает эту ткань.'],
  };
  const W = Object.fromEntries(LANGS.map(l=>[l, {}]));
  for (const [k, row] of Object.entries(ROWS)) LANGS.forEach((l, i)=>{ W[l][k] = row[i]; });
  window.NpcCustomWords = W;
})();
