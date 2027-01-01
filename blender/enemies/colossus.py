"""Forge Colossus (ENM-COLOSSUS), 12 m boss of mission 2: a four-legged walking anvil with an armoured torso.

Design: variant C of docs/concepts/colossus.png. Side view: the lower body is an anvil (steel striking face, horn at
the back, narrow waist, wide foot plate), the torso stands on the front half, the chimney behind it.

Parts      body, torso, head, arm_l, arm_r, leg_fl, leg_fr, leg_bl, leg_br, chimney
Weak spots pipe_fl .. pipe_br (copper bundle above each leg), knee_fl .. knee_br, core in the chest (torso)
Damaged    pipe_*_broken, knee_*_broken, torso_broken, chimney_broken (same place, hidden until the part breaks)
body, head and chimney are bones too, so their meshes are exported as body_part, head_part and chimney_part:
Godot would rename the bones otherwise.

Bones (X = FL FR BL BR, front/back and the machine's own left/right; its left is +X):
  root > body > spine_lower > spine_upper > neck > head
  spine_upper > shoulder.L/R > upper_arm.L/R > forearm.L/R > hand.L/R
  spine_upper > chest_L, chest_R     halves of the barred grate in front of the core, turn about Z
  body > door_L, door_R              furnace doors, turn about Z: L negative, R positive opens
  body > hip_X > thigh_X > shin_X > foot_X      hip turns about Z, thigh/shin about the axle across the leg
  body > chimney, chain_L, chain_R (hanging chains, free to swing)
  hip_X > pipe_a_X, thigh_X > pipe_b_X          the pipe bundle bends softly between these two
  ram_<yaw|hip|knee>a_X / b_X        cylinder and rod of each piston: aim a at the head of b and b at the head of a

Steam and smoke (empty bones, +Y of the bone = direction of the jet):
  vent_chimney                       smoke from the chimney
  vent_torso_L, vent_torso_R         exhaust stubs on the back of the torso
  vent_body_L, vent_body_R           relief valves on the flanks of the anvil
  vent_elbow_L, vent_elbow_R         forearm drive, blow off after a punch
  steam_pipe_X                       valve on the pipe bundle, leaks when the pipe is broken
  steam_knee_X                       valve on the knee, leaks when the knee is broken
  steam_core                         in front of the core, for the open chest
  slag_L, slag_R                     spouts of the slag channels (molten drops)
"""
import math
import os
import random

from mathutils import Matrix, Vector as V

from aegis import ship as SH_
from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn, wrap
from lowpoly import limb, rune, sides

if os.environ.get("AEGIS_DRAFT"):            # quick look: fewer occlusion rays
    _bake = SH_.bake_ao
    SH_.bake_ao = lambda ob, others=(), **k: _bake(ob, others, **{**k, "rays": 10})

# ------------------------------------------------------------------ skeleton points
HIP = V((1.72, -2.32, 5.40))
YAW = 48                                     # the legs point outwards on the diagonal
HP, KN, AN = V((0, 0, 5.40)), V((0, -1.86, 4.45)), V((0, -2.28, .95))      # leg frame: out = -Y
TH, SN = limb(HP, KN), limb(KN, AN)
TL, SL = (KN - HP).length, (AN - KN).length
SH, EL, WR = V((2.15, -1.85, 9.50)), V((3.28, -1.70, 7.98)), V((3.68, -2.98, 6.90))
UA, FA = limb(SH, EL), limb(EL, WR)
UL, FL = (EL - SH).length, (WR - EL).length
CY = -1.72                                   # axis of the torso
HD = T(0, -1.98, 10.56) @ R("X", 6)
CHIM = aim((0, .98, 7.5), (0, 1.22, 11.97), up=(0, 1, 0))
LEGS = ("FL", "FR", "BL", "BR")


def leg_frame(n):
    """Leg frame in the world: origin below the hip on the ground, -Y out along the leg, X = hinge axis."""
    m = T(HIP.x, HIP.y if n[0] == "F" else -HIP.y, 0) @ R("Z", YAW if n[0] == "F" else 180 - YAW)
    return m if n[1] == "L" else MIRROR @ m


def rams(n):
    """Pistons of a leg as (parent a, point a, parent b, point b) in the leg frame."""
    s = 1 if n[0] == "F" else -1
    lug = T(0, 0, 0)
    body = (leg_frame(n[0] + "L")).inverted() @ V((1.62, -.52 * s, 4.76))
    return {"yaw": ("body", lug @ body, f"hip_{n}", V((.78 * s, .10, 4.76))),
            "hip": (f"hip_{n}", V((0, -.34, 4.68)), f"thigh_{n}", TH @ V((0, .62, -1.55))),
            "knee": (f"thigh_{n}", TH @ V((0, .58, -1.22)), f"shin_{n}", SN @ V((0, .66, -1.62)))}


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, 1)), None, fwd),
         "body": (V((0, 0, 5.6)), V((0, 0, 7.0)), "root", fwd),
         "spine_lower": (V((0, CY, 7.5)), V((0, CY, 8.2)), "body", fwd),
         "spine_upper": (V((0, CY, 8.2)), V((0, CY - .1, 10.3)), "spine_lower", fwd),
         "neck": (V((0, CY - .1, 10.3)), HD @ V(), "spine_upper", fwd),
         "head": (HD @ V(), HD @ V((0, 0, 1)), "neck", fwd),
         "chimney": (CHIM @ V(), CHIM @ V((0, 0, 4.5)), "body", fwd),
         "vent_chimney": (CHIM @ V((0, 0, 4.4)), CHIM @ V((0, 0, 5.2)), "chimney", fwd),
         "steam_core": (V((0, -3.2, 9.2)), V((0, -3.9, 9.3)), "spine_upper", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        def row(n, h, t, p, r=fwd):
            b[n] = (m @ V(h), m @ V(t), p, r)
        row(f"shoulder.{s}", (.8, -1.8, 9.7), SH, "spine_upper")
        row(f"upper_arm.{s}", SH, EL, f"shoulder.{s}")
        row(f"forearm.{s}", EL, WR, f"upper_arm.{s}")
        row(f"hand.{s}", WR, FA @ V((0, 0, -FL - 1.2)), f"forearm.{s}")
        row(f"chest_{s}", (.66, -2.98, 8.9), (.66, -2.98, 9.5), "spine_upper")
        row(f"door_{s}", (.80, -3.06, 4.95), (.80, -3.06, 5.9), "body")
        row(f"chain_{s}", (1.05, 3.26, 6.80), (1.05, 3.26, 5.9), "body")
        row(f"vent_torso_{s}", (.72, -.72, 10.55), (.80, -.50, 11.1), "spine_upper")
        row(f"vent_body_{s}", (1.98, 1.02, 7.3), (2.7, 1.1, 7.6), "body", up)
        row(f"slag_{s}", (2.12, .0, 6.70), (2.16, .0, 6.2), "body")
        row(f"vent_elbow_{s}", FA @ V((0, .62, .10)), FA @ V((0, 1.1, .45)), f"forearm.{s}", up)
    for n in LEGS:
        m = leg_frame(n)
        out = (m.to_3x3() @ V((0, -1, 0))).normalized()

        def row(k, h, t, p, r=out):
            b[f"{k}_{n}"] = (m @ V(h), m @ V(t), p, r)
        row("hip", HP + V((0, 0, .45)), HP, "body")
        row("thigh", HP, KN, f"hip_{n}", up)
        row("shin", KN, AN, f"thigh_{n}")
        row("foot", AN, (0, -3.3, .15), f"shin_{n}", up)
        row("pipe_a", (0, -.62, 6.30), (0, -.90, 7.00), f"hip_{n}")
        row("pipe_b", (0, -1.52, 5.35), (0, -1.58, 6.20), f"thigh_{n}")
        row("steam_pipe", (0, -1.25, 7.10), (0, -1.55, 7.75), f"pipe_a_{n}")
        row("steam_knee", (0, KN.y - .35, KN.z + .62), (0, KN.y - .75, KN.z + 1.15), f"shin_{n}")
        for k, (pa, a, pb, c) in rams(n).items():
            row(f"ram_{k}a", a, a.lerp(c, .55), pa)
            row(f"ram_{k}b", c, c.lerp(a, .55), pb)
    return b


# ------------------------------------------------------------------ small parts
def rv(b, m, r=.042, mat="gun", n=5):
    """Dome rivet with a round foot, +Z outwards, 14 triangles."""
    k = .70710678
    lo = [(1, 0), (k, k), (0, 1), (-k, k), (-1, 0), (-k, -k), (0, -1), (k, -k)]
    v = [(x * r, y * r, 0) for x, y in lo] + [(x * r * .60, y * r * .60, r * .52) for x, y in lo[::2]]
    f = [[8, 9, 10, 11]]
    for i in range(4):
        a, j = 2 * i, (i + 1) % 4
        f += [[a, a + 1, 8 + i], [a + 1, 8 + j, 8 + i], [a + 1, (a + 2) % 8, 8 + j]]
    with b.at(m):
        b.add(v, f, mat, smooth=75)


def eye(b, m, r=.11, t=.030):
    """Lifting eye bolt, +Z outwards: every heavy casting hangs on a crane once."""
    with b.at(m):
        b.lathe([(r * .9, 0), (r * .9, t), (r * .5, t * 1.6)], segs=8, mat="gun", caps=(False, True), smooth=20)
        n, vs, fs = 10, [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            for j in range(4):
                c = math.pi / 2 * j
                q = r * .72 + t * math.cos(c)
                vs.append((q * math.sin(a), t * math.sin(c), r * .95 - q * math.cos(a)))
        for i in range(n):
            for j in range(4):
                fs.append([i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + j])
        b.add(vs, fs, "gun", smooth=60)


def bolt(b, m, r=.06, mat="gun", h=.7):
    """Hexagon bolt head, 28 triangles."""
    with b.at(m):
        b.lathe([(r * 1.06, 0), (r * 1.02, r * h), (r * .74, r * (h + .17))], segs=6, mat=mat, caps=(False, True), smooth=10)


def rline(b, p, q, nrm, step=.30, r=.042, mat="gun", n=5, ends=True):
    """Row of rivets from p to q."""
    p, q, nrm = V(p), V(q), V(nrm)
    k = max(1, round((q - p).length / step))
    for i in range(k + 1) if ends else range(1, k):
        o = p.lerp(q, i / k)
        rv(b, aim(o, o + nrm), r, mat, n)


def rring(b, r, z, k, size=.042, mat="gun", up=False, a0=0, arc=360, n=5):
    """Rivets around local Z, heads outwards or (up) along +Z."""
    for i in range(k):
        m = R("Z", a0 + arc * i / (k if arc >= 360 else max(1, k - 1))) @ T(r, 0, z)
        rv(b, m if up else m @ R("Y", 90), size, mat, n)


def hp(b, P, us, vs, rows="", step=.32, r=.042, rmat="gun", t=.08, trim=.10, rise=.024, bevel=.012, mat="iron", tmat="iron", sides="LRTB",
       smooth=24, back=False, flip=False, inlay=False, **k):
    """Heavy riveted plate. `rows` puts a line of rivets on the raised border of those sides."""
    if isinstance(P, list):
        P = net(P)
    at = b.plate(P, us=us, vs=vs, t=t, trim=trim, rise=rise, bevel=bevel, mat=mat, tmat=tmat, sides=sides, smooth=max(smooth, 42), back=back, flip=flip, inlay=inlay, **k)
    w = trim if trim else .11
    for sd in rows:
        def line(x, d=0.0):
            return {"T": (x, d), "B": (x, 1 - d), "L": (d, x), "R": (1 - d, x)}[sd]
        pts = [P(*line(i / 24)) for i in range(25)]
        acc = [0]
        for p, q in zip(pts, pts[1:]):
            acc.append(acc[-1] + (q - p).length)
        L = acc[-1]
        f = pl(list(zip(acc, [i / 24 for i in range(25)])))
        k_ = max(1, round((L - w) / step))
        for i in range(k_ + 1):
            x = f(w * .5 + (L - w) * i / k_)
            o, c = P(*line(x)), P(*line(x, .5))
            d = w * .5 / max((c - o).length * 2, 1e-3)
            rv(b, at(*line(x, min(d, .4)), rise if trim and sd in sides else 0), r, rmat)
    return at


def bl(b, rows, mat="iron", mats=None, caps=(True, True), bevel=.02, smooth=25, angle=30):
    """Chamfered block loft; rows bottom to top: (z, half width, front, back, corner[, cx, cy])."""
    rings = []
    for row in rows:
        z, w, f, k, c = row[:5]
        cx, cy = (tuple(row[5:]) + (0, 0))[:2]
        rings.append([V((x + cx, y + cy, z)) for x, y in ((-w + c, -f), (w - c, -f), (w, -f + c), (w, k - c), (w - c, k), (-w + c, k), (-w, k - c), (-w, -f + c))])
    return b.loft(rings, mat=mat, mats=mats, caps=caps, bevel=bevel, smooth=smooth, angle=angle)


def drum(b, m, prof, mats, segs=18, bevel=0, caps=(True, True), smooth=35):
    with b.at(m):
        return b.lathe(prof, segs=segs, mats=mats, caps=caps, bevel=bevel, smooth=smooth, angle=40)


def teeth(b, r, n, w, h, z0, z1, mat="gun"):
    """Teeth on a ring around local Z: boxes without a back."""
    for i in range(n):
        with b.at(R("Z", 360 * i / n)):
            v = [(r - .02, -w * .62, z0), (r - .02, w * .62, z0), (r - .02, w * .62, z1), (r - .02, -w * .62, z1),
                 (r + h, -w * .36, z0), (r + h, w * .36, z0), (r + h, w * .36, z1), (r + h, -w * .36, z1)]
            pc = b.add(v, [[4, 5, 6, 7], [0, 1, 5, 4], [3, 7, 6, 2], [1, 2, 6, 5], [0, 4, 7, 3]], mat, smooth=10)
            pc["edge"][0] = 1


def gear(b, m, r, n, w, mat="gun", hub="brass", spokes=5):
    """Spoked gear wheel centred on m, local Z is the axle."""
    d = 2 * math.pi * r / n * .62
    ri, k = r - d, n * 4
    with b.at(m):
        ang = [2 * math.pi * (i + x) / n for i in range(n) for x in (-.33, -.17, .17, .33)]
        rad = [q for _ in range(n) for q in (ri, r, r, ri)]
        c = ri * .78

        def ring(z, inner):
            return [V(((c if inner else q) * math.cos(a), (c if inner else q) * math.sin(a), z)) for a, q in zip(ang, rad)]
        pc = b.loft([ring(-w / 2, 0), ring(w / 2, 0), ring(w / 2, 1), ring(-w / 2, 1)], mat=mat, caps=(False, False), smooth=20)
        for i in range(k):                       # tooth tips are worn bright
            if i % 4 == 1:
                pc["edge"][i] = 1
        for i in range(spokes):
            with b.at(R("Z", 360 * i / spokes), T(c * .58, 0, 0)):
                b.box((c * .98, r * .17, w * .62), mat=mat, bevel=0)
        b.lathe([(r * .26, -w * .62), (r * .26, w * .62), (r * .19, w * .76), (r * .19, w * .9), (r * .10, w * 1.0)], segs=12, mats=[mat, hub, hub, hub], caps=(False, True), smooth=30)


def pinion(b, m, r, n, w, mat="brass"):
    with b.at(m, T(0, 0, -w / 2)):
        d = 2 * math.pi * r / n * .55
        o = []
        for i in range(n):
            for x, q in ((-.33, r - d), (-.15, r), (.15, r), (.33, r - d)):
                a = 2 * math.pi * (i + x) / n
                o.append((q * math.cos(a), q * math.sin(a)))
        b.prism(o, w, mat=mat, bevel=0, back=False)
        b.lathe([(r * .4, w), (r * .4, w * 1.25), (r * .22, w * 1.35)], segs=8, mat="gun", caps=(False, True))


def ring_wheel(b, m, r, t=.018, mat="brass", spokes=4):
    """Hand wheel, +Z outwards, hub at the origin."""
    with b.at(m):
        n, k = 12, 4
        vs, fs = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            for j in range(k):
                c = 2 * math.pi * (j + .5) / k
                q = r + t * math.cos(c)
                vs.append((q * math.cos(a), q * math.sin(a), r * .28 + t * math.sin(c)))
        for i in range(n):
            for j in range(k):
                i2, j2 = (i + 1) % n, (j + 1) % k
                fs.append([i * k + j, i2 * k + j, i2 * k + j2, i * k + j2])
        b.add(vs, fs, mat, smooth=60)
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            b.cyl((0, 0, r * .30), (r * math.cos(a), r * math.sin(a), r * .28), t * .8, segs=4, mat=mat, bevel=0, caps=(False, False))
        b.lathe([(t * 1.6, 0), (t * 1.6, r * .42), (t * .8, r * .48)], segs=6, mat="gun", caps=(False, True))


def gauge(b, m, r=.14):
    """Pressure gauge, +Z outwards, +Y up."""
    with b.at(m):
        b.lathe([(r, 0), (r, r * .55), (r * .84, r * .66), (r * .80, r * .46)], segs=14, mat="brass", caps=(False, False), smooth=30)
        b.lathe([(r * .80, r * .46), (0, r * .46)], segs=14, mat="ivory2", caps=(False, False))
        b.add([(-r * .05, -r * .16, r * .52), (r * .05, -r * .16, r * .52), (r * .50, r * .48, r * .52)], [[0, 1, 2]], "crimson")
        b.lathe([(r * .09, r * .46), (r * .05, r * .58)], segs=5, mat="brass", caps=(False, True))


def lamp(b, m, r=.12):
    """Caged amber lantern, +Z outwards."""
    with b.at(m):
        b.lathe([(r * 1.25, 0), (r * 1.25, r * .5), (r, r * .6)], segs=10, mat="brass", caps=(False, False))
        b.lathe([(r * .86, r * .5), (r * .80, r * 1.5), (0, r * 2.0)], segs=10, mat="glow_gold", caps=(False, False))
        for i in range(4):
            with b.at(R("Z", 45 + 90 * i)):
                b.tube([(r, 0, r * .5), (r, 0, r * 1.6), (0, 0, r * 2.25)], r * .08, segs=4, mat="gun", caps=(False, False))


def ladder(b, p, q, out, w=.44, step=.30, off=.16, mat="gun"):
    """Maintenance ladder from p up to q, standing off the surface along `out`."""
    p, q, out = V(p), V(q), V(out).normalized()
    d = (q - p).normalized()
    x = d.cross(out).normalized() * (w / 2)
    o = out * off
    for s in (-1, 1):
        b.tube([p + o + x * s, q + o + x * s], .024, segs=5, mat=mat)
    k = int((q - p).length / step)
    for i in range(k + 1):
        c = p + d * (i * step + .12) + o
        if (c - q - o).dot(d) < 0:
            b.cyl(c - x, c + x, .017, segs=4, mat="steel" if i % 3 else mat, bevel=0, caps=(False, False))
        if i % 4 == 1:
            for s in (-1, 1):
                b.cyl(c + x * s - o * 1.1, c + x * s, .020, segs=4, mat=mat, bevel=0, caps=(False, False))


def hatch(b, m, w=.62, h=.80, wheel=True, mat="gun"):
    """Maintenance hatch a person fits through: +Z outwards, +Y up."""
    def o(k, c=.13):
        x, y = w / 2 * k, h / 2 * (1 - (1 - k) * w / h)
        return [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    with b.at(m):
        b.prism(o(1.22, .16), .030, mat="gun", bevel=.008, back=False)
        b.prism(o(1.0), .075, mat=mat, bevel=.012, back=False)
        for i, (x, y) in enumerate(o(1.13, .15)):
            rv(b, T(x, y, .030), .020)
        for s in (-1, 1):
            b.cyl((-w * .56, s * h * .27 - .07, .07), (-w * .56, s * h * .27 + .07, .07), .030, segs=6, mat="brass", bevel=0)
            with b.at(T(-w * .36, s * h * .27, .082)):
                b.box((w * .42, .06, .02), mat="brass", bevel=0)
        if wheel:
            ring_wheel(b, T(w * .08, 0, .07), w * .24, .016)


def patch(b, m, w=.42, h=.34, mat="rust"):
    """Riveted repair plate, +Z outwards."""
    with b.at(m):
        o = [(-w / 2 + .05, -h / 2), (w / 2 - .05, -h / 2), (w / 2, -h / 2 + .05), (w / 2, h / 2 - .05), (w / 2 - .05, h / 2), (-w / 2 + .05, h / 2), (-w / 2, h / 2 - .05), (-w / 2, -h / 2 + .05)]
        b.prism(o, .030, mat=mat, bevel=.006, back=False)
        for x in (-1, 0, 1):
            for y in (-1, 1):
                rv(b, T(x * (w / 2 - .055), y * (h / 2 - .055), .030), .024, "gun")


def chain(b, pts, link=.17, r=.020, mat="gun"):
    """Hanging chain along pts: real links, every second one turned by 90 degrees."""
    line = bezier(pts, 8)
    acc = [0]
    for p, q in zip(line, line[1:]):
        acc.append(acc[-1] + (q - p).length)
    fx = [pl(list(zip(acc, [p[i] for p in line]))) for i in range(3)]
    step = link * .72
    n = int(acc[-1] / step)
    for i in range(n):
        p, q = [V([f(s) for f in fx]) for s in (i * step, (i + 1) * step)]
        c, d = (p + q) / 2, q - p
        with b.at(aim(c, c + d, up=(0, -1, 0)), R("Z", 90 * (i % 2))):
            path = []
            hw, hl = link * .30, link * .5
            for x, z in ((1, .45), (.62, .92), (-.62, .92), (-1, .45), (-1, -.45), (-.62, -.92), (.62, -.92), (1, -.45)):
                path.append(V((x * hw, 0, z * hl)))
            k = len(path)
            vs, fs = [], []
            for a in range(k):
                t = (path[(a + 1) % k] - path[a - 1]).normalized()
                nn = V((t.z, 0, -t.x))
                vs += [path[a] + nn * r, path[a] + V((0, r, 0)), path[a] - nn * r, path[a] - V((0, r, 0))]
            for a in range(k):
                for j in range(4):
                    a2, j2 = (a + 1) % k, (j + 1) % 4
                    fs.append([a * 4 + j, a * 4 + j2, a2 * 4 + j2, a2 * 4 + j])
            b.add(vs, fs, mat, smooth=60)
    return line[-1]


def hook(b, p, k=1.0):
    """Crane hook below p."""
    with b.at(T(*p), S(k)):
        b.lathe([(.07, -.16), (.07, 0), (.03, .03)], segs=8, mat="brass", caps=(True, True))
        pts = [(0, 0, -.14), (0, 0, -.26), (.10, 0, -.36), (.13, 0, -.50), (.02, 0, -.62), (-.11, 0, -.56), (-.14, 0, -.44)]
        L = bezier(pts, 2)
        b.tube(L, [lerp(.040, .052, min(1, i / 8)) if i < 8 else lerp(.052, .010, (i - 8) / (len(L) - 9)) for i in range(len(L))], segs=6, mat="steel")


def collar(b, line, i, r, mat="brass", w=.10, n=10):
    """Screwed collar at index i of a sampled pipe."""
    d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
    with b.at(aim(line[i] - d * w / 2, line[i] + d)):
        b.lathe([(r * 1.02, 0), (r * 1.40, w * .15), (r * 1.40, w * .85), (r * 1.02, w)], segs=n, mat=mat, caps=(False, False), smooth=20)


def ram(b, n, key, r, dx=0.0, split=.56, body="gun", cap="brass", part="ab", snapped=False):
    """Piston between two bones: cylinder on ram_<key>a, rod on ram_<key>b. Call it in the leg frame."""
    _, p, _, q = rams(n)[key]
    p, q = p + V((dx, 0, 0)), q + V((dx, 0, 0))
    L = (q - p).length
    c = L * split
    if "a" in part:
        with b.bone(f"ram_{key}a_{n}"), b.at(aim(p, q)):
            b.lathe([(r * .6, -r * .5), (r, 0), (r, r * .5), (r * 1.14, r * .55), (r * 1.14, r * 1.05), (r, r * 1.1), (r, c - r * 1.1), (r * 1.2, c - r), (r * 1.2, c - r * .25), (r * .9, c)], segs=12,
                    mats=[body, body, body, cap, cap, body, body, cap, cap], smooth=30)
            b.cyl((-r * .95, 0, -r * .3), (r * .95, 0, -r * .3), r * .62, segs=10, mat="dark", bevel=0)
            if snapped:
                b.lathe([(r * .72, c), (0, c - r * .6)], segs=10, mat="heat", caps=(False, False))
    if "b" in part:
        with b.bone(f"ram_{key}b_{n}"), b.at(aim(q, p)):
            z = L * .30 if snapped else L * .72
            b.lathe([(r * .62, 0), (r * .62, z)], segs=10, mat="steel", caps=(False, not snapped), smooth=40)
            b.cyl((-r * .9, 0, 0), (r * .9, 0, 0), r * .78, segs=10, mat="dark", bevel=0)
            b.lathe([(r * .80, r * .5), (r * .80, r * .95), (r * .62, r)], segs=10, mat=cap, caps=(False, False))
            if snapped:
                with b.at(T(0, 0, z)):
                    petals(b, r * .62, 8, .16, .03, 5, "steel")


# ------------------------------------------------------------------ damage
def petals(b, r, n, length, curl, seed, mat="copper", deep=.3, thick=.018, hot=None):
    """Burst end of a tube around local Z: n strips of sheet, torn apart and curled outwards, dark inside.

    curl: bend radius of the strips; hot: surface deep in the tube, seen only when looking into it."""
    rnd = random.Random(seed)
    cuts = [2 * math.pi * (i + rnd.uniform(-.42, .42)) / n for i in range(n)]
    for i in range(n):
        a0, a1 = cuts[i], cuts[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
        L, rho = length * rnd.choice((.30, .55, .85, 1.1)) * rnd.uniform(.85, 1.15), curl * rnd.uniform(.8, 2.4)
        tip = pl([(0, rnd.uniform(.70, 1.05)), (.35, rnd.uniform(.72, 1)), (.7, rnd.uniform(.80, 1.05)), (1, rnd.uniform(.66, 1))])

        def P(u, v, a0=a0, a1=a1, L=L, rho=rho, tip=tip):
            q = 1 - v
            x = q * L * tip(u)
            f = x / rho
            m, h = (a0 + a1) / 2, (a1 - a0) / 2
            k = r + rho * (1 - math.cos(f))
            a = m + (2 * u - 1) * h * (r / k) ** .55 * (1 - .05 * q)      # copper stretches a little, it does not grow
            return V((k * math.cos(a), k * math.sin(a), rho * math.sin(f)))
        k_ = max(4, int(math.degrees(a1 - a0) / 24) + 1)
        b.plate(P, us=k_, vs=[0, .3, .65, 1], t=thick, mat=mat, back_mat="rust", bevel=0, smooth=35, inlay=False)
    k = max(8, n * 2)
    b.lathe([(r - thick, -deep), (r - thick, .01)][::-1], segs=k, mat="rubber", caps=(False, False))
    b.lathe([(r - thick, -deep), (0, -deep * .96)], segs=k, mat=hot or "rubber", caps=(False, False))


def ripped(b, P, edge, seed, us, vs, deep=.35, curl=.35, n=5, length=.45, flip=False, rows="", **k):
    """Armour plate torn along one edge (T, B, L, R): the sheet splits into n tongues that curl outwards.

    deep: share of the plate that is gone, curl: bend radius, length: of the tongues in metres."""
    if isinstance(P, list):
        P = net(P)
    rnd = random.Random(seed)
    side = edge in "LR"
    low = edge in "LT"

    def at(x, d):                       # x along the torn edge, d = 0 at the edge .. 1 at the far side
        d = d if low else 1 - d
        return P(d, x) if side else P(x, d)
    lim = (deep, 1) if low else (0, 1 - deep)
    base = (lambda u, v: P(lerp(*lim, u), v)) if side else (lambda u, v: P(u, lerp(*lim, v)))
    place = hp(b, base, us, vs, sides="LRTB".replace(edge, ""), rows=rows, back=True, back_mat="rust", flip=flip, **k)
    t, mat = k.get("t", .08), k.get("mat", "iron")
    xs = [0] + [(i + rnd.uniform(-.25, .25)) / n for i in range(1, n)] + [1]
    for x0, x1 in zip(xs, xs[1:]):
        L, rho = length * rnd.uniform(.35, 1.1), curl * rnd.uniform(.6, 2.2)
        tip = pl([(0, rnd.uniform(.62, 1.05)), (.3, rnd.uniform(.7, 1)), (.65, rnd.uniform(.78, 1.05)), (1, rnd.uniform(.6, 1))])

        def Q(u, v, x0=x0, x1=x1, L=L, rho=rho, tip=tip):
            e, d = (v, u) if side else (u, v)
            q = 1 - d if low else d                 # 0 at the fold, 1 at the tip
            m, h = (x0 + x1) / 2, (x1 - x0) / 2 * (1 - .06 * q)
            x = m + (2 * e - 1) * h
            o, c = at(x, deep), at(m, deep)
            away = (at(m, max(0, deep - .04)) - c).normalized()
            across = (at(min(1, m + .03), deep) - at(max(0, m - .03), deep)).normalized()
            nrm = place_normal(P, m, deep if low else 1 - deep, side, flip)
            away = (away - across * away.dot(across)).normalized()
            s = q * L * tip(e)
            return o + away * (rho * math.sin(s / rho)) + nrm * (rho * (1 - math.cos(s / rho)))
        b.plate(Q, us=[0, .3, .65, 1], vs=[0, .33, .66, 1], t=t * .8, mat=mat, back_mat="rust", bevel=.007, smooth=30, flip=flip, inlay=False)
    return place


def place_normal(P, x, d, side, flip):
    e = .01
    u, v = (d, x) if side else (x, d)
    u, v = min(max(u, e), 1 - e), min(max(v, e), 1 - e)
    return ((P(u, v + e) - P(u, v - e)).cross(P(u + e, v) - P(u - e, v))).normalized() * (-1 if flip else 1)


def flange(b, line, i, r, bolts=0, w=.06, mat="brass", hot=False, segs=10):
    """Bolted pipe flange with its gasket seam at index i of a sampled pipe."""
    d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
    with b.at(aim(line[i], line[i] + d)):
        g = .010
        b.lathe([(r * 1.02, -w * 1.1), (r * 1.66, -w * .9), (r * 1.66, -g), (r * 1.30, -g), (r * 1.30, g), (r * 1.66, g), (r * 1.66, w * .9), (r * 1.02, w * 1.1)], segs=segs,
                mats=[mat, mat, mat, "heat" if hot else "rubber", mat, mat, mat], caps=(False, False), smooth=20)
        for j in range(bolts):
            with b.at(R("Z", 360 * j / bolts), T(r * 1.45, 0, 0)):
                b.lathe([(.017, -w * 1.35), (.017, w * 1.35)], segs=5, mat="gun", smooth=10)


def rib(b, pts, t, mat="iron", bevel=.008):
    """Gusset web in the local plane y = 0; outline as (x, z)."""
    with b.at(T(0, t / 2, 0), R("X", 90)):
        b.prism(pts, t, mat=mat, bevel=bevel)


# ------------------------------------------------------------------ body: the anvil
def face_outline(w, y0, y1, c):
    return [(-w + c, y0), (w - c, y0), (w, y0 + c), (w, y1 - c), (w - c, y1), (-w + c, y1), (-w, y1 - c), (-w, y0 + c)]


WAIST = smooth_fn([(4.50, 1.96), (4.72, 1.72), (5.10, 1.30), (5.55, 1.12), (6.00, 1.12), (6.35, 1.32), (6.60, 1.66), (6.72, 1.78)])


def body(b):
    with b.bone("body"):
        anvil(b)
        furnace(b)
        flanks(b)
        stern(b)
        belly(b)
    for s in sides(b):
        door(b, s)


def anvil(b):
    # core between the plates
    with b.hidden():
        bl(b, [(4.46, 1.30, 1.95, 2.4, .3), (5.2, 1.04, 1.95, 2.2, .3), (6.0, 1.00, 1.95, 2.2, .3), (6.74, 1.55, 1.95, 2.6, .3)], "dark", bevel=0, caps=(False, False))
    # foot plate with the lower bearings of the hips
    bl(b, [(4.00, 1.84, 2.66, 2.66, .34), (4.08, 2.04, 2.88, 2.88, .36), (4.42, 2.04, 2.88, 2.88, .36), (4.50, 1.96, 2.80, 2.80, .34)], "iron", bevel=.018)
    for y in (-2.89, 2.89):
        for z in (4.17, 4.33):
            rline(b, (-1.60, y, z), (1.60, y, z), (0, y, 0), .32, .040, "iron")
    for s in (-1, 1):
        rline(b, (s * 2.05, -2.4, 4.25), (s * 2.05, 2.4, 4.25), (s, 0, 0), .40, .050, "iron")
    # slab and steel striking face
    bl(b, [(6.70, 1.62, 2.95, 3.00, .42), (6.80, 1.86, 3.16, 3.20, .45), (7.16, 1.86, 3.16, 3.20, .45), (7.20, 1.80, 3.10, 3.14, .44)], "iron", bevel=.025)
    bl(b, [(7.18, 1.90, 3.20, 3.24, .40), (7.22, 1.96, 3.26, 3.30, .42), (7.44, 1.96, 3.26, 3.30, .42), (7.50, 1.88, 3.18, 3.22, .40)], "steel", bevel=.028)
    for s in (-1, 1):
        rline(b, (s * 1.87, -2.6, 6.98), (s * 1.87, 2.6, 6.98), (s, 0, 0), .40, .05, "gun")
    rline(b, (-1.3, -3.17, 6.92), (1.3, -3.17, 6.92), (0, -1, 0), .37, .05, "gun")
    # marks of the trade on the striking face: hardy hole, pritchel hole, seams of the face plates
    for m, o, c in ((T(.95, 2.55, 7.495), [(-.17, -.17), (.17, -.17), (.17, .17), (-.17, .17)], .17), (T(-.95, 2.55, 7.495), [(.11 * math.cos(i * math.pi / 4), .11 * math.sin(i * math.pi / 4)) for i in range(8)], .11)):
        with b.at(m):
            b.prism([(x * 1.35, y * 1.35) for x, y in o], .020, mat="gun", bevel=.006, back=False)
            b.prism(o, .024, mat="rubber", bevel=0, back=False)
    for y in (2.05,):
        with b.at(T(0, y, 7.498)):
            b.box((3.70, .035, .012), mat="dark", bevel=0)
    for x, y in ((-1.62, -.25), (-1.62, 1.55), (1.62, -.25), (1.62, 1.55), (-1.62, 2.55), (1.62, 2.55)):
        bolt(b, T(x, y, 7.495), .075, "gun", .5)
    # turntable of the torso
    with b.at(T(0, CY, 7.49)):
        b.lathe([(1.34, 0), (1.34, .05), (1.24, .08), (1.24, .18), (1.16, .22), (1.0, .22)], segs=28, mats=["gun", "gun", "brass", "brass", "dark"], caps=(False, True), smooth=30)
        teeth(b, 1.24, 30, .15, .10, .055, .17, "gun")
    # horn
    def sec(y, w, top, bot):
        o = []
        for i in range(16):
            a = 2 * math.pi * i / 16
            c, s = math.cos(a), math.sin(a)
            k = (abs(c) ** 2.5 + abs(s) ** 2.5) ** (-1 / 2.5) if s > 0 else 1
            zc = lerp(bot, top, .62)
            o.append(V((-w * c * k, y, zc + s * k * ((top - zc) if s > 0 else (zc - bot)))))
        return o
    rows = [(3.02, .96, 7.44, 5.98), (3.30, .93, 7.45, 6.10), (3.75, .82, 7.45, 6.34), (4.25, .65, 7.455, 6.62), (4.75, .44, 7.47, 6.92), (5.15, .23, 7.49, 7.20), (5.36, .09, 7.49, 7.38), (5.42, .02, 7.47, 7.44)]
    b.loft([sec(*r) for r in rows], mat="steel", smooth=40, caps=(False, True))
    b.loft([sec(y, w, t, bo) for y, w, t, bo in ((3.14, .98, 7.47, 6.00), (3.17, 1.08, 7.54, 5.93), (3.40, 1.06, 7.54, 6.00), (3.43, .92, 7.47, 6.14))], mats=["gun", "gun", "gun"], smooth=25, caps=(False, False), bevel=.012, angle=50)
    for i in range(9):
        a = math.radians(190 + 20 * i)
        zc = lerp(5.97, 7.54, .62)
        p = V((-1.07 * math.cos(a), 3.285, zc + math.sin(a) * (zc - 5.97)))
        rv(b, aim(p, p + V((-math.cos(a), .05, math.sin(a)))), .05, "gun")


def arch(k, y, z0=4.94, hw=.72, zc=5.62, n=20):
    """Outline of the furnace mouth, counter-clockwise seen from the front, k metres larger."""
    out = []
    w, lo = hw + k, z0 - k
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n - math.pi / 2
        c, s = math.cos(a), math.sin(a)
        if s >= 0:
            out.append(V((w * c, y, zc + w * s)))
        else:
            q = min(w / max(abs(c), 1e-6), (zc - lo) / abs(s))
            out.append(V((q * c, y, zc + q * s)))
    return out


def rect_ring(y, w, lo, hi, zc=5.62, n=20):
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n - math.pi / 2
        c, s = math.cos(a), math.sin(a)
        q = min(w / max(abs(c), 1e-6), ((hi - zc) if s > 0 else (zc - lo)) / max(abs(s), 1e-6))
        out.append(V((q * c, y, zc + q * s)))
    return out


def furnace(b):
    """Fire box between the front legs; the two barred doors hang on their own bones."""
    F = -2.98
    b.loft([rect_ring(-1.7, .98, 4.50, 6.74), rect_ring(F + .05, .98, 4.50, 6.74), rect_ring(F, .93, 4.55, 6.70), arch(.0, F), arch(-.02, -1.98)], mats=["iron", "gun", "iron", "dark"], caps=(False, False), smooth=20)
    n = 20
    back = arch(-.02, -2.0)
    b.add(back, [list(range(n))], "rubber")
    # bed of coals, banked up towards the back: a hot sheet, seen only in the gaps between black lumps
    rnd = random.Random(4)
    bed = lambda x, t: 4.93 + .62 * t ** 1.3 * (1 - .45 * (x / .71) ** 2)
    nx, ny = 6, 5
    b.add([(lerp(-.71, .71, i / (nx - 1)), lerp(-2.92, -2.03, j / (ny - 1)), bed(lerp(-.71, .71, i / (nx - 1)), j / (ny - 1)) + rnd.uniform(-.02, .02)) for j in range(ny) for i in range(nx)],
          [[j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i] for j in range(ny - 1) for i in range(nx - 1)], "heat", smooth=60)
    for i in range(29):
        x, t = -.62 + 1.24 * ((i * .618) % 1), (i + .5) / 29
        r = rnd.uniform(.075, .135)
        with b.at(T(x, lerp(-2.90, -2.06, t), bed(x, t) + r * .25), R("Z", rnd.uniform(0, 90)), R("X", rnd.uniform(0, 90))):
            b.lathe([(r * .55, -r * .62), (r, -r * .1), (r * .8, r * .45)], segs=6, mat="rubber" if i % 9 else "glow_gold", smooth=8)
    # brass arch with rivets
    ring = [arch(.02, F - .01), arch(.02, F - .10), arch(.13, F - .10), arch(.17, F - .01)]
    b.loft(ring[::-1], mat="brass", caps=(False, False), smooth=30, bevel=.010, angle=50)
    for i, p in enumerate(arch(.085, F - .10)):
        rv(b, aim(p, p + V((0, -1, 0))), .034, "gun")
    # sill and tap spout with a tongue of slag
    with b.at(T(0, F - .16, 4.80)):
        b.box((1.90, .42, .13), mat="gun", bevel=.018)
    for s in (-1, 1):
        with b.at(T(s * .86, F - .10, 4.64)):
            b.box((.12, .24, .24), mat="gun", bevel=.014, taper=(1, 1.5))
        with b.at(T(s * .30, F - .46, 4.78) @ R("X", 9)):
            b.box((.10, .42, .24), mat="gun", bevel=.014)
    with b.at(T(0, F - .46, 4.72) @ R("X", 9)):
        b.box((.56, .44, .08), mat="gun", bevel=.01)
        crust(b, -.22, .22, .20, .045, 7)
    # cheeks beside the mouth
    for s in sides(b):
        for x, z in [(.84, z) for z in (6.10, 6.30, 6.50)] + [(.64, z) for z in (6.38, 6.56)] + [(.44, 6.56), (.24, 6.56), (.04, 6.56)]:
            rv(b, aim((x, F - .002, z), (x, F - 1, z)), .030, "iron")       # stay bolts
        b.cyl((.80, F - .08, 4.90), (.80, F - .08, 6.0), .035, segs=8, mat="gun", bevel=0)
        for z in (4.98, 5.42, 5.86):
            with b.at(T(.84, F - .04, z)):
                b.box((.10, .14, .10), mat="gun", bevel=.01)
    # name plate with the sign of the army on the front edge of the slab
    with b.at(T(0, -3.18, 6.98) @ R("X", 90)):
        o = [(-.62, -.15), (-.52, -.19), (.52, -.19), (.62, -.15), (.62, .10), (.52, .15), (-.52, .15), (-.62, .10)]
        b.prism(o, .05, mat="brass", bevel=.010, back=False)
        b.prism([(x * .90, y * .74) for x, y in o], .056, mat="dark", bevel=0, back=False)
        rune(b, .25, .075, place=T(0, -.02, 0), mat="brass")
        for s in (-1, 1):
            with b.at(T(s * .30, -.02, .05)):
                b.box((.28, .035, .03), mat="brass", bevel=0)
    for s in (-1, 1):
        b.cyl((s * 1.12, -3.20, 6.66), (s * 1.12, -3.34, 6.66), .05, segs=8, mat="gun", bevel=0)
        lamp(b, T(s * 1.12, -3.34, 6.64) @ R("X", 180), .085)


def crust(b, y0, y1, w, z, seed, along="Y"):
    """Slag in a runner: cooled crust in slabs on both sides of a narrow hot seam. Local Y runs down the channel."""
    rnd = random.Random(seed)
    b.add([(-w, y0, z + .012), (w, y0, z + .012), (w, y1, z + .012), (-w, y1, z + .012)], [[0, 1, 2, 3]], "heat")
    n = max(2, round((y1 - y0) / .26))
    for sd in (-1, 1):
        e = [.006 + rnd.uniform(0, .030) for _ in range(n + 1)]
        ys = [y0] + [lerp(y0, y1, (i + rnd.uniform(-.25, .25)) / n) for i in range(1, n)] + [y1]
        for i in range(n):
            g, h = .008, rnd.uniform(.03, .06)
            o = [(sd * w, ys[i] + g), (sd * e[i], ys[i] + g), (sd * (e[i + 1] + rnd.uniform(-.01, .02)), ys[i + 1] - g), (sd * w, ys[i + 1] - g)]
            with b.at(T(0, 0, z)):
                b.prism(o, h, mat="iron" if (i + sd) % 3 else "rubber", bevel=0, back=False, taper=.93)


def door(b, s):
    """One leaf of the furnace door (authored for the left side)."""
    F = -3.01
    with b.bone(f"door_{s}"):
        pts = [(.025, 4.97), (.34, 4.97), (.70, 4.97), (.70, 5.62), (.665, 5.86), (.55, 6.08), (.38, 6.23), (.20, 6.30), (.025, 6.32), (.025, 5.62)]
        cx, cz = .36, 5.60

        def o(k, y):
            return [V((cx + (x - cx) * k, y, cz + (z - cz) * (1 - (1 - k) * .55))) for x, z in pts]
        b.loft([o(1, F + .10), o(1, F - .02), o(.97, F - .045), o(.74, F - .045), o(.72, F + .08)], mats=["gun", "gun", "iron", "dark"], caps=(False, False), smooth=20)
        for i, x in enumerate((.20, .36, .52)):
            b.cyl((x, F, 5.06), (x, F, (6.20, 6.12, 5.98)[i]), .034, segs=6, mat="dark", bevel=0, caps=(False, False))
        for z in (5.22, 5.80):
            with b.at(T(.40, F - .065, z)):
                b.box((.72, .045, .13), mat="gun", bevel=.010)
            for x in (.12, .36, .60):
                rv(b, aim((x, F - .088, z), (x, F - 1, z)), .030, "brass")
            b.cyl((.80, F - .05, z - .11), (.80, F - .05, z + .11), .062, segs=8, mat="brass", bevel=.008)
        # latch
        with b.at(T(.085, F - .08, 5.50)):
            b.box((.09, .07, .30), mat="brass", bevel=.010)
        if s == "L":
            b.cyl((.085, F - .14, 5.42), (-.13, F - .14, 5.40), .026, segs=6, mat="steel", bevel=0)
            ring_wheel(b, aim((.36, F - .05, 5.50), (.36, F - 1, 5.50), up=(0, 0, 1)), .15, .018, "steel")


def flanks(b):
    """Side of the anvil between the legs: concave boiler plates, gear train, slag channel, valves."""
    for s in sides(b):
        left = s == "L"

        def W(y, z, off=0.0):
            return V((WAIST(z) + off, y, z))
        for (y0, y1), (z0, z1), o in (((-1.52, -.42), (6.70, 5.62), 0), ((-.50, .60), (6.70, 5.62), .03), ((.52, 1.55), (6.70, 5.62), 0),
                                      ((-1.52, .02), (5.70, 4.56), .03), ((-.06, 1.55), (5.70, 4.56), 0)):
            zs = linspace(z0, z1, 6)
            hp(b, [[W(y, z, o) for y in linspace(y0, y1, 3)] for z in zs], [0, .5, 1], linspace(0, 1, 6), t=.07, trim=.09, rise=.02, bevel=0, smooth=30, rows="LB" if z0 > 6 else "LRT", step=.30, r=.034)
        # gear train on the waist
        ax = R("Y", 90)
        gear(b, T(1.56, -.52, 5.86) @ ax, .60, 20, .15, "gun")
        gear(b, T(1.56, .36, 5.62) @ ax @ R("Z", 7), .36, 13, .15, "brass", "gun", 4)
        pinion(b, T(1.56, .84, 5.90) @ ax, .20, 9, .15, "gun")
        for y, z, r in ((-.52, 5.86, .13), (.36, 5.62, .09), (.84, 5.90, .07)):
            b.cyl((1.0, y, z), (1.5, y, z), r, segs=10, mat="dark", bevel=0, caps=(False, False))
        # bearing bridge over the axles
        b.loft([[V((1.70 + dx, y, z + dz)) for dx, dz in ((0, -.055), (.10, -.055), (.10, .055), (0, .055))] for y, z in ((1.06, 6.06), (.84, 5.90), (.36, 5.62), (-.52, 5.86), (-.80, 6.02))], mat="iron", bevel=.010, smooth=10)
        for y, z in ((-.52, 5.86), (.36, 5.62), (.84, 5.90)):
            b.cyl((1.69, y, z), (1.82, y, z), .125, segs=12, mat="iron", bevel=0)
            bolt(b, T(1.82, y, z) @ ax, .065, "brass", .7)
        for y, z in ((-.84, 6.06), (1.10, 6.08)):
            b.cyl((1.10, y, z), (1.80, y, z), .07, segs=8, mat="gun", bevel=0)
        # crank rod from the big wheel
        b.cyl((1.66, -.52 + .36, 5.86 - .22), (1.70, .34, 4.98), .045, segs=8, mat="steel", bevel=0)
        b.cyl((1.60, -.16, 5.64), (1.72, -.16, 5.64), .085, segs=10, mat="brass", bevel=.01)
        b.cyl((1.50, .34, 4.98), (1.78, .34, 4.98), .09, segs=10, mat="brass", bevel=.01)
        # lugs of the yaw pistons
        for y in (-.52, .52):
            for dx in (-.17, .17):
                with b.at(T(1.62 + dx, y, 4.66)):
                    b.box((.07, .26, .36), mat="gun", bevel=.012, taper=(1, .6))
        # slag channel below the steel face, with a spout
        b.loft([[V((x, y, z)) for x, z in ((1.82, 6.70), (2.16, 6.74), (2.16, 6.92), (2.10, 6.92), (2.10, 6.80), (1.82, 6.80))] for y in (1.42, -1.42)], mat="gun", bevel=.008, smooth=10)
        with b.at(T(1.965, 0, 6.795)):
            crust(b, -1.36, 1.36, .135, .02, 11 if left else 23)
        for y in (-1.15, -.55, .55, 1.15):
            with b.at(T(2.13, y, 6.80)):
                b.box((.13, .08, .30), mat="gun", bevel=.010)
            rv(b, T(2.195, y, 6.84) @ ax, .030, "gun")
        with b.at(T(2.24, 0, 6.76) @ R("Y", 14)):         # spout
            b.box((.36, .36, .05), mat="gun", bevel=.008)
            for dy in (-.17, .17):
                with b.at(T(0, dy, .08)):
                    b.box((.36, .05, .18), mat="gun", bevel=.008)
            with b.at(R("Z", 90)):
                crust(b, -.18, .18, .145, .03, 5)
        # relief valve on the flank
        with b.at(T(1.90, 1.02, 7.34) @ R("Y", 90)):
            b.lathe([(.13, 0), (.13, .08), (.08, .10), (.08, .24), (.12, .26), (.12, .34), (.09, .35), (.07, .24)], segs=10, mats=["brass", "brass", "copper", "brass", "brass", "brass", "rubber"], caps=(False, True))
        if left:
            ladder(b, (1.90, 1.28, 4.55), (1.90, 1.28, 6.66), (1, 0, 0), off=.14)
            gauge(b, T(1.74, -1.20, 6.28) @ R("Y", 90) @ R("Z", 90) @ R("X", -25), .15)
            gauge(b, T(1.60, -1.20, 5.96) @ R("Y", 90) @ R("Z", 90), .12)
            ring_wheel(b, T(1.38, -1.20, 5.42) @ R("Y", 90), .20, .022, "crimson")
        else:
            with b.at(MIRROR):
                hatch(b, T(-1.30, 1.08, 5.28) @ R("Y", -90 + 28) @ R("Z", -90) @ R("X", 0), .50, .62)
            gauge(b, T(1.74, -1.20, 6.28) @ R("Y", 90) @ R("Z", 90) @ R("X", -25), .15)
            ring_wheel(b, T(1.38, -1.20, 5.42) @ R("Y", 90), .20, .022, "crimson")
        # feed pipes along the waist
        line = bezier([(1.55, -1.36, 6.64), (1.46, -1.38, 6.20), (1.24, -1.34, 5.70), (1.46, -1.30, 5.08), (1.78, -1.16, 4.62)], 4)
        b.tube(line, .062, segs=8, mat="copper")
        for i in (3, 8, 13):
            collar(b, line, i, .062, "brass", .10, 8)


def stern(b):
    """Back of the anvil: boiler door, chains, tool rack."""
    with b.at(T(0, 1.9, 5.62) @ R("X", -90)):       # +Z towards the back, +Y up... local Y = world -Z
        b.lathe([(.96, 0), (.96, .50), (1.02, .52), (1.02, .66), (.96, .68), (.96, .84), (1.03, .86), (1.03, .98), (.90, 1.0), (.86, 1.02), (.80, 1.10), (.45, 1.22), (.20, 1.25)], segs=24,
                mats=["iron", "gun", "brass", "gun", "iron", "gun", "gun", "gun", "dark", "iron", "iron", "iron"], caps=(False, True), smooth=30)
        rring(b, 1.03, .92, 18, .036)
        rring(b, .68, 1.145, 10, .034, up=True, a0=18)
        for a in (0, 120, 240):                     # dogs that hold the door
            with b.at(R("Z", a + 90), T(.80, 0, 1.10)):
                b.box((.34, .10, .10), mat="brass", bevel=.012)
        ring_wheel(b, T(0, 0, 1.24), .30, .026)
    for s in sides(b):
        with b.at(T(1.05, 3.20, 6.72)):
            b.box((.18, .26, .16), mat="gun", bevel=.014)
        b.cyl((.95, 3.26, 6.78), (1.15, 3.26, 6.78), .05, segs=8, mat="brass", bevel=0)
    for s in sides(b):
        with b.bone(f"chain_{s}"):
            e = chain(b, [(1.05, 3.26, 6.76), (1.05, 3.27, 6.2), (1.05, 3.27, 5.30 if s == "L" else 5.62)], .20, .024)
            hook(b, e, 1.15)


def belly(b):
    """Underside, seen by everybody who stands below it."""
    bl(b, [(3.72, 1.02, 1.74, 1.74, .30), (3.80, 1.12, 1.84, 1.84, .32), (4.02, 1.20, 1.96, 1.96, .34)], "iron", bevel=.014, caps=(True, False))
    for y in (-2.30, -1.55, 1.55, 2.30):                 # cross beams carry the plate from hip to hip
        w = 1.72 if abs(y) > 2 else 1.90
        with b.at(T(0, y, 3.93)):
            b.box((2 * w, .07, .15), mat="iron", bevel=0)
        with b.at(T(0, y, 3.84)):
            b.box((2 * w, .24, .04), mat="iron", bevel=.008)
    for y in (-.75, .75):
        with b.at(T(0, y, 3.725) @ R("X", 180)):
            b.prism(face_outline(.60, -.50, .50, .12), .05, mat="gun", bevel=.010, back=False)
            b.prism(face_outline(.50, -.40, .40, .10), .055, mat="heat", bevel=0, back=False)
            for i in range(7):
                with b.at(T(-.45 + .15 * i, 0, .065)):
                    b.box((.06, .84, .05), mat="dark", bevel=0)
            for x, yy in ((-.55, -.45), (.55, -.45), (.55, .45), (-.55, .45)):
                rv(b, T(x, yy, .05), .032, "brass")
    for s in (-1, 1):
        rline(b, (s * .88, -1.5, 3.72), (s * .88, 1.5, 3.72), (0, 0, -1), .30, .034)
        pts = bezier([(s * 1.34, -2.15, 4.06), (s * 1.34, -1.90, 3.78), (s * 1.34, 0, 3.76), (s * 1.34, 1.90, 3.78), (s * 1.34, 2.15, 4.06)], 3)
        b.tube(pts, .07, segs=7, mat="copper")
        for i in (3, 6, 9):
            collar(b, pts, i, .07, "brass", .12, 8)


# ------------------------------------------------------------------ chimney
def chimney(b, broken=False):
    top = 2.95 if broken else 4.50
    with b.bone("chimney"), b.at(CHIM):
        bl(b, [(-.02, .92, .92, .92, .30), (.10, .92, .92, .92, .30), (.12, .84, .84, .84, .28), (.50, .78, .78, .78, .28), (.62, .66, .66, .66, .24)], "iron", mats=["gun", "gun", "iron", "iron"], bevel=.018)
        for i in range(4):
            with b.at(R("Z", 90 * i)):
                for x in (-.5, 0, .5):
                    bolt(b, T(x, -.88, .10), .05, "brass")
        # stoking door at the back
        with b.at(T(0, .80, .32) @ R("X", -90) @ R("Z", 180)):
            b.prism(face_outline(.34, -.19, .19, .06), .07, mat="gun", bevel=.010, back=False)
            b.prism(face_outline(.27, -.13, .13, .04), .074, mat="heat", bevel=0, back=False)
            for i in range(5):
                with b.at(T(-.20 + .10 * i, 0, .085)):
                    b.box((.035, .30, .04), mat="dark", bevel=0)
        r = lambda z: lerp(.62, .50, z / 4.5)
        prof, mats = [(.70, .60), (r(.72), .74)], ["gun"]
        zs = (1.05, 1.95, 2.85, 3.70)
        for z in zs:
            if z > top - .3:
                continue
            prof += [(r(z), z), (r(z) + .055, z + .02), (r(z) + .055, z + .16), (r(z), z + .18)]
            mats += ["iron", "gun", "brass" if z in (1.05, 2.85) else "gun", "gun"]
        prof.append((r(top - .32), top - .32 if not broken else top))
        mats.append("iron")
        if not broken:
            prof += [(.56, 4.20), (.66, 4.24), (.72, 4.30), (.72, 4.44), (.66, 4.50), (.50, 4.48), (.44, 4.30), (.42, 3.9)]
            mats += ["gun", "brass", "brass", "brass", "brass", "gun", "rubber", "rubber"]
        b.lathe(prof, segs=20, mats=mats, caps=(False, False), smooth=30)
        for z in zs:
            if z < top - .3:
                rring(b, r(z) + .055, z + .09, 12, .032)
        if broken:
            with b.at(T(0, 0, top)):
                petals(b, r(top), 7, .85, .42, 11, "iron", deep=.9, thick=.045, hot="heat")
            # the crown hangs over the side on a strip of plate
            with b.at(T(.50, .28, top + .05), R("Y", 128), R("X", 14)):
                b.lathe([(.47, .30), (.50, .42), (.66, .46), (.72, .52), (.72, .66), (.66, .72), (.50, .70), (.44, .40)], segs=20, mats=["iron", "brass", "brass", "brass", "brass", "gun", "rubber"], caps=(False, False), smooth=30)
                with b.at(T(0, 0, .32) @ R("X", 180)):
                    petals(b, .47, 6, .50, .40, 5, "iron", deep=.2, thick=.045)
        else:
            b.lathe([(.43, 4.0), (0, 4.02)], segs=14, mat="heat", caps=(False, False))
        # gallery for the crew with railing
        g = 2.30
        bent = 1 if broken else 0
        b.lathe([(r(g), g - .18), (.98, g - .02), (1.02, g - .02), (1.02, g + .05), (r(g), g + .05)], segs=20, mats=["dark", "gun", "gun", "gun"], caps=(False, False), smooth=20)
        posts = 9
        gap = 90                               # opening for the ladder at the back
        angs = [gap + 24 + (360 - 48) * i / posts for i in range(posts + 1)]

        def rail(a, h):
            k = bent * max(0, math.cos(math.radians(a - 20))) ** 2
            return V(((1.0 + .35 * k) * math.cos(math.radians(a)), (1.0 + .35 * k) * math.sin(math.radians(a)), g + h - .45 * k * h))
        for a in angs:
            b.tube([rail(a, .03), rail(a, 1.0)], .020, segs=4, mat="gun", caps=(False, True))
        for h, t in ((1.0, .024), (.55, .016)):
            b.tube([rail(x, h) for x in linspace(angs[0], angs[-1], 19)], t, segs=4, mat="brass" if h == 1 else "gun")
        for a in (0, 120, 240):
            with b.at(R("Z", a + 30)):
                b.cyl((r(g) - .02, 0, g - .62), (.94, 0, g - .04), .030, segs=5, mat="gun", bevel=0, caps=(False, False))
        ladder(b, (0, .74, .66), (0, .66 if not broken else .64, g + .6), (0, 1, 0), off=.18)
        for a in (20, 90, 160):                # safety cage: straps and hoops
            q = V((.34 * math.cos(math.radians(a)), .88 + .40 * math.sin(math.radians(a)), 0))
            b.tube([q + V((0, 0, 1.0)), q + V((0, 0, 2.0))], .014, segs=4, mat="gun", caps=(False, False))
        for z in (1.0, 1.5, 2.0):
            pts = [V((.34 * math.cos(math.radians(a)), .88 + .40 * math.sin(math.radians(a)), z)) for a in linspace(-10, 190, 9)]
            b.tube(pts, .016, segs=4, mat="gun")
        if not broken:                         # whistle
            b.cyl((.50, -.20, 2.75), (.68, -.26, 2.75), .035, segs=6, mat="brass", bevel=0)
            b.cyl((.68, -.26, 2.68), (.68, -.26, 3.20), .055, segs=8, mat="brass", bevel=.008)


# ------------------------------------------------------------------ torso
def chest_surf():
    return body_surf([(z, z, w, f, k, 0, CY) for z, w, f, k in ((7.90, .96, .84, .74), (8.30, 1.14, 1.04, .88), (8.80, 1.42, 1.24, 1.02), (9.30, 1.60, 1.30, 1.10), (9.80, 1.56, 1.14, 1.06), (10.16, 1.24, .84, .92),
                                                               (10.45, .84, .58, .68))], n=3.2)


CHEST = chest_surf()


def onx(x, z, off=0.0, surf=CHEST):
    """Point of the chest surface in front at a given x."""
    lo, hi = 0.0, 89.0
    for _ in range(24):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if surf(m, z, off).x < abs(x) else (lo, m)
    p = surf(lo, z, off)
    return V((math.copysign(p.x, x) if x else 0, p.y, z))


def breast(s_off=0.0):
    """Control net of the left breast plate; its inner edge follows the diamond of the core."""
    rows = []
    for z, x0, bulge in ((10.02, .30, .02), (9.66, .48, .09), (9.22, .74, .13), (8.84, .54, .12), (8.50, .36, .05)):
        zo = z + (.0, .0, .02, .04, .10)[len(rows)]
        rows.append([onx(x0, z, bulge), onx(lerp(x0, 1.36, .50), z, bulge + .03), CHEST(66, zo, bulge + .02), CHEST(86, zo, .03)])
    return rows


def grate(b, s, broken=False):
    """Barred shutter in front of the core; the two halves swing open on the bones chest_L / chest_R."""
    with b.bone(f"chest_{s}"):
        b.cyl((.70, -3.05, 8.74), (.70, -3.05, 9.66), .050, segs=10, mat="steel", bevel=0)
        for z in (8.80, 9.20, 9.60):
            b.cyl((.70, -3.05, z - .07), (.70, -3.05, z + .07), .090, segs=10, mat="gun", bevel=.010)
            q = onx(1.00, z, .155)
            b.loft([[p + V((0, dy, dz)) for dy, dz in ((-.035, -.06), (.05, -.06), (.05, .06), (-.035, .06))] for p in (V((.70, -3.05, z)), (V((.70, -3.05, z)) + q) / 2 + V((0, -.02, 0)), q)], mat="gun", bevel=.008, smooth=20)
            bolt(b, aim(q + V((-.06, -.034, 0)), q + V((.10, -1, 0))), .032, "gun")
        bars = (9.50, 9.30, 9.10, 8.90)
        for i, z in enumerate(bars):
            pts = [V((.70, -3.06, z)), V((.58, -3.24, z)), V((.40, -3.30, z)), V((.055, -3.31, z))]
            if broken:
                if i == 1:
                    continue
                k = (.9, 0, .55, .25)[i]
                pts = [pts[0], pts[1] + V((.05 * k, -.06 * k, 0)), pts[2] + V((.16 * k, -.22 * k, .05 * k)), pts[3] + V((.42 * k, -.60 * k, .12 * k * (1 if i == 0 else -1)))]
            b.loft([[p + V((0, .025, -.045)), p + V((0, -.025, -.045)), p + V((0, -.025, .045)), p + V((0, .025, .045))] for p in pts], mat="gun", bevel=.008, smooth=20)
        if broken:
            return
        with b.at(T(.06, -3.32, 9.20)):
            b.box((.075, .075, .90), mat="gun", bevel=.010)
        with b.at(T(.38, -3.33, 9.20)):
            b.box((.075, .045, .74), mat="gun", bevel=.010)
        for z in bars:
            rv(b, aim((.38, -3.352, z), (.38, -4, z)), .030, "gun")
        if s == "L":                                     # drop latch across the gap
            with b.at(T(0, -3.375, 9.20)):
                b.box((.34, .045, .10), mat="brass", bevel=.010)
            bolt(b, aim((.12, -3.395, 9.20), (.12, -4, 9.20)), .036, "gun")


def torso(b, broken=False):
    C = CHEST
    with b.bone("spine_lower"):
        waist(b)
    with b.bone("spine_upper"):
        with b.hidden():
            rows = []
            for z in (7.98, 8.3, 8.8, 9.2, 9.6, 10.0, 10.3):
                rows.append([C(a, z, -.10 if not (broken and (a < 50 or a > 330) and 8.4 < z < 9.9) else -.55) for a in range(0, 360, 15)])
            b.loft(rows, mat="dark", caps=(True, True))
        # the core in its brass diamond
        with b.at(T(0, -3.02, 9.20) @ R("X", 90)):
            if broken:
                b.gem(.94, 1.34, .24, mat="crystal_amber")
                frame_broken(b)
            else:
                b.gem(.90, 1.30, .20, mat="crystal_amber", frame="brass", fw=.17, fd=.15)
                for i in range(4):                      # bolts on the cast frame
                    p, q = [V((0, .76, .10)), V((-.55, 0, .10)), V((0, -.76, .10)), V((.55, 0, .10))][i], [V((-.55, 0, .10)), V((0, -.76, .10)), V((.55, 0, .10)), V((0, .76, .10))][i]
                    for x in (0, .33, .67):
                        o = p.lerp(q, x)
                        if x or i % 2 == 0:
                            bolt(b, T(*o), .034, "gun")
        for s in sides(b):
            left = s == "L"
            hurt = broken and left
            grate(b, s, broken)
            # breast plates
            if hurt:
                ripped(b, breast(), "L", 3, [0, .5, 1], [0, .25, .5, .75, 1], deep=.34, curl=.42, n=5, length=.62, rows="TBR", r=.045, t=.07, trim=.12)
            else:
                at = hp(b, breast(), [0, .333, .667, 1], [0, .25, .5, .75, 1], rows="TBR", r=.045, t=.10, trim=.12, rise=.03, bevel=.014)
            # throat plates
            hp(b, [[onx(.10, 10.36, .02), C(40, 10.36, .02), C(75, 10.36, .02)], [onx(.24, 10.10, .05), C(44, 10.08, .05), C(80, 10.06, .05)]], [0, .5, 1], [0, 1], rows="B", step=.28, trim=.08, r=.034)
            # belly lames
            for i, (zt, zb, o) in enumerate(((8.56, 8.26, .10), (8.34, 8.06, .065), (8.14, 7.86, .03))):
                if hurt and i == 0:
                    ripped(b, wrap(C, (30, 84), zt, zb, o), "L", 8, [0, .5, 1], [0, .5, 1], deep=.2, curl=.30, n=2, length=.40, trim=.07, t=.06)
                    continue
                hp(b, wrap(C, (1, 84), [(0, zt - .05), (1, zt + .04)], [(0, zb - .07), (.5, zb - .01), (1, zb + .04)], o), [0, .2, .4, .6, .8, 1], [0, .5, 1], rows="B", step=.24, r=.032, t=.06, trim=.08, sides="LRB", rise=.018, bevel=.012)
            # flank: riveted boiler plate with louvres
            hp(b, wrap(C, (90, 132), [(0, 9.10), (1, 9.16)], [(0, 7.98), (1, 7.98)], .03), [0, .5, 1], [0, .25, .5, .75, 1], rows="LRTB", step=.28, r=.034, trim=.09)
            for i in range(4):
                p = C(110, 8.34 + .18 * i, .07)
                with b.at(aim(p, p + V((1, .12, .0)), up=(0, 0, 1)) @ R("X", -24)):
                    b.box((.52, .10, .05), mat="gun", bevel=.008)
                with b.at(aim(p + V((-.02, 0, -.065)), p + V((1, .12, -.065)), up=(0, 0, 1))):
                    b.box((.46, .035, .02), mat="heat", bevel=0)
            # back plates
            hp(b, wrap(C, (136, 177), [(0, 10.05), (1, 10.12)], [(0, 8.94), (1, 8.90)], .05), [0, .5, 1], [0, .33, .66, 1], rows="LRTB", r=.038)
            hp(b, wrap(C, (136, 177), 9.00, 8.02, .02), [0, .5, 1], [0, .33, .66, 1], rows="LRB", r=.034)
            yoke(b, s)
            # exhaust stubs behind the collar
            with b.at(aim((.66, -.92, 9.86), (.80, -.50, 11.0))):
                b.lathe([(.21, 0), (.21, .10), (.15, .13), (.14, .50), (.18, .51), (.18, .60), (.14, .61), (.14, .72), (.20, .75), (.20, .86), (.16, .88), (.11, .70)], segs=12,
                        mats=["gun", "gun", "copper", "brass", "brass", "brass", "copper", "brass", "brass", "brass", "rubber"], caps=(False, True), smooth=30)
            # collar
            K = body_surf([(10.28, 10.28, .80, .64, .62, 0, CY - .12), (10.80, 10.80, .70, .58, .62, 0, CY - .12)], n=2.5)
            hp(b, wrap(K, (34, 176), [(0, 10.52), (.3, 10.64), (.7, 10.80), (1, 10.74)], 10.26, .02), [0, .16, .33, .5, .67, .84, 1], [0, .5, 1], sides="TLR", trim=.07, t=.07, back=True, back_mat="gun", rows="B", step=.28, r=.034)
        # gorget in front of the neck
        K = body_surf([(10.20, 10.20, .84, .70, .6, 0, CY - .12), (10.60, 10.60, .74, .62, .6, 0, CY - .12)], n=2.5)
        hp(b, wrap(K, (-36, 36), [(0, 10.48), (.5, 10.38), (1, 10.48)], [(0, 10.20), (.5, 10.06), (1, 10.20)], .03), [0, .25, .5, .75, 1], [0, .5, 1], trim=.07, t=.06, rows="B", step=.22, r=.030, back=True)
        instruments(b, broken)
        if broken:
            wound(b)


def frame_broken(b):
    """What is left of the cast diamond: the right half, its ends bent outwards."""
    o = [V((0, .65, 0)), V((-.45, 0, 0)), V((0, -.65, 0))]
    line = [V((.16, .84, .26)), o[0] + V((.02, .11, .08)), o[0].lerp(o[1], .5) + V((-.08, .07, .04)), o[1] + V((-.11, 0, .04)), o[1].lerp(o[2], .5) + V((-.08, -.07, .04)), o[2] + V((.02, -.11, .08)), V((.15, -.88, .34))]
    rings = []
    for i, p in enumerate(line):
        t = (line[min(i + 1, 6)] - line[max(i - 1, 0)]).normalized()
        n = V((-t.y, t.x, 0)).normalized() * -1              # outwards in the plane of the frame
        w, h = (.05, .085, .085, .095, .085, .085, .05)[i], (.06, .13, .15, .16, .15, .13, .06)[i]
        rings.append([p + n * w + V((0, 0, -.06)), p + n * w * .8 + V((0, 0, h * .6)), p + V((0, 0, h)), p - n * w + V((0, 0, h * .3)), p - n * w + V((0, 0, -.06))])
    b.loft(rings[::-1], mat="brass", bevel=.008, smooth=15)


def wound(b):
    """Inside of the torn chest: fire bricks with hot joints, ribs, burst pipes."""
    for i, z in enumerate((8.62, 8.86, 9.10, 9.34, 9.58, 9.82)):
        b.loft([[CHEST(a, zz, -.46) for a in linspace(5, 52, 5)] for zz in (z, z + .030)], mat="heat", closed=False, caps=(False, False), smooth=40)
        if i < 5:
            b.loft([[CHEST(a, zz, o) for a in linspace(5, 52, 5)] for zz, o in ((z + .03, -.46), (z + .035, -.42), (z + .235, -.42), (z + .24, -.46))], mat="rust", closed=False, caps=(False, False), smooth=40)
    for a in (22, 40, 58):                               # frames of the chest
        pts = [CHEST(a, z, -.20) for z in linspace(8.5, 9.95, 6)]
        n = (pts[2] - V((0, CY, pts[2].z))).normalized()
        w = V((-n.y, n.x, 0))
        b.loft([[p + w * .05 - n * .07, p - w * .05 - n * .07, p - w * .05 + n * .05, p + w * .05 + n * .05] for p in pts], mat="gun", bevel=.008, smooth=20)
    for i, (p, d) in enumerate((((.52, -2.72, 8.72), (.10, -.45, .22)), ((.62, -2.66, 9.70), (.22, -.40, .28)))):
        p, d = V(p), V(d)
        line = bezier([p, p + d * .5 + V((0, 0, .05)), p + d], 4)
        b.tube(line, .060, segs=10, mat="copper", caps=(False, False))
        with b.at(aim(line[-1], line[-1] + d)):
            petals(b, .060, 3, .14, .11, 20 + i, "copper", deep=.15, thick=.010)


def yoke(b, s):
    """Shoulder beam: stepped drum, struts and the plate from collar to shoulder."""
    m = T(0, SH.y, SH.z) @ R("Y", 90)
    drum(b, m, [(.60, 1.20), (.60, 1.46), (.68, 1.48), (.68, 1.60), (.54, 1.63), (.54, 1.74), (.60, 1.76), (.60, 1.84), (.44, 1.87), (.36, 1.98)], ["gun", "gun", "brass", "gun", "dark", "gun", "gun", "gun", "dark"], segs=22, smooth=30, caps=(False, True))
    with b.at(m):
        rring(b, .68, 1.54, 14, .034)
    for y, z in ((-2.62, 9.02), (-1.02, 9.02)):
        b.piston((1.12, y, z - .10), (1.72, lerp(y, SH.y, .45), z + .22), r=.10, segs=10, body="gun")
    hp(b, [[(.58, -2.36, 10.44), (.64, -1.80, 10.54), (.62, -1.22, 10.50)], [(1.04, -2.50, 10.30), (1.10, -1.80, 10.42), (1.06, -1.14, 10.38)], [(1.48, -2.48, 10.02), (1.56, -1.80, 10.14), (1.50, -1.16, 10.10)]],
       [0, .5, 1], [0, .5, 1], rows="LR", r=.038, trim=.09, back=True)
    b.cyl((1.34, SH.y, 9.9), (1.34, SH.y, 10.24), .14, segs=10, mat="gun", bevel=0)


def waist(b):
    """Dark bellows, hydraulics and the spine between the turntable and the chest."""
    W = body_surf([(7.66, 7.66, .98, .86, .84, 0, CY), (7.82, 7.82, .84, .74, .72, 0, CY), (8.05, 8.05, .84, .74, .72, 0, CY)], n=2.6)
    b.loft([[W(a, z, o) for a in range(0, 360, 20)] for z, o in ((7.66, .06), (7.72, .0), (7.78, .05), (7.84, .0), (7.90, .05), (7.98, .0))], mat="rubber", smooth=30, caps=(False, False))
    for a in (38, 82, 142, 218, 278, 322):
        p, q = W(a, 7.66, .10), CHEST(a, 8.12, -.10)
        b.piston((p.x, p.y, 7.66), q, r=.075, segs=8, body="gun")
    with b.at(T(0, CY + .84, 7.68)):
        b.box((.36, .26, .36), mat="gun", bevel=.02, center=False, taper=(.8, .8))


def instruments(b, broken):
    """Gauges, valves, hatch and rungs: things in human size."""
    hatch(b, aim(CHEST(180, 9.52, .10), CHEST(180, 9.52, 1.0), up=(0, 0, 1)), .58, .74)
    p, q = CHEST(180, 8.02, .03), CHEST(180, 8.98, .10)
    ladder(b, p, q, (0, 1, .1), off=.12)
    for a, z, r in ((116, 9.42, .15), (128, 9.36, .11)):
        p = CHEST(a, z, .05)
        n = (CHEST(a, z, 1.0) - p).normalized()
        b.cyl(p - n * .2, p + n * .05, r * .8, segs=8, mat="gun", bevel=0)
        gauge(b, aim(p + n * .04, p + n, up=(0, 0, 1)), r)
    # bustle pipe of a blast furnace: hot-blast ring around the back with tuyeres into the chest
    ring = [CHEST(a, 8.14, .27) for a in linspace(82, 278, 25)]
    b.tube(ring, .115, segs=10, mat="gun")
    for i in (1, 8, 16, 23):
        flange(b, ring, i, .115, 0, .05, "gun")
    for i in (2, 6, 10, 14, 18, 22):
        an = 82 + 196 * i / 24
        q, o = CHEST(an, 8.66, .04), CHEST(an, 8.66, .30)
        line = bezier([ring[i], ring[i] + V((0, 0, .20)), CHEST(an, 8.58, .20), q], 2)
        b.tube(line, .062, segs=7, mat="copper", caps=(False, False))
        collar(b, line, 1, .062, "brass", .07, 7)
        with b.at(aim(q, o)):
            b.lathe([(.115, .0), (.115, .035), (.07, .05)], segs=10, mat="brass", caps=(False, False), smooth=20)
    p = CHEST(-112, 9.36, .05)
    n = V((-1, .25, 0)).normalized()
    b.cyl(p - n * .2, p + n * .08, .07, segs=8, mat="brass", bevel=0)
    ring_wheel(b, aim(p + n * .06, p + n * 2), .19, .020, "steel")
    patch(b, aim(CHEST(-62, 9.52, .165), CHEST(-62, 9.52, 1.2), up=(0, 0, 1)) @ R("Z", 6), .46, .36, "rust") if not broken else None
    patch(b, aim(CHEST(152, 8.52, .03), CHEST(152, 8.52, 1.2), up=(0, 0, 1)) @ R("Z", -5), .40, .40, "gun")
    # big rivets over the core and the brow beam
    with b.at(T(0, -2.78, 10.12)):
        b.box((.44, .22, .16), mat="gun", bevel=.02)


# ------------------------------------------------------------------ head
def head(b):
    H = body_surf([(-.14, -.14, .28, .40, .28), (.05, .05, .39, .56, .40), (.28, .28, .46, .63, .48), (.50, .50, .48, .60, .52), (.72, .72, .45, .52, .51), (.88, .88, .36, .40, .43), (.98, .98, .235, .25, .30), (1.03, 1.03, .10, .10, .14), (1.045, 1.045, .02, .02, .02)], n=2.7)
    with b.bone("neck"):
        with b.at(T(0, CY - .12, 0)):
            for i in range(4):
                z = 10.30 + i * .075
                b.lathe([(.36, z), (.42, z + .02), (.42, z + .05), (.36, z + .07)], segs=18, mat="rubber", caps=(False, False))
            b.cyl((0, 0, 10.2), (0, 0, 10.66), .34, segs=14, mat="dark", bevel=0)
            for s in (-1, 1):
                b.piston((s * .36, -.26, 10.26), (s * .30, -.30, 10.66), r=.045, segs=8)
                b.hose([(s * .44, .14, 10.28), (s * .50, .02, 10.46), (s * .36, -.14, 10.66)], .035, segs=6, mat="copper", n=4)
    with b.bone("head"), b.at(HD):
        with b.hidden():
            b.loft([[H(a, z, -.055) for a in range(0, 360, 20)] for z in (-.10, .05, .28, .5, .72, .9, .99)], mat="dark")
        for s in sides(b):
            # skull in two riveted halves
            hp(b, wrap(H, (4, 178), [(0, 1.045), (1, 1.045)], [(0, .70), (.28, .70), (.34, .52), (.62, .40), (1, .30)], .012), [0, .14, .28, .34, .48, .62, .8, 1], [0, .33, .66, 1], t=.04, trim=.045, rise=.012, bevel=.008, sides="LRB", rows="B", step=.16, r=.019)
            # cheek guard
            hp(b, wrap(H, ((44, 36), (112, 100)), [(0, .44), (.4, .50), (1, .52)], [(0, -.06), (.4, -.12), (1, .10)], .050), [0, .4, .7, 1], [0, .33, .66, 1], t=.045, trim=.040, rise=.012, bevel=.008, rows="RB", step=.15, r=.018)
            # eyes: narrow, drawn down to the nose
            b.plate(wrap(H, (8, 50), [(0, .440), (1, .545)], [(0, .405), (.35, .402), (1, .500)], -.016), us=5, vs=2, t=.01, mat="glow_gold", bevel=0, back=False)
            # ear drum with breathing pipe to the collar
            drum(b, T(.43, .04, .36) @ R("Y", 90), [(.155, 0), (.155, .08), (.13, .10), (.10, .10), (.10, .07), (.06, .07), (.045, .12)], ["gun", "brass", "brass", "brass", "dark", "gun"], segs=14, caps=(False, True))
            line = bezier([(.30, -.44, .00), (.42, -.40, -.10), (.50, -.20, -.16), (.50, .05, -.18)], 4)
            b.tube(line, .035, segs=7, mat="brass")
            collar(b, line, 3, .035, "gun", .05, 8)
        # dark recess of the eyes
        b.plate(wrap(H, (-62, 62), .60, .34, -.030), us=9, vs=2, t=.01, mat="rubber", bevel=0, back=False)
        # heavy brow in one piece
        hp(b, wrap(H, (-72, 72), [(0, .78), (.5, .84), (1, .78)], [(0, .565), (.15, .555), (.38, .520), (.5, .420), (.62, .520), (.85, .555), (1, .565)], lambda u, v: .045 + .055 * max(0, 1 - abs(u - .5) * 2.6) + .03 * v),
           [0, .15, .27, .38, .5, .62, .73, .85, 1], [0, .5, 1], t=.055, trim=.045, rise=.014, bevel=.010, rows="T", step=.17, r=.019, back=True, smooth=20)
        for zt, zb, o in ((.34, .12, -.005), (.16, -.08, -.030)):
            hp(b, wrap(H, (104, 256), zt, zb, o), [0, .25, .5, .75, 1], [0, 1], t=.035, trim=0, bevel=.006, mat="gun", back=True)
        # furnace mouth: keeled face plate with glowing slots
        def keel(u, v):
            return .020 + .075 * max(0, 1 - abs(u - .5) * 2.4) * (1 - .25 * v)
        F = wrap(H, (-46, 46), [(0, .40), (.30, .385), (.5, .33), (.70, .385), (1, .40)], [(0, -.02), (.25, -.12), (.5, -.20), (.75, -.12), (1, -.02)], keel)
        hp(b, F, [0, .17, .33, .5, .67, .83, 1], [0, .33, .66, 1], t=.045, trim=.040, rise=.012, bevel=.008, smooth=18, back=True)
        for s in (-1, 1):
            for i in range(3):
                u = .5 + s * (.11 + .125 * i)
                p, q = F(u, .24 + .03 * i), F(u, .74 - .05 * i)
                out = (F(u, .5) - V((0, .1, .1)) * 1).normalized()
                out = V((s * .30 * (i + .4) / 2, -1, 0))
                with b.at(aim(p + out * .002, q + out * .002, up=out)):
                    b.box((.036, .016, (q - p).length), mat="rubber", bevel=0, center=False)
                with b.at(aim(p.lerp(q, .08) + out * .010, q.lerp(p, .08) + out * .010, up=out)):
                    b.box((.010, .010, (q - p).length * .84), mat="heat", bevel=0, center=False)
        # comb strap over the skull
        line = [H(0, z, .03) for z in (.80, .90, .98)] + [V((0, 0, 1.072))] + [H(180, z, .03) for z in (.98, .88, .70, .50, .30)]
        rings = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            n = V((1, 0, 0)).cross(t)
            n = n if n.dot(p - V((0, 0, .4))) > 0 else -n
            rings.append([p + V((.075, 0, 0)) - n * .04, p + V((.05, 0, 0)) + n * .035, p - V((.05, 0, 0)) + n * .035, p - V((.075, 0, 0)) - n * .04][::-1])
        b.loft(rings, mat="gun", bevel=.006, smooth=35)
        for i in (1, 3, 5, 7):
            p = (rings[i][1] + rings[i][2]) / 2
            t = (line[i + 1] - line[i - 1]).normalized()
            n = V((1, 0, 0)).cross(t)
            n = n if n.dot(p - V((0, 0, .4))) > 0 else -n
            rv(b, aim(p, p + n), .024, "gun")


# ------------------------------------------------------------------ arms
def prow(x0, x1, yy, z0, z1, c=.28):
    return [(x0, -yy, z0), (x1 - c, -yy, lerp(z0, z1, .75)), (x1, -yy + c, z1), (x1, yy - c, z1), (x1 - c, yy, lerp(z0, z1, .75)), (x0, yy, z0)]


def pauldron(b):
    us = [0, .2, .4, .6, .8, 1]
    with b.at(T(*SH), R("Y", 9)):
        top = [(-.60, -.46, .96), (.14, -.46, .94), (.36, -.27, .91), (.36, .27, .91), (.14, .46, .94), (-.60, .46, .96)]
        hp(b, [top, prow(-.64, .84, .90, .70, .58), prow(-.62, 1.06, 1.08, .24, .08), prow(-.48, 1.14, 1.12, .0, -.22)], us, [0, 1 / 3, 2 / 3, 1], t=.11, trim=.13, rise=.035, bevel=.024, sides="LRB", rows="LRB", step=.30, r=.048, smooth=18, back=True)
        hp(b, [[top[0], top[1], top[2]], [top[5], top[4], top[3]]], [0, .5, 1], [0, 1], flip=True, t=.06, trim=0, bevel=.0, back=True)
        # cast lip that hugs the inner edge, lifting eyes
        lip = [(-1.06, .22), (-.90, .69), (-.47, .96), (.47, .96), (.90, .69), (1.06, .22)]
        b.loft([[V((-.70, y * .97, z - .05)), V((-.58, y * .97, z - .05)), V((-.58, y * 1.03, z + .055)), V((-.70, y * 1.03, z + .055))][::-1] for y, z in lip], mat="gun", bevel=.010, smooth=18)
        b.add([(-.62, y, z) for y, z in lip], [list(range(len(lip)))[::-1]], "dark")
        for y in (-.24, .24):
            eye(b, T(-.10, y, .955) @ R("Z", 90), .12, .032)
        with b.hidden():
            bl(b, [(-.22, .78, .90, .90, .22, .10, 0), (.50, .60, .74, .74, .2, .02, 0), (.84, .40, .42, .42, .14, -.10, 0)], "dark", bevel=0, caps=(True, False))
        for i, z in enumerate((-.10, -.40)):
            a, c = .10 + .10 * i, .05 + .07 * i
            hp(b, [prow(-.44 + a, 1.08 - c, 1.04 - c, z, z - .18), prow(-.38 + a, 1.20 - c, 1.11 - c, z - .32, z - .58)], us, [0, 1], t=.07, trim=.085, sides="BLR", rows="B", step=.34, r=.040, smooth=18, back=True, back_mat="gun")
        # army sign on the outer face, striking mark of the army
        m = aim((.955, 0, .33), (.955 + .915, 0, .33 + .40), up=(0, 0, 1))
        rune(b, .56, .045, place=m, mat="brass")
        for s in (-1, 1):
            b.cyl((-.10, s * .55, .2), (-.10, s * .98, .2), .12, segs=10, mat="gun", bevel=.01)


def arm(b, s):
    """Left arm; the right one is mirrored by the caller."""
    with b.bone(f"shoulder.{s}"):
        pauldron(b)
    with b.bone(f"upper_arm.{s}"), b.at(UA):
        b.lathe([(.30, -.52), (.46, -.34), (.54, -.10), (.54, .10), (.44, .34), (.28, .48), (0, .54)], segs=18, mat="dark", caps=(True, False))
        b.cyl((0, 0, -.3), (0, 0, -UL + .1), .34, segs=14, mat="dark", bevel=0, caps=(False, False))
        for z in (-.62, -.72, -.82):
            b.lathe([(.35, z - .04), (.42, z - .02), (.42, z + .02), (.35, z + .04)], segs=14, mat="rubber", caps=(False, False))
        U = body_surf([(-1.62, -1.62, .42, .44, .44), (-1.30, -1.30, .52, .54, .52), (-.95, -.95, .54, .56, .54), (-.60, -.60, .48, .50, .48)], n=3.2)
        hp(b, wrap(U, (-24, 200), [(0, -.70), (.5, -.60), (1, -.70)], [(0, -1.42), (.5, -1.56), (1, -1.42)], .01), [0, .14, .28, .42, .58, .72, .86, 1], [0, .5, 1], rows="TB", step=.28, r=.038, trim=.09)
        for y in (-.30, .30):
            b.piston((-.36, y, -.55), (-.36, y * .8, -UL + .16), r=.095, segs=8, body="gun")
        for x in (-1, 1):                                # fork of the elbow
            cheek(b, x * .47, .15, [(-.34, -UL + .62), (-.37, -UL)] + [(.37 * math.cos(math.radians(a)), -UL + .37 * math.sin(math.radians(a))) for a in (205, 232, 258, 282, 308, 335)] + [(.37, -UL), (.34, -UL + .62)], "gun", .012)
    with b.bone(f"forearm.{s}"), b.at(FA):
        forearm(b)
    with b.bone(f"hand.{s}"), b.at(FA, T(0, 0, -FL)):
        fist(b)


def cast_ring(b, surf, prof, mat="gun", n=20, bevel=.010):
    """Cast collar around a body surface; prof: (s, offset) from top to bottom."""
    b.loft([[surf(360 * i / n, z, o) for i in range(n)] for z, o in prof][::-1], mat=mat, caps=(False, False), bevel=bevel, smooth=24, angle=35)


def forearm(b):
    drum(b, R("Y", 90), [(.43, -.38), (.43, .38)], ["gun"], segs=20, bevel=.010)
    for x in (-1, 1):                                    # pin with its cap plate and bolt circle
        with b.at(T(x * .545, 0, 0) @ R("Y", 90 * x)):
            b.lathe([(.29, 0), (.29, .045), (.17, .055), (.17, .11), (.13, .13)], segs=18, mats=["brass", "brass", "gun", "gun"], caps=(False, True), smooth=30)
            for i in range(6):
                bolt(b, R("Z", 60 * i) @ T(.23, 0, .050), .030, "gun")
    b.cyl((0, 0, 0), (0, 0, -FL + .05), .32, segs=14, mat="dark", bevel=0, caps=(False, False))
    F = body_surf([(-1.66, -1.66, .60, .62, .60), (-1.40, -1.40, .66, .68, .64), (-.95, -.95, .60, .62, .62), (-.50, -.50, .50, .52, .58), (-.12, -.12, .44, .44, .56)], n=3.4)
    # elbow guard: rises behind the joint
    hp(b, wrap(F, (112, 248), [(0, .04), (.5, .42), (1, .04)], [(0, -.30), (.5, -.42), (1, -.30)], lambda u, v: .06 + .10 * (1 - v) * math.sin(math.pi * u)), [0, .25, .5, .75, 1], [0, .5, 1], rows="B", trim=.08, back=True, r=.036)
    # outer shell, widest at the fist
    hp(b, wrap(F, (-40, 168), [(0, -.34), (.5, -.20), (1, -.34)], [(0, -1.30), (.25, -1.38), (.5, -1.30), (.75, -1.38), (1, -1.30)], .015), [0, .125, .25, .375, .5, .625, .75, .875, 1], [0, .33, .66, 1], rows="LRB", step=.28, r=.040, t=.09, trim=.10)
    hp(b, wrap(F, (178, 310), -.36, -1.30, -.01), [0, .25, .5, .75, 1], [0, .5, 1], mat="gun", trim=.07, rows="TB", step=.30, r=.032)
    # cast cuff with a bolt circle: takes the blow of the hammer
    cast_ring(b, F, ((-1.28, .01), (-1.30, .07), (-1.40, .07), (-1.43, .045), (-1.54, .045), (-1.57, .10), (-1.68, .10), (-1.70, .06), (-1.70, -.08), (-1.60, -.10)), "gun")
    b.add([F(18 * i, -1.60, -.09) for i in range(20)], [list(range(20))[::-1]], "rubber")
    for i in range(14):
        a = 360 / 14 * (i + .5)
        bolt(b, aim(F(a, -1.485, .045), F(a, -1.485, 1)), .040, "iron")
    # steam drive on the back of the forearm: it throws the hammer
    with b.at(T(0, .74, -.22)):
        b.lathe([(.10, -1.02), (.20, -.98), (.22, -.92), (.22, -.80), (.19, -.78), (.19, -.20), (.22, -.18), (.22, -.06), (.17, .0), (.10, .04), (.10, .16), (.14, .18), (.14, .26), (.10, .27), (.08, .16)], segs=14,
                mats=["gun", "brass", "brass", "brass", "copper", "brass", "brass", "brass", "gun", "gun", "brass", "brass", "brass", "rubber"], caps=(True, True), smooth=30)
    for z in (-.36, -1.0):
        with b.at(T(0, .62, z)):
            b.box((.50, .18, .09), mat="gun", bevel=.012)
    line = bezier([(.0, .74, -1.20), (.18, .80, -1.34), (.36, .66, -1.50), (.40, .46, -1.66)], 3)
    b.tube(line, .055, segs=7, mat="copper")
    collar(b, line, 1, .055, "brass", .08, 8)


def fist(b):
    """Forging hammer shaped like a closed fist: four dies with glowing faces, -Z is the direction of the blow."""
    b.lathe([(.44, .06), (.50, .0), (.50, -.06), (.44, -.10), (.44, -.16)][::-1], segs=18, mats=["gun", "gun", "brass", "brass"], caps=(False, False))
    b.cyl((0, 0, .2), (0, 0, -.2), .36, segs=14, mat="rubber", bevel=0)
    bl(b, [(-.68, .60, .54, .46, .14), (-.60, .64, .58, .50, .15), (-.26, .62, .54, .48, .15), (-.14, .48, .42, .38, .12)], "gun", bevel=.022)
    # back of the hand
    hp(b, [[(-.44, -.50, -.12), (0, -.56, -.10), (.44, -.50, -.12)], [(-.60, -.62, -.34), (0, -.70, -.34), (.60, -.62, -.34)], [(-.60, -.62, -.62), (0, -.70, -.66), (.60, -.62, -.62)]], [0, .5, 1], [0, .5, 1], rows="TLR", step=.26, r=.038, trim=.08, back=True)
    for i in range(4):
        x = -.465 + .31 * i
        k = (.94, 1.0, 1.0, .95)[i]
        with b.at(T(x, 0, 0)):
            # finger: knuckle, curled links, each a chamfered block
            bl(b, [(-1.10 * k, .135, .60 * k, .02, .04), (-.62, .135, .56, .02, .04)], "dark", bevel=0)
            bl(b, [(-1.10 * k, .130, .0, .52, .04), (-.78, .130, .0, .52, .04)], "dark", bevel=0)
            bl(b, [(-.80, .120, -.34, .56, .03), (-.34, .110, -.36, .52, .03)], "gun", bevel=0)
            b.cyl((-.14, -.50 * k, -.70), (.14, -.50 * k, -.70), .13, segs=10, mat="gun", bevel=0)
            b.cyl((-.135, .40, -.98), (.135, .40, -.98), .13, segs=10, mat="gun", bevel=0)
            # striking die in two halves: worn steel, hot only in the joints
            for y0, y1 in ((-.60 * k, -.065), (-.02, .50)):
                f, c = -(y0 + y1) / 2, (y1 - y0) / 2
                z0 = -1.08 * k
                bl(b, [(z0 - .25, .112, c - .032, c - .032, .03, 0, -f), (z0 - .215, .142, c, c, .035, 0, -f), (z0, .142, c, c, .035, 0, -f)], "steel", bevel=.006, caps=(True, False))
    with b.at(T(0, -.04, -1.155)):                        # hot bed behind the dies
        b.box((1.12, .98, .05), mat="heat", bevel=0)
    # thumb across the inner side
    with b.at(T(-.70, .14, -.44) @ R("X", -8)):
        b.box((.20, .30, .42), mat="gun", bevel=.03)
    with b.at(T(-.70, .24, -.82) @ R("X", -22)):
        b.box((.19, .27, .42), mat="dark", bevel=.03, taper=(.9, .9))
    b.cyl((-.82, .18, -.63), (-.58, .18, -.63), .12, segs=10, mat="brass", bevel=.01)
    # brass strap around the dies
    bl(b, [(-1.04, .645, .625, .555, .10), (-1.02, .665, .645, .575, .11), (-.92, .665, .645, .575, .11), (-.90, .645, .625, .555, .10)], "brass", bevel=.008)
    for i in range(5):
        x = -.5 + .25 * i
        rv(b, aim((x, -.645, -.97), (x, -2, -.97)), .038, "gun")
        rv(b, aim((x, .575, -.97), (x, 2, -.97)), .038, "gun")


# ------------------------------------------------------------------ legs
def in_leg(n):
    """Context matrix of leg n (right legs are mirrored)."""
    return leg_frame(n)


def leg(b, n):
    front = n[0] == "F"
    with b.at(in_leg(n)):
        with b.bone(f"hip_{n}"):
            # king pin between foot plate and slab
            b.lathe([(.50, 4.50), (.64, 4.54), (.70, 4.60), (.70, 4.84), (.58, 4.88), (.52, 4.96), (.52, 5.90), (.60, 5.98), (.72, 6.02), (.72, 6.20), (.66, 6.24), (.66, 6.44), (.74, 6.46), (.74, 6.60), (.60, 6.68)], segs=22,
                    mats=["gun", "iron", "iron", "gun", "dark", "dark", "dark", "iron", "iron", "gun", "dark", "gun", "iron", "iron"], caps=(False, True), smooth=30)
            teeth(b, .66, 22, .12, .085, 6.26, 6.43, "gun")
            rring(b, .70, 4.72, 9, .036, "gun")
            # crank arm of the yaw piston
            s = 1 if front else -1
            for z in (4.64, 4.88):
                with b.at(T(0, 0, z - .035)):
                    b.prism([(s * .40, -.22), (s * .82, -.04), (s * .90, .10), (s * .82, .24), (s * .40, .34)], .07, mat="gun", bevel=.010)
            # yoke block with the hip axle
            bl(b, [(4.98, .44, .50, .46, .12), (5.08, .50, .56, .50, .14), (5.76, .50, .56, .50, .14), (5.86, .44, .50, .46, .12)], "gun", bevel=.018)
            b.cyl((-.60, 0, 5.4), (.60, 0, 5.4), .34, segs=16, mat="dark", bevel=0)
            # lug of the lift piston
            for x in (-.27, .27):
                with b.at(T(x, -.36, 4.72)):
                    b.box((.08, .30, .34), mat="gun", bevel=.012)
        with b.bone(f"thigh_{n}"), b.at(TH):
            thigh(b, n)
        with b.bone(f"shin_{n}"), b.at(SN):
            shin(b, n)
        with b.bone(f"foot_{n}"):
            foot(b, n)
        ram(b, n, "hip", .17)
        ram(b, n, "yaw", .115)


def cheek(b, x, t, outline, mat="gun", bevel=.016):
    """Side plate in the plane x = const; outline as (y, z)."""
    with b.at(T(x - t / 2, 0, 0), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        b.prism(outline, t, mat=mat, bevel=bevel)


def thigh(b, n):
    """Thigh beam, -Z to the knee, -Y is its upper side."""
    circle = lambda r, z, a0, a1, k: [(r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in linspace(a0, a1, k)]
    for x in (-1, 1):
        cheek(b, x * .66, .17, circle(.52, 0, -20, 200, 9) + [(-.46, -.80), (.42, -.80)], "iron")
        drum(b, T(x * .745, 0, 0) @ R("Y", 90 * x), [(.44, 0), (.44, .07), (.36, .10), (.26, .10), (.26, .07), (.14, .07), (.12, .15)], ["gun", "brass", "brass", "brass", "dark", "gun"], segs=18, caps=(False, True))
        with b.at(T(x * .745, 0, 0) @ R("Y", 90 * x)):
            for i in range(6):
                bolt(b, R("Z", 60 * i + 30) @ T(.35, 0, .095), .036, "gun")
        # fork around the knee
        cheek(b, x * .49, .14, [(-.42, -1.28)] + circle(.44, -TL, 180, 360, 7) + [(.42, -1.28)], "gun")
    bl(b, [(-1.62, .46, .36, .34, .10), (-1.50, .58, .44, .40, .13), (-.72, .58, .46, .42, .13), (-.58, .48, .38, .36, .10)], "dark", bevel=.018)
    # saddle of armour over the beam
    rows = []
    for z, w, h in ((-.50, .66, .58), (-.80, .78, .68), (-1.20, .80, .70), (-1.58, .72, .62)):
        rows.append([(-w, .16, z), (-w, -h * .55, z), (-w * .62, -h, z), (w * .62, -h, z), (w, -h * .55, z), (w, .16, z)])
    hp(b, rows, [0, .2, .4, .6, .8, 1], [0, .333, .667, 1], rows="TBLR", step=.27, r=.038, t=.08, trim=.10, smooth=20, back=True)
    # lugs of the pistons
    for x in (-.27, .27):
        with b.at(T(x, .46, -1.52)):
            b.box((.08, .36, .30), mat="gun", bevel=.012)
    for x in (-.50, .50):
        with b.at(T(x, .44, -1.20)):
            b.box((.07, .36, .30), mat="gun", bevel=.012)
    line = bezier([(-.66, .28, -.55), (-.72, .34, -.80), (-.70, .32, -1.10), (-.58, .24, -1.45)], 3)
    b.tube(line, .045, segs=6, mat="copper")
    for i in (2, 7):
        collar(b, line, i, .045, "brass", .08, 8)


def shin(b, n):
    """Shin: box column with bell-shaped boiler armour, -Z to the ankle."""
    drum(b, R("Y", 90), [(.43, -.38), (.43, .38)], ["dark"], segs=18)
    bl(b, [(-1.0, .42, .40, .38, .10), (-.30, .36, .34, .32, .10)], "gun", bevel=.014)
    N = body_surf([(-3.10, -3.10, .94, .98, .84), (-2.80, -2.80, .88, .93, .78), (-2.20, -2.20, .79, .84, .70), (-1.40, -1.40, .69, .74, .62), (-.80, -.80, .61, .65, .54), (-.45, -.45, .56, .59, .49)], n=3.6)
    with b.hidden():
        b.loft([[N(a, z, -.09) for a in range(0, 360, 24)] for z in (-2.96, -2.2, -1.4, -.8, -.56)], mat="dark", caps=(True, True), smooth=50)
    keel = lambda u, v: .012 + .040 * max(0, 1 - abs(u - .5) * 3.0)
    # outer shell in three lapped courses, like a boiler
    for i, (z0, z1, o) in enumerate(((-.62, -1.36, .050), (-1.30, -2.06, .025), (-2.00, -2.76, .0))):
        hp(b, wrap(N, (-96, 96), z0, z1, lambda u, v, o=o: o + keel(u, v)), [0, .16, .33, .5, .67, .84, 1], [0, .5, 1], rows=("LRBT", "LRB", "LR")[i], step=.40, r=.042, t=.07, trim=.09, sides="LRB" if i else "LRTB", smooth=22)
    for s in sides(b):
        hp(b, wrap(N, (102, 146), -.84, -2.72, .0), [0, .5, 1], [0, .33, .66, 1], rows="LR", step=.44, r=.036, trim=.08, mat="gun", tmat="gun")
    # open back: twin dampers and a feed line
    for x in (-.19, .19):
        b.piston((x, .66, -1.95), (x, .76, -2.94), r=.10, segs=8, body="gun", rod="steel")
    line = bezier([(0, .46, -.72), (.02, .66, -1.15), (-.02, .74, -1.9), (.0, .70, -2.6)], 4)
    b.tube(line, .060, segs=7, mat="copper")
    for i in (2, 6, 10):
        collar(b, line, i, .060, "brass", .09, 8)
    # cast collar with a bolt circle
    cast_ring(b, N, ((-2.68, .01), (-2.70, .10), (-2.80, .10), (-2.83, .06), (-2.98, .06), (-3.01, .13), (-3.14, .13), (-3.17, .09), (-3.17, -.08), (-2.94, -.10)), "gun")
    for i in range(16):
        a = 360 / 16 * (i + .5)
        bolt(b, aim(N(a, -2.905, .06), N(a, -2.905, 1)), .046, "iron")
    # bearing block that sits on the ankle pin
    bl(b, [(-SL - .26, .25, .22, .22, .08), (-SL - .10, .30, .34, .34, .10), (-SL + .16, .30, .36, .36, .10), (-3.0, .46, .52, .48, .12)], "iron", bevel=.014)
    if n in ("FR", "BL"):
        patch(b, aim(N(16, -1.70, .060), N(16, -1.70, 1), up=(0, 0, 1)) @ R("Z", 4), .40, .46, "gun")
    if n == "BR":
        patch(b, aim(N(-17, -2.40, .036), N(-17, -2.40, 1), up=(0, 0, 1)) @ R("Z", -7), .44, .36, "rust")
    # things in human size: hatch on the outside, ladder beside it
    if n in ("FL", "BR"):
        hatch(b, aim(N(60, -2.34, .02), N(60, -2.34, 1), up=(0, 0, 1)), .42, .56)
    if n in ("FR", "FL"):
        ladder(b, N(-60, -2.70, .03), N(-60, -.72, .07), N(-60, -1.5, 1) - N(-60, -1.5, 0), w=.34, off=.10)


def foot(b, n):
    """Cast steel foot like the base of a forging press: sole plate, ribbed pedestal, two bearing cheeks."""
    y = AN.y - .06
    with b.at(T(0, y, 0)):
        bl(b, [(.0, .98, 1.14, .96, .34), (.10, .98, 1.14, .96, .34)], "dark", bevel=0)
        bl(b, [(.08, 1.08, 1.26, 1.06, .38), (.12, 1.12, 1.30, 1.10, .40), (.28, 1.12, 1.30, 1.10, .40), (.32, 1.08, 1.26, 1.06, .38)], "iron", bevel=.014)
        bl(b, [(.31, .80, .92, .80, .24), (.36, .74, .86, .74, .22), (.70, .62, .60, .60, .18), (.80, .62, .56, .56, .16)], "iron", bevel=.014, caps=(False, True))
        # gusset webs: they spread the load of the pin over the sole
        for a, d in ((0, 1.10), (180, .92)):
            for x in (-.40, 0, .40):
                with b.at(R("Z", a), T(x, 0, 0), R("Z", -90)):
                    rib(b, [(.52, .31), (d + .08, .31), (d + .08, .37), (d - .10, .42), (.60, .76), (.52, .76)], .085)
        for a in (90, 270):
            for x in (-.36, .36):
                with b.at(R("Z", a), T(x, 0, 0), R("Z", -90)):
                    rib(b, [(.54, .31), (1.02, .31), (1.02, .37), (.90, .42), (.66, .76), (.54, .76)], .085)
        for sx in (-1, 1):                                  # anchor bolts of the sole
            for yy in (-1.10, -.62, 0, .50, .92):
                if abs(yy) > .9:
                    bolt(b, T(sx * .60, yy, .32), .062, "gun")
                else:
                    bolt(b, T(sx * .98, yy + (.2 if yy == 0 else 0), .32), .062, "gun")
        # wear bar of tool steel along the toe
        b.loft([[V((x, -1.315 if abs(x) < .8 else -1.0, z)) + V((0, d, 0)) for d, z in ((.03, .06), (-.03, .10), (-.03, .22), (.03, .26))] for x in (.66, -.66)], mat="steel", bevel=.008, smooth=15)
    # bearing cheeks and ankle pin
    with b.at(T(0, AN.y, 0)):
        for x in (-1, 1):
            k = [(.34 * math.cos(math.radians(a)), AN.z + .34 * math.sin(math.radians(a))) for a in linspace(-10, 190, 9)]
            cheek(b, x * .44, .20, k + [(-.46, .76), (.46, .76)], "iron", .014)
            drum(b, T(x * .54, 0, AN.z) @ R("Y", 90 * x), [(.24, 0), (.24, .05), (.17, .08), (.15, .14), (.09, .15)], ["brass", "brass", "gun", "gun"], segs=14, caps=(False, True))
            for a in (60, 120):
                q = V((x * .44, .34 * math.cos(math.radians(a)), AN.z + .34 * math.sin(math.radians(a))))
                rv(b, aim(q, q + V((0, math.cos(math.radians(a)), math.sin(math.radians(a))))), .045, "gun")
        b.cyl((-.5, 0, AN.z), (.5, 0, AN.z), .17, segs=12, mat="steel", bevel=0, caps=(False, False))


# ------------------------------------------------------------------ weak spots
def pipe_paths():
    """The three pipes of a bundle in the leg frame, from the hip over the shoulder to the thigh."""
    out = []
    for x, k, r in ((0, 1.0, .145), (-.34, .0, .110), (.34, .0, .110)):
        h = .10 * k
        out.append(([(x, -.62, 6.40), (x, -.66, 6.72 + h * .5), (x * 1.02, -.88, 6.98 + h), (x * 1.04, -1.24, 7.00 + h), (x * 1.04, -1.56, 6.74 + h), (x * 1.02, -1.66, 6.24), (x, -1.64, 5.76), (x, -1.52, 5.28)], r))
    return out


def pipes(b, n, broken=False):
    """Copper steam pipes over the shoulder of a leg: weak point."""
    with b.bone(f"pipe_a_{n}"), b.at(in_leg(n)):
        # cast manifolds on hip and thigh
        bl(b, [(6.20, .54, .22, .18, .06, 0, -.62), (6.25, .58, .26, .20, .07, 0, -.62), (6.42, .58, .26, .20, .07, 0, -.62), (6.46, .54, .22, .16, .06, 0, -.62)], "brass", bevel=.010)
        with b.at(TH @ T(0, -.72, -1.16)):
            bl(b, [(-.27, .54, .14, .10, .05), (-.23, .58, .18, .12, .06), (.23, .58, .18, .12, .06), (.27, .54, .14, .10, .05)], "brass", bevel=.010)
            for x in (-.50, .50):
                for z in (-.16, .16):
                    bolt(b, aim((x, -.18, z), (x, -1, z)), .034, "gun")
        for x in (-.50, -.17, .17, .50):
            bolt(b, aim((x, -.88, 6.335), (x, -2, 6.335)), .034, "gun")
        for i, (pts, r) in enumerate(pipe_paths()):
            line = bezier(pts, 4)
            nb = 6 if i == 0 else 0
            if not broken:
                b.tube([p for j, p in enumerate(line) if j < 17 or j % 2 == 0], r, segs=12 if i == 0 else 10, mat="copper", caps=(False, False))
                for k in (1, 27):
                    collar(b, line, k, r, "brass", .12, 8)
                flange(b, line, 6, r, nb, hot=i == 0, segs=12 if nb else 10)
                flange(b, line, 20, r, nb, segs=12 if nb else 10)
                if i == 0:                       # cast lantern on the main pipe: fire behind close bars
                    seg = line[11:16]
                    b.tube(seg, r * 1.10, segs=12, mat="heat", caps=(False, False))
                    for k in (11, 15):
                        collar(b, line, k, r * 1.16, "brass", .09, 12)
                    for j in range(9):
                        a = math.radians(40 * j)
                        ring = []
                        for q, p in enumerate(seg):
                            t = (seg[min(q + 1, 4)] - seg[max(q - 1, 0)]).normalized()
                            u = V((1, 0, 0))
                            w = t.cross(u).normalized()
                            e = u * math.cos(a) + w * math.sin(a)
                            f = u * -math.sin(a) + w * math.cos(a)
                            ring.append([p + e * r * 1.06 + f * r * .22, p + e * r * 1.42 + f * r * .15, p + e * r * 1.42 - f * r * .15, p + e * r * 1.06 - f * r * .22][::-1])
                        b.loft(ring, mat="brass", smooth=35, caps=(False, False))
            else:
                # torn open on the arch: the ends are bent away from each other
                c0, c1 = ((8, 18), (10, 17), (7, 15))[i]
                side = (.10, -.16, .18)[i]
                for part, sgn in ((line[:c0 + 1], 1), (line[c1:][::-1], -1)):
                    L = len(part) - 1
                    bent = []
                    for q, p in enumerate(part):
                        e = max(0, (q - L + 5) / 5) ** 2
                        bent.append(p + V((side * e * sgn, -.12 * e, (.16 if sgn > 0 else -.04) * e)))
                    rr = [r * (1 + .05 * math.sin(2.1 * q + i)) for q in range(len(bent))]
                    b.tube(bent, rr, segs=12, mat="copper", caps=(False, False))
                    d = (bent[-1] - bent[-2]).normalized()
                    with b.at(aim(bent[-1], bent[-1] + d)):
                        petals(b, rr[-1], 3, .34, .24, 31 * i + sgn + 3, "copper", deep=.30, thick=.014, hot="heat" if sgn > 0 else None)
                    collar(b, bent, 1, r, "brass", .12, 10)
                    if L > 7:
                        flange(b, bent, 6, r, nb)
        # cast yoke ties the three pipes below the arch
        main = bezier(pipe_paths()[0][0], 4)
        with b.at(aim(main[23], main[24], up=(1, 0, 0))):
            for x in (-1, 1):
                with b.at(T(x * .172, 0, 0)):
                    b.box((.065, 1.00, .13), mat="gun", bevel=.010)
                for y in (-.17, .17, -.46, .46):
                    bolt(b, T(x * .204, y, 0) @ R("Y", 90 * x), .032, "gun")
            for y in (-.47, -.17, .17, .47):
                with b.at(T(0, y, 0)):
                    b.box((.30, .05, .09), mat="gun", bevel=0)
        # stop valve with hand wheel, safety valve and gauge
        v = V((.17, -.86, 6.335))
        b.cyl(v + V((0, .1, 0)), v + V((0, -.10, 0)), .070, segs=10, mat="brass", bevel=.008)
        ring_wheel(b, aim(v + V((0, -.08, 0)), v + V((0, -1, 0)), up=(0, 0, 1)) @ (R("X", 25) if broken else T()), .19, .020, "crimson")
        g = V((-.30, -.84, 6.44))
        b.cyl(g + V((0, .05, -.06)), g, .05, segs=8, mat="brass", bevel=0)
        gauge(b, aim(g, g + V((0, -1, .25)), up=(0, 0, 1)), .115)


def wheel_cover(b, r=.60, w=.24):
    """Bearing cover of the knee like a locomotive wheel centre: a hot slot shows between the spokes. +Z outwards."""
    b.lathe([(r, .0), (r, w * .42), (r * 1.10, w * .46), (r * 1.10, w), (r * 1.02, w * 1.12), (r * .84, w * 1.12), (r * .80, w * .55)], segs=24, mats=["gun", "gun", "brass", "brass", "brass", "gun"], caps=(True, False), smooth=30, bevel=.008, angle=45)
    # bearing plate: dark, only a narrow slot around the axle lets the fire out
    b.lathe([(r * .80, w * .42), (r * .64, w * .42), (r * .56, w * .20), (r * .54, w * .42), (r * .36, w * .46)], segs=14, mats=["rust", "heat", "dark", "dark"], caps=(False, False))
    for i in range(8):
        with b.at(R("Z", 45 * i)):
            x0, x1, h = r * .20, r * .84, w * .95
            p = lambda x, hw: [V((x, -hw, w * .42)), V((x, hw, w * .42)), V((x, hw * .7, h)), V((x, -hw * .7, h))]
            b.loft([p(x0, .060), p((x0 + x1) / 2, .058), p(x1, .105)], mat="gun", smooth=20, caps=(False, False))
    b.lathe([(r * .40, w * .5), (r * .40, w * 1.05), (r * .34, w * 1.2), (r * .22, w * 1.2), (r * .22, w * 1.55), (r * .15, w * 1.65)], segs=14, mats=["gun", "gun", "gun", "brass", "brass"], caps=(False, True), smooth=30)
    rring(b, r * .93, w * 1.12, 10, .030, "gun", up=True)


def knee(b, n, broken=False):
    """Knee joint: bearing with spoked covers, copper coil and the twin pistons behind it: weak point."""
    with b.at(in_leg(n)):
        with b.bone(f"shin_{n}"), b.at(SN):
            for x in (-1, 1):
                with b.at(T(x * .56, 0, 0) @ R("Y", 90 * x)):
                    if broken and x > 0:
                        hub_cracked(b)
                    else:
                        wheel_cover(b)
            # copper coil around the joint, the hot drum shows as thin lines between the turns
            if not broken:
                with b.at(R("Y", 90)):
                    b.lathe([(.462, -.24), (.462, .24)], segs=16, mat="heat", caps=(False, False))
            for k, x in enumerate((-.28, -.14, 0, .14, .28)):
                if broken and k == 2:
                    continue
                with b.at(T(x, 0, 0) @ R("Y", 90)):
                    b.lathe([(.44, -.066), (.485, -.052), (.508, 0), (.485, .052), (.44, .066)], segs=16, mat="copper", caps=(False, False), smooth=50)
            if broken:                                  # the burst turns stand away
                for a0, arc, r0, lift, x0 in ((200, 150, .50, .34, -.06), (20, 110, .50, .26, .05)):
                    pts = []
                    for i in range(9):
                        q = i / 8
                        a = math.radians(a0 + arc * q)
                        rr = r0 + lift * q ** 2
                        pts.append(V((x0 + .18 * q ** 2 * (1 if x0 > 0 else -1), rr * math.cos(a), rr * math.sin(a))))
                    b.tube(pts, .050, segs=8, mat="copper", caps=(True, False))
                    d = (pts[-1] - pts[-2]).normalized()
                    with b.at(aim(pts[-1], pts[-1] + d)):
                        petals(b, .050, 3, .12, .09, int(a0), "copper", deep=.10, thick=.009)
                with b.at(R("Y", 90)):
                    b.lathe([(.438, -.13), (.438, -.012), (.430, -.010), (.430, .010), (.438, .012), (.438, .13)], segs=18, mats=["rust", "dark", "heat", "dark", "rust"], caps=(False, False))
            # safety valve on top
            with b.at(aim((0, -.28, .40), (0, -.75, 1.1))):
                b.lathe([(.12, -.05), (.12, .12), (.07, .15), (.07, .26), (.11, .28), (.11, .36), (.08, .37), (.06, .28)], segs=10, mats=["brass", "brass", "copper", "brass", "brass", "brass", "rubber"], caps=(False, True))
                if not broken:
                    ring_wheel(b, T(.07, 0, .20) @ R("Y", 90), .13, .014, "crimson")
            # guard plate below the joint
            G = [[(-.44, -.52, -.28), (0, -.64, -.24), (.44, -.52, -.28)], [(-.56, -.70, -.50), (0, -.85, -.52), (.56, -.70, -.50)], [(-.52, -.78, -.74), (0, -.92, -.82), (.52, -.78, -.74)]]
            if broken:
                ripped(b, G, "T", 9, [0, .5, 1], [0, .5, 1], deep=.35, curl=.22, n=3, length=.30, trim=.07, t=.06, rows="B", r=.034)
            else:
                hp(b, G, [0, .5, 1], [0, .5, 1], rows="TB", step=.24, r=.034, trim=.07, t=.07, back=True)
        for dx in (-.30, .30):
            ram(b, n, "knee", .125, dx, body="copper", snapped=broken and dx > 0)


def hub_cracked(b):
    """Burst bearing cover: half of the rim gone, the rest split and displaced, fire box open."""
    r, w = .60, .24
    b.lathe([(r, .0), (r, w * .42), (r * .82, w * .44)], segs=24, mats=["gun", "gun"], caps=(True, False), smooth=30)
    b.lathe([(r * .82, w * .44), (r * .78, .02)][::1], segs=24, mat="rubber", caps=(False, False))
    b.lathe([(r * .78, .03), (r * .58, .045), (r * .50, .02), (0, .03)], segs=14, mats=["rust", "dark", "heat"], caps=(False, False))
    for a0, arc, tilt, mv in ((20, 140, 3, (.01, .02, -.045)), (196, 78, -5, (-.02, -.03, -.035))):
        with b.at(T(*mv), R("Y", tilt), R("Z", a0)):
            k = max(4, int(arc / 15))
            rings = []
            for i in range(k + 1):
                a = math.radians(arc * i / k)
                q = V((math.cos(a), math.sin(a), 0))
                j = .02 * ((i * 7) % 3 - 1) if i in (0, k) else 0
                rings.append([q * r * .99 + V((0, 0, w * .46)), q * r * 1.10 + V((0, 0, w * .5)), q * r * 1.10 + V((0, 0, w)), q * r * 1.02 + V((0, 0, w * 1.12)), q * (r * .84 + j) + V((0, 0, w * 1.12)), q * (r * .80 + j) + V((0, 0, w * .5))][::-1])
            b.loft(rings, mat="brass", bevel=.006, smooth=25, angle=40)
            for i in range(0, k, 2):                     # broken spokes
                with b.at(R("Z", arc * (i + .8) / k)):
                    b.loft([[V((x, -hw, .10)), V((x, hw, .10)), V((x, hw * .7, .22)), V((x, -hw * .7, .22))] for x, hw in ((r * (.38 + .1 * (i % 4)), .05), (r * .84, .10))], mat="gun", bevel=.006, smooth=20)
    with b.at(T(-.05, .03, .06) @ R("X", 16) @ R("Y", 12)):    # the cap hangs on its pin
        b.lathe([(.24, .0), (.24, .12), (.20, .16), (.13, .16), (.13, .24), (.09, .26)], segs=14, mats=["gun", "gun", "gun", "brass", "brass"], caps=(True, True), smooth=30)


# ------------------------------------------------------------------ table
def part(fn, *a, **k):
    return lambda b: fn(b, *a, **k)


def arm_side(s):
    def fn(b):
        if s == "L":
            arm(b, s)
        else:
            with b.mirrored():
                arm(b, s)
    return fn


BONES = bone_table()
PARTS = {"body": body, "torso": torso, "head": head, "arm_l": arm_side("L"), "arm_r": arm_side("R"), "chimney": chimney}
for _n in LEGS:
    PARTS[f"leg_{_n.lower()}"] = part(leg, _n)
    PARTS[f"pipe_{_n.lower()}"] = part(pipes, _n)
    PARTS[f"knee_{_n.lower()}"] = part(knee, _n)
for _n in LEGS:
    PARTS[f"pipe_{_n.lower()}_broken"] = part(pipes, _n, True)
    PARTS[f"knee_{_n.lower()}_broken"] = part(knee, _n, True)
PARTS["torso_broken"] = part(torso, True)
PARTS["chimney_broken"] = part(chimney, True)

ASSETS = {"forge_colossus": Asset(parts=PARTS, bones=BONES, soft={f"pipe_{n}": [f"pipe_a_{n}", f"pipe_b_{n}"] for n in LEGS},
                                  budget=150000, size=(None, None, 12.0), tol=.02, ao=.9, extra={"part_suffix": "_part", "no_tears": True})}
