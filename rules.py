import re

FIRST_MATCH_ONLY = True

RULES = [
    {
        "id": "Cheap Charms 0.5 - 0.8$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 13,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 0.90,
        "stickers_contains_any": ["Lil' Chomper", "Hang Loose", "Big Brain", "Bomb Tag", "Dr. Brian", "Lil' Squatch", "Lil' Buns"],
    },
    {
        "id": "Charms 0.8 - 0.9$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 12,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 1.00,
        "stickers_contains_any": ["Hot Hands", "Lil' Dumplin", "Disco MAC", "Lil' Sandy", "POP Art"],
    },
    {
        "id": "Charms 1.2 - 1.3$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 11,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 1.5,
        "stickers_contains_any": ["Lil' Bloody", "Lil' Whiskers", "Pocket Pop", "Glamour Shot"],
    },
    {
        "id": "Charms 1.5 - 2.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 10,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 2.30,
        "stickers_contains_any": ["That's Bananas", "Chicken Lil'", "Lil' Goop", "Lil' Moments", "Magmatude"],
    },
    {
        "id": "Charms 2.2$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 9,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 2.50,
        "stickers_contains_any": ["Lil' Teacup"],
    },
    {
        "id": "Charm 3.3$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 8,
        "buy_limit": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 4.00,
        "stickers_contains_any": ["Lil' Prick"],
    },
    {
        "id": "Charms 5.0 - 6.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 7,
        "buy_limit": 5,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 7.00,
        "stickers_contains_any": ["Lil' Chirp", "Eye of Ball", "Hungry Eyes", "Flash Bomb", "Lil' Squirt", "Die-cast AK"],
    },

    {
        "id": "Charms 6.0 - 7.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 6,
        "buy_limit": 5,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 8.00,
        "stickers_contains_any": ["Diner Dog", "Lil' Eco", "Lil' Happy", "Piñatita"],
    },

    {
        "id": "Charms 8.0 - 10.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 5,
        "buy_limit": 3,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 12.00,
        "stickers_contains_any": ["Titeenium AWP", "Lil' Yeti", "Lil' Hero", "Lil' Monster"],
    },

    {
        "id": "Charms 20.0 - 25.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 4,
        "buy_limit": 3,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 30.00,
        "stickers_contains_any": ["Diamond Dog", "Lil' Serpent", "Glitter Bomb", "Baby Karat CT"],
    },
    {
        "id": "Charms 28.0 - 40.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 3,
        "buy_limit": 3,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 45.00,
        "stickers_contains_any": ["Lil' Ferno", "Semi-Precious", "Hot Wurst", "Lil' Eldritch", "Quick Silver", "Baby Karat T"],
    },
    {
        "id": "Charms 52.0 - 65.0$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 2,
        "buy_limit": 3,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 70.00,
        "stickers_contains_any": ["8 Ball IGL", "Hot Howl"],
    },

    {
        "id": "Charms 117$",
        "enabled": True,
        "buy_enabled": True,
        "priority": 1,
        "buy_limit": 1,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 120.00,
        "stickers_contains_any": ["Butane Buddy", "Lil' Boo"],
    },
    {
        "id": "Дигл Поверхностная T1",
        "enabled": True,
        "buy_enabled": False,
        "priority": 14,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 500.0,
        "name_contains_any": ["Desert Eagle | Heat Treated"],
        "paint_seed_in": [490, 148, 69],
    },
    {
        "id": "Дигл Поверхностная T2",
        "enabled": True,
        "buy_enabled": False,
        "priority": 15,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 200.0,
        "name_contains_any": ["Desert Eagle | Heat Treated"],
        "paint_seed_in": [16, 48, 66, 67, 96, 111, 117, 159, 259, 263, 273, 297, 308, 321, 324, 341, 347, 370, 426, 461,
                          482, 517, 530, 567, 587, 674, 695, 723, 764, 772, 781, 790, 792, 843, 880, 885, 904, 948,
                          990, 704],
    },
    {
        "id": "Дигл Поверхностная T3",
        "enabled": True,
        "buy_enabled": False,
        "priority": 16,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 100.0,
        "name_contains_any": ["Desert Eagle | Heat Treated"],
        "paint_seed_in": [109 , 116 , 134 , 158 , 168 , 225 , 288 , 338 , 354 , 356 , 365 , 386 , 406 , 433 , 441 , 483 , 537 , 542 , 592 , 607 , 611 , 651 , 668 , 673 , 696 , 701 , 730 , 743 , 820 , 846 , 856 , 857 , 870 , 876 , 882 , 898 , 900 , 925 , 942 , 946 , 951 , 953 , 970 , 998],
    },
    {
        "id": "Дигл Поверхностная T4",
        "enabled": True,
        "buy_enabled": False,
        "priority": 17,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 100.0,
        "name_contains_any": ["Desert Eagle | Heat Treated"],
        "paint_seed_in": [53, 62, 113, 114, 120, 142, 202, 284, 288, 332, 364, 375, 402, 407, 430, 433, 440, 481, 503, 524, 525, 591, 607, 701, 721, 725, 743, 752, 826, 878],
    },
    {
        "id": "Дигл Поверхностная T5",
        "enabled": True,
        "buy_enabled": False,
        "priority": 18,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 100.0,
        "name_contains_any": ["Desert Eagle | Heat Treated"],
        "paint_seed_in": [77, 95, 112, 154, 280,  316, 331, 344,  379, 510, 533, 562, 643, 649, 650, 652, 669, 812, 863, 865, 871, 890, 908, 976, 999],
    },
    {
        "id": "USP-S Blue Alpine Camo ",
        "enabled": True,
        "buy_enabled": False,
        "priority": 19,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 0.75,
        "name_contains_any": ["USP-S | Alpine Camo"],
        "paint_seed_in": [297, 885, 308, 990, 530, 517, 273, 781, 695, 16, 96, 69, 263, 66, 67, 772, 790, 461, 482, 792, 159, 48, 347, 843, 321, 324, 259, 674, 490, 904, 587, 723, 948, 148, 704],
    },
    {
        "id": "Five-SeveN | Heat Treated T1",
        "enabled": True,
        "buy_enabled": True,
        "priority": 20,
        "buy_limit": 2,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 9.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [904, 148, 704, 948, 567, 990, 273, 308, 341, 723, 790, 517, 530, 482, 792, 259, 885, 321, 263, 159, 48, 461, 111, 297, 426, 67, 843, 347],
    },
    {
        "id": "Five-SeveN | Heat Treated T2",
        "enabled": True,
        "buy_enabled": True,
        "priority": 21,
        "buy_limit": 2,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 7.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [587, 772, 406, 674, 781, 16, 96, 695, 66, 490, 324, 69, 882],
    },
    {
        "id": "Five-SeveN | Heat Treated T3",
        "enabled": True,
        "buy_enabled": True,
        "priority": 22,
        "buy_limit": 2,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 6.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [370, 764, 117, 651, 953, 356, 880, 542],
    },
    {
        "id": "Five-SeveN | Heat Treated T4",
        "enabled": True,
        "buy_enabled": False,
        "priority": 23,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 25.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [441, 856, 483, 820, 386, 332],
    },
    {
        "id": "Five-SeveN | Heat Treated T5",
        "enabled": True,
        "buy_enabled": False,
        "priority": 24,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 25.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [730, 354, 942, 998, 876],
    },
    {
        "id": "Five-SeveN | Heat Treated T6",
        "enabled": True,
        "buy_enabled": False,
        "priority": 25,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 25.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [673, 225, 537, 116, 592, 696, 109, 607, 168, 611, 364, 846, 668, 158],
    },
    {
        "id": "Five-SeveN | Heat Treated T7",
        "enabled": True,
        "buy_enabled": False,
        "priority": 26,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 25.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [365, 951, 288, 900, 433],
    },
    {
        "id": "Промка 2 нуля MP5-SD | Savannah Halftone",
        "enabled": True,
        "buy_enabled": False,
        "priority": 30,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["MP5-SD | Savannah Halftone"],
        "price_max": 1.00,
        "float_max": 0.255,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля MP5-SD | Neon Squeezer",
        "enabled": True,
        "buy_enabled": False,
        "priority": 31,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["MP5-SD | Neon Squeezer"],
        "price_max": 1.00,
        "float_max": 0.007,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля Glock-18 | Death Rattle",
        "enabled": True,
        "buy_enabled": False,
        "priority": 32,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Glock-18 | Death Rattle"],
        "price_max": 1.00,
        "float_max": 0.0842,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля PP-Bizon | Cold Cell",
        "enabled": True,
        "buy_enabled": False,
        "priority": 33,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["PP-Bizon | Cold Cell"],
        "price_max": 1.00,
        "float_max": 0.004,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля Tec-9 | Tiger Stencil",
        "enabled": True,
        "buy_enabled": False,
        "priority": 34,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Tec-9 | Tiger Stencil"],
        "price_max": 1.00,
        "float_max": 0.006,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля MAG-7 | Wildwood",
        "enabled": True,
        "buy_enabled": False,
        "priority": 35,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["MAG-7 | Wildwood"],
        "price_max": 1.00,
        "float_max": 0.007,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля CZ75-Auto | Copper",
        "enabled": True,
        "buy_enabled": False,
        "priority": 35,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["CZ75-Auto | Copper"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 1.00,
        "float_max": 0.01,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля Nova | Rain Station",
        "enabled": True,
        "buy_enabled": False,
        "priority": 36,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Nova | Rain Station"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 1.00,
        "float_max": 0.01,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля P90 | Wash me ",
        "enabled": True,
        "buy_enabled": False,
        "priority": 37,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["P90 | Wash me"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 1.00,
        "float_max": 0.005,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля SG 553 | Basket Halftone",
        "enabled": True,
        "buy_enabled": False,
        "priority": 38,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["SG 553 | Basket Halftone"],
        "price_max": 0.50,
        "float_max": 0.006,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля Tec-9 | Citric Acid",
        "enabled": True,
        "buy_enabled": False,
        "priority": 39,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Tec-9 | Citric Acid"],
        "price_max": 0.50,
        "float_max": 0.006,
        "float_exists": True,
    },
    {
        "id": "Промка 2 нуля FAMAS | Grey Ghost",
        "enabled": True,
        "buy_enabled": False,
        "priority": 39,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["FAMAS | Grey Ghost"],
        "price_max": 0.50,
        "float_max": 0.006,
        "float_exists": True,
    },
    {
        "id": "FN TRAIN 2025 Промка Nova | Rain Station",
        "enabled": True,
        "buy_enabled": True,
        "priority": 40,
        "buy_limit": 10,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Nova | Rain Station"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 0.47,
        "float_max": 0.02449,
        "float_exists": True,
    },
    {
        "id": "FN TRAIN 2025 Промка P250 | Constructivist",
        "enabled": True,
        "buy_enabled": True,
        "priority": 41,
        "buy_limit": 10,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["P250 | Constructivist"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 0.47,
        "float_max": 0.02449,
        "float_exists": True,
    },
    {
        "id": "Два нуля промка TRAIN 2025 CZ75-Auto | Copper Fiber",
        "enabled": True,
        "buy_enabled": True,
        "priority": 42,
        "buy_limit": 5,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["CZ75-Auto | Copper Fiber"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 1.40,
        "float_max": 0.0056,
        "float_exists": True,
    },








    {
        "id": "Case Fever",
        "enabled": False,
        "buy_enabled": False,
        "priority": 400,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Fever Case"],
        "buy_limit": 3,
        "price_max": 0.60,
        "float_exists": False,
    },

    {
        "id": "Test Cheap Charms 0.5 - 0.8$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 401,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 10.0,
        "stickers_contains_any": ["Lil' Chomper", "Hang Loose", "Big Brain", "Bomb Tag", "Dr. Brian", "Lil' Squatch",
                                  "Lil' Buns"],
    },
    {
        "id": "Test Charms 0.8 - 0.9$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 402,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 15.0,
        "stickers_contains_any": ["Hot Hands", "Lil' Dumplin", "Disco MAC", "Lil' Sandy", "POP Art"],
    },
    {
        "id": "Test Charms 1.2 - 1.3$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 403,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 20.00,
        "stickers_contains_any": ["Lil' Bloody", "Lil' Whiskers", "Pocket Pop", "Glamour Shot"],
    },
    {
        "id": "Test Charms 1.5 - 2.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 404,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 20.00,
        "stickers_contains_any": ["That's Bananas", "Chicken Lil'", "Lil' Goop", "Lil' Moments", "Magmatude"],
    },
    {
        "id": "Test Charms 2.2$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 405,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 20.00,
        "stickers_contains_any": ["Lil' Teacup"],
    },
    {
        "id": "Test Charm 3.3$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 406,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 20.00,
        "stickers_contains_any": ["Lil' Prick"],
    },
    {
        "id": "Test Charms 5.0 - 6.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 407,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 30.00,
        "stickers_contains_any": ["Lil' Chirp", "Eye of Ball", "Hungry Eyes", "Flash Bomb", "Lil' Squirt", "Die-cast AK"],
    },
    {
        "id": "Test Charms 6.0 - 7.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 408,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 40.00,
        "stickers_contains_any": ["Diner Dog", "Lil' Eco", "Lil' Happy", "Piñatita"],
    },
    {
        "id": "Test Charms 8.0 - 10.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 409,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 40.00,
        "stickers_contains_any": ["Titeenium AWP", "Lil' Yeti", "Lil' Hero", "Lil' Monster"],
    },
    {
        "id": "Test Charms 20.0 - 25.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 410,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 200.00,
        "stickers_contains_any": ["Diamond Dog", "Lil' Serpent", "Glitter Bomb", "Baby Karat CT"],
    },
    {
        "id": "Test Charms 28.0 - 40.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 411,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 200.00,
        "stickers_contains_any": ["Lil' Ferno", "Semi-Precious", "Hot Wurst", "Lil' Eldritch", "Quick Silver", "Baby Karat T"],
    },
    {
        "id": "Test Charms 52.0 - 65.0$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 412,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 580.00,
        "stickers_contains_any": ["8 Ball IGL", "Hot Howl"],
    },
    {
        "id": "Test Charms 117$",
        "enabled": True,
        "buy_enabled": False,
        "priority": 413,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 1000.00,
        "stickers_contains_any": ["Butane Buddy", "Lil' Boo"],
    },
    {
        "id": "Test Five-SeveN | Heat Treated T1",
        "enabled": True,
        "buy_enabled": False,
        "priority": 414,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 30.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [904, 148, 704, 948, 567, 990, 273, 308, 341, 723, 790, 517, 530, 482, 792, 259, 885, 321, 263, 159, 48, 461, 111, 297, 426, 67, 843, 347],
    },
    {
        "id": "Test Five-SeveN | Heat Treated T2",
        "enabled": True,
        "buy_enabled": False,
        "priority": 415,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 25.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [587, 772, 406, 674, 781, 16, 96, 695, 66, 490, 324, 69, 882],
    },
    {
        "id": "Five-SeveN | Heat Treated T3",
        "enabled": True,
        "buy_enabled": False,
        "priority": 416,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "price_max": 15.0,
        "name_contains_any": ["Five-SeveN | Heat Treated"],
        "paint_seed_in": [370, 764, 117, 651, 953, 356, 880, 542],
    },
    {
        "id": "Test FN TRAIN 2025 Промка Nova | Rain Station",
        "enabled": True,
        "buy_enabled": False,
        "priority": 417,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Nova | Rain Station"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 2.0,
        "float_max": 0.02449,
        "float_exists": True,
    },
    {
        "id": "Test FN TRAIN 2025 Промка P250 | Constructivist",
        "enabled": True,
        "buy_enabled": False,
        "priority": 418,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["P250 | Constructivist"],
        "name_excludes_any": ["Souvenir"],
        "price_max": 2.0,
        "float_max": 0.02449,
        "float_exists": True,
    },
    {
        "id": "Test Die-Cast",
        "enabled": False,
        "buy_enabled": False,
        "priority": 419,
        "buy_limit": 0,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["Die-cast AK"],
        "price_max": 10.0,
    },



    {
        "id": "Четыре нуля 0.0000",
        "enabled": True,
        "buy_enabled": False,
        "priority": 500,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_excludes_any": ["Sticker", "Agent", "Charm", "Patch", "Souvenir", "StatTrak™"],
        "price_max": 1000.00,
        "float_max": 0.0001,
        "float_exists": True,
    },
    {
        "id": "Три нуля 0.000",
        "enabled": True,
        "buy_enabled": False,
        "priority": 501,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_excludes_any": ["Sticker", "Agent", "Charm", "Patch", "Souvenir", "StatTrak™"],
        "price_max": 100.00,
        "float_max": 0.001,
        "float_exists": True,
    },
    {
        "id": "Два нуля 0.00",
        "enabled": True,
        "buy_enabled": False,
        "priority": 502,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_excludes_any": ["Sticker", "Agent", "Charm", "Patch", "Souvenir", "StatTrak™"],
        "price_max": 50.00,
        "float_max": 0.01,
        "float_exists": True,
    },
    {
        "id": "black_lotus_ft",
        "enabled": False,
        "buy_enabled": False,
        "priority": 998,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_equals": "M4A1-S | Black Lotus (Field-Tested)",
        "price_max": 100.00,
        "float_max": 0.40,
        "float_exists": True,
    },
    {
        "id": "Test",
        "enabled": False,
        "buy_enabled": False,
        "priority": 999,
        "events_any": ["obtained_skin_added", "obtained_skin_price_changed"],
        "name_contains_any": ["M4A1-S", "AK-47"],
        "price_max": 15.00,
    },
]


def _as_lower_str_list(value) -> list[str]:
    if isinstance(value, str):
        return [value.lower()]

    if isinstance(value, list):
        result = []
        for x in value:
            if isinstance(x, str):
                result.append(x.lower())
        return result

    return []



def _as_int_set(value) -> set[int]:
    result = set()

    if isinstance(value, list):
        for x in value:
            try:
                result.add(int(x))
            except Exception:
                pass

    return result


def _rule_priority(rule: dict) -> int:
    try:
        return int(rule.get("priority", 1000))
    except Exception:
        return 1000


def is_rule_buy_enabled(rule: dict) -> bool:
    return bool(rule.get("buy_enabled", False))

def get_rule_buy_limit(rule: dict) -> int | None:
    """
    None -> лимит не задан
>0   -> максимум успешных покупок по правилу
    """
    if "buy_limit" not in rule:
        return None
    try:
        return int(rule.get("buy_limit"))
    except Exception:
        return None

def has_real_float(event_obj: dict) -> bool:
    value = event_obj.get("item_float")
    if value is None:
        return False
    try:
        return float(value) > 0.0
    except Exception:
        return False

def get_sorted_rules() -> list[dict]:
    enabled_rules = [rule for rule in RULES if rule.get("enabled", True)]
    return sorted(enabled_rules, key=_rule_priority)


def normalize_event(obj: dict) -> dict:
    name = obj.get("name") or ""
    stickers = obj.get("stickers") or []

    try:
        price = float(obj["price"]) if obj.get("price") is not None else None
    except Exception:
        price = None

    try:
        item_float = float(obj["item_float"]) if obj.get("item_float") is not None else None
    except Exception:
        item_float = None

    try:
        item_paint_seed = int(obj["item_paint_seed"]) if obj.get("item_paint_seed") is not None else None
    except Exception:
        item_paint_seed = None

    sticker_names = []
    if isinstance(stickers, list):
        for s in stickers:
            if isinstance(s, dict):
                sticker_name = s.get("name")
                if isinstance(sticker_name, str):
                    sticker_names.append(sticker_name)
            elif isinstance(s, str):
                sticker_names.append(s)

    return {
        "raw": obj,
        "event": obj.get("event"),
        "id": obj.get("id"),
        "name": name,
        "name_lc": name.lower(),
        "price": price,
        "item_float": item_float,
        "item_paint_seed": item_paint_seed,
        "stickers": stickers,
        "sticker_count": len(stickers) if isinstance(stickers, list) else 0,
        "sticker_names": sticker_names,
        "sticker_names_lc": [x.lower() for x in sticker_names],
    }


def match_rule(event_obj: dict, rule: dict) -> tuple[bool, list[str]]:
    reasons = []

    if not rule.get("enabled", True):
        return False, ["rule_disabled"]

    events_any = rule.get("events_any")
    if events_any:
        allowed_events = _as_lower_str_list(events_any)
        if not isinstance(event_obj["event"], str) or event_obj["event"].lower() not in allowed_events:
            reasons.append("event_not_allowed")

    if "price_between" in rule:
        raw_between = rule["price_between"]
        if not isinstance(raw_between, list) or len(raw_between) != 2:
            reasons.append("bad_price_between")
        else:
            if event_obj["price"] is None:
                reasons.append("price_missing")
            else:
                try:
                    low = float(raw_between[0])
                    high = float(raw_between[1])
                    if event_obj["price"] < low:
                        reasons.append("price_too_low")
                    if event_obj["price"] > high:
                        reasons.append("price_too_high")
                except Exception:
                    reasons.append("bad_price_between")

    if "price_min" in rule:
        if event_obj["price"] is None:
            reasons.append("price_missing")
        elif event_obj["price"] < float(rule["price_min"]):
            reasons.append("price_too_low")

    if "price_max" in rule:
        if event_obj["price"] is None:
            reasons.append("price_missing")
        elif event_obj["price"] > float(rule["price_max"]):
            reasons.append("price_too_high")

    if "name_equals" in rule:
        expected_name = rule["name_equals"]
        if not isinstance(expected_name, str) or event_obj["name"] != expected_name:
            reasons.append("name_not_equal")

    if "name_contains" in rule:
        name_contains = rule["name_contains"]
        if not isinstance(name_contains, str) or name_contains.lower() not in event_obj["name_lc"]:
            reasons.append("name_not_contains")

    if "name_contains_any" in rule:
        wanted = _as_lower_str_list(rule["name_contains_any"])
        found = any(part in event_obj["name_lc"] for part in wanted)
        if not found:
            reasons.append("name_not_contains_any")

    if "name_excludes_any" in rule:
        excluded = _as_lower_str_list(rule["name_excludes_any"])
        if any(part in event_obj["name_lc"] for part in excluded):
            reasons.append("name_excluded")

    if "name_regex" in rule:
        pattern = rule["name_regex"]
        if not isinstance(pattern, str):
            reasons.append("bad_name_regex")
        else:
            try:
                if re.search(pattern, event_obj["name"]) is None:
                    reasons.append("name_regex_not_matched")
            except re.error:
                reasons.append("bad_name_regex")

    if "float_exists" in rule:
        must_exist = bool(rule["float_exists"])
        has_float = has_real_float(event_obj)

        if must_exist and not has_float:
            reasons.append("float_required_but_missing")
        if not must_exist and has_float:
            reasons.append("float_must_be_missing")

    if "float_min" in rule:
        if event_obj["item_float"] is None:
            reasons.append("float_missing")
        elif event_obj["item_float"] < float(rule["float_min"]):
            reasons.append("float_too_low")

    if "float_max" in rule:
        if event_obj["item_float"] is None:
            reasons.append("float_missing")
        elif event_obj["item_float"] > float(rule["float_max"]):
            reasons.append("float_too_high")

    if "paint_seed_in" in rule:
        allowed = _as_int_set(rule["paint_seed_in"])
        if event_obj["item_paint_seed"] is None:
            reasons.append("paint_seed_missing")
        elif event_obj["item_paint_seed"] not in allowed:
            reasons.append("paint_seed_not_allowed")

    if "paint_seed_excludes_any" in rule:
        excluded = _as_int_set(rule["paint_seed_excludes_any"])
        if event_obj["item_paint_seed"] is not None and event_obj["item_paint_seed"] in excluded:
            reasons.append("paint_seed_excluded")

    if "sticker_count_min" in rule:
        try:
            min_count = int(rule["sticker_count_min"])
            if event_obj["sticker_count"] < min_count:
                reasons.append("sticker_count_too_low")
        except Exception:
            reasons.append("bad_sticker_count_min")

    if "sticker_count_max" in rule:
        try:
            max_count = int(rule["sticker_count_max"])
            if event_obj["sticker_count"] > max_count:
                reasons.append("sticker_count_too_high")
        except Exception:
            reasons.append("bad_sticker_count_max")

    if "stickers_contains_any" in rule:
        wanted = _as_lower_str_list(rule["stickers_contains_any"])
        found = any(
            wanted_name in sticker_name
            for wanted_name in wanted
            for sticker_name in event_obj["sticker_names_lc"]
        )
        if not found:
            reasons.append("stickers_not_matched")

    if "stickers_excludes_any" in rule:
        excluded = _as_lower_str_list(rule["stickers_excludes_any"])
        found_excluded = any(
            excluded_name in sticker_name
            for excluded_name in excluded
            for sticker_name in event_obj["sticker_names_lc"]
        )
        if found_excluded:
            reasons.append("stickers_excluded")

    return len(reasons) == 0, reasons


def match_any_rule(obj: dict) -> tuple[bool, list[dict], dict]:
    e = normalize_event(obj)

    if e["event"] == "obtained_skin_deleted":
        return False, [], e

    matched_rules = []

    for rule in get_sorted_rules():
        ok, reasons = match_rule(e, rule)
        if ok:
            matched_rule = {
                "rule_id": rule["id"],
                "priority": _rule_priority(rule),
                "enabled": bool(rule.get("enabled", True)),
                "buy_enabled": is_rule_buy_enabled(rule),
                "buy_limit": get_rule_buy_limit(rule),
                "reasons": [],
            }

            matched_rules.append(matched_rule)

            if FIRST_MATCH_ONLY:
                break

    return len(matched_rules) > 0, matched_rules, e