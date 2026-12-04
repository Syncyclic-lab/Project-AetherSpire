class_name StorybookStyleLibrary
extends RefCounted

const SHADER_INKED_PATH: String = "res://shaders/inked_storybook.gdshader"
const SHADER_OUTLINE_PATH: String = "res://shaders/inked_outline.gdshader"

const LINEAGE_MODELS: Dictionary = {
	&"battlewitch": "res://assets/prototypes/v4/lineage_battlewitch_v4.glb",
	&"sporekin": "res://assets/prototypes/v4/lineage_sporekin_v4.glb",
	&"owlkin": "res://assets/prototypes/v4/lineage_owlkin_v4.glb",
	&"clockwork": "res://assets/prototypes/v4/lineage_clockwork_v4.glb",
}

const LINEAGE_LABELS: Dictionary = {
	&"battlewitch": "Ironclad Battle-Witch",
	&"sporekin": "Sporekin Mage-Knight",
	&"owlkin": "Owlfolk Lantern Arcanist",
	&"clockwork": "Clockwork Alchemist",
}

const DYE_PALETTES: Array[Dictionary] = [
	{ "name": "Storybook Default", "tint": Color(1.0, 1.0, 1.0, 1.0) },
	{ "name": "Moss & Parchment", "tint": Color(0.84, 0.96, 0.80, 1.0) },
	{ "name": "Oxblood & Slate", "tint": Color(1.0, 0.82, 0.84, 1.0) },
	{ "name": "Autumn Ochre", "tint": Color(1.0, 0.92, 0.76, 1.0) },
	{ "name": "Frostglass Teal", "tint": Color(0.80, 0.96, 1.0, 1.0) },
]

static var _inked_shader: Shader = null
static var _outline_shader: Shader = null
static var _char_outline_mat: ShaderMaterial = null
static var _env_outline_mat: ShaderMaterial = null
static var _tex_cache: Dictionary = {}


static func _ensure_loaded() -> void:
	if _inked_shader == null:
		_inked_shader = load(SHADER_INKED_PATH) as Shader
	if _outline_shader == null:
		_outline_shader = load(SHADER_OUTLINE_PATH) as Shader
	if _char_outline_mat == null and _outline_shader != null:
		_char_outline_mat = ShaderMaterial.new()
		_char_outline_mat.shader = _outline_shader
		_char_outline_mat.set_shader_parameter(&"outline_color", Color(0.11, 0.08, 0.08, 1.0))
		_char_outline_mat.set_shader_parameter(&"outline_width", 0.0052)
		_char_outline_mat.set_shader_parameter(&"wobble_strength", 0.14)
	if _env_outline_mat == null and _outline_shader != null:
		_env_outline_mat = ShaderMaterial.new()
		_env_outline_mat.shader = _outline_shader
		_env_outline_mat.set_shader_parameter(&"outline_color", Color(0.12, 0.09, 0.09, 1.0))
		_env_outline_mat.set_shader_parameter(&"outline_width", 0.010)
		_env_outline_mat.set_shader_parameter(&"wobble_strength", 0.18)


static func _get_tex(path: String) -> Texture2D:
	if _tex_cache.has(path):
		return _tex_cache[path] as Texture2D
	var tex: Texture2D = load(path) as Texture2D
	_tex_cache[path] = tex
	return tex


static func get_lineage_model_path(lineage_id: StringName) -> String:
	return str(LINEAGE_MODELS.get(lineage_id, LINEAGE_MODELS[&"battlewitch"]))


static func get_dye_tint(index: int) -> Color:
	var safe_idx: int = posmod(index, DYE_PALETTES.size())
	return DYE_PALETTES[safe_idx]["tint"] as Color


static func get_dye_name(index: int) -> String:
	var safe_idx: int = posmod(index, DYE_PALETTES.size())
	return str(DYE_PALETTES[safe_idx]["name"])


static func apply_inked_style(root_node: Node, is_character: bool, tint_override: Color = Color.WHITE) -> void:
	if root_node == null:
		return
	_ensure_loaded()
	if _inked_shader == null:
		return
	_apply_recursive(root_node, is_character, tint_override)


static func _apply_recursive(node: Node, is_character: bool, tint_override: Color) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null:
			var surf_count: int = mi.mesh.get_surface_count()
			for s: int in range(surf_count):
				var orig: Material = mi.get_active_material(s)
				if orig is StandardMaterial3D:
					mi.set_surface_override_material(
						s,
						_upgrade_std_material(orig as StandardMaterial3D, is_character, tint_override)
					)
	for child: Node in node.get_children():
		_apply_recursive(child, is_character, tint_override)


static func _upgrade_std_material(
	std: StandardMaterial3D,
	is_character: bool,
	tint_override: Color
) -> ShaderMaterial:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _inked_shader

	var mname: String = std.resource_name.to_lower()
	var col: Color = std.albedo_color
	var is_glow: bool = mname.contains("glow")
	var is_ink: bool = mname.contains("inkdark")
	var is_fabric: bool = mname.contains("fabric") or mname.contains("robe") or mname.contains("mushroomcap")

	if is_fabric and tint_override != Color.WHITE:
		col = col * tint_override

	mat.set_shader_parameter(&"albedo_color", col)
	mat.set_shader_parameter(&"shadow_color", Color(0.28, 0.24, 0.30, 1.0))
	mat.set_shader_parameter(&"ink_color", Color(0.13, 0.10, 0.10, 1.0))
	mat.set_shader_parameter(&"roughness_val", std.roughness)
	mat.set_shader_parameter(&"hatch_density", 0.52)
	mat.set_shader_parameter(&"hatch_strength", (0.36 if is_character else 0.30) if not is_glow else 0.0)
	mat.set_shader_parameter(&"paper_grain_strength", 0.05)
	mat.set_shader_parameter(&"rim_strength", (0.28 if is_character else 0.12) if not is_glow else 0.0)
	mat.set_shader_parameter(&"use_vertex_ao", not is_glow)

	if mname.contains("steel") or mname.contains("brass"):
		mat.set_shader_parameter(&"metallic_sheen", 0.68)

	if is_glow:
		var em: Color = std.emission if std.emission_enabled else col
		mat.set_shader_parameter(&"emission_color", em)
		mat.set_shader_parameter(&"emission_strength", 2.1)
	else:
		mat.set_shader_parameter(&"emission_color", Color.BLACK)
		mat.set_shader_parameter(&"emission_strength", 0.0)
		if not is_ink:
			mat.next_pass = _char_outline_mat if is_character else _env_outline_mat

	# Bind matte gouache textures by material name
	var base4: String = "res://assets/prototypes/textures_v4/"
	var base2: String = "res://assets/prototypes/textures/"
	if mname.contains("mushroomcap"):
		_bind_tex(mat, base4 + "gouache_mushroom_cap.png", 1.0, not is_character)
	elif mname.contains("fabricteal"):
		_bind_tex(mat, base4 + "gouache_fabric_teal.png", 1.0, false)
	elif mname.contains("fabricnavy"):
		_bind_tex(mat, base4 + "gouache_fabric_navy.png", 1.0, false)
	elif mname.contains("fabriccrimson"):
		_bind_tex(mat, base4 + "gouache_fabric_crimson.png", 1.2, false)
	elif mname.contains("fabricochre"):
		_bind_tex(mat, base4 + "gouache_fabric_ochre.png", 1.0, false)
	elif mname.contains("furcream"):
		_bind_tex(mat, base4 + "gouache_fur_cream.png", 1.5, false)
	elif mname.contains("steel"):
		_bind_tex(mat, base4 + "gouache_steel_brushed.png", 1.2, false)
	elif mname.contains("linen"):
		_bind_tex(mat, base4 + "gouache_linen_wraps.png", 1.4, false)
	elif mname.contains("leather"):
		_bind_tex(mat, base4 + "gouache_leather_worn.png", 1.2, false)
	elif mname.contains("shingles"):
		_bind_tex(mat, base2 + "roof_shingles_albedo.png", 0.45, true)
		mat.set_shader_parameter(&"albedo_color", Color(0.46, 0.50, 0.64, 1.0))
	elif mname.contains("planks") or mname.contains("wood"):
		_bind_tex(mat, base2 + "timber_planks_albedo.png", 0.55, true)
	elif mname.contains("naturalrock"):
		_bind_tex(mat, base4 + "gouache_cliff_rock.png", 0.36, true)
	elif mname.contains("foliagebright"):
		_bind_tex(mat, base4 + "gouache_grass_meadow.png", 0.52, true)
	elif mname.contains("stone") or mname.contains("basalt"):
		_bind_tex(mat, base2 + "carved_stone_albedo.png", 0.40, true)
	elif mname.contains("plaster"):
		_bind_tex(mat, base2 + "plaster_wall_albedo.png", 0.35, true)

	return mat


static func _bind_tex(mat: ShaderMaterial, path: String, scale: float, triplanar: bool) -> void:
	var tex: Texture2D = _get_tex(path)
	if tex != null:
		mat.set_shader_parameter(&"use_texture", true)
		mat.set_shader_parameter(&"albedo_tex", tex)
		mat.set_shader_parameter(&"tex_scale", scale)
		mat.set_shader_parameter(&"use_triplanar", triplanar)
