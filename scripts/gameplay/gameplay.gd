class_name Gameplay
extends Node3D
## The running game: builds level, player, Mourner and HUD, runs the night, handles being caught and the ending.

const RESPAWN := {"deep": "sealed_entry", "crypt": "crypt_entry", "house": "office_stand"}

var world_env: WorldEnvironment
var caught_running := false


func _ready() -> void:
	GameManager.gameplay = self
	GameManager.lock(&"loading")
	var hud := GameHUD.new()
	GameManager.hud = hud
	add_child(hud)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	await get_tree().process_frame
	_build_environment()
	var level := BellwetherLevel.new()
	level.name = "Bellwether"
	level.world_env = world_env
	GameManager.level = level
	add_child(level)
	await get_tree().physics_frame
	var player := Player.new()
	player.name = "Caretaker"
	GameManager.player = player
	add_child(player)
	hud.bind_player(player)
	var ghost := MournerController.new()
	ghost.name = "Mourner"
	GameManager.ghost = ghost
	add_child(ghost)
	ghost.caught_player.connect(_on_caught)
	player.room_changed.connect(_on_room)
	player.relics.used.connect(func(_id: StringName) -> void: hud._refresh_relics())
	await get_tree().physics_frame
	await get_tree().physics_frame
	NightManager.night_finished.connect(_on_night_finished)
	_start_night()


func _process(_delta: float) -> void:
	if is_instance_valid(GameManager.player):
		RelicField.push_to_shaders(GameManager.player.global_position)


func _exit_tree() -> void:
	if NightManager.night_finished.is_connected(_on_night_finished):
		NightManager.night_finished.disconnect(_on_night_finished)


func _build_environment() -> void:
	world_env = WorldEnvironment.new()
	world_env.add_to_group(&"world_environment")
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.004, 0.005, 0.008)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.42, 0.47, 0.58)
	env.ambient_light_energy = 0.3
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	env.ssao_radius = 1.1
	env.ssao_intensity = 2.4
	env.ssao_power = 1.6
	env.ssil_radius = 4.0
	env.ssil_intensity = 0.8
	env.ssr_fade_in = 0.2
	env.ssr_fade_out = 1.6
	env.volumetric_fog_density = 0.012
	env.volumetric_fog_albedo = Color(0.7, 0.74, 0.8)
	env.volumetric_fog_length = 34.0
	env.volumetric_fog_ambient_inject = 0.05
	env.volumetric_fog_detail_spread = 1.6
	env.adjustment_enabled = true
	env.adjustment_saturation = 0.88
	env.adjustment_contrast = 1.04
	world_env.environment = env
	add_child(world_env)
	SettingsManager.apply_environment(env)


func _start_night() -> void:
	var data := GameManager.pending_load
	var resumed := SaveManager.is_continue(data)
	var level := GameManager.level
	var player := GameManager.player
	var hud := GameManager.hud
	await level.navigation_ready()
	var lantern := player.relics.get_relic(&"lantern") as LanternRelic
	lantern._fuel = clampf(float(data.get("lantern_fuel", 0.0)), 0.0, LanternRelic.SECONDS_PER_OIL)
	var saved_at: Array = data.get("player", [])
	if resumed and saved_at.size() == 4:
		player.teleport(level.snap_to_floor(Vector3(saved_at[0], saved_at[1], saved_at[2])) + Vector3.UP * 0.05, saved_at[3])
	elif NightManager.current_night == 1:
		player.teleport(level.anchor("start"), 0.0)
	else:
		player.teleport(level.anchor("office_stand"), deg_to_rad(level.anchor_yaw("office_stand")))
	player.has_flashlight = NightManager.current_night > 1 or bool(GameManager.flag(&"has_flashlight"))
	var def: NightDefinition = load("res://resources/nights/night_%d.tres" % NightManager.current_night)
	_apply_mood(def)
	add_child(Weather.new())
	HorrorEventDirector.begin_night(def)
	if not resumed:
		if NightManager.current_night == 1 and not _skip_cinematics():
			await OpeningCinematic.new().play(self)
		AudioManager.music(def.music, 4.0, -9.0)
		await hud.card(def.title, def.date_line, 2.6 if not _skip_cinematics() else 0.0)
	else:
		AudioManager.music(def.music, 4.0, -9.0)
	await NightManager.begin(self)
	hud.bind_objectives(NightManager.objectives)
	hud._refresh_objectives("")
	level.indirect.refresh()
	GameManager.unlock(&"loading")
	await hud.fade_in(2.0)


func _skip_cinematics() -> bool:
	return "--test" in OS.get_cmdline_user_args()


func _apply_mood(def: NightDefinition) -> void:
	var env := world_env.environment
	env.ambient_light_energy = def.ambient_energy
	env.volumetric_fog_density = def.fog_density
	env.volumetric_fog_albedo = def.fog_tint
	env.adjustment_saturation = lerpf(0.92, 0.68, def.dread)
	GameManager.level.scale_lights(def.light_energy)
	GameManager.level.break_lights(def.failing_lights, 40 + def.number)


## Rooms have their own air: the crypt is thicker, the archive colder, the sealed chamber wrong.
func _on_room(room: StringName) -> void:
	var def := NightManager.definition
	if def == null:
		return
	var env := world_env.environment
	var density := def.fog_density
	var ambient := Color(0.42, 0.47, 0.58)
	match room:
		&"crypt", &"unnamed": density *= 1.9
		&"stair_main", &"passage", &"stair_deep": density *= 1.6
		&"office": density *= 0.4; ambient = Color(0.55, 0.48, 0.4)
		&"entrance": ambient = Color(0.52, 0.48, 0.44)
		&"archive": ambient = Color(0.42, 0.5, 0.56)
		&"sealed": density *= 2.6; ambient = Color(0.34, 0.46, 0.4)
	var t := create_tween().set_parallel()
	t.tween_property(env, "volumetric_fog_density", density, 2.0)
	t.tween_property(env, "ambient_light_color", ambient, 2.0)


# --- being caught ---------------------------------------------------------------------------------------

func _on_caught() -> void:
	if caught_running:
		return
	caught_running = true
	var player := GameManager.player
	var ghost := GameManager.ghost
	var hud := GameManager.hud
	GameManager.lock(&"caught")
	player.is_caught = true
	player.relics.stow()
	hud.close_reader()
	await Jumpscares.caught(player, ghost, hud)
	ghost._set_present(false)
	ghost._enter(MournerController.State.DORMANT)
	ghost.expression({})
	AudioManager.set_threat(0.0)
	var finished := NightManager.add_burden()
	if finished:
		AudioManager.stop_all(1.0)
		await hud.card("She gave you all of it.", "The watch was not kept.", 2.4)
		_reset_caught()
		if not GameManager.play_night(NightManager.current_night):
			GameManager.to_menu()
		return
	await get_tree().create_timer(1.2, false).timeout
	_respawn()
	HorrorEventDirector.postpone_roaming(75.0)
	HorrorEventDirector.since_major = 0.0
	_reset_caught()
	SaveManager.save_game()
	await hud.fade_in(2.2)
	hud.say("", "Something was put into your arms. You can still feel the weight of it." if NightManager.burden == 1 else "You are carrying more of it now. You do not think that you could carry it a third time.", "", 5.0)


func _reset_caught() -> void:
	caught_running = false
	GameManager.player.is_caught = false
	GameManager.player.release_view(&"caught")
	GameManager.unlock(&"caught")


func _respawn() -> void:
	var player := GameManager.player
	var level := GameManager.level
	player.force_exit_hiding()
	var y := player.global_position.y
	var id: String = RESPAWN["deep"] if y < -10.0 else (RESPAWN["crypt"] if y < -4.0 else RESPAWN["house"])
	player.teleport(level.anchor(id), deg_to_rad(level.anchor_yaw(id)))


# --- night transitions ------------------------------------------------------------------------------------

func _on_night_finished(night: int) -> void:
	if night >= GameManager.LAST_NIGHT:
		return  # the ending takes over
	GameManager.lock(&"transition")
	GameManager.ghost.vanish(0.2)
	AudioManager.set_threat(0.0)
	await GameManager.hud.fade_out(2.5)
	AudioManager.stop_all(2.0)
	await get_tree().create_timer(1.0 if not _skip_cinematics() else 0.05, false).timeout
	GameManager.start_next_night(night + 1)
