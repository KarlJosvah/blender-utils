import bpy;
import os;

# --- CONFIGURATION ---
# Set the absolute path to the folder containing the specific colormap.png for this group
target_folder = r"D:\WorkSpace\blender\Project\GODOT\04\Textures\city";
# target_folder = r"D:\WorkSpace\blender\Project\GODOT\04\Textures\roads";
# target_folder = r"D:\WorkSpace\blender\Project\GODOT\04\Textures\modular";
image_name = "colormap.png";
# ---------------------

def update_group_textures(folder_path, filename):
    full_path = os.path.join(folder_path, filename);

    # Verify file exists before proceeding
    if not os.path.exists(full_path):
        print(f"Error: {full_path} not found.");
        return;

    print(full_path);

    # Iterate through selected objects
    for obj in bpy.context.selected_objects:
        if obj.type == 'MESH':
            for slot in obj.material_slots:
                if slot.material and slot.material.use_nodes:
                    nodes = slot.material.node_tree.nodes;
                    # Look for Image Texture nodes using the target name
                    for node in nodes:
                        if node.type == 'TEX_IMAGE' and node.image:
                            # Check if the node is currently looking for 'colormap.png'
                            if node.image.name.startswith(filename):
                                # Load the new image and assign it
                                new_img = bpy.data.images.load(full_path, check_existing=True);
                                node.image = new_img;
                                print(f"Updated {obj.name} to use {full_path}");

update_group_textures(target_folder, image_name);