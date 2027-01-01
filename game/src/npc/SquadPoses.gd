class_name SquadPoses
extends RefCounted
## Poses of Sanaa (squad_a.glb) and Dayo (squad_b.glb), written by blender/characters/npc_squad.py: do not edit.
## Turns as in KitePose: degrees about the model axes, parents first. Both soles are on the floor at y = 0.
##   SquadPoses.apply(skeleton, SquadPoses.SANAA_TALK)

const SANAA_STAND := {
	"shift": Vector3(0.0220, -0.0060, 0.0000),
	"turns": {
		"Hips": Vector3(0.0, 8.0, 3.0), "Spine": Vector3(-1.0, 2.0, -2.0), "Chest": Vector3(-1.0, 2.0, -1.5),
		"UpperChest": Vector3(-1.0, 2.0, -0.0), "Neck": Vector3(1.0, -6.0, 0.0), "Head": Vector3(-1.0, -8.0, 2.0),
		"LeftUpperArm": Vector3(2.9, -29.2, -27.7), "LeftLowerArm": Vector3(-0.7, 0.1, -0.1), "LeftHand": Vector3(0.9, -0.2, -11.9),
		"LeftThumbProximal": Vector3(-3.7, 4.2, -5.9), "LeftThumbDistal": Vector3(0.4, -0.5, -6.4), "LeftIndexProximal": Vector3(0.8, -1.1, -13.9),
		"LeftIndexIntermediate": Vector3(1.0, -1.5, -17.9), "LeftIndexDistal": Vector3(0.6, -0.8, -10.0), "LeftMiddleProximal": Vector3(0.9, -1.2, -14.8),
		"LeftMiddleIntermediate": Vector3(1.1, -1.6, -19.0), "LeftMiddleDistal": Vector3(0.7, -0.8, -10.6), "LeftRingProximal": Vector3(0.9, -1.3, -15.6),
		"LeftRingIntermediate": Vector3(1.1, -1.7, -20.1), "LeftRingDistal": Vector3(0.7, -0.9, -11.1), "LeftLittleProximal": Vector3(1.0, -1.3, -16.4),
		"LeftLittleIntermediate": Vector3(1.2, -1.8, -21.2), "LeftLittleDistal": Vector3(0.7, -0.9, -11.7), "LeftUpperLeg": Vector3(-3.3, 2.1, -4.9),
		"LeftLowerLeg": Vector3(4.6, 0.1, 0.2), "LeftFoot": Vector3(-1.2, 0.1, 1.7), "RightUpperArm": Vector3(47.2, 29.6, 26.8),
		"RightLowerArm": Vector3(-70.6, 26.0, 21.4), "RightHand": Vector3(-32.1, -10.1, 11.8), "RightThumbProximal": Vector3(-12.1, -20.4, 26.8),
		"RightThumbDistal": Vector3(1.4, 2.3, 27.1), "RightIndexProximal": Vector3(0.9, 6.7, 71.8), "RightIndexIntermediate": Vector3(0.3, 7.7, 83.7),
		"RightIndexDistal": Vector3(1.6, 4.2, 45.9), "RightMiddleProximal": Vector3(0.7, 7.0, 76.1), "RightMiddleIntermediate": Vector3(-0.1, 8.0, 88.7),
		"RightMiddleDistal": Vector3(1.6, 4.5, 48.6), "RightRingProximal": Vector3(0.5, 7.4, 80.4), "RightRingIntermediate": Vector3(-0.5, 8.4, 93.8),
		"RightRingDistal": Vector3(1.5, 4.7, 51.4), "RightLittleProximal": Vector3(0.2, 7.7, 84.7), "RightLittleIntermediate": Vector3(-0.9, 8.7, 98.8),
		"RightLittleDistal": Vector3(1.5, 5.0, 54.1), "RightUpperLeg": Vector3(-12.0, -31.2, -4.7), "RightLowerLeg": Vector3(9.7, -0.1, -0.2),
		"RightFoot": Vector3(0.7, 0.3, 2.2), "skirt_front_l_1": Vector3(-2.5, 1.6, -3.6), "skirt_back_l_1": Vector3(-1.5, 0.9, -2.2),
		"skirt_front_r_1": Vector3(-8.8, -23.4, -4.1), "skirt_back_r_1": Vector3(-5.1, -14.1, -2.9),
	},
}

const SANAA_TALK := {
	"shift": Vector3(-0.0200, -0.0060, 0.0000),
	"turns": {
		"Hips": Vector3(0.0, -5.0, -3.0), "Spine": Vector3(0.0, 2.0, 2.0), "Chest": Vector3(1.0, 4.0, 1.0),
		"UpperChest": Vector3(1.0, 3.0, 0.0), "Neck": Vector3(1.0, 3.0, 0.0), "Head": Vector3(2.0, 6.0, -4.0),
		"LeftUpperArm": Vector3(17.1, -51.2, -10.5), "LeftLowerArm": Vector3(-64.8, -44.1, -2.8), "LeftHand": Vector3(1.9, 17.6, -20.3),
		"LeftThumbProximal": Vector3(-3.7, 4.2, -5.9), "LeftThumbDistal": Vector3(0.4, -0.5, -6.4), "LeftIndexProximal": Vector3(0.8, -1.1, -13.9),
		"LeftIndexIntermediate": Vector3(1.0, -1.5, -17.9), "LeftIndexDistal": Vector3(0.6, -0.8, -10.0), "LeftMiddleProximal": Vector3(0.9, -1.2, -14.8),
		"LeftMiddleIntermediate": Vector3(1.1, -1.6, -19.0), "LeftMiddleDistal": Vector3(0.7, -0.8, -10.6), "LeftRingProximal": Vector3(0.9, -1.3, -15.6),
		"LeftRingIntermediate": Vector3(1.1, -1.7, -20.1), "LeftRingDistal": Vector3(0.7, -0.9, -11.1), "LeftLittleProximal": Vector3(1.0, -1.3, -16.4),
		"LeftLittleIntermediate": Vector3(1.2, -1.8, -21.2), "LeftLittleDistal": Vector3(0.7, -0.9, -11.7), "LeftUpperLeg": Vector3(-11.5, 28.2, 5.5),
		"LeftLowerLeg": Vector3(8.5, 0.1, 0.2), "LeftFoot": Vector3(1.6, -0.3, -3.0), "RightUpperArm": Vector3(0.2, 3.7, 13.6),
		"RightLowerArm": Vector3(-71.5, -41.2, 94.2), "RightHand": Vector3(-67.5, -9.4, 5.7), "RightThumbProximal": Vector3(-1.0, -1.0, 1.4),
		"RightThumbDistal": Vector3(0.1, 0.1, 1.6), "RightIndexProximal": Vector3(0.6, 0.8, 10.0), "RightIndexIntermediate": Vector3(0.8, 1.1, 13.9),
		"RightIndexDistal": Vector3(0.5, 0.6, 8.0), "RightMiddleProximal": Vector3(0.7, 0.8, 10.6), "RightMiddleIntermediate": Vector3(0.9, 1.2, 14.8),
		"RightMiddleDistal": Vector3(0.5, 0.7, 8.4), "RightRingProximal": Vector3(0.7, 0.9, 11.1), "RightRingIntermediate": Vector3(0.9, 1.3, 15.6),
		"RightRingDistal": Vector3(0.6, 0.7, 8.9), "RightLittleProximal": Vector3(0.7, 0.9, 11.7), "RightLittleIntermediate": Vector3(1.0, 1.3, 16.4),
		"RightLittleDistal": Vector3(0.6, 0.7, 9.4), "RightUpperLeg": Vector3(-2.8, -3.1, 5.4), "RightLowerLeg": Vector3(4.3, -0.1, -0.2),
		"RightFoot": Vector3(-1.3, -0.2, -2.1), "skirt_front_l_1": Vector3(-8.4, 21.2, 4.7), "skirt_back_l_1": Vector3(-4.9, 12.8, 3.2),
		"skirt_front_r_1": Vector3(-2.1, -2.3, 4.0), "skirt_back_r_1": Vector3(-1.3, -1.3, 2.4),
	},
}

const SANAA_ACTION := {
	"shift": Vector3(0.0000, -0.1100, 0.0500),
	"turns": {
		"Hips": Vector3(6.0, 24.0, 0.0), "Spine": Vector3(3.0, -4.0, 0.0), "Chest": Vector3(3.0, -8.0, 2.0),
		"UpperChest": Vector3(1.0, -10.0, 2.0), "Neck": Vector3(-4.0, -4.0, -0.0), "Head": Vector3(-5.0, -6.0, -3.0),
		"LeftUpperArm": Vector3(59.1, -4.4, -19.4), "LeftLowerArm": Vector3(-54.7, -28.0, -9.8), "LeftHand": Vector3(-21.8, -1.7, 18.9),
		"LeftThumbProximal": Vector3(-12.1, 20.4, -26.8), "LeftThumbDistal": Vector3(1.4, -2.3, -27.1), "LeftIndexProximal": Vector3(0.9, -6.7, -71.8),
		"LeftIndexIntermediate": Vector3(0.3, -7.7, -83.7), "LeftIndexDistal": Vector3(1.6, -4.2, -45.9), "LeftMiddleProximal": Vector3(0.7, -7.0, -76.1),
		"LeftMiddleIntermediate": Vector3(-0.1, -8.0, -88.7), "LeftMiddleDistal": Vector3(1.6, -4.5, -48.6), "LeftRingProximal": Vector3(0.5, -7.4, -80.4),
		"LeftRingIntermediate": Vector3(-0.5, -8.4, -93.8), "LeftRingDistal": Vector3(1.5, -4.7, -51.4), "LeftLittleProximal": Vector3(0.2, -7.7, -84.7),
		"LeftLittleIntermediate": Vector3(-0.9, -8.7, -98.8), "LeftLittleDistal": Vector3(1.5, -5.0, -54.1), "LeftUpperLeg": Vector3(-43.9, -23.2, 8.1),
		"LeftLowerLeg": Vector3(31.3, 0.5, 0.4), "LeftFoot": Vector3(7.2, -0.4, -4.0), "RightUpperArm": Vector3(-74.5, 99.2, -66.7),
		"RightLowerArm": Vector3(-1.2, -0.6, 0.2), "RightHand": Vector3(-6.5, 4.4, 1.9), "RightThumbProximal": Vector3(-11.2, -17.7, 23.4),
		"RightThumbDistal": Vector3(1.3, 2.0, 23.9), "RightIndexProximal": Vector3(0.1, 0.1, 2.0), "RightIndexIntermediate": Vector3(0.1, 0.1, 2.0),
		"RightIndexDistal": Vector3(0.1, 0.1, 2.0), "RightMiddleProximal": Vector3(1.3, 5.9, 63.4), "RightMiddleIntermediate": Vector3(0.2, 7.7, 84.5),
		"RightMiddleDistal": Vector3(1.6, 3.8, 42.3), "RightRingProximal": Vector3(1.1, 6.2, 67.0), "RightRingIntermediate": Vector3(-0.1, 8.1, 89.3),
		"RightRingDistal": Vector3(1.6, 4.1, 44.7), "RightLittleProximal": Vector3(1.0, 6.6, 70.6), "RightLittleIntermediate": Vector3(-0.5, 8.4, 94.1),
		"RightLittleDistal": Vector3(1.6, 4.3, 47.0), "RightUpperLeg": Vector3(-3.7, -66.3, -18.6), "RightLowerLeg": Vector3(31.2, -0.5, -0.3),
		"RightFoot": Vector3(-8.4, 12.3, 19.6), "RightToes": Vector3(-24.0, 0.0, 0.0), "skirt_front_l_1": Vector3(-33.3, -15.7, 3.7),
		"skirt_back_l_1": Vector3(-20.1, -8.8, 1.0), "skirt_front_r_1": Vector3(-0.8, -49.9, -14.5), "skirt_back_r_1": Vector3(1.1, -30.0, -8.8),
		"cape_1": Vector3(16.0, 0.0, -2.0), "cape_2": Vector3(20.0, 0.0, 2.0), "cape_3": Vector3(14.0, -0.0, 4.0),
		"cape_side_1": Vector3(14.0, -0.0, 8.0), "cape_side_2": Vector3(20.0, 0.0, 8.0), "cape_side_3": Vector3(16.0, 0.0, 6.0),
		"hair_tail_1": Vector3(18.0, -0.0, 6.0), "hair_tail_2": Vector3(16.0, 0.0, 8.0), "hair_tail_3": Vector3(10.0, 0.0, 6.0),
	},
}

const DAYO_STAND := {
	"shift": Vector3(-0.0120, -0.0120, 0.0000),
	"turns": {
		"Hips": Vector3(0.0, -8.0, -2.0), "Spine": Vector3(-2.0, -2.0, 2.0), "Chest": Vector3(-3.0, -2.0, 1.0),
		"UpperChest": Vector3(-2.0, -2.0, 1.0), "Neck": Vector3(-0.0, 6.0, 0.0), "Head": Vector3(-3.0, 8.0, -5.0),
		"LeftUpperArm": Vector3(-17.4, 35.3, -6.5), "LeftLowerArm": Vector3(-72.9, -77.3, 20.6), "LeftHand": Vector3(-41.3, -34.0, 25.1),
		"LeftThumbProximal": Vector3(-11.2, 17.7, -23.4), "LeftThumbDistal": Vector3(1.3, -2.0, -23.9), "LeftIndexProximal": Vector3(1.5, -4.8, -51.8),
		"LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8), "LeftIndexDistal": Vector3(1.5, -3.0, -33.9), "LeftMiddleProximal": Vector3(1.5, -5.1, -55.0),
		"LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7), "LeftMiddleDistal": Vector3(1.5, -3.2, -35.9), "LeftRingProximal": Vector3(1.4, -5.4, -58.1),
		"LeftRingIntermediate": Vector3(0.8, -6.8, -73.7), "LeftRingDistal": Vector3(1.6, -3.4, -37.9), "LeftLittleProximal": Vector3(1.3, -5.7, -61.2),
		"LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6), "LeftLittleDistal": Vector3(1.6, -3.6, -40.0), "LeftUpperLeg": Vector3(-14.0, 32.9, 6.1),
		"LeftLowerLeg": Vector3(14.9, 0.3, 0.3), "LeftFoot": Vector3(-2.0, -0.5, -4.5), "RightUpperArm": Vector3(-8.9, 67.9, 4.3),
		"RightLowerArm": Vector3(-31.3, -6.4, 13.8), "RightHand": Vector3(-17.6, -13.7, 65.3), "RightThumbProximal": Vector3(-3.7, -4.2, 5.9),
		"RightThumbDistal": Vector3(0.4, 0.5, 6.4), "RightIndexProximal": Vector3(0.8, 1.1, 13.9), "RightIndexIntermediate": Vector3(1.0, 1.5, 17.9),
		"RightIndexDistal": Vector3(0.6, 0.8, 10.0), "RightMiddleProximal": Vector3(0.9, 1.2, 14.8), "RightMiddleIntermediate": Vector3(1.1, 1.6, 19.0),
		"RightMiddleDistal": Vector3(0.7, 0.8, 10.6), "RightRingProximal": Vector3(0.9, 1.3, 15.6), "RightRingIntermediate": Vector3(1.1, 1.7, 20.1),
		"RightRingDistal": Vector3(0.7, 0.9, 11.1), "RightLittleProximal": Vector3(1.0, 1.3, 16.4), "RightLittleIntermediate": Vector3(1.2, 1.8, 21.2),
		"RightLittleDistal": Vector3(0.7, 0.9, 11.7), "RightUpperLeg": Vector3(-8.5, -6.2, 1.0), "RightLowerLeg": Vector3(12.9, -0.2, -0.3),
		"RightFoot": Vector3(-4.2, 0.2, 1.2),
	},
}

const DAYO_TALK := {
	"shift": Vector3(0.0200, -0.0120, 0.0000),
	"turns": {
		"Hips": Vector3(0.0, 6.0, 3.0), "Spine": Vector3(-3.0, 2.0, -2.0), "Chest": Vector3(-4.0, 2.0, -2.0),
		"UpperChest": Vector3(-2.0, 2.0, -1.0), "Neck": Vector3(1.0, -2.0, 2.0), "Head": Vector3(-3.0, -6.0, 6.0),
		"LeftUpperArm": Vector3(13.8, -34.8, -9.1), "LeftLowerArm": Vector3(-24.2, 0.6, -8.2), "LeftHand": Vector3(-18.2, 7.0, -14.8),
		"LeftThumbProximal": Vector3(-11.2, 17.7, -23.4), "LeftThumbDistal": Vector3(1.3, -2.0, -23.9), "LeftIndexProximal": Vector3(1.5, -4.8, -51.8),
		"LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8), "LeftIndexDistal": Vector3(1.5, -3.0, -33.9), "LeftMiddleProximal": Vector3(1.5, -5.1, -55.0),
		"LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7), "LeftMiddleDistal": Vector3(1.5, -3.2, -35.9), "LeftRingProximal": Vector3(1.4, -5.4, -58.1),
		"LeftRingIntermediate": Vector3(0.8, -6.8, -73.7), "LeftRingDistal": Vector3(1.6, -3.4, -37.9), "LeftLittleProximal": Vector3(1.3, -5.7, -61.2),
		"LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6), "LeftLittleDistal": Vector3(1.6, -3.6, -40.0), "LeftUpperLeg": Vector3(-7.1, 8.3, -3.4),
		"LeftLowerLeg": Vector3(11.7, 0.2, 0.3), "LeftFoot": Vector3(-4.2, -0.1, 0.2), "RightUpperArm": Vector3(-27.3, -26.3, 15.3),
		"RightLowerArm": Vector3(-59.5, -17.7, 49.9), "RightHand": Vector3(-53.6, -2.4, -9.5), "RightIndexProximal": Vector3(0.3, 0.3, 4.0),
		"RightIndexIntermediate": Vector3(0.5, 0.6, 8.0), "RightIndexDistal": Vector3(0.4, 0.5, 6.0), "RightMiddleProximal": Vector3(0.3, 0.3, 4.2),
		"RightMiddleIntermediate": Vector3(0.5, 0.7, 8.4), "RightMiddleDistal": Vector3(0.4, 0.5, 6.3), "RightRingProximal": Vector3(0.3, 0.3, 4.5),
		"RightRingIntermediate": Vector3(0.6, 0.7, 8.9), "RightRingDistal": Vector3(0.4, 0.5, 6.7), "RightLittleProximal": Vector3(0.3, 0.4, 4.7),
		"RightLittleIntermediate": Vector3(0.6, 0.7, 9.4), "RightLittleDistal": Vector3(0.5, 0.5, 7.0), "RightUpperLeg": Vector3(-16.5, -34.4, -6.9),
		"RightLowerLeg": Vector3(13.2, -0.2, -0.3), "RightFoot": Vector3(1.6, 0.5, 4.5),
	},
}

const DAYO_ACTION := {
	"shift": Vector3(0.0000, -0.0550, -0.0100),
	"turns": {
		"Hips": Vector3(-2.0, -14.0, -0.0), "Spine": Vector3(-4.0, -3.0, 2.0), "Chest": Vector3(-6.0, -3.0, 3.0),
		"UpperChest": Vector3(-4.0, -2.0, 3.0), "Neck": Vector3(-4.0, 4.0, 2.0), "Head": Vector3(-10.0, 8.0, 4.0),
		"LeftUpperArm": Vector3(-16.3, -69.3, 120.9), "LeftLowerArm": Vector3(-20.8, 24.2, -8.0), "LeftHand": Vector3(-10.9, 30.3, -12.5),
		"LeftThumbProximal": Vector3(-11.2, 17.7, -23.4), "LeftThumbDistal": Vector3(1.3, -2.0, -23.9), "LeftIndexProximal": Vector3(1.5, -4.8, -51.8),
		"LeftIndexIntermediate": Vector3(1.2, -6.1, -65.8), "LeftIndexDistal": Vector3(1.5, -3.0, -33.9), "LeftMiddleProximal": Vector3(1.5, -5.1, -55.0),
		"LeftMiddleIntermediate": Vector3(1.0, -6.5, -69.7), "LeftMiddleDistal": Vector3(1.5, -3.2, -35.9), "LeftRingProximal": Vector3(1.4, -5.4, -58.1),
		"LeftRingIntermediate": Vector3(0.8, -6.8, -73.7), "LeftRingDistal": Vector3(1.6, -3.4, -37.9), "LeftLittleProximal": Vector3(1.3, -5.7, -61.2),
		"LeftLittleIntermediate": Vector3(0.6, -7.2, -77.6), "LeftLittleDistal": Vector3(1.6, -3.6, -40.0), "LeftUpperLeg": Vector3(-24.7, 39.8, 10.3),
		"LeftLowerLeg": Vector3(31.6, 0.6, 0.4), "LeftFoot": Vector3(-5.1, -0.9, -8.0), "RightUpperArm": Vector3(19.1, 6.4, -16.9),
		"RightLowerArm": Vector3(-37.2, 28.5, 2.6), "RightHand": Vector3(-3.6, -4.2, 4.0), "RightThumbProximal": Vector3(-12.1, -20.4, 26.8),
		"RightThumbDistal": Vector3(1.4, 2.3, 27.1), "RightIndexProximal": Vector3(0.9, 6.7, 71.8), "RightIndexIntermediate": Vector3(0.3, 7.7, 83.7),
		"RightIndexDistal": Vector3(1.6, 4.2, 45.9), "RightMiddleProximal": Vector3(0.7, 7.0, 76.1), "RightMiddleIntermediate": Vector3(-0.1, 8.0, 88.7),
		"RightMiddleDistal": Vector3(1.6, 4.5, 48.6), "RightRingProximal": Vector3(0.5, 7.4, 80.4), "RightRingIntermediate": Vector3(-0.5, 8.4, 93.8),
		"RightRingDistal": Vector3(1.5, 4.7, 51.4), "RightLittleProximal": Vector3(0.2, 7.7, 84.7), "RightLittleIntermediate": Vector3(-0.9, 8.7, 98.8),
		"RightLittleDistal": Vector3(1.5, 5.0, 54.1), "RightUpperLeg": Vector3(-21.8, -16.1, -11.1), "RightLowerLeg": Vector3(32.5, -0.7, -0.4),
		"RightFoot": Vector3(-8.5, 1.1, 9.6), "cape_1": Vector3(12.0, -0.0, 4.0), "cape_2": Vector3(14.0, -0.0, 2.0),
		"cape_3": Vector3(10.0, -0.0, -3.0), "cape_side_1": Vector3(8.0, -0.0, -10.0), "cape_side_2": Vector3(12.0, 0.0, -8.0),
		"cape_side_3": Vector3(10.0, -0.0, -5.0),
	},
}

static func apply(sk: Skeleton3D, pose: Dictionary) -> void:
	KitePose.reset(sk)
	KitePose.apply(sk, pose["turns"])
	var hips := sk.find_bone("Hips")
	var turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis
	sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * (pose["shift"] as Vector3))
