#!/usr/bin/env python3
"""make_map.py: the map of the race, for make_stages.py. Run it to see it: make_map.py out.png

It is a tree: the first stage at the top, and from each place two roads down to the next row. A small picture of each place is made from its horizon, colours and scenery.
The map fills the screen, with 5 bitplanes, and each row of the tree has 22 colours of its own. A sprite rides along it: map.s.

What is in the file, all longs: MAP_COPPER etc. in stages.i say where. The copper list starts with 13 pointers, 5 to planes and 8 to sprites, as distances from the start of the file."""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../engine/tools'))
W, H, PLANES, TALL, WIDE = 320, 256, 5, 24, 46
FIXED = {0: 0x012, 1: 0xeef, 2: 0x567, 3: 0xfd2}                   # the ground, letters, roads, the way taken
OWN = [c for c in range(4, 32) if c not in (17, 18, 19, 21, 22, 23)]    # (those are the bike's)
BIKE = 22                                       # lines
ROW, FIRST = 38, 13                             # from one row of the tree to the next, and the first picture's line

def small_font():
    from make_panel import LETTERS; return LETTERS
def write(img, text, x, y, c=1):
    font = small_font(); x -= len(text) * 5 // 2
    for ch in text:
        if ch in font:
            for j, line in enumerate(font[ch].split()):
                for i, dot in enumerate(line):
                    if dot == '#': img[y + j, x + i] = c
        x += 5

def view(stage, ms, mf):
    """A small picture of a place, in full colour."""
    picture, c = ms.colours(stage); sky, back, road = (np.array(v).ravel() for v in c[1:]); rgb = lambda v: np.array([v >> 8, v >> 4 & 15, v & 15], float) * 17; w, h = 200, 112; out = np.zeros((h, w, 3)); line = 52
    first = mf.HORIZON - mf.BACKDROP_LINES - mf.FLOOR_FIRST; shift = {'fuji': 90, 'horn': 60, 'dusk': 60, 'sea': 0, 'pyramids': 60, 'thames': 140, 'volcanoes': 40, 'skyline': 0, 'rome': 30, 'agra': 120, 'canyon': 40}.get(stage['backdrop'], 30)
    for y in range(line):
        i = first + mf.BACKDROP_LINES - line + y; out[y] = rgb(int(sky[i])); k = y - line + mf.BACKDROP_LINES
        if k >= 0: row = picture[k][np.arange(shift, shift + w) % 512]; out[y][row > 0] = np.array([rgb(int(back[k * 3 + v])) for v in range(3)])[row[row > 0] - 1]
    for y in range(line, h):
        near = min(mf.FAR_ROWS + 2, (y - line) * 2 // 3 + 3); band = (y - line) // 7 % 2; g, k, t = (rgb(int(road[near * 8 + band * 4 + v])) for v in (0, 1, 2)); out[y] = g; half = (y - line) * 0.95 + 2; x = np.abs(np.arange(w) - w / 2); out[y][x < half * 1.12] = k; out[y][x < half] = t
    seen = []
    for name, _ in stage['scenery'] + stage['scenery2']:
        if name not in seen: seen.append(name)
    big = [n for n in seen if n not in ('streetlamp', 'lamp', 'bendsign', 'mailbox', 'scooter', 'jars', 'oleander', 'araf', 'stonelantern', 'rock', 'icerock')]; pal = [np.array([int(d, 16) for d in v]) * 17 for v in ms.PALETTES[stage['palette']]]
    for name, x, y, k in ((big[1], 34, 84, 0.72), (big[2 % len(big)], 164, 80, 0.66), (big[0], 22, 106, 0.95), (big[-1], 178, 106, 0.95)):
        a = np.array(Image.open(ms.picture_of(name))); hh, ww = int(a.shape[0] * k), int(a.shape[1] * k); a = a[(np.arange(hh) / k).astype(int)][:, (np.arange(ww) / k).astype(int)]
        for j in range(hh):
            for i in range(ww):
                yy, xx = y - hh + j, x - ww // 2 + i
                if a[j, i] and 0 <= yy < h and 0 <= xx < w: out[yy, xx] = pal[a[j, i]]
    return np.array(Image.fromarray(out.clip(0, 255).astype(np.uint8)).resize((WIDE - 2, TALL - 2), Image.LANCZOS))

def bike():
    """Two sprites of three colours, one over the other."""
    sheet = Image.open(os.path.join(HERE, 'assets/player.png')); pal = np.array(sheet.getpalette()[:48]).reshape(16, 3); a = np.array(sheet)[:, 4 * 48:5 * 48]; rows, cols = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0)); a = a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    im = Image.fromarray(np.dstack([pal[a], (a > 0) * 255]).astype(np.uint8), 'RGBA').resize((16, BIKE), Image.BOX); v = np.array(im); solid = v[..., 3] > 110
    shades = np.array([[0x11, 0x11, 0x33], [0x33, 0x66, 0xdd], [0xff, 0xff, 0xff], [0xdd, 0x44, 0x33], [0x88, 0x88, 0x99], [0x44, 0x44, 0x55]]); q = np.where(solid, ((v[..., None, :3].astype(int) - shades) ** 2).sum(-1).argmin(-1) + 1, 0)
    s = np.pad(q > 0, 1); edge = (q > 0) & ~(s[2:, 1:-1] & s[:-2, 1:-1] & s[1:-1, 2:] & s[1:-1, :-2]); q[edge] = 3          # a pale edge, to stand out
    words = lambda t: b''.join(struct.pack('>2H', *(sum(int(b) << 15 - i for i, b in enumerate(line >> p & 1)) for p in (0, 1))) for line in t)
    lower, upper = np.where((q > 0) & (q < 4), q, 0), np.where(q > 3, q - 3, 0); return [bytes(4) + words(t) + bytes(4) for t in (upper, lower)], [shades[3:], shades[:3]]

def make(ms, mf, tree, names, final, hidden):
    img = np.zeros((H, W), np.uint8); draw_on = Image.fromarray(img); d = ImageDraw.Draw(draw_on); at = {}; rows = len(tree)
    for r, row in enumerate(tree):
        for k, place in enumerate(row): at[place] = (W // 2 + round((k - r / 2) * 53), FIRST + ROW * r)
    end = (W // 2, FIRST + ROW * rows + 3);
    def road(a, b):
        """As map_ride in map.s goes along it, dot by dot: so its line covers this one."""
        dx, dy = b[0] - a[0], b[1] - a[1]; n = max(abs(dx) // 2, dy); sx, sy = (int(v * 256 / n) for v in (dx, dy))
        for i in range(1, n + 1): x, y = a[0] + (sx * i >> 8), a[1] + (sy * i >> 8); d.rectangle((x - 1, y, x + 1, y + 2), 2)
    for r, row in enumerate(tree):
        for k, place in enumerate(row):
            x, y = at[place]; below = [at[tree[r + 1][k + j]] for j in (0, 1)] if r + 1 < rows else [(end[0], end[1])]
            for b in below: road((x, y + TALL + 8), (b[0], b[1]))
    img = np.array(draw_on); palettes = []
    for r, row in enumerate(tree):
        views = np.concatenate([view(ms.STAGES[p], ms, mf) for p in row], 1); q = Image.fromarray(views).quantize(len(OWN), Image.MEDIANCUT, dither=Image.NONE); index = np.array(q); pal = np.array(q.getpalette()[:3 * len(OWN)] + [0] * 66)[:66].reshape(-1, 3); word = [int(round(c[0] / 17)) << 8 | int(round(c[1] / 17)) << 4 | int(round(c[2] / 17)) for c in pal]; palettes.append(word)
        for k, place in enumerate(row):
            x, y = at[place]; x -= WIDE // 2; img[y:y + TALL, x:x + WIDE] = 1; img[y + 1:y + TALL - 1, x + 1:x + WIDE - 1] = np.array(OWN)[index[:, k * (WIDE - 2):(k + 1) * (WIDE - 2)]]
            t = names[place]; w = len(t) * 5 + 3; y += TALL; img[y:y + 8, at[place][0] - w // 2 - 1:at[place][0] + w // 2 + 1] = 0; write(img, t, at[place][0], y + 1)
    x, y = end; c = (np.arange(7)[:, None] // 3 + np.arange(60) // 4) % 2; img[y:y + 7, x - 30:x + 30] = c; write(img, 'ROUTE MAP', W // 2, 3)
    for k in range(len(hidden)): at[hidden[k]] = (x + (-104, 104, 48)[k], y); mark = np.array([[c == '#' for c in line] for line in ('.###.', '#...#', '..##.', '.....', '..#..')]); img[y:y + 5, at[hidden[k]][0] + (-12, 8, 8)[k]:][:, :5][mark] = 2      # what else is there? They are not named
    points = [(0, 0, 0)] * (final + 1 + len(ms.STAGES))
    for p, (x, y) in at.items(): points[p] = (x, y, y if p in hidden else y + TALL + 8)
    points[final] = (end[0], end[1], end[1]); points = points[:len(ms.STAGES)]
    # the file: distances first
    sprites, shades = bike(); move = lambda r, v: struct.pack('>2H', r, v); word = lambda c: int(c[0]) // 17 << 8 | int(c[1]) // 17 << 4 | int(c[2]) // 17
    planes = b''.join(np.packbits(img[y] >> p & 1).tobytes() for y in range(H) for p in range(PLANES)); nodes = b''.join(struct.pack('>4h', *p, 0) for p in points)
    length = 13 * 8 + 4 * 40 + sum(4 + 4 * len(OWN) for _ in tree) + 60; at_nodes = 0; at_copper = len(nodes); at_sprites = at_copper + (length + 3 & ~3); at_planes = at_sprites + sum(map(len, sprites)) + 4
    places = [at_planes + W // 8 * p for p in range(PLANES)] + [at_sprites, at_sprites + len(sprites[0]) + len(sprites[1])] + [at_sprites + len(sprites[0]), at_sprites + len(sprites[0]) + len(sprites[1])] + [at_sprites + len(sprites[0]) + len(sprites[1])] * 4
    copper = b''.join(move(r, v >> 16) + move(r + 2, v & 65535) for r, v in zip([0xe0 + 4 * p for p in range(PLANES)] + [0x120 + 4 * s for s in range(8)], places))
    for r, v in ((0x100, 0x5200), (0x102, 0), (0x104, 0x24), (0x92, 0x38), (0x94, 0xd0), (0x108, W // 8 * (PLANES - 1)), (0x10a, W // 8 * (PLANES - 1))): copper += move(r, v)
    for c, v in FIXED.items(): copper += move(0x180 + 2 * c, v)
    for s in (0, 1):
        for i in range(3): copper += move(0x180 + 2 * (17 + 4 * s + i), word(shades[s][i]))
    past = False
    for r, pal in enumerate(palettes):
        line = 0x2c + FIRST + ROW * r - 2
        if line > 255 and not past: copper += struct.pack('>2H', 0xffdf, 0xfffe); past = True
        copper += struct.pack('>2H', (line & 255) << 8 | 1, 0xfffe) + b''.join(move(0x180 + 2 * c, v) for c, v in zip(OWN, pal))
    copper += struct.pack('>2H', 0xffff, 0xfffe); assert len(copper) <= length, len(copper)
    data = nodes + copper.ljust(at_sprites - at_copper, b'\0') + b''.join(sprites) + bytes(4) + planes; assert len(data) == at_planes + W // 8 * PLANES * H
    equs = '\n'.join('%s\tequ\t%d' % v for v in (('MAP_COPPER', at_copper), ('MAP_BIKE', at_sprites), ('MAP_SPRITE', len(sprites[0])), ('MAP_PLANES', at_planes), ('MAP_LINES', BIKE), ('MAP_LINE', W // 8 * PLANES), ('MAP_BYTES', len(data))))
    return data, equs, (img, palettes, shades)

def show(path):
    import make_stages as ms, make_floor as mf
    data, equs, (img, palettes, shades) = make(ms, mf, ms.TREE, ms.NAMES, ms.FINAL, ms.HIDDEN); out = np.zeros((H, W, 3), np.uint8); rgb = lambda v: [(v >> 8) * 17, (v >> 4 & 15) * 17, (v & 15) * 17]
    for y in range(H):
        r = min(len(palettes) - 1, max(0, (y - FIRST + 2) // ROW)); pal = np.zeros((32, 3), np.uint8)
        for c, v in list(FIXED.items()) + list(zip(OWN, palettes[r])): pal[c] = rgb(v)
        out[y] = pal[img[y]]
    Image.fromarray(out).resize((W * 3, H * 3), 0).save(path); print(len(data), 'bytes'); print(equs)
if __name__ == '__main__': os.environ.setdefault('HORIZON', '120'); os.environ.setdefault('ROAD_HEIGHT', '80'); show(sys.argv[1])
