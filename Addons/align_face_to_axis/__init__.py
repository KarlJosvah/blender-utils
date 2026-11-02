bl_info = {
    "name": "Align Face to Axis",
    "author": "NagaX_Jsvh",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Align Face",
    "description": "Rotates a mesh around a chosen axis so the average normal of selected faces aligns with a target direction",
    "category": "Mesh",
}

import math

import bmesh
import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup
from mathutils import Matrix, Vector

AXES = {
    "X": Vector((1, 0, 0)),
    "-X": Vector((-1, 0, 0)),
    "Y": Vector((0, 1, 0)),
    "-Y": Vector((0, -1, 0)),
    "Z": Vector((0, 0, 1)),
    "-Z": Vector((0, 0, -1)),
}

ROTATION_AXES = {
    "X": Vector((1, 0, 0)),
    "Y": Vector((0, 1, 0)),
    "Z": Vector((0, 0, 1)),
    "FREE": None,
}


class AlignFaceProps(PropertyGroup):
    target_axis: EnumProperty(
        name="Face Looks Toward",
        description="World direction the face normal should point to",
        items=[
            ("X", "+X", "Right view"),
            ("-X", "-X", "Left view"),
            ("Y", "+Y", "Back view"),
            ("-Y", "-Y", "Front view"),
            ("Z", "+Z", "Top view"),
            ("-Z", "-Z", "Bottom view"),
        ],
        default="-Y",
    )
    rotation_axis: EnumProperty(
        name="Rotate Around Axis",
        description="Axis to restrict rotation to (e.g., Z for yaw alignment while preserving pitch/roll)",
        items=[
            ("Z", "Z Axis (Yaw)", "Rotate only around Z (preserves pitch and roll)"),
            ("X", "X Axis (Pitch)", "Rotate only around X"),
            ("Y", "Y Axis (Roll)", "Rotate only around Y"),
            ("FREE", "Free (Full 3D)", "Unrestricted full 3D rotation"),
        ],
        default="Z",
    )
    rotate_children: BoolProperty(
        name="Rotate Children",
        description="Also rotate the direct children of the object around its origin",
        default=True,
    )


class MESH_OT_align_face_to_axis(Operator):
    bl_idname = "mesh.align_face_to_axis"
    bl_label = "Align Face to Axis"
    bl_description = "Rotate mesh around a constraint axis so the average normal of selected faces points along the target direction"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        obj = context.edit_object
        return obj is not None and obj.type == "MESH" and context.mode == "EDIT_MESH"

    def execute(self, context):
        props = context.scene.align_face_props
        target = AXES[props.target_axis]

        obj = context.edit_object
        bm = bmesh.from_edit_mesh(obj.data)
        bm.faces.ensure_lookup_table()

        # Collect all selected faces
        selected_faces = [f for f in bm.faces if f.select]
        if not selected_faces:
            self.report({"ERROR"}, "No faces selected")
            return {"CANCELLED"}

        # Transform matrix for world normals
        m = obj.matrix_world.copy()
        m3 = m.to_3x3().normalized()

        # Calculate the average normal of all selected faces in world space
        n_world = Vector((0, 0, 0))
        for f in selected_faces:
            n_world += (m3 @ f.normal).normalized()
        
        if n_world.length_squared < 1e-6:
            self.report({"ERROR"}, "Selected faces have conflicting opposing normals")
            return {"CANCELLED"}
        n_world.normalize()

        angle_before = math.degrees(n_world.angle(target))

        # Compute rotation matrix based on axis constraint
        if props.rotation_axis == "FREE":
            rot_mat_3x3 = n_world.rotation_difference(target).to_matrix()
        else:
            c_axis = ROTATION_AXES[props.rotation_axis]
            # Project average normal and target onto the plane orthogonal to the constraint axis
            n_proj = n_world - (n_world.dot(c_axis)) * c_axis
            target_proj = target - (target.dot(c_axis)) * c_axis

            if n_proj.length_squared < 1e-6 or target_proj.length_squared < 1e-6:
                self.report({"ERROR"}, "Normal or target vector is parallel to the chosen rotation axis")
                return {"CANCELLED"}

            n_proj.normalize()
            target_proj.normalize()

            # Rotation difference in that projected plane
            rot_mat_3x3 = n_proj.rotation_difference(target_proj).to_matrix()

        rot_world_4x4 = rot_mat_3x3.to_4x4()

        # The same rotation expressed in the mesh's local space
        rot_local = m3.inverted() @ rot_mat_3x3 @ m3

        # --- Rotate the mesh around the object's origin ---
        bmesh.ops.rotate(
            bm,
            cent=Vector((0, 0, 0)),
            matrix=rot_local,
            verts=bm.verts,
        )
        bm.normal_update()
        bmesh.update_edit_mesh(obj.data)

        # --- Rotate direct children around the object's origin ---
        count = 0
        if props.rotate_children:
            origin = m.translation.copy()
            world_rot = (
                Matrix.Translation(origin)
                @ rot_world_4x4
                @ Matrix.Translation(-origin)
            )
            for child in obj.children:
                child.matrix_world = world_rot @ child.matrix_world
                count += 1

        # Re-evaluate average normal after rotation
        m_after = obj.matrix_world.copy().to_3x3().normalized()
        n_after = Vector((0, 0, 0))
        for f in selected_faces:
            n_after += (m_after @ f.normal).normalized()
        n_after.normalize()
        angle_after = math.degrees(n_after.angle(target))

        msg = f"Angle to {props.target_axis}: {angle_before:.3f} -> {angle_after:.3f} deg ({len(selected_faces)} faces averaged)"
        if props.rotate_children:
            msg += f" | {count} child(ren) rotated"
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class VIEW3D_PT_align_face(Panel):
    bl_label = "Align Face to Axis"
    bl_idname = "VIEW3D_PT_align_face"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Align Face"
    bl_context = "mesh_edit"

    def draw(self, context):
        layout = self.layout
        props = context.scene.align_face_props

        layout.prop(props, "target_axis")
        layout.prop(props, "rotation_axis")
        layout.prop(props, "rotate_children")
        layout.separator()
        layout.operator(MESH_OT_align_face_to_axis.bl_idname, icon="ORIENTATION_NORMAL")


classes = (
    AlignFaceProps,
    MESH_OT_align_face_to_axis,
    VIEW3D_PT_align_face,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.align_face_props = PointerProperty(type=AlignFaceProps)


def unregister():
    del bpy.types.Scene.align_face_props
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()