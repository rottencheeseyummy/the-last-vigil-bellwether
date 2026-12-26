class_name Interactable
extends Area3D
## Anything the player can look at and use. Hold-type interactions fill a ring first.

signal interacted(player: Player)
signal hold_progress(value: float)

@export var id: StringName
@export var prompt := "Inspect"
@export var box_size := Vector3(0.5, 0.5, 0.5)
@export var hold_time := 0.0
@export var hand_animation := "use_generic"
@export var sound := ""
@export var enabled := true
## Quiet pickups do not show a large prompt; used for optional discoveries.
@export var quiet := false

var model: Node3D
var _held := 0.0
var _busy := false
var _flag: StringName


func _ready() -> void:
	collision_layer = 1 << 3
	collision_mask = 0
	monitoring = false
	add_to_group(&"interactable")
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = box_size
	shape.shape = box
	add_child(shape)


func attach_model(asset: String, yaw := 0.0) -> Node3D:
	model = Assets.prop(asset)
	add_child(model)
	model.rotation_degrees.y = yaw
	return model


func enable() -> void:
	enabled = true


## Connected to the object itself, so the connection ends together with it.
func enable_on_flag(flag: StringName) -> void:
	enabled = bool(GameManager.flag(flag))
	_flag = flag
	GameManager.flag_changed.connect(_on_flag)


func _on_flag(flag: StringName, value: Variant) -> void:
	if flag == _flag and value:
		enabled = true


func can_interact(_player: Player) -> bool:
	return enabled and not _busy and not is_queued_for_deletion()


func get_prompt() -> String:
	return prompt


## Called every frame while the interact key is held. Returns true when the action fires.
func hold(player: Player, delta: float) -> bool:
	if hold_time <= 0.0:
		return false
	_held += delta
	hold_progress.emit(clampf(_held / hold_time, 0.0, 1.0))
	if _held >= hold_time:
		_held = 0.0
		trigger(player)
		return true
	return false


func release_hold() -> void:
	_held = 0.0


func held_ratio() -> float:
	return clampf(_held / hold_time, 0.0, 1.0) if hold_time > 0.0 else 0.0


func trigger(player: Player) -> void:
	if not can_interact(player):
		return
	if sound != "":
		AudioManager.play_at(sound, global_position, -4.0)
	if player and hand_animation != "":
		player.hands.play_action(hand_animation)
	_activate(player)
	interacted.emit(player)


func _activate(_player: Player) -> void:
	pass


func retire() -> void:
	enabled = false
	collision_layer = 0
	if is_instance_valid(model):
		# Leaves in the hand rather than popping out of existence.
		var target: Node3D = GameManager.player.camera if is_instance_valid(GameManager.player) else null
		var t := create_tween()
		if target:
			t.tween_property(model, "global_position", target.global_position + Vector3.DOWN * 0.35, 0.28).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			t.parallel().tween_property(model, "scale", Vector3.ONE * 0.6, 0.28)
		t.tween_callback(queue_free)
	else:
		queue_free()
