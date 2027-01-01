class_name BossRewards
extends RefCounted
## Boss reward table: after each boss the player keeps ONE of two special mech parts.
## The ability only works while that part is equipped (Workshop, GDD §10).
## Each part fits exactly one slot; see docs/BOSS-REWARDS.md for the design text.

const S := MechPartData.SlotType

const TABLE := {
	&"iron_paladin": [
		{"part_id": &"boss_stomper_leg", "ability": &"landing_slam", "slot": S.R_LEG, "name": "Hammerschlag"},
		{"part_id": &"boss_updraft_leg", "ability": &"updraft", "slot": S.L_LEG, "name": "Aufwind"},
	],
	&"foundry_colossus": [
		{"part_id": &"boss_ember_arm", "ability": &"ember_edge", "slot": S.R_ARM, "name": "Glutklinge"},
		{"part_id": &"boss_boiler_torso", "ability": &"boiler_pressure", "slot": S.TORSO, "name": "Kesseldruck"},
	],
	&"claw_and_rapier": [
		{"part_id": &"boss_spark_shoulder", "ability": &"last_spark", "slot": S.L_SHOULDER, "name": "Letzter Funke"},
		{"part_id": &"boss_dance_arm", "ability": &"blade_dance", "slot": S.L_ARM, "name": "Klingentanz"},
	],
}

static func options(boss: StringName) -> Array:
	return TABLE.get(boss, [])

static func find_part(part_id: StringName) -> Dictionary:
	for boss: StringName in TABLE:
		for o: Dictionary in TABLE[boss]:
			if o["part_id"] == part_id:
				return o
	return {}
