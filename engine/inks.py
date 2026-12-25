# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
"""EVERY TATTOO OF THE GAME (Trial, 2026-12-24; the owner: "Literally get everything", "check tattoos ... you can press X and remove them all and add new ones").
Beside the 772 of the parlours (the Tattoo editor sells those) the game has 3,538 more: the ones its people wear (949), variants of them (1,999) and some nobody
names a wearer for (590). This module knows them: engine/others/inks.json (tools/gen_inks.py says what is in it). Reads no save, writes nothing.

HOW ONE GOES ON: as every other piece of another person (engine/headcodes.py): in the look records behind the body's pieces, in the outfit worn, with its
drawing record. The game keeps ONE tattoo at a place (its record names the place: left sleeve, right forearm, chest, neck ...: 841 of the 843 people of the
game that have tattoos wear at most one a place), so a tattoo takes the place of another person's one there; the parlours' own tattoos are items the character
owns and stay. A tattoo without a drawing record can't be written: rows() says so (go).

  places()   -> frozenset of the places (8 hex) of the tattoos that are not the parlours'
  place(kit) -> the place of such a tattoo or ''        known(kit) -> it is one of the list, the parlours' included
  worn_by(n) -> the tattoos of one of the game's people (allparts.exact: they go on with the person)
  rows()     -> the page's list: {'places': [...], 'zones': [...], 'rows': [[id, name, zone, place, owner, who, picture], ...], 'sets': [[person, name, who,
                [row, ...]], ...], 'shop': [the parlours' ids that have a picture of this list], 'parlour': {each of the parlours' ids: its zone}}. name '': the list only calls it "NPC tattoo <id>"; owner 3 worn by the
                game's people, 4 a variant, 0 not known who wears it; who: 'b' women and men, '' it can't be written; picture: /pic/j/<id>.webp"""
import json
import os
import threading

import others_data

_L, _LOCK = {}, threading.Lock()


def _list():
    if not _L:
        with _LOCK:
            if not _L:
                try:
                    with open(os.path.join(others_data.FOLDER or others_data.folder(), 'inks.json'), encoding='utf-8') as f:
                        d = json.load(f)
                    rows, places = d['rows'], d['places']
                    at = {r[0]: r for r in rows}
                    got = {'places': places, 'zones': d['zones'], 'rows': rows, 'sets': d['sets'], 'at': at,
                           'place': {r[0]: places[r[3]] for r in rows if r[4] not in (1, 2)}}
                except (OSError, ValueError, KeyError, IndexError, TypeError) as e:      # (the public source without the lists: the tool knows the parlours' only)
                    others_data.missing('inks', e)
                    got = {'places': [], 'zones': [], 'rows': [], 'sets': [], 'at': {}, 'place': {}}
                # (one place has 33 tattoos and no drawing record for any of them: nothing can be written there, so it is no place of ours)
                got['only'] = frozenset(got['place'][r[0]] for r in got['rows'] if r[5] and r[0] in got['place'])
                got['place'] = {k: p for k, p in got['place'].items() if p in got['only']}
                _L.update(got)
    return _L


def places():
    return _list()['only']


def place(kit):
    return _list()['place'].get(kit, '')


def worn_by(person):
    """The tattoos one of the game's people wears (the number of the big list of people): [kit, ...], only those that can be written."""
    L = _list()
    if 'by' not in L:
        L['by'] = {p: [L['rows'][k][0] for k in ks if L['rows'][k][5] and L['rows'][k][4] not in (1, 2)] for p, _, _, ks in L['sets']}
    return L['by'].get(person, [])


def known(kit):
    return kit in _list()['at']


_ROWS = {}


def rows():
    if not _ROWS:
        import allparts as AP
        L, pics = _list(), AP._pics('j')
        out, new, shop = [], {}, []
        for n, (kit, name, zone, at, owner, who, _) in enumerate(L['rows']):
            if owner in (1, 2):
                if kit in pics:
                    shop.append(kit)
                continue
            new[n] = len(out)
            out.append([kit, name, zone, at, owner, who, int(kit in pics)])
        sets = [[p, name, who, [new[k] for k in ks if k in new and out[new[k]][5]]] for p, name, who, ks in L['sets']]
        _ROWS.update(places=L['places'], zones=L['zones'], rows=out, sets=[s for s in sets if s[3]], shop=shop, parlour={r[0]: r[2] for r in L['rows'] if r[4] in (1, 2)})
    return _ROWS
