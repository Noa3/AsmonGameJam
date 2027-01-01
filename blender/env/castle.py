"""ENV-CASTLE: castle ruin on the hill, landmark of mission 1. About 60 m wide, the keep stands 33 m high.

Origin: ground level at the centre, the gate looks to -Y (+Z in the engine). Foundations reach 3.5 m below
the origin, so the hill top may be uneven by that much. castle_far is the same building without single stones.
Run: blender/run.sh blender/build_assets.py -- env/castle [castle castle_far]
"""
import math

import numpy as np
from aegis.assets import Asset
from aegis.geo import R, T, pl
from envlib import Opening, V, Wall, beam, heap, n1, rubble, spot_disc
from ruins import stone_box

TAU = 2 * math.pi
RNG = np.random.default_rng
BASE = -3.5


class Castle:
    def __init__(self, b, lod):
        self.b, self.lod = b, lod
        self.rng = RNG(900)
        self.build()

    def wall(self, L, H, thick, seed, crown, fn, **kw):
        k = dict(detail="edge", back_detail="free", block=(.85, 1.9), dx=1.5, near=.18, loose=.12, core_stones=.12, z0=BASE, ends="none", dz=5.0)
        if self.lod:
            k |= dict(sides="", dx=2.15, core_stones=0, dz=12)
        k |= kw
        if self.lod:
            for o in k.get("openings", ()):
                o.ring = lambda w: None
        Wall(self.b, L, H, thick, seed, crown, fn=fn, **k)

    def sheet(self, p, q):
        """Wall coordinates between two points on the ground; the outside is on the right of p -> q."""
        p, q = V((*p, 0)), V((*q, 0))
        d = (q - p).normalized()
        out = V((d.y, -d.x, 0))
        return (q - p).length, lambda x, y, z: p + d * x - out * y + V((0, 0, z))

    def crown(self, pts, rough, seed):
        f = pl(pts)
        k = .6 if self.lod else 1
        return lambda x: f(x) + k * rough * (1.2 * n1(x, .35, seed) + .7 * n1(x, .9, seed + 3) + .4 * n1(x, 2.1, seed + 6))

    def curtain(self, p, q, seed, H, pts, merlons=(), **kw):
        L, fn = self.sheet(p, q)
        self.wall(L, H, 2.2, seed, self.crown([(x * L, h) for x, h in pts], .45, seed), fn, x0=0.0, **kw)
        for a, c in merlons:
            self.merlons(fn, a * L, c * L, H, seed, -1.1, 2.2)

    def merlons(self, fn, x0, x1, z, seed, yo, thick, t=.55, gone=.16):
        """Breast wall and merlons on the outer edge, corbel course below."""
        rng, b = RNG(seed + 70), self.b
        n = max(1, round((x1 - x0) / 2.1))
        w = (x1 - x0) / n
        far = self.lod
        for k in range(n):
            a = x0 + k * w
            for i, (u0, u1, zz, hh) in enumerate(((0, .5, 0, .9), (.5, 1, 0, .9), (.10, .62, .9, 1.0))):
                if i == 2 and rng.random() < gone:
                    continue
                if far and i == 1:
                    continue
                u1 = 1 if far and i == 0 else u1
                hh2 = hh * (rng.uniform(.45, .8) if i == 2 and rng.random() < .22 else 1)
                box = lambda lo, hi: stone_box_fn(b, lo, hi, fn, rng)
                y0 = yo - .18 + rng.uniform(-.015, .015)
                if i < 2 or far:
                    box((a + u0 * w + .01, y0, z + zz), (a + u1 * w - .01, y0 + t, z + zz + hh2))
                else:
                    m = a + (u0 + (u1 - u0) * rng.uniform(.35, .65)) * w
                    box((a + u0 * w, y0, z + zz + .01), (m - .008, y0 + t, z + zz + hh2 * .52))
                    box((m + .008, y0 + .01, z + zz + .01), (a + u1 * w, y0 + t, z + zz + hh2 * .52))
                    box((a + u0 * w, y0 - .01, z + zz + hh2 * .51), (a + u1 * w, y0 + t, z + zz + hh2))
            if not far:
                for u in (.5,):
                    stone_box_fn(b, (a + u * w - .2, yo - .18, z - .48), (a + u * w + .2, yo + .25, z - .01), fn, rng, ch=.03)

    def tower(self, c, r, H, seed, pts=None, thick=1.5, merlons=(), openings=(), rough=.5, batter=.9):
        """Round tower; x = 0 looks outwards (away from the castle's middle)."""
        cx, cy = c
        a0 = math.atan2(cy, cx) + math.pi / 2
        rm = r - thick / 2

        def fn(x, y, z):
            a = a0 + x / rm
            k = rm - y + batter * max(0, 1 - (z - BASE) / (H * .42)) ** 2 * (1 if y < 0 else 0)
            return V((cx + k * math.sin(a), cy - k * math.cos(a), z))
        L = TAU * rm
        cr = self.crown([(x * L, h) for x, h in pts], rough, seed) if pts else None
        self.wall(L, H, thick, seed, cr, fn, openings=[Opening(x * L, z, w, h, arch, ring=.34, sill=z > 2) for x, z, w, h, arch in openings],
                  dx=1.0 if not self.lod else 2.2, block=(.75, 1.45), radius=rm)
        for m0, m1 in merlons:
            self.merlons(fn, m0 * L, m1 * L, H, seed, -thick / 2, thick, t=.5)
        return fn, L

    def cone_roof(self, c, r, z, h, seed, gap=(.15, .40)):
        """Terracotta roof, torn open on one side so that the rafters show."""
        rng, b = RNG(seed), self.b
        n, rows = (26, 7) if not self.lod else (12, 3)
        vs, fs, uv = [], [], []
        for i in range(rows):
            for k in range(n):
                u = (k + .5) / n
                t0, t1 = i / rows, (i + 1) / rows
                hole = gap[0] < u < gap[1]
                if hole and t1 > .22 + rng.uniform(-.1, .12) and t0 < .93:
                    continue
                if not hole and not self.lod and rng.random() < .025:
                    continue
                a0, a1 = TAU * k / n, TAU * (k + 1) / n
                q = []
                for a, t in ((a0, t0), (a1, t0), (a1, t1), (a0, t1)):
                    sag = 1 - .05 * math.sin(t * math.pi) + .10 * (1 - t) ** 4
                    rr = r * (1 - t) * sag + .02
                    lift = (.07 if t == t0 and not self.lod else 0)
                    q.append(V((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z + h * t + lift)))
                s0 = TAU * r * (1 - (t0 + t1) / 2)
                m = len(vs)
                vs += q + [p - V((0, 0, .12)) for p in q]
                slope = math.hypot(r, h)
                tu = [(a0 / TAU * s0, t0 * slope), (a1 / TAU * s0, t0 * slope), (a1 / TAU * s0, t1 * slope), (a0 / TAU * s0, t1 * slope)]
                uv += tu + tu
                fs += [[m, m + 1, m + 2, m + 3], [m + 7, m + 6, m + 5, m + 4], [m + 4, m + 5, m + 1, m]]
        b.add(vs, fs, "roof", smooth=30, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))
        if not self.lod:
            for k in range(14):
                a = TAU * k / 14
                beam(b, (c[0] + r * .99 * math.cos(a), c[1] + r * .99 * math.sin(a), z - .05),
                     (c[0] + .15 * math.cos(a), c[1] + .15 * math.sin(a), z + h * .93), .16, .2, "timber", rng=rng)
            b.cyl((c[0], c[1], z + h * .9), (c[0], c[1], z + h + 1.5), .05, .02, 6, "iron")

    def quoins(self, x, y, sx, sy, top, seed):
        """Corner stones of the keep, long and short in turn."""
        if self.lod:
            return
        rng = RNG(seed)
        z, k = -.5, 0
        while z < top - .3:
            lx, ly = (1.5, .8) if k % 2 else (.8, 1.5)
            e = .12 + rng.uniform(-.02, .02)
            x0, x1 = sorted((x + sx * e, x - sx * lx))
            y0, y1 = sorted((y + sy * e, y - sy * ly))
            stone_box(self.b, (x0, y0, z + .01), (x1, y1, z + .99), rng, ch=.028)
            z += 1.0
            k += 1

    def keep(self, cx, cy, w, d):
        """Square tower house: the front left corner stands, the right back one has fallen."""
        h = {"fl": 31.0, "fr": 21.0, "br": 9.0, "bl": 24.0}
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
        t = 2.2
        i = t / 2
        win = lambda u, z, ww=.9, hh=1.8, arch="round": Opening(u, z, ww, hh, arch, ring=.42, mats=("limestone", "terracotta") if ww > 1.2 else ("limestone",))
        L = w - t
        # front (-Y)
        ln, fn = self.sheet((x0, y0 + i), (x1, y0 + i))
        self.wall(ln, 31.5, t, 910, self.crown([(0, h["fl"]), (2.6, 30.6), (4.2, 27.2), (6.6, 26.4), (8.2, 22.6), (10.5, 23.4), (w, h["fr"])], .5, 910), fn, x0=0.0,
                  openings=[win(4.4, 8.5), win(4.4, 14.6, 1.5, 2.2), win(9.2, 14.6, 1.5, 2.2), win(5.0, 21.2, .9, 1.6)])
        ln, fn = self.sheet((x1 - i, y0), (x1 - i, y1))
        self.wall(ln, 24, t, 911, self.crown([(0, h["fr"]), (2, 18.6), (3.4, 12.2), (5.4, 8.8), (7.5, 6.0), (10, 7.4), (d, h["br"])], .6, 911), fn, x0=0.0,
                  openings=[win(2.3, 8.5)])
        ln, fn = self.sheet((x1, y1 - i), (x0, y1 - i))
        self.wall(ln, 26, t, 912, self.crown([(0, h["br"]), (3, 10.2), (5, 13.6), (8, 17.4), (10, 21.8), (w, h["bl"])], .6, 912), fn, x0=0.0,
                  openings=[win(6.6, 8.5), win(10.4, 14.6, 1.5, 2.2)])
        ln, fn = self.sheet((x0 + i, y1), (x0 + i, y0))
        self.wall(ln, 31.5, t, 913, self.crown([(0, h["bl"]), (2.4, 24.8), (4.5, 22.0), (7, 24.5), (9, 29.0), (d, h["fl"])], .5, 913), fn, x0=0.0,
                  openings=[win(4.2, 8.5), win(8.2, 14.6, 1.5, 2.2), win(5.2, 19.4)])
        for (x, y, sx, sy, k) in ((x0, y0, -1, -1, "fl"), (x1, y0, 1, -1, "fr"), (x1, y1, 1, 1, "br"), (x0, y1, -1, 1, "bl")):
            self.quoins(x, y, sx, sy, h[k] - .5, 920 + len(k) + int(x))
        # stair turret on the standing corner
        c = (x0 + 1.5, y0 + 1.5)
        rm = 1.75
        fnt = lambda x, y, z: V((c[0] + (rm - y) * math.sin(x / rm), c[1] - (rm - y) * math.cos(x / rm), z))
        L = TAU * rm
        self.wall(L, 34.5, .8, 930, self.crown([(-L / 2, 31.5), (-L * .2, 34.9), (L * .15, 34.9), (L * .35, 33), (L / 2, 31.5)], .3, 930), fnt,
                  z0=28.0, dx=.8 if not self.lod else 1.6, radius=rm, block=(.6, 1.0), openings=[Opening(0, 31.0, .5, 1.1, "round", ring=.25)])

    def gatehouse(self, p, q):
        """Two drum towers with a broken arch between them."""
        L, fn = self.sheet(p, q)
        mid = fn(L / 2, 0, 0)
        o = Opening(L / 2, BASE, 5.2, 9.3, "round", ring=.75, mats=("limestone", "terracotta"), sill=False, proud=.10)
        self.wall(L, 12.5, 3.0, 940, self.crown([(0, 12.3), (L * .30, 12.7), (L * .62, 12.7), (L * .78, 10.8), (L, 9.4)], .35, 940), fn, x0=0.0, openings=[o])
        d = (fn(1, 0, 0) - fn(0, 0, 0))
        for s, H, pts, sd in ((-1, 15.5, None, 941), (1, 13.0, [(-.5, 9.5), (-.3, 11.8), (0, 12.6), (.25, 9.2), (.5, 9.5)], 942)):
            c = mid + d * (s * 5.6) + V((0, -.6, 0))
            self.tower((c.x, c.y), 2.9, H, sd, pts, 1.2, [(-.5, .5)] if pts is None else (), [(.02, 5.0, .35, 1.4, "flat"), (-.12, 9.5, .35, 1.3, "flat")], batter=.5)

    def hall(self, x0, y0, w, L):
        """Roofless hall: a gable with a tall window still stands."""
        ln, fn = self.sheet((x0, y0), (x0 + w, y0))
        top = [(0, 7.6), (.3, 7.8), (w * .5, 14.2), (w * .72, 11.0), (w * .80, 9.0), (w, 6.6)]
        self.wall(ln, 15, 1.3, 950, self.crown(top, .22, 950), fn, x0=0.0, dx=.7 if not self.lod else 1.3,
                  openings=[Opening(w / 2, 2.6, 2.6, 4.2, "pointed", ring=.45)])
        for i, (a, c, sd, pts) in enumerate((((x0 + w, y0), (x0 + w, y0 + L), 951, [(0, 6.4), (L * .3, 5.2), (L * .55, 2.2), (L * .8, 1.1), (L, .6)]),
                                             ((x0, y0 + L), (x0, y0), 952, [(0, 2.6), (L * .2, 4.4), (L * .5, 6.6), (L * .8, 7.2), (L, 7.6)]))):
            ln, fn = self.sheet(a, c)
            self.wall(ln, 8, 1.3, sd, self.crown(pts, .4, sd), fn, x0=0.0, openings=[Opening(L * .72, 2.6, 1.3, 2.0, "pointed", ring=.36)] if i else ())

    def build(self):
        b = self.b
        A, B_, C, D, E, F_, G = (-27, -12), (-9, -18.5), (13, -18), (26.5, -7), (24, 13), (4, 18.5), (-20, 16)
        self.curtain(A, B_, 901, 9.0, [(0, 9.3), (.34, 9.2), (.42, 7.6), (.58, 8.0), (.66, 9.3), (1, 9.3)], [(.02, .36), (.70, 1)],
                     openings=[Opening(6.5, 3.5, .35, 1.5, "flat", ring=.3)])
        self.gatehouse(B_, (4, -19.2))
        self.curtain((4, -19.2), C, 902, 9.0, [(0, 9.2), (.3, 7.8), (.48, 4.2), (.66, 3.0), (.86, 6.4), (1, 8.4)])
        self.curtain(C, D, 903, 9.0, [(0, 9.3), (1, 9.3)], [(.12, .86)])
        self.curtain(D, E, 904, 9.0, [(0, 9.0), (.2, 7.2), (.4, 3.4), (.55, 1.4), (.72, 2.6), (1, 6.5)])
        self.curtain(E, F_, 905, 8.0, [(0, 6.2), (.3, 7.0), (.5, 5.2), (.8, 7.6), (1, 7.0)])
        self.curtain(F_, G, 906, 9.0, [(0, 7.2), (.25, 8.8), (.6, 9.3), (1, 9.2)], [(.55, .95)])
        self.curtain(G, A, 907, 9.0, [(0, 9.3), (.4, 9.2), (.55, 6.2), (.7, 5.4), (.85, 8.4), (1, 9.0)], [(.05, .38)])
        slit = lambda x, z: (x, z, .35, 1.5, "flat")
        self.tower(A, 4.3, 16.5, 961, [(-.5, 9.5), (-.34, 13.0), (-.2, 16.9), (.12, 16.9), (.24, 14.2), (.4, 11.0), (.5, 9.5)], 1.6, [(-.15, .08)], [slit(0, 4), slit(-.1, 9.5), slit(.12, 9)])
        self.tower(C, 3.7, 11.5, 962, [(-.5, 7.5), (-.3, 9.0), (-.1, 11.2), (.1, 8.2), (.28, 5.2), (.5, 7.5)], 1.4, (), [slit(-.08, 4.5)])
        self.tower(D, 4.0, 18.0, 963, None, 1.5, [(-.5, .5)], [slit(0, 4), slit(.06, 9.5), (-.06, 13.8, .8, 1.4, "round"), (.13, 13.8, .8, 1.4, "round"), (-.25, 13.8, .8, 1.4, "round")])
        self.cone_roof(D, 3.3, 18.1, 6.6, 964, gap=(.52, .74))
        self.tower(E, 3.4, 9.0, 965, [(-.5, 4.5), (-.25, 6.8), (0, 8.6), (.2, 5.0), (.35, 2.6), (.5, 4.5)], 1.3)
        self.tower(G, 3.9, 13.5, 966, [(-.5, 10.5), (-.3, 13.9), (.05, 13.9), (.2, 11.4), (.5, 10.5)], 1.5, [(-.28, .02)], [slit(0, 5)])
        self.tower(F_, 3.0, 9.0, 967, [(-.5, 5.5), (-.3, 7.0), (-.05, 8.4), (.12, 6.4), (.3, 3.6), (.5, 5.5)], 1.2)
        self.keep(-7.0, 3.5, 14.5, 13.5)
        self.hall(8.0, -4.5, 9.0, 13.0)
        if not self.lod:
            rng = self.rng
            for x, y, rx, ry, h, n in ((9.6, -20.5, 5.0, 3.2, 2.0, 26), (2.5, 10.5, 5.5, 4.0, 2.6, 30), (27.0, 4.5, 3.2, 5.0, 1.8, 20), (17.5, 5.5, 3.0, 4.0, 1.2, 14),
                                       (-25.5, 2.0, 2.6, 4.0, 1.3, 12), (1.0, -3.0, 3.0, 4.0, 1.4, 14)):
                with b.at(T(x, y, 0)):
                    g = heap(b, rng, rx, ry, h, res=.8, seed=int(x + 30))
                    rubble(b, rng, spot_disc(rx * 1.05, ry * 1.05), round(n * .8), (.5, 1.7), ground=g, tilt=.8, chip=(0, 1))


def stone_box_fn(b, lo, hi, fn, rng, ch=.024):
    from envlib import block
    return block(b, [(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], lo[1], hi[1], fn, "limestone", rng, ch=ch, jitter=.02)


ASSETS = {
    "castle": Asset(build=lambda b: Castle(b, False), material="env", budget=60000, size=(60, None, None), tol=.08, ao=1.8),
    "castle_far": Asset(build=lambda b: Castle(b, True), material="env", budget=6000, size=(60, None, None), tol=.08, ao=4.0),
}
