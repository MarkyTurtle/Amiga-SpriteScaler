"""floppy.py: test_boot.py's drive, but one that takes its time and can go wrong: for loading while a game runs."""
import test_boot as tb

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
