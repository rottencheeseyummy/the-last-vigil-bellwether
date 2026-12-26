shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Hand-drawn marks (signed distance shapes with a chalky, broken edge) and bare footprints.
uniform int symbol = 0;
uniform bool footprint = false;
uniform vec4 tint : source_color = vec4(0.8, 0.85, 0.9, 1.0);
uniform float amount : hint_range(0.0, 1.0) = 0.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}
float ring(vec2 p, float r) { return abs(length(p) - r); }

float shape(vec2 p) {
	float d = 1.0;
	if (symbol == 0) { // bell
		d = min(seg(p, vec2(-0.28, -0.2), vec2(0.28, -0.2)), abs(length(p - vec2(0.0, 0.05)) - 0.2) + step(p.y, 0.05));
		d = min(d, min(seg(p, vec2(-0.2, 0.05), vec2(-0.28, -0.2)), seg(p, vec2(0.2, 0.05), vec2(0.28, -0.2))));
		d = min(d, length(p - vec2(0.0, -0.27)) - 0.02);
	} else if (symbol == 1) { // unfinished circle
		float a = atan(p.y, p.x);
		d = ring(p, 0.27) + smoothstep(0.35, 0.3, abs(a - 1.1)) * 0.3;
		d = min(d, length(p) - 0.03);
	} else if (symbol == 2) { // lily
		d = seg(p, vec2(0.0, -0.32), vec2(0.0, 0.1));
		d = min(d, min(seg(p, vec2(0.0, 0.0), vec2(-0.2, 0.28)), seg(p, vec2(0.0, 0.0), vec2(0.2, 0.28))));
		d = min(d, seg(p, vec2(0.0, 0.1), vec2(0.0, 0.33)));
	} else if (symbol == 3) { // candle
		d = min(seg(p, vec2(-0.06, -0.3), vec2(-0.06, 0.08)), seg(p, vec2(0.06, -0.3), vec2(0.06, 0.08)));
		d = min(d, ring((p - vec2(0.0, 0.22)) * vec2(1.6, 1.0), 0.09));
	} else if (symbol == 4) { // closed eye
		d = abs(length(p - vec2(0.0, 0.2)) - 0.36) + step(0.02, p.y);
		for (int i = -2; i <= 2; i++) {
			float x = float(i) * 0.12;
			d = min(d, seg(p, vec2(x, -0.13 + abs(x) * 0.3), vec2(x * 1.4, -0.27 + abs(x) * 0.3)));
		}
	} else if (symbol == 5) { // arrow
		d = seg(p, vec2(-0.3, 0.0), vec2(0.3, 0.0));
		d = min(d, min(seg(p, vec2(0.3, 0.0), vec2(0.12, 0.16)), seg(p, vec2(0.3, 0.0), vec2(0.12, -0.16))));
	} else { // seven strokes
		for (int i = 0; i < 6; i++) {
			float x = -0.25 + float(i) * 0.1;
			d = min(d, seg(p, vec2(x, -0.22), vec2(x + 0.02, 0.22)));
		}
		d = min(d, seg(p, vec2(-0.33, -0.12), vec2(0.33, 0.14)));
	}
	return d;
}

void fragment() {
	vec2 p = UV - 0.5;
	p.y = -p.y;
	float n = noise(UV * 26.0) * 0.6 + noise(UV * 73.0) * 0.4;
	float a;
	if (footprint) {
		float sole = length((p - vec2(0.02, 0.1)) * vec2(3.4, 2.4)) - 0.36;
		float heel = length((p - vec2(-0.01, -0.24)) * vec2(3.9, 3.4)) - 0.36;
		float toes = 1.0;
		for (int i = 0; i < 5; i++) {
			toes = min(toes, length(p - vec2(-0.09 + float(i) * 0.052, 0.31 - float(i) * 0.02)) - 0.03 + float(i) * 0.002);
		}
		a = 1.0 - smoothstep(-0.05, 0.08, min(min(sole, heel), toes * 2.0));
	} else {
		a = 1.0 - smoothstep(0.012, 0.034, shape(p) + (n - 0.5) * 0.02);
	}
	float grow = smoothstep(n * 0.75, n * 0.75 + 0.25, amount);
	ALBEDO = tint.rgb * 0.5;
	EMISSION = tint.rgb * 0.35 * a * grow;
	ROUGHNESS = 1.0;
	ALPHA = a * grow * mix(0.45, 1.0, n);
}
