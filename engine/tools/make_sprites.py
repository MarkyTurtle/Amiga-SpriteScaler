#!/usr/bin/env python3
"""make_sprites.py builddir player.png: the player's frames, as hardware sprites.

The PNG has the frames side by side, each 48 wide, in 16 colours, 0 transparent. player.json beside it gives each frame's anchor:
the column, from the left, that is put at the player's position. It can also
name more palettes, by the colours that differ: "palettes": {"brake": {"15": "f33"}}. Each frame becomes six sprites, in three attached pairs, one
pair after another from the left: for each line two words, then two words of 0 to end it. Empty lines at the top of a frame are left out, but for up to two: the lines and
the end together are a multiple of 3, for code that copies them. In player.i:
  PLAYER_LINES, PLAYER_FRAMES, PLAYER_FRAME (bytes, of a whole frame)
  player_shape      for each frame: a long, where it starts; its lines, the last of which is always the frame's last; and the bytes of each sprite
  player_anchors    a word for each frame
  player_palette    colours 17 to 31, and player_palette_<name> for any others
"""
import json, os, sys
import numpy as np
from PIL import Image

WIDE = 48

def convert(frame):
    """48 pixels x n lines to bytes."""
    n = len(frame); out = b''
    for pair in range(3):
        part = frame[:, pair * 16:pair * 16 + 16]
        words = [np.packbits((part >> p) & 1 == 1, axis=1) for p in range(4)]
        for sprite in (0, 2): out += np.hstack([words[sprite], words[sprite + 1]]).tobytes() + bytes(4)
    return out

def load(path):
    im = Image.open(path); assert im.mode == 'P', path + ': must be an indexed PNG'
    a = np.array(im); assert a.shape[1] % WIDE == 0 and a.max() < 16, path
    frames = [a[:, x:x + WIDE] for x in range(0, a.shape[1], WIDE)]
    info = json.load(open(os.path.splitext(path)[0] + '.json')); anchors = info['anchor']; assert len(anchors) == len(frames)
    p = im.getpalette()[:48]
    palettes = {'': [(p[i] // 17 << 8) | (p[i+1] // 17 << 4) | p[i+2] // 17 for i in range(0, 48, 3)]}
    for name, changes in info.get('palettes', {}).items():
        palettes['_' + name] = [int(changes[str(i)], 16) if str(i) in changes else c for i, c in enumerate(palettes[''])]
    return frames, anchors, palettes

def main(build, path):
    frames, anchors, palettes = load(path)
    lines = [next(n for n in range(max(1, len(f) - int(np.flatnonzero(f.any(1))[0])), len(f) + 1) if n % 3 == 2) for f in frames]
    data = [convert(f[len(f) - n:]) for f, n in zip(frames, lines)]; starts = np.cumsum([0] + [len(d) for d in data])
    open(os.path.join(build, 'player.spr'), 'wb').write(b''.join(data))
    open(os.path.join(build, 'player.i'), 'w').write('\n'.join([
        '; made by engine/tools/make_sprites.py: do not edit', '', 'PLAYER_LINES\tequ\t%d' % len(frames[0]),
        'PLAYER_FRAMES\tequ\t%d' % len(frames), 'PLAYER_FRAME\tequ\t%d' % len(convert(frames[0])),
        'player_anchors:', '\tdc.w\t' + ','.join(map(str, anchors)),
        'player_shape:', *('\tdc.l\t%d\n\tdc.w\t%d,%d' % (s, n, (n + 1) * 4) for s, n in zip(starts, lines)),
        *('player_palette%s:\n\tdc.w\t%s' % (name, ','.join('$%03x' % c for c in colours[1:])) for name, colours in palettes.items()), '']))
    print('player %d frames of %d x %d, %d bytes' % (len(frames), WIDE, len(frames[0]), sum(map(len, data))))

if __name__ == '__main__': main(*sys.argv[1:3])
