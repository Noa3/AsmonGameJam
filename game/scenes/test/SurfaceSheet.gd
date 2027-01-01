extends Node
## Saves the generated environment surfaces as one picture per channel (a tool, not part of the game).
##
## tools/review_surfaces.sh /abs/folder [name,name]

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var names := PackedStringArray(SurfaceLibrary.ENV_LAYERS)
	if args.size() > 1 and args[1] != "all":
		names = args[1].split(",")
	var cold := args.size() > 2 and args[2] == "cold"   # measure the first start: render again without the cache
	var cols := 5
	var px := 512
	var rows := ceili(float(names.size()) / cols)
	for channel in ["albedo", "normal", "orm"]:
		var sheet := Image.create(px * cols, px * rows, false, Image.FORMAT_RGBA8)
		for i in names.size():
			var graph: TextureGraph = load("res://assets/textures/recipes/%s.tres" % names[i])
			graph.use_cache = not cold or channel != "albedo"
			var t := Time.get_ticks_msec()
			var result: TextureGraphResult = await graph.generate()
			if result == null or not result.has_channel(channel):
				print("SHOT missing ", names[i], " ", channel)
				continue
			if channel == "albedo":
				print("SHOT %s %d ms cached=%s" % [names[i], Time.get_ticks_msec() - t, result.from_cache])
			var img: Image = result.get_texture(channel).get_image()
			img.clear_mipmaps()
			img.convert(Image.FORMAT_RGBA8)
			img.resize(px, px, Image.INTERPOLATE_LANCZOS)
			sheet.blit_rect(img, Rect2i(0, 0, px, px), Vector2i(i % cols * px, i / cols * px))
		sheet.save_png("%s/surfaces_%s.png" % [out, channel])
		print("SHOT %s/surfaces_%s.png" % [out, channel])
	get_tree().quit()
