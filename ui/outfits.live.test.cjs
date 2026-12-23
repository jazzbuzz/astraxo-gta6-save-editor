// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Astra XO by JazzBuzz, GPL-3.0
// Checks for faults found by trying the Outfits page like a user (2026-12-22, helper LIVE), so they can't come back:  node ui/outfits.live.test.cjs
'use strict';
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, 'outfits.js'), 'utf8');
let ok = 0, bad = 0;
const check = (c, what) => { if (c) ok++; else { bad++; console.log('FAIL', what); } };
// LIVE F1: the 18+ word list kept two shoes off the page; the underwear stays behind the 18+ switch
const ADULT = eval(/const ADULT = (\/.*\/i);/.exec(src)[1]);
for (const x of ['Skinny Thong Flip Flops (Olive Digital Camo)', 'Wedge Buckle Thong Sandals (Cream Leather)']) check(!ADULT.test(x), 'shoes are shown: ' + x);
for (const x of ['Thong Underwear', 'Thong', 'Tied Thong Bikini Bottoms (Teal Glitter)', 'G-String', 'Lingerie set', 'Boxers']) check(ADULT.test(x), 'still behind the 18+ switch: ' + x);
console.log(`outfits.live: ${ok} passed, ${bad} failed`);
process.exit(bad ? 1 : 0);
