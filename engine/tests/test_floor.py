#!/usr/bin/env python3
"""test_floor.py harness.bin: run floor_update on an emulated 68000, then follow the copper list line by line as the
display hardware would, and compare every floor pixel and colour with the picture worked out in Python."""
import os, struct, sys
import numpy as np
import machine68k as mk
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import make_floor as mf
CODE, LIST, VIEW, STACK, END = 0x10000, 0x60100, 0x5f000, 0x7f000, 0x500

def main(binary):
    m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
    code = open(binary, 'rb').read(); assert CODE + len(code) < VIEW
    mem.w_block(CODE, code); mem.w16(END, 0x60fe)
    road, checker, size = struct.unpack('>3L', code[40:52]); assert size == 28
    at_slope, at_line, at_brow = struct.unpack('>3L', code[52:64])
    floors = [(road,) + mf.FLOORS['road'], (checker,) + mf.FLOORS['checker']]
    art = [np.array([[f[1](i, o) for o in (0, 1)] for i in range(mf.ROWS)]) for f in floors]
    lists = [LIST, LIST + 0x2000]                       # kept from one view to the next, as in a game
    for at in lists: mem.w_block(at, b'\x5a' * (mf.LINES * size + 16)); mem.w16(at + mf.LINES * size + 16, mf.LINES)
    rng = np.random.default_rng(1986); worst = [0, 0]
    # x, z, height, horizon, bend, hill
    cases = [(0, 0, 130, 100, 0, 0), (320, 0, 130, 100, 4800, 592), (-320, 65535, 130, 100, -4800, -208), (1, 127, 300, 130, 0, -208)]
    cases += [tuple(int(rng.integers(a, b + 1)) for a, b in ((-320, 320), (0, 65535), (130, 320), (100, 130), (-4800, 4800), (-230, 610)))
              for _ in range(120)]
    for x, cz, height, horizon, bend, hill in cases:
        for which, ((addr, _, (even, odd), left, _, _, planes), pic) in enumerate(zip(floors, art)):
            at_list = lists[which]
            is_road = addr == road; h = 130 if is_road else height
            mem.w_block(at_list - 64, b'\x5a' * 64)
            mem.w_block(VIEW, struct.pack('>hHhhhh', x, cz, h, horizon, bend, hill))
            for repeat in range(2):                     # the second time is what a game sees: little has changed
                cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + 36)
                for r, v in ((R.A0, at_list), (R.A1, addr), (R.A2, VIEW)): cpu.w_reg(r, v)
                cycles = 0
                while cpu.r_pc() != END: cycles += cpu.execute(100).cycles; assert cycles < 200000
            worst[which] = max(worst[which], cycles)
            assert bytes(mem.r_block(at_list - 64, 64)) == b'\x5a' * 64, 'wrote before the list'
            assert bytes(mem.r_block(at_list + mf.LINES * size, 16)) == b'\x5a' * 16, 'wrote after the list'

            k = min(max(hill, mf.HILL_MIN), mf.HILL_MAX) // 16 * 16
            rows = mf.hill_map(k)[mf.MAX_HORIZON - horizon:]
            sky = next(i for i, r in enumerate(rows) if r is not None)
            assert mem.r16(at_line) == mf.FLOOR_FIRST + sky
            assert abs(mem.r16s(at_slope) - k * 256 / h) <= 1
            assert abs(mem.r16(at_brow) - (h * 256 / np.sqrt(k) if k > 0 else 32767)) < h * 0.04 + 1

            at = cpu.r_reg(R.D0)
            for i in range(mf.LINES):
                f = lambda k: mem.r16(at_list + i * size + k)
                assert at & 1 == 0
                raw = np.frombuffer(bytes(mem.r_block(at, 42)) + bytes(mem.r_block(at + (128 if planes == 2 else 0), 42)), np.uint8).reshape(2, 42)
                b = np.unpackbits(raw, axis=1); s = 16 - (f(6) >> 4 & 15)
                name = 'line %d of x %d z %d height %d horizon %d bend %d hill %d' % (i, x, cz, h, horizon, bend, hill)
                if rows[i] is None:
                    assert not b.any(), 'sky is not empty: ' + name
                    assert f(14) == mf.sky(mf.FLOOR_FIRST + i), name
                else:
                    assert f(6) & 0xff0f == 0
                    seen = b[0, s:s+320] + 2 * b[1, s:s+320]
                    u = rows[i]; ok = False
                    exact = (u + 0.5) * (65536 * 130 // 4 // h * 4) / 65536
                    for row in {int(exact), min(mf.ROWS - 1, int(exact + 1e-3)), int(max(0, exact - 1e-3))}:
                        z = mf.depth(row); shift = x if is_road else x % (2 * mf.BAND)
                        c = left + shift * (65536 // h) * (2*u + 1) / 2 / 65536 - (bend * mf.depth(row & ~3 if row >= mf.COARSE_ROW else row) / 65536 if is_road else 0)
                        c = min(max(c, 1), mf.ROW_W - 320); n = (z + cz) >> 7 & 1
                        want = mf.colours(row, even, odd)[4*n:4*n+4]
                        ok = ok or (any((seen == pic[row, n, p:p+320]).all() for p in range(max(1, int(c) - 1), min(704, int(c) + 2) + 1))
                              and [f(14), f(18), f(22), f(26)] == want)
                    assert ok, name
                mod = f(10); at += 42 + (mod - 65536 if mod & 0x8000 else mod)
    print('floor: %d views, every line and colour right; at most %d%% of a frame for the road, %d%% for the checkerboard'
          % (2*len(cases), *(w * 100 // 141876 for w in worst)))

if __name__ == '__main__': main(sys.argv[1])
