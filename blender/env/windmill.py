"""ENV-WINDMILL: war-damaged tower mill, 14 m to the top of the sails.

Nodes: `windmill` (tower, cap; origin on the ground at the centre) and `sails` (pivot at the hub). The sails
look to -Y (+Z in the engine) and turn about their local Z axis there. One arm is shot off, one is torn.
Run: blender/run.sh blender/build_assets.py -- env/windmill
"""
import math

import numpy as np
from aegis.assets import Asset, Node
from aegis.geo import R, T, pl
from envlib import Opening, V, Wall, beam, block, heap, n1, rubble, spot_disc

TAU = 2 * math.pi
RNG = np.random.default_rng
HUB = (0, -3.15, 9.1)
H = 7.9


def radius(z):
    return 3.05 - .095 * max(z, -1) + .25 * math.exp(-max(z, 0) / .6)


def tower(b):
    rng = RNG(3)
    t = .75
    rm = 2.6

    def fn(x, y, z):
        a = x / rm
        k = radius(z) - t / 2 - y
        return V((k * math.sin(a), -k * math.cos(a), z))
    L = TAU * rm
    f = pl([(-L / 2, 7.95), (-L * .40, 7.95), (-L * .33, 6.9), (-L * .27, 5.3), (-L * .21, 5.0), (-L * .15, 6.6), (-L * .09, 7.95), (L / 2, 7.95)])
    crown = lambda x: f(x) + (.30 * n1(x, 1.1, 4) if f(x) < 7.9 else 0)
    Wall(b, L, H, t, 31, crown, fn=fn, ends="none", dx=.45, dz=1.3, radius=2.6, z0=-.5, block=(.80, 1.40), course=(.46, .68), depth=.055, loose=.08, core_stones=.22, chips=.10, mortar_step=1.3, back_detail="free",
         openings=[Opening(L * .10, -.5, 1.15, 2.1, "round", ring=.30, mats=("limestone", "terracotta"), sill=False),
                   Opening(L * .06, 4.3, .62, .8, "round", ring=.24), Opening(L * .33, 3.2, .62, .8, "round", ring=.24),
                   Opening(-L * .36, 2.6, .62, .8, "round", ring=.24), Opening(-L * .10, 2.9, .62, .8, "round", ring=.24)])
    # wall plate under the cap
    n = 14
    for k in range(n):
        a0, a1 = TAU * k / n, TAU * (k + 1) / n
        mid = ((a0 + a1) / 2 - math.pi / 2)
        r = radius(H) + .02
        x = ((math.atan2(math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2)) + math.pi) % TAU - math.pi)
        p = [(r * math.cos(a), r * math.sin(a), H + .10) for a in (a0, a1)]
        ang = math.atan2(p[0][0] + p[1][0], -(p[0][1] + p[1][1]))      # wall angle, 0 = -Y
        if -.36 * TAU < ang < -.10 * TAU:
            continue
        beam(b, p[0], p[1], .42, .20, "timber", rng=rng)
    # door: two boards still hang, one lies in front
    a = .10 * TAU
    with b.at(R("Z", math.degrees(a))):
        r = radius(1) - .36
        for k, lean in ((-1, 0), (0, 4)):
            with b.at(T(k * .26 - .12, -r, 0) @ R("Y", lean)):
                beam(b, (0, 0, -.1), (0, 0, 2.05 - .2 * abs(k)), .25, .05, "planks", up=(0, 1, 0), rng=rng, broken=(0, .15))
        beam(b, (-.55, -r - .05, 1.5), (.05, -r - .05, 1.52), .12, .05, "timber", up=(0, 1, 0), rng=rng)
        beam(b, (.2, -r - .9, .03), (.9, -r - 2.5, .05), .25, .05, "planks", rng=rng)
    # timber cap: rafters to a ridge that runs along Y, weather boards, the hit side is open
    zc, R0 = H + .2, radius(H) + .28
    top = zc + 2.75
    ridge = lambda t: V((0, -1.55 + 3.1 * t, top - .25 * t))

    def rim(a):
        return V((R0 * math.sin(a), -R0 * 1.04 * math.cos(a), zc))
    gone = lambda a, t: -.37 * TAU < a < -.13 * TAU and t > .06 + .30 * abs(a + .25 * TAU) * 1.2
    for k in range(16):
        a = -math.pi + TAU * (k + .5) / 16
        p = rim(a)
        q = ridge(min(1, max(0, (p.y + 1.55) / 3.1)))
        cut = .62 if -.34 * TAU < a < -.16 * TAU else 1
        beam(b, p - V((0, 0, .05)), p + (q - p) * cut, .10, .13, "char" if cut < 1 else "timber", rng=rng, broken=(0, .35 if cut < 1 else 0))
    beam(b, ridge(0) + V((0, -.3, 0)), ridge(1) + V((0, .25, 0)), .16, .2, "timber", rng=rng)
    rows, n = 6, 26
    for k in range(n):
        a0 = -math.pi + TAU * k / n
        for i in range(rows):
            t0, t1 = i / rows, min(1, (i + 1.22) / rows)
            am = a0 + math.pi / n
            if gone(am, (t0 + t1) / 2) or rng.random() < .045:
                continue
            p = rim(am)
            q = ridge(min(1, max(0, (p.y + 1.55) / 3.1)))
            bow = lambda t: V((math.sin(am), -math.cos(am), .55)) * (.34 * math.sin(t * math.pi) + .10)
            s = p + (q - p) * t0 + bow(t0) + V((math.sin(am), -math.cos(am), .5)) * .03
            e = p + (q - p) * t1 + bow(t1)
            w0 = (rim(a0 + TAU / n) - rim(a0)).length * (1 - t0 * .93) * 1.04
            if w0 < .05:
                continue
            d = (e - s).normalized()
            side = V((math.cos(am), math.sin(am), 0))
            nn = side.cross(d) * 1.0
            nn = nn if nn.z > 0 else -nn
            hw0, hw1 = w0 / 2, (rim(a0 + TAU / n) - rim(a0)).length * (1 - t1 * .93) * .52
            jag = rng.uniform(-.03, .05)
            s = s - d * jag
            vs = [s - side * hw0, s + side * hw0, e + side * hw1, e - side * hw1]
            vs += [v - nn * .035 for v in vs]
            ln = (e - s).length
            u = int(rng.integers(0, 8)) * .25 + .125
            v0 = rng.uniform(0, 2)
            uv = [(u - .09, v0), (u + .09, v0), (u + .08, v0 + ln), (u - .08, v0 + ln)] * 2
            near = abs(am + .25 * TAU) / TAU + .25 * (1 - t0) ** 2 * 0            # burnt around the hit
            col = "char" if near < .145 + .03 * rng.normal() else "planks"
            b.add(vs, [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0]], col, smooth=20, puv=uv, psize=[None] * 3, flat=[True] * 3)
    # head stock bearing and the iron wind shaft
    b.cyl((0, .9, HUB[2]), (0, HUB[1] - .05, HUB[2]), .20, .17, 12, "timber", .015)
    beam(b, (-1.25, -1.9, HUB[2] - .32), (1.25, -1.9, HUB[2] - .32), .26, .30, "timber", rng=rng)
    for s in (-1, 1):
        beam(b, (s * .36, -1.9, HUB[2] - .2), (s * .36, -1.9, HUB[2] + .42), .2, .24, "timber", rng=rng)
    b.cyl((0, -1.75, HUB[2]), (0, -2.05, HUB[2]), .26, None, 14, "iron", .01)
    # tail pole for turning the cap, snapped
    beam(b, (0, 2.5, zc + .3), (.35, 5.4, 3.4), .20, .20, "timber", rng=rng, broken=(0, .7), segs=3, sag=.02)
    beam(b, (-.9, 2.3, zc + .2), (.25, 4.6, 4.9), .11, .11, "timber", rng=rng)
    # debris on the hit side (-X): stones, boards, the lost arm
    with b.at(T(-3.9, -.6, 0)):
        g = heap(b, rng, 1.7, 2.1, .55, seed=6)
        rubble(b, rng, spot_disc(1.9, 2.3), 11, (.18, .55), ground=g, tilt=.8)
        for _ in range(5):
            x, y = spot_disc(1.7, 2.2)(rng)
            a = rng.uniform(0, TAU)
            z = g(x, y) + .12
            beam(b, (x, y, z), (x + math.cos(a) * 1.3, y + math.sin(a) * 1.3, z + rng.uniform(-.1, .45)), .16, .04, rng.choice(("planks", "char")), rng=rng, broken=(.1, .25))
    with b.at(T(-2.6, -5.0, .16) @ R("Z", 24) @ R("X", 90) @ R("Z", 4)):
        arm(b, 0, 2.3, 5.4, RNG(44), cloth=None, whole=False)
    # mill stone that leans on the wall
    with b.at(T(2.75, -2.15, .52) @ R("Z", 52) @ R("X", 72)):
        for r0, r1, z0, z1 in ((.62, .62, -.11, .11),):
            b.lathe([(.13, .11), (.13, -.11), (.60, -.11), (.64, -.08), (.64, .08), (.60, .11), (.13, .11)], 22, "limestone", caps=(False, False), smooth=40)


def arm(b, a, r0, r1, rng, cloth=None, whole=True, bars=9):
    """One sail in the x/z plane (looks to -Y): stock, whip, bars and edge laths, canvas remains."""
    with b.at(R("Y", a)):
        beam(b, (0, 0, r0), (0, 0, r1), .19, .17, "timber", up=(0, 1, 0), taper=.62, rng=rng, broken=(0 if whole else .6, .0 if whole else .3), segs=2)
        r = max(r0, 1.0)
        twist = lambda z: .30 - .24 * (z - 1.0) / 4.5
        side = lambda x, z: V((x, -.13 - x * twist(z), z))
        end = r1 - .05
        for x, k in ((1.28, 1), (.66, .96), (-.40, .9)):
            pts = end if whole else r + .12 + (end - r - .15) / (bars - 1) + rng.uniform(.08, .30)    # held by the first two bars
            m = (r + pts) / 2
            beam(b, side(x, r + .1), side(x, pts), .055, .045, "timber", up=(0, 1, 0), rng=rng, broken=(.05, .25), segs=2)
        n = bars
        for i in range(n):
            z = r + .12 + (end - r - .15) * i / (n - 1)
            if (rng.random() < .10) if whole else i > 1:
                continue
            q = rng.uniform(.5, 1) if whole and rng.random() < .25 else 1
            beam(b, side(-.44, z), side(1.34 * q, z + rng.normal() * .012), .052, .06, "timber", up=(0, 1, 0), rng=rng, broken=(0, .2 if q < 1 else 0))
        if cloth:
            z0, z1 = cloth
            nx, nz = 5, 8
            for flip in (False, True):
                vs, fs, uv = [], [], []
                for i in range(nz + 1):
                    for j in range(nx + 1):
                        u, v = j / nx, i / nz
                        torn = .22 * n1(u * 3 + v * 7, 1.2, 9) + .10 * n1(u * 9 + v * 3, 1.5, 10)
                        x = .06 + 1.20 * u * (1 - max(0, .34 * math.sin(v * 7 + 1)) * (u > .6))
                        z = r + .2 + (end - r - .3) * (z0 + (z1 - z0) * v) + torn * (1 if i in (0, nz) else .15)
                        p = side(x, z) + V((0, -.05 - .10 * math.sin(u * math.pi) * math.sin(v * math.pi * 3 + 1) ** 2, 0))
                        vs.append(p)
                        uv.append((x, z))
                w = nx + 1
                for i in range(nz):
                    for j in range(nx):
                        if n1(i * 1.3 + j * 2.7, .9, 12) > .33:
                            continue
                        q = [i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j]
                        fs.append(q[::-1] if flip else q)
                b.add(vs, fs, "canvas", smooth=60, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))


def sails(b):
    rng = RNG(12)
    with b.at(T(*HUB)):
        b.cyl((0, .25, 0), (0, -.30, 0), .24, .22, 12, "iron", .02)
        b.cyl((0, -.28, 0), (0, -.44, 0), .15, .10, 10, "iron", .02)
        for k in range(2):                  # both stocks run through the poll end
            a = 90 * k + 18
            with b.at(R("Y", a)):
                beam(b, (0, -.02 - .0 * k, -1.0), (0, -.02, 1.0), .24, .22, "timber", up=(0, 1, 0), rng=rng)
        arm(b, 18, .6, 5.35, RNG(21), cloth=(.06, .62))
        arm(b, 108, .6, 5.35, RNG(22), cloth=(.40, .96))
        arm(b, 198, .6, 5.35, RNG(23), cloth=None)
        arm(b, 288, .6, 2.3, RNG(24), cloth=None, whole=False, bars=3)


ASSETS = {
    "windmill": Asset(nodes={"windmill": Node(tower), "sails": Node(sails, pivot=HUB, parent="windmill")}, material="env", budget=12000,
                      size=(None, None, 14.5), tol=.08, ao=1.0),
}
