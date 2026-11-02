import bpy;

def delete_all_empties():
    # Iterate through all objects in the current scene
    for obj in bpy.context.scene.objects:
        # Check if the object is an empty (type 'EMPTY')
        if obj.type == 'EMPTY':
            # Select the object so it can be removed
            obj.select_set(True);
        else:
            # Ensure non-empty objects are deselected
            obj.select_set(False);
    
    # Delete the selected objects
    bpy.ops.object.delete();

# Execute the function
delete_all_empties();