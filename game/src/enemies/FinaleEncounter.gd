class_name FinaleEncounter
extends Node3D
## Mission 3 finale (docs/MISSIONS.md): Crimson Claw and Blue Rapier fight together. When one
## falls (short slow-motion death) the survivor is enraged. When both are down the Æther core
## rises for a last short phase; its defeat is the end of the game (victory music).
##   var enc := FinaleEncounter.new(); add_child(enc); enc.start(center)
## Signals let the HUD show one bar per boss; `finished` ends the mission.

signal stage_changed(stage: int)   ## 1 = duel, 2 = survivor enraged, 3 = core
signal boss_spawned(boss: BossBase)
signal finished   ## fires after the reward choice, the mission ends here

var claw: CrimsonClaw
var rapier: BlueRapier
var core: AetherCore
var stage: int = 0
var cinematic_scale: float = 1.0
var honor_save: bool = true
var mark_seen: bool = true
var offer_reward: bool = true
var center: Vector3 = Vector3.ZERO
var _fallen: int = 0

func start(at: Vector3 = Vector3.ZERO) -> void:
	center = at
	stage = 1
	claw = _spawn(CrimsonClaw.new(), at + Vector3(-9, 0.2, -14))
	rapier = _spawn(BlueRapier.new(), at + Vector3(9, 0.2, -14))
	rapier.quick_entrance = true
	rapier.auto_start = false
	claw.auto_start = false
	claw.ratio_override = _duel_ratio
	rapier.ratio_override = _duel_ratio
	claw.finisher_short = true
	rapier.finisher_short = true
	for b: BossBase in [claw, rapier]:
		b.defeated.connect(_on_duelist_defeated.bind(b))
		b.finisher_started.connect(_on_duelist_dying.bind(b))
	claw.entrance_finished.connect(func() -> void: rapier.begin_entrance(), CONNECT_ONE_SHOT)
	stage_changed.emit(1)
	claw.begin_entrance()

func _spawn(b: BossBase, pos: Vector3) -> BossBase:
	b.cinematic_scale = cinematic_scale
	b.honor_save = honor_save
	b.mark_seen = mark_seen
	add_child(b)
	b.global_position = pos
	boss_spawned.emit(b)
	return b

func _duel_ratio() -> float:
	var cur := 0.0
	var total := 0.0
	for b: BossBase in [claw, rapier]:
		if b != null:
			cur += maxf(b.ap, 0.0)
			total += float(b.max_ap)
	return cur / maxf(total, 1.0)

func _on_duelist_dying(b: BossBase) -> void:
	_fallen += 1
	if _fallen > 1:
		return
	# first one down: short death for it, the survivor gets the full finisher later and is enraged
	var other: BossBase = rapier if b == claw else claw
	other.finisher_short = false
	other.enrage()
	stage = 2
	stage_changed.emit(2)

func _on_duelist_defeated(_id: StringName, _b: BossBase) -> void:
	if _fallen < 2 or claw.state != BossBase.State.DEAD or rapier.state != BossBase.State.DEAD:
		return
	if core != null:
		return
	await get_tree().create_timer(1.5 * cinematic_scale, true, false, true).timeout
	stage = 3
	stage_changed.emit(3)
	core = _spawn(AetherCore.new(), center + Vector3(0, 0.0, -16))
	core.auto_start = false
	core.offer_reward = offer_reward
	core.reward_done.connect(func(_p: StringName) -> void: finished.emit())
	core.begin_entrance()
