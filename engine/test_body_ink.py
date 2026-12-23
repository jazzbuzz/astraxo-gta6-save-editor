# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Tattoos on the Body Editor's figure (ui/body3d/ink.js, 2026-12-16, Trial): the places on the body and the marks in the pictures;
and on the Look builder's (ui/stage3d-ink.js, 2026-12-17, Trial), with a body put together here as the game's model is: metres, its joint names.
What a tattoo looks like on the skin needs a graphics card: that was looked at by eye. Nothing here reads a save.
  python -I -B -X utf8 engine/test_body_ink.py"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
UI = HERE.parent / 'ui' / 'body3d'
passed = failed = 0


def ok(what, good, more=''):
    global passed, failed
    if good:
        passed += 1
    else:
        failed += 1
        print('FAILED', what, str(more)[:400])


JS = r'''
import fs from 'node:fs'; import {pathToFileURL} from 'node:url';
const dir = process.argv[1], {parse, Shape} = await import(pathToFileURL(dir + '/core.js')), {Ink} = await import(pathToFileURL(dir + '/ink.js'));
const b = fs.readFileSync(dir + '/body3d.bin'), data = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
class V4 { set(...v) { this.v = v; } } class Tex { constructor(d) { this.image = {data: d}; } addLayerUpdate() {} dispose() {} }
const T = {DataArrayTexture: Tex, Vector4: V4, BufferAttribute: class {}}, out = {};
for (const who of ['lucia', 'jason']) {
  const ink = new Ink(T, data, id => id), s = new Shape(data, who), top = data.get(who + '.top'), shorts = data.get(who + '.shorts');
  out[who] = {};
  for (const z of ['larm', 'rarm', 'torso', 'back', 'lleg', 'rleg', 'legs', 'head']) out[who][z] = ink.slots(who, z).map(p => ({...p, cloth: Math.max(who === 'lucia' ? top[p.point] : -9999, shorts[p.point]) / 4000, skin: [...s.nor.slice(p.point * 3, p.point * 3 + 3)]}));
  ink.pic = async () => ({bytes: new Uint8Array(192 * 192 * 4), w: 100, h: 100});
  const all = ['larm', 'rarm', 'torso', 'back', 'lleg', 'rleg', 'legs', 'head'].flatMap(z => Array.from({length: 9}, (_, i) => ({id: z + i, zone: z})));
  const a = await ink.set(who, all), n = ink.uniforms.inkN.value; let steps = 0; while (ink.step(1 / 60)) steps++;
  const c = await ink.set(who, all.slice(0, 2)), again = ink.step(1 / 60); out[who].set = {drawn: a.drawn.length, more: a.more.length, all: all.length, n, steps, two: c.drawn.length, again, gone: ink.uniforms.inkN.value, bad: (await ink.set(who, [{id: 'x', zone: 'nowhere'}, {id: 'y', zone: null}]))};
}
// the Look builder's figure: the same two bodies as a model on the stage, with a piece of clothing hanging in it
const {GameInk} = await import(pathToFileURL(dir + '/../stage3d-ink.js'));
class V3 { setFromMatrixPosition(m) { this.v = m.p; return this; } multiplyScalar(k) { this.v = this.v.map(x => x * k); return this; } toArray() { return this.v; } }
const G = {...T, Vector3: V3, BufferAttribute: class { constructor(a, n) { this.array = a; this.n = n; } }}, NAMES = {neck_01: 'SKEL_Neck1', head: 'SKEL_Head', upperarm: 'UpperArm', lowerarm: 'Forearm', hand: 'Hand', thigh: 'Thigh', calf: 'Calf', foot: 'Foot'};
out.game = {};
for (const who of ['lucia', 'jason']) {
  const s = new Shape(data, who), at = a => ({count: a.length / 3, getX: i => a[i * 3], getY: i => a[i * 3 + 1], getZ: i => a[i * 3 + 2]}), own = [];
  const bones = data.bones.map((b, i) => { const [k, side] = NAMES[b] ? [b] : b.split(/_(?=[lr]$)/); return NAMES[k] ? {name: side ? `SKEL_${side.toUpperCase()}_${NAMES[k]}` : NAMES[k], p: data.bodies[who].joint[i].map(x => x / 10)} : null; }).filter(Boolean);
  const mesh = () => ({isSkinnedMesh: true, userData: {sgLayer: 'x'}, children: [], material: {}, skeleton: {bones, boneInverses: bones.map(b => { const m = {p: b.p, clone: () => m, invert: () => m}; return m; })},
    geometry: {attributes: {position: at(s.base.map(x => x / 10)), normal: at(s.nor)}, setAttribute(k, a) { own.push(k); this[k] = a; }}});
  const skin = mesh(), shirt = mesh(), piece = {userData: {}, children: [shirt]}, root = {userData: {}, children: [skin, piece]}, ink = new GameInk(G, id => id);
  ink.wear(root, who, [piece]); ink.wear(root, who, [piece]);
  let bad = ''; try { new GameInk(G, id => id).wear({userData: {}, children: []}, who); } catch (e) { bad = e.message; }
  out.game[who] = {skin: !!skin.geometry.inkAt && !!skin.material.onBeforeCompile, shirt: !!shirt.geometry.inkAt || !!shirt.material.onBeforeCompile, once: own.length, bad, zones: {}};
  for (const z of ['larm', 'rarm', 'torso', 'back', 'lleg', 'rleg', 'legs', 'head']) out.game[who].zones[z] = ink.slots(who, z).map(p => ({c: p.c, n: p.n, skin: [...s.nor.slice(p.point * 3, p.point * 3 + 3)]}));
  // 2026-12-22: both legs and one leg share the places of a leg (before, a tattoo on both legs was drawn on the first one of each leg)
  ink.pic = async () => ({bytes: new Uint8Array(192 * 192 * 4), w: 100, h: 100});
  const legs = [{id: 'b0', zone: 'legs'}, ...Array.from({length: 9}, (_, i) => ({id: 'l' + i, zone: 'lleg'})), {id: 'b1', zone: 'legs'}, {id: 'r0', zone: 'rleg'}, {id: 'a0', zone: 'larm'}];
  const r = await ink.set(who, legs);
  out.game[who].legs = {drawn: r.drawn, more: r.more, at: ink.list.map(x => [x.id, x.zone, x.at.point, x.at.c[0]]), left: ink.slots(who, 'lleg').length, right: ink.slots(who, 'rleg').length};
}
process.stdout.write(JSON.stringify(out));
'''
r = subprocess.run([shutil.which('node'), '--input-type=module', '-e', JS, '--', str(UI)], capture_output=True, text=True, encoding='utf-8', timeout=180)
if r.returncode:
    raise SystemExit('node failed: ' + r.stderr[-2000:])
got = json.loads(r.stdout)
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
for who in ('lucia', 'jason'):
    for zone, least in (('larm', 7), ('rarm', 7), ('torso', 5), ('back', 5), ('lleg', 6), ('rleg', 6), ('legs', 6), ('head', 4)):
        S = got[who][zone]
        ok('%s %s has its places' % (who, zone), len(S) >= least, len(S))
        for i, p in enumerate(S):
            say = '%s %s %d ' % (who, zone, i)
            ok(say + 'its three ways are square to each other', all(abs(dot(p[a], p[b])) < .02 for a, b in (('up', 'n'), ('up', 'right'), ('n', 'right'))) and all(abs(dot(p[a], p[a]) - 1) < .02 for a in ('up', 'n', 'right')), p)
            ok(say + 'is not mirrored', dot(p['right'], [p['up'][1] * p['n'][2] - p['up'][2] * p['n'][1], p['up'][2] * p['n'][0] - p['up'][0] * p['n'][2], p['up'][0] * p['n'][1] - p['up'][1] * p['n'][0]]) > .95)
            ok(say + 'faces out of the body', dot(p['skin'], p['n']) > .6, (p['skin'], p['n']))
            ok(say + 'is upright', p['up'][1] > .5 if zone not in ('larm', 'rarm') else p['up'][1] > .3, p['up'])
            if zone in ('larm', 'lleg', 'rarm', 'rleg'):
                ok(say + 'is on its own side', (p['c'][0] > 0) == (zone[0] == 'l'), p['c'])
            if zone in ('torso', 'back'):
                ok(say + 'is on the right side of the trunk', (p['n'][2] > 0) == (zone == 'torso'), p['n'])
        ok('%s %s: the first place can be seen next to the clothes' % (who, zone), S[0]['cloth'] < -.1, S[0]['cloth'])
    s = got[who]['set']
    ok(who + ' takes 24 at most and says which are left', s['n'] <= 24 and s['drawn'] + s['more'] == s['all'] and s['drawn'] >= 20, s)
    ok(who + ' fades in, and stays when the list gets shorter', 5 < s['steps'] < 40 and s['two'] == s['gone'] == 2 and s['again'] is False, s)
    ok(who + ' a tattoo without a body part is left out, never a fault', s['bad'] == {'drawn': [], 'more': ['x', 'y']}, s['bad'])

for who, g in got['game'].items():
    ok(who + ' (Look builder): the skin takes tattoos, the clothes hanging in the body do not', g['skin'] and not g['shirt'] and g['once'] == 1, g)
    ok(who + ' (Look builder): a body without the known joints is refused, not drawn wrong', 'joints' in g['bad'], g['bad'])
    L = g['legs']
    pts = [x[2] for x in L['at']]
    ok(who + ' (Look builder): no two tattoos on the same place of a leg', len(pts) == len(set(pts)), L['at'])
    ok(who + ' (Look builder): a tattoo on both legs is on the left and on the right leg', sorted(x[3] > 0 for x in L['at'] if x[0] == 'b0') == [False, True], L['at'])
    ok(who + ' (Look builder): one leg is full, the rest is named as not shown, in the order picked', len([x for x in L['at'] if x[3] > 0 and x[1] != 'larm']) == L['left'] and 'b1' in L['more'] and 'r0' in L['drawn'] and 'a0' in L['drawn']
       and L['drawn'] + L['more'] and set(L['drawn']) | set(L['more']) == {'b0', 'b1', 'r0', 'a0'} | {'l%d' % i for i in range(9)} and not set(L['drawn']) & set(L['more']), L)
    ok(who + ' (Look builder): the list keeps the body part picked', {x[0][0]: x[1] for x in L['at']} == {'b': 'legs', 'l': 'lleg', 'r': 'rleg', 'a': 'larm'}, L['at'])
    for zone, S in g['zones'].items():
        ok('%s (Look builder) %s has its places' % (who, zone), len(S) >= (4 if zone == 'head' else 5), len(S))
        for i, p in enumerate(S):
            say = '%s (Look builder) %s %d ' % (who, zone, i)
            ok(say + 'faces out of the body', dot(p['skin'], p['n']) > .6, p)
            if zone in ('larm', 'lleg', 'rarm', 'rleg'):
                ok(say + 'is on its own side', (p['c'][0] > 0) == (zone[0] == 'l'), p['c'])
            if zone in ('torso', 'back'):
                ok(say + 'is on the right side of the trunk', (p['n'][2] > 0) == (zone == 'torso'), p['n'])

src = (UI / 'ink.js').read_text(encoding='utf-8')
pics = json.loads((HERE / 'rims' / 'tattoos.json').read_text(encoding='utf-8'))
for name, n in (('ARROWS', 75), ('DOLLAR', 17), ('YELLOW', 1)):
    ids = re.findall(r'\b[0-9a-f]{8}\b', re.search(r'const %s = new Set\((.*?)\);' % name, src, re.S).group(1))
    ok(name + ': ids of pictures that are there', len(ids) == len(set(ids)) == n and all(i in pics['pics'] and (HERE / 'rims' / 'tattoos' / (i + '.webp')).is_file() for i in ids), len(ids))
ok('each body part of the pictures has places', set(pics['zone'].values()) == {'larm', 'rarm', 'torso', 'back', 'lleg', 'rleg', 'legs', 'head'}, set(pics['zone'].values()))
print('%d passed, %d failed' % (passed, failed))
sys.exit(1 if failed else 0)
