"""Quick look at a mech class with live procedural materials (no bake).

usage: blender/run.sh blender/mechs/preview.py -- klinge out_dir [part ...]
"""
import importlib
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
from aegis import review as RV
from aegis import rig as RIG
from aegis.geo import MIRROR, Build

args = sys.argv[sys.argv.index("--") + 1:]
cls, out = args[0], args[1]
only = args[2:]
mod = importlib.import_module(cls)
sp = RIG.SPECS[cls]
RV.reset()
RV.use_gpu()
RV.studio(sp.height)
rig = RIG.build_rig(sp)


def make(name, fn, mirror=False):
    b = Build(name)
    if mirror:
        with b.mirrored():
            fn(b)
        for p in b.pieces:
            p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")
    else:
        fn(b)
    ob = b.to_object()
    ob.modifiers.new("rig", "ARMATURE").object = rig
    print(f"PART {name}: {b.tris()} tris, {len(b.pieces)} pieces")
    return ob


def torso(b):
    mod.torso(b)
    mod.torso_arm_rings(b)


parts = {"helm": (mod.helm, 0), "torso": (torso, 0), "l_shoulder": (mod.shoulder, 0), "r_shoulder": (mod.shoulder, 1),
         "l_arm": (getattr(mod, "arm_l", mod.arm), 0), "r_arm": (mod.arm, 1), "l_leg": (mod.leg, 0), "r_leg": (mod.leg, 1), "cape": (mod.cape, 0)}
obs = {}
for n, (f, m) in parts.items():
    if not only or n in only:
        obs[n] = make(n, f, m)
h = sp.height
RV.pose(rig, {"upper_arm.L": ("Y", sp.arm_angle - 9), "upper_arm.R": ("Y", -sp.arm_angle + 9)})
RV.pose(rig, {"forearm.L": ("X", -12), "forearm.R": ("X", -12)})
os.makedirs(out, exist_ok=True)
if not only:
    RV.person(h * .36, -.3)
    for nm, yaw in (("front", 0), ("q", -28), ("back", 155)):
        RV.shoot(f"{out}/{cls}_{nm}.png", (0, 0, h * .5), yaw=yaw, pitch=3, height=h, res=(1000, 1250), samples=40)
else:
    from mathutils import Vector as V
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.evaluated_get(dg).matrix_world @ V(c) for o in obs.values() for c in o.evaluated_get(dg).bound_box]
    lo = V([min(p[i] for p in pts) for i in range(3)])
    hi = V([max(p[i] for p in pts) for i in range(3)])
    size = max((hi - lo).z, (hi - lo).x * 1.0, (hi - lo).y)
    for nm, yaw, pitch in (("front", 0, 3), ("q", -35, 8), ("side", 90, 3), ("back", 150, 12)):
        RV.shoot(f"{out}/{'_'.join(only)}_{nm}.png", (lo + hi) / 2, yaw=yaw, pitch=pitch, height=size, res=(900, 900), samples=40)
