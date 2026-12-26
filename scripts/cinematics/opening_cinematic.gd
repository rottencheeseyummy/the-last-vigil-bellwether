class_name OpeningCinematic
extends Cinematic
## Rain, the road, the house, the porch. It ends where the player begins.

const BASE := Vector3(0, 0, 6.4)


func play(host: Node) -> void:
	_begin(host)
	var set_root := Node3D.new()
	add_child(set_root)
	set_root.global_position = BASE
	_dress(set_root)
	AudioManager.ambience("amb_rain_exterior", 1.0, 0.0)
	AudioManager.music("mus_opening", 1.5, -5.0)
	_lightning(set_root)
	var hud := GameManager.hud
	_lines()
	hud.fade_in(3.0)
	await shot(BASE + Vector3(-2.6, 1.5, 66), BASE + Vector3(0, 9, 0), BASE + Vector3(-1.2, 1.7, 48), BASE + Vector3(0, 8, 0), 13.0, 40, 42)
	await shot(BASE + Vector3(-1.2, 1.7, 42), BASE + Vector3(0, 6, 0), BASE + Vector3(0.6, 1.7, 17), BASE + Vector3(0, 4.5, 0), 14.0, 46, 52)
	await shot(BASE + Vector3(0.3, 1.65, 13), BASE + Vector3(0, 2.4, 0), BASE + Vector3(0, 1.62, 1.6), BASE + Vector3(0, 1.6, -6), 10.0, 54, 66)
	AudioManager.play("door_heavy_open", -2.0)
	await hud.fade_out(1.2 if not skipped else 0.3)
	AudioManager.ambience("amb_entrance", 1.5)
	set_root.queue_free()
	_finish()


func _lines() -> void:
	var hud := GameManager.hud
	await pause(4.0)
	if skipped or not is_inside_tree(): return
	await hud.say("", "The advertisement asked for somebody quiet, without family, for seven nights.", "", 6.0)
	await pause(4.0)
	if skipped or not is_inside_tree(): return
	await hud.say("", "Nobody in the town would tell me the way. They only asked whether I had already signed.", "", 6.5)


func _dress(root: Node3D) -> void:
	var facade := Assets.prop("house_facade")
	root.add_child(facade)
	for x: float in [-6.0, 6.0]:
		var pillar := Assets.prop("gate_pillar")
		root.add_child(pillar)
		pillar.position = Vector3(x, 0, 47)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(160, 110)
	ground.mesh = plane
	var wet := Assets.material("stone_floor")
	ground.material_override = wet
	ground.position = Vector3(0, -0.02, 48)
	root.add_child(ground)
	var moon := DirectionalLight3D.new()
	moon.name = "Moon"
	moon.light_color = Color(0.48, 0.58, 0.8)
	moon.light_energy = 0.22
	moon.rotation_degrees = Vector3(-38, 32, 0)
	moon.shadow_enabled = true
	root.add_child(moon)
	for spec: Array in [[Vector3(-2.2, 3.4, 1.4), 2.4], [Vector3(2.2, 3.4, 1.4), 2.4], [Vector3(0, 2.6, 4.2), 1.0]]:
		var lamp := OmniLight3D.new()
		lamp.light_color = Color(1.0, 0.7, 0.42)
		lamp.light_energy = spec[1]
		lamp.omni_range = 11.0
		lamp.shadow_enabled = true
		root.add_child(lamp)
		lamp.position = spec[0]
	var rain := GPUParticles3D.new()
	rain.amount = 6000
	rain.lifetime = 1.1
	rain.preprocess = 1.0
	rain.visibility_aabb = AABB(Vector3(-40, -20, -40), Vector3(80, 50, 80))
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(16, 1, 16)
	m.direction = Vector3(0.08, -1, 0)
	m.spread = 1.5
	m.initial_velocity_min = 13.0
	m.initial_velocity_max = 16.0
	rain.process_material = m
	var streak := QuadMesh.new()
	streak.size = Vector2(0.008, 0.42)
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.62, 0.7, 0.82, 0.13)
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	# A drop right in front of the lens would be drawn as a white bar.
	mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	mat.distance_fade_min_distance = 2.0
	mat.distance_fade_max_distance = 6.0
	streak.material = mat
	rain.draw_pass_1 = streak
	cam.add_child(rain)
	rain.position = Vector3(0, 9, -10)


func _lightning(root: Node3D) -> void:
	var flash := DirectionalLight3D.new()
	flash.light_color = Color(0.75, 0.83, 1.0)
	flash.light_energy = 0.0
	flash.rotation_degrees = Vector3(-24, -50, 0)
	flash.shadow_enabled = true
	root.add_child(flash)
	var calm: bool = SettingsManager.get_value("reduce_flashing")
	for delay: float in [8.5, 13.0, 9.0]:
		await pause(delay)
		if skipped or not is_instance_valid(flash):
			return
		var t := flash.create_tween()
		if calm:
			t.tween_property(flash, "light_energy", 0.5, 0.8)
			t.tween_property(flash, "light_energy", 0.0, 1.4)
		else:
			t.tween_property(flash, "light_energy", 2.6, 0.05)
			t.tween_property(flash, "light_energy", 0.5, 0.09)
			t.tween_property(flash, "light_energy", 1.8, 0.05)
			t.tween_property(flash, "light_energy", 0.0, 0.6)
		Weather.flash(flash)
		AudioManager.play("oneshot_thunder_*", -3.0)
