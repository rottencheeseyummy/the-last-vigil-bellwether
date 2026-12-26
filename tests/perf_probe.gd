extends Node
## Measures frame, script and physics time in fixed situations (needs a window).
##   godot --path . --resolution 1920x1080 res://tests/perf_probe.tscn -- --test --slot=perf [--ghost-parts] [--presets=0,1,2,3] [--rooms=crypt,hall]
const PLACES := {"entrance": "start", "corridor": "corridor_near", "hall": "hall_far", "crypt": "crypt_entry", "office": "office_stand"}
var ghost_parts := false
var scenes := false
var presets: Array = []


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a == "--ghost-parts": ghost_parts = true
		if a == "--scenes": scenes = true
		if a.begins_with("--presets="): presets = Array(a.trim_prefix("--presets=").split(","))
	SettingsManager.values["fullscreen"] = false
	SettingsManager.values["vsync"] = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_run.call_deferred()


func _measure(label: String, seconds := 2.0) -> void:
	await get_tree().create_timer(0.8, true, false, true).timeout
	var frames: PackedFloat64Array = []
	var start := Time.get_ticks_usec()
	var last := start
	var physics := 0.0
	var process := 0.0
	while Time.get_ticks_usec() - start < seconds * 1e6:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		frames.append((now - last) / 1000.0)
		last = now
		physics += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0
		process += Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
	frames.sort()
	var n := frames.size()
	var total := 0.0
	for f in frames: total += f
	print("PERF %-34s fps %6.1f  p95 %6.1f ms  process %6.2f  physics step %6.2f  draws %5d  prims %d" % [label, n / (total / 1000.0),
		frames[int(n * 0.95)], process / n, physics / n, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	InventoryManager.reset()
	GameManager._enter(5)
	while not NightManager.running or GameManager.is_locked_by(&"loading"): await get_tree().process_frame
	await get_tree().create_timer(2.0).timeout
	HorrorEventDirector.roam_enabled = false
	var player := GameManager.player
	var level := GameManager.level
	var ghost := GameManager.ghost
	player.has_flashlight = true
	player.toggle_flashlight(true)
	ghost.harmless = true
	if ghost_parts:
		player.teleport(level.anchor("corridor_near"), 0.0)
		await _measure("no ghost")
		ghost.place(level.anchor("corridor_near") + Vector3(0, 0, -4), player.global_position, "observe")
		await _measure("ghost, all parts")
		var springs := ghost.find_children("ClothSprings", "", true, false)
		for s: Node in springs: (s as SkeletonModifier3D).active = false
		await _measure("springs off")
		for s: Node in springs:
			(s as SkeletonModifier3D).active = true
			for i in (s as SpringBoneSimulator3D).setting_count: (s as SpringBoneSimulator3D).set_enable_all_child_collisions(i, false)
		await _measure("springs on, no collisions")
		for s: Node in ghost.find_children("*", "SkeletonModifier3D", true, false): (s as SkeletonModifier3D).active = false
		await _measure("all skeleton modifiers off")
		for m: Node in ghost.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		await _measure("and no shadows")
		for m: Node in ghost.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).visible = false
		await _measure("and meshes hidden")
	if scenes:
		player.teleport(level.anchor("corridor_near"), 0.0)
		await _measure("before the rush")
		var begin := Time.get_ticks_usec()
		var finished := [false]
		(func() -> void:
			await Jumpscares.corridor_rush(level.anchor("corridor_end"))
			finished[0] = true).call()
		var last := begin
		while not finished[0]:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			if now - last > 25000:
				print("PERF slow frame %5.0f ms at %.2f s, ghost z %.1f, animation %s" % [(now - last) / 1000.0, (now - begin) / 1e6, ghost.global_position.z, ghost._anim.current_animation])
			last = now
		print("PERF rush took %.2f s" % ((Time.get_ticks_usec() - begin) / 1e6))
	for p: String in presets:
		SettingsManager.set_value("preset", int(p))
		for place: String in PLACES:
			player.teleport(level.anchor(PLACES[place]), 0.0)
			await _measure("preset %s %s" % [p, place], 1.5)
	get_tree().quit()
