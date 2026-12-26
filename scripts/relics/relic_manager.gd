class_name RelicManager
extends Node
## Equips and operates the relics carried by the player.

signal equipped_changed(relic: Relic)
signal used(id: StringName)

var player: Player
var current: Relic
var all: Dictionary = {}


func _ready() -> void:
	for relic: Relic in [BellRelic.new(), CenserRelic.new(), SealRelic.new(), LanternRelic.new(), LedgerRelic.new()]:
		relic.manager = self
		relic.name = String(relic.id)
		add_child(relic)
		all[relic.id] = relic


func get_relic(id: StringName) -> Relic:
	return all.get(id)


func is_equipped() -> bool:
	return current != null


func slows_player() -> bool:
	return current != null and current.slows()


func equip(id: StringName) -> void:
	if not InventoryManager.has_relic(id):
		return
	if current and current.id == id:
		stow()
		return
	if current:
		current.unequip()
	current = all[id]
	AudioManager.play("crouch_cloth_*", -12.0)
	current.equip()
	equipped_changed.emit(current)


func stow() -> void:
	if current == null:
		return
	current.unequip()
	current = null
	player.hands.drop()
	player.hands.play_action("lower")
	if player.flashlight_on:
		player.hands.set_flashlight(true)
	equipped_changed.emit(null)


func use_current() -> void:
	if current and current.can_use():
		var id := current.id
		current.use()
		used.emit(id)


func _unhandled_input(event: InputEvent) -> void:
	if not GameManager.has_control() or player.is_hiding() or player.is_caught:
		return
	for i in InventoryManager.RELIC_ORDER.size():
		if event.is_action_pressed("relic_%d" % (i + 1)):
			equip(InventoryManager.RELIC_ORDER[i])
			return
	if event.is_action_pressed("relic_stow"):
		stow()
	elif event.is_action_pressed("relic_use") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		use_current()


func _process(delta: float) -> void:
	for relic: Relic in all.values():
		relic.tick(delta)
