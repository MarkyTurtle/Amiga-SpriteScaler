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
