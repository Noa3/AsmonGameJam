class_name MechCamera
extends Node3D
## Third-person camera rig (GDD Task 1.2): SpringArm3D 8 m default, 12 m boosting,
## auto-recovers behind the mech after 2 s without camera input. shake(intensity, duration).

@export var target: MechBody
@export var arm_default: float = 8.0
@export var arm_boost: float = 12.0
@export var recover_delay: float = 2.0
@export var mouse_sensitivity: float = 0.003
@export var stick_sensitivity: float = 2.5

var yaw: float = 0.0
var pitch: float = -0.25
var idle_time: float = 0.0

var _arm: SpringArm3D
var _cam: Camera3D
var _shake_time: float = 0.0
var _shake_total: float = 0.0
var _shake_intensity: float = 0.0

func _ready() -> void:
	add_to_group(&"mech_camera")
	_arm = SpringArm3D.new()
	_arm.spring_length = arm_default
	_arm.margin = 0.3
	_arm.collision_mask = 1
	add_child(_arm)
	_cam = Camera3D.new()
	_cam.fov = 70.0
	_cam.current = true
	_arm.add_child(_cam)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_rotate_view(-event.relative.x * mouse_sensitivity, -event.relative.y * mouse_sensitivity)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _rotate_view(dyaw: float, dpitch: float) -> void:
	yaw += dyaw
	pitch = clampf(pitch + dpitch, -1.2, 0.8)
	idle_time = 0.0

func _physics_process(delta: float) -> void:
	if target == null:
		return
	# right stick
	var stick := Input.get_vector(&"camera_left", &"camera_right", &"camera_down", &"camera_up") \
			if InputMap.has_action(&"camera_left") else Vector2.ZERO
	if stick.length() > 0.0:
		_rotate_view(-stick.x * stick_sensitivity * delta, stick.y * stick_sensitivity * delta)
	idle_time += delta
	if Input.is_action_just_pressed(&"camera_recenter") or idle_time >= recover_delay:
		if target.velocity.length() > 2.0 or Input.is_action_just_pressed(&"camera_recenter"):
			var heading := atan2(-target.velocity.x, -target.velocity.z) \
					if Vector2(target.velocity.x, target.velocity.z).length() > 2.0 else target.rotation.y
			yaw = lerp_angle(yaw, heading, 2.0 * delta)
	global_position = global_position.lerp(target.global_position + Vector3.UP * target.height_m * 0.8, 12.0 * delta)
	rotation = Vector3(pitch, yaw, 0.0)
	target.view_yaw = yaw
	target.view_pitch = pitch
	var want := arm_boost if target.state == MechBody.State.BOOST else arm_default
	_arm.spring_length = lerpf(_arm.spring_length, want, 4.0 * delta)
	_arm.add_excluded_object(target.get_rid())
	# shake
	if _shake_time > 0.0:
		_shake_time -= delta
		var k := _shake_intensity * (_shake_time / maxf(_shake_total, 0.001))
		_cam.h_offset = randf_range(-k, k)
		_cam.v_offset = randf_range(-k, k)
	else:
		_cam.h_offset = 0.0
		_cam.v_offset = 0.0

func shake(intensity: float, duration: float) -> void:
	var st := get_node_or_null("/root/Settings")
	_shake_intensity = intensity * (st.shake_scale() if st != null else 1.0)
	_shake_total = duration
	_shake_time = duration
