class_name GameHUD
extends CanvasLayer
## Everything drawn over the game: prompt, objectives, relics, subtitles, documents, choices, fades, pause.

signal _closed
signal _picked(index: int)

var _root: Control
var _dot: Panel
var _prompt: Label
var _ring: TextureProgressBar
var _objectives: VBoxContainer
var _objective_box: Control
var _objective_timer := 0.0
var _relic_row: HBoxContainer
var _stamina: ProgressBar
var _subtitle: Label
var _subtitle_bg: PanelContainer
var _hint: Label
var _hint_time := 0.0
var _fade: ColorRect
var _card: VBoxContainer
var _reader: Control
var _choice: Control
var _pause: PauseMenu
var _post: ColorRect
var _post_material: ShaderMaterial
var _saved: Label
var _wave := 0.0
var _say_token := 0
var _relic_time := 0.0
var _reader_open := false


func _ready() -> void:
	layer = 5
	process_mode = Node.PROCESS_MODE_ALWAYS
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UITheme.theme()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_build_post()
	_build_center()
	_build_objectives()
	_build_relics()
	_build_subtitles()
	_fade = ColorRect.new()
	_fade.color = Color.BLACK
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_fade)
	_card = VBoxContainer.new()
	_card.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_card.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_card.grow_vertical = Control.GROW_DIRECTION_BOTH
	_root.add_child(_card)
	InventoryManager.relic_added.connect(func(_id: StringName) -> void: _refresh_relics())
	InventoryManager.resource_changed.connect(func(_id: StringName, _n: int) -> void: _refresh_relics())
	SaveManager.saved.connect(_on_saved)
	_refresh_relics()


func bind_player(player: Player) -> void:
	player.prompt_changed.connect(_on_prompt)
	player.stamina_changed.connect(func(v: float) -> void:
		_stamina.value = v
		_stamina.modulate.a = 0.0 if v > 0.98 else 0.6)
	player.relics.equipped_changed.connect(func(_r: Relic) -> void: _refresh_relics())


func bind_objectives(tracker: ObjectiveTracker) -> void:
	tracker.added.connect(func(_d: ObjectiveDefinition) -> void: _refresh_objectives("objective_new"))
	tracker.progressed.connect(func(_d: ObjectiveDefinition, _v: int) -> void: _refresh_objectives(""))
	tracker.completed.connect(func(_d: ObjectiveDefinition) -> void: _refresh_objectives("objective_done"))


# --- construction ------------------------------------------------------------------------------

func _build_post() -> void:
	var path := "res://shaders/screen_post.gdshader"
	if not ResourceLoader.exists(path):
		return
	_post = ColorRect.new()
	_post.set_anchors_preset(Control.PRESET_FULL_RECT)
	_post.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_post_material = ShaderMaterial.new()
	_post_material.shader = load(path)
	_post.material = _post_material
	_root.add_child(_post)


func _build_center() -> void:
	_dot = Panel.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.9, 0.87, 0.8, 0.55)
	style.set_corner_radius_all(3)
	_dot.add_theme_stylebox_override("panel", style)
	_dot.custom_minimum_size = Vector2(5, 5)
	_dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dot.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_root.add_child(_dot)
	_prompt = UITheme.label("", 25)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_prompt.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_prompt.offset_top = 46
	_shadow(_prompt)
	_root.add_child(_prompt)
	_ring = TextureProgressBar.new()
	_ring.fill_mode = TextureProgressBar.FILL_CLOCKWISE
	_ring.texture_progress = _ring_texture()
	_ring.max_value = 1.0
	_ring.step = 0.001
	_ring.tint_progress = UITheme.BRASS
	_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ring.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_ring.visible = false
	_root.add_child(_ring)
	_hint = UITheme.label("", 25, UITheme.BONE, UITheme.italic())
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_hint.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_hint.offset_top = 96
	_shadow(_hint)
	_root.add_child(_hint)


func _ring_texture() -> ImageTexture:
	var img := Image.create(56, 56, false, Image.FORMAT_RGBA8)
	for y in 56:
		for x in 56:
			var d := absf(Vector2(x - 27.5, y - 27.5).length() - 24.0)
			img.set_pixel(x, y, Color(1, 1, 1, clampf(2.2 - d, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


func _shadow(l: Label) -> void:
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 2)
	l.add_theme_constant_override("shadow_outline_size", 5)


func _build_objectives() -> void:
	_objective_box = MarginContainer.new()
	_objective_box.position = Vector2(56, 50)
	_objective_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_objective_box)
	_objectives = VBoxContainer.new()
	_objectives.add_theme_constant_override("separation", 6)
	_objective_box.add_child(_objectives)
	_objective_box.modulate.a = 0.0


func _build_relics() -> void:
	_relic_row = HBoxContainer.new()
	_relic_row.add_theme_constant_override("separation", 26)
	_relic_row.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_relic_row.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_relic_row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_relic_row.offset_right = -56
	_relic_row.offset_bottom = -46
	_root.add_child(_relic_row)
	_stamina = ProgressBar.new()
	_stamina.show_percentage = false
	_stamina.max_value = 1.0
	_stamina.step = 0.001
	_stamina.value = 1.0
	_stamina.custom_minimum_size = Vector2(190, 2)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(1, 1, 1, 0.07)
	var fill := StyleBoxFlat.new()
	fill.bg_color = UITheme.BONE
	_stamina.add_theme_stylebox_override("background", bg)
	_stamina.add_theme_stylebox_override("fill", fill)
	_stamina.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_stamina.offset_top = -40
	_stamina.offset_bottom = -38
	_stamina.offset_left = -95
	_stamina.offset_right = 95
	_stamina.modulate.a = 0.0
	_root.add_child(_stamina)
	_saved = UITheme.label("The watch is recorded", 20, UITheme.DIM, UITheme.italic())
	_saved.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_saved.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_saved.offset_right = -56
	_saved.offset_top = 50
	_saved.modulate.a = 0.0
	_root.add_child(_saved)


func _build_subtitles() -> void:
	_subtitle_bg = PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0, 0, 0, 0.55)
	style.set_content_margin_all(12)
	style.content_margin_left = 22
	style.content_margin_right = 22
	_subtitle_bg.add_theme_stylebox_override("panel", style)
	_subtitle_bg.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_subtitle_bg.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_subtitle_bg.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_subtitle_bg.offset_bottom = -120
	_subtitle_bg.visible = false
	_subtitle_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_subtitle_bg)
	_subtitle = UITheme.label("", 28)
	_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_subtitle.custom_minimum_size.x = 900
	_subtitle_bg.add_child(_subtitle)


# --- live updates --------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	_hint_time -= delta
	_hint.modulate.a = move_toward(_hint.modulate.a, 1.0 if _hint_time > 0.0 else 0.0, delta * 3.0)
	_objective_timer -= delta
	var show_objectives := _objective_timer > 0.0 or Input.is_action_pressed("objectives")
	_objective_box.modulate.a = move_toward(_objective_box.modulate.a, 1.0 if show_objectives else 0.0, delta * 2.5)
	_relic_time -= delta
	var player := GameManager.player
	var holding: bool = is_instance_valid(player) and player.relics.is_equipped()
	_relic_row.modulate.a = move_toward(_relic_row.modulate.a, 1.0 if holding or _relic_time > 0.0 or show_objectives else 0.25, delta * 2.0)
	if holding:
		_update_relic_readiness(player)
	var playing := GameManager.has_control()
	_dot.visible = playing
	_wave = maxf(0.0, _wave - delta * 0.7)
	if _post_material:
		var threat := AudioManager.threat
		_post_material.set_shader_parameter("dread", threat)
		_post_material.set_shader_parameter("wave", _wave)
		_post_material.set_shader_parameter("reduce_flashing", SettingsManager.get_value("reduce_flashing"))


func _on_prompt(text: String, ratio: float, quiet: bool) -> void:
	_ring.visible = ratio > 0.0
	_ring.value = ratio
	if text == "" or quiet:
		_prompt.text = ""
		(_dot.get_theme_stylebox("panel") as StyleBoxFlat).bg_color.a = 0.95 if quiet and text != "" else 0.45
		return
	(_dot.get_theme_stylebox("panel") as StyleBoxFlat).bg_color.a = 0.95
	_prompt.text = "%s   %s" % [SettingsManager.key_name("interact"), text]
	_prompt.add_theme_color_override("font_color", Color.WHITE if SettingsManager.get_value("high_contrast_prompts") else UITheme.BONE)


func _refresh_objectives(sound: String) -> void:
	for c: Node in _objectives.get_children():
		c.queue_free()
	var tracker := NightManager.objectives
	for def: ObjectiveDefinition in tracker.active():
		if def.kind == ObjectiveDefinition.Kind.DISCOVERY:
			continue
		var main := def.kind == ObjectiveDefinition.Kind.MAIN
		var l := UITheme.label(tracker.label(def), 26 if main else 22, UITheme.BONE if main else UITheme.DIM, null if main else UITheme.italic())
		_shadow(l)
		_objectives.add_child(l)
	_objective_timer = 8.0
	if sound != "":
		AudioManager.play(sound, -14.0, "UI")


func _refresh_relics() -> void:
	for c: Node in _relic_row.get_children():
		c.queue_free()
	_relic_time = 5.0
	if not is_instance_valid(GameManager.player):
		return
	var relics := GameManager.player.relics
	for id: StringName in InventoryManager.relics:
		var relic := relics.get_relic(id)
		var active := relics.current == relic
		var box := VBoxContainer.new()
		box.name = String(id)
		var status := relic.status()
		var name_label := UITheme.label(relic.title if active else str(InventoryManager.RELIC_ORDER.find(id) + 1), 22, UITheme.BONE if active else UITheme.DIM)
		_shadow(name_label)
		name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		box.add_child(name_label)
		if active and status != "":
			var count := UITheme.label("%s  %s" % [relic.resource, status], 18, UITheme.BRASS, UITheme.italic())
			count.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			count.name = "count"
			box.add_child(count)
		var bar := ProgressBar.new()
		bar.name = "ready"
		bar.show_percentage = false
		bar.max_value = 1.0
		bar.step = 0.01
		bar.custom_minimum_size = Vector2(18 if not active else 150, 2)
		var fill := StyleBoxFlat.new()
		fill.bg_color = UITheme.BRASS if active else UITheme.DIM
		bar.add_theme_stylebox_override("fill", fill)
		bar.add_theme_stylebox_override("background", StyleBoxEmpty.new())
		bar.value = relic.readiness()
		box.add_child(bar)
		_relic_row.add_child(box)


func _update_relic_readiness(player: Player) -> void:
	var box := _relic_row.get_node_or_null(String(player.relics.current.id))
	if box and box.has_node("ready"):
		(box.get_node("ready") as ProgressBar).value = player.relics.current.readiness()


func _on_saved() -> void:
	var t := create_tween()
	t.tween_property(_saved, "modulate:a", 0.8, 0.5)
	t.tween_interval(1.2)
	t.tween_property(_saved, "modulate:a", 0.0, 1.0)


func hint(text: String, seconds := 3.2) -> void:
	_hint.text = text
	_hint_time = seconds


func pulse_wave() -> void:
	_wave = 1.0


# --- subtitles --------------------------------------------------------------------------------------------

## Speaks one line. Returns when it is over (or replaced by a later one).
func say(speaker: String, text: String, voice := "", seconds := 0.0) -> void:
	_say_token += 1
	var token := _say_token
	var speech := AudioManager.play(voice, -4.0, "Voice") if voice != "" else null
	var time := seconds if seconds > 0.0 else clampf(1.6 + text.length() * 0.052, 2.4, 9.0)
	# A hidden voiced line can replace a thought before its timer expires.
	_subtitle_bg.visible = false
	if SettingsManager.get_value("subtitles") or speech == null:
		_subtitle.text = text if speaker == "" else "%s:  %s" % [speaker, text]
		_subtitle.add_theme_font_override("font", UITheme.italic() if speaker == "" else UITheme.serif())
		_subtitle.add_theme_font_size_override("font_size", [23, 28, 36][int(SettingsManager.get_value("subtitle_size"))])
		(_subtitle_bg.get_theme_stylebox("panel") as StyleBoxFlat).bg_color.a = 0.6 if SettingsManager.get_value("subtitle_background") else 0.0
		_subtitle_bg.visible = true
		_subtitle_bg.reset_size()
	await get_tree().create_timer(time, false).timeout
	if token == _say_token:
		_subtitle_bg.visible = false


# --- fades and title cards -----------------------------------------------------------------------------------

func fade_out(time := 1.0, color := Color.BLACK) -> void:
	_fade.color = Color(color, _fade.color.a)
	var t := create_tween()
	t.tween_property(_fade, "color:a", 1.0, maxf(time, 0.01))
	await t.finished


func fade_in(time := 1.5) -> void:
	var t := create_tween()
	t.tween_property(_fade, "color:a", 0.0, maxf(time, 0.01))
	await t.finished


func card(title: String, line: String, seconds := 3.6) -> void:
	for c: Node in _card.get_children():
		c.queue_free()
	var a := UITheme.label(line, 24, UITheme.DIM, UITheme.italic())
	var b := UITheme.label(title, 58)
	for l: Label in [a, b]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_card.add_child(l)
	_card.modulate.a = 0.0
	var t := create_tween()
	t.tween_property(_card, "modulate:a", 1.0, 1.4)
	t.tween_interval(seconds)
	t.tween_property(_card, "modulate:a", 0.0, 1.2)
	await t.finished


# --- documents and choices -------------------------------------------------------------------------------------

func read(doc: Dictionary) -> void:
	if _reader_open:
		return
	_reader_open = true
	GameManager.lock(&"reading")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_reader = DocumentView.build(doc)
	_root.add_child(_reader)
	_reader.modulate.a = 0.0
	create_tween().tween_property(_reader, "modulate:a", 1.0, 0.22)
	await _closed
	AudioManager.play("paper_turn_*", -9.0)
	_reader.queue_free()
	_reader = null
	_reader_open = false
	_release_mouse()
	var player := GameManager.player
	if is_instance_valid(player):
		if player.relics.is_equipped():
			player.hands.set_idle(player.relics.current.idle_animation)
		else:
			player.hands.drop()
			player.hands.play_action("lower")
			if player.flashlight_on:
				player.hands.set_flashlight(true)
	GameManager.unlock(&"reading")


func is_reading() -> bool:
	return _reader != null


func close_reader() -> void:
	if _reader:
		_closed.emit()


## Asks for a decision on paper. Returns the index, or -1 when it was put away (if allowed).
func choose(title: String, body: String, options: Array, can_cancel := true) -> int:
	while _choice or _reader_open:
		await get_tree().process_frame
	GameManager.lock(&"choice")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_choice = DocumentView.choice(title, body, options, can_cancel, func(i: int) -> void: _picked.emit(i))
	_root.add_child(_choice)
	_choice.modulate.a = 0.0
	create_tween().tween_property(_choice, "modulate:a", 1.0, 0.22)
	var index: int = await _picked
	AudioManager.play("write_pen", -8.0)
	_choice.queue_free()
	_choice = null
	_release_mouse()
	GameManager.unlock(&"choice")
	return index


func pick_choice(index: int) -> void:
	if _choice:
		_picked.emit(index)


func has_choice() -> bool:
	return _choice != null


func _release_mouse() -> void:
	if not get_tree().paused:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _input(event: InputEvent) -> void:
	if _pause:
		return
	if _reader and (event.is_action_pressed("interact") or event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")):
		get_viewport().set_input_as_handled()
		_closed.emit()
	elif _choice and event.is_action_pressed("pause") and _choice.get_meta("can_cancel"):
		get_viewport().set_input_as_handled()
		_picked.emit(-1)
	elif event.is_action_pressed("journal") and GameManager.has_control():
		get_viewport().set_input_as_handled()
		_open_journal()
	elif event.is_action_pressed("pause") and not _choice:
		get_viewport().set_input_as_handled()
		open_pause()


func _open_journal() -> void:
	if InventoryManager.documents.is_empty():
		hint("Nothing collected yet.")
		return
	var titles: Array = InventoryManager.documents.map(func(id: StringName) -> String: return Documents.fetch(id)["title"])
	var pick: int = await choose("Collected papers", "", titles)
	if pick >= 0:
		await read(Documents.fetch(InventoryManager.documents[pick]))


func open_pause() -> void:
	if _pause or GameManager.is_locked_by(&"cinematic") or GameManager.is_locked_by(&"ending") or GameManager.is_locked_by(&"caught") or GameManager.is_locked_by(&"loading"):
		return
	_pause = PauseMenu.new()
	_pause.theme = UITheme.theme()
	_root.add_child(_pause)
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await _pause.closed
	_pause.queue_free()
	_pause = null
	get_tree().paused = false
	if GameManager.in_game and not _reader and not _choice:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and is_inside_tree() and GameManager.in_game and not "--test" in OS.get_cmdline_user_args() and not _pause and GameManager.has_control():
		open_pause()
