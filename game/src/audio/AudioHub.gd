extends Node
## Autoload "Audio". Connects the game's existing signals to sounds and owns the
## MusicDirector + SFXPool. Other systems only need:
##   Audio.set_situation({"boss_active": true, "boss_ap": 0.7})   # merge keys into the situation
##   Audio.sfx(&"gel_repair", position)                           # one-shot, see assets/audio/sfx
## Nothing here changes gameplay; without audio files everything stays silent.

var sfx_pool: SFXPool
var music: MusicDirector
var _wired: Dictionary = {}          ## instance id -> true
var _step_timer := 0.0

func _ready() -> void:
	sfx_pool = SFXPool.new()
	sfx_pool.name = "SFXPool"
	add_child(sfx_pool)
	music = MusicDirector.new()
	music.name = "MusicDirector"
	add_child(music)
	music.situation = {"menu": false}
	var hf := get_node_or_null(^"/root/HitFeedback")
	if hf != null:
		hf.audio_requested.connect(_on_hit_audio)

func set_situation(values: Dictionary) -> void:
	music.situation.merge(values, true)

func sfx(sample: StringName, pos: Vector3, priority: int = SFXPool.Priority.PLAYER_ATTACK, volume_db: float = 0.0) -> void:
	sfx_pool.play(sample, pos, priority, volume_db)

func _physics_process(delta: float) -> void:
	var player := get_tree().get_first_node_in_group(&"player") as MechBody
	if player != null:
		_wire_player(player)
		_update_situation(player)
		_footsteps(player, delta)

func _update_situation(player: MechBody) -> void:
	var nearest := 9999.0
	var weight := 0.0
	for e in get_tree().get_nodes_in_group(&"enemy"):
		var d := player.global_position.distance_to((e as Node3D).global_position)
		nearest = minf(nearest, d)
		if d <= MusicRules.TENSION_RANGE:
			weight += 1.0
	music.situation["nearest_enemy"] = nearest
	music.situation["enemy_weight"] = weight
	music.situation["flying"] = player.state in [MechBody.State.GLIDE, MechBody.State.BOOST, MechBody.State.HOVER]
	music.situation["ap"] = player.ap / maxf(player.max_ap, 1.0)

func _wire_player(player: MechBody) -> void:
	if _wired.has(player.get_instance_id()):
		return
	_wired[player.get_instance_id()] = true
	player.add_child(_make_thruster())
	player.state_changed.connect(func(_o, n): _on_state(player, n))
	player.landed.connect(func(speed): _on_landed(player, speed))
	var combat := player.get_node_or_null(^"Combat") as MechCombat
	if combat == null:
		for c in player.get_children():
			if c is MechCombat:
				combat = c
	if combat != null:
		combat.attack_started.connect(func(kind, aerial, step): _on_attack(player, kind, step))
		combat.hit_landed.connect(func(_en, _dmg, _pos): music.rules.report_contact())
	if player.parts != null:
		player.parts.repaired.connect(func(_g): sfx(&"gel_repair", player.global_position, SFXPool.Priority.PLAYER_HIT))
		player.parts.condition_changed.connect(func(_s, c): _on_part(player, c))

func _make_thruster() -> ThrusterAudio:
	var t := ThrusterAudio.new()
	t.name = "ThrusterAudio"
	return t

func _on_state(player: MechBody, new_state: int) -> void:
	match new_state:
		MechBody.State.BOOST:
			sfx(&"boost_start", player.global_position)
		MechBody.State.GLIDE:
			sfx(&"glide_start", player.global_position, SFXPool.Priority.MOB)

func _on_landed(player: MechBody, speed: float) -> void:
	var hard := speed > 18.0
	sfx(&"land_hard" if hard else &"land_soft", player.global_position, SFXPool.Priority.PLAYER_HIT)
	if hard:
		music.rules.report_hard_landing()

func _on_attack(player: MechBody, kind: int, _step: int) -> void:
	var heavy := kind == MechCombat.Kind.HEAVY
	sfx(&"swing_heavy" if heavy else &"swing_light", player.global_position)

func _on_part(player: MechBody, condition: int) -> void:
	# 1 = damaged, 2 = destroyed (MechParts.Condition order)
	if condition >= 2:
		sfx(&"part_destroyed", player.global_position, SFXPool.Priority.PLAYER_HIT)
	elif condition == 1:
		sfx(&"part_damaged", player.global_position, SFXPool.Priority.PLAYER_HIT)

func _on_hit_audio(pos: Vector3, intensity: float, pitch: float) -> void:
	music.rules.report_contact(intensity)
	var heavy := intensity >= 1.5
	sfx_pool.play(&"hit_heavy" if heavy else &"hit_light", pos, SFXPool.Priority.PLAYER_HIT, 0.0, pitch)

func _footsteps(player: MechBody, delta: float) -> void:
	if player.state != MechBody.State.GROUND:
		_step_timer = 0.0
		return
	var speed := Vector2(player.velocity.x, player.velocity.z).length()
	if speed < 1.0:
		_step_timer = 0.0
		return
	_step_timer += delta * speed / maxf(player.run_speed, 1.0)
	if _step_timer >= 0.38:
		_step_timer = 0.0
		sfx(&"step", player.global_position, SFXPool.Priority.MOB, -4.0)
