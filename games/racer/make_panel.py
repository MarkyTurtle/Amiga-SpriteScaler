#!/usr/bin/env python3
"""make_panel.py builddir [preview.png]: what panel.s shows, drawn here: the logo and three sizes of digits and letters, and the copper's colours.

Everything has the four colours of a hardware sprite: 0 transparent, 1 the face, whose colour the copper changes from line to line, 2 the dark edge,
3 a bright edge along the top. In panel.i:
  panel_logo        its two lines, LOGO_1_LINES and LOGO_2_LINES high: for each line three longs of plane 1, then three of plane 2
  timer_digits      16 x TIMER_LINES: two words a line, 0 to 9, a dash and an empty one
  speed_digits      10 x SPEED_LINES, the same way
  small_letters     4 x 6, a byte a line, space to Z
  timer_normal, timer_late, logo_colours, dash_colours, dash_moves
and in panel_top.i the copper instructions for the lines of the panel at the top."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

BIG = 8                                         # everything is drawn this much larger first
TOP, TIMER_LINES, SPEED_LINES, SMALL_LINES, LOGO_LINES, LOGO_WIDE = 2, 18, 12, 7, (15, 31), 96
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
    """as panel.s draws it: with a shadow, to the right and below"""
    out = np.zeros((SMALL_LINES, 5), int)
    if c in LETTERS:
        face = np.array([[x == '#' for x in line] for line in LETTERS[c].split()]); out[1:, 1:][face] = 2; out[:6, :4][face] = 1
    return out
def letter_bytes(c): return ','.join('$%x0' % int(line.replace('#', '1').replace('.', '0'), 2) for line in LETTERS.get(c, '.... ' * 6).split())

def word(text, high, t, wides, gap):
    """Thick leaning letters, high lines with their edge. t: how thick, wides: how wide each letter is, gap: between two."""
    high -= 2; m = high / 2; f = t * .84; c = t * .8; x = 1.0; areas = []; holes = []
    box = lambda l, u, r, b: [(l, u), (r, u), (r, b), (l, b)]
    def ring(l, u, r, b, square):       # with its corners cut off, but for those on the left if square
        k = 0 if square else c; i = 0 if square else c * .45; q = c * .45
        areas.append([(l + k, u), (r - c, u), (r, u + c), (r, b - c), (r - c, b), (l + k, b), (l, b - k), (l, u + k)])
        l, u, r, b = l + t, u + f, r - t, b - f
        holes.append([(l + i, u), (r - q, u), (r, u + q), (r, b - q), (r - q, b), (l + i, b), (l, b - i), (l, u + i)])
    for ch in text:
        w = wides[ch]; l, r, u, b = x, x + w, 0, high; x += w + gap; bar = lambda at: areas.append(box(at, u, at + t, b))
        if ch == 'I': bar(l)
        if ch == 'N': bar(l); bar(r - t); areas.append([(l, u), (l + t * 1.15, u), (r, b), (r - t * 1.15, b)])
        if ch == 'T': areas += [box(l, u, r, u + f), box((l + r - t) / 2, u, (l + r + t) / 2, b)]
        if ch == 'H': bar(l); bar(r - t); areas.append(box(l, m - f / 2, r, m + f / 2))
        if ch == 'E': bar(l); areas += [box(l, u, r, u + f), box(l, m - f / 2, r - t * .4, m + f / 2), box(l, b - f, r, b)]
        if ch in 'C[]A': bar(r - t if ch == ']' else l); areas += [box(l, u, r, u + f), box(l, b - f, r, b) if ch != 'A' else box(l, m, r, m + f)]
        if ch == 'A': bar(r - t)
        if ch == 'O': ring(l, u, r, b, False)
        if ch == 'X': areas += [[(l, u), (l + t * 1.2, u), (r, b), (r - t * 1.2, b)], [(r - t * 1.2, u), (r, u), (l + t * 1.2, b), (l, b)]]
        if ch == 'M': bar(l); bar(r - t); q = (l + r) / 2; areas += [[(l, u), (l + t * 1.1, u), (q + t * .5, high * .7), (q - t * .5, high * .7)], [(r - t * 1.1, u), (r, u), (q + t * .5, high * .7), (q - t * .5, high * .7)]]
        if ch == 'S': areas += [box(l, u, r, u + f), box(l, m - f / 2, r, m + f / 2), box(l, b - f, r, b), box(l, u, l + t, m), box(r - t, m, r, b)]
        if ch == 'L': bar(l); areas.append(box(l, b - f, r, b))
        if ch == 'P': ring(l, u, r, u + high * .66, True); bar(l)
        if ch == 'D': ring(l, u, r, b, True)
        if ch == 'R': ring(l, u, r, u + high * .62, True); bar(l); areas.append([(l + w * .38, u + high * .55), (l + w * .38 + t * 1.2, u + high * .55), (r + t * .1, b), (r - t * 1.15, b)])
    slant = lambda area: [(px + (high - py) * .28, py) for px, py in area]
    im = shape(LOGO_WIDE, high, areas=[slant(a) for a in areas]); d = ImageDraw.Draw(im)
    for hole in holes: d.polygon([(px * BIG, py * BIG) for px, py in slant(hole)], 0)
    face = small(im); assert not face[:, LOGO_WIDE - 1:].any(), 'the logo is too wide: ' + text
    return coloured(np.pad(face, ((1, 1), (0, 0))))

# --- colours

def fade(*stops):
    """stops: (line, colour as three digits)"""
    out = []
    for (a, x), (b, y) in zip(stops, stops[1:]):
        for n in range(a, b): out.append(''.join('%x' % round(int(p, 16) + (int(q, 16) - int(p, 16)) * (n - a) / (b - a)) for p, q in zip(x, y)))
    return ['$' + c for c in out + [stops[-1][1]]]

GOLD = fade((0, 'fff'), (4, 'ff6'), (9, 'f90'), (10, 'a40'), (17, 'fd4')); LATE = fade((0, 'fff'), (4, 'f88'), (9, 'f11'), (10, '900'), (17, 'f55'))

# The logo: two lines, the colours of each line, and how far to the right they are. LOGO_NOW is the one in the game
LOGO_NOW = 'slop'
def into_the_red(): return word('INTO THE', LOGO_LINES[0], 3.4, {'I': 3.4, 'N': 12, 'T': 10.5, 'O': 12, ' ': 3.5, 'H': 12, 'E': 10}, 1.7), word('RED', LOGO_LINES[1], 8.2, dict(R=26, E=23, D=26.5), 3.2)
def redacted():
    under = np.hstack([letter(c) for c in 'XMAS LEFTOVERS SLOP']); second = np.zeros((LOGO_LINES[1], LOGO_WIDE), int); second[:22] = word('RACER', 22, 5.4, dict(R=16, A=16, C=14, E=14), 2.2); second[24:, :under.shape[1]] = under
    return word('[REDACTED]', LOGO_LINES[0], 2.5, {'[': 4, ']': 4, 'R': 7.8, 'E': 6.8, 'D': 8, 'A': 8, 'C': 6.8, 'T': 7.5}, 2), second
def slop():
    """for the time being: XMAS AI Slop - Racer"""
    return word('XMAS AI SLOP', LOGO_LINES[0], 2.4, {'X': 7.6, 'M': 9.4, 'A': 7.2, 'S': 6.6, ' ': 1.6, 'I': 2.4, 'L': 5.8, 'O': 7.2, 'P': 7}, 1.5), word('RACER', LOGO_LINES[1], 5.6, dict(R=16, A=16, C=14, E=14), 2.2)
GOLD_LINE = fade((0, 'fff'), (3, 'ff8'), (7, 'fb0'), (8, 'b50'), (14, 'fe4'))
LOGOS = {'red': (into_the_red, (GOLD_LINE, fade((0, 'fff'), (4, 'f99'), (9, 'f33'), (16, 'e00'), (17, '700'), (30, 'f44'))), (92, 128)),
         'slop': (slop, (GOLD_LINE, fade((0, 'fff'), (4, 'f99'), (9, 'f33'), (16, 'e00'), (17, '700'), (30, 'f44'))), (112, 112)),
         'redacted': (redacted, (GOLD_LINE, fade((0, 'fff'), (3, 'f99'), (7, 'f33'), (11, 'e00'), (12, '700'), (22, 'f44')) + ['$fff', '$fff', '$dff', '$bef', '$aef', '$9df', '$8df', '$8df']), (112, 112))}
LOGO = LOGOS[LOGO_NOW][1]

def logo_lines(first, words, rows):
    """The face's colour on every line of the title, by line from the first."""
    out = ['$fff'] * (TABLE[-1] + 8 - first)
    for at, colours in ((words[0], LOGO[0]), (words[1], LOGO[1]), (rows[0], fade((0, 'ffc'), (7, 'fc2'))), (rows[1], fade((0, 'ff8'), (7, 'fa2')))): out[at - first:at - first + len(colours)] = colours
    return out

TITLE_AT = 78                                   # the first line of the logo, and of the table
TABLE = [TITLE_AT] + [TITLE_AT + 14 + 11 * n for n in range(5)] + [TITLE_AT + 72] + [TITLE_AT + 90 + 11 * n for n in range(3)]          # the lines of the table's rows, and of three more under the options
def table_lines():
    out = ['$fff'] * (TABLE[-1] + 8 - TABLE[0])
    for at, a, b in zip(TABLE, ('ff8', 'ffc', 'fff', 'fdb', 'bdf', 'bdf', 'ffc') + ('dfd',) * 3, ('f60', 'fb0', 'abd', 'e85', '7bf', '7bf', 'fc2') + ('5c7',) * 3): out[at - TABLE[0]:at - TABLE[0] + 8] = fade((0, a), (7, b))
    return out

# the bottom panel: colours 17 to 27 to begin with, then one change on each of its lines
DASH = {17: '$2e4', 18: '$223', 19: '$fe3', 21: '$fa2', 22: '$223', 23: '$f22', 25: '$ff9', 26: '$112', 27: '$fff'}
CHROME = fade((0, 'fff'), (5, '6cf')); AMBER = fade((0, 'ffc'), (5, 'f80'))
DASH_MOVES = [(25, '$fe6'), (17, '$4f6'), (25, '$fc4'), (17, '$1c3'), (21, '$e70'), (25, '$fa2'), (23, '$c11'), (25, AMBER[0]), (21, '$cde')] + [m for i in range(6) for m in ((17, CHROME[i]), (25, AMBER[i]))] + [(17, '$fff')]

def top_copper():
    """For panel_top.i: the sky's bands, and for colours: those of the two rows of text, the timer's on each line, and those of the small letters beside it. The labels say where the timer's are."""
    out = []; sides = {18: '$9f9', 21: '$5d6'}; row = fade((0, 'fff'), (2, 'ffc'), (7, 'fb0')); word = fade((0, 'fff'), (3, '8df'))
    for line in range(0, TOP + 18 + TIMER_LINES):
        n = line - TOP; moves = []
        if line in BANDS: moves += [('ch_band%d' % list(BANDS).index(line), 'COLOR00', BANDS[line])]
        if 0 <= n < 8 and n % 2 == 0: moves += [(None, 'COLOR00+%d' % r, word[n // 2]) for r in (34, 42, 50)]          # the words
        if 9 <= n < 17: moves += [(None, 'COLOR00+%d' % r, row[n - 9]) for r in (34, 42, 50)]          # and what they are for
        if n >= 18: moves += [('ch_timer%d' % (n - 18), 'COLOR00+42', GOLD[n - 18])]
        if n in sides: moves += [(None, 'COLOR00+34', sides[n])]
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
    logo = LOGOS[LOGO_NOW][0]()
    timer = [coloured(digit(n, 15, TIMER_LINES, 4)) if n < 11 else np.zeros((TIMER_LINES, 16), int) for n in range(12)]
    speed = [coloured(digit(n, 10, SPEED_LINES, 2), False) if n < 11 else np.zeros((SPEED_LINES, 10), int) for n in range(12)]
    out = ['; made by games/racer/make_panel.py: do not edit', 'TIMER_LINES\tequ\t%d' % TIMER_LINES, 'SPEED_LINES\tequ\t%d' % SPEED_LINES, 'SMALL_LINES\tequ\t%d' % SMALL_LINES, 'LOGO_1_LINES\tequ\t%d' % LOGO_LINES[0], 'LOGO_2_LINES\tequ\t%d' % LOGO_LINES[1]]
    for name, pictures in (('panel_logo', logo), ('timer_digits', timer), ('speed_digits', speed)):
        out.append(name + ':'); [out.extend(words(p)) for p in pictures]
    out += ['small_letters:'] + ['\tdc.b\t' + letter_bytes(chr(c)) for c in range(32, 91)]
    dc = lambda name, l: out.extend([name + ':', '\tdc.w\t' + ','.join(l)])
    dc('timer_normal', GOLD); dc('timer_late', LATE); dc('timer_at', ['ch_timer%d-copper_head+2' % n for n in range(TIMER_LINES)])
    rows = dict(first=TITLE_AT, words=(TITLE_AT, TITLE_AT + 17), rows=(TITLE_AT + 60, TITLE_AT + 72)); dc('logo_colours', logo_lines(**rows)); dc('table_colours', table_lines()); assert len(table_lines()) == len(logo_lines(**rows)) and TABLE[0] == rows['first']; dc('table_lines', ['%d+$2c' % n for n in TABLE])
    out += ['TITLE_FIRST\tequ\t%d' % rows['first'], 'LOGO_2\tequ\t%d' % rows['words'][1], 'LOGO_1_X\tequ\t%d' % LOGOS[LOGO_NOW][2][0], 'LOGO_2_X\tequ\t%d' % LOGOS[LOGO_NOW][2][1], 'TITLE_ROW_1\tequ\t%d' % rows['rows'][0], 'TITLE_ROW_2\tequ\t%d' % rows['rows'][1], 'TITLE_COLOURS\tequ\t%d' % len(logo_lines(**rows))]
    dc('dash_colours', [x for r, c in DASH.items() for x in ('COLOR00+%d' % (r * 2), c)]); dc('dash_moves', [x for r, c in DASH_MOVES for x in ('COLOR00+%d' % (r * 2), c)])
    out += ['DASH_COLOURS\tequ\t%d' % len(DASH), 'DASH_MOVES\tequ\t%d' % len(DASH_MOVES), '']
    open(os.path.join(build, 'panel.i'), 'w').write('\n'.join(out)); open(os.path.join(build, 'panel_top.i'), 'w').write('\n'.join(['; made by games/racer/make_panel.py: do not edit'] + top_copper() + ['']))
    if preview:
        row = lambda l: np.hstack([np.pad(p, ((0, 0), (0, 2))) for p in l]); parts = [*logo, row(timer), row(speed), row([letter(c) for c in 'SCORE 0123456789:.']), row([letter(c) for c in 'ABDFGHIJKLMNPQTUVWXYZ'])]
        w = max(p.shape[1] for p in parts); a = np.vstack([np.pad(p, ((0, 3), (0, w - p.shape[1]))) for p in parts])
        Image.fromarray(np.array([(90, 110, 90), (255, 170, 20), (10, 10, 50), (255, 255, 255)], np.uint8)[a]).resize((w * 5, len(a) * 5), 0).save(preview)

if __name__ == '__main__': main(*sys.argv[1:3])
