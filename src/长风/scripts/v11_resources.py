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
def materials():
    ids=json.loads(Path('analysis/v11_export_results.json').read_bytes())['materials']
    tex={r['name']:int(r['id'],16) for r in json.loads(Path('analysis/texture_conversion.json').read_bytes())}
    source=json.loads(Path('analysis/mrl3_materials.json').read_bytes())
    mapping={}
    for part in source.values():
        for m in part:
            if m['name'] in ids:
                name=next(v['value'].split(chr(92))[-1] for k,v in m['resources'].items() if 'Albedo' in k)
                assert mapping.setdefault(m['name'],name)==name
    print(mapping)
    assert set(mapping)==set(ids)
    with ZipFile(next(Path('dist').glob('*v9B.zip'))) as z:
        rows=list(unpack(*(z.read('Addon/9ba626afa44a3aa3.patch_0'+s) for s in suffixes)))
    wanted={tex[n] for n in [*mapping.values(),'C_NM','Body_RMT']}
    result=[r for r in rows if (r[1]==TEXTURE and r[0] in wanted) or (r[1]==MATERIAL and r[0]==0x7712EE7808E0EC50)]
    for name,f in ids.items():
        b=bytearray(next(r[2] for r in rows if r[0]==int(f,16)))
        struct.pack_into('<Q',b,156,tex[mapping[name]])
        result.append((int(f,16),MATERIAL,bytes(b),b'',b''))
    assert len(result)==15
    for s,blob in zip(suffixes,pack(result)):
        Path('build/v11_body/41203170aae394c0.patch_1'+s).write_bytes(blob)
if __name__=='__main__':materials()
