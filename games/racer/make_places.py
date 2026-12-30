#!/usr/bin/env python3
"""make_places.py: draw what stands beside the road in Rome, Petra, India and at the funfair, the corn, and the signs for things that nobody can buy, into assets/stages/.
As make_scenery.py, whose palettes, tools and rules these use. Run by hand when a design changes."""
import sys
from multiprocessing import Pool
import numpy as np
import make_scenery as sc
from make_scenery import *
from make_landmarks import courses, drum, gable, least, most, slits, teeth
from make_panel import LETTERS

def arched(p, x, half, spring, z=0): d = np.abs(p[:, 0] - x); return (d < half) & (p[:, 1] < spring + np.sqrt(np.maximum(0, half * half - d * d)))
def text(string, size, x0, y0, wide=1.0):
    """As lettered, with any letter; wide: how much wider than tall a dot is."""
    rows = [''.join(LETTERS[c].split()[j].ljust(4, '.') + '.' for c in string) for j in range(len(LETTERS['A'].split()))]; bits = np.array([[d == '#' for d in r] for r in rows]); n = len(rows)
    def f(p): i, j = np.floor((p[:, 0] - x0) / size / wide).astype(int), n - 1 - np.floor((p[:, 1] - y0) / size).astype(int); ok = (i >= 0) & (i < bits.shape[1]) & (j >= 0) & (j < n); return ok & bits[np.clip(j, 0, n - 1), np.clip(i, 0, bits.shape[1] - 1)]
    return f, (bits.shape[1] - 1) * size * wide
def middle(string, size, y0, wide=1.0): return text(string, size, -(len(string) * 5 - 1) * size * wide / 2, y0, wide)[0]

# --- the meadows
def rock(): return [Part(rough(blend(5, ball((-13, 8, 0), (22, 20, 16)), ball((12, 5, -4), (20, 16, 14)), box((3, 16, 3), (13, 15, 11), 5)), 2.4, 6.5, 6), lambda p: np.where((noise(p, 8, 3) + p[:, 1] * 0.03 > 0.95)[:, None], colour('6a9048'), np.where((noise(p, 5, 1) > 0.35)[:, None], colour('b4aa98'), colour('8c867c'))), 0.04)]
def oak():
    f = [Part(blend(4, rod((0, -5, 0), (0, 34, 0), 6, 4), rod((0, -5, 0), (8, -4, -4), 4, 2), rod((0, 28, 0), (-14, 50, 0), 3.4, 2), rod((0, 28, 0), (15, 52, 0), 3.4, 2)), '80705c', 0.04, tag=lambda p: np.where(noise(p * [1, 0.3, 1], 2.2) > 0.55, 2, 0))]
    return f + [Part(rough(blend(4, *[ball((x, y, z), (r, r * 0.86, r)) for x, y, z, r in ((-20, 52, 0, 15), (19, 54, 1, 15), (0, 70, 2, 18), (-9, 62, -8, 13), (12, 64, -9, 12), (0, 48, -8, 13))]), 2.6, 4.2, 9), '4a9a3c', 0.04, tag=lambda p: np.where(noise(p, 3.4, 4) + 0.02 * (p[:, 1] - 56) > 0.0, 6, 5))]
def keep():
    """What is left of a castle: a round tower."""
    wall = drum(0, 0, -4, 74, 17, 15.5); top = teeth(drum(0, 0, 72, 90, 18.5), 84, 9, 0, 0, 0)
    def stones(p): x = np.arctan2(p[:, 0], -p[:, 2]) * 17; q = np.stack([x, p[:, 1], p[:, 2]], -1); return np.where(slits(np.stack([x, p[:, 1]], -1), ((-3, 50), (12, 32))) > 0, 1, np.where((np.abs(x + 3) < 5.4) & (p[:, 1] < 15 - (x + 3) ** 2 * 0.12), 1, courses(q, 7.0, 12.0)))
    return [Part(wall, lambda p: np.where((noise(p, 7, 2) > 0.35)[:, None], colour('9a9484'), colour('b8b0a0')), 0.03, tag=stones), Part(top, 'c0b8a8', 0.03, tag=lambda p: np.where(np.abs(p[:, 1] - 73.4) < 1.2, 2, 0)), Part(rough(ball((-14, 4, -10), (8, 12, 6)), 1.4, 3), '4a9040', tag=lambda p: np.where(noise(p, 3) > 0.1, 6, 5))]

# --- Rome
def stonepine():
    """An umbrella pine: a bare trunk, and all of its green at the top."""
    f = [Part(blend(4, rod((-3, -4, 0), (1, 38, 0), 4, 3), rod((1, 38, 0), (-15, 62, 0), 2.6, 1.6), rod((1, 38, 0), (17, 62, 0), 2.6, 1.6)), '8a6048', 0.05)]
    return f + [Part(rough(blend(4, *[ball((x, y, z), (r, 9, 13)) for x, y, z, r in ((-20, 68, 0, 15), (0, 74, -2, 19), (21, 69, 1, 14))]), 2.0, 4.6, 3), lambda p: np.where((p[:, 1] + 5 * noise(p, 5, 2) > 71)[:, None], colour('94b850'), colour('346838')), 0.03)]
def cypress(): return [Part(rod((0, -4, 0), (0, 8, 0), 2.4), '7a5040'), Part(rough(lambda p: (np.hypot(p[:, 0], p[:, 2]) - 11 * np.sin(np.clip((p[:, 1] - 3) / 92, 0, 1) ** 0.62 * np.pi) ** 0.8) * 0.7, 1.5, 3.4, 5), lambda p: np.where((noise(p, 4, 1) > 0.25)[:, None], colour('8cb04c'), colour('2c6034')), 0.03)]
def forum():
    """Three columns that still stand, with a piece of what they carried."""
    f = [Part(rod((x, -4, 0), (x, h, 0), 5.6, 5.0), 'e8d8b8', 0.05, tag=lambda p, x=x: np.where(np.abs((p[:, 0] - x + 60) % 3.4) < 0.9, 2, 0)) for x, h in ((-24, 66), (-3, 66), (18, 66), (38, 26))]
    f += [Part(box((x, 69, 0), (7.6, 3, 7), 0.8), 'f8ecd0') for x in (-24, -3, 18)] + [Part(box((x, 1, 0), (8, 4, 8), 0.8), 'd8c8a8') for x in (-24, -3, 18, 38)]
    return f + [Part(box((-3, 78, 0), (30, 6, 7), 0.6), 'f0e0c0', tag=lambda p: np.where(np.abs(p[:, 1] - 75) < 0.8, 2, np.where((p[:, 1] > 77) & (p[:, 1] < 81) & (p[:, 0] % 6 < 3), 3, 0)))]
def statue():
    """An emperor, sure of the way."""
    c = 'f4ead8'; f = [Part(box((0, 12, 0), (14, 17, 11), 0.8), 'c8b490', tag=lambda p: np.where((p[:, 2] < -10) & (np.abs(p[:, 0]) < 9) & (np.abs(p[:, 1] - 14) < 6), np.where(np.abs((p[:, 1] - 14) % 4 - 2) < 0.8, 2, 4), 0)), Part(box((0, 30, 0), (16, 2, 13), 0.6), c)]
    f += [Part(blend(3, rod((-4, 33, 0), (-3, 50, 0), 3.4, 4), rod((5, 33, 2), (3, 50, 0), 3.4, 4), rod((0, 50, 0), (0, 68, 0), 8, 9), rod((-8, 69, 0), (-20, 78, -4), 3.4, 2.4), rod((-20, 78, -4), (-26, 88, -5), 2.4, 1.6), rod((9, 68, 0), (13, 52, -3), 3.4, 2.6)), c, 0.1), Part(ball((0, 82, 0), (5.4, 6.6, 5.6)), c, 0.1)]
    return f + [Part(blend(3, rod((9, 68, 3), (14, 40, 4), 5, 6), rod((-6, 58, -6), (10, 46, -6), 3, 4)), 'c85028', tag=lambda p: np.where(np.sin(p[:, 0] * 1.4 + p[:, 1] * 0.4) > 0.7, 2, 7))]
def fountain():
    f = [Part(drum(0, 0, -4, 9, 32), 'd0c0a0', 0.05, tag=lambda p: np.where(np.abs(p[:, 1] - 5) < 0.9, 2, 0)), Part(drum(0, 0, 8.6, 10, 28.5), 'ffffff', tag=lambda p: np.where(np.sin(p[:, 0] * 0.8) + np.sin(p[:, 2] * 0.9) > 0.8, 3, 4)), Part(blend(2, rod((0, 6, 0), (0, 30, 0), 5, 3), ball((0, 33, 0), (17, 3.4, 13))), 'e0d0b0'), Part(rod((0, 34, 0), (0, 48, 0), 2.6, 2), 'e0d0b0')]
    for s in (-1, 1):
        for k in range(6): t = k / 5; f.append(Part(ball((s * (3 + 20 * t), 50 + 16 * t - 48 * t * t, -5), (2.4, 3.6, 2.2)), 'ffffff', tag=4))
    return f + [Part(ball((0, 54, 0), (3, 6, 3)), 'ffffff', tag=4)]
def casa():
    """A house in Trastevere: ochre and shutters."""
    def front(p):
        x, y = p[:, 0], p[:, 1]; c = np.zeros(len(p), int); shut = (y > 26) & ((y - 26) % 22 < 13) & (y < 64); w = np.abs((x + 33) % 22 - 11); c[shut & (w < 7.5)] = 5; c[shut & (w < 3.6)] = 1; c[(np.abs(y - 21) < 1.0)] = 2; c[arched(p, -13, 6, 11)] = 1; c[arched(p, 13, 9, 9)] = 1
        c[(np.abs(x - 13) < 13) & (y > 14) & (y < 20)] = np.where((x + 40) % 5.2 < 2.6, 7, 4)[(np.abs(x - 13) < 13) & (y > 14) & (y < 20)]; return np.where(p[:, 2] < -12, c, 0)
    return [Part(box((0, 32, 0), (31, 37, 14), 0.6), 'e0a868', 0.03, tag=front), Part(gable(69, 36, 11, 18), 'c85830', tag=lambda p: np.where(p[:, 0] % 4.4 < 1.2, 2, 7)), Part(box((-8, 25, -16), (8, 1.2, 3), 0.3), 'a08060')] + [Part(ball((x, 27.5, -17), 2.6), 'a0c048', tag=6 if k % 2 else 7) for k, x in enumerate((-14, -10, -6, -2))]
def scooter():
    c = 'c84828'; f = [Part(wheel((x, 7.5, 0), 5.2, 2.6), '181418', tag=1) for x in (0,)]
    seat = turn(y=62); g = [Part(ball((-13, 14, 0), (12, 9, 6.5)), c, 0.4, tag=lambda p: np.where((p[:, 1] < 8.5), 1, 7)), Part(ball((-13, 6, 0), (6.6, 6.6, 3)), '181418', tag=1), Part(ball((19, 6, 0), (6.6, 6.6, 3)), '181418', tag=1), Part(blend(2, rod((-4, 7, 0), (10, 7, 0), 3.0), rod((10, 7, 0), (15, 30, 0), 3.6, 2.6)), c, 0.3, tag=7), Part(ball((19, 12, 0), (7, 4.4, 4)), c, 0.3, tag=7), Part(blend(1, box((-13, 24, 0), (10, 2.4, 4.4), 1.6), ball((-20, 25, 0), 3)), '402820', tag=1), Part(rod((14, 32, -8), (14, 32, 8), 1.4), '909090', tag=3), Part(ball((18, 30, 0), (3, 3.4, 3.4)), 'fff0d0', tag=4), Part(box((-22, 19, 0), (3, 4, 4), 1), 'fff0d0', tag=4)]
    return g
def pizzeria():
    """A slice as tall as a man."""
    def face(p):
        x, y = p[:, 0], p[:, 1]; c = np.where((np.abs(x) > 25.5) | (y > 72) | (y < 25), 7, 4); half = (y - 37) * 0.62; slice_ = (np.abs(x) < half) & (y > 37) & (y < 66); c[slice_] = 6; c[slice_ & (y > 61)] = 3; c[slice_ & (half - np.abs(x) < 1.6)] = 2
        for a, b, r in ((-5, 56, 3.4), (6, 57, 3.2), (0, 47, 3.0)): c[np.hypot(x - a, y - b) < r] = 7
        c[(np.hypot((x + 1) * 0.6, y - 52) < 1.6)] = 5; c[middle('PIZZA', 1.7, 27.5)(p)] = 1; return np.where(p[:, 2] < -1.1, c, 0)
    return [Part(box((0, 48.5, 0), (28, 26, 1.8), 0.5), '703828', tag=face)] + [Part(rod((x, -4, 1), (x, 24, 1), 1.8), '705040') for x in (-18, 18)]
def legion():
    """On guard since the year 80."""
    f = [Part(rod((s * 4, -3, 0), (s * 4, 20, 0), 2.8, 3.4), 'e8b088', tag=lambda p: np.where(p[:, 1] % 5 < 1.4, 2, 4)) for s in (-1, 1)] + [Part(rod((0, 20, 0), (0, 30, 0), 9, 8), 'c03820', tag=lambda p: np.where(p[:, 0] % 4 < 1.2, 2, 7)), Part(blend(2, rod((0, 31, 0), (0, 45, 0), 8, 8.6), rod((-11, 46, 0), (11, 46, 0), 4)), 'c0b8a0', 0.5, tag=lambda p: np.where((p[:, 1] % 4.4 < 1.2) & (p[:, 1] < 46), 2, 0)), Part(ball((0, 57, 0), (5, 5.6, 5)), 'e8b088', tag=lambda p: np.where((p[:, 2] < -3) & (np.abs(np.abs(p[:, 0]) - 2) < 0.8) & (np.abs(p[:, 1] - 57.5) < 0.8), 1, 4)), Part(lambda p: np.maximum(ball((0, 59, 0), (6.6, 7, 6.6))(p), 58.6 - p[:, 1]), 'd0c8a8', 0.5, tag=3)]
    f += [Part(lambda p: np.maximum(np.hypot(p[:, 0], p[:, 1] - 63) - 11, np.maximum(np.abs(p[:, 2]) - 1.6, 64 - p[:, 1])), 'd83820', tag=7), Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 0] + 11) - 9, np.abs(p[:, 1] - 26) - 16), np.abs(p[:, 2] + 10 - (p[:, 0] + 11) ** 2 * 0.03) - 1.4) * 0.8, 'c83820', tag=lambda p: np.where((np.abs(np.abs(p[:, 0] + 11) - 7.4) < 1) | (np.abs(np.abs(p[:, 1] - 26) - 14) < 1) | (np.hypot(p[:, 0] + 11, p[:, 1] - 26) < 3.4), 4, 7)), Part(rod((14, -2, -4), (14, 74, -4), 1.1), '906040', tag=3), Part(cone((14, 74, -4), (14, 84, -4), 2.4), 'e0e0d8', tag=4)]
    return f
def colosseum():
    """Four storeys of arches, and the piece that fell."""
    def front(p):
        x, y = p[:, 0], p[:, 1]; a = np.degrees(np.arctan2(x, -p[:, 2])); u = np.abs((a + 180) % 12 - 6); level = y % 31; c = np.zeros(len(p), int); hole = (y < 93) & (u < 3.4) & (level > 4) & (level < 18 + 6 * np.sqrt(np.maximum(0, 1 - (u / 3.4) ** 2))); c[hole] = 1; c[hole & (u > 2.6)] = 2; c[(level > 27.5) & (y < 96)] = 4; c[(level > 26.4) & (level < 27.6) & (y < 96)] = 2
        c[(y > 99) & (np.abs((a + 180) % 24 - 12) < 1.8) & (np.abs(y - 107) < 3.4)] = 1; return c
    outer = lambda p: np.maximum((np.hypot(p[:, 0] / 1.35, p[:, 2]) - 62), np.maximum(p[:, 1] - np.where(p[:, 0] < 22, 120, np.where(p[:, 0] < 48, 93 - (p[:, 0] - 22) * 0.2, 62)), -6 - p[:, 1])) * 0.55
    inner = lambda p: np.maximum((np.hypot(p[:, 0] / 1.35, p[:, 2]) - 56), np.maximum(p[:, 1] - 76, -6 - p[:, 1])) * 0.6
    return [Part(outer, 'd0b088', 0.02, tag=front), Part(inner, 'a08060', 0.02, tag=front)]

# --- Petra
def layers(p, k=0.0): return 1.5 * np.sin(p[:, 1] * 0.42 + 2.4 * noise(p, 16, k)) + 1.2 * noise(p, 6, k)
def rock_paint(p): v = np.sin(p[:, 1] * 0.33 + 2.6 * noise(p, 15, 2)); return np.where((v > 0.45)[:, None], colour('f0b088'), np.where((v < -0.5)[:, None], colour('8c4038'), colour('c87050')))
def cliff():
    """A piece of the canyon's wall: as high as it can be."""
    return [Part(lambda p: (blend(8, box((-14, 46, 6), (36, 62, 20), 8), box((26, 36, 0), (24, 52, 18), 8), box((-34, 20, -8), (18, 34, 14), 8))(p) + 1.1 * layers(p) + 3.4 * np.sin(p[:, 0] * 0.21 + 1.6 * np.sin(p[:, 1] * 0.05))) * 0.7, rock_paint, 0.02)]
def tomb():
    """A front carved from the rock, with nothing but a room behind it."""
    def front(p):
        x, y = np.abs(p[:, 0]), p[:, 1]; c = np.zeros(len(p), int); c[(x < 26) & (y < 68)] = 3; col = (np.abs(x - 11) < 2.7) | (np.abs(x - 22) < 2.7); c[col & (y < 40)] = 4; c[(np.abs(x - 11 - 2.7) < 0.7) & (y < 40)] = 2; c[(np.abs(x - 22 - 2.7) < 0.7) & (y < 40)] = 2
        c[(x < 27) & (y > 40) & (y < 45)] = 4; c[(x < 27) & (np.abs(y - 40) < 0.8)] = 1; top = 45 + (27 - x) * 0.55; c[(y > 45) & (y < top)] = 3; c[(y > top - 2.2) & (y < top) & (y > 45)] = 4; c[(y > top) & (y < top + 1.4) & (x < 28)] = 1; c[(x < 6) & (y < 27)] = 1; c[(x > 6) & (x < 7.6) & (y < 28.6)] = 4; c[(x < 7.6) & (y > 27) & (y < 28.6)] = 4
        c[(x < 3) & (y > 61) & (y < 71)] = 4; return np.where(p[:, 2] < -20, c, 0)
    return [Part(lambda p: (box((0, 44, 8), (45, 60, 20), 8)(p) + 1.4 * layers(p, 3) * (np.abs(p[:, 0]) > 27) + 3.0 * np.sin(p[:, 0] * 0.17 + 1)) * 0.7, rock_paint, 0.02), Part(box((0, 31, -19), (29, 42, 5), 0.5), 'd88860', 0.02, tag=front)]
def oleander(): return [Part(rough(blend(5, ball((-13, 12, 0), (15, 14, 11)), ball((9, 16, 2), (16, 17, 12)), ball((22, 8, -3), (11, 11, 9))), 1.8, 3.6, 4), '4a8050', 0.03, tag=lambda p: np.where((np.sin(p[:, 0] * 1.05 + 1) * np.sin(p[:, 1] * 1.15) * np.sin(p[:, 2] * 0.7 + 1) > 0.34), 7, np.where(noise(p, 4) > 0.1, 5, 0)))]
def jars():
    f = []
    for x, z, h, c in ((-17, 0, 1.0, 'c87048'), (16, 2, 0.85, 'd89868'), (1, -9, 0.7, 'e8b080')): f += [Part(blend(3, ball((x, 13 * h, z), (11 * h, 14 * h, 11 * h)), rod((x, 24 * h, z), (x, 33 * h, z), 4.4 * h, 5 * h)), c, 0.2, tag=lambda p, h=h: np.where(np.abs(p[:, 1] - 17 * h) < 1.5, 7, np.where(np.abs(p[:, 1] - 13 * h) < 1.0, 1, 0))), Part(ball((x, 36.5 * h, z), (4.4 * h, 1.6, 4.4 * h)), '100808', tag=1)]
    return f
def lizard():
    """A cobra, out of its basket."""
    f = [Part(drum(0, 0, -4, 20, 15, 18), 'c89858', tag=lambda p: np.where((np.floor(p[:, 1] / 4) + np.floor((np.arctan2(p[:, 0], p[:, 2]) + 4) * 5)) % 2 == 0, 3, 6)), Part(ball((0, 21, 0), (17, 2, 17)), '201008', tag=1)]
    return f + [Part(blend(3, rod((4, 20, 0), (-3, 34, 0), 4), rod((-3, 34, 0), (2, 48, -2), 4, 4), ball((2, 54, -2), (11, 11, 3.4)), ball((2, 64, -5), (5, 4.4, 6))), '487850', 0.1, tag=lambda p: np.where((np.abs(np.abs(p[:, 0] - 2) - 2.6) < 1.0) & (np.abs(p[:, 1] - 65) < 1) & (p[:, 2] < -7), 7, np.where((p[:, 2] < -3) & (np.abs(p[:, 0] - 1) < 3.4) & (p[:, 1] > 22) & (p[:, 1] < 60), np.where(p[:, 1] % 4.4 < 1.4, 5, 6), 5)))]
def treasury():
    """What stands at the end of the canyon."""
    def lower(p):
        x, y = np.abs(p[:, 0]), p[:, 1]; c = np.full(len(p), 3); c[(x < 8) & (y < 44)] = 1; 
        for a in (13, 24, 40, 52): d = p[:, 0] * 0 + x - a; c[(np.abs(d) < 3.6) & (y < 62)] = 4; c[(d > 2.2) & (d < 4.2) & (y < 62)] = 2; c[(np.abs(d) < 5) & (y > 56) & (y < 62)] = 4
        c[(y > 62) & (y < 70)] = 4; c[(np.abs(y - 62) < 0.9)] = 1; c[(np.abs(y - 66) < 0.7)] = 2; c[(x > 8) & (x < 10) & (y < 46)] = 2; return np.where(p[:, 2] < -2, c, 0)
    f = [Part(lambda p: (box((0, 66, 22), (84, 104, 20), 6)(p) + 2 * layers(p, 1) + 2.6 * np.sin(p[:, 0] * 0.13)) * 0.7, rock_paint, 0.02), Part(box((0, 34, 0), (60, 38, 6), 0.4), 'e89878', tag=lower), Part(gable(71, 36, 14, 8), 'e89878', tag=lambda p: np.where((np.abs(p[:, 0]) * 14 / 36 + p[:, 1] - 85 > -3), 4, np.where(p[:, 2] < -7, 2, 3)))]
    def upper(p): x, y = np.abs(p[:, 0]), p[:, 1]; c = np.full(len(p), 3); c[(np.abs(x - 32) < 2.6) | (np.abs(x - 50) < 2.6)] = 4; c[(np.abs(x - 35.4) < 0.9) | (np.abs(x - 53.4) < 0.9)] = 2; c[(x > 36) & (x < 47) & (y < 112)] = 2; c[y > 116] = 4; c[np.abs(y - 116) < 0.8] = 1; return np.where(p[:, 2] < 0, c, 0)
    return f + [Part(box((s * 42, 102, 3), (15, 19, 6), 0.4), 'e89878', tag=upper) for s in (-1, 1)] + [Part(gable(121, 17, 11, 7, z=3, x=s * 42), 'e89878', tag=4) for s in (-1, 1)] + [Part(drum(0, 2, 84, 118, 15), 'f0a888', tag=lambda p: np.where(np.abs((np.degrees(np.arctan2(p[:, 0], -p[:, 2] + 2)) + 180) % 36 - 18) < 5, 4, np.where((p[:, 1] > 114), 4, 3))), Part(cone((0, 118, 2), (0, 137, 2), 19, 3), 'f8c0a0', tag=0), Part(ball((0, 142, 2), (5, 7, 5)), 'f8c0a0', tag=4)]

# --- India
def elephant():
    """Dressed for a feast."""
    g = '988088'; f = [Part(blend(6, ball((0, 34, 6), (21, 19, 20)), ball((0, 44, -14), (13, 14, 10))), g, 0.05), Part(blend(3, rod((0, 38, -23), (0, 18, -29), 5.4, 3.4), rod((0, 18, -29), (7, 9, -33), 3.4, 2.4), rod((7, 9, -33), (13, 13, -34), 2.4, 1.8)), g, 0.05, tag=lambda p: np.where((p[:, 1] > 22) & (np.abs(p[:, 0]) < 2) & (p[:, 1] % 5 < 2.4), 7, 0))] + [Part(ball((s * 19, 44, -10), (11, 14, 3.4)), 'a08890', turns=(turn(y=-s * 24, about=(s * 12, 44, -10)),), tag=lambda p, s=s: np.where(np.hypot((p[:, 0] - s * 19) / 11, (p[:, 1] - 44) / 14) > 0.8, 6, 0)) for s in (-1, 1)]
    f += [Part(rod((s * 12, 24, z), (s * 12, -2, z), 6.4, 5.4), g, 0.05, tag=lambda p: np.where(np.abs(p[:, 1] - 4) < 1.5, 6, 0)) for s in (-1, 1) for z in (-8, 14)] + [Part(rod((s * 6, 32, -23), (s * 9, 23, -31), 1.9, 0.9), 'fff8e8', tag=4) for s in (-1, 1)] + [Part(ball((s * 6, 46, -22), 1.3), '000000', tag=1) for s in (-1, 1)]
    f += [Part(lambda p: np.maximum(ball((0, 36, 7), (23, 20, 15))(p), 30 - p[:, 1]), 'd83050', tag=lambda p: np.where(p[:, 1] < 34, 6, np.where(np.sin(p[:, 0] * 0.9) * np.sin(p[:, 1] * 0.9 + p[:, 2]) > 0.55, 6, 7))), Part(ball((0, 55, -20), (6, 5, 5)), 'f0b030', tag=lambda p: np.where(np.hypot(p[:, 0], p[:, 1] - 54) < 2, 7, 6))]
    return f + [Part(box((0, 58, 7), (11, 2, 9), 0.6), 'f0b030', tag=6)] + [Part(rod((s * 9, 58, z), (s * 9, 74, z), 1.1), 'f0b030', tag=6) for s in (-1, 1) for z in (0, 14)] + [Part(lambda p: np.maximum(ball((0, 74, 7), (13, 12, 12))(p), 74 - p[:, 1]), 'd83050', tag=lambda p: np.where(np.abs((np.arctan2(p[:, 0], 7 - p[:, 2]) + 4) % 0.7 - 0.35) < 0.1, 6, 7)), Part(ball((0, 87, 7), 2), 'f0b030', tag=6)]
def tuktuk():
    y = 'f0b030'; f = [Part(ball((x, 5, z), (3, 7, 7)), '181018', tag=1) for x, z in ((-16, 12), (16, 12), (0, -16))] + [Part(blend(4, box((0, 15, 6), (20, 9, 16), 4), box((0, 16, -13), (11, 10, 6), 4)), '2f8050', 0.2, tag=lambda p: np.where(np.abs(p[:, 1] - 20) < 1.4, 6, np.where((p[:, 2] < -16) & (np.hypot(p[:, 0], p[:, 1] - 15) < 3.6), 4, 5)))]
    f += [Part(rod((s * 17, 22, 18), (s * 16, 42, 16), 1.4), y, tag=6) for s in (-1, 1)] + [Part(rod((s * 11, 24, -14), (s * 14, 42, -9), 1.4), y, tag=6) for s in (-1, 1)] + [Part(box((0, 32, 12), (15, 10, 1), 0.5), '302028', tag=1), Part(box((0, 32, -13), (10.5, 7, 0.8), 0.4), 'c0e0f0', 0.3, tag=lambda p: np.where((p[:, 0] + p[:, 1]) % 14 < 4, 4, 3)), Part(ball((0, 42, 3), (20, 7, 20)), y, tag=lambda p: np.where((p[:, 1] < 41.5), np.where(p[:, 0] % 5 < 2.5, 7, 4), 6))]
    return f + [Part(ball((s * 12, 17, -15.5), 2.6), 'ffffff', tag=4) for s in (-1, 1)]
def banyan():
    f = [Part(blend(4, *[rod((x, -4, z), (x * 0.5, 34, z * 0.5), r, r * 0.8) for x, z, r in ((0, 0, 7), (-11, 3, 3), (10, -2, 3.4), (-20, -3, 1.8), (21, 2, 1.8), (28, 0, 1.3))]), '9a7060', 0.03, tag=lambda p: np.where(np.sin(p[:, 0] * 1.6 + np.sin(p[:, 1] * 0.3)) > 0.75, 2, 0))]
    return f + [Part(rough(blend(5, ball((-19, 50, 0), (23, 16, 16)), ball((18, 52, 1), (23, 17, 16)), ball((0, 63, -2), (24, 17, 16))), 2.4, 4.8, 7), '2f8058', 0.03, tag=lambda p: np.where((p[:, 1] + 8 * noise(p, 5, 3) > 57) & (noise(p, 3.4, 5) > -0.1), 5, np.where(noise(p, 4, 1) > 0.2, 5, 1)))]
def chhatri():
    """A pavilion with a dome."""
    c = 'f8ece8'; f = [Part(box((0, 2, 0), (28, 6, 20), 0.6), 'c08878', tag=lambda p: np.where(np.abs(p[:, 1] - 5) < 0.9, 4, 0))] + [Part(rod((x, 8, z), (x, 36, z), 2.5), c, tag=lambda p: np.where((p[:, 1] < 11) | (p[:, 1] > 33), 4, 0)) for x in (-21, -7, 7, 21) for z in (-13,)] + [Part(rod((x, 8, 12), (x, 36, 12), 2.2), '987880') for x in (-14, 0, 14)]
    f += [Part(box((0, 39, 0), (31, 3, 22), 0.6), c, tag=lambda p: np.where(np.abs(p[:, 1] - 37) < 0.9, 2, 4)), Part(drum(0, 0, 41, 46, 19), 'd09888', tag=lambda p: np.where(p[:, 0] % 6 < 2, 7, 0))]
    return f + [Part(blend(3, ball((0, 56, 0), (20, 15, 19)), cone((0, 62, 0), (0, 78, 0), 11, 1)), c, 0.1), Part(rod((0, 76, 0), (0, 86, 0), 1.2, 0.6), 'f0b030', tag=6), Part(ball((0, 80, 0), 2.2), 'f0b030', tag=6)]
def spices():
    """A stall with heaps of every colour, under a striped roof."""
    f = [Part(box((0, 12, 0), (32, 5, 13), 0.6), '906050', tag=lambda p: np.where((p[:, 2] < -12) & (p[:, 0] % 8 < 1), 1, 0))] + [Part(rod((x, -4, z), (x, 52, z), 1.5), '806050') for x in (-30, 30) for z in (-10, 10)]
    f += [Part(cone((x, 16, -3), (x, 29, -3), 7.4, 0.8), 'ffffff', tag=c) for x, c in ((-23, 7), (-8, 6), (8, 5), (23, 7))] + [Part(cone((x, 16, 8), (x, 32, 8), 7, 0.8), 'ffffff', tag=c) for x, c in ((-15, 6), (0, 7), (15, 4))]
    roof = lambda p: np.maximum(np.abs(p[:, 1] - 54 + (np.abs(p[:, 2] + 2) * 0.4) + 1.2 * np.abs(np.sin(p[:, 0] * 0.35))) - 1.6, np.maximum(np.abs(p[:, 0]) - 34, np.abs(p[:, 2] + 2) - 17)) * 0.8
    return f + [Part(roof, 'ffffff', tag=lambda p: np.where((p[:, 0] + 40) % 10 < 5, 7, 4))]
def peacock():
    f = [Part(lambda p: np.maximum(np.maximum(np.hypot(p[:, 0], (p[:, 1] - 16) * 0.96) - 40, 14 - p[:, 1]), np.abs(p[:, 2] - 4) - 1.6), '2f8058', tag=lambda p: (lambda r, a: np.where((np.abs(r - 34) < 3.4) & (np.abs((a + 0.11) % 0.27 - 0.13) < 0.06), 6, np.where((np.abs(r - 26) < 2.6) & (np.abs(a % 0.27 - 0.13) < 0.06), 6, np.where((np.abs(a % 0.135 - 0.067) < 0.012) | (r > 38.6), 1, 5))))(np.hypot(p[:, 0], (p[:, 1] - 16) * 0.96), np.arctan2(p[:, 1] - 16, p[:, 0]) + 4))]
    f += [Part(blend(3, ball((0, 16, -5), (8, 9, 9)), rod((0, 20, -10), (0, 38, -11), 4, 2.8), ball((0, 40, -12), 3.8)), '4060a0', 0.2, tag=lambda p: np.where((np.abs(np.abs(p[:, 0]) - 2) < 1) & (np.abs(p[:, 1] - 41) < 1) & (p[:, 2] < -13), 1, np.where(noise(p, 3) > 0.3, 3, 2))), Part(cone((0, 39, -15), (0, 38, -20), 1.4), 'f0b030', tag=6)] + [Part(rod((s * 3, -2, -5), (s * 3, 8, -5), 1.1), 'c08050', tag=3) for s in (-1, 1)]
    return f + [Part(rod((x * 0.3, 43, -12), (x, 50, -12), 0.6), 'f0b030', tag=6) for x in (-4, 0, 4)]
def mausoleum():
    """White marble, four towers, and the most beautiful dome there is."""
    c = 'f8f0f0'
    def front(p):
        x, y = np.abs(p[:, 0]), p[:, 1]; k = np.zeros(len(p), int); k[(x < 17) & (y > 8) & (y < 58)] = 4; k[(np.abs(x - 17) < 0.9) & (y > 8) & (y < 59)] = 2; k[(np.abs(y - 58.5) < 0.9) & (x < 18)] = 2; niche = lambda a, h, b, t: (np.abs(x - a) < h) & (y > b) & (y < t - (np.abs(x - a) / h) ** 2 * h * 0.9); k[niche(0, 11.5, 8, 50)] = 3; k[niche(0, 9.5, 8, 45)] = 2; k[niche(0, 5, 8, 26)] = 1
        for b in (10, 34): k[niche(29, 6.4, b, b + 20)] = 3; k[niche(29, 5, b, b + 17)] = 2
        return np.where(p[:, 2] < -18, k, 0)
    f = [Part(box((0, 2, 0), (84, 6, 34), 0.5), 'd8c8c8', tag=lambda p: np.where((np.abs(p[:, 1] - 6.4) < 0.9), 4, np.where((p[:, 2] < -33) & (p[:, 0] % 7 < 1), 2, 0))), Part(box((0, 33, 0), (39, 27, 20), 5), c, tag=front)]
    f += [Part(drum(0, 0, 58, 74, 17), c, tag=lambda p: np.where(np.abs(p[:, 1] - 72) < 0.9, 6, 0)), Part(blend(4, ball((0, 90, 0), (23, 21, 21)), cone((0, 100, 0), (0, 122, 0), 13, 0.8)), c, 0.12), Part(rod((0, 120, 0), (0, 134, 0), 1.3, 0.5), 'f0b030', tag=6)]
    for s in (-1, 1): f += [Part(drum(s * 26, 0, 58, 68, 7), c, tag=lambda p: np.where(p[:, 0] % 4 < 1.4, 2, 0)), Part(blend(2, ball((s * 26, 74, 0), (9, 8, 8)), cone((s * 26, 78, 0), (s * 26, 88, 0), 5, 0.6)), c, 0.1), Part(drum(s * 72, 0, 6, 92, 5.6, 4.4), c, tag=lambda p: np.where((np.abs(p[:, 1] % 28 - 24) < 1.4) & (p[:, 1] < 90), 2, 0)), Part(ball((s * 72, 97, 0), (6, 6, 6)), c, 0.1), Part(rod((s * 72, 101, 0), (s * 72, 108, 0), 0.9), 'f0b030', tag=6)]
    return f

# --- the farm
def corn():
    """A field of maize, that goes right up to the road."""
    f = [Part(box((0, 13, 8), (46, 17, 9), 2), '3a6028', tag=lambda p: np.where(np.sin(p[:, 0] * 1.3) + np.sin(p[:, 1] * 0.9 + p[:, 0] * 0.4) > 0.9, 5, 1))]; rnd = np.random.default_rng(5)
    for k in range(17):
        x = -45 + 5.6 * k + rnd.uniform(-1, 1); z = (-8, 2, -3)[k % 3]; h = rnd.uniform(38, 47); lean = rnd.uniform(-2, 2)
        f.append(Part(rod((x, -4, z), (x + lean, h, z), 1.5, 1.0), '6a9038', tag=5)); f.append(Part(rod((x + lean, h, z), (x + lean * 1.6, h + 7, z), 1.3, 0.4), 'e8c070', tag=6 if k % 2 else 3))
        for s, y in ((-1, h * 0.38), (1, h * 0.55), (-1, h * 0.74)): f.append(Part(blend(1, rod((x, y, z), (x + s * 5, y + 7, z - 2), 1.5, 1.2), rod((x + s * 5, y + 7, z - 2), (x + s * 10, y + 1, z - 3), 1.2, 0.3)), '7aa840', tag=lambda p, k=k: np.where(noise(p, 3, k) > 0.3, 3, 5)))
        if k % 2: f.append(Part(ball((x + 2, h * 0.5, z - 3), (2.4, 5.4, 2.2)), 'f0b030', tag=6))
    return f

# --- the funfair, by the sea
def helter():
    """A helter-skelter."""
    f = [Part(rod((0, -4, 0), (0, 78, 0), 17, 10), 'ffffff', tag=lambda p: np.where((p[:, 0] < -99), 0, np.where((np.degrees(np.arctan2(p[:, 0], -p[:, 2])) + 360) % 40 < 20, 7, 4))), Part(cone((0, 80, 0), (0, 100, 0), 13, 0.8), 'f0c030', tag=lambda p: np.where((np.degrees(np.arctan2(p[:, 0], -p[:, 2])) + 360) % 60 < 30, 7, 6)), Part(rod((0, 98, 0), (0, 108, 0), 0.9), 'ffffff', tag=4), Part(box((4, 106, 0), (4.4, 2.4, 0.6), 0.2), 'e03040', tag=7)]
    def slide(p):
        a = np.arctan2(p[:, 0], -p[:, 2]) / (2 * np.pi); y = p[:, 1]; r = 17 - 7 * np.clip(y / 78, 0, 1); k = (y - 26 * a + 260) % 26; return np.maximum(np.maximum(np.abs(k - 13) - 2.8, np.abs(np.hypot(p[:, 0], p[:, 2]) - r - 4) - 4.4), np.maximum(y - 72, 1 - y)) * 0.55
    return f + [Part(slide, '4060c0', tag=lambda p: np.where((p[:, 1] - 26 * np.arctan2(p[:, 0], -p[:, 2]) / (2 * np.pi) + 260) % 26 > 14.4, 6, 2))]
def carousel(t):
    """Horses, up and down and round; t: 0 or 1."""
    f = [Part(drum(0, 0, -4, 7, 36), 'e03848', tag=lambda p: np.where(np.abs(p[:, 1] - 4) < 1.2, 6, 7)), Part(drum(0, 0, 6, 46, 9), 'fff0c0', tag=lambda p: np.where((np.degrees(np.arctan2(p[:, 0], -p[:, 2])) + 360) % 60 < 30, 6, 4))]
    for k in range(7):
        a = np.radians(-78 + 26 * k + (0, 13)[t]); x, z = 28 * np.sin(a), -28 * np.cos(a) * 0.8; y = 18 + 4 * np.sin(k * 1.9 + 3 * t); c = (4, 6, 4, 7, 4, 2, 4)[k]; f += [Part(rod((x, 6, z), (x, 46, z), 0.9), 'f0c030', tag=6), Part(blend(1.4, ball((x, y, z), (6.4, 3.6, 2.6)), rod((x + 5, y + 1, z), (x + 8, y + 8, z), 2.2, 1.6), rod((x + 8, y + 8, z), (x + 12, y + 6.4, z), 1.7, 1.1), rod((x - 5, y - 1, z), (x - 8, y - 7, z), 1.4, 0.8), rod((x + 4, y - 1, z), (x + 8, y - 6, z), 1.4, 0.8)), 'ffffff', tag=c), Part(ball((x, y + 3.6, z), (2.6, 1.4, 2.8)), 'e03040', tag=1)]
    scallop = lambda p: np.maximum(np.hypot(p[:, 0], p[:, 2]) - 39, np.maximum(p[:, 1] - 52, 45.6 + 1.8 * np.sin(np.arctan2(p[:, 0], -p[:, 2]) * 24) - p[:, 1])) * 0.7
    seg = lambda p: (np.degrees(np.arctan2(p[:, 0], -p[:, 2])) + 360 + 12 * t) % 24 < 12
    return f + [Part(scallop, 'ffffff', tag=lambda p: np.where(np.abs(p[:, 1] - 51) < 1, 6, np.where(seg(p), 7, 4))), Part(rod((0, 50, 0), (0, 70, 0), 34, 4) if False else (lambda p: np.maximum(np.hypot(p[:, 0], p[:, 2]) - 39 + (p[:, 1] - 52) * 1.75, 51 - p[:, 1]) * 0.5), 'ffffff', tag=lambda p: np.where(seg(p), 7, 4)), Part(ball((0, 75, 0), 3), 'f0c030', tag=6), Part(rod((0, 74, 0), (0, 84, 0), 0.8), 'ffffff', tag=4), Part(box((4, 82, 0), (4, 2.2, 0.6), 0.2), '4060c0', tag=2)]
def bigwheel(t=0):
    hub = np.array([0, 58, 0]); f = [Part(rod((s * 20, -4, 4), (0, 58, 4), 2), 'ffffff', tag=4) for s in (-1, 1)]
    ring = lambda r, w: lambda p: np.hypot(np.hypot(p[:, 0], p[:, 1] - 58) - r, p[:, 2]) - w
    f += [Part(ring(40, 1.5), 'e03848', tag=lambda p: np.where((np.degrees(np.arctan2(p[:, 0], p[:, 1] - 58)) + 360 + 9 * t) % 18 < 9, 7, 6)), Part(ring(33, 0.9), 'ffffff', tag=2), Part(ball(hub, (6, 6, 3)), 'f0c030', tag=6)]
    for k in range(8):
        a = np.radians(45 * k + 11 + 22 * t); d = np.array([np.sin(a), np.cos(a), 0]); q = hub + 40 * d; f += [Part(rod(hub, q, 0.9), 'ffffff', tag=3), Part(box(q + [0, -5, -2], (4.8, 3.6, 3), 1.4), 'ffffff', tag=(7, 6, 5, 2)[k % 4]), Part(box(q + [0, 1.4, -2], (5.4, 1.1, 3.4), 0.6), 'ffffff', tag=4)]
    return f
def candyfloss():
    """A stall, with a pink cloud on a stick as tall as it is."""
    f = [Part(box((0, 12, 0), (27, 17, 12), 0.6), 'ffffff', tag=lambda p: np.where((p[:, 2] < -11) & (p[:, 1] > 17), np.where(np.abs(p[:, 1] - 18) < 1.2, 6, 1), np.where((p[:, 0] + 30) % 10 < 5, 3, 4)))] + [Part(ball((x, 32, -4), (6, 7, 6)), 'ff90b0', tag=7) for x in (-16,)] + [Part(rod((s * 25, 26, -10), (s * 25, 42, -10), 1.2), 'ffffff', tag=4) for s in (-1, 1)]
    roof = lambda p: np.maximum((p[:, 1] - 50 + np.abs(p[:, 0]) * 0.18) * 0.9, np.maximum(np.maximum(np.abs(p[:, 0]) - 31, np.abs(p[:, 2] + 1) - 15), 39 + 1.6 * np.abs(np.sin(p[:, 0] * 0.52)) - p[:, 1])) * 0.8
    return f + [Part(roof, 'ffffff', tag=lambda p: np.where((p[:, 0] + 36) % 12 < 6, 7, 4)), Part(rod((14, 46, 0), (14, 60, 0), 1.6), 'f0c030', tag=6), Part(rough(ball((14, 69, 0), (12, 12, 10)), 1.4, 3.4), 'f05070', tag=lambda p: np.where(noise(p, 4) + p[:, 1] * 0.03 - 2 > 0.28, 4, 7))]
def balloons():
    f = []; rnd = [(0, 74, 7), (-14, 66, 6), (13, 64, 2), (-5, 60, 5), (6, 56, 7), (-19, 54, 4), (19, 52, 6), (-9, 48, 2)]
    for k, (x, y, c) in enumerate(rnd): f += [Part(ball((x, y, -k * 1.5), (7.4, 8.8, 7)), 'ffffff', 0.5, tag=lambda p, x=x, y=y, c=c: np.where(np.hypot(p[:, 0] - x + 2.4, p[:, 1] - y - 3) < 1.7, 4, c)), Part(rod((x, y - 8, -k), (0, 24, 0), 0.5), '303040', tag=1)]
    return f + [Part(box((0, 6, 0), (13, 9, 7), 1), 'ffffff', tag=lambda p: np.where(p[:, 0] % 6 < 3, 2, 4)), Part(rod((0, 14, 0), (0, 26, 0), 1), 'a06040', tag=1)] + [Part(ball((s * 9, 1, -7), (4.4, 4.4, 1.6)), '181818', tag=1) for s in (-1, 1)]

# --- products that never were. By number, so that they can stand in any stage
def hoarding(paint_it, half=31, low=24, high=66):
    """A board on two legs. paint_it: from x and y, from its middle, to a number."""
    y0 = (low + high) / 2; h = (high - low) / 2
    def face(p):
        x, y = p[:, 0], p[:, 1] - y0; c = paint_it(x, y, p - [0, y0, 0]); c = np.where((np.abs(x) > half - 2.4) | (np.abs(y) > h - 2.4), 3, c); return np.where(p[:, 2] < -1.3, c, 0)
    return [Part(box((0, y0, 0), (half, h, 2), 0.5), '707070', tag=face)] + [Part(rod((s * (half - 12), -4, 1), (s * (half - 12), low, 1), 2.0), '808080', 0.2) for s in (-1, 1)]
def ad_agnus():
    def a(x, y, p):
        c = np.full(len(x), 6); r = np.hypot(x / 17, (y - 6) / 9); c[(r < 1) & (y > 6)] = 3; c[(r < 1) & (y > 6) & (np.sin(x * 1.3) * np.sin(y * 1.9) > 0.6)] = 4; c[(np.abs(x) < 18) & (np.abs(y - 4.6) < 1.5)] = 5; c[(np.abs(x) < 17) & (np.abs(y - 1.6) < 1.7)] = 7; c[(np.abs(x) < 17.4) & (np.abs(y + 1.2) < 1.3)] = 2; c[(np.abs(x) < 16) & (np.abs(y + 4) < 1.7)] = 3; c[y < -7.6] = 7; c[middle('AGNUS', 2.0, -17.6, 1.05)(p)] = 4; return c
    return hoarding(a)
def ad_blitto():
    """A cold can."""
    def a(x, y, p):
        c = np.full(len(x), 4); c[np.abs((x + y * 0.8 + 99) % 14 - 7) < 2] = 6; u, v = x * 0.94 + (y - 6) * 0.34, (y - 6) * 0.94 - x * 0.34; can = (np.abs(u) < 7) & (np.abs(v) < 13); c[can] = 7; c[can & (np.abs(v - np.sin(u * 0.4) * 2) < 2.4)] = 4; c[can & (np.abs(v) > 11)] = 3; c[can & (u > 4.6)] = 2; c[(np.abs(u) < 8) & (np.abs(v) < 14) & ~can] = 1
        for q, r in ((-16, 12), (15, 3), (18, 14), (-19, 0)): c[np.hypot(x - q, y - r) < 2.2] = 3
        c[y < -7.6] = 1; c[middle('BLITO', 2.0, -17.6, 1.05)(p)] = 4; return c
    return hoarding(a)
def ad_paula():
    """She has four voices."""
    def a(x, y, p):
        c = np.full(len(x), 2); r1, r2 = np.hypot(x + 13, y - 4), np.hypot(x - 13, y - 4)
        for r in (r1, r2): c[r < 10] = 3; c[r < 8] = 1; c[r < 3.4] = 7; c[np.abs(r - 5.6) < 0.8] = 3
        c[(np.abs(x) < 1.4) & (np.abs(y - 5) < 10)] = 6; c[(np.abs(np.abs(x) - 26) < 1) & (np.abs(y - 5) < 6)] = 6; c[y < -7.6] = 7; c[middle('PAULA', 2.0, -17.6, 1.05)(p)] = 4; return c
    return hoarding(a)
def ad_denise():
    """A scent, in every colour there is: 4096."""
    def a(x, y, p):
        c = np.full(len(x), 7); b = (np.abs(x) < 9) & (y > -6) & (y < 8); c[b] = 6; c[b & (np.abs(x + 5) < 1.3)] = 4; c[b & (x > 6)] = 3; c[(np.abs(x) < 3) & (y >= 8) & (y < 11)] = 1; c[np.hypot(x, y - 14) < 4.4] = 4
        for u, v in ((-20, 12), (-17, -1), (19, 9), (22, -2), (-25, 5), (14, 16)): c[(np.abs(x - u) * np.abs(y - v) < 0.9) & (np.abs(x - u) + np.abs(y - v) < 4)] = 4
        c[y < -7.6] = 1; c[middle('DENISE', 1.9, -17.4, 0.98)(p)] = 4; return c
    return hoarding(a)
sc.SIDES.update({**{n: (s, *sc.SIGN) for n, s in (('pizzeria', 1), ('ad_agnus', 1), ('ad_blitto', -1), ('ad_paula', -1), ('ad_denise', 1))},
                 **{n: (s, *sc.HOUSE) for n, s in (('casa', 1), ('tomb', 1), ('spices', -1), ('chhatri', 1), ('candyfloss', 1), ('forum', -1), ('cliff', -1), ('cliffr', 1), ('corn', -1), ('cornr', 1), ('bigwheel', 1), ('cobra', -1), ('jars', 1))}, 'crowd': (-1, 26, 210), 'crowdr': (1, 26, 210), **{n: (s, *sc.CAR) for n, s in (('tuktuk', -1), ('scooter', -1), ('elephant', 1), ('peacock', -1), ('legion', 1), ('statue', -1))}})
sc.SCENERY.update({
    'rock': ('meadow', rock, 84, 48, 0.98), 'tree': ('meadow', oak, 80, 92, 0.98), 'tower': ('meadow', keep, 48, 100, 0.98),
    'stonepine': ('rome', stonepine, 84, 92, 0.98), 'cypress': ('rome', cypress, 36, 100, 0.98), 'forum': ('rome', forum, 96, 92, 0.98), 'statue': ('rome', statue, 64, 96, 0.98), 'fountain': ('rome', fountain, 72, 70, 0.98), 'casa': ('rome', casa, 80, 88, 0.98), 'scooter': ('rome', scooter, 60, 42, 0.98), 'pizzeria': ('rome', pizzeria, 72, 92, 0.98), 'legion': ('rome', legion, 48, 92, 0.98), 'colosseum': ('rome', colosseum, 180, 138, 0.98),
    'cliff': ('petra', cliff, 120, 122, 0.98), 'cliffr': ('petra', cliff, 120, 122, 0.98), 'tomb': ('petra', tomb, 112, 118, 0.98), 'oleander': ('petra', oleander, 72, 44, 0.98), 'jars': ('petra', jars, 64, 46, 0.98), 'cobra': ('petra', lizard, 44, 76, 0.98), 'treasury': ('petra', treasury, 190, 184, 0.98),
    'elephant': ('india', elephant, 72, 98, 0.98), 'tuktuk': ('india', tuktuk, 52, 58, 0.98), 'banyan': ('india', banyan, 96, 90, 0.98), 'chhatri': ('india', chhatri, 72, 96, 0.98), 'spices': ('india', spices, 80, 66, 0.98), 'peacock': ('india', peacock, 88, 64, 0.98), 'mausoleum': ('india', mausoleum, 184, 146, 0.98),
    'corn': ('autumn', corn, 112, 62, 0.98), 'cornr': ('autumn', corn, 112, 62, 0.98),
    'helter': ('finale', helter, 56, 120, 0.98), 'carousel': ('finale', lambda: carousel(0), 88, 96, 0.98), 'bigwheel': ('finale', bigwheel, 104, 114, 0.98), 'candyfloss': ('finale', candyfloss, 72, 92, 0.98), 'balloons': ('finale', balloons, 64, 92, 0.98),
    'ad_agnus': ('meadow', ad_agnus, 72, 82, 0.98), 'ad_blitto': ('meadow', ad_blitto, 72, 82, 0.98), 'ad_paula': ('meadow', ad_paula, 72, 82, 0.98), 'ad_denise': ('meadow', ad_denise, 72, 82, 0.98)})
PLACES = [n for n in sc.SCENERY if sc.SCENERY[n][1].__module__ == __name__]
if __name__ == '__main__':
    with Pool() as pool: print(pool.map(draw, sys.argv[1:] or PLACES, 1))
