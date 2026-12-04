shader_type spatial;
render_mode cull_front, unshaded;

uniform vec4 outline_color : source_color = vec4(0.11, 0.05, 0.17, 1.0);
uniform float outline_width : hint_range(0.001, 0.04) = 0.011;

void vertex() {
	vec3 view_pos = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float dist = length(view_pos);
	float scale = clamp(dist * 0.11, 0.65, 2.1);
	VERTEX += NORMAL * outline_width * scale;
}

void fragment() {
	ALBEDO = outline_color.rgb;
}
