extends Node2D
## Menú de inicio: portada a pantalla completa (portada.png), logotipo metalero con destellos y rayos, y botón START con rayos.
## Arte generado por tools/make_menu_art.py -> assets/ui/. Empieza la misión 1 (calle Tajo): scenes/main.tscn.

const MAIN_SCENE := "res://scenes/main.tscn"
const PORTRAIT := preload("res://assets/ui/portada.png")
const TITLE := preload("res://assets/ui/logo.png")
const TITLE_GLOW := preload("res://assets/ui/logo_brillo.png")
const TITLE_POS := Vector2(154, 6)
## Interior de las dos lentes de la portada: [y, x inicial, x final] de cada fila.
const LENSES := [
	[[99, 75, 81], [100, 72, 82], [101, 71, 82], [102, 70, 83], [103, 70, 83], [104, 70, 83], [105, 70, 83], [106, 70, 83], [107, 71, 82], [108, 72, 81], [109, 73, 79]],
	[[98, 92, 101], [99, 91, 101], [100, 92, 101], [101, 92, 101], [102, 92, 101], [103, 92, 101], [104, 92, 101], [105, 93, 101], [106, 94, 100]],
]
const LENS_EVERY := 4.5 ## cada cuántos segundos brillan las gafas.
const LENS_TIME := 0.7 ## lo que dura el brillo.
const GLINT_EVERY := 3.2 ## cada cuántos segundos cruza el destello por las letras.
const BUTTON := preload("res://assets/ui/button.png")
const BTN_POS := Vector2(175, 182)
const BTN_SIZE := Vector2(144, 40)
const FADE_OUT := 1.0 ## segundos en fundirse a negro tras pulsar START.
const BLACK_HOLD := 1.0 ## segundos que se queda en negro antes de abrir la calle Tajo.

var _fx: Node2D
var _button: Sprite2D
var _title: Sprite2D
var _glow: Sprite2D ## resplandor rojo detrás del logotipo: late como una hoguera.
var _glint: ShaderMaterial
var _title_arcs: Array = [] ## rayos pequeños que saltan entre las letras.
var _embers: Array = [] ## chispas que suben: [posición, velocidad, vida, vida total].
var _t := 0.0
var _flash := 0.0 ## 0..1: destello blanco de pantalla.
var _bolt_timer := 1.2
var _big_bolt: PackedVector2Array = PackedVector2Array()
var _big_bolt_t := 0.0
var _arcs: Array = [] ## arcos pequeños alrededor del botón (se regeneran a menudo).
var _arc_timer := 0.0
var _starting := false
var _start_t := 0.0
var _fade: ColorRect
var _music: AudioStreamPlayer


func _ready() -> void:
	var portrait := Sprite2D.new()
	portrait.texture = PORTRAIT
	portrait.centered = false
	add_child(portrait)

	_glow = Sprite2D.new()
	_glow.texture = TITLE_GLOW
	_glow.centered = false
	_glow.position = TITLE_POS - (TITLE_GLOW.get_size() - TITLE.get_size()) / 2.0
	add_child(_glow)

	_title = Sprite2D.new()
	_title.texture = TITLE
	_title.centered = false
	_title.position = TITLE_POS
	# destello en diagonal que recorre las letras, a píxel entero; solo aclara lo que ya es claro
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform float pos = -1.0;
void fragment() {
	vec2 px = floor(UV / TEXTURE_PIXEL_SIZE);
	float d = abs(px.x + px.y * 0.5 - pos);
	float k = d < 3.0 ? 0.9 : (d < 7.0 ? 0.4 : 0.0);
	float lum = max(COLOR.r, max(COLOR.g, COLOR.b));
	COLOR.rgb += vec3(k) * step(0.3, lum);
}"""
	_glint = ShaderMaterial.new()
	_glint.shader = sh
	_title.material = _glint
	add_child(_title)

	_button = Sprite2D.new()
	_button.texture = BUTTON
	_button.hframes = 2
	_button.centered = false
	_button.position = BTN_POS
	add_child(_button)

	_fx = Node2D.new()
	_fx.draw.connect(_draw_fx)
	add_child(_fx)

	_music = Music.play(self, Music.MENU, -6.0, 1.5)

	var layer := CanvasLayer.new()
	layer.layer = 50
	add_child(layer)
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.size = Vector2(320, 224)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_fade)


func _bolt(from: Vector2, to: Vector2, segments: int, jitter: float) -> PackedVector2Array:
	var pts := PackedVector2Array([from])
	var dir := to - from
	var perp := Vector2(-dir.y, dir.x).normalized()
	for i in range(1, segments):
		var p := from + dir * (float(i) / float(segments))
		pts.append((p + perp * randf_range(-jitter, jitter)).round())
	pts.append(to)
	return pts


func _process(delta: float) -> void:
	_t += delta
	_flash = maxf(0.0, _flash - delta * 3.0)
	_big_bolt_t = maxf(0.0, _big_bolt_t - delta)

	if not _starting:
		_bolt_timer -= delta
		if _bolt_timer <= 0.0:
			_bolt_timer = randf_range(1.8, 3.6)
			var x := randf_range(180.0, 300.0)
			_big_bolt = _bolt(Vector2(x, -2), Vector2(randf_range(215.0, 265.0), BTN_POS.y - 2.0), 9, 12.0)
			_big_bolt_t = 0.22
			_flash = 0.45
		var hover := Rect2(BTN_POS, BTN_SIZE).has_point(get_local_mouse_position())
		_button.frame = 1 if (hover or int(_t * 2.5) % 2 == 0) else 0
		if Input.is_action_just_pressed("ui_accept") or Input.is_action_just_pressed("attack"):
			_start()
	else:
		_start_t += delta
		_button.frame = int(_start_t * 20.0) % 2 if _start_t < 0.5 else 1
		_fade.color.a = clampf(_start_t / FADE_OUT, 0.0, 1.0) # fundido a negro
		if _start_t > FADE_OUT + BLACK_HOLD:
			get_tree().change_scene_to_file(MAIN_SCENE)
			return

	_arc_timer -= delta
	if _arc_timer <= 0.0:
		_arc_timer = 0.06
		_arcs.clear()
		_title_arcs.clear()
		if randf() < (0.95 if _big_bolt_t > 0.0 else 0.4):
			var ta := TITLE_POS + Vector2(randf_range(8.0, 130.0), randf_range(10.0, 112.0))
			_title_arcs.append(_bolt(ta, ta + Vector2(randf_range(18.0, 46.0), randf_range(-16.0, 16.0)), 6, 5.0))
		var c := BTN_POS + BTN_SIZE / 2.0
		for i in 3:
			var ang := randf() * TAU
			var a := c + Vector2(cos(ang) * BTN_SIZE.x * 0.55, sin(ang) * BTN_SIZE.y * 0.7)
			var b := a + Vector2(randf_range(-20.0, 20.0), randf_range(-16.0, 16.0))
			_arcs.append(_bolt(a, b, 4, 4.0))
	_glint.set_shader_parameter("pos", fmod(_t, GLINT_EVERY) / 0.9 * 240.0 - 10.0)
	var beat := 0.75 + 0.2 * sin(_t * 3.0) + 0.08 * sin(_t * 17.0)
	_glow.modulate = Color(1.3, 1.3, 1.6, 1.0) if _big_bolt_t > 0.1 else Color(1, 1, 1, beat)
	_update_embers(delta)
	_title.modulate = Color(1.6, 1.6, 1.8) if (_big_bolt_t > 0.1 or _flash > 0.35) else Color.WHITE
	queue_redraw()
	_fx.queue_redraw()


## Chispas de la hoguera: suben desde la cruz y desde abajo, se balancean y se apagan.
func _update_embers(delta: float) -> void:
	if _embers.size() < 26 and randf() < 0.35:
		var life := randf_range(1.2, 3.0)
		_embers.append([Vector2(randf_range(0.0, 320.0), randf_range(110.0, 224.0)), Vector2(randf_range(-6.0, 10.0), randf_range(-48.0, -22.0)), life, life])
	for e in _embers:
		e[0] += (e[1] + Vector2(sin(_t * 4.0 + e[3] * 9.0) * 8.0, 0.0)) * delta
		e[2] -= delta
	_embers = _embers.filter(func(e: Array) -> bool: return e[2] > 0.0)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if Rect2(BTN_POS, BTN_SIZE).has_point(get_local_mouse_position()):
			_start()


func _start() -> void:
	if _starting:
		return
	_starting = true
	_start_t = 0.0
	Music.fade_out(self, _music, FADE_OUT + 0.5)
	Sfx.play("thunder", 0.0, 1.0, 0.0) # el rayo retumba al pulsar START
	_flash = 1.0
	var c := BTN_POS + BTN_SIZE / 2.0
	_big_bolt = _bolt(Vector2(c.x, -2), c, 10, 14.0)
	_big_bolt_t = 0.5


func _draw() -> void:
	# Fondo: degradado nocturno violeta-azul por bandas, con nubes de tormenta sencillas.
	for y in range(0, 224, 4):
		var t := float(y) / 224.0
		draw_rect(Rect2(0, y, 320, 4), Color(0.06 + 0.12 * t, 0.04 + 0.05 * t, 0.16 + 0.12 * t))


func _draw_bolt(pts: PackedVector2Array, glow: Color, core: Color) -> void:
	if pts.size() < 2:
		return
	_fx.draw_polyline(pts, glow, 3.0)
	_fx.draw_polyline(pts, core, 1.0)


## Brillo de las gafas: una banda de luz cruza las dos lentes a la vez y acaba en un destello en cruz.
func _draw_lens_glint() -> void:
	var k := (fmod(_t, LENS_EVERY) - (LENS_EVERY - LENS_TIME - 1.5)) / LENS_TIME
	if k < 0.0 or k > 1.0:
		return
	for lens: Array in LENSES:
		var x0: int = lens[3][1]
		var w: int = lens[3][2] - x0
		var mid := x0 - 4 + int(minf(k / 0.6, 1.0) * (w + 16))
		for row: Array in lens:
			var c: int = mid - (row[0] - lens[0][0])
			var a := maxi(row[1], c - 3)
			var b := mini(row[2], c + 2)
			if b >= a:
				_fx.draw_rect(Rect2(a, row[0], b - a + 1, 1), Color.WHITE)
		if k > 0.35:
			var r := int(round(7.0 * sin((k - 0.35) / 0.65 * PI))) # crece y se apaga
			var o := Vector2(lens[2][2] - 2, lens[2][0])
			_fx.draw_rect(Rect2(o.x - r, o.y, r * 2 + 1, 1), Color.WHITE)
			_fx.draw_rect(Rect2(o.x, o.y - r, 1, r * 2 + 1), Color.WHITE)
			var h := r / 3
			for dy in range(-h, h + 1): # centro en rombo
				var hw := h - absi(dy)
				_fx.draw_rect(Rect2(o.x - hw, o.y + dy, hw * 2 + 1, 1), Color.WHITE)


func _draw_fx() -> void:
	_draw_lens_glint()
	var glow := Color(0.45, 0.65, 1.0, 0.45)
	var core := Color(0.95, 0.98, 1.0)
	for e in _embers:
		var k: float = e[2] / e[3]
		var col := Color("fcc12f") if k > 0.6 else (Color("fb7d1e") if k > 0.3 else Color("be2b1b"))
		_fx.draw_rect(Rect2((e[0] as Vector2).round(), Vector2.ONE * (2.0 if e[3] > 2.3 and k > 0.5 else 1.0)), col)
	for a in _title_arcs:
		_draw_bolt(a, Color(0.5, 0.7, 1.0, 0.4), core)
	for a in _arcs:
		_draw_bolt(a, Color(0.5, 0.7, 1.0, 0.35), core)
	if _big_bolt_t > 0.0:
		_draw_bolt(_big_bolt, glow, core)
		# ramal secundario
		if _big_bolt.size() > 4:
			var o := _big_bolt[3]
			_draw_bolt(_bolt(o, o + Vector2(-26, 34), 4, 5.0), Color(0.45, 0.65, 1.0, 0.3), core)
	if _flash > 0.0:
		_fx.draw_rect(Rect2(0, 0, 320, 224), Color(0.8, 0.88, 1.0, _flash * 0.35))
