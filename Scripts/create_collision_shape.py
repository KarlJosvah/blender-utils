import bpy
import bmesh
from mathutils import Vector

# Godot:  "{name}-convcolonly"
# Unreal: "UCX_{name}_01"
NAME_PATTERN = "{name}-convcolonly"
NAME_PATTERN = "COL_{name}"
TAG = "is_collider"


def boxMesh(points, name, minThickness):
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    for i in range(3):
        if high[i] - low[i] < minThickness:
            mid = (high[i] + low[i]) / 2
            low[i] = mid - minThickness / 2
            high[i] = mid + minThickness / 2

    corners = [(x, y, z) for x in (low.x, high.x)
                         for y in (low.y, high.y)
                         for z in (low.z, high.z)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], faces)
    mesh.update()
    return mesh


def hullMesh(points, name, minThickness):
    bm = bmesh.new()
    try:
        for p in points:
            bm.verts.new(p)
        if len(bm.verts) >= 4:
            bmesh.ops.convex_hull(bm, input=bm.verts[:])
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()

        # Narrowest width of the hull, to detect flat results
        widths = [
            max(abs(f.normal.dot(v.co - f.verts[0].co)) for v in bm.verts)
            for f in bm.faces if f.normal.length > 0.5
        ]
        if not widths or min(widths) < minThickness:
            print(f"{name}: too flat for a hull, using a padded box")
            return boxMesh(points, name, minThickness)

        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        return mesh
    finally:
        bm.free()


def hasMotion(obj):
    anim = obj.animation_data
    animated = anim and (anim.action or anim.drivers or anim.nla_tracks)
    return bool(animated or obj.constraints or obj.rigid_body)


def createCollision(namePattern=NAME_PATTERN, originalIsParent=True,
                    collisionType="CONVEX_HULL", minThickness=0.01):
    builders = {"CONVEX_HULL": hullMesh, "BOUND_BOX": boxMesh}
    kind = collisionType.upper()
    if kind not in builders:
        raise ValueError(f"Unsupported collisionType '{collisionType}'")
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
        built.append((obj, name, builders[kind](points, name, minThickness)))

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


# Execute the function
# affixPosition accepts "SUFFIX" or "PREFIX"
# collisionType accepts "CONVEX_HULL" or "BOUND_BOX"

#createCollision(
#    originalIsParent=True,
#    collisionType="BOUND_BOX",
#)

createCollision(
    originalIsParent=True,
    collisionType="CONVEX_HULL",
)