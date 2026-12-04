import os, time
import torch

t0 = time.time()
from voxcpm import VoxCPM
import soundfile as sf

model = VoxCPM.from_pretrained(r"F:\AI\voxcpm\models\VoxCPM2", load_denoiser=False)
print("LOAD_SECONDS", round(time.time() - t0, 1), flush=True)
sr = model.tts_model.sample_rate
out_dir = r"F:\AI\voxcpm\out"
GREET = "嗨嗨，是我，千早爱音！都这么晚啦，你还没睡呀？嘿嘿，正好，我陪你聊会儿。"

# B recipe: ultimate cloning + lively reference (best timbre)
prompt_text = open(r"C:\Users\15641\Downloads\ref_lively_prompt.txt", encoding="utf-8").read().strip()
t1 = time.time()
wav = model.generate(text=GREET, prompt_wav_path=r"C:\Users\15641\Downloads\ref_lively.wav",
                     prompt_text=prompt_text, cfg_value=2.0, inference_timesteps=10)
sf.write(os.path.join(out_dir, "greetB.wav"), wav, sr)
print("GREETB_DONE", round(time.time() - t1, 1), round(len(wav) / sr, 2), flush=True)

# A recipe: controllable + calm reference + style control (natural Mandarin)
t2 = time.time()
wav = model.generate(text="(元气活泼，语速轻快，带着笑意的少女声音)" + GREET,
                     reference_wav_path=r"C:\Users\15641\Downloads\ref_anon.wav",
                     cfg_value=2.0, inference_timesteps=10)
sf.write(os.path.join(out_dir, "greetA.wav"), wav, sr)
print("GREETA_DONE", round(time.time() - t2, 1), round(len(wav) / sr, 2), flush=True)
print("GREET_DONE", flush=True)
