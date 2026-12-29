#!/usr/bin/env python3
"""make_panel.py builddir [preview.png]: what panel.s shows, drawn here: the logo and three sizes of digits and letters, and the copper's colours.

Everything has the four colours of a hardware sprite: 0 transparent, 1 the face, whose colour the copper changes from line to line, 2 the dark edge,
3 a bright edge along the top. In panel.i:
  panel_logo        the two words, LOGO_LINES each: for each line three longs of plane 1, then three of plane 2
  timer_digits      16 x TIMER_LINES: two words a line, 0 to 9, a dash and an empty one
  speed_digits      10 x SPEED_LINES, the same way
  small_letters     5 x SMALL_LINES, space to Z
  timer_normal, timer_late, logo_colours, dash_colours, dash_moves
and in panel_top.i the copper instructions for the lines of the panel at the top."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

BIG = 8                                         # everything is drawn this much larger first
TOP, TIMER_LINES, SPEED_LINES, SMALL_LINES, LOGO_LINES, LOGO_WIDE = 6, 19, 12, 7, 23, 96
BANDS = {0: '$036', 14: '$047', 28: '$158'}     # the top of the sky: the screen line where each starts

# --- shapes

def shape(wide, high, lines=(), thick=1.0, areas=()):
    im = Image.new('L', (wide * BIG, high * BIG)); d = ImageDraw.Draw(im)
    for line in lines:
        points = [(x * BIG, y * BIG) for x, y in line]; d.line(points, 255, round(thick * BIG))
    for area in areas: d.polygon([(x * BIG, y * BIG) for x, y in area], 255)
    return im

def small(im): return np.array(im.resize((im.width // BIG, im.height // BIG), Image.BOX)) > 127

def coloured(face, light=True):
    """The face, an edge around it, and light on what faces up."""
    p = np.pad(face, 1); edge = np.zeros_like(p)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): edge |= np.roll(p, (dy, dx), (0, 1))
    out = np.where(p, 1, np.where(edge, 2, 0))
    if light: out[p & ~np.roll(p, 1, 0)] = 3
    return out[1:-1, 1:-1]

def digit(n, wide, high, t):
    """Seven thick segments with the corners cut off, one pixel in from the edges."""
    l, r, u, b = 1, wide - 1, 1, high - 1; m = (u + b) / 2; h = t / 2; c = t * 0.55
    parts = {'a': (l, u, r, u + t), 'g': (l, m - h, r, m + h), 'd': (l, b - t, r, b), 'f': (l, u, l + t, m + h), 'b': (r - t, u, r, m + h), 'e': (l, m - h, l + t, b), 'c': (r - t, m - h, r, b)}
    on = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg', 'g'][n]
    if n == 1: mid = (l + r) / 2 + h / 2; areas = [((mid - t, u), (mid, u), (mid, b), (mid - t, b)), ((mid - t * 2, u + t), (mid - t, u), (mid - t, u + t * 1.6), (mid - t * 2, u + t * 1.6))]
    else: areas = [((x0, y0), (x1, y0), (x1, y1), (x0, y1)) for x0, y0, x1, y1 in (parts[s] for s in on)]
    im = shape(wide, high, areas=areas); d = ImageDraw.Draw(im)
    if n not in (1, 10):
        for x, y, sx, sy, ok in ((l, u, 1, 1, 'a' in on or 'f' in on), (r, u, -1, 1, 1), (l, b, 1, -1, 1), (r, b, -1, -1, 1)):          # the outer corners
            d.polygon([(x * BIG, y * BIG), ((x + sx * c) * BIG, y * BIG), (x * BIG, (y + sy * c) * BIG)], 0)
    return small(im)

LETTERS = {     # 4 x 6
 '!': '.#.. .#.. .#.. .#.. .... .#..', '-': '.... .... ###. .... .... ....', '.': '.... .... .... .... .... .#..', '/': '...# ..#. ..#. .#.. .#.. #...', ':': '.... .#.. .... .... .#.. ....',
 '0': '.##. #..# #..# #..# #..# .##.', '1': '.#.. ##.. .#.. .#.. .#.. ###.', '2': '###. ...# ..#. .#.. #... ####', '3': '###. ...# .##. ...# ...# ###.', '4': '#..# #..# #..# #### ...# ...#',
 '5': '#### #... ###. ...# ...# ###.', '6': '.##. #... ###. #..# #..# .##.', '7': '#### ...# ..#. ..#. .#.. .#..', '8': '.##. #..# .##. #..# #..# .##.', '9': '.##. #..# #..# .### ...# .##.',
 'A': '.##. #..# #..# #### #..# #..#', 'B': '###. #..# ###. #..# #..# ###.', 'C': '.### #... #... #... #... .###', 'D': '###. #..# #..# #..# #..# ###.', 'E': '#### #... ###. #... #... ####',
 'F': '#### #... ###. #... #... #...', 'G': '.### #... #.## #..# #..# .###', 'H': '#..# #..# #### #..# #..# #..#', 'I': '###. .#.. .#.. .#.. .#.. ###.', 'J': '...# ...# ...# ...# #..# .##.',
 'K': '#..# #.#. ##.. ##.. #.#. #..#', 'L': '#... #... #... #... #... ####', 'M': '#..# #### #### #..# #..# #..#', 'N': '#..# ##.# ##.# #.## #.## #..#', 'O': '.##. #..# #..# #..# #..# .##.',
 'P': '###. #..# #..# ###. #... #...', 'Q': '.##. #..# #..# #..# #.#. .#.#', 'R': '###. #..# #..# ###. #.#. #..#', 'S': '.### #... .##. ...# ...# ###.', 'T': '#### .#.. .#.. .#.. .#.. .#..',
 'U': '#..# #..# #..# #..# #..# .##.', 'V': '#..# #..# #..# #..# .##. .##.', 'W': '#..# #..# #..# #### #### #..#', 'X': '#..# #..# .##. .##. #..# #..#', 'Y': '#..# #..# .### ...# ...# .##.', 'Z': '#### ...# ..#. .#.. #... ####'}

def letter(c):
    out = np.zeros((SMALL_LINES, 5), int)
    if c in LETTERS:
        face = np.array([[x == '#' for x in line] for line in LETTERS[c].split()]); out[1:, 1:][face] = 2; out[:6, :4][face] = 1
    return out

def word(text, lean=0.28, t=5.6):
    """Thick leaning letters, with speed lines cut into the first."""
    high = LOGO_LINES - 2; h = t / 2; x = 1.0; lines = []; areas = []; wides = dict(K=20, N=19.4, E=17, D=19, O=19, W=25); gap = 1.7
    for c in text:
        w = wides[c]; l, r, u, b = x, x + w, 0, high; bar = lambda x0: [(x0, u), (x0 + t, u), (x0 + t, b), (x0, b)]; m = high / 2
        flat = lambda y, x0=l, x1=r: [(x0, y), (x1, y), (x1, y + t * .82), (x0, y + t * .82)]
        if c == 'K': areas += [bar(l), [(r - 7.5, u), (r, u), (l + t + 4.5, m + 1.8), (l + t - 1, m + 1.8), (l + t - 1, m - 1.6)], [(l + t + 1, m - 1), (l + t + 5, m - 4), (r + .5, b), (r - 7, b)]]
        if c == 'E': areas += [bar(l), flat(u), flat(m - t * .41, l, r - 2.5), flat(b - t * .82)]
        if c == 'N': areas += [bar(l), bar(r - t), [(l, u), (l + t + 1, u), (r, b), (r - t - 1, b)]]
        if c == 'D': areas += [bar(l), [(l, u), (r - 6, u), (r, u + 6), (r, b - 6), (r - 6, b), (l, b), (l, b - t * .82), (r - t - 2, b - t * .82), (r - t, b - 7), (r - t, u + 7), (r - t - 2, u + t * .82), (l, u + t * .82)]]
        if c == 'O': areas += [[(l + 5, u), (r - 5, u), (r, u + 5), (r, b - 5), (r - 5, b), (l + 5, b), (l, b - 5), (l, u + 5)]]
        if c == 'W': areas += [[(l, u), (l + t, u), (l + t + 2, b), (l + 3, b)], [(r - t, u), (r, u), (r - 3, b), (r - t - 2, b)], [(l + 3, b), (l + t + 3, b), (l + w / 2 + 2.6, u + 4), (l + w / 2 - 2.6, u + 4)], [(r - 3, b), (r - t - 3, b), (l + w / 2 - 2.6, u + 4), (l + w / 2 + 2.6, u + 4)]]
        if c == 'O': hole = [(l + t + 1.2, u + t * .82), (r - t - 1.2, u + t * .82), (r - t, u + t * .82 + 1.6), (r - t, b - t * .82 - 1.6), (r - t - 1.2, b - t * .82), (l + t + 1.2, b - t * .82), (l + t, b - t * .82 - 1.6), (l + t, u + t * .82 + 1.6)]
        x += w + gap
    slant = lambda area: [(px + (high - py) * lean, py) for px, py in area]
    im = shape(LOGO_WIDE, high, areas=[slant(a) for a in areas])
    if 'O' in text: ImageDraw.Draw(im).polygon([(px * BIG, py * BIG) for px, py in slant(hole)], 0)
    face = small(im); assert not face[:, LOGO_WIDE - 1:].any(), 'the logo is too wide: ' + text
    return coloured(np.pad(face, ((1, 1), (0, 0))))

# --- colours

def fade(*stops):
    """stops: (line, colour as three digits)"""
    out = []
    for (a, x), (b, y) in zip(stops, stops[1:]):
        for n in range(a, b): out.append(''.join('%x' % round(int(p, 16) + (int(q, 16) - int(p, 16)) * (n - a) / (b - a)) for p, q in zip(x, y)))
    return ['$' + c for c in out + [stops[-1][1]]]

GOLD = fade((0, 'fff'), (4, 'ff6'), (9, 'f90'), (10, 'a40'), (18, 'fd4')); LATE = fade((0, 'fff'), (4, 'f88'), (9, 'f11'), (10, '900'), (18, 'f55'))
KNEE = fade((0, 'fff'), (4, 'aff'), (12, '0af'), (13, '03a'), (22, '3df')); DOWN = fade((0, 'fff'), (4, 'ff6'), (12, 'f80'), (13, 'a10'), (22, 'fb2'))

def logo_lines(first, words, rows):
    """The face's colour on every line of the title, by line from the first."""
    out = ['$fff'] * (rows[-1] + 8 - first)
    for at, colours in ((words[0], KNEE), (words[1], DOWN), (rows[0], fade((0, 'ffc'), (7, 'fc2'))), (rows[1], fade((0, 'ff8'), (7, 'fa2')))): out[at - first:at - first + len(colours)] = colours
    return out

# the bottom panel: colours 17 to 27 to begin with, then one change on each of its lines
DASH = {17: '$2e4', 18: '$223', 19: '$fe3', 21: '$fa2', 22: '$223', 23: '$f22', 25: '$ff9', 26: '$112', 27: '$fff'}
CHROME = fade((0, 'fff'), (5, '6cf')); AMBER = fade((0, 'ffc'), (5, 'f80'))
DASH_MOVES = [(25, '$fe6'), (17, '$4f6'), (25, '$fc4'), (17, '$1c3'), (21, '$e70'), (25, '$fa2'), (23, '$c11'), (25, AMBER[0]), (21, '$cde')] + [m for i in range(6) for m in ((17, CHROME[i]), (25, AMBER[i]))] + [(17, '$fff')]

def top_copper():
    """For panel_top.i: the sky's bands, and for colours: the timer's on each line, and the text beside it by row. The labels say where the timer's are."""
    out = []; sides = {9: '$fff', 12: '$bdf', 18: '$9f9', 21: '$5d6'}
    for line in range(0, TOP + 27):
        n = line - TOP; moves = []
        if line in BANDS: moves += [('ch_band%d' % list(BANDS).index(line), 'COLOR00', BANDS[line])]
        if 8 <= n < 27: moves += [('ch_timer%d' % (n - 8), 'COLOR00+42', GOLD[n - 8])]
        if n in sides: moves += [(None, 'COLOR00+34', sides[n]), (None, 'COLOR00+50', sides[n])]
        if moves: out.append('\tdc.w\t((%d+$2c)<<8)|1,$fffe' % line)
        for name, register, colour in moves: out.append((name + ':' if name else '') + '\tdc.w\t%s,%s' % (register, colour))
    return out

# --- files

def planes(a):
    """for each line, the bits of plane 1 and those of plane 2, from the left, in words"""
    a = np.pad(a, ((0, 0), (0, -a.shape[1] % 16)))
    return [[int(w) for p in (0, 1) for w in np.frombuffer(np.packbits((line >> p) & 1).tobytes(), '>u2')] for line in a]
def words(a): return ['\tdc.w\t' + ','.join('$%04x' % w for w in line) for line in planes(a)]

def main(build, preview=None):
    logo = [word('KNEE'), word('DOWN')]
    timer = [coloured(digit(n, 15, TIMER_LINES, 4)) if n < 11 else np.zeros((TIMER_LINES, 16), int) for n in range(12)]
    speed = [coloured(digit(n, 10, SPEED_LINES, 2), False) if n < 11 else np.zeros((SPEED_LINES, 10), int) for n in range(12)]
    out = ['; made by games/racer/make_panel.py: do not edit', 'TIMER_LINES\tequ\t%d' % TIMER_LINES, 'SPEED_LINES\tequ\t%d' % SPEED_LINES, 'SMALL_LINES\tequ\t%d' % SMALL_LINES, 'LOGO_LINES\tequ\t%d' % LOGO_LINES]
    for name, pictures in (('panel_logo', logo), ('timer_digits', timer), ('speed_digits', speed), ('small_letters', [letter(chr(c)) for c in range(32, 91)])):
        out.append(name + ':'); [out.extend(words(p)) for p in pictures]
    dc = lambda name, l: out.extend([name + ':', '\tdc.w\t' + ','.join(l)])
    dc('timer_normal', GOLD); dc('timer_late', LATE); dc('timer_at', ['ch_timer%d-copper_head+2' % n for n in range(TIMER_LINES)])
    rows = dict(first=128, words=(128, 152), rows=(188, 200)); dc('logo_colours', logo_lines(**rows))
    out += ['TITLE_FIRST\tequ\t%d' % rows['first'], 'LOGO_2\tequ\t%d' % rows['words'][1], 'TITLE_ROW_1\tequ\t%d' % rows['rows'][0], 'TITLE_ROW_2\tequ\t%d' % rows['rows'][1], 'TITLE_COLOURS\tequ\t%d' % len(logo_lines(**rows))]
    dc('dash_colours', [x for r, c in DASH.items() for x in ('COLOR00+%d' % (r * 2), c)]); dc('dash_moves', [x for r, c in DASH_MOVES for x in ('COLOR00+%d' % (r * 2), c)])
    out += ['DASH_COLOURS\tequ\t%d' % len(DASH), 'DASH_MOVES\tequ\t%d' % len(DASH_MOVES), '']
    open(os.path.join(build, 'panel.i'), 'w').write('\n'.join(out)); open(os.path.join(build, 'panel_top.i'), 'w').write('\n'.join(['; made by games/racer/make_panel.py: do not edit'] + top_copper() + ['']))
    if preview:
        row = lambda l: np.hstack([np.pad(p, ((0, 0), (0, 2))) for p in l]); parts = [np.hstack(logo), row(timer), row(speed), row([letter(c) for c in 'SCORE 0123456789:.']), row([letter(c) for c in 'ABDFGHIJKLMNPQTUVWXYZ'])]
        w = max(p.shape[1] for p in parts); a = np.vstack([np.pad(p, ((0, 3), (0, w - p.shape[1]))) for p in parts])
        Image.fromarray(np.array([(90, 110, 90), (255, 170, 20), (10, 10, 50), (255, 255, 255)], np.uint8)[a]).resize((w * 5, len(a) * 5), 0).save(preview)

if __name__ == '__main__': main(*sys.argv[1:3])
