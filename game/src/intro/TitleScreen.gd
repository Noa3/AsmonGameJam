class_name TitleScreen
extends Node3D
## Title screen: the airship drifting through warm clouds, logo, and a minimal start menu.
## The full main menu (settings, workshop) belongs to the HUD task; it can replace
## `_build_menu()` and keep calling GameFlow.new_game() / GameFlow.continue_game().

var cam: Camera3D
var ship: AirshipModel
var _t: float = 0.0
var menu: MainMenu

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	SkyStage.build(self)
	SkyStage.add_clouds(self, Vector3(0, -60, 0), 800.0, 60)
	ship = AirshipModel.new()
	add_child(ship)
	ship.set_bay_open(1.0)
	cam = Camera3D.new()
	cam.current = true
	cam.far = 6000.0
	cam.fov = 48.0
	add_child(cam)
	_build_ui()
	_orbit(0.0)

## The menu itself is the HUD task's MainMenu (settings, continue, new game, quit); this scene
## only supplies the living 3D backdrop and turns its Start into the intro / continue flow.
func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var scene: PackedScene = load("res://scenes/ui/MainMenu.tscn")
	menu = scene.instantiate() as MainMenu
	for c in menu.get_children():       # drop its flat background so the airship shows through
		if c is ColorRect:
			(c as ColorRect).color.a = 0.0
	menu.start_requested.connect(_on_start_requested)
	layer.add_child(menu)

func _on_start_requested(new_game: bool) -> void:
	if new_game:
		GameFlow.new_game()
	else:
		GameFlow.continue_game()

func _process(delta: float) -> void:
	_t += delta
	_orbit(_t)

func _orbit(t: float) -> void:
	ship.position = Vector3(0, 0, -t * 6.0)
	var a := -0.55 + sin(t * 0.08) * 0.12
	var r := 120.0
	cam.global_position = ship.position + Vector3(sin(a) * r, 2.0 + sin(t * 0.13) * 3.0, cos(a) * r)
	cam.look_at(ship.position + Vector3(-18, 6, 0), Vector3.UP)
