class_name AnimeFaceDriver
extends Node
## Keeps the face shader in step with the head and plays expressions (blend shapes).
## Attach as a child of the character. `head` is the head node (its -Z is the face direction,
## +X its right), `face_mesh` the mesh with the face material and the expression shape keys.
## Shape key names expected from the model: blink, smile, angry, surprised, sad, mouth_open.

@export var head: Node3D
@export var face_mesh: MeshInstance3D
@export var auto_blink: bool = true

const EXPRESSIONS := {
	&"neutral": {},
	&"smile": {"smile": 1.0},
	&"determined": {"angry": 0.6},
	&"angry": {"angry": 1.0},
	&"surprised": {"surprised": 1.0, "mouth_open": 0.5},
	&"sad": {"sad": 1.0},
}

var _target: Dictionary = {}
var _current: Dictionary = {}
var _blink_timer: float = 3.0
var _blink: float = 0.0

func set_expression(id: StringName) -> void:
	_target = EXPRESSIONS.get(id, {})

func _process(delta: float) -> void:
	_sync_vectors()
	_update_blink(delta)
	_update_shapes(delta)

func _sync_vectors() -> void:
	if head == null or face_mesh == null:
		return
	var fwd := -head.global_transform.basis.z
	var right := head.global_transform.basis.x
	for i in face_mesh.get_surface_override_material_count():
		var m := face_mesh.get_active_material(i) as ShaderMaterial
		if m != null:
			m.set_shader_parameter("face_forward", fwd)
			m.set_shader_parameter("face_right", right)

func _update_blink(delta: float) -> void:
	if not auto_blink:
		return
	_blink_timer -= delta
	if _blink_timer <= 0.0:
		_blink = 1.0
		_blink_timer = randf_range(2.5, 5.5)
	_blink = move_toward(_blink, 0.0, delta * 9.0)

func _update_shapes(delta: float) -> void:
	if face_mesh == null or face_mesh.mesh == null:
		return
	var names: Array = ["smile", "angry", "surprised", "sad", "mouth_open"]
	for n: String in names:
		var want: float = _target.get(n, 0.0)
		var cur: float = _current.get(n, 0.0)
		cur = move_toward(cur, want, delta * 6.0)
		_current[n] = cur
		_set_shape(n, cur)
	_set_shape("blink", _blink)

func _set_shape(shape_name: String, value: float) -> void:
	var idx := face_mesh.find_blend_shape_by_name(shape_name)
	if idx >= 0:
		face_mesh.set_blend_shape_value(idx, value)
