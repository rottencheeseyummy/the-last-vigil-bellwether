extends NightScript
## Night 4 - below the corridor, the Ashen Censer, and a coffin that was made for nobody.

const SYMBOL_NAMES := ["a bell", "an unfinished circle", "a lily", "a candle", "a closed eye"]
## The order the footprints visit the three wall marks.
const WALL_ORDER: Array[int] = [2, 4, 1]
const GEAR_SOLUTION: Array[int] = [3, 0, 2]

var _wall_step := 0
var _gears: Array[int] = [0, 1, 4]


func _init() -> void:
	stages = [&"key", &"descend", &"censer", &"wall", &"mechanism", &"chamber", &"close"]


func setup(_resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "Locked until morning.")
	level.door(&"D_SERVICE").set_locked(true, "Shut for years. It wants its own key.", &"service")
	level.door(&"D_UNNAMED").set_locked(not GameManager.flag(&"n4_unnamed_open"), "Something in the stone holds it. A mechanism, but not here.")
	level.door(&"D_DEEP").set_usable(false)
	level.door(&"D_PASSAGE").set_usable(false)
	if GameManager.flag(&"n4_wall_open"):
		level.door(&"D_PASSAGE").open(Vector3.INF, 0.1, true)
	for i in range(1, 5):
		level.light("hall_candle_%d" % i).set_on(i == 1)
	document(&"n4_memo", level.anchor("desk_paper"), 80)
	mourning_card(4, level.anchor("passage_mid") + Vector3(1.2, 0.03, 0.8), 40)
	event(&"n4_phone", _phone, {"rooms": [&"entrance", &"hall"], "requires": [&"n4_key"], "delay": 3.0, "blocked_by": [&"n4_censer"], "timeout": 60.0})
	event(&"n4_ceiling", func() -> void:
		HorrorEventDirector.ambient.perform(&"ceiling_steps")
		await wait(5.0)
		think("There is only roof above this."), {"rooms": [&"corridor"], "requires": [&"n4_key"], "delay": 4.0})
	event(&"n4_pillar", func() -> void:
		ghost.harmless = true
		AudioManager.hush(5.0)
		await HorrorEventDirector.encounters.glimpse(level.anchor("crypt_pillar"), "head_tilt", 18.0, 6.5, 2.2)
		AudioManager.play("sting_soft_2", -8.0), {"rooms": [&"crypt"], "requires": [&"n4_wall"], "weight": HorrorEventDefinition.Weight.MAJOR, "in_view": level.anchor("crypt_pillar") + Vector3.UP * 1.9, "needs_ghost_free": true})
	event(&"n4_intercom", func() -> void:
		AudioManager.play_at("intercom_on", level.anchor("intercom"), 2.0, 40.0)
		await wait(1.0)
		await say("Intercom", "...is it your turn?", "voice_intercom_1", 4.0)
		await say("Intercom", "I can wait. I am very good at it.", "voice_intercom_2", 4.5), {"rooms": [&"office", &"entrance"], "requires": [&"n4_mechanism"]})
	event(&"n4_behind_door", _behind_burial_door, {"rooms": [&"crypt"], "requires": [&"n4_mechanism"], "weight": HorrorEventDefinition.Weight.MAJOR, "downtime": 25.0, "near": level.door(&"D_UNNAMED").global_position, "near_distance": 6.0, "needs_ghost_free": true, "timeout": 30.0})


func stage_key() -> void:
	HorrorEventDirector.postpone_roaming(240.0)
	task(&"n4_steam", "Shut the steam valve in the maintenance room")
	task(&"n4_key", "Find the key of the old service way")
	var steam := AudioManager.loop_on("amb_electrical_hum", level.prop_node(&"valve"), 2.0, 12.0) if open(&"n4_steam") else null
	task_spot(&"n4_steam", &"n4_valve", "Turn the valve", level.anchor("valve"), Vector3(0.7, 0.7, 0.7), func() -> void:
		AudioManager.play_at("valve_turn", level.anchor("valve"), 0.0)
		GameManager.set_flag(&"n4_steam_off")
		var wheel := Assets.find(level.prop_node(&"valve"), "wheel*")
		if wheel:
			wheel.create_tween().tween_property(wheel, "rotation:z", wheel.rotation.z + TAU, 1.6)
		AudioManager.stop_loop(steam, 1.5), 2.5)
	var key := task_item(&"n4_key", &"n4_service_key", "Take the key", "key_iron", level.anchor("maint_key"), 40, func() -> void:
		InventoryManager.add_key(&"service")
		AudioManager.play("key_pickup", -4.0))
	if key:
		key.enable_on_flag(&"n4_steam_off")


func stage_descend() -> void:
	task(&"n4_down", "See whether the service way is dry")
	watch_room(&"n4_down", &"passage")


func stage_censer() -> void:
	HorrorEventDirector.postpone_roaming(150.0)
	task(&"n4_censer", "Search the lower passage")
	document(&"guardian_note", level.anchor("censer") + Vector3(-0.22, 0, 0.2), 25)
	var it := task_item(&"n4_censer", &"n4_take_censer", "Take the censer", "relic_censer", level.anchor("censer") + Vector3(0.1, 0.12, 0), 0, func() -> void:
		InventoryManager.add_relic(&"censer")
		InventoryManager.add_resource(&"incense", 4)
		player.relics.equip(&"censer")
		hud.hint("%s   Censer        Left mouse   Burn a measure" % SettingsManager.key_name("relic_2"), 7.0))
	if it: it.hand_animation = ""


func stage_wall() -> void:
	task(&"n4_minutes", "Recover the Trust's papers from the passage")
	task(&"n4_wall", "Find a way through the end wall of the passage")
	supply(&"incense", "incense_pouch", level.anchor("passage_corner") + Vector3(1.0, 0.02, -0.6), 2, "n4_inc_a")
	task_document(&"n4_minutes", &"n4_minutes", level.anchor("passage_document"), 20)
	# Bare footprints lead from the corner to each of the three marks, in the order they must be touched.
	var xs := {2: 27.0, 4: 22.0, 1: 19.0}
	var marks: Array[HiddenMark] = []
	var previous := level.anchor("passage_corner")
	for symbol: int in WALL_ORDER:
		var target := Vector3(xs[symbol], -7.98, -72.95)
		var steps := int(previous.distance_to(target) / 0.62)
		for i in range(1, steps + 1):
			var p := previous.lerp(target, float(i) / (steps + 1))
			var side := 0.13 if i % 2 else -0.13
			hidden_mark("foot_%d_%d" % [symbol, i], Vector3(p.x, -7.975, p.z + side), 90.0 if target.x < previous.x else -90.0, HiddenMark.Kind.FOOTPRINT, 0, 0.34)
		previous = target
		var mark := hidden_mark("wallmark_%d" % symbol, Vector3(xs[symbol], -6.65, -72.43), 180.0, HiddenMark.Kind.SMOKE, symbol, 0.55)
		var it := spot("n4_mark_%d" % symbol, "Press", mark.global_position + Vector3(0, 0, -0.1), Vector3(0.6, 0.6, 0.3), _press_mark.bind(symbol), false)
		it.enabled = false
		it.set_meta("mark", mark)
		mark.revealed.connect(it.enable)
		marks.append(mark)
	if GameManager.flag(&"n4_wall_open"):
		done(&"n4_wall")
	reserve_for_marks(&"n4_wall", &"incense", level.anchor("passage_corner") + Vector3(1.0, 0.02, -0.6), marks, &"n4_reserve")


func _press_mark(symbol: int) -> void:
	if not open(&"n4_wall"):
		return
	if WALL_ORDER[_wall_step] == symbol:
		_wall_step += 1
		AudioManager.play_at("stone_grind", player.eye_position(), -6.0 + _wall_step * 2.0)
		if _wall_step == WALL_ORDER.size():
			GameManager.set_flag(&"n4_wall_open")
			level.door(&"D_PASSAGE").open()
			player.shake(0.4)
			done(&"n4_wall")
	else:
		_wall_step = 0
		AudioManager.play_at("lever", player.eye_position(), -4.0)
		hud.hint("Something in the wall slides back.")


func stage_mechanism() -> void:
	task(&"n4_mechanism", "Restore the memorial mechanism in the hall")
	var m := level.anchor("mechanism")
	supply(&"incense", "incense_pouch", level.anchor("statue") + Vector3(0.4, -1.18, 0.5), 2, "n4_inc_b")
	hint_marks(m)
	for i in 3:
		var at := m + Vector3(0.0, 0.0, -0.38 + i * 0.38)
		var it := spot("n4_gear_%d" % i, "Turn the wheel", at, Vector3(0.45, 0.45, 0.32), _turn_gear.bind(i), false)
		it.hand_animation = "use_generic"
	var crank := spot(&"n4_crank", "Work the crank", m + Vector3(0.05, -0.5, 0), Vector3(0.5, 0.35, 0.9), _crank, false, 1.6)
	crank.hand_animation = "lever_pull"
	crank.set_meta("objective", &"n4_mechanism")


## The solution stands on the wall above the mechanism, for whoever burns a measure there.
func hint_marks(m: Vector3) -> void:
	for i in 3:
		hidden_mark("gearhint_%d" % i, m + Vector3(-0.83, 1.35, -0.6 + i * 0.6), 90.0, HiddenMark.Kind.SMOKE, GEAR_SOLUTION[i], 0.5)


func _turn_gear(i: int) -> void:
	_gears[i] = (_gears[i] + 1) % SYMBOL_NAMES.size()
	AudioManager.play_at("crank_gears", level.anchor("mechanism"), -8.0)
	var gear := Assets.find(level.prop_node(&"mechanism"), ["gear_a*", "gear_b*", "gear_c*"][i])
	if gear:
		gear.create_tween().tween_property(gear, "rotation:z", gear.rotation.z + TAU / 5.0, 0.5).set_trans(Tween.TRANS_BACK)
	hud.hint("The %s wheel shows %s." % [["left", "middle", "right"][i], SYMBOL_NAMES[_gears[i]]])


func _crank() -> void:
	if not open(&"n4_mechanism"):
		return
	var crank := Assets.find(level.prop_node(&"mechanism"), "crank*")
	if crank:
		crank.create_tween().tween_property(crank, "rotation:z", crank.rotation.z + TAU, 1.0)
	if _gears == GEAR_SOLUTION:
		AudioManager.play_at("crank_gears", level.anchor("mechanism"), 2.0)
		await wait(1.2)
		AudioManager.play_at("door_stone_slide", level.anchor("crypt_center"), 6.0, 90.0)
		GameManager.set_flag(&"n4_unnamed_open")
		level.door(&"D_UNNAMED").set_locked(false)
		done(&"n4_mechanism")
	else:
		AudioManager.play_at("lever", level.anchor("mechanism"), 0.0)
		hud.hint("The wheels jam. They do not belong together like that.")


func stage_chamber() -> void:
	task(&"n4_chamber", "Inspect the chamber behind the west wall")
	task_spot(&"n4_chamber", &"n4_coffin", "Look inside", level.anchor("unnamed_tomb"), Vector3(1.6, 1.0, 2.6), _look_inside, 1.4)


func _look_inside() -> void:
	GameManager.lock(&"n4_coffin")
	var lid := level.room_node(&"unnamed").find_child("unnamed_lid*", true, false) as Node3D
	player.guide_view(level.anchor("unnamed_tomb") + Vector3(0, -0.2, 0), 1.2, &"n4_coffin")
	AudioManager.play_at("coffin_lid", level.anchor("unnamed_tomb"), 2.0)
	if lid:
		lid.create_tween().tween_property(lid, "position:x", lid.position.x - 0.35, 2.4).set_trans(Tween.TRANS_SINE)
	await wait(2.6)
	level.light(&"unnamed_glow").set_on(true)
	AudioManager.play("sting_deep_2", -6.0)
	await say("", "A dress, laid out as if there were somebody in it.", "", 4.0)
	GameManager.unlock(&"n4_coffin")
	player.release_view(&"n4_coffin")
	InventoryManager.add_document(&"n4_tally")
	await hud.read(Documents.fetch(&"n4_tally"))


func stage_close() -> void:
	task(&"n4_return", "Get back to the office")
	HorrorEventDirector._roam_timer = 6.0
	watch_room(&"n4_return", &"office")


func _phone() -> void:
	var ring := AudioManager.loop_on("phone_ring", level.prop_node(&"phone"), 4.0, 60.0)
	var answered := [false]
	var it := spot(&"n4_answer", "Answer", level.anchor("phone"), Vector3(0.5, 0.45, 0.5), func() -> void: answered[0] = true, false)
	var time := 0.0
	while time < 34.0 and not answered[0]:
		await wait(0.2)
		time += 0.2
	AudioManager.stop_loop(ring, 0.05)
	it.queue_free()
	if answered[0]:
		AudioManager.play("phone_pickup", -4.0)
		var static_loop := AudioManager.play("phone_static", -12.0)
		await wait(1.6)
		await say("Telephone", "Irregularities. I have irregularities.", "voice_tape_pruitt_1", 4.5)
		await say("Telephone", "Mrs. Crane? I have been ringing for such a long time.", "voice_tape_pruitt_2", 5.0)
		if is_instance_valid(static_loop): static_loop.queue_free()
		AudioManager.play("phone_hangup", -5.0)


## The slab grinds aside, and somebody is already standing behind it.
func _behind_burial_door() -> void:
	var door := level.door(&"D_UNNAMED")
	var behind := door.global_position + Vector3(-1.5, 0, 0)
	ghost.harmless = true
	ghost.place(behind, door.global_position + Vector3(4, 0, 0), "breathe_slow")
	if not door.is_open:
		door.open()
	AudioManager.hush(5.0, 45.0, 0.2)
	player.guide_view(behind + Vector3.UP * 1.9, 0.7, &"n4_behind_door")
	await wait(3.4)
	AudioManager.play("scare_crypt", -2.0)
	ghost.expression({"mouth_smile_wrong": 1.0, "lids_wide": 0.5})
	await wait(2.0)
	ghost.expression({})
	player.release_view(&"n4_behind_door")
	await ghost.vanish(1.0, "ghost_disappear")
