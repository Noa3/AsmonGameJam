"""The one foliage atlas: needles, leaves, fern, heather, grass, flowers and far trees.

Everything is modelled here as tiny geometry and rendered from above into 1024 x 1024 pixels:
  game/assets/textures/foliage/foliage_albedo.webp   colour and alpha
  game/assets/textures/foliage/foliage_normal.webp   rg normal (Y up), b = light that shines through
Run: blender/run.sh blender/env/atlas.py                 sprigs (keeps the far trees)
     blender/run.sh blender/env/atlas.py -- far          far trees, rendered from the finished pines
Order: atlas, foliage models, atlas far, then the *_far models are valid too.
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "textures", "foliage")
SIZE = 1024
# name: (x, y, w, h) in pixels, y from the top
REGION = {
    "pine_a": (0, 0, 512, 256), "pine_b": (512, 0, 512, 256),
    "pine_c": (0, 256, 512, 256), "tuft": (512, 256, 256, 256), "dead": (768, 256, 256, 256),
    "far_a": (0, 512, 128, 256), "far_b": (128, 512, 128, 256), "far_c": (256, 512, 128, 256),
    "far_dead": (384, 512, 128, 256),
    "fern": (512, 512, 256, 128), "twig": (512, 640, 256, 128), "leaves_a": (768, 512, 256, 256),
    "leaves_b": (0, 768, 256, 256), "heather": (256, 768, 256, 256), "grass": (512, 768, 256, 256),
    "daisy": (768, 768, 128, 256), "bell": (896, 768, 128, 256),
}


def uv_rect(name, pad=2):
    """(u0, v0, u1, v1) with v up, as Blender and glTF before the flip."""
    x, y, w, h = REGION[name]
    return ((x + pad) / SIZE, 1 - (y + h - pad) / SIZE, (x + w - pad) / SIZE, 1 - (y + pad) / SIZE)


def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


class Sheet:
    """Collects flat shapes: position in pixels of the atlas, colour, normal, light passing through."""

    def __init__(self):
        self.v, self.f, self.c, self.n, self.t = [], [], [], [], []
        self.o = (0, 0)
        self.h = 0

    def region(self, name):
        x, y, w, h = REGION[name]
        self.o, self.w, self.h = (x, SIZE - y - h), w, h      # y up inside the region
        return w, h

    def poly(self, pts, z, col, nrm, trans=1.0):
        k = len(self.v)
        for i, p in enumerate(pts):
            self.v.append((p[0] + self.o[0], p[1] + self.o[1], z if np.isscalar(z) else z[i]))
            self.c.append(col if np.ndim(col) == 1 else col[i])
            n = np.array(nrm if np.ndim(nrm) == 1 else nrm[i], float)
            self.n.append(n / np.linalg.norm(n))
            self.t.append(trans)
        self.f.append(list(range(k, k + len(pts))))

    def stroke(self, pts, widths, z, col, trans=.0):
        """Ribbon with a round profile along a path."""
        pts = [np.array(p, float) for p in pts]
        L, M, R_ = [], [], []
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
            d /= max(np.linalg.norm(d), 1e-6)
            s = np.array((-d[1], d[0]))
            L.append(p + s * widths[i] / 2)
            R_.append(p - s * widths[i] / 2)
            M.append(s)
        for i in range(len(pts) - 1):
            zz = z if np.isscalar(z) else z[i]
            c0, c1 = (col, col) if np.ndim(col) == 1 else (col[i], col[i + 1])
            for A, s in ((L, 1), (R_, -1)):
                q = [A[i], A[i + 1], pts[i + 1], pts[i]]
                n0, n1 = (*(M[i] * s * 1.1), .7), (*(M[i + 1] * s * 1.1), .7)
                self.poly(q, zz, [c0, c1, c1, c0], [n0, n1, (0, 0, 1), (0, 0, 1)], trans)


def mixc(a, b, t):
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


NEEDLE = [lin("#1b281d"), lin("#273c29"), lin("#395337"), lin("#506a45")]
WOOD = lin("#4a3728")


def needles(s, rng, a, b, z, length, step=2.4, width=2.3, young=.0, dens=1.0, flat=.0):
    """Two or three rows of needles along the twig a-b (pixels)."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = np.linalg.norm(d)
    if L < 1:
        return
    d /= L
    side = np.array((-d[1], d[0]))
    n = int(L / step * dens)
    for i in range(n):
        t = (i + rng.random()) / n
        p = a + d * L * t
        for sg in (-1, 1):
            if rng.random() < .06:
                continue
            ang = math.radians(rng.uniform(34, 62) * (1 - .25 * t))
            q = d * math.cos(ang) + side * sg * math.sin(ang)
            ln = length * rng.uniform(.70, 1.12) * (1 - .25 * max(0, t - .8) / .2)
            tone = np.clip(rng.normal(.40 + .38 * t + young, .20), 0, 1) * 2.999
            k = int(tone)
            base = mixc(NEEDLE[k], NEEDLE[k + 1], tone - k)
            w = width * rng.uniform(.8, 1.2)
            sd = np.array((-q[1], q[0])) * w / 2
            e = p + q * ln
            zz = z + rng.uniform(-3, 3)
            nn = (side[0] * sg * .55 + sd[0] * .1, side[1] * sg * .55 + sd[1] * .1, 1)
            s.poly([p - sd, p + sd, e + sd * .5, e - sd * .5], [zz, zz, zz - 1.5, zz - 1.5],
                   [base * .62, base * .62, base * 1.15, base * 1.15], nn, .8)


def pine_branch(s, name, seed, sparse=0.0, young=0.0):
    """Spruce bough seen from above, grows from the left edge to the right: a main axis, side twigs of
    unequal length that point forward, smaller twigs on them, needles on everything."""
    w, h = s.region(name)
    rng = np.random.default_rng(seed)
    c = h / 2

    def twig(p, ang, ln, wd, z, lev, tone):
        """Slightly bent twig; returns nothing, draws itself and its children."""
        n = max(3, int(ln / 16))
        pts, a = [np.array(p, float)], ang
        turn = rng.normal() * .10 - ang * .16            # tips turn towards the tip of the bough
        for i in range(n):
            a += turn / n + rng.normal() * .035
            q = pts[-1] + np.array((math.cos(a), math.sin(a))) * ln / n
            if not (5 < q[0] < w - 5 and 6 < q[1] < h - 6):
                break
            pts.append(q)
        if len(pts) < 2:
            return
        m = len(pts) - 1
        s.stroke(pts, [wd * (1 - .7 * i / m) + .7 for i in range(m + 1)], z, WOOD * (1.05 - .15 * lev))
        for i in range(m):
            t = (i + .5) / m
            if lev == 0 and t < .34:
                continue                                 # old wood has lost its needles
            needles(s, rng, pts[i], pts[i + 1], z + 1.5, 9.2 - .8 * lev, step=1.9, width=1.75,
                    young=tone + .34 * t * (lev > 0), dens=1.0 if lev else .8)
        if lev > 1 or ln < 20:
            return
        gap = 25 if lev == 0 else 15
        k, u = 0, (.05 if lev == 0 else .22)
        while u < .97:
            x = u * m
            i = min(m - 1, int(x))
            o = pts[i] + (pts[i + 1] - pts[i]) * (x - i)
            base = math.atan2(*(pts[i + 1] - pts[i])[::-1])
            for sg in ((-1, 1) if rng.random() < .72 else (1 if k % 2 else -1,)):
                if rng.random() < sparse:
                    continue
                if lev == 0:
                    reach = (h / 2 - 6) * (min(1, .55 + u * 2.2) if u < .20 else 1.04 - ((u - .20) / .86) ** 1.25)
                    l2 = max(16, reach * 1.22 * rng.uniform(.58, 1.08))
                    spread = rng.uniform(.80, 1.02) - .30 * u
                else:
                    l2 = ln * .46 * (1.15 - u) * rng.uniform(.55, 1.15) + 6
                    spread = rng.uniform(.62, .90)
                twig(o + rng.normal(size=2), base + sg * spread, l2, wd * (.50 if lev == 0 else .55), z - 4 - 5 * lev + rng.uniform(-7, 5), lev + 1,
                     tone + .10 * u)
            u += gap / max(ln, 1) * rng.uniform(.65, 1.35)
            k += 1
    twig((2, c + rng.uniform(-.03, .03) * h), 0.0, w - 12, 7.0, 30, 0, young)


def tuft(s):
    """Top shoot: several upright twigs from the middle of the lower edge."""
    w, h = s.region("tuft")
    rng = np.random.default_rng(5)
    for i in range(13):
        a = math.radians(90 + (i - 6) * 11.5 + rng.uniform(-3, 3))
        ln = h * (.90 - .030 * abs(i - 6) * 1.5) * rng.uniform(.84, .99)
        p = np.array((w / 2, 4.0))
        m = p + np.array((math.cos(a), math.sin(a))) * ln * .5
        e = m + np.array((math.cos(a) * .8, math.sin(a) + .15)) * ln * .47
        e = np.clip(e, 8, w - 8)
        z = rng.uniform(-10, 10)
        s.stroke([p, m, e], [4, 3, 1.5], z, WOOD)
        needles(s, rng, p, m, z + 2, 10, step=1.9, width=1.8)
        needles(s, rng, m, e, z + 2, 10, step=1.9, width=1.8, young=.15)
        for k in range(5):
            u = .25 + .14 * k
            o = p + (e - p) * u
            for sg in (-1, 1):
                a2 = a + sg * math.radians(rng.uniform(32, 46))
                e2 = np.clip(o + np.array((math.cos(a2), math.sin(a2))) * ln * .24 * (1.2 - u), 8, w - 8)
                needles(s, rng, o, e2, z + rng.uniform(-4, 4), 9, step=1.9, width=1.8, young=.1)


def dead(s):
    """Bare grey twig, grows from the left edge."""
    w, h = s.region("dead")
    rng = np.random.default_rng(9)
    grey = [lin("#57504a"), lin("#857c72"), lin("#3a332e")]

    def grow(p, a, ln, wd, lev):
        n = 6
        pts = [np.array(p, float)]
        for i in range(n):
            a += rng.normal() * .13
            q = pts[-1] + np.array((math.cos(a), math.sin(a))) * ln / n
            if not (4 < q[0] < w - 4 and 4 < q[1] < h - 4) and len(pts) > 1:
                break
            pts.append(q)
        n = len(pts) - 1
        s.stroke(pts, [wd * (1 - .75 * i / n) + .9 for i in range(n + 1)], 10 - lev * 3, mixc(grey[0], grey[1], rng.random()))
        if lev < 3:
            for i in range(1, n + 1):
                for _ in range(2 if lev == 0 else 1):
                    if rng.random() < .85:
                        grow(pts[i], a + rng.choice((-1, 1)) * rng.uniform(.5, 1.05), ln * rng.uniform(.26, .46), wd * .5, lev + 1)
    grow((2, h / 2), 0.0, w * .93, 7.5, 0)


def leaf(s, p, a, L, W, z, col, rng, trans=1.0, fold=.5, tip=.0):
    """Ovate leaf with a midrib."""
    d = np.array((math.cos(a), math.sin(a)))
    sd = np.array((-d[1], d[0]))
    prof = [(0, .0), (.14, .55), (.36, 1.0), (.62, .86), (.84, .46), (1.0, .02 + tip)]
    for sg in (-1, 1):
        for (t0, w0), (t1, w1) in zip(prof, prof[1:]):
            a0, a1 = p + d * L * t0, p + d * L * t1
            q = [a0, a1, a1 + sd * sg * W / 2 * w1, a0 + sd * sg * W / 2 * w0]
            n_m = (*(-sd * sg * fold * .3), 1)
            n_e = (*(sd * sg * fold), 1)
            c = col * (1.0 if sg > 0 else .84)
            s.poly(q, z, [c * .86, c * .92, c * 1.08, c * 1.05], [n_m, n_m, n_e, n_e], trans)
    s.stroke([p, p + d * L * .96], [1.5, .7], z + .4, col * 1.5, .5)


def leaves(s, name, seed, cols, n_twigs, L, W, spread=80, dens=1.0):
    """Leafy twigs that fan out from the middle of the lower edge."""
    w, h = s.region(name)
    rng = np.random.default_rng(seed)
    cols = [lin(c) for c in cols]
    for i in range(n_twigs):
        a = math.radians(90 + (i - (n_twigs - 1) / 2) * 2 * spread / n_twigs + rng.uniform(-7, 7))
        ln = h * rng.uniform(.70, .93) * (1 - .18 * abs(a - math.pi / 2))
        p = np.array((w / 2 + rng.uniform(-8, 8), 3.0))
        pts = [p]
        for k in range(7):
            a += rng.normal() * .09
            pts.append(np.clip(pts[-1] + np.array((math.cos(a), math.sin(a))) * ln / 7, L * .5, w - L * .5) if k else pts[-1] + np.array((math.cos(a), math.sin(a))) * ln / 7)
        z = rng.uniform(-14, 10)
        s.stroke(pts, [4.5 - .5 * k for k in range(8)], z, lin("#4a3a2a"))
        m = int(ln / (L * .30) * dens)
        for k in range(m):
            u = .16 + .84 * (k + rng.random() * .6) / m
            j = min(6, int(u * 7))
            o = pts[j] + (pts[j + 1] - pts[j]) * (u * 7 - j)
            d = math.atan2(*(pts[j + 1] - pts[j])[::-1])
            al = d + (1 if k % 2 else -1) * math.radians(rng.uniform(30, 78)) * (1 if u < .95 else .2)
            sz = rng.uniform(.68, 1.1)
            e = o + np.array((math.cos(al), math.sin(al))) * L * sz
            if not (3 < e[0] < w - 3 and 3 < e[1] < h - 3):
                continue
            c = mixc(cols[0], cols[1], rng.random()) if rng.random() < .8 else cols[2]
            leaf(s, o, al, L * sz, W * sz, z + rng.uniform(-8, 12), c, rng)


def fern(s):
    w, h = s.region("fern")
    rng = np.random.default_rng(21)
    c0, c1 = lin("#3c5a24"), lin("#6f8c3c")
    c = h / 2
    s.stroke([(2, c), (w * .5, c + 2), (w - 5, c)], [4, 2.6, 1], 20, lin("#6a6a34"), .5)
    n = 20
    for i in range(n):
        t = .07 + .91 * i / (n - 1)
        reach = (h / 2 - 5) * (min(1, .30 + t * 3.0) if t < .25 else (1.03 - ((t - .25) / .78) ** 1.2))
        for sg in (-1, 1):
            a = math.radians(66 - 14 * t) * sg
            d = np.array((math.cos(a), math.sin(a)))
            p = np.array((2 + (w - 7) * t, c + 2 * math.sin(t * 3)))
            col = mixc(c0, c1, np.clip(.25 + .6 * t + rng.normal() * .12, 0, 1))
            m = max(3, int(reach / 3.9))
            s.stroke([p, p + d * reach], [2.4, .9], 10, col * .9, .8)
            for k in range(m):
                u = (k + .5) / m
                o = p + d * reach * u
                for s2 in (-1, 1):
                    a2 = a + s2 * math.radians(62)
                    l2 = 5.6 * (1.12 - u) + 1.2
                    leaf(s, o, a2, l2, 3.1 * (1.1 - u * .5), 8 + rng.uniform(-2, 2), col * rng.uniform(.85, 1.15), rng, 1, .3)


def heather(s):
    w, h = s.region("heather")
    rng = np.random.default_rng(31)
    g0, g1 = lin("#3d4526"), lin("#6c7038")
    f = [lin("#6d4560"), lin("#8f6580"), lin("#ab8a9c")]
    for i in range(44):
        a = math.radians(rng.uniform(42, 138))
        ln = h * rng.uniform(.58, .94) * (1 - .35 * abs(a - math.pi / 2))
        p = np.array((w / 2 + rng.uniform(-w * .30, w * .30) * .8, 2.0))
        e = p + np.array((math.cos(a) * .7, math.sin(a))) * ln
        e[0] = np.clip(e[0], 9, w - 9)
        z = rng.uniform(-20, 20)
        s.stroke([p, (p + e) / 2 + (rng.uniform(-5, 5), 0), e], [2.6, 2.0, 1.2], z, lin("#54402e"))
        n = int(ln / 2.6)
        bloom = rng.uniform(.45, .68)
        for k in range(n):
            u = (k + .5) / n
            o = p + (e - p) * u
            for sg in (-1, 1):
                q = a + sg * math.radians(rng.uniform(35, 75))
                d = np.array((math.cos(q), math.sin(q)))
                if u > bloom and rng.random() < .80:
                    r = rng.uniform(2.2, 3.7)
                    cc = o + d * rng.uniform(2, 5.5)
                    col = mixc(f[int(rng.integers(0, 2))], f[2], rng.random() * .6)
                    s.poly([cc + r * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 5.24, 6)], z + 2,
                           col * rng.uniform(.75, 1.15), (d[0] * .4, d[1] * .4, 1), .9)
                elif u > .12:
                    e2 = o + d * rng.uniform(4, 7.5)
                    sd = np.array((-d[1], d[0])) * 1.1
                    col = mixc(g0, g1, rng.random())
                    s.poly([o - sd, o + sd, e2 + sd * .5, e2 - sd * .5], z + 1, [col * .7, col * .7, col, col], (d[0] * .4, d[1] * .4, 1), .7)


def blade(s, rng, x, top, lean, wd, z, c0, c1, seg=7):
    pts, ws = [], []
    for k in range(seg + 1):
        t = k / seg
        pts.append((x + lean * t ** 1.9, 1 + top * (t - .10 * abs(lean) / 100 * t ** 3)))
        ws.append(wd * (1 - t ** 2.2) + .9)
    s.stroke(pts, ws, z, [mixc(c0 * .55, c1, min(1, t * 1.25)) for t in np.linspace(0, 1, seg + 1)], .9)
    return pts


def grass(s):
    w, h = s.region("grass")
    rng = np.random.default_rng(41)
    g = [lin("#35451f"), lin("#465a28"), lin("#5d7033"), lin("#938c5c")]
    for i in range(74):
        x = w / 2 + rng.normal() * w * .20
        x = np.clip(x, 10, w - 10)
        top = h * rng.uniform(.42, .93) * (1 - .35 * abs(x - w / 2) / w)
        lean = np.clip((x - w / 2) * .5 + rng.normal() * 34, 8 - x, w - 8 - x)
        k = rng.random()
        col = mixc(g[0], g[1], rng.random()) if k < .45 else (mixc(g[1], g[2], rng.random()) if k < .94 else g[3])
        blade(s, rng, x, top, lean, rng.uniform(3.6, 6.2), rng.uniform(-20, 20), col, col * 1.28)
    for i in range(7):                       # seed heads
        x = w / 2 + rng.normal() * w * .16
        p = blade(s, rng, x, h * rng.uniform(.84, .95), rng.uniform(-26, 26), 2.0, 22, g[2], g[3])
        a, c = np.array(p[-3]), np.array(p[-1])
        for k in range(16):
            o = a + (c - a) * k / 15
            e = o + np.array((rng.choice((-1, 1)) * rng.uniform(2, 4.5), rng.uniform(3, 6)))
            s.stroke([o, e], [2.0, 1.2], 24, g[3] * rng.uniform(.8, 1.2), .8)


def flowers(s, name, seed, draw):
    w, h = s.region(name)
    rng = np.random.default_rng(seed)
    g = [lin("#3f5226"), lin("#64783a")]
    for i in range(15):
        x = np.clip(w / 2 + rng.normal() * w * .18, 12, w - 12)
        blade(s, rng, x, h * rng.uniform(.25, .52), np.clip((x - w / 2) * .7 + rng.normal() * 14, 7 - x, w - 7 - x), rng.uniform(4, 7), rng.uniform(-20, 0), g[0], g[1])
    for i in range(6):
        x = w / 2 + (i - 2.5) * 5
        lean = np.clip((i - 2.5) * 17 + rng.normal() * 5, 16 - x, w - 16 - x)
        p = blade(s, rng, x, h * rng.uniform(.60, .91), lean, 2.4, 5 + i, g[0], g[1])
        draw(s, rng, p, 10 + i * 3)


def daisy(s, rng, p, z):
    c = np.array(p[-1]) - (0, 3)
    r = rng.uniform(10, 13)
    sq = rng.uniform(.55, .95)
    n = 15
    for k in range(n):
        a = math.tau * k / n + rng.uniform(-.08, .08)
        d, sd = np.array((math.cos(a), math.sin(a) * sq)), np.array((-math.sin(a), math.cos(a) * sq))
        col = lin("#e9e6da") * rng.uniform(.80, 1.0)
        s.poly([c + d * 3, c + d * r * .7 + sd * 2.5, c + d * r, c + d * r * .7 - sd * 2.5], z + k * .05, [col * .8, col, col, col], (d[0] * .5, d[1] * .5, 1), .8)
    y = lin("#d9a222")
    s.poly([c + 3.9 * np.array((math.cos(x), math.sin(x) * sq)) for x in np.linspace(0, 5.5, 8)], z + 2, y, (0, .2, 1), .2)


def bell(s, rng, p, z):
    col = [lin("#5a5a9e"), lin("#8a7ab8")]
    P = [np.array(q) for q in p]
    for k in range(9):
        t = 1 - k * .060
        i = min(len(P) - 2, int(t * (len(P) - 1)))
        o = P[i] + (P[i + 1] - P[i]) * (t * (len(P) - 1) - i)
        sg = 1 if k % 2 else -1
        a = math.radians(90 - sg * rng.uniform(45, 85))
        L = rng.uniform(8, 11) * (.6 + .05 * k)
        d, sd = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        o = o + d * 2
        c = mixc(col[0], col[1], rng.random())
        s.poly([o - sd * 1.5, o + sd * 1.5, o + d * L * .6 + sd * 3.4, o + d * L + sd * 5, o + d * L * .8, o + d * L - sd * 5, o + d * L * .6 - sd * 3.4],
               z + k * .1, [c * .7, c * .7, c, c * 1.3, c, c * 1.3, c], (d[0] * .4, d[1] * .4, 1), .9)


# ---------------------------------------------------------------- rendering
def setup(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.pixel_filter_type = "BOX"
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "32"
    sc.view_settings.view_transform = "Raw"
    sc.world = sc.world or bpy.data.worlds.new("w")
    return sc


def emit_material(name, attr, ao=False, image=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o = t.nodes.new("ShaderNodeOutputMaterial")
    e = t.nodes.new("ShaderNodeEmission")
    a = t.nodes.new("ShaderNodeAttribute")
    a.attribute_name = attr
    src = a.outputs["Color"]
    if ao:
        n = t.nodes.new("ShaderNodeAmbientOcclusion")
        n.inputs["Distance"].default_value = 16
        n.samples = 8
        r = t.nodes.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value = .34
        r.inputs["From Min"].default_value = .25
        t.links.new(n.outputs["AO"], r.inputs["Value"])
        mx = t.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1
        t.links.new(src, mx.inputs[6])
        t.links.new(r.outputs["Result"], mx.inputs[7])
        src = mx.outputs[2]
    t.links.new(src, e.inputs["Color"])
    t.links.new(e.outputs[0], o.inputs["Surface"])
    return m


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    px = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    os.remove(path)
    return px.reshape(h, w, 4)            # bottom row first


def bleed(rgb, alpha, rounds=24):
    """Spreads the colour of the cards into the empty pixels, so that mipmaps get no dark rims."""
    known = alpha > .5
    col = np.where(known[..., None], rgb, 0)
    for _ in range(rounds):
        acc, cnt = np.zeros_like(col), np.zeros(known.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(col, (dy, dx), (0, 1)) * k[..., None]
            cnt += k
        new = (~known) & (cnt > 0)
        col[new] = acc[new] / cnt[new][:, None]
        known |= new
    mean = rgb[alpha > .5].mean(0)
    col[~known] = mean
    return col


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def save(px, name, quality):
    """px: (h, w, 3 or 4), bottom row first, display values 0..1."""
    os.makedirs(OUT, exist_ok=True)
    h, w = px.shape[:2]
    if px.shape[2] == 3:
        px = np.concatenate([px, np.ones((h, w, 1))], 2)
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.astype("f").ravel())
    path = f"{OUT}/{name}.webp"
    im.filepath_raw = path
    im.file_format = "WEBP"
    im.save(filepath=path, quality=quality)
    print("ATLAS", path, os.path.getsize(path) // 1024, "KB")


def load(name):
    path = f"{OUT}/{name}.webp"
    if not os.path.exists(path):
        return None
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    px = np.empty(im.size[0] * im.size[1] * 4, "f")
    im.pixels.foreach_get(px)
    return px.reshape(im.size[1], im.size[0], 4)


FAR = ("far_a", "far_b", "far_c", "far_dead")


def box_of(name):
    x, y, w, h = REGION[name]
    return slice(SIZE - y - h, SIZE - y), slice(x, x + w)


def sprigs():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = Sheet()
    pine_branch(s, "pine_a", 1)
    pine_branch(s, "pine_b", 2, .08, .05)
    pine_branch(s, "pine_c", 3, .30)
    tuft(s)
    dead(s)
    leaves(s, "leaves_a", 11, ("#35491f", "#4f672b", "#748038"), 9, 34, 19, 78, 1.35)
    leaves(s, "leaves_b", 12, ("#2e4223", "#43592d", "#62703a"), 13, 21, 11, 82, 1.5)
    w, h = s.region("twig")
    rng = np.random.default_rng(4)
    s.stroke([(2, h / 2), (w * .5, h / 2 + 7), (w - 30, h / 2 - 3)], [5, 3.4, 1.4], 5, lin("#4a3a2a"))
    for k in range(34):
        u = .08 + .9 * k / 34
        o = np.array((2 + (w - 34) * u, h / 2 + 7 * math.sin(u * 3)))
        a = (1 if k % 2 else -1) * math.radians(rng.uniform(28, 70)) * (1.1 - u * .8)
        leaf(s, o, a, 31 * rng.uniform(.7, 1.05), 17, 10 + rng.uniform(-6, 8), mixc(lin("#3a5022"), lin("#657a35"), rng.random()), rng)
    fern(s)
    heather(s)
    grass(s)
    flowers(s, "daisy", 51, daisy)
    flowers(s, "bell", 52, bell)
    me = bpy.data.meshes.new("sheet")
    me.from_pydata(s.v, [], s.f)
    for nm, data in (("col", np.array(s.c)), ("nrm", np.concatenate([np.array(s.n)[:, :2] * .5 + .5, np.array(s.t)[:, None]], 1))):
        a = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.concatenate([data, np.ones((len(data), 1))], 1).astype("f").ravel())
    ob = bpy.data.objects.new("sheet", me)
    bpy.context.scene.collection.objects.link(ob)
    setup(SIZE, SIZE, 48)
    cam = bpy.data.cameras.new("c")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", SIZE, 1000
    co = bpy.data.objects.new("c", cam)
    bpy.context.scene.collection.objects.link(co)
    co.location = (SIZE / 2, SIZE / 2, 300)
    bpy.context.scene.camera = co
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "atlas.exr")
    me.materials.append(emit_material("c", "col", ao=True))
    col = render(tmp)
    me.materials.clear()
    me.materials.append(emit_material("n", "nrm"))
    nrm = render(tmp)
    a = col[..., 3]
    rgb = col[..., :3] / np.maximum(a, 1e-3)[..., None]
    nn = nrm[..., :3] / np.maximum(nrm[..., 3], 1e-3)[..., None]
    old = load("foliage_albedo"), load("foliage_normal")
    luma = (rgb @ (.25, .65, .10))[..., None]
    rgb = luma + (rgb - luma) * .74             # natural, not postcard green
    A = np.concatenate([to_srgb(bleed(rgb, a)), np.clip(a * 1.15, 0, 1)[..., None]], 2)
    N = bleed(nn, a)
    if old[0] is not None and old[0].shape[0] == SIZE:
        for f in FAR:
            A[box_of(f)], N[box_of(f)] = old[0][box_of(f)], old[1][box_of(f)][..., :3]
    save(A, "foliage_albedo", 88)
    save(N, "foliage_normal", 82)


def far_trees():
    """Renders the finished pines from the front and puts them into the far_* fields."""
    A, N = load("foliage_albedo"), load("foliage_normal")
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "atlas.exr")
    for name, src in zip(FAR, ("pine_a", "pine_b", "pine_c", "pine_dead")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f"{ROOT}/game/assets/models/env/{src}.glb")
        obs = [o for o in bpy.data.objects if o.type == "MESH"]
        lo = np.min([np.min([(o.matrix_world @ v.co)[:] for v in o.data.vertices], 0) for o in obs], 0)
        hi = np.max([np.max([(o.matrix_world @ v.co)[:] for v in o.data.vertices], 0) for o in obs], 0)
        x, y, w, h = REGION[name]
        setup(w, h, 64)
        H = max(hi[2], (max(-lo[0], hi[0])) * 2 * h / w) * 1.02
        cam = bpy.data.cameras.new("c")
        cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", H, 500
        cam.sensor_fit = "VERTICAL"
        co = bpy.data.objects.new("c", cam)
        bpy.context.scene.collection.objects.link(co)
        co.location, co.rotation_euler = (0, -100, H / 2), (math.pi / 2, 0, 0)
        bpy.context.scene.camera = co
        print("FAR", name, "covers", round(H * w / h, 3), "x", round(H, 3), "m")
        out = []
        for mode in ("col", "nrm"):
            for o in obs:
                for sl in o.material_slots:
                    sl.material = far_material(sl.material.name.split("_far")[0].split(".")[0], mode)
            out.append(render(tmp))
        c, n = out
        al = c[..., 3]
        rgb = bleed(c[..., :3] / np.maximum(al, 1e-3)[..., None], al)
        nn = bleed(n[..., :3] / np.maximum(n[..., 3], 1e-3)[..., None], al)
        b = box_of(name)
        A[b] = np.concatenate([to_srgb(rgb), np.clip(al * 1.35, 0, 1)[..., None]], 2)
        N[b] = np.concatenate([nn, np.ones_like(al)[..., None]], 2)
    save(A, "foliage_albedo", 88)
    save(N[..., :3], "foliage_normal", 82)


def far_material(kind, mode):
    """Colour or normal of a pine as the engine would show it, without light."""
    name = f"{kind}_far_{mode}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N_ = t.nodes.new
    out, mix, tr, em = N_("ShaderNodeOutputMaterial"), N_("ShaderNodeMixShader"), N_("ShaderNodeBsdfTransparent"), N_("ShaderNodeEmission")
    t.links.new(mix.outputs[0], out.inputs["Surface"])
    t.links.new(tr.outputs[0], mix.inputs[1])
    t.links.new(em.outputs[0], mix.inputs[2])
    mix.inputs[0].default_value = 1
    att = N_("ShaderNodeAttribute")
    att.attribute_name = "Color"
    sep = N_("ShaderNodeSeparateColor")
    t.links.new(att.outputs["Color"], sep.inputs[0])
    if kind == "foliage":
        tex = N_("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(f"{OUT}/foliage_albedo.webp", check_existing=True)
        tex.image.alpha_mode = "CHANNEL_PACKED"
        gt = N_("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = .42
        t.links.new(tex.outputs["Alpha"], gt.inputs[0])
        t.links.new(gt.outputs[0], mix.inputs[0])
        base = tex.outputs["Color"]
    else:
        rgb = N_("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*lin("#40372f" if "dead" not in bpy.data.objects[0].name else "#77706a"), 1)
        base = rgb.outputs[0]
    if mode == "col":
        r = N_("ShaderNodeMapRange")
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .36, 1.06
        t.links.new(sep.outputs[0], r.inputs["Value"])
        mx = N_("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1
        t.links.new(base, mx.inputs[6])
        t.links.new(r.outputs[0], mx.inputs[7])
        t.links.new(mx.outputs[2], em.inputs["Color"])
    else:                                       # camera looks along +Y: x right, z up
        g = N_("ShaderNodeNewGeometry")
        s2 = N_("ShaderNodeSeparateXYZ")
        t.links.new(g.outputs["Normal"], s2.inputs[0])
        c = N_("ShaderNodeCombineColor")
        for i, o in enumerate(("X", "Z")):
            k = N_("ShaderNodeMath")
            k.operation = "MULTIPLY_ADD"
            k.inputs[1].default_value, k.inputs[2].default_value = .5, .5
            t.links.new(s2.outputs[o], k.inputs[0])
            t.links.new(k.outputs[0], c.inputs[i])
        c.inputs[2].default_value = .5
        t.links.new(c.outputs[0], em.inputs["Color"])
    return m


if __name__ == "__main__":
    far_trees() if "far" in sys.argv[sys.argv.index("--") + 1:] else sprigs()
