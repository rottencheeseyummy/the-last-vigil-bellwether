extends Node
## Photographs the title screen, every settings tab, credits, documents and the pause menu (needs a window).
##   godot --path . --resolution 1280x720 res://tests/ui_shots.tscn -- --test --slot=ui --out=<dir> [--part=menu|game]
var out := "user://"
var part := "menu"


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.trim_prefix("--out=")
		if a.begins_with("--part="): part = a.trim_prefix("--part=")
	SettingsManager.values["fullscreen"] = false
	_run.call_deferred()


func _shot(id: String, wait := 0.5) -> void:
	await get_tree().create_timer(wait).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/ui_%s.png" % [out, id])
	print("SHOT ", id)


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	if part == "menu":
		var menu: Node = load("res://scenes/main_menu/main_menu.tscn").instantiate()
		root.add_child(menu)
		await _shot("title", 4.5)
		menu.call("_show_credits")
		await _shot("credits")
		menu.call("_show_main")
		menu.call("_show_settings")
		var settings: SettingsMenu = menu.find_children("*", "SettingsMenu", true, false)[0]
		for tab: String in ["Graphics", "Audio", "Controls", "Subtitles", "Accessibility"]:
			settings.call("_show", tab)
			await _shot("settings_" + tab.to_lower())
	else:
		InventoryManager.reset()
		GameManager._enter(4)
		while not NightManager.running or GameManager.is_locked_by(&"loading"): await get_tree().process_frame
		var hud := GameManager.hud
		await _shot("hud", 2.5)
		for id: StringName in [&"contract", &"burial_register", &"pruitt_report"]:
			hud.read(Documents.fetch(id))
			await _shot("doc_" + id, 0.9)
			hud.close_reader()
			await get_tree().create_timer(0.4).timeout
		hud.say("Mrs. Crane", "You will hear the building. That is only the building.", "", 4.0)
		hud.hint("The lantern is dry.")
		await _shot("subtitle", 0.8)
		hud.open_pause()
		await _shot("pause", 0.6)
	get_tree().quit()
