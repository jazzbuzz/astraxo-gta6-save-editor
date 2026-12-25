'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// ui/selftest.cjs in parts, side by side (2026-12-23: one after the other its checks take half an hour, and the build waits for them).
//   node tools/page_parts.cjs <tree> <how many at once>
// The same file and the same checks: every "await xChecks();" of its main() runs in a process of its own, and one more part is main() without those lines (the
// scenarios in ten languages and what is written between them). Nothing is left out: a part counts only when it came to its end, printed so, and ended with 0.
// Prints what ui/selftest.cjs prints, in its order; the first lines are the parts that failed. Exit 0: every part passed; 1: not.
const fs = require('fs'), os = require('os'), path = require('path'), Module = require('module'), {spawn} = require('child_process');
const tree = path.resolve(process.argv[2] || '.'), file = path.join(tree, 'ui', 'selftest.cjs'), DONE = 'PART DONE ';
const src = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n'), HEAD = '\nasync function main() {\n', at = src.indexOf(HEAD) + HEAD.length, end = src.indexOf('\n}\n', at) + 1;
if (at < HEAD.length || end <= at) { console.log('main() of ui/selftest.cjs was not found'); process.exit(1); }
const body = src.slice(at, end), CALL = /^  await (\w+)\(\);.*$/gm, names = [...body.matchAll(CALL)].map(m=>m[1]), REST = '(the rest of main)';
if (names.length < 20 || new Set(names).size !== names.length) { console.log('the checks of ui/selftest.cjs could not be read: ' + names.length); process.exit(1); }

if (process.argv[3] === '--part') {        // one part, in a process of its own
  const name = process.argv[4], own = name === REST ? body.replace(CALL, '') : `  await null;\n  await ${name}();\n`;
  if (name !== REST && !names.includes(name)) { console.log('no such check: ' + name); process.exit(1); }
  const m = new Module(file, null); m.filename = file; m.paths = Module._nodeModulePaths(path.dirname(file)); process.argv[1] = file; process.argv.length = 2;
  m._compile(src.slice(0, at) + own + `  console.log(${JSON.stringify(DONE)} + ${JSON.stringify(name)} + ' ' + assertions);\n` + src.slice(end), file);
} else {
  const n = Math.max(1, Math.min(Number(process.argv[3]) || 4, os.cpus().length)), all = [REST, ...names], out = new Map(), t0 = Date.now(), LIMIT = 15;
  // the long ones first, so the last one does not run alone at the end
  const LONG = ['outfitStudioChecks', 'roundThreeChecks', 'lookBuilderAtOnceChecks', 'undoLimitChecks', 'characterStudioChecks', 'studioFaceChecks', 'catalogChecks', 'charactersChecks', REST];
  const todo = [...LONG.filter(x=>all.includes(x)), ...all.filter(x=>!LONG.includes(x))];
  const run = name => new Promise(ok=>{ const t = Date.now(), p = spawn(process.execPath, [__filename, tree, '--part', name], {cwd:process.cwd(), windowsHide:true}); let s = '';
    p.stdout.on('data', d=>{ s += d; }); p.stderr.on('data', d=>{ s += d; });
    const late = setTimeout(()=>{ s += `\nstopped: not at its end after ${LIMIT} minutes\n`; p.kill(); }, LIMIT * 60000); p.on('close', ()=>clearTimeout(late));      // (2026-12-24: one part that never ends held up a whole run)
    p.on('error', e=>{ out.set(name, {ok:false, s:String(e), n:0, t:0}); ok(); });
    p.on('close', code=>{ const m = new RegExp('^' + DONE.replace(/ /g, '\\x20') + '.* (\\d+)$', 'm').exec(s); out.set(name, {ok:code === 0 && !!m, code, s, n:m ? Number(m[1]) : 0, t:Math.round((Date.now() - t) / 1000)}); ok(); }); });
  const lane = async () => { while (todo.length) await run(todo.shift()); };
  Promise.all(Array.from({length:n}, lane)).then(()=>{
    const bad = all.filter(x=>!out.get(x)?.ok), sum = all.reduce((a, x)=>a + (out.get(x)?.n || 0), 0), lines = s => s.split(/\r?\n/).filter(l=>l.trim() && !l.startsWith(DONE));
    for (const x of bad) { const o = out.get(x); console.log(`FAILED: ${x} (ended with ${o?.code}): ` + lines(o?.s || '').filter(l=>!l.startsWith('PASS')).slice(0, 6).join(' | ').slice(0, 1500)); }
    for (const x of names) for (const l of lines(out.get(x).s)) if (out.get(x).ok) console.log(l);
    for (const l of lines(out.get(REST).s)) console.log(l.replace(/(; )\d+( assertions\.)/, '$1' + sum + '$2'));
    console.log(`${all.length - bad.length} of ${all.length} parts passed, ${n} at once, ${Math.round((Date.now() - t0) / 1000)} s; the longest: ` + [...out].sort((a, b)=>b[1].t - a[1].t).slice(0, 3).map(([k, o])=>`${k} ${o.t} s`).join(', '));
    process.exitCode = bad.length || out.size !== all.length ? 1 : 0;
  });
}
