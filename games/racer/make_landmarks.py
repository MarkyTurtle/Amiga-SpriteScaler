#!/usr/bin/env python3
"""make_landmarks.py: draw what only machines with more memory show, into assets/stages/: two more things beside the road in each stage, and one large landmark
for those that are also fast. As make_scenery.py, whose palettes, tools and rules these use. Run by hand when a design changes."""
import sys
from multiprocessing import Pool
import numpy as np
import make_scenery as sc
from make_scenery import *

def most(*f): return lambda p: np.max([g(p) for g in f], 0)
def least(*f): return lambda p: np.min([g(p) for g in f], 0)
def gable(y, half, high, deep, z=0, x=0):
    """A roof along z: half as wide as half, high above y."""
    k = 1 / np.hypot(1, high / half)
    return lambda p: np.maximum((np.abs(p[:, 0] - x) * high / half + p[:, 1] - y - high) * k, np.maximum(np.abs(p[:, 2] - z) - deep, y - p[:, 1]))
def drum(x, z, low, high, r, r2=None): return lambda p: np.maximum(np.hypot(p[:, 0] - x, p[:, 2] - z) - (r + ((r2 if r2 else r) - r) * np.clip((p[:, 1] - low) / (high - low), 0, 1)), np.maximum(p[:, 1] - high, low - p[:, 1]))
def teeth(shape, y, count, x, z, deep=4): return lambda p: np.maximum(shape(p), np.where(np.sin(np.arctan2(p[:, 2] - z, p[:, 0] - x) * count) > 0, p[:, 1] - y + deep, -99) * 0.6)
def courses(p, tall=6.0, wide=11.0, dark=2, light=3):
    """Masonry: lines between the stones."""
    row = np.floor(p[:, 1] / tall); return np.where((p[:, 1] % tall < 0.9) | ((p[:, 0] + row * wide * 0.5 + 300) % wide < 0.9), dark, 0)
def slits(p, places, w=1.4, h=5, c=1): return np.any([(np.abs(p[:, 0] - x) < w) & (np.abs(p[:, 1] - y) < h) for x, y in places], 0) * c

# --- meadows
def cow():
    hide = lambda p: np.where(noise(p, 6.5, 3) > 0.12, 1, 4); f = [Part(blend(4, ball((-6, 21, 0), (13, 9.5, 8)), ball((9, 20, 0), (13, 9.5, 8))), 'ffffff', tag=hide), Part(blend(2, ball((-24, 27, -3), (6, 6.4, 5)), rod((-25, 24, -5), (-29, 20, -7), 3.8, 3.2)), 'ffffff', tag=lambda p: np.where(p[:, 1] < 21.4, 7, np.where(np.abs(p[:, 0] + 25) > 2.6, 1, 4)))]
    f += [Part(rod((x, 14, z), (x, -2, z), 2.3, 1.8), 'e0e0d8', 0.05) for x, z in ((-14, -4), (-10, 5), (14, -4), (18, 5))] + [Part(ball((11, 11, -3), (4.4, 3.4, 3.4)), 'd07050', tag=7), Part(rod((22, 24, 0), (25, 8, 0), 1.0), '202020')]
    return f + [Part(rod((-24 + s * 3, 33, -3), (-24 + s * 6.5, 37, -3), 1.1), 'c8c8c0') for s in (-1, 1)]
def gate():
    f = [Part(rod((x, -4, 0), (x, 30, 0), 2.8), '80786c', 0.05) for x in (-29, 29)] + [Part(box((0, y, 0), (27, 1.5, 1.0), 0.4), 'b4b0a4', 0.05) for y in (4, 9, 14, 19.5, 26)]
    return f + [Part(rod((-26, 3, -1.2), (24, 26, -1.2), 1.4), 'a8a498'), Part(box((0, 15, 0), (1.4, 12, 1.1), 0.4), 'a8a498'), Part(rough(ball((-22, -1, -5), (9, 5, 5)), 1, 3), '4a9a38'), Part(rough(ball((24, -1, -5), (8, 6, 5)), 1, 3), '4a9a38')]
def church():
    """A village church with a tall spire."""
    def nave(p):
        c = courses(p, 7, 13); f = p[:, 2] < -20
        for x in (-10, 14, 38, 60): q = f & (np.abs(p[:, 0] - x) < 5) & (p[:, 1] > 14) & (p[:, 1] < 40 - np.abs(p[:, 0] - x) * 0.9); c[q] = np.where((np.abs(p[:, 0] - x) < 0.8) | (np.abs(p[:, 1] - 28) < 0.8), 3, np.where(np.sin(x + p[:, 1] * 0.7) > 0.2, 7, 1))[q]
        return c
    def tower(p):
        c = courses(p, 7, 13); f = p[:, 2] < -20; c[f & (np.abs(p[:, 0] + 42) < 7) & (p[:, 1] < 26 - np.abs(p[:, 0] + 42) * 0.8)] = 1; c[f & (np.hypot(p[:, 0] + 42, p[:, 1] - 80) < 7.5)] = 4; c[f & (np.hypot(p[:, 0] + 42, p[:, 1] - 80) < 6.4) & (((np.abs(p[:, 0] + 42) < 0.9) & (p[:, 1] > 80)) | ((np.abs(p[:, 1] - 80) < 0.9) & (p[:, 0] > -42)))] = 1
        for x in (-48, -36): c[f & (np.abs(p[:, 0] - x) < 2.6) & (np.abs(p[:, 1] - 57) < 8)] = 1
        return c
    roof = lambda p: np.maximum((np.abs(p[:, 2]) * 0.9 + p[:, 1] - 72) * 0.72, np.maximum(np.abs(p[:, 0] - 24) - 52, 45 - p[:, 1]))
    return [Part(box((24, 20, 0), (48, 28, 21), 0.4), 'c4c0b4', 0.03, tag=nave), Part(roof, '706c70', tag=lambda p: np.where(p[:, 1] % 5 < 1, 1, 2)), Part(box((-42, 44, 0), (18, 52, 21), 0.4), 'ccc8bc', 0.03, tag=tower), Part(box((-42, 97, 0), (20, 2.2, 22), 0.4), 'a8a49c'),
            Part(lambda p: np.maximum((np.maximum(np.abs(p[:, 0] + 42), np.abs(p[:, 2])) * 3.4 + p[:, 1] - 162) * 0.28, 98 - p[:, 1]), '706c70', tag=lambda p: np.where(p[:, 1] % 6 < 1.1, 1, 0)), Part(rod((-42, 158, 0), (-42, 171, 0), 0.9), 'e0d060', tag=7), Part(rod((-46, 166, 0), (-38, 166, 0), 0.9), 'e0d060', tag=7)] + [Part(rough(ball((x, 0, -26), (12, 9, 6)), 1.5, 4), '3c8a30') for x in (6, 30, 66)]
# --- desert
def wagon():
    cover = most(lambda p: np.hypot(p[:, 0] * 0, 0) - 1, lambda p: np.hypot(p[:, 2] / 0.8, p[:, 1] - 24) - 15 - 1.0 * np.abs(np.sin(p[:, 0] * 0.32)), lambda p: np.abs(p[:, 0]) - 25, lambda p: 21 - p[:, 1])
    f = [Part(cover, 'f0e4cc', 0.05, tag=lambda p: np.where(np.abs(np.sin(p[:, 0] * 0.32)) < 0.14, 3, 0)), Part(box((0, 17, 0), (27, 4.6, 12), 0.5), '9a6034', tag=lambda p: np.where(p[:, 1] % 4.4 < 0.8, 1, 0))]
    for x, r in ((-18, 9), (17, 11.5)):
        f.append(Part((lambda x, r: lambda p: np.hypot(np.hypot(p[:, 0] - x, p[:, 1] - r + 1) - r, p[:, 2] + 13.5) - 1.5)(x, r), '7a4828'))
        for k in range(4): a = np.radians(45 * k); d = np.array([np.cos(a), np.sin(a), 0]) * r; c = np.array([x, r - 1, -13.5]); f.append(Part(rod(c - d, c + d, 0.8), '7a4828'))
    return f + [Part(rod((-27, 14, -4), (-37, 0, -8), 1.2), '7a4828')]
def dune():
    crest = lambda y: -8 + 11 * np.sin(y * 0.16)
    return [Part(blend(5, ball((-10, -6, 0), (36, 25, 16)), ball((20, -6, -3), (26, 17, 14))), 'ecc890', 0, tag=lambda p: np.where((p[:, 0] > crest(p[:, 1])) & (p[:, 0] < 14) | (p[:, 0] > 24 + 0.5 * p[:, 1]), np.where(np.sin(p[:, 1] * 1.5 + p[:, 0] * 0.25) > 0.7, 2, 3), 4))]
def arch():
    """A bridge of red rock, worn through by the wind."""
    band = lambda p: np.where(np.sin(p[:, 1] * 0.42 + noise(p, 16) * 1.6) > 0.45, 2, 0)
    body = blend(9, rod((-66, -8, 0), (-58, 48, 0), 27, 19), rod((-58, 48, 0), (-24, 86, 0), 19, 15), rod((-24, 86, 0), (24, 88, 2), 15, 15), rod((24, 88, 2), (60, 54, 2), 16, 21), rod((60, 54, 2), (70, -8, 0), 21, 29))
    return [Part(rough(body, 2.6, 8), 'cc8450', 0.03, tag=band), Part(rough(ball((-30, 2, -14), (17, 9, 10)), 1.8, 5), 'c08050', 0.03), Part(rough(ball((32, 0, -10), (11, 7, 8)), 1.5, 5), 'c08050', 0.03)]
# --- snow
def crystals():
    f = []
    for x, z, h, r, a in ((0, 3, 58, 8, 2), (-13, 0, 40, 6.5, 17), (14, -1, 44, 6.5, -15), (-22, -4, 24, 5, 32), (23, -5, 25, 5, -34), (4, -8, 27, 5.5, -6)):
        t = turn(z=-a, about=(x * 0.6, 0, z)); six = (lambda x, z, h, r: lambda p: np.maximum(np.max([np.cos(k * np.pi / 3) * (p[:, 0] - x * 0.6) + np.sin(k * np.pi / 3) * (p[:, 2] - z) for k in range(6)], 0) - np.minimum(r, (h - p[:, 1]) * 0.55), -5 - p[:, 1]))(x, z, h, r); f.append(Part(six, 'a8d4f8', 0.7, 14, turns=(t,)))
    return f + [Part(rough(ball((0, -2, -8), (28, 6, 9)), 1, 4), 'f4faff')]
def lift():
    """A pylon of the ski lift, with a chair for two."""
    f = [Part(rod((-8, -4, 2), (-8, 84, 2), 3.0, 2.2), '7888a0', 0.3), Part(box((0, 84, 0), (19, 2, 2.4), 0.5), '8898b0', 0.2), Part(rod((14, 82, 0), (14, 46, 0), 1.0), '404860'), Part(box((14, 40, -2), (9, 1.8, 5), 0.6), 'd84030', tag=7), Part(box((14, 47, 3), (9, 6.4, 1.2), 0.6), 'd84030', tag=7)]
    for x in (10.5, 17.5): f += [Part(blend(1, ball((x, 48.5, -2), (3.2, 5.4, 3.2)), rod((x, 44, -4), (x, 34, -7), 1.9)), '30406c'), Part(ball((x, 56, -2.4), 2.9), 'e8c0a0', tag=4)]
    return f + [Part(rough(ball((-8, -2, 0), (10, 6, 7)), 0.8, 3), 'f4faff')] + [Part(wheel((x, 87, 0), 1.6, 1.3), '303848') for x in (-16, 16)]
def icecastle():
    """Towers of ice."""
    blocks = lambda p: np.where((p[:, 1] % 9 < 1.0) | ((p[:, 0] + np.floor(p[:, 1] / 9) * 6 + 300) % 13 < 1.0), 3, 0); ice = 'd4ecff'; f = [Part(box((0, 20, 6), (56, 26, 14), 0.8), ice, 0.3, tag=lambda p: np.where((np.abs(p[:, 0]) < 11) & (p[:, 1] < 27 - np.abs(p[:, 0]) * 0.6), 1, blocks(p)))]
    for x, z, r, h, s in ((-62, 2, 14, 66, 30), (62, 2, 14, 60, 30), (-27, 6, 12, 88, 34), (30, 6, 13, 78, 34), (0, 14, 17, 112, 44)):
        f += [Part(drum(x, z, -4, h, r + 1, r), ice, 0.3, tag=lambda p, x=x, h=h: np.where(slits(p, ((x, h - 16), (x, h - 40)), 2, 5) > 0, 1, blocks(p))), Part(drum(x, z, h - 4, h, r + 3), 'f4faff', 0.2), Part(lambda p, x=x, z=z, h=h, r=r, s=s: np.maximum((np.hypot(p[:, 0] - x, p[:, 2] - z) * s / (r + 2) + p[:, 1] - h - s) * (r + 2) / np.hypot(s, r + 2), h - p[:, 1]), '7cb0e0', 0.6)]
    return f + [Part(rough(ball((x, -1, -16), (24, 9, 8)), 1.4, 5), 'f8fcff') for x in (-50, 48)]
# --- twilight
def scarecrow():
    f = [Part(rod((0, -4, 1), (0, 52, 1), 1.7), '5a4038'), Part(rod((-26, 38, 1), (26, 40, 1), 1.7), '5a4038'), Part(blend(3, rod((0, 38, 0), (0, 20, 0), 8.4, 11), rod((-21, 37, 0), (21, 39, 0), 3.8)), '5c4468', 0.05, tag=lambda p: np.where((np.abs(p[:, 0] - 4) < 3) & (np.abs(p[:, 1] - 26) < 3), 7, 0))]
    face = lambda p: np.where((p[:, 2] < -3) & (((np.abs(np.abs(p[:, 0]) - 3.2) < 1.6) & (np.abs(p[:, 1] - 53.6) < 1.8)) | ((np.abs(p[:, 0]) < 4.6) & (np.abs(p[:, 1] - 48.4 - 0.09 * p[:, 0] ** 2) < 1.0))), 6, 7)
    f += [Part(ball((0, 52, 0), (8.6, 7.8, 7.6)), 'f08028', tag=face), Part(drum(0, 0, 57.4, 59.2, 13), '30203c'), Part(cone((0, 59, 0), (4, 73, 2), 6.6, 1.6), '30203c')]
    for s in (-1, 1): f += [Part(rod((s * 24, 38.5, 0), (s * (30 + k), 38 - k * 2.4, -1), 0.9, 0.5), 'f0d050', tag=6) for k in (0, 1.6, 3.2)]
    return f + [Part(blend(1.5, ball((20, 45.6, -1), (4.6, 3.6, 3)), ball((15.6, 48.4, -1), 2.4)), '181020', tag=1)]
def gates():
    f = []
    for x in (-27, 27): f += [Part(box((x, 20, 0), (6, 24, 6), 0.5), '9080a0', 0.05, tag=lambda p: courses(p, 7, 9)), Part(box((x, 45.4, 0), (7.6, 1.8, 7.6), 0.5), 'a898b8'), Part(blend(1.5, ball((x, 51, 0), (4.4, 4.6, 4.4)), ball((x, 49, -1), (3.4, 3, 3.4))), 'e8dcf4', 0.1, tag=lambda p, x=x: np.where((p[:, 2] < -2) & (np.hypot(np.abs(p[:, 0] - x) - 1.9, p[:, 1] - 51.4) < 1.25), 1, 0))]
    top = lambda x: 38 - 0.017 * x * x * 1.0 + 4
    f += [Part(rod((x, -2, 0), (x, top(x), 0), 0.95), '403050') for x in np.arange(-18, 19, 4.5)] + [Part(ball((x, top(x) + 1.4, 0), 1.5), 'f0c040', tag=6) for x in np.arange(-18, 19, 4.5)] + [Part(box((0, y, 0), (20, 1.1, 0.9), 0.3), '403050') for y in (6, 28)]
    return f
def manor():
    """A black castle on a crag, with lights in its towers."""
    stone = lambda p: courses(p, 7, 12, 1); f = [Part(rough(blend(8, ball((0, -6, 4), (78, 34, 26)), ball((-24, 8, 2), (40, 26, 20))), 3, 9), '4c4058', 0.03), Part(box((4, 54, 4), (44, 28, 14), 0.5), '6a5a7c', 0.03, tag=lambda p: np.where(slits(p, ((-16, 58), (4, 58), (24, 58)), 3.4, 7) > 0, 6, stone(p)))]
    for x, z, r, low, h, s, lit in ((-44, 0, 13, 6, 92, 40, 1), (46, 0, 14, 4, 78, 34, 1), (-14, 8, 11, 60, 122, 44, 1), (22, 8, 9, 60, 104, 36, 0)):
        f += [Part(drum(x, z, low, h, r + 1, r), '6a5a7c', 0.03, tag=lambda p, x=x, h=h, lit=lit: np.where(slits(p, ((x, h - 14),) + (((x, h - 36),) if lit else ()), 2.6, 5) > 0, 6, stone(p))), Part(drum(x, z, h - 5, h, r + 3.4), '7c6c90'), Part(lambda p, x=x, z=z, h=h, r=r, s=s: np.maximum((np.hypot(p[:, 0] - x, p[:, 2] - z) * s / (r + 4) + p[:, 1] - h - s) * (r + 4) / np.hypot(s, r + 4), h - p[:, 1]), '3c2c50'), Part(rod((x, h + s - 2, z), (x, h + s + 7, z), 0.8), 'f07030', tag=7)]
    return f + [Part(box((4, 34, -12), (10, 13, 3), 0.5), '201430', tag=lambda p: np.where((np.abs(p[:, 0] - 4) % 4 < 1.1) | (p[:, 1] % 5 < 1.1), 2, 1))]
# --- city
def taxi():
    body = blend(3, box((0, 11, 0), (36, 6.4, 12), 3), box((3, 20, 0), (19, 7, 10.5), 4))
    def skin(p):
        c = np.full(len(p), 6); c[(p[:, 1] > 16.5) & (p[:, 1] < 24.6) & (np.abs(p[:, 0] - 3) < 17.5)] = 5; c[(p[:, 1] > 16.5) & ((np.abs(p[:, 0] - 3) < 1.0) | (np.abs(np.abs(p[:, 0] - 3) - 17) < 1.2))] = 6
        q = (np.abs(p[:, 1] - 11.5) < 1.8) & (np.abs(p[:, 0]) < 30); c[q] = np.where((np.floor((p[:, 0] + 60) / 3.4) + np.floor(p[:, 1] / 1.8)) % 2 == 0, 1, 4)[q]; c[(p[:, 0] < -34) & (p[:, 1] > 9) & (p[:, 1] < 14)] = 4; c[(p[:, 0] > 34) & (p[:, 1] > 9) & (p[:, 1] < 14)] = 7; return c
    return [Part(body, 'ffd040', tag=skin), Part(box((3, 29.6, 0), (6, 2.6, 3), 0.6), 'ffffff', tag=4)] + [Part(lambda p, x=x: np.maximum(np.hypot(p[:, 0] - x, p[:, 1] - 5) - 6.4, np.abs(p[:, 2] + 9) - 4), '202030', tag=lambda p, x=x: np.where(np.hypot(p[:, 0] - x, p[:, 1] - 5) < 2.8, 4, 1)) for x in (-20, 22)]
def billboard():
    """A giant cola glass on a hoarding."""
    def face(p):
        x, y = p[:, 0], p[:, 1] - 48; c = np.where((np.abs(x) > 30.6) | (np.abs(y) > 20.6), 6, 5); glass = (np.abs(x + 13) < 6.6 + 0.16 * y) & (np.abs(y + 1) < 13); c[glass] = np.where(y < 8, 7, 4)[glass]; c[glass & (np.abs(x + 9 - y * 0.05) < 0.9)] = 4; c[(np.abs(x + 9 - (y - 12) * 0.3) < 1.1) & (y > 8) & (y < 18)] = 6
        for k, w in enumerate((14, 10, 14)): c[(np.abs(x - 12) < w) & (np.abs(y - 9 + 9 * k) < 2.3)] = (4, 6, 4)[k]
        return np.where(p[:, 2] < -1.2, c, 0)
    return [Part(box((0, 48, 0), (33, 23, 2), 0.6), '303050', tag=face), Part(rod((-18, -4, 1), (-18, 27, 1), 2.0), '7878a0', 0.3), Part(rod((18, -4, 1), (18, 27, 1), 2.0), '7878a0', 0.3)] + [Part(rod((x, 71, 0), (x, 75, -7), 0.9), '8888a8') for x in (-20, 0, 20)] + [Part(ball((x, 75, -8), 2.2), 'ffe080', tag=6) for x in (-20, 0, 20)]
def skyscraper():
    """Stepped, with a crown of light and a mast."""
    def lit(x0, half, low):
        def f(p):
            u, v = np.floor((p[:, 0] + 200) / 6.0), np.floor(p[:, 1] / 8.0); front = (p[:, 2] < 0) & (np.abs(p[:, 0] - x0) < half - 2.5) & (p[:, 1] > low); pane = ((p[:, 0] + 200) % 6.0 > 1.9) & (p[:, 1] % 8.0 > 2.6); r = np.sin(u * 12.9 + v * 78.2) * 43758.5 % 1
            return np.where(front & pane, np.where(r > 0.56, 6, np.where(r > 0.3, 5, 1)), 0)
        return f
    f = [Part(box((0, 58, 0), (40, 62, 22), 0.5), '6868a0', 0.05, tag=lambda p: np.where((np.abs(p[:, 0]) < 12) & (p[:, 1] < 16), np.where(np.abs(p[:, 0]) % 6 < 1, 1, 6), lit(0, 40, 20)(p))), Part(box((0, 136, 0), (29, 20, 17), 0.5), '7070a8', 0.05, tag=lit(0, 29, 118)), Part(box((0, 166, 0), (18, 13, 12), 0.5), '7878b4', 0.05, tag=lit(0, 18, 156)), Part(box((0, 182, 0), (10, 6, 8), 0.5), '9090c0', tag=lambda p: np.where(p[:, 0] % 5 < 1.6, 2, 7)), Part(rod((0, 186, 0), (0, 205, 0), 1.6, 0.8), '9898c0'), Part(ball((0, 206, 0), 2.4), 'f04060', tag=7)]
    return f + [Part(box((0, y, 0), (w, 1.6, d), 0.4), 'b0b0d8', tag=c) for y, w, d, c in ((120, 42, 24, 4), (157, 31, 19, 4), (179.5, 20, 14, 7))]
# --- beach
def boat():
    hull = lambda p: np.maximum((np.abs(p[:, 2]) - 11 * np.sqrt(np.clip(1 - (p[:, 0] / 33) ** 2, 0, 1)) * np.clip(p[:, 1] / 13 + 0.35, 0, 1)) * 0.6, np.maximum(np.maximum(p[:, 1] - 15 - 0.004 * p[:, 0] ** 2, -p[:, 1]), np.abs(p[:, 0]) - 33))
    sail = lambda x0, x1, low, high: lambda p: np.maximum(np.maximum((p[:, 0] - x0) * np.sign(x1 - x0) * (high - low) / np.hypot(high - low, x1 - x0) + (p[:, 1] - high) * abs(x1 - x0) / np.hypot(high - low, x1 - x0), -(p[:, 0] - x0) * np.sign(x1 - x0)), np.maximum(low - p[:, 1], np.abs(p[:, 2] - 1.5 * np.sin(p[:, 1] * 0.05)) - 0.8))
    lean = turn(z=-7, about=(0, 0, 0)); f = [Part(hull, 'ffffff', turns=(lean,), tag=lambda p: np.where(p[:, 1] > 11 + 0.004 * p[:, 0] ** 2, 4, np.where(p[:, 1] > 8, 7, 5))), Part(rod((-2, 10, 0), (-2, 84, 0), 1.2), '805038', turns=(lean,)), Part(sail(0, 27, 20, 80), 'ffffff', turns=(lean,), tag=lambda p: np.where(np.floor(p[:, 1] / 9) % 2 == 0, 7, 4)), Part(sail(-4, -25, 20, 70), 'ffffff', turns=(lean,), tag=4)]
    return f + [Part(rough(ball((4, -2, -4), (30, 5, 12)), 0.8, 4), 'e8c890')]
def lookout():
    """The lifeguard's hut on its stilts."""
    f = [Part(rod((s * 19, -3, z), (s * 14, 31, z * 0.7), 1.8), 'b88860') for s in (-1, 1) for z in (-10, 10)] + [Part(rod((-18, 2, -9), (15, 28, -7), 1.2), 'b88860'), Part(box((0, 31, 0), (22, 1.7, 14), 0.5), 'c89868'), Part(box((0, 44, 3), (15, 12, 9), 0.5), 'ffffff', tag=lambda p: np.where((p[:, 2] < -5) & (np.abs(p[:, 0]) < 11) & (p[:, 1] > 43) & (p[:, 1] < 53), 1, np.where(np.floor((p[:, 0] + 40) / 5) % 2 == 0, 7, 4)))]
    f += [Part(gable(56, 21, 10, 14, 1), 'e04030', tag=7), Part(rod((0, 65, 0), (0, 80, 0), 0.9), '805038'), Part(box((7, 76, 0), (6.6, 3.6, 0.6), 0.2), 'ffd030', tag=6), Part(rod((-21, 33, -13), (-21, 41, -13), 0.9), 'b88860'), Part(rod((21, 33, -13), (21, 41, -13), 0.9), 'b88860'), Part(rod((-21, 41, -13), (21, 41, -13), 0.9), 'b88860')]
    return f + [Part(lambda p: np.hypot(np.hypot(p[:, 0] - 15, p[:, 1] - 38) - 4, p[:, 2] + 14.4) - 1.5, 'ffffff', tag=lambda p: np.where(np.sin(np.arctan2(p[:, 1] - 38, p[:, 0] - 15) * 4) > 0, 7, 4))]
def lighthouse():
    f = [Part(rough(blend(6, ball((-10, -2, 0), (40, 17, 20)), ball((22, 0, -4), (24, 13, 16))), 2.4, 6), '9a7860', 0.05), Part(drum(0, 0, 4, 146, 21, 13.5), 'ffffff', tag=lambda p: np.where((p[:, 2] < 0) & (slits(p, ((1, 44), (-2, 78), (1, 112)), 2.2, 4) > 0), 1, np.where((np.abs(p[:, 0]) < 5) & (p[:, 1] < 27) & (p[:, 2] < 0), 2, np.where(np.floor((p[:, 1] - 8) / 23) % 2 == 0, 4, 7))))]
    f += [Part(drum(0, 0, 146, 149, 19), 'd0c8c0'), Part(drum(0, 0, 156, 157.4, 19), '805040')] + [Part(rod((19 * np.sin(a), 148, 19 * np.cos(a)), (19 * np.sin(a), 157, 19 * np.cos(a)), 0.7), '805040') for a in np.arange(0, 6.2, 0.7)] + [Part(drum(0, 0, 149, 167, 10), 'ffe060', tag=lambda p: np.where(np.abs(np.sin(np.arctan2(p[:, 0], -p[:, 2]) * 3)) < 0.22, 1, 6)), Part(ball((0, 167, 0), (13.5, 12, 13.5)), 'e04030', tag=7), Part(rod((0, 177, 0), (0, 187, 0), 1.0), '805040')]
    return f + [Part(box((34, 17, 6), (14, 11, 10), 0.5), 'ffffff', tag=lambda p: np.where((p[:, 2] < -3) & (np.abs(np.abs(p[:, 0] - 34) - 6) < 2.4) & (np.abs(p[:, 1] - 18) < 3.4), 1, 4)), Part(gable(28, 16, 11, 12, 6, 34), 'e04030', tag=7)]
# --- Wales
def cromlech():
    """Three uprights and a capstone, older than anything else on the way."""
    f = [Part(rough(rod(a, b, r, r2), 1.5, 5), '9898a4', 0.03) for a, b, r, r2 in (((-20, -4, 0), (-17, 21, 0), 7, 4.4), ((20, -4, -2), (17, 22, 0), 6.4, 4.2), ((3, -4, 8), (2, 21, 6), 6, 4))]
    return f + [Part(rough(ball((1, 30, 0), (33, 8, 15)), 2.0, 7), 'a8a8b4', 0.03, turns=(turn(z=5, about=(0, 30, 0)),)), Part(rough(ball((-8, -2, -6), (26, 5, 8)), 1, 3), '3c8a50')]
def phonebox():
    panes = lambda p: np.where((p[:, 1] > 8) & (p[:, 1] < 42) & (np.abs(p[:, 0]) < 7.6) & (p[:, 2] < -8) & (p[:, 1] % 5.6 > 1.3) & (np.abs(np.abs(p[:, 0]) - 4) < 3.1), 4, np.where((np.abs(p[:, 1] - 46.6) < 2.0) & (np.abs(p[:, 0]) < 7.4), 4, 7))
    return [Part(box((0, 23, 0), (10, 26, 9.6), 0.8), 'e03030', tag=panes), Part(box((0, 49.6, 0), (11.4, 1.4, 11), 0.6), 'e03030', tag=7), Part(ball((0, 50, 0), (10.6, 6, 10)), 'e03030', tag=7), Part(box((0, 0, 0), (11.4, 1.8, 11), 0.4), '404048')]
def gatehouse():
    """A castle of Edward's time, with the dragon over it."""
    stone = 'a4a4b0'; tag = lambda holes: lambda p: np.where(slits(p, holes, 1.4, 6) > 0, 1, courses(p, 7, 12)); f = []
    f += [Part(lambda p: np.maximum(box((0, 26, 8), (88, 32, 9), 0.4)(p), np.where(p[:, 0] % 14 < 7, p[:, 1] - 51, -99) * 0.6), stone, 0.03, tag=lambda p: np.where((np.abs(p[:, 0]) < 13) & (p[:, 1] < 34 - np.abs(p[:, 0]) * 0.7), np.where((np.abs(p[:, 0]) % 6 < 1.3) | (p[:, 1] % 6 < 1.3), 2, 1), courses(p, 7, 12)))]
    for x, z, r, h, holes in ((-26, -2, 15, 86, ((-26, 62), (-26, 34))), (26, -2, 15, 86, ((26, 62), (26, 34))), (-84, 2, 16, 72, ((-84, 50),)), (84, 2, 16, 72, ((84, 50),))):
        f += [Part(drum(x, z, -5, h, r + 1.5, r), stone, 0.03, tag=tag(holes)), Part(teeth(drum(x, z, h - 1, h + 9, r + 2.4), h + 9, 6, x, z, 5), 'b0b0bc', 0.03, tag=lambda p: courses(p, 7, 12) * 0)]
    bits = np.array([[c == '#' for c in line] for line in DRAGON.split()])
    def cloth(p):
        i, j = np.floor((p[:, 0] - 29) / 1.5).astype(int), np.floor((126.5 - p[:, 1]) / 1.5).astype(int); ok = (i >= 0) & (i < bits.shape[1]) & (j >= 0) & (j < bits.shape[0])
        return np.where(ok & bits[np.clip(j, 0, bits.shape[0] - 1), np.clip(i, 0, bits.shape[1] - 1)], 7, np.where(p[:, 1] > 119, 4, 6))
    f += [Part(rod((26, 90, 0), (26, 133, 0), 1.2), 'c8c8d0'), Part(box((43, 120, 0), (16, 9.4, 0.8), 0.2), 'ffffff', tag=cloth)]
    return f + [Part(rough(ball((x, -2, -14), (22, 9, 8)), 1.4, 4), '3c8a50') for x in (-56, 58)]

# --- Japan
def daruma():
    """It gets up again however often it falls."""
    def face(p):
        f = p[:, 2] < 0; x, y = np.abs(p[:, 0]), p[:, 1]; c = np.full(len(p), 7); inside = f & (np.hypot(x / 13, (y - 25) / 9.6) < 1); c[inside] = 4
        c[inside & (np.hypot(x - 5.4, y - 26) < 3.4)] = 1; c[inside & (np.hypot(p[:, 0] - 4.6, y - 27) < 1.2)] = 4; c[inside & (np.abs(y - 31 - 0.12 * x) < 1.2) & (x > 2)] = 1; c[inside & (np.abs(y - 19.6 + 0.2 * x) < 0.9) & (x < 6)] = 1
        c[f & (x < 2.4) & (y < 12) & (y > 4)] = 6; c[f & (x > 7) & (x < 9.4) & (y < 13) & (y > 3)] = 6; return c
    return [Part(blend(5, ball((0, 13, 0), (20, 15, 17)), ball((0, 25, 0), (17, 16, 15))), 'e04038', 0.3, tag=face)]
def nobori():
    """A tall banner with a sun on it."""
    cloth = lambda p: np.where(np.hypot(p[:, 0] - 1, p[:, 1] - 66) < 6.4, 7, np.where((p[:, 1] < 40) & (np.abs((p[:, 1] - 12) % 9 - 4.5) < 2.2) & (np.abs(p[:, 0] - 1) < 5), 7, np.where(np.abs(p[:, 0] - 1) > 9.4, 6, 4)))
    return [Part(rod((-12, -4, 0), (-12, 88, 0), 1.4), '6a4844', 0.2), Part(rod((-12, 85, 0), (12, 85, 0), 1.1), '6a4844'), Part(box((1, 46, 0), (11.6, 38, 1), 0.4), 'ffffff', tag=cloth)]
def torii():
    """One leg of a gate, and a piece of each of its beams, for blocks.py."""
    red = 'e04438'; f = [Part(rod((-40, -4, 0), (-40, 60, 0), 12), red, 0.35, tag=lambda p: np.where(p[:, 1] < 13, 1, 0)), Part(box((10, 60, 0), (40, 8, 9), 0.6), red, 0.1), Part(box((10, 30, 0), (40, 11, 10), 1), red, 0.1), Part(box((10, 43, 0), (42, 3, 13), 0.6), '302028', 0.1)]
    return f
def pagoda():
    """Two roofs, a wall and the spire, side by side, for blocks.py."""
    f = []
    for x, w in ((-52, 50), (52, 38)):
        roof = (lambda x, w: lambda p: np.maximum((p[:, 1] - 26 + np.abs(p[:, 0] - x) * 20 / w * (1.6 - 0.6 * np.abs(p[:, 0] - x) / w)) * 0.75, np.maximum(np.maximum(np.abs(p[:, 2]) - w * 0.5, 4.5 + 5.5 * (np.abs(p[:, 0] - x) / w) ** 2.2 - p[:, 1]), np.abs(p[:, 0] - x) - w)))(x, w)
        f.append(Part(roof, '584858', 0.05, tag=lambda p, x=x: np.where(p[:, 1] < 6.4 + 5.5 * (np.abs(p[:, 0] - x) / 50) ** 2.2, 7, np.where((p[:, 0] + 200) % 6 < 1.2, 1, 2))))
    return f
def flagman():
    """A cheering fan with a cow bell and a flag."""
    f = [Part(rod((x, -3, 0), (x, 16, 0), 3.4), '484c58') for x in (-4, 4)] + [Part(rod((0, 19, 0), (0, 32, 0), 7.2, 6.4), 'd04030', tag=7), Part(ball((0, 43, 0), 5.6), 'f0c8a8', tag=lambda p: np.where((np.abs(np.abs(p[:, 0]) - 2.2) < 0.9) & (np.abs(p[:, 1] - 44) < 1) & (p[:, 2] < 0) | (np.abs(p[:, 0]) < 2.4) & (np.abs(p[:, 1] - 40.6) < 0.9) & (p[:, 2] < 0), 1, 4)), Part(box((0, 48.6, 0), (6.4, 2.6, 6), 1.4), 'd04030', tag=7)]
    f += [Part(rod((-6, 31, -2), (-17, 40, -5), 2.5, 2.2), 'd04030', tag=7), Part(ball((-19, 41, -6), (4, 4.4, 3.4)), 'ffd050', 0.5, tag=6), Part(rod((6, 31, -2), (17, 42, -3), 2.5, 2.2), 'd04030', tag=7), Part(rod((14, 32, -4), (24, 66, -4), 1.0), 'c8c8d0')]
    cross = lambda p: np.where((np.abs(p[:, 0] - 33) < 2.2) & (np.abs(p[:, 1] - 57) < 6.6) | (np.abs(p[:, 1] - 57) < 2.2) & (np.abs(p[:, 0] - 33) < 6.6), 4, 7)
    return f + [Part(lambda p: np.maximum(np.abs(p[:, 2] + 4 - 0.8 * np.sin(p[:, 0] * 0.4)) - 0.8, np.maximum(np.abs(p[:, 0] - 33) - 10.5, np.abs(p[:, 1] - 57 - np.sin(p[:, 0] * 0.35)) - 9.6)) * 0.7, 'd04030', tag=cross)]
def viaduct():
    """An arch and a pier, and an engine and a carriage of a mountain railway, for blocks.py."""
    def carriage(x0, x1, nose):
        def c(p):
            x = p[:, 0]; w = (p[:, 1] > 13) & (p[:, 1] < 20) & (p[:, 2] < -7) & ((x - x0) % 10 > 2.6) & (x > x0 + 2) & (x < x1 - 2); return np.where(p[:, 1] < 4, 1, np.where(w, 6 if not nose else 1, np.where(np.abs(p[:, 1] - 9.4) < 1.0, 4, np.where(p[:, 1] > 24, 3, 7))))
        return Part(box(((x0 + x1) / 2, 13, 0), ((x1 - x0) / 2, 13, 8), 1.6), 'd83830', 0.3, tag=c)
    return [carriage(-66, -3, False), carriage(3, 66, True)]
sc.SIDES['billboard'] = (-1, *sc.SIGN)
sc.SCENERY.update({
    'cow': ('meadow', cow, 72, 48, 0.98), 'gate': ('meadow', gate, 72, 42, 0.98), 'church': ('meadow', church, 156, 182, 0.98), 'wagon': ('desert', wagon, 80, 50, 0.98), 'dune': ('desert', dune, 100, 30, 0.98), 'arch': ('desert', arch, 208, 118, 0.98),
    'crystals': ('snow', crystals, 72, 70, 0.98), 'lift': ('snow', lift, 48, 98, 0.98), 'icecastle': ('snow', icecastle, 172, 172, 0.98), 'scarecrow': ('twilight', scarecrow, 76, 84, 0.98), 'gates': ('twilight', gates, 76, 66, 0.98), 'manor': ('twilight', manor, 172, 182, 0.98),
    'taxi': ('city', taxi, 80, 40, 0.98), 'billboard': ('city', billboard, 72, 84, 0.98), 'skyscraper': ('city', skyscraper, 92, 216, 0.98), 'boat': ('beach', boat, 84, 92, 0.98), 'lookout': ('beach', lookout, 56, 90, 0.98), 'lighthouse': ('beach', lighthouse, 116, 196, 0.98),
    'cromlech': ('wales', cromlech, 76, 48, 0.98), 'phonebox': ('wales', phonebox, 32, 64, 0.98), 'gatehouse': ('wales', gatehouse, 212, 142, 0.98),
    'daruma': ('japan', daruma, 48, 48, 0.98), 'nobori': ('japan', nobori, 36, 96, 0.98), 'torii': ('japan', torii, 116, 80, 0.98), 'pagoda': ('japan', pagoda, 212, 34, 0.98), 'flagman': ('alpine', flagman, 96, 74, 0.98), 'viaduct': ('alpine', viaduct, 140, 34, 0.98)})
LANDMARKS = [n for n in sc.SCENERY if sc.SCENERY[n][1].__module__ == __name__]
if __name__ == '__main__':
    with Pool() as pool: print(pool.map(draw, sys.argv[1:] or LANDMARKS, 1))
