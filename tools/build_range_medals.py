# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Build engine/range_medals.json: the shooting-range stats of a game-written save with all 42 gold medals, as the text
tokens that save holds, for engine/neon_medals.py (Trial "Gold medals: shooting range", 2026-12-05).

Which stats (research 2026-12-05 on the owner's SARC0003: Neon Tide 0.6.25's "Set all medals" changed 532 stat values,
all in the stats section 0x0635cbd9, from 0; the 100% save below has every one of them):
  - every stat whose owner is one of the 12 challenge owners or the 2 range owners (556 in the 100% save);
  - the 10 story-owner stats Neon Tide changed with them (totals: medals won, the range's 100% completion, ...).
A challenge is (challenge owner, weapon qualifier) with a medal stat (group 0x456ae73c, base 0x88b7a27f): 42 of them,
medal 4 (gold) in the 100% save.

Run: python tools/build_range_medals.py "<a decrypted 100% save (JSAV)>"
Reads the save only; writes engine/range_medals.json."""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import money  # noqa: E402

CHALLENGE_OWNERS = (0x00167f88, 0x29e41e4c, 0x2da06564, 0x39c71eea, 0x4f07285c, 0x646a68fc, 0x8e14fb43, 0x9d80e001,
                    0xab5f3da1, 0xc74f6967, 0xd7e7a910, 0xe93f1518)
RANGE_OWNERS = (0x7267abb1, 0xa510dffc)
STORY = 0x5b5eeffe
STORY_KEYS = (('$0x40ee3695', 0x27f23e0f, 0), ('$0x40ee3695', 0x3568f5fe, 0), ('$0x40ee3695', 0x44e36b1d, 0),
              ('$0x40ee3695', 0x5f717f1a, 0), ('$0x40ee3695', 0xa740f858, 0), ('$0x40ee3695', 0xb39d03a1, 0),
              ('$0x40ee3695', 0xcc1c74f4, 0), ('$0x40ee3695', 0xd283bea7, 0x0ae92ecd), ('$0x40ee3695', 0xd283bea7, 0xb6145e61),
              ('$0x0d49085d', 0xd3526971, 0x3568f5fe))
MEDAL = ('$0x456ae73c', 0x88b7a27f)


def main(path):
    b = open(path, 'rb').read()
    ents, secs, *_ = money._load(b)
    txt = secs[money._sec(ents, money.SEC_STAT)]
    import neon_medals
    table = neon_medals._table(txt)            # {(group, base, qual, owner): (row, token)}
    keys = sorted(k for k in table if k[3] in CHALLENGE_OWNERS + RANGE_OWNERS)
    keys += [(g, bh, q, STORY) for g, bh, q in STORY_KEYS]
    missing = [k for k in keys if k not in table]
    if missing:
        raise SystemExit('the save lacks %d of the stats' % len(missing))
    medals = [k for k in keys if (k[0], k[1]) == MEDAL and k[3] in CHALLENGE_OWNERS]
    if len(medals) != 42 or any(table[k][1] != '4' for k in medals):
        raise SystemExit('not a save with all 42 gold medals')
    out = {'_about': "Shooting-range stats of a game-written save with all 42 gold medals (engine/neon_medals.py, Trial "
                     "\"Gold medals: shooting range\"). rows: [group, base, qualifier, owner, value as the save's text]. "
                     "Built by tools/build_range_medals.py; our own research, the stat list matching what Neon Tide 0.6.25's "
                     "\"Set all medals\" changes.",
           'source_sha1': hashlib.sha1(b).hexdigest(),
           'rows': [[g, '%08x' % bh, '%08x' % q, '%08x' % o, table[(g, bh, q, o)][1]] for g, bh, q, o in keys]}
    dst = os.path.join(HERE, '..', 'engine', 'range_medals.json')
    with open(dst, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=0)
        f.write('\n')
    print('%d stats, 42 gold medals -> %s' % (len(keys), os.path.normpath(dst)))


if __name__ == '__main__':
    main(sys.argv[1])
