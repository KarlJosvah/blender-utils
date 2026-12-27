import bpy
import bmesh

obj = bpy.context.active_object
if obj and obj.type == 'MESH':
    bpy.ops.object.mode_set(mode='EDIT')
    me = obj.data
    bm = bmesh.from_edit_mesh(me)
    uv_layer = bm.loops.layers.uv.verify()

    num_mats = max(1, len(obj.material_slots))
    gap = 0.05
    usable_width = max(0.05, 1.0 - gap * max(0, num_mats - 1))
    col_width = usable_width / num_mats

    for mat_idx in range(num_mats):
        bpy.ops.mesh.select_all(action='DESELECT')
        bm.faces.ensure_lookup_table()

        mat_faces = [f for f in bm.faces if f.material_index == mat_idx]
        if not mat_faces:
            continue

        for f in mat_faces:
            f.select_set(True)

        bm.select_flush(True)
        bmesh.update_edit_mesh(me)

        # Pack selected faces' UV islands
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin=0.01)

        # Refresh bmesh and scale/offset this material's UVs into its own strip
        bm = bmesh.from_edit_mesh(me)
        uv_layer = bm.loops.layers.uv.verify()
        x_min = mat_idx * (col_width + gap)

        for f in bm.faces:
            if f.select:
                for loop in f.loops:
                    uv = loop[uv_layer].uv
                    uv.x = x_min + (uv.x * col_width)

        bmesh.update_edit_mesh(me)

    bpy.ops.mesh.select_all(action='SELECT')
    bmesh.update_edit_mesh(me)