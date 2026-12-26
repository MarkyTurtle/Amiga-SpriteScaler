#!/usr/bin/env python3
"""make_ladder.py assetsdir builddir: prescale every master and write the tables the 68000 code draws from.

For each image in IMAGES:
  build/<name>.gfx   for each size, the interleaved 4-plane image and then its mask (one mask row per plane row,
                     so that a single blit draws all four planes)
In build/tables.i:
  <name>_ladder      one LADDER_ENTRY (see src/scaler.i) for each size, largest first
  depth_table        for each depth step: byte offset of the ladder entry to use, and the perspective multiplier
  palette            the 16 colours
Each size is STEPS_PER_OCTAVE-th of a halving smaller than the last. Every image has the same number of sizes.
"""
import os, sys
import numpy as np
from PIL import Image

IMAGES = ['rock', 'tree', 'tower']
PLANES = 4
STEPS_PER_OCTAVE = 8
OCTAVES = 3
STEPS = STEPS_PER_OCTAVE * OCTAVES + 1
Z_NEAR, Z_FAR, Z_SHIFT = 256, 2048, 3       # size 0 is drawn at Z_NEAR, the smallest at Z_FAR
ENTRY_SIZE = 32

def scale(src, w, h):
    """Commonest colour under each destination pixel; transparent if at least 5/8 of it is (less than that keeps thin parts
    such as tree trunks at small sizes)."""
    H, W = src.shape
    if (w, h) == (W, H): return src.copy()
    N = 4
    ys = ((np.arange(h*N) + 0.5) * H / (h*N)).astype(int)
    xs = ((np.arange(w*N) + 0.5) * W / (w*N)).astype(int)
    big = src[ys][:, xs].reshape(h, N, w, N).transpose(0, 2, 1, 3).reshape(h, w, N*N)
    count = np.stack([(big == c).sum(2) for c in range(16)], 2)
    clear = count[:, :, 0] * 8 >= 5*N*N
    count[:, :, 0] = 0
    return np.where(clear, 0, count.argmax(2)).astype(np.uint8)

def solid_rect(mask):
    """Largest fully opaque rectangle (x, y, w, h): what the culler may treat as hiding things behind."""
    best = (0, 0, 0, 0); area = 0
    heights = np.zeros(mask.shape[1] + 1, int)
    for y, row in enumerate(mask):
        heights[:-1] = np.where(row, heights[:-1] + 1, 0)
        stack = []
        for x, hh in enumerate(heights):
            start = x
            while stack and stack[-1][1] >= hh:
                start, h0 = stack.pop()
                if h0 * (x - start) > area:
                    area = int(h0 * (x - start)); best = (start, int(y - h0 + 1), int(x - start), int(h0))
            stack.append((start, hh))
    return best

def words_of(bits):
    """bool array h x w to big-endian words, padded on the right to a word."""
    h, w = bits.shape
    pad = np.zeros((h, (w + 15) // 16 * 16), bool); pad[:, :w] = bits
    return np.packbits(pad, axis=1)

def convert(img):
    planes = np.stack([words_of((img >> p) & 1 == 1) for p in range(PLANES)], 1)
    mask = np.repeat(words_of(img != 0)[:, None], PLANES, 1)
    return planes.tobytes(), mask.tobytes()

def load(path):
    im = Image.open(path)
    assert im.mode == 'P', path + ': must be an indexed PNG'
    a = np.array(im)
    assert a.max() < 16, path + ': uses colours above 15'
    return a, im.getpalette()[:48]

def ladder(master):
    H, W = master.shape
    for i in range(STEPS):
        k = 2 ** (-i / STEPS_PER_OCTAVE)
        yield scale(master, max(1, round(W*k)), max(1, round(H*k)))

def main(assets, build):
    out = ['; made by tools/make_ladder.py: do not edit', '',
           'STEPS\t\tequ\t%d' % STEPS, 'Z_NEAR\t\tequ\t%d' % Z_NEAR, 'Z_FAR\t\tequ\t%d' % Z_FAR,
           'Z_SHIFT\t\tequ\t%d' % Z_SHIFT, '']
    palette = None; total = 0
    for name in IMAGES:
        master, pal = load(os.path.join(assets, name + '.png'))
        assert palette in (None, pal), name + ': palette differs from the other images'
        palette = pal
        assert master.shape[0] <= 255 and master.shape[1] <= 304, name + ': too big for one blit'
        data = b''; rows = []
        for img in ladder(master):
            h, w = img.shape
            planes, mask = convert(img)
            at = len(data); data += planes + mask; words = (w + 15) // 16
            rows.append('\tdc.l\t%s_gfx+%d,%s_gfx+%d\n\tdc.w\t%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,0,0' % (
                (name, at, name, at + len(planes), words, h, w // 2, h, words*2*PLANES, w) + solid_rect(img != 0)))
        open(os.path.join(build, name + '.gfx'), 'wb').write(data)
        out += [name + '_ladder:'] + rows + ['']
        total += len(data)
        print('%-6s %3dx%-3d %2d sizes %6d bytes' % (name, master.shape[1], master.shape[0], STEPS, len(data)))
    out += ['; ladder entry offset, 32768*Z_NEAR/z', 'depth_table:']
    for z in range(Z_NEAR, Z_FAR, 1 << Z_SHIFT):
        step = min(STEPS - 1, max(0, round(STEPS_PER_OCTAVE * np.log2(z / Z_NEAR))))
        out.append('\tdc.w\t%d,%d' % (step * ENTRY_SIZE, min(32767, round(32768 * Z_NEAR / z))))
    rgb = [(palette[i]//17 << 8) | (palette[i+1]//17 << 4) | palette[i+2]//17 for i in range(0, 48, 3)]
    out += ['', 'palette:', '\tdc.w\t' + ','.join('$%03x' % c for c in rgb), '']
    open(os.path.join(build, 'tables.i'), 'w').write('\n'.join(out))
    print('total chip memory for images: %d bytes' % total)

if __name__ == '__main__': main(*sys.argv[1:3])
