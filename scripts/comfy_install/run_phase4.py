import sys, traceback
sys.path.insert(0, r"F:\AI")
import install_comfy as ic

try:
    ok = ic.phase4_models()
    ic.log("phase4 returned %s" % ok)
except Exception:
    ic.log("phase4 TOP-LEVEL EXCEPTION:\n" + traceback.format_exc())
