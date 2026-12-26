shader_type canvas_item;
render_mode unshaded;
// Settings screen, square ColorRect. "Move the slider until the left bell is barely visible, and the right bell is not."
// `gamma_value` is the same number that the game applies (Environment adjustment or your own curve).
uniform float gamma_value : hint_range(0.5, 2.0) = 1.0;
uniform float level_hidden : hint_range(0.0, 0.1) = 0.004;
uniform float level_barely : hint_range(0.0, 0.1) = 0.016;
uniform float level_clear : hint_range(0.0, 0.5) = 0.065;

float bell(vec2 p) {
	// p: y down, about -0.5 .. 0.5
	float y = clamp((p.y + 0.36) / 0.62, 0.0, 1.0);
	float w = mix(0.05, 0.155, smoothstep(0.0, 0.25, y)) + 0.17 * pow(y, 5.0);
	float body = max(abs(p.x) - w, abs(p.y + 0.05) - 0.31);
	float clap = length(p - vec2(0.0, 0.32)) - 0.045;
	float ring = abs(length(p - vec2(0.0, -0.41)) - 0.045) - 0.014;
	return min(body, min(clap, ring));
}

void fragment() {
	vec2 uv = UV * vec2(3.0, 1.0);
	float i = floor(uv.x);
	vec2 p = vec2(fract(uv.x) - 0.5, UV.y - 0.5);
	float aspect = fwidth(UV.y) > 0.0 ? fwidth(uv.x) / fwidth(UV.y) : 1.0;
	p.x /= max(aspect, 0.001);
	float d = bell(p);
	float aa = max(fwidth(d), 0.001);
	float level = i < 0.5 ? level_barely : (i < 1.5 ? level_clear : level_hidden);
	float m = 1.0 - smoothstep(-aa, aa, d);
	COLOR = vec4(vec3(pow(level * m, 1.0 / max(gamma_value, 0.01))), 1.0);
}
