import sys, traceback
sys.path.insert(0, r"C:\Users\15641\cad-tools\solidworks-automation-skill\scripts")
log = open(r"C:\Users\15641\Downloads\build_log.txt", "w", encoding="utf-8")
def P(*a):
    print(*a, file=log, flush=True)
def call(obj, name, *args):
    v = getattr(obj, name)
    return v(*args) if callable(v) else v

try:
    from sw_connect import connect_solidworks, mm, new_document
    from sw_part import (sketch, sketch_line, sketch_circle, sketch_corner_rectangle,
                         extrude_boss, extrude_cut, _ensure_sketch_selected)
    res = connect_solidworks()
    sw = res[0] if isinstance(res, tuple) else res
    model = new_document(sw, "part")
    P("doc:", call(model, "GetTitle"))

    def report(tag):
        bodies = call(model, "GetBodies2", 0, True)
        n = len(bodies) if bodies else 0
        if n:
            box = call(bodies[0], "GetBodyBox")
            P(tag, "bodies:", n, "bbox_mm:", [round(v * 1000, 2) for v in box])
        else:
            P(tag, "bodies: 0")

    # 1 base plate: Top sketch (local x=X, y=-Z), extrude +Y 16
    with sketch(model, "Top Plane") as sk:
        sketch_corner_rectangle(model, mm(0), mm(0), mm(108), mm(-78))
    f = extrude_boss(model, sk, mm(16), direction=False)
    P("F1 base:", f.Name if f else None); report("F1")

    # 2 left-end notch R30: Top circle (0,-39) r30, cut +Y 16
    with sketch(model, "Top Plane") as sk:
        sketch_circle(model, mm(0), mm(-39), mm(30))
    f = extrude_cut(model, sk, mm(16), direction=True)
    P("F2 notch:", f.Name if f else None); report("F2")

    # 3 bottom recess: Top rect X20..88, Z21..57 -> local y -21..-57, cut +Y 6
    with sketch(model, "Top Plane") as sk:
        sketch_corner_rectangle(model, mm(20), mm(-21), mm(88), mm(-57))
    f = extrude_cut(model, sk, mm(6), direction=True)
    P("F3 recess:", f.Name if f else None); report("F3")

    # 4 support plate trapezoid: Right sketch (local u=-Z, v=Y), extrude +X offset 90 depth 18
    pts = [(0, 16), (-18.11, 70.89), (-59.89, 70.89), (-78, 16)]
    with sketch(model, "Right Plane") as sk:
        for i in range(4):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % 4]
            sketch_line(model, mm(x1), mm(y1), mm(x2), mm(y2))
    f = extrude_boss(model, sk, mm(18), direction=False, start_offset=mm(90))
    P("F4 plate:", f.Name if f else None); report("F4")

    # 5 boss cylinder: Right circle (-39,64) r22, extrude +X offset 56 depth 52
    with sketch(model, "Right Plane") as sk:
        sketch_circle(model, mm(-39), mm(64), mm(22))
    f = extrude_boss(model, sk, mm(52), direction=False, start_offset=mm(56))
    P("F5 boss:", f.Name if f else None); report("F5")

    # 6 rib: Front sketch (X,Y) polygon, extrude +Z offset 31 depth 16
    pts = [(36, 16), (61, 16), (61, 43)]
    with sketch(model, "Front Plane") as sk:
        for i in range(3):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % 3]
            sketch_line(model, mm(x1), mm(y1), mm(x2), mm(y2))
    f = extrude_boss(model, sk, mm(16), direction=False, start_offset=mm(31))
    P("F6 rib:", f.Name if f else None); report("F6")

    # 7 oil hole d18: Top circle (80,-39) r9, offset-start cut from Y=60, depth 26, dir +Y
    with sketch(model, "Top Plane") as sk:
        sketch_circle(model, mm(80), mm(-39), mm(9))
    _ensure_sketch_selected(model, sk)
    fm = model.FeatureManager
    f = fm.FeatureCut4(
        True, False, True,          # Sd, Flip, Dir(+Y travel)
        0, 0, mm(26), 0.0,          # T1 Blind, T2, D1, D2
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False,
        False, 3, mm(60), False, False)   # ..., T0=swStartOffset, StartOffset=60mm
    P("F7 hole:", f.Name if f else None); report("F7")

    # 8 bore d26: Right circle (-39,64) r13, through-all both directions
    with sketch(model, "Right Plane") as sk:
        sketch_circle(model, mm(-39), mm(64), mm(13))
    f = extrude_cut(model, sk, 0, direction=True, both_directions=True)
    P("F8 bore:", f.Name if f else None); report("F8")

    call(model, "ForceRebuild3", False)
    bodies = call(model, "GetBodies2", 0, True)
    P("final bodies:", len(bodies) if bodies else 0)
    try:
        mp = call(model.Extension, "CreateMassProperty")
        vol = mp.Volume
        if callable(vol): vol = vol()
        P("volume_mm3:", round(vol * 1e9, 1))
    except Exception as e:
        P("mass failed:", e)
    # save SLDPRT + STEP
    for path in [r"C:\Users\15641\Documents\支座.SLDPRT", r"C:\Users\15641\Documents\bracket.SLDPRT"]:
        try:
            ok = call(model, "SaveAs3", path, 0, 2)
            P("save:", path, ok)
            if ok: break
        except Exception as e:
            P("save failed:", path, e)
    try:
        from sw_preflight import import_com_dependencies
        _pc, _wc, _VAR = import_com_dependencies()
        _e = _VAR(_pc.VT_BYREF | _pc.VT_I4, 0)
        _w = _VAR(_pc.VT_BYREF | _pc.VT_I4, 0)
        _ok = model.Extension.SaveAs(r"C:\Users\15641\Documents\bracket.step", 0, 1, None, _e, _w)
        P("step save:", _ok, "errors:", _e.value, "warnings:", _w.value)
    except Exception as e:
        P("step failed:", e)
    try:
        call(model, "ShowNamedView2", "", 7)
        call(model, "ViewZoomtofit2")
    except Exception as e:
        P("view failed:", e)
    P("BUILD_OK")
except Exception:
    P(traceback.format_exc())
log.close()
