#!/usr/bin/env python3
"""build_disk.py boot.bin game.bin address bss length out.adf [track:file...]: a disk that boots straight into the game.

The layout is described in engine/src/boot.s. The game goes to the address and starts there; the BSS is cleared.
The other files are what the game loads for itself with engine/src/disk.s, each from the start of a track.
"""
import struct, sys

DISK, TABLE, FIRST = 901120, 0x400, 0x600
LOWEST = 0x400                          # below: exception vectors
LOADER = (0x7c000, 0x80000)             # in use while loading
CLEAR = 1

def boot_checksum(boot):
    boot = bytearray(boot); boot[4:8] = bytes(4); s = 0
    for v in struct.unpack('>256L', boot):
        s += v; s = (s & 0xffffffff) + (s >> 32)
    struct.pack_into('>L', boot, 4, ~s & 0xffffffff)
    return bytes(boot)

def main(boot, game, address, bss, length, out, *others):
    boot = open(boot, 'rb').read(); data = open(game, 'rb').read()
    address, bss, length = int(address), int(bss), int(length)
    assert len(boot) == 1024 and boot[:4] == b'DOS\0'
    data += bytes(len(data) & 1); length += length & 1
    files = [(FIRST, len(data), 0, address), (0, length, CLEAR, bss)]
    spans = sorted((a, a + n) for _, n, _, a in files)
    assert all(a % 2 == 0 for a, _ in spans) and spans[0][0] >= LOWEST
    assert all(e <= s for (_, e), (s, _) in zip(spans, spans[1:])), 'files overlap in memory'
    assert all(e <= LOADER[0] or s >= LOADER[1] for s, e in spans), \
        'the game needs memory up to $%x, but the loader is at $%x' % (spans[-1][1], LOADER[0])
    assert FIRST + len(data) <= DISK, 'too big for the disk'
    disk = bytearray(DISK)
    disk[:1024] = boot_checksum(boot)
    struct.pack_into('>4s2H2L', disk, TABLE, b'SSFT', 1, len(files), address, address + 4)    # + 4: boot_info in startup.s
    for i, f in enumerate(files): struct.pack_into('>4L', disk, TABLE + 16 + 16 * i, *f)
    disk[FIRST:FIRST + len(data)] = data
    end = used = FIRST + len(data)
    for track, path in sorted((int(t), p) for t, p in (o.split(':') for o in others)):
        more = open(path, 'rb').read(); at = track * 5632
        assert at >= end, path + ' runs into what is before it on the disk'
        assert at + len(more) <= DISK, path + ': too big for the disk'
        disk[at:at + len(more)] = more; end = at + len(more); used += len(more)
    open(out, 'wb').write(disk)
    print('memory: $%x-$%x, %d bytes; %d of the first 512K free' % (address, spans[-1][1] - 1, spans[-1][1] - address, 0x80000 - spans[-1][1]))
    print('disk: %d bytes used, %d free' % (used, DISK - used))

if __name__ == '__main__': main(*sys.argv[1:])
