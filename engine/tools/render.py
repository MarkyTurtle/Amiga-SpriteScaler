"""render.py: draw small sprites from simple 3D shapes, so that every pose of a figure matches the others.

A figure is a list of (distance function, material). A distance function takes points (n, 3) and gives how far each is from the
shape. x is right, y is up, z is away from the camera; units are about a pixel. A material is a list of palette numbers, dark to
light, or a function of the points that gives one material number for each, from a dict of them. draw() returns palette numbers.
"""
import numpy as np

def length(v): return np.sqrt((v * v).sum(-1))

def capsule(a, b, r, r2=None):
    """A rounded rod from a to b, whose radius goes from r to r2."""
    a, b = np.array(a, float), np.array(b, float); r2 = r if r2 is None else r2; ab = b - a
    def f(p):
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return length(p - a - t[:, None] * ab) - (r + (r2 - r) * t)
    return f

def ball(c, r):
    """An ellipsoid; r is a radius or three."""
    c, r = np.array(c, float), np.ones(3) * r
    def f(p):
        q = (p - c) / r; k = length(q)
        return k * (k - 1) / np.maximum(length(q / r), 1e-6)
    return f

def box(c, half, r=1.0):
    c, half = np.array(c, float), np.array(half, float) - r
    def f(p):
        q = np.abs(p - c) - half
        return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
    return f

def wheel(c, radius, tyre, wide=1.0):
    """A tyre whose axle runs left to right."""
    c = np.array(c, float)
    def f(p):
        q = p - c
        return np.hypot(np.hypot(q[:, 1], q[:, 2]) - radius, q[:, 0] / wide) - tyre
    return f

def turned(shape, about, x=0, y=0, z=0):
    """A shape turned by degrees: z leans to the right, y turns to the right, x tips forwards; in that order about a point."""
    x, y, z = np.radians([x, y, -z]); about = np.array(about, float)
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    m = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    return lambda p: shape((p - about) @ m + about)

def draw(figure, w, h, centre, ground, scale=1.0, pitch=10, light=(-0.55, 0.75, -0.6), outline=1, fine=3):
    """w x h palette numbers, 0 where there is nothing. (centre, ground): the pixel where the point 0,0,0 goes."""
    W, H = w * fine, h * fine
    px, py = np.meshgrid((np.arange(W) + 0.5) / fine - centre, ground - (np.arange(H) + 0.5) / fine)
    a = np.radians(pitch); ahead = np.array([0, -np.sin(a), np.cos(a)]); up = np.array([0, np.cos(a), np.sin(a)])
    start = (px[..., None] * np.array([1.0, 0, 0]) + py[..., None] * up).reshape(-1, 3) / scale - 90 * ahead
    t = np.zeros(len(start)); live = np.ones(len(start), bool); near = lambda p: np.min([f(p) for f, _ in figure], 0)
    for _ in range(70):
        idx = np.flatnonzero(live)
        if not len(idx): break
        d = near(start[idx] + t[idx, None] * ahead); t[idx] += d * 0.9
        live[idx] = (d > 0.03) & (t[idx] < 200)
    hit = np.flatnonzero(t < 200); p = start[hit] + t[hit, None] * ahead
    which = np.argmin([f(p) for f, _ in figure], 0)
    e = 0.08; n = np.stack([near(p + e * np.eye(3)[k]) - near(p - e * np.eye(3)[k]) for k in range(3)], -1); n /= np.maximum(length(n), 1e-9)[:, None]
    l = np.array(light, float); l /= length(l)
    bright = np.clip(0.30 + 0.62 * (n @ l) + 0.16 * n[:, 1], 0, 0.999)
    shadow = near(p + 3.0 * n) / 3.0; bright *= 0.62 + 0.38 * np.clip(shadow, 0, 1)      # darker in corners
    colour = np.zeros(len(hit), int)
    for k, (_, material) in enumerate(figure):
        m = which == k
        if not m.any(): continue
        ramps = [material] if isinstance(material, (list, tuple)) else material(p[m])
        if isinstance(material, (list, tuple)): colour[m] = np.array(material)[(bright[m] * len(material)).astype(int)]
        else:
            pick, table = ramps
            colour[m] = [table[a][int(b * len(table[a]))] for a, b in zip(pick, bright[m])]
    big = np.zeros(W * H, int); big[hit] = colour; depth = np.full(W * H, 1e3); depth[hit] = t[hit]
    big = big.reshape(H, W); depth = depth.reshape(H, W)
    cells = big.reshape(h, fine, w, fine).transpose(0, 2, 1, 3).reshape(h, w, -1)
    count = np.stack([(cells == c).sum(-1) for c in range(16)], -1); solid = count[..., 0] * 2 < fine * fine; count[..., 0] = 0
    img = np.where(solid, count.argmax(-1), 0)
    dep = np.median(depth.reshape(h, fine, w, fine).transpose(0, 2, 1, 3).reshape(h, w, -1), -1)
    pad = np.pad(dep, 1, constant_values=1e3)
    ahead_of = np.max([dep - pad[1:-1, :-2], dep - pad[1:-1, 2:], dep - pad[:-2, 1:-1], dep - pad[2:, 1:-1]], 0)
    img[solid & (ahead_of > 7 / scale) & (ahead_of < 500)] = outline      # just behind the edge of something nearer
    s = np.pad(solid, 1); inside = s[1:-1, :-2] & s[1:-1, 2:] & s[:-2, 1:-1] & s[2:, 1:-1]
    img[solid & ~inside] = outline
    return img

def sheet(path, frames, palette):
    """Save frames side by side as a 16-colour PNG."""
    from PIL import Image
    im = Image.fromarray(np.hstack(frames).astype(np.uint8), 'P')
    im.putpalette([int(c, 16) * 17 for rgb in palette for c in rgb] + [0] * (768 - 48)); im.save(path)
