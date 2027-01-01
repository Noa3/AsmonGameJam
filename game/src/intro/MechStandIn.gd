class_name MechStandIn
extends Node3D
## Non-physical placeholder mech and pilot for cutscenes (the playable mech is MechBody).
## Faces -Z like every mech. Replaced by the real .glb models later; `hatch` and `visor` are
## the two hooks the intro animates.

var height: float = 5.0
var hatch: Node3D
var visor: MeshInstance3D
var sword: Node3D

static func _mat(c: Color, metallic: float = 0.8, rough: float = 0.4) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metallic
	m.roughness = rough
	return m

static func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi

static func create(h: float, primary: Color, accent: Color) -> MechStandIn:
	var s := MechStandIn.new()
	s.height = h
	var p := _mat(primary)
	var a := _mat(accent, 1.0, 0.3)
	for side in [-1.0, 1.0]:
		_box(s, Vector3(h * 0.16, h * 0.44, h * 0.18), Vector3(side * h * 0.13, h * 0.22, 0), p)      # legs
		_box(s, Vector3(h * 0.18, h * 0.06, h * 0.3), Vector3(side * h * 0.13, h * 0.03, -h * 0.04), a)  # feet
		_box(s, Vector3(h * 0.12, h * 0.36, h * 0.13), Vector3(side * h * 0.33, h * 0.62, 0), p)      # arms
		_box(s, Vector3(h * 0.2, h * 0.12, h * 0.2), Vector3(side * h * 0.3, h * 0.82, 0), a)         # shoulders
	_box(s, Vector3(h * 0.34, h * 0.14, h * 0.24), Vector3(0, h * 0.5, 0), a)                          # pelvis
	_box(s, Vector3(h * 0.46, h * 0.36, h * 0.3), Vector3(0, h * 0.7, 0), p)                           # torso
	_box(s, Vector3(h * 0.2, h * 0.16, h * 0.2), Vector3(0, h * 0.92, 0), p)                           # head
	var vm := StandardMaterial3D.new()
	vm.albedo_color = Color(0.05, 0.2, 0.22)
	vm.emission_enabled = true
	vm.emission = Color(0.1, 0.9, 0.9)
	vm.emission_energy_multiplier = 0.0
	s.visor = _box(s, Vector3(h * 0.16, h * 0.04, h * 0.02), Vector3(0, h * 0.93, -h * 0.105), vm)
	# chest hatch: pivot on the upper edge so it swings up like a canopy
	s.hatch = Node3D.new()
	s.hatch.position = Vector3(0, h * 0.86, -h * 0.151)
	s.add_child(s.hatch)
	_box(s.hatch, Vector3(h * 0.3, h * 0.24, h * 0.02), Vector3(0, -h * 0.12, 0), a)
	s.hatch.rotation_degrees.x = 100.0   # open
	s.sword = Node3D.new()
	s.sword.position = Vector3(h * 0.33, h * 0.42, -h * 0.05)
	s.add_child(s.sword)
	_box(s.sword, Vector3(h * 0.025, h * 0.02, h * 0.95), Vector3(0, 0, -h * 0.4), _mat(Color(0.85, 0.88, 0.92), 1.0, 0.2))
	_box(s.sword, Vector3(h * 0.16, h * 0.03, h * 0.04), Vector3(0, 0, h * 0.03), a)
	return s

func set_visor(k: float) -> void:
	(visor.material_override as StandardMaterial3D).emission_energy_multiplier = k * 4.0

## Pilot Kite (GDD §2): blue-black bob, red bomber jacket, turquoise pendant. 1.7 m.
## Uses the anime shader so the cutscene already shows the final look (flat colours until the
## real model and textures arrive).
static func create_kite() -> Node3D:
	var k := Node3D.new()
	var jacket := AnimeToon.flat(Color(0.78, 0.13, 0.11), AnimeToon.Kind.CLOTH)
	_box(k, Vector3(0.42, 0.6, 0.26), Vector3(0, 1.15, 0), jacket)
	_box(k, Vector3(0.36, 0.78, 0.22), Vector3(0, 0.42, 0), AnimeToon.flat(Color(0.3, 0.33, 0.45), AnimeToon.Kind.CLOTH))
	var head := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.16
	sm.height = 0.34
	head.mesh = sm
	head.material_override = AnimeToon.flat(Color(0.96, 0.8, 0.7), AnimeToon.Kind.SKIN)
	head.position = Vector3(0, 1.62, 0)
	k.add_child(head)
	_box(k, Vector3(0.36, 0.2, 0.36), Vector3(0, 1.7, 0.02), AnimeToon.flat(Color(0.1, 0.12, 0.26), AnimeToon.Kind.HAIR))
	var pm := StandardMaterial3D.new()
	pm.albedo_color = Color(0.1, 0.8, 0.8)
	pm.emission_enabled = true
	pm.emission = Color(0.1, 0.9, 0.9)
	_box(k, Vector3(0.07, 0.07, 0.03), Vector3(0, 1.22, -0.14), pm)
	return k
