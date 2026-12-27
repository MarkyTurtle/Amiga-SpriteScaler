#!/usr/bin/env python3
"""test_disk.py disk.bin: load while a game runs, on an emulated 68000 with a model of the drive.

Loads tracks from here and there on a disk of random bytes, with the head starting anywhere, bad reads, a load given up half way for
another, and a drive that is not ready. Everything must arrive, nothing else in memory may change, and no call may take long."""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import machine68k as mk
import test_boot as tb
CODE, STACK, END, TO = 0x10000, 0x7ff00, 0x500, 0x20000

class Drive(tb.Drive):
    """A read takes a while, may come out wrong, and is ignored if the head has just moved or the motor has just started."""
    def __init__(self, *a): super().__init__(*a); self.ready = 0; self.bad = 0.0; self.dead = False; self.wait = 0; self.motor_on = 0; self.moved = 0; self.clock = 0; self.sync = 0
    def tick(self):
        self.clock += 1
        if self.wait: self.wait -= 1; self.done = self.done or not self.wait
    def cw8(self, a, v):
        was, motor = self.cyl, self.motor; super().cw8(a, v)
        if self.cyl != was: self.moved = self.clock
        if self.motor and not motor: self.motor_on = self.clock
    def r16(self, a): return super().r16(a)
    def w16(self, a, v):
        r = a & 0x1fe
        if r == 0x7e: self.sync = v
        if r == 0x24 and v & 0x8000 and self.armed:
            assert self.sel and self.motor and self.clock - self.motor_on >= 24, 'read before the motor was up to speed'
            assert self.clock == 0 or self.clock - self.moved >= 2, 'read before the head had settled'
            assert self.sync == 0x4489
            super().w16(a, v); self.done = False
            if self.dead: self.wait = 0; return
            self.wait = 12; at = self.ptr[0] << 16 | self.ptr[1]; n = (v & 0x3fff) * 2
            if self.rnd.random() < self.bad:
                for _ in range(3): self.mem.w16(at + self.rnd.randrange(n // 2) * 2, self.rnd.randrange(65536))
            return
        if r == 0x24 and not v & 0x8000: self.wait = 0
        super().w16(a, v)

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
