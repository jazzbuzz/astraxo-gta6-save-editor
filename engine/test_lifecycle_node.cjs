// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// engine/test_lifecycle.py T5: starts the fake engine the way Astra XO starts the editor (loader/src/lib/ps5.js:167),
// waits until the test says go, then exits. Windows then ends the engine through Node's job, and the helpers with it.
const { spawn } = require('child_process');
const fs = require('fs');
const [python, script, cfg, go] = process.argv.slice(2);
const engine = spawn(python, ['-I', script, '--fake-engine', cfg], { stdio: 'ignore', windowsHide: true, detached: false });
engine.on('exit', () => process.exit(3));              // the engine must still run when Node exits
const t0 = Date.now();
setInterval(() => {
  if (fs.existsSync(go)) process.exit(0);
  if (Date.now() - t0 > 60000) process.exit(2);
}, 25);
