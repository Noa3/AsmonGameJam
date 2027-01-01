class_name AirshipModel
extends Node3D
## Placeholder heavy-lift airship (GDD §2: 90 m long, 30 m tall), bow at -Z, rear cargo bay at +Z.
## Built from primitives so the intro, title and drop work before the real model exists.
## When the .glb arrives, keep the node names `BayDoor` and `BayPoint` (and the Props group) in it.

const LENGTH := 90.0
var bay_door: Node3D
var bay_point: Marker3D
var _props: Array[Node3D] = []

static func _mat(c: Color, metallic: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metallic
	m.roughness = rough
	return m

func _ready() -> void:
	var brass := _mat(Color(0.72, 0.53, 0.22), 0.9, 0.35)
	var limestone := _mat(Color(0.86, 0.80, 0.68), 0.05, 0.85)
	var canvas := _mat(Color(0.82, 0.76, 0.62), 0.0, 0.95)
	var dark := _mat(Color(0.12, 0.11, 0.12), 0.3, 0.8)
	# gas envelope (the top of the 30 m)
	var env := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 1.0
	sm.height = 2.0
	sm.radial_segments = 32
	sm.rings = 16
	env.mesh = sm
	env.scale = Vector3(11.0, 10.0, 44.0)
	env.position = Vector3(0, 11.0, 0)
	env.material_override = canvas
	add_child(env)
	for z in [-28.0, -14.0, 0.0, 14.0, 28.0]:      # brass ribs
		var rib := MeshInstance3D.new()
		var tm := TorusMesh.new()
		var k := sqrt(maxf(0.0, 1.0 - pow(z / 44.0, 2.0)))
		tm.inner_radius = 10.0 * k
		tm.outer_radius = 10.0 * k + 0.5
		tm.rings = 24
		tm.ring_segments = 8
		rib.mesh = tm
		rib.rotation_degrees.x = 90.0
		rib.scale = Vector3(1.1, 1.0, 1.0)
		rib.position = Vector3(0, 11.0, z)
		rib.material_override = brass
		add_child(rib)
	# hull gondola
	var hull := MeshInstance3D.new()
	var cm := CapsuleMesh.new()
	cm.radius = 5.0
	cm.height = 70.0
	hull.mesh = cm
	hull.rotation_degrees.x = 90.0
	hull.scale = Vector3(1.5, 1.0, 1.0)
	hull.position = Vector3(0, -1.5, 0)
	hull.material_override = limestone
	add_child(hull)
	var keel := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(1.2, 1.0, 64.0)
	keel.mesh = bm
	keel.position = Vector3(0, -7.0, 0)
	keel.material_override = brass
	add_child(keel)
	for side in [-1.0, 1.0]:                        # engine pods with propellers
		for z in [-12.0, 14.0]:
			var pod := MeshInstance3D.new()
			var pc := CapsuleMesh.new()
			pc.radius = 1.5
			pc.height = 6.0
			pod.mesh = pc
			pod.rotation_degrees.x = 90.0
			pod.position = Vector3(side * 12.0, -2.0, z)
			pod.material_override = brass
			add_child(pod)
			var prop := Node3D.new()
			prop.position = Vector3(side * 12.0, -2.0, z - 3.6)
			add_child(prop)
			for b in 2:
				var blade := MeshInstance3D.new()
				var bb := BoxMesh.new()
				bb.size = Vector3(0.35, 6.5, 0.1)
				blade.mesh = bb
				blade.rotation_degrees.z = b * 90.0
				blade.material_override = dark
				prop.add_child(blade)
			_props.append(prop)
			var strut := MeshInstance3D.new()
			var sb := BoxMesh.new()
			sb.size = Vector3(7.0, 0.5, 1.0)
			strut.mesh = sb
			strut.position = Vector3(side * 8.5, -2.0, z)
			strut.material_override = brass
			add_child(strut)
	for a in [0.0, 120.0, 240.0]:                   # tail fins
		var fin := MeshInstance3D.new()
		var fb := BoxMesh.new()
		fb.size = Vector3(0.4, 9.0, 12.0)
		fin.mesh = fb
		var pivot := Node3D.new()
		pivot.position = Vector3(0, 11.0 if a != 0.0 else 11.0, 40.0)
		pivot.rotation_degrees.z = a
		fin.position = Vector3(0, 7.5, 0)
		pivot.add_child(fin)
		fin.material_override = limestone
		add_child(pivot)
	# rear cargo bay: dark recess, warm light, hinged ramp door
	var bay := MeshInstance3D.new()
	var bayb := BoxMesh.new()
	bayb.size = Vector3(9.0, 8.0, 8.0)
	bay.mesh = bayb
	bay.position = Vector3(0, -2.5, 38.0)
	var bm2 := _mat(Color(0.08, 0.07, 0.07), 0.0, 1.0)
	bm2.emission_enabled = true
	bm2.emission = Color(1.0, 0.7, 0.35)
	bm2.emission_energy_multiplier = 0.35
	bay.material_override = bm2
	add_child(bay)
	bay_door = Node3D.new()
	bay_door.position = Vector3(0, -6.5, 42.2)
	add_child(bay_door)
	var door_mesh := MeshInstance3D.new()
	var db := BoxMesh.new()
	db.size = Vector3(9.0, 0.4, 8.0)
	door_mesh.mesh = db
	door_mesh.position = Vector3(0, 0, 4.0)
	door_mesh.material_override = brass
	bay_door.add_child(door_mesh)
	set_bay_open(0.0)
	bay_point = Marker3D.new()
	bay_point.name = "BayPoint"
	bay_point.position = Vector3(0, -6.5, 38.0)
	add_child(bay_point)

## 0 = closed (ramp folded up against the stern), 1 = open ramp.
func set_bay_open(k: float) -> void:
	if bay_door != null:
		bay_door.rotation_degrees.x = lerpf(-95.0, -8.0, clampf(k, 0.0, 1.0))

func _process(delta: float) -> void:
	for p in _props:
		p.rotate_z(delta * 22.0)
