#!/usr/bin/env python3
"""make_monuments.py: the landmarks as they stand beside the road, turned to it and in perspective, into assets/stages/tones/side_*.png: one for each place. For fast machines with more memory.
As make_landmarks.py, whose shapes some of these are; the gateways' blocks are still cut from the straight pictures of those (blocks.py). Run by hand when a design changes."""
import sys
from multiprocessing import Pool
import numpy as np
import make_scenery as sc, make_landmarks as ml, make_places as pl, make_worlds as mw
from make_scenery import *
from make_landmarks import most, least, gable, drum, courses

def faces(p, x, z, half):
    """For a square tower: how far across the face that a point is on, and whether it is on one at all."""
    front, side = np.abs(p[:, 2] - z) > half - 0.7, np.abs(p[:, 0] - x) > half - 0.7; return np.where(front, p[:, 0] - x, p[:, 2] - z), front | side
def pyramid_roof(x, z, y, half, high, curl=0.0):
    """Four sides that meet at a point; curl: how much its corners turn up."""
    def f(p):
        a, b = np.abs(p[:, 0] - x), np.abs(p[:, 2] - z); d = np.maximum(a, b); corner = np.minimum(a, b) / half
        return np.maximum((d * high / half + p[:, 1] - y - high - curl * corner ** 3 * (d / half) ** 2) / np.hypot(1, high / half), y + curl * corner ** 3 * (d / half) ** 2 - 1.8 - p[:, 1]) * 0.8
    return f

def clocktower():
    def wall(p):
        u, on = faces(p, 0, 0, 20); y = p[:, 1]; c = np.where((np.abs(np.abs(u) - 18.6) < 0.8), 2, courses(p, 7, 11, 2)); lit = (np.abs(np.abs(u) - 7) < 2.6) & (y % 38 > 11) & (y % 38 < 29) & (y < 112); c[lit] = np.where(np.sin(np.floor(y / 38) * 5 + np.sign(u) * 2) > -0.2, 6, 1)[lit]; c[(np.abs(y % 38) < 1.4)] = 4; return c
    def clock(p):
        u, on = faces(p, 0, 0, 22); v = p[:, 1] - 134; r = np.hypot(u, v); c = np.zeros(len(p), int); c[r < 17.6] = 1; c[r < 16] = 4; c[(r < 14.8) & (r > 11.6) & (np.abs(np.sin(6 * np.arctan2(v, u))) < 0.32)] = 1; c[(np.abs(u) < 1.2) & (v > 0) & (v < 12)] = 1; c[(np.abs(v) < 1.2) & (u > 0) & (u < 9)] = 1; c[(np.abs(np.abs(v) - 19.6) < 1.1)] = 6; return c
    f = [Part(box((0, 56, 0), (20, 60, 20), 0.5), 'a89c8c', 0.03, tag=wall), Part(box((0, 134, 0), (22, 21, 22), 0.5), 'c0b4a0', 0.03, tag=clock), Part(box((0, 156, 0), (24, 2, 24), 0.4), 'd0c8b0'), Part(pyramid_roof(0, 0, 158, 22, 26), '566070', 0.2, tag=lambda p: np.where(p[:, 1] % 5 < 1.0, 1, 0)), Part(box((0, 182, 0), (7, 7, 7), 0.4), 'd0c090', tag=6), Part(pyramid_roof(0, 0, 189, 8, 18), '566070', 0.2), Part(rod((0, 204, 0), (0, 214, 0), 0.9), 'e0c050', tag=6)]
    return f + [Part(pyramid_roof(sx * 21, sz * 21, 157, 4, 16), '788090', 0.2) for sx in (-1, 1) for sz in (-1, 1)]
def stave():
    """A church of tarred wood, one roof above another."""
    boards = lambda p: np.where((p[:, 0] + p[:, 2] + 300) % 5 < 0.9, 1, 0); tiles = lambda p: np.where((p[:, 1] % 4.4 < 1.0), 1, 0)
    def lit(y0, half): return lambda p: np.where((np.abs(p[:, 1] - y0) < 4) & (np.abs((p[:, 0] + 100) % 13 - 6.5) < 1.8) & (np.abs(p[:, 0]) < half), 6, boards(p))
    f = [Part(box((0, 13, 0), (40, 17, 30), 0.4), '6a5444', 0.05, tag=lit(16, 34)), Part(pyramid_roof(0, 0, 30, 47, 32), '4a4e60', 0.1, tag=tiles), Part(box((0, 52, 0), (26, 16, 20), 0.4), '7a6250', 0.05, tag=lit(56, 22)), Part(gable(66, 33, 26, 27), '4a4e60', 0.1, tag=tiles), Part(box((0, 96, 0), (12, 12, 12), 0.4), '7a6250', 0.05, tag=lit(98, 9)), Part(pyramid_roof(0, 0, 107, 17, 18), '4a4e60', 0.1, tag=tiles), Part(box((0, 126, 0), (6, 7, 6), 0.4), '7a6250', tag=boards), Part(pyramid_roof(0, 0, 132, 10, 28), '4a4e60', 0.1, tag=tiles), Part(rod((0, 156, 0), (0, 168, 0), 0.9), 'e0c050', tag=6)]
    for z in (-28, 28): f += [Part(blend(1.5, rod((0, 90, z), (0, 99, z * 1.18), 1.8, 1.5), rod((0, 99, z * 1.18), (0, 97, z * 1.42), 2.0, 1.0)), 'b08850', tag=6)]
    f += [Part(box((0, 12, -33), (9, 12, 6), 0.4), '6a5444', tag=lambda p: np.where((np.abs(p[:, 0]) < 4.4) & (p[:, 1] < 16) & (p[:, 2] < -38), 1, boards(p))), Part(gable(23, 13, 12, 9, -33), '4a4e60', 0.1, tag=tiles)]
    return f
def ziggurat():
    """A temple in the jungle: steps, a stair, a house on top, and what grows over it."""
    moss = lambda p: np.where(noise(p, 9, 2) > 0.34, 5, np.where(noise(p, 6, 5) > 0.55, 6, courses(p, 6.5, 12, 1)))
    f = [Part(box((0, 10 + 21 * k, 0), (64 - 12.5 * k, 11.2, 60 - 12.5 * k), 1.0), 'a0a088', 0.03, tag=moss) for k in range(4)] + [Part(lambda p: np.maximum((p[:, 1] - 84 + (-p[:, 2] - 20) * 1.62) * 0.52 + 0.6 * np.sin(p[:, 1] * 1.3), np.maximum(np.abs(p[:, 0]) - 11, p[:, 2] + 14)) * 0.8, 'c0c0a0', 0.03, tag=lambda p: np.where(p[:, 1] % 4.8 < 1.3, 2, 0))]
    def house(p): c = moss(p); c[(np.abs(p[:, 0]) < 6) & (p[:, 1] < 104) & (p[:, 2] < -14)] = 1; c[(p[:, 1] > 108)] = np.where((p[:, 0] + p[:, 2] + 200) % 9 < 4.5, 7, 4)[p[:, 1] > 108]; return c
    return f + [Part(box((0, 97, 4), (20, 14, 19), 0.6), 'b0b098', 0.03, tag=house), Part(box((0, 118, 4), (12, 8, 5), 0.6), 'c0c0a0', tag=lambda p: np.where((np.abs(p[:, 0]) % 8 < 2) & (np.abs(p[:, 1] - 118) < 5), 1, 0))] + [Part(rough(ball((x, 0, -58), (15, 11, 8)), 2, 4), '3a8a40') for x in (-46, 44)]
def pylon():
    """The gate of a temple by the Nile, with flags, and an obelisk before it."""
    def carved(p):
        x, y = p[:, 0], p[:, 1]; a = np.abs(x); f = p[:, 2] < 0; c = np.zeros(len(p), int); c[f & (np.sin(np.floor(y / 3.4) * 7.3 + np.floor(x / 3.0) * 4.1) > 0.45) & (y % 24 > 5) & (y % 3.4 < 2.3)] = 2; c[(y % 24 < 1.1)] = 2; c[y > 98] = np.where((x + p[:, 2] + 300) % 7 < 3.5, 5, 7)[y > 98]; c[(np.abs(y - 97.4) < 1)] = 6; return c
    tower = lambda s: lambda p: np.maximum(np.maximum(np.abs(p[:, 0] - s * 42) - 27 + p[:, 1] * 0.07, np.abs(p[:, 2]) - 17 + p[:, 1] * 0.06), np.maximum(p[:, 1] - 106, -6 - p[:, 1]))
    f = [Part(tower(s), 'e8b878', 0.03, tag=carved) for s in (-1, 1)] + [Part(box((s * 42, 108, 0), (22.5, 3, 13), 0.8), 'f0c890') for s in (-1, 1)] + [Part(box((0, 58, 0), (20, 9, 13), 0.4), 'e8b878', tag=lambda p: np.where((np.hypot(p[:, 0], p[:, 1] - 58) < 5) & (p[:, 2] < 0), 7, np.where((np.abs(p[:, 0]) < 14) & (np.abs(p[:, 1] - 58 - np.abs(p[:, 0]) * 0.1) < 2.4) & (p[:, 2] < 0), 6, 0))), Part(box((0, 25, 4), (17, 28, 6), 0.3), '302018', tag=1)]
    f += [Part(rod((s * x, -4, -20), (s * x, 124, -16), 1.2), 'a87040') for s in (-1, 1) for x in (32, 52)] + [Part(box((s * x + 7, 119, -16), (7, 3.4, 0.7), 0.3), 'e04030', tag=7) for s in (-1, 1) for x in (32, 52)]
    return f + [Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 0] + 20), np.abs(p[:, 2] + 44)) - 6 + p[:, 1] * 0.028, np.maximum((np.maximum(np.abs(p[:, 0] + 20), np.abs(p[:, 2] + 44)) * 2 + p[:, 1] - 92) * 0.45, -4 - p[:, 1])), 'f0b080', 0.05, tag=lambda p: np.where((np.sin(np.floor(p[:, 1] / 3.4) * 5.1) > -0.2) & (np.abs(p[:, 0] + 20) < 2.4) & (p[:, 1] < 76), 2, 0))]
def pagoda():
    f = []; y = 0
    for k in range(4):
        w = 30 - 4.4 * k; high = 21 - 1.4 * k
        def wall(p, y=y, w=w):
            u, on = faces(p, 0, 0, w); v = p[:, 1] - y; return np.where((np.abs(u) < 5) & (v < 13), 1, np.where((np.abs((u + 100) % 9 - 4.5) > 3.6) | (v > 15), 7, 4))
        f += [Part(box((0, y + high / 2, 0), (w, high / 2 + 2, w), 0.4), 'f4ece4', 0.05, tag=wall), Part(pyramid_roof(0, 0, y + high, w + 17, 15, 7), '605868', 0.12, tag=lambda p, y=y + high, w=w: np.where(np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2])) > w + 15, 7, np.where((np.where(np.abs(p[:, 0]) > np.abs(p[:, 2]), p[:, 2], p[:, 0]) + 200) % 6 < 1.4, 1, 0)))]; y += high + 9
    return f + [Part(rod((0, y - 6, 0), (0, y + 30, 0), 1.3, 0.8), 'c8a050', 0.4, tag=6)] + [Part(ball((0, y + 6 + 5 * i, 0), (4.6 - 0.6 * i, 1.4, 4.6 - 0.6 * i)), 'e0b850', 0.4, tag=6) for i in range(5)]
def viaduct():
    """A railway on arches of stone, and a red train."""
    hole = lambda p: np.min([np.where(p[:, 1] < 56, np.abs(p[:, 0] - x) - 17, np.hypot(p[:, 0] - x, p[:, 1] - 56) - 17) for x in (-66, -22, 22, 66)], 0)
    stone = lambda p: np.where(np.abs(hole(p) - 2.4) < 1.0, 4, np.where(np.sin(np.floor(p[:, 1] / 7) * 7.7 + np.floor(p[:, 0] / 11 + 0.5 * np.floor(p[:, 1] / 7)) * 5.1) > 0.7, 4, courses(p, 7, 11, 2)))
    f = [Part(lambda p: np.maximum(np.maximum(np.maximum(np.abs(p[:, 0]) - 90, np.abs(p[:, 2]) - 11), np.maximum(p[:, 1] - 82, -5 - p[:, 1])), -hole(p)), 'a8b0b8', 0.03, tag=stone), Part(box((0, 84, 0), (91, 2.4, 13), 0.4), 'd0d8e0')]
    for x in (-52, -4, 44):
        def side(p, x=x): u = p[:, 0] - x; w = (np.abs(p[:, 1] - 101) < 3.6) & (np.abs((u + 100) % 9 - 4.5) < 3.0) & (np.abs(u) < 19); return np.where(p[:, 1] < 90, 1, np.where(w, 6 if x < 40 else 1, np.where(np.abs(p[:, 1] - 94) < 1, 4, np.where(p[:, 1] > 107.4, 3, 7))))
        f.append(Part(box((x, 98, 0), (22.6, 11, 8), 1.6), 'e03830', 0.3, tag=side))
    return f

NEAR = 250                                      # they are large: seen from further away than a house
MONUMENTS = {'meadow': (ml.church, 0.72), 'autumn': (ml.church, 0.72), 'desert': (ml.arch, 0.68), 'volcano': (ml.arch, 0.62), 'snow': (ml.icecastle, 0.72), 'twilight': (ml.manor, 0.70), 'city': (ml.skyscraper, 0.76), 'beach': (ml.lighthouse, 0.80), 'rome': (pl.colosseum, 0.74), 'petra': (pl.treasury, 0.70), 'india': (pl.mausoleum, 0.74),
             'japan': (pagoda, 0.82), 'alpine': (viaduct, 0.70), 'egypt': (pylon, 0.86), 'norway': (stave, 0.84), 'jungle': (ziggurat, 0.90), 'london': (clocktower, 0.78),
             'venice': (mw.basilica, 0.70), 'monaco': (mw.palace, 0.78), 'hongkong': (mw.twintower, 0.74), 'greece': (mw.temple, 0.78), 'moon': (mw.rocket, 0.72), 'route': (mw.doughnut, 0.80), 'outback': (mw.monolith, 0.72)}
sc.SCENERY.update({'side_' + n: (n, make, 150, 150, scale) for n, (make, scale) in MONUMENTS.items()}); sc.SIDES.update({'side_' + n: (1, 24 if n in ('petra', 'alpine', 'outback') else 30, NEAR) for n in MONUMENTS})
if __name__ == '__main__':
    with Pool() as pool: print(pool.map(draw, ['side_' + n for n in sys.argv[1:] or MONUMENTS], 1))
