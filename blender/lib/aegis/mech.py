"""Shared building blocks of the player mech family (k = size relative to the 5 m Klinge)."""
import math

from mathutils import Vector as V

from .geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, pl, wrap
from .rig import ring_frames, ring_loop


def feather(b, pts, width, thick=.012, mat="gold", notches=6, n=5, side=(0, 1, 0), bite=.22):
    """Metal plume: a ridged blade swept along pts, its trailing edge cut into barbs."""
    line = bezier(pts, n)
    L = len(line) - 1
    rings = []
    sd = V(side)
    for i, p in enumerate(line):
        t = (line[min(i + 1, L)] - line[max(i - 1, 0)]).normalized()
        flat = (sd - t * sd.dot(t)).normalized()
        nrm = t.cross(flat).normalized()
        s = i / L
        w = width * (math.sin(math.pi * min(1, .16 + s * .88)) ** .8 * (1 - .35 * s)) + .0015
        cut = 1 - bite * ((s * notches) % 1.0) if 0 < i < L else 1
        h = thick * (1 - .8 * s) + .001
        rings.append([p + flat * w, p + nrm * h, p - flat * w * cut, p - nrm * h])
    b.loft(rings, mat=mat, smooth=18)
    # quill
    b.tube([line[i] for i in range(0, L, 2)], [thick * 1.15 * (1 - .8 * i / L) + .0015
                                               for i in range(0, L, 2)], segs=5, mat="brass")


def ball_joint(b, sp, name, mat="dark", segs=24):
    """Part side of a limb connector: a ball through the shared loop, two quad rings on each side."""
    r = sp.rings[name][0]
    off = {"arm": .62, "hip": .55}[name] * r
    rad = math.hypot(r, off)
    lat0 = math.degrees(math.asin(off / rad))      # latitude of the loop towards the torso
    with b.expose(0), b.at(ring_frames(sp)[name], T(0, 0, off)):
        lats = [-72, -lat0 - 20, -lat0 - 9, -lat0, -lat0 + 9, -lat0 + 20, 0, 22, 45, 68]
        prof = [(rad * math.cos(math.radians(a)), rad * math.sin(math.radians(a))) for a in lats]
        prof[3] = (r, -off)
        b.lathe([(0, -rad)] + prof + [(0, rad)], segs=segs, mat=mat, caps=(False, False))


def nozzle(b, m, r, length, k=1.0, body="dark", lip="brass", glow="heat", segs=18):
    """Thruster bell; +Z of m is the exhaust direction, origin at the throat."""
    with b.at(m):
        b.lathe([(r * .55, -length * .45), (r * .72, -length * .36), (r * .74, -length * .05),
                 (r * .62, 0), (r * .78, length * .25), (r * .96, length * .72),
                 (r * 1.06, length * .78), (r * 1.06, length * .97), (r * .98, length),
                 (r * .86, length * .97), (r * .66, length * .35), (r * .40, length * .12)],
                segs=segs, caps=(True, False),
                mats=[body, body, body, "gun", "gun", lip, lip, lip, lip, "gun", "gun"])
        b.lathe([(r * .44, length * .10), (r * .26, length * .16), (0, length * .20)], segs=segs,
                mat=glow, caps=(False, False))
        for i in range(6):
            a = math.pi / 3 * i
            with b.at(R("Z", math.degrees(a)), T(r * .78, 0, length * .36), R("Y", 14)):
                b.box((r * .10, r * .16, length * .5), mat=lip, bevel=.002 * k)


def tank(b, base, r, h, k=1.0, mat="copper", segs=20, rivets=10):
    """Riveted copper pressure tank standing on `base`."""
    with b.at(T(*base)):
        e = r * .10
        b.lathe([(r * .55, -e), (r * .98, 0), (r * 1.10, e * .4), (r * 1.10, e * 1.6), (r, e * 2),
                 (r, h * .46), (r * 1.06, h * .47), (r * 1.06, h * .53), (r, h * .54),
                 (r, h - e * 3), (r * 1.10, h - e * 2.6), (r * 1.10, h - e * 1.4),
                 (r * .96, h - e), (r * .70, h + e * 2.0), (r * .34, h + e * 3.0),
                 (r * .34, h + e * 5.0)],
                segs=segs,
                mats=[mat, mat, "brass", "brass", mat, mat, mat, mat, mat, mat, "brass", "brass",
                      mat, mat, "brass"])
        for z in (e, h - e * 2):
            for i in range(rivets):
                a = 2 * math.pi * i / rivets
                b.rivet(T(r * 1.10 * math.cos(a), r * 1.10 * math.sin(a), z) @ R("Z", math.degrees(a))
                        @ R("Y", 90), .009 * k, "gold", segs=5)


def pipe(b, pts, r, mat="brass", collars=(0, -1), n=6, segs=10):
    """Bent pipe with screwed collars at the given control points."""
    line = bezier(pts, n)
    b.tube(line, r, segs=segs, mat=mat)
    for c in collars:
        i = (c % len(pts)) * n
        i = min(i, len(line) - 1)
        p = line[i]
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        with b.at(aim(p - d * r * .7, p + d)):
            b.lathe([(r * 1.1, 0), (r * 1.45, r * .15), (r * 1.45, r * 1.2), (r * 1.1, r * 1.4)],
                    segs=8, mat=mat, smooth=20)


def finger(b, pts, w, t, mat="dark", guard=None):
    """Finger as bevelled links along pts (in the plane across the grip axis Y)."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        p, q = V(p), V(q)
        L = (q - p).length
        s = 1 - .07 * i
        with b.at(aim(p, q, up=(0, 1, 0))):
            with b.at(T(0, 0, L * .5)):
                b.box((t * s, w * s, L * .86), mat=mat, bevel=w * .16, taper=(.9, .94))
            b.cyl((0, -w * s * .52, 0), (0, w * s * .52, 0), t * .50 * s, segs=8, mat="gun",
                  bevel=0)
            if guard and i < 2:
                with b.at(T(-t * .52 * s, 0, L * .48)):      # local -X is the back of the hand
                    b.box((t * .26, w * .84 * s, L * .60), mat=guard, bevel=w * .1,
                          taper=(1, .85))


def hand(b, k=1.0, grip=.036, armour="ivory", open_=0.0):
    """Left hand in the hanging pose, origin at the wrist, fingers curled around an axis along Y.

    grip: radius of the handle. open_: 0 closed on the handle, 1 relaxed.
    """
    with b.at(S(k)):
        g = grip / k
        cx, cz = 0.0, -.205                      # grip centre
        b.lathe([(.062, .035), (.070, .02), (.070, -.02), (.055, -.04)][::-1], segs=14, mat="gun")
        with b.at(T(.030, 0, -.100)):
            b.box((.070, .190, .125), mat="dark", bevel=.012, taper=(.9, .82))
        with b.at(T(-.018, .005, -.100)):
            b.box((.045, .150, .110), mat="rubber", bevel=.012, taper=(1, .85))
        # back of the hand
        from .geo import net
        x0 = .066
        P = net([[(x0 - .006, -.072, -.032), (x0 + .012, 0, -.022), (x0 - .006, .072, -.032)],
                 [(x0 + .004, -.100, -.095), (x0 + .026, 0, -.092), (x0 + .004, .100, -.095)],
                 [(x0 - .004, -.094, -.152), (x0 + .018, 0, -.170), (x0 - .004, .094, -.152)]])
        b.plate(P, us=[0, .5, 1], vs=[0, .5, 1], t=.014, trim=.013, rise=.004, mat=armour,
                bevel=.0025, back=False)
        rr = g + .020
        for i in range(4):
            y = -.072 + i * .048
            a = [95, 30, -42, -118] if i else [95, 35, -35, -108]
            if open_:
                a = [lerp(x, z, open_) for x, z in zip(a, (95, 52, 18, -14))]
            q = rr * (1 + .55 * open_)
            pts = [(.044, y, -.150)]
            for ang in a[1:]:
                t = math.radians(ang)
                pts.append((cx + q * math.cos(t) * 1.05, y, cz + q * math.sin(t)))
            pts[1] = (max(pts[1][0], .052), y, min(pts[1][2], -.186))
            finger(b, pts, .042, .036, guard=armour)
        pts = [(.008, -.098, -.080), (-.040, -.112, -.130), (-(rr + .010), -.096, -.176),
               (-(rr + .004), -.070, -.214)]
        if open_:
            pts = [(.008, -.098, -.080), (-.036, -.128, -.128), (-.052, -.134, -.180),
                   (-.050, -.120, -.226)]
        finger(b, pts, .044, .040)


def sabaton(b, k=1.0, W=.19, heel=.20, toe=-.56, top=.40, mat="ivory", lames=3, sole_h=.05,
            toe_bone="toe.L", foot_bone="foot.L", high_heel=0.0):
    """Armoured foot, origin under the ankle on the ground, toes towards -Y."""
    def outline(w, y0, y1, q=.55):
        return [(-w * .72, y0), (w * .72, y0), (w, lerp(y0, y1, .28)), (w * 1.02, lerp(y0, y1, q)),
                (w * .62, lerp(y0, y1, .93)), (w * .22, y1), (-w * .22, y1),
                (-w * .62, lerp(y0, y1, .93)), (-w * 1.02, lerp(y0, y1, q)), (-w, lerp(y0, y1, .28))]
    hinge = toe * .54
    with b.at(S(k)):
        with b.bone(foot_bone):
            if high_heel:
                with b.at(T(0, heel * .62, 0)):
                    b.box((W * .62, .10, high_heel), mat="dark", bevel=.008, taper=(1.35, 1.5),
                          center=False)
                with b.at(T(0, heel * .62, 0)):
                    b.box((W * .70, .11, .03), mat="gold", bevel=.005, center=False)
            o = [(x, y) for x, y in outline(W, heel, toe) if y >= hinge - .02]
            o = [(-W * .72, heel), (W * .72, heel), (W, heel * .35), (W * 1.02, hinge),
                 (-W * 1.02, hinge), (-W, heel * .35)]
            with b.at(T(0, 0, high_heel * .62)):
                b.prism(o, sole_h, mat="dark", bevel=.008, side_mat="rubber")
            with b.at(T(0, 0, high_heel * .62 + sole_h)):
                b.prism([(x * .9, y * .94) for x, y in o], .030, mat="gun", bevel=.006)
            # ankle block
            b.cyl((-W * .74, 0, top * .86), (W * .74, 0, top * .86), .068, segs=16, mat="gun",
                  bevel=.008)
            b.cyl((-W * .80, 0, top * .86), (W * .80, 0, top * .86), .036, segs=12, mat="gold",
                  bevel=.006)
            with b.at(T(0, .0, top * .50)):
                b.box((W * 1.05, .20, top * .62), mat="dark", bevel=.02, taper=(.72, .6))
            for s in (-1, 1):
                b.piston((s * W * .62, .10, top * .22), (s * W * .48, .02, top * .84), r=.019)

        def arch(y0, y1, w0, w1, h0, h1, zb, dip=.0, n=2.4):
            """Arch over the foot between y0 (rear) and y1 (front)."""
            def P(u, v):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
                w, h = lerp(w0, w1, v), lerp(h0, h1, v)
                y = lerp(y0, y1, v) - dip * (abs(c) ** 1.5) * v
                return V((w * s * q, y, zb + (h - zb) * c * q))
            return P
        zb = sole_h * .9 + high_heel * .55
        ym = heel * .15
        n = lames
        with b.bone(foot_bone):
            for i in range(n):
                f0, f1 = i / n, (i + 1) / n
                y0, y1 = lerp(ym, hinge, f0) + .02, lerp(ym, hinge, f1) - .022
                h0, h1 = lerp(top * .86, top * .46, f0 ** .8), lerp(top * .80, top * .44, f1 ** .8)
                o_ = .012 * (n - i)
                b.plate(arch(y0, y1, W * 1.02 + o_, W * 1.06 + o_, h0 + o_, h1 + o_, zb,
                             dip=.045), us=[0, .12, .32, .5, .68, .88, 1], vs=[0, .5, 1], t=.018,
                        trim=.018, sides="B", mat=mat, bevel=.003, rise=.006,
                        rivets=[(.10, .45), (.90, .45)], rivet_r=.009)
            # tongue plate that reaches up under the shin lames
            tg = body_surf([(0, top * .62, W * .80, .165, .1), (1, top * 1.02, W * .66, .130, .1)], n=2.5)
            b.plate(wrap(tg, (-74, 74), [(0, .72), (.5, 1), (1, .72)], 0), us=[0, .25, .5, .75, 1], vs=[0, .5, 1],
                    t=.016, trim=.016, sides="TLR", mat=mat, bevel=.003, rise=.005)
            # heel cup
            hs = body_surf([(0, zb - .01, W * .98, .1, heel * 1.06), (1, top * .50, W * .86, .1, heel * .98),
                            (2, top * 1.02, W * .70, .1, heel * .80)], n=2.6)
            b.plate(wrap(hs, (96, 264), [(0, 1.25), (.5, 2), (1, 1.25)], 0),
                    us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.018, trim=.018, sides="TLR", mat=mat,
                    bevel=.003, rise=.006)
        with b.bone(toe_bone):
            o = [(W * 1.02, hinge - .006), (W * .98, lerp(hinge, toe, .45)), (W * .58, lerp(hinge, toe, .9)),
                 (W * .2, toe), (-W * .2, toe), (-W * .58, lerp(hinge, toe, .9)),
                 (-W * .98, lerp(hinge, toe, .45)), (-W * 1.02, hinge - .006)]
            b.prism(o, sole_h, mat="dark", bevel=.008, side_mat="rubber")
            b.cyl((-W * .9, hinge, sole_h + .03), (W * .9, hinge, sole_h + .03), .030, segs=10, mat="gun")
            ht = top * .46
            zt = sole_h * .9

            def cap(u, v):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** 2.4 + abs(c) ** 2.4) ** (-1 / 2.4)
                w = W * (1.05 * math.sqrt(max(0, 1 - (v * .96) ** 3.0)) + .02)
                h = lerp(ht, zt + .035, v ** 1.7)
                y = lerp(hinge + .012, toe - .012, v) + .03 * abs(s) ** 2 * (v > .5) * (v - .5)
                return V((w * s * q, y, zt + (h - zt) * c * q + .016 * max(0, 1 - abs(u - .5) * 5) * (1 - v)))
            b.plate(cap, us=[0, .14, .34, .5, .66, .86, 1], vs=[0, .25, .5, .75, .92, 1], t=.018,
                    trim=.018, sides="TB", mat=mat, bevel=.003, rise=.006,
                    rivets=[(.12, .28), (.88, .28)], rivet_r=.009)


def cape_mesh(b, sp, fn, nu=17, nv=11, mat="cloth_red", hem="gold", t=.012, hem_w=.05, flip=False):
    """Cloth sheet fn(u, v) -> point with a gold hem; weights are set later by `cape_weights`."""
    b.plate(fn, us=nu, vs=nv, t=t, trim=hem_w, rise=.002, mat=mat, tmat=hem, back_mat=mat,
            sides="LRB", bevel=0, smooth=80, flip=flip)
