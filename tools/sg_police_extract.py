# Contains material adapted from Save Garage: Copyright (C) 2026 NotHGM (Save Garage, GPL-3.0, with the
# additional terms in NOTICE-SaveGarage), https://github.com/NotHGM/save-garage
# Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)
# Modified by Astra XO (JazzBuzz), 2026-11 to 2026-12. This is a modified version, not the official Save Garage;
# NotHGM does not make, check or support it. See NOTICE.md.
# Reads Save Garage's engine/garagepolicevariants.py and engine/garagedata.py.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
r"""Make engine\neon\police_variants.json from Save Garage's published police data (0.6.5, the owner's ask 2026-12-06:
"these save garage have all correct source and build, its reliable"). Facts only: model hashes, configuration numbers,
part hashes (the game's own, in its order), which kind of service car, slicktop or not, and what a PS5 showed. Save
Garage's code is never run: the file is read with ast.literal_eval only.

  python -I tools\sg_police_extract.py <save-garage clone folder>

Source (Save Garage 1.51.0, GPL-3.0, NotHGM, https://github.com/NotHGM/save-garage; research data by someasshole, the
TwistIt handoff, and the game's own vehicle data):
  engine/garagepolicevariants.py VARIANTS   the game's police standouts (its "Law & Order" set) and its police and
                                            emergency configurations (carvariations), each: model, configuration number,
                                            kind (police / ambulance / fire), slicktop (no roof light bar part), the
                                            parts with the marker 0x41c9fac3 and any tracker word already left out
Every fact is checked here before it is written: model = joaat(<model name>), a standout's preset = joaat(<preset name>),
a configuration's key = joaat("<model>_emergency_config_<n>"), every part a 32-bit number, no part twice, no marker, no
tracker word, a police slicktop has no roof bar and every other police car has one.
"""
import ast, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'engine'))
from money import joaat  # noqa: E402

M32 = 0xffffffff
MARKER = 0x41c9fac3
TRACKERS = {0xbcd8a25f, 0x3a402c7e, 0x2650b00f, 0x24532939}   # the tracker words and the vehiclemod tracker items


def literal(path, name):
    t = ast.parse(path.read_text(encoding='utf-8'))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == name:
            return ast.literal_eval(n.value)
    raise SystemExit('no %s in %s' % (name, path))


def main(sg):
    sg = Path(sg)
    vs = literal(sg / 'engine' / 'garagepolicevariants.py', 'VARIANTS')
    # engine/garagedata.py MODELS: (name, model hash, the item a row names, ...) per model
    items = {m[1]: m[2] for m in literal(sg / 'engine' / 'garagedata.py', 'MODELS')}
    head = (sg / '.git' / 'HEAD').read_text().strip() if (sg / '.git' / 'HEAD').exists() else ''
    commit = head
    if head.startswith('ref: '):
        ref = sg / '.git' / head[5:]
        commit = ref.read_text().strip() if ref.exists() else head
    out = []
    for v in vs:
        name, cfg, parts = v['model_name'], v['config'], list(v['parts'])
        why = None
        if joaat(name) != v['model']:
            why = 'model hash'
        elif v['preset'] is not None and (joaat(v['preset_name']) != v['preset'] or v['key'] != v['preset']):
            why = 'preset hash'
        elif v['preset'] is None and v['key'] != joaat('%s_emergency_config_%d' % (name, cfg)):
            why = 'config key'
        elif not parts or not all(type(p) is int and 0 < p <= M32 for p in parts) or len(set(parts)) != len(parts):
            why = 'parts'
        elif items.get(v['model']) != joaat('vehiclespec_%s_base_spec_item' % name):
            why = 'model item'                         # the item a row names: Save Garage's, = the game's own name
        elif MARKER in parts or set(parts) & TRACKERS:
            why = 'marker or tracker left in'
        elif v['kind'] not in ('police', 'ambulance', 'fire') or type(cfg) is not int or not 0 <= cfg < 256:
            why = 'kind or config'
        elif (v['kind'] == 'police' and bool(v['slicktop']) == bool(v['roof_bar'])) or (v['kind'] != 'police' and v['slicktop']):
            why = 'slicktop and roof bar disagree'      # slicktop: police cars only (the Ambulance has no roof bar)
        if why:
            raise SystemExit('%s (%s %d): %s' % (v.get('label'), name, cfg, why))
        out.append({'key': '%08x' % v['key'], 'model': v['model'], 'model_id': name, 'item': items[v['model']],
                    'spec': joaat(name + '_base_spec'), 'config': cfg, 'kind': v['kind'],
                    'slicktop': bool(v['slicktop']), 'roof_bar': list(v['roof_bar']),
                    # a standout is named in the game's own text; a configuration only by its model and number
                    'standout': v['label'] if v['preset'] is not None else None,
                    'preset_name': v['preset_name'] if v['preset'] is not None else None,
                    'ps5': 'savegarage' if v.get('ps5') == 'savegarage' else None,
                    'left_out': sorted(n for n, _ in v['stripped']), 'parts': parts})
    data = {'_meta': {
        'generator': 'tools/sg_police_extract.py',
        'source': {'name': 'Save Garage', 'version': '1.51.0', 'commit': commit, 'by': 'NotHGM', 'licence': 'GPL-3.0',
                   'url': 'https://github.com/NotHGM/save-garage', 'files': ['engine/garagepolicevariants.py (VARIANTS)', 'engine/garagedata.py (MODELS: the item)'],
                   'research': 'someasshole (the TwistIt handoff) and the game\'s own vehicle data'},
        'what': 'Facts only (hashes, configuration numbers, part lists, PS5 results); no Save Garage code or text.',
        'how': 'Written as a police look: the model\'s normal spec, item and class with these parts, OriginalPresets 0, '
               'a serial of its own; never the police spec (Neon Tide\'s PS5 test: no fuel, no mods) and never a '
               'tracker. ps5 "savegarage": added by Save Garage to a garage spot on its owner\'s PS5 (5 Dec 2026), '
               'delivered and working; the phone list here is not PS5-tested for them yet.'},
        'variants': out}
    dst = ROOT / 'engine' / 'neon' / 'police_variants.json'
    dst.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
    print('wrote %s: %d configurations (%d PS5-tested upstream)' % (dst, len(out), sum(1 for x in out if x['ps5'])))


if __name__ == '__main__':
    main(sys.argv[1])
