class_name LedgerRelic
extends Relic
## The Namekeeper's Ledger. Opened at a grave it shows who the book says lies there - and who does not.


func _init() -> void:
	id = &"ledger"
	title = "Namekeeper's Ledger"
	model_name = "relic_ledger"
	raise_animation = "ledger_open"
	idle_animation = "ledger_idle"
	cooldown_length = 1.5


func use() -> void:
	cooldown = cooldown_length
	AudioManager.play("paper_turn_*", -5.0)
	var grave := GameManager.level.nearest_crypt(player.global_position, 4.5)
	if NightManager.script_node.has_method("ledger_used") and NightManager.script_node.call("ledger_used", grave):
		return
	if grave == &"":
		await GameManager.hud.read(Documents.fetch(&"ledger_index"))
		return
	await GameManager.hud.read(Documents.ledger_entry(grave))
