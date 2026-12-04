class_name InkedStorybookShowcase
extends Node3D

const SHADER_INKED_PATH: String = "res://shaders/inked_storybook.gdshader"
const SHADER_OUTLINE_PATH: String = "res://shaders/inked_outline.gdshader"

const MODEL_SPOREKIN: String = "res://assets/prototypes/v4/lineage_sporekin_v4.glb"
const MODEL_BATTLEWITCH: String = "res://assets/prototypes/v4/lineage_battlewitch_v4.glb"
const MODEL_OWLKIN: String = "res://assets/prototypes/v4/lineage_owlkin_v4.glb"
const MODEL_CLOCKWORK: String = "res://assets/prototypes/v4/lineage_clockwork_v4.glb"
const MODEL_COTTAGE: String = "res://assets/prototypes/storybook_cottage_tower.glb"
const MODEL_ARCH_PROPS: String = "res://assets/prototypes/rune_archway_and_props_v2.glb"

var _inked_shader: Shader
var _outline_shader: Shader
var _char_outline: ShaderMaterial
var _env_outline: ShaderMaterial
var _tex: Dictionary = {}


func _ready() -> void:
	_inked_shader = load(SHADER_INKED_PATH) as Shader
	_outline_shader = load(SHADER_OUTLINE_PATH) as Shader

	_char_outline = ShaderMaterial.new()
	_char_outline.shader = _outline_shader
	_char_outline.set_shader_parameter("outline_color", Color(0.11, 0.08, 0.08, 1.0))
	_char_outline.set_shader_parameter("outline_width", 0.0052)
	_char_outline.set_shader_parameter("wobble_strength", 0.14)

	_env_outline = ShaderMaterial.new()
	_env_outline.shader = _outline_shader
	_env_outline.set_shader_parameter("outline_color", Color(0.12, 0.09, 0.09, 1.0))
	_env_outline.set_shader_parameter("outline_width", 0.011)
	_env_outline.set_shader_parameter("wobble_strength", 0.18)

	_load_textures()
	_build_parchment_atmosphere()
	_build_storybook_ground()
	_stage_dual_turntables_and_courtyard()
	_build_cameras()


func _load_textures() -> void:
	var base4: String = "res://assets/prototypes/textures_v4/"
	for fn: String in [
		"gouache_fabric_navy.png",
		"gouache_fabric_teal.png",
		"gouache_fabric_crimson.png",
		"gouache_fabric_ochre.png",
		"gouache_mushroom_cap.png",
		"gouache_fur_cream.png",
		"gouache_steel_brushed.png",
		"gouache_linen_wraps.png",
		"gouache_leather_worn.png",
		"gouache_cobble_storybook.png",
	]:
		_tex[fn] = load(base4 + fn) as Texture2D

	var base2: String = "res://assets/prototypes/textures/"
	for fn: String in [
		"roof_shingles_albedo.png",
		"timber_planks_albedo.png",
		"carved_stone_albedo.png",
		"plaster_wall_albedo.png",
	]:
		_tex[fn] = load(base2 + fn) as Texture2D


func _build_parchment_atmosphere() -> void:
	var env: Environment = Environment.new()
	var sky: Sky = Sky.new()
	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	# Warm storybook parchment-and-sage-afternoon sky (NO neon disco glow!)
	sky_mat.sky_top_color = Color(0.72, 0.77, 0.74)
	sky_mat.sky_horizon_color = Color(0.94, 0.90, 0.80)
	sky_mat.ground_bottom_color = Color(0.78, 0.74, 0.64)
	sky_mat.ground_horizon_color = Color(0.92, 0.88, 0.78)
	sky_mat.sun_angle_max = 20.0
	sky.sky_material = sky_mat

	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.50
	env.ambient_light_energy = 0.56
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.96
	env.glow_enabled = true
	env.glow_intensity = 0.32
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 1.85
	env.fog_enabled = true
	env.fog_light_color = Color(0.92, 0.88, 0.78)
	env.fog_density = 0.003

	var world_env: WorldEnvironment = WorldEnvironment.new()
	world_env.name = "StorybookEnvironment"
	world_env.environment = env
	add_child(world_env)

	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.name = "WarmAfternoonSun"
	sun.light_color = Color(1.0, 0.95, 0.84)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-38.0, 34.0, 0.0)
	add_child(sun)

	var fill: DirectionalLight3D = DirectionalLight3D.new()
	fill.name = "SoftSageFill"
	fill.light_color = Color(0.78, 0.84, 0.82)
	fill.light_energy = 0.34
	fill.rotation_degrees = Vector3(-16.0, -142.0, 0.0)
	add_child(fill)


func _build_storybook_ground() -> void:
	# 1. Warm parchment studio floor for the 4 side-by-side Front+Back character sheets (z > 10)
	var studio_floor: MeshInstance3D = MeshInstance3D.new()
	studio_floor.name = "ParchmentStudioFloor"
	var p1: PlaneMesh = PlaneMesh.new()
	p1.size = Vector2(96.0, 36.0)
	studio_floor.mesh = p1
	studio_floor.position = Vector3(18.0, 0.0, 22.0)

	var smat: ShaderMaterial = ShaderMaterial.new()
	smat.shader = _inked_shader
	smat.set_shader_parameter("albedo_color", Color(0.84, 0.79, 0.69, 1.0))
	smat.set_shader_parameter("shadow_color", Color(0.56, 0.52, 0.44, 1.0))
	smat.set_shader_parameter("hatch_strength", 0.22)
	smat.set_shader_parameter("paper_grain_strength", 0.08)
	smat.set_shader_parameter("use_vertex_ao", false)
	studio_floor.material_override = smat
	add_child(studio_floor)

	# 2. Muted storybook cobblestone plaza for the 3rd-person gameplay shot (z <= 8)
	var plaza: MeshInstance3D = MeshInstance3D.new()
	plaza.name = "StorybookCobblePlaza"
	var p2: PlaneMesh = PlaneMesh.new()
	p2.size = Vector2(56.0, 44.0)
	plaza.mesh = p2
	plaza.position = Vector3(0.0, 0.0, -10.0)

	var cmat: ShaderMaterial = ShaderMaterial.new()
	cmat.shader = _inked_shader
	cmat.set_shader_parameter("albedo_color", Color(0.96, 0.94, 0.90, 1.0))
	cmat.set_shader_parameter("shadow_color", Color(0.42, 0.39, 0.36, 1.0))
	cmat.set_shader_parameter("hatch_strength", 0.36)
	cmat.set_shader_parameter("use_texture", true)
	cmat.set_shader_parameter("albedo_tex", _tex.get("gouache_cobble_storybook.png") as Texture2D)
	cmat.set_shader_parameter("tex_scale", 0.38)
	cmat.set_shader_parameter("use_triplanar", true)
	cmat.set_shader_parameter("use_vertex_ao", false)
	plaza.material_override = cmat
	add_child(plaza)


func _stage_dual_turntables_and_courtyard() -> void:
	# Dual Front + Back Showcase Bays along X (at z = 20.0 on warm parchment floor)
	var bays: Array[Array] = [
		[MODEL_SPOREKIN, "Sporekin", 0.0],
		[MODEL_BATTLEWITCH, "BattleWitch", 12.0],
		[MODEL_OWLKIN, "Owlkin", 24.0],
		[MODEL_CLOCKWORK, "Clockwork", 36.0],
	]
	for bay: Array in bays:
		var path: String = str(bay[0])
		var tag: String = str(bay[1])
		var x0: float = float(bay[2])
		# Left copy: Front 3/4 facing camera at +Z (so rotate Y = 160 deg from -Z)
		var front: Node3D = _spawn_glb(path, "%s_Front" % tag, Vector3(x0 - 1.05, 0.0, 20.0), Vector3(0.0, 162.0, 0.0))
		if front != null:
			_apply_inked_style(front, true)
		# Right copy: Back 3/4 showing 3rd-person back silhouette (rotate Y = -24 deg)
		var back: Node3D = _spawn_glb(path, "%s_Back" % tag, Vector3(x0 + 1.05, 0.0, 20.0), Vector3(0.0, -24.0, 0.0))
		if back != null:
			_apply_inked_style(back, true)

	# 5th Shot: Live 3rd-Person Inked Storybook Courtyard Gameplay Scene!
	var bw_hero: Node3D = _spawn_glb(MODEL_BATTLEWITCH, "PlayableBattleWitch", Vector3(-0.35, 0.0, 3.0), Vector3(0.0, 0.0, 0.0))
	if bw_hero != null:
		_apply_inked_style(bw_hero, true)

	var spore_ally: Node3D = _spawn_glb(MODEL_SPOREKIN, "SporekinCompanion", Vector3(1.45, 0.0, 1.35), Vector3(0.0, -18.0, 0.0))
	if spore_ally != null:
		_apply_inked_style(spore_ally, true)

	var arch: Node3D = _spawn_glb(MODEL_ARCH_PROPS, "InkedArchway", Vector3(0.0, 0.0, -5.2), Vector3(0.0, 0.0, 0.0))
	if arch != null:
		_apply_inked_style(arch, false)

	var cot_l: Node3D = _spawn_glb(MODEL_COTTAGE, "InkedCottageL", Vector3(-7.4, 0.0, -3.2), Vector3(0.0, -116.0, 0.0))
	if cot_l != null:
		_apply_inked_style(cot_l, false)

	var cot_r: Node3D = _spawn_glb(MODEL_COTTAGE, "InkedCottageR", Vector3(7.8, 0.0, -3.2), Vector3(0.0, 116.0, 0.0))
	if cot_r != null:
		_apply_inked_style(cot_r, false)


func _build_cameras() -> void:
	_add_camera("Cam_Sporekin", Vector3(0.0, 0.95, 23.4), Vector3(0.0, 0.78, 20.0), 42.0, true)
	_add_camera("Cam_BattleWitch", Vector3(12.0, 1.25, 24.4), Vector3(12.0, 1.08, 20.0), 44.0, false)
	_add_camera("Cam_Owlkin", Vector3(24.0, 1.15, 24.0), Vector3(24.0, 0.96, 20.0), 44.0, false)
	_add_camera("Cam_Clockwork", Vector3(36.0, 1.20, 24.3), Vector3(36.0, 1.04, 20.0), 44.0, false)
	_add_camera("Cam_ThirdPersonWorld", Vector3(0.95, 2.25, 6.45), Vector3(0.10, 1.35, -4.2), 52.0, false)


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
		push_warning("[InkedStorybookShowcase] Failed to load: " + path)
		return null
	var inst: Node3D = packed.instantiate() as Node3D
	if inst == null:
		return null
	inst.name = node_name
	add_child(inst)
	inst.position = pos
	inst.rotation_degrees = rot_deg
	return inst


func _apply_inked_style(node: Node, is_char: bool) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node as MeshInstance3D
		if mi.mesh != null:
			for s: int in range(mi.mesh.get_surface_count()):
				var orig: Material = mi.get_active_material(s)
				if orig is StandardMaterial3D:
					mi.set_surface_override_material(s, _upgrade_mat(orig as StandardMaterial3D, is_char))
	for child: Node in node.get_children():
		_apply_inked_style(child, is_char)


func _upgrade_mat(std: StandardMaterial3D, is_char: bool) -> ShaderMaterial:
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = _inked_shader
	var mname: String = std.resource_name.to_lower()
	var col: Color = std.albedo_color
	var is_glow: bool = mname.contains("glow")
	var is_ink: bool = mname.contains("inkdark")

	mat.set_shader_parameter("albedo_color", col)
	mat.set_shader_parameter("shadow_color", Color(0.30, 0.25, 0.27, 1.0))
	mat.set_shader_parameter("ink_color", Color(0.11, 0.08, 0.08, 1.0))
	mat.set_shader_parameter("roughness_val", std.roughness)
	mat.set_shader_parameter("hatch_density", 0.44)
	mat.set_shader_parameter("hatch_strength", 0.52 if not is_glow else 0.0)
	mat.set_shader_parameter("paper_grain_strength", 0.065)
	mat.set_shader_parameter("use_vertex_ao", is_char and not is_glow)

	if mname.contains("steel") or mname.contains("brass"):
		mat.set_shader_parameter("metallic_sheen", 0.72)

	if is_glow:
		var em: Color = std.emission if std.emission_enabled else col
		mat.set_shader_parameter("emission_color", em)
		mat.set_shader_parameter("emission_strength", 2.0)
	else:
		mat.set_shader_parameter("emission_color", Color.BLACK)
		mat.set_shader_parameter("emission_strength", 0.0)
		if not is_ink:
			mat.next_pass = _char_outline if is_char else _env_outline

	# Bind matte gouache textures
	if mname.contains("mushroomcap"):
		_bind_tex(mat, "gouache_mushroom_cap.png", 1.0, false)
	elif mname.contains("fabricteal"):
		_bind_tex(mat, "gouache_fabric_teal.png", 1.0, false)
	elif mname.contains("fabricnavy"):
		_bind_tex(mat, "gouache_fabric_navy.png", 1.0, false)
	elif mname.contains("fabriccrimson"):
		_bind_tex(mat, "gouache_fabric_crimson.png", 1.2, false)
	elif mname.contains("fabricochre"):
		_bind_tex(mat, "gouache_fabric_ochre.png", 1.0, false)
	elif mname.contains("furcream"):
		_bind_tex(mat, "gouache_fur_cream.png", 1.6, false)
	elif mname.contains("steel"):
		_bind_tex(mat, "gouache_steel_brushed.png", 1.2, false)
	elif mname.contains("linen"):
		_bind_tex(mat, "gouache_linen_wraps.png", 1.4, false)
	elif mname.contains("leather"):
		_bind_tex(mat, "gouache_leather_worn.png", 1.2, false)
	elif mname.contains("shingles"):
		_bind_tex(mat, "roof_shingles_albedo.png", 0.45, true)
		mat.set_shader_parameter("albedo_color", Color(0.46, 0.50, 0.64, 1.0))
	elif mname.contains("planks") or mname.contains("wood_dark"):
		_bind_tex(mat, "timber_planks_albedo.png", 0.55, true)
	elif mname.contains("stone"):
		_bind_tex(mat, "carved_stone_albedo.png", 0.40, true)
		mat.set_shader_parameter("albedo_color", Color(0.76, 0.74, 0.70, 1.0))
	elif mname.contains("plaster"):
		_bind_tex(mat, "plaster_wall_albedo.png", 0.35, true)

	return mat


func _bind_tex(mat: ShaderMaterial, key: String, scale: float, triplanar: bool) -> void:
	var t: Texture2D = _tex.get(key, null) as Texture2D
	if t != null:
		mat.set_shader_parameter("use_texture", true)
		mat.set_shader_parameter("albedo_tex", t)
		mat.set_shader_parameter("tex_scale", scale)
		mat.set_shader_parameter("use_triplanar", triplanar)
