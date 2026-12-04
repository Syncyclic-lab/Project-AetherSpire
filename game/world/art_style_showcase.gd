class_name ArtStyleShowcase
extends Node3D

const SHADER_CARTOON_PATH: String = "res://shaders/cartoon_wizard.gdshader"
const SHADER_OUTLINE_PATH: String = "res://shaders/cartoon_outline.gdshader"
const SIGIL_SCENE_PATH: String = "res://spells/vfx/ground_sigil.tscn"

const MODEL_HERO: String = "res://assets/prototypes/wizard_hero_v2.glb"
const MODEL_TIERS: String = "res://assets/prototypes/gear_tiers_showcase.glb"
const MODEL_COTTAGE: String = "res://assets/prototypes/storybook_cottage_tower.glb"
const MODEL_ARCH_PROPS: String = "res://assets/prototypes/rune_archway_and_props_v2.glb"
const MODEL_GOLEM: String = "res://assets/prototypes/arcane_golem_v2.glb"

const TEX_COBBLESTONE: String = "res://assets/prototypes/textures/cobblestone_albedo.png"
const TEX_SHINGLES: String = "res://assets/prototypes/textures/roof_shingles_albedo.png"
const TEX_PLANKS: String = "res://assets/prototypes/textures/timber_planks_albedo.png"
const TEX_STONE: String = "res://assets/prototypes/textures/carved_stone_albedo.png"
const TEX_PLASTER: String = "res://assets/prototypes/textures/plaster_wall_albedo.png"

var _cartoon_shader: Shader
var _outline_shader: Shader
var _tex_cobble: Texture2D
var _tex_shingles: Texture2D
var _tex_planks: Texture2D
var _tex_stone: Texture2D
var _tex_plaster: Texture2D
var _outline_mat: ShaderMaterial


func _ready() -> void:
	_cartoon_shader = load(SHADER_CARTOON_PATH) as Shader
	_outline_shader = load(SHADER_OUTLINE_PATH) as Shader
	_tex_cobble = load(TEX_COBBLESTONE) as Texture2D
	_tex_shingles = load(TEX_SHINGLES) as Texture2D
	_tex_planks = load(TEX_PLANKS) as Texture2D
	_tex_stone = load(TEX_STONE) as Texture2D
	_tex_plaster = load(TEX_PLASTER) as Texture2D

	_outline_mat = ShaderMaterial.new()
	_outline_mat.shader = _outline_shader
	_outline_mat.set_shader_parameter("outline_color", Color(0.10, 0.05, 0.16, 1.0))
	_outline_mat.set_shader_parameter("outline_width", 0.011)

	_build_atmosphere()
	_build_cobblestone_courtyard()
	_stage_prototypes()
	_build_cameras()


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
	env.ambient_light_sky_contribution = 0.42
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.92
	env.glow_enabled = true
	env.glow_intensity = 0.45
	env.glow_bloom = 0.12
	env.glow_hdr_threshold = 1.65
	env.fog_enabled = true
	env.fog_light_color = Color(0.68, 0.50, 0.68)
	env.fog_density = 0.004

	var world_env: WorldEnvironment = WorldEnvironment.new()
	world_env.name = "ShowcaseEnvironment"
	world_env.environment = env
	add_child(world_env)

	# Warm golden-hour key sunlight
	var key_light: DirectionalLight3D = DirectionalLight3D.new()
	key_light.name = "KeySunLight"
	key_light.light_color = Color(1.0, 0.91, 0.78)
	key_light.light_energy = 1.15
	key_light.shadow_enabled = true
	key_light.rotation_degrees = Vector3(-36.0, 34.0, 0.0)
	add_child(key_light)

	# Cool twilight violet fill light
	var fill_light: DirectionalLight3D = DirectionalLight3D.new()
	fill_light.name = "TwilightFillLight"
	fill_light.light_color = Color(0.52, 0.60, 0.96)
	fill_light.light_energy = 0.35
	fill_light.rotation_degrees = Vector3(-20.0, -142.0, 0.0)
	add_child(fill_light)


func _build_cobblestone_courtyard() -> void:
	var ground: MeshInstance3D = MeshInstance3D.new()
	ground.name = "CobblestonePlaza"
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(68.0, 68.0)
	ground.mesh = plane

	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _cartoon_shader
	mat.set_shader_parameter("albedo_color", Color(0.92, 0.86, 0.96, 1.0))
	mat.set_shader_parameter("shadow_tint", Color(0.32, 0.22, 0.48, 1.0))
	mat.set_shader_parameter("rim_strength", 0.15)
	mat.set_shader_parameter("roughness_val", 0.72)
	mat.set_shader_parameter("use_texture", true)
	mat.set_shader_parameter("albedo_tex", _tex_cobble)
	mat.set_shader_parameter("tex_scale", 0.42)
	mat.set_shader_parameter("use_triplanar", true)
	ground.material_override = mat
	add_child(ground)


func _stage_prototypes() -> void:
	# 1. Hero Wizard (3rd-person playable scale, facing -Z toward archway)
	var hero: Node3D = _spawn_glb(MODEL_HERO, "HeroWizard", Vector3(0.0, 0.0, 3.2), Vector3(0.0, 0.0, 0.0))
	if hero != null:
		_apply_cartoon_style(hero)

	# Spinning Arcane Ground Sigil beneath the Wizard's feet
	var sigil_packed: PackedScene = load(SIGIL_SCENE_PATH) as PackedScene
	if sigil_packed != null:
		var sigil: Node3D = sigil_packed.instantiate() as Node3D
		if sigil != null:
			sigil.name = "HeroGroundSigil"
			add_child(sigil)
			sigil.global_position = Vector3(0.0, 0.04, 3.2)
			if sigil.has_method("configure"):
				sigil.call("configure", Color(0.76, 0.34, 1.0), 1.55)

	# Warm purple-gold magic bounce light around the Wizard & Staff
	var magic_light: OmniLight3D = OmniLight3D.new()
	magic_light.name = "MagicBounceLight"
	magic_light.position = Vector3(0.45, 1.65, 2.35)
	magic_light.light_color = Color(0.84, 0.52, 1.0)
	magic_light.light_energy = 0.85
	magic_light.omni_range = 5.0
	add_child(magic_light)

	# 2. Carved Rune Stone Archway, Timber Crate, Iron-Banded Barrel & Crystals
	var arch: Node3D = _spawn_glb(MODEL_ARCH_PROPS, "RuneArchwayAndProps", Vector3(0.0, 0.0, -5.2), Vector3(0.0, 0.0, 0.0))
	if arch != null:
		_apply_cartoon_style(arch)

	# 3. Stylized Arcane Golem framed through the archway
	var golem: Node3D = _spawn_glb(MODEL_GOLEM, "ArcaneGolem", Vector3(0.0, 0.0, -8.8), Vector3(0.0, 180.0, 0.0))
	if golem != null:
		_apply_cartoon_style(golem)

	# 4. Flanking Whimsical Wizard Cottages & Spire Towers framing the cobblestone street
	var cottage_l: Node3D = _spawn_glb(MODEL_COTTAGE, "StorybookCottageLeft", Vector3(-7.4, 0.0, -3.2), Vector3(0.0, -116.0, 0.0))
	if cottage_l != null:
		_apply_cartoon_style(cottage_l)

	var cottage_r: Node3D = _spawn_glb(MODEL_COTTAGE, "StorybookCottageRight", Vector3(7.8, 0.0, -3.2), Vector3(0.0, 116.0, 0.0))
	if cottage_r != null:
		_apply_cartoon_style(cottage_r)

	# 5. 3-Tier Gear Progression Gallery (Apprentice -> Adept -> Mythic left-to-right)
	var tiers: Node3D = _spawn_glb(MODEL_TIERS, "GearTiersShowcase", Vector3(16.0, 0.0, 5.5), Vector3(0.0, 0.0, 0.0))
	if tiers != null:
		_apply_cartoon_style(tiers)

	var gallery_light: OmniLight3D = OmniLight3D.new()
	gallery_light.name = "GalleryLight"
	gallery_light.position = Vector3(16.0, 3.0, 8.6)
	gallery_light.light_color = Color(1.0, 0.94, 0.84)
	gallery_light.light_energy = 0.85
	gallery_light.omni_range = 9.0
	add_child(gallery_light)


func _build_cameras() -> void:
	# 1. Exact Third-Person Over-the-Shoulder Gameplay Framing (Concept Art #2 vibe)
	_add_camera(
		"ShowcaseCam_ThirdPerson",
		Vector3(1.15, 2.35, 6.75),
		Vector3(-0.10, 1.55, -4.5),
		54.0,
		true
	)

	# 2. Hero Wizard Front 3/4 Portrait Turnaround
	_add_camera(
		"ShowcaseCam_HeroClose",
		Vector3(1.55, 1.48, 0.55),
		Vector3(0.0, 1.08, 3.2),
		44.0,
		false
	)

	# 3. 3-Tier Gear Progression Showcase (Apprentice -> Adept -> Mythic)
	_add_camera(
		"ShowcaseCam_GearTiers",
		Vector3(16.0, 2.05, 11.4),
		Vector3(16.0, 1.35, 5.5),
		45.0,
		false
	)

	# 4. Storybook Cottage, Spire Tower, Rune Archway, Props & Golem Overview
	_add_camera(
		"ShowcaseCam_WorldProps",
		Vector3(4.8, 3.6, 3.8),
		Vector3(-2.4, 2.2, -4.8),
		52.0,
		false
	)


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
		push_warning("[ArtStyleShowcase] Failed to load GLB: " + path)
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.name = node_name
	add_child(inst)
	inst.position = pos
	inst.rotation_degrees = rot_deg
	return inst


func _apply_cartoon_style(node: Node) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null:
			var surf_count: int = mi.mesh.get_surface_count()
			for s: int in range(surf_count):
				var orig: Material = mi.get_active_material(s)
				if orig is StandardMaterial3D:
					var std: StandardMaterial3D = orig as StandardMaterial3D
					var upgraded: ShaderMaterial = _upgrade_material(std)
					mi.set_surface_override_material(s, upgraded)
	for child: Node in node.get_children():
		_apply_cartoon_style(child)


func _upgrade_material(std: StandardMaterial3D) -> ShaderMaterial:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _cartoon_shader

	var mname: String = std.resource_name.to_lower()
	var col: Color = std.albedo_color
	var is_glow: bool = mname.contains("glow")

	mat.set_shader_parameter("albedo_color", col)
	mat.set_shader_parameter("shadow_tint", Color(0.32, 0.22, 0.48, 1.0))
	mat.set_shader_parameter("rim_color", Color(1.0, 0.88, 0.65, 1.0))
	mat.set_shader_parameter("roughness_val", std.roughness)
	mat.set_shader_parameter("rim_strength", 0.36 if not is_glow else 0.12)

	if is_glow:
		var em_col: Color = std.emission if std.emission_enabled else col
		mat.set_shader_parameter("emission_color", em_col)
		mat.set_shader_parameter("emission_strength", 2.2)
	else:
		mat.set_shader_parameter("emission_color", Color.BLACK)
		mat.set_shader_parameter("emission_strength", 0.0)
		mat.next_pass = _outline_mat

	# Bind matching hand-painted procedural texture where appropriate
	if mname.contains("shingles"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _tex_shingles)
		mat.set_shader_parameter("tex_scale", 0.45)
	elif mname.contains("planks") or mname.contains("wood_dark"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _tex_planks)
		mat.set_shader_parameter("tex_scale", 0.55)
	elif mname.contains("stone"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _tex_stone)
		mat.set_shader_parameter("tex_scale", 0.40)
	elif mname.contains("plaster"):
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", _tex_plaster)
		mat.set_shader_parameter("tex_scale", 0.35)

	return mat
