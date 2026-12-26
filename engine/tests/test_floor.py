#!/usr/bin/env python3
"""test_floor.py harness.bin: run floor_update on an emulated 68000, then follow the copper list line by line as the
display hardware would, and compare every floor pixel and colour with the picture worked out in Python."""
import os, struct, sys
import numpy as np
import machine68k as mk
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import make_floor as mf
CODE, LIST, STACK, END = 0x10000, 0x60100, 0x7f000, 0x500

def main(binary):
    m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
    code = open(binary, 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe)
    road, checker, size = struct.unpack('>3L', code[40:52]); assert size == 28
    floors = [(road, mf.road_row, mf.ROAD, mf.ROAD_CENTRE - 160), (checker, mf.checker_row, mf.CHECKER, mf.CHECK_ORIGIN - 160)]
    art = [np.array([f[1](i) for i in range(mf.LINES)]) for f in floors]
    rng = np.random.default_rng(1986); worst = 0
    cases = [(0, 0, 0), (4800, 0, 320), (-4800, 65535, -320), (0, 127, 1), (0, 128, -1)]
    cases += [(int(rng.integers(-4800, 4801)), int(rng.integers(65536)), int(rng.integers(-320, 321))) for _ in range(60)]
    for bend, cz, cx in cases:
        for (addr, _, (even, odd), left), pic in zip(floors, art):
            mem.w_block(LIST - 64, b'\x5a' * (mf.LINES * size + 128))
            cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + 36)
            for r, v in ((R.A0, LIST), (R.A1, addr), (R.D3, bend), (R.D4, cz), (R.D5, cx)): cpu.w_reg(r, v & 0xffffffff)
            cycles = 0
            while cpu.r_pc() != END: cycles += cpu.execute(100).cycles; assert cycles < 200000
            worst = max(worst, cycles)
            assert bytes(mem.r_block(LIST - 64, 64)) == b'\x5a' * 64, 'wrote before the list'
            assert bytes(mem.r_block(LIST + mf.LINES * size, 64)) == b'\x5a' * 64, 'wrote after the list'
            at = cpu.r_reg(R.D0); is_road = addr == road
            shift = cx if is_road else cx % (2 * mf.BAND)
            for i in range(mf.LINES):
                f = lambda k: mem.r16(LIST + i * size + k)
                assert at & 1 == 0 and f(6) & 0xff0f == 0
                raw = np.frombuffer(bytes(mem.r_block(at, 42)) + bytes(mem.r_block(at + 128, 42)), np.uint8).reshape(2, 42)
                b = np.unpackbits(raw, axis=1); s = 16 - (f(6) >> 4)
                seen = b[0, s:s+320] + 2 * b[1, s:s+320]
                z = mf.depth(i)
                x = left + shift * (65536 // 130) * (2*i + 1) / 2 / 65536 - (bend * z / 65536 if is_road else 0)
                x = min(max(x, 1), mf.ROW_W - 320)
                ok = any((seen == pic[i, c:c+320]).all() for c in range(max(1, int(x) - 1), min(704, int(x) + 2) + 1))
                assert ok, 'bend %d z %d x %d: line %d is wrong' % (bend, cz, cx, i)
                c = mf.colours(i, even, odd); n = 4 * ((z + cz) >> 7 & 1)
                assert [f(k) for k in (14, 18, 26)] == [c[n], c[n+1], c[n+3]], 'colours of line %d' % i
                assert f(22) == 0x5a5a, 'colour 10 is set once, by build_copper'
                mod = f(10); at += 42 + (mod - 65536 if mod & 0x8000 else mod)
    print('floor: %d views, every line and colour right; at most %d CPU cycles, %d%% of a frame' % (2*len(cases), worst, worst * 100 // 141876))

if __name__ == '__main__': main(sys.argv[1])
