extends Node3D
## Iron Paladin test arena (Mission 1 boss). Walk towards the boss: the entrance starts by itself.
## WASD move, Space thrust, Shift boost, LMB light, RMB heavy, Q special, R Gel, Enter skip scene,
## F5 restart fight, F6 jump to phase 2 (boss to 51 %), F7 boss to 5 % (see the finisher).

var mech: MechBody
var cam: MechCamera
var boss: BossBase
var hud: Label
var bar: ProgressBar
var bar_name: Label
var banner: Label
var _over: bool = false

func _ready() -> void:
	MechInput.ensure_actions()
	_build_world()
	cam = MechCamera.new()
	add_child(cam)
	_start_fight()
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	hud.position = Vector2(20, 20)
	hud.add_theme_font_size_override("font_size", 20)
	layer.add_child(hud)
	bar_name = Label.new()
	bar_name.add_theme_font_size_override("font_size", 22)
	bar_name.position = Vector2(560, 950)
	layer.add_child(bar_name)
	bar = ProgressBar.new()
	bar.position = Vector2(560, 985)
	bar.size = Vector2(800, 22)
	bar.show_percentage = false
	layer.add_child(bar)
	banner = Label.new()
	banner.add_theme_font_size_override("font_size", 72)
	banner.position = Vector2(620, 380)
	layer.add_child(banner)

func _start_fight() -> void:
	_over = false
	if mech != null:
		mech.queue_free()
	if boss != null:
		boss.queue_free()
	mech = Klinge.new()
	add_child(mech)
	mech.global_position = Vector3(0, 0.2, 40)
	var combat := MechCombat.new()
	combat.body = mech
	mech.add_child(combat)
	cam.target = mech
	boss = _make_boss()
	boss.offer_reward = false   # the choice is saved; arenas must not use it up
	add_child(boss)
	boss.global_position = _boss_position()
	boss.defeated.connect(_on_defeated)
	boss.phase_changed.connect(func(p): banner.text = "PHASE %d" % p; get_tree().create_timer(1.5, true, false, true).timeout.connect(func(): banner.text = ""))
	if banner != null:
		banner.text = ""

func _make_boss() -> BossBase:
	return IronPaladin.new()

func _boss_position() -> Vector3:
	return Vector3(0, 0.2, -10)

func _on_defeated(_id: StringName) -> void:
	banner.text = boss.boss_name + " DEFEATED"
	_over = true

func _build_world() -> void:
	var floor_body := StaticBody3D.new()
	var col := CollisionShape3D.new()
	var shape := CylinderShape3D.new()
	shape.radius = 90.0
	shape.height = 2.0
	col.shape = shape
	floor_body.add_child(col)
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 90.0
	cm.bottom_radius = 90.0
	cm.height = 2.0
	mi.mesh = cm
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.32, 0.3, 0.27)
	mi.material_override = mat
	floor_body.add_child(mi)
	floor_body.position.y = -1.0
	add_child(floor_body)
	# ruined pillars ring: gives the cinematic camera something to frame
	for i in 10:
		var a := TAU * i / 10.0
		var p := MeshInstance3D.new()
		var bm := BoxMesh.new()
		var h := 9.0 + (i % 3) * 4.0
		bm.size = Vector3(3, h, 3)
		p.mesh = bm
		p.position = Vector3(cos(a) * 45.0, h * 0.5, sin(a) * 45.0 - 10.0)
		add_child(p)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.45, 0.5, 0.6)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.65, 0.68, 0.78)
	add_child(env)

func _process(_delta: float) -> void:
	if Input.is_key_pressed(KEY_F5):
		_start_fight()
		return
	if is_instance_valid(boss) and boss.state != BossBase.State.DORMANT and boss.state != BossBase.State.DEAD:
		if Input.is_key_pressed(KEY_F6) and boss.phase == 1 and boss.state == BossBase.State.CHASE:
			boss.ap = boss.max_ap * boss.phase_thresholds[0] + 10.0
		if Input.is_key_pressed(KEY_F7) and boss.state == BossBase.State.CHASE:
			boss.ap = boss.max_ap * 0.05
	if is_instance_valid(boss):
		bar.visible = boss.state != BossBase.State.DORMANT and boss.state != BossBase.State.ENTRANCE
		bar_name.visible = bar.visible
		bar_name.text = boss.boss_name
		bar.max_value = boss.max_ap
		bar.value = boss.ap
	if mech.ap <= 0.0 and not _over:
		_over = true
		banner.text = "DEFEAT - F5 to retry"
		boss.set_physics_process(false)
		Audio.set_situation({"defeat": true})
	hud.text = "AP %d   THRUST %d   gel %d\nBoss %s  phase %d\n[LMB] light [RMB] heavy [Q] special [R] gel  [F5] restart [F6] phase 2 [F7] finisher" % [
		mech.ap, mech.thrust, mech.parts.gel if mech.parts != null else 0,
		BossBase.State.keys()[boss.state], boss.phase]
