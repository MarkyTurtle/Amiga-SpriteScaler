#!/usr/bin/env python3
"""make_placeholder_art.py outdir: draw the three placeholder masters (rock, tree, tower) as 16-colour PNGs.

Only needed to change the placeholders. Real art is any indexed PNG using the same 16 colours, 0 = transparent.
"""
import sys, os
import numpy as np
from PIL import Image
PAL = ['000','111','333','555','777','999','bbb','421','642','863','021','142','264','4a4','fd6','fff']
rng = np.random.default_rng(1989)

def noise(h, w, cell):
    g = rng.random((h // cell + 2, w // cell + 2))
    y, x = np.mgrid[0:h, 0:w] / cell
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi
    fy, fx = fy*fy*(3-2*fy), fx*fx*(3-2*fx)
    return (g[yi,xi]*(1-fx)+g[yi,xi+1]*fx)*(1-fy)+(g[yi+1,xi]*(1-fx)+g[yi+1,xi+1]*fx)*fy

def outline(img):
    s = img > 0; p = np.pad(s, 1)
    inner = p[:-2,1:-1] & p[2:,1:-1] & p[1:-1,:-2] & p[1:-1,2:]
    img[s & ~inner] = 1
    return img

def shade(value, colours):
    return np.array(colours)[np.clip((value * len(colours)).astype(int), 0, len(colours) - 1)]

def rock(w=96, h=64):
    y, x = np.mgrid[0:h, 0:w]
    top = h*0.95*(1 - np.abs((np.arange(w) - w*0.45) / (w*0.56))**2.4) * (0.75 + 0.35*noise(1, w, 13)[0])
    solid = (h - y) <= top[None, :]
    facets = noise(h, w, 14)
    light = 0.62 - 0.55*(x/w) + 0.35*(1 - y/h) + 0.6*(facets - 0.5) + 0.12*(noise(h, w, 3) - 0.5)
    return outline(np.where(solid, shade(light, [2,3,4,5,6]), 0))

def tree(w=64, h=96):
    y, x = np.mgrid[0:h, 0:w]
    img = np.zeros((h, w), int)
    trunk = (np.abs(x - w/2) < 4 + (y > h-5)*3) & (y > h*0.6)
    img[trunk] = shade(1 - (x - w/2 + 7)/14, [7,8,9])[trunk]
    n = noise(h, w, 7)
    crown = np.zeros((h, w), bool); light = np.zeros((h, w))
    for cx, cy, r in [(32,24,22),(17,42,16),(47,42,16),(32,48,21)]:
        d = np.hypot(x-cx, y-cy)
        on = d < r*(0.86 + 0.28*n)
        crown |= on; light = np.where(on, 0.62 - (x-cx + y-cy)/(3.2*r), light)
    light = light + 0.7*(noise(h, w, 4) - 0.5)
    img[crown] = shade(light, [10,11,12,13])[crown]
    return outline(img)

def tower(w=48, h=96):
    y, x = np.mgrid[0:h, 0:w]
    body = (y >= 12) & (x >= 4) & (x < w-4)
    parapet = (y < 18) & ((y >= 7) | ((x // 8) % 2 == 0))
    s = body | parapet
    light = 0.95 - 0.8*x/w + 0.25*(noise(h, w, 5) - 0.5)
    img = np.where(s, shade(light, [2,3,4,5,6]), 0)
    row = y // 6; mortar = (y % 6 == 0) | ((x + (row % 2)*6) % 12 == 0)
    img[s & mortar] = np.maximum(img[s & mortar] - 1, 2)
    for wy in (28, 50):
        for wx in (14, 28):
            img[wy-1:wy+11, wx-1:wx+7] = 1; img[wy:wy+10, wx:wx+6] = 14
    img[74:96, 17:31] = 1; img[76:96, 19:29] = 7
    return outline(img)

if __name__ == '__main__':
    out = sys.argv[1]
    flat = [int(c, 16)*17 for rgb in PAL for c in rgb]
    for name, fn in (('rock', rock), ('tree', tree), ('tower', tower)):
        im = Image.fromarray(fn().astype(np.uint8), 'P'); im.putpalette(flat + [0]*(768-48))
        im.save(os.path.join(out, name + '.png'))
        print(name, im.size)
