"""Tiny image reading/writing helpers (numpy only, so no Pillow install is needed)."""
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np


def write_png(path, array):
    """Write an HxW, HxWx3 or HxWx4 array. Floats are treated as 0..1, bytes as-is."""
    a = np.asarray(array)
    if a.dtype != np.uint8:
        a = (np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    color_type = {1: 0, 2: 4, 3: 2, 4: 6}[c]
    # "Up" filtering keeps smooth maps small without needing a slow per-row search.
    rows = a.reshape(h, w * c).astype(np.int16)
    up = rows.copy()
    up[1:] -= rows[:-1]
    raw = np.empty((h, w * c + 1), np.uint8)
    raw[:, 0] = 2
    raw[:, 1:] = (up & 0xFF).astype(np.uint8)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)))
        f.write(chunk(b"IEND", b""))


def read_png(path):
    """Read an 8-bit, non-interlaced PNG into an HxWxC uint8 array."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    pos, idat, w, h, depth, ctype, interlace = 8, [], 0, 0, 0, 0, 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif tag == b"IDAT":
            idat.append(body)
    if depth != 8 or interlace or ctype not in (0, 2, 4, 6):
        raise ValueError(f"{path}: only plain 8-bit grey/RGB(A) PNGs are supported")
    c = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = np.frombuffer(zlib.decompress(b"".join(idat)), np.uint8).reshape(h, w * c + 1)
    out = np.zeros((h, w * c), np.uint8)
    prev = np.zeros(w * c, np.int32)
    for y in range(h):
        kind, line = raw[y, 0], raw[y, 1:].astype(np.int32)
        if kind == 0:
            cur = line
        elif kind == 2:
            cur = (line + prev) & 0xFF
        else:
            cur = line.copy()
            for i in range(w * c):
                left = cur[i - c] if i >= c else 0
                upper = prev[i]
                ul = prev[i - c] if i >= c else 0
                if kind == 1:
                    pred = left
                elif kind == 3:
                    pred = (left + upper) >> 1
                else:
                    p = left + upper - ul
                    pa, pb, pc = abs(p - left), abs(p - upper), abs(p - ul)
                    pred = left if pa <= pb and pa <= pc else (upper if pb <= pc else ul)
                cur[i] = (cur[i] + pred) & 0xFF
        out[y] = cur
        prev = cur
    return out.reshape(h, w, c)


def write_exr_height(path, heights):
    """Write a single-channel 32-bit float OpenEXR (ZIP), which Godot imports natively."""
    a = np.asarray(heights, np.float32)
    h, w = a.shape

    def attr(name, kind, payload):
        return name.encode() + b"\0" + kind.encode() + b"\0" + struct.pack("<I", len(payload)) + payload

    header = struct.pack("<II", 20000630, 2)
    channels = b"Y\0" + struct.pack("<IBBBBII", 2, 0, 0, 0, 0, 1, 1) + b"\0"
    header += attr("channels", "chlist", channels)
    header += attr("compression", "compression", b"\x03")
    box = struct.pack("<iiii", 0, 0, w - 1, h - 1)
    header += attr("dataWindow", "box2i", box)
    header += attr("displayWindow", "box2i", box)
    header += attr("lineOrder", "lineOrder", b"\0")
    header += attr("pixelAspectRatio", "float", struct.pack("<f", 1.0))
    header += attr("screenWindowCenter", "v2f", struct.pack("<ff", 0.0, 0.0))
    header += attr("screenWindowWidth", "float", struct.pack("<f", 1.0))
    header += b"\0"

    def pack(y):
        raw = np.frombuffer(a[y:y + 16].astype("<f4").tobytes(), np.uint8)
        t = np.concatenate([raw[0::2], raw[1::2]]).astype(np.int32)
        d = t.copy()
        d[1:] = (t[1:] - t[:-1] + 128 + 256) & 0xFF
        packed = zlib.compress(d.astype(np.uint8).tobytes(), 6)
        return y, (packed if len(packed) < raw.size else raw.tobytes())

    with ThreadPoolExecutor() as pool:
        blocks = list(pool.map(pack, range(0, h, 16)))

    offset = len(header) + 8 * len(blocks)
    with open(path, "wb") as f:
        f.write(header)
        for _, packed in blocks:
            f.write(struct.pack("<Q", offset))
            offset += 8 + len(packed)
        for y, packed in blocks:
            f.write(struct.pack("<iI", y, len(packed)))
            f.write(packed)
