#!/usr/bin/env python3
"""make_stages.py builddir: everything that differs from stage to stage, for the racer to load while it runs.

  stage<n>.bin   what goes to SET_AREA in memory: see SET_ in stages.i, and stages.s for how it is used
  stages.i       where things are in it, and on the disk
Prints track:file for each, for build_disk.py.

Each set starts with the colours of the whole screen, and the picture on the horizon. Those are needed first, so they come before the rest. Then come the scenery patterns, and the images.
The sets are packed (pack.py), each from the start of a track up to the end of its last one.
"""
import os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools')); sys.path.insert(0, HERE)
import make_backdrop, make_floor as mf, make_ladder as ml, make_sprites as ms
from pack import pack
from make_scenery import PALETTES

TRACK, SET_SIZE, FIRST_TRACK = 5632, 15 * 5632, 30         # SET_SIZE: the memory for one. FIRST_TRACK: leaves room for the game to grow
RESIZE = {'headgear': 0.86, 'headgear2': 0.86, 'fir': 0.86, 'flag': 0.9, 'rock': 0.67, 'windmill': 0.86, 'windmill2': 0.86, 'haunted': 0.88, 'haunted2': 0.88, 'casino': 0.92, 'casino2': 0.92, 'crowd': 0.9, 'crowd2': 0.9}
SKY_COLOURS = 112                                # more than there can ever be lines of sky from FLOOR_FIRST
FADE = 4
WEATHER = {'snow', 'wales'}                      # these leave WEATHER_SIZE at the end of the memory for a set, for weather.s
WEATHER_SIZE = 12800

#       half the width of what can be hit, and the column of the image that stands at its place, if not the middle
IMAGES = {'tree': (11, None), 'tower': (22, None), 'rock': (28, None), 'windmill': (17, None), 'sheep': (30, None),
          'cactus': (12, None), 'mesa': (25, None), 'sandstone': (30, None), 'skull': (13, None), 'ufo': (32, None),
          'pine': (13, None), 'icerock': (30, None), 'cabin': (31, None), 'snowman': (13, None), 'penguins': (26, None), 'igloo': (30, None),
          'baretree': (12, None), 'tombs': (28, None), 'pumpkin': (28, None), 'haunted': (30, None), 'ghost': (16, None),
          'block': (32, None), 'lamp': (9, 12), 'neon': (22, None), 'casino': (32, None), 'slots': (21, None), 'dice': (29, None),
          'palm': (10, 34), 'parasol': (27, None), 'hut': (22, None), 'boards': (20, None), 'castle': (25, None), 'icecream': (25, None), 'crowd': (40, None),
          'cottage': (33, None), 'wall': (36, None), 'headgear': (30, None), 'araf': (22, None), 'flag': (6, 4), 'fir': (13, None)}
# these come with a second picture, <name>2, and change from one to the other and back
MOVING = ('headgear', 'windmill', 'ufo', 'haunted', 'casino', 'slots', 'crowd')

# scenery: what comes along in the first half of a stage, one after another and then again from the first, and scenery2: in the second half: (image, x). The road ends at
# ROAD_EDGE; x is for one that ends at 190, and all of it is moved in to suit
# tarmac: two shades, for every other band. lane: the colour of the lane lines, or None on a road without them
# extras: (name, picture, how). how: 'far': in every size. 'near': only in those for less than 1.4 * Z_NEAR; both without gaps between things
# that stand side by side. A number: frames that wide, in one size. 'sprites': for the hardware sprites, with a palette
ROAD_EDGE = mf.ROAD_HALF + mf.KERB
def beside(x): return x - (190 - ROAD_EDGE) * (1 if x > 0 else -1)
STAGES = [
    dict(palette='meadow', backdrop='alps', haze=0xbcb, sky=mf.SKY, top=(0x036, 0x047, 0x158), grass=mf.GRASS, kerb=(0xc22, 0xeee), tarmac=(0x777, 0x666), lane=0xeee,
         scenery=[('rock', -250), ('tree', 300), ('tree', -420), ('tower', 250), ('tree', -260), ('rock', 260), ('tower', -240), ('tree', 520), ('rock', -600), ('tree', 250), ('rock', -330), ('tree', -250), ('rock', 380)],
         scenery2=[('sheep', -260), ('windmill', 270), ('tree', -300), ('sheep', 330), ('tree', 480), ('windmill', -280), ('tree', 250), ('sheep', -420), ('tree', -250), ('sheep', 250)],
         extras=[('GANTRY_TEXT', 'gantry_start', 'near'), ('LIGHTS', 'lights', 64)]),
    dict(palette='desert', backdrop='mesas', haze=0xedb, sky=[(41, 0x48b), (56, 0x7ac), (70, 0xacc), (84, 0xdcb), (100, 0xedb)], top=(0x258, 0x369, 0x37a), grass=(0xdb7, 0xca6), kerb=(0xb42, 0xeed), tarmac=(0x876, 0x765), lane=0xfd3,
         scenery=[('cactus', -240), ('sandstone', 290), ('mesa', -430), ('cactus', 250), ('skull', -225), ('mesa', 300), ('cactus', -330), ('sandstone', -250), ('cactus', 420), ('mesa', 700), ('skull', 230), ('sandstone', -520)],
         scenery2=[('cactus', -240), ('ufo', 270), ('skull', -235), ('cactus', 300), ('mesa', -380), ('cactus', 240), ('ufo', -330), ('skull', 240), ('cactus', -280), ('mesa', 480)]),
    dict(palette='snow', backdrop='peaks', haze=0xdef, sky=[(41, 0x69c), (60, 0x8bd), (80, 0xace), (100, 0xdef)], top=(0x359, 0x46a, 0x58b), grass=(0xeff, 0xcde), kerb=(0x24a, 0xeef), tarmac=(0x99a, 0x778), lane=None,
         scenery=[('pine', -240), ('pine', 250), ('icerock', -300), ('pine', 380), ('cabin', -280), ('pine', -430), ('snowman', 232), ('pine', 300), ('pine', -240), ('icerock', 260), ('pine', -560), ('cabin', 420)],
         scenery2=[('penguins', -245), ('icerock', 300), ('igloo', 270), ('penguins', 250), ('pine', -400), ('snowman', -235), ('igloo', -300), ('penguins', 330), ('icerock', -260), ('snowman', 240), ('penguins', -480)]),
    dict(palette='twilight', backdrop='dusk', haze=0xa58, sky=[(41, 0x213), (60, 0x427), (80, 0x739), (100, 0xa58)], top=(0x102, 0x113, 0x213), grass=(0x243, 0x132), kerb=(0xe62, 0xcad), tarmac=(0x447, 0x335), lane=0xfc4,
         scenery=[('baretree', -240), ('tombs', 260), ('pumpkin', -245), ('baretree', 300), ('tombs', -300), ('baretree', 240), ('ghost', -240), ('tombs', 420), ('baretree', -380), ('pumpkin', 245)],
         scenery2=[('haunted', -290), ('pumpkin', 240), ('ghost', 260), ('pumpkin', -240), ('baretree', 330), ('ghost', -250), ('haunted', 300), ('baretree', -260), ('pumpkin', 250), ('ghost', -420)]),
    dict(palette='city', backdrop='skyline', haze=0x436, sky=[(41, 0x013), (64, 0x114), (84, 0x225), (100, 0x436)], top=(0x001, 0x002, 0x012), grass=(0x224, 0x113), kerb=(0xe39, 0xccd), tarmac=(0x446, 0x334), lane=0xccd,
         scenery=[('lamp', -222), ('block', 330), ('block', -340), ('neon', 250), ('lamp', -222), ('block', 480), ('slots', -240), ('lamp', -222), ('neon', -250), ('block', 300), ('lamp', -222), ('slots', 245)],
         scenery2=[('casino', -275), ('slots', 240), ('dice', -245), ('casino', 290), ('lamp', -222), ('dice', 250), ('slots', -240), ('casino', 330), ('lamp', -222), ('casino', -290), ('slots', 245)]),
    dict(palette='beach', backdrop='sea', haze=0xfec, sky=[(41, 0x29e), (60, 0x4be), (80, 0x7df), (100, 0xbef)], top=(0x06c, 0x17d, 0x18d), grass=(0xfd9, 0xec8), kerb=(0x0ab, 0xfff), tarmac=(0xa98, 0x987), lane=None,
         scenery=[('palm', -245), ('parasol', 260), ('castle', -260), ('palm', 250), ('parasol', -290), ('boards', 240), ('palm', -380), ('castle', 330), ('parasol', -250), ('palm', 400)],
         scenery2=[('hut', -245), ('hut', 250), ('icecream', -270), ('palm', 260), ('boards', -240), ('parasol', 290), ('hut', -300), ('icecream', 270), ('palm', -250), ('parasol', 420)]),
    dict(palette='finale', backdrop='sunset', haze=0xb65, sky=[(41, 0x114), (58, 0x325), (76, 0x735), (100, 0xc64)], top=(0x002, 0x013, 0x113), grass=(0xa76, 0x965), kerb=(0xc34, 0xfdb), tarmac=(0x656, 0x545), lane=0xfdb,
         scenery=[('crowd', -240), ('crowd', 240)], scenery2=[('crowd', -240), ('crowd', 240)],
         extras=[('GANTRY_TEXT', 'gantry_finish', 'far'), ('PODIUM', 'podium', 'far'),
                 ('PARKED', 'parked', 64), ('OFFICIAL', 'official', 34), ('BURST', 'burst', 62), ('BURST2', 'burst2', 62), ('WINNER', 'winner', 'sprites')]),
    # and one more place than there are stages, so that no race goes to all of them
    dict(palette='wales', backdrop='valleys', haze=0x9ab, sky=[(41, 0x345), (60, 0x567), (80, 0x789), (100, 0x9ab)], top=(0x223, 0x234, 0x334), grass=(0x485, 0x374), kerb=(0xc22, 0xdde), tarmac=(0x667, 0x445), lane=0xeee,
         scenery=[('wall', -260), ('sheep', 260), ('fir', -240), ('cottage', 290), ('araf', -235), ('wall', 270), ('fir', 380), ('sheep', -300), ('cottage', -420), ('fir', 245), ('wall', -260), ('flag', 235)],
         scenery2=[('headgear', -270), ('wall', 260), ('sheep', -255), ('fir', 300), ('cottage', 330), ('fir', -240), ('flag', -238), ('headgear', 420), ('wall', -270), ('sheep', 255)],
         extras=[('CONE', 'cone', 'far'), ('ROADBLOCK', 'roadblock', 'far')]),
]

def colours(stage):
    """The colours of the whole screen: 1 to 7, three at the top of the sky, the sky, the backdrop's, the road's."""
    mf.HAZE, mf.SKY, mf.GRASS, (mf.RED, mf.WHITE), mf.TARMAC, mf.LANE = (stage[k] for k in ('haze', 'sky', 'grass', 'kerb', 'tarmac', 'lane'))
    picture, shades = make_backdrop.BACKDROPS[stage['backdrop']](512, mf.BACKDROP_LINES, mf.rgb(stage['haze']))
    sky = [mf.sky(mf.FLOOR_FIRST + i) for i in range(SKY_COLOURS)]
    road = [mf.road_colours(i) for i in range(mf.FAR_ROWS + 3)]; assert all(c[1] == c[5] for c in road)
    return picture, [np.array([int(c, 16) for c in PALETTES[stage['palette']][1:]] + list(stage['top'])), np.array(sky), np.array([mf.word(c) for line in shades for c in line]), np.array(road).ravel()]

def picture_of(name):
    path = os.path.join(HERE, 'assets/stages/%s.png' % name); return path if os.path.exists(path) else os.path.join(HERE, '../../assets/%s.png' % name)
def image(name, k):
    master, _ = ml.load(picture_of(name)); k *= RESIZE.get(name, 1); wide = master.shape[1]; master = ml.scale(master, *(round(n * k) for n in master.shape[::-1])) if k < 1 else master; across = np.flatnonzero(master.any(0)); hot = IMAGES.get(name, IMAGES.get(name[:-1]))[1]                    # without its empty edges
    return master[:, across[0]:across[-1] + 1], (master.shape[1] // 2 if hot is None else round(hot * master.shape[1] / wide)) - across[0]

class Pictures:
    """Images and the LADDER_ENTRYs for them. Addresses in the entries are from the start of the set."""
    def __init__(self): self.gfx, self.entries, self.count, self.parts = b'', [], 0, []
    def add(self, img, hotx, hoty):
        h, w = img.shape; planes, mask = ml.convert(img); at = len(self.gfx); self.gfx += planes + mask
        return (at, at + len(planes), (w + 15) // 16, h, hotx, hoty, (w + 15) // 16 * 2 * ml.PLANES, w, *ml.solid_rect(img != 0), 0, 0)
    def put(self, entry): self.entries.append(entry)
    def ladder(self, name, master, stands, how=None):
        """how: None: scenery. 'far' and 'near': see extras."""
        before = len(self.gfx); H, W = master.shape; made = {}
        for step in range(ml.STEPS):
            k = ml.SAME.get(step, step)
            if how == 'near': k = min(k, 3)
            if k not in made:
                size = 2 ** (-k / ml.STEPS_PER_OCTAVE); img = ml.scale(master, max(1, round(W * size)), max(1, round(H * size))); made[k] = self.add(img, round(stands * img.shape[1] / W), img.shape[0])
            self.put(made[k])
        self.parts.append('%s %d' % (name, len(self.gfx) - before))
    def frames(self, name, sheet_, wide):
        before = len(self.gfx)
        for img, x, y in ml.frames(sheet_, wide): self.put(self.add(img, x, y))
        self.parts.append('%s %d' % (name, len(self.gfx) - before))
    def pack(self, at_gfx): return b''.join(struct.pack('>2L12H', e[0] + at_gfx, e[1] + at_gfx, *e[2:]) for e in self.entries)

def main(build):
    looks = [colours(s) for s in STAGES]; size = len(np.concatenate(looks[0][1])) * 2
    at_colours = 20; at_picture = at_colours + size; at_rest = at_picture + 512 // 8 * 2 * mf.BACKDROP_LINES; names = []; table = []; track = FIRST_TRACK; places = []
    for n, stage in enumerate(STAGES):
        picture, new = looks[n]
        early = b''.join(c.astype('>u2').tobytes() for c in new) + b''.join(mf.pack(row, 2) for row in picture)
        for k in np.arange(1, 0.7, -0.01):          # everything beside the road a little smaller, until it fits
            used = []; pictures = Pictures(); found = []
            for i, _ in stage['scenery'] + stage['scenery2']:
                if i not in used: used += [i, i + '2'] if i in MOVING else [i]
            for i in used: master, stands = image(i, k); assert master.shape[1] <= 304; pictures.ladder(i, master, stands)
            line = lambda items: b''.join(struct.pack('>4h', beside(x), IMAGES[i][0], used.index(i), ml.STEPS * ml.ENTRY_SIZE if i in MOVING else 0) for i, x in items) + struct.pack('>4h', 0, 0, -1, 0)
            pattern, pattern2 = line(stage['scenery']), line(stage['scenery2']); sprites = b''
            for name, file, how in stage.get('extras', ()):
                if how == 'sprites':
                    a = np.array(Image.open(os.path.join(HERE, 'assets/%s.png' % file))); pal = Image.open(os.path.join(HERE, 'assets/%s.png' % file)).getpalette()
                    sprites = struct.pack('>15H', *((pal[k] // 17 << 8) | (pal[k + 1] // 17 << 4) | pal[k + 2] // 17 for k in range(3, 48, 3))) + bytes(2) + b''.join(ms.convert(a[:, x:x + ms.WIDE]) for x in range(0, a.shape[1], ms.WIDE)); continue
                found.append('%s_%d\tequ\t%d' % (name, n, len(pictures.entries) * ml.ENTRY_SIZE)); master, _ = ml.load(picture_of(file))
                if isinstance(how, int): pictures.frames(file, master, how)
                else: pictures.ladder(file, master, master.shape[1] // 2, how)
            at_entries = at_rest + len(pattern) + len(pattern2); at_sprites = at_entries + len(pictures.entries) * ml.ENTRY_SIZE; at_gfx = at_sprites + len(sprites); parts = pictures.parts
            if sprites: found.append('WINNER_AT\tequ\t%d\t\t\t; its palette and then its frames' % at_sprites)
            data = struct.pack('>4s2H3L', b'STAG', n, len(pictures.entries), at_entries, at_rest, at_rest + len(pattern)) + early + pattern + pattern2 + pictures.pack(at_gfx) + sprites + pictures.gfx
            if len(data) <= SET_SIZE - (WEATHER_SIZE if stage['palette'] in WEATHER else 512): break
        else: raise SystemExit('stage %d: too much scenery' % (n + 1))
        places += found; data += bytes(len(data) & 1); packed, margin = pack(data); packed += bytes(len(packed) & 1); tracks = -(-len(packed) // TRACK); assert SET_SIZE - len(packed) >= margin, 'stage %d cannot be unpacked where it is' % (n + 1)
        print('stage %d: %d bytes of %d, %d packed, at %d%%: %s' % (n + 1, len(data), SET_SIZE, len(packed), round(k * 100), ', '.join(parts)), file=sys.stderr)
        name = os.path.join(build, 'stage%d.bin' % n); open(name, 'wb').write(bytes(tracks * TRACK - len(packed)) + packed); names.append('%d:%s' % (track, name))
        table.append('\tdc.w\t%d,%d\n\tdc.l\tset_area+%d,set_area+%d,%d' % (track, tracks, SET_SIZE - tracks * TRACK, SET_SIZE - len(packed), len(data))); track += tracks
    open(os.path.join(build, 'stages.i'), 'w').write('''; made by games/racer/make_stages.py: do not edit
STAGES		equ	%d			; in a race. There is one set more. The last is the run to the finish, and the ceremony
SET_SIZE	equ	%d
WEATHER_SIZE	equ	%d
SET_EARLY	equ	%d			; bytes with the colours and the backdrop
SET_PLACES	macro				; for each: see stages.s
%s
	endm
; a set
	rsreset
set_name	rs.l	1			; 'STAG'
set_number	rs.w	1
set_entries	rs.w	1			; LADDER_ENTRYs, STEPS for each image,
set_ladders	rs.l	1			; and where they are, from the start of the set. The same goes for the images in them
set_pattern	rs.l	1			; the scenery of the first half: for each x, half its width, which, and how far its second picture is
set_pattern2	rs.l	1			; and of the second
set_colours	rs.b	%d			; SCREEN_COLOURS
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
; what else there is in the sets: from set_ladders of the set with the number at the end of the name
%s
''' % (len(STAGES) - 1, SET_SIZE, WEATHER_SIZE, at_rest, '\n'.join(table), size, 512 // 8 * 2 * mf.BACKDROP_LINES, FADE, SKY_COLOURS, mf.BACKDROP_LINES, mf.FAR_ROWS + 3, size, '\n'.join(places)))
    print(*names)

if __name__ == '__main__': main(sys.argv[1])
