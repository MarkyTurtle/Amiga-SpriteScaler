#!/usr/bin/env python3
"""test_crash.py crash.bin: running into things at every speed, on an emulated 68000.

The kind of crash must follow from the speed; passing beside something must be no crash; and every crash must run to its end the
same way at any frame rate, show only pictures that there are, and leave the bike standing at the side of the road."""
import random, struct, sys
import machine68k as mk
CODE, STACK, END = 0x10000, 0x7f000, 0x500

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe)
crash, speed, camera_x, objects, image, player_y, overlays, halves, _, _, wreck, puff = struct.unpack('>12L', code[12:60])
leans, hit_z, line, size, kerb, count = struct.unpack('>6H', code[60:72])

def call(offset, **regs):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset)
    for r, v in regs.items(): cpu.w_reg(getattr(R, r), v & 0xffffffff)
    for _ in range(10000):
        cpu.execute(100)
        if cpu.r_pc() == END: return cpu.r_reg(R.D4) & 0xffff
    raise AssertionError('did not return')

def meet(half, beside, side, fast, x=250):
    """Drive past or into something that is `beside` to the right of the bike. Returns the kind of crash."""
    call(8); mem.w16(camera_x, side * x & 0xffff); mem.w16(speed, fast)
    for i in range(count): mem.w_block(objects + i * size, struct.pack('>hhhL', 2000, 0, 1500, 1)); mem.w16(halves + 2 * i, 30)
    z = hit_z + 200; k = random.randrange(count)
    while z > hit_z - 30:
        mem.w_block(objects + k * size, struct.pack('>hhhL', side * x + beside, 0, z, 1)); mem.w16(halves + 2 * k, half); call(0, D4=fast); z -= fast
        if mem.r16(crash): return mem.r16(crash)
    return 0

def follow(steps):
    """What there is to see after each fiftieth that is shown, until it is over."""
    seen = {}; t = far = 0
    for step in steps:
        far += call(4, D5=step); t += step; what = [mem.r16(crash), mem.r16(speed), mem.r16s(camera_x), mem.r16s(image), mem.r16s(player_y), far]
        over = [struct.unpack('>Lhh', bytes(mem.r_block(overlays + 8 * i, 8))) for i in range(2)]
        what += [o if o[0] else 0 for o in over]; seen[t] = what
        assert 0 <= what[3] < leans + 16, 'no such picture of the rider'
        entry, now = struct.unpack('>2L', code[72:80]); assert over[1][0] in (0, entry), 'not the wreck'
        for (e, _, _), first, n in ((over[0], puff, 5), ((mem.r32(now) if over[1][0] else 0, 0, 0), wreck, 16)): assert e == 0 or (e - first) % 32 == 0 and 0 <= (e - first) // 32 < n, 'no such overlay'
        if not what[0]: return seen
        assert t < 400, 'it never ends'

random.seed(1987); cases = 0; longest = {}
for side in (1, -1):
    for half in (32, 11, 22):
        for fast in range(1, 45):
            for beside in (half + 1, -half - 1): assert meet(half, beside, side, fast) == 0, 'hit something it had missed'
            kind = meet(half, random.randint(-half, half), side, fast); assert kind == (3 if fast >= 31 else 2 if fast >= 18 else 1), 'the wrong kind of crash'
            state = bytes(mem.r_block(CODE, len(code))); one = follow([1] * 500)
            last = max(one); end = one[last]; assert end[1] == 0 and abs(end[2]) <= kerb and end[3] == leans // 2 and end[6:] == [0, 0], 'not back on the road'
            assert min(v[4] for v in one.values()) >= 105, 'the rider goes too high for the sprites'
            mem.w_block(CODE, state); other = follow([random.choice((1, 2, 2, 3)) for _ in range(500)])
            assert all(other[t] == one[t] for t in other if t in one), 'different at another frame rate'
            longest[kind] = max(longest.get(kind, 0), last); cases += 1
print('crash: %d, at every speed and the same at any frame rate; back on the road in %s seconds' % (cases, ', '.join('%.1f' % (longest[k] / 50) for k in (1, 2, 3))))
