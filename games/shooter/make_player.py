#!/usr/bin/env python3
"""make_player.py: draw the shooter's pilot into assets/player.png: five flying frames, banking from left to right, then four of
running. An original character, seen from behind, with twin jets and an arm cannon. Rendered by engine/tools/render.py."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *

#       -      1      2      3      4      5      6      7      8      9      10     11     12     13     14     15
PAL = ['000', '112', '333', '667', '99a', 'ccd', 'fff', '511', 'a21', 'e42', 'f85', '225', '348', '57b', 'fc2', 'ff9']
SUIT, WHITE, METAL, NAVY, FLAME, GOLD, VISOR = [7, 8, 9, 9, 10], [4, 5, 6, 6], [2, 3, 4, 5], [11, 12, 12, 13], [9, 14, 15, 15], [8, 14, 14, 15], [1, 11, 12, 13]
W, H = 48, 64

def helmet(p): return np.where(np.abs(p[:, 0]) < 1.7, 1, np.where(np.abs(p[:, 1] - 56) < 1.6, 2, 0)), [WHITE, SUIT, VISOR]
def body(p): return np.where(p[:, 1] < 34.5, 1, np.where(np.abs(p[:, 0]) > 7.2, 2, 0)), [SUIT, WHITE, NAVY]

def pilot(bank=0, step=None):
    """bank: -2 to 2 while flying. step: 0 to 3, a stride, when running."""
    f = []; add = lambda shape, material: f.append((shape, material)); fly = step is None
    add(ball((0, 57, 4), (6.6, 7, 7.2)), helmet)
    add(capsule((0, 33, 0), (0, 45, 3), 6.6, 8.2), body); add(ball((0, 50, 3), (5, 3, 4)), NAVY)
    for s in (-1, 1):                                               # the jets
        add(capsule((s * 4.6, 37, -8), (s * 4.6, 47, -7), 3.7, 3.4), METAL); add(ball((s * 4.6, 50.4, -6.6), (3.2, 2.4, 3.2)), GOLD)
        add(capsule((s * 4.6, 33, -8.4), (s * 4.6, 32, -8.5), 2.3, 3.2), [1, 2, 3])
        if fly: add(capsule((s * 4.7, 30, -8.6), (s * 5.0 - bank * 0.8, 19 + 1.5 * s * (bank % 2), -10), 2.6, 0.5), FLAME)
    # the left arm steadies; the right holds the cannon along its length
    sway = 0 if fly else 3.5 * np.sin(np.pi / 2 * step)
    add(capsule((-9, 46, 2), (-15, 38, 1 - sway), 3.7, 3.2), SUIT); add(capsule((-15, 38, 1 - sway), (-14, 30, 7 - 2 * sway), 3.0, 2.6), NAVY); add(ball((-13.8, 28.6, 8 - 2 * sway), 3.0), WHITE)
    add(capsule((9, 46, 2), (15, 39, -1), 3.7, 3.3), SUIT)
    add(capsule((15.5, 37, -9), (15.0, 39, 18), 4.6, 4.0), METAL); add(ball((15.6, 36.8, -12), (3.6, 3.6, 2.2)), [1, 2, 9, 14]); add(capsule((15.5, 42, -4), (15, 43, 12), 1.6), GOLD)
    for s in (-1, 1):
        if fly: hip, knee, foot = (s * 4, 31, 0), (s * 5.2 - bank * 0.7, 20, 4), (s * 5.0 - bank * 2.2, 9.5 + 2.2 * (s * (bank or 0.8) > 0), -6)
        else:
            swing = np.sin(np.pi / 2 * step) * s; lift = max(0, np.cos(np.pi / 2 * step) * s)
            hip, knee, foot = (s * 4, 31, 0), (s * 5.2, 19 + 5 * lift, 3 + 7 * swing), (s * 4.6, 5 + 12 * lift, 7 * swing - 6 * lift)
        add(capsule(hip, knee, 4.6, 3.9), WHITE); add(capsule(knee, foot, 3.8, 3.2), SUIT)
        add(capsule(foot, (foot[0], foot[1] - 2.4, foot[2] + 2.5), 3.7, 3.4), NAVY)
    lean, roll = (16, bank * 13) if fly else (6, 0)
    turn = lambda shape: turned(shape, (0, 32, 0), x=lean, y=bank * 7, z=roll)
    return [(turn(shape), m if isinstance(m, list) else (lambda p, m=m: m(undo(p, turn)))) for shape, m in f]

def undo(p, turn):                  # a point back to where it was before turning, for the patterns
    got = {}; turn(lambda q: got.setdefault('p', q)[:, 0])(p); return got['p']

if __name__ == '__main__':
    frames, anchors = [], []
    for pose in [dict(bank=b) for b in range(-2, 3)] + [dict(step=s) for s in range(4)]:
        img = draw(pilot(**pose), 96, H, 48, H - 3, scale=0.92)
        used = np.flatnonzero(img.any(0)); assert used[-1] - used[0] < W, 'too wide'
        left = min(max(24, used[-1] + 1 - W), used[0]); frames.append(img[:, left:left + W]); anchors.append(48 - left)
        print(pose, '%d wide, %d high' % (used[-1] - used[0] + 1, img.any(1).sum()))
    sheet(os.path.join(HERE, 'assets/player.png'), frames, PAL)
    json.dump({'anchor': anchors}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
