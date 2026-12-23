# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Astra XO by JazzBuzz, GPL-3.0
"""2.2.0 (Trial) MATCH BODY TO FACE, the data (engine/look_skin.py): which of the game's body skins has the colour of a face.

The people of the streets bring only a face and hair; the character's own body stays under it. SKINS: the body skins of the game's story people
(upper body, lower body, their middle colour as measured on the textures); all of them have drawing records. FACE: the head's kit of each person
without a body skin of its own -> its line in SKINS: the one the game's own list has for this person where that has the colour of the face (many list
lines have not: a model has several people, and the list mixes the first face with the first skin), else the closest of the same colour group (dark,
tan, light, pale). Measured on the pictures of the faces, all in the same light, and looked at one by one (2026-12-23). Checked on 281 people whose
body skin is known: dark and light were mixed up for two only (Dook, Moses Watkins: brown faces; they bring their own skin anyway).
"""

SKINS = {
    'lucia': [
        ('0001dc74', 'd1f69b2d', '#a37f68'),
        ('098bb855', 'cd13a1a6', '#b0887b'),
        ('0e906361', '322b75c7', '#b99d95'),
        ('2e983408', '26ed03a6', '#b0887b'),
        ('45270712', '02506232', '#4b342c'),
        ('47756642', '31a2cfa7', '#95745f'),
        ('48f70771', 'e85b5efb', '#95745f'),
        ('499da9b2', '09a9d095', '#95745f'),
        ('4a597a36', 'ab917c53', '#95745f'),
        ('58c1192a', '6c6b7602', '#b0887b'),
        ('5c9871da', '19cc4248', '#5f4238'),
        ('6229fa4a', 'e1b598c9', '#95745f'),
        ('6a54ab80', '6e4a125f', '#b0887b'),
        ('806b7d17', '2d338191', '#b0887b'),
        ('9bade3ef', '3634aca6', '#5f4238'),
        ('a6577e3d', '085575a3', '#b0887b'),
        ('bc717a02', 'a1137023', '#b0887b'),
        ('c689737e', 'f31d3444', '#b0887b'),
        ('c842ddd5', 'b50cef8a', '#5f4238'),
        ('cb047daf', 'd8d24eca', '#b0887b'),
        ('d1478b4f', '88eb74e6', '#95745f'),
        ('d16402d4', '19c25032', '#5f4238'),
        ('d74a821c', '117e020c', '#b0887b'),
        ('dedbc979', 'ff8e3bfa', '#b0887b'),
        ('f177fc87', '0182b7aa', '#95745f'),
        ('f552f633', '54b23226', '#5f4238'),
    ],
    'jason': [
        ('021208c8', '74b2ebcc', '#95745f'),
        ('07f31306', '70117f90', '#5f4238'),
        ('11dbdfbf', 'b812545a', '#b0887b'),
        ('18cf22e3', '316cc30d', '#5f4238'),
        ('2bf65238', '2199dbd1', '#b0887b'),
        ('3cc9d6e0', 'c1ad5152', '#b0887b'),
        ('3cd54088', '0eafad52', '#95745f'),
        ('41d08dc6', '6834c5ba', '#4b342c'),
        ('460f9188', 'a0816e1c', '#a37f68'),
        ('47cafaad', 'd865f7f2', '#b0887b'),
        ('480e73df', '96956faa', '#95745f'),
        ('4845169d', '692aa56e', '#95745f'),
        ('4aa86d70', '952f57c7', '#b0887b'),
        ('4dacb222', '152847e3', '#b0887b'),
        ('504d0d6a', '2c4eaa09', '#a37f68'),
        ('57dfac1f', 'eba01e6e', '#b0887b'),
        ('6219b6a2', 'd2d31d4a', '#95745f'),
        ('6bfccada', 'c148fef2', '#95745f'),
        ('733367a8', '53a75c53', '#b0887b'),
        ('75555c96', '3ad598a9', '#5f4238'),
        ('77cb8151', 'b471ebf7', '#b0887b'),
        ('7ffd5c92', '115c9349', '#b0887b'),
        ('8669b4b1', 'b54c5b99', '#5f4238'),
        ('8c352341', '6326fdcb', '#b0887b'),
        ('9290502f', '1e035c9a', '#a37f68'),
        ('9d4b2c81', '6a18f72f', '#5f4238'),
        ('a4b8479a', '0d0ffbae', '#5f4238'),
        ('aa4c0a3f', '983ef93c', '#a37f68'),
        ('ab5052f7', '4f23e598', '#b0887b'),
        ('ba0bfa29', '3737c189', '#95745f'),
        ('bd301170', '566682c8', '#95745f'),
        ('bfdc9a15', '200d85a5', '#a37f68'),
        ('c3a643c5', 'cad079d6', '#b0887b'),
        ('cc6385ee', '8ab7c48b', '#5f4238'),
        ('cecb7e21', '05761ffc', '#95745f'),
        ('d908929b', '32b4fa79', '#b0887b'),
        ('e4bfafef', '7e445d8c', '#b0887b'),
        ('ec2efb45', '1b56a917', '#5f4238'),
        ('f46061ae', '70145642', '#a37f68'),
        ('fd44db9a', '49bec1e7', '#95745f'),
    ],
}
FACE = {
    'lucia': {k: n for n, ks in {
        0: '10c7e834 136d1a12 151cc8fc 2698b81f 2da39bd5 347fd192 41d7d86f 4daba401 5d92b73d 5f1d3f8c 65aeb722 65d57302 7aec391b 856ed55d'
           ' 8754fe36 8af697f2 902d0a71 a6e7f5d2 bf19db5d c236ee84 d770f01b dde103bd e143a799 e2c12b10 e7f624a9 e9ba94ae ef92a720 f587c838'
           ' f803ec21',
        1: '0514874b 1765f06e 1b75a40d 1dda6967 2362733d 267a1885 2ec010a1 336d63fc 4277bc62 463fffb7 6081f424 61631635 687e5982 69621c19'
           ' 826b65ab 89a1ba6c 960fd348 9e48ea4e a392aad2 b053692b b6b98cd8 bcddda97 be62b43a c1edd2fd c3917a7f cb46ee43 d464b8b6 dbc5cc83'
           ' e2a1788f e62a7719 f5a1bd79 fe1f476b',
        2: '1993942f 2989e05f 703d200f 92c016a7 9c9c9103 aaff1592 ac828d90 b438e6a9',
        3: '5c8be7c3',
        4: 'e903c0c3',
        7: '0bdda727 169a4e70 553d138a 63064ebb 68c68cc1 6f5b6765 8267511a 8cd17aee a06a8ec7 d05111b0 ed88e048 efa0e0f0 f687cb59',
        8: '158be655 709700b0 7c46c421 856d30e8',
        9: '3fe9726c 4128174e 47de9ab2 71dd78b8 8e54237e 9fe03a21 bbc81b07 ce11bf9a d58ea2e7 e2313dea e4c1414c',
        10: '0135cc72 031eb597 0715a790 086990ac 1339cd54 139498a1 17efd4ab 1ffa3e28 23f46ec9 285a0939 2974db7b 52314b39 5af9d36f 5daecf25'
            ' 738fdea5 7441eeaf 77fa9034 7a02f279 7c591004 886d24a1 a191c196 b06268c6 b4cd33a2 b4e4ace9 c03b1383 c7cfe1f6 c8ebb6ac d43c6a98'
            ' d4f15941 db8fb1d0 e99e955c eeecf0e6 f2cbe3cc f32ffdb0 f7031fd4 f7356e44',
        12: '8467481c',
        13: '053afdb1 0fb5d21c 19baa750 2245d5d5 322b1e38 4ee96461 5df8eca0 68bbda96 74e32a30 7993bb62 88bafa22 8b5334fa aec9b72f b1a293e6'
            ' bc37fa74 c2bceba3 c987441f da8c5efe dc66a180 e4a7921e e6e69dd5 f39c3003',
        15: '74d0a3b5 7cc7f8e8 8be1d1d7',
        16: '0014ef91 0040dc7e 02f36fea 03130b6d 058156f6 0729c39e 07458858 0e223aee 12040710 131e5330 14bd36bb 188790af 18b56782 1dba9c43'
            ' 1ffba2ff 21b64fa4 2a7e5836 2b7c8fdd 2c1038ee 2c961c9b 2df1159d 3541efca 360bdb7e 373b31e5 37643418 3a4f77d8 488f8515 490f31e7'
            ' 4bb8a95d 5047add3 50624111 522d69aa 55680506 560179dc 5721332d 57cba898 58a8c527 5ac3d550 5c00a81c 5e2c6b2e 6825bad4 6a37d124'
            ' 70b88974 73799fd6 855814f8 85b3e49b 89f6d74e 8fa1dc19 92048e95 96028ba3 9a89983f 9bd0715a 9d3c4ec4 a18e56dc a20d3396 a8bab4a1'
            ' aa062d4b ae7a0c1d aea218d4 aff1f3a3 b3d2ec8f b6767ed1 b91f23b0 bcdba8e0 bf800b35 c1bad1ba c665c938 c7e2885b c89f30c5 ca544199'
            ' cf3a9843 d32c7434 d33f74d7 d4aac8c9 d62d6086 d722534d db4f1b9f dbf27b54 dfaab8bf e061fc53 e2af2ea5 e6616c36 e8f25495 e94af79e'
            ' ea224457 ec088982 ec9f4959 ee6c5589 f12bcb9e f79dd95b fc363f6b ffe14b5e',
        17: 'e3a00c82',
        18: '7a4a7273',
        19: '3ddc201d',
        20: '07791124 2aee4032 2f77c447 44d9b463 481aeff8 569d65bf 60540df6 6099ebe3 738ab7cf 7786834c 96989c0e db2802ba dfff4e92 e175ad46'
            ' e4a6c7a1 e91af592',
        21: '0301f1fe 1ee50ae4 2bb5a5eb 312faf79 31cdbf4c 40a7e2b6 494a9ea8 4d37c875 5258c32f 544509f0 649167a0 69bb70f2 733de95d 73b151ed'
            ' 79c0d609 7ff0db99 846ab342 84fa0c1d 85a1a2e7 85f3bcc8 94020a8b a585d472 b0e5c5a3 b7a2bdf1 b97339e4 b9faeb7a bc31a4cf c9d5995a'
            ' d582958a d5af01b9 d642d6f5 d9bf0229 dc0c3dc7 e663f933 f1d12a9f f39c5333',
        24: '00b2db16 00e93e8f 026591ce 05959d9e 05dd88f6 06009fe8 090549bb 0e287aa7 11f4bc2f 139cca0e 1a43f3ec 1c9d4d0d 2025cd4e 22df7b0e'
            ' 281da2e5 2bd5970f 2c07da3b 346ab2c2 35dc7e2b 3caa8c3c 3d33462f 3d36d998 46ce4f3e 4784ced4 4dfdafe1 5336dff1 57b8e725 588970dd'
            ' 5a6e0bef 5c44f20d 5ddba06f 5e0d37c9 66a269f8 6d73dc39 7ca2d907 84cdb055 87d5de92 8928ad5b 8cdbb66a 8d42a218 8d5d9444 8db2ec1f'
            ' 9705f9d7 9ab7ebb0 9b06dcc7 a4007e16 a4bf0a75 a998c788 adbccc84 bc1b0abb bc932e98 bdf4535f bfcb04cd c151e0fb c30eabcc c6ac0410'
            ' c8f31643 ce9a290e cf6fc574 cfb46592 d025f7c2 d0eaefc7 d28a739f d3bf0bf6 d563a17f d6e8512d d772c9ee dd802001 de78ce50 de8f3e1f'
            ' dfc0670f e266a4a7 e2d2cf62 e7130376 e92336be edd4ee2e efc784dd f088b3bc f16e2f46 f77e0335',
        25: '04f0a15f 16b42166 1a344941 1beb3e7e 1fe98852 27e3649f 2cb56a00 3ab82095 3b74b243 41120aa3 48fd28c2 7a0173d0 8c9e990a 924fed11'
            ' b1d7fb2f ba65372c cd4d154b ce8f1119 d119e705 f41d6ecf',
    }.items() for k in ks.split()},
    'jason': {k: n for n, ks in {
        1: '0e94f9b3 1da73a72 3f9254d3 47d29386 48924fce 4c75985f 6b56ffaa 7962f239 a422eb1d a532970e ed4a3044 ee7a1e9f f91f9b3d',
        2: '17222d33 3a9b4d28 3e10a16b 500177f4 63471f92 9585841a',
        3: '09f214a3 0bb0ff21 1709c930 1b4cda3d 1f0302e8 2988d8ba 2b0f79c2 34dd581e 3b9fd3d4 3faa1978 4849a0e0 48642dba 5db7d92c 5f9ccf86'
           ' 63fbb65a 6893b1b5 6cc6767e 700b7dd3 71653e14 734d41e4 763a0b0c 8032db6b 841c1b4e 86d8174c 87c7953a 8bbf21b1 96991c3b 9f7a2a40'
           ' a3bdcba6 a5714b9f ab3394bf c6e6cc29 c83bab95 cc765c28 d0b8222c e9963dd9 eddbb642 f93dfcb1',
        4: '04a771d7 0b8f8aba 54a3024b c078e97b ed5d8303',
        6: '071fde68 07eb9f7b 0abe5b03 0d87eb1b 1fc98f9e 2d5c1457 3abb7393 49151046 725e8230 7e049241 877dac6e 8c452a3d a23d9676 ac2fd893'
           ' baef441e c73c3fb7 d3433627 dcb1fab8 f7cd3555 fefa7ce8',
        7: '083836e0 1a489c59 2fcec765 36dd586a 5c84f362 7ac2e6bd 8c890a49 9f2aa07d dc1f4f5d dd926181 ea88ec30',
        10: '4c998804',
        12: '039b6cdf 04b52f52 0bd60caa 29e858b2 2ee652ca 32bb4e05 33968ce0 47cfa264 4dc6355f 4f37a3d4 4ff20872 52914b09 67828f7e 6bc6254d'
            ' 75352ae3 802706a4 907717d6 9c859cfd afd6c90c b84aa372 c95bf6a9 ccc2faf0 d04f4e29 d28aab6a e04aafd6 eaa6cc34 eefce2dc ef5a47be'
            ' fccf900a',
        14: '014d4878 10c5555f 150485b6 227778c3 23c53c2c 27e6c38b 3357ad1d 35ef4b7f 360b85be 3782daeb 3db62931 3f147080 40070ff4 41c99236'
            ' 442c6072 4724dab7 487b7097 494534fe 49e8e6be 57e3bfa9 6e1ec822 8bfef559 93b80142 943d4be5 9e0eb67d a310f0d9 a476309b a8733d8d'
            ' ae329d83 b2da2c24 b4072ded b41a1f5e c1c4bab3 c38734ab d2e3b681 d8e6b2a9 ded6da4f e36eedd2 e74748ed ec07a957 ed00504b f056f6e4'
            ' f67c8f76 f6978030',
        15: '14a0ba66 15aaeb59 1b41eb52 1de68fad 25658d3b 28841f80 2c3c7dfd 2fa0b321 358217b7 5966f53d ab8c5674 ad9049b9 c6bf6c23 d5540964'
            ' df8ba394 f5821089',
        16: '0be75770 0e70ece6 1084cf7c 50450bc6 570678ea 576c959d 66935eda 71b44b27 7a60201a 7c22513b 87408db8 8bb9e124 90cd6706 9378c1b5'
            ' 9d1173c0 a6b558a3 b26c5af4 c4e6cf38 d1e7fcc5 d835674a de8c86c0 df641782 f61a2bd6',
        17: '1e44e1b6 4a8fa3c8 4e011d0a c2063552 ddc36354 df099553 f3120f5a',
        18: '04bbad33 071c0a34 0997c962 0ae014a6 120798b1 16b51d3f 185a9542 18dfadbb 1b0fc75e 1b2150b1 2031ab22 25111a5a 29c706dc 2ae0a04a'
            ' 2b1c9185 2feab1f8 314d2bb7 33f79da7 3442b38c 3509c862 35d41936 36e55ab3 38b2cc04 39b44324 3b4e7c4a 41c357a5 422e53d5 42d4ab08'
            ' 439b97e5 43bf9827 4615541a 4a1bff33 4b411b34 4bc4fc16 4d14de67 4d6d86f7 4fe66f88 52aef4d6 53557ac9 5528101b 55dcaa9e 5671260b'
            ' 584b7886 5a9820b2 5e157a07 6058e280 62532e73 6493c5d0 6696c709 6b73e0c1 6cc1d023 71bdcd48 71dcaedb 73ceaa26 74af472b 7817e0c3'
            ' 7a91a505 7b236262 7dc19250 7e61f96c 828bc7a0 839dcc71 86bc17ad 8c5ac897 8edab975 91a6fc50 91cc4c57 94acaf09 967e8d0a 977af418'
            ' 9a143151 9e269458 9f5ad98b 9f9b38f9 a53da83f a6847ac6 acd439b5 aedc577b b1b9cef4 b1cdbba6 b69c587d b7514ceb b86d7b0f bbee7757'
            ' bf5ebac0 bf91c72a d15eeac4 d22d7414 d583451a d767a7f2 d9282c1f da36d235 e0b9b3fa e615f50e e61c5c51 f03452ef f04f7a46 f1c1e253'
            ' f2b9b1c4 f3ca3e06 fcc1bdc2',
        19: '9d62bd95 b6edf0a3 e8012125',
        20: '940d2c94',
        21: '0798aec7 0e779a08 1ed537c7 20f3f503 2ba0d962 303c9d94 34e2fd92 4159ea9d 418b7af6 4631e2c1 5a9a6b56 60ac7e73 640dca5b 65196a18'
            ' 657e8e8e 65f9d9fa 6866ee5b 70f33458 88312ffe 95edbed2 9a40d466 9ede70da a1b7019e a331e341 a91a111d af451e9a b089ee66 be7bbd07'
            ' ccb09dd4 cd0b4e2d d2a68d38 d8bc2837 d8c087d4 e9446582 e9fb0c69 ea610af1 f666f140 feb6742b',
        22: '023d5574 11c10df4 546342ea 6d7e02db 6ed803a4 754f90f1 912c0480 b6f9328d c3012669 c57401ae d3a5eaa7 d6aea423 f152bf3b',
        23: '023fc942 170f2941 4f547cf3 e1a9d5e2 fac60816',
        28: '55d3910e 6c0cbd80',
        29: '02eb96fc 0c72bc15 14b11625 22b34b1f 24adb61e 414053b2 6ae0611b 8071869a 8d6abdae bdac003c d19c3c10 dad3d8d0 df5f5796 f21d8b68'
            ' ff6ba604 ffd5aae4',
        30: '03601320 04bd94b2 087b37b4 097845b9 0bf4b2dd 0ce4a04c 13867767 155e8be2 17101181 18e5e03e 1a6c2469 1aff8075 1c538b8c 1cf58b19'
            ' 26825a62 28b5c0fc 293e1aca 2c4e65fa 2d912598 2f192801 352810e2 3738213c 3d2e9b79 40b2fafb 424c2cc2 4c83d41b 5007461f 5138ebcb'
            ' 5183e9e8 536226be 53d0b072 55793ae8 5e8d8cfc 603250ea 63c4b20b 6427a2f5 6490491a 682ee7f0 6b1ffa92 6bb7365f 704c1c80 71d07326'
            ' 7367f755 76f74127 78b422ab 7dfd5aeb 844ad257 8766e96e 88b4317a 88d2e1d4 8d415763 8e7e686f 93fdace0 9a71d5dc 9af6d5ff a31af1d1'
            ' a9562f6d ab4e08be ad0573b3 b61b7638 b62fae31 b6a9e4d2 b71f58bf ba4f4f43 baad277c beb28e78 c475d7f1 c52af118 c6ffd2a8 c8227c97'
            ' ca9d1616 cb1d9284 cd27ed8b d00b99ae d0d34dce d2f970d2 d7eb3204 e018d144 e24ab1b9 e3368d4f eb7d87fb ee1783a3 f5e88365 f93c4b32'
            ' fc4e9eb3 ff55261e',
        33: '00fac923 0760c579 0932036a 0f3fe5ad 159e61f4 2c61c8b7 39df7ed5 3e136c1a 44920d9f 46bd5fa0 47fc6399 4810d1a2 550bfc3d 57067cb1'
            ' 583cebd5 612f5d6b 66109e37 68977bf3 6964714f 6a98c1cb 6ec8620b 6f74f9f6 7177b505 7c72ceda 7d2875d1 7ef34c8e 85a746a9 8750e496'
            ' 8ccac45d 93a045c6 96ea42d9 9fe32c5f a8b6e672 b0b00e5b b1c6df4d b670051a c05dadb6 c84b9bbb cbf5d97a d61ab759 e5c721bb e63be4a9'
            ' eb9b8fa7 f9652b3a fe4b5038',
        34: '7e6891e7',
        36: '0fef9444 20f1c433',
        37: '4d4b772b 8ab0161d 9c422629 a3709beb dec61a16',
        39: '240700ee 3efd90cb 8a15b626',
    }.items() for k in ks.split()},
}
