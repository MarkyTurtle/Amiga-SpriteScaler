"""tones.py: pictures in more shades than there are colours.

A master is RGB and, for each pixel, what kind of thing it is. It is made smaller as it is, and only then given the colours that there are: so each size is as well drawn as the largest. Between two colours
there is a third, a checkerboard of both, but only where they are not far apart, as others would look like a pattern.

On disk a master is a PNG with an alpha channel that says the kind: 0 nothing, 255 something of any colour, 200 + n something painted in colour n of the palette, and its shades."""
import numpy as np
from PIL import Image
WEIGHTS = np.array([1, 1.25, 0.8]); FREE = 255; PAINT = 200
HARSH, MOST = 0.13, 0.30                       # what a mixture costs by how far apart its colours are, and how far that may be

def save(path, rgb, kind): Image.fromarray(np.dstack([np.clip(np.round(rgb * 255), 0, 255), kind]).astype(np.uint8), 'RGBA').save(path, optimize=True)
def load(path): a = np.array(Image.open(path).convert('RGBA')); return a[..., :3] / 255.0, a[..., 3]

def smaller(rgb, kind, w, h):
    """Each new pixel is the average of what it covers. It is there if half of it is, or a little less for thin things; and it is of the kind that most of it is."""
    H, W = kind.shape
    if (w, h) == (W, H): return rgb, kind
    N = 4; ys, xs = ((np.arange(n * N) + 0.5) * m / (n * N) for n, m in ((h, H), (w, W))); cells = lambda a: a[ys.astype(int)][:, xs.astype(int)].reshape(h, N, w, N, -1).transpose(0, 2, 1, 3, 4).reshape(h, w, N * N, -1)
    k = cells(kind)[..., 0]; there = k > 0; c = (cells(rgb) * there[..., None]).sum(2) / np.maximum(there.sum(2), 1)[..., None]
    kinds = np.unique(kind[kind > 0]); count = np.stack([(k == q).sum(2) for q in kinds], -1); return c, np.where(there.sum(2) * 8 > 3 * N * N, kinds[count.argmax(-1)], 0)

def allowed(kind, rgb, pal):
    """Which colours each pixel may have: the greys, and the others only for what is painted in them or looks like it."""
    ok = np.zeros(kind.shape + (len(pal),), bool); ok[..., 1:5] = True; r, g, b = np.moveaxis(rgb, -1, 0); free = kind == FREE; green = free & (g > r * 1.10) & (g > b * 1.10); red = free & (r > g * 2.1) & (r > b * 1.6)
    near = lambda a, b: (pal[a] / max(pal[a].max(), 0.01) - pal[b] / max(pal[b].max(), 0.01)) @ (pal[a] / max(pal[a].max(), 0.01) - pal[b] / max(pal[b].max(), 0.01)) < 0.25
    for n in (5, 6): is_green = pal[n][1] > pal[n][0] * 1.05 and pal[n][1] > pal[n][2] * 1.05; ok[..., n] |= green & is_green
    ok[..., 7] |= red
    for n in (5, 6, 7):
        m = kind == PAINT + n; ok[m, n] = True
        for q in (5, 6, 7): ok[m, q] |= near(n, q)
    return ok

SMALL = 0.12                                     # a picture smaller than this part of the whole has no mixed colours: far away they would only flicker
STRANGE = 0.06                                  # what it costs to give a painted thing a shade of another colour
def same(a, b): d = a / max(a.max(), 0.01) - b / max(b.max(), 0.01); return d @ d < 0.12

def indexed(rgb, kind, pal, mixed=True, shared=False):
    """The number of a colour for each pixel. pal: 0 to 7, as RGB from 0 to 1. shared: other palettes are used as well, where 5 to 7 may be quite different colours, so they are not mixed with each other."""
    pal = np.asarray(pal, float); n = len(pal); ok = allowed(kind, rgb, pal); pairs = [(a, a) for a in range(1, n)]
    if mixed: pairs += [(a, b) for a in range(1, n) for b in range(a + 1, n) if ((pal[a] - pal[b]) ** 2 * WEIGHTS).sum() < MOST or a == 1 and b > 4]
    if shared: pairs = [(a, b) for a, b in pairs if a == b or a < 5]
    cost = np.full(kind.shape + (len(pairs),), 99.0)
    for q, (a, b) in enumerate(pairs):
        d = ((rgb - (pal[a] + pal[b]) / 2) ** 2 * WEIGHTS).sum(-1) + HARSH * ((pal[a] - pal[b]) ** 2 * WEIGHTS).sum(); cost[..., q] = np.where(ok[..., a] & ok[..., b], d, 99.0)
        if a == 1 and b > 4: cost[..., q] = np.where(kind == PAINT + b, cost[..., q], 99.0)            # the shade of something painted
        for c in (5, 6, 7): cost[..., q] += np.where((kind == PAINT + c) & bool({a, b} & {2, 3}) & ~same(pal[c], pal[2]), STRANGE, 0)
    best = cost.argmin(-1); y, x = np.indices(kind.shape); return np.where(kind == 0, 0, np.array(pairs)[best, (x + y) & 1]).astype(np.uint8)
