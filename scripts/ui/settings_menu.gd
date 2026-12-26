class_name SettingsMenu
extends Control
## Every row writes through SettingsManager, which applies it immediately.

signal closed

var _tabs: HBoxContainer
var _body: VBoxContainer
var _tab := "Graphics"
var _waiting := ""
var _wait_button: Button


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	theme = UITheme.theme()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(1120, 860)
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	panel.add_child(column)
	column.add_child(UITheme.label("Settings", 42))
	_tabs = HBoxContainer.new()
	column.add_child(_tabs)
	for t: String in ["Graphics", "Audio", "Controls", "Subtitles", "Accessibility"]:
		_tabs.add_child(UITheme.button(t, _show.bind(t), 26))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(scroll)
	_body = VBoxContainer.new()
	_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_body.add_theme_constant_override("separation", 4)
	scroll.add_child(_body)
	column.add_child(UITheme.button("Back", _close, 28))
	_show(_tab)


func _close() -> void:
	SettingsManager.save_settings()
	closed.emit()


func _show(tab: String) -> void:
	_tab = tab
	for c: Node in _body.get_children():
		c.queue_free()
	for b: Button in _tabs.get_children():
		b.add_theme_color_override("font_color", UITheme.BRASS if b.text == tab else UITheme.DIM)
	match tab:
		"Graphics":
			_option("Preset", "preset", ["Low", "Medium", "High", "Ultra", "Custom"], true)
			_resolution()
			_check("Fullscreen", "fullscreen")
			_check("VSync", "vsync")
			_slider("Render scale", "scale", 0.5, 1.0, 0.05, true)
			_option("Shadow quality", "shadow", ["Low", "Medium", "High", "Ultra"])
			_option("Volumetric fog", "fog", ["Off", "Low", "Medium", "High"])
			_option("Ambient occlusion", "ao", ["Off", "Low", "Medium", "High"])
			_option("Reflections", "reflections", ["Off", "Medium", "High"])
			_option("Global illumination", "gi", ["Ambient probes", "Baked volumes", "Baked volumes and screen-space"])
			_option("Texture quality", "texture", ["Low", "Medium", "High"])
			_option("Anti-aliasing", "aa", ["Off", "FXAA", "TAA", "MSAA 4x"])
			_slider("Field of view", "fov", 60, 95, 1)
			_brightness()
		"Audio":
			for bus: String in ["Master", "Music", "Ambience", "SFX", "Voice", "UI"]:
				_slider(bus, "vol_" + bus, 0.0, 1.0, 0.05, true)
		"Controls":
			_slider("Mouse sensitivity", "sensitivity", 0.05, 1.5, 0.05)
			_check("Invert vertical look", "invert_y")
			_check("Toggle crouch", "toggle_crouch")
			_check("Toggle sprint", "toggle_sprint")
			for id: String in SettingsManager.ACTIONS:
				_key(id)
			_body.add_child(UITheme.button("Restore default keys", func() -> void:
				SettingsManager.reset_keys()
				_show("Controls"), 24))
		"Subtitles":
			_check("Subtitles", "subtitles")
			_option("Text size", "subtitle_size", ["Small", "Medium", "Large"])
			_check("Dark background", "subtitle_background")
		"Accessibility":
			_check("Reduce flashing lights", "reduce_flashing")
			_check("Reduce camera motion", "reduce_motion")
			_check("High contrast prompts", "high_contrast_prompts")


func _row(text: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var l := UITheme.label(text, 25)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(l)
	control.custom_minimum_size.x = maxf(control.custom_minimum_size.x, 420)
	row.add_child(control)
	_body.add_child(row)


func _option(text: String, id: String, names: Array, refresh := false) -> void:
	var o := OptionButton.new()
	for n: String in names:
		o.add_item(n)
	o.selected = clampi(int(SettingsManager.get_value(id)), 0, names.size() - 1)
	o.item_selected.connect(func(i: int) -> void:
		SettingsManager.set_value(id, i)
		if refresh: _show.call_deferred(_tab))
	_row(text, o)


func _check(text: String, id: String) -> void:
	var c := CheckButton.new()
	c.button_pressed = SettingsManager.get_value(id)
	c.toggled.connect(func(v: bool) -> void: SettingsManager.set_value(id, v))
	_row(text, c)


func _slider(text: String, id: String, low: float, high: float, step: float, percent := false) -> void:
	var box := HBoxContainer.new()
	var s := HSlider.new()
	s.min_value = low
	s.max_value = high
	s.step = step
	s.value = SettingsManager.get_value(id)
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var value := UITheme.label("", 23, UITheme.DIM)
	value.custom_minimum_size.x = 90
	var show := func(v: float) -> void: value.text = "%d%%" % roundi(v * 100) if percent else str(snappedf(v, step))
	show.call(s.value)
	s.value_changed.connect(func(v: float) -> void:
		show.call(v)
		SettingsManager.set_value(id, v))
	box.add_child(s)
	box.add_child(value)
	_row(text, box)


func _resolution() -> void:
	var o := OptionButton.new()
	var choices := ["native", "1280x720", "1600x900", "1920x1080", "2560x1440", "3840x2160"]
	for c: String in choices:
		o.add_item("Native" if c == "native" else c)
	o.selected = maxi(0, choices.find(SettingsManager.get_value("resolution")))
	o.item_selected.connect(func(i: int) -> void: SettingsManager.set_value("resolution", choices[i]))
	_row("Resolution", o)


func _brightness() -> void:
	_slider("Brightness", "brightness", 0.6, 1.6, 0.02, true)
	_body.add_child(UITheme.label("Adjust until the left mark is just visible and the right one is clear.", 21, UITheme.DIM, UITheme.italic()))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 40)
	var swatches: Array[ColorRect] = []
	for v: float in [0.018, 0.05, 0.13]:
		var back := ColorRect.new()
		back.color = Color.BLACK
		back.custom_minimum_size = Vector2(150, 90)
		var mark := ColorRect.new()
		mark.position = Vector2(50, 20)
		mark.size = Vector2(50, 50)
		mark.set_meta("base", v)
		back.add_child(mark)
		swatches.append(mark)
		row.add_child(back)
	_body.add_child(row)
	var update := func() -> void:
		for m: ColorRect in swatches:
			if is_instance_valid(m):
				var c: float = float(m.get_meta("base")) * float(SettingsManager.get_value("brightness"))
				m.color = Color(c, c, c)
	update.call()
	SettingsManager.changed.connect(update)
	row.tree_exiting.connect(func() -> void: SettingsManager.changed.disconnect(update))


func _key(id: String) -> void:
	var b := UITheme.button(SettingsManager.key_name(id), func() -> void: pass, 24)
	b.pressed.connect(func() -> void:
		_waiting = id
		_wait_button = b
		b.text = "Press a key")
	_row(SettingsManager.ACTION_LABELS[id], b)


func _input(event: InputEvent) -> void:
	if _waiting != "" and event is InputEventKey and event.pressed:
		get_viewport().set_input_as_handled()
		SettingsManager.rebind(_waiting, (event as InputEventKey).physical_keycode)
		_waiting = ""
		_show("Controls")
	elif _waiting == "" and event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		_close()
