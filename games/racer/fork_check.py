#!/usr/bin/env python3
"""fork_check.py racer.hunks main.lst: both roads of a fork are where they should be, and the rectangles of tunnels and bridges.

Runs draw_second_road and floor_update on an emulated 68000 for a few hundred places before and after a split, and compares every line with the shape worked out here: two roads that bend away from
each other from the fork on, by SPLIT_BEND * d * d / z. An edge may be up to EDGE pixels from where it should be."""
import os, random, re, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '../../engine/tests'), os.path.join(HERE, '../../engine/tools')]
import machine68k as mk, make_floor as mf
from link import link

BEND, EDGE, HALF, KERB, H = 3200, 3, mf.ROAD_HALF, mf.ROAD_HALF + mf.KERB, mf.ROAD_HEIGHT
FIRST, ROWS, GAP, PLANE, LANES = 4, 256 - mf.HORIZON, 4, 44, 1200          # FIRST_ROW, lines below the horizon, the guard word, PLANE_ROW, SPLIT_LANES
program = link(open(sys.argv[1], 'rb').read(), 0x400, None); start = program.where
label = {}; waiting = []                          # a label on a line of its own has the address of the next line with one
for line in open(sys.argv[2]):
    at, name = re.match(r'([0-9A-F]{2}):([0-9A-F]{8})', line), re.match(r'.{27,40}?\s*\d+: (\w+):', line)
    if name: waiting.append(name[1])
    if at: label.update({n: start[int(at[1], 16)] + int(at[2], 16) for n in waiting}); waiting = []
m = mk.Machine(mk.CPUType.M68000, 2048); cpu, mem, R = m.cpu, m.mem, mk.Register; mem.w_block(0x400, program.contents)
END, STACK, SCREEN, CLEARS, VIEW, LIST = 0x300, 0x1f0000, 0x100000, 0x110000, 0x120000, 0x130000; mem.w16(END, 0x60fe)
put = lambda name, v: mem.w16(label[name], v & 0xffff)

def call(name, **regs):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(label[name]); n = 0
    for r, v in regs.items(): cpu.w_reg(getattr(R, r), v)
    while cpu.r_pc() != END: n += cpu.execute(200).cycles; assert n < 400000, name
    return n

def row_at(d): return ROWS if d <= H * 256 // ROWS + 1 else max(FIRST, (d // 2 + H * 256) // d)
def like(seen, art, column):
    c = int(np.floor(column)); low, high = 1 - mf.BESIDE, mf.ROW_W - 320 + mf.BESIDE; art = np.pad(art, mf.BESIDE); return any((seen == art[p:p + 320]).all() for p in range(max(low, c - 1) + mf.BESIDE, min(high, c + 2) + mf.BESIDE + 1))

art = [[mf.road_row(i, o) for o in (0, 1)] for i in range(mf.ROWS)]; scale = [mf.scale(r, H) for r in range(mf.ROWS)]; depth = [mf.depth(r, H) for r in range(mf.ROWS)]
call('split_colours'); far_colours = mem.r32(label['road_floor'] + 8); colour = lambda row, n: mem.r16(far_colours + 16 * min(row, mf.FAR_ROWS) + 2 * n) & 0xfff
rnd = random.Random(1986); most = [0, 0]; x = np.arange(320); far = np.full(320, True)
cases = [(z, 0, 1, 7) for z in range(3999, -1249, -75)] + [(rnd.randrange(-1249, 4000), rnd.randrange(-150, 151), rnd.choice((-1, 1)), rnd.choice((7, 2))) for _ in range(240)]
put('fork_on', 1); put('split_shown', 1)
for z, cx, side, kerb in cases:
    passed = z <= 0; cz = rnd.randrange(65536); fork, lanes = row_at(z), row_at(z + LANES); name = 'fork at %d, x %d, side %d, camera z %d: row ' % (z, cx, side, cz)
    mem.w32(label['fork_z'], z & 0xffffffff); mem.w8(label['fork_passed'], 255 * passed)
    for n, v in dict(camera_x=cx, camera_z=cz, front_side=side, kerb_colour=kerb, fork_row=fork, lanes_row=lanes).items(): put(n, v)
    def aside(row):
        """How far the two roads are from straight ahead there: the one on the back playfield, and the other."""
        d = depth[row]
        if passed: return -side * BEND * d / 65536, side * BEND * (d - 4 * z + 2 * z * z / d) / 65536
        away = BEND * (d - 2 * z + z * z / d) / 65536 * (row < fork); return -side * away, side * away
# the one that is drawn
    mem.w_block(SCREEN, bytes(256 * 3 * PLANE)); mem.w32(label['back_buffer'], SCREEN); most[0] = max(most[0], call('draw_second_road', A1=SCREEN, A4=CLEARS, A6=0xdff000))
    bits = np.unpackbits(np.frombuffer(bytes(mem.r_block(SCREEN, 256 * 3 * PLANE)), np.uint8)).reshape(256, 3, PLANE * 8); assert not bits[:, :, :8 * GAP].any(), 'beside the screen: ' + name
    seen = (bits[:, 0] + 2 * bits[:, 1] + 4 * bits[:, 2])[mf.HORIZON:, 8 * GAP:]
    for row in range(FIRST + 1, ROWS):          # (the first is further away than Z_MAX, where distance stops counting)
        s, (a, b) = scale[row], aside(row); first, second = (160 - cx * s + v for v in (a, b)); odd = depth[row] + cz >> 7 & 1; want = np.zeros(320, int); off = side * (x + 0.5 - first)
        if row < fork:
            d = abs(x + 0.5 - second); want[d < KERB * s] = 4 if odd else kerb; want[d < HALF * s] = 3; want[off < HALF * s] = 0
        sure = np.ones(320, bool)
        for e in (second - KERB * s, second - HALF * s, second + HALF * s, second + KERB * s, first + side * HALF * s): sure &= abs(x + 0.5 - e) > EDGE
        assert (seen[row] == want)[sure].all(), name + '%d: %s, not %s' % (row, seen[row][sure][(seen[row] != want)[sure]][:9], want[sure][(seen[row] != want)[sure]][:9])
    at = cpu.r_reg(R.A4); cleared = np.zeros((256 * 3, PLANE * 4 // 8), bool)
    for q in range(CLEARS, at, 8):
        to, mod, size = struct.unpack('>LHH', mem.r_block(q, 8)); wide = size & 63
        for k in range(size >> 6): p = to - SCREEN + k * (wide * 2 + mod); cleared[p // PLANE, p % PLANE // 2:p % PLANE // 2 + wide] = True
    words = bits.reshape(256 * 3, PLANE // 2, 16).any(2); assert not (words & ~cleared).any(), 'not all of it will be cleared: ' + name
# the other
    mem.w_block(VIEW, struct.pack('>hHhhhhh', cx, cz, H, mf.HORIZON, -side * BEND if passed else 0, 0, 0)); mem.w_block(LIST + mf.LINES * 32 + 32, struct.pack('>H', mf.LINES) + bytes(100))
    most[1] = max(most[1], call('floor_update', A0=LIST, A1=label['road_floor'], A2=VIEW, A6=0x12345678)); at = cpu.r_reg(R.D0)
    for i in range(mf.LINES):
        scroll, modulo, c0, c10, c11 = (mem.r16(LIST + 32 * i + k) for k in (6, 10, 14, 18, 22)); row = i + mf.FLOOR_FIRST - mf.HORIZON
        if row > FIRST:
            raw = np.frombuffer(bytes(mem.r_block(at, 42)) + bytes(mem.r_block(at + 128, 42)), np.uint8).reshape(2, 42); b = np.unpackbits(raw, axis=1); s = 16 - (scroll >> 4 & 15); line = b[0, s:s + 320] + 2 * b[1, s:s + 320]; odd = depth[row] + cz >> 7 & 1
            shift = cx * scale[row] - aside(row)[0]; shift = max(-160 - mf.FAR_ASIDE, min(160 + mf.FAR_ASIDE, shift)) if row < mf.FAR_ROWS else shift          # (then it is out of sight)
            assert like(line, art[row][odd], mf.ROAD_CENTRE - 160 + shift), 'the floor: ' + name + str(row)
            assert (c0 & 0xfff, c10 & 0xfff) == (colour(row, 4 * odd), colour(row, 4 * odd + 2)), 'colours: ' + name + str(row)
            lane = row < lanes or row >= fork
            if min(abs(row - lanes), abs(row - fork)) > 2 or row < mf.FAR_ROWS - 2: assert c11 & 0xfff == colour(row, 4 * odd + (3 if lane or odd else 2)), 'lane lines: ' + name + str(row)
        at += 42 + ((modulo + 32768 & 65535) - 32768)
print('fork: both roads right in %d places; at most %d cycles for one and %d for the other' % (len(cases), *most))

# what tunnels and bridges are made of: rectangles by the blitter, of any size, with their edges at any pixel. The edges' masks are the same as for the road
class Blitter:
    def __init__(self):
        self.g = {}; mem.set_special_range_read_funcs(0xdf0000, 1, lambda a: 0, lambda a: 0, lambda a: 0); mem.set_special_range_write_funcs(0xdf0000, 1, lambda a, v: None, self.w16, lambda a, v: (self.w16(a, v >> 16), self.w16(a + 2, v & 0xffff)))
    def w16(self, a, v):
        g = self.g; r = a & 0x1fe; g[r] = v
        if r != 0x58: return
        words, lines = v & 63, v >> 6; mode = g[0x40]; to = g[0x54] << 16 | g[0x56]; mod = (g[0x66] + 32768 & 65535) - 32768; assert mode in (0x3fa, 0x30a, 0x1ff, 0x100), hex(mode)
        for k in range(lines):
            for w in range(words):
                a = 0xffff & (g[0x44] if w == 0 else 0xffff) & (g[0x46] if w == words - 1 else 0xffff); at = to + 2 * w
                mem.w16(at, 0xffff if mode == 0x1ff else 0 if mode == 0x100 else mem.r16(at) | a if mode == 0x3fa else mem.r16(at) & ~a)
            to += words * 2 + mod
chips = Blitter(); call('fill_ready', A6=0xdff000); boxes = 0
for over in (0, 255):
    mem.w8(label['over_light'], over)
    for k in range(400):
        left, top, planes = rnd.randrange(-60, 330), rnd.randrange(-20, 250), rnd.randrange(1, 8); right, bottom = left + rnd.choice((rnd.randrange(1, 40), rnd.randrange(1, 360))), top + rnd.choice((rnd.randrange(1, 14), rnd.randrange(1, 90)))
        was = bytes(rnd.randrange(256) for _ in range(3 * PLANE)) * 256; mem.w_block(SCREEN, was); call('fill_box', D0=left & 0xffff, D1=right & 0xffff, D2=top & 0xffff, D3=bottom & 0xffff, D4=planes, A1=SCREEN, A6=0xdff000)
        want = np.unpackbits(np.frombuffer(was, np.uint8)).reshape(256, 3, PLANE * 8).copy(); area = np.s_[max(0, top):max(0, bottom), max(0, left) + 8 * GAP:max(0, min(320, right)) + 8 * GAP]
        for p in range(3):
            if planes >> p & 1: want[area[0], p, area[1]] = 1
            elif over: want[area[0], p, area[1]] = 0
        assert (np.unpackbits(np.frombuffer(bytes(mem.r_block(SCREEN, 256 * 3 * PLANE)), np.uint8)).reshape(want.shape) == want).all(), 'a rectangle from %d, %d to %d, %d, planes %d, over %d' % (left, top, right, bottom, planes, over); boxes += 1
print('rectangles of tunnels and bridges: %d right' % boxes)

# the display, as the copper list has it: where on every line is the first pixel of every plane in memory, on an old machine; and on one with the AGA chips, where fetch.s has other ways to fetch it?
def shown(at):
    regs = {0x108: 0, 0x10a: 0, 0x102: 0, 0x92: 0x30, 0x94: 0xd0, 0x1fc: 0, 0x100: 0x200}; now = 44 * 227; later = [(0, 0)] * 2; moves = []; jump = None
    regs[0x108] = mem.r16(label['screen_mod'])
    for _ in range(5000):
        a, b = mem.r16(at), mem.r16(at + 2); at += 4
        if a & 1:
            if (a, b) == (0xffff, 0xfffe): break
            assert b == 0xfffe; line = a >> 8; line += 256 * (line < now // 227 - 100); now = max(now, line * 227 + (a & 0xfe)) + 2
        else:
            now += 4; r = a & 0x1fe; moves.append((now, r, b))
            if r in (0x84, 0x86, 0x80, 0x82): regs[-r] = b
            if r in (0x88, 0x8a): r -= 8; at = regs[-(0x80 if r == 0x80 else 0x84)] << 16 | regs[-(0x82 if r == 0x80 else 0x86)]
    else: raise AssertionError('the copper list does not end')
    moves.sort(key=lambda m: m[0]); out = []; k = 0; point = [0] * 6
    def until(t):
        nonlocal k
        while k < len(moves) and moves[k][0] <= t:
            _, r, v = moves[k]; k += 1; regs[r] = v
            if 0xe0 <= r < 0xf8: p = (r - 0xe0) // 4; point[p] = point[p] & 0xffff | v << 16 if r % 4 == 0 else point[p] & ~0xffff | v
    for y in range(44, 44 + 256):
        until(y * 227 + regs[0x92]); start, stop, mode = regs[0x92], regs[0x94], regs[0x1fc] & 3; unit = 16 if mode else 8; assert mode in (0, 1) and (start, stop) == ((0x28, 0xc8) if mode else (0x30, 0xd0)), 'line %d: fetched from $%x to $%x' % (y, start, stop); count = (stop - start) // unit + 1; long = count * (4 if mode else 2)
        planes = regs[0x100] >> 12 & 7; two = regs[0x100] & 0x400; until(y * 227 + 0x38); s = regs[0x102]; assert long == (44 if mode else 42)
        for p in range(planes): assert point[p] % (4 if mode else 2) == 0, 'line %d, plane %d is at $%x' % (y, p, point[p])
        delay = lambda p: (s >> 4 & 15 | (16 if mode and s & 0x4000 else 0)) if p & 1 and two else 0
        out.append([point[p] * 8 + (32 if mode else 16) - delay(p) for p in range(planes)]); assert not mode or s & 0xbf0f == 0
        until(y * 227 + stop + unit)
        for p in range(planes): point[p] += long + (regs[0x10a if p & 1 else 0x108] + 32768 & 65535) - 32768
    return out
aga = False; WIDE, FMODES = 0x140000, set(); mem.w32(label['floor_view'], VIEW); mem.w32(label['game_floor'], label['road_floor']); mem.w16(label['split_shown'], 0); views = []; hub = label['ch_wide'] - label['copper_head']
for _ in range(60): views.append(struct.pack('>hHhhhhh', rnd.randrange(-200, 200), rnd.randrange(65536), H, mf.HORIZON, rnd.randrange(-6000, 6000), rnd.choice((0, 0, rnd.randrange(-200, 600))), rnd.randrange(512)))
def look():
    out = []
    for k, view in enumerate(views):
        for wide in ((0, 13) if aga else (0,)): mem.w_block(VIEW, view); mem.w16(LIST + hub + 2, wide if k % 7 else 0); call('update_floor_list', A1=LIST, A6=0xdff000); out.append((k, wide, shown(LIST)))
    return out
first = lambda: (call('build_copper', D2=SCREEN, A1=LIST), mem.w32(label['copper_first'], 0xfffffffe))
first(); old = {k: v for k, _, v in look()}; aga = True; mem.w8(label['aga'], 1); mem.w16(0x10, 0); mem.w32(0x10, END); call('fetch_setup'); first(); n = 0
for k, wide, v in look():
    for y, (a, b) in enumerate(zip(old[k], v)): assert a == b or all(p == q or not any(mem.r_block(int(p) // 8, 40)) and not any(mem.r_block(int(q) // 8, 40)) for p, q in zip(a, b)), 'view %d, wide %d, line %d: planes at %s, not %s' % (k, wide, y, [q / 8 for q in b], [q / 8 for q in a]); n += 1
print('fetch: %d lines are the same on a machine with the AGA chips' % n)
