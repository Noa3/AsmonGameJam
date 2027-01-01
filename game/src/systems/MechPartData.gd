class_name MechPartData
extends Resource
## One inventory part (GDD §5.2.2). Stats class lives in MechPartStats.gd.

enum SlotType { HELM, TORSO, L_SHOULDER, R_SHOULDER, L_ARM, R_ARM, L_LEG, R_LEG }
enum MechClass { KLINGE, FALKE, BASTION }
enum Rarity { GREY, BLUE, GOLD }

@export var part_id: StringName
@export var display_name: StringName
@export var slot: SlotType
@export var mech_class: MechClass
@export var rarity: Rarity
@export var mesh: Mesh
@export var skin: Skin
@export var stats: MechPartStats
@export var lore: String
@export var ability_id: StringName   ## boss parts only: works while this part is equipped
