#!/usr/bin/env python3
"""make_player.py: draw the racer's motorcycle and rider. An original design, rendered from simple 3D shapes by engine/tools/render.py.

assets/player.png, for the hardware sprites: nine steps of lean from left to right, then the frames of a crash (CRASH, below).
assets/wreck.png, for the blitter, in the colours of the scenery: the motorcycle on its own, as it spins on its side and then
as it goes end over end, eight frames of each; assets/puff.png: a cloud of dust in four frames, and a shadow; and assets/rival.png: another bike and rider, leaning
left, upright and leaning right."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *

W, H, STEPS = 48, 68, 4                         # frames 48 wide; four steps of lean each way
SUIT, TRIM, FAIRING, STEEL, DARK, RUBBER = '2458b8', 'eceef2', 'd6301e', 'b4b8c2', '2c2f38', '2b2b2f'

def tread(p):
    """Grooves across the tyre in two shades that change places, by palette, to make it turn."""
    a = np.arctan2(p[:, 2], p[:, 1] - 14.5); c = np.tile(colour(RUBBER), (len(p), 1)); groove = (np.floor(a * 9 / np.pi) % 2 == 0) & (np.abs(p[:, 0]) < 3.6)
    c[groove] = colour('5a5a60'); return c

def grooves(p):
    a = np.arctan2(p[:, 2], p[:, 1] - 14.5)
    return np.where(np.abs(p[:, 0]) < 2.2, np.where(np.floor(a * 9 / np.pi) % 2 == 0, 13, 14), 0)

def leathers(p):
    c = np.tile(colour(SUIT), (len(p), 1)); x = np.abs(p[:, 0])
    c[(x < 1.5) & (p[:, 1] > 45)] = colour(TRIM); c[(x > 5.0) & (p[:, 1] > 57.5)] = colour(TRIM); c[(p[:, 1] > 48.5) & (p[:, 1] < 50.3)] = colour('16306a'); return c

def bike(lean, rider=True, foot=False):
    """lean: -1 to 1. foot: standing still, with the right foot on the ground."""
    a = abs(lean); side = np.sign(lean) or 1.0; f = []
    add = lambda shape, paint, shine=0.15, tight=14, glow=0.0, turns=(), tag=0: f.append(Part(shape, paint, shine, tight, glow, turns, tag))
    skin = lambda shape, paint=SUIT, seed=0.0: add(creased(shape, 0.28, 0.7, seed), paint, 0.22, 12)
    # the machine
    add(wheel((0, 14.5, 0), 10.2, 4.3, 1.02), tread, 0.12, 8, tag=grooves); add(rod((-1.2, 14.5, 0), (1.2, 14.5, 0), 6.0), STEEL, 0.5); add(wheel((0, 14, 44), 9.8, 3.6), RUBBER)
    for s in (-1, 1):
        add(rod((s * 6.0, 14.5, 0), (s * 5.6, 20, 20), 1.7), STEEL, 0.6, 22); add(rod((s * 5.4, 14.5, 0), (s * 6.8, 14.5, 0), 2.3), DARK, 0.4)
        add(rod((s * 8.6, 17, 24), (s * 9.4, 24.5, -5), 2.0, 2.9), STEEL, 0.8, 26); add(rod((s * 9.4, 24.7, -5.8), (s * 9.45, 24.9, -6.8), 2.95), DARK, 0.4); add(ball((s * 9.5, 25.0, -8.2), (1.7, 1.7, 0.9)), '101014')
        add(blend(2, box((s * 8.4, 30, 27), (3.2, 10, 11), 2.6), box((s * 7, 20, 26), (3, 6, 9), 2.4)), FAIRING, 0.5, 24)
        add(rod((s * 8, 53, 40), (s * 15.6, 57.6, 36), 0.65), DARK); add(ball((s * 17, 58.4, 35.4), (3.3, 2.2, 1.3)), DARK, 0.3); add(ball((s * 17, 58.4, 34.6), (2.7, 1.7, 0.9)), 'a8c4dc', 0.9, 20)
        add(rod((s * 5, 40.6, -8.0), (s * 6.2, 40.4, -8.4), 0.95), 'f0a020', 0.3)
    add(box((0, 27.5, -4), (3.4, 5.5, 1.2), 0.8), DARK, 0.2)                                                              # mudguard
    add(box((0, 30.6, -6.4), (3.7, 2.1, 0.6), 0.3), TRIM, 0.2)                                                           # number plate
    add(blend(3, rod((0, 40, 16), (0, 42.2, -2), 6.4, 4.4), rod((0, 42.2, -2), (0, 43.4, -8.4), 4.2, 2.6)), lambda p: np.where((np.abs(p[:, 0]) < 1.5)[:, None], colour(TRIM), colour(FAIRING)), 0.6, 26)
    add(box((0, 38.6, -8.6), (4.3, 1.5, 1.4), 0.7), 'ff2010', 0, glow=1.0, tag=15)                                                # brake light
    add(blend(4, ball((0, 45, 40), (12.4, 12, 9)), ball((0, 54, 40), (8, 6, 6))), FAIRING, 0.6, 26); add(ball((0, 44, 22), (8, 6.5, 11)), FAIRING, 0.5, 24); add(ball((0, 57.6, 40), (6.6, 5.4, 4)), '7fa4c0', 0.9, 20)
    if not rider: return f
    # the rider hangs off towards the inside of the bend, that knee out, looking through the turn
    out = side * 6.2 * a; seat = np.array([out, 46.0 - 2.6 * a, 4]); chest = seat + [side * 1.6 * a, 11.5 - 1.2 * a, 14]
    trunk = turn(z=9 * lean, y=5 * lean, about=seat)
    local = lambda p: leathers(p - np.array([out, -2.6 * a, 0]))
    f.append(Part(creased(blend(4, ball(seat, (7.6, 6.0, 6.4)), rod(seat + [0, 3.5, 4], chest, 6.4, 7.9), rod(chest + [-6.2, 2.0, 1.4], chest + [6.2, 2.0, 1.4], 4.2), ball(chest + [0, 3.6, -1.6], (3.6, 3.4, 5))), 0.28, 0.7), local, 0.25, 12, 0, (trunk,)))
    head = np.array(trunk.forward(chest + [0, 10.6, 5.0])); look = turn(y=14 * lean, z=-5 * lean, about=head)
    def shell(p):
        q = p - head; c = np.tile(colour(TRIM), (len(p), 1)); c[np.abs(q[:, 0]) < 1.3] = colour(FAIRING); c[(np.abs(np.abs(q[:, 0]) - 2.6) < 0.6) & (q[:, 1] > -2)] = colour(SUIT); c[q[:, 1] < -3.4] = colour(DARK); return c
    add(blend(1.5, ball(head, (5.1, 5.7, 6.2)), ball(head + [0, -3.0, 0.5], (4.5, 3.2, 5.0)), ball(head + [0, 1.2, -4.0], (3.0, 2.6, 2.6))), shell, 0.6, 28, 0, (look,))
    for s in (-1, 1):
        inner = s == side and a > 0
        shoulder = np.array(trunk.forward(chest + [s * 7.2, 2.2, 1.6])); hand = np.array([s * 11.5, 48.5, 36.0])
        elbow = (shoulder + hand) / 2 + [s * (4.6 - 1.5 * a * inner), -4.6 - 2.0 * a * inner, -2]
        skin(blend(2, ball(shoulder, 3.9), rod(shoulder, elbow, 3.6, 2.9)), seed=1.0 + s); skin(rod(elbow, hand, 2.9, 2.2), seed=3.0 + s); add(ball(hand, (2.6, 2.4, 2.8)), DARK, 0.2)
        hip = np.array(trunk.forward(seat + [s * 4.0, -0.6, 0.6])); peg = np.array([s * 9.0, 22.5, 9.0])
        knee = np.array([s * (12.6 + 8.5 * a), 37 - 7.5 * a, 19.0 - 3 * a]) if inner else np.array([s * (12.0 - 2.4 * a), 38.6 + 1.6 * a, 20.5])
        if foot and s == 1: knee, peg = np.array([14.0, 28, 13]), np.array([17.0, 6.0, 6.0])
        skin(blend(3, ball(hip + [0, 0, -1], (4.8, 4.8, 4.8)), rod(hip, knee, 4.8, 3.6)), seed=5.0 + s); add(ball(knee + [s * 1.4, -0.6, -0.4], (2.6, 3.0, 2.8)), TRIM, 0.3)
        skin(blend(1.5, rod(knee, peg, 3.4, 2.4), ball(knee * 0.65 + peg * 0.35 + [0, 0, -1.6], (2.9, 3.6, 2.8))), seed=7.0 + s)
        add(blend(1, rod(knee * 0.42 + peg * 0.58, peg, 3.1, 2.6), rod(peg, peg + [0, -2.6, -3.0], 2.6, 2.3), rod(peg + [0, -2.0, -1], peg + [0, -1.2, 5], 2.3, 1.9)), TRIM, 0.4, 20); add(rod(peg + [0, -4.4, -4.0], peg + [0, -3.2, 5], 1.1), DARK)
    # it all leans over the line where the tyre meets the road, and turns a little into the bend
    return [part.turned(turn(z=31 * lean, y=13 * lean)) for part in f]


def ragdoll(arms, legs, stoop=0, nod=0):
    """The rider on his own, standing at first, with his hips at 0,46,0. arms, legs: left then right, each (forward, outward, bend): degrees
    that the upper part swings, and that the elbow or knee is bent. stoop: how far the back is bent forward."""
    f = []; hips = np.array([0, 46.0, 0]); back = turn(x=stoop, about=hips); chest = hips + [0, 13.5, 0]
    skin = lambda shape, seed, turns=(): f.append(Part(creased(shape, 0.28, 0.7, seed), SUIT, 0.22, 12, 0, turns))
    add = lambda shape, paint, shine, turns=(): f.append(Part(shape, paint, shine, 18, 0, turns))
    f.append(Part(creased(blend(4, ball(hips, (7.0, 6.0, 5.2)), rod(hips + [0, 4, 0], chest, 6.0, 7.2), rod(chest + [-6, 3, 0], chest + [6, 3, 0], 4.2)), 0.28, 0.7), leathers, 0.25, 12, 0, (back,)))
    head = np.array(back.forward(chest + [0, 14.0, 1.5])); look = turn(x=stoop + nod, about=head)
    def shell(p):
        q = p - head; c = np.tile(colour(TRIM), (len(p), 1)); c[np.abs(q[:, 0]) < 1.3] = colour(FAIRING); c[(np.abs(np.abs(q[:, 0]) - 2.6) < 0.6) & (q[:, 1] > -2)] = colour(SUIT)
        c[(q[:, 2] > 2.6) & (np.abs(q[:, 1] + 0.3) < 2.3)] = colour('18202c'); c[q[:, 1] < -3.6] = colour(DARK); return c
    add(blend(1.5, ball(head, (5.1, 5.7, 5.9)), ball(head + [0, -3.0, 0.5], (4.4, 3.2, 4.8))), shell, 0.6, (look,))
    def along(s, forward, out):
        a, b = np.radians([forward, out]); return np.array([s * np.sin(b), -np.cos(b) * np.cos(a), np.cos(b) * np.sin(a)])
    for s, (fore, out, bent) in zip((-1, 1), arms):
        shoulder = np.array(back.forward(chest + [s * 7.4, 3.0, 0])); elbow = shoulder + 11 * along(s, fore, out); hand = elbow + 11 * along(s, fore + bent, out * 0.7)
        skin(blend(2, ball(shoulder, 3.9), rod(shoulder, elbow, 3.6, 2.9)), 1.0 + s); skin(rod(elbow, hand, 2.9, 2.2), 3.0 + s); add(ball(hand, (2.6, 2.6, 2.8)), DARK, 0.2)
    for s, (fore, out, bent) in zip((-1, 1), legs):
        hip = hips + [s * 3.8, -1.5, 0]; knee = hip + 18 * along(s, fore, out); ankle = knee + 18 * along(s, fore - bent, out * 0.5)
        toe = turn(x=0, about=ankle).forward(ankle + 5 * np.array([0, np.sin(np.radians(fore - bent)) * 0.9 - 0.25, np.cos(np.radians(fore - bent))]))
        skin(blend(3, ball(hip, 4.9), rod(hip, knee, 4.8, 3.6)), 5.0 + s); add(ball(knee + [0, 0, 1.6], (2.8, 3.0, 2.4)), TRIM, 0.3)
        skin(rod(knee, knee * 0.5 + ankle * 0.5, 3.4, 3.0), 7.0 + s); add(blend(1, rod(knee * 0.5 + ankle * 0.5, ankle, 3.1, 2.5), rod(ankle, toe, 2.5, 2.0)), TRIM, 0.4)
    return f

def posed(turns, *a, **k): return [q.turned(*turns) for q in ragdoll(*a, **k)]
MIDDLE = (0, 50, 0)
def tumble(k):
    """Head over heels: k is 0 to 8 for once round."""
    w = np.sin(k * np.pi / 4); v = np.cos(k * np.pi / 4)
    return posed((turn(y=18, z=14, about=MIDDLE), turn(x=45 * k + 20, about=MIDDLE)), [(70 + 50 * w, 50, 30), (60 - 50 * v, 45, 40)], [(75 + 25 * v, 14, 75 + 20 * w), (55 - 25 * w, 16, 60 + 30 * v)], stoop=22)
# what comes after the nine steps of lean. crash.s has the same names in the same order
CRASH = {
    'KNOCK': lambda: [q.turned(turn(x=4, about=(0, 0, 44))) for q in bike(0)],                      # the back wheel comes off the ground
    'KNOCKED': lambda: [q.turned(turn(x=7.5, about=(0, 0, 44))) for q in bike(0)],
    'FOOT': lambda: bike(0.10, foot=True),
    'SLIDE': lambda: posed((turn(y=24, about=MIDDLE), turn(x=-66, about=MIDDLE)), [(130, 40, 20), (60, 50, 50)], [(48, 14, 42), (24, 16, 20)], stoop=16),   # on his back, feet first
    'SLIDE2': lambda: posed((turn(y=30, about=MIDDLE), turn(x=-66, about=MIDDLE)), [(80, 50, 50), (140, 35, 10)], [(26, 16, 16), (56, 14, 54)], stoop=22),
    'LIE': lambda: posed((turn(y=38, about=MIDDLE), turn(x=86, about=MIDDLE)), [(150, 30, 30), (40, 40, 50)], [(8, 10, 12), (30, 24, 66)], nod=-10),
    'KNEEL': lambda: posed((turn(y=12, about=MIDDLE),), [(38, 10, 18), (30, 14, 50)], [(4, 8, 88), (84, 10, 88)], stoop=42, nod=10),
    'STAND': lambda: posed((turn(y=10, about=MIDDLE),), [(8, 14, 16), (128, 30, 100)], [(6, 7, 6), (0, 8, 4)], stoop=8, nod=12),   # a hand to his head
    **{'TUMBLE%d' % k: (lambda k=k: tumble(k)) for k in range(8)},
}
MACHINE = (0, 26, 20)
WRECK = [lambda k=k: [q.turned(turn(y=45 * k + 20, about=MACHINE), turn(z=82, about=MACHINE)) for q in bike(0, rider=False)] for k in range(8)] + \
        [lambda k=k: [q.turned(turn(y=38, z=18, about=MACHINE), turn(x=45 * k, about=MACHINE)) for q in bike(0, rider=False)] for k in range(8)]
SCENERY = ['000', '111', '444', '777', 'aaa', '153', '4a3', 'd53']       # the palette of assets/tree.png and the others

FINE = int(os.environ.get('FINE', 4))
def draw(job):
    kind, k = job
    if kind == 'rival':                         # the same machine and leathers in other colours
        global SUIT, FAIRING; ours = SUIT, FAIRING; SUIT, FAIRING = 'e8603a', '4fae38'
        try: return render(bike(k * 0.6), 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE)
        finally: SUIT, FAIRING = ours
    if kind == 'lean': return render(bike(k / STEPS), 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE)
    figure = CRASH[k]() if kind == 'crash' else WRECK[k]()
    if k in ('KNOCK', 'KNOCKED', 'FOOT'): return render(figure, 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE)
    return render(figure, 128, 128, 64, 100, scale=0.82, pitch=14 if kind == 'crash' else 18, fine=FINE)

def puffs():
    """Dust, thinning out as it grows; and last a shadow, all in 32 x 24."""
    rng = np.random.default_rng(3); y, x = np.mgrid[0:24, 0:32] + 0.5; out = []; hole = rng.random((24, 32))
    blobs = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(0.6, 1)) for _ in range(9)]
    for k in range(4):
        img = np.zeros((24, 32), int); wide, high, size = 5 + 3 * k, 5 + 3.5 * k, 4.2 + 0.5 * k
        for u, v, w in blobs:
            d = np.hypot(x - 16 - u * wide, y - 21 + v * high) / (size * w); img[d < 1] = 3
            img[np.hypot(x - 15 - u * wide, y - 20 + v * high + 2) / (size * w) < 0.7] = 4
        img[hole < (0, 0.12, 0.38, 0.68)[k]] = 0; out.append(img)
    out.append(np.where(((x - 16) / 14) ** 2 + ((y - 20.5) / 3) ** 2 < 1, 1, 0)); return out

if __name__ == '__main__':
    jobs = [('lean', k) for k in range(-STEPS, STEPS + 1)] + [('crash', k) for k in CRASH] + [('wreck', k) for k in range(16)] + [('rival', k) for k in (-1, 0, 1)]
    with Pool() as pool: drawn = pool.map(draw, jobs, 1)
    pictures, anchors, wreck, rivals, wrong = [], [], [], [], 0
    for (kind, k), (rgb, solid, tag) in zip(jobs, drawn):
        across, down = np.flatnonzero(solid.any(0)), np.flatnonzero(solid.any(1)); wide, high = across[-1] - across[0] + 1, down[-1] - down[0] + 1
        if kind == 'rival': rivals.append((rgb[:, 16:112], solid[:, 16:112])); assert across[0] >= 16 and across[-1] < 112; continue
        if kind == 'wreck':
            wreck.append((rgb[down[0]:down[-1] + 1], solid[down[0]:down[-1] + 1])); print(kind, k, wide, high)
            if wide > 64: wrong += 1; print('  too wide')
            continue
        if wide > W or high > H: wrong += 1; print(kind, k, 'does not fit: %d x %d' % (wide, high))
        if len(solid) > H: end = max(down[-1] + 1, H); rgb, solid, tag = (v[end - H:end] for v in (rgb, solid, tag))       # its lowest point is on the ground
        elif down[0] == 0: wrong += 1; print(kind, k, 'touches the top')
        left = int(round((across[0] + across[-1] + 1) / 2 - W / 2)); pictures.append((rgb[:, left:left + W], solid[:, left:left + W], tag[:, left:left + W]))
        anchors.append(64 - left if kind == 'lean' or k in ('KNOCK', 'KNOCKED', 'FOOT') else 24)
    assert not wrong or 'FINE' in os.environ
    # 13 and 14 are the two shades of the tread, 15 the brake light
    frames, palette = quantise(pictures, 15, ('223', '445', '911'))
    sheet(os.path.join(HERE, 'assets/player.png'), frames, palette); on = 'f42'
    json.dump({'anchor': anchors, 'palettes': {'roll': {'13': '445', '14': '223'}, 'brake': {'15': on}, 'brake_roll': {'13': '445', '14': '223', '15': on}}}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
    # the machine in the scenery's colours, but for the greens
    use = [1, 2, 3, 4, 7]; pal = np.array([colour(SCENERY[c]) for c in use]); cells = []
    for rgb, solid in wreck:
        red = rgb.max(-1) - rgb.min(-1) > 0.22; d = ((rgb[:, :, None] - pal) ** 2 * [1, 1.25, 0.8]).sum(-1); d[..., 4] += np.where(red, -0.12, 0.3)
        img = np.zeros((64, 64), int); picture = np.where(solid, np.array(use)[d.argmin(-1)], 0); x = np.flatnonzero(solid.any(0)); left = min(max(0, (x[0] + x[-1] + 1) // 2 - 32), 64)
        img[64 - len(picture):] = picture[:, left:left + 64]; cells.append(img)
    pal = np.array([colour(c) for c in SCENERY]); cells_r = []
    for rgb, solid in rivals:
        r, g, b = np.moveaxis(rgb, -1, 0); green = (g > r * 1.25) & (g > b * 1.25); red = (r > g * 1.35) & (r > 0.4); d = ((rgb[:, :, None] - pal) ** 2 * [1, 1.25, 0.8]).sum(-1)
        d[..., 0] = 9; d[..., 5:7] += np.where(green, -0.15, 0.5)[..., None]; d[..., 7] += np.where(red, -0.2, 0.4)
        cells_r.append(np.where(solid, d.argmin(-1), 0))
    sheet(os.path.join(HERE, 'assets/rival.png'), cells_r, SCENERY + ['000'] * 8)
    sheet(os.path.join(HERE, 'assets/wreck.png'), cells, SCENERY + ['000'] * 8); sheet(os.path.join(HERE, 'assets/puff.png'), puffs(), SCENERY + ['000'] * 8)
