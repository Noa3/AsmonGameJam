class_name IntroScript
extends RefCounted
## The boarding cutscene as pure data (GDD §9.1 steps 1-3 plus the bay opening of step 4).
## IntroCinematic plays it; tests check it. Each shot: which space the camera lives in
## ("ship" = relative to the moving airship, "hangar" = hangar set), duration, camera path,
## look-at path, field of view and the caption. Keep the total under 20 s: it is skippable,
## but a streamer should never have to.

const SHOTS: Array[Dictionary] = [
	{"id": "establish", "space": "ship", "dur": 4.5,
		"cam_from": Vector3(-46, -22, 80), "cam_to": Vector3(-34, -6, 50),
		"look_from": Vector3(0, 6, 10), "look_to": Vector3(0, 8, -5),
		"fov_from": 55.0, "fov_to": 50.0,
		"caption": "SECTOR 07 — THE VALLEY OF THE SWORD", "beat": "engines"},
	{"id": "flyby", "space": "ship", "dur": 3.5,
		"cam_from": Vector3(-26, 2, -40), "cam_to": Vector3(-26, 4, 44),
		"look_from": Vector3(-5, 2, -30), "look_to": Vector3(-5, 0, 44),
		"fov_from": 62.0, "fov_to": 62.0, "caption": "", "beat": ""},
	{"id": "hangar", "space": "hangar", "dur": 4.0,
		"cam_from": Vector3(-9, 1.2, -17), "cam_to": Vector3(-5, 2.0, -14),
		"look_from": Vector3(0, 3, -6), "look_to": Vector3(0, 3.5, -6),
		"fov_from": 60.0, "fov_to": 52.0,
		"caption": "Kite. Klinge is fueled and ready.", "beat": "hangar"},
	{"id": "board", "space": "hangar", "dur": 2.6,
		"cam_from": Vector3(-3.5, 3.4, -12), "cam_to": Vector3(-2.4, 3.6, -10),
		"look_from": Vector3(0, 3.3, -6), "look_to": Vector3(0, 3.3, -6),
		"fov_from": 45.0, "fov_to": 40.0, "caption": "", "beat": "hatch"},
	{"id": "launch", "space": "hangar", "dur": 3.2,
		"cam_from": Vector3(0, 2.8, -14), "cam_to": Vector3(0, 3.0, -10.5),
		"look_from": Vector3(0, 3, 6), "look_to": Vector3(0, 2.5, 20),
		"fov_from": 70.0, "fov_to": 78.0, "caption": "", "beat": "bay_open"},
]

static func total_duration() -> float:
	var t := 0.0
	for s in SHOTS:
		t += s["dur"]
	return t

## Returns {"index": i, "k": 0..1 progress inside that shot, "start": time the shot began}.
static func shot_at(t: float) -> Dictionary:
	var start := 0.0
	for i in SHOTS.size():
		var d: float = SHOTS[i]["dur"]
		if t < start + d:
			return {"index": i, "k": clampf((t - start) / d, 0.0, 1.0), "start": start}
		start += d
	return {"index": SHOTS.size() - 1, "k": 1.0, "start": start - SHOTS[SHOTS.size() - 1]["dur"]}

static func smooth(k: float) -> float:
	return k * k * (3.0 - 2.0 * k)
