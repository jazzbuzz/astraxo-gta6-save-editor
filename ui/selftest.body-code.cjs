'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-24 For whom a pasted body is (ui/body-code.js whom, known, whose). Called from ui/selftest.any-piece.cjs (part anyPieceChecks) with its
// check(); alone: node ui/selftest.body-code.cjs. The table and the game's bodies are the demo's (ui/mock.js CH_BODY: the engine's own, as sent).
// The rule above all: never a guess from the numbers. Only the code, strong words of the message, or a body we know say it.
const fs = require('node:fs');
const path = require('node:path');

module.exports = function bodyCodeChecks({check}) {
  const B = require('./body-code.js'), mock = fs.readFileSync(path.join(__dirname, 'mock.js'), 'utf8'), D = JSON.parse(/const CH_BODY = (\{.*\});/.exec(mock)[1]);
  const T = D.sliders, P = [0, 1].map(n=>D.presets.filter(p=>p.inv === n));
  const OWNER = 'SGBODY1-2aa94b1d.0a1e6220.530fa87a.8418f394.e0b6a8d3.f10db4ee.effbd5b5.e48058f0.d760c515.49683ef3.b74d436f.46370feb.cd69fc43.4cd94fab.66a13844.14d7cb92.951ec607.62f1a97c.e0ca00f5.715e8f1f.917f47d3.e50b1137.e619434a.8dcf88df';
  const own = B.read(OWNER, T);

  // ---- whom: the words of the message
  const W = {0:['Lucia body', 'my lucía', 'female', 'for women', "women's", 'womens fit', 'a lady', 'mujeres', 'cuerpo femenino', 'para mulher', 'corpo feminino', 'Frauen', 'weiblicher Körper', 'femme', 'corps féminin',
    'Люсия', 'Лусия', 'женское тело', 'для женщин', '露西亚', '露西娅', '卢西亚', '盧西亞', '露西亞', 'ルシア', '루시아', '女性', '여성', '여자', '여캐'],
    1:['Jason body', 'male', 'mens', "men's", 'for men', 'masculino', 'para hombre', 'de hombre', 'homem', 'homens', 'männlich', 'Männer', 'homme', 'hommes', 'masculin', 'Джейсон', 'Джейсона', 'мужское', 'для мужчин',
    '杰森', '傑森', 'ジェイソン', '제이슨', '男', '남성', '남자', '남캐']};
  const bad = [];
  for (const n of [0, 1]) for (const x of W[n]) { if (B.whom(x + ': ' + OWNER, OWNER) !== n) bad.push(x); if (B.whom(OWNER + ' ' + x, OWNER) !== n) bad.push(x + ' (after)'); }
  check(!bad.length, `Body code: ${W[0].length + W[1].length} strong words in ten languages say for whom, before or after the code`, bad.join(' | '));
  const none = ['he', 'she', 'his', 'her', 'him', 'man', 'guy', 'bro', 'girl', 'boy', 'hombre', 'Mann', 'ein Mann', 'el hombre', 'él', 'ella', 'er', 'sie', 'il', 'elle', 'он', 'она', '彼女', '彼', '他', '她', '그녀',
    'my body', 'thick', 'muscle', 'big chest', 'menu', 'mention', 'Lucian', 'Jasonic', 'femaleness'.slice(0, 3), 'formal', 'mens'.slice(0, 3), 'amen', 'Ladyfinger'];
  const said = none.filter(x=>B.whom(x + ' ' + OWNER, OWNER) !== null);
  check(!said.length, 'Body code: pronouns, “man”, “guy”, “bro”, “girl”, “hombre” or “Mann” alone and other words say nothing', said.join(' | '));
  check(B.whom('female ' + OWNER, OWNER) === 0 && B.whom('females ' + OWNER, OWNER) === 0 && B.whom('Female body ' + OWNER, OWNER) === 0, 'Body code: “female” never counts as “male”');
  check(B.whom('Jason and Lucia ' + OWNER, OWNER) === null && B.whom('for men and women ' + OWNER, OWNER) === null && B.whom('男女 ' + OWNER, OWNER) === null, 'Body code: both of them named: nobody');
  const two = `Lucia: XO1-L-ABCD-EFGH\nand this one ${OWNER} enjoy`;
  check(B.whom(two, OWNER) === null, 'Body code: the words before another code are that code’s, not this one’s', B.whom(two, OWNER));
  check(B.whom(`XO1-L-ABCD-EFGH ${OWNER} for Jason`, OWNER) === 1 && B.whom(`${OWNER} for Jason XO1-L-ABCD-EFGH`, OWNER) === null && B.whom(`for Lucia ${OWNER} for Jason`, OWNER) === 0,
    'Body code: the words after it count only when no other code follows, and only when the words before say nothing');
  check(B.whom(OWNER, OWNER) === null && B.whom('', OWNER) === null && B.whom(null, OWNER) === null && B.whom('male', '') === null, 'Body code: no words, no code: nobody');
  check(B.whom('my build for jason: ' + OWNER.replace('SGBODY1-', 'SGBODY1-'), '') === 1, 'Body code: without the code given, the first body code of the text');

  // ---- known: the game's bodies, the players', nearly the same
  const shapeOf = p => Object.fromEntries(Object.entries(p.shape).filter(([, k])=>k)), sliderN = p => Object.keys(shapeOf(p)).length;
  const wrong = [];
  for (const n of [0, 1]) for (const p of P[n]) { const k = B.known(shapeOf(p), T, P); if (sliderN(p) < 4) { if (k) wrong.push('small: ' + p.name); continue; }
    if (!k || k.who !== n || k.why !== 'game') wrong.push(p.name + ' -> ' + JSON.stringify(k)); }
  check(!wrong.length && P[0].length > 40 && P[1].length > 40, `Body code: every body of the game (${P[0].length} Lucia, ${P[1].length} Jason) is known as one of hers or his, never the other’s`, wrong.slice(0, 4).join(' | '));
  // (the line "nearly the same": two different bodies of the game are never 90 % equal, so a near one is never another body)
  let most = 0;
  const all = [0, 1].flatMap(n=>P[n].map(p=>shapeOf(p)));
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) { const a = all[i], b = all[j], keys = new Set([...Object.keys(a), ...Object.keys(b)]), eq = [...keys].filter(l=>a[l] === b[l]).length;
    if (eq !== keys.size) most = Math.max(most, eq / keys.size); }
  check(most < 0.9, `Body code: two different bodies of the game are at most ${Math.round(most * 100)} % equal (the line for “nearly the same” is 90 %)`);
  const pl = B.PLAYERS.map(c=>B.read(c, T));
  check(B.PLAYERS.length === 11 && pl.every(r=>!r.error && (r.who === 0 || r.who === 1) && B.count(r.shape) >= 12) && pl.filter(r=>r.who === 0).length === 3 && pl.filter(r=>r.who === 1).length === 8 && Object.isFrozen(B.PLAYERS),
    'Body code: the players’ list: 11 frozen codes of ours, each with its person inside (3 Lucia, 8 Jason)', pl.map(r=>r.error || r.who).join());
  const pk = pl.map(r=>B.known(r.shape, T, P));
  check(pk.every((k, i)=>k && k.who === pl[i].who && (k.why === 'players' ? k.name === pl[i].name : k.why === 'game')), 'Body code: each of them is known, for its own person', JSON.stringify(pk));
  check(!own.error && B.count(own.shape) === 24 && JSON.stringify(B.known(own.shape, T, P)) === JSON.stringify({who:1, name:'YN', why:'players'}), 'Body code: the owner’s pasted SGBODY1 code is Jason’s “YN” (its 24 sliders in another order)', JSON.stringify(B.known(own.shape, T, P)));
  const kit = (id, a) => T.find(s=>s.id === id).opts.find(o=>Math.abs(o[0] - a) < 1e-9)?.[1];
  const changed = (shape, k) => { const out = {...shape}; for (const id of Object.keys(out).slice(0, k)) { const s = T.find(x=>x.id === id), o = s.opts.find(y=>y[1] !== out[id]); out[id] = o[1]; } return out; };
  check(JSON.stringify(B.known(changed(own.shape, 1), T, P)) === JSON.stringify({who:1, name:'YN', why:'near'}) && B.known(changed(own.shape, 3), T, P) === null,
    'Body code: one slider of 24 changed: “nearly the same as YN”; three changed: not known');
  check(B.known({c3f0ff7d:kit('c3f0ff7d', 1), e52a2d00:kit('e52a2d00', 1), '1f4b44fb':kit('1f4b44fb', 1)}, T, P) === null, 'Body code: fewer than 4 sliders are never “known”');

  // ---- whose: the order, and no guess from the numbers
  const O = {table:T, presets:P};
  check(JSON.stringify(B.whose(own, OWNER, OWNER, O)) === JSON.stringify({who:1, why:'players', name:'YN'}), 'Body code: the owner’s code alone: for Jason, we know it as “YN”');
  check(JSON.stringify(B.whose(own, 'Lucia: ' + OWNER, OWNER, O)) === JSON.stringify({who:0, why:'text', name:'YN'}), 'Body code: the message’s words come before a body we know');
  const xo = B.read(B.PLAYERS[0], T);
  check(B.whose(xo, 'for Jason ' + B.PLAYERS[0], B.PLAYERS[0], O).who === 0 && B.whose(xo, 'for Jason ' + B.PLAYERS[0], B.PLAYERS[0], O).why === 'code', 'Body code: what our own code says comes first of all');
  // a body nobody knows, very curvy or very muscular: nobody (no slider belongs to one of them)
  const big = Object.fromEntries(T.filter(s=>/^(Chest|Butt|Hip|Breasts|Thigh)/.test(s.name)).map(s=>[s.id, s.opts.at(-1)[1]]));
  const strong = Object.fromEntries(T.filter(s=>/^Muscle: /.test(s.name)).map(s=>[s.id, s.opts.at(-1)[1]]));
  const r1 = {kind:'sg', who:null, shape:big}, r2 = {kind:'sg', who:null, shape:strong};
  check(JSON.stringify(B.whose(r1, 'SGBODY1-x', 'SGBODY1-x', O)) === JSON.stringify({who:null, why:'', name:''}) && B.whose(r2, 'look at this ' + 'SGBODY1-x', 'SGBODY1-x', O).who === null,
    'Body code: a body nobody knows (all curves up, all muscles up) is for nobody: never a guess from the numbers');
  check(B.whose({error:'bad'}, 'male SGBODY1-zz', 'SGBODY1-zz', O).who === 1 && B.whose({error:'bad'}, 'male', '', O).who === null && B.whose(null, '', '', O).who === null, 'Body code: a body that can’t be read still takes the words about it; words with no code, or nothing at all: nobody');
};

if (require.main === module) {
  let n = 0, bad = 0;
  module.exports({check:(ok, name, more)=>{ n++; if (!ok) { bad++; console.log('FAIL ' + name + (more !== undefined ? ' :: ' + String(more).slice(0, 400) : '')); } else console.log('PASS ' + name); }});
  console.log(`${n - bad} of ${n} passed`); process.exitCode = bad ? 1 : 0;
}
