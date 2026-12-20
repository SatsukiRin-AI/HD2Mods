"""Check release ZIPs against this repository's Arsenal/Echelon packaging rules."""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path, PurePosixPath

PATCH = re.compile(r"([0-9a-fA-F]{16}\.patch_\d+)(\.gpu_resources|\.stream)?")


def folders(options):
    for option in options:
        for name in option.get("Include", []):
            yield PurePosixPath(name.replace("\\", "/"))
        yield from folders(option.get("SubOptions", []))


def check(path):
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"CRC failed: {bad}")
        info = json.loads(archive.read("manifest.json").decode("utf-8-sig"))
        options = info.get("Options") or []
        allowed = set(folders(options)) if options else {PurePosixPath(".")}
        groups = {}
        for member in archive.namelist():
            name = PurePosixPath(member)
            if ".patch_" not in name.name:
                continue
            match = PATCH.fullmatch(name.name)
            if not match or name.is_absolute() or ".." in name.parts:
                raise ValueError(f"Invalid patch path: {member}")
            group = name.parent / match[1]
            suffix = match[2] or ""
            found = groups.setdefault(group, set())
            if suffix in found:
                raise ValueError(f"Duplicate patch member: {member}")
            found.add(suffix)
            if not suffix and not archive.getinfo(member).file_size:
                raise ValueError(f"Empty patch: {member}")
        actual = {g.parent for g in groups}
        if not groups or actual != allowed:
            raise ValueError(f"Patch folders {actual} do not match manifest folders {allowed}")
        for group, suffixes in groups.items():
            if suffixes != {"", ".gpu_resources", ".stream"}:
                raise ValueError(f"Incomplete patch set: {group}")
        return len(groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", type=Path, nargs="*", help="Default: ZIPs in SHA256SUMS")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    failures = 0
    targets = {p: None for p in args.packages}
    if not targets:
        for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            if line.strip():
                sha, name = line.split("  ", 1)
                targets[root / name] = sha
    for path, expected in targets.items():
        try:
            count = check(path)
            if expected and hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError("SHA-256 mismatch")
            print(f"OK  {path.name} ({count} patch sets)")
        except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
            print(f"FAIL  {path.name}: {error}")
            failures += 1
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
