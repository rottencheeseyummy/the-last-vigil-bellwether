class_name SmokeCloud
## Censer smoke: a volumetric fog volume that takes light, plus soft particles for visible drift.


static func cloud(radius: float, duration: float) -> Node3D:
	var root := Node3D.new()
	var fog := FogVolume.new()
	fog.size = Vector3(radius * 2.2, 3.2, radius * 2.2)
	fog.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
	var mat := FogMaterial.new()
	mat.density = 0.0
	mat.albedo = Color(0.82, 0.84, 0.86)
	mat.edge_fade = 0.7
	fog.material = mat
	root.add_child(fog)
	var puffs := _particles(46, duration * 0.5, 1.5, radius * 0.55)
	root.add_child(puffs)
	root.ready.connect(func() -> void:
		var t := root.create_tween()
		t.tween_property(mat, "density", 0.24, 2.5)
		t.tween_interval(duration * 0.62)
		t.tween_property(mat, "density", 0.0, duration * 0.24)
		root.create_tween().tween_callback(func() -> void: puffs.emitting = false).set_delay(duration * 0.6))
	return root


static func wisp() -> Node3D:
	return _particles(14, 2.6, 0.14, 0.02)


static func _particles(amount: int, lifetime: float, size: float, spread: float) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = amount
	p.lifetime = lifetime
	p.local_coords = false
	p.randomness = 0.6
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3.ONE * -6.0, Vector3.ONE * 12.0)
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = spread
	m.direction = Vector3.UP
	m.spread = 70.0
	m.gravity = Vector3(0, 0.05, 0)
	m.initial_velocity_min = 0.05
	m.initial_velocity_max = 0.22
	m.angle_min = -180.0
	m.angle_max = 180.0
	m.angular_velocity_min = -9.0
	m.angular_velocity_max = 9.0
	m.scale_min = size * 0.7
	m.scale_max = size * 1.5
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 0.35
	m.turbulence_noise_scale = 1.8
	var ramp := Gradient.new()
	ramp.offsets = PackedFloat32Array([0.0, 0.25, 0.7, 1.0])
	ramp.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.13), Color(1, 1, 1, 0.08), Color(1, 1, 1, 0)])
	var tex := GradientTexture1D.new()
	tex.gradient = ramp
	m.color_ramp = tex
	p.process_material = m
	var quad := QuadMesh.new()
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.vertex_color_use_as_albedo = true
	mat.albedo_color = Color(0.72, 0.74, 0.77)
	mat.albedo_texture = _puff_texture()
	mat.proximity_fade_enabled = true
	mat.proximity_fade_distance = 0.6
	mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	mat.distance_fade_min_distance = 0.25
	mat.distance_fade_max_distance = 1.1
	quad.material = mat
	p.draw_pass_1 = quad
	return p


static var _puff: ImageTexture


static func _puff_texture() -> ImageTexture:
	if _puff:
		return _puff
	var noise := FastNoiseLite.new()
	noise.frequency = 0.018
	noise.fractal_octaves = 5
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var d := Vector2(x - 64, y - 64).length() / 64.0
			var n := noise.get_noise_2d(x, y) * 0.5 + 0.5
			img.set_pixel(x, y, Color(1, 1, 1, clampf((1.0 - smoothstep(0.15, 0.98, d)) * smoothstep(0.2, 0.75, n + (1.0 - d) * 0.25), 0, 1)))
	img.generate_mipmaps()
	_puff = ImageTexture.create_from_image(img)
	return _puff
