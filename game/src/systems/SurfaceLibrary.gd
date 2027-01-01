extends Node
## Creates the shared surface textures from recipes and hands them to the materials.
##
## Nothing of this is shipped as an image: the recipes in assets/textures/recipes/ are a few
## kilobytes each, the noa_textures add-on renders them on the GPU and keeps the result in
## user://noa_texture_cache/. Show progress on the loading screen and wait for `ready_to_use`:
##     await SurfaceLibrary.load_all()

signal progress(done: int, total: int, label: String)
signal ready_to_use

const RECIPES := "res://assets/textures/recipes/%s.tres"
## Order = layer index in aegis_palette.gdshaderinc.
const DETAIL_LAYERS: Array[String] = ["detail_enamel", "detail_metal", "detail_soft", "detail_cloth"]
## Every material that uses mech_part.gdshader and lives in a file.
const DETAIL_MATERIALS: Array[String] = [
	"res://assets/materials/mech_part.tres",   # player mechs: recolourable
	"res://assets/materials/machine.tres",     # enemies, airship, items: fixed colours
]

var is_ready := false
var detail_data: Texture2DArray
var detail_normal: Texture2DArray
var detail_orm: Texture2DArray

var _materials: Array[ShaderMaterial] = []   # keeps the cached resources alive
var _running := false


func _ready() -> void:
	for path in DETAIL_MATERIALS:
		_materials.append(load(path))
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
	var data: Array[Image] = []
	var normal: Array[Image] = []
	var orm: Array[Image] = []
	for i in DETAIL_LAYERS.size():
		progress.emit(i, DETAIL_LAYERS.size(), DETAIL_LAYERS[i])
		var graph: TextureGraph = load(RECIPES % DETAIL_LAYERS[i])
		var result: TextureGraphResult = await graph.generate()
		if result == null or not result.has_channel("normal"):
			push_error("SurfaceLibrary: recipe %s gave no textures, parts stay plain" % DETAIL_LAYERS[i])
			_running = false
			return
		data.append(_image(result, "albedo", Image.FORMAT_RGBA8))
		normal.append(_image(result, "normal", Image.FORMAT_RGBA8))
		orm.append(_image(result, "orm", Image.FORMAT_RGBA8))
	detail_data = _array(data)
	detail_normal = _array(normal)
	detail_orm = _array(orm)
	for m in _materials:
		apply_to(m)
	is_ready = true
	_running = false
	progress.emit(DETAIL_LAYERS.size(), DETAIL_LAYERS.size(), "")
	ready_to_use.emit()


## For materials made in code; duplicates of a finished material already carry the textures.
func apply_to(m: ShaderMaterial) -> void:
	m.set_shader_parameter("detail_data", detail_data)
	m.set_shader_parameter("detail_normal", detail_normal)
	m.set_shader_parameter("detail_orm", detail_orm)
	m.set_shader_parameter("has_detail", detail_data != null)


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
