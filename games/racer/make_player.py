#!/usr/bin/env python3
"""make_player.py: draw the racer's motorcycle and rider. An original design, rendered from simple 3D shapes by engine/tools/render.py.

assets/player.png, for the hardware sprites: nine steps of lean from left to right, then the frames of a crash (CRASH, below).
assets/wreck.png, for the blitter, in the colours of the scenery: the motorcycle on its own, as it spins on its side and then
as it goes end over end, eight frames of each; assets/puff.png: a cloud of smoke or dust in four frames, and a shadow; and assets/rival.png: another bike and rider, in five
steps of lean from left to right."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *
import tones

LEAN_ANGLE = 41                                 # degrees, right over
RIVAL_LEANS = (-1, -0.45, 0, 0.45, 1)
W, H, STEPS = 48, 68, 4                         # frames 48 wide; four steps of lean each way
SUIT, TRIM, FAIRING, STEEL, DARK, RUBBER = '2458b8', 'eceef2', 'd6301e', 'b4b8c2', '2c2f38', '2b2b2f'

def tread(p):
    """A slick tyre: smooth, but worn in patches of two shades that change places, by palette, to make it turn."""
    a = np.arctan2(p[:, 2], p[:, 1] - 14.5); c = np.tile(colour(RUBBER), (len(p), 1)); c[(np.floor(a * 7 / np.pi) % 2 == 0) & (np.abs(p[:, 0]) < 3.4)] = colour('4c4c52'); return c

def grooves(p):
    a = np.arctan2(p[:, 2], p[:, 1] - 14.5)
    return np.where(np.abs(p[:, 0]) < 3.0, np.where(np.floor(a * 7 / np.pi) % 2 == 0, 13, 14), 0)

def leathers(p):
    """One-piece racing leathers: a pale panel down the back between dark seams, coloured shoulders, a belt."""
    c = np.tile(colour(SUIT), (len(p), 1)); x = np.abs(p[:, 0]); y = p[:, 1]
    c[(x < 3.0) & (y > 49.5)] = colour(TRIM); c[(x > 3.0) & (x < 4.2) & (y > 49.5)] = colour('16306a'); c[(x > 6.2) & (y > 54)] = colour(FAIRING); c[(y > 47.6) & (y < 49.5)] = colour('16306a'); return c

def bike(lean, rider=True, foot=False):
    """A Grand Prix machine. lean: -1 to 1. foot: standing still, with the right foot on the ground."""
    a = abs(lean); side = np.sign(lean) or 1.0; f = []
    add = lambda shape, paint, shine=0.15, tight=14, glow=0.0, turns=(), tag=0: f.append(Part(shape, paint, shine, tight, glow, turns, tag))
    skin = lambda shape, paint=SUIT, seed=0.0: add(creased(shape, 0.22, 0.7, seed), paint, 0.24, 14)
    # the wheels: a wide slick behind, a narrower one in front
    add(wheel((0, 14.5, 0), 9.2, 5.3, 1.22), tread, 0.16, 8, tag=grooves); add(rod((-2.2, 14.5, 0), (2.2, 14.5, 0), 5.2), 'c8a040', 0.5); add(wheel((0, 14, 44), 9.6, 3.8), RUBBER)
    add(rod((-7.6, 14.5, 0), (7.6, 14.5, 0), 1.7), DARK, 0.4)
    for s in (-1, 1):
        add(blend(2, box((s * 8.0, 15.5, 4), (1.3, 2.6, 6), 0.8), rod((s * 7.6, 17, 8), (s * 5.4, 24, 22), 2.4)), STEEL, 0.7, 22)                          # swingarm
        add(blend(3, box((s * 7.6, 31, 26), (3.4, 11, 11), 2.8), box((s * 5.6, 19, 25), (3.4, 6, 10), 2.8)), FAIRING, 0.6, 24)                           # belly and side fairing
        add(box((s * 8.6, 33, 15.4), (2.0, 5.2, 0.9), 0.7), TRIM, 0.4)
        add(box((s * 14.6, 44, 42), (4.6, 0.7, 3.4), 0.5), DARK, 0.4); add(box((s * 18.8, 42.6, 42), (0.6, 2.4, 3.4), 0.4), FAIRING, 0.4)                      # winglets
        add(rod((s * 7, 47.5, 37), (s * 13.6, 48.6, 33.5), 1.1), DARK, 0.3)                                                                              # clip-on bars
    add(rod((6.4, 20, 18), (8.6, 25, -3), 2.2, 2.9), STEEL, 0.85, 26); add(rod((8.6, 25.1, -3.8), (8.65, 25.2, -4.6), 2.7), '101014')                      # exhausts: one low,
    add(rod((3.4, 37, 4), (3.6, 41.2, -9), 1.7, 2.1), STEEL, 0.85, 26); add(rod((3.6, 41.4, -9.8), (3.62, 41.5, -10.4), 1.7), '101014')                    # one under the seat
    add(box((0, 29, 1), (2.6, 5.0, 3.0), 1.4), DARK, 0.3)                                                                                                 # shock absorber
    # a short, sharp tail, high up
    tail = lambda p: np.where((np.abs(p[:, 0]) < 1.3)[:, None], colour(TRIM), colour(FAIRING))
    add(blend(2.5, rod((0, 43, 14), (0, 45.5, 0), 5.6, 4.6), rod((0, 45.5, 0), (0, 48.4, -11), 4.4, 1.5), box((0, 46.4, -5), (4.6, 0.9, 5), 0.8)), tail, 0.65, 26)
    add(box((0, 45.0, -11.6), (1.9, 0.9, 0.7), 0.5), 'ff2010', 0, glow=1.0, tag=15)                                                                         # the red light
    add(blend(4, ball((0, 42, 42), (11.6, 11, 9)), ball((0, 50.5, 42), (7.4, 5.2, 6.5))), FAIRING, 0.6, 26); add(ball((0, 45, 24), (7.6, 6.5, 11)), FAIRING, 0.5, 24); add(ball((0, 53.6, 41), (6.0, 4.2, 4)), '7fa4c0', 0.9, 20)
    if not rider: return f
    # flat on the tank on a straight; in a bend far out of the seat on the inside, that knee and elbow almost on the road, looking through the turn
    out = side * 6.0 * a; up = 8.0 if foot else 0.0; seat = np.array([out, 48.0 - 4.6 * a, 1.0]); chest = seat + [side * 1.8 * a, 8.4 - 3.0 * a + up, 15.5 - 1.5 * a - up * 0.5]
    trunk = turn(z=13 * lean, y=9 * lean, about=seat)
    local = lambda p: leathers(p - np.array([out, 0.6 - 4.6 * a, 0]))
    f.append(Part(creased(blend(4, ball(seat + [0, 0.4, -1.0], (7.6, 6.2, 6.6)), rod(seat + [0, 3.0, 3], chest, 6.3, 7.7), rod(chest + [-6.4, 1.6, 1.2], chest + [6.4, 1.6, 1.2], 4.3)), 0.22, 0.7), local, 0.27, 14, 0, (trunk,)))
    f.append(Part(blend(3, ball(chest + [0, 5.0, 0.6], (3.5, 3.6, 5.6)), ball(chest + [0, 3.4, -4.4], (2.7, 2.6, 4.6))), '1c3a7c', 0.4, 16, 0, (trunk,)))                      # the hump behind the helmet
    head = np.array(trunk.forward(chest + [side * 0.4 * a, 8.0, 6.6])); look = turn(y=20 * lean, z=-24 * lean, about=head)
    def shell(p):
        q = p - head; c = np.tile(colour(TRIM), (len(p), 1)); w = np.abs(q[:, 0] + 0.6 * np.sin(q[:, 1])); c[w < 1.5] = colour(FAIRING); c[(w > 2.8) & (q[:, 1] > -1.5)] = colour(SUIT); c[q[:, 1] < -3.4] = colour(DARK); return c
    add(blend(1.5, ball(head, (5.0, 5.5, 6.3)), ball(head + [0, -3.0, 0.5], (4.4, 3.2, 5.0)), ball(head + [0, 1.0, -5.0], (3.0, 1.8, 3.2))), shell, 0.65, 28, 0, (look,))
    for s in (-1, 1):
        inner = s == side and a > 0
        shoulder = np.array(trunk.forward(chest + [s * 7.4, 1.6, 1.6])); hand = np.array([s * 11.8, 48.6, 33.5])
        elbow = (shoulder + hand) / 2 + ([s * (4.2 + 4.0 * a), -5.0 - 8.5 * a, -2] if inner else [s * (3.6 - 2.2 * a), -4.4 + 2.0 * a, -2])
        skin(blend(2, ball(shoulder, 3.9), rod(shoulder, elbow, 3.6, 2.9)), seed=1.0 + s); skin(rod(elbow, hand, 2.9, 2.2), seed=3.0 + s); add(ball(hand, (2.6, 2.4, 2.8)), DARK, 0.2)
        if inner and a > 0.4: add(ball(elbow + [s * 1.0, -1.0, 0], (2.3, 2.3, 2.6)), TRIM, 0.3)
        hip = np.array(trunk.forward(seat + [s * 4.0, -0.6, 0.6])); peg = np.array([s * 9.4, 24.5, 5.0])
        knee = np.array([s * (12.0 + 12.5 * a), 39.5 - 9.0 * a, 19.0 - 6 * a]) if inner else np.array([s * (12.0 - 2.6 * a), 40.0 + 1.0 * a, 20.0])
        if foot and s == 1: knee, peg = np.array([14.0, 28, 13]), np.array([17.0, 6.0, 6.0])
        skin(blend(3, ball(hip + [0, 0, -1], (4.8, 4.8, 4.8)), rod(hip, knee, 4.8, 3.6)), seed=5.0 + s); add(ball(knee + [s * 1.6, -0.6, -0.4], (2.7, 3.2, 3.0)), DARK if inner else TRIM, 0.3)      # knee slider
        skin(blend(1.5, rod(knee, peg, 3.4, 2.4), ball(knee * 0.65 + peg * 0.35 + [0, 0, -1.6], (2.9, 3.6, 2.8))), seed=7.0 + s)
        add(blend(1, rod(knee * 0.42 + peg * 0.58, peg, 3.1, 2.6), rod(peg, peg + [0, -2.6, -3.0], 2.6, 2.3), rod(peg + [0, -2.0, -1], peg + [0, -1.2, 5], 2.3, 1.9)), TRIM, 0.4, 20); add(rod(peg + [0, -4.4, -4.0], peg + [0, -3.2, 5], 1.1), DARK)
    # it all leans over the line where the tyre meets the road, and turns a little into the bend
    return [part.turned(turn(z=LEAN_ANGLE * lean, y=14 * lean)) for part in f]


def ragdoll(arms, legs, stoop=0, nod=0, bare=False):
    """The rider on his own, standing at first, with his hips at 0,46,0. arms, legs: left then right, each (forward, outward, bend): degrees
    that the upper part swings, and that the elbow or knee is bent. stoop: how far the back is bent forward. bare: without his helmet."""
    f = []; hips = np.array([0, 46.0, 0]); back = turn(x=stoop, about=hips); chest = hips + [0, 13.5, 0]
    skin = lambda shape, seed, turns=(): f.append(Part(creased(shape, 0.28, 0.7, seed), SUIT, 0.22, 12, 0, turns))
    add = lambda shape, paint, shine, turns=(): f.append(Part(shape, paint, shine, 18, 0, turns))
    f.append(Part(creased(blend(4, ball(hips, (7.0, 6.0, 5.2)), rod(hips + [0, 4, 0], chest, 6.0, 7.2), rod(chest + [-6, 3, 0], chest + [6, 3, 0], 4.2)), 0.28, 0.7), leathers, 0.25, 12, 0, (back,)))
    head = np.array(back.forward(chest + [0, 14.0, 1.5])); look = turn(x=stoop + nod, about=head)
    def shell(p):
        q = p - head; c = np.tile(colour(TRIM), (len(p), 1)); c[np.abs(q[:, 0]) < 1.3] = colour(FAIRING); c[(np.abs(np.abs(q[:, 0]) - 2.6) < 0.6) & (q[:, 1] > -2)] = colour(SUIT)
        c[(q[:, 2] > 2.6) & (np.abs(q[:, 1] + 0.3) < 2.3)] = colour('18202c'); c[q[:, 1] < -3.6] = colour(DARK); return c
    if bare:
        def face(p):
            q = p - head; c = np.tile(colour('e8b088'), (len(p), 1)); c[(q[:, 1] > 4.4) | (q[:, 2] < 0.5) & (q[:, 1] > -2.6)] = colour('6a4020')
            c[(q[:, 2] > 3) & (np.abs(np.abs(q[:, 0]) - 2.4) < 0.9) & (np.abs(q[:, 1] - 1.2) < 1.1)] = colour('201810'); c[(q[:, 2] > 3) & (np.abs(q[:, 0]) < 2.2) & (np.abs(q[:, 1] + 3.0) < 0.9)] = colour('ffffff'); return c
        f.append(Part(blend(1.5, ball(head + [0, 1, 0], (6.0, 6.8, 5.6)), ball(head + [0, -2.4, 1.0], (4.6, 4.0, 4.6))), face, 0.1, 12, 0.35, (look,)))      # rather large, to be seen
    else: add(blend(1.5, ball(head, (5.1, 5.7, 5.9)), ball(head + [0, -3.0, 0.5], (4.4, 3.2, 4.8))), shell, 0.6, (look,))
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
FIRST = ['000', '112', '444', '887', 'dcb', '153', '4a3', 'd53']         # as in make_scenery.py: what they are saved with
SCENERY = ['000', '111', '444', '777', 'aaa', '153', '4a3', 'd53']       # the palette of assets/tree.png and the others

FINE = int(os.environ.get('FINE', 4))
def draw(job):
    kind, k = job
    if kind in ('rival', 'turned'):              # the same machine and leathers in other colours
        global SUIT, FAIRING; ours = SUIT, FAIRING; SUIT, FAIRING = 'e8603a', '4fae38'
        try: return render(bike(k), 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE) if kind == 'rival' else render([p.turned(turn(y=k)) for p in bike(0)], 128, H, 64, H - 3.2, scale=0.82, pitch=9, fine=FINE, close=130)
        finally: SUIT, FAIRING = ours
    if kind == 'lean': return render(bike(k / STEPS), 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE)
    figure = CRASH[k]() if kind == 'crash' else WRECK[k]()
    if k in ('KNOCK', 'KNOCKED', 'FOOT'): return render(figure, 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=FINE)
    return render(figure, 128, 128, 64, 100, scale=0.82 if kind == 'crash' else 0.76, pitch=14 if kind == 'crash' else 18, fine=FINE)

def closed(img, dark=1):
    """Without holes in it, which would show the road through the machine: what cannot be reached from outside gets the darkest colour."""
    outside = np.pad(np.zeros(img.shape, bool), 1, constant_values=True); empty = np.pad(img == 0, 1, constant_values=True)
    while True:
        more = outside.copy(); more[1:] |= outside[:-1]; more[:-1] |= outside[1:]; more[:, 1:] |= outside[:, :-1]; more[:, :-1] |= outside[:, 1:]; more &= empty
        if (more == outside).all(): break
        outside = more
    return np.where((img == 0) & ~outside[1:-1, 1:-1], dark, img)

def with_shades(rivals):
    """A sheet with all of the shades (tones.py). What is red is painted in colour 7 and what is green in 6, whatever those are in a stage."""
    cells = []
    for rgb, solid in rivals:
        r, g, b = np.moveaxis(rgb, -1, 0); kind = np.where((g > r * 1.2) & (g > b * 1.2), tones.PAINT + 6, np.where((r > g * 1.35) & (r > b * 1.3) & (r > 0.16), tones.PAINT + 7, tones.FREE)); kind = np.where(solid, kind, 0)
        whole = closed(kind, 1); cells.append((np.where((whole == 1)[..., None], colour('111'), np.clip(rgb, 0, 1) ** 0.76), np.where(whole == 1, tones.FREE, kind)))
    return (np.hstack(v) for v in zip(*cells))
RIVAL_TURNS = (24, -24)                         # seen from its right, when it is to the left of the player, and from its left
def turned():
    """A rival beside the player, from a little to one side: for machines with more memory."""
    rgb, kind = with_shades([draw(('turned', k))[:2] for k in RIVAL_TURNS]); assert not kind[0].any() and not kind[:, [0, 127, 128, -1]].any(); tones.save(os.path.join(HERE, 'assets/rival_turned.png'), rgb, kind)

def puffs():
    """A cloud, thinning out as it grows, for tyre smoke and dust; and a shadow, all in 32 x 24."""
    rng = np.random.default_rng(3); y, x = np.mgrid[0:24, 0:32] + 0.5; out = []; hole = rng.random((24, 32))
    blobs = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(0.6, 1)) for _ in range(9)]
    for k in range(4):
        img = np.zeros((24, 32), int); wide, high, size = 3 + 3.2 * k, 3 + 3.6 * k, 4 + 0.7 * k
        for u, v, w in blobs: img[np.hypot(x - 16 - u * wide, y - 20 + v * high) / (size * w) < 1] = 3
        for u, v, w in blobs: img[np.hypot(x - 15.5 - u * wide, y - 18.5 + v * high) / (size * w) < 0.92] = 4
        img[hole < (0, 0, 0.25, 0.6)[k]] = 0; out.append(img)
    out.append(np.where(((x - 16) / 14) ** 2 + ((y - 20.5) / 3) ** 2 < 1, 1, 0)); return out

if __name__ == '__main__':
    turned()
    with Pool() as pool: tones.save(os.path.join(HERE, 'assets/rival.png'), *with_shades([d[:2] for d in pool.map(draw, [('rival', k) for k in RIVAL_LEANS], 1)]))
    if sys.argv[1:] == ['rivals']: sys.exit()
    jobs = [('lean', k) for k in range(-STEPS, STEPS + 1)] + [('crash', k) for k in CRASH] + [('wreck', k) for k in range(16)]
    with Pool() as pool: drawn = pool.map(draw, jobs, 1)
    pictures, anchors, wreck, wrong = [], [], [], 0
    for (kind, k), (rgb, solid, tag) in zip(jobs, drawn):
        across, down = np.flatnonzero(solid.any(0)), np.flatnonzero(solid.any(1)); wide, high = across[-1] - across[0] + 1, down[-1] - down[0] + 1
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
    for a, b in ((6, 8), (7, 12)):                  # greys and whites where the weather's sprites on an AGA machine need them: wide.s. 7 and 11 are the snow's on the others
        frames = [np.where(f == a, b, np.where(f == b, a, f)) for f in frames]; palette = list(palette); palette[a], palette[b] = palette[b], palette[a]
    riding = 2 * STEPS + 1 + 3; frames = [closed(f) if k < riding else f for k, f in enumerate(frames)]          # (the first three of CRASH too)
    sheet(os.path.join(HERE, 'assets/player.png'), frames, palette); on = 'f42'
    json.dump({'anchor': anchors, 'palettes': {'roll': {'13': '445', '14': '223'}, 'brake': {'15': on}, 'brake_roll': {'13': '445', '14': '223', '15': on}}}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
    # the machine in the scenery's colours, but for the greens
    use = [1, 2, 3, 4, 7]; pal = np.array([colour(SCENERY[c]) for c in use]); cells = []
    for rgb, solid in wreck:
        red = rgb.max(-1) - rgb.min(-1) > 0.22; d = ((rgb[:, :, None] - pal) ** 2 * [1, 1.25, 0.8]).sum(-1); d[..., 4] += np.where(red, -0.12, 0.3)
        img = np.zeros((64, 64), int); picture = np.where(solid, np.array(use)[d.argmin(-1)], 0); x = np.flatnonzero(solid.any(0)); left = min(max(0, (x[0] + x[-1] + 1) // 2 - 32), 64)
        img[64 - len(picture):] = picture[:, left:left + 64]; cells.append(img)
    sheet(os.path.join(HERE, 'assets/wreck.png'), cells, FIRST + ['000'] * 8); sheet(os.path.join(HERE, 'assets/puff.png'), puffs(), FIRST + ['000'] * 8)
