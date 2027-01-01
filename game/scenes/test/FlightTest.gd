extends Node3D
## Empty test arena for the flight controller (Milestone 1).
## 1/2/3 switch mech. WASD move, Space thrust (launch/glide), Shift boost, mouse look.

var MECHS: Array = [Klinge, Falke, Bastion]

var mech: MechBody
var cam: MechCamera
var label: Label
var hud: MechHUD

func _ready() -> void:
	MechInput.ensure_actions()
	_build_world()
	cam = MechCamera.new()
	add_child(cam)
	_spawn(0)
	for i in 12:
		var mob := MobSoldier.new()
		add_child(mob)
		mob.global_position = Vector3(-18 + i * 3.2, 0.2, -30 - (i % 3) * 3)
	var layer := CanvasLayer.new()
	add_child(layer)
	label = Label.new()
	label.position = Vector2(20, 120)
	label.add_theme_font_size_override("font_size", 18)
	layer.add_child(label)
	hud = MechHUD.new()
	add_child(hud)
	add_child(PauseMenu.new())
	Objectives.set_sector("VALLEY", 7)
	Objectives.set_objective("Defeat the soldiers")
	hud.bind(mech, mech.get_child(mech.get_child_count() - 1) as MechCombat)

func _build_world() -> void:
	var floor_body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1000, 2, 1000)
	col.shape = box
	floor_body.add_child(col)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = box.size
	mi.mesh = bm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.25, 0.3, 0.22)
	mi.material_override = mat
	floor_body.add_child(mi)
	floor_body.position.y = -1.0
	add_child(floor_body)
	# height markers so scale reads: 5 / 7 / 9 m pillars
	for i in 3:
		var h: float = [5.0, 7.0, 9.0][i]
		var p := MeshInstance3D.new()
		var pm := BoxMesh.new()
		pm.size = Vector3(1, h, 1)
		p.mesh = pm
		p.position = Vector3(-10 + i * 4, h * 0.5, -15)
		add_child(p)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.55, 0.65, 0.8)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.7, 0.75, 0.85)
	add_child(env)

func _spawn(index: int) -> void:
	var pos := Vector3(0, 0.2, 0)
	if mech != null:
		pos = mech.global_position
		mech.queue_free()
	mech = MECHS[index].new()
	add_child(mech)
	mech.global_position = pos
	var combat := MechCombat.new()
	combat.body = mech
	mech.add_child(combat)
	cam.target = mech
	if hud != null:
		hud.bind(mech, combat)

func _process(_delta: float) -> void:
	for i in 3:
		if Input.is_action_just_pressed(StringName("select_mech_%d" % (i + 1))):
			_spawn(i)
	var hspeed := Vector2(mech.velocity.x, mech.velocity.z).length()
	label.text = "%s  |  %s\nTHRUST %3d / %d\nspeed %4.1f m/s   alt %4.1f m\n[1/2/3] mech  [WASD] move  [Space] thrust  [Shift] boost  [C] recenter\n[LMB] light  [RMB] heavy  [Q] special   K.O. %d" % [
		mech.mech_name, MechBody.State.keys()[mech.state], mech.thrust, mech.max_thrust,
		hspeed, mech.global_position.y, GameState.ko_count]
