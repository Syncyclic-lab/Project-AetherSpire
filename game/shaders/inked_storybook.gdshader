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
		vec3 ao_tint = mix(vec3(0.52, 0.46, 0.50), vec3(1.04, 1.03, 1.00), COLOR.rgb);
		base_col *= ao_tint;
	}

	// Subtle cold-press watercolor paper grain
	float grain = hash21(floor(FRAGCOORD.xy * 0.5)) * 2.0 - 1.0;
	base_col *= (1.0 + grain * paper_grain_strength);

	// Crisp storybook rim glow on silhouettes
	float fres = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.2);
	vec3 rim_emit = rim_color.rgb * smoothstep(0.32, 0.72, fres) * rim_strength * 0.35;

	ALBEDO = base_col;
	ROUGHNESS = roughness_val;
	EMISSION = emission_color.rgb * min(emission_strength, 3.0) + rim_emit;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	// Crisp 2-step gouache cel ramp with warm lit side and cool-violet shadow
	float lit_band = smoothstep(-0.08, 0.12, ndl) * 0.74 + smoothstep(0.42, 0.58, ndl) * 0.26;
	vec3 pigment = mix(shadow_color.rgb * 1.20, vec3(1.03, 1.01, 0.96), lit_band);

	// Refined screen-space diagonal pen cross-hatching in deep shadows
	float d1 = abs(sin((FRAGCOORD.x + FRAGCOORD.y) * hatch_density));
	float d2 = abs(sin((FRAGCOORD.x - FRAGCOORD.y) * hatch_density));
	float pen1 = smoothstep(0.18, 0.36, d1);
	float pen2 = smoothstep(0.20, 0.38, d2);

	float mid_shadow = 1.0 - smoothstep(-0.06, 0.18, ndl);
	float core_shadow = 1.0 - smoothstep(-0.32, -0.06, ndl);
	float hatch_mask = mix(1.0, pen1, mid_shadow * hatch_strength);
	hatch_mask = mix(hatch_mask, pen1 * pen2, core_shadow * hatch_strength * 0.85);

	vec3 shaded = ALBEDO * pigment * LIGHT_COLOR * ATTENUATION * 0.88;
	shaded = mix(ink_color.rgb * 0.72, shaded, hatch_mask);
	DIFFUSE_LIGHT += shaded;

	// Crisp brushed-steel gouache specular streak when metallic_sheen > 0
	if (metallic_sheen > 0.05) {
		vec3 half_vec = normalize(LIGHT + VIEW);
		float spec = pow(max(dot(NORMAL, half_vec), 0.0), 28.0);
		float crisp_spec = smoothstep(0.48, 0.54, spec) * metallic_sheen;
		SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * crisp_spec * 0.55;
	}
}
