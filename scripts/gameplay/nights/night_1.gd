extends NightScript
## Night 1 - the building is beautiful, and something about it is slightly wrong.

const CONDITIONS := ["Sound", "Cracked slab", "Damp, water on the stone", "Nameplate missing"]
const CRYPTS := {&"W2": [0, "Temperance. The slab is whole and the brass has been polished."],
	&"W5": [1, "Ezra. A crack runs from corner to corner."],
	&"E3": [2, "Silas. Water has come through and stands on the ledge."]}

var _crane: NPCCrane


func _init() -> void:
	stages = [&"arrive", &"rounds", &"crypt", &"close"]


func setup(resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "It is still raining. The shift has only begun.")
	level.door(&"D_CORRIDOR").set_locked(true, "Restricted. Mrs. Crane was clear about that.")
	level.door(&"D_UNNAMED").set_locked(true, "There is no handle on this side.")
	level.door(&"D_DEEP").set_usable(false)
	level.door(&"D_PASSAGE").set_usable(false)
	level.door(&"D_ARCHIVE").set_locked(true, "Not tonight's work.")
	if not resumed:
		InventoryManager.add_resource(&"candle", 4)
	mourning_card(1, level.anchor("reception_top") + Vector3(-0.35, 0, 0.75), 70)
	spot(&"n1_clock", "Look", level.anchor("clock"), Vector3(0.7, 1.4, 0.4), func() -> void:
		think("It is eleven minutes slow. No - eleven minutes and a little more than when you came in."))
	event(&"n1_metal", func() -> void:
		AudioManager.play_at("oneshot_metal_distant_*", level.anchor("crypt_center"), 4.0, 70.0)
		await wait(2.0), {"rooms": [&"hall"], "requires": [&"n1_office"], "delay": 8.0})
	event(&"n1_candle", func() -> void:
		var c := level.light(&"crypt_candle_1")
		c.set_on(false)
		AudioManager.play_at("candle_out", c.global_position + Vector3.UP, 2.0, 16.0)
		await wait(1.5)
		think("There is no draught down here."), {"rooms": [&"crypt"], "requires": [&"n1_first_crypt"], "near": level.anchor("crypt_candle_1"), "near_distance": 13.0})
	event(&"n1_behind_door", func() -> void:
		AudioManager.hush(5.0, 30.0)
		await wait(1.0)
		AudioManager.play_at("scratch_stone", level.anchor("unnamed_tomb"), 2.0, 22.0)
		await wait(4.0), {"rooms": [&"crypt"], "requires": [&"n1_first_crypt"], "near": level.door(&"D_UNNAMED").global_position, "near_distance": 7.0, "delay": 1.0})
	event(&"n1_bell_far", func() -> void:
		AudioManager.play_at("bell_distant", level.anchor("crypt_far"), 0.0, 80.0)
		await wait(6.0), {"rooms": [&"stair_main", &"crypt"], "requires": [&"n1_crypts"]})


func stage_arrive() -> void:
	task(&"n1_meet", "Speak with the manager at the reception desk")
	_crane = NPCCrane.new()
	level.dynamic.add_child(_crane)
	_crane.stand(level.anchor("crane"), deg_to_rad(level.anchor_yaw("crane")))
	task_spot(&"n1_meet", &"n1_talk", "Speak", level.anchor("crane") + Vector3.UP * 1.3, Vector3(0.8, 1.2, 0.8), _meeting)


func _meeting() -> void:
	GameManager.lock(&"event")
	player.guide_view(level.anchor("crane") + Vector3.UP * 1.55, 1.0)
	_crane.talk(true)
	await say("Mrs. Crane", "You found us, then. People usually drive past twice.", "voice_crane_1")
	await say("Mrs. Crane", "Seven nights. Walk the building, see to the candles, try the locks. It is not difficult work.", "voice_crane_2")
	_crane.gesture()
	await say("Mrs. Crane", "Keys. A torch. And the ledger is on your desk. If anything is irregular, you write it down.", "voice_crane_3")
	AudioManager.play("key_pickup", -4.0)
	player.hands.play_action("pickup")
	InventoryManager.add_key(&"house")
	player.has_flashlight = true
	GameManager.set_flag(&"has_flashlight")
	await say("Mrs. Crane", "You write it down. You do not go and look for it.", "voice_crane_4")
	_crane.talk(false)
	player.release_view()
	GameManager.unlock(&"event")
	hud.hint("%s   Flashlight" % SettingsManager.key_name("flashlight"), 6.0)
	_crane.leave_through(level.door(&"D_ENTRANCE"))


func stage_rounds() -> void:
	task(&"n1_office", "Read your terms in the caretaker's office")
	task(&"n1_candles", "Light the candles in the memorial hall", 4)
	task(&"n1_front", "Try the lock of the front doors")
	side_task(&"n1_wind", "Wind the longcase clock in the entrance hall")
	task_document(&"n1_office", &"contract", level.anchor("desk_paper"), level.anchor_yaw("desk_paper"), "paper_sheet")
	for i in range(1, 5):
		var candle := level.light("hall_candle_%d" % i)
		if GameManager.flag("used_n1_candle_%d" % i):
			candle.set_on(true)
		var it := task_spot(&"n1_candles", "n1_candle_%d" % i, "Light", level.anchor("hall_candle_%d" % i), Vector3(0.7, 1.2, 0.7), func() -> void:
			InventoryManager.spend(&"candle")
			AudioManager.play_at("match_strike", candle.global_position + Vector3.UP, -2.0)
			await wait(0.6)
			AudioManager.play_at("candle_light", candle.global_position + Vector3.UP, -4.0)
			candle.set_on(true), 0.8)
		if it: it.hand_animation = "use_generic"
	task_spot(&"n1_front", &"n1_front_lock", "Try the lock", level.anchor("front_door"), Vector3(2.2, 2.0, 0.5), func() -> void:
		AudioManager.play_at("door_locked", level.anchor("front_door"), 0.0)
		await wait(0.5)
		think("Locked. From the outside."))
	task_spot(&"n1_wind", &"n1_wind_clock", "Wind the clock", level.anchor("clock") + Vector3(0, -0.5, 0.05), Vector3(0.6, 0.6, 0.5), func() -> void:
		AudioManager.play_at("crank_gears", level.anchor("clock"), -4.0), 2.2)


func stage_crypt() -> void:
	task(&"n1_descend", "Go down to the burial chamber")
	task(&"n1_crypts", "Record the condition of the marked crypts", 3)
	_watch_descent()
	for id: StringName in CRYPTS:
		var it := task_spot(&"n1_crypts", "n1_crypt_" + id, "Inspect", level.anchor("crypt_" + id), Vector3(1.0, 1.6, 2.2), _record.bind(id))
		if it: it.hand_animation = ""


func _watch_descent() -> void:
	while is_inside_tree() and open(&"n1_descend"):
		if player.room == &"crypt":
			done(&"n1_descend")
			think("Eleven Bellwethers and room for more.")
			return
		await wait(0.3)


func _record(id: StringName) -> void:
	var c: Array = CRYPTS[id]
	while true:
		var pick: int = await hud.choose("Condition of the crypt", c[1], CONDITIONS, false)
		if pick == c[0]:
			break
		hud.hint("That is not what you see.")
	if not GameManager.flag(&"n1_first_crypt"):
		GameManager.set_flag(&"n1_first_crypt")


func stage_close() -> void:
	task(&"n1_return", "Return to the office and close the ledger")
	level.set_meta("n1_page", true)
	document(&"n1_strange_page", level.anchor("desk") + Vector3(-0.12, -0.15, 0.62), 65.0, "paper_sheet", func() -> void:
		GameManager.set_flag(&"n1_page_read"))
	task_spot(&"n1_return", &"n1_sign", "Sign the ledger", level.anchor("desk"), Vector3(0.5, 0.35, 0.5), func() -> void:
		var pick: int = await hud.choose("Maintenance ledger, first night", "Irregularities:", ["None.", "A candle went out by itself.", "Something moved behind the sealed door.", "There is a page here that is not mine."], false)
		GameManager.set_flag(&"n1_entry", pick)
		await say("", "You write it down. It looks smaller in ink.", "", 3.5))
