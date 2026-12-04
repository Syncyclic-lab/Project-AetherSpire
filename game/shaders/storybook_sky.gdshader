shader_type sky;

uniform vec4 sky_top_color : source_color = vec4(0.10, 0.38, 0.86, 1.0);
uniform vec4 sky_horizon_color : source_color = vec4(0.84, 0.89, 0.94, 1.0);
uniform vec4 ground_bottom_color : source_color = vec4(0.28, 0.34, 0.26, 1.0);
uniform vec4 cloud_lit_color : source_color = vec4(1.0, 0.97, 0.91, 1.0);
uniform vec4 cloud_shadow_color : source_color = vec4(0.50, 0.60, 0.84, 1.0);
uniform vec4 sun_color : source_color = vec4(1.0, 0.90, 0.62, 1.0);
uniform float cloud_coverage : hint_range(0.0, 1.0) = 0.48;
uniform float time_speed : hint_range(0.0, 0.2) = 0.015;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.53);
	return fract(p.x * p.y);
}

// C-infinity smooth rotated harmonic FBM (zero grid boundaries or polygonal artifacts)
float smooth_cloud_fbm(vec2 p, float t) {
	float val = 0.0;
	float amp = 0.50;
	float norm = 0.0;
	mat2 rot = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	vec2 q = p;
	for (int i = 0; i < 5; i++) {
		q += 0.38 * vec2(sin(q.y * 1.15 + t * 0.4 + float(i)), cos(q.x * 1.15 - t * 0.3 + float(i) * 1.7));
		float wave = 0.5 + 0.5 * sin(q.x + cos(q.y * 1.12 + float(i) * 0.9));
		val += amp * wave;
		norm += amp;
		q = rot * q * 1.88 + vec2(2.3, 4.1);
		amp *= 0.52;
	}
	return val / max(norm, 0.001);
}

float cloud_field(vec2 uv, float t, float coverage) {
	vec2 p = uv + vec2(1.4, 2.2);
	float macro = smooth_cloud_fbm(p * 0.72 + vec2(t * 0.28, -t * 0.09), t * 0.5);
	float puffs = smooth_cloud_fbm(p * 1.42 + vec2(t * 0.42, t * 0.14) + vec2(4.3, 1.9), t * 0.8);
	float density = macro * 0.62 + puffs * 0.38;
	float stretched = clamp((density - 0.34) / 0.34, 0.0, 1.0);
	float thresh = clamp(1.0 - coverage, 0.14, 0.86);
	return smoothstep(thresh - 0.10, thresh + 0.18, stretched);
}

void sky() {
	vec3 dir = normalize(EYEDIR);
	float elev = dir.y;

	vec3 sun_dir = LIGHT0_ENABLED && length(LIGHT0_DIRECTION) > 0.001
		? normalize(LIGHT0_DIRECTION)
		: normalize(vec3(0.45, 0.52, -0.72));
	float sun_dot = max(dot(dir, sun_dir), 0.0);

	// 1. Vibrant Studio-Ghibli cerulean-azure zenith melting to warm sunlit horizon
	vec3 mid_sky = mix(sky_horizon_color.rgb, sky_top_color.rgb, 0.68);
	mid_sky = mix(mid_sky, sky_top_color.rgb * vec3(0.90, 1.16, 1.15), 0.24);

	float t_elev = clamp(elev, 0.0, 1.0);
	vec3 upper_sky = mix(sky_horizon_color.rgb, mid_sky, smoothstep(0.0, 0.14, t_elev));
	upper_sky = mix(upper_sky, sky_top_color.rgb, smoothstep(0.10, 0.48, t_elev));

	// Warm sunlit apricot scatter only near horizon toward the sun
	float horizon_band = exp(-abs(elev) * 8.5);
	float sun_scatter = pow(sun_dot, 3.0) * horizon_band;
	upper_sky += sun_color.rgb * sun_scatter * 0.34;

	// Lower hemisphere bounce
	vec3 lower_sky = mix(sky_horizon_color.rgb, ground_bottom_color.rgb, smoothstep(0.0, -0.45, elev));
	vec3 sky_col = elev >= 0.0 ? upper_sky : lower_sky;

	// 2. Subtle twinkling painted stars ONLY when zenith is genuinely dark night (linear RGB)
	float zenith_peak = max(sky_top_color.r, max(sky_top_color.g, sky_top_color.b));
	float night_amt = smoothstep(0.14, 0.04, zenith_peak);
	if (night_amt > 0.02 && elev > 0.04) {
		vec2 star_uv = dir.xz / (elev + 0.35) * 48.0;
		float star_cell = hash21(floor(star_uv));
		vec2 star_f = fract(star_uv) - 0.5;
		float star_dist = length(star_f);
		float star_mask = step(0.988, star_cell) * smoothstep(0.24, 0.04, star_dist);
		float twinkle = 0.72 + 0.28 * sin(TIME * 2.2 + star_cell * 62.8);
		sky_col += vec3(0.92, 0.94, 1.0) * star_mask * twinkle * night_amt * smoothstep(0.04, 0.25, elev);
	}

	// 3. Painterly sun disc & wide golden corona
	if (elev > -0.08) {
		float disc = smoothstep(0.9972, 0.9988, sun_dot);
		float halo = pow(sun_dot, 22.0) * 0.42 + pow(sun_dot, 6.0) * 0.11;
		float sun_vis = smoothstep(-0.06, 0.06, elev);
		sky_col += sun_color.rgb * (disc * 2.0 + halo) * sun_vis;
	}

	// 4. Layered drifting hand-painted cumulus & wispy cirrus clouds
	if (elev > 0.01 && cloud_coverage > 0.02) {
		float t = TIME * time_speed;
		float proj = max(elev + 0.24, 0.16);
		vec2 cloud_uv = (dir.xz / proj) * 1.45;

		// Soft high painted cirrus streaks
		float cirrus_n = smooth_cloud_fbm(cloud_uv * 1.65 + vec2(t * 0.55, -t * 0.18), t);
		float cirrus = smoothstep(0.58, 0.80, cirrus_n) * 0.24 * smoothstep(0.05, 0.22, elev);
		vec3 cirrus_col = mix(cloud_shadow_color.rgb, cloud_lit_color.rgb, 0.85);
		sky_col = mix(sky_col, cirrus_col, cirrus);

		// Main billowing cumulus cloud banks with warm cream tops & cool lavender-blue undersides
		float d = cloud_field(cloud_uv, t, cloud_coverage);
		if (d > 0.005) {
			vec2 sun_2d = normalize(vec2(sun_dir.x, sun_dir.z) + vec2(0.001, 0.002));
			float d_sun = cloud_field(cloud_uv + sun_2d * 0.18, t, cloud_coverage);

			float top_lit = clamp(0.50 + (d - d_sun) * 2.1 + elev * 0.32 + sun_dot * 0.16, 0.0, 1.0);
			float painted_lit = mix(top_lit, smoothstep(0.20, 0.82, top_lit), 0.65);

			vec3 cloud_col = mix(cloud_shadow_color.rgb, cloud_lit_color.rgb, painted_lit);
			float rim = pow(sun_dot, 6.0) * (1.0 - d * 0.45) * 0.34;
			cloud_col += sun_color.rgb * rim;

			float horizon_fade = smoothstep(0.02, 0.14, elev);
			float cloud_alpha = smoothstep(0.02, 0.58, d) * horizon_fade * 0.94;
			sky_col = mix(sky_col, cloud_col, cloud_alpha);
		}
	}

	// 5. Subtle low-elevation atmospheric horizon blend
	float mist = exp(-abs(elev) * 20.0) * 0.20;
	sky_col = mix(sky_col, sky_horizon_color.rgb, mist);

	COLOR = sky_col;
}
