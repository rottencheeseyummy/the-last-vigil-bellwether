extends Node
## Runs the current night: loads its definition and script, moves through its stages, ends it.

signal night_started(def: NightDefinition)
signal stage_entered(id: StringName)
signal night_finished(night: int)
signal burden_changed(value: int)

const MAX_BURDEN := 3

var current_night := 1
var stage_index := 0
var burden := 0
var definition: NightDefinition
var objectives := ObjectiveTracker.new()
var script_node: NightScript
var running := false


func begin(host: Node) -> void:
	stop()
	var data := GameManager.pending_load
	GameManager.pending_load = {}
	objectives = ObjectiveTracker.new()
	objectives.restore(data.get("objectives_done", []))
	objectives.completed.connect(_on_objective_completed)
	burden = int(data.get("burden", 0))
	stage_index = int(data.get("stage", 0))
	definition = load("res://resources/nights/night_%d.tres" % current_night)
	var script: GDScript = load("res://scripts/gameplay/nights/night_%d.gd" % current_night)
	script_node = script.new()
	script_node.name = "Night%d" % current_night
	host.add_child(script_node)
	running = true
	if data.is_empty():
		SaveManager.save_night_start()
	night_started.emit(definition)
	await script_node.setup(SaveManager.is_continue(data))
	if running:
		_enter_stage()


func stop() -> void:
	running = false
	if is_instance_valid(script_node):
		script_node.queue_free()
	script_node = null


func stage_id() -> StringName:
	return script_node.stages[stage_index] if script_node and stage_index < script_node.stages.size() else &""


func _enter_stage() -> void:
	var id := stage_id()
	script_node.call("stage_" + id)
	stage_entered.emit(id)
	SaveManager.save_game()
	# After loading, every task of the stage may already be done.
	_check_stage.call_deferred()


func _on_objective_completed(def: ObjectiveDefinition) -> void:
	if def.kind != ObjectiveDefinition.Kind.DISCOVERY:
		SaveManager.save_game.call_deferred()
	_check_stage.call_deferred()


func _check_stage() -> void:
	if not running or not objectives.all_main_done():
		return
	if stage_index + 1 < script_node.stages.size():
		stage_index += 1
		_enter_stage()
	else:
		running = false
		night_finished.emit(current_night)


func add_burden() -> bool:
	burden += 1
	burden_changed.emit(burden)
	return burden >= MAX_BURDEN
