from finish import start
import sys
job,c,cfg=start(sys.argv[1])
from v11_check import *
from append_stock_units import replace_table
from zipfile import ZIP_DEFLATED
import uuid,re,hashlib
source=Path('dist/converted.zip')
target=Path('dist')/(cfg['title']+'_'+c['body']['display_name'].split()[0]+'_IAS.zip')
assert target.parent==Path('dist')
rows=read(source)
for k in list(rows):
    f,t,b,g,s=rows[k]
    if k in stock and t==unit:
        del rows[k]
    elif b'local model={' in b:
        src=b[8:].decode()
        enc=replace_table(src,'nativeMenu','{["hosts"]={},["owner"]={}}').encode()
        assert struct.unpack_from('<I',b)[0]==len(b)-8
        rows[k]=(f,t,struct.pack('<I',len(enc))+b[4:8]+enc,g,s)
with ZipFile(source) as z:manifest=json.loads(z.read('manifest.json'))
manifest['Guid']=str(uuid.uuid5(uuid.UUID(manifest['Guid']),c['sha256']+c['body']['archive']))
with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=3) as z:
    z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False))
    for suffix,blob in zip(suffixes,pack(rows.values())):
        z.writestr('Addon/9ba626afa44a3aa3.patch_0'+suffix,blob)
out=read(target)
assert out==rows and not any(k in stock and k[0]!=pkg for k in rows)
profiles={}
packages={}
for k,(_,t,b,g,s) in out.items():
    if t==pkg:
        assert deps(stock[k])<=deps(b)<=stock.keys()|out.keys()
        packages[f'{k[1]:016x}']=len(deps(b))
    if t==MATERIAL and struct.unpack_from('<Q',b,24)[0]:
        assert (MATERIAL,struct.unpack_from('<Q',b,24)[0]) in out
        assert all((TEXTURE,x) in out for x in struct.unpack_from('<3Q',b,148))
    if t!=0xA14E8DFA2CD117E2:continue
    if b'["chains"]=' in b:
        src=b[8:].decode()
        uid=re.search(r'\["unit"\]="([0-9a-f]{16})"',src).group(1)
        assert (unit,int(uid,16)) in out
        profiles[uid]=len(loads(extract_table(src,'chains')))
    if b'local model={' in b:
        model=loads(re.search(r'^local model=(\{.*\})\s*$',b[8:].decode(),re.M).group(1))
        for a,(dest,domain) in model['routes'].items():
            assert (unit,int(a,16)) in stock and (unit,int(dest,16)) in out
        Path('analysis/final_model.json').write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf8')
assert set(packages)=={c[d]['archive'] for d in ['body','head']}
assert not model['nativeMenu']['hosts']
for side in 'rl':
    rest=model['poseRest']
    assert rest[side+'_toe'][1][1]>rest[side+'_ball'][1][1]>rest[side+'_foot'][1][1]
mats=json.loads(Path('analysis/v10_export_results.json').read_bytes())['materials']
for key,x in mats.items():
    assert (MATERIAL,int(x,16)) in out
    assert any(struct.pack('<Q',int(x,16)) in r[2] for k,r in out.items() if k[0]==unit),key
chains=len(json.loads(Path('analysis/ias_build_report.json').read_bytes())['chains'])
report=dict(file=str(target.resolve()),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),packages=packages,profiles=profiles,chains=chains,routes=len(model['routes']),equipment=model['model']['equipment'],materials=len(mats),manifest=manifest)
print(report)
assert sum(profiles.values())==2*chains
Path('analysis/validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
