extends Node3D
## Shows delivered models in the engine and saves pictures of them.
##
## godot --path game res://scenes/test/ModelReview.tscn -- out=/tmp/shots mech=klinge
## godot --path game res://scenes/test/ModelReview.tscn -- out=/tmp/shots files=res://a.glb,res://b.glb
## Options: views=front,q,back  rarity=0..2  wear=0..1  thrust=0..1  pose=rest|stand|stride  lod=1
##          boilers=0 (Bastion without the shoulder boilers)  shadow=metres (reach of the sun shadow)
## files= also takes tell=part,part (warning glow of single body parts) and broken=part,part (damaged version).
## files= also takes attach=socket:res://weapon.glb (on the first model), pose= and turns=bone:x;y;z,... to test the bending of a skinned model.
## files= also takes gel=0..1 (gel fill of the repair cartridge).
## files= also takes core=open:charge:dying:rise:crystal:ring:spread:claw for the Aether core (AetherCoreRig.review).
## mech= also takes trophies=1 (all six boss trophies on trophy_mount_<slot>), trophy=slot:tro_name,...,
##          shader=/abs/x.gdshader (tries another version of the player shader), bench=frames (GPU time of the picture)
##          and trophyfit=1 (prints intersections with the other parts and how deep the piece sits in its pad).

const PART_SLOTS := ["helm", "torso", "l_shoulder", "r_shoulder", "l_arm", "r_arm", "l_leg", "r_leg"]
const HEIGHT := {"klinge": 5.0, "falke": 7.0, "bastion": 9.0}
const YAW := {"front": 0.0, "q": -30.0, "ql": 35.0, "side": 90.0, "back": 180.0, "qb": 150.0, "qbr": 210.0}
## Slot -> model list 4.7c: the trophy that sits on that part's mount.
const TROPHIES := {"torso": "tro_kesseldruck", "l_shoulder": "tro_funke", "l_arm": "tro_klingentanz",
		"r_arm": "tro_glutklinge", "l_leg": "tro_aufwind", "r_leg": "tro_hammerschlag"}
const TROPHY_DIR := "res://assets/models/trophies/"
## Turn of a trophy on its seat in degrees, per class and slot. The blades of Klingentanz point down on Klinge, where the
## pauldron is above them, and up on Falke and Bastion, where the winch and the elbow plates are below.
const TROPHY_ROLL := {"falke": {"l_arm": 180.0}, "bastion": {"l_arm": 180.0}}

var opt := {}
var material: ShaderMaterial   # player mechs
var machine: ShaderMaterial    # everything else made of metal
var stage: SubViewport


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	stage = SubViewport.new()
	var size: PackedStringArray = str(opt.get("size", "1100x1400")).split("x")
	stage.size = Vector2i(int(size[0]), int(size[1]))
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	add_child(stage)
	_stage()
	if not SurfaceLibrary.is_ready:
		await SurfaceLibrary.ready_to_use
	material = load("res://assets/materials/mech_part.tres")
	machine = load("res://assets/materials/machine.tres")
	if opt.has("shader"):
		var sh := Shader.new()
		sh.code = FileAccess.get_file_as_string(opt["shader"]).replace("\"aegis_palette", "\"res://assets/shaders/aegis_palette")
		material.shader = sh
		machine.shader = sh
	for m: ShaderMaterial in [material, machine]:
		m.set_shader_parameter("rarity", float(opt.get("rarity", "1")))
		m.set_shader_parameter("wear_ratio", float(opt.get("wear", "0")))
		m.set_shader_parameter("repair_ratio", float(opt.get("repair", "0")))
		m.set_shader_parameter("thrust_level", float(opt.get("thrust", "0")))
	for c in ["primary", "secondary", "tertiary"]:
		if opt.has(c):
			material.set_shader_parameter(c + "_color", Color(opt[c]))
	var box := AABB()
	if opt.has("mech"):
		for part in opt["mech"].split(","):
			var m := build_mech(part, opt.get("variant", "default"))
			stage.add_child(m)
			m.position.x = box.end.x + HEIGHT[part] * 0.32 if box.size != Vector3.ZERO else 0.0
			var b := AABB(m.position - Vector3(HEIGHT[part] * 0.3, 0, 0.5), Vector3(HEIGHT[part] * 0.6, HEIGHT[part], 1))
			box = b if box.size == Vector3.ZERO else box.merge(b)
		if opt.has("also"):   # extra models beside a mech: also=res://a.glb,res://b.glb
			for f in str(opt["also"]).split(","):
				var n2: Node3D = (load(f) as PackedScene).instantiate()
				stage.add_child(n2)
				_part_states(n2)
				_shape_keys(n2)
				if opt.has("pose") or opt.has("turns"):
					for sk: Skeleton3D in n2.find_children("*", "Skeleton3D", true, false):
						_pose(sk, opt.get("pose", "turns"))
				var b2 := _bounds(n2)
				n2.position.x = box.end.x + 0.45 - b2.position.x
				b2.position.x += n2.position.x
				box = box.merge(b2)
	elif opt.has("files"):
		var x := 0.0
		for f in opt["files"].split(","):
			var n: Node3D = (load(f) as PackedScene).instantiate()
			stage.add_child(n)
			_part_states(n)
			_shape_keys(n)
			if opt.has("core") and "aether_core_boss" in f:
				load("res://src/enemies/AetherCoreRig.gd").review(n, str(opt["core"]))
			if opt.has("gel"):   # gel=0..1: fill of the repair cartridge (instance parameter of repair_gel.gdshader)
				for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
					if String(mi.name).begins_with("gel"):
						mi.set_instance_shader_parameter("gel_fill", float(opt["gel"]))
			n.position.y = float(opt.get("lift", "0"))   # lift=metres: flying models have their origin in the middle
			var b := _bounds(n)
			n.position.x = x - b.position.x
			if opt.has("attach") and x == 0.0:   # attach=socket:res://weapon.glb,... on the first model
				for row in str(opt["attach"]).split(","):
					var at := BoneAttachment3D.new()
					n.find_children("*", "Skeleton3D", true, false)[0].add_child(at)
					at.bone_name = row.get_slice(":", 0)
					at.add_child((load(row.substr(row.find(":") + 1)) as PackedScene).instantiate())
			if opt.has("pose") or opt.has("turns"):
				for sk: Skeleton3D in n.find_children("*", "Skeleton3D", true, false):
					_pose(sk, opt.get("pose", "turns"))
			x += b.size.x + maxf(0.25, b.size.x * 0.15)
			b.position.x += n.position.x
			box = b if box.size == Vector3.ZERO else box.merge(b)
		if opt.has("person"):   # 1.75 m scale figure
			var who := MeshInstance3D.new()
			var cap := CapsuleMesh.new()
			cap.radius = 0.25
			cap.height = 1.75
			who.mesh = cap
			who.position = Vector3(box.position.x - 0.8, 0.875, box.end.z)
			stage.add_child(who)
			box = box.merge(AABB(who.position - Vector3(0.3, 0.875, 0.3), Vector3(0.6, 1.75, 0.6)))
	if "/mission2/" in str(opt.get("files", "")):   # weathered iron, brick and glass of the foundry kit
		load("res://assets/models/mission2/materials/works_materials.gd").apply(stage)
	if opt.has("trophyfit"):
		for i in 5:
			await get_tree().process_frame
		_trophy_fit()
	await _shoot(box)
	get_tree().quit()


## The same swap as MechAssembler (GDD 5.2.3): one skeleton, the part only gives mesh and skin.
func build_mech(cls: String, variant: String) -> Node3D:
	var base := "res://assets/parts/%s/" % cls
	var root := Node3D.new()
	root.name = cls
	var scene: Node = (load(base + "%s_skeleton.glb" % cls) as PackedScene).instantiate()
	root.add_child(scene)
	var sk: Skeleton3D = scene.find_children("*", "Skeleton3D", true, false)[0]
	var files := {}
	var mix := {}   # mix=helm:alt1,l_shoulder:alt1 fits single parts of another armour set
	for row in str(opt.get("mix", "")).split(",", false):
		mix[row.get_slice(":", 0)] = row.get_slice(":", 1)
	for slot in PART_SLOTS:
		files[slot] = base + "%s/%s.glb" % [slot, mix.get(slot, variant)]
	files["cape"] = base + "torso/%s_cape.glb" % variant
	if opt.get("boilers", "1") != "0":   # Bastion's shoulder boilers are separate pieces
		for slot in ["l_shoulder", "r_shoulder"]:
			if (str(files[slot]).ends_with("/default.glb") or not ResourceLoader.exists(files[slot])) and ResourceLoader.exists(base + slot + "/default_boiler.glb"):
				files[slot + "_boiler"] = base + slot + "/default_boiler.glb"
	for slot in files:
		if not ResourceLoader.exists(files[slot]):
			files[slot] = str(files[slot]).get_base_dir() + ("/default_cape.glb" if slot == "cape" else "/default.glb")
		var src: Node = (load(files[slot]) as PackedScene).instantiate()
		var mi: MeshInstance3D = src.find_children("*", "MeshInstance3D", true, false)[0]
		var part := MeshInstance3D.new()
		part.name = slot
		part.mesh = mi.mesh
		part.skin = mi.skin
		part.material_override = material
		sk.add_child(part)
		part.skeleton = part.get_path_to(sk)
		_slot_state(part, slot)
		src.free()
	if opt.has("mounts") and opt["mounts"] != "0":
		_show_mounts(sk)
	if opt.has("trophies") or opt.has("trophy"):
		_show_trophies(sk, HEIGHT[cls] / 5.0, cls)
	var weapons := {"klinge": {"sword": "socket_weapon_R", "scabbard": "socket_hip_R"},
			"falke": {"spear": "socket_weapon_R", "winch": "socket_winch_L"},
			"bastion": {"hammer": "socket_weapon_R", "shield": "socket_shield_L"}}
	for w in weapons[cls]:
		var f := base + "weapon/%s.glb" % w
		if ResourceLoader.exists(f) and sk.find_bone(weapons[cls][w]) >= 0:
			var at := BoneAttachment3D.new()
			sk.add_child(at)
			at.bone_name = weapons[cls][w]
			var n: Node3D = (load(f) as PackedScene).instantiate()
			at.add_child(n)
	root.ready.connect(_pose.bind(sk, opt.get("pose", "stand")))
	if cls == "falke" and ResourceLoader.exists(base + "weapon/anchor.glb"):
		root.ready.connect(_hang_anchor.bind(sk, base + "weapon/"))
	return root


## Falke's anchor on a short chain, straight down from the eye of the winch (falke.py: CHAIN_EYE).
func _hang_anchor(sk: Skeleton3D, dir: String) -> void:
	var top := sk.global_transform * (sk.get_bone_global_pose(sk.find_bone("socket_winch_L")) * Vector3(0.205, 0.475, -0.105))
	var n := 5
	for i in n + 1:
		var s: Node3D = (load(dir + ("chain_link.glb" if i < n else "anchor.glb")) as PackedScene).instantiate()
		sk.get_parent().add_child(s)
		s.global_position = top + Vector3.DOWN * (0.12 + 0.156 * i - (0.06 if i == n else 0.0))
		s.rotation.y = PI * 0.5 * (i % 2)


func _pose(sk: Skeleton3D, pose: String) -> void:
	if pose == "rest":
		return
	var t := {"upper_arm.L": Vector3(0, 0, -26), "upper_arm.R": Vector3(0, 0, 26),
			"forearm.L": Vector3(-14, 0, 0), "forearm.R": Vector3(-14, 0, 0)}
	if sk.find_bone("socket_shield_L") >= 0:   # Bastion rests its hand on the hammer
		t.merge({"upper_arm.R": Vector3(10, 0, 26), "forearm.R": Vector3(-66, 0, 20), "hand.R": Vector3(20, 0, 0),
				"socket_weapon_R": Vector3(39.5, -122.4, -127.5)}, true)
	if pose == "stride":
		t = {"upper_arm.L": Vector3(40, 0, -22), "upper_arm.R": Vector3(-62, 0, 20),
			"forearm.L": Vector3(-50, 0, 0), "forearm.R": Vector3(-38, 0, 0), "thigh.L": Vector3(-38, 0, 0),
			"shin.L": Vector3(42, 0, 0), "thigh.R": Vector3(26, 0, 0), "shin.R": Vector3(34, 0, 0),
			"foot.R": Vector3(-22, 0, 0), "spine_upper": Vector3(8, 14, 0), "head": Vector3(-6, -18, 0)}
	if pose == "relaxed" and sk.find_bone("LeftUpperLeg") >= 0:   # Kite standing, the pose of the game; a mech beside her keeps its stand
		KitePose.apply_relaxed(sk)
		t = {}
	if opt.has("turns"):   # turns=upper_arm.L:40;0;-22,forearm.L:-50;0;0 (degrees about the model's axes)
		t = {} if pose == "turns" else t
		for row in str(opt["turns"]).split(","):
			var v := row.get_slice(":", 1).split(";")
			t[row.get_slice(":", 0)] = Vector3(float(v[0]), float(v[1]), float(v[2]))
	# turns are given about the model's axes, in the order parent before child
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if not t.has(n):
			continue
		var e: Vector3 = t[n]
		var q := Quaternion.from_euler(Vector3(deg_to_rad(e.x), deg_to_rad(e.y), deg_to_rad(e.z)))
		var g := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i) * (g.inverse() * q * g))
	MechModel.aim_rams(sk)


## Per-slot wear and gel for mixed damage (wear_slots=torso:0.2,helm:0.8 repair_slots=torso:0.4).
func _slot_state(part: MeshInstance3D, slot: String) -> void:
	for row in str(opt.get("wear_slots", "")).split(",", false):
		var kv := row.split(":")
		if kv.size() == 2 and kv[0] == slot:
			part.set_instance_shader_parameter("part_wear", float(kv[1]))
	for row in str(opt.get("repair_slots", "")).split(",", false):
		var kv := row.split(":")
		if kv.size() == 2 and kv[0] == slot:
			part.set_instance_shader_parameter("part_repair", float(kv[1]))


## Test arrows on the trophy_mount_<slot> bones: red along bone +Z (out of the surface), green along +Y.
func _show_mounts(sk: Skeleton3D) -> void:
	for b in sk.get_bone_count():
		var bn := sk.get_bone_name(b)
		if not bn.begins_with("trophy_mount_"):
			continue
		var at := BoneAttachment3D.new()
		at.bone_name = bn
		sk.add_child(at)
		var root := Node3D.new()
		at.add_child(root)
		# +Z arrow (out of the surface): thin red shaft and cone
		var shaft := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.008
		cm.bottom_radius = 0.008
		cm.height = 0.16
		shaft.mesh = cm
		var rm := StandardMaterial3D.new()
		rm.albedo_color = Color(1.0, 0.15, 0.1)
		rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shaft.material_override = rm
		shaft.rotation_degrees = Vector3(90, 0, 0)
		shaft.position = Vector3(0, 0, 0.08)
		root.add_child(shaft)
		var tip := MeshInstance3D.new()
		var cone := CylinderMesh.new()
		cone.top_radius = 0.0
		cone.bottom_radius = 0.028
		cone.height = 0.07
		tip.mesh = cone
		tip.material_override = rm
		tip.rotation_degrees = Vector3(90, 0, 0)
		tip.position = Vector3(0, 0, 0.195)
		root.add_child(tip)
		# +Y marker (up the limb): green rod
		var up := MeshInstance3D.new()
		var ym := CylinderMesh.new()
		ym.top_radius = 0.007
		ym.bottom_radius = 0.007
		ym.height = 0.14
		up.mesh = ym
		var gm := StandardMaterial3D.new()
		gm.albedo_color = Color(0.1, 0.95, 0.25)
		gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		up.material_override = gm
		up.position = Vector3(0, 0.07, 0)
		root.add_child(up)
		var g := sk.global_transform * sk.get_bone_global_pose(b)
		print("MOUNT %s at %s z=%s y=%s" % [bn, g.origin, g.basis.z, g.basis.y])


## Trophies (model list 4.7c) on the trophy_mount_<slot> bones; scale k = height / 5.
var trophy_nodes: Array = []   # [slot, trophy root, bone index]


func _show_trophies(sk: Skeleton3D, k: float, cls: String) -> void:
	var want := {}
	if opt.has("trophies") and opt["trophies"] != "0":
		want = TROPHIES.duplicate()
	if opt.has("trophy"):   # trophy=r_leg:tro_hammerschlag,...
		for row in str(opt["trophy"]).split(","):
			want[row.get_slice(":", 0)] = row.get_slice(":", 1)
	for slot: String in want:
		var bone := "trophy_mount_" + slot
		var f: String = TROPHY_DIR + str(want[slot]) + ".glb"
		if sk.find_bone(bone) < 0 or not ResourceLoader.exists(f):
			print("SHOT TROPHY %s: missing bone %s or file %s" % [slot, bone, f])
			continue
		var at := BoneAttachment3D.new()
		sk.add_child(at)
		at.bone_name = bone
		var n: Node3D = (load(f) as PackedScene).instantiate()
		n.name = "trophy_" + slot
		n.rotation_degrees.z = float(opt.get("roll", TROPHY_ROLL.get(cls, {}).get(slot, 0.0)))
		n.scale = Vector3.ONE * k
		at.add_child(n)
		trophy_nodes.append([cls, slot, n, sk.find_bone(bone)])


## Triangle crossings of every trophy with the parts it does not sit on, and how deep its back sinks into its pad.
func _trophy_fit() -> void:
	for row in trophy_nodes:
		var cls: String = row[0]
		var slot: String = row[1]
		var root: Node3D = row[2]
		var bone: int = row[3]
		var sk: Skeleton3D = stage.get_node(cls).find_children("*", "Skeleton3D", true, false)[0]
		var inv := (sk.global_transform * sk.get_bone_global_pose(bone)).affine_inverse()
		var a := _tri_list(root)
		var deepest := 0.0
		var behind := 0
		var k: float = root.scale.y
		for v in a:
			var p := inv * v
			deepest = maxf(deepest, -p.z)
			if p.z < -0.006 * k:
				behind += 1
		var hits := 0
		var own := 0          # the part it sits on, 12 mm above the pad: a neighbouring plate or a bent joint
		var where := AABB()   # crossings in the space of the trophy, metres as modelled
		var who := {}
		for mi: MeshInstance3D in stage.get_node(cls).find_children("*", "MeshInstance3D", true, false):
			if not mi.visible or _under_trophy(mi):
				continue
			var mine := String(mi.name) == slot
			var b := _tri_list(mi)
			if b.is_empty():
				continue
			var tm := TriangleMesh.new()
			tm.create_from_faces(b)
			for i in range(0, a.size(), 3):
				for c in 3:
					var hit := tm.intersect_segment(a[i + c], a[i + (c + 1) % 3])
					if hit.is_empty() or (mine and (inv * hit.position).z < 0.012 * k):
						continue
					if mine:
						own += 1
					else:
						hits += 1
						who[mi.name] = true
					var at: Vector3 = inv * hit.position / k
					where = AABB(at, Vector3.ZERO) if hits + own == 1 else where.expand(at)
		print("SHOT TROPHY %s %s: %d edges through other parts%s, %d through its own part; deepest %.3f m behind the pad, %d verts deeper than 6 mm" % [cls, root.name, hits, "" if hits + own == 0 else " %s at %s .. %s on the trophy" % [who.keys(), where.position, where.end], own, deepest, behind])


func _under_trophy(mi: MeshInstance3D) -> bool:
	var n: Node = mi
	while n != null and n != stage:
		if String(n.name).begins_with("trophy_"):
			return true
		n = n.get_parent()
	return false


func _tri_list(n: Node) -> PackedVector3Array:
	var out := PackedVector3Array()
	var list: Array = n.find_children("*", "MeshInstance3D", true, false)
	if n is MeshInstance3D:
		list.append(n)
	for mi: MeshInstance3D in list:
		var mesh: Mesh = mi.bake_mesh_from_current_skeleton_pose() if mi.skin != null else mi.mesh
		if mesh == null:
			continue
		for v in mesh.get_faces():
			out.append(mi.global_transform * v)
	return out


## Damaged versions are named <part>_broken and stay hidden until the part breaks.
func _part_states(n: Node3D) -> void:
	var broken := str(opt.get("broken", "")).split(",", false)
	var tell := str(opt.get("tell", "")).split(",", false)
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		var part := String(mi.name).trim_suffix("_part")   # "head_part" when a bone is called head
		if part.ends_with("_broken"):
			mi.visible = part.trim_suffix("_broken") in broken
		elif part in broken:
			mi.visible = false
		if opt.has("wound"):   # wound=0..1: gashes and blood of a creature (creature_common.gdshaderinc)
			mi.set_instance_shader_parameter("wound", float(opt["wound"]))
		if part in tell:
			mi.set_instance_shader_parameter("tell_color", Color(1.0, 0.25, 0.08, 1.0))


## keys=blink_l:1,smile:0.5 sets shape keys (faces).
func _shape_keys(n: Node3D) -> void:
	for row in str(opt.get("keys", "")).split(",", false):
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			var i := mi.find_blend_shape_by_name(row.get_slice(":", 0))
			if i >= 0:
				mi.set_blend_shape_value(i, float(row.get_slice(":", 1)))


func _bounds(n: Node3D) -> AABB:
	var out := AABB()
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if not mi.visible:
			continue
		var b := mi.global_transform * mi.get_aabb()
		out = b if out.size == Vector3.ZERO else out.merge(b)
	return out


func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var sky := ShaderMaterial.new()
	sky.shader = load("res://assets/shaders/review_sky.gdshader")
	env.sky.sky_material = sky
	env.sky.radiance_size = Sky.RADIANCE_SIZE_512
	env.ssr_enabled = false
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	stage.add_child(we)
	var lamps := opt.has("lamps")   # lamps=1: a hall with warm and cold lamps instead of the sun; sun=degrees turns the sun
	if lamps:
		env.ambient_light_energy = 0.25
		for o in [[Vector3(-1.6, 2.6, 2.0), Color(1.0, 0.72, 0.42), 3.0], [Vector3(2.4, 2.2, -1.2), Color(0.45, 0.70, 1.0), 2.5]]:
			var lamp := OmniLight3D.new()
			lamp.position = o[0]
			lamp.light_color = o[1]
			lamp.light_energy = o[2]
			lamp.omni_range = 9.0
			stage.add_child(lamp)
	for l in [[Vector3(-42, float(opt.get("sun", "-38")), 0), 0.0 if lamps else 1.9, Color(1.0, 0.94, 0.85), true], [Vector3(-28, 150, 0), 0.5, Color(0.93, 0.95, 1.0), true]]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_energy = l[1]
		sun.light_color = l[2]
		sun.shadow_enabled = l[3]
		sun.directional_shadow_max_distance = float(opt.get("shadow", "60"))
		stage.add_child(sun)
	var floor_mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(400, 400)
	floor_mi.mesh = pm
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.20, 0.21, 0.19)
	fm.roughness = 0.9
	floor_mi.material_override = fm
	stage.add_child(floor_mi)


func _shoot(box: AABB) -> void:
	var cam := Camera3D.new()
	cam.fov = 30.0
	stage.add_child(cam)
	cam.make_current()
	var c := box.get_center()
	var aspect := Vector2(stage.size).aspect()
	var zoom := float(opt.get("zoom", "1"))
	if opt.has("at"):
		var v: PackedStringArray = opt["at"].split(";")
		c = Vector3(float(v[0]), float(v[1]), float(v[2]))
	for view in str(opt.get("views", "q,back")).split(","):
		var yaw := deg_to_rad(YAW[view] if YAW.has(view) else float(view))
		var need := maxf(box.size.y * 1.10, maxf(box.size.x, box.size.z) * 1.10 / aspect)
		var dist := need * 0.5 / tan(deg_to_rad(cam.fov * 0.5)) / zoom + box.size.z * 0.5
		var pitch := deg_to_rad(float(opt.get("pitch", "4")))
		cam.position = c + Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * dist
		cam.look_at(c)
		cam.far = dist * 20.0
		for i in 12:
			await get_tree().process_frame
		if opt.has("bench"):
			await _bench(int(opt["bench"]), view)
		await RenderingServer.frame_post_draw
		var img := stage.get_texture().get_image()
		var path := "%s/%s_%s.png" % [opt.get("out", "user://"), opt.get("name", opt.get("mech", "models")), view]
		img.save_png(path)
		print("SHOT %s prims=%d draws=%d" % [path, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


## Mean and median GPU time of the picture (all passes of the viewport, shadows included).
func _bench(frames: int, view: String) -> void:
	var rid := stage.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	var t: Array[float] = []
	for i in frames + 30:
		await get_tree().process_frame
		if i >= 30:
			t.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	t.sort()
	print("SHOT BENCH %s wear=%s gpu median %.3f ms, p95 %.3f ms" % [view, opt.get("wear", "0"), t[t.size() / 2], t[int(t.size() * 0.95)]])
