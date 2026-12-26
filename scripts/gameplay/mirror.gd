class_name Mirror
extends Node3D
## A real planar mirror: a second camera at the reflected eye, with a frustum that fits the pane exactly.
## It renders only while the caretaker is near and can see the glass.

const REACH := 9.0
## Visual layer that the mirror sees and the caretaker does not.
const REFLECTION_ONLY := 1 << 10
const HANDS_LAYER := 1 << 1

var _view: SubViewport
var _camera: Camera3D
var _mat: ShaderMaterial
var _normal := Vector3.BACK
var _right := Vector3.RIGHT
var _up := Vector3.UP
var _centre := Vector3.ZERO
var _size := Vector2.ONE
var _room: StringName = &""


## `glass` is the pane of a mirror model that is already placed in the level.
static func attach(glass: MeshInstance3D) -> Mirror:
	var m := Mirror.new()
	m.top_level = true
	glass.add_child(m)
	m._measure(glass)
	m._build(glass)
	return m


func _measure(glass: MeshInstance3D) -> void:
	var arrays := glass.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var front := Vector3.ZERO
	for n: Vector3 in normals:
		if n.z > 0.5:
			front += n
	var to_world := glass.global_transform
	_normal = (to_world.basis * front.normalized()).normalized()
	# A standing glass leans back so far that it would show only the ceiling; half the lean shows a face.
	_normal.y *= 0.5
	_normal = _normal.normalized()
	_right = _normal.cross(Vector3.UP).normalized()
	_up = _right.cross(_normal).normalized()
	var low := Vector2.INF
	var high := -Vector2.INF
	var depth := -INF
	for p: Vector3 in points:
		var w := to_world * p
		var flat := Vector2(w.dot(_right), w.dot(_up))
		low = low.min(flat)
		high = high.max(flat)
		depth = maxf(depth, w.dot(_normal))
	_size = high - low
	var mid := (low + high) * 0.5
	_centre = _right * mid.x + _up * mid.y + _normal * depth


func _build(glass: MeshInstance3D) -> void:
	_view = SubViewport.new()
	_view.size = Vector2i(int(768.0 * _size.x / _size.y), 768)
	_view.use_hdr_2d = true
	_view.positional_shadow_atlas_size = 2048
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_camera = Camera3D.new()
	_camera.cull_mask = 0xFFFFF & ~HANDS_LAYER
	_camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_view.add_child(_camera)
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/mirror.gdshader")
	_mat.set_shader_parameter("view", _view.get_texture())
	_mat.set_shader_parameter("tex_macro", load("res://assets/textures/materials/_macro_noise.png"))
	_mat.set_shader_parameter("centre", _centre)
	_mat.set_shader_parameter("axis_x", _right)
	_mat.set_shader_parameter("axis_y", _up)
	_mat.set_shader_parameter("size", _size)
	glass.material_override = _mat


func _process(_delta: float) -> void:
	var eye_camera := get_viewport().get_camera_3d()
	var live := false
	if eye_camera:
		var eye := eye_camera.global_position
		var distance := (eye - _centre).dot(_normal)
		live = distance > 0.06 and eye.distance_to(_centre) < REACH and _on_screen(eye_camera) and _same_room(eye)
		if live:
			_place(eye, distance)
	var mode := SubViewport.UPDATE_ALWAYS if live else SubViewport.UPDATE_DISABLED
	if _view.render_target_update_mode != mode:
		_view.render_target_update_mode = mode
		_mat.set_shader_parameter("live", 1.0 if live else 0.0)
		if live:
			_camera.environment = _plain_environment()


func _same_room(eye: Vector3) -> bool:
	var level := GameManager.level
	if _room == &"":
		_room = level.room_at(_centre)
	return level.room_at(eye) == _room


func _place(eye: Vector3, distance: float) -> void:
	var reflected := eye - _normal * distance * 2.0
	_camera.global_transform = Transform3D(Basis(_right, _up, -_normal), reflected)
	var offset := _centre - reflected
	_camera.set_frustum(_size.y, Vector2(offset.dot(_right), offset.dot(_up)), distance, 60.0)


func _on_screen(eye_camera: Camera3D) -> bool:
	var half := (_right * _size.x + _up * _size.y) * 0.5
	for p: Vector3 in [_centre, _centre + half, _centre - half]:
		if eye_camera.is_position_in_frustum(p):
			return true
	return false


## Exposure and tone mapping happen once, in the main view.
func _plain_environment() -> Environment:
	var env := GameManager.gameplay.world_env.environment.duplicate() as Environment
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	env.glow_enabled = false
	env.adjustment_enabled = false
	env.volumetric_fog_enabled = false
	env.ssr_enabled = false
	env.ssil_enabled = false
	env.ssao_enabled = false
	return env
