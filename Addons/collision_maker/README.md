# Collision Maker 1.1.0

Creates collision meshes for the selected mesh objects.

## Install
1. Blender 4.2+: Edit > Preferences > Get Extensions > top-right menu > Install from Disk.
   Older: Edit > Preferences > Add-ons > Install.
2. Choose `collision_maker.zip` (do not unzip) and enable **Collision Maker**.

## Use
Select meshes, press N in the 3D Viewport, open the **Collision** tab,
choose settings and press **Create Collision**. Ctrl+Z undoes it.

## Settings
- **Shape:** Box, Sphere, Cylinder, Capsule, Convex Hull.
- **Axis:** cylinder and capsule only. Auto uses the longest local side.
- **Naming:** Godot `{name}-convcolonly`; Unreal `UBX_/USP_/UCP_/UCX_{name}_01`;
  Custom (must contain `{name}`).
- **Original is parent:** off makes the collider the parent.
- **Min thickness:** keeps flat shapes from having no volume.

## Good to know
- Apply scale (Ctrl+A) first, especially for spheres and capsules.
- Existing collider names are skipped. Delete the old collider to regenerate.
- With "Original is parent" off, animated, constrained or physics objects are skipped.
- Skinned characters get a static shape from the current pose.
- Skip messages appear in Blender's Info editor.

## Collision Visibility
Hide or Show works on the selection (and its children), or on everything if
nothing is selected. Matching ignores case and Blender's `.001` numbering.
- Godot: `-colonly`, `-convcolonly` (optional: `-col`, `-convcol`)
- Unity: `COL_`, `_col`, `_collider` (common habits, not an engine rule)
- Unreal: `UBX_`, `USP_`, `UCP_`, `UCX_`
- Custom: add rows with +, then choose Prefix, Suffix or Contains.
  The list is saved in the .blend file.
