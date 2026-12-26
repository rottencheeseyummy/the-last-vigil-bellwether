class_name NPCCrane
extends Node3D
## Mrs. Edith Crane, on the first night.

var _anim: AnimationPlayer
var _talking := false
var _faces: Array[MeshInstance3D] = []
var _blink := 2.0


func _ready() -> void:
	var model := Assets.prop("crane")
	add_child(model)
	_anim = Assets.find_animation_player(model)
	for a: String in ["idle", "talk", "walk"]:
		if _anim and _anim.has_animation(a):
			_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		if (node as MeshInstance3D).get_blend_shape_count() > 0:
			_faces.append(node)


func stand(where: Vector3, yaw: float) -> void:
	global_position = where
	rotation.y = yaw
	_play("idle")


func _play(a: String) -> void:
	if _anim and _anim.has_animation(a):
		_anim.play(a, 0.4)


func talk(on: bool) -> void:
	_talking = on
	_play("talk" if on else "idle")


func gesture() -> void:
	_play("gesture_keys")


func _process(delta: float) -> void:
	_blink -= delta
	if _blink < -0.16:
		_blink = randf_range(2.0, 5.0)
	var t := Time.get_ticks_msec() * 0.001
	for mesh: MeshInstance3D in _faces:
		for i in mesh.get_blend_shape_count():
			var shape := String((mesh.mesh as ArrayMesh).get_blend_shape_name(i))
			if shape.begins_with("blink"):
				mesh.set_blend_shape_value(i, 1.0 if _blink < 0.0 else 0.0)
			elif shape == "jaw_open":
				mesh.set_blend_shape_value(i, (0.14 + 0.14 * sin(t * 13.0) * sin(t * 7.1)) if _talking else 0.0)


## Goes out into the rain and locks the doors behind her.
func leave_through(door: Door) -> void:
	_play("walk")
	var target := door.global_position + Vector3(0, 0, 1.2)
	var yaw := atan2(target.x - global_position.x, target.z - global_position.z)
	var t := create_tween()
	t.tween_property(self, "rotation:y", rotation.y + wrapf(yaw - rotation.y, -PI, PI), 0.8)
	t.tween_property(self, "global_position", door.global_position - Vector3(0, 0, 1.4), global_position.distance_to(door.global_position) / 1.25)
	t.tween_callback(func() -> void:
		door.locked = false
		door.open(global_position))
	t.tween_interval(1.4)
	t.tween_property(self, "global_position", target, 2.0)
	t.tween_callback(func() -> void: door.close())
	t.tween_interval(1.6)
	t.tween_callback(func() -> void:
		door.set_locked(true, "Locked. From the outside.")
		AudioManager.play_at("door_unlock", door.global_position + Vector3.UP, 0.0)
		queue_free())
