class_name AetherCore
extends BossBase
## Final target of Mission 3: the airship's Æther core. Stationary and big, it pulses energy.
## One short phase: no chase, three readable patterns, a huge finale when it breaks.
## AetherCoreRig moves and breaks the real model; the boxes below are only the fallback without it.

var rig: AetherCoreRig

func _init() -> void:
	boss_id = &"aether_core"
	boss_name = "ÆTHER CORE"
	boss_subtitle = "The Thirteenth Strike"
	max_ap = 1500
	height_m = 9.0
	move_speed = 0.0
	stop_distance = 9999.0
	reward_id = &"claw_and_rapier"
	phase_thresholds = []
	poise_max = 99999.0
	gravity = 0.0

func _attack_defs(_p: int) -> Array[Dictionary]:
	return [
		{"id": &"pulse", "limb": &"core", "kind": "stomp", "tell": 0.8, "hit_at": 0.2,
			"dmg": 45.0, "reach": 22.0, "range_min": 0.0, "range_max": 99.0,
			"recover": 1.4, "weight": 3.0, "wind": 0.0, "strike": 0.0},
		{"id": &"lash", "limb": &"ring", "kind": "melee", "tell": 0.7, "hit_at": 0.15,
			"dmg": 55.0, "reach": 34.0, "arc": 50.0, "range_min": 0.0, "range_max": 99.0,
			"recover": 1.1, "weight": 3.0, "wind": 0.0, "strike": 0.0},
		{"id": &"spin_beam", "limb": &"ring", "kind": "flurry", "tell": 0.8, "hit_at": 0.15,
			"hits": 4, "hit_interval": 0.3, "dmg": 25.0, "reach": 26.0, "arc": 360.0, "speed": 0.0,
			"range_min": 0.0, "range_max": 99.0, "recover": 1.4, "weight": 2.0, "wind": 0.0, "strike": 0.0},
	]

func _build_visuals() -> void:
	if _load_model(AetherCoreRig.MODEL, 1.0, AetherCoreRig.LIMB_PARTS, {}):
		rig = AetherCoreRig.new(model)
		return
	var metal := Color(0.3, 0.32, 0.4)
	var h := height_m
	_add_box(_visual, Vector3(5.0, 1.0, 5.0), Vector3(0, 0.5, 0), metal)
	var core := _add_box(_visual, Vector3(4.0, 4.0, 4.0), Vector3(0, h * 0.55, 0), Color(0.3, 0.8, 1.0), &"core", 0.0)
	var m := core.material_override as StandardMaterial3D
	m.emission_enabled = true
	m.emission = Color(0.3, 0.8, 1.0)
	m.emission_energy_multiplier = 1.5
	for i in 4:
		var a := i * PI * 0.5
		_add_box(_visual, Vector3(0.6, h * 0.7, 0.6), Vector3(cos(a) * 3.2, h * 0.45, sin(a) * 3.2), metal, &"ring")

func _physics_process(delta: float) -> void:
	super(delta)
	if rig != null:
		rig.drive(self, delta)   # the drum is chained to the floor, only crystal and ring turn
	else:
		_visual.rotation.y += delta * 0.4

func _explode() -> void:
	if rig != null:
		rig.explode(self)        # shards fly, the burnt out drum stays
	else:
		super()
