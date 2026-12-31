class_name Background
extends Node2D
## Fondo del nivel: calle andaluza en una noche de lluvia, con neones y suelo mojado (1280x224).
## Las capas las genera tools/make_rain_night.py. 1 píxel del fondo = 1 píxel del juego, igual que los personajes.

const STREET := preload("res://assets/backgrounds/calle_lluvia.png")
const NEON := preload("res://assets/backgrounds/calle_lluvia_neon.png")
const REFLECTION := preload("res://assets/backgrounds/calle_lluvia_reflejo.png")
const WATER := preload("res://assets/backgrounds/calle_lluvia_agua.png")
const GROUND_Y := 118.0 ## Donde la fachada toca el suelo: el reflejo empieza aquí.

## x de las farolas encendidas (misma lista que LAMPS en tools/make_rain_night.py).
const LAMPS := [90, 330, 580, 820, 1020, 1240]
const NIGHT := Color(0.52, 0.56, 0.82) ## Tinte de los luchadores lejos de las farolas.
const LAMP_LIGHT := Color(1.0, 0.92, 0.75) ## Tinte bajo la luz de una farola.
const LAMP_RADIUS := 130.0
## Neones que tiñen a los luchadores al pasar por delante: x -> color.
const NEONS := {126: Color(0.55, 0.7, 1.0), 207: Color(0.5, 1.0, 0.7), 401: Color(0.9, 0.6, 1.0),
	678: Color(0.45, 0.9, 1.0), 863: Color(1.0, 0.55, 0.9), 1214: Color(1.0, 0.5, 0.6)}
const NEON_RADIUS := 60.0


func _ready() -> void:
	z_index = -10
	_layer(STREET, 0.0, null)
	var neon := ShaderMaterial.new()
	neon.shader = preload("res://shaders/neon.gdshader")
	_layer(NEON, 0.0, neon)
	var wet := ShaderMaterial.new()
	wet.shader = preload("res://shaders/suelo_mojado.gdshader")
	wet.set_shader_parameter("agua", WATER)
	_layer(REFLECTION, GROUND_Y, wet)
	add_child(FighterReflections.new())
	add_child(Rain.new(46, 0.16, 4.0, true))
	var front := Rain.new(34, 0.34, 8.0, false)
	front.z_as_relative = false
	front.z_index = 50 # por delante de los luchadores; el HUD va en su propia capa
	add_child(front)


func _layer(tex: Texture2D, y: float, mat: Material) -> void:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.position.y = y
	s.material = mat
	add_child(s)


## Color con el que se dibuja un luchador situado en x: oscuro de noche, más claro cerca de una farola
## y teñido por el neón que tenga delante.
static func night_tint(x: float) -> Color:
	var nearest := LAMP_RADIUS
	for lamp in LAMPS:
		nearest = minf(nearest, absf(x - float(lamp)))
	var k := 1.0 - nearest / LAMP_RADIUS
	var tint := NIGHT.lerp(LAMP_LIGHT, k * k)
	for nx in NEONS:
		var n := 1.0 - absf(x - float(nx)) / NEON_RADIUS
		if n > 0.0:
			tint = tint.lerp(NEONS[nx], n * 0.5)
	return tint


## Reflejo de cada luchador en el suelo: su fotograma actual boca abajo, por franjas que ondulan.
class FighterReflections extends Node2D:
	const SLICE := 2.0
	var t := 0.0

	func _process(delta: float) -> void:
		t += delta
		queue_redraw()

	func _draw() -> void:
		for group in ["players", "enemies"]:
			for n in get_tree().get_nodes_in_group(group):
				var f := n as Fighter
				if f != null and f._sprite != null and f.state != "dead" and f.state != "down":
					_reflect(f)

	func _reflect(f: Fighter) -> void:
		var r: Rect2 = f._sprite.region_rect
		var feet: Vector2 = f._feet
		var flip := -1.0 if f._sprite.flip_h else 1.0
		var base := f.position + Vector2(f._sprite.position.x, f.z + 1.0).round()
		var d := 0.0
		while d < feet.y:
			var a := 0.42 * (1.0 - d / feet.y * 0.75)
			var wave := roundf(sin(d * 0.55 + t * 3.0) * (0.4 + d * 0.02))
			var c := f.modulate * Color(0.75, 0.8, 1.0, a)
			# flip_h voltea dentro del fotograma, no alrededor de los pies: se imita igual
			var left := -feet.x if flip > 0.0 else -feet.x + r.size.x
			draw_set_transform(Vector2(base.x + left + wave, base.y + d), 0.0, Vector2(flip, 1.0))
			draw_texture_rect_region(f._sprite.texture, Rect2(0, 0, r.size.x, SLICE),
					Rect2(r.position + Vector2(0, feet.y - d - SLICE + 1.0), Vector2(r.size.x, SLICE)), c)
			d += SLICE
		draw_set_transform(Vector2.ZERO)


## Lluvia alrededor de la cámara. La capa del fondo añade además las salpicaduras en el suelo.
class Rain extends Node2D:
	const VIEW := Vector2(320, 224)
	var count: int
	var alpha: float
	var length: float
	var splashes: bool
	var t := 0.0

	func _init(n := 40, a := 0.3, l := 6.0, s := false) -> void:
		count = n
		alpha = a
		length = l
		splashes = s

	func _process(delta: float) -> void:
		t += delta
		queue_redraw()

	static func _hash(n: float) -> float:
		return fposmod(sin(n * 127.1) * 43758.5453, 1.0)

	func _draw() -> void:
		var cam := get_viewport().get_camera_2d()
		var origin := (cam.get_screen_center_position() - VIEW / 2.0).round() if cam else Vector2.ZERO
		var speed := 190.0 + length * 22.0
		for i in count:
			var h := _hash(i + length)
			var run := t * speed * (0.85 + 0.3 * h) + h * 977.0
			var lap := floorf(run / (VIEW.y + 20.0))
			var y := fposmod(run, VIEW.y + 20.0) - 10.0
			# x fija en el mundo: al mover la cámara, la lluvia no se arrastra con ella
			var x := fposmod(_hash(i * 3.7 + lap) * VIEW.x - origin.x - y * 0.12, VIEW.x)
			var p := (origin + Vector2(x, y)).round()
			draw_rect(Rect2(p, Vector2(1, length)), Color(0.72, 0.8, 1.0, alpha))
			draw_rect(Rect2(p + Vector2(-1, length), Vector2(1, length * 0.5)), Color(0.85, 0.9, 1.0, alpha * 1.3))
		if splashes:
			for i in 26:
				var life := t * 2.6 + _hash(i * 1.9) * 9.0
				var lap := floorf(life)
				var k := life - lap
				var depth := _hash(i * 5.3 + lap)
				var p := Vector2(origin.x + fposmod(_hash(i * 7.1 + lap) * VIEW.x - origin.x, VIEW.x), 122.0 + depth * 100.0).round()
				var c := Color(0.75, 0.85, 1.0, 0.5 * (1.0 - k))
				if k < 0.3:
					draw_rect(Rect2(p + Vector2(0, -2), Vector2(1, 2)), c)
				else:
					var w := 1.0 + floorf(k * (2.0 + depth * 3.0))
					draw_rect(Rect2(p + Vector2(-w, 0), Vector2(1, 1)), c)
					draw_rect(Rect2(p + Vector2(w, 0), Vector2(1, 1)), c)
					draw_rect(Rect2(p + Vector2(1.0 - w, 1), Vector2(maxf(w * 2.0 - 1.0, 1.0), 1)), c * Color(1, 1, 1, 0.6))
