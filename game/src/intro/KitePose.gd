class_name KitePose
extends RefCounted
## Poses of the Kite skeleton: degrees about the model axes (x pitch, y turn, z roll), parent bones first.
## The rest pose of the GLB stays the A-pose. RELAXED is the idle stance: both soles flat on the floor, weight on
## her left leg, left hip higher, shoulders tilted the other way, loose arms (contrapposto).
## Apply with KitePose.apply_relaxed(skeleton). The leg angles come from two-bone IK for the hip and foot places
## below; whoever changes the hips has to solve the legs again, or the feet leave the floor
## (tests/run_kite_tests.gd checks that).

## The pelvis moves over the standing foot, metres in model axes.
const RELAXED_HIPS_SHIFT := Vector3(0.0500, -0.0154, -0.0120)

const RELAXED := {
	"Hips": Vector3(1.5, -8.0, 7.5), "Spine": Vector3(-1, 2, -5), "Chest": Vector3(-1, 3, -4.5),
	"UpperChest": Vector3(0, 4, -2.5), "Neck": Vector3(3, -2, 1), "Head": Vector3(1, -5, -5),
	"LeftShoulder": Vector3(0, 0, -6), "RightShoulder": Vector3(0, 0, 7),
	"LeftUpperLeg": Vector3(-0.9, 18.4, -13.2), "LeftLowerLeg": Vector3(3.9, 0.1, 0.2), "LeftFoot": Vector3(-2.1, -0.0, 5.4),
	"RightUpperLeg": Vector3(-22.7, -20.4, -9.3), "RightLowerLeg": Vector3(12.5, -0.2, -0.3), "RightFoot": Vector3(6.0, -0.1, 2.5),
	"LeftUpperArm": Vector3(5, 0, -16), "LeftLowerArm": Vector3(-10, 0, 3), "LeftHand": Vector3(0, 0, -4),
	"RightUpperArm": Vector3(-5, 0, 20), "RightLowerArm": Vector3(-22, 0, -4), "RightHand": Vector3(0, 0, 5),
}

static func apply(sk: Skeleton3D, turns: Dictionary) -> void:
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if not turns.has(n):
			continue
		var e: Vector3 = turns[n]
		var q := Quaternion.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var g := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i) * (g.inverse() * q * g))

static func reset(sk: Skeleton3D) -> void:
	sk.reset_bone_poses()                # a pose holds the rest rotation too: identity would fold the figure up

static func apply_relaxed(sk: Skeleton3D, on: bool = true) -> void:
	if on:
		reset(sk)
		apply(sk, RELAXED)
		var hips := sk.find_bone("Hips")
		if hips >= 0:
			var p := sk.get_bone_parent(hips)
			var turn := sk.get_bone_global_rest(p).basis if p >= 0 else Basis.IDENTITY
			sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * RELAXED_HIPS_SHIFT)
	else:
		reset(sk)

## Sitting on a stool, hands on the knees. Hips drop by SEATED_HIPS_DROP so the soles stay on the floor.
const SEATED_HIPS_DROP := 0.40
const SEATED := {
	"Hips": Vector3(0, 0, 0), "Spine": Vector3(6, 0, 0), "Chest": Vector3(3, 0, 0), "Neck": Vector3(-4, 0, 0), "Head": Vector3(-5, 0, 0),
	"LeftUpperLeg": Vector3(-88, 4, -3), "LeftLowerLeg": Vector3(88, 0, 0), "LeftFoot": Vector3(0, 0, 0),
	"RightUpperLeg": Vector3(-88, -4, 3), "RightLowerLeg": Vector3(88, 0, 0), "RightFoot": Vector3(0, 0, 0),
	"LeftUpperArm": Vector3(-24, 0, -3), "LeftLowerArm": Vector3(-45, 0, 0), "LeftHand": Vector3(0, 0, 0),
	"RightUpperArm": Vector3(-22, 0, 14), "RightLowerArm": Vector3(-45, 0, 0), "RightHand": Vector3(0, 0, 0),
}

static func apply_seated(sk: Skeleton3D) -> void:
	reset(sk)
	apply(sk, SEATED)
	var hips := sk.find_bone("Hips")
	if hips >= 0:
		var p := sk.get_bone_parent(hips)
		var turn := sk.get_bone_global_rest(p).basis if p >= 0 else Basis.IDENTITY
		sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * Vector3(0, -SEATED_HIPS_DROP, -0.05))
