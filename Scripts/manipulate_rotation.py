import bpy

class MNP_PT_ManipulatePanel(bpy.types.Panel):
    """Creates a Panel in the Object properties window"""
    bl_label = "Manipulate"
    bl_idname = "MNP_PT_manipulate"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Manipulate'

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        for i in range(1, 5):
            box = layout.box()
            box.label(text=f"Section {i}")
            
            # 1: Object Selector
            box.prop(scene, f"mnp_obj_{i}", text="Object")
            
            target_obj = getattr(scene, f"mnp_obj_{i}")
            
            # 2: Axis Selection (Radio Buttons)
            row = box.row(align=True)
            row.prop(scene, f"mnp_axis_{i}", expand=True)
            
            # 3: Euler Rotation
            if target_obj:
                axis = getattr(scene, f"mnp_axis_{i}")
                # Display the specific axis rotation from the object
                box.prop(target_obj, "rotation_euler", index="XYZ".index(axis), text=f"Rotation {axis}")
            else:
                box.label(text="No object selected", icon='ERROR')

def register():
    # Define properties globally on the scene for the UI to store data
    for i in range(1, 5):
        setattr(bpy.types.Scene, f"mnp_obj_{i}", 
            bpy.props.PointerProperty(type=bpy.types.Object, name=f"Object {i}"))
        
        setattr(bpy.types.Scene, f"mnp_axis_{i}", 
            bpy.props.EnumProperty(
                items=[('X', 'X', 'X Axis'), ('Y', 'Y', 'Y Axis'), ('Z', 'Z', 'Z Axis')],
                name="Axis",
                default='X'
            )
        )

    bpy.utils.register_class(MNP_PT_ManipulatePanel);

def unregister():
    bpy.utils.unregister_class(MNP_PT_ManipulatePanel);
    
    for i in range(1, 5):
        delattr(bpy.types.Scene, f"mnp_obj_{i}");
        delattr(bpy.types.Scene, f"mnp_axis_{i}");

if __name__ == "__main__":
    register();


#import bpy;

## This removes the UI class from the Blender registry
#try:
#    bpy.utils.unregister_class(bpy.types.MNP_PT_manipulate);
#except Exception:
#    pass;

## This cleans up the custom data properties added to the scene
#for i in range(1, 5):
#    if hasattr(bpy.types.Scene, f"mnp_obj_{i}"):
#        delattr(bpy.types.Scene, f"mnp_obj_{i}");
#    if hasattr(bpy.types.Scene, f"mnp_axis_{i}"):
#        delattr(bpy.types.Scene, f"mnp_axis_{i}");