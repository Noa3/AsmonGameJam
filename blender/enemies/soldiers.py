"""Iron soldiers, the crowd of Mission 1 to 3 (ENM-MOB, -SPEAR, -SHIELD, -CMDR).

Reference: art/concept/gameplay-combat.png. Hunched, broad boxy pauldrons, small domed helmet with a
brass comb, kite shield with a rune.

One bone table (SOLDIER_BONES) for every variant, so all of them play the same animations:

  root, pelvis, spine_lower, spine_upper, head
  shoulder / upper_arm / forearm / hand .L .R      pauldrons hang on shoulder
  thigh / shin / foot .L .R
  socket_weapon_R   grip of the right hand: bone Y = blade direction (+Z of the weapon model)
  socket_shield_L   outside of the left forearm: bone Y = up on the shield, bone Z = its front
  banner_1, banner_2   cloth on the back pole, only used by the commander

Crowd meshes (one mesh, one material): mob_soldier, mob_spear, mob_shield, mob_commander, each with a
<name>_lod1. Their weapon and shield hang on the socket bones, so scaling socket_shield_L to 0 hides
the shield at the moment a loose mob_wpn_* copy flies off.
Separate parts for heroes of the crowd: mob_body, mob_body_heavy, mob_body_commander and
mob_wpn_sword, mob_wpn_spear, mob_wpn_kiteshield, mob_wpn_towershield, mob_wpn_cmdsword,
mob_wpn_cmdshield. Origin of a weapon = grip, so it goes under a BoneAttachment3D on the socket without any offset.
"""
import math

from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, wrap
from aegis.mech import feather
from lowpoly import RUNE, along, block, box4, core, disc, limb, rod, rune, shell, sides, socket_matrix, strip, stud, worn

# ------------------------------------------------------------------ frames and bones
K = 1.055             # all parts are authored for 1.70 m and scaled to 1.80 m with the bones
LEAN = 20
PV = T(0, .01, .860) @ S(1.10) @ T(0, 0, -.90)                  # hips
WB = T(0, .01, .930) @ R("X", 8) @ S(1.10) @ T(0, 0, -.97)      # abdomen
CH = T(0, -.01, 1.015) @ R("X", LEAN) @ S(1.15) @ T(0, 0, -1.06)     # chest, authored upright in its own size
NECK = CH @ V((0, -.045, 1.450))
HD = T(*NECK) @ R("X", 6) @ S(1.02)
SJ = V((.318, 0, 1.425))                                        # shoulder joint in the chest frame
SW = CH @ SJ
UA = T(*SW) @ R("Y", -33) @ S(1.13)                             # upper arm hangs along -Z
UL, FL = .250, .240
FA = UA @ T(0, 0, -UL) @ R("X", -24)                            # forearm, bent a little forward
GRIP = V((0, 0, -FL - .075))                                    # grip centre in the forearm frame
HIP, KNEE, ANK = V((.132, .005, .845)), V((.208, -.060, .472)), V((.250, .035, .115))
TH, SH = limb(HIP, KNEE), limb(KNEE, ANK)
FT = T(ANK.x, ANK.y, 0) @ R("Z", 11) @ S(1.14)


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .2)), None, fwd),
        "pelvis": (V((0, .01, .855)), V((0, .01, .93)), "root", fwd),
        "spine_lower": (V((0, .01, .93)), V((0, -.01, 1.05)), "pelvis", fwd),
        "spine_upper": (V((0, -.01, 1.05)), NECK, "spine_lower", fwd),
        "head": (NECK, HD @ V((0, 0, .27)), "spine_upper", fwd)}
    left = {
        "shoulder": (CH @ V((.10, 0, 1.425)), SW, "spine_upper", fwd),
        "upper_arm": (SW, UA @ V((0, 0, -UL)), "shoulder", fwd),
        "forearm": (FA @ V((0, 0, 0)), FA @ V((0, 0, -FL)), "upper_arm", fwd),
        "hand": (FA @ V((0, 0, -FL)), FA @ V((0, 0, -FL - .12)), "forearm", fwd),
        "thigh": (HIP, KNEE, "pelvis", fwd),
        "shin": (KNEE, ANK, "thigh", fwd),
        "foot": (ANK, FT @ V((0, -.19, .03)), "shin", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    g = MIRROR @ FA @ GRIP
    d = (MIRROR @ FA).to_3x3()
    b["socket_weapon_R"] = (g, g + d @ V((0, -.16, 0)), "hand.R", up)
    q = FA @ V((.100, -.045, -.14)) + V((.72, -.69, 0)) * .045      # clear of the fist by 2 cm
    b["socket_shield_L"] = (q, q + R("Y", -12).to_3x3() @ V((0, .012, .16)), "forearm.L", V((.72, -.69, 0)))
    top = BANNER_TOP
    b["banner_1"] = (top, top + V((0, .01, -.38)), "spine_upper", fwd)
    b["banner_2"] = (top + V((0, .01, -.38)), top + V((0, .03, -.80)), "banner_1", fwd)
    return {n: (V(h) * K, V(t) * K, p, r) for n, (h, t, p, r) in b.items()}


BANNER_TOP = V((0, .245, 2.56))
SOLDIER_BONES = bone_table()
M_WEAPON = socket_matrix(SOLDIER_BONES, "socket_weapon_R")
M_SHIELD = socket_matrix(SOLDIER_BONES, "socket_shield_L")


# ------------------------------------------------------------------ helmets (head frame: origin at the neck)
def helm_surf(k=1.0):
    return body_surf([(0, .015, .066 * k, .092, .078), (1, .070, .092 * k, .122, .102), (2, .135, .101 * k, .124, .116),
                      (3, .195, .094 * k, .108, .112), (4, .242, .064 * k, .070, .080), (5, .268, .018, .018, .026)], n=2.4)


def helm_dome(b, glow="glow_red", trim="brass"):
    """Small round helmet with a broad brass comb, a dark slit and a beaked face guard."""
    H = helm_surf()
    n = 12
    a = [360 / n * (i + .5) for i in range(n)]

    def ring(s, off=0.0):
        return [H(x, s, off) for x in a]
    # skull with a brow rim, dark head inside, neck guard
    b.loft([ring(2.16, -.012), ring(2.14, .008), ring(2.40, .007), ring(3.1, .004), ring(4.1, .002), ring(4.85)], mat="iron", mats=["dark", trim, "iron", "iron", "iron"], caps=(False, True), smooth=35)
    b.loft([ring(.1, -.012), ring(2.2, -.016)], mat="rubber", caps=(False, False))
    b.plate(wrap(H, (62, 298), 2.24, [(0, .55), (.25, .12), (.5, -.1), (.75, .12), (1, .55)], .004), us=[0, .25, .5, .75, 1], vs=2, t=.01, mat="iron", bevel=0, back=False, walls="LRB", inlay=False)
    # face guard with a keel and a pointed chin
    b.plate(wrap(H, (-62, 62), [(0, 1.98), (.5, 1.60), (1, 1.98)], [(0, .85), (.28, .30), (.5, -.15), (.72, .30), (1, .85)],
                 lambda u, v: .009 + .030 * max(0, 1 - abs(u - .5) * 2.6)), us=[0, .28, .5, .72, 1], vs=3, t=.012, mat="iron", bevel=0, back=False, walls="TB", inlay=False, smooth=25)
    for s in (-1, 1):
        for i in range(2):        # breathing slits
            p, q = H(s * (19 + 14 * i), 1.12, .028 - .009 * i), H(s * (18 + 13 * i), .48, .025 - .008 * i)
            d = V((p.x, p.y, 0)).normalized() * .002
            x = V((-d.y, d.x, 0)).normalized() * .0045
            b.add([p - x + d, p + x + d, q + x + d, q - x + d], [[3, 2, 1, 0]], "rubber")
        # eyes: slanted slits behind the brow
        b.plate(wrap(H, (s * 10, s * 46), [(0, 2.00), (1, 2.22)], [(0, 1.78), (1, 1.98)], .000), us=3, vs=2, t=.004, mat=glow, bevel=0, back=False, flip=s < 0, walls="", inlay=False)
        disc(b, T(s * .094, .012, .128) @ R("Y", 90 * s), .028, .014, "gun", n=7, mats=[trim, "gun"])
    line = [H(0, q, .004) for q in (2.18, 3.0, 3.9, 4.6)] + [H(180, q, .004) for q in (4.5, 3.6, 2.4)]
    comb(b, [(p.z, p.y) for p in line], .021, .016, trim)


def comb(b, pts, w, h, mat="brass"):
    """Ridge strip over the helmet from the brow to the neck; pts are (z, y)."""
    P = [V((0, y, z)) for z, y in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = V((0, -t.z, t.y))
        n = n if n.dot(p - V((0, 0, .13))) > 0 else -n
        k = .55 if i in (0, len(P) - 1) else 1
        rings.append([p - V((w, 0, 0)) - n * .012, p + n * h * k - V((w * .45, 0, 0)), p + n * h * k + V((w * .45, 0, 0)), p + V((w, 0, 0)) - n * .012])
    pc = b.loft(rings, mat=mat, caps=(True, True), smooth=20)
    worn(pc, [q * 4 + 1 for q in range(len(P) - 1)])


def helm_bucket(b, glow="glow_red"):
    """Great helm of the tower-shield soldier: flat crown, cross-shaped brass front."""
    rows = [(.010, .080, .100, .085, .030), (.100, .108, .128, .112, .038), (.170, .112, .130, .118, .040), (.178, .100, .118, .108, .036),
            (.206, .100, .118, .108, .036), (.212, .114, .136, .120, .040), (.300, .104, .116, .110, .038), (.318, .086, .096, .092, .030)]
    block(b, rows, "iron", mats=["iron", "iron", "dark", "rubber", "iron", "iron", "iron"], ridge=.016, bright=(4, 6))
    for s in (-1, 1):
        b.add([V((s * .012, -.131, .182)), V((s * .066, -.117, .186)), V((s * .066, -.117, .203)), V((s * .012, -.131, .199))],
              [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], glow)
        disc(b, T(s * .110, .01, .192) @ R("Y", 90 * s), .034, .012, "gun", n=8, mats=["brass", "gun"])
        for z in (.055, .080, .105):
            with b.at(T(s * .050, -.115 - .22 * (z - .03), z) @ R("Z", 8 * s)):
                box4(b, [(0, .020, .004, .004), (.009, .020, .004, .004)], "rubber", caps=(True, True))
    b.loft([[V((-.014, -.146, .02)), V((.014, -.146, .02)), V((.014, -.100, .02)), V((-.014, -.100, .02))],
            [V((-.014, -.154, .212)), V((.014, -.154, .212)), V((.014, -.11, .212)), V((-.014, -.11, .212))],
            [V((-.014, -.134, .305)), V((.014, -.134, .305)), V((.014, -.10, .305)), V((-.014, -.10, .305))],
            [V((-.012, -.100, .336)), V((.012, -.100, .336)), V((.012, -.08, .320)), V((-.012, -.08, .320))],
            [V((-.012, .090, .334)), V((.012, .090, .334)), V((.012, .08, .318)), V((-.012, .08, .318))]], mat="brass", smooth=20)


def plume(b, k=1.0, n=7):
    """Red horsehair crest of the commander: a tall fan over the comb, visible from every side."""
    pts = [(.190, -.118), (.255, -.092), (.290, -.035), (.298, .030), (.278, .090), (.215, .135), (.130, .160)]
    tip = [(.255, -.190), (.385, -.165), (.480, -.060), (.505, .075), (.455, .215), (.330, .310), (.150, .330)]
    rows = []
    for (z0, y0), (z1, y1) in zip(pts, tip):
        rows.append((V((0, y0, z0)), V((0, y1, z1))))
    for s in (-1, 1):
        vs, fs = [], []
        for i, (p, q) in enumerate(rows):
            m = p.lerp(q, .55)
            vs += [p + V((s * .020, 0, 0)), m + V((s * .046, 0, 0)), q]
        for i in range(len(rows) - 1):
            for j in range(2):
                f = [i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3]
                fs.append(f if s < 0 else f[::-1])
        b.add(vs, fs, "cloth_red", smooth=60)
    # cut ends: tufts that break up the outline
    for i in range(len(rows) - 1):
        p0, q0 = rows[i]
        p1, q1 = rows[i + 1]
        a, c = q0.lerp(p0, .12), q1.lerp(p1, .12)
        t = (q0 + q1) / 2 + ((q0 + q1) / 2 - (p0 + p1) / 2) * .16
        w = V((.022, 0, 0))
        b.add([a, c, t, (a + c) / 2 + w, (a + c) / 2 - w], [[0, 3, 2], [3, 1, 2], [4, 0, 2], [1, 4, 2]], "cloth_red", smooth=60)


# ------------------------------------------------------------------ body
# The plain soldiers stand in hundreds: every part is counted. The commander (rich) gets real chamfers.
TRIM = {"std": "brass", "heavy": "brass", "cmd": "gold"}


def sh(b, kind, rows, trim=.014, lining=False, **k):
    """Shell with the border of the rank; the commander's plates are chamfered. lining: coarse back side."""
    k.setdefault("inlay", False)
    if kind == "cmd":
        k.update(bevel=.0035)
    at = shell(b, rows, tmat=TRIM[kind], trim=trim, **k)
    if lining:
        nu, nv = len(rows[0]), len(rows)
        back = [[at(i / (nu - 1), j / (nv - 1), -k["t"]).translation for i in range(nu)] for j in range(nv)]
        strip(b, back, "dark", flip=True)
    return at


def chest(b, kind):
    heavy, cmd, rich = kind == "heavy", kind == "cmd", kind != "std"
    glow = "glow_gold" if cmd else "glow_red"
    trim = TRIM[kind]
    with b.bone("spine_lower"), b.at(WB):
        block(b, [(.925, .140, .105, .10, .03), (.945, .153, .120, .110, .035), (1.000, .157, .124, .112, .035), (1.010, .138, .106, .10, .03), (1.026, .164, .128, .115, .035), (1.10, .158, .12, .11, .03)],
              mats=["rubber", "gun", "gun", "gun", "gun"], caps=(False, False), ridge=.012, bright=(2,))
    with b.bone("spine_upper"), b.at(CH):
        g = .030 if heavy else 0.0
        w = 1.08 if heavy else 1.0
        block(b, [(1.062, .140 * w, .110, .110, .035), (1.085, .172 * w, .142 + g, .128, .045), (1.25, .240 * w, .194 + g, .152, .06), (1.35, .262 * w, .200 + g, .165, .06),
                  (1.445, .245 * w, .162 + g * .6, .165, .06), (1.495, .17, .105, .135, .05)], "iron", mats=["dark", "iron", "iron", "iron", "iron"], ridge=.020, caps=(True, True))
        # upper chest plate with the V-shaped lower edge, the core sits in its middle
        rows = [[(-.150, -.118, 1.492), (-.07, -.128, 1.486), (0, -.140, 1.480), (.07, -.128, 1.486), (.150, -.118, 1.492)],
                [(-.160, -.196 - g, 1.425), (-.08, -.214 - g, 1.422), (0, -.230 - g, 1.420), (.08, -.214 - g, 1.422), (.160, -.196 - g, 1.425)],
                [(-.166, -.214 - g, 1.335), (-.075, -.236 - g, 1.300), (0, -.252 - g, 1.262), (.075, -.236 - g, 1.300), (.166, -.214 - g, 1.335)]]
        sh(b, kind, rows, .013, rise=.005, t=.03, sides="LRB" if rich else "B", walls="LRB", smooth=22)
        for s in sides(b):
            # yoke over the shoulder beside the neck: broad strap with bright borders, as in the picture
            yoke = [[(.126, .186, 1.34), (.216, .180, 1.34)], [(.122, .172, 1.475), (.228, .168, 1.462)], [(.120, .080, 1.540), (.240, .078, 1.520)], [(.120, -.105, 1.528), (.240, -.103, 1.510)],
                    [(.126, -.212 - g, 1.415), (.234, -.192 - g, 1.415)], [(.134, -.212 - g, 1.285), (.210, -.200 - g, 1.305)]]
            sh(b, kind, yoke, .016, rise=.007, t=.024, sides="LRB", smooth=24)
            if rich:
                for z in (1.345, 1.395):
                    stud(b, T(.172, -.206 - g, z) @ R("X", 90), .008, trim)
        # collar
        with b.at(T(0, -.02, 1.465) @ R("X", 14)):
            block(b, [(0, .155, .128, .128, .05), (.050, .138, .116, .122, .045), (.060, .130, .106, .114, .042), (.030, .112, .09, .10, .036)], mats=["iron", trim, "dark"], caps=(False, False),
                  bright=(1,))
        box4(b, [(1.42, .060, .085, .060), (1.52, .055, .09, .050)], "rubber", caps=(False, False))
        core(b, T(0, -.243 - g, 1.362) @ R("X", 84), .030 if cmd else .024, glow, trim, n=8, depth=.020)
        # back: boiler box with a grille and two exhaust stubs
        block(b, [(1.17, .095, .0, .195, .03), (1.20, .115, .0, .222, .035), (1.375, .115, .0, .235, .035), (1.425, .090, .0, .190, .03)], "gun", mats=["gun", "iron", "gun"], bright=(0, 2),
              caps=(False, True))
        for i in range(3):
            with b.at(T(0, .222 + .003 * i, 1.235 + i * .045)):
                box4(b, [(0, .070, .01, .012), (.020, .070, .01, .006)], "rubber", caps=(False, True))
                if i == 1:                # fire behind the middle slot
                    box4(b, [(.007, .052, .01, .0135), (.013, .052, .01, .0115)], glow, caps=(False, False))
        for s in (-1, 1):
            p = V((s * .078, .200, 1.385))
            with b.at(aim(p, p + V((s * .03, .10, .10)))):
                b.lathe([(.020, -.02), (.020, .058), (.028, .062), (.028, .086), (.016, .068)], segs=6, mats=["dark", trim, trim, "rubber"], caps=(False, True))


def hips(b, kind):
    heavy, cmd, rich = kind == "heavy", kind == "cmd", kind != "std"
    trim = TRIM[kind]
    with b.bone("pelvis"), b.at(PV):
        block(b, [(.775, .050, .060, .065, .02), (.850, .120, .100, .105, .035), (.920, .170, .128, .122, .04), (.930, .176, .134, .128, .042), (.978, .176, .134, .128, .042)],
              mats=["dark", "dark", "gun", "leather"], caps=(True, True))
        with b.at(T(0, -.130, .953) @ R("X", 90)):      # buckle
            b.prism([(-.040, -.034), (.040, -.034), (.052, 0), (.040, .034), (-.040, .034), (-.052, 0)], .018, mat=trim, bevel=.004 if rich else 0, back=False)
        # groin plate and rear plate, hinged under the belt
        w = .078 if not heavy else .095
        sh(b, kind, [[(-w * .8, -.136, .925), (0, -.156, .925), (w * .8, -.136, .925)], [(-w, -.150, .800), (0, -.176, .795), (w, -.150, .800)], [(-w * .45, -.150, .715), (0, -.170, .685), (w * .45, -.150, .715)]],
           .012, rise=.004, t=.014, smooth=20, lining=True)
        sh(b, kind, [[(w, .130, .925), (0, .140, .925), (-w, .130, .925)], [(w * 1.25, .165, .78), (0, .180, .765), (-w * 1.25, .165, .78)]], .012, rise=.004, t=.014, sides="LRB" if rich else "B",
           walls="LRB", smooth=20)
        for s in sides(b):
            with b.at(T(.118, -.126, .950)):
                box4(b, [(-.045, .028, .022, .02), (.030, .030, .024, .02)], "leather")


def pauldron(b, kind):
    """Boxy shoulder cap: flat top, steep sides, hanging lower outside; bright border at the rim."""
    heavy, rich = kind == "heavy", kind != "std"
    trim = TRIM[kind]
    k, h = (1.09, .014) if heavy else (1.0, 0.0)
    y = .160 * k

    def row(x0, x1, yy, z0, z1, c=.055):
        """Inner front, front edge, chamfered outer corners, back edge, inner back."""
        return [(x0, -yy, z0), (x1 - c, -yy, lerp(z0, z1, .8)), (x1, -yy + c, z1), (x1, yy - c, z1), (x1 - c, yy, lerp(z0, z1, .8)), (x0, yy, z0)]
    x0 = .236
    top = [(x0, -y * .52, 1.594 + h), (.380 * k, -y * .52, 1.580 + h), (.400 * k, -y * .32, 1.575 + h), (.400 * k, y * .32, 1.575 + h), (.380 * k, y * .52, 1.580 + h), (x0, y * .52, 1.594 + h)]
    rows = [top, row(x0 - .004, .465 * k, y, 1.550 + h, 1.520 + h), row(x0 - .004, .510 * k, y * 1.10, 1.455, 1.415), row(x0 + .014, .528 * k, y * 1.14, 1.385, 1.300)]
    sh(b, kind, rows, .021, rise=.008, t=.018, sides="LRB", smooth=24, inlay=True)
    b.add([V(p) for p in top], [[0, 1, 2, 3, 4, 5]], "iron")
    # raised lip along the inner edge, runs on from the border of the cap
    lip = [(x0 - .008, -.014), (x0 + .013, -.014), (x0 + .013, .010), (x0 - .008, .010)]
    along(b, [(y * .99, [(x, 1.546 + h + z) for x, z in lip]), (y * .52, [(x, 1.594 + h + z) for x, z in lip]), (-y * .52, [(x, 1.594 + h + z) for x, z in lip]), (-y * .99, [(x, 1.546 + h + z) for x, z in lip])],
          trim, bright=(1,), caps=(False, False))
    with b.at(T(SJ.x, 0, SJ.z)):      # dark lining, closes the view from below
        block(b, [(-.02, .150 * k, y * .92, y * .92, .04, .030, 0), (.125, .110 * k, y * .70, y * .70, .04, .0, 0)], "dark", caps=(True, False), edges=False)
    x = x0 + .012                     # wall towards the neck
    b.add([V(v) for v in ((x, -y * .52, 1.58 + h), (x, y * .52, 1.58 + h), (x, y * .95, 1.535 + h), (x, y * .95, 1.44), (x, -y * .95, 1.44), (x, -y * .95, 1.535 + h))], [[0, 1, 2, 3, 4, 5]], "dark")
    for yy in (-1, 1):
        for x, z in ((.30, 1.44), (.43, 1.415)):
            stud(b, T(x * k, yy * y * 1.085, z) @ R("X", -90 * yy), .010, trim)
    # second lame below
    lame = [row(x0 + .03, .508 * k, y * 1.02, 1.400, 1.335), row(x0 + .05, .532 * k, y * 1.04, 1.325, 1.232)]
    sh(b, kind, lame, .013, rise=.004, t=.014, sides="BLR" if rich else "B", walls="BLR", smooth=24, lining=True)


def fist(b, rich=True):
    """Closed left fist around an axis along Y, origin at the wrist."""
    g = -.075
    block(b, [(-.030, .030, .036, .036, .012, .010), (.016, .040, .044, .044, .014, .004)], "gun", caps=(False, False))
    box4(b, [(-.072, .017, .050, .048, .036), (-.018, .020, .046, .044, .030)], "gun")
    n = 4 if rich else 2
    for i in range(n):
        y = -.040 + i * .0265 if rich else -.026 + i * .052
        w = .0115 if rich else .0240
        pts = [(.050, g + .018), (.046, g - .030), (.004, g - .046), (-.032, g - .024), (-.030, g + .004)]
        inn = [(.026, g + .016), (.020, g - .014), (.002, g - .022), (-.012, g - .014), (-.012, g + .004)]
        rings = [[V((ox, y - w, oz)), V((ox, y + w, oz)), V((ix, y + w, iz)), V((ix, y - w, iz))] for (ox, oz), (ix, iz) in zip(pts, inn)]
        pc = b.loft(rings, mat="dark", caps=(False, True), smooth=20)
        worn(pc, (4,))
    with b.at(T(0, -.050, g + .035) @ R("Y", 28)):
        box4(b, [(-.045, .012, .014, .012), (.018, .016, .016, .014)], "dark", caps=(True, False))


def arm(b, side, kind):
    heavy, rich = kind == "heavy", kind != "std"
    trim = TRIM[kind]
    with b.bone(f"upper_arm.{side}"), b.at(UA):
        block(b, [(-.255, .046, .050, .046, .018), (-.215, .052, .056, .052, .018), (-.20, .068, .072, .068, .024), (-.09, .078, .082, .078, .026), (.04, .050, .055, .055, .02)],
              mats=["dark", "iron", "iron", "dark"], caps=(rich, False), bright=(1,))
    with b.bone(f"forearm.{side}"), b.at(FA):
        rod(b, (-.066, 0, 0), (.066, 0, 0), .052, "dark", n=8)
        if rich:
            disc(b, T(.062, 0, 0) @ R("Y", 90), .038, .012, "gun", n=8, mats=[trim, "gun"])
        k = 1.12 if heavy else 1.02
        block(b, [(-.225, .046 * k, .048 * k, .048 * k, .016), (-.214, .058 * k, .062 * k, .062 * k, .018), (-.190, .057 * k, .061 * k, .061 * k, .018), (-.085, .074 * k, .078 * k, .086 * k, .022),
                  (-.015, .050, .050, .070, .016)], mats=["dark", trim, "iron", "iron"], bright=(1,), caps=(True, False))
        # elbow cop behind the joint
        sh(b, kind, [[(.054, .030, .064), (0, .072, .088), (-.054, .030, .064)], [(.068, .062, 0), (0, .112, .0), (-.068, .062, 0)], [(.052, .074, -.070), (0, .102, -.085), (-.052, .074, -.070)]],
           .010, rise=.004, t=.012, sides="LRTB" if rich else "", walls="LRTB", smooth=20)
        # outer vambrace plate
        sh(b, kind, [[(.040, -.068 * k, -.040), (.088 * k, 0, -.030), (.040, .088 * k, -.040)], [(.036, -.064 * k, -.172), (.074 * k, 0, -.184), (.036, .068 * k, -.172)]], .011 if rich else 0, rise=.004, t=.014,
           sides="LRTB", smooth=20)
    with b.bone(f"hand.{side}"), b.at(FA, T(0, 0, -FL)):
        fist(b, rich)


def leg(b, side, kind):
    heavy, rich = kind == "heavy", kind != "std"
    trim = TRIM[kind]
    k = 1.20 if heavy else 1.12
    TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
    with b.bone(f"thigh.{side}"), b.at(TH):
        block(b, [(-TL, .054, .054, .054, .018), (-TL + .052, .060, .064, .060, .018), (-TL + .060, .080 * k, .092 * k, .078 * k, .026), (-TL + .17, .094 * k, .112 * k, .100 * k, .032),
                  (-.055, .092 * k, .100 * k, .102 * k, .034), (.045, .055, .055, .065, .02)],
              mats=["dark", "gun", "iron", "iron", "dark"], ridge=.010 if rich else 0, caps=(False, True), bright=(1,))
        # tasset: hangs from the belt over the outer front
        x1 = .118 * k
        sh(b, kind, [[(-.030, -.112 * k, .030), (.060, -.112 * k, .038), (x1 - .010, -.055, .042), (x1 - .010, .065, .038)],
                     [(-.030, -.136 * k, -.135), (.066, -.134 * k, -.152), (x1 + .018, -.068, -.152), (x1 + .018, .072, -.125)]], .013, rise=.004, t=.014, sides="LRB", smooth=24, lining=True)
    with b.bone(f"shin.{side}"), b.at(SH):
        rod(b, (-.080, 0, 0), (.080, 0, 0), .062, "dark", n=8)
        # knee plate with sides
        kw = .078 * k
        sh(b, kind, [[(-kw, -.010, .072), (-kw * .72, -.094, .090), (0, -.112, .104), (kw * .72, -.094, .090), (kw, -.010, .072)],
                     [(-kw * 1.06, -.020, -.005), (-kw * .78, -.126, -.005), (0, -.150, -.005), (kw * .78, -.126, -.005), (kw * 1.06, -.020, -.005)],
                     [(-kw * .92, -.020, -.080), (-kw * .68, -.110, -.092), (0, -.134, -.116), (kw * .68, -.110, -.092), (kw * .92, -.020, -.080)]], .015, rise=.006, t=.016,
           sides="LRTB" if rich else "TB", walls="LRTB", smooth=20)
        # bell-shaped greave, closes over the boot
        block(b, [(-SL - .010, .060, .060, .070, .022), (-SL - .006, .090 * k, .100 * k, .104 * k, .028), (-SL + .055, .082 * k, .092 * k, .102 * k, .026), (-.19, .082 * k, .086 * k, .114 * k, .028),
                  (-.030, .066 * k, .064 * k, .080 * k, .02)], mats=["dark", "iron", "iron", "iron"], ridge=.018, caps=(False, True), bright=(1,))
        if rich:          # raised shin plate
            sh(b, kind, [[(-.042, -.090 * k, -.105), (0, -.112 * k, -.120), (.042, -.090 * k, -.105)], [(-.054, -.101 * k, -SL + .050), (0, -.126 * k, -SL + .035), (.054, -.101 * k, -SL + .050)]], .011, rise=.004,
               t=.014, sides="LRTB", smooth=18)
    with b.bone(f"foot.{side}"), b.at(FT):
        rod(b, (-.062, 0, ANK.z / 1.14), (.062, 0, ANK.z / 1.14), .050, "dark", n=6, caps=(False, False))

        def sec(w, h, z=.022):
            return [(-w, z), (w, z), (w * .96, z + (h - z) * .55), (w * .52, h), (-w * .52, h), (-w * .96, z + (h - z) * .55)]
        # boot: heel, instep and two lames that step down to the toe
        along(b, [(.098, sec(.056, .075)), (.030, sec(.074, .135)), (-.048, sec(.078, .120)), (-.053, sec(.072, .102)), (-.118, sec(.080, .088)), (-.123, sec(.074, .072)), (-.190, sec(.064, .056)),
                  (-.210, sec(.044, .038))], "iron", mats=["iron", "iron", "gun", "iron", "gun", "iron", "iron"], bright=(2, 4, 6), smooth=25)
        b.prism([(-.062, .105), (-.084, -.10), (-.072, -.190), (-.045, -.218), (.045, -.218), (.072, -.190), (.084, -.10), (.062, .105)], .024, mat="rubber", bevel=0, back=False)


def body(b, kind="std"):
    with b.at(S(K)):
        chest(b, kind)
        hips(b, kind)
        with b.bone("head"), b.at(HD):
            if kind == "heavy":
                helm_bucket(b)
            else:
                helm_dome(b, "glow_gold" if kind == "cmd" else "glow_red", TRIM[kind])
                if kind == "cmd":
                    plume(b)
        for s in sides(b):
            with b.bone(f"shoulder.{s}"), b.at(CH):
                pauldron(b, kind)
            arm(b, s, kind)
            leg(b, s, kind)
        if kind == "cmd":
            banner(b)


def banner(b):
    """Pole on the back with crossbar, gold-hemmed cloth and a spear tip."""
    with b.bone("spine_upper"):
        foot, top = CH @ V((0, .262, 1.18)), BANNER_TOP
        tip = top + V((0, 0, .03))
        rod(b, foot, tip, .016, "gun", n=6, caps=(True, False))
        for z in (1.22, 1.38):
            p = CH @ V((0, .255, z))
            with b.at(T(*p) @ R("X", LEAN * .3)):
                block(b, [(-.018, .040, .035, .030, .010), (.018, .040, .035, .030, .010)], "brass")
        with b.at(T(*tip)):
            b.lathe([(.018, -.07), (.030, -.06), (.030, -.045), (.016, -.03), (.014, .0), (.026, .012), (.012, .03)], segs=6, mat="gold", caps=(False, False))
            b.loft([[V((w, 0, z)), V((0, w * .35, z)), V((-w, 0, z)), V((0, -w * .35, z))] for z, w in ((.02, .012), (.055, .038), (.17, .002))], mat="gold", smooth=10)
        rod(b, top + V((-.27, 0, -.02)), top + V((.27, 0, -.02)), .013, "brass", n=6)
        for s in (-1, 1):
            with b.at(T(top.x + s * .27, top.y, top.z - .02) @ R("Y", 90 * s)):
                b.lathe([(.013, -.01), (.026, .008), (0, .035)], segs=6, mat="gold", caps=(False, False))

    def P(u, v):
        w = .235 * (1 + .05 * v)
        x = (2 * u - 1) * w
        tail = .11 * abs(2 * u - 1) ** 1.2
        z = top.z - .03 - v * (.64 + tail)
        y = top.y - .034 - .018 * v + .016 * v * math.sin(u * math.pi * 3 + .6)
        return V((x, y, z))
    with b.bone("banner_1"):
        b.plate(P, us=[0, .17, .33, .5, .67, .83, 1], vs=[0, .25, .5, .75, 1], t=.006, trim=.024, rise=.0015, mat="cloth_red", tmat="gold", back_mat="cloth_red", sides="LRB", bevel=0,
                smooth=60)

        def front(x, y):
            u, v = .5 + x / .48, (.33 - y) / .70
            return P(u, v) + V((0, -.004, 0)), (0, -1, 0)

        def rear(x, y):
            u, v = .5 - x / .48, (.33 - y) / .70
            return P(u, v) + V((0, .010, 0)), (0, 1, 0)
        rune(b, .36, .005, project=front, mat="gold")
        rune(b, .36, .005, project=rear, mat="gold")


# ------------------------------------------------------------------ weapons (origin = grip, +Z = length, -Y = front)
def sword(b, k=1.0, trim="brass"):
    with b.at(S(k)):
        rings = []
        for z, w, t in ((.085, .036, .0085), (.60, .032, .0075), (.78, .026, .006), (.90, .001, .001)):
            rings.append([V((0, -w, z)), V((t, -w * .45, z)), V((t, w * .45, z)), V((0, w, z)), V((-t, w * .45, z)), V((-t, -w * .45, z))])
        pc = b.loft(rings, mat="steel", smooth=12)
        worn(pc, [q * 6 + k_ for q in range(3) for k_ in (0, 2, 3, 5)])
        # cross guard, bent towards the blade
        b.loft([[V((-h * .8, y, z - h)), V((h * .8, y, z - h)), V((h * .8, y, z + h)), V((-h * .8, y, z + h))] for y, z, h in ((-.098, .098, .010), (-.060, .078, .015), (0, .070, .022), (.060, .078, .015), (.098, .098, .010))][::-1],
               mat=trim, smooth=20)
        b.lathe([(.014, -.075), (.0155, 0), (.014, .06)], segs=6, mat="leather", caps=(False, False))
        b.lathe([(.013, -.072), (.025, -.085), (.022, -.108), (0, -.116)], segs=6, mat=trim, caps=(False, False))


def spear(b):
    """2.3 m spear, grip a little behind the middle."""
    rod(b, (0, 0, -.82), (0, 0, 1.10), .0145, "leather", n=6, caps=(False, False))
    for z0, z1, r in ((-.90, -.80, .019), (-.06, -.045, .019), (.045, .06, .019)):
        b.lathe([(.002 if z0 < -.5 else r * .8, z0), (r, z0 + (.05 if z0 < -.5 else .004)), (r, z1), (r * .7, z1 + .004)], segs=6, mat="brass", caps=(False, False))
    b.lathe([(.015, 1.00), (.024, 1.02), (.024, 1.06), (.017, 1.08), (.015, 1.16)], segs=6, mats=["brass", "brass", "brass", "gun"], caps=(False, False))
    rings = []
    for z, w, t in ((1.12, .012, .010), (1.17, .046, .010), (1.24, .042, .009), (1.45, .001, .001)):
        rings.append([V((0, -w, z)), V((t, 0, z)), V((0, w, z)), V((-t, 0, z))])
    pc = b.loft(rings, mat="steel", smooth=10)
    worn(pc, range(4, 12))
    for s in (-1, 1):                  # wings that stop the blade
        b.loft([[V((-.006, s * y, z)), V((.006, s * y, z)), V((.006, s * y, z + h)), V((-.006, s * y, z + h))][::s] for y, z, h in ((.012, 1.055, .03), (.058, 1.085, .012), (.070, 1.110, .004))],
               mat="brass", smooth=20)


def kiteshield(b, trim="brass", k=1.0, field="iron"):
    """Pointed shield with a raised border, a keel and the rune; front towards -Y."""
    hw = lambda v: float(__import__("numpy").interp(v, [0, .20, .45, .70, .88, 1], [.218, .232, .222, .160, .078, .008])) * k

    def P(u, v):
        q = 2 * u - 1
        zt = .375 + .030 * (1 - abs(q)) + .020 * abs(q) ** 3
        x = q * hw(v)
        return V((x, -.062 + .060 * (abs(x) / (.232 * k)) ** 1.5 + .018 * abs(v - .4), lerp(zt, -.500, v) * k))
    b.plate(P, us=[0, .25, .5, .75, 1], vs=[0, .22, .45, .70, .88, 1], t=.014, trim=.028, rise=.008, mat=field, tmat=trim, bevel=0, smooth=14,
            back=False)
    rows = [[P(u, v) + V((0, .014, 0)) for u in (1, .5, 0)] for v in (0, .22, .45, .70, .88, 1)]
    strip(b, rows, "gun")
    pc = b.pieces[-1]
    g = b.mats.index(trim)
    pc["edge"] = [int(m == g and not u) for m, u in zip(pc["mats"], pc["has_uv"])]

    def proj(x, z):
        v = min(1, max(0, (.395 * k - z) / (.895 * k)))
        return P(.5 + x / (2 * hw(v)), v), (0, -1, 0)
    rune(b, .46 * k, .010, project=lambda x, y: proj(x, y + .05 * k), mat=trim)
    for u, v in ((.06, .08), (.94, .08), (.055, .42), (.945, .42), (.09, .74), (.91, .74)):
        stud(b, T(*(P(u, v) + V((0, -.008, 0)))) @ R("X", 90), .009, "gun")
    with b.at(T(0, 0, 0)):            # arm strap and grip
        box4(b, [(-.085, .040, -.015, .023), (.085, .040, -.015, .023)], "leather")
        for z in (-.075, .065):
            box4(b, [(z, .062, .040, .049), (z + .022, .062, .040, .049)], "dark")


def towershield(b):
    """Wide curved wall of a shield with view slit, spikes and rune. Breaks off as one piece."""
    W, H0, H1 = .330, -.64, .66

    def P(u, v):
        q = 2 * u - 1
        zt = H1 - .10 * max(0, abs(q) - .62) / .38
        zb = H0 + .14 * max(0, abs(q) - .35) / .65
        return V((W * q, -.115 + .125 * abs(q) ** 1.9, lerp(zt, zb, v)))
    b.plate(P, us=[0, .19, .34, .5, .66, .81, 1], vs=[0, .5, 1], t=.020, trim=.032, rise=.010, mat="iron", tmat="brass", back_mat="gun", bevel=0, smooth=30)
    pc = b.pieces[-1]
    g = b.mats.index("brass")
    pc["edge"] = [int(m == g and not u) for m, u in zip(pc["mats"], pc["has_uv"])]

    def band(v0, v1, mat, off, u0=.05, u1=.95):
        us = [u0, .19, .34, .5, .66, .81, u1]
        ring = lambda v, o: [P(u, v) + V((0, -o, 0)) for u in us]
        vs = ring(v0, .002) + ring(v0 + .006, off) + ring(v1 - .006, off) + ring(v1, .002)
        n = len(us)
        fs = [[q * n + k, (q + 1) * n + k, (q + 1) * n + k + 1, q * n + k + 1] for q in range(3) for k in range(n - 1)]
        worn(b.add(vs, fs, mat, smooth=30), [0 + k for k in range(n - 1)] + [2 * (n - 1) + k for k in range(n - 1)])
        for u in (.10, .30, .70, .90):
            stud(b, T(*(P(u, (v0 + v1) / 2) + V((0, -off, 0)))) @ R("Z", 42 * (2 * u - 1)) @ R("X", 90), .011, "brass")
    band(.235, .300, "gun", .012)
    band(.800, .865, "gun", .012)
    # view slit in a frame
    for i, (w, h, mat, d) in enumerate(((.135, .034, "gun", .014), (.112, .013, "rubber", .0165))):
        q = [P(.5 + s * w / (2 * W), .155) + V((0, -d, 0)) for s in (-1, 0, 1)]
        vs = [p + V((0, 0, -h)) for p in q] + [p + V((0, 0, h)) for p in q] + [p + V((0, .02, -h)) for p in q] + [p + V((0, .02, h)) for p in q]
        b.add(vs, [[0, 1, 4, 3], [1, 2, 5, 4], [6, 7, 1, 0], [7, 8, 2, 1], [3, 4, 10, 9], [4, 5, 11, 10], [6, 0, 3, 9], [2, 8, 11, 5]], mat)
    # keel with boss
    def proj(x, z):
        return P(.5 + x / (2 * W), .5), (0, -1, 0)
    rune(b, .58, .016, project=lambda x, y: (P(.5 + x / (2 * W), .55 - y / 1.30), (0, -1, 0)))
    for s in (-1, 0, 1):              # spikes that dig into the ground
        p = P(.5 + .30 * s, 1)
        with b.at(T(p.x, p.y + .010, p.z + .03)):
            box4(b, [(-.10 if s == 0 else -.075, .002, .002, .002), (-.01, .030, .012, .012), (.05, .026, .010, .010)], "gun")
    box4(b, [(-.10, .045, -.015, .027), (.10, .045, -.015, .027)], "leather")
    for z in (-.090, .070):
        box4(b, [(z, .075, .088, .049), (z + .026, .075, .088, .049)], "dark")
    for x in (-.17, .17):              # stiffeners on the back
        box4(b, [(-.50, .016, .050, .004, x, .0), (.52, .016, .050, .004, x, .0)], "dark")


# ------------------------------------------------------------------ low versions (<= 900 triangles)
def low_body(b, kind="std"):
    """Hand-made far version: the same outline, glow and gold edges, nothing else. About 560 triangles."""
    heavy, cmd = kind == "heavy", kind == "cmd"
    trim, glow = TRIM[kind], "glow_gold" if cmd else "glow_red"
    w = 1.08 if heavy else 1.0
    with b.at(S(K)):
        with b.bone("spine_upper"), b.at(CH):
            box4(b, [(1.03, .140 * w, .11, .11), (1.25, .240 * w, .215, .17), (1.42, .250 * w, .235, .19), (1.50, .17, .14, .15)], "iron", caps=(False, True))
            box4(b, [(1.18, .10, .0, .215), (1.40, .10, .0, .225)], "gun", caps=(False, True))
            core(b, T(0, -.243 - (.03 if heavy else 0), 1.362) @ R("X", 84), .034, glow, trim, n=5, depth=.022)
            strip(b, [[(-.17, -.243, 1.335), (0, -.258, 1.275), (.17, -.243, 1.335)], [(-.17, -.238, 1.312), (0, -.253, 1.250), (.17, -.238, 1.312)]], trim)      # edge of the chest plate
            strip(b, [[(.055, .228, 1.307), (-.055, .228, 1.307)], [(.055, .227, 1.292), (-.055, .227, 1.292)]], glow)                                      # grille on the back
            for s in sides(b):        # gold yoke line
                strip(b, [[(.205, .18, 1.46), (.245, .18, 1.45)], [(.205, .0, 1.545), (.245, .0, 1.535)], [(.205, -.165, 1.520), (.245, -.165, 1.505)], [(.195, -.250, 1.42), (.240, -.243, 1.42)],
                          [(.178, -.232, 1.27), (.216, -.228, 1.28)]], trim)
        with b.bone("spine_lower"), b.at(WB):
            box4(b, [(.92, .15, .115, .11), (1.08, .16, .125, .115)], "gun", caps=(False, False))
        with b.bone("pelvis"), b.at(PV):
            box4(b, [(.79, .07, .07, .08), (.915, .168, .13, .125), (.978, .176, .136, .13)], "dark", mats=["dark", "leather"], caps=(False, False))
            strip(b, [[(-.07, -.155, .935), (.07, -.155, .935)], [(-.07, -.170, .755), (.07, -.170, .755)], [(-.03, -.162, .69), (.03, -.162, .69)]], "iron", mats=["iron", trim])
            strip(b, [[(.08, .140, .93), (-.08, .140, .93)], [(.10, .172, .785), (-.10, .172, .785)], [(.10, .174, .765), (-.10, .174, .765)]], "iron", mats=["iron", trim])
        with b.bone("head"), b.at(HD):
            if heavy:
                box4(b, [(.01, .085, .11, .09), (.175, .112, .135, .118), (.212, .112, .135, .118), (.325, .092, .105, .10)], "iron", mats=["iron", "rubber", "iron"], caps=(False, True))
                strip(b, [[(-.014, -.115, .34), (.014, -.115, .34)], [(-.014, -.150, .21), (.014, -.150, .21)], [(-.014, -.135, .02), (.014, -.135, .02)]], trim)
                e = (.178, .208, -.137)
            else:
                H = helm_surf()
                a = [30 + 60 * i for i in range(6)]
                b.loft([[H(x, s, .006) for x in a] for s in (.3, 1.75, 2.2, 3.3, 4.6)], mats=["iron", "rubber", "iron", "iron"], caps=(False, True), smooth=50)
                strip(b, [[(-.02, .09, .25), (.02, .09, .25)], [(-.02, .0, .298), (.02, .0, .298)], [(-.02, -.09, .245), (.02, -.09, .245)], [(-.02, -.128, .16), (.02, -.128, .16)]], trim)
                e = (.116, .150, -.142)
                if cmd:
                    for s in (-1, 1):
                        vs = [V((s * .03, y, z)) for y, z in ((-.10, .19), (-.19, .26), (-.16, .39), (.0, .50), (.20, .46), (.32, .30), (.33, .15), (.14, .13))]
                        b.add(vs, [list(range(8)) if s > 0 else list(range(8))[::-1]], "cloth_red")
            for s in (-1, 1):
                q = [V((s * .014, e[2], e[0])), V((s * .080, e[2] + .035, e[0] + .008)), V((s * .080, e[2] + .035, e[1] + .008)), V((s * .014, e[2], e[1]))]
                b.add(q, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], glow)
        for s in sides(b):
            with b.bone(f"shoulder.{s}"), b.at(CH):
                k = 1.09 if heavy else 1.0
                y = .172 * k
                rings = []
                for z0, z1, x1, yy in ((1.245, 1.20, .525 * k, y), (1.285, 1.24, .535 * k, y * 1.03), (1.50, 1.45, .505 * k, y * .98), (1.595, 1.575, .395 * k, y * .55)):
                    rings.append([V((.24, -yy, z0)), V((x1 - .05, -yy, z0)), V((x1, 0, z1)), V((x1 - .05, yy, z0)), V((.24, yy, z0))])
                b.loft(rings, mats=[trim, "iron", "iron"], smooth=25)
                strip(b, [[(.234, y * 1.0, 1.49), (.262, y * 1.0, 1.49)], [(.234, y * .57, 1.612), (.262, y * .57, 1.608)], [(.234, -y * .57, 1.612), (.262, -y * .57, 1.608)], [(.234, -y * 1.03, 1.49), (.262, -y * 1.03, 1.49)],
                          [(.234, -y * 1.05, 1.27), (.262, -y * 1.05, 1.27)]], trim)
            with b.bone(f"upper_arm.{s}"), b.at(UA):
                box4(b, [(-.27, .060, .062, .060), (-.02, .078, .082, .078)], "iron", caps=(False, False))
            with b.bone(f"forearm.{s}"), b.at(FA):
                box4(b, [(-.225, .060, .064, .064), (-.195, .060, .064, .064), (-.06, .078, .080, .100), (.045, .060, .050, .085)], mats=[trim, "iron", "iron"], caps=(True, True))
            with b.bone(f"hand.{s}"), b.at(FA, T(0, 0, -FL)):
                box4(b, [(-.125, .040, .050, .050), (.02, .044, .046, .046)], "dark", caps=(True, False))
            k = 1.20 if heavy else 1.12
            TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
            with b.bone(f"thigh.{s}"), b.at(TH):
                box4(b, [(-TL - .02, .066, .066, .066), (-TL + .17, .092 * k, .110 * k, .098 * k), (.02, .080, .09, .095)], "iron", caps=(False, False))
                x1 = .124 * k
                strip(b, [[(-.03, -.118 * k, .03), (x1, -.090, .04), (x1, .065, .038)], [(-.03, -.138 * k, -.118), (x1 + .014, -.100, -.130), (x1 + .014, .072, -.115)],
                          [(-.03, -.140 * k, -.140), (x1 + .018, -.102, -.155), (x1 + .018, .074, -.135)]], "iron", mats=["iron", trim])
            with b.bone(f"shin.{s}"), b.at(SH):
                box4(b, [(-SL - .006, .088 * k, .104 * k, .100 * k), (-.20, .080 * k, .090 * k, .110 * k), (.02, .074, .070, .085)], "iron", caps=(False, True))
                kw = .080 * k
                strip(b, [[(-kw, -.060, .09), (0, -.108, .102), (kw, -.060, .09)], [(-kw, -.090, -.07), (0, -.146, -.085), (kw, -.090, -.07)], [(-kw * .9, -.088, -.092), (0, -.140, -.116), (kw * .9, -.088, -.092)]],
                      "iron", mats=["iron", trim])
            with b.bone(f"foot.{s}"), b.at(FT):
                sec = lambda w_, h: [(-w_, 0), (w_, 0), (w_ * .8, h), (-w_ * .8, h)]
                along(b, [(.105, sec(.062, .10)), (-.04, sec(.080, .125)), (-.215, sec(.060, .045))], "iron")
        if cmd:
            with b.bone("spine_upper"):
                rod(b, CH @ V((0, .262, 1.25)), BANNER_TOP + V((0, 0, .16)), .016, "gold", n=3, caps=(False, False))
                rod(b, BANNER_TOP + V((-.28, 0, -.02)), BANNER_TOP + V((.28, 0, -.02)), .015, "gold", n=3, caps=(False, False))
            with b.bone("banner_1"):
                t_ = BANNER_TOP
                rows = [[t_ + V((x, -.03 - .01 * j, -.03 - j * .30 - (.11 if j == 2 and x else 0))) for x in (-.235, 0, .235)] for j in range(3)]
                strip(b, rows, "cloth_red", smooth=60)
                strip(b, [[p + V((0, .004, 0)) for p in r] for r in rows], "cloth_red", smooth=60, flip=True)
                rune(b, .36, .004, project=lambda x, y: (V((t_.x + x, t_.y - .050, t_.z - .33 + y)), (0, -1, 0)), mat="gold")


def low_rune(b, y, h, mat):
    """Rune as five triangles."""
    w = h * .045
    vs = [(-w, y, -h * .5), (w, y, -h * .5), (w, y, h * .5), (-w, y, h * .5)]
    b.add([V(v) for v in vs], [[0, 1, 2, 3]], mat)
    for s in (-1, 1):
        q = [V((0, y, -h * .15)), V((s * h * .33, y + .008, h * .30)), V((s * h * .17, y, h * .16))]
        b.add(q, [[0, 1, 2] if s > 0 else [2, 1, 0]], mat)


def low_sword(b, k=1.0, trim="brass"):
    with b.at(S(k)):
        b.loft([[V((0, -w, z)), V((t, 0, z)), V((0, w, z)), V((-t, 0, z))] for z, w, t in ((.08, .036, .010), (.74, .030, .008))], "steel", caps=(False, False))
        b.add([V((0, -.030, .74)), V((.008, 0, .74)), V((0, .030, .74)), V((-.008, 0, .74)), V((0, 0, .90))], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], "steel")
        box4(b, [(.055, .016, .098, .098), (.090, .014, .104, .104)], trim)
        box4(b, [(-.11, .016, .018, .018), (-.06, .012, .014, .014)], trim)


def low_spear(b):
    rod(b, (0, 0, -.90), (0, 0, 1.14), .0155, "leather", n=3, caps=(False, False))
    b.loft([[V((0, -w, z)), V((t, 0, z)), V((0, w, z)), V((-t, 0, z))] for z, w, t in ((1.08, .014, .012), (1.18, .048, .012), (1.45, .002, .002))], "steel", caps=(False, False))
    box4(b, [(1.03, .02, .055, .055), (1.07, .02, .070, .070)], "brass")


def low_kite(b, trim="brass", field="iron"):
    o = [(-.19, .395), (0, .405), (.19, .395), (.232, .20), (.222, -.02), (.08, -.39), (0, -.50), (-.08, -.39), (-.222, -.02), (-.232, .20)][::-1]
    y = lambda x: -.062 + .060 * (abs(x) / .232) ** 1.5
    n = len(o)
    outer = [V((x, y(x) - .006, z)) for x, z in o]
    inner = [V((x * .84, y(x * .84) - .006, z * .90 - .004)) for x, z in o]
    b.add(outer + inner, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], trim)
    b.add(inner + [V((0, -.072, 0))], [[k, (k + 1) % n, n] for k in range(n)], field, smooth=20)
    b.add([V((x, y(x) + .010, z)) for x, z in o], [list(range(n))[::-1]], "gun")
    with b.at(T(0, -.078, -.02)):
        low_rune(b, 0, .46, trim)


def low_tower(b):
    rows = []
    for z, k in ((.66, 1), (.60, 1), (-.58, 1), (-.64, .6)):
        rows.append([V((x * (k if abs(x) > .3 else 1), -.118 + .125 * (abs(x) / .33) ** 1.9, z - (.07 if abs(x) > .3 and z > .5 else 0) + (.10 if abs(x) > .3 and z < -.5 else 0))) for x in (-.33, -.16, 0, .16, .33)])
    strip(b, rows, "iron", mats=["brass", "iron", "brass"])
    strip(b, [[p + V((0, .018, 0)) for p in r] for r in (rows[0], rows[3])], "gun", flip=True)
    for s in (-1, 1):
        x0, x1 = sorted((s * .33, s * .30))
        strip(b, [[(x0, .005 if s < 0 else -.014, .58), (x1, -.014 if s < 0 else .005, .58)], [(x0, .005 if s < 0 else -.014, -.48), (x1, -.014 if s < 0 else .005, -.48)]], "brass")
    for z in (.32, -.42):
        strip(b, [[(x, -.126 + .125 * (abs(x) / .33) ** 1.9, z + d) for x in (-.31, -.16, 0, .16, .31)] for d in (.035, -.035)], "dark")
    with b.at(T(0, -.128, -.06)):
        low_rune(b, 0, .58, "brass")


# ------------------------------------------------------------------ crowd meshes
WEAPONS = {"sword": sword, "spear": spear, "kite": kiteshield, "tower": towershield,
           "cmdsword": lambda b: sword(b, 1.12, "gold"), "cmdkite": lambda b: kiteshield(b, "gold", 1.0, "crimson"),
           "low_sword": low_sword, "low_spear": low_spear, "low_kite": low_kite, "low_tower": low_tower, "low_cmdsword": lambda b: low_sword(b, 1.12, "gold"),
           "low_cmdkite": lambda b: low_kite(b, "gold", "crimson")}


def crowd(kind, weapon, shield_, base=None):
    def fn(b):
        (base or body)(b, kind)
        if weapon:
            with b.bone("socket_weapon_R"), b.at(M_WEAPON):
                WEAPONS[weapon](b)
        if shield_:
            with b.bone("socket_shield_L"), b.at(M_SHIELD):
                WEAPONS[shield_](b)
    return fn


def prop(name):
    def fn(b):
        WEAPONS[name](b)
    return fn


SOFT = {"banner": ["banner_1", "banner_2"]}


def sk(fn, budget, h=None, **k):
    return Asset(build=fn, bones=SOLDIER_BONES, budget=budget, size=(None, None, h), ao=.22, **k)


ASSETS = {
    "mob_soldier": sk(crowd("std", "sword", "kite"), 4000, 1.8),
    "mob_spear": sk(crowd("std", "spear", "kite"), 4000),
    "mob_shield": sk(crowd("heavy", "sword", "tower"), 5000, 1.9),
    "mob_commander": sk(crowd("cmd", "cmdsword", "cmdkite"), 8000, soft=SOFT),
    "mob_soldier_lod1": sk(crowd("std", "low_sword", "low_kite", low_body), 900, 1.8),
    "mob_spear_lod1": sk(crowd("std", "low_spear", "low_kite", low_body), 900),
    "mob_shield_lod1": sk(crowd("heavy", "low_sword", "low_tower", low_body), 900, 1.9),
    "mob_commander_lod1": sk(crowd("cmd", "low_cmdsword", "low_cmdkite", low_body), 900, soft=SOFT),
    "mob_body": sk(crowd("std", None, None), 4000, 1.8),
    "mob_body_heavy": sk(crowd("heavy", None, None), 5000, 1.9),
    "mob_body_commander": sk(crowd("cmd", None, None), 8000, soft=SOFT),
    "mob_wpn_sword": Asset(build=prop("sword"), budget=400, ao=.10),
    "mob_wpn_spear": Asset(build=prop("spear"), budget=400, ao=.10),
    "mob_wpn_kiteshield": Asset(build=prop("kite"), budget=600, ao=.15),
    "mob_wpn_towershield": Asset(build=prop("tower"), budget=900, ao=.15),
    "mob_wpn_cmdsword": Asset(build=prop("cmdsword"), budget=400, ao=.10),
    "mob_wpn_cmdshield": Asset(build=prop("cmdkite"), budget=600, ao=.15),
}
