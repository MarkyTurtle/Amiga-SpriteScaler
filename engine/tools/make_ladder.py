#!/usr/bin/env python3
"""make_ladder.py builddir image.png...: prescale every master and write the tables the 68000 code draws from.

image.png:W is a sheet of frames W wide: things that are only drawn at full size, as overlays (engine/src/objects.s).
image.png:W+N is a sheet of frames W wide too, each in every size and N sizes larger: the master is for a distance of 2^(-N/8) * Z_NEAR,
so that the object goes on growing when it is that close.
image.png:W- is a sheet of frames without masks, to save memory: the game has to make one before it can draw a frame (see the racer's crash.s).
image.png with an alpha channel has all of its shades (tones.py), and gets its colours, those of the images before it, for each size.
image.png@ is one image in fewer sizes, as described at SHARED: about 40% of the memory.

For each image:
  <name>.gfx   for each size, the interleaved 3-plane image and then its mask (one mask row per plane row,
                     so that a single blit draws all the planes)
In tables.i (tables_gfx.i includes the pictures, for chip memory):
  <name>_ladder      one LADDER_ENTRY (see engine/src/engine.i) for each size, largest first
  <name>_frames      the same for each frame of a sheet, cut down to what is in it
  <name>_ladder      for W+N: the first frame at Z_NEAR; the larger sizes are before it, and the other frames each <name>_FRAME bytes on
  close_table        for each depth step nearer than Z_NEAR: how many bytes back the right size is, if there is one
  depth_table        for each depth step: byte offset of the ladder entry to use, and the perspective multiplier
  palette            the 8 colours; colours 8 to 15 belong to the floor
Each size is STEPS_PER_OCTAVE-th of a halving smaller than the last. Every image has the same number of sizes.
"""
import os, sys
import numpy as np
from PIL import Image
import tones

PLANES = 3
STEPS_PER_OCTAVE = 8
OCTAVES = 3
STEPS = STEPS_PER_OCTAVE * OCTAVES + 1
Z_NEAR, Z_FAR, Z_SHIFT = 256, 2048, 3       # size 0 is drawn at Z_NEAR, the smallest at Z_FAR
Z_GONE = 128                                # nearer than Z_NEAR images stay at size 0, but keep moving until here
ENTRY_SIZE = 32
# Something beside the road goes through its largest sizes in a moment, so several steps can share one: from the first of each pair up to the second
SHARED = [(0, 3), (3, 6), (6, 9), (9, 12), (12, 14), (14, 16), (16, 18), (18, 20), (20, 22), (22, 24)]
SAME = {k: a for a, b in SHARED for k in range(a, b)}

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
    assert a.max() < 8, path + ': uses colours above 7'
    return a, im.getpalette()[:24]

def ladder(master, steps=STEPS):
    H, W = master.shape
    for i in range(steps):
        k = 2 ** (-i / STEPS_PER_OCTAVE)
        yield scale(master, max(1, round(W*k)), max(1, round(H*k)))

def frames(sheet, w):
    """Each frame without its empty edges, and where the middle of the frame's lower edge is from there."""
    for x in range(0, sheet.shape[1], w):
        cell = sheet[:, x:x + w]; across, down = np.flatnonzero(cell.any(0)), np.flatnonzero(cell.any(1))
        yield cell[down[0]:down[-1] + 1, across[0]:across[-1] + 1], w // 2 - int(across[0]), len(cell) - int(down[0])

def toned_frames(rgb, kind, w):
    """The same for a sheet with all of its shades."""
    for x in range(0, kind.shape[1], w):
        cell = kind[:, x:x + w]; across, down = np.flatnonzero(cell.any(0)), np.flatnonzero(cell.any(1)); part = np.s_[down[0]:down[-1] + 1, across[0]:across[-1] + 1]
        yield (rgb[:, x:x + w][part], cell[part]), w // 2 - int(across[0]), len(cell) - int(down[0])

def toned_at(cell, k, pal):
    rgb, kind = cell; H, W = kind.shape; w, h = max(1, round(W * k)), max(1, round(H * k)); return tones.indexed(*tones.smaller(rgb, kind, w, h), pal, mixed=w * h > tones.SMALL * W * H, shared=True)

def main(build, *paths):
    out = ['; made by engine/tools/make_ladder.py: do not edit', '',
           'STEPS\t\tequ\t%d' % STEPS, 'Z_NEAR\t\tequ\t%d' % Z_NEAR, 'Z_GONE\t\tequ\t%d' % Z_GONE, 'Z_FAR\t\tequ\t%d' % Z_FAR,
           'Z_SHIFT\t\tequ\t%d' % Z_SHIFT, '']
    palette = None; total = 0; gfx = []
    for path in paths:
        shares = path.endswith('@'); path, _, wide = path.rstrip('@').partition(':'); wide, _, near = wide.partition('+'); near = int(near or 0); bare = wide.endswith('-'); wide = wide.rstrip('-')
        name = os.path.splitext(os.path.basename(path))[0]
        toned = Image.open(path).mode == 'RGBA'
        if toned: assert wide and near and palette, name; rgb, kind = tones.load(path); master, pal = kind, palette; shades = np.array(palette).reshape(8, 3) / 255
        else: master, pal = load(path)
        gfx.append('%s_gfx:\tincbin\t"%s.gfx"' % (name, name))
        assert palette in (None, pal), name + ': palette differs from the other images'
        palette = pal
        assert master.shape[0] <= 255 and (wide or master.shape[1] <= 304), name + ': too big for one blit'
        data = b''; rows = []
        if toned: images = [(i, round(x * i.shape[1] / c[1].shape[1]), round(y * i.shape[0] / c[1].shape[0])) for c, x, y in toned_frames(rgb, kind, int(wide)) for i in (toned_at(c, 2 ** (-s / STEPS_PER_OCTAVE), shades) for s in range(STEPS + near))]
        elif near: images = [(i, round(x * i.shape[1] / f.shape[1]), round(y * i.shape[0] / f.shape[0])) for f, x, y in frames(master, int(wide)) for i in ladder(f, STEPS + near)]
        elif wide: images = frames(master, int(wide))
        else: images = [(i, i.shape[1] // 2, i.shape[0]) for i in ladder(master)]
        if shares: images = [images[SAME.get(k, k)] for k in range(len(images))]
        images = list(images); drawn = {}                       # (a list, so that each keeps its id)
        for img, hotx, hoty in images:
            h, w = img.shape
            planes, mask = convert(img); words = (w + 15) // 16
            if id(img) not in drawn: drawn[id(img)] = len(data); data += planes + (b'' if bare else mask)
            at = drawn[id(img)]; assert data[at:at + len(planes)] == planes, name + ': the wrong picture'
            rows.append('\tdc.l\t%s_gfx+%d,%s_gfx+%d\n\tdc.w\t%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,0' % (
                (name, at, name, 0 if bare else at + len(planes), words, h, hotx, hoty, words*2*PLANES, w) + solid_rect(img != 0) + (near * ENTRY_SIZE,)))
        open(os.path.join(build, name + '.gfx'), 'wb').write(data)
        if near: out += ['%s_FRAME\tequ\t%d' % (name.upper(), (STEPS + near) * ENTRY_SIZE)] + rows[:near] + [name + '_ladder:'] + rows[near:] + ['']
        else: out += [name + ('_frames:' if wide else '_ladder:')] + rows + ['']
        total += len(data)
        print('%-6s %3dx%-3d %2d %s %6d bytes' % (name, master.shape[1], master.shape[0], len(rows), 'frames' if wide else 'sizes', len(data)))
    out += ['; ladder entry offset, 16384*Z_NEAR/z', 'depth_table:']
    for z in range(Z_GONE, Z_FAR, 1 << Z_SHIFT):
        step = min(STEPS - 1, max(0, round(STEPS_PER_OCTAVE * np.log2(z / Z_NEAR))))
        out.append('\tdc.w\t%d,%d' % (step * ENTRY_SIZE, min(32767, round(16384 * Z_NEAR / z))))
    out += ['', 'close_table:', '\tdc.w\t' + ','.join(str(round(STEPS_PER_OCTAVE * np.log2(Z_NEAR / z)) * ENTRY_SIZE) for z in range(Z_GONE, Z_NEAR, 1 << Z_SHIFT))]
    rgb = [(palette[i]//17 << 8) | (palette[i+1]//17 << 4) | palette[i+2]//17 for i in range(0, 24, 3)]
    out += ['', 'palette:', '\tdc.w\t' + ','.join('$%03x' % c for c in rgb), '']
    open(os.path.join(build, 'tables.i'), 'w').write('\n'.join(out))
    open(os.path.join(build, 'tables_gfx.i'), 'w').write('\n'.join(gfx) + '\n')
    print('images %d bytes' % total)

if __name__ == '__main__': main(*sys.argv[1:])
