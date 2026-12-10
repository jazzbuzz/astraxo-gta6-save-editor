# Stunt jumps

## How to

- **130** locations
- Stats: `stuntscompleted.stuntjumps`
- Challenge counters: `stuntjumpchallengescompleted.*` (including county rows)
- Discovery category: `0x07b59c95`
- Counties: Vice-Dale 55, Mariana 17, Leonard 13, Lummox 16, Kelly 29

### Common bug: discovered but challenges missing

| `completionstate` | Meaning |
|------------------:|---------|
| `1` | Jump found / completed once — **challenge still open** |
| `3` | Challenge done (menu “challenges x / 130”) |

Editors that only set `found` / state `1` leave challenges incomplete. Always set state **`3`** (and bump `stuntjumpchallengescompleted`) when marking jumps fully done.

Also complete the **map Discovery** category `0x07b59c95`, not only stats.

Per-jump rows also track best distance / speed / flips for challenge medals.

## Hashes

**Count: 130**

| # | Hash |
|--:|------|
| 1 | `0x011ee08f` |
| 2 | `0x01a33da4` |
| 3 | `0x08c932bb` |
| 4 | `0x0c502675` |
| 5 | `0x0c900c07` |
| 6 | `0x0e21e0eb` |
| 7 | `0x105e920c` |
| 8 | `0x125302be` |
| 9 | `0x13c25f39` |
| 10 | `0x16e21f8c` |
| 11 | `0x17ceb165` |
| 12 | `0x18823e2f` |
| 13 | `0x1b88834a` |
| 14 | `0x1fcc27aa` |
| 15 | `0x24f5ae57` |
| 16 | `0x25e2d344` |
| 17 | `0x2fbc25bc` |
| 18 | `0x2ff538ab` |
| 19 | `0x30f0e1b9` |
| 20 | `0x32417154` |
| 21 | `0x3504d25d` |
| 22 | `0x373d542f` |
| 23 | `0x377e2232` |
| 24 | `0x3c75f6cc` |
| 25 | `0x3f2ba53a` |
| 26 | `0x3f8f1b57` |
| 27 | `0x4166c660` |
| 28 | `0x41ed8b56` |
| 29 | `0x44dd4183` |
| 30 | `0x46f27850` |
| 31 | `0x48c74474` |
| 32 | `0x4a80ce4d` |
| 33 | `0x4b79e561` |
| 34 | `0x4d933cb0` |
| 35 | `0x52eb6f34` |
| 36 | `0x539f8131` |
| 37 | `0x54aa62be` |
| 38 | `0x559c7f38` |
| 39 | `0x55d2c2b4` |
| 40 | `0x58a4c853` |
| 41 | `0x593d7116` |
| 42 | `0x59595ae4` |
| 43 | `0x5a422dd7` |
| 44 | `0x5b7a79e4` |
| 45 | `0x5e763118` |
| 46 | `0x5e98869c` |
| 47 | `0x601d27c0` |
| 48 | `0x60b335d5` |
| 49 | `0x62850abd` |
| 50 | `0x6290d1bc` |
| 51 | `0x657ebfd1` |
| 52 | `0x691b8672` |
| 53 | `0x6d387e11` |
| 54 | `0x7118f4a5` |
| 55 | `0x7467d053` |
| 56 | `0x752a6268` |
| 57 | `0x75b418f5` |
| 58 | `0x788cb89d` |
| 59 | `0x78dd4c11` |
| 60 | `0x79bbbacb` |
| 61 | `0x7c7d34c6` |
| 62 | `0x7d8b886b` |
| 63 | `0x7e56e367` |
| 64 | `0x7f0ba314` |
| 65 | `0x85d18b51` |
| 66 | `0x88330501` |
| 67 | `0x8e053b2a` |
| 68 | `0x8ed57340` |
| 69 | `0x9040ae2e` |
| 70 | `0x9091783d` |
| 71 | `0x92ec799f` |
| 72 | `0x944b917c` |
| 73 | `0x958ea035` |
| 74 | `0x96ceebce` |
| 75 | `0x976ea50d` |
| 76 | `0x9c63a76d` |
| 77 | `0x9d4d1a7f` |
| 78 | `0xa17a84c9` |
| 79 | `0xa1d16713` |
| 80 | `0xa5aef8d8` |
| 81 | `0xa91d7c20` |
| 82 | `0xab20f637` |
| 83 | `0xadfa3106` |
| 84 | `0xaec7c278` |
| 85 | `0xb0196546` |
| 86 | `0xb0b9812d` |
| 87 | `0xb31668b1` |
| 88 | `0xb3b0bab3` |
| 89 | `0xb5435cae` |
| 90 | `0xb60120ef` |
| 91 | `0xb626d016` |
| 92 | `0xb7a66c81` |
| 93 | `0xb85fd62e` |
| 94 | `0xba78a15f` |
| 95 | `0xbd923a5b` |
| 96 | `0xbe559d13` |
| 97 | `0xbe61ac82` |
| 98 | `0xbf96c584` |
| 99 | `0xc4faeec7` |
| 100 | `0xc66fc8a4` |
| 101 | `0xc670813c` |
| 102 | `0xc6db2963` |
| 103 | `0xcb262fb4` |
| 104 | `0xccac12a8` |
| 105 | `0xcf5fc9c5` |
| 106 | `0xd093870d` |
| 107 | `0xd14b81ab` |
| 108 | `0xd192446b` |
| 109 | `0xd1f3fab5` |
| 110 | `0xd1f68892` |
| 111 | `0xd4124e89` |
| 112 | `0xd4f5105d` |
| 113 | `0xd5cf9d99` |
| 114 | `0xd6b6df87` |
| 115 | `0xd935cb32` |
| 116 | `0xd9864cce` |
| 117 | `0xdc573b3e` |
| 118 | `0xdcc2b4ef` |
| 119 | `0xdf13d6ac` |
| 120 | `0xe16e9528` |
| 121 | `0xe2244e3d` |
| 122 | `0xe24ba0d2` |
| 123 | `0xe98e410c` |
| 124 | `0xebc5ec72` |
| 125 | `0xee50908e` |
| 126 | `0xef6c7c1e` |
| 127 | `0xf97f47ca` |
| 128 | `0xf9f87031` |
| 129 | `0xfa0ede68` |
| 130 | `0xfa94d6c5` |
