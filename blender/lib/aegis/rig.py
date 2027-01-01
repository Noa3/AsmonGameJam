"""Class skeletons and connector rings of the three player mechs.

All classes share the same bone names; only the landmarks differ. Limbs are modelled hanging
straight down and then turned into the A-pose rest position with `arm_matrix` / `leg_matrix`.
"""
import math
from dataclasses import dataclass, field

import bpy
from mathutils import Vector as V

from .geo import MIRROR, R, T


@dataclass
class Spec:
    name: str
    height: float
    hip: tuple            # left hip joint x, y, z
    knee_z: float
    ankle_z: float
    toe_y: float          # toe hinge, forward (-Y) of the ankle
    stance: float         # x of the ankle
    pelvis_z: float
    waist_z: float        # spine_lower head
    chest_z: float        # spine_upper head
    neck_z: float
    head_z: float
    crown_z: float
    shoulder: tuple       # arm joint x, y, z
    clav_x: float
    elbow_z: float        # in the hanging pose
    wrist_z: float
    hand_z: float         # finger tips
    core: tuple           # crystal centre
    hatch: tuple          # hatch hinge
    cape: list            # six points of the cape chain, top to bottom
    thrusters: dict       # name -> (point, direction)
    weapon: tuple         # grip centre relative to the wrist in the hanging pose
    arm_angle: float = 35.0
    rings: dict = field(default_factory=dict)   # connector -> (radius x, radius y, count)
    neck_ring_z: float = None                   # height of the neck connector; None: at the neck bone
    hip_socket: tuple = (-.50, -.10, 2.78)      # Klinge: where the scabbard hangs
    extra: dict = field(default_factory=dict)   # suit bones on the trunk: name -> (head, tail, parent)
    parents: dict = field(default_factory=dict)  # other parent for a shared bone: name -> bone of `extra`
    rams: dict = field(default_factory=dict)    # left rams, limb hanging: name -> (limb, barrel eye, rod eye, barrel bone, rod bone)

    # limbs are authored in the hanging/vertical pose and moved with these matrices
    def arm_matrix(self):
        x, y, z = self.shoulder
        return T(x, y, z) @ R("Y", -self.arm_angle) @ T(-x, -y, -z)

    def leg_matrix(self):
        x, y, z = self.hip
        a = math.degrees(math.atan2(self.stance - x, z - self.ankle_z))
        return T(x, y, z) @ R("Y", -a) @ T(-x, -y, -z)

    def foot_matrix(self):
        """Foot space: origin under the ankle on the ground, upright."""
        return T(self.stance, self.hip[1], 0)


KLINGE = Spec(
    "klinge", 5.0, hip=(.31, 0, 2.66), knee_z=1.62, ankle_z=.40, toe_y=-.30, stance=.36,
    pelvis_z=2.74, waist_z=2.98, chest_z=3.28, neck_z=3.93, head_z=4.08, crown_z=4.54,
    shoulder=(.58, .02, 3.72), clav_x=.20, elbow_z=3.06, wrist_z=2.50, hand_z=2.10,
    core=(0, -.37, 3.62), hatch=(0, -.26, 3.86),
    cape=[(0, .30, 3.84), (0, .42, 3.30), (0, .50, 2.70), (0, .56, 2.10), (0, .62, 1.50),
          (0, .68, .92)],
    thrusters={"thruster_back_L": ((.345, .46, 3.40), (.34, .62, -1)),
               "thruster_hip_L": ((.42, .20, 2.78), (.35, .45, -1))},
    weapon=(0, 0, -.25),
    rings={"neck": (.230, .230, 24), "arm": (.135, .135, 24), "hip": (.125, .125, 24),
           "mount": (.10, .10, 16)},
    # worn as a suit: her soles at 2.69 between the hip bearings, her eyes at 4.255 behind the slit of the visor
    neck_ring_z=4.150, hip_socket=(-.535, -.10, 2.78),
    extra={"visor": ((0, .035, 4.265), (0, -.065, 4.265), "head"),
           "chest_door_L": ((.372, -.268, 3.40), (.372, -.268, 3.50), "spine_upper"),
           "chest_door_R": ((-.372, -.268, 3.40), (-.372, -.268, 3.50), "spine_upper"),
           "belly_door": ((-.214, -.128, 3.02), (-.214, -.128, 3.12), "spine_lower"),
           "harness": ((0, .165, 4.03), (0, .065, 4.03), "spine_upper"),
           "skirt_front": ((0, -.285, 2.815), (0, -.285, 2.715), "pelvis"),
           "skirt_back": ((0, .250, 2.885), (0, .250, 2.785), "pelvis")},
    parents={"hatch": "chest_door_L", "trophy_mount_torso": "belly_door"},
    rams={"elbow": ("arm", (.58, -.095, 3.435), (.58, -.100, 2.925), "upper_arm.L", "forearm.L"),
          "knee": ("leg", (.31, .118, 2.010), (.31, .128, 1.455), "thigh.L", "shin.L")})

FALKE = Spec(
    "falke", 7.0, hip=(.29, 0, 4.04), knee_z=2.52, ankle_z=.62, toe_y=-.28, stance=.46,
    pelvis_z=4.20, waist_z=4.52, chest_z=4.84, neck_z=5.68, head_z=5.88, crown_z=6.44,
    shoulder=(.56, .02, 5.40), clav_x=.20, elbow_z=4.58, wrist_z=3.78, hand_z=3.22,
    core=(0, -.44, 5.28), hatch=(0, -.26, 5.56),
    cape=[(0, .27, 4.12), (0, .36, 3.46), (0, .44, 2.80), (0, .50, 2.14), (0, .54, 1.48),
          (0, .56, .82)],
    thrusters={"thruster_back_L": ((.21, .44, 4.98), (.22, .55, -1)),
               "thruster_shoulder_L": ((.62, .50, 5.84), (.35, .60, -1))},
    weapon=(0, 0, -.277),
    rings={"neck": (.16, .16, 24), "arm": (.145, .145, 24), "hip": (.17, .17, 24),
           "mount": (.11, .11, 16)})

BASTION = Spec(
    "bastion", 9.0, hip=(.70, 0, 4.60), knee_z=2.90, ankle_z=.80, toe_y=-.60, stance=1.04,
    pelvis_z=4.85, waist_z=5.30, chest_z=5.86, neck_z=7.14, head_z=7.34, crown_z=8.20,
    shoulder=(1.50, .04, 6.70), clav_x=.55, elbow_z=5.40, wrist_z=4.34, hand_z=3.40,
    core=(0, -.96, 6.62), hatch=(0, -.66, 7.10),
    cape=[(0, .86, 6.95), (0, 1.06, 6.05), (0, 1.18, 5.05), (0, 1.28, 4.05), (0, 1.38, 3.05),
          (0, 1.48, 1.95)],
    thrusters={"thruster_back_L": ((.82, 1.08, 5.96), (.28, .55, -1)),
               "thruster_chest_L": ((.80, -.58, 5.90), (.22, -.30, -1))},
    weapon=(0, 0, -.656), arm_angle=44.0,
    rings={"neck": (.28, .28, 24), "arm": (.32, .32, 24), "hip": (.38, .38, 24),
           "mount": (.22, .22, 16)})

SPECS = {s.name: s for s in (KLINGE, FALKE, BASTION)}


def bone_table(sp, mounts=None):
    """name -> (head, tail, parent, roll axis). Roll axis: bone Z points that way in rest pose.

    mounts: {slot: (point, normal, up)} (see the mech module's mounts()); each adds a
    trophy_mount_<slot> bone whose +Z (Godot) is the surface normal and +Y points up the limb.
    """
    A, L, F = sp.arm_matrix(), sp.leg_matrix(), sp.foot_matrix()
    k = sp.height / 5
    fwd = V((0, -1, 0))
    up = V((0, 0, 1))
    b = {}
    b["root"] = (V((0, 0, 0)), V((0, 0, .5 * k)), None, fwd)
    b["pelvis"] = (V((0, 0, sp.pelvis_z)), V((0, 0, sp.waist_z)), "root", fwd)
    b["spine_lower"] = (V((0, 0, sp.waist_z)), V((0, 0, sp.chest_z)), "pelvis", fwd)
    b["spine_upper"] = (V((0, 0, sp.chest_z)), V((0, 0, sp.neck_z)), "spine_lower", fwd)
    b["neck"] = (V((0, 0, sp.neck_z)), V((0, 0, sp.head_z)), "spine_upper", fwd)
    b["head"] = (V((0, 0, sp.head_z)), V((0, 0, sp.crown_z)), "neck", fwd)
    for n, (h, t, p) in sp.extra.items():
        b[n] = (V(h), V(t), p, fwd if abs(V(t).z - V(h).z) > .01 else up)
    h = V(sp.hatch)
    b["hatch"] = (h, h + V((0, -.25 * k, 0)), sp.parents.get("hatch", "spine_upper"), up)
    c = V(sp.core)
    b["socket_core"] = (c, c + V((0, -.15 * k, 0)), "hatch", up)
    cp = [V(p) for p in sp.cape]
    b["socket_cape"] = (cp[0], cp[0] + V((0, .12 * k, 0)),
                        "pelvis" if sp.name == "falke" else "spine_upper", up)
    for i in range(5):
        b[f"cape_{i + 1}"] = (cp[i], cp[i + 1], "socket_cape" if i == 0 else f"cape_{i}", fwd)

    x, y, z = sp.shoulder
    hx, hy, hz = sp.hip
    left = {
        "shoulder.L": (V((sp.clav_x, y, z)), V((x, y, z)), "spine_upper", fwd),
        "upper_arm.L": (V((x, y, z)), A @ V((x, y, sp.elbow_z)), "shoulder.L", fwd),
        "forearm.L": (A @ V((x, y, sp.elbow_z)), A @ V((x, y, sp.wrist_z)), "upper_arm.L", fwd),
        "hand.L": (A @ V((x, y, sp.wrist_z)), A @ V((x, y, sp.hand_z)), "forearm.L", fwd),
        "thigh.L": (V((hx, hy, hz)), L @ V((hx, hy, sp.knee_z)), "pelvis", fwd),
        "shin.L": (L @ V((hx, hy, sp.knee_z)), F @ V((0, 0, sp.ankle_z)), "thigh.L", fwd),
        "foot.L": (F @ V((0, 0, sp.ankle_z)), F @ V((0, sp.toe_y, .10 * k)), "shin.L", up),
        "toe.L": (F @ V((0, sp.toe_y, .10 * k)), F @ V((0, sp.toe_y - .25 * k, .06 * k)),
                  "foot.L", up),
    }
    for n, (p, d) in sp.thrusters.items():
        p, d = V(p), V(d).normalized()
        parent = {"thruster_back_L": "spine_upper", "thruster_hip_L": "pelvis",
                  "thruster_shoulder_L": "spine_upper", "thruster_chest_L": "spine_upper"}[n]
        left[n] = (p, p + d * .25 * k, parent, fwd)
    for n, (limb, p, q, pb, qb) in sp.rams.items():      # two bones per ram: barrel and rod look at each other
        M = A if limb == "arm" else L
        p, q = M @ V(p), M @ V(q)
        left[f"ram_{n}.L"] = (p, p.lerp(q, .3), pb, V((1, 0, 0)))
        left[f"rod_{n}.L"] = (q, q.lerp(p, .3), qb, V((1, 0, 0)))

    def mir(v):
        return V((-v.x, v.y, v.z))

    def other(n):
        if n and n.endswith(".L"):
            return n[:-2] + ".R"
        if n and n.endswith("_L"):
            return n[:-2] + "_R"
        return n
    for n, (a, t, p, r) in left.items():
        b[n] = (a, t, p, r)
    for n, (a, t, p, r) in left.items():
        b[other(n)] = (mir(a), mir(t), other(p), r)

    g = V((x, y, sp.wrist_z)) + V(sp.weapon)
    a, t = A @ g, A @ (g + V((0, -.25 * k, 0)))
    b["socket_weapon_R"] = (mir(a), mir(t), "hand.R", up)
    if sp.name == "klinge":
        q = V(sp.hip_socket)
        b["socket_hip_R"] = (q, q + V((-.16, .50, -1)).normalized() * .25, "pelvis", fwd)
    if sp.name == "falke":
        q = V((x + .05, y - .13, (sp.elbow_z + sp.wrist_z) / 2 + .04))
        b["socket_winch_L"] = (A @ q, A @ (q + V((.25, 0, 0))), "forearm.L", up)
    if sp.name == "bastion":
        # In front of the forearm. Upright and turned 20 degrees to the left when the arm hangs
        # (ModelReview pose "stand": upper arm 26 degrees in, forearm 14 degrees forward).
        M = (R("Y", 26) @ R("X", -14)).to_3x3().inverted()
        n = M @ V((.342, -.940, 0))
        q = A @ V((x, y, (sp.elbow_z + sp.wrist_z) / 2)) + n * .72
        b["socket_shield_L"] = (q, q + n * .45, "forearm.L", M @ up)
    for slot, (point, normal, up) in (mounts or {}).items():
        p = V(point)
        b[f"trophy_mount_{slot}"] = (p, p + V(up).normalized() * .10 * k, sp.parents.get(f"trophy_mount_{slot}", TROPHY_PARENT[slot]),
                                     V(normal).normalized())
    return b


def build_rig(sp, collection=None, mounts=None):
    arm = bpy.data.armatures.new(f"{sp.name}_skeleton")
    ob = bpy.data.objects.new(f"{sp.name}_skeleton", arm)
    (collection or bpy.context.scene.collection).objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, p, r) in bone_table(sp, mounts).items():
        e = arm.edit_bones.new(n)
        e.head, e.tail = h, t
        e.align_roll(r)
        if p:
            e.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.select_set(False)
    return ob


# -------------------------------------------------------------------- connector rings
def ring_frames(sp):
    """Connector name -> matrix (+Z leaves the torso) for the left side and the neck."""
    hx, hy, hz = sp.hip
    x, y, z = sp.shoulder
    rn = sp.rings
    return {
        "neck": T(0, .02 * sp.height / 5, sp.neck_ring_z or sp.neck_z),
        "arm": T(x - rn["arm"][0] * .62, y, z) @ R("Y", 90),
        "hip": T(hx, hy, hz + rn["hip"][0] * .55) @ R("X", 180),
        "mount": T(x - rn["arm"][0] * .9, y, z + rn["arm"][0] * 1.02),
    }


def guard_zones(sp):
    """(frame matrix, radius, depth) around every connector loop, both sides and the neck.

    Vertices inside stay protected from tearing: at least two ring loops of every connector.
    """
    out = []
    for name, F in ring_frames(sp).items():
        if name == "mount":
            continue
        r = sp.rings[name][0]
        rad, dep = 1.30 * r, .17 * r + .02
        out.append((F, rad, dep))
        if name in ("arm", "hip"):
            out.append((MIRROR @ F, rad, dep))
    return out


TROPHY_PARENT = {"torso": "spine_upper", "l_shoulder": "shoulder.L", "l_arm": "upper_arm.L",
                 "r_arm": "forearm.R", "l_leg": "shin.L", "r_leg": "shin.R"}


def ring_loop(sp, name, scale=1.0, dz=0.0):
    """The shared edge loop: points in the connector frame."""
    rx, ry, n = sp.rings[name]
    return [V((rx * scale * math.cos(2 * math.pi * k / n), ry * scale * math.sin(2 * math.pi * k / n),
               dz)) for k in range(n)]


def connector(b, sp, name, side, mat="dark", lap=.004):
    """Emit the two-ring quad band that ends on the shared loop.

    side 'torso': band outside the loop plus a lip that laps 4 mm over the joint.
    side 'part' : band inside the loop that continues 4 mm under the lip.
    Never tears (exposure 0): the band is the connector zone shared by all variants.
    """
    with b.expose(0), b.at(ring_frames(sp)[name]):
        r = sp.rings[name][0]
        if side == "torso":
            s = 1 + lap / r
            rings = [ring_loop(sp, name, 1.28, -.10 * r - .02), ring_loop(sp, name, 1.14, -.03 * r),
                     ring_loop(sp, name, 1.0, 0), ring_loop(sp, name, s, lap)]
        else:
            s = 1 - lap / r
            rings = [ring_loop(sp, name, s, -lap), ring_loop(sp, name, 1.0, 0),
                     ring_loop(sp, name, .985, .06 * r), ring_loop(sp, name, .95, .14 * r)]
        b.loft(rings, mat=mat, caps=(False, False))
