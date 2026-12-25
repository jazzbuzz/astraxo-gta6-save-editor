// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-25 EVERY PART OF A PIECE IN ITS OWN COLOUR (the owner: "Draw them exactly"): the white sole and the laces of a shoe, a belt and its buckle, the collar, the front of a cap,
// the lenses of glasses. The figure drew a piece in one colour. A shape of the game says on each of its points which part it belongs to (the green of _COLOR0; the engine keeps it for
// the shapes of this list), and the list says each part's colour, read from the game's own photo of the piece (tools/part_colours.py). GET /api/stage3d/more/parts
//   ready()                    the list, asked for once -> true / false (without it a piece has one colour, as before)
//   of(id8, model)             the colours of a piece as a word, 'part:rrggbb,...' ('' none): the piece's own ones, else those every piece of this shape has; a '!' after a part: no print lies on it
//   paint(THREE, obj, word)    puts them on the points of the piece -> true when a part was found
(() => {
  'use strict';
  const LIST = '/api/stage3d/more/parts', ID8 = /^[0-9a-f]{8}$/, ONE = /^(\d{1,3})(!?):([0-9a-f]{6})$/, LEAST = 1 / 512;
  let doc = null, asked = null;
  function ready() {
    asked ||= fetch(LIST, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'}).then(r => (r.ok ? r.json() : null)).then(d => {
      if (d && d.items && typeof d.items === 'object' && d.shapes && typeof d.shapes === 'object') doc = d;
      return !!doc;
    }).catch(() => { setTimeout(() => { if (!doc) asked = null; }, 15000); return false; });
    return asked;
  }
  const own = (o, k) => (Object.prototype.hasOwnProperty.call(o, k) && typeof o[k] === 'string' ? o[k] : '');
  // (kin: a few pieces have quite another shape in another way of wearing, a boot of another make: its parts are not those of the photo)
  const kin = m => String(m || '').replace(/^player_story\d+_\d+_/, '').split('_').slice(0, 3).join('_');
  function of(id8, model) {
    if (!doc) return '';
    const id = String(id8 || '').toLowerCase(), odd = doc.odd ? own(doc.odd, id) : '';
    return (odd && odd.split(',').includes(kin(model)) ? '' : own(doc.items, id)) || own(doc.shapes, String(model || ''));
  }
  function read(THREE, word) {
    const M = new Map();
    for (const x of String(word || '').split(',')) { const m = ONE.exec(x); if (m) M.set(Number(m[1]), {c: new THREE.Color('#' + m[3]), bare: !!m[2]}); }
    return M;
  }
  function paint(THREE, obj, word) {
    const M = read(THREE, word); if (!obj || !M.size) return false;
    let on = false;
    obj.traverse(o => {
      if (!o.isMesh || o.isLineSegments2 || !o.geometry) return;
      const g = o.geometry, mark = g.getAttribute('_color0'), mats = [].concat(o.material || []);
      if (!mark || mark.itemSize < 2 || !mats.length || mats.some(m => !m || !m.color || m.map || m.vertexColors || /skin|_head$|eye|hair/.test(String((m.userData && m.userData.shader_name) || '')))) return;      // (a piece with a picture of its own has its parts in it)
      const n = mark.count, k = mark.normalized ? 255 : 1, C = new Float32Array(n * 3).fill(1), base = mats[0].color; let bare = null, any = false;
      for (const m of mats) { m.color.setRGB(Math.max(m.color.r, LEAST), Math.max(m.color.g, LEAST), Math.max(m.color.b, LEAST)); if (m.userData) m.userData.sgBase = m.color.clone(); }      // (a part's colour is told as so many times the cloth's: none of it may be nought)
      for (let i = 0; i < n; i++) {
        const e = M.get(Math.round(mark.getY(i) * k)); if (!e) continue;
        any = true; C[i * 3] = e.c.r / base.r; C[i * 3 + 1] = e.c.g / base.g; C[i * 3 + 2] = e.c.b / base.b;
        if (e.bare) (bare ||= new Float32Array(n))[i] = 1;
      }
      if (!any) return;
      g.setAttribute('color', new THREE.BufferAttribute(C, 3)); if (bare) g.setAttribute('s3dBare', new THREE.BufferAttribute(bare, 1));
      for (const m of mats) { m.vertexColors = true; m.needsUpdate = true; }
      on = true;
    });
    return on;
  }
  window.Stage3DParts = Object.freeze({ready, of, paint, _t: {read, doc: () => doc, give: d => { doc = d; asked = Promise.resolve(!!d); }}});
})();
