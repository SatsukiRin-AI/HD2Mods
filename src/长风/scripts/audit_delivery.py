from pathlib import Path
import hashlib
import json
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def main():
    job = load("job.json")
    validation = load("analysis/validation.json")
    model = load("analysis/final_model.json")
    build = load("analysis/ias_build_report.json")
    mapping = load("mapping.json")

    assert validation["ias"]["kind"] == "ready"
    output = Path(validation["file"]).resolve()
    assert output.parent == ROOT / "dist"
    assert output.name == "长风_挂饰修补版_CM-21_IAS.zip"
    assert hashlib.sha256(output.read_bytes()).hexdigest() == validation["sha256"]

    expected_archives = {job[domain]["archive"] for domain in ("body", "head")}
    assert set(validation["packages"]) == expected_archives
    for domain in ("body", "head"):
        equipment = validation["equipment"][domain]
        assert equipment["archive"] == job[domain]["archive"]
        assert equipment["equipment"] == job[domain]["appearances"][0]
    assert validation["routes"] == len(model["routes"])
    assert set(model["model"]["shapes"]["body"]) == {"0", "1"}
    assert not model["nativeMenu"]["hosts"]
    assert sum(validation["profiles"].values()) == 2 * validation["chains"]

    toes = {}
    for side in "lr":
        rest = model["poseRest"]
        toe = rest[side + "_toe"][1][1]
        ball = rest[side + "_ball"][1][1]
        foot = rest[side + "_foot"][1][1]
        assert toe > ball > foot
        toes[side] = {"toe": toe, "ball": ball, "foot": foot}

    used = {
        re.sub(r"\.\d{3}$", "", material)
        for part in build["parts"].values()
        for material in part["materials"]
    }
    assert used == set(mapping)
    assert validation["materials"] == len(mapping)
    assert max(part["required_bones"] for part in build["parts"].values()) <= 256
    assert build["source_helm"] == {
        "destination": "Torso",
        "mesh_count": 1,
        "vertex_count": 3,
        "weighted_functions": [13],
    }
    merged = build.get("merged_vertex_groups", [])
    merged_destinations = {row["destination"] for row in merged}
    assert not merged_destinations and "leg@XR" not in used
    assert build["excluded_overlay"]["faces"]==28813
    assert sum(row["faces"] for row in build["parts"].values())==107764
    assert validation["chains"]==22
    for side in "rl":
        pose=lambda name: rest[side+"_"+name][1]
        assert pose("shoulder")[2]>pose("elbow")[2]>pose("hand")[2]
        assert pose("hand")[1]>pose("elbow")[1]
        import math
        fingers=["index","middle","ring","pinky"]
        assert math.dist(pose("thumb_finger1"),pose("hand")) < .035
        assert all(math.dist(pose(f+"_finger1"),pose("hand"))>.05 for f in fingers)
        positions=[pose(f+"_finger1")[1] for f in fingers]
        assert positions==sorted(positions,reverse=True)
        for f in [*fingers,"thumb"]:
            parent=side+"_hand"
            for k in range(1,4):
                bone=side+"_"+f+"_finger"+str(k)
                assert rest[bone][-1]==parent
                parent=bone
    assert build["ctc_cross_part_note"]["skipped_short_chains"] == [[187, 188], [193, 194]]

    for log_name in ("blender_v10.log", "blender_runhead.log"):
        log = (ROOT / "analysis" / log_name).read_text(encoding="utf-8")
        assert "not a valid vertex group" not in log
        assert "Traceback (most recent call last)" not in log

    with ZipFile(output) as archive:
        assert archive.testzip() is None
        names = sorted(archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
    assert manifest == validation["manifest"]
    assert "CM-21" in manifest["Name"] and "长风" in manifest["Name"]

    poses=load("analysis/pose_check.json")
    for pose in ("rest","flex"):
        assert poses[pose]["seam_points"]>0
        assert poses[pose]["max_gap_mm"]<0.05
        for slot in ("LeftArm","RightArm"):
            assert poses[pose][slot]["max_growth_cm"]<1.5
    assert (ROOT/"analysis/detail.png").stat().st_mtime >= (ROOT/"analysis/v10.blend").stat().st_mtime
    report = {
        "pose_test":poses,
        "masks":{part:load("analysis/"+part+"_mask.json") for part in ["body","wst"]},
        "status": "passed",
        "file": str(output),
        "size": output.stat().st_size,
        "sha256": validation["sha256"],
        "ias_kind": validation["ias"]["kind"],
        "zip_entries": names,
        "packages": validation["packages"],
        "routes": validation["routes"],
        "chains_per_body_type": validation["chains"],
        "profile_chain_total": sum(validation["profiles"].values()),
        "materials": validation["materials"],
        "parts": {
            name: {
                "vertices": part["vertices"],
                "required_bones": part["required_bones"],
                "chains": part["chains"],
                "colliders": part["colliders"],
            }
            for name, part in build["parts"].items()
        },
        "toe_direction": toes,
        "excluded_overlay": build["excluded_overlay"],
        "ctc_cross_part_note": build["ctc_cross_part_note"],
        "source_helm": build["source_helm"],
        "game_testing": "required",
    }
    (ROOT / "analysis/delivery_audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
