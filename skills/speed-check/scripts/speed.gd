extends SceneTree
## Time a Godot 4 game from fixed places, or find out what its picture is spent on. Nothing is added to the project.
##
##   godot --path GAME --resolution 1920x1080 --script /full/path/speed.gd -- --views=/full/path/views.json --out=/full/path/before
##
##   --costs          instead of timing: hide each part of the scene in turn and list what it takes
##   --costs=A/B      the same for the parts of one node, to go a level deeper. Things named alike are listed
##                    as one (Tree*); --costs=A/Tree* takes those one by one
##   --no-times       count triangles and draw calls only (they hold on any machine, times don't)
##
## views.json:
##   {"scene": "res://level.tscn",                     left out: the project's main scene
##    "setup": "res://tools/speed_setup.gd",           optional, see below
##    "views": [{"name": "gate", "from": [0, 2, 8], "at": [0, 1, 0], "fov": 60}]}       fov is optional
##
## The setup script is for what only the game knows, such as skipping a title or moving the player along with the view.
## Both functions are optional:   func ready(scene: Node)      func view(scene: Node, view: Dictionary)
##
## Writes result.json and a picture of each view. Needs a window: --headless draws nothing.

const ROUNDS := 6             # times round all the views, so a slow moment doesn't land on one of them
const DRAWS := 30             # pictures drawn per round
const PLAY_SECONDS := 4.0     # of ordinary playing, per view
const TIMED_PARTS := 10       # parts worth timing per view, heaviest first
const PART_ROUNDS := 5
const PART_DRAWS := 12

var plan: Dictionary
var out := ""
var setup: Object
var camera: Camera3D
var place := Transform3D.IDENTITY
var fov := 0.0
var in_front := true
var failed := false


func _initialize() -> void:
	var file := ""
	var costs := false
	var under := ""
	var times := true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--views="): file = a.trim_prefix("--views=")
		elif a.begins_with("--out="): out = a.trim_prefix("--out=")
		elif a == "--no-times": times = false
		elif a == "--costs" or a.begins_with("--costs="):
			costs = true
			under = a.trim_prefix("--costs").trim_prefix("=")
	if DisplayServer.get_name() == "headless": return _stop("--headless draws nothing, run it with a window")
	if file.is_empty() or out.is_empty(): return _stop("needs --views=FILE and --out=FOLDER after a bare --")
	_read(file)
	if failed: return
	if DirAccess.make_dir_recursive_absolute(out) != OK: return _stop("can't make the folder " + out)

	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var scene: String = plan.get("scene", ProjectSettings.get_setting("application/run/main_scene", ""))
	if change_scene_to_file(scene) != OK: return _stop("can't open the scene " + scene)
	while current_scene == null: await process_frame
	await _wait(1.0)
	if setup and setup.has_method("ready"): await setup.ready(current_scene)
	camera = root.get_camera_3d()
	if camera == null:
		camera = Camera3D.new()
		root.add_child(camera)
	camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	RenderingServer.frame_pre_draw.connect(_hold)
	DisplayServer.window_move_to_foreground()

	await process_frame
	var picture := root.get_texture().get_image()           # the texture itself gives a wrong size when the game stretches its window
	var result := {"kind": "costs" if costs else "speed", "godot": Engine.get_version_info().string,
		"renderer": RenderingServer.get_current_rendering_method(), "graphics": RenderingServer.get_video_adapter_name(),
		"size": [picture.get_width(), picture.get_height()], "debug_build": OS.is_debug_build(), "views": {}}
	print("%s, %s, %d x %d" % [result.graphics, result.renderer, result.size[0], result.size[1]])
	if costs: await _costs(result, under, times)
	else: await _speed(result, times)
	if failed: return
	var f := FileAccess.open(out.path_join("result.json"), FileAccess.WRITE)
	if f == null: return _stop("can't write in " + out)
	f.store_string(JSON.stringify(result, "  ", false))
	f.close()
	print("wrote ", out.path_join("result.json"))
	quit()


func _stop(why: String) -> void:
	failed = true
	printerr("speed.gd: ", why)
	quit(1)


func _read(file: String) -> void:
	var said: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	if said is not Dictionary: return _stop("can't read %s as JSON" % file)
	plan = said
	for k: String in plan:
		if k not in ["scene", "setup", "views"]: return _stop("unknown word in the views file: " + k)
	var names := {}
	if plan.get("views") is not Array or plan.views.is_empty(): return _stop("the views file lists no views")
	for v: Variant in plan.views:
		if v is not Dictionary or v.get("name") is not String or not _three(v.get("from")) or not _three(v.get("at")):
			return _stop("each view needs a name, and three numbers each for from and at")
		if v.name != v.name.validate_filename() or v.name in names: return _stop("a view's name is used twice or can't be a file name: " + v.name)
		if _spot(v.from).is_equal_approx(_spot(v.at)): return _stop("from and at are the same spot in " + v.name)
		names[v.name] = true
	if plan.has("setup"):
		var s: Variant = load(plan.setup)
		if s is not GDScript or not s.can_instantiate(): return _stop("can't load the setup script " + str(plan.setup))
		setup = s.new()


func _three(a: Variant) -> bool:
	return a is Array and a.size() == 3 and a.all(func(n: Variant) -> bool: return n is float or n is int)


func _spot(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## Lets the game run a moment. Nobody looks at these frames, so only the last few are drawn.
func _wait(seconds: float) -> void:
	RenderingServer.render_loop_enabled = false
	var until := Time.get_ticks_msec() + int(seconds * 1000)
	while Time.get_ticks_msec() < until: await process_frame
	RenderingServer.render_loop_enabled = true
	for i in 3: await process_frame


## The game's own camera is the one that moves, so whatever hangs on it (a pen line, a fog sheet) comes along.
## Done just before each picture, after the game's own camera code has had its say.
func _hold() -> void:
	if not is_instance_valid(camera): return
	if not camera.current: camera.make_current()
	if fov > 0.0: camera.fov = fov
	camera.global_transform = place
	_settle_below(camera)


func _settle_below(n: Node) -> void:
	if n is Node3D: n.force_update_transform()
	for c in n.get_children(): _settle_below(c)


func _go(v: Dictionary) -> void:
	var way := _spot(v.at) - _spot(v.from)
	var up := Vector3.FORWARD if absf(way.normalized().y) > 0.999 else Vector3.UP
	place = Transform3D(Basis.looking_at(way, up), _spot(v.from))
	fov = v.get("fov", 0.0)
	if setup and setup.has_method("view"): await setup.view(current_scene, v)
	await _wait(0.4)


## Milliseconds for one picture. The graphics chip works behind the program's back, and reading the picture waits for it.
func _draw(n: int) -> float:
	for i in 2: RenderingServer.force_draw(false)
	root.get_texture().get_image()
	var t := Time.get_ticks_usec()
	for i in n: RenderingServer.force_draw(false)
	root.get_texture().get_image()
	return (Time.get_ticks_usec() - t) / 1000.0 / n


func _count() -> Array[int]:
	RenderingServer.force_draw(false)
	return [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]


func _middle(a: Array) -> float:
	var s := a.duplicate()
	s.sort()
	return (s[(s.size() - 1) / 2] + s[s.size() / 2]) / 2.0


func _speed(result: Dictionary, times: bool) -> void:
	for turn in (ROUNDS if times else 1):
		for v: Dictionary in plan.views:
			await _go(v)
			var r: Dictionary = result.views.get_or_add(v.name, {"draw_ms": []})
			if times: r.draw_ms.append(_draw(DRAWS))
			if turn: continue
			var n := _count()
			r.triangles = n[0]
			r.draw_calls = n[1]
			if root.get_texture().get_image().save_png(out.path_join(v.name + ".png")) != OK: return _stop("can't save pictures in " + out)
	if not times: for r: Dictionary in result.views.values(): r.erase("draw_ms")
	else:
		for v: Dictionary in plan.views:
			await _go(v)
			await _play(result.views[v.name])
	for k: String in result.views:
		var r: Dictionary = result.views[k]
		var line := "%-24s %9d triangles %6d draw calls" % [k, r.triangles, r.draw_calls]
		if times: line += "   drawing %6.2f ms   playing %6.2f ms, slowest 1%% %6.2f, worst %6.2f" % [_middle(r.draw_ms), r.play_ms, r.play_slow_ms, r.play_worst_ms]
		print(line)
	if times and not in_front: print("The window was not in front the whole time, so the playing times don't count. The drawing times do.")
	if times: result["in_front"] = in_front


## Ordinary frames, with the game running: scripts, physics and all.
func _play(r: Dictionary) -> void:
	var ms: Array[float] = []
	await process_frame
	var began := Time.get_ticks_usec()
	var last := began
	while last - began < PLAY_SECONDS * 1e6 or ms.size() < 100:
		await process_frame
		var now := Time.get_ticks_usec()
		ms.append((now - last) / 1000.0)
		last = now
		if not DisplayServer.window_is_focused(): in_front = false
	ms.sort()
	r["play_ms"] = _middle(ms)
	r["play_slow_ms"] = ms[int(ceil(ms.size() * 0.99)) - 1]
	r["play_worst_ms"] = ms[-1]


# --- what the picture is spent on ---

func _costs(result: Dictionary, under: String, times: bool) -> void:
	var stem := under.get_file().trim_suffix("*") if under.ends_with("*") else ""
	var path := under.get_base_dir() if stem else under
	var top := current_scene if path.is_empty() else current_scene.get_node_or_null(path)
	if top == null: return _stop("there is no node %s in the scene" % path)
	result["under"] = under
	for v: Dictionary in plan.views:
		await _go(v)
		var all := _count()
		var rows: Array[Dictionary] = []
		var groups := _parts(top, stem)
		if groups.is_empty(): return _stop("nothing to hide in " + (under if under else "the scene"))
		for name: String in groups:
			var some: Array = groups[name]
			_note(rows, all, name, some, "all of it", _hide.bind(some))
			if rows and rows[-1].part == name: _note(rows, all, name, some, "its shadow", _shade.bind(some))
		rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.triangles > b.triangles)
		var whole: Array[Dictionary] = []
		for s: Array in [["every shadow", _no_shadows], ["half the width and height", _half], ["smooth edges (MSAA)", _rough]]:
			var gone := _without(all, s[1])
			whole.append({"part": "(whole picture)", "what": s[0], "triangles": gone[0], "draw_calls": gone[1], "switch": s[1]})
		if times:
			# few triangles can still fill the screen, so the ones with most draw calls get a turn too
			var by_calls := rows.duplicate()
			by_calls.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.draw_calls > b.draw_calls)
			for r: Dictionary in whole + rows.slice(0, TIMED_PARTS) + by_calls.slice(0, TIMED_PARTS / 2):
				if "saves_ms" not in r: _time_without(r)
		var draw := _draw(DRAWS) if times else 0.0
		print("\n%s: %d triangles, %d draw calls%s" % [v.name, all[0], all[1], ", %.2f ms" % draw if times else ""])
		for r: Dictionary in whole + rows.slice(0, 24):
			var said: String = r.get("about", "")
			if "saves_ms" in r: said += "%7.2f ms%s" % [r.saves_ms, "" if r.saves_ms > r.give_or_take_ms else "  (too small to tell)"]
			print("  %9d triangles %5d calls  %-26s %s  %s" % [r.triangles, r.draw_calls, r.what, r.part, said])
		for r: Dictionary in whole + rows: r.erase("switch")
		result.views[v.name] = {"triangles": all[0], "draw_calls": all[1], "without": whole + rows}
		if times: result.views[v.name]["draw_ms"] = draw
		if root.get_texture().get_image().save_png(out.path_join(v.name + ".png")) != OK: return _stop("can't save pictures in " + out)
	print("\nEach line is what goes away without that part. Lines overlap, so they don't add up.")


func _note(rows: Array[Dictionary], all: Array[int], name: String, some: Array, what: String, switch: Callable) -> void:
	var gone := _without(all, switch)
	if gone[0] == 0 and gone[1] == 0: return
	rows.append({"part": name, "about": _about(some), "what": what, "triangles": gone[0], "draw_calls": gone[1], "switch": switch})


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
		if m is MeshInstance3D and m.mesh and m.mesh.resource_path: return m.mesh.resource_path.get_file().get_slice("::", 0)
	return ""


## A switch turns something off and hands back how to turn it on again. No game frame passes in between.
func _without(all: Array[int], switch: Callable) -> Array[int]:
	var back: Callable = switch.call()
	var n := _count()
	back.call()
	return [all[0] - n[0], all[1] - n[1]]


func _time_without(r: Dictionary) -> void:
	var saved: Array[float] = []
	for i in PART_ROUNDS:                                   # with and without in turns, as a warm machine gets slower
		var with := _draw(PART_DRAWS)
		var back: Callable = r["switch"].call()
		var less := _draw(PART_DRAWS)
		back.call()
		saved.append(with - less)
	r["saves_ms"] = _middle(saved)
	r["give_or_take_ms"] = (saved.max() - saved.min()) / 2.0


func _hide(some: Array) -> Callable:
	for n: Node in some: n.visible = false
	return func() -> void:
		for n: Node in some: n.visible = true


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
		for g: GeometryInstance3D in were:
			g.cast_shadow = were[g][0]
			g.layers = were[g][1]


func _no_shadows() -> Callable:
	var were: Array[Node] = root.find_children("*", "Light3D", true, false).filter(func(l: Light3D) -> bool: return l.shadow_enabled)
	for l: Light3D in were: l.shadow_enabled = false
	return func() -> void:
		for l: Light3D in were: l.shadow_enabled = true


func _half() -> Callable:
	var was := root.scaling_3d_scale
	root.scaling_3d_scale = was / 2.0
	return func() -> void: root.scaling_3d_scale = was


func _rough() -> Callable:
	var was := root.msaa_3d
	root.msaa_3d = Viewport.MSAA_DISABLED
	return func() -> void: root.msaa_3d = was
