class_name ThrusterAudio
extends AudioStreamPlayer3D
## Continuous thruster loop on a mech (GDD §11 / Task 5.3). Volume and pitch follow the
## flight state and the THRUST bar. Attach as child of a MechBody.

const LOOP := "res://assets/audio/sfx/thruster_loop.wav"

var mech: MechBody
var level := 0.0     ## 0..1 what the sound currently reflects (smoothed)

static func target_level(state: int, thrust_frac: float) -> float:
	match state:
		MechBody.State.BOOST:
			return 1.0
		MechBody.State.LAUNCH:
			return 0.8
		MechBody.State.GLIDE:
			return 0.35
		MechBody.State.HOVER:
			return 0.5
	return 0.0

static func pitch_for(lvl: float, thrust_frac: float) -> float:
	# rises with boost, sags slightly when the bar runs dry
	return lerpf(0.75, 1.55, lvl) * lerpf(0.85, 1.0, clampf(thrust_frac * 4.0, 0.0, 1.0))

func _ready() -> void:
	mech = get_parent() as MechBody
	doppler_tracking = DOPPLER_TRACKING_PHYSICS_STEP
	max_distance = 150.0
	unit_size = 12.0
	volume_db = -80.0
	if ResourceLoader.exists(LOOP):
		stream = SFXPool.make_looping(load(LOOP))
		play()

func _physics_process(delta: float) -> void:
	if mech == null:
		return
	var frac := mech.thrust / maxf(mech.max_thrust, 1.0)
	var tgt := target_level(mech.state, frac)
	level = move_toward(level, tgt, delta * (6.0 if tgt > level else 2.5))
	pitch_scale = pitch_for(level, frac)
	volume_db = linear_to_db(maxf(level, 0.0001)) - 6.0 if level > 0.01 else -80.0
