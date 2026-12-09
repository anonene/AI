import sys, traceback
sys.path.insert(0, r"C:\Users\15641\cad-tools\solidworks-automation-skill\scripts")
log = open(r"C:\Users\15641\Downloads\calib_log.txt", "w", encoding="utf-8")
def P(*a):
    print(*a, file=log, flush=True)
def call(obj, name, *args):
    v = getattr(obj, name)
    return v(*args) if callable(v) else v
try:
    from sw_connect import connect_solidworks, mm, new_document
    from sw_part import sketch, sketch_corner_rectangle, extrude_boss
    res = connect_solidworks()
    sw = res[0] if isinstance(res, tuple) else res
    _rev = sw.RevisionNumber
    P("connected rev:", _rev() if callable(_rev) else _rev)
    model = new_document(sw, "part")
    P("doc:", call(model, "GetTitle"))
    tests = [("Front Plane", (10, 10, 30, 25)), ("Top Plane", (40, 10, 60, 25)), ("Right Plane", (10, 40, 25, 60))]
    for plane, (x1, y1, x2, y2) in tests:
        with sketch(model, plane) as sk:
            sketch_corner_rectangle(model, mm(x1), mm(y1), mm(x2), mm(y2))
        f = extrude_boss(model, sk, mm(5), merge=False)
        P(plane, "feature:", f.Name if f else None)
    call(model, "ForceRebuild3", False)
    bodies = call(model, "GetBodies2", 0, True)
    P("bodies:", len(bodies) if bodies else 0)
    if bodies:
        for b in bodies:
            box = call(b, "GetBodyBox")
            P("bbox_mm:", [round(v * 1000, 2) for v in box])
    sw.CloseDoc(call(model, "GetTitle"))
    P("CALIB_OK")
except Exception:
    P(traceback.format_exc())
log.close()
