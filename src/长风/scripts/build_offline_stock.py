from __future__ import annotations

import json
import lzma
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from native_stock import MATERIAL_TYPE, PACKAGE_TYPE, UNIT_TYPE, NativeStockResources

ROOT = Path(__file__).resolve().parents[1]
WORKER = (Path(__file__).resolve().parents[3] / "Worker")
GAME = Path(os.environ.get("HD2_GAME_ROOT", "E:/SteamLibrary/steamapps/common/Helldivers 2"))
ARCHIVES = ("41203170aae394c0", "fadecbde1e20ad47")
OUTPUT = ROOT / "build" / "offline_stock_tg122.iasstock"


def main():
    index = json.loads((WORKER / "live-stock-index.json").read_text(encoding="utf-8"))
    blobs = {}
    with NativeStockResources(GAME) as stock:
        for archive in ARCHIVES:
            record = index[archive]
            blobs[record["package"]] = stock.read_main(
                "9ba626afa44a3aa3", int(archive, 16), PACKAGE_TYPE
            )
            for unit, hashes in record["units"].items():
                main_hash, gpu_hash = hashes
                main, gpu, _ = stock.read_payload(archive, int(unit, 16), UNIT_TYPE)
                blobs[main_hash] = main
                blobs[gpu_hash] = gpu
        parent, shader, _ = stock.read_payload(
            "18235e0c9ec0e636", 8580182439406660688, 16915718763308572383
        )
        instance = stock.read_main(
            "18235e0c9ec0e636", 16020957912961597068, 16915718763308572383
        )
        (ROOT / "build" / "basic-template").mkdir(parents=True, exist_ok=True)
        (ROOT / "build" / "basic-template" / "basic-parent").write_bytes(parent)
        (ROOT / "build" / "basic-template" / "basic-shader").write_bytes(shader)
        (ROOT / "build" / "basic-template" / "basic-instance").write_bytes(instance)
    block = bytearray()
    blocks = {}
    for key, blob in sorted(blobs.items()):
        import hashlib
        if hashlib.sha256(blob).hexdigest() != key:
            raise ValueError(f"Hash mismatch for {key}")
        blocks[key] = [0, len(block), len(blob)]
        block.extend(blob)
    packed = lzma.compress(bytes(block))
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
        archive.writestr("blocks.json", json.dumps(blocks, separators=(",", ":")))
        archive.writestr("0", packed)
    print(f"Wrote {OUTPUT}: {len(blobs)} verified resources, {len(block)} raw bytes, {len(packed)} compressed")


if __name__ == "__main__":
    main()
