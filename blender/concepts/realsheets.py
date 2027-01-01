"""The six blockouts of `realmech.py`: numbers, cabins, checks and sheets. Run realmech.py, not this file."""
import os
import sys
import time

from realmech import *  # noqa: F403
from realkit import bullseye, drum, spring, corner  # noqa: E402
from realmech import (B1, B2, AK, BR, CP, CR, DK, G, GN, IV, LT, OC, OX, RED, RIG, RP, RV, ST, Build, Hull, M, Matrix, Mech, R, S, Slab, T, V, X, Y, Z, aim, arm, bezier, board,  # noqa: F401
                      bpy, claw_leg, cloak, cols, dog, drive, eye, fit_half, fit_ride, fit_seat, gimbal, heads, helm, hinge, hose, lamp, leg, lerp, linspace, louvre, math, net,
                      np, nozzle, octa, pack, pelvis, periscope, pl, rail, ram, replace, ring_waist, rung, section, seg, shoulder, slit, stencil, stripe, torso, wall, wrap)
from mathutils.bvhtree import BVHTree

ROOT = RP.ROOT
NOP = lambda *a: None


# ------------------------------------------------------------------ what is special about each machine
def marks_on(b, q, txt, a, z, size):
    """Yard number on the hull plate."""
    H = q.hull
    R_ = H.f(a, z).xy.length
    def P(x, y):
        aa = a + math.degrees(x / max(R_, .3))
        return H.frame @ H.f(aa, z + y, H.lap(q.courses, z + y) + .001), (H.frame.to_3x3() @ H.normal(aa, z))
    stencil(b, txt, P, size)


def warn(b, q, a, z, w, mat=OC):
    H = q.hull
    R_ = H.f(a, z).xy.length
    stripe(b, lambda x, y: (H.frame @ H.f(a + math.degrees(x / R_), z + y, H.lap(q.courses, z + y)), H.frame.to_3x3() @ H.normal(a + math.degrees(x / R_), z)), w, .030, mat)


def eyes_up(b, q, pts):
    for p in pts:
        for sx in (-1, 1):
            z = p[1]
            h = q.hull
            a = h.ang(p[0], z, p[2])
            c = h.f(a, z, h.t * 1.9)
            eye(b, h.frame @ V((c.x * sx, c.y, c.z)), h.frame.to_3x3() @ (h.normal(a, z) * V((sx, 1, 1)) + Z * .8), across=Y, r=.042 * q.h)


def cape_back(b, q, x0, x1, z0, z1, y0, y1, spread, left=False, folds=7, amp=.07):
    """Cape on a brass rail with rings: it comes off before a repair."""
    with b.bone("spine_upper"):
        a, c = V((x0, y0, z0)), V((x1, y0 - .02, z0 + (.05 if left else 0)))
        b.cyl(a, c, .014 * q.h, segs=8, mat=BR, bevel=0)
        for f in linspace(.04, .96, 8):
            p = a.lerp(c, f)
            b.tube([p + (Y * math.cos(t) + Z * math.sin(t)) * .026 * q.h for t in linspace(0, math.tau, 9)], .005 * q.h, segs=5, mat=BR)
        for f in (.0, .5, 1.0):
            p = a.lerp(c, f)
            b.cyl(p, p - Y * .14 * q.h, .012 * q.h, segs=6, mat=GN, bevel=0)
        m = lerp(z0, z1, .42)
        cloak(b, [(0, a - Z * .03, c - Z * .03, 0), (.14, (x0 + .02, y0 + .05, z0 - .30 * q.k), (x1 - .02, y0 + .05, z0 - .30 * q.k), .03), (.5, (x0 - spread * .5, lerp(y0, y1, .6), m), (x1 + spread * .5, lerp(y0, y1, .6), m), .10 * q.k),
                  (1, (x0 - spread, y1, z1), (x1 + spread, y1, z1 + .15 * q.k), .18 * q.k)], folds=folds, amp=amp * q.k)


def tails(b, q, x, y, z0, z1, k=1.0):
    """Falke: two strips of cloth from the hip frame, clear of the canopy."""
    with b.bone("pelvis"):
        for sx in (-1, 1):
            a, c = V((sx * x, y, z0)), V((sx * (x + .30 * k), y - .22, z0 + .03))
            b.cyl(a, c, .014, segs=8, mat=BR, bevel=0)
            cloak(b, [(0, a, c, 0), (.3, a + V((sx * .02, .10, -.45)), c + V((sx * .08, .08, -.45)), .05), (.7, a + V((sx * .06, .24, -1.5)), c + V((sx * .24, .20, -1.4)), .09), (1, a + V((sx * .16, .30, z1 - z0 - .35)), c + V((sx * .20, .28, z1 - z0 + .25)), .08)], folds=3, amp=.07, nu=18, nv=12)


def wings(b, q):
    """Folding wing of Falke: spar tube in a hinge bearing on the hull, two or four plates on ribs, a ram that spreads it."""
    root, tip, n, w = q.wing
    root, tip = V(root), V(tip)
    d = (tip - root).normalized()
    side = V((0, 1, .1))
    bearing_at = root - d * .05
    from realmech import bearing, clevis
    bearing(b, bearing_at, Y, .085, .17)
    hx = q.hull.frame.inverted() @ bearing_at
    b.cyl(bearing_at, bearing_at + V((-.24, .0, -.06)), .060, .075, segs=12, mat=GN, bevel=0)
    L = (tip - root).length
    b.cyl(root, root + d * L * .72, .034, .020, segs=10, mat=ST, bevel=0)
    for i in range(n):
        f = i / max(1, n - 1)
        p0 = root + d * L * (.02 + .10 * f) + V((0, .05 + .11 * i, -.02 * i))
        p1 = tip + V((-.10 * i, .05 + .12 * i, -.05 * i)) - d * L * (.16 * f)
        wd = w * (1 - .12 * f)
        up = d.cross(side).normalized()
        pts = []
        for t, k0, k1 in ((0, .55, .45), (.18, 1, .75), (.55, .92, .85), (.85, .5, .55), (1, .06, .06)):
            c = p0.lerp(p1, t) + up * .05 * math.sin(math.pi * t)
            s2 = (side - d * side.dot(d)).normalized()
            s2 = (s2 * .55 + up * .84 * (1 if up.z > 0 else -1)).normalized()
            pts.append([c + s2 * wd * k0, c + s2 * wd * k0 * .35 + up.cross(s2) * 0 + V((.02, 0, 0)), c - s2 * wd * k1])
        Slab(b, net(pts, True), us=5, vs=11, t=.016, out=(1, -.2, .3), back=IV, smooth=45).row("LR", r=.009, pitch=.12)
    for t in (.16, .34, .52):                                        # ribs between spar and plates
        c = root + d * L * t
        b.cyl(c, c + V((0, .05 + .11 * (n - 1), -.01)), .016, segs=6, mat=GN, bevel=0)
    a = bearing_at + V((-.16, .10, -.26))
    clevis(b, a, Y, a + V((-.10, 0, .0)), .032, .045)
    c = root + d * L * .24 + V((0, .10, -.055))
    q.links.append(("wing", "shoulder.L", a, "shoulder.L", c, .024))


# ---- cabins: walls and fittings that she does not touch go to the torso, the rest to `fit`
def half_extra(b, q):
    H, mk = q.hull, q.mk
    pack(b, q)
    with b.bone("spine_upper"):
        y = q.fire                                                   # fire wall behind her back, drive behind it
        zz = (q.floor + .03, q.floor + .45, q.sh_z - .30, q.sh_z + .02)
        wall(b, [[(-.25, y, z), (0, y + .012, z), (.25, y, z)] for z in zz[::-1]], (0, -1, 0))
        H_ = (zz[0] + zz[2]) / 2
        for sx in (-1, 1):                                           # knee and elbow pads
            a = 78 * sx
            P = wrap(H.f, (a - 16, a + 16), q.sh_z + .02, q.sh_z - .36, -.072)
            m = P(.5, .5)
            Slab(b, P, us=4, vs=3, t=.018, mat=OX, out=-(m - V((0, -.1, m.z))), back=GN)
        marks_on(b, q, "K 05", -62 if q.key == "A" else -60, q.num_z, .15)
        warn(b, q, 0, H.z0 + .05, .30)
        eyes_up(b, q, [(.26, H.z1 - .075, "back")])
        q.steps.append((-Y, H.skin(*q.hull_step, .0)))
        rung(b, H.skin(*q.hull_step, H.t), -Y)
        for sx in (-1, 1):                                           # air: mushroom vents beside the collar
            c = H.f(sx * 62, H.z1 - .10, H.t)
            n = H.normal(sx * 62, H.z1 - .10)
            b.cyl(c, c + n * .03, .030, segs=10, mat=GN, bevel=0)
            b.cyl(c + n * .035, c + n * .05, .048, .030, segs=12, mat=BR, bevel=0)
    drive(b, q, (0, q.fire + .20, q.sh_z - .46), .46, .62, .22)
    if q.key == "A":
        with b.bone("pelvis"):
            p = V((q.p("thigh.L").x, -.335, 2.40))
            rung(b, p, -Y)
            q.steps.append((-Y, p))
    else:
        with b.bone("pelvis"):
            p = V((q.p("thigh.L").x, -.20, 2.44))
            rung(b, p, -Y)
            b.cyl(p + Y * .01, p + Y * .22, .03, segs=8, mat=GN, bevel=0)
            q.steps.append((-Y, p))
    if q.key == "A":
        cape_back(b, q, -.28, .46, 4.02, 1.05, .66, .88, .22, left=True)
    else:
        cape_back(b, q, -.10, .52, 3.96, 1.10, .74, .96, .20, left=True)


def ride_extra(b, q):
    """Falke: canopy on the back, core and pump in the keel in front of her, exhaust ducts along the flanks to the nozzles."""
    H, F, mk = q.hull, q.hull.frame, q.mk
    C_ = q.canopy
    with b.bone("spine_upper"), b.at(F):
        H.door_frame(b, C_)
        for sx in (-1, 1):
            for zz in (C_[0] - .28, C_[0] + .12):
                dog(b, H.skin(sx * (C_[1] + .04), zz, H.t * 2 + .008, "back"), H.normal(H.ang(sx * C_[1], zz, "back"), zz), V((-sx, 0, 0)))
            p, e = H.skin(sx * (C_[1] + .105), C_[0] - .22, H.t * 2, "back"), H.skin(sx * (C_[1] + .105), C_[0] + .24, H.t * 2, "back")
            rail(b, p, e, H.normal(H.ang(sx * C_[1], C_[0], "back"), C_[0]))
        h = F.inverted() @ V(q.canopy_at)
        b.cyl((-C_[1] * .9, h.y, h.z), (C_[1] * .9, h.y, h.z), .022, segs=12, mat=ST, bevel=0)
        for sx in (-.9, 0, .9):
            e = H.skin(sx * C_[1], h.z - .02, 0, "back")
            with b.at(T(sx * C_[1], (h.y + e.y) / 2, h.z)):
                b.box((.045, abs(h.y - e.y) + .06, .06), mat=GN, bevel=.004)
        slit(b, H, q.slit_z, .17)
        # fire wall: under her chest and in front of her knees; the pump sits before it
        rows = [[(-x, y, z), (0, y, z), (x, y, z)] for x, y, z in q.firewall]
        wall(b, rows, (0, 1, .3))
        warn(b, q, 180, H.z0 + .30, .30)
        eyes_up(b, q, [(.20, H.z1 - .10, "back")])
        for sx in (-1, 1):                                           # exhaust duct, lagged and clamped, from the keel to the nozzle
            pts = [H.f(sx * a, z, .035) for a, z in q.duct]
            b.tube(bezier(pts, 4), .046, segs=9, mat=GN)
            b.pieces[-1]["smooth"] = 80
            for a, z in q.duct[1:-1]:
                p = H.f(sx * a, z, .035)
                with b.at(H.at(sx * a, z, .035)):
                    b.box((.030, .12, .100), mat=BR, bevel=.003)
        z = C_[0] - C_[2] - .12
        rung(b, H.skin(0, z, H.t, "back"), Y)
        q.steps.append((Y, F @ H.skin(0, z, H.t, "back")))
    with b.bone("canopy"), b.at(F):
        H.leaf(b, C_)
        rail(b, H.skin(-.10, C_[0] - C_[2] + .13, H.t * 1.5, "back"), H.skin(.10, C_[0] - C_[2] + .13, H.t * 1.5, "back"), Y)
        pts = [H.skin(x, C_[0] + C_[2] - .15, H.t * 1.5 + .005, "back") for x in linspace(-.13, .13, 5)], [H.skin(x, C_[0] + C_[2] - .22, H.t * 1.5 + .005, "back") for x in linspace(-.13, .13, 5)]
        Slab(b, net(pts), us=5, vs=2, t=.012, mat="daylight", out=Y)       # deck prism: daylight on the gauges
    c = F @ V(q.pump)
    with b.at(T(*c) @ F.to_3x3().to_4x4()):
        drive(b, q, (0, 0, 0), .40, .34, .20)
    with b.bone("spine_upper"):
        marks_on(b, q, "F 07", -84, q.num_z, .17)
        for sx in (-1, 1):
            for n, r, ln in q.nozzles:
                p, d = q.sp.thrusters[n + "_L"]
                nozzle(b, (p[0] * sx, p[1], p[2]), (d[0] * sx, d[1], d[2]), r, ln)
        periscope(b, mk["eye"], q.p("head") + V((0, -.10, .16)), q.peri_z)
    with b.bone("pelvis"):
        p = q.p("thigh.L") + V((.02, .27 if q.key == "B" else .24, .02))
        rung(b, p, Y)
        q.steps.append((Y, p))
    tails(b, q, *q.tail)


def seat_extra(b, q):
    """Bastion A: the cabin is a cell of its own on rubber blocks, drive sets left and right of it like coal bunkers."""
    H = q.hull
    pack(b, q)
    with b.bone("spine_upper"):
        x, y0, y1, z0, z1 = q.cell
        for sx in (-1, 1):
            wall(b, [[(sx * x, y0, z), (sx * x, lerp(y0, y1, .5), z), (sx * x, y1, z)] for z in (z1, lerp(z0, z1, .5), z0)], (-sx, 0, 0), t=.03, mat="ivory2", us=5)
            for z in (z0 + .15, z1 - .15):
                for y in (y0 + .10, y1 - .10):
                    b.cyl((sx * (x + .03), y, z), (sx * (x + .10), y, z), .05, segs=12, mat="rubber", bevel=0)
        wall(b, [[(-x, y1, z), (0, y1, z), (x, y1, z)] for z in (z1, lerp(z0, z1, .5), z0)], (0, -1, 0), t=.03, mat="ivory2")
        wall(b, [[(-x, y1, z1), (0, y1, z1 + .03), (x, y1, z1)], [(-x, y0 + .12, z1), (0, y0 + .12, z1 + .03), (x, y0 + .12, z1)]], (0, 0, -1), t=.03, mat="ivory2")
        wall(b, [[(-x, y1, q.floor), (0, y1, q.floor), (x, y1, q.floor)], [(-x, y0 + .05, q.floor), (0, y0 + .05, q.floor), (x, y0 + .05, q.floor)]], (0, 0, 1), t=.03, mat=GN)
        marks_on(b, q, "B 09", -58, q.num_z, .26)
        warn(b, q, 0, H.z0 + .10, .8)
        eyes_up(b, q, [(.70, H.z1 - .22, "back"), (.62, H.z1 - .22, "front")])
        for z in q.hull_steps:
            p = H.skin(.45, z, H.t)
            rung(b, p, -Y, w=.30)
            q.steps.append((-Y, p))
        periscope(b, q.mk["eye"], q.p("head") + V((0, -.14, .42)), q.peri_z, r=.034)
        lamp(b, (.30, -.10, z1 - .06))
        for sx in (-1, 1):
            c = H.f(sx * 45, H.z1 - .14, H.t)
            n = H.normal(sx * 45, H.z1 - .14)
            b.cyl(c, c + n * .05, .06, segs=12, mat=GN, bevel=0)
            b.cyl(c + n * .06, c + n * .09, .10, .06, segs=16, mat=BR, bevel=0)
    for sx in (-1, 1):
        drive(b, q, (sx * (x + .28), .02, 6.25), .34, .95, .40)
    pelvis_steps(b, q)
    cape_back(b, q, -.55, 1.05, 7.04, 1.9, 1.24, 1.75, .45, left=True, folds=8)


def thick_shield(b):
    """Bastion B: a wall one walks behind. Three thick slabs on a beam frame, so that one can be changed after a fight. Same socket as today."""
    from aegis import emblems as E
    with b.bone("root"), b.at(Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))):
        yf, th = -.24, .20
        for o in ([(-.80, .34), (-1.06, .50), (-1.06, 1.06), (-.74, 1.34), (.74, 1.34), (1.06, 1.06), (1.06, .50), (.80, .34), (.42, .34), (.34, .22), (-.34, .22), (-.42, .34)],
                  [(-1.10, -2.50), (-1.10, .30), (-.84, .30), (-.46, .30), (-.38, .18), (.38, .18), (.46, .30), (.84, .30), (1.10, .30), (1.10, -2.50)],
                  [(-1.10, -2.55), (-.96, -3.85), (-.60, -4.45), (.60, -4.45), (.96, -3.85), (1.10, -2.55)]):
            with b.at(T(0, yf, 0) @ R("X", 90)):
                b.prism(o, th, mat=IV, bevel=.045)
            n = len(o)
            c = sum((V((x, 0, z)) for x, z in o), V()) / n
            ms = []
            for (x0, z0), (x1, z1) in zip(o, o[1:] + o[:1]):
                L = math.hypot(x1 - x0, z1 - z0)
                for f in linspace(.5 / max(1, round(L / .26)), 1 - .5 / max(1, round(L / .26)), max(1, round(L / .26))) if L > .4 else []:
                    p = V((lerp(x0, x1, f), 0, lerp(z0, z1, f)))
                    p = p + (c - p).normalized() * .12
                    ms.append(aim((p.x, yf - th, p.z), (p.x, -9, p.z)))
            heads(b, ms, .030, GN, True)
        proj = lambda z0: (lambda px, py: (V((px, yf - th, z0 + py)), V((0, -1, 0))))
        E.relief(b, E.eagle(), proj(-.95), 1.25, .030, bevel=.003)
        E.stamp(b, E.crown(), None, .36, .024, project=proj(-.10), bevel=.003)
        for x in (-.86, .86):                                                # beam frame and the brace to the ground
            b.cyl((x, yf + .07, 1.05), (x, yf + .07, -4.0), .075, segs=8, mat=GN, bevel=0)
        for z in (.85, -.35, -1.5, -2.9, -3.8):
            with b.at(T(0, yf + .08, z)):
                b.box((1.9, .16, .14), mat=GN, bevel=.006)
        for s in (-1, 1):
            b.cyl((s * .84, yf + .10, -2.9), (0, yf + .10, -1.5), .05, segs=8, mat=GN, bevel=0)
            with b.at(T(s * .38, yf - .06, -4.55)):
                b.box((.50, .30, .32), mat=ST, bevel=.02, taper=(1, 1))
            with b.at(T(s * 1.13, yf - .05, -1.1)):
                b.box((.07, .22, 2.3), mat=BR, bevel=.006)
        with b.at(T(0, -.06, -.05)):
            b.box((.66, .24, .86), mat=GN, bevel=.009)
        c, d = V((.25, .33, -1.09)), V((.33, .91, -.24)).normalized()
        b.cyl(c - d * .40, c + d * .36, .085, segs=12, mat=LT, bevel=0)
        with b.at(T(.12, .04, -1.18)):
            b.box((.34, .30, .30), mat=GN, bevel=.009)


def pelvis_steps(b, q):
    with b.bone("pelvis"):
        for z, y in q.hip_steps:
            p = V((q.p("thigh.L").x, y, z))
            rung(b, p, -Y, w=.30)
            q.steps.append((-Y, p))


def barrel_extra(b, q):
    """Bastion B: the finished cockpit as it is, in a hull like a locomotive boiler."""
    H = q.hull
    with b.bone("spine_upper"):
        marks_on(b, q, "B 09", -90, q.num_z, .34)
        warn(b, q, 0, H.z0 + .24, .9)
        eyes_up(b, q, [(.80, H.z1 - .30, "back"), (.80, H.z1 - .30, "front")])
        for z in q.hull_steps:
            p = H.skin(.45, z, H.t)
            rung(b, p, -Y, w=.30)
            q.steps.append((-Y, p))
        for sx in (-1, 1):
            for n, r, ln in q.nozzles:
                p, d = q.sp.thrusters[n + "_L"]
                nozzle(b, (p[0] * sx, p[1], p[2]), (d[0] * sx, d[1], d[2]), r, ln)
            m = H.at(sx * 142, 6.35, H.t * 2)
            louvre(b, m, .44, .52, 6)
            c = H.f(sx * 40, H.z1 - .22, H.t)
            n = H.normal(sx * 40, H.z1 - .22)
            b.cyl(c, c + n * .05, .07, segs=12, mat=GN, bevel=0)
            b.cyl(c + n * .06, c + n * .09, .11, .07, segs=16, mat=BR, bevel=0)
    pelvis_steps(b, q)
    with b.bone("spine_upper"):
        for a, z in ((40, 7.16), (-40, 7.16), (47, 5.72)):                   # bull's-eye lamps on brackets
            c, n = H.f(a, z, .17), H.normal(a, z)
            bullseye(b, c, (n.x * .5, -1, -.12), .085, arm=-n * .17 - Z * .05)
        with b.at(H.at(-90, 5.96, H.t + .15)):                               # tool box: spare pins, grease, a bar for the worm gear
            b.box((.72, .44, .28), mat=IV, bevel=.010)
            with b.at(T(0, .235, .0)):
                b.box((.76, .05, .32), mat=GN, bevel=.006)
            for x in (-.22, .22):
                with b.at(T(x, .14, .15)):
                    b.box((.05, .14, .03), mat=BR, bevel=.003)
        rail(b, H.f(-90, 6.24, H.t) + Y * .30, H.f(-90, 6.24, H.t) - Y * .30, -X)
        for sx in (-1, 1):                                                   # towing and lashing rings on the lower edge
            eye(b, H.f(sx * 24, 5.34, H.t), (0, -1, -.2), r=.075)
    with b.bone("hatch"):
        c = H.skin(0, 6.72, H.t * 1.5 + .05)                                 # hand wheel of the door bolts
        b.cyl(c + Y * .06, c - Y * .03, .030, segs=10, mat=GN, bevel=0)
        b.tube([c + V((.15 * math.cos(a), -.02, .15 * math.sin(a))) for a in linspace(0, math.tau, 21)], .014, segs=7, mat=BR)
        b.pieces[-1]["smooth"] = 80
        for a in (.5, 2.6, 4.7):
            b.cyl(c - Y * .02, c + V((.15 * math.cos(a), -.02, .15 * math.sin(a))), .010, segs=6, mat=BR, bevel=0)
    with b.bone("hatch"):                                                    # armoured flap over the sight slit, held open by a stay
        p0 = [H.skin(x, q.slit + .085, H.t * 1.5 + .05) for x in (-.27, 0, .27)]
        p1 = [p + V((0, -.17, .07)) for p in p0]
        Slab(b, net([p0, p1]), us=3, vs=2, t=.028, out=(0, 0, 1), bevel=.008)
        hinge(b, p0[0] + Z * .01, p0[2] + Z * .01, (0, -1, 0), r=.018)
    cape_back(b, q, -.60, 1.10, 7.50, 1.9, 1.72, 2.10, .45, left=True, folds=8)


# ------------------------------------------------------------------ numbers
def shifted(secs, dz, dy):
    return [(z + dz, rx, a + dy, c + dy) for z, rx, a, c in secs]


FALKE_SECS = [(4.16, .30, -.18, .56), (4.35, .37, -.28, .68), (4.58, .41, -.42, .64), (4.82, .45, -.62, .52), (5.02, .50, -.74, .45), (5.18, .51, -.76, .41), (5.36, .49, -.70, .35), (5.55, .44, -.63, .27), (5.74, .35, -.55, .15), (5.86, .23, -.44, .02)]


def design(id):
    base = dict(reach=0, brow=.05, collar=1.0, peri_z=0, tabard=True, roof=False, links=[], hoses=[], steps=[], canopy=None, skip=(), slit=None, slit_w=.2, glass="daylight", ladder=True, yoke=False, skirt_front=True, side_x=.5, hose_s=1)
    if id == "klinge_A":
        sp = replace(K_, hip=(.30, 0, 2.50), knee_z=1.48, ankle_z=.34, toe_y=-.38, stance=.40, pelvis_z=2.56, waist_z=2.70, chest_z=2.78, neck_z=4.15, head_z=4.19, crown_z=4.68,
                     shoulder=(.73, .0, 3.80), clav_x=.36, elbow_z=3.14, wrist_z=2.56, hand_z=2.14, core=(0, -.60, 3.58), hatch=(0, -.52, 4.05),
                     thrusters={"thruster_back_L": ((.24, .50, 3.06), (.20, .55, -1)), "thruster_hip_L": ((.44, .24, 2.62), (.35, .45, -1))})
        d = dict(sp=sp, s=1.0, sa=1.0, h=1.0, fat=(.98, 1), flare=1.05, boxy=2.5, slot=.55, sole=(.165, .30, .62), beam=.045, hipram=(.30, .46, 2.68), skirt=.30, ring_r=.265, ring_y=-.07, waist=ring_waist,
                 hull=Hull([(2.76, .35, -.36, .22), (2.92, .39, -.44, .27), (3.20, .41, -.48, .30), (3.50, .47, -.53, .33), (3.72, .53, -.56, .34), (3.88, .52, -.55, .34), (4.01, .48, -.48, .36), (4.09, .43, -.42, .345), (4.15, .365, -.365, .315)], n=3.0),
                 door=(3.53, .30, .45, "front"), courses=[2.76, 3.08, 3.53, 3.98, 4.15], breaks=(-60, 60, 180, 300), pitch_r=.10, hinge_at=(0, -.53, 4.045), core_at=(0, 0, 3.57), gem=(.20, .36), lamp_deep=.11,
                 pack=(.34, 3.00, 3.94, .22), nozzles=(("thruster_back", .105, .22), ("thruster_hip", .06, .13)), head=Hull([(4.185, .290, -.335, .285), (4.25, .298, -.355, .295), (4.34, .298, -.350, .305), (4.44, .278, -.305, .298), (4.53, .225, -.225, .262), (4.595, .135, -.125, .175), (4.62, .02, .0, .04)], n=2.3),
                 visor=(4.238, 4.296), muzzle=.15, brow=.10, collar=.34, glass="glow", neck_r=.320, plume=.95, sweep=1.0, pauldron=(1.0, .98, .34), pauldron_arc=(-32, 212), lames=3, grip=.036, rung0=.52, sill=3.08, seat_z=2.915, floor=2.79,
                 root=(.33, .05, 3.30), kite=("half", T(0, .02, 2.68)), fit=fit_half, extra=half_extra, fire=.235, sh_z=4.10, num_z=3.34, reach=.09, hull_step=(.25, 2.80), wear=.5)
    elif id == "klinge_B":
        sp = replace(K_, hip=(.50, .02, 2.52), knee_z=1.44, ankle_z=.40, toe_y=-.16, stance=.60, pelvis_z=2.56, waist_z=2.82, chest_z=2.90, neck_z=4.29, head_z=4.32, crown_z=4.60,
                     shoulder=(1.0, .0, 3.66), clav_x=.56, elbow_z=2.92, wrist_z=2.28, hand_z=1.84, core=(0, -.62, 3.40), hatch=(0, -.60, 3.88),
                     thrusters={"thruster_back_L": ((.27, .58, 3.08), (.20, .55, -1)), "thruster_hip_L": ((.60, .30, 2.70), (.35, .45, -1))})
        d = dict(sp=sp, s=1.04, sa=1.16, h=1.0, thick=1.5, open=1, claws="blade", claw_len=1.0, bilge=2, hose_x=.40, fat=(.95, 1.0), flare=1.05, boxy=2.6, slot=.60, sole=(.185, .32, .62), beam=.125, hipram=(.50, .55, 2.74), skirt=.24, ring_r=.47, ring_y=-.06, waist=gimbal, yoke=True, skirt_front=False, tabard=False,
                 hull=Hull([(2.44, .27, -.31, .17), (2.56, .32, -.38, .23), (2.70, .40, -.47, .34), (2.82, .445, -.505, .385), (3.06, .50, -.56, .41), (3.36, .58, -.62, .43), (3.66, .62, -.64, .43), (3.90, .58, -.56, .41), (4.10, .47, -.45, .34), (4.24, .31, -.39, .18), (4.29, .22, -.34, .07)], n=2.5, t=.026),
                 door=(3.43, .31, .40, "front"), courses=[2.44, 2.74, 3.03, 3.43, 3.83, 4.29], breaks=(-60, 60, 180, 300), pitch_r=.10, hinge_at=(0, -.67, 3.895), core_at=(0, 0, 3.41), gem=(.21, .37), lamp_deep=.11,
                 pack=(.36, 3.02, 3.86, .22), nozzles=(("thruster_back", .12, .25), ("thruster_hip", .06, .13)), head=Hull([(4.325, .135, -.30, -.02), (4.37, .150, -.325, .0), (4.43, .150, -.325, .0), (4.49, .115, -.27, -.03), (4.53, .03, -.17, -.12)], n=2.8), peri_z=4.265, brow=.03, collar=.45, moved={"neck": ((0, -.14, 4.29), (0, -.14, 4.33)), "head": ((0, -.14, 4.33), (0, -.14, 4.60))},
                 visor=(4.385, 4.420), muzzle=.02, neck_r=.150, plume=.80, sweep=1.6, glass="glow", pauldron=(1.12, 1.10, .40), pauldron_arc=(-36, 206), lames=1, grip=.036, rung0=.58, sill=3.03, seat_z=2.63, floor=2.49,
                 root=(.36, .05, 3.0), kite=("half", T(0, .02, 2.40)), fit=fit_half, extra=half_extra, fire=.235, sh_z=3.80, num_z=3.30, hull_step=(.22, 2.69), reach=.18, slit_z=3.995, wear=.5)
    elif id in ("falke_A", "falke_B"):
        A = id == "falke_A"
        F0 = Matrix.Identity(4) if A else T(0, -.05, 5.60) @ R("X", 30)
        dz, dy = (0, 0) if A else (-5.015, -.105)
        H = Hull(shifted(FALKE_SECS if A else [(3.90, .31, -.14, .66), (4.20, .39, -.26, .79), (4.55, .42, -.42, .68)] + FALKE_SECS[3:8] + [(5.74, .41, -.64, .20), (5.86, .34, -.57, .10), (5.95, .24, -.48, .0)], dz, dy), n=2.7, frame=F0)
        W3 = lambda p: F0 @ V((p[0], p[1] + dy, p[2] + dz))
        nk = W3((0, -.21, 5.86)) if A else W3((0, -.27, 5.93))
        up = V((0, -.10, .12))
        if A:
            sp = replace(F_, hip=(.33, .10, 3.92), knee_z=2.44, ankle_z=.54, toe_y=-.44, stance=.48, pelvis_z=3.98, waist_z=4.08, chest_z=4.18, neck_z=5.86, head_z=5.98, crown_z=6.45, shoulder=(.75, -.10, 5.32), clav_x=.36,
                         elbow_z=4.48, wrist_z=3.68, hand_z=3.10, core=(0, -.80, 4.99), hatch=(0, -.80, 5.32), thrusters={"thruster_back_L": ((.36, .60, 4.50), (.22, .55, -1)), "thruster_shoulder_L": ((.44, .36, 5.46), (.35, .60, -1))})
        else:
            sp = replace(F_, hip=(.40, .42, 4.60), knee_z=3.05, ankle_z=1.50, toe_y=-.44, stance=.56, pelvis_z=4.65, waist_z=4.77, chest_z=4.89, neck_z=5.80, head_z=5.92, crown_z=6.40, shoulder=(.78, -.26, 5.82), clav_x=.36,
                         elbow_z=4.96, wrist_z=4.14, hand_z=3.56, core=(0, -.90, 4.99), hatch=(0, -.8, 5.3), thrusters={"thruster_back_L": ((.36, .66, 5.19), (.22, .75, -.8)), "thruster_shoulder_L": ((.44, .20, 6.10), (.35, .60, -1))})
        hd = [(.10, .145, -.20, .15), (.18, .18, -.25, .19), (.30, .195, -.26, .23), (.42, .175, -.20, .24), (.53, .11, -.11, .18), (.585, .02, -.02, .05)]
        if not A:                                                            # a small sight head close on the nose: her own head is inside
            hd = [(z * .62, rx * .74, a * .80, c * .70) for z, rx, a, c in hd]
        moved = {"neck": (nk, nk + V((0, 0, .11))), "head": (nk + V((0, 0, .11)), nk + V((0, 0, .59)))}
        if not A:
            Hp, Kn, An, To = V((.40, .42, 4.60)), V((.50, -.30, 3.50)), V((.54, .54, 1.72)), V((.58, -.08, .20))
            moved.update({"thigh.L": (Hp, Kn), "shin.L": (Kn, An), "foot.L": (An, To), "toe.L": (To, To + V((0, -.4, -.05)))})
        d = dict(sp=sp, s=1.05 if A else 1.0, sa=1.05, h=1.0, fat=(.92, 1.0), flare=.95, boxy=2.4, slot=.62, sole=(.145, .30, .62), beam=.045, hipram=(.33, .62, 3.98) if A else (.40, .93, 4.57), skirt=.44 if A else .26, ring_r=.255, ring_y=.19 + dy, waist=ring_waist,
                 hull=H, door=(4.98 + dz, .205, .27, "front"), canopy=(5.17 + dz, .30, .46, "back"), courses=[z + dz for z in (4.16 if A else 3.90, 4.71, 5.25, 5.63, 5.86 if A else 5.95)], breaks=(), pitch_r=.11, hinge_at=W3((0, -.80, 5.32)), canopy_at=W3((0, .30, 5.71)),
                 core_at=(0, 0, 4.985 + dz), gem=(.18, .34), peri_z=5.805 if A else nk.z - .02, brow=.08 if A else .05, collar=.5, lamp_deep=.15, pack=None, nozzles=(("thruster_back", .125, .30), ("thruster_shoulder", .085, .20)), head=Hull([(nk.z + z, rx, nk.y + a, nk.y + c) for z, rx, a, c in hd], n=2.2),
                 visor=(nk.z + .285, nk.z + .328) if A else (nk.z + .165, nk.z + .200), muzzle=.14 if A else .08, neck_r=.145 if A else .118, plume=.95 if A else .75, sweep=1.1 if A else 1.5, glass="glow", roof=not A, open=0 if A else 1, thick=1 if A else 1.25, bilge=0 if A else 1, hose_x=.36, pauldron=(.86, .92, .25) if A else (.74, .86, .24), pauldron_arc=(-25, 205), lames=3 if A else 1, grip=.050, rung0=.62, sill=4.71, arm_seat=.60, seat_out=.035, seat_z=(4.43 if A else 4.38) + dz, floor=0,
                 root=(.33, -.02, 4.80) if A else tuple(W3((.33, -.02, 4.80))), kite=("ride", T(0, .10, 4.05)) if A else ("prone", T(0, -.055, 5.60 - .965)), fit=fit_ride, extra=ride_extra, num_z=4.56 + dz, slit_z=5.50 + dz,
                 firewall=[(x, y + dy, z + dz) for x, y, z in ((.22, -.50, 4.86), (.26, -.26, 4.72), (.26, -.20, 4.46), (.24, -.12, 4.24))], pump=(0, -.36 + dy, 4.56 + dz), duct=[(a, z + dz) for a, z in ((38, 4.50), (64, 4.50), (90, 4.52), (118, 4.54), (138, 4.55))],
                 tail=(.16, .52, 4.02, 1.0) if A else (.14, .90, 4.62, 1.6), moved=moved, wear=.5, wing=((.50, .26, 5.52), (1.66, .56, 4.72), 3, .20) if A else ((.50, .16, 6.06), (1.95, .90, 5.05), 4, .23))
    elif id == "bastion_A":
        sp = replace(B_, hip=(.74, 0, 4.42), knee_z=2.74, ankle_z=.70, toe_y=-.80, stance=1.04, pelvis_z=4.62, waist_z=4.94, chest_z=5.10, neck_z=7.24, head_z=7.34, crown_z=8.20, shoulder=(1.56, .02, 6.76), clav_x=.80,
                     elbow_z=5.46, wrist_z=4.40, hand_z=3.46, core=(0, -1.06, 6.26), hatch=(0, -1.0, 7.02), thrusters={"thruster_back_L": ((.72, 1.02, 5.50), (.28, .55, -1)), "thruster_chest_L": ((.86, -.62, 5.50), (.22, -.30, -1))})
        d = dict(sp=sp, s=2.0, sa=1.9, h=1.7, fat=(1, 1), flare=1.16, boxy=3.6, slot=.45, sole=(.19, .27, .56), beam=.09, hipram=(.74, .94, 4.80), skirt=.30, ring_r=.60, ring_y=-.04, waist=ring_waist,
                 hull=Hull([(5.10, .74, -.66, .58), (5.45, .80, -.77, .66), (5.80, .86, -.88, .74), (6.20, 1.0, -.97, .82), (6.60, 1.08, -1.0, .84), (6.90, 1.07, -.94, .84), (7.08, .94, -.78, .76), (7.20, .70, -.56, .60), (7.24, .55, -.45, .50)], n=3.6, t=.032),
                 door=(6.39, .47, .50, "front"), courses=[5.10, 5.50, 5.89, 6.39, 6.89, 7.24], breaks=(-55, 55, 125, 235, 305), pitch_r=.13, hinge_at=(0, -1.00, 6.99), core_at=(0, 0, 6.27), gem=(.34, .52), peri_z=7.17, brow=.14, collar=.55, lamp_deep=.16, slit=6.735, slit_w=.22,
                 pack=(.60, 5.60, 6.86, .30), nozzles=(("thruster_back", .21, .42), ("thruster_chest", .13, .24)), head=Hull([(7.36, .25, -.34, .25), (7.50, .31, -.42, .32), (7.70, .345, -.44, .38), (7.88, .34, -.41, .39), (8.03, .29, -.32, .34), (8.15, .16, -.16, .20), (8.18, .03, -.02, .05)], n=2.8),
                 visor=(7.72, 7.80), muzzle=.20, neck_r=.30, plume=1.7, sweep=1.0, glass="glow", pauldron=(1.0, 1.0, .30), pauldron_arc=(-30, 210), lames=3, grip=.105, rung0=.62, sill=5.89, arm_seat=.66, seat_z=5.62, floor=5.37, cell=(.54, -.66, .46, 5.36, 7.06),
                 root=(.42, .02, 6.02), kite=("seat", T(0, .12, 5.24)), fit=fit_seat, extra=seat_extra, num_z=5.64, hull_steps=(5.16, 5.46, 5.76), hip_steps=((3.97, -.76), (4.28, -.74), (4.58, -.66), (4.86, -.60)), wear=.5)
    elif id == "bastion_B":
        sp = replace(B_, hip=(1.06, .06, 4.44), knee_z=2.82, ankle_z=.84, toe_y=-.34, stance=1.36, pelvis_z=4.64, waist_z=4.96, chest_z=5.12, neck_z=7.80, head_z=7.86, crown_z=8.24, shoulder=(1.84, .05, 6.96), clav_x=1.2,
                     elbow_z=5.62, wrist_z=4.52, hand_z=3.56, core=(0, -1.72, 5.95), hatch=(0, -1.72, 7.33), thrusters={"thruster_back_L": ((.72, 1.42, 5.62), (.28, .55, -1)), "thruster_chest_L": ((.98, -1.14, 5.34), (.22, -.30, -1))})
        d = dict(sp=sp, s=2.1, sa=2.0, h=1.8, thick=1.9, open=1, facet=True, slabs=True, claws="hoof", claw_len=1.0, bilge=1, hose_x=1.05, low_core=5.955, arm_seat=.72, seat_a=45, fat=(1.28, 1.16), flare=1.16, boxy=3.8, slot=.40, sole=(.195, .29, .60), beam=.10, hipram=(1.06, 1.06, 4.84), skirt=.22, ring_r=.74, ring_y=-.07, waist=ring_waist, skirt_front=False, tabard=True, roof=True,
                 hull=Hull([(5.10, .96, -1.36, 1.20), (5.55, 1.20, -1.58, 1.42), (6.36, 1.27, -1.68, 1.48), (7.26, 1.25, -1.62, 1.46), (7.74, .88, -1.18, 1.10), (7.80, .84, -1.12, 1.06)], t=.05, cut=.44),
                 door=(6.81, .47, .45, "front"), courses=[5.10, 5.55, 6.36, 7.26, 7.74], breaks=[x * s for s in (1,) for x in (-29.25, 29.25, 60.75, 119.25, 150.75, 209.25, 240.75, 299.25, 330.75)], pitch_r=.15, hinge_at=(0, -1.76, 7.34), core_at=(0, 0, 6.6), gem=(.35, .53), brow=.03, collar=.5, lamp_deep=.12, slit=7.06, slit_w=.20,
                 moved={"neck": ((0, -.34, 7.80), (0, -.34, 7.86)), "head": ((0, -.34, 7.86), (0, -.34, 8.24))},
                 pack=None, nozzles=(("thruster_back", .23, .46), ("thruster_chest", .14, .26)), head=Hull([(7.87, .25, -.66, -.06), (7.95, .285, -.69, -.03), (8.07, .28, -.67, -.04), (8.17, .20, -.56, -.12), (8.22, .04, -.38, -.28)], n=3.2),
                 visor=(7.97, 8.03), muzzle=.02, neck_r=.27, plume=1.5, sweep=1.5, glass="glow", pauldron=(1.0, 1.05, .24), pauldron_arc=(-20, 200), lames=2, grip=.105, rung0=.72, sill=6.36, seat_z=5.96, floor=5.35,
                 root=None, kite=("seat", T(0, .10, 5.35)), fit=None, extra=barrel_extra, num_z=6.80, hull_steps=(5.30, 5.60, 5.90, 6.20), reach=.16, hip_steps=((4.06, -.86), (4.36, -.84), (4.66, -.80), (4.96, -.72)), wear=.5)
    base.update(d)
    q = Mech(id, **base)
    return q


K_, F_, B_ = RIG.KLINGE, RIG.FALKE, RIG.BASTION


# ------------------------------------------------------------------ assembly
def right(b, fn):
    with b.mirrored():
        fn()
    for p in b.pieces:
        p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")


def build(q):
    """All parts of a mech as Builds per slot, plus `fit` (what she touches) and the joints list."""
    RP_obs, q.mk = RP.kite(q.kite[0], q.kite[1], q.id)
    q.pilot = RP_obs
    out = {}
    def part(name, fn, mir=False):
        b = Build(f"{q.id}_{name}", rivet_segs=5)
        right(b, lambda: fn(b)) if mir else fn(b)
        out[name] = b
    lg = claw_leg if "foot.L" in q.moved else leg
    def torso_(b):
        torso(b, q)
        pelvis(b, q)
        if getattr(q, "slit_z", None) and q.cls == "klinge":
            with b.bone("spine_upper"):
                slit(b, q.hull, q.slit_z, .17)
                periscope(b, q.mk["eye"] + Z * .075, q.p("head") + V((0, -.08, .12)), q.peri_z)
    part("torso", torso_)
    part("helm", lambda b: helm(b, q))
    def sh(b, left):
        with b.bone("shoulder.L"):
            shoulder(b, q, left)
            if q.wing and not q.bare:
                wings(b, q)
    links0 = None
    for side, mir in (("l", False), ("r", True)):
        keep = (len(q.links), len(q.hoses), len(q.steps))
        part(f"{side}_shoulder", lambda b: sh(b, not mir), mir)
        part(f"{side}_arm", lambda b: arm(b, q, not mir), mir)
        def lgf(b):
            lg(b, q, not mir)
            if not q.bare:
                with b.bone("shin.L"):
                    seat_(b, q, "r_leg" if mir else "l_leg")
        part(f"{side}_leg", lgf, mir)
        if mir:                                                      # the same rams on the right
            for L_, n in ((q.links, keep[0]), (q.hoses, keep[1])):
                del L_[n:]
    m_ = lambda s: s.replace(".L", ".R").replace("_L", "_R")
    mv = lambda p: V((-p.x, p.y, p.z))
    q.links = [(n, a, V(p), c, V(r), rr) for n, a, p, c, r, rr in q.links]
    q.links += [(n + "'", m_(a), mv(p), m_(c), mv(r), rr) for n, a, p, c, r, rr in q.links if not n.startswith("lean")]
    q.hoses += [(m_(a), mv(V(p)), m_(c), mv(V(r)), rr, sg) for a, p, c, r, rr, sg in q.hoses]
    if q.fit:
        b = Build(f"{q.id}_fit", rivet_segs=5)
        with b.bone("spine_upper"):
            q.fit(b, q, q.mk)
        out["fit"] = b
    return out


from realmech import seat as seat_  # noqa: E402


def make_rig(q):
    arm_ = bpy.data.armatures.new(q.id + "_rig")
    ob = bpy.data.objects.new(q.id + "_rig", arm_)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, p, r) in q.table.items():
        e = arm_.edit_bones.new(n)
        e.head, e.tail = h, t
        e.align_roll(r)
    for n, (h, t, p, r) in q.table.items():
        if p:
            arm_.edit_bones[n].parent = arm_.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
    return ob


def turn(rig, t):
    """Turns about the model axes in Godot's order, as MechModel.gd does."""
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
    for n, (ex, ey, ez) in t.items():
        pb = rig.pose.bones.get(n)
        if pb is None:
            continue
        r = (R("Z", ey) @ R("X", ex) @ R("Y", -ez)).to_quaternion()
        g = pb.bone.matrix_local.to_quaternion()
        pb.rotation_quaternion = g.inverted() @ r @ g
    bpy.context.view_layer.update()


STAND = {"upper_arm.L": (0, 0, -26), "upper_arm.R": (0, 0, 26), "forearm.L": (-14, 0, 0), "forearm.R": (-14, 0, 0)}
HAMMER = {"upper_arm.R": (10, 0, 26), "forearm.R": (-66, 0, 20), "hand.R": (20, 0, 0), "socket_weapon_R": (39.5, -122.4, -127.5)}


def stand_of(cls):
    return {**STAND, **(HAMMER if cls == "bastion" else {})}


def poses(cls):
    """The poses of MechModel.animate() at their extremes."""
    st = stand_of(cls)
    P = {"stand": st}
    for n, sw in (("stride", 1), ("stride'", -1)):
        a = 38
        P[n] = {"thigh.L": (-a * sw, 0, 0), "thigh.R": (a * sw, 0, 0), "shin.L": (8, 0, 0), "shin.R": (8, 0, 0), "upper_arm.L": (a * .8 * sw, 0, -20), "upper_arm.R": (-a * .8 * sw, 0, 20), "forearm.L": (-44, 0, 0), "forearm.R": (-44, 0, 0), "spine_upper": (15, 9.5 * sw, 0)}
        if cls == "bastion":
            P[n].update({k: st[k] for k in ("upper_arm.R", "forearm.R")})
    P["knee"] = {**st, "shin.L": (50, 0, 0), "thigh.L": (-20, 0, 0)}
    P["land"] = {"thigh.L": (-35, 0, 0), "thigh.R": (-35, 0, 0), "shin.L": (60, 0, 0), "shin.R": (60, 0, 0), "spine_upper": (18, 0, 0), "upper_arm.L": (-20, 0, -4), "upper_arm.R": (-20, 0, 4)}
    P["launch"] = {"thigh.L": (-8, 0, 0), "thigh.R": (-8, 0, 0), "shin.L": (20, 0, 0), "shin.R": (20, 0, 0), "spine_upper": (12, 0, 0), "upper_arm.L": (30, 0, -14), "upper_arm.R": (30, 0, 14)}
    P["glide"] = {"spine_upper": (40, 0, 0), "thigh.L": (12, 0, 0), "thigh.R": (14, 0, 0), "shin.L": (18, 0, 0), "shin.R": (22, 0, 0), "upper_arm.L": (-12, 0, 18), "upper_arm.R": (-12, 0, -18), "forearm.L": (-8, 0, 0), "forearm.R": (-8, 0, 0)}
    P["boost"] = {"spine_lower": (14, 0, 0), "spine_upper": (48, 0, 0), "head": (-42, 0, 0), "thigh.L": (22, 0, 0), "thigh.R": (22, 0, 0), "shin.L": (10, 0, 0), "shin.R": (10, 0, 0), "upper_arm.L": (52, 0, -10), "upper_arm.R": (52, 0, 10), "forearm.L": (-6, 0, 0), "forearm.R": (-6, 0, 0)}
    for n, x, y, f, sp in (("light wind", -70, 0, -30, (0, -16, 0)), ("light strike", 35, 0, -10, (4, 20, 0)), ("heavy wind", -125, -10, -30, (0, -24, 0)), ("heavy strike", 45, -10, -10, (10, 30, 0))):
        P[n] = {**st, "upper_arm.R": (x, y, 22), "forearm.R": (f, 0, 0), "spine_upper": sp}
        P[n].pop("hand.R", None), P[n].pop("socket_weapon_R", None)
    if cls == "bastion":
        P["block"] = {**st, "upper_arm.L": (-72, 0, -10), "forearm.L": (-50, 0, 0)}
    return P


def joint_at(rig, bone, p):
    pb = rig.pose.bones[bone]
    return pb.matrix @ pb.bone.matrix_local.inverted() @ V(p)


def strokes(q, rig):
    """Length of every ram over all poses."""
    out = {}
    for n, t in poses(q.cls).items():
        turn(rig, t)
        for l in q.links:
            out.setdefault(l[0], []).append((joint_at(rig, l[3], l[4]) - joint_at(rig, l[1], l[2])).length)
    return {k: (min(v), max(v)) for k, v in out.items()}


def drives(q, rig, st):
    """Rams and hoses between two bones, built in the posed machine."""
    b = Build(q.id + "_rams", rivet_segs=5)
    for n, a, p, c, r, rr in q.links:
        pa, pc = joint_at(rig, a, p), joint_at(rig, c, r)
        m = rig.pose.bones[a]
        ax = (m.matrix @ m.bone.matrix_local.inverted()).to_3x3() @ X
        ram(b, pa, pc, rr, ax, st[n][0])
        if q.open and n.startswith(("ankle", "hock")):
            spring(b, pa.lerp(pc, .42), pa.lerp(pc, .84), rr * 1.9)
    for a, p, c, r, rr, sg in q.hoses:
        hose(b, joint_at(rig, a, p), joint_at(rig, c, r), rr, sg)
    return b.to_object()


def place(q, builds, rig, turns, st, skip=(), at=Matrix.Identity(4), weapons=(), rams=True):
    """Objects of the posed mech, frozen."""
    turn(rig, turns)
    obs = {}
    for n, b in builds.items():
        if n in skip:
            continue
        ob = b.to_object()
        m = ob.modifiers.new("rig", "ARMATURE")
        m.object = rig
        obs[n] = ob
    if rams:
        obs["rams"] = drives(q, rig, st)
    mod = AK.importlib.import_module(q.cls)
    to_bone = R("X", -90)
    for w in weapons:
        b = Build("w_" + w)
        (thick_shield if w == "shield" and q.slabs else mod.ATTACHMENTS[w])(b)
        ob = b.to_object()
        ob.vertex_groups.clear()
        ob.matrix_world = rig.pose.bones[AK.WEAPONS[q.cls][w]].matrix @ to_bone
        obs["w_" + w] = ob
        if w == "winch":
            e = rig.pose.bones["socket_winch_L"].matrix @ V((.205, .475, -.105))
            for i in range(6):
                b = Build("w_chain")
                mod.ATTACHMENTS["chain_link" if i < 5 else "anchor"](b)
                ob = b.to_object()
                ob.vertex_groups.clear()
                ob.matrix_world = T(*(e - V((0, 0, .12 + .156 * i - (.06 if i == 5 else 0))))) @ R("Z", 90 * (i % 2))
                obs[f"w_chain{i}"] = ob
    bpy.context.view_layer.update()
    AK.freeze(list(obs.values()), at)
    dim()
    return obs


WEAPONS = {"klinge": ("sword", "scabbard"), "falke": ("spear", "winch"), "bastion": ("hammer", "shield")}


def cockpit(at):
    """The finished cockpit with the materials of its surface ids."""
    from aegis.palette import SURFACES
    names = {r[0]: n for n, r in SURFACES.items()}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "game/assets/models/characters/cockpit.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in new:
        if o.type != "MESH" or not any(m.type == "ARMATURE" for m in o.modifiers) or o.name.startswith("harness_open"):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        me.transform(at @ o.matrix_world)
        ca = me.color_attributes[0]
        n = len(ca.data)
        col = np.empty(n * 4, "f")
        ca.data.foreach_get("color", col)
        col = col.reshape(-1, 4)
        first = [p.loop_start if ca.domain == "CORNER" else me.loops[p.loop_start].vertex_index for p in me.polygons]
        ids = np.round(col[first, 2] * 255).astype(int)
        me.materials.clear()
        uniq = sorted(set(ids))
        for i in uniq:
            me.materials.append(M.get(names.get(int(i), "gun")))
        me.polygons.foreach_set("material_index", [uniq.index(i) for i in ids])
        ob = bpy.data.objects.new("cockpit_" + o.name, me)
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    for o in new:
        bpy.data.objects.remove(o)
    return out


# ------------------------------------------------------------------ checks
def tri_mid(obs, i):
    for o in obs:
        n = len(o.data.polygons)
        if i < n:
            return o.matrix_world @ o.data.polygons[i].center
        i -= n


def check(q, builds, rig):
    """Pilot space: crossings of Kite with every wall, free distance by region. Arms against the torso in all poses."""
    P = RP.points(q.pilot)
    body = RP.points(q.pilot, skip=("hair",))
    lo, hi = RP.room(q.id, P)
    F = q.hull.frame
    only = {n: builds[n] for n in ("torso", "helm", "l_shoulder", "r_shoulder")}
    turn(rig, {})
    whole = builds["torso"].pieces
    builds["torso"].pieces = [p for p in whole if not p.get("scope")]
    obs = place(q, only, rig, {}, {}, rams=False)
    builds["torso"].pieces = whole
    if q.id == "bastion_B":
        for i, o in enumerate(x for x in cockpit(q.kite[1]) if any(k in x.name for k in ("shell", "hatch", "floor", "console"))):
            obs[f"c{i}"] = o
    tree = RP.tree_of(obs.values())
    kt = RP.tree_of(q.pilot)
    solid = RP.tree_of([o for o in q.pilot if "hair" not in o.name])
    hit, hh = len(tree.overlap(solid)), len(tree.overlap(kt))
    if hit:
        cs = {}
        for i, _ in tree.overlap(solid):
            k = tuple(round(c, 2) for c in tri_mid(obs.values(), i))
            cs[k] = cs.get(k, 0) + 1
        print("   walls at", sorted(cs.items(), key=lambda r: -r[1])[:8])
    if hh > hit:
        c = np.mean([tuple(tri_mid(obs.values(), i)) for i, _ in tree.overlap(RP.tree_of([o for o in q.pilot if "hair" in o.name]))], axis=0)
        print("   hair touches around", np.round(c, 2))
    reg = {}
    idx = np.random.default_rng(1).permutation(len(body))[:9000]
    mk = q.mk
    for p in body[idx]:
        _, _, _, d = tree.find_nearest(V(p), .6)
        v = V(p)
        d = d if d is not None else .6
        z = (v - q.kite[1].translation).z
        w = F.inverted() @ v
        sh = mk["UpperChest"]
        key = "head" if (v - mk["Head"]).length < .30 and (v - mk["Head"]).dot(mk["Head"] - mk["Chest"]) > -.01 else "hands" if min((v - mk["LeftGrip"]).length, (v - mk["RightGrip"]).length) < .11 else \
            "feet" if min((v - mk["LeftSole"]).length, (v - mk["RightSole"]).length) < .20 else "elbows" if min((v - mk["LeftLowerArm"]).length, (v - mk["RightLowerArm"]).length) < .14 else \
            "knees" if min((v - mk["LeftLowerLeg"]).length, (v - mk["RightLowerLeg"]).length) < .13 else "trunk"
        if d < reg.get(key, (9,))[0]:
            n_ = tree.find_nearest(v, .6)[0]
            reg[key] = (d, tuple(round(c, 2) for c in (n_ or v)))
    print(f"SPACE {q.id}: crossings with walls {hit} (with hair {hh}); free cm " + " ".join(f"{k} {reg[k][0] * 100:.1f} {reg[k][1]}" for k in ("head", "trunk", "elbows", "hands", "knees", "feet") if k in reg))
    vs = np.concatenate([np.array([tuple(v.co) for v in o.data.vertices]) for n, o in obs.items() if n == "torso"])
    H = q.hull
    ys, xs = [r[2] for r in H.secs] + [r[3] for r in H.secs], [r[1] for r in H.secs]
    print(f"HULL {q.id}: {2 * max(xs):.2f} w x {H.secs[-1][0] - H.secs[0][0]:.2f} h x {max(ys) - min(ys):.2f} d; door {2 * q.door[1]:.2f} x {2 * q.door[2]:.2f}" + (f"; canopy {2 * q.canopy[1]:.2f} x {2 * q.canopy[2]:.2f}" if q.canopy else "") + f"; steps {sorted(round(z, 2) for z, _ in [(p.z, 0) for _, p in q.steps])}")
    for o in obs.values():
        bpy.data.objects.remove(o)
    st = strokes(q, rig)
    rr_ = {l[0]: l[5] for l in q.links}
    print(f"RAMS {q.id}: " + "; ".join(f"{k} {a:.2f}-{b:.2f} m" + ("" if b <= 2 * a - 4.2 * rr_[k] else " TOO LONG") for k, (a, b) in st.items() if not k.endswith("'")))
    swing(q.id, q.cls, builds, rig, thick_shield if q.slabs else None)
    old = RIG.bone_table(RIG.SPECS[q.cls])
    ln = lambda t, n: (V(t[n][0]) - V(t[n][1])).length
    print(f"LIMBS {q.id}: " + ", ".join(f"{n[:-2]} {ln(old, n):.2f}>{ln(q.table, n):.2f}" for n in ("upper_arm.L", "forearm.L", "thigh.L", "shin.L", "foot.L")) + f"; shoulder x {RIG.SPECS[q.cls].shoulder[0]:.2f}>{q.sp.shoulder[0]:.2f} z {RIG.SPECS[q.cls].shoulder[2]:.2f}>{q.sp.shoulder[2]:.2f}; hip x {RIG.SPECS[q.cls].hip[0]:.2f}>{q.sp.hip[0]:.2f} z {RIG.SPECS[q.cls].hip[2]:.2f}>{q.sp.hip[2]:.2f}; spine_upper z {RIG.SPECS[q.cls].chest_z:.2f}>{q.sp.chest_z:.2f}; neck z {RIG.SPECS[q.cls].neck_z:.2f}>{q.p('neck').z:.2f}")
    obs = []
    for n, b in builds.items():
        if n != "fit":
            ob = b.to_object()
            ob.modifiers.new("rig", "ARMATURE").object = rig
            obs.append(ob)
    turn(rig, stand_of(q.cls))
    q.seats = q.mnt
    print(f"SEATS {q.id}: " + AK.check_seats(q, obs, rig))
    return st


def sub_build(name, pieces, mats):
    b = Build(name)
    b.mats, b.pieces = list(mats), pieces
    return b


def swing(name, cls, builds, rig, shield=None):
    """Crossings per pose: forearms, hands and weapons against the whole rest; ivory plates of the upper arms against the
    shoulders; ivory plates of the legs against those of the trunk."""
    mod = AK.importlib.import_module(cls)
    low = ("forearm", "hand")
    iv = lambda b, p: any(b.mats[m] == "ivory" for m in set(p["mats"]))
    G_ = {k: [] for k in ("fore", "body", "upper", "shoulder", "leg", "trunk")}

    def put(k, b, ps):
        if ps:
            G_[k].append(sub_build(f"{k}_{b.name}", ps, b.mats))
    for n, b in builds.items():
        if "arm" in n:
            put("fore", b, [p for p in b.pieces if p["bone"].startswith(low)])
            put("upper", b, [p for p in b.pieces if p["bone"].startswith("upper_arm") and iv(b, p)])
        elif n in ("torso", "helm") or "shoulder" in n or "leg" in n:
            put("body", b, b.pieces)
            if "shoulder" in n:
                put("shoulder", b, [p for p in b.pieces if iv(b, p)])
            if "leg" in n:
                put("leg", b, [p for p in b.pieces if iv(b, p) and p["bone"].startswith(("thigh", "shin"))])
            if n == "torso":
                put("trunk", b, [p for p in b.pieces if iv(b, p)])
    out = []
    for n, t in poses(cls).items():
        turn(rig, t)
        tree = {}
        for k, bs in G_.items():
            obs = []
            for b in bs:
                ob = b.to_object()
                ob.modifiers.new("rig", "ARMATURE").object = rig
                obs.append(ob)
            if k == "fore":
                for w in WEAPONS[cls]:
                    if w in ("scabbard",):
                        continue
                    b = Build("w_" + w)
                    (shield if w == "shield" and shield else mod.ATTACHMENTS[w])(b)
                    ob = b.to_object()
                    ob.vertex_groups.clear()
                    ob.matrix_world = rig.pose.bones[AK.WEAPONS[cls][w]].matrix @ R("X", -90)
                    obs.append(ob)
            bpy.context.view_layer.update()
            AK.freeze(obs, Matrix.Identity(4))
            tree[k] = RP.tree_of(obs)
            for o in obs:
                bpy.data.objects.remove(o)
        out.append(f"{n} {len(tree['fore'].overlap(tree['body']))}/{len(tree['upper'].overlap(tree['shoulder']))}/{len(tree['leg'].overlap(tree['trunk']))}")
    print(f"POSES {name} (forearm+weapon : rest / upper arm : shoulder / leg : trunk): " + ", ".join(out))


def swing_today(cls):
    q = AK.Kit(cls)
    rig = RIG.build_rig(q.sp, mounts=q.seats)
    swing(cls + "_today", cls, {s: AK.standard_part(q, s) for s in AK.SLOTS}, rig)


# ------------------------------------------------------------------ pictures
def dim():
    """Crystal and lamps keep their colour in daylight."""
    for n, k in (("crystal", .30), ("glow", .45), ("glass", .5), ("daylight", .5)):
        m = bpy.data.materials.get(n)
        if m is None or m.get("dim"):
            continue
        m["dim"] = True
        bs = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        i = bs.inputs["Emission Strength"]
        if i.is_linked and i.links[0].from_node.type == "MATH" and not i.links[0].from_node.inputs[1].is_linked:
            i.links[0].from_node.inputs[1].default_value *= k
        else:
            i.default_value *= k


def scene(height, k, strength=1.45):
    RV.reset()
    RV.use_gpu()
    fl = RV.studio(height, strength)
    bs = next(n for n in fl.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (.060, .060, .062, 1), .85
    M.SCALE = 1.0 + .25 * (k - 1)
    M.CHIPS = .45


def proj(p, target, yaw, pitch, height, res, lens=70):
    """Pixel of a point in a picture of RV.shoot."""
    a, e = math.radians(yaw), math.radians(pitch)
    d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o = V(target) + d * height * 1.12 * lens / 36
    q = (-d).to_track_quat("-Z", "Y").to_matrix().inverted() @ (V(p) - o)
    f = lens / 36 * res[1]
    return res[0] / 2 + q.x / -q.z * f, res[1] / 2 - q.y / -q.z * f


CUT = None


def cut_paint():
    m = bpy.data.materials.get("cut_red")
    if m is None:
        m = bpy.data.materials.new("cut_red")
        if m.node_tree is None:
            m.use_nodes = True
        bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value = (.42, .035, .02, 1)
        bs.inputs["Roughness"].default_value = .6
        bs.inputs["Emission Color"].default_value = (.42, .035, .02, 1)
        bs.inputs["Emission Strength"].default_value = .12
    return m


def glow_at(p, power, col=(1, .82, .6), r=.10):
    d = bpy.data.lights.new("l", "POINT")
    d.energy, d.color, d.shadow_soft_size = power, col, r
    o = bpy.data.objects.new("l", d)
    o.location = p
    bpy.context.scene.collection.objects.link(o)


VIEW = {"klinge": dict(h=5.5, mid=2.60, cut=2.75, cz=3.55), "falke": dict(h=7.7, mid=3.62, cut=3.25, cz=5.22), "bastion": dict(h=9.9, mid=4.72, cut=4.9, cz=6.55)}


def climber(q):
    """Kite on the rungs: both feet and both hands on real rungs, knees to the sides."""
    st = sorted(q.steps, key=lambda r: r[1].z)
    best = None
    for o, p in st:
        pick = []
        for lo, hi in ((.25, .42), (1.05, 1.34), (1.36, 1.66)):
            c = [(abs((lo + hi) / 2 - (r[1].z - p.z)) + (r[1] - p).xy.length, r[1]) for r in st if lo <= r[1].z - p.z <= hi and r[0].dot(o) > .8]
            pick.append(min(c, key=lambda x: x[0]) if c else None)
        if all(pick):
            cost = sum(c[0] for c in pick) + .05 * abs(p.z - .45 * q.p("thigh.L").z)
            if best is None or cost < best[0]:
                best = (cost, o, p, [c[1] for c in pick])
    _, o, p, (f2, h1, h2) = best
    M0 = T(*p) @ R("Z", math.degrees(math.atan2(o.y, o.x)) - 90) @ T(0, .345 + .05 * (q.open and q.s > 1.5), .010)
    loc = lambda w: RP.C.transposed() @ (M0.inverted() @ V(w))
    k = RP.solver((0, -.06, .0), Hips=(6, 0, 0), Spine=(3, 0, 0), Neck=(-8, 0, 0), Head=(-14, 0, 0))
    a1, a2, g1, g2 = loc(p), loc(f2), loc(h1), loc(h2)
    RP.leg(k, "Right", (-.060, a1.y + .100, a1.z - .195), (-.45, 0, 1), pitch=4, yaw=4)
    RP.leg(k, "Left", (.070, a2.y + .100, a2.z - .195), (1, .1, .40), pitch=4, yaw=14)
    k.arm("Right", (-.115 + g1.x * .5, g1.y + .045, g1.z - .150), (-1, -1, -.1), (.1, .3, 1), (1, .1, .2), curl="grip")
    k.arm("Left", (.115 + g2.x * .5, g2.y + .045, g2.z - .150), (1, -1, -.1), (-.1, .3, 1), (-1, .1, .2), curl="grip")
    return k, M0


def stepper(q):
    """Kite on the last step: one foot on the sill of the opening, one hand on the rail, one on the upper edge."""
    H, F = q.hull, q.hull.frame
    d = q.canopy or q.door
    back = q.canopy is not None
    o, p = max((r for r in q.steps), key=lambda r: r[1].z)
    sg = 1 if back else -1                                           # her left hand is +X at the back, -X in front
    M0 = T(p.x + sg * (.04 if back else .10), p.y, p.z) @ R("Z", 0 if back else 180) @ T(0, .395 if back else .50 + q.reach, .010)
    zc, hw, hh, side = d
    sk = lambda x, z, off: F @ H.skin(x, z, off, side)
    loc = lambda w: RP.C.transposed() @ (M0.inverted() @ V(w))
    sill, top, rl = loc(sk(0, zc - hh, 0)), loc(sk(0, zc + hh, 0)), loc(sk(-sg * (hw + .105), zc + hh * .35, H.t * 2 + .07))
    k = RP.solver((.0, -.10, -.02), Hips=(20, 0, 0), Spine=(6, 0, 0), Chest=(3, 0, 0), Neck=(-4, 0, 0), Head=(-10, 0, 0)) if back else RP.solver((.0, -.07, .0), Hips=(3, 0, 0), Spine=(1, 0, 0), Neck=(4, 0, 0), Head=(8, 0, 0))
    lp = loc(p)
    RP.leg(k, "Right", (-.10, lp.y + .100, lp.z - .225), (-.9, 0, .6), pitch=4, yaw=8)
    RP.leg(k, "Left", (.085, sill.y + .125, sill.z - .02), (.5, .6, 1), pitch=0, yaw=6)
    k.arm("Right", (rl.x, rl.y, rl.z - .005), (-1, -1, -.2), (.15, .2, 1), (.6, .9, .1), curl="grip")
    k.arm("Left", (.17, top.y - .085, top.z - .075), (1, -.7, -.3), (-.1, .7, 1), (-1, .1, .2), curl="grip")
    return k, M0


def board_kite(q, builds=None, rig=None, turns=None):
    """Two moments of boarding; with builds also the count of crossings with everything except rungs and rails."""
    out, ob = [], {}
    for n, f in (("rungs", climber), ("opening", stepper)):
        k, M0 = f(q)
        ob[n] = RP.kite(k, M0, n)[0]
        out += ob[n]
    if builds:
        kept = {n: b.pieces for n, b in builds.items()}
        for b in builds.values():
            b.pieces = [p for p in b.pieces if not p.get("touch") and not any(b.mats[m] == "cloth_red" for m in set(p["mats"]))]
        tmp = place(q, {n: b for n, b in builds.items() if n != "fit" and b.pieces}, rig, turns, None, rams=False)
        for n, b in builds.items():
            b.pieces = kept[n]
        tr = RP.tree_of(tmp.values())
        for n, k in ob.items():
            x = tr.overlap(RP.tree_of([o for o in k if "hair" not in o.name]))
            at = {}
            for i, _ in x:
                c = tuple(round(v, 1) for v in tri_mid(tmp.values(), i))
                at[c] = at.get(c, 0) + 1
            print(f"BOARDING {q.id} {n}: {len(x)} crossings", sorted(at.items(), key=lambda r: -r[1])[:4])
        for o in tmp.values():
            bpy.data.objects.remove(o)
    return out


def look(id, out):
    """Working picture: front three-quarter, side, back, cut, hatch open."""
    from PIL import Image
    q = design(id)
    v = VIEW[q.cls]
    scene(v["h"], q.k)
    t0 = time.time()
    builds = build(q)
    rig = make_rig(q)
    st = strokes(q, rig)
    print(f"BUILT {id} {sum(b.tris() for b in builds.values())} tris in {time.time() - t0:.1f} s: " + " ".join(f"{n}={b.tris()}" for n, b in builds.items()))
    for o in q.pilot:
        o.hide_render = True
    obs = place(q, builds, rig, stand_of(q.cls), st, weapons=WEAPONS[q.cls])
    zs = [(n, min((o.matrix_world @ V(c)).z for c in o.bound_box)) for n, o in obs.items() if n.startswith("w_") or "leg" in n]
    print("LOWEST", " ".join(f"{n}={z:.2f}" for n, z in zs), "TOP", round(max((o.matrix_world @ V(c)).z for o in obs.values() for c in o.bound_box), 2))
    tiles = []
    for nm, yaw in (("q", -30), ("side", 90), ("back", 150)):
        f = f"{out}/_{id}_{nm}.png"
        RV.shoot(f, (0, 0, v["mid"]), yaw=yaw, pitch=5, height=v["h"], res=(620, 900), samples=24, lens=110)
        tiles.append(f)
    for o in obs.values():
        o.hide_render = True
    f = f"{out}/_{id}_cut.png"
    cutaway(q, builds, rig, st, f, (760, 900), 32)
    tiles.append(f)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and not o.name.startswith("floor"):
            o.hide_render = True
    obs = place(q, builds, rig, {**stand_of(q.cls), **open_(q)}, st)
    board_kite(q)
    f = f"{out}/_{id}_open.png"
    RV.shoot(f, (0, 0, v["mid"]), yaw=148 if q.canopy else -38, pitch=7, height=v["h"], res=(620, 900), samples=24, lens=110)
    tiles.append(f)
    ims = [Image.open(f).convert("RGB") for f in tiles]
    bd = Image.new("RGB", (sum(i.width for i in ims), 900))
    x = 0
    for i in ims:
        bd.paste(i, (x, 0))
        x += i.width
    bd.save(f"{out}/look_{id}.jpg", quality=90)
    print("LOOK", f"{out}/look_{id}.jpg")
    return q, builds, rig


def open_(q):
    return {"canopy": (168, 0, 0)} if q.canopy else {"hatch": (-166, 0, 0)}


def cutaway(q, builds, rig, st, path, res, samples, at=Matrix.Identity(4)):
    v = VIEW[q.cls]
    keep = {n: b for n, b in builds.items() if n in ("torso", "helm", "fit", "r_leg", "r_arm", "r_shoulder")}
    obs = place(q, keep, rig, {}, st, rams=False, at=at)
    red = cut_paint()
    n = 0
    for k in ("torso", "helm"):
        n += section(obs[k], at @ V((.045, 0, 0)), (1, 0, 0), red)
    for o in q.pilot:
        o.hide_render = False
    extra = []
    if q.id == "bastion_B":
        for o in cockpit(at @ q.kite[1]):
            extra.append(o)
            if any(s in o.name for s in ("shell", "hatch", "floor")):
                section(o, at @ V((.004, 0, 0)), (1, 0, 0), red)
            if "shell_left" in o.name:
                o.hide_render = True
    e = at @ q.mk["eye"]
    glow_at(e + V((.9, -.5, .25)), 16 * q.k ** .5, (1, .90, .78), .25)
    glow_at(e + V((.35, .25, -.55)), 5, (1, .85, .7), .1)
    zc = v["cz"]
    zc += {"falke_B": .40, "bastion_B": .30}.get(q.id, 0)
    yc = -.12 if q.cls != "falke" else (-.02 if q.key == "A" else -.05)
    RV.shoot(path, at @ V((0, yc, zc)), yaw=90, pitch=3, height=v["cut"], res=res, samples=samples, lens=110)
    print(f"CUT {q.id}: {n} closed cut faces")
    return obs, extra, (V((0, yc, zc)), 90, 3, v["cut"], res, 110)


INK, PAPER = (236, 230, 216), (22, 21, 20)


def font(size, bold=False):
    import subprocess
    from PIL import ImageFont
    f = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans:style=" + ("Bold" if bold else "Regular")], capture_output=True, text=True).stdout
    return ImageFont.truetype(f, size)


def callouts(im, notes, cam, side_w=8, size=17):
    """Labels at the edges with a thin line to a point of the model. notes: (text, point, 'L' or 'R')."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(im, "RGBA")
    f = font(size)
    for side in "LR":
        rows = sorted(((proj(p, *cam), t) for t, p, s in notes if s == side), key=lambda r: r[0][1])
        y = 0
        ys = []
        for (px, py), t in rows:
            h = (size + 4) * (t.count("\n") + 1) + 6
            y = max(y, min(py - h / 2, im.height - 40))
            ys.append((y, h))
            y += h + 5
        over = (ys[-1][0] + ys[-1][1] + 6 - im.height) if ys else 0
        for ((px, py), t), (y, h) in zip(rows, ys):
            y -= max(0, over)
            w = max(d.textlength(l, font=f) for l in t.split("\n")) + 10
            x = side_w if side == "L" else im.width - side_w - w
            d.line([(x + w if side == "L" else x, y + h / 2), (px, py)], fill=(255, 214, 120, 235), width=2)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 214, 120, 255))
            d.rectangle([x, y, x + w, y + h], fill=(16, 15, 14, 215))
            d.multiline_text((x + 5, y + 1), t, font=f, fill=INK, spacing=4)
    return im


def caption(im, t, sub=""):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im, "RGBA")
    f, g = font(21, True), font(16)
    w = max(d.textlength(t, font=f), d.textlength(sub, font=g)) + 16
    d.rectangle([0, 0, w, 30 + (22 if sub else 0)], fill=(16, 15, 14, 205))
    d.text((8, 1), t, font=f, fill=(255, 214, 120))
    if sub:
        d.text((8, 28), sub, font=g, fill=INK)
    return im


def notes_of(q):
    mk, H, F = q.mk, q.hull, q.hull.frame
    w = lambda a, z, o=0: F @ H.f(a, z, o)
    hd = q.p("head")
    N = [("grips: her arm leads\nthe arm of the machine", mk["LeftGrip"], "L"), ("foot plates:\ngait and lean", mk["LeftSole"], "L" if q.cls != "falke" else "R")]
    if q.cls == "klinge":
        zc = q.door[0]
        N += [("core lantern, lifted out\nfrom the front", w(0, q.core_at[2], .08), "L"), ("fire wall in the door", w(0, zc - .15, -.06), "L"), ("fire wall behind her", V((0, q.fire, 3.2 if q.key == "A" else 2.9)), "R"),
              ("pump and flywheel", V((0, q.fire + .20, q.sh_z - .52)), "R"), ("post saddle and harness", mk["Hips"] + V((0, .05, -.15)), "R"), ("warm air leaves here", w(180, q.sh_z - .22, .20), "R")]
        N += [("sight: glass block in the\nvisor, her own eyes", V((0, -.34, 4.27)), "L"), ("way out 2: helm tips back", V((0, .27, 4.19)), "R"), ("slewing ring under the hull", V((0, .20, H.z0 - .07)), "R")] if q.key == "A" else \
             [("sight slit in front\nof her eyes", w(0, q.slit_z, .05), "L"), ("helm = periscope head", hd + V((0, -.12, .10)), "L"), ("way out 2: roof plate with\nthe helm, four dogs", w(180, 4.16), "R"), ("gimbal ring: leaning\nneeds no waist", V((0, .41, 2.84)), "R")]
    elif q.cls == "falke":
        N += [("helm = periscope head", hd + V((0, -.08, .12)), "L"), ("slit under the collar", w(0, q.slit_z, .05), "L"), ("core in the keel", w(0, q.core_at[2], .08), "L"), ("pump in the keel, fire wall\nbetween it and her knees", F @ V(q.pump), "L"),
              ("canopy: boarding and\nway out, slides off its pins", w(180, q.canopy[0] + .10), "R"), ("belly pad: her weight\nhangs on breastbone and hips", lerp(mk["Hips"], mk["UpperChest"], .45) + F.to_3x3() @ V((0, -.16, 0)), "R" if q.key == "A" else "L"), ("slewing ring", F @ V((0, .25 + q.ring_y, H.z0 - .07)), "R")]
    else:
        N += [("helm = periscope head", hd + V((0, -.20, .18)), "L"), ("sight slit", w(0, q.slit, .06), "L"), ("way out 2: roof plate\naround the ball race", w(180, H.z1 - .02) * 1, "R"), ("slewing ring with worm", V((0, .55, H.z0 - .12)), "R")]
        N += [("core lantern in the door", w(0, q.core_at[2], .08), "L"), ("cell on rubber blocks,\npump sets left and right", V((0, q.cell[2], 6.1)), "R"), ("drive casing, louvres", w(180, 6.3, .2), "R")] if q.key == "A" else \
             [("core below the floor line,\nown door, lifted by crane", w(0, q.low_core, .10), "L"), ("finished cockpit,\nunchanged", V((0, .95, 6.9)), "R"), ("pump space behind and\nbelow the cockpit", V((0, 1.25, 5.6)), "R")]
    return N


TITLE = {"klinge": "KLINGE  5 m", "falke": "FALKE  7 m", "bastion": "BASTION  9 m"}
SUB = {"A": "A  same outline, rebuilt as a machine", "B": "B  machine first"}
COLS = (370, 460, 620, 350)


def sheet(cls, out, samples=56, H=840):
    from PIL import Image, ImageDraw
    v = VIEW[cls]
    W = sum(COLS)
    bd = Image.new("RGB", (W, 2 * H + 6), PAPER)
    tmp = f"{out}/_t.png"
    for r, key in enumerate("AB"):
        scene(v["h"], RIG.SPECS[cls].height / 5)
        q = design(f"{cls}_{key}")
        builds = build(q)
        rig = make_rig(q)
        st = strokes(q, rig)
        for o in q.pilot:
            o.hide_render = True
        ims = []

        def shot(w, yaw, pitch=5, target=None, h=None):
            RV.shoot(tmp, target or (0, 0, v["mid"]), yaw=yaw, pitch=pitch, height=h or v["h"], res=(w, H), samples=samples, lens=110)
            return Image.open(tmp).convert("RGB")
        obs = place(q, builds, rig, stand_of(cls), st, weapons=WEAPONS[cls])
        front = shot(COLS[1], -30, target=(.25 if cls == "bastion" else 0, 0, v["mid"]))
        if key == "B":
            for n, o in obs.items():
                o.hide_render = n.startswith("w_shield")
            side = caption(shot(COLS[0], 148), "B from behind", "mechanics open, easy to reach")
        for o in obs.values():
            o.hide_render = True
        if key == "A":
            old = AK.mech(cls, None, weapons=AK.LAYOUT[cls]["arms"])
            dim()
            side = caption(shot(COLS[0], -30, target=(.25 if cls == "bastion" else 0, 0, v["mid"])), "today", "same scale, same light")
            for o in old:
                o.hide_render = True
        ob2 = place(q, builds, rig, {**stand_of(cls), **open_(q)}, st)
        kt = board_kite(q)
        bo = caption(shot(COLS[3], 148 if q.canopy else -38, 7), "boarding", "Kite on the rungs and " + ("at the canopy" if q.canopy else "in the door"))
        for o in list(ob2.values()) + kt:
            o.hide_render = True
        _, _, cam = cutaway(q, builds, rig, st, tmp, (COLS[2], H), samples)
        cu = callouts(Image.open(tmp).convert("RGB"), notes_of(q), cam)
        cu = caption(cu, "cut through the middle, zoomed")
        front = caption(front, SUB[key], TITLE[cls])
        x = 0
        for im in (side, front, cu, bo):
            bd.paste(im, (x, r * (H + 6)))
            x += im.width
    d = ImageDraw.Draw(bd)
    for x in (COLS[0], COLS[0] + COLS[1], W - COLS[3]):
        d.line([(x, 0), (x, bd.height)], fill=PAPER, width=3)
    p = f"{out}/real_{cls}.jpg"
    bd.save(p, quality=90, optimize=True)
    os.remove(tmp)
    print("SHEET", p, bd.size, os.path.getsize(p) // 1024, "KB")


def silhouettes(out):
    """Black front and side views of today's mech, A and B, all at one scale."""
    from PIL import Image
    AK.flat_scene()
    gaps = {"klinge": 3.2, "falke": 4.2, "bastion": 6.1}
    figs, x = [], 1.0
    obs = RP.kite("climb", T(0, 0, 0) @ Matrix.Identity(4), "sil")[0]
    for o in obs:
        bpy.data.objects.remove(o)
    for c in ("klinge", "falke", "bastion"):
        for key in ("today", "A", "B"):
            g = gaps[c]
            x += g / 2
            figs.append((c, key, x))
            x += g / 2
    W = x + .3
    res = (1800, 500)
    hh = W * res[1] / res[0]
    rows = []
    allobs = []
    for c, key, x0 in figs:
        if key == "today":
            o = AK.mech(c, None)
        else:
            q = design(f"{c}_{key}")
            bl = build(q)
            rig = make_rig(q)
            st = strokes(q, rig)
            for p in q.pilot:
                bpy.data.objects.remove(p)
            o = list(place(q, bl, rig, stand_of(c), st).values())
        k_, g_ = AK.plain("sil_black", (.004, .004, .005)), AK.plain("sil_cloth", (.42, .36, .31))
        for ob in o:
            idx = np.empty(len(ob.data.polygons), "i")
            ob.data.polygons.foreach_get("material_index", idx)
            red = [i for i, m in enumerate(ob.data.materials) if m and m.name.startswith("cloth_red")]
            ob.data.materials.clear()
            ob.data.materials.append(k_)
            ob.data.materials.append(g_)
            ob.data.polygons.foreach_set("material_index", np.isin(idx, red).astype("i"))
        allobs.append((o, x0))
        AK.letter({"today": "today"}.get(key, key), x0, -6, .02 - .62, .42, col=(.25, .13, .08))
    AK.person_done = True
    b = Build("scale")
    for yaw in (0, 90):
        for o, x0 in allobs:
            for ob in o:
                ob.matrix_world = T(x0, 0, 0) @ R("Z", -yaw) @ (T(-x0, 0, 0) @ ob.matrix_world if False else ob.get("home") and Matrix(ob["home"]) or ob.matrix_world)
                if "home" not in ob:
                    ob["home"] = [list(r) for r in (R("Z", yaw) @ T(-x0, 0, 0) @ ob.matrix_world)]
        if yaw == 0:
            p = RV.person(.6, 0, 1.75)
            p.data.materials.clear()
            p.data.materials.append(AK.plain("sil_black", (.004, .004, .005)))
        f = f"{out}/_s{yaw}.png"
        RV.shoot(f, (W / 2, 0, hh / 2 - .85), yaw=0, pitch=0, height=hh / 1.1, res=res, samples=12, ortho=True)
        rows.append(Image.open(f).convert("RGB"))
        os.remove(f)
    bd = Image.new("RGB", (1800, 1000))
    for i, r in enumerate(rows):
        bd.paste(r, (0, 500 * i))
    p = f"{out}/real_silhouettes.jpg"
    bd.save(p, quality=90)
    print("SHEET", p, bd.size, f"{1800 / W:.1f} px per metre")


def joints(out, samples=64):
    """Hip, knee and shoulder close up: with plates above, bare below with names."""
    from PIL import Image
    w, h = 600, 760
    bd = Image.new("RGB", (1800, 2 * h + 6), PAPER)
    tmp = f"{out}/_j.png"
    for i, (id, kind) in enumerate((("bastion_B", "hip"), ("klinge_B", "knee"), ("klinge_B", "shoulder"))):
        for r, bare in enumerate((False, True)):
            q = design(id)
            q.bare = bare
            scene(q.sp.height, q.k, 2.6)
            bl = build(q)
            rig = make_rig(q)
            st = strokes(q, rig)
            for o in q.pilot:
                o.hide_render = True
            t = {**STAND, "thigh.L": (-16, 0, 0), "shin.L": (38, 0, 0)} if kind != "shoulder" else {**STAND, "upper_arm.L": (-18, 0, -6), "forearm.L": (-38, 0, 0)}
            obs = place(q, bl, rig, t, st, skip=() if kind != "hip" else ("l_arm",))
            J = lambda bone, p: joint_at(rig, bone, p)
            s, sa = q.s, q.sa
            H_, K_2, A_ = q.p("thigh.L"), q.p("shin.L"), q.p("foot.L")
            M1, M2 = seg(H_, K_2), seg(K_2, A_)
            L1, L2 = (H_ - K_2).length, (K_2 - A_).length
            link = {l[0]: l for l in q.links}
            mid = lambda n: (J(link[n][1], link[n][2]) + J(link[n][3], link[n][4])) / 2
            rng = lambda n: f"{st[n][0]:.2f} to {st[n][1]:.2f} m"
            if kind == "hip":
                c, yaw, pitch, hh = J("thigh.L", H_) + V((.05, .25, -.25)), 128, 6, 3.7
                N = [("split bearing, cap with 4 bolts:\nthe pin comes out sideways", J("pelvis", H_ + V((-.20, .1, -.1))), "L"), ("drum cover: grease room,\n10 bolts of one size", J("thigh.L", M1 @ V((.45, 0, 0))), "L"),
                     (f"hip ram, {rng('hip')}", mid("hip"), "R"), ("bracket on the hip casting", J("pelvis", q.hipram), "R"), ("slewing ring, worm box behind", J("pelvis", (0.2, .80, H_.z + .55)), "R"),
                     ("two side plates carry the load,\nslots save weight", J("thigh.L", M1 @ V((.19, .05, -.52 * L1))), "L"), ("hose with slack for the full stroke", J("thigh.L", M1 @ V((.05 * s, .15 * s, -.34 * L1))), "R")]
            elif kind == "knee":
                c, yaw, pitch, hh = J("shin.L", K_2) + V((.02, .05, -.03)), 122, 6, 2.0
                N = [("knee pin through both plates", J("shin.L", M2 @ V((.16, 0, 0))), "L"), (f"knee ram, {rng('knee')}", mid("knee"), "R"), ("crank on the shank: lever arm .21 m", J("shin.L", link["knee"][4]), "R"), ("upper eye on a through bolt", J("thigh.L", link["knee"][2]), "R"),
                     ("cast shank between the plates", J("shin.L", M2 @ V((.04, .03, -.40 * L2))), "L"), ("spacer bolts keep the plates apart", J("thigh.L", M1 @ V((.11, .065, -.62 * L1))), "L"), ("hose loop", J("shin.L", M2 @ V((-.045 * s, .13 * s, -.26 * L2))), "R")]
            else:
                S_, E_ = q.p("upper_arm.L"), q.p("forearm.L")
                U1 = seg(S_, E_)
                u = (S_ - E_).length
                c, yaw, pitch, hh = J("upper_arm.L", S_) + V((.02, 0, -.22)), 28, 8, 2.0
                x0 = S_.x
                N = [("slewing ring, 20 bolts, teeth outside:\narm swings fore and aft", J("spine_upper", S_ + V((-.36, -.20, .24))), "L"), ("riveted collar spreads the load\ninto ribs and stringers", J("spine_upper", S_ + V((-.42, -.38, -.05))), "L"),
                     ("worm box with crank square:\narm can be parked without power", J("spine_upper", S_ + V((-.22, -.20, .225))), "R"), ("cross pin: arm away from the body", J("upper_arm.L", S_ + V((0, -.19, 0))), "R"),
                     ("three lifting rams side by side", J("upper_arm.L", U1 @ V((.10, 0, -.24 * u))), "R"), (f"elbow ram, {rng('elbow')}", mid("elbow"), "R"), ("drum cover of the elbow", J("upper_arm.L", U1 @ V((.17, 0, -u))), "R")]
            RV.shoot(tmp, c, yaw=yaw, pitch=pitch, height=hh, res=(w - 3, h), samples=samples, lens=110)
            im = Image.open(tmp).convert("RGB")
            if bare:
                im = callouts(im, N, (c, yaw, pitch, hh, (w - 3, h), 110), size=15)
            im = caption(im, {"hip": "hip, Bastion B", "knee": "knee, Klinge B", "shoulder": "shoulder, Klinge B"}[kind] if not bare else "plates off", f"picture is {hh * 1.12:.1f} m wide" if False else ("picture height %.1f m" % (hh * 1.12)))
            bd.paste(im, (i * w, r * (h + 6)))
    p = f"{out}/real_joints.jpg"
    bd.save(p, quality=90, optimize=True)
    os.remove(tmp)
    print("SHEET", p, bd.size, os.path.getsize(p) // 1024, "KB")


def main(argv):
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    todo = argv[1:]
    ids = ["klinge_A", "klinge_B", "falke_A", "falke_B", "bastion_A", "bastion_B"]
    for t in todo:
        if t.startswith("look:"):
            for i in t[5:].split(","):
                look(i, out)
        if t.startswith("sheet:"):
            for c in t[6:].split(","):
                sheet(c, out)
        if t.startswith("board"):
            for i in ids:
                RV.reset()
                q = design(i)
                bl = build(q)
                board_kite(q, bl, make_rig(q), {**stand_of(q.cls), **open_(q)})
        if t == "today":
            for c in ("klinge", "falke", "bastion"):
                RV.reset()
                swing_today(c)
        if t == "silhouettes":
            silhouettes(out)
        if t == "joints":
            joints(out)
        if t.startswith("check"):
            if ":" not in t:
                for c in ("klinge", "falke", "bastion"):
                    RV.reset()
                    swing_today(c)
            for i in (t.split(":")[1].split(",") if ":" in t else ids):
                RV.reset()
                q = design(i)
                bl = build(q)
                check(q, bl, make_rig(q))
