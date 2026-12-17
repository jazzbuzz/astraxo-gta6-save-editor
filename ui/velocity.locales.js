'use strict';
// Velocity save service, 2026-12-16: its words in the ten languages of ui/locales.js, added to window.UI_COPY.
// Short and simple. Every language has every key (ui/selftest.cjs).
(() => {
  const LANGS = ['en','zh','zh-TW','ja','ko','es','pt-BR','de','fr','ru'];
  const ROWS = {
    velTitle:['Save service', '存档服务', '存檔服務', 'セーブのサービス', '세이브 서비스', 'Servicio de guardado', 'Serviço do save', 'Speicherdienst', 'Service de sauvegarde', 'Служба сохранений'],
    velGarlic:['GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves', 'GarlicSaves'],
    velVelocity:['Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity', 'Velocity'],
    velReady:['Velocity is selected', '已选择 Velocity', '已選擇 Velocity', 'Velocity を使います', 'Velocity를 사용합니다', 'Velocity está elegido', 'Velocity está escolhido', 'Velocity ist gewählt', 'Velocity est choisi', 'Выбран Velocity'],
    velHint:['Unlock, lock, and pairing keys can use Velocity. GarlicSaves stays available.', '解锁、加锁和配对密钥可以用 Velocity。GarlicSaves 仍可选用。', '解鎖、加鎖和配對金鑰可以用 Velocity。GarlicSaves 仍可選用。', '解除、ロック、ペアリング鍵は Velocity でもできます。GarlicSaves も選べます。', '잠금 해제, 잠금, 페어링 키는 Velocity로도 할 수 있습니다. GarlicSaves도 그대로 있습니다.', 'Desbloquear, bloquear y las claves de emparejado pueden usar Velocity. GarlicSaves sigue disponible.', 'Desbloquear, bloquear e as chaves de pareamento podem usar o Velocity. O GarlicSaves continua disponível.', 'Entsperren, Sperren und Kopplungsschlüssel können Velocity nutzen. GarlicSaves bleibt verfügbar.', 'Déverrouiller, verrouiller et les clés d’association peuvent utiliser Velocity. GarlicSaves reste disponible.', 'Расшифровка, шифрование и ключи сопряжения могут идти через Velocity. GarlicSaves по-прежнему доступен.'],
    velManager:['Manager address (optional)', '管理器地址（可选）', '管理器位址（可選）', 'マネージャーのアドレス（任意）', '관리자 주소(선택)', 'Dirección del administrador (opcional)', 'Endereço do gerenciador (opcional)', 'Manager-Adresse (optional)', 'Adresse du gestionnaire (facultatif)', 'Адрес менеджера (необязательно)'],
    velApi:['API address', 'API 地址', 'API 位址', 'API のアドレス', 'API 주소', 'Dirección de la API', 'Endereço da API', 'API-Adresse', 'Adresse de l’API', 'Адрес API'],
    velSave:['Use this service', '使用这个服务', '使用這個服務', 'このサービスを使う', '이 서비스 사용', 'Usar este servicio', 'Usar este serviço', 'Diesen Dienst nutzen', 'Utiliser ce service', 'Использовать эту службу'],
    velSaved:['Save service saved', '存档服务已保存', '存檔服務已儲存', 'セーブのサービスを保存しました', '세이브 서비스를 저장했습니다', 'Servicio de guardado guardado', 'Serviço do save salvo', 'Speicherdienst gespeichert', 'Service de sauvegarde enregistré', 'Служба сохранений сохранена'],
  };
  const COPY = {};
  for (const lang of LANGS) COPY[lang] = {};
  for (const [key, row] of Object.entries(ROWS)) LANGS.forEach((lang, i) => { COPY[lang][key] = row[i]; });
  for (const [lang, words] of Object.entries(COPY)) if (window.UI_COPY?.[lang]) Object.assign(window.UI_COPY[lang], words);
})();
