from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import uuid
from collections import defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"
IDENTITY = re.compile(r"^HD2IndependentRig/([0-9a-f]{32})\.([0-9a-f]{16})\.")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / os.environ.get("IAS_SKELETON_FILENAME", "Manuka_Skeleton.hd2irpack.zip")
    files = {}
    groups = defaultdict(list)
    for folder_name in os.environ.get("IAS_OUTPUT_DIRS", "output,output_head").split(","):
        folder = ROOT / "build" / folder_name
        for package in sorted(folder.rglob("*.hd2irpack.zip")):
            current = None
            with ZipFile(package) as archive:
                for name in archive.namelist():
                    if not name.startswith("HD2IndependentRig/"):
                        continue
                    blob = archive.read(name)
                    if name in files and files[name] != blob:
                        raise ValueError(f"Conflicting sidecar member: {name}")
                    files[name] = blob
                    match = IDENTITY.match(name)
                    if match:
                        current = match.groups()
                    elif not name.startswith("HD2IndependentRig/owned_") or current is None:
                        raise ValueError(f"Cannot identify project/archive: {name}")
                    project, archive_id = current
                    groups[(project, archive_id)].append({
                        "path": name, "sha256": hashlib.sha256(blob).hexdigest(),
                    })
    if not files:
        raise ValueError("No .hd2irpack.zip inputs found")
    members = []
    for (project, archive_id), rows in sorted(groups.items()):
        rows.sort(key=lambda row: row["path"])
        members.append({"archive": archive_id, "files": rows, "project": project})
    group = {
        "exported_at": datetime.datetime.now().astimezone().isoformat(),
        "id": uuid.uuid5(uuid.NAMESPACE_URL, "ias-ChangfengCM21Fix2").hex if "IAS_PROJECT_ID" not in os.environ else uuid.uuid5(uuid.NAMESPACE_URL, os.environ["IAS_PROJECT_ID"]).hex,
        "members": members,
        "name": os.environ.get("IAS_MODEL_NAME", "CM-21 战壕护理员 长风 IAS"),
        "schema": "HD2RuntimeGroup1",
    }
    files["mod_group.json"] = json.dumps(group, ensure_ascii=False, indent=2).encode("utf-8")
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for name, blob in sorted(files.items()):
            archive.writestr(name, blob)
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise ValueError("Sidecar archive verification failed")
        print(f"Wrote {target}: {len(archive.namelist())} entries, {len(members)} members")


if __name__ == "__main__":
    main()
