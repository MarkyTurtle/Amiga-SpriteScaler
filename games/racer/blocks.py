#!/usr/bin/env python3
"""blocks.py: large things built from a few small blocks, for make_stages.py. Run it to see them: blocks.py out.png

Each place has a kit of blocks, cut from its landmark's picture and tidied, and two things built from them: 'over', a gateway across the road, and 'side', a landmark
beside it. A whole picture of either would take 50K and more; a kit takes 10K to 20K for both. compose.s draws them.

A layout is a list of (block, x of its left edge from the middle, height of its lower edge). Farther parts first: the later ones are drawn over them."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
OPEN, HIGH = 172, 200                           # the gateway: from the middle of the road to a leg, and from the road to what is above it. At Z_NEAR all of it is outside the screen

def cut(name, x0, y0, x1, y1): return np.array(Image.open(os.path.join(HERE, 'assets/stages/%s.png' % name)))[y0:y1, x0:x1]
def edged(a, dark=4, line=1):
    """A wall's corners: a line at each side, and shade towards the right."""
    a = a.copy(); a[:, -dark:] = np.where(a[:, -dark:] == 4, 3, np.where(a[:, -dark:] == 3, 2, a[:, -dark:])); a[:, 0] = line; a[:, -1] = line; return a
def straight(a, w):
    """Without its taper: every line as wide as the others."""
    out = np.zeros((len(a), w), a.dtype)
    for y, row in enumerate(a): used = np.flatnonzero(row); out[y] = row[used[0] + (np.arange(w) * (used[-1] - used[0] + 1) // w)]
    return out
def band(w, h, c): return np.full((h, w), c, np.uint8)
def crenels(w, period, h, c=3, line=1):
    x = np.arange(w) % period; up = x < period * 0.6; a = np.where(up[None], c, 0).repeat(h, 0).astype(np.uint8); a[0, up] = line; a[:, up & ((x == 0) | (x == int(period * 0.6 - 0.01)))] = line; return a
def filled(a, c): return np.where(a == 0, c, a)

def gateway(leg, stack, lintel, count, top=None):
    """Two legs, and a row of blocks across."""
    (h, w), (H, W) = leg.shape, lintel.shape; total = count * W; parts = []
    for side in (-1, 1):
        x = -OPEN - w if side < 0 else OPEN
        parts += [('leg', x, k * h) for k in range(stack)]
        if top is not None: parts.append(('top', x + (w - top.shape[1]) // 2, max(stack * h, HIGH + H) if stack * h >= HIGH + H else HIGH + H - 3))
    return [('lintel', -total // 2 + k * W, HIGH) for k in range(count)] + parts

def meadow():
    stone = cut('church', 19, 140, 55, 154); leg = edged(filled(np.tile(stone, (3, 1)), 3)); roof = cut('church', 60, 120, 108, 140); lintel = np.vstack([filled(roof, 2), filled(np.tile(stone, (2, 2))[:21, :48], 3), band(48, 1, 1)])
    spire = cut('church', 17, 12, 57, 92); door = cut('church', 26, 154, 48, 182); wall = filled(cut('church', 80, 142, 104, 180), 3); eaves = cut('church', 80, 111, 104, 143)
    kit = dict(leg=leg, lintel=lintel, top=spire, wall=np.vstack([filled(eaves, 2), wall]))
    return kit, gateway(leg, 6, lintel, 8, spire), [('wall', x, 0) for x in (-10, 14, 38, 62)] + [ ('leg', -46, 0), ('leg', -46, 42), ('leg', -46, 84), ('top', -48, 124)]
def desert():
    leg = straight(cut('arch', 13, 64, 61, 116), 48); wave = [int(round(2.6 * np.sin(y * np.pi / 26) + 1.4 * np.sin(y * np.pi / 13 + 1))) for y in range(52)]
    for y, n in enumerate(wave): leg[y, :max(0, 4 + n)] = 0; leg[y, 48 - max(0, 5 - n):] = 0; used = np.flatnonzero(leg[y]); leg[y, used[0]] = leg[y, used[-1]] = 1; leg[y, used[-5]:used[-1]] = 2
    lintel = cut('arch', 68, 14, 132, 46); lintel = lintel[np.flatnonzero(lintel.all(1))[0]:]
    kit = dict(leg=leg, lintel=lintel); return kit, [('lintel', -100, 219), ('lintel', -38, 222), ('lintel', 24, 218)] + gateway(leg, 4, lintel, 7) + [('leg', -OPEN - 32, 160), ('leg', OPEN - 16, 160)], [('leg', -24, 0), ('leg', -21, 50), ('leg', -26, 100), ('lintel', -36, 148), ('lintel', -26, 170)]
def snow():
    leg = filled(cut('icecastle', 69, 66, 103, 124), 3); cone = cut('icecastle', 66, 18, 106, 66); ice = filled(np.tile(leg[28:44, 4:20], (2, 4)), 3); fringe = np.zeros((9, 64), np.uint8)
    for x in range(64): fringe[:max(0, 9 - abs(x % 9 - 4) * 2 - (x // 9 % 3) * 2), x] = 4
    lintel = np.vstack([band(64, 5, 4), ice, band(64, 2, 4), fringe]); kit = dict(leg=leg, lintel=lintel, top=cone)
    return kit, gateway(leg, 4, lintel, 7, cone), [('leg', -17, 40), ('top', -20, 96), ('lintel', -64, 0), ('lintel', 0, 0), ('lintel', -64, 28), ('lintel', 0, 28), ('leg', -72, 0), ('top', -75, 56), ('leg', 38, 0), ('top', 35, 56)]
def twilight():
    leg = edged(filled(cut('manor', 60, 99, 98, 133), 2), 5); cone = cut('manor', 26, 40, 57, 98); wall = filled(cut('manor', 54, 99, 118, 133), 2); lintel = np.vstack([crenels(64, 16, 6, 3), wall, band(64, 1, 1)])
    kit = dict(leg=leg, lintel=lintel, top=cone); return kit, gateway(leg, 7, lintel, 6, cone), [('lintel', -32, 0), ('lintel', -32, 34), ('leg', -62, 0), ('leg', -62, 34), ('leg', -62, 68), ('top', -60, 101), ('leg', 24, 0), ('leg', 24, 34), ('top', 26, 67)]
def city():
    lights = cut('skyscraper', 8, 100, 80, 196); leg = edged(filled(lights[4:44, 0:42], 2), 3); front = filled(lights[4:28, 0:60], 2); lintel = np.vstack([band(60, 4, 4), front, band(60, 1, 1), band(60, 4, 7)]); crown = cut('skyscraper', 24, 10, 68, 62)
    kit = dict(leg=leg, lintel=lintel, top=crown); return kit, gateway(leg, 6, lintel, 7, crown), [('leg', a, h) for h in (0, 40, 80) for a in (-41, 0)] + [('lintel', -30, 118), ('top', -22, 148)]
def beach():
    leg = straight(cut('lighthouse', 34, 96, 78, 141), 36); lamp = cut('lighthouse', 38, 10, 78, 54); lintel = band(64, 34, 3); lintel[:, 0::16] = 2; lintel[0] = 1; lintel[-1] = 1; lintel[1:9] = np.where(np.arange(64) // 8 % 2, 7, 4)[None]; lintel[9] = 1; lintel[-6:-1] = 2
    rail = np.zeros((9, 64), np.uint8); rail[0:2] = 4; rail[:, 0::8] = 4; lintel = np.vstack([rail, lintel]); base = cut('lighthouse', 9, 164, 107, 196)
    kit = dict(leg=leg, lintel=lintel, top=lamp, base=base); return kit, gateway(leg, 6, lintel, 6, lamp), [('base', -49, 0), ('leg', -18, 28), ('leg', -18, 73), ('leg', -18, 118), ('top', -20, 161)]
def wales():
    leg = filled(cut('gatehouse', 65, 72, 97, 114), 2); top = cut('gatehouse', 62, 45, 98, 60); stone = filled(cut('gatehouse', 42, 88, 63, 109), 3); wall = np.tile(stone, (2, 4))[:30, :63]; lintel = np.vstack([crenels(63, 21, 7, 3), wall, band(63, 1, 1)]); flag = cut('gatehouse', 129, 8, 165, 47)
    kit = dict(leg=leg, lintel=lintel, top=top, flag=flag); return kit, gateway(leg, 6, lintel, 6, top) + [('flag', OPEN + 14, 264)], [('lintel', -80, 0), ('lintel', -17, 0), ('lintel', 46, 0), ('flag', 22, 98), ('leg', -40, 0), ('leg', -40, 42), ('top', -42, 83), ('leg', 8, 0), ('leg', 8, 42), ('top', 6, 83)]
def rounded(w, h, shades):
    """A column: its colours from left to right, each as wide as its share."""
    at = np.arange(w) * len(shades) // w; return np.array(shades, np.uint8)[at][None].repeat(h, 0)
def japan():
    """A torii, and a pagoda."""
    leg = rounded(28, 42, [1, 2, 7, 7, 6, 7, 7, 7, 7, 7, 7, 2, 2, 1]); beam = np.vstack([band(62, 1, 1), band(62, 15, 7), band(62, 3, 2), band(62, 1, 1)]); cap = np.vstack([band(62, 9, 1), band(62, 1, 3), band(62, 12, 7), band(62, 3, 2), band(62, 1, 1)])
    horn = np.zeros((36, 18), np.uint8)
    for x in range(18): up = int(round(10 * (x / 17) ** 2)); horn[10 - up:36 - up, x] = cap[:, 0]
    big = cut('pagoda', 0, 0, 106, 29); used = np.flatnonzero(big.any(0)); big = big[:, used[0]:used[-1] + 1]
    wall = band(54, 22, 4); wall[:, ::9] = 7; wall[:2] = 7; wall[10] = 2; wall[6:20, 22:32] = 1; wall[:, 0] = wall[:, -1] = 1; spire = np.zeros((34, 9), np.uint8); spire[:, 4] = 1
    for y in range(6, 30, 5): spire[y:y + 2, 1:8] = 2; spire[y, 1:8] = 6
    kit = dict(leg=leg, lintel=beam, cap=cap, horn=horn, back=horn[:, ::-1], wall=wall, big=big, top=spire)
    over = [('cap', -217 + 62 * k, 248) for k in range(7)] + [('back', -235, 248), ('horn', 217, 248)] + [('lintel', -186 + 62 * k, 200) for k in range(6)] + [('leg', x, 42 * k) for x in (-OPEN - 28, OPEN) for k in range(6)]
    tiers = [t for k in range(4) for t in (('wall', -27, 40 * k), ('big', -big.shape[1] // 2, 40 * k + 19))]
    return kit, over, [('top', -4, 166)] + tiers[::-1]
def alpine():
    """A railway over the road on arches of stone, and a train on it."""
    def stone(w, h, seed): 
        y, x = np.mgrid[0:h, 0:w]; row = y // 6; out = np.where((y % 6 == 5) | ((x + row * 5) % 11 == 0), 2, np.where(np.sin(row * 7.7 + (x + row * 5) // 11 * 5.1 + seed) > 0.75, 4, 3)).astype(np.uint8); return out
    leg = edged(stone(44, 42, 0), 6); lintel = stone(64, 42, 2); y, x = np.mgrid[0:42, 0:64]; d = np.hypot(x - 31.5, (41.5 - y) * 1.0); lintel[d < 24] = 0; lintel[(d >= 24) & (d < 28)] = 4; lintel[(d >= 24) & (d < 25)] = 1; lintel[0:2] = 4; lintel[2:4] = 1; lintel[4:6] = 3
    car = cut('viaduct', 3, 1, 67, 29); engine = cut('viaduct', 72, 1, 136, 29)
    kit = dict(leg=leg, lintel=lintel, car=car, engine=engine); train = [('car', -160, 242), ('car', -95, 242), ('car', -30, 242), ('engine', 35, 242)]
    return kit, train + gateway(leg, 5, lintel, 7), [('car', -76, 126), ('engine', -11, 126), ('lintel', -96, 84), ('lintel', -32, 84), ('lintel', 32, 84)] + [('leg', a, h) for a in (-118, -54, 10, 74) for h in (0, 42)]
KITS = {f.__name__: f for f in (meadow, desert, snow, twilight, city, beach, wales, japan, alpine)}

def build(kit, layout):
    """The whole of it, as one picture. Returns that, and the column of the middle."""
    x0 = min(x for _, x, _ in layout); x1 = max(x + kit[n].shape[1] for n, x, _ in layout); high = max(y + kit[n].shape[0] for n, _, y in layout); out = np.zeros((high, x1 - x0), np.uint8)
    for n, x, y in layout: a = kit[n]; h, w = a.shape; part = out[high - y - h:high - y, x - x0:x - x0 + w]; part[a > 0] = a[a > 0]
    return out, -x0

if __name__ == '__main__':
    from make_scenery import PALETTES
    rows = []
    for name, f in KITS.items():
        kit, over, side = f(); pal = np.array([[int(c, 16) * 17 for c in p] for p in PALETTES[name]] , np.uint8); pal[0] = (96, 104, 130); sheet = np.full((350, 800, 3), pal[0], np.uint8)
        for a, x in ((build(kit, over)[0], 0), (build(kit, side)[0], 540)): h, w = a.shape; sheet[350 - h:350, x:x + w] = pal[a]
        rows.append(sheet); area = sum(a.size for a in kit.values()); print('%-9s %5d pixels, about %d bytes; %d parts over the road, %d beside it' % (name, area, area * 0.75 * 2.6, len(over), len(side)))
    while len(rows) % 2: rows.append(np.zeros_like(rows[0]))
    Image.fromarray(np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, len(rows), 2)])).save(sys.argv[1])
