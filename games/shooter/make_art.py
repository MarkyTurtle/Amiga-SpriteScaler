#!/usr/bin/env python3
"""make_art.py [outdir]: draw the shooter's scenery and craft as 8-colour PNGs, by default into assets/ beside this file.

Original drawings, made by program: every leaf and facet is placed by a random generator with a fixed seed, so the results are
the same each time. Only needed to change them. They can be replaced by any indexed PNGs with one shared palette.
"""
import os, sys
import numpy as np
from PIL import Image

PAL = ['000', '121', '172', '5d3', '753', 'ca8', 'd23', 'fff']
DARK, GREEN, LIGHT, BROWN, TAN, RED, WHITE = range(1, 8)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 15/32

def noise(rng, h, w, cell):
    g = rng.random((h // cell + 2, w // cell + 2))
    y, x = np.mgrid[0:h, 0:w] / cell
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi
    fy, fx = fy*fy*(3-2*fy), fx*fx*(3-2*fx)
    return (g[yi, xi]*(1-fx)+g[yi, xi+1]*fx)*(1-fy)+(g[yi+1, xi]*(1-fx)+g[yi+1, xi+1]*fx)*fy

def shade(value, colours, dither=0.5):
    """0 to 1 to one of the colours, darkest first, with an ordered dither between them."""
    h, w = value.shape
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * dither
    return np.array(colours)[np.clip((value * len(colours) + d).astype(int), 0, len(colours) - 1)]

def edge(img, colour=DARK, below=False):
    """Darken the outline: all round, or only underneath and to the right."""
    p = np.pad(img > 0, 1)
    inner = p[2:, 1:-1] & p[1:-1, 2:]
    if not below: inner &= p[:-2, 1:-1] & p[1:-1, :-2]
    img[(img > 0) & ~inner] = colour
    return img

def leaf(img, rng, x, y, dx, dy, length, light):
    """A leaf: a stroke that narrows to its tip, lit along one side, with a dark line under it."""
    h, w = img.shape
    tone = LIGHT if light > 0.56 else GREEN if light > 0.26 else DARK
    for t in range(length):
        cx, cy = x + dx * t, y + dy * t
        half = 1.5 * (1 - t / length)
        for k in range(-2, 3):
            px, py = int(round(cx + k * -dy)), int(round(cy + k * dx))
            if not (0 <= px < w and 0 <= py < h): continue
            if abs(k) <= half: img[py, px] = tone if k <= 0 or tone == DARK else (GREEN if tone == LIGHT else DARK)
            elif k == 1 + int(half) and t < length - 1 and img[py, px]: img[py, px] = DARK

def berries(img, rng, spots):
    for x, y in spots:
        x, y = int(x), int(y)
        if 1 <= y < img.shape[0] - 2 and 1 <= x < img.shape[1] - 2 and img[y:y+2, x:x+2].all():
            img[y:y+2, x:x+2] = RED; img[y+2, x:x+2] = DARK

def tree(w=48, h=128):
    """A tall narrow tree in drooping tiers, on a bare trunk."""
    rng = np.random.default_rng(7); img = np.zeros((h, w), int); mid = w / 2 - 0.5
    for y in range(h - 26, h):                          # the trunk, spreading into roots
        half = 2.6 + max(0, y - (h - 7)) * 1.25
        for x in range(w):
            if abs(x - mid) <= half:
                img[y, x] = TAN if x - mid < -half * 0.4 else BROWN if x - mid < half * 0.45 else DARK
    for side in (-1, 1):                                # two low branches
        for t in range(7): img[h - 20 - t // 2 - 1, int(mid + side * (2 + t))] = BROWN
    top, bottom = 4, h - 17
    def half(y):
        u = max(0, (y - top) / (bottom - top))
        tier = 0.74 + 0.26 * ((u * 5.2) % 1)            # each tier wider at its foot
        return (w / 2 - 4) * tier * min(1, (u * 2.6) ** 0.62) * (1 - 0.12 * u)
    for y in range(top + 2, bottom - 4):                # solid behind the leaves
        for x in range(w):
            if y > top + 8 and abs(x - mid) < half(y) - 3: img[y, x] = DARK
    for y in np.arange(bottom - 5, top, -1.35):     # leaves, from the bottom up, each over the ones below
        r = half(y); n = int(2 + r * 0.85); lean = 1.5 * np.sin(y * 0.11)
        for x in rng.permutation(np.linspace(-r, r, n)) + rng.normal(0, 1.2, n):
            side = x / (r + 1)
            light = 0.60 - 0.30 * side + rng.normal(0, 0.17) - 0.34 * (y > top + 12 and (((y - top) / (bottom - top)) * 5.2) % 1 < 0.2)
            leaf(img, rng, mid + x + lean, y, side * 0.45, 0.95, int(rng.integers(5, 9)), light)
    berries(img, rng, [(mid + rng.uniform(-0.7, 0.7) * half(y), y) for y in rng.uniform(top + 12, bottom - 6, 13)])
    return img

def bush(w=80, h=56):
    """A low bush: several rounded clumps, with small red flowers."""
    rng = np.random.default_rng(23); img = np.zeros((h, w), int)
    clumps = [(56, 24, 17), (28, 27, 18), (42, 20, 16), (64, 38, 15), (16, 40, 14), (40, 40, 19)]
    for cx, cy, r in clumps:                            # back to front
        y, x = np.mgrid[0:h, 0:w]
        img[(np.hypot(x - cx, (y - cy) * 1.05) < r - 2) & (y < h - 2)] = DARK
        for a in sorted(rng.uniform(0, 1, int(r * 13)), reverse=True):      # from the rim in to the middle
            t = rng.uniform(0, 2 * np.pi); q = r * a ** 0.5
            ox, oy = np.cos(t) * q, np.sin(t) * q
            if cy + oy > h - 5: continue
            light = 0.58 - 0.24 * ox / r - 0.34 * oy / r + rng.normal(0, 0.16)
            d = np.array([ox / r * 0.9, oy / r * 0.6 - 0.45]); d /= max(np.hypot(*d), 0.3)
            leaf(img, rng, cx + ox * 0.93, cy + oy * 0.93, d[0], d[1], int(rng.integers(3, 6)), light)
    berries(img, rng, zip(rng.uniform(12, w - 12, 15), rng.uniform(10, h - 12, 15)))
    for x in range(8, w - 8):                           # it stands on the ground, not on points
        if img[h - 5, x]: img[h - 4:h - 2 + (x % 3 > 0), x] = DARK
    return img

def facets(rng, h, w, n, sx=1.0):
    """Split the picture into flat facets; returns a tilt for each pixel, and where facets meet."""
    px, py = rng.uniform(0, w, n), rng.uniform(0, h, n); tilt = rng.uniform(-1, 1, n)
    y, x = np.mgrid[0:h, 0:w]; wob = 5 * (noise(rng, h, w, 9) - 0.5)
    d = np.hypot((x[..., None] + wob[..., None] - px) * sx, y[..., None] - wob[..., None] - py)
    near = np.sort(d, 2); return tilt[d.argmin(2)], near[..., 1] - near[..., 0] < 0.9

def boulder(w=80, h=48):
    """A pale boulder that floats: thick layers of stone, broad above and broken away underneath."""
    rng = np.random.default_rng(41); y, x = np.mgrid[0:h, 0:w]
    u = (x - w / 2 + 0.5) / (w / 2); belt = h * 0.46 + 2.5 * np.sin(u * 3 + 0.6)
    rough = noise(rng, h, w, 6) - 0.5; fine = noise(rng, h, w, 3) - 0.5
    up = belt - h * 0.43 * np.sqrt(np.clip(1 - np.abs(u) ** 2.1, 0, 1)) * (0.92 + 0.08 * np.sin(u * 8 + 1))
    down = belt + h * 0.51 * np.clip(1 - np.abs(u + 0.10) ** 1.7, 0, 1) * (0.88 + 0.12 * np.sin(u * 10))
    solid = (y > up + 2 * rough) & (y < down + 3 * rough) & (np.abs(u) < 0.985)
    tilt, crack = facets(rng, h, w, 20, 0.55)
    layer = (y - belt * 0.9 + 3.5 * np.sin(u * 2.6 + 1) + 5 * rough) / 7.0       # beds of stone, each lit on its upper edge
    bed = layer % 1
    v = np.clip((y - up) / np.maximum(down - up, 1), 0, 1)
    light = 0.93 - 0.20 * u - 0.72 * v - 0.26 * bed + 0.13 * tilt + 0.30 * fine
    img = np.where(solid, shade(np.clip(light, 0.02, 0.98), [DARK, BROWN, TAN, WHITE, WHITE], 1.0), 0)
    img[solid & (bed > 0.86) & (np.abs(u) < 0.93)] = BROWN
    img[solid & (bed > 0.86) & (v > 0.55)] = DARK
    img[solid & crack & (light < 0.66)] = BROWN
    img[solid & crack & (light < 0.34)] = DARK
    return edge(img, below=True)

def rock(w=96, h=56):
    """A weathered outcrop on the ground: a ridge that rises to the right."""
    rng = np.random.default_rng(97); y, x = np.mgrid[0:h, 0:w]; u = np.arange(w) / w
    ridge = np.interp(u, [0, .05, .17, .30, .40, .52, .64, .75, .86, .95, 1], [0, .22, .42, .50, .72, .68, .93, .97, .74, .36, .04])
    ridge = (ridge + 0.09 * (noise(rng, 1, w, 5)[0] - 0.5)) * h
    solid = (h - y) <= ridge[None, :]
    tilt, crack = facets(rng, h, w, 34, 1.5)
    slope = np.gradient(np.convolve(np.pad(ridge, 4, 'edge'), np.ones(9) / 9, 'valid'))
    depth = np.clip((h - y) / np.maximum(ridge[None, :], 1), 0, 1)
    light = 0.30 + 0.42 * depth + 0.17 * slope[None, :] * depth + 0.21 * tilt + 0.25 * (noise(rng, h, w, 4) - 0.5)
    img = np.where(solid, shade(np.clip(light, 0.02, 0.98), [DARK, BROWN, BROWN, TAN, TAN], 0.9), 0)
    img[solid & crack & (light < 0.75)] = DARK
    img[solid & (light > 0.93) & (depth > 0.8)] = WHITE
    return edge(img, below=True)

def craft(w=64, h=48):
    """An enemy craft seen from the front: a slim hull slung under a gull wing, one green eye, and a red light at each tip."""
    y, x = np.mgrid[0:h, 0:w].astype(float); m = np.abs(x - w / 2 + 0.5); img = np.zeros((h, w), int)
    top = np.interp(m, [0, 9, 20, 31.5], [17, 13, 5, 19]); thick = np.interp(m, [0, 9, 20, 31.5], [11, 10, 7, 3])
    wing = (y >= top) & (y < top + thick)
    img[wing] = shade(1 - (y - top) / thick, [DARK, BROWN, TAN, WHITE, WHITE], 0.6)[wing]
    img[wing & (np.abs(m - 20) < 0.6)] = DARK
    img[wing & (m > 12) & (m < 17) & (y - top > 2) & (y - top < 5)] = RED
    for cx in (28.5,):                                  # wing tips: a pod with a light, and a gun below it
        pod = np.hypot((m - cx) * 1.15, (y - 22) * 0.8) < 4.2
        img[pod] = shade(np.clip(0.95 - (y - 18) / 9, 0, 1), [DARK, BROWN, TAN, WHITE], 0.6)[pod]
        img[(np.hypot(m - cx, y - 21) < 1.7)] = RED
        img[(np.abs(m - cx) < 1.1) & (y > 25) & (y < 34)] = BROWN; img[(np.abs(m - cx) < 1.1) & (y >= 32) & (y < 34)] = WHITE
    hull = (m / 9.5) ** 2 + ((y - 27) / 15.5) ** 2 < 1
    img[hull] = shade(np.clip(0.98 - (y - 12) / 34 - (x - w / 2) / 46, 0, 1), [DARK, BROWN, TAN, WHITE, WHITE], 0.8)[hull]
    img[hull & (np.abs(y - 34) < 0.6)] = DARK; img[hull & (m < 0.8) & (y > 34)] = DARK
    eye = np.hypot(m, (y - 25) * 1.1)
    img[eye < 6.6] = DARK; img[eye < 5.4] = GREEN; img[np.hypot(x - w / 2 + 1.5, y - 24) < 3.3] = LIGHT; img[np.hypot(x - w / 2 + 2.8, y - 22.6) < 1.4] = WHITE
    return edge(img)

def shadow(frames=6, w=48, h=12):
    """The pilot's, a sheet: from standing on the ground to as high as he goes. Every other pixel, so that the ground shows through."""
    y, x = np.mgrid[0:h, 0:w]; out = []
    for k in range(frames):
        wide = 19 - 2.2 * k
        out.append(np.where((((x - w / 2 + 0.5) / wide) ** 2 + ((y - h / 2 + 0.5) / (wide * 0.27)) ** 2 < 1) & ((x + y) % 2 == 0), DARK, 0))
    return np.hstack(out)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
    flat = [int(c, 16) * 17 for rgb in PAL for c in rgb]
    for name, draw in (('tree', tree), ('bush', bush), ('boulder', boulder), ('rock', rock), ('craft', craft), ('shadow', shadow)):
        im = Image.fromarray(draw().astype(np.uint8), 'P'); im.putpalette(flat + [0] * (768 - 24))
        im.save(os.path.join(out, name + '.png')); print(name, im.size)
