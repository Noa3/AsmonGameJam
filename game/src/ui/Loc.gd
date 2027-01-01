class_name Loc
extends RefCounted
## All player-facing UI strings (GDD §13: every string goes through tr("KEY")).
## Keys -> [en, de]. Add a language by adding a column and a locale in LOCALES.
## Built into Translation objects at runtime, so no editor import step is needed.

const LOCALES: Array[String] = ["en", "de"]

const S := {
	# --- HUD
	"HUD_AP": ["AP", "AP"],
	"HUD_THRUST": ["THRUST", "SCHUB"],
	"HUD_MANA": ["MANA", "MANA"],
	"HUD_KO": ["K.O.", "K.O."],
	"HUD_GOAL": ["GOAL", "ZIEL"],
	"HUD_COMBO": ["COMBO x{n}", "KOMBO x{n}"],
	"HUD_GEL": ["AETHER GEL", "ÄTHER-GEL"],
	"HUD_REPAIR": ["Repair", "Reparieren"],
	"HUD_REPAIRING": ["Repairing…", "Repariere…"],
	"HUD_HOLD": ["Hold", "Halten"],
	"HUD_SECTOR": ["SECTOR {n}", "SEKTOR {n}"],
	"HUD_NEW_GOAL": ["New goal", "Neues Ziel"],
	"HUD_PARRY": ["PARRY", "PARIEREN"],
	"HUD_PAUSED": ["PAUSED", "PAUSE"],
	"HUD_LOW_AP": ["ARMOR CRITICAL", "PANZERUNG KRITISCH"],
	# --- part names and conditions
	"PART_HELM": ["Helm", "Helm"],
	"PART_TORSO": ["Torso", "Torso"],
	"PART_L_SHOULDER": ["Left shoulder", "Linke Schulter"],
	"PART_R_SHOULDER": ["Right shoulder", "Rechte Schulter"],
	"PART_L_ARM": ["Left arm", "Linker Arm"],
	"PART_R_ARM": ["Right arm", "Rechter Arm"],
	"PART_L_LEG": ["Left leg", "Linkes Bein"],
	"PART_R_LEG": ["Right leg", "Rechtes Bein"],
	"COND_DAMAGED": ["{part} damaged", "{part} beschädigt"],
	"COND_BROKEN": ["{part} destroyed", "{part} zerstört"],
	"TOAST_REPAIRED": ["All parts repaired. Gel left: {n}", "Alle Teile repariert. Gel übrig: {n}"],
	"TOAST_NO_GEL": ["No Aether Gel left", "Kein Äther-Gel mehr"],
	"TOAST_NOTHING": ["Nothing to repair", "Nichts zu reparieren"],
	"TOAST_REPAIR_CANCEL": ["Repair interrupted", "Reparatur unterbrochen"],
	"TOAST_CHECKPOINT": ["Checkpoint saved", "Checkpoint gespeichert"],
	# --- first-play hints (GDD §9). {key} placeholders are filled with the current input label.
	"HINT_THRUST": ["Hold {thrust} to fire your thrusters", "Halte {thrust}, um die Triebwerke zu zünden"],
	"HINT_GLIDE": ["Keep holding {thrust} to glide. Move to steer.", "Halte {thrust} weiter, um zu gleiten. Bewege dich zum Steuern."],
	"HINT_BOOST": ["Hold {boost} while flying to boost forward", "Halte {boost} im Flug, um nach vorn zu beschleunigen"],
	"HINT_LIGHT": ["Press {light} for a light attack", "Drücke {light} für einen leichten Angriff"],
	"HINT_HEAVY": ["Press {heavy} for a heavy attack. Mix light and heavy for combos.", "Drücke {heavy} für einen schweren Angriff. Mische leicht und schwer für Kombos."],
	"HINT_REPAIR": ["A part is damaged. Hold {repair} on the ground to repair all parts.", "Ein Teil ist beschädigt. Halte {repair} am Boden, um alle Teile zu reparieren."],
	# --- menus
	"MENU_TITLE": ["AEGIS", "AEGIS"],
	"MENU_SUBTITLE": ["The Thirteenth Strike", "Der dreizehnte Schlag"],
	"MENU_CONTINUE": ["Continue", "Weiterspielen"],
	"MENU_NEW_GAME": ["New game", "Neues Spiel"],
	"MENU_START": ["Start", "Start"],
	"MENU_SETTINGS": ["Settings", "Einstellungen"],
	"MENU_QUIT": ["Quit", "Beenden"],
	"MENU_RESUME": ["Resume", "Fortsetzen"],
	"MENU_RESTART_CP": ["Restart from checkpoint", "Ab Checkpoint neu starten"],
	"MENU_MAIN": ["Main menu", "Hauptmenü"],
	"MENU_BACK": ["Back", "Zurück"],
	"MENU_CONFIRM_NEW": ["This replaces your saved progress. Start a new game?", "Das ersetzt deinen gespeicherten Fortschritt. Neues Spiel starten?"],
	"MENU_YES": ["Yes, start over", "Ja, neu beginnen"],
	"MENU_NO": ["Cancel", "Abbrechen"],
	"MENU_CONFIRM_MAIN": ["Leave to the main menu? Progress since the last checkpoint is lost.", "Zum Hauptmenü? Fortschritt seit dem letzten Checkpoint geht verloren."],
	"MENU_CONTROLS_KB": ["Move WASD · Thrust Space · Boost Shift · Light LMB · Heavy RMB · Special Q · Repair R · Pause Esc", "Bewegen WASD · Schub Leertaste · Boost Shift · Leicht LMT · Schwer RMT · Spezial Q · Reparatur R · Pause Esc"],
	"MENU_CONTROLS_PAD": ["Move L-stick · Thrust A · Boost L3 · Light X · Heavy Y · Special B · Repair D-pad down · Pause Start", "Bewegen L-Stick · Schub A · Boost L3 · Leicht X · Schwer Y · Spezial B · Reparatur Kreuz unten · Pause Start"],
	# --- settings
	"SET_LANGUAGE": ["Language", "Sprache"],
	"SET_MASTER": ["Master volume", "Gesamtlautstärke"],
	"SET_MUSIC": ["Music volume", "Musiklautstärke"],
	"SET_SFX": ["Effects volume", "Effektlautstärke"],
	"SET_UI_SCALE": ["Interface size", "Oberflächengröße"],
	"SET_COLORBLIND": ["Colorblind-friendly colors", "Farbenblind-freundliche Farben"],
	"SET_MOTION": ["Motion comfort (less camera shake)", "Bewegungskomfort (weniger Kamerawackeln)"],
	"SET_HINTS": ["Show tips", "Hinweise anzeigen"],
	"SET_SUBTITLES": ["Subtitles", "Untertitel"],
	"SET_FULLSCREEN": ["Fullscreen", "Vollbild"],
	"SET_RESOLUTION": ["Window size", "Fenstergröße"],
	"SET_QUALITY": ["Quality", "Qualität"],
	"SET_RESET_TIPS": ["Show all tips again", "Alle Hinweise erneut zeigen"],
	"QUALITY_LOW": ["Low", "Niedrig"],
	"QUALITY_MEDIUM": ["Medium", "Mittel"],
	"QUALITY_HIGH": ["High", "Hoch"],
	"QUALITY_ULTRA": ["Ultra", "Ultra"],
	"LANG_EN": ["English", "English"],
	"LANG_DE": ["Deutsch", "Deutsch"],
	# --- boss reward choice + workshop
	"REWARD_TITLE": ["Choose your reward", "Wähle deine Belohnung"],
	"REWARD_SUB": ["Pick ONE part. It works only while equipped. Your choice is final.", "Wähle EIN Teil. Es wirkt nur, solange es ausgerüstet ist. Die Wahl ist endgültig."],
	"REWARD_TAKE": ["Take this part", "Dieses Teil nehmen"],
	"REWARD_SLOT": ["Slot: {slot}", "Platz: {slot}"],
	"REWARD_boss_stomper_leg": ["Hammer Slam", "Hammerschlag"],
	"REWARD_boss_updraft_leg": ["Updraft", "Aufwind"],
	"REWARD_boss_ember_arm": ["Ember Blade", "Glutklinge"],
	"REWARD_boss_boiler_torso": ["Boiler Pressure", "Kesseldruck"],
	"REWARD_boss_spark_shoulder": ["Last Spark", "Letzter Funke"],
	"REWARD_boss_dance_arm": ["Blade Dance", "Klingentanz"],
	"REWARD_DESC_boss_stomper_leg": ["Landing from height sends out a shockwave that knocks down small enemies.", "Eine Landung aus der Höhe sendet eine Druckwelle, die kleine Gegner umwirft."],
	"REWARD_DESC_boss_updraft_leg": ["The first second of every launch costs no THRUST.", "Die erste Sekunde jedes Starts kostet keinen SCHUB."],
	"REWARD_DESC_boss_ember_arm": ["Heavy attacks set enemies on fire.", "Schwere Angriffe setzen Gegner in Brand."],
	"REWARD_DESC_boss_boiler_torso": ["THRUST slowly refills while gliding.", "SCHUB füllt sich beim Gleiten langsam wieder auf."],
	"REWARD_DESC_boss_spark_shoulder": ["Once per mission, survive a deadly hit with a sliver of AP.", "Einmal pro Mission: überlebe einen tödlichen Treffer mit einem Rest AP."],
	"REWARD_DESC_boss_dance_arm": ["A perfect parry or dodge refunds the next attack's cost and speeds up the combo.", "Ein perfektes Parieren oder Ausweichen erstattet die Kosten des nächsten Angriffs und beschleunigt die Kombo."],
	"WS_TITLE": ["Workshop", "Werkstatt"],
	"WS_PARTS": ["Parts", "Teile"],
	"WS_COLORS": ["Colors", "Farben"],
	"WS_PRIMARY": ["Main color", "Hauptfarbe"],
	"WS_ACCENT": ["Accent color", "Akzentfarbe"],
	"WS_STANDARD": ["Standard part", "Standardteil"],
	"WS_EQUIPPED": ["equipped", "ausgerüstet"],
	"WS_EQUIP": ["Equip", "Ausrüsten"],
	"WS_NO_BOSS_PARTS": ["No special part for this slot yet. Defeat a boss to earn one.", "Noch kein Spezialteil für diesen Platz. Besiege einen Boss, um eins zu bekommen."],
	"WS_PICK_SLOT": ["Select a slot", "Wähle einen Platz"],
	"WS_MECH": ["Mech", "Mech"],
	"MECH_klinge": ["Klinge · Duelist", "Klinge · Duellantin"],
	"MECH_falke": ["Falke · Skirmisher", "Falke · Plänklerin"],
	"MECH_bastion": ["Bastion · Siege tank", "Bastion · Belagerungspanzer"],
	"MENU_WORKSHOP": ["Workshop", "Werkstatt"],
	# --- controls
	"MENU_CONTROLS": ["Controls", "Steuerung"],
	"CTRL_KEYBOARD": ["Keyboard / mouse", "Tastatur / Maus"],
	"CTRL_GAMEPAD": ["Gamepad", "Gamepad"],
	"CTRL_PRESS": ["Press a key…", "Taste drücken…"],
	"CTRL_PRESS_PAD": ["Press a button…", "Knopf drücken…"],
	"CTRL_STICK": ["Stick", "Stick"],
	"CTRL_RESET": ["Reset to defaults", "Standard wiederherstellen"],
	"CTRL_HINT": ["Select a field, then press the new key or button. Esc cancels.", "Feld wählen, dann neue Taste oder Knopf drücken. Esc bricht ab."],
	"ACT_move_forward": ["Move forward", "Vorwärts"],
	"ACT_move_back": ["Move back", "Rückwärts"],
	"ACT_move_left": ["Move left", "Links"],
	"ACT_move_right": ["Move right", "Rechts"],
	"ACT_thrust": ["Thrust / glide", "Schub / Gleiten"],
	"ACT_boost": ["Boost", "Boost"],
	"ACT_attack_light": ["Light attack", "Leichter Angriff"],
	"ACT_attack_heavy": ["Heavy attack", "Schwerer Angriff"],
	"ACT_special": ["Special", "Spezial"],
	"ACT_repair": ["Repair", "Reparieren"],
	"ACT_camera_recenter": ["Recenter camera", "Kamera zentrieren"],
	"ACT_pause": ["Pause", "Pause"],
}

static var _installed := false

static func install() -> void:
	if _installed:
		return
	_installed = true
	for i in LOCALES.size():
		var t := Translation.new()
		t.locale = LOCALES[i]
		for key: String in S:
			t.add_message(key, S[key][i])
		TranslationServer.add_translation(t)

## Localized text with {name} placeholders filled from `args`.
static func t(key: String, args: Dictionary = {}) -> String:
	var s := TranslationServer.translate(key)
	return s.format(args) if not args.is_empty() else s
