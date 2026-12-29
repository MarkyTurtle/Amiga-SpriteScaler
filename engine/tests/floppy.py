"""floppy.py: test_boot.py's drive, but one that takes its time and can go wrong: for loading while a game runs."""
import test_boot as tb

class Drive(tb.Drive):
    """A read takes a while, may come out wrong, and is ignored if the head has just moved or the motor has just started."""
    def __init__(self, *a): super().__init__(*a); self.ready = 0; self.bad = 0.0; self.dead = False; self.wait = 0; self.motor_on = 0; self.moved = 0; self.clock = 0; self.sync = 0; self.adk = 0; self.protected = False; self.written = []
    def tick(self):
        self.clock += 1
        if self.wait: self.wait -= 1; self.done = self.done or not self.wait
    def cw8(self, a, v):
        was, motor = self.cyl, self.motor; super().cw8(a, v)
        if self.cyl != was: self.moved = self.clock
        if self.motor and not motor: self.motor_on = self.clock
    def r16(self, a): return super().r16(a)
    def c8(self, a): v = super().c8(a); return v & ~8 if a == 0xbfe001 and self.sel and self.protected else v
    def w16(self, a, v):
        r = a & 0x1fe
        if r == 0x7e: self.sync = v
        if r == 0x9e: self.adk = self.adk | v & 0x7fff if v & 0x8000 else self.adk & ~v
        if r == 0x24 and v & 0xc000 == 0xc000 and self.armed:           # write: what is on the disk is what the 68000 made of it
            assert self.sel and self.motor and self.clock - self.motor_on >= 24 and self.clock - self.moved >= 2, 'written too soon'
            assert not self.protected and self.adk & 0x7f00 == 0x1100, 'the disk is protected, or not the usual kind of track'
            self.armed = False; self.done = False; self.wait = 12; at = self.ptr[0] << 16 | self.ptr[1]; n = (v & 0x3fff) * 2; t = self.cyl * 2 + (not self.prb & 4); self.written.append(t)
            turn = 12500 + self.rnd.randrange(-50, 90) * 2; assert turn < n, 'less than once round'
            raw = bytes(self.mem.r_block(at, n)); track = bytearray(raw[:turn]); track[:n - turn] = raw[turn:]          # the end goes over the start
            mark = (track + track).find(b'\x44\x89\x44\x89') - 4; self.cache[t] = bytes((track + track)[mark:mark + turn])          # from a mark on, as the model reads: the hardware waits for one
            self.adf = bytearray(self.adf); self.adf[t * 5632:(t + 1) * 5632] = tb.sectors(self.cache[t], t); return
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
