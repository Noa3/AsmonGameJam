class_name SkyStage
extends RefCounted
## Shared placeholder sky for title, intro and drop: warm, slightly overcast (GDD §2),
## plus cheap cloud decks. Real art replaces the materials later, the API stays.

static func build(parent: Node, fog_density: float = 0.0009) -> DirectionalLight3D:
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.30, 0.48, 0.76)
	sky_mat.sky_horizon_color = Color(0.93, 0.79, 0.64)
	sky_mat.ground_horizon_color = Color(0.93, 0.79, 0.64)
	sky_mat.ground_bottom_color = Color(0.45, 0.5, 0.6)
	sky_mat.sun_angle_max = 30.0
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.fog_enabled = true
	env.fog_light_color = Color(0.88, 0.80, 0.72)
	env.fog_density = fog_density
	env.glow_enabled = true
	env.glow_intensity = 0.6
	var we := WorldEnvironment.new()
	we.environment = env
	parent.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38.0, 35.0, 0.0)
	sun.light_color = Color(1.0, 0.92, 0.80)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 220.0
	parent.add_child(sun)
	return sun

## A deck of soft cloud clusters at height `y`, spread over `radius` around `center`.
static func add_clouds(parent: Node3D, center: Vector3, radius: float, count: int, rng_seed: int = 7) -> Node3D:
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var deck := Node3D.new()
	deck.name = "CloudDeck"
	parent.add_child(deck)
	deck.global_position = center
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.97, 0.94, 0.90)
	mat.roughness = 1.0
	mat.emission_enabled = true
	mat.emission = Color(0.55, 0.52, 0.5)
	var mesh := SphereMesh.new()
	mesh.radius = 1.0
	mesh.height = 2.0
	mesh.radial_segments = 12
	mesh.rings = 6
	mesh.material = mat
	for i in count:
		var cluster := Node3D.new()
		var a := rng.randf() * TAU
		var d := sqrt(rng.randf()) * radius
		cluster.position = Vector3(cos(a) * d, rng.randf_range(-10.0, 10.0), sin(a) * d)
		deck.add_child(cluster)
		var size := rng.randf_range(35.0, 90.0)
		for j in rng.randi_range(3, 6):
			var m := MeshInstance3D.new()
			m.mesh = mesh
			m.scale = Vector3(size * rng.randf_range(0.5, 1.0), size * rng.randf_range(0.18, 0.3), size * rng.randf_range(0.5, 1.0))
			m.position = Vector3(rng.randf_range(-size, size), rng.randf_range(-4.0, 6.0), rng.randf_range(-size, size)) * 0.8
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			cluster.add_child(m)
	return deck
