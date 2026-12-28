// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-28 THE CLOTHS OF THE CUSTOMS ON THE 3D FIGURE (ui/npc-custom.js): leopard, plaid, tie-dye, flowers, sequins. The game weaves a cloth from a colour and up to five small
// pictures laid side by side again and again on the piece's second map (one unit of it is some metres of cloth), and it does so for each part of the piece by itself: the body, the
// sleeves, the trims. Which part a point belongs to stands on the point (the green of _COLOR0: 2, 6, 10 ... 30 = part 0 ... 7; engine/moreshapes.py keeps it for these shapes).
// How each cloth looks and its pictures (/pic/cl/<picture>.webp) are another maker's, used with his written permission (NOTICE.md says whose).
//   lay(THREE, obj, word)      'c12': the piece in that cloth -> true when it could be drawn (else it keeps the plain colour it has)
// Each look becomes one picture of the piece's own stretch of the map; the points of a part get a material of their own with it.
(() => {
  'use strict';
  const PICTURE = h => `pic/cl/${h}.webp`, HEX16 = /^[0-9a-f]{16}$/, KEEP = 14, PART = 0.194;      // (PART: a shape without a second map: about so much of its first one)
  const rgb = s => [0, 2, 4].map(i => parseInt(String(s).slice(i, i + 2), 16) || 0);
  const canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

  const images = new Map();
  function image(h) {
    if (!HEX16.test(h)) return Promise.resolve(null);
    let p = images.get(h); if (p) return p;
    p = new Promise(done => { const i = new Image(); i.onload = () => done(i); i.onerror = () => { images.delete(h); done(null); }; i.src = PICTURE(h); });
    images.set(h, p); if (images.size > 80) images.delete(images.keys().next().value);
    return p;
  }
  // one layer as a picture with its cover. A grey picture lies in its ink; one in its own colours keeps them, and its three signal colours (green, orange, blue) stand for inks.
  // A picture twice as high as it is wide has its cover in the lower half
  function tile(img, ink, strong, want) {
    const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height, tall = H === 2 * W, w = Math.max(4, Math.min(W, Math.round(want)));
    const c = canvas(w, w), x = c.getContext('2d', {willReadFrequently: true}); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, W, tall ? W : H, 0, 0, w, w);
    const top = x.getImageData(0, 0, w, w), p = top.data; let low = null;
    if (tall) { x.clearRect(0, 0, w, w); x.drawImage(img, 0, W, W, W, 0, 0, w, w); low = x.getImageData(0, 0, w, w).data; }
    if (typeof ink === 'string') {
      const k = rgb(ink), m = low || p, s = Math.max(0, Math.min(1, Number(strong)));
      for (let i = 0; i < p.length; i += 4) { const a = (m[i] + m[i + 1] + m[i + 2]) / 3 * s; p[i] = k[0]; p[i + 1] = k[1]; p[i + 2] = k[2]; p[i + 3] = a; }
    } else {
      const has = Array.isArray(ink) && ink.some(Boolean), k = has ? [[0, 128, 0], [255, 128, 0], [0, 128, 255]].map((d, i) => (ink[i] ? rgb(ink[i]) : d)) : null;
      for (let i = 0; i < p.length; i += 4) {
        const r = p[i], g = p[i + 1], b = p[i + 2];
        if (has && Math.abs(g - 128) < 40 && Math.min(r, b) < 60) {
          const w2 = r / 255, w3 = b / 255, w1 = Math.max(0, 1 - w2 - w3), s = Math.max(0.01, w1 + w2 + w3);
          for (let j = 0; j < 3; j++) p[i + j] = (w1 * k[0][j] + w2 * k[1][j] + w3 * k[2][j]) / s;
        }
        p[i + 3] = low ? (low[i] + low[i + 1] + low[i + 2]) / 3 : 255;
      }
    }
    x.putImageData(top, 0, 0);
    return c;
  }
  // the matrix that lays a picture w points wide on the canvas: a point (u, v) of the map shows the point (a u + c v + e, b u + d v + f) of the picture;
  // the canvas shows the stretch box = [u0, v0, wide, high] of the map in side x side points
  function matrix([a, b, c, d, e, f], w, box, side) {
    const det = a * d - b * c, kx = side / box[2], ky = side / box[3]; if (!(Math.abs(det) > 1e-9)) return null;
    return [kx * d / (det * w), -ky * b / (det * w), -kx * c / (det * w), ky * a / (det * w), kx * ((c * f - d * e) / det - box[0]), ky * ((b * e - a * f) / det - box[1])];
  }
  async function bake(look, pics, box, side) {
    const c = canvas(side, side), x = c.getContext('2d'); x.fillStyle = '#' + look[0]; x.fillRect(0, 0, side, side);
    const layers = look.slice(1), imgs = await Promise.all(layers.map(l => (l.length === 9 ? image(pics[l[0]]) : null)));
    layers.forEach((l, i) => {
      if (l.length === 2) { x.globalAlpha = Math.max(0, Math.min(1, Number(l[1]))); x.fillStyle = '#' + l[0]; x.fillRect(0, 0, side, side); x.globalAlpha = 1; return; }
      const img = imgs[i]; if (!img) return;
      const t = l.slice(1, 7), wide = side / (box[2] * Math.max(0.001, Math.hypot(t[0], t[1]))), art = tile(img, l[7], l[8], wide * 1.25), m = matrix(t, art.width, box, side); if (!m) return;
      const q = x.createPattern(art, 'repeat'); if (!q) return;
      q.setTransform(new DOMMatrix(m)); x.fillStyle = q; x.fillRect(0, 0, side, side);
    });
    return c;
  }
  const made = new Map();                            // look + stretch -> {tex, worn}; the ones worn stay, of the others the last few
  async function texture(THREE, look, pics, box, side) {
    const key = JSON.stringify([look, box.map(n => +n.toFixed(4)), side]); let m = made.get(key);
    if (m) { made.delete(key); made.set(key, m); await m.wait; return m; }
    m = {tex: null, worn: 0, wait: null};
    m.wait = bake(look, pics, box, side).then(c => {
      const t = new THREE.CanvasTexture(c); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.channel = 1; t.anisotropy = 8;
      t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
      t.repeat.set(1 / box[2], 1 / box[3]); t.offset.set(-box[0] / box[2], -box[1] / box[3]); m.tex = t;
    }, () => { made.delete(key); });
    made.set(key, m); await m.wait;
    if (made.size > KEEP) for (const [k, y] of made) { if (made.size <= KEEP) break; if (!y.worn && y.tex && y !== m) { made.delete(k); y.tex.dispose(); } }
    return m;
  }
  const partOf = (mark, i, k) => { const z = (Math.round(mark.getY(i) * k) - 2) / 4; return z >= 0 && z < 8 && Number.isInteger(z) ? z : 0; };
  async function lay(THREE, obj, word) {
    let W = null; try { W = window.NpcCustom?.weave?.(word); } catch { /* no customs */ } if (!W || !obj) return false;
    const meshes = [], names = W.parts.map(l => JSON.stringify(l)), looks = [...new Set(names)], box = [Infinity, Infinity, -Infinity, -Infinity];
    obj.traverse(o => {
      if (!o.isMesh || o.isLineSegments2 || !o.geometry?.getAttribute('position')) return; const mats = [].concat(o.material || []);
      if (!mats.length || mats.some(m => !m?.color || /skin|_head$|eye|hair/.test(String(m.userData?.shader_name || '')))) return;
      const g = o.geometry; let uv = g.getAttribute('uv1') || g.getAttribute('uv2');
      if (!uv) { const first = g.getAttribute('uv'); if (!first) return; const a = new Float32Array(first.count * 2); for (let i = 0; i < first.count; i++) { a[i * 2] = first.getX(i) * PART; a[i * 2 + 1] = first.getY(i) * PART; } uv = new THREE.BufferAttribute(a, 2); }
      if (!g.getAttribute('uv1')) g.setAttribute('uv1', uv);
      for (let i = 0; i < uv.count; i++) { const u = uv.getX(i), v = uv.getY(i); if (u < box[0]) box[0] = u; if (v < box[1]) box[1] = v; if (u > box[2]) box[2] = u; if (v > box[3]) box[3] = v; }
      meshes.push(o);
    });
    if (!meshes.length || !(box[2] > box[0]) || !(box[3] > box[1])) return false;
    const wide = Math.min(4, Math.max(box[2] - box[0], box[3] - box[1]) * 1.02), at = [box[0] - wide * 0.005, box[1] - wide * 0.005, wide, wide];
    // the points of each look, so that the one that covers most is the sharpest
    const used = new Map();
    for (const o of meshes) {
      const g = o.geometry, mark = g.getAttribute('_color0'), k = mark?.normalized ? 255 : 1, n = g.getAttribute('position').count, z = new Uint8Array(n);
      for (let i = 0; i < n; i++) { const l = looks.indexOf(names[mark && mark.itemSize > 1 ? partOf(mark, i, k) : 0]); z[i] = l; used.set(l, (used.get(l) || 0) + 1); }
      o.userData.s3dLooks = z;
    }
    const order = [...used].sort((a, b) => b[1] - a[1]).map(x => x[0]), tex = new Map();
    await Promise.all(order.map(async (l, i) => { const m = await texture(THREE, JSON.parse(looks[l]), W.pics, at, i ? 1024 : 2048); if (m?.tex) tex.set(l, m); }));
    let on = false;
    for (const o of meshes) {
      const g = o.geometry, z = o.userData.s3dLooks, src = [].concat(o.material)[0]; delete o.userData.s3dLooks;
      const n = g.index ? g.index.count : z.length, by = new Map();
      for (let i = 0; i + 2 < n; i += 3) { const v = g.index ? [g.index.getX(i), g.index.getX(i + 1), g.index.getX(i + 2)] : [i, i + 1, i + 2], l = z[v[0]] === z[v[1]] || z[v[0]] === z[v[2]] ? z[v[0]] : z[v[1]]; if (!by.has(l)) by.set(l, []); by.get(l).push(...v); }
      const all = new (z.length > 65535 ? Uint32Array : Uint16Array)(n - n % 3); let k = 0; g.clearGroups();
      const list = [...by].map(([l, v], i) => { all.set(v, k); g.addGroup(k, v.length, i); k += v.length; return l; });
      g.setIndex(new THREE.BufferAttribute(all, 1));
      const mats = list.map(l => { const m = src.clone(), t = tex.get(l); m.userData = Object.assign({}, src.userData); m.name = src.name; m.vertexColors = false;
        if (t) { m.map = t.tex; m.color.setRGB(1, 1, 1); t.worn++; m.addEventListener('dispose', () => { t.worn--; }); on = true; } else m.color.set('#' + JSON.parse(looks[l])[0]);
        m.userData.sgBase = m.color.clone(); m.userData.s3dCloth = word; m.needsUpdate = true; return m; });
      for (const m of new Set([].concat(o.material))) m.dispose();
      o.material = mats.length === 1 ? mats[0] : mats; if (mats.length === 1) g.clearGroups();
    }
    return on;
  }
  window.Stage3DCloth = Object.freeze({lay, _t: {matrix, tile, bake, partOf, made: () => made.size}});
})();
