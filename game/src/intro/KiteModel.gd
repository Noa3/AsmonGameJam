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
##   kite.relaxed()                     # idle contrapposto; kite.relaxed(false) returns to the A-pose

const MODEL := "res://assets/models/characters/kite.glb"
const FACE_MESH := "kite_head"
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
		if String(n.name) == FACE_MESH:
			face_mesh = n
	head = Node3D.new()
	head.name = "face_head"
	add_child(head)
	driver = AnimeFaceDriver.new()
	driver.name = "face_driver"
	add_child(driver)
	driver.head = head
	driver.face_mesh = face_mesh

func _process(_delta: float) -> void:
	_sync_head()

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
