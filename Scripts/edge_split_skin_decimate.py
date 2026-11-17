import bpy
import bmesh

# Get the active object
obj = bpy.context.active_object

if obj and obj.type == 'MESH':
    # 1. Switch to Edit Mode and split all edges
    bpy.ops.object.mode_set(mode='EDIT')
    mesh = obj.data
    bm = bmesh.from_edit_mesh(mesh)
    bmesh.ops.split_edges(bm, edges=bm.edges)
    bmesh.update_edit_mesh(mesh)
    
    # 2. Separate every loose edge into its own distinct object
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    
    # 3. Add Skin and Decimate modifiers to every resulting separate object
    for o in bpy.context.selected_objects:
        if o.type == 'MESH':
            # Add Skin modifier if it doesn't already exist
            if not any(mod.type == 'SKIN' for mod in o.modifiers):
                o.modifiers.new(name="Skin", type='SKIN')
            
            # Add Decimate modifier if it doesn't already exist
            if not any(mod.type == 'DECIMATE' for mod in o.modifiers):
                decimate_mod = o.modifiers.new(name="Decimate", type='DECIMATE')
                decimate_mod.decimate_type = 'DISSOLVE'  # 'DISSOLVE' corresponds to Planar mode in the UI
                decimate_mod.angle_limit = 0.0349066     # Roughly 2 degrees in radians

    print(f"Successfully processed {len(bpy.context.selected_objects)} edge objects with Skin and Decimate modifiers!")