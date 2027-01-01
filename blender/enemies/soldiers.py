"""Iron soldiers, the crowd of Mission 1 to 3 (ENM-MOB, -SPEAR, -SHIELD, -CMDR).

The idea: every soldier is a walking stove. A hollow suit of scrap armour around a small furnace: coals glow between the
ribs, in the visor slit and behind a grate in the back, the smoke leaves through a crooked stovepipe. Hunched, neck pushed
forward, long arms, heavy gauntlets. Below the plates a black frame with leather bellows at waist, elbows and knees.

Told apart by the black silhouette at 30 m:
  soldier    wide kettle hat, one large pauldron, stovepipe, falchion, battered kite shield
  spear      tall cone helmet with mail curtain, bedroll, long winged spear with pennant, no shield
  shield     barrel helm sunk in a high gorget, two short stacks, round stove door, tower shield of boiler plate
  commander  tall crest, banner, half cape, dark red plates with brass borders, open furnace, horn

One bone table (SOLDIER_BONES) for every variant, so all of them play the same animations:

  root, pelvis, spine_lower, spine_upper, head
  shoulder / upper_arm / forearm / hand .L .R      pauldrons hang on shoulder
  thigh / shin / foot .L .R
  socket_weapon_R   grip of the right hand: bone Y = blade direction (+Z of the weapon model)
  socket_shield_L   outside of the left forearm: bone Y = up on the shield, bone Z = its front
  socket_smoke      mouth of the stovepipe: bone Y = direction of the smoke
  tabard_1, tabard_2, cape_1, cape_2, banner_1, banner_2   cloth; the waist cloth also follows the thighs by its weights

Crowd meshes (one mesh, one material): mob_soldier, mob_spear, mob_shield, mob_commander, each with a <name>_lod1. Their
weapon and shield hang on the socket bones, so scaling socket_shield_L to 0 hides the shield at the moment a loose mob_wpn_*
copy flies off. Separate parts: mob_body, mob_body_heavy, mob_body_commander and mob_wpn_*. Origin of a weapon = grip, so it
goes under a BoneAttachment3D on the socket without any offset.

Instance parameter `variant` (0..1, shared shader): cloth tone, soot, rust and which of the loose parts (`with loose(b, n)`) are missing.
"""
import math
import random
import zlib
from contextlib import contextmanager
from dataclasses import replace

from mathutils import Matrix, Vector as V

from aegis import assets as AS
from aegis import ship as SH
from aegis.assets import Asset
from aegis.geo import MIRROR, Build, R, S, T, aim, body_surf, lerp, superellipse
from lowpoly import RUNE, limb, rune, sides, socket_matrix, stud

# ------------------------------------------------------------------ frames and bones
LEAN = 36
AK, LK = 1.24, 1.22                                              # thickness of arms and legs
PV = T(0, .070, .850) @ R("X", 10) @ S(1.13)                               # hips, origin in the middle of the belt line
CH = T(0, .065, 1.025) @ R("X", LEAN) @ S(1.17)                            # chest, z 0 = waist, .41 = neck
UPW = (CH.to_3x3().inverted() @ V((0, 0, 1))).normalized()                    # the world's up in the chest frame
NECK = CH @ V((0, -.030, .400))
HD = T(*NECK) @ R("X", 10) @ S(1.13)
SJ = V((.290, 0, .312))                                          # shoulder joint in the chest frame
SW, EL, WR = CH @ SJ, V((.515, -.040, 1.020)), V((.540, -.255, .765))
UA, FA = limb(SW, EL) @ S(AK, AK, 1), limb(EL, WR) @ S(AK, AK, 1)
UL, FL = (EL - SW).length, (WR - EL).length
HF = limb(EL, WR) @ T(0, 0, -FL) @ R("X", 31) @ S(1.17)                            # hand: -Z to the knuckles, -Y along the weapon
GRIP = V((0, 0, -.097))
HIP, KNEE, ANK = V((.140, .065, .828)), V((.240, -.160, .482)), V((.275, .082, .122))
TH, SH_ = limb(HIP, KNEE) @ S(LK, LK, 1), limb(KNEE, ANK) @ S(LK, LK, 1)
TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
FT = T(ANK.x, ANK.y, 0) @ R("Z", 14) @ S(1.20, 1.14, 1.08)
PJ = CH @ T(*SJ) @ R("X", -12) @ S(1.08)                                   # pauldrons: a little more level than the chest
BANNER_TOP = V((-.10, .300, 2.64))
SMOKE = CH @ (V((.135, .300, .330)) + UPW * .165)
SHIELD_N = V((.906, -.423, 0))


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .2)), None, fwd),
        "pelvis": (V((0, .070, .850)), V((0, .068, .925)), "root", fwd),
        "spine_lower": (V((0, .068, .925)), V((0, .065, 1.025)), "pelvis", fwd),
        "spine_upper": (V((0, .065, 1.025)), NECK, "spine_lower", fwd),
        "head": (NECK, HD @ V((0, 0, .27)), "spine_upper", fwd)}
    left = {
        "shoulder": (CH @ V((.10, 0, .315)), SW, "spine_upper", fwd),
        "upper_arm": (SW, EL, "shoulder", fwd),
        "forearm": (EL, WR, "upper_arm", fwd),
        "hand": (WR, HF @ V((0, 0, -.13)), "forearm", fwd),
        "thigh": (HIP, KNEE, "pelvis", fwd),
        "shin": (KNEE, ANK, "thigh", fwd),
        "foot": (ANK, FT @ V((0, -.19, .03)), "shin", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    g = MIRROR @ HF @ GRIP
    b["socket_weapon_R"] = (g, g + (MIRROR @ HF).to_3x3() @ V((0, -.16, 0)), "hand.R", up)
    q = limb(EL, WR) @ V((.030, -.030, -.19)) + SHIELD_N * .112              # clear of the fist by 2 cm
    b["socket_shield_L"] = (q, q + V((0, 0, .16)), "forearm.L", SHIELD_N)
    b["socket_smoke"] = (SMOKE, SMOKE + V((0, .01, .12)), "spine_upper", fwd)
    b["tabard_1"] = (V((0, -.078, .930)), V((0, -.140, .740)), "pelvis", fwd)
    b["tabard_2"] = (V((0, -.140, .740)), V((0, -.175, .480)), "tabard_1", fwd)
    c = CH @ V((0, .165, .36))
    b["cape_1"] = (c, V((.08, .330, 1.10)), "spine_upper", fwd)
    b["cape_2"] = (V((.08, .330, 1.10)), V((.10, .430, .62)), "cape_1", fwd)
    t = BANNER_TOP
    b["banner_1"] = (t, t + V((0, .01, -.38)), "spine_upper", fwd)
    b["banner_2"] = (t + V((0, .01, -.38)), t + V((0, .03, -.80)), "banner_1", fwd)
    return b


SOLDIER_BONES = bone_table()
M_WEAPON = socket_matrix(SOLDIER_BONES, "socket_weapon_R")
M_SHIELD = socket_matrix(SOLDIER_BONES, "socket_shield_L")


# ------------------------------------------------------------------ rank: materials and amount of detail
class Q:
    """Look of one soldier: a, c = main and second plate, rim = border (None: the same metal, worn bright), cloth."""
    LOOK = {"std": ("gun", "dark", None, "oxblood"), "spear": ("gun", "old_plate", None, "oxblood"),
            "heavy": ("gun", "dark", None, "cloth_wine"), "cmd": ("oxide", "gun", "brass", "oxblood")}

    def __init__(self, kind="std", lo=False):
        self.kind, self.lo = kind, lo
        self.a, self.c, self.rim, self.cloth = self.LOOK[kind]
        w, d = {"std": (1, 1), "spear": (.94, .96), "heavy": (1.10, 1.08), "cmd": (1.04, 1.04)}[kind]
        self.C = body_surf([(z, z, x * w, f * d, k * d) for z, x, f, k in (
            (-.03, .140, .112, .112), (.06, .178, .150, .150), (.16, .218, .178, .186), (.26, .240, .180, .208),
            (.34, .226, .140, .200), (.415, .140, .080, .145))], n=2.5)
        self.limb = "gun"
        self.gilt = "brass"        # thin borders on breast, shoulders and knees
        self.glow = "glow_gold" if kind == "cmd" else "glow_red"

    def __getattr__(self, k):       # q.std, q.heavy ...
        if k in self.LOOK:
            return self.kind == k
        raise AttributeError(k)

    def n(self, hi, lo):
        return lo if self.lo else hi

    def thin(self, xs):
        """Every second column for the far version."""
        return xs if not self.lo or len(xs) < 4 else (xs[::2] if len(xs) % 2 else [xs[0], *xs[2:-2:2], xs[-1]])


def rng(*key):
    return random.Random(zlib.crc32(repr(key).encode()))


@contextmanager
def loose(b, n):
    """Parts that some soldiers have lost: UV3.x = 1 + n, hidden by the instance parameter `variant`."""
    with b.expose(1.0 + n):
        yield


def soot(b, p, r, k=.75):
    """Blackens everything within r of p (written into the occlusion after the bake)."""
    b.__dict__.setdefault("soots", []).append((b.matrix @ V(p), r, k))


def weigh(b, pc, fn):
    """Blended weights: fn(point in the current frame) -> {bone: share}."""
    m = b.matrix.inverted()
    pc["w"] = [fn(m @ V(p)) for p in pc["v"]]
    return pc


# ------------------------------------------------------------------ cheap surfaces
def put(b, vs, fs, mats, edge=None, smooth=40):
    """b.add with welded points, so that the worn-edge flags stay on their faces."""
    key, idx, out = {}, [], []
    for p in vs:
        k = tuple(round(c, 5) for c in p)
        if k not in key:
            key[k] = len(out)
            out.append(V(p))
        idx.append(key[k])
    F, M, E, seen = [], [], [], set()
    for n, f in enumerate(fs):
        g = list(dict.fromkeys(idx[i] for i in f))
        if len(g) < 3 or frozenset(g) in seen:
            continue
        seen.add(frozenset(g))
        F.append(g)
        M.append(mats if isinstance(mats, str) else mats[n])
        E.append(int(edge[n]) if edge else 0)
    pc = b.add(out, F, M, smooth=smooth)
    assert len(pc["f"]) == len(F), "face lost"
    pc["edge"] = E
    return pc


def solid(b, rings, mat, mats=None, cols=None, bright=(), bcols=(), caps=(False, False), smooth=45, inward=False):
    """Skin of closed rings, always turned outwards. mats per band or cols per column, bright bands show worn metal."""
    n = len(rings[0])
    vs = [V(p) for r in rings for p in r]
    fs, ms, ed = [], [], []
    for q in range(len(rings) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            fs.append([q * n + k, q * n + k2, (q + 1) * n + k2, (q + 1) * n + k])
            ms.append(cols[k] if cols and cols[k] else (mats[q] if mats else mat))
            ed.append(q in bright or k in bcols)
    ends = [list(range(n))[::-1], [(len(rings) - 1) * n + k for k in range(n)]]
    c = sum(vs, V()) / len(vs)
    vol = sum((vs[f[0]] - c).dot((vs[f[i]] - c).cross(vs[f[i + 1]] - c)) for f in fs + ends for i in range(1, len(f) - 1))
    for f, on, m in zip(ends, caps, (mats[0] if mats else mat, mats[-1] if mats else mat)):
        if on:
            fs.append(f)
            ms.append(m)
            ed.append(0)
    if (vol < 0) != inward:
        fs = [f[::-1] for f in fs]
    return put(b, vs, fs, ms, ed, smooth)


def oval(n, z, rx, rf, rb=None, cx=0, cy=0, sup=2.0, off=.5):
    rb = rf if rb is None else rb
    return [V((x + cx, y + cy, z)) for x, y in (superellipse(360 / n * (i + off), rx, rf, rb, sup) for i in range(n))]


def turned(b, rows, n, mat, sup=2.0, off=.5, mod=None, **k):
    """Body from rows (z, half width, front, back[, cx, cy]), bottom to top. mod(row, column, point) bends it."""
    rings = [oval(n, *r, sup=sup, off=off) if len(r) < 5 else oval(n, r[0], r[1], r[2], r[3], *r[4:], sup=sup, off=off) for r in rows]
    if mod:
        rings = [[mod(j, i, p) for i, p in enumerate(r)] for j, r in enumerate(rings)]
    return solid(b, rings, mat, **k)


def sheet(b, rows, mat, inn, t=.012, rim=0.0, rmat=None, rsides="B", walls="B", back=None, lip=.003, smooth=50, bands=None, bright=()):
    """Plate from a net (rows top to bottom). It faces away from the point `inn`, whatever the order of the columns.

    rim: width of the rolled border on rsides (rmat or the same metal worn bright), walls: sides with visible thickness,
    back: material of the back side (None: open), bands: material per row of the net, bright: rows that are worn."""
    P = [[V(p) for p in r] for r in rows]
    on = {c: rim > 0 and c in rsides for c in "LRTB"}

    def near(a, c):
        d = c - a
        return a + d * min(rim / max(d.length, 1e-6), .45)
    src = list(range(len(P) - 1))
    if on["B"]:
        P.insert(-1, [near(a, c) for a, c in zip(P[-1], P[-2])])
        src.append(-1)
    if on["T"]:
        P.insert(1, [near(a, c) for a, c in zip(P[0], P[1])])
        src.insert(0, -1)
    for r in P:
        if on["R"]:
            r.insert(-1, near(r[-1], r[-2]))
        if on["L"]:
            r.insert(1, near(r[0], r[1]))
    m, n = len(P), len(P[0])

    def nor(j, i):
        du = P[j][min(i + 1, n - 1)] - P[j][max(i - 1, 0)]
        dv = P[min(j + 1, m - 1)][i] - P[max(j - 1, 0)][i]
        c = dv.cross(du)
        if c.length < 1e-9:
            j2, i2 = min(max(j, 1), m - 2) if m > 2 else 0, min(max(i, 1), n - 2) if n > 2 else 0
            c = (P[min(j2 + 1, m - 1)][i2] - P[j2][i2]).cross(P[j2][min(i2 + 1, n - 1)] - P[j2][i2])
        return c.normalized()
    N = [[nor(j, i) for i in range(n)] for j in range(m)]
    inn = V(inn)
    sg = 1 if sum((P[j][i] - inn).dot(N[j][i]) for j in range(m) for i in range(n)) >= 0 else -1

    def outer(j, i):
        return (on["B"] and j == m - 1) or (on["T"] and j == 0) or (on["L"] and i == 0) or (on["R"] and i == n - 1)
    vs = [P[j][i] + N[j][i] * sg * (lip if outer(j, i) else 0) for j in range(m) for i in range(n)]
    vs += [P[j][i] - N[j][i] * sg * t for j in range(m) for i in range(n)]
    o, fs, ms, ed = m * n, [], [], []

    def add(f, mm, e):
        fs.append(f if sg > 0 else f[::-1])
        ms.append(mm)
        ed.append(e)
    for j in range(m - 1):
        for i in range(n - 1):
            a = j * n + i
            r = (on["B"] and j == m - 2) or (on["T"] and j == 0) or (on["L"] and i == 0) or (on["R"] and i == n - 2)
            base = bands[src[j]] if bands and src[j] >= 0 else mat
            add([a, a + n, a + n + 1, a + 1], (rmat or mat) if r else base, r or src[j] in bright)
            if back:
                add([o + a, o + a + 1, o + a + n + 1, o + a + n], back, 0)
    w = rmat or mat
    for i in range(n - 1):
        if "B" in walls:
            a = (m - 1) * n + i
            add([a + 1, a, o + a, o + a + 1], w, 1)
        if "T" in walls:
            add([i, i + 1, o + i + 1, o + i], w, 1)
    for j in range(m - 1):
        if "L" in walls:
            a = j * n
            add([a + n, a, o + a, o + a + n], w, 1)
        if "R" in walls:
            a = j * n + n - 1
            add([a, a + n, o + a + n, o + a], w, 1)
    return put(b, vs, fs, ms, ed, smooth)


def cloth(b, rows, mat, w=None, t=.004, hem=None):
    """Two-sided cloth. w(point) = weights, hem = material of the lowest row."""
    c = sum((V(p) for r in rows for p in r), V()) / (len(rows) * len(rows[0]))
    n = (V(rows[-1][0]) - V(rows[0][0])).cross(V(rows[0][-1]) - V(rows[0][0])).normalized()
    pc = sheet(b, rows, mat, c - n, t=t, walls="", back=mat, smooth=75, bands=[mat] * (len(rows) - 2) + [hem or mat])
    return weigh(b, pc, w) if w else pc


def bar(b, pts, nrm, w, d, mat, bright=(0,), smooth=40, ends=False):
    """Flat iron along pts: outer face, upper and lower side. nrm(i) = outward direction."""
    P = [V(p) for p in pts]
    rows = [[], [], [], []]
    for i, p in enumerate(P):
        x = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        o = V(nrm(i))
        o = (o - x * o.dot(x)).normalized()
        u = o.cross(x)
        for r, q in zip(rows, (u * w / 2 - o * d, u * w / 2, -u * w / 2, -u * w / 2 - o * d)):
            r.append(p + q)
    c = sum(P, V()) / len(P) - sum((V(nrm(i)) for i in range(len(P))), V()) / len(P) * .2
    return sheet(b, rows, mat, c, walls="LR" if ends else "", t=d if ends else 0, smooth=smooth, bright=bright)


def pleat(u):
    """Three folds of different width, crests pushed to one side; 0 .. .034."""
    return sum(a * math.exp(-((u - c) / (w * (.7 if u < c else 1.25))) ** 2) for c, a, w in ((-.64, .034, .22), (.06, .024, .15), (.66, .031, .20)))


def soiled(b, pc, fn):
    """Dirt on cloth: fn(point) -> (0 at the top .. 1 at the hem, depth of the fold 0..1)."""
    m = b.matrix.inverted()
    pc["dirt"] = [(1 - .80 * min(1, max(0, v)) ** 2.2) * (1 - .38 * min(1, max(0, d))) for v, d in (fn(m @ V(p)) for p in pc["v"])]
    return pc


def stick(b, p, q, r, mat, n=5, r2=None, caps=(False, False), smooth=60):
    with b.at(aim(p, q)):
        L = (V(q) - V(p)).length
        return solid(b, [oval(n, 0, r, r), oval(n, L, r if r2 is None else r2, r if r2 is None else r2)], mat, caps=caps, smooth=smooth)


def pipe(b, pts, rr, mat, n=7, mats=None, bright=(), caps=(False, False), smooth=60):
    """Round pipe along points, one radius per point."""
    P = [V(p) for p in pts]
    rr = [rr] * len(P) if isinstance(rr, float) else rr
    rings, nr = [], None
    for i, p in enumerate(P):
        a, c = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]
        t = (c - a).normalized() if (c - a).length > 1e-9 else t
        nr = (nr or t.orthogonal()).normalized()
        nr = (nr - t * nr.dot(t)).normalized()
        bi = t.cross(nr)
        rings.append([p + (nr * math.cos(math.tau * k / n) + bi * math.sin(math.tau * k / n)) * rr[i] for k in range(n)])
    return solid(b, rings, mat, mats=mats, bright=bright, caps=caps, smooth=smooth)


def bellows(b, p0, pm, p1, r0, r1, n, folds, bones, mat="harness", deep=.011):
    """Leather bellows over a joint; its rings share the two bones, so it bends instead of breaking."""
    rows = folds * 2 + 1
    pts = [V(p0).lerp(V(pm), t).lerp(V(pm).lerp(V(p1), t), t) for t in (i / (rows - 1) for i in range(rows))]
    rr = [lerp(r0, r1, i / (rows - 1)) + (deep if i % 2 else -deep) for i in range(rows)]
    pc = pipe(b, pts, rr, mat, n=n, smooth=25)
    d = V(p1) - V(p0)

    def w(p):
        t = min(1, max(0, (p - V(p0)).dot(d) / d.length_squared))
        return {bones[0]: 1 - t, bones[1]: t}
    return weigh(b, pc, w)


def strap(b, n, z, w, rx, rf=None, rb=None, mat="harness", dr=0.0, **k):
    """Band around a limb; dr = how much wider the upper edge is."""
    solid(b, [oval(n, z + d, rx + e, (rf or rx) + e, (rb or rf or rx) + e, **k) for d, e in ((-w / 2, -dr / 2), (w / 2, dr / 2))], mat)


def slab(b, m, w, h, t, mat, bright=True, taper=.88):
    """Small plate on a surface, +Z outwards: 10 triangles."""
    with b.at(m):
        k = taper
        r = [[V((x * w / 2 * s, y * h / 2 * s, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, z in ((1, 0), (k, t))]
        return solid(b, r, mat, bright=(0,) if bright else (), caps=(False, True), smooth=10)


def facing(p, n, up=(0, 0, 1)):
    """Frame at p with +Z along n and +Y upwards."""
    return aim(V(p), V(p) + V(n), up=up)


def rivets(b, q, ms, r=.008, mat="steel"):
    if not q.lo:
        for m in ms:
            stud(b, m, r, mat, n=4)


# ------------------------------------------------------------------ torso
def chest(b, q):
    C, lo = q.C, q.lo
    inn = V((0, 0, .18))
    big = q.heavy
    with b.bone("spine_upper"), b.at(CH):
        # furnace: black drum with the bed of coals, seen between the ribs
        n = q.n(10, 6)
        rings = [[C(360 / n * (i + .5), z, -.040) for i in range(n)] for z in ((-.02, .025, .205, .30) if not lo else (-.02, .070, .165, .30))]
        solid(b, rings, "dark", mats=["dark", "coal" if not big else "dark", "dark"], caps=(True, False))
        if not big:
            trim = "brass" if q.cmd else q.c
            for s in sides(b):
                for i in range(q.n(4, 2)):
                    z0 = (.016 + .054 * i) if not lo else (.045 + .088 * i)
                    an = q.n((4, 30, 62, 98), (6, 46, 98))
                    pts = [C(a, z0 + .040 * (a / 100) ** 1.4, .010 - .006 * (a > 90)) for a in an]
                    bar(b, pts, lambda k, an=an: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), .05)),
                        q.n(.023, .050) * (1 - .06 * i * (not lo)), .016, trim if i % 2 == 0 or q.cmd else q.a, bright=(0,))
            if not q.cmd:              # breastbone with a damper wheel
                bar(b, [C(0, z, .020) for z in q.n((-.01, .10, .215), (-.01, .215))], lambda k: V((0, -1, .1)), .040, .022, "dark")
                if not lo:
                    with b.at(facing(C(0, .045, .020), (0, -1, -.1))):
                        solid(b, [oval(7, z, r, r) for z, r in ((0, .026), (.010, .026), (.013, .017), (.008, .012))], "brass", bright=(1,), caps=(False, True))
            else:                      # open furnace of the commander: brass mouth, white-hot in the middle
                with b.at(facing(C(0, .112, .018), (0, -1, -.05))):
                    m = q.n(12, 7)
                    solid(b, [oval(m, z, r, r) for z, r in ((-.03, .086), (.014, .086), (.022, .076), (.014, .064), (-.006, .060))[:: q.n(1, 2)]], "brass", bright=(1, 2))
                    solid(b, [oval(m, -.006, .060, .060), oval(m, .004, .034, .034), oval(m, .006, .004, .004)][:: q.n(1, 2)], "coal", mats=["coal", "heat"][: q.n(2, 1)], caps=(False, True))
                    if not lo:
                        for x in (-.030, 0, .030):
                            h = math.sqrt(.066 ** 2 - x * x)
                            stick(b, (x, -h, .014), (x, h, .014), .0055, "dark", n=4)
        # breastplate
        an = q.thin([-84, -58, -32, 0, 32, 58, 84])
        if big:                        # boiler front down to the belt
            rows = [[C(a, z - (.012 if abs(a) > 60 else 0) * (z > .36), .012 + .014 * (a == 0)) for a in an] for z in (.395, .315, .20, .08, -.015)]
            sheet(b, rows, q.a, inn, t=.016, rim=q.n(.012, 0), rsides="B", walls=q.n("BLR", ""), bright=())
            stove_door(b, q)
            rivets(b, q, [facing(C(a, z, .013), C(a, z, .1) - C(a, z)) for z in (.335, -.0) for a in (-66, -44, -22, 22, 44, 66)], .010)
            if not lo:                 # seam band across the chest
                bar(b, [C(a, .255, .015 + .014 * (a == 0)) for a in an], lambda k: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), 0)), .030, .008, "old_plate")
        else:
            low = lambda a: .236 + .030 * (abs(a) / 84) ** 1.2
            keel = lambda a: .014 + .014 * (a == 0)
            rows = [[C(a, lerp(.392 - .020 * (abs(a) > 60), low(a), v), keel(a)) for a in an] for v in q.n((0, .34, .72, 1), (0, .45, 1))]
            sheet(b, rows, q.a, inn, t=.016, rim=q.n(.013, .013), rmat=q.gilt, walls=q.n("BLR", ""))
            rivets(b, q, [facing(C(a, low(a) + .030, keel(a) * .8), C(a, .2, .1) - C(a, .2)) for a in (-72, -46, -18, 18, 46, 72)], .0075, "brass" if q.cmd else "steel")
            if not lo and not q.cmd:   # bolted patch over an old hit
                slab(b, facing(C(-36, .300, .017), C(-36, .30, .1) - C(-36, .30), up=(.25, 0, 1)), .088, .066, .006, "rust" if q.std else "copper")
                rivets(b, q, [facing(C(a, z, .021), C(a, z, .1) - C(a, z)) for a, z in ((-45, .281), (-27, .283), (-45, .320), (-27, .322))], .006)
        # back plates, a little hunched, with a ridge
        an = [98, 124, 152, 180, 208, 236, 262] if not lo else [98, 140, 180, 220, 262]
        rows = [[C(a, z, .014 + .012 * (a == 180)) for a in an] for z in q.n((.405, .34, .245, .13, -.01), (.405, .30, .13, -.01))]
        sheet(b, rows, q.c, inn, t=.014, rim=q.n(.012, 0), rmat=q.rim, walls=q.n("LR", ""))
        grate(b, q)
        stacks(b, q)
        # collar
        if big:                        # high gorget, the helmet sits deep in it
            turned(b, [(.345, .185, .125, .175), (.475, .186, .182, .168), (.462, .168, .164, .150), (.405, .150, .140, .140), (.425, .070, .070, .070)], q.n(12, 7), q.c, mats=[q.c, "gun", "dark", "dark"], bright=(1,), sup=2.2,
                   mod=lambda j, i, p: p + V((0, 0, .016 * math.cos(math.atan2(p.x, -p.y)))) if j in (1, 2) else p)
            rivets(b, q, [facing(V((.187 * math.sin(a), -.176 * math.cos(a), .445)), (math.sin(a), -math.cos(a), 0)) for a in (-1.2, -.72, -.24, .24, .72, 1.2)], .010, "brass")
        elif not q.std:
            turned(b, [(.365, .172, .118, .168), (.432, .140, .112, .138), (.425, .124, .098, .120)], q.n(10, 6), "gun", mats=[q.rim or "gun", "dark"], bright=(0,))
        if q.std:
            scarf(b, q)
        if q.std:                      # bandolier over the ribs
            with loose(b, 1):
                an = q.n((-52, -24, 4, 32, 58), (-52, 4, 58))
                zz = q.n((.372, .285, .195, .110, .035), (.372, .195, .035))
                bar(b, [C(a, z, .034) for a, z in zip(an, zz)], lambda k: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), 0)), .040, .010, "harness")
                if not lo:
                    slab(b, facing(C(-12, .245, .036), (-.2, -1, 0), up=(.8, 0, 1)), .052, .050, .007, "brass")
    with b.bone("spine_lower"):
        p0, p1 = V((0, .068, .905)), CH @ V((0, .004, .0))
        r = .158 if not big else .170
        if lo:
            pc = pipe(b, [p0, p1], r, "harness", n=6)
        else:
            pc = bellows(b, p0, (p0 + p1) / 2, p1, r + .006, r, 10, 2, ("pelvis", "spine_upper"))

        def w(p):
            t = min(1, max(0, (p.z - .91) / .12))
            return {"pelvis": max(0, 1 - 2 * t), "spine_lower": 1 - abs(2 * t - 1), "spine_upper": max(0, 2 * t - 1)}
        weigh(b, pc, w)


def stove_door(b, q):
    """Round fire door in the belly of the shield bearer: hinge, latch, three glowing slots."""
    with b.at(facing(q.C(0, .125, .016), (0, -1, -.06))):
        n = q.n(12, 7)
        solid(b, [oval(n, z, r, r) for z, r in ((-.03, .100), (.014, .100), (.022, .090), (.014, .078))], "old_plate", bright=(1,))
        solid(b, [oval(n, .010, .080, .080), oval(n, .020, .070, .070)], "gun", caps=(False, True), smooth=20)
        for i, w in enumerate((.046, .056, .046)):
            y = -.032 + .032 * i
            z = .0215
            b.add([V((-w, y - .0065, z)), V((w, y - .0065, z)), V((w, y + .0065, z)), V((-w, y + .0065, z))], [[0, 1, 2, 3]], "coal")
            if not q.lo:               # lid above every slot
                b.add([V((-w, y + .0065, z)), V((w, y + .0065, z)), V((w, y + .010, z + .012)), V((-w, y + .010, z + .012)), V((w, y + .020, z)), V((-w, y + .020, z))],
                      [[0, 1, 2, 3], [3, 2, 4, 5]], "gun", smooth=10)
        if not q.lo:
            for y in (-.040, .040):
                slab(b, T(-.098, y, .012), .060, .022, .016, "dark")
            slab(b, T(.100, 0, .012), .052, .020, .020, "brass")
        soot(b, (0, .12, .01), .10, .6)


def grate(b, q):
    """Fire grate in the back: frame, four slats, coals."""
    w, h = (.092, .066) if not q.heavy else (.110, .074)
    c = q.C(180, .140, .018)
    with b.at(facing(c, (0, 1, .02))):
        r = lambda x, y, z: [V((-x, -y, z)), V((x, -y, z)), V((x, y, z)), V((-x, y, z))]
        solid(b, [r(w + .016, h + .016, -.045), r(w + .016, h + .016, .018), r(w, h, .018), r(w, h, .002)], "dark", bright=(1,), smooth=10)
        b.add(r(w, h, .003), [[0, 1, 2, 3]], "coal")
        k = q.n(4, 2)
        for i in range(k):
            y = -h + (2 * h) * (i + .5) / k
            d = h / k * .50
            b.add([V((-w, y - d, .006)), V((w, y - d, .006)), V((w, y + d, .017)), V((-w, y + d, .017))], [[0, 1, 2, 3]], "old_plate")
        if not q.lo:
            for s in (-1, 1):
                slab(b, T(s * (w + .010), h * .5, .016), .030, .020, .010, "brass")
    soot(b, c + V((0, .01, .13)), .13, .85)


def stacks(b, q):
    """Stovepipes: one crooked pipe (soldier, spear), two short stacks (shield), two brass horns (commander)."""
    lo = q.lo
    if q.std or q.spear:
        top = V((.135, .300, .330))
        k = 1.0 if q.std else .72
        pts = [V((.108, .150, .220)), V((.125, .262, .245)), top, top + UPW * .10 * k + V((.006, 0, 0)), top + UPW * .165 * k]
        pipe(b, pts if not lo else [pts[1], pts[2], pts[4]], .036, "old_plate", n=q.n(7, 4))
        with b.at(aim(pts[4], pts[4] + UPW)):
            solid(b, [oval(q.n(7, 4), z, r, r) for z, r in ((-.030, .036), (-.022, .049), (.018, .049), (.018, .034), (-.02, .030))], "old_plate", mats=["old_plate", "old_plate", "steel", "coal"], bright=(1, 2), caps=(False, True))
        if not lo:
            for i in (1,):             # clamp
                with b.at(aim(pts[i], pts[i + 1] if i < 2 else pts[4])):
                    solid(b, [oval(8, z, r, r) for z, r in ((-.016, .037), (-.012, .043), (.010, .043), (.014, .037))], "gun", bright=(1,))
        soot(b, pts[4], .11, .9)
    else:
        for s in sides(b):
            x = .128 if q.heavy else .150
            r = .046 if q.heavy else .026
            p = V((x, .165, .300))
            d = (UPW + V((.10, .55, 0))).normalized()
            L = .150 if q.heavy else .135
            m = "old_plate" if q.heavy else "brass"
            rows = ((-.05, r), (L - .035, r), (L - .03, r * 1.3), (L, r * 1.3), (L, r * .95), (L - .05, r * .8))
            mm = [m, m, m, "steel" if q.heavy else m, "coal"]
            if lo:
                rows, mm = (rows[0], rows[3], rows[5]), [m, "coal"]
            with b.at(aim(p, p + d)):
                solid(b, [oval(q.n(9, 5), z, a, a) for z, a in rows], m, mats=mm, bright=(2, 3) if not lo else (), caps=(False, True))
            soot(b, p + d * L, .09, .85)


def scarf(b, q):
    """Oxblood scarf wound around the neck; its torn end hangs down the back."""
    r = rng("scarf")
    jit = [[1 + r.uniform(-.07, .09) for _ in range(12)] for _ in range(5)]
    n = q.n(11, 6)
    with loose(b, 2):
        turned(b, [(.335, .205, .150, .182), (.378, .210, .172, .188), (.415, .178, .150, .160), (.440, .152, .134, .142), (.428, .118, .098, .112)][:: q.n(1, 2)], n, q.cloth, smooth=70,
               mod=lambda j, i, p: V((p.x * jit[j][i], p.y * jit[j][i], p.z + .022 * (jit[j][(i * 5) % 11] - 1) * 6 - .035 * max(0, math.cos(math.atan2(p.x, -p.y))) * (j < 2))))
        rows = []
        for j, (z, y, w) in enumerate(((.385, .150, .042), (.30, .222, .048), (.19, .236, .054), (.09, .232, .058), (-.01, .236, .062))):
            rows.append([(-.135 + w * u + .012 * math.sin(j * 2.1), y + .012 * math.sin(u * 3 + j * 1.7), z + (.05 * (-1) ** i if j == 4 else 0)) for i, u in enumerate((-1, 0, 1))])
        cloth(b, rows if not q.lo else rows[::2], q.cloth, lambda p: {"cape_1": min(1, max(0, (.36 - p.z) / .30)), "spine_upper": 1 - min(1, max(0, (.36 - p.z) / .30))})


def hips(b, q):
    lo, C = q.lo, q.cloth
    k = 1.08 if q.heavy else 1.0
    with b.bone("pelvis"), b.at(PV):
        turned(b, [(-.115, .055, .058, .062), (-.045, .135 * k, .102, .112), (.008, .164 * k, .122, .130), (.012, .174 * k, .132, .140), (.064, .170 * k, .130, .136), (.070, .150 * k, .112, .118)],
               q.n(12, 7), "dark", sup=2.5, mats=["dark", "dark", "harness", "harness", "harness"], bright=(2, 4))
        slab(b, facing((0, -.133, .038), (0, -1, 0)), .100, .078, .016, "brass")
        if not lo:
            slab(b, facing((0, -.148, .038), (0, -1, 0)), .052, .040, .006, "dark", bright=False)
            # second belt, hangs to the sword side
            pts = [V((x, y, z)) for x, y, z in ((.176, .02, .030), (.120, -.118, .010), (0, -.150, -.022), (-.110, -.132, -.050), (-.186, -.020, -.060), (-.150, .110, -.040))]
            bar(b, pts, lambda i: V((pts[i].x, pts[i].y, 0)), .030, .008, "harness")
        # pouches
        m = facing((-.120, .118, -.012), (-.55, .83, 0))
        if not (lo and q.cmd):
            pouch(b, q, m, .090, .095, .050)
        if not lo:
            with loose(b, 3):
                pouch(b, q, facing((.135, .105, -.006), (.72, .69, 0)), .074, .078, .044)
    # torn tabard in front, lies over the thighs
    r = rng("tabard", q.kind)
    us = q.n((-1, -.84, -.64, -.42, -.20, .06, .28, .46, .66, .84, 1), (-1, 0, 1))
    vs = q.n((0, .30, .62, 1), (0, .5, 1))
    L = {"std": .46, "spear": .30, "heavy": .40, "cmd": .47}[q.kind]
    teeth = [r.uniform(-.055, .055) + .05 * (-1) ** i for i in range(len(us))]

    def front(u, v, i):
        x = u * (.082 + .030 * v) + .010 * v
        z = .897 - L * v + (teeth[i] if v == 1 and not lo else 0)
        y = -.092 - .135 * min(1, v * L / .34) + .030 * u * u * (1 - v * .2) - pleat(u) * (.30 + .85 * v) * (not lo)
        return (x, y, z)

    def legs(p, top, length, share=.85):
        v = min(1, max(0, (top - p.z) / length))
        s = min(1, max(0, .5 + p.x / .10))
        g = share * min(1, v * 1.35)
        rest = 1 - g
        t2 = max(0, min(1, v * 2 - .7))
        return {"thigh.L": g * s, "thigh.R": g * (1 - s), "pelvis": rest * (1 - v), "tabard_1": rest * v * (1 - t2), "tabard_2": rest * v * t2}
    with b.bone("pelvis"):
        cloth(b, [[front(u, v, i) for i, u in enumerate(us)] for v in vs], C, lambda p: legs(p, .897, .44))
        soiled(b, b.pieces[-1], lambda p: (min(1, max(0, (.897 - p.z) / L)), 1 - pleat((p.x) / (.082 + .030 * min(1, max(0, (.897 - p.z) / L)))) / .034))
        # waist cloth behind, longer on one side
        an = q.n((112, 126, 144, 162, 182, 200, 220, 242, 262), (112, 150, 205, 262))
        teeth2 = [r.uniform(-.05, .05) + .035 * (-1) ** i for i in range(len(an))]

        def rear(a, v, i):
            x, y = superellipse(a, .200 * k + .050 * v, .15, .160 + .075 * v, 2.3)
            f = 1 + .15 * v * math.sin(a * .155 + 1 + .5 * math.sin(a * .05))
            return (x * f, y * f + .068, .897 - v * (L * .55 + .10 * (a - 112) / 150) + (teeth2[i] if v == 1 and not lo else 0))
        cloth(b, [[rear(a, v, i) for i, a in enumerate(an)] for v in q.n((0, .45, 1), (0, 1))], C if not q.std else "cloth_wine", lambda p: legs(p, .897, .34, .6))
        soiled(b, b.pieces[-1], lambda p: (min(1, max(0, (.897 - p.z) / (L * .62))), 0))
    # hip plates, hang on the thighs
    for s in sides(b):
        ctx = loose(b, 4) if s == "L" and not q.cmd else b.expose(1.0)
        with ctx, b.bone(f"thigh.{s}"), b.at(TH):
            an = q.n((28, 58, 88, 120), (28, 74, 120))
            f = lambda a, z, r_: V((math.sin(math.radians(a)) * r_, -math.cos(math.radians(a)) * r_, z))
            g = 1.10 if q.heavy else 1.0
            rows = [[f(a, .030, .088 * g) for a in an], [f(a, -.060, .108 * g) for a in an], [f(a, -.150 - .022 * math.sin(math.radians((a - 28) * 1.95)), .122 * g) for a in an]]
            sheet(b, rows, q.a if s == "L" else q.c, (0, 0, -.06), t=.012, rim=q.n(.012, 0), rmat=q.rim, rsides="B", walls=q.n("B", ""), back="dark" if not lo else None)
            rivets(b, q, [facing(f(a, -.022, .100 * g), f(a, 0, 1)) for a in (44, 104)], .008, "brass")


def pouch(b, q, m, w, h, d):
    with b.at(m):
        box = lambda s, z: [V((-w / 2 * s, -h / 2 * s, z)), V((w / 2 * s, -h / 2 * s, z)), V((w / 2 * s, h / 2, z)), V((-w / 2 * s, h / 2, z))]
        solid(b, [box(1, 0), box(.90, d)], "harness", caps=(False, True), bright=(0,), smooth=10)
        if not q.lo:
            x = w * .53
            sheet(b, [[(-x, h * .53, 0), (x, h * .53, 0)], [(-x, h * .53, d + .005), (x, h * .53, d + .005)], [(-x * .8, -h * .10, d + .009), (x * .8, -h * .10, d + .009)]], "harness", (0, 0, 0), walls="BLR", t=.006, smooth=20)
            stud(b, T(0, -h * .02, d + .008), .009, "brass", n=5)


# ------------------------------------------------------------------ shoulders, arms, hands
def lame(b, q, r, z0, z1, a0, a1, cols, mat, bow=.030, flare=1.05, out=.0, rim=.014, t=.014, walls="B", tip=0.0):
    """Hanging shoulder strip: r = (outwards, fore and aft)."""
    rows = []
    for v in (0, 1):
        row = []
        for i in range(cols + 1):
            a = lerp(a0, a1, i / cols)
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            f = lerp(1, flare, v)
            row.append((c * r[0] * f + out, s * r[1] * f, lerp(z0, z1, v) + bow * (abs(a) / 100) ** 2 - tip * v * max(0, 1 - abs(a) / 45)))
        rows.append(row)
    return sheet(b, rows, mat, (0, 0, (z0 + z1) / 2), t=t, rim=rim if not q.lo or q.rim else 0, rmat=q.rim, walls="" if q.lo else walls)


def pauldron(b, q, big, s="L"):
    """Domed shoulder of rolled plates. big: three layers and a guard that stands up beside the neck."""
    lo = q.lo
    R_ = (.188, .172, .128) if big else (.150, .136, .104)
    if q.heavy:
        R_ = (.200, .182, .135)
    n = q.n(8 if big else 7, 5)
    main, second = (q.a, q.c) if big else (q.c, q.a)

    def dome(a, e):
        a, e = math.radians(a), math.radians(e)
        x = R_[0] * math.sin(e) * math.cos(a)
        return V((x if x > 0 else x * .62, R_[1] * math.sin(e) * math.sin(a), R_[2] * math.cos(e) + .020))
    with b.at(PJ):
        rows = [[dome(lerp(-180, 180, i / n), e)  for i in range(n + 1)] for e in q.n((0, 34, 58, 78), (0, 48, 80))]
        sheet(b, rows, main, (0, 0, 0), t=.014, rim=q.n(.013, .015), rmat=q.gilt, walls=q.n("B", ""), smooth=50)
        # black lining, closes the view from below and from the neck
        b.add([dome(lerp(-180, 180, i / 6), 84) * .93 for i in range(7)] + [V((-.03, 0, .10))], [[i, i + 1, 7] for i in range(6)] + [[6, 0, 7]], "rubber", smooth=5)
        lame(b, q, (R_[0] * .965, R_[1] * .965), .022, -.052, -104, 104, n, second, rim=.012)
        if big or q.heavy:
            (lame if not lo else lambda *a, **k: None)(b, q, (R_[0] * .955, R_[1] * .95), -.040, -.112, -96, 96, q.n(7, 4), main, rim=.012, tip=.018)
        if not lo:
            rivets(b, q, [facing(dome(a, 69), dome(a, 69) - V((0, 0, .0))) for a in (-64, 0, 64)], .0110 if big else .0075, "brass")
        if not lo:                     # buckled straps from the breastplate and the back over the dome
            m = PJ.inverted() @ CH
            for c, e in ((q.C(42, .350, .024), 1),):
                pts = [m @ c, dome(-118, 72) * 1.06, dome(-84, 50) * 1.055, dome(-58, 36) * 1.055]
                pc = bar(b, pts, lambda i, pts=pts: pts[i] if i else pts[1] + V((0, -.1 * e, 0)), .040, .010, "harness", ends=True)
                x0, x1 = pts[0].x, pts[2].x
                weigh(b, pc, lambda p, x0=x0, x1=x1: (lambda t: {"spine_upper": 1 - t, f"shoulder.{s}": t})(min(1, max(0, (p.x - x0) / (x1 - x0)))))
                slab(b, facing(pts[2], pts[2], up=pts[3] - pts[1]), .056, .036, .008, "brass")
        if big and not q.heavy and not lo:        # guard against blows to the neck
            with loose(b, 5) if q.std else b.expose(1.0):
                ys = q.n((-.115, -.060, .0, .060, .110), (-.115, 0, .110))
                rows = [[(-.052 - .014 * (1 - (y / .12) ** 2), y, .118 + h * (.062 - .034 * abs(y) / .115)) for y in ys] for h in (1, 0)]
                rows[1] = [(x + .030, y, .102 - .30 * y * y / .12) for x, y, _ in rows[1]]
                sheet(b, rows, main, (-.3, 0, .1), t=.018, rim=q.n(.011, .011 if q.rim else 0), rmat=q.rim, rsides="T", walls=q.n("TLR", ""), back="dark")


def shoulder_joint(b, q, s):
    """Iron socket in the side of the chest and a mail sleeve from there to the middle of the upper arm."""
    k = 1.08 if q.heavy else 1.0
    p = [CH @ V((.130, .0, .262)), CH @ V((.235, .0, .290)), UA @ V((0, 0, -.045)), UA @ V((0, 0, -.120)), UA @ V((0, 0, -.185))]
    with b.bone("spine_upper"):
        if not q.lo:
            with b.at(aim(CH @ V((.168, .0, .268)), CH @ V((.30, 0, .300)))):
                solid(b, [oval(8, z, r * k, r * k) for z, r in ((.010, .140), (.044, .128))], "gun", bright=(0,))
        pc = pipe(b, p[1:] if not q.lo else [p[0], p[2], p[4]], [r * k for r in ((.122, .116, .098, .080) if not q.lo else (.120, .116, .080))], "mail", n=q.n(8, 5), smooth=70)
    a, d = p[0], p[3] - p[0]

    def w(x):
        t = min(1, max(0, (x - a).dot(d) / d.length_squared))
        return {"spine_upper": max(0, 1 - 2.2 * t), f"shoulder.{s}": max(0, 1 - abs(2.2 * t - 1)), f"upper_arm.{s}": min(1, max(0, 2.2 * t - 1))}
    weigh(b, pc, w)


def arm(b, q, s, bare=False):
    lo = q.lo
    k = 1.10 if q.heavy else 1.0
    arc = lambda a, z, r: V((math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r, z))
    with b.bone(f"upper_arm.{s}"), b.at(UA):
        stick(b, (0, 0, -.10), (0, 0, -UL + .045), .056 * k, "dark", n=q.n(7, 4), r2=.048 * k)
        if not lo and bare:
            for y in (-.056, .056):    # push rods of the black frame
                stick(b, (.016, y * .9, -.13), (.006, y, -UL + .03), .012, "old_plate", n=4)
        if not bare:
            an = q.n((15, 52, 90, 128, 165), (15, 90, 165))
            sheet(b, [[arc(a, z, r * k) for a in an] for z, r in ((-.105, .070), (-.262, .064))], q.c, (0, 0, -.18), t=.012, rim=q.n(.012, 0), walls=q.n("B", ""))
        else:                          # lost plate: copper pressure line on the bare frame
            pipe(b, [V((.050, -.030, -.15)), V((.072, -.020, -.19)), V((.068, .010, -.24)), V((.040, .030, -.31))], .012, "copper", n=q.n(5, 3))
            strap(b, q.n(7, 4), -.190, .034, .069 * k)
    with b.bone(f"forearm.{s}"):
        if not lo:
            bellows(b, UA @ V((0, 0, -UL + .070)), EL + V((0, .006, 0)), FA @ V((0, 0, -.055)), .050 * k * AK, .056 * k * AK, 7, 2, (f"upper_arm.{s}", f"forearm.{s}"), deep=.008)
    with b.bone(f"forearm.{s}"), b.at(FA):
        n = q.n(9, 5)
        rows = [(-FL - .004, .040, .040), (-FL + .002, .060, .058), (-FL + .030, .059, .057), (-.215, .064, .062), (-.095, .081, .078), (-.048, .086, .080), (-.040, .066, .062)]
        rows = [(z, x * k, y * k) for z, x, y in (rows if not lo else [rows[1], rows[3], rows[4], rows[5]])]
        m = ["dark", q.rim or "steel", q.limb, q.limb, q.limb, "dark"] if not lo else [q.limb] * 3
        turned(b, rows, n, q.limb, mats=m, bright=(1, 4) if not lo else (), sup=2.3, caps=(not lo, lo))
        if not lo:
            strap(b, 9, -.152, .030, .0775 * k, .0750 * k, sup=2.3, dr=.0045)
            for a in (88,):            # splint
                bar(b, [arc(a, z, r * k) for z, r in ((-.285, .061), (-.190, .068), (-.075, .086))], lambda i, a=a: arc(a, 0, 1), .018, .010, q.c if q.rim is None else q.rim, ends=True)
        # elbow
        an = q.n((108, 144, 180, 216, 252), (108, 180, 252))
        rows = [[arc(a, .052 + (.020 if a == 180 else 0), .058 * k) for a in an], [arc(a, -.004, (.088 + .020 * (a == 180)) * k) for a in an], [arc(a, -.062 - (.018 if a == 180 else 0), .078 * k) for a in an]]
        sheet(b, rows, q.c, (0, 0, 0), t=.012, rim=q.n(.010, 0), rmat=q.rim, rsides="B", walls="")
    with b.bone(f"hand.{s}"), b.at(HF):
        fist(b, q)


def fist(b, q):
    """Heavy gauntlet closed around the Y axis at GRIP, back of the hand outwards."""
    k = 1.08 if q.heavy else 1.0
    if q.lo:
        solid(b, [oval(4, z, x, y, sup=4, off=.5) for z, x, y in ((.006, .044, .046), (-.060, .062, .078), (-.145, .050, .078))], "dark", caps=(False, True), smooth=20)
        return
    c = V((-.002, 0, -.097))
    path = [(.046, -.058), (.050, -.098), (.031, -.128), (-.006, -.134), (-.033, -.115), (-.031, -.088)]
    for i in range(4):
        y, w, f = -.0485 + .0323 * i, .0152, (1, 1.05, 1.02, .93)[i] * k
        rows = []
        for j, (x, z) in enumerate(path):
            d = (V((x, 0, z)) - c) * f
            p, e = c + d * (1.10 if j in (1, 2) else 1.0), c + d * .68
            rows.append([(e.x, y - w, e.z), (p.x, y, p.z), (e.x, y + w, e.z)])
        sheet(b, rows, "gun", c + V((0, y, 0)), walls="", smooth=15, bright=(1,))
    # back of the hand, palm, thumb
    ys = (-.064, -.022, .022, .062)
    rows = [[(x - (.014 if abs(y) > .05 else 0), y * s * k, z) for y in ys] for z, x, s in ((.006, .050, .84), (-.034, .053, .95), (-.072, .051 * k, 1.0))]
    sheet(b, rows, q.a, (0, 0, -.04), t=.014, rim=.009, rmat=q.rim, walls="BLR")
    solid(b, [oval(4, z, x, y, cx=.008, sup=4) for z, x, y in ((-.078, .034, .060), (-.03, .040, .060), (.012, .038, .042))], "dark", caps=(True, False), smooth=20)
    pipe(b, [V((-.014, -.046, -.030)), V((-.033, -.060, -.064)), V((-.037, -.054, -.100)), V((-.022, -.040, -.136))], [.018, .021, .019, .014], "gun", n=5, caps=(False, True), smooth=25)


# ------------------------------------------------------------------ legs
def leg(b, q, s):
    lo = q.lo
    k = 1.12 if q.heavy else 1.0
    arc = lambda a, z, r, kx=1.0: V((math.sin(math.radians(a)) * r * kx, -math.cos(math.radians(a)) * r, z))
    with b.bone(f"thigh.{s}"), b.at(TH):
        turned(b, [(-TL + .055, .046, .046), (-.235, .064 * k, .070 * k), (-.03, .072 * k, .080 * k), (.050, .050, .055)], q.n(6, 5), "dark", bright=(), caps=(False, True))
        an = q.n((-82, -42, 0, 42, 82), (-82, 0, 82))
        rows = [[arc(a, z + .012 * (a == 0) * sg, r * k + .010 * (a == 0)) for a in an] for z, r, sg in ((-.105, .090, 1), (-.235, .094, 0), (-.335, .083, -1))]
        sheet(b, rows, q.c, (0, 0, -.22), t=.013, rim=q.n(.013, 0), rmat=q.rim, walls=q.n("B", ""))
        if not lo:
            strap(b, 10, -.172, .034, .104 * k, .117 * k, .098 * k, off=0)
    with b.bone(f"shin.{s}"):
        if not lo:
            bellows(b, TH @ V((0, 0, -TL + .085)), KNEE + V((0, .012, 0)), SH_ @ V((0, 0, -.075)), .054 * k * LK, .056 * k * LK, 7, 2, (f"thigh.{s}", f"shin.{s}"), deep=.009)
    with b.bone(f"shin.{s}"), b.at(SH_):
        # knee plate
        an = q.n((-84, -46, 0, 46, 84), (-84, 0, 84))
        rows = [[arc(a, z + dz * (a == 0), (r + .022 * (a == 0) * (i == 1)) * k) for a in an] for i, (z, r, dz) in enumerate(((.078, .078, .022), (.002, .102, 0), (-.078, .082, -.024)))]
        sheet(b, rows, q.limb, (0, 0, 0), t=.014, rim=q.n(.012, 0), rmat=q.gilt, rsides="TB", walls="")
        if not lo:
            with b.at(T(.082 * k, .006, 0) @ R("Y", 90)):
                solid(b, [oval(6, z, r, r) for z, r in ((-.03, .042), (.012, .036))], "brass" if q.rim else "gun", bright=(0,), caps=(False, True))
        # greave with a calf and a worn lower border
        rows = [(-SL + .020, .060, .064, .060), (-SL + .026, .078, .088, .078), (-.160, .074, .078, .092), (-.050, .066, .068, .072)]
        rows = [(z, x * k, f * k, r * k) for z, x, f, r in (rows if not lo else rows[1:])]
        mid = (len(rows) - 1)
        turned(b, rows, q.n(10, 6), q.limb, off=0, mats=(["dark", q.limb, q.limb] if not lo else [q.limb] * mid), bright=() if not lo else (), sup=2.1, caps=(False, True), smooth=50)
        if not lo:
            strap(b, 10, -.208, .032, .0745 * k, .0785 * k, .0895 * k, off=0, dr=.003)
            if q.heavy or q.cmd:       # second plate on the shin
                an = (-52, 0, 52)
                sheet(b, [[arc(a, z, r * k + .016 * (a == 0)) for a in an] for z, r in ((-.100, .086), (-.240, .084), (-.330, .088))], q.c, (0, 0, -.2), rim=.011, rmat=q.rim, rsides="LRTB", walls="TLR", t=.012)
    with b.bone(f"foot.{s}"), b.at(FT):
        def sec(w, h, z=0.0 if lo else .016):
            return [(-w, z), (w, z), (w * .97, z + (h - z) * .55), (w * .55, h), (-w * .55, h), (-w * .97, z + (h - z) * .55)]
        rows = [(.082, sec(.046, .085)), (.030, sec(.066, .140)), (-.046, sec(.070, .110)), (-.108, sec(.075, .084)), (-.178, sec(.066, .055)), (-.212, sec(.040, .030))]
        if lo:
            rows = [rows[0], rows[1], rows[3], rows[5]]
        solid(b, [[V((x * k, y, z)) for x, z in p] for y, p in rows], q.c, mats=[q.c, q.c, q.limb, q.c, q.c] if not lo else None, bright=(3,), caps=(True, True), smooth=30)
        if not lo:                     # muddy sole
            o = [(-.052, .092), (-.082, -.02), (-.078, -.160), (-.042, -.222), (.042, -.222), (.078, -.160), (.082, -.02), (.052, .092)]
            solid(b, [[V((x * k, y, z)) for x, y in o] for z in (0, .024)], "harness", caps=(False, True), smooth=30)
        soot(b, (0, -.06, .0), .085, .55)
    if not lo:                         # leather ankle, closes the boot when the heel lifts
        p = [SH_ @ V((0, .008, -SL + .120)), SH_ @ V((0, .010, -SL + .030)), FT @ V((0, .012, .060))]
        with b.bone(f"shin.{s}"):
            pc = pipe(b, p, [.064 * k, .074 * k, .068 * k], "harness", n=6, smooth=70)
        weigh(b, pc, lambda x: (lambda t: {f"shin.{s}": 1 - t, f"foot.{s}": t})(min(1, max(0, (p[1].z + .02 - x.z) / .08))))


# ------------------------------------------------------------------ helmets (head frame)
def neck(b, q):
    if not q.lo and not q.std:
        with b.bone("head"):
            bellows(b, CH @ V((0, -.020, .300)), NECK, HD @ V((0, -.005, .065)), .098, .078, 8, 2, ("spine_upper", "head"), deep=.009)


def eyes(b, q, z, y, x0=.016, x1=.062, h=.0085, slant=.006, back=.030):
    """Two hot slits in the dark."""
    for s in (-1, 1):
        p = [V((s * x0, y, z - h * .8)), V((s * x1, y + back, z - h * .6 + slant)), V((s * x1, y + back, z + h + slant)), V((s * x0, y, z + h * .7))]
        b.add(p, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], q.glow)


def skull(b, q, z0=.0, z1=.165, r=.088, slit=(.100, .142)):
    """Black inner head; its slit glows with the fire in the neck."""
    n = 6
    turned(b, [(z0, r * .85, r, r), (slit[0], r, r * 1.10, r), (slit[1], r, r * 1.10, r), (z1, r, r * 1.05, r)], n, "rubber", mats=["rubber"] * 3, smooth=60)
    hs = [-62, -22, 22, 62]
    sheet(b, [[V((math.sin(math.radians(a)) * r * 1.02, -math.cos(math.radians(a)) * r * 1.13, z)) for a in hs] for z in (slit[1] - .006, slit[0] + .008)], "coal", (0, 0, .12), walls="")


def helm_kettle(b, q):
    """Wide-brimmed iron hat, notched and dented, over a beaked chin guard."""
    n = q.n(13, 8)
    with b.at(T(0, -.004, .030) @ R("X", 2) @ R("Y", 3)):
        rows = [(.146, .106, .112), (.116, .208, .222, .214), (.126, .212, .226, .218), (.152, .158, .166, .164), (.168, .122, .128, .130), (.190, .123, .129, .131), (.240, .112, .116, .120), (.284, .070, .074, .078), (.304, .020, .022, .024)]
        if q.lo:
            rows = [rows[1], rows[4], rows[6], rows[8]]
        dent = {2: V((.024, .030, .012)), 9: V((-.012, -.016, -.018)), 10: V((-.006, -.018, -.022))}

        def mod(j, i, p):
            if q.lo:
                return p
            if j in (1, 2, 3):
                return p + dent.get(i, V()) * (.5 if j == 3 else 1) + V((0, 0, .010 * math.sin(i * 2.4)))
            return p * (1 - (.06 if j in (6, 7) and i in (11, 12) else 0))
        turned(b, rows, n, q.a, mod=mod, mats=(["dark", "steel", q.a, q.a, "harness", q.a, q.a, q.a] if not q.lo else [q.a] * 3), bright=(1,), caps=(False, True), smooth=55)
        # comb over the crown
        pts = [(-.131, .192), (-.118, .246), (-.074, .292), (.0, .312), (.076, .294), (.122, .246), (.133, .192)]
        pts = pts if not q.lo else pts[::3]
        prof = [[V((-.013, y * .97, z - .004)), V((0, y * 1.09, z + .018)), V((.013, y * .97, z - .004))] for y, z in pts]
        sheet(b, prof, q.c, (0, 0, .15), walls="", bright=range(9), smooth=20)
        rivets(b, q, [facing(V((.1245 * math.sin(a), -.131 * math.cos(a), .179)), (math.sin(a), -math.cos(a), 0)) for a in (-1.9, -1.2, -.5, .5, 1.2, 1.9)], .008, "brass")
    skull(b, q, z1=.215, r=.092)
    eyes(b, q, .122, -.112)
    chin(b, q, .096)


def chin(b, q, top, point=.046):
    """Chin guard with a keel and breathing slots."""
    an = q.n((-86, -48, -20, 0, 20, 48, 86), (-86, 0, 86))
    f = lambda a, z, o: V((math.sin(math.radians(a)) * (.098 + o), -math.cos(math.radians(a)) * (.108 + o) - point * max(0, 1 - abs(a) / 40), z))
    rows = [[f(a, top + .020 * (abs(a) / 86) ** 2, 0) for a in an], [f(a, .050, .007) for a in an], [f(a, -.008 - .018 * (a == 0), -.006) for a in an]]
    sheet(b, rows, q.a, (0, 0, .05), t=.012, rim=q.n(.012, 0), rmat="steel", rsides="T", walls=q.n("TLR", ""))
    if not q.lo:
        for s in (-1, 1):
            for a in (30, 42, 54):
                p0, p1 = f(s * a, .070, .0105 - .00), f(s * a, .026, .0095)
                x = V((math.cos(math.radians(a)) * .004, math.sin(math.radians(a)) * .004 * s * s, 0))
                x = V((math.cos(math.radians(s * a)), math.sin(math.radians(s * a)), 0)) * .0042
                o = V((math.sin(math.radians(s * a)), -math.cos(math.radians(a)), 0)) * .004
                b.add([p0 - x + o, p1 - x + o, p1 + x + o, p0 + x + o], [[0, 1, 2, 3]], "rubber")


def helm_cone(b, q):
    """Tall riveted cone with spectacles and a mail curtain down to the shoulders."""
    lo = q.lo
    n = 12 if not lo else 6

    def ring(z, r, lift=0.0):
        pts = []
        for i in range(4):
            c = 45 + 90 * i
            for d, o in (((-9, lift), (9, lift), (45, 0)) if not lo else ((0, 0),)):
                a = math.radians(c + d)
                pts.append(V((math.sin(a) * (r + o), -math.cos(a) * (r + o) * 1.06, z)))
        if lo:
            pts = [V((math.sin(math.tau * (i + .5) / 6) * r, -math.cos(math.tau * (i + .5) / 6) * r * 1.06, z)) for i in range(6)]
        return pts
    with b.at(T(0, -.006, 0) @ R("X", 3)):
        if not lo:
            solid(b, [oval(12, z, r, r * 1.06) for z, r in ((.118, .108), (.120, .134), (.156, .132), (.160, .122))], "gun", bright=(0, 2), smooth=50)
        rows = [(.150, .122, .0), (.235, .102, .005), (.325, .064, .005), (.415, .022, .004), (.436, .012, .002)]
        rows = rows if not lo else [(.125, .134, 0), (.235, .102, 0), (.436, .012, 0)]
        solid(b, [ring(*r) for r in rows], q.a, cols=["brass", None, None] * 4 if not lo else None, smooth=40)
        with b.at(T(0, 0, .430)):
            solid(b, [oval(6, z, r, r) for z, r in ((-.005, .013), (.010, .024), (.030, .020), (.085, .002))][:: q.n(1, 3)], "brass", caps=(False, True))
        rivets(b, q, [facing(V((.135 * math.sin(a), -.142 * math.cos(a), .138)), (math.sin(a), -math.cos(a), 0)) for a in (-2.2, -1.4, -.75, .75, 1.4, 2.2)], .008, "steel")
        # spectacles and nose guard
        if not lo:
            for s in (-1, 1):
                pts = [V((s * (.040 + .030 * math.cos(t)), -.135 + .030 * max(0, .5 + .5 * math.cos(t)), .112 + .026 * math.sin(t))) for t in (i * math.pi / 3 for i in range(-4, 2))]
                bar(b, pts, lambda i: V((s * .25, -1, 0)), .011, .010, "steel")
            bar(b, [V((0, -.142, .150)), V((0, -.152, .100)), V((0, -.150, .055))], lambda i: V((0, -1, 0)), .024, .012, "steel", ends=True, bright=(0, 1))
    skull(b, q, slit=(.088, .136))
    eyes(b, q, .111, -.112)
    # mail curtain: hangs from the rim, lies on the shoulders, open only in front of the eyes
    n = q.n(14, 7)
    r = rng("mail")
    hem = [r.uniform(-.02, .02) + .016 * (-1) ** i for i in range(n)]

    def mod(j, i, p):
        fr = max(0, math.cos(math.atan2(p.x, -p.y)))
        if j == 0:
            p = p - V((0, 0, .052 * (fr > .55)))
        if j == len(rows) - 1:
            p = p + V((0, 0, hem[i] if not lo else 0))
        return p
    rows = [(.128, .122, .122), (.060, .126, .132, .136), (-.010, .168, .158, .172, 0, .012), (-.075, .238, .190, .222, 0, .030)]
    pc = turned(b, rows, n, "mail", mod=mod, smooth=60)
    weigh(b, pc, lambda p: {"head": min(1, max(0, (p.z + .085) / .12)), "spine_upper": 1 - min(1, max(0, (p.z + .085) / .12))})


def helm_barrel(b, q):
    """Closed barrel of riveted plate, deep in the gorget."""
    lo = q.lo
    with b.at(T(0, .004, .046)):
        rows = [(-.01, .120, .128, .120), (.066, .137, .150, .136), (.108, .139, .154, .138), (.109, .124, .136, .126), (.130, .124, .136, .126), (.131, .142, .158, .141), (.225, .134, .146, .134), (.243, .116, .126, .118), (.252, .050, .054, .052)]
        m = [q.a, q.a, "rubber", "rubber", "rubber", q.a, "gun", "old_plate"]
        if lo:
            rows, m = [rows[i] for i in (0, 2, 4, 6, 7)], [q.a, "rubber", q.a, q.a]
        turned(b, rows, q.n(12, 8), q.a, mats=m, bright=(6,) if not lo else (), caps=(False, True), sup=2.3, smooth=35)
        f = lambda a, z, o: V((math.sin(math.radians(a)) * (.1395 + o), -math.cos(math.radians(a)) * (.1535 + o), z))
        # brow band and nose bar: a T of worn steel
        an = q.n((-88, -44, 0, 44, 88), (-88, 0, 88))
        bar(b, [f(a, .150, .012) for a in an], lambda i: f(an[i], 0, 0), .034, .012, "brass" if not lo else "steel", bright=(0, 1))
        bar(b, [V((0, -.170, z)) for z in (.150, .070, .0)][:: q.n(1, 2)], lambda i: V((0, -1, 0)), .030, .020, "steel")
        hs = (-58, -20, 20, 58)
        sheet(b, [[f(a, z, -.012) for a in hs] for z in (.131, .108)], "coal", (0, 0, .12), walls="")
        rivets(b, q, [facing(f(a, .150, .012), f(a, 0, 0)) for a in (-72, -36, 36, 72)] + [facing(f(a, .212, .004), f(a, 0, 0)) for a in (-60, -22, 22, 60, 120, 180, 240)], .0095)
        if not lo:
            for a in (22, 31, 40):     # breathing holes on one side, a welded scar on the other
                for z in (.040, .070):
                    slab(b, facing(f(a, z, .002), f(a, 0, 0)), .009, .020, .002, "rubber", bright=False)
            bar(b, [f(a, z, .006) for a, z in ((-22, .088), (-36, .062), (-52, .050))], lambda i: f(-36, 0, 0), .012, .007, "copper", bright=(0, 1))


def helm_crest(b, q):
    """Commander: visored helmet with a brass comb and a tall horsehair crest."""
    lo = q.lo
    rows = [(.000, .104, .096, .176), (.050, .104, .104, .142), (.110, .110, .116, .126), (.150, .115, .124, .130), (.160, .112, .120, .128), (.215, .104, .110, .122), (.262, .076, .080, .094), (.290, .030, .032, .040)]
    rows = rows if not lo else [rows[i] for i in (0, 3, 5, 7)]
    turned(b, rows, q.n(14, 7), q.a, mats=[q.a, q.a, q.a, "brass", q.a, q.a, q.a] if not lo else [q.a] * 3, bright=(3,), caps=(False, True), smooth=55)
    f = lambda a, z, o, k: V((math.sin(math.radians(a)) * (.108 + o), -math.cos(math.radians(a)) * (.116 + o) - k * max(0, 1 - abs(a) / 52), z))
    # eye slot, then the beaked visor below it
    an = q.n((-74, -40, -16, 0, 16, 40, 74), (-74, 0, 74))
    sheet(b, [[f(a, z, .010, .020) for a in an] for z in (.144, .118)], "rubber", (0, 0, .12), walls="")
    eyes(b, q, .130, -.152, x0=.012, x1=.070, h=.0075, slant=.004, back=.042)
    sheet(b, [[f(a, .116 + .012 * (abs(a) / 74) ** 2, .014, .030) for a in an], [f(a, .062, .016, .070) for a in an], [f(a, -.004 - .014 * (a == 0), .004, .026) for a in an]],
          "gun", (0, 0, .07), t=.012, rim=.011, rmat="brass", rsides="TB", walls=q.n("TLR", ""))
    if not lo:
        for s in (-1, 1):
            for i in range(4):
                a = s * (16 + 11 * i)
                p0, p1 = f(a, .094, .017, .050), f(a, .046, .0165, .061)
                x = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * .0042
                b.add([p0 - x + V((0, -.002, 0)), p1 - x + V((0, -.002, 0)), p1 + x + V((0, -.002, 0)), p0 + x + V((0, -.002, 0))], [[0, 1, 2, 3]], "coal")
            with b.at(T(s * .112, .004, .128) @ R("Y", 90 * s)):
                solid(b, [oval(8, z, r, r) for z, r in ((-.01, .034), (.016, .034), (.022, .022))], "brass", bright=(1,), caps=(False, True))
    # crest: thick at the root, ragged at the end, sweeps down the back
    c = V((0, .006, .140))
    th = [62 - 9 * i for i in range(21)] if not lo else [62, 24, -12, -50, -92, -118]
    r = rng("crest")
    rows = []
    for i, a in enumerate(th):
        d = V((0, -math.sin(math.radians(a)), math.cos(math.radians(a))))
        t = (62 - a) / 180
        L = .225 + .165 * math.sin(math.pi * min(1, t * 1.25) ** .8) + .060 * t + (0 if lo else (0, .022, -.030, .012, .026, -.022, .016)[i % 7] * (.6 + .9 * t))
        back = V((0, .055, 0)) * t
        w = .024
        rows.append([c + d * .132 + V((-w * .8, 0, 0)), c + d * lerp(.132, L, .45) + V((-w * (1.35 + .28 * (-1) ** i), 0, 0)) + back * .4, c + d * L + back + V((r.uniform(-.008, .008), 0, 0)),
                     c + d * lerp(.132, L, .45) + V((w * (1.35 - .28 * (-1) ** i), 0, 0)) + back * .4, c + d * .132 + V((w * .8, 0, 0))])
    for cols in ((0, 1), (1, 2), (2, 3), (3, 4)) if not lo else ((0, 2), (2, 4)):  # dark at the root, red at the tips, every tuft a facet
        side = V((.5 if cols[0] > 1 else -.5, .05, .2))
        sheet(b, [[r_[i] for i in cols] for r_ in rows], "cloth_red" if 2 in cols else "cloth_wine", c + V((-side.x, side.y, side.z)), walls="", smooth=14 if not lo else 70)
    hold = [c + V((0, -math.sin(math.radians(a)), math.cos(math.radians(a)))) * .126 for a in q.n((64, 30, 0, -30, -60, -95, -120), (64, 0, -60, -120))]
    prof = [[p + V((-.030, 0, 0)) - (p - c) * .06, p + (p - c) * .20 + V((-.022, 0, 0)), p + (p - c) * .20 + V((.022, 0, 0)), p + V((.030, 0, 0)) - (p - c) * .06] for p in hold]
    sheet(b, prof, "brass", c, walls="", bright=range(9), smooth=30)


# ------------------------------------------------------------------ gear of single types
def bedroll(b, q):
    """Spearman: rolled blanket across the shoulders, strapped with leather."""
    with b.bone("spine_upper"), b.at(CH):
        c = V((0, .205, .375))
        r = .066
        n = q.n(10, 6)
        with b.at(T(*c) @ R("Y", 90) @ R("X", 4)):
            xs = q.n((-.225, -.215, -.09, .0, .10, .222, .232), (-.225, .228))
            solid(b, [oval(n, x, r * (1 + .07 * math.sin(i * 2.3)) * (.84 if i in (0, 6) else 1), r * (.84 if i in (0, 6) else 1), cx=.010 * math.sin(i * 1.3)) for i, x in enumerate(xs)], "canvas", caps=(True, True), smooth=50)
            for x in (-.135, .130):
                solid(b, [oval(n, x + z, k * r, k * r) for z, k in ((-.016, 1.02), (-.012, 1.11), (.012, 1.11), (.016, 1.02))][:: q.n(1, 3)] if not q.lo else [oval(n, x - .014, r * 1.1, r * 1.1), oval(n, x + .014, r * 1.1, r * 1.1)], "harness", bright=(0, 2))
        if not q.lo:
            for s in (-1, 1):          # shoulder straps
                bar(b, [V((s * .130, .165, .41)), V((s * .118, .06, .452)), V((s * .115, -.06, .440)), V((s * .120, -.145, .350)), V((s * .150, -.178, .240))], lambda i: V((0, (.4, .1, -.1, -.9, -1)[i], (1, 1, 1, .5, 0)[i])), .030, .009, "harness")


def horn(b, q):
    """Command horn on the right hip."""
    with b.bone("pelvis"), b.at(PV):
        ps = [V((-.215, -.135, -.075)), V((-.235, -.090, -.135)), V((-.238, -.020, -.165)), V((-.230, .055, -.155)), V((-.220, .115, -.110)), V((-.212, .145, -.055))]
        rr = [.050, .038, .030, .023, .016, .011]
        pipe(b, ps if not q.lo else ps[::2] + ps[-1:], rr if not q.lo else rr[::2] + rr[-1:], "bone", n=q.n(9, 4), caps=(False, True))
        if not q.lo:
            d = (ps[0] - ps[1]).normalized()
            with b.at(aim(ps[0] - d * .012, ps[0] + d)):
                solid(b, [oval(9, z, r, r) for z, r in ((-.01, .049), (.0, .056), (.022, .062), (.020, .048), (-.02, .036))], "brass", mats=["brass", "brass", "brass", "rubber"], bright=(1, 2), caps=(False, True))
            d = (ps[3] - ps[2]).normalized()
            with b.at(aim(ps[3], ps[3] + d)):
                solid(b, [oval(9, z, r, r) for z, r in ((-.014, .023), (-.010, .030), (.010, .028), (.014, .021))], "brass", bright=(1,))
            bar(b, [V((-.185, -.060, .020)), V((-.222, -.055, -.060)), V((-.262, -.040, -.140))], lambda i: V((-1, -.2, .2)), .016, .006, "harness")
            bar(b, [V((-.178, .085, .020)), V((-.215, .090, -.060)), V((-.245, .080, -.135))], lambda i: V((-1, .2, .2)), .016, .006, "harness")


def cape(b, q):
    """Half cape from the left shoulder down the back."""
    top = [(-.150, .165, 1.455), (-.060, .188, 1.495), (.060, .200, 1.515), (.180, .190, 1.515), (.300, .165, 1.495), (.400, .120, 1.455), (.462, .050, 1.400)]
    low = [(-.215, .400, .80), (-.100, .455, .66), (.035, .485, .57), (.180, .480, .53), (.330, .440, .56), (.470, .350, .62), (.570, .215, .74)]
    us = q.n([i / 12 for i in range(13)], [0, .25, .5, .75, 1])
    vs = q.n((0, .14, .34, .56, .78, 1), (0, .4, 1))
    r = rng("cape")
    teeth = [r.uniform(-.035, .035) + .022 * (-1) ** i for i in range(len(us))]

    def at(tab, u):
        x = u * (len(tab) - 1)
        i = min(int(x), len(tab) - 2)
        return V(tab[i]).lerp(V(tab[i + 1]), x - i)
    rows = []
    for v in vs:
        row = []
        for i, u in enumerate(us):
            p = at(top, u).lerp(at(low, u), v ** 1.0)
            p.y += .050 * math.sin(math.pi * v) * (1 - .5 * v)          # falls over the back, then hangs
            o = V((.25 * (u - .4), 1, 0)).normalized()
            p += o * (.016 + .030 * v) * math.sin(u * 15.5 + 1.2 * math.sin(u * 5)) * (v > 0)
            if v == 1 and not q.lo:
                p.z += teeth[i]
            row.append(p)
        rows.append(row)

    def w(p):
        v = min(1, max(0, (1.46 - p.z) / .84))
        t = min(1, max(0, v * 1.9 - .55))
        g = min(1, v * 2.2)
        return {"spine_upper": 1 - g, "cape_1": g * (1 - t), "cape_2": g * t}
    with b.bone("cape_1"):
        pc = cloth(b, rows, q.cloth, None, t=.006)
        weigh(b, pc, w)
        soiled(b, pc, lambda p: ((1.46 - p.z) / .92, 0))
    with b.bone("spine_upper"):            # fur-less collar: a heavy rolled seam and a brass clasp
        pipe(b, [V(p) + V((0, .006, .008)) for p in (top if not q.lo else top[::3])], [.018, .026, .030, .030, .028, .024, .016][:: q.n(1, 3)], "cloth_wine", n=q.n(6, 3), caps=(True, True))


def banner(b, q):
    """Pole on the back with crossbar and a torn swallow-tailed cloth."""
    lo = q.lo
    top = BANNER_TOP
    with b.bone("spine_upper"):
        foot = CH @ V((-.10, .225, .09))
        stick(b, foot, top + V((0, 0, .03)), .0165, "wood", n=q.n(7, 3))
        if not lo:
            for z in (.10, .30):
                p = CH @ V((-.10, .218, z))
                with b.at(aim(p + V((0, 0, -.022)), p + V((0, .004, .03)))):
                    solid(b, [oval(7, z_, r, r) for z_, r in ((0, .020), (.004, .032), (.040, .032), (.044, .020))], "brass", bright=(0, 2))
        with b.at(T(*(top + V((0, 0, .03))))):
            if not lo:
                solid(b, [oval(7, z, r, r) for z, r in ((-.075, .018), (-.060, .032), (-.045, .032), (-.030, .018))], "brass", bright=(1,))
            solid(b, [[V((w, 0, z)), V((0, w * .30, z)), V((-w, 0, z)), V((0, -w * .30, z))] for z, w in ((-.02, .016), (.030, .046), (.090, .034), (.200, .002))], "brass", bright=(1, 2), smooth=10)
        stick(b, top + V((-.285, 0, -.02)), top + V((.285, 0, -.02)), .013, "brass", n=q.n(6, 3))
        if not lo:
            for s in (-1, 1):
                with b.at(aim(top + V((s * .285, 0, -.02)), top + V((s * .4, 0, -.02)))):
                    solid(b, [oval(6, z, r, r) for z, r in ((-.02, .013), (.0, .027), (.024, .020), (.045, .002))], "brass")

    def P(u, v):
        x = (2 * u - 1) * .250 * (1 + .04 * v)
        z = top.z - .028 - v * (.66 + .15 * abs(2 * u - 1) ** 1.1)
        y = top.y - .030 - .018 * v + .022 * v * math.sin(u * 9.4 + .6)
        return V((top.x + x, y, z))
    us = q.n((0, .11, .25, .38, .5, .62, .75, .89, 1), (0, .5, 1))
    vs = q.n((0, .2, .42, .62, .82, 1), (0, .5, 1))
    r = rng("banner")
    bite = {(1, len(vs) - 1): .05, (2, len(vs) - 1): -.03, (6, len(vs) - 1): .07, (7, len(vs) - 1): -.02}
    with b.bone("banner_1"):
        rows = [[P(u, v) + V((0, 0, bite.get((i, j), 0) if not lo else 0)) for i, u in enumerate(us)] for j, v in enumerate(vs)]
        c = V((top.x, top.y + 1, top.z - .4))
        pcs = [sheet(b, rows, "cloth_red", c, rim=q.n(.022, 0), rmat="brass", rsides="LR", walls="", lip=.001, smooth=75)]
        pcs.append(sheet(b, [[p + V((0, .007, 0)) for p in w] for w in rows], "cloth_red", c - V((0, 2, 0)), rim=q.n(.022, 0), rmat="brass", rsides="LR", walls="", lip=.001, smooth=75))
        def flat(u, v):                # point on the cloth as it is meshed, folds are straight between its columns
            k = max(1, next((n for n, x in enumerate(us) if x >= u), len(us) - 1))
            return P(us[k - 1], v).lerp(P(us[k], v), (u - us[k - 1]) / (us[k] - us[k - 1]))
        for side in (-1, 1) if not lo else (-1,):
            k = len(b.pieces)
            forge_sign(b, .27, lambda x, y, side=side: (flat(.5 + x / .5, (.31 - y) / .70) + V((0, -.009 if side < 0 else .016, 0)), (0, side, 0)))
            pcs += b.pieces[k:]
        for pc in pcs[:2]:
            soiled(b, pc, lambda p: ((top.z - .05 - p.z) / .78, .5 + .5 * math.sin((p.x - top.x) / .5 * 9.4 + 5.3)))
        for pc in pcs:
            weigh(b, pc, lambda p: {"banner_1": 1 - min(1, max(0, (top.z - .19 - p.z) / .42)), "banner_2": min(1, max(0, (top.z - .19 - p.z) / .42))})


# ------------------------------------------------------------------ one soldier
def body(b, kind="std", lo=False):
    q = Q(kind, lo)
    chest(b, q)
    hips(b, q)
    neck(b, q)
    with b.bone("head"), b.at(HD):
        {"std": helm_kettle, "spear": helm_cone, "heavy": helm_barrel, "cmd": helm_crest}[kind](b, q)
    for s in sides(b):
        with b.bone(f"shoulder.{s}"):
            pauldron(b, q, q.cmd or q.heavy or (q.std and s == "R"), s)
        shoulder_joint(b, q, s)
        arm(b, q, s, bare=(q.std and s == "L") or (q.spear and s == "R"))
        leg(b, q, s)
    if q.spear:
        bedroll(b, q)
    if q.cmd:
        if not lo:
            horn(b, q)
        cape(b, q)
        banner(b, q)


# ------------------------------------------------------------------ weapons (origin = grip, +Z = length, -Y = front or up)
def grip(b, lo, z0, z1, r=.0235, pommel="old_plate"):
    solid(b, [oval(6 if not lo else 3, z, k, k * 1.15) for z, k in ((z0, r), ((z0 + z1) / 2, r * 1.12), (z1, r))][:: 1 if not lo else 2], "harness", smooth=60)
    with b.at(T(0, 0, z0)):
        solid(b, [oval(7 if not lo else 4, z, k, k) for z, k in ((.004, .014), (-.010, .027), (-.028, .026), (-.040, .012))][:: 1 if not lo else 3], pommel, bright=(1,), caps=(False, True))


def sword(b, lo=False):
    """Notched falchion: straight back, belly towards the point, hammered out of boiler plate."""
    st = [(.070, -.021, .022), (.200, -.022, .027), (.300, -.023, .032), (.314, -.023, .018), (.336, -.024, .034), (.470, -.026, .047), (.486, -.026, .033), (.512, -.027, .052), (.620, -.024, .064), (.700, -.008, .061), (.765, .020, .052), (.800, .046, .048)]
    if lo:
        st = [st[i] for i in (0, 5, 8, 11)]
    rings = []
    for z, s, e in st:
        m = e - .42 * (e - s)
        rings.append([V((-.0048, s, z)), V((.0048, s, z)), V((.0040, m, z)), V((0, e, z)), V((-.0040, m, z))])
    solid(b, rings, "gun", cols=["steel", "gun", "steel", "steel", "gun"], bcols=(0, 2, 3), caps=(True, True), smooth=8)
    if not lo:                         # S-shaped guard and knuckle bow
        solid(b, [[V((x * h, y, z + w * h)) for x, w in ((-.9, -1), (.9, -1), (.9, 1), (-.9, 1))] for y, z, h in ((-.092, .100, .008), (-.070, .084, .012), (-.028, .068, .014), (.028, .062, .014), (.072, .046, .012), (.088, .010, .009), (.078, -.050, .008), (.030, -.088, .008))], "old_plate", bcols=(1, 3), caps=(True, True), smooth=25)
    else:
        solid(b, [[V((x * .014, y, z + w * .014)) for x, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, z in ((-.09, .09), (.088, .05))], "old_plate", caps=(True, True))
    grip(b, lo, -.078, .060)


def longsword(b, lo=False):
    """Commander: long straight blade with a fuller, brass cross with flared ends."""
    st = [(.090, .034, .0062), (.45, .031, .0060), (.80, .026, .0052), (.95, .019, .0042), (1.060, .001, .001)]
    st = st if not lo else [st[0], st[2], st[4]]
    if lo:
        solid(b, [[V((0, -w, z)), V((t, 0, z)), V((0, w, z)), V((-t, 0, z))] for z, w, t in st], "steel", smooth=10)
    else:
        solid(b, [[V((0, -w, z)), V((t, -w * .42, z)), V((t * .35, 0, z)), V((t, w * .42, z)), V((0, w, z)), V((-t, w * .42, z)), V((-t * .35, 0, z)), V((-t, -w * .42, z))] for z, w, t in st], "steel",
              cols=["steel", "gun", "gun", "steel"] * 2, bcols=(0, 3, 4, 7), smooth=8)
    solid(b, [[V((x * h, y, z + w * h)) for x, w in ((-.8, -1), (.8, -1), (.8, 1), (-.8, 1))] for y, z, h in ((-.130, .104, .019), (-.108, .098, .011), (-.035, .084, .015), (0, .080, .024), (.035, .084, .015), (.108, .098, .011), (.130, .104, .019))[:: 1 if not lo else 6]], "brass",
          bcols=(1, 3), caps=(True, True), smooth=20)
    grip(b, lo, -.115, .066, pommel="brass")


def spear(b, lo=False):
    """Winged spear, 2.6 m, with a small oxblood pennant."""
    n = 6 if not lo else 3
    solid(b, [oval(n, z, r, r) for z, r in ((-.93, .018), (.1, .0200), (1.26, .0160))][:: 1 if not lo else 2], "wood", smooth=70)
    solid(b, [oval(n, z, r, r) for z, r in ((-1.03, .002), (-.95, .016), (-.88, .020), (-.875, .015))][:: 1 if not lo else 3], "old_plate", bright=(0,))
    if not lo:
        for z0, z1 in ((-.075, .075), (.42, .58)):
            solid(b, [oval(6, z, r, r) for z, r in ((z0, .0190), (z0 + .006, .0255), (z1 - .006, .0255), (z1, .0190))], "harness", bright=(0, 2))
        solid(b, [oval(6, z, r, r) for z, r in ((1.13, .0145), (1.14, .023), (1.20, .021), (1.255, .019), (1.30, .012))], "gun", bright=(0,))
    st = ((1.26, .014, .012), (1.315, .050, .011), (1.40, .045, .010), (1.54, .024, .007), (1.66, .001, .001))
    solid(b, [[V((0, -w, z)), V((t, 0, z)), V((0, w, z)), V((-t, 0, z))] for z, w, t in (st if not lo else st[::2])], "steel", bright=(1, 2, 3), smooth=10)
    for s in (-1, 1):                  # wings
        pts = ((.014, 1.205, .020), (.062, 1.205, .015), (.098, 1.232, .010), (.112, 1.280, .002))
        solid(b, [[V((-.006, s * y, z - h)), V((.006, s * y, z - h)), V((.006, s * y, z + h)), V((-.006, s * y, z + h))] for y, z, h in (pts if not lo else pts[::3])], "steel" if not lo else "gun", bcols=(0, 2), caps=(False, True), smooth=20)
    rows = [[(.0 + .010 * math.sin(3 * u + i), .016 + u * .150 * (1 - .15 * i), z + k * u) for u in ((0, .5, 1) if not lo else (0, 1))] for i, (z, k) in enumerate(((1.10, .03), (1.005, -.02), (.90, -.07)))]
    rows[1][-1] = V(rows[1][-1]) * 1 + V((0, -.070, 0))
    cloth(b, [[V(p) for p in r] for r in (rows if not lo else rows[::2])], "oxblood")


def forge_sign(b, size, project, mat="brass"):
    """Sign of the banner: a plain filled flame above an anvil. project(x, y) -> (point, normal)."""
    flame = ((.50, .05, .05, .05), (.40, -.04, .02, .07), (.30, -.11, .0, .11), (.19, -.16, .0, .15), (.09, -.14, .0, .14), (.02, -.06, .0, .07))
    shapes = [[[(x, y) for x in xs] for y, *xs in flame],
              [[(-.46, -.10), (-.28, -.06), (-.10, -.06), (.10, -.06), (.30, -.06)], [(-.46, -.13), (-.28, -.20), (-.10, -.24), (.10, -.24), (.30, -.20)]],
              [[(-.10, -.24), (.10, -.24)], [(-.10, -.39), (.10, -.39)]],
              [[(-.28, -.43), (-.10, -.39), (.10, -.39), (.28, -.43)], [(-.28, -.50), (-.10, -.50), (.10, -.50), (.28, -.50)]]]
    p, n = project(0, 0)
    for rows in shapes:
        pc = sheet(b, [[project(x * size, y * size)[0] for x, y in r] for r in rows], mat, V(p) - V(n), walls="")
        pc["dirt"] = [(.60, .42, .74)[i % 3] for i in range(len(pc["v"]))]


def emblem(b, size, depth, project):
    """The army sign (RUNE of lowpoly.py, flame above an anvil) on the kite shields: small, rubbed and sooty."""
    k = len(b.pieces)
    rune(b, size, depth, project=project, mat="brass", ridge=True)
    for i, pc in enumerate(b.pieces[k:]):
        pc["dirt"] = [(.34, .62, .46, .28)[(i + j) % 4] for j in range(len(pc["v"]))]


def shield_back(b, lo, k=1.0, y=-.045):
    """Leather sleeve around the forearm and a grip bar that runs through the closed left fist."""
    if lo:
        return
    m = M_SHIELD.inverted()
    with b.at(m @ FA):
        strap(b, 9, -.165, .050, .0835 * k, .0815 * k, sup=2.3, dr=.007)
    g, ax = m @ HF @ GRIP, ((m @ HF).to_3x3() @ V((0, 1, 0))).normalized()
    stick(b, g - ax * .098, g + ax * .098, .0245, "harness", n=6, caps=(True, True))
    c = m @ FA @ V((0, 0, -.165))
    for p in (g - ax * .088, g + ax * .088, c + V((.085, -.03, 0)), c + V((-.085, -.03, 0))):
        bar(b, [p, V((p.x, min(y, p.y - .01), p.z))], lambda i: V((0, 0, 1)), .026, .010, "gun", bright=())


def kiteshield(b, lo=False, cmd=False):
    """Battered kite shield: a corner torn off, claw marks, two arrows; the emblem small and worn."""
    k = .96 if cmd else 1.0
    trim, field = ("brass", "oxide") if cmd else ("brass", "gun")
    hw = lambda v: float(__import__("numpy").interp(v, [0, .16, .42, .68, .88, 1], [.206, .236, .224, .156, .070, .012])) * k

    def P(u, v):
        s = 2 * u - 1
        zt = .385 + .034 * (1 - abs(s)) + .012 * abs(s) ** 3
        if not cmd:                    # the lost corner
            zt -= .105 * max(0, -s - .30) / .70
        x = s * hw(v)
        return V((x, -.066 + .072 * (abs(x) / .236) ** 1.6 + .020 * abs(v - .4) - .006 * (abs(s) < .01), lerp(zt, -.520, v) * k))
    us, vs = ((0, .18, .5, .82, 1), (0, .2, .42, .64, .84, 1)) if not lo else ((0, .5, 1), (0, .42, .75, 1))
    rows = [[P(u, v) for u in us] for v in vs]
    sheet(b, rows, field, (0, .5, 0), t=.013, rim=.024 if not lo else .030, rmat=trim, rsides="LRTB", walls="" if lo else "LRTB", lip=.007, smooth=25)
    sheet(b, [[p + V((0, .013, 0)) for p in (r if not lo else (r[0], r[-1]))] for r in (rows[0], rows[2], rows[-2], rows[-1])[:4 if not lo else 2] + (() if not lo else (rows[-1],))], "wood", (0, -.5, 0), walls="")

    def on(x, z):
        v = min(1, max(0, (.405 * k - z) / (.925 * k)))
        return P(min(1, max(0, .5 + x / (2 * hw(v)))), v), V((x * .9, -1, 0)).normalized()
    if not lo:
        emblem(b, .25 * k, .005, lambda x, y: on(x, y + .030))
        rivets(b, Q(), [facing(P(u, v) + V((0, -.006, 0)), (0, -1, 0)) for u, v in ((.045, .10), (.955, .07), (.04, .44), (.96, .44), (.5, .035))], .010)
        if not cmd:
            for i, (x0, z0, x1, z1) in enumerate(((-.185, .215, -.010, .020), (-.150, .262, .045, .050), (-.090, .288, .085, .110))):     # claw marks
                n, rows = 4, []
                for j in range(n + 1):
                    t = j / n
                    p, nr = on(lerp(x0, x1, t) + .010 * math.sin(t * 3), lerp(z0, z1, t))
                    w = .0085 * math.sin(math.pi * (.10 + .84 * t)) + .0006
                    d = V((z0 - z1, 0, x1 - x0)).normalized()
                    rows.append([p + nr * .002 - d * w * 1.9, p + nr * .006 - d * w, p + nr * .0015, p + nr * .006 + d * w, p + nr * .002 + d * w * 1.9])
                for cols, m in (((0, 1), "steel"), ((1, 2, 3), "dark"), ((3, 4), "steel")):
                    sheet(b, [[r[c] for c in cols] for r in rows], m, (0, .5, 0), walls="", bright=range(4), smooth=10)
            with loose(b, 6):
                for x, z, d in ((.095, .175, V((.28, -1, .22))), (.060, -.135, V((.05, -1, .42)))):
                    p, _ = on(x, z)
                    arrow(b, p, d.normalized())
    elif not cmd:
        for x, z in ((-.09, .11), (-.04, .15)):
            p, nr = on(x, z)
            b.add([p + nr * .012 + V((-.075, 0, .085)), p + nr * .012 + V((.07, 0, -.085)), p + nr * .012 + V((.085, 0, -.07))], [[0, 1, 2]], "steel")
    shield_back(b, lo)


def arrow(b, p, d, L=.30):
    """Broken-off arrow: shaft and two crossed feathers."""
    stick(b, p - d * .02, p + d * L, .0042, "wood", n=3)
    with b.at(aim(p + d * (L - .085), p + d * L)):
        for a in (0, 90):
            with b.at(R("Z", a)):
                v = [V((-.019, 0, .0)), V((.019, 0, 0)), V((.021, 0, .075)), V((0, 0, .060)), V((-.021, 0, .075))]
                b.add(v + v, [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5]], "canvas")


def towershield(b, lo=False):
    """Wall of riveted boiler plate with a view slit, a bolted patch and spikes at the foot."""
    W = .335

    def P(s, z, o=0.0):
        """s -1..1 across, z height; o outwards."""
        y = -.118 + .128 * abs(s) ** 1.9
        n = V((.55 * s, -1, 0)).normalized()
        return V((W * s, y, z)) + n * o
    ss = (-1, -.66, -.33, 0, .33, .66, 1) if not lo else (-1, -.5, 0, .5, 1)
    top = lambda s: .655 - .085 * max(0, abs(s) - .55) / .45 - (.055 if s < -.9 else 0)
    foot = lambda s: -.600 + .070 * max(0, abs(s) - .5) / .5
    inn = (0, .6, 0)
    spans = [(top, lambda s: .235, .012, "old_plate"), (lambda s: .262, lambda s: -.190, .0, "dark"), (lambda s: -.165, foot, .010, "old_plate")]
    for i, (zt, zb, o, m) in enumerate(spans):
        sheet(b, [[P(s, lerp(zt(s), zb(s), v), o) for s in ss] for v in ((0, .5, 1) if not lo else (0, 1))], m, inn, t=.016, rim=.020 if not lo else 0, rsides={0: "TB", 1: "", 2: "TB"}[i] or "T", walls="" if lo else "BLRT", lip=.004, smooth=35)
    sheet(b, [[P(s, z(s), -.018) for s in ((-1, -.5, 0, .5, 1) if not lo else (-1, 0, 1))] for z in (top, lambda s: 0, foot)], "old_plate", (0, -.9, 0), walls="")
    for s in (-1, 1):                  # angle iron along both edges
        zs = (top(s) + .006, .05, foot(s) - .006) if not lo else (top(s), foot(s))
        bar(b, [P(s * .965, z, .016) for z in zs], lambda i: V((.55 * s, -1, 0)), .042, .030, "gun" if not lo else "steel", bright=(0, 1))
    for z in (.110, .020):             # two plain painted stripes, no sign
        sheet(b, [[P(s, z + h, .003) for s in ss[1:-1]] for h in (.024, -.024)], "oxide", inn, walls="")
        b.pieces[-1]["dirt"] = [(.75, .45, .62, .9)[i % 4] for i in range(len(b.pieces[-1]["v"]))]
    # view slit under a visor
    with b.at(T(0, -.130, .475)):
        if lo:
            b.add([V((-.12, -.004, -.014)), V((.12, -.004, -.014)), V((.12, -.004, .014)), V((-.12, -.004, .014))], [[0, 1, 2, 3]], "rubber")
        else:
            r = lambda x, z, y: [V((-x, y + .018 * (x / .15), -z)), V((x, y + .018 * (x / .15), -z)), V((x, y + .018 * (x / .15), z)), V((-x, y + .018 * (x / .15), z))]
            solid(b, [r(.160, .046, .030), r(.160, .046, -.022), r(.135, .020, -.022), r(.135, .020, -.004)], "gun", bright=(1,), smooth=10)
            b.add([V((-.136, .012, -.021)), V((.136, .012, -.021)), V((.136, .012, .021)), V((-.136, .012, .021))], [[0, 1, 2, 3]], "rubber")
            sheet(b, [[(-.165, -.006, .050), (.165, -.006, .050)], [(-.165, -.052, .020), (.165, -.052, .020)]], "gun", (0, .2, -.2), walls="BLR", back="dark", t=.007, smooth=10)
    if not lo:
        q = Q()
        nrm = lambda s: V((.9 * s, -1, 0))
        rivets(b, q, [facing(P(s, z, o + .002), nrm(s)) for z, o in ((.285, .014), (-.215, .012), (.600, .014)) for s in (-.80, -.48, -.16, .16, .48, .80)], .0125)
        rivets(b, q, [facing(P(s, z, .012), nrm(s)) for z in (-.520,) for s in (-.72, -.36, 0, .36, .72)], .0125)
        with b.at(facing(P(.42, .045, .003), nrm(.42), up=(.14, 0, 1))):      # patch over a hole
            slab(b, T(0, 0, 0), .165, .190, .010, "gun")
            rivets(b, q, [T(x, y, .008) for x in (-.060, .060) for y in (-.072, .072)], .010, "gun")
        for (s0, z0, s1, z1) in ((-.55, -.28, .10, -.46), (-.30, -.25, .22, -.40)):    # long scars
            pts = [(lerp(s0, s1, t), lerp(z0, z1, t)) for t in (0, .33, .66, 1)]
            sheet(b, [[P(s, z + w, .0135) for w in (.007 * k, -.007 * k)] for (s, z), k in zip(pts, (.2, 1, .9, .1))], "steel", inn, walls="", bright=range(4))
    for s in (-.66, 0, .66):           # spikes that dig into the ground
        p = P(s, foot(s) + .045, .020)
        solid(b, [[V((p.x + x * w, p.y + y * w * .55, p.z + z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((-.155, .002), (-.055, .030), (.050, .026))][:: 1 if not lo else 2], "gun", bright=(0,), caps=(False, True), smooth=10)
    soot(b, (.16, -.10, -.50), .22, .6)
    soot(b, (-.20, -.10, .62), .14, .6)
    shield_back(b, lo, 1.10, y=-.10)


# ------------------------------------------------------------------ crowd meshes
WEAPONS = {"sword": sword, "spear": spear, "kite": kiteshield, "tower": towershield, "cmdsword": longsword,
           "cmdkite": lambda b, lo=False: kiteshield(b, lo, True)}


def crowd(kind, weapon=None, shield_=None, lo=False):
    def fn(b):
        body(b, kind, lo)
        if weapon:
            with b.bone("socket_weapon_R"), b.at(M_WEAPON):
                WEAPONS[weapon](b, lo)
        if shield_:
            with b.bone("socket_shield_L"), b.at(M_SHIELD):
                WEAPONS[shield_](b, lo)
    fn.kind = kind
    return fn


def finish(ob, b, a):
    """Occlusion, soot around vents and chimneys, one material."""
    import numpy as np
    SH.bake_ao(ob, dist=a.ao, lift=.0024)
    me = ob.data
    n = len(me.loops)
    vi, co, col = np.empty(n, "i"), np.empty(len(me.vertices) * 3, "f"), np.empty(n * 4, "f")
    me.loops.foreach_get("vertex_index", vi)
    me.vertices.foreach_get("co", co)
    at = co.reshape(-1, 3)[vi]
    me.color_attributes["surf"].data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    for p, r, k in b.__dict__.get("soots", ()):
        d = np.linalg.norm(at - np.array(p[:], "f"), axis=1) / r
        col[:, 0] *= 1 - k * np.clip(1.25 - d * 1.25, 0, 1)
    dirt = np.concatenate([np.array(p.get("dirt") or [1.0] * len(p["v"]), "f") for p in b.pieces])
    col[:, 0] *= dirt[vi]
    me.color_attributes["surf"].data.foreach_set("color", col.ravel())
    SH.single_material(ob, a.material)


def made(fn, kind=None):
    """Like assets.make, plus the stance, soot and the blended weights of cloth and bellows (piece["w"])."""
    def go(name, rig):
        a = ASSETS[name]
        b = Build(name)
        fn(b)
        ob = b.to_object()
        finish(ob, b, a)
        if not rig:
            ob.vertex_groups.clear()
            return [ob]
        AS.skin(ob, replace(a, soft=None), rig, name)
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
        strike_pose(rig, ob, kind)
        return [ob]
    return go


# ------------------------------------------------------------------ stance: alive without any animation
# The mesh and its bind pose are the same symmetric figure for all types. The stance is only the pose in the node
# transforms of the file, so the engine shows it at once and a shared animation simply replaces it.
# hip: shift in metres; pelvis, lower, chest, head: degrees about X (forward), Y, Z (+ = to its left), child after parent;
# foot: shift x, y, yaw, heel lift; weapon: grip point, blade direction, edge direction, elbow direction;
# off: place of the left hand along the shaft (spear); shield: front, top, direction of the left upper arm.
STANCE = {
    "std": dict(hip=(0, -.05, -.030), pelvis=(3, 0, -12), lower=(2, 0, -8), chest=(-7, 5, -16), head=(-4, -4, 28),
                L=(.00, -.27, 4, 0), R=(-.03, .27, -20, 26), weapon=((-.82, -.06, 1.50), (-.16, .28, .92), (-.80, -.60, .05), (-.45, .80, -.55)),
                shield=((.16, -.97, .16), (-.10, .14, 1), (.62, -.50, -.62))),
    "spear": dict(hip=(0, -.02, -.035), pelvis=(2, 0, -16), lower=(2, 0, -8), chest=(-6, 0, -18), head=(-4, 0, 36),
                  L=(-.02, -.25, 2, 0), R=(-.05, .24, -34, 14), weapon=((-.44, -.06, 1.00), (.07, -.58, .81), (.85, -.45, -.30), (-.60, .75, .0)), off=.50),
    "heavy": dict(hip=(0, -.02, -.060), pelvis=(5, 0, -14), lower=(3, 0, -8), chest=(-5, 3, -12), head=(-5, 0, 26),
                  L=(.05, -.24, 10, 0), R=(-.07, .23, -28, 10), weapon=((-.56, -.14, 1.40), (.20, -.94, .10), (-.1, .1, 1), (-.7, .2, -.7)),
                  shield=((.10, -.99, .10), (-.04, .10, 1), (.55, -.62, -.56))),
    "cmd": dict(hip=(0, -.05, .000), pelvis=(-3, 0, -6), lower=(-3, 0, -4), chest=(-6, 4, -8), head=(0, 0, 16),
                L=(.00, -.28, 8, 0), R=(-.02, .24, -24, 24), weapon=((-.50, -.22, 1.80), (.04, -.60, .80), (.80, .35, .25), (-.85, -.05, -.5)),
                shield=((.42, -.90, .05), (.10, .06, 1), (.72, -.05, -.70))),
}


SIZE = {"std": 1.75, "spear": 1.74, "heavy": 1.88, "cmd": 1.98}       # height of the crown above the ground


def basis(a, c):
    a = V(a).normalized()
    c = V(c)
    c = (c - a * c.dot(a)).normalized()
    return Matrix((a, c, a.cross(c))).transposed()


def turn(a0, c0, a1, c1):
    """Rotation that brings direction a0 onto a1 and, as far as possible, c0 onto c1."""
    return basis(a1, c1) @ basis(a0, c0).transposed()


def moved(rot, p0, p1):
    return T(*p1) @ rot.to_4x4() @ T(*-V(p0))


def bent(a, t, l1, l2, pole):
    """Two-bone chain from a to t: joint, end, used share of the reach."""
    d = V(t) - V(a)
    L = min(d.length, .998 * (l1 + l2))
    d.normalize()
    pole = (V(pole) - d * V(pole).dot(d)).normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    return V(a) + d * x + pole * math.sqrt(max(0, l1 * l1 - x * x)), V(a) + d * L, (V(t) - V(a)).length / (l1 + l2)


def stance(kind):
    """Deformation of every bone (model space), and what the solver has to say about it."""
    st, B, D, say = STANCE[kind], SOLDIER_BONES, {}, []

    def about(parent, bone, e):
        h = V(B[bone][0])
        D[bone] = D[parent] @ T(*h) @ R("Z", e[2]) @ R("Y", e[1]) @ R("X", e[0]) @ T(*-h)
    D["root"] = Matrix.Identity(4)
    about("root", "pelvis", st["pelvis"])
    D["pelvis"] = T(*st["hip"]) @ D["pelvis"]
    about("pelvis", "spine_lower", st["lower"])
    about("spine_lower", "spine_upper", st["chest"])
    about("spine_upper", "head", st["head"])
    for s_, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        hip, knee, ank = m @ HIP, m @ KNEE, m @ ANK
        dx, dy, yaw, lift = st[s_]
        ball = m @ (FT @ V((0, -.222, 0)))
        ball.z = 0
        D[f"foot.{s_}"] = T(dx, dy, 0) @ T(*ball) @ R("Z", yaw) @ R("X", lift) @ T(*-ball)
        h1, a1 = D["pelvis"] @ hip, D[f"foot.{s_}"] @ ank
        fwd = R("Z", yaw * .6).to_3x3() @ (knee - (hip + ank) / 2)
        k1, a1, used = bent(h1, a1, TL, SL, fwd)
        say.append(f"leg.{s_} {used:.2f}")
        p0 = knee - (hip + ank) / 2
        D[f"thigh.{s_}"] = moved(turn(knee - hip, p0, k1 - h1, fwd), hip, h1)
        D[f"shin.{s_}"] = moved(turn(ank - knee, p0, a1 - k1, fwd), knee, k1)

        sw, el, wr, hf = m @ SW, m @ EL, m @ WR, m @ HF
        up = {"L": 0, "R": st.get("lift", 8)}[s_]
        about("spine_upper", f"shoulder.{s_}", (0, up, 0))
        s1 = D[f"shoulder.{s_}"] @ sw
        e0 = el - (sw + wr) / 2
        if s_ == "L" and "shield" in st:
            n, top, out = st["shield"]
            f = turn(SHIELD_N, (0, 0, 1), n, top)
            e1 = s1 + V(out).normalized() * UL
            D["forearm.L"] = moved(f, el, e1)
            D["upper_arm.L"] = moved(turn(el - sw, e0, e1 - s1, V((.6, .6, -.5))), sw, s1)
            D["hand.L"] = D["forearm.L"]
            say.append("shield at (%.2f %.2f %.2f)" % tuple(D["forearm.L"] @ V(B["socket_shield_L"][0])))
            continue
        g0, d0, k0 = hf @ GRIP, hf.to_3x3() @ V((0, -1, 0)), hf.to_3x3() @ V((0, 0, -1))
        g1, d1, edge, pole = (V(x) for x in st["weapon"])
        d1.normalize()
        if s_ == "L":
            g1, edge, pole = g1 + d1 * st["off"], V((-.9, -.1, .5)), V((.7, -.1, -.7))
        h = turn(d0, k0, d1, edge)
        e1, w1, used = bent(s1, g1 - h @ (g0 - wr), UL, FL, pole)
        D[f"hand.{s_}"] = moved(h, wr, w1)
        pole = e1 - (s1 + w1) / 2
        D[f"upper_arm.{s_}"] = moved(turn(el - sw, e0, e1 - s1, pole), sw, s1)
        D[f"forearm.{s_}"] = moved(turn(wr - el, e0, w1 - e1, pole), el, e1)
        say.append("arm.%s %.2f wrist %d deg" % (s_, used, math.degrees((h @ k0).angle(w1 - e1))))
    # cloth: hangs straight again and lags behind the step
    hang = D["spine_upper"].to_euler()
    about("spine_upper", "cape_1", (-math.degrees(hang.x) * .8 - 7, 0, 5))
    about("cape_1", "cape_2", (-9, 0, 4))
    about("pelvis", "tabard_1", (-6, 0, 6))
    about("tabard_1", "tabard_2", (-8, 0, 5))
    about("spine_upper", "banner_1", (-3, 0, 5))
    about("banner_1", "banner_2", (-7, 0, 6))
    for n, row in B.items():
        if n not in D:
            D[n] = D[row[2]]
    k = SIZE[kind] / (D["head"] @ HD @ V((0, 0, .29))).z         # size of the model list, measured standing like this
    say.append("scale %.3f" % k)
    return {n: S(k) @ d for n, d in D.items()}, say


def strike_pose(rig, ob, kind):
    """Puts the rig into its stance and checks that the feet stand on the ground."""
    import bpy
    import numpy as np
    D, say = stance(kind)
    for n in SOLDIER_BONES:
        rig.pose.bones[n].matrix = D[n] @ rig.data.bones[n].matrix_local
        bpy.context.view_layer.update()
    rig["stance"] = kind
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    co = np.empty(len(ev.vertices) * 3, "f")
    ev.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    print("STANCE", ob.name, "ground %.3f top %.2f x %.2f..%.2f y %.2f..%.2f |" % (co[:, 2].min(), co[:, 2].max(), co[:, 0].min(), co[:, 0].max(), co[:, 1].min(), co[:, 1].max()), ", ".join(say))


SOFT = {"cloth": ["tabard_1", "tabard_2"]}


def sk(fn, budget, h=None, **k):
    return Asset(build=fn, custom=made(fn, fn.kind), bones=SOLDIER_BONES, budget=budget, size=(None, None, h), ao=.24, soft=SOFT, **k)


def prop(name, budget, ao):
    def fn(b):
        WEAPONS[name](b)
    return Asset(build=fn, custom=made(fn), budget=budget, ao=ao)


ASSETS = {
    "mob_soldier": sk(crowd("std", "sword", "kite"), 4800, 1.8),
    "mob_spear": sk(crowd("spear", "spear"), 4800),
    "mob_shield": sk(crowd("heavy", "sword", "tower"), 6000),
    "mob_commander": sk(crowd("cmd", "cmdsword", "cmdkite"), 9600),
    "mob_soldier_lod1": sk(crowd("std", "sword", "kite", True), 1300, 1.8),
    "mob_spear_lod1": sk(crowd("spear", "spear", None, True), 1300),
    "mob_shield_lod1": sk(crowd("heavy", "sword", "tower", True), 1300),
    "mob_commander_lod1": sk(crowd("cmd", "cmdsword", "cmdkite", True), 1300),
    "mob_body": sk(crowd("std"), 4800, 1.8),
    "mob_body_heavy": sk(crowd("heavy"), 6000),
    "mob_body_commander": sk(crowd("cmd"), 9600),
    "mob_wpn_sword": prop("sword", 400, .10),
    "mob_wpn_spear": prop("spear", 400, .10),
    "mob_wpn_kiteshield": prop("kite", 700, .15),
    "mob_wpn_towershield": prop("tower", 900, .15),
    "mob_wpn_cmdsword": prop("cmdsword", 400, .10),
    "mob_wpn_cmdshield": prop("cmdkite", 600, .15),
}
