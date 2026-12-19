import json,struct
from pathlib import Path
from build_material_patch import MATERIAL,TEXTURE,make_archive
from convert_textures import dds_header
from zipfile import ZipFile

def unpack(data,gpu,stream):
    nt,n=struct.unpack_from('<II',data,4)
    for i in range(n):
        v=struct.unpack_from('<7Q6I',data,72+nt*32+i*80)
        row=(v[0],v[1],data[v[2]:v[2]+v[7]],gpu[v[4]:v[4]+v[9]],stream[v[3]:v[3]+v[8]])
        assert tuple(map(len,row[2:]))==(v[7],v[9],v[8])
        yield row

def pack(rows):
    data,gpu,stream=make_archive(sorted(rows,key=lambda r:(r[1],r[0])))
    b=bytearray(data)
    struct.pack_into('<2Q',b,32,len(b),len(gpu))
    nt=struct.unpack_from('<I',b,4)[0]
    for i in range(nt):struct.pack_into('<II',b,72+i*32+24,16,64)
    for i in range(len(rows)):struct.pack_into('<II',b,72+nt*32+i*80+68,16,64)
    assert sorted(unpack(b,gpu,stream))==sorted(rows)
    return bytes(b),gpu,stream

suffixes=('','.gpu_resources','.stream')
