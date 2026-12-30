extends Node3D
var yard := Node.new()
func ball(name_: String, at: Vector3, segs: int, cast: int) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radial_segments = segs
	s.rings = segs / 2
	m.mesh = s
	m.name = name_
	m.position = at
	m.cast_shadow = cast
	return m
func _ready() -> void:
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var lamp := OmniLight3D.new()                           # its shadow is only drawn again after a change
	lamp.name = "Lamp"
	lamp.position = Vector3(0, 0, 90)
	lamp.shadow_enabled = true
	add_child(lamp)
	add_child(ball("ByLamp", Vector3(0, 0, 92), 16, 1))
	add_child(ball("ByLampToo", Vector3(2, 0, 90), 32, 1))
	Engine.max_fps = 30                                     # as a game's saved settings might
	var cam := Camera3D.new()
	cam.name = "Eye"
	add_child(cam)
	yard.name = "Yard"
	add_child(yard)
	yard.add_child(ball("Heavy", Vector3(-1, 0, 0), 128, 1))
	yard.add_child(ball("NoShadow", Vector3(1, 0, 0), 64, 0))
	yard.add_child(ball("OnlyShadow", Vector3(0, 1.5, 0), 32, 3))
	yard.add_child(ball("Behind", Vector3(0, 0, 30), 128, 0))
	add_child(ball("Pebble1", Vector3(-2.5, 0, 0), 16, 0))
	add_child(ball("Pebble2", Vector3(2.5, 0, 0), 16, 0))
	var tag := MeshInstance3D.new()
	tag.name = "OnCamera"
	tag.mesh = QuadMesh.new()
	tag.mesh.size = Vector2(.2, .2)
	tag.position = Vector3(0, 0, -1)
	tag.cast_shadow = 0
	cam.add_child(tag)


## The tool has to win against this.
func _process(_d: float) -> void:
	$Eye.position = Vector3(0, 0, 50)
