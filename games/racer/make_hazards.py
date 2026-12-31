#!/usr/bin/env python3
"""make_hazards.py: draw what lies on the road (hazards.s) into assets/stages/. Run by hand when a design changes.

In the seven colours by number, as each stage has its own version of them: 1 to 4 from dark to light, 5 and 6 a second colour, 7 an accent. Seen from as low as the bike's camera, so all of it is flat."""
import os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = ['000', '112', '444', '887', 'dcb', '153', '4a3', 'd53']

def grid(w, h): y, x = np.mgrid[0:h, 0:w]; return x + 0.5 - w / 2, y + 0.5 - h / 2
def pool(w, h, seed, rough=0.10):
    """How far inside a puddle's edge each pixel is: less than 0 outside."""
    rng = np.random.default_rng(seed); x, y = grid(w, h); a = np.arctan2(y / h, x / w); edge = 0.90 + sum(rough / k * np.sin(k * a + rng.uniform(0, 6.28)) for k in (2, 3, 5)); return edge - np.hypot(x / (w / 2), y / (h / 2))
def puddle(w=68, h=15):
    """Water: it shows the pale sky, and a dark rim."""
    d = pool(w, h, 3); x, y = grid(w, h); img = np.where(d > 0, 2, 0); img[d > 0.14] = 3; img[(d > 0.2) & (np.sin(y * 2.1 + np.sin(x * 0.18) * 1.4) > 0.35)] = 4; return img
def oil(w=66, h=14):
    """Black, with a sheen in every colour there is."""
    d = pool(w, h, 8, 0.14); x, y = grid(w, h); img = np.where(d > 0, 1, 0); ring = np.sin(d * 13 + x * 0.05); inside = (d > 0.16) & (np.sin(x * 0.16 + y * 0.5) > -0.2)
    img[inside & (ring > 0.55)] = 7; img[inside & (ring < -0.6)] = 6; img[inside & (np.abs(ring) < 0.16)] = 5; img[(np.hypot((x + 13) / 9, (y + 2.5) / 1.4) < 1)] = 4; return img
def ice(w=76, h=15):
    """A sheet of it: white, with cracks."""
    d = pool(w, h, 5, 0.16); x, y = grid(w, h); img = np.where(d > 0, 3, 0); img[(d > 0.10) & (np.sin(x * 0.12 - y * 0.55) > -0.25)] = 4
    img[(d > 0.05) & (np.abs(y - 0.22 * x - 1.5 * np.sin(x * 0.4)) < 0.6)] = 2; img[(d > 0.05) & (np.abs(y + 0.30 * (x - 12) - np.sin(x * 0.5)) < 0.5)] = 2; return img
def leaves(w=74, h=16):
    """Wet leaves, lying where the wind has left them."""
    rng = np.random.default_rng(4); d = pool(w, h, 2, 0.2); img = np.where((d > 0.05) & (rng.random((h, w)) < 0.5), 2, 0)
    for _ in range(150):
        x, y = rng.integers(1, w - 4), rng.integers(1, h - 1)
        if d[y, x] > 0 or rng.random() < 0.08: c = rng.choice([7, 6, 7, 3, 6]); img[y, x:x + 3] = c; img[y - 1, x + 1] = c
    return img
def rocks(w=54, h=30, small=1):
    """Three that have come down from above, and what broke off them."""
    img = np.zeros((h, w), int); x, y = np.mgrid[0:h, 0:w][::-1] / small
    for cx, cy, rx, ry, seed in ((37, 17, 13, 12, 1), (17, 18, 15, 11, 2), (29, 23, 11, 7, 3)):
        rng = np.random.default_rng(seed); u, v = (x - cx) / rx, (y - cy) / ry; a = np.arctan2(v, u); corner = 0.92 + 0.10 * np.sign(np.sin(3 * a + seed)) * np.abs(np.sin(3 * a + seed)) ** 0.5 + 0.05 * np.sin(7 * a + seed); r = np.hypot(u, v) / corner; m = r < 1
        light = -0.65 * u - 0.75 * v + 0.12 * np.sin(x * 1.3 + y * 0.9 + seed); img[m] = np.select([light[m] > 0.42, light[m] > -0.05, light[m] > -0.5], [4, 3, 2], 1); img[m & (r > 0.90) & (light < 0.2)] = 1
    img[h - 1] = 0; rng = np.random.default_rng(9)
    for _ in range(12): q = rng.integers(1, w - 3); img[rng.integers(h - 3, h), q:q + 2] = rng.choice([2, 3])
    return img

if __name__ == '__main__':
    for name, make in dict(puddle=puddle, oil=oil, ice=ice, leaves=leaves, rocks=rocks, cinders=lambda: rocks(42, 24, 42 / 54)).items():
        im = Image.fromarray(make().astype(np.uint8), 'P'); im.putpalette([int(c, 16) * 17 for p in FIRST for c in p]); im.info['transparency'] = 0; im.save(os.path.join(HERE, 'assets/stages/haz_%s.png' % name), transparency=0)
