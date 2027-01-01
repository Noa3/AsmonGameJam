# Audio system (GDD §11)

Autoload `Audio` (`game/src/audio/AudioHub.gd`) wires existing game signals to sound and owns the music.

- `MusicRules.gd` pure decision logic (states, intensity, stingers). Tested in `tests/run_audio_tests.gd`.
- `MusicDirector.gd` plays 5 synced stems per theme, cross-fades on the next bar, fades layers by intensity.
- `MusicSet.gd` one resource per mission: themes, BPM, stems. `MusicSet.default_set()` is mission 1.
- `SFXPool.gd` 32 voices, priority stealing (boss > player hit > player attack > mob), ±5 % pitch, variants `name_1..N`.
- `ThrusterAudio.gd` thruster loop on the player mech, pitch follows flight state and thrust.

## For other systems (no code change needed in audio)
- Boss fight: `Audio.set_situation({"boss_active": true, "boss_ap": 0.8})`; at the end set `boss_active` false and `victory` true.
- Cutscene: `Audio.set_situation({"cutscene": true})`. Menu/workshop: `{"menu": true}`. Defeat: `{"defeat": true}`.
- Parry: `Audio.music.rules.report_parry()` (plays sound + stinger). Kill: `Audio.music.rules.report_kill()` (stinger every 50).
- One-shot sound: `Audio.sfx(&"gel_repair", global_position)`; names are files in `assets/audio/sfx` (without `_N.wav`).
- Already automatic: hits (via HitFeedback), swings, steps, landing, boost/glide start, thruster, Gel repair, part damage.
- Volume buses: uses bus "Music" if present, else Master (settings screen can add buses later).
