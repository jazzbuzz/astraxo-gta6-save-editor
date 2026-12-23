# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
"""Stats (Trial, 2026-12-23): the numbers the game keeps about your story, each one open to edit: race and mission times,
shooting range scores, drone routes, stunt jumps, sports, fishing, driving, combat, wanted levels, money history (the
owner: "when people finish shooting, it have like 0 seconds"). Whiteshark asked for the same: an editor gives all the
gold medals and leaves 0 seconds behind. Story mode only: nothing here goes near GTA Online, and nothing here promises
what Rockstar does.

WHY THE TIMES ARE 0
  A medal and the time it was won with are two different stats. The Completion tab gives the medal (highestmedal 4) and,
  on purpose, no made-up time (sgx/activities2.py: "no best time is written"), so the time stays 0. That has one real
  effect: with a best time of 0 there is no record to beat, so the next slower run in the game becomes the record and can
  take the medal down again (activities2, GitHub #278). A time under the target keeps the gold.

WHAT IT READS AND WRITES
  Stats (0635cbd9): groups of rows (base, qualifier, owner) -> value; owner story000 is the whole game ("Total"),
  charlucia and charjason the two characters, any other owner a place or a mission. Only rows the save already has are
  shown and written: nothing is ever added.
  Race challenges have a second copy: the best time or score is also an int in ScriptContentPersistent (c5c89169, list
  0924889d), and that is the one the MAP shows (found by Whiteshark; stats_data.TRIALS holds the keys). Both are written
  together, the copy only where the save holds its key exactly once. The page shows it when the two disagree.
  The shooting ranges, drones and stunts have no second copy in any save looked at.

NEVER OFFERED (each belongs to another page, or is no number a player has)
  the money balances and their mirrors (money.py keeps them in step), levels and ranks (Player & World), time played
  (Playtime), medals, unlocks, "unique" counters, 100% lines and the fencing totals (Completion), ids, dates and flags,
  and rows whose name nobody knows. BASES is the list of what may be changed; anything else is refused (not_offered).

WHAT GOES ALONG (links; only where the save agrees with the rule before the edit, and never over a value you set yourself)
  Total = Lucia + Jason for counters, the higher of the two for records; a range's accuracy = hits / shots; a shooting
  venue's shots = its courses together; a drone place's best = its best route; the stunt jump records = the best jump;
  a race series = its races together; all stunts = the four kinds together; the fishing and hunting totals; money earned =
  its sources (as Save Garage does it). The page works the same links out while you type; apply() has the last word.

EXAMPLES
  One fixed example per time or score, the same in every save: the ranges from a real save with all 42 golds
  (range_medals.json), races, drones and base jumps from Whiteshark's tables, stunts worked out from the stunt's own id so
  that speed, air time and distance fit together. They are examples a person could have reached, not the game's targets.

  read(b)                 what the page shows (nothing is written)
  find(b, text, start)    every other stat of the save by its English name
  apply(b, choice, raw)   -> (new bytes, log). choice: {'set': [{'k': key, 'from': value, 'to': value}], 'fill': True}
                          'from' is checked against raw (the save as it was read); 'fill' puts the example where a
                          medal or a finished stunt has no time and had none to have in raw: what this Prepare completed.
                          (The page's "Fill the empty ones" sends its numbers in 'set': the user sees and edits them.)
                          All or nothing; the finished save is read back and compared row by row (_check).
                          app.py writes the numbers set by hand before the trophies (one that needs 50 of something
                          counts up from yours) and fills after them (they give golds too)."""
import json
import re
from functools import lru_cache

import money
from contrib import stats_data as sd
from sgx import activities2 as a2, completiondata, featurelib as fl, gamelabels, itemnames, meanings, savedit, statnames, weapontypes
from sgx import money as sgmoney

T, L, J = 0x5b5eeffe, 0xb3634b85, 0x25350e5c          # story000 (the whole game), charlucia, charjason
PEOPLE = (T, L, J)
COLUMNS = (L, J, T)                                    # as the page shows them: the Total last, where a sum is looked for
WHO = {L: ' (Lucia)', J: ' (Jason)'}
STATS, MAP = fl.STATS, 0xc5c89169                      # the stats; ScriptContentPersistent, whose ints the map reads
MAP_LIST = (fl.key(0x24d043f2), fl.key(MAP), fl.key(0x45a134ec), fl.key(0x0924889d))
MAP_KEY, MAP_VALUE = fl.key(0x6098a50e), fl.key(0xf4e53011)
HOUR = 3600000
PAGE = 60                                              # rows a search answers with at a time
SET_MAX = 20000                                        # more edits than a save has rows: not a real request


class StatsError(money.SaveError):
    """bad_request, not_offered, stale_item, bad_value, out_of_range, layout_changed or verify_failed; detail: which stat."""

    def __init__(self, code, detail=''):
        super().__init__(code)
        self.detail = detail


# ---------------------------------------------------------------------------------------------- what may be changed
# stat name | what it is, in English | unit | what the Total does when Lucia's or Jason's changes (+ sum, ^ the higher one)
# units: n a count, pts a score, ms, s, money, pct, kg, mps (metres a second), dist (metres), far (metres, a long way),
# num (a plain number with decimals). A ? after it: nobody has checked that unit in the game yet, and the page says so.
BASES = '''
accuracy|Accuracy|pct|
activity_distance_in|Best time|ms|
ambientdestroyed|Parked vehicles destroyed|n|
attackedby|Attacks on you|n|
attemptedholdups|Muggings tried|n|
attempts|Tries|n|
averageaccuracy|Average accuracy|pct|
averagespeed|Average speed|num?|
bankmoneymax|Highest bank balance|money|
bestcompletiontime|Best time|ms|
bestscore|Best score|pts|
besttime|Best time|ms|
biggestcaught|Heaviest catch|kg?|
bikelandingsontrain|Bike landings on a train|n|
bullseyes|Bullseyes|n|
busted|Arrests|n|
caloriesconsumed|Calories eaten|n|
carjackings|Cars jacked|n|+
cashwon|Cash won|money|
chronoscollected|Chronos collected|n|
cratesdiscovered|Crates found|n|
crimecountlifetime|Crimes|n|+
damagedealt|Damage dealt|num|
damagereceived|Damage taken|num|
deaths|Deaths|n|+
destroyed|Destroyed|n|
destroyedvehiclesrepaired|Wrecked vehicles repaired|n|
diedinmission|Deaths in missions|n|
diedorbustedwantedlevel|Died or busted while wanted|n|+
dist|Distance|far|+
distdriving|Distance driven|far|+
distpass|Distance as a passenger|far|
drawbridgejump|Drawbridge jumps|n|
drivebykills|Drive-by kills|n|
driveduration|Time driven|ms|
evadedwantedlevel|Wanted levels escaped|n|+
exitedvehicles|Times out of a vehicle|n|
exploded|Blown up|n|
explosivedamagehits|Hits with explosives|n|
explosivedamageshots|Explosives used|n|+
extractions|Extractions|n|
farthest100mphstreak|Farthest streak over 100 mph|far|
farthestdist|Farthest distance|dist|^
fastestspeed|Top speed|mps|^
feed|Times fed|n|
firstpersoncamtimems|Time in first person|ms|
firstplacereached|First places|n|
fishcaughtwithbait|Fish caught with a lure|n|
furthestkill|Farthest kill|dist|^
gamescompleted|Games finished|n|
gamescompletedorquit|Games finished or quit|n|
gameslost|Games lost|n|
gamesstarted|Games started|n|
gameswithinpar|Games within par|n|
gameswithpartner|Games with your partner|n|
gameswon|Games won|n|
gymequipmentused|Gym equipment used|n|
gympersonalbest|Gym personal best|n|
headshots|Headshots|n|+
heatcleared|Heat areas cleared|n|
heldduration|Time equipped|ms|+
highestcharacterlevel|Highest character level|n|
highestjump|Highest jump|dist|
hits|Hits|n|
hitsmission|Hits in missions|n|+
hitspeds|People hit|n|+
hitspedsvehicles|Hits on people in vehicles|n|+
hitsreceived|Hits taken|n|+
holdupcash|Cash from muggings|money|+
holdups|Muggings|n|+
holesinone|Holes in one|n|
hotwired|Hotwired|n|
huntinganimalssold|Animals sold|n|
huntingcashcollected|Hunting cash|money|
incapacitations|Knockouts|n|+
itemboughtcount|Items bought|n|
kills|Kills|n|+
killsknockoutsorincapacitations|Kills and all knockouts|n|+
killsorknockouts|Kills and knockouts|n|+
killspree|Kill spree|n|
knockouts|Bare-hand knockouts|n|+
largeaccidents|Big crashes|n|
lifetimeheatareaduration|Time in heat areas|ms|
lifetimeheatduration|Time with heat|ms|
lifetimeincidentsevaded|Police escapes|n|
lifetimemoneyearned|Money earned|money|+
lifetimemoneylost|Money lost|money|+
lifetimemoneyrecovered|Money recovered|money|+
lifetimemoneyspent|Money spent|money|+
lifetimemoneyspentinshoptype|Spent at shops|money|
litonfire|Set on fire|n|
loadoutduration|Time carried|ms|
longest100mphstreak|Longest streak over 100 mph|ms|
longestdist|Longest distance|dist|
longestdrive|Longest drive|dist?|
longestkillspreekillcount|Kills in the longest spree|n|
longestkillspreetimems|Longest kill spree|ms|
longestplayingtimems|Longest session|ms|
longestskydive|Longest skydive|dist|
longestsurvivedfreefall|Longest fall survived|dist|
longestsurvivedfreefallfromejection|Longest fall survived after being thrown out|dist|
longesttime|Longest time|ms|
longesttimeinwantedlevel|Longest time wanted|ms|^
looted|Looted|n|
maxairtime|Air time|ms|^
maxheightaboveground|Highest point|dist?|^
meleecounters|Melee counters|n|+
misses|Missed shots|n|+
moneyspentinshoptypeatonce|Most spent in one visit|money|
mostflips|Flips|n|^
mostflipsinonejump|Most flips in one jump|n|
mostheightgained|Height gained|dist|^
mostrolls|Rolls|n|^
mostspinsinonejump|Most spins in one jump|n|
nearmisses|Near misses|n|
numbercrashes|Crashes|n|
numconsumed|Eaten, drunk or smoked|n|+
numitemsimpounded|Items impounded|n|+
numitemslost|Items lost|n|+
numitemsrecovered|Items recovered|n|+
nummods|Mods fitted|n|
numnegativetemperamentevents|Times you were rude|n|+
numpickedup|Picked up|n|
numpositivetemperamentevents|Times you were kind|n|+
numpurchased|Bought|n|+
numrampages|Rampages|n|+
numsold|Sold|n|
numsurvivedskydives|Skydives survived|n|
numtimescompleted|Times done|n|
numtimesused|Times used|n|
numused|Used|n|+
numvisits|Visits|n|
numworkouts|Workouts|n|
numworkoutscompleted|Gym exercises finished|n|+
owneddestroyed|Own vehicles destroyed|n|
owneddrivedistance|Distance in your own|far|
owneddriveduration|Time in your own|ms|
parachutedeployed|Parachutes opened|n|
pat|Times petted|n|
paynsprayed|Resprays|n|+
photographed|Photos|n|
pickedup|Times picked up|n|
planelandings|Plane landings|n|
planelandingsontrain|Plane landings on a train|n|
praised|Times praised|n|
racescompleted|Races finished|n|
raceslost|Races lost|n|
racesplayed|Races entered|n|
raceswon|Races won|n|
reachedwantedlevel|Wanted levels reached|n|+
recentscore|Last score|pts|
recognitionlost|Recognition cleared|n|
repickedup|Picked up again|n|
robbed|Robberies|n|+
robbedcabinets|Display cases robbed|n|
robbedcashvalue|Cash stolen|money|
robbedlockboxes|Lockboxes robbed|n|
robbedsafes|Safes robbed|n|
robbedtills|Cash registers robbed|n|
robbedvaults|Vaults robbed|n|
scold|Times scolded|n|
selfdamagereceived|Damage to yourself|num|+
shots|Shots fired|n|+
shotscombat|Shots in combat|n|
shottime|Shooting time|ms?|
specialabilityactivenum|Times focus was used|n|
specialabilityactivetime|Time in focus|ms|
spendvehiclemods|Spent on its mods|money|
spendvehicles|Spent on it|money|
spendweaponmods|Spent on its mods|money|
spendweapons|Spent on it|money|
stolen|Stolen|n|+
stolendestroyed|Stolen ones destroyed|n|
stolendrivedistance|Distance in stolen ones|far|
stolendriveduration|Time in stolen ones|ms|
stolenvehiclesbymethod|Vehicles stolen by|n|
stolenvehicletype|Stolen|n|
streakbest|Best streak|n|
stuntsattempted|Stunts tried|n|
stuntscompleted|Stunts landed|n|
stuntsfailed|Stunts failed|n|
survivedfreefalls|Falls survived|n|
thirdpersoncamtimems|Time in third person|ms|
throws|Throws|n|+
time|Time|ms|+
timeaimingdownsights|Time aiming|ms|+
timedriving|Time driven|ms|
timefullyinwater|Time fully in water|ms|
timeincarjacked|Time in jacked cars|ms|
timeincombat|Time in combat|ms|+
timeinhealthstate|Time in this state|ms|
timeinstolen|Time in stolen cars|ms|
timeinstolenorcarjacked|Time in stolen or jacked cars|ms|
timeinwantedlevel|Time wanted|ms|+
timeinwater|Time in water|ms|
timepartiallyinwater|Time partly in water|ms|
timepass|Time as a passenger|ms|
timescancelled|Times quit|n|
timescompleted|Times finished|n|
timesentered|Times started|n|+
timespentinslow|Time in slow motion|ms?|
timesreloaded|Reloads|n|
timesscored|Baskets|n|
timetraveling|Time travelled|ms|
timeused|Time used|ms|
tirespoppedbygunshot|Tires shot out|n|
totalcaught|Fish caught|n|
totaldamage|Damage to vehicles|num|
totaldist|Total distance|far|
totalearnings|Winnings|money|
totallost|Fish lost|n|
totalmeditations|Meditations|n|
totalplayingtimems|Time played|ms|
totaltime|Total time|ms|+
triplebankshots|Triple bank shots|n|
unarmedpedhits|Punches landed|n|+
vehdestructionspree|Vehicles destroyed in one spree|n|
vehiclesimpounded|Vehicles impounded|n|
vehiclesincapacitated|Vehicles disabled|n|
weaponaccuracy|Accuracy|pct|
weaponswitches|Weapon changes|n|+
windowsbroken|Windows broken|n|
windowssmashed|Windows smashed|n|
0x53f5b035|Buffs|n|+
0xdef0d42f|Overpowers|n|+
0x4a9631c8|Wins on the break|n|
0xed878848|Farthest shot|dist|
0x39bd984e|Kills by a fall|n|+
0xa53d61fe|Drive-by shooting time|ms?|
'''
BASE = {}
for _line in BASES.strip().splitlines():
    _n, _label, _unit, _link = _line.split('|')
    BASE[fl.h(_n)] = (_n, _label, _unit, _link)
# the most a value may be set to; a number the game wrote above it stays as it is. Time: the game counts it in 32-bit
# milliseconds, which wrap at 1,193 hours (seen on a PS5, savedit.DEFAULT_MAX), so each character gets half of that.
MOST = {'ms': 596 * HOUR, 's': 596 * 3600, 'money': 999999999, 'n': 999999999, 'pts': 999999999, 'num': 999999999.0,
        'pct': 100.0, 'kg': 99999.0, 'mps': 9999.0, 'dist': 99999000.0, 'far': 99999000.0}

# (the names of 23 of these stats, from bikelandingsontrain to windowssmashed, are Whiteshark's find; see contrib/stats_data.py)
# owners and qualifiers with a name that no table of the project has
PLACES = {'griffin': 'Griffin Shooting Range', 'rodgers': 'Rodgers Ranch & Shooting Range',
          'frontieradventuregolf': 'Frontier Adventure Golf', 'kinggatoradventuregolf': 'King Gator Adventure Golf',
          'dinogolf': 'Dino Golf', 'leaflinksgolf': 'Leaf Links Golf', 'mounthailesgolf': 'Mount Hailes Golf',
          'arcadegamebangforyourbuck': 'Bang For Your Buck', 'arcadegamesurvivor': 'Survivor',
          'arcadegametimejackersrewind': "Time Jackers' Rewind", 'arcadegametenebrae': 'Tenebrae', 'arcadegameany': 'Arcade games',
          'withpartner': 'Together', 'withpartnerfreeroam': 'Together (free roam)', 'raul': 'Raul'}
ARCADE = ('arcadegamebangforyourbuck', 'arcadegamesurvivor', 'arcadegametimejackersrewind', 'arcadegametenebrae')
MINIGOLF, GOLF = ('frontieradventuregolf', 'kinggatoradventuregolf'), ('dinogolf', 'leaflinksgolf', 'mounthailesgolf')
TIMED = ('griffin3pointrange', 'griffinhookrange', 'griffinlooprange', 'griffincompoundrange', 'griffinmazerange',
         'griffinvillarange', 'rodgersmarketrange')      # their score is a time; the others count points
SERIES = (('vc', 'vcgroup', "Hit 'n' Run VC"), ('mud', 'thrillbillymudclubgroup', 'Thrillbilly Mud Club'),
          ('gellhorn', 'gellhornracewaygroup', 'Gellhorn International Raceway'),
          ('boone', 'hamletboonespeedwaygroup', 'Boone Speedway'), ('ambrosia', 'ambrosiagroup', 'Ambrosia Raceway Park'),
          ('lc', 'lcgroup', 'Animal Crackers'))
POOLS = (('pooldelights', 'Delights'), (0x02ee1e5a, "Jacob's Tavern"), ('poolkowaachobee', 'Kowaachobee'),
         ('poolrustyanchor', 'Rusty Anchor'), ('poolskeetersbar', "Skeeter's Bar"),
         ('poolthethirstywolf', 'The Thirsty Wolf'), ('poolzoticos', "Zotico's"))
FENCED = ('soldjewelry', 'soldcash', 'solddrugs', 'soldvehicles', 'soldfence')      # Completion's fencing lines count these
EARNING = ('tasks', 'robberies', 'safe', 'till', 'pickups')                         # savedit.EARN_SOURCES: they make up the total
# the words the game files run together, in English (search and log); any other plain word is only given a capital letter
WORDS = {k: v for k, _, v in (x.strip().partition('=') for x in '''
accomplice=With an accomplice; animal=Animals; bird=Birds; civilian=Civilians; alcoholicdrink=Alcoholic drinks; allcriminals=Criminals; any=All star levels; armed=With a weapon
armour=Body armor; armor=Body armor; assaultanimal=Assault on an animal; assaultlaw=Assault on the police
assaultlivestock=Assault on livestock; atgym=At the gym; atm=ATMs; atmrobbery=ATM robbery; attemptedmurder=Attempted murder
attemptedmurderlaw=Attempted murder of police; bankrobbery=Bank robbery; basejumps=Base jumps; benchpress=Bench press
biggestchain=Biggest chain; bike=Motorcycle; buck=Bucks; buckme=BuckMe; cablecrossover=Cable crossover; chestfly=Chest fly
clean=Clean robberies; clonekey=Key cloner; closerange=Close range; clothingitems=Clothes shops; combatfocus=In focus; cop=Cops
copcar=Police cars; copveh=Police vehicles; cover=In cover; crate=Crates; critter=Critters; cutofftool=Cut-off tool
dangerousdriving=Dangerous driving; doe=Does; driveby=Drive-by; drivingnocrash=Driving without a crash; drown=Drowning
drugabuse=Drug use; dualwield=Two guns; dufflebag=Duffle bag; dumbbellcurls=Dumbbell curls; heli=Helicopter
dumbbellshoulderpress=Dumbbell shoulder press; dyepackjammer=Dye pack jammer; enemy=Enemies; enemies=Enemies; exercising=All exercise
failuretocomply=Failure to comply; fall=Falls; fastfood=Fast food; flyingbird=Flying birds; fooddrinksnacks=Food, drinks and snacks
freeaim=Free aim; frombehind=From behind; fromhip=From the hip; fromrecentpickup=With a weapon just picked up; graverobbery=Grave robbery
gun=With a gun; hipthrust=Hip thrust; hitandrun=Hit and run; hit=Hits; headshot=Headshots; holes09=9 holes; holes18=18 holes
humans=People; human=People; invehicle=In vehicles; jailbreak=Jailbreak; keycloner=Key cloner; kidnappinglaw=Kidnapping of police
knife=Knife; knifeflights=Knife flights; landcraft=Land vehicles; latpulldown=Lat pulldown; law=Law enforcement
lawk9policeunit=Police K9 units; legextension=Leg extension; legpress=Leg press; lockbox=Lockboxes; longrange=Long range
lootedpeds=Looted from people; mediumrange=Medium range; meleeweapon=Melee weapons; metaldetector=Metal detector
modshop=Mod shops; mountedped=On an animal; murderanimal=Killing an animal; murderlaw=Murder of police; murderlivestock=Killing livestock
nodamagereceived=Without taking damage; nonenemy=Not an enemy; oneshot=With one shot; oneshotkills=One-shot kills; onfoot=On foot
packages=Packages; partnerdecoy=Partner as a decoy; partnerhandholding=Holding hands; ped=People; pickups=Found in the world
pullup=Pull-up; punchingbag=Punching bag; quadbike=Quad bike; rampagelaw=Rampage against police; resistarrest=Resisting arrest
roomservice=Room service; runover=Run over; rydeme=RydeMe; sameweaponkill=Kills with one weapon; secretly=Without being seen; shop=All robberies
slimjim=Slim jim; smashedwindow=Smashed window; snapgun=Snap gun; soldcollectibles=Collectibles sold; soldsportscards=Cards sold
specialability=Focus; stashbag=Stash bag; stealthmelee=Stealth melee; stealthmeleeortakedown=Stealth takedowns
stealthrunning=Stealth running; stolengoods=Stolen goods; stoppie=Stoppie; stuntjumps=Stunt jumps; swat=NOOSE; theftanimal=Animal theft
thefthorse=Horse theft; theftlivestock=Livestock theft; theftvehicle=Vehicle theft; threatenlaw=Threatening police; till=Cash registers
tippingdancer=Tips for dancers; tippingdrivers=Tips for drivers; tippinghotel=Hotel tips; tippingwaiters=Tips for waiters
tireflip=Tire flip; tollbooth=Tolls; totalreported=Crimes reported; totalstunts=All stunts; trainrobbery=Train robbery
travelled=All travel; travelledfoot=On foot, all; twowheel=Two wheels; unarmedassault=Unarmed assault; unarmedassaultlaw=Unarmed assault on police
unaware=Not aware of you; underthebridge=Under the bridge; uniqueequipment=Unique equipment; uniqueweapon=With a unique weapon
unpaidtoll=Unpaid toll; vandalismlaw=Vandalism against police; vandalismvehicle=Vehicle vandalism; vandalismvehiclelaw=Vandalism of police vehicles
vaultrobbery=Vault robbery; vehicledestruction=Vehicle destruction; vehicledestructionlaw=Destruction of police vehicles; vehiclejump=Vehicle jump
vehiclemaintenance=Vehicle maintenance; vehiclemods=Vehicle mods; vehiclepurchases=Vehicle purchases; vehiclerecharge=Vehicles recharged
vehiclerecover=Vehicle recovery; vehiclerefuel=Fuel; vehicleregistration=Vehicle registration; vehiclerepairs=Vehicle repairs
vehicleweapon=Weaponized vehicle; weaponpossession=Weapon possession; weaponsmods=Weapon mods; weaponsshop=Gun shops
whiledrunk=While drunk; whilewanted=While wanted; wildanimal=Wild animals; withscope=With a scope; bankvault=Bank vault
basketballshot=Shots; basketballlayup=Layups; basketballscore=Baskets in a row; basketball=All baskets; robbed_satchel_item=From a robbed bag
routea=Route A; routeb=Route B; routec=Route C; locationshole=Hole; carjackedvehicle=Jacked vehicles; swimming=Swimming; tippingtaxi=Taxi tips
ammunationrobberylocations=Ammu-Nation; atmrobberylocations=ATMs; barberrobberylocations=Barbers; barrobberylocations=Bars
clothingstorerobberylocations=Clothing stores; conveniencestorerobberylocations=Convenience stores; delistorerobberylocations=Delis
electronicsstorerobberylocations=Electronics stores; fastfoodjointrobberylocations=Fast food places; jewelrystorerobberylocations=Jewelry stores
liquorstorerobberylocations=Liquor stores; lombankbankrobberylocations=Lombank banks; otherbankrobberylocations=Other banks
pawnstorerobberylocations=Pawn stores; paydayloanrobberylocations=Payday loan shops; shorefrontbankrobberylocations=ShoreFront banks
tattoorobberylocations=Tattoo shops; allgangs=All gangs; allsets=All sets; arcadegameany=Any arcade game; archespuzzle=Arches puzzle; bf=BF
bunkerpuzzle=Bunker puzzle; cctv=CCTV; clothingshop=Clothes shop; destructiblepinkflamingos=Pink flamingos; fencemissions=Fence missions
finalchapter=Final chapter; ganglocation=Gang location; grandmajestic=Grand Majestic; gunshop=Gun shop; hairshop=Hair shop; healthmax=Most health
holdupsrobbery=Hold-ups; hvy=HVY; jobuilt=JoBuilt; lapolillanegra=La Polilla Negra; lcc=LCC; mtl=MTL; musclesands=Muscle Sands
musicmixsets=Music mixes; optionaltasks=Optional tasks; othermissions=Other missions; racechallenges=Race challenges; rhinotank=Rhino Tank
staminamax=Most stamina; storymissions=Story missions; tattooshop=Tattoo shop; uniqueraceswon=Races won; voidpuzzle=Void puzzle; yhotel=Y Hotel
'''.replace('\n', ';').split(';')) if k}
# the project's own labels that only say what kind of thing a row is: no name for a player
VAGUE = re.compile(r'^(Stunt|Race|Stunt jump|Timed stunt|Unique kit|Golf hole|Meditation spot|Discovery category|Challenge category|'
                   r'Stunt group|Stunt jump group|Collectible set|Gang operation slot|Tenebrae arcade game|.*arcade item|Unidentified.*|Shop or venue|Cocaine flamingos or .*|\.\.\..*|\u2026.*)$')
WEAPON_FIX = {'melee_poolcue_default': 'Pool cue', 'melee_golfclub_default': 'Golf club', 'melee_knuckle_default': 'Knuckle dusters',
              'melee_pipewrench_default': 'Pipe wrench', 'sports_american_football_default': 'Football',
              'sports_american_football_mini': 'Mini football', 'sports_american_football_egg': 'Easter egg',
              'sports_flying_disc_default': 'Flying disc', 'sports_tennis_racket_default': 'Tennis racket',
              'melee_shovel_01a': 'Shovel', 'melee_shovel_02a': 'Shovel 2', 'melee_spade_01a': 'Spade', 'melee_spade_02a': 'Spade 2',
              'melee_crowbar_01a': 'Crowbar', 'melee_sledgehammer_01a': 'Sledgehammer', 'proximity_mine_default': 'Proximity mine',
              'thrown_bomb_default': 'Sticky Bomb', 'thrown_item_default': 'Thrown objects'}
# vehicles without a label, or with two to choose from there: the garage's names (engine/neon/vehicles.json), short like the others
CARS = {'216cstreamer_base': 'Streamer 216-C', 'bus2_bank_hiest': 'Bus (bank heist)', 'bus2_dmg_base': 'Bus (damaged)',
        'bus2_frag_base': 'Bus (wrecked)', 'digger_base': 'B3000 Excavator', 'furrowtc2350_base': 'Furrow TC 2350', 'lasso_base': "'90 Lasso",
        'lurepredator_base': 'L35P', 'lurepredator_police': 'L35P (police)', 'mobilityscooter_base': 'Boomazoom',
        'packer_plough': 'Packer (plow)', 'rentalbus_base': 'Rental Bus', 'supervolito_base': 'SuperVolito', 'swamp_base': 'Swamp Blaster',
        'taco_mrtastyrobbery': 'Taco Van (robbery)', 'transgressor_base': "'67 Transgressor", 'yakuruna_base': 'Calder Yakuruna'}
# the game gives these the name of another one: the second gets a number, like the missions that share a name
SECOND = {'ambulance2_base_spec': 'Ambulance (2)', 'discoverable_name_crab_secrearo': 'Karkinos (2)'}

QUALS = {fl.joaat(n): n for n in statnames.QUALIFIER_NAMES}
QUALS.update({fl.joaat(n): n for n in WORDS if fl.joaat(n) not in QUALS})
QUALS.update({fl.joaat('locationshole%d' % i): 'locationshole%d' % i for i in range(18)})
OWNERS = {fl.joaat(n): n for n in statnames.OWNER_NAMES}
OWNERS.update({fl.joaat(n): n for n in PLACES})


@lru_cache(None)
def h(x):
    return fl.h(x) if x else 0


def key(k):
    return '%08x.%08x.%08x' % k


def unkey(text):
    if not isinstance(text, str) or not re.fullmatch(r'[0-9a-f]{8}\.[0-9a-f]{8}\.[0-9a-f]{8}', text):
        raise StatsError('bad_request', 'key')
    return tuple(int(x, 16) for x in text.split('.'))


def one(base, qual=0, owner=T):
    return h(base), h(qual), h(owner)


def three(base, qual=0):
    return [(h(base), h(qual), o) for o in COLUMNS]


_TIMED = frozenset(h(x) for x in TIMED)
_RUN = {x[0] for x in sd.BASE_JUMPS}
_FENCED = frozenset(h(x) for x in FENCED)
_PLAYED = (h('totalplayingtimems'), 0)
# Rows the game has and leaves at 0. Seen in a finished story of 240 hours (the public sample save of Whiteshark's
# repository, read on 2026-12-23; the units and the links below were checked on it too), so an edit would never show.
_sets = lambda d: {k: frozenset(h(q) for q in v) for k, v in d.items()}
_NEVER = _sets({'time': ('travelled',), 'distdriving': ('train',), 'timedriving': ('train',), 'stolenvehicletype': ('canoe', 'train'),
                'numbercrashes': ('boat', 'canoe', 'plane', 'heli', 'train'), 'longestdist': ('vehiclejump',), 'totaldist': ('vehiclejump',),
                'longesttime': ('vehiclejump',)})
_ONLY = _sets({'crimecountlifetime': ('totalreported', 'partnerdecoy'), 'photographed': ('animal',)})     # the others stay 0
_TOTAL = _sets({'totaltime': ('atgym', 'exercising'), 'stolen': ('copveh', 'copcar'), 'paynsprayed': (0,), 'attemptedholdups': (0,),
                'knockouts': ('stealth',), 'kills': ('whiledrunk',)})                    # Lucia's and Jason's rows of these
_ROBBED = frozenset([h('shop'), h('clean')] + [q for q, n in QUALS.items() if n.startswith('region_') or n.endswith('robberylocations')])


@lru_cache(None)
def rule(b, q, o):
    """(unit, link) of a stat this page may change, or None: BASES, without the few rows of a base that mean something else
    or belong to another page."""
    x = BASE.get(b)
    if not x:
        return None
    name, _, unit, link = x
    if name == 'activity_distance_in' and q not in _RUN:          # a time on the 25 base jumps; elsewhere nobody knows
        return None
    if (b, q) == _PLAYED and o in PEOPLE:                         # Playtime's
        return None
    if name == 'lifetimemoneyearned' and (q in _FENCED or o not in PEOPLE):       # Completion's fencing lines
        return None
    if name == 'robbed' and q not in _ROBBED:                     # one shop each: Completion's robberies
        return None
    if name == 'besttime' and o in {h(x) for x in GOLF}:          # an int32 nobody has seen filled in
        return None
    if name == 'destroyed' and q == h('destructiblepinkflamingos'):
        return None
    if q in _NEVER.get(name, ()) or name in _ONLY and q not in _ONLY[name]:
        return None
    if o == T:
        if name == 'gympersonalbest':
            return None
    elif o in PEOPLE and (q in _TOTAL.get(name, ()) or name == 'deaths' and q not in (0, h('fall'))
                          or name == 'kills' and 'weaponspec_' in QUALS.get(q, '')):
        return None
    if name in ('bestscore', 'recentscore') and o in _TIMED:
        unit = 'ms'
    return unit, link


# ---------------------------------------------------------------------------------------------- the names, in English
def _proper(lab):
    """A label in capitals as a name. A short word, or one with a digit or a dash, is a code (CCS, GT, SM-69) and stays as it is."""
    small = {'THE': 'The', 'OF': 'of', 'BAR': 'Bar', 'BAT': 'Bat', 'GYM': 'Gym'}
    word = lambda w: small.get(w) or ('/'.join(x.capitalize() for x in w.split('/')) if re.fullmatch("[A-Z'/]{4,}", w) else w)
    return ' '.join(map(word, lab.split())) if lab.isupper() and len(lab) > 4 else lab


@lru_cache(None)
def _weapon(name):
    spec = name.split('weaponspec_', 1)[1]
    x = fl.joaat(name)
    long = (weapontypes.WEAPONS.get(x) or ('', '', ''))[2]
    lab = WEAPON_FIX.get(spec) or long or itemnames.ITEM_LABELS.get(x) or gamelabels.QUALIFIER_LABELS.get(x) or savedit.weapon_label('weaponspec_' + spec)
    if name.startswith('vehicle_'):
        lab = 'Buzzard guns' if 'buzzard' in name else savedit.weapon_label('weaponspec_' + spec)
    if spec.endswith('_arcade_topdown'):
        lab += ' (arcade)'
    if spec == 'launched_rpg_homing':
        lab += ' (homing)'
    return _proper(lab)


@lru_cache(None)
def qual_name(q):
    """What a player would call qualifier q; '' for none, None when nobody knows (such a row is not offered)."""
    if not q:
        return ''
    for table in (_TRIAL_NAME, _RACE_NAME, _BASE_NAME, sd.JUMP_PLACES, _FLIGHT_NAME):
        if q in table:
            return table[q]
    n = QUALS.get(q)
    if n in SECOND:
        return SECOND[n]
    if n and 'weaponspec_' in n:
        return _weapon(n)
    if n and n.endswith('_spec') and n[:-5] in CARS:
        return CARS[n[:-5]]
    lab = gamelabels.QUALIFIER_LABELS.get(q) or meanings.QUALIFIER.get(q)
    if lab and not VAGUE.match(lab):
        return _proper(lab)
    if not n:
        return None
    if n in WORDS:
        return WORDS[n]
    m = re.fullmatch(r'level([1-6])', n)
    if m:
        return m[1] + (' star' if m[1] == '1' else ' stars')
    m = re.fullmatch(r'locationshole(\d+)', n)
    if m:
        return 'Hole %d' % (int(m[1]) + 1)
    if n.startswith('region_'):
        return n[7:].replace('_', ' ').title()
    if n.startswith('ammo_'):
        return re.sub(r'(?i)\b(rpg|s?mg)\b', lambda m: m[0].upper(), n[5:].replace('_', ' ').capitalize()) + ' ammo'
    if n.endswith('_spec'):
        return n[:-5].replace('_base', '').replace('_', ' ').title()
    return n.capitalize() if re.fullmatch(r'[a-z]{2,14}', n) else None


@lru_cache(None)
def owner_name(o):
    """'' for the game, Lucia and Jason (the page has a column for each), a place or mission by name, None when unknown."""
    if o in PEOPLE:
        return ''
    n = OWNERS.get(o)
    if n in PLACES:
        return PLACES[n]
    if o in _DRONE_NAME:
        return _DRONE_NAME[o]
    if o in _RANGE_NAME:
        return _RANGE_NAME[o]
    return gamelabels.OWNER_LABELS.get(o)


def label(k):
    """'Top speed: Sojourn (taxi)' ..., in English for the log and the search; None for a row without a name."""
    b, q, o = k
    x, qn, on = BASE.get(b), qual_name(q), owner_name(o)
    if x and x[0] in ('gympersonalbest', 'totaltime') and q == h('bike'):       # the gym's, not a motorcycle
        qn = 'Exercise bike'
    if not x or qn is None or on is None:
        return None
    rest = ', '.join(p for p in (on, qn) if p)
    return x[1] + (': ' + rest if rest else '')


def told(k, name=''):
    """The name of row k and whose number it is, for the log and for a refusal."""
    return (name or label(k) or key(k)) + WHO.get(k[2], '')


_TRIAL_NAME = {x[0]: x[1] for x in sd.TRIALS}
_RACE_NAME = {x[0]: 'Race ' + x[2] for x in sd.RACES}
_RACE_NAME.update({fl.h(g): n for _, g, n in SERIES})
_BASE_NAME = {x[0]: x[1] for x in sd.BASE_JUMPS}
_FLIGHTS = sorted(fl.h(x) for x in completiondata.BRIDGES_AND_KNIFE_FLIGHTS)
_BRIDGES = [x for x in _FLIGHTS if x not in sd.KNIFE]
_KNIVES = [x for x in _FLIGHTS if x in sd.KNIFE]
_FLIGHT_NAME = {x: 'Under the bridge %d' % (i + 1) for i, x in enumerate(_BRIDGES)}
_FLIGHT_NAME.update({x: 'Knife flight %d' % (i + 1) for i, x in enumerate(_KNIVES)})
_FLIGHT_NAME.update({fl.h(q): 'Pool, ' + n for q, n in POOLS})
_DRONE_NAME = {fl.h(o): n for o, n, _ in sd.DRONES}
_RANGE_NAME = {fl.h(v + r + 'range'): a2.RANGE_LABELS[r] for v, r, _ in a2.RANGES}
JUMPS = tuple(sd.JUMP_PLACES)
STUNT_KINDS = ('stuntjumps', 'basejumps', 'underthebridge', 'knifeflights')


# ---------------------------------------------------------------------------------------------- one save's stats, read
class Rows:
    """The stats of one save: where every (base, qualifier, owner) sits and what it is. Kept for the next call (_rows), so
    nobody changes one."""

    def __init__(self, txt):
        self.at, self.shut, twice = {}, set(), set()
        try:
            self.groups, self.tables = savedit.stat_rows(txt)
            A, Q, O = (self.tables[x] for x in ('base', 'qual', 'owner'))
            mirrors = savedit.money_bases(A)
            for g, G in self.groups.items():
                for r, (b, q, o) in enumerate(zip(G['base'], G['qual'], G['owner'])):
                    k = (A[b], Q[q], O[o])
                    if k in self.at:
                        twice.add(k)
                    self.at[k] = (g, r)
                    if savedit.is_protected(g, b, mirrors):
                        self.shut.add(k)
        except (sgmoney.SaveError, KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
            raise StatsError('layout_changed', 'stats') from e
        self.shut |= twice                                      # a row the save holds twice: which one counts isn't known
        self._links = self._cat = self._list = None

    def value(self, k, default=None):
        at = self.at.get(k)
        return default if at is None else self.groups[at[0]]['value'][at[1]]

    def type(self, k):
        return self.groups[self.at[k][0]]['type']

    def number(self, k):
        """Whether row k is here, once, and holds a plain number."""
        if k not in self.at or k in self.shut or self.type(k) == 'bool':
            return False
        v = self.value(k)
        return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 2 ** 53

    def rule(self, k):
        return rule(*k) if self.number(k) else None

    def most(self, k):
        """The most row k may be set to: its unit's, its type's, and twice a character's time for the game's Total."""
        unit, link = rule(*k)
        top = MOST[unit.rstrip('?')]
        if unit.startswith('ms') and k[2] == T and link == '+':
            top *= 2
        return min(top, savedit.TYPE_RANGE[self.type(k)][1])

    @property
    def links(self):
        if self._links is None:
            self._links = _links(self)
        return self._links

    @property
    def cat(self):
        if self._cat is None:
            self._cat = _catalogue(self)
        return self._cat


_rows = fl.TextMemo(Rows, size=3)


def _load(b):
    try:
        s = fl.Save(b)
        return s, _rows(s.text(STATS))
    except StatsError:
        raise
    except (sgmoney.SaveError, money.SaveError) as e:
        raise StatsError('layout_changed', str(e)) from e
    except Exception as e:                                       # not a save, or one cut short
        raise StatsError('layout_changed') from e


def _map_ints(s):
    """{key: [(start, end, value)]} of the ints the map reads, or None when this save's list is laid out otherwise."""
    try:
        t = s.text(MAP)
        out = {}
        for x, _ in fl.elements(t, fl.walk(t, *MAP_LIST)[0]):
            i = int(json.loads(t[slice(*fl.member(t, x, MAP_KEY))])['$data'], 16)
            vs, ve = fl.member(t, x, MAP_VALUE)
            out.setdefault(i, []).append((vs, ve, int(t[vs:ve])))
        return out
    except Exception:                                            # no such section, or another layout: no map copies
        return None


# {stat row: the key of the map's copy}
MAPPED = {one('besttime' if kind == 'time' else 'bestscore', k): m for k, _, kind, _, m in sd.TRIALS}


# ---------------------------------------------------------------------------------------------- links
def _calc(how, of, get, old, was):
    """The value a link gives: of its sources' values now (get), from what it was (old) and theirs (was)."""
    if how == '+':
        return max(0, old + sum(get(k) - was(k) for k in of))
    vals = [get(k) for k in of]
    if how == '^':
        return max(vals)
    if how == 'v':                                               # the best time of several, 0 = none yet
        return min((v for v in vals if v), default=0)
    if how == '#':
        return sum(1 for v in vals if v)
    return fl.pct32(vals[0], vals[1])                            # '%': hits, shots


def _holds(st, to, how, of):
    """Whether the save agrees with a link now (a sum: that the parts add up to it)."""
    v = sum(st.value(k) for k in of) if how == '+' else _calc(how, of, st.value, 0, st.value)
    return savedit._same(st.type(to), st.value(to), v)


def _links(st):
    """[(target, how, sources)] of this save, each only where it holds now; Lucia, Jason and the Total: _people."""
    out = []

    def put(to, how, of, sure=False):
        of = [k for k in of if st.number(k)]
        if st.number(to) and of and (how != '%' or len(of) == 2) and (sure or _holds(st, to, how, of)):
            out.append((to, how, of))

    for v, r, tier in a2._courses():
        put(one('accuracy', tier, r), '%', [one('hits', tier, r), one('shots', tier, r)])
    for v, _ in a2.VENUES:
        put(one('shots', 0, v), '+', [one('shots', tier, r) for vv, r, tier in a2._courses() if vv == v])
    for o, _, _ in sd.DRONES:
        put(one('besttime', 0, o), 'v', [one('besttime', r, o) for r in ('routea', 'routeb', 'routec')])
    for base in ('farthestdist', 'mostheightgained'):
        put(one(base, 'stuntjumps'), '^', [one(base, x) for x in JUMPS])
    for base in ('raceswon', 'racesplayed', 'racescompleted', 'raceslost', 'cashwon'):
        for sid, grp, _ in SERIES:
            put(one(base, grp), '+', [one(base, x[0]) for x in sd.RACES if x[1] == sid])
    for base in ('stuntsattempted', 'stuntsfailed', 'stuntscompleted'):          # (a few stunts belong to no kind)
        put(one(base, 'totalstunts'), '+', [one(base, x) for x in STUNT_KINDS], sure=True)
    put(one('totaltime', 'exercising'), '+', [one('totaltime', x) for x in GYM + (0x08c198c4,)])
    put(one('gameswon', 'pool'), '+', [one('gameswon', x) for x, _ in POOLS])
    put(one('averageaccuracy', 0, ARCADE[0]), '%', [one('hits', 0, ARCADE[0]), one('shots', 0, ARCADE[0])])
    for q in QUALS:
        if (h('accuracy'), q, T) in st.at:                                       # a weapon's
            put(one('accuracy', q), '%', [one('hitspeds', q), one('shots', q)])
    for o in PEOPLE:
        put(one('reachedwantedlevel', 'any', o), '+', [one('reachedwantedlevel', x, o) for x in STARS[1:]])
        for base in ('timeinwantedlevel', 'longesttimeinwantedlevel'):
            put(one(base, 'any', o), '^', [one(base, x, o) for x in STARS[1:]])
        put(one('lifetimemoneylost', 0, o), '+', [one('lifetimemoneylost', x, o) for x in LOST[1:]])
    fish = [q for q in QUALS if (h('biggestcaught'), q, T) in st.at and q != h('fish')]
    put(one('totalcaught', 'fish'), '+', [one('totalcaught', q) for q in fish])
    put(one('totallost', 'fish'), '+', [one('totallost', q) for q in fish])
    put(one('biggestcaught', 'fish'), '^', [one('biggestcaught', q) for q in fish])
    put(one('uniquecaught', 'fish'), '#', [one('totalcaught', q) for q in fish])
    animals = [q for q, n in QUALS.items() if n.startswith('discoverable_name_') and q not in fish]
    for base in ('huntinganimalssold', 'huntingcashcollected', 'photographed'):
        put(one(base, 'animal'), '+', [one(base, q) for q in animals])
    put(one('uniquehuntinganimalssold', 'animal'), '#', [one('huntinganimalssold', q) for q in animals])
    put(one('uniquephotographed', 'animal'), '#', [one('photographed', q) for q in animals])
    for o in (L, J):
        put(one('lifetimemoneyearned', 0, o), '+', [one('lifetimemoneyearned', q, o) for q in EARNING], sure=True)
    for base in ('lifetimemoneyearned', 'totalmeditations'):                    # (the Total holds more than the two of them)
        put(one(base, 0, T), '+', [one(base, 0, L), one(base, 0, J)], sure=True)
    return out


def _people(st, b, q):
    """'+' or '^' when the Total of this stat goes along with Lucia's and Jason's in this save, else ''."""
    ks = [(b, q, o) for o in PEOPLE]
    r = rule(b, q, L)
    if not r or not r[1] or not all(st.number(k) for k in ks) or len({st.type(k) for k in ks}) != 1:
        return ''
    return r[1] if _holds(st, ks[0], r[1], ks[1:]) else ''


def _follow(st, want):
    """{row: value} for every row that goes along with the wanted ones, which are never overruled."""
    auto = {}
    get = lambda k: want[k] if k in want else auto[k] if k in auto else st.value(k)
    for _ in range(6):                                           # a jump -> the record; tasks -> Lucia's total -> the game's
        before = dict(auto)
        todo = [x for x in st.links if x[0] not in want and any(k in want or k in auto for k in x[2])]
        moved = {x[0] for x in todo}
        for b, q in {k[:2] for k in (*want, *auto) if k[2] in (L, J)}:
            to = (b, q, T)
            how = '' if to in want or to in moved else _people(st, b, q)
            if how:
                todo.append((to, how, [(b, q, L), (b, q, J)]))
        for to, how, of in todo:
            v = _calc(how, of, get, st.value(to), st.value)
            auto[to] = _number(st.type(to), min(v, savedit.TYPE_RANGE[st.type(to)][1]))
        if auto == before:
            break
    big, who = one('biggestcaught', 'fish'), one('biggestcaughtid', 'fish')
    if big in auto and who in st.at and st.type(who) in ('u32', 'int64'):      # the heaviest fish: the game also keeps which one
        of = next(x[2] for x in st.links if x[0] == big)
        old = max(of, key=st.value)
        if st.value(who) in (0, old[1]):
            new = max(of, key=get)
            auto[who] = new[1] if get(new) else st.value(who)
    return {k: v for k, v in auto.items() if not savedit._same(st.type(k), v, st.value(k))}


def _number(kind, v):
    return fl.f32(v) if kind == 'float' else int(v)


# ---------------------------------------------------------------------------------------------- examples
def _pick(x, what, lo, hi):
    """A number between lo and hi that belongs to stunt x: always the same one."""
    return lo + fl.joaat('%08x.%s' % (x, what)) / 0xffffffff * (hi - lo)


def _stunt_run(x, kind):
    """{stat name: value} of a run that fits together (distance = speed x air time). Made up; see EXAMPLES at the top."""
    speed, dist = {'jump': ((46, 52), (110, 130)), 'base': ((14, 36), (12, 36)), 'flight': ((25, 50), (10, 40))}[kind]
    v, d = round(_pick(x, 'speed', *speed), 2), round(_pick(x, 'distance', *dist), 2)
    out = {'fastestspeed': v, 'farthestdist': d, 'maxairtime': int(d / (.9 * v) * 1000)}
    if kind == 'jump':
        up = round(_pick(x, 'height', 8, 20), 2)
        out.update(mostheightgained=up, maxheightaboveground=round(up + _pick(x, 'ground', 3, 12), 2),
                   mostflips=int(_pick(x, 'flips', 0, 2.99)), mostrolls=int(_pick(x, 'rolls', 0, 1.99)))
    return out


@lru_cache(1)
def _range_runs():
    """{row: value}: the shooting range runs of a real save with all 42 golds (range_medals.json, neon_medals.donor)."""
    import neon_medals
    out = {}
    for (_, b, q, o), tok in neon_medals.donor().items():
        v = neon_medals._num(tok)
        if v is not None:
            out[(b, q, o)] = v
    return out


# ---------------------------------------------------------------------------------------------- the page
GYM = ('benchpress', 'bike', 'cablecrossover', 'chestfly', 'deadlift', 'dips', 'dumbbellcurls', 'dumbbellshoulderpress',
       'hipthrust', 'kettlebell', 'latpulldown', 'legextension', 'legpress', 'pullup', 'punchingbag', 'squat', 'tireflip', 'treadmill')
MOVES = ('travelled', 'travelledfoot', 'walking', 'jogging', 'running', 'sprinting', 'swimming', 'underwater', 'parachute',
         'invehicle', 'landcraft', 'watercraft', 'aircraft')
CLASSES = ('car', 'bike', 'quadbike', 'bicycle', 'boat', 'canoe', 'plane', 'heli', 'train')
STARS = ('any', 'level1', 'level2', 'level3', 'level4', 'level5', 'level6')
TARGETS = ('', 'civilian', 'enemy', 'law', 'cop', 'swat', 'military', 'animal')
EARNED = ('', 'tasks', 'robberies', 'till', 'safe', 'vault', 'lockbox', 'atm', 'lootedpeds', 'pickups', 'buckme', 'investment',
          'interest', 'soldcollectibles', 'soldsportscards')
SPENT = ('activities', 'alcohol', 'ammo', 'armor', 'clothes', 'drink', 'explosives', 'fastfood', 'food', 'grill', 'hair', 'makeup',
         'meleeweapon', 'nails', 'parachute', 'piercings', 'properties', 'roomservice', 'rydeme', 'snacks', 'tattoos', 'taxis',
         'tickets', 'tipping', 'tippinghotel', 'tippingwaiters', 'tollbooth', 'transport', 'vehiclemods', 'vehiclerecover',
         'vehiclerefuel', 'vehicleregistration', 'vehiclerepairs', 'weapons', 'weaponsmods', 'zombix', 'misc')
LOST = ('', 'wasted', 'busted', 'mugged', 'pocket', 'stashbag', 'buckme')
BOUGHT = ('taxis', 'rydeme', 'transport', 'rentals', 'vehiclerefuel', 'vehiclerecharge', 'vehicleregistration')


MACHINES = dict(zip(('buck', 'survivor', 'jackers', 'tenebrae'), ARCADE))      # tables named after their arcade machine
SAME_WORD = {'': 'all', 'travelled': 'all', 'animal': 'animals', 'robberies': 'robbed'}      # a qualifier that reads like another word


def _rows_of(base, quals, first=''):
    """People rows of one stat, one per qualifier; the row's page word is first + the qualifier."""
    return [{'id': first + SAME_WORD.get(q, q), 'c': three(base, q)} for q in quals]


def _catalogue(st):
    """{'groups': [(id, [{'id', 'cols', 'rows'}])], 'ex': {row: example}, 'gap': {rows without a run}}. A table may have its
    own name 'n' (the arcade machines); a column is a word of the page or {'n': a place}. A page row is
    {'id': a word of the page | 'n': an English name, 'c': [stat row or None]} and may have 's' (a name to group under),
    'd' (difficulty), 'no' (number), 'm' (medal 0-4), 'done' (a stunt's completionstate). Groups, tables, columns and rows
    share one list of words (ui/stats-page.locales.js); 'distance.l' is distance, Lucia. Only what this save has stays."""
    ex, gap, groups = {}, set(), []

    def val(base, qual=0, owner=T):
        v = st.value(one(base, qual, owner), 0)
        return v if isinstance(v, (int, float)) else 0

    def empty(done, rows, run):
        """rows of a run nobody recorded: done, and every row of the run still 0 -> each gets its example."""
        if done and any(k in st.at for k in run) and not any(st.value(k, 0) for k in run):
            gap.update(k for k in rows if k and st.rule(k) and not st.value(k) and ex.get(k))

    def group(gid, *tables):
        keep = []
        for tid, cols, rows in tables:
            rows = [dict(x, c=[k if k and st.rule(k) else None for k in x['c']]) for x in rows]
            rows = [x for x in rows if any(x['c'])]
            use = [i for i in range(len(cols)) if any(x['c'][i] for x in rows)]
            if rows:
                keep.append({'id': tid, **({'n': owner_name(h(MACHINES[tid]))} if tid in MACHINES else {}), 'cols': [cols[i] for i in use],
                             'rows': [dict(x, c=[x['c'][i] for i in use]) for x in rows]})
        if keep:
            groups.append((gid, keep))

    P = ('l', 'j', 't')

    # race challenges
    trials = []
    for k, name, kind, example, _ in sd.TRIALS:
        best, jump = one('besttime' if kind == 'time' else 'bestscore', k), one('highestjump', k)
        ex[best] = example
        medal = val('highestmedal', k)
        empty(medal, [best], [best])
        trials.append({'n': name, 'm': medal, 'c': [best, jump if kind == 'score' else None]})

    # drone time trials
    routes, tries = [], []
    for o, name, times in sd.DRONES:
        row = [one('besttime', r, o) for r in ('routea', 'routeb', 'routec')]
        ex.update(zip(row, times))
        for r, k in zip(('routea', 'routeb', 'routec'), row):
            empty(val('completionstate', r, o), [k], [k])
        routes.append({'n': name, 'c': row + [one('besttime', 0, o)]})
        tries.append({'n': name, 'c': [one('attempts', r, o) for r in ('routea', 'routeb', 'routec')]})

    # missions; a name the game uses twice gets a number
    missions = [(owner_name(o), o) for b, q, o in st.at if b == h('bestcompletiontime') and not q and owner_name(o)]
    out, seen = [], {}
    for name, o in sorted(missions, key=lambda x: (x[0].casefold(), x[1])):
        seen[name] = seen.get(name, 0) + 1
        out.append({'n': name if seen[name] == 1 else '%s (%d)' % (name, seen[name]), 'm': val('highestmedal', 0, o),
                    'c': [one('bestcompletiontime', 0, o)]})
    group('times', ('trials', ('best', 'jump'), trials), ('drones', ('routeA', 'routeB', 'routeC', 'bestRoute'), routes),
          ('tries', ('routeA', 'routeB', 'routeC'), tries), ('missions', ('best',), out))

    # shooting ranges
    ranges, run_cols = [], ('bestscore', 'recentscore', 'bullseyes', 'hits', 'shots', 'accuracy', 'timescompleted', 'timescancelled')
    runs = _range_runs()
    for v, r, tier in a2._courses():
        row = [one(c, tier, r) for c in run_cols]
        ex.update({k: runs[k] for k in row[:6] if runs.get(k)})
        medal = val('highestmedal', tier, r)
        empty(medal or val('timescompleted', tier, r), row[:6], [row[0], row[3], row[4]])
        ranges.append({'n': a2.RANGE_LABELS[r[len(v):-len('range')]], 's': dict(a2.VENUES)[v], 'd': tier, 'm': medal, 'c': row})
    group('ranges', ('ranges', ('best', 'last', 'bullseyes', 'hits', 'shots', 'accuracy', 'finished', 'quit'), ranges),
          ('venues', ('time', 'shots'), [{'n': n, 'c': [one('totalplayingtimems', 0, v), one('shots', 0, v)]} for v, n in a2.VENUES]))

    # races
    bases = ('racesplayed', 'racescompleted', 'raceswon', 'raceslost', 'firstplacereached', 'cashwon')
    races = []
    for sid, grp, name in SERIES:
        races.append({'id': 'series', 's': name, 'c': [one(b, grp) for b in bases]})
        races += [{'id': 'race', 'no': x[2], 's': name, 'c': [one(b, x[0]) for b in bases]} for x in sd.RACES if x[1] == sid]
    group('races', ('races', ('entered', 'finished', 'won', 'lost', 'first', 'cash'), races))

    # stunts and jumps
    def stunts(items, kind, cols, meta):
        rows = []
        for i, x in enumerate(items):
            run = _stunt_run(x, kind)
            row = [one(c, x) for c in cols]
            ex.update({one(c, x): v for c, v in run.items() if v})
            done = val('completionstate', x)
            empty(done, row, [one(c, x) for c in ('farthestdist', 'fastestspeed', 'maxairtime')])
            rows.append(dict(meta(i, x), done=done, c=row))
        return rows
    for x, _, par in sd.BASE_JUMPS:
        ex[one('activity_distance_in', x)] = int(par * _pick(x, 'time', .86, .94))
    base = stunts(sorted((x[0] for x in sd.BASE_JUMPS), key=lambda x: _BASE_NAME[x]), 'base',
                  ('activity_distance_in', 'numtimescompleted', 'farthestdist', 'fastestspeed', 'maxairtime'), lambda i, x: {'n': _BASE_NAME[x]})
    for x in base:                                               # the base jump's time by itself: done and no time
        empty(x['done'], x['c'][:1], x['c'][:1])
    jumps = stunts(sorted(JUMPS, key=lambda x: sd.JUMP_PLACES[x].casefold()), 'jump',
                   ('numtimescompleted', 'farthestdist', 'fastestspeed', 'maxairtime', 'mostheightgained', 'maxheightaboveground', 'mostflips', 'mostrolls'),
                   lambda i, x: {'n': sd.JUMP_PLACES[x]})
    flight = ('numtimescompleted', 'farthestdist', 'fastestspeed', 'maxairtime')
    records = [('farjump', 'farthestdist', 'stuntjumps'), ('highjump', 'mostheightgained', 'stuntjumps'), ('mostflips', 'mostflipsinonejump', 0),
               ('mostspins', 'mostspinsinonejump', 0), ('drawbridge', 'drawbridgejump', 0), ('skydive', 'longestskydive', 0),
               ('skydives', 'numsurvivedskydives', 0), ('longfall', 'longestsurvivedfreefall', 0),
               ('thrown', 'longestsurvivedfreefallfromejection', 0), ('falls', 'survivedfreefalls', 0)]
    group('stunts', ('records', ('v',), [{'id': i, 'c': [one(b, q)]} for i, b, q in records]),
          ('stuntjumps', ('done', 'distance', 'speed', 'air', 'height', 'top', 'flips', 'rolls'), jumps),
          ('basejumps', ('best', 'done', 'distance', 'speed', 'air'), base),
          ('underthebridge', ('done', 'distance', 'speed', 'air'), stunts(_BRIDGES, 'flight', flight, lambda i, x: {'id': 'bridge', 'no': i + 1})),
          ('knifeflights', ('done', 'distance', 'speed', 'air'), stunts(_KNIVES, 'flight', flight, lambda i, x: {'id': 'knife', 'no': i + 1})),
          ('stunttotals', ('tried', 'landed', 'failed'), [{'id': q, 'c': [one(b, q) for b in ('stuntsattempted', 'stuntscompleted', 'stuntsfailed')]}
                                                           for q in ('totalstunts',) + STUNT_KINDS]))

    # sports and games
    hole = lambda owners, base: [{'id': 'hole', 'no': i + 1, 'c': [one(base, 'locationshole%d' % i, o) for o in owners]} for i in range(18)]
    course = lambda owners, rows: [{'id': i, 'c': [one(b, q, o) for o in owners]} for i, b, q in rows]
    single = lambda rows, owner=T: [{'id': i, 'c': [one(b, q, owner)]} for i, b, q in rows]
    named = lambda owners: tuple({'n': PLACES[o]} for o in owners)
    group('sports',
          ('gymbest', P, _rows_of('gympersonalbest', GYM, 'gym_')),
          ('gymtime', P, [{'id': 'all', 'c': three('totaltime', 'exercising')}, {'id': 'atgym', 'c': three('totaltime', 'atgym')}] + _rows_of('totaltime', GYM, 'gym_')),
          ('minigolf', named(MINIGOLF), course(MINIGOLF, (('best18', 'bestscore', 'holes18'), ('best9', 'bestscore', 'holes09'), ('holeinone', 'holesinone', 0),
                                                         ('played18', 'gamescompleted', 'holes18'), ('played9', 'gamescompleted', 'holes09'), ('won', 'gameswon', 0),
                                                         ('par', 'gameswithinpar', 0))) + hole(MINIGOLF, 'bestscore')),
          ('golf', named(GOLF), course(GOLF, (('bestround', 'bestscore', 0), ('longdrive', 'longestdrive', 0), ('holeinone', 'holesinone', 0))) + hole(GOLF, 'bestscore')),
          ('pool', ('v',), single((('started', 'gamesstarted', 'pool'), ('won', 'gameswon', 'pool'), ('lost', 'gameslost', 'pool'),
                                   ('onthebreak', 0x4a9631c8, 'pool'), ('bankshots', 'triplebankshots', 'pool')))),
          ('poolwins', ('v',), [{'n': n, 'c': [one('gameswon', q)]} for q, n in POOLS]),
          ('basketball', ('v',), single((('baskets', 'timesscored', 'basketball'), ('jumpshots', 'timesscored', 'basketballshot'), ('layups', 'timesscored', 'basketballlayup'),
                                         ('streak', 'streakbest', 'basketballscore'), ('farshot', 0xed878848, 'basketball')))),
          ('buck', ('v',), single((('played', 'totalplayingtimems', 0), ('earnings', 'totalearnings', 0), ('accuracy', 'averageaccuracy', 0), ('shots', 'shots', 0),
                                   ('hits', 'hits', 0), ('headshots', 'headshots', 0), ('crates', 'cratesdiscovered', 0), ('chain', 'kills', 'biggestchain'),
                                   ('bucks', 'kills', 'buck'), ('does', 'kills', 'doe'), ('critters', 'kills', 'critter')), ARCADE[0])),
          ('survivor', ('v',), single((('played', 'totalplayingtimems', 0), ('kills', 'kills', 0), ('killstreak', 'kills', 'streak'), ('extractions', 'extractions', 0),
                                       ('deaths', 'deaths', 0)), ARCADE[1])),
          ('jackers', ('v',), single((('played', 'totalplayingtimems', 0), ('kills', 'kills', 0), ('enemy', 'kills', 'enemy'), ('chronos', 'chronoscollected', 0),
                                      ('slow', 'timespentinslow', 0)), ARCADE[2])),
          ('tenebrae', ('v',), single((('played', 'totalplayingtimems', 0),), ARCADE[3])))

    # fish and animals
    named_quals = lambda test: sorted((qual_name(q), q) for q, n in QUALS.items() if n.startswith('discoverable_name_') and qual_name(q) and test(q))
    isfish = lambda q: (h('biggestcaught'), q, T) in st.at
    fish = [{'id': 'all', 'c': [one(b, 'fish') for b in ('biggestcaught', 'totalcaught', 'totallost')]}]
    fish += [{'n': n, 'c': [one(b, q) for b in ('biggestcaught', 'totalcaught', 'totallost')]} for n, q in named_quals(isfish)]
    acts = ('photographed', 'kills', 'attackedby', 'huntinganimalssold', 'huntingcashcollected', 'pat', 'feed', 'praised')
    animals = [{'id': 'all', 'c': [one(b, 'animal') for b in acts]}]
    animals += [{'n': n, 'c': [one(b, q) for b in acts]} for n, q in named_quals(lambda q: not isfish(q))]
    group('nature', ('fish', ('heaviest', 'caught', 'gotaway'), fish),
          ('animals', ('photos', 'kills', 'attacks', 'sold', 'cash', 'petted', 'fed', 'praised'), animals))

    # driving and travel
    cars = sorted((qual_name(q), q) for (b, q, o) in st.at if b == h('timetraveling') and o == T and qual_name(q))
    group('driving',
          ('drive', ('v',), single((('speed', 'fastestspeed', 0), ('far100', 'farthest100mphstreak', 0), ('long100', 'longest100mphstreak', 0),
                                    ('bigcrashes', 'largeaccidents', 0), ('landings', 'planelandings', 0), ('repaired', 'destroyedvehiclesrepaired', 0),
                                    ('impounded', 'vehiclesimpounded', 0), ('wrecked', 'owneddestroyed', 0)))),
          ('tricks', ('longestdist', 'totaldist', 'longesttime', 'totaltime'), [{'id': q, 'c': [one(b, q) for b in ('longestdist', 'totaldist', 'longesttime', 'totaltime')]}
                                                                               for q in ('wheelie', 'stoppie', 'twowheel')]),
          ('moves', ('distance.l', 'distance.j', 'distance.t', 'time.l', 'time.j', 'time.t'),
           [{'id': SAME_WORD.get(q, q), 'c': three('dist', q) + three('time', q)} for q in MOVES]),
          ('classes', ('distance.l', 'distance.j', 'distance.t', 'drivetime', 'ridedist', 'ridetime', 'crashes', 'stolen'),
           [{'id': q, 'c': three('distdriving', q) + [one(b, q) for b in ('timedriving', 'distpass', 'timepass', 'numbercrashes', 'stolenvehicletype')]} for q in CLASSES]),
          ('steal', P, [{'id': i, 'c': three(b, q)} for i, b, q in (
              ('stolen', 'stolen', 'vehicle'), ('copveh', 'stolen', 'copveh'), ('jacked', 'carjackings', 0), ('hotwired', 'hotwired', 'vehicle'),
              ('slimjim', 'stolenvehiclesbymethod', 'slimjim'), ('window', 'stolenvehiclesbymethod', 'smashedwindow'), ('keycloner', 'stolenvehiclesbymethod', 'clonekey'),
              ('resprays', 'paynsprayed', 0))]),
          ('vehicles', ('time', 'distance', 'speed'), [{'n': n, 'c': [one(b, q) for b in ('timetraveling', 'dist', 'fastestspeed')]} for n, q in cars]))

    # combat
    guns = sorted((qual_name(q), q) for q, n in QUALS.items() if 'weaponspec_' in n and 'arcade' not in n and (h('shots'), q, T) in st.at)
    group('combat',
          ('fight', P, [{'id': i, 'c': three(b, q)} for i, b, q in (
              ('shots', 'numused', 'ammo'), ('accuracy', 'weaponaccuracy', 0), ('headshots', 'headshots', 0), ('misses', 'misses', 0), ('incombat', 'timeincombat', 0),
              ('aiming', 'timeaimingdownsights', 0), ('farkill', 'furthestkill', 0), ('killstreak', 'streakbest', 'kills'), ('headstreak', 'streakbest', 'headshot'),
              ('reloads', 'timesreloaded', 0), ('dealt', 'damagedealt', 0), ('taken', 'damagereceived', 0))]),
          ('kills', P, _rows_of('kills', TARGETS + ('armed', 'melee', 'explosion', 'fire', 'driveby', 'runover', 'vehicleweapon', 'stealthmeleeortakedown'))
           + [{'n': 'Kingfishers', 'c': three('kills', 'kingfishers')}]),
          ('knockouts', P, _rows_of('incapacitations', TARGETS[:-1] + ('armed', 'stealthmeleeortakedown'))),
          ('deaths', P, _rows_of('deaths', ('', 'combat', 'law', 'fall', 'explosion', 'fire', 'drown', 'runover', 'animal', 'whilewanted'))),
          ('destroyed', ('v',), single((('landcraft', 'destroyed', 'landcraft'), ('aircraft', 'destroyed', 'aircraft'), ('watercraft', 'destroyed', 'watercraft'),
                                        ('copveh', 'destroyed', 'copveh'), ('disabled', 'vehiclesincapacitated', 0), ('cctv', 'destroyed', 'cctv')))),
          ('weapons', ('kills', 'knockouts', 'headshots', 'hits', 'shots', 'accuracy', 'farkill', 'time'),
           [{'n': n, 'c': [one(b, q) for b in ('kills', 'incapacitations', 'headshots', 'hitspeds', 'shots', 'accuracy', 'furthestkill', 'heldduration')]} for n, q in guns]))

    # wanted and crime
    stars = lambda base: [{'id': 'allstars' if q == 'any' else 'stars', **({} if q == 'any' else {'no': int(q[5:])}), 'c': three(base, q)} for q in STARS]
    group('wanted', ('reached', P, stars('reachedwantedlevel')), ('escaped', P, stars('evadedwantedlevel')), ('wantedlost', P, stars('diedorbustedwantedlevel')),
          ('wantedtime', P, stars('timeinwantedlevel')), ('wantedlong', P, stars('longesttimeinwantedlevel')),
          ('police', ('v',), single((('arrests', 'busted', 0), ('heat', 'heatcleared', 0), ('heattime', 'lifetimeheatareaduration', 0)))),
          ('escapes', ('v',), single((('law', 'lifetimeincidentsevaded', 'law'), ('travelledfoot', 'lifetimeincidentsevaded', 'onfoot'),
                                      ('landcraft', 'lifetimeincidentsevaded', 'landcraft'), ('aircraft', 'lifetimeincidentsevaded', 'aircraft'),
                                      ('watercraft', 'lifetimeincidentsevaded', 'watercraft'), ('k9', 'lifetimeincidentsevaded', 'lawk9policeunit')))),
          ('recognition', ('v',), single((('all', 'recognitionlost', 'all'), ('appearance', 'recognitionlost', 'appearance'), ('clothes', 'recognitionlost', 'clothing'),
                                          ('vehicle', 'recognitionlost', 'vehicle'), ('partner', 'recognitionlost', 'partner')))),
          ('crime', P, [{'id': i, 'c': three(b, q)} for i, b, q in (
              ('reported', 'crimecountlifetime', 'totalreported'), ('robbed', 'robbed', 'shop'), ('clean', 'robbed', 'clean'))]
           + [{'id': 'robbedtogether', 'c': [None, None, one('robbed', 'shop', 'withpartner')]}]
           + [{'id': i, 'c': three(b, q)} for i, b, q in (
               ('muggings', 'holdups', 0), ('mugcash', 'holdupcash', 0), ('till', 'robbedtills', 0), ('safe', 'robbedsafes', 0),
               ('lockbox', 'robbedlockboxes', 0), ('vault', 'robbedvaults', 0), ('stolencash', 'robbedcashvalue', 0))]))

    # money history
    group('money', ('earned', P, _rows_of('lifetimemoneyearned', EARNED)), ('spent', P, _rows_of('lifetimemoneyspent', SPENT)),
          ('moneylost', P, _rows_of('lifetimemoneylost', LOST)), ('bought', P, _rows_of('numpurchased', BOUGHT)),
          ('bank', P, [{'id': 'bankmax', 'c': three('bankmoneymax', 0)}, {'id': 'recovered', 'c': three('lifetimemoneyrecovered', 'stashbag')}]))

    # everyday life
    group('life', ('eat', P, _rows_of('numconsumed', ('food', 'drink', 'alcoholicdrink')) + [{'id': 'calories', 'c': three('caloriesconsumed', 0)}]
                   + _rows_of('numused', ('adrenaline', 'cigarettes', 'cigars', 'vape', 'weed', 'coke', 'zombix'))),
          ('body', P, [{'id': i, 'c': three(b, q)} for i, b, q in (
              ('workouts', 'numworkoutscompleted', 0), ('meditations', 'totalmeditations', 0))]),
          ('buffs', P, _rows_of(0x53f5b035, ('', 'health', 'stamina', 'focus'))), ('overpowers', P, _rows_of(0xdef0d42f, ('', 'health', 'stamina', 'focus'))),
          ('sessions', ('v',), single((('session', 'longestplayingtimems', 0), ('firstperson', 'firstpersoncamtimems', 0), ('thirdperson', 'thirdpersoncamtimems', 0),
                                   ('hands', 'totalplayingtimems', 'partnerhandholding'))) + [{'id': 'together', 'c': [one('totalplayingtimems', 0, 'withpartnerfreeroam')]}]),
          ('looted', ('v',), single((('people', 'looted', 'humans'), ('enemy', 'looted', 'enemies'), ('objects', 'looted', 'objects'), ('unseen', 'looted', 'secretly')))),
          ('things', ('v',), single((('gotammo', 'numpickedup', 'ammo'), ('gotweapon', 'numpickedup', 'weapon'), ('masks', 'numtimesused', 'masks'), ('armor', 'numtimesused', 'armor'),
                                     ('detector', 'numtimesused', 'metaldetector'), ('binoculars', 'timeused', 'binoculars'), ('windows', 'windowsbroken', 0)))))
    return {'groups': groups, 'ex': ex, 'gap': gap}


def _fields(st, ints, keys):
    """The page's list of numbers: [[key, value, unit, {more}]] for keys, in that order. more (each only where it applies):
    x the most it may be set to (when not its unit's usual limit), e the example, g 1 no run was ever recorded, map the
    map's own copy (null: none that can be told apart), l what it follows: [how, places in this list], p '+' or '^': its
    Lucia and Jason (when none of l moved), t the most its place in the save can hold (whole numbers that follow others)."""
    place, ex, gap = {k: i for i, k in enumerate(keys)}, st.cat['ex'], st.cat['gap']
    links = {to: (how, of) for to, how, of in st.links}
    out = []
    for k in keys:
        unit = st.rule(k)[0]
        more, top = {}, st.most(k)
        if top != MOST[unit.rstrip('?')]:
            more['x'] = top
        if k in ex:
            more['e'] = ex[k]
        if k in gap:
            more['g'] = 1
        if k in MAPPED:
            copies = (ints or {}).get(MAPPED[k]) or []
            more['map'] = copies[0][2] if len(copies) == 1 else None
        if k in links:
            how, of = links[k]
            if how == '+' or all(x in place for x in of):
                more['l'] = [how] + [place[x] for x in of if x in place]
        if k[2] == T:
            how = _people(st, k[0], k[1])
            if how:
                more['p'] = how
        if ('l' in more or 'p' in more) and st.type(k) != 'float':
            more['t'] = savedit.TYPE_RANGE[st.type(k)][1]
        out.append([key(k), st.value(k), unit] + ([more] if more else []))
    return out


def read(b):
    """Everything the page shows of save b: {'groups': [{'id', 'tables': [{'id', 'cols', 'rows'}]}], 'f': _fields, 'most':
    {unit: limit}, 'others': how many more stats find() knows}. A row's 'c' holds places in 'f' (null: no such stat)."""
    s, st = _load(b)
    keys, place = [], {}
    groups = []
    for gid, tables in st.cat['groups']:
        for t in tables:
            for x in t['rows']:
                for k in x['c']:
                    if k and k not in place:
                        place[k] = len(keys)
                        keys.append(k)
        groups.append({'id': gid, 'tables': [dict(t, rows=[dict(x, c=[place[k] if k else None for k in x['c']]) for x in t['rows']]) for t in tables]})
    return {'groups': groups, 'f': _fields(st, _map_ints(s), keys), 'most': MOST, 'others': len(_others(st))}


def _others(st):
    """[(English name, (base, qualifier, owner or None for the three people columns))] of the stats that are not on the page."""
    if st._list is None:
        shown = {k for _, tables in st.cat['groups'] for t in tables for x in t['rows'] for k in x['c'] if k}
        found = {}
        for k in st.at:
            if k not in shown and st.rule(k):
                name = label(k)
                if name:
                    found[(k[0], k[1], None if k[2] in PEOPLE else k[2])] = name
        st._list = sorted((name, w) for w, name in found.items())
        st._list.sort(key=lambda x: [int(p) if p.isdigit() else p for p in re.split('([0-9]+)', x[0].casefold())])      # Hole 2 before Hole 10
    return st._list


def find(b, text='', start=0):
    """The save's other stats whose English name holds every word of text, PAGE at a time from start: {'total', 'start',
    'rows': [{'n', 'c': [Lucia, Jason, Total]}], 'f'} as read(); a place's number stands under Total."""
    if not isinstance(text, str) or len(text) > 80 or type(start) is not int or start < 0:
        raise StatsError('bad_request')
    s, st = _load(b)
    words = text.casefold().split()
    hits = [x for x in _others(st) if all(w in x[0].casefold() for w in words)]
    shown = {k for _, tables in st.cat['groups'] for t in tables for x in t['rows'] for k in x['c'] if k}
    keys, rows = [], []
    for name, (bh, q, o) in hits[start:start + PAGE]:
        cells = [(bh, q, w) for w in COLUMNS] if o is None else [None, None, (bh, q, o)]
        cells = [k if k and k not in shown and st.rule(k) else None for k in cells]
        rows.append({'n': name, 'c': [None if k is None else len(keys) + sum(1 for y in cells[:i] if y) for i, k in enumerate(cells)]})
        keys += [k for k in cells if k]
    return {'total': len(hits), 'start': start, 'rows': rows, 'f': _fields(st, _map_ints(s), keys)}


# ---------------------------------------------------------------------------------------------- writing
def _show(v, unit):
    """A value for the log."""
    unit = unit.rstrip('?')
    if v is None:
        return '-'
    if unit in ('ms', 's'):
        ms = int(v) * (1000 if unit == 's' else 1)
        head = '%d:%02d:%02d' % (ms // HOUR, ms // 60000 % 60, ms // 1000 % 60) if ms >= HOUR else '%d:%02d' % (ms // 60000, ms // 1000 % 60)
        return head + ('.%03d' % (ms % 1000) if unit == 'ms' else '')
    if unit == 'money':
        return '${:,}'.format(int(v))
    if isinstance(v, int):
        return '{:,}'.format(v)
    return '%s%s' % (('%.2f' % v).rstrip('0').rstrip('.'), {'mps': ' m/s', 'dist': ' m', 'far': ' m', 'pct': '%', 'kg': ' kg'}.get(unit, ''))


def _wanted(st, ref, choice):
    """{row: new value} of the page's choice, each checked. The number a row already has is a choice too: it stays as it is,
    whatever goes along, and the map's copy is put right."""
    if not isinstance(choice, dict) or not choice or set(choice) - {'set', 'fill'} or not isinstance(choice.get('fill', False), bool):
        raise StatsError('bad_request')
    items = choice.get('set') or []
    if not isinstance(items, list) or len(items) > SET_MAX:
        raise StatsError('bad_request')
    want = {}
    for x in items:
        if not isinstance(x, dict) or set(x) != {'k', 'from', 'to'}:
            raise StatsError('bad_request')
        k = unkey(x['k'])
        name = told(k)
        if k in want:
            raise StatsError('bad_request', name)
        if k not in st.at or k not in ref.at:
            raise StatsError('stale_item', name)
        if not st.rule(k) or label(k) is None:
            raise StatsError('not_offered', name)
        kind = st.type(k)
        for v in (x['from'], x['to']):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise StatsError('bad_value', name)
        try:
            was, to = savedit.coerce(kind, x['from']), savedit.coerce(kind, x['to'])
        except sgmoney.SaveError as e:
            raise StatsError(str(e) if str(e) in ('bad_value', 'out_of_range') else 'bad_value', name) from e
        if ref.type(k) != kind or not savedit._same(kind, was, ref.value(k)):
            raise StatsError('stale_item', name)
        if to > st.most(k) and not savedit._same(kind, to, max(was, st.most(k))):
            raise StatsError('out_of_range', name)
        want[k] = _number(kind, to)
    return want


def apply(b, choice, raw=None, kept=()):
    """(new bytes, log) for the page's choice (see the top); raw: the save the page read (left out: b itself, and 'fill' takes
    every empty run); kept: keys of numbers set by hand earlier in the same Prepare, which nothing here changes again. A log
    row: {'k', 'label', 'from', 'to', 'how'}, how: 'set' by the user, 'example' (fill), 'along' (a link) or 'map' (its copy)."""
    s, st = _load(b)
    ref = st if raw is None or raw == b else _load(raw)[1]
    want = _wanted(st, ref, choice)
    mine = set(want)
    hand = {k: st.value(k) for k in map(unkey, kept) if k in st.at}
    if choice.get('fill'):
        for k in st.cat['gap'] - (set() if raw is None else ref.cat['gap']):
            if k not in want and k not in hand:
                want[k] = _number(st.type(k), min(st.cat['ex'][k], st.most(k)))
    along = _follow(st, {**hand, **want})
    values = {k: v for k, v in {**along, **want}.items() if not savedit._same(st.type(k), v, st.value(k))}

    # the map's copies of the race challenges
    ints, moves = _map_ints(s), {}
    for k in want:
        copies = (ints or {}).get(MAPPED.get(k)) or []
        if len(copies) == 1:
            v = values.get(k, st.value(k))
            if v != copies[0][2]:
                moves[MAPPED[k]] = (copies[0], int(v), k)
    if not values and not moves:
        return b, []

    txt = s.text(STATS)
    rows = {}
    for k, v in values.items():
        g, r = st.at[k]
        rows.setdefault(g, {})[r] = v
    try:
        for g, new in rows.items():
            G = st.groups[g]
            a, z = savedit._val_span(txt, g, len(G['value']))
            toks = txt[a:z].split(b',')
            for r, v in new.items():
                if not savedit._same(G['type'], savedit._parse_tok(G['type'], toks[r]), G['value'][r]):
                    raise StatsError('verify_failed', 'stats')
                toks[r] = savedit._fmt(G['type'], v)
            txt = txt[:a] + b','.join(toks) + txt[z:]
        s.set_text(STATS, txt)
        if moves:
            m = s.text(MAP)
            for (vs, ve, old), v, _ in sorted(moves.values(), key=lambda x: -x[0][0]):
                m = m[:vs] + b'%d' % v + m[ve:]
            s.set_text(MAP, m)
        out = money._rebuild(s.head, [list(e) for e in s.ents], list(s.secs), s.gaps, s.tail)
        _check(b, out, rows, {i: v for i, (_, v, _) in moves.items()})
    except StatsError:
        raise
    except Exception as e:                                       # anything unforeseen: nothing is written
        raise StatsError('verify_failed', type(e).__name__) from e

    log = []
    for k, v in values.items():
        unit = (rule(*k) or ('n', ''))[0]
        name = {h('uniquecaught'): 'Species caught', h('uniquephotographed'): 'Animals photographed',
                h('uniquehuntinganimalssold'): 'Species sold', h('biggestcaughtid'): 'Heaviest fish: which one'}.get(k[0], '')      # (counters no page row has)
        log.append({'k': key(k), 'label': told(k, name), 'from': _show(st.value(k), unit), 'to': _show(v, unit),
                    'how': 'set' if k in mine else 'example' if k in want else 'along'})
    log += [{'k': key(k), 'label': label(k) + ' (on the map)', 'from': _show(c[2], rule(*k)[0]), 'to': _show(v, rule(*k)[0]), 'how': 'map'}
            for c, v, k in moves.values()]
    order = {'set': 0, 'example': 1, 'map': 2, 'along': 3}
    return out, sorted(log, key=lambda x: (order[x['how']], x['label']))


def _money_of(b):
    try:
        return [(x['kind'], x['value']) for x in money.scan(b)['items'] if x['kind'] in ('cash', 'bank', 'savings', 'pending', 'stash')]
    except (money.SaveError, KeyError, IndexError, TypeError, ValueError):       # not readable: the same answer on both sides
        return None


def _check(b, out, rows, ints):
    """The finished save, read again from its bytes, against the one before: the same sections in the same order, only the
    stats and the map's ints changed, there exactly the wanted rows ({group: {row: value}}, {int key: value}), every other
    row as it was, and the money as it was."""
    def bad(what):
        raise StatsError('verify_failed', what)
    e0, s0, g0, _, t0 = money._load(b)
    e1, s1, g1, _, t1 = money._load(out)
    if [e[:3] for e in e0] != [e[:3] for e in e1] or g0 != g1 or t0 != t1:
        bad('sections')
    moved = {e[0] for e, x, y in zip(e0, s0, s1) if x != y}
    if moved - {STATS, MAP} or bool(rows) != (STATS in moved) or bool(ints) != (MAP in moved):
        bad('sections')
    at = {e[0]: i for i, e in enumerate(e0)}
    if rows:
        old, new = json.loads(s0[at[STATS]]), json.loads(s1[at[STATS]])
        A, Z = (x[savedit.STAT_PATH[0]][savedit.STAT_PATH[1]] for x in (old, new))
        for g, want in rows.items():
            va, vz = (savedit._arr(x[g][savedit.K_VAL]) for x in (A, Z))
            kind = savedit.GROUP_TYPES[g]
            if len(va) != len(vz):
                bad('rows')
            for r, v in want.items():
                if type(vz[r]) is bool or not savedit._same(kind, vz[r], v) or (kind != 'float' and vz[r] != v):
                    bad('values')
                vz[r] = va[r]                                     # put back, so that the rest can be compared as a whole
        if old != new:
            bad('other stats')
    if ints:
        old, new = json.loads(s0[at[MAP]]), json.loads(s1[at[MAP]])
        a, z = (x[MAP_LIST[0]][MAP_LIST[1]][MAP_LIST[2]][MAP_LIST[3]] for x in (old, new))
        left = dict(ints)
        if len(a) != len(z):
            bad('map')
        for x, y in zip(a, z):
            i = int(y[MAP_KEY]['$data'], 16)
            if i in left:
                if y[MAP_VALUE] != left.pop(i):
                    bad('map')
                y[MAP_VALUE] = x[MAP_VALUE]
        if left or old != new:
            bad('map')
    if _money_of(b) != _money_of(out):
        bad('money')
