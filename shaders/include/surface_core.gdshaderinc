// Body of the opaque surface family. Switches, set before the include:
//   WET_LAYER     running water film, puddles with drips and rings       (wet_stone)
//   MARBLE_LAYER  subsurface scattering and patchy loss of polish         (aged_marble)
//   DUST_LAYER    thick settled dust with lint, also collects in hollows  (dusty_surface)
//   FABRIC_LAYER  sheen light model                                       (fabric)
// Vertex colour (contract): R 1 clean -> 0 dirty, G 1 dry -> 0 wet, B 1 intact -> 0 worn edge.

#include "res://shaders/include/common.gdshaderinc"

global uniform float global_wetness;

group_uniforms base;
uniform sampler2D tex_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_height : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float saturation : hint_range(0.0, 1.5) = 1.0;
uniform float uv_scale = 1.0;
uniform float normal_strength : hint_range(0.0, 3.0) = 1.0;
uniform float roughness_scale : hint_range(0.0, 2.0) = 1.0;
uniform float roughness_offset : hint_range(-1.0, 1.0) = 0.0;
uniform float metallic_scale : hint_range(0.0, 1.0) = 1.0;
uniform float specular_level : hint_range(0.0, 1.0) = 0.5;
uniform float ao_strength : hint_range(0.0, 1.0) = 1.0;
uniform float ao_light_affect : hint_range(0.0, 1.0) = 0.35;

group_uniforms detile;
// 0 none, 1 courses (rows re-shuffled), 2 boards / strips (columns), 3 grid of slabs or tiles, 4 two blended scales
uniform int detile_mode : hint_range(0, 4) = 0;
uniform vec2 detile_cells = vec2(1.0);
uniform float detile_quantum = 0.0; // offsets become multiples of this (pattern repeat), 0 = free
uniform bool detile_keep_parity = false; // checkerboards
uniform bool detile_segments = false; // modes 1 and 2: texture has a joint at u = 0 (v = 0), every 2 m piece is drawn from another row
uniform bool detile_flip = false; // mode 3: mirrored slabs
uniform float cell_tone_variation : hint_range(0.0, 0.5) = 0.0;

group_uniforms macro;
uniform sampler2D tex_macro : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform bool macro_local = false; // true for movable props
uniform float macro_scale = 0.11;
uniform float macro_albedo : hint_range(0.0, 1.0) = 0.25;
uniform float macro_roughness : hint_range(0.0, 0.5) = 0.08;
uniform vec3 macro_tint : source_color = vec3(0.80, 0.74, 0.62);

group_uniforms stains;
uniform float stain_amount : hint_range(0.0, 1.0) = 0.0; // old water damage in world space, never repeats with the tile
uniform vec3 stain_color : source_color = vec3(0.62, 0.50, 0.34);

group_uniforms detail;
uniform sampler2D tex_detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float detail_scale = 9.0;
uniform float detail_strength : hint_range(0.0, 2.0) = 0.0;

group_uniforms dirt;
uniform vec3 dirt_color : source_color = vec3(0.13, 0.105, 0.075);
uniform float dirt_strength : hint_range(0.0, 1.0) = 0.8;
uniform float dirt_base : hint_range(0.0, 1.0) = 0.0;
uniform float dirt_roughness : hint_range(0.0, 1.0) = 0.92;

group_uniforms edge_wear;
uniform vec3 wear_color : source_color = vec3(0.62, 0.58, 0.50);
uniform float wear_strength : hint_range(0.0, 1.0) = 0.7;
uniform float wear_roughness : hint_range(0.0, 1.0) = 0.7;
uniform float wear_metallic : hint_range(0.0, 1.0) = 0.0;

group_uniforms dust;
uniform vec3 dust_color : source_color = vec3(0.31, 0.285, 0.245);
uniform float dust_amount : hint_range(0.0, 1.0) = 0.0;

group_uniforms wetness;
uniform float wetness_base : hint_range(0.0, 1.0) = 0.0;
uniform float porosity : hint_range(0.0, 1.0) = 0.7;
uniform float puddle_amount : hint_range(0.0, 1.0) = 0.0;
#ifdef WET_LAYER
uniform float film_strength : hint_range(0.0, 1.0) = 0.6;
uniform float drip_rate : hint_range(0.0, 2.0) = 0.6;
#endif

#ifdef MARBLE_LAYER
group_uniforms marble;
uniform float sss_strength : hint_range(0.0, 1.0) = 0.10;
uniform vec3 sss_tint : source_color = vec3(0.95, 0.78, 0.55);
uniform float polish_loss : hint_range(0.0, 1.0) = 0.4;
#endif

#ifdef FABRIC_LAYER
group_uniforms sheen;
uniform vec3 sheen_color : source_color = vec3(0.5);
uniform float sheen_strength : hint_range(0.0, 2.0) = 0.5;
uniform float sheen_roughness : hint_range(0.05, 1.0) = 0.35;
uniform float wrap : hint_range(0.0, 1.0) = 0.3;
varying float v_sheen;
#endif

group_uniforms;

varying vec3 v_world;
varying vec3 v_macro;
varying vec3 v_wnormal;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_macro = macro_local ? VERTEX * length(MODEL_MATRIX[0].xyz) : v_world;
	v_wnormal = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

#ifdef FABRIC_LAYER
float soak_guard(float w) {
	return smoothstep(0.2, 0.9, w) * 0.8;
}
#endif

vec2 detile_uv(vec2 uv, out float rnd, out vec2 flip) {
	rnd = 0.5;
	flip = vec2(1.0);
	vec2 suv = uv;
	if (detile_mode == 1) {
		float n = detile_cells.y;
		float c = floor(uv.y * n);
		vec2 h = hash22(vec2(c * 1.37 + 11.0, 3.1));
		suv.x = uv.x + (detile_quantum > 0.0 ? floor(h.x / detile_quantum) * detile_quantum : h.x);
		if (detile_segments) {
			h = hash22(vec2(c * 1.37 + 11.0, floor(suv.x) * 2.71 + 3.1));
		}
		suv.y = (floor(h.y * n) + fract(uv.y * n)) / n;
		rnd = fract(h.x * 7.31);
	} else if (detile_mode == 2) {
		float n = detile_cells.x;
		float c = floor(uv.x * n);
		vec2 h = hash22(vec2(c * 1.37 + 5.0, 7.7));
		suv.y = uv.y + (detile_quantum > 0.0 ? floor(h.x / detile_quantum) * detile_quantum : h.x);
		if (detile_segments) {
			h = hash22(vec2(c * 1.37 + 5.0, floor(suv.y) * 2.71 + 7.7));
		}
		suv.x = (floor(h.y * n) + fract(uv.x * n)) / n;
		rnd = fract(h.x * 7.31);
	} else if (detile_mode == 3) {
		vec2 c = floor(uv * detile_cells);
		vec2 h = hash22(c + 17.0);
		vec2 s = floor(h * detile_cells);
		if (detile_keep_parity) {
			s.x = 2.0 * floor(h.x * detile_cells.x * 0.5) + mod(c.x + c.y + s.y, 2.0);
		}
		vec2 f = fract(uv * detile_cells);
		if (detile_flip) {
			flip = step(0.5, fract(h * 13.7)) * 2.0 - 1.0;
			f = mix(1.0 - f, f, step(0.0, flip));
		}
		suv = (s + f) / detile_cells;
		rnd = fract(h.x * 7.31 + h.y * 3.7);
	}
	return suv;
}

void fragment() {
	vec2 uv = UV * uv_scale;
	vec2 ddx = dFdx(uv);
	vec2 ddy = dFdy(uv);
	float cell_rnd;
	vec2 flip;
	vec2 suv = detile_uv(uv, cell_rnd, flip);

	// macro fields: r broad, g medium, b broken, a ripple
	// Architecture: planar projection along the dominant axis (true proportions on walls and floors); the axis is
	// dithered around 45 degrees so that columns and vaults have no seam (TAA resolves it). Props: cheap skewed projection.
	vec3 mdx = dFdx(v_macro);
	vec3 mdy = dFdy(v_macro);
	vec2 muv;
	vec2 mgx;
	vec2 mgy;
	if (macro_local) {
		muv = skew_project(v_macro);
		mgx = skew_project(mdx);
		mgy = skew_project(mdy);
	} else {
		vec3 an = abs(normalize(v_wnormal));
		float dth = (fract(52.9829189 * fract(dot(FRAGCOORD.xy + 5.588238 * mod(TIME * 60.0, 64.0), vec2(0.06711056, 0.00583715)))) - 0.5) * 0.22;
		if (an.y > max(an.x, an.z) + dth) {
			muv = v_macro.xz; mgx = mdx.xz; mgy = mdy.xz;
		} else if (an.x > an.z + dth) {
			muv = v_macro.zy + 7.3; mgx = mdx.zy; mgy = mdy.zy;
		} else {
			muv = v_macro.xy + 3.1; mgx = mdx.xy; mgy = mdy.xy;
		}
	}
	muv *= macro_scale;
	mgx *= macro_scale;
	mgy *= macro_scale;
	vec4 m_big = textureGrad(tex_macro, muv, mgx, mgy);
	vec4 m_mid = textureGrad(tex_macro, muv.yx * 4.3 + 0.37, mgx.yx * 4.3, mgy.yx * 4.3);

	vec3 alb = textureGrad(tex_albedo, suv, ddx, ddy).rgb;
	vec2 nxy = (textureGrad(tex_normal, suv, ddx, ddy).xy * 2.0 - 1.0) * flip;
	vec3 orm = textureGrad(tex_orm, suv, ddx, ddy).rgb;
	float hgt = textureGrad(tex_height, suv, ddx, ddy).r;
	if (detile_mode == 4) {
		vec2 uv2 = uv * 0.73 + vec2(0.37, 0.61);
		float k = smoothstep(0.42, 0.58, m_big.g * 0.55 + m_mid.r * 0.45);
		alb = mix(alb, textureGrad(tex_albedo, uv2, ddx * 0.73, ddy * 0.73).rgb, k);
		nxy = mix(nxy, textureGrad(tex_normal, uv2, ddx * 0.73, ddy * 0.73).xy * 2.0 - 1.0, k);
		orm = mix(orm, textureGrad(tex_orm, uv2, ddx * 0.73, ddy * 0.73).rgb, k);
	}

	float ao = orm.r;
	float rough = clamp(orm.g * roughness_scale + roughness_offset, 0.03, 1.0);
	float metal = orm.b * metallic_scale;
	alb *= tint;
	alb = mix(vec3(dot(alb, vec3(0.2126, 0.7152, 0.0722))), alb, saturation);
	alb *= 1.0 + (cell_rnd - 0.5) * 2.0 * cell_tone_variation;

	// broad unevenness: ageing in one direction (yellow-brown), light and dark drifts in the other
	alb *= mix(vec3(1.0), macro_tint * 1.15, smoothstep(0.35, 0.95, m_big.r) * macro_albedo);
	alb *= 1.0 + (m_big.b * 0.6 + m_mid.g * 0.4 - 0.5) * 0.9 * macro_albedo;
	rough = clamp(rough + (m_mid.r - 0.5) * 2.0 * macro_roughness, 0.03, 1.0);

	if (stain_amount > 0.0) {
		float sf = m_big.r * 0.66 + m_mid.b * 0.24 + m_mid.g * 0.10;
		float tide = exp(-pow((sf - 0.625) / 0.010, 2.0)) * smoothstep(0.35, 0.65, m_mid.r);
		float inside = smoothstep(0.605, 0.80, sf);
		alb = mix(alb, alb * stain_color * 1.15, clamp(inside * 0.8 + tide * 0.30, 0.0, 1.0) * stain_amount);
		rough = mix(rough, rough * 0.85, inside * stain_amount);
	}

	if (detail_strength > 0.0) {
		vec2 dn = texture(tex_detail_normal, uv * detail_scale).xy * 2.0 - 1.0;
		nxy += dn * detail_strength;
	}

	float up = smoothstep(0.55, 0.95, v_wnormal.y);
	float breakup = m_mid.b * 0.6 + m_mid.g * 0.4;

	// worn edges come first, so dirt can lie on top of them
	float wear_v = 1.0 - COLOR.b;
	float wear = smoothstep(0.30, 0.62, wear_v + (breakup - 0.5) * 0.7 * step(0.02, wear_v)) * wear_strength;
	alb = mix(alb, wear_color * (0.62 + 0.75 * breakup) * mix(0.55, 1.05, ao), wear);
	rough = mix(rough, wear_roughness, wear);
	metal = mix(metal, wear_metallic, wear);
	nxy *= 1.0 - 0.45 * wear;

	float dirt_v = max(1.0 - COLOR.r, dirt_base);
	float dirt = smoothstep(0.25, 0.95, dirt_v * 1.15 + (breakup - 0.5) * 0.75 * smoothstep(0.0, 0.2, dirt_v) + (1.0 - ao) * 0.55 * dirt_v) * dirt_strength;
	alb = mix(alb, mix(alb * dirt_color * 2.4, dirt_color, 0.45), dirt);
	rough = mix(rough, dirt_roughness, dirt * 0.8);
	metal *= 1.0 - dirt * 0.75;

	// dust settles on what faces up
	float dust = 0.0;
#ifdef DUST_LAYER
	dust = clamp(dust_amount * (up * (0.65 + 0.5 * m_mid.b) + (1.0 - ao) * 0.45 + 0.12 * m_mid.g), 0.0, 1.0);
	float lint = smoothstep(0.66, 0.80, texture(tex_macro, uv * 5.3).g);
	alb = mix(alb, dust_color * (0.90 + 0.25 * lint), dust * 0.92);
	nxy = mix(nxy, (vec2(m_mid.r, m_mid.g) - 0.5) * 0.10, dust * 0.8);
#else
	if (dust_amount > 0.0) {
		dust = clamp(dust_amount * up * smoothstep(0.15, 0.75, breakup + dust_amount * 0.45), 0.0, 1.0);
		alb = mix(alb, dust_color, dust * 0.80);
		nxy *= 1.0 - dust * 0.6;
	}
#endif
	rough = mix(rough, 0.97, dust);
	metal *= 1.0 - dust;

	// water: soaks in first (dark, saturated), then lies on top (smooth, flat)
	float wet = clamp(max(1.0 - COLOR.g, max(wetness_base, global_wetness)), 0.0, 1.0);
	float standing = 0.0;
	if (wet > 0.01) {
		float soak = smoothstep(0.0, 0.7, wet + (m_mid.b - 0.5) * 0.6 * (1.0 - wet));
		alb = mix(alb, pow(alb, vec3(1.25)) * 0.72, soak * porosity * (1.0 - metal));
		rough = mix(rough, max(rough * 0.45, 0.12), soak * 0.85);
#ifdef WET_LAYER
		// film sliding down walls: thin vertical paths that wander, plus a slow travelling thickness
		float side = 1.0 - smoothstep(0.35, 0.75, abs(v_wnormal.y));
		vec2 wuv = vec2(dot(v_world.xz, normalize(vec2(-v_wnormal.z, v_wnormal.x) + 1e-4)), v_world.y);
		float path = texture(tex_macro, vec2(wuv.x * 1.10, wuv.y * 0.085) + 0.13).b;
		float travel = texture(tex_macro, vec2(wuv.x * 0.9, wuv.y * 0.22 + TIME * 0.018 * drip_rate)).g;
		float run = smoothstep(0.60, 0.80, path + (travel - 0.5) * 0.22 + (wet - 0.6) * 0.35) * side * film_strength * soak;
		rough = mix(rough, 0.07, run);
		nxy = mix(nxy, nxy * 0.35 + vec2((travel - 0.5) * 0.12, 0.0), run);
		alb *= 1.0 - 0.18 * run;
#endif
		float level = wet * 0.75 + puddle_amount * 0.75 - 0.35 + (m_big.g - 0.5) * 0.9;
		standing = smoothstep(0.0, 0.10, level - hgt * 0.55) * smoothstep(0.93, 0.99, v_wnormal.y) * step(0.01, puddle_amount);
		vec2 ripple = vec2(0.0);
#ifdef WET_LAYER
		if (standing > 0.01) {
			// expanding rings, one drop per 0.9 m cell
			vec2 cell = floor(v_world.xz / 0.9);
			vec2 h = hash22(cell);
			float period = mix(6.0, 2.2, h.x) / max(drip_rate, 0.05);
			float t = fract(TIME / period + h.y);
			vec2 c = (cell + 0.25 + 0.5 * hash22(cell + floor(TIME / period + h.y))) * 0.9;
			vec2 dv = v_world.xz - c;
			float r = length(dv);
			float ring = sin((r - t * 0.55) * 95.0) * exp(-abs(r - t * 0.55) * 34.0) * (1.0 - t) * step(r, 0.42);
			ripple = dv / max(r, 0.01) * ring * 0.30;
		}
#endif
		alb = mix(alb, alb * 0.62, standing);
		rough = mix(rough, 0.035, standing);
		nxy = mix(nxy, ripple, standing * 0.96);
		ao = mix(ao, 1.0, standing);
	}

	ALBEDO = clamp(alb, 0.0, 1.0);
	NORMAL_MAP = vec3(nxy * 0.5 + 0.5, 1.0);
	NORMAL_MAP_DEPTH = normal_strength;
	METALLIC = metal;
	SPECULAR = mix(specular_level, 0.5, standing);
#ifdef MARBLE_LAYER
	float dull = smoothstep(0.40, 0.75, m_big.b * 0.5 + m_mid.g * 0.5) * polish_loss;
	rough = mix(rough, max(rough, 0.62), dull * (1.0 - standing));
	SSS_STRENGTH = sss_strength * (1.0 - dirt * 0.7) * (1.0 - dust * 0.6);
	ALBEDO = mix(ALBEDO, ALBEDO * sss_tint * 1.08, 0.25 * sss_strength);
#endif
	ROUGHNESS = clamp(rough, 0.03, 1.0);
	AO = mix(1.0, ao, ao_strength);
	AO_LIGHT_AFFECT = ao_light_affect;
#ifdef FABRIC_LAYER
	v_sheen = sheen_strength * (1.0 - dirt * 0.6) * (0.75 + 0.5 * m_mid.g) * (1.0 - soak_guard(wet));
#endif
}
