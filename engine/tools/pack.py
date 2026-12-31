"""pack.py - LZ4 blocks for engine/src/unpack.s, and how much room it takes to unpack them where they are."""
import lz4.block

def pack(data):
    """(packed, margin): unpacked to address A, the packed data may start at A + margin or later, over the same memory."""
    c = lz4.block.compress(data, mode='high_compression', compression=12, store_size=False)
    assert lz4.block.decompress(c, uncompressed_size=len(data)) == data
    at = out = margin = 0
    def length(n):
        nonlocal at
        if n == 15:
            while True:
                n += c[at]; at += 1
                if c[at - 1] != 255: break
        return n
    while at < len(c):
        token = c[at]; at += 1; n = length(token >> 4); at += n; out += n; margin = max(margin, out - at)
        if at >= len(c): break
        at += 2; out += length(token & 15) + 4; margin = max(margin, out - at)
    assert out == len(data)
    return c, margin

def pack_zx0(data):
    """The same with ZX0, for engine/src/zx0.s. Needs salvador, from https://github.com/emmanuel-marty/salvador."""
    import os, subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, 'a'), os.path.join(d, 'b'); open(a, 'wb').write(data); subprocess.run(['salvador', a, b], check=True, stdout=subprocess.DEVNULL); c = open(b, 'rb').read()
    at, bits, out, margin, offset = 0, 0x80, bytearray(), 0, 1
    def bit():
        nonlocal at, bits
        bits <<= 1
        if bits & 0xff == 0: bits = c[at] << 1 | 1; at += 1
        bits &= 0x1ff; v = bits >> 8; bits &= 0xff; return v
    def length(n=1, known=False):
        if known: n = n * 2 + bit()
        while not bit(): n = n * 2 + bit()
        return n
    kind = 0
    while len(out) < len(data):
        if kind == 0:
            n = length(); out += c[at:at + n]; at += n; margin = max(margin, len(out) - at)
            if len(out) >= len(data): break
            kind = 2 if not bit() else 1
        if kind == 2: n = length()
        else:
            high = -2
            while not bit(): high = high * 2 + bit()
            low = c[at]; at += 1; offset = -(((high + 1 & 0xff) << 8 | low) - 65536 >> 1); n = (1 if low & 1 else length(1, True)) + 1
        for _ in range(n): out.append(out[-offset])
        margin = max(margin, len(out) - at)
        if len(out) < len(data): kind = bit()
    assert bytes(out) == data, 'ZX0 does not give it back'; return c, margin
