// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Lite mode (ui/lite.js, 2026-12-25): its words in the ten languages of ui/locales.js, added to window.UI_COPY, so the page reads them with t().
(() => {
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
  const ROWS = {
    liteName:['Lite mode', '轻量模式', '輕量模式', '軽量モード', '저사양 모드', 'Modo ligero', 'Modo leve', 'Lite-Modus', 'Mode léger', 'Облегчённый режим'],
    liteNote:['For slower PCs: no animations, simple look, lighter 3D', '适合较慢的电脑：没有动画，简洁外观，更轻的 3D', '適合較慢的電腦：沒有動畫，簡潔外觀，更輕的 3D', '遅いPC向け：アニメーションなし、シンプルな見た目、軽い3D', '느린 PC용: 애니메이션 없음, 간단한 화면, 가벼운 3D', 'Para PC lentos: sin animaciones, aspecto sencillo, 3D más ligero', 'Para PCs mais lentos: sem animações, visual simples, 3D mais leve', 'Für langsamere PCs: keine Animationen, schlichtes Aussehen, leichteres 3D', 'Pour les PC plus lents : sans animations, affichage simple, 3D allégée', 'Для слабых ПК: без анимаций, простой вид, облегчённое 3D'],
    liteAsk:['Is your PC slow?', '你的电脑比较慢吗？', '你的電腦比較慢嗎？', 'PCの動作が遅いですか？', 'PC가 느린가요?', '¿Tu PC va lento?', 'Seu PC é lento?', 'Ist dein PC langsam?', 'Votre PC est lent ?', 'Ваш ПК работает медленно?'],
    liteAskNote:['Lite mode has no animations and opens faster on slow PCs. The 3D figure and your outfits stay the same. Switch it any time in the left menu.', '轻量模式没有动画，在较慢的电脑上打开更快。3D 人物和你的套装保持不变。随时可以在左侧菜单里切换。', '輕量模式沒有動畫，在較慢的電腦上開得更快。3D 人物和你的套裝保持不變。隨時可以在左側選單裡切換。', '軽量モードはアニメーションがなく、遅いPCでも速く開きます。3Dの人形と衣装はそのままです。左のメニューでいつでも切り替えられます。', '저사양 모드는 애니메이션이 없고 느린 PC에서 더 빨리 열려요. 3D 모형과 의상은 그대로예요. 왼쪽 메뉴에서 언제든 바꿀 수 있어요.', 'El modo ligero no tiene animaciones y se abre más rápido en PC lentos. La figura 3D y tus conjuntos siguen igual. Cámbialo cuando quieras en el menú izquierdo.', 'O modo leve não tem animações e abre mais rápido em PCs lentos. A figura 3D e as suas roupas continuam iguais. Mude quando quiser no menu à esquerda.', 'Der Lite-Modus hat keine Animationen und öffnet auf langsamen PCs schneller. Die 3D-Figur und deine Outfits bleiben gleich. Umschalten geht jederzeit im linken Menü.', 'Le mode léger n’a pas d’animations et s’ouvre plus vite sur les PC lents. La figurine 3D et vos tenues restent les mêmes. Changez-le quand vous voulez dans le menu de gauche.', 'В облегчённом режиме нет анимаций, и на слабых ПК программа открывается быстрее. 3D-фигура и ваши наряды остаются прежними. Переключить можно в любой момент в меню слева.'],
    liteTurnOn:['Turn on Lite mode', '打开轻量模式', '開啟輕量模式', '軽量モードをオンにする', '저사양 모드 켜기', 'Activar modo ligero', 'Ativar modo leve', 'Lite-Modus einschalten', 'Activer le mode léger', 'Включить облегчённый режим'],
    liteTurnOff:['Turn off Lite mode', '关闭轻量模式', '關閉輕量模式', '軽量モードをオフにする', '저사양 모드 끄기', 'Desactivar modo ligero', 'Desativar modo leve', 'Lite-Modus ausschalten', 'Désactiver le mode léger', 'Выключить облегчённый режим'],
    liteOn:['On', '开', '開', 'オン', '켜짐', 'Sí', 'Sim', 'An', 'Oui', 'Вкл.'],
    liteOff:['Off', '关', '關', 'オフ', '꺼짐', 'No', 'Não', 'Aus', 'Non', 'Выкл.'],
  };
  for (const [key, row] of Object.entries(ROWS)) LANGS.forEach((l, i) => { if (window.UI_COPY?.[l]) window.UI_COPY[l][key] = row[i]; });
})();
