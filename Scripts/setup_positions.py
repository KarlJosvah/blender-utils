import bpy;

# Configuration
nbPerLine = 20;
offset = 20;
globalOffsetX = 0.0;
globalOffsetY = 0.0;

# Initial grid coordinates
iX = -1 * (nbPerLine / 2);
iY = 0;

# Filter for selected objects only
selected_objs = bpy.context.selected_objects;

for obj in selected_objs:
    # Skip the object if it is a child of another object
    if obj.parent is not None:
        continue;

    # Calculate new position with global offsets
    new_x = (offset * iX) + globalOffsetX;
    new_y = (offset * iY) + globalOffsetY;
    
    obj.location = (new_x, new_y, obj.location.z);
    
    # Increment grid position
    iX += 1;
    if iX >= (nbPerLine / 2):
        iX = -1 * (nbPerLine / 2);
        iY += 1;