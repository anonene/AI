import os
os.environ["MODELSCOPE_CACHE"] = r"F:\AI\voxcpm\ms_cache"
os.environ["HF_HOME"] = r"F:\AI\voxcpm\hf_home"
from modelscope import snapshot_download
p = snapshot_download("OpenBMB/VoxCPM2", local_dir=r"F:\AI\voxcpm\models\VoxCPM2")
print("MODEL_PATH", p)
print("DOWNLOAD_DONE")
