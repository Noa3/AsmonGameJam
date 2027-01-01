# HUD, first-play hints and menus (GDD §9, §13)

All UI strings live in `game/src/ui/Loc.gd` (EN + DE, used through `tr()`/`Loc.t`). Language follows the OS, or the Settings choice.

## For mission code
- HUD: `var hud := MechHUD.new(); add_child(hud); hud.bind(mech, combat)` (call `bind` again after a mech swap).
- Pause menu: `add_child(PauseMenu.new())`. Signals `restart_requested`, `main_menu_requested` (defaults: reload scene / open MainMenu).
- Goal, sector, waypoint, toast: autoload `Objectives` (`set_sector`, `set_objective`, `set_progress`, `set_marker_node/position`, `toast`). Pass plain text or a `Loc` key.
- Bosses: any node in group `boss` with `ap`, `max_ap`, `boss_name`, `state` gets the boss bar after its entrance (BossBase works as is).
- MANA bar stays hidden until a mech has a `mana` property above 0.
- Camera shake: multiply by `Settings.shake_scale()` for the motion comfort option.
- Main menu: `scenes/ui/MainMenu.tscn`. Set `MainMenu.start_scene` or connect `start_requested(new_game)` to run the intro. It sets `Audio.set_situation({"menu": ...})`.

## Tips (HintSystem)
One at a time, only when useful, gone as soon as the player does the thing, shown once per install (reset by "New game" or in Settings): thrust (2 s falling without thrust), glide, boost, light attack (enemy within 30 m), heavy, repair.
The PARRY prompt shows for Klinge within 4 m of an enemy once an input action `parry` exists.

## Readability
Font ≥ 18, dark backing + outline on everything, 5 % safe margin, damage states use shapes (hatching, cross), not only color; colorblind palette in Settings.

## Not done yet
Key remapping, reward choice screen (2 parts side by side), Workshop UI, resolution list, cutscene subtitles (setting exists).

Tests: `tests/run_ui_tests.gd`. Screenshot helper: `tests/shot.gd` (needs a display).
