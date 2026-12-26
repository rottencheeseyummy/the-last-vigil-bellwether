extends Node
## Buses, one-shots, loops, room ambience, room reverb, music and the threat layers.

const FOLDERS := ["ambience", "footsteps", "ghost", "interactions", "jumpscares", "music", "voice"]
const BUSES := ["Music", "Ambience", "SFX", "Voice", "UI"]
## room: [ambience, reverb room size, damping, wet, oneshot interval]
const ROOMS := {
	&"entrance": ["amb_entrance", 0.55, 0.5, 0.16, 24.0],
	&"hall": ["amb_hall", 0.85, 0.35, 0.28, 20.0],
	&"office": ["amb_office", 0.2, 0.8, 0.05, 40.0],
	&"archive": ["amb_archive", 0.35, 0.7, 0.09, 26.0],
	&"corridor": ["amb_corridor", 0.5, 0.6, 0.14, 22.0],
	&"mourning": ["amb_corridor", 0.3, 0.85, 0.07, 30.0],
	&"maintenance": ["amb_archive", 0.4, 0.4, 0.14, 18.0],
	&"stair_main": ["amb_stairs", 0.7, 0.3, 0.3, 22.0],
	&"crypt": ["amb_crypt", 0.95, 0.25, 0.38, 16.0],
	&"unnamed": ["amb_crypt", 0.45, 0.3, 0.26, 30.0],
	&"stair_service": ["amb_stairs", 0.45, 0.4, 0.2, 24.0],
	&"passage": ["amb_stairs", 0.5, 0.35, 0.24, 20.0],
	&"stair_deep": ["amb_stairs", 0.7, 0.25, 0.32, 26.0],
	&"sealed": ["amb_sealed", 1.0, 0.2, 0.42, 30.0],
}

var threat := 0.0
var _target_threat := 0.0
var _cache: Dictionary = {}
var _missing: Dictionary = {}
var _music: AudioStreamPlayer
var _music_name := ""
var _amb: AudioStreamPlayer
var _amb_name := ""
var _low: AudioStreamPlayer
var _high: AudioStreamPlayer
var _reverb: AudioEffectReverb
var _room: StringName = &""
var _oneshot_timer := 12.0
var _duck := 0.0
var _duck_tween: Tween
var _loops: Array[Node] = []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for bus: String in BUSES:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	_reverb = AudioEffectReverb.new()
	_reverb.dry = 1.0
	_reverb.wet = 0.1
	AudioServer.add_bus_effect(AudioServer.get_bus_index("SFX"), _reverb)
	var limiter := AudioEffectHardLimiter.new()
	limiter.ceiling_db = -1.0
	AudioServer.add_bus_effect(0, limiter)
	_low = _make_layer("amb_drone_low")
	_high = _make_layer("amb_drone_high")
	SettingsManager.apply_audio()


func stream(id: String) -> AudioStream:
	if _cache.has(id):
		return _cache[id]
	for folder: String in FOLDERS:
		var path := "res://assets/audio/%s/%s.ogg" % [folder, id]
		if ResourceLoader.exists(path):
			var res: AudioStream = load(path)
			_cache[id] = res
			return res
	if not _missing.has(id):
		_missing[id] = true
		if not DisplayServer.get_name() == "headless":
			push_warning("Missing sound: " + id)
	return null


func missing_sounds() -> Array:
	return _missing.keys()


## "step_marble_*" picks one of the numbered variations.
func _resolve(id: String) -> AudioStream:
	if not id.ends_with("*"):
		return stream(id)
	var stem := id.trim_suffix("*")
	if not _cache.has(id):
		var options: Array[AudioStream] = []
		for i in range(1, 9):
			for folder: String in FOLDERS:
				var path := "res://assets/audio/%s/%s%d.ogg" % [folder, stem, i]
				if ResourceLoader.exists(path):
					options.append(load(path))
		if options.is_empty():
			_missing[id] = true
		_cache[id] = options
	var list: Array = _cache[id]
	return null if list.is_empty() else list.pick_random()


func play(id: String, volume_db := 0.0, bus := "SFX", pitch_spread := 0.0) -> AudioStreamPlayer:
	var res := _resolve(id)
	if res == null:
		return null
	var p := AudioStreamPlayer.new()
	p.stream = res
	p.volume_db = volume_db
	p.bus = bus
	p.pitch_scale = 1.0 + randf_range(-pitch_spread, pitch_spread)
	add_child(p)
	p.play()
	p.finished.connect(p.queue_free)
	return p


func play_at(id: String, where: Vector3, volume_db := 0.0, max_distance := 30.0, pitch_spread := 0.04, bus := "SFX") -> AudioStreamPlayer3D:
	var res := _resolve(id)
	var host := get_tree().current_scene
	if res == null or host == null:
		return null
	var p := _make_3d(res, volume_db, max_distance, bus)
	p.pitch_scale = 1.0 + randf_range(-pitch_spread, pitch_spread)
	host.add_child(p)
	p.global_position = where
	p.reset_physics_interpolation()
	p.play()
	p.finished.connect(p.queue_free)
	return p


## A looping emitter parented to a node; free the returned player (or use stop_loop) to end it.
func loop_on(id: String, parent: Node3D, volume_db := 0.0, max_distance := 20.0, bus := "SFX") -> AudioStreamPlayer3D:
	var res := stream(id)
	if res == null:
		return null
	res = looping_stream(res)
	var p := _make_3d(res, volume_db, max_distance, bus)
	parent.add_child(p)
	p.play(randf() * res.get_length() * 0.5)
	return p


func stop_loop(p: Node, fade := 0.6) -> void:
	if p == null or not is_instance_valid(p):
		return
	var t := p.create_tween()
	t.tween_property(p, "volume_db", -60.0, fade)
	t.tween_callback(p.queue_free)


func _make_3d(res: AudioStream, volume_db: float, max_distance: float, bus: String) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.stream = res
	p.volume_db = volume_db
	p.max_distance = max_distance
	p.unit_size = clampf(max_distance * 0.16, 1.2, 9.0)
	p.attenuation_filter_cutoff_hz = 6000.0
	p.attenuation_filter_db = -18.0
	p.bus = bus
	return p


func _make_layer(id: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = "Ambience"
	p.volume_db = -60.0
	add_child(p)
	var res := stream(id)
	if res:
		res = looping_stream(res)
		p.stream = res
	return p


func looping_stream(res: AudioStream) -> AudioStream:
	# The cache also serves one-shots, which rely on finished.
	if res is AudioStreamOggVorbis and not (res as AudioStreamOggVorbis).loop:
		var copy := res.duplicate() as AudioStreamOggVorbis
		copy.loop = true
		return copy
	return res


func music(id: String, fade := 3.0, volume_db := -4.0) -> void:
	if id == _music_name:
		return
	_music_name = id
	if is_instance_valid(_music):
		_fade_out(_music, fade)
	_music = null
	if id == "":
		return
	var res := stream(id)
	if res == null:
		return
	if not id.begins_with("mus_ending") and id != "mus_opening":
		res = looping_stream(res)
	_music = AudioStreamPlayer.new()
	_music.stream = res
	_music.bus = "Music"
	_music.volume_db = -50.0
	add_child(_music)
	_music.play()
	_music.create_tween().tween_property(_music, "volume_db", volume_db, fade).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


func ambience(id: String, fade := 2.0, volume_db := -2.0) -> void:
	if id == _amb_name:
		return
	_amb_name = id
	if is_instance_valid(_amb):
		_fade_out(_amb, fade)
	_amb = null
	if id == "":
		return
	var res := stream(id)
	if res == null:
		return
	res = looping_stream(res)
	_amb = AudioStreamPlayer.new()
	_amb.stream = res
	_amb.bus = "Ambience"
	_amb.volume_db = -50.0
	add_child(_amb)
	_amb.play(randf() * res.get_length())
	_amb.create_tween().tween_property(_amb, "volume_db", volume_db, fade)


func _fade_out(p: AudioStreamPlayer, fade: float) -> void:
	var t := p.create_tween()
	t.tween_property(p, "volume_db", -60.0, maxf(fade, 0.05))
	t.tween_callback(p.queue_free)


func enter_room(room: StringName) -> void:
	if room == _room or not ROOMS.has(room):
		return
	_room = room
	var def: Array = ROOMS[room]
	ambience(def[0])
	var t := create_tween().set_parallel()
	t.tween_property(_reverb, "room_size", def[1], 0.8)
	t.tween_property(_reverb, "damping", def[2], 0.8)
	t.tween_property(_reverb, "wet", def[3], 0.8)


func set_threat(value: float) -> void:
	_target_threat = clampf(value, 0.0, 1.0)


## Takes the room tone away before a scare; it returns by itself.
func hush(hold := 3.0, depth_db := 40.0, fade := 0.8) -> void:
	if _duck_tween:
		_duck_tween.kill()
	_duck_tween = create_tween()
	_duck_tween.tween_property(self, "_duck", depth_db, fade)
	_duck_tween.tween_interval(hold)
	_duck_tween.tween_property(self, "_duck", 0.0, 2.5)


func _process(delta: float) -> void:
	threat = lerpf(threat, _target_threat, 1.0 - exp(-delta * 1.4))
	_layer(_low, threat)
	_layer(_high, clampf((threat - 0.45) / 0.55, 0.0, 1.0))
	var bus := AudioServer.get_bus_index("Ambience")
	AudioServer.set_bus_volume_db(bus, SettingsManager.bus_db("Ambience") - _duck)
	if GameManager.in_game and is_instance_valid(GameManager.player) and not get_tree().paused:
		_oneshot_timer -= delta
		if _oneshot_timer <= 0.0:
			_ambient_oneshot()


func _layer(p: AudioStreamPlayer, amount: float) -> void:
	if p.stream == null:
		return
	if amount > 0.02 and not p.playing:
		p.play()
	elif amount <= 0.02 and p.playing:
		p.stop()
	p.volume_db = linear_to_db(maxf(amount, 0.0001)) - 2.0


func _ambient_oneshot() -> void:
	var interval: float = ROOMS.get(_room, ["", 0, 0, 0, 25.0])[4]
	_oneshot_timer = interval * randf_range(0.6, 1.7)
	if _duck > 1.0:
		return
	var pool := ["oneshot_creak_*", "oneshot_pipe_*", "oneshot_settle_*"]
	if _room in [&"crypt", &"stair_main", &"passage", &"stair_deep", &"sealed"]:
		pool = ["oneshot_metal_distant_*", "oneshot_settle_*", "oneshot_wind_gap_*", "amb_drip_none"]
		pool.pop_back()
	elif _room in [&"entrance", &"hall"]:
		pool.append("oneshot_wind_gap_*")
	if NightManager.current_night >= 3 and randf() < 0.12:
		pool = ["oneshot_whisper_*"]
	var a := randf() * TAU
	var where := GameManager.player.global_position + Vector3(cos(a), randf_range(0.1, 0.5), sin(a)) * randf_range(7.0, 16.0)
	play_at(pool.pick_random(), where, -8.0, 34.0)


func stop_all(fade := 0.5) -> void:
	music("", fade)
	ambience("", fade)
	_room = &""
	set_threat(0.0)
	threat = 0.0
