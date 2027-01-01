extends Node3D
## Storm of Mission 3: renders the noise, the cloud sea tile and the panorama of the far thunderstorm once at the
## start (no image files), then owns the sky material, the cloud sea and the drifting near clouds.
##
##   var storm := preload("res://src/systems/StormSky.gd").new()
##   add_child(storm)
##   await storm.prepare()                  # 30 to 40 frames, do it behind the loading screen
##   storm.use_environment(environment)     # sky, fog colours
##   storm.adopt($Fortress/Clouds)          # cloud_*.glb instances
##   storm.strike(1.0, storm.CELLS[0])      # lightning; or set `flash` (0..1) and `flash_pos` yourself
##
## The sun of the level has to shine from `sun_dir` (rotation -28, 100, 0 of a DirectionalLight3D).

const NOISE := preload("res://assets/shaders/storm_noise.gdshader")
const PANORAMA := preload("res://assets/shaders/storm_panorama.gdshader")
const SKY := preload("res://assets/shaders/review_storm_sky.gdshader")
const SEA := preload("res://assets/shaders/storm_sea.gdshader")
const CLOUD := preload("res://assets/shaders/storm_cloud.gdshader")
## Lightning cells in the far clouds: ahead, dark side, sun side (must match storm_panorama.gdshader).
const CELLS: Array[Vector3] = [Vector3(-3976, 2500, -13406), Vector3(-9837, 2100, -6547), Vector3(5268, 1700, -14124)]
## Look of each piece: density (1/m), share of the hull that holds cloud, size of the noise tile (m), steps.
const PIECES := {
	"cloud_01": [0.085, 0.74, 32.0, 20], "cloud_02": [0.075, 0.74, 48.0, 20], "cloud_03": [0.065, 0.74, 76.0, 26],
	"cloud_04": [0.050, 0.74, 118.0, 28], "cloud_05": [0.065, 0.74, 72.0, 26], "cloud_06": [0.075, 0.66, 48.0, 12],
	"cloud_07": [0.055, 0.64, 80.0, 12], "cloud_08": [0.042, 0.64, 115.0, 13], "cloud_wall": [0.012, 0.74, 620.0, 26],
}

signal prepared

@export var sun_dir := Vector3(0.8695, 0.4695, -0.1533)
@export var wind := Vector3(4.2, 0.0, -1.4)          ## m/s, sea and near clouds
@export_range(0.0, 1.0) var flash := 0.0             ## lightning, 0..1
@export var flash_pos := Vector3(-3976, 2500, -13406)
@export var drift_length := 170.0                    ## metres a near cloud travels before it dissolves and starts again
@export var flash_light_energy := 0.55                ## cold light of the lightning on decks and mechs, 0 = none
var is_ready := false
var sky_material: ShaderMaterial
var bake_ms := 0.0

var _shared := {}
var _sea: ShaderMaterial
var _cloud := {}
var _pieces: Array[Dictionary] = []
var _clock := 0.0
var _strikes: Array[Vector3] = []                     # time left, strength, age
var _last := Vector4(-1, -1, -1, -1)
var _light: DirectionalLight3D


func _ready() -> void:
	sky_material = ShaderMaterial.new()
	sky_material.shader = SKY
	_light = DirectionalLight3D.new()                 # always on with energy 0, so that no shader is built at the first stroke
	_light.light_color = Color(0.70, 0.80, 1.0)
	_light.light_energy = 0.0
	_light.light_specular = 0.25
	_light.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(_light)


## Renders everything. Headless runs (tests, import) skip it: there is nobody to see the sky.
func prepare() -> void:
	if is_ready:
		return
	if DisplayServer.get_name() == "headless":
		is_ready = true
		prepared.emit()
		return
	var t := Time.get_ticks_usec()
	var atlas := await _render(NOISE, Vector2i(2048, 1024), {"stage": 0}, 1, false)
	var img: Image = (atlas.get_texture() as ViewportTexture).get_image()
	img.convert(Image.FORMAT_RGBA8)
	var slices: Array[Image] = []
	for i in 128:
		slices.append(img.get_region(Rect2i((i % 16) * 128, (i / 16) * 128, 128, 128)))
	atlas.queue_free()
	var volume := ImageTexture3D.new()
	volume.create(Image.FORMAT_RGBA8, 128, 128, 128, false, slices)
	var tile := await _render(NOISE, Vector2i(1024, 1024), {"stage": 1}, 1, true)
	img = (tile.get_texture() as ViewportTexture).get_image()
	img.generate_mipmaps()
	tile.queue_free()
	_shared = {"noise_tex": volume, "sea_tex": ImageTexture.create_from_image(img), "sun_dir": sun_dir}
	var far := await _render(PANORAMA, Vector2i(7680, 960), _shared.merged({"stage": 0}), 20, true)
	var bolts := await _render(PANORAMA, Vector2i(1280, 256), _shared.merged({"stage": 1}), 2, true)
	sky_material.set_shader_parameter("panorama", far.get_texture())
	sky_material.set_shader_parameter("bolts", bolts.get_texture())
	sky_material.set_shader_parameter("sun_dir", sun_dir)
	bake_ms = (Time.get_ticks_usec() - t) / 1000.0
	is_ready = true
	prepared.emit()


func use_environment(env: Environment) -> void:
	env.background_mode = Environment.BG_SKY
	if env.sky == null:
		env.sky = Sky.new()
	env.sky.sky_material = sky_material
	env.sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.fog_sky_affect = 0.0                          # the panorama already holds its own air


## Puts the storm shaders on every mesh below `root` whose material is called `cloud`.
func adopt(root: Node) -> void:
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var file := mi.mesh.resource_path.get_file().get_slice(".", 0)
		for i in mi.mesh.get_surface_count():
			var m: Material = mi.mesh.surface_get_material(i)
			if m == null or m.resource_name != "cloud":
				continue
			if file == "cloud_sea":
				if _sea == null:
					_sea = _material(SEA)
					_sea.render_priority = -20
				mi.set_surface_override_material(i, _sea)
				mi.extra_cull_margin = 16000.0
				continue
			mi.set_surface_override_material(i, _piece_material(file))
			var box := mi.mesh.get_aabb()
			mi.set_instance_shader_parameter("box_center", box.get_center())
			mi.set_instance_shader_parameter("box_half", box.size * 0.44)
			var n := _pieces.size()
			mi.set_instance_shader_parameter("seed", fmod(n * 7.31, 13.0))
			if file != "cloud_wall":
				var node: Node3D = mi
				while node.get_parent() != root and node.get_parent() is Node3D:
					node = node.get_parent()
				_pieces.append({"node": node, "mesh": mi, "home": node.position, "phase": fmod(n * 0.618, 1.0)})


func _piece_material(file: String) -> ShaderMaterial:
	if not _cloud.has(file):
		var look: Array = PIECES.get(file, PIECES["cloud_02"])
		var m := _material(CLOUD)
		m.set_shader_parameter("density", look[0])
		m.set_shader_parameter("cover", look[1])
		m.set_shader_parameter("grain", look[2])
		m.set_shader_parameter("steps", look[3])
		m.render_priority = -10 if file == "cloud_wall" else -5     # effects of the game draw on top
		_cloud[file] = m
	return _cloud[file]


func _material(shader: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	for k: String in _shared:
		m.set_shader_parameter(k, _shared[k])
	return m


## One lightning stroke with its afterglow. strength 0..1, at: where in the clouds (see CELLS).
func strike(strength := 1.0, at := CELLS[0]) -> void:
	flash_pos = at
	_strikes = [Vector3(0.0, strength, 0.10), Vector3(0.16, strength * 0.55, 0.07), Vector3(0.27, strength * 0.9, 0.34)]


func _process(delta: float) -> void:
	_clock += delta
	var f := flash
	for i in range(_strikes.size() - 1, -1, -1):
		var s := _strikes[i]
		s.x -= delta
		if s.x <= 0.0:
			f = maxf(f, s.y * exp(s.x / s.z * 2.0))
		_strikes[i] = s
		if s.x < -s.z * 3.0:
			_strikes.remove_at(i)
	_apply_flash(f)
	if _sea:
		_sea.set_shader_parameter("drift", Vector2(wind.x, wind.z) * _clock)
	for m: ShaderMaterial in _cloud.values():
		m.set_shader_parameter("clock", _clock)
	var path := wind.normalized() * drift_length
	var turn := wind.length() / drift_length
	for p in _pieces:
		var u := fposmod(p.phase + _clock * turn, 1.0)
		var node: Node3D = p.node
		node.position = p.home + path * (u - 0.5)
		(p.mesh as MeshInstance3D).set_instance_shader_parameter("fade", smoothstep(0.0, 0.18, u) * smoothstep(1.0, 0.82, u))


func _apply_flash(f: float) -> void:
	# the far clouds know three cells; the nearest ones in direction answer
	var w := Vector3.ZERO
	if f > 0.001:
		var d := (flash_pos - Vector3(0, 30, -400)).normalized()
		for i in 3:
			var c := (CELLS[i] - Vector3(0, 30, -400)).normalized()
			w[i] = f * exp(-pow(d.angle_to(c) / 0.55, 2.0))
	var now := Vector4(w.x, w.y, w.z, f)
	if now.is_equal_approx(_last):
		return
	_last = now
	_light.light_energy = f * flash_light_energy
	if f > 0.001:
		_light.look_at_from_position(flash_pos, Vector3(0, -900, -400))      # from the cloud, a little from above
	if sky_material:
		sky_material.set_shader_parameter("flash", w)
	for m: ShaderMaterial in _cloud.values() + ([_sea] if _sea else []):
		m.set_shader_parameter("flash", f)
		m.set_shader_parameter("flash_pos", flash_pos)


func _render(shader: Shader, size: Vector2i, values: Dictionary, strips: int, hdr: bool) -> SubViewport:
	var v := SubViewport.new()
	v.size = size
	v.disable_3d = true
	v.transparent_bg = true
	v.use_hdr_2d = hdr
	v.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("canvas", Vector2(size))
	for k: String in values:
		m.set_shader_parameter(k, values[k])
	var rects: Array[Polygon2D] = []
	for i in strips:
		# one strip per frame, so that no single frame gets long
		var x0 := size.x * i / strips
		var x1 := size.x * (i + 1) / strips
		var p := Polygon2D.new()
		p.polygon = PackedVector2Array([Vector2(x0, 0), Vector2(x1, 0), Vector2(x1, size.y), Vector2(x0, size.y)])
		p.material = m
		p.visible = i == 0
		v.add_child(p)
		rects.append(p)
	for i in strips:
		for j in strips:
			rects[j].visible = j == i
		await RenderingServer.frame_post_draw
	v.render_target_update_mode = SubViewport.UPDATE_DISABLED
	for p in rects:
		p.queue_free()
	return v
