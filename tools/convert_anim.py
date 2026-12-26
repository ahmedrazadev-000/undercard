"""Rocketbox animation FBX -> GLB (skeleton + clip). usage: python convert_anim.py in.fbx out.glb"""
import sys, bpy
src, dst = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
for o in list(bpy.data.objects):
    if o.type == "MESH": bpy.data.objects.remove(o)
print("ACT", [(a.name, tuple(a.frame_range)) for a in bpy.data.actions])
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_yup=True, export_animations=True, export_force_sampling=True)
