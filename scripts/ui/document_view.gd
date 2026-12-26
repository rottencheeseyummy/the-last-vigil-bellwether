class_name DocumentView
## Builds the paper that documents and written decisions are shown on.

const PAPERS := {
	"clean": "ui_paper_clean", "aged": "ui_paper_aged", "register": "ui_paper_register", "card": "ui_card_black_border",
}


static func _sheet(style: String, size: Vector2) -> Control:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.62)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(center)
	var paper := PanelContainer.new()
	paper.name = "Paper"
	paper.custom_minimum_size = size
	var box: StyleBox
	var path := "res://assets/textures/environment/%s.png" % PAPERS.get(style, "ui_paper_aged")
	if ResourceLoader.exists(path):
		var tex := StyleBoxTexture.new()
		tex.texture = load(path)
		box = tex
	else:
		var flat := StyleBoxFlat.new()
		flat.bg_color = Color(0.83, 0.77, 0.64)
		box = flat
	box.content_margin_left = 84
	box.content_margin_right = 84
	box.content_margin_top = 74
	box.content_margin_bottom = 64
	paper.add_theme_stylebox_override("panel", box)
	paper.rotation_degrees = randf_range(-0.5, 0.5)
	center.add_child(paper)
	return root


static func build(doc: Dictionary) -> Control:
	var style: String = doc.get("style", "aged")
	var root := _sheet(style, Vector2(740 if style != "card" else 560, 920 if style != "card" else 700))
	var paper := root.find_child("Paper", true, false)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 16)
	paper.add_child(column)
	var typed: bool = doc.get("typed", false)
	if doc.get("title", "") != "":
		var title := UITheme.label(doc["title"], 32, UITheme.INK, UITheme.typewriter() if typed else UITheme.serif())
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		column.add_child(title)
	var text := RichTextLabel.new()
	text.bbcode_enabled = true
	text.text = doc["body"]
	text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	text.add_theme_color_override("default_color", UITheme.INK)
	text.add_theme_font_override("normal_font", UITheme.typewriter() if typed else UITheme.serif())
	text.add_theme_font_override("italics_font", UITheme.italic())
	text.add_theme_font_override("bold_font", UITheme.serif())
	for kind: String in ["normal", "italics", "bold"]:
		text.add_theme_font_size_override(kind + "_font_size", 21 if typed else 25)
	text.add_theme_constant_override("line_separation", 5)
	column.add_child(text)
	var close := UITheme.label("%s   Put away" % SettingsManager.key_name("interact"), 19, Color(0.13, 0.1, 0.08, 0.6), UITheme.italic())
	close.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	column.add_child(close)
	return root


static func choice(title: String, body: String, options: Array, can_cancel: bool, pick: Callable) -> Control:
	var root := _sheet("register", Vector2(760, 0))
	root.set_meta("can_cancel", can_cancel)
	var paper := root.find_child("Paper", true, false)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	paper.add_child(column)
	var head := UITheme.label(title, 32, UITheme.INK)
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(head)
	if body != "":
		var text := UITheme.label(body, 24, UITheme.INK, UITheme.italic())
		text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		text.custom_minimum_size.x = 590
		column.add_child(text)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(590, minf(options.size() * 48.0, 540.0))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	column.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)
	for i in options.size():
		var b := UITheme.button(options[i], pick.bind(i), 26)
		_ink(b)
		list.add_child(b)
		if i == 0:
			b.ready.connect(b.grab_focus)
	if can_cancel:
		var back := UITheme.button("Leave it for now", pick.bind(-1), 21)
		_ink(back)
		column.add_child(back)
	return root


static func _ink(b: Button) -> void:
	b.add_theme_color_override("font_color", Color(0.2, 0.15, 0.11, 0.9))
	b.add_theme_color_override("font_hover_color", Color(0.35, 0.08, 0.05))
	b.add_theme_color_override("font_focus_color", Color(0.35, 0.08, 0.05))
