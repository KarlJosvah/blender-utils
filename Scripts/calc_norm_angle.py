import bpy
import bmesh
import math
from mathutils import Vector

# ---- SETTINGS -------------------------------------------------
# Direction the selected face's normal should point to:
# "X", "-X", "Y", "-Y", "Z", "-Z"
# "-Y" = face looks toward you in Front view (numpad 1)
# "Y"  = face looks toward you in Back view (ctrl+numpad 1)
TARGET_AXIS = "X"

# Rotate the object's children along with the mesh
ROTATE_CHILDREN = True
# ---------------------------------------------------------------

AXES = {
    "X":  Vector((1, 0, 0)),  "-X": Vector((-1, 0, 0)),
    "Y":  Vector((0, 1, 0)),  "-Y": Vector((0, -1, 0)),
    "Z":  Vector((0, 0, 1)),  "-Z": Vector((0, 0, -1)),
}
target = AXES[TARGET_AXIS.upper()]

obj = bpy.context.edit_object
bm = bmesh.from_edit_mesh(obj.data)

face = bm.faces.active or next((f for f in bm.faces if f.select), None)
if face is None:
    raise RuntimeError("No face selected")

n = face.normal.normalized()

print("Current normal:", n)
print(f"Angle to target {TARGET_AXIS}: {math.degrees(n.angle(target)):.4f} degrees")

rot = n.rotation_difference(target)
print("Rotation (Euler, degrees):", [round(math.degrees(a), 4) for a in rot.to_euler()])

# --- Rotate the mesh (local space, around the object's origin) ---
bmesh.ops.rotate(
    bm,
    cent=Vector((0, 0, 0)),
    matrix=rot.to_matrix(),
    verts=bm.verts,
)
bmesh.update_edit_mesh(obj.data)

# --- Rotate the children the same way ---
if ROTATE_CHILDREN:
    M = obj.matrix_world.copy()
    R = rot.to_matrix().to_4x4()
    # Same rotation, expressed in world space around the parent's origin
    world_rot = M @ R @ M.inverted()

    for child in obj.children:   # grandchildren follow their own parent
        child.matrix_world = world_rot @ child.matrix_world
        print("Rotated child:", child.name)

print(f"Angle after rotation: {math.degrees(face.normal.angle(target)):.6f} degrees")