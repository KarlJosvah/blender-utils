import bpy

def sync_mesh_names():
    # Iterate through all objects currently selected in the viewport
    for obj in bpy.context.selected_objects:
        # Check if the object is a Mesh type and has data
        if obj.type == 'MESH' and obj.data:
            # Get the name of the Object (the F2 name)
            object_name = obj.name
            
            # Assign that name to the Mesh Data (the green triangle panel)
            obj.data.name = object_name
            
            print(f"Synced: Object '{object_name}' -> Mesh '{obj.data.name}'")

if __name__ == "__main__":
    sync_mesh_names()