import os, sys, json, subprocess, time, shutil

ROOT = r"F:\AI\gsv\GPT-SoVITS-v2-240821"
PY = os.path.join(ROOT, "runtime", "python.exe")
LOG = r"F:\AI\train_anon.log"
EXP = "anon"
OPT = os.path.join(ROOT, "logs", EXP)
INP_TEXT = r"F:\AI\gptsovits_train\anon_train.list"
INP_WAV = r"F:\AI\gptsovits_train"
PRE = "GPT_SoVITS/pretrained_models"
S2G = PRE + "/gsv-v2final-pretrained/s2G2333k.pth"
S2D = PRE + "/gsv-v2final-pretrained/s2D2333k.pth"
S1 = PRE + "/gsv-v2final-pretrained/s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt"

def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def run(cmd, env_extra, stage):
    env = dict(os.environ)
    env.update(env_extra)
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = ROOT + os.pathsep + os.path.join(ROOT, "GPT_SoVITS")
    log("STAGE %s START: %s" % (stage, " ".join(cmd)))
    slog = r"F:\AI\train_%s.log" % stage
    with open(slog, "w", encoding="utf-8", errors="ignore") as lf:
        p = subprocess.run(cmd, cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT)
    log("STAGE %s EXIT %d" % (stage, p.returncode))
    if p.returncode != 0:
        log("STAGE %s FAILED - see %s" % (stage, slog))
        sys.exit(1)

def main():
    os.makedirs(OPT, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "TEMP"), exist_ok=True)
    base_env = {
        "inp_text": INP_TEXT, "inp_wav_dir": INP_WAV, "exp_name": EXP,
        "opt_dir": "logs/" + EXP, "i_part": "0", "all_parts": "1",
        "_CUDA_VISIBLE_DEVICES": "0", "is_half": "True",
    }
    # 1a: text + bert
    e = dict(base_env); e["bert_pretrained_dir"] = PRE + "/chinese-roberta-wwm-ext-large"
    run([PY, "GPT_SoVITS/prepare_datasets/1-get-text.py"], e, "1a_text")
    part = os.path.join(OPT, "2-name2text-0.txt")
    merged = os.path.join(OPT, "2-name2text.txt")
    with open(part, encoding="utf-8") as f:
        lines = f.read().strip("\n").split("\n")
    with open(merged, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.remove(part)
    log("1a merged %d lines" % len(lines))
    # 1b: hubert + wav32k
    e = dict(base_env); e["cnhubert_base_dir"] = PRE + "/chinese-hubert-base"
    run([PY, "GPT_SoVITS/prepare_datasets/2-get-hubert-wav32k.py"], e, "1b_hubert")
    # 1c: semantic
    e = dict(base_env); e["pretrained_s2G"] = S2G; e["s2config_path"] = "GPT_SoVITS/configs/s2.json"
    run([PY, "GPT_SoVITS/prepare_datasets/3-get-semantic.py"], e, "1c_semantic")
    spart = os.path.join(OPT, "6-name2semantic-0.tsv")
    smerged = os.path.join(OPT, "6-name2semantic.tsv")
    with open(spart, encoding="utf-8") as f:
        slines = f.read().strip("\n").split("\n")
    with open(smerged, "w", encoding="utf-8") as f:
        f.write("\n".join(["item_name\tsemantic_audio"] + slines) + "\n")
    os.remove(spart)
    log("1c merged %d lines" % len(slines))
    # s2 train
    with open(os.path.join(ROOT, "GPT_SoVITS/configs/s2.json")) as f:
        data = json.load(f)
    data["train"]["batch_size"] = 8
    data["train"]["epochs"] = 20
    data["train"]["text_low_lr_rate"] = 0.4
    data["train"]["pretrained_s2G"] = S2G
    data["train"]["pretrained_s2D"] = S2D
    data["train"]["if_save_latest"] = True
    data["train"]["if_save_every_weights"] = True
    data["train"]["save_every_epoch"] = 5
    data["train"]["gpu_numbers"] = "0"
    data["model"]["version"] = "v2"
    data["data"]["exp_dir"] = "logs/" + EXP
    data["s2_ckpt_dir"] = "logs/" + EXP
    data["save_weight_dir"] = "SoVITS_weights_v2"
    data["name"] = EXP
    data["version"] = "v2"
    os.makedirs(os.path.join(ROOT, "logs", EXP, "logs_s2"), exist_ok=True)
    cfg2 = os.path.join(ROOT, "TEMP", "tmp_s2.json")
    with open(cfg2, "w") as f:
        f.write(json.dumps(data))
    run([PY, "GPT_SoVITS/s2_train.py", "--config", cfg2], {}, "2_sovits")
    # s1 train
    import yaml
    with open(os.path.join(ROOT, "GPT_SoVITS/configs/s1longer-v2.yaml")) as f:
        y = yaml.load(f, Loader=yaml.FullLoader)
    y["train"]["batch_size"] = 4
    y["train"]["epochs"] = 15
    y["train"]["save_every_n_epoch"] = 5
    y["train"]["if_save_every_weights"] = True
    y["train"]["if_save_latest"] = True
    y["train"]["if_dpo"] = False
    y["train"]["half_weights_save_dir"] = "GPT_weights_v2"
    y["train"]["exp_name"] = EXP
    y["pretrained_s1"] = S1
    y["train_semantic_path"] = "logs/%s/6-name2semantic.tsv" % EXP
    y["train_phoneme_path"] = "logs/%s/2-name2text.txt" % EXP
    y["output_dir"] = "logs/%s/logs_s1" % EXP
    os.makedirs(os.path.join(ROOT, "logs", EXP, "logs_s1"), exist_ok=True)
    cfg1 = os.path.join(ROOT, "TEMP", "tmp_s1.yaml")
    with open(cfg1, "w") as f:
        f.write(yaml.dump(y, default_flow_style=False))
    run([PY, "GPT_SoVITS/s1_train.py", "--config_file", cfg1],
        {"_CUDA_VISIBLE_DEVICES": "0", "hz": "25hz"}, "3_gpt")
    log("ALL_TRAINING_DONE")

if __name__ == "__main__":
    main()
