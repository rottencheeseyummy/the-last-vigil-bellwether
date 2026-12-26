class_name Weather
extends Node
## The storm outside: lightning behind the stained glass, thunder after it, and how wet the stone is.

const WETNESS := {1: 0.15, 2: 0.1, 3: 0.12, 4: 0.2, 5: 0.3, 6: 0.4, 7: 0.55}
const MOON := {1: 0.35, 2: 0.7, 3: 0.8, 4: 0.55, 5: 0.5, 6: 0.4, 7: 0.9}
const STORMY := [1, 5, 6, 7]

var _next := 25.0


func _ready() -> void:
	var night := NightManager.current_night
	RenderingServer.global_shader_parameter_set(&"global_wetness", WETNESS.get(night, 0.1))
	RenderingServer.global_shader_parameter_set(&"moon_strength", MOON.get(night, 0.6))
	RenderingServer.global_shader_parameter_set(&"lightning_strength", 0.0)
	set_process(night in STORMY)


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set(&"lightning_strength", 0.0)


func _process(delta: float) -> void:
	_next -= delta
	if _next > 0.0:
		return
	_next = randf_range(38.0, 95.0)
	var player := GameManager.player
	# The glass is in the hall and the entrance; underground the storm is not heard.
	if not is_instance_valid(player) or player.global_position.y < -3.0:
		return
	flash(self)
	await get_tree().create_timer(randf_range(0.8, 3.2), false).timeout
	AudioManager.play("oneshot_thunder_*", -9.0)


## The glass shader itself softens this when flashing is reduced.
static func flash(owner_node: Node) -> void:
	var apply := func(v: float) -> void: RenderingServer.global_shader_parameter_set(&"lightning_strength", v)
	var t := owner_node.create_tween()
	t.tween_method(apply, 0.0, 4.5, 0.05)
	t.tween_method(apply, 4.5, 0.8, 0.1)
	t.tween_method(apply, 0.8, 3.0, 0.06)
	t.tween_method(apply, 3.0, 0.0, 0.7)
