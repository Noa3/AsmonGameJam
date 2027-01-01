class_name MechParts
extends Node
## Part damage and repair (proposal, Noa 2027-01-01).
##
## Player-facing rules, kept simple for first-time streamers:
##  * Every one of the 8 parts has a condition: INTACT (Intakt), DAMAGED (Beschädigt),
##    BROKEN (Zerstört). Hits wear the part down; visible on the mech (wear shader + sparks/smoke).
##  * Damaged parts cost a little, broken parts cost more, each with ONE clear effect:
##      arms/shoulders  -> weaker attacks     legs -> slower movement
##      torso           -> less max THRUST    helm -> HUD glitches (effect handled by HUD)
##  * ÄTHER-GEL (de: "Äther-Gel", en: "Aether Gel"): limited canisters per mission.
##    Hold the repair button 1.5 s; the most damaged part is restored to INTACT.
##    Taking a hit while repairing cancels it without using a canister.
##    Canisters refill at checkpoints and between missions.
## Whether damage also lowers AP is decided by MechBody.take_damage (AP stays the death pool).

enum Condition { INTACT, DAMAGED, BROKEN }

signal condition_changed(slot: MechPartData.SlotType, condition: Condition)
signal repaired(slot: MechPartData.SlotType, gel_left: int)
signal repair_failed(reason: StringName)   # &"no_gel", &"nothing_to_repair"

const SLOT_COUNT := 8
const MAX_PART_HP := 100.0
const DAMAGED_BELOW := 50.0
## Hit distribution when a hit has no specific part (front-heavy, as enemies face the player).
const SLOT_WEIGHTS := {
	MechPartData.SlotType.TORSO: 3.0, MechPartData.SlotType.HELM: 1.0,
	MechPartData.SlotType.L_SHOULDER: 1.0, MechPartData.SlotType.R_SHOULDER: 1.0,
	MechPartData.SlotType.L_ARM: 1.5, MechPartData.SlotType.R_ARM: 1.5,
	MechPartData.SlotType.L_LEG: 1.5, MechPartData.SlotType.R_LEG: 1.5,
}

@export var max_gel: int = 3
@export var repair_time: float = 1.5

var gel: int = 3
var hp: Dictionary = {}          ## SlotType -> float
var repairing: bool = false
var repair_progress: float = 0.0
var _rng := RandomNumberGenerator.new()

func _ready() -> void:
	_rng.randomize()
	reset()

func reset() -> void:
	gel = max_gel
	for s in SLOT_COUNT:
		hp[s] = MAX_PART_HP
	repairing = false
	repair_progress = 0.0

func condition(slot: MechPartData.SlotType) -> Condition:
	var h: float = hp[slot]
	if h <= 0.0:
		return Condition.BROKEN
	if h < DAMAGED_BELOW:
		return Condition.DAMAGED
	return Condition.INTACT

## 0 = pristine, 1 = destroyed. Drives the wear_ratio shader parameter.
func wear_ratio(slot: MechPartData.SlotType) -> float:
	return 1.0 - float(hp[slot]) / MAX_PART_HP

func pick_slot() -> MechPartData.SlotType:
	var total := 0.0
	for w: float in SLOT_WEIGHTS.values():
		total += w
	var r := _rng.randf() * total
	for s: int in SLOT_WEIGHTS:
		r -= SLOT_WEIGHTS[s]
		if r <= 0.0:
			return s as MechPartData.SlotType
	return MechPartData.SlotType.TORSO

func damage_part(slot: MechPartData.SlotType, amount: float) -> void:
	var before := condition(slot)
	hp[slot] = maxf(0.0, float(hp[slot]) - amount)
	var after := condition(slot)
	if after != before:
		condition_changed.emit(slot, after)
	if repairing:
		cancel_repair()

# ---- effects -------------------------------------------------------------
func _penalty(slots: Array, damaged: float, broken: float) -> float:
	var m := 1.0
	for s in slots:
		match condition(s):
			Condition.DAMAGED: m -= damaged
			Condition.BROKEN: m -= broken
	return maxf(0.25, m)

func attack_mult() -> float:
	return _penalty([MechPartData.SlotType.L_ARM, MechPartData.SlotType.R_ARM,
			MechPartData.SlotType.L_SHOULDER, MechPartData.SlotType.R_SHOULDER], 0.05, 0.15)

func speed_mult() -> float:
	return _penalty([MechPartData.SlotType.L_LEG, MechPartData.SlotType.R_LEG], 0.07, 0.2)

func thrust_mult() -> float:
	return _penalty([MechPartData.SlotType.TORSO], 0.1, 0.3)

func worst_slot() -> int:
	var worst := -1
	var worst_hp := MAX_PART_HP
	for s in SLOT_COUNT:
		if float(hp[s]) < worst_hp:
			worst_hp = hp[s]
			worst = s
	return worst

# ---- repair (hold to repair) -----------------------------------------------
func start_repair() -> bool:
	if gel <= 0:
		repair_failed.emit(&"no_gel")
		return false
	if worst_slot() < 0:
		repair_failed.emit(&"nothing_to_repair")
		return false
	repairing = true
	repair_progress = 0.0
	return true

func cancel_repair() -> void:
	repairing = false
	repair_progress = 0.0

func tick(delta: float) -> void:
	if not repairing:
		return
	repair_progress += delta
	if repair_progress >= repair_time:
		var slot := worst_slot()
		repairing = false
		repair_progress = 0.0
		if slot < 0:
			return
		var before := condition(slot)
		hp[slot] = MAX_PART_HP
		gel -= 1
		if before != Condition.INTACT:
			condition_changed.emit(slot, Condition.INTACT)
		repaired.emit(slot, gel)

func refill_gel() -> void:
	gel = max_gel
