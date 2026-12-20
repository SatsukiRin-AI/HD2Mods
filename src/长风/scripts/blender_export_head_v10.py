from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from blender_export_ias_v10 import (
    add_material_entries,
    add_original_package,
    add_texture_entries,
    assign_materials,
    configure_batch_settings,
    load_sdk,
)

OUTPUT = Path(os.environ.get("IAS_OUTPUT_DIR", str(ROOT / "build" / "output_head")))
OUTPUT.mkdir(parents=True, exist_ok=True)


def main():
    for path in OUTPUT.rglob("*"):
        if path.is_file():
            path.unlink()
    configure_batch_settings()
    bpy.context.scene.hd2bt_settings.publish_rig_gender = "FEMALE"
    sdk = load_sdk(config_name="aq_sdk_head.ini")
    bpy.ops.wm.open_mainfile(filepath=os.environ.get("IAS_BUILD_FILE", str(ROOT / "analysis" / "manuka_ias_build.blend")))
    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    base = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
    mesh = bpy.data.meshes.new("Manuka_HiddenHelmet")
    mesh.from_pydata([(0.0, 0.0, 0.0)], [], [])
    mesh.update()
    obj = bpy.data.objects.new("Manuka_HiddenHelmet", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = base
    group = obj.vertex_groups.new(name="neck")
    group.add([0], 1.0, "REPLACE")
    modifier = obj.modifiers.new(name="Armature", type="ARMATURE")
    modifier.object = base
    obj["HD2BT_PartSlot"] = "Head"
    obj["HD2BT_VariantKind"] = "BASE"
    obj["HD2BT_BaseGroup"] = "Manuka"
    obj["Z_ObjectID"] = "0"
    obj["MeshInfoIndex"] = 0
    obj["BoneInfoIndex"] = 0
    material = bpy.data.materials.get(next(iter(json.loads((ROOT/'mapping.json').read_bytes())))) or bpy.data.materials.new(next(iter(json.loads((ROOT/'mapping.json').read_bytes()))))
    mesh.materials.append(material)

    archive_id = os.environ.get("IAS_ARCHIVE_ID", "b68f33f2cdd058da")
    original = sdk.Global_TocManager.LoadArchive(
        str(ROOT / "build" / "stock_archives" / archive_id), True, False
    )
    reference = sdk.Global_TocManager.LoadArchive(
        str((Path(__file__).resolve().parents[3] / "snow/reference_sr24") / "082f22454170efd6.patch_0"), False, False
    )
    sdk.Global_TocManager.LoadArchive(
        str(ROOT / "build" / "stock_archives" / "9ba626afa44a3aa3"), False, False
    )
    bpy.ops.helldiver2.archive_createpatch()
    patch = sdk.Global_TocManager.ActivePatch
    textures = add_texture_entries(sdk, patch, reference)
    material_ids = add_material_entries(sdk, patch, reference, textures)
    assign_materials(material_ids)
    bpy.context.scene["HD2IR_ProjectId"] = os.environ.get("IAS_PROJECT_ID", "55424f2686824f81b740858903c52d95")
    settings = bpy.context.scene.Hd2ToolPanelSettings
    settings.IndependentPackagingMode = True
    settings.IndependentIncludePhysics = False
    settings.IndependentProjectName = "ChangfengCM21Fix2"
    settings.IndependentAuthorName = ""
    settings.IndependentAuthorHomepage = ""
    settings.IsChangeOutPath = True
    settings.NewPatchOutPath = str(OUTPUT)
    settings.IsRenamePatch = True
    settings.NewPatchName = "9ba626afa44a3aa3.patch_1"
    obj.hide_set(False)
    obj.hide_viewport = False
    obj.hide_select = False
    obj.select_set(True)
    print("HEAD PREFLIGHT", bpy.ops.helldiver2.independent_package_preflight(), flush=True)
    print("HEAD SAVE", bpy.ops.helldiver2.independent_package_save(), flush=True)
    print("HEAD EXPORT", bpy.ops.helldiver2.archive_export(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "build" / "v10_export_head_project.blend"))
    files = [str(path.relative_to(OUTPUT)) for path in sorted(OUTPUT.rglob("*")) if path.is_file()]
    (ROOT / "analysis" / "v10_export_head_results.json").write_text(
        json.dumps({"files": files}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("HEAD EXPORT COMPLETE", files, flush=True)


if __name__ == "__main__":
    main()
