#!/usr/bin/env python3
"""make_floor.py builddir floor...: the road and the checkerboard, drawn once in perspective, and their colours.

  <floor>.gfx         one bitmap row for each screen line from the horizon down: ROW_W pixels, two planes,
                      interleaved. Each row is already at the right scale for its line
In floor.i:
  floor_z             distance of the ground on each line
  floor_columns       for each bitmap column that can be at the left of the screen: BPLCON1 and byte offset
  <floor>_floor       the structure in engine/src/engine.i
  <floor>_colours     for each line, colours 0, 9, 11 for even bands, then the same for odd bands
  <floor>_fixed       for each line, colour 10
floor_gfx.i includes the bitmaps, for chip memory.
Bands are BAND deep. They blend together, and into the haze, towards the horizon, where they would only flicker.
"""
import os, sys
import numpy as np

HORIZON, CAMERA_HEIGHT, Z_NEAR = 100, 130, 256      # as in engine/src/engine.i
LINES = 256 - HORIZON
ROW_W, PLANES = 1024, 2
BAND = 128                                          # also the width of a check
ROAD_HALF, KERB, LANES, LANE_HALF = 170, 20, (-57, 57), 3.5
ROAD_CENTRE = ROW_W // 2                            # bitmap column of the middle of the road
CHECK_ORIGIN = 176                                  # bitmap column of a check boundary
HAZE = 0xab9
Z_MAX = 4096                                        # further than this, the road runs straight
COLUMN_MIN, COLUMN_MAX = -350, 1060                 # the furthest bend and camera_x can move the road

def scale(line): return (line + 0.5) / CAMERA_HEIGHT
def depth(line): return min(Z_MAX, round(Z_NEAR / scale(line)))

def road_row(line):
    x = np.abs((np.arange(ROW_W) + 0.5 - ROAD_CENTRE) / scale(line))
    row = np.where(x < ROAD_HALF, 2, np.where(x < ROAD_HALF + KERB, 1, 0))
    signed = (np.arange(ROW_W) + 0.5 - ROAD_CENTRE) / scale(line)
    for lane in LANES: row[np.abs(signed - lane) < LANE_HALF] = 3
    return row

def checker_row(line):
    if BAND * scale(line) < 3: return np.zeros(ROW_W, int)
    x = (np.arange(ROW_W) + 0.5 - CHECK_ORIGIN) / scale(line)
    return (np.floor(x / BAND).astype(int) & 1)

def pack(row): return b''.join(np.packbits((row >> p) & 1 == 1).tobytes() for p in range(PLANES))

def rgb(c): return np.array([c >> 8, c >> 4 & 15, c & 15], float)
def word(v): r, g, b = np.clip(np.round(v), 0, 15).astype(int); return r << 8 | g << 4 | b
def colours(line, even, odd):
    contrast = np.clip((line - 12) / 24, 0, 1); haze = np.clip(1 - line / 22, 0, 1)
    out = []
    for a, b in ((even, odd), (odd, even)):
        for ca, cb in zip(a, b):
            mid = (rgb(ca) + rgb(cb)) / 2
            out.append(word((mid + (rgb(ca) - mid) * contrast) * (1 - haze) + rgb(HAZE) * haze))
    return out

#               grass   kerb   tarmac line
ROAD    = ([0x4a2, 0xc22, 0x666, 0xeee], [0x392, 0xeee, 0x666, 0x666])
#               check   other check
CHECKER = ([0x3a5, 0xce8, 0x000, 0x000], [0xce8, 0x3a5, 0x000, 0x000])

FLOORS = {'road': (road_row, ROAD, ROAD_CENTRE - 160, -1, 1),
          'checker': (checker_row, CHECKER, CHECK_ORIGIN - 160, 2 * BAND - 1, 0)}

def column(x):
    """Fetching starts a word early; the picture is delayed to put column x at the left of the screen."""
    x = min(max(x, 1), ROW_W - 320)
    delay = -x & 15
    return delay << 4, (x + delay) // 16 * 2

def main(build, *names):
    out = ['; made by engine/tools/make_floor.py: do not edit', '',
           'FLOOR_BAND_BIT\tequ\t%d' % int(np.log2(BAND)), 'COLUMN_MIN\tequ\t%d' % COLUMN_MIN, '',
           'floor_z:'] + ['\tdc.w\t%d' % depth(i) for i in range(LINES)]
    out += ['', 'floor_columns:'] + ['\tdc.w\t%d,%d' % column(x) for x in range(COLUMN_MIN, COLUMN_MAX + 1)]
    gfx = []
    for name in names:
        row, (even, odd), left, wrap, bends = FLOORS[name]
        open(os.path.join(build, name + '.gfx'), 'wb').write(b''.join(pack(row(i)) for i in range(LINES)))
        table = [colours(i, even, odd) for i in range(LINES)]
        assert all(c[2] == c[6] for c in table), name + ': colour 10 must be the same in both bands'
        out += ['', name + '_floor:', '\tdc.l\t%s_gfx,%s_colours,%s_fixed' % (name, name, name),
                '\tdc.w\t%d,%d,%d' % (left, wrap, bends), '', name + '_colours:']
        out += ['\tdc.w\t' + ','.join('$%03x' % c[k] for k in (0, 1, 3, 4, 5, 7)) for c in table]
        out += ['', name + '_fixed:'] + ['\tdc.w\t$%03x' % c[2] for c in table]
        gfx.append('%s_gfx:\tincbin\t"%s.gfx"' % (name, name))
        print('%-6s floor %d bytes' % (name, LINES * ROW_W // 8 * PLANES))
    open(os.path.join(build, 'floor.i'), 'w').write('\n'.join(out) + '\n')
    open(os.path.join(build, 'floor_gfx.i'), 'w').write('\n'.join(gfx) + '\n')

if __name__ == '__main__': main(*sys.argv[1:])
