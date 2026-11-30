class_name EnemyProfile
extends Resource

enum Faction {
	ARCANE_CONSTRUCT,
	BRAMBLE_THORN,
	CLOCKWORK_SYNTH,
	FROSTGLASS_KIN,
	CINDER_FORGED,
	ASTRAL_ABERRATION,
}

@export var id: StringName = &""
@export var display_name: String = ""
@export var family_id: StringName = &""
@export var faction: Faction = Faction.ARCANE_CONSTRUCT
@export var school_affinity: SpellData.School = SpellData.School.ASTRAL
@export var weak_school: SpellData.School = SpellData.School.TEMPEST
@export_range(1, 40) var base_level: int = 1
@export var max_hp: float = 180.0
@export var move_speed: float = 3.2
@export var attack_range: float = 4.0
@export var attack_damage: float = 14.0
@export var telegraph_sec: float = 0.85
@export var attack_cooldown_sec: float = 2.2
@export var xp_reward: int = 45
@export var gold_reward: int = 18
@export var primary_color: Color = Color(0.32, 0.34, 0.44, 1.0)
@export var accent_color: Color = Color(0.35, 0.85, 1.0, 1.0)
@export var scale_factor: float = 1.0
