'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 What players call single pieces and people, beside our names (ui/search-words.js finds a piece by them). {code: [words]}: the
// item code (8 hex) of a piece, or the id of a person of the window NPCs (once Character Swap). EVERY word here was written by players in a real post (the
// Discord forum, read 2026-12-14..22) or stands in our notes for that exact code: never guessed. Python reads the same JSON
// (engine/search_words.py), so it stays JSON between the two marks.
// 2026-12-23 c8d69f59 (grey Uniform cap) "police cap": the game's own Story look 54 of Jason (engine/neon/story_looks.json, n 10359) wears exactly
// this cap with the Police duty belt (03b49e0f) and the Police combat boots (cf058940): the police uniform (Jason's "police" found no cap)
window.SearchNames = Object.freeze(JSON.parse(String.raw`/*JSON*/{
  "c3eec7e4": ["chrome hearts pants", "chrome heart pants", "dook's cross-patch jeans", "jeans with crosses"],
  "21bd79fe": ["white-wash cross-patch jeans"],
  "052e6d72": ["grey sagging jeans"],
  "62660514": ["serial killer's glasses", "alvan west's sunglasses"],
  "958612ae": ["kodak chain"],
  "2262edaf": ["s4s chain"],
  "9300b144": ["final chapter gilet prospect", "final chapter vest"],
  "4c172372": ["final chapter gilet enforcer", "final chapter vest"],
  "341c223b": ["police badge"],
  "1aca4373": ["leg holster"],
  "c1bab0e5": ["lucia's holster"],
  "e3ce2685": ["black hazmat"],
  "4e4382a5": ["tac helmet"],
  "e3b5bbc2": ["tactical vest"],
  "95abba1e": ["police vest"],
  "706b681a": ["black pouches"],
  "c47b3fa4": ["black pouch"],
  "d7c598c2": ["black tactical belt"],
  "87cbd03d": ["thigh high socks", "thigh highs"],
  "691c4d61": ["thigh high socks", "thigh highs"],
  "2c561ab7": ["scuba ski"],
  "4c919e47": ["kai's jacket"],
  "35d3d400": ["headband"],
  "7cb47be2": ["long wicks"],
  "133c9add": ["viper's face tattoo", "face tat viper"],
  "99d36c78": ["spider web chest tattoos"],
  "c8d69f59": ["police cap", "police uniform cap"],
  "raina": ["russian gym girl"],
  "joh_hostess": ["jack of hearts hostess"],
  "nastydimez_baelux": ["dimez"]
}/*END*/`.replace(/^\/\*JSON\*\/|\/\*END\*\/$/g, '')));
