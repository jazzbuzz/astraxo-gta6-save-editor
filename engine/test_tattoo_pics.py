# Written by lm3dptfy (https://github.com/lm3dptfy), GPL-3.0; changed by Astra XO.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Tattoo pictures (2026-12-13, Trial): engine/rims/tattoos.json names every picture with its sha256 and gives each tattoo's
place on the body (Game8's list, used with permission); each file is there, a real WebP of its bytes, named by a tattoo of
the parlours' stock; /pic/t takes only 8 hex; /api/tattoos gives each offered tattoo its picture, credit and body part; both
builds carry the files. No save, PS5 or network needed."""
import hashlib, json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import app
from sgx import tattoos as T

ok = bad = 0
def check(c, what, detail=''):
    global ok, bad
    if c: ok += 1; print('PASS', what)
    else: bad += 1; print('FAIL', what, detail)

d = json.load(open(os.path.join(here, 'rims', 'tattoos.json'), encoding='utf-8'))
pics, zone = d['pics'], d['zone']
check('game8.co' in d['source']['page'] and 'Game8' in d['source']['site'] and d['source'].get('permission'), 'tattoos.json names Game8, its page and the permission')
check(len(pics) == 588 and set(zone) == set(pics), 'tattoos.json: 588 pictures, each with a body part', (len(pics), len(zone)))
check(all(h in T.OFFER for h in (int(k, 16) for k in pics)), 'every picture is named by a tattoo of the parlours\' stock')
check(set(zone.values()) == set(app.TATTOO_ZONES), 'the body parts are the 8 groups the page knows, each used', sorted(set(zone.values())))
folder = os.path.join(here, 'rims', 'tattoos')
check(set(os.listdir(folder)) == {f + '.webp' for f in pics} | {'CREDITS.txt'}, 'the folder holds exactly the pictures tattoos.json names, and CREDITS.txt')
wrong = [k for k, h in pics.items() if hashlib.sha256(open(os.path.join(folder, k + '.webp'), 'rb').read()).hexdigest() != h]
check(not wrong, 'every picture\'s bytes are the ones tattoos.json pins (sha256)', wrong[:5])
heads = [k for k in pics if (lambda b: not (b[:4] == b'RIFF' and b[8:12] == b'WEBP' and 200 < len(b) < 65536))(open(os.path.join(folder, k + '.webp'), 'rb').read())]
check(not heads, 'every picture is a WebP of 0.2 to 64 KB (Embellished Line, a thin line, is under 0.5)', heads[:5])
credits = open(os.path.join(folder, 'CREDITS.txt'), encoding='utf-8').read()
check('"via Game8.co"' in credits and 'NOT covered by this project\'s GPL' in credits, 'CREDITS.txt: Game8\'s terms ("via Game8.co" on each picture) and that the pictures are not GPL')
check(app.credit_url('t', 'game8') == 'https://game8.co/games/GTA-6/archives/640512' and app.credit_url('t', 'x') is None and app.credit_url('t', None) is None,
      'the Tattoo editor\'s link opens Game8\'s tattoo page, and only that (Game8\'s terms)')
tp = app.tattoo_pics()
check(tp['pics'] == pics and tp['zone'] == zone, 'app.tattoo_pics() loads the same pictures and body parts')
check(app.TAT_ROUTE.fullmatch('/pic/t/573121bc.webp') and not app.TAT_ROUTE.fullmatch('/pic/t/../x.webp')
      and not app.TAT_ROUTE.fullmatch('/pic/t/573121BC.webp') and not app.TAT_ROUTE.fullmatch('/pic/t/573121bc0.webp'), 'the route takes only 8 lower-case hex')


class FakeTT:                                    # tattoos.read's offer, without a save
    @staticmethod
    def read(b):
        return {'offer': [{'id': '573121bc', 'who': 'lucia'}, {'id': '00000000', 'who': 'jason'}], 'characters': {}}


real = (app._find_slot, app._slot_bytes, app._tattoo_mod)
try:
    app._find_slot, app._slot_bytes, app._tattoo_mod = (lambda f: {'file': f}), (lambda s: b''), (lambda: (FakeTT, Exception))
    r = app.tattoos_read('sdimg_SAVEDATASARC0000')
    a, z = r['offer']
    check(a.get('pic') == '573121bc' and a.get('credit') == 'via Game8.co' and a.get('zone') == zone['573121bc'],
          '/api/tattoos: a tattoo with a picture gets pic, the credit "via Game8.co" and its body part', a)
    check('pic' not in z and 'credit' not in z and z.get('zone') is None, '/api/tattoos: one without gets no picture and no body part', z)
finally:
    app._find_slot, app._slot_bytes, app._tattoo_mod = real

# 2026-12-23: a tattoo without a picture gets the body part of the game's own group (player_tattoos.by_group)
import collections                                                                                          # noqa: E402
import player_tattoos                                                                                       # noqa: E402
offer = list(app._tattoo_mod()[0].OFFER.values())
parts = collections.defaultdict(set)
for o in offer:
    if o['id'] in zone:
        parts[o['group']].add(zone[o['id']])
check(len(parts) >= 112 and all(len(v) == 1 for v in parts.values()), 'every group of the game sits on one body part only', [k for k, v in parts.items() if len(v) > 1])
more = player_tattoos.by_group(offer, zone)
check(len(more) == 67 and not set(more) & set(zone) and set(more.values()) <= set(app.TATTOO_ZONES), '67 more tattoos have their body part by their group', len(more))
check(all(more[o['id']] in parts[o['group']] for o in offer if o['id'] in more), 'each has the part of its own group')
check(all(o['id'] not in more for o in offer if o['group'] not in parts), 'a group nobody knows a tattoo of stays without a part')

root = os.path.dirname(here)
ps1 = open(os.path.join(root, 'update_app.ps1'), encoding='utf-8').read()
unix = open(os.path.join(root, 'tools', 'build_unix.sh'), encoding='utf-8').read()
check(all(x in ps1 for x in ('engine\\rims\\tattoos.json;engine\\rims', 'engine\\rims\\tattoos\\CREDITS.txt;engine\\rims\\tattoos', 'engine\\rims\\tattoos\\*.webp;engine\\rims\\tattoos'))
      and all(x in unix for x in ('engine/rims/tattoos.json:engine/rims', 'engine/rims/tattoos/CREDITS.txt:engine/rims/tattoos', 'engine/rims/tattoos/*.webp:engine/rims/tattoos')),
      'the Windows and the Mac/Linux builds carry tattoos.json, CREDITS.txt and the pictures')

print('%d passed, %d failed' % (ok, bad))
sys.exit(1 if bad else 0)
