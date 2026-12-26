extends Node
## User settings: stored in user://settings.cfg and applied to the renderer, window, audio and input.

signal changed

const PATH := "user://settings.cfg"
const PRESETS := {
	0: {"shadow": 0, "fog": 0, "ao": 0, "reflections": 0, "texture": 0, "aa": 1, "scale": 0.7, "gi": 0},
	1: {"shadow": 1, "fog": 1, "ao": 1, "reflections": 0, "texture": 1, "aa": 2, "scale": 0.85, "gi": 0},
	2: {"shadow": 2, "fog": 2, "ao": 2, "reflections": 1, "texture": 2, "aa": 2, "scale": 1.0, "gi": 1},
	3: {"shadow": 3, "fog": 3, "ao": 3, "reflections": 2, "texture": 2, "aa": 3, "scale": 1.0, "gi": 2},
}
const DEFAULTS := {
	"preset": 2, "shadow": 2, "fog": 2, "ao": 2, "reflections": 1, "texture": 2, "aa": 2, "scale": 1.0, "gi": 1,
	"resolution": "native", "fullscreen": true, "vsync": true, "fps_limit": 0, "brightness": 1.0, "fov": 72.0,
	"vol_Master": 0.9, "vol_Music": 0.75, "vol_Ambience": 0.9, "vol_SFX": 0.95, "vol_Voice": 0.95, "vol_UI": 0.7,
	"sensitivity": 0.35, "invert_y": false, "toggle_crouch": true, "toggle_sprint": false,
	"subtitles": true, "subtitle_size": 1, "subtitle_background": true,
	"reduce_flashing": false, "reduce_motion": false , "high_contrast_prompts": false,
}
const ACTIONS := {
	"move_forward": KEY_W, "move_back": KEY_S, "move_left": KEY_A, "move_right": KEY_D,
	"sprint": KEY_SHIFT, "crouch": KEY_CTRL, "slow_walk": KEY_ALT, "interact": KEY_E, "flashlight": KEY_F,
	"relic_1": KEY_1, "relic_2": KEY_2, "relic_3": KEY_3, "relic_4": KEY_4, "relic_5": KEY_5,
	"relic_stow": KEY_Q, "objectives": KEY_TAB, "journal": KEY_J, "pause": KEY_ESCAPE,
}
const ACTION_LABELS := {
	"move_forward": "Move forward", "move_back": "Move back", "move_left": "Move left", "move_right": "Move right",
	"sprint": "Sprint", "crouch": "Crouch", "slow_walk": "Slow walk", "interact": "Interact", "flashlight": "Flashlight",
	"relic_1": "Vigil Bell", "relic_2": "Ashen Censer", "relic_3": "Mortuary Seal", "relic_4": "Lantern", "relic_5": "Ledger",
	"relic_stow": "Stow relic", "objectives": "Objectives", "journal": "Documents", "pause": "Pause",
}

var values: Dictionary = DEFAULTS.duplicate()
var keys: Dictionary = ACTIONS.duplicate()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	load_settings()
	_register_input()
	apply_window()
	apply_renderer()


func get_value(id: String) -> Variant:
	return values.get(id, DEFAULTS.get(id))


func set_value(id: String, value: Variant) -> void:
	values[id] = value
	if id == "preset" and PRESETS.has(value):
		values.merge(PRESETS[value], true)
	elif PRESETS[0].has(id):
		values["preset"] = 4  # custom
	if id.begins_with("vol_"):
		apply_audio()
	elif id in ["resolution", "fullscreen", "vsync", "fps_limit"]:
		apply_window()
	else:
		apply_renderer()
	changed.emit()


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	for id: String in DEFAULTS:
		var v: Variant = cfg.get_value("settings", id, DEFAULTS[id])
		if typeof(v) == typeof(DEFAULTS[id]):
			values[id] = v
	for id: String in ACTIONS:
		keys[id] = int(cfg.get_value("keys", id, ACTIONS[id]))


func save_settings() -> void:
	var cfg := ConfigFile.new()
	for id: String in values:
		cfg.set_value("settings", id, values[id])
	for id: String in keys:
		cfg.set_value("keys", id, keys[id])
	cfg.save(PATH)


func _register_input() -> void:
	for id: String in keys:
		_bind(id, keys[id])
	if not InputMap.has_action("relic_use"):
		InputMap.add_action("relic_use")
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		InputMap.action_add_event("relic_use", click)
	if not InputMap.has_action("relic_alt"):
		InputMap.add_action("relic_alt")
		var click2 := InputEventMouseButton.new()
		click2.button_index = MOUSE_BUTTON_RIGHT
		InputMap.action_add_event("relic_alt", click2)


func _bind(id: String, code: int) -> void:
	if not InputMap.has_action(id):
		InputMap.add_action(id)
	InputMap.action_erase_events(id)
	var ev := InputEventKey.new()
	ev.physical_keycode = code as Key
	InputMap.action_add_event(id, ev)


## Returns the action that already used the key (it gets the old key in exchange), or "".
func rebind(id: String, code: int) -> String:
	var swapped := ""
	for other: String in keys:
		if other != id and keys[other] == code:
			keys[other] = keys[id]
			_bind(other, keys[other])
			swapped = other
	keys[id] = code
	_bind(id, code)
	changed.emit()
	return swapped


func reset_keys() -> void:
	keys = ACTIONS.duplicate()
	for id: String in keys:
		_bind(id, keys[id])
	changed.emit()


func key_name(id: String) -> String:
	return OS.get_keycode_string(DisplayServer.keyboard_get_keycode_from_physical(keys[id])) if DisplayServer.get_name() != "headless" else OS.get_keycode_string(keys[id])


func bus_db(bus: String) -> float:
	return linear_to_db(maxf(float(values["vol_" + bus]), 0.0001))


func apply_audio() -> void:
	for bus: String in ["Master", "Music", "Ambience", "SFX", "Voice", "UI"]:
		var index := AudioServer.get_bus_index(bus)
		if index >= 0:
			AudioServer.set_bus_volume_db(index, bus_db(bus))


func apply_window() -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("editor") and "--windowed-test" in OS.get_cmdline_user_args():
		return
	var win := get_window()
	win.mode = Window.MODE_FULLSCREEN if values["fullscreen"] else Window.MODE_WINDOWED
	if not values["fullscreen"]:
		var size := DisplayServer.screen_get_size() * 3 / 4
		if values["resolution"] != "native":
			var parts: PackedStringArray = String(values["resolution"]).split("x")
			size = Vector2i(int(parts[0]), int(parts[1]))
		win.size = size
		win.move_to_center()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if values["vsync"] else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = int(values["fps_limit"])
	apply_renderer()


func apply_renderer() -> void:
	RenderingServer.global_shader_parameter_set(&"reduce_flashing", 1.0 if values["reduce_flashing"] else 0.0)
	var vp := get_viewport()
	if vp == null:
		return
	# In fullscreen the window always has the desktop size, so the chosen resolution becomes a 3D render scale.
	var scale_3d := float(values["scale"])
	if values["fullscreen"] and values["resolution"] != "native" and DisplayServer.get_name() != "headless":
		scale_3d *= clampf(float(String(values["resolution"]).get_slice("x", 1)) / float(DisplayServer.screen_get_size().y), 0.25, 1.0)
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if scale_3d < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = scale_3d
	var aa: int = values["aa"]
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if aa == 1 else Viewport.SCREEN_SPACE_AA_DISABLED
	vp.use_taa = aa == 2 and scale_3d >= 0.99
	vp.msaa_3d = Viewport.MSAA_4X if aa == 3 else Viewport.MSAA_DISABLED
	var tex: int = values["texture"]
	vp.texture_mipmap_bias = [1.5, 0.6, 0.0][tex]
	vp.anisotropic_filtering_level = [Viewport.ANISOTROPY_2X, Viewport.ANISOTROPY_4X, Viewport.ANISOTROPY_16X][tex]
	var sh: int = values["shadow"]
	vp.positional_shadow_atlas_size = [1024, 2048, 4096, 8192][sh]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096, 4096][sh], true)
	RenderingServer.positional_soft_shadow_filter_set_quality([
		RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][sh])
	var fog: int = values["fog"]
	RenderingServer.environment_set_volumetric_fog_volume_size([48, 64, 96, 128][fog], [48, 64, 80, 128][fog])
	RenderingServer.environment_set_volumetric_fog_filter_active(fog >= 2)
	var ao: int = values["ao"]
	RenderingServer.environment_set_ssao_quality([
		RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, RenderingServer.ENV_SSAO_QUALITY_LOW,
		RenderingServer.ENV_SSAO_QUALITY_MEDIUM, RenderingServer.ENV_SSAO_QUALITY_HIGH][ao], ao < 3, 0.5, 2, 50.0, 300.0)
	for node: Node in get_tree().get_nodes_in_group(&"world_environment"):
		apply_environment((node as WorldEnvironment).environment)


## Called for every Environment in use, whenever settings change and when a room mood replaces values.
func apply_environment(env: Environment) -> void:
	if env == null:
		return
	env.volumetric_fog_enabled = int(values["fog"]) > 0
	env.ssao_enabled = int(values["ao"]) > 0
	env.ssil_enabled = int(values["gi"]) >= 2
	env.ssr_enabled = int(values["reflections"]) > 0
	env.ssr_max_steps = 32 if int(values["reflections"]) == 1 else 96
	env.adjustment_enabled = true
	env.adjustment_brightness = float(values["brightness"])
