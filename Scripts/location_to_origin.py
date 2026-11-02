from mathutils import Vector;
import bpy;

def set_origin_to_coordinates(obj, target_coords):
    # Ensure we are in object mode
    if bpy.context.active_object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT');

    # The target coordinate as a Vector
    target = Vector(target_coords);

    # Calculate the difference between the current origin and the target
    delta = target - obj.location;

    # Move the geometry in the opposite direction of the delta
    for vertex in obj.data.vertices:
        vertex.co -= delta;

    # Apply the shift to the object's location to keep it in place
    obj.location = target;


# Get all currently selected objects
selected_objects = bpy.context.selected_objects;

for obj in selected_objects:
    # keep the actual location
    temp_x = obj.location.x;
    temp_y = obj.location.y;
    # Set X and Y coordinates to 0
    # The Z coordinate remains untouched
    obj.location.x = 0;
    obj.location.y = 0;
    # move the orgin to the world origin
    set_origin_to_coordinates(obj, (0, 0, 0));
    # reset the location
    obj.location.x = temp_x;
    obj.location.y = temp_y;
