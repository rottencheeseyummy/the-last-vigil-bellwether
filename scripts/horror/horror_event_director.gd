extends Node
## Decides if and when anything supernatural may happen. Nothing else starts a scare.
## - one scripted event at a time, each at most once per night (story flag "event_<id>")
## - never during cinematics, reading, hiding transitions or other locked states
## - majors are spaced by downtime
## - a watchdog ends events that overrun and gives control back

signal event_started(id: StringName)
signal event_finished(id: StringName)

const TICK := 0.2

var active_id: StringName = &""
var since_major := 999.0
var history: Array[StringName] = []
var roam_enabled := false

var _events: Array[Dictionary] = []
var _ready_for: Dictionary = {}
var _tick := 0.0
var _active_time := 0.0
var _active_timeout := 0.0
var _active_token := 0
var _ambient_timer := 40.0
var _roam_timer := 60.0
var _recent_ambient: Array[StringName] = []
var ambient := EnvironmentalEvents.new()
var encounters := EncounterManager.new()


func _ready() -> void:
	add_child(ambient)
	add_child(encounters)


func reset() -> void:
	_events.clear()
	_ready_for.clear()
	history.clear()
	active_id = &""
	since_major = 999.0
	_active_token += 1
	roam_enabled = false
	_recent_ambient.clear()
	RelicField.reset()


func begin_night(def: NightDefinition) -> void:
	reset()
	roam_enabled = def.roaming
	_ambient_timer = randf_range(def.ambient_interval.x, def.ambient_interval.y)
	_roam_timer = randf_range(def.roam_interval.x, def.roam_interval.y) * 0.6


func register(def: HorrorEventDefinition, action: Callable) -> void:
	if GameManager.flag("event_" + def.id):
		return
	for e: Dictionary in _events:
		if (e["def"] as HorrorEventDefinition).id == def.id:
			return
	_events.append({"def": def, "action": action})


func has_fired(id: StringName) -> bool:
	return bool(GameManager.flag("event_" + id))


func pending_ids() -> Array:
	return _events.map(func(e: Dictionary) -> StringName: return (e["def"] as HorrorEventDefinition).id)


func is_busy() -> bool:
	return active_id != &""


func player_available() -> bool:
	return GameManager.in_game and is_instance_valid(GameManager.player) and GameManager.has_control() \
		and not GameManager.player.is_hiding() and not GameManager.player.is_caught


func _physics_process(delta: float) -> void:
	if not GameManager.in_game or not NightManager.running or not is_instance_valid(GameManager.player):
		return
	since_major += delta
	if is_busy():
		_active_time += delta
		if _active_time > _active_timeout:
			push_warning("Event %s exceeded its time and was ended." % active_id)
			_finish(_active_token)
		return
	_tick -= delta
	if _tick > 0.0:
		return
	_tick = TICK
	if not player_available():
		return
	if _try_scripted():
		return
	_update_ambient(TICK)
	_update_roaming(TICK)


func _try_scripted() -> bool:
	for e: Dictionary in _events:
		var def: HorrorEventDefinition = e["def"]
		if not conditions_met(def):
			_ready_for.erase(def.id)
			continue
		_ready_for[def.id] = float(_ready_for.get(def.id, 0.0)) + TICK
		if float(_ready_for[def.id]) >= def.delay:
			_events.erase(e)
			_run(def, e["action"])
			return true
	return false


func conditions_met(def: HorrorEventDefinition) -> bool:
	if def.night != NightManager.current_night or has_fired(def.id):
		return false
	if def.weight == HorrorEventDefinition.Weight.MAJOR and since_major < def.downtime:
		return false
	for f: StringName in def.requires:
		if not GameManager.flag(f) and not NightManager.objectives.is_done(f):
			return false
	for f: StringName in def.blocked_by:
		if GameManager.flag(f) or NightManager.objectives.is_done(f):
			return false
	var player := GameManager.player
	if not def.rooms.is_empty() and not def.rooms.has(player.room):
		return false
	if def.near != Vector3.INF and player.global_position.distance_to(def.near) > def.near_distance:
		return false
	if def.in_view != Vector3.INF and not player.can_see(def.in_view):
		return false
	if def.out_of_view != Vector3.INF and player.can_see(def.out_of_view):
		return false
	if def.needs_ghost_free and not GameManager.ghost.is_free():
		return false
	return true


func _run(def: HorrorEventDefinition, action: Callable) -> void:
	_active_token += 1
	var token := _active_token
	active_id = def.id
	_active_time = 0.0
	_active_timeout = def.timeout
	GameManager.set_flag("event_" + def.id)
	history.append(def.id)
	if def.weight == HorrorEventDefinition.Weight.MAJOR:
		since_major = 0.0
	event_started.emit(def.id)
	await action.call()
	_finish(token)


func _finish(token: int) -> void:
	if token != _active_token or active_id == &"":
		return
	var id := active_id
	active_id = &""
	_active_token += 1
	GameManager.unlock(id)
	if is_instance_valid(GameManager.player):
		GameManager.player.release_view(id)
	event_finished.emit(id)


## The night definition lists the ambient variations that fit it; recent ones are not repeated.
func _update_ambient(step: float) -> void:
	_ambient_timer -= step
	if _ambient_timer > 0.0 or since_major < 20.0 or GameManager.ghost.is_threat():
		return
	var def := NightManager.definition
	_ambient_timer = randf_range(def.ambient_interval.x, def.ambient_interval.y)
	var pool: Array = def.ambient_events.filter(func(e: StringName) -> bool: return not _recent_ambient.has(e))
	if pool.is_empty():
		_recent_ambient.clear()
		return
	var pick: StringName = pool.pick_random()
	if ambient.perform(pick):
		_recent_ambient.append(pick)
		if _recent_ambient.size() > maxi(1, def.ambient_events.size() - 2):
			_recent_ambient.pop_front()


func _update_roaming(step: float) -> void:
	if not roam_enabled or not GameManager.ghost.is_free() or GameManager.player.room == &"office" and NightManager.current_night < 6:
		return
	_roam_timer -= step
	if _roam_timer > 0.0 or since_major < 25.0:
		return
	var def := NightManager.definition
	_roam_timer = randf_range(def.roam_interval.x, def.roam_interval.y)
	encounters.start_roaming()


func postpone_roaming(seconds: float) -> void:
	_roam_timer = maxf(_roam_timer, seconds)
