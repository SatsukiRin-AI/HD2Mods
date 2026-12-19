from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

HEADER = struct.Struct("<I4H3IQI4xQ8Q")
MESH = struct.Struct("<7H2B6I1xB3H8x4BI")
BONE = struct.Struct("<HBBff3f")
BLOCKS = {
    4130816028: ("PosNorTanUV1Weight4Bone4", 32, 4, False),
    1014171488: ("PosNorTanUV1ColorWeight4Bone4", 36, 4, True),
    912889255: ("PosNorTanUV1ColorWeight8Bone8", 44, 8, True),
}
IMPORT_MATRIX = None


def import_matrix():
    global IMPORT_MATRIX
    if IMPORT_MATRIX is None:
        from math import radians
        from mathutils import Matrix
        IMPORT_MATRIX = Matrix.Rotation(radians(90.0), 4, "X") @ Matrix.Scale(0.01, 4)
    return IMPORT_MATRIX


def read_cstring(data: bytes, offset: int) -> str:
    return data[offset:data.index(0, offset)].decode("utf-8")


def decode_weights(raw: np.ndarray, count: int) -> np.ndarray:
    count = min(8 if count > 8 else count, 8)
    if raw.dtype == np.uint32:
        result = np.zeros((len(raw), 4), dtype=np.float32)
        result[:, 0] = (raw & 1023) / 1023.0
        result[:, 1] = ((raw >> 10) & 1023) / 1023.0
        result[:, 2] = ((raw >> 20) & 1023) / 1023.0
        result[:, 3] = np.maximum(1.0 - result[:, :3].sum(axis=1), 0.0)
        result[result[:, 3] < 1e-6, 3] = 0.0
        return result[:, :count]
    result = np.zeros((len(raw), 8), dtype=np.float32)
    result[:, 0] = (raw & 1023) / 1023.0
    result[:, 1] = ((raw >> 10) & 1023) / 1023.0
    result[:, 2] = ((raw >> 20) & 1023) / 1023.0
    for index, shift in enumerate((32, 40, 48, 56), start=3):
        result[:, index] = ((raw >> shift) & 255) / 1023.0
    result[:, 7] = np.maximum(1.0 - result[:, :7].sum(axis=1), 0.0)
    result[result[:, 7] < 1e-6, 7] = 0.0
    return result[:, :count]


class Mod3File:
    def __init__(self, path: Path):
        self.path = Path(path)
        data = self.path.read_bytes()
        self.data = data
        values = HEADER.unpack_from(data)
        if values[0] != 4476749:
            raise ValueError(f"Not a MHW MOD3 file: {path}")
        self.header = {
            "version": values[1], "bone_count": values[2], "mesh_count": values[3],
            "material_count": values[4], "vertex_count": values[5], "face_count": values[6],
            "vertex_buffer_size": values[8], "group_count": values[9], "timestamp": values[10],
            "bone_offset": values[11], "group_offset": values[12], "material_offset": values[13],
            "mesh_offset": values[14], "vertex_offset": values[15], "face_offset": values[16],
        }
        self.materials = [
            read_cstring(data, self.header["material_offset"] + index * 128)
            for index in range(self.header["material_count"])
        ]
        self.bones = self._read_bones()
        self.meshes = [self._read_mesh(index) for index in range(self.header["mesh_count"])]

    def _read_bones(self):
        count = self.header["bone_count"]
        if not count:
            return []
        offset = self.header["bone_offset"]
        buffer_offset = offset + count * BONE.size
        matrices = np.frombuffer(self.data, dtype="<f4", count=count * 32, offset=buffer_offset)
        matrices = matrices.reshape((2, count, 4, 4))
        world = np.linalg.inv(matrices[1])
        remap = np.frombuffer(self.data, dtype=np.uint8, count=512, offset=buffer_offset + count * 128)
        remap_indices = np.arange(512)
        valid = remap != 255
        remap_dict = dict(zip(remap[valid].tolist(), remap_indices[valid].tolist()))
        result = []
        for index in range(count):
            function, parent, symmetry, unknown, length, x, y, z = BONE.unpack_from(
                self.data, offset + index * BONE.size
            )
            if index not in remap_dict:
                continue
            while parent != 255 and parent not in remap_dict:
                parent = BONE.unpack_from(self.data, offset + parent * BONE.size)[1]
            result.append({
                "index": index, "function": remap_dict[index], "name": f"MhBone_{remap_dict[index]:03d}",
                "parent": parent, "symmetry": symmetry, "unknown": unknown,
                "length": length, "position": [x, y, z], "world": world[index].tolist(),
            })
        return result

    def _read_mesh(self, index: int):
        fields = MESH.unpack_from(self.data, self.header["mesh_offset"] + index * 80)
        info = {
            "index": index, "shadow": fields[0], "vertex_count": fields[1], "group": fields[2],
            "material": fields[3], "lod": fields[4], "unk1": fields[5],
            "weight_dynamics": fields[6], "block_size": fields[7], "render_mode": fields[8],
            "vertex_sub": fields[9], "vertex_offset": fields[10], "block_type": fields[11],
            "before_faces": fields[12], "face_count": fields[13], "vertex_base": fields[14],
            "bounding_boxes": fields[15], "mesh_index": fields[16], "vert_min": fields[17],
            "vert_max": fields[18], "unk3": list(fields[19:23]), "before_vertices": fields[23],
        }
        if info["block_type"] not in BLOCKS:
            raise ValueError(f"Unsupported block type {info['block_type']} in {self.path} mesh {index}")
        name, block_size, packed_size, has_color = BLOCKS[info["block_type"]]
        if block_size != info["block_size"]:
            raise ValueError(f"Block size mismatch in {self.path} mesh {index}")
        dtype_fields = [
            ("position", "<f4", (3,)),
            ("nor_tan", "i1", (2, 4)),
            ("uv", "<f2", (2,)),
            ("weight", "<u4" if packed_size == 4 else "<u8"),
            ("bone", "u1", (packed_size,)),
        ]
        if has_color:
            dtype_fields.append(("color", "u1", (4,)))
        dtype = np.dtype(dtype_fields)
        if dtype.itemsize != block_size:
            raise AssertionError((dtype.itemsize, block_size))
        vertex_offset = (
            self.header["vertex_offset"] + info["vertex_offset"]
            + block_size * (info["vertex_sub"] + info["vertex_base"])
        )
        vertices = np.frombuffer(self.data, dtype=dtype, count=info["vertex_count"], offset=vertex_offset)
        uv = vertices["uv"].copy()
        uv[:, 1] = 1.0 - uv[:, 1]
        normal = vertices["nor_tan"][:, 0, :3].astype(np.float32) / 127.0
        tangent = vertices["nor_tan"][:, 1, :3].astype(np.float32) / 127.0
        faces = np.frombuffer(
            self.data, dtype="<u2", count=info["face_count"],
            offset=self.header["face_offset"] + info["before_faces"] * 2,
        ).reshape((-1, 3)).astype(np.int32)
        faces -= info["vertex_sub"]
        if np.any((faces < 0) | (faces >= info["vertex_count"])):
            raise ValueError(f"Face index out of range in {self.path} mesh {index}")
        return {
            "info": info, "name": name, "material": self.materials[info["material"]],
            "position": vertices["position"], "normal": normal, "tangent": tangent, "uv": uv,
            "weight": decode_weights(vertices["weight"], info["weight_dynamics"] >> 3),
            "bone": vertices["bone"][:, :info["weight_dynamics"] >> 3],
            "color": vertices["color"] if has_color else None,
            "faces": faces,
        }


def create_blender_asset(mod3: Mod3File, collection, *, armature_name=None):
    import bpy
    from mathutils import Vector

    armature = None
    if mod3.bones:
        name = armature_name or f"{mod3.path.stem} Armature"
        data = bpy.data.armatures.new(name)
        armature = bpy.data.objects.new(name, data)
        collection.objects.link(armature)
        armature.show_in_front = True
        bpy.context.view_layer.objects.active = armature
        armature.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        names = {bone["index"]: bone["name"] for bone in mod3.bones}
        parents = []
        for bone in mod3.bones:
            edit = data.edit_bones.new(bone["name"])
            edit.head = (0.0, 0.0, 0.0)
            edit.tail = edit.head + Vector((0.0, 0.0, 1.0))
            edit.matrix = bone["world"]
            edit.inherit_scale = "NONE"
            edit["Mod3_Bone_Unkn"] = bone["unknown"]
            if bone["parent"] != 255:
                parents.append((edit, names[bone["parent"]]))
        for edit, parent in parents:
            edit.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        armature.matrix_world = armature.matrix_world @ import_matrix()
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        armature.select_set(False)

    remap = {bone["index"]: bone["name"] for bone in mod3.bones}
    material_map = {}
    for name in mod3.materials:
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material_map[name] = material

    objects = []
    for mesh in mod3.meshes:
        info = mesh["info"]
        name = f"Group_{info['group']}_Mesh_{info['index']}__{mesh['material']}"
        data = bpy.data.meshes.new(name)
        data.from_pydata(mesh["position"].tolist(), [], mesh["faces"].tolist())
        data.update(calc_edges=True)
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
        data.normals_split_custom_set_from_vertices(
            [tuple(value / np.linalg.norm(value)) if np.linalg.norm(value) else (0.0, 0.0, 0.0)
             for value in mesh["normal"]]
        )
        uv = data.uv_layers.new(name="UVMap0")
        for polygon in data.polygons:
            for vertex_index, loop_index in zip(polygon.vertices, polygon.loop_indices):
                uv.data[loop_index].uv = mesh["uv"][vertex_index]
        if mesh["color"] is not None:
            colors = data.vertex_colors.new(name="Color")
            for loop in data.loops:
                colors.data[loop.index].color = (mesh["color"][loop.vertex_index] / 255.0).tolist()
        obj = bpy.data.objects.new(name, data)
        used = sorted({int(value) for value in mesh["bone"].reshape(-1)})
        for bone_index in used:
            if bone_index in remap:
                obj.vertex_groups.new(name=remap[bone_index])
        for vertex_index, (indices, weights) in enumerate(zip(mesh["bone"], mesh["weight"])):
            for bone_index, weight in zip(indices, weights):
                if weight > 0 and bone_index in remap:
                    obj.vertex_groups[remap[int(bone_index)]].add(
                        [vertex_index], float(weight), "REPLACE"
                    )
        if armature:
            obj.parent = armature
            modifier = obj.modifiers.new(name="Armature", type="ARMATURE")
            modifier.object = armature
        data.transform(import_matrix())
        data.materials.append(material_map[mesh["material"]])
        data["Mod3_Mesh_ShadowFlag"] = info["shadow"]
        data["Mod3_Mesh_RenderMode"] = info["render_mode"]
        data["Mod3_Mesh_Unkn"] = info["unk3"]
        data["Mod3_Mesh_Index"] = info["mesh_index"]
        collection.objects.link(obj)
        objects.append(obj)
    return armature, objects
