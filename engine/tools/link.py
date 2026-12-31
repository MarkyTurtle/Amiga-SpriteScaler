#!/usr/bin/env python3
"""link.py program address unpack_boot.bin out.bin: place an assembled program at a fixed address, and pack it for the boot block.

The program is an AmigaDOS executable as vasm writes it (-Fhunkexe -kick1hunks -nosym). First come the hunks that can be in any memory, then the
chip memory ones, and those that are empty (BSS) last in each. The first part can move when the game starts: see unpack_boot.s, which becomes the start of
out.bin. Prints a memory map, and for build.sh on the last line where out.bin has to be loaded, and up to where memory is needed below that: in between there is room for a picture while it loads.
"""
import struct, sys
from collections import namedtuple
from pack import pack

CODE, DATA, BSS, RELOC32, END, HEADER = 0x3e9, 0x3ea, 0x3eb, 0x3ec, 0x3f2, 0x3f3
TOP = 0x7bf00                           # the boot block's file table and loader are above
PARAMETERS = 28                         # in unpack_boot.s
Hunk = namedtuple('Hunk', 'kind body relocs chip')
KIND = {CODE: 'code', DATA: 'data', BSS: 'empty'}

def read_hunks(d):
    """[Hunk]: type, bytes, {target hunk: [offsets]}, does it have to be in chip memory?"""
    pos = 0
    def long():
        nonlocal pos
        pos += 4; return struct.unpack_from('>L', d, pos - 4)[0]
    assert long() == HEADER and long() == 0, 'not a plain executable'
    count, first, last = long(), long(), long()
    assert first == 0 and last == count - 1
    sizes = [long() for _ in range(count)]
    hunks = []
    for size in sizes:
        chip = bool(size & 0x40000000); size = (size & 0x3fffffff) * 4
        kind = long() & 0x3fffffff; n = long() * 4; relocs = {}
        assert kind in KIND, 'unexpected hunk $%x' % kind
        body = b''
        if kind != BSS: body = d[pos:pos + n]; pos += n
        while (t := long()) != END:
            assert t == RELOC32, 'unexpected block $%x' % t
            while (k := long()):
                target = long(); relocs.setdefault(target, []).extend(long() for _ in range(k))
        hunks.append(Hunk(kind, body + bytes(size - len(body)), relocs, chip))
    assert pos == len(d)
    return hunks

Program = namedtuple('Program', 'contents places where movable empty size addresses')

def link(d, address, other=None):
    """The program at an address, or with its first part somewhere else.
    contents: of all but the empty part. places: [(kind, address, length)]. where: {hunk: address}. movable: length of the first part.
    empty, size: the last part. addresses: where in the contents there is an address in the first part"""
    hunks = read_hunks(d)
    assert hunks[0].kind == CODE and not hunks[0].chip, 'the program must start with its code'
    every = range(len(hunks)); part = lambda chip, bss: [i for i in every if hunks[i].chip == chip and (hunks[i].kind == BSS) == bss]
    first = part(False, False) + part(False, True); order = first + part(True, False) + part(True, True)
    at, home, where = address, {}, {}
    for i in order: home[i] = at; at += len(hunks[i].body)
    movable = sum(len(hunks[i].body) for i in first); end = at
    for i in order: where[i] = home[i] + (other - address if other and i in first else 0)
    contents = bytearray(); addresses = []; empty = end
    for i in order:
        kind, body, relocs, chip = hunks[i]
        assert not (kind == BSS and relocs)
        if kind == BSS and chip: empty = min(empty, home[i]); continue
        body = bytearray(body)
        for target, offsets in relocs.items():
            for o in offsets:
                struct.pack_into('>L', body, o, struct.unpack_from('>L', body, o)[0] + where[target] & 0xffffffff)
                if target in first: addresses.append(home[i] - address + o)
        contents += body
    assert empty == address + len(contents)
    return Program(bytes(contents), [(KIND[hunks[i].kind] + (', chip' if hunks[i].chip else ''), where[i], len(hunks[i].body)) for i in order], where, movable, empty, end - empty, sorted(addresses))

def list_of(addresses):
    """for unpack_boot.s"""
    out = bytearray(); last = 0
    for a in addresses: n = (a - last) // 2; assert (a - last) % 2 == 0 and (n or a == 0); out += bytes([n]) if 0 < n < 256 else struct.pack('>L', n); last = a
    return bytes(out) + bytes(4)

def loadable(p, address, stub, top=TOP):
    """(what the boot block loads, where to)"""
    data = p.contents + list_of(p.addresses); packed, margin = pack(data); stub = bytearray(stub)
    struct.pack_into('>6L', stub, PARAMETERS, address, len(data), address, p.empty, p.size, p.movable)
    out = bytes(stub) + packed; out += bytes(-len(out) % 4); at = top - len(out)
    assert at >= address + len(data), 'no room to unpack the game'
    return out, at

if __name__ == '__main__':
    program, address, stub, out = sys.argv[1], int(sys.argv[2], 0), sys.argv[3], sys.argv[4]
    p = link(open(program, 'rb').read(), address)
    for kind, at, n in p.places: print('  $%05x-$%05x %7d %s' % (at, at + n - 1, n, kind))
    assert p.empty + p.size <= TOP, 'the game ends at $%x: too much' % (p.empty + p.size)
    print('memory: $%x-$%x, %d bytes; %d left. With other memory, %d more of chip memory' % (address, p.empty + p.size - 1, p.empty + p.size - address, TOP - p.empty - p.size, p.movable))
    data, at = loadable(p, address, open(stub, 'rb').read()); open(out, 'wb').write(data)
    print(at, address + len(p.contents) + len(list_of(p.addresses)))
