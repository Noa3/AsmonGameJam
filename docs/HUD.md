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

## Added later
- `MissionHud.attach(mission)` wires a mission scene (HUD, pause menu, goal from `objective_changed`, K.O. progress, checkpoint toast). Mission 1 calls it.
- `RewardChoice.open(self, &"iron_paladin")` then `await rc.chosen`: two parts side by side, saved and equipped at once, final.
- `Workshop`: slot list with standard part vs owned boss parts (max 4), colour swatches, 3D preview. Reachable from the main menu. Saves through SaveSystem.
- Controls: Settings > Controls. Keyboard/mouse and gamepad buttons can be rebound, conflicts swap, saved in settings.cfg (`Remap`). `MechInput.ensure_actions` now returns early when actions exist, so rebinding survives scene changes.
- Subtitles: `Objectives.subtitle("Kite", "text", duration)` from any scene (queued, respects the Subtitles setting), `Objectives.clear_subtitles()` when a cutscene is skipped. Lives in `SubtitleLayer`, no HUD needed.

## Not done yet
Resolution list, Workshop for changing the mech class, hooking `RewardChoice` after the boss (boss task calls it), `Settings.shake_scale()` in the camera.

Tests: `tests/run_ui_tests.gd`. Screenshot helpers: `tests/shot.gd`, `tests/shot2.gd` (need a display).
