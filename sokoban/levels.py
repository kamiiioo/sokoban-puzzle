"""Test levels transcribed from Figure 4 of the project brief.

Symbols: R player, O wall, ' ' empty, S target, B box, '.' player on target, '*' box on target.
"""

LEVELS = {
    "Exemple 1": [
        "OOOOOO",
        "OS B O",
        "O OR O",
        "O    O",
        "O    O",
        "OOOOOO",
    ],
    "Exemple 2": [
        "OOOOOOOOO",
        "O       O",
        "O       O",
        "O  OOO  O",
        "O    O. O",
        "O     O O",
        "O  B  O O",
        "O     O O",
        "OOOOOOOOO",
    ],
    "Exemple 3": [
        "OOOOOOOO",
        "O   O  O",
        "O  BR  O",
        "O   OB O",
        "OOOOO SO",
        "    O SO",
        "    OOOO",
    ],
    "Exemple 4": [
        " OOOO",
        " O  O",
        " O  OOO",
        " O *  O",
        "OOBOB O",
        "O SRS O",
        "O    OO",
        "OOO  O",
        "  OOOO",
    ],
    "Exemple 5": [
        "  OOOOOO",
        "OOOSO  O",
        "O    B OO",
        "O B R  SO",
        "OOO O OOO",
        "  OBO O",
        "  O  SO",
        "  OOOOO",
    ],
}

LEVEL_NAMES = list(LEVELS)
