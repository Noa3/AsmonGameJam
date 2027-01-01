class_name MusicRules
extends RefCounted
## Pure decision logic of the Music Director (GDD §11.1). No audio, no nodes: feed it the
## game situation every tick and read `state` / `intensity`. All numbers are tunable by ear.

enum State { HANGAR, EXPLORATION, FLIGHT, TENSION, COMBAT, BOSS_1, BOSS_2, VICTORY, DEFEAT, CUTSCENE }

## Higher wins. Cutscene/victory/defeat/boss are "free": they start and end immediately.
const PRIORITY := {
	State.HANGAR: 0, State.EXPLORATION: 1, State.FLIGHT: 2, State.TENSION: 3, State.COMBAT: 4,
	State.BOSS_1: 5, State.BOSS_2: 6, State.VICTORY: 7, State.DEFEAT: 7, State.CUTSCENE: 8,
}
const FREE_STATES := [State.HANGAR, State.BOSS_1, State.BOSS_2, State.VICTORY, State.DEFEAT, State.CUTSCENE]

const TENSION_RANGE := 60.0
const COMBAT_HOLD := 8.0     ## leave Combat only after this long without contact
const MIN_HOLD := 8.0        ## a normal state stays at least this long
const LOW_AP := 0.2
const KO_STINGER_EVERY := 50
const CUE_LENGTH := 6.0      ## victory / defeat cue, then the next state

signal stinger(kind: StringName)   ## &"parry", &"ko50", &"boss_phase", &"hard_landing"

var state: State = State.EXPLORATION
var intensity: float = 0.0       ## 0..1, used inside Combat
var low_ap: bool = false
var state_time: float = 0.0
var since_contact: float = 999.0
var kills: int = 0
var _hits_recent: float = 0.0
var _kills_recent: float = 0.0
var _cue_time: float = 0.0
var _cue_done: bool = false   ## cue already played for the current victory/defeat flag

## sit keys (all optional): menu, cutscene, victory, defeat, boss_active, boss_ap (0..1),
## nearest_enemy (m), enemy_weight (sum of tiers of enemies in range), flying, ap (0..1)
func update(sit: Dictionary, dt: float) -> State:
	state_time += dt
	since_contact += dt
	_hits_recent = maxf(0.0, _hits_recent - dt * 0.4)
	_kills_recent = maxf(0.0, _kills_recent - dt * 0.15)
	low_ap = float(sit.get("ap", 1.0)) < LOW_AP
	var desired := _desired(sit, dt)
	var current_free := state in FREE_STATES
	if desired != state:
		var up: bool = PRIORITY[desired] > PRIORITY[state]
		if up or current_free or desired == State.HANGAR or state_time >= MIN_HOLD:
			_enter(desired)
	_update_intensity(sit, dt)
	return state

func report_contact(weight: float = 1.0) -> void:   ## the player hit or was hit
	since_contact = 0.0
	_hits_recent = minf(_hits_recent + weight, 10.0)

func report_kill() -> void:
	kills += 1
	_kills_recent = minf(_kills_recent + 1.0, 10.0)
	if kills % KO_STINGER_EVERY == 0:
		stinger.emit(&"ko50")

func report_parry() -> void:
	report_contact(1.5)
	stinger.emit(&"parry")

func report_hard_landing() -> void:
	stinger.emit(&"hard_landing")

func _desired(sit: Dictionary, dt: float) -> State:
	if sit.get("cutscene", false):
		return State.CUTSCENE
	var cue_flag: bool = sit.get("victory", false) or sit.get("defeat", false)
	if not cue_flag:
		_cue_done = false
	if cue_flag and not _cue_done:
		var s: State = State.VICTORY if sit.get("victory", false) else State.DEFEAT
		if state == s:
			_cue_time += dt
			if _cue_time >= CUE_LENGTH:
				_cue_done = true
				return _base_state(sit)   # cue over, next state
		return s
	_cue_time = 0.0
	if sit.get("boss_active", false):
		return State.BOSS_2 if float(sit.get("boss_ap", 1.0)) < 0.5 else State.BOSS_1
	if since_contact < COMBAT_HOLD:
		return State.COMBAT
	return _base_state(sit)

func _base_state(sit: Dictionary) -> State:
	if sit.get("menu", false):
		return State.HANGAR
	if float(sit.get("nearest_enemy", 9999.0)) <= TENSION_RANGE:
		return State.TENSION
	if sit.get("flying", false):
		return State.FLIGHT
	return State.EXPLORATION

func _enter(new_state: State) -> void:
	if new_state == State.BOSS_2 and state == State.BOSS_1:
		stinger.emit(&"boss_phase")
	state = new_state
	state_time = 0.0
	if new_state in [State.VICTORY, State.DEFEAT]:
		_cue_time = 0.0

func _update_intensity(sit: Dictionary, dt: float) -> void:
	var target := 0.0
	if state in [State.COMBAT, State.BOSS_1, State.BOSS_2]:
		target = clampf(0.12 * float(sit.get("enemy_weight", 0.0)) + 0.10 * _hits_recent + 0.06 * _kills_recent, 0.0, 1.0)
		if state == State.BOSS_2:
			target = maxf(target, 0.9)
		elif state == State.BOSS_1:
			target = maxf(target, 0.6)
	# up quickly, down slowly
	var rate := 1.5 if target > intensity else 0.08
	intensity = move_toward(intensity, target, rate * dt)
