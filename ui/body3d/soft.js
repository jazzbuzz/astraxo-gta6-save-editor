// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor (Trial, issue 32): soft shadows for the real figure, as under a big studio lamp. Where two parts touch, the shadow is sharp; the further
// away the part that throws it, the softer it gets. three.js draws the shadow map as always; only how a material reads it is new here.
//   const S = softShadow(THREE)      one for a stage: S.uniforms, and S.GLSL to put behind three's own shadow code in a material
//   S.attach(light)                  the light gets a map with a depth picture that the graphics chip can read softly
const BOX = {wide: 17, high: 21, near: 0.5, far: 27};                                    // what the light sees (decimetres)
const LAMP = 0.24, MOST = 0.3;                                                         // how much softer a shadow gets for each decimetre of distance, and at most
const GLSL = /* glsl */`
#if ! defined( SHADOWMAP_TYPE_VSM ) && defined( USE_SHADOWMAP )
uniform sampler2DShadow uSoft; uniform vec4 uSoftK; uniform vec2 uSoftS;
#define B3_EASE 0.01
#ifdef B3_HAIR
#define B3_LOOK 4
#define B3_TAPS 5
#else
#define B3_LOOK 7
#define B3_TAPS 12
#endif
float b3Soft(sampler2D deep, float k, float bias, vec4 c) {
  vec3 p = c.xyz / c.w; vec2 g = vec2(0.0);
  #if defined( B3_NORMAL )
  vec3 lz = directionalLights[0].direction, lx = normalize(cross(viewMatrix[1].xyz, lz)); float up = dot(B3_NORMAL, lz);                       // how the surface itself lies in the light: it must not shade itself
  g = clamp(vec2(dot(B3_NORMAL, lx), dot(B3_NORMAL, cross(lz, lx))) / max(up, 0.1) * uSoftS, vec2(-2.2), vec2(2.2));                          // (from the smooth normal: from flat triangles the edge of a shadow gets corners)
  #elif ! defined( B3_HAIR )
  vec3 dx = dFdx(p), dy = dFdy(p); float det = dx.x * dy.y - dx.y * dy.x;
  if (abs(det) > 1e-13) g = clamp(vec2(dy.y * dx.z - dx.y * dy.z, dx.x * dy.z - dy.x * dx.z) / det, vec2(-2.2), vec2(2.2));
  #endif
  if (p.x <= 0.0 || p.x >= 1.0 || p.y <= 0.0 || p.y >= 1.0 || p.z >= 1.0) return 1.0;
  p.z += bias; float a = 6.2832 * fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))), n = 0.0, z = 0.0;
  vec2 v = vec2(cos(a), sin(a)); const mat2 turn = mat2(-0.737369, 0.675490, -0.675490, -0.737369);
  for (int i = 0; i < B3_LOOK; i++) {                                                     // is something between here and the lamp, and how far away?
    float r = sqrt((float(i) + 0.5) / float(B3_LOOK)) * uSoftK.w; vec2 o = v * r * uSoftK.xy; v = turn * v;
    float d = unpackRGBAToDepth(textureLod(deep, p.xy + o, 0.0)); if (d < p.z + dot(o, g) - 0.0007 - r * B3_EASE) { n += 1.0; z += d; }   // (skin that only curves up a little beside this point is no shadow)
  }
  if (n < 0.5) return 1.0;
  float w = clamp((p.z - z / n) * uSoftK.z, 0.04, uSoftK.w), s = 0.0;
  for (int i = 0; i < B3_TAPS; i++) { float r = sqrt((float(i) + 0.5) / float(B3_TAPS)) * w; vec2 o = v * r * uSoftK.xy; v = turn * v; s += textureGrad(uSoft, vec3(p.xy + o, p.z + dot(o, g) - r * B3_EASE), vec2(0.0), vec2(0.0)); }   // (one size of picture only: no gradient is asked in the loop)
  return mix(1.0, s / float(B3_TAPS), k);
}
#define getShadow(m, size, k, b, r, c) b3Soft(m, k, b, c)
#endif
`;
export function softShadow(THREE) {
  const uniforms = {uSoft: {value: null}, uSoftK: {value: new THREE.Vector4(1 / BOX.wide, 1 / BOX.high, (BOX.far - BOX.near) * LAMP, MOST)}, uSoftS: {value: new THREE.Vector2(BOX.wide, BOX.high).divideScalar(BOX.far - BOX.near)}};
  const INC = '#include <shadowmap_pars_fragment>';
  return {
    uniforms, GLSL,
    // a material's fragment shader with it (three's own names stay, so the material works with any kind of shadow map)
    into: (code, {hair = false, normal = ''} = {}) => code.replace(INC, `${INC}\n${hair ? '#define B3_HAIR\n' : ''}${normal ? `#define B3_NORMAL ${normal}\n` : ''}${GLSL}`),   // (normal: the material's own smooth normal, seen from the camera)
    attach(light, size = 2048) {
      const s = light.shadow, c = s.camera; if (s.map?.depthTexture) return;
      for (const k of ['map', 'mapPass']) { s[k]?.dispose(); s[k] = null; }
      const d = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.magFilter = d.minFilter = THREE.LinearFilter;
      s.mapSize.set(size, size); s.map = new THREE.WebGLRenderTarget(size, size, {minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture: d}); s.map.texture.name = 'soft shadow';
      Object.assign(c, {left: -BOX.wide / 2, right: BOX.wide / 2, top: BOX.high / 2, bottom: -BOX.high / 2, near: BOX.near, far: BOX.far}); c.updateProjectionMatrix(); uniforms.uSoft.value = d;
    },
    detach(light, box) { const s = light.shadow; for (const k of ['map', 'mapPass']) { s[k]?.dispose(); s[k] = null; } Object.assign(s.camera, box); s.camera.updateProjectionMatrix(); },
  };
}
