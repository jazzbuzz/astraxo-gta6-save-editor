# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 BRIDGE (ROUND5 B3): the greyed ready outfits of the game's outfit list, as the Character
Studio's figure can wear them. A ready outfit the Outfits page greys out (neon_outfits.named_blocked: pieces the character does not own,
story clothes, a piece Save Garage's check refuses) can still go on through "Wear it now" (wear_now.py), piece by piece: the figure's way.
For each such outfit of one character: which of its pieces Wear it now would refuse in this save (wear_now.ask, the same answer the
paste box and the share codes get), their names, and whether what goes on dresses the character (legs, and Lucia's chest: wear_now's
own 'only' rule). One call for all of them; read only, nothing is written. Measured on save05 (Lucia 86, Jason 77 greyed outfits)."""
import money as M
import neon_outfits as NO
import npcwear as NW
import wear_now as WN

WHO = ('lucia', 'jason')
GO = ('shop', 'npc')                                 # the ways the page puts a piece on with (ui/app.js ozFigGo; 'owned' is no promise for this save)


def _name(k):
    try:
        return M.garment_names().get(k) or ''
    except Exception:              # names are for the eye only
        return ''


def left(b, nth):
    """{outfit number (str): {'off': [kit], 'names': [name], 'dress': bool}} for the greyed outfits of character nth; {} for a save
    Wear it now can't read."""
    nth = 1 if nth in (1, 'jason', '1') else 0
    try:
        blocked = NO.named_blocked(b, nth)
    except Exception:
        return {}
    if not blocked:
        return {}
    offer = {o['n']: o for o in NO.named_offer(nth)}
    per, every, per_state = {}, {}, {}
    for n in blocked:
        o = offer.get(n)
        if not o:
            continue
        ks = [('%08x' % k, '%08x' % st) for k, st in o['kits']]
        per[n] = ks
        per_state.update(ks)
        every.update(ks)
    # the figure's own way, as the page asks it (ui/app.js ozFigGo: share_look_code -> any_piece with the save): each outfit read as an
    # outfit code (anypiece._set), then this save's answer for all of them at once (anypiece.here with wear_now.ask). A story piece the
    # character doesn't own goes on as its drawn piece (way 'npc'); what can't go on has no way
    import anypiece as AP
    try:
        sets = {n: AP._set(nth, ks, '') for n, ks in per.items()}
        AP.here({'items': [], 'outfits': list(sets.values())}, lambda q, kits: WN.ask(b, q, kits))
    except Exception:
        return {}
    try:
        WN.ND._fresh(WN.WearError)
        _, secs, _, _, _, ia, ii = NW._sections(b)
        s = WN._state(secs, ia, ii, nth)
    except Exception:
        return {}

    def place(it):
        u = it.get('use') if isinstance(it.get('use'), dict) else None
        k = it['id'] if it.get('way') in GO else (u or {}).get('id') or it['id']
        p = NW.PIECES.get(k)
        return p['slot'] if p and p['body'] == WHO[nth] else (it.get('place') or {}).get('slot') or WN._place(nth, s, k)
    out, offs = {}, {}
    for n, x in sets.items():
        go = [it for it in x['items'] if it.get('way') in GO and it.get('id')]
        off = [it for it in x['items'] if it not in go]
        at = {place(it) for it in go}
        offs[n] = off
        out[str(n)] = {'off': [it.get('id') or '' for it in off], 'names': [str(it.get('name') or _name(it.get('id') or '') or str(it.get('id') or '?').upper()) for it in off],
                       'dress': bool(at & WN.LEGS) and (nth == 1 or bool(at & WN.CHEST))}
    # why the pieces stay off (wear_now's refusal codes: story_garment, npc_only, stall_locked ...), so the card can say what to do instead
    try:
        why = WN.ask(b, nth, list({it['id']: per_state.get(it['id']) for o in offs.values() for it in o if it.get('id')}.items()))
    except Exception:
        why = {}
    for n, off in offs.items():
        out[str(n)]['why'] = sorted({(why.get(it.get('id') or '') or (None, 'none'))[1] or 'none' for it in off})
    return out
