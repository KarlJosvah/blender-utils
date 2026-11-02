import bpy;

# Get the selected objects from the current context
selected_objects = bpy.context.selected_objects;

for obj in selected_objects:
    # Check if the object actually has modifiers
    if hasattr(obj, "modifiers"):
        for mod in obj.modifiers:
            # Check if the modifier is a Subdivision Surface type
            if mod.type == 'SUBSURF':
                # Set viewport levels
                mod.levels = 1;
                # Set render levels
                mod.render_levels = 1;
                print(f"Updated {mod.name} on {obj.name} to resolution 1;");