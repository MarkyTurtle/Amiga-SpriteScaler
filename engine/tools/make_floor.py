#!/usr/bin/env python3
"""make_floor.py builddir floor...: the road and the checkerboard, drawn once in perspective, and their colours.

  <floor>.gfx         an empty row, then ROWS pairs of rows, far to near, for even and odd bands: ROW_W pixels, one
                      or two planes, interleaved. Each is at the scale of one line below the horizon, seen on the flat from CAMERA_HEIGHT
In floor.i:
  floor_columns       for each bitmap column that can be at the left of the screen: BPLCON1 and byte offset
  floor_maps          for each hill, the row to show on each line: see engine/src/floor.s
  floor_brows         for each hill, the first line with floor, and a number that gives the distance of the brow
  sky_colours         for each line from FLOOR_FIRST that can be sky
  <floor>_floor       the structure in engine/src/engine.i
  <floor>_rows        for each row, its distance and its address in the bitmap
  <floor>_colours     for each far row, and once for all the near ones, colours 0, 9, 10, 11 for even bands, then the same for odd bands
floor_gfx.i includes the bitmaps, for chip memory.
Bands are BAND deep. They blend together, and into the haze, towards the horizon, where they would only flicker.
"""
import os, sys
import numpy as np

# as in engine/src/engine.i
HORIZON, MAX_HORIZON, CAMERA_HEIGHT, Z_NEAR, FLOOR_FIRST = 100, 130, 130, 256, 70
LINES, ROWS = 256 - FLOOR_FIRST, 160
HILL_MIN, HILL_MAX, HILL_STEP = -208, 592, 16
MAP_ABOVE = MAX_HORIZON - FLOOR_FIRST               # a map starts this many lines above the horizon
MAP = MAP_ABOVE + 256 - HORIZON
FARTHEST_ROW = 4                                    # rows further away than this are lost in the haze
ROW_W = 1024
FAR_ROWS, COARSE_ROW = 36, 80                       # as in engine/src/engine.i
BAND = 128                                          # also the width of a check
ROAD_HALF, KERB, LANES, LANE_HALF = 170, 20, (-57, 57), 3.5
ROAD_CENTRE = ROW_W // 2                            # bitmap column of the middle of the road
CHECK_ORIGIN = 176                                  # bitmap column of a check boundary
HAZE = 0xbcb
SKY = [(70, 0x59b), (82, 0x8ac), (92, 0xabc), (100, HAZE)]
Z_MAX = 4096                                        # further than this, distance stops counting
COLUMN_MIN, COLUMN_MAX = -350, 1060                 # the furthest bend and camera_x can move the road

def scale(line): return (line + 0.5) / CAMERA_HEIGHT
def depth(line): return min(Z_MAX, round(Z_NEAR / scale(line)))

def road_row(line, odd):
    """1 red kerb, 2 tarmac, 3 white. Even bands have red kerbs and the lane lines, odd ones white kerbs and none."""
    x = (np.arange(ROW_W) + 0.5 - ROAD_CENTRE) / scale(line)
    row = np.where(abs(x) < ROAD_HALF, 2, np.where(abs(x) < ROAD_HALF + KERB, 3 if odd else 1, 0))
    if not odd:
        for lane in LANES: row[abs(x - lane) < LANE_HALF] = 3
    return row

def checker_row(line, odd):
    """0 and 3: both planes use the same data, so only one is stored."""
    if BAND * scale(line) < 3: return np.zeros(ROW_W, int)
    x = (np.arange(ROW_W) + 0.5 - CHECK_ORIGIN) / scale(line)
    return ((np.floor(x / BAND).astype(int) + odd) & 1) * 3

def pack(row, planes): return b''.join(np.packbits((row >> p) & 1 == 1).tobytes() for p in range(planes))

def rgb(c): return np.array([c >> 8, c >> 4 & 15, c & 15], float)
def word(v): r, g, b = np.clip(np.round(v), 0, 15).astype(int); return r << 8 | g << 4 | b
def colours(line, even, odd):
    """Colours 0, 9, 10, 11 for even bands, then for odd ones. Those that alternate blend together, then into the haze."""
    contrast = np.clip((line - 12) / 24, 0, 1); haze = np.clip(1 - line / 22, 0, 1)
    fade = lambda c, other: word((((rgb(c) + rgb(other)) + (rgb(c) - rgb(other)) * contrast) / 2) * (1 - haze) + rgb(HAZE) * haze)
    out = []
    for grass, other in ((even[0], odd), (odd[0], even)):
        c = even[1:]
        out += [fade(grass, other[0])] + [fade(v, c[2 - k] if k != 1 else v) for k, v in enumerate(c)]
    return out

#               grass  kerb   tarmac white     the grass of odd bands
ROAD    = ([0x4a2, 0xc22, 0x666, 0xeee], [0x392])
#               check  -      -      other check
CHECKER = ([0x3a5, 0x3a5, 0x3a5, 0xce8], [0x3a5])
#          row        colours  left, wrap, road, planes
FLOORS = {'road': (road_row, ROAD, ROAD_CENTRE - 160, -1, 1, 2),
          'checker': (checker_row, CHECKER, CHECK_ORIGIN - 160, 2 * BAND - 1, 0, 1)}

def column(x):
    """Fetching starts a word early; the picture is delayed to put column x at the left of the screen."""
    x = min(max(x, 1), ROW_W - 320)
    delay = -x & 15
    return delay << 4, (x + delay) // 16 * 2

def hill_map(hill):
    """For each line of a map, the row to show, or None for sky. Line d shows the nearest u with u + hill / u = d."""
    out = []
    for i in range(MAP):
        d = i - MAP_ABOVE + 0.5
        inside = d * d - 4 * hill
        u = (d + np.sqrt(inside)) / 2 if inside >= 0 else -1
        seen = u >= FARTHEST_ROW and i >= MAP_ABOVE - (HORIZON - FLOOR_FIRST)
        out.append(min(ROWS - 1, int(u)) if seen else None)
    return out

def sky(line):
    x, c = zip(*SKY); c = np.array([rgb(v) for v in c])
    return word([np.interp(line, x, c[:, k]) for k in range(3)])

def main(build, *names):
    out = ['; made by engine/tools/make_floor.py: do not edit', '',
           'FLOOR_BAND_BIT\tequ\t%d' % int(np.log2(BAND)), 'COLUMN_MIN\tequ\t%d' % COLUMN_MIN,
           'FLOOR_MAP\tequ\t%d' % MAP, '',
           'floor_columns:'] + ['\tdc.w\t%d,%d' % column(x) for x in range(COLUMN_MIN, COLUMN_MAX + 1)]
    brows = []; out += ['', 'floor_maps:\t\t; row * 8, from %d lines above the horizon' % MAP_ABOVE]
    for hill in range(HILL_MIN, HILL_MAX + 1, HILL_STEP):
        m = hill_map(hill); first = m.index(next(r for r in m if r is not None))
        assert None not in m[first:]
        brows.append('\tdc.w\t%d,%d' % (first, round(4096 / np.sqrt(hill)) if hill > 0 else 0))
        out.append('\tdc.w\t%s\t; hill %d' % (','.join(str((r or 0) * 8) for r in m), hill))
    out += ['', 'floor_brows:'] + brows
    out += ['', 'sky_colours:'] + ['\tdc.w\t$%03x' % sky(FLOOR_FIRST + i) for i in range(LINES)]
    gfx = []
    for name in names:
        row, (even, odd), left, wrap, road, planes = FLOORS[name]
        size = ROW_W // 8 * planes
        data = bytes(2 * size) + b''.join(pack(row(i, o), planes) for i in range(ROWS) for o in (0, 1))
        open(os.path.join(build, name + '.gfx'), 'wb').write(data)
        table = [colours(i, even, odd) for i in range(FAR_ROWS + 1)]
        assert all(c[1:4] == c[5:] for c in table) and table[-1] == colours(ROWS, even, odd)
        out += ['', name + '_floor:', '\tdc.l\t%s_gfx,%s_rows,%s_colours,%d' % (name, name, name, size // 2 if planes == 2 else 0),
                '\tdc.w\t%d,%d,%d' % (left, wrap, road), '\teven', '', name + '_rows:']
        out += ['\tdc.w\t%d,%d' % (depth(i), (i + 1) * 2 * size & 0xffff) for i in range(ROWS)]
        out += ['', name + '_colours:'] + ['\tdc.w\t' + ','.join('$%03x' % c for c in t) for t in table]
        gfx.append('%s_gfx:\tincbin\t"%s.gfx"' % (name, name))
        print('%-6s floor %d bytes' % (name, len(data)))
    open(os.path.join(build, 'floor.i'), 'w').write('\n'.join(out) + '\n')
    open(os.path.join(build, 'floor_gfx.i'), 'w').write('\n'.join(gfx) + '\n')

if __name__ == '__main__': main(*sys.argv[1:])
