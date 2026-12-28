// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-25 THE PRINTS ON THE CLOTHES OF THE 3D FIGURE (the owner: "make them draw exactly", "exactly the same color and same fitting"): letters, logos, crosses, patches, tie-dye, camouflage, stains.
// The game keeps a print apart from the cloth: some pictures, each with its place on one of the piece's two maps, and the colours of its inks. The list and the pictures: GET
// /api/stage3d/more/prints and /pic/pr/<picture>.webp (tools/print_pictures.py; the credit: NOTICE.md). Without them a printed piece is plain, as before.
//   ready()                  the list, asked for once -> true / false
//   key(id8)                 what is printed on a piece, as a word ('' nothing): two colours of a shirt with other prints are not the same picture
//   lay(THREE, obj, id8)     draws it: each map of the piece gets ONE sheet with all its pictures on it, and the piece's materials lay that sheet over their cloth
(() => {
  'use strict';
  const LIST = '/api/stage3d/more/prints', PICTURE = h => `/pic/pr/${h}.webp`, SIDE = 1024, FEW = 256, KEEP = 24, ID8 = /^[0-9a-f]{8}$/;
  let doc = null, asked = null;
  function ready() {
    asked ||= fetch(LIST, {headers: {'X-Stage3D': '1'}, credentials: 'same-origin', cache: 'no-store'}).then(r => (r.ok ? r.json() : null)).then(d => {
      if (d && Array.isArray(d.pictures) && Array.isArray(d.inks) && d.items && typeof d.items === 'object') doc = d;
      return !!doc;
    }).catch(() => { setTimeout(() => { if (!doc) asked = null; }, 15000); return false; });
    return asked;
  }
  const own = id => (Object.prototype.hasOwnProperty.call(doc.items, id) ? doc.items[id] : null), mixed = new Map();
  // 2026-12-28 a custom (ui/npc-custom.js) carries the prints of one or two other pieces
  function custom(id) {
    let kits = null; try { kits = window.NpcCustom?.prints?.(id); } catch { /* (no customs) */ } if (!kits?.length) return null;
    const k = kits.join('+'); if (!mixed.has(k)) mixed.set(k, kits.flatMap(x => own(x) || [])); const L = mixed.get(k); return L.length ? L : null;
  }
  const of = id8 => { const id = String(id8 || '').toLowerCase(); return doc && ID8.test(id) ? own(id) || custom(id) : null; };
  const words = new WeakMap();
  function key(id8) { const L = of(id8); if (!L) return ''; let w = words.get(L); if (!w) words.set(L, w = L.map(x => x.join(',')).join('/')); return w; }

  const pictures = new Map();                       // picture -> its promise, the ones asked for last
  function picture(n) {
    const h = doc.pictures[n];
    let p = pictures.get(h);
    if (p) { pictures.delete(h); pictures.set(h, p); return p; }
    p = new Promise(done => { const i = new Image(); i.onload = () => done(i); i.onerror = () => { pictures.delete(h); done(null); }; i.src = PICTURE(h); });      // (one that does not come: the others are drawn)
    pictures.set(h, p);
    if (pictures.size > KEEP * 2) pictures.delete(pictures.keys().next().value);
    return p;
  }
  // a print in inks: its picture says how much of each of three inks lies at a point (green: the first, red: the second, blue: the third)
  function dyed(img, inks) {
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(img, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height), p = d.data, k = inks.split(',').map(s => [0, 2, 4].map(i => parseInt(s.slice(i, i + 2), 16) || 0)); while (k.length < 3) k.push(k[0]);
    for (let i = 0; i < p.length; i += 4) {
      const r = p[i], g = p[i + 1], b = p[i + 2], sum = r + g + b; if (!p[i + 3]) continue;
      if (!sum) { p[i] = p[i + 1] = p[i + 2] = 0; continue; }
      for (let c3 = 0; c3 < 3; c3++) p[i + c3] = (g * k[0][c3] + r * k[1][c3] + b * k[2][c3]) / sum;
    }
    x.putImageData(d, 0, 0);
    return c;
  }
  // the pictures of one map on one sheet, in their order. A layer [map, picture, a, b, c, d, e, f, strength, inks]: the point (u, v) of the map shows the point
  // (a u + c v + e, b u + d v + f) of the picture; so the sheet is as large as the corners of all of them, turned back onto the map
  async function sheet(THREE, layers) {
    const L = layers.map(x => { const [, n, a, b, c, d, e, f, s, ink] = x, det = a * d - b * c; if (!(Math.abs(det) > 1e-9)) return null;
      const at = (x0, y0) => [(d * (x0 - e) - c * (y0 - f)) / det, (a * (y0 - f) - b * (x0 - e)) / det]; return {n, a, b, c, d, e, f, det, s, ink, at: [at(0, 0), at(1, 0), at(0, 1), at(1, 1)]}; }).filter(Boolean);
    if (!L.length) return null;
    const imgs = await Promise.all(L.map(l => picture(l.n)));
    if (!imgs.some(Boolean)) return null;
    const us = L.flatMap(l => l.at.map(p => p[0])), vs = L.flatMap(l => l.at.map(p => p[1])), u0 = Math.min(...us), v0 = Math.min(...vs), w = Math.max(...us) - u0, h = Math.max(...vs) - v0;
    if (!(w > 0 && h > 0)) return null;
    let fine = 0; L.forEach((l, i) => { if (imgs[i]) fine = Math.max(fine, Math.max(imgs[i].naturalWidth, imgs[i].naturalHeight) * Math.sqrt(Math.abs(l.det))); });      // points for one unit of the map, as sharp as the sharpest picture
    const k = Math.min(Math.max(fine, FEW / Math.max(w, h)), SIDE / Math.max(w, h)), c = document.createElement('canvas'); c.width = Math.max(2, Math.ceil(w * k)); c.height = Math.max(2, Math.ceil(h * k));
    const x = c.getContext('2d'); x.imageSmoothingQuality = 'high';
    L.forEach((l, i) => {
      const img = imgs[i]; if (!img) return;
      const art = l.ink >= 0 && doc.inks[l.ink] ? dyed(img, doc.inks[l.ink]) : img, W = art.naturalWidth || art.width, H = art.naturalHeight || art.height, O = l.at[0];
      x.setTransform(k * l.d / (l.det * W), -k * l.b / (l.det * W), -k * l.c / (l.det * H), k * l.a / (l.det * H), k * (O[0] - u0), k * (O[1] - v0));
      x.globalAlpha = Math.max(0, Math.min(1, l.s)); x.drawImage(art, 0, 0);
    });
    const t = new THREE.CanvasTexture(c);
    t.flipY = false; t.premultiplyAlpha = true; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8;
    return {t, box: new THREE.Vector4(u0, v0, 1 / w, 1 / h)};
  }
  const made = new Map();                           // key + map -> its sheet (a promise); the ones worn stay, of the others the last few
  function sheetOf(THREE, id8, map) {
    const name = map + '|' + key(id8); let m = made.get(name);
    if (m) { made.delete(name); made.set(name, m); return m; }
    m = {worn: 0, sheet: null, wait: null};
    m.wait = sheet(THREE, of(id8).filter(l => l[0] === map)).then(s => { m.sheet = s; if (!s) made.delete(name); return m; }, () => { made.delete(name); return m; });
    made.set(name, m);
    if (made.size > KEEP) for (const [k, x] of made) { if (made.size <= KEEP) break; if (!x.worn && x.sheet && x !== m) { made.delete(k); x.sheet.t.dispose(); } }
    return m;
  }
  const uvOf = (g, map) => (map ? ['uv1', 'uv2'] : ['uv']).find(n => g.getAttribute(n)) || '';
  // over the cloth's own colour, under the light: what the sheet covers is print. Its colours are plain sRGB, made light here
  // (bare: the piece has parts no print lies on, a belt over tie-dyed trousers: ui/stage3d-parts.js marks their points)
  function onto(m, map, attr, s, bare) {
    const n = 's3dPr' + map, before = m.onBeforeCompile, key0 = m.customProgramCacheKey;
    m.onBeforeCompile = (sh, r) => {
      if (before) before.call(m, sh, r);
      sh.uniforms[n + 'T'] = {value: s.t}; sh.uniforms[n + 'B'] = {value: s.box};
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\n${attr === 'uv' ? '' : `#ifndef USE_${attr.toUpperCase()}\nattribute vec2 ${attr};\n#endif\n`}uniform vec4 ${n}B;\nvarying vec2 v${n};${bare ? `\n#ifndef S3D_BARE\n#define S3D_BARE\nattribute float s3dBare;\nvarying float vS3dBare;\n#endif` : ''}`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>\nv${n} = (${attr} - ${n}B.xy) * ${n}B.zw;${bare ? '\nvS3dBare = s3dBare;' : ''}`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform sampler2D ${n}T;\nvarying vec2 v${n};${bare ? '\n#ifndef S3D_BARE\n#define S3D_BARE\nvarying float vS3dBare;\n#endif' : ''}`)
        .replace('#include <color_fragment>', `#include <color_fragment>\n{ vec4 q = texture2D(${n}T, v${n}); vec2 in0 = step(vec2(0.0), v${n}) * step(v${n}, vec2(1.0)); float a = q.a * in0.x * in0.y${bare ? ' * (1.0 - step(0.5, vS3dBare))' : ''};
  if (a > 0.002) { vec3 c = q.rgb / max(q.a, 0.0001); c = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, step(c, vec3(0.04045))); diffuseColor.rgb = mix(diffuseColor.rgb, c, a); } }`);
    };
    m.customProgramCacheKey = () => (key0 ? key0.call(m) : '') + '|s3d-print' + map + attr + (bare ? 'b' : '');
    m.needsUpdate = true;
  }
  async function lay(THREE, obj, id8) {
    if (!obj || !(await ready())) return false;
    const L = of(id8); if (!L) return false;
    let on = false;
    for (const map of [0, 1]) {
      if (!L.some(l => l[0] === map)) continue;
      const m = sheetOf(THREE, id8, map); m.worn++; await m.wait;
      let used = 0;
      if (m.sheet) obj.traverse(o => {
        if (!o.isMesh || o.isLineSegments2 || !o.geometry) return;
        const attr = uvOf(o.geometry, map); if (!attr) return;
        for (const mat of [].concat(o.material || [])) {
          const tag = 's3dPrint' + map; if (!mat || mat.userData[tag] || /skin|_head$|eye/.test(String(mat.userData.shader_name || ''))) continue;      // (a print lies on cloth, never on the skin or the glass of a piece)
          mat.userData[tag] = key(id8); onto(mat, map, attr, m.sheet, !!o.geometry.getAttribute('s3dBare')); used++; m.worn++; mat.addEventListener('dispose', () => { m.worn--; });
        }
      });
      m.worn--; if (used) on = true;
    }
    return on;
  }
  window.Stage3DPrints = Object.freeze({ready, key, lay, has: id8 => !!of(id8), _t: {of, sheet, dyed, made: () => made.size, doc: () => doc, give: d => { doc = d; asked = Promise.resolve(!!d); }}});
})();
