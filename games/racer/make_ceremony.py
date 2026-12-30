#!/usr/bin/env python3
"""make_ceremony.py: draw what is only seen at the start and at the finish, into assets/stages/ and assets/winner.png. Original designs.
Run by hand when a design changes, like make_scenery.py, whose colours these use.

  gantry_*, lights    over the road at the start, the checkpoints and the finish
  chevron_*           the signs before a bend
  crowd, crowd2       people behind a barrier, with their arms down and up
  podium, official, trophy, parked, burst*       the ceremony, and fireworks
  winner.png          the rider without his helmet, for the hardware sprites, in a palette of his own"""
import os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools')); sys.path.insert(0, HERE)
from render import *
import make_player as mp
import make_scenery as sc, make_places, tones
from make_scenery import FIRST, PALETTES, FONT
OUT, TONES = (os.path.join(HERE, 'assets/stages', v) for v in ('%s.png', 'tones/%s.png'))
W, H, SMALL = 48, mp.H, 0.62                    # the winner stands further away than the bike

def save(name, cells, stage='finale'): sheet(OUT % name, cells, PALETTES[stage] + ['000'] * 8)
def save_shared(name, cell): sheet(os.path.join(HERE, 'assets/%s.png' % name), [cell], FIRST + ['000'] * 8)          # in memory all the time, for every stage's colours
def letters(img, text, size, x, y, c):
    for ch in text:
        bits = np.array(list(FONT[ch]), int).reshape(7, 5).repeat(size, 0).repeat(size, 1); part = img[y:y + 7 * size, x:x + 5 * size]; part[bits > 0] = c; x += 6 * size

def board(text, back, ink, wide=96):
    img = np.full((26, wide), back); img[[0, -1]] = 1; img[:, [0, -1]] = 1; img[1:3, 1:-1] = 4; img[-3:-1, 1:-1] = 4
    letters(img, text, 2, wide // 2 - 6 * len(text) + 1, 6, ink); return img
def tile():
    y, x = np.mgrid[0:20, 0:48]; img = np.where((x // 6 + (y - 1) // 6) % 2, 4, 1); img[[0, -1]] = 1; return img
def post():
    """Half a mast of steel lattice: two of them stand one on the other."""
    y, x = np.mgrid[0:77, 0:13]; img = np.zeros((77, 13), int); k = y % 14
    img[(np.abs(x - 6 - (k - 6.5) * 0.7) < 1.1) | (np.abs(x - 6 + (k - 6.5) * 0.7) < 1.1)] = 2
    img[:, 1:3] = 4; img[:, 10:12] = 3; img[:, [0, 12]] = 1; img[:, 3] = 1; return img
def leaning(img, least=0.7, narrow=0.86):
    """A flat sign as if turned to the road: the edge near it is farther away, so it is lower. It stands on the same ground."""
    h, w = img.shape; W = round(w * narrow); out = np.zeros((h, W), img.dtype)
    for x in range(W):
        t = x / (W - 1); k = 1 - (1 - least) * t; high, lift = round(h * k), round(h * 0.04 * t); out[h - lift - high:h - lift, x] = img[(np.arange(high) / k).astype(int).clip(0, h - 1), round(t * (w - 1))]
    return out
def chevron():
    """A sign that points to the right, on two legs."""
    img = np.zeros((38, 32), int); y, x = np.mgrid[0:38, 0:32]; img[24:, 5:8] = 3; img[24:, 24:27] = 3; img[24:, 7] = 1; img[24:, 26] = 1
    img[0:27] = 1; img[1:26, 1:31] = 4; at = x + np.abs(y - 13) * 0.95; arrow = (at > 13) & (at < 24.5); img[2:25][arrow[2:25] & (x[2:25] > 1) & (x[2:25] < 30)] = 7; return leaning(img)
def lights(k):
    """Three lamps, k of them red; 4: all green."""
    img = np.zeros((22, 64), int); y, x = np.mgrid[0:22, 0:64]; img[1:21] = 1; img[0, 1:63] = 3; img[21, 1:63] = 2; img[1:21, [0, 63]] = 2
    for i in range(3):
        d = np.hypot(x - 11.5 - 20 * i, y - 10.5); lit = 6 if k == 4 else 7 if i < k else 1
        img[d < 8.6] = 2; img[d < 7.4] = lit; img[np.hypot(x - 9.0 - 20 * i, y - 8.0) < (2.3 if lit > 1 else 1.1)] = 4 if lit > 1 else 3
    return img
PEOPLE = 15
def crowd(up):
    """Two rows of people, no two alike, behind a barrier with coloured panels. up: most of them with their arms in the air."""
    rng = np.random.default_rng(64); f = []
    for i in range(PEOPLE):
        back = i >= 7; n = 8 if back else 7; k = i - 7 if back else i; x = (k + 0.5) * 78 / n - 39 + rng.uniform(-1.2, 1.2); z = 12.0 if back else 0.0; tall = rng.uniform(-2.5, 2) + (5 if back else 0); shirt = (6, 7, 5, 4, 7, 6, 3, 7, 4, 5, 6, 7, 3, 5, 6)[i]; hair = (1, 6, 1, 2, 1, 6, 1, 6, 1, 1, 2, 6, 1, 1, 2)[i]; wave = rng.random()
        lifted = wave > 0.3 if up else wave > 0.86; hop = 2.0 if up and lifted else 0.0; y = 27 + tall + hop; cloth = {5: '30a050', 6: 'ffd838', 7: 'e83848', 3: '78a8d8', 4: 'f4f4f8'}[shirt]; tag = shirt if shirt > 4 else 0
        f.append(Part(blend(2, rod((x, 6, z), (x, y - 3, z), 4.4, 4.6), rod((x - 3.4, y - 1, z), (x + 3.4, y - 1, z), 2.4)), cloth, 0.05, tag=tag)); f.append(Part(ball((x, y + 7.2, z - 1), (4.0, 4.6, 4.0)), 'ffe8d8', 0.05, glow=0.5, tag=4))
        f.append(Part(blend(1, ball((x, y + 11.0, z + 1.4), (3.9, 2.2, 3.4)), ball((x, y + 8.4, z + 2.8), (4.1, 4.0, 2.6))), '403020', 0.1, tag=hair))
        for q in (-1, 1): f.append(Part(ball((x + q * 1.4, y + 7.4, z - 4.8), 0.65), '101018', tag=1))
        for q in (-1, 1):
            a = (x + q * 4.6, y - 1.2, z - 0.5); one = lifted and (q == 1 or wave < 0.8); b = (x + q * 6.0, y + 6.5, z - 1.5) if one else (x + q * 6.0, y - 8, z - 0.5); c = (x + q * (4.8 + 2 * wave), y + 14, z - 2) if one else (x + q * 3.5, y - 10, z - 5.5)
            f.append(Part(rod(a, b, 1.9, 1.6), cloth, 0.05, tag=tag)); f.append(Part(rod(b, c, 1.6, 1.4), cloth, 0.05, tag=tag)); f.append(Part(ball(c, 1.9), 'ffe8d8', 0.05, glow=0.5, tag=4))
    def panel(p):
        k = np.floor((p[:, 0] + 41) / 20.5).astype(int) % 2; u = np.abs((p[:, 0] + 41) % 20.5 - 10.25); d = u + np.abs(p[:, 1] - 8.5) * 1.6
        return np.where(u > 9.4, 1, np.where((p[:, 1] > 14.6) | (p[:, 1] < 1.6), 4, np.where(d < 5, np.where(k == 0, 6, 5), np.where(k == 0, 7, 4))))
    f.append(Part(box((0, 8, -8), (41, 8.2, 1.2), 0.5), 'ffffff', 0.1, tag=panel)); return f
def shade_sign(img, light, stage):
    """Something drawn flat, with light and shade laid over it."""
    pal = np.array([colour(c) for c in PALETTES[stage]]); return sc.shaded(pal[img], img > 0, img, light, pal)
def podium():
    img = np.zeros((42, 112), int)
    for x0, x1, top, n in ((2, 38, 17, '2'), (74, 110, 23, '3'), (36, 76, 2, '1')):
        img[top:, x0:x1] = 1; img[top + 1:top + 5, x0 + 1:x1 - 1] = 4; img[top + 6:-1, x0 + 1:x1 - 1] = 3 if n != '1' else 7; img[top + 6:-1, x1 - 4:x1 - 1] = 2
        big = 2 if n == '1' else 1; letters(img, n, big, (x0 + x1) // 2 - 5 * big // 2, top + 10, 6 if n == '1' else 1)
    y, x = np.mgrid[0:42, 0:112]; light = np.full((42, 112), 0.8)          # lighter near its top, darker towards the ground and to the right, and in the shade of the middle one
    for x0, x1, top, n in ((2, 38, 17, '2'), (74, 110, 23, '3'), (36, 76, 2, '1')):
        front = np.s_[top + 6:, x0:x1]; light[front] = 0.95 - 0.52 * ((y[front] - top - 6) / (42 - top - 6)) ** 1.4 - 0.5 * np.clip((x[front] - x0) / (x1 - x0) - 0.5, 0, 1); light[top:top + 5, x0:x1] = 1.0
    light[24:, 76:82] -= 0.22; return img, light
FONT.update({'1': '00100011000010000100001000010001110', '2': '01110100010000100010001000100011111', '3': '11110000010000101110000010000111110'})

def in_colours(rgb, solid, tag, stage='finale'):
    """The numbers of the colours, some of them mixed: tones.py."""
    pal = np.array([colour(c) for c in PALETTES[stage]]); rgb = np.clip(rgb, 0, 1) ** 0.8; r, g, b = np.moveaxis(rgb, -1, 0); gold = (r > 0.45) & (b < r * 0.62) & (g > r * 0.6); hot = (r > g * 1.5) & (r > b * 1.4) & (r > 0.2)
    kind = np.where(solid, np.where(gold, tones.PAINT + 6, np.where(hot, tones.PAINT + 7, tones.FREE)), 0); img = tones.indexed(rgb, kind, pal); return np.where(solid & (tag > 0), tag, img)
def cup(at, size=1.0):
    """A gold cup with two handles, standing at a point."""
    x, y, z = at; k = size; gold = 'ffc830'; f = lambda s, c=gold: Part(s, c, 0.7, 18)
    bowl = lambda p: np.maximum(ball((x, y + 14 * k, z), (6.4 * k, 9.5 * k, 6.4 * k))(p), p[:, 1] - y - 15 * k)
    return [f(bowl), f(rod((x, y + 2 * k, z), (x, y + 6 * k, z), 1.6 * k)), f(box((x, y + 1 * k, z), (4.4 * k, 1.5 * k, 4.4 * k), 0.4), '6a4030')] + \
           [f(lambda p, s=s: np.hypot(np.hypot(p[:, 0] - x - s * 7 * k, p[:, 1] - y - 11 * k) - 3.0 * k, p[:, 2] - z) - 1.0 * k) for s in (-1, 1)]
AROUND = turn(y=180, about=(0, 0, 0))
def rider(k):
    """k: 0 waiting, 1 holding the cup, 2 and 3 with the cup over his head."""
    arms = [[(12, 14, 20), (8, 16, 26)], [(48, 10, 62), (48, 10, 62)], [(172, 6, 6), (172, 6, 6)], [(174, 8, 6), (174, 8, 6)]][k]; legs = [(2, 9, 4), (0, 9, 4)] if k < 3 else [(10, 12, 22), (2, 10, 4)]
    f = mp.ragdoll(arms, legs, nod=-6 if k > 1 else 0, bare=True); f += cup(*[None, ((0, 57, 13), 0.9), ((0, 82, 1), 1.2), ((0, 83, 1), 1.2)][k]) if k else []
    return [q.turned(AROUND) for q in f]
def official(k):
    """Someone in a red jacket, looking to the left: 0 with the cup held out, 1 and 2 clapping."""
    img = np.zeros((46, 34), int); y, x = np.mgrid[0:46, 0:34]; cx = 23
    def limb(a, b, r, c):
        a, b = np.array(a, float), np.array(b, float); ab = b - a; t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1); d = np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1])
        img[(d < r + 1) & (img == 0)] = 1; img[d < r] = c
    limb((cx - 2, 28), (cx - 2.5, 43), 2.0, 2); limb((cx + 2, 28), (cx + 2.5, 43), 2.0, 2); limb((cx - 3, 44), (cx - 5, 44), 1.2, 1); limb((cx + 2.5, 44), (cx + 1, 44), 1.2, 1)
    limb((cx, 16), (cx, 27), 4.4, 7); img[(np.abs(x - cx + 1.5) < 1.3 - (y - 15) * 0.08) & (y > 12) & (y < 24)] = 4; img[(x == cx - 1) & (y > 14) & (y < 23)] = 5
    limb((cx, 7), (cx, 8), 4.2, 4); img[(np.hypot(x - cx, y - 7.5) < 4.6) & ((y < 5) | (x > cx + 1) & (y < 9))] = 2; img[8, cx - 3] = 1; img[7, cx - 3] = 1
    if k == 0:
        limb((cx - 2, 16), (cx - 11, 17), 1.6, 7); limb((cx - 11, 17), (cx - 13, 17), 1.6, 4)
        cy = 13; bowl = (np.abs(x - 8) < 5.4 - np.maximum(0, y - cy + 4) * 0.75) & (y > cy - 8) & (y < cy + 2); stem = (np.abs(x - 8) < 1) & (y > cy) & (y < cy + 5) | (np.abs(x - 8) < 3) & (y == cy + 5); ears = (np.abs(np.hypot((x - 8), y - cy + 4) - 6.4) < 0.7) & (np.abs(x - 8) > 5)
        g = bowl | stem | ears; s = np.pad(g, 1); edge = (s[2:, 1:-1] | s[:-2, 1:-1] | s[1:-1, 2:] | s[1:-1, :-2]) & ~g; img[edge] = 1; img[g] = 6; img[bowl & (x == 6)] = 4
    else:
        up = 0 if k == 1 else 3; limb((cx - 1, 16), (cx - 7, 20 + up), 1.6, 7); limb((cx - 7, 20 + up), (cx - 9, 15), 1.5, 4)
        if k == 2: limb((cx - 6, 20), (cx - 13, 15), 1.4, 4)
    light = 1.0 - 0.13 * np.clip(x - cx + 1, 0, 4) - 0.008 * np.maximum(y - 14, 0); light[(x < cx - 4) & (y > 18)] -= 0.14          # the sun is behind the left shoulder of whoever looks at him
    rgb, kind = shade_sign(img, light, 'finale'); return np.where(img == 1, 1, tones.indexed(rgb, kind, np.array([colour(c) for c in PALETTES['finale']])))
def burst(k, colours):
    """A shell bursting: sparks that fly out, slow down, fall and go out."""
    rng = np.random.default_rng(5); n = 62; img = np.zeros((62, 62), int); t = (0.16, 0.42, 0.68, 0.86, 1.0)[k]
    a = np.arange(26) * 2 * np.pi / 26
    for ring, (r, c) in enumerate(((29, colours[0]), (19, colours[1]), (9.5, 4))):
        for i, b in enumerate(a[ring % 2::1 + ring]):
            for tail in range(3 if k < 3 else 2):
                q = r * (t - tail * 0.055 * (1.2 - t)) * (1 + 0.05 * np.sin(i * 5)); x, y = 31 + q * np.cos(b), 29 + q * np.sin(b) * 0.95 + 3.0 * t * t
                if k == 4 and rng.random() < 0.55: continue
                x, y = int(x), int(y); wide = 2 if tail == 0 and k in (1, 2) else 1
                if 0 <= x < 61 and 0 <= y < 61: img[y:y + wide, x:x + wide] = 4 if tail == 0 and k < 2 else c
    return img

def draw(job):
    kind, k = job
    if kind == 'winner': return render(rider(k), 128, H, 64, H - 1.5, scale=SMALL, pitch=8, fine=4)
    if kind == 'parked': return in_colours(*render(mp.bike(0, rider=False), 64, 60, 32, 58.8, scale=0.82, pitch=9, fine=4))

if __name__ == '__main__':
    save('gantry_start', [board('START', 7, 4)], 'meadow'); save_shared('gantry_check', board('CHECKPOINT', 7, 4, 128)); save_shared('gantry_tile', tile()); save_shared('gantry_post', post()); save_shared('chevron_right', chevron()); save_shared('chevron_left', chevron()[:, ::-1]); save('lights', [lights(k) for k in range(5)], 'meadow')
    save('gantry_finish', [board('FINISH', 7, 6)]); img, light = podium(); save('podium', [img]); tones.save(TONES % 'podium', *shade_sign(img, light, 'finale'))
    sc.SCENERY.update({'crowd': ('finale', lambda: crowd(False), 96, 60, 0.94), 'crowd2': ('finale', lambda: crowd(True), 96, 60, 0.94), 'crowdr': ('finale', lambda: crowd(False), 96, 60, 0.94), 'crowdr2': ('finale', lambda: crowd(True), 96, 60, 0.94)})
    # (tags 13 to 15 are the parts of the bike that change colour)
    save('burst', [burst(k, (6, 7)) for k in range(5)])
    jobs = [('winner', k) for k in range(4)] + [('parked', 0)]
    with Pool() as pool: drawn = pool.map(draw, jobs, 1); print(pool.map(sc.draw, ['crowd', 'crowd2', 'crowdr', 'crowdr2'], 1))
    save('official', [official(k) for k in range(3)]); save('parked', [np.select([drawn[4] == 15, drawn[4] == 13, drawn[4] == 14], [7, 2, 1], drawn[4])]); frames, palette = quantise([(r[:, 40:88], s[:, 40:88], t[:, 40:88]) for r, s, t in drawn[:4]], 15)
    for r, s, t in drawn[:4]: across = np.flatnonzero(s.any(0)); down = np.flatnonzero(s.any(1)); print('winner', across[[0, -1]] - 40, down[[0, -1]])
    sheet(os.path.join(HERE, 'assets/winner.png'), frames, palette)
