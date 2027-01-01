class_name SFXPool
extends Node3D
## Voice pool (GDD §11, Task 5.2): 32 AudioStreamPlayer3D, priority based stealing, ±5 % pitch,
## alternating variants (sample name "hit_light" -> hit_light_1..N).
## Priority: boss SFX > player hit > player attack > enemy mob.

enum Priority { MOB = 0, PLAYER_ATTACK = 1, PLAYER_HIT = 2, BOSS = 3 }

const VOICES := 32
const SFX_DIR := "res://assets/audio/sfx/"

var _players: Array[AudioStreamPlayer3D] = []
var _prio: Array[int] = []
var _started: Array[int] = []          ## Time.get_ticks_usec of each voice start
var _cache: Dictionary = {}            ## base name -> Array[AudioStream]
var _alt: Dictionary = {}              ## base name -> next variant index
var _rng := RandomNumberGenerator.new()
var bus: StringName = &"Master"
var played := 0
var stolen := 0
var dropped := 0

func _ready() -> void:
	_rng.randomize()
	for i in VOICES:
		var p := AudioStreamPlayer3D.new()
		p.bus = bus
		p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_PHYSICS_STEP
		p.max_distance = 120.0
		p.unit_size = 8.0
		add_child(p)
		_players.append(p)
		_prio.append(0)
		_started.append(0)

func busy_count() -> int:
	var n := 0
	for p in _players:
		if p.playing:
			n += 1
	return n

## Returns the player used, or null if dropped.
func play(sample: StringName, pos: Vector3, priority: int = Priority.PLAYER_ATTACK, volume_db: float = 0.0, pitch: float = 1.0) -> AudioStreamPlayer3D:
	var stream := _pick_stream(sample)
	if stream == null:
		return null
	var idx := _pick_voice(priority)
	if idx < 0:
		dropped += 1
		return null
	var p := _players[idx]
	p.stop()
	p.stream = stream
	p.global_position = pos
	p.volume_db = volume_db
	p.pitch_scale = pitch * _rng.randf_range(0.95, 1.05)
	p.play()
	_prio[idx] = priority
	_started[idx] = Time.get_ticks_usec()
	played += 1
	return p

## Free voice first; else steal the lowest-priority (oldest on ties) voice that is not
## more important than the newcomer; else -1 (drop the newcomer).
func _pick_voice(priority: int) -> int:
	for i in VOICES:
		if not _players[i].playing:
			return i
	var best := -1
	for i in VOICES:
		if _prio[i] > priority:
			continue
		if best < 0 or _prio[i] < _prio[best] or (_prio[i] == _prio[best] and _started[i] < _started[best]):
			best = i
	if best >= 0:
		stolen += 1
	return best

func _pick_stream(sample: StringName) -> AudioStream:
	if not _cache.has(sample):
		var list: Array[AudioStream] = []
		var single := SFX_DIR + String(sample) + ".wav"
		if ResourceLoader.exists(single):
			list.append(load(single))
		else:
			var i := 1
			while ResourceLoader.exists("%s%s_%d.wav" % [SFX_DIR, sample, i]):
				list.append(load("%s%s_%d.wav" % [SFX_DIR, sample, i]))
				i += 1
		_cache[sample] = list
		_alt[sample] = 0
	var l: Array = _cache[sample]
	if l.is_empty():
		return null
	var k: int = _alt[sample]
	_alt[sample] = (k + 1) % l.size()
	return l[k]

## Loops a WAV stream in code (our generated WAVs carry no loop marker).
static func make_looping(stream: AudioStreamWAV) -> AudioStreamWAV:
	var s := stream.duplicate() as AudioStreamWAV
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD
	s.loop_begin = 0
	s.loop_end = s.data.size() / 2
	return s
