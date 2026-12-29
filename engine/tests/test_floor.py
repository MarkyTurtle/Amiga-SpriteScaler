#!/usr/bin/env python3
"""test_floor.py harness.bin backdrop: run floor_update on an emulated 68000, then follow the copper list line by line as the
display hardware would, and compare every floor pixel and colour with the picture worked out in Python."""
import os, struct, sys
import numpy as np
import machine68k as mk
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
import make_floor as mf
import make_backdrop as mb
CODE, LIST, VIEW, STACK, END = 0x10000, 0x60100, 0x5f000, 0x7f000, 0x500

def signed(v): return v - 65536 if v & 0x8000 else v

def main(binary, backdrop):
    m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
    code = open(binary, 'rb').read(); assert CODE + len(code) < VIEW, 'the harness is too big'
    mem.w_block(CODE, code); mem.w16(END, 0x60fe)
    road, checker, size = struct.unpack('>3L', code[40:52]); assert size == 28
    at_slope, at_line, at_brow = struct.unpack('>3L', code[52:64])
    state_end, stages = struct.unpack('>2L', code[68:76]); fence = b'\x5a' * 64
    rng = np.random.default_rng(1986); worst = {}

    def run(floor, at_list, view):
        """Twice: the second time is what a game sees, as little has changed. Returns the lines as (pixels, colours)."""
        mem.w_block(VIEW, struct.pack('>hHhhhhh', *view))
        for repeat in range(2):
            cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + 36)
            for r, v in ((R.A0, at_list), (R.A1, floor), (R.A2, VIEW), (R.A6, 0x12345678)): cpu.w_reg(r, v)
            cycles = 0
            while cpu.r_pc() != END: cycles += cpu.execute(100).cycles; assert cycles < 200000
        assert cpu.r_reg(R.A6) == 0x12345678 and cpu.r_sp() == STACK + 4
        worst[floor] = max(worst.get(floor, 0), cycles)
        assert bytes(mem.r_block(at_list - 64, 64)) == fence, 'wrote before the list'
        assert bytes(mem.r_block(at_list + mf.LINES * size, 16)) == fence[:16], 'wrote over the end of the list'
        assert bytes(mem.r_block(at_list + state_end, 64)) == fence, 'wrote after the list'
        at = cpu.r_reg(R.D0); lines = []
        for i in range(mf.LINES):
            scroll, modulo, c0, c9, c10, c11 = struct.unpack('>6H', b''.join(bytes(mem.r_block(at_list + i * size + k, 2)) for k in (6, 10, 14, 26, 18, 22)))
            assert at & 1 == 0 and scroll & 0xff0f in (0, 0x5a0a)      # that is a line of sky: never written
            raw = np.frombuffer(bytes(mem.r_block(at, 42)) + bytes(mem.r_block(at + 128, 42)), np.uint8).reshape(2, 42)
            b = np.unpackbits(raw, axis=1); s = 16 - (scroll >> 4 & 15)
            lines.append((b[0, s:s+320] + 2 * b[1, s:s+320], (c0, c9, c10, c11)))
            at += 42 + signed(modulo)
        return lines

    def new_list(at):
        mem.w_block(at - 64, fence); mem.w_block(at, (fence * 100)[:mf.LINES * size + 16])
        mem.w_block(at + mf.LINES * size + 16, struct.pack('>H', mf.LINES) + bytes(state_end - mf.LINES * size - 18))
        mem.w_block(at + state_end, fence)

    picture, shades = mb.BACKDROPS[backdrop](mf.BACKDROP_WRAP, mf.BACKDROP_LINES, mf.rgb(mf.HAZE))
    picture = np.tile(picture, (1, 3)); shades = [tuple(mf.word(c) for c in line) for line in shades]
    def above(i, line, bottom, pan, name):
        """A line above the floor: the backdrop, or nothing."""
        seen, colours = line; k = i - (bottom - mf.BACKDROP_LINES)
        assert colours[0] == mf.sky(mf.FLOOR_FIRST + i), 'sky: ' + name
        if k < 0: assert not seen.any(), 'not empty: ' + name
        else:
            c = pan % mf.BACKDROP_WRAP + 1
            assert (seen == picture[k, c:c+320]).all() and colours[1:] == shades[k], 'backdrop: ' + name

    def like(seen, picture, column):
        """The sums are done in fixed point, so one column either way will do."""
        low, high = 1 - mf.BESIDE, mf.ROW_W - 320 + mf.BESIDE; c = int(np.floor(min(max(column, low), high)))
        picture = np.pad(picture, mf.BESIDE)    # grass goes on beside the picture
        return any((seen == picture[p:p+320]).all() for p in range(max(low, c - 1) + mf.BESIDE, min(high, c + 2) + mf.BESIDE + 1))

    # the lists are kept from one view to the next, as in a game
    art = np.array([[mf.road_row(i, o) for o in (0, 1)] for i in range(mf.ROWS)])
    # the picture itself, against numbers written here: grass, kerb, tarmac, lane line, tarmac... at the scale of 1
    edges = [0, 368, 388, 468, 475, 549, 556, 636, 656, 1024]
    for odd, values in ((0, (0, 1, 2, 3, 2, 3, 2, 1, 0)), (1, (0, 3, 2, 2, 2, 2, 2, 3, 0))):
        for a, b, v in zip(edges, edges[1:], values):
            assert (art[mf.ROAD_HEIGHT - 1, odd, a + 2:b - 2] == v).all(), 'the road is not the right shape'
    assert not art[..., :mf.BESIDE].any() and not art[..., -mf.BESIDE:].any(), 'the road is too wide to go on beside the picture'
    new_list(LIST); views = 0
    cases = [(0, 0, 0, 0, 0), (320, 0, 6400, 592, 511), (-320, 65535, -6400, -208, -1)]
    cases += [tuple(int(rng.integers(a, b + 1)) for a, b in ((-320, 320), (0, 65535), (-6400, 6400), (-230, 610), (-32768, 32767))) for _ in range(120)]
    # and a drive where the hill changes little by little, or not at all
    cases += [(0, 40 * i, 0, abs(i % 200 - 100) * 8 // (1 + i // 200) - 200, i) for i in range(400)]
    for case, (x, cz, bend, hill, pan) in enumerate(cases):
        if case in (200, 350):  # lane lines of another colour, then none, with other shades of tarmac
            mf.LANE, mf.TARMAC = ((0xfd2, (0x555, 0x444)), (None, (0x99a, 0x778)))[case > 200]; new_list(LIST)
            mem.w_block(mem.r32(road + 8), b''.join(struct.pack('>8H', *mf.road_colours(i)) for i in range(mf.FAR_ROWS + 3)))
        name = 'road, x %d z %d bend %d hill %d: line ' % (x, cz, bend, hill)
        lines = run(road, LIST, (x, cz, mf.ROAD_HEIGHT, mf.HORIZON, bend, hill, pan)); views += 1
        k = (min(max(hill, mf.HILL_MIN), mf.HILL_MAX) - mf.HILL_MIN + mf.HILL_STEP // 2) // mf.HILL_STEP * mf.HILL_STEP + mf.HILL_MIN; k = min(mf.HILLS, key=lambda h: abs(h - k))
        rows = mf.hill_map(k)[mf.MAX_HORIZON - mf.HORIZON:]
        assert mem.r16(at_line) == mf.FLOOR_FIRST + next(i for i, r in enumerate(rows) if r is not None)
        assert abs(mem.r16s(at_slope) - k * 256 / mf.ROAD_HEIGHT) <= 1
        assert abs(mem.r16(at_brow) - (mf.ROAD_HEIGHT * 256 / np.sqrt(k) if k > 0 else 32767)) < 7
        sky = next(i for i, r in enumerate(rows) if r is not None)
        for i, (row, (seen, colours)) in enumerate(zip(rows, lines)):
            if row is None:
                above(i, lines[i], max(sky, mf.HORIZON - mf.FLOOR_FIRST), pan, name + str(i))
                continue
            odd = mf.depth(row, mf.ROAD_HEIGHT) + cz >> 7 & 1
            z = mf.depth(row, mf.ROAD_HEIGHT)
            column = mf.ROAD_CENTRE - 160 + x * (65536 // mf.ROAD_HEIGHT) * (row + 0.5) / 65536 - bend * z / 65536
            assert like(seen, art[row, odd], column), name + str(i)
            colours = [c & 0xfff for c in colours]      # (bit 15 says which band, for floor.s)
            assert list(colours) == mf.road_colours(row)[4*odd:4*odd+4], name + str(i)

    art = np.array([mf.checker_row(i, 0) for i in range(mf.CHECKER_ROWS + 1)])
    new_list(LIST); x, cz, height, horizon = 0, 0, 130, 100; stage = 0
    for case in range(260):
        if case % 4 == 0:       # anywhere at all; otherwise a little further on, as in a game
            x, cz, height, horizon = (int(rng.integers(a, b + 1)) for a, b in ((-640, 640), (0, 65535), (mf.LOWEST_CHECKER, 320), (mf.LOWEST_HORIZON, mf.MAX_HORIZON)))
        else:
            x += int(rng.integers(-16, 17)); cz = cz + int(rng.integers(0, 80)) & 65535
            height = min(max(height + int(rng.integers(-16, 17)), mf.LOWEST_CHECKER), 320)
            horizon = min(max(horizon + int(rng.integers(-3, 4)), mf.LOWEST_HORIZON), mf.MAX_HORIZON)
        if rng.random() < 0.1:  # another stage
            stage = int(rng.integers(len(mf.CHECKER_STAGES))); mem.w32(checker + 4 * 2, mem.r32(stages + 4 * stage))
        name = 'checkerboard, x %d z %d height %d horizon %d: line ' % (x, cz, height, horizon)
        pan = int(rng.integers(-600, 600)); lines = run(checker, LIST, (x, cz, height, horizon, 0, 0, pan)); views += 1
        far = 36 * height // 130 + 1
        for i, (seen, colours) in enumerate(lines):
            u = i - (horizon - mf.FLOOR_FIRST)
            if u < 0:
                above(i, lines[i], horizon - mf.FLOOR_FIRST, pan, name + str(i))
                continue
            step = 65536 * 130 // 4 // height * 4 / 65536
            column = mf.CHECK_ORIGIN - 160 + (x & 2 * mf.STRIP - 1) * (65536 // height) * (u + 0.5) / 65536
            row = int((u + 0.5) * step)
            # the second plane shows the row after
            assert like(seen, (art[row] & 1) + (art[row + 1] & 2), column), name + str(i)
            assert colours[1] == colours[2] == mf.checker_middle(stage), name + str(i)
            if u < far:
                bands = {mf.depth(row) + cz >> 7 & 7}; table = mf.checker_colours(min(row, mf.FAR_ROWS), stage)
            else:               # the edge of a band may be a line either way
                bands = {int(256 * height / (u + 0.5 + e) + cz) >> 7 & 7 for e in (-0.55, 0, 0.55)}; table = mf.checker_colours(mf.FAR_ROWS, stage)
            assert (colours[0], colours[3]) in [tuple(table[2*b:2*b+2]) for b in bands], name + str(i)
    print('floor: %d views, every line and colour right; at most %d%% of a frame for the road, %d%% for the checkerboard'
          % (views, worst[road] * 100 // 141876, worst[checker] * 100 // 141876))

if __name__ == '__main__': main(*sys.argv[1:3])
