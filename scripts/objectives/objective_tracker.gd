class_name ObjectiveTracker
extends RefCounted
## Runtime state of the objectives of one night.

signal added(def: ObjectiveDefinition)
signal progressed(def: ObjectiveDefinition, value: int)
signal completed(def: ObjectiveDefinition)

var _defs: Dictionary = {}
var _order: Array[StringName] = []
var _progress: Dictionary = {}
var _done: Dictionary = {}


func restore(done_ids: Array) -> void:
	for id: Variant in done_ids:
		_done[StringName(id)] = true


func add(def: ObjectiveDefinition) -> void:
	if _defs.has(def.id):
		return
	_defs[def.id] = def
	_order.append(def.id)
	_progress[def.id] = def.count if _done.has(def.id) else 0
	added.emit(def)


func advance(id: StringName, amount := 1) -> void:
	if not _defs.has(id):
		push_warning("Unknown objective: %s" % id)
		return
	if _done.has(id):
		return
	var def: ObjectiveDefinition = _defs[id]
	_progress[id] = mini(int(_progress[id]) + amount, def.count)
	if int(_progress[id]) >= def.count:
		_done[id] = true
		completed.emit(def)
	else:
		progressed.emit(def, _progress[id])


func is_done(id: StringName) -> bool:
	return _done.has(id)


func is_active(id: StringName) -> bool:
	return _defs.has(id) and not _done.has(id)


func progress(id: StringName) -> int:
	return int(_progress.get(id, 0))


func active() -> Array[ObjectiveDefinition]:
	var out: Array[ObjectiveDefinition] = []
	for id: StringName in _order:
		if not _done.has(id):
			out.append(_defs[id])
	return out


func all_main_done() -> bool:
	for id: StringName in _order:
		if (_defs[id] as ObjectiveDefinition).kind == ObjectiveDefinition.Kind.MAIN and not _done.has(id):
			return false
	return not _order.is_empty()


func completed_ids() -> Array:
	return _done.keys().map(func(k: StringName) -> String: return String(k))


func label(def: ObjectiveDefinition) -> String:
	return def.text if def.count <= 1 else "%s  %d/%d" % [def.text, progress(def.id), def.count]


func count_of(id: StringName) -> int:
	return (_defs[id] as ObjectiveDefinition).count if _defs.has(id) else 0
