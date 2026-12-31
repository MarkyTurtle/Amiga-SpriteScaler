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

def mesas(w, h, haze):
    """Desert: flat-topped rock standing in haze, striped, under a few thin clouds."""
    rng = np.random.default_rng(1986); img = clouds(rng, np.zeros((h, w), int), 15, 3); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    height = 3 + 2 * wave(rng, w, [(3, 0.5), (7, 0.4)])
    for i in range(7):
        c, half, top = (i + rng.uniform(0.2, 0.8)) * w / 7, rng.uniform(9, 30), rng.uniform(13, 27); d = np.abs((np.arange(w) - c + w / 2) % w - w / 2)
        height = np.maximum(height, np.interp(d, [half, half + 3, half + 3 + top * 0.9], [top, top * 0.55, 0]) + (d < half) * np.round(0.8 * np.sin(np.arange(w) * 0.9)))
    solid = up < height; side = np.roll(height, 5) - height > 3; img[solid] = np.where((np.sin(up * 1.25 + 0.6 * np.sin(x * 0.05)) > 0.45) | side[None], 1, 2)[solid]
    img[solid & (height - up < 1.6)] = 3
    return img, shades(h, haze, (0xfc9, 0xfda, 0xfec), (0x954, 0xb75, 0xea7), 17, 0.55)

def peaks(w, h, haze):
    """Snow: sharp white peaks, close by."""
    rng = np.random.default_rng(1987); img = np.zeros((h, w), int); height = 9 + 36 * jagged(rng, w, 7, 0.07)
    return ridge(rng, img, height, 9), shades(h, haze, (0xcde, 0xdef, 0xfff), (0x57a, 0x9bd, 0xfff), 0, 0.5)

def skyline(w, h, haze):
    """The city at night: two rows of buildings, windows lit in the nearer one."""
    rng = np.random.default_rng(1989); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    for row, (shade, low, high) in enumerate(((2, 14, 40), (1, 7, 26))):
        at = 0
        while at < w:
            wide = int(min(rng.integers(9, 24), w - at)); wide = w - at if w - at - wide < 9 else wide; top = rng.uniform(low, high)
            m = (x >= at) & (x < at + wide) & (up < top); img[m] = shade
            if row == 1:
                seen = m & ((x - at) % 3 == 1) & (y % 3 == 1) & (up < top - 1.5) & (x < at + wide - 1); img[seen & (np.sin(x * 12.9 + y * 78.2) * 43758.5 % 1 > 0.62)] = 3
            elif rng.random() < 0.3: img[(x == at + wide // 2) & (up < top + 5)] = shade
            at += wide
    return img, [[rgb(c) for c in (0x113, 0x226, 0xfd7)]] * h

def volcanoes(w, h, haze):
    """One great cone on fire, others behind it, and a pall of smoke."""
    rng = np.random.default_rng(1990); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    height = 4 + 11 * jagged(rng, w, 11, 0.12)
    for c, top, half in ((130, 38, 7), (330, 25, 5), (455, 30, 6)):
        d = np.abs((np.arange(w) - c + w / 2) % w - w / 2); height = np.maximum(height, np.where(d < half, top - 2 + d * 0.3, top * np.exp(-(d - half) / 30)))
    solid = up < height; lean = np.roll(height, -3) - np.roll(height, 3); img[solid] = np.where(lean * 1.4 + 2 * np.sin(x * 0.5 + up * 0.4) > 0.6, 2, 1)[solid]
    for c, top in ((130, 38), (330, 25), (455, 30)):
        for k in (-1, 0, 1): img[solid & (np.abs(x - c - k * (top - up) * 0.55 - 1.5 * np.sin(up * 0.5 + k)) < 0.9) & (up > top * (0.35 + 0.15 * k * k))] = 3
        img[(np.abs(x - c) < 6) & (up > top - 3) & (up < top + 1) & (img == 0)] = 3
    return img, shades(h, haze, (0x311, 0x522, 0xfa3), (0x211, 0x422, 0xfa3), 0, 0.35)

def sea(w, h, haze):
    """The seaside: heaped clouds, an island or two, sails, and light on the water."""
    rng = np.random.default_rng(1992); img = clouds(rng, np.zeros((h, w), int), 18, 7); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 14
    for c, half, top in ((90, 44, 13), (128, 26, 8), (350, 58, 10), (318, 20, 15)):
        d = np.abs((x - c + w / 2) % w - w / 2); high = line + top * np.clip(1 - (d / half) ** 2, 0, 1) ** 0.8 + 0.9 * np.sin(x * 0.9) * (d < half); land = (up < high) & (up > line) & (d < half); img[land] = np.where((x - c + 1.5 * (up - line) + 3 * np.sin(up + x * 0.4)) % 9 < 4.5, 1, 2)[land]
    img[up < line] = 2; img[(up < line) & ((np.sin(x * 2 * np.pi * 23 / w + up * 2.1) + np.sin(x * 2 * np.pi * 41 / w - up * 1.3)) > 1.25)] = 3
    for c, tall in ((200, 11), (226, 8), (455, 10), (490, 7), (20, 8)):
        sail = (up > line - 1) & (up < line + tall) & (x >= c) & (x - c < (line + tall - up) * 0.62) | (up > line) & (up < line + tall - 2) & (x < c - 1) & (c - 1 - x < (line + tall - 2 - up) * 0.4); img[sail] = 3
        img[(up < line) & (up > line - 2.5) & (np.abs(x - c - 1) < 5)] = 1
    out = []
    for i in range(h):
        if i < 20: out.append([rgb(c) for c in (0xace, 0xcdf, 0xfff)])
        elif i < h - line: out.append([rgb(c) for c in (0x374, 0x596, 0xfff)])
        else: t = (i - h + line) / line; out.append([rgb(0x027) , rgb(0x07b) * (1 - t) + rgb(0x3bc) * t, rgb(0xaef)])
    return img, out

def sunset(w, h, haze):
    """The same sea at dusk, with the sun half under."""
    img, _ = sea(w, h, haze); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 14
    for c in (256,):
        img[(np.hypot(x - c, up - line) < 13) & (up > line)] = 3; shine = (up < line) & (np.abs(x - c) < 5 + (line - up) * 1.1) & ((y + (x // 7) % 2) % 2 == 0); img[(up < line) & (np.abs(x - c) < 40)] = 2; img[shine] = 3
    out = []
    for i in range(h):
        if i < 20: out.append([rgb(c) for c in (0x524, 0x735, 0xc64)])
        elif i < h - line: t = (i - 20) / (h - line - 20); out.append([rgb(0x213), rgb(0x324), rgb(0xfc4) * (1 - t) + rgb(0xf84) * t])
        else: out.append([rgb(0x113), rgb(0x325), rgb(0xe84)])
    return img, out

def dusk(w, h, haze):
    """Twilight: a great moon behind bare hills, bats, and strips of cloud."""
    rng = np.random.default_rng(1994); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    for c in (150,):
        moon = np.hypot(x - c, up - 32) < 14; img[moon] = 3
        for a, b, r in ((-5, 4, 3.2), (4, -2, 2.4), (-1, -7, 2.0), (6, 7, 1.6)): img[np.hypot(x - c - a, up - 32 - b) < r] = 2
    for i in range(5): c, v = (i + rng.uniform(0.2, 0.8)) * w / 5, rng.uniform(26, 42); d = np.abs((x - c + w / 2) % w - w / 2); img[(np.abs(up - v - 0.8 * np.sin(x * 0.2)) < 1.6 * (1 - d / 34)) & (d < 34)] = 2
    far = 9 + 4 * wave(rng, w, [(3, 0.7), (7, 0.4)]); near = 5 + 2.5 * wave(rng, w, [(4, 0.7), (9, 0.5)]); img[up < far] = 2
    for i in range(26):
        c = int(rng.uniform(0, w)); tall = rng.uniform(5, 12)                       # leafless trees along the near hills
        for q in range(int(tall)):
            img[int(h - 1 - near[c] - q), c] = 1
            if q > tall * 0.4:
                for s in (-1, 1): img[int(h - 1 - near[c] - q), (c + s * int((q - tall * 0.4) * 0.8 + (i % 3 == 0))) % w] = 1
    img[up < near] = 1
    for c, v in ((60, 38), (74, 33), (185, 41), (205, 36), (330, 35), (420, 40)):
        for d in range(-4, 5): img[int(h - v + (abs(abs(d) - 2) * 0.8)), (c + d) % w] = 1
    return img, [[rgb(c) for c in (0x203, 0x536, 0xfe9)]] * h

def valleys(w, h, haze):
    """Wales: broad, bare mountains, one behind another, with their tops in the rain clouds."""
    rng = np.random.default_rng(2004); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    far = 24 + 13 * wave(rng, w, [(2, 0.6), (3, 0.5), (7, 0.25), (17, 0.08)]); near = 9 + 9 * wave(rng, w, [(3, 0.7), (5, 0.4), (11, 0.12)])
    img[up < far] = 2; img[up < near] = 1; img[(up < near) & (np.abs((x * 0.7 + up * 3 + 4 * np.sin(x * 0.12)) % 23 - 11) < 0.8) & (up < near - 2)] = 2     # walls up the slopes
    low = 31 + 4 * wave(rng, w, [(3, 0.6), (8, 0.5), (19, 0.3)]) + 1.5 * np.sin(x * 0.35) * np.sin(x * 0.11); img[up > low] = 3; img[(up > low + 5 + 3 * np.sin(x * 0.07)) & (np.sin(x * 0.045 + up * 0.5) > 0.35)] = 0
    img[(np.abs(up - 17 - 2 * np.sin(x * 0.05)) < 1.2) & (np.sin(x * 2 * np.pi * 5 / w) > 0.45)] = 3                 # and a strip of mist in the valley
    return img, shades(h, haze, (0x354, 0x576, 0xabb), (0x354, 0x576, 0xabb), 0, 0.5)

def fuji(w, h, haze):
    """Japan: one great cone with snow on it, wooded hills in front, and strips of mist."""
    rng = np.random.default_rng(2020); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; high = np.zeros(w)
    for c, top, wide in ((190, 45, 46), (440, 20, 40)):
        d = np.abs((np.arange(w) - c + w / 2) % w - w / 2); high = np.maximum(high, np.where(d < 5, top - 0.6 * (d % 3), top * np.exp(-np.maximum(d - 5, 0) / wide)))
    solid = up < high; img[solid] = 2; snow = 29 + 4.5 * np.sin(x * 0.55) + 2.5 * np.sin(x * 1.3 + 1); img[solid & (up > snow)] = 3; img[solid & (up > snow) & (x > 193) & (np.sin(x * 0.9 + up * 0.5) > 0.1) & (x < 260)] = 2
    near = 7 + 4.5 * wave(rng, w, [(3, 0.6), (5, 0.5), (11, 0.3)]) + 0.9 * np.abs(np.sin(np.arange(w) * 0.8)); img[up < near] = 1
    for v, s, k in ((15, 0.0, 3), (22, 2.0, 2), (31, 4.0, 2)): img[(np.abs(up - v - 0.8 * np.sin(x * 0.09)) < 1.1) & (np.sin(x * 2 * np.pi * k / w + s) > 0.35)] = 3
    return img, shades(h, haze, (0x79c, 0x79c, 0xfff), (0x475, 0x68b, 0xfff), 20, 0.6)

def horn(w, h, haze):
    """The Alps: a steep, leaning pyramid of rock above glaciers, and others behind it."""
    rng = np.random.default_rng(1865); x = np.arange(w); height = 7 + 20 * jagged(rng, w, 10, 0.08)
    for c, top, left, right in ((150, 47, 1.15, 0.80), (395, 37, 0.8, 1.1)):
        d = (x - c + w / 2) % w - w / 2; height = np.maximum(height, top + np.where(d < 0, d * left, -d * right) + 1.6 * np.sin(x * 0.7) * (np.abs(d) > 3) + np.where((d > 3) & (d < 9), 2.5, 0))
    img = ridge(rng, np.zeros((h, w), int), height, 15); y = np.mgrid[0:h, 0:w][0]; up = h - y - 0.5; low = 6 + 3 * wave(rng, w, [(4, 0.7), (9, 0.5)]) + 1.2 * (x % 5 < 2); img[up < low] = 1
    out = shades(h, haze, (0x468, 0x79b, 0xfff), (0x468, 0x79b, 0xfff), 0, 0.4)
    for i in range(h - 9, h): out[i][0] = rgb(0x254) * 0.75 + haze * 0.25
    return img, out

def pyramids(w, h, haze):
    """Egypt: great pyramids among dunes."""
    rng = np.random.default_rng(1922); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; far = 8 + 3.5 * wave(rng, w, [(2, 0.6), (5, 0.5)]); img[up < far] = 1
    for c, top in ((118, 29), (160, 38), (214, 24), (402, 33), (440, 20)):
        d = (x - c + w / 2) % w - w / 2; solid = (np.abs(d) < (top - up) * 1.25) & (up < top); img[solid] = np.where(d < 0.18 * (top - up), 3, 1)[solid]; img[solid & (y % 4 == 0) & (d < 0.18 * (top - up))] = 2
    near = 4.5 + 3 * wave(rng, w, [(3, 0.7), (7, 0.4)]); lit = np.roll(near, -5) > near; img[(up < near)] = np.where(lit, 3, 2)[None].repeat(h, 0)[up < near]
    return img, shades(h, haze, (0xa73, 0xc95, 0xeb7), (0x853, 0xb85, 0xfd9), 0, 0.45)

def fjord(w, h, haze):
    """Norway at night: curtains of green light over snowy mountains, and water."""
    rng = np.random.default_rng(1905); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 6
    for base, high, k, s in ((25, 21, 2, 0.4), (19, 17, 3, 2.6)):         # each hangs in folds: bright below, and thinner and thinner upwards
        foot = base + 5 * np.sin(x * 2 * np.pi * k / w + s) + 2.2 * np.sin(x * 2 * np.pi * (k + 4) / w); there = np.clip((np.sin(x * 2 * np.pi * (k - 1) / w + s) + 0.55) / 0.9, 0, 1); there = there * there * (3 - 2 * there); on = there > 0.04; t = (up - foot) / (high * (0.25 + 0.75 * there)); t = np.where(there < 0.75, np.maximum(t, np.where(t > 0, 0.79 - there, t)), t);          # towards its ends it is lower, and thinner
        fold = 0.75 + 0.25 * np.sin(x * 2 * np.pi * 16 / w + 3 * np.sin(x * 2 * np.pi * 2 / w))
        thin = np.where(t < 0.3, True, np.where(t < 0.55, (x + y) % 2 == 0, np.where(t < 0.8, (x % 2 == 0) & (y % 2 == 0), (x % 4 == y % 4) & (x % 2 == 0)))); m = on & (t > 0) & (t < fold) & thin; img[m] = np.where(t < 0.12, 3, 2)[m]
    for i in range(46): img[int(rng.integers(0, 20)), int(rng.integers(0, w))] = 3
    height = line + 3 + 15 * jagged(rng, w, 8, 0.07); solid = (up < height) & (up > line); img[solid] = 1; img[solid & (height - up < 1.2 + 2.4 * (np.sin(x * 0.9) > 0.2)) & (up > 12)] = 3; img[up <= line] = 1; img[(up < line - 0.5) & (np.sin(x * 2 * np.pi * 31 / w + up * 2.1) > 0.82)] = 2
    return img, [[rgb(c) for c in ((0x012, 0x176, 0x5e9) if i < h - 14 else (0x012, 0x154, 0x9cc))] for i in range(h)]

def canopy(w, h, haze):
    """The jungle: one wooded ridge behind another in the mist, and a fall of water."""
    rng = np.random.default_rng(1911); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; tufts = lambda n: 1.8 * np.abs(np.sin(np.arange(w) * 2 * np.pi * n / w))
    far = 27 + 9 * wave(rng, w, [(2, 0.6), (3, 0.4), (7, 0.2)]) + tufts(40); near = 13 + 6 * wave(rng, w, [(3, 0.6), (5, 0.5)]) + tufts(28); img[up < far] = 2; img[(up < far) & (np.sin(x * 0.7 + 2 * np.sin(up * 0.6)) + np.sin(up * 1.1) > 1.25)] = 1
    for c in (140, 392): img[(np.abs(x - c - np.sin(up * 0.5)) < 2.6) & (up < far - 3)] = 3
    for v in (17, 24): img[(np.abs(up - v - 1.2 * np.sin(x * 0.05 + v)) < 0.9) & (np.sin(x * 2 * np.pi * 3 / w + v) > 0.4)] = 3
    img[up < near] = 1; return img, shades(h, haze, (0x142, 0x375, 0xcec), (0x142, 0x375, 0xcec), 0, 0.5)

def thames(w, h, haze):
    """London at dusk: a dome, spires, a clock tower and a great wheel."""
    rng = np.random.default_rng(1666); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; at = 0
    while at < w: wide = int(min(rng.integers(8, 20), w - at)); top = rng.uniform(7, 15); img[(x >= at) & (x < at + wide) & (up < top)] = 2; at += wide
    for c in (110,): img[(np.hypot(x - c, up - 17) < 9) & (up > 16) | (np.abs(x - c) < 11) & (up < 17) | (np.abs(x - c) < 1.5) & (up < 32) | (np.abs(x - c) < 3) & (up < 28)] = 1
    for c in (232,): img[(np.abs(x - c) < 4) & (up < 34) | (np.abs(x - c) < (42 - up) * 0.5) & (up >= 34) & (up < 42)] = 1; img[np.hypot(x - c, up - 30) < 2.6] = 3
    for c in (330, 352): img[(np.abs(x - c) < 5) & (up < 24) | (np.abs(x - c) < (32 - up) * 0.6) & (up >= 24)] = 1
    img[(x > 330) & (x < 352) & (np.abs(up - 20) < 1.2)] = 1; r = np.hypot(x - 442, up - 20); img[(np.abs(r - 15) < 0.9) | (r < 15) & (np.abs(np.sin(4 * np.arctan2(up - 20, x - 442))) < 0.09)] = 1
    at = 0
    while at < w: wide = int(min(rng.integers(10, 26), w - at)); top = rng.uniform(4, 9); m = (x >= at) & (x < at + wide) & (up < top); img[m] = 1; img[m & ((x - at) % 4 == 2) & (y % 4 == 1) & (np.sin(x * 12.9 + y * 78.2) * 43758.5 % 1 > 0.45)] = 3; at += wide
    return img, [[rgb(0x223), rgb(0x446) * (1 - i / h * 0.4) + rgb(0x857) * i / h * 0.4, rgb(0xfd7)] for i in range(h)]

def foliage(w, h, haze):
    """New England in October: low hills in every colour that leaves can have."""
    rng = np.random.default_rng(1620); img = clouds(rng, np.zeros((h, w), int), 15, 4); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; tufts = lambda n: 1.5 * np.abs(np.sin(np.arange(w) * 2 * np.pi * n / w))
    far = 19 + 7 * wave(rng, w, [(2, 0.6), (3, 0.5)]) + tufts(38); near = 10 + 4.5 * wave(rng, w, [(3, 0.6), (5, 0.5)]) + tufts(26); patch = np.sin(x * 0.31 + 2.2 * np.sin(up * 0.35 + x * 0.05)) + 0.7 * np.sin(x * 0.83 + up * 0.9)
    m = up < far; img[m] = np.where(patch > 0.5, 3, np.where(patch < -0.7, 1, 2))[m]; m = up < near; img[m] = np.where(patch > 0.9, 3, np.where(patch < 0.1, 1, 2))[m]
    return img, shades(h, haze, (0xace, 0xcdf, 0xfff), (0x743, 0xb53, 0xe94), 19, 0.6)

def rome(w, h, haze):
    """Rome: a great dome, bell towers, pines like umbrellas, and what is left of an aqueduct."""
    rng = np.random.default_rng(753); img = clouds(rng, np.zeros((h, w), int), 16, 5); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; hill = 9 + 5 * wave(rng, w, [(2, 0.7), (3, 0.5), (7, 0.2)]); img[up < hill] = 2; at = 0
    while at < w: wide = int(min(rng.integers(7, 16), w - at)); top = hill[at] + rng.uniform(1, 7); m = (x >= at) & (x < at + wide) & (up < top) & (up > 3); img[m] = np.where((x - at) < wide * 0.6, 3, 2)[m]; img[m & (up > top - 1.6)] = 1; img[m & ((x - at) % 4 == 2) & (y % 4 == 1) & (up < top - 3)] = 1; at += wide + int(rng.integers(0, 9))
    for c, r in ((120, 12), (372, 8)):
        img[(np.abs(x - c) < r * 1.2) & (up < 18)] = 3; img[(np.abs(x - c) < r * 1.2) & (up < 18) & (x % 4 == 0)] = 2; d = np.hypot(x - c, (up - 18) * 0.86); img[(d < r) & (up >= 18)] = np.where(x < c + r * 0.2, 3, 2)[(d < r) & (up >= 18)]; img[(np.abs(d - r) < 0.8) & (up >= 18)] = 1; img[(np.abs(x - c) < 2) & (up > 17 + r) & (up < 23 + r)] = 2; img[(np.abs(x - c) < 0.7) & (up > 22 + r) & (up < 26 + r)] = 1
    for c, tall in ((168, 31), (300, 27), (470, 30)): m = (np.abs(x - c) < 3) & (up < tall); img[m] = np.where(x < c + 1, 3, 1)[m]; img[m & (y % 6 == 0)] = 1; img[(np.abs(x - c) < (tall + 5 - up) * 0.7) & (up >= tall) & (up < tall + 5)] = 1
    m = (x > 196) & (x < 280) & (up < 21); img[m] = 3; img[m & (up > 19.6)] = 2
    for low, tall in ((1, 8.5), (11, 7)): a = np.abs((x - 196) % 9 - 4); img[m & (up > low) & (up < low + tall - a ** 2 * 0.16) & (a < 3.4)] = 1
    for c, tall in ((36, 23), (54, 19), (70, 25), (330, 22), (416, 25), (434, 20), (500, 24)): img[(np.abs(x - c) < 1) & (up < tall)] = 1; img[((x - c) / 10) ** 2 + ((up - tall) / 3.4) ** 2 < 1] = 1
    img[up < 3 + 1.5 * np.abs(np.sin(x * 0.21))] = 1; return img, shades(h, haze, (0xace, 0xcdf, 0xfff), (0x464, 0xb85, 0xfd9), 17, 0.7)

def canyon(w, h, haze):
    """Red cliffs with flat tops, one behind another."""
    rng = np.random.default_rng(1812); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    def across(c): return (x - c + w / 2) % w - w / 2                  # it repeats
    for layer, (c, floor, count, least, most, wide) in enumerate(((3, 17, 7, 14, 27, 34), (2, 11, 6, 9, 25, 40))):
        at = (np.arange(count) + rng.uniform(-0.25, 0.25, count) + 0.5 * layer) * w / count; ground = floor + 2.2 * wave(rng, w, [(3, 0.6), (8, 0.4)])
        m = up < ground; img[m] = c; img[m & (np.abs(up - ground + 5) < 0.6)] = c - 1
        for q in rng.permutation(count):                                 # cliffs with flat tops: steep above, and rubble at their feet
            high = rng.uniform(least, most) + floor; half = wide * rng.uniform(0.55, 1.0); d = across(at[q]); notch = 1.6 * np.sin(up * 1.7 + q) + 1.2 * np.sin(up * 0.6 + q * 2); foot = floor + (high - floor) * 0.36
            edge = half + np.where(up < foot, (foot - up) * 1.7, 0) + np.where(up >= foot, notch, 0) - np.where(up > high - 5, 4, 0); m = (np.abs(d) < edge) & (up < high)
            img[m] = c; shade = m & (d > edge * 0.30 + 5 * np.sin(up * 0.45 + q)); img[shade] = c - 1                           # the sun is on the left
            for v in (high - 5.5, high - 10, foot + 1): img[m & (np.abs(up - v) < 0.6)] = max(1, c - 1)
            img[m & (up > foot) & ~shade & (np.abs((d + 200 + 2 * np.sin(up * 0.5)) % 13 - 6) < 0.7) & (np.sin(up * 0.8 + d * 0.3 + q) > -0.2)] = c - 1            # clefts
            if c == 2: img[m & (up > high - 1.2)] = 3
    near = 7 + 3.0 * wave(rng, w, [(2, 0.5), (5, 0.5), (11, 0.25)]); img[up < near] = 1; img[(np.abs(up - near + 1.6) < 0.6) & (np.sin(x * 2 * np.pi * 19 / w) > 0.2)] = 2
    return img, shades(h, haze, (0x733, 0xb54, 0xe96), (0x522, 0x944, 0xd85), 26, 0.45)

def agra(w, h, haze):
    """Towers and domes along a river, in the mist of the morning."""
    rng = np.random.default_rng(1632); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; far = 13 + 6 * wave(rng, w, [(3, 0.6), (7, 0.4), (19, 0.2)]) + 1.5 * np.abs(np.sin(np.arange(w) * 2 * np.pi * 30 / w)); img[up < far] = 3
    def dome(c, r, base, k): a = np.abs(x - c); img[(a < r * 1.1) & (up < base)] = k; img[((a / r) ** 2 + ((up - base - r * 0.4) / (r * 0.95)) ** 2 < 1) & (up > base)] = k; img[(a < (base + r * 2.1 - up) * 0.4) & (up > base + r) & (up < base + r * 2.1)] = k
    for c, r, base in ((60, 9, 14), (200, 13, 16), (344, 8, 15), (452, 11, 14)):
        dome(c, r, base, 2); img[(np.abs(x - c) < r * 2.3) & (up < base - 1)] = 2
        for s in (-1, 1): dome(c + s * int(r * 1.8), r * 0.36, base, 2); img[(np.abs(x - c - s * int(r * 2.9)) < 1.6) & (up < base + r * 1.5)] = 2; img[np.hypot(x - c - s * int(r * 2.9), up - base - r * 1.5) < 2.2] = 2
        a = np.abs(x - c); img[(a < r * 0.4) & (up < base - 3 - a * 0.5)] = 1; img[(np.abs(a - r * 1.1) < 1.6) & (up < base - 5)] = 1
    for c, tall in ((20, 21), (116, 25), (130, 20), (278, 24), (292, 19), (400, 23), (500, 26)):
        img[(np.abs(x - c - np.sin(up * 0.12) * 1.5) < 0.9) & (up < tall)] = 1
        for b in np.linspace(0.1, 3.04, 8): t = (x - c) * np.cos(b) + (up - tall) * np.sin(b) + 0; q = np.abs(-(x - c) * np.sin(b) + (up - tall) * np.cos(b) + t * t * 0.03 * np.sign(np.cos(b))); img[(t > 0) & (t < 9) & (q < 0.9)] = 1
    img[up < 4 + 1.6 * np.abs(np.sin(x * 0.19)) + np.abs(np.sin(x * 0.43))] = 1; img[(np.abs(up - 11 - 1.5 * np.sin(x * 0.06)) < 1.0) & (np.sin(x * 2 * np.pi * 7 / w) > 0.3)] = 3
    return img, shades(h, haze, (0x465, 0xa78, 0xfcb), (0x354, 0x967, 0xeba), 0, 0.5)

def pier(w, h, haze):
    """The seaside, with a pier: a big wheel, a roller coaster and a helter-skelter."""
    img, out = sea(w, h, haze); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 14; deck = (x > 150) & (x < 430)
    img[(up > 9) & (up < 33) & (x > 130) & (x < 440) & (img == 3) & (up > line)] = 0; img[deck & (up > line) & (up < line + 2.5)] = 3; img[deck & (up <= line) & (up > 5) & (x % 9 < 1.5)] = 1; img[deck & (np.abs(up - line) < 0.6)] = 1
    r = np.hypot(x - 200, up - 32); a = np.arctan2(up - 32, x - 200); img[(np.abs(r - 14) < 1) | (r < 14) & (np.abs(np.sin(4 * a)) < 0.10)] = 1; img[(np.abs(r - 14.4) < 1.8) & (np.abs(np.sin(6 * a)) < 0.16)] = 3; img[(np.abs(np.abs(x - 200) - (32 - up) * 0.42) < 1) & (up < 32) & (up > line)] = 1
    top = 24 + 9 * np.sin((x - 250) * 0.13) + 4 * np.sin((x - 250) * 0.071); m = (x > 248) & (x < 372); img[m & (np.abs(up - top) < 1.2)] = 3; img[m & (up < top - 1) & (up > line + 2) & ((x % 6 == 0) | ((x + y) % 12 == 0))] = 1
    m = (np.abs(x - 396) < 6 - (up - line) * 0.12) & (up > line) & (up < line + 24); img[m] = np.where((x + 2 * y) % 8 < 4, 3, 1)[m]; img[(np.abs(x - 396) < (line + 30 - up) * 0.8) & (up >= line + 24) & (up < line + 30)] = 1
    for c in (168, 420): m = (np.abs(x - c) < 7) & (up > line + 2) & (up < line + 8); img[m] = 3; img[m & (x % 4 < 2) & (up > line + 5)] = 1
    return img, [[rgb(0x336), c[1], c[2]] if i < h - line else c for i, c in enumerate(out)]

def water(out, h, line, dark, far, near, light):
    """The colours of the lines of a sea below up = line."""
    for i in range(h - line, h): t = (i - h + line) / line; out[i] = [rgb(dark), rgb(far) * (1 - t) + rgb(near) * t, rgb(light)]
    return out
def glitter(img, up, x, w, line): img[up < line] = 2; img[(up < line) & ((np.sin(x * 2 * np.pi * 23 / w + up * 2.1) + np.sin(x * 2 * np.pi * 41 / w - up * 1.3)) > 1.25)] = 3

def lagoon(w, h, haze):
    """Towers and domes across the water, on an evening in winter."""
    rng = np.random.default_rng(1494); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 10; glitter(img, up, x, w, line); at = 0
    while at < w: wide = int(min(rng.integers(7, 17), w - at)); top = line + rng.uniform(4, 11); m = (x >= at) & (x < at + wide) & (up > line) & (up < top); img[m] = 2; img[m & (up > top - 1.4)] = 3; img[m & ((x - at) % 4 == 2) & (y % 4 == 1)] = 1; at += wide
    def dome(c, r, base): img[(np.abs(x - c) < r) & (up > line) & (up < base)] = 1; img[(((x - c) / r) ** 2 + ((up - base) / (r * 1.1)) ** 2 < 1) & (up >= base)] = 1; img[(np.abs(x - c) < 0.9) & (up < base + r * 1.7) & (up > base)] = 1
    def tower(c, r, tall): img[(np.abs(x - c) < r) & (up > line) & (up < tall)] = 1; img[(np.abs(x - c) < (tall + r * 3 - up) * 0.36) & (up >= tall)] = 1; img[(np.abs(np.abs(x - c) - r * 0.45) < 0.8) & (up > tall - 5) & (up < tall - 1.5)] = 3
    dome(120, 14, 22); dome(98, 7, 20); dome(142, 7, 20); tower(168, 4, 34); dome(330, 10, 20); tower(352, 3, 28); tower(420, 3.4, 30); tower(30, 2.6, 26); tower(250, 2.6, 25)
    for c in (60, 210, 290, 470): img[(np.abs(up - line + 1.5 - np.abs(x - c) * 0.12) < 0.8) & (np.abs(x - c) < 11)] = 1; img[(np.abs(x - c - 6) < 0.8) & (up > line - 2) & (up < line + 5)] = 1
    return img, water(shades(h, haze, (0xa9b, 0xc99, 0xfcb), (0x546, 0xa77, 0xec9), 0, 0.45), h, line, 0x254, 0x588, 0x9bb, 0xfdc)
def harbour(w, h, haze):
    """Houses all the way up the mountain, and boats that nobody needs."""
    rng = np.random.default_rng(1929); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 9; hill = 22 + 13 * jagged(rng, w, 5, 0.04) + 3 * wave(rng, w, [(2, 0.6)]); img[up < hill] = 1; glitter(img, up, x, w, line)
    for k in range(190):
        c = int(rng.integers(0, w)); base = line + rng.uniform(0, 1) ** 1.4 * max(1, hill[c] - line - 9); wide, tall = int(rng.integers(4, 10)), rng.uniform(4, 10) * (1.25 - 0.5 * (base - line) / 24); d = (x - c) % w; m = (d < wide) & (up > base) & (up < base + tall); img[m] = 3; img[m & (d >= wide - 2)] = 2; img[m & (d % 3 == 1) & (y % 3 == 1) & (up < base + tall - 1)] = 2
    for c in range(14, w, 23): n = c * 7 % 5; img[(np.abs(x - c) < 5 + n) & (up > line - 3) & (up < line - 0.5 + (n > 2) * 2)] = 3; img[(np.abs(x - c - 1) < 0.6) & (up > line) & (up < line + 7 + n)] = 1
    return img, water(shades(h, haze, (0x486, 0xc97, 0xfed), (0x486, 0xc97, 0xfed), 0, 0.35), h, line, 0x137, 0x07b, 0x3bd, 0xeff)
def heaped(img, x, w, c, base, size, seed):
    """One great cloud with a flat foot: lit from the left, in shade below and to the right."""
    rng = np.random.default_rng(seed); y = np.arange(img.shape[0])[:, None] + 0.5; d = (x - c + w / 2) % w - w / 2; lit = np.zeros(img.shape, bool); all_ = lit.copy()
    for k in range(13):
        a = rng.uniform(-1, 1); px = a * 40 * size; r = (4 + 9 * (1 - a * a) * rng.uniform(0.6, 1)) * size; py = base - r * 0.55 - (1 - a * a) * rng.uniform(0, 9) * size; all_ |= np.hypot((d - px) / 1.25, y - py) < r; lit |= np.hypot((d - px + 0.32 * r) / 1.25, y - py + 0.34 * r) < r * 0.86
    all_ &= y < base; m = all_ & (img == 0); img[m] = np.where(lit & (y < base - 2.2 * size), 3, 2)[m]
def tropics(w, h, haze):
    """An island with a volcano that is asleep, two more behind it, great clouds, and the sun on the water."""
    img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 9
    for c, half, top, sharp in ((262, 74, 9, 1.0), (470, 52, 12, 1.3), (128, 92, 27, 2.1)):
        d = (x - c + w / 2) % w - w / 2; a = np.abs(d) / half; high = line + top * np.clip(1 - a, 0, 1) ** sharp * 1.12 + (2.0 * np.sin(x * 0.21) + 1.2 * np.sin(x * 0.53 + 1)) * np.clip(1 - a, 0, 1) * 1.2
        if top > 20: high = np.minimum(high, line + top * 0.88 + np.abs(d) * 0.22)
        land = (up < high) & (up > line) & (a < 1); fold = np.sin(d * 0.24 + np.sign(d) * (high - up) * 0.16 + 1.2 * np.sin(up * 0.3 + d * 0.06)); img[land] = np.where(fold - d / half * 0.9 > 0.1, 2, 1)[land]; img[land & (up < line + 1.2)] = 3
    for c, base, size, seed in ((22, 27, 0.95, 3), (232, 32, 1.15, 8), (320, 27, 0.7, 5), (402, 30, 1.05, 11), (490, 24, 0.5, 14)): heaped(img, x, w, c, base, size, seed)
    glitter(img, up, x, w, line); sun = (up < line) & (np.abs((x - 330 + w / 2) % w - w / 2) < 9 + (line - up) * 2.4) & (np.sin(x * 1.9 + up * 5.3) + np.sin(x * 0.83 - up * 3.1) > 0.1); img[sun] = 3
    for c, tall in ((236, 9), (300, 7), (432, 10), (16, 7)):
        sail = (up > line - 1) & (up < line + tall) & (x >= c) & (x - c < (line + tall - up) * 0.6) | (up > line) & (up < line + tall - 2) & (x < c - 1) & (c - 1 - x < (line + tall - 2 - up) * 0.4); img[sail] = 3; img[(up < line) & (up > line - 2.5) & (np.abs(x - c - 1) < 5)] = 1
    out = []
    for i in range(h): t = i / (h - line); out.append([rgb(0x377) * (1 - t) + rgb(0x4a6) * t, rgb(0x9ce) * (1 - t) + rgb(0x7d9) * t, rgb(0xfff)])
    return img, water(out, h, line, 0x048, 0x08c, 0x3cd, 0xdff)
def dales(w, h, haze):
    """Fields and hedges over hills, snow behind them, a village with its church, and two balloons."""
    img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; u = x * 2 * np.pi / w
    for c, base, size, seed in ((66, 20, 0.8, 4), (184, 24, 1.0, 9), (330, 21, 0.85, 6), (444, 16, 0.65, 12)): heaped(img, x, w, c, base, size, seed)
    for c, half, top in ((40, 46, 36), (96, 40, 31), (236, 52, 39), (296, 42, 32), (400, 50, 37), (470, 44, 33)):
        d = (x - c + w / 2) % w - w / 2; high = top - np.abs(d) * 0.62 + 1.6 * np.sin(x * 0.9) + 1.2 * np.sin(x * 0.37); m = (up < high) & (up > 12) & (np.abs(d) < half); edge = d + 4 * np.sin(up * 0.7); img[m] = np.where(edge < 0, 2, 1)[m]; img[m & (up > 27 + 2.2 * np.sin(x * 0.8)) & (edge < 3)] = 3
    far = 15 + 2.6 * np.sin(3 * u + 1) + 1.8 * np.sin(7 * u); near = 9 + 2.4 * np.sin(4 * u) + 1.6 * np.sin(9 * u + 2)
    m = up < far; img[m] = np.where((np.floor((x + up * 2.2) / 17) + np.floor(up / 3.4)) % 3 == 0, 3, 2)[m]; img[m & (((x + up * 2.2) % 17 < 1.6) | (up > far - 1))] = 1
    m = up < near; img[m] = np.where((np.floor((x - up * 2.6) / 27) + np.floor(up / 4.4)) % 3 == 1, 3, 2)[m]; img[m & (((x - up * 2.6) % 27 < 2) | (up > near - 1.1))] = 1
    for c in (150, 158, 171, 180, 189, 352, 361, 372): b = near[0, c] - 0.5; e = x - c; img[(e >= 0) & (e < 6) & (up > b) & (up < b + 3.4)] = 3; img[(np.abs(e - 2.5) < 4.4 - (up - b - 3.2)) & (up >= b + 3.2) & (up < b + 6)] = 1
    b = near[0, 165]; img[(np.abs(x - 166) < 2.1) & (up > b) & (up < b + 8)] = 3; img[(np.abs(x - 166) < (b + 15 - up) * 0.36) & (up >= b + 8) & (up < b + 15)] = 1
    out = []
    for i in range(h):
        if i < h - 18: t = i / (h - 18); out.append([rgb(0x79c) * (1 - t) + rgb(0x8bd) * t, rgb(0xbdf) * (1 - t) + rgb(0xace) * t, rgb(0xfff)])
        else: t = (i - h + 18) / 18; out.append([rgb(0x386) * (1 - t) + rgb(0x483) * t, rgb(0x7c8) * (1 - t) + rgb(0x8d4) * t, rgb(0xcd8) * (1 - t) + rgb(0xee6) * t])
    return img, out
def aegean(w, h, haze):
    """Islands, white villages on their cliffs, and a temple that has seen it all."""
    rng = np.random.default_rng(432); img = clouds(rng, np.zeros((h, w), int), 12, 2); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 10
    for c, half, top, white in ((70, 62, 24, 1), (226, 40, 13, 0), (352, 70, 19, 2), (478, 30, 11, 0)):
        d = np.abs((x - c + w / 2) % w - w / 2); high = line + top * np.clip(1 - (d / half) ** 2.6, 0, 1) ** 0.7 + 1.1 * np.sin(x * 0.7) * (d < half); land = (up < high) & (up > line) & (d < half); img[land] = np.where(np.sin((x - c) * 0.33 + 2 * np.sin(up * 0.35 + x * 0.05)) > 0.2, 2, 1)[land]
        if white == 1:
            for k in range(34): u = int(c + rng.uniform(-0.72, 0.72) * half); base = high[0, u % w] - rng.uniform(-1, 9); wide = int(rng.integers(3, 7)); e = (x - u) % w; m = (e < wide) & (up > base) & (up < base + rng.uniform(3, 5.4)); img[m] = 3; img[m & (e == wide - 1)] = 2; img[m & (e == 1) & (np.abs(up - base - 1.6) < 0.6)] = 1
        if white == 2: t = high[0, c]; a = np.abs(x - c); img[(a < 17) & (up > t - 1) & (up < t + 11)] = 0; img[(a < 17) & (up > t - 2) & (up < t)] = 3; img[(a < 16) & (up >= t) & (up < t + 7) & ((x - c + 48) % 4 < 2)] = 3; img[(a < 17) & (up >= t + 7) & (up < t + 9)] = 3; img[(a < 17) & (up >= t + 9) & (a * 0.28 + up < t + 14)] = 3
    glitter(img, up, x, w, line)
    for c, tall in ((160, 9), (278, 7), (436, 9)): img[(up > line - 1) & (up < line + tall) & (x >= c) & (x - c < (line + tall - up) * 0.6)] = 3; img[(up < line) & (up > line - 2.5) & (np.abs(x - c - 1) < 5)] = 1
    return img, water(shades(h, haze, (0x9bd, 0xbce, 0xfff), (0x765, 0xa97, 0xffe), 12, 0.4), h, line, 0x026, 0x04a, 0x29d, 0xcef)
def victoria(w, h, haze):
    """A harbour at night: towers with their lights in the water, and the peak behind."""
    rng = np.random.default_rng(1841); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; line = 9; hill = 16 + 17 * jagged(rng, w, 4, 0.02); img[up < hill] = 1; at = 0; img[up < line] = 1
    while at < w:
        wide = int(min(rng.integers(5, 13), w - at)); wide = w - at if w - at - wide < 5 else wide; tall = line + rng.uniform(7, 22) + (rng.random() < 0.16) * 10; m = (x >= at) & (x < at + wide) & (up > line) & (up < tall); img[m] = 2; k = np.sin(x * 12.9 + y * 78.2) * 43758.5 % 1
        img[m & ((x - at) % 2 == 1) & (y % 2 == 0) & (k > 0.5)] = 3; img[(x == at)] = np.where(m & (x == at), 1, img)[(x == at)]
        if tall > line + 19: img[(np.abs(x - at - wide / 2) < 1) & (up >= tall) & (up < tall + 6)] = 3
        for u in range(1, wide, 3): img[(x == at + u) & (up < line) & (up > line - 2 - (tall - line) * 0.3) & (np.sin(up * 2.4 + at) > -0.2)] = 3 if (at + u) % 2 else 2
        at += wide
    return img, [[rgb(0x213) if i < h - line else rgb(0x112), rgb(0x336) if i < h - line else rgb(0x247), rgb(0xfb5) * (0.45 + 0.55 * (i % 5 != 0)) if i < h - line else rgb(0xe86)] for i in range(h)]
def earthrise(w, h, haze):
    """Grey hills, a great many stars, and home."""
    rng = np.random.default_rng(1968); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    for _ in range(90): img[int(rng.integers(0, 40)), int(rng.integers(0, w))] = 3
    c, r = 150, 15; d = np.hypot(x - c, up - 31); ball = d < r; land = np.sin((x - c) * 0.33 + 1.6 * np.sin(up * 0.24)) + np.sin(up * 0.5 + 0.2 * x) > 0.75; cloud = np.sin(up * 0.9 + 1.5 * np.sin(x * 0.21)) + np.sin(x * 0.3 - up * 0.3) > 1.15; img[ball] = 2; img[ball & land] = 1; img[ball & cloud] = 3
    far = 6 + 8 * jagged(rng, w, 7, 0.03); near = 3 + 5 * jagged(rng, w, 11, 0.05); m = up < far; img[m] = np.where((np.roll(far, -3) - np.roll(far, 3) + 1.4 * np.sin(x * 0.5 + up * 0.7) > 0), 3, 2)[m]; img[up < near] = np.where(np.sin(x * 0.4 + 2 * np.sin(up * 0.8 + x * 0.1)) > 0.3, 2, 1)[up < near]
    return img, [[rgb(v) for v in ((0x282, 0x15b, 0xeff) if i < h - 15 else (0x445, 0x667, 0xaab))] for i in range(h)]
def buttes(w, h, haze):
    """Red rocks far away, and a line of telegraph poles that goes there."""
    img, out = mesas(w, h, haze); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5
    for c in range(8, w, 32): img[(np.abs(x - c) < 0.9) & (up < 14)] = 1; img[(np.abs(x - c) < 3.4) & (np.abs(up - 12) < 0.6)] = 1
    d = (x - 8) % 32 / 32; img[(np.abs(up - 11.6 + 5 * d * (1 - d) * 2) < 0.5)] = 1; return img, out
def domes(w, h, haze):
    """Nothing at all, and in it some very old stones. The sun goes down."""
    rng = np.random.default_rng(1873); img = np.zeros((h, w), int); y, x = np.mgrid[0:h, 0:w]; up = h - y - 0.5; sun = np.hypot(x - 400, up - 17) < 13; img[sun & ~((up < 16) & (y % 4 == 0))] = 3
    for c, b, wide in ((60, 38, 60), (210, 34, 44), (330, 31, 30), (470, 40, 50)): img[(np.abs(up - b - 1.6 * np.sin(x * 0.09)) < 1.0 + 0.8 * np.cos((x - c) / wide * 1.5)) & (np.abs(x - c) < wide)] = 3
    for c, r, tall in ((140, 34, 17), (178, 20, 13), (106, 16, 10), (205, 13, 9), (300, 22, 11), (322, 12, 7), (20, 14, 7)):
        a = np.abs(x - c) / r; m = (a < 1) & (up < 3 + tall * np.sqrt(np.maximum(0, 1 - a ** 3))); img[m] = np.where((x - c) + 5 * np.sin(up * 0.3) + 3 * np.sin(x * 0.7) < r * 0.25, 2, 1)[m]
    img[up < 4 + 1.2 * wave(rng, w, [(5, 0.6), (13, 0.5)])] = 1; img[(up < 5.5) & (np.sin(x * 0.61) + np.sin(x * 0.233) > 1.35)] = 1
    return img, shades(h, haze, (0x935, 0xc53, 0xfd7), (0x723, 0xd64, 0xfd8), 0, 0.35)

BACKDROPS = {'tropics': tropics, 'dales': dales, 'aegean': aegean, 'lagoon': lagoon, 'harbour': harbour, 'victoria': victoria, 'earthrise': earthrise, 'buttes': buttes, 'domes': domes, 'rome': rome, 'canyon': canyon, 'agra': agra, 'pier': pier, 'pyramids': pyramids, 'fjord': fjord, 'canopy': canopy, 'thames': thames, 'foliage': foliage, 'fuji': fuji, 'horn': horn, 'valleys': valleys, 'dusk': dusk, 'sea': sea, 'sunset': sunset, 'alps': alps, 'crags': crags, 'mesas': mesas, 'peaks': peaks, 'skyline': skyline, 'volcanoes': volcanoes}

if __name__ == '__main__':
    from PIL import Image
    rows = []
    for name, make in BACKDROPS.items():
        img, colours = make(512, 48, rgb(0xbcb)); out = np.zeros((48, 512, 3))
        for i in range(48):
            table = np.array([rgb(0x59b)] + colours[i]); out[i] = np.round(table)[img[i]] * 17
        rows.append(out)
    Image.fromarray(np.vstack(rows).astype(np.uint8)).resize((1536, 144 * len(rows)), 0).save(sys.argv[1])
