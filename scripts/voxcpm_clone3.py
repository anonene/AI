import os, time
import torch

t0 = time.time()
from voxcpm import VoxCPM
import soundfile as sf

model = VoxCPM.from_pretrained(r"F:\AI\voxcpm\models\VoxCPM2", load_denoiser=False)
print("LOAD_SECONDS", round(time.time() - t0, 1), flush=True)
sr = model.tts_model.sample_rate
out_dir = r"F:\AI\voxcpm\out"
ZH = "大家好，我是千早爱音！今天也要元气满满，一起加油哦！"

# A: controllable cloning (reference_wav_path) + control instruction for delivery style
t1 = time.time()
wav = model.generate(
    text="(元气活泼，语速轻快，语调上扬，带着笑意的少女声音)" + ZH,
    reference_wav_path=r"C:\Users\15641\Downloads\ref_anon.wav",
    cfg_value=2.0, inference_timesteps=10)
sf.write(os.path.join(out_dir, "cloneA_zh.wav"), wav, sr)
print("A_DONE", round(time.time() - t1, 1), round(len(wav) / sr, 2), flush=True)

# B: ultimate cloning with a livelier reference
prompt_text = open(r"C:\Users\15641\Downloads\ref_lively_prompt.txt", encoding="utf-8").read().strip()
t2 = time.time()
wav = model.generate(
    text=ZH,
    prompt_wav_path=r"C:\Users\15641\Downloads\ref_lively.wav",
    prompt_text=prompt_text,
    cfg_value=2.0, inference_timesteps=10)
sf.write(os.path.join(out_dir, "cloneB_zh.wav"), wav, sr)
print("B_DONE", round(time.time() - t2, 1), round(len(wav) / sr, 2), flush=True)
print("CLONE3_DONE", flush=True)
