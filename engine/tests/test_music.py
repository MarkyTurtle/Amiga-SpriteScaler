#!/usr/bin/env python3
"""test_music.py builddir module.mod: music.s on an emulated 68000, against a player written here, tick by tick.

Plays the module, and then ones made up of random notes and all the effects. In every tick the period and volume of both channels must be
right, and each note must begin with the right part of the right sample, and then go on with its loop."""
import os, random, struct, subprocess, sys
import machine68k as mk
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../tools'))
import make_module as mm
CODE, STACK, END = 0x10000, 0x7f000, 0x500; SEMITONES = [65535, 61858, 58386, 55109, 52016, 49097, 46341, 43740, 41285, 38968, 36781, 34716, 32768, 30929, 29193, 27554]
SINE = [0, 24, 49, 74, 97, 120, 141, 161, 180, 197, 212, 224, 235, 244, 250, 253, 255, 253, 250, 244, 235, 224, 212, 197, 180, 161, 141, 120, 97, 74, 49, 24]

class Reference:
    """What a ProTracker module does, from its description. One dict for each channel and tick."""
    def __init__(self, path):
        self.order, self.patterns, self.samples = mm.read(path); self.position = self.row = 0; self.speed = 6; self.tick = 0; self.first = True
        self.ch = [dict(sample=None, period=0, volume=0, target=0, slides=0, rate=0, depth=0, wave=0) for _ in range(2)]
    def step(self):
        out = []
        if self.tick == 0: self.cells = self.patterns[self.order[self.position]][self.row]; self.jump = None
        for c, s in enumerate(self.ch):
            x, y, z, p = self.cells[c]; sample = x & 0xf0 | z >> 4; period = (x & 15) << 8 | y; e = z & 15; begins = None
            if self.tick == 0:
                if sample: s['sample'] = sample; s['volume'] = self.samples[sample - 1][2]
                if period:
                    period = round(period * 2 ** (-self.samples[s['sample'] - 1][1] / 96))
                    if e in (3, 5): s['target'] = period
                    else: s['period'] = period; s['wave'] = 0; begins = 0
                if e == 0xf and p: self.speed = p
                if e == 0xc: s['volume'] = min(64, p)
                if e == 3 and p: s['slides'] = p
                if e == 4: s['rate'] = p >> 4 or s['rate']; s['depth'] = p & 15 or s['depth']
                if e == 9 and begins is not None:            # (not past the end, which is that of the loop)
                    _, _, _, loop, looped, data = self.samples[s['sample'] - 1]; begins = p * 256 if p * 256 < (loop + looped if looped > 2 else len(data)) else 0
                if e == 0xb: self.jump = p
                if e == 0xd: self.jump = self.position + 1
                if e == 0xe and p >> 4 in (1, 2): s['period'] = min(856, max(113, s['period'] + (p & 15) * (1 if p >> 4 == 2 else -1)))
                if e == 0xe and p >> 4 in (0xa, 0xb): s['volume'] = min(64, max(0, s['volume'] + (p & 15) * (1 if p >> 4 == 0xa else -1)))
            else:
                if e in (0xa, 5, 6): s['volume'] = min(64, max(0, s['volume'] + (p >> 4 or -(p & 15))))
                if e in (1, 2): s['period'] = min(856, max(113, s['period'] + (p if e == 2 else -p)))
                if e in (3, 5) and s['target'] and s['period'] != s['target']:
                    s['period'] = max(s['target'], s['period'] - s['slides']) if s['period'] > s['target'] else min(s['target'], s['period'] + s['slides'])
                if e in (4, 6): s['wave'] += s['rate']
                if e == 0xe and p >> 4 == 9 and p & 15 and self.tick % (p & 15) == 0: begins = 0
                if e == 0xe and p >> 4 == 0xc and self.tick == p & 15: s['volume'] = 0
            played = s['period']
            if e == 0 and p and self.tick % 3: played = played * SEMITONES[p >> 4 if self.tick % 3 == 1 else p & 15] >> 16
            if e in (4, 6): v = SINE[s['wave'] & 31] * s['depth'] >> 7; played += -v if s['wave'] & 32 else v
            out.append((played, s['volume'], begins, s['sample']))
        self.tick += 1
        if self.tick >= self.speed:
            self.tick = 0; self.row += 1
            if self.jump is not None or self.row == 64: self.position = (self.position + 1 if self.jump is None else self.jump); self.position = 0 if self.position >= len(self.order) else self.position; self.row = 0
        return out

def play(build, path, ticks):
    subprocess.run([sys.executable, os.path.join(HERE, '../tools/make_module.py'), build, path], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['vasmm68k_mot', '-quiet', '-Fbin', '-I' + build, '-I' + os.path.join(HERE, '../src'), '-o', os.path.join(build, 'test_music.bin'), os.path.join(HERE, 'test_music.s')], check=True)
    code = open(os.path.join(build, 'test_music.bin'), 'rb').read(); smp = open(os.path.join(build, 'music.smp'), 'rb').read()
    m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register; mem.w_block(CODE, code); mem.w16(END, 0x60fe); gfx, copper, volume = struct.unpack('>3L', code[12:24]); mem.w_block(gfx, smp); regs = {}
    def w16(a, v): regs[a & 0x1fe] = v; stops.append(v) if a & 0x1fe == 0x96 else None
    mem.set_special_range_read_funcs(0xdf0000, 1, lambda a: 0, lambda a: 0, lambda a: 0); mem.set_special_range_write_funcs(0xdf0000, 1, lambda a, v: None, w16, lambda a, v: (w16(a, v >> 16), w16(a + 2, v & 0xffff)))
    def call(at):
        cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_reg(R.A6, 0xdff000); cpu.w_pc(CODE + at); used = 0
        while cpu.r_pc() != END: used += cpu.execute(50).cycles; assert used < 40000, 'it does not return'
        return used
    silent = 'music_silent:\tdc.b\t1' in open(os.path.join(build, 'music.i')).read(); stops = []; call(0); ref = Reference(path); most = 0; looping = [None, None]; pointer = lambda c: regs[0xa0 + 16 * c] << 16 | regs[0xa2 + 16 * c]
    for t in range(ticks):
        stops.clear(); most = max(most, call(4)); want = ref.step(); on = 0
        if silent: assert not regs.get(0xa8) and not regs.get(0xb8) and not any(b is not None and s for _, _, b, s in want), 'not silent'; continue
        for c, (period, vol, begins, sample) in enumerate(want):
            where = 'tick %d channel %d: ' % (t, c); at = 0xa0 + 16 * c
            assert regs[at + 6] == period and regs[at + 8] == vol, where + 'period %d and volume %d, not %d and %d' % (regs[at + 6], regs[at + 8], period, vol)
            _, _, _, loop, looped, data = ref.samples[(sample or 1) - 1]
            if begins is not None:
                on |= 1 << c; n = regs[at + 4] * 2; end = loop + looped if looped > 2 else len(data); got = bytes(mem.r_block(pointer(c), n)); right = data[begins:end]
                assert len(got) == len(right) and got[2:] == right[2:], where + 'the wrong sample'
                looping[c] = (loop, looped, data)
            elif looping[c]:
                loop, looped, data = looping[c]; looping[c] = None; n = regs[at + 4] * 2; got = bytes(mem.r_block(pointer(c), n)); assert got == (data[loop:loop + looped] if looped > 2 else b'\0\0'), where + 'the wrong loop'
        assert stops == ([on] if on else []) and mem.r16(copper + 2) == 0x8200 | on, 'tick %d: channels off %s, on %x' % (t, stops, mem.r16(copper + 2))
    return most

def made_up(path, seed):
    rnd = random.Random(seed); samples = []; head = b'test'.ljust(20, b'\0')
    for i in range(6):
        n = rnd.randrange(20, 900) * 2; looped = rnd.random() < 0.5; loop = rnd.randrange(0, n // 4) * 2 if looped else 0; size = rnd.randrange(2, (n - loop) // 2 + 1) * 2 if looped and n - loop >= 8 else 2
        if size == 2: loop = 0
        head += struct.pack('>22sHBBHH', b'', n // 2, rnd.randrange(16), rnd.randrange(1, 65), loop // 2, size // 2); samples.append(bytes(rnd.randrange(256) for _ in range(n)))
    head += struct.pack('>22sHBBHH', b'', 0, 0, 0, 0, 1) * 25 + bytes((5, 127)) + bytes((0, 1, 2, 1, 3)).ljust(128, b'\0') + b'M.K.'; body = bytearray()
    for p in range(4):
        for row in range(64):
            for c in range(4):
                period = rnd.choice(mm.TABLE) if rnd.random() < 0.4 or row == 0 and p == 0 else 0; sample = rnd.randrange(1, 7) if period and rnd.random() < 0.8 or row == 0 else 0
                e, param = rnd.choice(((0, 0), (0, 0), (0, rnd.randrange(256)), (1, rnd.randrange(20)), (2, rnd.randrange(20)), (3, rnd.randrange(40)), (4, rnd.randrange(256)), (5, rnd.choice((3, 0x40))), (6, rnd.choice((2, 0x30))), (9, rnd.randrange(5)), (0xa, rnd.choice((3, 0x50))),
                    (0xc, rnd.randrange(70)), (0xe, 0x10 | rnd.randrange(16)), (0xe, 0x20 | rnd.randrange(16)), (0xe, 0x91 + rnd.randrange(5)), (0xe, 0xa3), (0xe, 0xb4), (0xe, 0xc0 | rnd.randrange(1, 6)), (0xf, rnd.randrange(3, 9))))
                if c == 0 and p == 2 and row == 40: e, param = 0xd, 0
                if c == 1 and p == 3 and row == 50: e, param = 0xb, 1
                body += bytes((sample & 0xf0 | period >> 8, period & 255, (sample & 15) << 4 | e, param))
    open(path, 'wb').write(head + body + b''.join(samples))

if __name__ == '__main__':
    build, module = sys.argv[1:3]; build = os.path.join(build, 'music'); os.makedirs(build, exist_ok=True); most = play(build, module, 4000); made = os.path.join(build, 'made_up.mod')
    for seed in range(12): made_up(made, seed); most = max(most, play(build, made, 1500))
    print('music: %d ticks right, of the game\'s module and of 12 others with every effect; at most %.1f%% of a frame' % (4000 + 12 * 1500, most / 141800 * 100))
