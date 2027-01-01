class_name MechModel
extends Node3D
## The real 3D mech: one skeleton per class plus one skinned mesh per slot (GDD 5.2.3), with
## weapons, cape and boss trophies. Replaces the capsule placeholder whenever the files exist.
## The models face +Z; this node turns them by 180 degrees because the game's forward is -Z.
## Material: assets/materials/mech_part.tres duplicated per mech (colours, thrust glow).

const SLOTS: Array[String] = ["helm", "torso", "l_shoulder", "r_shoulder", "l_arm", "r_arm", "l_leg", "r_leg"]
const BASE := "res://assets/parts/%s/"
const TROPHY_DIR := "res://assets/models/trophies/"
## ability id -> [slot name, trophy file]
const TROPHIES := {
	&"landing_slam": ["r_leg", "tro_hammerschlag"], &"updraft": ["l_leg", "tro_aufwind"],
	&"ember_edge": ["r_arm", "tro_glutklinge"], &"boiler_pressure": ["torso", "tro_kesseldruck"],
	&"last_spark": ["l_shoulder", "tro_funke"], &"blade_dance": ["l_arm", "tro_klingentanz"],
}
## Blades of Klingentanz point up on Falke and Bastion (docs/MODELING_GUIDE.md, trophy mounts).
const TROPHY_ROLL := {"falke": {"l_arm": 180.0}, "bastion": {"l_arm": 180.0}}
const WEAPONS := {
	"klinge": {"sword": "socket_weapon_R", "scabbard": "socket_hip_R"},
	"falke": {"spear": "socket_weapon_R", "winch": "socket_winch_L"},
	"bastion": {"hammer": "socket_weapon_R", "shield": "socket_shield_L"},
}
const HEIGHT := {"klinge": 5.0, "falke": 7.0, "bastion": 9.0}

var cls: String = ""
var skeleton: Skeleton3D
var material: ShaderMaterial
var meshes: Dictionary = {}      ## slot name -> MeshInstance3D
var _trophy_nodes: Array[Node] = []

static func available(class_id: String) -> bool:
	return ResourceLoader.exists((BASE % class_id) + "%s_skeleton.glb" % class_id)

## Builds the mech; returns false when the files are missing (caller keeps the placeholder).
func build(class_id: String, variant: String = "default") -> bool:
	if not available(class_id):
		return false
	cls = class_id
	rotation.y = PI
	var base := BASE % class_id
	var scene := (load(base + "%s_skeleton.glb" % class_id) as PackedScene).instantiate()
	add_child(scene)
	var skels := scene.find_children("*", "Skeleton3D", true, false)
	if skels.is_empty():
		return false
	skeleton = skels[0]
	material = (load("res://assets/materials/mech_part.tres") as ShaderMaterial).duplicate()
	material.set_shader_parameter("recolor", true)
	material.set_shader_parameter("rarity", 1.0)
	material.set_shader_parameter("machine_scale", HEIGHT[class_id] / 5.0)
	var lib := get_node_or_null("/root/SurfaceLibrary")
	if lib != null:
		if lib.is_ready or lib.detail_data != null:
			lib.apply_to(material)
		else:
			lib.detail_ready.connect(func(): lib.apply_to(material), CONNECT_ONE_SHOT)
	var files := {}
	for slot in SLOTS:
		files[slot] = base + "%s/%s.glb" % [slot, variant]
	files["cape"] = base + "torso/%s_cape.glb" % variant
	for slot in ["l_shoulder", "r_shoulder"]:
		if ResourceLoader.exists(base + slot + "/default_boiler.glb"):
			files[slot + "_boiler"] = base + slot + "/default_boiler.glb"
	for slot: String in files:
		var path: String = files[slot]
		if not ResourceLoader.exists(path):
			path = path.replace(variant, "default")
		if not ResourceLoader.exists(path):
			continue
		var src: Node = (load(path) as PackedScene).instantiate()
		var found := src.find_children("*", "MeshInstance3D", true, false)
		if not found.is_empty():
			var mi := found[0] as MeshInstance3D
			var part := MeshInstance3D.new()
			part.name = slot
			part.mesh = mi.mesh
			part.skin = mi.skin
			part.material_override = material
			skeleton.add_child(part)
			part.skeleton = part.get_path_to(skeleton)
			meshes[slot] = part
		src.free()
	var weapons: Dictionary = WEAPONS[class_id]
	for w: String in weapons:
		var f := base + "weapon/%s.glb" % w
		if ResourceLoader.exists(f) and skeleton.find_bone(weapons[w]) >= 0:
			var at := BoneAttachment3D.new()
			skeleton.add_child(at)
			at.bone_name = weapons[w]
			at.add_child((load(f) as PackedScene).instantiate())
	_pose_stand()
	return true

func set_colors(primary: Color, secondary: Color, tertiary: Color = Color(0.44, 0.10, 0.11)) -> void:
	if material == null:
		return
	material.set_shader_parameter("primary_color", primary)
	material.set_shader_parameter("secondary_color", secondary)
	material.set_shader_parameter("tertiary_color", tertiary)

func set_thrust(level: float) -> void:
	if material != null:
		material.set_shader_parameter("thrust_level", clampf(level, 0.0, 1.0))

## Per slot damage from MechParts (0 pristine .. 1 destroyed).
func sync_wear(parts: MechParts) -> void:
	for i in SLOTS.size():
		var mi: MeshInstance3D = meshes.get(SLOTS[i])
		if mi != null:
			mi.set_instance_shader_parameter("part_wear", parts.wear_ratio(i as MechPartData.SlotType))

## Shows the trophy of every boss ability that is currently equipped.
func refresh_trophies() -> void:
	for n in _trophy_nodes:
		if is_instance_valid(n):
			n.get_parent().queue_free()
	_trophy_nodes.clear()
	if skeleton == null:
		return
	var ss := get_node_or_null("/root/SaveSystem")
	if ss == null:
		return
	var k: float = HEIGHT[cls] / 5.0
	for ability: StringName in TROPHIES:
		if not ss.is_ability_active(ability):
			continue
		var slot: String = TROPHIES[ability][0]
		var bone := "trophy_mount_" + slot
		var f: String = TROPHY_DIR + str(TROPHIES[ability][1]) + ".glb"
		if skeleton.find_bone(bone) < 0 or not ResourceLoader.exists(f):
			continue
		var at := BoneAttachment3D.new()
		skeleton.add_child(at)
		at.bone_name = bone
		var n := (load(f) as PackedScene).instantiate() as Node3D
		n.rotation_degrees.z = float(TROPHY_ROLL.get(cls, {}).get(slot, 0.0))
		n.scale = Vector3.ONE * k
		at.add_child(n)
		_trophy_nodes.append(n)

## Relaxed standing pose (same as the review tool's "stand").
func _pose_stand() -> void:
	var t := {"upper_arm.L": Vector3(0, 0, -26), "upper_arm.R": Vector3(0, 0, 26),
			"forearm.L": Vector3(-14, 0, 0), "forearm.R": Vector3(-14, 0, 0)}
	if skeleton.find_bone("socket_shield_L") >= 0:   # Bastion rests its hand on the hammer
		t.merge({"upper_arm.R": Vector3(10, 0, 26), "forearm.R": Vector3(-66, 0, 20), "hand.R": Vector3(20, 0, 0),
				"socket_weapon_R": Vector3(39.5, -122.4, -127.5)}, true)
	for i in skeleton.get_bone_count():
		var n := skeleton.get_bone_name(i)
		if not t.has(n):
			continue
		var e: Vector3 = t[n]
		var q := Quaternion.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var g := skeleton.get_bone_global_rest(i).basis.get_rotation_quaternion()
		skeleton.set_bone_pose_rotation(i, skeleton.get_bone_pose_rotation(i) * (g.inverse() * q * g))
