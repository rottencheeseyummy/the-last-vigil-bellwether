extends Node
## Owns the overall game state: story flags, control locks and scene changes.

signal flag_changed(id: StringName, value: Variant)
signal control_changed(has_control: bool)

const MENU_SCENE := "res://scenes/main_menu/main_menu.tscn"
const GAME_SCENE := "res://scenes/gameplay/gameplay.tscn"
const LAST_NIGHT := 7

var flags: Dictionary = {}
var player: Player
var ghost: MournerController
var level: BellwetherLevel
var hud: GameHUD
var gameplay: Gameplay
var pending_load: Dictionary = {}
var in_game := false
## Counts scene changes. A running scare compares it to notice that its scene is gone.
var session := 0

## Every system that takes control away registers its own reason here and removes it again,
## so that one system can never release (or forget) another system's lock.
var _locks: Dictionary = {}


func lock(reason: StringName) -> void:
	var had := has_control()
	_locks[reason] = true
	if had:
		control_changed.emit(false)


func unlock(reason: StringName) -> void:
	if not _locks.has(reason):
		return
	_locks.erase(reason)
	if _locks.is_empty():
		control_changed.emit(true)


func is_locked_by(reason: StringName) -> bool:
	return _locks.has(reason)


func has_control() -> bool:
	return _locks.is_empty()


func clear_locks() -> void:
	_locks.clear()
	control_changed.emit(true)


func lock_reasons() -> Array:
	return _locks.keys()


func set_flag(id: StringName, value: Variant = true) -> void:
	if flags.get(id) == value:
		return
	flags[id] = value
	flag_changed.emit(id, value)


func flag(id: StringName, default: Variant = false) -> Variant:
	return flags.get(id, default)


func new_game() -> void:
	flags.clear()
	InventoryManager.reset()
	pending_load = {}
	_enter(1)


func continue_game() -> bool:
	var data := SaveManager.load_game()
	if data.is_empty():
		return false
	restore(data)
	return true


func restore(data: Dictionary) -> void:
	flags.clear()
	for key: String in data.get("flags", {}):
		flags[StringName(key)] = data["flags"][key]
	InventoryManager.from_dict(data.get("inventory", {}))
	pending_load = data
	_enter(int(data.get("night", 1)))


## Night selection from the menu: starts at the beginning of that night with the state saved then.
func play_night(night: int) -> bool:
	var data := SaveManager.load_night_start(night)
	if data.is_empty():
		return false
	restore(data)
	return true


func start_next_night(night: int) -> void:
	pending_load = {}
	_enter(night)


func _enter(night: int) -> void:
	_locks.clear()
	session += 1
	HorrorEventDirector.reset()
	NightManager.stop()
	NightManager.current_night = clampi(night, 1, LAST_NIGHT)
	in_game = true
	get_tree().paused = false
	get_tree().change_scene_to_file(GAME_SCENE)


func to_menu() -> void:
	in_game = false
	session += 1
	_locks.clear()
	HorrorEventDirector.reset()
	NightManager.stop()
	AudioManager.stop_all(1.0)
	get_tree().paused = false
	Engine.time_scale = 1.0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().change_scene_to_file(MENU_SCENE)
