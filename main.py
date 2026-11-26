"""Typeset the 26 November 2026 edition and write a single RGB PNG."""

import math
import os
import struct
import tempfile
import zlib
from dataclasses import dataclass, replace
from pathlib import Path


MASTHEAD = "THE DAILY WORLD"
DATELINE = ("Vol. I - No. 26", "THURSDAY, NOVEMBER 26, 2026", "World Edition")
FRONT_PAGE = "FRONT PAGE - THE DAY IN FULL"
LEAD = (
    "GLOBAL ECONOMY",
    "TRUMP UNVEILS NEW TARIFFS ON 14 TRADING PARTNERS",
    "Washington accuses partners of flooding markets with excess factory output; "
    "a 40% rate threatens China despite the recent trade deal, and India faces "
    "pressure to clinch a deal.",
)
SECTIONS = (
    (
        "WORLD",
        (
            (
                "RUSSIA HITS KYIV WITH BALLISTIC MISSILES",
                "Overnight strikes wound seven in the capital and hit grain ships near "
                "Odesa, as Ukraine diplomacy faces renewed uncertainty.",
            ),
            (
                "ISRAELI STRIKES KILL NINE IN GAZA",
                "Medics say the dead include a Hamas-appointed deputy education minister; "
                "a separate strike kills a Hamas security official and family.",
            ),
            (
                "KIM JONG UN CALLS FOR WIDER USE OF TACTICAL NUCLEAR WEAPONS",
                "Pyongyang's leader vows to expand the nuclear arsenal and deploy "
                "tactical weapons across multiple domains.",
            ),
        ),
    ),
    (
        "AMERICAS / SOCIETY",
        (
            (
                "NEW YORK POSTPONES 100TH MACY'S THANKSGIVING PARADE",
                "Mayor cites safety first as a major storm bears down; high winds "
                "threaten the parade's giant balloons.",
            ),
            (
                "FEDEX CARGO JET OVERRUNS RUNWAY AT MIAMI",
                "The FAA issues a ground stop at Miami airport on one of the busiest "
                "travel days of the year.",
            ),
            (
                "UK NET MIGRATION FALLS TO 77,000",
                "The lowest annual level in nearly 30 years, new figures show.",
            ),
        ),
    ),
    (
        "TECH / ASIA",
        (
            (
                "US CLEARS SPACEX PLAN FOR ORBITAL DATA CENTERS",
                "Regulators authorize the 'Starmind' constellation; reports put the "
                "plan at up to one million satellites.",
            ),
            (
                "MEMORY CHIP SHORTAGE TRIPLES SOME RAM PRICES",
                "The squeeze hits PC buyers and Black Friday electronics deals.",
            ),
            (
                "HONG KONG MARKS DEADLY FIRE ANNIVERSARY",
                "Flowers and prayers a year on from the tower fire, as officials "
                "warn against politicizing the tragedy.",
            ),
            (
                "SOUTH KOREA MARKET CRASH MOVES ANCHOR TO TEARS",
                "A news anchor fights back tears live on air, urging viewers not "
                "to lose hope.",
            ),
        ),
    ),
)
BRIEF = (
    "IN BRIEF",
    (
        "EU leaders meet in Brussels over budget and Ukraine aid",
        "Bangladesh garment workers win 36% wage hike",
        "India presents 2036 Olympic vision to the IOC",
    ),
)
FOOTER = "All stories as reported on 26 November 2026 - Sources: wire and press reports of the day"

# Line illustrations for the grain ship and the Thanksgiving parade.
CARGO_ART = (
    (1.15, 216, "16,28 189,28 176,39 40,39 26,36 16,28|36,28 36,20 65,20 65,28|"
     "42,20 42,13 61,13 61,20|48,13 48,5 53,5 53,13|"
     "74,28 74,24 100,24 100,28|109,28 109,24 135,24 135,28|144,28 144,24 170,24 170,28|"
     "105,24 105,9 80,17|140,24 140,9 115,17"),
    (0.8, 142, "80,17 80,22|115,17 115,22|44,16.5 58,16.5|39,23.5 60,23.5|"
     "28,32 181,32|52,34 48,38|60,34 56,38|68,34 64,38|76,34 72,38|"
     "84,34 80,38|92,34 88,38|100,34 96,38|108,34 104,38|"
     "2,39 7,37,13,39 18,41,24,39|184,39 190,37,196,39 202,41,208,39|"
     "19,45 25,42,32,45 38,48,45,45 51,42,58,45|"
     "68,45 74,42,81,45 87,48,94,45 100,42,107,45|"
     "117,45 123,42,130,45 136,48,143,45 149,42,156,45|"
     "166,45 172,42,179,45 185,48,192,45"),
)
PARADE_ART = (
    (1.15, 216, "79,33 67,30,68,20 70,8,81,9 94,10,92,22 90,32,79,33 76,36 81,37 79,33|"
     "111,35 94,28,100,14 106,1,120,4 133,7,129,21 125,35,111,35 107,38 113,40 111,35|"
     "143,33 131,26,135,17 140,6,150,10 161,14,158,23 154,34,143,33 139,36 144,38 143,33"),
    (0.85, 151, "76,14 72,16,73,21|109,10 103,13,103,19|142,15 139,17,139,22|"
     "78,37 78,43,71,46|111,40 110,46,104,48|142,38 141,43,135,46|"
     "8,18 16,15,27,17 44,20,58,15|24,24 38,26,50,23|12,31 27,34,41,30 54,26,64,28|"
     "165,13 178,16,193,12|170,21 187,21 201,21,208,17|163,29 179,33,193,27"),
)


# Glyph coordinates use a 10-unit cap height and a baseline at y=10. Spaces
# separate drawing commands, | lifts the pen, and four coordinates give a
# quadratic control point followed by the end point.
SANS_STROKES = {
    "A": (7.6, "0.6,10 3.8,0 7,10|1.7,6.8 5.9,6.8"),
    "B": (7.1, "0.9,10 0.9,0 3.9,0 6.1,0,6.1,2.4 6.1,4.8,3.9,4.8 0.9,4.8|3.9,4.8 6.5,4.8,6.5,7.4 6.5,10,3.9,10 0.9,10"),
    "C": (7.5, "6.8,1.2 5.7,0,3.9,0 0.7,0,0.7,5 0.7,10,3.9,10 5.7,10,6.8,8.8"),
    "D": (7.7, "0.9,10 0.9,0 3.3,0 7,0,7,5 7,10,3.3,10 0.9,10"),
    "E": (6.6, "5.9,0 0.9,0 0.9,10 5.9,10|0.9,4.8 5.3,4.8"),
    "F": (6.4, "5.8,0 0.9,0 0.9,10|0.9,4.8 5.1,4.8"),
    "G": (7.9, "6.9,1.2 5.7,0,3.9,0 0.7,0,0.7,5 0.7,10,3.9,10 5.8,10,7.1,8.8 7.1,5.5 4.5,5.5"),
    "H": (7.7, "0.9,0 0.9,10|6.8,0 6.8,10|0.9,4.8 6.8,4.8"),
    "I": (3.5, "0.7,0 2.8,0|1.75,0 1.75,10|0.7,10 2.8,10"),
    "J": (6.0, "5.1,0 5.1,7.1 5.1,10,2.8,10 1.5,10,0.6,8.8"),
    "K": (7.2, "0.9,0 0.9,10|6.6,0 0.9,5.9|3.2,3.6 6.6,10"),
    "L": (6.3, "0.9,0 0.9,10 5.7,10"),
    "M": (9.0, "0.9,10 0.9,0 4.5,6.4 8.1,0 8.1,10"),
    "N": (7.7, "0.9,10 0.9,0 6.8,10 6.8,0"),
    "O": (8.2, "4.1,0 7.5,0,7.5,5 7.5,10,4.1,10 0.7,10,0.7,5 0.7,0,4.1,0"),
    "P": (7.0, "0.9,10 0.9,0 3.8,0 6.4,0,6.4,2.7 6.4,5.4,3.8,5.4 0.9,5.4"),
    "Q": (8.2, "4.1,0 7.5,0,7.5,5 7.5,10,4.1,10 0.7,10,0.7,5 0.7,0,4.1,0|5.2,7.5 7.7,10.4"),
    "R": (7.3, "0.9,10 0.9,0 3.9,0 6.4,0,6.4,2.6 6.4,5.2,3.9,5.2 0.9,5.2|3.7,5.2 6.7,10"),
    "S": (7.0, "6.3,1.2 5.1,0,3.5,0 0.8,0,0.8,2.6 0.8,4.1,3.5,4.9 6.4,5.7,6.4,7.4 6.4,10,3.5,10 1.6,10,0.7,8.7"),
    "T": (7.2, "0.5,0 6.7,0|3.6,0 3.6,10"),
    "U": (7.7, "0.9,0 0.9,6.3 0.9,10,3.85,10 6.8,10,6.8,6.3 6.8,0"),
    "V": (7.5, "0.6,0 3.75,10 6.9,0"),
    "W": (10.1, "0.6,0 2.6,10 5.05,2.5 7.5,10 9.5,0"),
    "X": (7.4, "0.7,0 6.7,10|6.7,0 0.7,10"),
    "Y": (7.4, "0.6,0 3.7,5.3 6.8,0|3.7,5.3 3.7,10"),
    "Z": (7.0, "0.7,0 6.3,0 0.7,10 6.3,10"),
    "a": (6.0, "5.2,2.7 5.2,10|5.2,4.4 4.5,2.7,3.1,2.7 0.7,2.7,0.7,6.35 0.7,10,3.1,10 4.5,10,5.2,8.3"),
    "b": (6.0, "0.8,0 0.8,10|0.8,4.4 1.5,2.7,2.9,2.7 5.3,2.7,5.3,6.35 5.3,10,2.9,10 1.5,10,0.8,8.3"),
    "c": (5.5, "4.9,3.6 4,2.7,3,2.7 0.7,2.7,0.7,6.35 0.7,10,3,10 4.2,10,4.9,9"),
    "d": (6.0, "5.2,0 5.2,10|5.2,4.4 4.5,2.7,3.1,2.7 0.7,2.7,0.7,6.35 0.7,10,3.1,10 4.5,10,5.2,8.3"),
    "e": (5.8, "0.7,6.1 5.1,6.1 5.1,2.7,3,2.7 0.7,2.7,0.7,6.3 0.7,10,3.1,10 4.2,10,5,9.1"),
    "f": (4.2, "3.8,0.3 3.4,0,2.8,0 1.5,0,1.5,2.2 1.5,10|0.5,3.1 3.6,3.1"),
    "g": (6.0, "5.2,4.4 4.5,2.7,3.1,2.7 0.7,2.7,0.7,6.35 0.7,10,3.1,10 4.5,10,5.2,8.3|5.2,2.7 5.2,10.2 5.2,12.9,2.9,12.9 1.6,12.9,0.9,12.1"),
    "h": (6.0, "0.8,0 0.8,10|0.8,4.6 1.6,2.7,3.2,2.7 5.2,2.7,5.2,5.4 5.2,10"),
    "i": (2.5, "1.25,0.45|1.25,2.85 1.25,10"),
    "j": (2.6, "1.35,0.45|1.35,2.85 1.35,11.3 1.35,12.9,0,12.9"),
    "k": (5.7, "0.8,0 0.8,10|5,2.8 0.8,7.3|2.7,5.4 5.1,10"),
    "l": (2.6, "1.15,0 1.15,8.6 1.15,10,2,10"),
    "m": (8.7, "0.8,2.8 0.8,10|0.8,4.5 1.6,2.7,2.8,2.7 4.35,2.7,4.35,5.2 4.35,10|4.35,4.5 5.1,2.7,6.3,2.7 7.9,2.7,7.9,5.2 7.9,10"),
    "n": (6.0, "0.8,2.8 0.8,10|0.8,4.6 1.6,2.7,3.2,2.7 5.2,2.7,5.2,5.4 5.2,10"),
    "o": (6.0, "3,2.7 5.3,2.7,5.3,6.35 5.3,10,3,10 0.7,10,0.7,6.35 0.7,2.7,3,2.7"),
    "p": (6.0, "0.8,2.8 0.8,12.9|0.8,4.4 1.5,2.7,2.9,2.7 5.3,2.7,5.3,6.35 5.3,10,2.9,10 1.5,10,0.8,8.3"),
    "q": (6.0, "5.2,2.8 5.2,12.9|5.2,4.4 4.5,2.7,3.1,2.7 0.7,2.7,0.7,6.35 0.7,10,3.1,10 4.5,10,5.2,8.3"),
    "r": (4.2, "0.8,2.8 0.8,10|0.8,4.8 1.7,2.45,3.6,2.8"),
    "s": (5.3, "4.6,3.5 3.8,2.7,2.65,2.7 0.8,2.7,0.8,4.5 0.8,5.6,2.65,6.2 4.65,6.8,4.65,8.1 4.65,10,2.65,10 1.3,10,0.65,9.1"),
    "t": (4.1, "1.4,0.8 1.4,7.8 1.4,10,2.8,10 3.2,10,3.6,9.7|0.5,3.1 3.5,3.1"),
    "u": (6.0, "0.8,2.8 0.8,7.2 0.8,10,2.8,10 4.4,10,5.2,8.1|5.2,2.8 5.2,10"),
    "v": (5.7, "0.6,2.8 2.85,10 5.1,2.8"),
    "w": (8.1, "0.6,2.8 2.2,10 4.05,4.5 5.9,10 7.5,2.8"),
    "x": (5.6, "0.65,2.8 4.95,10|4.95,2.8 0.65,10"),
    "y": (5.7, "0.6,2.8 2.85,9.8|5.1,2.8 2.4,11.4 1.9,12.9,0.7,12.9"),
    "z": (5.4, "0.65,2.8 4.75,2.8 0.65,10 4.75,10"),
    "0": (6.7, "3.35,0 6,0,6,5 6,10,3.35,10 0.7,10,0.7,5 0.7,0,3.35,0"),
    "1": (4.8, "0.8,1.9 2.75,0 2.75,10|0.8,10 4.15,10"),
    "2": (6.5, "0.8,1.3 1.9,0,3.2,0 5.7,0,5.7,2.6 5.7,4,3.9,5.7 0.75,8.7 0.75,10 5.85,10"),
    "3": (6.5, "0.8,1.1 1.95,0,3.2,0 5.7,0,5.7,2.5 5.7,4.7,3.1,4.7 2.5,4.7|3.1,4.7 5.85,4.7,5.85,7.4 5.85,10,3.2,10 1.55,10,0.7,8.8"),
    "4": (6.7, "4.8,10 4.8,0 0.65,6.6 6.1,6.6"),
    "5": (6.5, "5.55,0 1.3,0 0.9,4.9 1.7,4,3.25,4 5.8,4,5.8,6.9 5.8,10,3.15,10 1.65,10,0.7,8.9"),
    "6": (6.6, "5.65,0.9 4.7,0,3.55,0 0.75,0,0.75,5.7 0.75,10,3.35,10 5.9,10,5.9,7.05 5.9,4.15,3.45,4.15 1.65,4.15,0.75,6"),
    "7": (6.3, "0.65,0 5.65,0 2.05,10"),
    "8": (6.7, "3.35,0 5.75,0,5.75,2.4 5.75,4.6,3.35,4.8 0.95,4.6,0.95,2.4 0.95,0,3.35,0|3.35,4.8 6,5,6,7.4 6,10,3.35,10 0.7,10,0.7,7.4 0.7,5,3.35,4.8"),
    "9": (6.6, "0.95,9.1 1.9,10,3.05,10 5.85,10,5.85,4.3 5.85,0,3.25,0 0.7,0,0.7,2.95 0.7,5.85,3.15,5.85 4.95,5.85,5.85,4"),
    " ": (3.55, ""),
    ".": (2.5, "1.25,9.8"),
    ",": (2.5, "1.55,9.4 0.95,11.5"),
    "'": (2.4, "1.3,0 1.05,2.15"),
    ":": (2.6, "1.3,3.8|1.3,9.7"),
    ";": (2.6, "1.3,3.8|1.6,9.4 1,11.5"),
    "-": (4.5, "0.75,5.6 3.75,5.6"),
    "!": (2.9, "1.45,0 1.45,6.85|1.45,9.8"),
    "?": (6.0, "0.7,1.2 1.65,0,3.05,0 5.3,0,5.3,2.45 5.3,3.6,4.1,4.55 2.9,5.5,2.9,6.85|2.9,9.8"),
    "(": (3.7, "3,0 0.85,2.2,0.85,6.05 0.85,9.9,3,12.1"),
    ")": (3.7, "0.7,0 2.85,2.2,2.85,6.05 2.85,9.9,0.7,12.1"),
    "/": (5.3, "0.55,10.75 4.75,-0.75"),
    "%": (9.0, "1.85,0 3.05,0,3.05,2.35 3.05,4.7,1.85,4.7 0.65,4.7,0.65,2.35 0.65,0,1.85,0|1.45,10 7.55,0|7.15,5.3 8.35,5.3,8.35,7.65 8.35,10,7.15,10 5.95,10,5.95,7.65 5.95,5.3,7.15,5.3"),
    "$": (6.8, "6.05,1.2 4.95,0,3.4,0 0.8,0,0.8,2.6 0.8,4.1,3.4,4.9 6.1,5.7,6.1,7.4 6.1,10,3.4,10 1.6,10,0.7,8.7|3.4,-1.15 3.4,11.15"),
    "&": (8.1, "7,5.3 6.4,7.6,5.4,8.9 4.5,10,3.25,10 0.7,10,0.7,7.4 0.7,5.9,3.1,4.5 5.35,3.15,5.35,1.85 5.35,0,3.6,0 1.85,0,1.85,1.9 1.85,3.2,3.5,5.3 7.4,10"),
}

# Display capitals use heavy stems, hairlines, and bowls with changing weight.
SERIF_STROKES = {
    "A": (8.9, "4.3,0.15 7.9,9.8", "1,9.8 4.3,0.15|2.3,6.45 6.6,6.45|0.3,9.8 2.45,9.8|6.25,9.8 8.6,9.8"),
    "D": (8.6, "1.55,0.2 1.55,9.8", "0.45,0.2 3.55,0.2|3.55,9.8 0.45,9.8", "3.55,0.2 7.7,0.2,7.7,5 7.7,9.8,3.55,9.8"),
    "E": (7.7, "1.55,0.2 1.55,9.8", "0.4,0.2 6.65,0.2 6.85,2.1|1.55,4.75 5.4,4.75|5.4,3.55 5.4,5.95|0.4,9.8 6.85,9.8 7.25,7.7"),
    "F": (7.3, "1.55,0.2 1.55,9.8", "0.4,0.2 6.5,0.2 6.8,2.05|1.55,4.8 5.2,4.8|5.2,3.6 5.2,6|0.4,9.8 3,9.8"),
    "G": (9.0, "7.65,5.75 7.65,8.95", "7.55,0.2 7.55,2.1|5.4,5.75 8.65,5.75", "7.55,2.1 6.7,0.15,4.4,0.15 0.9,0.15,0.9,5 0.9,9.85,4.5,9.85 6.25,9.85,7.65,8.95"),
    "H": (9.0, "1.55,0.2 1.55,9.8|7.45,0.2 7.45,9.8", "0.45,0.2 2.65,0.2|6.35,0.2 8.55,0.2|1.55,4.65 7.45,4.65|0.45,9.8 2.65,9.8|6.35,9.8 8.55,9.8"),
    "I": (4.1, "2.05,0.2 2.05,9.8", "0.7,0.2 3.4,0.2|0.7,9.8 3.4,9.8"),
    "L": (7.5, "1.55,0.2 1.55,9.8", "0.45,0.2 2.85,0.2|0.45,9.8 6.7,9.8 7.05,7.4"),
    "M": (10.8, "1.45,0.2 5.25,9.7|9.2,0.2 9.2,9.8", "1.45,0.2 1.45,9.8|5.25,9.7 9.2,0.2|0.35,0.2 1.45,0.2|9.2,0.2 10.35,0.2|0.35,9.8 2.55,9.8|8.1,9.8 10.35,9.8"),
    "N": (9.0, "1.4,0.2 7.45,9.8", "1.4,0.2 1.4,9.8|7.45,0.2 7.45,9.8|0.35,0.2 1.4,0.2|6.3,0.2 8.6,0.2|0.35,9.8 2.55,9.8"),
    "O": (9.1, "", "", "4.55,0.15 8.2,0.15,8.2,5 8.2,9.85,4.55,9.85 0.9,9.85,0.9,5 0.9,0.15,4.55,0.15"),
    "P": (7.8, "1.55,0.2 1.55,9.8", "0.45,0.2 4.1,0.2|4.1,5.3 1.55,5.3|0.45,9.8 3,9.8", "4.1,0.2 6.9,0.2,6.9,2.75 6.9,5.3,4.1,5.3"),
    "R": (8.4, "1.55,0.2 1.55,9.8|4.25,5.1 7.1,9.8", "0.45,0.2 4.1,0.2|4.1,5.1 1.55,5.1|0.45,9.8 2.8,9.8|6.85,9.8 8.05,9.8", "4.1,0.2 6.75,0.2,6.75,2.65 6.75,5.1,4.1,5.1"),
    "S": (7.4, "", "6.15,0.2 6.15,2.1|0.9,7.85 0.9,9.75", "6.15,2.1 5.55,0.15,3.7,0.15 1.1,0.15,1.1,2 1.1,3.75,3.7,5 6.3,6.25,6.3,8 6.3,9.85,3.7,9.85 1.65,9.85,0.9,7.85"),
    "T": (8.0, "4,0.2 4,9.8", "0.55,2.25 0.8,0.2 7.2,0.2 7.45,2.25|2.65,9.8 5.35,9.8"),
    "U": (8.8, "1.55,0.2 1.55,6.45", "4.65,9.85 7.35,9.85,7.35,6.45 7.35,0.2|0.45,0.2 2.65,0.2|6.25,0.2 8.45,0.2", "1.55,6.45 1.55,9.85,4.65,9.85"),
    "V": (8.6, "1.05,0.2 4.4,9.85", "4.4,9.85 7.55,0.2|0.35,0.2 2.65,0.2|6.35,0.2 8.25,0.2"),
    "W": (11.6, "1.05,0.2 3.75,9.8|5.35,0.2 8.05,9.8", "3.75,9.8 5.95,2.25|8.05,9.8 10.55,0.2|0.35,0.2 2.55,0.2|4.55,0.2 6.6,0.2|9.4,0.2 11.25,0.2"),
    "Y": (8.4, "1.05,0.2 4.2,5.55 4.2,9.8", "4.2,5.55 7.4,0.2|0.35,0.2 2.55,0.2|6.25,0.2 8.05,0.2|2.85,9.8 5.55,9.8"),
    "1": (5.6, "2.9,0.2 2.9,9.8", "0.95,1.6 2.9,0.2|1.25,9.8 4.55,9.8"),
    "4": (7.8, "5.25,0.2 5.25,9.8", "5.25,0.2 0.65,6.7 7.15,6.7|4,9.8 6.55,9.8"),
    " ": (3.5, "", ""),
}


def parse_paths(drawing):
    if not drawing:
        return ()
    paths = []
    for stroke in drawing.split("|"):
        start, *commands = stroke.split()
        points = [tuple(map(float, start.split(",")))]
        for command in commands:
            coordinates = tuple(map(float, command.split(",")))
            if len(coordinates) == 2:
                points.append(coordinates)
            else:
                x0, y0 = points[-1]
                cx, cy, x1, y1 = coordinates
                length = math.hypot(cx - x0, cy - y0) + math.hypot(x1 - cx, y1 - cy)
                steps = max(4, math.ceil(length / 0.8))
                for step in range(1, steps + 1):
                    t = step / steps
                    s = 1 - t
                    points.append((s * s * x0 + 2 * s * t * cx + t * t * x1,
                                   s * s * y0 + 2 * s * t * cy + t * t * y1))
        paths.append(tuple(points))
    return tuple(paths)


def make_font(strokes, weights):
    font = {}
    for letter, (advance, *drawings) in strokes.items():
        segments = []
        for weight, drawing in zip(weights, drawings):
            for path in parse_paths(drawing):
                for start, end in zip(path, path[1:] or path):
                    thickness = weight
                    if isinstance(weight, tuple):
                        thin, thick = weight
                        dx, dy = end[0] - start[0], end[1] - start[1]
                        vertical = abs(dy) / math.hypot(dx, dy)
                        thickness = thin + (thick - thin) * vertical ** 1.7
                    segments.append((start, end, thickness))
        font[letter] = (advance, tuple(segments))
    return font


SANS = make_font(SANS_STROKES, (1,))
SERIF = make_font(SERIF_STROKES, (1.32, 0.38, (0.38, 1.32)))
SIZE = 1000
SUPERSAMPLE = 2
PAPER = (0xF7, 0xF2, 0xE7)
BLACK = (0x19, 0x18, 0x14)


class Canvas:
    """Keep one byte of ink density per supersample on the paper."""

    def __init__(self):
        self.side = SIZE * SUPERSAMPLE
        self.pixels = bytearray(self.side * self.side)

    def box(self, x, y, width, height, ink=255):
        left, right = (math.floor(value * SUPERSAMPLE + 0.5) for value in (x, x + width))
        top, bottom = (math.floor(value * SUPERSAMPLE + 0.5) for value in (y, y + height))
        row = bytes((ink,)) * (right - left)
        for iy in range(top, bottom):
            offset = iy * self.side
            self.pixels[offset + left:offset + right] = row

    def path(self, points, width, ink=255):
        for start, end in zip(points, points[1:]):
            self.segment(start, end, width, ink)

    def segment(self, start, end, width, ink, row_limits=None):
        x0, y0 = (coordinate * SUPERSAMPLE for coordinate in start)
        x1, y1 = (coordinate * SUPERSAMPLE for coordinate in end)
        dx, dy = x1 - x0, y1 - y0
        radius = width * SUPERSAMPLE / 2
        length_squared = dx * dx + dy * dy
        radius_squared = radius * radius
        left = max(0, math.ceil(min(x0, x1) - radius - 0.5))
        right = min(self.side - 1, math.floor(max(x0, x1) + radius - 0.5))
        top = max(0, math.ceil(min(y0, y1) - radius - 0.5))
        bottom = min(self.side - 1, math.floor(max(y0, y1) + radius - 0.5))
        if row_limits is not None:
            top = max(top, row_limits[0])
            bottom = min(bottom, row_limits[1])
        for iy in range(top, bottom + 1):
            offset = iy * self.side
            ry = iy + 0.5 - y0
            for ix in range(left, right + 1):
                rx = ix + 0.5 - x0
                if length_squared:
                    t = max(0.0, min(1.0, (rx * dx + ry * dy) / length_squared))
                    rx -= t * dx
                    ry_distance = ry - t * dy
                else:
                    ry_distance = ry
                if rx * rx + ry_distance * ry_distance <= radius_squared:
                    self.pixels[offset + ix] = ink

    def png(self):
        palette = [bytes((paper * (255 - ink) + black * ink + 127) // 255
                         for paper, black in zip(PAPER, BLACK)) for ink in range(256)]
        scanlines = bytearray()
        for y in range(SIZE):
            scanlines.append(0)  # PNG filter type None
            upper = y * SUPERSAMPLE * self.side
            lower = upper + self.side
            for x in range(0, self.side, SUPERSAMPLE):
                ink = (self.pixels[upper + x] + self.pixels[upper + x + 1]
                       + self.pixels[lower + x] + self.pixels[lower + x + 1] + 2) // 4
                scanlines.extend(palette[ink])

        def chunk(kind, payload):
            return (struct.pack(">I", len(payload)) + kind + payload
                    + struct.pack(">I", zlib.crc32(kind + payload)))

        header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                + chunk(b"IDAT", zlib.compress(scanlines, level=9)) + chunk(b"IEND", b""))


@dataclass(frozen=True)
class Type:
    font: dict
    height: float
    width: float = 1.0
    weight: float = 1.0
    tracking: float = 0.35

    def measure(self, text):
        advances = sum(self.font[letter][0] for letter in text)
        return (advances + max(len(text) - 1, 0) * self.tracking) * self.width * self.height / 10

    def draw(self, canvas, text, x, y, ink=255):
        sy = self.height / 10
        sx = sy * self.width
        row_limits = None
        if self.font is SERIF:
            row_limits = (math.ceil(y * SUPERSAMPLE - 0.5),
                          math.floor((y + self.height) * SUPERSAMPLE - 0.5))
        for letter in text:
            advance, segments = self.font[letter]
            for (ax, ay), (bx, by), weight in segments:
                canvas.segment((x + ax * sx, y + ay * sy), (x + bx * sx, y + by * sy),
                               weight * self.weight * sy, ink, row_limits)
            x += (advance + self.tracking) * sx

    def wrap(self, text, width):
        lines = []
        words = iter(text.split())
        line = next(words)
        for word in words:
            candidate = f"{line} {word}"
            if self.measure(candidate) <= width:
                line = candidate
            else:
                lines.append(line)
                line = word
        return [*lines, line]

    def fit_story_text(self, text, width):
        """Balance long text across two lines and narrow it to fit the column."""
        full_width = self.measure(text)
        if full_width <= width:
            return self, (text,)
        splits = [(text[:index], text[index + 1:]) for index, char in enumerate(text) if char == " "]
        lines = min(splits, key=lambda pair: max(map(self.measure, pair)), default=(text,))
        longest = max(map(self.measure, lines))
        return replace(self, width=self.width * min(1, width / longest)), lines


def ellipse(cx, cy, rx, ry, start=0, end=360, steps=60):
    angles = [math.radians(start + (end - start) * step / steps) for step in range(steps + 1)]
    return [(cx + rx * math.cos(angle), cy + ry * math.sin(angle)) for angle in angles]


def trade_globe(canvas):
    """Draw a globe and the orbit of a trade route beside the lead deck."""
    cx, cy, radius = 846, 371, 34
    canvas.path(ellipse(cx, cy, radius, radius), 1.35, 228)
    canvas.path(ellipse(cx, cy, radius * 0.54, radius), 0.9, 152)
    for offset in (-15, 0, 15):
        chord = math.sqrt(radius * radius - offset * offset)
        canvas.path([(cx - chord, cy + offset), (cx + chord, cy + offset)], 0.8, 152)
    canvas.path([(cx, cy - radius), (cx, cy + radius)], 0.8, 152)

    # A tilted ellipse, solid in front of the globe and broken behind it.
    tilt = math.radians(-19)
    cos_tilt, sin_tilt = math.cos(tilt), math.sin(tilt)

    def orbit(start, end, steps):
        return [(cx + x * cos_tilt - y * sin_tilt, cy + x * sin_tilt + y * cos_tilt)
                for x, y in ellipse(0, 0, 75, 14, start, end, steps)]

    for start in range(185, 350, 16):
        canvas.path(orbit(start, start + 9, 4), 0.9, 155)
    canvas.path(orbit(-8, 196, 56), 2.65, 0)
    canvas.path(orbit(-8, 196, 56), 1.1, 255)
    tip, back = orbit(-8, 1, 1)
    dx, dy = tip[0] - back[0], tip[1] - back[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    canvas.path([(tip[0] - ux * 6 - uy * 3, tip[1] - uy * 6 + ux * 3), tip,
                 (tip[0] - ux * 6 + uy * 3, tip[1] - uy * 6 - ux * 3)], 1.2)


def world_icon(canvas, x, y):
    canvas.path(ellipse(x, y, 8, 8, steps=24), 1.05)
    canvas.path(ellipse(x, y, 3.7, 8, steps=24), 0.85)
    canvas.path([(x - 8, y), (x + 8, y)], 0.85)


def balloon_icon(canvas, x, y):
    canvas.path(ellipse(x, y - 2.8, 5.6, 6.2, steps=24), 1.0)
    canvas.path([(x, y + 3.4), (x - 1.3, y + 5.2), (x + 1.3, y + 5.2),
                 (x, y + 3.4), (x + 1.4, y + 7.2), (x, y + 9)], 0.9)


def chip_icon(canvas, x, y):
    canvas.path([(x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 5),
                 (x - 5, y + 5), (x - 5, y - 5)], 1.05)
    canvas.box(x - 1.5, y - 1.5, 3, 3)
    for offset in (-3, 0, 3):
        for direction in (-1, 1):
            canvas.path([(x + offset, y + 5 * direction), (x + offset, y + 8 * direction)], 0.85)
            canvas.path([(x + 5 * direction, y + offset), (x + 8 * direction, y + offset)], 0.85)


def draw_illustration(canvas, drawing, x, y):
    for thickness, ink, strokes in drawing:
        for path in parse_paths(strokes):
            canvas.path([(x + px, y + py) for px, py in path], thickness, ink)


def draw_column(canvas, x, width, title, stories, icon, illustration, top, bottom):
    Type(SANS, 12, weight=1.35, tracking=1.45).draw(canvas, title, x, 444)
    icon(canvas, x + width - 9, 450)
    canvas.box(x, 467, width, 1, 205)
    body = Type(SANS, 11.7, width=0.97, weight=0.92, tracking=0.3)
    body_spacing = 16.5
    layouts = []
    for index, (headline, summary) in enumerate(stories):
        height = 17.5
        if illustration:
            height = 20 if index == 0 else 19
        headline_type = Type(SANS, height, width=0.92, weight=1.3, tracking=0.55)
        headline_type, lines = headline_type.fit_story_text(headline, width - 2)
        body_type, body_lines = body.fit_story_text(summary, width - 2)
        layouts.append((headline_type, lines, body_type, body_lines))

    def story_height(headline_type, lines, body_type, body_lines):
        return (headline_type.height + (len(lines) - 1) * (headline_type.height + 5)
                + 9 + body_type.height + (len(body_lines) - 1) * body_spacing + 4)

    heights = [story_height(*layout) for layout in layouts]
    illustration_height = 56 if illustration else 0
    heights[0] += illustration_height
    gap = (bottom - top - sum(heights)) / (len(stories) - 1)
    y = top
    for index, ((headline_type, lines, body_type, body_lines), height) in enumerate(zip(layouts, heights)):
        for row, line in enumerate(lines):
            headline_type.draw(canvas, line, x, y + row * (headline_type.height + 5))
        body_y = y + headline_type.height + (len(lines) - 1) * (headline_type.height + 5) + 9
        for row, line in enumerate(body_lines):
            body_type.draw(canvas, line, x, body_y + row * body_spacing, 232)
        if index == 0 and illustration:
            draw_illustration(canvas, illustration, x + (width - 210) / 2,
                              y + height - illustration_height + 8)
        if index + 1 < len(stories):
            canvas.box(x, y + height + gap / 2, width, 0.5, 150)
        y += height + gap


def render():
    canvas = Canvas()
    left, right = 43, 957
    width = right - left
    center = SIZE / 2

    def centered(face, text, y, ink=255):
        face.draw(canvas, text, center - face.measure(text) / 2, y, ink)

    canvas.box(left, 28, width, 1.5)
    canvas.box(left, 34, width, 0.75)
    centered(Type(SERIF, 76, width=0.96, weight=1.12, tracking=0.47), MASTHEAD, 54)
    canvas.box(left, 151, width, 1.5)
    canvas.box(left, 191, width, 1)

    edition = Type(SANS, 12, weight=0.95, tracking=0.45)
    edition.draw(canvas, DATELINE[0], left + 1, 165)
    centered(Type(SANS, 18.5, weight=1.3, tracking=0.8), DATELINE[1], 161)
    edition.draw(canvas, DATELINE[2], right - edition.measure(DATELINE[2]), 165)
    centered(Type(SANS, 9, weight=1.08, tracking=2), FRONT_PAGE, 198.5, 216)

    kicker, headline, deck = LEAD
    canvas.box(left, 218, 19, 2.5)
    Type(SANS, 12.5, weight=1.45, tracking=1.05).draw(canvas, kicker, left + 28, 213)
    lead = Type(SERIF, 48, width=0.95, weight=1.04, tracking=0.31)
    for row, line in enumerate(lead.wrap(headline, width)):
        lead.draw(canvas, line, left, 234 + row * 55)
    deck_type = Type(SANS, 14.6, width=0.95, weight=0.95)
    for row, line in enumerate(deck_type.wrap(deck, 677)):
        deck_type.draw(canvas, line, left + 1, 350 + row * 20, 237)
    trade_globe(canvas)
    canvas.box(left, 423, width, 2)

    gutter = 28
    column_width = (width - 2 * gutter) / 3
    icons = (world_icon, balloon_icon, chip_icon)
    illustrations = (CARGO_ART, PARADE_ART, None)
    for index, ((title, stories), icon, illustration) in enumerate(zip(SECTIONS, icons, illustrations, strict=True)):
        x = left + index * (column_width + gutter)
        if index:
            canvas.box(x - gutter / 2, 438, 0.5, 450, 156)
        draw_column(canvas, x, column_width, title, stories, icon, illustration, top=484, bottom=884)

    brief_top, brief_height, brief_width = 901, 40, 115
    canvas.box(left, brief_top, width, brief_height, 10)
    canvas.box(left, brief_top, brief_width, brief_height)
    brief_label = Type(SANS, 12, weight=1.6, tracking=1.0)
    label_x = left + (brief_width - brief_label.measure(BRIEF[0])) / 2
    brief_label.draw(canvas, BRIEF[0], label_x, brief_top + (brief_height - brief_label.height) / 2, 0)
    brief_text = Type(SANS, 11.5, weight=1.05, tracking=0.35)
    brief_spacing = 15.5
    item_width = (width - brief_width) / len(BRIEF[1])
    for index, item in enumerate(BRIEF[1]):
        x = left + brief_width + index * item_width
        if index:
            canvas.box(x, brief_top + 7, 0.5, brief_height - 14, 149)
        face, lines = brief_text.fit_story_text(item, item_width - 28)
        text_height = face.height + (len(lines) - 1) * brief_spacing
        y = brief_top + (brief_height - text_height) / 2
        for line in lines:
            face.draw(canvas, line, x + (item_width - face.measure(line)) / 2, y, 236)
            y += brief_spacing
    canvas.box(left, 962, width, 1)
    centered(Type(SANS, 9.8, weight=0.94, tracking=0.46), FOOTER, 974, 202)
    return canvas.png()


def chmod(path, mode):
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def main():
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    chmod(output_dir, 0o755)
    png = render()
    with tempfile.NamedTemporaryFile(dir=output_dir, prefix=".entry-", delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(png)
            file.close()
            chmod(temporary, 0o644)
            temporary.replace(output_dir / "entry.png")
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
