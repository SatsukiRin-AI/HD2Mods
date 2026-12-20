from __future__ import annotations

import os
import struct
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_material_patch import make_archive

LUA = 0xA14E8DFA2CD117E2
BONES = 0x18DEAD01056B72E9
UNIT = 0xE0A48D0BE9A7453F
ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "dist" / os.environ.get("IAS_STOCK_INPUT", "Model_TG122_IAS_Fixed_v4.zip")
OUTPUT = ROOT / "dist" / os.environ.get("IAS_STOCK_OUTPUT", "Model_TG122_IAS_Fixed_v6.zip")
PATCH_GAIT = os.environ.get("IAS_PATCH_GAIT", "0") == "1"
STEM = "Addon/41203170aae394c0.patch_2"


def present_units(archive):
    result = set()
    for name in archive.namelist():
        if not name.startswith("Addon/") or name.endswith((".stream", ".gpu_resources")):
            continue
        data = archive.read(name)
        num_types, num_files = struct.unpack_from("<II", data, 4)
        offset = 72 + 32 * num_types
        for index in range(num_files):
            file_id, type_id = struct.unpack_from("<2Q", data, offset + index * 80)
            if type_id == UNIT:
                result.add(file_id)
    return result


def append(rows, archive_path, seen):
    data = archive_path.read_bytes()
    num_types, num_files = struct.unpack_from("<II", data, 4)
    gpu = Path(str(archive_path) + ".gpu_resources").read_bytes()
    stream = Path(str(archive_path) + ".stream").read_bytes()
    offset = 72 + 32 * num_types
    for index in range(num_files):
        values = struct.unpack_from("<7Q6I", data, offset + index * 80)
        file_id, type_id, toc_offset, stream_offset, gpu_offset = values[:5]
        toc_size, stream_size, gpu_size = values[7:10]
        if type_id == UNIT and file_id in seen:
            continue
        if type_id not in (UNIT, BONES):
            continue
        rows.append((
            file_id, type_id,
            data[toc_offset:toc_offset + toc_size],
            gpu[gpu_offset:gpu_offset + gpu_size],
            stream[stream_offset:stream_offset + stream_size],
        ))


def replace_table(source, key, replacement):
    marker = f'["{key}"]='
    start = source.index(marker) + len(marker)
    if source[start] != "{":
        raise ValueError(f"Unexpected table start for {key}")
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[:start] + replacement + source[index + 1:]
    raise ValueError(f"Unclosed table: {key}")


def extract_table(source, key):
    marker = f'["{key}"]='
    start = source.index(marker) + len(marker)
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise ValueError(f"Unclosed table: {key}")


def patch_gait():
    with ZipFile(INPUT) as archive:
        data = archive.read("Addon/9ba626afa44a3aa3.patch_0")
        gpu = archive.read("Addon/9ba626afa44a3aa3.patch_0.gpu_resources")
        stream = archive.read("Addon/9ba626afa44a3aa3.patch_0.stream")
    reference = (ROOT / "analysis" / "decoded" / "ffb7d8170fb9b423.lua.txt").read_text(encoding="utf-8")
    gait = extract_table(reference, "GAIT_RIG")
    rows = []
    num_types, num_files = struct.unpack_from("<II", data, 4)
    offset = 72 + 32 * num_types
    for index in range(num_files):
        values = struct.unpack_from("<7Q6I", data, offset + index * 80)
        file_id, type_id, toc_offset, stream_offset, gpu_offset = values[:5]
        toc_size, stream_size, gpu_size = values[7:10]
        toc = data[toc_offset:toc_offset + toc_size]
        if type_id == LUA and b"GAIT_RIG" in toc:
            source = toc[8:].decode("utf-8")
            source = replace_table(source, "GAIT_RIG", gait)
            toc = struct.pack("<II", len(source.encode("utf-8")), 2) + source.encode("utf-8")
        rows.append((
            file_id, type_id, toc,
            gpu[gpu_offset:gpu_offset + gpu_size],
            stream[stream_offset:stream_offset + stream_size],
        ))
    return make_archive(rows)


def main():
    with ZipFile(INPUT) as archive:
        seen = present_units(archive)
        rows = []
        append(rows, ROOT / "build" / "stock_archives" / "41203170aae394c0", seen)
        append(rows, ROOT / "build" / "stock_archives" / "fadecbde1e20ad47", seen)
        rows.sort(key=lambda row: (row[1], row[0]))
        main, gpu, stream = make_archive(rows)
        gait_main, gait_gpu, gait_stream = patch_gait() if PATCH_GAIT else (None, None, None)
        with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as output:
            for name in archive.namelist():
                if PATCH_GAIT and name == "Addon/9ba626afa44a3aa3.patch_0":
                    output.writestr(name, gait_main)
                elif PATCH_GAIT and name == "Addon/9ba626afa44a3aa3.patch_0.gpu_resources":
                    output.writestr(name, gait_gpu)
                elif PATCH_GAIT and name == "Addon/9ba626afa44a3aa3.patch_0.stream":
                    output.writestr(name, gait_stream)
                else:
                    output.writestr(name, archive.read(name))
            output.writestr(STEM, main)
            output.writestr(STEM + ".gpu_resources", gpu)
            output.writestr(STEM + ".stream", stream)
    with ZipFile(OUTPUT) as archive:
        if archive.testzip() is not None:
            raise ValueError("Output verification failed")
        print(f"Wrote {OUTPUT}: added {len(rows)} stock Unit/Bones resources")


if __name__ == "__main__":
    main()
