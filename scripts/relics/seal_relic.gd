class_name SealRelic
extends Relic
## The Mortuary Seal. Closes a doorway against her for a while, and answers old crypt mechanisms.

signal sealed(door: Door)


func _init() -> void:
	id = &"seal"
	title = "Mortuary Seal"
	model_name = "relic_seal"
	raise_animation = "seal_raise"
	idle_animation = "seal_idle"
	cooldown_length = 3.0
	resource = &"wax"


func can_use() -> bool:
	return cooldown <= 0.0


func use() -> void:
	var socket := _socket()
	var door := _door() if socket == null else null
	if socket == null and door == null:
		GameManager.hud.hint("There is nothing here that would take the seal.")
		cooldown = 0.6
		return
	if door and not door.on_seal_side(player.global_position):
		GameManager.hud.hint("Press the seal from inside the memorial hall.")
		cooldown = 0.6
		return
	if InventoryManager.count(&"wax") <= 0:
		GameManager.hud.hint("No wax left.")
		cooldown = 0.6
		return
	cooldown = cooldown_length
	GameManager.lock(&"seal")
	player.hands.play_action("seal_press")
	await get_tree().create_timer(player.hands.key_time("seal_press"), false).timeout
	GameManager.unlock(&"seal")
	if is_instance_valid(socket):
		socket.on_seal()
	elif is_instance_valid(door) and not door.is_sealed() and door.on_seal_side(player.global_position):
		if not InventoryManager.spend(&"wax"):
			return
		AudioManager.play_at("seal_press", door.global_position + Vector3.UP, 0.0)
		door.apply_seal(NightManager.definition.seal_strength)
		sealed.emit(door)


func _socket() -> SealSocket:
	for n: SealSocket in get_tree().get_nodes_in_group(&"seal_sockets"):
		if n.global_position.distance_to(player.eye_position()) < 2.8 and player.can_see(n.global_position):
			return n
	return null


func _door() -> Door:
	for door: Door in get_tree().get_nodes_in_group(&"doors"):
		var to := door.global_position + Vector3.UP * 1.3 - player.eye_position()
		if to.length() < 2.4 and to.normalized().dot(-player.camera.global_basis.z) > 0.55 and not door.is_sealed() \
				and not door.kind.begins_with("door_stone"):
			return door
	return null
