#!/usr/bin/env python3
"""link.py program address out.bin: place an assembled program at a fixed address.

The program is an AmigaDOS executable as vasm writes it (-Fhunkexe -kick1hunks -nosym). Its hunks go one after another from
the address: first everything with contents, in source order, then the BSS. out.bin is the contents; the BSS is not in it.
All of it has to be chip memory. Prints a memory map, and three numbers for build.sh on the last line: where to start, where
the BSS starts and its length.
"""
import struct, sys

CODE, DATA, BSS, RELOC32, END, HEADER = 0x3e9, 0x3ea, 0x3eb, 0x3ec, 0x3f2, 0x3f3
KIND = {CODE: 'code', DATA: 'data', BSS: 'empty'}

def read_hunks(d):
    """[(type, bytes, {target hunk: [offsets]})]"""
    pos = 0
    def long():
        nonlocal pos
        pos += 4; return struct.unpack_from('>L', d, pos - 4)[0]
    assert long() == HEADER and long() == 0, 'not a plain executable'
    count, first, last = long(), long(), long()
    assert first == 0 and last == count - 1
    sizes = [(long() & 0x3fffffff) * 4 for _ in range(count)]
    hunks = []
    for size in sizes:
        kind = long() & 0x3fffffff; n = long() * 4; relocs = {}
        assert kind in KIND, 'unexpected hunk $%x' % kind
        body = b''
        if kind != BSS: body = d[pos:pos + n]; pos += n
        while (t := long()) != END:
            assert t == RELOC32, 'unexpected block $%x' % t
            while (k := long()):
                target = long(); relocs.setdefault(target, []).extend(long() for _ in range(k))
        hunks.append((kind, body + bytes(size - len(body)), relocs))
    assert pos == len(d)
    return hunks

def link(d, address):
    """(contents, [(kind, address, length)], BSS address, BSS length)"""
    hunks = read_hunks(d)
    assert hunks[0][0] == CODE, 'the program must start with its code'
    order = [i for i, h in enumerate(hunks) if h[0] != BSS] + [i for i, h in enumerate(hunks) if h[0] == BSS]
    at, where = address, {}
    for i in order: where[i] = at; at += len(hunks[i][1])
    image = b''
    for i in order:
        kind, body, relocs = hunks[i]
        assert not (kind == BSS and relocs)
        if kind == BSS: continue
        body = bytearray(body)
        for target, offsets in relocs.items():
            for o in offsets:
                struct.pack_into('>L', body, o, struct.unpack_from('>L', body, o)[0] + where[target] & 0xffffffff)
        image += body
    bss = address + len(image)
    return image, [(KIND[hunks[i][0]], where[i], len(hunks[i][1])) for i in order], bss, at - bss

if __name__ == '__main__':
    program, address, out = sys.argv[1], int(sys.argv[2], 0), sys.argv[3]
    image, places, bss, length = link(open(program, 'rb').read(), address)
    for kind, at, n in places: print('  $%05x-$%05x %7d %s' % (at, at + n - 1, n, kind))
    open(out, 'wb').write(image)
    print(address, bss, length)
