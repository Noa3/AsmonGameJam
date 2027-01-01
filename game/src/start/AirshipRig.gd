class_name AirshipRig
extends Node3D
## The heavy-lift airship as ONE object in the mission world: exterior (airship.glb) and the
## hangar interior (hangar.glb, gate doors, Klinge's cradle, workshop props, lamps), lined up so
## that the interior's gate is exactly the exterior's gate. Used by the seamless start
## (AirshipStart): the menu and the boarding happen inside, the mech jumps out of the gate into
## the mission's real valley, and the exterior takes over once the camera is outside.
##
## Model frame (assets/models/ship): bow +Z, gate in the +X side wall at (6.8, 4.0, -6.5).
## The interior's own origin is the centre of its gate, the hangar extends toward -X.
## `rig.place(gate_world, gate_dir_world)` puts the ship so the gate sits at `gate_world`
## with the gate opening toward `gate_dir_world` (horizontal).

const DIR := "res://assets/models/ship/"
const GATE_IN_SHIP := Vector3(6.8, 4.0, -6.5)
const CRADLE_KLINGE := Vector3(-15.6, 0.3, 12.0)
const LAMPS: Array[Vector3] = [
	Vector3(-5.6, 10.9, 16), Vector3(-15.6, 10.9, 16), Vector3(-10.6, 10.9, 8), Vector3(-5.6, 10.9, 0),
	Vector3(-15.6, 10.9, 0), Vector3(-10.6, 10.9, -8), Vector3(-5.6, 10.9, -16), Vector3(-15.6, 10.9, -16)]
## name, position in the hangar frame, yaw in degrees (from the hangar review scene)
const PROPS := [
	["workbench", Vector3(-20.1, 0, 5.6), 90], ["shelf", Vector3(-20.25, 0, 8.1), 90], ["tool_cart", Vector3(-17.9, 0, 6.6), 70],
	["blueprint_table", Vector3(-9.2, 0, 6.6), 115],
	["anvil", Vector3(-10.6, 0, 16.6), 30], ["gears", Vector3(-12.4, 0, 17.6), 10], ["pipe_rack", Vector3(-17.6, 0, 18.6), 90],
	["gas_bottles", Vector3(-11.4, 0, -4.9), 60], ["drum", Vector3(-20.0, 0, -5.3), 90],
	["crate_large", Vector3(-10.6, 0, -18.7), 4], ["crate_small", Vector3(-12.2, 0, -18.6), -12],
	["barrel", Vector3(-13.3, 0, -18.9), 0], ["oil_cans", Vector3(-10.0, 0, 15.9), 0], ["ladder", Vector3(-1.2, 0, 13.4), 0],
	["banner", Vector3(-0.9, 9.9, 15.0), -90], ["banner", Vector3(-0.9, 9.9, -15.0), -90], ["crane", Vector3(-7.4, 0.35, -6.0), 0],
]

var exterior: Node3D
var interior: Node3D          ## origin = gate centre, floor at y = 0, gate toward +X
var doors_in: Node3D
var doors_out: Node3D         ## the gate leaves of the exterior model
var cradle: Node3D
var stool: Node3D
var _props_spin: Array[Node3D] = []
var _door_k: float = 0.0

func _ready() -> void:
	_build_exterior()
	_build_interior()
	set_doors(0.0)
	show_interior(true)

func _load(file: String) -> Node3D:
	var ps := load(DIR + file + ".glb") as PackedScene
	return ps.instantiate() as Node3D if ps != null else Node3D.new()

func _build_exterior() -> void:
	exterior = _load("airship")
	exterior.name = "Exterior"
	add_child(exterior)
	doors_out = exterior
	for n in ["propeller_1", "propeller_2", "propeller_3"]:
		var p := exterior.find_child(n, true, false) as Node3D
		if p != null:
			_props_spin.append(p)

func _build_interior() -> void:
	interior = Node3D.new()
	interior.name = "Interior"
	interior.position = GATE_IN_SHIP
	add_child(interior)
	interior.add_child(_load("hangar"))
	doors_in = _load("hangar_doors")
	interior.add_child(doors_in)
	cradle = _load("cradle_klinge")
	cradle.position = CRADLE_KLINGE
	cradle.rotation.y = PI / 2.0
	interior.add_child(cradle)
	for row in PROPS:
		var f: String = "prop_" + row[0]
		if ResourceLoader.exists(DIR + f + ".glb"):
			var n := _load(f)
			n.position = row[1]
			n.rotation.y = deg_to_rad(row[2])
			interior.add_child(n)
	stool = _load("prop_stool")
	interior.add_child(stool)
	for p in LAMPS:
		var l := OmniLight3D.new()
		l.position = p - Vector3(0, 1.2, 0)
		l.light_color = Color(1.0, 0.82, 0.58)
		l.light_energy = 1.6
		l.omni_range = 13.0
		interior.add_child(l)
	# floor collider: the mech really walks to the gate (hangar.glb has no collision of its own)
	var body := StaticBody3D.new()
	body.name = "HangarFloor"
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(21.5, 1.0, 41.0)
	cs.shape = box
	body.add_child(cs)
	body.position = Vector3(-10.4, -0.5, 0.0)
	interior.add_child(body)
	var plate := StaticBody3D.new()          # the cradle platform, 0.3 m above the floor
	plate.name = "CradlePlate"
	var pcs := CollisionShape3D.new()
	var pbox := BoxShape3D.new()
	pbox.size = Vector3(5.0, 0.3, 5.0)
	pcs.shape = pbox
	plate.add_child(pcs)
	plate.position = CRADLE_KLINGE + Vector3(0, 0.15 - 0.3, 0)
	interior.add_child(plate)

func _process(delta: float) -> void:
	for p in _props_spin:
		p.rotate_object_local(Vector3(0, 0, 1), delta * 14.0)

## 0 = closed, 1 = leaves swung open and the ramp down (same animation as the hangar review scene).
func set_doors(k: float) -> void:
	_door_k = clampf(k, 0.0, 1.0)
	for root: Node3D in [doors_in, doors_out]:
		if root == null:
			continue
		var fore := root.find_child("door_fore", true, false) as Node3D
		var aft := root.find_child("door_aft", true, false) as Node3D
		var ramp := root.find_child("ramp", true, false) as Node3D
		var leaf := deg_to_rad(180.0) * _door_k
		if fore != null:
			fore.rotation.y = leaf
		if aft != null:
			aft.rotation.y = -leaf
		if ramp != null:
			ramp.rotation.z = -deg_to_rad(117.5) * _door_k

## Inside: the hangar is shown and the exterior hidden (their geometry overlaps); outside the opposite.
func show_interior(inside: bool) -> void:
	interior.visible = inside
	exterior.visible = not inside
	for n in ["HangarFloor", "CradlePlate"]:
		(interior.find_child(n, false, false) as StaticBody3D).process_mode = \
				Node.PROCESS_MODE_INHERIT if inside else Node.PROCESS_MODE_DISABLED

## Puts the ship so its gate centre is at `gate_world` and the gate opens toward `dir` (horizontal).
func place(gate_world: Vector3, dir: Vector3) -> void:
	var d := Vector3(dir.x, 0.0, dir.z).normalized()
	# the gate opens toward model +X; rotate_y(t) maps +X to (cos t, 0, -sin t)
	var yaw := atan2(-d.z, d.x)
	basis = Basis(Vector3.UP, yaw)
	position = gate_world - basis * GATE_IN_SHIP

func hangar_to_world(p: Vector3) -> Vector3:
	return interior.global_transform * p

func hangar_dir_to_world(d: Vector3) -> Vector3:
	return interior.global_transform.basis * d
