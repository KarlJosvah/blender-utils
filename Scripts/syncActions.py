import bpy;

# This script sets the action for all selected objects 
# based on a specific name prefix.

def syncActions(actionName):
    selectedObjects = bpy.context.selected_objects;
    
    for obj in selectedObjects:
        if obj.animation_data:
            # Look for an action that belongs to this object 
            # or matches the target name
            newAction = bpy.data.actions.get(actionName);
            if newAction:
                obj.animation_data.action = newAction;

# Usage: Select all body parts and run
syncActions("static");