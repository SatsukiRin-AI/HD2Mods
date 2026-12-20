from __future__ import annotations

import json
import os
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURE = 0xCD4238C6A0C69E32
MATERIAL = 0xEAC0B497876ADEDF
MATERIAL_MAP = {
    "Ch_Standard_Mt__1": {"base": "C", "rmt": "C_RMT", "normal": "C_NM", "template": "a972a0889ac79d8f"},
    "Ch_Standard_Mt__2": {"base": "White1", "rmt": "White1_RMT", "normal": "White1_NM", "template": "20dc6cfed19bd325"},
    "Ch_Standard_Mt__3": {"base": "Body", "rmt": "Body_RMT", "normal": None, "template": "7d300be623246b16"},
    "Ch_Standard_Mt__4": {"base": "Face", "rmt": "Face_RMT", "normal": None, "template": "7d300be623246b16"},
    "Ch_Standard_Mt__5": {"base": "White", "rmt": "White_RMT", "normal": None, "template": "20dc6cfed19bd325"},
    "Ch_Standard_Mt__6": {"base": "Cloth", "rmt": "Cloth_RMT", "normal": "Cloth_NM", "template": "20dc6cfed19bd325"},
}
DEFAULT_NORMAL = 0xBE7B0391992325EA


def append_original_resources(rows, archive_path, seen):
    data = archive_path.read_bytes()
    num_types, num_files = struct.unpack_from("<II", data, 4)
    gpu = Path(str(archive_path) + ".gpu_resources").read_bytes()
    stream = Path(str(archive_path) + ".stream").read_bytes()
    offset = 72 + 32 * num_types
    for index in range(num_files):
        values = struct.unpack_from("<7Q6I", data, offset + index * 80)
        file_id, type_id, toc_offset, stream_offset, gpu_offset = values[:5]
        toc_size, stream_size, gpu_size = values[7:10]
        key = (type_id, file_id)
        if type_id not in (MATERIAL, TEXTURE) or key in seen:
            continue
        seen.add(key)
        rows.append((
            file_id, type_id,
            data[toc_offset:toc_offset + toc_size],
            gpu[gpu_offset:gpu_offset + gpu_size],
            stream[stream_offset:stream_offset + stream_size],
        ))


def align(data: bytearray, amount: int):
    data.extend(bytes(-len(data) % amount))


def make_archive(rows):
    types = []
    for type_id in dict.fromkeys(type_id for _, type_id, _, _, _ in rows):
        types.append((type_id, sum(1 for row in rows if row[1] == type_id)))
    data = bytearray(72 + 32 * len(types) + 80 * len(rows))
    gpu_data = bytearray()
    stream_data = bytearray()
    struct.pack_into("<III", data, 0, 0xF0000011, len(types), len(rows))
    for index, (type_id, count) in enumerate(types):
        struct.pack_into("<QQQII", data, 72 + 32 * index, 0, type_id, count, 16, 16)
    for index, (file_id, type_id, toc, gpu, stream) in enumerate(rows):
        align(data, 16)
        toc_offset = len(data)
        data.extend(toc)
        align(gpu_data, 64)
        gpu_offset = len(gpu_data) if gpu else 0
        gpu_data.extend(gpu)
        stream_offset = len(stream_data) if stream else 0
        stream_data.extend(stream)
        struct.pack_into(
            "<7Q6I", data, 72 + 32 * len(types) + 80 * index,
            file_id, type_id, toc_offset, stream_offset, gpu_offset, 0, 0,
            len(toc), len(stream), len(gpu), 0, 0, index + 1,
        )
    struct.pack_into("<Q", data, 32, len(data))
    return bytes(data), bytes(gpu_data), bytes(stream_data)


def main():
    textures = json.loads((ROOT / "analysis" / "texture_conversion.json").read_text(encoding="utf-8"))
    texture_ids = {record["name"]: int(record["id"], 16) for record in textures}
    material_ids = json.loads((ROOT / "analysis" / "export_results.json").read_text(encoding="utf-8"))["materials"]
    reference_slots = json.loads((ROOT / "analysis" / "reference_materials.json").read_text(encoding="utf-8"))
    output = ROOT / "build" / "resources" / "materials"
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for record in textures:
        stem = output.parent / "textures" / record["id"]
        rows.append((int(record["id"], 16), TEXTURE, Path(str(stem) + ".texture").read_bytes(),
                     Path(str(stem) + ".texture.gpu_resources").read_bytes(), b""))
    for name, mapping in MATERIAL_MAP.items():
        template = ROOT / "analysis" / "human_material_templates" / "de55e056d38f3e8c.material"
        data = bytearray(template.read_bytes())
        slots = ({"slot": "Mra"}, {"slot": "Albedo"}, {"slot": "Normal"})
        count = struct.unpack_from("<I", data, 64)[0]
        if count != len(slots):
            raise ValueError(f"Texture count mismatch for {name}")
        material_id = int(material_ids[name], 16)
        for index, info in enumerate(slots):
            slot = info["slot"]
            if slot == "Albedo":
                value = texture_ids[mapping["base"]]
            elif slot == "Mra":
                value = texture_ids[mapping["rmt"]]
            elif slot == "Normal" and mapping["normal"]:
                value = texture_ids[mapping["normal"]]
            elif slot == "Normal":
                value = DEFAULT_NORMAL
            else:
                continue
            struct.pack_into("<Q", data, 136 + count * 4 + index * 8, value)
        (output / f"{material_id:016x}.material").write_bytes(data)
        rows.append((material_id, MATERIAL, bytes(data), b"", b""))
    parent = ROOT / "analysis" / "human_material_templates" / "7712ee7808e0ec50.material"
    rows.append((
        0x7712EE7808E0EC50, MATERIAL,
        parent.read_bytes(),
        Path(str(parent) + ".gpu_resources").read_bytes(),
        Path(str(parent) + ".stream").read_bytes(),
    ))
    seen = {(type_id, file_id) for file_id, type_id, _, _, _ in rows}
    append_original_resources(rows, ROOT / "build" / "stock_archives" / "41203170aae394c0", seen)
    append_original_resources(rows, ROOT / "build" / "stock_archives" / "fadecbde1e20ad47", seen)
    append_original_resources(rows, ROOT / "build" / "stock_archives" / "9ba626afa44a3aa3", seen)
    rows.sort(key=lambda row: (row[1], row[0]))
    target = Path(os.environ.get("IAS_OUTPUT_DIR", str(ROOT / "build" / "output"))) / (os.environ.get("IAS_ARCHIVE_ID", "082f22454170efd6") + ".patch_1")
    main, gpu, stream = make_archive(rows)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(main)
    target.with_name(target.name + ".gpu_resources").write_bytes(gpu)
    target.with_name(target.name + ".stream").write_bytes(stream)
    print(f"Wrote {target}: {len(rows)} resources")


if __name__ == "__main__":
    main()
