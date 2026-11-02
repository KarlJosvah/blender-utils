import bpy;

def createConvexCollisionWithParenting(suffix="-colonly", originalIsParent=True):
    # Store the initial selection
    originalSelected = list(bpy.context.selected_objects);
    
    # Deselect all to manage new selection
    bpy.ops.object.select_all(action='DESELECT');

    for obj in originalSelected:
        # 1. Duplicate the object to create the collision mesh
        collisionObj = obj.copy();
        if (obj.data is not None):
            collisionObj.data = obj.data.copy();
        
        # Link the new object to the same collection
        parentCollection = obj.users_collection[0] if obj.users_collection else bpy.context.scene.collection;
        parentCollection.objects.link(collisionObj);

        # 2. Rename collision object with suffix
        collisionObj.name = f"{obj.name}{suffix}";

        # 3. Apply Convex Hull to the collision mesh
        bpy.context.view_layer.objects.active = collisionObj;
        bpy.ops.object.mode_set(mode='EDIT');
        bpy.ops.mesh.select_all(action='SELECT');
        bpy.ops.mesh.convex_hull();
        bpy.ops.object.mode_set(mode='OBJECT');

        # 4. Clean up the collision mesh (remove materials)
        if (collisionObj.data is not None):
            collisionObj.data.materials.clear();

        # 5. Set viewport display to wire for clarity
        collisionObj.display_type = 'WIRE';

        # 6. Establish Parenting Relation:
        if (originalIsParent):
            # Collision mesh becomes a child of the original mesh
            collisionObj.parent = obj;
            collisionObj.matrix_parent_inverse = obj.matrix_world.inverted();
            print(f"Collision mesh parented to: {obj.name}");
        else:
            # Original mesh becomes a child of the collision mesh
            obj.parent = collisionObj;
            obj.matrix_parent_inverse = collisionObj.matrix_world.inverted();
            print(f"Generated convex collision parent for: {obj.name}");

# Execute the function
# Set originalIsParent=True to make the original mesh the parent
# Set originalIsParent=False to make the collision mesh the parent
createConvexCollisionWithParenting(originalIsParent=True);