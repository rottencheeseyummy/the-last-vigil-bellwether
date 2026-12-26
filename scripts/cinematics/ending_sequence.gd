class_name EndingSequence
extends Cinematic

var _watching := false


## Between two shots the camera keeps her face in the frame while she moves.
func _process(delta: float) -> void:
	if not _watching:
		return
	var want := cam.global_transform.looking_at(GameManager.ghost.head_position() - Vector3.UP * 0.05).basis.get_rotation_quaternion()
	cam.global_basis = Basis(cam.global_basis.get_rotation_quaternion().slerp(want, 1.0 - exp(-delta * 4.0)))


func _open(host: Node) -> void:
	_begin(host)
	var player := GameManager.player
	cam.global_transform = player.camera.global_transform
	cam.fov = player.camera.fov
	player.relics.stow()


## The chamber is lit for play, by the torch in the caretaker's hand. The endings need her face to be readable:
## a warm key like one candle held up to her, a cold edge from behind, and a breath of light over the bier.
func _stage_lights(key_energy: float, warm := true) -> void:
	var face := GameManager.ghost.head_position()
	var toward := (cam.global_position - face)
	toward.y = 0.0
	toward = toward.normalized()
	var side := toward.cross(Vector3.UP)
	var key := _lamp(face + toward * 1.1 + side * 0.9 + Vector3.UP * 0.35, Color(1.0, 0.72, 0.45) if warm else Color(0.72, 0.85, 0.8), key_energy, 4.5)
	key.shadow_enabled = true
	_lamp(face - toward * 1.3 - side * 0.8 + Vector3.UP * 0.5, Color(0.5, 0.68, 0.75), key_energy * 0.9, 3.5)
	_lamp(GameManager.level.anchor("bier") + Vector3.UP * 3.4, Color(0.62, 0.72, 0.66), 1.4, 11.0)


func _lamp(where: Vector3, color: Color, energy: float, reach: float) -> OmniLight3D:
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.omni_range = reach
	lamp.light_energy = 0.0
	add_child(lamp)
	lamp.global_position = where
	lamp.create_tween().tween_property(lamp, "light_energy", energy, 2.0)
	return lamp


func _line(text: String, seconds := 5.5) -> void:
	await GameManager.hud.say("", text, "", seconds)


func _lights_out(ids: Array, gap: float, sound := "candle_out") -> void:
	for id: String in ids:
		var l := GameManager.level.light(StringName(id))
		if l:
			l.set_on(false)
			AudioManager.play_at(sound, l.global_position, 0.0, 30.0)
		await pause(gap)


func good(host: Node) -> void:
	_open(host)
	var ghost := GameManager.ghost
	var level := GameManager.level
	AudioManager.play("ledger_name", 0.0)
	AudioManager.music("mus_ending_good", 2.0, -3.0)
	AudioManager.set_threat(0.0)
	level.light(&"seven_7").set_on(true)
	_stage_lights(0.85)
	var face := ghost.head_position()
	ghost.play_animation("look_player")
	ghost.expression({"brow_grief": 1.0})
	await shot(cam.global_position, face, cam.global_position.lerp(face, 0.25), face, 5.0, cam.fov, 42)
	await _line("\"Orpha Teague.\"", 3.4)
	ghost.play_animation("release", 0.6)
	ghost.expression({"brow_grief": 0.0, "blink_l": 0.7, "blink_r": 0.7, "jaw_open": 0.12})
	var side := face + Vector3(1.9, -0.25, 0.9)
	await shot(side, face, side + Vector3(-0.3, 0.05, 0.2), face - Vector3(0, 0.1, 0), 8.0, 38, 34)
	await _line("For the first time in seventy-six years, somebody asks her to sit down.", 6.0)
	ghost.fade_to(0.0, 7.0)
	await shot(level.anchor("sealed_entry") + Vector3(0, 1.7, 0.4), level.anchor("bier"), level.anchor("sealed_entry") + Vector3(0, 2.6, 1.0), level.anchor("bier"), 8.0, 58, 62)
	await _lights_out(["seven_1", "seven_2", "seven_3", "seven_4", "seven_5", "seven_6"], 0.9)
	await pause(1.5)
	await _house_quiet()
	await _line("In the morning Mrs. Crane counts the names in the register against the graves. Twelve, and twelve.", 7.0)
	await _line("She reads the ninth aloud, to see whether anything happens. It is only a name. She has to sit down for a while.", 8.0)
	await _title("THE LAST VIGIL", "Kept.")
	_finish()


func _house_quiet() -> void:
	var level := GameManager.level
	var hud := GameManager.hud
	await hud.fade_out(1.2)
	GameManager.ghost._set_present(false)
	level.break_lights(0.0, 1)
	for l: LevelLight in level.lights:
		l.broken = false
		l.night_scale = 1.15
		if l.electric: l.set_on(true)
	for i in range(1, 5): level.light("hall_candle_%d" % i).set_on(true)
	host_env(0.42, 0.95)
	hud.fade_in(2.5)
	await shot(Vector3(0, -6.2, -56.5), Vector3(0, -6.0, -80), Vector3(0, -5.4, -62), Vector3(0, -5.8, -92), 9.0, 56, 50)
	await shot(Vector3(0, 2.0, -34.0), Vector3(0, 4.0, -12), Vector3(0, 2.6, -28.0), Vector3(0, 3.4, -6), 9.0, 60, 54)


func host_env(ambient: float, saturation: float) -> void:
	var env := GameManager.gameplay.world_env.environment
	env.ambient_light_energy = ambient
	env.ambient_light_color = Color(0.62, 0.6, 0.56)
	env.adjustment_saturation = saturation
	env.volumetric_fog_density = 0.01


func secret(host: Node) -> void:
	_open(host)
	var ghost := GameManager.ghost
	var level := GameManager.level
	AudioManager.play("ledger_name", 2.0)
	AudioManager.music("mus_ending_secret", 2.0, -3.0)
	AudioManager.set_threat(0.0)
	_stage_lights(0.85)
	var face := ghost.head_position()
	ghost.play_animation("look_player")
	ghost.expression({"brow_grief": 0.6})
	await shot(cam.global_position, face, cam.global_position.lerp(face, 0.3), face, 5.0, cam.fov, 40)
	await _line("\"Orpha Bellwether.\"", 3.6)
	await _line("Above the ninth line the ink of the tenth begins to run. Then the first. Josiah's name comes off the paper like a scab.", 7.0)
	ghost.play_animation("release", 0.6)
	ghost.expression({"brow_grief": 0.0, "blink_l": 0.4, "blink_r": 0.4})
	var bearers: Array[BearerFigure] = []
	for i in 6:
		var a := TAU * i / 6.0 + 0.4
		var b := BearerFigure.new()
		level.dynamic.add_child(b)
		b.stand(level.anchor("bier") + Vector3(cos(a) * 5.2, -1.0, sin(a) * 5.2), atan2(-cos(a), -sin(a)))
		bearers.append(b)
	await shot(level.anchor("bier") + Vector3(4.6, 1.0, 5.4), level.anchor("bier"), level.anchor("bier") + Vector3(1.6, 1.7, 6.6), level.anchor("bier"), 10.0, 52, 46)
	await _line("They have come to carry her. All of them. It was the one thing that nobody had ever offered.", 7.0)
	for i in range(1, 8):
		level.light("seven_%d" % i).set_on(true)
	ghost.fade_to(0.0, 6.0)
	await shot(level.anchor("bier") + Vector3(0, 0.8, 7.5), level.anchor("bier") + Vector3.UP * 0.5, level.anchor("bier") + Vector3(0, 6.5, 6.0), level.anchor("bier"), 9.0, 50, 56)
	await _lights_out(["seven_1", "seven_2", "seven_3", "seven_4", "seven_5", "seven_6", "seven_7"], 0.6)
	await GameManager.hud.fade_out(1.0)
	for b: BearerFigure in bearers: b.queue_free()
	await _house_quiet()
	await _line("The Trust is dissolved in the spring. There was never a will, only a rule, and nobody can find who made it.", 7.0)
	await _line("In a cemetery three states away there is a stone that Constance paid for in 1919. Two names. Under the second one, somebody has at last cut the dates.", 9.0)
	await _title("SISTERS", "Orpha and Constance Bellwether")
	_finish()


func bad(host: Node, choice: int) -> void:
	_open(host)
	var ghost := GameManager.ghost
	var level := GameManager.level
	AudioManager.play("ledger_reject", 2.0)
	AudioManager.music("mus_ending_bad", 1.0, -3.0)
	var said: String = ["\"Constance Bellwether.\"", "", "You write your own name.", "You leave the line empty.", ""][choice]
	_stage_lights(0.7, false)
	var face := ghost.head_position()
	await shot(cam.global_position, face, cam.global_position.lerp(face, 0.2), face, 4.0, cam.fov, 46)
	await _line(said, 3.4)
	ghost.expression({"mouth_smile_wrong": 0.8, "brow_grief": 1.0})
	ghost.play_animation("creep")
	_watching = true
	await _line("It is not what she is called." if choice != 2 else "She reads it, and nods. That will do. Somebody has to be called.", 4.5)
	await _lights_out(["seven_1", "seven_2", "seven_3"], 0.4, "candle_out")
	AudioManager.hush(3.0, 45.0, 0.1)
	await pause(1.2)
	ghost.play_animation("jumpscare", 0.1)
	ghost.expression({"face_scare": 1.0, "lids_wide": 1.0})
	AudioManager.play("scare_final", 1.0)
	ghost.face_lock = 0.85
	await pause(1.5)
	_watching = false
	await GameManager.hud.fade_out(0.2)
	await pause(3.0)
	ghost._set_present(false)
	# One year on. Somebody new is reading the contract; the figure at the end of the hall is wearing a coat.
	for l: LevelLight in level.lights:
		l.broken = false
		l.night_scale = 0.9
		if l.electric: l.set_on(true)
	host_env(0.36, 0.8)
	var figure := BearerFigure.new()
	level.dynamic.add_child(figure)
	figure.stand(level.anchor("hall_far") + Vector3(0, 0, 1.5), 0.0)
	GameManager.hud.fade_in(2.5)
	AudioManager.play("phone_ring", -14.0)
	await shot(Vector3(0, 1.65, -8.5), Vector3(0, 1.8, -30), Vector3(0, 1.65, -20), Vector3(0, 1.8, -34), 12.0, 58, 44)
	await say_crane("You found us, then. People usually drive past twice.")
	await _line("The register has thirteen names. The last is still wet.", 5.5)
	await _title("THE WATCH CONTINUES", "Seven nights. No provision for leaving earlier.")
	_finish()


func say_crane(text: String) -> void:
	await GameManager.hud.say("Mrs. Crane", text, "voice_crane_1", 5.0)


func _title(title: String, line: String) -> void:
	await GameManager.hud.fade_out(2.5)
	await GameManager.hud.card(title, line, 4.5)
	await pause(1.0)
