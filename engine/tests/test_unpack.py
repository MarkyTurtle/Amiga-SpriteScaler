#!/usr/bin/env python3
"""test_unpack.py unpack.bin [zx0]: unpack blocks of many kinds on an emulated 68000, in parts of every size, over the memory they were packed in.

Nothing outside may change, and every call must do as much as it was asked to."""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import machine68k as mk
from pack import pack, pack_zx0
zx0 = len(sys.argv) > 2
if zx0: pack = pack_zx0
CODE, STACK, END, TO = 0x10000, 0x7ff00, 0x500, 0x20000

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe); rnd = random.Random(3)
def call(offset, **regs):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset)
    for r, v in regs.items(): cpu.w_reg(getattr(R, r), v)
    n = 0
    while cpu.r_pc() != END: n += cpu.execute(200).cycles; assert n < 40000000, 'did not return'
    return n

def sample(case, size):
    if case % 4 == 0: return rnd.randbytes(size)
    if case % 4 == 1: return bytes(size)
    words = [rnd.randbytes(rnd.randrange(1, 40)) for _ in range(30)] + [bytes(rnd.choice((3, 300, 5000)))]; d = b''
    while len(d) < size: d += rnd.choice(words) if rnd.random() < .8 else rnd.randbytes(rnd.choice((1, 7, 20, 400)))
    return d[:size]

most = total = cycles = 0
for case in range(60):
    size = 80000 if case in (2, 3) else rnd.randrange(1, 9000); data = sample(case, size); packed, margin = pack(data); start = TO + max(margin, size - len(packed)); end = max(start + len(packed), TO + size)
    mem.w_block(TO - 64, rnd.randbytes(end - TO + 128)); mem.w_block(start, packed); before = bytes(mem.r_block(TO - 64, 64)), bytes(mem.r_block(end, 64))
    call(0, A0=start, A1=TO, D0=size); left = size; part = rnd.choice((1, 3, 16, 100, 1024, 100000)) if size < 9000 else 1024
    while left:
        n = part if rnd.random() < .7 else rnd.randrange(1, 2000); took = call(4, D7=n); left = max(0, left - n)
        assert cpu.r_reg(R.D0) == left, 'did not do as much as it should'
        if case in (2, 3): cycles += took; total += min(n, size); most = max(most, took * 1024 // max(n, 1024))
    assert bytes(mem.r_block(TO, size)) == data, 'unpacked wrongly'
    assert (bytes(mem.r_block(TO - 64, 64)), bytes(mem.r_block(end, 64))) == before, 'wrote outside'
print(('zx0' if zx0 else 'unpack') + ': 60 blocks in parts of all sizes, over themselves; about %d cycles a byte, at most %d%% of a frame for 1024' % (cycles // total, most * 100 // 141876))
