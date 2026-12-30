#!/usr/bin/env python3
"""make_music.py out.mod [out.wav]: the first version of the racer's tune, as a ProTracker module. Original, notes and sounds. out.wav is for listening.

The game plays assets/music.mod, which is Mark's arrangement of it, made in a tracker with these sounds. This does not touch that.

Bass and drums share the first channel, a piano has the second: chords in short stabs, and the melody between them. The other two channels are empty, as they are the game's.
Any tracker can open the module, and any module can take its place: see BUILDING.md. This one is made to be small: 9K of samples."""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CLOCK = 3546895
PERIODS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453, 428, 404, 381, 360, 339, 320, 302, 285, 269, 254, 240, 226, 214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]
NOTE = {n: k for k, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}
SPEED = 5                                       # ticks for each row: four rows to a beat, 150 beats a minute
def period(name): return PERIODS[NOTE[name[:-1]] + 12 * (int(name[-1]) - 1)]

# --- the sounds
def finish(v, loud=1.0, tail=0.25):
    n = len(v) & ~1; v = v[:n] / np.abs(v).max() * loud; k = int(n * tail); v[-k:] *= np.linspace(1, 0, k) ** 1.5; return np.clip(np.round(v * 127), -127, 127).astype(np.int8)
def time(seconds, per): rate = CLOCK / per; return np.arange(int(seconds * rate)) / rate
def lowpass(v, k):
    out = np.zeros_like(v); y = 0.0
    for i, x in enumerate(v): y += (x - y) * (k[i] if np.ndim(k) else k); out[i] = y
    return out
def bass():
    """C2 at C-2: two saws, slightly apart, behind a filter that shuts quickly, and a snap at the start."""
    t = time(0.21, 428); f = 65.4; saw = lambda f: 2 * (t * f % 1) - 1; v = saw(f) + 0.8 * saw(f * 1.006) + 0.7 * np.sign(np.sin(2 * np.pi * f * t)); v = lowpass(lowpass(v, 0.08 + 0.75 * np.exp(-t * 26)), 0.10 + 0.7 * np.exp(-t * 26))
    return finish(np.tanh(1.5 * v * np.exp(-t * 6)) + 0.25 * np.random.default_rng(1).normal(size=len(t)) * np.exp(-t * 400))
def kick(): t = time(0.12, 428); return finish(np.tanh(2.2 * np.sin(2 * np.pi * (52 * t + 150 / 34 * (1 - np.exp(-t * 34)))) * np.exp(-t * 14)) + 0.3 * np.random.default_rng(2).normal(size=len(t)) * np.exp(-t * 500))
def snare():
    t = time(0.13, 320); r = np.random.default_rng(3).normal(size=len(t)); r -= lowpass(r, 0.25); return finish(np.tanh(1.3 * r * np.exp(-t * 24) + 1.3 * np.sin(2 * np.pi * (185 * t + 1.2 * (1 - np.exp(-t * 60)))) * np.exp(-t * 32)))
def piano(steps, base, seconds, dies):
    """Strings struck together: partials that are a little sharp and die the sooner the higher they are, and the knock of the hammer."""
    t = time(seconds, 428); v = np.zeros(len(t)); rate = CLOCK / 428
    for n, step in enumerate(steps):
        f = base * 2 ** (step / 12)
        for k in range(1, 12):
            g = f * k * np.sqrt(1 + 0.0005 * k * k)
            if g < rate * 0.46: v += (1.0, 0.75, 0.55, 0.42, 0.25, 0.2, 0.1, 0.12, 0.08, 0.06, 0.05)[k - 1] * np.sin(2 * np.pi * g * t + k * k * 0.7 + n) * np.exp(-t * (dies + 1.6 * k))
    return finish(np.tanh(1.1 * v / len(steps) ** 0.5) * np.minimum(1, t * 900) + 0.10 * np.random.default_rng(4).normal(size=len(t)) * np.exp(-t * 300), tail=0.35)
SAMPLES = [('bass', bass(), 62), ('kick', kick(), 64), ('snare', snare(), 58), ('piano: minor', piano((0, 3, 7, 12), 261.6, 0.20, 7), 46), ('piano: major', piano((0, 4, 7, 12), 261.6, 0.20, 7), 46), ('piano', piano((0,), 523.3, 0.22, 6), 60)]
BASS, KICK, SNARE, MINOR, MAJOR, PIANO = range(1, 7)

# --- the notes. A bar is 16 rows. For the first channel: k and s are the drums, o the bass, O the same an octave higher, 5 its fifth
GROOVE = 'k.oOs.o.koo.s.O5'; ROLL = 'k.oOs.o.k.ossoss'; HALF = 'k...o.o.s...o.O.'; STOP = 'k..k..k.....ssss'
ROOT = {'Em': 'E1', 'C': 'C1', 'D': 'D1', 'G': 'G1', 'Am': 'A1', 'A': 'A1', 'B': 'B1', 'Bm': 'B1', 'F#m': 'F#1'}
def low(chord, groove):
    root = NOTE[ROOT[chord][:-1]]; root += 12 * (root < 4); cells = []
    for c in groove: cells.append({'.': None, 'k': (KICK, 428), 's': (SNARE, 320)}.get(c, 0) if c in '.ks' else (BASS, PERIODS[root + {'o': 0, 'O': 12, '5': 7}[c]]))
    return cells
def stab(chord, rhythm):
    """The chord in every row with an x; X: louder, the root an octave up."""
    kind = MINOR if chord.endswith('m') else MAJOR; k = NOTE[chord.rstrip('m')]; k += 12 if k < 8 else 0; return [None if c == '.' else (kind, PERIODS[k + (12 if c == 'X' and k < 24 else 0)]) for c in rhythm]
def tune(text): return [None if w == '.' else (PIANO, period(w)) for w in text.split()]
def over(a, b): return [y or x for x, y in zip(a, b)]            # the melody goes before the chord
S1, S2, S3 = 'x..x..x...x.x...', 'x..x..x.........', 'x.....x...x.....'
# each pattern: four bars of (chord, groove, what the piano has)
R1 = tune('. . . . . . . . . . E2 . G2 . A2 .'); R2 = tune('B2 . . A2 . . G2 . E2 . . . D2 . E2 .')
A1 = tune('E2 . . G2 . . B2 . . A2 . G2 A2 . . .'); A2 = tune('B2 . . . . . D3 . B2 . A2 . G2 . . .'); A3 = tune('G2 . . E2 . . C3 . . B2 . A2 G2 . . .'); A4 = tune('A2 . . . F#2 . . . A2 . B2 . C3 . C#3 .')
A5 = tune('D3 . . B2 . . G2 . . B2 . D3 E3 . . .'); A6 = tune('C#3 . . . A2 . . . E2 . A2 . C#3 . . .'); A7 = tune('B2 . F#2 . D#2 . F#2 . B2 . . . D#3 . . .'); A8 = tune('B2 . . . . . . . . . . . . . . .')
B1 = tune('E3 . . . D3 . C3 . . . G2 . C3 . . .'); B2 = tune('F#2 . A2 . D3 . . . C3 . . . A2 . . .'); B3 = tune('B2 . . . G2 . . . E2 . F#2 . G2 . A2 .'); B4 = tune('B2 . . . . . . . D3 . B2 . G2 . . .')
B5 = tune('C3 . . . B2 . G2 . . . E2 . G2 . . .'); B6 = tune('A2 . B2 . C3 . D3 . . . C3 . A2 . . .'); B7 = tune('D#2 F#2 B2 . F#2 B2 D#3 . B2 D#3 F#3 . . . . .')
PATTERNS = [
    [('Em', HALF, stab('Em', S2)), ('Em', GROOVE, stab('Em', S2)), ('C', GROOVE, stab('C', S2)), ('D', ROLL, over(stab('D', S2), R1))],
    [('Em', GROOVE, over(stab('Em', S1), R1)), ('Em', GROOVE, R2), ('C', GROOVE, stab('C', S1)), ('D', GROOVE, over(stab('D', S2), tune('. . . . . . . . . D2 . F#2 . A2 . .')))],
    [('Em', GROOVE, A1), ('Em', GROOVE, over(stab('Em', S3), A2)), ('C', GROOVE, A3), ('D', GROOVE, over(stab('D', '..x.....x.......'), A4))],
    [('G', GROOVE, A5), ('A', GROOVE, over(stab('A', '..x...x.....x...'), A6)), ('B', GROOVE, A7), ('B', ROLL, stab('B', 'x..x..x.x.x.....'))],
    [('C', GROOVE, over(stab('C', '..x.....x......x'), B1)), ('D', GROOVE, over(stab('D', '.......x.....x..'), B2)), ('Em', GROOVE, over(stab('Em', '..x...x.........'), B3)), ('Em', GROOVE, over(stab('Em', '..x.x.....x...x.'), B4))],
    [('C', GROOVE, over(stab('C', '..x.....x......x'), B5)), ('D', GROOVE, over(stab('D', '.......x........'), B6)), ('B', GROOVE, B7), ('B', STOP, stab('B', 'x..x..x.........'))],
    [('Am', HALF, stab('Am', S1)), ('Em', HALF, over(stab('Em', S2), R1)), ('Am', GROOVE, stab('Am', S1)), ('B', ROLL, stab('B', 'x..x..x.x.x.x...'))],
]
ORDER = [0, 1, 2, 3, 2, 3, 4, 5, 1, 2, 3, 4, 5, 6]

def cells():
    out = []
    for bars in PATTERNS:
        rows = []
        for chord, groove, piano_ in bars: assert len(groove) == len(piano_) == 16; rows += list(zip(low(chord, groove), piano_))
        out.append(rows)
    return out
def module(patterns):
    cell = lambda n, effect=0, param=0: bytes(((n[0] & 0xf0 | n[1] >> 8) if n else 0, (n[1] & 255) if n else 0, ((n[0] & 15) << 4 if n else 0) | effect, param))
    head = b'into the red'.ljust(20, b'\0')
    for k in range(31):
        if k < len(SAMPLES): name, data, volume = SAMPLES[k]; head += struct.pack('>22sHBBHH', name.encode(), len(data) // 2, 0, volume, 0, 1)
        else: head += struct.pack('>22sHBBHH', b'', 0, 0, 0, 0, 1)
    body = b''
    for p, rows in enumerate(patterns):
        for r, (a, b) in enumerate(rows): body += cell(a, *((15, SPEED) if r == 0 else ())) + cell(b) + bytes(8)
    return head + bytes((len(ORDER), 127)) + bytes(ORDER).ljust(128, b'\0') + b'M.K.' + body + b''.join(s[1].tobytes() for s in SAMPLES)
def listen(patterns, path, rate=44100):
    """What an Amiga makes of it, one channel a little to each side."""
    row = SPEED * rate // 50; rows = [r for p in ORDER for r in patterns[p]]; out = np.zeros((len(rows) * row + rate, 2))
    for c in (0, 1):
        voice = np.zeros(len(out)); starts = [(k * row, r[c]) for k, r in enumerate(rows) if r[c]] + [(len(out), None)]
        for (at, n), (end, _) in zip(starts, starts[1:]): _, data, volume = SAMPLES[n[0] - 1]; i = (np.arange(end - at) * (CLOCK / n[1] / rate)).astype(int); voice[at:end] = np.where(i < len(data), data[np.minimum(i, len(data) - 1)].astype(float) * volume / 64 / 128, 0)
        voice = lowpass(voice, 0.45); out[:, 0] += voice * (0.62, 0.38)[c]; out[:, 1] += voice * (0.38, 0.62)[c]
    import wave
    with wave.open(path, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(out, -1, 1) * 32000).astype('<i2').tobytes())

if __name__ == '__main__':
    patterns = cells(); data = module(patterns); open(sys.argv[1], 'wb').write(data); print('module: %d bytes, %d of them samples: %s. %d seconds' % (len(data), sum(len(s[1]) for s in SAMPLES), ', '.join('%s %d' % (s[0], len(s[1])) for s in SAMPLES), len(ORDER) * 64 * SPEED / 50))
    if sys.argv[2:]: listen(patterns, sys.argv[2])
