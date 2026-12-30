"""render.py: draw small, smoothly shaded sprites from simple 3D shapes, so that every pose of a figure matches the others.

A figure is a list of Part. A shape is a function that takes points (n, 3) and gives how far each is from its surface. x is right,
y is up, z is away from the camera; units are about a pixel. Shapes joined with blend() flow into one another, as limbs do.
render() gives a picture in full colour; quantise() brings all the frames of a figure to one palette of 15 colours.
"""
import numpy as np

def length(v): return np.sqrt((v * v).sum(-1))
def colour(c): return np.array([int(d, 16) for d in c], float) / 15 if len(c) == 3 else np.array([int(c[i:i+2], 16) for i in (0, 2, 4)], float) / 255

# --- shapes
def rod(a, b, r, r2=None):
    """A rounded rod from a to b, whose radius goes from r to r2."""
    a, b = np.array(a, float), np.array(b, float); r2 = r if r2 is None else r2; ab = b - a; k = max(ab @ ab, 1e-9)
    def f(p):
        t = np.clip(((p - a) @ ab) / k, 0, 1)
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

def blend(k, *shapes):
    """Several shapes as one, flowing together over a distance k."""
    def f(p):
        d = shapes[0](p)
        for s in shapes[1:]:
            e = s(p); h = np.clip(0.5 + 0.5 * (e - d) / k, 0, 1); d = e + (d - e) * h - k * h * (1 - h)
        return d
    return f

def creased(shape, deep=0.3, fine=0.55, seed=0.0):
    """Cloth or leather: shallow folds across the surface."""
    def f(p):
        a = np.sin(p[:, 1] * fine * 1.7 + 1.9 * np.sin(p[:, 0] * fine + seed) + p[:, 2] * fine * 0.6 + seed)
        b = np.sin(p[:, 0] * fine * 1.3 - p[:, 1] * fine * 0.8 + 2.3 * np.sin(p[:, 2] * fine * 0.9 + seed * 2))
        return shape(p) + deep * (0.6 * a + 0.4 * b)
    return f

# --- turning
def turn(x=0, y=0, z=0, about=(0, 0, 0)):
    """Points to where they were before being turned by degrees: x tips forwards, then y to the right, then z leans right."""
    about = np.array(about, float); x, y, z = np.radians([x, y, -z])
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    m = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    back = lambda p: (p - about) @ m + about
    back.forward = lambda p: (np.array(p, float) - about) @ m.T + about
    return back

class Part:
    """paint is a colour, or a function from points on the part, before it was turned, to n colours. shine: 0 matt to 1 chrome.
    glow: how much of its colour does not depend on the light. tag: a palette number it must have, or a function that gives n of
    them, 0 for none: for things that change by palette."""
    def __init__(self, shape, paint, shine=0.1, tight=12, glow=0.0, turns=(), tag=0):
        self.shape, self.shine, self.tight, self.glow, self.turns, self.tag = shape, shine, tight, glow, tuple(turns), tag
        self.paint = paint if callable(paint) else (lambda p, c=colour(paint): np.tile(c, (len(p), 1)))
    def local(self, p):
        for t in self.turns: p = t(p)
        return p
    def distance(self, p): return self.shape(self.local(p))
    def turned(self, *turns): return Part(self.shape, self.paint, self.shine, self.tight, self.glow, tuple(turns) + self.turns, self.tag)

# --- the picture
def render(figure, w, h, centre, ground, scale=1.0, pitch=10, light=(-0.50, 0.78, -0.62), fill=(0.7, 0.25, -0.5), fine=4, close=None, lights=False, rise=0):
    """RGB (h, w, 3), which pixels are solid, and their tags. (centre, ground): the pixel where the point 0,0,0 goes. close: in perspective, from so far away; the less, the wider the angle; rise: and from so much higher, without looking down.
    lights: also how much light there is on each pixel, whatever is painted there; about 1 for a wall in the sun."""
    W, H = w * fine, h * fine
    px, py = np.meshgrid((np.arange(W) + 0.5) / fine - centre, ground - (np.arange(H) + 0.5) / fine)
    a = np.radians(pitch); ahead = np.array([0, -np.sin(a), np.cos(a)]); up = np.array([0, np.cos(a), np.sin(a)])
    start = (px[..., None] * np.array([1.0, 0, 0]) + py[..., None] * up).reshape(-1, 3) / scale - 90 * ahead
    if close: eye_at = -close * ahead + np.array([0, rise, 0]); way = start + 90 * ahead - eye_at; way /= length(way)[:, None]; start = eye_at + way * max(0, close - 110)
    else: way = np.tile(ahead, (len(start), 1))
    near = lambda p: np.min([f.distance(p) for f in figure], 0)
    t = np.zeros(len(start)); live = np.arange(len(start))
    for _ in range(80):
        if not len(live): break
        d = near(start[live] + t[live, None] * way[live]); t[live] += d * 0.85
        live = live[(d > 0.03) & (t[live] < 190)]
    hit = np.flatnonzero(t < 190); p = start[hit] + t[hit, None] * way[hit]
    which = np.argmin([f.distance(p) for f in figure], 0)
    e = 0.12; n = np.stack([near(p + e * np.eye(3)[k]) - near(p - e * np.eye(3)[k]) for k in range(3)], -1); n /= np.maximum(length(n), 1e-9)[:, None]
    unit = lambda v: np.array(v, float) / np.linalg.norm(v)
    l, l2, eye = unit(light), unit(fill), -ahead
    shade = np.ones(len(p)); s = np.full(len(p), 0.8)                       # a soft shadow towards the light
    for _ in range(14): d = near(p + 0.5 * n + s[:, None] * l); shade = np.minimum(shade, np.clip(5 * d / s, 0, 1)); s += np.clip(d, 0.5, 3)
    corner = np.clip(near(p + 2.2 * n) / 2.2, 0, 1) * 0.6 + np.clip(near(p + 5 * n) / 5, 0, 1) * 0.4
    lit = np.clip(n @ l, 0, 1) * (0.25 + 0.75 * shade); sky = 0.5 + 0.5 * n[:, 1]
    amount = (0.15 + 0.20 * sky) * (0.35 + 0.65 * corner) + 0.88 * lit + 0.13 * np.clip(n @ l2, 0, 1) * corner
    amount *= 0.62 + 0.38 * np.clip(n @ eye, 0, 1) ** 0.6                    # edges turn dark, in place of an outline
    half, half2 = unit(l + eye), unit(l2 + eye); bright = amount.copy(); rgb = np.zeros((len(p), 3)); tags = np.zeros(len(p), int)
    for k, part in enumerate(figure):
        m = which == k
        if not m.any(): continue
        base = part.paint(part.local(p[m])); tags[m] = part.tag(part.local(p[m])) if callable(part.tag) else part.tag
        gleam = part.shine * (np.clip(n[m] @ half, 0, 1) ** part.tight * (0.2 + 0.8 * shade[m]) + 0.35 * np.clip(n[m] @ half2, 0, 1) ** part.tight)
        bright[m] = bright[m] * (1 - part.glow) + part.glow + gleam * 0.6; rgb[m] = base * (amount[m, None] * (1 - part.glow) + part.glow) + gleam[:, None]
    full = np.zeros((W * H, 3)); full[hit] = np.clip(rgb, 0, 1) ; mask = np.zeros(W * H); mask[hit] = 1
    cells = lambda v: v.reshape(h, fine, w, fine, -1).sum((1, 3))
    cover = cells(mask)[..., 0]; picture = cells(full) / np.maximum(cover, 1)[..., None]
    solid = cover * 2 >= fine * fine
    s = np.pad(solid, 1); below = ~(s[2:, 1:-1] & s[1:-1, 2:]); picture[solid & below] *= 0.62      # and darker still away from the light
    big = np.zeros(W * H, int); big[hit] = tags; big = big.reshape(h, fine, w, fine).transpose(0, 2, 1, 3).reshape(h, w, -1)
    count = np.stack([(big == c).sum(-1) for c in range(16)], -1); tag = np.where(solid, count.argmax(-1), 0)
    if not lights: return picture, solid, tag
    lit_ = np.zeros(W * H); lit_[hit] = bright; light = cells(lit_)[..., 0] / np.maximum(cover, 1); light[solid & below] *= 0.62; return picture, solid, tag, light

def quantise(frames, colours=15, fixed=()):
    """[(rgb, solid, tag)] to [palette numbers], and the palette. fixed: colours at the end of the palette, only for tagged pixels.
    Colours have 4 bits for each of red, green and blue."""
    rng = np.random.default_rng(1); pix = np.vstack([rgb[solid & (tag == 0)] for rgb, solid, tag in frames]); weigh = np.array([1.0, 1.25, 0.8])
    x = pix * weigh; free = colours - len(fixed); fix = np.array([colour(c) for c in fixed]).reshape(-1, 3)
    c = x[[rng.integers(len(x))]]
    while len(c) < free:                                                    # spread the first guesses out
        d = ((x[:, None] - c[None]) ** 2).sum(-1).min(1); c = np.vstack([c, x[rng.choice(len(x), p=d / d.sum())]])
    for step in range(40):
        near = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([x[near == k].mean(0) if (near == k).any() else x[rng.integers(len(x))] for k in range(free)])
    pal = np.vstack([np.round(c / weigh * 15) / 15, fix]); order = np.r_[np.argsort(pal[:free].sum(1)), np.arange(free, colours)]; pal = pal[order]
    out = []
    for rgb, solid, tag in frames:
        img = np.zeros(solid.shape, int); img[solid] = 1 + (((rgb[solid] * weigh)[:, None] - (pal[:free] * weigh)[None]) ** 2).sum(-1).argmin(1)
        out.append(np.where(tag > 0, tag, img))
    return out, ['000'] + [''.join('%x' % round(v * 15) for v in q) for q in pal]

def sheet(path, frames, palette):
    """Save frames side by side as a 16-colour PNG."""
    from PIL import Image
    im = Image.fromarray(np.hstack(frames).astype(np.uint8), 'P')
    im.putpalette([int(c, 16) * 17 for rgb in palette for c in rgb] + [0] * (768 - 48)); im.save(path)
