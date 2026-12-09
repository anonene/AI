import sys, traceback
sys.path.insert(0, r"C:\Users\15641\cad-tools\solidworks-automation-skill\scripts")
log = open(r"C:\Users\15641\Downloads\ribfix_log.txt", "w", encoding="utf-8")
def P(*a):
    print(*a, file=log, flush=True)
def call(obj, name, *args):
    v = getattr(obj, name)
    return v(*args) if callable(v) else v

try:
    from sw_connect import connect_solidworks, mm
    from sw_part import sketch, sketch_line, extrude_boss
    from sw_preflight import import_com_dependencies
    pythoncom, win32com_client, VARIANT = import_com_dependencies()
    res = connect_solidworks()
    sw = res[0] if isinstance(res, tuple) else res
    model = call(sw, "ActiveDoc")
    P("active doc:", call(model, "GetTitle"))

    # rib with top extended to Y=43 so it crosses into the boss (avoids tangent contact)
    pts = [(36, 16), (61, 16), (61, 43)]
    with sketch(model, "Front Plane") as sk:
        for i in range(3):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % 3]
            sketch_line(model, mm(x1), mm(y1), mm(x2), mm(y2))
    f = extrude_boss(model, sk, mm(16), direction=False, start_offset=mm(31))
    P("rib:", f.Name if f else None)
    call(model, "ForceRebuild3", False)
    bodies = call(model, "GetBodies2", 0, True)
    P("bodies:", len(bodies) if bodies else 0)
    if bodies:
        box = call(bodies[0], "GetBodyBox")
        P("bbox_mm:", [round(v * 1000, 2) for v in box])

    def save_as(path):
        errors = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        warnings = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
        ok = model.Extension.SaveAs(path, 0, 1, None, errors, warnings)
        P("saveas:", path, "ok:", ok, "errors:", errors.value, "warnings:", warnings.value)
        return ok
    save_as(r"C:\Users\15641\Documents\支座.SLDPRT")
    save_as(r"C:\Users\15641\Documents\bracket.step")
    try:
        call(model, "ShowNamedView2", "", 7)
        call(model, "ViewZoomtofit2")
    except Exception as e:
        P("view failed:", e)
    P("RIBFIX_OK")
except Exception:
    P(traceback.format_exc())
log.close()
