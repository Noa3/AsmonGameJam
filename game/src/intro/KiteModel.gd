class_name KiteModel
extends Node3D
## Small adapter for the delivered Kite GLB. It finds the skeleton and the face mesh, gives AnimeFaceDriver the
## head node it expects and applies the idle pose on request. The materials and the face shadow stay on the
## toon shader (toon_part.gdshader): it rebuilds the head axes from TANGENT and UV2, so the shadow follows every
## turn of the head without a script. AnimeFaceDriver still does the blend shapes and the blink.
##
## Usage:
##   var kite := KiteModel.create()
##   add_child(kite)
##   kite.set_expression(&"smile")      # neutral, smile, determined, angry, surprised, sad
##   kite.relaxed()                     # idle contrapposto with small eye movements; kite.relaxed(false) returns to the A-pose
##   kite.idle_gaze = true              # only the eye movements, for another pose

const MODEL := "res://assets/models/characters/kite.glb"
const FACE_MESH_SUFFIX := "_head"      # kite_head, npc_head, captain_head: KiteModel.create("res://.../captain.glb") works for everybody
const HEAD_BONE := "Head"
## Required by AnimeFaceDriver.set_expression() and the blink.
const FACE_SHAPES: Array[StringName] = [&"blink", &"smile", &"angry", &"surprised", &"sad", &"mouth_open"]

var model: Node3D
var skeleton: Skeleton3D
var face_mesh: MeshInstance3D
## -Z is the face direction and +X her right hand side, as AnimeFaceDriver expects.
var head: Node3D
var driver: AnimeFaceDriver
var _base: Basis = Basis.IDENTITY
## Small jumps of both eyes now and then, back to the middle most of the time.
var idle_gaze: bool = false:
	set(on):
		idle_gaze = on
		if not on:
			_gaze_to = Vector2.ZERO
			_look(Vector2.ZERO)
var _gaze := Vector2.ZERO                # degrees: x = to her left, y = down
var _gaze_to := Vector2.ZERO
var _gaze_wait: float = 1.0

static func create(path: String = MODEL) -> KiteModel:
	var k := KiteModel.new()
	k._build(path)
	return k

func _build(path: String) -> void:
	var ps := load(path) as PackedScene
	model = ps.instantiate()
	add_child(model)
	for n in model.find_children("*", "Skeleton3D", true, false):
		skeleton = n
		break
	for n in model.find_children("*", "MeshInstance3D", true, false):
		if String(n.name).ends_with(FACE_MESH_SUFFIX) and (n as MeshInstance3D).find_blend_shape_by_name(&"blink") >= 0:
			face_mesh = n
	head = Node3D.new()
	head.name = "face_head"
	add_child(head)
	driver = AnimeFaceDriver.new()
	driver.name = "face_driver"
	add_child(driver)
	driver.head = head
	driver.face_mesh = face_mesh

func _process(delta: float) -> void:
	_sync_head()
	if idle_gaze:
		_update_gaze(delta)

func _update_gaze(delta: float) -> void:
	_gaze_wait -= delta
	if _gaze_wait <= 0.0:
		_gaze_to = Vector2(randf_range(-2.4, 2.4), randf_range(-0.8, 1.2)) if randf() < 0.45 else Vector2.ZERO
		_gaze_wait = randf_range(0.8, 3.2)
	if _gaze != _gaze_to:
		_look(_gaze.move_toward(_gaze_to, delta * 45.0))

## Turns both eyes by the same angle against the rest pose.
func _look(to: Vector2) -> void:
	if to == _gaze or skeleton == null:
		return
	_gaze = to
	var q := Quaternion.from_euler(Vector3(deg_to_rad(to.y), deg_to_rad(to.x), 0.0))
	for n: String in ["LeftEye", "RightEye"]:
		var i := skeleton.find_bone(n)
		if i >= 0:
			var g := skeleton.get_bone_global_rest(i).basis.get_rotation_quaternion()
			skeleton.set_bone_pose_rotation(i, skeleton.get_bone_rest(i).basis.get_rotation_quaternion() * (g.inverse() * q * g))

## The imported figure faces +Z in Godot and her left hand is +X. The driver wants -Z forward, +X right,
## so the head node is turned half round on the skeleton and follows the Head bone.
func _sync_head() -> void:
	if skeleton == null or head == null or not is_inside_tree():
		return
	var i := skeleton.find_bone(HEAD_BONE)
	if i < 0:
		return
	var pos: Vector3 = skeleton.global_transform * skeleton.get_bone_global_pose(i).origin
	var basis := skeleton.global_transform.basis * Basis(Vector3.UP, PI)
	head.global_transform = Transform3D(basis, pos)

func set_expression(id: StringName) -> void:
	driver.set_expression(id)

func relaxed(on: bool = true) -> void:
	if skeleton != null:
		idle_gaze = on
		KitePose.apply_relaxed(skeleton, on)

func has_face_shapes() -> bool:
	if face_mesh == null or face_mesh.mesh == null:
		return false
	for s in FACE_SHAPES:
		if face_mesh.find_blend_shape_by_name(s) < 0:
			return false
	return true

func triangle_count(without_headset: bool = false) -> int:
	var total := 0
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if without_headset and String(mi.name) == "kite_headset":
			continue
		if mi.mesh == null:
			continue
		for s in mi.mesh.get_surface_count():
			total += mi.mesh.surface_get_array_index_len(s) / 3
	return total

func seated() -> void:
	if skeleton != null:
		KitePose.apply_seated(skeleton)
