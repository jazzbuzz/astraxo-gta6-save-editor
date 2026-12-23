# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Adds the trophy and challenge records of a 100% save to engine/unlocks.json ("platinum records").
They live in section 0x3000010d: a fixed list of 11 sets with the same ids in every save, each a list of records with a
done flag: achievements (54), action awards (16), cheat unlocks (62) and 8 challenge sets of 10 (212 in all). The catalog
keeps each set's exact text from the donor. The 8 challenge sets have no name the save gives away (their ids are no joaat
of the obvious words), so they are numbered. Trophies themselves are granted by the console, not the save.
Usage: python tools/add_records.py <decrypted save> [<more saves> ...]   (each set is taken from the most complete one)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import money

NAMES = {0: 'Achievements', 1: 'Action awards', 2: 'Cheat unlocks', **{k: 'Challenge set %d' % (k - 2) for k in range(3, 11)}}
best = {}                                            # per set: the most complete copy among all the donors given
for src in sys.argv[1:]:
    ents, secs, *_ = money._load(open(src, 'rb').read())
    txt = secs[money._sec(ents, money.SEC_RECORDS)]
    for k, (s0, e0) in enumerate(money._record_spans(txt)):
        if k not in NAMES:
            continue
        entry = json.loads(txt[s0:e0]); on = sum(1 for p in entry['$0x272d68ad'] if p['$0x5b6d61b8'])
        if k not in best or on > best[k]['on']:
            best[k] = {'idx': k, 'name': NAMES[k], 'id': entry['$0xe3232852']['$data'], 'entry': txt[s0:e0].decode('ascii'),
                       'pieces': len(entry['$0x272d68ad']), 'on': on, 'from': os.path.basename(os.path.dirname(src))}
out = [best[k] for k in sorted(best)]
# Platinum: every record finished, written exactly as the game writes a finished one (all 6825 finished records in 180
# saves: the progress object reduced to {"$type":"0x209f39e2"} and the flag on). Records still in progress carry counters
# instead; those become finished too, so a set no save had complete (Action awards) is complete as well.
DONE = {'$type': '0x209f39e2'}
for o in out:
    j = json.loads(o['entry'])
    for r in j['$0x272d68ad']:
        r['$0xb7440b46'] = dict(DONE); r['$0x5b6d61b8'] = True
    text = json.dumps(j, separators=(',', ':'))
    assert json.dumps(json.loads(text), separators=(',', ':')) == text and '.' not in text.replace('"$', '')   # exact, no floats left
    assert [r['$0xb96168ee'] for r in json.loads(text)['$0x272d68ad']] == [r['$0xb96168ee'] for r in json.loads(o['entry'])['$0x272d68ad']]
    o.update(entry=text, on=len(j['$0x272d68ad']))
for o in out:
    print('%2d %-16s id %s done %2d/%2d  from %s' % (o['idx'] + 1, o['name'], o['id'], o['on'], o['pieces'], o['from']))
print('all sets: %d/%d' % (sum(o['on'] for o in out), sum(o['pieces'] for o in out)))
path = os.path.join(HERE, '..', 'engine', 'unlocks.json')
cat = json.load(open(path, encoding='utf-8'))
cat.pop('saved_outfits', None)
cat['records'] = out
with open(path, 'w', encoding='utf-8') as f:
    json.dump(cat, f, separators=(',', ':'))
print('written', len(out), 'record sets')
