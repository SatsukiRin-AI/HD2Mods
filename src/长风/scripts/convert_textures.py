from __future__ import annotations

import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source_manuka"
OUTPUT = ROOT / "build" / "resources" / "textures"
DDS_OUTPUT = ROOT / "build" / "dds"
TEMPLATE = (Path(__file__).resolve().parents[3] / "snow/analysis/sr24_entries") / "082f22454170efd6" / "584f9af47ae18b9b.texture"
MHW_TO_DXGI = {22: 71, 23: 72, 24: 80, 26: 83, 28: 95, 29: 96, 30: 98, 31: 99}


def murmur64(data: bytes, seed: int = 0) -> int:
    m, mask = 0xC6A4A7935BD1E995, (1 << 64) - 1
    h = seed ^ (len(data) * m & mask)
    end = len(data) // 8 * 8
    for offset in range(0, end, 8):
        k = int.from_bytes(data[offset:offset + 8], "little") * m & mask
        k ^= k >> 47
        k = k * m & mask
        h = (h ^ k) * m & mask
    if end < len(data):
        h = (h ^ int.from_bytes(data[end:], "little")) * m & mask
    h ^= h >> 47
    h = h * m & mask
    return h ^ (h >> 47)


def dds_header(width: int, height: int, mips: int, depth: int, dxgi: int) -> bytes:
    base_size = ((width + 3) // 4) * ((height + 3) // 4) * (8 if dxgi in (71, 72, 80) else 16)
    header = bytearray()
    header += b"DDS "
    header += struct.pack("<7I", 124, 0x00081007, height, width, base_size, depth, mips)
    header += bytes(11 * 4)
    header += struct.pack("<8I", 32, 0x4, 0x30315844, 0, 0, 0, 0, 0)
    header += struct.pack("<5I", 0x401008, 0, 0, 0, 0)
    header += struct.pack("<5I", dxgi, 3, 0, 1, 0)
    if len(header) != 148:
        raise AssertionError(len(header))
    return bytes(header)


def convert(path: Path):
    data = path.read_bytes()
    magic, version = struct.unpack_from("<II", data)
    if (magic, version) != (0x584554, 16):
        raise ValueError(f"Unsupported TEX header: {path}")
    mips, width, height, depth, mhw_format = struct.unpack_from("<5I", data, 0x14)
    if mhw_format not in MHW_TO_DXGI:
        raise ValueError(f"Unsupported TEX format {mhw_format}: {path}")
    offsets = list(struct.unpack_from(f"<{mips}Q", data, 0xB8))
    if not offsets or offsets[0] >= len(data):
        raise ValueError(f"Invalid TEX mip offsets: {path}")
    raw = data[offsets[0]:]
    dxgi = MHW_TO_DXGI[mhw_format]
    header = dds_header(width, height, mips, depth, dxgi)
    name = path.stem
    resource_name = f"content/changfengcm21/textures/{name.lower()}"
    resource_id = murmur64(resource_name.encode("ascii"))
    DDS_OUTPUT.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (DDS_OUTPUT / f"{name}.dds").write_bytes(header + raw)
    toc = bytearray(TEMPLATE.read_bytes())
    toc[:192] = bytes(192)
    struct.pack_into("<I", toc, 8, 0xFFFFFFFF)
    toc[192:340] = header
    (OUTPUT / f"{resource_id:016x}.texture").write_bytes(toc)
    (OUTPUT / f"{resource_id:016x}.texture.gpu_resources").write_bytes(raw)
    (OUTPUT / f"{resource_id:016x}.texture.stream").write_bytes(b"")
    return {
        "name": name, "resource_name": resource_name, "id": f"{resource_id:016x}",
        "width": width, "height": height, "depth": depth, "mips": mips,
        "mhw_format": mhw_format, "dxgi": dxgi, "raw_size": len(raw),
        "first_mip_offset": offsets[0], "source": str(path),
    }


def main():
    records = [convert(path) for path in sorted(SOURCE.rglob("*.tex"))]
    output = ROOT / "analysis" / "texture_conversion.json"
    output.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    for record in records:
        print(
            f"{record['name']}: {record['width']}x{record['height']} mips={record['mips']} "
            f"DXGI={record['dxgi']} raw={record['raw_size']} id={record['id']}"
        )
    print(f"Converted {len(records)} textures; wrote {output}")


if __name__ == "__main__":
    main()
