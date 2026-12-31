#!/usr/bin/env python3
"""make_sounds.py: writes sounds.i, the waves and tables of the racer's own sounds, all made here. Run by hand; sound.s says how they are used."""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CLOCK = 3546895; rng = np.random.default_rng(46)
level = lambda x, top: np.round(np.asarray(x) / np.abs(x).max() * top).astype(int)

def brass(n=16): t = (np.arange(n) + 0.5) / n * 2 * np.pi; return level(sum(a * np.sin((k + 1) * t) for k, a in enumerate((1, .75, .6, .5, .35, .25))), 120)
def engine(n=128):
    """Two turns of the crank: four cylinders fire, not quite evenly nor equally hard, which gives the growl under the scream."""
    t = np.arange(n); out = np.zeros(n)
    for at, hard in ((0, 1.0), (30, 0.72), (64, 0.9), (97, 0.62)):
        d = (t - at) % n; out += hard * np.exp(-d / 13) * np.sin(2 * np.pi * d / 21) + 0.35 * hard * np.exp(-d / 6) * np.sin(2 * np.pi * d / 8.5)
    return level(out - out.mean(), 124)
def screech(n=256):
    """Rubber: a handful of tones close together, that beat against each other."""
    t = np.arange(n) * 2 * np.pi / n; return level(np.tanh(1.3 * sum(a * np.sin(k * t + p) for k, a, p in ((21, 1, 0), (23, .9, 1), (26, .8, 2.2), (29, .5, 4), (44, .5, .3), (49, .35, 2)))), 118)

GEARS, SPEEDS = (0, 9, 16, 23, 30, 37, 45), 46                     # the least speed of each of six gears
def turns(v):
    """Turns a second of the wave above."""
    g = max(k for k in range(6) if v >= GEARS[k]); t = (v - GEARS[g]) / (GEARS[g + 1] - GEARS[g]); low = (0.16, 0.56, 0.62, 0.66, 0.70, 0.74)[g]
    return 172 * (low + (1.0 - low) * t)
line = lambda kind, v, n: '\n'.join('\tdc.%s\t%s' % (kind, ','.join(map(str, v[i:i + n]))) for i in range(0, len(v), n))
KEYS = 'C C# D D# E F F# G G# A A# B'.split()
def period(name): return round(CLOCK / (16 * 130.8128 * 2 ** ((KEYS.index(name[:-1]) + 12 * (int(name[-1]) - 3)) / 12)))

def main():
    engines = [round(CLOCK / (128 * turns(min(v, 44.9)))) for v in range(SPEEDS)]
    def script(name, rank, *steps): return 'fx_%s:\tdc.w\t%d\n%s\n\tdc.w\t-1' % (name, rank, '\n'.join('\tdc.w\t%s' % ','.join(map(str, s)) for s in steps))
    BRASS, ENGINE, SCREECH, NOISE = 0, 8, 16, 24                    # places in the table of waves
    fx = [  # wave, period, volume, how fast it fades in 1/256, fiftieths, what is added to the period in each
        script('bump', 3, (NOISE, 300, 44, 900, 10, 12)),
        script('splash', 4, (NOISE, 170, 52, 620, 14, 16), (NOISE, 420, 26, 480, 12, 12)),
        script('slide', 4, (SCREECH, 290, 40, 260, 30, 3)),
        script('crash_low', 5, (NOISE, 420, 60, 700, 8, 30), (NOISE, 700, 30, 500, 14, 10)),
        script('crash_mid', 5, (NOISE, 300, 64, 500, 9, 30), (SCREECH, 340, 46, 260, 42, 6)),
        script('crash_high', 5, (NOISE, 260, 64, 200, 12, 30), (NOISE, 620, 40, 330, 26, 4), (NOISE, 420, 60, 600, 16, 25), (NOISE, 700, 34, 400, 22, 8)),
        script('checkpoint', 4, *((BRASS, period(n), 44, 300, 5, 0) for n in ('G5', 'C6')), (BRASS, period('E5'), 44, 300, 5, 0), (BRASS, period('C6'), 48, 420, 28, 0)),
        script('late', 4, *((BRASS, period(n), 44, 250, 9, 0) for n in ('G4', 'E4', 'C4')), (BRASS, period('G3'), 48, 300, 40, 2)),
        script('go', 5, (BRASS, period('C6'), 60, 260, 45, 0)),
        script('thunder', 3, (NOISE, 380, 58, 900, 7, 40), (NOISE, 640, 52, 200, 34, 9), (NOISE, 860, 46, 170, 55, 3)),
        script('boom', 2, (NOISE, 700, 50, 420, 30, 14)),
    ]
    open(os.path.join(HERE, 'sounds.i'), 'w').write('; made by games/racer/make_sounds.py: do not edit\n; for each speed, the period of an engine\nengine_periods:\n' + line('w', engines, 12) +
        '\n; sounds that happen once: how important, and then for each part the wave, period, volume, how fast that fades in 1/256, how long, and what is added to the period\n' + '\n'.join(fx) + '\n')
    open(os.path.join(HERE, 'sounds_gfx.i'), 'w').write('; made by games/racer/make_sounds.py: do not edit. Waves, for chip memory\n' +
        '\n'.join('%s_wave:\n%s' % (n, line('b', w, 32)) for n, w in (('brass', brass()), ('engine', engine()), ('screech', screech()))) + '\n')
    print(engines)

if __name__ == '__main__': main()
