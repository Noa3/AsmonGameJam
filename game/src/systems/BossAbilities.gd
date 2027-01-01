class_name BossAbilities
extends RefCounted
## Tuning values and helpers for the six boss-part abilities (docs/BOSS-REWARDS.md).
## An ability is active only while its part is equipped (SaveSystem.is_ability_active).
## The pairs are proposals; change numbers here and the mapping in BossRewards.gd.

const LANDING_SLAM_MIN_SPEED := 6.0      ## m/s impact speed needed
const LANDING_SLAM_RADIUS := 7.0         ## metres, scaled by mech height / 5
const LANDING_SLAM_KNOCK := 10.0         ## m/s push on enemies
const UPDRAFT_FREE_SECONDS := 1.0        ## launch costs no THRUST for this long
const EMBER_SECONDS := 3.0
const EMBER_DPS := 6.0
const BOILER_GLIDE_REGEN := 9.0          ## THRUST/s added while gliding (cost is 6/s, net +3)
const LAST_SPARK_AP := 1.0
const BLADE_DANCE_SECONDS := 3.0
const BLADE_DANCE_SPEED := 1.4           ## attack speed multiplier while hasted

static func active(ability: StringName) -> bool:
	var ss := Engine.get_main_loop() as SceneTree
	if ss == null:
		return false
	var save := ss.root.get_node_or_null("SaveSystem")
	return save != null and save.is_ability_active(ability)
