"""Collision Maker: create collision meshes for game engines."""

bl_info = {
    "name": "Collision Maker",
    "author": "Your Name",
    "version": (1, 1, 0),
    "blender": (3, 6, 0),
    "location": "3D Viewport > Sidebar (N) > Collision",
    "description": "Create box, sphere, cylinder, capsule or convex hull colliders",
    "category": "Object",
}

import bpy
import bmesh
from math import cos, sin, sqrt, pi
from mathutils import Vector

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


def createCollision(namePattern="COL_{name}", originalIsParent=True,
                    collisionType="CONVEX_HULL", minThickness=0.01,
                    axis="AUTO"):
    """Return (number created, list of skip messages)."""
    skipped = []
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
            skipped.append(f"Skipping {obj.name}: {name} already exists")
            continue
        if not originalIsParent and hasMotion(obj):
            skipped.append(f"Skipping {obj.name}: has animation, constraints or physics")
            continue

        evaluated = obj.evaluated_get(depsgraph)
        points = [v.co.copy() for v in evaluated.to_mesh().vertices]
        evaluated.to_mesh_clear()
        if not points:
            skipped.append(f"Skipping {obj.name}: no vertices")
            continue
        mesh = BUILDERS[kind](points, name, minThickness, axis)
        built.append((obj, name, mesh))

    created = 0
    for obj, name, mesh in built:
        col = bpy.data.objects.new(name, mesh)
        if col.name != name:  # Blender shortened or renamed it
            skipped.append(f"Skipping {obj.name}: could not use the name {name}")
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
        created += 1
    return created, skipped


UNREAL_PREFIX = {"BOX": "UBX", "SPHERE": "USP", "CAPSULE": "UCP",
                 "CYLINDER": "UCX", "CONVEX_HULL": "UCX"}


def patternFor(settings):
    if settings.naming == "GODOT":
        return "{name}-convcolonly"
    if settings.naming == "UNREAL":
        return UNREAL_PREFIX[settings.shape] + "_{name}_01"
    return settings.customPattern


PRESETS = {
    "godot": [("SUFFIX", "-colonly"), ("SUFFIX", "-convcolonly")],
    "godot_mesh": [("SUFFIX", "-col"), ("SUFFIX", "-convcol")],
    "unity": [("PREFIX", "COL_"), ("SUFFIX", "_col"), ("SUFFIX", "_collider")],
    "unreal": [("PREFIX", "UBX_"), ("PREFIX", "USP_"),
               ("PREFIX", "UCP_"), ("PREFIX", "UCX_")],
}


class CollisionAffix(bpy.types.PropertyGroup):
    text: bpy.props.StringProperty(name="Text", default="_hitbox")
    position: bpy.props.EnumProperty(
        name="Match",
        items=[("PREFIX", "Prefix", ""), ("SUFFIX", "Suffix", ""),
               ("CONTAINS", "Contains", "")],
        default="SUFFIX")
    enabled: bpy.props.BoolProperty(name="Enabled", default=True)


class CollisionMakerSettings(bpy.types.PropertyGroup):
    shape: bpy.props.EnumProperty(
        name="Shape", description="Collision shape to create",
        items=[(k, k.replace("_", " ").title(), "") for k in BUILDERS],
        default="BOX")
    axis: bpy.props.EnumProperty(
        name="Axis", description="Local axis for cylinders and capsules",
        items=[("AUTO", "Auto", "Longest side"), ("X", "X", ""),
               ("Y", "Y", ""), ("Z", "Z", "")])
    naming: bpy.props.EnumProperty(
        name="Naming", description="Collider naming convention",
        items=[("GODOT", "Godot", "{name}-convcolonly"),
               ("UNREAL", "Unreal", "UBX_, USP_, UCP_ or UCX_"),
               ("CUSTOM", "Custom", "Your own pattern")])
    customPattern: bpy.props.StringProperty(
        name="Pattern", description="Must contain {name}", default="COL_{name}")
    originalIsParent: bpy.props.BoolProperty(
        name="Original is parent",
        description="Off: the collider becomes the parent", default=True)
    minThickness: bpy.props.FloatProperty(
        name="Min thickness", description="In the object's local units",
        default=0.01, min=0.0001, precision=4)


    affixes: bpy.props.CollectionProperty(type=CollisionAffix)
    affixIndex: bpy.props.IntProperty()
    hideGodot: bpy.props.BoolProperty(
        name="Godot (collision only)", default=True)
    hideGodotMesh: bpy.props.BoolProperty(
        name="Godot -col / -convcol", default=False,
        description="These objects are also visible meshes in Godot")
    hideUnity: bpy.props.BoolProperty(name="Unity (common names)", default=True)
    hideUnreal: bpy.props.BoolProperty(name="Unreal", default=True)
    hideTagged: bpy.props.BoolProperty(
        name="Made by this add-on", default=True)
    includeRelated: bpy.props.BoolProperty(
        name="Check children of selection", default=True)


class OBJECT_OT_create_collision(bpy.types.Operator):
    """Create colliders for the selected mesh objects"""
    bl_idname = "object.create_collision"
    bl_label = "Create Collision"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return any(o.type == 'MESH' for o in context.selected_objects)

    def execute(self, context):
        s = context.scene.collision_maker
        try:
            created, skipped = createCollision(
                patternFor(s), s.originalIsParent, s.shape,
                s.minThickness, s.axis)
        except (ValueError, KeyError, IndexError) as error:
            self.report({'ERROR'}, f"Invalid settings: {error}")
            return {'CANCELLED'}
        for message in skipped:
            self.report({'WARNING'}, message)
        self.report({'INFO'},
                    f"Created {created} collider(s), skipped {len(skipped)}")
        return {'FINISHED'}


class VIEW3D_PT_collision_maker(bpy.types.Panel):
    bl_label = "Collision Maker"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Collision"

    def draw(self, context):
        s = context.scene.collision_maker
        layout = self.layout
        layout.use_property_split = True
        layout.prop(s, "shape")
        if s.shape in {"CYLINDER", "CAPSULE"}:
            layout.prop(s, "axis")
        layout.prop(s, "naming")
        if s.naming == "CUSTOM":
            layout.prop(s, "customPattern")
        layout.prop(s, "originalIsParent")
        layout.prop(s, "minThickness")
        layout.operator("object.create_collision", icon='MESH_CUBE')


def isCollision(obj, s):
    if s.hideTagged and obj.get(TAG):
        return True
    rules = []
    for key, on in (("godot", s.hideGodot), ("godot_mesh", s.hideGodotMesh),
                    ("unity", s.hideUnity), ("unreal", s.hideUnreal)):
        if on:
            rules += PRESETS[key]
    rules += [(a.position, a.text) for a in s.affixes if a.enabled and a.text]

    name = obj.name.lower()
    head, dot, number = name.rpartition(".")
    if dot and number.isdigit():  # ignore Blender's .001
        name = head
    for position, text in rules:
        text = text.lower()
        if ((position == "PREFIX" and name.startswith(text))
                or (position == "SUFFIX" and name.endswith(text))
                or (position == "CONTAINS" and text in name)):
            return True
    return False


def scopeObjects(context, s):
    selected = list(context.selected_objects)
    if not selected:
        return list(context.view_layer.objects)
    found = set(selected)
    if s.includeRelated:  # children, plus a collider used as parent
        for obj in selected:
            found.update(obj.children_recursive)
            if obj.parent and isCollision(obj.parent, s):
                found.add(obj.parent)
    return [o for o in found if o.name in context.view_layer.objects]


class OBJECT_OT_collision_visibility(bpy.types.Operator):
    """Hide or show collision objects in the viewport.
Uses the selection, or all objects if nothing is selected"""
    bl_idname = "object.collision_visibility"
    bl_label = "Collision Visibility"
    bl_options = {'REGISTER', 'UNDO'}

    hide: bpy.props.BoolProperty(default=True)

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def execute(self, context):
        s = context.scene.collision_maker
        count = 0
        for obj in scopeObjects(context, s):
            if isCollision(obj, s) and obj.hide_get() != self.hide:
                obj.hide_set(self.hide)
                count += 1
        verb = "Hid" if self.hide else "Showed"
        self.report({'INFO'}, f"{verb} {count} collision object(s)")
        return {'FINISHED'}


class OBJECT_OT_collision_affix(bpy.types.Operator):
    """Edit the custom name list"""
    bl_idname = "object.collision_affix"
    bl_label = "Edit Affix List"
    bl_options = {'REGISTER', 'UNDO'}

    action: bpy.props.EnumProperty(
        items=[(k, k.title(), "") for k in
               ("ADD", "REMOVE", "UP", "DOWN", "CLEAR")])

    def execute(self, context):
        s = context.scene.collision_maker
        items, i = s.affixes, s.affixIndex
        if self.action == "ADD":
            items.add()
            i = len(items) - 1
        elif self.action == "CLEAR":
            items.clear()
        elif not 0 <= i < len(items):
            return {'CANCELLED'}
        elif self.action == "REMOVE":
            items.remove(i)
            i -= 1
        else:
            j = i + (-1 if self.action == "UP" else 1)
            if not 0 <= j < len(items):
                return {'CANCELLED'}
            items.move(i, j)
            i = j
        s.affixIndex = max(0, min(i, len(items) - 1))
        return {'FINISHED'}


class COLLISION_UL_affixes(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data,
                  active_property, index=0, flt_flag=0):
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        row.prop(item, "text", text="", emboss=False)
        row.prop(item, "position", text="")


class COLLISION_MT_affixes(bpy.types.Menu):
    bl_label = "Affix List"

    def draw(self, context):
        for action, label in (("UP", "Move Up"), ("DOWN", "Move Down"),
                              ("CLEAR", "Delete All")):
            self.layout.operator("object.collision_affix",
                                 text=label).action = action


class VIEW3D_PT_collision_visibility(bpy.types.Panel):
    bl_label = "Collision Visibility"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Collision"

    def draw(self, context):
        s = context.scene.collision_maker
        layout = self.layout
        col = layout.column()
        for prop in ("hideGodot", "hideGodotMesh", "hideUnity",
                     "hideUnreal", "hideTagged", "includeRelated"):
            col.prop(s, prop)

        layout.label(text="Custom names:")
        row = layout.row()
        row.template_list("COLLISION_UL_affixes", "", s, "affixes",
                          s, "affixIndex", rows=3)
        side = row.column(align=True)
        side.operator("object.collision_affix", icon='ADD',
                      text="").action = "ADD"
        side.operator("object.collision_affix", icon='REMOVE',
                      text="").action = "REMOVE"
        side.separator()
        side.menu("COLLISION_MT_affixes", icon='DOWNARROW_HLT', text="")

        row = layout.row(align=True)
        row.operator("object.collision_visibility",
                     text="Hide", icon='HIDE_ON').hide = True
        row.operator("object.collision_visibility",
                     text="Show", icon='HIDE_OFF').hide = False


CLASSES = (CollisionAffix, CollisionMakerSettings, OBJECT_OT_create_collision,
           VIEW3D_PT_collision_maker,
           OBJECT_OT_collision_visibility, OBJECT_OT_collision_affix,
           COLLISION_UL_affixes, COLLISION_MT_affixes,
           VIEW3D_PT_collision_visibility)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.collision_maker = bpy.props.PointerProperty(
        type=CollisionMakerSettings)


def unregister():
    del bpy.types.Scene.collision_maker
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
