// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor: the view of the figure (the camera), without any drawing, so it can be tested in Node.
// The owner (issue 32): "he turns the figure to look at one part, and then the page moves the view away again". So: once the user
// moved the view it is held, and nothing but the user moves it. The page asks with auto, and a held view says no.
//
//   free   the Free view switch: turn all the way, tilt from above and below, zoom to the pointer, move the view; no coasting
//   held   the user chose this view (turned, zoomed, moved, or picked one); reset gives it back to the page
// The figure turns about its own upright line, like on a turntable. ox and oy move the picture sideways and up on the screen, so a
// moved view stays moved while the figure turns, and the camera never ends up inside the body.
// Units: decimetres and radians. x: where a value is now, ...T: where it goes to.
export const DEG = Math.PI / 180;
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const wrapPi = a => Math.atan2(Math.sin(a), Math.cos(a));
// a critically damped spring for one number: s = {x, v}; returns true while it moves
export function spring(s, to, w, dt) {
  const y = s.x - to, j = s.v + w * y, e = Math.exp(-w * dt);
  s.x = to + (y + j * dt) * e; s.v = (s.v - w * j * dt) * e;
  if (Math.abs(s.x - to) < 1e-4 && Math.abs(s.v) < 1e-3) { s.x = to; s.v = 0; return false; }
  return true;
}
export const SIDES = {front: 0, back: 180, left: 90, right: -90};                      // the figure's own left and right
const NEAR = 2.6, BODY = 2, PAN = 3.5, TZ = 0.25, AXES = ['yaw', 'pitch', 'dist', 'ty', 'ox', 'oy'];
const TILT = {guided: [-10 * DEG, 38 * DEG], free: [-60 * DEG, 85 * DEG]}, PER_PX = 0.45 * DEG;

export class View {
  constructor(fov = 22) {
    for (const k of AXES) { this[k] = {x: 0, v: 0}; this[k + 'T'] = 0; }
    this.dist.x = this.distT = 30; this.ty.x = this.tyT = 9;
    this.vel = 0; this.fullDist = 40; this.tall = 17; this.tan = Math.tan(fov * DEG / 2);
    this.free = false; this.held = false; this.reduced = false;
  }
  // ---- small helpers
  jump() { for (const k of AXES) { this[k].x = this[k + 'T']; this[k].v = 0; } this.vel = 0; }       // to where it goes, at once
  settle() { if (this.reduced) this.jump(); }
  // the user takes hold: the view stays exactly as it is on the screen now (a glide still running stops there)
  grab() { for (const k of AXES) { this[k + 'T'] = this[k].x; this[k].v = 0; } this.vel = 0; }
  perPx(h) { return 2 * this.tan * this.real() / (h || 1); }                              // decimetres for one pixel, at the figure
  // how far the camera must be at least: outside the body, or above the head, or below the feet
  least(pitch = this.pitch.x, ty = this.ty.x) {
    const s = Math.sin(pitch), side = BODY / Math.max(0.02, Math.cos(pitch));
    const past = s > 0.02 ? (this.tall + 1 - ty) / s : s < -0.02 ? (ty + 0.6) / -s : Infinity;
    return Math.max(NEAR, Math.min(side, Math.max(0, past)));
  }
  real() { return Math.max(this.dist.x, this.least()); }
  // ---- what the user does
  drag(dx, dy) {                                                                       // turn and tilt by a drag of so many pixels
    this.held = true;
    this.yaw.x -= dx * PER_PX; this.yawT = this.yaw.x; this.yaw.v = 0;
    this.pitch.x = this.pitchT = this.tilted(dy * PER_PX * 0.6); this.pitch.v = 0;
  }
  // switching Free view off never moves a view that is tilted more than the guided view allows: it only cannot go further
  tilted(by) { const [lo, hi] = TILT[this.free ? 'free' : 'guided'], p = this.pitchT; return clamp(p + by, Math.min(lo, p), Math.max(hi, p)); }
  tilt(by) { this.held = true; this.pitchT = this.tilted(by); this.settle(); }
  turn(by) {
    this.held = true; this.vel = 0; this.yawT = this.yaw.x + clamp(this.yawT + by - this.yaw.x, -3 * Math.PI, 3 * Math.PI);   // never more than a turn and a half away
    this.settle();
  }
  shift(right, up, now) {                                                              // the camera goes right and up on the screen (decimetres)
    const c = Math.cos(this.pitchT), at = {ox: this.oxT, oy: this.oyT, ty: this.tyT};
    this.oxT = clamp(this.oxT + right, -PAN, PAN); this.tyT = clamp(this.tyT + up * c, 0, this.tall + 0.5); this.oyT = clamp(this.oyT + up * (1 - c * c), -PAN, PAN);
    if (now) for (const k of ['ox', 'oy', 'ty']) { this[k].x += this[k + 'T'] - at[k]; this[k].v = 0; }
  }
  move(dx, dy, h) { if (!this.free) return false; this.held = true; const k = this.perPx(h); this.shift(-dx * k, dy * k, true); return true; }
  // zoom to a distance; at {x, y, w, h}: the point of the stage under the pointer or between two fingers. now: no glide (two fingers)
  zoom(to, at = null, now = false) {
    this.held = true;
    const was = this.distT, least = this.least(this.pitchT, this.tyT); this.distT = clamp(to, least, Math.max(least, this.fullDist));
    if (this.free) {                                                                   // what is under the pointer stays under it
      if (at) { const k = 2 * this.tan * (was - this.distT) / (at.h || 1); this.shift((at.x - at.w / 2) * k, (at.h / 2 - at.y) * k, now); }
    } else if (at && this.distT < was) {                                               // towards that height on the figure
      const wy = this.ty.x + (1 - 2 * at.y / (at.h || 1)) * this.tan * this.dist.x;
      this.tyT = clamp(this.tyT + (wy - this.tyT) * (1 - this.distT / was) * 1.2, 0.6, this.tall * 0.97);
    } else if (at && this.distT > was) this.tyT += (this.tall * 0.515 - this.tyT) * clamp((this.distT - was) / Math.max(0.01, this.fullDist - was), 0, 1) * 0.9;
    if (now) { this.dist.x = this.distT; this.dist.v = 0; } this.settle();
  }
  side(name) {                                                                         // front, back, left, right: the zoom, height and place stay
    if (!Object.hasOwn(SIDES, name)) return false;
    this.held = true; this.vel = 0; this.yawT = this.yaw.x + wrapPi(SIDES[name] * DEG - this.yaw.x); this.pitchT = 3 * DEG; this.oyT = 0; this.settle(); return true;
  }
  // a named framing {ty, dist, yaw, pitch, full}. auto: the page asks by itself, so never over a view the user chose
  frame(F, {auto = false, now = false} = {}) {
    if (auto && this.held) return false;
    if (!auto) this.held = true;
    this.tyT = F.ty; this.distT = F.dist; this.pitchT = F.pitch; this.yawT = this.yaw.x + wrapPi(F.yaw - this.yaw.x); this.oxT = this.oyT = 0; this.vel = 0;
    if (F.full) this.fullDist = F.full;
    if (now) this.jump(); else this.settle();
    return true;
  }
  // Free view off, after a click on a slider: only as far as needed (the part ends 50 degrees off the camera), nothing when it is in sight
  show({nx, nz, y, behind, out}) {
    if (this.free || !(behind || out)) return false;
    if (behind) { const d = wrapPi(Math.atan2(nx, nz) - this.yaw.x); this.yawT = this.yaw.x + Math.sign(d) * Math.max(0, Math.abs(d) - 50 * DEG); }
    if (out) { this.tyT = clamp(y, 0.6, this.tall * 0.97); this.oxT = this.oyT = 0; }
    this.vel = 0; this.settle(); return true;
  }
  // another stage shape (now), or the other figure (it glides): the distance and height go with the framing, the turn stays
  refit(a, b, now) {
    const k = b.dist / (a.dist || b.dist), t = a.ty > 0.01 ? b.ty / a.ty : 1;
    this.fullDist = b.full; this.distT = clamp(this.distT * k, NEAR, b.full); this.tyT *= t;
    if (now) { this.dist.x = clamp(this.dist.x * k, NEAR, b.full * 1.3); this.ty.x *= t; }
    this.settle();
  }
  // ---- each picture
  step(dt) {
    let busy = false; const w = this.reduced ? 80 : 7.5;
    if (Math.abs(this.vel) > 0.002 && !this.reduced && !this.free) { this.yawT += this.vel * dt; this.vel *= Math.exp(-4.5 * dt); busy = true; } else this.vel = 0;
    for (const k of AXES) if (spring(this[k], this[k + 'T'], w, dt)) busy = true;
    return busy;
  }
  place(cam) {                                                                         // a three.js camera (or anything with position.set and lookAt)
    const y = this.yaw.x, p = this.pitch.x, d = this.real(), sy = Math.sin(y), cy = Math.cos(y), sp = Math.sin(p), cp = Math.cos(p);
    const tx = cy * this.ox.x - sy * sp * this.oy.x, ty = this.ty.x + cp * this.oy.x, tz = TZ - sy * this.ox.x - cy * sp * this.oy.x;
    cam.position.set(tx + sy * cp * d, ty + sp * d, tz + cy * cp * d); cam.lookAt(tx, ty, tz);
  }
  // for tests and for "did it move": where the view is going
  key() { return AXES.map(k => (k === 'yaw' ? wrapPi(this.yawT) : this[k + 'T']).toFixed(4)).join(' '); }
}

// Dots that would lie on each other move apart on the screen, each a little, so every one can be hit: p = [{x, y}], at least gap pixels.
// Gives the shifts [{x, y}]; the same places always give the same shifts, and small moves give small changes
export function spread(p, gap) {
  const o = p.map(() => ({x: 0, y: 0}));
  for (let round = 0; round < 12; round++) {
    let moved = false;
    for (let i = 0; i < p.length; i++) for (let j = i + 1; j < p.length; j++) {
      let x = p[j].x + o[j].x - p[i].x - o[i].x, y = p[j].y + o[j].y - p[i].y - o[i].y, d = Math.hypot(x, y);
      if (d >= gap - 0.01) continue;
      if (d < 0.5) { const a = 2.4 * (i + j); x = Math.cos(a); y = Math.sin(a); d = 1; }
      const k = (gap - Math.min(d, gap)) / 2 / d || gap / 2, ux = x * k, uy = y * k; o[i].x -= ux; o[i].y -= uy; o[j].x += ux; o[j].y += uy; moved = true;
    }
    if (!moved) break;
  }
  return o;
}

// Where the little slider card goes: beside the figure, near its dot, never over the part, the face or the buttons.
// W, H: the stage; w, h: the card; dot {x, y}; fig, face and each of off: {x0, y0, x1, y1}. Gives {x, y}.
export function placeCard({W, H, w, h, dot, fig, face, off = []}) {
  const E = 10, X = x => Math.round(clamp(x, E, Math.max(E, W - w - E))), Y = y => Math.round(clamp(y, E, Math.max(E, H - h - E))), r = clamp(H * 0.1, 44, 90);
  const part = {x0: dot.x - r, y0: dot.y - r, x1: dot.x + r, y1: dot.y + r};
  const over = (x, y, b) => b ? Math.max(0, Math.min(x + w, b.x1) - Math.max(x, b.x0)) * Math.max(0, Math.min(y + h, b.y1) - Math.max(y, b.y0)) / (w * h) : 0;
  const xs = new Set([fig.x1 + 8, fig.x0 - w - 8, dot.x + r + 6, dot.x - r - 6 - w, W, 0, (W - w) / 2].map(X)), ys = new Set([Y(dot.y - h / 2)]);
  for (let k = 0; k <= 24; k++) ys.add(Y(E + (H - h - 2 * E) * k / 24));
  let best = null, cost = Infinity;
  for (const x of xs) for (const y of ys) {                                             // near its dot counts more than a strip of an arm
    let c = over(x, y, part) * 10 + over(x, y, face) * 6 + over(x, y, fig) * 1.2; for (const b of off) c += over(x, y, b) * 12;
    c += 2.5 * Math.hypot(Math.max(x - dot.x, 0, dot.x - x - w), Math.max(y - dot.y, 0, dot.y - y - h)) / H;
    if (c < cost - 1e-6) { cost = c; best = {x, y}; }
  }
  return best;
}
