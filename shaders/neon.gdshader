shader_type canvas_item;
render_mode blend_add;
// Capa de luz de los neones: respiran un poco; el cartel de BAR falla de vez en cuando.

float azar(float n) { return fract(sin(n * 91.345) * 47453.5453); }

void fragment() {
	vec2 cell = floor(UV / TEXTURE_PIXEL_SIZE);
	float k = 0.94 + 0.06 * sin(TIME * 3.0 + floor(cell.x / 160.0) * 1.7);
	float tick = floor(TIME * 14.0);
	bool bad = fract(TIME / 5.3) > 0.86;
	float d = abs(cell.x - 401.0);
	if (bad && d < 46.0 && azar(tick) > 0.45) { k *= mix(0.25, 1.0, smoothstep(14.0, 46.0, d)); }
	COLOR = vec4(texture(TEXTURE, UV).rgb * k, 1.0);
}
