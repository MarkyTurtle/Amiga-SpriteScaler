#!/usr/bin/env python3
"""test_disk.py disk.bin: load while a game runs, on an emulated 68000 with a model of the drive.

Loads tracks from here and there on a disk of random bytes, with the head starting anywhere, bad reads, a load given up half way for
another, and a drive that is not ready. Everything must arrive, nothing else in memory may change, and no call may take long."""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import machine68k as mk
from floppy import Drive
CODE, STACK, END, TO = 0x10000, 0x7ff00, 0x500, 0x20000

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); rnd = random.Random(7); adf = rnd.randbytes(901120)
state, done, unit, end = struct.unpack('>4L', code[8:24]); assert end <= 0x7fa00
longest = {0: 0, 1: 0}; poor = 0
def call(offset, **regs):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset); cpu.w_reg(R.A6, 0xdff000)
    for r, v in regs.items(): cpu.w_reg(getattr(R, r), v)
    n = 0
    while cpu.r_pc() != END: n += cpu.execute(200).cycles; assert n < 100000, 'did not return'
    longest[poor] = max(longest[poor], n)

took = []
for case in range(24):
    mem.w_block(0x1000, rnd.randbytes(0x7e000)); mem.w_block(CODE, code); mem.w16(END, 0x60fe); u = case % 4; mem.w32(unit, u)
    drive = Drive(mem, adf, u, case); drive.cyl = rnd.randrange(80); poor = int(case % 3 == 2); drive.bad = 0.4 * poor
    for load in range(3):
        first, count = rnd.randrange(150), rnd.randrange(1, 9); before = bytes(mem.r_block(TO - 64, 64)), bytes(mem.r_block(TO + count * 5632, 64)); start = drive.clock
        if rnd.random() < 0.4:                  # change of mind
            call(0, D0=rnd.randrange(150), D1=1, A0=TO)
            for _ in range(rnd.randrange(60)): drive.tick(); call(4)
        call(0, D0=first, D1=count, A0=TO); drive.dead = case % 5 == 4
        for t in range(3000):
            drive.tick(); call(4)
            if t == 200: drive.dead = False
            if mem.r16(state) == 0: break
        else: raise AssertionError('never finished')
        assert mem.r16(done) == count and bytes(mem.r_block(TO, count * 5632)) == adf[first * 5632:(first + count) * 5632], 'not what is on the disk'
        assert (bytes(mem.r_block(TO - 64, 64)), bytes(mem.r_block(TO + count * 5632, 64))) == before, 'wrote outside'
        if not drive.bad and case % 5 != 4 and count > 6: took.append((drive.clock - start) / count)
        assert not drive.motor, 'the motor is still on'
print('disk: 72 loads from four drives, some with bad reads; about %d frames a track with the start; at most %d%% of a frame at a time, or %d%% after a bad read' % (sum(took) / len(took), longest[0] * 100 // 141876, longest[1] * 100 // 141876))
