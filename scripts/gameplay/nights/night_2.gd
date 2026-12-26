extends NightScript
## Night 2 - somebody else is in the building, or the building is.

const NAMES := ["Cornelius", "Temperance", "Hester", "Prudence", "Ezra", "Thaddeus", "Alden", "Constance", "The ninth line: \"the watcher\"", "Josiah", "Lydia", "Silas"]


func _init() -> void:
	stages = [&"oil", &"candles", &"archive", &"blank", &"report"]


func setup(_resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "Locked until morning.")
	level.door(&"D_MOURNING").set_locked(true, "Locked. The wood is cold.")
	level.door(&"D_SERVICE").set_locked(true, "Rusted shut.")
	level.door(&"D_UNNAMED").set_locked(true, "There is no handle on this side.")
	level.door(&"D_DEEP").set_usable(false)
	level.door(&"D_PASSAGE").set_usable(false)
	for i in range(1, 5):
		level.light("hall_candle_%d" % i).set_on(i != 3)
	document(&"n2_crane_note", level.anchor("desk_paper"), level.anchor_yaw("desk_paper"))
	mourning_card(2, level.anchor("maint_key") + Vector3(-0.2, 0.05, 0.1), 15)
	event(&"n2_door_open", func() -> void:
		var d := level.door(&"D_STAIR")
		d.open(Vector3.INF, 0.1, true)
		await wait(0.2), {"requires": [&"n2_can"], "out_of_view": level.door(&"D_STAIR").global_position + Vector3.UP * 1.5, "rooms": [&"corridor", &"maintenance", &"office"]})
	event(&"n2_glass", _shadow_on_glass, {"rooms": [&"hall"], "requires": [&"n2_can"], "in_view": level.door(&"D_CORRIDOR").global_position + Vector3(-0.3, 1.5, 0), "near": level.door(&"D_CORRIDOR").global_position, "near_distance": 9.0, "blocked_by": [&"n2_noise"], "needs_ghost_free": true, "delay": 0.4})
	event(&"n2_steps", func() -> void:
		HorrorEventDirector.ambient.perform(&"footsteps_behind")
		await wait(3.5), {"rooms": [&"stair_main"], "requires": [&"n2_oil"]})
	event(&"n2_figure", _crypt_figure, {"rooms": [&"crypt"], "requires": [&"n2_compare"], "weight": HorrorEventDefinition.Weight.MAJOR, "in_view": level.anchor("crypt_far") + Vector3.UP * 1.8, "needs_ghost_free": true, "delay": 0.5, "timeout": 40.0})


func stage_oil() -> void:
	task(&"n2_can", "Fetch the oil can from the maintenance room")
	task(&"n2_oil", "Oil the crypt door mechanisms", 3)
	task_item(&"n2_can", &"n2_oil_can", "Take", "oil_can", level.anchor("oil_can"), 30, func() -> void:
		GameManager.set_flag(&"has_oil"))
	var where := {"n2_mech_door": level.anchor("crypt_door_mech"), "n2_mech_unnamed": level.anchor("unnamed_mech"), "n2_mech_passage": level.anchor("passage_mech")}
	var lines := {"n2_mech_door": "It turns more easily than it should.", "n2_mech_unnamed": "This one was never rusted. It has been worn from the other side.", "n2_mech_passage": "A mechanism, and no door. Only wall."}
	for id: String in where:
		var it := task_spot(&"n2_oil", id, "Oil the mechanism", where[id], Vector3(0.7, 0.8, 0.7), func() -> void:
			AudioManager.play_at("valve_turn", where[id], -4.0)
			think(lines[id]), 1.8)
		if it:
			it.enable_on_flag(&"has_oil")


func stage_candles() -> void:
	InventoryManager.add_resource(&"candle", 3)
	task(&"n2_candles", "Replace the spent candles in the burial chamber", 3)
	for i in [1, 2, 4]:
		var candle := level.light("crypt_candle_%d" % i)
		candle.set_on(bool(GameManager.flag("used_n2_candle_%d" % i)))
		task_spot(&"n2_candles", "n2_candle_%d" % i, "Replace the candles", level.anchor("crypt_candle_%d" % i), Vector3(0.8, 1.2, 0.8), func() -> void:
			InventoryManager.spend(&"candle")
			AudioManager.play_at("match_strike", candle.global_position + Vector3.UP, -2.0)
			await wait(0.5)
			candle.set_on(true), 1.2)


func stage_archive() -> void:
	AudioManager.play_at("object_fall", level.anchor("fallen_box"), 4.0, 90.0)
	level.door(&"D_ARCHIVE").open(Vector3.INF, 0.1, true)
	task(&"n2_noise", "Find what fell in the archive")
	task(&"n2_compare", "Compare the burial register with the plan of the crypts")
	task_item(&"n2_noise", &"n2_box", "Put it back", "archive_box", level.anchor("fallen_box"), 37, func() -> void:
		AudioManager.play_at("coffin_lid", level.anchor("archive_shelf_low"), -12.0)
		think("The box is too heavy to have fallen. The shelf it came from is on the other side of the room."), Vector3(0.7, 0.5, 0.7))
	document(&"burial_register", level.anchor("register") + Vector3(0, -0.08, 0), 170, "ledger_register")
	document(&"crypt_plan", level.anchor("archive_table"), 160, "paper_sheet")
	task_spot(&"n2_compare", &"n2_compare_pick", "Mark the discrepancy", level.anchor("catalog"), Vector3(0.7, 1.2, 1.2), func() -> void:
		while true:
			var pick: int = await hud.choose("Register against plan", "Which line of the register has no grave?", NAMES, false)
			if pick == 8:
				break
			hud.hint("That one has a stone.")
		await say("", "\"The watcher.\" No name, no dates, and no grave.", "", 4.0))


func stage_blank() -> void:
	task(&"n2_blank", "Look at the unlettered crypt on the east wall")
	task_spot(&"n2_blank", &"n2_blank_crypt", "Inspect", level.anchor("crypt_E6"), Vector3(1.0, 1.6, 2.2), func() -> void:
		player.guide_view(level.anchor("crypt_E6") + Vector3(0.6, 0.2, 0), 0.8)
		await say("", "No name. Seven rows of scratches, seven to the row. They are at the height of a hand, if the arm was very long.", "", 6.0)
		AudioManager.play_at("oneshot_whisper_*", level.anchor("crypt_E6"), -4.0, 8.0)
		player.release_view(), 1.0)


func stage_report() -> void:
	task(&"n2_call", "Report to Mrs. Crane by telephone from the office")
	task_spot(&"n2_call", &"n2_phone", "Use the telephone", level.anchor("phone"), Vector3(0.4, 0.35, 0.4), func() -> void:
		GameManager.lock(&"event")
		AudioManager.play("phone_pickup", -4.0)
		await wait(1.2)
		await say("Mrs. Crane", "One name too many. Yes. Which did you think it was?", "voice_phone_1")
		await say("Mrs. Crane", "No. No, do not read it to me. Leave the line as it is.", "voice_phone_2")
		await wait(1.0)
		await say("Mrs. Crane", "Is there somebody with you? I thought that I could hear somebody.", "voice_phone_3")
		AudioManager.play("phone_hangup", -4.0)
		GameManager.unlock(&"event"))


func _shadow_on_glass() -> void:
	var from := Vector3(11.3, 0, -9.6)
	ghost.harmless = true
	ghost.place(from, from + Vector3(0, 0, -5), "walk_slow")
	AudioManager.hush(3.0, 25.0)
	var t := ghost.create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	t.tween_property(ghost, "global_position", from + Vector3(0, 0, -5.4), 5.0)
	await t.finished
	ghost.vanish(0.1)


func _crypt_figure() -> void:
	AudioManager.hush(6.0, 35.0, 0.4)
	ghost.harmless = true
	AudioManager.play_at("bell_distant", level.anchor("crypt_far"), 2.0, 80.0)
	await HorrorEventDirector.encounters.glimpse(level.anchor("crypt_far"), "stand_back", 16.0, 15.0, 2.6)
	AudioManager.play("sting_soft_1", -6.0)
	await wait(2.0)
	think("Somebody was standing there.")
