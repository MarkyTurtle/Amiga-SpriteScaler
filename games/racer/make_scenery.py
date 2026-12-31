#!/usr/bin/env python3
"""make_scenery.py: draw what stands beside the road in each stage into assets/stages/. Original designs, rendered from simple 3D
shapes by engine/tools/render.py. Run by hand when a design changes; the build uses the pictures.

Every picture uses the same seven colours by number, and each stage has its own version of them (PALETTES): 1 to 4 are an outline and
three shades from dark to light, 5 and 6 a dark and a light second colour, 7 an accent. The rivals and the wreck are drawn in them too, so 1 to 4
must stay a scale from dark to light, and 7 a red or orange."""
import os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *
import tones

FIRST = ['000', '112', '444', '887', 'dcb', '153', '4a3', 'd53']         # the meadows'. The pictures that are in memory in every stage are saved with these
PALETTES = {
    'meadow':  ['000', '112', '444', '887', 'dcb', '153', '4a3', 'd53'],
    'desert':  ['000', '211', '643', 'a75', 'dcb', '254', '5a5', 'd52'],
    'snow':    ['000', '113', '457', '8ac', 'eff', '143', '375', 'd43'],
    'twilight': ['000', '102', '324', '657', 'cad', '253', 'fc4', 'f72'],
    'city':    ['000', '112', '335', '669', 'bbd', '148', 'fd5', 'e35'],
    'volcano': ['000', '100', '422', '855', 'ba9', '911', 'fb3', 'e42'],         # (not in the game at the moment)
    'beach':   ['000', '211', '743', 'b96', 'fed', '273', 'fd3', 'e43'],
    'wales':   ['000', '112', '445', '778', 'ccd', '153', '486', 'd32'],
    'japan':   ['000', '112', '534', 'a87', 'fee', '263', 'f8a', 'd33'],
    'alpine':  ['000', '112', '445', '89a', 'eff', '143', 'fc4', 'd32'],
    'egypt':   ['000', '211', '743', 'b85', 'fdb', '286', 'fc4', 'd42'],
    'norway':  ['000', '012', '235', '578', 'cde', '154', 'fd6', 'c33'],
    'jungle':  ['000', '011', '343', '786', 'dec', '162', 'ac3', 'e52'],
    'london':  ['000', '112', '445', '889', 'ddd', '263', 'fd6', 'd22'],
    'autumn':  ['000', '211', '643', 'a86', 'fed', '473', 'fa3', 'd42'],
    'finale':  ['000', '113', '45a', '7ad', 'fff', '283', 'fd3', 'e34'],
    'rome':    ['000', '211', '754', 'ba8', 'fed', '263', '8a4', 'c52'],
    'petra':   ['000', '200', '733', 'b65', 'fca', '354', 'fd7', 'd42'],
    'india':   ['000', '112', '645', 'a88', 'fee', '275', 'fb3', 'e35'],
    'venice':  ['000', '112', '644', 'b87', 'fed', '265', '6bb', 'd43'],
    'monaco':  ['000', '112', '456', '9aa', 'fff', '164', 'fc4', 'e33'],
    'hongkong': ['000', '102', '335', '768', 'dce', '166', 'fd4', 'f35'],
    'greece':  ['000', '112', '567', 'aa9', 'ffe', '26b', '8a4', 'e43'],
    'moon':    ['000', '001', '334', '778', 'dde', '258', 'fc3', 'e52'],
    'route':   ['000', '211', '643', 'b86', 'fed', '267', '6cc', 'e43'],
    'outback': ['000', '211', '632', 'b64', 'fc9', '463', 'ab5', 'd42'],
}
# Everything beside the road is drawn in perspective, from as near as the bike comes to it. And what has a front is turned to the road: which side of it each is for (make_stages.py keeps them there), by how
# many degrees, and from how close. Signs the most; buildings and cars so that one sees two of their walls. What looks much the same from all around, trees and rocks, can be on both sides
ROUND, RISE = 130, 36
CUT = {'church', 'arch', 'icecastle', 'manor', 'skyscraper', 'lighthouse', 'gatehouse', 'pagoda', 'viaduct', 'treasury', 'colosseum', 'mausoleum', 'basilica', 'palace', 'twintower', 'rocket', 'temple', 'doughnut', 'monolith'}        # blocks.py takes these to pieces, by the pixel: so they are seen straight on
SIGN, HOUSE, CAR = (34, 120), (28, 190), (24, 170)
SIDES = {**{n: (s, *SIGN) for n, s in (('neon', 1), ('bendsign', -1), ('moosesign', -1), ('araf', -1))},
         **{n: (s, *HOUSE) for n, s in (('cottage', 1), ('cabin', 1), ('casino', 1), ('block', 1), ('slots', -1), ('hut', 1), ('teahouse', 1), ('chalet', -1), ('tent', 1), ('rorbu', 1), ('terrace', -1), ('barn', 1), ('haunted', 1), ('mailbox', -1), ('phonebox', 1), ('icecream', -1), ('ruin', -1), ('windmill', 1), ('sandstone', 1), ('igloo', 1), ('tombs', -1), ('dice', -1), ('castle', 1), ('sphinx', -1), ('obelisk', 1), ('stonehead', -1), ('totem', 1), ('toucan', 1), ('luckycat', -1), ('paperlamps', 1), ('stonelantern', -1), ('obsidian', 1), ('headgear', -1))},
         **{n: (s, *CAR) for n, s in (('bus', 1), ('cab', 1), ('taxi', 1), ('wagon', 1), ('woodfence', -1), ('wall', -1), ('gate', 1), ('fishrack', 1), ('cow', 1), ('sheep', -1), ('camel', -1), ('dragon', 1), ('jaguar', 1), ('longship', -1), ('ibex', -1), ('alphorn', 1), ('gates', -1), ('pharaoh', 1), ('lookout', -1), ('skull', 1), ('ufo', 1), ('dune', -1), ('snowman', -1), ('penguins', 1), ('crystals', 1), ('lift', -1), ('lamp', -1), ('parasol', 1), ('boards', -1), ('boat', 1), ('koi', -1), ('daruma', 1), ('nobori', -1), ('cross', 1),
                                          ('flagman', -1), ('pyramid', 1), ('troll', -1), ('runestone', 1), ('guard', -1), ('pumpkin', 1), ('haystack', -1), ('scarecrow', 1), ('ghost', -1))}}
FINE = int(os.environ.get('FINE', 4))

def noise(p, size, seed=0):
    q = p / size + seed
    return (np.sin(q[:, 0] * 2.1 + 1.7 * np.sin(q[:, 1] * 1.3 + seed)) + np.sin(q[:, 1] * 2.3 + 1.9 * np.sin(q[:, 2] * 1.7)) + np.sin(q[:, 2] * 1.9 + 1.5 * np.sin(q[:, 0] * 1.1))) / 3
def rough(shape, deep, size, seed=0): return lambda p: shape(p) + deep * noise(p, size, seed)
def cone(base, top, r, r2=0.4): return rod(base, top, r, r2)
def paint(*rules):
    """rules: (test, colour) from the first to the last, which wins."""
    def f(p):
        c = np.zeros((len(p), 3))
        for test, k in rules: c[test(p) if test else slice(None)] = colour(k)
        return c
    return f

def cactus():
    ribs = lambda a, b, r: (lambda f: lambda p: f(p) + 0.45 * np.sin(np.arctan2(p[:, 2] - a[2], p[:, 0] - a[0]) * 9))(rod(a, b, r))
    g = '5fae58'; f = [Part(ribs((0, -4, 0), (0, 60, 0), 6.5), g, 0.05)]
    for s, y, out, up in ((-1, 26, 15, 24), (1, 34, 14, 18)):
        f.append(Part(blend(3, rod((0, y, 0), (s * out, y + 2, 0), 4.0), rod((s * out, y + 2, 0), (s * out, y + up, 0), 4.4)), g, 0.05))
    f += [Part(ball((-2, 67, -3), 2.6), 'e05528'), Part(ball((14, 57, -3), 2.0), 'e05528')]
    return f
def spire(cracks=False):
    """A pillar of rock: banded sandstone, or black with fire in the cracks."""
    body = lambda p: rough(blend(6, rod((0, -6, 0), (2, 30, 0), 23, 15), rod((2, 30, 0), (-3, 62, 0), 14, 9), rod((-3, 66, 0), (-1, 76, 0), 15, 11)), 1.8, 5)(p) + 0.9 * np.sin(p[:, 1] * 0.75 + noise(p, 9) * 2)
    if cracks:
        tag = lambda p: np.where(np.abs(noise(p, 7, 4) + 0.05) < 0.05, 6, np.where(np.abs(noise(p, 7, 4) + 0.05) < 0.12, 7, 0))
        return [Part(body, '805858', 0.1, tag=tag)]
    return [Part(body, lambda p: np.where((np.sin(p[:, 1] * 0.5 + noise(p, 12) * 1.5) > 0.35)[:, None], colour('c8703c'), colour('c89868')), 0.05)]
def boulder(seed, base, top=None, high=0.6):
    shape = rough(blend(6, ball((-10, 6, 0), (20, 17, 15)), ball((12, 3, -3), (18, 13, 13)), ball((2, 14, 3), (13, 13, 12))), 2.2, 5.5, seed)
    return [Part(shape, (lambda p: np.where((p[:, 1] > 13 + 3 * noise(p, 6))[:, None], colour(top), colour(base))) if top else base, 0.06)]
def lava():
    f = boulder(2, '6a4848'); f[0].tag = lambda p: np.where(np.abs(noise(p, 6, 9)) < 0.06, 6, np.where(np.abs(noise(p, 6, 9)) < 0.15, 7, 0)); return f
def skull():
    bone = 'efe0c8'; f = [Part(blend(2, ball((0, 13, 0), (7, 7, 6)), rod((0, 9, -3), (0, 1.5, -6), 4.2, 3.0)), bone, 0.1)]
    for s in (-1, 1): f += [Part(blend(1.5, rod((s * 6, 16, 0), (s * 13, 18, 0), 1.9, 1.5), rod((s * 13, 18, 0), (s * 15, 25, 0), 1.5, 0.5)), bone, 0.1), Part(ball((s * 3.3, 13, -5.6), (1.9, 2.4, 1.6)), '100808')]
    return f
def pine(snowy=True):
    f = [Part(rod((0, -4, 0), (0, 14, 0), 4, 3.4), '604838')]
    for k in range(5):
        y = 10 + 15 * k; r = 28 - 5.0 * k
        shape = (lambda y, r, k: lambda p: rough(cone((0, y, 0), (0, y + 24, 0), 0.8 * r, 0.6), 2.2, 2.6, k)(np.stack([p[:, 0], y + (p[:, 1] - y) * 1.0 + np.hypot(p[:, 0], p[:, 2]) * 0.34, p[:, 2]], -1)) * 0.75)(y, r, k)
        f.append(Part(shape, (lambda y, k: lambda p: np.where((noise(p, 4.5, k) + (p[:, 1] - y - 3) * 0.055 > (0.15 if snowy else 9))[:, None], colour('f0f8ff'), colour('2f7a52')))(y, k), 0.03))
    return f
def snowman():
    f = [Part(ball((0, 9, 0), (12, 11, 11)), 'f0f8ff'), Part(ball((0, 24, 0), (8.6, 8.6, 8)), 'f0f8ff'), Part(ball((0, 35.5, 0), 6.2), 'f0f8ff'),
         Part(rod((0, 41, 0), (0, 47, 0), 4.0), '202030'), Part(wheel((0, 41, 0), 0.1, 1.2, 6), '202030'), Part(rod((0, 40.8, 0), (0, 41.2, 0), 6.4), '202030'),
         Part(rod((0, 35, -6), (2.4, 34.5, -11), 1.5, 0.5), 'e05030'), Part(blend(1, wheel((0, 30, 0), 0.1, 0.1), rod((-5.6, 30, -3.6), (5.6, 30, -3.6), 2.0), rod((3.6, 30, -6), (5, 20, -8), 1.8)), 'e04838')]
    for s in (-1, 1): f += [Part(ball((s * 2.2, 37, -5.6), 1.0), '101020'), Part(rod((s * 7, 26, 0), (s * 14.5, 32, -1), 0.9), '404050')]
    return f
def cabin():
    logs = lambda p: box((0, 13, 6), (24, 15, 16), 1)(p) + 0.7 * np.abs(np.sin(p[:, 1] * 0.62)) - 0.4
    roof = lambda p: np.maximum(np.abs(p[:, 0]) * 0.62 + (p[:, 1] - 45) * 0.78, np.maximum(np.abs(p[:, 2] - 6) - 20, 26 - p[:, 1] - 0 * p[:, 0]))
    inner = lambda p: roof(p + np.array([0, 3.4, 0]))
    return [Part(lambda p: np.maximum(logs(p), -1e9), '8a6a58', 0.05), Part(lambda p: np.maximum(roof(p), -inner(p)), 'f4faff', 0.1),
            Part(lambda p: np.maximum(inner(p), np.abs(p[:, 2] - 6) - 15), '705040'),
            Part(box((-9, 9, -10.6), (5, 9, 0.9), 0.3), 'c04030'), Part(box((10, 14, -10.6), (6, 5, 0.9), 0.3), 'ffd860', 0, glow=0.5, tag=lambda p: np.where((np.abs(p[:, 0] - 10) < 0.7) | (np.abs(p[:, 1] - 14) < 0.7), 1, 7)),
            Part(box((14, 44, 12), (3.6, 9, 3.6), 0.4), '707888'), Part(ball((14, 53.5, 12), (4.4, 2.0, 4.4)), 'f4faff')]
def block():
    """A city building at night, some of its windows lit."""
    def windows(p):
        x, y = np.floor((p[:, 0] + 24) / 7.0), np.floor(p[:, 1] / 8.0); u, v = (p[:, 0] + 24) % 7.0, p[:, 1] % 8.0
        front = (p[:, 2] < -15.4) & (u > 1.6) & (u < 5.4) & (v > 2.2) & (v < 6.6) & (p[:, 1] > 10) & (p[:, 1] < 88)
        lit = np.sin(x * 12.9 + y * 78.2) * 43758.5 % 1
        return np.where(front, np.where(lit > 0.52, 6, np.where(lit > 0.30, 5, 1)), 0)
    f = [Part(box((0, 45, 0), (25, 47, 16), 0.6), '5a5a8a', 0.1, tag=windows), Part(box((0, 93, 0), (26.5, 1.8, 17.5), 0.5), '9090b8'), Part(box((-8, 98, 4), (9, 5, 7), 0.5), '50507a'),
         Part(rod((14, 94, 0), (14, 107, 0), 0.8), '8888a8'), Part(ball((14, 107, 0), 1.8), 'f04060', glow=1, tag=7), Part(box((0, 4, -16.2), (6, 6, 0.8), 0.3), 'ffd850', glow=1, tag=6)]
    return f
def lamp():
    return [Part(rod((-12, -3, 0), (-12, 70, 0), 1.9, 1.3), '8888b0', 0.4), Part(blend(2, rod((-12, 70, 0), (-6, 80, 0), 1.4), rod((-6, 80, 0), (12, 81, 0), 1.4)), '8888b0', 0.4),
            Part(box((14, 80.6, 0), (8, 2.0, 3.4), 1.2), '7070a0', 0.3), Part(box((14, 78.0, 0), (7, 1.4, 3), 0.8), 'fff0a0', glow=1, tag=6), Part(rod((-12, -3, 0), (-12, 7, 0), 3.2), '505078')]
def neon():
    def face(p):
        x, y = p[:, 0], p[:, 1] - 42; edge = (np.abs(x) > 19) | (np.abs(y) > 13.6); arrow = np.abs(np.abs(y) - np.abs((x + 24) % 16 - 8) * 1.1) < 1.8        # a zigzag and its reflection
        return np.where(edge, 6, np.where(arrow, 7, 1))
    return [Part(box((0, 42, 0), (22, 16.5, 2), 1), '202040', tag=lambda p: np.where(p[:, 2] < -1.4, face(p), 0)), Part(rod((-12, -3, 1), (-12, 27, 1), 1.7), '7878a0', 0.3), Part(rod((12, -3, 1), (12, 27, 1), 1.7), '7878a0', 0.3)]
def dead_tree():
    c = '6a4a48'; f = [blend(3, rod((0, -5, 0), (2, 26, 0), 6, 4), rod((2, 26, 0), (-3, 48, 0), 4, 2.6), rod((-3, 48, 0), (4, 74, 2), 2.6, 0.7),
         rod((1, 24, 0), (19, 42, -3), 3.0, 1.8), rod((19, 42, -3), (27, 62, 0), 1.8, 0.6), rod((17, 40, -3), (29, 41, 0), 1.4, 0.5), rod((0, 36, 0), (-17, 50, 2), 2.6, 1.6), rod((-17, 50, 2), (-20, 70, 0), 1.6, 0.6),
         rod((-15, 48, 2), (-28, 52, 0), 1.3, 0.5), rod((-2, 54, 0), (9, 66, 0), 1.6, 0.6), rod((0, 0, 0), (12, -4, -4), 3.4, 2), rod((0, 0, 0), (-12, -4, -3), 3.4, 2))]
    return [Part(creased(f[0], 0.35, 0.8), c, 0.08)]
def vent():
    """A small cone of cinders with a fire in it."""
    f = [Part(rough(lambda p: np.maximum(cone((0, -4, 0), (0, 22, 0), 17, 6)(p), p[:, 1] - 19), 1.2, 4), '5a3c3c', 0.05)]
    for x, y, r, k in ((0, 23, 6.5, 7), (-3, 31, 4.6, 7), (3, 37, 3.6, 7), (0, 25, 4.2, 6), (-1, 32, 2.6, 6), (1, 43, 1.8, 7)): f.append(Part(ball((x, y, -3 if k == 6 else 0), (r, r * 1.35, r)), 'ff8030', glow=1, tag=k))
    return f
def lettered(text, size, x0, y0):
    """A test for points on the letters of a text, size to a dot, with its lower left corner at x0, y0."""
    bits = np.hstack([np.pad(np.array(list(FONT[c]), int).reshape(7, 5), ((0, 0), (0, 1))) for c in text])[:, :-1]
    def f(p):
        i, j = np.floor((p[:, 0] - x0) / size).astype(int), 6 - np.floor((p[:, 1] - y0) / size).astype(int); ok = (i >= 0) & (i < bits.shape[1]) & (j >= 0) & (j < 7)
        return ok & (bits[np.clip(j, 0, 6), np.clip(i, 0, bits.shape[1] - 1)] > 0)
    return f, bits.shape[1] * size
def bulbs(p, cx, cy, w, h, t, step=5.0, r=1.5):
    """Lamps round the edge of a sign, of two kinds in turn; t: 0 or 1, for one or the other to be lit."""
    x, y = p[:, 0] - cx, p[:, 1] - cy; across = np.abs(np.abs(y) - h) < r; up = np.abs(np.abs(x) - w) < r; n = np.where(across, x, y) / step
    lamp = (across & (np.abs(x) < w + r) | up & (np.abs(y) < h + r)) & (np.abs(n - np.round(n)) * step < r)
    return lamp, (np.round(n).astype(int) + t) % 2 == 0
def casino(t):
    """A casino front: a stepped tower, its name in lights, and lamps that run round the sign."""
    name, wide = lettered('CASINO', 1.35, -23.6, 50.6)
    def face(p):
        front = p[:, 2] < -15; lamp, lit = bulbs(p, 0, 55.4, 27.0, 9.0, t); sign = (np.abs(p[:, 0]) < 28.5) & (np.abs(p[:, 1] - 55.4) < 10.5)
        c = np.where(sign, 1, 0); c = np.where(name(p), 6, c); c = np.where(lamp, np.where(lit, 6, 7), c)
        door = (np.abs(p[:, 0]) < 9) & (p[:, 1] < 20); c = np.where(door, np.where(np.abs(p[:, 0]) < 1, 1, 6), c)
        strip = (np.abs(p[:, 0]) > 13) & (np.abs(p[:, 0]) < 25) & (p[:, 1] > 5) & (p[:, 1] < 41); k = np.floor(p[:, 1] / 4.5).astype(int)
        return np.where(front, np.where(strip & (p[:, 1] % 4.5 > 2), np.where((k + t) % 3 == 0, 7, np.where((k + t) % 3 == 1, 6, 5)), c), 0)
    def crown(p): k = np.floor((p[:, 0] + 40) / 4).astype(int); return np.where((p[:, 2] < -9) & (p[:, 1] > 69) & (p[:, 1] < 84), np.where((k + t) % 2 == 0, 7, 5), 0)
    star = lambda p: length((p - [0, 96, 0]) / [1, 1, 0.5]) - (6.5 + 4.0 * np.cos(5 * np.arctan2(p[:, 0], p[:, 1] - 96)))
    return [Part(box((0, 33, 0), (28.5, 34, 15.5), 0.5), '54548a', 0.1, tag=face), Part(box((0, 55.4, -15.6), (28.5, 10.6, 1.2), 0.5), '202040', tag=face), Part(box((0, 76, 2), (18, 11, 12), 0.5), '6a6aa0', 0.1, tag=crown),
            Part(rod((0, 84, 0), (0, 92, 0), 1.4), '8888b0'), Part(lambda p: star(p) * 0.45, 'ffe060', glow=1, tag=6 if t else 7)]
def slots(t):
    """A sign on two legs: three sevens, with running lamps, and an arrow that points at the road."""
    seven, wide = lettered('777', 1.9, -16.2, 37); 
    def face(p):
        lamp, lit = bulbs(p, 0, 43.5, 20.5, 11.5, t, 5.1); c = np.where(seven(p), 7, np.where((np.abs(p[:, 0]) < 18) & (np.abs(p[:, 1] - 43.5) < 8.6), 4, 1)); return np.where(p[:, 2] < -1.4, np.where(lamp, np.where(lit, 6, 5), c), 0)
    def head(p): return np.where(p[:, 2] < -1.0, np.where(np.floor(p[:, 1] / 3 + t) % 2 == 0, 6, 7), 0)
    return [Part(box((0, 43.5, 0), (22.3, 13.4, 2), 0.8), '202040', tag=face), Part(lambda p: np.maximum(np.abs(p[:, 0]) * 0.8 + np.abs(p[:, 1] - 62) * 0.6 - 7, np.abs(p[:, 2]) - 1.6), 'ff8040', tag=head),
            Part(rod((-12, -3, 1), (-12, 31, 1), 1.7), '7878a0', 0.3), Part(rod((12, -3, 1), (12, 31, 1), 1.7), '7878a0', 0.3)]
def dice():
    def die(c, s, back):
        c = np.array(c, float); faces = {0: [(0, 0), (-.5, -.5), (.5, .5), (-.5, .5), (.5, -.5)], 1: [(-.45, -.45), (.45, .45), (0, 0)], 2: [(-.45, .45), (.45, -.45)]}
        def pips(p):
            q = (back(p) - c) / s; k = np.abs(q).argmax(-1); out = np.zeros(len(p), bool)
            for axis, spots in ((2, faces[0]), (0, faces[1]), (1, faces[2])):
                u, v = [q[:, i] for i in range(3) if i != axis]
                for a, b in spots: out |= (k == axis) & (np.hypot(u - a, v - b) < 0.2)
            return np.where(out, 4, np.where(np.abs(q).max(-1) + np.sort(np.abs(q))[:, 1] > 1.86, 2, 7))
        return Part(lambda p: box(c, (s, s, s), 2.5)(back(p)), 'e83858', 0.3, tag=pips)
    return [die((-10, 12, 0), 12, turn(y=32, about=(-10, 12, 0))), die((14, 10, -8), 10, turn(y=-28, about=(14, 10, -8))), die((-2, 32, -1), 9, turn(y=8, about=(-2, 32, -1)))]
def palm():
    top = np.array([5.0, 66, 0]); f = [Part(blend(3, rod((-6, -4, 0), (-4, 22, 0), 4.6, 3.6), rod((-4, 22, 0), (0, 46, 0), 3.6, 3.0), rod((0, 46, 0), top, 3.0, 2.6)), lambda p: np.where((np.sin(p[:, 1] * 1.25) > 0.2)[:, None], colour('b88a60'), colour('7a5238')), 0.05)]
    for a, long, up in ((0, 27, 9), (48, 25, 14), (100, 19, 17), (150, 24, 14), (182, 26, 8), (228, 23, 6), (300, 24, 5), (270, 17, 15)):
        d = np.array([np.cos(np.radians(a)), 0, np.sin(np.radians(a))]); mid = top + d * long * 0.5 + [0, up * 0.75, 0]; end = top + d * long + [0, up * 0.3 - 13, 0]
        leaf = blend(2, rod(top, mid, 2.0, 3.0), rod(mid, end, 3.0, 0.5)); f.append(Part((lambda leaf, d: lambda p: leaf(p) + 1.1 * np.abs(np.sin((p - top) @ d * 0.9 - p[:, 1] * 0.5)) - 0.3)(leaf, d), '4fae48', 0.05))
    f += [Part(ball(top + [x, -3.5, -3], 2.7), '7a5238', 0.2) for x in (-3.6, 2.6)]; return f
def parasol():
    def stripes(p): return np.where(np.floor((np.arctan2(p[:, 0], -p[:, 2] + 9) / np.pi + 1) * 7) % 2 == 0, 7, 4)
    canopy = lambda p: np.maximum(ball((0, 27, 0), (25, 20, 25))(p), 31 - p[:, 1])
    return [Part(rod((0, -4, 0), (0, 47, 0), 1.3), 'f0f0e8', 0.3), Part(canopy, 'ffffff', tag=stripes), Part(ball((0, 48, 0), 1.9), 'ffe040', tag=6),
            Part(blend(1, box((13, 6, -5), (11, 1.4, 5), 0.8), rod((22, 7, -5), (27, 15, -5), 2.0)), 'ffd840', tag=6), Part(rod((5, 0, -8), (5, 6, -8), 0.9), '805038'), Part(rod((21, 0, -8), (21, 6, -8), 0.9), '805038'), Part(ball((-14, 5.6, -8), 5.6), 'ffffff', 0.4, tag=lambda p: np.where(np.floor((np.arctan2(p[:, 1] - 5.6, p[:, 0] + 14) / np.pi + 1) * 3) % 2 == 0, 6, 4))]
def hut():
    boards = lambda p: np.where(p[:, 2] < -11, np.where(np.floor((p[:, 0] + 40) / 4.4) % 2 == 0, 7, 4), 0)
    roof = lambda p: np.maximum(np.abs(p[:, 0]) * 0.7 + (p[:, 1] - 63) * 0.72, np.maximum(np.abs(p[:, 2]) - 15, 36 - p[:, 1])); inner = lambda p: roof(p + np.array([0, 4.0, 0]))
    return [Part(box((0, 19, 0), (18, 22, 12), 0.5), 'c08060', tag=boards), Part(lambda p: np.maximum(roof(p), -inner(p)), '6a4a38', 0.1), Part(lambda p: np.maximum(inner(p), np.abs(p[:, 2]) - 12), 'ffffff', tag=boards),
            Part(box((0, 14, -12.6), (7, 15, 0.8), 0.4), 'ffd840', tag=lambda p: np.where((np.abs(p[:, 0]) < 0.8) | (np.abs(p[:, 0]) > 6.2), 2, 6)), Part(box((0, -1, -13), (13, 1.8, 4), 0.6), 'b89870')]
def surfboards():
    f = [Part(rod((-19, 17, 3), (19, 17, 3), 1.6), '805038'), Part(rod((-17, -4, 3), (-17, 20, 3), 1.7), '805038'), Part(rod((17, -4, 3), (17, 20, 3), 1.7), '805038')]
    for x, tall, z, a, b in ((-11, 27, 5, 6, 7), (1, 30, -4, 7, 4), (12, 25, 6, 4, 5)):
        about = (x, 0, 0); f.append(Part(ball((x, tall - 3, -1), (6.0, tall, 1.8)), 'ffffff', turns=(turn(z=z, about=about),), tag=(lambda x, a, b, tall: lambda p: np.where((np.abs(p[:, 0] - x) < 1.3) | (np.abs(p[:, 1] - tall * 1.25) < 3.2), b, a))(x, a, b, tall)))
    return f
def sandcastle():
    s = 'd8b078'; f = [Part(rough(box((0, 5, 0), (19, 8, 12), 2), 0.7, 4), s, 0.05)]
    for x, h, r, z in ((-16, 17, 6.5, -7), (16, 17, 6.5, -7), (0, 25, 8, 2)):
        f.append(Part((lambda x, h, r, z: lambda p: np.minimum(np.maximum(rough(rod((x, -4, z), (x, h, z), r, r * 0.8), 0.6, 4, x)(p), p[:, 1] - h), np.maximum(np.hypot(p[:, 0] - x, p[:, 2] - z) - r * 0.95, np.maximum(np.abs(p[:, 1] - h) - 2.2, 2.4 * np.sin(np.arctan2(p[:, 2] - z, p[:, 0] - x) * 6)))) * 0.8)(x, h, r, z), s, 0.05))
    f += [Part(box((0, 3.6, -12), (3.6, 5.4, 1.2), 0.8), '483020'), Part(rod((0, 25, 2), (0, 37, 2), 0.8), '805038'), Part(box((5, 34, 2), (4.6, 2.8, 0.5), 0.2), 'f04030', tag=7)]; return f
def windmill(t):
    """A white mill with red sails; t turns them."""
    f = [Part(rod((0, -4, 0), (0, 52, 0), 17, 10.5), 'd8d8d0', 0.1), Part(lambda p: np.maximum(rod((0, 50, 0), (0, 72, 0), 12.5, 1.5)(p), 50 - p[:, 1]), 'd05a38', 0.2, tag=lambda p: np.where(np.floor(p[:, 1] / 3) % 2 == 0, 7, 0)), Part(box((0, 8, -14.5), (5, 11, 3), 0.8), '704030'), Part(ball((0, 36, -11), (3.4, 4, 3)), '303038')]
    for k in range(4):
        a = np.radians(90 * k + (18 if t else 63)); d = np.array([np.cos(a), np.sin(a), 0]); n = np.array([-np.sin(a), np.cos(a), 0]); hub = np.array([0, 56.0, -17])
        def sail(p, d=d, n=n): q = p - hub; u, v = q @ d, q @ n; return np.maximum(np.maximum(np.abs(u - 20) - 13.5, np.abs(v - 3.2) - 4.4), np.abs(q[:, 2]) - 0.8)
        f += [Part(rod(hub, hub + 34 * d, 1.2), '504030'), Part(sail, 'ffffff', tag=lambda p, d=d: np.where(np.floor(((p - hub) @ d) / 4.5) % 2 == 0, 7, 4))]
    return f + [Part(ball((0, 56, -18), 2.6), '504030')]
def sheep():
    f = []
    for x, z, s in ((-15, 4, 1), (13, -5, -1)):
        f += [Part(rough(blend(3, ball((x - 5, 14, z), (9, 8, 8)), ball((x + 5, 14, z), (9, 8, 8))), 1.0, 2.0, x), 'f4f4ec', 0.05, glow=0.25), Part(blend(1, ball((x + s * 14, 17, z - 2), (4.4, 5.2, 4)), ball((x + s * 11.5, 21, z), (2.2, 1.4, 1.4))), '282830'), Part(ball((x + s * 15, 18, z - 5.6), 0.9), 'ffffff', glow=1)]
        f += [Part(rod((x + a, 7, z - 3), (x + a, -2, z - 3), 1.5), '282830') for a in (-8, -3, 4, 8)]
    return f
def ufo(t):
    """A flying saucer that did not stop in time, its lamps still running."""
    tip = turn(z=17, about=(0, 14, 0)); lamp = lambda p: np.where((np.abs(p[:, 1] - 15.5) < 2.0) & (np.abs(np.sin(np.arctan2(p[:, 0], -p[:, 2]) * 5)) > 0.62), np.where((np.floor(np.arctan2(p[:, 0], -p[:, 2]) * 5 / np.pi + 0.5) + t) % 2 == 0, 7, 6), 0)
    return [Part(ball((0, 15, 0), (30, 7.5, 24)), 'c8c0b8', 0.6, 20, turns=(tip,), tag=lamp), Part(ball((0, 22, 0), (13, 12, 12)), '80c0b0', 0.8, 24, turns=(tip,), tag=lambda p: np.where((p[:, 0] < -3) & (p[:, 1] > 27) & (p[:, 0] > -8), 4, 5 if False else 0)), Part(ball((3, 24, -8), (4, 5.5, 4)), '60c060', tag=lambda p: np.where((np.abs(np.abs(p[:, 0] - 3) - 1.8) < 1.0) & (np.abs(p[:, 1] - 25) < 1.6), 1, 6), turns=(tip,)),
            Part(rough(ball((8, 0, -8), (26, 6, 12)), 1.5, 5), 'c89868')]
def penguins():
    f = []
    for x, z, k, a in ((-15, 2, 1.0, 20), (3, -6, 1.12, -10), (18, 3, 0.72, -30)):
        b = turn(y=a, about=(x, 0, z)); add = lambda s, c, tag=0: f.append(Part(s, c, 0.2, turns=(b,), tag=tag))
        add(blend(3, ball((x, 13 * k, z), (8.6 * k, 13 * k, 7.6 * k)), ball((x, 27 * k, z), (6 * k, 6.4 * k, 6 * k))), '20243c', lambda p, x=x, z=z, k=k: np.where((p[:, 2] < z - 1.5) & (np.hypot((p[:, 0] - x) / (6.0 * k), (p[:, 1] - 13 * k) / (10.5 * k)) < 1), 4, np.where((np.hypot(np.abs(p[:, 0] - x) - 2.3 * k, p[:, 1] - 28 * k) < 1.7 * k) & (p[:, 2] < z), 4, 1)))
        add(rod((x, 25 * k, z - 5 * k), (x, 24 * k, z - 10 * k), 2.0 * k, 0.6), 'f06030', 7)
        for s in (-1, 1): add(ball((x + s * 9 * k, 14 * k, z), (2 * k, 8 * k, 4 * k)), '20243c', 1); add(ball((x + s * 3.6 * k, 0.6, z - 5 * k), (3 * k, 1.4, 4 * k)), 'f06030', 7)
    return f
def igloo():
    blocks = lambda p: np.where((p[:, 1] % 6.4 < 0.9) | (np.abs((np.arctan2(p[:, 0], -p[:, 2]) * 28 / 9 + (np.floor(p[:, 1] / 6.4) % 2) * 1.5) % 3) < 0.28), 3, 0)
    return [Part(lambda p: np.maximum(ball((0, 0, 4), (28, 29, 22))(p), -p[:, 1] - 3), 'f4faff', 0.15, tag=blocks), Part(lambda p: np.maximum(rod((0, 4, -8), (0, 4, -22), 12)(p), -p[:, 1] - 3), 'f4faff', 0.15), Part(ball((0, 3, -32), (8, 10.5, 4)), '182038', tag=1)]
def pumpkin():
    f = []
    for x, z, k in ((-12, 0, 1.0), (13, -5, 0.78)):
        c = np.array([x, 11 * k, z])
        def body(p, c=c, k=k): q = p - c; return ball((0, 0, 0), (15 * k, 11.5 * k, 13 * k))(q) + 1.0 * k * np.abs(np.sin(np.arctan2(q[:, 0], q[:, 2]) * 5))
        def grin(p, c=c, k=k):
            u, v = np.abs(p[:, 0] - c[0]) / k, (p[:, 1] - c[1]) / k; eye = (v > 0.6) & (v < 6.4) & (np.abs(u - 5.2) < (6.4 - v) * 0.62); mouth = (u < 9.6) & (np.abs(v + 4.6 - 0.035 * u * u) < 1.9) & ~((np.abs(u - 3) < 1) & (v > -4.6))
            return np.where((p[:, 2] < c[2]) & (eye | mouth), 6, np.where(np.abs(np.sin(np.arctan2(p[:, 0] - c[0], p[:, 2] - c[2]) * 5)) < 0.2, 2, 7))
        f += [Part(body, 'f07820', 0.2, tag=grin), Part(rod((x, 21 * k, z), (x + 3 * k, 27 * k, z), 2.2 * k, 1.5 * k), '406030', tag=5)]
    return f
def haunted(t):
    """A crooked old house. The lights go on and off."""
    def windows(p):
        out = np.zeros(len(p), int)
        for n, (x, y, w, h) in enumerate(((-13, 20, 4, 6), (12, 20, 4, 6), (-10, 47, 3.6, 5.6), (11, 45, 3.6, 5.6), (0, 78, 3, 4.4))):
            q = (np.abs(p[:, 0] - x) < w) & (np.abs(p[:, 1] - y) < h) & (p[:, 2] < -8); bar = (np.abs(p[:, 0] - x) < 0.7) | (np.abs(p[:, 1] - y) < 0.7); out[q] = np.where(bar[q], 1, 6 if (n + t) % 2 == 0 or n == 4 else 2)
        out[(np.abs(p[:, 0]) < 5) & (p[:, 1] < 16) & (p[:, 2] < -12)] = 1; return out
    lean = turn(z=4, about=(0, 0, 0)); wood = lambda p: np.where((p[:, 1] % 5 < 0.9)[:, None], colour('302040'), colour('6a5474')); back = turn(z=-7, about=(0, 62, 0))
    roof = lambda y, w, h: lambda p: np.maximum(np.abs(p[:, 0]) * h / w + (p[:, 1] - y - h), np.maximum(np.abs(p[:, 2]) - 17, y - p[:, 1])) * 0.6
    return [Part(box((0, 16, 0), (23, 20, 13), 0.5), wood, 0.05, tag=windows, turns=(lean,)), Part(box((0, 45, 0), (18, 13, 12), 0.5), wood, 0.05, tag=windows, turns=(lean,)), Part(roof(34, 28, 9), '4a3458', turns=(lean,)), Part(roof(57, 23, 16), '4a3458', turns=(lean,)),
            Part(box((0, 76, 0), (7, 13, 9), 0.5), wood, 0.05, tag=windows, turns=(back,)), Part(roof(88, 11, 17), '4a3458', turns=(back,)), Part(box((14, 71, 4), (3, 9, 3), 0.4), '5a4454', turns=(lean,))]
def ghost():
    sheet_ = lambda p: rough(lambda q: np.maximum(rod((0, 6, 0), (0, 40, 0), 15, 11)(q), 8 + 3.5 * np.sin(q[:, 0] * 0.75) - q[:, 1]), 0.5, 5)(p) * 0.8
    face = lambda p: np.where((p[:, 2] < 0) & ((np.hypot((np.abs(p[:, 0]) - 4) / 2.0, (p[:, 1] - 41) / 3.2) < 1) | (np.hypot(p[:, 0] / 2.6, (p[:, 1] - 32) / 3.8) < 1)), 1, 0)
    return [Part(sheet_, 'f0ecff', 0.1, glow=0.35, tag=face)] + [Part(blend(3, rod((s * 9, 32, -2), (s * 17, 37, -8), 4.2, 3.0), ball((s * 18, 39, -9), 3.4)), 'f0ecff', 0.1, glow=0.35) for s in (-1, 1)]
def tombs():
    f = []
    for x, z, h, a in ((-16, 0, 24, -9), (12, -5, 19, 7)):
        lean = turn(z=a, about=(x, 0, z)); cross = lambda p, x=x, h=h: np.where((p[:, 2] < z) & ((np.abs(p[:, 0] - x) < 1.1) & (np.abs(p[:, 1] - h * 0.72) < 5.5) | (np.abs(p[:, 0] - x) < 4) & (np.abs(p[:, 1] - h * 0.8) < 1.1)), 1, 0)
        f.append(Part(lambda p, x=x, z=z, h=h: np.maximum(np.minimum(box((x, h / 2 - 3, z), (9, h / 2 + 3, 3.4), 1)(p), np.maximum(np.hypot(p[:, 0] - x, p[:, 1] - h) - 9, np.abs(p[:, 2] - z) - 3.4)), -99), 'b0a0c0', 0.1, turns=(lean,), tag=cross))
    return f + [Part(rough(ball((-2, -2, -4), (30, 6, 9)), 1.0, 3), '3c7a48')]
def icecream():
    """A kiosk under a giant cone."""
    waffle = lambda p: np.where((np.floor((p[:, 0] + p[:, 1]) / 4) + np.floor((p[:, 0] - p[:, 1]) / 4)) % 2 == 0, 3, 2)
    awning = lambda p: np.where(np.floor((p[:, 0] + 40) / 5) % 2 == 0, 7, 4)
    return [Part(box((0, 14, 2), (21, 17, 11), 0.6), 'f4e8d8', tag=lambda p: np.where((p[:, 2] < -8) & (np.abs(p[:, 0]) < 14) & (p[:, 1] > 13) & (p[:, 1] < 26), 1, np.where((p[:, 2] < -8) & (p[:, 1] < 10), 6, 0))), Part(lambda p: np.maximum(box((0, 30, -6), (23, 4.4, 9), 0.5)(p), (p[:, 1] - 33) - (p[:, 2] + 6) * 0.4), 'ffffff', tag=awning), Part(ball((3, 19, -7), 3.6), 'f0c8a0', tag=4),
            Part(rod((0, 36, 2), (0, 62, 2), 1.5, 11), 'c89048', tag=waffle), Part(ball((-6, 71, 1), 9.5), 'ff6058', tag=7), Part(ball((7, 71, 0), 9.5), 'ffe0a0', tag=6), Part(ball((0, 82, 1), 9.8), 'fff4e8', 0.2, glow=0.2), Part(ball((0, 92.5, 0), 3.0), 'f04030', tag=7)]
def cottage():
    """Whitewashed, with a slate roof and smoke-black chimneys at both ends."""
    slates = lambda p: np.where((p[:, 1] % 3.4 < 0.8) | ((p[:, 0] + np.floor(p[:, 1] / 3.4) * 2.5) % 5 < 0.6), 1, 2)
    roof = lambda p: np.maximum((np.abs(p[:, 2]) * 0.75 + (p[:, 1] - 42) * 0.66), np.maximum(np.abs(p[:, 0]) - 33, 25 - p[:, 1])) * 0.8
    def front(p):
        c = np.zeros(len(p), int); f = p[:, 2] < -13
        for x, y in ((-19, 9), (19, 9), (-19, 21), (0, 21), (19, 21)): q = f & (np.abs(p[:, 0] - x) < 4.4) & (np.abs(p[:, 1] - y) < 4); c[q] = np.where((np.abs(p[:, 0] - x) < 0.7) | (np.abs(p[:, 1] - y) < 0.7), 4, 1)[q]
        c[f & (np.abs(p[:, 0]) < 4.4) & (p[:, 1] < 13)] = 7; return c
    f = [Part(box((0, 11, 0), (31, 16, 14), 0.4), 'e4e4ec', 0.05, tag=front), Part(roof, '555566', tag=slates)]
    for x in (-27, 27): f += [Part(box((x, 42, 0), (4, 8, 4), 0.4), '8a8a94', 0.1), Part(rod((x, 49, 0), (x, 53, 0), 1.8), 'c04030', tag=7)]
    return f
def wall():
    """Dry stone, as between the fields."""
    stones = lambda p: np.where((p[:, 1] % 5 < 0.9) | ((p[:, 0] + np.floor(p[:, 1] / 5) * 4.3 + 40) % 9 < 0.9), 1, np.where(np.sin(np.floor(p[:, 1] / 5) * 7.7 + np.floor((p[:, 0] + np.floor(p[:, 1] / 5) * 4.3 + 40) / 9) * 5.1) > 0.2, 3, 2))
    return [Part(rough(box((0, 7, 0), (36, 10, 4), 1.5), 0.6, 4), '888894', 0.05, tag=stones)] + [Part(ball((x, 17.5, 0), (3.4, 4, 3.4)), 'a0a0ac', 0.05) for x in range(-32, 36, 7)] + [Part(rough(ball((-24, -1, -6), (12, 5, 5)), 1, 3), '3c8a58')]
def headgear(t):
    """The winding gear over a pit, its wheels turning."""
    s = '707080'; f = [Part(rod((x, -4, z), (x * 0.5, 74, z * 0.5), 1.8), s, 0.2) for x in (-13, 13) for z in (-9, 9)]
    f += [Part(rod((13, 72, 0), (31, -4, 0), 2.0), s, 0.2)] + [Part(rod((-13 + y * 0.09, y, -9), (13 - y * 0.09, y + 17, -8), 1.1), s) for y in (4, 40)] + [Part(rod((13 - y * 0.09, y, -9), (-13 + y * 0.09, y + 17, -8), 1.1), s) for y in (4, 40)]
    f += [Part(box((0, 73, 0), (13, 1.6, 7), 0.5), '9090a0'), Part(lambda p: np.hypot(np.hypot(p[:, 0], p[:, 1] - 88) - 13, p[:, 2] + 3) - 1.9, 'd04030', tag=7), Part(ball((0, 88, -3), 2.4), '202030')]
    for k in range(3): a = np.radians(60 * k + 30 * t); d = np.array([np.cos(a), np.sin(a), 0]) * 13; f.append(Part(rod(np.array([0, 88, -3]) - d, np.array([0, 88, -3]) + d, 0.9), 'd0d0d8', tag=4))
    return f + [Part(box((-22, 8, 4), (9, 12, 9), 0.5), '985a4c', 0.05), Part(box((-22, 21, 4), (10, 1.6, 10), 0.5), '505060')]
def araf():
    word, wide = lettered('ARAF', 1.65, -19, 35); edge = lambda p: (np.abs(p[:, 0]) > 20) | (np.abs(p[:, 1] - 41) > 9.6)
    return [Part(box((0, 41, 0), (22, 11.6, 1.4), 0.8), 'ffffff', tag=lambda p: np.where(edge(p), 7, np.where(word(p), 1, 4))), Part(rod((-12, -3, 1), (-12, 30, 1), 1.4), '888898', 0.3), Part(rod((12, -3, 1), (12, 30, 1), 1.4), '888898', 0.3)]
DRAGON = """.....#....##......
....###..####.....
#..#####.####...#.
##..###########..#
.##..############.
..##########..##..
...###..#####.....
..##.#...#..##....
.##..##.##...##..."""
def flag():
    """The red dragon on white and green."""
    bits = np.array([[c == '#' for c in line] for line in DRAGON.split()])
    def cloth(p):
        i, j = np.floor((p[:, 0] + 14) / 1.75).astype(int), np.floor((72 - p[:, 1]) / 1.75).astype(int); ok = (i >= 0) & (i < bits.shape[1]) & (j >= 0) & (j < bits.shape[0])
        return np.where(ok & bits[np.clip(j, 0, bits.shape[0] - 1), np.clip(i, 0, bits.shape[1] - 1)], 7, np.where(p[:, 1] > 64, 4, 6))
    wave_ = lambda p: np.maximum(np.abs(p[:, 2] - 1.2 * np.sin(p[:, 0] * 0.22)) - 0.8, np.maximum(np.abs(p[:, 0] - 1) - 20, np.abs(p[:, 1] - 64 - 1.4 * np.sin(p[:, 0] * 0.22)) - 12)) * 0.7
    return [Part(rod((-20, -4, 0), (-20, 80, 0), 1.3), 'c8c8d0', 0.3), Part(ball((-20, 81, 0), 2.2), 'c8c8d0', 0.4), Part(wave_, 'ffffff', tag=cloth)]
def traffic_cone(): return [Part(cone((0, 1, 0), (0, 24, 0), 7.5, 1.6), 'f05030', tag=lambda p: np.where((p[:, 1] > 9) & (p[:, 1] < 15), 4, 7)), Part(box((0, 0.4, 0), (10, 1.5, 8), 0.6), '303038', tag=1)]
def drift(): return [Part(rough(blend(4, ball((-6, -7, 0), (28, 17, 12)), ball((14, -8, -3), (20, 14, 10))), 0.7, 5), 'e8cc90', 0.02, tag=lambda p: np.where(np.sin(p[:, 1] * 1.5 + p[:, 0] * 0.22) > 0.62, 3, 4))]
def roadblock():
    stripes = lambda p: np.where(np.floor((p[:, 0] + p[:, 1] * 0.8 + 80) / 8) % 2 == 0, 7, 4)
    f = [Part(box((0, y, 0), (29, 4.6, 1.4), 0.4), 'ffffff', tag=stripes) for y in (13, 28)]
    for x in (-22, 22): f += [Part(rod((x, -3, 2), (x, 34, 2), 1.7), '606070', 0.2), Part(ball((x, 38, 1), 3.6), 'f04030', glow=1, tag=7)]
    return f
# --- Japan
def sakura():
    """A cherry tree in blossom."""
    f = [Part(blend(3, rod((0, -4, 0), (-3, 18, 0), 5.0, 3.8), rod((-3, 18, 0), (4, 36, 0), 3.8, 2.6), rod((-2, 20, 0), (-18, 38, 0), 2.6, 1.6), rod((2, 26, 0), (20, 42, 0), 2.4, 1.5)), '5a4044', 0.05)]
    bloom = lambda p: np.where((noise(p, 3.4, 2) > 0.34) & (p[:, 1] > 44), 4, np.where(noise(p, 3.0, 7) + (54 - p[:, 1]) * 0.018 > 0.42, 3, 6))
    for x, y, z, r in ((-20, 46, 0, 13), (0, 58, 2, 17), (20, 50, 0, 14), (-8, 46, -8, 11), (9, 44, -7, 10), (-27, 38, 0, 7), (28, 41, 0, 7)): f.append(Part(rough(ball((x, y, z), (r, r * 0.82, r)), 1.8, 2.6, x), 'ffa0b8', 0.05, tag=bloom))
    return f
def stone_lantern():
    s = 'a8989c'; cap = lambda p: np.maximum((np.hypot(p[:, 0], p[:, 2]) * 0.62 + p[:, 1] - 44) * 0.8, 33 - p[:, 1])
    return [Part(box((0, 1, 0), (11, 4, 9), 0.8), s, 0.05), Part(rod((0, 3, 0), (0, 19, 0), 4.2, 3.6), s, 0.05), Part(box((0, 20.5, 0), (11, 2.2, 9), 0.7), s, 0.05), Part(box((0, 28, 0), (7, 6, 6), 0.6), s, 0.05, tag=lambda p: np.where((p[:, 2] < -5) & (np.abs(p[:, 0]) < 4) & (np.abs(p[:, 1] - 28) < 3.6), np.where(np.abs(p[:, 0]) < 0.8, 1, 4), 0)), Part(cap, s, 0.05), Part(ball((0, 46, 0), (2.8, 3.8, 2.8)), s, 0.1)]
def bamboo():
    f = []
    for x, z, h, a in ((-13, 3, 84, -4), (-5, -2, 92, 2), (4, 3, 80, 5), (12, 0, 88, 8), (-19, 1, 66, -9)):
        f.append(Part(rod((x, -4, z), (x + a, h, z), 2.1, 1.3), '4f9a48', 0.2, tag=lambda p: np.where(p[:, 1] % 11 < 1.2, 1, 5)))
        for k, y in enumerate(range(26, h, 9)): s = 1 if k % 2 else -1; b = np.array([x + a * y / h, y, z - 1]); f.append(Part(blend(1, rod(b, b + [s * 10, 3, -2], 1.7, 0.5), rod(b, b + [s * 7, -4, -3], 1.5, 0.4)), '6ab850', 0.1, tag=lambda p, k=k: np.where(noise(p, 4, k) > 0.1, 5, 0)))
    return f
def teahouse():
    def front(p):
        f = p[:, 2] < -12; c = np.where(f, 4, 3); u = (p[:, 0] + 60) % 11; c = np.where(f & ((u < 1.1) | (np.abs(p[:, 1] - 12) < 0.7) | (np.abs(p[:, 1] - 21) < 0.7)), 2, c)
        return np.where(f & (np.abs(p[:, 0]) < 6) & (p[:, 1] < 22), 7, c)
    def roof(y, half, high, deep): return lambda p: np.maximum((p[:, 1] - y - high + np.abs(p[:, 0]) * high / half * (1.5 - 0.5 * np.abs(p[:, 0]) / half)) * 0.62, np.maximum(np.maximum(np.abs(p[:, 2]) - deep, y - 2.4 + 3.4 * (p[:, 0] / half) ** 2 - p[:, 1]), np.abs(p[:, 0]) - half))
    tiles = lambda p: np.where((p[:, 0] + 90) % 5 < 1.1, 1, 2)
    return [Part(box((0, 3, 0), (32, 3, 15), 0.5), '6a5044'), Part(box((0, 16, 0), (28, 13, 13), 0.4), 'fff4ec', tag=front), Part(roof(29, 38, 13, 19), '504858', tag=tiles), Part(box((0, 43, 0), (15, 4, 8), 0.4), 'fff4ec', tag=front), Part(roof(47, 23, 10, 12), '504858', tag=tiles)] + [Part(ball((x, 21, -17), (3.2, 4.2, 3.2)), 'f04038', tag=7) for x in (-20, 20)]
def koi(t):
    """Carp streamers on a pole, in the wind."""
    f = [Part(rod((-20, -4, 0), (-20, 88, 0), 1.3), 'b09888', 0.3), Part(ball((-20, 89, 0), 2.6), 'ffe0c0', tag=6)]
    for k, (y, c, long) in enumerate(((78, 7, 37), (61, 2, 32), (46, 6, 27))):
        w = lambda x, y=y, k=k: y + 2.6 * np.sin((x + 18) * 0.2 + k * 2 + (np.pi if t else 0)) * np.clip((x + 18) / 14, 0, 1) - (x + 18) * 0.08
        body = lambda p, y=y, long=long, w=w: np.maximum(np.hypot(p[:, 1] - w(p[:, 0]), p[:, 2]) - np.interp(p[:, 0], [-18, -12, long - 26, long - 21, long - 17], [5.6, 6.4, 3.0, 5.0, 6.4]), np.maximum(-18 - p[:, 0], p[:, 0] - long + 17)) * 0.6
        f.append(Part(body, 'ffffff', tag=lambda p, y=y, c=c, w=w: np.where(np.hypot(p[:, 0] + 14, p[:, 1] - w(p[:, 0]) - 1) < 2.0, 1, np.where(p[:, 0] < -9.5, 4, np.where((np.sin(p[:, 0] * 1.25) > 0.35) & (np.abs(p[:, 1] - w(p[:, 0])) < 4.4), 4 if c != 2 else 3, c)))))
    return f
def lucky_cat():
    """It waves for good luck."""
    w = 'fff8f4'; f = [Part(blend(3, ball((0, 13, 0), (14, 14, 11)), ball((0, 34, 0), (13, 11, 10))), w, 0.2, tag=lambda p: np.where((p[:, 2] < -4) & (np.abs(p[:, 1] - 24) < 1.9), 7, np.where((p[:, 2] < 0) & ((np.hypot((np.abs(p[:, 0]) - 5) / 1.0, (p[:, 1] - 36) / 1.5) < 1.7) | (np.hypot(p[:, 0], p[:, 1] - 32) < 1.4)), 1, 0)))]
    for s in (-1, 1): f.append(Part(rod((s * 8, 42, 0), (s * 10, 50, 0), 4, 0.8), w, 0.1, tag=lambda p: np.where((p[:, 2] < -1.4) & (p[:, 1] > 43), 7, 0)))
    return f + [Part(blend(2, rod((12, 18, -3), (18, 36, -5), 4, 3.8), ball((18, 40, -6), 5)), w, 0.2), Part(ball((0, 13, -11), (6.4, 7.4, 3)), 'ffd060', 0.4, tag=lambda p: np.where((np.abs(p[:, 0]) < 0.9) | (np.abs(np.abs(p[:, 1] - 13) - 3) < 0.8), 2, 6)), Part(ball((0, 23, -11), 2.4), 'ffd060', tag=6)] + [Part(ball((s * 8, 2, -9), (5, 4, 6)), w, 0.1) for s in (-1, 1)]
def paper_lamps():
    f = [Part(rod((x, -4, 1), (x, 52, 1), 1.7), '6a4844', 0.1) for x in (-20, 20)] + [Part(rod((-25, 50, 1), (25, 50, 1), 1.9), 'c83838', tag=7)]
    for x, y in ((-11, 36), (11, 36)): f += [Part(ball((x, y, -2), (8.4, 10.6, 8)), 'f04838', glow=0.4, tag=lambda p, y=y: np.where(np.abs(np.abs(p[:, 1] - y) - 9.4) < 1.5, 1, np.where(np.abs((p[:, 1] - y) % 4 - 2) < 0.6, 2, np.where(np.abs(p[:, 1] - y) < 3.4, 4, 7)))), Part(rod((x, 46, -1), (x, 50, 0), 0.7), '302028')]
    return f
# --- the Alps
def chalet():
    logs = lambda p: np.where((p[:, 1] % 4.4 < 0.9), 1, 2)
    def front(p):
        c = np.where(p[:, 1] < 13, 4, logs(p)); f = p[:, 2] < -14
        for x, y in ((-18, 22), (0, 22), (18, 22), (-8, 37), (8, 37)): q = f & (np.abs(p[:, 0] - x) < 4) & (np.abs(p[:, 1] - y) < 4); c[q] = np.where((np.abs(p[:, 0] - x) < 0.8) | (np.abs(p[:, 1] - y) < 0.8), 4, 6)[q]
        c[f & (np.abs(p[:, 0]) < 5) & (p[:, 1] < 11)] = 7; return c
    roof = lambda p: np.maximum((np.abs(p[:, 0]) * 0.56 + p[:, 1] - 58) * 0.87, np.maximum(np.abs(p[:, 2]) - 22, 33 - p[:, 1])); inner = lambda p: roof(p + np.array([0, 4.4, 0]))
    walls = lambda p: np.maximum(np.maximum(box((0, 22, 0), (27, 28, 15), 0.4)(p), (np.abs(p[:, 0]) * 0.56 + p[:, 1] - 55) * 0.87), -99)
    f = [Part(walls, '8a5a3c', 0.05, tag=front), Part(lambda p: np.maximum(roof(p), -inner(p)), '907068', 0.05, tag=lambda p: np.where(p[:, 2] < -20, 4, 2)), Part(box((0, 15.5, -17), (28, 1.8, 3), 0.4), 'a87850', tag=2), Part(box((15, 53, 6), (3.4, 8, 3.4), 0.4), 'b0b0b8')]
    return f + [Part(ball((x, 18.6, -19), (3.6, 2.4, 2)), 'f04030', tag=7) for x in (-23, -12, -4, 4, 12, 23)]
def alphorn():
    """A player and his horn."""
    f = [Part(rod((x, -3, 0), (x, 17, 0), 3.4), '484c58') for x in (12, 20)] + [Part(rod((16, 20, 0), (16, 34, 0), 7.4, 6.6), 'd04030', tag=lambda p: np.where((p[:, 2] < 0) & (np.abs(p[:, 0] - 16) < 1.6), 4, 7)), Part(ball((15, 45, 0), 5.4), 'f0c8a8', tag=4), Part(box((15, 52.5, 0), (4, 2.6, 4), 1), '306840', tag=5), Part(box((15, 49.4, 0), (8, 1.1, 6), 0.8), '306840', tag=5), Part(ball((12, 45.5, -5), 0.9), '101018', tag=1)]
    return f + [Part(blend(2, rod((9, 42, -4), (-20, 5, -9), 1.4, 3.0), rod((-20, 5, -9), (-29, 8, -10), 3.2, 7.5)), 'e0b070', 0.2, tag=6), Part(ball((-33, 10, -11), (3, 6, 5)), '302018', tag=1), Part(rod((20, 32, -3), (6, 36, -6), 2.4), 'd04030', tag=4)]
def ibex():
    c = '988478'; f = [Part(rough(blend(6, ball((-4, 2, 2), (30, 15, 14)), ball((13, 3, 0), (20, 12, 12))), 2.2, 5.5, 3), 'a0a4b0', 0.05), Part(blend(3, ball((-6, 32, 0), (13, 7.6, 6)), ball((6, 32, 0), (9, 7.4, 6))), c, 0.05, tag=lambda p: np.where(p[:, 1] < 27.4, 4, np.where(noise(p, 6) > 0.2, 3, 2)))]
    f += [Part(rod((x, 28, z), (x + 1, 13, z), 2.4, 1.6), c, tag=2) for x, z in ((-14, -3), (-9, 3), (6, -3), (11, 3))] + [Part(blend(2, rod((11, 35, 0), (18, 46, -1), 4.4, 3.4), rod((18, 46, -1), (26, 44, -2), 3.6, 2.2)), c, 0.05, tag=lambda p: np.where(noise(p, 6) > 0.3, 3, 2)), Part(rod((21, 41, -2), (21, 37, -2), 1.4, 0.5), 'e8e0d8', tag=4)]
    for z in (-2, 2): f.append(Part(blend(1.5, rod((18, 49, z), (15, 60, z), 2.2, 2.0), rod((15, 60, z), (4, 64, z), 2.0, 1.4), rod((4, 64, z), (-4, 58, z), 1.4, 0.7)), 'c8b898', 0.2, tag=lambda p: np.where((p[:, 0] + p[:, 1]) % 4 < 1.1, 1, 4)))
    return f
def spruce():
    f = pine(False)
    for k, part in enumerate(f[1:]): part.tag = lambda p, k=k: np.where(noise(p, 3.6, k) < -0.32, 1, 5)
    return f
def summit_cross():
    f = [Part(rod((0, 6, 0), (0, 78, 0), 2.6), '9a7050', 0.05, tag=2), Part(rod((-19, 58, 0), (19, 58, 0), 2.6), '9a7050', 0.05, tag=2)]
    for x, y, z, r in ((-10, 3, 0, 9), (8, 2, -4, 10), (0, 10, 2, 9), (-2, 2, -9, 8), (15, 0, 3, 7)): f.append(Part(rough(ball((x, y, z), (r, r * 0.75, r)), 0.9, 3, x), 'b0b4c0', 0.05))
    return f + [Part(ball((0, 58, -3), 3.4), 'ffd050', 0.3, tag=6)]
def bend_sign():
    """What there is before a hairpin."""
    arrow = lambda p: (np.abs(p[:, 0] + 7) < 2.2) & (p[:, 1] > 30) & (p[:, 1] < 46) | (np.abs(p[:, 0] - 6) < 2.2) & (p[:, 1] > 37) & (p[:, 1] < 46) | (np.abs(np.hypot(p[:, 0] + 0.5, p[:, 1] - 46) - 6.5) < 2.2) & (p[:, 1] > 46) | (p[:, 1] < 38) & (p[:, 1] > 29) & (np.abs(p[:, 0] - 6) < (p[:, 1] - 29) * 0.7)
    return [Part(box((0, 42, 0), (17, 17, 1.4), 1.6), 'ffd040', tag=lambda p: np.where((np.abs(p[:, 0]) > 15) | (np.abs(p[:, 1] - 42) > 15), 1, np.where(arrow(p), 1, 6))), Part(rod((0, -3, 1), (0, 26, 1), 1.8), '909098', 0.3)]
# --- Egypt
def pyramid():
    side = lambda p: np.maximum((np.abs(p[:, 0]) * 1.25 + p[:, 1] - 56) * 0.62, np.maximum((np.abs(p[:, 2]) * 1.25 + p[:, 1] - 56) * 0.62, -4 - p[:, 1]))
    turned = turn(y=28, about=(0, 0, 0)); c = lambda p: np.where((p[:, 1] % 6 < 1.0) | ((p[:, 0] + p[:, 2] + np.floor(p[:, 1] / 6) * 5 + 200) % 12 < 1.0), 2, 0)
    return [Part(side, 'd8a868', 0.05, tag=c, turns=(turned,))]
def camel():
    c = 'c89058'; f = [Part(blend(4, ball((0, 34, 0), (17, 9, 8)), ball((-3, 43, 0), (8, 8, 6))), c, 0.05), Part(blend(3, rod((14, 34, 0), (25, 34, 0), 5, 4), rod((25, 34, 0), (28, 50, 0), 3.8, 3.2)), c, 0.05), Part(blend(2, ball((30, 53, 0), (5.5, 4, 3.6)), rod((32, 52, 0), (38, 50, 0), 2.8, 2.2)), c, 0.05), Part(ball((32, 54.6, -3.2), 1.1), '100808', tag=1)]
    f += [Part(rod((x, 30, z), (x + 1, -2, z), 3, 1.7), c, 0.03) for x, z in ((-12, -4), (-8, 4), (10, -4), (14, 4))] + [Part(blend(2, ball((-3, 45, 0), (9, 6, 8)), box((-3, 38, 0), (8, 8, 8.6), 2)), 'd04030', tag=lambda p: np.where(p[:, 1] % 6 < 1.6, 6, 7)), Part(rod((-17, 36, 0), (-20, 22, 0), 1.2), c)]
    return f
def sphinx():
    c = 'd0a060'; f = [Part(blend(5, box((6, 10, 0), (28, 9, 11), 4), ball((26, 14, 0), (11, 12, 12))), c, 0.03), Part(box((-26, 4, -7), (15, 5, 4), 2), c, 0.03), Part(box((-26, 4, 7), (15, 5, 4), 2), c, 0.03), Part(blend(3, box((-16, 24, 0), (7, 12, 7), 3), ball((-17, 38, 0), (8, 9, 8))), c, 0.03, tag=lambda p: np.where((p[:, 2] < -4) & (((np.abs(np.abs(p[:, 0] + 18) - 3.4) < 1.5) & (np.abs(p[:, 1] - 39) < 1.1)) | ((np.abs(p[:, 0] + 18) < 2.6) & (np.abs(p[:, 1] - 33) < 0.8))), 1, 0))]
    cloth = lambda p: np.maximum(np.hypot((p[:, 0] + 14) / 1.0, p[:, 2] + 1) - np.interp(p[:, 1], [18, 38, 48, 51], [15, 12, 9, 2]), np.maximum(np.maximum(16 - p[:, 1], p[:, 1] - 50), -(p[:, 2] + 3.5))) * 0.7
    return f + [Part(cloth, 'e0b050', tag=lambda p: np.where(p[:, 1] % 4.4 < 1.7, 5, 6))]
def obelisk():
    needle = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2])) - np.interp(p[:, 1], [-4, 84, 93], [8, 5.4, 0]), -4 - p[:, 1]) * 0.8
    marks = lambda p: np.where((p[:, 2] < -3) & (np.abs(p[:, 0]) < 3) & (p[:, 1] < 80) & (p[:, 1] > 12) & (np.sin(np.floor(p[:, 1] / 2.6) * 7.3 + np.floor((p[:, 0] + 9) / 2) * 4.1) > 0.15), 2, np.where(p[:, 1] > 84, 6, 0))
    return [Part(needle, 'dcb070', 0.1, tag=marks), Part(box((0, 0, 0), (12, 5, 12), 1), 'b88850', 0.05)]
def ruin():
    f = [Part(rod((x, -4, 0), (x, h, 0), 7, 6.4), 'd8ac6c', 0.05, tag=lambda p: np.where(np.abs(np.sin(np.arctan2(p[:, 0] % 26 - 13, p[:, 2]) * 5)) < 0.28, 2, 0)) for x, h in ((-26, 52), (0, 52), (26, 24))]
    return f + [Part(box((x, 54, 0), (9.6, 4, 9), 1), 'e0b878', 0.05, tag=lambda p: np.where(np.abs(p[:, 1] - 54) < 1.2, 7, 0)) for x in (-26, 0)] + [Part(box((-13, 63, 0), (26, 5, 9), 0.8), 'd8ac6c', 0.05, tag=lambda p: np.where((p[:, 0] % 7 < 3.4) & (np.abs(p[:, 1] - 63) < 2), 5, 0)), Part(rough(box((34, 2, -8), (9, 6, 6), 1), 1, 4), 'c89858', turns=(turn(z=20, about=(34, 2, 0)),))]
def pharaoh():
    """Seated, as at a temple's gate."""
    c = 'd8a864'; f = [Part(box((0, 14, 4), (17, 18, 12), 1), c, 0.03), Part(box((0, 24, -7), (13, 5, 12), 2), c, 0.03)] + [Part(box((s * 8, 9, -17), (4.6, 14, 4), 1.4), c, 0.03) for s in (-1, 1)] + [Part(blend(4, box((0, 40, 1), (12, 14, 7), 3), ball((0, 60, 0), (7.6, 9, 7.6))), c, 0.03, tag=lambda p: np.where((p[:, 2] < -4) & (np.abs(np.abs(p[:, 0]) - 3) < 1.4) & (np.abs(p[:, 1] - 61) < 1.1), 1, 0))]
    cloth = lambda p: np.maximum(np.hypot(p[:, 0], p[:, 2] - 1.5) - np.interp(p[:, 1], [42, 60, 69, 72], [16, 12, 8.4, 3]), np.maximum(np.maximum(42 - p[:, 1], p[:, 1] - 72), -(p[:, 2] + 3))) * 0.7
    return f + [Part(cloth, 'e0b050', tag=lambda p: np.where(p[:, 1] % 4.4 < 1.8, 5, 6)), Part(rod((0, 52, -7), (0, 46, -7), 2, 1.4), 'e0b050', tag=6)]
def bedouin():
    """A striped tent."""
    tent = lambda p: np.maximum((np.abs(p[:, 0]) * 0.85 + p[:, 1] - 38 - 3 * np.cos(p[:, 0] * 0.14)) * 0.7, np.maximum(np.abs(p[:, 2]) - 14, -4 - p[:, 1]))
    return [Part(tent, 'e0d0b0', tag=lambda p: np.where((p[:, 2] < -12) & (np.abs(p[:, 0]) < 9 - p[:, 1] * 0.28) & (p[:, 1] < 30), 1, np.where((p[:, 0] + 100) % 13 < 5.4, 7, 4))), Part(rod((0, 34, 0), (0, 48, 0), 1.2), '704828'), Part(ball((0, 49, 0), 2), 'ffd040', tag=6)]
# --- Norway
def rorbu():
    """A fisherman's cabin on poles."""
    boards = lambda p: np.where((p[:, 2] < -11) & (np.abs(np.abs(p[:, 0]) - 12) < 5) & (np.abs(p[:, 1] - 24) < 5), np.where((np.abs(np.abs(p[:, 0]) - 12) < 0.8) | (np.abs(p[:, 1] - 24) < 0.8), 4, 6), np.where((p[:, 2] < -11) & (np.abs(p[:, 0]) < 4) & (p[:, 1] < 29), 4, np.where((p[:, 0] + 60) % 4 < 0.8, 1, 7)))
    roof = lambda p: np.maximum((np.abs(p[:, 0]) * 0.72 + p[:, 1] - 58) * 0.81, np.maximum(np.abs(p[:, 2]) - 15, 33 - p[:, 1])); inner = lambda p: roof(p + np.array([0, 4, 0]))
    return [Part(lambda p: np.maximum(box((0, 32, 0), (23, 22, 12), 0.4)(p), (np.abs(p[:, 0]) * 0.72 + p[:, 1] - 55) * 0.81), 'c04038', tag=boards), Part(lambda p: np.maximum(roof(p), -inner(p)), 'dce8f0', 0.1), Part(box((0, 10, -3), (29, 1.8, 17), 0.4), '807870', tag=3)] + [Part(rod((x, -4, -12), (x, 9, -12), 1.7), '605850', tag=2) for x in (-24, -8, 8, 24)]
def troll():
    skin = '788878'; f = [Part(blend(5, ball((0, 15, 0), (15, 17, 12)), ball((0, 40, -2), (13, 12, 11))), skin, 0.05, tag=lambda p: np.where(p[:, 1] < 20 + 2 * np.sin(p[:, 0]), 7, 0)), Part(blend(2, ball((0, 37, -12), (4.4, 4, 5)), ball((0, 40, -8), 3)), '90a088', 0.1)]
    for s in (-1, 1): f += [Part(ball((s * 5.4, 43, -10.6), (2.8, 2.6, 2)), 'ffe080', glow=0.6, tag=lambda p, s=s: np.where(np.hypot(p[:, 0] - s * 5.4, p[:, 1] - 43) < 1.1, 1, 6)), Part(ball((s * 15, 41, 0), (4, 7, 2.4)), skin), Part(blend(3, rod((s * 13, 27, 0), (s * 20, 10, -4), 4.4, 4)), skin, 0.05), Part(ball((s * 7, 0, -4), (7, 4, 9)), skin)]
    return f + [Part(rough(ball((0, 52, 1), (13, 9, 11)), 2.6, 2.4), '203028', tag=lambda p: np.where(noise(p, 2) > 0.2, 5, 1)), Part(rod((22, -2, -6), (26, 46, -4), 1.8, 2.8), '705848', tag=2)]
def fishrack():
    f = [Part(rod((s * 34, -4, z), (s * 27, 46, 0), 1.6), '706860', tag=3) for s in (-1, 1) for z in (-9, 9)] + [Part(rod((-31, y, 0), (31, y, 0), 1.4), '706860', tag=3) for y in (44, 27)]
    for y in (40, 23):
        for x in range(-22, 25, 9): f += [Part(ball((x, y - 5, 0), (2.7, 6.4, 1.8)), 'd0dce0', 0.3, tag=4), Part(rod((x, y - 11, 0), (x, y - 14, 0), 0.6, 2.8), 'a0b0b8', tag=3)]
    return f
def moose_sign():
    M = ["......##....", ".#.#..##.#..", ".####.####..", "..######....", "..########..", "...#######..", "...#...#.#..", "...#...#.#.."]; bits = np.array([[c == '#' for c in r] for r in M])
    def face(p):
        x, y = p[:, 0], p[:, 1] - 34; i, j = np.floor((x + 12) / 2).astype(int), np.floor((16 - y) / 2).astype(int); ok = (i >= 0) & (i < 12) & (j >= 0) & (j < 8); m = ok & bits[np.clip(j, 0, 7), np.clip(i, 0, 11)]
        return np.where(np.abs(x) * 1.75 + y > 33, 7, np.where(y < -5, 7, np.where(m, 1, 6)))
    board = lambda p: np.maximum((np.abs(p[:, 0]) * 1.75 + p[:, 1] - 73) * 0.5, np.maximum(np.abs(p[:, 2]) - 1.4, 25 - p[:, 1]))
    return [Part(board, 'ffd040', tag=face), Part(rod((0, -3, 1), (0, 26, 1), 1.7), '8898a0', 0.3)]
def longship():
    keel = lambda p: 6 + 0.0125 * p[:, 0] ** 2; hull = lambda p: np.maximum(np.hypot((p[:, 1] - keel(p) - 8) / 1.0, p[:, 2]) - 9 * np.clip(1.15 - (p[:, 0] / 46) ** 2, 0.15, 1), p[:, 1] - keel(p) - 7) * 0.7
    f = [Part(lambda p: np.maximum(hull(p), np.abs(p[:, 0]) - 43), '8a6248', 0.05, tag=lambda p: np.where((p[:, 1] - keel(p)) % 4 < 0.9, 1, 2)), Part(rod((0, 6, 0), (0, 74, 0), 1.5), '806850', tag=3), Part(rod((-22, 70, -2), (22, 70, -2), 1.4), '806850', tag=3)]
    f += [Part(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 20, np.abs(p[:, 1] - 48) - 21), np.abs(p[:, 2] + 3 + 3 * np.cos(p[:, 1] * 0.07 - 3.3)) - 0.9) * 0.7, 'e8e0d8', tag=lambda p: np.where((p[:, 0] + 105) % 10 < 5, 7, 4))]
    for s in (-1, 1): f.append(Part(blend(2, rod((s * 40, 26, 0), (s * 47, 44, 0), 2.6, 1.8), ball((s * 44, 47, 0), (5, 3, 2.4))), '806040', tag=2))
    return f + [Part(ball((x, 14 + 0.0125 * x * x, -9.4 * (1.05 - (x / 46) ** 2)), (4, 4, 1.6)), 'ffffff', tag=k) for x, k in ((-26, 7), (-13, 6), (0, 7), (13, 6), (26, 7))]
def runestone():
    marks = lambda p: np.where((p[:, 2] < -3) & (np.abs(np.hypot(p[:, 0] / 1.0, (p[:, 1] - 30) / 1.7) - 12) < 1.4), 7, np.where((p[:, 2] < -3) & (np.hypot(p[:, 0], (p[:, 1] - 30) / 1.7) < 9) & (np.sin(p[:, 1] * 0.9) > 0.55) & (np.sin(p[:, 0] * 1.4 + np.floor(p[:, 1] / 7) * 2) > -0.2), 7, 0))
    return [Part(rough(lambda p: np.maximum(np.hypot(p[:, 0], (p[:, 1] - 22) * 0.5) - 19, np.abs(p[:, 2]) - 6), 1.4, 6), '8894a0', 0.05, tag=marks)]
# --- the jungle
def plant():
    f = []
    for a, h, l in ((-80, 20, 30), (-52, 38, 26), (-24, 52, 18), (4, 58, 10), (28, 50, 20), (56, 36, 27), (82, 18, 30)):
        d = np.sin(np.radians(a)); b = np.array([0, -2, 0.0]); m = np.array([d * l * 0.6, h * 0.8, -4]); e = np.array([d * l * 1.25, h * 0.86, -8])
        f.append(Part(blend(3, rod(b, m, 1.6, 4.6), rod(m, e, 4.6, 0.8)), '58b040', 0.1, tag=lambda p, d=d: np.where(np.sin(p[:, 0] * 1.1 - p[:, 1] * 0.7 + d * 3) + noise(p, 6, 2) > 0.2, 6, 5)))
    return f + [Part(ball((0, 30, -6), (4, 7, 4)), 'f06030', tag=7), Part(ball((9, 22, -9), (3, 5, 3)), 'f06030', tag=7)]
def kapok():
    """A tall tree with buttresses, hung with creepers."""
    f = [Part(blend(5, rod((0, -4, 0), (1, 78, 0), 8, 5), *[rod((np.cos(a) * 17, -5, np.sin(a) * 12 - 4), (0, 22, 0), 3, 3) for a in (0.3, 1.6, 2.9, 4.4)]), '8a8878', 0.05)]
    for x, y, r in ((-20, 82, 15), (3, 91, 18), (24, 82, 14)): f.append(Part(rough(ball((x, y, 0), (r, r * 0.62, r)), 1.8, 2.8, x), '3c9038', 0.05, tag=lambda p: np.where(noise(p, 3.2, 1) > 0.1, 6, 5)))
    return f + [Part(rod((x, 80, -8), (x + 1, y, -8), 0.9), '3c8030', tag=5) for x, y in ((-24, 44), (-14, 30), (14, 38), (27, 50))]
def stone_head():
    c = '8c9a80'; f = [Part(rough(blend(4, box((0, 26, 0), (20, 28, 14), 7), ball((0, 48, 0), (20, 13, 14))), 0.8, 5), c, 0.03, tag=lambda p: np.where((p[:, 2] < -8) & (np.hypot((np.abs(p[:, 0]) - 8.6) / 1.5, p[:, 1] - 37) < 3.2), 1, np.where((p[:, 2] < -8) & (np.abs(p[:, 0]) < 10) & (np.abs(p[:, 1] - 13) < 2.6), np.where(p[:, 0] % 5 < 1, 3, 1), np.where((p[:, 1] > 47) & (p[:, 1] < 52), 7, np.where(noise(p, 7, 3) > 0.42, 5, 0)))))]
    return f + [Part(box((0, 26, -14), (4, 9, 5), 2), c, 0.03), Part(rough(ball((-15, 58, 0), (9, 5, 9)), 1, 3), '409038', tag=5), Part(rough(ball((17, 0, -12), (10, 6, 6)), 1, 3), '409038', tag=5)]
def toucan():
    f = [Part(rod((-26, 20, 2), (24, 27, 2), 3, 2.2), '706048', tag=2), Part(rod((-26, -4, 2), (-26, 34, 2), 3.4, 2.6), '706048', tag=2), Part(blend(3, ball((0, 40, 0), (9, 14, 8)), ball((3, 55, 0), (8, 8, 7))), '182020', 0.2, tag=lambda p: np.where((p[:, 0] > 2) & (p[:, 1] > 42) & (p[:, 1] < 56) & (p[:, 2] < -2), 4, 1)), Part(rod((-4, 28, 0), (-9, 8, 0), 3.4, 2.4), '182020', tag=1)]
    return f + [Part(blend(1.5, rod((9, 56, 0), (22, 56, 0), 5, 4), rod((22, 56, 0), (29, 51, 0), 4, 1.6)), 'ffa030', 0.3, tag=lambda p: np.where(p[:, 0] > 24, 1, np.where(p[:, 1] < 54, 7, 6))), Part(ball((5, 58, -6.4), 1.9), 'ffffff', tag=lambda p: np.where(np.hypot(p[:, 0] - 5, p[:, 1] - 58) < 1, 1, 4)), Part(rough(ball((-24, 36, 0), (11, 7, 8)), 1.4, 2.6), '409038', tag=lambda p: np.where(noise(p, 3) > 0.1, 6, 5))]
def totem():
    f = [Part(rod((0, -4, 0), (0, 74, 0), 11), '907858', 0.05, tag=lambda p: np.where((p[:, 1] % 25 < 1.8), 1, 0))]
    for k, y in enumerate((12, 37, 62)):
        for s in (-1, 1): f.append(Part(ball((s * 4.6, y + 4, -10), (3, 3.4, 2)), 'ffffff', tag=lambda p, s=s, y=y: np.where(np.hypot(p[:, 0] - s * 4.6, p[:, 1] - y - 4) < 1.4, 1, 4)))
        f += [Part(box((0, y - 5, -10.6), (6.6, 2.2, 2), 0.6), 'e05030', tag=lambda p: np.where(p[:, 0] % 4 < 1, 1, 7)), Part(ball((0, y, -12), (2, 2.8, 2.4)), 'e0b050', tag=6)]
    return f + [Part(blend(2, rod((-10, 62, 2), (-29, 72, 2), 4, 2.4), rod((10, 62, 2), (29, 72, 2), 4, 2.4)), '5ab040', tag=lambda p: np.where(p[:, 0] % 6 < 2, 7, 6)), Part(ball((0, 80, 0), (9, 5, 8)), 'e05030', tag=7)]
def jaguar():
    c = 'e0a040'; spots = lambda p: np.where(noise(p, 2.2, 5) > 0.35, 1, 6); f = [Part(rough(blend(5, ball((-4, 3, 2), (32, 13, 12)), ball((14, 5, 0), (18, 12, 11))), 1.6, 6, 2), '808878', 0.05, tag=lambda p: np.where(noise(p, 6, 2) > 0.3, 5, 0))]
    f += [Part(blend(4, ball((-8, 25, 0), (15, 8, 7)), ball((8, 26, 0), (11, 8, 7))), c, tag=spots), Part(blend(2, ball((20, 33, -2), (7.4, 7, 6.6)), ball((22, 30, -7), (3.4, 3, 3))), c, tag=lambda p: np.where((p[:, 2] < -6) & (np.abs(np.abs(p[:, 0] - 21) - 3.2) < 1.2) & (np.abs(p[:, 1] - 35) < 1.2), 1, np.where(p[:, 1] < 30.4, 4, spots(p))))]
    return f + [Part(ball((x, 40, -1), 2.2), c, tag=1) for x in (15.5, 24.5)] + [Part(rod((x, 24, z), (x + 3, 14, z), 3.2, 2.4), c, tag=spots) for x, z in ((-16, -4), (12, -5))] + [Part(blend(2, rod((-20, 26, 0), (-31, 20, 0), 2.4, 2), rod((-31, 20, 0), (-35, 32, 0), 2, 1.8)), c, tag=spots)]
# --- London
def bus():
    """Two decks, red."""
    def side(p):
        x, y = p[:, 0], p[:, 1]; f = p[:, 2] < -11; w = f & (((y > 21) & (y < 31)) | ((y > 40) & (y < 50))) & (np.abs(x) < 38); c = np.where(w, np.where((x + 80) % 11 < 1.6, 7, 6), 7); c = np.where(f & (y > 33) & (y < 37.4), 4, c); return np.where(f & (y > 33.6) & (y < 36.8) & ((x + 60) % 3 < 1.3) & (np.abs(x) < 20), 1, c)
    f = [Part(box((0, 31, 0), (41, 24.6, 12), 3), 'e02828', 0.2, tag=side), Part(box((0, 8, 0), (40, 3, 12), 0.6), '202028', tag=1)]
    for x in (-24, 25): f += [Part((lambda x: lambda p: np.maximum(np.hypot(p[:, 0] - x, p[:, 1] - 6) - 7.4, np.abs(p[:, 2] + 11) - 2.4))(x), '181820', tag=lambda p, x=x: np.where(np.hypot(p[:, 0] - x, p[:, 1] - 6) < 3, 3, 1))]
    return f
def guard():
    """Red coat, tall hat, and he does not smile."""
    f = [Part(rod((s * 3.4, -3, 0), (s * 3.4, 24, 0), 3.4), '181828', tag=1) for s in (-1, 1)] + [Part(blend(3, rod((0, 26, 0), (0, 44, 0), 8, 7.6), rod((-11, 42, 0), (11, 42, 0), 3.6)), 'd82828', 0.1, tag=lambda p: np.where((p[:, 2] < -4) & (np.abs(p[:, 0]) < 1.1) & (p[:, 1] % 4 < 2), 6, np.where((np.abs(p[:, 1] - 28) < 1.6), 4, 7)))]
    f += [Part(rod((s * 11, 41, 0), (s * 11, 24, -2), 3.2, 2.8), 'd82828', tag=lambda p: np.where(p[:, 1] < 25, 4, 7)) for s in (-1, 1)] + [Part(ball((0, 54, 0), (5.4, 6, 5.4)), 'f0c8a8', tag=lambda p: np.where((p[:, 2] < -3) & (np.abs(np.abs(p[:, 0]) - 2) < 0.8) & (np.abs(p[:, 1] - 54.6) < 0.8), 1, 4)), Part(blend(3, ball((0, 65, 0), (8.6, 9, 8.6)), ball((0, 74, 0), (7.4, 8, 7.4))), '181820', 0.1, tag=1)]
    return f + [Part(rod((14, 20, -4), (14, 62, -4), 1.2), '806040', tag=3)]
def street_lamp():
    f = [Part(rod((0, -3, 0), (0, 58, 0), 2.6, 1.6), '303848', 0.3, tag=2), Part(rod((0, -3, 0), (0, 8, 0), 5, 3.4), '303848', 0.3, tag=2), Part(rod((-8, 52, 0), (8, 52, 0), 1.2), '303848', tag=2)]
    glass = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2])) - np.interp(p[:, 1], [58, 72], [4.4, 7.6]), np.maximum(58 - p[:, 1], p[:, 1] - 72))
    return f + [Part(glass, 'ffe080', glow=1, tag=lambda p: np.where((np.abs(np.abs(p[:, 0]) - np.interp(p[:, 1], [58, 72], [4, 7])) < 0.9) | (np.abs(p[:, 0]) < 0.6), 1, 6)), Part(lambda p: np.maximum((np.hypot(p[:, 0], p[:, 2]) * 0.8 + p[:, 1] - 80) * 0.75, 72 - p[:, 1]), '303848', tag=2), Part(ball((0, 81, 0), 1.8), '303848', tag=2)]
def terrace():
    """Tall houses side by side."""
    def front(p):
        x, y = p[:, 0], p[:, 1]; f = p[:, 2] < -11; u = (x + 63) % 21 - 10.5; k = np.floor((x + 63) / 21); c = np.where(k == 1, 4, np.where((y % 4 < 0.7), 1, 2)); w = f & (np.abs(u) < 5) & (np.isin(np.floor(y / 17), (1, 2, 3))) & (y % 17 > 4) & (y % 17 < 14); c = np.where(w, np.where((np.abs(u) < 0.6) | (np.abs(y % 17 - 9) < 0.6), 4 if False else 3, np.where((np.floor(y / 17) + k) % 3 == 0, 6, 1)), c)
        return np.where(f & (np.abs(u - 4) < 3.4) & (y < 13), 5, np.where(f & (np.abs(u + 5) < 3.6) & (y < 13) & (y > 4), 6, np.where(np.abs(np.abs(u) - 10.2) < 0.7, 1, c)))
    f = [Part(box((0, 34, 0), (31.4, 38, 12), 0.3), '8a6a60', tag=front), Part(box((0, 72, 0), (32.4, 1.6, 13), 0.4), 'd8d8d8', tag=4)]
    return f + [Part(box((x, 79, 4), (4, 7, 4), 0.4), '8a6a60', tag=2) for x in (-21, 0, 21)] + [Part(rod((x + d, 85, 4), (x + d, 89, 4), 1.2), 'd06040', tag=7) for x in (-21, 0, 21) for d in (-2, 2)]
def black_cab():
    f = [Part(blend(3, box((0, 14, 0), (32, 7, 11), 4), box((3, 24, 0), (17, 9, 10), 5)), '20202c', 0.6, 20, tag=lambda p: np.where((p[:, 2] < -7) & (p[:, 1] > 20.6) & (p[:, 1] < 29) & (np.abs(p[:, 0] - 3) < 14.4) & (np.abs(p[:, 0] - 2) > 1), 3, np.where((p[:, 1] > 12.6) & (p[:, 1] < 13.8), 2, 1))), Part(box((0, 34.6, 0), (6, 2.4, 4), 1), 'ffd040', glow=1, tag=6), Part(ball((-31, 14, -7), 2.6), 'ffffe0', glow=1, tag=6)]
    for x in (-20, 21): f.append(Part((lambda x: lambda p: np.maximum(np.hypot(p[:, 0] - x, p[:, 1] - 6) - 6.8, np.abs(p[:, 2] + 9) - 2.4))(x), '181820', tag=lambda p, x=x: np.where(np.hypot(p[:, 0] - x, p[:, 1] - 6) < 3.2, 4, np.where(np.hypot(p[:, 0] - x, p[:, 1] - 6) < 6, 1, 2))))
    return f
# --- autumn
def maple(seed=0):
    f = [Part(blend(3, rod((0, -4, 0), (0, 30, 0), 5, 3.4), rod((0, 26, 0), (-16, 48, 0), 3, 1.6), rod((0, 26, 0), (17, 50, 0), 3, 1.6)), '5a4038', 0.05)]
    for x, y, z, r in ((-17, 52, 0, 15), (3, 66, 2, 18), (19, 54, 0, 14), (0, 50, -9, 13)): f.append(Part(rough(ball((x, y, z), (r, r * 0.9, r)), 2.0, 2.8, x + seed), 'f08030', 0.05, tag=lambda p: np.where(noise(p, 3.0, 2 + seed) > 0.3, 6, np.where(noise(p, 2.6, 6) > 0.42, 2, 7))))
    return f
def barn():
    def front(p):
        x, y = p[:, 0], p[:, 1]; f = p[:, 2] < -15; c = np.where((x + 70) % 5 < 0.8, 2, 7); door = f & (np.abs(x) < 11) & (y < 25); edge = door & ((np.abs(np.abs(x) - 10) < 1.2) | (np.abs(y - 24) < 1.2) | (np.abs(x) < 0.7) | (np.abs(np.abs(x) - y * 0.42) < 1.0)); c = np.where(edge, 4, c)
        loft = f & (np.abs(x) < 5) & (np.abs(y - 41) < 5); return np.where(loft, np.where((np.abs(x) > 3.8) | (np.abs(y - 41) > 3.8), 4, 1), c)
    top = lambda p: np.interp(np.abs(p[:, 0]), [0, 18, 32], [62, 50, 27])
    walls = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 29, np.abs(p[:, 2]) - 16), np.maximum((p[:, 1] - top(p) + 3) * 0.6, -4 - p[:, 1])); roof = lambda p: np.maximum(np.maximum(np.abs(p[:, 1] - top(p) + 0.5) * 0.6 - 1.5, np.abs(p[:, 0]) - 32), np.abs(p[:, 2]) - 19)
    return [Part(walls, 'c03830', 0.03, tag=front), Part(roof, 'e0dcd0', 0.05, tag=lambda p: np.where(p[:, 2] < -17, 4, 2))]
def haystack():
    roll = lambda p: np.maximum(np.hypot(p[:, 0], p[:, 1] - 14) - 17, np.abs(p[:, 2]) - 13)
    return [Part(rough(roll, 0.7, 2), 'e8c060', 0.02, tag=lambda p: np.where(p[:, 2] < -12, np.where(np.hypot(p[:, 0], p[:, 1] - 14) * 1.1 % 5 < 1.6, 3, 6), np.where(np.sin(p[:, 1] * 2 + p[:, 2]) > 0.6, 3, 6))), Part(rough(lambda p: np.maximum(np.hypot(p[:, 0] - 27, p[:, 1] - 7) - 10, np.abs(p[:, 2] - 4) - 10), 0.7, 2), 'e8c060', tag=lambda p: np.where(noise(p, 2) > 0.2, 3, 6))]
def mailbox():
    f = [Part(rod((0, -3, 0), (0, 26, 0), 2.6), '806048', tag=2), Part(lambda p: np.maximum(np.where(p[:, 1] > 32, np.hypot(p[:, 0], p[:, 1] - 32), np.maximum(np.abs(p[:, 0]), 26 - p[:, 1] + 6)) - 8, np.abs(p[:, 2]) - 14) * 0.8, 'd0d0d8', 0.3, tag=lambda p: np.where((p[:, 2] < -13) & (np.abs(p[:, 0]) < 1.6) & (np.abs(p[:, 1] - 33) < 1.6), 1, 0)), Part(box((10, 38, -4), (1, 8, 1), 0.3), 'e03020', tag=7), Part(box((10, 44, -7), (1, 3, 4), 0.3), 'e03020', tag=7)]
    return f + [Part(rough(ball((x, 1, -5), (6, 6, 5)), 1.2, 2), 'f08030', tag=lambda p: np.where(noise(p, 2) > 0, 6, 7)) for x in (-7, 6)]
def wood_fence():
    f = [Part(rod((x, -4, 0), (x, 24, 0), 2.6), 'a08868') for x in (-32, 0, 32)] + [Part(box((0, y, -1), (38, 1.8, 1.2), 0.5), 'b89c78', turns=(turn(z=t, about=(0, y, 0)),)) for y, t in ((8, 1.5), (17, -1.5))]
    return f + [Part(rough(ball((-18, -1, -5), (12, 5, 5)), 1.2, 2.4), 'f08030', tag=lambda p: np.where(noise(p, 2.4) > 0.1, 6, 7))]
def geyser():
    f = [Part(rough(lambda p: np.maximum(cone((0, -5, 0), (0, 14, 0), 20, 8)(p), p[:, 1] - 12), 1.2, 4), '806060', 0.05)]
    for x, y, r in ((0, 16, 5), (1, 26, 6), (-2, 37, 7.5), (3, 48, 9), (-5, 58, 9), (7, 62, 9), (0, 72, 10), (-10, 70, 6), (12, 74, 6)): f.append(Part(rough(ball((x, y, 0), (r, r, r)), 1.4, 2.4, y), 'e8e0e0', 0.05, glow=0.3, tag=lambda p: np.where(noise(p, 3) > 0.25, 3, 4)))
    return f
def dragon():
    """Asleep on a rock, one eye open."""
    c = '905048'; f = [Part(rough(blend(5, ball((0, 2, 2), (34, 11, 13)), ball((-14, 4, 0), (17, 11, 11))), 1.8, 6, 1), '504448', 0.03), Part(blend(5, ball((-6, 22, 0), (17, 9, 9)), ball((10, 20, 0), (12, 8, 8)), rod((18, 20, 0), (30, 30, -4), 6, 4)), c, 0.1, tag=lambda p: np.where((p[:, 1] + p[:, 0] * 0.3) % 5 < 1.2, 2, 5)), Part(blend(2, ball((32, 33, -6), (7, 5, 5)), rod((35, 32, -8), (41, 29, -10), 3.6, 2.6)), c, 0.1, tag=lambda p: np.where(np.hypot(p[:, 0] - 32, p[:, 1] - 35) < 1.7, 6, 5))]
    for z, s in ((2, 1), (8, 0.8)): f.append(Part(lambda p, z=z, s=s: np.maximum(np.abs(p[:, 2] - z) - 1, np.maximum(np.abs(p[:, 0] + 6) * 1.6 + (p[:, 1] - 26) - 38 * s, 24 - p[:, 1] + 3 * np.abs(np.sin(p[:, 0] * 0.35)))) * 0.5, 'c05040', tag=lambda p: np.where((p[:, 0] + 60) % 9 < 1.4, 1, 7)))
    return f + [Part(rod((29, 37, -5), (24, 44, -4), 1.6, 0.5), 'e0d0c0', tag=4), Part(rod((33, 38, -8), (29, 45, -8), 1.6, 0.5), 'e0d0c0', tag=4), Part(blend(2, rod((-20, 18, 0), (-34, 12, -6), 4, 2.4), rod((-34, 12, -6), (-42, 18, -6), 2.4, 0.8)), c, tag=5)]
#        name: (stage, figure, width, height, scale)
SCENERY = {
    'cactus': ('desert', cactus, 48, 72, 0.98), 'mesa': ('desert', spire, 64, 92, 0.98), 'sandstone': ('desert', lambda: boulder(5, 'b88860', 'dcb890'), 64, 40, 0.98), 'skull': ('desert', skull, 32, 26, 0.95),
    'drift': ('desert', drift, 80, 24, 0.98),
    'pine': ('snow', pine, 64, 96, 0.98), 'icerock': ('snow', lambda: boulder(8, '7890b0', 'f4faff'), 64, 40, 0.98), 'cabin': ('snow', cabin, 64, 62, 0.98), 'snowman': ('snow', snowman, 32, 48, 0.94),
    'block': ('city', block, 64, 112, 0.98), 'lamp': ('city', lamp, 48, 84, 0.98), 'neon': ('city', neon, 48, 60, 0.98),
    'deadtree': ('volcano', dead_tree, 64, 78, 0.98), 'obsidian': ('volcano', lambda: spire(True), 64, 92, 0.98), 'lavarock': ('volcano', lava, 64, 40, 0.98), 'vent': ('volcano', vent, 48, 50, 0.98),
    'casino': ('city', lambda: casino(0), 64, 112, 0.98), 'casino2': ('city', lambda: casino(1), 64, 112, 0.98), 'slots': ('city', lambda: slots(0), 48, 74, 0.98), 'slots2': ('city', lambda: slots(1), 48, 74, 0.98), 'dice': ('city', dice, 64, 48, 0.98),
    'windmill': ('meadow', lambda: windmill(0), 80, 96, 0.98), 'windmill2': ('meadow', lambda: windmill(1), 80, 96, 0.98), 'sheep': ('meadow', sheep, 80, 32, 0.98), 'ufo': ('desert', lambda: ufo(0), 80, 50, 0.98), 'ufo2': ('desert', lambda: ufo(1), 80, 50, 0.98),
    'penguins': ('snow', penguins, 64, 48, 0.98), 'igloo': ('snow', igloo, 64, 42, 0.98), 'pumpkin': ('twilight', pumpkin, 64, 36, 0.98), 'haunted': ('twilight', lambda: haunted(0), 80, 114, 0.98), 'haunted2': ('twilight', lambda: haunted(1), 80, 114, 0.98),
    'ghost': ('twilight', ghost, 48, 60, 0.98), 'tombs': ('twilight', tombs, 64, 42, 0.98), 'baretree': ('twilight', dead_tree, 64, 78, 0.98), 'icecream': ('beach', icecream, 64, 104, 0.98),
    'cottage': ('wales', cottage, 80, 62, 0.98), 'wall': ('wales', wall, 80, 30, 0.98), 'headgear': ('wales', lambda: headgear(0), 72, 112, 0.98), 'headgear2': ('wales', lambda: headgear(1), 72, 112, 0.98), 'araf': ('wales', araf, 48, 60, 0.98),
    'flag': ('wales', flag, 48, 90, 0.98), 'fir': ('wales', lambda: pine(False), 64, 96, 0.98), 'cone': ('wales', traffic_cone, 32, 32, 0.98), 'roadblock': ('wales', roadblock, 64, 48, 0.98),
    'sakura': ('japan', sakura, 80, 80, 0.98), 'stonelantern': ('japan', stone_lantern, 40, 56, 0.98), 'bamboo': ('japan', bamboo, 72, 102, 0.98), 'teahouse': ('japan', teahouse, 80, 64, 0.98), 'koi': ('japan', lambda: koi(0), 64, 98, 0.98), 'koi2': ('japan', lambda: koi(1), 64, 98, 0.98),
    'luckycat': ('japan', lucky_cat, 48, 58, 0.98), 'paperlamps': ('japan', paper_lamps, 64, 60, 0.98),
    'spruce': ('alpine', spruce, 64, 96, 0.98), 'chalet': ('alpine', chalet, 84, 68, 0.98), 'alphorn': ('alpine', alphorn, 84, 62, 0.98), 'ibex': ('alpine', ibex, 80, 74, 0.98), 'cross': ('alpine', summit_cross, 48, 86, 0.98), 'bendsign': ('alpine', bend_sign, 40, 66, 0.98),
    'pyramid': ('egypt', pyramid, 128, 64, 0.98), 'camel': ('egypt', camel, 84, 64, 0.98), 'sphinx': ('egypt', sphinx, 100, 56, 0.98), 'obelisk': ('egypt', obelisk, 32, 102, 0.98), 'ruin': ('egypt', ruin, 96, 76, 0.98), 'pharaoh': ('egypt', pharaoh, 44, 82, 0.98), 'tent': ('egypt', bedouin, 100, 56, 0.98), 'datepalm': ('egypt', palm, 80, 100, 0.98),
    'fjordpine': ('norway', pine, 64, 96, 0.98), 'rorbu': ('norway', rorbu, 72, 68, 0.98), 'troll': ('norway', troll, 60, 66, 0.98), 'fishrack': ('norway', fishrack, 80, 54, 0.98), 'moosesign': ('norway', moose_sign, 46, 72, 0.98), 'longship': ('norway', longship, 108, 84, 0.98), 'runestone': ('norway', runestone, 48, 68, 0.98),
    'plant': ('jungle', plant, 92, 64, 0.98), 'kapok': ('jungle', kapok, 88, 112, 0.98), 'stonehead': ('jungle', stone_head, 64, 70, 0.98), 'toucan': ('jungle', toucan, 72, 70, 0.98), 'totem': ('jungle', totem, 72, 92, 0.98), 'jaguar': ('jungle', jaguar, 88, 52, 0.98), 'junglepalm': ('jungle', palm, 80, 100, 0.98),
    'bus': ('london', bus, 92, 62, 0.98), 'guard': ('london', guard, 40, 88, 0.98), 'streetlamp': ('london', street_lamp, 28, 90, 0.98), 'terrace': ('london', terrace, 72, 98, 0.98), 'cab': ('london', black_cab, 76, 44, 0.98),
    'maple': ('autumn', maple, 80, 92, 0.98), 'barn': ('autumn', barn, 72, 70, 0.98), 'haystack': ('autumn', haystack, 80, 38, 0.98), 'mailbox': ('autumn', mailbox, 40, 54, 0.98), 'woodfence': ('autumn', wood_fence, 84, 32, 0.98),
    'geyser': ('volcano', geyser, 56, 92, 0.98), 'dragon': ('volcano', dragon, 100, 70, 0.98),
    'palm': ('beach', palm, 80, 100, 0.98), 'parasol': ('beach', parasol, 64, 56, 0.98), 'hut': ('beach', hut, 48, 70, 0.98), 'boards': ('beach', surfboards, 48, 64, 0.98), 'castle': ('beach', sandcastle, 64, 46, 0.98),
}

FONT = dict(zip('CHEKPOINTMVRFS! A7', '''01110100011000010000100001000101110 10001100011000111111100011000110001 11111100001000011110100001000011111 10001100101010011000101001001010001
11110100011000111110100001000010000 01110100011000110001100011000101110 01110001000010000100001000010001110 10001110011010110011100011000110001 11111001000010000100001000010000100
10001110111010110101100011000110001 10001100011000110001010100101000100 11110100011000111110101001001010001 11111100001000011110100001000010000 01111100001000001110000010000111110
00100001000010000100001000000000100 00000000000000000000000000000000000 01110100011000111111100011000110001 11111000010001000100010000100001000'''.split()))
def words(text, w=128):
    """A message: letters twice the size of the HUD's, light above and in the accent colour below, with an outline."""
    img = np.zeros((18, w), int); x0 = (w - len(text) * 12 + 2) // 2
    for i, c in enumerate(text):
        bits = np.array(list(FONT[c]), int).reshape(7, 5).repeat(2, 0).repeat(2, 1); img[2:16, x0 + 12 * i:x0 + 12 * i + 10] = bits * np.where(np.arange(14) < 7, 4, 7)[:, None]
    around = np.zeros_like(img, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1, 2): around |= np.roll(np.roll(img > 0, dy, 0), dx, 1)
    img[around & (img == 0)] = 1; return img

def shaded(rgb, solid, tag, light, pal):
    """What is painted in one of the colours gets its light and shade like the rest. A wall in the sun has just that colour; without that, words on a sign would be in two shades."""
    k = np.clip(light / SUN, 0.34, 1.35); k = np.where(k > 1, np.maximum(1, k - 0.15), np.minimum(1, k + 0.14)); painted = pal[tag] * np.minimum(k, 1)[..., None]; painted += (1 - painted) * np.clip(k - 1, 0, 1)[..., None]
    cool = np.clip(1 - light, 0, 1)[..., None] * np.array([-0.02, -0.005, 0.03]); return np.where((tag > 0)[..., None], painted, np.clip(rgb + cool * (rgb.max(-1) > 0.12)[..., None], 0, 1)), np.where(solid, np.where(tag > 0, tones.PAINT + tag, tones.FREE), 0)
SUN = 0.80

def draw(name):
    stage, make, w, h, scale = SCENERY[name]
    figure = make(); side, by, close = SIDES.get(name) or SIDES.get(name[:-1]) or (0, 0, ROUND); whole = name not in CUT
    if not whole: side, close = 0, None
    if side: figure = [p.turned(turn(y=side * by)) for p in figure]
    if whole: w += 24; h += 26
    while True:                                 # a larger canvas, until it is all there
        rgb, solid, tag, light = render(figure, w, h, w // 2, h - (3 + 12 * whole), scale=scale, pitch=6, fine=FINE, close=close, lights=True, rise=RISE * whole)
        if not whole or not (solid[0].any() or solid[:, [0, -1]].any()): break          # (what is in front may be cut off at the bottom: it is in the ground)
        w += 24; h += 14
        if w > 330: raise ValueError(name + ' has no end: %s' % [solid[0].any(), solid[:, 0].any(), solid[:, -1].any()])
    pal = np.array([colour(c) for c in PALETTES[stage]]); rgb, kind = shaded(rgb, solid, tag, light, pal); img = tones.indexed(rgb, kind, pal, mixed=False)
    used = np.flatnonzero(img.any(0)), np.flatnonzero(img.any(1)); top = used[1][0] * whole; img, rgb, kind = img[top:], rgb[top:], kind[top:]; used[1][:] -= top
    img = img[:used[1][-1] + 1]; tones.save(os.path.join(HERE, 'assets/stages/tones/%s.png' % name), rgb[:len(img)], kind[:len(img)])
    sheet(os.path.join(HERE, 'assets/stages/%s.png' % name), [img], PALETTES[stage] + ['000'] * 8); return name, img.shape

if __name__ == '__main__':
    sheet(os.path.join(HERE, 'assets/words.png'), [words(t) for t in ('CHECKPOINT', 'TIME OVER', 'FINISH!')], FIRST + ['000'] * 8)
    with Pool() as pool: print(pool.map(draw, sys.argv[1:] or list(SCENERY), 1))
