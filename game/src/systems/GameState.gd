extends Node
## Autoload "GameState". Minimal run state for Milestone 2.

signal ko_changed(count: int)

var ko_count: int = 0

func add_ko() -> void:
	ko_count += 1
	ko_changed.emit(ko_count)

func reset() -> void:
	ko_count = 0
	ko_changed.emit(ko_count)
