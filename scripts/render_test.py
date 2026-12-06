import bpy, math, os
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ["part0.stl", "part1.stl"]:
    bpy.ops.wm.stl_import(filepath=os.path.abspath(f))
# center + scale to meters-ish view
for ob in bpy.context.scene.objects:
    if ob.type == 'MESH':
        ob.scale = (0.02, 0.02, 0.02)
# light
ld = bpy.data.lights.new("sun", 'SUN'); lo = bpy.data.objects.new("sun", ld)
bpy.context.collection.objects.link(lo); lo.rotation_euler = (0.8, 0.2, 0.5); ld.energy = 3
# camera on a pivot
pivot = bpy.data.objects.new("pivot", None); bpy.context.collection.objects.link(pivot)
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd)
bpy.context.collection.objects.link(cam); cam.parent = pivot
cam.location = (2.2, -2.2, 1.4); cam.rotation_euler = (math.radians(65), 0, math.radians(45))
bpy.context.scene.camera = cam
sc = bpy.context.scene
sc.cycles.samples = 16
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = False
sc.render.engine = 'CYCLES'
sc.render.resolution_x = 320; sc.render.resolution_y = 240

sc.render.image_settings.file_format = 'PNG'
for i in range(12):
    pivot.rotation_euler = (0, 0, math.radians(i * 30))
    sc.frame_set(i + 1)
    sc.render.filepath = os.path.abspath(f"frame_{i:03d}")
    bpy.ops.render.render(write_still=True)
print("RENDER DONE")
