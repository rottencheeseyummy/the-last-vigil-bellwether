class_name GreyboxRoom
## Plain collision rooms from layout.json. Used while a room model is missing (development and logic tests)
## and to derive the occluders for the finished rooms.

const T := 0.2


static func build(id: String, layout: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = id
	var r: Dictionary = layout["rooms"][id]
	var y: float = r["floor"]
	if r.has("floor_end"):
		_stair(root, r)
	elif r.get("shape", "") == "round":
		var c: Array = r["center"]
		var rad: float = r["radius"]
		_box(root, Vector3(c[0], y - 0.1, c[1]), Vector3(rad * 2 + 1.0, 0.2, rad * 2 + 1.0))
	else:
		for s: Dictionary in r.get("segments", [r]):
			var size := Vector3(s["x"][1] - s["x"][0] + 0.4, 0.2, s["z"][1] - s["z"][0] + 0.4)
			_box(root, Vector3((s["x"][0] + s["x"][1]) / 2.0, y - 0.1, (s["z"][0] + s["z"][1]) / 2.0), size)
	for wall: Array in wall_boxes(layout, id):
		_box(root, wall[0], wall[1])
	return root


static func _stair(root: Node3D, r: Dictionary) -> void:
	var along_z: bool = String(r["descends"]).ends_with("z")
	var x0: float = r["x"][0]
	var x1: float = r["x"][1]
	var z0: float = r["z"][0]
	var z1: float = r["z"][1]
	var top: float = r["floor"]
	var low: float = r["floor_end"]
	var l: float = r["landing"]
	if along_z:
		_box(root, Vector3((x0 + x1) / 2, top - 0.1, z1 - l / 2 + 0.1), Vector3(x1 - x0, 0.2, l + 0.4))
		_box(root, Vector3((x0 + x1) / 2, low - 0.1, z0 + l / 2 - 0.1), Vector3(x1 - x0, 0.2, l + 0.4))
		var run := z1 - z0 - 2 * l
		var ramp := _box(root, Vector3((x0 + x1) / 2, (top + low) / 2 - 0.12, (z0 + z1) / 2), Vector3(x1 - x0, 0.2, Vector2(run, top - low).length() + 0.1))
		ramp.rotation.x = -atan2(top - low, run)
	else:
		_box(root, Vector3(x0 + l / 2 - 0.1, top - 0.1, (z0 + z1) / 2), Vector3(l + 0.4, 0.2, z1 - z0))
		_box(root, Vector3(x1 - l / 2 + 0.1, low - 0.1, (z0 + z1) / 2), Vector3(l + 0.4, 0.2, z1 - z0))
		var run := x1 - x0 - 2 * l
		var ramp := _box(root, Vector3((x0 + x1) / 2, (top + low) / 2 - 0.12, (z0 + z1) / 2), Vector3(Vector2(run, top - low).length() + 0.1, 0.2, z1 - z0))
		ramp.rotation.z = -atan2(top - low, run)


static func _box(root: Node3D, at: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	var mesh := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mesh.mesh = bm
	body.add_child(mesh)
	root.add_child(body)
	body.position = at
	return body


## Boxes [center, size] for every wall piece around the openings.
static func wall_boxes(layout: Dictionary, only := "") -> Array:
	var out: Array = []
	for id: String in layout["rooms"]:
		if only != "" and id != only:
			continue
		var r: Dictionary = layout["rooms"][id]
		var low := minf(r["floor"], r.get("floor_end", r["floor"]))
		var high: float = r["floor"] + r["height"]
		if r.get("shape", "") == "round":
			_round_walls(out, r, layout, id)
			continue
		var segments: Array = r.get("segments", [r])
		for s: Dictionary in segments:
			var x0: float = s["x"][0]
			var x1: float = s["x"][1]
			var z0: float = s["z"][0]
			var z1: float = s["z"][1]
			_wall(out, layout, id, segments, "x", x0 - T / 2, z0, z1, low, high)
			_wall(out, layout, id, segments, "x", x1 + T / 2, z0, z1, low, high)
			_wall(out, layout, id, segments, "z", z0 - T / 2, x0, x1, low, high)
			_wall(out, layout, id, segments, "z", z1 + T / 2, x0, x1, low, high)
	return out


static func _wall(out: Array, layout: Dictionary, room: String, segments: Array, normal: String, plane: float, a: float, b: float, low: float, high: float) -> void:
	var gaps: Array = []
	for key: String in layout["openings"]:
		var o: Dictionary = layout["openings"][key]
		if o["normal"] != normal or not (o["rooms"] as Array).has(room):
			continue
		var across: float = o["pos"][0] if normal == "x" else o["pos"][2]
		if absf(across - plane) > 0.35:
			continue
		var along: float = o["pos"][2] if normal == "x" else o["pos"][0]
		gaps.append([along - o["w"] / 2.0, along + o["w"] / 2.0, o["pos"][1], o["pos"][1] + o["h"]])
	# Where two segments of one room meet there is no wall.
	for s: Dictionary in segments:
		var lo: float = s["x"][0] if normal == "x" else s["z"][0]
		var hi: float = s["x"][1] if normal == "x" else s["z"][1]
		if segments.size() > 1 and (absf(lo - plane) < 0.35 or absf(hi - plane) < 0.35):
			var other: Array = s["z"] if normal == "x" else s["x"]
			if absf(other[0] - a) > 0.01 or absf(other[1] - b) > 0.01:
				gaps.append([maxf(a, other[0]), minf(b, other[1]), low, high])
	gaps.sort_custom(func(p: Array, q: Array) -> bool: return p[0] < q[0])
	var cursor := a - T
	for g: Array in gaps:
		if g[1] <= g[0]:
			continue
		_piece(out, normal, plane, cursor, g[0], low, high)
		_piece(out, normal, plane, g[0], g[1], g[3], high)
		_piece(out, normal, plane, g[0], g[1], low, g[2])
		cursor = g[1]
	_piece(out, normal, plane, cursor, b + T, low, high)


static func _piece(out: Array, normal: String, plane: float, a: float, b: float, low: float, high: float) -> void:
	if b - a < 0.02 or high - low < 0.02:
		return
	var mid := (a + b) / 2.0
	var y := (low + high) / 2.0
	if normal == "x":
		out.append([Vector3(plane, y, mid), Vector3(T, high - low, b - a)])
	else:
		out.append([Vector3(mid, y, plane), Vector3(b - a, high - low, T)])


static func _round_walls(out: Array, r: Dictionary, _layout: Dictionary, _id: String) -> void:
	# The only opening of the round chamber is at its south side.
	var c := Vector2(r["center"][0], r["center"][1])
	var rad: float = r["radius"]
	var y: float = r["floor"] + 2.0
	out.append([Vector3(c.x, y, c.y - rad - T), Vector3(rad * 2, 4, T)])
	out.append([Vector3(c.x - rad - T, y, c.y), Vector3(T, 4, rad * 2)])
	out.append([Vector3(c.x + rad + T, y, c.y), Vector3(T, 4, rad * 2)])
	out.append([Vector3(c.x - rad / 2 - 0.4, y, c.y + rad + T), Vector3(rad - 0.8, 4, T)])
	out.append([Vector3(c.x + rad / 2 + 0.4, y, c.y + rad + T), Vector3(rad - 0.8, 4, T)])
