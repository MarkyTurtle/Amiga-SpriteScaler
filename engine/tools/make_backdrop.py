#!/usr/bin/env python3
"""make_backdrop.py out.png: preview the backdrops. make_floor.py uses the functions.

Each makes a strip that repeats sideways, w x h, as an array of 0 to 3, and for each line the three colours 1, 2, 3. 0 is the
sky. A line's colours can be anything, so clouds at the top and mountains at the bottom each get three shades of their own.
"""
import sys
import numpy as np

def rgb(c): return np.array([c >> 8, c >> 4 & 15, c & 15], float)

def wave(rng, w, octaves):
    """A smooth line that repeats after w, about -1 to 1. octaves: (waves in w, size)."""
    x = np.arange(w) * 2 * np.pi / w
    return sum(a * np.sin(n * x + rng.uniform(0, 7)) for n, a in octaves)

def jagged(rng, w, peaks, rough):
    """A mountain skyline that repeats: straight lines between random peaks and valleys. 0 to 1."""
    at = np.sort((np.arange(peaks * 2) + rng.uniform(-0.3, 0.3, peaks * 2)) * w / (peaks * 2))
    high = np.where(np.arange(peaks * 2) % 2, rng.uniform(0.55, 1, peaks * 2), rng.uniform(0.05, 0.40, peaks * 2))
    line = np.interp(np.arange(w), np.r_[at - w, at, at + w], np.r_[high, high, high])
    steps = np.interp(np.arange(w), np.arange(0, w + 1, 4), np.r_[(r := rng.uniform(-1, 1, w // 4)), r[:1]])
    return np.clip(line + rough * steps, 0.02, 1)

def clouds(rng, img, lines, count):
    """Flat-bottomed heaps: 3 lit tops, 2 in shade below."""
    w = img.shape[1]; y, x = np.mgrid[0:img.shape[0], 0:w]
    for i in range(count):
        cx = (i + rng.uniform(0.1, 0.9)) * w / count; base = rng.uniform(lines * 0.55, lines - 1); size = rng.uniform(0.6, 1.2)
        for k in range(6):
            px = cx + rng.uniform(-26, 26) * size; r = rng.uniform(4, 9) * size * (1 - abs(px - cx) / (50 * size))
            d = (x - px + w / 2) % w - w / 2
            blob = (np.hypot(d / 1.7, y - base + r * 0.35) < r) & (y <= base)
            img[blob & (img == 0)] = 2
            img[blob & (np.hypot((d + 1.5) / 1.7, y - base + r * 0.35 + 2.2) < r)] = 3
    return img

def ridge(rng, img, height, snow, light=0.0):
    """Mountains standing on the last line: 2 where a face looks left to the light, 1 where it does not, 3 for snow."""
    h, w = img.shape; y, x = np.mgrid[0:h, 0:w]
    up = h - y - 0.5; solid = up < height
    lean = np.roll(height, -3) - np.roll(height, 3)
    gully = 2.5 * np.sin(x * 0.55 + up * 0.5 + 3 * np.sin(up * 0.21 + x * 2 * np.pi * 9 / w))
    lit = lean * 1.6 + gully * 0.8 + light > 0
    img[solid] = np.where(lit, 2, 1)[solid]
    img[solid & (up > snow + 1.8 * np.sin(x * 0.9) + 0.35 * (height.max() - height)) & (height - up < 9) & lit] = 3
    return img

def shades(h, haze, top, bottom, change, near=0.62):
    """The colours of each line: the clouds' down to a line, then the mountains', fading into the haze at their foot."""
    out = []
    for i in range(h):
        if i < change: out.append([rgb(c) for c in top]); continue
        t = ((i - change) / (h - 1 - change)) ** 1.6 * near
        out.append([rgb(c) * (1 - t) + haze * t for c in bottom])
    return out

def alps(w, h, haze):
    """For the racer: blue mountains with snow, and heaped clouds."""
    rng = np.random.default_rng(1982); img = clouds(rng, np.zeros((h, w), int), 17, 6)
    height = 5 + 25 * jagged(rng, w, 9, 0.05)
    return ridge(rng, img, height, 17), shades(h, haze, (0x9bd, 0xbce, 0xeff), (0x468, 0x68a, 0xeff), 17)

def crags(w, h, haze):
    """For the shooter: a low, broken range in violet, a long way off, with thin clouds."""
    rng = np.random.default_rng(1985); img = clouds(rng, np.zeros((h, w), int), 20, 5)
    height = 4 + 19 * jagged(rng, w, 13, 0.09) * (0.72 + 0.28 * wave(rng, w, [(2, 0.6), (3, 0.4)]))
    return ridge(rng, img, height, 12, 0.6), shades(h, haze, (0x8ac, 0xabd, 0xdef), (0x659, 0x98c, 0xccf), 21, 0.45)

BACKDROPS = {'alps': alps, 'crags': crags}

if __name__ == '__main__':
    from PIL import Image
    rows = []
    for name, make in BACKDROPS.items():
        img, colours = make(512, 48, rgb(0xbcb)); out = np.zeros((48, 512, 3))
        for i in range(48):
            table = np.array([rgb(0x59b)] + colours[i]); out[i] = np.round(table)[img[i]] * 17
        rows.append(out)
    Image.fromarray(np.vstack(rows).astype(np.uint8)).resize((1536, 288), 0).save(sys.argv[1])
