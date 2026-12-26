extends Node
## Triggers every scripted event of one night through its real conditions and checks that it ends cleanly;
## then the ambient variations, being caught, the bell, the censer, a seal under pressure and hiding.
##   godot --headless --path . res://tests/events_test.tscn -- --test --slot=e3 --night=3

const ROOM_SPOTS := {&"entrance": "start", &"hall": "hall_far", &"office": "office_stand", &"archive": "archive_back", &"corridor": "corridor_near",
	&"mourning": "mourning_center", &"maintenance": "maint_shelf", &"stair_main": "crypt_entry", &"crypt": "crypt_center", &"sealed": "sealed_stand"}
const ALL: Array[StringName] = [&"bell", &"censer", &"seal", &"lantern", &"ledger"]

var night := 1
var failures: Array[String] = []
var passed := 0


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--night="): night = int(a.get_slice("=", 1))
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.max_physics_steps_per_frame = 64
	_run.call_deferred()


func _process(_delta: float) -> void:
	if Time.get_ticks_msec() > 54000:
		failures.append("real time limit; event %s, locks %s" % [HorrorEventDirector.active_id, GameManager.lock_reasons()])
		_end()
	var hud := GameManager.hud
	if is_instance_valid(hud):
		if hud.is_reading(): hud.close_reader()
		elif hud.has_choice(): hud.pick_choice(0)


func _sleep(t: float) -> void:
	await get_tree().create_timer(t, false).timeout


func _check(ok: bool, text: String) -> void:
	if ok: passed += 1
	else: failures.append(text)


func _end() -> void:
	set_process(false)
	print("EVENTS night %d: %d checks passed" % [night, passed])
	for f: String in failures: print("  PROBLEM: ", f)
	print("RESULT ", "PASS" if failures.is_empty() else "FAIL")
	get_tree().quit(0 if failures.is_empty() else 1)


func _run() -> void:
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	Engine.time_scale = 8.0
	InventoryManager.reset()
	for r: StringName in ALL:
		if night >= 3: InventoryManager.add_relic(r)
	for res: StringName in [&"oil", &"incense", &"wax"]: InventoryManager.add_resource(res, 5)
	GameManager._enter(night)
	await _sleep(6.0)
	while not NightManager.running or not GameManager.has_control(): await _sleep(0.5)
	HorrorEventDirector.roam_enabled = false
	HorrorEventDirector._ambient_timer = 99999.0
	var level := GameManager.level
	var player := GameManager.player
	var ghost := GameManager.ghost
	for d: Door in level.doors.values():  # so that sight lines and rooms are reachable
		if d.id != &"D_ENTRANCE": GameManager.set_flag("unlocked_" + d.id)
	var defs: Array = HorrorEventDirector._events.map(func(e: Dictionary) -> HorrorEventDefinition: return e["def"])
	for def: HorrorEventDefinition in defs:
		for f: StringName in def.requires: GameManager.set_flag(f)
		HorrorEventDirector.since_major = 999.0
		var room: StringName = def.rooms[0] if not def.rooms.is_empty() else &"hall"
		var spot := level.anchor(ROOM_SPOTS[room])
		if room == &"stair_main": spot = Vector3(0, -4.0, -44.8)
		if def.near != Vector3.INF:
			var toward := (level.anchor("crypt_center") if def.near.y < -4 else Vector3(0, 0, -20)) - def.near
			toward.y = 0
			spot = def.near + toward.normalized() * def.near_distance * 0.6
		if def.in_view != Vector3.INF and def.near == Vector3.INF:
			spot = _viewpoint(def, room, spot)
		_place(spot)
		if def.in_view != Vector3.INF: _aim(def.in_view)
		elif def.out_of_view != Vector3.INF: _aim(player.global_position * 2.0 - def.out_of_view)
		var t := 0.0
		while not HorrorEventDirector.has_fired(def.id) and t < 14.0:
			await _sleep(0.25)
			t += 0.25
		if not HorrorEventDirector.has_fired(def.id):
			_check(false, "%s did not start (room %s, wanted %s, view %s)" % [def.id, player.room, def.rooms, def.in_view != Vector3.INF and player.can_see(def.in_view)])
			continue
		t = 0.0
		while HorrorEventDirector.active_id == def.id and t < def.timeout + 5.0:
			await _sleep(0.25)
			t += 0.25
			if ghost.is_present() and int(t) % 3 == 0 and player.has_method("_place_head") and GameManager.has_control():
				_aim(ghost.head_position())
			if player.is_caught: break
		_check(t < def.timeout - 1.0, "%s ran into its time limit" % def.id)
		var wait_time := 0.0
		while (not GameManager.has_control() or ghost.is_present()) and wait_time < 16.0:
			await _sleep(0.5)
			wait_time += 0.5
		_check(GameManager.has_control(), "%s left locks %s" % [def.id, GameManager.lock_reasons()])
		_check(not ghost.is_present(), "%s left her standing (state %d)" % [def.id, ghost.state])
	for id: StringName in NightManager.definition.ambient_events:
		_check(HorrorEventDirector.ambient.has_method("_" + id), "ambient %s missing" % id)
		HorrorEventDirector.ambient.perform(id)
	await _sleep(8.0)
	if night >= 4: await _hunt_tests(level, player, ghost)
	_end()


func _viewpoint(def: HorrorEventDefinition, room: StringName, fallback: Vector3) -> Vector3:
	var level := GameManager.level
	var best := fallback
	var best_d := 0.0
	for p: Vector3 in level.patrol_points:
		if level.room_at(p) != room: continue
		var d := p.distance_to(def.in_view)
		if d > best_d and d > 9.0 and level.clear_line(p + Vector3.UP * 1.62, def.in_view):
			best_d = d
			best = p
	return best


func _place(p: Vector3) -> void:
	GameManager.player.teleport(GameManager.level.snap_to_floor(p) + Vector3.UP * 0.05, 0.0)


func _aim(point: Vector3) -> void:
	var player := GameManager.player
	var dir := point - (player.global_position + Vector3.UP * Player.EYE)
	player.rotation.y = atan2(-dir.x, -dir.z)
	player._pitch = clampf(atan2(dir.y, Vector2(dir.x, dir.z).length()), -1.4, 1.4)


func _hunt_tests(level: BellwetherLevel, player: Player, ghost: MournerController) -> void:
	# The bell interrupts a hunt.
	_place(level.anchor("crypt_center"))
	await _sleep(0.5)
	ghost.harmless = false
	ghost.begin_stalking(Vector3(0, -8, -84))
	ghost.begin_hunt()
	await _sleep(2.2)
	_check(ghost.state == MournerController.State.HUNTING, "hunt did not begin (state %d)" % ghost.state)
	player.relics.equip(&"bell")
	player.relics.use_current()
	await _sleep(1.2)
	_check(ghost.state == MournerController.State.DISRUPTED, "the bell did not interrupt the hunt (state %d)" % ghost.state)
	ghost.vanish(0.1)
	await _sleep(0.6)
	# A sealed door holds her for a while and then gives way.
	var door := level.door(&"D_CORRIDOR")
	door.set_locked(false)
	door.close(0.1)
	_place(Vector3(7.5, 0, -12))
	await _sleep(0.6)
	door.apply_seal(30.0)
	ghost.begin_stalking(Vector3(12, 0, -14))
	ghost._last_known = player.global_position
	ghost.state = MournerController.State.HUNTING
	await _sleep(4.0)
	_check(door.is_sealed() and level.room_at(ghost.global_position) == &"corridor", "the seal did not hold her (sealed %s, she is in %s)" % [door.is_sealed(), level.room_at(ghost.global_position)])
	ghost.vanish(0.1)
	await _sleep(0.6)
	_check(door.strain(100.0) and not door.is_sealed(), "the seal never breaks")
	# Hiding unseen: she passes by.
	var spot: HidingSpot = get_tree().get_nodes_in_group(&"hiding_spots")[0]
	player.teleport(level.snap_to_floor(spot.global_position + Vector3(-1.0, -0.9, 0)), 0.0)
	spot.trigger(player)
	await _sleep(1.2)
	_check(player.is_hiding() and not ghost.can_see_player(), "hiding does not hide")
	spot.leave()
	await _sleep(1.2)
	_check(not player.is_hiding() and GameManager.has_control(), "cannot leave the hiding place")
	# Being caught: the scene plays, the caretaker wakes elsewhere, control returns.
	_place(level.anchor("crypt_center"))
	await _sleep(0.4)
	var before := NightManager.burden
	ghost.begin_stalking(level.anchor("crypt_center") + Vector3(0, 0, -4))
	ghost.begin_hunt()
	var t := 0.0
	while not player.is_caught and t < 12.0:
		await _sleep(0.2)
		t += 0.2
	_check(player.is_caught, "she never reached a player who stands still")
	t = 0.0
	while (player.is_caught or not GameManager.has_control()) and t < 14.0:
		await _sleep(0.25)
		t += 0.25
	_check(GameManager.has_control() and not player.is_caught, "control did not come back after being caught, locks %s" % [GameManager.lock_reasons()])
	_check(NightManager.burden == before + 1, "burden was not counted")
	_check(not ghost.is_present(), "she stayed after catching the player")
