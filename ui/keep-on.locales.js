'use strict';
// Keep it on (ui/keep-on.js), 2026-12-27: its words in the ten languages of ui/locales.js, added to window.UI_COPY. Short and simple.
// {who}: Lucia or Jason; {n}: how many pieces. "Pieces": clothes, face and hair no shop sells. "Pushes out": the game puts the new hat's
// data where the piece had its own, and the piece is gone.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(() => {
  const COPY = {
    en: {
      koSafe: '{who}: {n} modded pieces stay on, also when you pick up hats or glasses in the game.',
      koOpen: '{who}: {n} modded pieces can go away. The next hat or glasses you pick up in the game pushes one of them out.',
      koMake: 'Make them stay', koWill: '{who}: {n} modded pieces will stay on.', koLet: 'Allow new hats', koLetWill: '{who}: you can pick up new hats and glasses again.', koUndo: 'Undo',
      koTip: 'The item wheel shows some extra hats and glasses then. Leave them there: they hold the places. The game may say that your collection is full.',
      koReview: '{who}: modded pieces stay on', koReviewLet: '{who}: new hats and glasses allowed again', koKind: 'Clothes stay on',
      koVest: '{who} also owns the game’s own body armour. The game puts that one on, so the modded vest comes off.',
      koVestOff: 'Take body armour out', koVestWill: '{who}: the game’s body armour and its armour points come out. The modded vest stays.', koReviewVest: '{who}: the game’s body armour out',
    },
    zh: {
      koSafe: '{who}：{n} 件修改过的物品会一直穿着，在游戏里捡帽子或眼镜也不会丢。',
      koOpen: '{who}：{n} 件修改过的物品可能会消失。你在游戏里捡到的下一顶帽子或下一副眼镜会挤掉其中一件。',
      koMake: '让它们留下', koWill: '{who}：{n} 件修改过的物品会留下。', koLet: '允许捡新帽子', koLetWill: '{who}：又可以捡新的帽子和眼镜了。', koUndo: '撤销',
      koTip: '物品轮盘上会多出几顶帽子和几副眼镜。请不要动它们：它们占住了位置。游戏可能会说你的收藏已满。',
      koReview: '{who}：修改过的物品会留下', koReviewLet: '{who}：又可以捡新的帽子和眼镜', koKind: '衣服不会掉',
      koVest: '{who}还拥有游戏自己的防弹衣。游戏会给他穿上那一件，所以修改过的背心会被脱掉。',
      koVestOff: '取出防弹衣', koVestWill: '{who}：游戏的防弹衣和护甲值会被取出，修改过的背心留下。', koReviewVest: '{who}：取出游戏的防弹衣',
    },
    'zh-TW': {
      koSafe: '{who}：{n} 件修改過的物品會一直穿著，在遊戲裡撿帽子或眼鏡也不會掉。',
      koOpen: '{who}：{n} 件修改過的物品可能會消失。你在遊戲裡撿到的下一頂帽子或下一副眼鏡會擠掉其中一件。',
      koMake: '讓它們留下', koWill: '{who}：{n} 件修改過的物品會留下。', koLet: '允許撿新帽子', koLetWill: '{who}：又可以撿新的帽子和眼鏡了。', koUndo: '復原',
      koTip: '物品輪盤上會多出幾頂帽子和幾副眼鏡。請不要動它們：它們占住了位置。遊戲可能會說你的收藏已滿。',
      koReview: '{who}：修改過的物品會留下', koReviewLet: '{who}：又可以撿新的帽子和眼鏡', koKind: '衣服不會掉',
      koVest: '{who}還擁有遊戲自己的防彈衣。遊戲會給他穿上那一件，所以修改過的背心會被脫掉。',
      koVestOff: '取出防彈衣', koVestWill: '{who}：遊戲的防彈衣和護甲值會被取出，修改過的背心留下。', koReviewVest: '{who}：取出遊戲的防彈衣',
    },
    ja: {
      koSafe: '{who}：改造アイテム{n}点は、ゲームで帽子やメガネを拾ってもそのまま残ります。',
      koOpen: '{who}：改造アイテム{n}点が消えることがあります。ゲームで次に拾う帽子やメガネが、そのうちの1点を押し出します。',
      koMake: '残すようにする', koWill: '{who}：改造アイテム{n}点が残ります。', koLet: '新しい帽子を許可', koLetWill: '{who}：新しい帽子やメガネをまた拾えます。', koUndo: '元に戻す',
      koTip: 'アイテムホイールに帽子とメガネがいくつか増えます。場所を守っているので、そのままにしてください。コレクションがいっぱいだとゲームに表示されることがあります。',
      koReview: '{who}：改造アイテムを残す', koReviewLet: '{who}：新しい帽子やメガネをまた許可', koKind: '服が消えない',
      koVest: '{who}はゲーム本来のボディアーマーも持っています。ゲームがそちらを着せるので、改造ベストが外れます。',
      koVestOff: 'ボディアーマーを取り出す', koVestWill: '{who}：ゲームのボディアーマーとアーマー値を取り出します。改造ベストは残ります。', koReviewVest: '{who}：ゲームのボディアーマーを外す',
    },
    ko: {
      koSafe: '{who}: 모드 아이템 {n}개는 게임에서 모자나 안경을 주워도 그대로 있어요.',
      koOpen: '{who}: 모드 아이템 {n}개가 사라질 수 있어요. 게임에서 다음에 줍는 모자나 안경이 그중 하나를 밀어내요.',
      koMake: '계속 남게 하기', koWill: '{who}: 모드 아이템 {n}개가 계속 남아요.', koLet: '새 모자 허용', koLetWill: '{who}: 새 모자와 안경을 다시 주울 수 있어요.', koUndo: '되돌리기',
      koTip: '아이템 휠에 모자와 안경이 몇 개 더 보여요. 자리를 지키는 것이니 그대로 두세요. 게임에서 수집품이 가득 찼다고 할 수 있어요.',
      koReview: '{who}: 모드 아이템 계속 유지', koReviewLet: '{who}: 새 모자와 안경 다시 허용', koKind: '옷이 사라지지 않음',
      koVest: '{who}에게 게임의 기본 방탄복도 있어요. 게임이 그걸 입혀서 모드 조끼가 벗겨져요.',
      koVestOff: '방탄복 빼기', koVestWill: '{who}: 게임의 방탄복과 방어력이 빠져요. 모드 조끼는 그대로 있어요.', koReviewVest: '{who}: 게임의 방탄복 빼기',
    },
    es: {
      koSafe: '{who}: {n} piezas modificadas se quedan puestas, también cuando recoges gorras o gafas en el juego.',
      koOpen: '{who}: {n} piezas modificadas pueden desaparecer. La próxima gorra o las próximas gafas que recojas en el juego echan una de ellas.',
      koMake: 'Que se queden', koWill: '{who}: {n} piezas modificadas se quedarán puestas.', koLet: 'Permitir gorras nuevas', koLetWill: '{who}: puedes volver a recoger gorras y gafas nuevas.', koUndo: 'Deshacer',
      koTip: 'La rueda de objetos muestra entonces algunas gorras y gafas de más. Déjalas ahí: guardan los sitios. El juego puede decir que tu colección está llena.',
      koReview: '{who}: las piezas modificadas se quedan', koReviewLet: '{who}: gorras y gafas nuevas permitidas otra vez', koKind: 'La ropa se queda',
      koVest: '{who} también tiene el chaleco antibalas del juego. El juego pone ese, y por eso se quita el chaleco modificado.',
      koVestOff: 'Quitar el chaleco antibalas', koVestWill: '{who}: el chaleco antibalas del juego y sus puntos salen. El chaleco modificado se queda.', koReviewVest: '{who}: fuera el chaleco antibalas del juego',
    },
    'pt-BR': {
      koSafe: '{who}: {n} peças modificadas continuam vestidas, mesmo quando você pega chapéus ou óculos no jogo.',
      koOpen: '{who}: {n} peças modificadas podem sumir. O próximo chapéu ou óculos que você pegar no jogo tira uma delas.',
      koMake: 'Fazer ficar', koWill: '{who}: {n} peças modificadas vão continuar vestidas.', koLet: 'Permitir chapéus novos', koLetWill: '{who}: você pode pegar chapéus e óculos novos de novo.', koUndo: 'Desfazer',
      koTip: 'A roda de itens mostra então alguns chapéus e óculos a mais. Deixe-os lá: eles guardam os lugares. O jogo pode dizer que sua coleção está cheia.',
      koReview: '{who}: as peças modificadas ficam', koReviewLet: '{who}: chapéus e óculos novos permitidos de novo', koKind: 'A roupa fica',
      koVest: '{who} também tem o colete à prova de balas do jogo. O jogo coloca esse, e por isso o colete modificado sai.',
      koVestOff: 'Tirar o colete do jogo', koVestWill: '{who}: o colete do jogo e os pontos de blindagem saem. O colete modificado fica.', koReviewVest: '{who}: colete do jogo removido',
    },
    de: {
      koSafe: '{who}: {n} gemoddete Teile bleiben an, auch wenn du im Spiel Hüte oder Brillen aufhebst.',
      koOpen: '{who}: {n} gemoddete Teile können verschwinden. Der nächste Hut oder die nächste Brille, die du im Spiel aufhebst, verdrängt eines davon.',
      koMake: 'Sollen bleiben', koWill: '{who}: {n} gemoddete Teile bleiben an.', koLet: 'Neue Hüte erlauben', koLetWill: '{who}: Du kannst wieder neue Hüte und Brillen aufheben.', koUndo: 'Rückgängig',
      koTip: 'Im Gegenstandsrad stehen dann ein paar Hüte und Brillen mehr. Lass sie dort: Sie halten die Plätze frei. Das Spiel sagt vielleicht, dass deine Sammlung voll ist.',
      koReview: '{who}: gemoddete Teile bleiben an', koReviewLet: '{who}: neue Hüte und Brillen wieder erlaubt', koKind: 'Kleidung bleibt an',
      koVest: '{who} besitzt auch die Schutzweste aus dem Spiel. Das Spiel zieht diese an, deshalb geht die gemoddete Weste ab.',
      koVestOff: 'Schutzweste entfernen', koVestWill: '{who}: Die Schutzweste aus dem Spiel und ihre Panzerung kommen raus. Die gemoddete Weste bleibt.', koReviewVest: '{who}: Schutzweste aus dem Spiel raus',
    },
    fr: {
      koSafe: '{who} : {n} pièces moddées restent, même si vous ramassez des chapeaux ou des lunettes dans le jeu.',
      koOpen: '{who} : {n} pièces moddées peuvent disparaître. Le prochain chapeau ou les prochaines lunettes ramassés dans le jeu en font partir une.',
      koMake: 'Les faire rester', koWill: '{who} : {n} pièces moddées vont rester.', koLet: 'Autoriser de nouveaux chapeaux', koLetWill: '{who} : vous pouvez de nouveau ramasser des chapeaux et des lunettes.', koUndo: 'Annuler',
      koTip: 'La roue d’objets montre alors quelques chapeaux et lunettes de plus. Laissez-les : ils gardent les places. Le jeu peut dire que votre collection est pleine.',
      koReview: '{who} : les pièces moddées restent', koReviewLet: '{who} : nouveaux chapeaux et lunettes de nouveau autorisés', koKind: 'Les vêtements restent',
      koVest: '{who} possède aussi le gilet pare-balles du jeu. Le jeu met celui-là, donc le gilet moddé s’enlève.',
      koVestOff: 'Retirer le gilet du jeu', koVestWill: '{who} : le gilet pare-balles du jeu et ses points d’armure sont retirés. Le gilet moddé reste.', koReviewVest: '{who} : gilet pare-balles du jeu retiré',
    },
    ru: {
      koSafe: '{who}: модифицированные вещи ({n}) останутся, даже если вы подбираете в игре шляпы или очки.',
      koOpen: '{who}: модифицированные вещи ({n}) могут пропасть. Следующая шляпа или очки, которые вы подберёте в игре, вытеснят одну из них.',
      koMake: 'Пусть останутся', koWill: '{who}: модифицированные вещи ({n}) останутся.', koLet: 'Разрешить новые шляпы', koLetWill: '{who}: снова можно подбирать новые шляпы и очки.', koUndo: 'Отменить',
      koTip: 'В колесе предметов тогда видно несколько лишних шляп и очков. Не трогайте их: они держат места. Игра может сказать, что коллекция заполнена.',
      koReview: '{who}: модифицированные вещи останутся', koReviewLet: '{who}: новые шляпы и очки снова разрешены', koKind: 'Одежда не пропадает',
      koVest: '{who}: есть и обычный бронежилет из игры. Игра надевает его, поэтому модифицированный жилет снимается.',
      koVestOff: 'Убрать бронежилет', koVestWill: '{who}: бронежилет из игры и его очки брони уберутся. Модифицированный жилет останется.', koReviewVest: '{who}: без бронежилета из игры',
    },
  };
  for (const [lang, words] of Object.entries(COPY)) if (window.UI_COPY?.[lang]) Object.assign(window.UI_COPY[lang], words);
})();
