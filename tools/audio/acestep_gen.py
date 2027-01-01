"""Optional AI music pass with ACE-Step 1.5 (local, MIT code + MIT weights).
Usage: CUDA_VISIBLE_DEVICES=0 PYTHONPATH=/mnt/Volume/ACE-Step python3 acestep_gen.py <name> <out_dir>
Prompt, seed and model are printed and must be recorded in game/assets/audio/CREDITS.md."""
import sys, json
from acestep.handler import AceStepHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music

PROMPTS = {
    "boss": dict(
        caption="epic orchestral boss battle, driving taiko and low brass ostinato, aggressive staccato strings, "
                "choir stabs, dark heroic mecha anime action, intense and relentless, instrumental",
        bpm=150, keyscale="D minor", duration=64, seed=1313),
}
name, out = sys.argv[1], sys.argv[2]
p = PROMPTS[name]
h = AceStepHandler()
h.initialize_service(project_root="/mnt/Volume/ACE-Step", config_path="acestep-v15-turbo", device="cuda")
params = GenerationParams(caption=p["caption"], lyrics="[Instrumental]", bpm=p["bpm"], keyscale=p["keyscale"],
                          duration=p["duration"], seed=p["seed"], thinking=False, instrumental=True)
cfg = GenerationConfig(batch_size=1, audio_format="flac", use_random_seed=False, seeds=[p["seed"]])
res = generate_music(h, None, params, cfg, save_dir=out)
print("SUCCESS", res.success, res.error)
for a in res.audios:
    print(a["path"])
print(json.dumps({"model": "acestep-v15-turbo", **p}))
