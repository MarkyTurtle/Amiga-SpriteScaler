#!/usr/bin/env python3
"""check_disk.py disk.adf program filesdir: boot block, checksums, and every file read back from the raw sectors."""
import os, struct, sys
d = open(sys.argv[1], 'rb').read(); program, files = sys.argv[2:4]
B = lambda s: d[s*512:s*512+512]
W = lambda s: struct.unpack('>128I', B(s))
def good(s): assert sum(W(s)) & 0xffffffff == 0, 'checksum of block %d' % s; return W(s)
assert len(d) == 901120 and d[:4] == b'DOS\0'
s = 0
for v in struct.unpack('>256I', d[:1024]): s += v; s = (s & 0xffffffff) + (s >> 32)
assert s == 0xffffffff, 'boot block checksum'
found = {}
def walk(block, path):
    for h in good(block)[6:78]:
        while h:
            x = good(h); name = path + B(h)[433:433+B(h)[432]].decode('latin1')
            if x[127] == 2: walk(h, name + '/')
            else:
                k, o = h, b''
                while k:
                    y = good(k)
                    for q in reversed(y[6:78]):
                        if q: n = good(q)[3]; o += B(q)[24:24+n]
                    k = y[126]
                found[name] = o
            h = x[124]
walk(880, '')
want = {'scaler': open(program, 'rb').read(),
        's/startup-sequence': open(os.path.join(files, 's/startup-sequence'), 'rb').read()}
assert found == want, 'files differ: %s' % sorted(found)
print('disk: %d files, %d bytes, all correct' % (len(found), sum(map(len, found.values()))))
