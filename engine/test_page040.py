# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Offline test of the 0.4.0 catalog page prototype (ui-040): the page rules on its files, and its mock data and pictures
against engine\\neon, engine\\unlocks.json, the engine modules of the other 0.4.0 topics and real saves. No PS5, no
network, no port: it reads ui-040, engine\\neon, engine\\unlocks.json, ui\\styles.css, notes\\page.md and the save copies in
testdata\\page, and writes nothing (every save edit is made in memory and thrown away).

  python engine/test_page040.py

1. page rules, by text as ui\\selftest.cjs checks them: no img element in the page or its scripts; no url(, @import or
   web address in the page or its stylesheets; at most one setTimeout and no setInterval; no fetch, no XMLHttpRequest;
   no role=switch; no 'customer'; styles.css is ui\\styles.css unchanged; picBox draws the item's own picture stem and only
   with its credit; no stylesheet rule (media queries included) hides, dims, recolours or re-cases the credit label
2. mock-040.js holds exactly mock-040.json, and engine\\page040_mock.py builds the same data again from engine\\neon
3. the phone list: every phone object has the engine's fields; each real-save scene is exactly what
   neon_vehicles.phone_state gives on that save copy (testdata\\page); made-up scenes follow the engine's room rule; every
   why, 41 rows, and 40 rows / 19 cars under both rules are there
4. vehicles: names, makers, classes, groups, picture stems and credit labels are vehicles.json's; the trial reason is the
   engine's (neon_vehicles.trial), sent for owned cars too; garage is the Garage copies index (neon_vehicles.catalog)
5. pictures: each one shown is its own item's file (stem), a byte-for-byte copy of engine\\neon\\pictures (RIFF/WEBP,
   decodes, never resized), under that file's own credit, with its CREDITS.txt row; nothing else is in ui-040\\pic
6. weapons, per character: names, kinds, kit source (neon_weapons.kit_for), today's gun row, parts with their seen flags,
   finishes (paid-edition left out) with the MOCK owned / worn ones, kitOk
7. saved outfits per character (body sets as neon_outfits.BODY_SETS) and the worn-outfit flag
8. clothing: every piece is keyed by its wardrobe_list index: below first[who] the index holds that very item in
   unlocks.json wardrobe[who] (what money._add_wardrobe takes), from there on the garments.json garment
   neon_outfits.items_for gives; a real money.patch on a save copy adds exactly the picked pieces' items
9. the page script knows every chip key the data uses
10. the pictures stay private: ui-040 ignores itself for git, no picture sits in this topic's other folders, and the notes
   carry the merge rule for E
"""
import hashlib, io, json, os, re, sys, time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import money
import page040_mock as pm

sys.stdout.reconfigure(errors='replace')
W = HERE.parent
UI040, UI, NEON, SAVES = W / 'ui-040', W / 'ui', HERE / 'neon', W / 'testdata' / 'page'
if os.environ.get('PAGE040_UI'):              # another copy of the page folder, for a mutation check
    UI040 = Path(os.environ['PAGE040_UI'])
PASSED, FAILED = [], []
T0 = time.monotonic()
MASK = 0xffffffff


def check(ok, name, detail=''):
    (PASSED if ok else FAILED).append(name)
    if not ok:
        print('    FAIL', name, ('-- ' + str(detail)[:600]) if detail != '' else '', flush=True)


def text(p):
    return p.read_text(encoding='utf-8')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def module(name):
    """Another 0.4.0 topic's engine module (the contract the page is checked against); None, with a FAIL, if it does not load."""
    try:
        return __import__(name)
    except Exception as e:      # noqa: BLE001 - the module is being worked on by its own topic
        check(False, '%s loads' % name, repr(e))
        return None


print('1. page rules', flush=True)
html, css_new, css_old, js = (text(UI040 / n) for n in ('index.html', 'catalog-040.css', 'styles.css', 'catalog-040.js'))
mock_js = text(UI040 / 'mock-040.js')
scripts = {'catalog-040.js': js, 'mock-040.js': mock_js}
sheets = {'catalog-040.css': css_new, 'styles.css': css_old}
check('<img' not in html.lower(), '1 no <img in index.html')
for n, s in scripts.items():
    check('<img' not in s.lower(), '1 no <img in %s' % n)
for n, s in list(sheets.items()) + [('index.html', html)]:
    check('url(' not in s.lower(), '1 no url( in %s' % n)
    check('@import' not in s.lower(), '1 no @import in %s' % n)
    check('http' not in s.lower(), '1 no web address (http) in %s' % n)
for n, s in scripts.items():
    check('http' not in s.lower(), '1 no web address (http) in %s' % n, re.findall(r'.{30}http.{30}', s)[:2])
all_js = js + mock_js + ''.join(re.findall(r'<script>(.*?)</script>', html, re.S))
check(all_js.count('setTimeout') <= 1, '1 at most one setTimeout in the page', all_js.count('setTimeout'))
check(all_js.count('setInterval') == 0, '1 no setInterval in the prototype')
check('fetch(' not in all_js and 'XMLHttpRequest' not in all_js and 'WebSocket' not in all_js, '1 nothing fetched: no fetch, XMLHttpRequest or WebSocket')
check(not re.search(r'role\s*=\s*["\']?switch', html + js), '1 no role=switch')
check(re.findall(r'<script[^>]*src="([^"]+)"', html) == ['mock-040.js', 'catalog-040.js'], '1 the page loads only its own two scripts')
check(re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="([^"]+)"', html) == ['styles.css', 'catalog-040.css'], '1 the page loads only its own two stylesheets')
check(sha(UI040 / 'styles.css') == sha(UI / 'styles.css'), '1 ui-040/styles.css is ui/styles.css unchanged')
check(sha(UI040 / 'astraxo-mark.png') == sha(UI / 'astraxo-mark.png'), '1 ui-040/astraxo-mark.png is ui/astraxo-mark.png unchanged')
words = [p for p in UI040.rglob('*') if p.suffix in ('.html', '.css', '.js', '.json', '.txt', '.md')]
words += [p for p in (W / 'notes').glob('page*.md')] + [HERE / 'page040_mock.py', HERE / 'page040_dom.cjs', HERE / 'test_page040_dom.py']
bad = [p.name for p in words if p.is_file() and re.search(r'\bcustomers?\b', text(p), re.I)]
check(not bad, '1 the word is user, never customer', bad)
check('<image href="${esc(href)}"' in js and js.count('<image ') == 2, '1 one function draws every picture (picBox), and the brand mark is the only other image',
      js.count('<image '))
m = re.search(r'function picBox\(.*?\n  }\n', js, re.S)
box = m.group(0) if m else ''
check('class="pic-credit"' in box and 'const credit = href' in box, '1 picBox writes the credit button whenever it writes a picture')
check("item.pic && item.credit ?" in box and 'pic/${kind}/${item.pic}.webp' in box,
      '1 picBox draws the item\'s own picture stem (item.pic, as the engine sends it), and only when the item has its credit')
check('const isTrial = c => !!c.trial && !c.owned' in js and '!isTrial(c))' in js and 'CARS.filter(isTrial)' in js
      and "(isTrial(c) ? trialTag(c.trial) : '')" in js and 'const carTrial = c => isTrial(c)' in js and '!c.trial)' not in js,
      '1 one trial rule (isTrial: trial and not owned) for the badge, the count, Hide trials and the trial picks')
check('PHONE.listed' not in js and 'phone.listed' not in js, '1 the page reads the engine\'s phone object as it is (no made-up "listed")')
check(r"replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ')" in js and 'a-z0-9' not in js,
      '1 search keeps the letters and digits of every script (\\p{L} \\p{N}), not only a-z0-9')


def css_rules(css):
    """(selector, declarations, where) for every rule of a stylesheet, those inside @media / @container / @supports too."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out, i, stack = [], 0, []
    buf = ''
    while i < len(css):
        c = css[i]
        if c == '{':
            head = buf.strip()
            buf = ''
            if head.startswith('@'):
                stack.append(head)
            else:
                j = css.index('}', i)
                out.append((head, css[i + 1:j], ' '.join(stack) or 'top'))
                i = j
        elif c == '}':
            if stack:
                stack.pop()
            buf = ''
        else:
            buf += c
        i += 1
    return out


def alpha(v):
    """The alpha of a CSS colour value (1 when it has none; 0 for transparent)."""
    if v == 'transparent':
        return 0.0
    m = re.match(r'(?:rgb|hsl)a?\(([^)]*)\)', v)
    parts = [x for x in re.split(r'[\s,/]+', m.group(1)) if x] if m else []
    if len(parts) < 4:
        return 1.0
    return float(parts[3][:-1]) / 100 if parts[3].endswith('%') else float(parts[3])


def credit_breakers(decls):
    """What a declaration list does that would hide, dim, recolour or re-case a credit label."""
    out = []
    for d in decls.split(';'):
        if ':' not in d:
            continue
        k, v = (x.strip().lower() for x in d.split(':', 1))
        v = v.replace('!important', '').strip()
        if k == 'display' and v == 'none' or k == 'visibility' and v in ('hidden', 'collapse') \
                or k == 'content-visibility' and v == 'hidden':
            out.append('%s:%s' % (k, v))
        elif k == 'opacity' and float(re.sub(r'[^\d.]', '', v) or 1) < 1:
            out.append('opacity:' + v)
        elif k in ('color', '-webkit-text-fill-color') and alpha(v) < 0.9:
            out.append('%s:%s' % (k, v))
        elif k in ('text-transform', 'filter', 'mix-blend-mode', 'clip-path', 'text-indent', 'font-variant', 'font-variant-caps', 'content') \
                and not (k == 'mix-blend-mode' and v == 'normal' or k in ('filter', 'clip-path') and v == 'none'
                         or k == 'text-transform' and v == 'none' or k.startswith('font-variant') and v == 'normal'):
            out.append('%s:%s' % (k, v))
        elif k == 'font-size' and v.endswith('px') and float(v[:-2]) < 11:
            out.append('font-size:' + v)
        elif k == 'font':
            px = re.search(r'(\d+(?:\.\d+)?)px', v)
            if px and float(px.group(1)) < 11:
                out.append('font:' + v)
        elif k == 'letter-spacing' and v.startswith('-'):
            out.append('letter-spacing:' + v)
    return out


broken = []
for name, css in sheets.items():
    for sel, decls, where in css_rules(css):
        if 'pic-credit' in sel:
            for b in credit_breakers(decls):
                broken.append('%s %s {%s} (%s)' % (name, sel, b, where))
check(not broken, '1 no stylesheet rule, media queries included, hides, dims, recolours or re-cases the credit label (.pic-credit)', broken)
base = [d for s, d, w in css_rules(css_new) if s == '.pic-credit' and w == 'top']
check(len(base) == 1 and 'color:#FFFFFF' in base[0] and re.search(r'font:600 11\.5px', base[0]) and 'background:rgba(7,4,26,.76)' in base[0],
      '1 the credit label itself: white, 11.5px, on rgba(7,4,26,.76)', base)
probe = credit_breakers('text-transform:uppercase;color:transparent;filter:opacity(0);display:none;opacity:.5;font-size:9px;'
                        'color:rgba(255,255,255,.4);visibility:hidden;mix-blend-mode:multiply')
fine = credit_breakers('color:#FFFFFF;color:rgba(255,255,255,1);color:rgba(255 255 255 / 95%);opacity:1;font:600 11.5px/1.4 x;text-transform:none')
check(len(probe) == 9 and not fine, '1 the stylesheet check itself finds each kind of fault, and passes a sound label (self-test)', (probe, fine))

print('2. mock data', flush=True)
mock = json.loads(text(UI040 / 'mock-040.json'))
js_data = json.loads(mock_js[mock_js.index('=') + 1:].strip().rstrip(';'))
check(js_data == mock, '2 mock-040.js holds exactly mock-040.json')
again = json.loads(json.dumps(pm.build()))
check(again == mock, '2 engine/page040_mock.py builds the same data again from engine/neon', 'rerun: python engine/page040_mock.py')

print('3. the phone list', flush=True)
nv = module('neon_vehicles')
PLAN = ['rows', 'cars', 'pending', 'limit', 'rule', 'room', 'why', 'itemsNow', 'itemsMax']     # what the page reads
WHYS = (None, 'layout', 'no_street', 'full', 'items', 'catalog', 'pool_untested')               # what the engine sends now
scenes = mock['vehicles']['phoneScenes']
manifest = {x['file']: x for x in json.loads(text(SAVES / 'MANIFEST.json'))['saves']}
real_keys = None
for name, sc in scenes.items():
    f = SAVES / sc['save']
    if not f.is_file():
        check(False, '3 %s: the save copy testdata/page/%s is there' % (name, sc['save']))
        continue
    check(sha(f) == manifest[sc['save']]['sha256'], '3 %s: testdata/page/%s is the copy the manifest names' % (name, sc['save']))
    if nv:
        got = nv.phone_state(f.read_bytes(), sc['rule'], sc['itemsMax'], sc['trials'])
        real_keys = list(got)
        made = 'MADE UP' in sc['note']
        diff = sorted(k for k in set(got) | set(sc['phone']) if got.get(k) != sc['phone'].get(k))
        check(diff == [] if not made else diff and set(diff) <= {'why', 'room', 'itemsNow', 'itemsOver'},
              '3 %s: %s' % (name, 'MADE UP: neon_vehicles.phone_state of %s with only %s changed' % (sc['save'], diff) if made else
                            'exactly neon_vehicles.phone_state of %s (rule %s, items_max %s, trials %s)' % (sc['save'], sc['rule'], sc['itemsMax'], sc['trials'])),
              diff)
phones = [('default', mock['vehicles']['phone'])] + [(k, v['phone']) for k, v in scenes.items()]
for name, ph in phones:
    check(set(PLAN) <= set(ph) and (real_keys is None or list(ph) == real_keys),
          '3 %s: the phone object has the plan\'s fields and the same fields as neon_vehicles.phone_state' % name, list(ph))
    used = ph['rows'] if ph['rule'] == 'rows' else ph['cars']
    rule_room = 0 if ph['why'] else min(max(0, ph['limit'] - used), max(0, ph['itemsMax'] - ph['itemsNow']) if ph['itemsMax'] is not None else 99)
    check(ph['rule'] in ('rows', 'cars') and (ph['room'] == rule_room or (name == 'roomCut' and ph['room'] < rule_room))
          and (ph['why'] in WHYS or name == 'unknownWhy'),
          '3 %s: room follows the engine\'s rule: 0 with a why, else the smaller of 40 - %s and itemsMax - Items' % (name, ph['rule']),
          (ph['room'], rule_room, ph['why']))
    check(ph['limit'] == 40 == json.loads(text(NEON / 'vehicles.json'))['builder']['vehicle_limit'],
          '3 %s: the limit is vehicles.json builder.vehicle_limit (40, Neon Tide save.rs VEHICLE_LIMIT)' % name)
check({sc['phone']['why'] for sc in scenes.values()} >= set(WHYS), '3 a scene for every why the engine sends (and one it does not send yet)',
      {sc['phone']['why'] for sc in scenes.values()})
# the numbers the finding and the vehicles topic report for these saves, written out here on their own
fact = lambda k: tuple(scenes[k]['phone'][x] for x in ('rule', 'rows', 'cars', 'room', 'why'))
check(fact('donor') == ('rows', 21, 20, 0, 'items') and scenes['donor']['phone']['itemsNow'] == 5832,
      '3 donor (memory.dat, user build): 21 rows, 20 cars, Items 5,832 = the most seen loading: why items, no room')
check(fact('donorOwner') == ('cars', 21, 20, 20, None) and scenes['donorOwner']['phone']['itemsMax'] is None,
      '3 donor, owner build: room 20 under cars and no Items ceiling (a warning)')
check(fact('memoryRows') == ('rows', 40, 19, 0, 'full') and fact('memoryCars') == ('cars', 40, 19, 21, None),
      '3 the owner\'s memory.dat (40 rows, 19 cars): full under rows, room 21 under cars')
check(fact('over41') == ('rows', 41, 19, 0, 'full') and fact('over41Cars') == ('cars', 41, 19, 21, None),
      '3 SARC0004: 41 rows, more than the 40 (full under rows), room 21 under cars')
check(fact('noStreet')[4] == 'no_street' and fact('pool')[4] == 'pool_untested' and scenes['over41Cars']['phone'].get('placementTrial') is True,
      '3 no street car: no_street; a street car in the untested pool: pool_untested (user build) or a trial placement (owner build)')

print('4. vehicles', flush=True)
vj = json.loads(text(NEON / 'vehicles.json'))
models = {x['id']: x for x in vj['models']}
cars = mock['vehicles']['items']
check(len(cars) == len({c['id'] for c in cars}) == len(pm.VEHICLES) == 32, '4 %d cars, each once' % len(cars))
engine_cat = {x['id']: x for x in nv.catalog()['items']} if nv else {}
for c in cars:
    x = models.get(c['id'])
    if not x:
        check(False, '4 %s is in vehicles.json' % c['id'])
        continue
    check(x['buildable'], '4 %s is buildable' % c['id'])
    check(c['name'] == x['name'] and c['maker'] == x['maker'] and c['clsData'] == x['class'] and c['group'] == x['group'],
          '4 %s: name, maker, class, group from the data' % c['id'], (c['name'], x['name']))
    check(c['cls'] == pm.CLASS_KEY[x['class']], '4 %s: chip %s for class %s' % (c['id'], c['cls'], x['class']))
    own = Path(x['picture']).stem if x['picture'] else None
    if c['id'] == pm.MOCK_NO_CREDIT:
        check(c['pic'] == own and c['credit'] is None, '4 %s: MOCK, its picture stem sent without the credit' % c['id'])
    else:
        has = bool(x['picture'] and x['picture_credit'])
        check(c['pic'] == (own if has else None) and c['credit'] == (x['picture_credit'] if has else None),
              '4 %s: its own picture stem and that picture\'s credit label, from the data' % c['id'], (c['pic'], c['credit']))
    if nv:
        check(c['trial'] == nv.trial(x, done=set()), '4 %s: trial %s, the engine\'s (neon_vehicles.trial), owned or not' % (c['id'], c['trial']))
        e = engine_cat.get(c['id'], {})
        check(e.get('garage') == c['garage'] and e.get('cls') == c['cls'] and (c['id'] == pm.MOCK_NO_CREDIT or (e.get('pic'), e.get('credit')) == (c['pic'], c['credit'])),
              '4 %s: garage, class, picture and credit as neon_vehicles.catalog sends them' % c['id'], (e.get('garage'), c['garage']))
build = [x for x in vj['models'] if x['buildable']]
check(all(x['class'] in pm.CLASS_KEY for x in build), '4 every class of a buildable model has a chip key',
      sorted({x['class'] for x in build if x['class'] not in pm.CLASS_KEY}))
nt = Counter(pm.trial_of(x) for x in build)
not_sure = sum(1 for x in build if not x['build']['sure'])
print('  all %d buildable cars by trial reason: %s; Neon Tide\'s rule alone (not sure): %d' % (len(build), dict(nt), not_sure))
check(not_sure == 80 and sum(v for k, v in nt.items() if k) == 81, '4 trials: Neon Tide marks 80 of 194; the police rule adds montagne_police (81)',
      (not_sure, dict(nt)))
check([c['trial'] for c in cars if c['owned']] == ['shared'], '4 the owned car (emerus) keeps the trial the engine sends for it; the page shows no badge on it')
check({c['credit'] for c in cars if c['pic'] and c['credit']} == {'via GTA Wiki', 'via XenoKing'}, '4 both vehicle credit labels are in the prototype')
check([c['id'] for c in cars if not c['pic']] == ['pulsebike'], '4 pulsebike is the only car without a picture')
check(sum(1 for c in cars if c['garage'] is not None) >= 1, '4 some cars are in the Garage copies too (garage index), for the cross-disabling')

print('5. pictures', flush=True)
try:
    from PIL import Image
except ImportError:
    Image = None
credit_rows = pm.credit_rows()
listed = text(UI040 / 'pic' / 'CREDITS.txt').splitlines()
shown = pm.pictures(mock)
wcredits = text(NEON / 'pictures' / 'weapons' / 'CREDITS.txt')
windex = json.loads(text(NEON / 'pictures' / 'weapons' / 'index.json'))
stem_credit = {('v', Path(x['picture']).stem): x['picture_credit'] for x in vj['models'] if x['picture'] and x['picture_credit']}
stem_credit.update({('w', k): pm.WEAPON_CREDIT for k in windex})
for kind, ident, src in shown:
    dst = UI040 / 'pic' / kind / (ident + '.webp')
    check(dst.is_file(), '5 %s/%s.webp is in ui-040/pic' % (kind, ident))
    if not dst.is_file():
        continue
    raw = dst.read_bytes()
    check(raw == src.read_bytes(), '5 %s/%s.webp is a byte-for-byte copy of %s' % (kind, ident, src.relative_to(NEON)))
    check(raw[:4] == b'RIFF' and raw[8:12] == b'WEBP', '5 %s/%s.webp is a WebP file' % (kind, ident))
    if Image:
        with Image.open(io.BytesIO(raw)) as im:
            im.load()
            check(im.format == 'WEBP' and 0 < im.size[0] <= 360, '5 %s/%s.webp decodes (%dx%d)' % ((kind, ident) + im.size))
    row = ('vehicle\t' if kind == 'v' else 'weapon\t') + credit_rows.get((kind, ident), '?')
    check(row in listed, '5 %s/%s.webp has its CREDITS.txt row in ui-040/pic/CREDITS.txt' % (kind, ident))
owners = [(c['id'], 'v', c['pic'], c['credit']) for c in cars if c['pic'] and c['credit']]
owners += [(g['id'], 'w', g['pic'], g['credit']) for lst in mock['weapons']['lists'] for g in lst['items'] if g['pic']]
wrong = [o for o in owners if (o[1] == 'v' and o[2] != Path(models[o[0]]['picture']).stem) or (o[1] == 'w' and o[2] != o[0])
         or stem_credit.get((o[1], o[2])) != o[3]]
check(not wrong, '5 every picture is its own item\'s file, under that file\'s own credit (no picture shows under another\'s label)', wrong)
files = {(p.parent.name, p.stem) for p in (UI040 / 'pic').rglob('*.webp')}
check(files == {(k, i) for k, i, _ in shown}, '5 ui-040/pic holds only the pictures the page shows (no unlabelled copy)',
      sorted(files ^ {(k, i) for k, i, _ in shown}))
check(not (UI040 / 'pic' / 'v' / (pm.MOCK_NO_CREDIT + '.webp')).exists(), '5 the car sent without a credit has no picture file here')
check(sum(1 for line in listed if line.startswith(('vehicle\t', 'weapon\t'))) == len(shown), '5 one CREDITS.txt row per picture')
check('"%s" label' % pm.WEAPON_CREDIT in wcredits, '5 the weapon label "(c) GTABase.com" is the one pictures/weapons/CREDITS.txt promises')
print('  %d pictures: %d vehicles (%s), %d weapons' % (len(shown), sum(1 for s in shown if s[0] == 'v'),
      dict(Counter(c['credit'] for c in cars if c['pic'] and c['credit'])), sum(1 for s in shown if s[0] == 'w')))

print('6. weapons', flush=True)
nw = module('neon_weapons')
wj = json.loads(text(NEON / 'weapons.json'))
weap = {x['id'][len('weaponspec_'):]: x for x in wj['weapons']}
check([lst['inv'] for lst in mock['weapons']['lists']] == [0, 1], '6 one weapons answer per character (the plan\'s /api/catalog kind weapons, inv n)')
WKEYS = ['id', 'name', 'variant', 'kind', 'kindData', 'pic', 'credit', 'owned', 'gun', 'kit', 'kitOk', 'parts', 'finishes']
for lst in mock['weapons']['lists']:
    n = lst['inv']
    rows = {w['item']: k for k, w in enumerate(money._weapon_catalog(n))}
    for g in lst['items']:
        x = weap.get(g['id'])
        if not x:
            check(False, '6 %s is in weapons.json' % g['id'])
            continue
        tag = '6 %s %s' % (pm.WHO[n], g['id'])
        check(list(g) == WKEYS, '%s: the plan\'s item fields' % tag, list(g))
        check(g['name'] == x['name'] and g['kindData'] == x['kind'] and g['kind'] == pm.KIND_KEY.get(x['kind'], 'other'), '%s: name and kind from the data' % tag)
        check(g['pic'] == (g['id'] if g['id'] in windex else None) and g['credit'] == (pm.WEAPON_CREDIT if g['pic'] else None), '%s: picture and credit' % tag)
        st = x.get('stock')
        check(g['kit'] == (('seen' if st['seen'] else 'trial') if st else None), '%s: kit %s (Neon Tide\'s stock kit, seen or not)' % (tag, g['kit']))
        if nw:
            k = nw.kit_for(nw.weapon(nw.catalog()['ids'][x['id']]), n)
            check((k and k['source']) == g['kit'], '%s: the kit source neon_weapons.kit_for gives' % tag, k and k['source'])
        check(g['gun'] == ('gun:%d:%d' % (n, rows[x['hash']]) if x['hash'] in rows else None), '%s: today\'s gun row %s' % (tag, g['gun']))
        check(g['owned'] == (g['id'] in pm.OWNED_WEAPONS[n]), '%s: owned (MOCK)' % tag)
        check(g['kitOk'] == ((g['id'] not in pm.KIT_BAD[n]) if g['owned'] else bool(g['kit'])), '%s: kitOk' % tag)
        mods = {(mm['slot'], mm['part']): mm for mm in x.get('mods') or []}
        stock = {p['slot']: p['part'] for p in (st or {}).get('parts') or []}
        if g['owned'] or not g['kit']:
            check(g['parts'] == [], '%s: no parts (owned, or no kit to build from)' % tag)
        else:
            ok = sum(len(s['options']) for s in g['parts']) == len(mods)
            for s in g['parts']:
                slot = int(s['slot'], 16)
                ok &= s['stock'] == ('%08x' % stock[slot] if slot in stock else None)
                for o in s['options']:
                    mm = mods.get((slot, int(o['id'], 16)))
                    ok &= bool(mm) and o['trial'] == (not mm['seen']) and o['name'].startswith(mm['name'])
            check(ok, '%s: %d parts in %d slots, stock parts and seen flags from the data' % (tag, len(mods), len(g['parts'])))
        fins = [f for f in x.get('finishes') or [] if not f['paid_edition']] if (g['owned'] or g['kit']) else []
        have = pm.OWNED_FINISHES[n].get(g['id'], {})
        check([f['name'] for f in g['finishes']] == [f['name'] for f in fins] and all(f['trial'] for f in g['finishes'])
              and [(f['owned'], f['worn']) for f in g['finishes']] == [(k in have, have.get(k) == 'worn') for k in range(len(fins))],
              '%s: %d finishes, paid-edition ones left out, each a trial, owned / worn (MOCK)' % (tag, len(fins)))
check(any(not g['kitOk'] for g in mock['weapons']['lists'][0]['items'] if g['owned']), '6 a scene for an owned gun with kitOk false (Lucia\'s Schlamm DRX)')
check(any(f['worn'] for g in mock['weapons']['lists'][1]['items'] for f in g['finishes']), '6 a scene for a worn finish (Jason\'s KZ-59)')
names = Counter(g['name'] for g in mock['weapons']['lists'][0]['items'])
check(any(n > 1 for n in names.values()), '6 two weapons share a name (Golf Club) and are told apart by kind')
var = pm.variants(wj['weapons'])
check(var.get('melee_hammer_01a') and len({var[i] for i in ('melee_hammer_01a', 'melee_hammer_03a', 'melee_hammerlady_01')}) == 3,
      '6 same-name, same-kind weapons get a variant text (Claw Hammer x3)', var)

print('7. saved outfits', flush=True)
no = module('neon_outfits')
pj = json.loads(text(NEON / 'outfit_presets.json'))
lists = mock['outfits']['lists']
check([o['inv'] for o in lists] == [0, 1] and sum(len(o['items']) for o in lists) == len(pj['presets']) == 56, '7 all 56 saved outfits, one answer per character')
for o in lists:
    n = o['inv']
    mine = [q for q in pj['presets'] if q['character_index'] == n]
    check(all(p['i'] == q['index'] and p['name'] == q.get('name') and p['detail'] == q.get('detail') and p['pieces'] == len(q['kits'])
              for p, q in zip(o['items'], mine)) and len(o['items']) == len(mine), '7 %s: names, details and piece counts from outfit_presets.json' % pm.WHO[n])
    check(o['room'] == pm.OUTFIT_ROOM[n] and [p['i'] for p in o['items'] if p['have']] == sorted(pm.OUTFIT_HAVE[n]), '7 %s: free slots and outfits held (MOCK)' % pm.WHO[n])
    check(o['outfitwear'] == int(o['active'] != o['main']) and o['main'] == pm.MAIN_SLOT, '7 %s: outfitwear is 1 exactly when an outfit other than the main one is worn' % pm.WHO[n])
    if no:
        check({p['i'] for p in o['items'] if p['bodySet']} == {i for i in no.BODY_SETS if pj['presets'][i]['character_index'] == n},
              '7 %s: the body sets are neon_outfits.BODY_SETS' % pm.WHO[n])
check([o['outfitwear'] for o in lists] == [0, 1] and any(p['have'] for o in lists for p in o['items']),
      '7 scenes for an owned preset (Lucia\'s Beach) and for wearing the main outfit again (Jason)')

print('8. clothing by wardrobe index', flush=True)
gj = json.loads(text(NEON / 'garments.json'))
unl = money.unlocks()
cl = mock['clothing']
check(cl['first'] == [len(unl['wardrobe']['0']), len(unl['wardrobe']['1'])], '8 first[who] is the length of unlocks.json wardrobe[who] (where the garments pick starts)', cl['first'])
by_item = {x['item']: x for x in gj['garments']}
groups = {s['hash'] & MASK: s['group'] for s in gj['slots']}
cuts = cl['cuts']
pieces = [{}, {}]
for r in cl['rows']:
    for p in r['pieces']:
        pieces[r['who']][p[0]] = (r, p)
for n in (0, 1):
    w = unl['wardrobe'][str(n)]
    ps = pieces[n]
    check(sorted(ps) == list(range(len(ps))), '8 %s: every wardrobe_list index once (0..%d), none missing, none twice' % (pm.WHO[n], len(ps) - 1))
    base_bad = [i for i in range(len(w)) if i not in ps or int(ps[i][1][1], 16) != w[i][0] & MASK]
    check(not base_bad, '8 %s: each of the %d pieces below first holds the very item unlocks.json wardrobe[%d][i] names (what money._add_wardrobe takes)'
          % (pm.WHO[n], len(w), n), base_bad[:5])
    seen = {x[0] & MASK for x in w}
    extras = [g for g in gj['garments'] if g['character'] == pm.WHO[n] and g['item'] not in seen]
    got = [int(ps[i][1][1], 16) for i in range(len(w), len(ps))]
    check(got == [g['item'] for g in extras], '8 %s: from first on, the garments.json garments unlocks.json lacks, in order (%d)' % (pm.WHO[n], len(extras)))
    ok = True
    for i, (r, p) in ps.items():
        item = int(p[1], 16)
        g = by_item.get(item)
        slot = (w[i][1] & MASK) if i < len(w) else g['slot'] & MASK
        ok &= r['group'] == pm.GROUP_KEY.get(groups.get(slot, 'other'), 'other')
        ok &= (r['name'], p[2], p[3], cuts[p[4]] if p[4] >= 0 else None) == ((g['name'], g['style'], g['colour'], g['cut']) if g else (None, None, None, None))
        ok &= p[6] == (1 if i >= len(w) and item not in pm.SEEN_EXTRAS else 0)
    check(ok, '8 %s: name, style, colour, cut and group of each piece from garments.json; trial only on the extras no save holds' % pm.WHO[n])
    if no:
        cat = no.garment_catalog(n)
        mine = [(i, int(ps[i][1][1], 16), ps[i][0]['name'], ps[i][1][2], ps[i][1][3], ps[i][1][6] == 1) for i in sorted(ps)]
        theirs = [(g['i'], g['item'], g['name'], g['style'], g['colour'], g['trial']) for g in cat]
        check(mine == theirs, '8 %s: the same pieces, at the same indexes, as neon_outfits.garment_catalog (the engine\'s wardrobe_list)' % pm.WHO[n],
              next(((a, b) for a, b in zip(mine, theirs) if a != b), (len(mine), len(theirs))))
        sample = list(range(0, len(ps), 97)) + list(range(len(w), len(ps)))
        check(no.items_for(n, sample) == [int(ps[i][1][1], 16) for i in sample], '8 %s: neon_outfits.items_for gives each picked index\'s item' % pm.WHO[n])
check(sum(p[6] for r in cl['rows'] for p in r['pieces']) == 22, '8 22 trial pieces: the Neon Tide garments no save on this PC holds')
if no:
    check(pm.SEEN_EXTRAS == no.SEEN_EXTRAS, '8 the seen extras are neon_outfits.SEEN_EXTRAS')
want = Counter((r['who'], r['group'], r['name']) for r in cl['rows'])
check(all(v == 1 for v in want.values()), '8 one row per (character, group, name)')
check(sum(len(r['pieces']) for r in cl['rows']) == sum(len(x) for x in pieces) == 4502, '8 4,502 pieces: 2,288 for Lucia, 2,214 for Jason (all of wardrobe_list)')
check(all(any(r['who'] == n and r['group'] == g and r['name'] is None for r in cl['rows'])
          for n, g in {(r['who'], r['group']) for r in cl['rows'] if r['name'] is None}), '8 the pieces without a name form one Unnamed row per group')

# the real write path: money.patch with a wardrobe pick of mock indexes adds exactly those pieces' items to a real save
f = SAVES / 'save01.dat'
if f.is_file():
    b = f.read_bytes()
    info = money.scan(b)
    changes, want_items = [], {}
    for n in (0, 1):
        row = next(x for x in info['items'] if x.get('src') == 'wardrobe' and x['inv'] == n)
        owned = {x['i'] for x in money.wardrobe_list(b, n) if x['owned']}
        name = 'Sneakers' if n == 0 else None
        r = next(r for r in cl['rows'] if r['who'] == n and r['name'] == name and any(p[0] < cl['first'][n] and p[0] not in owned for p in r['pieces']))
        pick = [p[0] for p in r['pieces'] if p[0] < cl['first'][n] and p[0] not in owned][:6]
        want_items[n] = {int(pieces[n][i][1][1], 16) for i in pick}
        changes.append({'src': 'wardrobe', 'inv': n, 'idx': 0, 'value': row['value'], 'newValue': row['value'] + len(pick), 'pick': pick})
    new, log = money.patch(b, changes)
    for n in (0, 1):
        before = {x['i'] for x in money.wardrobe_list(b, n) if x['owned']}
        after = {x['i'] for x in money.wardrobe_list(new, n) if x['owned']}
        w = unl['wardrobe'][str(n)]
        added = {w[i][0] & MASK for i in after - before}
        check(after - before == set(changes[n]['pick']) and added == want_items[n],
              '8 %s: money.patch with the page\'s picks (wardrobe indexes) adds exactly the picked pieces\' items to a real save (save01 copy)' % pm.WHO[n],
              (sorted(after - before), changes[n]['pick']))
    extra = next(i for i in range(cl['first'][0], len(pieces[0])) if pieces[0][i][1][6])
    row = next(x for x in info['items'] if x.get('src') == 'wardrobe' and x['inv'] == 0)
    new2, _ = money.patch(b, [{'src': 'wardrobe', 'inv': 0, 'idx': 0, 'value': row['value'], 'newValue': row['value'] + 1, 'pick': [extra]}])

    def owned_items(bb, n):
        ents, secs, *_ = money._load(bb)
        inv = money._invs(secs[money._sec(ents, money.SEC_INV)])[n]
        return {x & MASK for x in money._wardrobe_owned(inv, money._wardrobe_root(inv))}
    check(owned_items(new2, 0) == owned_items(b, 0) and int(pieces[0][extra][1][1], 16) not in owned_items(new2, 0),
          '8 an index from first on is no wardrobe pick: money.patch silently adds nothing for it, so the page sends it as the garments pick')
else:
    check(False, '8 the save copy testdata/page/save01.dat is there')

print('9. the page knows the data\'s keys', flush=True)
for key in sorted({c['cls'] for c in cars} | set(pm.CLASS_KEY.values())):
    check(re.search(r"\b%s: '" % key, js) and "'%s'" % key in js, '9 vehicle chip %s has a label and a place in the chip row' % key)
for key in sorted({g['kind'] for g in mock['weapons']['lists'][0]['items']} | set(pm.KIND_KEY.values())):
    check(re.search(r"\b%s: '" % key, js) and "'%s'" % key in js, '9 weapon kind %s has a label and an order' % key)
for key in mock['clothing']['groups']:
    check(re.search(r"\b%s: '" % key, js), '9 clothing group %s has a label' % key)
for key in ('vehNoLayout', 'vehNoStreet', 'vehNoItems', 'vehRowsNote', 'itemsLine', 'reviewKits', 'gunKitLayout', 'gunWear', 'outfitWearIt',
            'outfitWearMain', 'reviewWearMain', 'catLoading', 'catFailed', 'catRetry', 'wardUnnamed', 'catalog_missing'):
    check(re.search(r"\b%s: '" % key, js), '9 the plan\'s text key %s is there' % key)

print('10. the pictures stay private', flush=True)
gi = UI040 / '.gitignore'
check(gi.is_file() and [x.strip() for x in text(gi).splitlines() if x.strip() and not x.startswith('#')] == ['*'],
      '10 ui-040/.gitignore ignores the whole folder (itself too): a copy of ui-040 in a git tree is never committed')
pics = ('.webp', '.png', '.jpg', '.jpeg', '.gif')
stray = [str(p.relative_to(W)) for top in ('ui-040', 'engine', 'notes', 'testdata/page') for p in (W / top).rglob('*')
         if p.suffix.lower() in pics and not str(p.relative_to(W)).replace('\\', '/').startswith(('ui-040/pic/v/', 'ui-040/pic/w/', 'engine/neon/pictures/'))
         and p.name != 'astraxo-mark.png']
check(not stray, '10 no picture copy sits in this topic\'s folders outside ui-040/pic (and engine/neon/pictures)', stray[:5])
notes = text(W / 'notes' / 'page.md')
check(all(x in notes for x in ('/ui-040/', '/attack/', '/testdata/', '.gitignore')),
      '10 notes/page.md gives the lines to add to E\\.gitignore at merge')
other = [p for p in (W / 'attack').rglob('*') if p.suffix.lower() in pics] if (W / 'attack').is_dir() else []
print('  note: %d picture files sit in W\\attack (other topics\' attack copies; not this topic\'s to delete)' % len(other))

print('%d/%d passed (PASS %d, FAIL %d; %.1f s)' % (len(PASSED), len(PASSED) + len(FAILED), len(PASSED), len(FAILED), time.monotonic() - T0))
sys.exit(1 if FAILED else 0)
