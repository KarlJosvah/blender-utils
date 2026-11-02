import bpy;

obj = bpy.context.active_object;

# Create a list of (name, material) tuples
mats = [(slot.material.name, slot.material) for slot in obj.material_slots if slot.material];

# Sort the list by name
mats.sort();

# Reassign materials to slots in order
for i, (name, mat) in enumerate(mats):
    obj.material_slots[i].link = "DATA";
    obj.material_slots[i].material = mat;