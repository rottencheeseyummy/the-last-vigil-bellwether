class_name MournerLook
extends SkeletonModifier3D
## Turns head and eyes toward the player on top of the animation, within anatomical limits.

const HEAD_LIMIT := 1.25
const EYE_LIMIT := 0.5

var controller: MournerController
var _head := Vector2.ZERO
var _eyes := Vector2.ZERO


func _process_modification_with_delta(delta: float) -> void:
	if controller == null or not controller.visible or not is_instance_valid(GameManager.player):
		return
	var skeleton := get_skeleton()
	var strength := controller.look_strength()
	var head := skeleton.find_bone("head")
	if head < 0:
		return
	var target := skeleton.to_local(GameManager.player.eye_position())
	var pose := skeleton.get_bone_global_pose(head)
	var goal := _angles(target - pose.origin, HEAD_LIMIT) * strength.x
	_head = _head.lerp(goal, 1.0 - exp(-delta * 1.6))
	pose.basis = Basis(Vector3.UP, _head.x) * Basis(Vector3.RIGHT, -_head.y) * pose.basis
	if controller.face_lock > 0.0:
		# Bent over somebody she still holds the face up to them, whatever the animation does with the neck.
		var straight := _angles(target - pose.origin, HEAD_LIMIT)
		var facing := Basis(Vector3.UP, straight.x) * Basis(Vector3.RIGHT, -straight.y) * skeleton.get_bone_global_rest(head).basis
		pose.basis = Basis(pose.basis.get_rotation_quaternion().slerp(facing.get_rotation_quaternion(), controller.face_lock))
	skeleton.set_bone_global_pose(head, pose)
	var rest := _angles(target - pose.origin, HEAD_LIMIT + EYE_LIMIT) - _head
	rest = rest.clamp(Vector2.ONE * -EYE_LIMIT, Vector2.ONE * EYE_LIMIT) * strength.y
	_eyes = _eyes.lerp(rest, 1.0 - exp(-delta * 14.0))
	for bone_name: String in ["eye_l", "eye_r"]:
		var bone := skeleton.find_bone(bone_name)
		if bone >= 0:
			var eye := skeleton.get_bone_global_pose(bone)
			eye.basis = Basis(Vector3.UP, _eyes.x) * Basis(Vector3.RIGHT, -_eyes.y) * eye.basis
			skeleton.set_bone_global_pose(bone, eye)


## Yaw and pitch of a direction in skeleton space, where the character faces +Z.
func _angles(dir: Vector3, limit: float) -> Vector2:
	var yaw := atan2(dir.x, dir.z)
	var pitch := atan2(dir.y, Vector2(dir.x, dir.z).length())
	return Vector2(clampf(yaw, -limit, limit), clampf(pitch, -0.8, 0.8))
