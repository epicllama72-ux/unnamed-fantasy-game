"""Paint the storm clouds: three banks, each wrapped once around the horizon.

    python tools/art/sky.py

Every cloud is a heap of balls with smaller balls growing on them, lit from the upper left.
Red is how lit the cloud is, green how thick; both are 0..1. The sky shader colours them.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import write_png  # noqa: E402
from noise import box_blur, fbm, smoothstep  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures")
WIDE, TALL = 2048, 512  # once around, and from 4 degrees below the horizon to 86 above
LIGHT = np.array([-0.52, 0.74, 0.42]) / np.linalg.norm([-0.52, 0.74, 0.42])


class Bank:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.depth = np.full((TALL, WIDE), -1e9)
        self.lit = np.zeros((TALL, WIDE))
        self.up = np.zeros((TALL, WIDE))

    def ball(self, x, y, z, r, lean):
        """Splat one ball. `lean` is the direction the bigger form it sits on is facing."""
        j0, j1 = max(0, int(y - r)), min(TALL, int(y + r) + 2)
        if j0 >= j1:
            return
        # Wrapping the strip onto the sky squeezes it sideways higher up, so stretch it here.
        stretch = 1 / max(0.3, math.cos(math.radians(y / TALL * 90 - 4)))
        x = self.middle + (x - self.middle) * stretch
        cols = np.arange(int(x - r * stretch), int(x + r * stretch) + 2)
        dx = (cols - x) / (r * stretch)
        dy = (np.arange(j0, j1) - y)[:, None] / r
        hh = 1 - dx[None, :] ** 2 - dy ** 2
        front = np.sqrt(np.clip(hh, 0, 1))
        win = np.ix_(np.arange(j0, j1), cols % WIDE)
        near = z + front * r
        hit = (hh > 0) & (near > self.depth[win])
        if not hit.any():
            return
        nx = 0.40 * dx[None, :] + 0.70 * lean[0]
        ny = 0.40 * dy + 0.70 * lean[1]
        nz = 0.40 * front + 0.70 * lean[2]
        size = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-6
        glow = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / size
        rise = np.broadcast_to((np.arange(j0, j1)[:, None] - self.base) / self.high, hit.shape)
        for grid, value in ((self.depth, near), (self.lit, glow), (self.up, rise)):
            part = grid[win]
            part[hit] = value[hit]
            grid[win] = part

    def heap(self, x, base, wide, high, z):
        """One cumulus: a lumpy mound that is widest low down."""
        rng = self.rng
        self.middle, self.base, self.high = x, base, high
        lumps = rng.uniform(0, 6.28, 3)
        for _ in range(int(16 + wide / 9)):
            u = float(np.clip(rng.normal(0, 0.40), -0.96, 0.96))
            crest = (1 - abs(u) ** 2.2) * (0.66 + 0.22 * math.sin(5.1 * u + lumps[0]) + 0.14 * math.sin(11.7 * u + lumps[1]))
            r = high * rng.uniform(0.16, 0.30) * (1.1 - 0.4 * abs(u))
            v = rng.uniform(0.0, 1.0) ** 0.8 * max(crest, 0.05)
            cx, cy = x + u * wide / 2, base + v * high
            cz = z + rng.uniform(-0.5, 0.5) * high + (1 - v) * high * 0.45
            face = np.array([u * 0.5, v * 1.1 - 0.15, 0.75])
            face /= np.linalg.norm(face)
            self.ball(cx, cy, cz, r, face)
            for _ in range(13):
                a, tilt = rng.uniform(-0.35, math.pi + 0.35), rng.uniform(0.15, 1.35)
                d = np.array([math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)])
                r2 = r * rng.uniform(0.26, 0.50)
                p = np.array([cx, cy, cz]) + d * r * 0.88
                lean2 = 0.6 * face + 0.6 * d
                self.ball(*p, r2, lean2)
                if r2 < 5:
                    continue
                for _ in range(6):
                    a, tilt = rng.uniform(-0.4, math.pi + 0.4), rng.uniform(0.1, 1.4)
                    d3 = np.array([math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)])
                    self.ball(*(p + d3 * r2 * 0.86), r2 * rng.uniform(0.28, 0.48), 0.5 * face + 0.5 * d + 0.3 * d3)

    def finish(self, seed, ragged):
        solid = self.depth > -1e8
        depth = np.where(solid, self.depth, self.depth[solid].min())
        crevice = np.clip(0.5 + (depth - box_blur(depth, 8)) / 30.0, 0, 1)
        broad = np.clip(0.5 + (depth - box_blur(depth, 34)) / 130.0, 0, 1)
        up = np.clip(self.up, 0, 1.1)
        tone = 0.5 + 0.5 * self.lit
        tone = -0.10 + 0.74 * tone + 0.24 * (crevice - 0.5) + 0.34 * (broad - 0.5) + 0.34 * (up - 0.42)

        # Knead the result so the balls melt into ragged, billowing edges.
        j, i = np.mgrid[0:TALL, 0:WIDE].astype(float)

        def around(wide, tall, k, octaves=3):
            """Noise that joins up with itself once around the horizon."""
            here = fbm(i / wide, j / tall, seed + k, octaves)
            before = fbm((i - WIDE) / wide, j / tall, seed + k, octaves)
            seam = smoothstep(WIDE - 160, WIDE, i)
            return here * (1 - seam) + before * seam

        si = np.rint(i + 20 * around(70, 60, 0) + 8 * around(17, 15, 1)).astype(int) % WIDE
        sj = np.clip(np.rint(j + 15 * around(70, 60, 2) + 7 * around(17, 15, 3)).astype(int), 0, TALL - 1)
        tone, thick, up = tone[sj, si], solid.astype(float)[sj, si], up[sj, si]
        tone = 0.5 * tone + 0.5 * box_blur(tone, 1)
        thick = box_blur(thick, 1)
        # Bases trail off into flat rags instead of ending in a row of balls.
        rags = around(95, 13, 9, 4)
        thick = np.clip(thick - ragged * smoothstep(0.12, -0.10, up + 0.34 * rags), 0, 1)
        return np.clip(tone, 0, 1), thick


def row(y):
    """Pixels above the bottom edge for an elevation in degrees."""
    return (y + 4) / 90 * TALL


def far_bank():
    b = Bank(3)
    for k in range(26):  # a long shelf along the horizon, two heaps deep
        b.heap(k * WIDE / 26 + b.rng.uniform(-30, 30), row(b.rng.uniform(15, 23)), b.rng.uniform(170, 330), b.rng.uniform(70, 125), -60 + b.rng.uniform(-20, 20))
    for k in range(40):
        b.heap(k * WIDE / 40 + b.rng.uniform(-20, 20), row(b.rng.uniform(5, 13)), b.rng.uniform(120, 250), b.rng.uniform(50, 100), b.rng.uniform(-20, 20))
    return b.finish(5, 0.9)


def middle_bank():
    b = Bank(12)
    # Degrees east of north, degrees up, width and height. A gap is left above the castle.
    heaps = [(-60, 13, 420, 190), (-37, 20, 330, 150), (-24, 11, 230, 90), (24, 10, 260, 105), (36, 17, 420, 190), (58, 13, 380, 180),
             (-88, 16, 400, 170), (88, 18, 420, 180), (120, 14, 400, 170), (152, 18, 430, 180), (180, 12, 380, 160), (-150, 17, 420, 180),
             (-118, 13, 380, 170), (30, 38, 260, 100), (-46, 38, 280, 110), (8, 41, 200, 74), (-14, 36, 170, 62)]
    for east, up, wide, high in heaps:
        b.heap((east / 360 + 0.5) * WIDE, row(up), wide, high, b.rng.uniform(-30, 30))
    return b.finish(17, 0.95)


def roof_bank():
    b = Bank(29)
    for _ in range(54):
        b.heap(b.rng.uniform(0, WIDE), row(b.rng.uniform(44, 80)), b.rng.uniform(240, 460), b.rng.uniform(70, 140), b.rng.uniform(-60, 60))
    return b.finish(37, 0.8)


BANKS = {"clouds_far": far_bank, "clouds_middle": middle_bank, "clouds_roof": roof_bank}


def paint(name):
    tone, thick = BANKS[name]()
    write_png(os.path.join(OUT, name + ".png"), np.stack([tone, thick, np.zeros_like(tone)], 2)[::-1])
    return f"painted {name}: {thick.mean() * 100:.0f}% cover, tone {tone[thick > 0.5].mean():.2f}"


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(3) as workers:
        for line in workers.map(paint, BANKS):
            print(line)
