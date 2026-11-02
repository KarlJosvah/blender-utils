import bpy;

# Configuration - Change 'image_name' for each bake pass (e.g., "My_Diffuse", "My_Normal")
image_name = "Mesh_Albedo";
#image_name = "Mesh_Roughness";
#image_name = "Mesh_Emit";
#image_name = "Mesh_Normal";
coeff = 2;
image_width = 1024 * coeff;
image_height = 1024 * coeff;

# Get the active object
obj = bpy.context.active_object;

if obj and obj.type == 'MESH':
    # 1. Ensure the image exists
    if image_name not in bpy.data.images:
        bpy.data.images.new(image_name, width=image_width, height=image_height);
    
    target_image = bpy.data.images[image_name];

    # 2. Loop through all materials
    for slot in obj.material_slots:
        mat = slot.material;
        if mat and mat.use_nodes:
            nodes = mat.node_tree.nodes;
            
            # Identify or create the bake node
            # We use a specific name so the script can find it again later
            node_name = "ScriptedBakeNode";
            if node_name in nodes:
                img_node = nodes[node_name];
            else:
                img_node = nodes.new(type='ShaderNodeTexImage');
                img_node.name = node_name;
                img_node.label = "Bake Material";
            
            # Update the image and settings
            img_node.image = target_image;
            img_node.interpolation = 'Smart';
            
            if "Normal" in image_name or "Roughness" in image_name:
                img_node.image.colorspace_settings.name = 'Non-Color';
            else:
                img_node.image.colorspace_settings.name = 'sRGB';
            
            # 3. Make this node the ACTIVE one for the baker
            nodes.active = img_node;
            
            # Ensure it's selected (white outline)
            for n in nodes:
                n.select = False;
            img_node.select = True;
            
    print(f"Ready to bake: '{image_name}' is now active in all materials.");
else:
    print("Error: No mesh object selected.");