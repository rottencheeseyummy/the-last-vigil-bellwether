class_name MournerCloth
## Delayed secondary motion for skirt, veil and hair chains (names: skirt_XX_Y, veil_XX_Y, hair_XX_Y).

const TUNING := {
	"skirt": {"stiffness": 3.2, "drag": 0.55, "gravity": 0.0, "radius": 0.02},
	"veil": {"stiffness": 0.35, "drag": 0.5, "gravity": 0.9, "radius": 0.02},
	"hair": {"stiffness": 0.8, "drag": 0.6, "gravity": 1.2, "radius": 0.015},
}


static func attach(skeleton: Skeleton3D) -> SpringBoneSimulator3D:
	var chains: Dictionary = {}
	for i in skeleton.get_bone_count():
		var bone := skeleton.get_bone_name(i)
		var parts := bone.split("_")
		if parts.size() == 3 and TUNING.has(parts[0]) and parts[2].is_valid_int():
			var key := parts[0] + "_" + parts[1]
			if not chains.has(key):
				chains[key] = []
			(chains[key] as Array).append(bone)
	if chains.is_empty():
		return null
	var sim := SpringBoneSimulator3D.new()
	sim.name = "ClothSprings"
	skeleton.add_child(sim)
	sim.setting_count = chains.size()
	var index := 0
	for key: String in chains:
		var bones: Array = chains[key]
		bones.sort_custom(func(a: String, b: String) -> bool: return int(a.get_slice("_", 2)) < int(b.get_slice("_", 2)))
		var t: Dictionary = TUNING[key.get_slice("_", 0)]
		sim.set_root_bone_name(index, bones.front())
		sim.set_end_bone_name(index, bones.back())
		sim.set_stiffness(index, t["stiffness"])
		sim.set_drag(index, t["drag"])
		sim.set_gravity(index, t["gravity"])
		sim.set_radius(index, t["radius"])
		# The skirt hangs close to the legs already; pushed by the leg capsules its front panels part.
		sim.set_enable_all_child_collisions(index, not key.begins_with("skirt"))
		index += 1
	for leg: Array in [["thigh_l", 0.1], ["thigh_r", 0.1], ["shin_l", 0.08], ["shin_r", 0.08], ["upper_leg_l", 0.1], ["upper_leg_r", 0.1]]:
		if skeleton.find_bone(leg[0]) >= 0:
			var capsule := SpringBoneCollisionCapsule3D.new()
			capsule.bone_name = leg[0]
			capsule.radius = leg[1]
			capsule.height = 0.5
			capsule.position_offset = Vector3(0, 0.25, 0)
			sim.add_child(capsule)
	return sim
