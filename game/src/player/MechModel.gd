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
## `variant` is the armour set of all slots, `parts` overrides single slots: {"helm": "alt1"}. Missing files fall back to default.
func build(class_id: String, variant: String = "default", parts: Dictionary = {}) -> bool:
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
		files[slot] = _first_existing(base + slot, [str(parts.get(slot, variant)), "default"])
	files["cape"] = _first_existing(base + "torso", [variant + "_cape", "default_cape"])
	for slot in ["l_shoulder", "r_shoulder"]:
		# the copper boilers belong to the standard shoulders of Bastion only
		if String(files[slot]).ends_with("/default.glb"):
			files[slot + "_boiler"] = _first_existing(base + slot, ["default_boiler"])
	for slot: String in files:
		var path: String = files[slot]
		if path.is_empty():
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
	_fit_inner(base, String(files["torso"]))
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

## The inside of the suit belongs to the torso it was built for: torso/<set>_inner.glb.
func _fit_inner(_base: String, torso: String) -> void:
	var f := torso.trim_suffix(".glb") + "_inner.glb"
	if not ResourceLoader.exists(f):
		return
	var src: Node = (load(f) as PackedScene).instantiate()
	var mi := src.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	inner = MeshInstance3D.new()
	inner.name = "suit_inner"
	inner.mesh = mi.mesh
	inner.skin = mi.skin
	inner.material_override = material
	inner.visible = false
	skeleton.add_child(inner)
	inner.skeleton = inner.get_path_to(skeleton)
	src.free()

static func _first_existing(dir: String, names: Array) -> String:
	for n: String in names:
		if ResourceLoader.exists("%s/%s.glb" % [dir, n]):
			return "%s/%s.glb" % [dir, n]
	return ""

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

## ---------------------------------------------------------------- procedural animation
## The models carry no animations, so bones are posed in code: run cycle, flight poses, landing
## crouch, attack swings. Angles are degrees about the MODEL's axes (model faces +Z):
## thigh -x = leg forward, shin +x = knee bends back, spine +x = lean forward, forearm -x = bends up.
const BLEND_RATE := 14.0

var body: MechBody
var _phase: float = 0.0
var _cur: Dictionary = {}           ## bone name -> Vector3 euler (smoothed)
var _rest_q: Dictionary = {}        ## bone index -> rest rotation
var _pelvis_rest: Vector3 = Vector3.ZERO
var _pelvis_idx: int = -1
var _atk_kind: int = 0              ## MechCombat.Kind
var _atk_t: float = 0.0             ## 0..1 progress of the running attack
var _shield_up: bool = false
## All three mechs are worn like suits: the pilot stands in the trunk, so it cannot bend. The forward lean
## of the spine goes into the pelvis and the twist into the slewing ring below the trunk (see trunk_turns).
var lean_in_hips: bool = true

func _stand() -> Dictionary:
	var t := {"upper_arm.L": Vector3(0, 0, -26), "upper_arm.R": Vector3(0, 0, 26),
			"forearm.L": Vector3(-14, 0, 0), "forearm.R": Vector3(-14, 0, 0)}
	if skeleton.find_bone("socket_shield_L") >= 0:   # Bastion rests its hand on the hammer
		t.merge({"upper_arm.R": Vector3(10, 0, 26), "forearm.R": Vector3(-66, 0, 20), "hand.R": Vector3(20, 0, 0),
				"socket_weapon_R": Vector3(39.5, -122.4, -127.5)}, true)
	return t

func _pose_stand() -> void:
	_pelvis_idx = skeleton.find_bone("pelvis")
	if _pelvis_idx >= 0:
		_pelvis_rest = skeleton.get_bone_rest(_pelvis_idx).origin
	for i in skeleton.get_bone_count():
		_rest_q[i] = skeleton.get_bone_rest(i).basis.get_rotation_quaternion()
	_cur = _stand()
	_apply(_cur, 0.0)

## Called by MechCombat every tick: which attack is running and how far along it is.
func set_attack(kind: int, progress: float) -> void:
	_atk_kind = kind
	_atk_t = progress

func set_shield(up: bool) -> void:
	_shield_up = up

func _process(delta: float) -> void:
	if skeleton == null or body == null:
		return
	var horiz := Vector2(body.velocity.x, body.velocity.z).length()
	animate(delta, body.state, horiz, body.velocity.y)

func animate(delta: float, state: int, horiz_speed: float, vy: float) -> void:
	var k: float = HEIGHT[cls] / 5.0
	var target := _stand()
	var bob := 0.0
	var crouch := 0.0
	if state == MechBody.State.GROUND:
		var s := clampf(horiz_speed / maxf(body.run_speed, 0.1), 0.0, 1.0)
		if horiz_speed > 0.3:
			_phase += horiz_speed / (HEIGHT[cls]) * TAU * delta
		var amp := 38.0 * s
		var sw := sin(_phase)
		target["thigh.L"] = Vector3(-amp * sw, 0, 0)
		target["thigh.R"] = Vector3(amp * sw, 0, 0)
		target["shin.L"] = Vector3(8.0 * s + amp * 1.1 * maxf(0.0, cos(_phase)), 0, 0)
		target["shin.R"] = Vector3(8.0 * s + amp * 1.1 * maxf(0.0, -cos(_phase)), 0, 0)
		target["upper_arm.L"] = Vector3(amp * 0.8 * sw, 0, -20)
		target["upper_arm.R"] = Vector3(-amp * 0.8 * sw, 0, 20)
		target["forearm.L"] = Vector3(-14 - 30 * s, 0, 0)
		target["forearm.R"] = Vector3(-14 - 30 * s, 0, 0)
		target["spine_upper"] = Vector3(3 + 12 * s, amp * 0.25 * sw, 0)
		bob = 0.035 * k * absf(sin(_phase)) * s
		if _stand().has("socket_weapon_R") and s > 0.05:   # Bastion keeps the hammer arm steadier
			target["upper_arm.R"] = _stand()["upper_arm.R"]
			target["forearm.R"] = _stand()["forearm.R"]
	elif state == MechBody.State.LAND:
		crouch = clampf(1.0 - body.state_time / maxf(body.land_time, 0.05), 0.0, 1.0)
		target["thigh.L"] = Vector3(-35 * crouch, 0, 0)
		target["thigh.R"] = Vector3(-35 * crouch, 0, 0)
		target["shin.L"] = Vector3(60 * crouch, 0, 0)
		target["shin.R"] = Vector3(60 * crouch, 0, 0)
		target["spine_upper"] = Vector3(18 * crouch, 0, 0)
		target["upper_arm.L"] = Vector3(-20 * crouch, 0, -4 * crouch - 26 * (1.0 - crouch))
		target["upper_arm.R"] = Vector3(-20 * crouch, 0, 4 * crouch + 26 * (1.0 - crouch))
	elif state == MechBody.State.LAUNCH:
		target["thigh.L"] = Vector3(-8, 0, 0)
		target["thigh.R"] = Vector3(-8, 0, 0)
		target["shin.L"] = Vector3(20, 0, 0)
		target["shin.R"] = Vector3(20, 0, 0)
		target["spine_upper"] = Vector3(12, 0, 0)
		target["upper_arm.L"] = Vector3(30, 0, -14)
		target["upper_arm.R"] = Vector3(30, 0, 14)
	elif state == MechBody.State.GLIDE:
		var lean := clampf(horiz_speed / 22.0, 0.0, 1.0)
		target["spine_upper"] = Vector3(12 + 28 * lean, 0, 0)
		target["thigh.L"] = Vector3(12, 0, 0)
		target["thigh.R"] = Vector3(14, 0, 0)
		target["shin.L"] = Vector3(18, 0, 0)
		target["shin.R"] = Vector3(22, 0, 0)
		# the bind pose has the arms half raised: 26 degrees inwards let them hang, a turn outwards spreads them (GDD: glide)
		target["upper_arm.L"] = Vector3(-12, 0, 18)
		target["upper_arm.R"] = Vector3(-12, 0, -18)
		target["forearm.L"] = Vector3(-8, 0, 0)
		target["forearm.R"] = Vector3(-8, 0, 0)
	elif state == MechBody.State.BOOST:
		target["spine_lower"] = Vector3(14, 0, 0)
		target["spine_upper"] = Vector3(48, 0, 0)
		target["head"] = Vector3(-42, 0, 0)
		target["thigh.L"] = Vector3(22, 0, 0)
		target["thigh.R"] = Vector3(22, 0, 0)
		target["shin.L"] = Vector3(10, 0, 0)
		target["shin.R"] = Vector3(10, 0, 0)
		target["upper_arm.L"] = Vector3(52, 0, -10)
		target["upper_arm.R"] = Vector3(52, 0, 10)
		target["forearm.L"] = Vector3(-6, 0, 0)
		target["forearm.R"] = Vector3(-6, 0, 0)
	elif state == MechBody.State.HOVER:
		target["thigh.L"] = Vector3(-10, 0, 0)
		target["thigh.R"] = Vector3(6, 0, 0)
		target["shin.L"] = Vector3(16, 0, 0)
		target["shin.R"] = Vector3(22, 0, 0)
		target["upper_arm.L"] = Vector3(0, 0, -6)
		target["upper_arm.R"] = Vector3(0, 0, 6)
	if _shield_up and skeleton.find_bone("socket_shield_L") >= 0:
		target["upper_arm.L"] = Vector3(-72, 0, -10)
		target["forearm.L"] = Vector3(-50, 0, 0)
	_add_attack(target)
	# smooth towards the target
	var w := 1.0 - exp(-BLEND_RATE * delta)
	for bone: String in target:
		var cur: Vector3 = _cur.get(bone, Vector3.ZERO)
		_cur[bone] = cur.lerp(target[bone], w)
	for bone: String in _cur.keys():
		if not target.has(bone):
			_cur[bone] = (_cur[bone] as Vector3).lerp(Vector3.ZERO, w)
			if (_cur[bone] as Vector3).length() < 0.05:
				_cur.erase(bone)
	var pelvis_drop := -0.3 * k * crouch + bob
	_apply(_cur, pelvis_drop)

## Right arm swing and torso twist while an attack runs (0..1 progress).
func _add_attack(t: Dictionary) -> void:
	if _atk_kind == 0:
		return
	var p := clampf(_atk_t, 0.0, 1.0)
	var heavy := _atk_kind == 2
	var wind := 1.0 - smoothstep(0.0, 0.35, p)          # raised at the start
	var strike := smoothstep(0.25, 0.5, p) * (1.0 - smoothstep(0.7, 1.0, p))
	var arm_x := lerpf(-70.0 if not heavy else -125.0, 35.0 if not heavy else 45.0, 1.0 - wind) * (0.4 + 0.6 * maxf(strike, wind))
	t["upper_arm.R"] = Vector3(arm_x, -10.0 if heavy else 0.0, 22.0)
	t["forearm.R"] = Vector3(-30.0 + 20.0 * strike, 0, 0)
	var twist := (30.0 if heavy else 20.0) * (strike - wind * 0.8)
	var sp: Vector3 = t.get("spine_upper", Vector3.ZERO)
	t["spine_upper"] = Vector3(sp.x + (10.0 if heavy else 4.0) * strike, twist, 0)

## Same pose with a stiff trunk. The poses above keep their old meaning (spine +x = lean forward, thigh = angle of the
## leg in the world); here the pelvis takes the whole lean, both thighs turn back by it, so the legs stay where they were,
## and the twist becomes the turn of the slewing ring at spine_lower. Plates that hang on a hinge in front of and behind
## the legs (bones skirt_front, skirt_back) hang down and give way to the thighs.
static func trunk_turns(t: Dictionary) -> Dictionary:
	var lo: Vector3 = t.get("spine_lower", Vector3.ZERO)
	var up: Vector3 = t.get("spine_upper", Vector3.ZERO)
	var lean := lo.x + up.x
	var out := t.duplicate()
	out.erase("spine_upper")
	out["spine_lower"] = Vector3(0, lo.y + up.y, lo.z + up.z)
	out["pelvis"] = (t.get("pelvis", Vector3.ZERO) as Vector3) + Vector3(lean, 0, 0)
	var fore := 0.0
	var back := 0.0
	for side: String in ["thigh.L", "thigh.R"]:
		var leg: Vector3 = t.get(side, Vector3.ZERO)
		fore = minf(fore, leg.x)
		back = maxf(back, leg.x)
		out[side] = leg - Vector3(lean, 0, 0)
	out["skirt_front"] = Vector3(fore * 0.9 + minf(back * 0.5, 8.0) * float(fore == 0.0) - lean, 0, 0)
	out["skirt_back"] = Vector3(back * 0.9 - lean, 0, 0)
	return out

## Way of the pelvis that keeps both hip joints in place while it leans.
func _hip_shift(lean_deg: float) -> Vector3:
	var hip := skeleton.find_bone("thigh.L")
	if hip < 0 or _pelvis_idx < 0:
		return Vector3.ZERO
	var arm := skeleton.get_bone_global_rest(hip).origin - skeleton.get_bone_global_rest(_pelvis_idx).origin
	arm.x = 0.0
	return arm - Basis(Vector3.RIGHT, deg_to_rad(lean_deg)) * arm

func _apply(turns: Dictionary, pelvis_drop: float) -> void:
	var t := trunk_turns(turns) if lean_in_hips else turns
	for bone: String in t:
		var i := skeleton.find_bone(bone)
		if i < 0:
			continue
		var e: Vector3 = t[bone]
		var q := Quaternion.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var g := skeleton.get_bone_global_rest(i).basis.get_rotation_quaternion()
		skeleton.set_bone_pose_rotation(i, _rest_q[i] * (g.inverse() * q * g))
	# bones that are no longer animated return to rest
	for i in skeleton.get_bone_count():
		var n := skeleton.get_bone_name(i)
		if not t.has(n) and skeleton.get_bone_pose_rotation(i) != _rest_q[i]:
			skeleton.set_bone_pose_rotation(i, _rest_q[i])
	if _pelvis_idx >= 0:
		var way := _hip_shift((t["pelvis"] as Vector3).x) if t.has("pelvis") else Vector3.ZERO
		skeleton.set_bone_pose_position(_pelvis_idx, _pelvis_rest + way + Vector3(0, pelvis_drop, 0))
	aim_rams(skeleton)
	if _suit_open > 0.0:
		_suit().call("apply_open", skeleton, _suit_open, suit_worn)

## A ram has one bone per end: ram_<joint> carries the barrel, rod_<joint> the rod. Both look at each other in every pose.
static func aim_rams(sk: Skeleton3D) -> void:
	for joint: String in ["elbow", "knee"]:
		for side: String in [".L", ".R"]:
			var a := sk.find_bone("ram_" + joint + side)
			var b := sk.find_bone("rod_" + joint + side)
			if a < 0 or b < 0:
				continue
			for i: int in [a, b]:
				sk.set_bone_pose_rotation(i, sk.get_bone_rest(i).basis.get_rotation_quaternion())
			var pa := sk.get_bone_global_pose(a)
			var pb := sk.get_bone_global_pose(b)
			_look(sk, a, pa, (pb.origin - pa.origin).normalized())
			_look(sk, b, pb, (pa.origin - pb.origin).normalized())

static func _look(sk: Skeleton3D, i: int, now: Transform3D, to: Vector3) -> void:
	var turn := Quaternion(now.basis.y.normalized(), to)
	var up := sk.get_bone_global_pose(sk.get_bone_parent(i)).basis.get_rotation_quaternion()
	sk.set_bone_pose_rotation(i, up.inverse() * turn * now.basis.get_rotation_quaternion())

## ---------------------------------------------------------------- the worn suit
## Klinge opens like a suit: visor, chest doors, belly door. 0 = closed, 1 = open; the inside (mesh suit_inner) is only
## drawn while it is open. Poses, places and the moves of the doors are data in KlingeSuit.gd.
var inner: MeshInstance3D
var _suit_open: float = 0.0
var suit_worn: bool = false      ## the pilot is inside: the shoulder bars stay closed over her

func _suit() -> GDScript:
	return load("res://src/player/KlingeSuit.gd")

func has_suit() -> bool:
	return inner != null

func set_suit_open(k: float) -> void:
	if not has_suit():
		return
	_suit_open = clampf(k, 0.0, 1.0)
	inner.visible = _suit_open > 0.0
	_apply(_cur, 0.0)
