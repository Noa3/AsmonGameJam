"""Skeleton of Kite: names of Godot's SkeletonProfileHumanoid, plus hair, jacket, pendant and visor chains.

Rest pose: A-pose, arms 45 degrees down. Everything faces -Y, her left hand is +X.
"""
import numpy as np

import kite_face as FACE

ARM = np.array([.7071, 0., -.7071])            # direction of the upper arm
SHOULDER = np.array([.150, .012, 1.408])
L_UP, L_LOW, L_HAND = .262, .232, .085
ELBOW = SHOULDER + ARM * L_UP
FORE = np.array([.690, -.10, -.717])
FORE /= np.linalg.norm(FORE)                   # the forearm bends a little to the front
WRIST = ELBOW + FORE * L_LOW
# hand frame: along the fingers, towards the thumb, out of the back of the hand
H_D = FORE
H_B = np.array([.72, -.0, .69])
H_B = H_B - H_D * (H_B @ H_D)
H_B /= np.linalg.norm(H_B)
H_T = np.cross(H_B, H_D)
if H_T[1] > 0:
    H_T = -H_T


def hand(d, t=0., b=0.):
    """Point in the left hand: d along, t towards the thumb, b towards the back of the hand (metres)."""
    return WRIST + H_D * d + H_T * t + H_B * b


# finger: root (d, t, b), lengths of the three bones, spread towards the thumb, curl per joint in degrees
FINGERS = {
    "Index": ((.088, .0265, .003), (.039, .024, .020), .07, (10, 14, 10)),
    "Middle": ((.091, .0085, .005), (.043, .027, .021), .01, (12, 16, 12)),
    "Ring": ((.088, -.0095, .003), (.039, .025, .020), -.05, (14, 18, 12)),
    "Little": ((.081, -.0265, -.001), (.031, .019, .018), -.13, (16, 18, 12)),
}


def finger_path(name):
    """Four joints of a finger in the world."""
    root, L, spread, curl = FINGERS[name]
    p = [hand(*root)]
    a = 0.
    for l, c in zip(L, curl):
        a += np.radians(c)
        d = H_D * np.cos(a) + H_T * spread * np.cos(a) - H_B * np.sin(a)
        p.append(p[-1] + d / np.linalg.norm(d) * l)
    return p


def thumb_path():
    p = [hand(.022, .020, -.006)]
    for (d, t, b), l in zip(((.62, .74, -.30), (.84, .48, -.26), (.95, .22, -.20)), (.040, .030, .024)):
        v = H_D * d + H_T * t + H_B * b
        p.append(p[-1] + v / np.linalg.norm(v) * l)
    return p


HEAD = np.array([0., .004, 1.497])
BONES = {
    "Root": ((0, 0, 0), (0, 0, .20), None),
    "Hips": ((0, .005, .965), (0, .005, 1.06), "Root"),
    "Spine": ((0, .005, 1.06), (0, .0, 1.17), "Hips"),
    "Chest": ((0, .0, 1.17), (0, .006, 1.285), "Spine"),
    "UpperChest": ((0, .006, 1.285), (0, .018, 1.430), "Chest"),
    "Neck": ((0, .018, 1.430), tuple(HEAD), "UpperChest"),
    "Head": (tuple(HEAD), (0, .0, 1.75), "Neck"),
    "Jaw": ((0, -.014, 1.560), (0, -.090, 1.478), "Head"),
}
LEG = {"UpperLeg": ((.082, .006, .925), (.089, -.002, .500)), "LowerLeg": ((.089, -.002, .500), (.094, .020, .092)),
       "Foot": ((.094, .020, .092), (.099, -.090, .026)), "Toes": ((.099, -.090, .026), (.101, -.155, .024))}


def _side(s, name):
    m = np.array([1. if s == "Left" else -1., 1, 1])

    def q(p):
        return tuple(np.asarray(p, float) * m)
    B = BONES
    B[s + "Eye"] = (q(FACE.EYE_BONE), q(FACE.EYE_TIP), "Head", (0, 0, 1))
    B[s + "Shoulder"] = (q((.022, .012, 1.412)), q(SHOULDER), "UpperChest")
    B[s + "UpperArm"] = (q(SHOULDER), q(ELBOW), s + "Shoulder")
    B[s + "LowerArm"] = (q(ELBOW), q(WRIST), s + "UpperArm")
    B[s + "Hand"] = (q(WRIST), q(hand(L_HAND)), s + "LowerArm")
    t = thumb_path()
    for k, n in enumerate(("Metacarpal", "Proximal", "Distal")):
        B[f"{s}Thumb{n}"] = (q(t[k]), q(t[k + 1]), s + "Hand" if k == 0 else f"{s}Thumb{('Metacarpal', 'Proximal')[k - 1]}")
    for f in FINGERS:
        p = finger_path(f)
        for k, n in enumerate(("Proximal", "Intermediate", "Distal")):
            B[f"{s}{f}{n}"] = (q(p[k]), q(p[k + 1]), s + "Hand" if k == 0 else f"{s}{f}{('Proximal', 'Intermediate')[k - 1]}")
    parent = "Hips"
    for n, (a, b) in LEG.items():
        B[s + n] = (q(a), q(b), parent)
        parent = s + n


for _s in ("Left", "Right"):
    _side(_s, _s)

import kite_hair as _HAIR  # noqa: E402

_HAIR.bones(BONES)


def _later():
    import kite_gear
    import kite_headset
    import kite_jacket
    for m in (kite_jacket, kite_gear, kite_headset):
        m.bones(BONES)


_later()
