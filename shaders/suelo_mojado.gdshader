shader_type canvas_item;
render_mode blend_add;
// Reflejo de la fachada en el suelo mojado: ondas por filas de 1 px, más amplias cerca de la cámara.
uniform sampler2D agua : filter_nearest;
uniform float fuerza = 0.85;

float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void fragment() {
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 cell = floor(UV * size);
	float near = cell.y / size.y;
	float wave = sin(cell.y * 0.9 + TIME * 2.1) * (0.4 + 1.3 * near) + sin(cell.y * 0.37 - TIME * 1.3) * (0.3 + 1.1 * near);
	vec2 at = (cell + vec2(floor(wave + 0.5), 0.0) + 0.5) / size;
	vec3 light = texture(TEXTURE, at).rgb;
	float wet = texture(agua, (cell + 0.5) / size).r;
	// destellos: píxeles sueltos que se encienden donde el reflejo ya es claro
	float lum = max(light.r, max(light.g, light.b));
	float glint = step(0.992, azar(cell + floor(TIME * 5.0))) * smoothstep(0.35, 0.8, lum) * wet;
	COLOR = vec4(light * wet * fuerza + glint * 0.5, 1.0);
}
