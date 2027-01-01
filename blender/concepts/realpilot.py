"""Kite inside the machines: her skinned mesh in the riding poses, and the room she needs (study `realmech.py`).

The poses are solved on her real skeleton (npc_pose.Pose, engine axes: x her left, y up, z front) and put on kite.glb. All
measures come from the posed mesh with jacket, harness gear, headset and hair, never from a drawn dummy.

usage: blender/run.sh blender/concepts/realpilot.py -- out_dir      (prints the pilot space, writes poses.png)
"""
import math
import os
import re
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "characters"))

import kite_rig as RG  # noqa: E402
import npc_pose as NP  # noqa: E402

# Layers between her and the outside, in metres: free space, padding, frame (rib and liner), armour plate.
FREE, PAD, FRAME, ARMOUR = .08, .03, .05, .02
WALL = PAD + FRAME + ARMOUR
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))            # engine axes -> Blender axes


def cockpit_pilot():
    """Riding pose of the finished cockpit, read from CockpitReview.gd so that both never drift apart."""
    t = open(os.path.join(ROOT, "game/scenes/test/CockpitReview.gd"), encoding="utf-8").read()
    num = r"(-?[\d.]+)"
    block = t[t.index("const PILOT := {"):t.index("const SHOTS")]
    return {m[0]: tuple(float(x) for x in m[1:]) for m in re.findall(rf'"(\w+)": Vector3\({num}, {num}, {num}\)', block)}


PILOT, PILOT_SHIFT = cockpit_pilot(), (0.0, -.065, -.030)
HAIR = {k: v for k, v in PILOT.items() if k.startswith("hair")}
FINGERS = {k: v for k, v in PILOT.items() if any(f in k for f in ("Thumb", "Index", "Middle", "Ring", "Little"))}


SUIT_SINK = .016                                           # soft knees: her hips are this much lower than in the A-pose
SUIT_HAIR = {"hair_sweep_1": (-7, -111, 39), "hair_sweep_2": (-7, -54, 18), "hair_sweep_3": (-40, 33, 21)}   # blown locks laid round the back of her head: none before the face, 3 cm to the shell


def solver(shift=(0, 0, 0), **trunk):
    """Pose object on Kite's own skeleton; trunk: turns of hips, spine, neck, head in degrees."""
    fig = SimpleNamespace(bones=RG.BONES, b=SimpleNamespace(hand=1.0))
    p = NP.Pose(fig)
    p.shift = np.array(shift, float)
    return p.turn(**trunk, **HAIR)


def leg(p, side, ankle, knee, pitch=0.0, yaw=0.0):
    """Ankle joint to a place; knee: direction in which the knee points; pitch: toes down."""
    R2 = p._limb(side + "UpperLeg", side + "LowerLeg", side + "Foot", np.array(ankle, float), np.array(knee, float), np.array((1., 0, 0)))
    sg = 1 if side == "Left" else -1
    p.q[side + "Foot"] = R2.T @ (NP.axis_rot((0, 1, 0), yaw * sg) @ NP.axis_rot((1, 0, 0), pitch))


def grips(p, at, fingers=(-.2, -.25, 1), thumb=(-.25, 1, .1), elbow=(.45, -1, -.25)):
    """Both hands on grips, mirrored. at, fingers, thumb, elbow for the left hand, engine axes."""
    for side, m in (("Left", 1), ("Right", -1)):
        M = np.array((m, 1, 1.))
        p.arm(side, np.array(at) * M, np.array(elbow) * M, np.array(fingers) * M, np.array(thumb) * M, curl="grip")
        for k, v in FINGERS.items():                       # the closed hand of the cockpit
            if k.startswith(side) and "Thumb" not in k:
                p.q[k] = NP.axis_rot((0, 1, 0), v[1]) @ NP.axis_rot((1, 0, 0), v[0]) @ NP.axis_rot((0, 0, 1), v[2])
    return p


def pose(name):
    """Named riding pose -> solved Pose. Heights are those of a standing Kite (hip joint .925, crown 1.75)."""
    if name == "seat":                                     # Bastion: saddle of the finished cockpit
        p = solver(PILOT_SHIFT)
        for k, v in PILOT.items():
            p.turn(**{k: v})
        return p
    if name == "half":                                     # Klinge: half standing in a harness, weight on a post and both soles
        p = solver((0, 0, 0), Hips=(6, 0, 0), Spine=(2, 0, 0), Chest=(1, 0, 0), Neck=(-4, 0, 0), Head=(-4, 0, 0))
        for side, m in (("Left", 1), ("Right", -1)):
            leg(p, side, (m * .135, .250, .060), (m * .10, .1, 1), pitch=6, yaw=4)
        return grips(p, (.215, 1.055, .330), elbow=(.25, -1, -.45))
    if name == "ride":                                     # Falke: lying forward over a tank pad, knees under her, feet behind
        p = solver((0, 0, 0), Hips=(38, 0, 0), Spine=(4, 0, 0), Chest=(2, 0, 0), Neck=(-15, 0, 0), Head=(-19, 0, 0))
        for side, m in (("Left", 1), ("Right", -1)):
            leg(p, side, (m * .140, .395, -.270), (m * .16, .0, 1), pitch=32, yaw=3)
        return grips(p, (.205, .985, .575), fingers=(-.15, -.35, 1), thumb=(-.35, .9, .3), elbow=(.35, -1, .1))
    if name == "prone":                                    # Falke B: on the belly, head in the nose
        p = solver((0, 0, 0), Hips=(66, 0, 0), Spine=(3, 0, 0), Chest=(0, 0, 0), Neck=(-25, 0, 0), Head=(-28, 0, 0))
        for side, m in (("Left", 1), ("Right", -1)):
            leg(p, side, (m * .125, .665, -.462), (m * .18, -.6, 1), pitch=50, yaw=3)
        return grips(p, (.200, .905, .700), fingers=(-.15, -.30, 1), thumb=(-.45, .85, .3), elbow=(.5, -1, .1))
    if name == "climb":                                    # on a ladder: rungs at 0, .30, .60 under her soles, wall .34 m in front
        p = solver((.0, -.10, .015), Hips=(10, 0, 0), Spine=(2, 0, 0), Neck=(-10, 0, 0), Head=(-16, 0, 0))
        leg(p, "Left", (.110, .092 + .60, .155), (.25, .2, 1), pitch=0, yaw=6)
        leg(p, "Right", (-.110, .092, .120), (-.1, 0, 1), pitch=8, yaw=4)
        p.arm("Left", (.20, 1.60, .315), (.5, -1, -.2), (-.2, .35, 1), (-1, .1, .2), curl="grip")
        p.arm("Right", (-.20, 1.30, .315), (-.5, -1, -.3), (.2, .2, 1), (1, .1, .2), curl="grip")
        return p
    if name == "enter":                                    # standing on the sill, one leg inside, hands on the rail above
        p = solver((.0, -.03, .02), Hips=(22, 0, 0), Spine=(8, 0, 0), Chest=(4, 0, 0), Neck=(-6, 0, 0), Head=(-10, 0, 0))
        leg(p, "Left", (.125, .092 + .34, .44), (.10, .5, 1), pitch=0)
        leg(p, "Right", (-.110, .092, -.04), (-.1, 0, 1), pitch=6, yaw=5)
        p.arm("Left", (.27, 1.52, .52), (.5, -1, 0), (.0, .35, 1), (-1, .1, .2), curl="grip")
        p.arm("Right", (-.27, 1.40, .48), (-.5, -1, 0), (.0, .35, 1), (1, .1, .2), curl="grip")
        return p
    if name == "sill":                                     # sitting in the opening, face outwards: the turn before she slides in backwards
        p = solver((0, 0, 0), Hips=(14, 0, 0), Spine=(5, 0, 0), Chest=(3, 0, 0), Neck=(0, 0, 0), Head=(-8, 10, 0))
        leg(p, "Left", (.150, .50, .400), (.15, .6, 1), pitch=12, yaw=6)
        leg(p, "Right", (-.130, .40, .330), (-.15, .6, 1), pitch=18, yaw=6)
        return grips(p, (.385, 1.30, .165), fingers=(.25, .1, 1), thumb=(-.2, 1, .0), elbow=(.6, -1, -.5))
    if name == "suit":                                     # Klinge worn as a suit: upright, knees soft, forearms down in the follower sleeves
        p = solver((0, 0, 0), Hips=(2, 0, 0), Spine=(0, 0, 0), Chest=(-1, 0, 0), Neck=(1, 0, 0), Head=(1, 0, 0),
                   LeftShoulder=(0, 0, -5), RightShoulder=(0, 0, 5))
        p.turn(**SUIT_HAIR)
        for side, m in (("Left", 1), ("Right", -1)):
            leg(p, side, (m * .060, .092 + SUIT_SINK, -.020), (m * .05, .0, 1), pitch=0, yaw=1)
        return grips(p, (.238, .868, .180), fingers=(-.16, -.62, 1), thumb=(-.45, .9, .55), elbow=(.55, -1, -.55))
    if name == "suit_climb":                               # Klinge: steps at 1.59 and 1.96 m beside the tabard, both hands on the rails at the sill; origin KlingeSuit.CLIMB
        p = solver((.0, -.10, -.103), Hips=(13.8, 0, 4), Spine=(2, 0, -2), Neck=(-8, 0, 0), Head=(-16, 0, 0))
        leg(p, "Right", (-.112, .096, .300), (-.40, .07, 1), pitch=4, yaw=4)
        leg(p, "Left", (-.088, .092 + .382, .377), (-.55, .51, 1), pitch=0, yaw=2)
        p.arm("Left", (.320, 1.345, .377), (.5, -1, -.1), (-.1, .2, 1), (-.2, 1, .1), curl="grip")
        p.arm("Right", (-.060, 1.345, .377), (-.6, -1, -.3), (.1, .2, 1), (.2, 1, .1), curl="grip")
        return p
    if name == "suit_step":                                # right foot on the hip step, left foot on the sill, hands on the fixed collar; origin KlingeSuit.STEP
        p = solver((.058, -.055, -.008), Hips=(17.8, 0, 0), Spine=(5, 0, 0), Chest=(3, 0, 0), Neck=(-6, 0, 0), Head=(-10, 0, 0))
        leg(p, "Right", (-.120, .095, .202), (-1.31, .16, 1), pitch=6, yaw=4)
        leg(p, "Left", (.040, .092 + .294, .187), (-.58, .25, 1), pitch=0, yaw=4)
        p.arm("Left", (.315, 1.375, .307), (.7, -1, 0), (-.1, .35, 1), (-1, .1, .2), curl="relax")
        p.arm("Right", (-.155, 1.375, .307), (-.7, -1, 0), (.1, .35, 1), (1, .1, .2), curl="relax")
        return p
    raise KeyError(name)


# ------------------------------------------------------------------ mesh
def material():
    m = bpy.data.materials.get("kite_toon")
    if m:
        return m
    m = bpy.data.materials.new("kite_toon")
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "Color"
    ga = nt.nodes.new("ShaderNodeGamma")                   # the model stores sRGB values
    ga.inputs[1].default_value = 2.2
    nt.links.new(at.outputs[0], ga.inputs[0])
    nt.links.new(ga.outputs[0], bs.inputs["Base Color"])
    nt.links.new(ga.outputs[0], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = .10     # she must stay readable inside a dark hull
    bs.inputs["Roughness"].default_value = .62
    return m


def kite(name, place=Matrix.Identity(4), label="kite"):
    """Kite's mesh in a pose as plain objects. `place`: matrix of her own origin (floor between her feet when standing)."""
    p = pose(name) if isinstance(name, str) else name
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "game/assets/models/characters/kite.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.type == "ARMATURE")
    for n, q in p.q.items():
        pb = rig.pose.bones.get(n)
        if pb is None:
            continue
        r = (C @ Matrix(q.tolist()) @ C.transposed()).to_quaternion()
        g = pb.bone.matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = g.inverted() @ r @ g
        if n == "Hips":
            pb.location = g.inverted() @ (C @ V(p.shift))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in new:
        if o.type != "MESH" or not any(m.type == "ARMATURE" for m in o.modifiers):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        me.transform(place @ o.matrix_world)
        ob = bpy.data.objects.new(label + "_" + o.name, me)
        me.materials.clear()
        me.materials.append(material())
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        bpy.context.scene.collection.objects.link(ob)
        ob["pilot"] = True
        out.append(ob)
    for o in new:
        bpy.data.objects.remove(o)
    marks = {n: place @ (C @ V(p.glob(n)[1])) for n in RG.BONES}
    marks["eye"] = (marks["LeftEye"] + marks["RightEye"]) / 2
    for s in ("Left", "Right"):
        R, o = p.glob(s + "Hand")
        m = np.array((1 if s == "Left" else -1, 1, 1.))
        marks[s + "Grip"] = place @ (C @ V(o + R @ (NP.g3(RG.H_D) * m * .060 - NP.g3(RG.H_B) * m * .030)))
        marks[s + "GripAxis"] = (place.to_3x3() @ (C @ V(R @ (NP.g3(RG.H_T) * m)))).normalized()
        R, o = p.glob(s + "Foot")
        marks[s + "Sole"] = place @ (C @ V(o + R @ np.array((0, -.092, .06))))
        marks[s + "SoleUp"] = (place.to_3x3() @ (C @ V(R @ np.array((0, 1., 0))))).normalized()
        marks[s + "SoleFwd"] = (place.to_3x3() @ (C @ V(R @ np.array((0, 0, 1.))))).normalized()
    return out, marks


def points(obs, skip=()):
    return np.concatenate([np.array([tuple(v.co) for v in o.data.vertices]) for o in obs if not any(s in o.name for s in skip)])


def room(name, P, hair=True):
    """Bounds of the pose and the smallest box for a chest around it."""
    lo, hi = P.min(0), P.max(0)
    d = hi - lo
    wall = 2 * (FREE + WALL)
    print(f"PILOT {name}: body {d[0]:.2f} w x {d[2]:.2f} h x {d[1]:.2f} d; inner {d[0] + 2 * FREE:.2f} x {d[2] + 2 * FREE:.2f} x {d[1] + 2 * FREE:.2f}; "
          f"smallest chest {d[0] + wall:.2f} w x {d[2] + wall:.2f} h x {d[1] + wall:.2f} d")
    return lo, hi


def slices(P, step=.15):
    """Half width, front and back of the body per height: what a hull section has to clear."""
    z0, z1 = P[:, 2].min(), P[:, 2].max()
    rows = []
    n = max(1, int(math.ceil((z1 - z0) / step)))
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        q = P[(P[:, 2] >= a) & (P[:, 2] <= b)]
        if len(q):
            rows.append(((a + b) / 2, np.abs(q[:, 0]).max(), q[:, 1].min(), q[:, 1].max()))
    return rows


def tree_of(obs):
    vs, fs = [], []
    for o in obs:
        k = len(vs)
        mw = o.matrix_world
        vs += [tuple(mw @ v.co) for v in o.data.vertices]
        fs += [[i + k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


if __name__ == "__main__":
    from aegis import review as RV
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    RV.reset()
    RV.use_gpu()
    RV.studio(2.2, 1.2)
    for i, n in enumerate(("half", "ride", "prone", "seat", "climb", "enter")):
        obs, marks = kite(n)
        P = points(obs)
        room(n, P)
        print("  eye", [round(x, 3) for x in marks["eye"]], "grip", [round(x, 3) for x in marks["LeftGrip"]], "sole", [round(x, 3) for x in marks["LeftSole"]],
              "hips", [round(x, 3) for x in marks["Hips"]])
        for z, w, f, b in slices(P):
            print(f"   z {z:.2f} half width {w:.3f} front {f:.3f} back {b:.3f}")
        for o in obs:
            o.matrix_world = Matrix.Translation(((i - 2.5) * 1.35, 0, 0)) @ Matrix.Rotation(math.radians(62), 4, "Z")
    RV.shoot(f"{out}/poses.png", (0, 0, .95), yaw=0, pitch=4, height=2.3, res=(1800, 540), samples=24, lens=110)
