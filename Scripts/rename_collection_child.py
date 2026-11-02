import bpy;

def rename_meshes_to_collection():
    for collection in bpy.data.collections:
        base_name = collection.name;
        
        # Filter for mesh objects only within this collection
        meshes = [obj for obj in collection.objects if obj.type == 'MESH'];
        
        for index, obj in enumerate(meshes, start=1):
            # Construct the new name with a 3-digit suffix
            newName = f"{base_name}.{index:03}";
            
            # Rename the Object (the orange icon in the Outliner)
            obj.name = newName;
            
            # Rename the Object Data (the green triangle icon/mesh data)
            if obj.data is not None:
                obj.data.name = newName;

if __name__ == "__main__":
    rename_meshes_to_collection();