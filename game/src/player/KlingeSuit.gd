class_name KlingeSuit
extends RefCounted
## Klinge worn as a suit: how it opens, where Kite stands in it and how she gets in. Engine axes of the model: x = the
## mech's left, y up, z front. MechModel.set_suit_open(0..1) shows the inside (mesh suit_inner) and calls apply_open.
## The poses come from blender/concepts/realpilot.py (`blender/run.sh blender/mechs/suit_fit.py -- klinge gd suit`).

## bone: turn in degrees about the model axes when open, part of the way 0..1 in which it moves. Order: visor, left leaf with
## the crystal, right leaf, belly door, shoulder bars. Closing runs backwards.
const OPEN := {
	"visor": [Vector3(-76, 0, 0), 0.00, 0.35],
	"chest_door_L": [Vector3(0, 98, 0), 0.15, 0.65],
	"chest_door_R": [Vector3(0, -98, 0), 0.30, 0.80],
	"belly_door": [Vector3(0, -112, 0), 0.45, 0.90],
	"harness": [Vector3(-72, 0, 0), 0.65, 1.00],
}

## Her origin (floor between her feet) in the closed suit; it moves with the hips.
const INSIDE := Vector3(0.0, 2.676, -0.022)
## On the steps of the left leg and on the last step before the sill, face to the machine.
const CLIMB := Vector3(0.130, 1.587, 0.675)
const STEP := Vector3(0.080, 2.705, 0.472)

const IN_SHIFT := Vector3(0.0, 0.0, 0.0)
const IN_POSE := {
	"Hips": Vector3(2.0, 0.0, 0.0), "Chest": Vector3(-1.0, 0.0, 0.0), "Neck": Vector3(1.0, 0.0, 0.0), "Head": Vector3(1.0, 0.0, 0.0),
	"LeftShoulder": Vector3(0.0, 0.0, -5.0), "LeftUpperArm": Vector3(-9.9, -12.3, -22.7), "LeftLowerArm": Vector3(3.0, -3.7, 0.3),
	"LeftHand": Vector3(-28.2, -34.9, 4.7), "LeftThumbProximal": Vector3(-11.2, 17.7, -23.4), "LeftThumbDistal": Vector3(1.3, -2.0, -23.9),
	"LeftIndexProximal": Vector3(1.5, -4.8, -51.8), "LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8), "LeftIndexDistal": Vector3(1.5, -3.0, -33.9),
	"LeftMiddleProximal": Vector3(1.5, -5.1, -55.0), "LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7), "LeftMiddleDistal": Vector3(1.5, -3.2, -35.9),
	"LeftRingProximal": Vector3(1.4, -5.4, -58.1), "LeftRingIntermediate": Vector3(0.8, -6.8, -73.7), "LeftRingDistal": Vector3(1.6, -3.4, -37.9),
	"LeftLittleProximal": Vector3(1.3, -5.7, -61.2), "LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6), "LeftLittleDistal": Vector3(1.6, -3.6, -40.0),
	"LeftUpperLeg": Vector3(-11.1, 3.1, -2.6), "LeftLowerLeg": Vector3(18.5, 0.3, 0.3), "LeftFoot": Vector3(-9.4, -2.0, 2.5),
	"RightShoulder": Vector3(0.0, 0.0, 5.0), "RightUpperArm": Vector3(-9.9, 12.3, 22.7), "RightLowerArm": Vector3(3.0, 3.7, -0.3),
	"RightHand": Vector3(-28.2, 34.9, -4.7), "RightThumbProximal": Vector3(-11.2, -17.7, 23.4), "RightThumbDistal": Vector3(1.3, 2.0, 23.9),
	"RightIndexProximal": Vector3(1.5, 4.8, 51.8), "RightIndexIntermediate": Vector3(1.2, 6.1, 65.8), "RightIndexDistal": Vector3(1.5, 3.0, 33.9),
	"RightMiddleProximal": Vector3(1.5, 5.1, 55.0), "RightMiddleIntermediate": Vector3(1.0, 6.5, 69.7), "RightMiddleDistal": Vector3(1.5, 3.2, 35.9),
	"RightRingProximal": Vector3(1.4, 5.4, 58.1), "RightRingIntermediate": Vector3(0.8, 6.8, 73.7), "RightRingDistal": Vector3(1.6, 3.4, 37.9),
	"RightLittleProximal": Vector3(1.3, 5.7, 61.2), "RightLittleIntermediate": Vector3(0.6, 7.2, 77.6), "RightLittleDistal": Vector3(1.6, 3.6, 40.0),
	"RightUpperLeg": Vector3(-11.1, -3.1, 2.6), "RightLowerLeg": Vector3(18.5, -0.3, -0.3), "RightFoot": Vector3(-9.4, 2.0, -2.5),
	"hair_sweep_1": Vector3(-7.0, -111.0, 39.0), "hair_sweep_2": Vector3(-7.0, -54.0, 18.0), "hair_sweep_3": Vector3(-40.0, 33.0, 21.0),
}

const CLIMB_SHIFT := Vector3(0.0, -0.1, -0.103)
const CLIMB_POSE := {
	"Hips": Vector3(13.8, 0.0, 4.0), "Spine": Vector3(2.0, 0.0, -2.0), "Neck": Vector3(-8.0, 0.0, 0.0), "Head": Vector3(-16.0, 0.0, 0.0),
	"LeftUpperArm": Vector3(-72.9, 37.0, -36.6), "LeftLowerArm": Vector3(-57.7, -43.4, -0.3), "LeftHand": Vector3(19.3, 19.1, -20.8),
	"LeftThumbProximal": Vector3(-11.2, 17.7, -23.4), "LeftThumbDistal": Vector3(1.3, -2.0, -23.9), "LeftIndexProximal": Vector3(1.5, -4.8, -51.8),
	"LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8), "LeftIndexDistal": Vector3(1.5, -3.0, -33.9), "LeftMiddleProximal": Vector3(1.5, -5.1, -55.0),
	"LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7), "LeftMiddleDistal": Vector3(1.5, -3.2, -35.9), "LeftRingProximal": Vector3(1.4, -5.4, -58.1),
	"LeftRingIntermediate": Vector3(0.8, -6.8, -73.7), "LeftRingDistal": Vector3(1.6, -3.4, -37.9), "LeftLittleProximal": Vector3(1.3, -5.7, -61.2),
	"LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6), "LeftLittleDistal": Vector3(1.6, -3.6, -40.0), "LeftUpperLeg": Vector3(-69.3, -173.5, 148.7),
	"LeftLowerLeg": Vector3(76.8, 3.9, 3.3), "LeftFoot": Vector3(18.4, 28.6, 1.1), "RightUpperArm": Vector3(-64.3, 50.4, -12.4),
	"RightLowerArm": Vector3(-52.6, 88.1, -33.1), "RightHand": Vector3(22.0, -46.9, -28.4), "RightThumbProximal": Vector3(-11.2, -17.7, 23.4),
	"RightThumbDistal": Vector3(1.3, 2.0, 23.9), "RightIndexProximal": Vector3(1.5, 4.8, 51.8), "RightIndexIntermediate": Vector3(1.2, 6.1, 65.8),
	"RightIndexDistal": Vector3(1.5, 3.0, 33.9), "RightMiddleProximal": Vector3(1.5, 5.1, 55.0), "RightMiddleIntermediate": Vector3(1.0, 6.5, 69.7),
	"RightMiddleDistal": Vector3(1.5, 3.2, 35.9), "RightRingProximal": Vector3(1.4, 5.4, 58.1), "RightRingIntermediate": Vector3(0.8, 6.8, 73.7),
	"RightRingDistal": Vector3(1.6, 3.4, 37.9), "RightLittleProximal": Vector3(1.3, 5.7, 61.2), "RightLittleIntermediate": Vector3(0.6, 7.2, 77.6),
	"RightLittleDistal": Vector3(1.6, 3.6, 40.0), "RightUpperLeg": Vector3(-44.4, -28.5, 15.5), "RightLowerLeg": Vector3(2.1, 0.0, -0.2),
	"RightFoot": Vector3(34.3, 19.2, -0.5), "hair_sweep_1": Vector3(0.0, -18.0, 38.0), "hair_sweep_2": Vector3(0.0, -6.0, 22.0),
	"hair_sweep_3": Vector3(0.0, 0.0, 14.0),
}

const STEP_SHIFT := Vector3(0.058, -0.055, -0.008)
const STEP_POSE := {
	"Hips": Vector3(17.8, 0.0, 0.0), "Spine": Vector3(5.0, 0.0, 0.0), "Chest": Vector3(3.0, 0.0, 0.0), "Neck": Vector3(-6.0, 0.0, 0.0),
	"Head": Vector3(-10.0, 0.0, 0.0), "LeftUpperArm": Vector3(-61.7, 96.7, -77.1), "LeftLowerArm": Vector3(-44.4, -161.6, 82.7),
	"LeftHand": Vector3(42.4, -12.8, -56.5), "LeftThumbProximal": Vector3(-3.7, 4.2, -5.9), "LeftThumbDistal": Vector3(0.4, -0.5, -6.4),
	"LeftIndexProximal": Vector3(0.8, -1.1, -13.9), "LeftIndexIntermediate": Vector3(1.0, -1.5, -17.9), "LeftIndexDistal": Vector3(0.6, -0.8, -10.0),
	"LeftMiddleProximal": Vector3(0.9, -1.2, -14.8), "LeftMiddleIntermediate": Vector3(1.1, -1.6, -19.0), "LeftMiddleDistal": Vector3(0.7, -0.8, -10.6),
	"LeftRingProximal": Vector3(0.9, -1.3, -15.6), "LeftRingIntermediate": Vector3(1.1, -1.7, -20.1), "LeftRingDistal": Vector3(0.7, -0.9, -11.1),
	"LeftLittleProximal": Vector3(1.0, -1.3, -16.4), "LeftLittleIntermediate": Vector3(1.2, -1.8, -21.2), "LeftLittleDistal": Vector3(0.7, -0.9, -11.7),
	"LeftUpperLeg": Vector3(-79.1, -110.7, 82.1), "LeftLowerLeg": Vector3(84.8, 169.9, 169.1), "LeftFoot": Vector3(-17.5, 35.2, -13.8),
	"RightUpperArm": Vector3(-73.1, -91.3, 78.2), "RightLowerArm": Vector3(-43.7, 173.2, -88.5), "RightHand": Vector3(63.9, 8.6, 53.1),
	"RightThumbProximal": Vector3(-3.7, -4.2, 5.9), "RightThumbDistal": Vector3(0.4, 0.5, 6.4), "RightIndexProximal": Vector3(0.8, 1.1, 13.9),
	"RightIndexIntermediate": Vector3(1.0, 1.5, 17.9), "RightIndexDistal": Vector3(0.6, 0.8, 10.0), "RightMiddleProximal": Vector3(0.9, 1.2, 14.8),
	"RightMiddleIntermediate": Vector3(1.1, 1.6, 19.0), "RightMiddleDistal": Vector3(0.7, 0.8, 10.6), "RightRingProximal": Vector3(0.9, 1.3, 15.6),
	"RightRingIntermediate": Vector3(1.1, 1.7, 20.1), "RightRingDistal": Vector3(0.7, 0.9, 11.1), "RightLittleProximal": Vector3(1.0, 1.3, 16.4),
	"RightLittleIntermediate": Vector3(1.2, 1.8, 21.2), "RightLittleDistal": Vector3(0.7, 0.9, 11.7), "RightUpperLeg": Vector3(-34.5, -65.1, 28.6),
	"RightLowerLeg": Vector3(19.7, -0.3, -0.3), "RightFoot": Vector3(17.2, 47.8, -1.7), "hair_sweep_1": Vector3(0.0, -18.0, 38.0),
	"hair_sweep_2": Vector3(0.0, -6.0, 22.0), "hair_sweep_3": Vector3(0.0, 0.0, 14.0),
}


## worn: she stands in the open suit with the shoulder bars closed over her.
static func apply_open(sk: Skeleton3D, k: float, worn: bool = false) -> void:
	for bone: String in OPEN:
		if worn and bone == "harness":
			continue
		var i := sk.find_bone(bone)
		if i < 0:
			continue
		var row: Array = OPEN[bone]
		var e: Vector3 = row[0] * smoothstep(float(row[1]), float(row[2]), k)
		var q := Quaternion.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var g := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
		sk.set_bone_pose_rotation(i, sk.get_bone_rest(i).basis.get_rotation_quaternion() * (g.inverse() * q * g))

## Puts Kite into the suit ("in"), on the steps ("climb") or on the last step ("step"). Both nodes share one parent.
static func place_kite(kite: KiteModel, mech: MechModel, how: String = "in") -> void:
	var turns: Dictionary = {"climb": CLIMB_POSE, "step": STEP_POSE}.get(how, IN_POSE)
	var shift: Vector3 = {"climb": CLIMB_SHIFT, "step": STEP_SHIFT}.get(how, IN_SHIFT)
	KitePose.reset(kite.skeleton)
	KitePose.apply(kite.skeleton, turns)
	var hips := kite.skeleton.find_bone("Hips")
	kite.skeleton.set_bone_pose_position(hips, kite.skeleton.get_bone_rest(hips).origin + shift)
	var sk := mech.skeleton
	var at := Transform3D(Basis.IDENTITY, INSIDE)
	if how == "in":
		var b := sk.find_bone("pelvis")
		at = sk.get_bone_global_pose(b) * sk.get_bone_global_rest(b).affine_inverse() * at
	else:
		at = Transform3D(Basis(Vector3.UP, PI), CLIMB if how == "climb" else STEP)
	kite.transform = mech.transform * at
