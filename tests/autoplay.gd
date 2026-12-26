extends Node
## Plays nights by itself through the real interaction system.
##   godot --headless --path . res://tests/autoplay.tscn -- --test --slot=n3 --night=3 [--reload] [--ending=good]
## For every task it checks that a walkable path exists and that no closed door on it is beyond the player,
## that the interaction ray really hits the object, and that the task completes.

var night := 1
var reload_each_stage := false
var ending := "good"
var secrets := 0
var problems: Array[String] = []
var _stage: StringName = &""
var _choice_try := 0
var _stall := 0.0
var _seen: Dictionary = {}
var _reloaded: Dictionary = {}
var _busy := false
var _stages_done: Array = []
var _started := false
var _limit := 1500.0
var _clock := 0.0
var _finished := false
var _keep_ghost := false


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--night="): night = int(a.get_slice("=", 1))
		if a == "--reload": reload_each_stage = true
		if a.begins_with("--ending="): ending = a.get_slice("=", 1)
		if a == "--ghost": _keep_ghost = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	Engine.max_physics_steps_per_frame = 64
	_launch.call_deferred()


func _launch() -> void:
	# Moves to the root, so that it survives the scene changes of the game.
	var root := get_tree().root
	get_parent().remove_child(self)
	root.add_child(self)
	Engine.time_scale = 10.0
	GameManager.flags.clear()
	InventoryManager.reset()
	var give := {4: [&"bell"], 5: [&"bell", &"censer"], 6: [&"bell", &"censer", &"seal"], 7: [&"bell", &"censer", &"seal", &"lantern", &"ledger"]}
	for r: StringName in give.get(night, []): InventoryManager.add_relic(r)
	if night >= 5: InventoryManager.add_resource(&"incense", 3)
	if night >= 6: InventoryManager.add_resource(&"wax", 2)
	if ending == "secret":
		for i in range(1, 8): InventoryManager.add_secret("card_%d" % i)
	NightManager.night_finished.connect(func(n: int) -> void:
		if n < 7: _report(true))
	GameManager.flag_changed.connect(func(f: StringName, v: Variant) -> void:
		if f == &"finished": 
			print("ENDING ", v)
			if v != ending: problems.append("expected ending %s, got %s" % [ending, v])
			_report(true))
	GameManager._enter(night)
	_started = true


func _report(ok: bool) -> void:
	if _finished: return
	_finished = true
	print("NIGHT %d %s  stages=%s  time=%.0fs  events=%s  not fired=%s" % [night, "COMPLETE" if ok else "FAILED", _stages_done, _clock, HorrorEventDirector.history, HorrorEventDirector.pending_ids()])
	for p: String in problems: print("  PROBLEM: ", p)
	print("RESULT ", "PASS" if ok and problems.is_empty() else "FAIL")
	get_tree().quit(0 if ok and problems.is_empty() else 1)


func _problem(text: String) -> void:
	if not _seen.has(text):
		_seen[text] = true
		problems.append(text)


func _process(delta: float) -> void:
	if not _started or _finished: return
	_clock += delta
	if Time.get_ticks_msec() > 52000:
		_problem("real time limit in stage %s, locks %s, event %s, open: %s" % [_stage, GameManager.lock_reasons(), HorrorEventDirector.active_id, _open_ids()])
		_report(false)
		return
	if _clock > _limit:
		_problem("time limit in stage %s, locks %s, event %s, open: %s" % [_stage, GameManager.lock_reasons(), HorrorEventDirector.active_id, _open_ids()])
		_report(false)
		return
	var hud := GameManager.hud
	if not is_instance_valid(hud) or not is_instance_valid(GameManager.player): return
	if hud.is_reading():
		hud.close_reader()
		return
	if hud.has_choice():
		_answer(hud)
		return
	if not NightManager.running or not GameManager.has_control() or _busy: return
	if NightManager.stage_id() != _stage:
		_stage = NightManager.stage_id()
		_stages_done.append(_stage)
		_choice_try = 0
		_stall = 0.0
		if reload_each_stage and not _reloaded.has(_stage) and NightManager.stage_index > 0:
			_reloaded[_stage] = true
			_reload()
			return
	_stall += delta
	if _stall > 420.0:
		_problem("stalled in stage %s: %s (locks %s, event %s)" % [_stage, _open_ids(), GameManager.lock_reasons(), HorrorEventDirector.active_id])
		_report(false)
		return
	_busy = true
	await _act()
	_busy = false


func _reload() -> void:
	_busy = true
	await get_tree().create_timer(0.5).timeout
	if not GameManager.continue_game(): _problem("could not reload in stage %s" % _stage)
	_stage = &""
	await get_tree().create_timer(1.0).timeout
	_busy = false


func _open_ids() -> Array:
	return NightManager.objectives.active().map(func(d: ObjectiveDefinition) -> String: return NightManager.objectives.label(d))


func _answer(hud: GameHUD) -> void:
	var buttons: int = hud._choice.find_children("*", "Button", true, false).size()
	var index := _choice_try % buttons
	if NightManager.stage_id() == &"name":
		index = {"bad": 0, "good": 1, "secret": 4}[ending]
	_choice_try += 1
	hud.pick_choice(index)


func _act() -> void:
	var level := GameManager.level
	for d: ObjectiveDefinition in NightManager.objectives.active():
		if d.kind == ObjectiveDefinition.Kind.DISCOVERY: continue
		for it: Node in get_tree().get_nodes_in_group(&"interactable"):
			if it.is_queued_for_deletion() or not it.has_meta("objective") or it.get_meta("objective") != d.id: continue
			var target := it as Interactable
			if target.enabled:
				await _use(target)
				return
			if target.has_meta("mark"):
				await _reveal(target.get_meta("mark"))
				return
	for it: Node in get_tree().get_nodes_in_group(&"interactable"):
		if it.has_meta("mark") and not it.is_queued_for_deletion() and NightManager.objectives.is_active(&"n4_wall"):
			await _wall_marks()
			return
	await _special(level)


## Objectives without one single object to use.
func _special(level: BellwetherLevel) -> void:
	var o := NightManager.objectives
	var player := GameManager.player
	if o.is_active(&"n1_descend"): _go(level.anchor("crypt_entry"))
	elif o.is_active(&"n4_down"): _go(level.anchor("passage_mid"))
	elif o.is_active(&"n5_doors"):
		for id: StringName in [&"D_ARCHIVE", &"D_CORRIDOR", &"D_STAIR"]:
			if GameManager.flag("n5_sealed_" + id): continue
			var door := level.door(id)
			var toward := (Vector3(0, 0, -22) - door.global_position) * Vector3(1, 0, 1)
			_go(door.global_position + (Vector3(0, 0, 1) if id == &"D_STAIR" else Vector3(signf(toward.x), 0, 0)) * 1.4)
			_aim(door.global_position + Vector3.UP * 1.3)
			if player.relics.current == null or player.relics.current.id != &"seal": player.relics.equip(&"seal")
			await _sleep(0.3)
			player.relics.use_current()
			await _sleep(4.5)
			return
	elif o.is_active(&"n7_ritual"):
		_go(level.anchor("sealed_stand") + Vector3(0, 0, 0.4))
		_aim(level.anchor("bier") + Vector3(0, -0.1, 0.65))
		var next: StringName = [&"lantern", &"censer", &"seal", &"bell"][clampi(o.progress(&"n7_ritual"), 0, 3)]
		if player.relics.current == null or player.relics.current.id != next: player.relics.equip(next)
		await _sleep(0.5)
		if next == &"censer" and RelicField.smoke_at(level.anchor("bier")) > 0.1:
			await _sleep(2.0)
			return
		player.relics.use_current()
		await _sleep(5.0)
	elif o.is_active(&"n7_face"):
		_go(level.anchor("sealed_stand"))
		if GameManager.ghost.is_present(): _aim(GameManager.ghost.head_position())
	elif o.is_active(&"n3_return") and not HorrorEventDirector.has_fired(&"n3_first_threat"):
		_go(level.anchor("corridor_mid"))
	elif o.is_active(&"n3_return") or o.is_active(&"n4_return") or o.is_active(&"n5_return"):
		_go(level.anchor("office_stand"))
	await _sleep(0.4)


func _go(p: Vector3) -> void:
	GameManager.player.teleport(GameManager.level.snap_to_floor(p) + Vector3.UP * 0.05, GameManager.player.rotation.y)


func _aim(point: Vector3) -> void:
	var player := GameManager.player
	var from := player.global_position + Vector3.UP * Player.EYE
	var dir := point - from
	player.rotation.y = atan2(-dir.x, -dir.z)
	player._pitch = clampf(atan2(dir.y, Vector2(dir.x, dir.z).length()), -1.45, 1.45)


func _sleep(t: float) -> void:
	await get_tree().create_timer(t, false).timeout


func _floor_below(p: Vector3) -> Vector3:
	return GameManager.level.snap_to_floor(Vector3(p.x, p.y - 1.2, p.z))


## A place on the walkable floor from which the interaction ray reaches the object.
func _stand_for(target: Interactable) -> Vector3:
	var level := GameManager.level
	var map := level.get_world_3d().navigation_map
	var room := level.room_at(target.global_position)
	for r: float in [1.1, 1.5, 0.8, 1.9]:
		for i in 16:
			var a := TAU * i / 16.0
			var probe := target.global_position + Vector3(cos(a), 0, sin(a)) * (r + target.box_size.x * 0.25)
			for drop: float in [0.9, 1.5, 0.3, 2.2]:
				var p := NavigationServer3D.map_get_closest_point(map, probe - Vector3.UP * drop)
				if Vector2(p.x - probe.x, p.z - probe.z).length() > 0.25 or p.y > target.global_position.y + 0.3: continue
				var eye := p + Vector3.UP * Player.EYE
				if eye.distance_to(target.global_position) > Player.REACH + 0.2: continue
				var q := PhysicsRayQueryParameters3D.create(eye, eye + (target.global_position - eye).normalized() * Player.REACH, 1 | (1 << 3))
				q.collide_with_areas = true
				var hit := level.get_world_3d().direct_space_state.intersect_ray(q)
				if not hit.is_empty() and hit["collider"] == target:
					return p
	_problem("%s in %s (%s): no standing place from which it can be used" % [target.id, room, target.global_position.snappedf(0.1)])
	return Vector3.INF


func _check_route(to: Vector3, label: String) -> void:
	var level := GameManager.level
	for i in 5: await get_tree().physics_frame  # links of doors opened just now
	for door: Door in level.doors.values():  # doors that the player could unlock on the way
		if door.locked and door.key != &"" and InventoryManager.has_key(door.key):
			door.set_locked(false)
			GameManager.set_flag("unlocked_" + door.id)
			await get_tree().physics_frame
			await get_tree().physics_frame
			await get_tree().physics_frame
	var map := level.get_world_3d().navigation_map
	var from := GameManager.player.global_position
	var path := NavigationServer3D.map_get_path(map, from, to, true)
	if path.is_empty() or path[-1].distance_to(to) > 1.0:
		_problem("%s: no walkable route from %s to %s" % [label, from.snappedf(0.1), to.snappedf(0.1)])
		return
	for id: StringName in level.doors:
		var door: Door = level.doors[id]
		if door.is_open: continue
		var shut: bool = door.locked and not (door.key != &"" and InventoryManager.has_key(door.key)) or not door._handle.enabled or door.is_sealed()
		if not shut: continue
		for i in path.size() - 1:
			var a := door.to_local(path[i])
			var b := door.to_local(path[i + 1])
			if a.z * b.z < 0.0 and absf(lerpf(a.x, b.x, a.z / (a.z - b.z))) < door.width * 0.5 and absf(a.y) < 1.5:
				_problem("%s: the way leads through %s, which the player cannot open" % [label, id])


func _use(target: Interactable) -> void:
	var player := GameManager.player
	var id := target.id
	var p := _stand_for(target)
	if p == Vector3.INF:
		target.trigger(player)
		await _sleep(1.0)
		return
	await _check_route(p, String(id))
	player.teleport(p + Vector3.UP * 0.02, player.rotation.y)
	_aim(target.global_position)
	for i in 14: await get_tree().physics_frame
	if not is_instance_valid(target) or not GameManager.has_control(): return
	if player.focus != target:
		_aim(target.global_position)
		for i in 10: await get_tree().physics_frame
	if not is_instance_valid(target) or not GameManager.has_control(): return
	if player.focus != target:
		_problem("%s: looking at it selects %s" % [id, player.focus.id if player.focus else &"nothing"])
	if target.hold_time > 0.0:
		for i in int(target.hold_time * 60.0) + 5:
			if not is_instance_valid(target) or not target.enabled: break
			target.hold(player, 1.0 / 60.0)
	else:
		target.trigger(player)
	await _sleep(0.6)
	if id == &"n5_switch_0" or String(id).begins_with("n5_switch"):
		await _switches()
	elif id == &"n4_crank":
		await _gears()


func _switches() -> void:
	for lever: int in [1, 3, 0, 2]:
		for it: Node in get_tree().get_nodes_in_group(&"interactable"):
			if (it as Interactable).id == StringName("n5_switch_%d" % lever): (it as Interactable).trigger(GameManager.player)
		await _sleep(0.3)


func _gears() -> void:
	var script := NightManager.script_node
	for i in 3:
		var guard := 0
		while script.get("_gears")[i] != script.get("GEAR_SOLUTION")[i] and guard < 6:
			guard += 1
			for it: Node in get_tree().get_nodes_in_group(&"interactable"):
				if (it as Interactable).id == StringName("n4_gear_%d" % i): (it as Interactable).trigger(GameManager.player)
			await _sleep(0.1)


func _wall_marks() -> void:
	for symbol: int in [2, 4, 1]:
		for it: Node in get_tree().get_nodes_in_group(&"interactable"):
			var t := it as Interactable
			if is_instance_valid(t) and t.id == StringName("n4_mark_%d" % symbol):
				if not t.enabled: await _reveal(t.get_meta("mark"))
				await _use(t)


func _reveal(mark: HiddenMark) -> void:
	var player := GameManager.player
	var id := &"lantern" if mark.kind == HiddenMark.Kind.LANTERN else &"censer"
	var res := &"oil" if id == &"lantern" else &"incense"
	var near := _floor_below(mark.global_position + mark.global_basis.z * 1.2)
	await _check_route(near, String(mark.name))
	player.teleport(near + Vector3.UP * 0.02, player.rotation.y)
	_aim(mark.global_position)
	if InventoryManager.count(res) == 0 and not (id == &"lantern" and (player.relics.get_relic(id) as LanternRelic).lit):
		_problem("%s: no %s left to reveal it with" % [mark.name, res])
		InventoryManager.add_resource(res, 2)
	if player.relics.current == null or player.relics.current.id != id: player.relics.equip(id)
	await _sleep(0.5)
	if id == &"censer" or not (player.relics.get_relic(id) as LanternRelic).lit: player.relics.use_current()
	for i in 40:
		await _sleep(0.2)
		if not is_instance_valid(mark) or mark.was_revealed: return
	_problem("%s: not revealed by the %s" % [mark.name, id])
	mark.revealed.emit()
