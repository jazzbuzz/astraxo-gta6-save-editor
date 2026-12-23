# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""Two pieces of one character that show the same name AND the same colour name but are different codes get told apart, where the names
are made (Astra XO by JazzBuzz, GPL-3.0). 2026-12-22, the owner's players: the Final Chapter vests 9300B144 and 4C172372 both showed
as "Gilet Biker", colour "black"; "Baseball cap" "Navy" twice (models hatcapcasual_mr1_001 and _006). Nothing is guessed: what tells
them apart is what the data says, the model's own number ("Baseball cap", "Navy, style 6"), else their place in the list ("style 2", "black 2").

tiles(tiles, look): the Outfit studio's / Look builder's styles of one character (outfit_builder.static): of tiles of other models with
  the same name, the colour of the same name gets ", style N" ("Navy, style 6"; N: the model's number, or 2, 3 ... when it has none or
  two share it; no colour name: "style N"). The tile keeps the piece's own name (test_outfit_builder B holds the names to it);
  two colours of one tile with the same name get " 2", " 3" (look[id]['tone']; without a colour name: "style 2").
colours(item): a pasted piece's card (anypiece): its colours of the same name get " 1", " 2" ... in their order (the card marks its own one
  by id); the piece's own colour keeps the word the text named (test_anypiece C3b: "the colour word picks the colour")."""
import re

_NUM = re.compile(r'_(\d{3})(?=$|[:_])')


def _num(k):
    m = _NUM.search(str(k or '').split(':')[1] if ':' in str(k or '') else str(k or ''))
    return int(m.group(1)) if m else None


def tiles(tiles, look):
    """In place; returns how many names and colours were told apart."""
    by = {}
    for t in tiles:
        for h in t.get('ids') or ():
            tone = ((look.get(h) or {}).get('tone') or '').strip().lower()
            by.setdefault((t['name'].strip().lower(), tone), []).append((t, h))
    changed = 0
    for (name, tone), xs in sorted(by.items()):
        if len({h for _, h in xs}) < 2:
            continue
        own = []
        for t, h in xs:
            if t not in own:
                own.append(t)
        if len(own) > 1:                                 # other models: the tile's name, by the model's number (no colour name: the colour's)
            nums = [_num(t.get('k')) for t in own]
            ok = all(n is not None for n in nums) and len(set(nums)) == len(nums)
            for i, t in enumerate(sorted(own, key=lambda t: (_num(t.get('k')) if ok else 0, str(t.get('k'))))):
                if not ok and i == 0:
                    continue
                n = _num(t.get('k')) if ok else i + 1
                for h in t.get('ids') or ():                 # the name stays the piece's own (test_outfit_builder B), its colour says which
                    if look.get(h) is not None and (look[h].get('tone') or '').strip().lower() == tone:
                        look[h]['tone'] = '%s, style %d' % (look[h]['tone'], n) if look[h].get('tone') else 'style %d' % n
                changed += 1
        for t in own:                                    # one model, two colours of one name: the second is "Navy 2"
            hs = [h for u, h in xs if u is t]
            for i, h in enumerate(hs[1:], 2):
                if look.get(h) is not None:
                    look[h]['tone'] = '%s %d' % (look[h]['tone'], i) if look[h].get('tone') else 'style %d' % i
                    changed += 1
    return changed


def colours(item):
    """In place on {'colours': [{'id', 'name'}]}; returns how many names were told apart."""
    cs = item.get('colours') or []
    seen = {}
    for c in cs:
        if c.get('name'):
            seen.setdefault(c['name'].strip().lower(), []).append(c)
    changed = 0
    for xs in seen.values():
        if len({c.get('id') for c in xs}) < 2:
            continue
        for i, c in enumerate(xs, 1):
            c['name'] = '%s %d' % (c['name'], i)
            changed += 1
    return changed
