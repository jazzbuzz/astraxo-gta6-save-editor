// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Astra XO by JazzBuzz, GPL-3.0
// The worker of ui/stage3d-body.js (2026-12-22): how the points of each mesh on the stage lie on the skin of the Body Editor's body (lieOn) takes
// a moment per mesh; done here, the page never waits. Messages: {op: 'skin', who, S} once a body; {op: 'tie', id, who, mesh} -> {id, t} or {id, error}.
import {tie} from './stage3d-body-core.js';

const skins = new Map();
globalThis.onmessage = ({data: m}) => {
  try {
    if (m.op === 'skin') { skins.set(m.who, m.S); return; }
    if (m.op === 'tie') {
      const S = skins.get(m.who); if (!S) throw new Error('no skin');
      const t = tie(S, m.mesh), bufs = new Set(); for (const v of Object.values(t)) if (ArrayBuffer.isView(v)) bufs.add(v.buffer);
      globalThis.postMessage({id: m.id, t}, [...bufs]);
    }
  } catch (e) { globalThis.postMessage({id: m.id, error: String(e?.message || e)}); }
};
