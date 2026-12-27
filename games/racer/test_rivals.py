#!/usr/bin/env python3
"""test_rivals.py rivals.bin: the other bikes, on an emulated 68000.

They must stay on the road and only be shown at distances that can be drawn, whatever the player does; go round a player who is
slower, or standing still; push apart when touched; and be crashed into when hit hard from behind. Every race must be the same."""
import random, struct, sys
import machine68k as mk
CODE, STACK, END = 0x10000, 0x7f000, 0x500

m = mk.Machine(mk.CPUType.M68000, 512); cpu, mem, R = m.cpu, m.mem, mk.Register
code = open(sys.argv[1], 'rb').read(); mem.w_block(CODE, code); mem.w16(END, 0x60fe)
rivals, objects, ladder, speed, bend, camera_x, crash, bump_time, bump_push = struct.unpack('>9L', code[12:48])
count, size, osize, frame, gone, far, hit_z, length, width = struct.unpack('>9H', code[48:66])
at_x, at_speed, at_ahead, hard, edge, behind, ahead = struct.unpack('>7h', code[66:80])
objects += 2 * osize

def call(offset, **regs):
    cpu.w_sr(0x2700); cpu.w_sp(STACK); mem.w32(STACK, END); cpu.w_pc(CODE + offset)
    for r, v in regs.items(): cpu.w_reg(getattr(R, r), v & 0xffffffff)
    for _ in range(10000):
        cpu.execute(100)
        if cpu.r_pc() == END: return
    raise AssertionError('did not return')

def where(i): return mem.r32s(rivals + i * size) / 256, mem.r16s(rivals + i * size + at_x) / 16, mem.r16s(rivals + i * size + at_speed) / 256
def put(i, z, x, v, front):
    mem.w32(rivals + i * size, int(z * 256) & 0xffffffff); mem.w16(rivals + i * size + at_x, x * 16 & 0xffff); mem.w16(rivals + i * size + at_speed, int(v * 256)); mem.w16(rivals + i * size + at_ahead, front)
def update(v, ticks=1):
    mem.w16(speed, v); call(4, D4=v * ticks, D5=ticks); out = []
    for i in range(count):
        z, x, s = where(i); ob = struct.unpack('>hhhL', bytes(mem.r_block(objects + i * osize, 10))); left = ob[2] - v * ticks
        assert abs(x) <= edge and behind <= z <= ahead + 1 and 10 < s < 44, 'a rival is off the road'
        assert gone <= left < far, 'at a distance that cannot be drawn'
        if gone <= z < far: assert left == int(z // 1) and (ob[3] - ladder) in [k * frame for k in range(5)], 'shown in the wrong place'
        else: assert ob[3] == 0, 'shown when out of sight'
        out.append((z, x, s))
    return out
def drive(seed, n):
    rnd = random.Random(seed); call(0); mem.w16(crash, 0); v = 16; seen = []; passed = 0; x = 0
    for t in range(n):
        if t % 50 == 0: gas = rnd.choice((-1, 0, 1, 1)); mem.w16(bend, rnd.choice((0, 2400, -3200, 4800, -4800)) & 0xffff); aim = rnd.randrange(-170, 171)
        v = min(44, max(0, v + gas)); x += max(-9, min(9, aim - x)); mem.w16(camera_x, x & 0xffff); now = update(v, rnd.choice((1, 1, 2)))
        if seen: passed += sum(a[0] > 0 >= b[0] for a, b in zip(seen[-1], now))
        seen.append(now)
    return seen, passed

mem.w16(speed, 0); one, passed = drive(1, 20000); state = one[-1]
assert drive(1, 20000)[0] == one, 'two races were not the same'
call(0); mem.w16(bend, 0); mem.w16(camera_x, 0); mem.w16(crash, 0)         # on a long straight they go at different speeds, some almost as fast as the player
for t in range(3000): straight = update(44)
paces = sorted(s for z, x, s in straight); assert paces[0] < 36 and 40 < paces[-1] < 43 and len({int(s) for s in paces}) >= 4, 'they all go at the same speed: %s' % paces

rounds = 0                                      # a player who is slow, or has stopped, anywhere on the road
for stand in range(-145, 146, 10):
    for v in (0, 6, 12):
        call(0); mem.w16(bend, 0); mem.w16(camera_x, stand & 0xffff)
        for i in range(count): put(i, -850 - 90 * i if i < 3 else 3000, 66 * (i % 3 - 1), 33, 0)
        for t in range(400):
            for z, x, s in update(v):
                if hit_z - length <= z <= hit_z and t < 90: assert abs(x - stand) >= width, 'ran into a player who was in the way'; rounds += 1
assert rounds

kinds = {'nudge': 0, 'crash': 0, 'side': 0, 'miss': 0}
rnd = random.Random(3)
for case in range(4000):
    call(0); mem.w16(crash, 0); mem.w16(bend, 0); me = rnd.randrange(-120, 121); dx = rnd.randrange(-30, 31); v = rnd.randrange(14, 45); s = rnd.randrange(12, 40); front = rnd.random() < 0.6
    for i in range(count): put(i, 2500 + 120 * i, 0, 20, 1)
    if abs(me + dx) > edge: continue
    put(1, hit_z - rnd.randrange(1, length) if not front else hit_z - rnd.randrange(0, 15), me + dx, s, 1 if front else 0); mem.w16(speed, v); mem.w16(camera_x, me & 0xffff); call(8)
    hit, pushed = mem.r16(crash), mem.r16(bump_time)
    if abs(dx) >= width: assert not hit and not pushed and mem.r16(speed) == v; kinds['miss'] += 1; continue
    if front and v - s >= hard: assert hit and not pushed, 'should have crashed'; kinds['crash'] += 1; continue
    assert not hit and pushed and mem.r16(speed) <= v; kinds['nudge' if front else 'side'] += 1
    push = mem.r16s(bump_push); x = me; assert push * (dx if dx else 1) < 0
    for t in range(pushed): x += push / 256; mem.w16(camera_x, int(x) & 0xffff); now = update(mem.r16(speed))
    assert abs(now[1][1] - x) >= width, 'still touching afterwards'
print('rivals: %d updates, %d passed; %d times round a slow player; %s' % (20000, passed, rounds, ', '.join('%d %s' % (n, k) for k, n in kinds.items())))
