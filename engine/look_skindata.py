# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""MATCH BODY TO FACE (Trial), the data (engine/look_skin.py, engine/allparts.py): which of the game's body skins has the colour of a face. Made by
tools/gen_faceskin.py (its text says how); since 2026-12-24 for EVERY face of the list and every head of our looks (the owner: "Apply to all").

SKINS: body skins (upper body, lower body, their middle colour as measured on the textures): the first lines, one a tone, are what a face gets now, with the
character's own body shape; the others were given by earlier versions. FACE: a head's kit -> its line in SKINS. SAME: heads of the character's own tone: the own
body has their colour already. WAS: the line a face had until version 2.3.1. TONE: every body skin the game has in these tones -> its middle colour."""

SKINS = {
    'lucia': [
        ('0e906361', '322b75c7', '#b99d95'),
        ('806b7d17', '2d338191', '#b0887b'),
        ('4a597a36', 'ab917c53', '#a37f68'),
        ('d16402d4', '19c25032', '#5f4238'),
        ('45270712', '02506232', '#4b342c'),
        # (skins an earlier version put on: known when a save holds them)
        ('0001dc74', 'd1f69b2d', '#a37f68'),
        ('098bb855', 'cd13a1a6', '#b0887b'),
        ('2e983408', '26ed03a6', '#b0887b'),
        ('47756642', '31a2cfa7', '#95745f'),
        ('48f70771', 'e85b5efb', '#95745f'),
        ('499da9b2', '09a9d095', '#95745f'),
        ('58c1192a', '6c6b7602', '#b0887b'),
        ('5c9871da', '19cc4248', '#5f4238'),
        ('6229fa4a', 'e1b598c9', '#95745f'),
        ('6a54ab80', '6e4a125f', '#b0887b'),
        ('9bade3ef', '3634aca6', '#5f4238'),
        ('a6577e3d', '085575a3', '#b0887b'),
        ('bc717a02', 'a1137023', '#b0887b'),
        ('c689737e', 'f31d3444', '#b0887b'),
        ('c842ddd5', 'b50cef8a', '#5f4238'),
        ('cb047daf', 'd8d24eca', '#b0887b'),
        ('d1478b4f', '88eb74e6', '#95745f'),
        ('d74a821c', '117e020c', '#b0887b'),
        ('dedbc979', 'ff8e3bfa', '#b0887b'),
        ('f177fc87', '0182b7aa', '#95745f'),
        ('f552f633', '54b23226', '#5f4238'),
    ],
    'jason': [
        ('e4bfafef', '7e445d8c', '#b0887b'),
        ('4aa86d70', '952f57c7', '#b0887b'),
        ('aa4c0a3f', '983ef93c', '#a37f68'),
        ('8669b4b1', 'b54c5b99', '#5f4238'),
        ('41d08dc6', '6834c5ba', '#4b342c'),
        ('25c1121d', 'fc5e3fda', '#5f4238'),
        # (skins an earlier version put on: known when a save holds them)
        ('021208c8', '74b2ebcc', '#95745f'),
        ('07f31306', '70117f90', '#5f4238'),
        ('11dbdfbf', 'b812545a', '#b0887b'),
        ('18cf22e3', '316cc30d', '#5f4238'),
        ('2bf65238', '2199dbd1', '#b0887b'),
        ('3cc9d6e0', 'c1ad5152', '#b0887b'),
        ('3cd54088', '0eafad52', '#95745f'),
        ('460f9188', 'a0816e1c', '#a37f68'),
        ('47cafaad', 'd865f7f2', '#b0887b'),
        ('480e73df', '96956faa', '#95745f'),
        ('4845169d', '692aa56e', '#95745f'),
        ('4dacb222', '152847e3', '#b0887b'),
        ('504d0d6a', '2c4eaa09', '#a37f68'),
        ('57dfac1f', 'eba01e6e', '#b0887b'),
        ('6219b6a2', 'd2d31d4a', '#95745f'),
        ('6bfccada', 'c148fef2', '#95745f'),
        ('733367a8', '53a75c53', '#b0887b'),
        ('75555c96', '3ad598a9', '#5f4238'),
        ('77cb8151', 'b471ebf7', '#b0887b'),
        ('7ffd5c92', '115c9349', '#b0887b'),
        ('8c352341', '6326fdcb', '#b0887b'),
        ('9290502f', '1e035c9a', '#a37f68'),
        ('9d4b2c81', '6a18f72f', '#5f4238'),
        ('a4b8479a', '0d0ffbae', '#5f4238'),
        ('ab5052f7', '4f23e598', '#b0887b'),
        ('ba0bfa29', '3737c189', '#95745f'),
        ('bd301170', '566682c8', '#95745f'),
        ('bfdc9a15', '200d85a5', '#a37f68'),
        ('c3a643c5', 'cad079d6', '#b0887b'),
        ('cc6385ee', '8ab7c48b', '#5f4238'),
        ('cecb7e21', '05761ffc', '#95745f'),
        ('d908929b', '32b4fa79', '#b0887b'),
        ('ec2efb45', '1b56a917', '#5f4238'),
        ('f46061ae', '70145642', '#a37f68'),
        ('fd44db9a', '49bec1e7', '#95745f'),
    ],
}
FACE = {
    'lucia': {k: n for n, ks in {
        0: (                                             # pale
            '1993942f 45f0f303 469caf38 703d200f aaff1592 e76ee9cc'),
        1: (                                             # light
            '0014ef91 0040dc7e 02aa267f 02c08b61 02f36fea 03130b6d 058156f6 07458858 0af44f0d 0cc2e4be 0cd814ef 0dec8bd4 0e1bbdcb 0e223aee 0e3ce7d0'
            ' 0f348d61 0fb5d21c 12040710 127318e3 12dc12dd 131e5330 136d1a12 14bd36bb 16136c79 188790af 18a3bfce 18b56782 19baa750 1a90b060 1b4cf992'
            ' 1b75a40d 1c2a333b 1dba9c43 1dda6967 1f06a786 1ffba2ff 20142892 20a7fe5f 21b64fa4 2245d5d5 2362733d 23ef869f 2638f118 2698b81f 28fe187b'
            ' 2989e05f 2a7e5836 2b7c8fdd 2c1038ee 2c5f6442 2c961c9b 2d008a87 2df1159d 2f647f66 322b1e38 33116c02 331dafdc 336aa26b 3541efca 3548d0a0'
            ' 360bdb7e 373b31e5 37643418 3806c28f 3a4f77d8 3ddc201d 3fe9726c 4128174e 4277bc62 43392964 4437b02b 463fffb7 4645f51b 46f0c4f9 47de9ab2'
            ' 4809255d 488f8515 490f31e7 4c742e90 4e7106aa 4e74b9e6 4ee96461 4fb95e61 4ff336e8 5047add3 50624111 522d69aa 54d65e8d 560179dc 56f39bd1'
            ' 5721332d 5725767b 57cba898 59b07c7e 5a3a689e 5a82a8fb 5ac3d550 5b22e6e3 5b26bd41 5c00a81c 5c8be7c3 5cebd390 5d190386 5df8eca0 5e2c6b2e'
            ' 61631635 652f0c9b 66303289 6825bad4 687e5982 68bbda96 69621c19 6a37d124 6a7e83a8 6ab4c25a 70b88974 711ce662 71dd78b8 73799fd6 743f802b'
            ' 74d0a3b5 74e32a30 7591e5fa 7610ef46 76a7ad2d 76c36d09 78d11a40 7993bb62 7a07e4d5 7a0c12da 7aec391b 7cc7f8e8 7d1df33c 7dc58124 7e03e132'
            ' 81305fff 826b65ab 8467481c 855814f8 85b3e49b 85d96321 871176a3 885b1364 88bafa22 891f2f51 89a1ba6c 89b0ac16 8a01b7a0 8ad32a86 8af697f2'
            ' 8be1d1d7 8ce27a3f 8d5d9444 8e037457 8e54237e 8f75a21e 8fa1dc19 92048e95 92c016a7 9310635d 96028ba3 960fd348 9628f5ad 96f59415 971fe43e'
            ' 98f91378 9a7df1d8 9a89983f 9bd0715a 9c9c9103 9d3c4ec4 9e48ea4e 9fe03a21 a18e56dc a20d3396 a40cfaee a5da7aa5 a6e7f5d2 a8bab4a1 aa062d4b'
            ' abc637da ac828d90 ae75d3a9 ae7a0c1d aea218d4 aec9b72f af934126 aff1f3a3 b053692b b1a293e6 b2257dc7 b310e2d5 b3d2ec8f b3fe9858 b438e6a9'
            ' b5231bf7 b6767ed1 b91f23b0 bab7d64e bbc81b07 bc37fa74 bcdba8e0 bcddda97 be62b43a bf800b35 c1bad1ba c2bceba3 c3917a7f c665c938 c776328b'
            ' c7e2885b c89d73a8 c89f30c5 ca544199 cb46ee43 cb47d022 cc0ba891 ce11bf9a cf3a9843 cf61ade5 d2e94cf5 d32c7434 d33f74d7 d432d32a'
            ' d464b8b6 d4aac8c9 d58ea2e7 d62d6086 d722534d d945b6ec d97c2226 da41b1ae da8c5efe dbc5cc83 dbe215df dc66a180 dfaab8bf e061fc53 e1a725e3'
            ' e2313dea e2a1788f e2af2ea5 e3a00c82 e4a7921e e4bd82d4 e4c1414c e5d0c50b e62a7719 e6616c36 e6e69dd5 e8f25495 e94af79e ea224457 ec088982'
            ' ec9f4959 ed9f6565 ee6c5589 f12bcb9e f1a983b1 f39c3003 f5a1bd79 f79dd95b fc363f6b fe1f476b ffe14b5e'),
        2: (                                             # medium
            '00b2db16 10c7e834 267a1885 27401b1c 29d1ef34 2c07da3b 2de8c8c5 347fd192 3b694bdd 3d33462f 4086335a 41d7d86f 4bb8a95d 4c3d1418 4c83a7c0'
            ' 4ce31952 4daba401 5d92b73d 65aeb722 65d57302 66e4bb62 6b9d21ba 6e9f54e3 712ab19d 7283cce7 7c46c421 8393b329 856ed55d 8754fe36 902d0a71'
            ' 9069f45a 9705f9d7 a055c134 a4bf0a75 b6b98cd8 b780163a bab4f0f3 bf19db5d c236ee84 cfb46592 d770f01b dde103bd de78ce50 e0a0fc1f e143a799'
            ' e266a4a7 e7f624a9 e9ba94ae ef92a720 f01f2331 f587c838 f803ec21'),
        3: (                                             # dark
            '0067924a 0135cc72 01bac544 0282bf9e 0301f1fe 031eb597 04f0a15f 053afdb1 0715a790 086990ac 0a77b67e 0d92fbb9 0f524100 129cc1a9 1339cd54'
            ' 139498a1 147c7e03 14c7b383 1682f3e3 16b42166 1725bfc6 17efd4ab 19551680 1a344941 1ad77bbf 1beb3e7e 1ee50ae4 1fe98852 1ffa3e28 217308b3'
            ' 23f46ec9 27e3649f 281f7b5a 285a0939 2974db7b 2bb5a5eb 2cb56a00 3022e53e 312faf79 31cdbf4c 372943f0 3ab82095 3b74b243 3cd588fd 40a7e2b6'
            ' 41120aa3 48830ee5 48fd28c2 494a9ea8 4d37c875 4f5d0f81 52314b39 544509f0 569d65bf 572c87dd 5af9d36f 5daecf25 5e77603c 6223edff 69bb70f2'
            ' 733de95d 738fdea5 73b151ed 7441eeaf 77fa9034 78a10cbb 78ad46a8 79c0d609 7a0173d0 7a02f279 7a4a7273 7c591004 7c748983 7df63545 7ff0db99'
            ' 805ff247 83874fc4 8442cae8 846ab342 84b8da77 84fa0c1d 85a1a2e7 85f3bcc8 886d24a1 8c9e990a 8dcdcd67 8e2ed7b6 9147aea1 924fed11 94020a8b'
            ' 94ccc25d 9728d6ec a191c196 a2d3b717 a32775a9 a53f64c2 a585d472 af02f195 af7c567d b06268c6 b0e5c5a3 b1d7fb2f b2641f7f b4cd33a2 b4e4ace9'
            ' b7a2bdf1 b97339e4 b9faeb7a ba65372c bc31a4cf bd85f290 c03b1383 c2209da3 c28615a3 c7cfe1f6 c8ebb6ac c9d5995a ca169ce6 cd4d154b ce8f1119'
            ' d119e705 d1b7e001 d38e32df d43c6a98 d4f15941 d582958a d5af01b9 d642d6f5 d6caf0b5 d9bf0229 db0a70cb db8fb1d0 dc0c3dc7 dce504aa dda4ecbc'
            ' e1e15c91 e4f3bc97 e663f933 e872dd1b e903c0c3 e99e955c e9b2191d eeecf0e6 f1d12a9f f2cbe3cc f32ffdb0 f39c5333 f41d6ecf f65486ab f7031fd4'
            ' f7356e44'),
        4: (                                             # very dark
            'b0b02d9a db6a019a'),
    }.items() for k in ks.split()},
    'jason': {k: n for n, ks in {
        0: (                                             # pale
            '60ac7e73 6e1ec822 98693290'),
        1: (                                             # light
            '001f4c55 0055293e 00b4dfb2 012131a5 01cf8d8c 01e21c96 023fc942 03564794 039b6cdf 03bd67df 03d185cb 03f2f9f0 0475890f 04a771d7 04b52f52'
            ' 04bbad33 071c0a34 0798aec7 08acc3b7 0997c962 09eaf21e 0ae014a6 0b8f8aba 0bd60caa 0c0eb8c4 0d477cfd 0e779a08 120798b1 12bb7412 13c0ccc2'
            ' 150485b6 15811dac 15aaeb59 15ac4adc 160bbfd4 16b51d3f 16d4215e 170f2941 17222d33 17452c9c 175e5488 1765db7d 179a3086 17edc91d 185a9542'
            ' 185e9bfc 18dfadbb 1a649a69 1a9839b0 1b0fc75e 1b2150b1 1b41eb52 1bbe9bc8 1c504bcc 1d3e7381 1d4eb045 1da1d2dc 1de68fad 1e65bc1a 1ea8dd3c'
            ' 1eccb134 1ed537c7 1f255ee2 1ffa54dc 2031ab22 20f1c433 20f3f503 22cc99c9 2355638e 23791d9d 23c53c2c 24b881df 25111a5a 25658d3b 27be7266'
            ' 27dc7ca8 27e6c38b 2872d38b 28841f80 29c706dc 29e858b2 2a2fd372 2a5b24a6 2ae0a04a 2b1c9185 2ba0d962 2bd1e8e2 2c065793 2c3c7dfd 2cdc163f'
            ' 2ee652ca 2fa0b321 2feab1f8 303c9d94 30a41ae7 314d2bb7 31e2d0c7 32bb4e05 32e80598 33968ce0 33beed41 3442b38c 34e2fd92 3509c862 358217b7'
            ' 36e55ab3 3782daeb 381bae28 388f2e62 38b2cc04 38db1dd5 392ac465 3930869f 39b44324 3a9b4d28 3b4e7c4a 3da2ff2d 3e10a16b 3e3dee0b 3f678a7c'
            ' 40afe67d 40f00266 41496acf 4159ea9d 418b7af6 41c357a5 41e57eb5 422e53d5 42981428 42d4ab08 4385a741 439b97e5 43bf9827 442c6072 4615541a'
            ' 461ad456 4631e2c1 464efc3b 478bd616 479e9daf 47bb6406 47cfa264 4824c846 494534fe 4a1bff33 4b411b34 4bc4fc16 4bdaabf3 4be46571 4c78aa5b'
            ' 4d14de67 4d6d86f7 4dc6355f 4e57362a 4f37a3d4 4f547cf3 4fe66f88 4fe8d9de 4ff20872 500177f4 501bd7f9 506ae17d 52914b09 52aef4d6 53557ac9'
            ' 53a47065 54a3024b 5528101b 55d3910e 55dcaa9e 5671260b 584b7886 58665a65 587fd946 590d9065 5923b6be 596467d2 5966f53d 59bbc394 5a4101dc'
            ' 5a9820b2 5a9a6b56 5aaa6df3 5b51d4fe 5b5eadeb 5bb98ba2 5e157a07 6058e280 60eee6fd 6113cbf7 614bd2bf 6179d424 6193fe73 62532e73 62b55301'
            ' 63471f92 640dca5b 642229d0 6493c5d0 65196a18 657e8e8e 65f9d9fa 6662ec94 6696c709 67828f7e 67e3b908 6866ee5b 693adc76 6970168b 6b9c342a'
            ' 6bc6254d 6c05f2ed 6c0cbd80 6cc1d023 6d80e58c 6ebbc831 70f33458 71bdcd48 71dcaedb 73672eca 73c47ddf 73ceaa26 73ddd848 74540347 745b349f'
            ' 74af472b 75352ae3 76d5048e 7777b1b0 7817e0c3 7849a99d 793f225c 79640cb6 7a91a505 7b236262 7b81d4d6 7dc19250 7e61f96c 7e86de08 7faa2fee'
            ' 802706a4 8032db6b 826ad844 828bc7a0 839dcc71 83bcfe34 8450d524 848daae9 84b40627 853b69ce 85bd06e6 85f23d6b 86bc17ad 88312ffe 891ca488'
            ' 8968436a 8bfef559 8c5ac897 8d60d6ce 8edab975 907717d6 91321e08 91a6fc50 91cc4c57 93d2aee3 93e9e5af 940d2c94 943d4be5 94acaf09 94caf7b6'
            ' 9585841a 95edbed2 96462438 967e8d0a 977af418 979b619b 97e78eec 97ef7dc3 9a143151 9a255a54 9a40d466 9a598b53 9a788b87 9b3d442b 9bf90519'
            ' 9c1660eb 9c859cfd 9cee6be8 9e1fa62f 9e269458 9ede70da 9edfc41f 9f5ad98b 9f9b38f9 a1b7019e a30deabf a331e341 a476309b a521c5c8 a53da83f'
            ' a63b0308 a6847ac6 a6b558a3 a737b6f9 a91a111d ab8c5674 acd439b5 ad9049b9 ade5fde8 aedc577b af451e9a affe2bd3 b04f60aa b0683ea2 b089ee66'
            ' b1b9cef4 b1cdbba6 b20e3958 b4e5108c b69c587d b74e4c98 b7514ceb b7535635 b86d7b0f b895c0e2 b8d67360 bb24f2d5 bbee7757 bbff7edd bc5bb0be'
            ' bce7b97e bde96725 be1a5d9f be7bbd07 be8f546a bf5ebac0 bf91c72a c078e97b c156f03c c246b37f c3931492 c39c3ae4 c54d178f c6bf6c23 c73a8270'
            ' c86c74a7 c95bf6a9 c98dae8b ca89d29c cc200a1a ccb09dd4 ccc2faf0 cd0b4e2d cdb41065 cf0bb7ed cfa7d3c1 d0262cd8 d04f4e29 d0b98dbc d15eeac4'
            ' d164ccba d169b137 d181e0bb d22d7414 d28aab6a d2a68d38 d33b92ad d3bb1f53 d4963703 d544a388 d5540964 d583451a d5a3762f d6567005 d767a7f2'
            ' d7a072a4 d7bbd08b d8bc2837 d8c087d4 d9282c1f d93c091b d93cc953 d97ce19e d9dc5a4d da36d235 db9fed5f dbc3b8b0 ded6da4f df8ba394 e04aafd6'
            ' e098cf83 e0b9b3fa e1a9d5e2 e47c1549 e4ff00df e615f50e e61c5c51 e746af92 e811edeb e82d9173 e90b86e6 e910b01c e9446582 e9fb0c69 ea610af1'
            ' eaa6cc34 eb5c8231 eb65fc72 eba6957e ecae4d3d ed5d8303 ee9a2bd0 eefce2dc ef5a47be efa924d9 f03452ef f04f7a46 f0a396e8 f1c1e253 f2b9b1c4'
            ' f2c2d980 f36fa4a0 f3ca3e06 f5821089 f666f140 f67c8f76 f8f178da f9e12969 fa731f2a fabfeae7 fac60816 fb539426 fccf900a fe28ca9f fe633659'
            ' feb6742b ff8046b5'),
        2: (                                             # medium
            '00363b81 014d4878 087b37b4 0c72bc15 0ce4a04c 10c5555f 17101181 1c538b8c 1f77f495 227778c3 23a2cdc8 2f192801 312e98b0 3204765f 3357ad1d'
            ' 33bb8949 35ef4b7f 360b85be 37a6df24 37acc906 3c77776a 40070ff4 41c99236 45a88e17 46c08bfc 4724dab7 487b7097 49e8e6be 4c83d41b 57e3bfa9'
            ' 5eb15a80 60a30580 637457bc 6847268d 69fd3a0a 6bb7365f 6d05fd34 785cc6b8 7c22513b 7dfd5aeb 844ad257 8d6d9e12 906a2399 91653022 9d89f376'
            ' a273656b a8733d8d a9562f6d af97e266 b2da2c24 b4072ded b41a1f5e b5aa2381 bc52d5a3 c1c4bab3 c39b72d7 c4320da2 c6ab977a c96e9fb2 ca9d1616'
            ' caaf1d6d d12d494f d1e7fcc5 d2e3b681 d8e6b2a9 dad3d8d0 dd8d72da dfb9d1f4 e36eedd2 ec07a957 ec2ce913 ed00504b ee1783a3 ef5695bc f6978030'
            ' f74cf496 ff55261e ffd2c3e1'),
        3: (                                             # dark
            '00fac923 023b0260 023d5574 02cbf18c 03db861d 05086be4 0595e3cb 06bfc147 0760c579 083836e0 0932036a 0982da00 09f214a3 0bb0ff21 0e94f9b3'
            ' 0f3fe5ad 11993492 11c10df4 1206522b 13f4991a 159e61f4 15a28867 15a3d4ed 1709c930 18eac247 1b4cda3d 1da73a72 1e8866b7 1f0302e8 1f42d260'
            ' 1fb92c4e 20ba1bfe 22b93d07 22c75f1e 23b05efa 2988d8ba 2991d07a 29bade3f 2b0f79c2 2c61c8b7 2c6ee3a7 3403b3bb 365d92b8 36a40de7 371c3d07'
            ' 39df7ed5 3a0a5640 3ab65c69 3b9fd3d4 3d7a6144 3d90e6d6 3e136c1a 3ef8932a 3faa1978 418e6f0e 443db09c 444c127a 44920d9f 46bd5fa0 4779bf7c'
            ' 47d29386 47fc6399 4810d1a2 4849a0e0 48642dba 48924fce 4bb55423 4c75985f 4d30e9d3 4d4b772b 4f6dece4 507d99b2 54537f10 546342ea 550bfc3d'
            ' 5510c9db 57067cb1 583cebd5 58da3599 5a35aa86 5c198143 5c84f362 5db7d92c 5f9ccf86 612f5d6b 624468db 64c75da6 66109e37 670cb4fe 6893b1b5'
            ' 68977bf3 68ffbc27 6964714f 6a98c1cb 6b56ffaa 6b6445d2 6cc6767e 6d7e02db 6ec8620b 6ed803a4 6f74f9f6 700b7dd3 71653e14 7177b505 734d41e4'
            ' 754f90f1 763a0b0c 7922e14f 7962f239 7a953c7e 7c72ceda 7d2875d1 7ef34c8e 81a00c71 8327ded2 841c1b4e 85a746a9 86d8174c 8750e496'
            ' 87c7953a 898a848b 8ab0161d 8bbf21b1 8ccac45d 8ea403e8 8ff6b14b 90e62fb8 92adf3c5 93a045c6 96991c3b 96c5b946 96e741dc 96ea42d9 9c422629'
            ' 9c52f35f 9d62bd95 9e411273 9f7a2a40 9fe32c5f a3709beb a3ac2e44 a3bdcba6 a422eb1d a532970e a53aa4e7 a5714b9f a8b6e672 ab3394bf ac975a48'
            ' ac98f999 acc56d44 b0b00e5b b1c6df4d b295cef9 b427eaad b670051a b6edf0a3 b6f9328d beb70586 c05dadb6 c3012669 c63877bc c6e6cc29 c6f9fc86'
            ' c83bab95 c84b9bbb cbf5d97a cc765c28 d0b8222c d23f954d d3167a24 d3a5eaa7 d61ab759 dd926181 dec61a16 e0d4ee55 e5c721bb e63be4a9 e7b83b26'
            ' eb9b8fa7 ed4a3044 eddbb642 ee7a1e9f ef4756d2 f152bf3b f29de3ac f3c2a975 f4181c4f f5949495 f91f9b3d f93dfcb1 f9652b3a fe4b5038'),
        4: (                                             # very dark
            '1a489c59 2fcec765 34dd581e 36dd586a 3f9254d3 63fbb65a 7ac2e6bd 8c890a49 912c0480 9f2aa07d c57401ae d6aea423 dc1f4f5d e9963dd9 ea88ec30'
            ' fb7f05c4'),
        5: (                                             # grey brown
            '1199b365'),
    }.items() for k in ks.split()},
}
# what a face got until version 2.3.1 (other than now), for reading a save
WAS = {
    'lucia': {k: n for n, ks in {
        0: (
            '2989e05f 92c016a7 9c9c9103 ac828d90 b438e6a9'),
        1: (
            '053afdb1 8b5334fa c987441f'),
        2: (
            '158be655 709700b0 856d30e8'),
        3: (
            '5258c32f 649167a0'),
        4: (
            'e903c0c3'),
        5: (
            '10c7e834 136d1a12 151cc8fc 2698b81f 2da39bd5 347fd192 41d7d86f 4daba401 5d92b73d 5f1d3f8c 65aeb722 65d57302 7aec391b 856ed55d 8754fe36'
            ' 8af697f2 902d0a71 a6e7f5d2 bf19db5d c236ee84 d770f01b dde103bd e143a799 e2c12b10 e7f624a9 e9ba94ae ef92a720 f587c838 f803ec21'),
        6: (
            '0514874b 1765f06e 1b75a40d 1dda6967 2362733d 267a1885 2ec010a1 336d63fc 4277bc62 463fffb7 6081f424 61631635 687e5982 69621c19 826b65ab'
            ' 89a1ba6c 960fd348 9e48ea4e a392aad2 b053692b b6b98cd8 bcddda97 be62b43a c1edd2fd c3917a7f cb46ee43 d464b8b6 dbc5cc83 e2a1788f e62a7719'
            ' f5a1bd79 fe1f476b'),
        7: (
            '5c8be7c3'),
        10: (
            '0bdda727 169a4e70 553d138a 63064ebb 68c68cc1 6f5b6765 8267511a 8cd17aee a06a8ec7 d05111b0 ed88e048 efa0e0f0 f687cb59'),
        11: (
            '3fe9726c 4128174e 47de9ab2 71dd78b8 8e54237e 9fe03a21 bbc81b07 ce11bf9a d58ea2e7 e2313dea e4c1414c'),
        12: (
            '0135cc72 031eb597 0715a790 086990ac 1339cd54 139498a1 17efd4ab 1ffa3e28 23f46ec9 285a0939 2974db7b 52314b39 5af9d36f 5daecf25 738fdea5'
            ' 7441eeaf 77fa9034 7a02f279 7c591004 886d24a1 a191c196 b06268c6 b4cd33a2 b4e4ace9 c03b1383 c7cfe1f6 c8ebb6ac d43c6a98 d4f15941 db8fb1d0'
            ' e99e955c eeecf0e6 f2cbe3cc f32ffdb0 f7031fd4 f7356e44'),
        14: (
            '8467481c'),
        16: (
            '74d0a3b5 7cc7f8e8 8be1d1d7'),
        17: (
            '0014ef91 0040dc7e 02f36fea 03130b6d 058156f6 0729c39e 07458858 0e223aee 12040710 131e5330 14bd36bb 188790af 18b56782 1dba9c43 1ffba2ff'
            ' 21b64fa4 2a7e5836 2b7c8fdd 2c1038ee 2c961c9b 2df1159d 3541efca 360bdb7e 373b31e5 37643418 3a4f77d8 488f8515 490f31e7 4bb8a95d 5047add3'
            ' 50624111 522d69aa 55680506 560179dc 5721332d 57cba898 58a8c527 5ac3d550 5c00a81c 5e2c6b2e 6825bad4 6a37d124 70b88974 73799fd6 855814f8'
            ' 85b3e49b 89f6d74e 8fa1dc19 92048e95 96028ba3 9a89983f 9bd0715a 9d3c4ec4 a18e56dc a20d3396 a8bab4a1 aa062d4b ae7a0c1d aea218d4 aff1f3a3'
            ' b3d2ec8f b6767ed1 b91f23b0 bcdba8e0 bf800b35 c1bad1ba c665c938 c7e2885b c89f30c5 ca544199 cf3a9843 d32c7434 d33f74d7 d4aac8c9 d62d6086'
            ' d722534d db4f1b9f dbf27b54 dfaab8bf e061fc53 e2af2ea5 e6616c36 e8f25495 e94af79e ea224457 ec088982 ec9f4959 ee6c5589 f12bcb9e f79dd95b'
            ' fc363f6b ffe14b5e'),
        18: (
            'e3a00c82'),
        19: (
            '7a4a7273'),
        20: (
            '3ddc201d'),
        21: (
            '07791124 2aee4032 2f77c447 44d9b463 481aeff8 569d65bf 60540df6 6099ebe3 738ab7cf 7786834c 96989c0e db2802ba dfff4e92 e175ad46 e4a6c7a1'
            ' e91af592'),
        24: (
            '00b2db16 00e93e8f 026591ce 05959d9e 05dd88f6 06009fe8 090549bb 0e287aa7 11f4bc2f 139cca0e 1a43f3ec 1c9d4d0d 2025cd4e 22df7b0e 281da2e5'
            ' 2bd5970f 2c07da3b 346ab2c2 35dc7e2b 3caa8c3c 3d33462f 3d36d998 46ce4f3e 4784ced4 4dfdafe1 5336dff1 57b8e725 588970dd 5a6e0bef 5c44f20d'
            ' 5ddba06f 5e0d37c9 66a269f8 6d73dc39 7ca2d907 84cdb055 87d5de92 8928ad5b 8cdbb66a 8d42a218 8d5d9444 8db2ec1f 9705f9d7 9ab7ebb0 9b06dcc7'
            ' a4007e16 a4bf0a75 a998c788 adbccc84 bc1b0abb bc932e98 bdf4535f bfcb04cd c151e0fb c30eabcc c6ac0410 c8f31643 ce9a290e cf6fc574 cfb46592'
            ' d025f7c2 d0eaefc7 d28a739f d3bf0bf6 d563a17f d6e8512d d772c9ee dd802001 de78ce50 de8f3e1f dfc0670f e266a4a7 e2d2cf62 e7130376 e92336be'
            ' edd4ee2e efc784dd f088b3bc f16e2f46 f77e0335'),
        25: (
            '04f0a15f 16b42166 1a344941 1beb3e7e 1fe98852 27e3649f 2cb56a00 3ab82095 3b74b243 41120aa3 48fd28c2 7a0173d0 8c9e990a 924fed11 b1d7fb2f'
            ' ba65372c cd4d154b ce8f1119 d119e705 f41d6ecf'),
    }.items() for k in ks.split()},
    'jason': {k: n for n, ks in {
        0: (
            '0fef9444 20f1c433'),
        1: (
            'afd6c90c b84aa372'),
        3: (
            '912c0480 c57401ae d6aea423'),
        4: (
            '083836e0 5c84f362 dd926181'),
        7: (
            '0e94f9b3 1da73a72 3f9254d3 47d29386 48924fce 4c75985f 6b56ffaa 7962f239 a422eb1d a532970e ed4a3044 ee7a1e9f f91f9b3d'),
        8: (
            '17222d33 3a9b4d28 3e10a16b 500177f4 63471f92 9585841a'),
        9: (
            '09f214a3 0bb0ff21 1709c930 1b4cda3d 1f0302e8 2988d8ba 2b0f79c2 34dd581e 3b9fd3d4 3faa1978 4849a0e0 48642dba 5db7d92c 5f9ccf86 63fbb65a'
            ' 6893b1b5 6cc6767e 700b7dd3 71653e14 734d41e4 763a0b0c 8032db6b 841c1b4e 86d8174c 87c7953a 8bbf21b1 96991c3b 9f7a2a40 a3bdcba6 a5714b9f'
            ' ab3394bf c6e6cc29 c83bab95 cc765c28 d0b8222c e9963dd9 eddbb642 f93dfcb1'),
        10: (
            '04a771d7 0b8f8aba 54a3024b c078e97b ed5d8303'),
        12: (
            '071fde68 07eb9f7b 0abe5b03 0d87eb1b 1fc98f9e 2d5c1457 3abb7393 49151046 725e8230 7e049241 877dac6e 8c452a3d a23d9676 ac2fd893 baef441e'
            ' c73c3fb7 d3433627 dcb1fab8 f7cd3555 fefa7ce8'),
        15: (
            '4c998804'),
        18: (
            '014d4878 10c5555f 150485b6 227778c3 23c53c2c 27e6c38b 3357ad1d 35ef4b7f 360b85be 3782daeb 3db62931 3f147080 40070ff4 41c99236 442c6072'
            ' 4724dab7 487b7097 494534fe 49e8e6be 57e3bfa9 6e1ec822 8bfef559 93b80142 943d4be5 9e0eb67d a310f0d9 a476309b a8733d8d ae329d83 b2da2c24'
            ' b4072ded b41a1f5e c1c4bab3 c38734ab d2e3b681 d8e6b2a9 ded6da4f e36eedd2 e74748ed ec07a957 ed00504b f056f6e4 f67c8f76 f6978030'),
        19: (
            '14a0ba66 15aaeb59 1b41eb52 1de68fad 25658d3b 28841f80 2c3c7dfd 2fa0b321 358217b7 5966f53d ab8c5674 ad9049b9 c6bf6c23 d5540964 df8ba394'
            ' f5821089'),
        20: (
            '0be75770 0e70ece6 1084cf7c 50450bc6 570678ea 576c959d 66935eda 71b44b27 7a60201a 7c22513b 87408db8 8bb9e124 90cd6706 9378c1b5 9d1173c0'
            ' a6b558a3 b26c5af4 c4e6cf38 d1e7fcc5 d835674a de8c86c0 df641782 f61a2bd6'),
        21: (
            '1e44e1b6 4a8fa3c8 4e011d0a c2063552 ddc36354 df099553 f3120f5a'),
        22: (
            '04bbad33 071c0a34 0997c962 0ae014a6 120798b1 16b51d3f 185a9542 18dfadbb 1b0fc75e 1b2150b1 2031ab22 25111a5a 29c706dc 2ae0a04a 2b1c9185'
            ' 2feab1f8 314d2bb7 33f79da7 3442b38c 3509c862 35d41936 36e55ab3 38b2cc04 39b44324 3b4e7c4a 41c357a5 422e53d5 42d4ab08 439b97e5 43bf9827'
            ' 4615541a 4a1bff33 4b411b34 4bc4fc16 4d14de67 4d6d86f7 4fe66f88 52aef4d6 53557ac9 5528101b 55dcaa9e 5671260b 584b7886 5a9820b2 5e157a07'
            ' 6058e280 62532e73 6493c5d0 6696c709 6b73e0c1 6cc1d023 71bdcd48 71dcaedb 73ceaa26 74af472b 7817e0c3 7a91a505 7b236262 7dc19250 7e61f96c'
            ' 828bc7a0 839dcc71 86bc17ad 8c5ac897 8edab975 91a6fc50 91cc4c57 94acaf09 967e8d0a 977af418 9a143151 9e269458 9f5ad98b 9f9b38f9 a53da83f'
            ' a6847ac6 acd439b5 aedc577b b1b9cef4 b1cdbba6 b69c587d b7514ceb b86d7b0f bbee7757 bf5ebac0 bf91c72a d15eeac4 d22d7414 d583451a d767a7f2'
            ' d9282c1f da36d235 e0b9b3fa e615f50e e61c5c51 f03452ef f04f7a46 f1c1e253 f2b9b1c4 f3ca3e06 fcc1bdc2'),
        23: (
            '9d62bd95 b6edf0a3 e8012125'),
        24: (
            '940d2c94'),
        25: (
            '0798aec7 0e779a08 1ed537c7 20f3f503 2ba0d962 303c9d94 34e2fd92 4159ea9d 418b7af6 4631e2c1 5a9a6b56 60ac7e73 640dca5b 65196a18 657e8e8e'
            ' 65f9d9fa 6866ee5b 70f33458 88312ffe 95edbed2 9a40d466 9ede70da a1b7019e a331e341 a91a111d af451e9a b089ee66 be7bbd07 ccb09dd4 cd0b4e2d'
            ' d2a68d38 d8bc2837 d8c087d4 e9446582 e9fb0c69 ea610af1 f666f140 feb6742b'),
        26: (
            '023fc942 170f2941 4f547cf3 e1a9d5e2 fac60816'),
        30: (
            '55d3910e 6c0cbd80'),
        31: (
            '02eb96fc 0c72bc15 14b11625 22b34b1f 24adb61e 414053b2 6ae0611b 8071869a 8d6abdae bdac003c d19c3c10 dad3d8d0 df5f5796 f21d8b68 ff6ba604'
            ' ffd5aae4'),
        32: (
            '03601320 04bd94b2 087b37b4 097845b9 0bf4b2dd 0ce4a04c 13867767 155e8be2 17101181 18e5e03e 1a6c2469 1aff8075 1c538b8c 1cf58b19 26825a62'
            ' 28b5c0fc 293e1aca 2c4e65fa 2d912598 2f192801 352810e2 3738213c 3d2e9b79 40b2fafb 424c2cc2 4c83d41b 5007461f 5138ebcb 5183e9e8 536226be'
            ' 53d0b072 55793ae8 5e8d8cfc 603250ea 63c4b20b 6427a2f5 6490491a 682ee7f0 6b1ffa92 6bb7365f 704c1c80 71d07326 7367f755 76f74127 78b422ab'
            ' 7dfd5aeb 844ad257 8766e96e 88b4317a 88d2e1d4 8d415763 8e7e686f 93fdace0 9a71d5dc 9af6d5ff a31af1d1 a9562f6d ab4e08be ad0573b3 b61b7638'
            ' b62fae31 b6a9e4d2 b71f58bf ba4f4f43 baad277c beb28e78 c475d7f1 c52af118 c6ffd2a8 c8227c97 ca9d1616 cb1d9284 cd27ed8b d00b99ae d0d34dce'
            ' d2f970d2 d7eb3204 e018d144 e24ab1b9 e3368d4f eb7d87fb ee1783a3 f5e88365 f93c4b32 fc4e9eb3 ff55261e'),
        35: (
            '00fac923 0760c579 0932036a 0f3fe5ad 159e61f4 2c61c8b7 39df7ed5 3e136c1a 44920d9f 46bd5fa0 47fc6399 4810d1a2 550bfc3d 57067cb1 583cebd5'
            ' 612f5d6b 66109e37 68977bf3 6964714f 6a98c1cb 6ec8620b 6f74f9f6 7177b505 7c72ceda 7d2875d1 7ef34c8e 85a746a9 8750e496 8ccac45d 93a045c6'
            ' 96ea42d9 9fe32c5f a8b6e672 b0b00e5b b1c6df4d b670051a c05dadb6 c84b9bbb cbf5d97a d61ab759 e5c721bb e63be4a9 eb9b8fa7 f9652b3a fe4b5038'),
        36: (
            '7e6891e7'),
        38: (
            '4d4b772b 8ab0161d 9c422629 a3709beb dec61a16'),
        40: (
            '240700ee 3efd90cb 8a15b626'),
    }.items() for k in ks.split()},
}
# the faces of the character's own tone (tan): the own body has their colour already
SAME = {
    'lucia': frozenset((
        '00e93e8f 012ae842 026591ce 0514874b 05959d9e 05dd88f6 06009fe8 062216e3 0729c39e 07791124 090549bb 0bdda727 0e04dd8d 0e287aa7 1160e0de'
        ' 11f4bc2f 13716771 139cca0e 1491f373 151cc8fc 158be655 169a4e70 16dd2fec 1765f06e 1a43f3ec 1c9d4d0d 2025cd4e 22df7b0e 22f857c6 26a073be'
        ' 281da2e5 2aee4032 2bd5970f 2da39bd5 2e72e046 2ec010a1 2f77c447 315d77dc 336d63fc 33cd5df9 346ab2c2 3549d6d3 35dc7e2b 389f24f1 3a7adee4'
        ' 3c51ae0d 3caa8c3c 3d36d998 42e3aba3 447dc56f 44d9b463 46ce4f3e 473d5a03 4784ced4 481aeff8 4974f5c8 4d0b5927 4dfdafe1 51cc6fcc 5258c32f'
        ' 5336dff1 54b5a1f7 553d138a 55680506 57b8e725 588970dd 58a8c527 5a6e0bef 5c44f20d 5ddba06f 5e0d37c9 5f1d3f8c 60540df6 6081f424 6099ebe3'
        ' 63064ebb 649167a0 66a269f8 68c68cc1 6c1c7e1f 6d73dc39 6f3ddfb3 6f5b6765 6f5bb2c5 709700b0 738ab7cf 7786834c 7ca2d907 7d8f2819 7fb3d6b3'
        ' 81f3660a 8267511a 84cdb055 856d30e8 87d5de92 8928ad5b 8986172d 89f6d74e 8b47f068 8b5334fa 8c2bb9d7 8cd17aee 8cdbb66a 8d42a218 8db2ec1f'
        ' 930e7689 95e10f6f 96512a26 96989c0e 99ae84fd 9ab7ebb0 9b06dcc7 9b51aafa 9e8e2276 a06a8ec7 a21ba642 a28af543 a392aad2 a4007e16 a998c788'
        ' adbccc84 b80df43e b818a57d bc1b0abb bc932e98 bdf4535f bfcb04cd c151e0fb c1cf447f c1d10580 c1edd2fd c22ef883 c30eabcc c373d572 c6ac0410'
        ' c8f31643 c987441f c9a5c983 ce9a290e cf6fc574 d025f7c2 d04d590d d05111b0 d0eaefc7 d28a739f d3bf0bf6 d511dbfd d563a17f d6e8512d d772c9ee'
        ' d8db12f2 db2802ba db4f1b9f dbf27b54 dd2c4a8d dd802001 de8f3e1f dfc0670f dfff4e92 e175ad46 e24e4dbf e2c12b10 e2d2cf62 e4a6c7a1 e505d906'
        ' e7130376 e722b0a5 e91af592 e92336be eae7a9df ed88e048 edd4ee2e ef27521a efa0e0f0 efc784dd f088b3bc f16e2f46 f305b195 f5b7ba05 f687cb59'
        ' f77e0335').split()),
    'jason': frozenset((
        '02776ac8 029f2310 02eb96fc 03601320 0368da1d 0418b8f3 04bd94b2 071fde68 07eb9f7b 097845b9 0abe5b03 0ac053d7 0be75770 0befee4a 0bf4b2dd'
        ' 0d87eb1b 0e2d989a 0e70ece6 0f03d2a3 0f35529b 0fef9444 1084cf7c 117cf99e 13867767 149ff71c 14a0ba66 14b11625 155e8be2 16346276 18ad227b'
        ' 18e5e03e 1a6c2469 1aff8075 1beb057a 1cf58b19 1e44e1b6 1f7379f5 1fc98f9e 21007871 22b34b1f 240700ee 24adb61e 24b69b4e 24e85ddc 26825a62'
        ' 2698c998 28b5c0fc 293e1aca 2a6f151c 2adfde0e 2b20f54e 2c4e65fa 2d5c1457 2d75ffbd 2d8b359a 2d912598 2f89bfb1 329ca067 33c2847e 33f79da7'
        ' 352810e2 35d41936 3738213c 38bd05c9 39d860bc 3abb7393 3cbf9915 3d2e9b79 3db62931 3efd90cb 3f147080 40b2fafb 40cd21b1 414053b2 418faec6'
        ' 424c2cc2 43a1b1ff 45f3370b 45f3d826 46083fcc 488b2253 49151046 4a8fa3c8 4c998804 4d673a3d 4e011d0a 5007461f 50450bc6 5138ebcb'
        ' 51481f61 5183e9e8 51afebc3 51f410b4 52cdf6cd 536226be 53d0b072 541acd02 55793ae8 570678ea 571b102c 5735a2b2 576c959d 57856f4b 5e8d8cfc'
        ' 603250ea 6169252e 63c4b20b 6427a2f5 6490491a 66935eda 682ee7f0 694b8709 6970ce12 6ae0611b 6b1ffa92 6b73e0c1 6d0d3188 6ee26d93 704c1c80'
        ' 716e39d5 71b44b27 71d07326 725e8230 728fedf0 73630359 7367f755 746f8724 7566844b 76630c60 76685e5e 76f74127 77b511e7 78b422ab 797f2a41'
        ' 798ce1ae 7a60201a 7c1f4f60 7d5f3924 7e049241 7e6891e7 8071869a 83aaf421 84da0e53 87408db8 8766e96e 877dac6e 87d12363 87dc48e7 88989292'
        ' 88b4317a 88d2e1d4 8a15b626 8a3ec020 8bb9e124 8c44959f 8c452a3d 8cb75b7c 8d415763 8d6abdae 8dc931bb 8e7e686f 9019cbd5 9088bfe8 90cd6706'
        ' 91ae8ff7 9378c1b5 93b80142 93e21db2 93f04161 93fdace0 9422fb2b 949445c5 967657a4 96bd5271 9724bfa9 9880eb09 98870b01 99eb6fd5 9a4c31b2'
        ' 9a71d5dc 9ab475f0 9af6d5ff 9c9cc307 9d1173c0 9e0eb67d a18a0304 a23d9676 a310f0d9 a31af1d1 a5788fe7 a9b66488 ab4e08be'
        ' ac2fd893 ace76cbb ad0573b3 ad1cfa84 ae329d83 afd6c90c b24237e7 b26c5af4 b30c3a39 b39565da b547ed5a b619b942 b61b7638 b62fae31 b6a9e4d2'
        ' b6d13df9 b71f58bf b84aa372 ba4f4f43 baad277c baef441e bdac003c beb28e78 bf7ae9bb c0563895 c2063552 c38734ab c475d7f1 c4e6cf38 c52af118'
        ' c6dceb08 c6ffd2a8 c73c3fb7 c80c0178 c8227c97 cb1d9284 cd27ed8b cf817890 cfc08679 d00b99ae d0d34dce d101aedc d19c3c10 d2f970d2 d3433627'
        ' d3528f51 d417d5ed d7eb3204 d835674a dc7e1302 dcb1fab8 dd685254 ddc36354 de8c86c0 de97833d df099553 df5f5796 df641782 dfb0ea5d e018d144'
        ' e027c81d e24ab1b9 e270794d e3368d4f e449430f e45e41dd e54cf99a e74748ed e8012125 e8f3995d eb7d87fb ebf43024 ec7dc248 edfbd8fa efb7c88c'
        ' f00b0543 f056f6e4 f21d8b68 f3120f5a f4c2be5a f5e88365 f61a2bd6 f7cd3555 f93c4b32 fa69cb5e fc4e9eb3 fcc1bdc2 fefa7ce8 ff6ba604 ffd5aae4').split()),
}
# the characters' own body skins (upper body, legs)
OWN = {'lucia': ('492eee75', '07d27af3'), 'jason': ('b9bab173', '25789079')}
# every body skin of the game in these tones: {character: {kit: its middle colour}}
TONE = {
    'lucia': {k: c for c, ks in (
        ('#b99d95', (                                       # pale
            '0e906361 117e020c 322b75c7 4b891809 6408bc24 91733798 d74a821c dee9f8e6')),
        ('#b0887b', (                                       # light
            '085575a3 098bb855 1a0a7f6c 26ed03a6 2c755322 2d338191 2e983408 305e66de 49cb9eee 4a287ab6 4a290db3 54e56996 58c1192a 5a9a53b4 5ca56403'
            ' 60170e12 6483b111 6a54ab80 6c6b7602 6e4a125f 6f03ebe5 6fa197ca 7d34a61d 806b7d17 8b28959c 8bca760a 904b9e7a 99f82f55 9e820110 a1137023'
            ' a6577e3d b52b167e b5fa0e99 b7b40577 bc717a02 c4ff7635 c689737e c692bc3f cb047daf cd13a1a6 d8d24eca dedbc979 e6cf1ba8 f31d3444 f63e681a'
            ' ff8e3bfa')),
        ('#a37f68', (                                       # medium
            '0001dc74 06a2205d 116a380f 1d03c7d6 23fe51e5 2ab6b041 31ac978d 3a8a6095 3f8850ed 4a597a36 4b8b68f3 4fbb8803 5f6a7308 60124542 634a1faf'
            ' 6f7a39cd 72056928 79b6fd59 7cdde247 ab917c53 abeaf1c0 d1287440 d1f69b2d d80b4e87 e4e0dcdb efcb58c4')),
        ('#95745f', (                                       # tan
            '0182b7aa 06bed6f8 09a9d095 0e8b4827 31a2cfa7 358259ae 45d060fd 47756642 48f70771 499da9b2 5b3822d1 6229fa4a 6675a3a8 7ad0ca24 88eb74e6'
            ' 899ea17f 8e2911d8 987ee551 9af18562 cbf26f3a d1478b4f d8b2c602 e1b598c9 e4a47f31 e85b5efb ef1ee0e9 f177fc87')),
        ('#5f4238', (                                       # dark
            '011d3ed8 05f44112 08ca27b9 0c71db69 0ee96377 0f82e799 19c25032 19cc4248 1e7f7f84 2366074b 3634aca6 54b23226 5ad90258 5c9871da 6a1d45a7'
            ' 6f26c44b 8eaa5ca8 9bade3ef 9f67ff4d a62011e6 b22555ba b50cef8a c517bf66 c842ddd5 d16402d4 ef539b45 f552f633')),
        ('#4b342c', (                                       # very dark
            '02506232 073a8c85 30a94419 45270712 4d941afd 8fac31b1 aa9b62e4 ced9d89f')),
    ) for k in ks.split()},
    'jason': {k: c for c, ks in (
        ('#b99d95', (                                       # pale
            '11b6b925 56e7ff6f 5effb36c 6a6c6808 7e445d8c ad345c49 b95973cf cb78f440 d5d8e958 e4bfafef')),
        ('#b0887b', (                                       # light
            '00028212 0f6195a2 115c9349 11dbdfbf 152847e3 1fec0af4 2199dbd1 2a34516f 2b0f4374 2bd18cbe 2bf65238 3799c88d 3cc9d6e0 46022fcb 4aa86d70'
            ' 4dacb222 4f23e598 50d6b36c 53a75c53 57dfac1f 5813e06e 5d8ed1f5 6326fdcb 733367a8 77cb8151 7b97ac83 7ffd5c92 8995b9ae 8c0d8093 8c352341'
            ' 952f57c7 96a43c63 9f5a28cf a64618da a653999b a739def6 ab5052f7 b471ebf7 b812545a be995b8b c1ad5152 c2f66410 c3a643c5 c9161533 cad079d6'
            ' eba01e6e ee1dee1c f040caef f2e21aa4')),
        ('#a37f68', (                                       # medium
            '0bcdb82f 1e035c9a 200d85a5 2c4eaa09 3bf8665e 460f9188 504d0d6a 61705aa2 69131d39 70145642 733ffe41 772bb96a 895e5845 9290502f 983ef93c'
            ' a0816e1c a70f21ed aa4c0a3f bfdc9a15 cd5e45c6 d2163e88 e92d39f4 f46061ae fcd435c5')),
        ('#95745f', (                                       # tan
            '021208c8 05761ffc 0eafad52 2a1422a5 2ef59e4f 32b4fa79 353f4e41 3737c189 3cd54088 480e73df 4845169d 49bec1e7 4d485049 566682c8 6219b6a2'
            ' 692aa56e 6bfccada 74b2ebcc 7d87d261 844acb15 96956faa ba0bfa29 bd301170 beed6fa9 c148fef2 cecb7e21 d2d31d4a d908929b fd44db9a')),
        ('#5f4238', (                                       # dark
            '07f31306 0d0ffbae 18cf22e3 1b56a917 202cb730 29ad4ce4 316cc30d 3ad598a9 3c5b19a3 42a8ebf6 48ef0dcd 6a18f72f 70117f90 75555c96 83cc9a1f'
            ' 8669b4b1 8ab7c48b 8bbc73e1 9c664103 9d4b2c81 a41f5ddc a4b8479a aba81af2 b54c5b99 c9efa29b cc6385ee cf1e9c66 dfd9ce6f e256a63c ec2efb45'
            ' ed4bd41e')),
        ('#4b342c', (                                       # very dark
            '2b6da9b3 30cde5d7 3289b83d 3c04a054 41d08dc6 53590a90 6834c5ba cf7d5c3d d62ae4a6 e38c4ee7 f402fbe2')),
        ('#5f4238', (                                       # grey brown
            '25c1121d bdea9948 eef8bb15 fc5e3fda')),
    ) for k in ks.split()},
}
