# Contains material from VIce Studio by Loomirr, GPL-3.0 (https://github.com/Loomirr/VIceStudio): the method below (an NPC
# piece goes on together with its full drawing record) and the data in engine/npcwear_data.py and engine/npcclothes_data.py.
# VIce Studio is an unofficial modified version of Save Garage. Based on Save Garage by NotHGM
# (https://github.com/NotHGM/save-garage): the model and the wearers of each piece (its npcpiecedata.py), drawing records of
# its charlooks. Both GPL-3.0; see NOTICE.md. The code is Astra XO's own.
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Clothes of characters (Trial, 2026-12-16): a piece of another character's clothes that no shop of the game sells goes
on Jason together with its drawing data. First case: Dook's "cross patch" jeans, 0xC3EEC7E4. With only the piece's code in
the outfit (what this editor and Save Garage wrote until now) the PS5 showed camo shorts instead.

NPC CLOTHES (2.1.9, its own Wardrobe tab; the owner, 2026-12-19: many more pieces, for Jason AND Lucia): beside the 17 of
  engine/npcwear_data.py, every piece of engine/npcclothes_data.py (tools/gen_npcclothes_data.py says which and why: 118 on
  2026-12-19, 84 for Jason and 34 for Lucia; 2.1.16: 125, the 7 chains and bracelets Save Garage 1.66.0 built drawing records
  for, after many players reported that such NPC jewellery does not show; each with a drawing record from VIce Studio, Save Garage, its PS5-confirmed Niko
  Bellic recipe, or the game's own bytes in a real save; a piece without one is never offered). They go on the same way as the
  17, with every check below, for the character whose body they are made for. A drawing record that sits in the game's own
  part of the cache (entries 0..11) already, as the exact text of ours, is used as it is ('kept': the game drew that piece in
  that save before); any other text there is still 'cache_conflict'. The cache has 10 places for such records (entries
  12..21): with the game's own clothes there, fewer; each piece takes one (offers() 'places', read() 'free'). Since 2.1.17
  a record that finds none of them goes after the last entry instead (PAST ENTRY 22, read() 'past'), for Lucia and Jason
  alike (CACHE ROOM there: the owner's decision of 2026-12-20).

WHICH WAY VICE STUDIO'S AUTHOR SAW WORKING (read in VIce Studio's source, 2026-12-16, src/npc_wear.rs)
  Two ways, both reported by him for a PS5:
  * "wear now" (wear_rendered): its panel marks "Dook's jeans" (C3EEC7E4 and 4928BA55: "This style appeared on Jason's
    current look") and "Wear Dook's party outfit" ("The outfit appeared on Jason") as seen on a PlayStation. Its test
    local_cross_patch_jeans shows what it writes for C3EEC7E4: in Jason's worn record 9d26590d the bottoms go out and the
    jeans (state base) go in at the end; Jason's wardrobe gets a row for the jeans, marked worn, with the jeans' state, and
    the old bottoms' row is no longer marked worn; the jeans' full drawing record goes into the render cache $0xcabbe057
    at entry 19, in place of an empty entry. It refuses unless both outfit pointers already name 9d26590d ("Choose an
    unsaved outfit in-game first"). A worn-kit code alone "did not display the jeans on PS5" (its own words).
  * a saved outfit (README: "Dook's cross-patch jeans and Kodak's 1800 chain working together on a saved outfit for
    regular Jason. I tested that combo on PS5."): the piece in a saved outfit, its record in the cache, a wardrobe row not
    marked worn; the player then picks the outfit in the game.
  This module follows the first way (the one his panel marks for the jeans themselves), as exactly as our checks allow.
  Two differences, both on purpose:
  * the cache: an empty entry 12..21 that is exactly the game's empty entry (charlooks.EMPTY_ENTRY) is taken first, never
    entry 0..11 or 22. VIce appends after entry 22 when 12..21 are full; none of the 377 game-written saves read on this PC
    on 2026-12-16 had a cache longer than 23 entries, so until 2.1.16 that was refused here ('no_cache_room'). Since 2.1.17
    it is done here too, after ROOM, up to CACHE_MAX entries, for both characters (PAST ENTRY 22 below; a wider read of
    2026-12-20 found longer caches of Lucia's in 5 console downloads). VIce's own place for each piece (_AT, from its
    place_render_record) is used when it is empty.
  * VIce also points the game's "remembered bottoms" (a row of another section) at the jeans when such a row exists
    (sync_jeans). Not done here: only PlayerAppearance and the inventory change. Whether the game needs it is not known.
  2026-12-19: the jeans written this way (the owner's slot SARC0001 of session 20261219-014009) showed on his PS5.

A SAVED OUTFIT WORN NOW (2026-12-19; the owner: users should "just wear it and it will show", no wardrobe step)
  Until then a save where the character wears one of the 11 saved outfits (both pointers on that slot) was refused
  ('not_worn'), as VIce Studio refuses it ("Choose an unsaved outfit in-game first"). Now the game's own wardrobe step is
  done first, where the save allows it. The evidence (read only):
  * what the game writes at that step: the owner's SARC0001 as his PS5 loaded it (session 20261219-012208, the copy it
    uploaded; Jason's entry as in that session's download) and as the game saved it after he changed one piece at a
    wardrobe (session 20261219-014009): both pointers went from the saved outfit ca6379ea to 9d26590d; 9d26590d, which
    held the saved outfit's six kits, lost the old top and got the new piece at the end; the saved outfit stayed as it
    was; in Jason's clothing table only the two pieces' worn marks (and the new one's state) changed; the render cache
    did not change. The PS5-proven jeans above were written on that after-save.
  * 9d26590d holds the saved outfit's kits while it is worn: of 420 distinct saves on this PC (2026-12-19), Jason wears a
    saved outfit in 80; 9d26590d holds exactly its kits in 57 and the same kits in another order in 3. The other 20 hold
    other clothes there (states other editors made: an outfit put in and worn without 9d26590d).
  So when 9d26590d holds the same kits as the saved outfit worn (any order), both pointers go to 9d26590d (the game's
  pointer text, nothing else of the entry) and the pieces go on as above. The same kits are worn either way (in another
  order in 3 of those saves: the order the game itself wrote in 9d26590d, kept), so only the pieces should change on
  screen. The saved outfit is never touched: it stays in the wardrobe as the player saved it. Refused,
  nothing changed: 'saved_differs' when 9d26590d holds other kits than the saved outfit worn (which of the two the game
  draws is not known, so either way could change more than the pieces); 'not_worn' when the pointers name clothes the
  game picked for the moment (a context slot: boxers, swim shorts, a towel, a mission's clothes; 81 of the 420 saves, the
  second pointer on 9d26590d in each) or two different outfits. Not done: VIce's second way for the outfit worn now (the
  piece into the saved outfit itself): VIce refuses it for the outfit worn ("Reopen the saved outfit before preparing its
  clothes"); what its author saw on a PS5 was an outfit prepared that way and then picked in the game.

WHAT IT WRITES, for each character asked for (Lucia and Jason since 2.1.9), in two sections and nowhere else
  PlayerAppearance 9653b39d, the character's entry: the kits of the worn record 9d26590d (a piece of the same wardrobe
  slot goes out, the new one goes in at the end; the look's face, hair and body kits and every other piece stay) and, for
  each piece, its record (written(): THE HIDE LISTS) in the render cache (an empty entry 12..21, then an empty entry past
  22; else ROOM's place; else 2.1.17 a new entry after the last one: CACHE ROOM below; an entry that holds the piece already
  is kept, or written again with our record when it differs, in 12..21 only, and since 2.1.17 past 22 where it holds a
  record of ours: never a second one); for a
  saved outfit worn, the two pointers; 2.1.11 with long pants on Jason, his body sliders in his look records (THE LEGS).
  Inventory d3f59a5e, the character's clothing table: the piece's row marked worn with the piece's state (a new row,
  exactly as the wardrobe writes one, when it has none; 2.1.17, a look's clothes of Character Swap: its GUID is the one
  characters._fit_guid gives, not a random one, so that look's way back knows the rows it added); every other row of that
  slot marked worn is no longer marked worn. Nothing is deleted but the wardrobe rows of a piece whose place ROOM gives a
  new one (below).
  Refused with no change: a save not laid out as known ('layout'), pointers on clothes the game picked or on two outfits
  ('not_worn'), a saved outfit worn that 9d26590d does not hold ('saved_differs'), no empty cache entry left, no
  record there that nothing uses any more (ROOM) and CACHE_MAX entries already (2.1.17; 'no_cache_room'), a place asked
  free that can't be (FREE A PLACE; 'not_free'), two worn pieces or wants in one slot ('slot_twice'), a cache entry of the
  piece twice, or in the game's own part (0..11, 22) with another text than ours ('cache_conflict'; past 22 since 2026-12-27 written again),
  a wardrobe row of the piece in another slot, twice, or in a locker ('row_conflict'; 2.1.17 also a row GUID Character
  Swap asks for that the save has already: never seen), more than 60 kits ('too_many'), the item cap
  ('items_limit'), a piece of the other body ('wrong_body'), an unknown piece or state ('unknown_kit', 'bad_state'), wants
  not in the page's form ('bad_request'). The result is read back (both sections parsed against the plan, the cache
  entries as exact text, every other section byte for byte; 'verify_failed' otherwise); the same wants again change
  nothing.
THE HIDE LISTS (2.1.10, 2026-12-19; a user's PS5: with Dook's jeans on, Jason's bare thighs showed through the front of the
  jeans on both legs when he ran)
  Each state of a drawing record lists what the piece hides while it is worn ($0x35ff19d7): one row per layer of the body or
  of other clothes, {"$key": the layer, "$data": 8 words, the parts of that layer it hides}, the layers rising. The legs skin
  is layer e0622b84 (Save Garage's charlooks: "the arms and legs skin, layers b4d9d470 and e0622b84"); the long pants the
  game wrote itself hide almost all of it (the Niko recipe's cargo pants 0e88fd75, PS5-confirmed: a row e0622b84 in all 21
  states). VIce's records hold these lists misread: VIce's row j is the game's words 10j..10j+8 (one word of each row is
  lost, the last rows run into what follows the list). The game reads every row as it stands, a layer and 8 words: the
  owner's PS5 saved the jeans' record again on 2026-12-19 (session 20261219-095953, SARC0001) with nothing changed but
  these lists, VIce's rows sorted by their key, in all 21 states. None of them has a row of layer e0622b84 (the keys are
  00000000, 000003f2, 397a7c2f, ffffffff ...), so the game draws the legs under the jeans and they show where the cloth
  moves away (running). All 438 lists of two rows or more in VIce's records fit that misreading; every such list of a
  piece not from VIce's data in the real saves on this PC (42 distinct) and in Save Garage's records (99) is in the
  game's form.
  written(), what is written and read back: a list of VIce's is replaced by the exact text of the list of the same state
  (same layer, same body, as many rows) in a record of another source (the Niko recipe, a real save, Save Garage) when,
  read VIce's way, that list gives exactly VIce's words, and only one list does (MENDED: the states mended). records()
  keeps every text as its source has it. 2026-12-19: 257 lists of 13 pieces, all 21 states of Dook's three jeans and of
  eight more long pants, all 13 of both sneakers (the Niko recipe's cargo pants and sneakers give them). About a tenth
  of the words written in them are not in VIce's data at all: 1,861 of 19,557, 268 of them layer keys (in 22 lists of
  the sneakers the legs key e0622b84 itself); they come from the Niko cargo pants' and sneakers' lists, whose every
  other word is VIce's. That changes only how the piece is drawn, never the save's layout. VIce's other lists
  stay as they came: one word in ten is lost and no list known here gives it back, so those 29 pieces (the other long
  pants, tops, the jacket, the boots) may still show skin or other clothes through them. A save that holds the piece's
  record as written before (VIce's text, or the game's re-sort of it) in 12..21 gets the mended one at "Put it on"
  ('refreshed').
  Later on 2026-12-19 the owner's PS5 still showed skin with TEST 11 (the mended jeans). Read since (Save Garage's 3D
  index of the game's files at savegarage.dev, by NotHGM; the session downloads): Jason's own legs are mesh
  1bbf2872888814fb on layer e0622b84, the mesh of all 39 mr1 legs-skin records (another character's legs skin changes
  the skin, never the shape); his own long pants (the Slinger jeans a3201269, dress, cargo, tactical pants) hide
  e0622b84 with the very mask the mended jeans carry, the dress, cargo and tactical pants with the same 10 rows. TEST 11
  went onto the PS5 right after the 2.1.9 jeans (VIce's lists) had been played in the same game session (session
  20261219-102815), so whether the game uses a cache record's lists at all is only known once it is loaded after a
  fresh start. The body sliders move 26 helper bones of the legs that only the body is skinned to (no garment's skin
  has them), so thinner sliders pull the legs inside a garment (TEST 13B, 13C).
ROOM (2.1.11; a user's tab: "No room left on Jason: all 10 places for drawing data in this save are taken", every Put
  it on greyed). Each piece put on takes a place 12..21 for its record, and a piece taken off later (in the game, or by
  another piece of its slot) leaves its record there. So when no empty place is left, a piece takes the place of a
  record of ours that nothing uses once the asked pieces are on: one of our pieces in the text this editor or VIce wrote
  (or the game's re-sort of it); never a piece whose record is the game's own bytes (source 'game': the game writes the
  same record for one bought in a shop; a review of the first rule found 98 of its 99 places were such caps and hats,
  two of them on the item wheel), never a kit of a Character Swap look (91 of our 135 pieces are clothes of some look),
  never a kit of a story outfit (engine/sgx/outfitdata.py: a mission may put it on; 13 of our pieces, 2 in no look),
  never 0..11 or 22, never a kit going on either character in the same step (2.1.17 CACHE ROOM: a record of ours past 22,
  in a longer cache, by the same rules as one in 12..21). Nothing may use it: its kit (hex, signed
  or unsigned decimal, all compared on 32 bits: the item wheel keeps ids signed) is in no record of either character
  but that entry (the outfit worn as planned, a saved outfit, a look record, the story's records), in no row of the
  other character, in no row marked worn (the rows this edit unmarks counted off), in no locker, in the inventory only
  as its own wardrobe rows, in no other section of the save, and those rows' guids are named nowhere else. Its wardrobe
  rows go out with it (else the game could pick the piece without its record: it draws in camo then). The log says
  'gave' and 'gaveName' (2.2.0 SPARE: the list was full, that record gave its place: stay_on.spare);
  'reused', 'over' and 'overName' (that piece); the page says "Made room: <piece> taken out. Put it on here again any
  time."; the way back puts the record and the rows back. read()'s 'free' counts those places, and each piece on says
  'frees' (its place is free once a piece of its slot goes on instead: the page counts it). In the 425 different saves
  on this PC (2026-12-19) Jason's 12..21 held 188 records of our pieces (183 of them the game's own bytes), 1 free by
  this rule; Lucia's held 38 (36 of a look), none free, and she had no empty place in 12 saves (a look's 7 kits and 3 of
  our pieces she wears). With none: until 2.1.16 'no_cache_room'; since 2.1.17 a new entry after the last one (below).
PAST ENTRY 22 (2.1.17, Trial; the owner's lead, 2026-12-20: a look takes most of 12..21, Dook's 11 face pieces fill it, so his
  own clothes found no place for their records and did not show)
  CACHE ROOM, the same for Lucia and Jason (the owner's decision of 2026-12-20, after he was told that for Jason no save the
  game wrote shows it: "Just fix it"). Where each record goes (_spots, _plan_one): an empty place 12..21 (VIce's own place
  first, _AT), then an empty entry past 22 (the game's empty entry; none on this PC); else ROOM's place (a record of ours
  nothing uses, in 12..21 or past 22); else a NEW entry after the last one, in the order the pieces go on, never more than
  CACHE_MAX (45) entries in all; else 'no_cache_room', and the page shows FREE A PLACE's list of the places, those past 22
  too ('places').
  The evidence (read only):
  * a read of 572 distinct saves on this PC (2026-12-20: the editor's downloads, Save Swap, backups, test data): Jason's
    caches are all exactly 23 entries (570 saves); Lucia's are 23 in 559 and longer in 11 (27 entries in 7, then 32, 35, and
    45 in 2), 5 of those 11 console downloads, so written by the game itself; no save on this PC holds an NPC garment with
    its record past 22.
  * Save Garage's working-save layouts (engine/sgx164/charlooksworn.py, the game's own bytes) keep Valentina's dress 280ef171,
    necklace, earrings, rings and watch past 22 (5 of her 7 pieces, a cache of 34 entries; players saw her work on PS5 and
    Xbox), and the community Nicole (charlooks, 1.59.1) 6 of her 9 outfit records past 22 in a cache of 45 entries (CACHE_MAX;
    4 players, PS5); the Hulk working save keeps Jason's cache at 23 entries.
  * Save Garage notes (charlooks.py REDRAW_ZONE1) that the game reads hair colour and body shape from entries 0..11: never
    written here.
  * the look writer this editor ships (engine/sgx164/charlooks.py _cache_seq) already writes past 22 for Character Swap: what
    does not fit into 12..21 follows entry 22, Jason's caches too for looks with more than 10 drawn pieces.
  So for Lucia there is game-written precedent; for Jason there is none, and he gets the same room on the owner's decision.
  Entries 0..11 and 22 are never written; entries past 22 of another piece are never written over; one of this very piece
  (a record of ours in any of its texts, _ours: the game re-sorts the hide lists when it saves; since 2026-12-27 any text) is kept or
  'refreshed', as in 12..21. read() finds such a record wherever it is ('on': 'same'), counts the places past 22 (empty or
  ROOM's) in 'free' and says how many more entries can still go after the last one ('past'); 'places' lists 12..21 and every
  entry past 22 (FREE A PLACE). The way back takes out exactly the entries this added ('past' in the log's 'back', while they
  are still the last ones and as written: 'stale' otherwise) and puts back a record ROOM took over past 22 ('cache'), so the
  file comes back byte for byte. NOT KNOWN: whether the game draws a record past 22 that this editor put there (for Jason no
  save the game wrote is laid out so at all); the owner's PS5 test (Jason as Dook with his own outfit: 7 pieces, most of
  them past 22) decides it. Until then: Trial.
THE LEGS (2.1.11, Trial; the owner's PS5, 2026-12-19: TEST 13B's thin body sliders kept Jason's skin inside Dook's
  jeans, TEST 14C's milder ones were "perfect": no skin front, back or sides while walking and running, the legs look
  good). Long pants: a piece of Jason's whose base style hides more than half of the regions of his legs skin (layer
  e0622b84) that any of our records hides (237): 12 pieces, 206 each (shoes hide 34); or (the owner's call: 8 more keep
  VIce's misread hide lists with no legs row, Jeans style 14 A to D among them) a bottoms piece whose garment model is
  long trousers: its type 'pants...' but not 'pantscropped', no shorts (the model from our data, else from Save
  Garage's garment families). Together all 20 bottoms of Jason's, slot 7b3af719. When long pants go on Jason and he
  has his own look on (the Characters page reads 'own', the same sliders in every look record with a face), TEST 14C's
  body sliders go in with the Body editor's own writer
  (characters.apply 'shape', the sliders alone): weight thigh, calf and butt -0.3, weight hip -1, muscle thigh, calf
  and butt 0.2, muscle hip 0, thigh upper width 0 (LEGS_SLIM); a layer where he has a kit at that value or thinner keeps
  his. Checked: every other section byte for byte, in PlayerAppearance only the kits of his records, the Characters page
  reads those sliders. With a look on, or other sliders in some of his records, or his look not read, the legs stay as
  they are ('kept', 'legsWhy' 'look' | 'body' | 'layout'; read()'s 'legsOk' says so before). Review of e52a7d5: a layer
  the Body editor sets in the same Prepare stays as he asks (the app names them: {'inv': 1, 'legs': 'keep', 'layers'}),
  and his own kits the slimmer legs replace ('legsReplaced') are kept on this PC by the app (engine/app.py THE LEGS'
  KEPT SLIDERS), so his own legs back gives them back exactly ({'inv': 1, 'legs': 'own', 'mine': {layer: kit}}).
  His own legs back: a piece of a long pants' slot that is not long pants put on him with none of ours left worn, or
  {'inv': 1, 'legs': 'own'} (the page's "Give Jason his own legs back", offered by read()'s 'legsBack'), or (engine/
  app.py, legs_after) any part of the editor changing what he wears in that slot after he wore long pants of ours, so
  that he wears none of them: each layer holding exactly LEGS_SLIM's kit gets his own kit back (kept by the app), else
  none; a kit of his own stays (one of his at exactly that value cannot be told from ours). The log says 'legs' ('slim' | 'own' | 'kept' with 'legsWhy') and 'legsLayers'; the
  way back puts his records' kits back byte for byte (his earlier sliders with them).
FREE A PLACE (2.1.15, Trial; users still saw "No room left on Jason: all 10 places for drawing data in this save are
  taken" after ROOM, as a dead end). read()'s 'places' says what holds each place 12..21 (_places): empty; a piece of ours
  nothing uses (ROOM takes it over by itself); a piece of ours worn now, in saved outfits (their numbers), or both; a
  story outfit's piece; a Character Swap look's face, hair, body or clothes; the game's own drawing data (or one of ours
  the game wrote itself, source 'game'); ours but named elsewhere (the item wheel, a locker, the other character). Only a
  piece of ours worn or in saved outfits can be freed, and only when that frees its place: {'inv': 0 | 1, 'free': kit}
  takes it out of the outfit the character has on (9d26590d) and out of every saved outfit that names it, and its
  wardrobe rows are no longer marked worn (they stay in the wardrobe); then nothing else may name it, so ROOM takes the
  place over for a new piece in the same edit (and takes its rows out then, as ROOM says). The engine checks each such
  request again on the save (_frees: never the game's own, a story outfit's piece or a look's); else 'not_free', nothing
  written. Taking off long pants of ours gives Jason his own legs back (THE LEGS). Checked: every other section byte for
  byte, in PlayerAppearance only those records' kits (each without exactly that piece), in the inventory only those worn
  marks. The log's 'freed' names each piece ('off', 'savedIn'); the way back puts the records and the marks back.
  On the 551 different saves of this PC (2026-12-20, release 2.1.14's rules): Jason never had all 10 places taken (free:
  10 in 269 saves, 9 in 182, 8 in 61, at least 2 in all); Lucia had in 15 (a Character Swap look's 7 face, hair and body
  entries and 3 pieces of ours: worn now in 9, clothes of that look in 6). So most users meet "No room" when their picks
  take the free places, or with a look on.
  2.1.17 CACHE ROOM (PAST ENTRY 22): with records after entry 22, 'places' lists those entries too, one place each after
  12..21 (an empty one past 22 is 'empty' there), and a record of ours past 22 is told, freed and taken over by the very
  same rules; entries 0..11 and 22 are never listed, freed or written. Since a full 12..21 leaves room after the last entry
  until the cache has CACHE_MAX entries, the page shows the list (and its steps) only when that room is gone too.
THE WAY BACK: the log's 'back' is a kept copy of what was there before (worn kits, cache entries, 2.1.17 the entries put
  after the last one ('past'), row flags and states, the rows added, the rows ROOM took out, the pointers when a saved
  outfit was worn). undo(b, back) puts it back while
  the save still holds exactly what apply wrote ('stale' otherwise); the pointers go back only to a saved outfit that
  still holds the kits the worn record gets back.
NOT KNOWN (why it is a Trial): the jeans this editor wrote showed on the owner's PS5 (2026-12-19) on a save that already
  wore 9d26590d; a save where this editor moved the pointers off a saved outfit has not been loaded on a PS5 yet (the
  game's own step writes the same pointer text, above), and no other piece was tried. The records are VIce's, made from
  the game's Xbox files, not taken from a PS5 save (one game-written PS5 record of Dook's sunglasses 8d05cdc0 on this PC
  has the same drawables but other print tags and three bytes 255 where VIce's has 0), their hide lists misread (THE
  HIDE LISTS: mended where the game's text is known; whether the mended jeans hide the legs on a PS5 is not seen yet).
  The game may rebuild the cache, drop the row, or take the piece off when clothes are changed in the game.
"""
import base64
import hashlib
import json
import re
import zlib

import money as M
import neon_outfits as NO
import npcclothes_data as D2
import npcwear_data as D
import play_as as PA
from sgx import featurelib as fl
from sgx import outfitdata as OD
from sgx164 import bodysliders as BS
from sgx164 import charlooks as CL

SEC_LOOKS, SEC_INV = 0x9653b39d, 0xd3f59a5e
WHO = ('lucia', 'jason')
WORN = '9d26590d'
SAVED = frozenset('%08x' % k for k in CL.OUTFIT_SLOTS)    # the 11 saved-outfit slots (A SAVED OUTFIT WORN NOW)
POINTER = b'{"$data":"0x%s"}'                             # a pointer's value, as the game writes it
BASE = '44e21c90'
# ONE VEST ROW (2026-12-27; Save Garage 1.64.0 by NotHGM found it, money.py has his words): the game keeps one vest at the wardrobe's place for torso
# armour; with more rows there it falls back to the black one when the save loads. The 482 real saves of this PC never have a vest there that no
# shop sells. So a vest put on here is worn with its drawing data and gets no wardrobe row (a player's save has it so, and that vest did show). Up to
# 2.6.2 it got one: that row goes out again only when the vest is worn and another vest hangs there too (with its data it stays on without the
# row); alone it stays, and so does one that is not worn: the player can put it on in the game.
VEST_SLOT = '9fd13851'
BLANK = CL.EMPTY_ENTRY                     # the game's empty cache entry, byte for byte
ZONE = range(12, 22)                       # the entries a piece may take (22 is the reserved one; 2.1.17: and past 22, _spots)
THEIRS, THEIRS_LAST = ('9925c067', 'd49a5421', 'aa762282', '7a4cdfc3'), ('bcc9a791',)      # the places of what the game keeps in 0..11 and at 22 itself (_plan_one)
CACHE_N = 23                               # a cache's length as the game writes it (all of Jason's on this PC; Lucia's in 559 of
                                           # 570 saves): the entries past 22 start here
CACHE_MAX = 45                             # 2.1.17 PAST ENTRY 22: never more entries in all (Nicole's PS5-seen cache)
KITS_MAX = 60                              # Neon Tide / VIce: the most kits an outfit record holds
ITEMS_MAX = 5832                           # neon_weapons.ITEMS_MAX: the most Items the game is known to load
# VIce's place_render_record: the entry it puts each piece in when that one is empty (19 for the rest)
_AT = {'2413b688': 17, 'ac629c44': 18, '958612ae': 19, '4928ba55': 19, 'f612293f': 20, '6c1832c8': 21}
SEEN = frozenset({'c3eec7e4', '4928ba55'})  # pieces VIce Studio's author marks as seen on a PS5 (wear now)
SEEN_OUTFITS = frozenset({'dook_party'})    # "Wear Dook's party outfit", marked the same
SLOT_NAME = {'7b3af719': 'Bottoms', '85fc2386': 'Shoes', '025dd593': 'Top', '022bd537': 'Jacket', 'a94cdcc3': 'Necklace',
             '5f8d7725': 'Piercing', '01add2ee': 'Watch', '0c065c44': 'Bracelet', '259c49af': 'Rings', '671df70d': 'Glasses',
             # 2.1.9 the other slots of the wardrobe (neon_outfits.custom_slots), for the NPC clothes
             'f3c4b861': 'Top', '1023711e': 'OnePiece', '106d71ba': 'Jacket', 'f3d6b88d': 'Jacket', '74b680fb': 'Socks',
             'a037e99f': 'Hat', '31ef8d0c': 'Hat', '54c8d2be': 'Hat', '1078a25f': 'Headphones', 'f5da1b9e': 'Gloves',
             '3edc3c10': 'Underwear', '75eb6957': 'Underwear', '9fd13851': 'Armour'}
# 2.1.9 the page's groups, by wardrobe slot, in the page's order (tools/gen_npcclothes_data.py GROUPS: the same)
GROUPS = (('tops', ('025dd593', 'f3c4b861', '1023711e')), ('jackets', ('106d71ba', '022bd537', 'f3d6b88d')),
          ('bottoms', ('7b3af719',)), ('shoes', ('85fc2386', '74b680fb')), ('hats', ('a037e99f', '31ef8d0c', '54c8d2be', '1078a25f')),
          ('glasses', ('671df70d',)), ('jewellery', ('a94cdcc3', '5f8d7725', '01add2ee', '0c065c44', '259c49af')),
          ('gloves', ('f5da1b9e',)), ('under', ('3edc3c10', '75eb6957')), ('armour', ('9fd13851',)))
GROUP_OF = {s: g for g, ss in GROUPS for s in ss}
CREDIT = 'VIce Studio by Loomirr (GPL-3.0)'
HEX = re.compile(r'[0-9a-f]{8}')
TOKEN = re.compile(r'-?[0-9]{1,20}|true|false')         # a clothing table value as the game writes it (ROOM's undo)
KIT_FIRST = re.compile(rb'\{"\$0x65121749":\{"\$data":"0x[0-9a-f]{8}"\}')   # a cache entry starts with its kit (charlooks._kitid)
# THE HIDE LISTS: a record's states; a state's name, its own layer and its list of what it hides; one row of that list
STATES, STATE, LAYER, HIDE = '$0xebacf18c', '$0x3eaddcd7', '$0x1d52bc91', '$0x35ff19d7'
HIDE_ROW = re.compile(rb'\{"\$content":"int_array","\$key":"0x([0-9a-f]{8})","\$data":\[((?:"0x[0-9A-F]{8}",){7}"0x[0-9A-F]{8}")\]\}')
LEGS = 'e0622b84'                          # the layer of the legs skin
_RECS = {}
_WRITTEN = {}
MENDED = {}                                # written(): {kit: [the states whose hide list is mended]}


class NpcWearError(M.SaveError):
    """code: one of the words in the module text; detail: the piece (hex) or the character, when there is one."""
    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code, self.detail = code, detail


def records():
    """{kit: its record (bytes)}: the 17 of engine/npcwear_data.py (the exact text of VIce's cast-layers.json lines) and the
    NPC clothes of engine/npcclothes_data.py (the exact text at their source); each checked against its RECORD_SHA. What
    is written (and read back as 'same'): written()."""
    if not _RECS:
        got = {}
        for mod in (D, D2):
            part = dict(zip(mod.ORDER, zlib.decompress(base64.b64decode(''.join(mod.RECORDS_Z))).split(b'\n')))
            if (len(part) != len(mod.ORDER) or set(part) & set(got)
                    or any(hashlib.sha256(v).hexdigest() != mod.RECORD_SHA[k] for k, v in part.items())):
                raise NpcWearError('layout', 'data')
            got.update(part)
        _RECS.update(got)
    return _RECS


PIECES = {p['kit']: p for p in (*D.PIECES, *D2.PIECES)}
OUTFITS = {o['id']: o for o in D.OUTFITS}
_ANY = {}


def piece(kit):
    """2026-12-24 ANY PIECE (Trial; engine/anywear.py): what a code is for this writer, or None: {'kit', 'name', 'place' (the game's place,
    drawings.place), 'slot' (the shop item's own wardrobe slot, else the one of its place: drawings.slot_of; '' = the wardrobe has none: a
    belt, a badge, a tail), 'states', 'body' ('lucia' | 'jason' | '': both or not said; a piece of the other body is allowed), 'src', 'model'}.
    The 142 of PIECES with their own data first (their records win: test_any_wear compares them with drawings'), then the game's drawing
    records (engine/drawings.py). No record: None (never an invented one)."""
    k = str(kit or '').lower().removeprefix('0x')
    if not HEX.fullmatch(k):
        return None
    p = PIECES.get(k)
    if p is not None:
        import drawings as DR
        return dict(p, place=DR.place(k) or p.get('place', ''))
    if k not in _ANY:
        import drawings as DR
        from sgx import items as SI
        got = None
        if DR.has(k):
            import headcodes as HC
            import allparts as AP
            place = DR.place(k)
            it = SI.ITEMS.get(int(k, 16)) or {}
            x = AP.piece(k)
            got = {'kit': k, 'name': (x or {}).get('name') or 'Piece %s' % k.upper(), 'place': place,
                   'slot': it.get('s') if it.get('s') and it.get('k') in ('clothing', 'piercing') else DR.slot_of(place),
                   'states': DR.states(k), 'body': HC.body(k), 'src': 'drawings', 'model': (x or {}).get('model') or '', 'wearers': []}
        _ANY[k] = got
    return _ANY[k]


def record_of(kit):
    """The drawing record this writer puts in for a piece: written()'s for the 142, else the game's own bytes (drawings.record), or None."""
    return written().get(kit) or (None if kit in PIECES else __import__('drawings').record(kit))


def hide_lists(rec):
    """[(state, layer, (start, end) of its hide list in rec, [[layer, 8 words]] or None when a row is not in the form)] of
    a record's states, in its order; [] when the record is not laid out so (nothing of it is mended then)."""
    try:
        top = [(vs, ve) for k, vs, ve in fl.members(rec, 0) if k == STATES]
        if len(top) != 1:
            return []
        out = []
        for sa, _ in fl.elements(rec, top[0][0]):
            m = {}
            for k, vs, ve in fl.members(rec, sa):
                m.setdefault(k, []).append((vs, ve))
            if any(len(m.get(k, ())) != 1 for k in (STATE, LAYER, HIDE)):
                return []
            st, ly = (re.fullmatch(rb'\{"\$data":"0x([0-9a-f]{8})"\}', rec[slice(*m[k][0])]) for k in (STATE, LAYER))
            if not st or not ly:
                return []
            rows = []
            for ra, rz in fl.elements(rec, m[HIDE][0][0]):
                r = HIDE_ROW.fullmatch(rec[ra:rz])
                if not r:
                    rows = None
                    break
                rows.append([int(r.group(1), 16)] + [int(w[3:11], 16) for w in r.group(2).split(b',')])
            out.append((st.group(1).decode(), ly.group(1).decode(), m[HIDE][0], rows))
        return out
    except (fl.FeatureError, IndexError, ValueError):
        return []


def game_form(rows):
    """True for a hide list in the game's own form: every row a layer and 8 words, the layers rising."""
    return all(len(r) == 9 for r in rows) and all(a[0] < b[0] for a, b in zip(rows, rows[1:]))


def misread(game, vice):
    """True when the hide list `vice` is the list `game` read VIce's way: as many rows, its row j the game's words
    10j..10j+8 (the words past the list's end are other data: not compared)."""
    n, words = len(game), [w for r in game for w in r]
    return n == len(vice) and len(words) == 9 * n and all(len(r) == 9 for r in vice) and all(
        words[10 * j + i] == vice[j][i] for j in range(n) for i in range(9) if 10 * j + i < 9 * n)


def written():
    """{kit: the record as this editor writes it}: records() with VIce's hide lists mended where a record of another
    source gives the game's text (THE HIDE LISTS); MENDED says which states."""
    if not _WRITTEN:
        src, known = records(), {}
        for k, rec in src.items():
            if PIECES[k].get('src', 'vice') != 'vice':
                for st, ly, (a, z), rows in hide_lists(rec):
                    if rows and len(rows) > 1 and game_form(rows):
                        known.setdefault((PIECES[k]['body'], st, ly, len(rows)), {})[rec[a:z]] = rows
        out, mended = {}, {}
        for k, rec in src.items():
            edits = []
            if PIECES[k].get('src', 'vice') == 'vice':
                for st, ly, (a, z), rows in hide_lists(rec):
                    if rows and len(rows) > 1:
                        texts = [t for t, g in known.get((PIECES[k]['body'], st, ly, len(rows)), {}).items() if misread(g, rows)]
                        if len(texts) == 1:
                            edits.append((a, z, texts[0]))
                            mended.setdefault(k, []).append(st)
            out[k] = M._splice(rec, edits) if edits else rec
        MENDED.clear()
        MENDED.update(mended)
        _WRITTEN.update(out)
    return _WRITTEN


def picture(kit):
    """The file stem of this editor's own picture of a piece, or None. 2.1.9: none of these pieces has one yet; the page
    draws Save Garage's picture where the build shows them (its pic/sg route), else a plain placeholder. A list of our own
    pictures of these pieces goes here (engine/rims/clothes, served by /pic/g/<stem>.webp)."""
    return None


# ------------------------------------------------------------------------------------------------- THE LEGS (2.1.11)
LEGS_SLIM = {'5cd3731a': -0.3, 'b9cb66e9': -0.3, '767601ee': -0.3, '6dd0c267': -1.0,     # weight: thigh, calf, butt, hip
             '90dcc65a': 0.2, '3d021a99': 0.2, '127bfc6a': 0.2, '19e080d1': 0.0,          # muscle: thigh, calf, butt, hip
             '1bf7abf8': 0.0}                                                                # thigh: upper width (TEST 14C)
_SLIDERS = {}
_LONG = {}


def sliders():
    """{kit: (layer, value)} of the game's body-shape table (sgx164/bodysliders.py, the Body editor's)."""
    if not _SLIDERS:
        _SLIDERS.update({k: (s['id'], round(v, 1)) for s in BS.DATA['sliders'] for v, k in s['opts']})
    return _SLIDERS


def slim_kits():
    """{layer: kit} of THE LEGS' values (TEST 14C)."""
    by = {x: k for k, x in sliders().items()}
    return {layer: by[(layer, round(v, 1))] for layer, v in LEGS_SLIM.items()}


def _legs_hidden(rec, state=BASE):
    """How many regions of the legs skin (layer e0622b84) the hide list of the record's `state` hides (0 without a legs
    row), or None when the record has no such state or its list is not read."""
    for st, _, _, rows in hide_lists(rec):
        if st == state:
            return None if rows is None else sum(bin(w).count('1') for r in rows if r[0] == int(LEGS, 16) for w in r[1:])
    return None


def model_of(kit):
    """The piece's garment model ('pantsjeans_mr1_014'): our data's, else Save Garage's garment families (engine/sgx, by
    NotHGM: its key 'J:<model>[:<style>]'), else ''."""
    m = PIECES[kit].get('model') or ''
    if not m:
        from sgx import garmentfamilies as GF
        v = GF.VARIANTS.get(kit)
        m = v[0].split(':')[1] if v and v[0].count(':') >= 1 else ''
    return m


def long_pants(kit):
    """THE LEGS: a piece of Jason's that is long pants. By its drawing data: its base style hides more than half of the
    regions of his legs skin that any of our records hides (written(): 237; 12 pieces, 206 each; shoes hide 34). Or by its
    model (the owner's call, 2026-12-19: 8 more keep VIce's misread hide lists): a bottoms piece whose garment type is long
    trousers, 'pants...' but not 'pantscropped' (no shorts). Together all 20 bottoms of Jason's."""
    if not _LONG:
        recs, every = written(), [0] * 8
        for rec in recs.values():
            for _, _, _, rows in hide_lists(rec):
                for r in rows or ():
                    if r[0] == int(LEGS, 16):
                        every = [a | w for a, w in zip(every, r[1:])]
        half, got = sum(bin(w).count('1') for w in every) / 2, {}
        for k, rec in recs.items():
            kind = model_of(k).split('_')[0]
            got[k] = PIECES[k]['body'] == 'jason' and ((_legs_hidden(rec) or 0) > half or (
                GROUP_OF.get(PIECES[k]['slot']) == 'bottoms' and kind.startswith('pants') and kind != 'pantscropped'))
        _LONG.update(got)                              # built here, then put in at once (the server has threads)
    return bool(_LONG.get(kit))


def _long_slots():
    """The wardrobe slots of the long pants (THE LEGS): a piece of one of them that is not long pants gives the legs back."""
    return {PIECES[k]['slot'] for k in PIECES if long_pants(k)}


def offers():
    """What can be put on: {'characters': {'lucia': [piece...], 'jason': [piece...]}, 'outfits': [...], 'groups': [the page's
    groups in order], 'places': how many places for drawing data a cache has (entries 12..21), 'credit'}. A piece: kit, name,
    model, slot, slotName, group, states, base (the state a single pick uses), wearers (at most 6), more (how many more), seen
    (VIce's author saw it on a PS5), shop False, inv (0 Lucia, 1 Jason), src (where its drawing record is from), pic (our own
    picture's stem, picture()), slims (THE LEGS: long pants, Jason's legs get slimmer). An outfit: id, name, who, inv,
    pieces [{kit, state}], seen."""
    out = {'lucia': [], 'jason': []}
    for p in (*D.PIECES, *D2.PIECES):
        w = list(p['wearers'])
        out[p['body']].append({'kit': p['kit'], 'name': p['name'], 'model': p['model'], 'slot': p['slot'],
                               'slotName': SLOT_NAME.get(p['slot'], 'Piece'), 'group': GROUP_OF.get(p['slot'], 'tops'),
                               'states': list(p['states']), 'base': BASE, 'wearers': w[:6], 'more': p.get('more', 0) + max(0, len(w) - 6),
                               'seen': p['kit'] in SEEN, 'shop': False, 'inv': WHO.index(p['body']), 'src': p.get('src', 'vice'),
                               'pic': picture(p['kit']), 'slims': long_pants(p['kit'])})
    fits = [{'id': o['id'], 'name': o['name'], 'who': o['who'], 'inv': 1, 'seen': o['id'] in SEEN_OUTFITS,
             'pieces': [{'kit': k, 'state': s} for k, s in o['pieces']]} for o in D.OUTFITS]
    return {'characters': out, 'outfits': fits, 'groups': [g for g, _ in GROUPS], 'places': len(ZONE), 'credit': CREDIT}


# ------------------------------------------------------------------------------------------------- reading a save
def _sections(b):
    try:
        ents, secs, gaps, head, tail = M._load(b)
        return ents, secs, gaps, head, tail, M._sec(ents, SEC_LOOKS), M._sec(ents, SEC_INV)
    except (M.SaveError, ValueError, IndexError, TypeError, AttributeError):
        raise NpcWearError('layout', 'sections')


def _kitid(e):
    try:
        return CL._kitid(e)
    except fl.FeatureError:
        raise NpcWearError('layout', 'cache')


def _spots(entries):
    """2.1.17 CACHE ROOM: the places for drawing records of a cache, in order: 12..21, then every entry past 22 (a longer
    cache). Never 0..11 or 22."""
    return list(ZONE) + list(range(CACHE_N, len(entries)))


_TYPED = {}


def _typed_slots(nth):
    """{item: slot} six.mics.dev's clothes list suggests for the pieces made for character nth's body."""
    if nth not in _TYPED:
        rig = ('fr1', 'mr1')[nth]
        _TYPED[nth] = {i: v[3] for i, v in NO.known_ids().items() if isinstance(i, int) and i > 0 and v and v[1] == rig and v[3]}
    return _TYPED[nth]


def _record_kits(t, who, slot):
    """[(kit, state)] of the character's record `slot` (hex), or None when it is not there exactly once or a kit is not in
    the game's text form."""
    try:
        m = CL._entry(t, who)
        found = []
        for ra, _ in fl.elements(t, m[CL.K_SAVED][0]):
            if t[ra] != ord('{'):
                continue
            rm = {k: (vs, ve) for k, vs, ve in fl.members(t, ra)}
            if t[slice(*rm.get('$key', (0, 0)))] != b'"0x%s"' % slot.encode():
                continue
            if CL.K_KITS not in rm or t[rm[CL.K_KITS][0]] != ord('['):
                return None
            kits = []
            for ka, kz in fl.elements(t, rm[CL.K_KITS][0]):
                k = CL.KIT.fullmatch(t[ka:kz])
                if not k:
                    return None
                kits.append((k.group(1).decode(), k.group(2).decode()))
            found.append(kits)
    except (fl.FeatureError, KeyError, IndexError, ValueError):
        return None
    return found[0] if len(found) == 1 else None


def _kits_texts(t, who):
    """{record key (hex): ((start, end) of its kits array, its text)} of every record of the character's entry (THE LEGS:
    what the sliders changed, and the way back)."""
    m = CL._entry(t, who)
    out = {}
    for ra, _ in fl.elements(t, m[CL.K_SAVED][0]):
        if t[ra] != ord('{'):
            continue
        rm = {k: (vs, ve) for k, vs, ve in fl.members(t, ra)}
        key = re.fullmatch(rb'"0x([0-9a-f]{8})"', t[slice(*rm['$key'])]) if '$key' in rm else None
        if not key or CL.K_KITS not in rm or t[rm[CL.K_KITS][0]] != ord('['):
            continue
        k = key.group(1).decode()
        if k in out:
            raise NpcWearError('layout', WHO[1])
        out[k] = (rm[CL.K_KITS], bytes(t[slice(*rm[CL.K_KITS])]))
    return out


def _kits_form(text):
    """True for a record's kits array exactly as the game writes it (every kit in its text form, nothing else)."""
    try:
        parts = [text[a:z] for a, z in fl.elements(text, 0)]
    except (fl.FeatureError, IndexError, ValueError):
        return False
    return text == b'[' + b','.join(parts) + b']' and all(CL.KIT.fullmatch(x) for x in parts)


def _jason_legs(t):
    """(Jason's body sliders {layer: kit} of his base look record, THE LEGS on: every layer of LEGS_SLIM at its value or
    thinner, one of them exactly at it)."""
    shape = {CL.SLIDER_KITS[k]: k for k, _ in (_record_kits(t, WHO[1], '%08x' % PA.BASE) or []) if k in CL.SLIDER_KITS}
    sl, slim = sliders(), slim_kits()
    return shape, (all(x in shape and sl.get(shape[x], (x, 9.0))[1] <= v + 1e-9 for x, v in LEGS_SLIM.items())
                   and any(shape.get(x) == k for x, k in slim.items()))


def _legs_ok(b):
    """THE LEGS can go in: Jason has his own look on, the same sliders in every look record with a face (characters.read)."""
    import characters as C
    try:
        r = {x['inv']: x for x in C.read(b)}.get(1) or {}
    except Exception:  # noqa: BLE001 - read only: a save the Characters page can't read gets no slimmer legs
        return False
    return not r.get('problem') and r.get('now') == 'own' and bool(r.get('shapeSame'))


def _worn_now(t, s):
    """The kits the character wears now: the record both pointers name (9d26590d, or a saved outfit)."""
    p = s['ptr'][0]
    return list(s['worn'][1]) if p in (None, WORN) else (_record_kits(t, WHO[1], p) or [])


def _takeover(t, s, nth):
    """None when character nth wears the worn record (both pointers on 9d26590d); the saved outfit's slot (hex) when both
    pointers name one of the 11 saved-outfit slots and the worn record holds the same kits (A SAVED OUTFIT WORN NOW);
    NpcWearError otherwise: 'not_worn', 'saved_differs', or 'layout' when that saved outfit can't be read."""
    act, pref = s['ptr']
    if (act, pref) == (WORN, WORN):
        return None
    if act != pref or act not in SAVED or None in s['pspans']:
        raise NpcWearError('not_worn', WHO[nth])
    kits = _record_kits(t, WHO[nth], act)
    if kits is None:
        raise NpcWearError('layout', WHO[nth])
    if not kits or sorted(kits) != sorted(s['worn'][1]):
        raise NpcWearError('saved_differs', WHO[nth])
    return act


def _state(t, inv_txt, nth):
    """Everything apply needs of character nth, read strictly: {'worn': (span, [(kit, state)]), 'cache': (span, [entry]),
    'spans': [entry spans], 'ptr': (active, preferred), 'pspans': their value spans, 'closet': neon_outfits._closet(...),
    'slots': {item: slot}}."""
    who = WHO[nth]
    try:
        PA._where(t, nth)                               # one entry, the five look records plain, pointers and cache there
        st = CL.worn_state(t, who)
    except (PA.PlayAsError, fl.FeatureError, KeyError, ValueError, TypeError):
        raise NpcWearError('layout', who)
    if not st['kits'] or st['kits'][1] is None or not st['cache']:
        raise NpcWearError('layout', who)
    span, entries = st['cache']
    if len(entries) < CACHE_N:
        raise NpcWearError('layout', who)
    for e in entries:
        _kitid(e)
    spans = [(a, z) for a, z in fl.elements(t, span[0])]
    if [bytes(t[a:z]) for a, z in spans] != entries:
        raise NpcWearError('layout', who)
    ptr = tuple(st['ptr'].get(k, (None, None))[1] for k in (CL.K_ACTIVE, CL.K_LAST))
    pspans = tuple(st['ptr'].get(k, (None, None))[0] for k in (CL.K_ACTIVE, CL.K_LAST))
    try:
        invs = M._invs(inv_txt)
        cl = NO._closet(invs[nth], nth)
    except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        cl = None
    if cl is None:
        raise NpcWearError('layout', who)
    # the slot of each worn kit: the wardrobe rows (the game's own slot column), else this editor's clothing list, else
    # six.mics.dev's suggestion for the piece's type on this body (12 game-written saves wear Jason's bottoms fffc9516,
    # which only that list places); a kit no list places (a look's face, hair, body) is never taken out
    slots = dict(_typed_slots(nth))
    slots.update(NO._piece_slots(nth))
    for x in sorted(cl['rows'], key=lambda x: x['where'] == 'wardrobe'):       # 2.2.0: a piece in a locker too (the black body armour
        slots[x['item']] = x['slot']                                           # vests 63eebfa8 of Jason, aa9decef of Lucia, in up to 3): its wardrobe place counts
    for k, p in PIECES.items():
        slots[int(k, 16)] = int(p['slot'], 16)
    return {'worn': st['kits'], 'cache': st['cache'], 'spans': spans, 'ptr': ptr, 'pspans': pspans, 'closet': cl, 'slots': slots}


def read(b, legs=True, extra=()):
    """[{'inv', 'who', 'problem' (None | code), 'worn' (both pointers on 9d26590d), 'saved' (None | the saved outfit worn
    now that "Put it on" takes over, its slot), 'why' (None | 'not_worn' | 'saved_differs': why nothing can go on now),
    'free' (places a piece can take: the empty ones and those of ROOM, in 12..21 and, 2.1.17 CACHE ROOM, past 22: _spots),
    'past' (2.1.17 PAST ENTRY 22: how many records can still go after the last entry, CACHE_MAX in all, for both
    characters), 'on': [{'kit', 'state', 'name', 'record' ('same' | 'other' |
    'none'), 'row' ('worn' | 'stored' | 'none'), 'frees' (ROOM: its place is free too once a piece of its slot goes on
    instead)}], 'legs' ('slim': THE LEGS' sliders on Jason, else None), 'legsBack' (they are on and he wears no long pants
    of ours: the page offers his own legs back), 'legsOk' (THE LEGS can go in: his own look, the same sliders in his look
    records), 'places' (2.1.15 FREE A PLACE: what holds each place 12..21, and 2.1.17 each entry past 22, _places)}] for
    Lucia and Jason: which of the
    pieces are in the worn record now and whether their drawing record is there. legs False (2.1.17): 'legsOk' False
    without asking the Characters page (its reader puts a look's clothes on through this module: _verify reads with legs
    False, so the two never call each other in a loop). extra (2026-12-24 ANY PIECE): kits of other pieces with a drawing record that
    'on' names too when they are worn ('row' 'none' for a piece without a wardrobe slot)."""
    try:
        _, secs, _, _, _, ia, ii = _sections(b)
    except NpcWearError:
        return []
    recs, out = written(), []
    for nth, who in enumerate(WHO):
        try:
            s = _state(secs[ia], secs[ii], nth)
            saved, why = None, None
            try:
                saved = _takeover(secs[ia], s, nth)
            except NpcWearError as e:
                if e.code == 'layout':
                    raise
                why = e.code
        except NpcWearError as e:
            out.append({'inv': nth, 'who': who, 'problem': e.code, 'worn': False, 'saved': None, 'why': None, 'free': 0, 'past': 0,
                        'on': [], 'legs': None, 'legsBack': False, 'legsOk': False, 'places': []})
            continue
        entries, others = s['cache'][1], [x for k, x in enumerate(secs) if k not in (ia, ii)]
        (wspan, kits), on = s['worn'], []
        for k, st in kits:
            if k not in PIECES:
                if k in extra and piece(k):
                    have = [e for e in entries if _kitid(e) == k]
                    rows = [x for x in s['closet']['rows'] if x['item'] == int(k, 16)]
                    on.append({'kit': k, 'state': st, 'name': piece(k)['name'],
                               'record': 'none' if not have else 'same' if have == [record_of(k)] else 'other',
                               'row': 'none' if not rows else 'worn' if any(x['worn'] for x in rows) else 'stored', 'frees': False})
                continue
            have = [e for e in entries if _kitid(e) == k]
            rows = [x for x in s['closet']['rows'] if x['item'] == int(k, 16)]
            at, sl = [i for i in _spots(entries) if _kitid(entries[i]) == k], s['slots'][int(k, 16)]
            # ROOM: its place is free for another piece once a piece of its slot goes on instead (the page counts it)
            frees = bool(at) and any(i == at[0] for i, _ in _room(
                secs[ia], entries, secs[ii], nth, s['closet'], others, [(nth, '00000000', BASE, '%08x' % sl)], (),
                (wspan, CL._text([x for x in kits if s['slots'].get(int(x[0], 16)) != sl]))))
            on.append({'kit': k, 'state': st, 'name': PIECES[k]['name'],
                       'record': 'none' if not have else 'same' if have == [recs[k]] else 'other',
                       'row': 'none' if not rows else 'worn' if any(x['worn'] for x in rows) else 'stored', 'frees': frees})
        slim = nth == 1 and _jason_legs(secs[ia])[1]          # THE LEGS: the sliders on, and no long pants of ours worn now
        out.append({'inv': nth, 'who': who, 'problem': None, 'worn': s['ptr'] == (WORN, WORN), 'saved': saved, 'why': why,
                    'free': sum(1 for i in _spots(entries) if entries[i] == BLANK) + len(_room(secs[ia], entries, secs[ii], nth,
                                                                                              s['closet'], others)),
                    'past': max(0, CACHE_MAX - len(entries)),
                    'on': on, 'legs': 'slim' if slim else None,
                    'legsBack': bool(slim) and not any(long_pants(k) for k, _ in _worn_now(secs[ia], s)),
                    'legsOk': nth == 1 and legs and _legs_ok(b), 'places': _places(secs[ia], secs[ii], nth, s, others)})
    return out


# ------------------------------------------------------------------------------------------------- the edit
def _wants(wants, how=None):
    """[(nth, kit, state, slot)] in the asked order, checked; NpcWearError otherwise. how (2026-12-24 ANY PIECE, apply() only): a dict that
    gets {(nth, kit): {'place', 'stack'}} of the entries {'inv', 'kit', 'state', 'any': True, 'stack'?: bool} (engine/anywear.py): any piece
    with a drawing record of that state, of either body, up to KITS_MAX a character; its slot '' when the wardrobe has none for it. The
    old entries: at most 20, the 142 of PIECES only, as before."""
    if not isinstance(wants, list) or not wants:
        raise NpcWearError('bad_request')
    anys = [w for w in wants if isinstance(w, dict) and w.get('any') is True]
    if len(wants) - len(anys) > 20 or anys and how is None or any(sum(1 for w in anys if w.get('inv') == n) > KITS_MAX for n in (0, 1)):
        raise NpcWearError('bad_request')
    out, seen = [], set()
    for w in wants:
        if not isinstance(w, dict) or w.get('inv') not in (0, 1) or type(w.get('inv')) is not int:
            raise NpcWearError('bad_request')
        if w.get('any') is True:
            if set(w) - {'inv', 'kit', 'state', 'any', 'stack'} or type(w.get('stack', False)) is not bool:
                raise NpcWearError('bad_request')
            kit = str(w.get('kit') or '').lower().removeprefix('0x')
            state = str(w.get('state') or BASE).lower().removeprefix('0x')
            p = piece(kit) if HEX.fullmatch(kit) else None
            if p is None:
                raise NpcWearError('unknown_kit', kit[:8])
            if not HEX.fullmatch(state) or state not in p['states']:
                raise NpcWearError('bad_state', kit)
            key = (w['inv'], 'place', p['place'] or kit)
            if (w['inv'], kit) in how or not w.get('stack') and key in seen:
                raise NpcWearError('slot_twice', kit)
            seen.add(key)
            how[(w['inv'], kit)] = {'place': p['place'], 'stack': bool(w.get('stack'))}
            out.append((w['inv'], kit, state, '' if p['slot'] == VEST_SLOT else p['slot']))        # (ONE VEST ROW)
            continue
        kit = str(w.get('kit') or '').lower().removeprefix('0x')
        state = str(w.get('state') or BASE).lower().removeprefix('0x')
        if not HEX.fullmatch(kit) or kit not in PIECES:
            raise NpcWearError('unknown_kit', kit[:8])
        p = PIECES[kit]
        if WHO.index(p['body']) != w['inv']:
            raise NpcWearError('wrong_body', kit)
        if not HEX.fullmatch(state) or state not in p['states']:
            raise NpcWearError('bad_state', kit)
        if (w['inv'], p['slot']) in seen:
            raise NpcWearError('slot_twice', kit)
        seen.add((w['inv'], p['slot']))
        out.append((w['inv'], kit, state, p['slot']))
    return out


def _cols(txt, nth):
    """{column key: (start, end) of its values} of character nth's clothing table."""
    s, e = M._list_bounds(txt, nth, NO.K_WARD_LIST)
    return {c: NO._array_span(txt, s, e, c) for c in NO.WARD_COLS}


def _set_tokens(txt, nth, changes):
    """changes: {(column, row): (old token, new token)}; every old token checked, else 'verify_failed'."""
    for col in NO.WARD_COLS:
        mine = {r: v for (c, r), v in changes.items() if c == col}
        if not mine:
            continue
        a, q = _cols(txt, nth)[col]
        vals = NO._tokens(txt, a, q)
        for r, (old, new) in mine.items():
            if r >= len(vals) or vals[r] != old:
                raise NpcWearError('verify_failed', 'row')
            vals[r] = new
        txt = txt[:a] + b','.join(vals) + txt[q:]
    return txt


def _tok(v):
    return b'true' if v is True else b'false' if v is False else b'%d' % v


_LOOKS = set()
_STORY = set()
_OURS = {}


def _ours(kit, e):
    """True when the cache entry e is a record of ours for this piece: as written(), as its source has it, as the look writer has
    it (2.2.0: charlooks.ALL_CACHE; it writes its own for Niko's cargo pants 0e88fd75 and sneakers c13e6c56 when a look goes on
    over them, and the same Prepare sent once more was refused: 'cache_conflict'), or any of them as the game writes it back (each
    hide list's rows sorted by their layer: the owner's PS5, 2026-12-19)."""
    if kit not in _OURS:
        texts = set()
        for rec in {written().get(kit), records().get(kit), CL.ALL_CACHE.get(kit), record_of(kit)} - {None}:
            texts.add(rec)
            out = rec
            for _, _, (a, z), rows in sorted(hide_lists(rec), key=lambda x: -x[2][0]):
                if rows is not None:
                    out = out[:a] + json.dumps(sorted(json.loads(out[a:z]), key=lambda r: int(r['$key'], 16)),
                                               separators=(',', ':')).encode() + out[z:]
            texts.add(out)
        _OURS[kit] = texts
    return e in _OURS[kit]


def _look_kits():
    """Every kit of a look of Character Swap (Save Garage's roles and presets, the working saves' looks, the recipe's): a
    record of one is never taken over (ROOM), whether that look is on or not."""
    if not _LOOKS:
        ks = set(CL.ROLES)
        for p in CL.PRESETS.values():
            for g in ('face', 'hair', 'body', 'outfit', 'worn'):
                ks.update(k for k, _ in (p.get(g) or []))
        for name in ('WORN_KITS', 'CW_LOOK', 'CW_OUTFIT', 'PIECE_KITS'):
            ks.update(getattr(CL, name, ()))
        _LOOKS.update(ks)
    return _LOOKS


def _story_kits():
    """Every kit of a story outfit (engine/sgx/outfitdata.py, story: its kits and descIds; 13 of our pieces, 2 of them in no
    look: 721fedca, 8f35d980 "The Cartel Heist dress trousers"): a mission may put it on, so a record of one is never taken
    over (ROOM, review of 2026-12-19)."""
    if not _STORY:                                     # built here, then put in at once (the server has threads)
        got = set()
        for o in OD.OUTFITS:
            if o.get('story'):
                got.update(k for k, _ in o.get('kits') or ())
                got.update(o.get('descIds') or ())
        _STORY.update(got)
    return _STORY


_NUM = re.compile(rb'(?<![\w.])(?:0[xX][0-9a-fA-F]{1,16}|-?[0-9]{1,20})(?![\w.])')
_NUMS = {}
M32 = 0xFFFFFFFF


def _nums(b):
    """{32-bit value: how often} of every integer in the text b: hex (0x...), signed and unsigned decimal alike, each
    masked to 32 bits (the item wheel keeps ids signed: engine/maskwheel.py). Kept for the big texts last read."""
    key = (len(b), hashlib.sha1(b).digest()) if len(b) > 4096 else None
    got = _NUMS.get(key) if key else None
    if got is None:
        got = {}
        for m in _NUM.finditer(b):
            x = m.group(0)
            v = (int(x, 16) if x[:2] in (b'0x', b'0X') else int(x)) & M32
            got[v] = got.get(v, 0) + 1
        if key:
            if len(_NUMS) >= 160:
                del _NUMS[next(iter(_NUMS))]
            _NUMS[key] = got
    return got


def _mixed(k):
    """2026-12-28 a piece made of others (engine/customs.py). Its code stands in no list of the game: the game never writes its record by itself, and no shop, story or look
    has it. So its record is ours, and ROOM may take its place once nothing in the save uses it (before that nine changes of a set left 19 records, 6 of them worn)"""
    import customs
    return bool(k) and k not in PIECES and customs.has(k)


def _room(t, entries, inv_txt, nth, closet, others, mine=(), busy=(), worn_as=None):
    """ROOM: [(place, [that piece's wardrobe rows, which go out with it])], in order (12..21, then 2.1.17 CACHE ROOM past 22:
    _spots): the records of our pieces that nothing in the save uses any more once `mine` [(nth, kit, state, slot)] are on.
    t: PlayerAppearance; worn_as:
    ((a, z), text) the worn record's kits as planned (t still has the old ones there). busy: kits going on the other
    character in the same step. [] when the other character's clothing table can't be read."""
    try:
        oc = NO._closet(M._invs(inv_txt)[1 - nth], 1 - nth)
    except (M.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError):
        oc = None
    if oc is None:
        return []
    worn = {x['item'] for x in closet['rows'] if x['worn']}
    for _, kit, _, slot in mine:                       # the rows apply marks (below in _plan_one): the slot's others off
        if not slot:                                   # (ANY PIECE without a wardrobe slot: no row)
            continue
        sl, it = int(slot, 16), int(kit, 16)
        worn -= {x['item'] for x in closet['rows'] if x['slot'] == sl and x['worn'] and x['item'] != it}
        worn.add(it)
    wanted, out = {k for _, k, _, _ in mine} | set(busy), []

    def in_t(v):                                       # how often PlayerAppearance names v, with the worn record as planned
        n = _nums(t).get(v, 0)
        if worn_as:
            (a, z), text = worn_as
            n += _nums(text).get(v, 0) - _nums(t[a:z]).get(v, 0)
        return n
    for i in _spots(entries):
        e = entries[i]
        if e == BLANK:
            continue
        k = _kitid(e)
        if k in wanted or not _mixed(k) and (k not in PIECES or k in _look_kits() or PIECES[k].get('src') == 'game' or k in _story_kits()
                                              or not _ours(k, e)):
            continue                                   # only ours: a 'game' piece's record is the game's own bytes, the
                                                       # game writes it for a piece bought in a shop too; a story outfit's
                                                       # piece a mission may put on: never taken
        it = int(k, 16)
        rows = [x for x in closet['rows'] if x['item'] == it]
        if (it in worn or any(x['item'] == it for x in oc['rows'])
                or any(x['where'] != 'wardrobe' or x['guid'] in closet['parents'] for x in rows)):
            continue                                   # worn, the other character's row, a row in a locker or a parent
        if (in_t(it) != _nums(e).get(it, 0) or _nums(inv_txt).get(it, 0) != len(rows)
                or any(_nums(s).get(it, 0) for s in others)):
            continue                                   # named elsewhere: PlayerAppearance (either character, another entry),
                                                       # the inventory past its own rows, any other section
        if any(_nums(inv_txt).get(x['guid'] & M32, 0) != 1 or any(_nums(s).get(x['guid'] & M32, 0) for s in others)
               for x in rows):
            continue                                   # a row's guid named anywhere else
        out.append((i, rows))
    return out


def _plan_one(t, inv_txt, nth, mine, recs, others=None, busy=(), how=None):
    """The plan for one character: (appearance edits [(a, z, bytes)], inventory token changes, rows to add, log). others:
    the save's other sections (ROOM; None: no record is taken over); busy: the kits going on the other character. how: _wants' (ANY
    PIECE): such a piece takes out only the kits of its own game place (none with 'stack'); what else it takes off engine/anywear.py
    has taken off before (wear_now), by the seats."""
    s = _state(t, inv_txt, nth)
    saved = _takeover(t, s, nth)                       # a saved outfit worn: both pointers go to 9d26590d (below)
    (wspan, old), (_, entries), slots = s['worn'], s['cache'], s['slots']
    mine = [(n, k, st, sl or _vest_slot(s['closet']['rows'], k)) for n, k, st, sl in mine]
    kits, entries, pieces, swaps = list(old), list(entries), [], []
    for _, kit, state, slot in mine:                   # the worn record first
        h = (how or {}).get((nth, kit))
        if h is not None:
            import drawings as DR
            same = [i for i, (k, _) in enumerate(kits) if k == kit or not h['stack'] and h['place'] and k != kit and DR.place(k) == h['place']]
            replaced = next((kits[i] for i in same if kits[i][0] == kit), None) or (kits[same[0]] if same else None)
            if not (len(same) == 1 and kits[same[0]] == (kit, state)):
                kits = [x for i, x in enumerate(kits) if i not in same] + [(kit, state)]
            swaps.append(replaced)
            continue
        sl = int(slot, 16)
        same = [i for i, (k, _) in enumerate(kits) if slots.get(int(k, 16)) == sl]
        if len(same) > 1:
            raise NpcWearError('slot_twice', kit)
        replaced = kits[same[0]] if same else None
        if replaced != (kit, state):
            if same:
                del kits[same[0]]
            kits.append((kit, state))
        swaps.append(replaced)
    reuse, take, n0, gave = None, [], len(entries), None          # ROOM, read only when no empty place is left; n0: the cache's length
    for (_, kit, state, slot), replaced in zip(mine, swaps):
        # the drawing record (2.1.9: in the game's own part, 0..11 or 22, only as the exact text of ours: then it stays;
        # 2.1.10: past 22 too, so only an entry in 12..21 is ever written over; 2.1.17 PAST ENTRY 22: and past 22 a record of
        # ours, in any of its texts, as in 12..21: this editor puts records there itself now)
        at = [i for i, e in enumerate(entries) if _kitid(e) == kit]
        # 2026-12-25 GAME'S PART (random looks on real saves: Lucia's glasses 5d41ac9a, Jason's earbuds could never go on in some saves): the game keeps the
        # records of headgear and glasses in 0..11 itself and draws a worn piece from there (298 saves of this PC: the shades 4f99069e worn in 96 of the 100 that
        # have their record at place 1, never a second one in 12..21). Its record stays as it is, whatever its text, and the piece goes on
        # (and the one at 22: always earbuds or headphones, in 90 of the 298 saves, never a second record of them)
        # (a whole record: an empty entry with only the piece's number in it draws nothing, 'cache_conflict' as before)
        # Only what the game really keeps there (893 downloads of this PC: hats, shades, glasses and goggles in 0..11, headphones at 22, nothing else): any
        # other piece in its part was put there by another tool, 'cache_conflict' as before
        # 2026-12-27 (a player: a helmet and boots, written by another tool, could not go on again): past 22 the record of this very piece is written again
        # with ours whatever its text, as in 12..21 (there stands also what stay_on.gather lifted out of the glasses' places)
        theirs = len(at) == 1 and __import__('drawings').place(kit) in (THEIRS if at[0] < ZONE[0] else THEIRS_LAST if at[0] == CACHE_N - 1 else ()) \
            and len(entries[at[0]]) > len(BLANK) + 200
        if len(at) > 1 or (at and at[0] < CACHE_N and at[0] not in ZONE and entries[at[0]] != recs[kit] and not theirs):
            raise NpcWearError('cache_conflict', kit)
        over = None
        if at:
            how = 'kept' if theirs or entries[at[0]] == recs[kit] else 'refreshed'
        else:                                          # 2.1.17 CACHE ROOM (both characters): an empty place 12..21, then an
            free = [i for i in _spots(entries) if entries[i] == BLANK]     # empty entry past 22, else ROOM, else a new entry
            if free:
                at, how = [_AT.get(kit, 19) if _AT.get(kit, 19) in free else free[0]], 'new'
            else:                                      # 2.1.11 ROOM: a record of ours nothing uses any more
                if reuse is None:
                    reuse = [] if others is None else _room(t, s['cache'][1], inv_txt, nth, s['closet'], others, mine, busy,
                                                            (wspan, CL._text(kits)))
                left = [(i, rows) for i, rows in reuse if entries[i] == s['cache'][1][i]]   # not taken by an earlier piece
                if left:
                    at, how, over = [left[0][0]], 'reused', _kitid(entries[left[0][0]])
                    take += left[0][1]                 # its wardrobe rows go too (ROOM): the game can't pick it without
                elif len(entries) < CACHE_MAX:         # 2.1.17 PAST ENTRY 22: a new entry after the last one, in the order
                    entries.append(BLANK)              # the pieces go on (the place is filled just below)
                    at, how = [len(entries) - 1], 'new'
                else:                                  # 2.2.0 SPARE (stay_on.py): the record the order puts last gives way
                    import stay_on
                    i = stay_on.spare(t, s, nth, entries, {k for _, k, _, _ in mine})
                    if i is None:
                        e = NpcWearError('no_cache_room', kit)
                        e.fit = len(pieces)            # (2026-12-24 ANY PIECE: how many of the asked pieces found a place: the page says it)
                        raise e
                    gave = (_kitid(entries[i]), stay_on.say(nth, _kitid(entries[i])))
                    at, how = [i], 'gave'
        if not theirs:
            entries[at[0]] = recs[kit]
        pieces.append(dict({'kit': kit, 'state': state, 'name': piece(kit)['name'], 'slot': slot, 'record': how, 'at': at[0],
                            'replaced': None if replaced is None or replaced[0] == kit else '%s@%s' % replaced},
                           **({'over': over, 'overName': (PIECES.get(over) or piece(over) or {}).get('name') or ''} if over else {}),
                           **({'gave': gave[0], 'gaveName': gave[1]} if how == 'gave' else {}), **({'theirs': True} if theirs else {})))     # (theirs: the game's own record, its text stays)
    if len(kits) > KITS_MAX:
        raise NpcWearError('too_many', WHO[nth])
    edits = []
    if kits != old:
        edits.append((wspan[0], wspan[1], CL._text(kits)))
    cache_old = s['cache'][1]
    for i, (a, z) in enumerate(s['spans']):
        if entries[i] != cache_old[i]:
            edits.append((a, z, entries[i]))
    if len(entries) > n0:                              # 2.1.17 PAST ENTRY 22: the new entries after the last one
        end = s['spans'][-1][1]
        edits.append((end, end, b''.join(b',' + e for e in entries[n0:])))
    # the wardrobe rows
    cl, toks, add = s['closet'], {}, []
    for _, kit, state, slot in mine:
        if not slot:                                   # ANY PIECE without a wardrobe slot: the worn record and the drawing list only
            next(p for p in pieces if p['kit'] == kit)['row'] = 'none'
            take += [x for x in _vest_rows(cl['rows'], kit)[0] if _loose(x, cl, inv_txt, others)]          # (ONE VEST ROW: beside another vest)
            continue
        it, sl, st = int(kit, 16), int(slot, 16), int(state, 16)
        rows = [x for x in cl['rows'] if x['item'] == it]
        if len(rows) > 1 or (rows and (rows[0]['slot'] != sl or rows[0]['where'] != 'wardrobe')):
            raise NpcWearError('row_conflict', kit)
        for x in cl['rows']:
            if x['slot'] == sl and x['worn'] and x['item'] != it:
                toks[(NO.K_FLAG, x['row'])] = (b'true', b'false')
        if rows:
            x = rows[0]
            if not x['worn']:
                toks[(NO.K_FLAG, x['row'])] = (b'false', b'true')
            if x['state'] != st:
                toks[(NO.K_WEAR, x['row'])] = (None, _tok(st))     # old token read below
            row = 'linked' if (not x['worn'] or x['state'] != st) else 'kept'
        else:
            add.append((it, sl, st))
            row = 'added'
        next(p for p in pieces if p['kit'] == kit)['row'] = row
    # a saved outfit worn (its kits are the worn record's): the game's wardrobe step, both pointers on 9d26590d; only when
    # a piece changes something (a piece already on as asked needs no step)
    saved = saved if saved and (edits or toks or add) else None
    if saved:
        edits += [(a, z, POINTER % WORN.encode()) for a, z in s['pspans']]
    log = {'what': 'npcwear', 'inv': nth, 'who': WHO[nth], 'trial': True, 'pieces': pieces, 'saved': saved,
           'kits': [[k, v] for k, v in kits], 'entries': entries, 'old': [[k, v] for k, v in old], 'take': take}
    return edits, toks, add, log


def _take_rows(txt, nth, rows):
    """ROOM: take the clothing rows `rows` (closet rows) out of character nth's table, every column's value and the row's
    Items entry (the later clothing rows' entries move down by one, as neon_outfits._remove_garments does). -> (txt,
    [[row, [its column tokens], its place in Items, its Items token]], the last row first): what _put_rows puts back."""
    out = []
    for r in sorted({x['row'] for x in rows}, reverse=True):
        cols, n = {}, None
        for col in reversed(NO.WARD_COLS):
            s, e = M._list_bounds(txt, nth, NO.K_WARD_LIST)
            a, q = NO._array_span(txt, s, e, col)
            vals = NO._tokens(txt, a, q)
            n = len(vals) if n is None else n
            if len(vals) != n or not 0 <= r < n:
                raise NpcWearError('layout', 'inventory')
            cols[col] = vals[r]
            txt = txt[:a] + b','.join(v for k, v in enumerate(vals) if k != r) + txt[q:]
        m = M._main(txt, nth)
        a, q = NO._array_span(txt, m, len(txt), M.K_ITEMS)
        vals = NO._tokens(txt, a, q)
        hit = [p for p, v in enumerate(vals) if int(v) & 15 == NO.LIST_CLOTHING and int(v) >> 4 == r]
        if len(hit) != 1:
            raise NpcWearError('layout', 'inventory')
        new = [b'%d' % ((((int(v) >> 4) - 1) << 4) | NO.LIST_CLOTHING) if int(v) & 15 == NO.LIST_CLOTHING and int(v) >> 4 > r
               else v for p, v in enumerate(vals) if p != hit[0]]
        txt = txt[:a] + b','.join(new) + txt[q:]
        out.append([r, [cols[c].decode() for c in NO.WARD_COLS], hit[0], vals[hit[0]].decode()])
    return txt, out


def shop_vests():
    """The torso armour the shops sell: Save Garage's list, and versions 5 to 8 of the same vest (his issue 778)."""
    from sgx import items as SGI
    return frozenset(v & M32 for v in SGI.VEST_GARMENTS) | frozenset(SGI.J('garment_s01_armortorsomilitary_%s_000_%03d' % (g, v)) & M32
                                                                     for g in ('fr1', 'mr1') for v in range(5, 9))


def _vest_rows(rows, kit):
    """ONE VEST ROW: ([the wardrobe rows of this vest at the place for torso armour], whether another vest hangs there too)."""
    at = [x for x in rows if x['slot'] == int(VEST_SLOT, 16) and x['where'] == 'wardrobe']
    mine = [x for x in at if x['item'] == int(kit, 16)]
    return mine, len(at) > len(mine)


def _vest_slot(rows, kit):
    """ONE VEST ROW: VEST_SLOT for a vest whose own row is the only one there (it is marked worn as any piece is), else ''."""
    mine, other = _vest_rows(rows, kit)
    return VEST_SLOT if mine and not other else ''


def _loose(x, closet, inv_txt, others):
    """Whether nothing else in the save names this clothing row (ROOM's rule): no row under it, its GUID nowhere else."""
    g = x['guid'] & M32
    return x['guid'] not in closet['parents'] and _nums(inv_txt).get(g, 0) == 1 and not any(_nums(s).get(g, 0) for s in others or ())


def vest_rows_out(b, who, odd):
    """ONE VEST ROW: (b without the clothing rows of the characters who that odd(character, row) names, how many); one that something else in the
    save names stays (_loose). What is worn stays worn. Checked: every other section byte for byte, every other row of both characters as it
    was, in its order; 'verify_failed' otherwise."""
    ents, secs, gaps, head, tail = M._load(b)
    i = M._sec(ents, SEC_INV)
    closet = lambda txt, n: NO._closet(M._invs(txt)[n], n)                                      # noqa: E731
    new, gone = secs[i], set()
    for n in who:
        cl = closet(new, n)
        out = [x for x in cl['rows'] if odd(n, x) and _loose(x, cl, secs[i], [s for k, s in enumerate(secs) if k != i])]
        if out:
            new = _take_rows(new, n, out)[0]
            gone |= {(n, x['guid']) for x in out}
    if not gone:
        return b, 0
    n_out = len(gone)
    plain = lambda txt, n: [{k: v for k, v in x.items() if k != 'row'} for x in closet(txt, n)['rows']]              # noqa: E731
    secs2 = list(secs)
    secs2[i] = new
    res = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    e2, s2, *_ = M._load(res)
    if [e[0] for e in ents] != [e[0] for e in e2] or any(x != y for k, (x, y) in enumerate(zip(secs, s2)) if k != i) \
            or any(plain(s2[i], n) != [x for x in plain(secs[i], n) if (n, x['guid']) not in gone] for n in (0, 1)):
        raise NpcWearError('verify_failed', 'rows')
    return res, n_out


def odd_vests_out(b, who):
    """ONE VEST ROW: (b without the wardrobe row of a vest no shop sells (this editor wrote it up to 2.6.2) where that vest is worn, drawn with its
    data, and another vest hangs there too; how many)."""
    _, secs, _, _, _, ia, ii = _sections(b)
    shop, out = shop_vests(), set()
    for n in who:
        try:
            s = _state(secs[ia], secs[ii], n)
        except NpcWearError:
            continue
        drawn = {_kitid(e) for e in s['cache'][1][:CACHE_N]}
        for k, _ in s['worn'][1]:
            mine, other = _vest_rows(s['closet']['rows'], k)
            if other and k in drawn and int(k, 16) not in shop:
                out |= {(n, x['guid']) for x in mine}
    return vest_rows_out(b, who, lambda n, x: (n, x['guid']) in out) if out else (b, 0)


def _put_rows(txt, nth, taken):
    """The inverse of _take_rows: each row back at its place, its Items entry back at its place (the later clothing rows'
    entries move up by one again)."""
    for r, cols, p, tok in reversed(taken):
        for col, c in reversed(list(zip(NO.WARD_COLS, cols))):
            s, e = M._list_bounds(txt, nth, NO.K_WARD_LIST)
            a, q = NO._array_span(txt, s, e, col)
            vals = NO._tokens(txt, a, q)
            if r > len(vals):
                raise NpcWearError('stale', 'row')
            vals.insert(r, c.encode())
            txt = txt[:a] + b','.join(vals) + txt[q:]
        m = M._main(txt, nth)
        a, q = NO._array_span(txt, m, len(txt), M.K_ITEMS)
        vals = [b'%d' % ((((int(v) >> 4) + 1) << 4) | NO.LIST_CLOTHING)
                if int(v) & 15 == NO.LIST_CLOTHING and int(v) >> 4 >= r else v for v in NO._tokens(txt, a, q)]
        if p > len(vals):
            raise NpcWearError('stale', 'row')
        vals.insert(p, tok.encode())
        txt = txt[:a] + b','.join(vals) + txt[q:]
    return txt


def _old_tokens(txt, nth, toks):
    """Fill in the old token of every (column, row) whose old value is None (read from the text)."""
    out = {}
    for (col, r), (old, new) in toks.items():
        if old is None:
            a, q = _cols(txt, nth)[col]
            old = NO._tokens(txt, a, q)[r]
        if old != new:
            out[(col, r)] = (old, new)
    return out


def _add_rows(txt, nth, add, used, guid=None):
    """Append clothing rows (item, slot, state), marked worn, exactly as neon_outfits._add_garments writes a row (fresh
    guid, the wardrobe root, quantity 1, Items (row << 4) | 4). Returns (txt, [[guid, item, slot]], root if it was added
    to ParentGuids else None). guid (2.1.17, Character Swap's clothes: characters._fit_guid): guid(nth, item, slot) gives
    each row its GUID in place of a random one (as random: 1..2**63-1), so the look's way back knows the rows it added; a
    GUID the save has already: 'row_conflict', nothing written."""
    if not add:
        return txt, [], None
    cl = NO._closet(M._invs(txt)[nth], nth)
    first, n = cl['n'], len(add)
    had = cl['root'] in cl['parents']
    txt, pidx = M._parent_index(txt, nth, cl['root'])
    guids = []
    for it, sl, _ in add:
        if guid is None:
            guids.append(M._fresh(used, 1, 2 ** 63 - 1))
            continue
        g = guid(nth, it, sl)
        if type(g) is not int or not 1 <= g < 2 ** 63 or g in used:
            raise NpcWearError('row_conflict', '%08x' % it)
        used.add(g)
        guids.append(g)
    txt = M._append_rows(txt, nth, NO.K_WARD_LIST, {
        NO.K_GUID: [b'%d' % g for g in guids], NO.K_PARENT: [b'%d' % pidx] * n, NO.K_ITEM: [b'%d' % it for it, _, _ in add],
        NO.K_SLOT: [b'%d' % sl for _, sl, _ in add], NO.K_QTY: [b'1'] * n, NO.K_FLAG: [b'true'] * n,
        NO.K_WEAR: [b'%d' % st for _, _, st in add]})
    txt = M._append(txt, nth, M.K_ITEMS, b','.join(b'%d' % (((first + k) << 4) | NO.LIST_CLOTHING) for k in range(n)))
    return txt, [[g, it, sl] for g, (it, sl, _) in zip(guids, add)], None if had else cl['root']


def _col(inv, key):
    v = inv[NO.K_WARD_LIST][key] if key in NO.WARD_COLS else inv[key]
    return v['$data'] if isinstance(v, dict) else v


def _split_legs(wants):
    """(the pieces asked, whether THE LEGS' "Give Jason his own legs back" is asked, his own sliders to give back {layer:
    kit}, the layers the Body editor sets in the same Prepare). THE LEGS' parts of a request (engine/app.py adds the last
    two): {'inv': 1, 'legs': 'own'[, 'mine': {layer: kit}]} and {'inv': 1, 'legs': 'keep', 'layers': [layer]}."""
    if not isinstance(wants, list) or not wants or len([w for w in wants if not (isinstance(w, dict) and w.get('any') is True)]) > 22 \
            or len(wants) > 2 * KITS_MAX + 22:
        raise NpcWearError('bad_request')
    frees, seen = [], set()                            # 2.1.15 FREE A PLACE: {'inv': 0 | 1, 'free': kit}
    for w in wants:
        if isinstance(w, dict) and 'free' in w:
            kit = w.get('free')
            if (set(w) != {'inv', 'free'} or type(w.get('inv')) is not int or w['inv'] not in (0, 1) or not isinstance(kit, str)
                    or not HEX.fullmatch(kit) or (w['inv'], kit) in seen):
                raise NpcWearError('bad_request')
            seen.add((w['inv'], kit))
            frees.append((w['inv'], kit))
    wants = [w for w in wants if not (isinstance(w, dict) and 'free' in w)]
    legs = [w for w in wants if isinstance(w, dict) and 'legs' in w]
    if any(type(w.get('inv')) is not int or w['inv'] != 1 for w in legs) or len({w.get('legs') for w in legs}) != len(legs):
        raise NpcWearError('bad_request')
    own, mine, keep, sl = False, {}, set(), sliders()
    for w in legs:
        if w['legs'] == 'own' and set(w) <= {'inv', 'legs', 'mine'} and isinstance(w.get('mine', {}), dict):
            own, mine = True, dict(w.get('mine') or {})
            if any(x not in LEGS_SLIM or not isinstance(k, str) or sl.get(k, ('', 0))[0] != x for x, k in mine.items()):
                raise NpcWearError('bad_request')
        elif w['legs'] == 'keep' and set(w) == {'inv', 'legs', 'layers'} and isinstance(w['layers'], list):
            keep = set(w['layers'])
            if not all(isinstance(x, str) and HEX.fullmatch(x) for x in keep):
                raise NpcWearError('bad_request')
        else:
            raise NpcWearError('bad_request')
    pieces = [w for w in wants if not (isinstance(w, dict) and 'legs' in w)]
    if not pieces and not own and not frees:
        raise NpcWearError('bad_request')
    return pieces, own, mine, keep, frees


def _legs_plan(b, want, own, off=()):
    """THE LEGS after the pieces: 'slim' (long pants asked for Jason), 'own' (his own legs asked, or a piece of a long
    pants' slot that is not long pants put on, or long pants of ours taken off to free a place (`off`), and no long pants
    of ours worn now) or None."""
    mine = [k for nth, k, _, _ in want if nth == 1]
    if any(long_pants(k) for k in mine):
        return 'slim'
    if own:
        return 'own'
    if any(k in PIECES and PIECES[k]['slot'] in _long_slots() for k in mine) or any(long_pants(k) for k in off):
        try:
            _, secs, _, _, _, ia, ii = _sections(b)
            s = _state(secs[ia], secs[ii], 1)
        except NpcWearError:
            return None
        if not any(long_pants(k) for k, _ in _worn_now(secs[ia], s)):
            return 'own'
    return None


def _legs(b, how, keep=(), mine=None):
    """THE LEGS on b: (bytes, None | {'legs': how, 'layers', 'back', 'replaced'} | {'legs': 'kept', 'why': 'look' | 'body' |
    'layout'}). Only on Jason's own look with the same sliders in every look record with a face. 'slim' writes each layer
    of LEGS_SLIM where he has no kit or a thicker one (a thinner one of his stays, and so does every layer in `keep`, which
    the Body editor sets in the same Prepare); 'replaced' {layer: his kit} says which of his own it took the place of (the
    app keeps them on this PC). 'own' gives each layer holding exactly LEGS_SLIM's kit back his kit of `mine` (kept by the
    app), else no kit; his other kits stay."""
    import characters as C
    r = {x['inv']: x for x in C.read(b)}.get(1) or {}
    if r.get('problem') or r.get('now') != 'own' or (how == 'slim' and not r.get('shapeSame')):
        why = 'layout' if r.get('problem') or not r else 'body' if r.get('now') == 'own' else 'look'
        return b, ({'legs': 'kept', 'why': why} if how == 'slim' else None)    # 'own': his records may differ (a saved
                                                                                # outfit put on since has none of ours)
    shape, sl = r.get('shape') or {}, sliders()
    if how == 'slim':
        pick = {x: k for x, k in slim_kits().items() if x not in keep
                and (x not in shape or sl.get(shape[x], (x, -9.0))[1] > LEGS_SLIM[x] + 1e-9)}
    else:
        pick = {x: (mine or {}).get(x, '') for x, k in slim_kits().items() if shape.get(x) == k}
    if not pick:
        return b, None
    out, back = _legs_write(b, pick, same=how == 'slim')
    return out, {'legs': how, 'layers': sorted(pick), 'back': back,
                 'replaced': {x: shape[x] for x in pick if how == 'slim' and x in shape}}


def _legs_write(b, pick, same=True):
    """Jason's body sliders `pick` {layer: kit or ''} written by the Body editor's own code (characters.apply 'shape', the
    sliders alone) -> (bytes, [[record, its kits text before, after]]), checked: every other section byte for byte, in
    PlayerAppearance only the kits of Jason's records, in each record that changed the layers asked hold exactly what was
    asked and its other kits are as they were, and the Characters page reads the sliders asked (same: and the same in
    every record with a face)."""
    import characters as C
    try:
        out, _ = C.apply(b, [{'inv': 1, 'look': None, 'shape': dict(pick)}])
    except PA.PlayAsError:
        raise NpcWearError('verify_failed', 'legs')
    e1, s1, *_ = M._load(b)
    e2, s2, *_ = M._load(out)
    ia = M._sec(e1, SEC_LOOKS)
    old, new = _kits_texts(s1[ia], WHO[1]), _kits_texts(s2[ia], WHO[1])
    changed = [k for k in old if k in new and old[k][1] != new[k][1]]
    r = {x['inv']: x for x in C.read(out)}.get(1) or {}

    def kits(text):
        return [(CL.KIT.fullmatch(text[a:z]).group(1).decode(), CL.KIT.fullmatch(text[a:z]).group(2).decode())
                for a, z in fl.elements(text, 0)]
    try:
        recs_ok = all(
            {CL.SLIDER_KITS[x]: x for x, _ in kits(new[k][1]) if CL.SLIDER_KITS.get(x) in pick} == {y: v for y, v in pick.items() if v}
            and sorted(x for x in kits(new[k][1]) if CL.SLIDER_KITS.get(x[0]) not in pick)
            == sorted(x for x in kits(old[k][1]) if CL.SLIDER_KITS.get(x[0]) not in pick) for k in changed)
    except (AttributeError, fl.FeatureError, IndexError, ValueError):
        recs_ok = False
    if ([e[0] for e in e1] != [e[0] for e in e2] or any(s1[k] != s2[k] for k in range(len(s1)) if k != ia) or set(old) != set(new)
            or not changed or not recs_ok or M._splice(s2[ia], [(*new[k][0], old[k][1]) for k in changed]) != s1[ia]
            or (same and not r.get('shapeSame')) or any((r.get('shape') or {}).get(x, '') != k for x, k in pick.items())):
        raise NpcWearError('verify_failed', 'legs')
    return out, [[k, old[k][1].decode('latin-1'), new[k][1].decode('latin-1')] for k in changed]


def _legs_back(t, back):
    """The way back of THE LEGS: each of Jason's records that the sliders changed gets its kits text back, while it still
    holds exactly what they wrote ('stale' otherwise)."""
    if not isinstance(back, list) or not back:
        raise NpcWearError('bad_request')
    now, edits = _kits_texts(t, WHO[1]), []
    for x in back:
        if (not isinstance(x, list) or len(x) != 3 or not all(isinstance(y, str) for y in x) or not HEX.fullmatch(x[0])
                or not _kits_form(x[1].encode('latin-1'))):
            raise NpcWearError('bad_request')
        if x[0] not in now or now[x[0]][1] != x[2].encode('latin-1'):
            raise NpcWearError('stale', 'legs')
        edits.append((*now[x[0]][0], x[1].encode('latin-1')))
    return M._splice(t, edits)


def legs_after(before, after, mine=None):
    """THE LEGS after a whole Prepare (engine/app.py): when he wore long pants of ours before it (`before`), what he wears in
    their slots changed (any part of the editor), he wears none of ours now (`after`) and THE LEGS' sliders are on, they
    come off, his own of `mine` (kept by the app) back in their place: (bytes, log entry with 'back'); else (after, None)."""
    try:
        def bottoms(b):
            _, secs, _, _, _, ia, ii = _sections(b)
            s, slots = _state(secs[ia], secs[ii], 1), {int(z, 16) for z in _long_slots()}
            return sorted(x for x in _worn_now(secs[ia], s) if s['slots'].get(int(x[0], 16)) in slots), secs[ia]
        was, (now, t) = bottoms(before)[0], bottoms(after)
    except (NpcWearError, KeyError, ValueError, TypeError):
        return after, None
    if was == now or not any(long_pants(k) for k, _ in was) or any(long_pants(k) for k, _ in now) or not _jason_legs(t)[1]:
        return after, None
    out, part = _legs(after, 'own', mine=mine)
    if not part or 'back' not in part:
        return after, None
    return out, {'what': 'npcwear', 'inv': 1, 'who': WHO[1], 'trial': True, 'pieces': [], 'saved': None, 'legs': 'own',
                 'legsLayers': part['layers'], 'back': {'inv': 1, 'legs': part['back']}}


def apply(b, wants, items_max=ITEMS_MAX):
    """b, wants [{'inv', 'kit', 'state'}] -> (new bytes, log [one entry per character changed, with 'back']). Nothing to
    change: (b, []). NpcWearError with a code of the module text otherwise; nothing is written then. 2.1.11 THE LEGS: Jason's
    body sliders go with long pants, and {'inv': 1, 'legs': 'own'} asks for his own legs back (_split_legs: the app adds
    his own sliders it keeps, and the layers the Body editor sets in the same Prepare)."""
    pieces, own, mine, keep, frees = _split_legs(wants)
    how = {}                                          # 2026-12-24 ANY PIECE: {(nth, kit): {'place', 'stack'}} (_wants)
    want = _wants(pieces, how) if pieces else []
    b, freed = _free_places(b, frees) if frees else (b, [])       # 2.1.15 FREE A PLACE: first, so ROOM finds those records
    out, done = _put_on(b, want, items_max, how=how) if want else (b, [])
    for f in freed:                                   # one log entry per character: its pieces, and the places freed
        me = next((x for x in done if x['inv'] == f['inv']), None)
        if me is None:
            done.append(f)
        else:
            me['freed'], me['back']['freed'] = f['freed'], f['back']['freed']
    off = [x['kit'] for f in freed if f['inv'] == 1 for x in f['freed'] if x['off']]
    how = _legs_plan(out, want, own, off)
    if not how:
        return out, done
    out2, part = _legs(out, how, keep, mine)
    me = next((x for x in done if x['inv'] == 1), None)
    if part and 'back' in part:
        if me is None:
            me = {'what': 'npcwear', 'inv': 1, 'who': WHO[1], 'trial': True, 'pieces': [], 'saved': None, 'back': {'inv': 1}}
            done.append(me)
        me.update(legs=part['legs'], legsLayers=part['layers'], legsReplaced=part['replaced'])
        me['back']['legs'] = part['back']
        return out2, done
    if part and me is not None:
        me.update(legs=part['legs'], legsWhy=part['why'])            # long pants with a look on: the legs stay as they are
    return out, done


# ------------------------------------------------------------------------------------------------- FREE A PLACE (2.1.15)
def _kits_of(text):
    """[(kit, state)] of a record's kits array text."""
    out = []
    for a, z in fl.elements(text, 0):
        m = CL.KIT.fullmatch(text[a:z])
        if not m:
            raise NpcWearError('layout', 'record')
        out.append((m.group(1).decode(), m.group(2).decode()))
    return out


def saved_number(key):
    """A saved outfit's number as the page says it (1 to 11, the game's order of its saved-outfit slots)."""
    return ['%08x' % k for k in CL.OUTFIT_SLOTS].index(key) + 1


def _worn_kits(t, s, nth):
    """The kits the character wears now: the record both pointers name (9d26590d, or a saved outfit)."""
    p = s['ptr'][0]
    return list(s['worn'][1]) if p in (None, WORN) else (_record_kits(t, WHO[nth], p) or [])


def _freeing(t, inv_txt, nth, s, kit):
    """FREE A PLACE: (t, inv_txt) with `kit` out of the outfit the character has on (9d26590d) and out of every saved
    outfit that names it, and its wardrobe rows no longer marked worn (they stay in the wardrobe), with what changed:
    (t, inv_txt, [[record, kits text before, after]], [[column, row, before, after]], {'off': taken off, 'saved': [the saved
    outfits' numbers]}). None when no record of those names it and no row of it is marked worn."""
    texts = _kits_texts(t, WHO[nth])
    edits, recs, saved, off = [], [], [], False
    for key, ((a, z), text) in sorted(texts.items()):
        if key != WORN and key not in SAVED:
            continue
        kits = _kits_of(text)
        if all(k != kit for k, _ in kits):
            continue
        new = CL._text([x for x in kits if x[0] != kit])
        edits.append((a, z, new))
        recs.append([key, text.decode('latin-1'), new.decode('latin-1')])
        off |= key == WORN or key == s['ptr'][0]
        if key in SAVED:
            saved.append(saved_number(key))
    toks = {(NO.K_FLAG, x['row']): (b'true', b'false') for x in s['closet']['rows'] if x['item'] == int(kit, 16) and x['worn']}
    if not edits and not toks:
        return None
    t2 = M._splice(t, edits) if edits else t
    inv2 = _set_tokens(inv_txt, nth, toks) if toks else inv_txt
    return (t2, inv2, recs, [[c, r, o.decode(), n.decode()] for (c, r), (o, n) in sorted(toks.items())],
            {'off': off or bool(toks), 'saved': sorted(saved)})


def _frees(t, inv_txt, nth, s, others, at, kit):
    """FREE A PLACE: _freeing(kit) when it frees its place `at` (ROOM takes it over then: nothing else in the save names
    the piece any more), else None. Only a piece of ours in the text of ours, never the game's own record (source 'game'),
    a story outfit's piece or a piece of a Character Swap look."""
    p = PIECES.get(kit)
    if (p is None or p.get('src') == 'game' or kit in _story_kits() or kit in _look_kits() or at not in _spots(s['cache'][1])
            or _kitid(s['cache'][1][at]) != kit):
        return None                                    # (2.1.17 CACHE ROOM: a place past 22 too; never 0..11 or 22)
    f = _freeing(t, inv_txt, nth, s, kit)
    if f is None:
        return None
    closet = NO._closet(M._invs(f[1])[nth], nth)
    return f if any(i == at for i, _ in _room(f[0], s['cache'][1], f[1], nth, closet, others)) else None


def _places(t, inv_txt, nth, s, others):
    """read()'s 'places': what holds each place 12..21 of the character's drawing data, and (2.1.17 CACHE ROOM) each entry
    past 22 of a longer cache, in that order (_spots), for the page's list: [{'at', 'kit',
    'name' (ours: the piece's), 'kind', 'saved' (the numbers of the saved outfits that name it), 'free' (FREE A PLACE can
    free it)}]. kind: 'empty'; 'unused' (a piece of ours nothing uses: a new piece takes its place by itself, ROOM);
    'worn', 'saved' or 'worn_saved' (a piece of ours worn now, in a saved outfit, or both); 'story' (a piece of ours a
    story outfit has), 'look' (a Character Swap look's: its face, hair, body or clothes), 'game' (the game's own drawing
    data, or one of ours it wrote itself), 'other' (ours, named elsewhere in the save: the item wheel, a locker, the other
    character)."""
    entries = s['cache'][1]
    reuse = {i for i, _ in _room(t, entries, inv_txt, nth, s['closet'], others)}
    worn = {k for k, _ in _worn_kits(t, s, nth)}
    texts, saved = _kits_texts(t, WHO[nth]), {}
    for key in sorted(SAVED & set(texts), key=saved_number):
        for k, _ in _kits_of(texts[key][1]):
            saved.setdefault(k, []).append(saved_number(key))
    out = []
    for i in _spots(entries):
        e = entries[i]
        if e == BLANK:
            out.append({'at': i, 'kit': None, 'name': None, 'kind': 'empty', 'saved': [], 'free': False})
            continue
        k = _kitid(e)
        p = PIECES.get(k)
        x = {'at': i, 'kit': k, 'name': p['name'] if p else None, 'saved': sorted(set(saved.get(k, []))), 'free': False}
        if i in reuse:
            x['kind'] = 'unused'
        elif p is None and _mixed(k):
            x['name'] = (piece(k) or {}).get('name')
            x['kind'] = 'worn_saved' if k in worn and k in saved else 'worn' if k in worn else 'saved' if k in saved else 'other'
        elif p is None:
            x['kind'] = 'look' if k in _look_kits() else 'game'
        elif k in _story_kits():
            x['kind'] = 'story'
        elif p.get('src') == 'game':
            x['kind'] = 'game'
        elif k in _look_kits():
            x['kind'] = 'look'
        elif k in worn or k in saved:
            x['kind'] = 'worn_saved' if k in worn and k in saved else 'worn' if k in worn else 'saved'
            x['free'] = _frees(t, inv_txt, nth, s, others, i, k) is not None
        else:
            x['kind'] = 'other'
        out.append(x)
    return out


def _free_places(b, frees):
    """FREE A PLACE: each (nth, kit) asked, checked again here (_frees: else 'not_free', nothing written) -> (bytes, [one
    log entry per character: 'freed' [{'kit', 'name', 'off', 'savedIn'}], 'back' {'inv', 'freed': {'records', 'rows'}}]).
    Checked: every other section byte for byte; in PlayerAppearance only the kits of those records, each without exactly
    that piece; in the inventory only those rows' worn marks."""
    ents, secs, gaps, head, tail, ia, ii = _sections(b)
    t, inv = secs[ia], secs[ii]
    others = [x for k, x in enumerate(secs) if k not in (ia, ii)]
    done = {}
    for nth, kit in frees:
        s = _state(t, inv, nth)
        at = [i for i in _spots(s['cache'][1]) if _kitid(s['cache'][1][i]) == kit]     # (2.1.17: past 22 too)
        f = _frees(t, inv, nth, s, others, at[0], kit) if len(at) == 1 else None
        if f is None:
            raise NpcWearError('not_free', kit)
        t, inv, recs, rows, how = f
        me = done.setdefault(nth, {'what': 'npcwear', 'inv': nth, 'who': WHO[nth], 'trial': True, 'pieces': [], 'saved': None,
                                   'freed': [], 'back': {'inv': nth, 'freed': {'records': [], 'rows': []}}})
        me['freed'].append({'kit': kit, 'name': PIECES[kit]['name'], 'off': how['off'], 'savedIn': how['saved']})
        me['back']['freed']['records'] += recs
        me['back']['freed']['rows'] += rows
    secs2 = list(secs)
    secs2[ia], secs2[ii] = t, inv
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    e2, s2, *_ = M._load(out)
    if [e[0] for e in ents] != [e[0] for e in e2] or any(s2[k] != secs[k] for k in range(len(secs)) if k not in (ia, ii)):
        raise NpcWearError('verify_failed', 'sections')
    for nth, me in done.items():                       # each record: the text before, the kit out; the rest of the section
        first, kits = {}, {x['kit'] for x in me['freed']}
        for key, old, _ in me['back']['freed']['records']:
            first.setdefault(key, old.encode('latin-1'))
        now = _kits_texts(s2[ia], WHO[nth])
        if any(_kits_of(now[k][1]) != [x for x in _kits_of(old) if x[0] not in kits] for k, old in first.items()):
            raise NpcWearError('verify_failed', 'freed')
    back_t = s2[ia]                                    # and their way back gives the section back byte for byte
    for nth, me in sorted(done.items(), reverse=True):
        back_t = _texts_back(back_t, nth, me['back']['freed']['records'])
    if back_t != secs[ia]:
        raise NpcWearError('verify_failed', 'freed')
    exp = json.loads(secs[ii])
    invs = _inv_list(exp)
    for nth, me in done.items():
        for c, r, _, n in me['back']['freed']['rows']:
            _col(invs[nth], c)[r] = json.loads(n)
    if json.loads(s2[ii]) != exp:
        raise NpcWearError('verify_failed', 'freed')
    return out, [done[n] for n in sorted(done)]


def _texts_back(t, nth, recs):
    """The way back of FREE A PLACE's records (the last first): each gets its kits text back while it still holds exactly
    what was written ('stale' otherwise)."""
    if not isinstance(recs, list):
        raise NpcWearError('bad_request')
    for x in reversed(recs):
        if (not isinstance(x, list) or len(x) != 3 or not all(isinstance(y, str) for y in x) or not HEX.fullmatch(x[0])
                or not _kits_form(x[1].encode('latin-1'))):
            raise NpcWearError('bad_request')
        now = _kits_texts(t, WHO[nth])
        if x[0] not in now or now[x[0]][1] != x[2].encode('latin-1'):
            raise NpcWearError('stale', 'freed')
        t = M._splice(t, [(*now[x[0]][0], x[1].encode('latin-1'))])
    return t


def _put_on(b, want, items_max, room=True, guid=None, how=None):
    """apply's pieces: (new bytes, log), checked (_verify). room False (2.1.17, Character Swap's clothes: characters.py LOOK
    CLOTHES THAT SHOW): no record of another piece is taken over (ROOM): a look never takes the player's wardrobe rows out,
    so "Back" with the kept copy gives the save back exactly; with no empty place the record goes after the last entry.
    guid (2.1.17, Character Swap's clothes too): the GUID of each row added, from guid(nth, item, slot) (_add_rows)."""
    src, recs = records(), dict(written())                 # the records as their sources have them, and as written
    for n, k, _, _ in want:                                # 2026-12-24 ANY PIECE: the game's own bytes (drawings), exactly
        if (how or {}).get((n, k)) is not None and k not in recs and record_of(k):
            recs[k] = record_of(k)
    if any(k not in recs or k in PIECES and k not in src for _, k, _, _ in want):
        raise NpcWearError('layout', 'data')               # a piece without its record is never written
    ents, secs, gaps, head, tail, ia, ii = _sections(b)
    t, inv_txt = secs[ia], secs[ii]
    try:
        used = M._used_guids(M._invs(inv_txt))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise NpcWearError('layout', 'inventory')
    plans = []
    for nth in (0, 1):
        mine = [w for w in want if w[0] == nth]
        if mine:
            plans.append([nth, *_plan_one(t, inv_txt, nth, mine, recs,
                                          [s for k, s in enumerate(secs) if k not in (ia, ii)] if room else None,
                                          [w[1] for w in want if w[0] != nth], how)])
    t2, inv2 = M._splice(t, [e for p in plans for e in p[1]]), inv_txt     # the spans of both characters, the last first
    for p in plans:
        nth, edits, toks, add, log = p
        try:
            toks = p[2] = _old_tokens(inv2, nth, toks)
            cl = NO._closet(M._invs(inv2)[nth], nth)
            if add and items_max is not None and cl['items'] + len(add) > items_max:
                raise NpcWearError('items_limit', WHO[nth])
            inv2 = _set_tokens(inv2, nth, toks)
            inv2, added, parent = _add_rows(inv2, nth, add, used, guid)
            inv2, taken = _take_rows(inv2, nth, log.pop('take'))     # ROOM: rows of the pieces whose place was taken
        except (M.SaveError, KeyError, IndexError, TypeError, ValueError) as e:
            if isinstance(e, NpcWearError):
                raise
            raise NpcWearError('layout', 'inventory')
        old = [bytes(x) for x in CL.worn_state(t, WHO[nth])['cache'][1]]
        log['back'] = {'inv': nth, 'kits': log.pop('old'), 'nowKits': log['kits'],
                       'cache': [[i, old[i].decode('latin-1'), e.decode('latin-1')] for i, e in enumerate(log['entries'][:len(old)]) if e != old[i]],
                       # 2.1.17 PAST ENTRY 22: the entries put after the last one (the way back takes exactly these out)
                       **({'past': [[i, e.decode('latin-1')] for i, e in enumerate(log['entries'][len(old):], len(old))]}
                          if len(log['entries']) > len(old) else {}),
                       'rows': [[c, r, o.decode(), n.decode()] for (c, r), (o, n) in sorted(toks.items())],
                       'added': [[g, it, sl, st] for (g, it, sl), (_, _, st) in zip(added, add)], 'parent': parent, 'first': cl['n'],
                       'ptr': [log['saved'], log['saved']] if log['saved'] else None, 'taken': taken}
    if t2 == t and inv2 == inv_txt:
        return b, []
    secs2 = list(secs)
    secs2[ia], secs2[ii] = t2, inv2
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    _verify(b, out, plans, ia, ii, recs)
    done = []
    for nth, edits, toks, add, log in plans:
        entries = log.pop('entries')
        if edits or toks or add:
            log['records'] = sum(1 for p in log['pieces'] if p['record'] != 'kept')
            done.append(log)
    return out, done


def _verify(b, out, plans, ia, ii, recs=None):
    """The result read back: every other section byte for byte; PlayerAppearance parsed is the old one with the planned
    worn kits and cache entries (and both pointers on 9d26590d where a saved outfit was worn), and those entries are the
    exact text; the inventory parsed is the old one with the planned tokens and rows; read() finds the character wearing
    9d26590d and each piece worn, with its record and its row marked worn."""
    e1, s1, *_ = M._load(b)
    try:
        e2, s2, *_ = M._load(out)
    except M.SaveError:
        raise NpcWearError('verify_failed', 'load')
    if [e[0] for e in e1] != [e[0] for e in e2] or any(s1[k] != s2[k] for k in range(len(s1)) if k not in (ia, ii)):
        raise NpcWearError('verify_failed', 'sections')
    try:
        exp_a, got_a = json.loads(s1[ia]), json.loads(s2[ia])
        exp_i, got_i = json.loads(s1[ii]), json.loads(s2[ii])
        ents_a = exp_a[PA.CODE]['$0x%08x' % SEC_LOOKS][PA.K_ENTS]
        invs = _inv_list(exp_i)
        for nth, edits, toks, add, log in plans:
            ent = next(e for e in ents_a if PA._hash(e['$key']) == PA.PEDS[nth])
            rec = next(r for r in ent[PA.K_RECS] if PA._hash(r['$key']) == int(WORN, 16))
            rec[PA.K_KITS] = json.loads(CL._text([tuple(x) for x in log['kits']]))
            ent[PA.K_HEAD] = [json.loads(x) for x in log['entries']]
            if log['saved']:
                ent[PA.K_ACTIVE], ent[PA.K_PREF] = {'$data': '0x' + WORN}, {'$data': '0x' + WORN}
            st = CL.worn_state(s2[ia], WHO[nth])
            if st['cache'][1] != log['entries'] or [tuple(x) for x in log['kits']] != st['kits'][1]:
                raise NpcWearError('verify_failed', 'appearance')
            inv, back = invs[nth], log['back']
            for (col, r), (_, new) in toks.items():
                _col(inv, col)[r] = json.loads(new)
            if back['parent'] is not None:
                _col(inv, M.K_PARENTS).append(back['parent'])
            pidx = _col(inv, M.K_PARENTS).index(NO._closet(M._invs(s1[ii])[nth], nth)['root']) if back['added'] else None
            for k, (g, it, sl, st) in enumerate(back['added']):
                for col, v in zip(NO.WARD_COLS, (g, pidx, it, sl, 1, True, st)):
                    _col(inv, col).append(v)
                _col(inv, M.K_ITEMS).append(((back['first'] + k) << 4) | NO.LIST_CLOTHING)
            for r, _, p, _ in back['taken']:                 # ROOM: the rows taken out, the last first (as _take_rows)
                for col in NO.WARD_COLS:
                    del _col(inv, col)[r]
                items = _col(inv, M.K_ITEMS)
                if items[p] != (r << 4) | NO.LIST_CLOTHING:
                    raise NpcWearError('verify_failed', 'taken')
                del items[p]
                items[:] = [(((v >> 4) - 1) << 4) | NO.LIST_CLOTHING if v & 15 == NO.LIST_CLOTHING and v >> 4 > r else v
                            for v in items]
    except (KeyError, IndexError, TypeError, ValueError, StopIteration, fl.FeatureError):
        raise NpcWearError('verify_failed', 'read')
    if got_a != exp_a or got_i != exp_i:
        raise NpcWearError('verify_failed', 'parsed')
    extra = {p['kit'] for _, _, _, _, log in plans for p in log['pieces'] if p['kit'] not in PIECES}
    seen = {r['inv']: r for r in read(out, legs=False, extra=extra)}    # (2.1.17: not THE LEGS' reading, which asks the Characters page)
    for nth, edits, toks, add, log in plans:
        if (edits or toks or add) and not seen.get(nth, {}).get('worn'):
            raise NpcWearError('verify_failed', 'pointers')
        on = {x['kit']: x for x in seen.get(nth, {}).get('on', [])}
        for p in log['pieces']:
            x = on.get(p['kit'])
            if not x or x['state'] != p['state'] or x['record'] != 'same' and not p.get('theirs') or x['row'] != ('worn' if p['slot'] else 'none'):
                raise NpcWearError('verify_failed', p['kit'])
            if recs is not None and p['kit'] in recs and p['kit'] not in PIECES and recs[p['kit']] != __import__('drawings').record(p['kit']):
                raise NpcWearError('verify_failed', p['kit'])     # (ANY PIECE: the game's own bytes, never another text)


def _inv_list(doc):
    """The parsed inventories, in the order money._invs gives them."""
    return doc[M.CODE]['$0x%08x' % SEC_INV]['$0x789bdd41']


def undo(b, backs):
    """The way back: backs, the 'back' of apply's log entries -> the save as it was before. Refused ('stale', nothing
    changed) unless the save still holds exactly what apply wrote there: the worn kits, the cache entries, the row tokens,
    the rows added and, where a saved outfit was worn, both pointers on 9d26590d (they go back to that saved outfit, only
    while it still holds the kits the worn record gets back); 2.1.11 THE LEGS: Jason's records the sliders changed, as
    they wrote them (each gets its kits text back). A copy not in apply's form: 'bad_request'."""
    if not isinstance(backs, list) or not backs:
        raise NpcWearError('bad_request')
    ents, secs, gaps, head, tail, ia, ii = _sections(b)
    t, inv = secs[ia], secs[ii]
    try:
        for bk in sorted(backs, key=lambda x: -x['inv']):
            nth = bk['inv']
            if bk.get('legs') is not None:                  # THE LEGS went in last: their way back first
                if nth != 1:
                    raise NpcWearError('bad_request')
                t = _legs_back(t, bk['legs'])
            if 'kits' in bk:
                old_kits = [tuple(k) for k in bk['kits']]
                if any(len(k) != 2 or not all(isinstance(x, str) and HEX.fullmatch(x) for x in k) for k in old_kits):
                    raise NpcWearError('bad_request')
                s = _state(t, inv, nth)
                (wspan, kits), (_, entries) = s['worn'], s['cache']
                if [list(k) for k in kits] != [list(k) for k in bk['nowKits']]:
                    raise NpcWearError('stale', 'worn')
                edits = [(wspan[0], wspan[1], CL._text(old_kits))]
                for i, old, new in bk['cache']:
                    if entries[i] != new.encode('latin-1'):
                        raise NpcWearError('stale', 'cache')
                    if not isinstance(json.loads(old), dict) or not KIT_FIRST.match(old.encode('latin-1')):
                        raise NpcWearError('bad_request')               # an entry as the game writes one (the kit id first)
                    edits.append((s['spans'][i][0], s['spans'][i][1], old.encode('latin-1')))
                past = bk.get('past') or []            # 2.1.17 PAST ENTRY 22: the entries put after the last one go again,
                if past:                               # only while they are still exactly the last ones
                    if not isinstance(past, list) or any(not isinstance(x, list) or len(x) != 2 or type(x[0]) is not int
                                                         or not isinstance(x[1], str) for x in past) \
                            or [x[0] for x in past] != list(range(past[0][0], past[0][0] + len(past))) or past[0][0] < CACHE_N:
                        raise NpcWearError('bad_request')
                    if len(entries) != past[-1][0] + 1 or any(entries[i] != e.encode('latin-1') for i, e in past):
                        raise NpcWearError('stale', 'cache')
                    edits.append((s['spans'][past[0][0] - 1][1], s['spans'][-1][1], b''))
                if bk.get('ptr') is not None:
                    p = bk['ptr']
                    if not isinstance(p, list) or len(p) != 2 or p[0] != p[1] or not isinstance(p[0], str) or p[0] not in SAVED:
                        raise NpcWearError('bad_request')
                    if s['ptr'] != (WORN, WORN) or None in s['pspans']:
                        raise NpcWearError('stale', 'pointers')
                    was = _record_kits(t, WHO[nth], p[0])
                    if not was or sorted(was) != sorted(old_kits):
                        raise NpcWearError('stale', 'saved')       # that saved outfit holds other kits now (or the copy is not ours)
                    edits += [(a, z, POINTER % x.encode()) for (a, z), x in zip(s['pspans'], p)]
                t = M._splice(t, edits)
                taken = bk.get('taken') or []             # ROOM: the rows taken out go back first (they went out last)
                if taken:
                    if not isinstance(taken, list) or any(
                            not isinstance(r, int) or not isinstance(p, int) or r < 0 or p < 0 or not isinstance(cols, list)
                            or len(cols) != len(NO.WARD_COLS) or not all(isinstance(c, str) and TOKEN.fullmatch(c) for c in cols)
                            or not isinstance(tok, str) or not re.fullmatch(r'[0-9]{1,12}', tok)
                            or int(tok) != (r << 4) | NO.LIST_CLOTHING for r, cols, p, tok in taken):
                        raise NpcWearError('bad_request')
                    cl = s['closet']
                    if cl['n'] != bk['first'] + len(bk['added']) - len(taken) or any(
                            int(cols[0]) in {x['guid'] for x in cl['rows']} for _, cols, _, _ in taken):
                        raise NpcWearError('stale', 'row')
                    inv = _put_rows(inv, nth, taken)
                toks = {(c, r): (n.encode(), o.encode()) for c, r, o, n in bk['rows']}
                rows = {x['guid']: x for x in (NO._closet(M._invs(inv)[nth], nth) if taken else s['closet'])['rows']}
                for g, it, sl, st in bk['added']:
                    x = rows.get(g)
                    if not x or (x['item'], x['slot'], x['worn'], x['state']) != (it, sl, True, st):
                        raise NpcWearError('stale', 'row')
                    toks[(NO.K_FLAG, x['row'])] = (b'true', b'false')
                    toks[(NO.K_WEAR, x['row'])] = (b'%d' % st, b'0')
                try:
                    inv = _set_tokens(inv, nth, toks)
                except NpcWearError:
                    raise NpcWearError('stale', 'tokens')
                inv, _ = NO._remove_garments(inv, nth, [[g, it, sl] for g, it, sl, _ in bk['added']], bk['parent'])
            fr = bk.get('freed')                         # 2.1.15 FREE A PLACE went in first: its way back last
            if fr is not None:
                rows = fr.get('rows') if isinstance(fr, dict) else None
                if not isinstance(rows, list) or any(
                        not isinstance(x, list) or len(x) != 4 or x[0] != NO.K_FLAG or not isinstance(x[1], int)
                        or (x[2], x[3]) != ('true', 'false') for x in rows):
                    raise NpcWearError('bad_request')
                t = _texts_back(t, nth, fr.get('records'))
                try:
                    inv = _set_tokens(inv, nth, {(c, r): (n.encode(), o.encode()) for c, r, o, n in rows})
                except NpcWearError:
                    raise NpcWearError('stale', 'tokens')
            elif 'kits' not in bk and bk.get('legs') is None:
                raise NpcWearError('bad_request')
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise NpcWearError('bad_request') from e
    except M.SaveError as e:
        if isinstance(e, NpcWearError):
            raise
        raise NpcWearError('stale', str(e))
    secs2 = list(secs)
    secs2[ia], secs2[ii] = t, inv
    out = M._rebuild(head, [list(e) for e in ents], secs2, gaps, tail)
    e2, s2, *_ = M._load(out)
    if any(s2[k] != secs[k] for k in range(len(secs)) if k not in (ia, ii)):
        raise NpcWearError('verify_failed', 'sections')
    return out
