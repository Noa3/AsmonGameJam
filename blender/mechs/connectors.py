"""Writes blender/shared/connector_<class>.blend and proves that parts end on the shared loops.

usage: blender/run.sh blender/mechs/connectors.py
"""
import glob
import os
import sys

import bpy
import numpy as np

from aegis import review as RV
from aegis import rig as RIG
from aegis import ship as SH
from aegis.geo import MIRROR, Build

PAIRS = {"neck": ("helm", "torso"), "arm": ("arm", "torso"), "hip": ("leg", "torso")}
bad = 0
for cls, sp in RIG.SPECS.items():
    RV.reset()
    loops = {}
    for name, m in RIG.ring_frames(sp).items():
        pts = [m @ p for p in RIG.ring_loop(sp, name)]
        for side, mm in (("L", None), ("R", MIRROR)):
            if name == "neck" and side == "R":
                continue
            q = [mm @ p if mm else p for p in pts]
            key = name if name == "neck" else f"{name}_{side}"
            loops[key] = np.array([tuple(p) for p in q])
            me = bpy.data.meshes.new(key)
            n = len(q)
            me.from_pydata([tuple(p) for p in q], [(i, (i + 1) % n) for i in range(n)], [])
            ob = bpy.data.objects.new(f"connector_{key}", me)
            bpy.context.scene.collection.objects.link(ob)
    SH.save_blend(f"shared/connector_{cls}")
    for name, (part, _) in PAIRS.items():
        for side in ("",) if name == "neck" else ("L", "R"):
            key = name + (f"_{side}" if side else "")
            slots = [f"{side.lower()}_{part}" if side else part, "torso"]
            for slot in slots:
                for f in sorted(glob.glob(f"{SH.GAME}/parts/{cls}/{slot}/*.glb")):
                    if "cape" in f or "boiler" in f or "_lod" in f or "_inner" in f:
                        continue
                    g = SH.read_glb(f)
                    x = np.concatenate([SH.accessor(g, p["attributes"]["POSITION"]) for m in g["meshes"] for p in m["primitives"]])
                    x = np.stack([x[:, 0], -x[:, 2], x[:, 1]], 1)          # back to Blender axes
                    d = np.array([np.abs(x - p).max(1).min() for p in loops[key]])
                    ok = d.max() < 2e-5
                    bad += not ok
                    print("LOOP", "ok  " if ok else "FAIL", cls, key, os.path.relpath(f, SH.GAME), f"max gap {d.max() * 1000:.4f} mm")
print("CONNECTORS", "all parts share their loops" if not bad else f"{bad} parts do not match")
sys.exit(1 if bad else 0)
