#!/usr/bin/env python3
"""make_music.py: writes assets/music.mod, an original tune for two channels, with samples made here. Run by hand. The build only needs
the module, which can be edited in any tracker, or be another one altogether."""
import os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); rng = np.random.default_rng(1989)
PERIODS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453, 428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226, 214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]
KEYS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
RATE = 8287                                     # samples a second at C-2

def level(x, top=122): x = np.asarray(x, float); x = np.round(x / np.abs(x).max() * top).astype(int); return x
def kick(n=900):
    t = np.arange(n) / RATE; f = 48 + 190 * np.exp(-t * 60); return level(np.tanh(2.4 * np.sin(2 * np.pi * np.cumsum(f) / RATE)) * np.exp(-t * 19) * np.minimum(1, (n - np.arange(n)) / 60))
def snare(n=1100):
    t = np.arange(n) / RATE; hiss = np.diff(rng.normal(size=n + 1)); return level((0.75 * hiss * np.exp(-t * 26) + 0.9 * np.sin(2 * np.pi * (185 + 90 * np.exp(-t * 90)) * t) * np.exp(-t * 34)) * np.minimum(1, (n - np.arange(n)) / 60))
def bass():
    """Four turns of a wave of 64, less and less bright; the last one goes on for ever."""
    out = []; x = np.arange(64) * 2 * np.pi / 64
    for bright in (1.0, 0.8, 0.62, 0.5): out.append(sum(np.sin(k * x) / k * bright ** (k - 1) for k in range(1, 14)) + 0.35 * np.sin(2 * x))
    return level(np.concatenate(out))
def lead():
    """A pulse whose width goes from narrow to wide and back, 16 turns of 32."""
    out = []
    for i in range(16):
        w = 0.28 + 0.17 * np.sin(2 * np.pi * i / 16); x = (np.arange(32) + 0.5) / 32; out.append(np.where(x < w, 1.0, -w / (1 - w)) + 0.25 * np.sin(2 * np.pi * x))
    return level(np.concatenate(out), 100)
SAMPLES = [('kick', kick(), 64, None), ('snare', snare(), 50, None), ('bass', bass(), 56, (192, 64)), ('lead', lead(), 40, (0, 512))]
KICK, SNARE, BASS, LEAD = 1, 2, 3, 4

def note(name): return PERIODS[KEYS.index(name[:-1]) + 12 * (int(name[-1]) - 1)]
def cell(sample=0, name=None, effect=0, param=0): p = note(name) if name else 0; return bytes((sample & 0xf0 | p >> 8, p & 255, (sample & 15) << 4 | effect, param))
EMPTY = cell()

def rhythm(roots, fill=False, drums=True):
    """Drums and bass on one channel: the bass fills the gaps. One root for each bar of 16 rows."""
    out = []
    for bar, root in enumerate(roots):
        octave = root[:-1] + str(int(root[-1]) + 1); rows = [EMPTY] * 16
        for at, n in ((0, root), (2, root), (3, octave), (6, root), (7, root), (8, root), (10, octave), (11, root), (14, root), (15, octave)): rows[at] = cell(BASS, n, 0xc, 52 if n == root else 40)
        if drums:
            rows[0] = cell(KICK, 'C2'); rows[1] = cell(BASS, root); rows[4] = cell(SNARE, 'C2'); rows[8] = cell(KICK, 'C2'); rows[9] = cell(BASS, root); rows[12] = cell(SNARE, 'C2'); rows[13] = EMPTY
            if fill and bar == len(roots) - 1: rows[10] = cell(SNARE, 'C2', 0xc, 30); rows[12:16] = [cell(SNARE, 'C2', 0xc, v) for v in (36, 26, 42, 50)]
        out += rows
    return out
def tune(*bars, volume=40):
    """Bars of 16 tokens: a note, - to hold, . for silence, ~ to hold with vibrato."""
    out = []
    for bar in bars:
        tokens = bar.split(); assert len(tokens) == 16, bar
        for t in tokens: out.append(EMPTY if t == '-' else cell(effect=0xc) if t == '.' else cell(effect=4, param=0x63) if t == '~' else cell(LEAD, t, 0xc, volume))
    return out
def chords(*bars, volume=30):
    """Broken chords, off the beat. (root, minor?)"""
    out = []
    for root, minor in bars:
        hit = cell(LEAD, root, 0, 0x37 if minor else 0x47); fade = cell(effect=0xa, param=6)
        for k in range(16): out.append(hit if k in (0, 3, 6, 10, 12, 14) else cell(effect=0, param=0x37 if minor else 0x47) if k in (1, 4, 7, 11) else fade)
    return out

E, C, D, B, A, G = 'E1', 'C1', 'D1', 'B1', 'A1', 'G1'
PATTERNS = [
    (rhythm([E, E, E, E], True), chords(('E2', 1), ('G2', 0), ('D2', 0), ('E2', 1))),
    (rhythm([E, C, D, B]), tune('E3 - - G3 - - B3 - A3 - G3 - F#3 - G3 -', 'E3 - - - ~ ~ D3 E3 - - C3 - - - D3 -', 'F#3 - - A3 - - F#3 - D3 - E3 - F#3 - A3 -', 'B3 - ~ ~ A3 - F#3 - B2 - - - D3 - ~ ~')),
    (rhythm([E, C, D, E], True), tune('E3 - - G3 - - B3 - A3 - G3 - F#3 - G3 -', 'G3 - - - E3 - C3 - E3 - G3 - - - A3 -', 'A3 - - F#3 - - D3 - F#3 - - - A3 - G3 -', 'E3 - - ~ ~ ~ ~ ~ . - B2 - E3 - F#3 -')),
    (rhythm([A, C, G, D]), chords(('A2', 1), ('C3', 0), ('G2', 0), ('D3', 0))),
    (rhythm([A, C, G, D], True), tune('A3 - - G3 - - E3 - A3 - - - B3 - A3 -', 'G3 - - E3 - - C3 - G3 - - - A3 - G3 -', 'D3 - - B2 - - G2 - D3 - - - E3 - D3 -', 'F#3 - - - A3 - - - B3 - ~ ~ A3 - F#3 -')),
    (rhythm([E, G, A, B], drums=False), tune('E2 - - - - ~ ~ ~ ~ ~ ~ ~ G2 - F#2 -', 'D2 - - - - ~ ~ ~ ~ ~ ~ ~ B2 - A2 -', 'C2 - - - E2 - - - A2 - - ~ ~ ~ ~ ~', 'B2 - - - - ~ ~ ~ F#2 - G2 - A2 - B2 -', volume=36)),
]
ORDER = [0, 1, 2, 3, 4, 1, 2, 5, 3, 4]; LOOP = 1

def main():
    head = b'twin channel racer'.ljust(20, b'\0'); body = b''
    for i in range(31):
        if i < len(SAMPLES):
            name, data, volume, loop = SAMPLES[i]; data = list(data) + [0] * (len(data) & 1); at, n = loop or (0, 2); body += struct.pack('>%db' % len(data), *data)
            head += struct.pack('>22sHBBHH', name.encode(), len(data) // 2, 0, volume, at // 2, n // 2)
        else: head += struct.pack('>22sHBBHH', b'', 0, 0, 0, 0, 1)
    head += bytes((len(ORDER), 127)) + bytes(ORDER).ljust(128, b'\0') + b'M.K.'; patterns = []
    for p, (a, b) in enumerate(PATTERNS): assert len(a) == len(b) == 64; patterns.append([list(r) for r in zip(a, b)])
    # the speed goes on the third channel of the first row, and the jump back at the end of the last: on the second, as nobody plays the third
    first = patterns[ORDER[0]][0]; assert first[0][2] & 15 == 0; first[0] = first[0][:2] + bytes((first[0][2] | 0xf, 5))
    last = [list(r) for r in patterns[ORDER[-1]]]; last[63][1] = last[63][1][:2] + bytes((last[63][1][2] & 0xf0 | 0xb, LOOP)); patterns.append(last); order = ORDER[:-1] + [len(patterns) - 1]
    head = head[:952] + bytes(order).ljust(128, b'\0') + b'M.K.'
    open(os.path.join(HERE, 'assets/music.mod'), 'wb').write(head + b''.join(a + b + EMPTY * 2 for p in patterns for a, b in p) + body)

if __name__ == '__main__': main()
