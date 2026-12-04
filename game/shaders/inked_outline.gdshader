shader_type spatial;
render_mode cull_front, unshaded;

uniform vec4 outline_color : source_color = vec4(0.11, 0.08, 0.08, 1.0);
uniform float outline_width : hint_range(0.001, 0.03) = 0.0072;
uniform float wobble_strength : hint_range(0.0, 0.5) = 0.22;

void vertex() {
	vec3 view_pos = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float dist = length(view_pos);
	float dist_scale = clamp(dist * 0.14, 0.55, 2.0);
	float wobble = 1.0 + wobble_strength * sin(VERTEX.y * 26.0 + VERTEX.x * 19.0 + VERTEX.z * 17.0);
	VERTEX += NORMAL * outline_width * dist_scale * wobble;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
