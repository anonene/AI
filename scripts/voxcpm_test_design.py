import os, time
import torch
t0 = time.time()
from voxcpm import VoxCPM
import soundfile as sf

os.makedirs(r"F:\AI\voxcpm\out", exist_ok=True)
model = VoxCPM.from_pretrained(r"F:\AI\voxcpm\models\VoxCPM2", load_denoiser=False)
print("LOAD_SECONDS", round(time.time() - t0, 1), flush=True)

text = "(音调偏高、元气活泼的年轻少女声音，明亮开朗，语速轻快)大家好，我是千早爱音！今天也要元气满满，一起加油哦！"
t1 = time.time()
wav = model.generate(text=text, cfg_value=2.0, inference_timesteps=10)
sr = model.tts_model.sample_rate
out = r"F:\AI\voxcpm\out\test_design.wav"
sf.write(out, wav, sr)
print("GEN_SECONDS", round(time.time() - t1, 1), flush=True)
print("SAMPLE_RATE", sr, "SAMPLES", len(wav), "DURATION_S", round(len(wav) / sr, 2), flush=True)
print("VRAM_PEAK_GB", round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
print("TEST_DONE", out, flush=True)
