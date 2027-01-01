class_name AetherCoreRig
extends RefCounted
## Moves and breaks the model of the Aether core (enemies/aether_core_boss.glb). Parts, bones and damage states are listed
## in blender/enemies/aethercore.py. Use in a BossBase, the same way as the other bosses load their models:
##     func _build_visuals() -> void:
##         if _load_model(AetherCoreRig.MODEL, 1.0, AetherCoreRig.LIMB_PARTS, {}):
##             rig = AetherCoreRig.new(model)
##     func _physics_process(delta: float) -> void:
##         super(delta)
##         rig.drive(self, delta)
##     func _explode() -> void:
##         rig.explode(self)          # instead of super: shards fly, the burnt out drum stays
## BossBase keeps doing the warning glow (LIMB_PARTS). drive() reads only state, attack and armour points of the boss.
##
## The drum is chained to the floor and never turns. Crystal and ring turn; the large beam head (bone beam_1) aims.

signal claw_broken(number: int)

const MODEL := "res://assets/models/enemies/aether_core_boss.glb"
const LIMB_PARTS := {
	&"core": ["core"], &"ring": ["ring"], &"drum": ["drum"],
	&"claws": ["claw_1", "claw_2", "claw_3", "claw_4", "claw_5", "claw_6"],
}
const SHARDS := 24
const SHARD_FILE := "res://assets/models/enemies/core_shard_%02d.glb"
## Degrees per joint (a, b, c) for the closed bud and the open flower, added to the rest pose.
const CLOSED := Vector3(-4.0, -3.0, -4.0)
const OPEN := Vector3(19.0, 9.0, 13.0)
## The mended claw 1 and the overgrown claw 6 lag behind.
const REACH: Array[float] = [0.84, 1.0, 1.04, 0.97, 1.02, 0.70]
## Order in which the claws are torn off. The mended one goes third, the overgrown one holds to the end.
const BREAK_ORDER: Array[int] = [5, 2, 1, 4, 3, 6]

## Share of the armour points at which the next claw breaks; empty: the claws only break by break_claw().
var break_at: Array[float] = [0.85, 0.70, 0.55, 0.40, 0.25, 0.12]
var model: Node3D
var skeleton: Skeleton3D
var open := 0.0: set = _set_open            ## -1 closed bud, 0 rest (slightly open), 1 wide open for the pulse
var rise := 0.0: set = _set_rise            ## metres above the rest pose
var crystal_angle := 0.0: set = _set_crystal
var ring_angle := 0.0: set = _set_ring      ## 0: the large beam head looks to the front of the model
var charge := 0.0: set = _set_charge
var dying := 0.0: set = _set_dying
var broken: Array[bool] = [false, false, false, false, false, false]

var _mesh := {}      # part name -> MeshInstance3D
var _home := NAN     # yaw of the drum in the world


func _init(scene: Node3D) -> void:
	model = scene
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		_mesh[String(mi.name)] = mi
		if String(mi.name).ends_with("_broken"):
			mi.visible = false
		if String(mi.name).begins_with("claw_"):
			mi.set_instance_shader_parameter("part_wear", 0.35)     # chipped ivory


## One physics step for the boss that owns the model: poses, aim of the ring, torn off claws, cracks.
func drive(boss: BossBase, delta: float) -> void:
	if is_nan(_home):
		_home = boss.global_rotation.y
	(model.get_parent() as Node3D).global_rotation.y = _home        # the boss turns to its target, the drum does not
	if boss.state == BossBase.State.DEAD:
		return
	var attack: StringName = boss.current_attack.get("id", &"")
	var t := boss._state_time
	var aim := wrapf(boss.global_rotation.y - _home, -PI, PI)
	var to_open := 0.0
	var to_rise := 0.0
	var to_charge := 0.0
	var speed := 3.0
	var follow := 2.0
	var ratio := clampf(boss.ap / float(boss.max_ap), 0.0, 1.0)
	match boss.state:
		BossBase.State.DORMANT:
			to_open = -1.0
		BossBase.State.ENTRANCE:
			speed = 1.2
		BossBase.State.TELL:
			var k := clampf(t / boss._tell_time(boss.current_attack), 0.0, 1.0)
			speed = 9.0
			match attack:
				&"pulse":                              # the flower opens, the heart rises and lights up
					to_open = k
					to_rise = 0.35 * k
					to_charge = k * k
				&"lash":                               # the ring swings round to the target
					to_open = -0.5
					follow = 9.0
				&"spin_beam":                          # fist shut, the ring winds up against the coming turn
					to_open = -1.0
					follow = 0.0
					ring_angle -= delta * 1.2 * k
		BossBase.State.ATTACK:
			speed = 14.0
			match attack:
				&"pulse":
					var before := t < float(boss.current_attack.get("hit_at", 0.15))
					to_open = 1.0 if before else -0.4
					to_rise = 0.35 if before else 0.0
					to_charge = 1.0 if before else 0.0
				&"lash":
					to_open = -0.5
					follow = 14.0
				&"spin_beam":
					to_open = -1.0
					follow = 0.0
					ring_angle += delta * TAU * 1.15 / boss._attack_duration(boss.current_attack)
		BossBase.State.STAGGER:
			to_open = 0.45
		BossBase.State.DYING:
			to_open = 1.0
			to_charge = 0.6
			ratio = 0.0
	var blend := 1.0 - exp(-speed * delta)
	open = lerpf(open, to_open, blend)
	rise = lerpf(rise, to_rise, blend)
	charge = lerpf(charge, to_charge, blend)
	crystal_angle = fposmod(crystal_angle + delta * (0.35 + 1.6 * charge), TAU)
	if follow > 0.0:
		ring_angle = lerp_angle(ring_angle, aim, 1.0 - exp(-follow * delta))
	dying = move_toward(dying, 1.0 if boss.state == BossBase.State.DYING else clampf((0.5 - ratio) * 1.6, 0.0, 0.8), delta)
	while not break_at.is_empty() and ratio <= break_at[0] and broken.count(true) < 6:
		break_at.pop_front()
		_throw_claw(boss, BREAK_ORDER[broken.count(true)])


## Shows the stump and returns the torn off claw in its present pose, in world space, with its origin in its middle. Not in
## the tree yet: add it and throw it (fling() or a RigidBody3D around it).
func break_claw(n: int) -> Node3D:
	if broken[n - 1]:
		return null
	broken[n - 1] = true
	var whole: MeshInstance3D = _mesh["claw_%d" % n]
	# a second skeleton, frozen in the present pose, carries the same mesh: nothing to bake, no vertex data lost
	var frozen := Skeleton3D.new()
	for i in skeleton.get_bone_count():
		frozen.add_bone(skeleton.get_bone_name(i))
		frozen.set_bone_parent(i, skeleton.get_bone_parent(i))
		frozen.set_bone_rest(i, skeleton.get_bone_rest(i))
		frozen.set_bone_pose(i, skeleton.get_bone_pose(i))
	var loose := MeshInstance3D.new()
	loose.mesh = whole.mesh
	loose.skin = whole.skin
	frozen.add_child(loose)
	loose.skeleton = NodePath("..")
	loose.set_instance_shader_parameter("part_wear", 0.55)
	var middle := Vector3.ZERO
	for s: String in ["b", "c", "tip"]:
		middle += skeleton.get_bone_global_pose(skeleton.find_bone("claw_%d_%s" % [n, s])).origin / 3.0
	frozen.position = -middle
	var out := Node3D.new()
	out.add_child(frozen)
	out.transform = skeleton.global_transform * Transform3D(Basis.IDENTITY, middle)
	whole.visible = false
	_mesh["claw_%d_broken" % n].visible = true
	claw_broken.emit(n)
	return out


## The crystal bursts: hides it, shows the burnt out drum and returns the 24 shards in world space. They cover the crystal
## exactly at first. Centre of the blast: the bone crystal. Not in the tree yet.
func burst() -> Array[Node3D]:
	var out: Array[Node3D] = []
	for part: String in ["core", "drum"]:
		_mesh[part].visible = false
	_mesh["drum_broken"].visible = true
	for i in SHARDS:
		var at := skeleton.find_bone("shard_%02d" % (i + 1))
		var s: Node3D = (load(SHARD_FILE % (i + 1)) as PackedScene).instantiate()
		s.transform = skeleton.global_transform * skeleton.get_bone_global_pose(at)
		out.append(s)
	return out


## The end, in place of BossBase._explode(): shards and the claws that are left fly off, drum and stumps stay.
func explode(boss: BossBase) -> void:
	var cam := CinematicCamera.shared(boss.get_tree())
	cam.flash(Color(0.80, 0.92, 1.0), 0.5)
	CinematicCamera.shake(boss.get_tree(), 1.0, 1.0)
	for n in 6:
		if not broken[n]:
			_throw_claw(boss, n + 1)
	var middle := (skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("crystal"))).origin
	for s: Node3D in burst():
		_adopt(boss, s)
		var away := (s.global_position - middle).normalized()
		var v := away * boss.rng.randf_range(7.0, 15.0) + Vector3.UP * boss.rng.randf_range(1.0, 8.0)
		fling(s, v, Vector3(boss.rng.randf_range(-3, 3), boss.rng.randf_range(-3, 3), boss.rng.randf_range(-3, 3)), boss.global_position.y)
	boss._spawn_shockwave(21.0)


## Throws a piece on a ballistic path; it lies still on the floor, sinks after `life` seconds and is freed.
## `long_axis` (world direction along a long piece): the spin is then chosen so that it lands lying flat.
static func fling(piece: Node3D, velocity: Vector3, spin: Vector3, floor_y: float, life := 7.0, long_axis := Vector3.ZERO) -> void:
	var from := piece.global_transform
	var fall := 14.0
	var land := (velocity.y + sqrt(velocity.y * velocity.y + 2.0 * fall * maxf(from.origin.y - floor_y - 0.35, 0.05))) / fall
	var axis := spin.normalized() if spin.length() > 0.01 else Vector3.UP
	var turn := spin.length()
	if long_axis != Vector3.ZERO:
		var flat := Vector3(velocity.x, 0.0, velocity.z)
		axis = Vector3.UP.cross(flat).normalized()
		turn = (long_axis - axis * long_axis.dot(axis)).signed_angle_to(flat, axis) / (land + 0.16)
	var move := func(t: float) -> void:
		var air := minf(t, land)
		var slide := (1.0 - exp(-maxf(t - land, 0.0) * 4.0)) * 0.16
		var p := from.origin + velocity * (air + slide)
		p.y = from.origin.y + velocity.y * air - 0.5 * fall * air * air
		piece.global_transform = Transform3D(Basis(axis, turn * (air + slide)) * from.basis, p)
	var tw := piece.create_tween()
	tw.tween_method(move, 0.0, life, life)
	tw.tween_property(piece, "global_position:y", -2.5, 1.5).as_relative()
	tw.tween_callback(piece.queue_free)


func _throw_claw(boss: BossBase, n: int) -> void:
	var root_at := skeleton.get_bone_global_pose(skeleton.find_bone("claw_%d_b" % n)).origin
	var tip_at := skeleton.get_bone_global_pose(skeleton.find_bone("claw_%d_tip" % n)).origin
	var piece := break_claw(n)
	if piece == null:
		return
	_adopt(boss, piece)
	var away := piece.global_position - boss.global_position
	away.y = 0.0
	away = away.normalized()
	fling(piece, away * 7.0 + Vector3.UP * 5.0, Vector3.ZERO, boss.global_position.y, 7.0,
			skeleton.global_basis * (tip_at - root_at))
	CinematicCamera.shake(boss.get_tree(), 0.4, 0.35)


func _adopt(boss: BossBase, piece: Node3D) -> void:
	var at := piece.transform
	piece.top_level = true
	boss.add_child(piece)
	piece.global_transform = at


func _set_open(v: float) -> void:
	open = clampf(v, -1.0, 1.0)
	for n in 6:
		var turn := CLOSED * -open if open < 0.0 else OPEN * open * REACH[n]
		for j in 3:
			_turn("claw_%d_%s" % [n + 1, "abc"[j]], Vector3.RIGHT, deg_to_rad(turn[j]))
		for pair: String in ["1", "2"]:
			_aim("ram_%d_%sa" % [n + 1, pair], "ram_%d_%sb" % [n + 1, pair])
			_aim("ram_%d_%sb" % [n + 1, pair], "ram_%d_%sa" % [n + 1, pair])


func _set_rise(v: float) -> void:
	rise = v
	var b := skeleton.find_bone("crystal")
	skeleton.set_bone_pose_position(b, skeleton.get_bone_rest(b).origin + Vector3.UP * rise)


func _set_crystal(v: float) -> void:
	crystal_angle = v
	_turn("crystal", Vector3.UP, v)


func _set_ring(v: float) -> void:
	ring_angle = v
	_turn("ring_turn", Vector3.UP, v)


func _set_charge(v: float) -> void:
	charge = clampf(v, 0.0, 1.0)
	_mesh["core"].set_instance_shader_parameter("charge", charge)


func _set_dying(v: float) -> void:
	dying = clampf(v, 0.0, 1.0)
	_mesh["core"].set_instance_shader_parameter("dying", dying)


func _turn(bone: String, axis: Vector3, angle: float) -> void:
	var b := skeleton.find_bone(bone)
	skeleton.set_bone_pose_rotation(b, skeleton.get_bone_rest(b).basis.get_rotation_quaternion() * Quaternion(axis, angle))


## Points +Y of a bone at the head of another one; its +X, the hinge, keeps its direction.
func _aim(bone: String, at: String) -> void:
	var b := skeleton.find_bone(bone)
	var parent := skeleton.get_bone_global_pose(skeleton.get_bone_parent(b))
	var head := (parent * skeleton.get_bone_pose(b)).origin
	var y := (skeleton.get_bone_global_pose(skeleton.find_bone(at)).origin - head).normalized()
	var x := skeleton.get_bone_global_rest(b).basis.x.normalized()
	skeleton.set_bone_pose_rotation(b, (parent.basis.orthonormalized().inverse() * Basis(x, y, x.cross(y))).get_rotation_quaternion())


## For the review scenes: "open:charge:dying:rise:crystal degrees:ring degrees:spread:claw". With a spread of 0 or more the
## crystal is replaced by its shards, moved outwards by that share of their distance from the middle; claw = number of a
## claw that is torn off and moved 1.5 m outwards.
static func review(scene: Node3D, state: String) -> void:
	var keep := {}
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		keep[mi] = mi.visible
	var rig := AetherCoreRig.new(scene)
	for mi: MeshInstance3D in keep:
		mi.visible = keep[mi]
	var v := Array(state.split_floats(":"))
	while v.size() < 8:
		v.append(-1.0 if v.size() == 6 else 0.0)
	rig.open = v[0]
	rig.charge = v[1]
	rig.dying = v[2]
	rig.rise = v[3]
	rig.crystal_angle = deg_to_rad(v[4])
	rig.ring_angle = deg_to_rad(v[5])
	if v[6] >= 0.0:
		var middle := (rig.skeleton.global_transform * rig.skeleton.get_bone_global_pose(rig.skeleton.find_bone("crystal"))).origin
		for s: Node3D in rig.burst():
			scene.add_child(s)
			s.global_transform = s.transform
			s.global_position += (s.global_position - middle) * v[6]
		for mi: MeshInstance3D in keep:
			if String(mi.name).begins_with("drum"):
				mi.visible = keep[mi]
	if v[7] > 0.5:
		var piece := rig.break_claw(int(v[7]))
		scene.add_child(piece)
		piece.global_transform = piece.transform
		var away := piece.global_position - scene.global_position
		piece.global_position += Vector3(away.x, 0.0, away.z).normalized() * 1.5
