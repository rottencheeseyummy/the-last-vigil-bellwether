class_name BearerFigure
extends Node3D
## The Bearer: a faceless pallbearer still doing its work. It never attacks; it walks through and is gone.

var _model: Node3D
var _anim: AnimationPlayer


func _ready() -> void:
	_model = Assets.prop("bearer")
	add_child(_model)
	_anim = Assets.find_animation_player(_model)
	if _anim:
		for a: String in ["idle", "walk", "stand_carry"]:
			if _anim.has_animation(a):
				_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR


func stand(where: Vector3, yaw: float) -> void:
	global_position = GameManager.level.snap_to_floor(where)
	rotation.y = yaw
	if _anim and _anim.has_animation("stand_carry"):
		_anim.play("stand_carry")


func cross(from: Vector3, to := Vector3.INF) -> void:
	global_position = from
	if to == Vector3.INF:
		var best := from
		for p: Vector3 in GameManager.level.patrol_points:
			var d := p.distance_to(from)
			if d > 5.0 and d < 16.0 and (best == from or d < best.distance_to(from)):
				best = p
		to = best
	var path := NavigationServer3D.map_get_path(get_world_3d().navigation_map, from, to, true)
	if path.size() < 2:
		queue_free()
		return
	if _anim and _anim.has_animation("walk"):
		_anim.play("walk")
	AudioManager.loop_on("bearer_presence", self, -8.0, 18.0)
	var t := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	var previous := path[0]
	for i in range(1, path.size()):
		var point := path[i]
		var length := previous.distance_to(point)
		if length < 0.05:
			continue
		var yaw := atan2(point.x - previous.x, point.z - previous.z)
		t.tween_callback(func() -> void:
			create_tween().tween_property(self, "rotation:y", rotation.y + wrapf(yaw - rotation.y, -PI, PI), 0.5))
		t.tween_property(self, "global_position", point, length / 0.75)
		previous = point
	t.tween_callback(queue_free)
