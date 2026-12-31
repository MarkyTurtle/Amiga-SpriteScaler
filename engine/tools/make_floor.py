#!/usr/bin/env python3
"""make_floor.py builddir backdrop floor...: the road and the checkerboard, drawn once in perspective, and their colours.

  <floor>.gfx         the backdrop, an empty row, then rows far to near, ROW_W pixels wide. Road: a pair for each distance, for
                      even and odd bands, in two planes, interleaved. Checkerboard: one, in one plane. Each is at the
                      scale of one line below the horizon, seen on the flat from CAMERA_HEIGHT
In floor.i:
  floor_columns       for each bitmap column that can be at the left of the screen: BPLCON1 and byte offset
  floor_counts        for each hill, how many lines show each row: see engine/src/floor.s
  floor_brows         for each hill, the first line with floor, a number that gives the distance of the brow, the first row that shows, and the first line with a near one
  backdrop_colours    for each of its lines, colours 9, 10 and 11
  sky_colours         for each line from FLOOR_FIRST that can be sky
  <floor>_floor       the structure in engine/src/engine.i
  <floor>_rows        for each row, its distance and its address in the bitmap
  <floor>_colours     for each far row, and once for all the near ones, colours. Road: 0, 9, 10, 11 for even bands,
                      then the same for odd ones. Checkerboard: 0 and 11 for each of 8 bands,
                      and at the end the shade half way between
  checker_stages      where the colours of each stage are, and STAGES, how many there are
floor_gfx.i includes the bitmaps, for chip memory.
Bands are BAND deep. They blend together, and into the haze, towards the horizon, where they would only flicker.
"""
import os, sys
import numpy as np
import make_backdrop

# as in engine/src/engine.i
HORIZON, ROAD_HEIGHT = (int(os.environ.get(name) or usual) for name, usual in (('HORIZON', 100), ('ROAD_HEIGHT', 90)))       # from game.cfg, if it has them
MAX_HORIZON, CAMERA_HEIGHT, Z_NEAR, FLOOR_FIRST, CLIMB_TOP = 130, 130, 256, 41, HORIZON - 30
BACKDROP_LINES, BACKDROP_WRAP = 48, 512
LINES, ROWS = 256 - FLOOR_FIRST, 260 - HORIZON; assert (ROWS - 36) % 4 == 0
HILL_MIN, HILL_MAX, HILL_STEP = -224, 608, 4
# The shapes a hill can have. The horizon goes up with the steepness of a climb, but with the root of that of a brow, so these are not evenly spaced: from one to the next it moves a line
HILLS = list(range(HILL_MIN, -136, 8)) + list(range(-136, 0, 4)) + [0] + list(range(8, 60, 4)) + list(range(60, 100, 8)) + [int(round((n / 2) ** 2 / 4)) * 4 for n in range(20, 50)]; HILLS = sorted({min(h, HILL_MAX) for h in HILLS} | {HILL_MAX})
MAP_ABOVE = MAX_HORIZON - FLOOR_FIRST               # a map starts this many lines above the horizon
MAP = MAP_ABOVE + 256 - HORIZON
LOWEST_HORIZON, LOWEST_CHECKER = 90, 128
CHECKER_ROWS = -(-(256 - LOWEST_HORIZON) * CAMERA_HEIGHT // LOWEST_CHECKER) + 1
FARTHEST_ROW = 4                                    # rows further away than this are lost in the haze
ROW_W = 1024
FAR_ROWS = 36                                       # as in engine/src/engine.i
BAND = 128                                          # depth of a band
STRIP = 64                                          # width of a strip of the checkerboard
ROAD_HALF, KERB, LANES, LANE_HALF = 125, 20, (-41, 41), 3.5
ROAD_CENTRE = ROW_W // 2                            # bitmap column of the middle of the road
CHECK_ORIGIN = 176                                  # bitmap column of the edge of a strip
HAZE = 0xbcb
SKY = [(41, 0x269), (54, 0x37a), (64, 0x48b), (70, 0x59b), (82, 0x8ac), (92, 0xabc), (100, HAZE)]
Z_MAX = 4096                                        # further than this, distance stops counting
BESIDE = 160                                        # see column
FAR_SAFE, MOST_ASIDE, SHARPEST = 12, 320, 6400       # as there: from this row on the road never gets out of sight, however far to the side the camera is and however sharp the bend
FAR_ASIDE = 66                                      # as in engine/src/engine.i: half of the widest far row's road, or more
COLUMN_MIN, COLUMN_MAX = -350, 1060                 # the furthest bend and camera_x can move the road

def scale(line, height=CAMERA_HEIGHT): return (line + 0.5) / height
def depth(line, height=CAMERA_HEIGHT): return min(Z_MAX, round(Z_NEAR / scale(line, height)))

def road_row(line, odd):
    """1 red kerb, 2 tarmac, 3 white. Even bands have red kerbs and the lane lines, odd ones white kerbs and none."""
    x = (np.arange(ROW_W) + 0.5 - ROAD_CENTRE) / scale(line, ROAD_HEIGHT)
    row = np.where(abs(x) < ROAD_HALF, 2, np.where(abs(x) < ROAD_HALF + KERB, 3 if odd else 1, 0))
    if not odd:
        for lane in LANES: row[abs(x - lane) < LANE_HALF] = 3
    return row

def checker_row(line, _):
    """0 and 3: both planes use the same data, a row apart, so only one is stored."""
    if STRIP * scale(line) < 2: return np.zeros(ROW_W, int)
    return (np.floor((np.arange(ROW_W) + 0.5 - CHECK_ORIGIN) / scale(line) / STRIP).astype(int) & 1) * 3

NARROW = 512                                        # the far rows are stored this wide: the road takes up little of them
def far_pair(even, odd):
    """The two rows of a far distance, in the place of one: the even one's first plane, the odd one's, and then the same for the second plane, so that the planes are as far apart as anywhere.
    To the side of one is the other, or a neighbour, and floor.s takes care not to look so far."""
    rows = [row[(ROW_W - NARROW) // 2:(ROW_W + NARROW) // 2] for row in (even, odd)]; assert sum((r != 0).sum() for r in rows) == (even != 0).sum() + (odd != 0).sum()
    planes = [[np.packbits((r >> p) & 1 == 1).tobytes() for r in rows] for p in (0, 1)]; return b''.join(planes[0] + planes[1])

def pack(row, planes): return b''.join(np.packbits((row >> p) & 1 == 1).tobytes() for p in range(planes))

def rgb(c): return np.array([c >> 8, c >> 4 & 15, c & 15], float)
def word(v): r, g, b = np.clip(np.floor(np.asarray(v) + 0.5 + 1e-9), 0, 15).astype(int); return r << 8 | g << 4 | b
HAZE_LINES = 22                                     # the road is lost in it at the horizon, and clear from this line on
def fade(line, c, other):
    """Colours that alternate blend together with distance, then into the haze."""
    contrast = np.clip((line - 12) / 24, 0, 1); haze = np.clip(1 - line / HAZE_LINES, 0, 1)
    return word((((rgb(c) + rgb(other)) + (rgb(c) - rgb(other)) * contrast) / 2) * (1 - haze) + rgb(HAZE) * haze)

GRASS, RED, WHITE = (0x4a2, 0x392), 0xc22, 0xeee
TARMAC, LANE = (0x777, 0x666), 0xeee                # LANE: the colour of the lane lines. None: there are none
def road_colours(line):
    """Colours 0, 9, 10, 11 for even bands, then for odd ones."""
    lane = fade(line, TARMAC[0] if LANE is None else LANE, TARMAC[0] if LANE is not None else TARMAC[1])
    return [c for band in (0, 1) for c in (fade(line, GRASS[band], GRASS[1 - band]), fade(line, RED, WHITE),
                                           fade(line, TARMAC[band], TARMAC[1 - band]), fade(line, WHITE, RED) if band else lane)]

# The checkerboard of each stage: up to 8 pairs of shades (dark, light), used by one band after another, then again from
# the first. There must be 1, 2, 4 or 8 pairs. Strips of dark and light run all the way to the horizon; the bands across them
# differ in how strong the two shades are
CHECKER_STAGES = [
    [(0x8b7, 0xbea), (0x9c8, 0xad9)],               # greens
    [(0xc95, 0xfd9), (0xda6, 0xeb7)],               # sands
    [(0x68b, 0xace), (0x79c, 0x9bd)],               # blues
    [(0x96b, 0xcae), (0xa7c, 0xb9d)],               # purples
]
def checker_middle(stage):
    return word(sum(rgb(c) for pair in CHECKER_STAGES[stage] for c in pair) / (2 * len(CHECKER_STAGES[stage])))

def checker_colours(line, stage=0):
    """Colours 0 and 11 for each of 8 bands. With distance they all go to one shade, or the far bands would flicker."""
    pairs = CHECKER_STAGES[stage]; assert len(pairs) in (1, 2, 4, 8)
    middle = sum(rgb(c) for pair in pairs for c in pair) / (2 * len(pairs))
    contrast = np.clip((line - 3) / 12, 0, 1); haze = np.clip(1 - line / 8, 0, 1)
    shade = lambda c: word((middle + (rgb(c) - middle) * contrast) * (1 - haze) + rgb(HAZE) * haze)
    out = []
    for band in range(8):
        out += [shade(c) for c in pairs[band % len(pairs)]]
    return out

#          row           colours          left, wrap, road, planes, rows
FLOORS = {'road': (road_row, road_colours, ROAD_CENTRE - 160, -1, 1, 2, ROWS),
          'checker': (checker_row, checker_colours, CHECK_ORIGIN - 160, 2 * STRIP - 1, 0, 1, CHECKER_ROWS)}

def column(x):
    """Fetching starts a word early; the picture is delayed to put column x at the left of the screen.
    It may go BESIDE past either side of the picture. What is fetched from there belongs to the rows before and after, whose ends are
    grass too, down to the widest one."""
    x = min(max(x, 1 - BESIDE), ROW_W - 320 + BESIDE)
    delay = -x & 15
    return delay << 4, (x + delay) // 16 * 2

def hill_map(hill):
    """For each line of a map, the row to show, or None for sky. Line d shows the nearest u with u + hill / u = d."""
    out = []
    for i in range(MAP):
        d = i - MAP_ABOVE + 0.5
        inside = d * d - 4 * hill
        u = (d + np.sqrt(inside)) / 2 if inside >= 0 else -1
        seen = u >= FARTHEST_ROW and i >= MAP_ABOVE - (HORIZON - CLIMB_TOP)
        out.append(min(ROWS - 1, int(u)) if seen else None)
    return out

def sky(line):
    """SKY is for a horizon at line 100."""
    line = FLOOR_FIRST + (line - FLOOR_FIRST) * (100 - FLOOR_FIRST) / (HORIZON - FLOOR_FIRST)
    x, c = zip(*SKY); c = np.array([rgb(v) for v in c])
    return word([np.interp(line, x, c[:, k]) for k in range(3)])

def main(build, backdrop, *names):
    picture, shades = make_backdrop.BACKDROPS[backdrop](BACKDROP_WRAP, BACKDROP_LINES, rgb(HAZE))
    picture = np.tile(picture, (1, ROW_W // BACKDROP_WRAP))
    strip = b''.join(pack(row, 2) for row in picture) + bytes(512)
    out = ['; made by engine/tools/make_floor.py: do not edit', '',
           'FLOOR_BAND_BIT\tequ\t%d' % int(np.log2(BAND)), 'COLUMN_MIN\tequ\t%d' % COLUMN_MIN, 'COLUMN_MAX\tequ\t%d' % COLUMN_MAX,
           '',
           'floor_columns:'] + ['\tdc.w\t%d,%d' % column(x) for x in range(COLUMN_MIN, COLUMN_MAX + 1)]
    brows = []; groups = [(1, 1, 1, 1)]; out += ['', 'floor_counts:\t\t; for each hill: how many lines show each far row, and then for four near rows at a time which of floor_groups that is']
    for hill in HILLS:
        m = hill_map(hill); first = m.index(next(r for r in m if r is not None)); shown = m[first:]
        assert None not in shown and shown == sorted(shown)
        shown = shown[:LINES - (first - (MAX_HORIZON - HORIZON))]; first_near = next(i for i, r in enumerate(shown) if r >= FAR_ROWS)          # down to the last line of the screen
        brows.append('\tdc.w\t%d,%d,%d,%d' % (first, round(4096 / np.sqrt(hill)) if hill > 0 else 0, shown[0], first + first_near)); assert shown[0] < FAR_ROWS
        counts = [shown.count(r) for r in range(ROWS)]; near = [tuple(counts[r:r + 4]) for r in range(FAR_ROWS, ROWS, 4)]; groups += [g for g in dict.fromkeys(near) if g not in groups]
        out.append('\tdc.b\t%s\t; hill %d' % (','.join(map(str, counts[:FAR_ROWS] + [groups.index(g) for g in near])), hill))
    assert len(groups) <= 256, 'too many kinds of four rows'
    out += ['\teven', 'FLOOR_COUNTS\tequ\t%d\t\t; bytes for each hill' % (FAR_ROWS + (ROWS - FAR_ROWS) // 4), 'FLAT_HILL\tequ\t%d' % HILLS.index(0), 'floor_groups:\t\t; the first is one line for each'] + ['\tdc.b\t%d,%d,%d,%d' % g for g in groups]
    nearest = lambda h: min(range(len(HILLS)), key=lambda k: abs(HILLS[k] - h)); picks = [nearest(h) for h in range(HILL_MIN, HILL_MAX + 1, HILL_STEP)]
    out += ['floor_hills:\t\t; how steep each is'] + ['\tdc.w\t%d' % h for h in HILLS] + ['hill_numbers:\t\t; which one for every HILL_STEP'] + ['\tdc.b\t' + ','.join(map(str, picks[i:i + 16])) for i in range(0, len(picks), 16)] + ['\teven']
    out += ['', 'floor_brows:'] + brows
    out += ['', 'sky_colours:'] + ['\tdc.w\t$%03x' % sky(FLOOR_FIRST + i) for i in range(LINES)]
    out += ['', 'backdrop_colours:'] + ['\tdc.w\t' + ','.join('$%03x' % word(c) for c in line) for line in shades]
    gfx = []
    for name in names:
        row, colours, left, wrap, road, planes, rows = FLOORS[name]
        size = ROW_W // 8 * planes; pair = 1 + road; step = size * pair
        # (the checkerboard's second plane reads the row after, so it needs one more)
        first = FARTHEST_ROW if road else 0         # the road's furthest rows are never shown
        far = FAR_ROWS if road else 0
        data = strip + b''.join(far_pair(row(i, 0), row(i, 1)) for i in range(first, far)) + b''.join(pack(row(i, o), planes) for i in range(max(first, far), rows + 1 - road) for o in range(pair))
        if road: widest = max(np.flatnonzero(row(far - 1, o))[-1] for o in (0, 1)); assert widest <= ROW_W // 2 + FAR_ASIDE, 'the far rows are too wide'; assert all(MOST_ASIDE * scale(i, ROAD_HEIGHT) + SHARPEST * depth(i, ROAD_HEIGHT) / 65536 < 160 + FAR_ASIDE for i in range(FAR_SAFE, far)), 'FAR_SAFE is too small'
        place = lambda i: len(strip) + (max(0, i - first) * step if i >= first and not road else max(0, i - first) * 2 * NARROW // 4 - (ROW_W - NARROW) // 16 if i < far else (far - first) * 2 * NARROW // 4 + (i - far) * step)
        open(os.path.join(build, name + '.gfx'), 'wb').write(data)
        # near rows need one line; from low down, the last far line of a checkerboard is up to two rows beyond the far ones
        table = [colours(i) for i in range(FAR_ROWS + 3)]
        assert table[FAR_ROWS] == table[-1] == colours(rows) and (not road or all(c[1] == c[5] for c in table))
        out += ['', name + '_floor:', '\tdc.l\t%s_gfx,%s_rows,%s_colours,%d' % (name, name, name, ROW_W // 8),
                '\tdc.w\t%d,%d,%d' % (left, wrap, road), '\teven', '', name + '_rows:']
        out += ['\tdc.w\t%d,%d' % (depth(i, ROAD_HEIGHT if road else CAMERA_HEIGHT), place(i) & 0xffff) for i in range(rows + 1)]
        out += ['', name + '_colours:'] + ['\tdc.w\t' + ','.join('$%03x' % c for c in t) for t in table]
        if not road:
            out.append('\tdc.w\t$%03x' % checker_middle(0))
            for stage in range(1, len(CHECKER_STAGES)):
                out += ['', 'checker_colours_%d:' % stage]
                out += ['\tdc.w\t' + ','.join('$%03x' % c for c in checker_colours(i, stage)) for i in range(FAR_ROWS + 3)]
                out.append('\tdc.w\t$%03x' % checker_middle(stage))
            out += ['', 'STAGES\tequ\t%d' % len(CHECKER_STAGES), 'checker_stages:', '\tdc.l\tchecker_colours']
            out += ['\tdc.l\tchecker_colours_%d' % stage for stage in range(1, len(CHECKER_STAGES))]
        gfx.append('%s_gfx:\tincbin\t"%s.gfx"' % (name, name))
        print('%-6s floor %d bytes' % (name, len(data)))
    open(os.path.join(build, 'floor.i'), 'w').write('\n'.join(out) + '\n')
    open(os.path.join(build, 'floor_gfx.i'), 'w').write('\n'.join(gfx) + '\n')

if __name__ == '__main__':
    if os.environ.get('FIRST_STAGE'):               # a game with stages starts in the colours of its first
        sys.path.insert(0, os.environ['FIRST_STAGE']); from make_stages import STAGES
        HAZE, SKY, GRASS, (RED, WHITE), TARMAC, LANE, sys.argv[2] = (STAGES[0][k] for k in ('haze', 'sky', 'grass', 'kerb', 'tarmac', 'lane', 'backdrop'))
    main(*sys.argv[1:])
