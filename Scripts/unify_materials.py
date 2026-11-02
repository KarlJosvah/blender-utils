import bpy;

def unify_materials():
    # Dictionary to store { (R, G, B, A): Master_Material_Object }
    color_map = {};
    
    # We first collect all materials to avoid modifying the collection while iterating
    all_materials = list(bpy.data.materials);
    
    print(f"Starting unification of {len(all_materials)} materials...");

    for mat in all_materials:
        # Ensure the material uses nodes and has a Principled BSDF
        if not mat.use_nodes or not mat.node_tree:
            continue;
        
        # Find the Principled BSDF node
        nodes = mat.node_tree.nodes;
        principled = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None);
        
        if principled:
            # Get the Base Color (default socket index 0)
            # We use a tuple of the color values as a dictionary key
            color_value = tuple(principled.inputs[0].default_value);
            
            if color_value not in color_map:
                # This is the first time we see this color; set as Master
                color_map[color_value] = mat;
                print(f"Master kept: {mat.name}");
            else:
                # We have seen this color before; replace this mat with the Master
                master_mat = color_map[color_value];
                
                # Skip if it's already the master
                if mat == master_mat:
                    continue;
                
                print(f"Replacing {mat.name} -> {master_mat.name}");
                
                # Remap all usages of the duplicate material to the master material
                mat.user_remap(master_mat);
                
                # Remove the duplicate material from the blend file
                bpy.data.materials.remove(mat);

    print("Unification complete. Run 'Clean Up -> Recursive Unused Data-Blocks' if needed.");

if __name__ == "__main__":
    unify_materials();