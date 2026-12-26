class_name Relic
extends Node
## Base of the five relics. use() is the main action (left mouse), alt() the secondary one.

var manager: RelicManager
var id: StringName
var title := ""
var model_name := ""
var raise_animation := ""
var idle_animation := ""
var cooldown := 0.0
var cooldown_length := 1.0
var resource: StringName = &""
var model: Node3D

var player: Player:
	get: return manager.player


func equip() -> void:
	model = player.hands.hold(model_name, raise_animation, idle_animation)
	_equipped()


func _equipped() -> void:
	pass


func unequip() -> void:
	_unequipped()
	model = null


func _unequipped() -> void:
	pass


func can_use() -> bool:
	return cooldown <= 0.0


func use() -> void:
	pass


func alt() -> void:
	pass


## Short, non-spoiling line for the HUD, for example "3" for remaining material.
func status() -> String:
	return str(InventoryManager.count(resource)) if resource != &"" else ""


func readiness() -> float:
	return 1.0 - clampf(cooldown / cooldown_length, 0.0, 1.0)


func tick(delta: float) -> void:
	cooldown = maxf(0.0, cooldown - delta)


func slows() -> bool:
	return false
