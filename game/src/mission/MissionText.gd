class_name MissionText
extends RefCounted
## Mission texts, German + English. HUD asks MissionText.get_text(key, lang).
## Keys are stable so the HUD task / translators can move them into a CSV later.

const TEXTS := {
	&"bounds_back": {"de": "Zurück ins Einsatzgebiet – die Mission geht hier weiter", "en": "Back to the mission area"},
	&"obj_drop": {"de": "Spring ab und lande im Tal", "en": "Drop into the valley"},
	&"obj_zone_a": {"de": "Räume das Tal: besiege die Feinde", "en": "Clear the valley: defeat the enemies"},
	&"obj_traverse": {"de": "Gleite über den Fluss zu den Ruinen", "en": "Glide across the river to the ruins"},
	&"obj_camp": {"de": "Optional: Lager am Fluss plündern", "en": "Optional: raid the riverside camp"},
	&"obj_zone_b": {"de": "Erobere die Ruinen", "en": "Take the ruins"},
	&"obj_boss": {"de": "Besiege den Iron Paladin", "en": "Defeat the Iron Paladin"},
	&"obj_done": {"de": "Mission geschafft", "en": "Mission complete"},
	&"cp_landing": {"de": "Speicherpunkt: Landung", "en": "Checkpoint: landing"},
	&"cp_zone_b": {"de": "Speicherpunkt: Ruinen", "en": "Checkpoint: ruins"},
	&"cp_boss": {"de": "Speicherpunkt: vor dem Boss", "en": "Checkpoint: before the boss"},
	&"m2_obj_drop": {"de": "Lande in der Schlucht", "en": "Land in the gorge"},
	&"m2_obj_yard": {"de": "Räume den Verladebahnhof", "en": "Clear the rail yard"},
	&"m2_obj_cranes": {"de": "Gleite über die Schlacke zu den Kränen", "en": "Glide over the slag to the cranes"},
	&"m2_obj_hall": {"de": "Erobere die Gießhalle", "en": "Take the foundry hall"},
	&"m2_obj_boss": {"de": "Besiege den Schmiede-Koloss", "en": "Defeat the Foundry Colossus"},
	&"m3_obj_drop": {"de": "Lande auf dem Deck der Himmelsfestung", "en": "Land on the fortress deck"},
	&"m3_obj_docks": {"de": "Räume die äußeren Docks", "en": "Clear the outer docks"},
	&"m3_obj_bridge": {"de": "Gleite von Insel zu Insel zum Innenhof", "en": "Glide island to island to the courtyard"},
	&"m3_obj_courtyard": {"de": "Erobere den Innenhof", "en": "Take the courtyard"},
	&"m3_obj_finale": {"de": "Gleite zur Finale-Plattform: Crimson Claw und Blue Rapier warten", "en": "Defeat Crimson Claw and Blue Rapier"},
	&"wave_next": {"de": "Nächste Welle!", "en": "Next wave!"},
}

static func get_text(key: StringName, lang: String = "de") -> String:
	var e: Dictionary = TEXTS.get(key, {})
	return e.get(lang, String(key))
