class_name CharacterHDShowcase
extends Node3D

const SHADER_CARTOON_PATH: String = "res://shaders/cartoon_wizard.gdshader"
const SHADER_OUTLINE_PATH: String = "res://shaders/cartoon_outline.gdshader"
const SIGIL_SCENE_PATH: String = "res://spells/vfx/ground_sigil.tscn"

const MODEL_HERO_V3: String = "res://assets/prototypes/wizard_hero_v3.glb"
const MODEL_ELARA_V3: String = "res://assets/prototypes/wizard_companion_elara_v3.glb"
const MODEL_GOLEM_V3: String = "res://assets/prototypes/arcane_golem_v3.glb"
const MODEL_COTTAGE: String = "res://assets/prototypes/storybook_cottage_tower.glb"
const MODEL_ARCH_PROPS: String = "res://assets/prototypes/rune_archway_and_props_v2.glb"

var _cartoon_shader: Shader
var _outline_shader: Shader
var _char_outline_mat: ShaderMaterial
var _env_outline_mat: ShaderMaterial
var _textures: Dictionary = {}


func _ready() -> void:
	_cartoon_shader = load(SHADER_CARTOON_PATH) as Shader
	_outline_shader = load(SHADER_OUTLINE_PATH) as Shader

	# Thin crisp ink outline for high-def characters (preserves fine fingers, buckles, filigree!)
	_char_outline_mat = ShaderMaterial.new()
	_char_outline_mat.shader = _outline_shader
	_char_outline_mat.set_shader_parameter("outline_color", Color(0.11, 0.05, 0.17, 1.0))
	_char_outline_mat.set_shader_parameter("outline_width", 0.0042)

	# Standard bold ink outline for buildings & stone props
	_env_outline_mat = ShaderMaterial.new()
	_env_outline_mat.shader = _outline_shader
	_env_outline_mat.set_shader_parameter("outline_color", Color(0.10, 0.05, 0.16, 1.0))
	_env_outline_mat.set_shader_parameter("outline_width", 0.010)

	_load_textures()
	_build_atmosphere()
	_build_courtyard_ground()
	_stage_characters_and_world()
	_build_cameras()


func _load_textures() -> void:
	var base: String = "res://assets/prototypes/textures/"
	var names: Array[String] = [
		"cobblestone_albedo.png",
		"roof_shingles_albedo.png",
		"timber_planks_albedo.png",
		"carved_stone_albedo.png",
		"plaster_wall_albedo.png",
		"robe_ornate_purple_albedo.png",
		"robe_ornate_purple_normal.png",
		"robe_ornate_azure_albedo.png",
		"robe_ornate_azure_normal.png",
		"starry_lining_albedo.png",
		"leather_stitched_albedo.png",
		"leather_stitched_normal.png",
		"gold_filigree_albedo.png",
		"gold_filigree_normal.png",
		"grimoire_pages_albedo.png",
		"runestone_armor_albedo.png",
		"runestone_armor_normal.png",
	]
	for fn: String in names:
		_textures[fn] = load(base + fn) as Texture2D


func _build_atmosphere() -> void:
	var env: Environment = Environment.new()
	var sky: Sky = Sky.new()
	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.16, 0.12, 0.38)
	sky_mat.sky_horizon_color = Color(0.84, 0.56, 0.52)
	sky_mat.ground_bottom_color = Color(0.14, 0.10, 0.26)
	sky_mat.ground_horizon_color = Color(0.56, 0.42, 0.56)
	sky_mat.sun_angle_max = 22.0
	sky.sky_material = sky_mat

	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.44
	env.ambient_light_energy = 0.46
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.94
	env.glow_enabled = true
	env.glow_intensity = 0.44
	env.glow_bloom = 0.11
	env.glow_hdr_threshold = 1.65
	env.fog_enabled = true
	env.fog_light_color = Color(0.68, 0.50, 0.68)
	env.fog_density = 0.0035

	var world_env: WorldEnvironment = WorldEnvironment.new()
	world_env.name = "HDShowcaseEnv"
	world_env.environment = env
	add_child(world_env)

	var key_light: DirectionalLight3D = DirectionalLight3D.new()
	key_light.name = "KeySun"
	key_light.light_color = Color(1.0, 0.92, 0.80)
	key_light.light_energy = 1.18
	key_light.shadow_enabled = true
	key_light.rotation_degrees = Vector3(-34.0, 32.0, 0.0)
	add_child(key_light)

	var fill_light: DirectionalLight3D = DirectionalLight3D.new()
	fill_light.name = "RimFill"
	fill_light.light_color = Color(0.56, 0.66, 1.0)
	fill_light.light_energy = 0.42
	fill_light.rotation_degrees = Vector3(-18.0, -144.0, 0.0)
	add_child(fill_light)


func _build_courtyard_ground() -> void:
	var ground: MeshInstance3D = MeshInstance3D.new()
	ground.name = "CobblestonePlaza"
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(72.0, 72.0)
	ground.mesh = plane

	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _cartoon_shader
	mat.set_shader_parameter("albedo_color", Color(0.92, 0.86, 0.96, 1.0))
	mat.set_shader_parameter("shadow_tint", Color(0.32, 0.22, 0.48, 1.0))
	mat.set_shader_parameter("rim_strength", 0.14)
	mat.set_shader_parameter("roughness_val", 0.72)
	mat.set_shader_parameter("use_texture", true)
	mat.set_shader_parameter("albedo_tex", _textures.get("cobblestone_albedo.png") as Texture2D)
	mat.set_shader_parameter("tex_scale", 0.42)
	mat.set_shader_parameter("use_triplanar", true)
	ground.material_override = mat
	add_child(ground)


func _stage_characters_and_world() -> void:
	# 1. Hero Wizard v3 (3rd-person playable hero facing -Z toward courtyard)
	var hero: Node3D = _spawn_glb(MODEL_HERO_V3, "HeroWizardV3", Vector3(0.0, 0.0, 3.2), Vector3(0.0, 0.0, 0.0))
	if hero != null:
		_apply_hd_materials(hero, true)

	var sigil_packed: PackedScene = load(SIGIL_SCENE_PATH) as PackedScene
	if sigil_packed != null:
		var sigil: Node3D = sigil_packed.instantiate() as Node3D
		if sigil != null:
			add_child(sigil)
			sigil.global_position = Vector3(0.0, 0.04, 3.2)
			if sigil.has_method("configure"):
				sigil.call("configure", Color(0.76, 0.34, 1.0), 1.55)

	# Soft key portrait fill light in front of Hero for crisp facial lighting
	var hero_fill: OmniLight3D = OmniLight3D.new()
	hero_fill.position = Vector3(0.9, 1.65, 1.45)
	hero_fill.light_color = Color(1.0, 0.94, 0.84)
	hero_fill.light_energy = 0.72
	hero_fill.omni_range = 5.0
	add_child(hero_fill)

	# 2. Companion Scholar Elara v3 (staged cleanly in sunlit plaza alcove at x = 10.5)
	var elara: Node3D = _spawn_glb(MODEL_ELARA_V3, "CompanionElaraV3", Vector3(10.5, 0.0, 3.2), Vector3(0.0, 0.0, 0.0))
	if elara != null:
		_apply_hd_materials(elara, true)

	var elara_fill: OmniLight3D = OmniLight3D.new()
	elara_fill.position = Vector3(11.3, 1.65, 1.6)
	elara_fill.light_color = Color(1.0, 0.95, 0.86)
	elara_fill.light_energy = 0.78
	elara_fill.omni_range = 5.5
	add_child(elara_fill)

	# 3. Arcane Golem v3 (framed through the carved stone archway AND close-up portrait)
	var golem: Node3D = _spawn_glb(MODEL_GOLEM_V3, "ArcaneGolemV3", Vector3(0.0, 0.0, -8.4), Vector3(0.0, 180.0, 0.0))
	if golem != null:
		_apply_hd_materials(golem, true)

	var golem_fill: OmniLight3D = OmniLight3D.new()
	golem_fill.position = Vector3(1.1, 1.9, -6.4)
	golem_fill.light_color = Color(0.84, 0.94, 1.0)
	golem_fill.light_energy = 0.85
	golem_fill.omni_range = 6.0
	add_child(golem_fill)

	# 4. World backdrop (Archway + Flanking Crooked Cottages)
	var arch: Node3D = _spawn_glb(MODEL_ARCH_PROPS, "RuneArchway", Vector3(0.0, 0.0, -5.0), Vector3(0.0, 0.0, 0.0))
	if arch != null:
		_apply_hd_materials(arch, false)

	var cot_l: Node3D = _spawn_glb(MODEL_COTTAGE, "CottageLeft", Vector3(-7.4, 0.0, -3.2), Vector3(0.0, -116.0, 0.0))
	if cot_l != null:
		_apply_hd_materials(cot_l, false)

	var cot_r: Node3D = _spawn_glb(MODEL_COTTAGE, "CottageRight", Vector3(7.8, 0.0, -3.2), Vector3(0.0, 116.0, 0.0))
	if cot_r != null:
		_apply_hd_materials(cot_r, false)


func _build_cameras() -> void:
	# 1. Hero Wizard v3 Front 3/4 Full-Body Portrait (full staff tip to curled boots)
	_add_camera("Cam_HeroFront", Vector3(1.62, 1.46, 0.25), Vector3(0.0, 1.18, 3.2), 46.0, true)

	# 2. Exact 3rd-Person Over-the-Shoulder Gameplay View behind Hero Wizard v3
	_add_camera("Cam_HeroThirdPerson", Vector3(1.08, 2.28, 6.45), Vector3(-0.08, 1.48, -4.5), 52.0, false)

	# 3. Companion Scholar Elara v3 Front 3/4 Full-Body Portrait (full lantern staff to boots)
	_add_camera("Cam_ElaraFront", Vector3(12.0, 1.34, 0.45), Vector3(10.5, 1.10, 3.2), 45.0, false)

	# 4. Arcane Golem v3 Front 3/4 Full-Body Portrait
	_add_camera("Cam_GolemFront", Vector3(-1.55, 1.55, -5.25), Vector3(0.0, 1.25, -8.4), 45.0, false)


func _add_camera(cam_name: String, pos: Vector3, target: Vector3, fov_deg: float, is_current: bool) -> Camera3D:
	var cam: Camera3D = Camera3D.new()
	cam.name = cam_name
	cam.fov = fov_deg
	add_child(cam)
	cam.look_at_from_position(pos, target, Vector3.UP)
	cam.current = is_current
	return cam


func _spawn_glb(path: String, node_name: String, pos: Vector3, rot_deg: Vector3) -> Node3D:
	var packed: PackedScene = load(path) as PackedScene
	if packed == null:
		push_warning("[CharacterHDShowcase] Failed to load: " + path)
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.name = node_name
	add_child(inst)
	inst.position = pos
	inst.rotation_degrees = rot_deg
	return inst


func _apply_hd_materials(node: Node, is_character: bool) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null:
			for s: int in range(mi.mesh.get_surface_count()):
				var orig: Material = mi.get_active_material(s)
				if orig is StandardMaterial3D:
					mi.set_surface_override_material(s, _upgrade_mat(orig as StandardMaterial3D, is_character))
	for child: Node in node.get_children():
		_apply_hd_materials(child, is_character)


func _upgrade_mat(std: StandardMaterial3D, is_character: bool) -> ShaderMaterial:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _cartoon_shader
	var mname: String = std.resource_name.to_lower()
	var col: Color = std.albedo_color
	var is_glow: bool = mname.contains("glow")
	var is_eye: bool = mname.contains("eye")

	mat.set_shader_parameter("albedo_color", col)
	mat.set_shader_parameter("shadow_tint", Color(0.32, 0.22, 0.48, 1.0))
	mat.set_shader_parameter("rim_color", Color(1.0, 0.88, 0.65, 1.0))
	mat.set_shader_parameter("roughness_val", std.roughness)
	mat.set_shader_parameter("rim_strength", 0.34 if (not is_glow and not is_eye) else 0.08)
	mat.set_shader_parameter("use_vertex_ao", is_character and not is_glow and not is_eye)

	if is_glow:
		var em: Color = std.emission if std.emission_enabled else col
		mat.set_shader_parameter("emission_color", em)
		mat.set_shader_parameter("emission_strength", 2.2)
	else:
		mat.set_shader_parameter("emission_color", Color.BLACK)
		mat.set_shader_parameter("emission_strength", 0.0)
		if not is_eye:
			mat.next_pass = _char_outline_mat if is_character else _env_outline_mat

	# Bind 1024x1024 UV-mapped Albedo + Normal maps for HD Character Materials!
	if mname.contains("robe_purple"):
		_bind_uv_pbr(mat, "robe_ornate_purple_albedo.png", "robe_ornate_purple_normal.png", 1.0, 0.95)
	elif mname.contains("robe_azure"):
		_bind_uv_pbr(mat, "robe_ornate_azure_albedo.png", "robe_ornate_azure_normal.png", 1.0, 0.95)
	elif mname.contains("starry"):
		_bind_uv_pbr(mat, "starry_lining_albedo.png", "", 1.0, 0.0)
	elif mname.contains("char_leather"):
		_bind_uv_pbr(mat, "leather_stitched_albedo.png", "leather_stitched_normal.png", 1.2, 0.85)
	elif mname.contains("char_gold"):
		_bind_uv_pbr(mat, "gold_filigree_albedo.png", "gold_filigree_normal.png", 1.4, 0.90)
	elif mname.contains("char_parchment"):
		_bind_uv_pbr(mat, "grimoire_pages_albedo.png", "", 1.0, 0.0)
	elif mname.contains("runestone"):
		_bind_uv_pbr(mat, "runestone_armor_albedo.png", "runestone_armor_normal.png", 0.9, 1.05)
	elif mname.contains("shingles"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _textures.get("roof_shingles_albedo.png") as Texture2D)
		mat.set_shader_parameter("tex_scale", 0.45)
		mat.set_shader_parameter("use_triplanar", true)
	elif mname.contains("planks") or mname.contains("wood_dark"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _textures.get("timber_planks_albedo.png") as Texture2D)
		mat.set_shader_parameter("tex_scale", 0.55)
		mat.set_shader_parameter("use_triplanar", true)
	elif mname.contains("stone"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _textures.get("carved_stone_albedo.png") as Texture2D)
		mat.set_shader_parameter("tex_scale", 0.40)
		mat.set_shader_parameter("use_triplanar", true)
	elif mname.contains("plaster"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _textures.get("plaster_wall_albedo.png") as Texture2D)
		mat.set_shader_parameter("tex_scale", 0.35)
		mat.set_shader_parameter("use_triplanar", true)

	return mat


func _bind_uv_pbr(mat: ShaderMaterial, albedo_key: String, normal_key: String, scale: float, norm_str: float) -> void:
	var alb: Texture2D = _textures.get(albedo_key, null) as Texture2D
	if alb != null:
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", alb)
		mat.set_shader_parameter("tex_scale", scale)
		mat.set_shader_parameter("use_triplanar", false)
	if normal_key != "":
		var nrm: Texture2D = _textures.get(normal_key, null) as Texture2D
		if nrm != null:
			mat.set_shader_parameter("use_normal_map", true)
			mat.set_shader_parameter("normal_tex", nrm)
			mat.set_shader_parameter("normal_strength", norm_str)
