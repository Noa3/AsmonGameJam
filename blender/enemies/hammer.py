"""Hammer Captain (ENM-HAMMER), the feared officer of the iron soldiers: the heavy mech at the river in gameplay-combat.png.

The idea: a walking forge that carries its own anvil. The left shoulder IS the anvil, scarred by blows; the right one is a fur
pad that bears the steam hammer, whose striking face is still hot. A coal fire burns behind the grate in the barrel chest.

hammer_captain.glb: one rig, one mesh per body part, so that the engine can light a part up (instance parameter tell_color)
or swap it for its damaged version:
  torso, head_part, anvil, grate, arm_l, arm_r, leg_l, leg_r      damaged: anvil_broken, grate_broken, head_broken
Bones: the names of the player mechs (root, pelvis, spine_lower, spine_upper, neck, head, shoulder / upper_arm / forearm /
hand / thigh / shin / foot / toe .L .R) and
  socket_weapon_R   grip of the right hand: bone Y = direction of the hammer head (+Z of the model)
  grate_door        hinge of the furnace door (turn about its own axis, 0 = shut, about 110 degrees = open)
  valve             hand wheel on the chest, turns about its axis
  apron_1 .. 3, cloak_1, cloak_2, chain_L, chain_R, tongs, trophy_sword     hanging things
  socket_smoke_L, socket_smoke_R (mouths of the stacks, bone Y = direction), socket_fire (light and sparks of the furnace)

hammer_captain_hammer.glb: origin at the right-hand grip, head along +Z, hot striking face towards +Y (engine -Z), beak -Y.
  node "ram" is the steam piston with the striking face: draw it back along engine +Z by up to RAM_STROKE before a blow and let it
  shoot out to -Z by up to .15 m at the hit. Node "tether" (hose and chain) ends at the fist: hide it on a dropped hammer. The left hand belongs at z = HAMMER_LEFT_GRIP on the shaft for two-handed blows.

Mesh and bind pose are one plain figure; the stance (hammer on the shoulder, anvil forward) is the pose in the node
transforms, solved with inverse kinematics in `stance()`. Shared animations replace it.
"""
import math
import random
import zlib
from dataclasses import replace

from mathutils import Matrix, Vector as V

from aegis import assets as AS
from aegis import ship as SH
from aegis.assets import Asset
from aegis.geo import MIRROR, Build, R, S, T, aim, bezier, body_surf, lerp, linspace, superellipse
from lowpoly import limb, sides, socket_matrix, stud
from soldiers import bar, bellows, bent, cloth, facing, moved, oval, pipe, put, sheet, slab, soiled, solid, soot, stick, strap, turn, turned, weigh

# ------------------------------------------------------------------ frames and bones
LEAN = 17
CH = T(0, .06, 1.78) @ R("X", LEAN)                     # chest: z 0 = waist, 1.28 = neck
UPW = (CH.to_3x3().inverted() @ V((0, 0, 1))).normalized()
NECK = CH @ V((0, -.13, 1.12))
HD = T(*NECK) @ R("X", 9) @ S(.87)
SJ = V((1.06, .02, .95))                                # shoulder joint in the chest frame
SW = CH @ SJ
EL = SW + V((.34, .03, -.63))
WR = EL + V((.10, -.24, -.60))
UA, FA = limb(SW, EL), limb(EL, WR)
UL, FL = (EL - SW).length, (WR - EL).length
HK = 1.72                                               # size of the fists
HF = FA @ T(0, 0, -FL)                                  # hand: -Z to the knuckles, -Y along the weapon
GRIP = V((0, 0, -.205 * HK))
HIP, KNEE, ANK = V((.44, .06, 1.46)), V((.60, -.13, .92)), V((.68, .10, .30))
TH, SHN = limb(HIP, KNEE), limb(KNEE, ANK)
TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
FT = T(ANK.x, ANK.y, 0) @ R("Z", 10)
TOE, HINGE = -.68, -.36
PJ = CH @ T(*SJ) @ R("X", -LEAN) @ R("Y", 7)            # shoulder plates: level, sloping outwards
HAMMER_LEFT_GRIP = 1.15
RAM_STROKE = .17
FIRE = V((0, -.52, .44))                                # middle of the furnace in the chest frame
DOOR = V((.44, -.90, .48))                              # hinge line of the grate
WHEEL = (-58, .74)                                      # angle and height of the valve on the chest


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .4)), None, fwd),
        "pelvis": (V((0, .06, 1.50)), V((0, .06, 1.64)), "root", fwd),
        "spine_lower": (V((0, .06, 1.64)), V((0, .06, 1.78)), "pelvis", fwd),
        "spine_upper": (V((0, .06, 1.78)), CH @ V((0, -.08, 1.00)), "spine_lower", fwd),
        "neck": (CH @ V((0, -.08, 1.00)), NECK, "spine_upper", fwd),
        "head": (NECK, HD @ V((0, 0, .50)), "neck", fwd)}
    left = {
        "shoulder": (CH @ V((.46, .02, 1.02)), SW, "spine_upper", fwd),
        "upper_arm": (SW, EL, "shoulder", fwd),
        "forearm": (EL, WR, "upper_arm", fwd),
        "hand": (WR, HF @ V((0, 0, -.45)), "forearm", fwd),
        "thigh": (HIP, KNEE, "pelvis", fwd),
        "shin": (KNEE, ANK, "thigh", fwd),
        "foot": (ANK, FT @ V((0, HINGE, .10)), "shin", up),
        "toe": (FT @ V((0, HINGE, .10)), FT @ V((0, TOE, .06)), "foot", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    h3 = (MIRROR @ HF).to_3x3()
    g = MIRROR @ HF @ GRIP
    b["socket_weapon_R"] = (g, g + h3 @ V((0, -.4, 0)), "hand.R", h3 @ V((0, 0, 1)))
    b["grate_door"] = (CH @ (DOOR - V((0, 0, .24))), CH @ (DOOR + V((0, 0, .10))), "spine_upper", fwd)
    c = body()(WHEEL[0], WHEEL[1], .03)
    b["valve"] = (CH @ c, CH @ (body()(WHEEL[0], WHEEL[1], .20)), "spine_upper", up)
    for n, p, q, par in (("apron_1", (0, -.48, 1.56), (0, -.56, 1.24), "pelvis"), ("apron_2", (0, -.56, 1.24), (0, -.60, .90), "apron_1"), ("apron_3", (0, -.60, .90), (0, -.62, .52), "apron_2"),
                         ("chain_L", (.42, -.62, 1.54), (.42, -.66, 1.26), "pelvis"), ("chain_R", (-.42, -.60, 1.54), (-.42, -.64, 1.20), "pelvis"),
                         ("tongs", (-.50, -.62, 1.50), (-.50, -.64, .84), "pelvis"), ("trophy_sword", (.70, .44, 1.52), (.78, .50, .60), "pelvis")):
        b[n] = (V(p), V(q), par, fwd)
    b["cloak_1"] = (CH @ V((-.06, .62, 1.06)), V((-.06, .70, 1.95)), "spine_upper", fwd)
    b["cloak_2"] = (V((-.06, .70, 1.95)), V((-.06, .80, 1.15)), "cloak_1", fwd)
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        p, d, L = stack_line(s)
        b[f"socket_smoke_{s}"] = (CH @ (p + d * L), CH @ (p + d * (L + .25)), "spine_upper", fwd)
    b["socket_fire"] = (CH @ FIRE, CH @ (FIRE + V((0, -.3, 0))), "spine_upper", up)
    return b


def body():
    """Barrel chest in the chest frame: surf(angle, z, offset)."""
    return body_surf([(z, z, x, f, k) for z, x, f, k in ((-.06, .50, .42, .42), (.14, .74, .64, .55), (.40, .91, .80, .63), (.68, .97, .84, .67), (.94, .92, .72, .68),
                                                         (1.14, .72, .52, .58), (1.28, .46, .36, .44))], n=2.5)


def stack_line(s):
    """Foot, direction and length of a chimney in the chest frame."""
    if s == "L":
        return V((.50, .50, .95)), (UPW + V((.10, .20, 0))).normalized(), .98
    return V((-.50, .50, .95)), (UPW + V((.06, .30, 0))).normalized(), .84


BONES = bone_table()
M_WEAPON = socket_matrix(BONES, "socket_weapon_R")
C = body()


# ------------------------------------------------------------------ helpers
def rng(*key):
    return random.Random(zlib.crc32(repr(key).encode()))


def val(f, *a):
    return f(*a) if callable(f) else f


def lay(b, surf, an, top, bot, off=0.0, nv=3, mat="gun", inn=None, rim=.032, rmat="brass", rsides="B", walls="BLRT", t=.032, lip=.008, **k):
    """Rolled plate on a body surface: angles an, borders top(a) and bot(a), distance off(a, v)."""
    rows = [[surf(a, lerp(val(top, a), val(bot, a), v), val(off, a, v)) for a in an] for v in (linspace(0, 1, nv) if isinstance(nv, int) else nv)]
    z = (val(top, an[len(an) // 2]) + val(bot, an[len(an) // 2])) / 2
    return sheet(b, rows, mat, inn or (0, 0, z), rim=rim, rmat=rmat, rsides=rsides, walls=walls, t=t, lip=lip, **k)


def scorch(pc, seed, lo=.45, hi=.85):
    """Soot and oil burnt into a plate, uneven from point to point."""
    g = rng("scorch", seed)
    pc["dirt"] = [g.uniform(lo, hi) for _ in pc["v"]]
    return pc


def on(surf, a, z, off=0.0):
    """Frame on a body surface: +Z along the true normal, +Y upwards."""
    n = (surf(a + 2, z, off) - surf(a - 2, z, off)).cross(surf(a, z + .012, off) - surf(a, z - .012, off))
    return facing(surf(a, z, off), n)


def bolt(b, m, r=.022, mat="brass", n=5):
    """Domed rivet head, 15 triangles, small ones 5."""
    with b.at(m):
        b.lathe([(r, 0), (r * .74, r * .50), (0, r * .68)] if r > .0185 else [(r, 0), (0, r * .7)], segs=n, mat=mat, caps=(False, False), smooth=70)


def bolts(b, surf, pts, off=0.0, r=.022, mat="brass", n=5):
    for a, z in pts:
        bolt(b, on(surf, a, z, off), r, mat, n)


def gouge(b, pts, nrm, w=.014, lift=.003, mat="gun"):
    """Scar of a blow: dark groove between two ploughed-up bright ridges, along points on a surface."""
    P, N = [V(p) for p in pts], V(nrm).normalized()
    rows = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = N.cross(d).normalized()
        k = .62 * w * (math.sin(math.pi * (.08 + .84 * i / (len(P) - 1))) + .05)
        rows.append([p + N * .002 - s * k * 1.5, p + N * (lift + k * .14) - s * k, p + N * .0025, p + N * (lift + k * .10) + s * k, p + N * .002 + s * k * 1.4])
    for cols, m in (((0, 1), mat), ((1, 2, 3), "dark"), ((3, 4), mat)):
        sheet(b, [[r[c] for c in cols] for r in rows], m, P[0] - N, walls="", bright=range(len(P)), smooth=15)


def ring_link(b, m, L, w, r, mat, n=6):
    """Chain link, long axis Z, flat in XZ."""
    rings = []
    for i in range(n + 1):
        a = math.tau * (i + .5) / n
        c = V(((w / 2 - r) * math.cos(a), 0, (L / 2 - r) * (math.sin(a) * .55 + .45 * max(-1, min(1, math.sin(a) * 1.9)))))
        o = V((math.cos(a), 0, math.sin(a)))
        rings.append([c + (o * math.cos(t) + V((0, 1, 0)) * math.sin(t)) * r for t in (0, math.tau / 3, math.tau * 2 / 3)])
    with b.at(m):
        return solid(b, rings, mat, smooth=60)


def chain(b, path, L=.120, w=.080, r=.0145, mat="gun", weight=None, n=6, roll=0, fine=6):
    """Real links along a curve; weight(point) = {bone: share}, one value per link, so no link bends."""
    P = bezier(path, fine)
    step, out, acc = L - 3.1 * r, [P[0]], 0.0
    for p, q in zip(P, P[1:]):
        d = (q - p).length
        while acc + d >= step:
            p = p.lerp(q, (step - acc) / d)
            out.append(p)
            d, acc = (q - p).length, 0.0
        acc += d
    for i, (p, q) in enumerate(zip(out, out[1:])):
        c = (p + q) / 2
        pc = ring_link(b, aim(c, q) @ R("Z", 45 + 90 * (i % 2) + roll), L, w, r, mat, n)
        if weight:
            w_ = weight(c)
            pc["w"] = [w_] * len(pc["v"])
    return out


def torn(rows, side, amp, curl, out, seed):
    """Rips one border of a net: uneven teeth and metal bent along `out` (direction)."""
    r = rng("torn", seed)
    rows = [[V(p) for p in row] for row in rows]
    out = V(out).normalized()
    line = rows[-1] if side == "B" else rows[0] if side == "T" else None
    if line is not None:
        prev = rows[-2] if side == "B" else rows[1]
        for i, p in enumerate(line):
            d = (p - prev[i])
            line[i] = p + d.normalized() * (r.uniform(-1, .9) * amp + (.5 * amp if i % 3 == 1 else 0)) + out * curl * r.uniform(.3, 1)
    else:
        c, q = (-1, -2) if side == "R" else (0, 1)
        for i, row in enumerate(rows):
            d = (row[c] - row[q])
            row[c] = row[c] + d.normalized() * (r.uniform(-1, .9) * amp + (.5 * amp if i % 3 == 1 else 0)) + out * curl * r.uniform(.3, 1)
    return rows


ANVIL = [(-.50, .30), (-.50, .17), (-.34, .12), (-.17, .05), (-.13, -.07), (-.20, -.15), (-.34, -.19), (-.34, -.28), (.34, -.28), (.34, -.19), (.20, -.15), (.13, -.07), (.17, .05), (.32, .11),
         (.52, .16), (.66, .25), (.40, .30)]


def anvil_sign(b, m, size, depth=.014, mat="brass", flip=1):
    """Plain anvil relief, the captain's sign."""
    with b.at(m):
        pc = b.prism([(x * size * flip, y * size) for x, y in ANVIL], depth, mat=mat, bevel=0, back=False)
    for i in range(1, len(pc["edge"])):
        pc["edge"][i] = 1


def lock(b, p, d, L, w, mat="bristle", sag=.35):
    """One pointed lock of hair, 6 triangles: a bent ridge, open below, grain and pale tip along its length."""
    p, d = V(p), V(d).normalized()
    u = d.cross(V((0, 0, 1)))
    u = u.normalized() if u.length > .1 else V((1, 0, 0))
    n = u.cross(d).normalized()
    n = n if n.z > 0 else -n
    vs, uv = [], []
    for t, k in ((0, .9), (.50, 1.0)):
        c = p + d * L * t - V((0, 0, L * sag * t * t))
        for i, (x, y) in enumerate(((-1, -.25), (0, .50), (1, -.25))):
            vs.append(c + (u * x + n * y) * w * k)
            uv.append((L * t, i * w))
    vs.append(p + d * L - V((0, 0, L * sag)))
    uv.append((L, w))
    fs = [[0, 1, 4, 3], [1, 2, 5, 4], [3, 4, 6], [4, 5, 6]]
    if (vs[1] - vs[0]).cross(vs[3] - vs[0]).dot(n) < 0:
        fs = [f[::-1] for f in fs]
    pc = b.add(vs, fs, mat, smooth=80, puv=uv, psize=[None] * 4, flat=[True] * 4)
    pc["edge"] = [0, 0, 1, 1]
    return pc


def legs(p, top, length, share=.85, chain_=("apron_1", "apron_2", "apron_3"), base="pelvis"):
    """Weights of cloth over the thighs: follows the legs and keeps its own bones."""
    v = min(1, max(0, (top - p.z) / length))
    s = min(1, max(0, .5 + p.x / .50))
    s = s * s * (3 - 2 * s)
    g = share * min(1, v * 1.5)
    w = {"thigh.L": g * s, "thigh.R": g * (1 - s)}
    x = v * len(chain_)
    i = min(int(x), len(chain_) - 1)
    f = x - i
    names = (base,) + tuple(chain_)
    w[names[i]] = w.get(names[i], 0) + (1 - g) * (1 - f)
    w[names[i + 1]] = w.get(names[i + 1], 0) + (1 - g) * f
    return w


# ------------------------------------------------------------------ torso
def mouth(k=1.0, n=8):
    """Outline of the furnace mouth (x, z), counter-clockwise seen from the front."""
    o = [(-.33, .18), (.33, .18), (.40, .25)] + [(.40 * math.cos(math.pi * i / n), .50 + .28 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-.40, .25)]
    return [(x * k, .46 + (z - .46) * k) for x, z in o]


def yf(x, z=.48):
    """Front plane of the furnace."""
    return -.875 + .10 * (x / .40) ** 2 + .05 * ((z - .55) / .35) ** 2


def torso(b):
    with b.bone("spine_upper"), b.at(CH):
        # dark shell behind everything, open where the furnace is
        sheet(b, [[C(a, z, -.045) for a in linspace(32, 328, 15)] for z in (1.22, .95, .55, .15, -.05)], "dark", (0, 0, .5), walls="", t=0)
        furnace(b)
        breast(b)
        back(b)
        yokes(b)
    for s in ("L", "R"):
        chimney(b, s)
    with b.bone("valve"), b.at(CH):
        valve(b)
    waist(b)
    hips(b)
    apron(b)
    belongings(b)
    cloak(b)


def furnace(b):
    """Arched fire mouth: brass and iron frame, deep black hearth, bed of coals, ash lip."""
    o = mouth()
    ring = lambda k, d: [V((x, yf(x, z) + d, z)) for x, z in mouth(k)]
    solid(b, [ring(1.25, .16), ring(1.25, -.015), ring(1.20, -.045), ring(1.13, -.045), ring(1.11, -.030), ring(1.045, -.050), ring(1.0, -.035), ring(1.0, .06)], "gun",
          mats=["gun", "gun", "gun", "dark", "brass", "brass", "dark"], bright=(1, 4), smooth=35)
    for x, z in mouth(1.165)[:2] + mouth(1.165)[3:12:2]:
        bolt(b, facing((x, yf(x, z) - .044, z), (x * .25, -1, 0)), .019, "steel")
    sheet(b, [[V((x, yf(x, z) + d, z)) for x, z in mouth(k) + mouth(k)[:1]] for k, d in ((1.22, .03), (1.80, .13))], "dark", (0, .5, .46), walls="", t=0)
    hearth = [[V((x * k, yf(x, z) + d, z)) for x, z in o] for k, d in ((1.0, .0), (.97, .18), (.86, .40))]
    solid(b, hearth, "dark", caps=(False, False), inward=True)
    c = V((0, -.44, .46))
    fan = [[0, i + 1, (i + 1) % len(o) + 1] for i in range(len(o))]
    high = [(hearth[2][f[1] - 1].z + hearth[2][f[2] - 1].z) / 2 for f in fan]
    b.add([c] + hearth[2], fan, ["coal" if z < .58 else "dark" for z in high], smooth=10)
    # the coals: uneven bed that rises to the back, loose lumps in front
    r = rng("coal")
    nx, ny = 8, 4
    bed = [[V((lerp(-.39, .39, i / nx), yf(0) + .035 + .10 * j, .20 + .050 * j + r.uniform(-.018, .035) + .05 * math.sin(i * .9 + j))) for i in range(nx + 1)] for j in range(ny + 1)]
    sheet(b, bed, "coal", (0, -.6, -.5), walls="", smooth=12)
    for i in range(11):
        x, j = r.uniform(-.34, .34), r.uniform(0, 1)
        k = r.uniform(.026, .050)
        with b.at(T(x, yf(0) + .06 + .18 * j, .25 + .07 * j) @ R("X", r.uniform(0, 180)) @ R("Z", r.uniform(0, 180))):
            solid(b, [[V((x_ * k * q, y_ * k * q, z_ * k)) for x_, y_ in ((-1, -.7), (.8, -1), (1, .8), (-.6, 1))] for z_, q in ((-.8, .5), (0, 1), (.8, .45))], ("coal", "dark", "heat")[i % 3], caps=(True, True), smooth=10)
    # ash lip
    xs = linspace(-.43, .43, 7)
    lip = lambda x, d, z: V((x, yf(x) - d, z))
    sheet(b, [[lip(x, -.03, .185) for x in xs], [lip(x, .11, .160) for x in xs], [lip(x, .118, .118) for x in xs], [lip(x, -.06, .070) for x in xs]], "old_iron", (0, -.6, .12), walls="LR", t=.02, bright=(1,), smooth=25)
    sheet(b, [[lip(x * .9, -.02, .195 + .02 * math.sin(x * 9)) for x in xs], [lip(x * .86, .085, .172) for x in xs]], "coal", (0, -.7, 0), walls="", smooth=40)
    soot(b, (0, -1.02, .80), .24, .8)
    soot(b, (.30, -.95, .72), .17, .6)
    soot(b, (-.30, -.95, .72), .17, .6)
    soot(b, (0, -1.0, .05), .22, .5)


def breast(b):
    for s in sides(b):
        an = linspace(31, 104, 8)
        # lower lame, main breast plate
        lay(b, C, an, .44, lambda a: .02 + .05 * (a - 31) / 73, .010, 3, "gun", rmat=None, rsides="BL", smooth=50)
        lay(b, C, an, lambda a: 1.00 - .05 * max(0, a - 70) / 34, lambda a: .34 + .05 * (a - 31) / 73, .046, (0, .25, .55, 1), "gun", rsides="LRB", smooth=50)
        bolts(b, C, [(a, .40 + .05 * (a - 31) / 73) for a in (42, 56, 70, 84, 97)], .046, .021)
        bolts(b, C, [(a, .07 + .05 * (a - 31) / 73) for a in (44, 62, 80, 97)], .010, .019, "steel")
        # harness strap with a buckle
        if s == "L":
            pts = [C(a, z, o) for a, z, o in ((57, 1.05, .07), (58, .92, .066), (60, .66, .064), (61, .42, .064), (62, .20, .03), (63, .02, .03))]
            bar(b, pts, lambda i: V((math.sin(math.radians(58)), -math.cos(math.radians(58)), 0)), .085, .016, "harness")
            m = on(C, 60, .60, .066)
            slab(b, m, .125, .100, .016, "brass")
            slab(b, m @ T(0, 0, .016), .070, .052, .004, "dark", bright=False)
    # flanks: two lames each
    for s in sides(b):
        lay(b, C, linspace(100, 134, 4), 1.00, .42, .030, 3, "gun", rim=0, rsides="", walls="BL", smooth=50)
        lay(b, C, linspace(99, 136, 4), .50, .06, .012, 3, "gun", rim=0, rsides="", walls="B", smooth=50)
    # arched brow above the fire: heat-tinted steel, brass lip; the chest plate above it carries the sign
    def cy(x, z):
        rx, rf = C(90, z).x, -C(0, z).y
        return -rf * max(0, 1 - abs(x / rx) ** 2.5) ** .4

    def brow(k, d, w=.585, h=.430, on_chest=False):
        out = []
        for i in range(13):
            a = math.radians(lerp(-14, 194, i / 12))
            x, z = w * k * math.cos(a), .50 + h * k * math.sin(a)
            out.append(V((x, (cy(x, z) if on_chest else yf(x, min(z, .80))) - d, z)))
        return out
    rows = [brow(1.02, .034, on_chest=True), brow(.99, .052, on_chest=True), brow(.945, .135), brow(.915, .165), brow(.875, .165), brow(.855, .060)]
    sheet(b, rows, "gun", (0, -.45, .45), walls="LR", t=.03, bands=["gun", "gun", "temper", "brass", "dark"], bright=(3,), smooth=40)
    for i in (2, 4, 6, 8, 10):
        p, q = rows[1][i], rows[2][i]
        bolt(b, facing(p.lerp(q, .30), (p.x * .6, -.55, .8)), .020, "steel")
    an = linspace(-33, 33, 9)
    foot = lambda a: .50 + .43 * math.sqrt(max(0, 1 - (C(a, .9).x / .60) ** 2)) - .01
    lay(b, C, an, lambda a: 1.14 - .03 * abs(a) / 33, foot, .032, 3, "gun", rim=0, rsides="", walls="LR", smooth=50)
    anvil_sign(b, on(C, 0, 1.030, .034) @ T(-.02, .0, -.004), .30, .024)
    bolts(b, C, [(-27, 1.05), (27, 1.05), (-17, 1.095), (17, 1.095)], .034, .020)
    # belly plate under the ash lip
    lay(b, C, linspace(-42, 42, 7), .10, -.045, .016, 2, "gun", rim=.026, smooth=50)
    bolts(b, C, [(a, .015) for a in (-33, -16, 0, 16, 33)], .018, .017, "steel")
    # the wheel's pipe: copper, from the valve down into the frame of the furnace
    pipe(b, [C(-58, .74, .05), C(-50, .78, .13), C(-43, .74, .13), V((-.47, yf(.4) - .05, .60)), V((-.43, yf(.4) - .01, .56))], .030, "copper", n=8)
    with b.at(on(C, -43, .74, .09)):
        b.lathe([(.040, -.03), (.052, -.02), (.052, .09), (.040, .10)], segs=8, mat="brass", caps=(False, True), smooth=30)
    # bolted patch over an old hole and two scars on his left breast
    with b.at(on(C, 82, .66, .048) @ R("Z", 9)):
        scorch(slab(b, T(0, 0, 0), .22, .25, .014, "copper"), "patch", .25, .75)
        for x in (-.082, .082):
            for y in (-.098, 0, .098):
                bolt(b, T(x, y, .012), .015, "steel", 5)
    for z0, z1 in ((.95, .70), (.86, .58)):
        pts = [C(lerp(34, 51, t), lerp(z0, z1, t), .050) for t in (0, .33, .66, 1)]
        gouge(b, pts, C(43, .8, .2) - C(43, .8), .016)


def valve(b):
    m = on(C, WHEEL[0], WHEEL[1], .045)
    with b.at(m):
        b.lathe([(.070, 0), (.070, .03), (.040, .045), (.026, .05), (.026, .11), (.034, .115), (.034, .135), (.012, .15)], segs=10, mats=["brass", "brass", "gun", "steel", "brass", "brass", "brass"], caps=(False, True), smooth=30)
        n = 12
        rings = [[V((math.cos(a) * (.128 + .016 * math.cos(t)), math.sin(a) * (.128 + .016 * math.cos(t)), .105 + .016 * math.sin(t))) for t in (0, 1.571, 3.142, 4.712)] for a in (math.tau * i / n for i in range(n + 1))]
        solid(b, rings, "oxide", smooth=60)
        for i in range(5):
            a = math.tau * i / 5
            stick(b, (math.cos(a) * .02, math.sin(a) * .02, .115), (math.cos(a) * .125, math.sin(a) * .125, .106), .011, "oxide", n=4)


def back(b):
    """Smooth hump of three overlapping plates, fire slots low down, one riveted repair."""
    crest = lambda a: .022 * max(0, 1 - abs(a - 180) / 20)
    an = [118, 133, 148, 164, 180, 196, 212, 227, 242]
    for i, (z1, z0, o, m) in enumerate(((.38, -.05, .012, "gun"), (.78, .30, .040, "gun"), (1.20, .68, .068, "gun"))):
        dip = lambda a, k=.05: k * max(0, 1 - abs(a - 180) / 62)
        lay(b, C, an, z1, lambda a, z0=z0: z0 - dip(a), lambda a, v, o=o: o + crest(a) + .012 * v, 3 if i < 2 else 4, m, rmat="brass" if i == 2 else None, rsides="BLR", smooth=55)
        bolts(b, C, [(a, z0 + .055 - dip(a)) for a in (128, 145, 162, 198, 215, 232)], o + .010, .022)
    for s in (-1, 1):                # louvres of the ash box
        for k in range(3):
            with b.at(on(C, 180 + s * 24, .10 + .075 * k, .022)):
                sheet(b, [[(-.095, .030, .004), (.095, .030, .004)], [(-.095, -.012, .034), (.095, -.012, .034)]], "gun", (0, .1, -.2), walls="LRB", t=.014, bright=(0,), smooth=10)
                b.add([V((-.085, -.030, .003)), V((.085, -.030, .003)), V((.085, .004, .003)), V((-.085, .004, .003))], [[0, 1, 2, 3]], "coal")
        soot(b, C(180 + s * 24, .30, .03), .16, .8)
    with b.at(on(C, 218, .86, .078) @ R("Z", -12)):
        scorch(slab(b, T(0, 0, .004), .22, .21, .014, "copper"), "patch", .25, .75)
        for x in (-.085, .085):
            for y in (-.078, .078):
                bolt(b, T(x, y, .012), .016, "steel", 5)
    for z0, z1, a0 in ((1.02, .86, 146), (.95, .76, 150)):
        gouge(b, [C(lerp(a0, a0 + 22, t), lerp(z0, z1, t), .080 + .022 * max(0, (t - .3))) for t in (0, .33, .66, 1)], C(a0 + 10, .9, .2) - C(a0 + 10, .9), .015)


def yokes(b):
    """Sloping plates from the neck to the shoulders and the high collar that swallows the chin."""
    for s in sides(b):
        def Y(x, th, o=0.0):
            k = (x - .30) / .74
            a = math.radians(th)
            ry = lerp(.50, .46, k) + o
            rz = lerp(.50, .31, k ** .8) + o
            return V((x, .02 + ry * math.sin(a) * (1.18 if th < 0 else 1.10), .86 + rz * math.cos(a) + .035 * math.sin(math.pi * min(1, max(0, k)))))
        ths = (-88, -64, -40, -16, 10, 36, 62, 84)
        rows = [[Y(x, th) for x in (.32, .46, .62, .80, .98)] for th in ths]
        sheet(b, rows, "gun", (.6, 0, .5), t=.036, rim=.034, rmat="brass", rsides="LRTB", walls="TBLR", lip=.010, smooth=50)
        sheet(b, [[Y(x, th, -.045) for x in (.30, .62, 1.0)] for th in (-96, -50, 0, 50, 92)], "dark", (.6, 0, .5), walls="", t=0)
        for x, th in ((.40, -76), (.66, -76), (.90, -76), (.40, 74), (.66, 74), (.90, 74), (.90, -28), (.90, 22)):
            p = Y(x, th)
            bolt(b, facing(p, Y(x, th, .1) - p), .022)
        if s == "R":
            pts = [Y(lerp(.44, .84, t), lerp(-52, 16, t), .002) for t in linspace(0, 1, 6)]
            gouge(b, pts, Y(.64, -18, .1) - Y(.64, -18), .018)
            pts = [Y(lerp(.50, .72, t), lerp(-66, -40, t), .002) for t in (0, .33, .66, 1)]
            gouge(b, pts, Y(.61, -53, .1) - Y(.61, -53), .012)
        else:
            m = facing(Y(.60, -34, .004), Y(.60, -34, .1) - Y(.60, -34)) @ R("Z", 12)
            with b.at(m):
                scorch(slab(b, T(0, 0, 0), .24, .19, .016, "copper"), "patch", .25, .75)
                for x in (-.092, .092):
                    for y in (-.068, .068):
                        bolt(b, T(x, y, .014), .015, "steel")
        # socket of the arm: dark drum with a steel ring
        with b.at(T(.84, SJ.y, SJ.z - .03) @ R("Y", 90)):
            b.lathe([(.36, -.16), (.36, .02), (.345, .04), (.30, .04), (.28, .10)], segs=14, mats=["gun", "steel", "gun", "dark"], caps=(False, True), smooth=30)
    for x, y, z, r_, k_ in ((.52, .42, 1.06, .34, .75), (-.52, .42, 1.06, .34, .75), (.34, -.30, 1.20, .20, .45), (-.34, -.30, 1.20, .20, .45), (.84, -.40, .86, .26, .5), (-.84, -.40, .86, .26, .5)):
        soot(b, (x, y, z), r_, k_)
    ring = [360 / 16 * i for i in range(17)]
    sheet(b, [[C(a, 1.06, -.02) for a in ring], [V((math.sin(math.radians(a)) * .41, -.03 - math.cos(math.radians(a)) * .41, 1.13)) for a in ring]], "dark", (0, 0, .4), walls="", t=0, smooth=60)
    sheet(b, [[V((math.sin(math.radians(a)) * q, -.04 - math.cos(math.radians(a)) * q, z)) for a in ring] for q, z in ((.37, 1.17), (.06, 1.12))], "rubber", (0, 0, .4), walls="", t=0, smooth=60)
    # collar: three rings of iron, high at the back
    rows = [(1.02, .46, .46, .46, 0, .0), (1.19, .405, .415, .41, 0, -.03), (1.215, .420, .430, .425, 0, -.03), (1.29, .380, .390, .395, 0, -.05), (1.305, .350, .360, .365, 0, -.05), (1.12, .30, .30, .32, 0, -.05)]
    lift = lambda j, i, p: p + V((0, 0, (.10 * max(0, p.y / .45) - .085 * max(0, -p.y / .45) ** 2) * (j > 0) * (j < 5)))
    turned(b, rows, 20, "gun", mats=["gun", "oxblood", "oxblood", "brass", "dark"], bright=(1, 3), sup=2.1, mod=lift, smooth=35)
    for i in range(10):
        a = math.radians(36 * i + 18)
        p = V((math.sin(a) * .410, -.03 - math.cos(a) * .417, 1.245))
        p.z += .10 * max(0, p.y / .45) - .085 * max(0, -p.y / .45) ** 2
        bolt(b, facing(p, (math.sin(a), -math.cos(a), .25)), .020)


def chimney(b, s):
    """Short riveted stack with a rain collar; the left one is dented and patched."""
    p, d, L = stack_line(s)
    n = 10
    with b.bone("spine_upper"), b.at(CH):
        with b.at(aim(p, p + d)):
            rr = [(-.10, .20), (.02, .19), (.05, .145), (L - .34, .120), (L - .335, .150), (L - .27, .150), (L - .265, .120), (L - .10, .120), (L - .07, .175), (L, .185), (L, .150), (L - .16, .078)]
            mm = ["gun", "gun", "gun", "brass", "brass", "brass", "gun", "gun", "gun", "steel", "dark"]
            g = rng("stack", s)
            bend = [1 + g.uniform(-.06, .06) for _ in range(n)]
            rings = [[V((r * (bend[i] if 2 <= j <= 7 else 1) * math.cos(math.tau * i / n), r * (bend[(i * 5) % n] if 2 <= j <= 7 else 1) * math.sin(math.tau * i / n), z)) for i in range(n)] for j, (z, r) in enumerate(rr)]
            solid(b, rings, "gun", mats=mm, bright=(3, 5, 9), smooth=65)
            b.add([V((math.cos(math.tau * i / n) * .082, math.sin(math.tau * i / n) * .082, L - .15)) for i in range(n)], [list(range(n))], "coal")
            for i in range(6):
                with b.at(R("Z", 60 * i + 15) @ T(.150, 0, L - .302) @ R("Y", 90)):
                    bolt(b, T(0, 0, 0), .015, "steel", 5)
            if s == "L":
                with b.at(R("Z", -110) @ T(.120, 0, .30) @ R("Y", 90) @ R("Z", 90)):
                    scorch(slab(b, T(0, 0, .002), .085, .20, .014, "copper"), "patch", .25, .75)
        soot(b, p + d * L, .30, .9)
        soot(b, p + d * L * .6, .22, .5)


def waist(b):
    p0, p1 = V((0, .06, 1.56)), CH @ V((0, .0, .02))
    pc = bellows(b, p0, (p0 + p1) / 2 + V((0, .01, 0)), p1, .475, .470, 20, 3, ("pelvis", "spine_upper"), mat="harness", deep=.020)

    def w(p):
        t = min(1, max(0, (p.z - 1.58) / .20))
        return {"pelvis": max(0, 1 - 2 * t), "spine_lower": 1 - abs(2 * t - 1), "spine_upper": max(0, 2 * t - 1)}
    weigh(b, pc, w)


def hips(b):
    with b.bone("pelvis"):
        with b.at(T(0, .06, 0)):
            turned(b, [(1.20, .16, .16, .18), (1.34, .40, .32, .34), (1.48, .53, .43, .45), (1.60, .55, .45, .47)], 16, "dark", sup=2.4, caps=(True, False))
            turned(b, [(1.478, .555, .455, .475), (1.486, .585, .485, .505), (1.655, .600, .500, .520), (1.663, .565, .465, .485)], 18, "leather", sup=2.4, bright=(0, 2), smooth=50)
            for i in range(14):
                a = 360 / 14 * i + 13
                x, y = superellipse(a, .594, .494, .514, 2.4)
                if abs((a + 180) % 360 - 180) > 22:
                    bolt(b, facing((x, y, 1.572), (x, y * 1.2, 0)), .024)
        # buckle like a furnace lid
        with b.at(facing((0, -.462, 1.570), (0, -1, -.06))):
            b.lathe([(.165, -.03), (.165, .035), (.150, .055), (.128, .055), (.120, .035), (.0, .040)], segs=16, mats=["gun", "brass", "brass", "brass", "dark"], caps=(False, False), smooth=35)
            anvil_sign(b, T(-.012, .008, .034), .165, .020)
            for i in range(8):
                bolt(b, R("Z", 45 * i + 22) @ T(.139, 0, .054), .011, "steel", 5)
        # mail skirt around the sides and the back, torn hem
        an = linspace(38, 322, 23)
        r = rng("mail")
        hem = [r.uniform(-.05, .05) + .03 * (-1) ** i for i in range(len(an))]

        def M(i, a, v):
            x, y = superellipse(a, .575 + .16 * v, .46 + .12 * v, .48 + .15 * v, 2.3)
            f = 1 + .035 * v * math.sin(a * .21)
            return (x * f, y * f + .06, 1.50 - .50 * v + (hem[i] if v == 1 else 0))
        pc = cloth(b, [[M(i, a, v) for i, a in enumerate(an)] for v in (0, .35, .7, 1)], "mail", lambda p: legs(p, 1.50, .55, .80, ("pelvis",)), t=.008)
        soiled(b, pc, lambda p: (min(1, max(0, (1.50 - p.z) / .60)), 0))


def apron(b):
    """Smith's apron: thick hide, burnt through in several places, with a stitched border, and an oxblood strip over it."""
    nu, nv = 14, 15
    top, L = 1.575, 1.06
    half = lambda v: .41 + .12 * v ** .8
    r = rng("apron")
    hem = [r.uniform(-.045, .035) + (.05 if i in (3, 4) else 0) - (.05 if i in (9, 10) else 0) for i in range(nu + 1)]
    holes = [(3, 9, .074), (10, 6, .056), (11, 11, .088), (2, 5, .042)]       # column, row, radius in metres

    def P(x, v):
        """Cloth over x in metres at height v."""
        y = -.44 - .125 * min(1, v * 3.2) - .055 * v + .16 * x * x * (1 - .45 * v)
        y += .020 * v * math.sin(x * 17 + 1.0) + .012 * v * math.sin(x * 31 + v * 4)
        return V((x, y, top - L * v))
    grid = [[((2 * i / nu - 1) * half(j / nv), j / nv * L) for i in range(nu + 1)] for j in range(nv + 1)]
    burnt = []
    for ci, cj, rad in holes:              # the eight neighbours of a grid point form a ragged ring, the point goes
        x0, z0 = grid[cj][ci]
        burnt.append((x0, z0, rad))
        for di, dj in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
            x, z = grid[cj + dj][ci + di]
            k = rad * r.uniform(.78, 1.18) / math.hypot(x - x0, z - z0)
            grid[cj + dj][ci + di] = (x0 + (x - x0) * k, z0 + (z - z0) * k)
    vs = [P(x, min(1, z / L)) + V((0, 0, hem[i] if j == nv else 0)) for j, row in enumerate(grid) for i, (x, z) in enumerate(row)]
    fs, n = [], nu + 1
    for j in range(nv):
        for i in range(nu):
            if any(ci - 1 <= i <= ci and cj - 1 <= j <= cj for ci, cj, _ in holes):
                continue
            q = [j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1]
            fs += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    k = len(vs)
    vs2 = vs + [p + V((0, .016, 0)) for p in vs]
    with b.bone("pelvis"):
        pc = put(b, vs2, fs + [[i + k for i in f[::-1]] for f in fs], "leather", smooth=70)
        weigh(b, pc, lambda p: legs(p, top, L))
        pc["dirt"] = []
        for p in pc["v"]:
            d = min(math.hypot(p[0] - x0, top - p[2] - z0) / rad for x0, z0, rad in burnt)
            pc["dirt"].append((1 - .95 * max(0, min(1, 2.1 - d))) * (1 - .55 * max(0, (top - p[2]) / L) ** 3))
        # rolled border left and right, held by studs
        for s in (-1, 1):
            pts = [P(s * (half(v) - .012), v) + V((0, -.006, 0)) for v in (0, .2, .4, .6, .8, .985)]
            pc = bar(b, pts, lambda i: V((0, -1, 0)), .046, .014, "harness")
            weigh(b, pc, lambda p: legs(p, top, L))
            for v in (.10, .28, .46, .64, .82):
                p = P(s * (half(v) - .012), v) + V((0, -.006, 0))
                bolt(b, facing(p, (0, -1, 0)), .016, "brass", 5)
                w = legs(p, top, L)
                b.pieces[-1]["w"] = [w] * len(b.pieces[-1]["v"])
        # oxblood strip with torn end, left of the middle
        us = (-1, -.55, -.1, .4, 1)
        tear = (.03, -.10, .05, -.06, .08)

        def strip(u, v, i):
            x = -.085 + .125 * u * (1 + .10 * v) - .03 * v
            vv = .015 + .80 * v
            p = P(x, vv) + V((0, -.030 - .016 * math.sin(u * 3.1 + v * 2) * v - .010 * math.cos(u * 6), 0))
            p.z += tear[i] if v == 1 else 0
            return p
        pc = cloth(b, [[strip(u, v, i) for i, u in enumerate(us)] for v in (0, .2, .45, .7, 1)], "oxblood", lambda p: legs(p, top, L), t=.006)
        soiled(b, pc, lambda p: ((top - p.z) / L * 1.05, .3))
    with b.bone("apron_2"):           # brass weight marks sewn on the strip: blows counted
        for k in range(3):
            p = P(-.09, .20 + .055 * k) + V((0, -.046, 0))
            with b.at(facing(p, (0, -1, 0)) @ R("Z", -4)):
                slab(b, T(0, 0, 0), .150, .026, .008, "brass")
            w = legs(p, top, L)
            b.pieces[-1]["w"] = [w] * len(b.pieces[-1]["v"])


def belongings(b):
    """Chains, tongs, pouch, broken sword of a fallen mech."""
    def sag(bone, z0):
        return lambda p: (lambda t: {"pelvis": 1 - t, bone: t})(min(1, max(0, (z0 - p.z) / .22)))
    with b.bone("pelvis"):
        chain(b, [V((.17, -.54, 1.56)), V((.34, -.66, 1.36)), V((.60, -.60, 1.27)), V((.84, -.30, 1.32)), V((.82, .10, 1.46)), V((.64, .26, 1.56))], .155, .098, .0170, "gun", sag("chain_L", 1.50))
        chain(b, [V((-.17, -.54, 1.56)), V((-.30, -.64, 1.42)), V((-.50, -.64, 1.34)), V((-.78, -.44, 1.34)), V((-.84, -.05, 1.44)), V((-.64, .22, 1.56))], .155, .098, .0170, "brass", sag("chain_R", 1.50))
        for x, y in ((.17, -.52), (-.17, -.52), (.63, .24), (-.63, .22)):     # eyes on the belt
            with b.at(facing((x, y, 1.57), (x * .8, y, 0))):
                b.lathe([(.050, -.05), (.050, .012), (.036, .024), (.0, .026)], segs=8, mat="brass", caps=(False, False), smooth=30)
        # pouch for the tools
        with b.at(facing((-.50, .42, 1.46), (-.75, .66, 0))):
            box = lambda k, z: [V((x * .135 * k, y * .15 * k, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            solid(b, [box(.96, 0), box(1, .05), box(.88, .13)], "harness", caps=(False, True), bright=(1,), smooth=15)
            sheet(b, [[(-.145, .155, 0), (.145, .155, 0)], [(-.145, .150, .142), (.145, .150, .142)], [(-.11, -.03, .150), (.11, -.03, .150)]], "leather", (0, 0, 0), walls="BLR", back="harness", t=.01, smooth=25)
            bolt(b, T(0, .0, .150), .020, "brass")
    with b.bone("tongs"):              # smith's tongs on a hook, jaws still hot
        ring_link(b, T(-.50, -.625, 1.475) @ R("Z", 20), .17, .12, .016, "gun")
        o = V((-.50, -.635, 0))
        for s in (-1, 1):
            pts = [o + V(p) for p in ((s * .045, -.010 * s, 1.44), (s * .060, -.010 * s, 1.28), (s * .035, -.012 * s, 1.09), (-s * .012, -.012 * s, .98), (-s * .060, -.010 * s, .90), (-s * .070, 0, .82), (-s * .020, 0, .745))]
            pipe(b, pts, [.016, .019, .020, .030, .026, .024, .016], "gun", n=5, mats=["gun"] * 4 + ["temper", "heat"], caps=(True, True), bright=(1,))
        with b.at(facing(o + V((0, -.026, .985)), (0, -1, 0))):
            bolt(b, T(0, 0, 0), .030, "steel", 8)
    with b.bone("trophy_sword"):       # broken blade with a gilded guard, hangs point down from two chains
        for dx in (-.10, .10):
            chain(b, [V((.70 + dx * .2, .44 + dx, 1.50)), V((.73 + dx * .2, .46 + dx, 1.40)), V((.75, .47 + dx, 1.28))], .100, .066, .0120, "gun", n=6)
        with b.at(T(.755, .47, 1.22) @ R("X", 9) @ R("Y", -4) @ R("Z", 78) @ R("X", 180)):
            solid(b, [[V((x, y, z)) for x, y in ((-w, 0), (-w * .5, -t), (w * .5, -t), (w, 0), (w * .5, t), (-w * .5, t))] for z, w, t in ((.02, .078, .016), (.30, .074, .015), (.52, .070, .014))]
                  + [[V((-.068, 0, .50)), V((-.03, -.013, .66)), V((.03, -.013, .57)), V((.066, 0, .70)), V((.03, .013, .58)), V((-.03, .013, .655))]], "steel", cols=["steel", "gun", "steel", "steel", "gun", "steel"], caps=(True, True), smooth=10)
            solid(b, [[V((x, y * d, z + h * zz)) for y, zz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, z, h, d in ((-.19, .06, .012, .02), (-.16, .02, .030, .032), (0, 0, .040, .042), (.16, .02, .030, .032), (.19, .06, .012, .02))], "gold", caps=(True, True), smooth=25)
            b.lathe([(.030, -.26), (.034, -.15), (.030, -.03)], segs=8, mat="cloth_dark", caps=(False, False), smooth=60)
            b.lathe([(0, -.335), (.045, -.31), (.045, -.275), (.026, -.25)], segs=8, mat="gold", caps=(False, False), smooth=40)
            gouge(b, [V((-.05, -.0165, .18)), V((.0, -.0165, .22)), V((.05, -.0165, .24))], (0, -1, 0), .008)


def cloak(b):
    """Torn oxblood cloth down the back: gathered at two pins, deep uneven folds, one long rip."""
    us = [-1, -.80, -.58, -.34, -.12, .08, .22, .225, .44, .66, .84, 1]        # the rip runs between columns 6 and 7
    r = rng("cloak")
    hem = [r.uniform(-.09, .09) + .06 * (-1) ** i - (.16 if i in (8, 9) else 0) + (.17 if i in (1, 2) else 0) for i in range(len(us))]
    fold = [.00, .055, -.020, .065, .010, .060, -.005, -.005, .070, .005, .050, -.010]
    line = [CH @ C(176, 1.13, .10), CH @ C(176, .84, .12), CH @ C(176, .42, .12), V((-.03, .70, 1.86)), V((-.04, .76, 1.50)), V((-.05, .82, 1.08))]
    rows = []
    for j, q in enumerate(line):
        w = (.27, .29, .33, .37, .40, .42)[j]
        rows.append([])
        for i, u in enumerate(us):
            k = (.35, .55, .8, 1.0, 1.15, 1.3)[j]
            x = u * w - .05 + (.055 * max(0, j - 2) * (-1 if i <= 6 else 1) * max(0, 1 - abs(u - .22) / .5) if j > 2 else 0)
            z = hem[i] if j == 5 else -.10 * (1 - u * u) * (j == 0) - .05 * (1 - u * u) * (j == 1)
            rows[-1].append(q + V((x, fold[i] * k * 1.25 - .05 * u * u * (j < 3) * 1.2, z)))

    def w(p):
        if p.z > 2.0:
            t = min(1, max(0, (2.75 - p.z) / .75))
            return {"spine_upper": 1 - t, "cloak_1": t}
        t = min(1, (2.0 - p.z) / .6)
        return {"cloak_1": 1 - t, "cloak_2": t}
    deep = lambda p: .5 - .5 * math.cos((p.x + .05) * 21)
    with b.bone("cloak_1"):
        for c0, c1 in ((0, 7), (7, 12)):      # two lengths, whole above the rip
            part = [row[c0:c1] for row in rows]
            pc = cloth(b, part, "oxblood", w, t=.008)
            soiled(b, pc, lambda p: ((2.9 - p.z) / 1.95, deep(p)))
    with b.bone("spine_upper"):
        for i in (0, -1):
            p = rows[0][i]
            bolt(b, facing(p + V((0, .012, -.02)), (0, 1, .15)), .060, "brass", 9)
        pipe(b, [rows[0][i] + V((0, .012, .010)) for i in (0, 2, 4, 6, 8, 10, 11)], [.020, .040, .034, .042, .036, .040, .020], "cloth_wine", n=6, caps=(True, True))


# ------------------------------------------------------------------ furnace door
def grate(b, broken=False):
    """Barred door of the furnace, hinged on his left side."""
    hinge = T(*DOOR) @ R("Z", 62) @ R("X", 9) @ T(*-DOOR) if broken else T()
    g = rng("grate", broken)
    with b.bone("grate_door"), b.at(CH, hinge):
        y = lambda x, z: yf(x, z) - .062
        ring = lambda k, d: [V((x, y(x, z) + d, z)) for x, z in mouth(k)]
        if not broken:
            solid(b, [ring(.99, .030), ring(.99, -.010), ring(.97, -.022), ring(.90, -.022), ring(.89, .016), ring(.99, .030)], "gun", bright=(1,), smooth=25)
        else:                              # the frame burst open: two bent halves
            for lo, hi, sd in ((0, 7, 3), (8, 12, 5)):
                o = (mouth(.94) + mouth(.94))[lo:hi + 1]
                pts = [V((x + g.uniform(-.02, .02), y(x, z) + g.uniform(-.05, .02) - (.10 if i in (0, hi - lo) else 0), z + g.uniform(-.02, .02))) for i, (x, z) in enumerate(o)]
                bar(b, pts, lambda i: V((0, -1, 0)), .075, .030, "gun", ends=True)
                bar(b, [q + V((0, .030, 0)) for q in pts], lambda i: V((0, 1, 0)), .075, .002, "dark", bright=())
                for p in (pts[0], pts[-1]):
                    with b.at(T(*p)):
                        solid(b, [[V((x * k, yy * k, z * 1.0)) for x, yy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, k in ((-.02, .034), (.03, .010))], "temper", caps=(True, True), smooth=10)
        for i in range(7):
            x = (i - 3) * .108
            zt = .50 + .28 * math.sqrt(max(0, 1 - (x / .40) ** 2)) - .03
            z0 = .20 + (.04 if abs(i - 3) == 3 else 0)
            r = .0195
            if broken:
                k = g.uniform(.30, .75)
                top_ = i in (1, 4, 5)
                if i == 3:
                    continue
                a, c = (zt, lerp(zt, z0, k)) if top_ else (z0, lerp(z0, zt, k))
                sw = V((g.uniform(-.06, .06), -g.uniform(.06, .22), 0))
                pts = [V((x, y(x, a), a)), V((x, y(x, a), lerp(a, c, .5))) + sw * .25, V((x, y(x, a), lerp(a, c, .84))) + sw * .75, V((x, y(x, a), c)) + sw]
                pipe(b, pts, [r, r, r * .95, r * .6], "gun", n=6, mats=["gun", "temper", "heat"], caps=(False, True))
            else:
                bow = .020 if i in (2, 5) else 0
                pipe(b, [V((x, y(x, z0), z0)), V((x + bow * (1 if i == 2 else -1), y(x, .5) - .014, .48)), V((x, y(x, zt), zt))], [r, r * .92, r], "gun", n=6, bright=(0,))
        for z, w in ((.34, .365), (.60, .345)):
            if broken and z > .5:
                continue
            pts = [V((x * w, y(x * w, z) - .024, z + (.05 * x if broken else 0))) for x in (-1, -.5, 0, .5, 1)]
            bar(b, pts, lambda i: V((0, -1, 0)), .046, .016, "gun")
            bar(b, [q + V((0, .016, 0)) for q in pts], lambda i: V((0, 1, 0)), .046, .002, "dark", bright=())
            if not broken:
                for x in (-.324, -.108, .108, .324):
                    bolt(b, facing((x, y(x, z) - .024, z), (0, -1, 0)), .014, "brass", 5)
        for z in (.34, .62):               # hinges
            b.cyl((.435, -.905, z - .050), (.435, -.905, z + .050), .032, segs=8, mat="brass", bevel=0)
            bar(b, [V((.43, -.925, z)), V((.36, y(.36, z) - .034, z)), V((.24, y(.24, z) - .034, z))], lambda i: V((.1, -1, 0)), .050, .014, "gun", ends=True)
    if not broken:
        with b.bone("grate_door"), b.at(CH):   # latch: a bolt with a ring
            with b.at(facing((-.405, -.895, .47), (-.3, -1, 0))):
                slab(b, T(0, 0, -.01), .10, .085, .030, "brass")
                ring_link(b, T(0, -.045, .028) @ R("X", 8), .115, .090, .011, "gun")
    else:
        with b.bone("spine_upper"), b.at(CH):  # the fire spills out over the lip
            for i in range(9):
                x, k = g.uniform(-.34, .34), g.uniform(.030, .062)
                with b.at(T(x, -.90 - g.uniform(0, .10), .205 + .02 * g.random()) @ R("X", g.uniform(0, 180)) @ R("Z", g.uniform(0, 180))):
                    solid(b, [[V((x_ * k * q, y_ * k * q, z_ * k)) for x_, y_ in ((-1, -.7), (.8, -1), (1, .8), (-.6, 1))] for z_, q in ((-.8, .5), (0, 1), (.8, .45))], "coal" if i % 4 else "dark", caps=(True, True), smooth=10)
            for s in (-1, 1):              # bent ribs in the open hearth
                pts = [V((s * .30, -.70, .22)), V((s * .33, -.80, .42)), V((s * .25, -.84, .58)), V((s * .17, -.86, .68 if s > 0 else .62))]
                pipe(b, pts, [.026, .025, .022, .010], "gun", n=5, mats=["gun", "gun", "heat"], caps=(False, True))
            for a0, z0, a1, z1, k in ((-9, .955, -24, 1.10, 1), (-9, .955, 3, 1.00, 2), (14, .95, 27, 1.06, 3)):     # cracks up into the chest plate
                gouge(b, [C(lerp(a0, a1, t), lerp(z0, z1, t) + .012 * math.sin(t * 11 + k), .036) for t in (0, .25, .5, .75, 1)], C(a0, .97, .2) - C(a0, 1.03, .0), .016, mat="temper")
            q = [V((-.36, -.99, .86)), V((-.38, -1.06, .70)), V((-.35, -1.07, .52)), V((-.37, -1.04, .36))]
            bar(b, q, lambda i: V((-.2, -1, 0)), .060, .010, "harness", ends=True)
            chain(b, [V((.30, -1.02, .84)), V((.31, -1.05, .70)), V((.29, -1.06, .56))], .110, .074, .0135, "gun", fine=4)


# ------------------------------------------------------------------ head
H = body_surf([(z, z, x, f, k, 0, 0, e) for z, x, f, k, e in ((-.05, .232, .290, .245, .035), (.12, .262, .322, .275, .045), (.30, .272, .328, .290, .045), (.44, .262, .305, .282, .035), (.56, .208, .238, .228, .018),
                                                             (.63, .105, .125, .115, 0), (.648, .012, .012, .012, 0))], n=2.3)


def head(b, broken=False):
    """Great helm sunk between the shoulders: one narrow slot, breaths that glow, brass cross bands, one bent spike."""
    with b.bone("neck"), b.at(HD):
        turned(b, [(-.20, .34, .34, .36), (-.06, .30, .33, .31), (.03, .22, .27, .23)], 14, "mail", smooth=70)
    with b.bone("head"), b.at(HD):
        if broken:
            sheet(b, [[H(a, z, -.045) for a in linspace(116, 374, 12)] for z in (-.04, .12, .34, .46, .58)], "dark", (0, 0, .3), walls="", back="dark", t=.008)
        else:
            solid(b, [[H(a, z, -.040) for a in linspace(0, 337.5, 16)] for z in (-.04, .12, .262)], "dark")
            solid(b, [[H(a, z, -.040) for a in linspace(0, 337.5, 16)] for z in (.375, .46, .58)], "dark", caps=(False, True))
            solid(b, [[H(a, z, -.055) for a in linspace(0, 337.5, 16)] for z in (.25, .39)], "rubber")
        keep = (lambda a: a <= 14) if broken else (lambda a: True)
        an = [a for a in linspace(-112, 112, 17) if keep(a)]
        low = [[H(a, lerp(.288 - .022 * (abs(a) / 112) ** 2, -.05 - .030 * max(0, 1 - abs(a) / 40), v), .004) for a in an] for v in (0, .5, 1)]
        if broken:
            low = torn(low, "R", .05, .05, (.5, -1, 0), 2)
        sheet(b, low, "gun", (0, 0, .12), rim=.026, rmat="brass", rsides="TB", walls="TBR", t=.026, lip=.007, smooth=40)
        # back of the helm
        lay(b, H, linspace(108, 252, 9), .345, lambda a: -.05 - .03 * max(0, 1 - abs(a - 180) / 50), .000, 3, "gun", rsides="B", walls="TB", t=.026, rim=.026, lip=.007, smooth=50)
        # skull with a heavy brow over the slot
        full = linspace(-180, 180, 25)
        an = full if not broken else [a for a in full if not 20 < a < 118]
        edge = lambda a: .366 - .020 * (min(abs(a), 112) / 112) ** 2
        if broken:
            for lo, hi, sd in ((-180, 16, 1), (118, 180, 0)):
                cols = [a for a in full if lo <= a <= hi]
                rows = [[H(a, lerp(edge(a), z, k), o) for a in cols] for z, k, o in ((.63, 1, .0), (.58, 1, .0), (.47, 1, .006), (0, 0, .024))]
                rows = torn(rows, "R" if sd else "L", .05, .05, (.8, -.6, .3), 7 + sd)
                sheet(b, rows, "gun", (0, 0, .36), rim=.022, rmat="brass", rsides="B", walls="BLR", t=.028, lip=.006, smooth=40)
        else:
            rows = [[H(a, lerp(edge(a), z, k), o) for a in an] for z, k, o in ((.648, 1, .0), (.60, 1, .0), (.54, 1, .002), (.45, 1, .008), (0, 0, .026))]
            sheet(b, rows, "gun", (0, 0, .36), rim=.022, rmat="brass", rsides="B", walls="B", t=.028, lip=.006, smooth=45)
        # eyes: hot slits on both sides of the nose band
        for s in (-1, 1):
            if broken and s > 0:
                continue
            e = [s * a for a in (9, 20, 32, 45, 57)]
            sheet(b, [[H(a, .334 + .004 * abs(a) / 57, -.030) for a in e], [H(a, .302 - .004 * abs(a) / 57 + .012 * (abs(a) > 50), -.030) for a in e]], "heat", (0, 0, .32), walls="", smooth=60)
            sheet(b, [[H(s * a, z, -.027) for a in (17, 25, 33)] for z in (.326, .311)], "glow_gold", (0, 0, .32), walls="", smooth=60)
        # nose band, over the skull to the neck
        line = [H(0, z, .022) for z in (-.045, .10, .22, .30, .37, .46, .55, .615)] + [V((0, .0, .676))] + [H(180, z, .022) for z in (.615, .54, .44, .32, .18, .02)]
        nr = [V((0, -1, 0))] * 5 + [V((0, -.8, .6)), V((0, -.5, .9)), V((0, -.3, 1)), V((0, 0, 1)), V((0, .3, 1)), V((0, .6, .8)), V((0, .9, .4))] + [V((0, 1, 0))] * 3
        bar(b, line, lambda i: nr[i], .058, .020, "brass")
        for i in (0, 2, 4, 6, 10, 12):
            bolt(b, facing(line[i], nr[i]), .013, "steel", 5)
        # breaths: the fire shows in two groups of slits
        for s in (-1,) if broken else (-1, 1):
            for i in range(5):
                a = s * (17 + 10.5 * i)
                m = on(H, a, .135 + .012 * (i % 2), .006)
                with b.at(m):
                    k = .046 if i < 4 else .032
                    b.add([V((x * .0095, y * k, .002)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], "coal")
                    sheet(b, [[(-.014, k + .01, .001), (-.014, -k - .01, .001)], [(-.0095, k + .006, .009), (-.0095, -k - .006, .009)]], "gun", (.1, 0, -.1), walls="", bright=(0,), smooth=10)
        for s in (-1, 1):                # pivots of the visor
            if broken and s > 0:
                continue
            with b.at(facing(H(s * 90, .33, .016), (s, 0, 0))):
                b.lathe([(.066, -.02), (.066, .022), (.050, .034), (.030, .034), (.022, .050), (0, .054)], segs=10, mats=["gun", "brass", "brass", "dark", "brass"], caps=(False, False), smooth=30)
        bolts(b, H, [(a, .405) for a in (-152, -124, -62, -36, 36, 62, 124, 152) if keep(a) or a > 118], .020, .014, "steel", 5)
        if not broken:                   # brass spike on his left, bent by a blow
            pts = [V((.262, .05, .36)), V((.318, .06, .44)), V((.335, .065, .58)), V((.322, .09, .72)), V((.285, .12, .83))]
            pipe(b, pts, [.030, .036, .027, .016, .003], "brass", n=7, caps=(True, False))
            with b.at(aim(pts[1], pts[2])):
                b.lathe([(.036, -.02), (.050, -.01), (.050, .025), (.036, .035)], segs=8, mat="gun", caps=(False, False))
            pts = [H(lerp(26, 62, t), lerp(.56, .46, t), .012) for t in (0, .33, .66, 1)]
            gouge(b, pts, H(44, .5, .2) - H(44, .5), .011)
        else:                            # inside: dark ribs, a naked lamp eye, fire in the skull
            for a in (34, 62, 90, 112):
                pts = [H(a, z, -.018) for z in (-.02, .14, .30, .46, .57)]
                pipe(b, pts, .013, "gun", n=5, caps=(True, True))
            pipe(b, [H(a, .20, -.022) for a in (16, 48, 80, 114)], .011, "copper", n=5)
            solid(b, [oval(9, z, x, y, cx=.03, cy=-.03) for z, x, y in ((.02, .10, .11), (.12, .185, .21), (.26, .185, .215), (.38, .18, .20), (.48, .10, .11))], "coal", caps=(True, True), smooth=40)
            with b.at(facing(H(36, .32, -.030), H(36, .32, .2) - H(36, .32))):
                b.lathe([(.055, -.05), (.055, .018), (.044, .024), (.036, .010), (0, .018)], segs=9, mats=["brass", "brass", "dark", "glow_gold"], caps=(False, False), smooth=40)
            # cheek plate hangs from its strap
            m = on(H, 52, .0, .175) @ R("Z", 14) @ R("X", -24)
            with b.at(m):
                rows = [[(x, y, .04 * (1 - (x / .12) ** 2)) for x in (-.11, -.04, .04, .11)] for y in (.06, -.06, -.19)]
                sheet(b, torn(rows, "T", .04, .02, (0, 0, 1), 9), "gun", (0, 0, -.3), walls="LRTB", rim=.020, rmat="brass", rsides="B", back="dark", t=.022, smooth=30)
            bar(b, [H(66, .30, .01), H(62, .20, .07), H(56, .08, .16), H(53, -.02, .20)], lambda i: V((.8, -.6, .3)), .045, .010, "harness", ends=True)


# ------------------------------------------------------------------ shoulders
def dome(r, a, e, out=1.0):
    """Point on a shoulder dome. a: 0 outwards, 90 back, -90 front; e: 0 top, 90 rim."""
    a, e = math.radians(a), math.radians(e)
    x = r[0] * math.sin(e) * math.cos(a)
    return V((x if x > 0 else x * .72, r[1] * math.sin(e) * math.sin(a), r[2] * math.cos(e))) * out


def hang(b, r, z0, z1, a, n, mat, flare=1.08, bow=.07, tip=0.0, **k):
    """Hanging lame below a dome."""
    rows = []
    for v in (0, .5, 1):
        rows.append([])
        for i in range(n + 1):
            q = lerp(-a, a, i / n)
            c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
            f = lerp(1, flare, v)
            rows[-1].append((c * r[0] * f, s * r[1] * f, lerp(z0, z1, v) + bow * (abs(q) / 100) ** 2 - tip * v * max(0, 1 - abs(q) / 50)))
    k = {**dict(rim=.032, rmat="brass", rsides="B", walls="BLR", t=.030, lip=.008, smooth=50), **k}
    sheet(b, rows, mat, (0, 0, (z0 + z1) / 2), **k)
    return lambda q, v: facing(V((math.cos(math.radians(q)) * r[0] * lerp(1, flare, v), math.sin(math.radians(q)) * r[1] * lerp(1, flare, v), lerp(z0, z1, v) + bow * (abs(q) / 100) ** 2)),
                               (math.cos(math.radians(q)), math.sin(math.radians(q)), .1))


RL, RR = (.53, .50, .33), (.50, .49, .30)


def sleeve(b, s):
    """Mail from the socket in the chest to the upper arm."""
    m = CH if s == "L" else MIRROR @ CH
    p = [CH @ V((.86, .02, .90)), SW, UA @ V((0, 0, -.18)), UA @ V((0, 0, -.36))]
    pc = pipe(b, p, [.30, .29, .255, .225], "mail", n=14, smooth=70)
    a, d = p[0], p[3] - p[0]

    def w(x):
        t = min(1, max(0, (x - a).dot(d) / d.length_squared))
        return {"spine_upper": max(0, 1 - 2.4 * t), f"shoulder.{s}": max(0, 1 - abs(2.4 * t - 1)), f"upper_arm.{s}": min(1, max(0, 2.4 * t - 1))}
    weigh(b, pc, w)


def anvil(b, broken=False):
    """Left shoulder: a smith's anvil bolted on a pauldron, its face polished and dented by his own hammer."""
    g = rng("anvil", 3)
    with b.bone("shoulder.L"), b.at(PJ):
        full = linspace(-180, 180, 19)
        if not broken:
            rows = [[dome(RL, a, e) for a in full] for e in (18, 40, 60, 78)]
            sheet(b, rows, "gun", (0, 0, 0), rim=.036, rmat="brass", rsides="B", walls="B", t=.034, lip=.010, smooth=50)
        else:                              # the front quarter is torn off
            cols = [a for a in full if not -100 < a < -20]
            for part in ([a for a in cols if a >= -20], [a for a in cols if a <= -100]):
                rows = [[dome(RL, a, e) for a in part] for e in (18, 40, 60, 78)]
                sheet(b, torn(rows, "L" if part[0] >= -20 else "R", .07, .07, (.2, -1, .3), 11 + len(part)), "gun", (0, 0, 0), rim=.034, rmat="brass", rsides="B", walls="BLR", back="dark", t=.034, lip=.010, smooth=40)
        sheet(b, [[dome(RL, a, e, .93) for a in (linspace(-16, 256, 9) if broken else linspace(-180, 180, 11))] for e in (20, 50, 84)], "dark", (0, 0, 0), walls="", t=0)
        for a in (-66, -33, 0, 33, 66, 110, 150, -110, -150):
            if broken and -105 < a < -20:
                continue
            p = dome(RL, a, 69)
            bolt(b, facing(p, V((p.x, p.y, p.z * 1.6))), .026)
        m = hang(b, (RL[0] * .97, RL[1] * .97), .04, -.15, 112, 14, "dark", rmat=None)
        for a in (-80, -48, -16, 16, 48, 80):
            bolt(b, m(a, .52), .021, "steel")
        if not broken:
            m = hang(b, (RL[0] * .96, RL[1] * .95), -.10, -.31, 104, 13, "gun", tip=.05)
            for a in (-74, -44, -15, 15, 44, 74):
                bolt(b, m(a, .55), .021)
        else:                              # lower lame hangs by one strap
            with b.at(T(.05, .05, -.05) @ R("X", 24) @ R("Y", 8)):
                hang(b, (RL[0] * .98, RL[1] * .95), -.12, -.33, 78, 10, "gun", tip=.05, back="dark", walls="BLRT")
            bar(b, [V((.50, -.10, .02)), V((.57, -.16, -.10)), V((.57, -.20, -.24))], lambda i: V((1, -.2, 0)), .06, .012, "harness", ends=True)
            sheet(b, [[dome((.45, .42, .27), a, e) * k for a in linspace(-106, -14, 7)] for e, k in ((20, 1), (45, .97), (66, 1), (86, .95))], "coal", (0, 0, 0), walls="", t=0, smooth=40)
            for a in (-88, -66, -44):      # bent ribs over the fire
                pts = [dome(RL, a + 6 * k, e, o) for k, (e, o) in enumerate(((30, .97), (52, .99), (74, 1.02 + (.14 if a == -66 else .0))))]
                pipe(b, pts, [.026, .024, .018], "gun", n=5, caps=(True, True))
        # body of the anvil: feet, waist, block
        rows = [(.085, -.37, .48, .375), (.235, -.36, .47, .345), (.300, -.36, .47, .340), (.325, -.32, .43, .300), (.375, -.22, .31, .205), (.440, -.19, .27, .172), (.505, -.23, .32, .182), (.555, -.36, .46, .212), (.600, -.40, .47, .220),
                (.725, -.41, .47, .222), (.742, -.395, .455, .208)]
        rings = []
        if broken:                         # the skirt is ripped off, the feet are bare
            rows[0] = (.215, -.36, .47, .345)
        for j, (z, x0, x1, w) in enumerate(rows):
            c = .035 if j > 2 else (.17, .09, .06)[j]
            ring = [V((x0 + c, -w, z)), V(((x0 + x1) / 2 - .12, -w, z)), V(((x0 + x1) / 2 + .12, -w, z)), V((x1 - c, -w, z)), V((x1, -w + c, z)), V((x1, w - c, z)), V((x1 - c, w, z)), V(((x0 + x1) / 2 + .12, w, z)),
                    V(((x0 + x1) / 2 - .12, w, z)), V((x0 + c, w, z)), V((x0, w - c, z)), V((x0, -w + c, z))]
            if j >= 8:                     # knocked edges
                ring = [p + V((g.uniform(-.010, .010), g.uniform(-.014, .014), g.uniform(-.014, .004))) for p in ring]
            if j == 8:
                ring[2] += V((.02, .035, .02))
                ring[1] += V((0, .008, 0))
            rings.append(ring)
        solid(b, rings, "gun", mats=["gun", "gun", "gun", "gun", "gun", "gun", "gun", "gun", "steel", "steel"], bright=(2, 7, 9), caps=(False, False), smooth=28)
        scorch(b.pieces[-1], "anvil", .35, .80)
        face(b, rings[-1], g)
        horn(b, broken)
        # holes of the anvil, hardy and pritchel, and the scars on its face
        for x, y, k in ((-.30, .06, .028), (-.22, -.07, .016)):
            with b.at(T(x, y, .7435)):
                b.add([V((a * k, c * k, .0015)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], "rubber")
        for p, q in (((-.08, -.21), (.10, -.02)), ((.16, -.20), (.24, .06)), ((.30, -.12), (.40, .14))):
            gouge(b, [V((lerp(p[0], q[0], t), lerp(p[1], q[1], t), .742 - .010 * math.sin(math.pi * t))) for t in (0, .35, .7, 1)], (0, 0, 1), .014)
        for (x0, z0), (x1, z1) in (((-.28, .70), (-.16, .60)), ((.10, .715), (.24, .61))):
            gouge(b, [V((lerp(x0, x1, t), -.2225, lerp(z0, z1, t))) for t in (0, .5, 1)], (0, -1, 0), .014)
        # feet held by two strap irons with big bolts
        for x in (-.27, .36):
            for s in (-1, 1):
                bolt(b, facing((x, s * .300, .318), (0, s * .25, 1)), .036, "brass", 8)
        for s in (-1, 1):
            pts = [V((.06, s * .215, .375)), V((.06, s * .335, .325)), V((.06, s * .385, .235)), V((.06, s * .455, .150)), V((.06, s * .500, .060))]
            bar(b, pts, lambda i: V((0, s, .6)), .11, .020, "gun", bright=(0, 1, 2), ends=True)
            bolt(b, facing((.06, s * .470, .128), (0, s, .55)), .024)
        # chain that once held the work piece, around the waist of the anvil
        chain(b, [V((-.20, -.19, .47)), V((-.05, -.235, .42)), V((.14, -.235, .41)), V((.30, -.20, .46))], .105, .072, .0130, "brass", n=6)
        soot(b, (.0, -.25, .36), .20, .5)
        soot(b, (.0, .25, .36), .20, .5)


def face(b, rim, g):
    """Polished top of the anvil: a net of shallow dents, a cutting step before the horn."""
    nx, ny = 9, 4
    x0, x1 = -.395, .455
    def P(i, j):
        if i in (0, nx) or j in (0, ny):        # stay on the chipped rim
            p = V((lerp(x0, x1, i / nx), lerp(-.208, .208, j / ny), .742))
            best = min(((p - a.lerp(c, t)).length, k, t) for k, (a, c) in enumerate(zip(rim, rim[1:] + rim[:1])) for t in (0, .25, .5, .75, 1))
            return rim[best[1]].lerp(rim[(best[1] + 1) % len(rim)], best[2])
        return V((lerp(x0, x1, i / nx), lerp(-.208, .208, j / ny), .742 - g.uniform(0, .013) - .010 * math.sin(math.pi * j / ny) * math.sin(math.pi * i / nx)))
    vs = [P(i, j) for j in range(ny + 1) for i in range(nx + 1)]
    fs = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs += [[a, a + 1, a + nx + 2], [a, a + nx + 2, a + nx + 1]]
    put(b, vs, fs, "steel", smooth=50)


def horn(b, broken):
    """Cutting table and round horn, pointing outwards."""
    n = 12
    L = [(.455, .190, .135), (.520, .190, .130), (.525, .185, .125), (.62, .170, .112), (.74, .138, .088), (.87, .088, .058), (.97, .040, .028), (1.01, .008, .006)]
    if broken:
        L = L[:4]
    rings = []
    for j, (x, w, h) in enumerate(L):
        zt = .742 - (.030 if j < 3 else .034 - .010 * j + .004 * j)
        zt = (.712, .712, .700, .702, .706, .712, .716, .716)[j]
        sq = (5, 5, 3, 2.4, 2.2, 2, 2, 2)[j]
        rings.append([V((x, yy, zt - h + zz)) for yy, zz in (superellipse(360 / n * i, w, h, h, sq) for i in range(n))])
    if broken:
        r = rng("stump")
        rings[-1] = [p + V((r.uniform(-.06, .07), 0, 0)) for p in rings[-1]]
    pc = solid(b, rings, "gun", mats=["gun", "steel"] + ["steel"] * (len(L) - 3), bright=(1, 3, 4, 5) if not broken else (1,), caps=(False, True), smooth=45)
    scorch(pc, "horn", .35, .80)
    if broken:
        solid(b, [[p.lerp(V((.60, 0, .59)), k) + V((d, 0, 0)) for p in rings[-1]] for k, d in ((.02, .003), (.45, -.02), (.85, -.01))], "heat", mats=["steel", "coal"], caps=(False, True), smooth=15)
        for x0, z0, x1, z1 in ((.46, .70, .18, .54), (.30, .61, .22, .40)):         # cracks that run into the block
            gouge(b, [V((lerp(x0, x1, t), -.2245 + (.02 if z1 < .5 and t > .6 else 0), lerp(z0, z1, t) + .018 * math.sin(t * 9))) for t in (0, .25, .5, .75, 1)], (0, -1, 0), .018, mat="temper")


def fur_pad(b):
    """Right shoulder: low plate with a leather saddle for the shaft, a fringe of wolf fur, chain edge and a trophy plate."""
    with b.bone("shoulder.R"), b.at(PJ):
        full = linspace(-180, 180, 19)
        sheet(b, [[dome(RR, a, e) for a in full] for e in (1, 28, 52, 74)], "gun", (0, 0, 0), rim=.034, rsides="B", walls="B", t=.032, lip=.010, smooth=50)
        sheet(b, [[dome(RR, a, e, .93) for a in linspace(-180, 180, 9)] for e in (4, 40, 82)], "dark", (0, 0, 0), walls="", t=0)
        m = hang(b, (RR[0] * .97, RR[1] * .97), -.03, -.20, 108, 14, "gun")
        for a in (-80, -48, -16, 16, 48, 80):
            bolt(b, m(a, .55), .021)
        hang(b, (RR[0] * .93, RR[1] * .92), -.16, -.35, 98, 12, "dark", tip=.03, rmat=None)
        # saddle: two layers of thick hide, studded
        sad = linspace(-180, 180, 17)
        sheet(b, [[dome(RR, a, e, 1.0) * (1 + .09 * (e < 45)) for a in sad] for e in (1, 22, 38, 47)], "leather", (0, 0, 0), walls="B", t=.03, smooth=60, bright=(2,))
        for a in range(-165, 180, 30):
            p = dome(RR, a, 40, 1.085)
            bolt(b, facing(p, p), .018, "brass", 5)
        # fur: three uneven rows over the lower edge of the saddle
        g = rng("fur")
        an = linspace(-180, 180, 17)       # undercoat, then three rows of locks that fall in clumps
        sheet(b, [[dome(RR, a, e + (g.uniform(-5, 5) if e > 60 else 0), 1.03) for a in an] for e in (44, 58, 72)], "fur", (0, 0, 0), walls="", t=0, smooth=80)
        scorch(b.pieces[-1], "undercoat", .05, .40)
        for row, (e, L, n) in enumerate(((70, .24, 50), (59, .27, 60), (47, .28, 58))):
            for i in range(n):
                a = -180 + 360 * (i + g.uniform(-.3, .3) + .5 * (row % 2)) / n
                front = -124 < a < 0           # here the trophy plate lies over the lower rows
                if (abs(a) > 150 and row == 0) or (front and row < 2):
                    continue
                p = dome(RR, a, e + g.uniform(-3, 3), 1.03)
                o = V((p.x, p.y, 0)).normalized()
                clump = .45 * math.sin(a * .105 + row * 2.1)
                d = o * ((1.0 if front else .58) + g.uniform(-.06, .10)) + V((0, 0, -.52 if front else -.62)) + V((-o.y, o.x, 0)) * (clump + g.uniform(-.10, .10))
                lock(b, p, d, L * (.82 if front else 1) * (1.12 + .25 * math.cos(a * .21 + row)) * g.uniform(.72, 1.22), .020 * g.uniform(.7, 1.3), "fur" if g.random() < .6 else "bristle", .22)
        # chain edge in three sags below the fur
        pins = [-2, 54, 108, 158]
        for a0, a1 in zip(pins, pins[1:]):
            q = [dome((RR[0] * 1.10, RR[1] * 1.10, RR[2]), lerp(a0, a1, t), 82) + V((0, 0, -.115 * math.sin(math.pi * t) - .02)) for t in (0, .25, .5, .75, 1)]
            chain(b, q, .125, .082, .0145, "brass", fine=4)
        for a in pins:
            p = dome((RR[0] * 1.07, RR[1] * 1.07, RR[2]), a, 82) + V((0, 0, -.02))
            bolt(b, facing(p, V((p.x, p.y, 0))), .034, "brass", 8)


def trophy(b):
    """Torn shoulder plate of a fallen player mech, ivory and gold, bolted on the front of the fur pad."""
    with b.bone("shoulder.R"), b.at(PJ):
        def P(a, z, o=0.0):
            f = 1.10 + .16 * max(0, .06 - z) + o
            return V((math.cos(math.radians(a)) * RR[0] * f, math.sin(math.radians(a)) * RR[1] * f, z))
        an = linspace(-112, -14, 9)
        low = lambda a: -.40 - .10 * math.sin(math.radians((a + 112) * 1.5)) + .16 * max(0, (a + 50) / 36)
        rows = [[P(a, lerp(.10 - .03 * (a + 112) / 98, low(a), v), .012 * math.sin(a * .07)) for a in an] for v in linspace(0, 1, 5)]
        rows = torn(rows, "B", .050, .035, (.3, -1, 0), 21)
        rows = torn(rows, "R", .045, .030, (1, 0, 0), 22)
        pc = sheet(b, rows, "ivory2", (0, 0, -.1), rim=.032, rmat="gold", rsides="TL", walls="LRTB", back="dark", t=.026, lip=.009, smooth=45)
        g = rng("trophy")
        pc["dirt"] = [g.uniform(.42, .88) * (1 - .5 * max(0, -.25 - (b.matrix.inverted() @ V(v)).z) / .25) for v in pc["v"]]
        for a, z in ((-98, -.02), (-36, -.03), (-94, -.33), (-44, -.24)):
            bolt(b, facing(P(a, z, .008), P(a, z, .2) - P(a, z)), .034, "gun", 7)
        for k in range(3):
            q = [P(a_, lerp(-.07, -.19, t) - .095 * k, .009 + .012 * math.sin(a_ * .07)) for t in linspace(0, 1, 6) for a_ in (lerp(-82, -66, t) + 5 * k,)]
            gouge(b, q, q[2] - V((0, 0, q[2].z)), .013)
        soot(b, P(-70, -.46, .01), .24, .8)
        soot(b, P(-20, -.10, .01), .15, .7)


# ------------------------------------------------------------------ arms
def arm(b, s):
    with b.bone(f"shoulder.{s}"):
        sleeve(b, s)
    with b.bone(f"upper_arm.{s}"), b.at(UA):
        b.cyl((0, 0, -.20), (0, 0, -UL + .06), .165, .150, segs=12, mat="dark", bevel=0)
        U = body_surf([(z, z, x, y, y) for z, x, y in ((-.62, .215, .215), (-.44, .262, .262), (-.22, .290, .290))], n=2.2)
        lay(b, U, linspace(-28, 196, 12), lambda a: -.22, lambda a: -.50 - .05 * max(0, 1 - abs(a - 84) / 60), 0, 3, "gun", rmat=None, rsides="B", walls="BLR", smooth=55)
        strap(b, 14, -.415, .070, .272 if s == "L" else .268, mat="harness")
        for a in (20, 62, 104, 146):
            bolt(b, on(U, a, -.475 - .03 * max(0, 1 - abs(a - 84) / 60), .004), .019, "steel", 5)
    with b.bone(f"forearm.{s}"):
        bellows(b, UA @ V((0, 0, -UL + .13)), EL + V((0, .01, 0)), FA @ V((0, 0, -.11)), .170, .185, 12, 3, (f"upper_arm.{s}", f"forearm.{s}"), mat="harness", deep=.014)
    with b.bone(f"forearm.{s}"), b.at(FA):
        F = body_surf([(z, z, x, f, k) for z, x, f, k in ((-FL + .005, .205, .205, .205), (-FL + .10, .215, .225, .225), (-.34, .255, .270, .275), (-.14, .290, .295, .310), (-.02, .262, .260, .300))], n=2.5)
        ring = lambda z, o=0.0: [F(a, z, o) for a in linspace(0, 337.5, 16)]
        # bracer closed all round, flared cuff, brass rings
        solid(b, [ring(-FL + .005, -.03), ring(-FL + .002, .045), ring(-FL + .030, .052), ring(-FL + .055, .045), ring(-FL + .070, .004), ring(-.44, .0), ring(-.30, .0), ring(-.15, .0), ring(-.055, .004), ring(-.035, .022), ring(-.010, .016), ring(-.005, -.06)],
              "gun", mats=["dark", "brass", "brass", "gun", "gun", "gun", "gun", "gun", "brass", "brass", "dark"], bright=(1, 9), caps=(True, True), smooth=40)
        # elbow cop with a blunt point
        an = linspace(112, 248, 7)
        rows = [[F(a, z + dz * max(0, 1 - abs(a - 180) / 50), o + e * max(0, 1 - abs(a - 180) / 45)) for a in an] for z, dz, o, e in ((.10, .07, .0, .02), (.0, .0, .055, .09), (-.16, -.06, .030, .02))]
        sheet(b, rows, "gun", (0, 0, -.05), rim=.030, rsides="TB", walls="TBLR", t=.028, smooth=35)
        if s == "L":                       # fist arm: thick blow plate, scarred
            an = linspace(28, 152, 9)
            lay(b, F, an, lambda a: -.055 + .03 * math.cos(math.radians(a - 90)), lambda a: -.50 - .03 * math.cos(math.radians(a - 90)), lambda a, v: .035 + .018 * math.cos(math.radians(a - 90) * 1.4), 4, "dark", rmat=None, rsides="LRTB", smooth=45)
            bolts(b, F, [(a, z) for a in (38, 90, 142) for z in (-.11, -.45)], .050, .024)
            for k in range(3):
                gouge(b, [F(lerp(56, 112, t) - 6 * k, lerp(-.17, -.30, t) - .055 * k, .052) for t in (0, .33, .66, 1)], F(85, -.3, .1) - F(85, -.3), .015)
            strap(b, 16, -.245, .060, .292, .300, .315, mat="harness", sup=2.5)
        else:                              # hammer arm: leather wrap with buckled straps, steel splints, pressure hose
            solid(b, [ring(-.50, .003), ring(-.495, .020), ring(-.13, .020), ring(-.125, .003)], "leather", bright=(0, 2), smooth=40)
            for a in (40, 75, 110, 145):
                bar(b, [F(a, z, .030) for z in (-.48, -.31, -.145)], lambda i, a=a: V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)), .042, .014, "gun", ends=True)
            for z, w in ((-.42, 0), (-.215, 1)):
                solid(b, [ring(z - .030, .030), ring(z - .026, .041), ring(z + .026, .041), ring(z + .030, .030)], "harness", bright=(0, 2), smooth=40)
                slab(b, on(F, 58, z, .041), .080, .075, .012, "brass")
            pipe(b, bezier([F(206, -.02, .05), F(212, -.16, .075), F(206, -.36, .06), F(200, -.50, .06), F(190, -FL + .02, .085)], 3), .024, "copper", n=6)
    with b.bone(f"hand.{s}"), b.at(HF):
        fist(b, s)


def fist(b, s):
    """Closed left gauntlet around a shaft along Y, origin at the wrist, back of the hand towards +X."""
    g, q = GRIP.z, .066
    turned(b, [(-.11, .125, .140), (-.06, .165, .172), (-.02, .160, .168), (.02, .190, .192), (.06, .180, .182)], 12, "harness", smooth=30)
    solid(b, [[V((x * w + cx, y * d, z)) for x, y in ((-.6, -1), (.6, -1), (1, -.55), (1, .55), (.6, 1), (-.6, 1), (-1, .55), (-1, -.55))] for z, w, d, cx in ((-.290, .050, .158, .058), (-.19, .070, .165, .040), (-.07, .085, .145, .012))], "dark", caps=(True, True), smooth=25)
    # back of the hand: two plates, knuckle bar with studs
    ys = (-.172, -.100, 0, .100, .172)
    dx = lambda y: .030 * (1 - (y / .172) ** 2)
    sheet(b, [[(x + dx(y), y * k, z) for y in ys] for x, z, k in ((.108, -.050, .80), (.128, -.125, .94), (.138, -.205, 1.0))], "gun", (-.1, 0, -.15), rim=.022, rmat="brass", rsides="B", walls="BLRT", t=.026, lip=.006, smooth=35)
    sheet(b, [[(x + dx(y), y, z) for y in ys] for x, z in ((.126, -.190), (.146, -.265), (.140, -.325))], "gun", (-.1, 0, -.26), walls="BLRT", bright=(1,), t=.030, smooth=25)
    for i in range(4):
        y, w, f = -.1275 + i * .085, .0385, (1.0, 1.05, 1.03, .95)[i]
        out = [(.150, g + .080), (.160, g - .030), (.095, g - .142), (-.045, g - .142), (-.122, g - .052), (-.110, g + .030)]
        inn = [(.070, g + .075), (q + .004, g - .010), (.038, g - .062), (-.032, g - .062), (-.068, g - .020), (-.070, g + .025)]
        out = [(x * f, g + (z - g) * f) for x, z in out]
        rings = [[V((ox, y - w * .55, oz)), V((ox, y + w * .55, oz)), V((lerp(ox, ix, .35), y + w, lerp(oz, iz, .35))), V((ix, y + w * .9, iz)), V((ix, y - w * .9, iz)), V((lerp(ox, ix, .35), y - w, lerp(oz, iz, .35)))] for (ox, oz), (ix, iz) in zip(out, inn)]
        solid(b, rings, "dark", caps=(False, True), smooth=35)
        for (x0, z0), (x1, z1), e in ((out[0], out[1], .020), (out[1], out[2], .020), (out[2], out[3], .015)):      # plates on the links
            a_, c_ = V((x0, 0, z0)), V((x1, 0, z1))
            d = c_ - a_
            n = V((-d.z, 0, d.x)).normalized()
            n = n if n.dot(a_ - V((0, 0, g))) > 0 else -n
            p0, p1 = a_ + d * .07 - n * .004, a_ + d * .93 - n * .004
            lo = [p0 + V((0, y - w, 0)), p0 + V((0, y + w, 0)), p1 + V((0, y + w, 0)), p1 + V((0, y - w, 0))]
            m = (p0 + p1) / 2 + V((0, y, 0))
            solid(b, [lo, [m + (v - m) * .72 + n * e for v in lo]], "gun", bright=(0,), caps=(False, True), smooth=12)
        if s == "L":                       # blunt studs: this hand hits, too
            m = facing((out[1][0] + .004, y, out[1][1] - .02), (1, 0, -.55))
            with b.at(m):
                b.lathe([(.030, 0), (.022, .028), (.004, .050)], segs=6, mat="steel", caps=(False, False), smooth=20)
    if s == "L":                           # knuckle iron in the empty fist (inside the shaft when he grips with both hands)
        stick(b, (.004, -.205, g - .006), (.004, .205, g - .006), .070, "gun", n=8, caps=(True, True))
        for y in (-.198, .198):
            bolt(b, facing((.004, y, g - .006), (0, y, 0)), .050, "steel", 7)
    th = [(.025, -.150, -.120), (-.055, -.195, -.205), (-.122, -.178, -.300), (-.128, -.118, -.385)]
    pipe(b, [V(p) for p in th], [.052, .056, .050, .032], "dark", n=7, caps=(False, True), smooth=35)
    for (p, r_), (q_, r2) in (((th[1], .060), (th[2], .052)),):
        m = aim(V(p), V(q_), up=(-1, -.6, 0))
        with b.at(m):
            sheet(b, [[(x, .046 + .016 * (1 - (x / .05) ** 2), z) for x in (-.052, 0, .052)] for z in (.0, .10)], "gun", (0, 0, .05), walls="BLRT", t=.018, bright=(0,), smooth=30)


# ------------------------------------------------------------------ legs
def leg(b, s):
    with b.bone(f"thigh.{s}"), b.at(TH):
        Q = body_surf([(z, z, x, f, k) for z, x, f, k in ((-.60, .215, .225, .205), (-.40, .262, .285, .262), (-.16, .288, .305, .292), (.04, .240, .250, .250))], n=2.5)
        solid(b, [[Q(a, z, -.018) for a in linspace(0, 330, 12)] for z in (-.56, -.38, -.15, .05)], "mail", caps=(True, True), smooth=60)
        lay(b, Q, linspace(-92, 92, 11), lambda a: -.06, lambda a: -.46 - .04 * max(0, 1 - abs(a) / 50), lambda a, v: .016 + .016 * max(0, 1 - abs(a) / 34), 4, "gun", rmat=None, rsides="BLR", smooth=45)
        bolts(b, Q, [(a, -.415) for a in (-68, -38, 38, 68)], .018, .021, "steel")
        strap(b, 14, -.285, .062, .300, .318, .292, mat="harness", sup=2.5)
        # hip plates: two lames over the outer side
        G = body_surf([(z, z, x, f, k) for z, x, f, k in ((-.40, .420, .430, .420), (-.16, .392, .402, .392), (.10, .320, .330, .330))], n=2.5)
        for z1, z0, o, m, rm in ((-.05, -.37, .0, "gun", None), (.10, -.14, .034, "gun", "brass")):
            low = lambda a, z0=z0: z0 - .045 * max(0, 1 - abs(a - 82) / 62)
            lay(b, G, linspace(24, 140, 9), z1, low, o, 2 if rm else 3, m, rmat=rm, rsides="BLR", back=None if rm else "dark", smooth=50)
            if not rm:
                scorch(b.pieces[-1], "hip")
            bolts(b, G, [(a, low(a) + .060) for a in (36, 66, 98, 128)], o + .004, .022)
    with b.bone(f"shin.{s}"):
        bellows(b, TH @ V((0, 0, -TL + .13)), KNEE + V((0, .01, 0)), SHN @ V((0, 0, -.13)), .190, .190, 12, 3, (f"thigh.{s}", f"shin.{s}"), mat="harness", deep=.014)
    with b.bone(f"shin.{s}"), b.at(SHN):
        N = body_surf([(z, z, x, f, k) for z, x, f, k in ((-SL - .02, .318, .335, .330), (-.52, .298, .312, .312), (-.32, .262, .276, .300), (-.14, .250, .262, .292), (-.02, .225, .235, .250))], n=2.5)
        ring = lambda z, o=0.0: [N(a, z, o) for a in linspace(0, 340, 18)]
        # greave, bell shaped, closed; leather below the knee
        solid(b, [ring(-SL + .02, -.06), ring(-SL + .018, .010), ring(-SL + .050, .024), ring(-SL + .085, .012), ring(-SL + .090, .0), ring(-.44, .0), ring(-.28, .0), ring(-.13, .0), ring(-.06, -.02)], "gun",
              mats=["dark", "brass", "brass", "brass", "gun", "gun", "gun", "harness"], bright=(1, 2), smooth=40)
        # front plate with a keel
        lay(b, N, linspace(-58, 58, 9), lambda a: -.20 - .03 * max(0, 1 - abs(a) / 30), lambda a: -SL + .115, lambda a, v: .020 + .034 * max(0, 1 - abs(a) / 36), 4, "gun", rmat=None, rsides="LRTB", smooth=40)
        scorch(b.pieces[-1], "greave")
        bolts(b, N, [(a, z) for a in (-46, 46) for z in (-.27, -.44)], .026, .020)
        strap(b, 16, -.365, .055, .280, .300, .315, mat="harness", sup=2.5)
        slab(b, on(N, 74, -.365, .016), .080, .070, .012, "brass")
        # knee: great domed cop with a boss
        an = linspace(-90, 90, 9)
        K = body_surf([(z, z, x, f, x) for z, x, f in ((-.22, .225, .290), (0, .262, .350), (.22, .225, .285))], n=2.3)
        lay(b, K, an, lambda a: .17 + .07 * max(0, 1 - abs(a) / 55), lambda a: -.17 - .07 * max(0, 1 - abs(a) / 55), lambda a, v: .03 * math.sin(math.pi * v) * max(0, 1 - abs(a) / 90), (0, .28, .5, .72, 1), "gun", rsides="TB", walls="TBLR", smooth=50)
        with b.at(facing(K(0, .005, .026), (0, -1, .05))):
            b.lathe([(.108, -.03), (.108, .012), (.090, .026), (.070, .026), (.060, .012), (.030, .030), (0, .034)], segs=14, mats=["gun", "brass", "brass", "dark", "gun", "gun"], caps=(False, False), smooth=35)
        for x in (-1, 1):
            with b.at(T(x * .245, 0, 0) @ R("Y", 90 * x)):
                b.lathe([(.115, -.06), (.115, .035), (.095, .055), (.060, .055), (.050, .035), (.0, .045)], segs=12, mats=["gun", "brass", "brass", "dark", "dark"], caps=(False, False), smooth=30)
    with b.at(FT):
        boot(b, s)


def boot(b, s):
    """Broad iron foot with overlapping lames, heel cup, hinged toe cap and cleats; dark with mud at the sole."""
    zb = .060

    def arch(y, w, h, o=0.0, n=10, sup=2.7):
        pts = []
        for i in range(n + 1):
            a = math.pi * i / n
            c, q = math.cos(a), math.sin(a)
            k = (abs(c) ** sup + abs(q) ** sup) ** (-1 / sup)
            pts.append(V((-(w + o) * c * k, y, zb - .01 + (h - zb + o) * q * k)))
        return pts

    def lame(y0, y1, w0, w1, h0, h1, o, mat="gun", tip=.03):
        rows = [arch(lerp(y0, y1, v), lerp(w0, w1, v), lerp(h0, h1, v), o) for v in (0, 1)]
        for i, p in enumerate(rows[1]):
            p.y -= tip * math.sin(math.pi * i / 10)
        sheet(b, rows, mat, (0, (y0 + y1) / 2, .1), rim=.030, rsides="B", walls="B", t=.028, lip=.007, smooth=45)
    with b.bone(f"foot.{s}"):
        o = [(-.19, .33), (.19, .33), (.285, .20), (.300, HINGE), (-.300, HINGE), (-.285, .20)]
        b.prism(o, .062, mat="rubber", bevel=0)
        solid(b, [arch(y, w, h)[::1] for y, w, h in ((.28, .18, .30), (.06, .262, .45), (-.10, .272, .40), (HINGE + .02, .270, .24))], "dark", caps=(True, True), smooth=40)
        b.cyl((-.25, 0, ANK.z + .02), (.25, 0, ANK.z + .02), .13, segs=12, mat="gun", bevel=0)
        lame(-.02, -.16, .276, .288, .435, .385, .022)
        lame(-.13, -.26, .282, .292, .385, .315, .012)
        lame(-.235, HINGE + .01, .288, .294, .315, .250, .002)
        # heel cup
        an = linspace(96, 264, 9)
        B = body_surf([(z, z, x, x, y) for z, x, y in ((.05, .292, .385), (.22, .285, .375), (.40, .262, .330))], n=2.5)
        lay(b, B, an, lambda a: .31 + .08 * max(0, 1 - abs(a - 180) / 60), .058, 0, 3, "gun", rmat=None, rsides="TLR", walls="TBLR", smooth=45)
        bolts(b, B, [(a, .135) for a in (112, 146, 180, 214, 248)], .002, .021, "steel")
        for x in (-.19, .19):
            for y in (.16, -.20):
                with b.at(T(x, y, 0)):
                    solid(b, [[V((i * .05 * k, j * .06 * k, z)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, k in ((-.0, .8), (.03, 1))], "gun", caps=(True, False))
    with b.bone(f"toe.{s}"):
        o = [(-.300, HINGE), (.300, HINGE), (.292, HINGE - .12), (.20, TOE + .03), (.08, TOE), (-.08, TOE), (-.20, TOE + .03), (-.292, HINGE - .12)]
        b.prism(o, .062, mat="rubber", bevel=0)
        rings = [arch(y, w, h, k) for y, w, h, k in ((HINGE + .03, .280, .225, 0), (HINGE - .03, .296, .252, .012), (HINGE - .075, .292, .238, .012), (HINGE - .08, .286, .225, 0), (HINGE - .17, .262, .185, 0), (HINGE - .26, .205, .135, 0), (TOE - .012, .105, .088, 0))]
        solid(b, rings, "gun", mats=["gun", "brass", "brass", "gun", "gun", "gun"], bright=(1, 5), caps=(True, True), smooth=45)
        for i in (-1, 0, 1):
            bolt(b, facing((i * .15, HINGE - .13, .205 - .018 * abs(i)), (i * .3, -.45, 1)), .021, "steel")
    soot(b, (0, -.50, .02), .30, .55)
    soot(b, (.22, .0, .02), .28, .55)
    soot(b, (-.22, .0, .02), .28, .55)
    soot(b, (0, .32, .02), .28, .55)


def half(fn, s):
    def build(b):
        if s == "R":
            with b.mirrored():
                fn(b, "R")
        else:
            fn(b, "L")
    return build


def arm_right(b):
    with b.mirrored():
        arm(b, "R")
        fur_pad(b)
        trophy(b)


PARTS = {"torso": torso, "head_part": head, "anvil": anvil, "grate": grate, "arm_l": half(arm, "L"), "arm_r": arm_right, "leg_l": half(leg, "L"), "leg_r": half(leg, "R"),
         "anvil_broken": lambda b: anvil(b, True), "grate_broken": lambda b: grate(b, True), "head_broken": lambda b: head(b, True)}


# ------------------------------------------------------------------ hammer
ZH, HS = 2.46, 1.22                             # middle of the hammer head above the grip, size of the head
HEAD = T(0, 0, ZH) @ S(HS) @ T(0, 0, -2.60)


def hammer(b):
    """Steam hammer: riveted cylinder with a ram, beak behind, scarred ash shaft in iron straps and hide."""
    n = 10
    solid(b, [oval(n, z, r, r) for z, r in ((-.72, .052), (-.60, .054), (.45, .056), (.95, .055), (1.45, .057), (2.20, .060))], "wood", smooth=60)
    for z0, z1, k in ((-.58, .46, 10), (.92, 1.42, 5)):         # hide wound around both grips
        rings = []
        for i in range(k * 2 + 1):
            z = lerp(z0, z1, i / (k * 2))
            rings.append([p + V((0, 0, .020 * math.cos(math.tau * j / n))) for j, p in enumerate(oval(n, z, *(2 * (.0690 if i % 2 else .0615,))))])
        solid(b, rings, "leather", smooth=25)
    for z0, z1, r, m in ((-.755, -.655, .078, "brass"), (.47, .53, .076, "gun"), (.84, .90, .074, "brass"), (1.44, 1.50, .076, "gun")):
        solid(b, [oval(n, z, q, q) for z, q in ((z0, r * .78), (z0 + .012, r), (z1 - .012, r), (z1, r * .78))], m, bright=(0, 2), smooth=35)
    solid(b, [oval(n, z, r, r) for z, r in ((-.93, .03), (-.905, .066), (-.86, .092), (-.81, .092), (-.77, .060), (-.74, .060))], "brass", mats=["steel", "gun", "gun", "gun", "brass"], bright=(1,), caps=(True, False), smooth=40)
    # bare wood between the grips, hacked by blades
    for z, a in ((.62, -60), (.70, -75), (.77, -100)):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        s_ = V((-d.y, d.x, 0))
        gouge(b, [d * .0565 + s_ * t * .030 + V((0, 0, z + .035 * t)) - d * .012 * abs(t) for t in (-1, 0, 1)], d, .010, mat="wood")
    for k in range(4):                                         # langets: iron straps from the head down the shaft
        with b.at(R("Z", 90 * k)):
            bar(b, [V((.060, 0, 1.92)), V((.062, 0, 1.74)), V((.061, 0, 1.53))], lambda i: V((1, 0, 0)), .046, .010, "gun", ends=True)
            for z in (1.58, 1.74):
                bolt(b, facing((.0625, 0, z), (1, 0, 0)), .013, "steel", 5)
    with b.at(HEAD):
        steam_head(b)
    soot(b, (0, .25, ZH + .2), .25, .5)
    soot(b, (0, .30, ZH - .2), .25, .4)


def steam_head(b):
    """Housing, cylinder, beak, cheeks and valve, authored around z = 2.60."""
    solid(b, [oval(12, z, x, y, sup=s) for z, x, y, s in ((2.06, .040, .040, 2), (2.07, .110, .110, 2), (2.12, .110, .110, 2), (2.13, .100, .100, 2), (2.17, .17, .20, 4), (2.19, .185, .22, 4), (2.34, .215, .27, 4), (2.42, .20, .27, 4))], "gun",
          mats=["brass", "brass", "brass", "gun", "gun", "gun", "gun"], bright=(1, 4), smooth=25)
    for s in (-1, 1):
        for y in (-.14, 0, .14):
            bolt(b, facing((s * .200, y, 2.26), (s, 0, -.1)), .022)
    with b.at(T(0, 0, 2.60) @ R("X", -90)):       # local Z = +Y (the blow), local -Y = up
        cyl = [(-.44, .18), (-.43, .29), (-.405, .335), (-.30, .335), (-.285, .300), (-.085, .300), (-.080, .328), (.000, .328), (.005, .300), (.150, .300), (.155, .345), (.27, .345), (.28, .315), (.28, .15)]
        b.lathe([(r, z) for z, r in cyl], segs=22, caps=(False, False), smooth=32, mats=["gun", "gun", "brass", "gun", "dark", "brass", "brass", "brass", "dark", "gun", "gun", "steel", "dark"])
        for z, r, m in ((-.352, .335, "steel"), (-.04, .328, "gun"), (.212, .345, "brass")):
            for i in range(12):
                bolt(b, R("Z", 30 * i + 8) @ T(r, 0, z) @ R("Y", 90), .021, m, 5)
        for i in range(4):                      # bushings of the guide rods
            with b.at(R("Z", 45 + 90 * i)):
                with b.at(T(.262, 0, 0)):
                    b.lathe([(.060, .16), (.060, .315), (.048, .330), (.036, .325)], segs=8, mats=["brass", "brass", "dark"], caps=(False, False), smooth=30)
        for a in (-62, -38, 38, 62, 142, -142):  # slots: the steam inside glows
            with b.at(R("Z", a + 90) @ T(.301, 0, .078) @ R("Y", 90)):
                b.add([V((x * .058, y * .014, .002)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], "coal")
                sheet(b, [[(-.066, .030, .001), (.066, .030, .001)], [(-.066, .012, .020), (.066, .012, .020)]], "gun", (0, .0, -.3), walls="B", t=.008, bright=(0,), smooth=10)
        # beak: four edges, drawn down to a point that looks along the shaft
        pts = ((-.40, .215, .250, 0), (-.47, .205, .240, .0), (-.475, .165, .195, .005), (-.60, .135, .150, .020), (-.78, .095, .098, .070), (-.94, .052, .052, .145), (-1.06, .006, .006, .225))
        solid(b, [[V((0, cy - h, z)), V((w, cy, z)), V((0, cy + h, z)), V((-w, cy, z))] for z, w, h, cy in pts], "gun", mats=["gun", "brass", "gun", "gun", "gun", "steel"], bright=(0, 4, 5), caps=(True, True), smooth=12)
    # cheeks with the sign of the anvil
    for s in (-1, 1):
        with b.at(T(s * .296, -.185, 2.60) @ R("Y", 90 * s) @ R("Z", 90 if s > 0 else -90)):
            o = [(-.105, -.13), (.105, -.13), (.13, -.10), (.13, .10), (.105, .13), (-.105, .13), (-.13, .10), (-.13, -.10)]
            solid(b, [[V((x * k * .80, y * k, z)) for x, y in o] for z, k in ((-.03, 1.0), (.020, 1.0), (.030, .92))], "dark", mats=["brass", "dark"], bright=(0,), caps=(False, True), smooth=15)
            anvil_sign(b, T(-.010 * s, .0, .029), .165, .018, flip=s)
    # valve dome, safety pipe and gauge on top
    with b.at(T(0, -.10, 2.60 + .285)):
        b.lathe([(.120, 0), (.120, .045), (.095, .060), (.090, .11), (.055, .155), (.030, .165), (.030, .21), (.050, .215), (.050, .245), (0, .250)], segs=12, mats=["gun", "brass", "brass", "brass", "brass", "gun", "gun", "brass", "brass"], caps=(False, False), smooth=40)
    pipe(b, [V((.0, -.04, 2.60 + .36)), V((.04, .06, 2.60 + .42)), V((.07, .15, 2.60 + .40)), V((.08, .20, 2.60 + .32))], .022, "copper", n=7)


def tether(b):
    """Steam hose to the glove and chain to the wrist: both end at the fist, hide this node when the hammer lies on the ground."""
    # hose along the shaft, clamped, then over to the back of the fist
    hose = bezier([V((.16, -.24, 2.10)), V((.21, -.20, 1.86)), V((.12, -.06, 1.66)), V((.085, .03, 1.45)), V((.07, .075, 1.05)), V((.09, .01, .72)), V((.17, -.13, .44)), V((.215, -.27, .22)), V((.190, -.355, .06))], 3)
    pipe(b, hose, .024, "rubber", n=6)
    for i in (1, 23):
        with b.at(aim(hose[i], hose[i + 1])):
            b.lathe([(.027, -.05), (.040, -.04), (.040, .03), (.027, .04)], segs=8, mat="brass", caps=(True, True), smooth=30)
    for z in (1.53, 1.04):
        solid(b, [oval(10, z + d, r + .012, r + .020, cx=.014, cy=.014) for d, r in ((-.016, .034), (-.013, .080), (.013, .080), (.016, .034))], "brass", bright=(1,), smooth=30)
    # chain from the pommel to a shackle on the wrist
    chain(b, [V((0, -.02, -.90)), V((.05, -.10, -1.00)), V((.15, -.24, -.86)), V((.21, -.33, -.55)), V((.215, -.36, -.28)), V((.19, -.36, -.10))], .125, .082, .0145, "gun")


def ram(b):
    """Piston with the striking block: the face is hot, steel around it blue and straw from the heat."""
    with b.at(T(0, 0, ZH) @ S(HS) @ R("X", -90)):
        b.lathe([(.145, .06), (.145, .46)], segs=14, mat="steel", caps=(False, False), smooth=50)
        for i in range(4):
            with b.at(R("Z", 45 + 90 * i) @ T(.262, 0, 0)):
                b.lathe([(.034, .0), (.034, .45)], segs=7, mat="steel", caps=(False, False), smooth=50)
                b.lathe([(.056, .395), (.056, .435)], segs=6, mat="brass", caps=(True, False), smooth=20)
        g = rng("ram")

        def sq(z, w, c, j=0.0):
            p = [(-w + c, -w), (0, -w), (w - c, -w), (w, -w + c), (w, 0), (w, w - c), (w - c, w), (0, w), (-w + c, w), (-w, w - c), (-w, 0), (-w, -w + c)]
            return [V((x + g.uniform(-j, j), y + g.uniform(-j, j), z + g.uniform(-j, j) * .8)) for x, y in p]
        rows = [sq(.43, .24, .06), sq(.45, .335, .08), sq(.53, .345, .08), sq(.535, .315, .075), sq(.66, .315, .075), sq(.665, .350, .08), sq(.72, .350, .08), sq(.84, .350, .075, .008), sq(.885, .318, .07, .010)]
        rows.append([p.lerp(V((0, 0, .885)), .10) + V((0, 0, -.012)) for p in rows[-1]])
        solid(b, rows, "gun", mats=["gun", "gun", "gun", "dark", "gun", "brass", "temper", "temper", "heat"], bright=(1, 5, 7), caps=(True, False), smooth=22)
        for i in range(4):
            with b.at(R("Z", 90 * i)):
                for x in (-.19, 0, .19):
                    bolt(b, T(x, -.315, .598) @ R("X", 90), .026, "brass")
        # striking face: cracked crust over glowing steel, nine worn studs
        b.add([V((0, 0, .872))] + rows[-1], [[0, i + 1, (i + 1) % 12 + 1] for i in range(12)], "coal")
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                h = g.uniform(.030, .046)
                with b.at(T(i * .178 + g.uniform(-.006, .006), j * .178 + g.uniform(-.006, .006), .870) @ R("Z", 45 + g.uniform(-4, 4))):
                    b.lathe([(.100, 0), (.086, h * .6), (.070, h)], segs=4, mats=["coal" if abs(i) + abs(j) == 2 else "heat", "dark" if (i, j) in ((-1, -1), (1, 1), (0, 1)) else "temper" if (i, j) in ((1, -1), (-1, 1)) else "heat" if (i, j) == (0, 0) else "coal"], caps=(False, True), smooth=12)


# ------------------------------------------------------------------ stance
# hip: shift in metres; pelvis, lower, chest, head: degrees about X (forward), Y, Z (+ = to his left), child after parent.
# foot: shift x, y, yaw, heel lift. shaft: direction from the grip to the hammer head, rest: distance from the grip to the
# point that lies on the fur pad. fist: grip point, direction through the fist, knuckles, elbow of the free left arm.
STANCE = dict(hip=(-.03, -.03, -.075), pelvis=(3, 1, -5), lower=(1, 1, 0), chest=(1, 4, 1), head=(-3, -4, 6),
              L=(.06, -.26, 6, 0), R=(-.05, .22, -18, 0), lift=(4, 6),
              shaft=(-.20, .74, .64), rest=1.04, pad=(.17, -.34, .335), elbow=(-.70, .10, -.72),
              fist=((1.66, -.66, 1.25), (-.30, -.95, .05), (-.15, -.25, -1), (.75, .45, .1)))


def stance():
    st, D, say = STANCE, {}, []

    def about(parent, bone, e):
        h = V(BONES[bone][0])
        D[bone] = D[parent] @ T(*h) @ R("Z", e[2]) @ R("Y", e[1]) @ R("X", e[0]) @ T(*-h)
    D["root"] = Matrix.Identity(4)
    about("root", "pelvis", st["pelvis"])
    D["pelvis"] = T(*st["hip"]) @ D["pelvis"]
    about("pelvis", "spine_lower", st["lower"])
    about("spine_lower", "spine_upper", st["chest"])
    about("spine_upper", "neck", [x * .3 for x in st["head"]])
    about("neck", "head", [x * .7 for x in st["head"]])
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        hip, knee, ank = m @ HIP, m @ KNEE, m @ ANK
        dx, dy, yaw, lift = st[s]
        D[f"foot.{s}"] = T(dx, dy, 0) @ T(ank.x, ank.y, 0) @ R("Z", yaw) @ T(-ank.x, -ank.y, 0)
        h1, a1 = D["pelvis"] @ hip, D[f"foot.{s}"] @ ank
        fwd = R("Z", yaw * .6).to_3x3() @ (knee - (hip + ank) / 2)
        k1, a1, used = bent(h1, a1, TL, SL, fwd)
        say.append(f"leg.{s} {used:.2f}")
        p0 = knee - (hip + ank) / 2
        D[f"thigh.{s}"] = moved(turn(knee - hip, p0, k1 - h1, fwd), hip, h1)
        D[f"shin.{s}"] = moved(turn(ank - knee, p0, a1 - k1, fwd), knee, k1)
        sw, el, wr, hf = m @ SW, m @ EL, m @ WR, m @ HF
        about("spine_upper", f"shoulder.{s}", (0, (-1 if s == "L" else 1) * st["lift"][s == "R"], 0))
        s1 = D[f"shoulder.{s}"] @ sw
        e0 = el - (sw + wr) / 2
        g0, d0, k0 = hf @ GRIP, hf.to_3x3() @ V((0, -1, 0)), hf.to_3x3() @ V((0, 0, -1))
        if s == "R":
            d1 = V(st["shaft"]).normalized()
            g1 = D["shoulder.R"] @ MIRROR @ PJ @ V(st["pad"]) - d1 * st["rest"]
            edge, pole = V((0, 0, 1)) - d1 * d1.z + V((.1, -.25, 0)), V(st["elbow"])
            say.append("grip %.2f %.2f %.2f, hammer head %.2f %.2f %.2f" % (*g1, *(g1 + d1 * ZH)))
        else:
            g1, d1, edge, pole = (V(x) for x in st["fist"])
        h = turn(d0, k0, d1, edge)
        e1, w1, used = bent(s1, g1 - h @ (g0 - wr), UL, FL, pole)
        D[f"hand.{s}"] = moved(h, wr, w1)
        pole = e1 - (s1 + w1) / 2
        D[f"upper_arm.{s}"] = moved(turn(el - sw, e0, e1 - s1, pole), sw, s1)
        D[f"forearm.{s}"] = moved(turn(wr - el, e0, w1 - e1, pole), el, e1)
        say.append("arm.%s %.2f wrist %d deg elbow %.2f %.2f %.2f" % (s, used, math.degrees((h @ k0).angle(w1 - e1)), *e1))
    about("pelvis", "apron_1", (-2, 0, 3))
    about("apron_1", "apron_2", (-3, 0, 2))
    about("apron_2", "apron_3", (-3, 0, 2))
    about("pelvis", "tongs", (-4, 3, 0))
    about("spine_upper", "cloak_1", (-4, 0, 6))
    about("cloak_1", "cloak_2", (-5, 0, 4))
    for n, row in BONES.items():
        if n not in D:
            D[n] = D[row[2]]
    return D, say


def strike_pose(rig, obs):
    """Puts the rig into its stance and measures what the engine will show."""
    import bpy
    import numpy as np
    D, say = stance()
    for n in BONES:
        rig.pose.bones[n].matrix = D[n] @ rig.data.bones[n].matrix_local
        bpy.context.view_layer.update()
    rig["stance"] = "shoulder"
    lo, hi = np.full(3, 9.0), np.full(3, -9.0)
    for ob in obs:
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        co = np.empty(len(ev.vertices) * 3, "f")
        ev.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if not ob.name.endswith("_broken"):
            lo, hi = np.minimum(lo, co.min(0)), np.maximum(hi, co.max(0))
    print("STANCE low", lo.round(3), "high", hi.round(3), "|", ", ".join(say))


# ------------------------------------------------------------------ delivery
def finish(ob, b, a, others, soots):
    """Occlusion, soot of all parts, dirt on cloth, one material."""
    import numpy as np
    SH.bake_ao(ob, others, dist=a.ao, lift=.004)
    me = ob.data
    n = len(me.loops)
    vi, co, col = np.empty(n, "i"), np.empty(len(me.vertices) * 3, "f"), np.empty(n * 4, "f")
    me.loops.foreach_get("vertex_index", vi)
    me.vertices.foreach_get("co", co)
    at = co.reshape(-1, 3)[vi]
    me.color_attributes["surf"].data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    for p, r, k in soots:
        d = np.linalg.norm(at - np.array(p[:], "f"), axis=1) / r
        col[:, 0] *= 1 - k * np.clip(1.25 - d * 1.25, 0, 1)
    dirt = np.concatenate([np.array(p.get("dirt") or [1.0] * len(p["v"]), "f") for p in b.pieces])
    col[:, 0] *= dirt[vi]
    me.color_attributes["surf"].data.foreach_set("color", col.ravel())
    SH.single_material(ob, a.material)


def assemble(parts, pivots=None):
    """Like assets.make for several parts, plus soot, dirt, blended weights (piece["w"]) and the stance."""
    def go(name, rig):
        a = ASSETS[name]
        by = {}
        for n, fn in parts.items():
            b = Build(n)
            fn(b)
            by[n] = (b, b.to_object())
            print("PART %-14s %6d tris" % (n, b.tris()))
        soots = [x for n, (b, _) in by.items() for x in b.__dict__.get("soots", ()) if not n.endswith("_broken")]
        stem = lambda n: n.removesuffix("_part").removesuffix("_broken")
        for n, (b, ob) in by.items():
            finish(ob, b, a, [o for m, (_, o) in by.items() if not m.endswith("_broken") and stem(m) != stem(n)], soots)
        for n, (b, ob) in by.items():
            if not rig:
                ob.vertex_groups.clear()
                p = V((pivots or {}).get(n, (0, 0, 0)))
                ob.data.transform(Matrix.Translation(-p))
                ob.location = p
                continue
            AS.skin(ob, replace(a, soft=None), rig, f"{name}/{n}")
            o = 0
            for p in b.pieces:
                for i, ws in enumerate(p.get("w", ())):
                    tot = sum(ws.values())
                    for g in ob.vertex_groups:
                        g.remove([o + i])
                    for bone, w in ws.items():
                        if w / tot > .004:
                            (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([o + i], w / tot, "REPLACE")
                o += len(p["v"])
        obs = [ob for _, ob in by.values()]
        if rig:
            strike_pose(rig, obs)
        else:
            for ob in obs[1:]:
                ob.parent = obs[0]
        return obs
    return go


ASSETS = {
    "hammer_captain": Asset(custom=assemble(PARTS), bones=BONES, soft={"apron": ["apron_1", "apron_2", "apron_3"]}, budget=30000, size=(None, None, 4.0), tol=.08, ao=.5),
    "hammer_captain_hammer": Asset(custom=assemble({"hammer_captain_hammer": hammer, "ram": ram, "tether": tether}, {"ram": (0, .45, ZH)}), budget=5000, ao=.3),
}
