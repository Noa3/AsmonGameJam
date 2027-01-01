class_name MusicDirector
extends Node
## Plays what MusicRules decides (GDD §11.1). One looping AudioStreamSynchronized per theme
## (stems stay in sync); themes cross-fade on the next bar, stems fade with intensity.
## Never changes gameplay: it only reads the situation handed to it.

const FADE_TIME := 1.2
const STEM_FADE := 1.5
const STINGER_DIR := "res://assets/audio/music/"

var rules := MusicRules.new()
var music_set: MusicSet
var situation: Dictionary = {}
var muted_low_ap_db := -9.0

var _players: Dictionary = {}       ## theme -> AudioStreamPlayer
var _levels: Dictionary = {}        ## theme -> Array[float] current stem volume (0..1)
var _current: StringName = &""
var _pending: StringName = &""
var _stinger_player: AudioStreamPlayer
var _cue_player: AudioStreamPlayer
var _music_bus := &"Music"
var loaded_themes := 0
var _last_remaining := 999.0

func _ready() -> void:
	if music_set == null:
		music_set = MusicSet.default_set()
	_music_bus = &"Music" if AudioServer.get_bus_index(&"Music") >= 0 else &"Master"
	_stinger_player = AudioStreamPlayer.new()
	_stinger_player.bus = _music_bus
	add_child(_stinger_player)
	_cue_player = AudioStreamPlayer.new()
	_cue_player.bus = _music_bus
	add_child(_cue_player)
	for theme in music_set.themes:
		_build_theme(theme)
	rules.stinger.connect(_on_stinger)

func _build_theme(theme: StringName) -> void:
	var def: Dictionary = music_set.themes[theme]
	if def.has("track"):
		var tpath := "%s/%s.ogg" % [music_set.track_folder, def["track"]]
		if ResourceLoader.exists(tpath):
			var ts := load(tpath) as AudioStreamOggVorbis
			if ts != null:
				ts.loop = true
				var tp := AudioStreamPlayer.new()
				tp.stream = ts
				tp.bus = _music_bus
				tp.volume_db = -80.0
				add_child(tp)
				_players[theme] = tp
				_levels[theme] = [1.0] as Array[float]
				loaded_themes += 1
		return
	var sync := AudioStreamSynchronized.new()
	var stems: Array = def["stems"]
	sync.stream_count = stems.size()
	var ok := 0
	for i in stems.size():
		var path := "%s/%s.ogg" % [music_set.folder, stems[i]]
		if ResourceLoader.exists(path):
			var st := load(path) as AudioStreamOggVorbis
			if st != null:
				st.loop = true
				sync.set_sync_stream(i, st)
				sync.set_sync_stream_volume(i, -80.0)
				ok += 1
	if ok == 0:
		return
	var p := AudioStreamPlayer.new()
	p.stream = sync
	p.bus = _music_bus
	p.volume_db = -80.0
	add_child(p)
	_players[theme] = p
	var lv: Array[float] = []
	lv.resize(stems.size())
	lv.fill(0.0)
	_levels[theme] = lv
	loaded_themes += 1

func _process(delta: float) -> void:
	rules.update(situation, delta)
	var theme: StringName = MusicSet.STATE_THEME[rules.state]
	if theme != _current and theme != _pending:
		_pending = theme
	_step_crossfade(delta)
	_step_stems(delta)

func bar_remaining(theme: StringName) -> float:
	var p: AudioStreamPlayer = _players.get(theme)
	if p == null or not p.playing:
		return 0.0
	var bar := music_set.bar_seconds(theme)
	return bar - fposmod(p.get_playback_position(), bar)

func _step_crossfade(delta: float) -> void:
	# switch on the next bar of the playing theme (or at once if nothing plays)
	if _pending != &"" and _pending != _current:
		var wait := bar_remaining(_current) if _current != &"" else 0.0
		# playback position moves in mixer chunks (~46 ms): also treat a jump up as "bar wrapped"
		var wrapped := wait > _last_remaining + 0.001
		_last_remaining = wait
		if wait <= maxf(delta * 1.5, 0.06) or wrapped or _current == &"":
			_switch_to(_pending)
	var low := muted_low_ap_db if rules.low_ap else 0.0
	for theme in _players:
		var p: AudioStreamPlayer = _players[theme]
		var target := (0.0 + low) if theme == _current else -80.0
		p.volume_db = move_toward(p.volume_db, target, delta * 80.0 / FADE_TIME)
		if theme != _current and p.playing and p.volume_db <= -79.0:
			p.stop()

func _switch_to(theme: StringName) -> void:
	_current = theme
	_last_remaining = 999.0
	_pending = &""
	var p: AudioStreamPlayer = _players.get(theme)
	if p != null and not p.playing:
		p.play()

func _step_stems(delta: float) -> void:
	for theme in _players:
		var p: AudioStreamPlayer = _players[theme]
		var sync := p.stream as AudioStreamSynchronized
		if sync == null:
			continue   # finished track: nothing to fade
		var target: Array[float] = music_set.stem_levels(theme, rules.state, rules.intensity)
		var lv: Array[float] = _levels[theme]
		for i in lv.size():
			var goal := target[i] if theme == _current else 0.0
			lv[i] = move_toward(lv[i], goal, delta / STEM_FADE)
			sync.set_sync_stream_volume(i, linear_to_db(maxf(lv[i], 0.0001)))

func _on_stinger(kind: StringName) -> void:
	var path := "%sstinger_%s.ogg" % [STINGER_DIR, kind]
	if ResourceLoader.exists(path):
		_stinger_player.stream = load(path)
		_stinger_player.play()

func play_cue(kind: StringName) -> void:   ## &"victory", &"defeat"
	var path := "%scue_%s.ogg" % [STINGER_DIR, kind]
	if ResourceLoader.exists(path):
		_cue_player.stream = load(path)
		_cue_player.play()

func current_theme() -> StringName:
	return _current
