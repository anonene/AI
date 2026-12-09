import sys, os, traceback
sys.path.insert(0, r"C:\Users\15641\cad-tools\solidworks-automation-skill\scripts")
log = open(r"C:\Users\15641\Downloads\verify_log.txt", "w", encoding="utf-8")
def P(*a):
    print(*a, file=log, flush=True)
def call(obj, name, *args):
    v = getattr(obj, name)
    return v(*args) if callable(v) else v

try:
    from sw_connect import connect_solidworks, get_com_member
    res = connect_solidworks()
    sw = res[0] if isinstance(res, tuple) else res
    docs = call(sw, "GetDocuments")
    P("open docs:", len(docs) if docs else 0)
    target = None
    for d in docs:
        title = call(d, "GetTitle")
        path = get_com_member(d, "GetPathName", default="") or ""
        if callable(path): path = path()
        P("doc:", title, "|", path)
        if str(path).lower().endswith((".sldprt",)):
            target = d
    if target is None:
        target = get_com_member(sw, "ActiveDoc")
        P("fallback active doc:", call(target, "GetTitle"))
    step_path = r"C:\Users\15641\Documents\bracket.step"
    if os.path.exists(step_path):
        os.remove(step_path)
    ret = call(target, "SaveAs3", step_path, 0, 1)
    P("SaveAs3 step ret:", ret)
    P("step exists:", os.path.exists(step_path), os.path.getsize(step_path) if os.path.exists(step_path) else 0)
    P("VERIFY_OK")
except Exception:
    P(traceback.format_exc())
log.close()
