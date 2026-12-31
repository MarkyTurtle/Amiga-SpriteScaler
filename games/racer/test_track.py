#!/usr/bin/env python3
"""test_track.py track.bin: the track has the same shape however it is driven.

Runs track.s on an emulated 68000: from start to finish and beyond in steps of random sizes, twelve times over, with stops, and with the stages in different orders. After every step the bend,
the hill and the turn must be what the distance alone says, worked out here from the track's data."""
import random, struct, sys
import machine68k as mk
CODE, STACK, END = 0x10000, 0x7f000, 0x500

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe)
bend, hill, starts, ease, pan, next_place = struct.unpack('>6L', code[8:32])
places = []
PLACES = 25; TREE = [[0], [7, 12], [9, 15, 10], [2, 14, 1, 13], [11, 3, 4, 8, 5], [16, 17, 18, 19, 20, 21]]; ENDS = TREE[-1] + [22, 23, 24]
for n in range(PLACES + 1):
    at = mem.r32(starts + 4 * n); places.append([])
    while mem.r16(at): places[-1].append((mem.r16(at), mem.r16s(at + 2), mem.r16s(at + 4))); at += 6
assert places[PLACES][0][1:] == (0, 0), 'what comes after the finish must be straight and flat'
for n, place in enumerate(places[:PLACES]):
    assert all(ease <= n < 32768 and abs(b) <= 6400 and -208 <= h <= 592 for n, b, h in place)
    assert all(place[k][1:] == (0, 0) and place[k][0] >= (5120 if k == 0 or n in ENDS else 4200 + (7600 if n == 6 else 4200) + ease // 2) for k in (0, -1)), 'place %d must start and end straight, flat, and for long enough' % n

def call(offset, d0=0):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset); cpu.w_reg(R.D0, 0xabcd0000 | d0)
    while cpu.r_pc() != END: cpu.execute(100)
    return mem.r16s(bend), mem.r16s(hill), mem.r16(pan)

def shape(distance):
    if distance >= lap: return (0, 0, whole >> 15 & 65535)
    turned = 0; last = (0, 0)
    for n, *this in sections:
        if distance < n:
            now = tuple(a + ((b - a) * min(distance, ease) >> ease.bit_length() - 1) for a, b in zip(last, this))
            if distance < ease: t = distance >> 3; e = (t * t >> 2) * (768 - 2 * t) >> 7; now = (now[0], last[1] + (e * (this[1] - last[1]) >> 15)); assert 0 <= e < 32768
            if distance < ease: turned += last[0] * distance + ((now[0] - last[0]) * distance >> 1)
            else: turned += last[0] * ease // 2 + this[0] * (distance - ease // 2)
            return now + (turned >> 15 & 65535,)
        turned += last[0] * ease // 2 + this[0] * (n - ease // 2); distance -= n; last = this

rnd = random.Random(1982); steps = 0
for drive in range(12):
    turns = [rnd.randrange(2) for _ in TREE]; order = [row[sum(turns[1:k + 1])] for k, row in enumerate(TREE)] + [6] + [[], [22], [23], [24]][drive % 4]; sections = [s for n in order for s in places[n]]; lap = sum(s[0] for s in sections)
    ends = [sum(s[0] for n in order[:k + 1] for s in places[n]) for k in range(len(order))]; whole = sum(a[1] * ease // 2 + b[1] * (b[0] - ease // 2) for a, b in zip([(0, 0, 0)] + sections, sections))
    assert call(0) == (0, 0, 0); distance = 0
    while distance < 1.3 * lap:
        step = rnd.choice((0, 1, 8, 16, 32, 64, rnd.randrange(200), rnd.randrange(9000) if drive == 4 else 24))
        distance += step; steps += 1
        mem.w16(next_place, (order + [PLACES])[min(len(order) - 1, sum(distance - step >= e for e in ends)) + 1])
        assert call(4, step) == shape(distance), 'wrong at distance %d' % distance
print('track: %d sections, %d long; the same in %d steps over 12 drives, by different ways' % (len(sections), lap, steps))
