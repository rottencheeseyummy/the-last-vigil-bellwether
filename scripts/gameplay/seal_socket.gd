class_name SealSocket
extends Node3D
## A worn hollow that takes the Mortuary Seal.

signal sealed

var accepts: Callable


func _ready() -> void:
	add_to_group(&"seal_sockets")


func on_seal() -> void:
	if not is_in_group(&"seal_sockets") or (accepts.is_valid() and not accepts.call()):
		return
	if not InventoryManager.spend(&"wax"):
		return
	remove_from_group(&"seal_sockets")
	AudioManager.play_at("seal_press", global_position, 0.0)
	var wax := Assets.prop("seal_wax_print")
	add_child(wax)
	wax.rotation_degrees.x = -90.0
	sealed.emit()
