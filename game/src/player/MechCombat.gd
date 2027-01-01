class_name MechCombat
extends Node
## Attack state machine + combos (GDD §7.1, Task 2.1).
## L = light (fast, chains into itself or H), R = heavy (cannot cancel into itself),
## M = special (class-specific, stub until the class scripts land).
## Aerial variants use separate damage/timing. Chain window 0.4 s, input buffer 0.2 s.
## Hit detection is an arc query over the "enemy" group (deterministic at any FPS)
## instead of an Area3D sweep; a sweep can be swapped in if hitboxes get complex.

enum Kind { NONE, LIGHT, HEAVY, SPECIAL }

signal attack_started(kind: Kind, aerial: bool, combo_step: int)
signal attack_finished(kind: Kind)
signal hit_landed(enemy: Node3D, damage: float, position: Vector3)

const CHAIN_WINDOW := 0.4
const INPUT_BUFFER := 0.2

## dur = total, hit = [start, end] of the active frames, cancel = earliest next attack
const DATA := {
	Kind.LIGHT: {"dur": 0.30, "hit": [0.08, 0.20], "cancel": 0.18, "dmg": 20.0, "reach": 1.0, "arc": 100.0, "stagger": true},
	Kind.HEAVY: {"dur": 0.60, "hit": [0.20, 0.38], "cancel": 0.60, "dmg": 55.0, "reach": 1.6, "arc": 160.0, "stagger": true},
	Kind.SPECIAL: {"dur": 0.50, "hit": [0.15, 0.30], "cancel": 0.50, "dmg": 35.0, "reach": 1.2, "arc": 120.0, "stagger": true},
}
const AERIAL_MULT := {Kind.LIGHT: 0.9, Kind.HEAVY: 1.2, Kind.SPECIAL: 1.0}

@export var body: MechBody
var attack: Kind = Kind.NONE
var aerial: bool = false
var attack_time: float = 0.0
var combo_step: int = 0
var chain_timer: float = 0.0       ## >0: a follow-up attack continues the combo
var last_kind: Kind = Kind.NONE
var _buffered: Kind = Kind.NONE
var _buffer_timer: float = 0.0
var _hit_this_attack: Dictionary = {}
var external_input: bool = false   ## tests drive press() and tick() directly
var _attack_mult: float = 1.0
var _haste_timer: float = 0.0
var _haste_mult: float = 1.0

## Boss part "Klingentanz": faster attacks for a few seconds (shorter durations).
func haste(seconds: float, speed: float) -> void:
	_haste_timer = seconds
	_haste_mult = speed
var _riposte_mult: float = 1.0
var _riposte_timer: float = 0.0

## Klinge parry success: next light attack starts now with a damage multiplier.
func queue_riposte(mult: float) -> void:
	_riposte_mult = mult
	_riposte_timer = 1.0
	attack = Kind.NONE   # interrupts whatever was running
	chain_timer = 0.0
	press(Kind.LIGHT)

func _ready() -> void:
	if body == null:
		body = get_parent() as MechBody

func _physics_process(delta: float) -> void:
	if not external_input:
		if Input.is_action_just_pressed(&"attack_light"):
			press(Kind.LIGHT)
		elif Input.is_action_just_pressed(&"attack_heavy"):
			press(Kind.HEAVY)
		elif Input.is_action_just_pressed(&"special"):
			if body != null and body.has_method(&"on_special"):
				body.on_special()
			elif body == null or not (body is Bastion):
				press(Kind.SPECIAL)
	tick(delta)

func is_attacking() -> bool:
	return attack != Kind.NONE

## Button pressed. Starts the attack now or buffers it.
func press(kind: Kind) -> void:
	if body != null and body.action_locked:
		return
	if attack == Kind.NONE:
		_try_start(kind)
	else:
		_buffered = kind
		_buffer_timer = INPUT_BUFFER

func _can_follow(kind: Kind) -> bool:
	if chain_timer <= 0.0 and attack == Kind.NONE:
		return true   # fresh combo
	if kind == Kind.HEAVY and last_kind == Kind.HEAVY:
		return false  # heavy cannot cancel into itself
	return true

func _try_start(kind: Kind) -> void:
	if not _can_follow(kind):
		return
	if chain_timer > 0.0:
		combo_step += 1
	else:
		combo_step = 1
	_attack_mult = _riposte_mult if _riposte_timer > 0.0 else 1.0
	_riposte_timer = 0.0
	_riposte_mult = 1.0
	attack = kind
	aerial = body != null and not body.is_on_floor() and body.state != MechBody.State.GROUND and body.state != MechBody.State.LAND
	attack_time = 0.0
	_hit_this_attack.clear()
	attack_started.emit(kind, aerial, combo_step)

func tick(delta: float) -> void:
	_haste_timer = maxf(0.0, _haste_timer - delta)
	_riposte_timer = maxf(0.0, _riposte_timer - delta)
	# The buffer only runs down once the attack is (nearly) cancellable, so an early
	# press is kept until the next attack may start; musou players mash buttons.
	var cancel_open := attack == Kind.NONE or attack_time >= float(DATA[attack]["cancel"]) - INPUT_BUFFER
	if cancel_open:
		_buffer_timer = maxf(0.0, _buffer_timer - delta)
	if _buffer_timer <= 0.0:
		_buffered = Kind.NONE
	if attack == Kind.NONE:
		if chain_timer > 0.0:
			chain_timer = maxf(0.0, chain_timer - delta)
			if chain_timer == 0.0:
				combo_step = 0
				last_kind = Kind.NONE
		if _buffered != Kind.NONE:
			var k := _buffered
			_buffered = Kind.NONE
			_try_start(k)
		return
	var d: Dictionary = DATA[attack]
	var prev := attack_time
	attack_time += delta * (_haste_mult if _haste_timer > 0.0 else 1.0)
	if body != null and body.model != null:
		body.model.set_attack(attack, attack_time / float(d["dur"]))
	var hit: Array = d["hit"]
	if prev < hit[1] and attack_time >= hit[0]:
		_sweep(d)
	# buffered input after the cancel point starts the next attack
	if _buffered != Kind.NONE and attack_time >= d["cancel"] and _can_follow_after(attack, _buffered):
		var next := _buffered
		_buffered = Kind.NONE
		_finish(true)
		_try_start(next)
		return
	if attack_time >= d["dur"]:
		_finish(false)

func _can_follow_after(current: Kind, next: Kind) -> bool:
	return not (current == Kind.HEAVY and next == Kind.HEAVY)

func _finish(chained: bool) -> void:
	var finished := attack
	last_kind = finished
	attack = Kind.NONE
	chain_timer = CHAIN_WINDOW
	if body != null and body.model != null:
		body.model.set_attack(Kind.NONE, 0.0)
	attack_finished.emit(finished)
	if chained:
		chain_timer = CHAIN_WINDOW   # _try_start reads it to increase the step

func _sweep(d: Dictionary) -> void:
	if body == null:
		return
	if attack == Kind.HEAVY and not aerial and body.is_inside_tree():
		var f := -body.global_transform.basis.z
		f.y = 0.0
		TrailDecals.place_on_ground(body, TrailDecals.Kind.SLASH, body.global_position + f.normalized() * body.height_m * 0.45,
				body.height_m / 5.0, body.rotation.y)
	var fwd := -body.global_transform.basis.z
	fwd.y = 0.0
	fwd = fwd.normalized()
	var reach: float = d["reach"] * body.height_m * 0.5 + 1.5
	var cos_half := cos(deg_to_rad(float(d["arc"]) * 0.5))
	var dmg_base: float = d["dmg"] * (AERIAL_MULT[attack] if aerial else 1.0)
	if body.parts != null:
		dmg_base *= body.parts.attack_mult()
	dmg_base *= _attack_mult
	for e: Node in body.get_tree().get_nodes_in_group(&"enemy"):
		var en := e as Node3D
		if en == null or _hit_this_attack.has(en):
			continue
		var offset := en.global_position - body.global_position
		var flat := Vector3(offset.x, 0.0, offset.z)
		var dist := flat.length()
		if dist > reach or absf(offset.y) > body.height_m:
			continue
		if dist > 0.5 and fwd.dot(flat / dist) < cos_half:
			continue
		_hit_this_attack[en] = true
		var mult := _range_multiplier(dist)
		var dmg := dmg_base * mult
		var pos := en.global_position + Vector3.UP * 1.0
		if attack == Kind.HEAVY and body.breaks_shields and "has_shield" in en:
			en.has_shield = false
		if attack == Kind.HEAVY and en.has_method(&"ignite") and BossAbilities.active(&"ember_edge"):
			en.ignite(BossAbilities.EMBER_SECONDS, BossAbilities.EMBER_DPS)
		if en.has_method(&"take_damage"):
			en.take_damage(dmg, body.global_position, d["stagger"])
		var hf := body.get_node_or_null("/root/HitFeedback")
		if hf != null:
			hf.on_hit(pos, 1.0 if attack == Kind.LIGHT else 1.8)
		hit_landed.emit(en, dmg, pos)

## GDD §7.4 risk vs reward
func _range_multiplier(dist: float) -> float:
	if dist <= 2.0:
		return 1.3
	return 1.0
