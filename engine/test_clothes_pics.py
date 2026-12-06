"""Clothes pictures (2026-12-04): engine/rims/clothes.json names every picture with its sha256; each file is there, a real
WebP, with that hash; every garment that names a picture (neon_outfits.garment_catalog 'pic') names one of them; the
route GET /pic/g/<stem>.webp sends exactly those bytes and 404s anything else (no other name, no path tricks).
Run: python engine/test_clothes_pics.py"""
import hashlib, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neon_outfits as O

PASS, FAIL = [], []
def check(ok, name, detail=''):
    (PASS if ok else FAIL).append(name)
    if not ok:
        print('FAIL', name, detail)

here = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(here, 'rims', 'clothes.json'), encoding='utf-8'))
pics = d['pics']
check(len(pics) == 545 and 'six.mics.dev' in d['source']['site'], 'clothes.json: 545 pictures from six.mics.dev')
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
    check(len(named) - len(ps5) == (1586, 801)[n], 'character %d: %d garments with a picture' % (n, (1586, 801)[n]), len(named) - len(ps5))
    check(len(ps5) == (45, 78)[n], 'character %d: and %d of the PS5-kept clothes' % (n, (45, 78)[n]), len(ps5))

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
