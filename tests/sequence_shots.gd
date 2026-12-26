extends Node
## Photographs moving sequences at fixed times (needs a window).
##   godot --path . --resolution 1280x720 res://tests/sequence_shots.tscn -- --test --slot=seq --out=<dir> --seq=opening|caught|rush [--times=1,4,8]
var out := "user://"
var seq := "caught"
var times: Array = []
var images: Dictionary = {}


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.trim_prefix("--out=")
		if a.begins_with("--seq="): seq = a.trim_prefix("--seq=")
		if a.begins_with("--times="):
			for t: String in a.trim_prefix("--times=").split(","): times.append(float(t))
	SettingsManager.values["fullscreen"] = false
	_run.call_deferred()


func _shoot() -> void:
	var start := Time.get_ticks_msec()
	for t: float in times:
		while Time.get_ticks_msec() - start < t * 1000.0: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		images["%s/%s_%04.1f.png" % [out, seq, t]] = get_viewport().get_texture().get_image()
		var g := GameManager.ghost
		print("SHOT %s %.1f fps %d ghost state %d visible %s at %s, player at %s" % [seq, t, Engine.get_frames_per_second(), g.state, g.visible, g.global_position, GameManager.player.global_position])
	# Encoding a PNG takes longer than a frame; doing it during the sequence would put it in slow motion.
	for path: String in images: (images[path] as Image).save_png(path)
	get_tree().quit()


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	InventoryManager.reset()
	GameManager._enter(1 if seq in ["opening", "npc"] else (7 if seq.begins_with("ending") else 5))
	while not NightManager.running or GameManager.is_locked_by(&"loading"): await get_tree().process_frame
	await get_tree().create_timer(2.5).timeout
	var player := GameManager.player
	HorrorEventDirector.roam_enabled = false
	if seq == "opening":
		_shoot()
		await OpeningCinematic.new().play(GameManager.gameplay)
	elif seq == "npc":
		player.has_flashlight = true
		player.teleport(GameManager.level.anchor("start"), 0.0)
		var crane := NPCCrane.new()
		GameManager.level.dynamic.add_child(crane)
		crane.stand(player.global_position + Vector3(-0.45, 0, -1.7), 0.25)
		crane.talk(true)
		for i in 2:
			var bearer := BearerFigure.new()
			GameManager.level.dynamic.add_child(bearer)
			bearer.stand(player.global_position + Vector3(0.9 + i * 0.9, 0, -2.6 - i * 1.2), 0.1)
		await get_tree().create_timer(1.0).timeout
		_shoot()
		await get_tree().create_timer(2.0).timeout
		player.toggle_flashlight(true)
	elif seq.begins_with("ending"):
		var level := GameManager.level
		player.teleport(level.anchor("sealed_stand"), 0.0)
		GameManager.ghost.harmless = true
		GameManager.ghost.place(player.global_position - player.global_basis.z * 1.8, player.global_position, "observe")
		await get_tree().create_timer(1.0).timeout
		_shoot()
		Endings.play(seq.get_slice("_", 1), 0)
	else:
		player.has_flashlight = true
		player.teleport(GameManager.level.anchor("corridor_near"), 0.0)
		player.toggle_flashlight(not OS.get_cmdline_user_args().has("--dark"))
		if OS.get_cmdline_user_args().has("--no-cloth"):
			for s: Node in GameManager.ghost.find_children("ClothSprings", "", true, false): (s as SkeletonModifier3D).active = false
		await get_tree().create_timer(1.0).timeout
		if seq == "relics":
			await _relics(player)
			return
		_shoot()
		if seq == "caught":
			await Jumpscares.caught(player, GameManager.ghost, GameManager.hud)
		else:
			await Jumpscares.corridor_rush(GameManager.level.anchor("corridor_end"))


## Every relic held still and at the moment it is used.
func _relics(player: Player) -> void:
	for kind: StringName in [&"incense", &"wax", &"oil"]: InventoryManager.add_resource(kind, 3)
	player.teleport(GameManager.level.anchor("office_stand"), 90.0)
	var only := ""
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--relic="): only = a.get_slice("=", 1)
	for id: StringName in InventoryManager.RELIC_ORDER:
		if only != "" and only != String(id): continue
		InventoryManager.add_relic(id)
		player.relics.equip(id)
		await get_tree().create_timer(2.6).timeout
		await _keep("%s_1_idle" % id)
		player.relics.use_current()
		await get_tree().create_timer(0.85).timeout
		await _keep("%s_2_use" % id)
		await get_tree().create_timer(2.6).timeout
		if GameManager.hud.has_method("close_reader"): GameManager.hud.call("close_reader")
	for path: String in images: (images[path] as Image).save_png(path)
	get_tree().quit()


func _keep(label: String) -> void:
	await RenderingServer.frame_post_draw
	images["%s/%s.png" % [out, label]] = get_viewport().get_texture().get_image()
	print("SHOT ", label)
