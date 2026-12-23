from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
from copy import deepcopy
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
TOOLS = (Path(__file__).resolve().parents[3] / "tools")
AQ = TOOLS / "HD2SDK_AQ_Modified"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(ROOT / "scripts"))
OUTPUT = Path(os.environ.get("IAS_OUTPUT_DIR", str(ROOT / "build" / "output")))
OUTPUT.mkdir(parents=True, exist_ok=True)
MATERIAL_MAP=json.loads((ROOT/'mapping.json').read_bytes())
DEFAULT_NORMAL = 0xBE7B0391992325EA


def load_sdk(config_name="aq_sdk.ini"):
    spec = importlib.util.spec_from_file_location(
        "HD2SDK_AQ_Modified", AQ / "__init__.py", submodule_search_locations=[str(AQ)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["HD2SDK_AQ_Modified"] = module
    spec.loader.exec_module(module)
    module.Global_configpath = str(ROOT / "analysis" / config_name)
    bpy.ops.preferences.addon_enable(module="HD2PhysBoneTool")
    bpy.ops.preferences.addon_enable(module="HD2SDK_AQ_Modified")
    module.is_slim_version = lambda: False
    module.Global_gamepath = str(ROOT / "build" / "stock_archives")
    module.Global_searchpath = module.Global_gamepath
    return module


def add_texture_entries(sdk, patch, reference_archive):
    template = reference_archive.GetEntry(0x584F9AF47AE18B9B, sdk.TexID)
    if template is None:
        raise RuntimeError("Missing reference texture template")
    records = json.loads((ROOT / "analysis" / "texture_conversion.json").read_text(encoding="utf-8"))
    for record in records:
        entry = deepcopy(template)
        entry.FileID = int(record["id"], 16)
        entry.SetData(
            (ROOT / "build" / "resources" / "textures" / f"{record['id']}.texture").read_bytes(),
            (ROOT / "build" / "resources" / "textures" / f"{record['id']}.texture.gpu_resources").read_bytes(),
            b"",
        )
        patch.AddEntry(entry, ReloadUI=False)
    return records


def add_material_entries(sdk, patch, reference_archive, textures):
    texture_ids = {record["name"]: int(record["id"], 16) for record in textures}
    material_ids = {}
    reference_slots = json.loads(((Path(__file__).resolve().parents[3] / "snow/analysis/reference_materials.json")).read_text(encoding="utf-8"))
    for material_name, mapping in MATERIAL_MAP.items():
        resource_name = "content/changfengcm21/materials/" + material_name.lower()
        material_id = sdk.murmur64_hash(resource_name.encode("ascii"))
        material_ids[material_name] = material_id
        template = reference_archive.GetEntry(int(mapping["template"], 16), sdk.MaterialID)
        if template is None:
            raise RuntimeError(f"Missing material template {mapping['template']}")
        entry = deepcopy(template)
        entry.FileID = material_id
        entry.Load(False, False)
        material = entry.LoadedData
        slots = reference_slots[mapping["template"]]["textures"]
        for index, texture_info in enumerate(slots):
            slot = texture_info["slot"]
            if slot == "AlbedoIridescence":
                material.TexIDs[index] = texture_ids[mapping["base"]]
            elif slot in {"ClearcoatRoughnessAoSpec", "SubsurfaceOpacity"}:
                material.TexIDs[index] = texture_ids[mapping["rmt"]]
            elif slot == "Normal" and mapping["normal"]:
                material.TexIDs[index] = texture_ids[mapping["normal"]]
            elif slot == "Normal":
                material.TexIDs[index] = DEFAULT_NORMAL
        toc = sdk.MemoryStream(IOMode="write")
        material.Serialize(toc)
        entry.SetData(toc.Data, b"", b"")
        patch.AddEntry(entry, ReloadUI=False)
    return material_ids


def add_original_package(sdk, patch, reference, archive):
    from native_stock import NativeStockResources, PACKAGE_TYPE
    archive_name = Path(archive.Path).name
    archive_id = int(archive_name, 16)
    index = json.loads((Path(__file__).resolve().parents[3] / "Worker/live-stock-index.json").read_text(encoding="utf-8"))
    with NativeStockResources(os.environ.get("HD2_GAME_ROOT", "E:/SteamLibrary/steamapps/common/Helldivers 2")) as stock:
        blob = stock.read_main("9ba626afa44a3aa3", archive_id, PACKAGE_TYPE)
    if hashlib.sha256(blob).hexdigest() != index[archive_name]["package"]:
        raise ValueError(f"Original package hash mismatch: {archive_name}")
    template = next(iter(reference.TocEntries))
    entry = deepcopy(template)
    entry.FileID = archive_id
    entry.TypeID = PACKAGE_TYPE
    entry.SetData(blob, b"", b"")
    patch.AddEntry(entry, ReloadUI=False)


def assign_materials(material_ids):
    for obj in bpy.data.objects:
        if obj.type != "MESH" or "HD2BT_PartSlot" not in obj.keys():
            continue
        for slot in obj.material_slots:
            if slot.material is None:
                raise RuntimeError(f"Empty material slot on {obj.name}")
            name = slot.material.name
            base = name.rsplit(".", 1)[0] if name.rsplit(".", 1)[-1].isdigit() else name
            if base not in material_ids:
                raise RuntimeError(f"Unknown material {name} on {obj.name}")
            numeric = str(material_ids[base])
            material = bpy.data.materials.get(numeric) or bpy.data.materials.new(numeric)
            material.use_nodes = True
            slot.material = material


def enable_single_unit_compiler(sdk):
    from HD2SDK_AQ_Modified.hd2_system import shared_physics
    from HD2SDK_AQ_Modified.hd2_system.physics_compiler import compile_physics_pack

    def compile_single(plan, authoring_project, weighted, weighted_by_part, rig_document, physbone_build, **kwargs):
        return compile_physics_pack(plan, authoring_project, weighted, rig_document, physbone_build)

    shared_physics.compile_shared_physics_pack = compile_single


def configure_batch_settings():
    if hasattr(bpy.types.Scene, "hd2bt_settings"):
        return
    class ManukaBatchSettings(bpy.types.PropertyGroup):
        publish_rig_gender: bpy.props.EnumProperty(
            items=(("MALE", "Male", ""), ("FEMALE", "Female", "")),
            default="FEMALE",
        )
    bpy.utils.register_class(ManukaBatchSettings)
    bpy.types.Scene.hd2bt_settings = bpy.props.PointerProperty(type=ManukaBatchSettings)


def main():
    for path in OUTPUT.rglob("*"):
        if path.is_file():
            path.unlink()
    configure_batch_settings()
    bpy.context.scene.hd2bt_settings.publish_rig_gender = "FEMALE"
    sdk = load_sdk()
    enable_single_unit_compiler(sdk)
    bpy.ops.wm.open_mainfile(filepath=os.environ.get("IAS_BUILD_FILE", str(ROOT / "analysis" / "manuka_ias_build.blend")))
    archive_id = os.environ.get("IAS_ARCHIVE_ID", "082f22454170efd6")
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
    settings.IndependentIncludePhysics = True
    sdk._independent_solver_scope = lambda plan: "single_unit"
    settings.IndependentProjectName = "ChangfengCM21Run1"
    settings.IndependentAuthorName = ""
    settings.IndependentAuthorHomepage = ""
    settings.IsChangeOutPath = True
    settings.NewPatchOutPath = str(OUTPUT)
    settings.IsRenamePatch = True
    settings.NewPatchName = "9ba626afa44a3aa3.patch_0"
    settings.AutoLods = True
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and "HD2BT_PartSlot" in obj.keys():
            obj.hide_set(False)
            obj.hide_viewport = False
            obj.hide_select = False
            obj.select_set(True)
    print("PREFLIGHT", bpy.ops.helldiver2.independent_package_preflight(), flush=True)
    print("SAVE", bpy.ops.helldiver2.independent_package_save(), flush=True)
    print("EXPORT", bpy.ops.helldiver2.archive_export(), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "build" / "v10_export_project.blend"))
    files = [str(path.relative_to(OUTPUT)) for path in sorted(OUTPUT.rglob("*")) if path.is_file()]
    (ROOT / "analysis" / "v10_export_results.json").write_text(
        json.dumps({"files": files, "materials": {key: f"{value:016x}" for key, value in material_ids.items()}},
                   ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("AQ EXPORT COMPLETE", files, flush=True)


if __name__ == "__main__":
    main()
