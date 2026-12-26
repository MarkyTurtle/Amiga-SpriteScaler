#!/usr/bin/env python3
"""make_player.py: draw the racer's motorcycle and rider, leaning from left to right in nine steps, into assets/player.png. An
original design, rendered from simple 3D shapes by engine/tools/render.py."""
import json, os, sys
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

def bike(lean):
    """lean: -1 to 1."""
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
        skin(blend(3, ball(hip + [0, 0, -1], (4.8, 4.8, 4.8)), rod(hip, knee, 4.8, 3.6)), seed=5.0 + s); add(ball(knee + [s * 1.4, -0.6, -0.4], (2.6, 3.0, 2.8)), TRIM, 0.3)
        skin(blend(1.5, rod(knee, peg, 3.4, 2.4), ball(knee * 0.65 + peg * 0.35 + [0, 0, -1.6], (2.9, 3.6, 2.8))), seed=7.0 + s)
        add(blend(1, rod(knee * 0.42 + peg * 0.58, peg, 3.1, 2.6), rod(peg, peg + [0, -2.6, -3.0], 2.6, 2.3), rod(peg + [0, -2.0, -1], peg + [0, -1.2, 5], 2.3, 1.9)), TRIM, 0.4, 20); add(rod(peg + [0, -4.4, -4.0], peg + [0, -3.2, 5], 1.1), DARK)
    # it all leans over the line where the tyre meets the road, and turns a little into the bend
    return [part.turned(turn(z=31 * lean, y=13 * lean)) for part in f]

if __name__ == '__main__':
    pictures, anchors = [], []
    for step in range(-STEPS, STEPS + 1):
        rgb, solid, tag = render(bike(step / STEPS), 128, H, 64, H - 1.2, scale=0.82, pitch=9, fine=int(os.environ.get('FINE', 4)))
        used = np.flatnonzero(solid.any(0)); high = np.flatnonzero(solid.any(1)); left = int(round((used[0] + used[-1] + 1) / 2 - W / 2))
        print('lean %+d: %d wide, %d high' % (step, used[-1] - used[0] + 1, len(high)), flush=True); assert used[-1] - used[0] < W and high[0] > 0
        pictures.append((rgb[:, left:left + W], solid[:, left:left + W], tag[:, left:left + W])); anchors.append(64 - left)
    # 13 and 14 are the two shades of the tread, 15 the brake light
    frames, palette = quantise(pictures, 15, ('223', '445', '911'))
    sheet(os.path.join(HERE, 'assets/player.png'), frames, palette); on = 'f42'
    json.dump({'anchor': anchors, 'palettes': {'roll': {'13': '445', '14': '223'}, 'brake': {'15': on}, 'brake_roll': {'13': '445', '14': '223', '15': on}}}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
