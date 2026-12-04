import sys
print("python", sys.version.split()[0])
try:
    import torch
    print("torch", torch.__version__)
    print("cuda_available", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("device", torch.cuda.get_device_name(0))
        print("cuda_version", torch.version.cuda)
except Exception as e:
    print("TORCH_FAIL", repr(e))
try:
    import voxcpm
    print("voxcpm OK", getattr(voxcpm, "__file__", "?"))
except Exception as e:
    print("VOXCPM_FAIL", repr(e))
print("CHECK_DONE")
