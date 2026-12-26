class_name HidingSpot
extends Interactable
## A recess or curtain the caretaker can step into. The view stays free within limits.

var exit_point := Vector3.ZERO
var look_yaw := 0.0
var _occupied := false


func _ready() -> void:
	super()
	prompt = "Hide"
	hand_animation = ""
	add_to_group(&"hiding_spots")


func _activate(player: Player) -> void:
	if _occupied:
		return
	_occupied = true
	exit_point = player.global_position
	player.enter_hiding(self)
	GameManager.lock(&"hide_move")
	AudioManager.play("crouch_cloth_*", -6.0)
	var t := create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	t.tween_property(player, "global_position", global_position - Vector3.UP * box_size.y * 0.5, 0.7)
	t.tween_property(player, "rotation:y", player.rotation.y + wrapf(look_yaw - player.rotation.y, -PI, PI), 0.7)
	await t.finished
	GameManager.unlock(&"hide_move")


func vacate() -> void:
	_occupied = false


func leave() -> void:
	if not _occupied:
		return
	vacate()
	var player := GameManager.player
	GameManager.lock(&"hide_move")
	AudioManager.play("crouch_cloth_*", -8.0)
	var t := create_tween().set_trans(Tween.TRANS_SINE)
	t.tween_property(player, "global_position", exit_point, 0.55)
	await t.finished
	player.exit_hiding()
	GameManager.unlock(&"hide_move")


func can_interact(player: Player) -> bool:
	return super(player) and not _occupied
