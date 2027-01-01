"""Test of the forward lean for the real mech study: in the spine (today) against in the hips.

blender/run.sh blender/concepts/reallean.py      prints triangle crossings and ram lengths for all six blockouts
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from realsheets import *
KEYS = ("stand", "stride", "stride'", "land", "launch", "glide", "boost", "light strike", "heavy wind", "heavy strike")
def hips(t, less=0.0):
    """Lean in the hips: pelvis takes the forward lean of the spine, the thighs turn back by it, the twist stays in the spine."""
    t = {k: tuple(v) for k, v in t.items()}
    lo, up = t.pop("spine_lower", (0, 0, 0)), t.get("spine_upper", (0, 0, 0))
    full = lo[0] + up[0]
    lean = max(0.0, full - less) if full > 0 else 0.0
    t["spine_upper"] = (0, up[1], 0)
    t["pelvis"] = (lean, 0, 0)
    for s in "LR":
        a = t.get("thigh." + s, (0, 0, 0))
        t["thigh." + s] = (a[0] - lean, a[1], a[2])
    if "head" in t:
        t["head"] = (t["head"][0] + (full - lean), 0, 0)
    return t
if __name__ == "__main__":
    for i in ("klinge_A", "klinge_B", "falke_A", "falke_B", "bastion_A", "bastion_B"):
        RV.reset()
        q = design(i); bl = build(q); rig = make_rig(q); b = bl["torso"]
        cloth = lambda b, p: any(b.mats[m] == "cloth_red" for m in set(p["mats"]))
        up = [(b, [p for p in b.pieces if p["bone"] in ("spine_upper", "hatch", "canopy") and not cloth(b, p)])]
        lo = [(b, [p for p in b.pieces if p["bone"] in ("pelvis", "spine_lower") and not cloth(b, p)])]
        lg = [(bl[n], [p for p in bl[n].pieces if p["bone"].startswith(("thigh", "shin"))]) for n in ("l_leg", "r_leg")]
        P = poses(q.cls)
        less = 30 if i == "falke_B" else 0
        def count(t):
            turn(rig, t); tr = []
            for nm, g in (("u", up), ("l", lo), ("g", lg)):
                obs = []
                for k, (bb, ps) in enumerate(g):
                    ob = sub_build(nm + str(k), ps, bb.mats).to_object(); ob.modifiers.new("rig", "ARMATURE").object = rig; obs.append(ob)
                bpy.context.view_layer.update(); AK.freeze(obs, Matrix.Identity(4)); tr.append(RP.tree_of(obs))
                for o in obs: bpy.data.objects.remove(o)
            return len(tr[0].overlap(tr[1])), len(tr[0].overlap(tr[2])), len(tr[1].overlap(tr[2]))
        hl = {}
        for tag, f in (("spine", lambda t: t), ("hips", lambda t: hips(t, less))):
            print("LEAN", i, tag, "hull:hip/hull:legs/hip:legs", ", ".join("%s %d/%d/%d" % ((n,) + count(f(P[n]))) for n in KEYS))
            for n in KEYS:
                turn(rig, f(P[n]))
                for l in q.links:
                    hl.setdefault((tag, l[0].rstrip("'")), []).append((joint_at(rig, l[3], l[4]) - joint_at(rig, l[1], l[2])).length)
        print("RAM", i, {"%s %s" % k: (round(min(v), 2), round(max(v), 2), "ratio %.2f" % (max(v) / min(v))) for k, v in hl.items() if k[1].startswith(("hip", "lean"))})
