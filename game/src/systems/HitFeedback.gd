extends Node
## Autoload "HitFeedback" (GDD §7.3 / Task 2.3). Every hit fires all three layers in
## the same physics frame: visual spark, camera shake, layered audio request.
## Audio assets do not exist yet: the audio layer emits a request and a placeholder
## beep-free stub, so SFXPool (Task 5.2) can plug in later.

signal feedback_fired(frame: int, position: Vector3, intensity: float)
signal audio_requested(position: Vector3, intensity: float, pitch: float)

## Counters the tests read.
var visual_count: int = 0
var camera_count: int = 0
var audio_count: int = 0
var last_frame_visual: int = -1
var last_frame_camera: int = -1
var last_frame_audio: int = -1

func on_hit(position: Vector3, intensity: float = 1.0) -> void:
	var frame := Engine.get_physics_frames()
	_spawn_sparks(position, intensity)
	visual_count += 1
	last_frame_visual = frame
	get_tree().call_group(&"mech_camera", &"shake", 0.05 * intensity * 4.0, 0.05 + 0.05 * intensity)
	camera_count += 1
	last_frame_camera = frame
	audio_requested.emit(position, intensity, randf_range(0.95, 1.05))
	audio_count += 1
	last_frame_audio = frame
	feedback_fired.emit(frame, position, intensity)

func _spawn_sparks(position: Vector3, intensity: float) -> void:
	var scene := get_tree().current_scene
	if scene == null:
		scene = get_tree().root
	var p := GPUParticles3D.new()
	p.one_shot = true
	p.amount = int(clampf(12.0 * intensity, 8.0, 48.0))
	p.lifetime = 0.35
	p.explosiveness = 1.0
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 180.0
	pm.initial_velocity_min = 3.0
	pm.initial_velocity_max = 8.0
	pm.gravity = Vector3(0, -12, 0)
	pm.scale_min = 0.05
	pm.scale_max = 0.12
	p.process_material = pm
	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1.0, 0.85, 0.4)
	mesh.material = mat
	p.draw_pass_1 = mesh
	scene.add_child(p)
	p.global_position = position
	p.emitting = true
	get_tree().create_timer(1.0).timeout.connect(p.queue_free)
