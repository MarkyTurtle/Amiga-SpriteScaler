#!/usr/bin/env python3
"""test_boot.py disk.adf game.hunks: boot a disk on an emulated 68000 with a model of the floppy drive.

A faked exec calls the boot block as Kickstart does. The boot block and the 4489_byteloader then run for real, reading MFM
tracks, until the game would start. unpack_boot.s unpacks it. Checked: every byte of the game is at its address, the empty part is
empty, and the game was told the right drive and memory. Done from DF0 and from DF2, with 512K of chip memory and with more, with and without other
memory, with reads starting at a random sector as on a real drive, and
with memory full of rubbish beforehand. The track encoding is from the IK+ project's ikfloppy.py.
"""
import os, random, struct, sys
import machine68k as mk
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../tools'))
from link import PARAMETERS, link

EXEC, BOOT, CODE, UNITS, REQUEST, STOP = 0x78000, 0x70000, 0x77000, 0x3000, 0x77800, 0x7bffc

def odd_even(longs):
    return b''.join(struct.pack('>L', v >> 1 & 0x55555555) for v in longs) + b''.join(struct.pack('>L', v & 0x55555555) for v in longs)

def checksum(b):
    x = 0
    for v in struct.unpack('>%dL' % (len(b) // 4), b): x ^= v
    return x & 0x55555555

def clocked(b, last):
    """Add MFM clock bits: a 1 between two 0 data bits."""
    n = len(b) * 8; d = int.from_bytes(b, 'big')
    clock = ~(d << 1 | d >> 1 | (last << (n - 1))) & int('AA' * len(b), 16)
    return (d | clock).to_bytes(len(b), 'big')

def track_mfm(adf, track):
    out = b''
    for s in range(11):
        at = (track * 11 + s) * 512
        head = odd_even([0xff000000 | track << 16 | s << 8 | 11 - s]) + bytes(32)
        data = odd_even(struct.unpack('>128L', adf[at:at + 512]))
        out += b'\xaa' * 4 + b'\x44\x89' * 2 + clocked(head + odd_even([checksum(head)]) + odd_even([checksum(data)]) + data, 1)
    return out + b'\xaa' * 800

def sectors(raw, track):
    """The other way: 11 sectors out of what is on a track, wherever it starts. Clock bits, header and sums have to be right."""
    bits = ''.join('{:08b}'.format(b) for b in raw + raw[:3000]); assert '11' not in bits[:len(raw) * 8 - 16].replace(' ', '') and '00000' not in bits[:len(raw) * 8 - 16], 'not MFM'
    found = {}; mark = '{:032b}'.format(0x44894489); at = bits.find(mark)
    while 0 <= at and len(found) < 11:
        b = int(bits[at + 32:at + 32 + 1080 * 8], 2).to_bytes(1080, 'big'); long = lambda i: struct.unpack_from('>L', b, i)[0] & 0x55555555
        head = long(0) << 1 | long(4); assert head >> 24 == 0xff and head >> 16 & 255 == track and head & 255 == 11 - (head >> 8 & 255), 'a wrong header'
        assert long(44) == checksum(b[:40]) and long(52) == checksum(b[56:]), 'a wrong sum'
        found[head >> 8 & 255] = b''.join(struct.pack('>L', long(56 + i) << 1 | long(568 + i)) for i in range(0, 512, 4)); at = bits.find(mark, at + 32)
    assert sorted(found) == list(range(11)), 'sectors missing'
    return b''.join(found[i] for i in range(11))

class Drive:
    def __init__(self, mem, adf, unit, seed):
        self.mem, self.adf, self.unit, self.rnd = mem, adf, unit, random.Random(seed)
        self.cyl, self.sel, self.motor, self.prb, self.armed, self.done, self.beam = 40, False, False, 0xff, False, False, 0
        self.ptr = [0, 0]; self.tracks = 0; self.cache = {}
        long = lambda f: lambda a: f(a) << 16 | f(a + 2)
        mem.set_special_range_read_funcs(0xdf0000, 1, lambda a: self.r16(a & ~1) >> (0 if a & 1 else 8) & 255, self.r16, long(self.r16))
        mem.set_special_range_write_funcs(0xdf0000, 1, lambda a, v: None, self.w16,
                                          lambda a, v: (self.w16(a, v >> 16), self.w16(a + 2, v & 0xffff)))
        mem.set_special_range_read_funcs(0xbf0000, 1, self.c8, lambda a: self.c8(a) << 8 | self.c8(a + 1), lambda a: 0)
        mem.set_special_range_write_funcs(0xbf0000, 1, self.cw8, lambda a, v: self.cw8(a, v & 255), lambda a, v: None)
    def r16(self, a):
        r = a & 0x1fe
        if r in (4, 6):
            self.beam = (self.beam + 40) % (313 * 227); line = self.beam // 227
            return line >> 8 if r == 4 else (line & 255) << 8 | self.beam % 227
        return 2 if r == 0x1e and self.done else 0
    def w16(self, a, v):
        r = a & 0x1fe
        if r in (0x20, 0x22): self.ptr[(r - 0x20) // 2] = v
        elif r == 0x9c and not v & 0x8000 and v & 2: self.done = False
        elif r == 0x180: assert v & 0xfff != 0xf00, 'the loader gave up: red screen'
        elif r == 0x24:
            if not v & 0x8000: self.armed = False
            elif not self.armed: self.armed = True
            else:
                self.armed = False
                if self.sel and self.motor:
                    t = self.cyl * 2 + (not self.prb & 4)
                    m = self.cache.setdefault(t, track_mfm(self.adf, t))
                    start = self.rnd.randrange(11) * 1088 + 6; n = (v & 0x3fff) * 2
                    self.mem.w_block(self.ptr[0] << 16 | self.ptr[1], (m[start:] + m + m)[:n]); self.done = True; self.tracks += 1
    def c8(self, a):
        if a & 0xffff00 == 0xbfd100: return self.prb                    # what was last written
        if a != 0xbfe001: return 0
        v = 0xff
        if self.sel: v &= ~((0x20 if self.motor else 0) | (0x10 if self.cyl == 0 else 0))
        return v
    def cw8(self, a, v):
        if a & 0xffff00 != 0xbfd100: return
        sel = not v & 8 << self.unit
        if sel and not self.sel: self.motor = not v & 0x80
        if sel and self.prb & 1 and not v & 1: self.cyl = max(0, self.cyl - 1) if v & 2 else min(79, self.cyl + 1)
        self.sel, self.prb = sel, v

def boot(adf, hunks, unit, chip, slow_end):
    """chip: how much chip memory. slow_end: where the memory from $c00000 on ends, if there is any"""
    m = mk.Machine(mk.CPUType.M68000, 16384); cpu, mem, R = m.cpu, m.mem, mk.Register
    mem.w_block(0x400, random.Random(unit).randbytes(0x6fc00))
    adf = bytearray(adf); address = 0x400; at = struct.unpack_from('>L', adf, 0x408)[0]
    files = [struct.unpack_from('>4L', adf, 0x410 + 16 * i) for i in range(struct.unpack_from('>H', adf, 0x406)[0])]; struct.pack_into('>L', adf, files[-1][0] + PARAMETERS + 8, STOP); mem.w16(STOP, 0x60fe)     # stop where the game would start
    drive = Drive(mem, bytes(adf), unit, unit)
    if chip < 0x200000:                         # nothing there
        mem.set_special_range_read_funcs(chip, (0x200000 - chip) >> 16, lambda a: 0xff, lambda a: 0xffff, lambda a: 0xffffffff); mem.set_special_range_write_funcs(chip, (0x200000 - chip) >> 16, *[lambda a, v: None] * 3)
    # a little of exec: OpenDevice, SuperState, the chip memory's size and the list of memory
    mem.w_block(EXEC - 0x1bc, bytes.fromhex('4ef9%08x' % CODE)); mem.w_block(EXEC - 0x96, bytes.fromhex('4e75'))
    mem.w_block(CODE, bytes.fromhex('2200e9890681%08x2341001870004e75' % UNITS))
    mem.w32(EXEC + 0x3e, chip if unit else 0);            # (some Kickstarts do not say)
    chip_node, small, slow, tail = (EXEC + 0x200 + 0x40 * i for i in range(4))
    flags = 2 + (unit == 0) if chip == 0x200000 else 0; mem.w16(EXEC + 0x128, flags)          # AttnFlags
    nodes = [(small, 1, 0xd80000, 0xd90000)] + ([(slow, 1, 0xc00020, slow_end)] if slow_end else []) + [(chip_node, 3, 0x420, chip)]; mem.w32(EXEC + 0x142, small)
    for (node, kind, low, high), after in zip(nodes, [n[0] for n in nodes[1:]] + [tail]):
        mem.w32(node, after); mem.w16(node + 14, kind); mem.w32(node + 0x14, low); mem.w32(node + 0x18, high)
    mem.w32(tail, 0)
    device = CODE + 0x100; mem.w32(device + 10, device + 0x40); mem.w_block(device + 0x40, b'trackdisk.device\0')
    mem.w32(REQUEST + 0x14, device); mem.w32(REQUEST + 0x18, UNITS + 16 * unit)
    mem.w_block(BOOT, bytes(adf[:1024]))
    cpu.w_sr(0x2000); cpu.w_sp(0x77f00); cpu.w_pc(BOOT + 12); cpu.w_reg(R.A6, EXEC); cpu.w_reg(R.A1, REQUEST); unpacking = 0
    for _ in range(30000):
        n = cpu.execute(20000).cycles; unpacking += n * (cpu.r_pc() >= at and cpu.r_pc() < STOP and drive.tracks > 3)
        if cpu.r_pc() == STOP: break
    else: raise AssertionError('did not start the game: PC $%x' % cpu.r_pc())
    other = max([(0xd80000, 0x10000)] + ([(0xc00020, slow_end - 0xc00020)] if slow_end else []), key=lambda piece: piece[1])
    p = link(hunks, address); moves = other[1] >= p.movable + 8; home = address
    if moves: home = other[0]; p = link(hunks, address, home)
    spare = max([(0, 0)] + [(p.movable, address)] * moves + [(chip - 0x80000, 0x80000)] * (chip > 0x80000))
    got = bytearray(mem.r_block(home, p.movable))
    slow = slow_end - 0xc00020 if slow_end else 0; assert struct.unpack_from('>2L', got, 28) == (slow + 0x10000, 0), 'the amounts of slow and fast memory: %s' % (struct.unpack_from('>2L', got, 28),)
    assert struct.unpack_from('>6L', got, 4) == (unit, chip | flags << 24, *other, spare[1], spare[0]), 'boot_info'
    got[4:36] = p.contents[4:36]
    assert bytes(got) + bytes(mem.r_block(address + p.movable, len(p.contents) - p.movable)) == p.contents, 'the game is not as assembled'
    assert not any(mem.r_block(p.empty, p.size)), 'the empty part is not'
    assert cpu.r_sr() & 0x2700 == 0x2700
    return drive.tracks, unpacking

if __name__ == '__main__':
    adf, hunks = (open(p, 'rb').read() for p in sys.argv[1:3])
    done = [boot(adf, hunks, *machine) for machine in ((0, 0x80000, 0), (2, 0x80000, 0xc80000), (0, 0x100000, 0), (0, 0x200000, 0xd80000), (0, 0x80000, 0xc08000))]
    print('boot: loaded and ready to start on five machines, %d tracks read, %.1f seconds to unpack' % (done[0][0], done[0][1] / 7093790))
