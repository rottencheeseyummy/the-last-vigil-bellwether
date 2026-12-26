shader_type canvas_item;
render_mode unshaded;
// Full-screen ColorRect on a CanvasLayer above the game, below the UI. 
// Driven by game_hud.gd: dread 0..1, wave 0..1 (a short swell that runs outwards, e.g. when she passes), reduce_flashing.
uniform float dread : hint_range(0.0, 1.0) = 0.0;
uniform float wave : hint_range(0.0, 1.0) = 0.0;
uniform bool reduce_flashing = false;

uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear;
uniform float vignette : hint_range(0.0, 1.0) = 0.32;
uniform float vignette_dread : hint_range(0.0, 1.0) = 0.38;
uniform float grain : hint_range(0.0, 0.2) = 0.030;
uniform float grain_dread : hint_range(0.0, 0.2) = 0.035;
uniform float aberration : hint_range(0.0, 0.01) = 0.0006;
uniform float aberration_dread : hint_range(0.0, 0.01) = 0.0026;
uniform float distortion : hint_range(0.0, 0.02) = 0.0;
uniform float distortion_dread : hint_range(0.0, 0.02) = 0.0035;
uniform float desaturate : hint_range(0.0, 1.0) = 0.06;
uniform float desaturate_dread : hint_range(0.0, 1.0) = 0.45;
uniform vec3 dread_tint : source_color = vec3(0.90, 0.96, 1.0);
uniform float fade_to_black : hint_range(0.0, 1.0) = 0.0;

float h12(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	float calm = reduce_flashing ? 0.0 : 1.0;
	float d = clamp(dread, 0.0, 1.0);
	vec2 uv = SCREEN_UV;
	vec2 c = uv - 0.5;
	float asp = SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x;
	float r2 = dot(c * vec2(min(asp, 1.8) * 0.75, 1.0), c * vec2(min(asp, 1.8) * 0.75, 1.0));
	// slow swimming of the picture edges; the centre (aim, reading) stays still
	float dist = (distortion + distortion_dread * d) * mix(0.35, 1.0, calm);
	float edge = smoothstep(0.03, 0.40, r2);
	uv += vec2(sin(uv.y * 9.0 + TIME * 0.9), cos(uv.x * 7.0 + TIME * 0.7)) * dist * edge;
	// wave: one soft ring travelling from the centre to the corners
	float wd = sqrt(r2) - (1.0 - wave) * 0.75;
	float ring = exp(-wd * wd * 60.0) * smoothstep(0.0, 0.15, wave) * smoothstep(0.02, 0.10, r2);
	uv += normalize(c + 1e-5) * ring * 0.010 * mix(0.3, 1.0, calm);
	// slow breathing instead of pulsing
	float breath = 1.0 + 0.10 * d * sin(TIME * 1.15) * mix(0.3, 1.0, calm);
	vec2 ab = c * r2 * 4.0 * (aberration + aberration_dread * d * mix(0.5, 1.0, calm));
	vec3 col;
	col.r = textureLod(screen_tex, uv - ab, 0.0).r;
	col.g = textureLod(screen_tex, uv, 0.0).g;
	col.b = textureLod(screen_tex, uv + ab, 0.0).b;
	float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
	col = mix(col, vec3(l) * mix(vec3(1.0), dread_tint, d), desaturate + desaturate_dread * d);
	float v = (vignette + vignette_dread * d) * breath;
	col *= 1.0 - clamp(v * smoothstep(0.06, 0.62, r2) * 1.6, 0.0, 0.96);
	// film grain: strongest in the mid shadows, held still-ish (8 fps) when flashing is reduced
	float fps = mix(8.0, 24.0, calm);
	float g = h12(FRAGCOORD.xy + floor(TIME * fps) * vec2(17.13, 41.7)) + h12(FRAGCOORD.xy * 0.73 + floor(TIME * fps) * vec2(9.7, 3.3)) - 1.0;
	float amt = (grain + grain_dread * d) * mix(0.55, 1.0, calm);
	col += g * amt * (0.25 + sqrt(max(l, 0.0))) * (1.0 - 0.6 * l);
	col *= 1.0 - fade_to_black;
	COLOR = vec4(max(col, 0.0), 1.0);
}
