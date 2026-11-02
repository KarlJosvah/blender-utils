import bpy;

# Iterate through all objects currently selected in the viewport
for obj in bpy.context.selected_objects:
    # Check if the object actually supports materials (like a Mesh)
    if obj.type == 'MESH':
        # Clear the material slots list entirely
        obj.data.materials.clear();