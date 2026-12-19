from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"D:\workspace\MHW-IAS\jobs\TelibokaV8")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "analysis" / "manuka_ias_build.blend"))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH" and "HD2BT_PartSlot" in obj.keys()]
    base = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    minimum_z = min(point.z for point in points)
    maximum_z = max(point.z for point in points)
    print(f"Before ground adjustment: minZ={minimum_z}, maxZ={maximum_z}", flush=True)
    offset = -minimum_z
    bpy.context.view_layer.objects.active = base
    bpy.ops.object.mode_set(mode="EDIT")
    translation = Matrix.Translation((0.0, 0.0, offset))
    for bone in base.data.edit_bones:
        bone.matrix = translation @ bone.matrix
    bpy.ops.object.mode_set(mode="OBJECT")
    base.location = (0.0, 0.0, 0.0)
    for obj in meshes:
        obj.data.transform(translation)
        if not obj.data.vertex_colors:
            layer = obj.data.vertex_colors.new(name="Color")
            for item in layer.data:
                item.color = (1.0, 1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    print(
        f"After ground adjustment: minZ={min(point.z for point in points)}, "
        f"maxZ={max(point.z for point in points)}, baseZ={base.location.z}",
        flush=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "analysis" / "manuka_ias_build_ground.blend"))


if __name__ == "__main__":
    main()
