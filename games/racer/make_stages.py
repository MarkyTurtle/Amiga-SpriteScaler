#!/usr/bin/env python3
"""make_stages.py builddir: everything that differs from stage to stage, for the racer to load while it runs.

  stage<n>.bin   what goes to SET_AREA in memory: see SET_ in stages.i, and stages.s for how it is used
  stages.i       where things are in it, and on the disk
Prints track:file for each, for build_disk.py.

Each set starts with the colours of the whole screen, in four steps from the stage before to this one, and the picture on the
horizon. Those are needed first, so they fill the first two tracks. Then come the scenery pattern, and the images in every size.
"""
import os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools')); sys.path.insert(0, HERE)
import make_backdrop, make_floor as mf, make_ladder as ml
from make_scenery import PALETTES

TRACK, SET_TRACKS, FIRST_TRACK = 5632, 15, 80
RESIZE = {'rock': 0.67, 'tree': 0.93, 'obsidian': 0.93, 'deadtree': 0.93}       # to make it all fit
SKY_COLOURS = 112                                # more than there can ever be lines of sky from FLOOR_FIRST
FADE = 4

#       half the width of what can be hit, and the column of the image that stands at its place, if not the middle
IMAGES = {'tree': (11, None), 'tower': (22, None), 'rock': (28, None), 'cactus': (12, None), 'mesa': (25, None), 'sandstone': (30, None), 'skull': (13, None),
          'pine': (13, None), 'icerock': (30, None), 'cabin': (31, None), 'snowman': (13, None), 'block': (32, None), 'lamp': (9, 12), 'neon': (22, None),
          'deadtree': (12, None), 'obsidian': (25, None), 'lavarock': (30, None), 'vent': (17, None)}

# scenery: what comes along, one after another and then again from the first: (image, x). The road ends at
# ROAD_EDGE; x is for one that ends at 190, and all of it is moved in to suit
ROAD_EDGE = mf.ROAD_HALF + mf.KERB
def beside(x): return x - (190 - ROAD_EDGE) * (1 if x > 0 else -1)
STAGES = [
    dict(palette='meadow', backdrop='alps', haze=0xbcb, sky=mf.SKY, top=(0x036, 0x047, 0x158), grass=mf.GRASS, kerb=(0xc22, 0xeee), tarmac=0x666,
         scenery=[('rock', -250), ('tree', 300), ('tree', -420), ('tower', 250), ('tree', -260), ('rock', 260), ('tower', -240), ('tree', 520), ('rock', -600), ('tree', 250), ('rock', -330), ('tree', -250), ('rock', 380)]),
    dict(palette='desert', backdrop='mesas', haze=0xedb, sky=[(41, 0x48b), (56, 0x7ac), (70, 0xacc), (84, 0xdcb), (100, 0xedb)], top=(0x258, 0x369, 0x37a), grass=(0xdb7, 0xca6), kerb=(0xb42, 0xeed), tarmac=0x765,
         scenery=[('cactus', -240), ('sandstone', 290), ('mesa', -430), ('cactus', 250), ('skull', -225), ('mesa', 300), ('cactus', -330), ('sandstone', -250), ('cactus', 420), ('mesa', 700), ('skull', 230), ('sandstone', -520)]),
    dict(palette='snow', backdrop='peaks', haze=0xdef, sky=[(41, 0x69c), (60, 0x8bd), (80, 0xace), (100, 0xdef)], top=(0x359, 0x46a, 0x58b), grass=(0xeff, 0xcde), kerb=(0x24a, 0xeef), tarmac=0x778,
         scenery=[('pine', -240), ('pine', 250), ('icerock', -300), ('pine', 380), ('cabin', -280), ('pine', -430), ('snowman', 232), ('pine', 300), ('pine', -240), ('icerock', 260), ('pine', -560), ('cabin', 420)]),
    dict(palette='city', backdrop='skyline', haze=0x436, sky=[(41, 0x013), (64, 0x114), (84, 0x225), (100, 0x436)], top=(0x001, 0x002, 0x012), grass=(0x224, 0x113), kerb=(0xe39, 0xccd), tarmac=0x445,
         scenery=[('lamp', -222), ('block', 330), ('block', -340), ('neon', 250), ('lamp', -222), ('block', 480), ('block', -300), ('lamp', -222), ('neon', -250), ('block', 300), ('lamp', -222), ('block', -470)]),
    dict(palette='volcano', backdrop='volcanoes', haze=0x942, sky=[(41, 0x301), (60, 0x511), (80, 0x722), (100, 0x942)], top=(0x100, 0x200, 0x201), grass=(0x433, 0x322), kerb=(0xf62, 0xcbb), tarmac=0x544,
         scenery=[('deadtree', -240), ('lavarock', 260), ('obsidian', -260), ('vent', 230), ('deadtree', 300), ('vent', -232), ('obsidian', 270), ('lavarock', -270), ('deadtree', -400), ('vent', 420), ('obsidian', 520), ('lavarock', -480)]),
]

def colours(stage):
    """The colours of the whole screen: 1 to 7, three at the top of the sky, the sky, the backdrop's, the road's."""
    mf.HAZE, mf.SKY, mf.GRASS, (mf.RED, mf.WHITE), mf.TARMAC = (stage[k] for k in ('haze', 'sky', 'grass', 'kerb', 'tarmac'))
    picture, shades = make_backdrop.BACKDROPS[stage['backdrop']](512, mf.BACKDROP_LINES, mf.rgb(stage['haze']))
    sky = [mf.sky(mf.FLOOR_FIRST + i) for i in range(SKY_COLOURS)]
    road = [mf.road_colours(i) for i in range(mf.FAR_ROWS + 3)]; assert all(c[1:4] == c[5:] for c in road)
    return picture, [np.array([int(c, 16) for c in PALETTES[stage['palette']][1:]] + list(stage['top'])), np.array(sky), np.array([mf.word(c) for line in shades for c in line]), np.array(road).ravel()]

def mix(a, b, t): return np.array([mf.word(mf.rgb(int(p)) * (1 - t) + mf.rgb(int(q)) * t) for p, q in zip(a, b)])
def steps(old, new):
    """The way from one to the other. The backdrop disappears into the sky, and the new one comes out of it, so that the picture can be changed in between."""
    first = mf.HORIZON - mf.FLOOR_FIRST - mf.BACKDROP_LINES; out = []
    for k in range(1, FADE + 1):
        t = k / FADE; part = [mix(a, b, t) for a, b in zip(old, new)]; behind = part[1][first:first + mf.BACKDROP_LINES].repeat(3)
        part[2] = mix(old[2], behind, t * 2) if t <= 0.5 else mix(behind, new[2], t * 2 - 1); out.append(np.concatenate(part))
    return out

def image(name):
    path = os.path.join(HERE, 'assets/stages/%s.png' % name); path = path if os.path.exists(path) else os.path.join(HERE, '../../assets/%s.png' % name)
    master, _ = ml.load(path); k = RESIZE.get(name, 1); master = ml.scale(master, *(round(n * k) for n in master.shape[::-1]))
    across = np.flatnonzero(master.any(0)); hot = IMAGES[name][1]                    # without its empty edges
    return master[:, across[0]:across[-1] + 1], (master.shape[1] // 2 if hot is None else hot) - across[0]

def main(build):
    looks = [colours(s) for s in STAGES]; size = len(np.concatenate(looks[0][1])) * 2
    at_colours = 16; at_picture = at_colours + FADE * size; at_rest = at_picture + 512 // 8 * 2 * mf.BACKDROP_LINES; assert at_rest <= 2 * TRACK
    names = []
    for n, stage in enumerate(STAGES):
        picture, new = looks[n]; old = looks[n - 1][1]
        early = b''.join(c.astype('>u2').tobytes() for c in steps(old, new)) + b''.join(mf.pack(row, 2) for row in picture)
        used = list(dict.fromkeys(i for i, _ in stage['scenery']))
        pattern = b''.join(struct.pack('>3hH', beside(x), IMAGES[i][0], used.index(i), 0) for i, x in stage['scenery']) + struct.pack('>3hH', 0, 0, -1, 0)
        at_entries = at_rest + len(pattern); gfx = b''; entries = b''; at_gfx = at_entries + len(used) * ml.STEPS * ml.ENTRY_SIZE; parts = []
        for i in used:
            master, stands = image(i); assert master.shape[1] <= 304; before = len(gfx)
            for img in ml.ladder(master):
                h, w = img.shape; planes, mask = ml.convert(img); words = (w + 15) // 16; hot = round(stands * w / master.shape[1])
                at = at_gfx + len(gfx); gfx += planes + mask
                entries += struct.pack('>2L12H', at, at + len(planes), words, h, hot, h, words * 2 * ml.PLANES, w, *ml.solid_rect(img != 0), 0, 0)
            parts.append('%s %d' % (i, len(gfx) - before))
        data = struct.pack('>4s2H2L', b'STAG', n, len(used) * ml.STEPS, at_entries, at_rest) + early + pattern + entries + gfx
        print('stage %d: %d bytes of %d: %s' % (n + 1, len(data), SET_TRACKS * TRACK, ', '.join(parts)), file=sys.stderr)
        assert len(data) <= SET_TRACKS * TRACK, 'too much scenery'
        name = os.path.join(build, 'stage%d.bin' % n); open(name, 'wb').write(data); names.append('%d:%s' % (FIRST_TRACK + n * SET_TRACKS, name))
    open(os.path.join(build, 'stages.i'), 'w').write('''; made by games/racer/make_stages.py: do not edit
STAGES		equ	%d
SET_FIRST	equ	%d			; the first set's first track. The others follow
SET_TRACKS	equ	%d
SET_SIZE	equ	SET_TRACKS*%d
SET_EARLY	equ	2			; tracks with the colours and the backdrop
; a set
	rsreset
set_name	rs.l	1			; 'STAG'
set_number	rs.w	1
set_entries	rs.w	1			; LADDER_ENTRYs, STEPS for each image,
set_ladders	rs.l	1			; and where they are, from the start of the set. The same goes for the images in them
set_pattern	rs.l	1			; the scenery: SCENE_ITEMs
set_colours	rs.b	%d*%d			; FADE_STEPS times SCREEN_COLOURS
set_picture	rs.b	%d			; the backdrop: a line of each plane in turn, 512 pixels wide
FADE_STEPS	equ	%d
; the colours of the whole screen
	rsreset
sc_palette	rs.w	7			; 1 to 7
sc_top		rs.w	3			; the top of the sky
sc_sky		rs.w	%d
sc_backdrop	rs.w	3*%d
sc_road		rs.w	8*%d
SCREEN_COLOURS	rs.b	0
	ifne	SCREEN_COLOURS-%d
	fail	"make_stages.py does not agree with itself"
	endc
''' % (len(STAGES), FIRST_TRACK, SET_TRACKS, TRACK, FADE, size, 512 // 8 * 2 * mf.BACKDROP_LINES, FADE, SKY_COLOURS, mf.BACKDROP_LINES, mf.FAR_ROWS + 3, size))
    print(*names)

if __name__ == '__main__': main(sys.argv[1])
