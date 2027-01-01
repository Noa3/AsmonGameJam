class_name CrewPoses
extends RefCounted
## Poses of the hangar crew, written by blender/characters/npc_crew.py: do not edit. Marshaller = crew_a.glb, line hand = crew_b.glb.
## Turns as in KitePose: degrees about the model axes, parents first. Both soles are on the floor at y = 0.
##   CrewPoses.apply(skeleton, CrewPoses.MARSHALLER_SIGNAL)            # with paddles / boat hook
##   CrewPoses.apply(skeleton, CrewPoses.LINEHAND_STAND, false)           # empty hands

const TOOLS: Array[String] = ["npc_paddle_l", "npc_paddle_r", "npc_hook"]

const MARSHALLER_STAND := {
	"shift": Vector3(-0.0220, -0.0080, 0.0000),
	"turns": {
		"Hips": Vector3(-0.00, 6.00, -3.00), "Spine": Vector3(-1.00, -0.00, 2.00), "Chest": Vector3(-3.00, 0.00, 2.00),
		"UpperChest": Vector3(-2.00, -1.00, 0.00), "Neck": Vector3(1.00, 2.00, 0.00), "Head": Vector3(-1.00, 5.00, 2.00),
		"LeftUpperArm": Vector3(8.58, 1.15, 2.04), "LeftLowerArm": Vector3(-80.77, -90.08, 28.89), "LeftHand": Vector3(-27.25, 9.55, -8.68),
		"LeftThumbProximal": Vector3(-11.22, 17.73, -23.41), "LeftThumbDistal": Vector3(1.26, -2.02, -23.91), "LeftIndexProximal": Vector3(1.54, -4.78, -51.84),
		"LeftIndexIntermediate": Vector3(1.18, -6.13, -65.80), "LeftIndexDistal": Vector3(1.51, -2.99, -33.88), "LeftMiddleProximal": Vector3(1.49, -5.09, -54.95),
		"LeftMiddleIntermediate": Vector3(1.02, -6.49, -69.75), "LeftMiddleDistal": Vector3(1.54, -3.19, -35.91), "LeftRingProximal": Vector3(1.42, -5.39, -58.06),
		"LeftRingIntermediate": Vector3(0.83, -6.84, -73.69), "LeftRingDistal": Vector3(1.57, -3.39, -37.95), "LeftLittleProximal": Vector3(1.34, -5.69, -61.17),
		"LeftLittleIntermediate": Vector3(0.62, -7.18, -77.64), "LeftLittleDistal": Vector3(1.59, -3.60, -39.98), "LeftUpperLeg": Vector3(-13.00, 18.92, 5.93),
		"LeftLowerLeg": Vector3(9.52, 0.14, 0.24), "LeftFoot": Vector3(2.50, -0.33, -3.19), "RightUpperArm": Vector3(7.77, 9.55, 26.76),
		"RightLowerArm": Vector3(-38.15, -88.70, 49.20), "RightHand": Vector3(0.26, -98.76, 34.40), "RightThumbProximal": Vector3(-11.22, -17.73, 23.41),
		"RightThumbDistal": Vector3(1.26, 2.02, 23.91), "RightIndexProximal": Vector3(1.54, 4.78, 51.84), "RightIndexIntermediate": Vector3(1.18, 6.13, 65.80),
		"RightIndexDistal": Vector3(1.51, 2.99, 33.88), "RightMiddleProximal": Vector3(1.49, 5.09, 54.95), "RightMiddleIntermediate": Vector3(1.02, 6.49, 69.75),
		"RightMiddleDistal": Vector3(1.54, 3.19, 35.91), "RightRingProximal": Vector3(1.42, 5.39, 58.06), "RightRingIntermediate": Vector3(0.83, 6.84, 73.69),
		"RightRingDistal": Vector3(1.57, 3.39, 37.95), "RightLittleProximal": Vector3(1.34, 5.69, 61.17), "RightLittleIntermediate": Vector3(0.62, 7.18, 77.64),
		"RightLittleDistal": Vector3(1.59, 3.60, 39.98), "RightUpperLeg": Vector3(-2.51, -18.12, 3.96), "RightLowerLeg": Vector3(7.05, -0.10, -0.24),
		"RightFoot": Vector3(-3.61, -0.00, -0.87), "skirt_front_l_1": Vector3(-9.58, 14.26, 4.84), "skirt_back_l_1": Vector3(-5.61, 8.62, 3.18),
		"skirt_front_r_1": Vector3(-2.00, -13.58, 2.90), "skirt_back_r_1": Vector3(-1.28, -8.13, 1.68),
	},
}

const MARSHALLER_SIGNAL := {
	"shift": Vector3(0.0120, -0.0180, 0.0000),
	"turns": {
		"Hips": Vector3(-0.00, -4.00, 1.00), "Spine": Vector3(-2.00, 1.00, -1.00), "Chest": Vector3(-4.00, 2.00, -2.00),
		"UpperChest": Vector3(-3.00, 2.00, -1.00), "Neck": Vector3(-1.00, 2.00, -0.00), "Head": Vector3(-4.00, 6.00, -1.00),
		"LeftShoulder": Vector3(-0.00, 0.00, 4.00), "LeftUpperArm": Vector3(-54.39, 27.41, 0.17), "LeftLowerArm": Vector3(-45.52, 34.88, -43.29),
		"LeftHand": Vector3(-2.92, 61.93, -15.13), "LeftThumbProximal": Vector3(-11.22, 17.73, -23.41), "LeftThumbDistal": Vector3(1.26, -2.02, -23.91),
		"LeftIndexProximal": Vector3(1.54, -4.78, -51.84), "LeftIndexIntermediate": Vector3(1.18, -6.13, -65.80), "LeftIndexDistal": Vector3(1.51, -2.99, -33.88),
		"LeftMiddleProximal": Vector3(1.49, -5.09, -54.95), "LeftMiddleIntermediate": Vector3(1.02, -6.49, -69.75), "LeftMiddleDistal": Vector3(1.54, -3.19, -35.91),
		"LeftRingProximal": Vector3(1.42, -5.39, -58.06), "LeftRingIntermediate": Vector3(0.83, -6.84, -73.69), "LeftRingDistal": Vector3(1.57, -3.39, -37.95),
		"LeftLittleProximal": Vector3(1.34, -5.69, -61.17), "LeftLittleIntermediate": Vector3(0.62, -7.18, -77.64), "LeftLittleDistal": Vector3(1.59, -3.60, -39.98),
		"LeftUpperLeg": Vector3(-11.84, 29.58, 3.24), "LeftLowerLeg": Vector3(15.25, 0.24, 0.26), "LeftFoot": Vector3(-2.91, -0.50, -4.22),
		"RightShoulder": Vector3(0.00, 0.00, -12.00), "RightUpperArm": Vector3(-56.61, 33.77, -61.92), "RightLowerArm": Vector3(-54.65, -20.41, 45.90),
		"RightHand": Vector3(3.48, -51.90, 16.94), "RightThumbProximal": Vector3(-11.22, -17.73, 23.41), "RightThumbDistal": Vector3(1.26, 2.02, 23.91),
		"RightIndexProximal": Vector3(1.54, 4.78, 51.84), "RightIndexIntermediate": Vector3(1.18, 6.13, 65.80), "RightIndexDistal": Vector3(1.51, 2.99, 33.88),
		"RightMiddleProximal": Vector3(1.49, 5.09, 54.95), "RightMiddleIntermediate": Vector3(1.02, 6.49, 69.75), "RightMiddleDistal": Vector3(1.54, 3.19, 35.91),
		"RightRingProximal": Vector3(1.42, 5.39, 58.06), "RightRingIntermediate": Vector3(0.83, 6.84, 73.69), "RightRingDistal": Vector3(1.57, 3.39, 37.95),
		"RightLittleProximal": Vector3(1.34, 5.69, 61.17), "RightLittleIntermediate": Vector3(0.62, 7.18, 77.64), "RightLittleDistal": Vector3(1.59, 3.60, 39.98),
		"RightUpperLeg": Vector3(-13.63, -18.91, -6.37), "RightLowerLeg": Vector3(15.53, -0.24, -0.26), "RightFoot": Vector3(-2.20, 0.61, 5.44),
		"skirt_front_l_1": Vector3(-8.75, 22.17, 3.01), "skirt_back_l_1": Vector3(-5.11, 13.32, 2.21), "skirt_front_r_1": Vector3(-10.04, -14.26, -5.19),
		"skirt_back_r_1": Vector3(-5.87, -8.64, -3.41),
	},
}

const LINEHAND_STAND := {
	"shift": Vector3(0.0300, -0.0120, 0.0000),
	"turns": {
		"Hips": Vector3(0.00, -6.00, 4.00), "Spine": Vector3(0.00, 0.00, -2.00), "Chest": Vector3(-2.00, -0.00, -2.50),
		"UpperChest": Vector3(-1.00, -0.00, -1.00), "Neck": Vector3(0.00, 4.00, 1.00), "Head": Vector3(-1.00, 8.00, 4.00),
		"LeftUpperArm": Vector3(50.80, -27.22, -13.34), "LeftLowerArm": Vector3(-73.64, -23.47, -26.09), "LeftHand": Vector3(-31.20, 14.16, -17.39),
		"LeftThumbProximal": Vector3(-12.13, 20.44, -26.81), "LeftThumbDistal": Vector3(1.36, -2.33, -27.10), "LeftIndexProximal": Vector3(0.93, -6.68, -71.78),
		"LeftIndexIntermediate": Vector3(0.26, -7.67, -83.73), "LeftIndexDistal": Vector3(1.59, -4.19, -45.85), "LeftMiddleProximal": Vector3(0.71, -7.05, -76.08),
		"LeftMiddleIntermediate": Vector3(-0.08, -8.04, -88.75), "LeftMiddleDistal": Vector3(1.58, -4.46, -48.61), "LeftRingProximal": Vector3(0.46, -7.40, -80.39),
		"LeftRingIntermediate": Vector3(-0.45, -8.38, -93.76), "LeftRingDistal": Vector3(1.55, -4.74, -51.36), "LeftLittleProximal": Vector3(0.19, -7.74, -84.69),
		"LeftLittleIntermediate": Vector3(-0.85, -8.69, -98.77), "LeftLittleDistal": Vector3(1.51, -5.01, -54.11), "LeftUpperLeg": Vector3(-3.68, 18.24, -6.93),
		"LeftLowerLeg": Vector3(9.47, 0.15, 0.25), "LeftFoot": Vector3(-4.56, 0.19, 2.85), "RightUpperArm": Vector3(1.17, -4.84, -12.19),
		"RightLowerArm": Vector3(-58.70, 29.87, 10.57), "RightHand": Vector3(-26.48, -10.35, 44.02), "RightThumbProximal": Vector3(-11.22, -17.73, 23.41),
		"RightThumbDistal": Vector3(1.26, 2.02, 23.91), "RightIndexProximal": Vector3(1.54, 4.78, 51.84), "RightIndexIntermediate": Vector3(1.18, 6.13, 65.80),
		"RightIndexDistal": Vector3(1.51, 2.99, 33.88), "RightMiddleProximal": Vector3(1.49, 5.09, 54.95), "RightMiddleIntermediate": Vector3(1.02, 6.49, 69.75),
		"RightMiddleDistal": Vector3(1.54, 3.19, 35.91), "RightRingProximal": Vector3(1.42, 5.39, 58.06), "RightRingIntermediate": Vector3(0.83, 6.84, 73.69),
		"RightRingDistal": Vector3(1.57, 3.39, 37.95), "RightLittleProximal": Vector3(1.34, 5.69, 61.17), "RightLittleIntermediate": Vector3(0.62, 7.18, 77.64),
		"RightLittleDistal": Vector3(1.59, 3.60, 39.98), "RightUpperLeg": Vector3(-16.99, -20.28, -6.47), "RightLowerLeg": Vector3(13.57, -0.22, -0.27),
		"RightFoot": Vector3(2.00, 0.28, 2.70), "skirt_front_l_1": Vector3(-2.97, 13.63, -5.09), "skirt_back_l_1": Vector3(-1.93, 8.15, -2.97),
		"skirt_front_r_1": Vector3(-12.55, -15.28, -5.41), "skirt_back_r_1": Vector3(-7.36, -9.26, -3.63),
	},
}

const LINEHAND_HOOK := {
	"shift": Vector3(0.0200, -0.1050, 0.0300),
	"turns": {
		"Hips": Vector3(4.00, -26.00, -0.00), "Spine": Vector3(2.00, -4.00, -0.00), "Chest": Vector3(-2.00, -6.00, 2.00),
		"UpperChest": Vector3(-3.00, -4.00, 2.00), "Neck": Vector3(-6.00, 12.00, 0.00), "Head": Vector3(-10.00, 16.00, -3.00),
		"LeftUpperArm": Vector3(-26.64, 15.87, -10.74), "LeftLowerArm": Vector3(-75.46, 71.14, -138.17), "LeftHand": Vector3(-17.21, 51.50, -8.55),
		"LeftThumbProximal": Vector3(-11.22, 17.73, -23.41), "LeftThumbDistal": Vector3(1.26, -2.02, -23.91), "LeftIndexProximal": Vector3(1.54, -4.78, -51.84),
		"LeftIndexIntermediate": Vector3(1.18, -6.13, -65.80), "LeftIndexDistal": Vector3(1.51, -2.99, -33.88), "LeftMiddleProximal": Vector3(1.49, -5.09, -54.95),
		"LeftMiddleIntermediate": Vector3(1.02, -6.49, -69.75), "LeftMiddleDistal": Vector3(1.54, -3.19, -35.91), "LeftRingProximal": Vector3(1.42, -5.39, -58.06),
		"LeftRingIntermediate": Vector3(0.83, -6.84, -73.69), "LeftRingDistal": Vector3(1.57, -3.39, -37.95), "LeftLittleProximal": Vector3(1.34, -5.69, -61.17),
		"LeftLittleIntermediate": Vector3(0.62, -7.18, -77.64), "LeftLittleDistal": Vector3(1.59, -3.60, -39.98), "LeftUpperLeg": Vector3(-44.12, 32.72, -1.77),
		"LeftLowerLeg": Vector3(37.96, 0.74, 0.48), "LeftFoot": Vector3(2.77, -0.09, -0.83), "RightUpperArm": Vector3(11.35, 47.46, -7.10),
		"RightLowerArm": Vector3(-47.07, -61.86, 94.13), "RightHand": Vector3(52.04, 55.43, 122.24), "RightThumbProximal": Vector3(-11.22, -17.73, 23.41),
		"RightThumbDistal": Vector3(1.26, 2.02, 23.91), "RightIndexProximal": Vector3(1.54, 4.78, 51.84), "RightIndexIntermediate": Vector3(1.18, 6.13, 65.80),
		"RightIndexDistal": Vector3(1.51, 2.99, 33.88), "RightMiddleProximal": Vector3(1.49, 5.09, 54.95), "RightMiddleIntermediate": Vector3(1.02, 6.49, 69.75),
		"RightMiddleDistal": Vector3(1.54, 3.19, 35.91), "RightRingProximal": Vector3(1.42, 5.39, 58.06), "RightRingIntermediate": Vector3(0.83, 6.84, 73.69),
		"RightRingDistal": Vector3(1.57, 3.39, 37.95), "RightLittleProximal": Vector3(1.34, 5.69, 61.17), "RightLittleIntermediate": Vector3(0.62, 7.18, 77.64),
		"RightLittleDistal": Vector3(1.59, 3.60, 39.98), "RightUpperLeg": Vector3(-17.02, -16.76, -23.13), "RightLowerLeg": Vector3(42.49, -0.86, -0.56),
		"RightFoot": Vector3(-10.31, 10.72, 19.84), "RightToes": Vector3(-20.00, 0.00, 0.00), "skirt_front_l_1": Vector3(-33.27, 22.98, 1.61),
		"skirt_back_l_1": Vector3(-19.90, 13.35, 2.65), "skirt_front_r_1": Vector3(-12.17, -13.16, -17.71), "skirt_back_r_1": Vector3(-6.82, -8.32, -10.91),
	},
}

static func apply(sk: Skeleton3D, pose: Dictionary, tools: bool = true) -> void:
	KitePose.reset(sk)
	KitePose.apply(sk, pose["turns"])
	var hips := sk.find_bone("Hips")
	var turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis
	sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * (pose["shift"] as Vector3))
	show_tools(sk, tools)

## Paddles and boat hook are meshes of their own on the hand sockets.
static func show_tools(sk: Skeleton3D, on: bool) -> void:
	for mi: MeshInstance3D in sk.find_children("*", "MeshInstance3D", true, false):
		if String(mi.name) in TOOLS:
			mi.visible = on
