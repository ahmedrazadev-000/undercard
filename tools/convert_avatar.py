"""Rocketbox *_facial.fbx -> GLB with skeleton and ARKit face shapes. usage: python convert_avatar.py in.fbx out.glb"""
import sys, bpy
src, dst = sys.argv[1:3]
KEEP = ["BrowDownLeft", "BrowDownRight", "BrowInnerUp", "BrowOuterUpLeft", "BrowOuterUpRight", "CheekSquintLeft", "CheekSquintRight", "EyeBlinkLeft", "EyeBlinkRight", "EyeSquintLeft", "EyeSquintRight", "EyeWideLeft", "EyeWideRight",
        "JawOpen", "JawForward", "JawLeft", "JawRight", "MouthFrownLeft", "MouthFrownRight", "MouthPressLeft", "MouthPressRight", "MouthSmileLeft", "MouthSmileRight", "MouthStretchLeft", "MouthStretchRight",
        "MouthUpperUpLeft", "MouthUpperUpRight", "MouthLowerDownLeft", "MouthLowerDownRight", "MouthPucker", "NoseSneerLeft", "NoseSneerRight", "CheekPuff"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False)
for o in bpy.data.objects:
    if o.type == "MESH":
        bpy.context.view_layer.objects.active = o
        for k in list(o.data.shape_keys.key_blocks)[1:]:
            n = k.name.split("_")[-1]
            if k.name.startswith("AK_") and n in KEEP: k.name = n; k.value = 0
            else: o.shape_key_remove(k)
        while o.data.color_attributes: o.data.color_attributes.remove(o.data.color_attributes[0])
        print("MESH", o.name, len(o.data.polygons), len(o.data.shape_keys.key_blocks) - 1)
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_animations=False, export_yup=True, export_image_format="NONE", export_morph=True, export_morph_normal=False, export_try_sparse_sk=False)
