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

PALETTES = {
    'meadow':  ['000', '111', '444', '777', 'aaa', '153', '4a3', 'd53'],
    'desert':  ['000', '211', '643', 'a75', 'dcb', '254', '5a5', 'd52'],
    'snow':    ['000', '113', '457', '8ac', 'eff', '143', '375', 'd43'],
    'city':    ['000', '112', '335', '669', 'bbd', '148', 'fd5', 'e35'],
    'volcano': ['000', '100', '422', '855', 'ba9', '911', 'fb3', 'e42'],
}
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
def flag():
    """The chequered flag at each side of a checkpoint."""
    cloth = lambda p: np.where((np.floor((p[:, 0] + 8) / 5) + np.floor((p[:, 1] - 50) / 5)) % 2 == 0, 1, 4)
    wavy = lambda p: box((5, 60, 0), (12.5, 10, 1.0), 0.4)(p - np.stack([0 * p[:, 0], 1.6 * np.sin(p[:, 0] * 0.24), 2.0 * np.sin(p[:, 0] * 0.24)], -1)) * 0.8
    return [Part(rod((-9, -3, 0), (-9, 72, 0), 1.7, 1.5), 'd04830', 0.3), Part(ball((-9, 73, 0), 2.6), 'd04830', 0.4), Part(wavy, '808080', tag=cloth)]

#        name: (stage, figure, width, height, scale)
SCENERY = {
    'cactus': ('desert', cactus, 48, 72, 0.98), 'mesa': ('desert', spire, 64, 92, 0.98), 'sandstone': ('desert', lambda: boulder(5, 'b88860', 'dcb890'), 64, 40, 0.98), 'skull': ('desert', skull, 32, 26, 0.95),
    'pine': ('snow', pine, 64, 96, 0.98), 'icerock': ('snow', lambda: boulder(8, '7890b0', 'f4faff'), 64, 40, 0.98), 'cabin': ('snow', cabin, 64, 62, 0.98), 'snowman': ('snow', snowman, 32, 48, 0.94),
    'block': ('city', block, 64, 112, 0.98), 'lamp': ('city', lamp, 48, 84, 0.98), 'neon': ('city', neon, 48, 60, 0.98),
    'deadtree': ('volcano', dead_tree, 64, 78, 0.98), 'obsidian': ('volcano', lambda: spire(True), 64, 92, 0.98), 'lavarock': ('volcano', lava, 64, 40, 0.98), 'vent': ('volcano', vent, 48, 50, 0.98),
    'flag': ('meadow', flag, 32, 78, 0.98),
}

FONT = dict(zip('CHEKPOINTMVRFS! ', '''01110100011000010000100001000101110 10001100011000111111100011000110001 11111100001000011110100001000011111 10001100101010011000101001001010001
11110100011000111110100001000010000 01110100011000110001100011000101110 01110001000010000100001000010001110 10001110011010110011100011000110001 11111001000010000100001000010000100
10001110111010110101100011000110001 10001100011000110001010100101000100 11110100011000111110101001001010001 11111100001000011110100001000010000 01111100001000001110000010000111110
00100001000010000100001000000000100 00000000000000000000000000000000000'''.split()))
def words(text, w=128):
    """A message: letters twice the size of the HUD's, light above and in the accent colour below, with an outline."""
    img = np.zeros((18, w), int); x0 = (w - len(text) * 12 + 2) // 2
    for i, c in enumerate(text):
        bits = np.array(list(FONT[c]), int).reshape(7, 5).repeat(2, 0).repeat(2, 1); img[2:16, x0 + 12 * i:x0 + 12 * i + 10] = bits * np.where(np.arange(14) < 7, 4, 7)[:, None]
    around = np.zeros_like(img, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1, 2): around |= np.roll(np.roll(img > 0, dy, 0), dx, 1)
    img[around & (img == 0)] = 1; return img

def draw(name):
    stage, make, w, h, scale = SCENERY[name]
    figure = make(); rgb, solid, tag = render(figure, w, h, w // 2, h - 3, scale=scale, pitch=6, fine=FINE)
    pal = np.array([colour(c) for c in PALETTES[stage]]); d = ((rgb[:, :, None] - pal) ** 2 * [1, 1.25, 0.8]).sum(-1); d[..., 0] = 9
    if stage in ('city', 'volcano'): d[..., 5:] += 0.5                       # bright: only for what is tagged
    r, g, b = np.moveaxis(rgb, -1, 0); d[..., 5:7] += np.where((g > r * 1.12) & (g > b * 1.12), 0, 0.5)[..., None]; d[..., 7] += np.where(r > g * 1.6, 0, 0.5)
    img = np.where(solid, np.where(tag > 0, tag, d.argmin(-1)), 0)
    s = np.pad(img > 0, 1); inside = s[2:, 1:-1] & s[:-2, 1:-1] & s[1:-1, 2:] & s[1:-1, :-2]        # an outline
    img[(img > 0) & ~inside & ~((tag == 6) | (tag == 7))] = 1
    used = np.flatnonzero(img.any(0)), np.flatnonzero(img.any(1))
    if used[0][0] == 0 or used[0][-1] == w - 1 or used[1][0] == 0: print(name, 'touches the edge', used[0][[0, -1]], used[1][0])
    img = img[:used[1][-1] + 1]
    sheet(os.path.join(HERE, 'assets/flag.png' if name == 'flag' else 'assets/stages/%s.png' % name), [img], PALETTES[stage] + ['000'] * 8); return name, img.shape

if __name__ == '__main__':
    sheet(os.path.join(HERE, 'assets/words.png'), [words(t) for t in ('CHECKPOINT', 'TIME OVER', 'FINISH!')], PALETTES['meadow'] + ['000'] * 8)
    with Pool() as pool: print(pool.map(draw, sys.argv[1:] or list(SCENERY), 1))
