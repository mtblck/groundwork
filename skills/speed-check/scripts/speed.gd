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
##    "wait": 1.0,                                     optional, seconds at each view before measuring. Smoke and fire that
##                                                     take longer to build up need more
##    "views": [{"name": "gate", "from": [0, 2, 8], "at": [0, 1, 0], "fov": 60, "extra": {}}]}    fov and extra are optional
##
## The setup script is for what only the game knows, such as skipping a title or moving the player along with the view.
## Both functions are optional, may await, and stop the run by returning false:
##     func ready(scene: Node)      func view(scene: Node, view: Dictionary)      (extra is for these to read)
## If Godot prints a SCRIPT ERROR from it, don't trust the run.
##
## 3D only. Paths have to be full ones, as --path makes the game's folder the current one. Other words after -- go to the game.
## Writes result.json and a picture of each view. Needs a window: --headless draws nothing.

const ROUNDS := 6             # times round all the views, so a slow moment doesn't land on one of them
const DRAWS := 30             # pictures drawn per round
const PLAY_SECONDS := 4.0     # of ordinary playing, per view
const SOFTWARE := ["llvmpipe", "softpipe", "swiftshader", "basic render"]     # drawing without a graphics chip

var plan: Dictionary
var out := ""
var setup: Object
var camera: Camera3D
var camera_fov := 75.0        # the game's own, for views that ask for none
var place := Transform3D.IDENTITY
var fov := 0.0
var times := true
var in_front := true
var failed := false
var finished := false


func _initialize() -> void:
	var file := ""
	var costs := false
	var under := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--views="): file = a.trim_prefix("--views=")
		elif a.begins_with("--out="): out = a.trim_prefix("--out=")
		elif a == "--no-times": times = false
		elif a == "--costs" or a.begins_with("--costs="):
			costs = true
			under = a.trim_prefix("--costs").trim_prefix("=")
		else: print("passed on to the game: ", a)
	if DisplayServer.get_name() == "headless": return stop("--headless draws nothing, run it with a window")
	if file.is_empty() or out.is_empty(): return stop("needs --views=FILE and --out=FOLDER after a bare --")
	for p: String in [file, out]:
		if not p.is_absolute_path() or p.begins_with("res://"): return stop("give the full path, not " + p)
	_read(file)
	if failed: return
	if DirAccess.make_dir_recursive_absolute(out) != OK: return stop("can't make the folder " + out)
	var old := out.path_join("result.json")
	if FileAccess.file_exists(old) and DirAccess.remove_absolute(old) != OK: return stop("can't replace " + old)

	var scene: String = plan.get("scene", ProjectSettings.get_setting("application/run/main_scene", ""))
	if change_scene_to_file(scene) != OK: return stop("can't open the scene " + scene)
	await _arrive()
	if not failed and setup and setup.has_method("ready"):
		var said: Variant = await setup.ready(current_scene)
		if said is bool and not said: return stop("the setup script's ready said no")
		await _arrive()                                     # it may have gone on to another scene
	if failed: return
	_take_camera()
	if failed: return
	RenderingServer.frame_pre_draw.connect(_hold)
	DisplayServer.window_move_to_foreground()
	_unleash()

	await process_frame
	var picture := root.get_texture().get_image()           # the texture itself gives a wrong size when the game stretches its window
	var result := {"kind": "costs" if costs else "speed", "godot": Engine.get_version_info().string,
		"renderer": RenderingServer.get_current_rendering_method(), "graphics": RenderingServer.get_video_adapter_name(),
		"processor": OS.get_processor_name(), "system": OS.get_name(), "debug_build": OS.is_debug_build(),
		"size": [picture.get_width(), picture.get_height()], "scene": scene, "views": {}}
	result["software"] = SOFTWARE.any(func(word: String) -> bool: return result.graphics.to_lower().contains(word))
	print("%s, %s, %d x %d" % [result.graphics, result.renderer, result.size[0], result.size[1]])
	if result.software and times: print("There is no graphics chip here, so the times mean nothing. The counts do. Add --no-times.")
	if costs: await load(get_script().resource_path.get_base_dir().path_join("costs.gd")).new(self).run(result, under)
	else: await _speed(result)
	if failed: return
	var f := FileAccess.open(out.path_join("result.json"), FileAccess.WRITE)
	if f == null: return stop("can't write in " + out)
	f.store_string(JSON.stringify(result, "  ", false))
	f.close()
	print("wrote ", out.path_join("result.json"))
	finished = true
	quit()


func _finalize() -> void:
	if not finished: stop("the game ended before the run did, so there is no result")


func stop(why: String) -> void:
	if not failed: printerr("speed.gd: ", why)
	failed = true
	quit(1)


# --- the views file ---

func _read(file: String) -> void:
	var said: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	if said is not Dictionary: return stop("can't read %s as JSON" % file)
	plan = said
	for k: String in plan:
		if k not in ["scene", "setup", "wait", "views"]: return stop("unknown word in the views file: " + k)
	for k: String in ["scene", "setup"]:
		if plan.has(k) and plan[k] is not String: return stop(k + " in the views file has to be a path")
	if not _number(plan.get("wait", 1.0)): return stop("wait in the views file has to be a number of seconds")
	if plan.get("views") is not Array or plan.views.is_empty(): return stop("the views file lists no views")
	var names := {}
	for v: Variant in plan.views:
		if v is not Dictionary or v.get("name") is not String or not _three(v.get("from")) or not _three(v.get("at")):
			return stop("each view needs a name, and three numbers each for from and at")
		if v.name.is_empty() or v.name != v.name.validate_filename() or v.name in names: return stop("a view's name is used twice or can't be a file name: " + v.name)
		if _spot(v.from).is_equal_approx(_spot(v.at)): return stop("from and at are the same spot in " + v.name)
		for k: String in v:
			if k not in ["name", "from", "at", "fov", "extra"]: return stop("unknown word in the view %s: %s" % [v.name, k])
		if v.has("fov") and not (_number(v.fov) and v.fov >= 1 and v.fov < 180): return stop("fov has to be a number of degrees in " + v.name)
		names[v.name] = true
	if plan.has("setup"):
		var s: Variant = load(plan.setup)
		if s is not GDScript or not s.can_instantiate(): return stop("can't load the setup script " + str(plan.setup))
		setup = s.new()
		if setup == null: return stop("the setup script can't start; its _init has to do without arguments")


func _number(n: Variant) -> bool:
	return n is float or n is int


func _three(a: Variant) -> bool:
	return a is Array and a.size() == 3 and a.all(_number)


func _spot(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


# --- getting there ---

## Waits until there is a scene and it has settled.
func _arrive() -> void:
	var until := Time.get_ticks_msec() + 10000
	await process_frame
	while current_scene == null:
		if Time.get_ticks_msec() > until: return stop("the scene closed itself. Name the one it leads to as scene in the views file")
		await process_frame
	await _wait(1.0)


## Lets the game run a moment. Smoke and sparks made by the graphics chip only move on in frames that are drawn,
## so frames are skipped only when there is nothing to do but count.
func _wait(seconds: float) -> void:
	RenderingServer.render_loop_enabled = times
	var until := Time.get_ticks_msec() + int(seconds * 1000)
	while Time.get_ticks_msec() < until: await process_frame
	RenderingServer.render_loop_enabled = true
	for i in 3: await process_frame


## The game's own camera is the one that moves, so whatever hangs on it (a pen line, a fog sheet) comes along.
func _take_camera() -> void:
	camera = root.get_camera_3d()
	if camera == null:
		for sub: Node in root.find_children("*", "SubViewport", true, false):
			if sub.get_camera_3d(): return stop("no camera but the one in a SubViewport (%s), which this tool can't steer" % sub.get_path())
		camera = Camera3D.new()
		root.add_child(camera)
	camera_fov = camera.fov
	camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF


## Done just before each picture, after the game's own camera code has had its say.
func _hold() -> void:
	if failed: return
	if not is_instance_valid(camera) or not camera.is_inside_tree():
		if root.get_camera_3d() == null: return              # between two cameras, as when a level starts over
		_take_camera()
	if not camera.current: camera.make_current()
	camera.fov = fov if fov > 0.0 else camera_fov
	camera.global_transform = place
	_settle_below(camera)


func _settle_below(n: Node) -> void:
	if n is Node3D: n.force_update_transform()
	for c in n.get_children(): _settle_below(c)


func go(v: Dictionary) -> void:
	var way := _spot(v.at) - _spot(v.from)
	var up := Vector3.FORWARD if absf(way.normalized().y) > 0.999 else Vector3.UP
	place = Transform3D(Basis.looking_at(way, up), _spot(v.from))
	fov = v.get("fov", 0.0)
	if setup and setup.has_method("view"):
		var said: Variant = await setup.view(current_scene, v)
		if said is bool and not said: return stop("the setup script said no to " + v.name)
	await _wait(plan.get("wait", 1.0))
	if current_scene == null: return stop("the scene closed itself at " + v.name)
	if not is_instance_valid(camera) or not camera.is_inside_tree(): stop("the game's camera went away at " + v.name)


## Where a view was, so that two different places are never compared.
func about_view(v: Dictionary) -> Dictionary:
	return {"from": v.from, "at": v.at, "fov": v.get("fov", 0.0)}


## A game that loads its settings turns these back on.
func _unleash() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0


# --- measuring ---

## Milliseconds for one picture. The graphics chip works behind the program's back, and reading the picture waits for it.
func draw(n: int) -> float:
	for i in 2: RenderingServer.force_draw(false)
	root.get_texture().get_image()
	var t := Time.get_ticks_usec()
	for i in n: RenderingServer.force_draw(false)
	root.get_texture().get_image()
	return (Time.get_ticks_usec() - t) / 1000.0 / n


## Triangles and draw calls. Lamps keep their shadows from one picture to the next and draw them again only after a change,
## so the first picture after one counts too much. The price: a lamp's shadow of something that moves isn't in the count.
func count() -> Array[int]:
	for i in 2: RenderingServer.force_draw(false)
	return [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]


func save_picture(v: Dictionary) -> void:
	if root.get_texture().get_image().save_png(out.path_join(v.name + ".png")) != OK: stop("can't save pictures in " + out)


func middle(a: Array) -> float:
	var s := a.duplicate()
	s.sort()
	return (s[(s.size() - 1) / 2] + s[s.size() / 2]) / 2.0


func _speed(result: Dictionary) -> void:
	for turn in (ROUNDS if times else 1):
		for v: Dictionary in plan.views:
			await go(v)
			if failed: return
			var r: Dictionary = result.views.get_or_add(v.name, about_view(v))
			if times: r.get_or_add("draw_ms", []).append(draw(DRAWS))
			if turn: continue
			var n := count()
			r.triangles = n[0]
			r.draw_calls = n[1]
			save_picture(v)
	if times:
		for v: Dictionary in plan.views:
			await go(v)
			if failed: return
			await _play(result.views[v.name])
		result["in_front"] = in_front
	for k: String in result.views:
		var r: Dictionary = result.views[k]
		var line := "%-24s %9d triangles %6d draw calls" % [k, r.triangles, r.draw_calls]
		if times: line += "   drawing %6.2f ms   playing %6.2f ms, slowest 1%% %6.2f, worst %6.2f" % [middle(r.draw_ms), r.play_ms, r.play_slow_ms, r.play_worst_ms]
		print(line)
	if times and not in_front: print("The window was not in front the whole time, so the playing times don't count. The drawing times do.")


## Ordinary frames, with the game running: scripts, physics and all.
func _play(r: Dictionary) -> void:
	_unleash()
	for i in 3: await process_frame
	var ms: Array[float] = []
	var began := Time.get_ticks_usec()
	var last := began
	while last - began < PLAY_SECONDS * 1e6 or ms.size() < 100:
		await process_frame
		var now := Time.get_ticks_usec()
		ms.append((now - last) / 1000.0)
		last = now
		if not DisplayServer.window_is_focused(): in_front = false
	ms.sort()
	r["play_ms"] = middle(ms)
	r["play_slow_ms"] = ms[int(ceil(ms.size() * 0.99)) - 1]
	r["play_worst_ms"] = ms[-1]
