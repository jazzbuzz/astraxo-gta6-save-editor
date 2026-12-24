// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Astra XO by JazzBuzz, GPL-3.0
// Checks for faults found by trying the Look builder like a user (2026-12-22, helper LIVE), so they can't come back:  node ui/look-builder.live.test.cjs
'use strict';
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, 'look-builder.js'), 'utf8');
let ok = 0, bad = 0;
const check = (c, what) => { if (c) ok++; else { bad++; console.log('FAIL', what); } };

// 1. the 18+ word list hid Jason's "Skinny Thong Flip Flops" (no picture in the Shoes box, no Copy code, not on the shelf)
// 2026-12-24 the owner's rule: bras, bikinis and underwear are clothes like the others; thongs, G-strings and lingerie only while the 18+ switch is on; bare pieces never
let on = false;
const ADULT = new Function('adultOn', /  const ADULT_NEVER = .*;/.exec(src)[0] + /  const ADULT = Object\.freeze\(.*\);/.exec(src)[0] + ' return ADULT;')(() => on);
for (const x of ['Skinny Thong Flip Flops (Olive Digital Camo)', 'Wedge Buckle Thong Sandals (Cream Leather)']) check(!ADULT.test(x), 'shoes are not 18+: ' + x);
const LACE = ['Thong Underwear', 'Thong', 'Tied Thong Bikini Bottoms (Teal Glitter)', 'G-String', 'Lingerie set'];
for (const x of LACE) check(ADULT.test(x), 'behind the 18+ switch: ' + x);
for (const x of ['Lace Bra', 'Bikini Top (Red)', 'Boxers', 'Swimsuit']) check(!ADULT.test(x), 'clothes like the others: ' + x);
on = true;
for (const x of LACE) check(!ADULT.test(x), 'shown with the switch on: ' + x);
for (const x of ['Pasties', 'Naked body', 'Nude', 'Topless']) check(ADULT.test(x), 'never, with the switch on too: ' + x);

// 2. the Rings box with Andrea's clothes showed denim shorts: our pictures of ring models (pic/g/rings*) are the hips and a hand
{ const a = src.indexOf('  const RING = '), b = src.indexOf('\n  }', src.indexOf('function wearPic', a)) + 4;
  const window = {NpcWearArt:{pics:{'335d8185':'npcwear/lucia-335d8185.webp'}}}, WHO_KEY = ['lucia', 'jason'], CREDIT = 'x';
  const box = (k, item) => JSON.stringify(item), h = {picBox:box, sgPic:()=>false};
  const wearPic = new Function('window', 'WHO_KEY', 'CREDIT', src.slice(a, b) + '\nreturn wearPic;')(window, WHO_KEY, CREDIT);
  const ring = wearPic(h, 0, {slot:'259c49af'}, {id:'335d8185', pic:'ringsassort_fr1_006'}), other = wearPic(h, 0, {slot:'259c49af'}, {id:'12345678', pic:'ringssignet_fr1_001'});
  check(ring.includes('npcwear/lucia-335d8185.webp') && !ring.includes('ringsassort'), 'a ring with its own picture shows the ring alone');
  check(other === '', 'a ring without one gets no hips picture (its 3D model or the icon instead)');
  check(wearPic(h, 0, {slot:'a94cdcc3'}, {id:'4f04ec27', pic:'necklacebead_fr1_000'}).includes('necklacebead_fr1_000'), 'other pieces keep their picture'); }

console.log(`look-builder.live: ${ok} passed, ${bad} failed`);
process.exit(bad ? 1 : 0);
