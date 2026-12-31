#!/usr/bin/env python3
"""make_loading.py: draw the picture that is there while the racer loads. An original design. Run it by hand when it changes: python3 games/racer/make_loading.py [preview.png]

assets/loading.png is 320 x 256 in 32 colours, and assets/loading.json has the colours that change from line to line. The bikes are those of make_player.py, seen from the front for once. What moves does so by its palette:
KERB, DASH and STREAK are four colours each, which loading.s turns round.

  0          sky, and the ground beside the road      changes from line to line
  1-15       the bikes and riders
  16-19      KERB: along the road, from near to far
  20-23      DASH: the lines on the road
  24         the road                                 changes
  25         the lines of speed in the sky            changes
  26         the sun, and the face of the logo        changes
  27         what stands on the horizon, far away
  28         and nearer
  29         light: windows, snow, letters
  30         the edge of the logo, and shadows
  31         sparks: STREAK flickers"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
from render import *
import make_player as mp, make_panel as panel
W, H, HORIZON = 320, 256, 122
KERB, DASH, ROAD, LINES, FACE, FAR, NEAR, LIGHT, EDGE, SPARK = 16, 20, 24, 25, 26, 27, 28, 29, 30, 31
VANISH = 92                                     # the column where the road comes from
C = colour

# --- the bikes: the game never shows them from the front
def nose(body, field):
    def paint(p):
        c = np.tile(C(body), (len(p), 1)); q, y, z = p.T; x = np.abs(q); front = z > 41
        c[front & (y > 49.5) & (x < 9)] = C(field); c[front & (np.abs(y - 49.3) < 0.5)] = C('1a1c24')
        c[front & (x < 3.6 - (37 - y) * 0.25) & (y > 32) & (y < 37.5)] = C('101218')                              # the air intake
        c[front & (y > 50.6) & (y < 55.6) & (((y > 54.4) & (x < 2.2)) | (np.abs(-q - 1.4 + (54.6 - y) * 0.55) < 0.75))] = C('16306a')          # a 7, as it is seen from there
        c[(z <= 37) & (np.abs(y - 42 - (37 - z) * 0.3) < 1.6)] = C(field); return c
    return paint
def coming(lean, suit=mp.SUIT, fairing=mp.FAIRING):
    ours = mp.SUIT, mp.FAIRING; mp.SUIT, mp.FAIRING = suit, fairing
    try: f = mp.bike(lean)
    finally: mp.SUIT, mp.FAIRING = ours
    a = abs(lean); side = np.sign(lean) or 1; f[23].paint = nose(fairing, 'f0f0f4'); f[25].paint = lambda p: np.tile(C('20303c'), (len(p), 1)); more = [Part(rod((-4.6, 14, 44), (4.6, 14, 44), 1.2), 'b4b8c2', 0.6),
        Part(blend(2, box((0, 25.2, 43.5), (3.4, 0.9, 6.5), 0.8), box((0, 23.5, 49), (3.2, 1.0, 2), 0.8)), fairing, 0.6, 24)]                                             # axle and mudguard
    for s in (-1, 1): more += [Part(rod((s * 3.2, 42, 49.6), (s * 8.6, 44.4, 48.6), 1.15), 'fff4c0', 0, glow=1.0), Part(rod((s * 4.6, 34, 40), (s * 4.6, 14, 44), 1.7), 'c8a040', 0.6, 20),
        Part(box((s * 4.4, 16, 45), (1.2, 3.4, 2.6), 0.8), 'c8a040', 0.5), Part(wheel((s * 3.6, 14, 44), 4.6, 0.7), 'b8bcc6', 0.8, 24)]                                # headlights, forks, brakes
    f += [e.turned(turn(z=mp.LEAN_ANGLE * lean, y=14 * lean)) for e in more]
    seat = np.array([side * 6.0 * a, 48 - 4.6 * a, 1.0]); chest = seat + [side * 1.8 * a, 8.4 - 3 * a, 15.5 - 1.5 * a]; head = np.array(turn(z=13 * lean, y=9 * lean, about=seat).forward(chest + [side * 0.4 * a, 8.0, 6.6])); old = f[28].paint
    def shell(p):
        c = old(p); q = p - head; c[(q[:, 2] > 2) & (np.abs(q[:, 1]) < 2.2)] = C('182838'); c[(q[:, 2] > 2) & (np.abs(q[:, 1] - 2.7) < 0.5)] = C(fairing); return c                    # with a dark visor
    f[28].paint, f[28].shine = shell, 0.9; return f

#        lean, suit, fairing, turned, scale, where the middle of it goes
BIKES = [(0.55, 'e8603a', '4fae38', 158, 0.62, (92, 160)), (0.62, '8a3aa8', 'e8b020', 152, 1.0, (52, 192)), (0.72, mp.SUIT, mp.FAIRING, 140, 2.95, (214, 236))]
def drawn(job, fine=int(os.environ.get('FINE', 3))):
    lean, suit, fairing, yaw, scale, (x, y) = job
    return render([p.turned(turn(y=yaw, about=(0, 0, 20))) for p in coming(lean, suit, fairing)], W, H, x, y, scale=scale, pitch=14, close=140, fine=fine)

# --- the rest
def mixed(*stops):
    """[(line, colour)] to a colour for each line."""
    x, c = zip(*stops); c = np.array([C(v) for v in c]); return np.stack([np.interp(np.arange(H), x, c[:, k]) for k in range(3)], 1)
def scene():
    a = np.zeros((H, W), int); y, x = np.mgrid[0:H, 0:W]; rng = np.random.default_rng(1986)
    # lines of speed, from where the road comes from
    angle = np.arctan2(y - HORIZON, x - VANISH); far = np.hypot(y - HORIZON, x - VANISH)
    for _ in range(46):
        at, wide, first = -rng.uniform(0.02, np.pi - 0.02), rng.uniform(0.004, 0.016), rng.uniform(60, 190); a[(np.abs(angle - at) < wide * np.clip((far - first) / 90, 0, 1)) & (y < HORIZON)] = LINES
    sun = np.hypot(x - 128, (y - 92)) < 46; cut = (y > 92) & ((y - 92) % 8 >= 8 - (y - 92) // 9); a[sun & ~cut & (y < HORIZON)] = FACE
    # the places, along the horizon
    im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); g = HORIZON
    for px, top, half in ((8, 74, 40), (44, 88, 30), (-14, 86, 34)):                                                                                           # snow on the mountains
        d.polygon([(px - half, g), (px, top), (px + half, g)], FAR); d.polygon([(px - 9, top + 9 * (g - top) // half), (px, top), (px + 9, top + 9 * (g - top) // half), (px + 4, top + 10), (px, top + 15), (px - 4, top + 9)], LIGHT)
    for px, top in ((84, 97), (104, 106)): d.polygon([(px - (g - top) * 1.1, g), (px, top), (px + (g - top) * 1.1, g)], NEAR); d.polygon([(px, top), (px + (g - top) * 1.1, g), (px + 5, g)], FAR)          # pyramids
    for px in (138, 178):                                                                                                                                        # a bridge
        d.rectangle((px, 82, px + 3, g), NEAR); d.rectangle((px + 7, 82, px + 10, g), NEAR); [d.rectangle((px, t, px + 10, t + 2), NEAR) for t in (84, 98)]
    d.rectangle((118, 113, 206, 115), NEAR)
    for k in range(119, 206):
        m = (k - 163.5) / 20 if 143 < k < 184 else (abs(k - 163.5) - 20) / 26; t = 112 - 28 * (m * m if 143 < k < 184 else (1 - m) ** 2 if m < 1 else 0); d.point((k, t), NEAR); k % 5 or d.line((k, t, k, 113), NEAR)
    for px, wide, top in ((208, 14, 88), (222, 10, 72), (232, 16, 94), (249, 12, 80), (262, 15, 98), (276, 9, 84), (286, 18, 96)):                                    # the city at night
        d.rectangle((px, top, px + wide - 2, g), NEAR); [d.point((q, r), LIGHT) for q in range(px + 2, px + wide - 3, 3) for r in range(top + 3, g - 3, 4) if rng.random() < 0.55]
    d.line((226, 60, 226, 72), NEAR)
    d.polygon([(290, g), (306, 90), (312, 90), (330, g)], FAR); d.polygon([(306, 90), (309, 96), (312, 90)], SPARK)                                                     # a volcano
    a = np.array(im).astype(int)
    # the road, round a bend; from here on t is 0 at the horizon and 1 at the bottom
    t = (y - HORIZON + 0.5) / (H - HORIZON); z = 1 / np.maximum(t, 1e-3); centre = VANISH + 74 * t + 13 * np.minimum(z, 9) * (t < 1) * np.clip(t * 6, 0, 1) - 13; half = 212 * t; off = (x - centre) / np.maximum(half, 1e-3); ground = y >= HORIZON
    step = np.floor(z * 5.2).astype(int) % 4; road = ground & (np.abs(off) < 1); a[road] = ROAD
    kerb = ground & (np.abs(off) >= 1) & (np.abs(off) < 1.16); a[kerb] = KERB + step[kerb]
    dash = road & ((np.abs(off - 0.34) < 0.018) | (np.abs(off + 0.34) < 0.018)); a[dash] = DASH + step[dash]
    for _ in range(60):                                                                                                                                         # streaks on the tarmac
        o, first, long = rng.uniform(-0.95, 0.95), rng.uniform(0.16, 0.85), rng.uniform(0.05, 0.22); m = road & (np.abs(off - o) < 0.004) & (t > first) & (t < first + long); a[m] = DASH + rng.integers(4)
    return a

def logo(a):
    """The words of the game's logo, large."""
    panel.LOGO_WIDE = 300
    if panel.LOGO_NOW == 'red': words = [(panel.word('INTO THE', 24, 5.4, {'I': 5.4, 'N': 19, 'T': 17, 'O': 19, ' ': 6, 'H': 19, 'E': 16}, 2.8), 10, 5), (panel.word('RED', 44, 11.5, dict(R=36, E=32, D=37), 4.5), 24, 32)]
    elif panel.LOGO_NOW == 'slop': words = [(panel.word('XMAS AI SLOP', 26, 4.8, {'X': 17, 'M': 20, 'A': 16, 'S': 15, ' ': 5, 'I': 4.8, 'L': 13, 'O': 16, 'P': 15.5}, 3), 8, 5), (panel.word('RACER', 40, 9.6, dict(R=34, A=34, C=30, E=30), 4), 20, 33)]
    else: words = [(panel.word('[REDACTED]', 26, 4.6, {'[': 8, ']': 8, 'R': 16, 'E': 14, 'D': 16, 'A': 16, 'C': 14, 'T': 15}, 3.4), 8, 5), (panel.word('RACER', 36, 8.6, dict(R=28, A=28, C=25, E=25), 3.6), 20, 33)]
    for w, x, y in words:
        w = w[:, :W - x]; part = a[y:y + len(w), x:x + w.shape[1]]; solid = w > 0; shade = np.zeros_like(solid); shade[2:, 2:] = solid[:-2, :-2]; part[shade] = EDGE; part[solid] = np.array([0, FACE, EDGE, LIGHT])[w[solid]]
    if panel.LOGO_NOW == 'redacted': small(a, 'XMAS LEFTOVERS SLOP', 12, 74, 1)
def small(a, text, x, y, size=1):
    for ch in text:
        face = np.pad(panel.letter(ch) == 1, 1).repeat(size, 0).repeat(size, 1); edge = np.zeros_like(face)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): edge |= np.roll(face, (dy, dx), (0, 1))
        part = a[y - size:y - size + len(face), x - size:x - size + face.shape[1]]; part[edge & (part != LIGHT)] = EDGE; part[face] = LIGHT; x += 5 * size

BAR = (16, 243, 24)                             # the bar: column, line, cells of 8 pixels. loading.s lights one after another, from EDGE to FACE: that is one bit
def main(preview=None):
    with Pool() as pool: bikes = pool.map(drawn, BIKES, 1)
    bikes = [(np.clip(rgb ** 0.8 * 1.08, 0, 1), solid, tag) for rgb, solid, tag in bikes]; frames, palette = quantise(bikes, 15); a = scene(); logo(a); y, x = np.mgrid[0:H, 0:W]; rng = np.random.default_rng(7)
    for (lean, _, _, _, scale, (cx, cy)), img in zip(BIKES, frames):
        a[(((x - cx + 6 * scale) / (30 * scale)) ** 2 + ((y - cy + 1) / (4.2 * scale)) ** 2 < 1) & (y >= HORIZON)] = EDGE; a[img > 0] = img[img > 0]          # with a shadow
    for _ in range(90):                                                                                                                                      # sparks from his knee
        r = rng.random() ** 1.5; q = rng.uniform(-0.75, 0.12); px, py = 142 - 70 * r, 226 + 62 * r * q; n = rng.integers(2, 6)
        for k in range(n):
            u, v = int(px - k), int(py + k * q)
            if 0 <= u < W and 0 <= v < H and not 1 <= a[v, u] <= 15: a[v, u] = SPARK if k < n - 1 else LIGHT
    bx, by, cells = BAR; a[by - 2:by + 9, bx - 3:bx + cells * 8 + 2] = LIGHT; a[by - 1:by + 8, bx - 2:bx + cells * 8 + 1] = EDGE; small(a, 'LOADING', bx - 2, by - 11)
    sky = mixed((0, '180830'), (40, '481058'), (78, 'a82058'), (104, 'f06838'), (121, 'ffc860'), (122, '2c4830'), (150, '205028'), (255, '103018'))
    road = mixed((0, '000000'), (121, '000000'), (122, 'b08070'), (150, '705c68'), (255, '383848')); lines = np.clip(sky * 0.72 + 0.28, 0, 1)
    face = mixed((0, 'fff8c0'), (5, 'fff8c0'), (17, 'ffb000'), (18, 'a04800'), (30, 'ffe050'), (33, 'ffd0c0'), (50, 'f02818'), (51, '800808'), (69, 'ff4838'), (70, 'fff0a0'), (92, 'ffd048'), (122, 'f83020'), (255, 'f83020'))
    # three bits less than it could be: the hardware has 4 bits for each colour. What falls between two is spread over the lines
    order = np.array([0.4, 0.6]); four = lambda c: np.clip(np.floor(c * 15 + order[np.arange(H) % 2][:, None]), 0, 15).astype(int); table = {i: [int(r << 8 | g << 4 | b) for r, g, b in four(c)] for i, c in ((0, sky), (ROAD, road), (LINES, lines), (FACE, face))}
    fixed = {**{k: int(palette[k], 16) for k in range(1, 16)}, KERB: 0xe22, KERB + 1: 0xe22, KERB + 2: 0xeee, KERB + 3: 0xeee, DASH: 0xfe8, DASH + 1: 0xca8, DASH + 2: 0x656, DASH + 3: 0x656, FAR: 0x636, NEAR: 0x214, LIGHT: 0xffd, EDGE: 0x104, SPARK: 0xfb2}
    out = Image.fromarray(a.astype(np.uint8), 'P'); rgb = lambda v: (np.array([v >> 8, v >> 4 & 15, v & 15]) * 17).tolist(); out.putpalette(sum((rgb(table[k][128] if k in table else fixed[k]) for k in range(32)), []) + [0] * (768 - 96)); out.save(os.path.join(HERE, 'assets/loading.png'))
    json.dump({'fixed': {str(k): v for k, v in fixed.items()}, 'lines': {str(k): v for k, v in table.items()}, 'bar': BAR, 'turns': [[KERB, 4], [DASH, 4]], 'flicker': SPARK}, open(os.path.join(HERE, 'assets/loading.json'), 'w'))
    if preview:
        look = np.zeros((H, W, 3), np.uint8)
        for k in range(32): m = a == k; look[m] = np.array([rgb(v) for v in table[k]])[np.nonzero(m)[0]] if k in table else rgb(fixed[k])
        Image.fromarray(look).resize((W * 3, H * 3), 0).save(preview)

if __name__ == '__main__': main(*sys.argv[1:2])
