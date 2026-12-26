#!/usr/bin/env python3
"""make_player.py: draw the shooter's pilot into assets/player.png: seven flying frames, banking from left to right, then the eight
of a running stride; and all of those five times, for five places across the screen. He always heads for the vanishing point, so
at the left of the screen he is turned to the right, and the other way about. An original character, seen from behind, with twin jets and an arm cannon. Rendered by engine/tools/render.py."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *

W, H, BANKS, STRIDE = 48, 64, 3, 8
VIEWS, VIEW_TURN = 2, 17                             # views each side of the middle, and degrees from one to the next
SUIT, PLATE, DARK, STEEL, GLOVE = 'cc2f20', 'e8eaf0', '343a4e', 'a4acbc', '46506c'

def bend(at, long, angle, out=0.0):
    """The end of a bone of a length, hanging from a point, swung forwards by degrees and a little outwards."""
    a = np.radians(angle); return (at[0] + out, at[1] - long * np.cos(a), at[2] + long * np.sin(a))

def curve(values, t):
    """Values spaced evenly round a cycle, read at t (0 to 1) along a smooth curve."""
    n = len(values); x = (t % 1) * n; i = int(x); f = x - i; p = [values[(i + k - 1) % n] for k in range(4)]
    return p[1] + 0.5 * f * (p[2] - p[0] + f * (2*p[0] - 5*p[1] + 4*p[2] - p[3] + f * (3*(p[1] - p[2]) + p[3] - p[0])))

# a runner's leg through one stride, from the heel landing: how far the thigh is forward, how far the knee is bent
THIGH = [34, 12, -12, -30, -14, 24, 58, 54]
KNEE  = [16, 34, 26, 20, 88, 124, 98, 40]

def pilot(bank=0.0, stride=None, view=0):
    """bank: -1 to 1 while flying. stride: 0 to 1, through two steps, when running. view: where on the screen, -VIEWS to VIEWS."""
    fly = stride is None; f = []; t = stride or 0.0; swing = 0 if fly else np.sin(2 * np.pi * (t + 0.10))
    hip_y = 34.0
    if not fly:                                         # the lower foot is on the ground, but for a moment in the air before each landing
        low = min(-13.2 * np.cos(a) - 13.0 * np.cos(a - b) - 2.2 + 3.4 * min(0, np.sin(a - b)) for a, b in
                  [np.radians([curve(THIGH, t + o), curve(KNEE, t + o)]) for o in (0, 0.5)])
        u = 2 * t % 1; hip_y = 0.4 - low + (2.6 * np.sin(np.pi * (u - 0.70) / 0.30) if u > 0.70 else 0)
    spine = np.array([0, 9.5, 2.0 if fly else 3.4])
    pelvis = np.array([0, hip_y, 0]); chest = pelvis + spine * 1.25; neck = pelvis + spine * 2.0
    twist = turn(y=0 if fly else 15 * swing, about=pelvis); hips = turn(y=0 if fly else -11 * swing, z=0 if fly else 4 * swing, about=pelvis)
    skin = lambda shape, paint, seed=0.0, shine=0.10: Part(creased(shape, 0.24, 0.8, seed), paint, shine, 10)
    # the trunk
    def jacket(p):
        c = np.tile(colour(SUIT), (len(p), 1)); c[np.abs(p[:, 0]) < 0.9] = colour('701410'); c[p[:, 1] < hip_y + 3.6] = colour(DARK); return c
    f.append(skin(blend(3.5, ball(pelvis + [0, 1.5, 0], (5.3, 4.6, 4.2)), rod(pelvis + spine * 0.5, chest, 4.6, 5.8), rod(chest + [-5.0, 2.6, 0], chest + [5.0, 2.6, 0], 3.7), ball(neck, (2.6, 3.0, 2.6))), jacket).turned(twist))
    # helmet: pale shell, a dark band low round the back
    head = neck + np.array([0, 5.6, 1.6])
    def shell(p):
        q = p - head; c = np.tile(colour(PLATE), (len(p), 1)); c[q[:, 1] < -1.9] = colour(DARK); c[(np.abs(q[:, 0]) < 0.75) & (q[:, 1] >= -1.9)] = colour(SUIT); return c
    f.append(Part(blend(1.5, ball(head, (3.9, 4.6, 4.8)), ball(head + [0, -2.6, 0.4], (3.4, 2.6, 3.8))), shell, 0.5, 26).turned(twist))
    # the jets
    pack = []
    for s in (-1, 1):
        x = s * 2.9; top, foot = chest + [x, 3.8, -6.2], chest + [x, -8.0, -6.6]
        pack.append(Part(blend(0.8, rod(top, foot, 2.35, 2.15), ball(top + [0, 1.0, 0], (2.2, 2.4, 2.2))), STEEL, 0.55, 22))
        pack.append(Part(rod(chest + [x, -0.6, -6.4], chest + [x, -1.6, -6.4], 2.65), DARK, 0.3)); pack.append(Part(rod(foot, foot + [0, -2.0, -0.3], 1.5, 2.2), '17181e', 0.35))
        if fly: pack.append(Part(rod(foot + [0, -3.4, -0.5], foot + [-1.5 * bank, -11.0, -1.6], 1.9, 0.35), lambda p, y=foot[1]: np.where((p[:, 1] > y - 6.5)[:, None], colour('fff2b0'), colour('ff9a30')), 0, glow=1.0, tag=lambda p, y=foot[1]: np.where(p[:, 1] > y - 6.5, 14, 15)))
    pack.append(Part(box(chest + [0, -1.6, -5.0], (1.6, 4.6, 1.7), 0.7), DARK, 0.25)); f += [q.turned(twist) for q in pack]
    # arms: the left swings with the stride, the right carries the cannon
    ls, rs = chest + [-7.4, 3.0, 0], chest + [7.4, 3.0, 0]
    up = -22 - 44 * swing if not fly else -14 + 10 * bank; le = bend(ls, 8.2, up, -2.4); lh = bend(le, 7.6, up + (88 if not fly else 34), 0.8 if fly else 1.8)
    f.append(skin(blend(2.0, ball(ls, 3.0), rod(ls, le, 2.7, 2.15)), SUIT, 1.0).turned(twist)); f.append(skin(rod(le, lh, 2.2, 1.7), SUIT, 2.0).turned(twist))
    f.append(Part(blend(1, rod(le + (np.array(lh) - le) * 0.55, lh, 2.25, 2.0), ball(lh, 2.1)), GLOVE, 0.15).turned(twist)); f.append(Part(ball(ls + np.array([-0.6, 0.9, 0]), (3.0, 2.6, 3.2)), PLATE, 0.35, 18).turned(twist))
    carry = 0 if fly else 0.8 * swing; re = (rs[0] + 3.0, rs[1] - 7.6, rs[2] - 2.6 + carry); rh = (rs[0] + 2.0, rs[1] - 9.4, rs[2] + 5.0 + carry)
    f.append(skin(blend(2.0, ball(rs, 3.0), rod(rs, re, 2.7, 2.2)), SUIT, 3.0).turned(twist)); f.append(skin(rod(re, rh, 2.2, 1.9), GLOVE, 4.0).turned(twist)); f.append(Part(ball(rs + np.array([0.6, 0.9, 0]), (3.0, 2.6, 3.2)), PLATE, 0.35, 18).turned(twist))
    gx, gy, gz = rs[0] + 2.3, rs[1] - 10.4, carry
    for shape, paint, shine in ((rod((gx, gy, gz - 8), (gx - .3, gy + 1, gz + 15), 2.9, 2.5), STEEL, 0.6), (rod((gx, gy, gz - 9.0), (gx, gy, gz - 9.6), 2.5), '14151b', 0.2), (rod((gx, gy, gz - 10), (gx, gy, gz - 10.3), 1.1), 'ff9a30', 0),
                                (rod((gx, gy + .1, gz - 4), (gx, gy + .2, gz - 2.4), 3.35), DARK, 0.3), (box((gx, gy + 3.1, gz), (0.8, 1.0, 5), 0.5), DARK, 0.3)):
        f.append(Part(shape, paint, shine, 22).turned(twist))
    # legs
    for s in (-1, 1):
        if fly: thigh, knee = (12 + 7 * s * bank, 34 + 9 * s) if abs(bank) > 0.1 else (12 + 5 * s, 34 + 8 * s)
        else: thigh, knee = curve(THIGH, t + (0.5 if s > 0 else 0)), curve(KNEE, t + (0.5 if s > 0 else 0))
        hip = pelvis + [s * 3.2, -0.4, 0]; k = np.array(bend(hip, 13.2, thigh, s * (0.7 if not fly else 1.0))); ankle = np.array(bend(k, 13.0, thigh - knee, -s * 0.3 if not fly else s * 0.3))
        a = np.radians(thigh - knee); toe = np.array([0, -1.2 * np.cos(a) + 3.6 * np.sin(a) * (1 if not fly else 0.2) - (1.8 if fly else 0), 1.2 * np.sin(a) + 3.8 * np.cos(a) * (1 if not fly else 0.5)])
        along = ankle - k; back = np.cross([1.0, 0, 0], along); back /= np.linalg.norm(back); back *= -np.sign(back[2]) if abs(back[2]) > 0.05 else np.sign(back[1])
        trousers = blend(2.2, ball(hip + [0, -0.6, -1.0], (3.7, 4.2, 3.8)), rod(hip, k, 3.8, 2.65)); calf = blend(1.6, rod(k, ankle, 2.5, 1.65), ball(k + along * 0.32 + back * 0.9, (2.2, 3.0, 2.2)))
        f.append(skin(trousers, PLATE, 5.0 + s, 0.06).turned(hips)); f.append(skin(calf, PLATE, 7.0 + s, 0.06))
        f.append(Part(blend(0.8, rod(k + along * 0.52, ankle, 2.65, 2.15), rod(ankle, ankle + toe * 0.2, 2.1), rod(ankle + toe * 0.1, ankle + toe, 1.9, 1.6)), GLOVE, 0.25, 14))
        f.append(Part(rod(k + along * 0.50, k + along * 0.56, 2.85), SUIT, 0.2)); f.append(Part(ball(k + [0, 0.2, 1.4], (2.5, 2.7, 1.9)), DARK, 0.25))
    whole = (turn(x=24, y=bank * 16, z=bank * (30 + 2.5 * min(0, view * bank)), about=(0, 36, 0)),) if fly else (turn(x=9, z=-1.6 * swing, about=(0, 20, 0)),)
    return [q.turned(turn(y=-view * VIEW_TURN, about=(0, 36, 0)), *whole) for q in f]

def draw(pose):
    rgb, solid, tag = render(pilot(**pose), 112, H, 56, H - (1 if 'bank' in pose else 2.5), scale=0.99, pitch=12, fine=int(os.environ.get('FINE', 4)))
    used = np.flatnonzero(solid.any(0)); high = np.flatnonzero(solid.any(1))
    return rgb, solid, tag, (used[0], used[-1], high[0], high[-1])

if __name__ == '__main__':
    poses = [dict(view=v, **p) for v in range(-VIEWS, VIEWS + 1) for p in [dict(bank=b / BANKS) for b in range(-BANKS, BANKS + 1)] + [dict(stride=s / STRIDE) for s in range(STRIDE)]]
    pictures, anchors, wrong = [], [], 0
    with Pool() as pool: drawn = pool.map(draw, poses, 1)
    for pose, (rgb, solid, tag, (x0, x1, y0, y1)) in zip(poses, drawn):
        if x1 - x0 >= W or y0 < 1 or y1 > H - 2: wrong += 1; print('does not fit:', pose, 'columns %d-%d (%d), lines %d-%d' % (x0, x1, x1 - x0 + 1, y0, y1))
        left = min(max(32, x1 + 1 - W), x0); pictures.append((rgb[:, left:left + W], solid[:, left:left + W], tag[:, left:left + W])); anchors.append(int(56 - left))
    assert not wrong or 'FINE' in os.environ
    frames, palette = quantise(pictures, 15, ('fe9', 'f83'))
    sheet(os.path.join(HERE, 'assets/player.png'), frames, palette)
    # the jets flicker: their two colours, 14 and 15, change places
    json.dump({'anchor': anchors, 'palettes': {'flicker': {'14': 'fb5', '15': 'fd6'}}}, open(os.path.join(HERE, 'assets/player.json'), 'w'))
