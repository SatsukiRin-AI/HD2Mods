from __future__ import annotations

import copy
import json
import math
import sys
import types
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"D:\workspace\MHW-IAS\jobs\TelibokaV8")
MHW_REPO = Path(r"D:\workspace\MHW-IAS\tools") / "MHW_Model_Editor"
PHYS_REPO = Path(r"D:\workspace\MHW-IAS\tools") / "HD2PhysBoneTool"
sys.path.insert(0, str(MHW_REPO.parent))
sys.path.insert(0, str(PHYS_REPO))

CORE = {
    0: "root", 1: "hips", 2: "spine1", 3: "chest", 4: "neck", 13: "boss",
    5: "r_clavicle", 6: "r_shoulder", 7: "r_elbow", 8: "r_hand",
    9: "l_clavicle", 10: "l_shoulder", 11: "l_elbow", 12: "l_hand",
    14: "r_thigh", 15: "r_knee", 16: "r_foot", 17: "r_ball",
    18: "l_thigh", 19: "l_knee", 20: "l_foot", 21: "l_ball",
    80: "r_shoulder_twist", 81: "r_hand_twist",
    82: "l_shoulder_twist", 83: "l_hand_twist",
    31: "r_index_finger1", 32: "r_index_finger2", 33: "r_index_finger3",
    34: "r_middle_finger1", 35: "r_middle_finger2", 36: "r_middle_finger3",
    37: "r_ring_finger1", 38: "r_ring_finger2", 39: "r_ring_finger3",
    40: "r_thumb_finger1", 41: "r_thumb_finger2", 42: "r_thumb_finger3",
    44: "r_pinky_finger1", 45: "r_pinky_finger2", 46: "r_pinky_finger3",
    48: "l_index_finger1", 49: "l_index_finger2", 50: "l_index_finger3",
    51: "l_middle_finger1", 52: "l_middle_finger2", 53: "l_middle_finger3",
    54: "l_ring_finger1", 55: "l_ring_finger2", 56: "l_ring_finger3",
    57: "l_thumb_finger1", 58: "l_thumb_finger2", 59: "l_thumb_finger3",
    61: "l_pinky_finger1", 62: "l_pinky_finger2", 63: "l_pinky_finger3",
}
# Finger chains measured on the source before left/right exchange.
for side,base in [('r',31),('l',48)]:
    CORE.pop(base+9)
    for digit,start in [('thumb',0),('index',3),('middle',6),('ring',10),('pinky',13)]:
        for j in range(3):
            CORE[base+start+j]=f'{side}_{digit}_finger{j+1}'
PART_FOR_FILE = {"body": "Torso", "arm": "Arms", "leg": "Hips", "wst": "Hips"}
REPORT = {"parts": {}, "warnings": [], "chains": [], "colliders": []}
ALIASES = {}
SIDE_ALIASES = {}
SOURCE_PARENTS = {}
SIDE_PENDING = set()


def bone_function(name):
    return int(name.rsplit("_", 1)[1])


def extract_sources():
    result = {}
    for part, armature in [(obj.name.split(" Armature")[0], obj) for obj in bpy.data.objects if obj.type == "ARMATURE"]:
        short = part.split("_")[1].split("105")[0]
        if short not in PART_FOR_FILE:
            continue
        bones = {}
        for bone in armature.data.bones:
            function = bone_function(bone.name)
            parent_function = bone_function(bone.parent.name) if bone.parent else 255
            bones[function] = {
                "matrix": bone.matrix_local.copy(),
                "parent": parent_function,
            }
        meshes = []
        for obj in armature.children:
            if obj.type == "MESH":
                meshes.append(obj.data.copy())
        result[short] = {"bones": bones, "meshes": meshes}
    missing = set(PART_FOR_FILE).difference(result)
    if missing:
        raise RuntimeError(f"Missing source parts: {missing}")
    return result


def prepare_aliases(sources):
    ALIASES.clear()
    SOURCE_PARENTS.clear()
    for part, source in sources.items():
        SOURCE_PARENTS.update({(part, function): record["parent"] for function, record in source["bones"].items()})
    for part, source in sources.items():
        if part == "body":
            continue
        for function, record in source["bones"].items():
            if function in CORE:
                continue
            other = sources["body"]["bones"].get(function)
            if other is None and part != "arm":
                other = sources["arm"]["bones"].get(function)
            if other is None and part == "wst":
                other = sources["leg"]["bones"].get(function)
            if other is None:
                continue
            same_parent = record["parent"] == other["parent"]
            difference = max(
                abs(record["matrix"][row][column] - other["matrix"][row][column])
                for row in range(4) for column in range(4)
            )
            if same_parent and difference < 1.0e-4:
                continue
            alias_part = part
            if part == "wst" and function in sources["leg"]["bones"]:
                leg_record = sources["leg"]["bones"][function]
                if record["parent"] == leg_record["parent"] and max(
                    abs(record["matrix"][row][column] - leg_record["matrix"][row][column])
                    for row in range(4) for column in range(4)
                ) < 1.0e-4:
                    alias_part = "leg"
            ALIASES[(part, function)] = f"{alias_part}_MhBone_{function:03d}"


def semantic_name(function, part="body", side=None):
    if side is not None:
        return SIDE_ALIASES.get((side, function), semantic_name(function, part))
    if function in CORE:
        return CORE[function]
    return ALIASES.get((part, function), f"MhBone_{function:03d}")


def ensure_side_alias(owner, function, side):
    key = (side, function)
    if key in SIDE_ALIASES:
        return SIDE_ALIASES[key]
    name = f"{side}_arm_MhBone_{function:03d}"
    SIDE_ALIASES[key] = name
    if name not in owner.data.edit_bones:
        source = owner.data.edit_bones[semantic_name(function, "arm")]
        edit = owner.data.edit_bones.new(name)
        edit.head = (0.0, 0.0, 0.0)
        edit.tail = (0.0, 0.0, 1.0)
        edit.matrix = source.matrix
        edit.inherit_scale = "NONE"
        parent_function = SOURCE_PARENTS.get(("arm", function))
        if ("arm", parent_function) in SIDE_PENDING:
            parent = ensure_side_alias(owner, parent_function, side)
        else:
            parent = semantic_name(parent_function, "arm")
        if parent:
            edit.parent = owner.data.edit_bones[parent]
    return name


def merged_bone_records(sources):
    records = {}
    for part in ("arm", "leg", "wst", "body"):
        for function, record in sources[part]["bones"].items():
            name = semantic_name(function, part)
            if name not in records:
                records[name] = {**record, "function": function, "part": part}
    return records


def build_base_armature(sources, collection):
    records = merged_bone_records(sources)
    data = bpy.data.armatures.new("Manuka Shared Rig")
    owner = bpy.data.objects.new("Manuka Shared Rig", data)
    collection.objects.link(owner)
    bpy.context.view_layer.objects.active = owner
    owner.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    data.edit_bones.new("spine2")
    pending = dict(records)
    parents = {}
    core_parents = {41:"r_hand",58:"l_hand",2: "boss", 14: "hips", 18: "hips", 5: "chest", 9: "chest"}
    guard = 0
    while pending:
        guard += 1
        if guard > len(records) + 10:
            raise RuntimeError("Bone hierarchy cycle")
        progressed = False
        for key in list(pending):
            record = pending[key]
            function, part = record["function"], record["part"]
            parent_function = record["parent"]
            if function in core_parents:
                parent_name = core_parents[function]
            elif function == 3:
                parent_name = "spine2"
            else:
                parent_name = semantic_name(parent_function, part) if parent_function != 255 else None
            if parent_name and parent_name not in data.edit_bones:
                continue
            record = pending.pop(key)
            name = key
            if name in data.edit_bones:
                continue
            edit = data.edit_bones.new(name)
            edit.head = (0.0, 0.0, 0.0)
            edit.tail = (0.0, 0.0, 1.0)
            edit.matrix = record["matrix"]
            edit.inherit_scale = "NONE"
            if parent_name:
                parents[name] = parent_name
            progressed = True
        if not progressed:
            raise RuntimeError(f"Cannot resolve bone parents: {list(pending)}")
    print(f"EDIT BONES AFTER CREATION: {len(data.edit_bones)}", flush=True)
    for name, parent in parents.items():
        data.edit_bones[name].parent = data.edit_bones[parent]
    print(f"EDIT BONES AFTER PARENTING: {len(data.edit_bones)}", flush=True)

    spine1 = data.edit_bones["spine1"]
    chest = data.edit_bones["chest"]
    spine2 = data.edit_bones["spine2"]
    spine2.matrix = chest.matrix
    spine2.head = (spine1.head + chest.head) / 2.0
    spine2.tail = spine2.head + (chest.tail - chest.head)
    spine2.parent = spine1
    chest.parent = spine2
    for side in ("l", "r"):
        ball = data.edit_bones[f"{side}_ball"]
        toe = data.edit_bones.new(f"{side}_toe")
        toe.matrix = ball.matrix
        toe.tail = toe.head + Vector((0.0, 0.025, 0.0))
        toe.parent = ball
    for name in ("r_pinky_finger1", "l_pinky_finger1"):
        data.edit_bones[name].parent = data.edit_bones[name[0] + "_hand"]
    for edit in data.edit_bones:
        edit.use_deform = True
    for helper in ("spine2", "l_toe", "r_toe"):
        data.edit_bones[helper]["HD2BT_CustomBone"] = True
    print(f"EDIT BONES BEFORE OBJECT MODE: {len(data.edit_bones)}", flush=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"RIG BONES AFTER OBJECT MODE: {len(owner.data.bones)}", flush=True)
    owner.select_set(False)
    return owner


def join_meshes(meshes, name, collection):
    objects = []
    for mesh in meshes:
        obj = bpy.data.objects.new(name + "_part", mesh.copy())
        collection.objects.link(obj)
        objects.append(obj)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = name
    for modifier in list(result.modifiers):
        result.modifiers.remove(modifier)
    result.parent = None
    result.matrix_world.identity()
    return result


def split_arm(mesh_owner, side):
    sign = 1 if side == "r" else -1
    bm = bmesh.new()
    bm.from_mesh(mesh_owner.data)
    remove = [vertex for vertex in bm.verts if vertex.co.x * sign < -1e-5]
    bmesh.ops.delete(bm, geom=remove, context="VERTS")
    if not bm.verts:
        bm.free()
        raise RuntimeError(f"Arm split {side} produced no vertices")
    bm.to_mesh(mesh_owner.data)
    bm.free()
    mesh_owner.name = f"Manuka_{'Right' if side == 'r' else 'Left'}Arm"
    return mesh_owner


def rename_mesh_groups(obj, source_part):
    for group in obj.vertex_groups:
        if group.name.startswith("MhBone_"):
            function = bone_function(group.name)
            group.name = semantic_name(function, source_part)
    for modifier in obj.modifiers:
        if modifier.type == "ARMATURE":
            modifier.use_vertex_groups = True


def make_part_owner(base, name, mesh, slot, collection, source_part):
    data = base.data.copy()
    owner = bpy.data.objects.new(name + " Rig", data)
    collection.objects.link(owner)
    mesh.name = name
    mesh.parent = owner
    modifier = mesh.modifiers.new(name="Armature", type="ARMATURE")
    modifier.object = owner
    rename_mesh_groups(mesh, source_part)
    mesh["HD2BT_PartSlot"] = slot
    mesh["HD2BT_VariantKind"] = "BASE"
    mesh["HD2BT_BaseGroup"] = "Manuka"
    mesh["Z_ObjectID"] = "0"
    mesh["MeshInfoIndex"] = 0
    mesh["BoneInfoIndex"] = 0
    return owner, mesh


def read_physics(owner, sources):
    from MHW_Model_Editor.addons.MHW_Model_Editor.modules.ctc.file_ctc import readCTCFile
    from MHW_Model_Editor.addons.MHW_Model_Editor.modules.ccl.file_ccl import readCCLFile
    ctc, ccl = {}, {}
    for part in PART_FOR_FILE:
        if not list((ROOT / "source_manuka").rglob(f"f_{part}105_0000.ctc")): continue
        path = next((ROOT / "source_manuka").rglob(f"f_{part}105_0000.ctc"))
        print(f"BASE RIG BONES: {len(owner.data.bones)}; sample={[bone.name for bone in list(owner.data.bones)[:12]]}", flush=True)
        raw_names = {f"MhBone_{function:03d}": owner.data.bones[semantic_name(function, part)]
                     for function in sources[part]["bones"]}
        ctc[part] = readCTCFile(str(path), raw_names)
        print(f"CTC MATCH {part}: raw_names={len(raw_names)} chains={len(ctc[part].ChainList)} missing={len(ctc[part].misBoneSet)}", flush=True)
        if ctc[part].misBoneSet:
            print("MISSING", sorted(ctc[part].misBoneSet), flush=True)
        ccl_path = path.with_suffix(".ccl")
        ccl[part] = readCCLFile(str(ccl_path), raw_names) if ccl_path.exists() else None
    return ctc, ccl


def weighted_bones(mesh):
    groups = {group.index: group.name for group in mesh.vertex_groups}
    result = set()
    for vertex in mesh.data.vertices:
        for membership in vertex.groups:
            if membership.weight > 0:
                result.add(groups[membership.group])
    return result


def required_bones(owner, mesh, slot=None):
    required = weighted_bones(mesh)
    project = owner.data.hd2pb_project
    for chain in project.chains:
        if slot is not None and chain.get("OwnerSlot") != slot:
            continue
        for node in chain.nodes:
            required.add(node.bone_name)
    for collider in project.colliders:
        if slot is not None and collider.get("OwnerSlot") != slot:
            continue
        if collider.bone_name:
            required.add(collider.bone_name)
        if collider.bone_name_b:
            required.add(collider.bone_name_b)
    for name in list(required):
        bone = owner.data.bones.get(name)
        while bone:
            required.add(bone.name)
            bone = bone.parent
    return sorted(required)


def create_chain(owner, chain_data, part, index):
    import HD2PhysBoneTool.physbone.blender.operators as operators
    nodes = chain_data.NodeList
    if len(nodes) < 2:
        return None
    source_part = getattr(chain_data, "SourcePart", part)
    source_side = getattr(chain_data, "AliasSide", None)
    actual = [owner.data.bones[semantic_name(node.BoneFunctionID, source_part, source_side)] for node in nodes]
    first = actual[0]
    if first.parent is None:
        REPORT["warnings"].append(f"{part} chain {index}: root has no parent; skipped")
        return None
    bones = [first.parent, *actual]
    key = tuple(bone.name for bone in actual)
    if key in create_chain.existing:
        REPORT["warnings"].append(f"{part} chain {index}: duplicate chain skipped")
        return None
    create_chain.existing.add(key)
    operator = types.SimpleNamespace(report=lambda level, message: print("HD2PB", level, message, flush=True))
    result = operators._execute_chain_creation(operator, bpy.context, bones)
    if "FINISHED" not in result:
        raise RuntimeError(f"Failed to create {part} chain {index}: {result}")
    project = owner.data.hd2pb_project
    chain = project.chains[-1]
    chain.display_name = f"{getattr(chain_data, 'OwnerSlot', part)}_ctc_{index:02d}"
    chain["OwnerSlot"] = getattr(chain_data, "OwnerSlot", part)
    chain.local_bend = True
    chain.root_swing = False
    chain.collision_mask = 0x7FFFFFFF
    profile = next(profile for profile in project.profiles if profile.uuid == chain.spring_profile_uuid)
    profile.display_name = f"{part}_ctc_{index:02d}_params"
    profile.stiffness = max(0.02, min(1.0, float(chain_data.SpringCoef) * 10.0))
    profile.damping = max(0.0, min(1.0, float(chain_data.Damping)))
    gravity = chain_data.Gravity
    profile.gravity = (gravity[0] / 100.0, -gravity[2] / 100.0, gravity[1] / 100.0)
    for node, source in zip(chain.nodes[1:], nodes):
        node.radius = max(0.001, min(0.5, source.BoneColRadius / 100.0))
        node.limit_kind = "CONE"
        node.limit_angle = max(0.0, min(math.pi, source.AngleLimitRadius))
        node.stiffness_scale = max(0.05, min(10.0, source.ElasticCoef))
    if source_part=='body' and nodes[0].BoneFunctionID in (159,164,169,179,184):
        for n,angle in zip(chain.nodes[1:],[6,9,14,18,22]):
            n.limit_angle=min(n.limit_angle,math.radians(angle))
            n.stiffness_scale=max(n.stiffness_scale,1.65)
    if source_part=='wst':
        from HD2PhysBoneTool.physbone.blender import ownership
        grav=tuple(profile.gravity)
        profile=project.profiles.add()
        profile.uuid=ownership.new_uuid()
        profile.display_name='CapeOnly'
        profile.gravity=grav
        chain.spring_profile_uuid=profile.uuid
        profile.wind=(0,-.12,0)
        profile.damping=.24
        profile.stiffness=.29
        assert len(chain.nodes[1:])==5
        for n,angle,scale in zip(chain.nodes[1:],[3,7,13,19,25],[2,1.55,1.18,.95,.78]):
            n.limit_angle=math.radians(angle)
            n.stiffness_scale=scale
        print("CAPE_PHYS",list(profile.wind),[(n.bone_name,math.degrees(n.limit_angle),n.stiffness_scale) for n in chain.nodes[1:]],flush=True)
    REPORT["chains"].append({"part": part, "index": index, "nodes": len(actual), "name": chain.display_name})
    return chain


def convert_collider(owner, collision, part, index):
    project = owner.data.hd2pb_project
    collider = project.colliders.add()
    collider.uuid = __import__("HD2PhysBoneTool.physbone.blender.ownership", fromlist=["new_uuid"]).new_uuid()
    collider.display_name = f"{part}_ccl_{index:02d}"
    collider["OwnerSlot"] = getattr(collision, "OwnerSlot", part)
    source_part = getattr(collision, "SourcePart", part)
    start_name = semantic_name(collision.StartID, source_part)
    end_name = semantic_name(collision.EndID, source_part) if collision.ColShape == 1 else ""
    simulated = {node.bone_name for chain in project.chains for node in chain.nodes[1:]}
    collider.kind = "CAPSULE" if collision.ColShape == 1 else "SPHERE"
    collider.bone_name = start_name
    collider.bone_name_b = end_name
    collider.attachment_mode = "DYNAMIC" if start_name in simulated else "STATIC"
    if end_name in simulated:
        collider.bone_name_b = ""
        collider.kind = "SPHERE"
    start = collision.StartPos
    end = collision.EndPos
    collider.a = (start[0] / 100.0, -start[2] / 100.0, start[1] / 100.0)
    collider.b = (end[0] / 100.0, -end[2] / 100.0, end[1] / 100.0)
    collider.radius = max(0.001, collision.ColRadius / 100.0)
    collider.group_mask = 1
    collider.collision_mask = 0x7FFFFFFF
    REPORT["colliders"].append({"part": part, "index": index, "bone": start_name, "dynamic": collider.attachment_mode})


def initialize_project(owner, part, chains, collisions):
    import HD2PhysBoneTool.physbone.blender as pb
    import HD2PhysBoneTool.physbone.blender.controllers as controllers
    bpy.ops.object.select_all(action="DESELECT")
    owner.select_set(True)
    bpy.context.view_layer.objects.active = owner
    bpy.ops.hd2pb.initialize_project()
    project = owner.data.hd2pb_project
    project.new_chain_auto_tail = False
    create_chain.existing = set()
    print(f"INITIALIZING {part}: {len(chains)} chains, {len(collisions)} colliders", flush=True)
    for index, chain in enumerate(chains):
        created = create_chain(owner, chain, part, index)
        print(f"CHAIN {part} {index}: {created is not None}", flush=True)
    for index, collision in enumerate(collisions):
        convert_collider(owner, collision, part, index)
    controllers.rebuild_project_controllers(owner, context_scene=bpy.context.scene)
    return project


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "analysis" / "manuka_source.blend"))
    sources = extract_sources()
    prepare_aliases(sources)
    print(f"PART-SPECIFIC BONE ALIASES: {len(ALIASES)}", flush=True)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    collection = bpy.data.collections.new("IAS Manuka Build")
    bpy.context.scene.collection.children.link(collection)
    base = build_base_armature(sources, collection)
    physics = read_physics(base, sources)
    import HD2PhysBoneTool.physbone.blender as pb
    pb.register()

    body = join_meshes(sources["body"]["meshes"], "Manuka_Torso", collection)
    group_a = [m for m in sources["arm"]["meshes"] if m.materials[0].name.split('@')[-1].split('.')[0] in ['Ch_Pl_Standard_Mt__4']]
    group_b = [m for m in sources["arm"]["meshes"] if m not in group_a]
    assert group_a and group_b
    right_arm = join_meshes(group_a, "WholeA", collection)
    left_arm = join_meshes(group_b, "WholeB", collection)
    leg_group = join_meshes(sources["leg"]["meshes"], "Manuka_LegSource", collection)
    wst_group = join_meshes(sources["wst"]["meshes"], "Manuka_WstSource", collection)
    rename_mesh_groups(leg_group, "leg")
    rename_mesh_groups(wst_group, "wst")
    legs = join_meshes([leg_group.data, wst_group.data], "Manuka_Hips", collection)
    bpy.data.objects.remove(leg_group, do_unlink=True)
    bpy.data.objects.remove(wst_group, do_unlink=True)

    parts = {}
    for slot, mesh, source_part in (
        ("Torso", body, "body"), ("RightArm", right_arm, "arm"),
        ("LeftArm", left_arm, "arm"), ("Hips", legs, "leg"),
    ):
        mesh.parent = base
        modifier = mesh.modifiers.new(name="Armature", type="ARMATURE")
        modifier.object = base
        rename_mesh_groups(mesh, source_part)
        mesh["HD2BT_PartSlot"] = slot
        mesh["HD2BT_VariantKind"] = "BASE"
        mesh["HD2BT_BaseGroup"] = "Manuka"
        mesh["Z_ObjectID"] = "0"
        mesh["MeshInfoIndex"] = 0
        mesh["BoneInfoIndex"] = 0
        parts[slot] = (base, mesh)

    all_chains, all_collisions = [], []
    for source_part, ctc in physics[0].items():
        if source_part == "body" or source_part in ("leg", "wst"):
            slot = "Torso" if source_part == "body" else "Hips"
            for chain in ctc.ChainList:
                affected = {semantic_name(node.BoneFunctionID, source_part) for node in chain.NodeList}
                if not affected & weighted_bones(parts[slot][1]):
                    REPORT["warnings"].append(f"{slot} unweighted {source_part} chain skipped")
                    continue
                chain.SourcePart = source_part
                chain.OwnerSlot = slot
                all_chains.append(chain)
            if physics[1][source_part]:
                for collision in physics[1][source_part].CollisionList:
                    collision.SourcePart = source_part
                    collision.OwnerSlot = slot
                    all_collisions.append(collision)
        elif source_part == "arm":
            for chain in ctc.ChainList:
                affected = {semantic_name(node.BoneFunctionID, "arm") for node in chain.NodeList}
                owners = [slot for slot in ("RightArm", "LeftArm") if affected & weighted_bones(parts[slot][1])]
                if len(owners) == 2:
                    for slot in owners:
                        duplicate = copy.deepcopy(chain)
                        duplicate.SourcePart = "arm"
                        duplicate.OwnerSlot = slot
                        duplicate.AliasSide = slot[0].lower()
                        all_chains.append(duplicate)
                        for node in duplicate.NodeList:
                            if node.BoneFunctionID not in CORE:
                                SIDE_PENDING.add(("arm", node.BoneFunctionID))
                elif owners:
                    chain.SourcePart = "arm"
                    chain.OwnerSlot = owners[0]
                    all_chains.append(chain)
                else:
                    REPORT["warnings"].append("Unweighted arm chain skipped")

    bpy.context.view_layer.objects.active = base
    bpy.ops.object.mode_set(mode="EDIT")
    for _part, function in sorted(SIDE_PENDING):
        for side in ("r", "l"):
            ensure_side_alias(base, function, side)
    for slot, side in (("RightArm", "r"), ("LeftArm", "l")):
        mesh = parts[slot][1]
        for _part, function in sorted(SIDE_PENDING):
            old_name = semantic_name(function, "arm")
            new_name = SIDE_ALIASES[(side, function)]
            group = mesh.vertex_groups.get(old_name)
            if group is not None:
                group.name = new_name
    bpy.ops.object.mode_set(mode="OBJECT")

    initialize_project(base, "Shared", all_chains, all_collisions)
    from HD2PhysBoneTool.physbone.blender import adapter_v1
    adapter_v1.validate_authoring_object(base)
    for part, (owner, mesh) in parts.items():
        required = required_bones(owner, mesh, part)
        chain_count = sum(chain.get("OwnerSlot") == part for chain in owner.data.hd2pb_project.chains)
        collider_count = sum(collider.get("OwnerSlot") == part for collider in owner.data.hd2pb_project.colliders)
        REPORT["parts"][part] = {
            "vertices": len(mesh.data.vertices), "faces": len(mesh.data.polygons),
            "weighted_bones": len(weighted_bones(mesh)), "required_bones": len(required),
            "chains": chain_count, "colliders": collider_count,
            "materials": [material.name for material in mesh.data.materials],
        }
        if len(required) > 256:
            raise RuntimeError(f"{part} exceeds 256-bone capacity: {len(required)}")
        print("PART", part, REPORT["parts"][part], flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = parts["Torso"][1]
    parts["Torso"][1].select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "analysis" / "manuka_ias_build.blend"))
    (ROOT / "analysis" / "ias_build_report.json").write_text(
        json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("IAS BUILD COMPLETE", flush=True)


main()
