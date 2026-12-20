from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = json.loads((ROOT / "analysis/ias_build_report.json").read_text(encoding="utf-8"))
    used = {
        re.sub(r"\.\d{3}$", "", material)
        for part in report["parts"].values()
        for material in part["materials"]
    }
    textures = {
        row["name"].lower(): row["name"]
        for row in json.loads((ROOT / "analysis/texture_conversion.json").read_text(encoding="utf-8"))
    }
    base = textures["bml"]
    mapping = {
        key: {
            "base": base,
            "rmt": base,
            "normal": None,
            "template": "7d300be623246b16",
        }
        for key in sorted(used)
    }
    if "leg@XR" in mapping:
        raise RuntimeError("Unexpected XR overlay")
    if not any(key.startswith("body@Ch_Skin_Mt__7") for key in mapping):
        raise RuntimeError("Expected the preserved helm placeholder material in Torso")
    (ROOT / "mapping.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(mapping, ensure_ascii=False, indent=2))
    print(f"Mapped {len(mapping)} used materials to shared {base}; neutral MRA and normal")


if __name__ == "__main__":
    main()
