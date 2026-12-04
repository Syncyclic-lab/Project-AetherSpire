shader_type spatial;
render_mode blend_add, cull_disabled, unshaded, depth_draw_never;

uniform vec4 school_color : source_color = vec4(1.0, 0.416, 0.102, 1.0);
uniform float hdr_boost : hint_range(1.0, 4.5) = 2.9;
uniform float spin_speed : hint_range(-4.0, 4.0) = 1.4;
uniform float fade_alpha : hint_range(0.0, 1.0) = 1.0;
uniform int school_id = 0;

const float PI_C = 3.14159265;
const float TAU_C = 6.28318530;

mat2 rot2d(float a) {
	float c = cos(a);
	float s = sin(a);
	return mat2(vec2(c, -s), vec2(s, c));
}

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float amp = 0.5;
	for (int i = 0; i < 3; i++) {
		v += amp * vnoise(p);
		p = p * 2.07 + vec2(13.1, 7.7);
		amp *= 0.5;
	}
	return v;
}

float aa_line(float dist_val, float half_width) {
	float w = clamp(fwidth(dist_val) * 1.15, 0.0025, 0.025);
	return 1.0 - smoothstep(half_width - w, half_width + w, abs(dist_val));
}

float aa_fill(float signed_dist) {
	float w = clamp(fwidth(signed_dist) * 1.15, 0.0025, 0.025);
	return 1.0 - smoothstep(-w, w, signed_dist);
}

// Distance to segment in 2D
float sd_segment(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a;
	vec2 ba = b - a;
	float h = clamp(dot(pa, ba) / max(dot(ba, ba), 0.00001), 0.0, 1.0);
	return length(pa - ba * h);
}

// Square SDF for crisp rotated star geometry
float sd_square(vec2 p, float half_size) {
	vec2 d = abs(p) - vec2(half_size);
	return length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0);
}

// Equilateral triangle SDF
float sd_equilateral_triangle(vec2 p, float radius) {
	const float k = 1.7320508;
	p.x = abs(p.x) - radius;
	p.y = p.y + radius / k;
	if (p.x + k * p.y > 0.0) {
		p = vec2(p.x - k * p.y, -k * p.x - p.y) * 0.5;
	}
	p.x -= clamp(p.x, -2.0 * radius, 0.0);
	return -length(p) * sign(p.y);
}

// Hexagon SDF for glacial frost prism rings
float sd_hexagon(vec2 p, float radius) {
	const vec3 k = vec3(-0.8660254, 0.5, 0.57735027);
	p = abs(p);
	p -= 2.0 * min(dot(k.xy, p), 0.0) * k.xy;
	p -= vec2(clamp(p.x, -k.z * radius, k.z * radius), radius);
	return length(p) * sign(p.y);
}

// Procedural rune glyph inside a radial band sector
float rune_glyph_band(float r, float angle, float r_min, float r_max, float sectors) {
	if (r < r_min || r > r_max) {
		return 0.0;
	}
	float sector_angle = TAU_C / sectors;
	float sector_idx = floor((angle + PI_C) / sector_angle);
	float local_a = mod(angle + PI_C, sector_angle) - 0.5 * sector_angle;
	vec2 g = vec2(local_a / (0.36 * sector_angle), (r - 0.5 * (r_min + r_max)) / (0.38 * (r_max - r_min)));

	float h1 = hash21(vec2(sector_idx, 1.7));
	float h2 = hash21(vec2(sector_idx, 9.3));

	float stroke = 0.0;
	// Central spine or diagonal slash
	if (h1 > 0.22) {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(0.0, -0.82), vec2(0.0, 0.82)), 0.14));
	} else {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(-0.55, -0.75), vec2(0.55, 0.75)), 0.14));
	}
	// Upper cross/chevron
	if (h2 > 0.5) {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(-0.52, 0.25), vec2(0.52, 0.72)), 0.13));
	} else {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(-0.55, 0.68), vec2(0.55, 0.22)), 0.13));
	}
	// Lower glyph hook or diamond accent
	if (fract(h1 * 7.3) > 0.45) {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(0.0, -0.15), vec2(0.52, -0.68)), 0.13));
	} else {
		stroke = max(stroke, aa_line(sd_segment(g, vec2(-0.48, -0.45), vec2(0.48, -0.45)), 0.13));
	}
	float band_mask = smoothstep(r_min, r_min + 0.015, r) * smoothstep(r_max, r_max - 0.015, r);
	return stroke * band_mask;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}

	vec2 p_outer = rot2d(TIME * spin_speed) * p;
	vec2 p_inner = rot2d(-TIME * spin_speed * 1.45) * p;
	vec2 p_slow = rot2d(TIME * spin_speed * 0.52) * p;

	float a_outer = atan(p_outer.y, p_outer.x);
	float a_inner = atan(p_inner.y, p_inner.x);
	float a_slow = atan(p_slow.y, p_slow.x);

	float n_flow = fbm(p * 3.8 + vec2(TIME * 0.75, -TIME * 0.95));
	float n_dissolve = fbm(p * 4.4 + vec2(-TIME * 0.35, TIME * 0.45));

	// Radial energy pulse sweeping outward
	float wave_pos = fract(TIME * 0.85);
	float pulse_ring = smoothstep(0.14, 0.0, abs(r - wave_pos)) * smoothstep(0.98, 0.15, wave_pos);
	float pulse_glow = 0.86 + 0.24 * sin(TIME * 4.8 - r * 7.5);

	float outer_rings = 0.0;
	float inner_geom = 0.0;
	float rays = 0.0;
	float runes = 0.0;
	float medallions = 0.0;
	float center_core = 0.0;

	vec3 base_col = school_color.rgb;
	vec3 accent_col = vec3(1.0, 0.94, 0.78);
	vec3 hot_col = vec3(1.0, 0.98, 0.90);

	if (school_id == 0) {
		// PYRE: Solar-flame 8-pointed star with fiery molten rings & ember rays
		base_col = mix(school_color.rgb, vec3(1.0, 0.32, 0.05), 0.35);
		accent_col = vec3(1.0, 0.76, 0.20);
		hot_col = vec3(1.0, 0.96, 0.76);

		float molten_warp = (n_flow - 0.5) * 0.032;
		float r_molten = r + molten_warp;

		float ring_ext = aa_line(r_molten - 0.90, 0.015);
		float ring_mid = aa_line(r_molten - 0.81, 0.011);
		float ring_in = aa_line(r - 0.59, 0.014);
		float ring_core = aa_line(r - 0.24, 0.012);
		float molten_aura = smoothstep(0.065, 0.0, abs(r_molten - 0.855)) * (0.45 + 0.55 * n_flow);
		outer_rings = clamp(ring_ext + ring_mid * 0.92 + ring_in * 0.95 + ring_core * 0.88 + molten_aura * 0.55, 0.0, 1.0);

		// Counter-rotating arcane rune band
		runes = rune_glyph_band(r, a_outer, 0.635, 0.775, 16.0);

		// 8 orbital solar medallions around outer perimeter
		float med_step = TAU_C / 8.0;
		float med_a = mod(a_outer + PI_C, med_step) - 0.5 * med_step;
		vec2 med_pos = vec2(cos(med_a), sin(med_a)) * r - vec2(0.855, 0.0);
		float med_ring = aa_line(length(med_pos) - 0.044, 0.008);
		float med_dot = aa_fill(length(med_pos) - 0.016);
		medallions = clamp(med_ring + med_dot * 0.85, 0.0, 1.0);

		// 8-pointed solar-flame star (two rotated squares)
		vec2 p_sq1 = p_inner;
		vec2 p_sq2 = rot2d(PI_C * 0.25) * p_inner;
		float sq1 = aa_line(sd_square(p_sq1, 0.415), 0.013);
		float sq2 = aa_line(sd_square(p_sq2, 0.415), 0.013);
		float sq_inner = aa_line(sd_square(p_sq1, 0.26), 0.008) * 0.7 + aa_line(sd_square(p_sq2, 0.26), 0.008) * 0.7;
		inner_geom = clamp(sq1 + sq2 + sq_inner, 0.0, 1.0);

		// 8 flickering solar ember rays
		float ray_sector = mod(a_inner + PI_C, TAU_C / 8.0) - PI_C / 8.0;
		float ray_dist = abs(r * sin(ray_sector));
		float ray_width = mix(0.022, 0.005, clamp(r / 0.88, 0.0, 1.0));
		float ray_flame = 0.65 + 0.55 * sin(r * 18.0 - TIME * 12.0 + n_flow * 4.0);
		rays = smoothstep(ray_width, 0.002, ray_dist) * smoothstep(0.14, 0.28, r) * smoothstep(0.90, 0.62, r) * ray_flame;

		center_core = exp(-r * 5.2) * 0.78 + aa_fill(r - 0.065) * 0.85;
	} else if (school_id == 1) {
		// FROST: 6-pointed crystalline snowflake star with glacial frost-prism rings & crisp cyan-white rays
		base_col = mix(school_color.rgb, vec3(0.14, 0.74, 0.98), 0.35);
		accent_col = vec3(0.55, 0.94, 1.0);
		hot_col = vec3(0.95, 0.99, 1.0);

		float ring_ext = aa_line(r - 0.90, 0.014);
		float ring_mid = aa_line(r - 0.82, 0.010);
		// Faceted hexagonal frost-prism inner rings
		float hex_outer = aa_line(sd_hexagon(p_slow, 0.55), 0.013);
		float hex_inner = aa_line(sd_hexagon(rot2d(PI_C / 6.0) * p_inner, 0.27), 0.010);
		float prism_shimmer = smoothstep(0.04, 0.0, abs(sd_hexagon(p_slow, 0.55))) * (0.45 + 0.55 * sin(a_slow * 6.0 + TIME * 5.0));
		outer_rings = clamp(ring_ext + ring_mid * 0.88 + hex_outer + hex_inner * 0.9 + prism_shimmer * 0.45, 0.0, 1.0);

		// Counter-rotating rune band
		runes = rune_glyph_band(r, a_outer, 0.65, 0.785, 18.0);

		// 6 crystalline diamond prism nodes around outer circle
		float node_step = TAU_C / 6.0;
		float node_a = mod(a_outer + PI_C, node_step) - 0.5 * node_step;
		vec2 node_pos = vec2(cos(node_a), sin(node_a)) * r - vec2(0.86, 0.0);
		float diamond = abs(node_pos.x) + abs(node_pos.y) - 0.042;
		medallions = clamp(aa_line(diamond, 0.008) + aa_fill(diamond + 0.018) * 0.65, 0.0, 1.0);

		// 6-pointed hexagram star (two opposing equilateral triangles)
		float tri1 = aa_line(sd_equilateral_triangle(p_inner, 0.28), 0.010);
		float tri2 = aa_line(sd_equilateral_triangle(vec2(p_inner.x, -p_inner.y), 0.28), 0.010);

		// Dendritic snowflake spines & V-chevrons in 6-fold symmetry
		float fold_a = mod(a_inner + PI_C, TAU_C / 6.0) - PI_C / 6.0;
		vec2 pf = vec2(cos(fold_a), abs(sin(fold_a))) * r;
		float spine = aa_line(pf.y, 0.008) * step(pf.x, 0.56) * step(0.08, pf.x);
		float chev1 = aa_line(sd_segment(pf, vec2(0.24, 0.0), vec2(0.34, 0.095)), 0.008);
		float chev2 = aa_line(sd_segment(pf, vec2(0.39, 0.0), vec2(0.50, 0.11)), 0.008);
		inner_geom = clamp(tri1 + tri2 + spine + chev1 + chev2, 0.0, 1.0);

		// Crisp cyan-white glacial rays
		float ray_dist = abs(r * sin(fold_a));
		float ray_shimmer = 0.72 + 0.38 * sin(r * 24.0 - TIME * 10.0);
		rays = smoothstep(0.012, 0.002, ray_dist) * smoothstep(0.12, 0.25, r) * smoothstep(0.91, 0.56, r) * ray_shimmer;

		center_core = exp(-r * 6.0) * 0.68 + aa_line(sd_hexagon(p_inner, 0.09), 0.009) * 0.9;
	} else {
		// FALLBACK: Ornate arcane multi-ring astrolabe star for Tempest / Astral / other schools
		accent_col = mix(school_color.rgb, vec3(1.0, 0.95, 0.85), 0.55);
		hot_col = vec3(1.0, 0.97, 0.92);

		float ring1 = aa_line(r - 0.90, 0.015);
		float ring2 = aa_line(r - 0.81, 0.011);
		float ring3 = aa_line(r - 0.58, 0.013);
		float ring4 = aa_line(r - 0.26, 0.010);
		outer_rings = clamp(ring1 + ring2 * 0.9 + ring3 * 0.92 + ring4 * 0.85, 0.0, 1.0);

		runes = rune_glyph_band(r, a_outer, 0.635, 0.775, 18.0);

		// 10 orbital nodes
		float node_step = TAU_C / 10.0;
		float node_a = mod(a_outer + PI_C, node_step) - 0.5 * node_step;
		vec2 node_pos = vec2(cos(node_a), sin(node_a)) * r - vec2(0.855, 0.0);
		medallions = aa_line(length(node_pos) - 0.036, 0.008);

		// 5-pointed star + rotated counter pentagon lines
		float star_fold = mod(a_inner + PI_C, TAU_C / 5.0) - PI_C / 5.0;
		float star_edge = aa_line(r * cos(star_fold) - 0.29, 0.012) * step(r, 0.58);
		float star_edge2 = aa_line(r * cos(mod(a_slow + PI_C, TAU_C / 5.0) - PI_C / 5.0) - 0.22, 0.009) * step(r, 0.44);
		inner_geom = clamp(star_edge + star_edge2 * 0.78, 0.0, 1.0);

		float ray_dist = abs(r * sin(star_fold));
		rays = smoothstep(0.015, 0.002, ray_dist) * smoothstep(0.16, 0.28, r) * smoothstep(0.90, 0.58, r) * 0.8;

		center_core = exp(-r * 4.5) * 0.62;
	}

	float line_energy = clamp(outer_rings + inner_geom + runes * 0.92 + medallions + rays * 0.78, 0.0, 1.0);
	float pattern = clamp(line_energy + center_core + pulse_ring * 0.52 * smoothstep(0.95, 0.1, r), 0.0, 1.35);

	float edge_fade = smoothstep(1.0, 0.89, r);

	// Smooth organic alpha dissolve driven by fade_alpha
	float dissolve_threshold = (1.0 - fade_alpha) * 1.24;
	float dissolve_field = n_dissolve * 0.56 + (1.0 - r * 0.62) * 0.44;
	float dissolve_mask = smoothstep(dissolve_threshold - 0.16, dissolve_threshold + 0.05, dissolve_field);
	float dissolve_edge_glow = smoothstep(0.18, 0.0, abs(dissolve_field - dissolve_threshold)) * (1.0 - fade_alpha) * 1.4;

	float final_alpha = clamp((pattern + dissolve_edge_glow * 0.5) * edge_fade * dissolve_mask * fade_alpha, 0.0, 1.0);

	vec3 col = mix(base_col, accent_col, clamp(inner_geom * 0.7 + runes * 0.45 + pulse_ring * 0.65, 0.0, 1.0));
	col = mix(col, hot_col, clamp(center_core * 0.75 + rays * 0.55 + medallions * 0.45 + dissolve_edge_glow * 0.5, 0.0, 1.0));

	ALBEDO = col * hdr_boost * pulse_glow;
	ALPHA = final_alpha;
}
