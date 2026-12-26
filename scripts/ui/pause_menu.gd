class_name PauseMenu
extends Control

signal closed

var _list: VBoxContainer
var _settings: SettingsMenu


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.72)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	_list = VBoxContainer.new()
	_list.position = Vector2(130, 330)
	_list.add_theme_constant_override("separation", 8)
	add_child(_list)
	_list.add_child(UITheme.label("The watch is paused", 44))
	var gap := Control.new()
	gap.custom_minimum_size.y = 24
	_list.add_child(gap)
	var resume := UITheme.button("Resume", func() -> void: closed.emit())
	_list.add_child(resume)
	_list.add_child(UITheme.button("Settings", _open_settings))
	_list.add_child(UITheme.button("Return to last record", func() -> void:
		closed.emit()
		GameManager.continue_game()))
	_list.add_child(UITheme.button("Leave to main menu", func() -> void:
		closed.emit()
		GameManager.to_menu()))
	resume.grab_focus()


func _open_settings() -> void:
	_list.visible = false
	_settings = SettingsMenu.new()
	add_child(_settings)
	await _settings.closed
	_settings.queue_free()
	_settings = null
	_list.visible = true


func _input(event: InputEvent) -> void:
	if event.is_action_pressed("pause") and _settings == null:
		get_viewport().set_input_as_handled()
		closed.emit()
