class_name TimeScaleFX
extends Node
## Slow-motion helper for boss entrances, phase changes, finishers and parries (GDD §8.2).
## Durations are REAL seconds, so a 1 s dip at 0.05 lasts one second on the clock instead of
## twenty. Effects stack: the slowest one wins, each ramps back to 1.0 on its own.
## Usage: TimeScaleFX.dip(get_tree(), 0.05, 1.0)   TimeScaleFX.hitstop(get_tree())
## A helper node is created under the SceneTree root on first use (no autoload needed).

const NODE_NAME := "TimeScaleFX"

var _effects: Array[Dictionary] = []
## Tests set this (>= 0) to drive the clock by hand.
var clock_override: float = -1.0
var scale_now: float = 1.0

static var _inst: TimeScaleFX

static func instance(tree: SceneTree) -> TimeScaleFX:
	if is_instance_valid(_inst):
		return _inst
	_inst = TimeScaleFX.new()
	_inst.name = NODE_NAME
	_inst.process_mode = Node.PROCESS_MODE_ALWAYS
	tree.root.add_child.call_deferred(_inst)   # root may be busy during scene _ready
	return _inst

## Hold `scale` for `hold` real seconds, then ease back to normal over `ramp` seconds.
static func dip(tree: SceneTree, scale: float, hold: float, ramp: float = 0.25) -> TimeScaleFX:
	var fx := instance(tree)
	fx.add_effect(scale, hold, ramp)
	return fx

## A few frames of near-stop on a heavy hit (parry, boss break).
static func hitstop(tree: SceneTree, duration: float = 0.07) -> TimeScaleFX:
	return dip(tree, 0.02, duration, 0.04)

func add_effect(scale: float, hold: float, ramp: float) -> void:
	_effects.append({
		"start": _now(), "scale": clampf(scale, 0.02, 1.0),
		"hold": maxf(hold, 0.0), "ramp": maxf(ramp, 0.001),
	})
	evaluate()

func active_count() -> int:
	return _effects.size()

func clear() -> void:
	_effects.clear()
	scale_now = 1.0
	Engine.time_scale = 1.0

func _now() -> float:
	return clock_override if clock_override >= 0.0 else Time.get_ticks_usec() / 1000000.0

func _process(_delta: float) -> void:
	evaluate()

## Computes and applies the current time scale. Returns it.
func evaluate() -> float:
	var now := _now()
	var result := 1.0
	var keep: Array[Dictionary] = []
	for e in _effects:
		var t: float = now - float(e["start"])
		var total: float = float(e["hold"]) + float(e["ramp"])
		if t >= total:
			continue
		keep.append(e)
		var s: float = e["scale"]
		if t >= float(e["hold"]):
			var k := (t - float(e["hold"])) / float(e["ramp"])
			s = lerpf(s, 1.0, k * k * (3.0 - 2.0 * k))
		result = minf(result, s)
	_effects = keep
	scale_now = result
	Engine.time_scale = result
	return result

func _exit_tree() -> void:
	Engine.time_scale = 1.0
