shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Candle flame on crossed quads. UV 0..1, V = 0 at the tip and 1 at the wick. Works on plain quads too (set billboard).
#include "res://shaders/include/common.gdshaderinc"
#include "res://shaders/include/flicker.gdshaderinc"

global uniform float reduce_flashing;

uniform sampler2D tex_ramp : source_color, filter_linear, repeat_disable;
uniform float energy : hint_range(0.0, 20.0) = 3.2;
uniform float life : hint_range(0.0, 1.0) = 1.0; // 1 burning, 0 out (shrinks towards the wick)
uniform vec2 draft = vec2(0.0); // lean in local x/z, metres at the tip
uniform float wobble : hint_range(0.0, 2.0) = 1.0;
uniform float width : hint_range(0.1, 1.0) = 0.62;
uniform bool billboard = false;

varying float v_seed;
varying float v_flick;

void vertex() {
	v_seed = hash31(floor(MODEL_MATRIX[3].xyz * 40.0) + 0.5);
	v_flick = flame_flicker(TIME, v_seed * 10.0, reduce_flashing);
	float h = 1.0 - UV.y;
	float t = TIME * 1.6 + v_seed * 40.0;
	float s = length(MODEL_MATRIX[1].xyz);
	vec2 sway = vec2(sin(t * 1.3) + 0.5 * sin(t * 3.1 + 1.0), cos(t * 1.1 + 2.0) + 0.5 * sin(t * 2.7)) * 0.0022 * wobble * mix(1.0, 0.4, reduce_flashing);
	VERTEX.xz += (sway / max(s, 0.001) + draft) * h * h;
	if (billboard) {
		vec3 up = normalize(MODEL_MATRIX[1].xyz);
		vec3 to_cam = CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz;
		vec3 right = normalize(cross(up, to_cam));
		mat4 m = mat4(vec4(right * s, 0.0), vec4(up * s, 0.0), vec4(normalize(cross(right, up)) * s, 0.0), MODEL_MATRIX[3]);
		MODELVIEW_MATRIX = VIEW_MATRIX * m;
	}
}

void fragment() {
	float h = 1.0 - UV.y; // 0 wick, 1 tip
	float size = life * mix(0.82, 1.0, v_flick);
	float hh = h / max(size, 0.02);
	float t = TIME * mix(1.0, 0.45, reduce_flashing);
	float n = vnoise3(vec3(UV.x * 3.0, h * 3.2 - t * 2.4, v_seed * 50.0)) - 0.5;
	float n2 = vnoise3(vec3(UV.x * 7.0, h * 8.0 - t * 4.6, v_seed * 90.0)) - 0.5;
	float x = (UV.x - 0.5) * 2.0 + (n * 0.34 + n2 * 0.10) * hh * hh * wobble;
	// teardrop: rounded at the wick, long fine tip
	float prof = pow(clamp(hh * 5.5, 0.0, 1.0), 0.55) * pow(clamp(1.0 - hh, 0.0, 1.0), 0.80) * width * 1.12;
	float e = 1.0 - abs(x) / max(prof, 0.001);
	float body = smoothstep(0.0, 0.55, e) * step(hh, 1.0);
	// the darker cone right above the wick
	float cone = exp(-pow(abs(x) / 0.20, 2.0) - pow((hh - 0.12) / 0.10, 2.0));
	float temp = body * mix(1.0, 0.72, smoothstep(0.45, 1.0, hh)) * (1.0 - 0.55 * cone);
	vec4 c = texture(tex_ramp, vec2(clamp(temp, 0.01, 0.99), clamp(1.0 - hh, 0.01, 0.99)));
	// soft halo so that the edge never looks cut
	float halo = exp(-pow(length(vec2(x * 0.9, (hh - 0.38) * 1.25)), 2.0) * 5.0) * 0.05;
	halo *= smoothstep(1.0, 0.75, abs(UV.x - 0.5) * 2.0) * smoothstep(0.0, 0.12, h) * smoothstep(1.0, 0.85, h);
	// crossed quads: hide a quad that is seen edge-on
	float face = billboard ? 1.0 : smoothstep(0.05, 0.55, abs(dot(normalize(NORMAL), normalize(VIEW))));
	ALBEDO = (c.rgb * c.a * body + vec3(1.0, 0.45, 0.12) * halo) * energy * v_flick * face * smoothstep(0.0, 0.1, life);
	ALPHA = 1.0;
}
