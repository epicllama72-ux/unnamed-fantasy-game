"""Draw the 5x7 pixel font used for on-screen text, as a BMFont that Godot imports directly.

    python tools/art/font.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import write_png  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fonts")

# Seven rows per letter; # is ink.
GLYPHS = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": ".#.|##.|.#.|.#.|.#.|.#.|###",
    "2": ".###.|#...#|....#|..##.|.#...|#....|#####", "3": ".###.|#...#|....#|..##.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
    ".": ".|.|.|.|.|.|#", ",": "..|..|..|..|..|.#|#.", ":": ".|.|#|.|.|#|.", "-": "...|...|...|###|...|...|...",
    "'": "#|#|.|.|.|.|.", "!": "#|#|#|#|#|.|#", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..", "/": "....#|...#.|...#.|..#..|.#...|.#...|#....",
    " ": "...|...|...|...|...|...|...",
}

CELL, ACROSS = 8, 16
rows = -(-len(GLYPHS) // ACROSS)
sheet = np.zeros((rows * CELL, ACROSS * CELL, 4))
sheet[..., :3] = 1.0
chars = []
for i, (letter, drawing) in enumerate(GLYPHS.items()):
    x, y = i % ACROSS * CELL, i // ACROSS * CELL
    lines = drawing.split("|")
    for j, line in enumerate(lines):
        for k, dot in enumerate(line):
            sheet[y + j, x + k, 3] = dot == "#"
    wide = len(lines[0])
    for code in {ord(letter), ord(letter.lower())}:  # small letters borrow the capitals
        chars.append(f"char id={code} x={x} y={y} width={wide} height=7 xoffset=0 yoffset=1 xadvance={wide + 1} page=0 chnl=15")
os.makedirs(OUT, exist_ok=True)
write_png(os.path.join(OUT, "pixel.png"), sheet)
with open(os.path.join(OUT, "pixel.fnt"), "w") as f:
    f.write('info face="Pixel" size=8 bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 padding=0,0,0,0 spacing=1,1\n')
    f.write(f"common lineHeight=10 base=8 scaleW={ACROSS * CELL} scaleH={rows * CELL} pages=1 packed=0\n")
    f.write('page id=0 file="pixel.png"\n')
    f.write(f"chars count={len(chars)}\n" + "\n".join(chars) + "\n")
print(f"painted font: {len(GLYPHS)} letters")
