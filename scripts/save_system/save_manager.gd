extends Node
## JSON saves: one running save, plus a snapshot of the start of each night for night selection.

signal saved

const VERSION := 1

## Automated tests pass --slot=<name>, so that they never touch the player's own saves.
var DIR := "user://saves" + _slot_suffix()
var CURRENT := DIR + "/current.json"
var PROFILE := DIR + "/profile.json"

var profile: Dictionary = {"max_night": 1, "endings": []}


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(DIR)
	var data := _read(PROFILE)
	if not data.is_empty():
		profile.merge(data, true)


static func _slot_suffix() -> String:
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--slot="):
			return "_test_" + arg.trim_prefix("--slot=").validate_filename()
	return ""


func has_save() -> bool:
	return not load_game().is_empty()


func snapshot() -> Dictionary:
	var out_flags := {}
	for key: StringName in GameManager.flags:
		out_flags[String(key)] = GameManager.flags[key]
	var data := {
		"version": VERSION,
		"checkpoint": "continue",
		"night": NightManager.current_night,
		"stage": NightManager.stage_index,
		"objectives_done": NightManager.objectives.completed_ids(),
		"flags": out_flags,
		"inventory": InventoryManager.to_dict(),
		"burden": NightManager.burden,
		"time": Time.get_datetime_string_from_system(),
	}
	if is_instance_valid(GameManager.player):
		var lantern := GameManager.player.relics.get_relic(&"lantern") as LanternRelic
		data["lantern_fuel"] = maxf(lantern._fuel, 0.0)
		var p: Vector3 = GameManager.player.safe_position
		data["player"] = [p.x, p.y, p.z, GameManager.player.rotation.y]
	return data


func save_game() -> bool:
	# Deferred pickup and objective saves may run after an ending cleared Continue.
	if not NightManager.running:
		return false
	var ok := _write(CURRENT, snapshot())
	if ok:
		saved.emit()
	return ok


func save_night_start() -> void:
	var data := snapshot()
	data["checkpoint"] = "night_start"
	data["stage"] = 0
	data["objectives_done"] = []
	data.erase("player")
	_write("%s/night_%d.json" % [DIR, NightManager.current_night], data)
	if NightManager.current_night > int(profile["max_night"]):
		profile["max_night"] = NightManager.current_night
		_write(PROFILE, profile)


func load_game() -> Dictionary:
	var data := _read(CURRENT)
	if not data.is_empty():
		data["checkpoint"] = "continue"  # Legacy stage-zero saves have no discriminator.
	return data


func is_continue(data: Dictionary) -> bool:
	if data.has("checkpoint"):
		return data["checkpoint"] == "continue"
	return data.has("player") or int(data.get("stage", 0)) > 0 or not (data.get("objectives_done", []) as Array).is_empty()


func load_night_start(night: int) -> Dictionary:
	return _read("%s/night_%d.json" % [DIR, night])


func has_night_start(night: int) -> bool:
	return not load_night_start(night).is_empty()


func record_ending(id: String) -> void:
	var endings: Array = profile["endings"]
	if not endings.has(id):
		endings.append(id)
	_write(PROFILE, profile)


func delete_current() -> void:
	for path: String in [CURRENT + ".bak", CURRENT]:
		if FileAccess.file_exists(path) and DirAccess.remove_absolute(path) != OK:
			push_error("Cannot clear save " + path)
			return


## Writes to a temporary file first, so a crash while saving cannot destroy the previous save.
func _write(path: String, data: Dictionary) -> bool:
	var tmp := path + ".tmp"
	var file := FileAccess.open(tmp, FileAccess.WRITE)
	if file == null:
		push_error("Cannot write save %s: %s" % [path, error_string(FileAccess.get_open_error())])
		return false
	var encoded := JSON.stringify(data, "\t")
	file.store_string(encoded)
	var written := file.get_error() == OK
	file.flush()
	var flushed := file.get_error() == OK
	file.close()
	if not written or not flushed or FileAccess.get_file_as_string(tmp) != encoded:
		push_error("Incomplete save " + tmp)
		return false
	return _replace(tmp, path)


func _replace(tmp: String, path: String) -> bool:
	var backup := path + ".bak"
	if FileAccess.file_exists(path) and DirAccess.rename_absolute(path, backup) != OK:
		return false
	if DirAccess.rename_absolute(tmp, path) == OK:
		return true
	# Even if rollback fails, the loader can still use the backup.
	if FileAccess.file_exists(backup):
		DirAccess.rename_absolute(backup, path)
	return false


func _read(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		path += ".bak"
		if not FileAccess.file_exists(path):
			return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		push_warning("Save file %s is damaged and was ignored." % path)
		return {}
	var data: Dictionary = json.data
	if int(data.get("version", VERSION)) > VERSION:
		push_warning("Save file %s comes from a newer version." % path)
		return {}
	return data
