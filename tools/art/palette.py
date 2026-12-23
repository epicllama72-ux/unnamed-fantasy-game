"""Pull a game palette out of a picture.

    palette.py <picture.png> <palette.png> [colour count] [--crop top bottom]

The game snaps every rendered pixel to this palette (shaders/pixel_painting.gdshader), so
running this on a different picture restyles the whole world.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import read_png, write_png  # noqa: E402

# Small but essential accents that a frequency count would average away.
ACCENTS = ["#fff0b8", "#ffd060", "#ff9c34", "#e8601e", "#a8321a", "#e9dfb6", "#c8583a", "#0a0c0c"]
# Bridges between colours the picture itself jumps across: haze, cloud and stone at night.
BRIDGES = ["#1c1a3c", "#34315a", "#4b4470", "#5d5470", "#6c6178", "#81758a", "#968a98", "#6e6b52", "#8b8566",
           "#3c5650", "#567066", "#1d1b2b"]
# Colours the picture has no use for but the king's tomb does: ghost fire, frost, wine.
# They come on top of the sampled ones.
TOMB = ["#06282c", "#0b4548", "#13696a", "#259590", "#52c4b2", "#97ecd0", "#dcffec", "#35609a", "#6ba3d6", "#b9e0f4",
        "#4e0c1c", "#7c1a26"]


def srgb_to_oklab(rgb):
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return np.cbrt(c @ m1.T) @ m2.T


def oklab_to_srgb(lab):
    m2i = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
    m1i = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])
    c = np.clip(((lab @ m2i.T) ** 3) @ m1i.T, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def kmeans(points, weights, k, rng, rounds=60):
    centers = [points[rng.choice(len(points), p=weights / weights.sum())]]
    d2 = ((points - centers[0]) ** 2).sum(1)
    for _ in range(k - 1):
        p = d2 * weights
        centers.append(points[rng.choice(len(points), p=p / p.sum())])
        d2 = np.minimum(d2, ((points - centers[-1]) ** 2).sum(1))
    centers = np.array(centers)
    for _ in range(rounds):
        label = ((points[:, None] - centers[None]) ** 2).sum(2).argmin(1)
        for i in range(k):
            m = label == i
            if m.any():
                centers[i] = np.average(points[m], axis=0, weights=weights[m])
    return centers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("picture")
    ap.add_argument("palette")
    ap.add_argument("count", nargs="?", type=int, default=76)
    ap.add_argument("--crop", nargs=2, type=int, metavar=("TOP", "BOTTOM"))
    ap.add_argument("--preview", help="also write the picture snapped to the palette")
    args = ap.parse_args()

    img = read_png(args.picture)[:, :, :3]
    if args.crop:
        img = img[args.crop[0]:args.crop[1]]
    rgb = img.reshape(-1, 3) / 255.0
    # Merge near-identical colours and damp huge flat areas so small ones still get a slot.
    keys, counts = np.unique((rgb * 40).astype(int), axis=0, return_counts=True)
    lab = srgb_to_oklab((keys + 0.5) / 40.0)
    accents = np.array([[int(a[i:i + 2], 16) / 255.0 for i in (1, 3, 5)] for a in ACCENTS + BRIDGES])
    centers = kmeans(lab, counts ** 0.55, args.count - len(accents), np.random.default_rng(7))
    tomb = np.array([[int(a[i:i + 2], 16) / 255.0 for i in (1, 3, 5)] for a in TOMB])
    colours = np.vstack([oklab_to_srgb(centers), accents, tomb])
    labs = srgb_to_oklab(colours)
    order = np.argsort(labs[:, 0])
    colours = colours[order]
    write_png(args.palette, colours[None, :, :])
    print(" ".join("#%02x%02x%02x" % tuple((c * 255 + 0.5).astype(int)) for c in colours))

    if args.preview:
        pal = srgb_to_oklab(colours)
        flat = srgb_to_oklab(rgb)
        idx = np.concatenate([((part[:, None] - pal[None]) ** 2).sum(2).argmin(1)
                              for part in np.array_split(flat, 64)])
        write_png(args.preview, colours[idx].reshape(img.shape))


if __name__ == "__main__":
    main()
