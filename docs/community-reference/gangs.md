# Gang operations

## How to

Checklist line: **39** operations cleared (`ganglocationscleared.allgangs`).

A real clear is written in **three** places that must agree:

1. **Stats** — per-location `ganglocationdiscovered` / `ganglocationcleared`, hits, item slots
2. **Enterprises** — Status bits + tasks (`TasksUnlocked`, resolved tasks)
3. **Discovery** — map FlagState for that location

Status bits (Enterprises): tip `0x04`, discovered `0x10`, hit `0x80`, cleared `0x800`.
Map flags: tip `0x100`, discovered `0x200`, cleared `0x80`.

Many locations never get an Enterprises record until the game registers them.
**Do not invent** records for ops that were never found — counters-only edits will desync the map.

Safe subset for editors: only clear ops that are already discovered in all three places with no untaken seen items.

## Locations (44)

| Owner / id | Gang | Kind | Label | Counted toward 39 |
|------------|------|------|-------|:-----------------:|
| `compoundkingfishersbreedingcamp` | kingfishers | compound | Breeding Camp | yes |
| `compoundkingfishersfishingshacks` | kingfishers | compound | Fishing Shacks | yes |
| `compoundkingfishersseedymotel` | kingfishers | compound | Seedy Motel | yes |
| `compoundkingfishersstilthouse` | kingfishers | compound | Stilt House | no |
| `compoundkoltabandonedhotel` | koltandassociates | compound | Abandoned Hotel | yes |
| `compoundkoltandassociatesdocks` | koltandassociates | compound | Docks | yes |
| `compoundkoltbowlingalley` | koltandassociates | compound | Bowling Alley | yes |
| `compoundkoltstashhouse` | koltandassociates | compound | Stash House | yes |
| `compoundkoltworkvangarage` | koltandassociates | compound | Work Van Garage | yes |
| `0xe6902700` |  | compound | Unnamed location | no |
| `compoundfinalchaptercarwash` | finalchapter | compound | Car Wash | yes |
| `compoundfinalchapterclubhouse` | finalchapter | compound | Clubhouse | yes |
| `compoundfinalchaptermethfacility` | finalchapter | compound | Meth Facility | yes |
| `frontfinalchapterbikerbar` | finalchapter | front | Biker Bar (front) | yes |
| `compoundsan4sandrughouse` | san4san | compound | Drug House | yes |
| `compoundsan4sanimportgarage` | san4san | compound | Import Garage | yes |
| `compoundsan4sanrecordingstudio` | san4san | compound | Recording Studio | yes |
| `compoundsan4santowerblock` | san4san | compound | Tower Block | yes |
| `frontsan4sanrareshoes` | san4san | front | Rare Shoes (front) | yes |
| `compoundguardiabrothersboatyard` | guardiabrothers | compound | Boatyard | yes |
| `compoundguardiabrothersdistributioncenter` | guardiabrothers | compound | Distribution Center | yes |
| `compoundguardiabrothersstagingpoint` | guardiabrothers | compound | Staging Point | yes |
| `compoundlapolillanegrafishwarehouse` | lapolillanegra | compound | Fish Warehouse | yes |
| `compoundlapolillanegrasafehouse` | lapolillanegra | compound | Safe House | yes |
| `compoundm7junkyard` | m7 | compound | Junkyard | yes |
| `compoundm7weedgrow` | m7 | compound | Weed Grow | yes |
| `compoundpttyabandonedcommunitycenter` | ptty | compound | Abandoned Community Center | yes |
| `compoundpttyhouselockup` | ptty | compound | House Lockup | yes |
| `compoundpttyillegalgoodsstore` | ptty | compound | Illegal Goods Store | no |
| `compoundcriminalcartheftring` | criminal | compound | Car Theft Ring | yes |
| `compoundcriminaldrugkingpin` | criminal | compound | Drug Kingpin | yes |
| `compoundcriminalecstasygarage` | criminal | compound | Ecstasy Garage | yes |
| `compoundcriminalgraffitilab` | criminal | compound | Graffiti Lab | yes |
| `compoundcriminalindustrialweedgrow` | criminal | compound | Industrial Weed Grow | yes |
| `compoundcriminalmushroomgrow` | criminal | compound | Mushroom Grow | yes |
| `compoundcriminalnarcoboatrunner` | criminal | compound | Narco Boat Runner | yes |
| `compoundcriminalvehiclechopshop` | criminal | compound | Vehicle Chop Shop | yes |
| `compoundcriminalweaponsexport` | criminal | compound | Weapons Export | yes |
| `frontcriminalcigarimport` | criminal | front | Cigar Import (front) | yes |
| `frontcriminalexoticanimals` | criminal | front | Exotic Animals (front) | yes |
| `frontcriminalgasstationmeth` | criminal | front | Gas Station Meth (front) | yes |
| `0x7fc09fac` | criminal | front | Barbershop Drugs (front) | yes |
| `bankdruthers` |  | bank | Bank (Druthers) | no |
| `bankfleecavcia` |  | bank | Bank (Fleeca VCIA) | no |
