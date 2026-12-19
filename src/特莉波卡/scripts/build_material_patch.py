from __future__ import annotations

import json
import os
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURE = 0xCD4238C6A0C69E32
MATERIAL = 0xEAC0B497876ADEDF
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


