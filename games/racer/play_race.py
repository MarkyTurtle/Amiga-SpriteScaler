#!/usr/bin/env python3
"""play_race.py disk.adf racer.hunks main.lst [races]: ride whole races on an emulated 68000, with models of the blitter, the vertical blank, the
disk, the sound channels and the joystick.

Every blit must stay inside a screen that is not being shown, everything drawn must be cleared before the next picture goes there, and none may start while another is running. There must be no
exception, nor may anything be written over the program. The interrupts come at random moments. Three kinds of MACHINE, in the environment, show different scenery. The rider keeps to the road as well as
he can, which does not save him from the rivals. In every second race he goes left or right at each fork as ROUTE says. In every second race he is given more time, so that he gets to the end, and the cup;
but at one checkpoint the time runs out just before the line."""
import os, random, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '../../engine/tests'), os.path.join(HERE, '../../engine/tools')]
import machine68k as mk, numpy as np
from floppy import Drive
from link import link

FRAME = 100000                                  # cycles the CPU gets in a fiftieth of a second, about, with the display and the blitter busy
SPARE = 34                                      # an image may start in the column to the left of the screen, and end a line on
adf, hunks = (open(p, 'rb').read() for p in sys.argv[1:3]); races = int(sys.argv[4]) if len(sys.argv) > 4 else 1
machine = os.environ.get('MACHINE', 'plain'); other = None if machine == 'plain' else 0xc00020         # 'expanded': 512K of other memory, with code and tables in it. 'fast': more chip memory as well
address = 0x400; program = link(hunks, address, other); home = other or address; start = program.where; bss, size = program.empty, program.size
label = {name: start[int(h, 16)] + int(at, 16) for h, at, name in re.findall(r'^([0-9A-F]{2}):([0-9A-F]{8})[^\n:]*: (\w+):', open(sys.argv[3]).read(), re.M)}
def at(pc): name = max((a, n) for n, a in label.items() if a <= pc); return '%s+$%x' % (name[1], pc - name[0])

m = mk.Machine(mk.CPUType.M68000, 16384); cpu, mem, R = m.cpu, m.mem, mk.Register
mem.w_block(home, program.contents[:program.movable]); mem.w_block(address + program.movable, program.contents[program.movable:]); mem.w_block(bss, bytes(size)); mem.w32(home + 8, 0x80000)
if other: mem.w32(home + 20, 0x80000 if machine == 'fast' else address); mem.w32(home + 24, 0x80000 if machine == 'fast' else program.movable)
mem.w16(0x300, 0x60fe)
for v in range(2, 64): mem.w32(v * 4, 0x300)

PLANE_ROW = 44; LINE_ROW = 3 * PLANE_ROW          # bytes: engine.i
class Chips(Drive):
    """The custom chips, as far as the game uses them."""
    def __init__(self):
        super().__init__(mem, adf, 0, 5); self.regs = {}; self.requests = self.enabled = 0; self.now = self.busy = 0; self.joy = self.mouse = 0; self.button_2 = self.left = self.right = False; self.fire = False; self.shown = None; self.blits = 0; self.running = False; self.sound = [{6: 0, 8: 0} for _ in range(4)]; self.heard = set()
    def finish(self):
        if self.running and self.now >= self.busy: self.running = False; self.requests |= 0x40
    def r16(self, a):
        r = a & 0x1fe
        if r == 0x02: self.now += 10; self.finish(); return 0x4000 if self.running else 0          # (time goes by for a program that waits)
        if r in (4, 6): line = int((self.now - blank + FRAME) * 313 / FRAME); return line >> 8 if r == 4 else line << 8 & 0xffff
        if r == 0x1e: return self.requests & ~2 | (2 if self.done else 0)
        if r == 0x0a: return self.mouse
        if r == 0x7c: return 0xf8 if machine == 'fast' else 0xffff          # Lisa: the fast machine has the AGA chips
        if r == 0x16: return 0xff00 & ~(0x4000 if self.button_2 else 0) & ~(0x400 if self.right else 0)
        return self.joy if r == 0x0c else super().r16(a)
    def w16(self, a, v):
        r = a & 0x1fe; self.regs[r] = v; self.finish()
        assert not (self.running and 0x40 <= r < 0x76 and r != 0x58), 'register $%x of the blitter written while it was running' % r
        if 0xa0 <= r < 0xe0 and r & 15 in (6, 8): self.sound[(r >> 4) - 10][r & 15] = v; self.heard.add((get('phase') if 'phase' in label else 0, (r >> 4) - 10, self.sound[(r >> 4) - 10][6])) if self.sound[(r >> 4) - 10][8] else None
        if r in (0x9a, 0x9c):
            name = 'enabled' if r == 0x9a else 'requests'; old = getattr(self, name); setattr(self, name, old | v & 0x7fff if v & 0x8000 else old & ~v)
        assert not (self.running and r in (0x88, 0x8a)), 'the copper restarted while the blitter was running'
        if r == 0x96 and v == 0x8400:                                       # drawing starts
            k = next(i for i in range(3) if mem.r32(label['back_buffer']) == screens[i]); assert not self.dirty[k].any(), 'not everything has been cleared: at %s' % np.flatnonzero(self.dirty[k])[:9]
        if r == 0x86: self.shown = self.regs[0x84] << 16 | v
        if r == 0x58: self.blit(v)
        super().w16(a, v)
    def c8(self, a):
        if a == 0xdff016: return self.r16(a) >> 8
        v = super().c8(a); return v & ~(0x80 if self.fire else 0) & ~(0x40 if self.left else 0) if a == 0xbfe001 else v
    def line(self, v):
        """Line mode: every pixel must be on the screen, and is something that has to be cleared again."""
        g = self.regs; to = g[0x54] << 16 | g[0x56]; long = v >> 6; assert v & 63 == 2 and g[0x40] >> 8 & 15 == 0xb and g[0x60] == g[0x66] == LINE_ROW, 'not a line'
        signed = lambda n: (n + 32768 & 65535) - 32768; k = next(i for i, s in enumerate(screens) if s <= to < s + screen); assert self.shown != coppers[k] and not self.running, 'a line on the screen that is being shown, or while the blitter was running'
        x, a, code, step, back = (to - screens[k]) % PLANE_ROW * 8 - 16 + (g[0x40] >> 12), signed(g[0x52]), g[0x42] >> 2 & 7, signed(g[0x62]), signed(g[0x64]); at, minus = to - (to - screens[k]) % PLANE_ROW, bool(g[0x42] & 0x40); assert minus == (a < 0), 'the sign bit is wrong'
        down = lambda: (0, LINE_ROW if not (code & 1 if code < 4 else code & 2) else -LINE_ROW); aside = lambda: ((-1 if code & (2 if code < 4 else 1) else 1), 0)
        for _ in range(long):
            assert 16 <= x < 336 and screens[k] <= at < screens[k] + screen, 'a line leaves the screen: column %d, %d' % (x - 16, (at - screens[k]) // LINE_ROW); self.dirty[k][(at - screens[k] + SPARE + 2 + x // 16 * 2) // 2] |= g[0x40] & 0xff != 0x0a
            for main in ((True, False) if a >= 0 else (True,)): dx, dy = (down() if main else aside()) if code < 4 else (aside() if main else down()); x += dx; at += dy
            a += back if a >= 0 else step
        self.now += long * 8; self.busy = self.now; self.running = True; self.blits += 1; self.lines = getattr(self, 'lines', 0) + 1
    def blit(self, v):
        if self.regs.get(0x42, 0) & 1: return self.line(v)
        g = self.regs; words, lines = v & 63 or 64, v >> 6 or 1024; to = g[0x54] << 16 | g[0x56]; mod = (g[0x66] + 32768 & 65535) - 32768; end = to + (lines - 1) * (words * 2 + mod) + words * 2; self.finish()
        name = 'a blit of %d x %d to $%x-$%x: ' % (words, lines, to, end)
        assert not self.running, name + 'another was running'
        if g[0x40] == 0x9f0:          # the bike's picture into the chains of the weather
            w_at, w_from = area + equ['SET_SIZE'] - equ['WEATHER_SIZE'], g[0x50] << 16 | g[0x52]; assert w_at <= to and end <= w_at + equ['WEATHER_SIZE'] and mod >= 0, name + 'not where the weather is'
            for k in range(lines): mem.w_block(to + k * (words * 2 + mod), bytes(mem.r_block(w_from + k * (words * 2 + g[0x64]), words * 2)))
            self.running = True; self.busy = self.now = self.now + 4 * words * lines; self.blits += 1; self.copied = getattr(self, 'copied', 0) + 1; return
        k = max((i for i, s in enumerate(screens) if s - SPARE <= to and end <= s + screen + SPARE), key=lambda i: (self.shown != coppers[i], screens[i] <= to < screens[i] + screen), default=None)          # (a line at the end of one could be the first of the next)
        assert k is not None and mod >= 0, name + 'outside the screens'
        assert self.shown != coppers[k], name + 'on the screen that is being shown'
        first = (to - screens[k] + SPARE) // 2; places = first + np.arange(lines)[:, None] * (words + mod // 2) + np.arange(words); self.dirty[k][places] = bool(g[0x40] & 0x0e00) if g[0x40] & 0xfff != 0x30a else self.dirty[k][places]          # what is drawn has to be cleared again
        self.running = True; time = words * lines * max(4, 2 * bin(g[0x40] & 0xf00).count('1')); self.busy = self.now + time
        if g[0x40] & 0x0e00: self.now = self.busy                          # it leaves the CPU nothing
        self.blits += 1

gfx, gfx_end = label['player_gfx'], label['player_gfx'] + os.path.getsize(os.path.join(os.path.dirname(sys.argv[3]), 'player.spr'))     # (the last of what is loaded at the start)
route = os.environ.get('ROUTE', 'LRLRL-'); second = range(5)          # left or right at each fork, in every second race. Then H for the side road from the last stage, or - for the finish. Between them, the routes in build.sh go everywhere
screens, coppers = ([label[n + c] for c in 'abc'] for n in ('screen_', 'copper_')); screen = screens[1] - screens[0]; ms_tree = [[0], [7, 12], [9, 15, 10], [11, 14, 4, 18], [2, 3, 1, 8, 5], [16, 17, 13, 19, 20, 21]]; chips = Chips(); chips.dirty = [np.zeros((screen + 2 * SPARE) // 2 + 2, bool) for _ in range(3)]
get = lambda n: mem.r16s(label[n]); rnd = random.Random(1987); blank = FRAME; frames = late = over = 0; turned = set(); masked = set(); excused = False; tiers = set(); ways = []; forks = set(); stages = []; ended = []; seen = set(); last = rolled = last_end = 0; walls = strange = snowed = 0; mouths = set(); looks = set(); bridges = set(); flashes = 0; gates = set(); typed = set(); saved = {}; ridden = set(); menu = set(); falls = set(); idle = 0; act = None; rich = machine == 'expanded' and route[0] == 'L'; need = {'plain': [1, 1, 2, 2], 'fast': [0, 1], 'expanded': [1, 3, 3, 3] + [4] * rich}[machine];          # rich: 25 pictures a second and more on them (rich.s)
wanted = {'plain': bytes([0, 2, 0, 0, 0, 0, 1, 0]), 'fast': bytes([1, 0, 0, 0, 0, 0, 2, 0]), 'expanded': bytes([0, 1, 0, 3, rich, 0, 1, 0])}[machine]; kept = 0; gates_at = []; slipped = set(); aimed = {}; finer = {}; swapped = swapped_at = dry = wet = 0; unlucky = False; boats = {}; sailed = 0; coasts = set(); waves = set(); songs = set(); sung = None; unsaved = lambda: typed - set(saved); maps = {}; area = label['set_area']; equ = {n: int(v) for n, v in re.findall(r'^(MAP_\w+)\tequ\t(\d+)', open(os.path.join(os.path.dirname(sys.argv[3]), 'stages.i')).read(), re.M)}; legs = gone = scored = overtaken = renewed = calm = most_points = 0
equ.update((n, int(v, 16)) for v, n in re.findall(r'^([0-9A-F]{8}) (WIDE_\w+|PANEL_LINE|set_look|SET_SIZE|WEATHER_SIZE)$', open(sys.argv[3]).read(), re.M))
def picture(at):
    """what a LADDER_ENTRY shows: its colours, 0 where the mask has a hole. The mask must be what any plane has."""
    image, mask, words, high, hot_x, hot_y, row, wide = struct.unpack('>2L6H', mem.r_block(at, 20)); raw = np.frombuffer(bytes(mem.r_block(image, row * high)), np.uint8).reshape(high, 3, words * 2)
    if mask: assert (np.frombuffer(bytes(mem.r_block(mask, row * high)), np.uint8).reshape(high, 3, words * 2) == np.bitwise_or.reduce(raw, 1)[:, None]).all(), 'a mask that is not that of its picture'
    bits = np.unpackbits(raw, axis=2); assert not bits[:, :, wide:].any(), 'something beyond the edge of a picture'; return sum(bits[:, p, :wide].astype(int) << p for p in range(3))
def staying(n, now):
    """which lines of n stay if so many are to be left: as fine_runs"""
    go = n - now; two = n >= 48; parts = (go + 1) // 2 if two else go; stay = np.ones(n, bool)
    for k in range(parts): c = (2 * k + 1) * n // (2 * parts); size = min(2 if two else 1, go); stay[c:c + size] = False; go -= size
    return stay
def check_finer():
    """The sizes that finer.s has made: each must be the larger picture with lines and columns left out. Returns how many there are."""
    low, high = mem.r32(label['fine_area']), mem.r32(label['fine_end']); n = 0; assert mem.r32(label['fine_free']) <= high <= mem.r32(label['spare_chip']) + mem.r32(label['spare_chip'] + 4), 'more memory than there is'
    for tier in range(min(1, get('tiers_loaded')) + 1):
        base = (area, mem.r32(label['more_area']))[tier]; first = base + mem.r32(base + 8)
        for q in range(mem.r8(label['fine_order'] + 30 + 3 * get('set_loaded') + tier)):
            for step in range(25):
                at = first + (25 * q + step) * 32; image = mem.r32(at)
                if low <= image < high:
                    k = next(k for k in range(step - 1, -1, -1) if not low <= mem.r32(first + (25 * q + k) * 32) < high)
                    while k and mem.r32(first + (25 * q + k - 1) * 32) == mem.r32(first + (25 * q + k) * 32): k -= 1          # (one that there was no room for still shares the picture of a larger one)
                    large, small = picture(first + (25 * q + k) * 32), picture(at); H, W = large.shape; h, w = small.shape; n += 1
                    assert abs(w - W * 2 ** ((k - step) / 8)) < 1 and abs(h - H * 2 ** ((k - step) / 8)) < 1 and (small == large[staying(H, h)][:, staying(W, w)]).all(), 'size %d of thing %d in place %d is not right' % (step, q, get('set_loaded'))
    return n
cpu.w_sr(0x2700); cpu.w_sp(0x80000); cpu.w_pc(home)
road_at = label['road_gfx']; road_was = bytes(program.contents[road_at - address:road_at - address + 74240])
try:
    while len(ended) < races or get('phase') == 0 and (frames < last_end + 20 or unsaved()) and frames < last_end + 3000:
        chips.now += cpu.execute(rnd.randrange(4, 700)).cycles; chips.finish(); assert cpu.r_pc() not in (0x300, 0x302), 'an exception'
        if chips.now >= blank:
            blank += FRAME; frames += 1; chips.requests |= 0x20; chips.tick(); phase = get('phase'); x = get('camera_x')
            assert frames < 50 * 520 * races, 'it never ends'
            if machine == 'fast' and frames == 5: mem.w16(label['machine_time'], 40 if races == 1 else 200); mem.w8(label['processor'], 0 if races == 1 else 3); mem.w16(label['tiers_wanted'], 0xffff)
            wide = mem.r32(label['wide_area']); assert (wide != 0) == (machine == 'fast') or frames < 100, 'wide sprites'
            if wide and phase == 2 and chips.shown in coppers:          # what the display makes of the sprites: the bike's, and three chains
                w_at = next(a for a in range(chips.shown, chips.shown + 1600, 4) if mem.r16(a) == 0x1fc); w_moves = {mem.r16(w_at + 4 * k): mem.r16(w_at + 4 * k + 2) for k in range(34)}; assert w_moves[0x1fc] == 13 and w_moves[0x10c] == 0x21, 'the width'
                for n in range(6):
                    w_to = w_moves[0x120 + 4 * n] << 16 | w_moves[0x122 + 4 * n]; w_place, w_end = w_moves[0x140 + 8 * n], w_moves[0x142 + 8 * n]; w_line = 0
                    assert w_to & 7 == 0 and wide <= w_to < wide + equ['WIDE_SIZE'] or not w_place | w_end, 'sprite %d from $%x' % (n, w_to); w_rows = 0
                    while w_place | w_end:
                        w_first, w_last = w_place >> 8 | (w_end & 4) << 6, w_end >> 8 | (w_end & 2) << 7; assert w_line < w_first < w_last and (n < 2 or w_last <= equ['PANEL_LINE'] + 0x2c) and (w_end >> 7 & 1) == (n == 1) and (n < 2 or 0x40 <= (w_place & 255) * 2 + (w_end & 1) < 0x1c0), 'sprite %d: lines %d to %d after %d' % (n, w_first, w_last, w_line)
                        w_line = w_last; w_to += 16 * (w_last - w_first); w_place, w_end = mem.r16(w_to), mem.r16(w_to + 8); w_to += 16; w_rows += 1
                    assert w_rows == 1 if n < 2 else w_rows in (0, equ['WIDE_DROPS'] - 1, equ['WIDE_DROPS']), 'sprite %d: %d rows' % (n, w_rows); falls.add((get('weather'), w_rows > 0)) if n == 4 else None
            if phase == 2 and mem.r32(label['turned_rivals']):
                for k in range(22, 30): w_ob = min(mem.r32(label['draw_order'] + 4 * q) for q in range(56)) + 10 * k; w_ladder = mem.r32(w_ob + 6) - mem.r32(label['turned_rivals']); turned.add(w_ladder) if 0 <= w_ladder < 2 * 30 * 32 else None
            m_key = (get('set_loaded'), get('tiers_loaded'))
            if get('set_loaded') >= 0 and m_key not in masked:          # were the masks made as they should be?
                masked.add(m_key); m_at = (area, mem.r32(label['more_area']), mem.r32(label['huge_area']))[m_key[1]]; m_first = m_at + mem.r32(m_at + 8); assert mem.r32(m_at) == (0x53544147, 0x4d4f5245, 0x4d4f5245)[m_key[1]], 'not a set'
                for k in range(mem.r16(m_at + 6)):
                    m_image, m_mask, m_words, m_lines = struct.unpack('>2L2H', mem.r_block(m_first + 32 * k, 12))
                    if m_mask: m_bits = np.frombuffer(bytes(mem.r_block(m_image, m_words * m_lines * 6)), '>u2').reshape(m_lines, 3, m_words); assert (np.frombuffer(bytes(mem.r_block(m_mask, m_words * m_lines * 6)), '>u2').reshape(m_lines, 3, m_words) == np.bitwise_or.reduce(m_bits, 1)[:, None]).all(), 'the mask of image %d of set %s is wrong' % (k, m_key)
            if phase == 2 and mem.r32(label['over_ladder']) and get('set_loaded') >= 0:          # a gateway comes into view on the horizon, and not before the player's nose
                first_ob = min(mem.r32(label['draw_order'] + 4 * q) for q in range(30)); here = mem.r32(label['travelled']); far_off = [mem.r16s(first_ob + 10 * k + 4) for k in range(56) if mem.r32(first_ob + 10 * k + 6) == mem.r32(label['over_ladder'])]
                for z in far_off: assert z > 1500 or any(abs(here + z - g) < 190 for g in gates_at), 'a gateway from nowhere, %d away, in place %d' % (z, get('place'))
                gates_at = [g for g in gates_at if g > here - 200 and all(abs(here + z - g) >= 190 for z in far_off)] + [here + z for z in far_off]
            elif phase != 2: gates_at = []          # (over_ladder is 0 for a moment in every update)
            if len(ended) % 2 and phase == 2 and mem.r32(label['hazard_ladder']) and not get('crash') and get('speed') > 12:          # once in each place, over what lies on the road
                where = mem.r32(label['hazard_list']); there = mem.r32(label['hazard_from']); on_road = []
                while mem.r16(where): on_road.append((mem.r16(where) - there, mem.r16s(where + 2))); where += 4
                push = mem.r16(mem.r32(label['hazard_kind'])); this = get('place')
                if this not in slipped:
                    for z, hx in on_road:
                        if 150 < z < 500: aimed[this] = z; mem.w32(label['across'], hx * 256 & 0xffffffff); mem.w16(label['camera_x'], hx & 0xffff)
                    if this in aimed and push and get('bump_time') and abs(mem.r16s(label['bump_push'])) == push: slipped.add(this)
            if len(ended) % 2 and phase == 2 and get('place') in aimed and get('crash') and get('place') in (12, 19, 21, 23, 24): slipped.add(get('place'))
            if mem.r8(label['fine_done']) and get('set_loaded') >= 0 and (get('set_loaded'), get('tiers_loaded')) not in finer: finer[get('set_loaded'), get('tiers_loaded')] = check_finer()
            song = (phase, mem.r8(label['music_on']) > 0, mem.r8(label['sounds']) & 1 > 0); songs |= {song} if frames % 50 == 3 and song == sung else set(); sung = song if frames % 50 == 0 else sung          # (twice, as it changes a little later in an update than the phase)
            assert phase in (0, 1) or get('player_image') >= 0 or frames - last_end < 60 or phase == 3 and get('speed') == 20, 'the title in the middle of a race or its end'
            if phase == 2: tiers.add((get('set_loaded'), get('tiers_loaded')))
            fast = get('speed') > (22 if abs(get('bend')) > 5000 else 30 if abs(get('bend')) > 3500 else 44); chips.fire = phase in (0, 5) and frames % 50 < 25 and frames > 400
            branch = len(ended) % 2 and phase == 2 and get('fork_on') and 0 < mem.r32s(label['fork_z']) + (0 if get('split_shown') else 640) and mem.r32s(label['fork_z']) < (2600 if get('split_shown') else 1800) and not (mem.r8(label['fork_passed']) and get('split_shown')) and not get('fork_taken'); turn = -1 if not branch else get('fork_side') if get('stage') == 6 else 1 if route[get('stage')] == 'R' else -1
            side = 0 if not branch else 90 * turn if get('split_shown') else get('fork_side') * ((155 if get('speed') > 30 else 190) if turn == get('fork_side') and (get('stage') < 6 or route[5] == 'H') else 90);          # a side road is only for who leaves the main one, not for who rides in its last lane
            aim = get('bend') * 0.23 * get('speed') / 44 - 8 * (x - side) - get('lean'); left, right = aim < -120, aim > 120; up, down = not fast, fast; bits = lambda a, b: a << 1 | a ^ b      # as the hardware has them
            chips.joy = bits(left, up) << 8 | bits(right, down); chips.button_2 = chips.left = chips.right = False
            if phase == 5 and mem.r8(label['use_mouse']): chips.left, chips.fire = chips.fire, False          # (the button he rides with: the other one would be a new press for the title, which skips the map)
            if phase == 2: ridden.add(mem.r8(label['use_mouse']) > 0)
            if phase == 2 and machine == 'expanded': chips.joy = bits(left, 0) << 8 | bits(right, 0); chips.fire, chips.button_2 = bool(down), bool(up)          # the buttons, the other way round
            if phase == 2 and machine == 'plain': chips.joy = bits(left, 0) << 8 | bits(right, 0); chips.fire = bool(down)          # one button: the brake
            if phase == 2 and mem.r8(label['use_mouse']):
                want = max(-1000, min(1000, get('bend') * 0.23 * get('speed') / 44 - 8 * (x - side))); chips.joy = 0; chips.left, chips.right = bool(up), bool(down); chips.mouse = chips.mouse + max(-60, min(60, round((want - get('steer_to')) / 26))) & 255
            if phase == 0: chips.joy = 0
            if phase == 2 and get('place') in (0, 11, 16, 17, 19) and get('set_loaded') == get('place') and mem.r32s(label['fork_z']) > 3000 and frames % 5 == 0:          # what floats is over water, and sails
                first_ob = min(mem.r32(label['draw_order'] + 4 * q) for q in range(30)); at_now, on = mem.r32(label['travelled']), mem.r32(label['coast_at'])
                for k in range(13):
                    fx, fz = mem.r16s(first_ob + 10 * k), mem.r16s(first_ob + 10 * k + 4)
                    if fx < -250 and fz > 100 and mem.r32(first_ob + 10 * k + 6):
                        same = k in boats and 0 <= fz + at_now - boats[k][0] < 200 and abs(boats[k][1] - fx) < 40; start = boats[k][2] if same else fz + at_now
                        left = mem.r32(label['checkpoint']) - at_now - fz; assert not same or mem.r32(on) + 60 >= left >= mem.r32(on + 4) - 60, 'a boat on land in place %d: %d, sea from %d to %d' % (get('place'), left, mem.r32(on), mem.r32(on + 4))
                        boats[k] = (fz + at_now, fx, start); sailed = max(sailed, fz + at_now - start)
                    else: boats.pop(k, None)
            unlucky |= len(ended) % 2 == 1 and phase == 2 and get('fork_on') > 0 and get('crash') > 0
            idle = idle + 1 if phase == 0 and get('entry_row') < 0 and not mem.r8(label['map_wanted']) and not over and not unsaved() and frames > 400 and (machine != 'fast' or ended or swapped == 3 or kept < 2) else 0
            if idle: chips.fire = False
            if machine == 'fast' and not ended and swapped < 3 and phase == 0 and kept == 2 and get('menu_row') < 0 and frames < 9000:          # the option for 25 pictures a second, there and back on the title: what finer.s has made is in use, and has to stay
                chips.fire = False
                if swapped == 0 and frames % 100 == 0 and kept == 2 and get('tiers_loaded') == 2 and check_finer() > 40: swapped, swapped_at = 1, frames; mem.w8(label['rich'], 1)
                elif swapped == 1 and frames > swapped_at + 150: assert mem.r8(label['rich_now']); swapped, swapped_at = 2, frames; mem.w8(label['rich'], 0)
                elif swapped == 2 and frames > swapped_at + 400: assert not mem.r8(label['rich_now']) and check_finer() > 40; swapped = 3
            if frames % 25 == 0:                     # the sea beside the road: from where it begins to where it ends, and the picture is as it was everywhere else. All of it on the title
                near = lambda b: np.unpackbits(np.frombuffer(b, np.uint8)[12800 + 32 * 256:12800 + 32 * 256 + 100 * 512].reshape(100, 2, 2, 128), axis=3); rows, was = near(bytes(mem.r_block(road_at, len(road_was)))), near(road_was); sea = np.arange(36, 136); glint = (sea >= get('glint_gone') - 1) & (sea <= get('glint_made')) if mem.r8(label['glint_wet']) else sea < 0; glinted = int((rows[:, :, :, 512 + 48:] != was[:, :, :, 512 + 48:]).any((1, 2, 3))[glint].sum()); waves.add((get('place'), glinted > 40)); assert all((rows[r - 36][:, :, 512 - int(1.8 * r):512 + int(1.8 * r)] == was[r - 36][:, :, 512 - int(1.8 * r):512 + int(1.8 * r)]).all() for r in range(36, 136, 5)), 'waves on the road'; side = 0 if mem.r8(label['glint_left']) else 512; assert side or not phase or get('place') not in (0, 11, 16, 17, 19), 'waves where the sea is'; rows[glint, :, :, side:] = np.where(rows[glint][:, :, :1, side:] & rows[glint][:, :, 1:, side:], was[glint][:, :, :, side:], rows[glint][:, :, :, side:]); at_work = glint & ((np.arange(36, 136) <= get('glint_gone')) | (np.arange(36, 136) >= get('glint_made') - 1)); rows[at_work, :, :, side:] = was[at_work, :, :, side:]; land = (sea < get('coast_gone') - 1) | (sea > get('coast_made')); sea = (sea > get('coast_gone')) & (sea < get('coast_made') - 1)
                assert (rows[:, :, :, 512 - 48:] == was[:, :, :, 512 - 48:]).all() and rows[sea][:, :, 0, :120].all(), 'the sea is not where it should be, in place %d' % get('place')
                if mem.r8(label['coast_wet']): assert phase < 2 or mem.r8(label['coast_leaves']) or (rows[land] == was[land]).all(), 'sea where the coast has ended, in place %d, %d to %d: %s' % (get('place'), get('coast_gone'), get('coast_made'), 36 + np.flatnonzero((rows != was).any((1, 2, 3)))); coasts.add((get('place'), get('coast_gone') > 4))
                else: assert (rows == was).all(), 'there is some sea left in place %d' % get('place'); dry += phase == 2
                wet += phase == 0 and sea[1:-1].all()
            if idle > 20:          # OPTIONS, and there the clock off and on again, or the mouse; then BACK, and START GAME
                row, press = get('menu_row'), idle % 20 in range(10, 18)
                if row < 0 and not need and kept < 2: press = False          # first wait until the options are on the disk; then as if the machine had been turned off and on again
                if row >= 0: menu.add((row, mem.r8(label['cheat']) > 0))
                if idle % 20 == 9:
                    if row >= 0: act = 'fire' if row == (need[0] if need else 6) else 'down'; need = need[act == 'fire':]
                    else: act = 'down' if mem.r8(label['title_page']) or get('main_row') != (len(need) > 0) else 'fire'
                if row < 0 and not need and not mem.r8(label['save_wanted']) and get('scores_step') == 0:
                    if kept == 0:
                        assert mem.r8(label['verdict']) == 1 and bytes(chips.adf[29 * 5632 + 44:29 * 5632 + 52]) == wanted == bytes(mem.r_block(label['use_mouse'], 8)), 'the options have not been saved: %s' % bytes(mem.r_block(label['use_mouse'], 8)).hex()
                        mem.w_block(label['use_mouse'], bytes(8)); mem.w8(label['scores_read'], 0); mem.w8(label['options_touched'], 0); kept = 1
                    elif kept == 1 and mem.r8(label['scores_read']): assert bytes(mem.r_block(label['use_mouse'], 8)) == wanted == bytes(mem.r_block(label['options_kept'], 8)), 'the options have not come back'; kept = 2; need = []
                if press and act == 'fire': chips.fire, chips.left = machine != 'fast', machine == 'fast'
                if press and act == 'down': chips.joy = bits(0, 1)
            if phase == 0 and not over and get('entry_row') >= 0:                    # a name: M, A, R, each letter by the shortest way
                row = get('entry_row'); at_letter = label['scores'] + 8 * row + get('entry_letter'); want = b'MAR'[min(2, get('entry_letter'))]; have = mem.r8(at_letter); typed.add(len(ended))
                chips.fire = have == want and frames % 20 < 5; chips.joy = 0 if have == want or not mem.r8(label['entry_ready']) else bits(0, 1) << 8 if have < want else bits(0, 1)
            elif phase == 0 and not over and unsaved() and frames % 50 == 49:
                table = bytes(mem.r_block(label['scores'], 40)); assert b'MAR\0' in table and sorted(struct.unpack('>5L', b''.join(table[4 + 8 * n:8 + 8 * n] for n in range(5))), reverse=True) == [struct.unpack_from('>L', table, 4 + 8 * n)[0] for n in range(5)], 'the table is wrong: %s' % table
                if mem.r8(label['verdict']) and not mem.r8(label['save_wanted']): assert mem.r8(label['verdict']) == 1 and bytes(chips.adf[29 * 5632 + 4:29 * 5632 + 44]) == table and chips.written == [29] * len(chips.written), 'not saved: %s' % chips.written; saved[len(ended)] = 1
            if phase == 0 and unsaved() and get('entry_row') < 0: chips.fire = False
            if chips.regs.get(0x82) == (area + equ['MAP_COPPER']) & 0xffff:          # the map is on the screen
                chips.fire = False; reached = get('map_stage'); way = list(mem.r_block(label['trail'], reached + 1)); point = lambda p: [mem.r16(area + 8 * p + 2 * k) for k in range(3)]; dot = lambda x, y: sum((mem.r8(area + equ['MAP_PLANES'] + equ['MAP_LINE'] * y + 40 * p + x // 8) >> 7 - x % 8 & 1) << p for p in range(5))
                if mem.r8(label['map_dots']) == 0 and get('map_y') == (point(way[-1])[1] + point(way[-1])[2]) // 2 and reached and get('map_x') == point(way[-1])[0]:
                    ends = [(point(a), point(b)) for a, b in zip(way, way[1:])]; assert all(3 in [dot((a[0] + b[0]) // 2 + d, (a[2] + b[1]) // 2) for d in range(-14, 15)] and (b == point(6) or 2 not in [dot((a[0] + b[0]) // 2 + d, (a[2] + b[1]) // 2) for d in range(-14, 15)]) for a, b in ends), 'no line along the way, or beside the road: %s' % way; maps[len(ended)] = way
            if mem.r8(label['map_wanted']): chips.fire = False; chips.joy = 0
            if os.environ.get('SHOW') and frames % 50 == 0: print(frames // 50, phase, 'stage', get('stage') + 1, 'time', get('time_left') // 50, 'speed', get('speed'), 'x', x, 'crash', get('crash'), 'bend', get('bend'))
            if len(ended) % 2 and phase == 2 and rolled != 1 and get('time_left') < 500: mem.w16(label['time_left'], 3000)          # every second race goes on to the end
            if len(ended) % 2 and phase == 2 and not rolled and get('stage') < 5 and mem.r32(label['checkpoint']) - mem.r32(label['travelled']) < 1200 and get('speed') > 35:
                mem.w16(label['time_left'], 1); rolled = 1; line = get('stage')          # too late, just before a line: the bike rolls over it, and the race goes on
            if rolled == 1 and phase == 3: rolled = 2
            if rolled == 2 and phase == 2: assert get('stage') == line + 1 and get('time_left') > 700, 'no new time'; rolled = 3
            if os.environ.get('ALONE'):                                 # no rivals: how long does each stage take?
                for n in range(7): mem.w16(label['rival_numbers'] + 2 * n, 0)
                if phase == 2 and get('stage') != last: print('stage', get('stage') + 1, 'reached after %.1f s, %d s left' % (mem.r32(label['race_time']) / 50, get('time_left') // 50)); last = get('stage')
            if branch and side and get('crash') and get('speed'): mem.w32(label['across'], side * 256 & 0xffffffff); mem.w16(label['camera_x'], side & 0xffff)          # a rival has run into him at the fork: he still goes where he wanted to
            mem.w16(label['fork_kinds'] + 2, 0xffff)                    # the second fork is a branch, to try both kinds
            if phase == 2 and frames % 100 == 0 and 'score' in label:       # what the panel says
                points, texts = mem.r32(label['score']), label['top_shown']; read = lambda f: bytes(mem.r_block(texts + 6 * f, 6)).decode()
                assert points >= scored - 1000 * 10, 'the score went down: %d to %d' % (scored, points)          # (a crash may cost the places of all the rivals there are, and one digit is drawn at a time)
                scored, overtaken = points, get('passed'); assert (mem.r32(label['travelled']) >> 8) * 10 - points < 50 * 44 // 16 and (not read(0).isdigit() or abs(int(read(0)) - points) < 10001) and (read(0).isdigit() or mem.r8(label['fork_on'] + 1) or get('fork_ending') or calm < 50), 'not the score: %s, %d' % (read(0), points)
                shown = mem.r8(label['time_shown']); shown = (shown >> 4) * 10 + (shown & 15); assert abs(shown - min(99, get('time_left') / 50)) < 3 or len(ended) % 2 or get('time_left') < 100 or calm < 20 or get('time_left') > renewed, 'the wrong time: %d' % shown
            if phase != 2: scored = overtaken = 0
            calm = calm + 1 if get('time_left') <= renewed else 0; renewed = get('time_left')          # (it takes a few updates to show new time)
            if phase == 2 and get('stage') not in stages: stages.append(get('stage'))
            if phase == 2 and len(ended) % 2 and get('place') not in ways: ways.append(get('place'))
            if phase == 2:                                              # the other colours come and go with what they are for
                if get('bridge_on') and mem.r32s(label['bridge_z']) < 0: bridges.add(get('place')); assert get('hill') == 0 and abs(get('camera_x')) <= 200, 'off the bridge'
                on, storm, look = get('tunnel_on'), mem.r8(label['storm_on']), get('look_shown'); looks.add((get('place'), 'tunnel' if on == 2 else 'storm' if storm else None, look)); strange = strange + 1 if look != get('look_wanted') else 0
                if on == 1 and mem.r32(label['far_colours']) == area + mem.r32(area + equ['set_look']) and mem.r32s(label['tunnel_z']) < 1000: mouths.add(get('place'))          # the road in there can be seen
                flashes += mem.r8(label['flash_on']) > 0
                if flashes == 31: mem.w8(label['no_flashes'], 1); flashes = 100
                assert flashes < 110, 'lightning although he does not want it'
                assert not mem.r8(label['flash_on']) or get('place') == 22, 'lightning somewhere else'
                assert strange < 150 and not (look and get('place') != get('set_loaded')), 'the wrong colours'
                assert on != 2 or abs(get('camera_x')) <= 200, 'through the wall'; snowed = snowed + 1 if on == 2 and get('weather') else 0; assert snowed < 10, 'snow in the tunnel'          # (it stops in the same update, but a little later)
                gate = next((k for k in range(13, 22) if mem.r16s(label['hit_half'] + 2 * k) < -1), None)          # a gateway across the road
                busy = False
                if gate is not None: it = min(mem.r32(label['draw_order'] + 4 * k) for k in range(30)) + 10 * gate; far = mem.r16s(it + 4); busy = mem.r32(it + 6) != mem.r32(label['over_ladder'])          # (in the middle of an update)
                if gate is not None and not busy:
                    gates.add(get('place'))
                    if legs < 2 and len(ended) % 2 and 150 < far < 330 and get('speed') > 3 and not get('crash'): mem.w32(label['across'], 200 * 256); mem.w16(label['camera_x'], 200); legs = 1
                gone = gone + 1 if legs == 1 and gate is None else 0
                if legs == 1 and get('crash'): legs = 2
                assert gone < 15, 'no crash into the leg of a gateway'
                if len(ended) % 2 and on == 1 and mem.r32s(label['tunnel_z']) < 420 and get('speed') > 3 and not get('crash'): mem.w32(label['across'], 195 * 256); mem.w16(label['camera_x'], 195); walls = 1
                excused |= on == 1 and mem.r32s(label['tunnel_z']) < 900 and get('crash') > 0 and walls == 0          # a rival got him first
                if walls == 1 and get('crash'): excused |= on == 1; walls = 0 if on == 1 else 2          # (something else can get him before the mouth: then once more when he is up again)
                if walls == 1 and on == 2 and mem.r32s(label['tunnel_z']) < 40: assert get('crash'), 'no crash into the wall beside the tunnel'; walls = 2
            if get('fork_on'): forks.add((get('stage'), get('fork_taken') or int(get('split_side') > 0)))
            elif not get('fork_ending'): assert get('centre_x') == 160, 'the view has not been put back'
            if phase == 0 and over: ended.append(('finished' if over > 3 else 'out of time in stage %d' % (get('result_stage') + 1))); over = 0; last_end = frames
            if phase > 1: most_points = max(most_points, mem.r32(label['score']))
            if phase > 2: over = phase; seen.add(phase)
            if frames % 100 == 0: assert bytes(mem.r_block(gfx, gfx_end - gfx)) == program.contents[gfx - address:gfx_end - address], 'the images have been written over'
        if chips.enabled & 0x4000 and chips.enabled & chips.requests & 0x60 and cpu.r_sr() >> 8 & 7 < 3:      # an interrupt of level 3
            sr, pc, sp = cpu.r_sr(), cpu.r_pc(), cpu.r_sp() - 6; mem.w32(sp + 2, pc); mem.w16(sp, sr); cpu.w_sp(sp); cpu.w_sr(sr & 0x00ff | 0x2300); cpu.w_pc(mem.r32(0x6c))
except (AssertionError, Exception) as e:
    print('after %.1f seconds, stage %d, at %s' % (frames / 50, get('stage') + 1, at(cpu.r_pc())), {n: get(n) for n in ('camera_x', 'speed', 'bend', 'hill', 'phase', 'crash')}); raise
if races > 1:
    assert dry and wet and all((p, True) in waves for p in ways if p in (0, 7, 8, 11, 14, 16)) and sailed > 100 and all((p, True) in coasts for p in ways if p in (0, 11, 16, 17, 19)) and (machine != 'fast' or swapped == 3), 'waves %s, the coast: %d and %d, sailed %d, %s; the option: %d' % (waves, wet, dry, sailed, coasts, swapped)
    assert rolled == 3, 'rolling over the line too late did not go on'
    row = [0]; k = 0
    if unlucky and len(ways) > 5: route = ''.join('LR'[ms_tree[n + 1].index(ways[n + 1]) - ms_tree[n].index(ways[n])] for n in range(5)) + route[5]          # (he fell at a fork, and may have come too late to turn off: then any way through the tree is right)
    for turn in route[:5]: k += turn == 'R'; row.append(ms_tree[len(row)][k])
    assert ways == row + [6] + ([22 if k < 2 else 24 if k < 4 else 23] if route[5] == 'H' else []), 'not the way he wanted to go: %s, not %s' % (ways, row)
    assert maps.get(2) == ways, 'no map after the race, or not the way it went: %s' % maps
    assert {on for ph, on, off in songs if ph == 0} <= {False} and {on for ph, on, off in songs if ph == 2} <= ({False} if machine == 'expanded' else {True}) and (machine != 'expanded' or any(off for _, _, off in songs)), 'music where there should be none, or the other way round: %s' % songs
    assert not rich or (get('objects_used') == 43 and get('frame_least') == 2), 'not 25 pictures a second with more on them'
    assert ridden == {machine == 'fast'}, 'not with what he chose: %s' % ridden
    assert machine != 'plain' or {(2, True), (2, False)} <= menu, 'the options do not work: %s' % menu
    assert typed and not unsaved(), 'no name was entered, or it was not saved: %s %s' % (typed, saved)
    most = {'plain': 0, 'expanded': 1 + rich, 'fast': 2}[machine]; assert all((p, most) in tiers for p in ways if p != 6) and max(t for _, t in tiers) == most, 'not the scenery for this machine: %s' % sorted(tiers)
    assert {2, 4, 9, 17} & set(ways) <= mouths <= {2, 4, 9, 17}, 'the road cannot be seen through the mouth of a tunnel: %s' % mouths
    if {2, 4, 9, 17} & set(ways): assert (walls == 2 or excused) and any(w == 'tunnel' for _, w, l in looks if l), 'the tunnel is not right: %d %s' % (walls, looks)
    assert machine != 'fast' or {w for w, r in falls if r and w}, 'no rain or snow in the wide sprites'
    assert (mem.r32(label['turned_rivals']) != 0) == (machine != 'plain' and not rich) and (machine == 'plain' or rich or len(turned) == 2), 'the rivals are not seen from the side: %s' % turned
    has = set(range(25)) - {6} if machine == 'fast' or rich else set(); assert legs == (2 if has else 0) and has & set(ways) <= gates <= has, 'the gateways are not where they should be: %s %d' % (gates, legs)
    assert {0, 7, 8, 11, 14, 16} & set(ways) <= bridges <= {0, 7, 8, 11, 14, 16} and chips.lines > 1000, 'no bridge: %s' % bridges
    if 1 in ways: assert {(1, 'storm', 1), (1, None, 0)} <= looks, 'no sandstorm: %s' % looks
    assert slipped >= {2, 4, 9, *range(11, 25)} & set(ways), 'he rode over what lies on the road, and nothing happened: %s %s' % (slipped, aimed)
    if 22 in ways: assert {(22, None, 1), (22, None, 0)} <= looks and flashes > 30, 'no fog or no lightning: %d %s' % (flashes, looks)
    assert {4, 5} <= seen and ended[1] == 'finished', 'the race was not finished'
    if machine == 'expanded': assert all(c != 3 and c != 2 for ph, c, p in chips.heard if ph), 'sounds although he wants none: %s' % sorted(chips.heard)
    notes = {(c, p) for ph, c, p in chips.heard if ph == 5 and c < 3}; assert machine == 'expanded' or len(notes) > 10 and any(c == 3 for ph, c, p in chips.heard if ph == 5) and any(ph == 2 for ph, c, p in chips.heard), 'no fanfare, no fireworks or no starting signal: %s' % sorted(chips.heard)
if machine != 'plain': print('sizes in between, by place and part:', finer); assert finer and (rich or min(finer.values()) > 20), 'no sizes in between'
print('race on a%s machine: %s; %d seconds, stages %s, places %s, best score %d, %d blits' % ({'plain': ' plain', 'expanded': 'n expanded', 'fast': ' fast'}[machine], ', '.join(ended), frames // 50, ' '.join(str(s + 1) for s in stages), ' '.join(map(str, ways)), most_points, chips.blits))
