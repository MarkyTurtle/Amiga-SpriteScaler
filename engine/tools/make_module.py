#!/usr/bin/env python3
"""make_module.py builddir song.mod [first second]: a ProTracker module, for engine/src/music.s.

Only two of its four channels are played, the first two unless others are given (1 to 4); the game has the other two. In music.i:
  music_positions   for each position of the song, where its pattern is
  music_samples     for each sample: address, address of the loop, length and length of the loop in words, volume
  the patterns, one row after another. For each of the two channels a byte: bit 7: a note, bit 6: a sample, whose number is in bits 0 to 4, bit 5: an effect.
  Then what there is of them: two bytes of period, two of effect and parameter
and music.smp has the samples, for chip memory. What is never played is left out, and each sample is cut off after its loop.
Finetune is worked into the notes. Tempo must be 125, which is one tick for each fiftieth of a second.
"""
import os, struct, sys

TABLE = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453, 428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226, 214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]
KNOWN = {0: 'arpeggio', 1: 'slide up', 2: 'slide down', 3: 'slide to a note', 4: 'vibrato', 5: '3 and volume', 6: '4 and volume', 9: 'sample offset', 0xa: 'volume slide', 0xb: 'jump', 0xc: 'volume', 0xd: 'break', 0xf: 'speed',
         0xe1: 'fine slide up', 0xe2: 'fine slide down', 0xe9: 'repeat', 0xea: 'fine volume up', 0xeb: 'fine volume down', 0xec: 'cut'}

def read(path):
    d = open(path, 'rb').read(); assert d[1080:1084] in (b'M.K.', b'M!K!', b'FLT4', b'4CHN'), path + ': not a module with four channels and 31 samples'
    samples = []
    for i in range(31):
        name, length, fine, volume, loop, looped = struct.unpack_from('>22sHBBHH', d, 20 + 30 * i); samples.append([length * 2, (fine & 15) - (fine & 8) * 2, volume, loop * 2, looped * 2])
    songs = d[950]; order = list(d[952:952 + songs]); patterns = max(d[952:1080]) + 1; at = 1084 + patterns * 1024
    for s in samples: s.append(d[at:at + s[0]]); at += s[0]
    cell = lambda p, row, c: struct.unpack_from('>4B', d, 1084 + p * 1024 + row * 16 + c * 4)
    return order, [[[cell(p, row, c) for c in range(4)] for row in range(64)] for p in range(patterns)], samples

def main(build, path, *pick):
    a, b = (int(c) - 1 for c in pick) if pick else (0, 1); order, patterns, samples = read(path); said = set()
    def note(text):
        if text not in said: said.add(text); print('music: ' + text)
    silent = [c for c in range(4) if c not in (a, b)]
    if any(cell[0] & 15 or cell[1] for p in set(order) for row in patterns[p] for cell in (row[c] for c in silent)): note('channels %d and %d are left out' % tuple(c + 1 for c in silent))
    used = sorted({p for p in order}); numbers = {}; streams = {}
    for p in used:
        out = bytearray(); last = [0, 0]
        for row in patterns[p]:
            ends = False
            for k, c in enumerate((a, b)):
                x, y, z, param = row[c]; sample = x & 0xf0 | z >> 4; period = (x & 15) << 8 | y; effect = z & 15
                if effect == 0xe: effect = 0xe0 | param >> 4; param &= 15
                if effect == 0xf and param > 31:
                    if param != 125: note('tempo %d is not 125: played at 125' % param)
                    effect = param = 0
                if effect == 0xd and param: note('a break to a row other than 0 goes to row 0'); param = 0
                if effect == 0xf and param == 0: effect = 0
                if effect not in KNOWN: note('effect %x is left out' % effect); effect = param = 0
                ends |= effect in (0xb, 0xd)
                if sample: assert sample <= 31; numbers.setdefault(sample, len(numbers)); last[k] = sample
                if period and last[k]: period = round(period * 2 ** (-samples[last[k] - 1][1] / 96))
                flags = (0x80 if period else 0) | (0x40 | numbers[sample] if sample else 0) | (0x20 if effect or param else 0)
                out.append(flags)
                if period: out += struct.pack('>H', period)
                if effect or param: out += bytes((effect, param))
            if ends: break
        streams[p] = bytes(out)
    gfx = b'\0\0\0\0'; table = []                       # (a silent loop, for samples that have none)
    for s in sorted(numbers, key=numbers.get):
        length, fine, volume, loop, looped, data = samples[s - 1]; at = len(gfx); data = bytearray(data); assert data, 'sample %d is empty' % s
        if looped > 2: data = data[:loop + looped]; gfx += data; table.append((at, at + loop, len(data) // 2, looped // 2, volume))
        else: data[:2] = b'\0\0'; gfx += data; table.append((at, 0, len(data) // 2, 1, volume))
    lines = ['; made by engine/tools/make_module.py: do not edit', 'MUSIC_POSITIONS\tequ\t%d' % len(order), 'music_positions:'] + ['\tdc.l\tmusic_pattern_%d' % p for p in order]
    lines += ['music_samples:'] + ['\tdc.l\tmusic_gfx+%d,music_gfx+%d\n\tdc.w\t%d,%d,%d,0' % t for t in table]
    for p in used: lines += ['music_pattern_%d:' % p] + ['\tdc.b\t' + ','.join(map(str, streams[p][i:i + 24])) for i in range(0, len(streams[p]), 24)]
    lines += ['music_silent:\tdc.b\t%d\t\t\t; not 0: nothing is ever heard' % (not numbers)]
    open(os.path.join(build, 'music.i'), 'w').write('\n'.join(lines) + '\n\teven\n'); open(os.path.join(build, 'music.smp'), 'wb').write(gfx + bytes(len(gfx) & 1))
    print('music: %d positions, %d patterns in %d bytes, %d samples in %d' % (len(order), len(used), sum(map(len, streams.values())), len(table), len(gfx)))

if __name__ == '__main__': main(*sys.argv[1:])
