"""ENM-HULK: three fallen player mechs, story props for the ruins of zone B in Mission 1.

Built from the part functions of blender/mechs/{klinge,falke,bastion}.py through hulkkit.Lean, baked in a pose into one
static mesh each (material `hulk`, no skeleton). Origin: on the ground below the hips, front towards -Y. Everything that
touches the ground goes on for 0.5 m below the origin plane, so a slope of about 10 degrees needs no help.

    hulk_klinge   fell on one knee and died leaning on the sword; left forearm torn off beside it
    hulk_falke    came down on its back and ploughed up a heap of earth behind its head; left fin torn off and stuck in
                  the ground, right shin torn off in front, spear broken, its head half stands like a grave marker
    hulk_bastion  sits slumped, chest torn open, tower shield beside it, right forearm and hammer in front. Put a wall,
                  a cliff or a boulder behind it: its back reaches y = +1.9 m (engine z = -1.9 m).
    *_lod1        single sheets without thickness, from about 45 m

Collision: a few boxes per wreck, see COLLISION below. Loose plates, cloth, fins and cables need none.
Surface: game/assets/materials/hulk.tres (mech_part.gdshader in fixed weathered colours) with the second pass
hulk_grime.gdshader: chalky film, soot around the holes, rust runs, soil and moss measured from the origin plane.
Run: blender/run.sh blender/build_assets.py -- enemies/hulks
"""
import os
import sys

from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hulkkit as H
from aegis import rig as RIG
from aegis.assets import Asset
from aegis.geo import Build, R, T

# (centre x, y, z), (size x, y, z)[, (turn about X, turn about Z in degrees)]; metres, Blender axes, engine = (x, z, -y)
COLLISION = {
    "hulk_klinge": [((.05, -.25, 1.15), (1.80, 1.90, 2.30)), ((-.35, 1.05, .35), (.60, .75, .70)), ((-.14, -1.40, .95), (.66, .45, 1.95))],
    "hulk_falke": [((.85, .12, .52), (3.10, 1.50, 1.05)), ((-2.00, -.72, .62), (2.90, .95, 1.25)), ((2.75, .15, .25), (1.20, 2.60, .55)),
                   ((.05, -2.90, .25), (2.60, 1.10, .60)), ((3.05, -2.10, .60), (.70, .60, 1.25)), ((-.65, 2.05, 1.65), (.80, .75, 3.30))],
    "hulk_bastion": [((.20, .50, 2.15), (2.70, 2.75, 4.30)), ((.10, .35, 3.05), (5.10, 1.60, 1.70)), ((-1.35, -2.50, .95), (1.80, 3.50, 1.90)),
                     ((1.15, -2.00, 1.25), (1.55, 2.60, 2.50)), ((3.05, -.90, 2.20), (2.40, .70, 6.10), (-13, 24)), ((-3.15, -5.30, .45), (1.70, 1.60, 1.00)),
                     ((-3.00, -2.00, .35), (1.50, 1.60, .80))],
}
UP = (0, 0, 1)


class Level:
    """Near model or the far version: how much the recorder keeps."""
    def __init__(self, lod):
        self.lod = lod
        self.kw = dict(tol=.032, border=9, small=.14, flat=True) if lod else dict(tol=.010, border=.30, small=.055)
        self.budget = 2940 if lod else 14900
        self.slim = dict(size=1.8) if lod else {}


def bones(L, *names):
    return [p for p in L.pieces if p["bone"] in names and not p.get("placed")]


def drop(L, pieces):
    gone = {id(p) for p in pieces}
    L.pieces = [p for p in L.pieces if id(p) not in gone]


def strike(L, who, a, b, r, through=False, **kw):
    """Hole where the line a -> b (rest position) meets the armour of the given bones. through: the machinery below goes too."""
    sel = bones(L, *who)
    F = H.aimed(sel, a, b)[1]
    n = H.hole(L, sel if through else [p for p in sel if H.armour(p)], F, r, **kw)
    print("HOLE", who[0], [round(x, 2) for x in F.translation], n, "plates")
    return F


# ------------------------------------------------------------------ Klinge
def klinge(b, lod=0):
    q = Level(lod)
    L = H.Lean("hulk_klinge", k=1.0, **q.kw)
    mod, sp = H.mech_parts(L, "klinge")
    x, y, _ = sp.shoulder              # the trophy shield on its two struts is gone from the left arm
    A = sp.arm_matrix().inverted()
    drop(L, [p for p in bones(L, "upper_arm.L") if (A @ V(p["v"].mean(0)) - V((x, y, 0))).xy.length > .17])
    P = H.Pose(sp, (0, .35, .92), ("X", 20), ("Y", 3))
    P.turn("spine_lower", ("X", 14), ("Z", 4))
    P.turn("spine_upper", ("X", 16), ("Y", 5))
    P.turn("neck", ("X", 2))
    P.turn("head", ("X", 2), ("Y", 20), ("Z", -12))
    # sword: planted in front of it, the guard below its throat
    s = V((.05, -.20, -1)).normalized()
    g = V((-.15, -1.26, 1.60))
    sword = H.turn_to((0, 0, 1), (0, 1, 0), s, (1, .15, 0))
    sword.translation = g
    # right hand still on the grip
    f = V((.45, -.80, -.25))
    f = (f - s * f.dot(s)).normalized()
    P.limb("upper_arm.R", "forearm.R", "hand.R", g - f * .25, (-1.5, -.2, .9))
    P.face("hand.R", P.along("hand.R"), (0, -1, 0), f, -s)
    P.face("upper_arm.L", P.along("upper_arm.L"), (0, -1, 0), (.22, -.10, -1), (0, -1, .1))
    P.face("forearm.L", P.along("forearm.L"), (0, -1, 0), (.75, .62, -.10), (.3, -.2, 1), at=(1.12, -.95, .10))
    # right knee on the ground, left foot in front
    P.limb("thigh.R", "shin.R", "foot.R", (-.38, .80, .20), (-.6, -4, -2), back=True)
    P.face("foot.R", (0, -1, 0), UP, (-.10, 1, -.10), (0, -.1, -1))
    P.limb("thigh.L", "shin.L", "foot.L", (.50, -.80, .36), (1.2, -4, 3), back=True)
    P.face("foot.L", (0, -1, 0), UP, (.16, -1, -.05), UP)
    strike(L, ("shoulder.R",), (-1.8, -.1, 4.1), (-.58, .02, 3.74), .24, ry=.17, seed=4, n=9, through=True)
    strike(L, ("spine_upper",), (.27, 2, 3.66), (.22, 0, 3.60), .20, ry=.15, seed=7, n=8)
    strike(L, ("head",), (1.2, .5, 4.5), (0, 0, 4.32), .13, ry=.10, seed=5, n=7)
    strike(L, ("thigh.L",), (.45, -2, 2.25), (.28, 0, 2.18), .17, ry=.12, seed=9, n=8)
    strike(L, ("shin.R",), (-1.5, -.3, 1.1), (-.33, 0, 1.02), .15, ry=.10, seed=2, n=7)
    P.apply(L.pieces)
    H.sub(L, mod.sword, sword, "sword", keep=not lod)
    body, _ = H.tree_of([p for p in L.pieces if p["slot"] in ("torso", "l_shoulder", "l_leg", "r_leg")])
    H.drape(L, body, (.02, -.28), (.62, -.32), (1.20, 1.35), (.15, 1.65), 5 if lod else 9, 6 if lod else 11, seed=3, rag=.35)
    e = P.head("forearm.L") * 0 + P.of("upper_arm.L") @ P.tab["forearm.L"][0]
    if not lod:
        H.cable(L, [e + V((.02, .03, .06)), e + V((.05, .02, -.14)), e + V((.02, -.05, -.38)), e + V((.06, -.10, -.55))], .020)
        H.cable(L, [e + V((-.03, -.02, .06)), e + V((-.05, -.06, -.10)), e + V((-.02, -.10, -.27))], .016, "copper", None)
        H.cable(L, [e + V((.0, .05, .04)), e + V((.0, .09, -.12)), e + V((.06, .10, -.22))], .014)
    for i, (x, y, z, yaw, pitch) in enumerate(((1.15, -1.75, .05, 30, 14), (-1.05, -.75, .04, 200, -12), (-.95, .55, .06, 80, 20), (.75, -1.35, .03, 130, 8))):
        if i < (1 if lod else 4):
            H.sub(L, mod.PLATES[(0, 4, 1, 3)[i]], T(x, y, z) @ R("Z", yaw) @ R("X", pitch) @ R("Y", 9), "loose", keep=True)
    H.earth(L, [(-.95, -.30), (-.45, -.68), (.0, -.45)], .24, .17, seed=1, n=4 if lod else 8, m=3 if lod else 5)
    H.earth(L, [(-.42, -1.62), (.02, -1.74), (.44, -1.58)], .26, .18, seed=2, n=4 if lod else 8, m=3 if lod else 5)
    H.earth(L, [(-.78, .70), (-.44, 1.25), (.05, 1.40)], .30, .17, seed=5, n=4 if lod else 8, m=3 if lod else 5)
    H.earth(L, [(.16, -1.22), (.60, -1.48), (1.00, -1.10)], .22, .15, seed=6, n=4 if lod else 8, m=3 if lod else 5)
    H.slim(L, q.budget, **q.slim, say=f"klinge lod{lod}")
    H.hand_over(L, b)


# ------------------------------------------------------------------ Falke
def falke(b, lod=0):
    q = Level(lod)
    L = H.Lean("hulk_falke", k=1.4, **q.kw)
    mod, sp = H.mech_parts(L, "falke")
    # both fins are their own piece: the left one torn off, the right one bent up on its broken joint
    a, c = mod.FIN_ROOT, mod.FIN_TIP
    for side, m in (("L", T()), ("R", RIG.MIRROR)):
        o, d = m @ a, (m.to_3x3() @ (c - a)).normalized()
        for p in bones(L, "shoulder." + side):
            x = V((p["v"].min(0) + p["v"].max(0)) / 2)
            if (x - o).dot(d) > .05 and x.y > .25:
                p["bone"] = "fin." + side
    P = H.Pose(sp, (-.10, 0, .38), H.stand((.91, .02, .40), (-.34, -.26, .90)))
    for side, x in (("L", 1), ("R", -1)):
        P.tab["fin." + side] = (V((a.x * x, a.y, a.z)), V((c.x * x, c.y, c.z)), "shoulder." + side, V((0, -1, 0)))
    P.turn("spine_lower", ("X", -9))
    P.turn("spine_upper", ("X", -13), ("Z", 6))
    P.turn("neck", ("X", -14))
    P.turn("head", ("X", -24), ("Z", 26), ("Y", 8))
    P.limb("thigh.L", "shin.L", "foot.L", (-2.72, -1.00, .46), (-1.0, -1.5, 7), back=True)
    P.face("foot.L", (0, -1, 0), UP, (-1, -.30, .25), (.35, 0, 1))
    P.face("thigh.R", P.along("thigh.R"), (0, -1, 0), (-1, .50, -.06), (0, .2, 1))
    P.face("shin.R", P.along("shin.R"), (0, -1, 0), (.93, -.34, -.03), (-.1, -.4, .9), at=(-1.05, -2.45, .14))
    P.limb("upper_arm.L", "forearm.L", "hand.L", (1.85, -1.95, .08), (.9, -2.2, .30))
    P.limb("upper_arm.R", "forearm.R", "hand.R", (1.35, 2.20, .10), (.6, 2.3, .35))
    P.face("fin.L", c - a, (0, -1, 0), (.34, -.16, -1), (-.35, -1, 0), at=(2.95, -2.00, 1.22))
    P.face("fin.R", RIG.MIRROR.to_3x3() @ (c - a), (0, -1, 0), (.34, .40, .86), (-.35, -1, .2))
    strike(L, ("spine_upper", "hatch"), (-.30, -3, 5.20), (-.18, 0, 5.18), .22, ry=.17, seed=4, n=9)
    strike(L, ("thigh.L",), (1.4, -2, 3.5), (.32, 0, 3.45), .24, ry=.15, seed=9, n=9)
    strike(L, ("shin.R",), (-.45, -3, 1.8), (-.40, 0, 1.8), .17, ry=.12, seed=5, n=8)
    strike(L, ("shoulder.L",), (1.6, -2, 5.9), (.6, 0, 5.4), .20, ry=.14, seed=3, n=8)
    P.apply(L.pieces)
    k0 = P.of("thigh.R") @ P.tab["shin.R"][0]
    body, _ = H.tree_of([p for p in L.pieces if p["slot"] in ("torso", "l_leg", "r_leg")])
    # spear: broken in the middle; the shaft end of the upper half stuck in the ground, the lower half below the right hand
    half = H.sub(L, mod.spear, T(0, 0, 0), "spear")
    tip = H.turn_to((0, 0, 1), (0, 1, 0), (-.20, .16, 1), (1, .3, 0))
    tip.translation = V((-.30, 1.70, -.35))
    butt = H.turn_to((0, 0, 1), (0, 1, 0), (-.96, .18, .03), (0, 1, 0))
    butt.translation = V((1.05, 2.40, .12))
    for p in half:
        p["keep"] = not lod
        H.move(p, tip if p["v"][:, 2].mean() > .9 else butt)
    Build.cyl(L, tip @ V((0, 0, -.25)), tip @ V((0, 0, 2.6)), .054, segs=6, mat="old_iron")
    L.pieces[-1].update(placed=True, keep=True, slot="spear")
    H.drape(L, body, (.30, -.05), (.20, -.55), (-.30, -1.65), (-1.15, -1.25), 5 if lod else 8, 5 if lod else 8, seed=5, rag=.4, off=.03)
    if not lod:
        for i, (d, e) in enumerate((((-.25, -.10, -.02), (-.55, -.28, -.45)), ((-.20, .06, .05), (-.42, .10, -.45)), ((-.22, -.12, .06), (-.62, -.02, -.48)))):
            H.cable(L, [k0 - V(d) * .5, k0 + V(d), k0 + V(e), k0 + V(e) * 1.25 + V((-.05, .06 * i, .05))], .030 - .004 * i, ("rubber", "copper", "rubber")[i], "copper" if i != 1 else None)
    for i, (x, y, z, yaw, pitch) in enumerate(((-.4, -2.35, .06, 30, 14), (1.1, -2.5, .05, 200, -12), (-1.3, 2.0, .06, 80, 20), (-2.9, -.2, .05, 130, 8))):
        if i < (1 if lod else 4):
            H.sub(L, mod.PLATES[i], T(x, y, z) @ R("Z", yaw) @ R("X", 80 + pitch) @ R("Y", 9), "loose", keep=True)
    # the heap it ploughed up and came to rest on, across below its back
    H.earth(L, [(2.40, -1.05), (2.72, -.45), (2.75, .45), (2.35, 1.40)], .60, .58, seed=1, n=6 if lod else 12, m=3 if lod else 6)
    H.earth(L, [(-.65, .05), (.35, .05), (1.55, .10)], .80, .36, seed=4, n=4 if lod else 7, m=3 if lod else 6)
    H.earth(L, [(2.85, -2.55), (3.35, -2.40), (3.75, -2.10)], .42, .26, seed=2, n=4 if lod else 7, m=3 if lod else 5)
    H.earth(L, [(-3.05, -1.55), (-3.42, -1.15), (-3.15, -.60)], .30, .20, seed=3, n=4 if lod else 7, m=3 if lod else 5)
    H.slim(L, q.budget, **q.slim, say=f"falke lod{lod}")
    H.hand_over(L, b)


# ------------------------------------------------------------------ Bastion
def bastion(b, lod=0):
    q = Level(lod)
    L = H.Lean("hulk_bastion", k=1.8, **(q.kw if lod else {**q.kw, "tol": .015, "small": .085, "border": .38}))
    mod, sp = H.mech_parts(L, "bastion")
    P = H.Pose(sp, (0, .35, .76), ("X", -14), ("Y", 3))
    P.turn("spine_lower", ("X", 10), ("Y", 2))
    P.turn("spine_upper", ("X", 20), ("Y", 8), ("Z", 4))
    P.turn("neck", ("X", 8))
    P.turn("head", ("X", 34), ("Y", 16), ("Z", 12))
    P.limb("thigh.R", "shin.R", "foot.R", (-1.55, -3.10, .62), (-1.6, -2, 6), back=True)
    P.face("foot.R", (0, -1, 0), UP, (-.55, -.45, 1), (0, 1, .4))
    P.limb("thigh.L", "shin.L", "foot.L", (1.25, -2.05, .78), (1.6, -4, 6), back=True)
    P.face("foot.L", (0, -1, 0), UP, (.20, -1, 0), UP)
    P.limb("upper_arm.L", "forearm.L", "hand.L", (1.35, -2.05, 2.35), (3.2, .2, 1.5))
    P.face("upper_arm.R", P.along("upper_arm.R"), (0, -1, 0), (-.30, -.10, -1), (0, -1, .1))
    P.face("forearm.R", P.along("forearm.R"), (0, -1, 0), (-.45, -.88, -.06), (-.6, .4, .8), at=(-2.55, -.95, .42))
    strike(L, ("spine_upper", "hatch"), (-.45, -4, 6.45), (-.42, 0, 6.45), .56, ry=.48, seed=4, n=11, depth=.45, lift=.42)
    strike(L, ("shoulder.R",), (-4, -.6, 7.6), (-1.7, 0, 6.9), .40, ry=.28, seed=3, n=9, through=True)
    strike(L, ("thigh.L",), (.9, -3, 3.8), (.75, 0, 3.8), .34, ry=.22, seed=6, n=9)
    strike(L, ("shin.R",), (-1.0, -4, 2.0), (-.9, 0, 1.9), .30, ry=.22, seed=8, n=9)
    P.apply(L.pieces)
    sh = T(2.95, -.35, 3.95) @ R("Z", 24) @ R("X", -13) @ R("Y", 5)
    plate = H.sub(L, mod.shield_upright, sh, "shield")
    back = sh.inverted()
    for p in plate:                    # eagle and crown stay whole, the laurel has fallen off
        c = back @ V(p["v"].mean(0))
        if {L.mats[i] for i in p["mats"]} <= {"gold", "brass"} and abs(c.x) < .62 and c.y < -.28:
            p["keep"] = c.z > -1.85
            p["v"] = p["v"] if p["keep"] else p["v"] * 0 - 9
    F = H.aimed(plate, sh @ V((.35, -4, -1.7)), sh @ V((.35, 0, -1.7)))[1]
    H.hole(L, plate, F, .34, ry=.24, seed=5, n=9)
    ham = H.turn_to((0, 0, 1), (1, 0, 0), (-.10, -1, -.03), (1, 0, .25))
    ham.translation = V((-2.75, -1.75, .30))
    H.sub(L, mod.hammer, ham, "hammer")
    body, _ = H.tree_of([p for p in L.pieces if p["slot"] in ("torso", "l_shoulder", "l_arm")])
    H.drape(L, body, (.55, -.65), (1.15, .85), (2.75, 1.15), (2.35, -.75), 5 if lod else 9, 5 if lod else 9, seed=8, rag=.35, off=.03)
    e = P.of("upper_arm.R") @ P.tab["forearm.R"][0]
    if not lod:
        H.cable(L, [e + V((.05, .05, .15)), e + V((.08, .02, -.20)), e + V((.02, -.08, -.62)), e + V((.10, -.16, -.95))], .040)
        H.cable(L, [e + V((-.06, -.05, .12)), e + V((-.10, -.10, -.22)), e + V((-.04, -.18, -.55))], .032, "copper", None)
        H.cable(L, [e + V((.0, .09, .10)), e + V((.0, .16, -.24)), e + V((.10, .18, -.42))], .028)
        c = P.of("spine_upper") @ V((-.42, -.72, 6.20))
        H.cable(L, [c + V((.10, .25, .05)), c + V((.05, -.10, .02)), c + V((.0, -.30, -.45)), c + V((-.10, -.34, -.95))], .038)
        H.cable(L, [c + V((-.15, .22, .05)), c + V((-.14, -.08, -.05)), c + V((-.20, -.22, -.55))], .030, "copper", None)
    for i, (x, y, z, yaw, pitch) in enumerate(((.25, -3.0, .10, 30, 10), (-.55, -2.0, .08, 200, -12), (3.0, -2.4, .10, 80, 16))):
        if i < (1 if lod else 3):
            H.sub(L, mod.PLATES[i], T(x, y, z) @ R("Z", yaw) @ R("X", pitch) @ R("Y", 9), "loose", keep=True)
    H.earth(L, [(-1.7, .10), (-.6, -.10), (.5, -.10), (1.6, .10)], 1.0, .60, seed=1, n=5 if lod else 9, m=3 if lod else 6)
    H.earth(L, [(1.9, -1.25), (3.0, -1.35), (4.1, -.75)], .55, .40, seed=2, n=4 if lod else 9, m=3 if lod else 5)
    H.earth(L, [(.55, -2.95), (1.45, -3.45), (2.25, -2.85)], .42, .30, seed=3, n=4 if lod else 8, m=3 if lod else 5)
    H.slim(L, q.budget, **q.slim, say=f"bastion lod{lod}")
    H.hand_over(L, b)


def far(fn):
    return lambda b: fn(b, 1)


ASSETS = {
    "hulk_klinge": Asset(klinge, material="hulk", budget=15000, ao=.45),
    "hulk_klinge_lod1": Asset(far(klinge), material="hulk", budget=3000, ao=.45),
    "hulk_falke": Asset(falke, material="hulk", budget=15000, ao=.60),
    "hulk_falke_lod1": Asset(far(falke), material="hulk", budget=3000, ao=.60),
    "hulk_bastion": Asset(bastion, material="hulk", budget=15000, ao=.80),
    "hulk_bastion_lod1": Asset(far(bastion), material="hulk", budget=3000, ao=.80),
}
