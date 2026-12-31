#!/usr/bin/env python3
"""test_draw.py harness.bin image.png...: (three images)
 run draw_image and start_clear on an emulated 68000 with a model of the
blitter, and compare every pixel with a plain Python drawing of the same image. Needs machine68k, numpy, Pillow."""
import os, struct, sys
import numpy as np
import machine68k as mk
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import make_ladder as ml

CODE, SCREEN, LIST, STACK, END, SOLID = 0x10000, 0x60000, 0x70000, 0x7f000, 0x500, 0x74000          # SOLID: an image without a mask
W, H, PLANES = 320, 256, ml.PLANES
PLANE_ROW, SCREEN_ROW = 42, 42 * PLANES
SIZE = SCREEN_ROW * H
FENCE = 512                                     # bytes checked either side of the screen

class Blitter:
    def __init__(self, mem):
        self.mem, self.r, self.blits, self.slots = mem, {}, 0, 0
        mem.set_special_range_read_funcs(0xdf0000, 1, lambda a: 0, lambda a: 0, lambda a: 0)
        mem.set_special_range_write_funcs(0xdf0000, 1, self.w8, self.w16,
                                          lambda a, v: (self.w16(a, v >> 16), self.w16(a + 2, v & 0xffff)))
    def w8(self, a, v): raise AssertionError('byte write to a custom register')
    def w16(self, a, v):
        self.r[a & 0x1fe] = v
        if a & 0x1fe == 0x58: self.run()
    def ptr(self, reg):
        p = (self.r[reg] << 16 | self.r[reg + 2]); assert p & 1 == 0 and p < 0x80000, hex(p)
        return p
    def run(self):
        g = lambda k: self.r.get(k, 0)
        con0, con1, size = g(0x40), g(0x42), g(0x58)
        assert con1 & 0xfff == 0
        w, h = size & 63 or 64, size >> 6 or 1024
        use = [con0 >> (11 - i) & 1 for i in range(4)]
        p = [self.ptr(k) if u else 0 for k, u in zip((0x50, 0x4c, 0x48, 0x54), use)]
        mod = [struct.unpack('>h', struct.pack('>H', g(k)))[0] for k in (0x64, 0x62, 0x60, 0x66)]
        sa, sb, lf = con0 >> 12, con1 >> 12, con0 & 255
        olda = oldb = 0
        for y in range(h):
            for x in range(w):
                a = self.mem.r16(p[0]) if use[0] else g(0x74)
                b = self.mem.r16(p[1]) if use[1] else g(0x72)
                c = self.mem.r16(p[2]) if use[2] else g(0x70)
                if x == 0: a &= g(0x44)
                if x == w - 1: a &= g(0x46)
                A = ((olda << 16 | a) >> sa) & 0xffff; B = ((oldb << 16 | b) >> sb) & 0xffff
                olda, oldb = a, b
                d = 0
                for t in range(8):
                    if lf >> t & 1:
                        d |= (A if t & 4 else ~A) & (B if t & 2 else ~B) & (c if t & 1 else ~c)
                if use[3]: self.mem.w16(p[3], d & 0xffff)
                p = [q + 2 * u for q, u in zip(p, use)]
            p = [q + m * u for q, m, u in zip(p, mod, use)]
        self.blits += 1
        self.slots += w * h * {0b1111: 4, 0b0111: 3, 0b0001: 2}[int(''.join(map(str, use)), 2)]

def main(binary, *paths):
    m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem = m.cpu, m.mem
    R = mk.Register
    code = open(binary, 'rb').read(); mem.w_block(CODE, code)
    assert struct.unpack('>4L', code[8:24]) == (ml.ENTRY_SIZE, PLANE_ROW, SCREEN_ROW, 8)
    ladders = struct.unpack('>3L', code[24:36])
    images = [list(ml.ladder(ml.load(p)[0])) for p in paths]
    blit = Blitter(mem)
    mem.w16(END, 0x60fe)                        # bra.s to itself: the routine has returned

    def call(at, **regs):
        cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(at)
        cpu.w_reg(R.A6, 0xdff000)
        for k, v in regs.items(): cpu.w_reg(getattr(R, k), v & 0xffffffff)
        for _ in range(1000):
            cpu.execute(200)
            if cpu.r_pc() == END: return
        raise AssertionError('did not return')

    def screen():
        raw = np.frombuffer(bytes(mem.r_block(SCREEN - FENCE, SIZE + 2*FENCE)), np.uint8)
        assert not raw[:FENCE].any() and not raw[-FENCE:].any(), 'wrote outside the screen'
        b = np.unpackbits(raw[FENCE:-FENCE].reshape(H, PLANES, PLANE_ROW)[:, :, 2:], axis=2)
        return sum(b[:, p].astype(int) << p for p in range(PLANES))

    rng = np.random.default_rng(68000)
    mem.clear_block(SCREEN - FENCE, SIZE + 2*FENCE, 0)
    clip, = struct.unpack('>L', code[64:68]); clearing, = struct.unpack('>L', code[80:84])
    cases = 0
    for frame in range(60):
        want = np.zeros((H, W), int); at = LIST
        jobs = []
        solid = np.asarray(rng.integers(1, 1 << PLANES, (rng.integers(1, 60), rng.integers(1, 90))), np.uint8); planes = ml.convert(solid)[0]; h, w = solid.shape; row = (w + 15) // 16; mem.w_block(SOLID, struct.pack('>2L12h', SOLID + 64, 0, row, h, 0, 0, row * 2 * PLANES, w, 0, 0, 0, 0, 0, 0) + bytes(32) + planes); images[3:] = [[solid] * ml.STEPS]
        for _ in range(16):
            i, s = rng.integers(4), rng.integers(ml.STEPS)
            h, w = images[i][s].shape
            jobs.append((i, s, int(rng.integers(-w - 20, W + 20)), int(rng.integers(-h - 5, H + 5))))
        # corners and exact edges, where clipping goes wrong
        i, s = frame % 4, frame * 7 % ml.STEPS; h, w = images[i][s].shape
        jobs += [(i, s, x, y) for x in (-w, 1 - w, -16, -1, 0, W - w, W - 1, W) for y in (1 - h, H - h, H - 1)][frame // 4 % 4::4]
        for i, s, x, y in jobs:
            img = images[i][s]; h, w = img.shape
            bottom = H if rng.random() < .6 else int(rng.integers(-3, H + 1)); mem.w16(clip, bottom & 0xffff)
            call(CODE, D0=x, D1=y, A0=SOLID if i == 3 else ladders[i] + s*ml.ENTRY_SIZE, A1=SCREEN, A4=at)
            now = cpu.r_reg(R.A4); assert now - at in (0, 8); at = now
            y0, y1, x0, x1 = max(y, 0), min(y + h, bottom), max(x, 0), min(x + w, W)
            if y1 > y0 and x1 > x0:
                part = img[y0-y:y1-y, x0-x:x1-x]; t = want[y0:y1, x0:x1]
                t[part > 0] = part[part > 0]
            got = screen()
            assert (got == want).all(), 'image %d size %d at %d,%d: %d pixels wrong' % (i, s, x, y, (got != want).sum())
            cases += 1
        mem.w32(at, 0); mem.w32(at + 4, 0)
        call(CODE + 4, A4=LIST); steps = 0
        while mem.r8(clearing):                 # each blit's interrupt starts the next
            call(CODE + 76); steps += 1; assert steps < 100
        raw = bytes(mem.r_block(SCREEN, SIZE))
        assert not any(raw), 'start_clear left something behind'
    # and in tiles, at any size below their own
    tiled = 0; cut = lambda n, r: n * r * 2 >> 16
    for frame in range(60):
        want = np.zeros((H, W), int); at = LIST; mem.w8(struct.unpack('>L', code[88:92])[0], frame & 1)
        for _ in range(12):
            i, s = rng.integers(3), rng.integers(ml.STEPS); img = images[i][s]; h, w = img.shape; entry = ladders[i] + s * ml.ENTRY_SIZE; own = round(16384 * 2 ** (-s / 8)); mem.w16(entry + 30, own); scale = int(own * rng.uniform(0.7, 1.02)); x, y = int(rng.integers(-w - 20, W + 20)), int(rng.integers(-h - 5, H + 5))
            bottom = H if rng.random() < .6 else int(rng.integers(-3, H + 1)); mem.w16(clip, bottom & 0xffff); call(CODE + 84, D0=x, D1=y, D2=scale, A0=entry, A1=SCREEN, A4=at); now = cpu.r_reg(R.A4); assert now - at in (0, 8); at = now
            words = (w + 15) // 16; hot_x, hot_y = mem.r16(entry + 12), mem.r16(entry + 14)
            if scale >= own: rows, columns = [(0, y, h)], [(0, w, x)]
            else:
                r = (scale << 15) // own; left, right = x + hot_x - cut(hot_x, r), x + hot_x + cut(w - hot_x, r); top = y + hot_y - cut(hot_y, r); high = y + hot_y + cut(h - hot_y, r) - top; n = 4 if high >= 40 and frame & 1 else 2; a = (words + 1) // 3
                rows = [(h * k // n, top + high * k // n, high * (k + 1) // n - high * k // n) for k in range(n)]; rows[-1] = (h - rows[-1][2], *rows[-1][1:])
                columns = [(0, w, (left + right - w) >> 1)] if words == 1 else [(0, a * 16, left)] + ([(a * 16, (words - 2 * a) * 16, left + cut(words * 8, r) - (words - 2 * a) * 8)] if words > 2 * a else []) + [((words - a) * 16, w - (words - a) * 16, right - w + (words - a) * 16)]
                tiled += 1
            for sx, wide, dx in columns:
                for sy, dy, lines in rows:
                    y0, y1, x0, x1 = max(dy, 0), min(dy + lines, bottom), max(dx, 0), min(dx + wide, W)
                    if y1 > y0 and x1 > x0: part = img[sy + y0 - dy:sy + y1 - dy, sx + x0 - dx:sx + x1 - dx]; t = want[y0:y1, x0:x1]; t[part > 0] = part[part > 0]
            assert (screen() == want).all(), 'image %d size %d in tiles at %d,%d, %.2f of it' % (i, s, x, y, scale / own)
        mem.w32(at, 0); mem.w32(at + 4, 0); call(CODE + 4, A4=LIST); steps = 0
        while mem.r8(clearing): call(CODE + 76); steps += 1; assert steps < 100
        assert not any(bytes(mem.r_block(SCREEN, SIZE))), 'start_clear left something behind'
    print('in tiles: %d, every pixel right' % tiled)
    print('drawing: %d images on or off the edges, every pixel right; %d screens cleared' % (cases, 60))

if __name__ == '__main__': main(*sys.argv[1:])
