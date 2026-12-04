import os, sys, time
import torch

# usage: voxcpm_clone.py <ref_wav> <prompt_text_file> <out_dir> <texts_file>
ref_wav = sys.argv[1]
prompt_text = open(sys.argv[2], encoding="utf-8").read().strip()
out_dir = sys.argv[3]
texts = [ln.strip() for ln in open(sys.argv[4], encoding="utf-8") if ln.strip()]
zh_text, jp_text = texts[0], texts[1]

t0 = time.time()
from voxcpm import VoxCPM
import soundfile as sf

os.makedirs(out_dir, exist_ok=True)
model = VoxCPM.from_pretrained(r"F:\AI\voxcpm\models\VoxCPM2", load_denoiser=False)
print("LOAD_SECONDS", round(time.time() - t0, 1), flush=True)

sr = model.tts_model.sample_rate
for name, text in (("clone_zh", zh_text), ("clone_jp", jp_text)):
    t1 = time.time()
    wav = model.generate(text=text, prompt_wav_path=ref_wav, prompt_text=prompt_text,
                         cfg_value=2.0, inference_timesteps=10)
    out = os.path.join(out_dir, name + ".wav")
    sf.write(out, wav, sr)
    print(name, "GEN_SECONDS", round(time.time() - t1, 1),
          "DURATION_S", round(len(wav) / sr, 2), "SAVED", out, flush=True)

print("VRAM_PEAK_GB", round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
print("CLONE_DONE", flush=True)
