extends Node
## godot --headless --path . res://tests/regression_test.tscn -- --test --slot=r5 --night=5
## Each night boots real gameplay. Only the selected test slot is used.

var night := 1
var failures := 0
var player: Player
var ghost: MournerController
var level: BellwetherLevel
var hud: GameHUD


func _ready() -> void:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--night="): night = int(arg.get_slice("=", 1))
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.max_physics_steps_per_frame = 64
	_run.call_deferred()


func _process(_delta: float) -> void:
	if Time.get_ticks_msec() > 47000:
		_check(false, "real time limit, locks %s" % [GameManager.lock_reasons()])
		_end()


func _check(ok: bool, label: String) -> void:
	print("PASS " if ok else "FAIL ", label)
	if not ok: failures += 1


func _end() -> void:
	set_process(false)
	print("REGRESSION night %d: %s" % [night, "PASS" if failures == 0 else "FAIL"])
	get_tree().quit(0 if failures == 0 else 1)


func _sleep(seconds: float) -> void:
	await get_tree().create_timer(seconds, false).timeout


func _loaded() -> void:
	while not NightManager.running or GameManager.is_locked_by(&"loading"):
		await get_tree().process_frame
	HorrorEventDirector.set_physics_process(false)
	level = GameManager.level
	player = GameManager.player
	ghost = GameManager.ghost
	hud = GameManager.hud
	await get_tree().physics_frame


func _run() -> void:
	if "--test" not in OS.get_cmdline_user_args() or SaveManager._slot_suffix() == "" or night < 1 or night > 7:
		_check(false, "expected --test --slot=name --night=1..7")
		_end()
		return
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	Engine.time_scale = 5.0
	InventoryManager.reset()
	if night >= 3: InventoryManager.add_relic(&"bell")
	if night >= 4: InventoryManager.add_relic(&"censer")
	if night >= 6: InventoryManager.add_relic(&"seal")
	if night == 7:
		InventoryManager.add_relic(&"lantern")
		InventoryManager.add_relic(&"ledger")
		InventoryManager.add_resource(&"wax", 1)
		InventoryManager.add_resource(&"oil", 1)
		InventoryManager.add_resource(&"incense", 1)
	if night == 5: InventoryManager.add_resource(&"incense", 1)
	var stages := {3: 2, 4: 3, 5: 1, 7: 2}
	if stages.has(night):
		GameManager.pending_load = {"stage": stages[night], "checkpoint": "continue"}
	GameManager._enter(night)
	await _loaded()
	match night:
		1:
			_subtitles()
			await _checkpoints()
		2:
			_streams()
			await _captures()
			await _interrupted_scares()
		3: await _corridor()
		4:
			await _incense(&"n4_inc_a", &"n4_reserve", [&"n4_mark_2", &"n4_mark_4", &"n4_mark_1"])
			await _coffin()
		5:
			await _incense(&"n5_inc", &"n5_inc_b", [&"n5_take_seal"])
			await _hall_seals()
		6: await _lantern()
		7:
			await _ritual()
			await _ending()
	_end()


func _find(id: StringName) -> Interactable:
	for it: Interactable in get_tree().get_nodes_in_group(&"interactable"):
		if it.id == id and not it.is_queued_for_deletion() and it.collision_layer != 0:
			return it
	return null


func _take(id: StringName) -> bool:
	var it := _find(id)
	var ok := it != null and it.can_interact(player)
	_check(ok, "usable " + id)
	if ok: it.trigger(player)
	return ok


func _aim(point: Vector3) -> void:
	var dir := point - player.eye_position()
	player.rotation.y = atan2(-dir.x, -dir.z)
	player._pitch = atan2(dir.y, Vector2(dir.x, dir.z).length())
	player._place_head(player.global_position)
	player.camera.rotation.x = player._pitch


func _start_event(id: StringName) -> void:
	for e: Dictionary in HorrorEventDirector._events:
		var def: HorrorEventDefinition = e["def"]
		if def.id == id:
			HorrorEventDirector._run(def, e["action"])
			return
	_check(false, "missing event " + id)


func _subtitles() -> void:
	var original: bool = SettingsManager.get_value("subtitles")
	SettingsManager.values["subtitles"] = false
	hud.say("", "Thought")
	_check(hud._subtitle_bg.visible, "20 thought visible")
	hud.say("Mrs. Crane", "Speech", "voice_crane_1")
	_check(not hud._subtitle_bg.visible, "20 voiced line replaces and hides thought")
	hud.say("Telephone", "Unvoiced")
	_check(hud._subtitle_bg.visible, "20 essential text visible")
	SettingsManager.values["subtitles"] = true
	hud.say("Mrs. Crane", "Speech", "voice_crane_1")
	_check(hud._subtitle_bg.visible, "20 subtitles on")
	SettingsManager.values["subtitles"] = original


func _checkpoints() -> void:
	var path := SaveManager.DIR + "/replace.json"
	_check(SaveManager._write(path, {"stage": 2}), "8 initial checkpoint")
	_check(not SaveManager._replace(path + ".missing", path) and SaveManager._read(path).get("stage") == 2, "8 failed rename preserves checkpoint")
	_check(DirAccess.rename_absolute(path, path + ".bak") == OK and SaveManager._read(path).get("stage") == 2, "8 interruption between renames")
	_check(SaveManager._write(path, {"stage": 3}) and SaveManager._read(path).get("stage") == 3, "8 replacement wins over backup")
	var start := SaveManager.load_night_start(1)
	var where := level.anchor("hall_far")
	player.teleport(where, 0.35)
	if not _take(&"card_1"): return
	hud.close_reader()
	await _sleep(0.3)
	var data := SaveManager.load_game()
	_check(data.get("checkpoint") == "continue" and data.get("stage") == 0 and not SaveManager.is_continue(start), "9 stage zero discriminator")
	data.erase("checkpoint")
	_check(SaveManager._write(SaveManager.CURRENT, data) and GameManager.continue_game(), "9 legacy Continue")
	await _loaded()
	_check(player.global_position.distance_to(where) < 1.0 and InventoryManager.secrets.has(&"card_1"), "9 card and position restored")
	_check(SaveManager.load_night_start(1) == start, "9 original restart intact")


func _streams() -> void:
	for id: String in ["ghost_presence", "ghost_breath_near"]:
		var loop := AudioManager.loop_on(id, ghost)
		var shot := AudioManager.play_at(id, player.eye_position())
		_check(loop != null and shot != null and loop.stream != shot.stream and (loop.stream as AudioStreamOggVorbis).loop and not (shot.stream as AudioStreamOggVorbis).loop, "19 separate loop and one-shot " + id)
		AudioManager.stop_loop(loop)


func _captures() -> void:
	var door := level.door(&"D_HALL")
	door.close(0.1, true)
	await _sleep(0.4)
	player.teleport(door.global_position + Vector3.BACK * 0.48, 0.0)
	ghost.place(door.global_position + Vector3.FORWARD * 0.48, player.global_position)
	ghost.set_physics_process(false)
	ghost.global_position = door.global_position + Vector3.FORWARD * 0.48
	ghost.begin_approach()
	_check(not ghost._catch() and not player.is_caught, "10 closed double door blocks catch at centre seam")
	door.apply_seal(30.0)
	ghost._enter(MournerController.State.HUNTING)
	ghost._last_known = player.global_position
	ghost._hunt(0.016, player, NightManager.definition, 0.96, false)
	_check(not player.is_caught and door.is_sealed(), "10 sealed door blocks hunt")
	_check(door.strain(100.0) and not door.is_sealed(), "10 seal still fails")
	var at := Vector3(0, 0, -12)
	player.teleport(at, 0.0)
	var spot := HidingSpot.new()
	spot.box_size = Vector3(0.6, 1.8, 0.6)
	level.dynamic.add_child(spot)
	spot.global_position = at + Vector3.UP * 0.9
	ghost.global_position = at + Vector3.FORWARD * 4.0
	ghost.face(ghost.global_position + Vector3.FORWARD)
	ghost.begin_approach()
	spot.trigger(player)
	await _sleep(1.0)
	ghost.global_position = at + Vector3.FORWARD * 0.85
	ghost._physics_process(0.016)
	_check(player.is_hiding() and ghost.state == MournerController.State.SEARCHING and not ghost._catch(), "11 unseen approach searches")
	await spot.leave()
	ghost.begin_approach()
	ghost.face(at)
	spot.trigger(player)
	await _sleep(1.0)
	_check(player.hidden_while_seen, "11 approach witnessed entry")
	var before := NightManager.burden
	ghost._physics_process(0.016)
	_check(player.is_caught, "10 clear path permits witnessed catch")
	while player.is_caught: await _sleep(0.25)
	_check(NightManager.burden == before + 1 and not player.is_hiding() and spot.can_interact(player), "12 burden and vacant hiding spot")
	player.teleport(at, 0.0)
	spot.trigger(player)
	await _sleep(1.0)
	_check(player.is_hiding(), "12 hiding spot can be reused")
	await spot.leave()


func _interrupted_scares() -> void:
	# Keep the old nodes alive for these checks so stale writes would be observable.
	var from := player.global_position + Vector3.FORWARD * 4.0
	Jumpscares.corridor_rush(from)
	GameManager.session += 1
	await _sleep(1.2)
	_check(ghost.animation == "walk_disturbed", "18 cancelled before rush")
	Jumpscares.corridor_rush(from)
	while ghost.animation != "head_tilt": await get_tree().process_frame
	GameManager.session += 1
	await _sleep(2.0)
	_check(GameManager.is_locked_by(&"corridor_rush") and ghost.is_present(), "18 late rush cannot release next lock")
	player.release_view(&"corridor_rush")
	GameManager.unlock(&"corridor_rush")
	Jumpscares.reflection(player.eye_position() + player.camera.global_basis.z * 3.0)
	GameManager.session += 1
	Jumpscares._set_layers(ghost, 2)
	await _sleep(0.7)
	var mesh := ghost.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	_check(mesh.layers == 2, "18 stale reflection does not restore layers")
	Jumpscares.corridor_rush(from)
	_check(GameManager.continue_game(), "18 reload during initial rush wait")
	await _loaded()
	await _sleep(1.5)
	_check(GameManager.has_control() and ghost.is_free(), "18 new scene retains control")


func _corridor() -> void:
	var end := level.anchor("corridor_end")
	player.teleport(end + Vector3.BACK, 0.0)
	HorrorEventDirector.encounters.closer_when_unseen([end], 55.0, 5.5)
	# A slow frame at boot may eat into a fixed wait; without the fix she would stay for 55 s.
	for i in 40:
		if ghost.is_free(): break
		await _sleep(0.1)
	_check(ghost.is_free(), "15 proximity ends first sighting position")
	player.teleport(level.anchor("corridor_mid"), 0.0)
	_start_event(&"n3_corridor_sight")
	var first := ghost.global_position
	if not _take(&"n3_corridor_end"): return
	_check(ghost.global_position.is_equal_approx(first), "15 mirror waits for the sighting")
	await _sleep(10.0)
	_check(GameManager.flag(&"n3_seen_her") and ghost.is_free() and NightManager.stage_id() == &"marks", "15 reflection completes after sighting")
	player.teleport(Vector3(12, 0, -18), 0.0)
	await _sleep(0.3)
	player.relics.equip(&"bell")
	_start_event(&"n3_first_threat")
	player.relics.use_current()
	await _sleep(3.2)
	_check(ghost.animation == "disrupted" and not player.is_caught, "14 first bell interrupts during opening")
	await _sleep(5.5)
	_check(ghost.is_free() and not HorrorEventDirector.is_busy(), "14 early bell resolves encounter")


func _incense(stock: StringName, backup: StringName, buttons: Array[StringName]) -> void:
	_check(_find(backup) == null, "no emergency incense before ordinary stock")
	if not _take(stock): return
	player.relics.equip(&"censer")
	player.teleport(level.anchor("office_stand"), 0.0)
	InventoryManager.spend(&"incense", InventoryManager.count(&"incense") - 1)
	for attempt in 2:
		player.relics.use_current()
		await _sleep(5.2)
		if attempt == 1:
			_check(SaveManager.save_game() and GameManager.continue_game(), "2/3 reload exhausted incense")
			await _loaded()
			player.relics.equip(&"censer")
		if not _take(backup): return
		_check(InventoryManager.count(&"incense") == 1, "2/3 single replacement after waste %d" % (attempt + 1))
	for id: StringName in buttons:
		var it := _find(id)
		if it == null:
			_check(false, "missing " + id)
			return
		if it.enabled: continue
		if InventoryManager.count(&"incense") == 0 and not _take(backup): return
		var mark := it.get_meta("mark") as HiddenMark
		var at := mark.global_position + mark.global_basis.z * 1.2
		at.y = -8.0 if night == 4 else 0.0
		player.teleport(at, 0.0)
		player.relics.use_current()
		await _sleep(5.2)
		_check(it.enabled and mark.was_revealed, "2/3 smoke reveals " + id)
	_check(_find(backup) == null, "2/3 reserve stops at final reveal")


func _coffin() -> void:
	_start_event(&"n4_behind_door")
	await _sleep(2.0)
	NightManager.script_node.call("_look_inside")
	var focus := player._focus_target
	await _sleep(5.1)
	_check(not HorrorEventDirector.is_busy() and GameManager.is_locked_by(&"n4_coffin") and player._focus_target == focus and focus != Vector3.INF, "16 event leaves coffin lock and view intact")
	await _sleep(2.5)
	hud.close_reader()
	_check(GameManager.has_control() and player._focus_target == Vector3.INF, "16 coffin releases its own control")


func _hall_seals() -> void:
	if not _take(&"n5_take_seal"): return
	await _sleep(2.6)
	hud.close_reader()
	await _sleep(0.5)
	_check(player.relics.is_equipped() and player.hands.held() != null and player.hands.held() == player.relics.current.model, "17 seal retained after note")
	var sides := {&"D_ARCHIVE": Vector3.RIGHT, &"D_CORRIDOR": Vector3.LEFT, &"D_STAIR": Vector3.BACK}
	for id: StringName in sides:
		var door := level.door(id)
		var dir: Vector3 = sides[id]
		var before := InventoryManager.count(&"wax")
		player.teleport(door.global_position - dir * 1.3, 0.0)
		_aim(door.global_position + Vector3.UP * 1.3)
		player.relics.use_current()
		await _sleep(1.0)
		_check(not door.is_sealed() and not GameManager.flag("n5_sealed_" + id) and InventoryManager.count(&"wax") == before, "1 reject outside " + id)
		player.teleport(door.global_position + dir * 1.3, 0.0)
		_aim(door.global_position + Vector3.UP * 1.3)
		player.relics.use_current()
		await _sleep(3.6)
		door._on_interact(player)
		_check(door.is_sealed() and door.seal_must_hold and GameManager.flag("n5_sealed_" + id), "1 hold from hall " + id)
	_check(NightManager.stage_id() == &"tape", "1 recorder stage reached")
	player.teleport(level.door(&"D_ARCHIVE").global_position + Vector3.LEFT * 1.2, 0.0)
	_check(SaveManager.save_game() and GameManager.continue_game(), "1 reload inside archive")
	await _loaded()
	var archive := level.door(&"D_ARCHIVE")
	archive._on_interact(player)
	_check(not archive.is_sealed() and not archive.seal_must_hold, "1 escape restored archive seal")


func _lantern() -> void:
	if not _take(&"n6_take_lantern"): return
	await _sleep(1.5)
	var lamp := player.relics.get_relic(&"lantern") as LanternRelic
	hud.close_reader()
	await _sleep(0.6)
	_check(is_instance_valid(lamp._light) and player.hands.held() == lamp.model, "17 lantern and light survive note")
	InventoryManager.spend(&"oil", InventoryManager.count(&"oil"))
	await _sleep(0.8)
	_check(_find(&"n6_reserve") == null, "4 ordinary tins take priority")
	if not _take(&"n6_oil_a") or not _take(&"n6_oil_b"): return
	InventoryManager.spend(&"oil", InventoryManager.count(&"oil") - 1)
	player.relics.use_current()
	lamp.tick(8.0)
	player.relics.stow()
	var remaining := lamp._fuel
	_check(remaining > 0.0 and remaining < LanternRelic.SECONDS_PER_OIL and SaveManager.save_game() and GameManager.continue_game(), "4 save partly spent oil")
	await _loaded()
	lamp = player.relics.get_relic(&"lantern") as LanternRelic
	await _sleep(0.8)
	_check(is_equal_approx(lamp._fuel, remaining) and _find(&"n6_reserve") == null, "4 fuel survives Continue")
	player.relics.equip(&"lantern")
	for attempt in 2:
		player.relics.use_current()
		lamp.tick(56.0)
		await _sleep(1.0)
		if not _take(&"n6_reserve"): return
		_check(InventoryManager.count(&"oil") == 1, "4 page oil replacement %d" % (attempt + 1))
	var page := _find(&"n6_page_1")
	player.teleport(level.anchor("office_photo") + Vector3(0, -1.0, 1.0), 0.0)
	player.relics.use_current()
	await _sleep(2.0)
	_check(page != null and page.enabled, "4 emergency oil reveals a page")
	lamp.tick(56.0)
	var data := SaveManager.snapshot()
	data["stage"] = 4
	GameManager.restore(data)
	await _loaded()
	if not _take(&"n6_reserve"): return
	var wall := _find(&"n6_open_deep")
	player.teleport(level.anchor("crypt_north_wall") + Vector3(0, -1.0, 1.4), 0.0)
	player.relics.equip(&"lantern")
	player.relics.use_current()
	await _sleep(2.5)
	lamp = player.relics.get_relic(&"lantern") as LanternRelic
	lamp.tick(56.0)
	await _sleep(1.0)
	_check(wall != null and wall.enabled and _find(&"n6_reserve") == null, "4 central mark ends oil reserve")


func _ritual() -> void:
	player.teleport(level.anchor("sealed_stand"), 0.0)
	await _sleep(0.5)
	var socket := NightManager.script_node.get("_socket") as SealSocket
	_aim(socket.global_position)
	player.relics.equip(&"seal")
	player.relics.use_current()
	await _sleep(3.6)
	_check(NightManager.script_node.get("_mistakes") == 1 and InventoryManager.count(&"wax") == 1 and socket.get_child_count() == 0, "5 wrong order penalized without spending wax")
	InventoryManager.spend(&"wax")
	_check(_find(&"n7_reserve_wax") == null, "5 no wax reserve before seal step")
	player.relics.equip(&"lantern")
	player.relics.use_current()
	await _sleep(1.0)
	player.relics.equip(&"censer")
	player.relics.use_current()
	await _sleep(4.5)
	if not _take(&"n7_reserve_wax"): return
	player.relics.equip(&"seal")
	_aim(socket.global_position)
	player.relics.use_current()
	await _sleep(3.5)
	_check(NightManager.objectives.progress(&"n7_ritual") == 3 and InventoryManager.count(&"wax") == 0 and not socket.is_in_group(&"seal_sockets"), "5 one accepted seal")
	InventoryManager.add_resource(&"wax", 1)
	player.relics.use_current()
	await _sleep(1.0)
	_check(InventoryManager.count(&"wax") == 1 and socket.get_child_count() == 1, "5 duplicate press ignored")


func _answer(results: Array[int]) -> void:
	var answer := await hud.choose("Test", "", ["A", "B"], false)
	results.append(answer)


func _ending() -> void:
	player.relics.equip(&"ledger")
	player.relics.use_current()
	hud.close_reader()
	await _sleep(0.3)
	_check(player.relics.is_equipped() and is_instance_valid(player.hands.held()) and player.hands.held() == player.relics.current.model, "17 ledger retained after reading")
	var answers: Array[int] = []
	_answer(answers)
	_answer(answers)
	hud.pick_choice(1)
	await _sleep(0.3)
	_check(answers == [1] and hud.has_choice(), "7 one choice resolves one waiter")
	hud.pick_choice(0)
	_check(answers == [1, 0], "7 second choice independent")
	InventoryManager.add_document(&"n7_last_page")
	var data := SaveManager.snapshot()
	data["stage"] = 4
	GameManager.restore(data)
	await _loaded()
	var journal := InputEventAction.new()
	journal.action = &"journal"
	journal.pressed = true
	hud._input(journal)
	_check(GameManager.is_locked_by(&"ending") and not hud.has_choice(), "7 journal blocked before final choice")
	await _sleep(2.8)
	_check(hud.has_choice() and SaveManager.has_save(), "7 choice and Continue available before selection")
	hud.pick_choice(1)
	await _sleep(0.5)
	_check(not NightManager.running and SaveManager.profile["endings"].has("good") and not SaveManager.has_save(), "6 deferred completion cannot recreate Continue")
