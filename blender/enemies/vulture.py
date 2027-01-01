"""Catwalk turret (ENM-TURRET): a hunched iron vulture on its perch.

The idea: between two long barrels a bald iron head leans forward out of a frayed rope ruff, one ember slit for eyes and a
telescope as monocle. Behind it the hunched back of overlapping plates, two folded wings of feather plates as heat shields.

Base with four talons (root) bolted on the catwalk, toothed ring, turntable with yoke and drive pinion (turret), everything
that looks up and down (pitch): hull, head, wings, cartridge drum, both guns. The barrels slide back 0.16 m inside their cooling
jackets. Aims towards -Y at rest. Called by guns.py.
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, lerp, linspace
from gunkit import beam, burst, feather, gear, stud, torus, xturn, yturn
from hammer import chain as links, gouge, rng, scorch, torn
from lowpoly import rod, sides
from rigkit import Detail, turn_z
from soldiers import bar, cloth, facing, oval, pipe, sheet, slab, solid, soot, stick

TAU = math.tau
CT, CP, BX = .78, 1.46, .405      # slewing height, trunnion height, barrel offset (as in the first version)
FWD, UP = V((0, -1, 0)), V((0, 0, 1))
NECK, HEAD = V((0, -.235, CP + .205)), V((0, -.515, CP + .212))
DRUM = V((0, .10, CP - .285))
PIN = V((.235, .270, .655))       # drive pinion
HINGE = V((.235, .02, CP + .335))  # wing


def _recoil(s):
    return (V((s * BX, 0, CP)), V((s * BX, -.3, CP)), "pitch", UP)


BONES = {
    "root": (V((0, 0, 0)), V((0, 0, .3)), None, FWD),
    "turret": (V((0, 0, CT)), V((0, 0, CT + .3)), "root", FWD),
    "pinion": (PIN, PIN + V((0, 0, .1)), "turret", FWD),
    "pitch": (V((0, 0, CP)), V((0, -.3, CP)), "turret", UP),
    "head": (NECK, NECK + V((0, -.2, 0)), "pitch", UP),
    "drum": (DRUM, DRUM + V((.15, 0, 0)), "pitch", UP),
    "wing_L": (HINGE, HINGE + V((0, .3, 0)), "pitch", UP),
    "wing_R": (V((-HINGE.x, HINGE.y, HINGE.z)), V((-HINGE.x, HINGE.y + .3, HINGE.z)), "pitch", UP),
    "tail_chain": (V((0, .70, CP - .16)), V((0, .70, CP - .30)), "pitch", FWD),
    "recoil_L": _recoil(1), "recoil_R": _recoil(-1),
    "socket_muzzle_L": (V((BX, -1.15, CP)), V((BX, -1.3, CP)), "recoil_L", UP),
    "socket_muzzle_R": (V((-BX, -1.15, CP)), V((-BX, -1.3, CP)), "recoil_R", UP),
    "socket_eye": (HEAD + V((0, -.16, .02)), HEAD + V((0, -.30, .02)), "head", UP),
    "socket_smoke": (V((0, .22, CP + .58)), V((0, .26, CP + .72)), "pitch", FWD),
}


# ------------------------------------------------------------------ perch
def perch(b, q):
    """Floor plate with warning stripes, four talons that close on the plate, post, fixed toothed ring."""
    n = q.n(18, 10)
    with b.at(T()):
        ring = [oval(n, z, r, r) for z, r in ((0, .455), (.045, .455), (.058, .440))]
        solid(b, ring, "gun", bright=(1,), smooth=25)
        for z0, r0, r1, m in ((.058, .440, .365, None), (.058, .365, .16, "old_iron")):
            a, c = oval(n, z0, r0, r0), oval(n, z0 + .002, r1, r1, off=.5 if m else -.2)
            solid(b, [a, c], "gun", cols=[m or ("ochre" if (i // 2) % 2 else "old_iron") for i in range(n)], smooth=20)
        turn_z(b, [(.055, .215), (.085, .205), (.11, .130), (.52, .105), (.59, .205), (.722, .205)] if not q.lo else [(.055, .2), (.12, .112), (.52, .105), (.62, .2)], q.n(12, 6), "gun",
               mats=["scorched", "scorched", "gun", "gun", "brass"] if not q.lo else None, bright=(0, 4), smooth=35)
    gear(b, q, T(0, 0, .628), .262, .060, 16, "gun", .036)
    for i in range(4):                                   # talons: three in front, one behind
        a = (-52, 0, 52, 180)[i]
        with b.at(R("Z", a)):
            if q.lo:
                pipe(b, [(0, -.10, .22), (0, -.30, .15), (0, -.45, .10), (0, -.50, -.05)], [.045, .050, .035, .005], "scorched", n=4)
                continue
            solid(b, [[V((x * w, y + u * h * ny, z + u * h * nz)) for x, u in ((-1, -.6), (0, -1), (1, -.6), (1, .5), (0, 1), (-1, .5))] for y, z, w, h, ny, nz in
                      ((-.085, .235, .042, .050, -.3, 1), (-.185, .220, .046, .046, -.35, 1), (-.290, .160, .040, .040, -.4, 1))], "scorched", bcols=(3, 4), smooth=30)
            solid(b, [[V((x * w, y + u * h * ny, z + u * h * nz)) for x, u in ((-1, -.6), (0, -1), (1, -.6), (1, .5), (0, 1), (-1, .5))] for y, z, w, h, ny, nz in
                      ((-.275, .165, .050, .048, -.5, 1), (-.370, .135, .044, .042, -.6, 1), (-.440, .100, .036, .036, -1, .6))], "gun", bcols=(3, 4), smooth=30)
            pipe(b, [(0, -.425, .112), (0, -.492, .085), (0, -.515, .020), (0, -.485, -.050)], [.036, .034, .024, .003], "steel", n=5, smooth=70)
            with b.at(T(0, -.283, .165) @ R("Y", 90)):
                turn_z(b, [(-.056, .026), (.056, .026)], 5, "brass", caps=(True, True), smooth=40)
    if q.lo:
        return
    for i in range(6):                                   # bolts on the floor plate
        a = math.radians(60 * i + 26)
        stud(b, T(.325 * math.cos(a), .325 * math.sin(a), .058), .034, "steel", 6)
    for i in range(8):
        a = TAU * (i + .5) / 8
        stud(b, T(.172 * math.cos(a), .172 * math.sin(a), .078), .014, "steel", 4)
    # steam line up the post, wheel valve
    pipe(b, [(-.30, .20, .06), (-.30, .20, .13), (-.20, .14, .17), (-.115, .085, .26), (-.105, .075, .50), (-.13, .10, .58)], .024, "copper", n=6, smooth=70)
    torus(b, aim((-.155, .115, .36), (-.30, .22, .38)), .050, .010, 7, 3, "ochre")
    stick(b, (-.10, .07, .36), (-.16, .12, .36), .013, "brass", n=5)
    soot(b, (0, 0, .05), .30, .35)


# ------------------------------------------------------------------ yoke
def yoke(b, q):
    """Turntable and two arms like the thighs of a bird, drive with pinion and crank."""
    n = q.n(16, 9)
    solid(b, [oval(n, z, r, r, off=.5 + t * (not q.lo)) for z, r, t in ((.715, .255, 0), (.720, .285, 0), (.790, .285, 1))], "gun", mats=["gun", "ochre"], cols=None, smooth=25)
    b.pieces[-1]["mats"] = [b._mat("ochre" if (i // n) == 1 and i % 2 else ("gun" if (i // n) == 0 else "dark")) for i in range(len(b.pieces[-1]["f"]))]
    turn_z(b, [(.790, .285), (.812, .270), (.818, .002)], n, "scorched", bright=(0,), smooth=25)
    for s in sides(b):
        # arm: narrow at the foot, broad like a thigh, bearing on top
        rows = ((.80, .190, .070, .030), (.92, .205, .060, .026), (1.12, .262, .085, .028), (1.30, .285, .105, .030), (CP + .02, .290, .090, .030), (CP + .085, .290, .050, .026))
        if q.lo:
            rows = rows[::2] + rows[-1:]
        solid(b, [[V((x + dx * t, y * d + .01, z)) for dx, y in ((-1, -.8), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-1, .8))] for z, x, d, t in rows], "scorched", caps=(False, True), bcols=(1, 3), smooth=25)
        if q.lo:
            continue
        for i, (z, y, w, L) in enumerate(((1.335, -.042, .12, .23), (1.335, .055, .12, .22), (1.200, .005, .130, .27))):      # thigh feathers
            p = V((.316 - .030 * i * (i > 1) * .6, y, z))
            feather(b, q, aim(p, p + V((1, 0, .16)), up=(0, .12 if y > .03 else -.05, -1)), L, w, ("gun", "scorched", "gun")[i], crown=.016, bow=.02, t=.006, back=None)
        xturn(b, .0, CP, [(.318, .078), (.336, .078), (.336, .044), (.354, .036)], 9, "brass", mats=["brass", "gun", "brass"], bright=(0,), caps=(False, True), smooth=35)
    beam(b, (-.20, 0, .845), (.20, 0, .845), .15, .075, "scorched", ch=.014, caps=(False, False))
    if q.lo:
        return
    # motor of the slewing drive beside the left arm
    with b.at(T(PIN.x, PIN.y, 0)):
        turn_z(b, [(.738, .074), (.765, .078), (.775, .066), (.925, .066), (.935, .078), (.958, .074), (.985, .035)], 9, "gun", mats=["brass", "brass", "gun", "brass", "brass", "gun"], caps=(False, True), bright=(0, 4), smooth=35)
        for i in range(5):
            a = TAU * i / 5
            slab(b, facing((.066 * math.cos(a), .066 * math.sin(a), .85), (math.cos(a), math.sin(a), 0)), .020, .12, .010, "dark", bright=False)
        pipe(b, [(0, 0, .98), (-.01, .0, 1.06), (-.03, -.06, 1.12), (-.035, -.16, 1.10)], .016, "copper", n=5, smooth=70)
    beam(b, (.10, .12, .80), (PIN.x - .02, PIN.y - .02, .80), .10, .03, "gun", ch=0)
    # crank for the crew on the other side
    pipe(b, [(-.190, .06, .875), (-.355, .12, .875), (-.355, .12, .874), (-.365, .125, .755), (-.43, .155, .755)], [.016, .016, .018, .014, .019], "steel", n=5, smooth=50)
    stick(b, (-.40, .14, .755), (-.49, .185, .755), .020, "wood", n=6, caps=(True, True))


def pinion(b, q):
    if q.lo:
        return
    with b.bone("pinion"):
        gear(b, q, T(PIN.x, PIN.y, .632), .050, .052, 8, "brass", .024)
        stick(b, (PIN.x, PIN.y, .62), (PIN.x, PIN.y, .74), .018, "steel", n=6, caps=(True, False))


# ------------------------------------------------------------------ hull
SPINE = [(-.25, .195, .150, .150), (-.13, .185, .215, .230), (.04, .150, .245, .285), (.22, .100, .235, .255), (.40, .020, .195, .200), (.56, -.060, .140, .145), (.70, -.125, .085, .090)]   # y, z above the trunnion, half width, height


def arch(i, a, o=0.0, dy=0.0):
    """Point of the back: i along the spine (float), a in degrees from the crest."""
    k = min(int(i), len(SPINE) - 2)
    y, z, w, h = (lerp(p, e, i - k) for p, e in zip(SPINE[k], SPINE[k + 1]))
    t = math.radians(a)
    return V(((w + o) * math.sin(t) * (1 if abs(a) < 90 else 1 - .25 * (abs(a) - 90) / 60), y + dy, CP + z + (h + o) * math.cos(t) * (1 if abs(a) < 90 else .75)))


LAMES = ((0.0, 1.35, .020), (1.0, 2.45, .028), (2.05, 3.55, .024), (3.15, 4.65, .018), (4.25, 5.95, .010))


def hull(b, q, broken=False):
    """Hunched back: coal-lit core under five overlapping plates, two chimneys between the shoulder blades."""
    an = linspace(-112, 112, 9) if not q.lo else linspace(-100, 100, 5)
    core = [[arch(i, a, -.045) for a in linspace(-180, 140, 9 if not q.lo else 6)] for i in ((.1, 1, 2, 3, 4, 5, 5.9) if not q.lo else (.1, 2, 4, 5.9))]
    solid(b, core, "dark", mats=["dark", "dark", "coal", "coal", "coal", "dark"] if not q.lo else None, caps=(True, True), smooth=60)
    for k, (i0, i1, o) in enumerate(LAMES if not q.lo else ((0, 2.2, .01), (2, 4.1, .01), (3.9, 5.95, .0))):
        if broken and k == 2:
            continue
        rows = [[arch(lerp(i0, i1, v), a * (1 - .05 * k), o * (1 + .9 * v)) for a in an] for v in ((0, .5, 1) if not q.lo else (0, 1))]
        if not broken and k == 2 and not q.lo:                     # the dent
            rows[1][6] -= V((.030, 0, .045))
            rows[1][5] -= V((.008, 0, .022))
            rows[2][6] -= V((.012, 0, .020))
        if broken and k in (1, 3):
            rows = torn(rows, "B" if k == 1 else "T", .07, .17, (0, .15, 1), k)
        m = ("gun", "scorched", "gun", "gun", "scorched")[k]
        pc = sheet(b, rows, m, (0, rows[0][0].y, CP), t=.012, rim=.016 if not q.lo else 0, rmat="gun" if k != 1 else "brass", rsides="B", walls="B" if not q.lo else "", back="dark" if broken else None, lip=.004, smooth=45)
        if not q.lo:
            scorch(pc, k, .62, 1.0)
            for a in (-60, 60):
                p = arch(i0 + .28 + .1 * (k > 0), a, o * 1.3 + .002)
                stud(b, facing(p, p - V((0, p.y, CP + .05))), .015, "steel", 4)
    if broken:
        # blown open: bent ribs over the coals, the lost plate hangs at the side
        for i, a0, a1, lift in ((2.35, -100, 10, .05), (2.9, -95, -20, .10), (3.2, 30, 100, .03)):
            pts = [arch(i + .1 * j, lerp(a0, a1, j / 4), .0 + lift * (j / 4) ** 2 * (1 if a0 < 0 else -1)) for j in range(5)]
            pipe(b, pts, [.016, .015, .014, .012, .005], "steel", n=5)
        rows = [[arch(lerp(2.05, 3.5, v), a, .03 + .22 * ((a - 60) / 100) ** 2) + V((.05, .06, -.06)) for a in (60, 85, 110, 135)] for v in (0, .5, 1)]
        sheet(b, torn(rows, "B", .06, .05, (1, 0, 0), 9), "gun", (0, .2, CP), t=.012, walls="LRTB", back="dark", smooth=40)
        pipe(b, [arch(2.2, -20, -.06), arch(2.5, -15, .06), arch(2.9, -5, .16), arch(3.3, 12, .13)], [.018, .018, .017, .020], "rubber", n=5, caps=(False, True))
        soot(b, arch(2.8, 0, .0), .36, .75)
    for s in (1, -1):                                              # chimneys, one shorter
        i = 2.2 if s > 0 else 2.5
        p = arch(i, 26 * s, .0)
        e = p + V((.035 * s, .10, .215 if s > 0 else .150))
        if broken and s < 0:
            continue
        if q.lo:
            pipe(b, [p, e], [.035, .045], "gun", n=4, caps=(False, True))
            continue
        with b.at(aim(p, e)):
            L = (e - p).length
            turn_z(b, [(-.02, .058), (.036, .050), (.040, .034), (L - .05, .034), (L - .045, .048), (L, .050), (L, .036), (L - .06, .020)], 6, "gun", mats=["brass", "brass", "gun", "gun", "brass", "gun", "dark"], caps=(False, True), bright=(0, 4), smooth=40)
        soot(b, e, .17, .8)
        soot(b, p + V((0, .10, .0)), .14, .65)
    if q.lo:
        return
    for s in (1, -1):                                              # vents in the flanks, hose to the gun
        for k in range(3):
            p = arch(2.9 + .42 * k, 84 * s, .034 - .006 * k)
            slab(b, facing(p, (s, .25, .1)), .020, .085 - .012 * k, .003, "glow_gold", bright=False)
        pipe(b, [arch(1.2, 100 * s, -.02), arch(1.25, 112 * s, .05), V((s * (BX - .06), .10, CP + .10)), V((s * (BX - .03), .16, CP + .06))], .018, "copper" if s > 0 else "rubber", n=5, smooth=70)


def tail(b, q):
    """Counterweight: three cheese weights at the end of the spine, striped, a chain with the locking pin."""
    c = V((0, .735, CP - .125))
    for k, x in enumerate((-.085, 0, .085) if not q.lo else (0,)):
        w = .036 if not q.lo else .12
        xturn(b, c.y, c.z, [(x - w, .088), (x - w + .008, .100), (x + w - .008, .100), (x + w, .088)], q.n(11, 7), "gun", mats=["gun", "ochre" if k != 1 else "dark", "gun"], caps=(not q.lo and k == 0 or q.lo, True), bright=(0, 2), smooth=30)
    if q.lo:
        return
    xturn(b, c.y, c.z, [(-.150, .024), (.150, .024)], 5, "steel", caps=(True, True), smooth=30)
    beam(b, (-.05, .62, CP - .075), (-.05, .735, CP - .125), .016, .07, "gun", ch=0)
    beam(b, (.05, .62, CP - .075), (.05, .735, CP - .125), .016, .07, "gun", ch=0)
    with b.bone("tail_chain"):
        links(b, [(0, .745, CP - .215), (.015, .750, CP - .32), (.0, .745, CP - .43)], L=.074, w=.046, r=.0085, mat="steel", n=5, fine=4)
        torus(b, aim((0, .745, CP - .465), (1, .745, CP - .465)), .028, .008, 6, 3, "brass")


# ------------------------------------------------------------------ head
def ruff(b, q):
    """Frayed rope packing around the neck joint, pale and sooty: the collar of the vulture."""
    g = rng("ruff")
    c, d = NECK + V((0, -.020, .0)), (HEAD - NECK).normalized()
    m = aim(c, c + d)
    torus(b, m, .138, .058, q.n(12, 7), q.n(4, 3), "canvas", smooth=75)
    b.pieces[-1]["dirt"] = [g.uniform(.45, .95) for _ in b.pieces[-1]["v"]]
    with b.at(m):
        for ring, n in enumerate((16, 13) if not q.lo else (8,)):
            for i in range(n):
                a = TAU * (i + .5 * ring) / n + g.uniform(-.1, .1)
                o = V((math.cos(a), math.sin(a), 0))
                t = V((-o.y, o.x, 0))
                # bundles of rope ends, combed back over the shoulders, heavier below
                low = max(0, -(m.to_3x3() @ o).z)
                r0, L = (.165, .150) if ring == 0 else (.135, .125)
                L *= g.uniform(.62, 1.20) + .30 * low
                p = o * r0 + V((0, 0, .004 + .050 * ring))
                h = p + o * L * .34 + V((0, 0, -L * .34)) + t * g.uniform(-.02, .02)
                e = h + o * L * .12 + V((0, 0, -L * .62)) + t * g.uniform(-.05, .05) - V((0, 0, 0))
                w = g.uniform(.030, .046) if not q.lo else .08
                pc = sheet(b, [[p - t * w * .8, p + o * .018 + V((0, 0, .018)), p + t * w * .8], [h - t * w, h + o * .022, h + t * w * .9], [e - t * w * .55, e + o * .010, e + t * w * .5]] if not q.lo else
                           [[p - t * w, p + t * w], [e - t * w * .5, e + t * w * .5]], "canvas", V((0, 0, -.25)), walls="", smooth=60)
                pc["dirt"] = [g.uniform(.30, .75) for _ in range(3 if not q.lo else 2)] + [g.uniform(.6, 1.0) for _ in range(3 if not q.lo else 2)] + [g.uniform(.25, .6) for _ in range(40)]
                pc["dirt"] = pc["dirt"][:len(pc["v"])]
    with b.bone("head"):
        pipe(b, [NECK + d * -.02, NECK + d * .08, NECK + d * .13, NECK + d * .17, HEAD], [.105, .100, .084, .094, .085], "harness", n=q.n(9, 5), smooth=30)


def beak_and_glass(b, q):
    """Hooked beak and the telescope in front of the left eye, in the frame of the head. They heat up with the eye."""
    beak = [(-.120, .012, .046, .052), (-.190, .004, .040, .046), (-.262, -.016, .030, .038), (-.318, -.052, .019, .026), (-.338, -.100, .004, .006)]
    rings = [[V((x * w, y + (-.25 * u * h if i > 2 else 0), z + u * h)) for x, u in ((-1, -.45), (-.80, .35), (0, 1.0), (.80, .35), (1, -.45), (0, -.62))] for i, (y, z, w, h) in enumerate(beak)]
    solid(b, rings, "brass", mats=["brass", "brass", "steel", "steel"], caps=(False, True), bcols=(1, 2), smooth=35)
    if q.lo:
        return
    solid(b, [[V((x * w, y, z + u * h)) for x, u in ((-1, .5), (1, .5), (.6, -.6), (-.6, -.6))] for y, z, w, h in ((-.110, -.050, .034, .018), (-.190, -.056, .027, .015), (-.246, -.066, .010, .008))], "gun", caps=(False, True), smooth=25)
    for s in (-1, 1):
        solid(b, [[V((s * (.036 + .004 * i), -.172 + y * .016, .014 + z * .007)) for y, z in ((-1, 0), (0, 1), (1, 0), (0, -1))] for i in (0, 1)], "rubber", caps=(True, True), smooth=20)          # nostril
    # telescope in front of the left eye, clamped to the brow
    with b.at(T(.062, -.100, .030) @ R("X", 90)):
        turn_z(b, [(.045, .026), (.050, .041), (.066, .041), (.070, .034), (.112, .034), (.118, .043), (.130, .043), (.132, .033), (.112, .030)], 9, "brass", mats=["brass", "brass", "gun", "gun", "brass", "brass", "brass", "dark"], bright=(1, 5), smooth=40)
    beam(b, (.062, -.170, .066), (.062, -.150, .100), .030, .012, "gun", up=(0, 1, 0), ch=0)


def skull(b, q, glow=False):
    """Bald iron dome with a hooked beak. glow: slit and lens, a mesh of their own (the tell)."""
    with b.bone("head"), b.at(T(*HEAD)):
        slit = [(a, .112) for a in (linspace(-78, 78, 9) if not q.lo else linspace(-78, 78, 5))]

        def el(a, z, k=1.0):           # skull around the vertical axis: egg, 1.3 times as long as wide
            r = math.sqrt(max(0, 1 - (z / .135) ** 2)) * k
            t = math.radians(a)
            return V((.122 * r * math.sin(t), -.160 * r * math.cos(t), z))
        if glow:
            sheet(b, [[el(a, .046, .93) for a, _ in slit], [el(a, .008, .93) for a, _ in slit]], "glow_red", (0, 0, .03), walls="", smooth=80)
            if not q.lo:
                with b.at(T(.062, -.185, .030) @ R("X", 90)):
                    turn_z(b, [(.030, .030), (.040, .020), (.043, .002)], 9, "glow_gold", smooth=80)
            beak_and_glass(b, q)
            return
        n = q.n(16, 8)
        an = [360 * (i + .5) / n for i in range(n)]
        up = (.048, .078, .105, .124, .1349) if not q.lo else (.048, .100, .1349)
        solid(b, [[el(a, z) for a in an] for z in up], "gun", caps=(False, True), bright=(0,), smooth=60)          # dome
        scorch(b.pieces[-1], "dome", .7, 1.0)
        lo = (.006, -.030, -.070, -.100) if not q.lo else (.006, -.09)
        solid(b, [[el(a, z) * (1 if z > -.05 else .92) for a in an] for z in lo], "scorched", caps=(False, True), bright=(0,), smooth=60)
        solid(b, [[el(a, z, .88) for a in an] for z in (.050, .004)], "dark", smooth=60)                                # depth behind the slit
        # brow: a visor that frowns
        br = linspace(-88, 88, 9) if not q.lo else linspace(-80, 80, 5)
        sheet(b, [[el(a, .088, 1.02) for a in br], [el(a, .050, 1.06) + V((0, -.012 - .030 * math.cos(math.radians(a)), .012 * abs(a) / 88 - .006 * math.cos(math.radians(a * 2)))) for a in br]], "gun", (0, 0, .06), t=.010,
              rim=.012 if not q.lo else 0, rmat="brass", walls="B", back="dark", smooth=45)
        if q.lo:
            return
        for s in (-1, 1):
            stud(b, facing(el(s * 92, .03, 1.0), (s, 0, 0)), .026, "brass", 7)
            stud(b, facing(el(s * 130, -.02, 1.0), (s, .6, 0)), .013, "steel", 4)
        # crest: riveted seam over the dome
        bar(b, [el(0, .100, 1.0), V((0, -.045, .136)), V((0, .045, .136)), el(180, .100, 1.0)], lambda i: ((0, -1, .8), (0, -.2, 1), (0, .2, 1), (0, 1, .8))[i], .026, .007, "brass", bright=(0, 2))
        gouge(b, [el(-52, .070, 1.0), el(-40, .092, 1.0), el(-18, .112, 1.0)], el(-40, .09), .014, .004, "steel")


# ------------------------------------------------------------------ wings
def wing(b, q, s, broken=False):
    """Folded wing: shoulder cap over the breech, three layers of feather plates. Turns about its upper edge to let the heat out."""
    g = rng("wing", s)

    def place(y, z, x, deg, lean=.10):
        """Frame of a feather whose root lies at y, z (above the trunnion); deg = angle below the horizontal, backwards."""
        t = math.radians(deg)
        p = V((x, y, CP + z))
        d = V((-.060, math.cos(t), -math.sin(t)))
        n = V((1, .05, lean))
        return aim(p, p + n, up=d)
    with b.bone("wing_" + s):
        # layer, root y, z, x, angle, length, width
        prim = [(.02 + .030 * i, .270 - .068 * i, .518 - .005 * i, 6 + 9.5 * i, .86 - .085 * i, .125) for i in range(6)]
        sec = [(-.03 + .012 * i, .265 - .088 * i, .530, 15 + 15 * i, .50 - .040 * i, .135) for i in range(4)]
        cov = [(.045 + .006 * i, .205 - .085 * i, .546 - .004 * i, 20 + 17 * i, .29, .135) for i in range(3)]
        if q.lo:
            prim = [(*p[:5], .17) for p in prim[::2]]
            sec = [(*p[:5], .22) for p in sec[1::2]]
            cov = []
        for layer, rows in enumerate((prim, sec, cov)):
            for i, (y, z, x, deg, L, w) in enumerate(rows):
                if broken and (layer == 0 and i in (1, 2, 4) or layer == 1 and i in (1, 3)):
                    continue
                m = place(y, z, x, deg + g.uniform(-1.8, 1.8)) @ R("Y", g.uniform(-4, 4) + (g.uniform(-16, 12) if broken else 0)) @ (R("X", g.uniform(0, 9)) if broken else T())
                mat = ("gun", "scorched", "gun")[layer] if (layer + i) % 3 else "scorched"
                if s == "L" and layer == 0 and i == 2:
                    mat = "oxide"                            # feather from another machine
                if s == "R" and layer == 1 and i == 1:
                    mat = "copper"
                feather(b, q, m, L * g.uniform(.96, 1.04), w, mat, crown=.016, bow=.05, t=.007, back="dark", walls="LR" if layer == 0 else "", bright=(2,) if not q.lo else ())
        # shoulder cap: dome with a brass border, root of all feathers
        an = linspace(-72, 72, 6) if not q.lo else linspace(-70, 70, 4)
        rows = []
        for v in ((0, .30, .65, 1) if not q.lo else (0, .5, 1)):
            e = math.radians(lerp(18, 102, v))
            rows.append([V((.235 + .345 * math.sin(e) * (1 - .10 * abs(a / 72) ** 2), -.055 + .205 * math.sin(math.radians(a)) * (.62 + .38 * math.sin(e)), CP + .085 + .295 * math.cos(e) * (1 - .12 * (a / 72) ** 2))) for a in an])
        pc = sheet(b, rows, "gun" if s == "L" else "scorched", (.25, -.05, CP), t=.014, rim=.020 if not q.lo else 0, rmat="brass", rsides="BL", walls="BL" if not q.lo else "", back="dark", lip=.005, smooth=45)
        if q.lo:
            return
        if broken:                                           # bare arm of the wing between cap and feathers
            arm = [(.300, -.02, .345), (.440, .02, .285), (.500, .05, .215), (.505, .10, .070), (.500, .16, -.060)]
            pipe(b, [(x, y, CP + z) for x, y, z in arm], [.022, .022, .020, .018, .012], "steel", n=6, caps=(True, True), smooth=60)
            pipe(b, [(.500, .05, CP + .215), (.490, .25, CP + .190), (.480, .44, CP + .150)], [.016, .014, .004], "steel", n=5)
        scorch(pc, s, .7, 1.0)
        # spine of the wing: bar from the shoulder to the back, hinge
        bar(b, [(.290, -.17, CP + .345), (.318, -.04, CP + .385), (.350, .16, CP + .355), (.385, .36, CP + .275)], lambda i: V((.35, -.3 if i == 0 else 0, 1)), .060, .016, "gun", bright=(0, 1), ends=True)
        with b.at(aim((.250, -.08, CP + .352), (.250, .5, CP + .352))):
            turn_z(b, [(0, .026), (.22, .026)], 6, "brass", caps=(True, True), smooth=40)
        for y, x, z in ((-.04, .318, .384), (.16, .350, .354), (.33, .379, .286)):
            stud(b, facing((x, y, CP + z), (.3, 0, 1)), .016, "steel", 4)
        if s == "L":                                         # tally of kills in white paint, and the number of the post
            for i in range(5):
                a, c = V((.583, -.150 + .034 * i, CP + .150)), V((.588, -.160 + .034 * i, CP + .050))
                if i == 4:
                    a, c = V((.586, -.165, CP + .065)), V((.586, -.030, CP + .130))
                w = V((0, .006, 0)) if i < 4 else V((0, .0, .007))
                o = V((.006, 0, .002))
                b.add([a - w + o, c - w + o, c + w + o, a + w + o], [[0, 1, 2, 3]], "ivory2")
        else:
            for k, t in enumerate((0, .34, .68)):            # claw marks
                gouge(b, [V((.580 - .004 * k, -.19 + .05 * k, CP + .16)), V((.592, -.13 + .05 * k, CP + .10)), V((.586, -.09 + .05 * k, CP + .03))], (1, 0, .1), .018, .005, "steel")


def hood(b, q=None, broken=False):
    """Everything above the trunnion that can be blown open: back, neck, skull, wings."""
    q = q or Detail()
    with b.bone("pitch"):
        hull(b, q, broken)
        ruff(b, q)
        skull(b, q)
    with b.at(T()):
        if broken:                                           # the left wing is thrown open and hangs on its hinge
            with b.at(T(*HINGE) @ R("Y", -38) @ R("X", 12) @ T(*-HINGE)):
                wing(b, q, "L", True)
        else:
            wing(b, q, "L")
    with b.mirrored():
        wing(b, q, "R")


def eye(b, q=None):
    skull(b, q or Detail(), True)


# ------------------------------------------------------------------ guns
def cannon(b, q, s, broken=False):
    """Breech box and cooling jacket stay, barrel and flash cone slide back."""
    n = q.n(8, 5)
    with b.bone("pitch"):
        secs = ((.36, .050, .062), (.34, .062, .076), (-.06, .062, .076), (-.085, .052, .060)) if not q.lo else ((.36, .060, .074), (-.08, .060, .070))
        solid(b, [[V((BX + x * w, y, CP + z * h)) for x, z in ((-.72, -1), (.72, -1), (1, -.72), (1, .72), (.72, 1), (-.72, 1), (-1, .72), (-1, -.72))] for y, w, h in secs], "gun", bright=(0, 2), bcols=(1, 3, 5, 7), caps=(True, True), smooth=15)
        beam(b, (.30, .0, CP), (BX - .05, .0, CP), .09, .10, "scorched", up=(0, 0, 1), ch=0, caps=(False, False))
        if not q.lo:
            slab(b, facing((BX + .062, .17, CP + .012), (1, 0, 0)), .16, .060, .010, "steel")
            slab(b, facing((BX + .0725, .19, CP + .012), (1, 0, 0)), .09, .026, .002, "dark", bright=False)
            for y in (.04, .30):
                for z in (-.045, .050):
                    stud(b, facing((BX + .062, y, CP + z), (1, 0, 0)), .012, "brass", 4)
            for y in (.345,):                                # twin spade grips of a hand gun, the crew can fire it
                pipe(b, [(BX - .035, y, CP + .045), (BX - .035, y + .075, CP + .055), (BX - .035, y + .085, CP - .045), (BX - .035, y, CP - .045)], .011, "steel", n=4)
        jacket(b, q, n, broken)
    with b.bone("recoil_" + s):
        if broken:
            return
        muzzle(b, q, n)


def muzzle(b, q, n):
    rows = [(-.06, .031), (-.985, .029), (-.990, .046), (-1.035, .046), (-1.042, .036), (-1.145, .067), (-1.150, .058), (-1.05, .020)]
    mats = ["temper", "brass", "brass", "brass", "gun", "gun", "dark"]
    if q.lo:
        rows, mats = [(-.10, .032), (-1.02, .032), (-1.15, .064), (-1.05, .002)], ["temper", "gun", "rubber"]
    yturn(b, BX, CP, rows, n, "gun", mats=mats, bright=(2, 5) if not q.lo else (), caps=(False, not q.lo), smooth=45)
    soot(b, (BX, -1.13, CP), .15, .7)


def jacket(b, q, n, broken=False):
    """Cooling jacket as a cage of rings and slats; the hot barrel shows between them."""
    if q.lo:
        yturn(b, BX, CP, [(-.08, .060), (-.80, .056)], 5, "gun")
        return
    c = V((BX, 0, CP))
    for y, w, r in ((-.095, .030, .074), (-.43, .024, .070), (-.775, .030, .068)):
        if broken and y < -.4:
            continue
        yturn(b, BX, CP, [(y + w, r - .012), (y + w, r), (y - w, r), (y - w, r - .012)], n, "brass" if abs(y + .435) > .3 else "gun", mats=["gun", "brass" if y > -.2 or y < -.7 else "gun", "gun"], bright=(1,), smooth=35)
    for i in range(7):
        a = TAU * (i + .5) / 7
        o = V((math.sin(a), 0, math.cos(a)))
        if broken:
            pts = [c + o * .064 + V((0, -.08, 0)), c + o * .064 + V((0, -.32, 0)), c + o * (.085 + .03 * (i % 3)) + V((0, -.44, -.02)), c + o * (.11 + .05 * (i % 2)) + V((0, -.52 + .03 * (i % 3), -.03))]
            bar(b, pts, lambda k, o=o: o, .030, .007, "gun", bright=(0, 2), ends=True)
        else:
            bar(b, [c + o * .063 + V((0, -.08, 0)), c + o * .061 + V((0, -.79, 0))], lambda k, o=o: o, .030, .007, "gun", bright=(0, 2))
    if broken:
        return
    beam(b, (BX, -.30, CP + .075), (BX, -.34, CP + .118), .016, .020, "gun", up=(0, 1, 0), ch=0)                  # ring sight of the crew
    torus(b, aim((BX, -.335, CP + .142), (BX, -1, CP + .142)), .028, .006, 6, 3, "steel")


def gun_l(b, q=None):
    cannon(b, q or Detail(), "L")


def gun_r(b, q=None):
    with b.mirrored():
        cannon(b, q or Detail(), "R")
        if not (q and q.lo):                                 # rag around the jacket where the crew grabs it
            g = rng("wrap")
            with b.bone("pitch"):
                yturn(b, BX, CP, [(-.520, .066), (-.530, .079), (-.560, .070), (-.575, .080), (-.606, .078), (-.618, .066)], 9, "oxblood", smooth=60)
                p = V((BX - .02, -.57, CP - .070))
                cloth(b, [[p + V((x, .018 * math.sin(3 * x / .03) * v, -v * .17 + (g.uniform(-.03, .02) if v == 1 else 0))) for x in (-.035, 0, .035)] for v in (0, .5, 1)], "oxblood")


def gun_r_broken(b):
    """Jacket torn open, the barrel bent down in the middle and split."""
    q = Detail()
    with b.mirrored():
        cannon(b, q, "R", True)
        with b.bone("recoil_R"):
            pts = [(BX, -.02, CP), (BX, -.34, CP), (BX, -.48, CP - .020), (BX + .005, -.60, CP - .085), (BX + .012, -.70, CP - .190), (BX + .018, -.79, CP - .310)]
            pipe(b, pts, [.030, .030, .032, .033, .031, .030], "temper", n=9, smooth=60)
            d = (V(pts[-1]) - V(pts[-2])).normalized()
            e = V(pts[-1])
            with b.at(aim(e, e + d)):
                turn_z(b, [(-.05, .046), (.0, .046), (.01, .036)], 9, "brass", bright=(0,))
                burst(b, .034, .060, .13, 5, 4, "gun", "dark", curl=1.1, t=.006, rows=4)
                turn_z(b, [(-.02, .026), (.02, .002)], 7, "coal")
            with b.at(aim((BX, -.53, CP - .012), (BX + .1, -.60, CP + .30))):
                turn_z(b, [(.0, .034), (.012, .020), (.008, .002)], 7, "coal", smooth=60)                             # split on the outside of the bend
            soot(b, (BX, -.50, CP), .22, .7)
            # part of the jacket still hangs on the bent barrel
            p, t = V(pts[3]), (V(pts[4]) - V(pts[3])).normalized()
            with b.at(aim(p + t * .04, p + t)):
                turn_z(b, [(-.022, .056), (-.022, .068), (.022, .068), (.022, .056)], 10, "gun", mats=["gun", "brass", "gun"], bright=(1,))


# ------------------------------------------------------------------ ammunition
def drum(b, q):
    """Cartridge drum under the back: two discs and the cartridges between them, belts to both breeches."""
    with b.bone("drum"):
        x0 = .135
        for s in (-1, 1):
            xturn(b, DRUM.y, DRUM.z, [(s * x0, .050), (s * (x0 - .002), .164), (s * (x0 + .016), .166), (s * (x0 + .018), .138), (s * (x0 + .018), .045)][0 if not q.lo else 2:], q.n(14, 7), "gun",
                  mats=["dark", "brass", "gun", "scorched"] if not q.lo else None, bright=(1,), smooth=30)
        xturn(b, DRUM.y, DRUM.z, [(-.19, .050), (.19, .050)], q.n(7, 5), "brass", caps=(True, True), smooth=40)
        if q.lo:
            xturn(b, DRUM.y, DRUM.z, [(-x0, .15), (x0, .15)], 7, "brass")
            return
        for i in range(12):
            a = TAU * i / 12
            y, z = DRUM.y + .136 * math.cos(a), DRUM.z + .136 * math.sin(a)
            xturn(b, y, z, [(-x0, .026), (.045, .025), (x0 - .010, .004)], 5, "brass", mats=["brass", "copper"], smooth=75)
    with b.bone("pitch"):
        for s in sides(b):
            bar(b, [(.205, .10, CP - .06), (.205, .10, CP - .18), (.205, .10, CP - .31)], lambda i: V((1, 0, 0)), .060, .014, "gun", bright=(0,))
            xturn(b, DRUM.y, DRUM.z, [(.185, .040), (.220, .036)], 7, "brass", bright=(0,), caps=(False, True))
            line = bezier([(.170, .270, CP - .200), (.235, .345, CP - .095), (.335, .335, CP - .060), (BX - .020, .245, CP - .078)], 2)
            for p, e in zip(line, line[1:]):
                c = p.lerp(e, .5)
                t = (e - p).normalized()
                with b.at(aim(c - V((0, .060, 0)), c + V((0, .1, 0)), up=t)):
                    turn_z(b, [(0, .004), (.048, .022), (.125, .022)], 5, "brass", mats=["copper", "brass"], caps=(False, True), smooth=75)
            bar(b, [p + V((0, .015, 0)) for p in line], lambda i: (V(line[min(i + 1, len(line) - 1)]) - V(line[max(i - 1, 0)])).cross(V((0, -1, 0))), .034, .030, "gun", bright=(0,))


def body(b, q=None):
    q = q or Detail()
    with b.bone("root"):
        perch(b, q)
    with b.bone("turret"):
        yoke(b, q)
    pinion(b, q)
    drum(b, q)
    with b.bone("pitch"):
        tail(b, q)
    gun_l(b, q)


def far(b):
    q = Detail(True)
    body(b, q)
    gun_r(b, q)
    hood(b, q)
    eye(b, q)


PARTS = {"body": body, "hood": hood, "hood_broken": lambda b: hood(b, None, True), "eye": eye, "gun_r": gun_r, "gun_r_broken": gun_r_broken}
