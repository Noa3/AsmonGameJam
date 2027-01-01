extends Node
## Creates the shared surface textures from recipes and hands them to the materials.
##
## Nothing of this is shipped as an image: the recipes in assets/textures/recipes/ are a few
## kilobytes each, the noa_textures add-on renders them on the GPU and keeps the result in
## user://noa_texture_cache/. Show progress on the loading screen and wait for `ready_to_use`:
##     await SurfaceLibrary.load_all()
## Machines are done first (`detail_ready`), then the land: rocks, ruins, wood and plants.

signal progress(done: int, total: int, label: String)
signal detail_ready
signal ready_to_use

const RECIPES := "res://assets/textures/recipes/%s.tres"
## Order = layer index in aegis_palette.gdshaderinc.
const DETAIL_LAYERS: Array[String] = ["detail_enamel", "detail_metal", "detail_soft", "detail_cloth", "detail_wood"]
## Every material in a file that reads the detail layers: mech_part.gdshader and toon_part.gdshader.
const DETAIL_MATERIALS: Array[String] = [
	"res://assets/materials/mech_part.tres",   # player mechs: recolourable
	"res://assets/materials/machine.tres",     # enemies, airship, items: fixed colours
	"res://assets/materials/hulk.tres",        # wrecks of player mechs: fixed colours, full wear
	"res://assets/materials/toon_cloth.tres",  # characters (toon_part.gdshader, same parameters)
	"res://assets/materials/toon_leather.tres",
	"res://assets/materials/toon_metal.tres",
]
## Creatures read the detail layers as well. Kept apart because their hair textures (NoiseTexture2D) are computed on the main
## thread in the first frame after loading, about 0.16 s: load_all() does that at the start of the game, headless tests skip it.
const CREATURE_MATERIALS: Array[String] = [
	"res://assets/materials/creature.tres",    # creatures: skin, flesh, teeth (creature_part.gdshader)
	"res://assets/materials/creature_fur.tres",
	"res://assets/materials/creature_boar.tres",
	"res://assets/materials/creature_boar_fur.tres",
]
## Order = layer index in env_palette.gdshaderinc (ENV_LAYERS in blender/lib/aegis/palette.py).
const ENV_LAYERS: Array[String] = ["env_cliff", "env_limestone", "env_ashlar", "env_rooftile", "env_plaster",
		"env_planks", "env_bark", "env_moss", "env_soil", "env_rubble", "env_marble"]
## Every material that uses env_part.gdshader and lives in a file.
const ENV_MATERIALS: Array[String] = ["res://assets/materials/env.tres",
		"res://assets/materials/hulk_grime.tres"]   # rust, soil and moss on the wrecks: hulk_grime.gdshader, same parameters
const FOLIAGE_MATERIALS: Array[String] = ["res://assets/materials/foliage.tres"]
const FOLIAGE_ATLAS := "res://assets/textures/foliage/foliage_%s.webp"

var is_ready := false
var detail_data: Texture2DArray
var detail_normal: Texture2DArray
var detail_orm: Texture2DArray
var env_albedo: Texture2DArray     # alpha = height
var env_normal: Texture2DArray
var env_orm: Texture2DArray
var foliage_albedo: Texture2D
var foliage_normal: Texture2D

var _materials: Array[ShaderMaterial] = []   # keeps the cached resources alive
var _env_materials: Array[ShaderMaterial] = []
var _foliage_materials: Array[ShaderMaterial] = []
var _running := false


func _ready() -> void:
	for path in DETAIL_MATERIALS:
		_materials.append(load(path))
	for path in ENV_MATERIALS:
		_env_materials.append(load(path))
	for path in FOLIAGE_MATERIALS:
		if ResourceLoader.exists(path):
			_foliage_materials.append(load(path))
	if DisplayServer.get_name() != "headless":
		load_all()


## Generates or loads everything once. Later calls return as soon as the first one is done.
func load_all() -> void:
	if is_ready:
		return
	if _running:
		await ready_to_use
		return
	_running = true
	for path in CREATURE_MATERIALS:
		_materials.append(load(path))
	var total := DETAIL_LAYERS.size() + ENV_LAYERS.size()
	var start := Time.get_ticks_msec()
	var detail := await _build(DETAIL_LAYERS, 0, total, Image.FORMAT_RGBA8)
	if detail.is_empty():
		_running = false
		return
	detail_data = detail[0]
	detail_normal = detail[1]
	detail_orm = detail[2]
	for m in _materials:
		apply_to(m)
	detail_ready.emit()
	_load_foliage()
	for m in _foliage_materials:
		apply_foliage_to(m)
	var middle := Time.get_ticks_msec()
	# two channels are enough here: normal xy, and occlusion with roughness
	var env := await _build(ENV_LAYERS, DETAIL_LAYERS.size(), total, Image.FORMAT_RG8)
	if env.is_empty():
		_running = false
		return
	env_albedo = env[0]
	env_normal = env[1]
	env_orm = env[2]
	for m in _env_materials:
		apply_env_to(m)
	print("SurfaceLibrary: %d machine layers %d ms, %d environment layers %d ms" % [DETAIL_LAYERS.size(),
			middle - start, ENV_LAYERS.size(), Time.get_ticks_msec() - middle])
	is_ready = true
	_running = false
	progress.emit(total, total, "")
	ready_to_use.emit()


## For materials made in code; duplicates of a finished material already carry the textures.
func apply_to(m: ShaderMaterial) -> void:
	m.set_shader_parameter("detail_data", detail_data)
	m.set_shader_parameter("detail_normal", detail_normal)
	m.set_shader_parameter("detail_orm", detail_orm)
	m.set_shader_parameter("has_detail", detail_data != null)


## The same for materials with env_part.gdshader (or a terrain shader with the same parameters).
func apply_env_to(m: ShaderMaterial) -> void:
	m.set_shader_parameter("env_albedo", env_albedo)
	m.set_shader_parameter("env_normal", env_normal)
	m.set_shader_parameter("env_orm", env_orm)
	m.set_shader_parameter("has_env", env_albedo != null)


## The same for materials with foliage.gdshader.
func apply_foliage_to(m: ShaderMaterial) -> void:
	if foliage_albedo != null:
		m.set_shader_parameter("atlas_albedo", foliage_albedo)
		m.set_shader_parameter("atlas_normal", foliage_normal)


## Renders the recipes and returns [albedo, normal, orm] as texture arrays, or nothing on failure.
func _build(layers: Array[String], done: int, total: int, small: Image.Format) -> Array[Texture2DArray]:
	var albedo: Array[Image] = []
	var normal: Array[Image] = []
	var orm: Array[Image] = []
	for i in layers.size():
		progress.emit(done + i, total, layers[i])
		var graph: TextureGraph = load(RECIPES % layers[i])
		var result: TextureGraphResult = await graph.generate()
		if result == null or not result.has_channel("normal"):
			push_error("SurfaceLibrary: recipe %s gave no textures, parts stay plain" % layers[i])
			return []
		albedo.append(_image(result, "albedo", Image.FORMAT_RGBA8))
		normal.append(_image(result, "normal", small))
		orm.append(_image(result, "orm", small))
	return [_array(albedo), _array(normal), _array(orm)]


## The atlas is imported without mipmaps (no .import files in the repository), so add them here.
func _load_foliage() -> void:
	if not ResourceLoader.exists(FOLIAGE_ATLAS % "albedo"):
		return
	var made: Array[Texture2D] = []
	for channel: String in ["albedo", "normal"]:
		var img: Image = (load(FOLIAGE_ATLAS % channel) as Texture2D).get_image()
		if img.is_compressed():
			img.decompress()
		if not img.has_mipmaps():
			img.generate_mipmaps()
		made.append(ImageTexture.create_from_image(img))
	foliage_albedo = made[0]
	foliage_normal = made[1]


func _image(result: TextureGraphResult, channel: String, format: Image.Format) -> Image:
	var img: Image = result.get_texture(channel).get_image()
	if img.get_format() != format:
		img.convert(format)
	if not img.has_mipmaps():
		img.generate_mipmaps(channel == "normal")
	return img


func _array(images: Array[Image]) -> Texture2DArray:
	var t := Texture2DArray.new()
	t.create_from_images(images)
	return t
