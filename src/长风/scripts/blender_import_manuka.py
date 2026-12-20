from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mhw_mod3 import Mod3File, create_blender_asset


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.name != "Collection":
            bpy.data.collections.remove(collection)
    source = ROOT / "source_manuka"
    summary = {}
    for path in sorted(source.rglob("*.mod3")):
        part = path.name.split("_")[1].split("026")[0]
        collection = bpy.data.collections.new(part)
        bpy.context.scene.collection.children.link(collection)
        print(f"IMPORTING {path}", flush=True)
        mod3 = Mod3File(path)
        from changfeng_mask import apply_masks
        apply_masks(mod3,part)
        armature, objects = create_blender_asset(mod3, collection)
        for obj in objects:
            for mat in obj.data.materials:
                if not mat.name.startswith(part+'@'):
                    mat.name=part+'@'+mat.name
        summary[part] = {
            "path": str(path),
            "armature": armature.name if armature else None,
            "bone_count": len(mod3.bones),
            "mesh_count": len(objects),
            "vertex_count": sum(len(obj.data.vertices) for obj in objects),
            "face_count": sum(len(obj.data.polygons) for obj in objects),
            "materials": mod3.materials,
            "bones": [
                {
                    "index": bone["index"], "function": bone["function"], "name": bone["name"],
                    "parent": bone["parent"], "position": bone["world"][3][:3],
                }
                for bone in mod3.bones
            ],
        }
        print(json.dumps({key: value for key, value in summary[part].items() if key != "bones"}), flush=True)
    (ROOT / "analysis" / "manuka_source_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "analysis" / "manuka_source.blend"))
    print("MANUKA SOURCE IMPORT COMPLETE", flush=True)


main()
