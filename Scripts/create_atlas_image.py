import bpy;
import math;
import colorsys;

# -----------------------------
# CONFIG
# -----------------------------
ATLAS_SIZE = 512;
BLOCK_WIDTH = 32;
BLOCK_HEIGHT = 128;

# -----------------------------
# STEP 1: COLLECT MATERIAL COLORS
# -----------------------------
materials_data = [];

for mat in bpy.data.materials:
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                color = node.inputs['Base Color'].default_value;
                r, g, b = color[0], color[1], color[2];
                h, s, v = colorsys.rgb_to_hsv(r, g, b);
                materials_data.append({
                    "name": mat.name,
                    "color": (r, g, b, 1.0),
                    "hue": h
                });
                break;

# -----------------------------
# STEP 2: SORT COLORS BY HUE
# -----------------------------
materials_data.sort(key=lambda x: x["hue"]);

# -----------------------------
# STEP 3: CREATE ATLAS IMAGE
# -----------------------------
image = bpy.data.images.new("Color_Atlas", width=ATLAS_SIZE, height=ATLAS_SIZE);

pixels = [0.0] * (ATLAS_SIZE * ATLAS_SIZE * 4);

# Mapping material -> UV center
uv_map = {};

x = 0;
y = 0;

for mat_data in materials_data:
    color = mat_data["color"];

    # Fill block
    for iy in range(BLOCK_HEIGHT):
        for ix in range(BLOCK_WIDTH):
            px = x + ix;
            py = y + iy;

            if px >= ATLAS_SIZE or py >= ATLAS_SIZE:
                continue;

            index = (py * ATLAS_SIZE + px) * 4;
            pixels[index:index+4] = color;

    # Store UV center (normalized)
    center_x = (x + BLOCK_WIDTH / 2) / ATLAS_SIZE;
    center_y = (y + BLOCK_HEIGHT / 2) / ATLAS_SIZE;

    uv_map[mat_data["name"]] = (center_x, center_y);

    # Move to next slot
    x += BLOCK_WIDTH;

    if x >= ATLAS_SIZE:
        x = 0;
        y += BLOCK_HEIGHT;

# Assign pixels
image.pixels = pixels;
image.pack();

# -----------------------------
# STEP 4: CREATE MASTER MATERIAL
# -----------------------------
master_mat = bpy.data.materials.new(name="Master_Material");
master_mat.use_nodes = True;

nodes = master_mat.node_tree.nodes;
links = master_mat.node_tree.links;

nodes.clear();

output = nodes.new(type='ShaderNodeOutputMaterial');
bsdf = nodes.new(type='ShaderNodeBsdfPrincipled');
tex = nodes.new(type='ShaderNodeTexImage');

tex.image = image;

links.new(tex.outputs['Color'], bsdf.inputs['Base Color']);
links.new(bsdf.outputs['BSDF'], output.inputs['Surface']);

# -----------------------------
# STEP 5: UV REMAP
# -----------------------------
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue;

    mesh = obj.data;

    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap");

    uv_layer = mesh.uv_layers.active.data;

    # Cache material indices
    mat_lookup = {};
    for i, mat in enumerate(mesh.materials):
        if mat:
            mat_lookup[i] = mat.name;

    for poly in mesh.polygons:
        mat_index = poly.material_index;

        if mat_index not in mat_lookup:
            continue;

        mat_name = mat_lookup[mat_index];

        if mat_name not in uv_map:
            continue;

        target_uv = uv_map[mat_name];

        for loop_index in poly.loop_indices:
            uv_layer[loop_index].uv = target_uv;

    # Remove all materials
    mesh.materials.clear();

    # Assign master material
    mesh.materials.append(master_mat);

print("Color Atlas + UV Remap Completed");