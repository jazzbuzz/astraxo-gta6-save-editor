# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""AI Detection cards (engine/npc_card.py, 2026-12-22): python -B -X utf8 engine/test_npc_card.py
Reads no save and nothing from the network. Every look of the 3D list and of our Characters page gets a card or an honest refusal; every
NPC code reads back through our own reader to exactly the card's pieces; nothing 18+ is in any card; every field comes from its source."""
import os
import json
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import characters as C            # noqa: E402
import npc_card as K              # noqa: E402
import npc_card_data as D         # noqa: E402
import share_route                # noqa: E402
import storydata                  # noqa: E402

N = [0]
BAD = []
LIKE = {}
MAKERS = re.compile(r'six\.mics|mic scripts|xeno|save garage|nothgm', re.I)     # 2026-12-22: named on GitHub only, never in the tool
BESIDE = [{'01add2ee', '0c065c44'}, {'a037e99f', '31ef8d0c', '54c8d2be'}, {'025dd593', '3edc3c10', 'f3c4b861'}, {'7b3af719', '75eb6957'}]


def check(ok, msg):
    N[0] += 1
    if not ok:
        BAD.append(msg)
        print('FAIL', msg)


HEX8 = re.compile(r'[0-9a-f]{8}')
ADULT = re.compile(r'lingerie|\bthong|g-?string|pasties|bondage|nipple|panties|knickers|bustier|corset|nudist|naked|\bnude\b|\bsexy\b|strip ?club|porn', re.I)


def main():
    # A. the data: 1,304 looks of the 3D list, each a look of the table; story lines name real missions; places only by exact name
    n3d = sum(len(v) for v in D.LOOKS.values())
    check(n3d == 1304, 'A1 the 3D list has 1,304 looks (%d)' % n3d)
    # (2026-12-22: or a street look whose head a story look took, SAME HEAD: its card is the story look's, characters._TAKEN)
    check(all((w, k) in C.CL.PRESETS or (w, C._TAKEN.get((w, k))) in C.CL.PRESETS for w in D.LOOKS for k in D.LOOKS[w]), 'A2 every look of the 3D list is a look of the table')
    check(all(K.card(w, k)['id'] == C._TAKEN[(w, k)] for w in D.LOOKS for k in D.LOOKS[w] if (w, k) in C._TAKEN), 'A2b ... whose card is the story look that took its head')
    check(all(HEX8.fullmatch(h) and kind in ('people', 'cast') for w in D.LOOKS for h, kind in D.LOOKS[w].values()), 'A3 hashes and kinds')
    mids = {m[0] for m in storydata.MISSIONS}
    check(all(m in mids for v in D.STORY.values() for m in v[3]), 'A4 every story mission is a mission of storydata')
    check(all(set(v[2]) <= {'g', 'm'} and v[2] for v in D.STORY.values()), 'A5 every story line names its source (g / m)')
    check(not any(ADULT.search(v[0]) for v in D.STORY.values()), 'A6 no story line has an 18+ word')
    for key, (areas, jobs) in D.WHERE.items():
        w, k = key.split('/')
        check((w, k) in C.CL.PRESETS and (areas or jobs), 'A7 a place for a real look: ' + key)

    # B. every card
    ids = K.ids()
    check(len(ids) >= 1304, 'B0 all looks: %d' % len(ids))
    made = hidden = 0
    for w, i in ids:
        try:
            c = K.card(w, i)
        except K.CardError as e:
            p = C.CL.PRESETS.get((w, i)) or {}
            check(e.code == 'npc_hidden' and C._NOT.search(p.get('name') or ''), 'B1 a refusal only for a look our page leaves out: %s/%s %s' % (w, i, e.code))
            hidden += 1
            continue
        made += 1
        tag = '%s/%s' % (w, i)
        p = C.CL.PRESETS[(w, c['id'])]
        lk = K._ours().get((w, c['id']))
        # the code reads back to the card's own pieces
        r = share_route.npc_decode(c['codes']['npc'])
        check(r['who'] == w, 'B2 code who ' + tag)
        for g in ('face', 'hair', 'body'):
            check(r['npc'][g] == [[k, s] for k, s in p.get(g) or ()], 'B3 code %s = the look %s' % (g, tag))
        check([k for k, _ in r['npc']['outfit']] == (c['codes']['clothes'] if c['dressed'] else []), 'B4 code clothes ' + tag)
        check(r['dressed'] == c['dressed'], 'B5 dressed ' + tag)
        check(r['npc']['name'] == share_route._clean_name(c['name'])[:40] or r['npc']['name'] and c['name'].startswith(r['npc']['name'][:8]), 'B6 code name ' + tag)
        # the name and every field from its source
        check(c['name'] == (lk['name'] if lk else K._clean(p['name']) or c['id']), 'B7 name from our page or the table ' + tag)
        st = D.STORY.get('%s/%s' % (w, c['id']))
        check(c['story']['line'] == (st[0] if st else None), 'B8 story line only from the data ' + tag)
        check(len(c['story']['missions']) == (len(st[3]) if st else 0), 'B9 missions only from the data ' + tag)
        check(c['story']['part'] in K.PARTS, 'B10 part ' + tag)
        # 2026-12-22 (the owner: other makers are credited on GitHub only): GTABase, which wants its name shown, exactly where a line is
        # its words; no other maker's name anywhere on a card
        check((c['story']['source'] == '(c) GTABase.com') == bool(st and 'g' in st[2]) and c['story']['source'] in (None, '(c) GTABase.com'), 'B11 GTABase named exactly where its words are ' + tag)
        check(not MAKERS.search(json.dumps(c, ensure_ascii=False)), 'B11a no other maker named on the card ' + tag)
        outfit = {k for k, _ in p.get('outfit') or ()}
        check(all(x['id'] in outfit and HEX8.fullmatch(x['id']) and x['can'] in ('shop', 'npc', 'no') for x in c['wears']), 'B12 wears are the look\'s own pieces ' + tag)
        check(all(x['place'] in (None, *K.SLOT_PLACE.values(), *K.GROUP_PLACE.values()) for x in c['wears']), 'B13 places ' + tag)
        # the closest pieces that can show (2.2.0): only for a piece that can't, each one this character really can wear, at the same
        # place or the one beside it, the same style first, never 18+, never the piece itself or one twice
        for x in c['wears']:
            like = x.get('like')
            check((like is not None) == (x['can'] == 'no'), 'B13a closest pieces exactly where the piece can not show ' + tag)
            for y in like or ():
                LIKE[y['how']] = LIKE.get(y['how'], 0) + 1
                check(set(y) == {'id', 'state', 'name', 'slot', 'pic', 'src', 'how'} and y['how'] in ('same', 'near') and HEX8.fullmatch(y['state']), 'B13b fields ' + tag)
                check(K._can(y['id'], w) == y['src'] in ('shop', 'npc') and K.item_id.made_for(int(y['id'], 16)) in (None, w), 'B13c %s can show it: %s' % (tag, y))
                check(y['src'] == 'shop' or y['state'] in K.npcwear.PIECES[y['id']]['states'], 'B13d an NPC piece in a way we have the drawing data of ' + tag)
                check(y['slot'] and (not x['slot'] or y['slot'] == x['slot'] or any({y['slot'], x['slot']} <= g for g in BESIDE)), 'B13e its place %s: %s' % (tag, y))
                check(not K._adult(y['id'], y['name']), 'B13f no 18+ piece ' + tag)
            check(len({y['id'] for y in like or ()} | {x['id']}) == len(like or ()) + 1 <= 6 and [y['how'] for y in like or ()] == sorted((y['how'] for y in like or ()), reverse=True), 'B13g ' + tag)
            if like is not None:
                LIKE['with' if like else 'without'] = LIKE.get('with' if like else 'without', 0) + 1
        face = {k for k, _ in p.get('face') or ()} | {k for k, _ in p.get('outfit') or ()}
        check(all(x['id'] in face for x in c['face']['pieces']), 'B14 face pieces are the look\'s ' + tag)
        for f in ('eyes', 'brows', 'beard', 'hair'):
            v = c[f]
            check(v is None or HEX8.fullmatch(v['id']), 'B15 %s %s' % (f, tag))
        check(c['hash'] == (D.LOOKS.get(w, {}).get(c['id']) or (None,))[0], 'B16 face hash from the 3D list ' + tag)
        check(c['tested'] in (None, 'ps5', 'players'), 'B17 tested ' + tag)
        # nothing 18+
        words = ' '.join([c['name'], *(x['name'] or '' for x in c['wears']), *c['other']])
        check(not ADULT.search(words), 'B18 no 18+ word in %s: %s' % (tag, ADULT.search(words) and ADULT.search(words).group(0)))
        check(not any(K._adult(x['id'], x['name']) for x in c['wears']), 'B19 no 18+ piece ' + tag)
        check(not set(c['codes']['clothes']) & {k for k, _ in p.get('outfit') or () if K._adult(k, K._piece_name(w, k))}, 'B20 no 18+ piece in the code ' + tag)
        # 2026-12-23 tattoo or make-up by the game's own place (tattoo_places.what), the role only where it says nothing; never armour
        import tattoo_places as TP
        check(all(TP.what(x['id']) in ('tattoo', '') for x in c['tattoos']) and all(TP.what(x['id']) in ('makeup', '') for x in c['makeup'])
              and all(re.fullmatch(r'[a-z]*', x['part']) for x in c['tattoos'] + c['makeup']), 'B21 tattoos and make-up by their place ' + tag)
    named = {}
    for w, i in (('lucia', 'vicki'), ('lucia', 'jada_watts'), ('lucia', 'ali')):
        try:
            named[i] = K.card(w, i)
        except Exception as e:                                       # pragma: no cover
            check(False, 'B21a card %s/%s: %r' % (w, i, e))
    if len(named) == 3:
        mk = {x['id']: x['part'] for x in named['vicki']['makeup']}
        check(mk.get('4ddc4266') == 'lipstick' and '4ddc4266' not in {x['id'] for x in named['vicki']['tattoos']}, 'B21b Vicki\'s 4ddc4266 is make-up (lipstick), not a tattoo')
        check('8cfc7d07' in {x['id'] for x in named['jada_watts']['tattoos']} and '271cfc79' in {x['id'] for x in named['ali']['tattoos']}, 'B21c real tattoos of women (Jada Watts 8cfc7d07, Ali 271cfc79) are under tattoos')
    # the page's own reader (ui/look-builder.js npcCode.read, the Look builder's "Add a code") takes every card's code back too
    node = shutil.which('node')
    check(bool(node), 'B22 node is here for the page reader check')
    if node:
        codes = {'%s/%s' % (c['who'], c['id']): c['codes']['npc'] for c in (K.card(w, i) for w, i in ids if not (K._ours().get((w, i)) is None
                 and C._NOT.search((C.CL.PRESETS.get((w, i)) or C.CL.PRESETS.get((w, C._SG.get((C.WHO.index(w), i)))) or {}).get('name') or '')))}
        js = os.path.join(tempfile.gettempdir(), 'axcard-%d.cjs' % os.getpid())
        open(js, 'w', encoding='utf-8').write(
            "const fs=require('fs'),vm=require('vm'),path=require('path');const ui=process.argv[2],I=JSON.parse(fs.readFileSync(0,'utf8'));"
            "const sb={console,setTimeout,clearTimeout,localStorage:{getItem:()=>null,setItem:()=>{}}};sb.window=sb;"
            "for(const f of ['look-builder-data.js','look-builder.js'])vm.runInNewContext(fs.readFileSync(path.join(ui,f),'utf8'),sb,{filename:f});"
            "const C=sb.LookBuilder.npcCode,o={};for(const [k,t] of Object.entries(I))o[k]=C.read(t);process.stdout.write(JSON.stringify(o));")
        try:
            out = json.loads(subprocess.run([node, js, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ui')], input=json.dumps(codes),
                                            capture_output=True, text=True, encoding='utf-8', timeout=300).stdout)
        finally:
            os.remove(js)
        bad = [k for k, t in codes.items() if out.get(k, {}).get('error') or out[k]['npc']['face'] != share_route.npc_decode(t)['npc']['face']
               or out[k]['npc']['outfit'] != share_route.npc_decode(t)['npc']['outfit'] or out[k]['who'] != C.WHO.index(k.split('/')[0])]
        check(len(codes) == made and not bad, 'B23 the page reader takes back all %d card codes (%d not: %s)' % (len(codes), len(bad), bad[:4]))
    check(made >= 1280 and hidden == 63, 'B21 cards %d, hidden %d' % (made, hidden))
    check(LIKE['with'] >= 5400 and LIKE['with'] > 5 * LIKE['without'] and LIKE['same'] >= 7000, 'B24 most pieces that can not show have a closest one that can: %s' % LIKE)
    emilio = {x['name']: x for x in K.card('jason', 'emilio_rayos')['wears']}
    shirt = emilio['Crewneck T-shirt']['like'][0]              # 2.2.0: the wardrobe's whole list, so a white one for his white one
    check(shirt['how'] == 'same' and shirt['name'].endswith('(White)') and emilio['Denim jacket']['like'][0]['how'] == 'same', 'B25 Emilio Rayos: his T-shirt and denim jacket in their own styles, the T-shirt white as his: %s' % shirt['name'])

    # C. our own ids and the 3D ids give the same card; refusals
    check(K.card('jason', 'cesar')['id'] == K.card('jason', 'cesar_navarro')['id'] == 'cesar_navarro', 'C1 our id and the table id')
    for args, code in ((('nobody', 'dook'), 'bad_request'), (('jason', 'No Such'), 'bad_request'), (('jason', 'not_a_look_x'), 'not_in_catalog'), (('jason', None), 'bad_request')):
        try:
            K.card(*args)
            check(False, 'C2 refused ' + repr(args))
        except K.CardError as e:
            check(e.code == code, 'C2 %r -> %s (%s)' % (args, code, e.code))
    # Raul: the named story character with missions from six.mics.dev and a place from the schedule list
    r = K.card('jason', 'raul')
    check(r['story']['line'] and [m['name'] for m in r['story']['missions']] == ['First Impressions', 'The Missing Link', 'The Cartel Heist', 'Fully Catered'], 'C3 Raul\'s missions')
    check(r['story']['where'] == ['Crosstown'] and r['story']['source'] == '(c) GTABase.com' and r['credit'] == ['(c) GTABase.com'], 'C4 Raul\'s place and source: GTABase alone')
    check(K.card('jason', 'dook')['wears'] and all(x['can'] == 'npc' for x in K.card('jason', 'dook')['wears']), 'C5 Dook\'s pieces are NPC clothes with drawing data')

    # D. piece cards
    p = K.piece_card('0x4928BA55')
    check(p['id'] == '4928ba55' and p['name'] == 'Jeans' and p['for'] == 'jason' and p['can']['jason'] == 'npc' and 'Dook' in p['wearers'], 'D1 Dook\'s jeans')
    p = K.piece_card('5f02af5b')
    check(p['can']['jason'] == 'shop' and p['pic'] and p['credit'] == [] and not MAKERS.search(json.dumps(p)), 'D2 a shop piece with its picture, no maker named')
    for bad in ('xyz', '123', None, '0x1234567890'):
        try:
            K.piece_card(bad)
            check(False, 'D3 refused ' + repr(bad))
        except K.CardError as e:
            check(e.code == 'bad_request', 'D3 %r bad_request' % (bad,))
    thong = next(k for (w, i), q in C.CL.PRESETS.items() for k, _ in q.get('outfit') or () if (K.item_id._type_of(int(k, 16))[0] or '').startswith('undiesgstring'))
    try:
        K.piece_card(thong)            # a G-string of a look's outfit (the game's type word undiesgstring)
        check(False, 'D4 an 18+ piece is refused')
    except K.CardError as e:
        check(e.code == 'npc_hidden', 'D4 an 18+ piece: npc_hidden')
    check(K.route({'who': 'jason', 'id': 'dook'})['card']['name'] == 'Dook' and K.route({'piece': '4928ba55'})['piece']['id'] == '4928ba55', 'D5 the route')
    c = K.card('jason', 'emilio_rayos')
    check(K.route({'who': 'jason', 'kits': [[x['id'], x['state']] for x in c['wears']]}) == {'ok': True, 'wears': c['wears']}, 'D7 the clothes of an NPC from ids: the card\'s own rows')
    check(K.wears('lucia', [[thong, '44e21c90'], ['deadbeef', '44e21c90']]) and all(x['id'] != thong for x in K.wears('lucia', [[thong, '44e21c90'], ['deadbeef', '44e21c90']])), 'D8 no 18+ piece among them')
    for bad in ({'who': 'jason', 'kits': []}, {'who': 'x', 'kits': [['deadbeef', '44e21c90']]}, {'who': 'jason', 'kits': [['deadbeef']]}, {'who': 'jason', 'kits': 'x'}, {'who': 'jason', 'kits': [['deadbeef', '44e21c90']] * 25}):
        try:
            K.route(bad)
            check(False, 'D9 refused %r' % (bad,))
        except K.CardError as e:
            check(e.code == 'bad_request', 'D9 bad_request')
    try:
        K.route([])
        check(False, 'D6 route refuses a list')
    except K.CardError as e:
        check(e.code == 'bad_request', 'D6 route bad_request')

    print('%s: %d checks, %d cards, %d hidden (18+), %d failed' % ('PASS' if not BAD else 'FAIL', N[0], made, hidden, len(BAD)))
    return 1 if BAD else 0


if __name__ == '__main__':
    sys.exit(main())
