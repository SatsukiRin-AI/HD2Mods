from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path

import bpy

ROOT = Path(r"D:\workspace\MHW-IAS\jobs\TelibokaV8")
REPO = Path(r"D:\workspace\MHW-IAS\tools") / "MHW_Model_Editor"
sys.path.insert(0, str(REPO.parent))


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "analysis" / "manuka_source.blend"))
    addon = __import__("MHW_Model_Editor", fromlist=["register"])
    bpy.ops.preferences.addon_enable(module="MHW_Model_Editor")
    from MHW_Model_Editor.addons.MHW_Model_Editor.modules.mrl3.file_mrl3 import readMrl3File

    output = {}
    for path in sorted((ROOT / "source_manuka").rglob("*.mrl3")):
        mrl3 = readMrl3File(str(path))
        material_dict = {
            material.name: material for material in bpy.data.materials
            
        }
        hashes = {zlib.crc32(name.encode()) ^ 0xFFFFFFFF: name for name in material_dict}
        hashes={zlib.crc32(n.encode())^0xffffffff:n for a in json.loads((ROOT/'analysis/manuka_source_summary.json').read_bytes()).values() for n in a['materials']}
        mrl3.parser(hashes)
        rows = []
        for material in mrl3.materialList:
            info = material.matInfo
            resources = {}
            for key, resource in material.resourceDict.items():
                if resource["name"].startswith("t"):
                    resources[resource["name"]] = {
                        "type": resource["type"], "hash": resource["hash"],
                        "value": resource["value"],
                    }
            rows.append({
                "name": info.materialName, "mmtr": info.mmtrName,
                "name_hash": info.materialNameHash, "resources": resources,
            })
            print("MRL3 MATERIAL", info.materialName, info.mmtrName, resources, flush=True)
        output[path.name] = rows
    (ROOT / "analysis" / "mrl3_materials.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("MRL3 DUMP COMPLETE", flush=True)


main()
