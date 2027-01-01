# Audio credits and provenance (AEGIS)

Jam rule: list of all AI tools; streamable content only. Nothing here is sampled, ripped or licensed from third parties.

| Files | Origin | License |
|---|---|---|
| `sfx/*.wav` (30 effects) | Synthesized from scratch (noise, sine/saw oscillators, filters) by `tools/audio/gen_sfx.py`, written with Claude Code (Anthropic). Deterministic (fixed seed). | CC0 / public domain, owned by the project |
| `music/*_<stem>.ogg`, `stinger_*.ogg`, `cue_*.ogg` | Composed procedurally (chord progressions, patterns, synth voices) by `tools/audio/gen_music.py`, written with Claude Code (Anthropic). Placeholder-quality original composition. | CC0 / public domain, owned by the project |

AI tools used for audio so far: **Claude Code (Anthropic)** only, to write the generator scripts. No generative audio model, no paid service.

## Optional later pass (not used yet)
ACE-Step 1.5 (local, `/mnt/Volume/ACE-Step`, code and weights MIT) could produce richer full-mix themes for hangar, cutscenes and boss. If used: record prompt, seed and model version here, and keep the generated files under `music/ai/`.

Regenerate everything: `python3 tools/audio/gen_sfx.py && python3 tools/audio/gen_music.py` (needs numpy and ffmpeg).

## AI-generated candidates (ACE-Step 1.5, local)
| File | Tool / model | Prompt | Seed | License |
|---|---|---|---|---|
| `music/ai/boss_ai_candidate.ogg` | ACE-Step 1.5, `acestep-v15-turbo`, no LM, instrumental, 150 BPM, D minor, 64 s (`tools/audio/acestep_gen.py`) | "epic orchestral boss battle, driving taiko and low brass ostinato, aggressive staccato strings, choir stabs, dark heroic mecha anime action, intense and relentless, instrumental" | 1313 | Code and weights MIT. Not yet used in the game; awaiting Noa's listening approval. |
| `music/ai/boss_ai_v2_candidate.ogg` | ACE-Step 1.5 `acestep-v15-turbo`, no LM, instrumental, 140 BPM, E minor, 64 s | "modern cinematic hybrid action score, tight and crisp, punchy sidechained sub bass, hard-hitting industrial drums, sharp staccato synth ostinato, distorted metallic percussion, dark cold minor key, aggressive, tense, AAA game boss fight, trailer impact hits, instrumental" | 2077 | MIT. Not used in the game yet. (v1 was rejected by Noa: too cheap-RPG and too cheerful.) |
| `music/ai/boss_ai_v3_candidate.ogg` | ACE-Step 1.5 `acestep-v15-turbo`, no LM, instrumental, 160 BPM, C minor, 64 s | "dark electronic rock fusion, heavy down-tuned djent guitar riffs, tight palm-muted chugs, crisp punchy live drums with double kick, gritty analog synth bass, glitchy cyberpunk textures, relentless and ominous, no orchestra, no choir, modern mecha boss fight, instrumental" | 4242 | MIT. Not used in the game yet. |
| `music/ai/boss_ai_v4_candidate.ogg` | ACE-Step 1.5 `acestep-v15-turbo`, no LM, instrumental, 170 BPM, E minor, 64 s | "aggressive industrial metal with cinematic hybrid score, crisp tight and punchy, heavy chugging distorted guitars, blast-beat double kick drums, sharp staccato synth ostinato, gritty sidechained sub bass, distorted metallic percussion, shredding guitar lead, cold dark minor key, relentless fast-paced boss fight energy, no choir, instrumental" | 2077 | MIT. Not used in the game yet. (v2 preferred by Noa; v4 = v2 with metal.) |
| `music/ai/boss_ai_v5{a,b,c}_candidate.ogg` | ACE-Step 1.5 `acestep-v15-turbo` + LM `acestep-5Hz-lm-1.7B` (thinking on), instrumental, 170 BPM, E minor, 64 s, OGG q5; batch of 3 seeds | same prompt as v4 | 2077, 2078, 2079 (order of a/b/c not guaranteed to match) | MIT. Not used in the game yet. |
| `music/ai/boss_ai_v5c_clean.ogg` | v5c (chosen by Noa) from the original FLAC with ffmpeg EQ to tame harsh highs (-3 dB @3.8 kHz, -3 dB @6.5 kHz, -4 dB shelf above 9 kHz, low-pass 15.5 kHz, +2 dB @90 Hz), OGG q6 | see v5 | 2079 (probable) | MIT. Boss theme candidate for the game. |
| `music/ai/boss_ai_v5c_bright.ogg` | v5c from original FLAC, only +1.5 dB @9 kHz, -1 dB @4.5 kHz, OGG q7 (the "clean" EQ version was judged too dull) | see v5 | 2079 (probable) | MIT. |
| `music/ai/boss_elevenlabs_candidate.ogg` | ElevenLabs Music `eleven_music_v2_5`, instrumental, 60 s, generation id 95fJGLBhm9IITpZMwBV1 (paid, 900 credits, Starter plan; approved by Noa 2027-01-01), converted MP3 -> OGG q7 | "Aggressive industrial metal with cinematic hybrid score, crisp tight and punchy, heavy chugging distorted guitars, double kick drums, sharp staccato synth ostinato, gritty sub bass, metallic percussion, shredding guitar lead, cold dark minor key, 170 BPM, relentless boss fight energy, instrumental" | n/a | ElevenLabs terms: commercial use depends on plan (Starter is a paid plan). Check before release. Candidate, not used in the game yet. |

## ElevenLabs Music terms (Starter plan; elevenlabs.io/music-terms, "Last updated 09 October 2026", read 2027-01-01)
- Starter: individual use only. Media rights: "All online and offline commercial use permitted, except film, TV, radio, and Studio Games". Music streaming distribution prohibited. No attribution required.
- "Studio Game" excludes an "Indie Game": lifetime game revenue under $500,000 and developer/publisher game revenue under $1,000,000 in the last financial year (net of fees, refunds). We are responsible for checking this (§4.7). If the game outgrows it, a plan allowing Studio Games is needed within 60 days.
- Twitch, YouTube and trailers are not named. A trailer might count as "film/TV" (our inference, unclear): the boss track should not be in the trailer unless this is clarified or the plan is upgraded.
- Limits: 17 min generation, 30 min download per month, no WAV/192 kbps downloads.
- Prompts must not contain artist, songwriter, song, album, publisher or label names, nor lyrics. We are responsible for clearing the output before use (§3.1).

**Decision 2027-01-01 (Noa): no ElevenLabs outside voices.** `boss_elevenlabs_candidate.ogg` was removed from the project; it was never used in the game.

| File | Tool / model | Prompt (short) | Seed | License |
|---|---|---|---|---|
| `music/ai/combat_ai_candidate.ogg` | ACE-Step 1.5 turbo + LM 1.7B, instrumental, 150 BPM, E minor, 64 s, OGG q7 | driving industrial metal action music, crisp tight punchy, palm-muted guitars, double kick, staccato synth ostinato, cold dark minor, mecha combat | 3100 | MIT, candidate |
| `music/ai/explore_ai_candidate.ogg` | same, 100 BPM | atmospheric cinematic hybrid, clean electronic pulses, deep sub bass, sparse guitar swells, airy pads, epic and lonely, flight over a valley | 3200 | MIT, candidate |
| `music/ai/hangar_ai_candidate.ogg` | same, 80 BPM | dark ambient industrial, mechanical hum, slow heavy pulse, metallic resonances, low drones, sparse clean guitar, hangar workshop | 3300 | MIT, candidate |

| `music/ai/boss_xl_{a,b}_candidate.ogg` | ACE-Step 1.5 **XL turbo** (4B DiT, HF `ACE-Step/acestep-v15-xl-turbo`, license MIT) + LM 1.7B, instrumental, 170 BPM, E minor, 64 s, OGG q7, batch of 2 | same prompt as v4 (industrial metal / cinematic hybrid) | 2077, 2078 (a/b order not guaranteed) | MIT, candidate |

ACE Music v1 Flash (`ACE-Music/ACE-Music-V1-Flash`, TimeDomain Inc.) has its own "Community License": commercial use permitted below USD 500,000 annual revenue; no rights claimed in outputs; attribution link needed only for products that distribute/host the model, not for audio files or a game using the outputs; outputs must not be used to train or distill competing models. OK for the jam.
| `music/ai/boss_flash_candidate.ogg` | ACE Music v1 Flash (int8 ComfyUI conversion, ComfyUI upstream nodes AceMusicFlash*, KSampler ab3, 15 steps), instrumental, 60 s, OGG q7 | same prompt as v4 | 2077 | ACE Music v1 Flash Community License (see above), candidate |

## In the game now (placeholders, Noa 2027-01-01: keep this style)
`music/tracks/{hangar,explore,combat}.ogg` = the ACE-Step turbo candidates above (seeds 3300, 3200, 3100); `music/tracks/boss.ogg` = `ai/boss_ai_v5c_bright.ogg`. The procedural stems stay as fallback (`MusicSet.stem_set()`).
