"""Bakes one posed low-detail spectator. usage: python crowd.py avatar.fbx anim.fbx percent-of-clip triangles out.glb"""
import sys, bpy
av, an, fr, ratio, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=av); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); meshes = [o for o in bpy.data.objects if o.type == "MESH"]; old = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=an); a2 = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o not in old); act = [int(x) for x in a2.animation_data.action.frame_range]; H = [next(b for b in a2.pose.bones if b.name.endswith(n)) for n in ("L Hand", "R Hand")]; best = (-9, int(act[0] + (act[1] - act[0]) * fr / 100))
for f in range(act[0], act[1], 3) if fr < 0 else ():      # a negative percentage asks for the moment both hands are highest
    bpy.context.scene.frame_set(f); z = sum((a2.matrix_world @ h.matrix.translation).z for h in H); best = max(best, (z, f))
bpy.context.scene.frame_set(best[1]); bpy.context.view_layer.update()
# the two rigs rest in different poses, so copy where each bone points in the world, from the hips outwards
from mathutils import Matrix
turn = arm.matrix_world.to_quaternion().inverted() @ a2.matrix_world.to_quaternion()
for b in arm.pose.bones:      # listed parents first
    s = a2.pose.bones.get(b.name)
    if not s: continue
    bpy.context.view_layer.update(); at = b.matrix.translation.copy(); b.matrix = Matrix.Translation(at) @ (turn @ s.matrix.to_quaternion()).to_matrix().to_4x4()
bpy.context.view_layer.update()
hip = next(b for b in arm.pose.bones if b.name.endswith("Pelvis")); toes = [b for b in arm.pose.bones if b.name.endswith("Toe0")]; low = min((arm.matrix_world @ b.matrix.translation).z for b in toes)
share = min(1, ratio / sum(sum(len(p.vertices) - 2 for p in m_.data.polygons) for m_ in meshes))
for o in meshes:
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    if o.data.shape_keys: o.shape_key_clear()
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = share; bpy.ops.object.modifier_apply(modifier="d"); mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    while o.data.color_attributes: o.data.color_attributes.remove(o.data.color_attributes[0])
    print("CROWD", o.name, len(o.data.polygons), [round(x, 2) for x in o.dimensions])
for o in list(bpy.data.objects):
    if o not in meshes: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=False, export_yup=True, export_image_format="NONE", export_skins=False)
