"""Clothes pictures (2026-12-04): engine/rims/clothes.json names every picture with its sha256; each file is there, a real
WebP, with that hash; every garment that names a picture (neon_outfits.garment_catalog 'pic') names one of them; the
route GET /pic/g/<stem>.webp sends exactly those bytes and 404s anything else (no other name, no path tricks).
Run: python engine/test_clothes_pics.py"""
import hashlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neon_outfits as O
import money as M, re
from sgx import itemcatalog as _IC
SGN = {int(x['id'], 16): x['n'] for x in _IC.ITEMS if isinstance(x.get('n'), str) and x['n'].startswith('garment_')}

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

here = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(here, 'rims', 'clothes.json'), encoding='utf-8'))
pics = d['pics']
check(len(pics) == 566 and 'six.mics.dev' in d['source']['site'], 'clothes.json: 566 pictures from six.mics.dev')  # 2026-12-10: 545 + 15 + 1 + 5 (tools/mics_clothes_pictures.py)
ok = True
for stem, h in pics.items():
    data = open(os.path.join(here, 'rims', 'clothes', stem + '.webp'), 'rb').read()
    ok = ok and data[:4] == b'RIFF' and data[8:12] == b'WEBP' and hashlib.sha256(data).hexdigest() == h
check(ok, 'every picture is there, a WebP, with its sha256')
files = {f[:-5] for f in os.listdir(os.path.join(here, 'rims', 'clothes')) if f.endswith('.webp')}
check(files == set(pics), 'the folder holds exactly the pictures clothes.json names')
loaded = {k: v for k, v in O.pics().items() if k}
check(loaded == pics, 'neon_outfits.pics() loads them all')
for n in (0, 1):
    gc = O.garment_catalog(n)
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
