from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
WORKER = (Path(__file__).resolve().parents[3] / "Worker")
GAME = Path(os.environ.get("HD2_GAME_ROOT", "E:/SteamLibrary/steamapps/common/Helldivers 2"))


def main():
    model = ROOT / "dist" / os.environ.get("IAS_MODEL_FILENAME", "Manuka_Model.zip")
    skeleton = ROOT / "dist" / os.environ.get("IAS_SKELETON_FILENAME", "Manuka_Skeleton.hd2irpack.zip")
    output = ROOT / "dist" / os.environ.get("IAS_OUTPUT_FILENAME", "Model_IAS_Final.zip")
    if output.exists():
        raise FileExistsError(output)
    job = ROOT / "build" / f"convert_job_{uuid.uuid4().hex}"
    job.mkdir(parents=True)
    shutil.copytree(ROOT / "build" / "basic-template", job / "stock")
    responses = job / "responses.txt"
    responses.write_text("OK\n" * 20, encoding="ascii")
    log = ROOT / "analysis" / "convert.log"
    env = os.environ.copy()
    env.update({
        "IAS_JOB_ROOT": str(job),
        "IAS_GAME_ROOT": str(GAME),
        "IAS_OFFLINE_STOCK": os.environ.get("IAS_STOCK_FILENAME", str(ROOT / "build" / "offline_stock.iasstock")),
        "TEMP": str(job),
        "TMP": str(job),
    })
    env.pop("IAS_BATCH", None)
    command = [
        str(WORKER / "runtime" / "python.exe"), "-B", "-u", "-X", "utf8",
        str(WORKER / "convert.py"), str(model), str(skeleton), str(output),
    ]
    with responses.open("r") as stdin, log.open("w", encoding="utf-8") as stdout:
        result = subprocess.run(command, stdin=stdin, stdout=stdout, stderr=subprocess.STDOUT, env=env, check=False)
    print(f"IAS converter exit code: {result.returncode}; log: {log}")
    if result.returncode != 0:
        raise RuntimeError(f"IAS conversion failed: {result.returncode}")
    with ZipFile(output) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt output member: {bad}")
        print(f"Verified {output}: {len(archive.infolist())} entries")
        for name in archive.namelist():
            print(name)


if __name__ == "__main__":
    main()
