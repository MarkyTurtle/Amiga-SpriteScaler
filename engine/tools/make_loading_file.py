#!/usr/bin/env python3
"""make_loading_file.py builddir loading.png game.bin at low: the picture that is there while a game loads, for engine/src/loading.s.

The PNG is 320 x 256 in 32 colours. The JSON beside it has the colours, as numbers of 12 bits: "fixed", and "lines", those with a colour for each line of the screen; "turns": [first, how many], colours that are turned
round; "flicker": one that sparkles; "bar": [column, line, cells]. A colour that turns or flickers cannot be one that changes from line to line. The picture goes just below game.bin,
which the boot block loads to the address at, and may not go below low.
It writes loading.lz and loading.i."""
import json, os, struct, sys
import numpy as np
from PIL import Image
from pack import pack
PLANE = 320 // 8 * 256; LEFT_BEHIND = 256       # bytes that the part of loading.s that stays may have

def copper(screen, info):
    out = [(0x1fc, 0), (0x106, 0x0c00), (0x10c, 0x0011), (0x08e, 0x2c81), (0x090, 0x2cc1), (0x092, 0x38), (0x094, 0xd0), (0x100, 0x5200), (0x102, 0), (0x104, 0), (0x108, 0), (0x10a, 0)]
    for p in range(5): at = screen + p * PLANE; out += [(0xe0 + p * 4, at >> 16), (0xe2 + p * 4, at & 0xffff)]
    turned = {first + k for first, many in info['turns'] for k in range(many)} | {info['flicker']}; lines = {int(k): v for k, v in info['lines'].items()}; now = {}
    out += [(0x180 + int(k) * 2, v) for k, v in info['fixed'].items() if int(k) not in turned]
    for y in range(256):
        new = [(k, v[y]) for k, v in lines.items() if now.get(k) != v[y]]; now.update(new); line = y + 0x2c
        if new and y: out += [(0xffdf, 0xfffe)] * (line == 256) + [((line & 255) << 8 | 1, 0xfffe)]
        out += [(0x180 + k * 2, v) for k, v in new]
    return b''.join(struct.pack('>2H', *m) for m in out + [((0x12c & 255) << 8 | 1, 0xfffe), (0x180, 0), (0xffff, 0xfffe)])

def size(png): return PLANE * 5 + len(copper(0, json.load(open(os.path.splitext(png)[0] + '.json')))) + LEFT_BEHIND

FIRST, CODE, CYLINDER = 0x600, 800, 11264       # where this is on the disk, about how long the code is, and bytes of a cylinder
def main(build, png, game, at, low):
    a = np.array(Image.open(png)); assert a.shape == (256, 320) and a.max() < 32, png; info = json.load(open(os.path.splitext(png)[0] + '.json')); screen = int(at) - size(png) & ~7; assert screen >= int(low), 'no room for the picture: %d bytes too few' % (int(low) - screen)
    data = b''.join(np.packbits((a >> p) & 1 == 1, axis=1).tobytes() for p in range(5)) + copper(screen, info); packed, _ = pack(data); open(os.path.join(build, 'loading.lz'), 'wb').write(packed + bytes(len(packed) & 1))
    start = FIRST + CODE + len(packed); first = start // CYLINDER; cylinders = (start + os.path.getsize(game)) // CYLINDER - first
    column, line, cells = info['bar']; assert column % 8 == 0
    out = ['; made by engine/tools/make_loading_file.py: do not edit'] + ['%s\tequ\t%d' % v for v in (('SCREEN', screen), ('PICTURE_SIZE', len(data)), ('LEFT_BEHIND', screen + len(data)), ('FLICKER', info['flicker']), ('FIRST_CYLINDER', first), ('CYLINDERS', max(1, cylinders)), ('BAR_CELLS', cells), ('BAR_AT', line * 40 + column // 8))]
    out += ['turning:'] + ['\tdc.w\t$%x,%d,%s' % (0x180 + f * 2, n - 1, ','.join('$%03x' % info['fixed'][str(f + k)] for k in range(n))) for f, n in info['turns']] + ['\tdc.w\t0', '']
    open(os.path.join(build, 'loading.i'), 'w').write('\n'.join(out)); print('loading picture: %d bytes packed, shown at $%x' % (len(packed), screen))

if __name__ == '__main__': main(*sys.argv[1:])
