from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"
MODEL_NAME = os.environ.get("IAS_MODEL_NAME", "CM-21 战壕护理员 长风 IAS")
MODEL_FILENAME = os.environ.get("IAS_MODEL_FILENAME", "Manuka_Model.zip")
OUTPUT_DIRS = os.environ.get("IAS_OUTPUT_DIRS", "output,output_head").split(",")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / MODEL_FILENAME
    manifest = {
        "Version": 1,
        "Guid": str(uuid.uuid5(uuid.NAMESPACE_URL, "ias-ChangfengCM21Fix2")),
        "Name": MODEL_NAME,
        "Description": "MHW IAS independent rig",
        "Options": [{"Name": "启用", "Include": ["Addon"]}],
    }
    icon = ROOT / "build" / "icon.png"
    if icon.is_file():
        manifest["IconPath"] = "icon.png"
    files = []
    for folder_name in OUTPUT_DIRS:
        folder = ROOT / "build" / folder_name
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.name.endswith(".hd2irpack.zip"):
                continue
            if path.suffix in {".ini", ".log"}:
                continue
            files.append((folder, path))
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        if icon.is_file():
            archive.write(icon, "icon.png")
        for folder, path in files:
            archive.write(path, f"Addon/{path.relative_to(folder).as_posix()}")
    with ZipFile(target) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt member: {bad}")
        print(f"Wrote {target} with {len(archive.infolist())} entries")
        for name in archive.namelist():
            print(name)


if __name__ == "__main__":
    main()
