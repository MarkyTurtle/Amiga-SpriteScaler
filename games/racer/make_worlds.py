#!/usr/bin/env python3
"""make_worlds.py: draw what stands beside the road in the last row of the tree: Venice, Monaco, Hong Kong, Greece, Route 66 and the outback, and on the moon, which is a hidden one, into assets/stages/.
As make_places.py, whose tools and rules these use. Original designs, of things and not of any one building. Run by hand when a design changes."""
import sys
from multiprocessing import Pool
import numpy as np
import make_scenery as sc
from make_scenery import *
from make_landmarks import courses, drum, gable, least, most, slits, teeth
from make_places import arched, middle, text

def rows(y, first, step, high): return (y > first) & ((y - first) % step < high)
def bays(x, wide, half): return np.abs((x + 50 * wide) % wide - wide / 2) < half
def tyre(x, r, z=-1, y=None, thick=3): return [Part(ball((x, r - 1 if y is None else y, z), (r, r, thick)), '181818', tag=1), Part(ball((x, r - 1 if y is None else y, z - thick * 0.7), (r * 0.45, r * 0.45, 1.4)), 'c0c0c0', tag=3)]

# --- the beach, which is where every race begins
def frond(top, a, long, up, wide=3.8, droop=17):
    """One leaf of a palm: a bow with a comb of points hanging from it."""
    d = np.array([np.cos(np.radians(a)), 0, np.sin(np.radians(a))]); mid = top + d * long * 0.52 + [0, up, 0]; end = top + d * long + [0, up * 0.35 - droop, 0]; leaf = blend(2.5, rod(top, mid, 2.0, wide), rod(mid, end, wide, 0.5))
    comb = lambda p: leaf(p * [1, 1, 1]) + 1.5 * np.abs(np.sin((p - top) @ d * 0.62 + p[:, 1] * 0.35)) - 0.5
    return Part(comb, '58c048', 0.1, tag=lambda p: np.where((np.sin((p - top) @ d * 0.62 + p[:, 1] * 0.35) * 0.5 + (p[:, 1] - top[1]) / 16 > 1.02) & (np.hypot(p[:, 0] - top[0], p[:, 2] - top[2]) > 9), 6, np.where((p[:, 1] - top[1]) < -9 - 4 * np.sin(p[:, 0]), 1, 5)))
CROWN = ((4, 47, 11), (38, 40, 19), (82, 24, 20), (140, 40, 19), (176, 47, 12), (196, 42, 2), (226, 33, 13), (262, 24, 3), (300, 33, 14), (344, 43, 2))
def trunk(*points): return Part(blend(3, *[rod(a, b, r, q) for a, b, r, q in zip(points, points[1:], (5.4, 4.2, 3.4), (4.2, 3.4, 2.8))]), 'c89868', 0.05, tag=lambda p: np.where(np.sin(p[:, 1] * 1.15 + p[:, 0] * 0.2) > 0.45, 2, 0))
def nuts(top): return [Part(ball(top + np.array([x, y, -4.0]), 3.1), 'a86838', 0.3, tag=lambda p: np.where(p[:, 0] % 7 < 1.2, 3, 2)) for x, y in ((-4, -4), (3, -4.6), (0, -8))]
def bigpalm():
    """Tall, and leaning towards the water."""
    top = np.array([12.0, 104, 0]); return [trunk((-10, -4, 0), (-9, 34, 0), (0, 74, 0), top)] + [frond(top, *l) for l in CROWN] + nuts(top)
def palmpair():
    """Two from one root, one each way."""
    a, b = np.array([25.0, 88, 2]), np.array([-22.0, 66, -4]); small = [(q, l * 0.86, u) for q, l, u in CROWN]
    return [trunk((2, -4, 2), (4, 28, 2), (13, 60, 2), a), trunk((-1, -4, -3), (-5, 22, -3), (-13, 46, -4), b)] + [frond(a, *l) for l in small] + [frond(b, *l, droop=16) for l in small] + nuts(a) + nuts(b)
def surfvan():
    """It has been to every beach on this coast, and it shows."""
    body = box((0, 24, 0), (46, 19, 19), 8); paint = lambda p: np.where(p[:, 1] < 23, 7, 4)
    def side(p):
        x, y = p[:, 0], p[:, 1]; c = paint(p); glass = (y > 27) & (y < 38) & (np.abs(x) < 41) & (np.abs((x + 41) % 20.5 - 10.2) < 8.4); c[glass] = 1; c[glass & ((x + y) % 20.5 < 4)] = 4; c[(np.abs(y - 23.5) < 1.2)] = 6; c[(np.abs(x - 6) < 0.6) & (y < 38) & (y > 9)] = 1; c[np.hypot(x + 25, y - 16) < 4] = 6; return c
    def nose(p):
        z, y = p[:, 2], p[:, 1]; c = paint(p); c[(y > 26) & (y < 39) & (np.abs(z) < 15)] = 1; c[(np.abs(z) < 0.9) & (y > 26)] = 4; c[(np.hypot(np.abs(z) - 12, y - 17) < 4.2)] = 6; c[(y > 7) & (y < 10.5)] = 4; return c
    f = [Part(body, 'ffffff', 0.35, 14, tag=lambda p: np.where(np.abs(p[:, 0]) > 42, nose(p), side(p)))]
    for x in (-27, 27): f += tyre(x, 9, z=-18)
    f += [Part(rod((s * 26, 43, -10), (s * 26, 43, 12), 1.0), '402020', tag=1) for s in (-1, 1)]
    for z, c, h, w in ((-9, 6, 46.5, 40), (1, 5, 47.5, 44), (10, 7, 48, 37)): f += [Part(ball((3, h, z), (w, 2.4, 4.6)), 'ffffff', 0.4, tag=lambda p, c=c: np.where(np.abs(p[:, 0] + 12) < 4, 4, c))]
    return f
def tikibar():
    """Straw roof, three stools and something with a cherry in it."""
    straw = lambda p: np.where(np.sin(p[:, 0] * 1.5 + 2 * np.sin(p[:, 1] * 0.7)) > 0.5, 2, np.where(np.sin(p[:, 0] * 1.5 + 2 * np.sin(p[:, 1] * 0.7)) < -0.75, 6, 3))
    f = [Part(rod((s * 34, -3, z), (s * 32, 48, z), 2.4), 'a87040', tag=lambda p: np.where(p[:, 1] % 8 < 1.6, 1, 2)) for s in (-1, 1) for z in (-12, 14)] + [Part(box((0, 13, 0), (32, 14, 9), 1), 'd8a868', tag=lambda p: np.where(np.abs((p[:, 0] + 100) % 6) < 1, 2, 3)), Part(box((0, 28, -2), (36, 1.8, 13), 0.6), 'fff0d8', tag=4), Part(box((0, 34, 15), (31, 12, 1.2), 0.4), '604030', tag=lambda p: np.where((p[:, 1] > 33) & (p[:, 1] < 42) & ((p[:, 0] + 100) % 7 < 3.6), np.array([5, 6, 7, 4])[((p[:, 0] + 100) // 7 % 4).astype(int)], 1))]
    f += [Part(rough(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) * 0.62 + p[:, 1] - 82 + 0.1 * np.abs(p[:, 2]), np.abs(p[:, 2]) * 0.8 + p[:, 1] - 72), 44 + 2.2 * np.sin(p[:, 0] * 1.5) - p[:, 1]) * 0.7, 0.9, 3), 'e0b870', 0.1, tag=straw)]
    for x in (-21, 0, 21): f += [Part(drum(x, -21, 14, 16.4, 5), 'e04030', tag=7), Part(rod((x, -3, -21), (x, 14, -21), 1.1), '604030', tag=2)]
    f += [Part(rod((-12, 30, -8), (-12, 37, -8), 1.4, 2.6), 'ffd030', tag=6), Part(ball((-11, 38, -8), 1.6), 'e04030', tag=7), Part(rod((14, 30, -8), (14, 36, -8), 2.2), '58c048', tag=5), Part(box((0, 58, -19), (17, 5.4, 1), 0.5), 'fff0d8', tag=lambda p: np.where((np.abs(p[:, 0]) > 15.4) | (np.abs(p[:, 1] - 58) > 4), 7, np.where(((p[:, 0] + 40) % 6 < 3.6) & (np.abs(p[:, 1] - 58) < 2.4), 7, 4)))]
    return f
def flamingo():
    """It blew over from the pool."""
    f = [Part(lambda p: (np.hypot(np.hypot(p[:, 0], p[:, 2] * 1.25) - 24, (p[:, 1] - 9) * 1.1) - 9) * 0.8, 'ff5040', 0.5, 16, tag=lambda p: np.where((p[:, 1] > 15.6) & (np.sin(p[:, 0] * 0.5) > 0.3), 4, 7)), Part(blend(2, rod((-24, 14, -4), (-32, 32, -4), 6, 4.6), rod((-32, 32, -4), (-24, 50, -4), 4.6, 4.2), rod((-24, 50, -4), (-31, 58, -4), 4.2, 5)), 'ff5040', 0.5, tag=7), Part(blend(1, rod((-34, 57, -4), (-42, 52, -4), 3.4, 2.4), rod((-42, 52, -4), (-43, 47, -4), 2.4, 0.8)), 'ffffff', tag=lambda p: np.where(p[:, 0] < -40, 1, 4)), Part(ball((-31, 60, -8.4), 1.3), '100808', tag=1)]
    return f + [Part(ball((26, 20, 0), (9, 9, 7)), 'ff5040', 0.4, tag=lambda p: np.where((p[:, 0] + p[:, 1]) % 6 < 1.4, 4, 7))]
def catamaran():
    """Its sail has all the colours that there are."""
    sail = lambda p: np.maximum(np.maximum((p[:, 0] + 4) * 0.92 + (p[:, 1] - 104) * 0.36, -(p[:, 0] + 4)), np.maximum(18 - p[:, 1], np.abs(p[:, 2] - 2 * np.sin(p[:, 1] * 0.05)) - 0.9)); lean = turn(z=-9, about=(0, 0, 0))
    f = [Part(blend(3, ball((0, 6, z), (34, 5, 4.4))), 'ffffff', 0.4, turns=(lean,), tag=lambda p: np.where(p[:, 1] > 6.6, 4, 7)) for z in (-12, 10)] + [Part(box((0, 11, -1), (16, 1.2, 12), 0.4), 'c89868', turns=(lean,), tag=3), Part(rod((-4, 10, 0), (-4, 108, 0), 1.2), '604030', turns=(lean,), tag=2)]
    f += [Part(sail, 'ffffff', turns=(lean,), tag=lambda p: np.array([7, 6, 4, 5, 4, 6, 7, 4])[(np.floor((p[:, 1] + p[:, 0] * 0.5) / 12) % 8).astype(int)]), Part(blend(2, rod((-14, 12, -10), (-20, 26, -10), 3.6, 3.4), ball((-20, 32, -10), 4)), '604030', turns=(lean,), tag=lambda p: np.where(p[:, 1] > 29, 3, 7))]
    return f + [Part(rough(ball((2, 0, -6), (40, 3.4, 15)), 1.4, 5), 'ffffff', tag=4)]

def windsurfer():
    """Hanging on with both hands, and well out of the water."""
    lean = turn(z=16, about=(0, 4, 0)); sail = lambda p: np.maximum(np.maximum((p[:, 0] - 2) * 0.90 + (p[:, 1] - 92) * 0.42, -(p[:, 0] + 3 - 5 * np.sin((p[:, 1] - 14) * 0.041))), np.maximum(16 - p[:, 1] + 0.12 * p[:, 0], np.abs(p[:, 2] + 3.0 * np.sin((p[:, 0] + 3) * 0.09)) - 0.9))
    f = [Part(ball((2, 4, 0), (40, 3.0, 8)), 'ffffff', 0.4, tag=lambda p: np.where(np.abs(p[:, 0] - 14) < 5, 7, np.where(p[:, 0] < -26, 6, 4))), Part(sail, 'ffffff', 0.1, turns=(lean,), tag=lambda p: np.where((p[:, 1] > 34) & (p[:, 1] < 52) & (p[:, 0] < 22) & (p[:, 0] > 4), 4, np.where(np.abs((p[:, 1] - p[:, 0] * 0.6) % 26 - 13) < 1.2, 1, np.array([7, 6, 5, 7])[(np.floor((p[:, 1] - p[:, 0] * 0.6 + 26) / 26) % 4).astype(int)]))), Part(rod((0, 5, 0), (3, 92, 0), 1.1), '302020', turns=(lean,), tag=1), Part(rod((0, 36, -4), (30, 32, -6), 1.2), '302020', turns=(lean,), tag=1)]
    f += [Part(blend(3, rod((-18, 7, -4), (-20, 22, -6), 2.6, 3.0), rod((-8, 7, -4), (-19, 22, -5), 2.6, 3.0), rod((-20, 23, -6), (-25, 40, -7), 4.4, 5)), 'c08058', 0, tag=lambda p: np.where((p[:, 1] > 17) & (p[:, 1] < 27), 7, np.where(p[:, 1] >= 27, 3, 2))), Part(ball((-27, 49, -7), (4.6, 5.2, 4.6)), 'c08058', 0, tag=lambda p: np.where(p[:, 1] > 50, 6, 3)), Part(rod((-23, 41, -9), (-9, 37, -7), 1.8, 1.4), 'c08058', 0, tag=3)]
    return f + [Part(rough(ball((-30, 2, 0), (22, 4.4, 8)), 2.6, 4), 'ffffff', tag=4), Part(rough(ball((20, 1, -5), (24, 2.4, 6)), 1.6, 4), 'ffffff', tag=4)]
def smack():
    """A fishing boat, painted by somebody who had three tins to finish."""
    hull = lambda p: np.maximum((np.abs(p[:, 2]) - 14 * np.sqrt(np.clip(1 - (np.abs(p[:, 0]) / 46) ** 2.4, 0, 1)) * np.clip(p[:, 1] / 16 + 0.5, 0, 1)) * 0.6, np.maximum(np.maximum(p[:, 1] - 17 - 0.006 * p[:, 0] ** 2 - 0.05 * p[:, 0], -p[:, 1]), np.abs(p[:, 0]) - 45)); rim = lambda p: p[:, 1] - 17 - 0.006 * p[:, 0] ** 2 - 0.05 * p[:, 0]
    f = [Part(hull, 'ffffff', 0.1, tag=lambda p: np.where(rim(p) > -2.6, 6, np.where(rim(p) > -9, 4, np.where(rim(p) > -11, 1, 7)))), Part(box((-14, 28, 0), (13, 13, 8), 1.5), 'ffffff', tag=lambda p: np.where((p[:, 1] > 29) & (p[:, 1] < 37) & (((p[:, 0] + 14.5) % 9 < 6.4) | (p[:, 0] > -2)), 1, np.where(p[:, 1] > 39.4, 7, 4))), Part(rod((8, 14, 0), (8, 70, 0), 1.3), '806040', tag=2), Part(rod((8, 24, 0), (36, 52, 0), 1.0), '806040', tag=2), Part(rod((8, 68, 0), (43, 24, 0), 0.5), '302020', tag=1), Part(rod((8, 68, 0), (-44, 22, 0), 0.5), '302020', tag=1), Part(box((14, 66, 0), (6, 3.4, 0.6), 0.2), 'e04030', tag=lambda p: np.where(p[:, 1] > 66, 7, 6))]
    return f + [Part(ball((x, 13, -15), 3.4), 'f0a030', 0.2, tag=6) for x in (-24, 2, 22)] + [Part(rough(ball((0, 0, -6), (50, 3.4, 16)), 1.8, 5), 'ffffff', tag=4)]

# --- the meadows
def cottage2():
    """Whitewash and thatch, with roses round the door."""
    def front(p): x, y = p[:, 0], p[:, 1]; c = np.full(len(p), 4); c[(np.abs(np.abs(x + 2) - 22) < 6.4) & (np.abs(y - 16) < 6)] = 1; g = (np.abs(np.abs(x + 2) - 22) < 6.4) & (np.abs(y - 16) < 6); c[g & ((np.abs(np.abs(x + 2) - 22) < 0.8) | (np.abs(y - 16) < 0.8))] = 4; c[(np.abs(np.abs(x + 2) - 22) < 8.4) & (np.abs(y - 16) < 6) & ~g] = 7; c[arched(p, -2, 6, 20)] = 7; c[(np.abs(x + 2) < 0.5) & (y < 24)] = 1; return c
    thatch = lambda p: np.where(np.sin(p[:, 0] * 1.3 + 1.5 * np.sin(p[:, 1] * 0.5)) > 0.55, 2, np.where(p[:, 1] < 33.5 + np.sin(p[:, 0] * 0.8), 2, 3))
    f = [Part(box((0, 14, 0), (36, 18, 18), 1.5), 'ffffff', 0, tag=lambda p: np.where(p[:, 2] < -16.4, front(p), 0)), Part(rough(lambda p: np.maximum((np.abs(p[:, 2]) * 1.15 + p[:, 1] - 56 + 1.2 * np.cos(p[:, 0] * 0.09)) * 0.65, np.maximum(np.abs(p[:, 0]) - 41 + (p[:, 1] - 30) * 0.12, 29 - p[:, 1])), 1.0, 5), 'd8b070', 0.05, tag=thatch), Part(box((22, 54, 4), (5, 13, 5), 1), 'c07058', tag=lambda p: np.where((p[:, 1] % 5 < 1), 4, 7))]
    bloom = lambda p: np.where(noise(p, 2.2) > 0.32, 7, np.where(noise(p, 2.2, 3) > 0.4, 4, 5)); return f + [Part(rough(ball((x, y, -20), r), 1.4, 3), '58b848', 0, tag=bloom) for x, y, r in ((-34, 3, (10, 9, 7)), (33, 3, (11, 8, 7)), (-10, 24, (5, 9, 3)), (7, 25, (5, 8, 3)), (-1, 30, (9, 4.4, 3)))]
def poppies():
    """A bank of them, and some daisies."""
    f = [Part(rough(ball((0, -2, 0), (44, 13, 14)), 2.6, 5), '58b848', 0, tag=lambda p: np.where(noise(p, 2.4, 1) > 0.25, 5, 6))]; rng = np.random.default_rng(12)
    for k in range(34):
        x = rng.uniform(-40, 40); y = 10 * np.sqrt(max(0, 1 - (x / 44) ** 2)) + rng.uniform(1, 11); z = rng.uniform(-13, -2); r = rng.uniform(2.4, 3.8); f += [Part(ball((x, y, z), (r, r * 0.8, r)), 'ff4030', 0.2, tag=(7, 7, 7, 4)[k % 4]), Part(ball((x, y, z - r * 0.8), r * 0.36), '201010', tag=1 if k % 4 < 3 else 7)]
    return f
def oak():
    """Three hundred years old, and in blossom."""
    f = [Part(rough(blend(4, rod((0, -5, 0), (1, 24, 0), 8, 5.4), rod((1, 24, 0), (-18, 44, 0), 4.4, 2.6), rod((1, 24, 0), (19, 46, 0), 4.4, 2.6)), 1.4, 4), '8a6a4a', 0, tag=lambda p: np.where(noise(p * [1, 0.35, 1], 2.4) > 0.2, 2, 1))]
    lit = lambda p: np.where(noise(p, 3.0, 2) + (p[:, 1] - 64) * 0.022 - p[:, 0] * 0.006 > 0.16, 6, np.where(noise(p, 3.0, 2) + (p[:, 1] - 60) * 0.02 < -0.42, 1, 5))
    return f + [Part(rough(blend(5, *[ball((x, y, z), (r, r * 0.86, r)) for x, y, z, r in ((-30, 52, 0, 18), (-14, 70, 2, 21), (12, 76, 4, 22), (31, 56, 0, 19), (2, 54, -8, 20), (-4, 88, 4, 14))]), 3.0, 4, 5), '70c848', 0, tag=lit)]
def balloon():
    """Tied to the ground while they light the burner."""
    f = [Part(blend(6, ball((0, 82, 0), (35, 34, 35)), rod((0, 62, 0), (0, 42, 0), 22, 8)), 'ff5040', 0.4, 12, tag=lambda p: np.array([7, 4, 7, 6])[(np.floor((np.arctan2(p[:, 0], -p[:, 2]) + 7) * 8 / np.pi) % 4).astype(int)] * (np.abs(p[:, 1] - 82) > 3.4) + 4 * (np.abs(p[:, 1] - 82) <= 3.4)), Part(box((0, 12, 0), (8, 7, 8), 1.4), 'a87040', tag=lambda p: np.where((p[:, 0] + p[:, 1] + 100) % 5 < 1.6, 2, 3))]
    return f + [Part(rod((s * 7, 18, z), (s * 8.6, 42, z), 0.7), '604030', tag=2) for s in (-1, 1) for z in (-7, 7)] + [Part(rod((s * 8, 7, -8), (s * 24, -2, -8), 0.6), '604030', tag=2) for s in (-1, 1)]

# --- Venice
def gondola():
    hull = blend(3, ball((0, 7, 0), (30, 6, 7)), rod((-26, 8, 0), (-42, 22, 0), 3.6, 1.6), rod((26, 8, 0), (40, 18, 0), 3.4, 1.4))
    f = [Part(lambda p: np.maximum(hull(p), p[:, 1] - 11 - np.abs(p[:, 0]) ** 2 * 0.007), '201820', 0.4, tag=lambda p: np.where(np.abs(p[:, 1] - 9 - np.abs(p[:, 0]) ** 2 * 0.007) < 1, 6, 1)), Part(rod((-42, 20, 0), (-42, 33, 0), 1.5), 'd0d0d8', 0.5, tag=4), Part(box((2, 13, 0), (9, 3, 5), 1.5), 'c83020', tag=7)]
    f += [Part(rod((22 + s * 2.4, 12, 0), (22 + s, 28, 0), 2.0, 2.2), '202028', tag=1) for s in (-1, 1)] + [Part(rod((22, 28, 0), (22, 41, 0), 4.4, 4.8), 'ffffff', tag=lambda p: np.where(p[:, 1] % 4 < 1.8, 7, 4)), Part(ball((22, 48, 0), (3.4, 4, 3.4)), 'e8b890', tag=4), Part(ball((22, 51, 0), (7, 1.1, 7)), 'e0c070', tag=6), Part(rod((22, 51, 0), (22, 54, 0), 3.6), 'e0c070', tag=6)]
    return f + [Part(rod((8, 58, -6), (40, -3, -6), 0.9), '906040', tag=2), Part(rod((22, 40, -3), (14, 45, -6), 1.8), 'ffffff', tag=4)]
def mooring(): return [Part(rod((x, -4, z), (x, h, z), 3.2), 'ffffff', tag=lambda p, x=x: np.where((p[:, 1] + (p[:, 0] - x) * 0.8 + 50) % 12 < 6, c, 4)) for x, z, h, c in ((-13, 3, 70, 5), (0, -3, 82, 7), (13, 3, 64, 5))] + [Part(ball((x, h + 2, z), 3.8), 'e0c060', 0.4, tag=3) for x, z, h in ((-13, 3, 70), (0, -3, 82), (13, 3, 64))]
def palazzo():
    """A house on the canal, with pointed windows."""
    def front(p):
        x, y = p[:, 0], p[:, 1]; c = np.zeros(len(p), int); c[np.abs(y % 27 - 1) < 1.2] = 4
        for floor in (30, 57):
            v = y - floor; u = np.abs((x + 130) % 13 - 6.5); w = (v > 2) & (v < 19) & (u < 4.4 - np.maximum(0, v - 12) * 0.62); c[(v > 1) & (v < 21) & (u < 5.8 - np.maximum(0, v - 12) * 0.6)] = 4; c[w] = np.where(np.sin(np.floor((x + 130) / 13) * 7 + floor) > 0.2, 6, 1)[w]
        c[arched(p, -16, 6, 12)] = 1; c[arched(p, 14, 9, 12)] = 1; c[(y < 4)] = 5; return np.where(p[:, 2] < -14, c, 0)
    return [Part(box((0, 42, 0), (33, 46, 16), 0.5), 'd88868', 0.03, tag=front), Part(box((0, 89, 0), (35, 2.4, 18), 0.4), 'f0e0c8', tag=4), Part(gable(91, 36, 9, 17), 'c06040', tag=lambda p: np.where(p[:, 0] % 4 < 1.2, 2, 7))] + [Part(box((14 + 20 * s, 30, -18), (8, 1.4, 3), 0.3), 'f0e0c8', tag=4) for s in (-1, 0)]
def mask():
    """For the carnival."""
    def face(p):
        x, y = p[:, 0], p[:, 1] - 46; c = np.where(np.abs(x) < 1.2, 6, np.where((x > 0) ^ (y > 4), 4, 7)); c[(np.abs(np.abs(x) - 8) / 5.4) ** 2 + ((y - 5) / 2.9) ** 2 < 1] = 1; c[((np.abs(x) - 8) / 7.2) ** 2 + ((y - 5) / 4.4) ** 2 < 1] = np.where(((np.abs(x) - 8) / 5.4) ** 2 + ((y - 5) / 2.9) ** 2 < 1, 1, 6)[((np.abs(x) - 8) / 7.2) ** 2 + ((y - 5) / 4.4) ** 2 < 1]
        c[(np.abs(x) < 5) & (np.abs(y + 12) < 1.7)] = 7; return np.where(p[:, 2] < 1, c, 0)
    f = [Part(rod((0, -4, 2), (0, 28, 2), 2.2), 'd0b060', 0.4, tag=6), Part(ball((0, 46, 0), (17, 21, 8)), 'ffffff', 0.4, tag=face)]
    for k, a in enumerate(np.radians((20, 45, 70, 90, 110, 135, 160))): f.append(Part(blend(2, rod((16 * np.cos(a), 52 + 12 * np.sin(a), 2), (32 * np.cos(a), 54 + 34 * np.sin(a), 4), 2.4, 4.4)), 'ffffff', tag=(7, 5, 6)[k % 3]))
    return f
def lion():
    """A lion with wings, on a column."""
    f = [Part(box((0, 2, 0), (13, 6, 13), 0.6), 'd8c8b0', tag=lambda p: np.where(np.abs(p[:, 1] - 4) < 0.8, 2, 0)), Part(rod((0, 6, 0), (0, 68, 0), 6.4, 5.4), 'b0a0a0', 0.2, tag=lambda p: np.where(noise(p, 5) > 0.6, 2, 0)), Part(box((0, 71, 0), (11, 3.4, 8), 0.8), 'f0e0c8')]
    g = 'c8a050'; return f + [Part(blend(3, ball((2, 84, 0), (12, 5, 5)), ball((-11, 90, 0), (6, 6.4, 5.4)), rod((-8, 82, -2), (-10, 75, -2), 2, 1.8), rod((11, 82, -2), (12, 75, -2), 2.4, 1.8)), g, 0.3, tag=3), Part(blend(2, rod((0, 88, -3), (10, 104, -3), 2.6, 1.4), rod((2, 88, -3), (17, 99, -3), 2.6, 1.4)), 'f0d890', tag=4), Part(rod((13, 85, 0), (19, 93, 0), 1.3), g, tag=3)]
def basilica():
    """A square by the sea: a bell tower, and domes beside it."""
    def brick(p): c = np.where((np.abs(p[:, 0] + 58) % 9 < 1.4) & (p[:, 1] < 112), 2, 0); return c
    def bells(p): c = np.where(bays(p[:, 0] + 58 + 5, 10, 3) & (p[:, 1] > 120) & (p[:, 1] < 134), 1, 4); return np.where(np.abs(p[:, 0] + 58) < 14, c, 4)
    f = [Part(box((-58, 56, 0), (16, 60, 16), 0.4), 'c87858', 0.03, tag=brick), Part(box((-58, 127, 0), (17, 11, 17), 0.4), 'f0e4d0', tag=bells), Part(box((-58, 144, 0), (14, 7, 14), 0.4), 'c87858'), Part(lambda p: np.maximum((np.maximum(np.abs(p[:, 0] + 58), np.abs(p[:, 2])) * 2.4 + p[:, 1] - 186) * 0.38, 150 - p[:, 1]), '5a9a88', tag=lambda p: np.where(p[:, 1] % 6 < 1, 5, 6)), Part(ball((-58, 188, 0), 2.4), 'f0d060', tag=7)]
    def front(p):
        x, y = p[:, 0] - 30, p[:, 1]; c = np.where(np.abs(y - 45) < 1.4, 4, 0)
        for k in range(-2, 3): a = arched(p, 30 + k * 24, 8.6 + (k == 0) * 1.6, 22); b = arched(p, 30 + k * 24, 11, 22); c[b] = 4; c[a] = 1; q = arched(p, 30 + k * 24, 9.4, 58) & (y > 48); c[q] = 6; c[q & (np.abs(p[:, 0] - 30 - k * 24) < 7) & (y < 58)] = 7
        return np.where(p[:, 2] < -20, c, 0)
    f += [Part(box((30, 34, 4), (61, 38, 25), 0.4), 'e8d8c0', 0.03, tag=front)] + [Part(lambda p, k=k: np.maximum(np.maximum(np.abs(p[:, 0] - 30 - k * 24) * 1.1 + p[:, 1] - 88, 70 - p[:, 1]) * 0.7, np.abs(p[:, 2] + 18) - 2), 'f0e4d0', tag=4) for k in range(-2, 3)]
    for x, r, h in ((-6, 15, 84), (30, 20, 92), (66, 15, 84)): f += [Part(drum(x, 8, 70, h, r * 0.86), 'e0d0b8', tag=lambda p, x=x: np.where(bays(p[:, 0] - x, 7, 1.6) & (p[:, 1] > 76), 1, 0)), Part(ball((x, h, 8), (r, r * 1.05, r)), '78a8a0', 0.3, tag=lambda p, x=x: np.where(np.abs((np.arctan2(p[:, 2] - 8, p[:, 0] - x) * 8 / np.pi) % 1 - 0.5) > 0.42, 5, 6)), Part(rod((x, h + r, 8), (x, h + r + 13, 8), 1.2), 'f0d060', tag=7)]
    return f

# --- Monaco
def yacht():
    f = [Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 2]) - 11 + np.maximum(0, -p[:, 0] - 18) * 0.5, np.maximum(p[:, 1] - 17 - np.maximum(0, -p[:, 0]) * 0.12, -p[:, 1] - 3)), np.maximum(p[:, 0] - 46 + (17 - p[:, 1]) * 0.2, -p[:, 0] - 44 - p[:, 1] * 0.55)) * 0.8, 'f8f8ff', 0.4, tag=lambda p: np.where(p[:, 1] < 2.4, 7, np.where(np.abs(p[:, 1] - 12) < 1, 5, 4)))]
    for y, a, b, w in ((21, -18, 38, 9), (31, -6, 32, 8)): f.append(Part(lambda p, y=y, a=a, b=b, w=w: np.maximum(np.maximum(np.abs(p[:, 1] - y - 1) - 5, np.abs(p[:, 2]) - w), np.maximum(p[:, 0] - b, a + (p[:, 1] - y) * 1.1 - p[:, 0])) * 0.8, 'ffffff', 0.4, tag=lambda p, y=y: np.where(np.abs(p[:, 1] - y - 1.4) < 1.9, 1, 4)))
    return f + [Part(rod((10, 36, 0), (17, 54, 0), 1.3), 'e0e0e8', tag=3), Part(rod((8, 47, 0), (22, 47, 0), 1.0), 'e0e0e8', tag=3), Part(ball((14, 41, 0), (4, 3, 4)), 'ffffff', tag=4), Part(box((49, 27, 0), (5, 3.4, 0.7), 0.3), 'e03030', tag=lambda p: np.where(p[:, 1] > 27, 7, 4)), Part(rod((44, 16, 0), (44, 31, 0), 0.8), 'c0c0c0', tag=3)]
def hotel():
    """A grand hotel: balconies, awnings and a green roof."""
    def front(p):
        x, y = p[:, 0], p[:, 1]; c = np.zeros(len(p), int); w = rows(y, 25, 15, 9.5) & (y < 82); c[w & bays(x, 11, 3.2)] = 1; c[rows(y, 24, 15, 1.4) & (y < 82)] = 4; c[rows(y, 25.4, 15, 3) & (y < 82) & bays(x, 11, 4.4) & (x % 2.2 < 1.1)] = 6; c[bays(x, 11, 3.8) & (y < 15) & (y > 1)] = 1; c[(y > 15) & (y < 21)] = np.where(x % 5 < 2.5, 7, 4)[(y > 15) & (y < 21)]; return np.where(p[:, 2] < -14, c, 0)
    f = [Part(box((0, 40, 0), (38, 44, 16), 0.5), 'f0e8d8', 0.03, tag=front), Part(box((0, 84, 0), (40, 1.8, 18), 0.4), 'ffffff', tag=4), Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 37, np.abs(p[:, 2]) - 15) + (p[:, 1] - 84) * 0.42, np.maximum(p[:, 1] - 99, 84 - p[:, 1])), '3a7a60', tag=lambda p: np.where(bays(p[:, 0], 14, 3) & (p[:, 1] < 95) & (p[:, 1] > 87), 6, 5))]
    return f + [Part(ball((s * 30, 99, 0), (8, 10, 8)), '4a9070', tag=5) for s in (-1, 1)] + [Part(rod((s * 30, 107, 0), (s * 30, 116, 0), 1.0), 'f0d060', tag=6) for s in (-1, 1)]
def formula():
    """Open wheels, wings at both ends, and number 27? No: 72."""
    c = 'e03030'; body = blend(3, rod((-42, 7, 0), (-10, 10, 0), 2.4, 6), box((8, 11, 0), (20, 6, 9), 3), rod((14, 18, 0), (34, 15, 0), 5, 3))
    f = [Part(body, c, 0.4, tag=lambda p: np.where((np.abs(p[:, 1] - 11) < 1.2) & (p[:, 0] > -30), 4, np.where((np.hypot(p[:, 0] - 14, p[:, 1] - 12) < 5) & (p[:, 2] < -4), 4, 7))), Part(box((-44, 5, 0), (6, 1.2, 15), 0.5), 'ffffff', tag=4), Part(box((38, 25, 0), (7, 1.6, 14), 0.5), 'ffffff', tag=4), Part(box((38, 20, -13), (7, 7, 0.9), 0.4), c, tag=7), Part(ball((2, 21, 0), (5, 5, 4.6)), 'f0c030', 0.5, tag=lambda p: np.where((p[:, 0] < 0) & (np.abs(p[:, 1] - 21) < 1.6), 1, 6))]
    return f + tyre(-28, 8.4, -12, thick=4) + tyre(28, 9.6, -12, thick=5)
def tyres(): return [Part(lambda p, x=x, y=y: np.hypot(np.maximum(np.hypot(p[:, 0] - x, p[:, 2] - z) - 6.4, 0), np.maximum(np.abs(p[:, 1] - y) - 1.6, 0)) - 2.2, 'ffffff', 0.2, tag=t) for z in (0,) for k, x in enumerate((-36, -18, 0, 18, 36)) for y, t in ((3, 1), (10, 1 if k % 2 else 4), (17, 1), (24, 7 if k % 2 else 4))]
def grandstand():
    def people(p): k = np.sin(np.floor(p[:, 0] / 4.2) * 12.9 + np.floor(p[:, 1] / 7) * 78.2) * 43758.5 % 1; return np.where((p[:, 1] % 7 > 1.6) & (p[:, 0] % 4.2 > 0.9), np.select([k < 0.25, k < 0.5, k < 0.68, k < 0.84], [4, 7, 6, 5], 1), 2)
    return [Part(lambda p: np.maximum(np.maximum(p[:, 1] - 20 - (p[:, 2] + 16) * 1.1, np.abs(p[:, 0]) - 42), np.maximum(np.abs(p[:, 2]) - 16, -3 - p[:, 1])) * 0.65, '808890', 0, tag=lambda p: np.where((p[:, 2] < -15.4) | (p[:, 1] < 14), np.where((p[:, 1] > 5) & (p[:, 1] < 15), 4, 2), people(p))), Part(box((0, 74, -2), (45, 1.8, 20), 0.5), 'ffffff', tag=lambda p: np.where(p[:, 0] % 12 < 6, 7, 4))] + [Part(rod((s * 41, 0, 14), (s * 41, 74, 14), 1.8), 'c0c8d0', tag=3) for s in (-1, 1)]
def palace():
    """Where people come to lose money: two towers, a clock and a great deal of gold."""
    def front(p):
        x, y = np.abs(p[:, 0]), p[:, 1]; c = np.zeros(len(p), int); c[(np.abs(y - 28) < 1.2) | (np.abs(y - 62) < 1.4)] = 4
        for u in (0, 22, 44): c[(np.hypot(0, 0) == 0) & (np.abs(x - u) < 6) & (y > 32) & (y < 50) | (np.hypot(x - u, y - 50) < 6) & (y >= 50)] = 6; c[(np.abs(x - u) < 1) & (y > 32) & (y < 55)] = 2
        for u in (0, 16, 32, 48): c[(np.abs(x - u) < 5) & (y < 20) | (np.hypot(x - u, y - 20) < 5) & (y >= 20)] = 1
        return np.where(p[:, 2] < -22, c, 0)
    def tower(p): x = np.abs(np.abs(p[:, 0]) - 58); y = p[:, 1]; return np.where(p[:, 2] < -20, np.where((x < 5) & ((y > 34) & (y < 58) | (y > 74) & (y < 92)), 6, np.where((np.abs(y - 64) < 1.4) | (np.abs(y - 28) < 1.2), 4, np.where((x < 5) & (y < 20), 1, 0))), 0)
    f = [Part(box((0, 34, 0), (60, 38, 26), 0.4), 'f0e4cc', 0.03, tag=front), Part(box((0, 73, 0), (61, 2.4, 27), 0.4), 'ffffff', tag=4), Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 50, np.abs(p[:, 2]) - 22) + (p[:, 1] - 74) * 0.7, np.maximum(p[:, 1] - 92, 74 - p[:, 1])) * 0.8, '3a7a60', tag=lambda p: np.where(p[:, 1] % 5 < 1, 2, 5))]
    for s in (-1, 1): f += [Part(box((s * 58, 50, -4), (15, 54, 22), 0.4), 'f4ead4', 0.03, tag=tower), Part(box((s * 58, 104, -4), (17, 2, 24), 0.4), 'ffffff', tag=4), Part(ball((s * 58, 106, -4), (14, 19, 14)), '4a9070', 0.3, tag=lambda p: np.where((np.arctan2(p[:, 2] + 4, np.abs(p[:, 0]) - 58) * 3) % 1 < 0.14, 6, 5)), Part(rod((s * 58, 122, -4), (s * 58, 142, -4), 2.2, 0.6), 'f0d060', tag=6)]
    return f + [Part(box((0, 88, -22), (12, 15, 4), 1), 'f4ead4', tag=lambda p: np.where((p[:, 2] < -25) & (np.hypot(p[:, 0], p[:, 1] - 90) < 8.4), np.where((np.hypot(p[:, 0], p[:, 1] - 90) > 7) | (np.abs(p[:, 0]) < 0.8) & (p[:, 1] > 89) | (np.abs(p[:, 1] - 90) < 0.8) & (p[:, 0] > 0) & (p[:, 0] < 5), 1, 4), 0))]

# --- Hong Kong
def junk():
    f = [Part(lambda p: np.maximum(np.abs(p[:, 2]) - 9, np.maximum(p[:, 1] - 12 - (p[:, 0] / 38) ** 2 * 12, np.maximum(-3 - p[:, 1], np.abs(p[:, 0]) - 32 - p[:, 1] * 0.5))) * 0.75, '804030', 0.05, tag=lambda p: np.where(p[:, 1] % 5 < 1, 1, np.where(p[:, 1] - (p[:, 0] / 38) ** 2 * 12 > 9, 6, 2)))]
    for x, w, h, y in ((-20, 15, 46, 18), (8, 21, 66, 16), (30, 10, 34, 24)):
        def sail(p, x=x, w=w, h=h, y=y): u, v = p[:, 0] - x, (p[:, 1] - y) / h; return np.maximum(np.maximum(np.abs(u - 5 * v) - w * (1 - 0.42 * v ** 2) + 1.4 * np.abs(np.sin(v * 18.8)), np.maximum(-v, v - 1) * h), np.abs(p[:, 2] + 3 + 0.004 * u * u) - 0.9) * 0.7
        f += [Part(sail, 'e04030', tag=lambda p, h=h, y=y: np.where(((p[:, 1] - y) / h * 6) % 1 < 0.16, 2, 7)), Part(rod((x, 8, 0), (x + 4, y + h + 5, 0), 1.0), '604030', tag=2)]
    return f
def signs():
    """Neon, one above another, on the front of a narrow house."""
    def front(p): x, y = p[:, 0], p[:, 1]; w = rows(y, 20, 12, 7) & bays(x, 11, 3.6) & (y < 104); k = np.sin(np.floor((x + 100) / 11) * 12.9 + np.floor(y / 12) * 78.2) * 43758.5 % 1; return np.where(p[:, 2] < -11, np.where(w, np.where(k > 0.5, 6, 1), np.where((y < 14) & (np.abs(x) < 18), np.where(y > 11, 7, 6), 0)), 0)
    f = [Part(box((4, 52, 2), (22, 56, 14), 0.4), '584868', 0.05, tag=front)]
    def board(x0, y0, w, h, c, d, seed):
        def face(p): x, y = p[:, 0] - x0, p[:, 1] - y0; edge = (np.abs(x) > w - 1.6) | (np.abs(y) > h - 1.6); u, v = np.floor((x + w) / 2.2), np.floor((y + h) / 2.2); glyph = (np.sin(u * 5.1 + v * 3.7 + seed) + np.sin(v * 9.3 - u * 2.2 + seed * 2) > 0.15) & (np.abs(x) < w - 3) & ((y + h) % 11 > 2.4); return np.where(edge | glyph, c, d)
        return Part(box((x0, y0, -18), (w, h, 1.6), 0.5), 'f04060', glow=0.6, tag=face)
    return f + [board(-20, 78, 7, 24, 7, 1, 1), board(-6, 50, 9, 12, 6, 7, 4), board(20, 66, 6, 22, 6, 1, 8), board(6, 26, 14, 7, 4, 5, 2), board(-24, 36, 8, 12, 4, 5, 6)]
def tram():
    """Narrow, tall, and always full."""
    def side(p):
        x, y = p[:, 0], p[:, 1]; w = bays(x, 9, 3.4) & (np.abs(x) < 34) & ((y > 20) & (y < 30) | (y > 42) & (y < 53)); return np.where(w, np.where(np.sin(np.floor(x / 9) * 9 + y // 20) > 0, 6, 1), np.where((np.abs(y - 36) < 1) | (np.abs(y - 14) < 1), 6, np.where(y < 5, 1, 5)))
    return [Part(box((0, 31, 0), (36, 28, 11), 2.4), '208060', 0.3, tag=side), Part(box((0, 60, 0), (35, 1.8, 11), 0.8), 'd0d0d0', tag=3), Part(box((0, 36, -11.4), (24, 4, 0.8), 0.3), 'f0e0e0', tag=lambda p: np.where(middle('NEON-TEA', 0.98, 33.4)(p), 7, 4)), Part(rod((6, 61, 0), (-10, 78, 0), 0.9), '909090', tag=2), Part(rod((-16, 78, 0), (-4, 78, 0), 0.9), '909090', tag=2)] + tyre(-20, 4.4, -9) + tyre(20, 4.4, -9)
def dimsum():
    """Bamboo baskets, steaming."""
    f = [Part(box((0, 10, 0), (28, 13, 12), 0.6), 'b03838', tag=lambda p: np.where((p[:, 2] < -11) & middle('DIM-SUM', 1.35, 7)(p), 6, np.where(p[:, 1] > 20.4, 4, 7)))]
    for x, n in ((-15, 3), (2, 5), (18, 2)):
        for k in range(n): f.append(Part(drum(x, 0, 23 + 7 * k, 29.4 + 7 * k, 8.4), 'd8b070', 0.1, tag=lambda p: np.where((np.arctan2(p[:, 2], p[:, 0]) * 6) % 1 < 0.2, 2, 3)))
        f.append(Part(ball((x, 23 + 7 * n, 0), (8.4, 4, 8.4)), 'f0d8a0', tag=4))
    return f + [Part(rod((s * 27, 20, 4), (s * 27, 74, 4), 1.4), '903030', tag=2) for s in (-1, 1)] + [Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 1] - 74 + (p[:, 2] + 0) * 0.35) - 1.4, np.abs(p[:, 0]) - 32), np.abs(p[:, 2]) - 18) * 0.9, 'ffffff', tag=lambda p: np.where((p[:, 0] + 100) % 13 < 6.5, 7, 4))] + [Part(ball((x, 62, -12), (4.4, 5, 4.4)), 'f04030', glow=0.4, tag=lambda p: np.where(np.abs(p[:, 1] - 62) > 3.8, 6, 7)) for x in (-20, 20)]
def liondance():
    """Two people in one lion."""
    mane = lambda p: np.where(noise(p, 3) > 0.2, 4, 6)
    f = [Part(rough(ball((-18, 38, 0), (17, 16, 14)), 1.6, 3), 'e04030', tag=lambda p: np.where((p[:, 2] < -9) & (np.hypot(np.abs(p[:, 0] + 18) - 7, p[:, 1] - 43) < 4.2), np.where(np.hypot(np.abs(p[:, 0] + 18) - 7, p[:, 1] - 43) < 2, 1, 4), np.where((p[:, 1] < 33) & (p[:, 2] < -7), np.where(p[:, 1] < 28, 1, np.where(p[:, 0] % 3.4 < 1.7, 4, 7)), 7))), Part(rough(ball((-18, 53, 0), (15, 4, 12)), 1.6, 2), 'ffe080', tag=mane), Part(rough(ball((-18, 26, -2), (15, 4, 12)), 1.6, 2), 'ffe080', tag=mane), Part(cone((-18, 55, -4), (-18, 66, -6), 3), 'f0c040', tag=6)]
    f += [Part(rough(blend(5, rod((-4, 38, 0), (30, 30, 0), 10, 11)), 1.2, 3), 'e04030', tag=lambda p: np.where((p[:, 0] + p[:, 1] * 0.4 + 100) % 11 < 4, 6, 7)), Part(blend(2, rod((38, 34, 0), (46, 46, 0), 2.6, 4)), 'ffe080', tag=mane)]
    return f + [Part(rod((x, -3, z), (x + d, 26, 0), 3.4, 4), 'f0c040', tag=lambda p: np.where(p[:, 1] < 3, 1, np.where(p[:, 1] % 6 < 2, 4, 6))) for x, d, z in ((-22, 2, -4), (-8, -4, 4), (22, 2, -4), (34, -4, 4))]
def twintower():
    """Glass, and a sharp crown on each."""
    def glass(p): x, y = np.abs(p[:, 0]) - 34, p[:, 1]; k = np.sin(np.floor(p[:, 0] / 6) * 12.9 + np.floor(y / 6) * 78.2) * 43758.5 % 1; w = (y % 6 > 1.6) & (p[:, 0] % 6 > 1.3); return np.where(w & (y > 14), np.where(k > 0.72, 6, np.where(k > 0.42, 5, 2)), np.where(y < 12, np.where(p[:, 0] % 12 < 8, 6, 1), 3))
    f = [Part(box((s * 34, 62, 0), (22, 66, 20), 0.4), '6060a0', 0.3, tag=glass) for s in (-1, 1)] + [Part(box((0, 74, 0), (14, 5, 8), 0.4), '9090c0', tag=lambda p: np.where((p[:, 0] % 7 > 2) & (np.abs(p[:, 1] - 74) < 3), 6, 3))]
    for s in (-1, 1): f += [Part(lambda p, s=s: np.maximum((np.maximum(np.abs(p[:, 0] - s * 34), np.abs(p[:, 2])) * 1.5 + p[:, 1] - 162) * 0.55, 128 - p[:, 1]), 'f04070', 0.3, glow=0.3, tag=lambda p: np.where(p[:, 1] % 7 < 1.6, 4, 7)), Part(rod((s * 34, 158, 0), (s * 34, 178, 0), 1.4, 0.7), 'ffffff', glow=0.5, tag=4)]
    return f

# --- Greece
def whitehouse():
    """Whitewash, a blue door and a blue dome, on the edge of a cliff."""
    def front(p): x, y = p[:, 0], p[:, 1]; c = np.zeros(len(p), int); c[arched(p, -18, 6.4, 15)] = 5; c[arched(p, -18, 7.6, 15) & ~arched(p, -18, 6.4, 15)] = 3; c[(np.abs(x - 6) < 5) & (np.abs(y - 20) < 5.4)] = 5; c[(np.abs(x - 6) < 1) & (np.abs(y - 20) < 5.4)] = 4; return np.where(p[:, 2] < -13, c, 0)
    f = [Part(box((-6, 16, 0), (30, 21, 15), 2), 'fffff4', 0, tag=front), Part(box((22, 9, -3), (15, 13, 15), 2), 'fffff4', 0, tag=lambda p: np.where((np.abs(p[:, 0] - 22) < 4) & (np.abs(p[:, 1] - 12) < 4) & (p[:, 2] < -16), 5, 0)), Part(ball((-10, 38, 0), (17, 18, 14)), '2868c0', 0.3, tag=lambda p: np.where((np.arctan2(p[:, 2], p[:, 0] + 10) * 4) % 1 < 0.08, 1, 5)), Part(drum(-10, 0, 34, 40, 17.4), 'fffff4', tag=4)]
    return f + [Part(rod((-10, 55, 0), (-10, 66, 0), 1.1), 'ffffff', tag=4), Part(rod((-13.4, 62, 0), (-6.6, 62, 0), 1.0), 'ffffff', tag=4), Part(rough(ball((34, 23, -14), (6, 5, 4)), 1.2, 2), 'e04030', tag=lambda p: np.where(noise(p, 2) > 0.1, 7, 6)), Part(box((18, 45, 2), (7, 11, 3), 1), 'fffff4', tag=lambda p: np.where((np.hypot(p[:, 0] - 18, np.maximum(0, p[:, 1] - 45)) < 4) & (p[:, 1] > 38), 1, 4)), Part(ball((18, 44, 2), (2.6, 3, 2)), 'e0b050', tag=6)]
def millgr():
    """A round mill with sails of cloth."""
    f = [Part(drum(0, 0, -4, 50, 19, 16), 'fffff4', 0, tag=lambda p: np.where((p[:, 2] < 0) & (np.abs(p[:, 0] - 3) < 4.4) & (p[:, 1] < 16), 5, np.where((p[:, 2] < 0) & (np.abs(p[:, 0] + 6) < 2.6) & (np.abs(p[:, 1] - 32) < 3), 1, 0))), Part(cone((0, 50, 0), (0, 74, 0), 20, 1), 'a89878', tag=lambda p: np.where((np.arctan2(p[:, 2], p[:, 0]) * 7) % 1 < 0.2, 2, 3)), Part(rod((0, 56, -8), (0, 56, -26), 1.4), '806040', tag=2)]
    for k in range(8):
        a = np.radians(45 * k + 12); c, s = np.cos(a), np.sin(a); f.append(Part(rod((0, 56, -24), (34 * c, 56 + 34 * s, -24), 0.8), '806040', tag=2))
        f.append(Part(lambda p, c=c, s=s: (lambda u, v: np.maximum(np.maximum(-v, v - (u - 7) * 0.42), np.maximum(u - 32, np.abs(p[:, 2] + 24) - 0.8)) * 0.8)(p[:, 0] * c + (p[:, 1] - 56) * s, -p[:, 0] * s + (p[:, 1] - 56) * c), 'ffffff', tag=4 if k % 2 else 3))
    return f
def olive():
    f = [Part(rough(blend(4, rod((0, -5, 0), (-4, 18, 0), 8, 5), rod((-4, 18, 0), (-16, 36, 0), 4, 2.4), rod((-4, 18, 0), (14, 38, 0), 4, 2.2)), 1.6, 4), '8a7a68', 0, tag=lambda p: np.where(noise(p * [1, 0.4, 1], 2.4) > 0.3, 2, 3))]
    return f + [Part(rough(blend(4, *[ball((x, y, z), (r, r * 0.74, r)) for x, y, z, r in ((-20, 44, 0, 15), (0, 54, 2, 17), (20, 46, 0, 15), (-4, 42, -8, 12))]), 2.8, 3.2, 5), '7a9a60', 0, tag=lambda p: np.where(noise(p, 2.7, 2) + (p[:, 1] - 46) * 0.03 > 0.08, 6, np.where(noise(p, 2.7, 2) < -0.35, 1, 2)))]
def donkey():
    c = 'a09888'; f = [Part(blend(4, ball((4, 28, 0), (18, 10, 9)), rod((-10, 32, 0), (-20, 46, 0), 6, 4.4)), c, 0), Part(blend(2, ball((-23, 48, 0), (6, 5, 4.4)), rod((-25, 47, 0), (-33, 42, 0), 4, 3.2)), c, 0, tag=lambda p: np.where(p[:, 0] < -31, 4, 0)), Part(ball((-25, 50, -4), 1.2), '100808', tag=1), Part(rod((21, 32, 0), (25, 16, 0), 1.2), '605040', tag=2)]
    f += [Part(rod((-20, 51, s * 2.4), (-17, 63, s * 4), 2.2, 1.2), c, tag=lambda p: np.where(p[:, 2] < 0, 3, 2)) for s in (-1, 1)] + [Part(rod((x, 22, z), (x, -2, z), 2.8, 2.2), c, 0, tag=lambda p: np.where(p[:, 1] < 2, 1, 0)) for x, z in ((-9, -4), (-5, 5), (15, -4), (19, 5))]
    return f + [Part(box((4, 38, 0), (10, 2, 10), 1), 'd04030', tag=lambda p: np.where((p[:, 0] + 100) % 5 < 2, 4, 7)), Part(ball((5, 28, -11), (10, 9, 5)), 'c09050', tag=lambda p: np.where((p[:, 0] % 4 < 1) | (p[:, 1] % 4 < 1), 2, 3)), Part(rough(ball((5, 37, -11), (9, 3.4, 5)), 1, 2), 'f0a030', tag=lambda p: np.where(noise(p, 2) > 0, 7, 6))]
def amphora():
    """As tall as a house, with an old story on it."""
    r = lambda y: np.interp(y, [-4, 2, 6, 14, 34, 50, 60, 68, 74, 84, 88, 92], [11, 11, 6, 10, 21, 24, 21, 11, 7.4, 7.4, 12, 12])
    def story(p):
        y = p[:, 1]; a = np.arctan2(p[:, 0], -p[:, 2]); u = a * 22; c = np.where((y > 74) | (y < 8), 1, 7); c[(np.abs(y - 62) < 1.4) | (np.abs(y - 26) < 1.4)] = 1; c[(y > 64) & (y < 70) & ((u + 200) % 5 < 2.4)] = 1; m = (y > 20) & (y < 25); c[m] = np.where(((u + 200) % 8 < 5.4) ^ (np.abs(y - 22.4) < 1), 1, 7)[m]
        v = y - 28; w = (u + 200) % 26 - 13; man = (np.hypot(w, v - 27) < 3.4) | (np.abs(w - (v - 14) * 0.16) < 3.2) & (v > 10) & (v < 25) | (np.abs(np.abs(w) - (12 - v) * 0.55) < 1.7) & (v > 1) & (v < 12) | (np.abs(v - 20 - w * 0.45) < 1.3) & (np.abs(w) < 10); c[man] = 1; c[(np.hypot(w - 8, v - 18) < 5)] = 1; c[(np.hypot(w - 8, v - 18) < 2.4)] = 4; return c
    f = [Part(lambda p: np.maximum(np.hypot(p[:, 0], p[:, 2]) - r(p[:, 1]), np.maximum(p[:, 1] - 92, -4 - p[:, 1])) * 0.62, 'd86038', 0.3, tag=story)]
    return f + [Part(blend(1.5, rod((s * 8, 82, 0), (s * 21, 80, 0), 2.0), rod((s * 21, 80, 0), (s * 19, 62, 0), 2.0)), '201010', tag=1) for s in (-1, 1)]
def taverna():
    """Two chairs, a table and the best view there is."""
    f = [Part(rod((0, -3, 0), (0, 66, 0), 1.3), 'c0a070', tag=3), Part(lambda p: np.maximum(np.abs((np.hypot(p[:, 0], p[:, 2]) * 0.42 + p[:, 1] - 70)) * 0.9 - 1.1, np.hypot(p[:, 0], p[:, 2]) - 34), '2868c0', tag=lambda p: np.where(np.floor((np.arctan2(p[:, 2], p[:, 0]) + np.pi) * 4 / np.pi) % 2 == 0, 5, 4)), Part(drum(0, 0, 21, 23.5, 15), 'ffffff', tag=lambda p: np.where(((p[:, 0] + 60) % 6 < 3) ^ ((p[:, 2] + 60) % 6 < 3), 5, 4)), Part(rod((5, 23, -5), (5, 31, -5), 1.8, 1.0), '609040', tag=6), Part(rod((-6, 23, -6), (-6, 27, -6), 1.7), 'e04030', tag=7)]
    for x in (-25, 25): f += [Part(box((x, 14, 0), (7, 1.2, 7), 0.4), '2868c0', tag=6), Part(box((x + (7 if x > 0 else -7), 25, 0), (1.2, 11, 7), 0.4), '2868c0', tag=lambda p: np.where(p[:, 1] % 6 < 2.6, 1, 5))] + [Part(rod((x + a, 14, b), (x + a, -3, b), 1.1), '2868c0', tag=5) for a in (-6, 6) for b in (-6, 6)]
    return f
def temple():
    """On its rock since before there was a road."""
    f = [Part(box((0, 4 + 5 * k, 0), (84 - 5 * k, 3.4, 42 - 5 * k), 0.4), 'f4ecd8', tag=lambda p: np.where(p[:, 1] % 5 < 0.9, 2, 0)) for k in range(3)] + [Part(rough(box((0, -8, 0), (90, 10, 47), 3), 2.4, 9), 'b0a088', 0, tag=lambda p: np.where(noise(p, 7) > 0.35, 2, np.where(noise(p, 5, 4) > 0.6, 6, 0)))]
    flutes = lambda x: lambda p: np.where((p[:, 1] < 66) & (np.abs((p[:, 0] - x + 60) % 3.2) < 0.8), 2, 0)
    f += [Part(rod((x, 16, -28), (x, 68, -28), 6.0, 5.0), 'fff4dc', 0, tag=flutes(x)) for x in np.linspace(-66, 66, 8)] + [Part(box((x, 70, -28), (7.4, 2.2, 7), 0.5), 'fffaf0', tag=4) for x in np.linspace(-66, 66, 8)] + [Part(rod((x, 16, 0), (x, 68, 0), 5.6), 'b0a080', 0, tag=2) for x in np.linspace(-57, 57, 7)] + [Part(rod((70, 16, z), (70, 68, z), 5.6), 'e0d0b0', 0) for z in (-8, 12, 30)]
    f += [Part(box((0, 78, 0), (76, 6.4, 34), 0.4), 'fff4dc', 0, tag=lambda p: np.where((p[:, 2] < -33) & (p[:, 1] > 78) & (p[:, 1] < 84), np.where((p[:, 0] + 200) % 14 < 5, np.where((p[:, 0] + 200) % 1.8 < 0.8, 2, 4), np.where(noise(p, 3) > 0.2, 3, 7)), np.where(np.abs(p[:, 1] - 77.4) < 0.8, 2, 0)))]
    return f + [Part(lambda p: np.maximum(np.maximum((np.abs(p[:, 0]) * 0.30 + p[:, 1] - 109) * 0.95, 84.5 - p[:, 1]), np.maximum(np.abs(p[:, 2]) - 34, p[:, 0] + p[:, 1] * 0.5 - 101 + 4 * np.sin(p[:, 1]))), 'fff4dc', 0, tag=lambda p: np.where((p[:, 2] < -33) & (np.abs(p[:, 0]) * 0.30 + p[:, 1] < 104.6) & (p[:, 1] > 87), np.where(noise(p, 4, 2) + 0.2 * np.cos(p[:, 0] * 0.4) > 0.05, 4, 5), 0))]

# --- the moon
def crater(): return [Part(rough(lambda p: np.maximum(np.hypot(np.maximum(np.abs(np.hypot(p[:, 0], p[:, 2] * 1.5) - 24), 0), p[:, 1] * 1.3 + 1) - 11, -4 - p[:, 1]) * 0.8, 1.6, 6, 3), '9898a0', 0, tag=lambda p: np.where(np.hypot(p[:, 0] - 12, p[:, 1] - 5) < 3, 2, 0)), Part(rough(ball((26, 3, -10), (9, 8, 7)), 1.4, 4), 'a0a0a8')]
def moonrock(): return boulder(6, '8c8c98', 'c4c4cc')
def lander():
    """It came down in one piece."""
    gold = lambda p: np.where(noise(p, 3.2) > 0.25, 4, np.where(noise(p, 3.2) < -0.5, 2, 6))
    f = [Part(rough(drum(0, 0, 18, 33, 21, 21), 0.6, 3), 'e0b040', 0.4, tag=gold), Part(blend(3, box((0, 47, 0), (15, 13, 13), 5), ball((-9, 48, -6), (9, 9, 9))), 'c8c8d0', 0.3, tag=lambda p: np.where((p[:, 2] < -9) & (np.abs(np.abs(p[:, 0]) - 6) + np.abs(p[:, 1] - 51) < 4.6), 1, np.where((np.abs(p[:, 0]) < 4) & (np.abs(p[:, 1] - 39) < 4) & (p[:, 2] < -9), 2, 0))), Part(cone((0, 18, 0), (0, 10, 0), 5, 9), '505058', tag=2)]
    for a in np.radians((40, 140, 220, 320)): c, s = np.cos(a), np.sin(a); f += [Part(rod((c * 18, 27, s * 18), (c * 33, 2, s * 33), 1.7), 'e0b040', tag=6), Part(rod((c * 18, 18, s * 18), (c * 31, 6, s * 31), 1.1), 'c0c0c8', tag=3), Part(drum(c * 34, s * 34, -1, 2, 6), 'd0d0d8', tag=3)]
    return f + [Part(rod((10, 59, 0), (14, 70, 0), 0.8), 'c0c0c8', tag=3), Part(ball((15, 72, 0), (5, 2, 5)), 'ffffff', tag=4), Part(box((-22, 44, -4), (5, 3.4, 0.6), 0.2), 'e04030', tag=7)]
def saucer():
    """Here to collect somebody: level, polished, and on its three legs."""
    lamp = lambda p: np.where((np.abs(p[:, 1] - 22) < 2.4) & (np.abs(np.sin(np.arctan2(p[:, 0], -p[:, 2]) * 7)) > 0.6), np.where(np.floor(np.arctan2(p[:, 0], -p[:, 2]) * 7 / np.pi + 0.5) % 2 == 0, 7, 6), 0)
    f = [Part(blend(3, ball((0, 22, 0), (50, 7, 34)), ball((0, 25, 0), (30, 7, 21)), ball((0, 17, 0), (24, 7, 17))), 'd8d8e4', 0.6, 20, tag=lamp), Part(ball((0, 32, 4), (17, 14, 14)), '3070d0', 0.8, 24, tag=lambda p: np.where((p[:, 0] < -5) & (p[:, 0] > -11) & (p[:, 1] > 36), 4, np.where(p[:, 1] < 33.5, 3, 5))), Part(rod((0, 45, 4), (0, 53, 4), 0.9), 'c0c0c8', tag=3), Part(ball((0, 54, 4), 2.2), 'e04030', tag=7)]
    for x, z in ((-22, -8), (22, -8), (0, 14)): f += [Part(rod((x * 0.8, 15, z), (x, 1, z), 1.6), 'a0a0a8', tag=2), Part(drum(x, z, -1, 2, 5), 'd0d0d8', tag=3)]
    return f
def moonbase():
    """Two domes with somebody's lights on, and the tube between them."""
    def shell(x0, r): return lambda p: np.where((p[:, 1] > 8) & (p[:, 1] < 17) & ((np.arctan2(p[:, 2], p[:, 0] - x0) * 14 / np.pi) % 1 < 0.6), 6, np.where((p[:, 1] % 12 < 1) | ((np.arctan2(p[:, 2], p[:, 0] - x0) * 5 / np.pi) % 1 < 0.05), 2, 0))
    return [Part(ball((-20, 0, 2), (27, 33, 25)), 'd0d0dc', 0.2, tag=shell(-20, 27)), Part(ball((30, 0, 0), (18, 22, 17)), 'd0d0dc', 0.2, tag=shell(30, 18)), Part(rod((0, 6, -4), (20, 6, -4), 7), 'b0b0bc', tag=lambda p: np.where(p[:, 0] % 6 < 1.4, 2, 0)), Part(box((-20, 7, -25), (6, 9, 3), 1), 'e06030', tag=lambda p: np.where((np.abs(p[:, 0] + 20) < 4) & (p[:, 1] < 13), 2, 7)), Part(rod((-20, 32, 0), (-20, 48, 0), 0.9), 'c0c0c8', tag=3), Part(ball((-20, 49, 0), 2.4), 'f05030', glow=1, tag=7)]
def dish():
    d = np.array([-0.5, 0.62, -0.6]); d /= np.hypot.reduce(d); c = np.array([0, 50, 0])
    bowl = lambda p: (lambda q: (lambda a: (lambda r: np.maximum(np.abs(a - r * r * 0.012) - 1.2, r - 27) * 0.8)(np.sqrt(np.maximum(0, (q * q).sum(1) - a * a))))(q @ d))(p - c)
    return [Part(bowl, 'e8e8f0', 0.2, tag=lambda p: np.where(np.abs((np.hypot(*((p - c) - ((p - c) @ d)[:, None] * d).T[:2]) + 2) % 9) < 0.8, 3, 4)), Part(rod(c, c + d * 26, 0.9), 'c0c0c8', tag=2), Part(ball(tuple(c + d * 26), 3), 'f05030', tag=7), Part(blend(3, rod((0, 48, 3), (0, 24, 5), 4, 5), rod((0, 24, 5), (0, -4, 5), 5, 11)), 'b0b0bc', tag=lambda p: np.where(np.abs(p[:, 1] - 22) < 1.2, 2, 0)), Part(box((10, 4, -4), (7, 7, 6), 0.6), 'c0c0c8', tag=lambda p: np.where((np.abs(p[:, 1] - 6) < 1.6) & (p[:, 2] < -9), 6, 0))]
def astronaut():
    w = 'f0f0f8'; f = [Part(blend(3, rod((-5, 0, 0), (-4, 20, 0), 4.6, 5), rod((6, 0, 3), (4, 20, 0), 4.6, 5), rod((0, 22, 0), (0, 38, 0), 9, 10), rod((-9, 38, 0), (-20, 46, -3), 4.4, 3.8), rod((-20, 46, -3), (-22, 60, -4), 3.8, 3.4), rod((9, 38, 0), (16, 24, -3), 4.4, 3.8)), w, 0.1, tag=lambda p: np.where((np.abs(p[:, 1] - 12) < 1.4) | (np.abs(p[:, 1] - 53) < 1.4) & (p[:, 0] < -15), 7, 0)), Part(ball((0, 53, 0), (10, 10.6, 10)), w, 0.2), Part(ball((0, 53, -4), (7.6, 6.8, 7.6)), 'e0a030', 0.8, tag=lambda p: np.where(p[:, 1] + p[:, 0] * 0.4 > 55, 4, 6))]
    return f + [Part(box((0, 36, 11), (9, 13, 5), 1.5), 'd0d0dc'), Part(box((0, 34, -9), (5, 3.4, 1.4), 0.4), 'c0c0c8', tag=lambda p: np.where(p[:, 0] < -1, 7, np.where(p[:, 0] > 1.6, 5, 2)))]
def rover():
    f = [Part(box((0, 12, 0), (27, 2.6, 11), 0.8), 'c8c8d0', tag=3), Part(box((-6, 22, 0), (3, 8, 9), 1), 'e0a030', tag=6), Part(box((2, 16, 0), (8, 2.4, 9), 1), 'e0a030', tag=6), Part(box((20, 19, 0), (8, 5, 9), 0.6), 'e8e8f0', tag=lambda p: np.where(np.abs(p[:, 0] - 20) < 1, 2, 4)), Part(rod((-22, 13, 0), (-25, 44, 0), 0.9), 'c0c0c8', tag=3), Part(ball((-26, 45, -1), (9, 3, 9)), 'f0f0f8', tag=lambda p: np.where((p[:, 0] + 100) % 4 < 1, 3, 4)), Part(rod((12, 13, -4), (14, 30, -4), 1), 'c0c0c8', tag=3)]
    return f + tyre(-19, 8, -11) + tyre(19, 8, -11) + [Part(box((14, 33, -4), (4, 3, 3), 0.4), 'e04030', tag=7)]
def rocket():
    """Ready to go home: red and white, and its gantry."""
    def skin(p): x, y = p[:, 0], p[:, 1]; q = np.floor((np.arctan2(p[:, 2], x) + np.pi) / (np.pi / 4)); return np.where((y > 26) & (y < 46), np.where(q % 2 == 0, 7, 4), np.where(np.abs(y - 84) < 2, 2, np.where((np.hypot(x, y - 108) < 6) & (p[:, 2] < 0), np.where(np.hypot(x, y - 108) < 4.2, 5, 6), np.where(y > 134, 7, 4))))
    f = [Part(lambda p: (np.hypot(p[:, 0], p[:, 2]) - 20 * np.interp(p[:, 1], [14, 40, 100, 140, 160, 176], [0.72, 0.95, 1.0, 0.78, 0.42, 0.0])) * 0.8, 'f4f4fc', 0.3, tag=skin), Part(cone((0, 15, 0), (0, 3, 0), 8, 13), '505058', tag=2)]
    for a in np.radians((0, 120, 240)): c, s = np.cos(a), np.sin(a); f.append(Part(lambda p, c=c, s=s: (lambda u, v: np.maximum(np.maximum(np.abs(v) - 1.8, 8 - u), np.maximum(u - 20 - (52 - p[:, 1]) * 0.62, np.maximum(p[:, 1] - 52, 4 + np.maximum(0, 44 - u) * 0.5 - p[:, 1]))) * 0.7)(p[:, 0] * c + p[:, 2] * s, -p[:, 0] * s + p[:, 2] * c), 'e04030', tag=lambda p: np.where(p[:, 1] < 10, 1, 7)))
    f += [Part(rod((x, -3, 14), (x, 150, 14), 1.8), 'c05030', tag=3) for x in (44, 62)] + [Part(rod((44, y, 14), (62, y + 14, 14), 1.1), 'c05030', tag=3) for y in range(0, 140, 14)] + [Part(rod((44, y, 14), (62, y, 14), 1.1), 'c05030', tag=3) for y in range(0, 150, 14)]
    return f + [Part(rod((44, y, 14), (16, y, 4), 1.8), 'f0c030', tag=6) for y in (66, 122)] + [Part(box((8, 0, 6), (66, 4, 30), 0.6), '9090a0', tag=lambda p: np.where((p[:, 2] < -23) & (p[:, 0] % 14 < 7), 6, 2))]

# --- Route 66
def diner():
    def front(p):
        x, y = p[:, 0], p[:, 1]; w = (y > 13) & (y < 27) & (np.abs(x) < 37); c = np.where(w, np.where(bays(x, 12.4, 5.2), 6, 3), np.where((np.abs(y - 9) < 1.6) | (np.abs(y - 31) < 1.6), 7, np.where(y % 3 < 0.9, 3, 4))); c[(np.abs(x) < 6.4) & (y < 29)] = np.where((np.abs(x) < 4) & (y > 11), 6, 7)[(np.abs(x) < 6.4) & (y < 29)]; return c
    f = [Part(box((0, 17, 0), (42, 20, 14), 5), 'd8d8e0', 0.5, tag=front), Part(box((0, 38, 0), (38, 2.4, 11), 1.5), 'e8e8f0', tag=4)]
    return f + [Part(box((4, 54, -2), (28, 11, 2), 3), 'e04838', glow=0.3, tag=lambda p: np.where(middle('EAT', 3.0, 46.4)(p - [4, 0, 0]), 4, np.where((np.abs(p[:, 0] - 4) > 25.6) | (np.abs(p[:, 1] - 54) > 8.8), 6, 7)))] + [Part(rod((4 + s * 18, 38, 0), (4 + s * 18, 45, 0), 1.4), 'a0a0a8', tag=2) for s in (-1, 1)]
def pumps():
    """The last gas for a long time."""
    f = [Part(box((0, 0, 0), (27, 3, 10), 0.6), 'c0b8a8', tag=4)]
    for x, t in ((-13, 7), (13, 5)): f += [Part(box((x, 21, 0), (8, 19, 6.4), 2.4), 'e04030', 0.3, tag=lambda p, x=x, t=t: np.where((p[:, 2] < -5.6) & (np.abs(p[:, 0] - x) < 5.6) & (np.abs(p[:, 1] - 29) < 5), np.where(np.abs(p[:, 1] - 29) < 1.2, 1, 4), np.where(np.abs(p[:, 1] - 18) < 1.2, 4, t))), Part(ball((x, 48, 0), (8.6, 8.6, 5)), 'fff8e0', glow=0.4, tag=lambda p, x=x, t=t: np.where((np.hypot(p[:, 0] - x, p[:, 1] - 48) > 6.8), t, np.where(np.abs(p[:, 0] - x) + np.abs(p[:, 1] - 48) < 4, t, 4))), Part(rod((x, 39, 0), (x, 42, 0), 4), 'c0c0c0', tag=3), Part(blend(1, rod((x + 8.4, 26, -2), (x + 12, 14, -4), 1.2), rod((x + 12, 14, -4), (x + 9.6, 30, -4), 1.2)), '202020', tag=1)]
    return f
def shield():
    """Which road it is."""
    def edge(p): x, y = np.abs(p[:, 0]), p[:, 1] - 52; return np.maximum(np.maximum(x - 21 + 2.6 * np.cos(np.clip(y, -20, 20) * 0.16), y - 21 + np.abs(np.sin(x * 0.15)) * 3), (x * 0.9 - y - 25) * 0.74)
    face = lambda p: np.where(edge(p) > -2.2, 1, np.where(np.abs(p[:, 1] - 63) < 0.9, 1, np.where(middle('US', 1.3, 65)(p) | middle('66', 3.5, 36)(p), 1, 4)))
    return [Part(lambda p: np.maximum(edge(p), np.abs(p[:, 2]) - 1.6) * 0.8, 'f8f4e8', tag=lambda p: np.where(p[:, 2] < -1, face(p), 3)), Part(rod((0, -4, 2), (0, 40, 2), 2.2), '907050', tag=2)]
def motel():
    def face(p):
        x, y = p[:, 0], p[:, 1]; c = np.where((np.abs(x) > 22.4) | (np.abs(y - 72) > 12.4), 6, 5); c[middle('MOTEL', 1.65, 67)(p)] = 4; return c
    arrow = lambda p: np.maximum(np.maximum(np.minimum(np.maximum(np.abs(p[:, 0] + 2 - (p[:, 1] - 92) * 0) - 24, np.abs(p[:, 1] - 93) - 3), (np.abs(p[:, 0] - 26) + np.abs(p[:, 1] - 93) - 11) * 0.7), np.abs(p[:, 2]) - 2), -99)
    return [Part(box((0, 72, 0), (25, 15, 2.2), 2), '306878', glow=0.2, tag=face), Part(arrow, 'e04838', glow=0.4, tag=lambda p: np.where((p[:, 0] + 100) % 5 < 2, 4, 7)), Part(box((0, 48, 0), (17, 6, 1.8), 1), 'f0e8d8', tag=lambda p: np.where(middle('VACANCY', 0.9, 45.4)(p), 7, 4))] + [Part(rod((x, -4, 1), (x, 60, 1), 2.0), 'c0b8a8', tag=3) for x in (-14, 14)] + [Part(lambda p: np.maximum((np.abs(p[:, 0]) + np.abs(p[:, 1] - 108)) * 0.7 - 5 - 3 * np.cos(4 * np.arctan2(p[:, 1] - 108, p[:, 0])), np.abs(p[:, 2]) - 1.6) * 0.6, 'f8f0c0', glow=0.6, tag=4)]
def pickup():
    f = [Part(box((0, 14, 0), (42, 7, 13), 3), '48a0a0', 0.3, tag=lambda p: np.where(np.abs(p[:, 1] - 11) < 1.2, 4, np.where((p[:, 0] < -40) & (np.abs(p[:, 1] - 16) < 2.6), 4, 6))), Part(blend(2, box((-5, 27, 0), (12, 9, 11), 4)), '48a0a0', 0.3, tag=lambda p: np.where((np.abs(p[:, 1] - 28) < 4.6) & (np.abs(p[:, 0] + 5) < 9.4), 1, 6)), Part(box((-30, 20, 0), (11, 5, 11), 3), '48a0a0', 0.3, tag=6), Part(box((25, 24, 0), (16, 6, 10), 0.6), 'c89050', tag=lambda p: np.where(p[:, 1] % 4 < 1, 2, 3))]
    return f + tyre(-26, 8, -12, thick=4) + tyre(25, 8, -12, thick=4)
def watertower():
    f = [Part(drum(0, 0, 58, 90, 19), 'e0d0b0', 0.05, tag=lambda p: np.where((p[:, 2] < 0) & middle('DUSTY', 1.35, 70)(p), 7, np.where((np.arctan2(p[:, 2], p[:, 0]) * 9) % 1 < 0.12, 2, np.where(np.abs(p[:, 1] - 62) < 1, 2, 4)))), Part(lambda p: np.maximum((np.hypot(p[:, 0], p[:, 2]) * 0.75 + p[:, 1] - 106) * 0.75, 90 - p[:, 1]), 'b04838', tag=7), Part(drum(0, 0, 54, 58, 23), '907050', tag=2)]
    for x, z in ((-15, -11), (15, -11), (-15, 11), (15, 11)): f.append(Part(rod((x * 1.3, -4, z * 1.3), (x, 56, z), 1.8), '906848', tag=2))
    return f + [Part(rod((-19, 3, -14), (16, 50, -11), 1.0), '906848', tag=2), Part(rod((19, 3, -14), (-16, 50, -11), 1.0), '906848', tag=2)]
def doughnut():
    """You can see it from two miles away. That is the idea."""
    ring = lambda p: np.hypot(np.hypot(p[:, 0], p[:, 1] - 104) - 38, p[:, 2]) - 19
    icing = lambda p: np.where((p[:, 2] < 5 + 3 * np.sin(np.arctan2(p[:, 1] - 104, p[:, 0]) * 9)), np.where((np.sin(p[:, 0] * 0.75 + np.floor(p[:, 1] / 7) * 9) > 0.86) & (p[:, 1] % 7 < 3), 4, np.where((np.sin(p[:, 0] * 0.65 + np.floor(p[:, 1] / 6) * 5) > 0.88) & (p[:, 1] % 6 < 3), 6, 7)), 3)
    def shop(p): x, y = p[:, 0], p[:, 1]; c = np.where((y > 9) & (y < 27) & bays(x, 19, 7.6), 6, np.where(np.abs(y - 31) < 1.4, 7, 4)); c[(np.abs(x) < 8) & (y < 27)] = 5; c[(y > 33) & (y < 43)] = np.where(middle('DONUTS', 1.4, 34)(p), 7, 4)[(y > 33) & (y < 43)]; return np.where(p[:, 2] < -20, c, 4)
    return [Part(ring, 'e07060', 0.4, tag=icing), Part(box((0, 21, 0), (58, 23, 24), 0.8), 'f0e8d8', tag=shop), Part(box((0, 45, 0), (62, 2.4, 28), 0.6), 'e04838', tag=7), Part(box((0, 48, 0), (22, 4, 12), 1), 'c0b8a8', tag=3)]

# --- the outback
def gumtree():
    f = [Part(blend(3, rod((0, -4, 0), (-4, 36, 0), 4.4, 3.4), rod((-4, 36, 0), (-22, 66, 0), 2.8, 1.5), rod((-4, 36, 0), (16, 74, 0), 2.8, 1.5), rod((6, 56, 0), (27, 60, 0), 1.6, 1)), 'f0e0d0', 0.05, tag=lambda p: np.where(noise(p * [1, 0.5, 1], 4) > 0.42, 3, 4))]
    return f + [Part(rough(ball((x, y, z), (r, r * 0.62, r * 0.8)), 2.6, 3.4, k), '709050', 0.03, tag=lambda p, y=y: np.where(noise(p, 3.4) + (p[:, 1] - y) * 0.08 > 0.1, 6, 5)) for k, (x, y, z, r) in enumerate(((-24, 70, 0, 16), (16, 80, 2, 18), (30, 62, -3, 12), (-6, 84, 2, 12), (-10, 60, -6, 9)))]
def termites(): return [Part(rough(blend(4, rod((0, -5, 0), (2, 52, 0), 14, 4), rod((-12, -5, 0), (-10, 34, 0), 9, 3), rod((12, -5, 2), (13, 26, 2), 8, 3)), 2.8, 5, 2), 'c86838', 0, tag=lambda p: np.where(noise(p, 4.6, 6) > 0.5, 2, 0))]
def kangaroo():
    c = 'c87848'; f = [Part(blend(4, ball((4, 24, 0), (11, 15, 8)), rod((2, 32, 0), (-7, 47, 0), 7, 4.4), rod((10, 16, 0), (30, 3, 2), 5, 2.4), rod((30, 3, 2), (42, 2, 2), 2.4, 1.2)), c, 0.05, tag=lambda p: np.where((p[:, 0] < -2) & (p[:, 1] < 36) & (p[:, 1] > 12), 4, 0)), Part(blend(2, ball((-10, 53, 0), (6, 5, 4.4)), rod((-13, 52, 0), (-19, 49, 0), 3, 2.2)), c, 0.05), Part(ball((-20, 49, 0), 1.6), '201010', tag=1), Part(ball((-11, 55, -4), 1.1), '100808', tag=1)]
    f += [Part(rod((-8, 57, s * 2), (-5, 69, s * 3.4), 2.2, 1.4), c) for s in (-1, 1)] + [Part(blend(2, ball((8, 13, -6), (8, 8, 4)), rod((6, 8, -7), (0, 1, -7), 2.6, 2.2), rod((3, 0, -7), (-14, 0, -7), 2.2, 1.6)), 'b86840', 0.05), Part(blend(1, rod((-6, 38, -5), (-14, 30, -6), 1.9), rod((-14, 30, -6), (-16, 35, -6), 1.6)), c)]
    return f
def roosign():
    def face(p):
        x, y = p[:, 0], p[:, 1] - 56; d = np.abs(x) + np.abs(y); c = np.where(d > 27, 1, 6)
        roo = ((x - 2) / 6) ** 2 + ((y + 1) / 8) ** 2 < 1; roo |= np.hypot(x + 7, y - 11) < 3.4; roo |= np.abs((x + 3) * 0.8 + (y - 6) * 0.6) < 2.6; roo &= (np.abs(x) < 14) & (np.abs(y) < 16); roo |= (np.abs(y + 9 + (x - 8) * 0.35) < 1.6) & (x > 2) & (x < 16); roo |= (np.abs(y + 10) < 1.4) & (x > -9) & (x < 5); roo |= (np.abs(x + 5.4) < 1) & (y > 12) & (y < 18); c[roo & (d < 25)] = 1; return c
    return [Part(lambda p: np.maximum((np.abs(p[:, 0]) + np.abs(p[:, 1] - 56) - 29) * 0.7, np.abs(p[:, 2]) - 1.4), 'f0c030', tag=lambda p: np.where(p[:, 2] < -0.9, face(p), 3)), Part(rod((0, -4, 2), (0, 34, 2), 1.9), 'a09080', tag=3)]
def windpump():
    f = [Part(rod((s * 15, -4, z), (s * 2, 78, 0), 1.3, 1.0), 'c0b0a0', tag=3) for s in (-1, 1) for z in (-9, 9)] + [Part(rod((-15 + k * 3.2, 4 + k * 20, -8 + 2 * k), (15 - k * 3.2 - 3, 22 + k * 20, -8 + 2 * k), 0.8), 'c0b0a0', tag=2) for k in range(4)]
    for k in range(12): a = np.radians(30 * k + 8); c, s = np.cos(a), np.sin(a); f.append(Part(lambda p, c=c, s=s: (lambda u, v: np.maximum(np.maximum(np.abs(v) - 1 - u * 0.17, np.abs(p[:, 2] + 6 + v * 0.3) - 0.8), np.maximum(7 - u, u - 22)) * 0.8)(p[:, 0] * c + (p[:, 1] - 82) * s, -p[:, 0] * s + (p[:, 1] - 82) * c), 'e0d8d0', 0.2, tag=4 if k % 3 else 7))
    return f + [Part(rod((0, 82, -8), (0, 82, 22), 1.6), 'a09080', tag=2), Part(box((24, 82, 4), (9, 8, 0.8), 0.3), 'd04830', tag=7), Part(rod((2, 82, 2), (18, 82, 4), 1.0), 'a09080', tag=2), Part(drum(26, 2, -3, 13, 12), 'a8b0a8', 0.2, tag=lambda p: np.where(p[:, 1] % 4 < 1, 2, 3))]
def roadtrain():
    """A lorry, and what it pulls."""
    f = [Part(box((-39, 28, 0), (11, 19, 12), 2.4), 'd84830', 0.3, tag=lambda p: np.where((np.abs(p[:, 1] - 34) < 6) & (p[:, 0] > -47), 1, np.where(np.abs(p[:, 1] - 18) < 1.6, 4, 7))), Part(box((-56, 18, 0), (8, 9, 10), 2), 'd84830', 0.3, tag=lambda p: np.where(p[:, 0] < -62, np.where(p[:, 1] % 4 < 2, 1, 4), 7)), Part(rod((-27, 20, -10), (-27, 56, -10), 1.8), 'f0f0f0', 0.6, tag=4)]
    for x in (0, 48): f += [Part(box((x, 31, 0), (22, 20, 12), 0.6), 'e8dcc8', 0.05, tag=lambda p, x=x: np.where((p[:, 0] - x + 100) % 5.5 < 1, 3, np.where(np.abs(p[:, 1] - 16) < 1.4, 7, 4))), Part(box((x, 10, 0), (22, 1.6, 9), 0.4), '504848', tag=1)] + tyre(x - 12, 6, -10, thick=4) + tyre(x + 12, 6, -10, thick=4)
    return f + tyre(-56, 6.4, -10, thick=4) + tyre(-36, 6.4, -10, thick=4)
def monolith():
    """One stone, larger than a town, and red in the evening."""
    body = rough(lambda p: (np.sqrt((p[:, 0] / 92) ** 2 + (np.maximum(p[:, 1], 0) / 84) ** 4 + (p[:, 2] / 40) ** 2) - 1) * 38, 3.4, 13, 4); gullies = lambda p: body(p) + 1.7 * np.abs(np.sin(p[:, 0] * 0.21 + 1.3 * noise(p, 30))) ** 3 * np.clip(p[:, 1] / 30, 0, 1)
    f = [Part(lambda p: np.maximum(gullies(p), -5 - p[:, 1]) * 0.8, 'd86038', 0, tag=lambda p: np.where((np.abs(np.sin(p[:, 0] * 0.21 + 1.3 * noise(p, 30))) > 0.965) & (p[:, 1] > 8), 2, np.where(noise(p, 8, 3) > 0.62, 7, 0)))]
    return f + [Part(rough(ball((x, 1, -44), (r, r * 0.6, 7)), 1.6, 3), '789048', tag=lambda p: np.where(noise(p, 3) > 0.1, 6, 5)) for x, r in ((-70, 11), (-38, 8), (22, 9), (58, 12))]

sc.SIDES.update({**{n: (s, *sc.SIGN) for n, s in (('shield', 1), ('motel', -1), ('roosign', -1), ('mask', 1))}, **{n: (s, *sc.HOUSE) for n, s in (('palazzo', 1), ('hotel', 1), ('grandstand', -1), ('whitehouse', 1), ('taverna', -1), ('signs', -1), ('dimsum', 1), ('diner', 1), ('moonbase', 1), ('pumps', -1))},
                 **{n: (s, *sc.CAR) for n, s in (('gondola', -1), ('lion', -1), ('yacht', -1), ('formula', 1), ('tyres', -1), ('junk', 1), ('tram', -1), ('liondance', 1), ('donkey', 1), ('millgr', -1), ('lander', -1), ('dish', 1), ('astronaut', -1), ('rover', 1), ('pickup', -1), ('kangaroo', 1), ('windpump', -1), ('roadtrain', 1))}})
WORLDS = {
    'gondola': ('venice', gondola, 96, 64), 'mooring': ('venice', mooring, 44, 92), 'palazzo': ('venice', palazzo, 84, 108), 'mask': ('venice', mask, 76, 96), 'lion': ('venice', lion, 48, 112), 'basilica': ('venice', basilica, 190, 200),
    'yacht': ('monaco', yacht, 112, 62), 'hotel': ('monaco', hotel, 92, 122), 'formula': ('monaco', formula, 108, 42), 'tyres': ('monaco', tyres, 96, 34), 'grandstand': ('monaco', grandstand, 100, 84), 'palace': ('monaco', palace, 170, 150),
    'junk': ('hongkong', junk, 100, 94), 'signs': ('hongkong', signs, 68, 116), 'tram': ('hongkong', tram, 84, 86), 'dimsum': ('hongkong', dimsum, 72, 84), 'liondance': ('hongkong', liondance, 92, 74), 'twintower': ('hongkong', twintower, 130, 184),
    'bigpalm': ('beach', bigpalm, 96, 128), 'palmpair': ('beach', palmpair, 112, 116), 'surfvan': ('beach', surfvan, 100, 56), 'tikibar': ('beach', tikibar, 92, 88), 'flamingo': ('beach', flamingo, 92, 68), 'catamaran': ('beach', catamaran, 92, 116),
    'windsurfer': ('beach', windsurfer, 92, 100), 'smack': ('greece', smack, 104, 78),
    'cottage2': ('meadow', cottage2, 92, 72), 'poppies': ('meadow', poppies, 92, 28), 'oak': ('meadow', oak, 104, 104), 'balloon': ('meadow', balloon, 80, 120),
    'whitehouse': ('greece', whitehouse, 86, 78), 'millgr': ('greece', millgr, 82, 100), 'olive': ('greece', olive, 84, 76), 'donkey': ('greece', donkey, 76, 72), 'amphora': ('greece', amphora, 56, 100), 'taverna': ('greece', taverna, 80, 78), 'temple': ('greece', temple, 190, 124),
    'saucer': ('moon', saucer, 104, 56), 'crater': ('moon', crater, 90, 30), 'moonrock': ('moon', moonrock, 64, 40), 'lander': ('moon', lander, 86, 80), 'moonbase': ('moon', moonbase, 104, 58), 'dish': ('moon', dish, 72, 86), 'astronaut': ('moon', astronaut, 54, 72), 'rover': ('moon', rover, 78, 54), 'rocket': ('moon', rocket, 170, 184),
    'diner': ('route', diner, 96, 74), 'pumps': ('route', pumps, 64, 64), 'shield': ('route', shield, 54, 80), 'motel': ('route', motel, 72, 122), 'pickup': ('route', pickup, 96, 44), 'watertower': ('route', watertower, 60, 112), 'doughnut': ('route', doughnut, 136, 168),
    'gumtree': ('outback', gumtree, 96, 102), 'termites': ('outback', termites, 56, 62), 'kangaroo': ('outback', kangaroo, 80, 76), 'roosign': ('outback', roosign, 66, 92), 'windpump': ('outback', windpump, 90, 112), 'roadtrain': ('outback', roadtrain, 150, 64), 'monolith': ('outback', monolith, 200, 96)}
SMALLER = {'windsurfer': 0.72, 'smack': 0.72, 'catamaran': 0.76, 'tikibar': 0.86, 'balloon': 0.84, 'cottage2': 0.9}                 # (for the memory)
sc.SCENERY.update({n: (*v, SMALLER.get(n, 0.98)) for n, v in WORLDS.items()})
if __name__ == '__main__':
    with Pool() as pool: print(pool.map(draw, sys.argv[1:] or list(WORLDS), 1))
