#!/usr/bin/env python3
"""blocks.py: large things built from a few small blocks, for make_stages.py. Run it to see them: blocks.py out.png

Each place has a kit of blocks, cut from its landmark's picture and tidied, and two things built from them: 'over', a gateway across the road, and 'side', a landmark
beside it. A whole picture of either would take 50K and more; a kit takes 10K to 20K for both. compose.s draws them.

A layout is a list of (block, x of its left edge from the middle, height of its lower edge). Farther parts first: the later ones are drawn over them."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
OPEN, HIGH, TOP = 172, 120, 34                  # the gateway: from the middle of the road to a leg, and from the road to what is above it: higher than the camera, so that it goes over it; and how much of what is on a leg shows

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

ACROSS = ('beam', 'cap', 'car', 'engine', 'horn', 'back')          # what is over the road, and not beside it: compose.s
def joined(a): return np.hstack([a, a[:, 2:]])                          # two next to each other
def gateway(kit, lintel, top=None, sway=(0,), above=0):
    """A row of lintels across the road, on two legs. Close by, a gateway is the largest thing there is, so what cannot be seen is left out of it: the blocks of a leg overlap only as much as they have to for its
    height, and of what is on top there is only the tip, TOP high. Narrow lintels are joined: fewer words of the screen are written twice."""
    leg = kit['leg']; (h, w), (H, W) = leg.shape, lintel.shape; high = HIGH + H + 2 + above; n = -(-high // h); parts = []
    if top is not None: kit['tip'] = top[:TOP + 4]
    for x in (-OPEN - w, OPEN):
        if top is not None: parts.append(('tip', x + (w - top.shape[1]) // 2, high - min(4, max(0, top.shape[0] - TOP))))
        parts += [('leg', x, k * (high - h) // (n - 1)) for k in range(n)]
    kit['beam'] = joined(lintel) if W < 56 else lintel; W = kit['beam'].shape[1] - 2
    count = max(-(-(2 * OPEN + w) // W), -(-(320 + W + 2) // W)); return [('beam', -count * W // 2 + k * W, HIGH + sway[k % len(sway)]) for k in range(count)] + parts

def meadow():
    stone = cut('church', 19, 140, 55, 154); leg = edged(filled(np.tile(stone, (3, 1)), 3)); roof = cut('church', 60, 120, 108, 140); lintel = np.vstack([filled(roof, 2)[-13:], filled(np.tile(stone, (2, 2))[:18, :48], 3), band(48, 1, 1)])
    spire = cut('church', 17, 12, 57, 92); door = cut('church', 26, 154, 48, 182); wall = filled(cut('church', 80, 142, 104, 180), 3); eaves = cut('church', 80, 111, 104, 143)
    kit = dict(leg=leg, lintel=lintel, top=spire, wall=np.vstack([filled(eaves, 2), wall]))
    return kit, gateway(kit, lintel, spire), [('wall', x, 0) for x in (-10, 14, 38, 62)] + [ ('leg', -46, 0), ('leg', -46, 42), ('leg', -46, 84), ('top', -48, 124)]
def desert():
    leg = straight(cut('arch', 13, 64, 61, 116), 48); wave = [int(round(2.6 * np.sin(y * np.pi / 26) + 1.4 * np.sin(y * np.pi / 13 + 1))) for y in range(52)]
    for y, n in enumerate(wave): leg[y, :max(0, 4 + n)] = 0; leg[y, 48 - max(0, 5 - n):] = 0; used = np.flatnonzero(leg[y]); leg[y, used[0]] = leg[y, used[-1]] = 1; leg[y, used[-5]:used[-1]] = 2
    lintel = cut('arch', 68, 14, 132, 46); lintel = lintel[np.flatnonzero(lintel.all(1))[0]:]
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, sway=(0, 4, 7, 9, 8, 5, 2)), [('leg', -24, 0), ('leg', -21, 50), ('leg', -26, 100), ('lintel', -36, 148), ('lintel', -26, 170)]
def snow():
    leg = filled(cut('icecastle', 69, 66, 103, 124), 3); cone = cut('icecastle', 66, 18, 106, 66); ice = filled(np.tile(leg[28:44, 4:20], (2, 4)), 3); fringe = np.zeros((9, 64), np.uint8)
    for x in range(64): fringe[:max(0, 9 - abs(x % 9 - 4) * 2 - (x // 9 % 3) * 2), x] = 4
    lintel = np.vstack([band(64, 5, 4), ice, band(64, 2, 4), fringe]); kit = dict(leg=leg, lintel=lintel, top=cone)
    return kit, gateway(kit, np.vstack([lintel[:26], lintel[37:]]), cone), [('leg', -17, 40), ('top', -20, 96), ('lintel', -64, 0), ('lintel', 0, 0), ('lintel', -64, 28), ('lintel', 0, 28), ('leg', -72, 0), ('top', -75, 56), ('leg', 38, 0), ('top', 35, 56)]
def twilight():
    leg = edged(filled(cut('manor', 60, 99, 98, 133), 2), 5); cone = cut('manor', 26, 40, 57, 98); wall = filled(cut('manor', 54, 99, 118, 133), 2); lintel = np.vstack([crenels(64, 16, 6, 3), wall, band(64, 1, 1)])
    kit = dict(leg=leg, lintel=lintel, top=cone); return kit, gateway(kit, np.vstack([lintel[:32], lintel[-1:]]), cone), [('lintel', -32, 0), ('lintel', -32, 34), ('leg', -62, 0), ('leg', -62, 34), ('leg', -62, 68), ('top', -60, 101), ('leg', 24, 0), ('leg', 24, 34), ('top', 26, 67)]
def city():
    lights = cut('skyscraper', 8, 100, 80, 196); leg = edged(filled(lights[4:44, 0:42], 2), 3); front = filled(lights[4:28, 0:60], 2); lintel = np.vstack([band(60, 4, 4), front, band(60, 1, 1), band(60, 4, 7)]); crown = cut('skyscraper', 24, 10, 68, 62)
    kit = dict(leg=leg, lintel=lintel, top=crown); return kit, gateway(kit, lintel, crown), [('leg', a, h) for h in (0, 40, 80) for a in (-41, 0)] + [('lintel', -30, 118), ('top', -22, 148)]
def beach():
    leg = straight(cut('lighthouse', 34, 96, 78, 141), 36); lamp = cut('lighthouse', 38, 10, 78, 54); lintel = band(64, 25, 3); lintel[:, 0::16] = 2; lintel[0] = 1; lintel[-1] = 1; lintel[1:9] = np.where(np.arange(64) // 8 % 2, 7, 4)[None]; lintel[9] = 1; lintel[-6:-1] = 2
    rail = np.zeros((9, 64), np.uint8); rail[0:2] = 4; rail[:, 0::8] = 4; lintel = np.vstack([rail, lintel]); base = cut('lighthouse', 9, 164, 107, 196)
    kit = dict(leg=leg, lintel=lintel, top=lamp, base=base); return kit, gateway(kit, lintel, lamp), [('base', -49, 0), ('leg', -18, 28), ('leg', -18, 73), ('leg', -18, 118), ('top', -20, 161)]
def wales():
    leg = filled(cut('gatehouse', 65, 72, 97, 114), 2); top = cut('gatehouse', 62, 45, 98, 60); stone = filled(cut('gatehouse', 42, 88, 63, 109), 3); wall = np.tile(stone, (2, 4))[:30, :63]; lintel = np.vstack([crenels(63, 21, 7, 3), wall, band(63, 1, 1)]); flag = cut('gatehouse', 129, 8, 165, 47)
    kit = dict(leg=leg, lintel=lintel, top=top, flag=flag); return kit, gateway(kit, np.vstack([lintel[:30], lintel[-1:]]), top) + [('flag', OPEN + 14, HIGH + 50)], [('lintel', -80, 0), ('lintel', -17, 0), ('lintel', 46, 0), ('flag', 22, 98), ('leg', -40, 0), ('leg', -40, 42), ('top', -42, 83), ('leg', 8, 0), ('leg', 8, 42), ('top', 6, 83)]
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
    over = [('back', -226, HIGH + 34), ('horn', 208, HIGH + 34)] + [('cap', -211 + 60 * k, HIGH + 34) for k in range(7)] + gateway(kit, beam, above=16)
    tiers = [t for k in range(4) for t in (('wall', -27, 40 * k), ('big', -big.shape[1] // 2, 40 * k + 19))]
    return kit, over, [('top', -4, 166)] + tiers[::-1]
def alpine():
    """A railway over the road on arches of stone, and a train on it."""
    def stone(w, h, seed): 
        y, x = np.mgrid[0:h, 0:w]; row = y // 6; out = np.where((y % 6 == 5) | ((x + row * 5) % 11 == 0), 2, np.where(np.sin(row * 7.7 + (x + row * 5) // 11 * 5.1 + seed) > 0.75, 4, 3)).astype(np.uint8); return out
    leg = edged(stone(44, 42, 0), 6); lintel = stone(64, 42, 2); y, x = np.mgrid[0:42, 0:64]; d = np.hypot(x - 31.5, (41.5 - y) * 1.0); lintel[d < 24] = 0; lintel[(d >= 24) & (d < 28)] = 4; lintel[(d >= 24) & (d < 25)] = 1; lintel[0:2] = 4; lintel[2:4] = 1; lintel[4:6] = 3
    car = cut('viaduct', 3, 1, 67, 29); engine = cut('viaduct', 72, 1, 136, 29)
    kit = dict(leg=leg, lintel=lintel, car=car, engine=engine); train = [('car', -160, HIGH + 40), ('car', -95, HIGH + 40), ('car', -30, HIGH + 40), ('engine', 35, HIGH + 40)]
    return kit, train + gateway(kit, lintel), [('car', -76, 126), ('engine', -11, 126), ('lintel', -96, 84), ('lintel', -32, 84), ('lintel', 32, 84)] + [('leg', a, h) for a in (-118, -54, 10, 74) for h in (0, 42)]
def egypt():
    """The gate of a temple, and a step pyramid with an obelisk's top."""
    y, x = np.mgrid[0:42, 0:44]; leg = band(44, 42, 4); leg[:, 24:] = 3; leg[:, 37:] = 2; leg[(y % 14 == 13)] = 2; signs = (np.sin((y // 3) * 7.3 + (x // 3) * 4.1) > 0.45) & (y % 3 < 2) & (x > 7) & (x < 32) & (y % 14 < 12); leg[signs] = 2; leg[:, 0] = leg[:, -1] = 1
    lintel = np.vstack([band(62, 2, 1), band(62, 9, 3), band(62, 3, 6), band(62, 12, 3), band(62, 2, 2), band(62, 1, 1)]); lintel[2:11, ::6] = 5; lintel[2:11, 1::6] = 5; lintel[2:11, 3::6] = 7; lintel[15:25, 26:36] = 7; lintel[17:23, 28:34] = 6; lintel[18:22, 6:22] = 5; lintel[18:22, 40:56] = 5
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel), [('lintel', -93 + 62 * k, 0) for k in range(3)] + [('lintel', -62 + 62 * k, 29) for k in range(2)] + [('lintel', -31, 58), ('leg', -22, 87)]
def norway():
    """Timber: a gate with dragons' heads, and a stave church."""
    leg = rounded(26, 42, [1, 2, 3, 3, 2, 3, 2, 2, 2, 1]); leg[20:22] = 1; lintel = band(62, 24, 2); lintel[::6] = 1; lintel[0:3] = 3; lintel[-1] = 1; lintel[8:16, 4::12] = 6; lintel[9:15, 5::12] = 7
    head = np.zeros((40, 34), np.uint8); pts = [(6, 39), (8, 28), (14, 18), (18, 10), (26, 6), (33, 9), (33, 12), (25, 14), (22, 22), (18, 30), (18, 39)]; im = Image.new('L', (34, 40)); __import__('PIL.ImageDraw', fromlist=['x']).Draw(im).polygon(pts, 3, 1); head = np.array(im); head[9:11, 23:25] = 6;
    big = cut('pagoda', 0, 0, 106, 29); used = np.flatnonzero(big.any(0)); big = big[:, used[0]:used[-1] + 1]; big = np.where(big == 7, 3, big); wall = band(54, 22, 2); wall[:, ::6] = 1; wall[7:16, 6::12] = 6; wall[7:16, 7::12] = 6; wall[:, 0] = wall[:, -1] = 1
    kit = dict(leg=leg, lintel=lintel, top=head, wall=wall, big=big); w = big.shape[1] // 2
    return kit, gateway(kit, lintel, head), [('top', -8, 116)] + [t for k in (2, 1, 0) for t in (('big', -w, 40 * k + 19), ('wall', -27, 40 * k))]
def jungle():
    """Old stone, half overgrown."""
    def stone(w, h, seed):
        y, x = np.mgrid[0:h, 0:w]; row = y // 7; a = np.where((y % 7 == 6) | ((x + row * 6) % 13 == 0), 1, np.where(np.sin(row * 7.7 + (x + row * 6) // 13 * 5.1 + seed) > 0.5, 3, 2)); moss = np.sin(x * 0.31 + 2 * np.sin(y * 0.23 + seed)) + np.sin(y * 0.37 + seed) > 1.05; a[moss] = 5; a[moss & ((x + y) % 3 == 0)] = 6; return a.astype(np.uint8)
    leg = edged(stone(42, 42, 1), 5); lintel = stone(64, 28, 2); lintel[0:2] = 3; lintel[-1] = 1; hang = np.zeros((12, 64), np.uint8)
    for x in range(64):
        n = int(6 + 5 * np.sin(x * 0.8) * np.sin(x * 0.33 + 1)); hang[:max(0, n), x] = 5 if x % 3 else 6
    lintel = np.vstack([lintel, hang]); face = stone(44, 40, 3); face[8:15, 8:16] = 1; face[8:15, 28:36] = 1; face[10:13, 11:14] = 6; face[10:13, 31:34] = 6; face[25:33, 10:34] = 1; face[27:31, 12:32:4] = 4; face[0:3] = 7; face[:, 0] = face[:, -1] = 1; block = lintel[:28]
    kit = dict(leg=leg, lintel=lintel, top=face, block=block); return kit, gateway(kit, lintel, face), [('block', -96 + 64 * k, 0) for k in range(3)] + [('block', -64 + 64 * k, 28) for k in range(2)] + [('block', -32, 56), ('top', -22, 84)]
def london():
    """A bridge's towers with walkways between them, and a tall clock."""
    y, x = np.mgrid[0:42, 0:44]; leg = band(44, 42, 3); leg[(y % 7 == 6) | ((x + (y // 7) * 5) % 11 == 0)] = 2; leg[8:32, 14:20] = 1; leg[8:32, 24:30] = 1; leg[10:30, 15:19] = 6; leg[19:21, 14:30] = 2; leg = edged(leg, 6)
    lintel = np.vstack([band(62, 3, 4), band(62, 12, 0), band(62, 3, 4), band(62, 6, 5), band(62, 2, 1)])
    for i in range(12): lintel[3 + i, (np.arange(62) % 12 == i) | (np.arange(62) % 12 == 11 - i)] = 4
    im = Image.new('L', (52, 62)); d = __import__('PIL.ImageDraw', fromlist=['x']).Draw(im); d.rectangle((6, 34, 45, 61), 3, 1); d.polygon([(6, 34), (26, 2), (45, 34)], 2, 1)
    for a in (0, 42): d.rectangle((a, 24, a + 9, 61), 3, 1); d.polygon([(a, 24), (a + 4, 6), (a + 9, 24)], 2, 1)
    d.rectangle((21, 40, 30, 56), 6, 1); top = np.array(im); face = band(44, 42, 3); r = np.hypot(x - 21.5, y - 20.5); face[r < 18] = 1; face[r < 16.5] = 4; face[(r < 15) & (r > 12.5) & (np.abs(np.sin(6 * np.arctan2(y - 20.5, x - 21.5))) < 0.35)] = 1; face[6:22, 21:23] = 1; face[19:21, 22:31] = 1; face[:, 0] = face[:, -1] = 1; face[0:2] = 6; face[-2:] = 6
    kit = dict(leg=leg, lintel=lintel, top=top, face=face); return kit, gateway(kit, lintel, top), [('leg', -22, 42 * k) for k in range(3)] + [('face', -22, 126), ('top', -26, 167)]
def rome():
    """A triumphal arch, one after another, and the Colosseum."""
    y, x = np.mgrid[0:42, 0:44]; leg = band(44, 42, 3); leg[(y % 10 == 9) & (x > 14)] = 2; leg[:, 15:17] = 1; leg[:, 3:14] = 4; leg[:, 11:15] = 3; leg[:, 6] = 3; leg[:, 1:3] = 2; leg = edged(leg, 6)
    lintel = np.vstack([band(62, 3, 4), band(62, 1, 1), band(62, 11, 3), band(62, 2, 2), band(62, 4, 4), band(62, 6, 3), band(62, 1, 1)]); signs = (np.sin(np.arange(62) * 2.9) > -0.35) & (np.arange(62) % 14 > 1); lintel[6:12, signs] = 2; lintel[21:26, ::8] = 2; lintel[21:26, 1::8] = 4
    top = np.zeros((40, 40), np.uint8); im = Image.new('L', (40, 40)); d = __import__('PIL.ImageDraw', fromlist=['x']).Draw(im); d.rectangle((3, 28, 36, 39), 3, 1); d.ellipse((15, 0, 23, 9), 4, 1); d.polygon([(12, 28), (14, 9), (25, 9), (28, 28)], 4, 1); d.polygon([(25, 10), (33, 27), (24, 27)], 7, 1); d.line((12, 12, 5, 3), 4, 2); top = np.array(im)
    big = cut('colosseum', 90 - 50, 43, 90 + 14, 74); ground = cut('colosseum', 90 - 50, 105, 90 + 14, 137); attic = cut('colosseum', 90 - 50, 4, 90 + 14, 43)
    side = lambda a: np.where(a == 3, 2, np.where(a == 4, 3, a))
    kit = dict(leg=leg, big=filled(big, 1), attic=filled(attic, 2), dim=side(filled(big, 1)))
    return kit, gateway(kit, lintel, top), [('attic', -84, 93)] + [('big', -84, 31 * k) for k in range(3)] + [('attic', -20, 93)] + [('dim', -20, 31 * k) for k in range(3)] + [('dim', 34, 31 * k) for k in range(2)]
def petra():
    """Arches of rock, and the front of a temple in the cliff."""
    kit, over, _ = desert(); c = 95; ground = 181
    col = cut('treasury', 95 + 34, ground - 74, 95 + 60, ground - 10); door = cut('treasury', 95 - 20, ground - 74, 95 + 20, ground - 10); house = filled(cut('treasury', 95 + 27, ground - 134, 95 + 57, ground - 80), 1); dome = cut('treasury', 95 - 20, ground - 148, 95 + 20, ground - 86); roof = cut('treasury', 95 - 32, ground - 88, 95 + 32, ground - 74)
    kit = {'leg': kit['leg'], 'beam': kit['beam'], 'col': col, 'door': door, 'house': house, 'dome': dome, 'roof': roof}
    return kit, over, [('dome', -20, 74), ('house', -47, 64), ('house', 17, 64), ('col', -46, 0), ('col', 20, 0), ('door', -20, 0), ('roof', -32, 64)]
def india():
    """A gate with a pavilion on each leg, and the white tomb."""
    y, x = np.mgrid[0:42, 0:44]; leg = band(44, 42, 7); leg[:, 34:] = 2; leg[np.hypot(x - 21.5, 0) < 12] = 4; a = np.abs(x - 21.5); leg[(a < 9) & (y > 6 + a * a * 0.1)] = 3; leg[(a < 7) & (y > 9 + a * a * 0.12)] = 2; leg[:3] = 4; leg[3] = 1; leg[:, 0] = leg[:, -1] = 1
    lintel = np.vstack([np.zeros((8, 64), np.uint8), band(64, 3, 4), band(64, 13, 7), band(64, 2, 6), band(64, 1, 1), np.zeros((9, 64), np.uint8)]); X = np.arange(64); 
    for i in range(8): lintel[7 - i, np.abs(X % 16 - 7.5) < (5.5, 6, 6, 5.5, 4, 2.5, 1, 0.6)[i]] = 4
    lintel[14:21, X % 16 < 2] = 6; lintel[16:19, np.abs(X % 16 - 9) < 3] = 4; hang = (6 * np.abs(np.sin(X * np.pi / 16))).astype(int)
    for u in range(64): lintel[27:36 - hang[u], u] = 4; lintel[35 - hang[u], u] = 1
    top = cut('pavilion', 36 - 21, 6, 36 + 21, 62); top[:, 0] = 0; m = 92; g = 143
    dome = cut('mausoleum', m - 24, g - 131, m + 24, g - 60); tower = cut('mausoleum', m + 72 - 6, g - 108, m + 72 + 5, g - 3); wall = filled(cut('mausoleum', m - 40, g - 59, m + 40, g - 7), 4)
    kit = dict(leg=leg, dome=dome[7:-6], tower=tower[:98], mid=wall[:, 22:58], bay=wall[:, 58:])
    return kit, gateway(kit, lintel, top), [('tower', -72, 0), ('tower', 61, 0), ('dome', -24, 51), ('bay', -40, 0), ('bay', 18, 0), ('mid', -18, 0)]
def grid(w, h): return np.mgrid[0:h, 0:w]
def onion(w, h, body, tip):
    """A small tower's top, w wide and h high: a dome with a point."""
    y, x = grid(w, h); a = np.abs(x - (w - 1) / 2) / (w / 2); r = np.interp(y, [0, h * 0.25, h * 0.4, h * 0.62, h * 0.8, h], [0.03, 0.08, 0.5, 0.86, 0.8, 0.62]); out = np.where(a < r, body, 0); out[(a < r) & (a > r - 0.16)] = 1; out[(y < h * 0.27) & (a < r)] = tip; out[(y > h * 0.88) & (a < r)] = 4; return out.astype(np.uint8)
def venice():
    """A bridge with a balustrade, between striped poles as thick as houses."""
    y, x = grid(42, 42); leg = np.where((y + x * 0.5 + 100) % 21 < 10.5, 7, 4).astype(np.uint8); leg[:, 31:][leg[:, 31:] == 4] = 3; leg[:, 0] = leg[:, -1] = 1
    y, x = grid(62, 32); lintel = band(62, 32, 4); lintel[2:10][(x[2:10] % 7 > 3)] = 1; lintel[2:10][(x[2:10] % 7 == 3)] = 3; lintel[11] = 2; lintel[16:27] = 3; lintel[16:27][(x[16:27] % 31 > 6) & (x[16:27] % 31 < 25) & (np.abs(y[16:27] - 21.5) < 4)] = 5; lintel[16:27][(x[16:27] % 31 > 8) & (x[16:27] % 31 < 23) & (np.abs(y[16:27] - 21.5) < 2.5)] = 6; lintel[-1] = 1
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, onion(38, 40, 6, 7)), [('leg', -20, 0)]
def monaco():
    """The finishing line of another race: tyres, chequers and lights."""
    y, x = grid(44, 42); leg = band(44, 42, 1); row = y // 10; leg[(y % 10 > 1) & (y % 10 < 9)] = np.where(row % 2, 7, 4)[(y % 10 > 1) & (y % 10 < 9)]; leg[(y % 10 > 1) & (x > 33) & (leg == 4)] = 3; leg[(y % 10 == 5)] = 1; leg = edged(leg, 0 + 1)
    y, x = grid(60, 30); lintel = np.where((x // 6 + y // 6) % 2, 4, 1).astype(np.uint8); lintel[0:3] = 7; lintel[24:27] = 7; lintel[27:] = 2; lintel[-1] = 1
    y, x = grid(44, 34); top = band(44, 34, 2); top[0] = top[-1] = 1; top[:, 0] = top[:, -1] = 1
    for k in (0, 1): d = np.hypot(x - 11 - 21 * k, y - 16.5); top[d < 9.6] = 1; top[d < 8] = 7; top[np.hypot(x - 8 - 21 * k, y - 13) < 2.6] = 4
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
def hongkong():
    """A gate of red and gold, with a roof that turns up at its ends."""
    y, x = grid(40, 42); leg = band(40, 42, 7); leg[:, 27:] = 2; leg[:, 28:30] = 7; leg[:, 5:8] = 4; leg[(y < 4) | (np.abs(y - 21) < 3)] = 6; leg[(y == 4) | (y == 18) | (y == 24)] = 1; leg[:, 0] = leg[:, -1] = 1
    y, x = grid(60, 32); lintel = band(60, 32, 5); lintel[0:13][x[0:13] % 6 == 0] = 1; lintel[0:13][x[0:13] % 6 == 2] = 3; lintel[0:2] = 6; lintel[12:14] = 6; lintel[14:29] = 7; g = (np.sin(x * 1.9 + np.floor(y / 3) * 2.7) > 0.1) & (x % 20 > 4) & (x % 20 < 17) & (y > 16) & (y < 27); lintel[g] = 6; lintel[14] = 1; lintel[29:] = 6; lintel[-1] = 1
    y, x = grid(56, 36); a = np.abs(x - 27.5); top = np.zeros((36, 56), np.uint8); roof = (y > 6 + (27.5 - a) * 0.0 + np.maximum(0, 20 - a) * 0.0) & (a < 6 + (y - 4) * 0.95) & (y < 24 - np.maximum(0, a - 14) * 0.62); top[roof] = 5; top[roof & (x % 5 == 0)] = 1; top[(y > 21) & (y < 24) & (a < 20)] = 6; top[(y >= 24) & (a < 16)] = 7; top[(y >= 24) & (a < 5)] = 1; top[(y > 2) & (y < 8) & (a < 8)] = 6
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
def greece():
    """Columns with grooves, a pattern that never ends, and laurels."""
    y, x = grid(42, 42); leg = band(42, 42, 4); leg[(x % 6 < 2)] = 3; leg[:, 30:][leg[:, 30:] == 3] = 2; leg[:, 30:][leg[:, 30:] == 4] = 3; leg[y % 21 == 20] = 2; leg[:, 0] = leg[:, -1] = 1
    y, x = grid(64, 32); lintel = band(64, 32, 4); lintel[0:2] = 3; lintel[4] = 2; lintel[27:] = 3; lintel[27] = 2; lintel[-1] = 1; u, v = x % 16, y - 7; lintel[5:26] = 5; key = ((v == 1) | (v == 2)) & (u < 14) | (u < 2) & (v > 0) & (v < 17) | ((v == 15) | (v == 16)) | (u > 11) & (u < 14) & (v > 0) & (v < 12) | ((v == 10) | (v == 11)) & (u > 4) & (u < 14) | (u > 4) & (u < 7) & (v > 5) & (v < 12); lintel[key & (y > 5) & (y < 26)] = 4
    y, x = grid(52, 36); a = np.abs(x - 25.5); top = np.zeros((36, 52), np.uint8); top[(y > 25)] = 4; top[(y > 25) & (y < 28)] = 3; top[(y > 32)] = 2; top[(a * 0.5 + (26 - y) < 14) & (y <= 25)] = 3; top[(a * 0.5 + (26 - y) < 11) & (y <= 24)] = 5; d = np.hypot(x - 25.5, y - 19); top[(d < 5)] = 7; top[d < 2.4] = 6
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
def moon():
    """A frame of steel with lamps on it, for landing under."""
    y, x = grid(38, 42); leg = band(38, 42, 2); leg[((x + y) % 21 < 3) | ((x - y) % 21 < 3)] = 4; leg[:, :5] = 3; leg[:, -5:] = 3; leg[:, 0] = leg[:, -1] = 1; leg[:, 5] = leg[:, -6] = 1; leg[19:23] = 3
    y, x = grid(60, 28); lintel = band(60, 28, 2); lintel[((x + y) % 20 < 3) | ((x - y) % 20 < 3)] = 4; lintel[0:4] = 3; lintel[4] = 1; lintel[17] = 1; lintel[18:27] = np.where((x[18:27] + y[18:27]) % 14 < 7, 6, 1); lintel[-1] = 1
    y, x = grid(34, 36); top = np.zeros((36, 34), np.uint8); d = np.hypot(x - 16.5, y - 14); top[d < 13.5] = 1; top[d < 12] = 6; top[d < 8] = 4; top[(np.abs(x - 16.5) < 5) & (y > 26)] = 3; top[(np.abs(x - 16.5) < 13) & (y > 31)] = 2
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
def route():
    """Welcome, in light bulbs."""
    y, x = grid(40, 42); leg = band(40, 42, 5); leg[:, 28:] = 1; leg[:, 28:30] = 5; leg[(x > 3) & (x < 9)] = 6; leg[(np.abs(x - 19) < 3) & (y % 10 > 2) & (y % 10 < 8)] = 4; leg[:, 0] = leg[:, -1] = 1
    y, x = grid(62, 32); lintel = band(62, 32, 7); lintel[0:2] = 6; lintel[-3:-1] = 6; lintel[-1] = 1; lintel[(y > 3) & (y < 7) & (x % 6 < 3)] = 4; lintel[(y > 24) & (y < 28) & (x % 6 < 3)] = 4; z = np.abs((x % 31) - 15.5); lintel[(y > 9) & (y < 22) & (np.abs(z - np.abs(y - 15.5)) < 2.4)] = 4; lintel[(np.abs(y - 15.5) < 1.6) & (z > 8)] = 6
    y, x = grid(44, 38); a, b = np.abs(x - 21.5), np.abs(y - 18.5); s = (a ** 0.55 + b ** 0.55) < 19 ** 0.55; top = np.zeros((38, 44), np.uint8); top[(a + b * 0.0 < 3) & (y > 20)] = 3; top[s] = 6; top[(a ** 0.55 + b ** 0.55) < 13 ** 0.55] = 4
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
def outback():
    """Tree trunks, and what is left of a bull."""
    y, x = grid(40, 42); leg = band(40, 42, 2); leg[(x > 3) & (x < 26)] = 3; leg[(x > 7) & (x < 13)] = 4; leg[(np.sin(x * 1.3 + 1.4 * np.sin(y * 0.3)) > 0.86) | ((y % 21) == 20)] = 2; leg[18:24][np.abs(x[18:24] % 8 - 4) < 3] = 4; leg[:, 0] = leg[:, -1] = 1
    y, x = grid(62, 26); lintel = band(62, 26, 3); lintel[3:7] = 4; lintel[16:] = 2; lintel[(np.sin(y * 1.5 + 1.2 * np.sin(x * 0.2)) > 0.85)] = 2; lintel[0] = lintel[-1] = 1; lintel[:, 30:32] = 1
    im = Image.new('L', (52, 40)); d = __import__('PIL.ImageDraw', fromlist=['x']).Draw(im); d.polygon([(18, 10), (34, 10), (32, 24), (28, 37), (24, 37), (20, 24)], 4, 1); d.line((18, 13, 8, 12, 3, 3), 4, 4); d.line((34, 13, 44, 12, 49, 3), 4, 4); d.ellipse((20, 15, 24, 20), 1); d.ellipse((28, 15, 32, 20), 1); d.line((25, 31, 25, 35), 1); d.line((27, 31, 27, 35), 1); top = np.array(im)
    kit = dict(leg=leg, lintel=lintel); return kit, gateway(kit, lintel, top), [('leg', -20, 0)]
KITS = {f.__name__: f for f in (meadow, desert, snow, twilight, city, beach, wales, japan, alpine, egypt, norway, jungle, london, rome, petra, india, venice, monaco, hongkong, greece, moon, route, outback)}; KITS.update(volcano=desert, autumn=meadow)

def depth(kit, over):
    """What compose.s has to know of a gateway to show the inner sides of its legs, and what is over the road from below: the distance from the middle to the middle of a leg, half of its width, the height of the middle of
    the beams and half of theirs, or 0 if they have holes at the bottom."""
    leg, beam = kit['leg'], kit['beam']; x = max(x for n, x, _ in over if n == 'leg'); y = min(y for n, _, y in over if n == 'beam'); h = len(beam)
    return x + leg.shape[1] // 2, leg.shape[1] // 2, -(y + (h + 1) // 2), h // 2 if beam[-3:].all() else 0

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
