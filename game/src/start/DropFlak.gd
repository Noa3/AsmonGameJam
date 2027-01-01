class_name DropFlak
extends Node3D
## Cannon fire during the drop (GDD §9.1 step 4): shells lead the mech along its velocity, so
## steering (glide, sidestep) dodges them. They never damage anything: a hit only shakes the
## camera and throws sparks. Batteries are placed on the valley floor near the landing point.

var target: MechBody
var active: bool = false
var shells_fired: int = 0
var min_altitude: float = 60.0
var _batteries: Array[Vector3] = []
var _timers: Array[float] = []
var _shells: Array[Dictionary] = []

func setup(body: MechBody, positions: Array[Vector3]) -> void:
	target = body
	_batteries = positions
	for p in positions:
		_timers.append(1.5 + randf() * 1.5)
		var m := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 1.0
		cm.bottom_radius = 2.5
		cm.height = 6.0
		m.mesh = cm
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.3, 0.28, 0.27)
		mat.metallic = 0.7
		mat.roughness = 0.5
		m.material_override = mat
		m.position = p
		add_child(m)

func _physics_process(delta: float) -> void:
	if target == null:
		return
	if active and target.global_position.y > min_altitude:
		for i in _batteries.size():
			_timers[i] -= delta
			if _timers[i] <= 0.0:
				_timers[i] = randf_range(1.8, 2.8)
				_fire(_batteries[i])
	var keep: Array[Dictionary] = []
	for s in _shells:
		var node: MeshInstance3D = s["node"]
		s["t"] += delta
		node.global_position = (s["from"] as Vector3).lerp(s["to"], clampf(s["t"] / s["flight"], 0.0, 1.0))
		if node.global_position.distance_to(target.global_position) < 5.0 and not s["hit"]:
			s["hit"] = true
			var hf := Autoloads.hit_feedback()
			if hf != null:
				hf.on_hit(node.global_position, 1.2)
			get_tree().call_group(&"mech_camera", &"shake", 0.25, 0.3)
		if s["t"] >= s["flight"]:
			node.queue_free()
		else:
			keep.append(s)
	_shells = keep

func _fire(from: Vector3) -> void:
	var flight := 2.2
	var aim := target.global_position + target.velocity * flight
	aim.y = maxf(aim.y, 5.0)
	var n := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.9
	sm.height = 1.8
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1.0, 0.55, 0.15)
	sm.material = m
	n.mesh = sm
	add_child(n)
	n.global_position = from
	shells_fired += 1
	_shells.append({"node": n, "from": from, "to": aim, "t": 0.0, "flight": flight, "hit": false})
