# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Clothes pictures (2026-12-04): engine/rims/clothes.json names every picture with its sha256; each file is there, a real
WebP, with that hash; every garment that names a picture (neon_outfits.garment_catalog 'pic') names one of them; the
route GET /pic/g/<stem>.webp sends exactly those bytes and 404s anything else (no other name, no path tricks).
Run: python engine/test_clothes_pics.py"""
import hashlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neon_outfits as O
import money as M, re
from sgx import itemcatalog as _IC, garmentfamilies as _F
SGN = {int(x['id'], 16): x['n'] for x in _IC.ITEMS if isinstance(x.get('n'), str) and x['n'].startswith('garment_')}

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

here = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(here, 'rims', 'clothes.json'), encoding='utf-8'))
pics = d['pics']
# 2026-12-10: 545 + 15 + 1 + 5; 2026-12-11: + 309 for the Outfit editor + 85 whole models (tools/mics_clothes_pictures.py); 2026-12-22: + 978 for the
# Character Studio's boxes
check(len(pics) == 1938 and 'six.mics.dev' in d['source']['site'], 'clothes.json: 1,938 pictures from six.mics.dev', len(pics))
ok = True
for stem, h in pics.items():
    data = open(os.path.join(here, 'rims', 'clothes', stem + '.webp'), 'rb').read()
    ok = ok and data[:4] == b'RIFF' and data[8:12] == b'WEBP' and hashlib.sha256(data).hexdigest() == h
check(ok, 'every picture is there, a WebP, with its sha256')
files = {f[:-5] for f in os.listdir(os.path.join(here, 'rims', 'clothes')) if f.endswith('.webp')}
check(files == set(pics), 'the folder holds exactly the pictures clothes.json names')
# 2026-12-11: clothes_items.json {item id: picture stem}, for both characters (the Outfit editor's cards find their picture by it)
raw = open(os.path.join(here, 'rims', 'clothes_items.json'), 'rb').read()
items = json.loads(raw)
check(len(items) == 4976 and all(re.fullmatch('[0-9a-f]{8}', h) for h in items), 'clothes_items.json: 4976 item ids', len(items))
check(list(items) == sorted(items) and raw.count(b'\n') == len(items) + 2 and b'\r' not in raw, 'clothes_items.json: sorted, one item a line, LF')
check(set(items.values()) <= set(pics), 'every picture clothes_items.json names is there', sorted(set(items.values()) - set(pics))[:5])
check(all(re.fullmatch('[a-z0-9_]{1,48}', s) for s in pics), 'every picture name fits the route')
check(len(d['too_small']) == 11 and not set(d['too_small']) & set(pics), 'the 11 pictures too small to see are not in the list')
# 85 old pictures show a model cut away under a jacket or bent around something: the items get the whole model's picture
check(len(d['part']) == 85 and all(s in pics and s + '_full' in pics and pics[s] != pics[s + '_full'] for s in d['part'])
      and not set(d['part']) & set(items.values()) and {s for s in pics if s.endswith('_full')} == {s + '_full' for s in d['part']},
      'no item gets one of the 85 pictures of a part of a piece; each has its whole picture beside it')
check(not any(v == 'piercinginvearlobeshoop_mr1_001' for v in items.values()), 'the old picture that shows nothing on a card is given to no item')
check(not any(re.search('_mr1_', items[h]) if k.startswith('L:') else re.search('_fr1_', items[h]) for k, f in _F.FAMILIES.items() for h in f[6]
              if h in items and not re.match('hat|shades|glasses|goggles', items[h]) and re.search('_[mf]r1_', k) and k[2:].split(':')[0].split('_')[1] == ('fr1' if k[0] == 'L' else 'mr1')),
      "a piece never has the other character's picture (hats and glasses may)")
check('29c7452c' not in items and 'af27cfab' not in items and items['063f7dd9'] == 'basebottomssports_fr1_001',
      'the bike shorts do not get the long leggings that share their number')
# the way to a picture without clothes_items.json: by the code, else by the item id (neon_outfits.piece_pic falls back to it)
before = lambda g: O._pic(g['code']) if g['code'] else O._item_pic(g['item'])
# 2026-12-11: Save Garage 1.57.0's families (engine/sgx) list the body armour too: 5 colours more have a picture (3 of
# Lucia's, 2 of Jason's), each a piece only an owner can wear (its items.OWNER_ONLY, our neon_outfits.ARMOUR)
from sgx import items as _I
ARMOUR_PICS = {'lucia': {'4f08b5c2', '5c535057', '6ef3077f'}, 'jason': {'c07229a3', 'e11d3a03'}}
for who, n, styles, colours in (('lucia', 0, 1043, 2433), ('jason', 1, 1057, 2534)):
    fams = [f for f in _F.FAMILIES.values() if f[0] == who]
    got = (sum(any(h in items for h in f[6]) for f in fams), sum(h in items for f in fams for h in f[6]))
    check(got == (styles, colours), '%s: %d styles and %d colours of the garment families have a picture' % (who, styles, colours), got)
    check(ARMOUR_PICS[who] <= {h for f in fams for h in f[6] if h in items}
          and all(int(h, 16) in O.ARMOUR and int(h, 16) in _I.OWNER_ONLY for h in ARMOUR_PICS[who]),
          '%s: the %d armour colours of 1.57.0\'s families with a picture are owner-only pieces' % (who, len(ARMOUR_PICS[who])))
    gc = O.garment_catalog(n)
    lost = {'%08x' % g['item'] for g in gc if before(g) and '%08x' % g['item'] not in items}
    check(lost == ({'29c7452c', 'af27cfab'}, {'1106ef81'})[n], '%s: every Clothing list piece with a picture has one here too, but the wrong leggings and the invisible earring' % who, lost)
    # 2026-12-11: the Clothing list and the outfit cards show the same picture as the Outfit editor
    check(all(g['pic'] == items.get('%08x' % g['item']) for g in gc), '%s: every piece of the Clothing list has the picture of clothes_items.json, or none' % who)
    got = (sum(1 for g in gc if g['pic']), sum(1 for g in gc if g['pic'] and (O.catalog()['by_item'].get(g['item']) or {}).get('ps5')))
    check(got == ((2036, 66), (2156, 78))[n], '%s: %d garments with a picture, %d of them PS5-kept clothes' % ((who,) + ((2036, 66), (2156, 78))[n]), got)
loaded = {k: v for k, v in O.pics().items() if k}
check(loaded == pics, 'neon_outfits.pics() loads them all')
# the same list without clothes_items.json (a build that lacks it): the pictures of before 2026-12-11
import outfit_builder as B
keep, B.item_pics = B.item_pics, lambda: {}
plain = [O.garment_catalog(n) for n in (0, 1)]
B.item_pics = keep
for n in (0, 1):
    gc = plain[n]
    check(all(g['pic'] == before(g) for g in gc), 'character %d: without clothes_items.json by the code, else by the item id' % n)
    named = [g for g in gc if g['pic']]
    check(all(g['pic'] in pics for g in named), 'character %d: every named picture exists' % n)
    # 0.6.5: the PS5-kept clothes of wardrobe_ps5.json (Save Garage facts) share the pictures of their type and style
    ps5 = [g for g in named if O.catalog()['by_item'].get(g['item'], {}).get('ps5')]
    check(len(named) - len(ps5) == (1663, 1649)[n], 'character %d: %d garments with a picture' % (n, (1663, 1649)[n]), len(named) - len(ps5))
    check(len(ps5) == (65, 78)[n], 'character %d: and %d of the PS5-kept clothes' % (n, (65, 78)[n]), len(ps5))
    # 2026-12-10: a piece with no code gets the picture of its style by its item id in clothes_ids.json (as a typed code does)
    _kid = lambda g: O.known_ids().get(g['item']) and '%s_%s_%03d' % (O.known_ids()[g['item']][0], O.known_ids()[g['item']][1], O.known_ids()[g['item']][4])
    # by six.mics.dev's id list (clothes_ids.json) only: not hash-checked; for 45 of them no garment_* name hashes to the id
    byid = [g for g in named if not g['code'] and g['pic'] == _kid(g)]
    check(len(byid) == (23, 49)[n], 'character %d: %d pieces with no code have the picture of their id' % (n, (23, 49)[n]), len(byid))
    # 2026-12-10 (phase 3): else the picture of the code Save Garage's name of the item gives, only where joaat of that very
    # name is the item id; pictures only: the catalog entry keeps code None (nothing a save write reads changes)
    bysg = [g for g in named if not g['code'] and g not in byid]
    def _sg_ok(g):
        nm = SGN.get(g['item'])
        return bool(nm) and M.joaat(nm) & 0xffffffff == g['item'] and O.sg_codes()[g['item']] == re.sub(r'^garment_(s\d+_)?', '', nm) \
            and g['pic'] == O._pic(O.sg_codes()[g['item']]) and g['code'] is None and g['name'] is None
    check(len(bysg) == (46, 797)[n] and all(_sg_ok(g) for g in bysg),
          'character %d: %d more pieces with no code have the picture of their Save Garage name, whose joaat is the item id' % (n, (46, 797)[n]), len(bysg))
    check(len([g for g in named if g not in bysg and g not in ps5]) == (1617, 852)[n],
          'character %d: before that link, %d garments with a picture (as before phase 3)' % (n, (1617, 852)[n]))
    check(not any(g['pic'] for g in gc if not g['code'] and not _kid(g) and not O.sg_codes().get(g['item'])),
          'character %d: no picture for an id neither clothes_ids.json nor a joaat-checked Save Garage name knows' % n)

# the route, through the real handler method with a stand-in request
import app
class Fake:
    def __init__(self):
        self.out, self.code, self.headers_sent = io.BytesIO(), None, {}
        self.wfile = self.out
        self.headers = {}
    def send_response(self, c): self.code = c
    def send_header(self, k, v): self.headers_sent[k] = v
    def end_headers(self): pass
    def _send(self, c, body): self.code = c
stem = sorted(pics)[0]
H = next(v for v in vars(app).values() if isinstance(v, type) and hasattr(v, '_send_rim'))
f = Fake(); H._send_rim(f, stem, cloth=True)
check(f.code == 200 and f.out.getvalue() == open(os.path.join(here, 'rims', 'clothes', stem + '.webp'), 'rb').read()
      and f.headers_sent.get('Content-Type') == 'image/webp', 'GET pic/g/<stem>.webp sends the picture')
for bad in ('nope_fr1_999', '', '..', 'rim_street_001'):
    f = Fake(); H._send_rim(f, bad, cloth=True)
    check(f.code == 404 and not f.out.getvalue(), 'an unknown name is 404: %r' % bad)
check(app.CLOTH_ROUTE.fullmatch('/pic/g/%s.webp' % stem) and not app.CLOTH_ROUTE.fullmatch('/pic/g/../x.webp')
      and not app.CLOTH_ROUTE.fullmatch('/pic/g/A.webp'), 'the route takes only [a-z0-9_] names')
print('%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
