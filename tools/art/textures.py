"""Paint the tiling textures out of overlapping brush dabs.

Most files store tone (red) and relief (green), not colour. Materials pick their own
colours from the palette, so one brick texture serves the castle and the cottages.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import write_png  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "textures")


def hex3(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (1, 3, 5)])


def tile_noise(size, cells, rng):
    """Smooth tiling value noise, 0..1."""
    grid = rng.random((cells, cells))
    t = np.arange(size) / size * cells
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    rows = grid[:, i] * (1 - f) + grid[:, j] * f
    return rows[i] * (1 - f)[:, None] + rows[j] * f[:, None]


def dab(canvas, cx, cy, a, b, angle, value, rng, ragged=0.35, alpha=None, wrap=True):
    """One brush mark: a rotated blunt ellipse with a ragged edge, stamped with a flat value."""
    h, w = canvas.shape[:2]
    r = int(np.ceil(max(a, b))) + 1
    ys, xs = np.arange(int(cy) - r, int(cy) + r + 1), np.arange(int(cx) - r, int(cx) + r + 1)
    if not wrap:
        ys, xs = ys[(ys >= 0) & (ys < h)], xs[(xs >= 0) & (xs < w)]
        if not len(ys) or not len(xs):
            return
    X, Y = np.meshgrid(xs - cx, ys - cy)
    c, s = np.cos(angle), np.sin(angle)
    u, v = (X * c + Y * s) / a, (-X * s + Y * c) / b
    edge = 1.0 + ragged * (rng.random(X.shape) - 0.7)
    m = np.abs(u) ** 2.6 + np.abs(v) ** 2.0 < edge
    iy, ix = np.meshgrid(ys % h, xs % w, indexing="ij")
    canvas[iy[m], ix[m]] = value
    if alpha is not None:
        alpha[iy[m], ix[m]] = 1.0


def dab_layer(size, count, a, b, spread, rng, cells=6, jitter=0.35, lean=0.0):
    base = tile_noise(size, cells, rng) * 0.6 + tile_noise(size, cells * 2, rng) * 0.4
    base = (base - base.min()) / np.ptp(base)
    out = base.copy()
    for _ in range(count):
        x, y = rng.random(2) * size
        k = rng.uniform(0.6, 1.4)
        tone = base[int(y), int(x)] + rng.normal(0, jitter * 0.5)
        dab(out, x, y, a * k, b * rng.uniform(0.7, 1.3), lean + rng.normal(0, spread), tone, rng)
    lo, hi = np.percentile(out, [2, 98])
    return np.clip((out - lo) / (hi - lo), 0, 1)


def cells_f1f2(size, points, stretch):
    """Tiling Voronoi: id of the nearest point, and the distances to the nearest two."""
    ax = np.arange(size) + 0.5
    X, Y = np.meshgrid(ax, ax)
    d1 = np.full((size, size), 1e9)
    d2, owner = d1.copy(), np.zeros((size, size), int)
    for k, (px, py) in enumerate(points):
        dx = np.abs(X - px)
        dy = np.abs(Y - py)
        dx, dy = np.minimum(dx, size - dx), np.minimum(dy, size - dy)
        d = np.hypot(dx / stretch[0], dy / stretch[1])
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        owner = np.where(closer, k, owner)
        d1 = np.where(closer, d, d1)
    return owner, d1, d2


def jitter_grid(size, nx, ny, amount, rng, brick=True):
    pts = []
    for j in range(ny):
        for i in range(nx):
            shift = 0.5 * (j % 2) if brick else 0.0
            pts.append((((i + shift + 0.5 + rng.uniform(-amount, amount)) / nx % 1) * size,
                        ((j + 0.5 + rng.uniform(-amount, amount)) / ny % 1) * size))
    return pts


def save(name, *channels):
    write_png(os.path.join(OUT, name), np.stack(channels, 2) if len(channels) > 1 else channels[0])
    return name


def dabs():
    rng = np.random.default_rng(1)
    return save("dabs.png",
                dab_layer(512, 9000, 15, 4.5, 0.55, rng, cells=7),
                dab_layer(512, 16000, 7, 2.6, 0.8, rng, cells=14),
                dab_layer(512, 1500, 52, 17, 0.5, rng, cells=4, jitter=0.25))


def clusters():
    """Evenly spread thresholds in little brush-shaped clumps. Used to dither between two
    palette colours so the mix looks like placed pixels, not a checkerboard."""
    rng = np.random.default_rng(77)
    size = 256
    out = rng.random((size, size))
    for _ in range(26000):
        x, y = rng.random(2) * size
        dab(out, x, y, rng.uniform(1.2, 3.4), rng.uniform(0.7, 1.35), rng.normal(0, 0.45), rng.random(), rng, 0.2)
    rank = np.empty(size * size)
    rank[np.argsort((out + rng.random(out.shape) * 1e-3).ravel())] = np.arange(size * size)
    return save("clusters.png", (rank / (size * size)).reshape(size, size))


def flagstone():
    """Wide, flat stones in cream, tan and grey-green, like the road in the painting."""
    rng = np.random.default_rng(12)
    size = 768
    pts = jitter_grid(size, 5, 15, 0.33, rng)
    owner, d1, d2 = cells_f1f2(size, pts, (2.5, 1.0))
    wear = tile_noise(size, 12, rng)
    gap = (d2 - d1) - (2.2 + 4.0 * wear)
    colours = [hex3(c) for c in ("#bda572", "#d4b780", "#ac9360", "#a19988", "#8a8275", "#7d7f6b", "#978555", "#a8744a")]
    weights = np.array([5, 3, 4, 3, 3, 2.5, 3, 1.2])
    pick = rng.choice(len(colours), len(pts), p=weights / weights.sum())
    lift = rng.uniform(0.55, 1.0, len(pts))
    rgb = np.array(colours)[pick][owner]
    tone = np.ones((size, size))
    for _ in range(9500):
        x, y = rng.random(2) * size
        dab(tone, x, y, rng.uniform(9, 30), rng.uniform(1.6, 4.2), rng.normal(0, 0.13), rng.choice([0.68, 0.82, 0.94, 1.0, 1.1, 1.22]), rng)
    rgb = rgb * tone[:, :, None]
    rim = np.clip(gap / 7.0, 0, 1)
    rgb = rgb * (0.62 + 0.38 * rim)[:, :, None]
    joint = np.array([hex3("#3e251f"), hex3("#28331f"), hex3("#502f26")])[(tile_noise(size, 9, rng) * 2.99).astype(int)]
    stone = gap > 0
    rgb = np.where(stone[:, :, None], rgb, joint * (0.7 + 0.5 * wear)[:, :, None])
    height = np.where(stone, 0.35 + 0.65 * lift[owner] * (0.6 + 0.4 * rim), 0.12)
    return save("flagstone.png", rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2], height)


def rock():
    """Facets that run down the slope with dark cracks between some of them."""
    rng = np.random.default_rng(5)
    size = 512
    tone = np.zeros((size, size))
    relief = np.zeros((size, size))
    for nx, ny, amp, stretch in ((5, 3, 0.55, (1.0, 1.9)), (12, 8, 0.3, (1.0, 1.7)), (26, 18, 0.15, (1.0, 1.5))):
        pts = jitter_grid(size, nx, ny, 0.45, rng)
        owner, d1, d2 = cells_f1f2(size, pts, stretch)
        slant = rng.uniform(-1, 1, (len(pts), 2))
        P = np.array(pts)
        ax = np.arange(size) + 0.5
        X, Y = np.meshgrid(ax, ax)
        dx = (X - P[owner, 0] + size / 2) % size - size / 2
        dy = (Y - P[owner, 1] + size / 2) % size - size / 2
        flat = rng.random(len(pts))[owner]
        tone += amp * np.clip(flat + (slant[owner, 0] * dx + slant[owner, 1] * dy) * nx / size * 0.8, 0, 1)
        relief += amp * np.clip((d2 - d1) / (size / nx * 0.35), 0, 1)
        if nx == 12:
            tone = np.where((d2 - d1 < 2.6) & (rng.random(len(pts))[owner] > 0.45), tone * 0.35, tone)
    out = tone.copy()
    for _ in range(5200):
        x, y = rng.random(2) * size
        dab(out, x, y, rng.uniform(5, 17), rng.uniform(1.4, 3.6), np.pi / 2 + rng.normal(0, 0.35),
            np.clip(tone[int(y), int(x)] + rng.normal(0, 0.09), 0, 1), rng)
    lo, hi = np.percentile(out, [1, 99])
    out = np.clip((out - lo) / (hi - lo), 0, 1)
    return save("rock.png", out, relief / relief.max(), out)


def masonry():
    """Coursed stone blocks, 4 m across."""
    rng = np.random.default_rng(9)
    size = 512
    rows = [0, 58, 122, 190, 248, 316, 376, 448, 512]
    tone, relief = np.full((size, size), 0.1), np.zeros((size, size))
    for j in range(len(rows) - 1):
        y0, y1 = rows[j], rows[j + 1]
        xs, x = [], rng.integers(0, 60)
        start = x
        while x < start + size - 50:
            xs.append(x)
            x += int(rng.integers(64, 138))
        xs.append(start + size)
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            Y, X = np.mgrid[y0:y1, a:b]
            inset = 1.6 + 1.4 * rng.random()
            edge = np.minimum.reduce([X - a, b - 1 - X, Y - y0, y1 - 1 - Y]).astype(float)
            edge += rng.random(edge.shape) * 1.1
            inside = edge > inset
            t = np.clip(0.52 + rng.normal(0, 0.15), 0.18, 0.95)
            bevel = np.where((X - a < 6) | (Y - y0 < 5), 0.13, np.where((b - X < 6) | (y1 - Y < 6), -0.16, 0.0))
            block = np.where(inside, t + bevel, 0.10)
            tone[Y, X % size] = block
            relief[Y, X % size] = np.where(inside, np.clip(edge / 7, 0, 1) * (0.7 + 0.3 * rng.random()), 0)
    solid = relief > 0.02
    marks = tone.copy()
    for _ in range(4200):
        x, y = rng.random(2) * size
        if solid[int(y), int(x)]:
            dab(marks, x, y, rng.uniform(4, 12), rng.uniform(1.4, 3.4), rng.normal(0, 0.5),
                np.clip(tone[int(y), int(x)] + rng.normal(0, 0.075), 0.05, 1), rng)
    tone = np.where(solid, marks, tone)
    return save("masonry.png", np.clip(tone, 0, 1), np.clip(relief, 0, 1), tone)


def shingle():
    """Overlapping roof tiles, 2 m across, eave at the bottom of the image."""
    rng = np.random.default_rng(21)
    size, row_h, col_w = 512, 64, 51.2
    tone, relief = np.zeros((size, size)), np.zeros((size, size))
    ax = np.arange(size)
    X, Y = np.meshgrid(ax, ax)
    for j in range(size // row_h):
        shift = col_w * 0.5 * (j % 2) + rng.uniform(-4, 4)
        col = np.floor((ax - shift) / col_w).astype(int) % 10
        t = np.clip(rng.normal(0.5, 0.17, 10), 0.12, 0.95)
        drop = rng.uniform(-7, 3, 10)
        y0 = j * row_h
        band = (Y >= y0) & (Y < y0 + row_h)
        local = (Y - y0) / row_h
        side = ((X - shift) % col_w)
        lip = (Y - y0) > (row_h - 9 + drop[col][None, :])
        value = t[col][None, :] * (0.78 + 0.34 * local)
        value = np.where(lip, 0.06, value)
        value = np.where((side < 2.2), value * 0.45, value)
        value = np.where((~lip) & ((Y - y0) > (row_h - 15 + drop[col][None, :])), value + 0.16, value)
        tone = np.where(band, value, tone)
        relief = np.where(band, np.where(lip | (side < 2.2), 0, 0.3 + 0.7 * local), relief)
    marks = tone.copy()
    for _ in range(3600):
        x, y = rng.random(2) * size
        if tone[int(y), int(x)] > 0.12:
            dab(marks, x, y, rng.uniform(4, 13), rng.uniform(1.3, 3.0), np.pi / 2 + rng.normal(0, 0.25),
                np.clip(tone[int(y), int(x)] + rng.normal(0, 0.08), 0, 1), rng)
    tone = np.where(tone > 0.12, marks, tone)
    return save("shingle.png", np.clip(tone, 0, 1), relief, np.clip(tone, 0, 1))


def planks():
    """Weathered boards running up the image, 2 m across."""
    rng = np.random.default_rng(33)
    size = 512
    edges = [0, 70, 128, 204, 262, 330, 384, 452, 512]
    tone, relief = np.zeros((size, size)), np.zeros((size, size))
    for a, b in zip(edges[:-1], edges[1:]):
        t = np.clip(rng.normal(0.5, 0.13), 0.2, 0.85)
        x = np.arange(a, b)
        gap = (x - a < 2.5)
        tone[:, a:b] = np.where(gap, 0.04, t + np.where(x - a < 6, 0.14, 0) - np.where(b - x < 5, 0.14, 0))
        relief[:, a:b] = np.where(gap, 0, 1)
    marks = tone.copy()
    for _ in range(5200):
        x, y = rng.random(2) * size
        if tone[int(y), int(x)] > 0.08:
            dab(marks, x, y, rng.uniform(14, 52), rng.uniform(0.9, 2.2), np.pi / 2 + rng.normal(0, 0.03),
                np.clip(tone[int(y), int(x)] + rng.normal(0, 0.12), 0, 1), rng)
    tone = np.where(tone > 0.08, marks, tone)
    return save("planks.png", np.clip(tone, 0, 1), relief, np.clip(tone, 0, 1))


def bark():
    rng = np.random.default_rng(44)
    size = 256
    base = tile_noise(size, 5, rng) * 0.4 + 0.25
    out = base.copy()
    for _ in range(2400):
        x, y = rng.random(2) * size
        dab(out, x, y, rng.uniform(10, 32), rng.uniform(1.5, 4.2), np.pi / 2 + rng.normal(0, 0.12),
            rng.choice([0.05, 0.2, 0.35, 0.5, 0.65, 0.85], p=[0.2, 0.22, 0.22, 0.18, 0.12, 0.06]), rng)
    return save("bark.png", out, out, out)


def fir_bough():
    """A drooping branch: trunk end on the left, tip on the right."""
    rng = np.random.default_rng(8)
    w, h = 384, 192
    tone, alpha = np.zeros((h, w)), np.zeros((h, w))
    mid = h / 2

    def width_at(t):
        return (0.30 + 0.70 * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) ** 0.8) * (h * 0.47) * (1 - 0.35 * t)

    twigs = []
    for k in range(34):
        t = 0.03 + 0.95 * k / 33
        for side in (-1, 1):
            twigs.append((t + rng.uniform(-0.012, 0.012), side, rng.uniform(0.62, 1.05)))
    rng.shuffle(twigs)
    for layer, (lo, hi) in enumerate(((0.02, 0.24), (0.16, 0.5), (0.40, 0.95))):
        for t, side, reach in twigs:
            if layer == 2 and rng.random() < 0.45:
                continue
            length = width_at(t) * reach * (1.0, 0.9, 0.72)[layer]
            x0, y0 = t * w, mid
            ang = side * rng.uniform(0.75, 1.10)
            steps = max(3, int(length / 5))
            for q in range(steps):
                f = (q + rng.random()) / steps
                x = x0 + np.cos(ang) * length * f * 0.85 + rng.normal(0, 1.4)
                y = y0 + np.sin(ang) * length * f + rng.normal(0, 1.8)
                value = lo + (hi - lo) * np.clip(0.25 + 0.75 * f + rng.normal(0, 0.2), 0, 1)
                dab(tone, x, y, rng.uniform(5.0, 10.5) * (1 - 0.35 * f), rng.uniform(1.7, 3.3),
                    ang + rng.normal(0, 0.4), value, rng, 0.5, alpha, wrap=False)
    for x in np.arange(0, w * 0.9, 3):
        dab(tone, x, mid + rng.normal(0, 0.6), 4, 1.6 + 2.0 * (1 - x / w), 0, 0.05, rng, 0.2, alpha, wrap=False)
    return save("fir_bough.png", tone, tone, tone, alpha)


def leaf_clump():
    """A rounded puff of leaves, brightest toward the upper left."""
    rng = np.random.default_rng(15)
    size = 192
    tone, alpha = np.zeros((size, size)), np.zeros((size, size))
    c = size / 2
    for layer, (count, rmax, lo, hi) in enumerate(((210, 0.90, 0.0, 0.25), (190, 0.84, 0.18, 0.55), (120, 0.74, 0.5, 1.0))):
        for _ in range(count):
            r, a = np.sqrt(rng.random()) * rmax * c * 0.94, rng.uniform(0, 2 * np.pi)
            x, y = c + np.cos(a) * r, c + np.sin(a) * r * 0.9
            lit = np.clip(0.5 - ((x - c) + 1.3 * (y - c)) / (size * 0.95), 0, 1)
            if layer == 2 and lit < 0.42 + 0.2 * rng.random():
                continue
            value = lo + (hi - lo) * np.clip(lit + rng.normal(0, 0.18), 0, 1)
            dab(tone, x, y, rng.uniform(5, 9.5), rng.uniform(3.2, 5.6), rng.uniform(0, np.pi), value, rng, 0.45, alpha, wrap=False)
    return save("leaf_clump.png", tone, tone, tone, alpha)


def blades(name, seed, count, spread, stiff, thick):
    rng = np.random.default_rng(seed)
    w, h = 192, 128
    tone, alpha = np.zeros((h, w)), np.zeros((h, w))
    order = np.sort(rng.random(count))
    for depth in order:
        x = w / 2 + rng.normal(0, w * spread)
        tall = h * rng.uniform(0.45, 0.97) * (1 - 0.45 * abs(x - w / 2) / (w / 2))
        lean = (x - w / 2) / (w / 2) * 26 + rng.normal(0, 14)
        shade = 0.15 + 0.5 * depth + rng.normal(0, 0.1)
        for f in np.linspace(0, 1, int(tall / 1.6)):
            px = x + lean * f ** stiff
            py = h - 1 - tall * f * (1 - 0.10 * f * abs(lean) / 30)
            half = max(0.55, thick * (1 - f) ** 0.7)
            i0, i1 = int(np.floor(px - half)), int(np.ceil(px + half))
            j = int(py)
            if 0 <= j < h:
                for i in range(max(0, i0), min(w, i1 + 1)):
                    if abs(i - px) <= half:
                        tone[max(0, j - 1):j + 1, i] = np.clip(shade * (0.45 + 0.75 * f), 0, 1)
                        alpha[max(0, j - 1):j + 1, i] = 1
    return save(name, tone, tone, tone, alpha)


def grass_tuft():
    return blades("grass_tuft.png", 3, 46, 0.19, 1.7, 2.6)


def fern():
    """Low plant with broad leaves, used for the red-brown patches beside the road."""
    rng = np.random.default_rng(19)
    w, h = 192, 128
    tone, alpha = np.zeros((h, w)), np.zeros((h, w))
    for k in range(13):
        a = np.pi * (0.08 + 0.84 * (k + rng.random() * 0.6) / 13)
        length = rng.uniform(46, 88)
        for f in np.linspace(0.12, 1, 16):
            x = w / 2 + np.cos(a) * length * f * 1.05
            y = h - 4 - np.sin(a) * length * f * 1.1 + 24 * f * f
            for side in (-1, 1):
                dab(tone, x + side * 3.5 * (1 - f), y, 7.5 * (1.15 - f * 0.8), 2.5, -a + side * 0.85,
                    np.clip(0.25 + 0.65 * f + rng.normal(0, 0.14), 0, 1), rng, 0.4, alpha, wrap=False)
    return save("fern.png", tone, tone, tone, alpha)


def tooling():
    """Embossed knotwork for the leather bracer: tone in red, relief in green."""
    size = 512
    ax = (np.arange(size) + 0.5) / size
    U, V = np.meshgrid(ax, ax)
    relief = np.zeros((size, size))

    def cord(distance, width):
        nonlocal relief
        body = np.clip(1 - np.abs(distance) / width, 0, 1) ** 0.6
        groove = np.abs(distance) < width * 0.16
        relief = np.maximum(relief, np.where(groove, 0.35, body))

    # Two woven strands per band, plus plain ropes between the bands.
    for band, (centre, half, waves) in enumerate(((0.17, 0.095, 4), (0.5, 0.125, 3), (0.83, 0.095, 4))):
        y = (V - centre) / half
        live = np.abs(y) < 1.0
        for phase in (0.0, 0.5):
            wave = 0.72 * np.sin(2 * np.pi * (U * waves + phase))
            slope = 0.72 * 2 * np.pi * waves * np.cos(2 * np.pi * (U * waves + phase)) * half
            d = (y - wave) / np.sqrt(1 + slope ** 2)
            cord(np.where(live, d, 9), 0.21)
        cu = (U * waves * 2 + 0.25) % 1 - 0.5
        ring = np.hypot(cu / (waves * 2), (V - centre))
        cord(np.where(live, (ring - 0.030) / half, 9), 0.13)
    for line in (0.045, 0.30, 0.345, 0.655, 0.70, 0.955):
        rope = np.abs(V - line) / 0.017
        twist = 0.75 + 0.25 * np.sign(np.sin(2 * np.pi * (U * 26 + (V - line) * 30)))
        relief = np.maximum(relief, np.clip(1.15 - rope, 0, 1) * twist)
    rng = np.random.default_rng(2)
    worn = dab_layer(size, 3000, 9, 3, 0.9, rng, cells=9)
    down = np.roll(relief, (3, 3), (0, 1))
    tone = np.clip(0.30 + 0.42 * relief + 0.9 * (relief - down) + 0.24 * (worn - 0.5), 0, 1)
    tone = np.where(relief < 0.05, tone * 0.45, tone)
    return save("tooling.png", tone, relief, tone)


def web():
    """A torn orb web, for cut-out cards."""
    rng = np.random.default_rng(61)
    size = 256
    tone, alpha = np.zeros((size, size)), np.zeros((size, size))
    c = size / 2

    def thread(x0, y0, x1, y1, thick, value):
        n = int(np.hypot(x1 - x0, y1 - y0) * 1.6) + 2
        for t in np.linspace(0, 1, n):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            r = int(np.ceil(thick))
            for i in range(int(x) - r, int(x) + r + 1):
                for j in range(int(y) - r, int(y) + r + 1):
                    if 0 <= i < size and 0 <= j < size and np.hypot(i - x, j - y) <= thick:
                        tone[j, i], alpha[j, i] = value, 1

    spokes = np.sort(rng.uniform(0, 2 * np.pi, 15) * 0.25 + np.arange(15) / 15 * 2 * np.pi)
    for a in spokes:
        thread(c, c, c + np.cos(a) * 190, c + np.sin(a) * 190, 1.5, 0.75)
    for k, r in enumerate(np.geomspace(10, 178, 13)):
        for i, a in enumerate(spokes):
            b = spokes[(i + 1) % len(spokes)] + (2 * np.pi if i == len(spokes) - 1 else 0)
            if rng.random() < 0.13:
                continue
            m = (a + b) / 2
            dip = r * 0.86
            points = [(c + np.cos(a) * r, c + np.sin(a) * r), (c + np.cos(m) * dip, c + np.sin(m) * dip), (c + np.cos(b) * r, c + np.sin(b) * r)]
            for (x0, y0), (x1, y1) in zip(points[:-1], points[1:]):
                thread(x0, y0, x1, y1, 1.1 + 0.02 * k, 0.45 + 0.35 * rng.random())
    for _ in range(26):  # clots of dust
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(10, 120)
        dab(tone, c + np.cos(a) * r, c + np.sin(a) * r, rng.uniform(3, 9), rng.uniform(2, 5), a, rng.uniform(0.3, 0.7), rng, 0.6, alpha, wrap=False)
    return save("web.png", tone, tone, tone, alpha)


def tally():
    """Days counted in fives, scratched by a shaking hand. Repeats sideways."""
    rng = np.random.default_rng(62)
    size = 256
    tone, alpha = np.zeros((size, size)), np.zeros((size, size))
    rows, groups = 5, 5
    for j in range(rows):
        for i in range(groups):
            if rng.random() < 0.06:
                continue
            x0, y0 = (i + 0.12) * size / groups, (j + 0.16) * size / rows
            tall, gap = size / rows * 0.66, size / groups * 0.16
            for n in range(5):
                if n < 4:
                    ax, ay, bx, by = x0 + n * gap, y0 + rng.uniform(-3, 3), x0 + n * gap + rng.uniform(-3, 3), y0 + tall + rng.uniform(-5, 4)
                else:
                    ax, ay, bx, by = x0 - gap * 0.6, y0 + tall * 0.78, x0 + gap * 3.7, y0 + tall * 0.16
                value = rng.uniform(0.45, 1.0)
                for t in np.linspace(0, 1, 40):
                    x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                    dab(tone, x, y, 1.6, 1.6, 0, value, rng, 0.3, alpha)
    return save("tally.png", tone, tone, tone, alpha)


PAINTERS = [web, tally, dabs, clusters, flagstone, rock, masonry, shingle, planks, bark, fir_bough, leaf_clump, grass_tuft, fern, tooling]


def run(painter):
    return painter()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    wanted = [p for p in PAINTERS if len(sys.argv) < 2 or p.__name__ in sys.argv[1:]]
    with ProcessPoolExecutor(min(len(wanted), max(2, (os.cpu_count() or 4) - 2))) as pool:
        for name in pool.map(run, wanted):
            print("painted", name)
