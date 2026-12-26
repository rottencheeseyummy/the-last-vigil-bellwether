extends NightScript
## Night 3 - the first time she is truly seen, and the Vigil Bell.


func _init() -> void:
	stages = [&"file", &"drawer", &"corridor", &"marks", &"bell", &"return", &"close"]


func setup(_resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "Locked until morning.")
	level.door(&"D_CORRIDOR").set_locked(not GameManager.flag(&"n3_corridor_open"), "Locked again. You left it open yesterday.")
	level.door(&"D_MOURNING").set_locked(not GameManager.flag(&"n3_mourning_open"), "Locked. On the other side something is breathing, or it is the wind.")
	level.door(&"D_SERVICE").set_locked(true, "Rusted shut.")
	level.door(&"D_UNNAMED").set_locked(true, "There is no handle on this side.")
	level.door(&"D_DEEP").set_usable(false)
	level.door(&"D_PASSAGE").set_usable(false)
	for i in range(1, 5):
		level.light("hall_candle_%d" % i).set_on(i % 2 == 0)
	mourning_card(3, level.anchor("corridor_shelf") + Vector3(0, 0, 0.12), 10)
	event(&"n3_corridor_sight", _corridor_sight, {"rooms": [&"corridor"], "requires": [&"n3_report"], "blocked_by": [&"n3_marks", &"used_n3_corridor_end"], "weight": HorrorEventDefinition.Weight.MAJOR, "in_view": level.anchor("corridor_end") + Vector3.UP * 1.9, "needs_ghost_free": true, "delay": 1.0, "timeout": 75.0})
	event(&"n3_bell_nobody", func() -> void:
		AudioManager.hush(7.0, 40.0, 0.3)
		await wait(1.6)
		AudioManager.play_at("bell_ring_1", level.anchor("bell_table"), 6.0, 120.0, 0.0)
		await wait(5.0)
		think("A hand bell. Upstairs. There is nobody upstairs."), {"rooms": [&"crypt", &"stair_main"], "requires": [&"n3_marks"]})
	event(&"n3_first_threat", _first_threat, {"rooms": [&"corridor"], "requires": [&"n3_bell"], "weight": HorrorEventDefinition.Weight.MAJOR, "needs_ghost_free": true, "delay": 0.8, "timeout": 90.0})


func stage_file() -> void:
	task(&"n3_file", "Look for the previous caretaker in the personnel files")
	task_spot(&"n3_file", &"n3_files", "Search the cabinet", level.anchor("files"), Vector3(0.8, 1.2, 1.2), func() -> void:
		AudioManager.play_at("drawer_open", level.anchor("files"), -3.0)
		InventoryManager.add_document(&"pruitt_file")
		await hud.read(Documents.fetch(&"pruitt_file"))
		AudioManager.play("key_pickup", -5.0)
		InventoryManager.add_key(&"drawer"), 1.6)


func stage_drawer() -> void:
	task(&"n3_report", "Open the locked drawer of your desk")
	task_spot(&"n3_report", &"n3_drawer", "Unlock the drawer", level.anchor("drawer"), Vector3(0.6, 0.5, 0.6), func() -> void:
		AudioManager.play_at("door_unlock", level.anchor("drawer"), -5.0)
		await wait(0.5)
		AudioManager.play_at("drawer_open", level.anchor("drawer"), -3.0)
		var drawer := Assets.find(level.prop_node(&"desk"), "drawer_locked*")
		if drawer:
			drawer.create_tween().tween_property(drawer, "position:z", drawer.position.z + 0.3, 0.7).set_trans(Tween.TRANS_SINE)
		await wait(0.6)
		InventoryManager.add_document(&"pruitt_report")
		await hud.read(Documents.fetch(&"pruitt_report")))


func stage_corridor() -> void:
	GameManager.set_flag(&"n3_corridor_open")
	level.door(&"D_CORRIDOR").set_locked(false)
	level.door(&"D_CORRIDOR").open(Vector3.INF, 4.0)
	task(&"n3_corridor", "Check the restricted corridor to its far end")
	task_spot(&"n3_corridor", &"n3_corridor_end", "Look into the glass", level.anchor("corridor_mirror") + Vector3(0, 0, 0.2), Vector3(1.0, 1.6, 0.6), func() -> void:
		# The interaction flag ends the sighting. Wait out its fade before reusing her.
		while HorrorEventDirector.active_id == &"n3_corridor_sight":
			await HorrorEventDirector.event_finished
		await Jumpscares.reflection(level.anchor("corridor_mirror"))
		await wait(1.0)
		think("The corridor behind you is empty. It was not empty in the glass."))


func stage_marks() -> void:
	task(&"n3_marks", "Examine the marks reported on the crypt of Constance")
	task_spot(&"n3_marks", &"n3_marks_w4", "Examine", level.anchor("crypt_W4"), Vector3(1.0, 1.6, 2.2), func() -> void:
		await say("", "Not damage. Somebody has leaned here, over and over, on the same spot, for years. The marble has been worn hollow.", "", 6.0), 1.2)


func stage_bell() -> void:
	GameManager.set_flag(&"n3_mourning_open")
	level.door(&"D_MOURNING").set_locked(false)
	level.door(&"D_MOURNING").open(Vector3.INF, 0.1, true)
	task(&"n3_bell", "Find where the bell rang")
	var it := task_item(&"n3_bell", &"n3_take_bell", "Take the bell", "relic_bell", level.anchor("bell_table") + Vector3(0, 0.12, 0), 20, func() -> void:
		InventoryManager.add_relic(&"bell")
		AudioManager.play("sting_deep_1", -10.0)
		player.relics.equip(&"bell")
		hud.hint("%s   Take up or put away the bell" % SettingsManager.key_name("relic_1"), 6.0))
	if it: it.hand_animation = ""


func stage_return() -> void:
	task(&"n3_return", "Go back to the office")
	level.door(&"D_CORRIDOR").open(Vector3.INF, 0.5, true)
	_watch_return()


func _watch_return() -> void:
	while is_inside_tree() and open(&"n3_return"):
		if player.room == &"office" and HorrorEventDirector.has_fired(&"n3_first_threat") and not HorrorEventDirector.is_busy():
			done(&"n3_return")
			return
		await wait(0.3)


func stage_close() -> void:
	task(&"n3_close", "Write tonight's entry")
	document(&"n3_second_page", level.anchor("desk_paper"), 75, "paper_sheet")
	task_spot(&"n3_close", &"n3_sign", "Write in the ledger", level.anchor("desk"), Vector3(0.5, 0.35, 0.5), func() -> void:
		await hud.choose("Maintenance ledger, third night", "Irregularities:", ["There is a woman in the restricted corridor."], false)
		await say("", "Under your line, in the older ink, is the same sentence. And above it. And above that.", "", 5.5))


## Type B. Four places along the corridor, each nearer.
func _corridor_sight() -> void:
	ghost.harmless = true
	AudioManager.hush(8.0, 30.0)
	var c := level.anchor("corridor_end")
	var points: Array[Vector3] = [c]
	for z: float in [-41.0, -34.5, -28.0]:
		if player.global_position.z - z > 6.0:
			points.append(Vector3(c.x, 0, z))
	await HorrorEventDirector.encounters.closer_when_unseen(points, 55.0, 5.5, &"used_n3_corridor_end")
	await wait(1.5)
	GameManager.set_flag(&"n3_seen_her")


## She stands between the caretaker and the way out. The bell is the only answer, and it teaches itself:
## she comes slowly, and waiting is not fatal until she is very near.
func _first_threat() -> void:
	var exit := Vector3(12, 0, -11.5)
	var rung := [false]
	var count := func() -> void: rung[0] = true
	ghost.disrupted_by_bell.connect(count)
	ghost.harmless = false
	ghost.place(exit, player.global_position, "observe", 0.8)
	AudioManager.music("mus_encounter", 1.0, -6.0)
	level.flicker_near(player.global_position, 25.0, 3.0)
	await wait(2.2)
	if not rung[0]:
		hud.hint("Left mouse   Ring", 7.0)
	var time := 0.0
	while time < 70.0 and not player.is_caught and player.room in [&"corridor", &"mourning", &"maintenance"]:
		await get_tree().physics_frame
		if not is_inside_tree():
			return
		var d := get_physics_process_delta_time()
		time += d
		if rung[0]:
			ghost.play_animation("disrupted", 0.1)
			AudioManager.play_at("ghost_disrupted", ghost.head_position(), 0.0, 40.0)
			await wait(4.0)
			break
		if player.is_hiding() and not player.hidden_while_seen:
			break
		if ghost.global_position.distance_to(player.global_position) < 1.4 and ghost._catch():
			break
		ghost.velocity = Vector3.ZERO
		ghost.play_animation("walk_slow")
		_step_towards_player(d, 0.95)
	if ghost.disrupted_by_bell.is_connected(count):
		ghost.disrupted_by_bell.disconnect(count)
	if not player.is_caught:
		ghost.play_animation("retreat")
		await ghost.vanish(1.4, "ghost_disappear")
		think("It did not frighten her. It reminded her of something.")
	AudioManager.music(NightManager.definition.music, 5.0, -9.0)


func _step_towards_player(delta: float, speed: float) -> void:
	if ghost._door_wait > 0.0:
		ghost._door_wait -= delta
		return
	var map := level.get_world_3d().navigation_map
	var path := NavigationServer3D.map_get_path(map, ghost.global_position, player.global_position, true)
	if path.size() > 1:
		var next := path[1]
		next.y = ghost.global_position.y
		ghost.face(next, delta * 4.0)
		var motion := ghost.global_position.move_toward(next, speed * delta) - ghost.global_position
		# A navigation link can cross a closed leaf. Do not teleport through it.
		if ghost.move_and_collide(motion):
			ghost._handle_door(motion.normalized())
