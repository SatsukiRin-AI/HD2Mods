from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[2] / "skills/mhw-to-hd2-ias/scripts"
sys.path.insert(0, str(SKILL))
from pipeline import A, run
from finish import start, materials
from convert import inspect_ready

NAME = "ChangfengCM21Run1"
STEPS = ["stock", "model", "export", "pack", "convert", "validate", "inspect"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", choices=STEPS, default="stock")
    args = parser.parse_args()
    job = A / "jobs" / NAME
    import shutil
    from zipfile import ZipFile
    archive = Path(__file__).resolve().parents[1]
    saved = json.loads((archive / "job.json").read_bytes())
    source = archive / saved["src"]
    if hashlib.sha256(source.read_bytes()).hexdigest() != saved["sha256"]:
        raise RuntimeError("Source ZIP SHA-256 changed; use a fresh job")
    if saved["body"]["display_name"].split()[0].replace("-", "").lower() != "cm21":
        raise RuntimeError("This job is not targeted at CM21")

    if args.start == "stock":
        job.mkdir(parents=True, exist_ok=False)
        for folder in ["analysis", "build", "dist", "source_manuka"]:
            (job / folder).mkdir()
        shutil.copytree(archive / "scripts", job / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        for name in ["profile.json", "job.json", "mapping.json"]:
            shutil.copyfile(archive / name, job / name)
        with ZipFile(source) as z:
            z.extractall(job / "source_manuka")
    for step in STEPS[STEPS.index(args.start):]:
        print(f"Stage {step}", flush=True)
        if step == "stock":
            run(job, "convert_textures", "extract_stock_archives", "build_offline_stock")
            subprocess.run([str(A/"Worker/runtime/python.exe"),"-c",
                "from PIL import Image;from pathlib import Path;im=Image.open('build/dds/BML.dds');im.save('build/BML.png');Path('build/BML.rgba').write_bytes(im.convert('RGBA').tobytes())"], cwd=job,check=True)
        elif step == "model":
            run(
                job,
                "blender_import_manuka",
                "blender_dump_mrl3",
                "blender_build_ias",
                "blender_adjust_ground",
                "mapping_changfeng",
            )
        elif step == "export":
            run(job, "blender_v10", "blender_runhead")
        elif step == "pack":
            materials(*start(NAME))
        elif step == "convert":
            start(NAME)
            run(job, "convert_ias")
        elif step == "validate":
            subprocess.run(
                [sys.executable, str(SKILL / "validate.py"), NAME],
                cwd=job,
                check=True,
            )
        elif step == "inspect":
            inspect_ready(job)
            run(job, "blender_pose_check", "blender_stride", "audit_delivery")


if __name__ == "__main__":
    main()
