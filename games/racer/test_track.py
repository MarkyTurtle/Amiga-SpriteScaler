#!/usr/bin/env python3
"""test_track.py track.bin: the track has the same shape however it is driven.

Runs track.s on an emulated 68000: from start to finish and beyond in steps of random sizes, five times over, with stops. After every step the bend,
the hill and the turn must be what the distance alone says, worked out here from the track's data."""
import random, struct, sys
import machine68k as mk
CODE, STACK, END = 0x10000, 0x7f000, 0x500

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe)
bend, hill, track, ease, pan = struct.unpack('>5L', code[8:28])
sections = []; at = track
while mem.r16(at): sections.append((mem.r16(at), mem.r16s(at + 2), mem.r16s(at + 4))); at += 6
lap = sum(s[0] for s in sections[:-1])                              # the last one is what comes after the finish
assert sections[-1][1:] == (0, 0), 'the last section must be straight and flat'
assert all(ease <= n < 32768 and abs(b) <= 4800 and -208 <= h <= 592 for n, b, h in sections)

def call(offset, d0=0):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset); cpu.w_reg(R.D0, 0xabcd0000 | d0)
    while cpu.r_pc() != END: cpu.execute(100)
    return mem.r16s(bend), mem.r16s(hill), mem.r16(pan)

whole = sum(a[1] * ease // 2 + b[1] * (b[0] - ease // 2) for a, b in zip([(0, 0, 0)] + sections, sections))
def shape(distance):
    if distance >= lap: return (0, 0, whole >> 15 & 65535)
    turned = 0; last = (0, 0)
    for n, *this in sections:
        if distance < n:
            now = tuple(a + ((b - a) * min(distance, ease) >> ease.bit_length() - 1) for a, b in zip(last, this))
            if distance < ease: turned += last[0] * distance + ((now[0] - last[0]) * distance >> 1)
            else: turned += last[0] * ease // 2 + this[0] * (distance - ease // 2)
            return now + (turned >> 15 & 65535,)
        turned += last[0] * ease // 2 + this[0] * (n - ease // 2); distance -= n; last = this

rnd = random.Random(1982); steps = 0
for drive in range(5):
    assert call(0) == (0, 0, 0); distance = 0
    while distance < 1.3 * lap:
        step = rnd.choice((0, 1, 8, 16, 32, 64, rnd.randrange(200), rnd.randrange(9000) if drive == 4 else 24))
        distance += step; steps += 1
        assert call(4, step) == shape(distance), 'wrong at distance %d' % distance
print('track: %d sections, %d long; the same in %d steps over 5 drives' % (len(sections), lap, steps))
