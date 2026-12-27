"""python/blender: render_previews.py <blend> <outdir> <width> <samples> [camera substrings...]"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); s = bpy.context.scene; s.render.resolution_x = int(a[2]); s.render.resolution_y = int(a[2]) * 9 // 16; s.cycles.samples = int(a[3]); s.cycles.use_adaptive_sampling = True; s.render.use_persistent_data = True
s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 93
for o in sorted((o for o in s.objects if o.type == 'CAMERA'), key=lambda o: o.name):
    if len(a) > 4 and not any(k in o.name for k in a[4:]): continue
    s.camera = o; s.render.filepath = f'{a[1]}/{o.name[8:]}.jpg'; bpy.ops.render.render(write_still=True)
