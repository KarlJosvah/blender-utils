import bpy

def join_children_to_parents():
    # Store the initial selection to iterate over
    initial_selection = list(bpy.context.selected_objects);

    for parent in initial_selection:
        # Check if the object still exists and has children
        if parent and parent.children:
            # Clear current selection to focus on this specific group
            bpy.ops.object.select_all(action='DESELECT');

            # Select the parent and all its direct children
            parent.select_set(True);
            for child in parent.children:
                child.select_set(True);

            # Set the parent as the active object so everything joins into it
            bpy.context.view_layer.objects.active = parent;

            # Perform the join
            bpy.ops.object.join();

    # Restore selection to the original parents (who now contain their children)
    for obj in initial_selection:
        try:
            obj.select_set(True);
        except ReferenceError:
            # If an object was a child of another selected object, 
            # it no longer exists as a separate entity.
            pass;

if __name__ == "__main__":
    join_children_to_parents();