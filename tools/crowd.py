"""Bakes one posed low-detail spectator. usage: python crowd.py avatar.fbx anim.fbx frame ratio out.glb"""
import sys, bpy
av, an, fr, ratio, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=av); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); meshes = [o for o in bpy.data.objects if o.type == "MESH"]; old = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=an); a2 = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o not in old); best = (-9, fr); H = [next(b for b in a2.pose.bones if b.name.endswith(n)) for n in ("L Hand", "R Hand")]; act = [int(x) for x in a2.animation_data.action.frame_range]
for f in range(act[0], act[1], 6):          # fr < 0: hands closest together (watching); fr > 0: hands highest (cheering)
    bpy.context.scene.frame_set(f); w = [a2.matrix_world @ h.matrix.translation for h in H]; score = -(w[0] - w[1]).length if fr < 0 else w[0].z + w[1].z - .3 * abs((w[0] - w[1]).length - .5); rank = score + .0001 * ((f * 7919 + abs(fr) * 31) % 97)
    if rank > best[0]: best = (rank, f)
bpy.context.scene.frame_set(best[1]); bpy.context.view_layer.update(); print("CROWD frame", best)
for b in arm.pose.bones:
    s = a2.pose.bones.get(b.name)
    if s and "Finger" not in b.name: b.matrix_basis = s.matrix_basis.copy()
bpy.context.view_layer.update()
for o in meshes:
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    if o.data.shape_keys: o.shape_key_clear()
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    d = o.modifiers.new("d", "DECIMATE"); d.ratio = ratio; bpy.ops.object.modifier_apply(modifier="d"); mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    while o.data.color_attributes: o.data.color_attributes.remove(o.data.color_attributes[0])
    print("CROWD", o.name, len(o.data.polygons), [round(x, 2) for x in o.dimensions])
for o in list(bpy.data.objects):
    if o not in meshes: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=False, export_yup=True, export_image_format="NONE", export_skins=False)
