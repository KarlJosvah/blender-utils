import bpy
from mathutils import Vector

AXIS = "Y" # Choose "X", "Y", or "Z"
TARGET_SIZE = 0.025 # Target size in Blender scene units (meters)

axis_index = {"X": 0, "Y": 1, "Z": 2}[AXIS.upper()]

for obj in bpy.context.selected_objects:
    if not obj.bound_box:
        continue

    world_corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    min_val = min(pt[axis_index] for pt in world_corners)
    max_val = max(pt[axis_index] for pt in world_corners)
    current_size = max_val - min_val

    if current_size <= 1e-6:
        print(f"Skipping '{obj.name}': size along {AXIS} is zero.")
        continue

    scale_factor = TARGET_SIZE / current_size
    obj.scale *= scale_factor