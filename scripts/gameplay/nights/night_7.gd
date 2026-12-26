extends NightScript
## Night 7 - the last vigil. Ribbon, the altered burial chamber, the order, the face, the name.

enum Step { LAMP, SMOKE, SEAL, BELL, DONE }

const STEP_TEXT := ["Lamp.", "Smoke.", "Seal.", "Bell."]

var _step := Step.LAMP
var _mistakes := 0
var _socket: SealSocket
var _seven: LevelLight


func _init() -> void:
	stages = [&"ribbon", &"altered", &"ritual", &"face", &"name"]


func setup(resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "There is no outside any more.")
	level.door(&"D_ARCHIVE").set_locked(true, "Shut.")
	level.door(&"D_MOURNING").set_locked(true, "Behind it, many people are sitting very quietly.")
	level.door(&"D_DEEP").set_locked(GameManager.flag(&"n7_way_open") != true, "It has closed itself. The way down has moved.")
	level.door(&"D_UNNAMED").open(Vector3.INF, 0.1, true)
	level.door(&"D_PASSAGE").open(Vector3.INF, 0.1, true)
	for i in range(1, 7):
		level.light("seven_%d" % i).set_on(true)
	level.light(&"sealed_glow").set_on(true)
	document(&"n7_last_page", level.anchor("desk_paper"), 80)
	mourning_card(7, level.anchor("crypt_E6") + Vector3(-0.1, -1.32, 0.7), 60)
	if not resumed:
		for need: Array in [[&"oil", 3], [&"incense", 3], [&"wax", 2]]:
			if InventoryManager.count(need[0]) < need[1]:
				InventoryManager.add_resource(need[0], need[1] - InventoryManager.count(need[0]))
	supply(&"oil", "lamp_oil_tin", level.anchor("crypt_entry") + Vector3(3.0, 0.02, -0.4), 3, &"n7_oil")
	event(&"n7_procession", _procession, {"rooms": [&"hall"], "delay": 2.0, "timeout": 40.0})
	event(&"n7_voices", func() -> void:
		var loop := AudioManager.play("amb_voices_distant", -4.0)
		await wait(9.0)
		if is_instance_valid(loop): loop.queue_free(), {"rooms": [&"crypt"], "delay": 3.0})


func stage_ribbon() -> void:
	HorrorEventDirector.postpone_roaming(70.0)
	task(&"n7_ribbon", "Take the ribbon from the nameless coffin")
	task_spot(&"n7_ribbon", &"n7_take_ribbon", "Take the ribbon", level.anchor("unnamed_tomb"), Vector3(1.6, 1.0, 2.6), func() -> void:
		AudioManager.play_at("ghost_cloth_*", level.anchor("unnamed_tomb"), 0.0)
		InventoryManager.add_key(&"ribbon")
		await say("", "It is warm.", "", 2.6)
		GameManager.set_flag(&"n7_has_ribbon"), 1.2)


## The crypt no longer agrees with its own plan: iron gates have grown between the piers, and only the
## lantern shows which grave still points the way. Each one answered moves the gates again.
func stage_altered() -> void:
	task(&"n7_altered", "Let the graves show you the way down", 3)
	HorrorEventDirector._roam_timer = 20.0
	var marks: Array[HiddenMark] = []
	var order: Array[StringName] = [&"E4", &"W3", &"E5"]
	for i in 3:
		var at := level.anchor("crypt_" + order[i])
		var side := signf(at.x)
		var mark := hidden_mark("n7_way_%d" % i, at + Vector3(-side * 0.25, 0.35, 0), level.anchor_yaw("crypt_" + order[i]), HiddenMark.Kind.LANTERN, [0, 2, 4][i], 0.8)
		var it := task_spot(&"n7_altered", "n7_grave_%d" % i, "Speak the name on the stone", at, Vector3(1.0, 1.6, 2.2), _answer.bind(i, order[i]), 1.5)
		if it:
			it.enabled = false
			it.set_meta("mark", mark)
			mark.revealed.connect(it.enable)
			marks.append(mark)
	reserve_for_marks(&"n7_altered", &"oil", level.anchor("crypt_entry") + Vector3(3.0, 0.02, -0.4), marks, &"n7_reserve")


func _answer(i: int, crypt: StringName) -> void:
	var who: String = ["Hester", "Alden", "Thaddeus"][i]
	AudioManager.play_at("bell_reversed", level.anchor("crypt_" + crypt), -2.0, 30.0)
	level.flicker_near(player.global_position, 20.0, 2.0)
	await say("", "\"%s.\" Behind the stone, something that has listened for a long time stops listening." % who, "", 4.0)
	if objectives.progress(&"n7_altered") == 2:
		GameManager.set_flag(&"n7_way_open")
		level.door(&"D_DEEP").set_locked(false)
		level.door(&"D_DEEP").open(Vector3.INF, 4.0)


func stage_ritual() -> void:
	GameManager.set_flag(&"n7_way_open")
	HorrorEventDirector.roam_enabled = false
	ghost.vanish(0.5)
	level.door(&"D_DEEP").set_locked(false)
	_step = int(GameManager.flag(&"n7_step", 0)) as Step
	_mistakes = 0
	task(&"n7_ritual", "Finish the vigil in the order in which it was made", 4)
	for i in int(_step):
		done(&"n7_ritual")
	_socket = SealSocket.new()
	level.dynamic.add_child(_socket)
	_socket.global_position = level.anchor("bier") + Vector3(0, -0.1, 0.65)
	_socket.accepts = _accept_seal
	if _step > Step.SEAL:
		_socket.remove_from_group(&"seal_sockets")
	_socket.sealed.connect(func() -> void: _perform(Step.SEAL))
	var bell: BellRelic = player.relics.get_relic(&"bell")
	bell.rung.connect(func(_w: Vector3) -> void: _perform(Step.BELL))
	_ritual_reserve(_step)
	_watch_relics()


func _ritual_reserve(step: Step) -> void:
	if step >= Step.BELL:
		return
	while step == Step.SMOKE and _step == step and RelicField.smoke_at(level.anchor("bier")) > 0.4:
		await wait(0.5)
	var kind: StringName = [&"oil", &"incense", &"wax"][step]
	var where := level.anchor("sealed_entry") + Vector3(1.0, 0.02, -0.6)
	reserve(&"n7_ritual", kind, where, func() -> bool: return _step == step, "n7_reserve_" + kind)


func _accept_seal() -> bool:
	if not open(&"n7_ritual") or not _near_bier():
		return false
	if _step < Step.SEAL:
		_wrong_order()
	return _step == Step.SEAL


func _near_bier() -> bool:
	return player.room == &"sealed" and player.global_position.distance_to(level.anchor("bier")) < 6.5


func _watch_relics() -> void:
	while is_inside_tree() and open(&"n7_ritual"):
		if _near_bier():
			if _step == Step.LAMP and RelicField.lantern_strength > 0.3:
				_perform(Step.LAMP)
			elif _step == Step.SMOKE and RelicField.smoke_at(level.anchor("bier")) > 0.4:
				_perform(Step.SMOKE)
			elif _step == Step.LAMP and RelicField.smoke_at(level.anchor("bier")) > 0.6:
				_perform(Step.SMOKE)
				await wait(12.0)
		await wait(0.25)


func _perform(step: Step) -> void:
	if not open(&"n7_ritual") or not _near_bier():
		return
	if step != _step:
		if step > _step:
			_wrong_order()
		return
	_step = (int(_step) + 1) as Step
	GameManager.set_flag(&"n7_step", int(_step))
	_ritual_reserve(_step)
	hud.say("", STEP_TEXT[step], "", 2.5)
	AudioManager.play("sting_soft_%d" % (int(step) % 3 + 1), -8.0)
	AudioManager.music("mus_ritual", 3.0, -6.0)
	level.light("seven_%d" % (int(step) + 1)).disturb(1.5)
	done(&"n7_ritual")


func _wrong_order() -> void:
	_mistakes += 1
	AudioManager.play("ledger_reject", -2.0)
	hud.hint("Not yet. Something was to come first.")
	player.shake(0.4)
	if _mistakes >= 2 and ghost.is_free():
		# She rises early and comes for the caretaker; the ritual waits until she has been kept off.
		_mistakes = 0
		ghost.begin_stalking(level.anchor("sealed_far"))
		ghost.begin_approach()


## She does not attack here. Whoever runs from her has not understood, and she simply begins again.
func stage_face() -> void:
	task(&"n7_face", "Do not look away from her")
	HorrorEventDirector.roam_enabled = false
	_face()


func _face() -> void:
	while player.room != &"sealed":
		await wait(0.3)
	player.relics.stow()
	ghost.harmless = true
	AudioManager.music("mus_ritual", 2.0, -5.0)
	AudioManager.hush(3.0)
	ghost.place(level.anchor("sealed_far"), level.anchor("bier"), "emerge")
	await wait(2.0)
	var held := 0.0
	var need := 13.0
	while is_inside_tree() and held < need:
		await get_tree().physics_frame
		if not is_inside_tree():
			return
		var d := get_physics_process_delta_time()
		var looking := player.can_see(ghost.head_position())
		held = held + d if looking else maxf(0.0, held - d * 1.6)
		AudioManager.set_threat(0.4 + 0.5 * held / need)
		var toward := player.global_position + (ghost.global_position - player.global_position).normalized() * lerpf(8.5, 1.5, held / need)
		toward.y = ghost.global_position.y
		ghost.face(player.global_position, d * 3.0)
		if looking:
			ghost.play_animation("glide")
			ghost.global_position = ghost.global_position.move_toward(toward, d * 1.3)
		else:
			ghost.play_animation("breathe_slow")
	AudioManager.set_threat(0.25)
	ghost.play_animation("reach")
	await say("", "She holds out both arms. She has nothing in them. It is the heaviest thing that you have ever seen anybody carry.", "", 6.0)
	done(&"n7_face")


func stage_name() -> void:
	GameManager.lock(&"ending")
	task(&"n7_name", "Call her by her name")
	ghost.harmless = true
	if not ghost.is_present():
		ghost.place(player.global_position - player.global_basis.z * 1.8, player.global_position, "reach")
	await wait(0.6)
	if not InventoryManager.has_relic(&"ledger"):
		InventoryManager.add_relic(&"ledger")
	player.relics.equip(&"ledger")
	await wait(1.6)
	var options := ["Constance Bellwether", "Orpha Teague", "Your own name", "Leave the line empty"]
	var secret := InventoryManager.secrets.size() >= 7
	if secret:
		options.append("Orpha Bellwether")
	var pick: int = await hud.choose("The ninth line", "The paper is waiting.", options, false)
	NightManager.running = false
	var ending: String = "good" if pick == 1 else ("secret" if pick == 4 else "bad")
	done(&"n7_name")
	await Endings.play(ending, pick)


func _procession() -> void:
	AudioManager.hush(7.0, 25.0)
	for i in 4:
		var b := BearerFigure.new()
		level.dynamic.add_child(b)
		b.cross(Vector3(-1.2 if i % 2 else 1.2, 0, -12.0 - i * 0.9), Vector3(-1.2 if i % 2 else 1.2, 0, -30.0))
	await wait(14.0)
