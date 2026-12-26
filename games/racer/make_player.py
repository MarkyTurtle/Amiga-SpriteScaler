#!/usr/bin/env python3
"""make_player.py: draw the racer's motorcycle and rider, leaning from left to right, into assets/player.png. An original design,
rendered from simple 3D shapes by engine/tools/render.py."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *

#       -      1      2      3      4      5      6      7      8      9      10     11     12     13     14     15 (brake light)
PAL = ['000', '111', '333', '666', '999', 'ddd', 'fff', '034', '067', '0ab', '710', 'c30', 'f70', 'a70', 'fd2', '800']
RUBBER, METAL, WHITE, SUIT, ORANGE, YELLOW, BLACK, LAMP = [1, 1, 2, 2, 3], [2, 3, 4, 5, 6], [3, 4, 5, 6, 6], [7, 7, 8, 9, 9], [10, 11, 12, 12], [13, 14, 14], [1, 1, 2, 3], [15]
W, H = 48, 68
TILT, TURN, SCALE = (0, 10, 19, 27), 4.5, 0.76          # degrees over and round for each step of lean

def back(p):                    # the rider's back: a pale stripe down the middle, yellow shoulders
    pick = np.where(np.abs(p[:, 0]) < 2.3, 1, np.where((p[:, 1] > 62) & (np.abs(p[:, 0]) > 4), 2, 0))
    return pick, [SUIT, WHITE, YELLOW]
def helmet(p): return np.where(np.abs(p[:, 0]) < 2.0, 1, np.where(p[:, 1] < 70.5, 2, 0)), [WHITE, ORANGE, BLACK]

def bike(lean):
    """lean: -3 to 3."""
    a = abs(lean) / 3; side = np.sign(lean) or 1; out = 5.5 * a         # the rider hangs off towards the inside of the bend
    f = []; add = lambda shape, material: f.append((shape, material))
    add(wheel((0, 15, 0), 10.5, 4.6, 1.05), RUBBER); add(wheel((0, 14, 45), 10, 4), RUBBER)
    add(capsule((0, 15, 0), (0.01, 15, 0), 5.2), METAL)
    for s in (-1, 1):
        add(capsule((s * 7, 15, 0), (s * 7, 22, 20), 1.8), METAL)
        add(capsule((s * 11, 18, 22), (s * 11.5, 27, -7), 3.0, 3.8), METAL); add(ball((s * 11.6, 27.4, -9.6), (2.5, 2.5, 1.6)), BLACK)
        add(capsule((s * 9, 55, 42), (s * 17, 59, 38), 1.0), BLACK); add(ball((s * 18.5, 60, 37), (4.2, 2.8, 1.6)), WHITE)
        add(box((s * 9.5, 30, 28), (4, 11, 13), 3), ORANGE)
    add(box((0, 30, -3), (4.5, 5.5, 2), 1), BLACK)                                 # mudguard
    add(capsule((0, 40, 14), (0, 43, -7), 7.5, 4.6), ORANGE); add(box((0, 38, -9), (5.2, 2.0, 3.2), 0.8), LAMP)
    add(box((0, 34.6, -9.4), (4.6, 1.2, 2.4), 0.6), WHITE)
    add(ball((0, 45, 40), (14, 13, 10)), WHITE); add(ball((0, 57, 40), (9, 6, 6)), [8, 9, 9, 6])
    add(ball((0, 45, 22), (9, 7, 12)), ORANGE)
    # the rider
    move = lambda p, k=1.0: (p[0] + side * out * k, p[1] - 2.5 * a * k, p[2])
    add(ball(move((0, 47, 5)), (10.5, 7, 8)), SUIT)
    shape = capsule((0, 50, 8), (0, 62, 24), 9.5, 10.5); add(turned(lambda p, s=shape: s(p - np.array([side * out, -2.5 * a, 0])), (0, 48, 8), z=5 * lean), back)
    head = move((side * 3 * a, 74, 27), 1.25)
    add(lambda p, c=np.array(head) - (0, 74, 27): ball((0, 74, 27), (7.4, 8, 8.4))(p - c), lambda p, c=np.array(head) - (0, 74, 27): helmet(p - c))
    for s in (-1, 1):
        inner = s == side and a > 0
        shoulder, hand = move((s * 10.5, 63, 24)), (s * 13, 50, 38)
        elbow = move((s * (18 - 2 * a * (not inner)), 53 - 3 * a * inner, 27))
        add(capsule(shoulder, elbow, 4.6, 3.8), SUIT); add(capsule(elbow, hand, 3.6, 3.0), WHITE); add(ball(hand, 3.6), BLACK)
        hip, foot = move((s * 7, 46, 7)), (s * 12, 23, 8)
        knee = (s * (16 + 9 * a), 37 - 9 * a, 20 - 2 * a) if inner else (s * (15.5 - 3 * a), 39 + 2 * a, 21)
        add(capsule(hip, knee, 5.8, 4.8), SUIT); add(ball(knee, 4.9), YELLOW); add(capsule(knee, foot, 4.2, 3.6), SUIT)
        add(capsule((s * 12, 24, 9), (s * 11.5, 19, 1), 3.8, 3.3), WHITE)
    # the whole thing leans over the line where the tyre meets the road, and turns a little into the bend
    return [(turned(shape, (0, 0, 0), z=tilt(lean), y=lean * TURN), (m if isinstance(m, list) else (lambda p, m=m: m(undo(p, lean))))) for shape, m in f]

def tilt(lean): return TILT[abs(lean)] * (1 if lean > 0 else -1)

def undo(p, lean):              # a point back to where it was before the lean, for the patterns
    got = {}; turned(lambda q: got.setdefault('p', q)[:, 0], (0, 0, 0), z=tilt(lean), y=lean * TURN)(p); return got['p']

if __name__ == '__main__':
    frames, anchors = [], []
    for lean in range(-3, 4):
        wide = draw(bike(lean), 128, H, 64, H - 1.5, scale=SCALE)
        used = np.flatnonzero(wide.any(0)); left = int(round((used[0] + used[-1] + 1) / 2 - W / 2))
        assert used[-1] - used[0] < W, 'too wide'
        print('lean %+d: %d wide, %d high' % (lean, used[-1] - used[0] + 1, wide.any(1).sum()))
        frames.append(wide[:, left:left + W]); anchors.append(64 - left)
    sheet(os.path.join(HERE, 'assets/player.png'), frames, PAL)
    json.dump({'anchor': anchors, 'palettes': {'brake': {'15': 'f33'}}}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
