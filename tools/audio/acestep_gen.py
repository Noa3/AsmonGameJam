"""Optional AI music pass with ACE-Step 1.5 (local, MIT code + MIT weights).
Usage: CUDA_VISIBLE_DEVICES=0 PYTHONPATH=/mnt/Volume/ACE-Step python3 acestep_gen.py <name> <out_dir>
Prompt, seed and model are printed and must be recorded in game/assets/audio/CREDITS.md."""
import sys, json
from acestep.handler import AceStepHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music

PROMPTS = {
    "boss_v2": dict(
        caption="modern cinematic hybrid action score, tight and crisp, punchy sidechained sub bass, hard-hitting industrial "
                "drums, sharp staccato synth ostinato, distorted metallic percussion, dark cold minor key, aggressive, "
                "tense, AAA game boss fight, trailer impact hits, instrumental",
        bpm=140, keyscale="E minor", duration=64, seed=2077),
    "boss_v3": dict(
        caption="dark electronic rock fusion, heavy down-tuned djent guitar riffs, tight palm-muted chugs, crisp punchy live "
                "drums with double kick, gritty analog synth bass, glitchy cyberpunk textures, relentless and ominous, "
                "no orchestra, no choir, modern mecha boss fight, instrumental",
        bpm=160, keyscale="C minor", duration=64, seed=4242),
    "boss_v4": dict(
        caption="aggressive industrial metal with cinematic hybrid score, crisp tight and punchy, heavy chugging distorted "
                "guitars, blast-beat double kick drums, sharp staccato synth ostinato, gritty sidechained sub bass, "
                "distorted metallic percussion, shredding guitar lead, cold dark minor key, relentless fast-paced "
                "boss fight energy, no choir, instrumental",
        bpm=170, keyscale="E minor", duration=64, seed=2077),
    "boss": dict(
        caption="epic orchestral boss battle, driving taiko and low brass ostinato, aggressive staccato strings, "
                "choir stabs, dark heroic mecha anime action, intense and relentless, instrumental",
        bpm=150, keyscale="D minor", duration=64, seed=1313),
}
name, out = sys.argv[1], sys.argv[2]
p = PROMPTS[name]
import os
USE_LM = os.environ.get("ACE_LM") == "1"
BATCH = int(os.environ.get("ACE_BATCH", "1"))
llm = None
if USE_LM:
    from acestep.llm_inference import LLMHandler
    llm = LLMHandler()
    print(llm.initialize(checkpoint_dir="/mnt/Volume/ACE-Step/checkpoints", lm_model_path="acestep-5Hz-lm-1.7B", backend="pt", device="cuda"))
h = AceStepHandler()
h.initialize_service(project_root="/mnt/Volume/ACE-Step", config_path="acestep-v15-turbo", device="cuda")
params = GenerationParams(caption=p["caption"], lyrics="[Instrumental]", bpm=p["bpm"], keyscale=p["keyscale"],
                          duration=p["duration"], seed=p["seed"], thinking=USE_LM, instrumental=True)
cfg = GenerationConfig(batch_size=BATCH, audio_format="flac", use_random_seed=False, seeds=[p["seed"] + i for i in range(BATCH)])
res = generate_music(h, llm, params, cfg, save_dir=out)
print("SUCCESS", res.success, res.error)
for a in res.audios:
    print(a["path"])
print(json.dumps({"model": "acestep-v15-turbo", **p}))
