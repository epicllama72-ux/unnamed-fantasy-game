"""Seeded gradient noise on numpy arrays."""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

# numpy drops the interpreter lock inside its loops, so octaves really do run side by side.
# Two cores are left free to keep the machine responsive.
POOL = ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2))


def _layers(x, y, seed, octaves, lacunarity, shift):
    jobs, f = [], 1.0
    for i in range(octaves):
        jobs.append(POOL.submit(perlin, x * f + shift[0] * i, y * f + shift[1] * i, seed + i))
        f *= lacunarity
    return [job.result() for job in jobs]


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def perlin(x, y, seed, period=256):
    """Classic gradient noise, about -1..1. Tiles every `period` lattice units."""
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0.0, 2.0 * np.pi, (period, period)).astype(np.float32)
    gx, gy = np.cos(ang), np.sin(ang)
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)
    xi, yi = x0.astype(np.int64) % period, y0.astype(np.int64) % period
    x1, y1 = (xi + 1) % period, (yi + 1) % period
    u = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    v = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    def corner(ix, iy, dx, dy):
        return gx[iy, ix] * dx + gy[iy, ix] * dy

    a = corner(xi, yi, fx, fy) * (1 - u) + corner(x1, yi, fx - 1, fy) * u
    b = corner(xi, y1, fx, fy - 1) * (1 - u) + corner(x1, y1, fx - 1, fy - 1) * u
    return (a * (1 - v) + b * v) * 1.5


def fbm(x, y, seed, octaves=5, gain=0.5, lacunarity=2.0):
    total, amp, norm = 0.0, 1.0, 0.0
    for layer in _layers(x, y, seed, octaves, lacunarity, (17.3, -9.1)):
        total = total + amp * layer
        norm += amp
        amp *= gain
    return total / norm


def ridged(x, y, seed, octaves=6, gain=0.5, lacunarity=2.03):
    """Sharp-crested noise, 0..1, where each octave only roughens the ridges below it."""
    total, amp, norm, weight = 0.0, 1.0, 0.0, 1.0
    for layer in _layers(x, y, seed, octaves, lacunarity, (31.7, 5.9)):
        n = 1.0 - np.abs(layer)
        n = n * n * weight
        weight = np.clip(n * 1.8, 0.0, 1.0)
        total = total + amp * n
        norm += amp
        amp *= gain
    return total / norm


def box_blur(a, radius):
    """Three box blurs, which is close to a gaussian, with clamped edges."""
    out = a.astype(np.float64)
    size = 2 * radius + 1
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (radius + 1, radius)
            c = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
            n = out.shape[axis]
            hi = np.take(c, np.arange(size, size + n), axis=axis)
            lo = np.take(c, np.arange(0, n), axis=axis)
            out = (hi - lo) / size
    return out
