extends NightScript
## Night 6 - the lantern, the missing leaves, a name, and the stair that was not supposed to be drawn.

const SUSPECTS := ["Constance Bellwether", "Lydia Bellwether", "Orpha Teague", "Walter Pruitt", "Temperance Bellwether"]
const PAGE_SPOTS := {1: ["office_photo", Vector3(0, 0, 0.05)], 2: ["mechanism", Vector3(-0.2, 0.55, 1.1)], 3: ["crypt_W1", Vector3(0, -0.5, 1.4)], 4: ["passage_end", Vector3(0.5, -0.4, -0.05)]}
const SOCKETS: Array[StringName] = [&"bell", &"censer", &"seal"]


func _init() -> void:
	stages = [&"lantern", &"pages", &"records", &"identify", &"wall", &"prepare", &"stair"]


func setup(_resumed: bool) -> void:
	level.door(&"D_ENTRANCE").set_locked(true, "There is stone behind the wood.")
	level.door(&"D_DEEP").set_locked(not GameManager.flag(&"n6_deep_open"), "The wall is only a wall, if you look at it by any ordinary light.")
	level.door(&"D_DEEP").set_usable(bool(GameManager.flag(&"n6_deep_open")))
	level.door(&"D_PASSAGE").open(Vector3.INF, 0.1, true)
	level.door(&"D_UNNAMED").open(Vector3.INF, 0.1, true)
	for i in range(1, 5):
		level.light("hall_candle_%d" % i).set_on(false)
	mourning_card(6, level.anchor("archive_shelf_low") + Vector3(0, 0.02, 0), 0)
	supply(&"oil", "lamp_oil_tin", level.anchor("oil_can"), 2, &"n6_oil_a")
	supply(&"oil", "lamp_oil_tin", level.anchor("offering") if level.data["anchors"].has("offering") else level.anchor("crypt_entry") + Vector3(3.2, 0.02, -0.4), 2, &"n6_oil_b")
	supply(&"wax", "wax_stick", level.anchor("corridor_shelf") + Vector3(0, 0.02, -0.1), 2, &"n6_wax")
	supply(&"incense", "incense_pouch", level.anchor("mourning_center") + Vector3(0.2, 0.03, -1.9), 3, &"n6_inc")
	event(&"n6_office_door", _office_not_safe, {"rooms": [&"office"], "requires": [&"n6_lantern"], "weight": HorrorEventDefinition.Weight.MAJOR, "downtime": 45.0, "needs_ghost_free": true, "delay": 2.0, "timeout": 45.0})
	event(&"n6_hall_closed", _close_archive, {"rooms": [&"hall"], "requires": [&"n6_identify"], "timeout": 20.0})
	event(&"n6_great_bell", func() -> void:
		var bell := Assets.find(level.prop_node(&"great_bell"), "bell*")
		if bell:
			var t := bell.create_tween()
			for a: float in [0.3, -0.35, 0.28, -0.2, 0.1, 0.0]:
				t.tween_property(bell, "rotation:x", a, 1.1).set_trans(Tween.TRANS_SINE)
		AudioManager.play_at("bell_distant", level.anchor("great_bell"), 8.0, 90.0, 0.0)
		player.shake(0.3)
		await wait(6.0), {"rooms": [&"crypt"], "requires": [&"n6_pages"], "delay": 2.0})


func stage_lantern() -> void:
	HorrorEventDirector.postpone_roaming(110.0)
	task(&"n6_lantern", "Follow the light that somebody has left in the memorial hall")
	var at := level.anchor("hall_far") + Vector3(0, 0.95, -0.6)
	var glow := OmniLight3D.new()
	glow.light_color = Color(1.0, 0.75, 0.45)
	glow.omni_range = 7.0
	glow.light_energy = 1.4
	glow.shadow_enabled = true
	var it := task_item(&"n6_lantern", &"n6_take_lantern", "Take the lantern", "relic_lantern", at, 0, func() -> void:
		glow.queue_free()
		InventoryManager.add_relic(&"lantern")
		InventoryManager.add_resource(&"oil", 3)
		InventoryManager.add_document(&"n6_lantern_note")
		player.relics.equip(&"lantern")
		await wait(1.0)
		await hud.read(Documents.fetch(&"n6_lantern_note"))
		hud.hint("%s   Lantern        Left mouse   Light or put out" % SettingsManager.key_name("relic_4"), 7.0), Vector3(0.6, 0.8, 0.6))
	if it:
		it.hand_animation = ""
		it.add_child(glow)


func stage_pages() -> void:
	task(&"n6_pages", "Recover the leaves cut from the Namekeeper's Ledger", 4)
	hud.say("", "A mark shines through the plaster where the light touches it. Four leaves. Four marks.", "", 5.0)
	var marks: Array[HiddenMark] = []
	for n: int in PAGE_SPOTS:
		var spec: Array = PAGE_SPOTS[n]
		var at: Vector3 = level.anchor(spec[0]) + spec[1]
		var id := StringName("n6_page_%d" % n)
		var it := task_spot(&"n6_pages", id, "Take the leaf", at, Vector3(0.6, 0.6, 0.6), func() -> void:
			AudioManager.play_at("paper_pickup", at, -2.0)
			var doc := StringName("ledger_page_%d" % n)
			InventoryManager.add_document(doc)
			await hud.read(Documents.fetch(doc)))
		if it:
			it.enabled = false
			var mark := hidden_mark("n6_mark_%d" % n, at, level.anchor_yaw(spec[0]), HiddenMark.Kind.LANTERN, n, 0.45)
			it.set_meta("mark", mark)
			mark.revealed.connect(it.enable)
			marks.append(mark)
	reserve_for_marks(&"n6_pages", &"oil", level.anchor("oil_can"), marks, &"n6_reserve")


func stage_records() -> void:
	if not InventoryManager.has_relic(&"ledger"):
		InventoryManager.add_relic(&"ledger")
		AudioManager.play("ledger_open", -3.0)
		hud.hint("The leaves close themselves into a book.   %s   Ledger" % SettingsManager.key_name("relic_5"), 7.0)
	task(&"n6_blueprint", "Find the original drawings of the house in the archive")
	task_document(&"n6_blueprint", &"n6_blueprint", level.anchor("archive_table") + Vector3(-0.6, 0, 0.3), 70, "blueprint_roll")


func stage_identify() -> void:
	task(&"n6_identify", "Enter the name of the unregistered burial")
	task_spot(&"n6_identify", &"n6_enter_name", "Open the ledger here", level.anchor("register"), Vector3(0.7, 0.4, 0.7), func() -> void:
		while true:
			var pick: int = await hud.choose("The ninth line", "Who kept the vigils in the autumn of 1918?", SUSPECTS, false)
			if pick == 2:
				break
			AudioManager.play("ledger_reject", -4.0)
			hud.hint("The ink crawls back into the pen.")
		AudioManager.play("ledger_name", -3.0)
		await say("", "Orpha Teague. The paper accepts it, but the line stays wet. Not here, then. It must be done where she is.", "", 6.0))


func stage_wall() -> void:
	task(&"n6_wall", "Find the stair behind the north wall of the burial chamber")
	var at := level.anchor("crypt_north_wall")
	var marks: Array[HiddenMark] = []
	for i in 3:
		marks.append(hidden_mark("n6_wall_%d" % i, at + Vector3(-1.7 + i * 1.7, 0.4 + (0.9 if i == 1 else 0.0), 0.06), 0.0, HiddenMark.Kind.LANTERN, [5, 0, 6][i], 0.7))
	var it := task_spot(&"n6_wall", &"n6_open_deep", "Push", at + Vector3(0, -0.2, 0.15), Vector3(1.6, 2.2, 0.5), _open_deep, 2.0)
	if it:
		it.enabled = false
		it.set_meta("mark", marks[1])
		marks[1].revealed.connect(it.enable)
		reserve_for_marks(&"n6_wall", &"oil", level.anchor("crypt_entry") + Vector3(3.2, 0.02, -0.4), [marks[1]], &"n6_reserve")


## The strongest encounter of the night: the wall opens, and she is what was leaning on it.
func _open_deep() -> void:
	GameManager.lock(&"event")
	GameManager.set_flag(&"n6_deep_open")
	var door := level.door(&"D_DEEP")
	door.set_locked(false)
	door.set_usable(true)
	AudioManager.hush(9.0, 45.0, 0.6)
	player.relics.stow()
	level.snuff_nearest_candle(player.global_position, 12.0)
	var inside := door.global_position + Vector3(0, 0, -1.4)
	ghost.harmless = true
	ghost.place(inside, player.global_position, "stand_back")
	player.guide_view(inside + Vector3.UP * 1.8, 1.2)
	door.open(Vector3.INF, 5.0)
	await wait(5.2)
	var weep := AudioManager.loop_on("ghost_weep_near", ghost, 0.0, 10.0)
	await wait(2.6)
	AudioManager.stop_loop(weep, 0.05)
	await wait(1.1)
	ghost.play_animation("turn_sudden", 0.05)
	AudioManager.play("sting_deep_3", -2.0)
	await wait(1.0)
	ghost.expression({"lids_wide": 1.0, "brow_grief": 1.0, "mouth_extreme": 0.6})
	ghost.play_animation("reach", 0.3)
	AudioManager.play("scare_final", -2.0)
	player.shake(0.9)
	await wait(2.2)
	await say("", "\"Please.\"", "ghost_vocal_1", 2.4)
	ghost.expression({})
	await ghost.vanish(1.6, "ghost_disappear")
	player.release_view()
	GameManager.unlock(&"event")
	HorrorEventDirector.postpone_roaming(60.0)


func stage_prepare() -> void:
	task(&"n6_prepare", "Lay the relics on the great bell, each in its place", 3)
	HorrorEventDirector._roam_timer = 40.0
	var at := level.anchor("great_bell")
	var prompts := {&"bell": "Set the Vigil Bell against it", &"censer": "Pass the censer beneath it", &"seal": "Press the seal to its lip"}
	for i in 3:
		var id := SOCKETS[i]
		var it := task_spot(&"n6_prepare", "n6_prep_" + id, prompts[id], at + Vector3(-0.75 + 0.75 * i, -0.2 + 0.25 * i, 0.55), Vector3(0.6, 0.6, 0.6), func() -> void:
			player.relics.equip(id) if player.relics.current == null or player.relics.current.id != id else null
			await wait(0.9)
			AudioManager.play_at("bell_ring_%d" % (i + 1), at, -4.0, 40.0, 0.0), 1.6)
		if it: it.hand_animation = ""


func stage_stair() -> void:
	task(&"n6_down", "Go down the stair")
	document(&"n6_unfinished", Vector3(0.6, -10.05, -98.2), 10)
	task_spot(&"n6_down", &"n6_threshold", "Look into the dark", level.anchor("sealed_entry") + Vector3(0, 1.3, 1.2), Vector3(1.6, 2.0, 0.6), func() -> void:
		GameManager.lock(&"event")
		player.guide_view(level.anchor("bier"), 1.0)
		await wait(1.5)
		for i in range(1, 7):
			level.light("seven_%d" % i).set_on(true)
			AudioManager.play_at("candle_light", level.anchor("seven_%d" % i), -2.0, 30.0)
			await wait(0.55)
		await wait(1.4)
		await say("", "Six candles burn, and seven seats. Pruitt sat in the sixth. The last ritual was never completed.", "", 6.0)
		GameManager.unlock(&"event"))


func _office_not_safe() -> void:
	ghost.harmless = true
	var door := level.door(&"D_OFFICE")
	door.close(0.6)
	level.light(&"desk_lamp").disturb(4.0)
	await wait(1.6)
	AudioManager.play_at("ghost_breath_near", door.global_position + Vector3(-0.4, 1.9, 0), 2.0, 10.0)
	await wait(3.0)
	door.pound()
	await wait(2.4)
	AudioManager.play_at("intercom_on", level.anchor("intercom"), 0.0)
	await say("Intercom", "You left the light on for me.", "voice_intercom_3", 4.0)
	await wait(1.0)


func _close_archive() -> void:
	var d := level.door(&"D_ARCHIVE")
	if player.room != &"archive":
		d.close(0.25)
		d.set_locked(true, "It has been shut from inside.")
	await wait(1.0)
