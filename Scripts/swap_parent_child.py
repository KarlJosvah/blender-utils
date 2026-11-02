import bpy;

def swap_parent_child():
    # Ensure we are in object mode
    if bpy.ops.object.mode_set.poll():
        bpy.ops.object.mode_set(mode='OBJECT');

    selected_objects = bpy.context.selected_objects;

    for obj in selected_objects:
        # Check if the object has any children
        if obj.children:
            # Target the first child
            child = obj.children[0];

            # Store world matrices to maintain visual positions
            parent_matrix = obj.matrix_world.copy();
            child_matrix = child.matrix_world.copy();

            # 1. Clear the child's current parent relationship
            # We keep transform to prevent the child from jumping
            child.parent = None;
            child.matrix_world = child_matrix;

            # 2. Make the original parent a child of the original child
            obj.parent = child;
            
            # 3. Re-apply the original parent's world matrix 
            # This ensures it stays where it was in 3D space
            obj.matrix_world = parent_matrix;

            print(f"Swapped: {child.name} is now the parent of {obj.name}");
        else:
            print(f"Skipping {obj.name}: No children found.");

if __name__ == "__main__":
    swap_parent_child();