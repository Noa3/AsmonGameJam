class_name MusicSet
extends Resource
## One mission's music (GDD §11.1: "each mission has its own music set resource").
## themes: theme name -> {bpm, beats_per_bar, bars, stems: [file names without .ogg]}.
## Stem i is faded in when intensity passes layer_thresholds[i].

@export var folder: String = "res://assets/audio/music"
@export var track_folder: String = "res://assets/audio/music/tracks"
@export var themes: Dictionary = {}
@export var layer_thresholds: Array[float] = [0.0, 0.2, 0.4, 0.6, 0.8]

## Which theme plays for which state.
const STATE_THEME := {
	MusicRules.State.HANGAR: &"hangar",
	MusicRules.State.EXPLORATION: &"explore",
	MusicRules.State.FLIGHT: &"explore",
	MusicRules.State.TENSION: &"explore",
	MusicRules.State.COMBAT: &"combat",
	MusicRules.State.BOSS_1: &"boss",
	MusicRules.State.BOSS_2: &"boss",
	MusicRules.State.VICTORY: &"explore",
	MusicRules.State.DEFEAT: &"hangar",
	MusicRules.State.CUTSCENE: &"hangar",
}

## Stem layers a state adds on top of the theme's base layer (Tension pulse, Flight soar).
const STATE_EXTRA_LAYERS := {
	MusicRules.State.TENSION: 2,
	MusicRules.State.FLIGHT: 3,
}

## Mission 1 placeholder: finished AI tracks (ACE-Step), one file per theme, no layers.
## Falls back to the procedural stem set when a track file is missing.
static func default_set() -> MusicSet:
	var s := MusicSet.new()
	s.themes = {
		&"hangar": {"bpm": 80.0, "beats_per_bar": 4, "bars": 0, "track": "hangar", "stems": ["hangar"]},
		&"explore": {"bpm": 100.0, "beats_per_bar": 4, "bars": 0, "track": "explore", "stems": ["explore"]},
		&"combat": {"bpm": 150.0, "beats_per_bar": 4, "bars": 0, "track": "combat", "stems": ["combat"]},
		&"boss": {"bpm": 170.0, "beats_per_bar": 4, "bars": 0, "track": "boss", "stems": ["boss"]},
	}
	s.track_folder = "res://assets/audio/music/tracks"
	for t in s.themes:
		if not ResourceLoader.exists("%s/%s.ogg" % [s.track_folder, s.themes[t]["track"]]):
			return stem_set()
	return s

## Procedural layered stems (tools/audio/gen_music.py): 5 synced layers per theme.
static func stem_set() -> MusicSet:
	var s := MusicSet.new()
	var stems := ["pad", "bass", "drums", "melody", "brass"]
	s.themes = {
		&"hangar": {"bpm": 84.0, "beats_per_bar": 4, "bars": 8, "stems": stems.map(func(x): return "hangar_" + x)},
		&"explore": {"bpm": 96.0, "beats_per_bar": 4, "bars": 8, "stems": stems.map(func(x): return "explore_" + x)},
		&"combat": {"bpm": 140.0, "beats_per_bar": 4, "bars": 8, "stems": stems.map(func(x): return "combat_" + x)},
		&"boss": {"bpm": 150.0, "beats_per_bar": 4, "bars": 8, "stems": stems.map(func(x): return "boss_" + x)},
	}
	return s

func bar_seconds(theme: StringName) -> float:
	var t: Dictionary = themes[theme]
	return 60.0 / float(t["bpm"]) * float(t["beats_per_bar"])

## Stem volumes (0..1) for a theme, given state and intensity. Pure, testable.
func stem_levels(theme: StringName, state: int, intensity: float) -> Array[float]:
	var n: int = (themes[theme]["stems"] as Array).size()
	var out: Array[float] = []
	if themes[theme].has("track"):
		out.append(1.0)   # finished track, no layers
		return out
	var extra: int = STATE_EXTRA_LAYERS.get(state, -1)
	var combat_like: bool = state in [MusicRules.State.COMBAT, MusicRules.State.BOSS_1, MusicRules.State.BOSS_2]
	for i in n:
		var on := false
		if combat_like:
			on = i == 0 or intensity >= layer_thresholds[mini(i, layer_thresholds.size() - 1)]
			if theme == &"boss" and state == MusicRules.State.BOSS_2:
				on = true
		elif extra >= 0:
			on = i <= extra
		else:
			on = i <= (2 if theme == &"hangar" else 1)
		out.append(1.0 if on else 0.0)
	return out
