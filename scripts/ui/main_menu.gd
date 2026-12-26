extends Node3D
## Title screen: a slow view through the memorial hall behind the menu.

var _ui: Control
var _main: VBoxContainer
var _cam: Camera3D
var _time := 0.0
var _level: BellwetherLevel


func _ready() -> void:
	GameManager.in_game = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_build_backdrop()
	var layer := CanvasLayer.new()
	add_child(layer)
	_ui = Control.new()
	_ui.theme = UITheme.theme()
	_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_ui)
	var shade := TextureRect.new()
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(0, 0, 0, 0.86), Color(0, 0, 0, 0.0)])
	g.fill_to = Vector2(0.62, 0)
	shade.texture = g
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(shade)
	_show_main()
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(black)
	var t := create_tween()
	t.tween_property(black, "color:a", 0.0, 2.5)
	t.tween_callback(black.queue_free)
	AudioManager.music("mus_menu", 3.0, -4.0)
	AudioManager.ambience("amb_hall", 3.0, -10.0)


func _build_backdrop() -> void:
	var game := Gameplay.new()  # only to reuse the environment recipe
	game._build_environment()
	var env := game.world_env
	game.remove_child(env)
	game.free()
	add_child(env)
	env.environment.ambient_light_energy = 0.24
	_level = BellwetherLevel.new()
	GameManager.level = _level
	add_child(_level)
	for i in range(1, 5):
		_level.light("hall_candle_%d" % i).set_on(true)
	_cam = Camera3D.new()
	_cam.fov = 50
	add_child(_cam)
	_cam.make_current()
	var dust := GPUParticles3D.new()
	dust.amount = 260
	dust.lifetime = 12.0
	dust.preprocess = 10.0
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(7, 3.5, 10)
	m.gravity = Vector3(0, -0.01, 0)
	m.initial_velocity_max = 0.06
	m.spread = 180.0
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 0.1
	dust.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.012, 0.012)
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.albedo_color = Color(1, 0.94, 0.85, 0.4)
	q.material = mat
	dust.draw_pass_1 = q
	dust.position = Vector3(0, 3, -20)
	add_child(dust)


func _process(delta: float) -> void:
	_time += delta
	_cam.position = Vector3(1.8 + sin(_time * 0.05) * 0.5, 1.9 + sin(_time * 0.07) * 0.12, -9.6 - sin(_time * 0.035) * 1.4)
	_cam.look_at(Vector3(-0.8 + sin(_time * 0.04) * 0.5, 2.6, -34))


func _clear() -> void:
	if is_instance_valid(_main):
		_main.queue_free()
	_main = VBoxContainer.new()
	_main.position = Vector2(140, 250)
	_main.add_theme_constant_override("separation", 6)
	_ui.add_child(_main)


func _gap(h: float) -> void:
	var c := Control.new()
	c.custom_minimum_size.y = h
	_main.add_child(c)


func _show_main() -> void:
	_clear()
	_main.add_child(UITheme.label("The Last Vigil", 92))
	_main.add_child(UITheme.label("Seven Nights at Bellwether", 34, UITheme.BRASS, UITheme.italic()))
	_gap(70)
	var go := UITheme.button("Continue", func() -> void: GameManager.continue_game(), 34)
	go.disabled = not SaveManager.has_save()
	var fresh := UITheme.button("New Game", _new_game, 34)
	_main.add_child(go)
	_main.add_child(fresh)
	if int(SaveManager.profile["max_night"]) > 1:
		_main.add_child(UITheme.button("Night Selection", _show_nights, 34))
	_main.add_child(UITheme.button("Settings", _show_settings, 34))
	_main.add_child(UITheme.button("Credits", _show_credits, 34))
	_main.add_child(UITheme.button("Quit", func() -> void: get_tree().quit(), 34))
	(fresh if go.disabled else go).grab_focus()


func _new_game() -> void:
	if not SaveManager.has_save():
		GameManager.new_game()
		return
	_clear()
	_main.add_child(UITheme.label("Begin again?", 54))
	_main.add_child(UITheme.label("The watch that you have recorded will be overwritten.", 26, UITheme.DIM, UITheme.italic()))
	_gap(30)
	_main.add_child(UITheme.button("Begin the first night", func() -> void: GameManager.new_game(), 32))
	_main.add_child(UITheme.button("Back", _show_main, 32))


func _show_nights() -> void:
	_clear()
	_main.add_child(UITheme.label("Night Selection", 54))
	_gap(20)
	for n in range(1, 8):
		if not SaveManager.has_night_start(n):
			continue
		var def: NightDefinition = load("res://resources/nights/night_%d.tres" % n)
		_main.add_child(UITheme.button("%d    %s" % [n, def.title], func() -> void: GameManager.play_night(n), 30))
	_gap(20)
	_main.add_child(UITheme.button("Back", _show_main, 30))


func _show_settings() -> void:
	_main.visible = false
	var s := SettingsMenu.new()
	_ui.add_child(s)
	await s.closed
	s.queue_free()
	_main.visible = true


func _show_credits() -> void:
	_clear()
	_main.add_child(UITheme.label("Credits", 54))
	_gap(10)
	for line: String in ["Story, design, code, models, animation, sound and music", "made for this game with Claude Code, Blender and Python.", "",
			"No third-party models, textures, music or recordings were used.", "All audio is synthesised; see documentation/AUDIO_CREDITS.md.", "",
			"Made with Godot Engine 4.8   -   godotengine.org/license", "Bellwether, Pennsylvania, and everybody buried there are invented."]:
		_main.add_child(UITheme.label(line, 26, UITheme.BONE if line != "" else UITheme.DIM))
	_gap(24)
	_main.add_child(UITheme.button("Back", _show_main, 30))
