extends "res://scenes/test/BossTest.gd"
## Mission 3 finale arena: Crimson Claw + Blue Rapier, then the Æther core.
## Same controls as BossTest. F7 drops every boss to 5 % (see the whole sequence fast).
## Blue Rapier: while his left arm glows blue, hits are refused and punished.

var enc: FinaleEncounter
var bars: Dictionary = {}

func _make_boss() -> BossBase:
	# BossTest expects one boss; the encounter owns the real ones. A hidden dummy keeps its loop happy.
	var dummy := IronPaladin.new()
	dummy.visible = false
	dummy.auto_start = false
	dummy.use_model = false
	dummy.process_mode = Node.PROCESS_MODE_DISABLED
	return dummy

func _boss_position() -> Vector3:
	return Vector3(0, -200, 0)

func _start_fight() -> void:
	super()
	for pb: ProgressBar in bars.values():
		pb.queue_free()
	bars.clear()
	if enc != null:
		enc.queue_free()
	enc = FinaleEncounter.new()
	enc.offer_reward = false
	add_child(enc)
	enc.boss_spawned.connect(_on_spawn)
	enc.stage_changed.connect(_on_stage)
	enc.finished.connect(func(): banner.text = "THE THIRTEENTH STRIKE IS BROKEN"; _over = true)
	enc.start.call_deferred(Vector3.ZERO)

func _on_stage(s: int) -> void:
	banner.text = ""
	if s == 2:
		banner.text = "ONE DOWN - THE OTHER IS ENRAGED"
	elif s == 3:
		banner.text = "THE AETHER CORE"

func _on_spawn(b: BossBase) -> void:
	_add_bar.call_deferred(b)

func _add_bar(b: BossBase) -> void:
	var pb := ProgressBar.new()
	pb.size = Vector2(500, 16)
	pb.show_percentage = false
	pb.max_value = b.max_ap
	pb.position = Vector2(300 + bars.size() * 0 + (0 if b is CrimsonClaw else 620), 1000 if not b is AetherCore else 1000)
	if b is AetherCore:
		pb.position = Vector2(560, 1000)
		pb.size.x = 800
	bar.get_parent().add_child(pb)
	bars[b] = pb

func _process(delta: float) -> void:
	super(delta)
	bar.visible = false
	bar_name.visible = false
	for b: BossBase in bars.keys():
		if is_instance_valid(b):
			(bars[b] as ProgressBar).value = b.ap
			(bars[b] as ProgressBar).visible = b.state != BossBase.State.DORMANT and b.state != BossBase.State.DEAD
	if Input.is_key_pressed(KEY_F7):
		for b: BossBase in bars.keys():
			if is_instance_valid(b) and b.state == BossBase.State.CHASE:
				b.ap = b.max_ap * 0.05
