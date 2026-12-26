class_name BellRelic
extends Relic
## The Vigil Bell. Interrupts the Mourner, wakes hidden things and certain doors - and is heard everywhere.

signal rung(where: Vector3)

const RANGE := 15.0


func _init() -> void:
	id = &"bell"
	title = "Vigil Bell"
	model_name = "relic_bell"
	raise_animation = "bell_raise"
	idle_animation = "bell_idle"
	cooldown_length = 14.0


func use() -> void:
	cooldown = cooldown_length
	player.hands.play_action("bell_ring")
	_swing_clapper()
	await get_tree().create_timer(player.hands.key_time("bell_ring"), false).timeout
	if not is_instance_valid(player) or player.is_caught:
		return
	var here := player.eye_position()
	AudioManager.play_at("bell_ring_*", here - player.global_basis.z * 0.5, 3.0, 70.0, 0.0)
	GameManager.hud.pulse_wave()
	player.shake(0.08)
	rung.emit(here)
	var ghost := GameManager.ghost
	var d := ghost.global_position.distance_to(player.global_position)
	if ghost.is_present() and d < RANGE:
		ghost.disrupt(1.0 - d / RANGE * 0.5)
	elif NightManager.definition.can_hunt and ghost.is_free():
		# Everything in the building now knows where the caretaker stands.
		HorrorEventDirector.postpone_roaming(0.0)
		HorrorEventDirector._roam_timer = minf(HorrorEventDirector._roam_timer, 14.0)
	for node: Node in get_tree().get_nodes_in_group(&"bell_listeners"):
		if (node as Node3D).global_position.distance_to(player.global_position) < 9.0:
			node.call("on_bell")


func _swing_clapper() -> void:
	var clapper := Assets.find(model, "clapper*") if model else null
	if clapper == null:
		return
	var t := clapper.create_tween()
	# The hand strikes at the key time and once more, softer, 0.36 s later.
	t.tween_interval(maxf(player.hands.key_time("bell_ring") - 0.13, 0.0))
	for swing: Array in [[0.45, 0.13], [-0.25, 0.18], [0.35, 0.18], [-0.15, 0.16], [0.0, 0.16]]:
		t.tween_property(clapper, "rotation:x", swing[0], swing[1]).set_trans(Tween.TRANS_SINE)
