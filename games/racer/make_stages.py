#!/usr/bin/env python3
"""make_stages.py builddir: everything that differs from stage to stage, for the racer to load while it runs.

  stage<n>.bin   what goes to SET_AREA in memory: see SET_ in stages.i, and stages.s for how it is used
  stages.i       where things are in it, and on the disk
Prints track:file for each, for build_disk.py.

Each set starts with the colours of the whole screen, and the picture on the horizon. Those are needed first, so they come before the rest. Then come the scenery patterns, and the images.
The sets are packed (pack.py), one after another: on_disk.
"""
import os, re, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../engine/tools')); sys.path.insert(0, HERE)
import make_backdrop, make_floor as mf, make_ladder as ml, make_sprites as ms, tones
from pack import pack_zx0 as pack
from make_scenery import PALETTES, SCENERY, SIDES, colour as scenery_colour
import make_places, make_worlds                  # (they add to SIDES)
from blocks import ACROSS, KITS, depth

TRACK, SET_SIZE, FIRST_TRACK = 5632, 15 * 5632 - 15616, 30; SCORES = FIRST_TRACK - 1         # SET_SIZE: the memory for one. FIRST_TRACK: leaves room for the game to grow
RESIZE = {'bigwheel': 0.85, 'helter': 0.92, 'ad_agnus': 0.9, 'ad_blitto': 0.9, 'ad_paula': 0.9, 'ad_denise': 0.9, 'headgear': 0.86, 'headgear2': 0.86, 'fir': 0.86, 'spruce': 0.86, 'flag': 0.9, 'rock': 0.67, 'windmill': 0.86, 'windmill2': 0.86, 'haunted': 0.88, 'haunted2': 0.88, 'casino': 0.84, 'casino2': 0.84, 'block': 0.94, 'crowd': 0.9, 'crowd2': 0.9, 'crowdr': 0.9, 'crowdr2': 0.9}
SKY_COLOURS = 130                                # not less than there can be lines of sky from FLOOR_FIRST, over the steepest brow: the build checks. An even number
FADE = 4
WEATHER = {'snow', 'japan', 'jungle', 'london', 'volcano', 'desert', 'twilight'}                      # these leave WEATHER_SIZE at the end of the memory for a set, for weather.s
WEATHER_SIZE = 12800
# where it rains or snows it is misty: how much. The haze reaches further down the road, and further up the sky; the hills are pale; and so is what stands beside the road, the further away the more
MIST = {'snow': 1, 'jungle': 1, 'london': 1, 'volcano': 0.8, 'twilight': 0.6}
MISTY_STEP = 12                                  # the first size of a rival that comes in the mist's colours
MIST_REACH, MIST_FROM, MIST_DEPTH = 18, 380, 1300         # lines more of the road; from how far away, and the distance over which most of what is left of a thing's own colours goes

#       half the width of what can be hit, and the column of the image that stands at its place, if not the middle
IMAGES = {'tree': (11, None), 'tower': (22, None), 'rock': (28, None), 'windmill': (17, None), 'sheep': (30, None),
          'cactus': (12, None), 'mesa': (25, None), 'sandstone': (30, None), 'skull': (13, None), 'ufo': (32, None),
          'pine': (13, None), 'icerock': (30, None), 'cabin': (31, None), 'snowman': (13, None), 'penguins': (26, None), 'igloo': (30, None),
          'baretree': (12, None), 'tombs': (28, None), 'pumpkin': (28, None), 'haunted': (30, None), 'ghost': (16, None),
          'block': (32, None), 'lamp': (9, 12), 'neon': (22, None), 'casino': (32, None), 'slots': (21, None), 'dice': (29, None),
          'palm': (10, 34), 'parasol': (27, None), 'hut': (22, None), 'boards': (20, None), 'castle': (25, None), 'icecream': (25, None), 'crowd': (40, None),
          'cottage': (33, None), 'wall': (36, None), 'headgear': (30, None), 'araf': (22, None), 'pyramid': (52, None), 'camel': (18, None), 'sphinx': (32, None), 'obelisk': (10, None), 'ruin': (32, None), 'datepalm': (10, 34), 'rorbu': (28, None), 'troll': (20, None), 'fishrack': (32, None), 'moosesign': (16, None), 'fjordpine': (13, None), 'deadtree': (12, None), 'obsidian': (25, None), 'lavarock': (28, None), 'vent': (18, None), 'geyser': (18, None), 'dragon': (32, None), 'plant': (28, None), 'kapok': (14, None), 'stonehead': (21, None), 'toucan': (26, None), 'junglepalm': (10, 34),
          'bus': (38, None), 'guard': (12, None), 'streetlamp': (6, None), 'terrace': (32, None), 'cab': (30, None), 'phonebox': (11, None), 'maple': (18, None), 'barn': (31, None), 'haystack': (28, None), 'mailbox': (9, None), 'woodfence': (36, None),
          'spruce': (13, None), 'sakura': (20, None), 'stonelantern': (12, None), 'bamboo': (22, None), 'teahouse': (34, None), 'koi': (6, 12), 'luckycat': (17, None), 'paperlamps': (24, None), 'chalet': (30, None), 'alphorn': (24, None), 'ibex': (28, None), 'cross': (13, None), 'bendsign': (16, None), 'cow': (27, None), 'flag': (6, 4), 'fir': (13, None),
          'stonepine': (10, None), 'cypress': (11, None), 'forum': (36, None), 'statue': (16, None), 'fountain': (30, None), 'casa': (34, None), 'scooter': (22, None), 'pizzeria': (24, None), 'cliff': (50, None), 'tomb': (44, None), 'oleander': (26, None), 'jars': (24, None), 'cliffr': (50, None), 'crowdr': (40, None), 'cobra': (15, None), 'tent': (38, None),
          'gondola': (36, None), 'mooring': (18, None), 'palazzo': (34, None), 'mask': (10, None), 'lion': (14, None), 'yacht': (42, None), 'hotel': (38, None), 'formula': (40, None), 'tyres': (44, None), 'grandstand': (42, None), 'junk': (34, None), 'signs': (28, None), 'tram': (36, None), 'dimsum': (30, None), 'liondance': (38, None),
          'whitehouse': (36, None), 'millgr': (20, None), 'olive': (16, None), 'donkey': (24, None), 'amphora': (20, None), 'taverna': (32, None), 'saucer': (62, None), 'windsurfer': (28, None), 'smack': (36, None), 'bigpalm': (9, None), 'palmpair': (12, None), 'surfvan': (44, None), 'tikibar': (36, None), 'flamingo': (28, None), 'catamaran': (30, None), 'cottage2': (38, None), 'poppies': (40, None), 'oak': (11, None), 'balloon': (12, None), 'crater': (36, None), 'moonrock': (30, None), 'lander': (30, None), 'moonbase': (44, None), 'dish': (16, None), 'astronaut': (14, None), 'rover': (30, None), 'diner': (42, None), 'pumps': (26, None), 'shield': (8, None), 'motel': (18, None), 'pickup': (42, None), 'watertower': (22, None),
          'gumtree': (11, None), 'termites': (20, None), 'kangaroo': (24, None), 'roosign': (8, None), 'windpump': (20, None), 'roadtrain': (62, None),
          'elephant': (24, None), 'tuktuk': (18, None), 'banyan': (14, None), 'chhatri': (28, None), 'spices': (32, None), 'peacock': (30, None), 'corn': (46, None), 'cornr': (46, None), 'carousel': (36, None), 'candyfloss': (28, None), 'balloons': (14, None)}
# these come with a second picture, <name>2, and change from one to the other and back
MOVING = ('koi', 'headgear', 'windmill', 'ufo', 'haunted', 'casino', 'slots', 'crowd', 'crowdr')

# scenery: what comes along in the first half of a stage, one after another and then again from the first, and scenery2: in the second half: (image, x). The road ends at
# ROAD_EDGE; x is for one that ends at 190, and all of it is moved in to suit
# tarmac: two shades, for every other band. lane: the colour of the lane lines, or None on a road without them
# extras: (name, picture, how). how: 'there': one of the scenery's. 'far': in every size. 'near': only in those for less than 1.4 * Z_NEAR; both without gaps between things
# that stand side by side. A number: frames that wide, in one size. 'sprites': for the hardware sprites, with a palette
ROAD_EDGE = mf.ROAD_HALF + mf.KERB
# look: other colours for a part of the stage (tunnel.s, storm.s). What it does not name stays. hide: how much of the horizon's picture is lost in them. reach: how many lines of the road the haze gets to
# water: under a bridge (bridge.s), in even and odd bands
def beside(x): return x - (190 - ROAD_EDGE) * (1 if x > 0 else -1)
# the sea beside the road: coast.s has where. What floats is only there where the sea is, and has COAST_FLOATS taken off to say so. What does not is kept on the strip between the road and the water
COASTS = {'beach': 195, 'norway': 225, 'venice': 225, 'monaco': 225, 'greece': 225}; COAST_FLOATS = 4096
FLOATS = {'catamaran', 'windsurfer', 'smack', 'flamingo', 'gondola', 'yacht', 'boat', 'longship'}
def standing(stage, name, x):
    """Where the middle of a thing is, from that of the road."""
    x = turned(name, x)
    if stage['palette'] not in COASTS: return beside(x)
    if name in FLOATS: return min(beside(-abs(x)), -290) - COAST_FLOATS
    return max(beside(x), -COASTS[stage['palette']] + 6)
def turned(name, x): return abs(x) * SIDES[name][0] if name in SIDES else x                 # what is drawn as seen from one side stays on it
STAGES = [
    dict(palette='beach', backdrop='tropics', water=(0x0ac, 0x09b), haze=0xbee, sky=[(41, 0x07d), (60, 0x2ae), (80, 0x6df), (100, 0xbef)], top=(0x04b, 0x05c, 0x06c), grass=(0xfe9, 0xfd8), kerb=(0x0ac, 0xfff), tarmac=(0x889, 0x778), lane=0xfff,
         scenery=[('bigpalm', -222), ('tikibar', 280), ('bigpalm', 226), ('windsurfer', -335), ('surfvan', 275), ('bigpalm', -222), ('parasol', 262), ('bigpalm', 226), ('parasol', 250), ('windsurfer', -520), ('bigpalm', -222), ('windsurfer', -350)],
         scenery2=[('bigpalm', 290), ('tikibar', 285), ('bigpalm', -222), ('parasol', 250), ('windsurfer', -400), ('bigpalm', 226), ('parasol', 280), ('bigpalm', 290), ('bigpalm', -222), ('surfvan', 280)],
         extras=[('GANTRY_TEXT', 'gantry_start', 'near'), ('LIGHTS', 'lights', 64)]),
    dict(palette='desert', backdrop='mesas', look=dict(palette=['432', '854', 'b86', 'eca', '564', '795', 'c64'], haze=0xc96, sky=[(41, 0xa75), (70, 0xb86), (100, 0xc96)], top=(0x964, 0x965, 0xa75), grass=(0xc96, 0xb85), kerb=(0xa53, 0xdb8), tarmac=(0x865, 0x754), lane=0xeb5, hide=0.88, reach=38), haze=0xedb, sky=[(41, 0x48b), (56, 0x7ac), (70, 0xacc), (84, 0xdcb), (100, 0xedb)], top=(0x258, 0x369, 0x37a), grass=(0xdb7, 0xca6), kerb=(0xb42, 0xeed), tarmac=(0x876, 0x765), lane=0xfd3,
         scenery=[('cactus', -240), ('sandstone', 290), ('mesa', -430), ('cactus', 250), ('skull', -225), ('mesa', 300), ('cactus', -330), ('sandstone', -250), ('cactus', 420), ('mesa', 700), ('skull', 230), ('sandstone', -520)],
         scenery2=[('cactus', -240), ('ufo', 270), ('skull', -235), ('cactus', 300), ('mesa', -380), ('cactus', 240), ('ufo', -330), ('skull', 240), ('cactus', -280), ('mesa', 480)],
         extras=[('DRIFT', 'drift', 'far')]),
    dict(palette='snow', backdrop='peaks', look=dict(palette=['112', '434', '876', 'def', '842', 'fd6', 'd43'], haze=0x112, sky=[(41, 0x545), (60, 0x434), (84, 0x223), (100, 0x112)], top=(0x434, 0x545, 0x545), grass=(0x434, 0x323), kerb=(0x742, 0xba8), tarmac=(0x555, 0x444), lane=0xdb5, hide=1, reach=42), haze=0xdef, sky=[(41, 0x69c), (60, 0x8bd), (80, 0xace), (100, 0xdef)], top=(0x359, 0x46a, 0x58b), grass=(0xeff, 0xcde), kerb=(0x24a, 0xeef), tarmac=(0x99a, 0x778), lane=None,
         scenery=[('pine', -240), ('pine', 250), ('icerock', -300), ('pine', 380), ('cabin', -280), ('pine', -430), ('snowman', 232), ('pine', 300), ('pine', -240), ('icerock', 260), ('pine', -560), ('cabin', 420)],
         scenery2=[('penguins', -245), ('icerock', 300), ('igloo', 270), ('penguins', 250), ('pine', -400), ('snowman', -235), ('igloo', -300), ('penguins', 330), ('icerock', -260), ('snowman', 240), ('penguins', -480)]),
    dict(palette='india', backdrop='agra', haze=0xfdb, sky=[(41, 0x38b), (56, 0x7ac), (72, 0xdcb), (100, 0xfca)], top=(0x147, 0x258, 0x269), grass=(0xac5, 0x9b4), kerb=(0xe63, 0xffe), tarmac=(0x877, 0x766), lane=0xffe,
         scenery=[('banyan', -260), ('tuktuk', -245), ('datepalm', 245), ('peacock', -270), ('elephant', 250), ('banyan', 280), ('cow', -260), ('chhatri', 270), ('datepalm', -245), ('banyan', 420), ('tuktuk', -240)],
         scenery2=[('peacock', -255), ('chhatri', 270), ('elephant', -250), ('datepalm', 245), ('tuktuk', -245), ('banyan', 270), ('peacock', 255), ('datepalm', -300), ('elephant', 250), ('banyan', -270)]),
    dict(palette='city', backdrop='skyline', look=dict(palette=['112', '436', '86a', 'ddf', '26a', 'fd5', 'e35'], haze=0x102, sky=[(41, 0x437), (60, 0x326), (84, 0x214), (100, 0x102)], top=(0x326, 0x437, 0x437), grass=(0x326, 0x215), kerb=(0xe39, 0xccd), tarmac=(0x446, 0x335), lane=0x4ce, hide=1, reach=42), haze=0x436, sky=[(41, 0x013), (64, 0x114), (84, 0x225), (100, 0x436)], top=(0x001, 0x002, 0x012), grass=(0x224, 0x113), kerb=(0xe39, 0xccd), tarmac=(0x446, 0x334), lane=0xccd,
         scenery=[('lamp', -222), ('block', 330), ('block', -340), ('neon', 250), ('lamp', -222), ('block', 480), ('slots', -240), ('lamp', -222), ('neon', -250), ('block', 300), ('lamp', -222), ('slots', 245)],
         scenery2=[('casino', -275), ('slots', 240), ('dice', -245), ('casino', 290), ('lamp', -222), ('dice', 250), ('slots', -240), ('casino', 330), ('lamp', -222), ('casino', -290), ('slots', 245)]),
    dict(palette='meadow', backdrop='dales', haze=0xdee, sky=[(41, 0x28d), (60, 0x5ae), (80, 0x9df), (100, 0xdef)], top=(0x05a, 0x16b, 0x17c), grass=(0x7d3, 0x6c3), kerb=(0xe33, 0xfff), tarmac=(0x888, 0x777), lane=0xfff,
         scenery=[('oak', -260), ('poppies', 262), ('sheep', -270), ('cottage2', 290), ('poppies', -258), ('oak', 265), ('windmill', -280), ('poppies', 255), ('oak', 400), ('sheep', 265), ('oak', -270), ('poppies', -300)],
         scenery2=[('poppies', -255), ('balloon', 300), ('oak', -262), ('cottage2', 285), ('sheep', -280), ('poppies', 255), ('windmill', 280), ('oak', -400), ('balloon', -340), ('poppies', 260)]),
    dict(palette='finale', backdrop='pier', haze=0xcef, sky=[(41, 0x18d), (60, 0x3ae), (80, 0x6cf), (100, 0xbef)], top=(0x04a, 0x05b, 0x06c), grass=(0xfd9, 0xec8), kerb=(0xe34, 0xfff), tarmac=(0x99a, 0x889), lane=0xfff,
         scenery=[('carousel', -265), ('crowdr', 240), ('carousel', 285), ('crowd', -240)], scenery2=[('crowd', -240), ('crowdr', 240)],
         extras=[('GANTRY_TEXT', 'gantry_finish', 'far'), ('PODIUM', 'podium', 'far'),
                 ('PARKED', 'parked', 64), ('OFFICIAL', 'official', 34), ('BURST', 'burst', 62), ('WINNER', 'winner', 'sprites')]),
    # and more places than there are stages, so that no race goes to all of them
    dict(palette='rome', backdrop='rome', water=(0x4a8, 0x397), haze=0xeeb, sky=[(41, 0x37c), (60, 0x5ad), (80, 0x9ce), (100, 0xeec)], top=(0x149, 0x25a, 0x26b), grass=(0x9b5, 0x8a4), kerb=(0xc52, 0xfed), tarmac=(0x887, 0x776), lane=0xfed,
         scenery=[('stonepine', -250), ('forum', -270), ('cypress', 235), ('casa', 275), ('statue', -240), ('stonepine', 260), ('cypress', -235), ('pizzeria', 250), ('scooter', -245), ('stonepine', -380), ('casa', 300), ('cypress', 235)],
         scenery2=[('forum', -260), ('cypress', 235), ('statue', 240), ('stonepine', -255), ('forum', -280), ('casa', 275), ('scooter', -240), ('stonepine', 250), ('cypress', -235), ('casa', 270), ('pizzeria', 250), ('cypress', 330)],
         extras=[('CONE', 'cone', 'far'), ('ROADBLOCK', 'roadblock', 'far')]),
    dict(palette='japan', backdrop='fuji', water=(0x37a, 0x269), haze=0xfde, sky=[(41, 0x58c), (60, 0x7ae), (80, 0xbce), (100, 0xfde)], top=(0x236, 0x347, 0x358), grass=(0x7b5, 0x6a4), kerb=(0xd33, 0xfff), tarmac=(0x777, 0x666), lane=0xeee,
         scenery=[('sakura', -245), ('bamboo', 260), ('stonelantern', -230), ('sakura', 250), ('teahouse', -290), ('sakura', 380), ('bamboo', -250), ('stonelantern', 232), ('sakura', -400), ('sakura', 250), ('teahouse', 300)],
         scenery2=[('koi', -240), ('sakura', 250), ('luckycat', -235), ('paperlamps', 250), ('sakura', -250), ('koi', 260), ('bamboo', -330), ('sakura', 400), ('paperlamps', -255), ('luckycat', 238)]),
    dict(palette='alpine', backdrop='horn', look=dict(palette=['112', '434', '876', 'cde', '842', 'fd6', 'd43'], haze=0x112, sky=[(41, 0x545), (60, 0x434), (84, 0x223), (100, 0x112)], top=(0x434, 0x545, 0x545), grass=(0x434, 0x323), kerb=(0x742, 0xba8), tarmac=(0x555, 0x444), lane=0xdb5, hide=1, reach=42),
         haze=0xcde, sky=[(41, 0x26b), (60, 0x48c), (80, 0x7ae), (100, 0xcde)], top=(0x137, 0x248, 0x259), grass=(0x6a4, 0x594), kerb=(0xc33, 0xeee), tarmac=(0x888, 0x777), lane=0xfc4,
         scenery=[('spruce', -240), ('chalet', 290), ('cow', -260), ('spruce', 250), ('bendsign', -228), ('spruce', -330), ('alphorn', 255), ('spruce', 380), ('chalet', -300), ('cow', 330), ('spruce', -245), ('spruce', 245)],
         scenery2=[('icerock', -260), ('ibex', 265), ('cross', -235), ('icerock', 300), ('bendsign', 228), ('ibex', -270), ('spruce', 260), ('icerock', -420), ('cross', 240), ('spruce', -250)]),
    dict(palette='egypt', backdrop='pyramids', haze=0xfc9, sky=[(41, 0x37b), (58, 0x79b), (74, 0xcb9), (100, 0xfc8)], top=(0x147, 0x258, 0x269), grass=(0xea6, 0xd95), kerb=(0x269, 0xfeb), tarmac=(0x986, 0x875), lane=0xfeb,
         scenery=[('datepalm', -245), ('ruin', 280), ('camel', -265), ('obelisk', 225), ('datepalm', 380), ('pyramid', -340), ('datepalm', 250), ('camel', 300), ('obelisk', -225), ('ruin', -420)],
         scenery2=[('sphinx', -275), ('datepalm', 245), ('pyramid', 360), ('obelisk', -225), ('camel', 262), ('sphinx', 290), ('datepalm', -250), ('obelisk', 225), ('ruin', -300)]),
    dict(palette='norway', backdrop='fjord', water=(0x134, 0x123), haze=0x146, sky=[(41, 0x012), (62, 0x023), (84, 0x045), (100, 0x156)], top=(0x001, 0x002, 0x012), grass=(0x354, 0x243), kerb=(0x259, 0xbcd), tarmac=(0x445, 0x334), lane=0xbcd,
         scenery=[('fjordpine', -240), ('rorbu', 285), ('icerock', -290), ('fjordpine', 250), ('moosesign', -228), ('fishrack', 280), ('smack', -380), ('rorbu', -290), ('fjordpine', 245), ('icerock', 420)],
         scenery2=[('troll', -245), ('fjordpine', 250), ('rorbu', -285), ('moosesign', 228), ('icerock', 300), ('troll', 250), ('fjordpine', -245), ('smack', -340), ('fjordpine', 380)]),
    dict(palette='petra', backdrop='canyon', haze=0xeb8, sky=[(41, 0x16b), (60, 0x38c), (80, 0x7bd), (100, 0xdc9)], top=(0x038, 0x049, 0x05a), grass=(0xd96, 0xc85), kerb=(0xa32, 0xfdb), tarmac=(0x977, 0x866), lane=0xfdb,
         scenery=[('cliff', -262), ('cliffr', 262), ('jars', 235), ('cliff', -270), ('tomb', 268), ('oleander', -245), ('cliffr', 262), ('camel', -245), ('cliff', -262), ('cliffr', 275), ('jars', 235), ('oleander', 245)],
         scenery2=[('tomb', 268), ('cliff', -262), ('camel', 250), ('cliff', -275), ('cliffr', 262), ('oleander', -245), ('tomb', 268), ('cliff', -262), ('jars', -235), ('cliffr', 262)]),
    dict(palette='jungle', backdrop='canopy', haze=0xacb, sky=[(41, 0x476), (60, 0x698), (80, 0x8ba), (100, 0xacb)], top=(0x133, 0x244, 0x254), grass=(0x263, 0x152), kerb=(0xe52, 0xeec), tarmac=(0x875, 0x764), lane=None,
         scenery=[('plant', -250), ('kapok', 270), ('junglepalm', -245), ('stonehead', 250), ('plant', 260), ('kapok', -290), ('toucan', 245), ('plant', -330), ('junglepalm', 380), ('plant', 255)],
         scenery2=[('stonehead', -250), ('plant', 250), ('junglepalm', 260), ('toucan', -245), ('kapok', -300), ('plant', 330), ('stonehead', 255), ('junglepalm', -245), ('plant', -262)]),
    dict(palette='london', backdrop='thames', water=(0x346, 0x235), haze=0x877, sky=[(41, 0x224), (60, 0x446), (80, 0x757), (100, 0xa76)], top=(0x112, 0x113, 0x223), grass=(0x455, 0x344), kerb=(0xd22, 0xddd), tarmac=(0x556, 0x445), lane=0xeee,
         scenery=[('terrace', -290), ('streetlamp', 222), ('bus', 295), ('streetlamp', -222), ('terrace', 290), ('guard', -230), ('streetlamp', 222), ('bus', -300), ('terrace', 420), ('streetlamp', -222)],
         scenery2=[('phonebox', -228), ('terrace', 290), ('streetlamp', -222), ('cab', 285), ('guard', 230), ('streetlamp', 222), ('terrace', -290), ('phonebox', 228), ('bus', -300), ('streetlamp', -222)]),
    dict(palette='autumn', backdrop='foliage', haze=0xedb, sky=[(41, 0x37b), (60, 0x6ac), (80, 0xace), (100, 0xeda)], top=(0x147, 0x258, 0x269), grass=(0x9a4, 0x883), kerb=(0xc32, 0xfed), tarmac=(0x766, 0x655), lane=0xfc4,
         scenery=[('corn', -265), ('cornr', 265), ('corn', -265), ('barn', 295), ('maple', 250), ('cornr', 265), ('corn', -265), ('cornr', 265), ('mailbox', -225), ('maple', 300), ('barn', -300), ('woodfence', -260)],
         scenery2=[('pumpkin', -245), ('maple', 250), ('haystack', 265), ('corn', -265), ('corn', -265), ('barn', 300), ('maple', 400), ('woodfence', -260), ('pumpkin', 245), ('maple', -300)]),
    # the last row of the tree
    dict(palette='venice', backdrop='lagoon', water=(0x287, 0x176), haze=0xfdc, sky=[(41, 0x38b), (58, 0x7ab), (76, 0xdbb), (100, 0xfdc)], top=(0x147, 0x258, 0x269), grass=(0xcb9, 0xba8), kerb=(0x298, 0xfed), tarmac=(0x877, 0x766), lane=0xfed,
         scenery=[('palazzo', 285), ('mooring', -230), ('gondola', -340), ('palazzo', 290), ('cypress', 235), ('lion', -235), ('palazzo', 285), ('mooring', -230), ('gondola', -430), ('cypress', 330)],
         scenery2=[('mask', 245), ('gondola', -350), ('palazzo', 285), ('lion', -235), ('mask', 250), ('mooring', -230), ('palazzo', 290), ('gondola', -480), ('mooring', 230)]),
    dict(palette='monaco', backdrop='harbour', look=dict(palette=['112', '445', '887', 'ddc', '275', 'fd6', 'e43'], haze=0x221, sky=[(41, 0x665), (60, 0x554), (84, 0x332), (100, 0x221)], top=(0x554, 0x665, 0x665), grass=(0x544, 0x433), kerb=(0xe33, 0xeed), tarmac=(0x555, 0x444), lane=0xfd6, hide=1, reach=42),
         haze=0xdef, sky=[(41, 0x18d), (60, 0x4ae), (80, 0x8cf), (100, 0xdef)], top=(0x04a, 0x15b, 0x26c), grass=(0x8b6, 0x7a5), kerb=(0x17b, 0xfff), tarmac=(0x778, 0x667), lane=0xfff,
         scenery=[('hotel', 295), ('tyres', -240), ('palm', -245), ('hotel', 290), ('grandstand', -275), ('palm', 250), ('formula', 262), ('hotel', 295), ('tyres', -240), ('yacht', -350), ('palm', 340)],
         scenery2=[('yacht', -340), ('palm', 250), ('grandstand', -275), ('formula', 265), ('hotel', 290), ('yacht', -460), ('tyres', -240), ('palm', 245), ('formula', 262), ('palm', -330)]),
    dict(palette='hongkong', backdrop='victoria', haze=0x427, sky=[(41, 0x103), (62, 0x215), (84, 0x427), (100, 0x638)], top=(0x001, 0x002, 0x102), grass=(0x335, 0x224), kerb=(0xf35, 0xccd), tarmac=(0x446, 0x335), lane=0xfd4,
         scenery=[('signs', -262), ('dimsum', 265), ('signs', -265), ('tram', -290), ('paperlamps', 250), ('signs', -262), ('luckycat', 238), ('dimsum', 262), ('signs', -330), ('paperlamps', 260)],
         scenery2=[('junk', 285), ('signs', -262), ('liondance', 262), ('tram', -285), ('luckycat', 238), ('signs', -265), ('junk', 300), ('dimsum', 262), ('signs', -262), ('paperlamps', 250)]),
    dict(palette='greece', backdrop='aegean', haze=0xdee, sky=[(41, 0x17d), (60, 0x3ae), (80, 0x7ce), (100, 0xdee)], top=(0x03a, 0x04b, 0x15c), grass=(0xdc9, 0xcb8), kerb=(0x17b, 0xffe), tarmac=(0x887, 0x776), lane=0xffe,
         scenery=[('whitehouse', 280), ('olive', -255), ('amphora', 240), ('olive', 265), ('millgr', -265), ('taverna', -262), ('whitehouse', 285), ('cypress', -235), ('smack', -350), ('donkey', 262), ('olive', 400)],
         scenery2=[('taverna', -262), ('olive', 255), ('amphora', -238), ('whitehouse', 280), ('taverna', -262), ('cypress', 235), ('millgr', -268), ('olive', 300), ('amphora', -240), ('donkey', 258), ('smack', -420)]),
    dict(palette='route', backdrop='buttes', haze=0xfdb, sky=[(41, 0x27b), (56, 0x6ac), (72, 0xccc), (100, 0xfca)], top=(0x147, 0x258, 0x269), grass=(0xda7, 0xc96), kerb=(0xeee, 0xb97), tarmac=(0x555, 0x444), lane=0xfc3,
         scenery=[('shield', 240), ('diner', 290), ('pickup', -268), ('cactus', 260), ('watertower', 262), ('cactus', -260), ('motel', -255), ('pumps', -270), ('cactus', 330), ('shield', 235), ('pickup', -280)],
         scenery2=[('motel', -255), ('cactus', 250), ('watertower', 270), ('pumps', -262), ('diner', 290), ('cactus', -330), ('shield', 238), ('pickup', -270), ('cactus', 420)]),
    dict(palette='outback', backdrop='domes', haze=0xfca, sky=[(41, 0x35a), (58, 0x97a), (74, 0xe97), (100, 0xfca)], top=(0x137, 0x248, 0x359), grass=(0xe95, 0xd84), kerb=(0xa42, 0xfda), tarmac=(0x865, 0x754), lane=0xfda,
         scenery=[('gumtree', -260), ('termites', 250), ('kangaroo', 262), ('gumtree', 290), ('termites', -245), ('windpump', -270), ('gumtree', 380), ('roosign', -240), ('gumtree', -360), ('termites', 260)],
         scenery2=[('roadtrain', 310), ('gumtree', -255), ('kangaroo', 258), ('windpump', -268), ('termites', 245), ('roosign', -238), ('gumtree', 300), ('kangaroo', 275), ('gumtree', -400), ('roadtrain', 320)]),
    # and two that only a side road from the last stage leads to. They have a finish of their own: hidden.s
    dict(palette='twilight', backdrop='dusk', look=dict(palette=['436', '657', '87a', 'cbd', '465', 'da7', 'c65'], haze=0x98b, sky=[(41, 0x436), (66, 0x657), (100, 0x98b)], top=(0x325, 0x335, 0x436), grass=(0x576, 0x465), kerb=(0xb76, 0xbad), tarmac=(0x658, 0x547), lane=0xca8, hide=0.85, reach=50), haze=0xa58, sky=[(41, 0x213), (60, 0x427), (80, 0x739), (100, 0xa58)], top=(0x102, 0x113, 0x213), grass=(0x243, 0x132), kerb=(0xe62, 0xcad), tarmac=(0x447, 0x335), lane=0xfc4,
         scenery=[('baretree', -240), ('tombs', 260), ('pumpkin', -245), ('baretree', 300), ('tombs', -300), ('baretree', 240), ('ghost', -240), ('tombs', 420), ('baretree', -380), ('pumpkin', 245)],
         scenery2=[('haunted', -290), ('pumpkin', 240), ('ghost', 260), ('pumpkin', -240), ('baretree', 330), ('ghost', -250), ('haunted', 300), ('baretree', -260), ('pumpkin', 250), ('ghost', -420)],
         extras=[('GANTRY_TEXT', 'gantry_finish', 'far'), ('PARKED', 'parked', 64), ('BURST', 'burst', 62), ('GHOST', 'ghost', 'there')]),
    dict(palette='volcano', backdrop='volcanoes', haze=0x733, sky=[(41, 0x100), (60, 0x311), (80, 0x622), (100, 0x843)], top=(0x100, 0x200, 0x211), grass=(0x422, 0x311), kerb=(0xe52, 0xba9), tarmac=(0x544, 0x433), lane=0xfb3,
         scenery=[('deadtree', -240), ('lavarock', 270), ('obsidian', -300), ('vent', 245), ('deadtree', 300), ('lavarock', -260), ('obsidian', 420), ('deadtree', -380), ('vent', -240)],
         scenery2=[('geyser', -240), ('obsidian', 290), ('lavarock', -265), ('dragon', 280), ('deadtree', -250), ('geyser', 245), ('vent', -300), ('dragon', -290), ('lavarock', 260)],
         extras=[('GANTRY_TEXT', 'gantry_finish', 'far'), ('PARKED', 'parked', 64), ('BURST', 'burst', 62), ('DRAGON', 'dragon', 'there')]),
    dict(palette='moon', backdrop='earthrise', haze=0x778, sky=[(41, 0x001), (80, 0x001), (100, 0x112)], top=(0x001, 0x001, 0x001), grass=(0x99a, 0x889), kerb=(0xe52, 0xeef), tarmac=(0x556, 0x445), lane=0xfc3,
         scenery=[('moonrock', -260), ('crater', 270), ('lander', -270), ('moonrock', 250), ('dish', 262), ('crater', -290), ('moonrock', -400), ('moonrock', 380), ('astronaut', -245), ('crater', 420)],
         scenery2=[('moonbase', 285), ('astronaut', -240), ('rover', 262), ('moonrock', -260), ('dish', 260), ('moonrock', 330), ('astronaut', -255), ('crater', -280), ('saucer', -300), ('moonbase', 290)],
         extras=[('GANTRY_TEXT', 'gantry_finish', 'far'), ('PARKED', 'parked', 64), ('BURST', 'burst', 62), ('SAUCER', 'saucer', 'there')]),
]

# what lies on the road: hazards.s has where
for place, what in {'snow': 'ice', 'city': 'oil', 'alpine': 'ice', 'norway': 'ice', 'petra': 'rocks', 'jungle': 'puddle', 'london': 'puddle', 'autumn': 'leaves', 'twilight': 'puddle', 'volcano': 'cinders', 'venice': 'puddle', 'monaco': 'oil', 'hongkong': 'oil', 'greece': 'cinders', 'moon': 'cinders', 'route': 'oil', 'outback': 'cinders'}.items(): next(s for s in STAGES if s['palette'] == place).setdefault('extras', []).append(('HAZARD', 'haz_' + what, 'far'))

# the race: the first stage, and from each place two ways on, to the one below it on the left or on the right. After the last row all roads lead to the finish. With another row there
# is another stage. From the finish's stage a side road leads to one of the HIDDEN places: the first is on the left, for who came by the left of the tree, the second on the right, and the third is for those from the middle (fork.s)
TREE = [[0], [7, 12], [9, 15, 10], [11, 14, 4, 18], [2, 3, 1, 8, 5], [16, 17, 13, 19, 20, 21]]; FINAL = 6; HIDDEN = (22, 23, 24)
NAMES = ['BEACH', 'DESERT', 'SNOW', 'INDIA', 'CITY', 'MEADOW', 'FINISH', 'ROME', 'JAPAN', 'ALPS', 'EGYPT', 'NORWAY', 'PETRA', 'JUNGLE', 'LONDON', 'AUTUMN', 'VENICE', 'MONACO', 'H.KONG', 'GREECE', 'RTE 66', 'AUSSIE', 'NIGHT', 'LAVA', 'MOON']
assert sorted([p for row in TREE for p in row] + [FINAL, *HIDDEN]) == list(range(len(STAGES))) and [len(row) for row in TREE] == list(range(1, len(TREE) + 1)) and HIDDEN[-1] == len(STAGES) - 1

# for machines with memory to spare: two more things in each stage, (image, half of what can be hit), and the blocks for a gateway and a landmark (blocks.py)
MORE_SIZE, HUGE_SIZE = 30 * 1024, 57 * 1024; ORDER_ROOM = 6 * 1024     # the memory for each of the two. With 512K of other memory unpack_boot.s frees a little more than both
MORE = {'meadow': (('cow', 27), ('ad_agnus', 28), ('gate', 29)), 'desert': (('wagon', 32), ('ad_blitto', 28), ('dune', 40)), 'snow': (('crystals', 25), ('ad_paula', 28), ('lift', 9)), 'twilight': (('scarecrow', 12), ('gates', 33)), 'city': (('taxi', 36), ('billboard', 30)), 'beach': (('catamaran', 30), ('flamingo', 28), ('lookout', 20)),
        'rome': (('legion', 13), ('fountain', 30), ('ad_denise', 28)), 'petra': (('cobra', 15), ('tent', 38), ('ad_blitto', 28)), 'india': (('spices', 32), ('ad_paula', 28)), 'finale': (('helter', 18), ('candyfloss', 28), ('bigwheel', 30)), 'japan': (('daruma', 19), ('nobori', 12)), 'alpine': (('lift', 9), ('flagman', 16)),
        'egypt': (('pharaoh', 18), ('tent', 38)), 'norway': (('runestone', 18), ('longship', 42)), 'volcano': (('skull', 13), ('vent', 18)), 'jungle': (('totem', 13), ('jaguar', 30)), 'london': (('phonebox', 11), ('ad_paula', 28), ('cab', 30)), 'autumn': (('scarecrow', 12), ('ad_agnus', 28), ('cow', 27)),
        'venice': (('fountain', 30), ('ad_denise', 28)), 'monaco': (('ad_paula', 28), ('boat', 34), ('fountain', 30)), 'hongkong': (('taxi', 36), ('nobori', 12), ('ad_blitto', 28)), 'moon': (('crystals', 25), ('ad_denise', 28)), 'greece': (('fountain', 30), ('statue', 16), ('ad_paula', 28)), 'route': (('ad_agnus', 28), ('wagon', 32), ('skull', 13)), 'outback': (('cow', 27), ('ad_blitto', 28), ('skull', 13))}
SIDES['blocks'] = (1, 0, None)                   # the landmarks are turned to the road as well: make_monuments.py
STANDS = {'lift': 16}
EXTRA, HUGE = 64, 128                            # added to the number of a picture in a pattern: from the first of these sets, or the second

def with_more(items, more, every, first, start):
    """A pattern with more in it: after each so many, one of these, on the other side from the one before it."""
    out = []; n = 0
    for k, (name, x) in enumerate(items * (1 if every < 5 else 2)):
        out.append((name, turned(name, x)))
        if k % every == first:
            what, half = more[(n + start) % len(more)]; away = 188 + half + (12, 60, 28, 110)[n % 4]; n += 1; out.append((what, turned(what, -away if x > 0 else away)))
    return out

def colours(stage, look=None):
    """The colours of the whole screen: 1 to 7, three at the top of the sky, the sky, the backdrop's, the road's."""
    if look: stage = {**stage, **look}
    mist = 0 if look else MIST.get(stage['palette'], 0); mf.HAZE_LINES = stage.get('reach', 22) + round(MIST_REACH * mist); mf.HAZE, mf.SKY, mf.GRASS, (mf.RED, mf.WHITE), mf.TARMAC, mf.LANE = (stage[k] for k in ('haze', 'sky', 'grass', 'kerb', 'tarmac', 'lane'))
    picture, shades = make_backdrop.BACKDROPS[stage['backdrop']](512, mf.BACKDROP_LINES, mf.rgb(stage['haze']))
    lost = lambda c, share: mf.rgb(c) * (1 - share) + mf.rgb(stage['haze']) * share if share else mf.rgb(c)
    back = [[mf.word(lost(mf.word(c), mist * (0.35 + 0.35 * i / mf.BACKDROP_LINES))) for c in line] for i, line in enumerate(shades)]; shades = [[mf.rgb(int(c)) for c in line] for line in back]
    sky = [mf.sky(mf.FLOOR_FIRST + i) for i in range(SKY_COLOURS)]
    if mist: sky = [mf.word(lost(int(c), mist * 0.75 * np.clip(1 - (mf.HORIZON - mf.FLOOR_FIRST - i) / 60, 0, 1))) for i, c in enumerate(sky)]
    if look: shades = [[mf.rgb(c) * (1 - look['hide']) + mf.rgb(int(sky[mf.HORIZON - mf.BACKDROP_LINES - mf.FLOOR_FIRST + i])) * look['hide'] for c in line] for i, line in enumerate(back)]
    road = [mf.road_colours(i) for i in range(mf.FAR_ROWS + 3)]; assert all(c[1] == c[5] for c in road)
    return picture, [np.array([int(c, 16) for c in (look['palette'] if look else PALETTES[stage['palette']][1:])] + list(stage['top'])), np.array(sky), np.array([mf.word(c) for line in shades for c in line]), np.array(road).ravel()]

def water(stage):
    """The colour of foam, then those of water for each row, in even bands and in odd ones: as mf.road_colours."""
    colours(stage); even, odd = stage['water']; rows = [mf.fade(i, *pair) for i in range(mf.FAR_ROWS + 1) for pair in ((even, odd), (odd, even))]
    return struct.pack('>%dH' % (len(rows) + 1), 0xdef, *(int(c) for c in rows))

class Toned:
    """A picture with all of its shades: tones.py. shape is what it is at full size, which may be smaller than what is on the disk."""
    mist, haze = 0, None                         # of the stage that pictures are being made for
    def __init__(self, rgb, kind, palette, shape=None): self.rgb, self.kind, self.palette, self.shape = rgb, kind, palette, shape or kind.shape
    def at(self, w, h):
        rgb, kind = tones.smaller(self.rgb, self.kind, w, h); away = ml.Z_NEAR * self.shape[0] / h; lost = self.mist * (1 - np.exp(-max(0, away - MIST_FROM) / MIST_DEPTH))
        if lost: rgb = rgb * (1 - lost) + self.haze * lost; kind = np.where((kind > 0) & (lost > 0.3), tones.FREE, kind)          # (what is painted loses its colour as well)
        return tones.indexed(rgb, kind, self.palette, mixed=w * h > tones.SMALL * self.kind.size)
def at(master, w, h): return master.at(w, h) if isinstance(master, Toned) else ml.scale(master, w, h)
def shades_of(name): return np.array([scenery_colour(c) for c in PALETTES[name]])
def lit_block(a, palette, across, sun=1):
    """A block of a gateway or a landmark: a little darker towards the right, or towards the ground if it lies across the road. The top fits on the bottom of another."""
    h, w = a.shape; y, x = np.mgrid[0:h, 0:w]; light = 1.10 - 0.52 * ((y / h) ** 1.5 if across else np.clip((x / w - 0.35) / 0.65, 0, 1) ** 1.3)
    if sun < 1: light = light * 0 + sun          # the inner side
    return Toned(np.clip(palette[a] * light[..., None], 0, 1), np.where(a > 0, tones.PAINT + a, 0), palette)

def two_colours(a, sun, palette):
    """The two colours there is most of in a block when little light falls on it. The same one twice if there is not much of any other."""
    img = lit_block(a, palette, False, sun).at(a.shape[1], a.shape[0]); n = np.bincount(img[img > 0], minlength=8); first, second = np.argsort(-n, kind='stable')[:2]; return int(first), int(second if n[second] > 0.12 * n.sum() else first)

def picture_of(name):
    path = os.path.join(HERE, 'assets/stages/%s.png' % name); return path if os.path.exists(path) else os.path.join(HERE, '../../assets/%s.png' % name)
def monument(place, k):
    rgb, kind = tones.load(os.path.join(HERE, 'assets/stages/tones/side_%s.png' % place)); across = np.flatnonzero(kind.any(0)); rgb, kind = (v[:, across[0]:across[-1] + 1] for v in (rgb, kind)); return Toned(rgb, kind, shades_of(place), tuple(round(v * k) for v in kind.shape))
def image(name, k):
    path = os.path.join(HERE, 'assets/stages/tones/%s.png' % name); k *= RESIZE.get(name, 1)
    if os.path.exists(path):
        rgb, kind = tones.load(path); across = np.flatnonzero(kind.any(0)); foot = np.flatnonzero(kind[-4:].any(0)).mean() if IMAGES.get(name, IMAGES.get(name[:-1], (0, None)))[1] is not None or name in STANDS else kind.shape[1] / 2
        rgb, kind = (v[:, across[0]:across[-1] + 1] for v in (rgb, kind)); return Toned(rgb, kind, shades_of(SCENERY[name][0] if name in SCENERY else 'finale'), tuple(max(1, round(v * k)) for v in kind.shape)), round((foot - across[0]) * k)
    master, _ = ml.load(picture_of(name)); wide = master.shape[1]; master = ml.scale(master, *(round(n * k) for n in master.shape[::-1])) if k < 1 else master; across = np.flatnonzero(master.any(0)); hot = STANDS.get(name) or IMAGES.get(name, IMAGES.get(name[:-1], (0, None)))[1]                    # without its empty edges
    return master[:, across[0]:across[-1] + 1], (master.shape[1] // 2 if hot is None else round(hot * master.shape[1] / wide)) - across[0]

TILED_STEPS = 12                                 # up to here three steps share a picture, which is a jump of 30%: such a picture is drawn in tiles (draw_tiled), unless there is memory for one for each step (finer.s)
class Pictures:
    """Images and the LADDER_ENTRYs for them. Addresses in the entries are from the start of the set."""
    def __init__(self): self.gfx, self.entries, self.count, self.parts, self.lists = b'', [], 0, [], b''; self.ladders = 0
    def add(self, img, hotx, hoty, solid=False):
        """solid: without a mask, if it has no holes. That is drawn faster. A mask is only room for one: the game makes them, and the disk has space for something else. And the planes are stored column by column, which packs a quarter smaller. make_masks in stages.s puts all of it right."""
        h, w = img.shape; planes, mask = ml.convert(img); at = len(self.gfx); solid = solid and (img != 0).all(); planes = np.frombuffer(planes, np.uint8).reshape(h, 3, -1).transpose(1, 2, 0).tobytes(); assert not solid or len(planes) <= ORDER_ROOM, len(planes); self.gfx += planes + bytes(len(mask)) * (not solid)
        return (at, 0 if solid else at + len(planes), (w + 15) // 16, h, hotx, hoty, (w + 15) // 16 * 2 * ml.PLANES, w, *ml.solid_rect(img != 0), 0, 0)
    def put(self, entry): self.entries.append(entry)
    def ladder(self, name, master, stands, how=None):
        """how: None: scenery. 'far' and 'near': see extras."""
        before = len(self.gfx); H, W = master.shape; made = {}
        for step in range(ml.STEPS):
            k = ml.SAME.get(step, step)
            if how == 'near': k = min(k, 3)
            if k not in made:
                size = 2 ** (-k / ml.STEPS_PER_OCTAVE); img = at(master, max(1, round(W * size)), max(1, round(H * size))); made[k] = self.add(img, round(stands * img.shape[1] / W), img.shape[0])
            tiled = how != 'near' and k < TILED_STEPS and made[k][3] >= 24; self.put((*made[k][:-1], round(16384 * 2 ** (-k / ml.STEPS_PER_OCTAVE)) if tiled else 0))
        self.parts.append('%s %d' % (name, len(self.gfx) - before)); self.ladders = len(self.entries) // ml.STEPS if how != 'near' else self.ladders
    def cut_up(self, name, master):
        """A large picture beside the road, as compose.s draws it: cut into a piece without holes, which needs no mask, and what is around that. An entry for each size, which has the scale in it, then those of the pieces. Returns the first."""
        first = len(self.entries); before = len(self.gfx); H, W = master.shape; whole = master.at(W, H) > 0; x, y, w, h = ml.solid_rect(whole); at = len(self.lists); left = W / 2
        pieces = [p for p in ((0, 0, W, y), (0, y, x, y + h), (x + w, y, W, y + h), (0, y + h, W, H), (x, y, x + w, y + h)) if p[2] > p[0] and p[3] > p[1] and whole[p[1]:p[3], p[0]:p[2]].any()]
        middle = [(round((a + c) / 2 - left), round((b + d) / 2) - H) for a, b, c, d in pieces]; self.lists += struct.pack('>4h', len(pieces) - 1, -1, 0, 0) + b''.join(struct.pack('>3h', u, v, (q + 1) * ml.STEPS * ml.ENTRY_SIZE) for q, (u, v) in enumerate(middle))
        scale = lambda step: round(8192 * 2 ** (-ml.SAME.get(step, step) / ml.STEPS_PER_OCTAVE))
        for step in range(ml.STEPS): self.put((-1 - at, 0, 0, scale(step), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
        made = {}
        for step in range(ml.STEPS):
            k = ml.SAME.get(step, step)
            if k in made: continue
            s = 2 ** (-k / ml.STEPS_PER_OCTAVE); img = master.at(max(1, round(W * s)), max(1, round(H * s))); h1, w1 = img.shape; made[k] = []
            for (a, b, c, d), (u, v) in zip(pieces, middle):
                a, b, c, d = (round(n * s) for n in (a, b, c, d)); a, b = min(a, w1 - 1), min(b, h1 - 1); part = img[b:max(d, b + 1), a:max(c, a + 1)]; made[k].append(self.add(part, (u * scale(step) >> 13) - (a - round(w1 / 2)), (v * scale(step) >> 13) - (b - h1), True))
        for q in range(len(pieces)):
            for step in range(ml.STEPS): self.put(made[ml.SAME.get(step, step)][q])
        self.parts.append('%s %d x %d in %d pieces %d' % (name, W, H, len(pieces), len(self.gfx) - before)); self.ladders = len(pieces); return first
    def built(self, kit, layouts, room, palette, name='blocks', back=None, least=None):
        """Things made of blocks: an entry for each size of each layout, all with one list of parts, in lists; then the blocks. Returns the first entry of each layout, or None if the images take more than room."""
        first = len(self.entries); before = len(self.gfx); used = [n for n in kit if any(n == p for l in [l for l, _ in layouts] for p, _, _ in l)]; at_block = {n: first + (len(layouts) + q) * ml.STEPS for q, n in enumerate(used)}
        toned = {n: lit_block(kit[n], palette, n in ACROSS) for n in used}; up = lambda n, size: max(1, int(np.ceil(n * size - 1e-6)))
        def listed(l, over, back):
            across = [p for p in l if over and p[0] in ACROSS]; l = across + [p for p in l if p not in across]; beams = [(x, kit[n].shape[1]) for n, x, _ in across if n == 'beam']; wide = max([x + w - 2 for x, w in beams], default=0) - min([x for x, _ in beams], default=0); assert not beams or wide >= 320 + max(kit[n].shape[1] for n, _, _ in across), wide
            return struct.pack('>4h', len(l) - 1, len(across) if over else -1, wide, 8 + 6 * len(l) if back else 0) + b''.join(struct.pack('>3h', x + kit[n].shape[1] // 2, -(y + (kit[n].shape[0] + 1) // 2), (at_block[n] - len(self.entries)) * ml.ENTRY_SIZE) for n, x, y in l)
        for q, (l, over) in enumerate(layouts):
            at = len(self.lists); self.lists += listed(l, over, back and not q)
            if back and not q: self.lists += struct.pack('>4h6B', *back, *(c for block, sun in ((kit['leg'], 0.42), (kit['leg'], 0.62), (kit['beam'][-14:], 0.42)) for c in two_colours(block, sun, palette)))
            for step in range(ml.STEPS): self.put((-1 - at, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
        spare = room
        for share in (None, 2, 1):                          # as many sizes as there is room for: like any image, or one for every two steps, or for each
            shared = {k: ml.SAME.get(k, k) if share is None else k // share * share for k in range(ml.STEPS)}; gfx, entries = self.gfx, self.entries
            for n in used:
                made = {}
                for step in range(ml.STEPS):
                    k = shared[max(0, step - 1)]            # never smaller than it should be: see compose.s
                    if k not in made: size = 2 ** (-k / ml.STEPS_PER_OCTAVE); img = toned[n].at(up(kit[n].shape[1], size), up(kit[n].shape[0], size)); made[k] = self.add(img, img.shape[1] // 2, img.shape[0] // 2, True)
                    self.put(made[k])
            if len(self.gfx) - before <= room: best = (share, self.gfx, self.entries[first + len(layouts) * ml.STEPS:])
            elif share is None or share == least: self.gfx, self.entries = gfx, entries[:first]; return None
            self.gfx, self.entries = gfx, entries[:first + len(layouts) * ml.STEPS]
        share, self.gfx, blocks = best; self.entries += blocks
        self.parts.append('%s %d, %s' % (name, len(self.gfx) - before, {None: 'as few sizes as other things', 2: 'half of the sizes', 1: 'all sizes'}[share])); return [first + q * ml.STEPS for q in range(len(layouts))]
    def frames(self, name, sheet_, wide):
        before = len(self.gfx)
        for img, x, y in ml.frames(sheet_, wide): self.put(self.add(img, x, y))
        self.parts.append('%s %d' % (name, len(self.gfx) - before))
    def pack(self, at_gfx, at_lists): return b''.join(struct.pack('>2L12H', at_lists - 1 - e[0] if e[0] < 0 else e[0] + at_gfx, 0 if e[0] < 0 or not e[1] else e[1] + at_gfx, *(v & 0xffff for v in e[2:])) for e in self.entries)

def main(build):
    lines = max(next(i for i, row in enumerate(mf.hill_map(hill)) if row is not None) for hill in mf.HILLS) - (mf.MAX_HORIZON - mf.HORIZON)
    assert lines <= SKY_COLOURS, 'over a brow %d lines are sky, more than SKY_COLOURS' % lines
    looks = [colours(s) for s in STAGES]; others = [b''.join(c.astype('>u2').tobytes() for c in colours(s, s['look'])[1]) if 'look' in s else b'' for s in STAGES]; size = len(np.concatenate(looks[0][1])) * 2
    at_colours = 32; at_picture = at_colours + size; at_rest = at_picture + 512 // 8 * 2 * mf.BACKDROP_LINES
    names = []; table = []; extra = []; fine = []; places = []; stored = []
    def store(name, data, memory):
        """Pack it, put it on the disk, and give its line in the table."""
        data += bytes(len(data) & 1); packed, margin = pack(data); packed += bytes(len(packed) & 1); slack = memory - len(packed) - margin; assert slack >= 0, name + ' cannot be unpacked where it is'
        stored.append((name, packed, slack, memory, len(data))); return '@%d@' % (len(stored) - 1), len(packed)
    def on_disk():
        """One after another, each from where the one before it ends. Whole tracks are loaded, and the last ends where the memory does: so what follows in that track must not take more room than there is to spare
        for unpacking. Which goes next? The one that needs the least of a gap. Returns all of it, and the lines of the table."""
        left = set(range(len(stored))); out = bytearray(); lines = {}; waste = 0
        def gap(q): junk = -(len(out) + len(stored[q][1])) % TRACK; return max(0, junk - stored[q][2] + 1 & ~1)
        while left:
            q = min(left, key=lambda q: (gap(q), -len(stored[q][1]))); left.remove(q); name, packed, slack, memory, size = stored[q]; waste += gap(q); out += bytes(gap(q)); at = len(out); out += packed
            first, junk = at // TRACK, -len(out) % TRACK; tracks = -(-len(out) // TRACK) - first; to = memory - tracks * TRACK; assert to >= 0 and junk <= slack, name
            lines[q] = '\tdc.w\t%d,%d\n\tdc.l\t%d,%d,%d' % (FIRST_TRACK + first, tracks, to, to + at - first * TRACK, size)
        print('disk: %d things in %d bytes, %d of them gaps' % (len(stored), len(out), waste), file=sys.stderr); return bytes(out), lines
    for n, stage in enumerate(STAGES):
        picture, new = looks[n]; Toned.mist, Toned.haze = MIST.get(stage['palette'], 0), np.array([stage['haze'] >> s & 15 for s in (8, 4, 0)]) / 15
        early = b''.join(c.astype('>u2').tobytes() for c in new) + b''.join(mf.pack(row, 2) for row in picture)
        kit = KITS[stage['palette']]() if stage['palette'] in KITS else None
        for k in np.arange(1, 0.56, -0.01):          # everything beside the road a little smaller, until it fits
            used = []; pictures = Pictures(); found = []
            for i, _ in stage['scenery'] + stage['scenery2']:
                if i not in used: used += [i, i + '2'] if i in MOVING else [i]
            for i in used: master, stands = image(i, k); assert master.shape[1] <= 304; pictures.ladder(i, master, stands)
            line = lambda items: b''.join(struct.pack('>4h', standing(stage, i, x), IMAGES[i][0], used.index(i), ml.STEPS * ml.ENTRY_SIZE if i in MOVING else 0) for i, x in items) + struct.pack('>4h', 0, 0, -1, 0)
            pattern, pattern2 = line(stage['scenery']), line(stage['scenery2']); sprites = b''
            for name, file, how in sorted(stage.get('extras', ()), key=lambda e: e[2] != 'far'):          # (those that finer.s can do come first)
                if how == 'sprites':
                    a = np.array(Image.open(os.path.join(HERE, 'assets/%s.png' % file))); pal = Image.open(os.path.join(HERE, 'assets/%s.png' % file)).getpalette()
                    sprites = struct.pack('>15H', *((pal[k] // 17 << 8) | (pal[k + 1] // 17 << 4) | pal[k + 2] // 17 for k in range(3, 48, 3))) + bytes(2) + b''.join(ms.convert(a[:, x:x + ms.WIDE]) for x in range(0, a.shape[1], ms.WIDE)); continue
                if how == 'there': found.append('%s_%d\tequ\t%d' % (name, n, used.index(file) * ml.STEPS * ml.ENTRY_SIZE)); continue
                found.append('%s_%d\tequ\t%d' % (name, n, len(pictures.entries) * ml.ENTRY_SIZE)); path = os.path.join(HERE, 'assets/stages/tones/%s.png' % file); master = Toned(*tones.load(path), shades_of(stage['palette'])) if os.path.exists(path) and not isinstance(how, int) else ml.load(picture_of(file))[0]; W = master.shape[1]
                if isinstance(how, int): pictures.frames(file, master, how)
                else: pictures.ladder(file, master, W // 2, how)
            if stage['palette'] in MIST:                # distant rivals in the mist, for rivals.s: three leans, in the sizes from MISTY_STEP on
                found.append('MIST_RIVALS_%d\tequ\t%d' % (n, len(pictures.entries) * ml.ENTRY_SIZE)); before = len(pictures.gfx); cells = list(ml.toned_frames(*tones.load(os.path.join(HERE, 'assets/rival.png')), 128))
                for cell, x, y in cells[1:4]:
                    bike = Toned(*cell, shades_of(stage['palette']), tuple(v * 2 ** (-5 / 8) for v in cell[1].shape)); H, W = cell[1].shape; made = {}
                    for step in range(MISTY_STEP, ml.STEPS):
                        q = ml.SAME.get(step, step)
                        if q not in made: z = 2 ** (-(q + 5) / 8); img = bike.at(max(1, round(W * z)), max(1, round(H * z))); made[q] = pictures.add(img, round(x * img.shape[1] / W), round(y * img.shape[0] / H))
                        pictures.put(made[q])
                pictures.parts.append('misty rivals %d' % (len(pictures.gfx) - before))
            wet = water(stage) if 'water' in stage else b''; at_look = at_rest + len(pattern) + len(pattern2); at_water = at_look + len(others[n]); at_entries = at_water + len(wet); at_sprites = at_entries + len(pictures.entries) * ml.ENTRY_SIZE; at_lists = at_sprites + len(sprites); at_gfx = at_lists + len(pictures.lists); parts = pictures.parts
            if sprites: found.append('WINNER_AT\tequ\t%d\t\t\t; its palette and then its frames' % at_sprites)
            data = struct.pack('>4s2H6L', b'STAG', n, len(pictures.entries), at_entries, at_rest, at_rest + len(pattern), at_look if others[n] else 0, 0, at_water if wet else 0) + early + pattern + pattern2 + others[n] + wet + pictures.pack(at_gfx, at_lists) + sprites + pictures.lists + pictures.gfx
            if len(data) <= SET_SIZE - (WEATHER_SIZE if stage['palette'] in WEATHER else 512): break
        else: raise SystemExit('stage %d: too much scenery' % (n + 1))
        fine.append([pictures.ladders, 0, 0]); places += found; line_of, packed = store('stage%d.bin' % n, data, SET_SIZE); table.append(line_of)
        print('stage %d: %d bytes of %d, %d packed, at %d%%: %s' % (n + 1, len(data), SET_SIZE, packed, round(k * 100), ', '.join(parts)), file=sys.stderr)
        lists = [stage['scenery'], stage['scenery2']]; number = {i: used.index(i) for i in used}; half = {i: IMAGES[i][0] for i in used if i in IMAGES}
        for tier, (more, every, first, base) in enumerate(((MORE.get(stage['palette'], ()), 2, 1, EXTRA), ((('blocks', round(monument(stage['palette'], 1).shape[1] * 0.46)),) if kit else (), 17, 5, HUGE))):
            if not more: extra.append((tier, '\tdc.w\t0,0\n\tdc.l\t0,0,0')); continue
            lists = [with_more(items, more, every, first, k) for k, items in enumerate(lists)]
            for least, k in [(None, k) for k in np.arange(1, 0.66, -0.01)] if not tier else [(2, k) for k in np.arange(1, 0.84, -0.01)] + [(None, k) for k in np.arange(1, 0.5, -0.01)]:          # (smaller, until they fit: as above. A gateway should have more sizes than other things, as long as the landmark does not become much smaller for that)
                pictures = Pictures(); over = 0
                if tier:
                    pictures.cut_up('landmark', monument(stage['palette'], k)); number['blocks'] = HUGE; half['blocks'] = more[0][1]
                    over = pictures.built(kit[0], [(kit[1], True)], HUGE_SIZE - ORDER_ROOM - 1500 - len(pictures.gfx) - len(pictures.entries) * ml.ENTRY_SIZE - (1 + len({p[0] for p in kit[1]})) * ml.STEPS * ml.ENTRY_SIZE, shades_of(stage['palette']), 'gateway', depth(*kit[:2]), least)
                    if over is None: continue
                    over, = over
                for q, (i, h) in enumerate(more if not tier else ()):
                    master, stands = image(i, k)
                    pictures.ladder(i, master, stands); number[i] = base + q; half[i] = h
                pattern, pattern2 = (b''.join(struct.pack('>4h', standing(stage, i, x), half[i], number[i], ml.STEPS * ml.ENTRY_SIZE if i in MOVING else 0) for i, x in items) + struct.pack('>4h', 0, 0, -1, 0) for items in lists)
                at_entries = 32 + len(pattern) + len(pattern2); at_lists = at_entries + len(pictures.entries) * ml.ENTRY_SIZE; at_gfx = at_lists + len(pictures.lists); data = struct.pack('>4s2H6L', b'MORE', n, len(pictures.entries), at_entries, 32, 32 + len(pattern), 0, at_entries + over * ml.ENTRY_SIZE if tier else 0, 0) + pattern + pattern2 + pictures.pack(at_gfx, at_lists) + pictures.lists + pictures.gfx
                if tier or len(data) <= MORE_SIZE - 400: break
            fine[n][1 + tier] = pictures.ladders
            assert len(data) <= (MORE_SIZE, HUGE_SIZE - ORDER_ROOM)[tier] - 400, '%s: %d bytes' % (more, len(data)); line_of, packed = store('stage%d_%s.bin' % (n, ('more', 'huge')[tier]), data, (MORE_SIZE, HUGE_SIZE)[tier]); extra.append((tier, line_of))
            print('  with more memory: %d bytes, %d packed, at %d%%: %s' % (len(data), packed, round(k * 100), ', '.join(pictures.parts)), file=sys.stderr)
    # the rivals from one side and from the other, near the player: each size for two steps
    pictures = Pictures(); rgb, kind = tones.load(os.path.join(HERE, 'assets/rival_turned.png')); near = 5; common = shades_of('meadow')
    for cell, x, y in ml.toned_frames(rgb, kind, 128):
        made = {}
        for step in range(ml.STEPS + near):
            k = min(step // 2 * 2, 12)
            if k not in made: h, w = cell[1].shape; img = ml.toned_at(cell, 2 ** (-k / ml.STEPS_PER_OCTAVE), common); made[k] = pictures.add(img, round(x * img.shape[1] / w), round(y * img.shape[0] / h))
            pictures.put((*made[k][:-2], near * ml.ENTRY_SIZE, 0))
    at_gfx = 32 + len(pictures.entries) * ml.ENTRY_SIZE; data = struct.pack('>4s2H6L', b'TURN', 0, len(pictures.entries), 32, 0, 0, 0, 0, 0) + pictures.pack(at_gfx, 0) + pictures.gfx; TURNED_SIZE = len(data) + 1023 & ~7
    assert TURNED_SIZE <= HUGE_SIZE, len(data); turned_line, packed = store('turned.bin', data, TURNED_SIZE); print('rivals from the side: %d bytes, %d packed' % (len(data), packed), file=sys.stderr)
    import make_map
    data, equs, _ = make_map.make(sys.modules[__name__], mf, TREE, NAMES, FINAL, HIDDEN); map_line, packed = store('map.bin', data, SET_SIZE); print('map: %d bytes, %d packed' % (len(data), packed), file=sys.stderr)
    after = {p: (FINAL, FINAL) if r + 1 == len(TREE) else (TREE[r + 1][k], TREE[r + 1][k + 1]) for r, row in enumerate(TREE) for k, p in enumerate(row)}; after.update({p: (len(STAGES),) * 2 for p in (FINAL, *HIDDEN)})
    tree = 'TURNED_SIZE\tequ\t%d\nTURNED_FIRST\tequ\t%d\t\t; its first LADDER_ENTRY for Z_NEAR\nTURNED_PLACE\tmacro\n' % (TURNED_SIZE, 32 + near * ml.ENTRY_SIZE) + turned_line + '\n\tendm\n' + equs + '\nMAP_PLACE\tmacro\n' + map_line + '\n\tendm\nWAYS_ON\tmacro\t\t\t; from each place: to the left, to the right\n' + '\n'.join('\tdc.b\t%d,%d' % after[p] for p in range(len(STAGES))) + '\n\tendm\nHIDDEN_LEFT\tmacro\n\tdc.b\t%d,%d,%d,%d\n\tendm\nPLACE_NAMES\tmacro\n' % tuple(TREE[-1][:4]) + '\n'.join("\tdc.b\t'%s'" % n.ljust(6) for n in NAMES) + '\n\tendm\nROUTE_ROWS\tequ\t%d\nFINAL_PLACE\tequ\t%d\nHIDDEN_PLACE\tequ\t%d' % (len(TREE), FINAL, HIDDEN[0])
    text = '''; made by games/racer/make_stages.py: do not edit
STAGES		equ	%d			; in a race: at most: one from each row of the tree, the run to the finish, and a hidden one
PLACES		equ	%d			; and so many there are to go to
SET_SIZE	equ	%d
WEATHER_SIZE	equ	%d
SET_EARLY	equ	%d			; bytes with the colours and the backdrop
MORE_SIZE	equ	%d
HUGE_SIZE	equ	%d
MISTY_STEP	equ	%d
ORDER_ROOM	equ	%d
SET_PLACES	macro				; for each: see stages.s
%s
	endm
MORE_PLACES	macro
%s
	endm
HUGE_PLACES	macro
%s
	endm
FINE_COUNTS	macro				; for each place: see finer.s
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
set_look	rs.l	1			; other colours, for a part of the stage: SCREEN_COLOURS. 0: none
set_over	rs.l	1			; the gateway across the road: its LADDER_ENTRYs. 0: none
set_water	rs.l	1			; the colours under a bridge, foam first. 0: none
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
''' % (len(TREE) + 2, len(STAGES), SET_SIZE, WEATHER_SIZE, at_rest, MORE_SIZE, HUGE_SIZE, MISTY_STEP, ORDER_ROOM, '\n'.join(table), *('\n'.join(l for t, l in extra if t == tier) for tier in (0, 1)), '\n'.join('\tdc.b\t%d,%d,%d' % tuple(f) for f in fine), size, 512 // 8 * 2 * mf.BACKDROP_LINES, FADE, SKY_COLOURS, mf.BACKDROP_LINES, mf.FAR_ROWS + 3, size, '\n'.join(places + [tree]))
    out, lines = on_disk(); path = os.path.join(build, 'sets.bin'); open(path, 'wb').write(out); names.append('%d:%s' % (FIRST_TRACK, path)); open(os.path.join(build, 'stages.i'), 'w').write(re.sub('@([0-9]+)@', lambda m: lines[int(m[1])], text))
    # the high scores, empty at first, and the track that says whose disk this is: scores.s
    for track, name, data in ((SCORES - 1, 'disk_id.bin', b'INTO THE RED, SCORES IN TRACK %d' % SCORES), (SCORES, 'scores.bin', bytes(512))): open(os.path.join(build, name), 'wb').write(data.ljust(TRACK, b'\0')); names.append('%d:%s' % (track, os.path.join(build, name)))
    print(*names)

if __name__ == '__main__': main(sys.argv[1])
