extends RefCounted
## The --costs half of speed.gd: hide each part of a scene in turn and list what goes away. Not run by itself.

const TIMED_PARTS := 10       # parts worth timing per view, heaviest first
const PART_ROUNDS := 5
const PART_DRAWS := 12
const SHOWN := 24             # lines printed per view, besides the timed ones

var tool: SceneTree           # speed.gd, which has the camera, the counting and the clock


func _init(speed: SceneTree) -> void:
	tool = speed


func run(result: Dictionary, under: String) -> void:
	var stem := under.get_file().trim_suffix("*") if under.ends_with("*") else ""
	var path := under.get_base_dir() if stem else under
	result["under"] = under
	for v: Dictionary in tool.plan.views:
		await tool.go(v)
		if tool.failed: return
		var top := tool.current_scene if path.is_empty() else tool.current_scene.get_node_or_null(path)
		if top == null: return tool.stop("there is no node %s in the scene" % path)
		var groups := _parts(top, stem)
		if groups.is_empty(): return tool.stop("nothing to hide in " + (under if under else "the scene"))

		var all: Array[int] = tool.count()
		var rows: Array[Dictionary] = []
		for name: String in groups:
			var some: Array = groups[name]
			_note(rows, all, name, some, "all of it", _hide.bind(some))
			_note(rows, all, name, some, "its shadow", _shade.bind(some))
		rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.triangles > b.triangles)
		var whole: Array[Dictionary] = []
		var switches := [["every shadow", _no_shadows]]
		if tool.times: switches += [["half the width and height", _half], ["smooth edges (MSAA)", _rough]]      # these only save time
		for s: Array in switches:
			var gone := _without(all, s[1])
			whole.append({"part": "(whole picture)", "about": "", "what": s[0], "triangles": gone[0], "draw_calls": gone[1], "switch": s[1]})
		if tool.times:
			# few triangles can still fill the screen, so the ones with most draw calls get a turn too
			var by_calls := rows.duplicate()
			by_calls.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.draw_calls > b.draw_calls)
			for r: Dictionary in whole + rows.slice(0, TIMED_PARTS) + by_calls.slice(0, TIMED_PARTS / 2):
				if "saves_ms" not in r: _time_without(r)
		for r: Dictionary in whole + rows: r.erase("switch")

		var seen: Dictionary = tool.about_view(v)
		seen.merge({"triangles": all[0], "draw_calls": all[1], "without": whole + rows})
		if tool.times: seen["draw_ms"] = tool.draw(tool.DRAWS)
		result.views[v.name] = seen
		_print(v.name, seen, whole.size())
		tool.save_picture(v)
	print("\nEach line is what goes away without that part. Lines overlap, so they don't add up.")
	print("Each picture is a still, so shadows that lamps cast of moving things are missing. The sun's are there.")


func _print(view: String, seen: Dictionary, whole: int) -> void:
	print("\n%s: %d triangles, %d draw calls%s" % [view, seen.triangles, seen.draw_calls, ", %.2f ms" % seen.draw_ms if "draw_ms" in seen else ""])
	var left := 0
	for i: int in seen.without.size():
		var r: Dictionary = seen.without[i]
		if i >= whole + SHOWN and "saves_ms" not in r:
			left += 1
			continue
		var said := ""
		if "saves_ms" in r: said = "%7.2f ms%s" % [r.saves_ms, "" if r.saves_ms > r.give_or_take_ms else "  (too small to tell)"]
		print("  %9d triangles %5d calls  %-26s %s  %s%s" % [r.triangles, r.draw_calls, r.what, r.part, r.about, said])
	if left: print("  and %d more with fewer triangles, in result.json" % left)


func _note(rows: Array[Dictionary], all: Array[int], name: String, some: Array, what: String, switch: Callable) -> void:
	var gone := _without(all, switch)
	if gone[0] == 0 and gone[1] == 0: return
	rows.append({"part": name, "about": _about(some), "what": what, "triangles": gone[0], "draw_calls": gone[1], "switch": switch})


# --- finding the parts ---

## The nearest things below a node that can be hidden, by name. A big scene has hundreds, so Tree1, Tree2 and so on go together,
## unless a stem asks for those one by one. Names made up by the engine (@Node3D@12) say nothing, so there the file counts too.
func _parts(top: Node, stem: String) -> Dictionary:
	var by := {}
	for n in _nearest(top):
		var end := str(n.name).rstrip("0123456789")
		if stem and end != stem: continue
		var label := str(top.get_path_to(n))
		if stem.is_empty():
			label = label.trim_suffix(str(n.name)) + end + "*"
			if end.begins_with("@"): label += " " + _made_from(n)
		by.get_or_add(label, []).append(n)
	for label: String in by.keys():
		if by[label].size() > 1 or stem: continue
		var alone: Array = by[label]
		by.erase(label)
		by[str(top.get_path_to(alone[0]))] = alone
	return by


func _nearest(n: Node) -> Array[Node]:
	var found: Array[Node] = []
	for c in n.get_children(true):
		if c is Node3D or c is CanvasItem or c is CanvasLayer:
			if c.visible: found.append(c)
		else: found.append_array(_nearest(c))
	return found


func _about(some: Array) -> String:
	var n: Node = some[0]
	if some.size() > 1: return "(%d of them) " % some.size()
	if n is Node3D: return "%s at %d, %d, %d " % [_made_from(n), n.global_position.x, n.global_position.y, n.global_position.z]
	return _made_from(n) + " "


## The scene, script or first model file that tells what a thing is.
func _made_from(n: Node) -> String:
	if n.scene_file_path: return n.scene_file_path.get_file()
	if n.get_script() and n.get_script().resource_path: return n.get_script().resource_path.get_file()
	for m: Node in [n] + n.find_children("*", "MeshInstance3D", true, false):
		if m is MeshInstance3D and m.mesh and m.mesh.resource_path: return m.mesh.resource_path.get_slice("::", 0).get_file()
	return ""


# --- switching them off ---

## A switch turns something off and hands back how to turn it on again. No game frame passes in between.
func _without(all: Array[int], switch: Callable) -> Array[int]:
	var back: Callable = switch.call()
	var n: Array[int] = tool.count()
	back.call()
	return [all[0] - n[0], all[1] - n[1]]


func _time_without(r: Dictionary) -> void:
	var saved: Array[float] = []
	for i in PART_ROUNDS:                                   # with and without in turns, as a warm machine gets slower
		var with: float = tool.draw(PART_DRAWS)
		var back: Callable = r["switch"].call()
		var less: float = tool.draw(PART_DRAWS)
		back.call()
		saved.append(with - less)
	r["saves_ms"] = tool.middle(saved)
	r["give_or_take_ms"] = (saved.max() - saved.min()) / 2.0


func _hide(some: Array) -> Callable:
	for n: Node in some: n.visible = false
	return func() -> void:
		for n: Variant in some:
			if is_instance_valid(n): n.visible = true         # a game may drop things when they are hidden


func _shade(some: Array) -> Callable:
	var were := {}
	for n: Node in some:
		for g: Node in [n] + n.find_children("*", "GeometryInstance3D", true, false):
			if g is not GeometryInstance3D or g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF: continue
			were[g] = [g.cast_shadow, g.layers]
			# a stand-in that only casts would turn up in the picture if its shadow were switched off
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY: g.layers = 0
			else: g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return func() -> void:
		for g: Variant in were:
			if not is_instance_valid(g): continue
			g.cast_shadow = were[g][0]
			g.layers = were[g][1]


func _no_shadows() -> Callable:
	var were: Array[Node] = tool.root.find_children("*", "Light3D", true, false).filter(func(l: Light3D) -> bool: return l.shadow_enabled)
	for l: Light3D in were: l.shadow_enabled = false
	return func() -> void:
		for l: Light3D in were: l.shadow_enabled = true


func _half() -> Callable:
	var was := tool.root.scaling_3d_scale
	tool.root.scaling_3d_scale = was / 2.0
	return func() -> void: tool.root.scaling_3d_scale = was


func _rough() -> Callable:
	var was := tool.root.msaa_3d
	tool.root.msaa_3d = Viewport.MSAA_DISABLED
	return func() -> void: tool.root.msaa_3d = was
