shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 albedo_color : source_color = vec4(0.86, 0.84, 0.80, 1.0);
uniform vec4 shadow_color : source_color = vec4(0.28, 0.24, 0.30, 1.0);
uniform vec4 ink_color : source_color = vec4(0.13, 0.10, 0.10, 1.0);
uniform float roughness_val : hint_range(0.15, 1.0) = 0.88;
uniform float metallic_sheen : hint_range(0.0, 1.0) = 0.0;
uniform float hatch_density : hint_range(0.15, 1.2) = 0.52;
uniform float hatch_strength : hint_range(0.0, 1.0) = 0.36;
uniform float paper_grain_strength : hint_range(0.0, 0.25) = 0.05;
uniform float rim_strength : hint_range(0.0, 1.0) = 0.22;
uniform vec4 rim_color : source_color = vec4(1.0, 0.96, 0.86, 1.0);
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_strength : hint_range(0.0, 3.0) = 0.0;
uniform bool use_texture = false;
uniform sampler2D albedo_tex : source_color, repeat_enable;
uniform bool use_secondary_texture = false;
uniform sampler2D albedo_tex_2 : source_color, repeat_enable;
uniform float tex_scale : hint_range(0.05, 4.0) = 1.0;
uniform float tex_scale_2 : hint_range(0.05, 4.0) = 0.32;
uniform bool use_triplanar = false;
uniform bool use_vertex_ao = true;
uniform bool use_vertex_color = false;

varying vec3 world_pos;
varying vec3 world_norm;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

vec3 sample_triplanar(sampler2D tex, vec3 pos, vec3 norm, float scale) {
	vec3 w = pow(abs(norm), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	vec3 tx = texture(tex, pos.zy * scale).rgb;
	vec3 ty = texture(tex, pos.xz * scale).rgb;
	vec3 tz = texture(tex, pos.xy * scale).rgb;
	return tx * w.x + ty * w.y + tz * w.z;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 base_col = albedo_color.rgb;
	if (use_texture) {
		vec3 tex_col = use_triplanar
			? sample_triplanar(albedo_tex, world_pos, world_norm, tex_scale)
			: texture(albedo_tex, UV * tex_scale).rgb;
		if (use_secondary_texture && use_vertex_color) {
			vec3 tex_col_2 = use_triplanar
				? sample_triplanar(albedo_tex_2, world_pos, world_norm, tex_scale_2)
				: texture(albedo_tex_2, UV * tex_scale_2).rgb;
			tex_col = mix(tex_col_2, tex_col, COLOR.a);
		} else if (use_vertex_color) {
			tex_col = mix(vec3(1.0), tex_col, COLOR.a);
		}
		base_col *= tex_col;
	}
	if (use_vertex_color) {
		base_col *= COLOR.rgb;
	} else if (use_vertex_ao) {
		vec3 ao_tint = mix(vec3(0.48, 0.44, 0.56), vec3(1.04, 1.03, 0.99), COLOR.rgb);
		base_col *= ao_tint;
	}

	// Directional sky/ground bounce for storybook warmth vs cool underside depth
	float sky_up = clamp(world_norm.y * 0.5 + 0.5, 0.0, 1.0);
	base_col *= mix(vec3(0.94, 0.93, 1.03), vec3(1.03, 1.02, 0.97), sky_up);

	// Subtle cold-press watercolor paper grain
	float grain = hash21(floor(FRAGCOORD.xy * 0.5)) * 2.0 - 1.0;
	base_col *= (1.0 + grain * paper_grain_strength);

	// Crisp storybook rim glow weighted toward sky-facing silhouettes
	float fres = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.1);
	float up_mask = 0.45 + 0.55 * clamp(world_norm.y, 0.0, 1.0);
	vec3 rim_emit = rim_color.rgb * smoothstep(0.30, 0.74, fres) * rim_strength * 0.38 * up_mask;

	ALBEDO = base_col;
	ROUGHNESS = roughness_val;
	EMISSION = emission_color.rgb * min(emission_strength, 3.0) + rim_emit;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// 3-zone painterly cel ramp: cool indigo shadow -> warm midtone -> golden sunlit highlight
	float key_mid = smoothstep(-0.08, 0.14, ndl);
	float key_hi = smoothstep(0.44, 0.64, ndl);
	float lit_band = key_mid * 0.72 + key_hi * 0.28;

	vec3 cool_shadow = shadow_color.rgb * vec3(1.04, 1.02, 1.24);
	vec3 warm_sun = vec3(1.07, 1.03, 0.94);
	vec3 pigment = mix(cool_shadow, warm_sun, lit_band);

	// Refined screen-space diagonal pen cross-hatching confined to shadow bands
	float d1 = abs(sin((FRAGCOORD.x + FRAGCOORD.y) * hatch_density));
	float d2 = abs(sin((FRAGCOORD.x - FRAGCOORD.y) * hatch_density));
	float pen1 = smoothstep(0.16, 0.34, d1);
	float pen2 = smoothstep(0.18, 0.36, d2);

	float mid_shadow = 1.0 - smoothstep(-0.08, 0.16, ndl);
	float core_shadow = 1.0 - smoothstep(-0.34, -0.06, ndl);
	float hatch_mask = mix(1.0, pen1, mid_shadow * hatch_strength * 0.85);
	hatch_mask = mix(hatch_mask, pen1 * pen2, core_shadow * hatch_strength * 0.80);

	vec3 shaded = ALBEDO * pigment * LIGHT_COLOR * ATTENUATION * 0.90;
	vec3 ink_wash = shaded * mix(vec3(0.55), ink_color.rgb * 1.65, 0.50);
	shaded = mix(ink_wash, shaded, hatch_mask);
	DIFFUSE_LIGHT += shaded;

	// Crisp brushed-steel / burnished-brass gouache specular streak
	if (metallic_sheen > 0.05) {
		vec3 half_vec = normalize(LIGHT + VIEW);
		float spec = pow(max(dot(NORMAL, half_vec), 0.0), 28.0);
		float crisp_spec = smoothstep(0.46, 0.54, spec) * metallic_sheen;
		SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * crisp_spec * 0.62;
	}
}
