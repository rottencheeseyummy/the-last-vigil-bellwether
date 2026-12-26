// Flicker helpers. `seed` = any per-instance number, `reduce` = global reduce_flashing (0..1).
// The same formula in GDScript keeps a light in step with its flame:
//   func flame_flicker(t: float, seed: float, reduce: float) -> float:
//       var slow := sin(t * 1.7 + seed * 6.3) * 0.5 + sin(t * 2.9 + seed * 11.1) * 0.3
//       var fast := sin(t * 9.1 + seed * 3.7) * sin(t * 13.7 + seed * 17.3)
//       var gust := pow(maxf(0.0, sin(t * 0.37 + seed * 21.0)), 12.0)
//       return 1.0 - (0.06 - 0.05 * slow + 0.07 * (0.5 + 0.5 * fast) + 0.22 * gust) * lerpf(1.0, 0.25, reduce)

float flame_flicker(float t, float seed, float reduce) {
	float slow = sin(t * 1.7 + seed * 6.3) * 0.5 + sin(t * 2.9 + seed * 11.1) * 0.3;
	float fast = sin(t * 9.1 + seed * 3.7) * sin(t * 13.7 + seed * 17.3);
	float gust = pow(max(0.0, sin(t * 0.37 + seed * 21.0)), 12.0);
	return 1.0 - (0.06 - 0.05 * slow + 0.07 * (0.5 + 0.5 * fast) + 0.22 * gust) * mix(1.0, 0.25, reduce);
}

// Failing fluorescent tube / bad contact. With reduce = 1 it becomes a slow dimming instead of strobing.
float faulty_lamp(float t, float seed, float reduce) {
	float slot = floor(t * 11.0);
	float h = fract(sin(slot * 12.9898 + seed * 78.233) * 43758.5453);
	float burst = step(0.62, fract(sin(floor(t * 0.55) * 3.17 + seed * 9.1) * 1753.27));
	float hard = mix(1.0, step(0.38, h) * 0.85 + 0.15, burst);
	float soft = 0.80 + 0.20 * sin(t * 0.9 + seed * 5.0);
	return mix(hard, soft, reduce);
}
