from __future__ import annotations

import bisect
import hashlib
import json
import struct
from pathlib import Path

PACKAGE_TYPE = 0xAD9C6D9ED1E5E77A
UNIT_TYPE = 0xE0A48D0BE9A7453F
MATERIAL_TYPE = 0xEAC0B497876ADEDF


def decode_lz4(data: bytes, size: int) -> bytes:
    output = bytearray(size)
    source = 0
    target = 0
    while source < len(data):
        token = data[source]
        source += 1
        literals = token >> 4
        if literals == 15:
            while True:
                value = data[source]
                source += 1
                literals += value
                if value != 255:
                    break
        output[target:target + literals] = data[source:source + literals]
        source += literals
        target += literals
        if source == len(data):
            break
        offset = data[source] | data[source + 1] << 8
        source += 2
        if offset <= 0 or offset > target:
            raise ValueError("Invalid LZ4 match offset")
        length = (token & 0xF) + 4
        if (token & 0xF) == 15:
            while True:
                value = data[source]
                source += 1
                length += value
                if value != 255:
                    break
        for _ in range(length):
            output[target] = output[target - offset]
            target += 1
    if target != size:
        raise ValueError(f"LZ4 length mismatch: {target} != {size}")
    return bytes(output)


class Dsar:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.stream = self.path.open("rb")
        header = self.read(0, 32)
        if struct.unpack_from("<I", header)[0] != 1380012868:
            raise ValueError(f"Not a DSAR bundle: {path}")
        count = struct.unpack_from("<I", header, 8)[0]
        table = self.read(32, count * 32)
        self.chunks = []
        for index in range(count):
            raw, packed, size, stored, compression, kind = struct.unpack_from("<qqiiBB6x", table, index * 32)
            self.chunks.append({"raw": raw, "packed": packed, "size": size, "stored": stored,
                                "compression": compression, "kind": kind})
        self.raw_offsets = [chunk["raw"] for chunk in self.chunks]
        self.chunk_ends = [chunk["raw"] + chunk["size"] for chunk in self.chunks]

    def read(self, offset: int, size: int) -> bytes:
        self.stream.seek(offset)
        data = self.stream.read(size)
        if len(data) != size:
            raise ValueError(f"Truncated DSAR read in {self.path}")
        return data

    def decode(self, chunk):
        data = self.read(chunk["packed"], chunk["stored"])
        if chunk["compression"] == 3:
            return decode_lz4(data, chunk["size"])
        if chunk["compression"] != 0 or len(data) != chunk["size"]:
            raise ValueError("Unsupported DSAR compression")
        return data

    def all(self) -> bytes:
        return b"".join(self.decode(chunk) for chunk in self.chunks)

    def region(self, offset: int, size: int) -> bytes:
        if size == 0:
            return b""
        end = offset + size
        index = bisect.bisect_right(self.chunk_ends, offset)
        result = bytearray(size)
        current = offset
        while index < len(self.chunks) and self.chunks[index]["raw"] < end:
            chunk = self.chunks[index]
            start = max(offset, chunk["raw"])
            stop = min(end, chunk["raw"] + chunk["size"])
            if start < stop:
                if start != current:
                    raise ValueError("Incomplete DSAR region")
                decoded = self.decode(chunk)
                result[start - offset:stop - offset] = decoded[start - chunk["raw"]:stop - chunk["raw"]]
                current = stop
            index += 1
        if current != end:
            raise ValueError("Incomplete DSAR region")
        return bytes(result)

    def close(self):
        self.stream.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()


class NativeBundles:
    def __init__(self, game: str | Path):
        self.data = Path(game) / "data"
        with Dsar(self.data / "bundles.nxa") as dsar:
            index = dsar.all()
        count = struct.unpack_from("<I", index, 16)[0]
        self.packages = {}
        for number in range(count):
            size, name_offset, entry_count, entries_offset = struct.unpack_from("<Q3I4x", index, 24 + number * 24)
            name_end = index.index(0, name_offset)
            name = index[name_offset:name_end].decode("utf-8")
            entries = []
            for entry_index in range(entry_count):
                original, raw, bundle = struct.unpack_from("<QI3xB", index, entries_offset + entry_index * 16)
                entries.append({"original": original, "raw": raw, "bundle": bundle})
            self.packages[name] = {"size": size, "entries": entries}
        self.readers = {}

    def reader(self, number: int):
        if number not in self.readers:
            self.readers[number] = Dsar(self.data / f"bundles.{number:02d}.nxa")
        return self.readers[number]

    def region(self, name: str, offset: int, size: int) -> bytes:
        if size == 0:
            return b""
        package = self.packages[name]
        if offset + size > package["size"]:
            raise ValueError(f"Package region out of bounds: {name}")
        result = bytearray(size)
        current = offset
        end = offset + size
        for index, entry in enumerate(package["entries"]):
            entry_end = package["entries"][index + 1]["original"] if index + 1 < len(package["entries"]) else package["size"]
            start = max(offset, entry["original"])
            stop = min(end, entry_end)
            if start < stop:
                if start != current:
                    raise ValueError(f"Incomplete package region: {name}")
                decoded = self.reader(entry["bundle"]).region(entry["raw"] + start - entry["original"], stop - start)
                result[start - offset:stop - offset] = decoded
                current = stop
        if current != end:
            raise ValueError(f"Incomplete package region: {name}")
        return bytes(result)

    def close(self):
        for reader in self.readers.values():
            reader.close()
        self.readers.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()


class NativeStockResources:
    def __init__(self, game: str | Path):
        self.bundles = NativeBundles(game)
        self.tables = {}

    @staticmethod
    def key(resource: int, kind: int):
        return resource, kind

    def table(self, archive: str):
        if archive in self.tables:
            return self.tables[archive]
        header = self.bundles.region(archive, 0, 72)
        magic, type_count, file_count = struct.unpack_from("<3I", header)
        if magic != 0xF0000011:
            raise ValueError(f"Invalid native archive: {archive}")
        types = self.bundles.region(archive, 72, type_count * 32)
        declared = {}
        for index in range(type_count):
            kind, count = struct.unpack_from("<QQ", types, index * 32 + 8)
            declared[kind] = count
        offset = 72 + type_count * 32
        rows = self.bundles.region(archive, offset, file_count * 80)
        table = {}
        for index in range(file_count):
            resource, kind, toc_offset = struct.unpack_from("<3Q", rows, index * 80)
            stream_offset, gpu_offset = struct.unpack_from("<2Q", rows, index * 80 + 24)
            toc_size, stream_size, gpu_size = struct.unpack_from("<3I", rows, index * 80 + 56)
            table[(resource, kind)] = {
                "toc_offset": toc_offset, "toc_size": toc_size,
                "stream_offset": stream_offset, "stream_size": stream_size,
                "gpu_offset": gpu_offset, "gpu_size": gpu_size,
            }
        self.tables[archive] = table
        return table

    def read_main(self, archive: str, resource: int, kind: int):
        row = self.table(archive)[(resource, kind)]
        return self.bundles.region(archive, row["toc_offset"], row["toc_size"])

    def read_payload(self, archive: str, resource: int, kind: int):
        row = self.table(archive)[(resource, kind)]
        return [
            self.bundles.region(archive, row["toc_offset"], row["toc_size"]),
            self.bundles.region(archive + ".gpu_resources", row["gpu_offset"], row["gpu_size"]),
            self.bundles.region(archive + ".stream", row["stream_offset"], row["stream_size"]),
        ]

    def close(self):
        self.bundles.close()
        self.tables.clear()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()


def prepare_stock(game: str | Path, workspace: str | Path):
    workspace = Path(workspace)
    request = workspace / "stock-request.json"
    rows = json.loads(request.read_text(encoding="utf-8"))
    target = workspace / "stock"
    target.mkdir(parents=True, exist_ok=True)
    saved = set()
    with NativeStockResources(game) as stock:
        for archive, resource, main_hash, gpu_hash in rows:
            if resource is None:
                if main_hash not in saved:
                    blob = stock.read_main("9ba626afa44a3aa3", int(archive, 16), PACKAGE_TYPE)
                    _save(target, main_hash, blob, saved)
            elif main_hash not in saved or gpu_hash not in saved:
                main, gpu, _ = stock.read_payload(archive, int(resource, 16), UNIT_TYPE)
                _save(target, main_hash, main, saved)
                _save(target, gpu_hash, gpu, saved)
    request.unlink()


def _save(target: Path, expected: str, blob: bytes, saved: set):
    if expected in saved:
        return
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected:
        raise ValueError(f"Native stock hash mismatch: {digest} != {expected}")
    (target / expected).write_bytes(blob)
    saved.add(expected)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("game")
    parser.add_argument("workspace")
    args = parser.parse_args()
    prepare_stock(args.game, args.workspace)
    print("Native stock prepared")
