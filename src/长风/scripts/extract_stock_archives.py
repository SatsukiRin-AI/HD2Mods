from __future__ import annotations

import os
from pathlib import Path

from native_stock import NativeBundles

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HD2_GAME_ROOT", "E:/SteamLibrary/steamapps/common/Helldivers 2"))
OUTPUT = ROOT / "build" / "stock_archives"
ARCHIVES = ('41203170aae394c0', 'fadecbde1e20ad47', '9ba626afa44a3aa3')


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with NativeBundles(GAME) as bundles:
        for archive in ARCHIVES:
            for suffix in ("", ".gpu_resources", ".stream"):
                name = archive + suffix
                size = bundles.packages[name]["size"]
                target = OUTPUT / name
                target.write_bytes(bundles.region(name, 0, size))
                print(f"{name}: {size} bytes")


if __name__ == "__main__":
    main()
