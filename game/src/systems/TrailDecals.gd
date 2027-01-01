class_name TrailDecals
extends Node
## Lasting marks that show how powerful the player is: footprints, landing craters, sword slashes.
## A fixed ring buffer of Decal nodes (MAX_DECALS) keeps the cost flat with hundreds of enemies:
## the oldest mark is reused when the pool is full, and old marks fade out over their life.
## Created on first use under the SceneTree root (no autoload needed), like TimeScaleFX.
## Textures are generated once in code; real art can replace them in assets/textures later.

enum Kind { FOOTPRINT, CRATER, SLASH }

const MAX_DECALS := 160
const LIFETIME := 40.0     ## seconds until a mark has faded completely
const NODE_NAME := "TrailDecals"

static var _inst: TrailDecals

var _pool: Array[Decal] = []
var _born: Array[float] = []
var _next: int = 0
var _tex: Dictionary = {}
var clock_override: float = -1.0
var placed_total: int = 0   ## all marks ever placed (tests)

static func instance(tree: SceneTree) -> TrailDecals:
	if is_instance_valid(_inst):
		return _inst
	_inst = TrailDecals.new()
	_inst.name = NODE_NAME
	tree.root.add_child.call_deferred(_inst)
	return _inst

## Place a mark at `point` (world), lying on a surface with `normal`. `yaw` turns it around Y.
static func place(tree: SceneTree, kind: Kind, point: Vector3, normal: Vector3 = Vector3.UP,
		size: float = 1.0, yaw: float = 0.0) -> void:
	instance(tree).add(kind, point, normal, size, yaw)

## Drop a mark on the ground below `point` (ray cast down up to 4 m). Returns false if no ground.
static func place_on_ground(body: Node3D, kind: Kind, point: Vector3, size: float = 1.0, yaw: float = 0.0) -> bool:
	var space := body.get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 1.5, point + Vector3.DOWN * 4.0)
	q.collide_with_bodies = true
	var ex: Array[RID] = []
	for n in body.get_tree().get_nodes_in_group(&"enemy"):
		if n is CollisionObject3D:
			ex.append(n.get_rid())
	if body is CollisionObject3D:
		ex.append(body.get_rid())
	q.exclude = ex
	var hit := space.intersect_ray(q)
	if hit.is_empty():
		return false
	place(body.get_tree(), kind, hit["position"], hit["normal"], size, yaw)
	return true

func active_count() -> int:
	var n := 0
	for d in _pool:
		if d.visible:
			n += 1
	return n

func pool_size() -> int:
	return _pool.size()

func _now() -> float:
	return clock_override if clock_override >= 0.0 else Time.get_ticks_msec() / 1000.0

func add(kind: Kind, point: Vector3, normal: Vector3, size: float, yaw: float) -> void:
	placed_total += 1
	var d: Decal
	if _pool.size() < MAX_DECALS:
		d = Decal.new()
		d.cull_mask = 1
		d.distance_fade_enabled = true
		d.distance_fade_begin = 60.0
		d.distance_fade_length = 20.0
		add_child(d)
		_pool.append(d)
		_born.append(0.0)
		_next = _pool.size() % MAX_DECALS
		d.set_meta(&"slot", _pool.size() - 1)
	else:
		d = _pool[_next]
		d.set_meta(&"slot", _next)
		_next = (_next + 1) % MAX_DECALS
	var slot: int = d.get_meta(&"slot")
	_born[slot] = _now()
	d.texture_albedo = _texture(kind)
	d.size = Vector3(size * _footprint(kind), 1.0, size * _footprint(kind) * (1.6 if kind == Kind.FOOTPRINT else 1.0))
	d.modulate = Color(1, 1, 1, 1)
	var up := normal.normalized()
	var basis := _basis_on(up, yaw)
	d.global_transform = Transform3D(basis, point + up * 0.05)
	d.visible = true

func _basis_on(up: Vector3, yaw: float) -> Basis:
	var b := Basis.IDENTITY
	if up.distance_to(Vector3.UP) > 0.001:
		var axis := Vector3.UP.cross(up).normalized()
		b = Basis(axis, Vector3.UP.angle_to(up))
	return b * Basis(Vector3.UP, yaw)

func _footprint(kind: Kind) -> float:
	match kind:
		Kind.CRATER: return 4.0
		Kind.SLASH: return 3.0
		_: return 1.2

func _process(_delta: float) -> void:
	var now := _now()
	for i in _pool.size():
		var d := _pool[i]
		if not d.visible:
			continue
		var age := now - _born[i]
		if age >= LIFETIME:
			d.visible = false
		else:
			var fade := clampf(1.0 - (age / LIFETIME), 0.0, 1.0)
			d.modulate.a = minf(1.0, fade * 2.0)   # stays solid for the first half

# ---- procedural textures ---------------------------------------------------
func _texture(kind: Kind) -> Texture2D:
	if _tex.has(kind):
		return _tex[kind]
	var n := 64
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var u := (x + 0.5) / n * 2.0 - 1.0
			var v := (y + 0.5) / n * 2.0 - 1.0
			img.set_pixel(x, y, Color(0.05, 0.04, 0.04, _alpha(kind, u, v)))
	var t := ImageTexture.create_from_image(img)
	_tex[kind] = t
	return t

func _alpha(kind: Kind, u: float, v: float) -> float:
	match kind:
		Kind.FOOTPRINT:
			var r := (u * u) / 0.5 + (v * v) / 0.9
			return clampf((1.0 - r) * 3.0, 0.0, 0.85) * 0.8
		Kind.CRATER:
			var r := sqrt(u * u + v * v)
			var ring := clampf(1.0 - absf(r - 0.55) * 6.0, 0.0, 1.0)
			var core := clampf((0.5 - r) * 2.0, 0.0, 1.0) * 0.6
			var cracks := clampf(1.0 - absf(sin(atan2(v, u) * 5.0)) * 8.0, 0.0, 1.0) * clampf(1.0 - r, 0.0, 1.0)
			return clampf(ring * 0.8 + core + cracks * 0.7, 0.0, 0.9)
		_:
			# diagonal slash with a tapering edge
			var d := absf(u - v * 0.35)
			var taper := clampf(1.0 - absf(v), 0.0, 1.0)
			return clampf((0.16 * taper - d) * 12.0, 0.0, 0.9)
