"""Measures the trophy mounts of a player mech in the exported files.

usage: blender/run.sh blender/mechs/check_mounts.py -- klinge [falke bastion klinge:alt1]
The axes of a bone are always at right angles, so they alone prove nothing: a wrong `up` turns the bone away from the
surface instead. This compares bone +Z and +Y with the seat in the part's mesh, and the bone's place with its surface.
"""
import sys

import numpy as np

from aegis import rig as RIG
from aegis import ship as SH


def bones(path):
    g = SH.read_glb(path)
    out = {}

    def walk(i, M):
        n = g["nodes"][i]
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = r * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        out[n.get("name", i)] = M = M @ m
        for c in n.get("children", ()):
            walk(c, M)
    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return out


def triangles(path):
    g = SH.read_glb(path)
    return np.concatenate([SH.accessor(g, p["attributes"]["POSITION"])[SH.accessor(g, p["indices"]).ravel()].reshape(-1, 3, 3)
                           for m in g["meshes"] for p in m["primitives"]]).astype(float)


def first_hit(t, o, d):
    """(distance, face normal) of the first triangle that faces the ray."""
    e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    h = np.cross(d, e2)
    a = (e1 * h).sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = o - t[:, 0]
        u = (s * h).sum(1) / a
        q = np.cross(s, e1)
        v = (q @ d) / a
        w = (e2 * q).sum(1) / a
    ok = (a > 1e-12) & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (w > 0)
    if not ok.any():
        return None
    i = np.where(ok, w, 9e9).argmin()
    n = np.cross(e1[i], e2[i])
    return w[i], n / np.linalg.norm(n)


bad = 0
for cls in sys.argv[sys.argv.index("--") + 1:]:
    cls, _, variant = cls.partition(":")
    k = RIG.SPECS[cls].height / 5
    B = bones(f"{SH.GAME}/parts/{cls}/{cls}_skeleton.glb")
    for slot in RIG.TROPHY_PARENT:
        M = B[f"trophy_mount_{slot}"]
        t = triangles(f"{SH.GAME}/parts/{cls}/{slot}/{variant or 'default'}.glb")
        x, y, z, o = (M[:3, i] for i in range(4))
        hits = [first_hit(t, o + (x * a + y * b) * .07 * k + z * .12 * k, -z) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        if any(h is None for h in hits):
            print("MOUNT FAIL", cls, slot, "no surface below the bone")
            bad += 1
            continue
        n = sum(h[1] for h in hits)
        n /= np.linalg.norm(n)
        gap = .12 * k - hits[0][0]           # height of the surface above the bone, should be about -6 mm
        ok = z @ n > .995 and abs(y @ n) < .06 and abs(gap) < .015 * k
        bad += not ok
        print("MOUNT", "ok  " if ok else "FAIL", cls, slot, f"bone Z.Y {z @ y:+.3f}  bone Z.surface normal {z @ n:.3f}  "
              f"up.surface normal {y @ n:+.3f}  surface {gap * 1000:+.0f} mm from the bone")
print("MOUNTS", "all sit on their seats" if not bad else f"{bad} wrong")
