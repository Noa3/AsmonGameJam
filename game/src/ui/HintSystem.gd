class_name HintSystem
extends RefCounted
## First-play tips (GDD §9). Rules for not confusing anyone:
##  * one tip at a time, never stacked, at least GAP seconds between tips
##  * a tip appears only when it is useful (e.g. the thrust tip only if the player has not
##    used thrust 2 s after dropping) and disappears the moment the player does the thing
##  * every tip is shown once per install (Settings.hints_seen), or gives up after MAX_SHOW
##  * the whole system can be switched off in Settings
## Pure logic: tick() gets a plain context Dictionary, so it is unit-testable without a scene.

const GAP := 3.0
const MAX_SHOW := 14.0
const AIR_IDLE_BEFORE_THRUST_TIP := 2.0
const GROUND_IDLE_BEFORE_THRUST_TIP := 10.0

## id -> {key: text key, actions: {placeholder: action}}
const DEFS := {
	&"thrust": {"key": "HINT_THRUST", "actions": {"thrust": &"thrust"}},
	&"glide": {"key": "HINT_GLIDE", "actions": {"thrust": &"thrust"}},
	&"boost": {"key": "HINT_BOOST", "actions": {"boost": &"boost"}},
	&"light": {"key": "HINT_LIGHT", "actions": {"light": &"attack_light"}},
	&"heavy": {"key": "HINT_HEAVY", "actions": {"heavy": &"attack_heavy"}},
	&"repair": {"key": "HINT_REPAIR", "actions": {"repair": &"repair"}},
}
const ORDER: Array[StringName] = [&"thrust", &"glide", &"boost", &"light", &"heavy", &"repair"]

var enabled: bool = true
var seen: Array = []              ## ids finished or given up (mirrors Settings.hints_seen)
var active: StringName = &""
var active_time: float = 0.0
var gap_timer: float = 0.0
var _air_idle: float = 0.0
var _glide_time: float = 0.0
var _ground_time: float = 0.0
var _t: float = 0.0
signal finished(id: StringName)

func is_seen(id: StringName) -> bool:
	return seen.has(String(id))

func _mark(id: StringName) -> void:
	if not seen.has(String(id)):
		seen.append(String(id))
	finished.emit(id)

## ctx: on_ground, state_glide, thrust_used, boost_used, light_count, heavy_count,
##      enemy_dist, part_damaged, gel, repaired_ever.  Returns {} or {id, key, actions}.
func tick(delta: float, ctx: Dictionary) -> Dictionary:
	_t += delta
	if not enabled:
		active = &""
		return {}
	var grounded: bool = ctx.get("on_ground", true)
	if not ctx.get("thrust_used", false):
		if grounded:
			_ground_time += delta
			_air_idle = 0.0
		else:
			_air_idle += delta
	if ctx.get("state_glide", false):
		_glide_time += delta
	gap_timer = maxf(0.0, gap_timer - delta)
	if active != &"":
		active_time += delta
		if _done(active, ctx):
			_mark(active)
			active = &""
			gap_timer = GAP
		elif active_time > MAX_SHOW or not _wanted(active, ctx):
			if active_time > MAX_SHOW:
				_mark(active)
			active = &""
			gap_timer = GAP
	if active == &"" and gap_timer <= 0.0:
		for id in ORDER:
			if not is_seen(id) and _wanted(id, ctx):
				active = id
				active_time = 0.0
				break
	if active == &"":
		return {}
	var d: Dictionary = DEFS[active]
	return {"id": active, "key": d["key"], "actions": d["actions"]}

func _done(id: StringName, ctx: Dictionary) -> bool:
	match id:
		&"thrust": return ctx.get("thrust_used", false)
		&"glide": return ctx.get("boost_used", false) or _glide_time > 7.0
		&"boost": return ctx.get("boost_used", false)
		&"light": return ctx.get("light_count", 0) > 0
		&"heavy": return ctx.get("heavy_count", 0) > 0
		&"repair": return ctx.get("repaired_ever", false)
	return false

## Is this tip relevant right now? (Also hides a tip that stopped being relevant.)
func _wanted(id: StringName, ctx: Dictionary) -> bool:
	match id:
		&"thrust":
			return not ctx.get("thrust_used", false) and (_air_idle >= AIR_IDLE_BEFORE_THRUST_TIP or _ground_time >= GROUND_IDLE_BEFORE_THRUST_TIP)
		&"glide":
			return ctx.get("thrust_used", false) and ctx.get("state_glide", false) and _glide_time >= 1.5 and not ctx.get("boost_used", false)
		&"boost":
			return ctx.get("thrust_used", false) and _glide_time >= 4.0 and not ctx.get("boost_used", false) and is_seen(&"glide")
		&"light":
			return ctx.get("on_ground", true) and ctx.get("enemy_dist", INF) <= 30.0 and ctx.get("light_count", 0) == 0
		&"heavy":
			return ctx.get("light_count", 0) >= 3 and ctx.get("heavy_count", 0) == 0
		&"repair":
			return ctx.get("part_damaged", false) and ctx.get("gel", 0) > 0 and ctx.get("on_ground", true) and not ctx.get("repaired_ever", false)
	return false
