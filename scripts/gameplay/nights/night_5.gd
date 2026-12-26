extends NightScript
## Night 5 - no power, the Mortuary Seal, and the empty grave of Constance.

const SWITCHES := ["HALL", "CRYPT", "OFFICE", "ARCHIVE"]
const PLATES := ["a. Beside the coffin of Hester", "b. Beside Ezra", "c. Beside Alden", "d. Constance, 2 November 1918"]
const SEALED_DOORS: Array[StringName] = [&"D_ARCHIVE", &"D_CORRIDOR", &"D_STAIR"]

var _switch_step := 0


func _init() -> void:
	stages = [&"power", &"seal", &"doors", &"tape", &"identify", &"grave", &"close"]


func setup(_resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "It will not even rattle now.")
	level.door(&"D_DEEP").set_usable(false)
	level.door(&"D_PASSAGE").open(Vector3.INF, 0.1, true)
	level.door(&"D_UNNAMED").open(Vector3.INF, 0.1, true)
	for i in range(1, 5):
		level.light("hall_candle_%d" % i).set_on(i == 2)
	if not GameManager.flag(&"n5_power"):
		level.set_power(false, true)
		level.light(&"desk_lamp").set_on(false)
	document(&"n5_note", level.anchor("desk_paper"), 80)
	document(&"n5_switches", level.anchor("office_photo") + Vector3(0, 0, 0.02), 0, "photo_loose")
	mourning_card(5, level.anchor("unnamed_corner") + Vector3(0, 0.03, 0), 30)
	supply(&"incense", "incense_pouch", level.anchor("maint_shelf"), 2, &"n5_inc")
	event(&"n5_bearers", _bearers, {"rooms": [&"hall"], "requires": [&"n5_power_on"], "weight": HorrorEventDefinition.Weight.MINOR, "delay": 3.0, "timeout": 40.0})
	event(&"n5_long_corridor", _long_corridor, {"rooms": [&"corridor"], "requires": [&"n5_seal"], "weight": HorrorEventDefinition.Weight.MAJOR, "downtime": 40.0, "needs_ghost_free": true, "delay": 1.5, "in_view": level.anchor("corridor_mid") + Vector3.UP * 1.6})
	event(&"n5_office_chair", func() -> void:
		AudioManager.play_at("chair_scrape", level.anchor("desk") + Vector3(1, -0.9, 0), 0.0, 14.0)
		await wait(0.8)
		AudioManager.play("scare_office", -5.0)
		think("The chair has been pulled out. For you, or by somebody getting up."), {"rooms": [&"office"], "requires": [&"n5_tape"], "delay": 1.0})


func stage_power() -> void:
	HorrorEventDirector.postpone_roaming(170.0)
	task(&"n5_power_on", "Restore the lighting at the switchboard in the maintenance room")
	var f := level.anchor("fuse_box")
	var door := Assets.find(level.prop_node(&"fuse_box"), "door*")
	if door: door.rotation_degrees.y = -105.0
	for i in 4:
		var it := spot("n5_switch_%d" % i, "Throw: %s" % SWITCHES[[2, 0, 3, 1][i]], f + Vector3(-0.27 + i * 0.18, 0, 0.05), Vector3(0.16, 0.5, 0.3), _throw.bind([2, 0, 3, 1][i], i), false)
		it.hand_animation = "lever_pull"
		it.set_meta("objective", &"n5_power_on")


func _throw(which: int, lever: int) -> void:
	if not open(&"n5_power_on"):
		return
	var node := Assets.find(level.prop_node(&"fuse_box"), "lever_%d*" % (lever + 1))
	if node:
		node.create_tween().tween_property(node, "rotation:x", node.rotation.x + (1.1 if which == _switch_step else 0.0), 0.18)
	AudioManager.play_at("lever", level.anchor("fuse_box"), 0.0)
	if which != _switch_step:
		_switch_step = 0
		AudioManager.play_at("light_break", level.anchor("fuse_box"), -2.0)
		player.shake(0.3)
		hud.hint("The whole board throws itself back.")
		for i in 4:
			var l := Assets.find(level.prop_node(&"fuse_box"), "lever_%d*" % (i + 1))
			if l: l.create_tween().tween_property(l, "rotation:x", 0.0, 0.15)
		return
	_switch_step += 1
	AudioManager.play_at("fuse_on", level.anchor("fuse_box"), -3.0)
	if _switch_step == 4:
		GameManager.set_flag(&"n5_power")
		level.set_power(true)
		done(&"n5_power_on")


func stage_seal() -> void:
	task(&"n5_seal", "Find the ceremonial seal that Pruitt mentions")
	hud.hint("What was hidden with smoke is found with smoke.", 5.0)
	# The mark is in the mourning room, where the vigils were sat; the seal lies behind the panel it opens.
	var at := level.anchor("mourning_wall")
	var mark := hidden_mark(&"n5_panel", at + Vector3(0, 0.1, 0.03), 0.0, HiddenMark.Kind.SMOKE, 6, 0.7)
	for i in 5:
		hidden_mark("n5_foot_%d" % i, Vector3(14.9 + i * 0.55, 0.02, -18.9 - i * 0.55), -135.0, HiddenMark.Kind.FOOTPRINT, 0, 0.34)
	reserve_for_marks(&"n5_seal", &"incense", level.anchor("mourning_center") + Vector3(0.6, 0.05, 1.6), [mark], &"n5_inc_b")
	var it := task_spot(&"n5_seal", &"n5_take_seal", "Press the panel", at + Vector3(0, 0.1, 0.12), Vector3(0.8, 0.8, 0.4), func() -> void:
		AudioManager.play_at("stone_grind", at, -2.0)
		await wait(1.0)
		InventoryManager.add_relic(&"seal")
		InventoryManager.add_resource(&"wax", 4)
		InventoryManager.add_document(&"seal_note")
		player.relics.equip(&"seal")
		await wait(1.0)
		await hud.read(Documents.fetch(&"seal_note")))
	if it:
		it.enabled = false
		it.set_meta("mark", mark)
		mark.revealed.connect(it.enable)


func stage_doors() -> void:
	task(&"n5_doors", "Seal the three doors from inside the memorial hall", 3)
	if not GameManager.flag(&"n5_wax_issued"):
		GameManager.set_flag(&"n5_wax_issued")
		InventoryManager.add_resource(&"wax", 3)
	HorrorEventDirector._roam_timer = 25.0
	var relic: SealRelic = player.relics.get_relic(&"seal")
	for id: StringName in SEALED_DOORS:
		var door := level.door(id)
		door.seal_side = signf(door.to_local(level.anchor("hall_far")).z)
		if GameManager.flag("n5_sealed_" + id):
			door.seal_must_hold = true
			door.apply_seal(400.0)
			done(&"n5_doors")
	relic.sealed.connect(_on_sealed)
	supply(&"wax", "wax_stick", level.anchor("statue") + Vector3(-0.5, -1.18, 0.6), 2, &"n5_wax")
	reserve(&"n5_doors", &"wax", level.anchor("statue") + Vector3(-0.5, -1.18, 0.6), func() -> bool: return true, &"n5_reserve")
	hud.hint("%s   Seal        Left mouse   Press it on a closed door" % SettingsManager.key_name("relic_3"), 7.0)


func _on_sealed(door: Door) -> void:
	if open(&"n5_doors") and SEALED_DOORS.has(door.id) and door.on_seal_side(player.global_position) and not GameManager.flag("n5_sealed_" + door.id):
		GameManager.set_flag("n5_sealed_" + door.id)
		door.seal_strength = 400.0
		door.seal_must_hold = true
		door._refresh_prompt()
		done(&"n5_doors")


## A held position: the recorder plays while something tries the doors one after another.
func stage_tape() -> void:
	for id: StringName in SEALED_DOORS:  # also after loading: the held position begins sealed
		var door := level.door(id)
		door.seal_side = signf(door.to_local(level.anchor("hall_far")).z)
		door.seal_must_hold = true
		if not door.is_sealed():
			door.apply_seal(400.0)
		else:
			door._refresh_prompt()
	task(&"n5_tape", "Play Pruitt's last recording")
	var recorder := level.anchor("hall_candle_2") + Vector3(-1.2, -0.95, 0.5)
	var model := Assets.prop("tape_recorder")
	level.dynamic.add_child(model)
	model.global_position = recorder
	task_spot(&"n5_tape", &"n5_play", "Play", recorder + Vector3.UP * 0.1, Vector3(0.45, 0.4, 0.45), func() -> void:
		HorrorEventDirector.postpone_roaming(120.0)
		AudioManager.play_at("tape_play", recorder, 0.0)
		var hiss := AudioManager.loop_on("tape_hiss", model, -8.0, 12.0)
		_pound_doors()
		await say("Pruitt, on tape", "Sixth night. I have shut the doors with the seal. She is leaning on them.", "voice_tape_pruitt_3", 6.0)
		await wait(2.0)
		await say("Pruitt, on tape", "They wrote down that Constance is dead, and they buried a stone. I looked. There is nobody under it.", "voice_tape_pruitt_4", 7.0)
		await wait(2.0)
		await say("Pruitt, on tape", "The other one, the one with no name, she is the one who never got a stone at all. She sat up for every one of them.", "voice_tape_pruitt_5", 7.5)
		await wait(1.5)
		await say("Pruitt, on tape", "I am going down tomorrow, to say that I am sorry. I think that is all that anybody had to do.", "voice_tape_pruitt_6", 7.0)
		AudioManager.stop_loop(hiss)
		AudioManager.hush(3.0, 40.0, 0.1)
		for id: StringName in SEALED_DOORS:
			level.door(id).seal_side = 0.0
			level.door(id).seal_must_hold = false
			level.door(id).remove_seal(id == &"D_ARCHIVE"))


func _pound_doors() -> void:
	for i in 7:
		await wait(3.6)
		if not is_inside_tree() or not open(&"n5_tape"):
			return
		var d := level.door(SEALED_DOORS[i % 3])
		d.pound()
		player.shake(0.15 + i * 0.04)
		AudioManager.set_threat(0.3 + i * 0.09)
	AudioManager.set_threat(0.0)


func stage_identify() -> void:
	task(&"n5_identify", "Find the photographs of the vigils in the archive catalogue")
	var it := task_spot(&"n5_identify", &"n5_catalog", "Search the catalogue", level.anchor("catalog"), Vector3(0.7, 1.2, 1.2), func() -> void:
		InventoryManager.add_document(&"n5_photo_index")
		await hud.read(Documents.fetch(&"n5_photo_index"))
		while true:
			var pick: int = await hud.choose("Plate 31", "Pruitt said that one stone has nobody under it. Which plate proves it?", PLATES, false)
			if pick == 3:
				break
			hud.hint("That coffin was not empty."), 1.0)
	if it: it.hand_animation = "use_generic"


func stage_grave() -> void:
	task(&"n5_grave", "Open the crypt of Constance Bellwether")
	HorrorEventDirector._roam_timer = 30.0
	task_spot(&"n5_grave", &"n5_open_w4", "Move the slab", level.anchor("crypt_W4"), Vector3(1.0, 1.6, 2.2), func() -> void:
		AudioManager.play_at("stone_grind", level.anchor("crypt_W4"), 2.0)
		player.shake(0.3)
		await wait(1.4)
		InventoryManager.add_document(&"n5_constance_letter")
		await hud.read(Documents.fetch(&"n5_constance_letter")), 4.0)


func stage_close() -> void:
	task(&"n5_return", "Get back to the office before the lights go")
	level.break_lights(0.5, 77)
	AudioManager.play("light_break", -3.0)
	HorrorEventDirector._roam_timer = 4.0
	watch_room(&"n5_return", &"office")


## Two bearers carry nothing across the hall, at the pace of a funeral.
func _bearers() -> void:
	AudioManager.hush(8.0, 25.0)
	for i in 2:
		var b := BearerFigure.new()
		level.dynamic.add_child(b)
		b.cross(Vector3(-7.6 + i * 1.3, 0, -30.0), Vector3(7.6, 0, -29.6 + i * 1.2))
	await wait(12.0)
	think("They were carrying something. There was nothing there, and it was heavy.")


## The far lamps go out one after another, toward the caretaker.
func _long_corridor() -> void:
	var order := [7, 6, 5, 4, 3]
	for i: int in order:
		var l := level.light("corridor_%d" % i)
		if l and absf(l.global_position.z - player.global_position.z) > 4.0:
			l.set_on(false)
			AudioManager.play_at("light_break", l.global_position, -4.0 + i, 40.0)
			await wait(0.9)
	await wait(0.8)
	if player.room == &"corridor" and player.global_position.z > -36.0:
		await Jumpscares.corridor_rush(Vector3(12, 0, maxf(player.global_position.z - 12.0, -47.0)))
	await wait(1.0)
	for i: int in order:
		var l := level.light("corridor_%d" % i)
		if l and not l.broken: l.set_on(level.power)
