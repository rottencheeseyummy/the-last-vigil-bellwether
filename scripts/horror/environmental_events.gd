class_name EnvironmentalEvents
extends Node
## Small variations: the building being wrong. All of them leave the player unharmed.


func perform(id: StringName) -> bool:
	if not has_method("_" + id):
		push_warning("Unknown ambient event: %s" % id)
		return false
	return bool(call("_" + id))


func _around(distance: float) -> Vector3:
	var p := GameManager.player
	var behind := p.global_basis.z.rotated(Vector3.UP, randf_range(-0.9, 0.9))
	return p.global_position + behind * distance + Vector3.UP * 0.4


func _distant_metal() -> bool:
	return AudioManager.play_at("oneshot_metal_distant_*", _around(18.0), 0.0, 45.0) != null


func _footsteps_behind() -> bool:
	var p := GameManager.player
	if p.speed() < 0.5:
		return false
	var start := _around(7.0)
	for i in 5:
		get_tree().create_timer(0.55 * i + 0.1, false).timeout.connect(func() -> void:
			if is_instance_valid(p):
				AudioManager.play_at("step_%s_*" % p.surface(), start.lerp(p.global_position, i * 0.1), -9.0, 18.0))
	return true


func _ceiling_steps() -> bool:
	var from := GameManager.player.global_position + Vector3(randf_range(-3, 3), 4.5, randf_range(-3, 3))
	var dir := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized()
	for i in 6:
		get_tree().create_timer(0.75 * i, false).timeout.connect(func() -> void:
			AudioManager.play_at("ceiling_step_*", from + dir * i * 0.8, -2.0, 26.0))
	return true


func _candle_out() -> bool:
	return GameManager.level.snuff_nearest_candle(GameManager.player.global_position, 9.0)


func _light_flicker() -> bool:
	return GameManager.level.flicker_near(GameManager.player.global_position, 12.0, randf_range(1.5, 3.5))


func _door_moves() -> bool:
	for door: Door in get_tree().get_nodes_in_group(&"doors"):
		var d := door.global_position.distance_to(GameManager.player.global_position)
		if d > 4.0 and d < 16.0 and not door.locked and not door.is_sealed() and not door.kind in Door.SLIDING \
				and not GameManager.player.can_see(door.global_position + Vector3.UP * 1.2):
			if door.is_open:
				door.close(2.6)
			else:
				door.open(Vector3.INF, 3.4)
			return true
	return false


func _object_falls() -> bool:
	return AudioManager.play_at("object_fall", _around(10.0), -2.0, 30.0) != null


func _whisper() -> bool:
	return AudioManager.play_at("oneshot_whisper_*", _around(3.5), -8.0, 12.0) != null


func _knock() -> bool:
	return AudioManager.play_at("knock_slow", _around(9.0), -3.0, 30.0) != null


func _distant_bell() -> bool:
	return AudioManager.play_at("bell_distant", _around(30.0), -2.0, 90.0) != null


func _weeping() -> bool:
	var at := HorrorEventDirector.encounters.pick_spawn(12.0, 40.0)
	if at == Vector3.INF:
		return false
	var holder := Node3D.new()
	get_tree().current_scene.add_child(holder)
	holder.global_position = at
	var loop := AudioManager.loop_on("ghost_weep_far", holder, -4.0, 32.0)
	get_tree().create_timer(9.0, false).timeout.connect(func() -> void:
		AudioManager.stop_loop(loop, 0.15)
		get_tree().create_timer(1.0, false).timeout.connect(holder.queue_free))
	return true


func _phone_once() -> bool:
	if GameManager.player.room == &"office":
		return false
	var ring := AudioManager.play_at("phone_ring", GameManager.level.anchor("phone"), 2.0, 40.0)
	if ring:
		get_tree().create_timer(2.4, false).timeout.connect(func() -> void:
			if is_instance_valid(ring): ring.queue_free())
	return ring != null


func _bearer_crossing() -> bool:
	return GameManager.level.bearer_crossing()
