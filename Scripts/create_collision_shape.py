import bpy
import bmesh
from math import cos, sin, sqrt, pi
from mathutils import Vector

# Godot:  "{name}-convcolonly"
# Unreal: "UCX_{name}_01"
NAME_PATTERN = "COL_{name}"
TAG = "is_collider"
SEGMENTS = 16  # sides around round shapes
RINGS = 4      # rings per hemisphere


def bounds(points, minThickness):
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    size = Vector([max(high[i] - low[i], minThickness) for i in range(3)])
    return (low + high) / 2, size


def meshFromHull(points, name):
    bm = bmesh.new()
    try:
        for p in points:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        return mesh
    finally:
        bm.free()


def boxMesh(points, name, minThickness, axis):
    center, size = bounds(points, minThickness)
    corners = [center + Vector((x * size.x, y * size.y, z * size.z)) / 2
               for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    return meshFromHull(corners, name)


def hullMesh(points, name, minThickness, axis):
    if len(points) >= 4:
        mesh = meshFromHull(points, name)
        # Narrowest width of the hull, to detect flat results
        widths = [
            max(abs(f.normal.dot(v.co - mesh.vertices[f.vertices[0]].co))
                for v in mesh.vertices)
            for f in mesh.polygons if f.normal.length > 0.5
        ]
        if widths and min(widths) >= minThickness:
            return mesh
        bpy.data.meshes.remove(mesh)
    print(f"{name}: too flat for a hull, using a box")
    return boxMesh(points, name, minThickness, axis)


def roundMesh(shape, points, name, minThickness, axis):
    center, size = bounds(points, minThickness)
    if shape == "SPHERE":
        a = 2
    elif axis == "AUTO":
        a = max(range(3), key=lambda i: size[i])  # longest side
    else:
        a = "XYZ".index(axis)
    u, v = (a + 1) % 3, (a + 2) % 3

    # Each point as (distance from the axis, height along the axis)
    local = [(sqrt((p[u] - center[u]) ** 2 + (p[v] - center[v]) ** 2),
              abs(p[a] - center[a])) for p in points]

    if shape == "SPHERE":
        radius = max((p - center).length for p in points)
    else:
        radius = max(d for d, _ in local)
    radius = max(radius, minThickness / 2)

    half = 0.0  # half length of the straight section
    if shape == "CYLINDER":
        half = size[a] / 2
    elif shape == "CAPSULE":
        half = max(max(h - sqrt(max(radius ** 2 - d ** 2, 0))
                       for d, h in local), 0.0)

    # Enlarge so the flat faces don't cut into the mesh
    outer = radius / cos(pi / SEGMENTS)
    if shape != "CYLINDER":
        outer /= cos(pi / (4 * RINGS))

    if shape == "CYLINDER":
        profile = [(outer, -half), (outer, half)]
    else:
        profile = []
        for k in range(RINGS + 1):
            t = k * pi / (2 * RINGS)
            r, z = outer * cos(t), half + outer * sin(t)
            profile += [(r, z), (r, -z)]

    verts = set()
    for r, z in profile:
        for s in range(SEGMENTS):
            angle = 2 * pi * s / SEGMENTS
            p = [0.0, 0.0, 0.0]
            p[u] = center[u] + r * cos(angle)
            p[v] = center[v] + r * sin(angle)
            p[a] = center[a] + z
            verts.add(tuple(round(c, 6) for c in p))
    return meshFromHull(verts, name)


def sphereMesh(*args):
    return roundMesh("SPHERE", *args)


def cylinderMesh(*args):
    return roundMesh("CYLINDER", *args)


def capsuleMesh(*args):
    return roundMesh("CAPSULE", *args)


BUILDERS = {
    "CONVEX_HULL": hullMesh,
    "BOX": boxMesh,
    "SPHERE": sphereMesh,
    "CYLINDER": cylinderMesh,
    "CAPSULE": capsuleMesh,
}


def hasMotion(obj):
    anim = obj.animation_data
    animated = anim and (anim.action or anim.drivers or anim.nla_tracks)
    return bool(animated or obj.constraints or obj.rigid_body)


def createCollision(namePattern=NAME_PATTERN, originalIsParent=True,
                    collisionType="CONVEX_HULL", minThickness=0.01,
                    axis="AUTO"):
    kind = collisionType.upper()
    axis = axis.upper()
    if kind not in BUILDERS:
        raise ValueError(f"Unsupported collisionType '{collisionType}'")
    if axis not in {"AUTO", "X", "Y", "Z"}:
        raise ValueError(f"Unsupported axis '{axis}'")
    if "{name}" not in namePattern:
        raise ValueError("namePattern must contain {name}")
    if minThickness <= 0:
        raise ValueError("minThickness must be positive")

    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # Build all geometry before changing any parenting
    built = []
    for obj in list(bpy.context.selected_objects):
        if obj.type != 'MESH' or obj.get(TAG):
            continue
        name = namePattern.format(name=obj.name)
        if name in bpy.data.objects:
            print(f"Skipping {obj.name}: {name} already exists")
            continue
        if not originalIsParent and hasMotion(obj):
            print(f"Skipping {obj.name}: has animation, constraints or physics")
            continue

        evaluated = obj.evaluated_get(depsgraph)
        points = [v.co.copy() for v in evaluated.to_mesh().vertices]
        evaluated.to_mesh_clear()
        if not points:
            print(f"Skipping {obj.name}: no vertices")
            continue
        mesh = BUILDERS[kind](points, name, minThickness, axis)
        built.append((obj, name, mesh))

    for obj, name, mesh in built:
        col = bpy.data.objects.new(name, mesh)
        if col.name != name:  # Blender shortened or renamed it
            print(f"Skipping {obj.name}: could not use the name {name}")
            bpy.data.objects.remove(col)
            bpy.data.meshes.remove(mesh)
            continue
        col[TAG] = True
        col.display_type = 'WIRE'
        for collection in obj.users_collection:
            collection.objects.link(col)

        if originalIsParent:
            col.parent = obj
        else:
            col.parent = obj.parent
            col.parent_type = obj.parent_type
            col.parent_bone = obj.parent_bone
            col.parent_vertices = obj.parent_vertices
            col.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
            col.matrix_basis = obj.matrix_basis.copy()

            obj.parent = col
            obj.parent_type = 'OBJECT'
            obj.matrix_parent_inverse.identity()
            obj.matrix_basis.identity()
        print(f"Created {col.name} for {obj.name}")


class OBJECT_OT_create_collision(bpy.types.Operator):
    bl_idname = "object.create_collision"
    bl_label = "Create Collision"
    bl_options = {'REGISTER', 'UNDO'}

    collisionType: bpy.props.EnumProperty(
        name="Shape",
        items=[(k, k.replace("_", " ").title(), "") for k in BUILDERS])
    axis: bpy.props.EnumProperty(
        name="Axis (cylinder, capsule)",
        items=[(k, k.title(), "") for k in ("AUTO", "X", "Y", "Z")])
    originalIsParent: bpy.props.BoolProperty(
        name="Original is parent", default=True)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        createCollision(collisionType=self.collisionType, axis=self.axis,
                        originalIsParent=self.originalIsParent)
        return {'FINISHED'}


if __name__ == "__main__":
    if hasattr(bpy.types, "OBJECT_OT_create_collision"):
        bpy.utils.unregister_class(bpy.types.OBJECT_OT_create_collision)
    bpy.utils.register_class(OBJECT_OT_create_collision)
    bpy.ops.object.create_collision('INVOKE_DEFAULT')