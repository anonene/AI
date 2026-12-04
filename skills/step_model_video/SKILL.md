# STEP Model Video

## What this does

- Turns the user's real CAD files (STEP first; also IGES, STL, OBJ) into presentation videos for competitions and reports: turntable rotations, exploded views by part, section views and simple part motion, rendered from the actual model geometry, never a lookalike rebuild.

## Verified pipeline (tested end-to-end on 2026-12-02)

- STEP reading, per-solid splitting and tessellation use the OCP (OpenCascade) environment at `~/workspace/tools/cad-venv/bin/python`. Read the file with STEPControl_Reader, walk solids with TopExp_Explorer, mesh each solid with BRepMesh_IncrementalMesh and write one STL per solid with StlAPI_Writer so exploded views can move parts independently.

- Rendering uses the system Blender 4.0.2 in background mode (`blender -b --python script.py`), importing the per-part STL files with `bpy.ops.wm.stl_import`. This VM has no GPU and no libEGL, so EEVEE fails; use the Cycles engine on CPU with low samples and `sc.cycles.use_denoising = False`, because the Ubuntu build lacks OpenImageDenoise and errors out otherwise. Keep test renders small (320x240) and expect final renders to take a while on 1.5 shared CPUs; warn the user before a long render.

- Frames are encoded with the system ffmpeg (`ffmpeg -framerate 24 -i frame_%03d.png -c:v libx264 -pix_fmt yuv420p out.mp4`).

## Honesty rules

- Report dimensions and part names only as read from the user's actual file. Distinguish a presentation animation (rotation, explosion, camera moves) from an engineering simulation: this pipeline does not run FEA, CFD or ANSYS analyses, and a rendered motion is not simulation evidence.

- For stylized product-reveal films where dimensional accuracy does not matter, the separate `anatomy_reveal` skill may fit better; say clearly that it rebuilds the object from a photo or name rather than using the real model.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
