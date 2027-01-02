class_name Background
extends Node2D
## La calle y los luchadores los dibuja Wet Pixels en 3D, detrás de la capa 2D del juego (requiere Godot 4.8).
## El escenario se genera con tools/make_wet_stage.py.
## Este nodo copia en cada fotograma la cámara, los luchadores, la lata y las 8 luces más cercanas al escenario.

const STAGE := preload("res://wet_pixels/stages/calle/stage.tscn")
const HALO := preload("res://wet_pixels/halo.png")
const PARKED := Vector2i(-300, 170) ## Donde esperan las figuras que no se usan.
const SLOTS := {"mitiko": ["mitiko"], "punk": ["punk-0", "punk-1", "punk-2", "punk-3", "punk-4"], "brute": ["bruto"]}
## Todas las luces de la calle: x, fondo, altura, color, potencia, alcance, brillo visible.
const LIGHTS := [
	[91, 134, 104, "ffa552", 2.1, 175, 0.5], [331, 134, 104, "ffa552", 2.1, 175, 0.5], [581, 134, 104, "ffa552", 2.1, 175, 0.5],
	[821, 134, 104, "ffa552", 2.1, 175, 0.5], [1021, 134, 104, "ffa552", 2.1, 175, 0.5], [1241, 134, 104, "ffa552", 2.1, 175, 0.5],
	[126, 128, 60, "4fd8ff", 1.7, 95, 0.0], [207, 128, 62, "33ff70", 1.2, 80, 0.0], [401, 128, 60, "ff48b0", 1.6, 90, 0.0],
	[570, 128, 48, "ff3038", 2.0, 110, 0.0], [679, 128, 40, "26e0ff", 1.7, 95, 0.0], [863, 128, 68, "ff48c8", 1.6, 100, 0.0],
	[1011, 128, 56, "ffb040", 1.4, 85, 0.0], [1214, 128, 40, "ff4870", 1.8, 100, 0.0],
	[258, 139, 26, "ff7a2c", 1.9, 80, 0.0, true], [712, 139, 26, "ff7a2c", 1.9, 80, 0.0, true], [1134, 139, 26, "ff7a2c", 1.9, 80, 0.0, true]] # fogatas: tiemblan

var stage: Node3D
var _used := {} ## id del luchador -> nombre de su figura
var _camera: Camera3D


func _ready() -> void:
	z_index = -10
	process_priority = 100 # después de los luchadores y la cámara
	stage = STAGE.instantiate()
	stage.process_priority = 101
	stage.defer_updates = true
	add_child(stage)
	_camera = stage.get_node("PixelCamera")
	var halo := Sprite2D.new()
	halo.texture = HALO
	halo.centered = false
	halo.material = CanvasItemMaterial.new()
	halo.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	add_child(halo)


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_2d()
	var cx := roundi(cam.get_screen_center_position().x) if cam else 160
	_camera.position.x = cx
	_lights(cx)
	var alive := {}
	var can_seen := false
	# por hijos y no por grupos: al morir, un luchador sale de su grupo pero sigue en el suelo
	for n in (get_parent().actors as Node2D).get_children():
		if n is RollingCan and not n.is_queued_for_deletion():
			can_seen = true
			stage.pose_actor("lata", n._sprite.frame * 100)
			stage.place_actor("lata", Vector2i(n.position.round()))
		var f := n as Fighter
		if f and f._sprite and not f.is_queued_for_deletion():
			alive[f.get_instance_id()] = true
			_mirror(f)
	if not can_seen:
		stage.place_actor("lata", PARKED)
	for id in _used.keys():
		if not alive.has(id):
			stage.place_actor(_used[id], PARKED, 0)
			_used.erase(id)


func _mirror(f: Fighter) -> void:
	var id := f.get_instance_id()
	if not _used.has(id):
		for slot in SLOTS.get(f.anim_set, []):
			if not slot in _used.values():
				_used[id] = slot
				break
		if not _used.has(id):
			return # sin figura libre: se queda con su sprite 2D
	f.stage_drawn = true
	var slot: String = _used[id]
	var s := f._sprite
	var cell := Vector2i(s.region_rect.position / s.region_rect.size)
	stage.pose_actor(slot, (cell.y * int(f._cfg["cols"]) + cell.x) * 100)
	stage.flip_actor(slot, s.flip_h)
	# un caído que desaparece parpadea, porque estas figuras no pueden ser transparentes
	var gone := f.state == "dead" and f.free_on_death and f.state_time > 0.5 and int(f.state_time * 14.0) % 2 == 0
	var at := Vector2i(roundi(f.position.x + s.position.x), roundi(f.position.y))
	stage.place_actor(slot, PARKED if gone else at, maxi(0, roundi(-s.position.y)))
	# el sprite 2D solo asoma para el destello del golpe y el tono rojo de la furia
	var flash := f.state == "hurt" and f.state_time < 0.06
	var fury: bool = f is Boss and f.rage and f.state != "dead"
	s.visible = flash or fury
	s.self_modulate = Color.WHITE if flash else Color(1.5, 0.3, 0.3, 0.3)


## El escenario admite 8 luces: se encienden las que más se ven, y se apagan poco a poco al salir de la pantalla.
func _lights(cx: int) -> void:
	var near := []
	for l in LIGHTS:
		var out := maxf(absf(float(l[0]) - cx) - 160.0, 0.0)
		var k := 1.0 - smoothstep(float(l[5]) * 0.25, float(l[5]) * 0.8, out)
		if k > 0.0:
			near.append([k, l])
	near.sort_custom(func(a, b): return a[0] > b[0])
	for i in 8:
		var slot := "luz-%d" % i
		if i < near.size():
			var l: Array = near[i][1]
			stage.move_light(slot, Vector2(l[0], l[1]), l[2])
			var flicker := 1.0
			if l.size() > 7:
				var t := Time.get_ticks_msec() * 0.001 + float(l[0])
				flicker = 0.85 + 0.1 * sin(t * 11.0) + 0.08 * sin(t * 23.7)
			stage.set_light(slot, Color(l[3]), l[4] * near[i][0] * flicker, l[5], l[6])
		else:
			stage.set_light(slot, Color.WHITE, 0.0, 1.0, 0.0)


## Lo que sigue en 2D (dagas, lata) conserva un tinte nocturno sencillo.
static func night_tint(_x: float) -> Color:
	return Color(0.8, 0.78, 0.9)
