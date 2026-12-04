shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 core_color : source_color = vec4(0.95, 0.99, 1.0, 1.0);
uniform vec4 cyan_color : source_color = vec4(0.18, 0.82, 1.0, 1.0);
uniform vec4 sapphire_color : source_color = vec4(0.04, 0.20, 0.76, 1.0);
uniform float facet_sharpness : hint_range(0.0, 1.0) = 0.88;
uniform float shimmer_speed : hint_range(0.5, 10.0) = 4.2;
uniform float hdr_boost : hint_range(1.0, 5.0) = 1.42;
uniform float fresnel_power : hint_range(0.8, 5.0) = 2.1;

varying vec3 v_local_pos;

vec3 hash33(vec3 p) {
	p = vec3(
		dot(p, vec3(127.1, 311.7, 74.7)),
		dot(p, vec3(269.5, 183.3, 246.1)),
		dot(p, vec3(113.5, 271.9, 124.6))
	);
	return fract(sin(p) * 43758.5453123);
}

// 3D Voronoi returning crystal boundary ridge intensity
float crystal_voronoi(vec3 x) {
	vec3 n = floor(x);
	vec3 f = fract(x);
	float d1 = 8.0;
	float d2 = 8.0;
	for (int k = -1; k <= 1; k++) {
		for (int j = -1; j <= 1; j++) {
			for (int i = -1; i <= 1; i++) {
				vec3 g = vec3(float(i), float(j), float(k));
				vec3 o = hash33(n + g);
				vec3 r = g + o - f;
				float d = dot(r, r);
				if (d < d1) {
					d2 = d1;
					d1 = d;
				} else if (d < d2) {
					d2 = d;
				}
			}
		}
	}
	float edge = sqrt(d2) - sqrt(d1);
	return smoothstep(0.26, 0.02, edge);
}

void vertex() {
	v_local_pos = VERTEX;
}

void fragment() {
	vec3 smooth_n = normalize(NORMAL);
	vec3 cross_n = cross(dFdx(VERTEX), dFdy(VERTEX));
	float cross_len = length(cross_n);
	vec3 facet_n = smooth_n;
	if (cross_len > 0.00001) {
		facet_n = cross_n / cross_len;
		if (dot(facet_n, smooth_n) < 0.0) {
			facet_n = -facet_n;
		}
	}
	vec3 n = normalize(mix(smooth_n, facet_n, facet_sharpness));
	NORMAL = n;

	vec3 v = normalize(VIEW);
	float ndotv = clamp(dot(n, v), 0.0, 1.0);
	float fresnel = pow(1.0 - ndotv, fresnel_power);
	float spec_core = pow(ndotv, 2.3);

	// Crisp ice-prism internal parallax refraction
	vec3 refracted = refract(-v, n, 0.72);
	vec3 p_int = v_local_pos + refracted * 0.22;

	float prism_planes = crystal_voronoi(p_int * 5.8);
	float micro_facets = 0.5 + 0.5 * sin(dot(n, vec3(11.0, 7.0, 13.0)) * 3.2);

	// Scrolling internal shimmer bands
	float band_a = pow(0.5 + 0.5 * sin(p_int.z * 17.0 + p_int.x * 9.0 - TIME * shimmer_speed), 5.0);
	float band_b = pow(0.5 + 0.5 * cos(p_int.z * 25.0 - p_int.y * 12.0 + TIME * shimmer_speed * 0.78), 6.0);
	float shimmer = clamp(band_a * 0.75 + band_b * 0.65, 0.0, 1.3);

	// Virtual arcane key glint for sharp specular facet flashes
	vec3 half_vec = normalize(v + normalize(vec3(0.32, 0.72, 0.60)));
	float facet_glint = pow(max(dot(n, half_vec), 0.0), 38.0);

	// Razor tip radiance near -Z nose
	float tip_focus = smoothstep(0.10, -0.60, v_local_pos.z);

	vec3 base_ice = mix(sapphire_color.rgb, cyan_color.rgb, clamp(fresnel * 0.68 + prism_planes * 0.42 + micro_facets * 0.22, 0.0, 1.0));
	ALBEDO = base_ice;
	ROUGHNESS = 0.06;
	METALLIC = 0.12;
	SPECULAR = 1.0;
	RIM = 0.72;
	RIM_TINT = 0.35;

	vec3 glow = sapphire_color.rgb * 0.32;
	glow += cyan_color.rgb * (fresnel * 1.18 + prism_planes * 0.58 + shimmer * 0.75);
	glow += core_color.rgb * (spec_core * 0.85 + facet_glint * 1.35 + tip_focus * 0.45 + shimmer * 0.35 + prism_planes * 0.22);

	EMISSION = glow * hdr_boost;
}
