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

# C: controllable + LIVELY reference + moderate pace control
t1 = time.time()
wav = model.generate(
    text="(语速适中，咬字清晰，元气活泼、带着笑意的少女声音)" + ZH,
    reference_wav_path=r"C:\Users\15641\Downloads\ref_lively.wav",
    cfg_value=2.0, inference_timesteps=15)
sf.write(os.path.join(out_dir, "cloneC_zh.wav"), wav, sr)
print("C_DONE", round(time.time() - t1, 1), round(len(wav) / sr, 2), flush=True)

# D: controllable + calm reference + slowed pace control
t2 = time.time()
wav = model.generate(
    text="(语速放慢，从容自然，元气活泼的少女声音)" + ZH,
    reference_wav_path=r"C:\Users\15641\Downloads\ref_anon.wav",
    cfg_value=2.0, inference_timesteps=15)
sf.write(os.path.join(out_dir, "cloneD_zh.wav"), wav, sr)
print("D_DONE", round(time.time() - t2, 1), round(len(wav) / sr, 2), flush=True)
print("CLONE4_DONE", flush=True)
