class_name NightScript
extends Node
## Base for the seven nights. A night is a list of stages; "stage_<id>" sets up the tasks of a stage.
## setup() must bring the world into the right state from story flags, so that loading a save works.

var stages: Array[StringName] = []

var level: BellwetherLevel:
	get: return GameManager.level
var player: Player:
	get: return GameManager.player
var ghost: MournerController:
	get: return GameManager.ghost
var hud: GameHUD:
	get: return GameManager.hud
var objectives: ObjectiveTracker:
	get: return NightManager.objectives


func setup(_resumed: bool) -> void:
	pass


# --- objectives -------------------------------------------------------------

func task(id: StringName, text: String, count := 1, kind := ObjectiveDefinition.Kind.MAIN) -> void:
	objectives.add(ObjectiveDefinition.make(id, text, count, kind))


func side_task(id: StringName, text: String, count := 1) -> void:
	task(id, text, count, ObjectiveDefinition.Kind.SECONDARY)


func done(id: StringName, amount := 1) -> void:
	objectives.advance(id, amount)


func open(id: StringName) -> bool:
	return objectives.is_active(id)


# --- interactables ------------------------------------------------------------

## A spot that can be interacted with. With `once`, a story flag remembers it across saves.
func spot(id: StringName, prompt: String, where: Vector3, size: Vector3, action: Callable, once := true, hold := 0.0) -> Interactable:
	if once and GameManager.flag("used_" + id):
		return null
	var it := Interactable.new()
	it.name = String(id)
	it.id = id
	it.prompt = prompt
	it.box_size = size
	it.hold_time = hold
	level.dynamic.add_child(it)
	it.global_position = where
	it.interacted.connect(func(_p: Player) -> void:
		if once:
			GameManager.set_flag("used_" + id)
			it.retire()
		action.call())
	return it


## An object that can be picked up. Shows the model until it is taken.
func item(id: StringName, prompt: String, model: String, where: Vector3, yaw: float, action: Callable, size := Vector3(0.35, 0.3, 0.35)) -> Interactable:
	if GameManager.flag("used_" + id):
		return null
	var it := spot(id, prompt, where, size, action)
	it.hand_animation = "pickup"
	it.sound = "item_pickup"
	it.attach_model(model, yaw)
	return it


## A spot that belongs to an objective. Survives saving in the middle of a counted task: spots already used
## count again, and a single task that was interrupted before it was finished can be done once more.
func task_spot(objective: StringName, id: StringName, prompt: String, where: Vector3, size: Vector3, action := Callable(), hold := 0.0) -> Interactable:
	if not _wanted(objective, id):
		return null
	var it := spot(id, prompt, where, size, func() -> void:
		if action.is_valid():
			await action.call()
		done(objective), true, hold)
	it.set_meta("objective", objective)
	return it


func task_item(objective: StringName, id: StringName, prompt: String, model: String, where: Vector3, yaw: float, action := Callable(), size := Vector3(0.35, 0.3, 0.35)) -> Interactable:
	if not _wanted(objective, id):
		return null
	var it := item(id, prompt, model, where, yaw, func() -> void:
		if action.is_valid():
			await action.call()
		done(objective), size)
	it.set_meta("objective", objective)
	return it


func task_document(objective: StringName, id: StringName, where: Vector3, yaw: float, model := "paper_sheet", after := Callable()) -> Interactable:
	var it := document(id, where, yaw, model, func() -> void:
		if after.is_valid():
			await after.call()
		if open(objective):
			done(objective))
	if open(objective):
		it.set_meta("objective", objective)
	return it


func _wanted(objective: StringName, id: StringName) -> bool:
	if not open(objective):
		return false
	if GameManager.flag("used_" + id):
		if objectives.count_of(objective) > 1:
			done(objective)
			return false
		GameManager.set_flag("used_" + id, false)
	return true


func document(id: StringName, where: Vector3, yaw: float, model := "paper_sheet", after := Callable()) -> Interactable:
	var doc := Documents.fetch(id)
	var it := Interactable.new()
	it.name = "doc_" + id
	it.id = id
	it.prompt = "Read"
	it.box_size = Vector3(0.4, 0.22, 0.4)
	it.hand_animation = "read_hold"
	it.sound = "paper_pickup"
	level.dynamic.add_child(it)
	it.global_position = where
	it.attach_model(model, yaw)
	it.interacted.connect(func(_p: Player) -> void:
		InventoryManager.add_document(id)
		await hud.read(doc)
		if after.is_valid():
			after.call())
	return it


## One mourning card is hidden every night. All seven are needed for the secret ending.
func mourning_card(number: int, where: Vector3, yaw := 0.0) -> void:
	var id := StringName("card_%d" % number)
	if InventoryManager.secrets.has(id):
		return
	var it := item(id, "Take", "mourning_card", where, yaw, func() -> void:
		InventoryManager.add_secret(id)
		InventoryManager.add_document(id)
		AudioManager.play("note_found", -6.0)
		SaveManager.save_game.call_deferred()
		await hud.read(Documents.fetch(id)), Vector3(0.3, 0.25, 0.3))
	if it:
		it.quiet = true


func hidden_mark(id: StringName, where: Vector3, yaw: float, kind: HiddenMark.Kind, symbol: int, size := 0.6) -> HiddenMark:
	var mark := HiddenMark.new()
	mark.name = String(id)
	mark.kind = kind
	mark.symbol = symbol
	mark.mark_size = size
	level.dynamic.add_child(mark)
	mark.global_position = where
	mark.rotation_degrees.y = yaw
	return mark


# --- events --------------------------------------------------------------------

func event(id: StringName, action: Callable, opts: Dictionary = {}) -> void:
	HorrorEventDirector.register(HorrorEventDefinition.make(id, NightManager.current_night, opts), action)


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, false).timeout


func say(speaker: String, text: String, voice := "", seconds := 0.0) -> void:
	await hud.say(speaker, text, voice, seconds)


func think(text: String, seconds := 0.0) -> void:
	hud.say("", text, "", seconds)


func supply(kind: StringName, model: String, where: Vector3, amount: int, id: StringName) -> void:
	var it := item(id, "Take", model, where, 20, func() -> void: InventoryManager.add_resource(kind, amount))
	if it:
		it.set_meta("supply", kind)


func _out_of(kind: StringName) -> bool:
	if InventoryManager.count(kind) > 0:
		return false
	if kind == &"oil" and (player.relics.get_relic(&"lantern") as LanternRelic)._fuel > 0.0:
		return false
	# Give the last swing time to produce smoke and reveal its marks.
	if kind == &"incense" and player.relics.get_relic(&"censer").cooldown > 0.0:
		return false
	for it: Interactable in get_tree().get_nodes_in_group(&"interactable"):
		if it.enabled and it.get_meta("supply", &"") == kind:
			return false
	return true


## One physical measure at a time, only while a mandatory action still needs it.
func reserve(objective: StringName, kind: StringName, where: Vector3, needed: Callable, id: StringName) -> void:
	var model: String = {&"incense": "incense_pouch", &"oil": "lamp_oil_tin", &"wax": "wax_stick"}[kind]
	var pickup: Interactable
	while is_inside_tree() and open(objective) and needed.call():
		if not is_instance_valid(pickup) and _out_of(kind):
			GameManager.set_flag("used_" + id, false)
			pickup = item(id, "Take", model, where, 20, func() -> void: InventoryManager.add_resource(kind, 1))
		await wait(0.5)
	if is_instance_valid(pickup) and pickup.enabled:
		pickup.queue_free()


func reserve_for_marks(objective: StringName, kind: StringName, where: Vector3, marks: Array[HiddenMark], id: StringName) -> void:
	reserve(objective, kind, where, func() -> bool:
		return marks.any(func(mark: HiddenMark) -> bool: return not mark.was_revealed), id)


## Completes an objective when the caretaker reaches a room.
func watch_room(objective: StringName, room: StringName) -> void:
	while is_inside_tree() and open(objective):
		if player.room == room:
			done(objective)
			return
		await wait(0.3)
