from dragonjade import *
from inventory import inventory
from handle_info import readmesh
from retract import clearance
from detonate import unpack
import shutil
folder=Path('dist/V6')
def verify(path,orig,blue):
 report=inventory(path)
 with zipfile.ZipFile(path) as pkg, zipfile.ZipFile(orig) as src:
  assert pkg.testzip() is None
  assert all('/' not in name for name in pkg.namelist())
  edited=unpack(pkg,main);old=unpack(src,main);aux=unpack(pkg,remote)
  assert len(aux)==7 and len(old)+7==len(edited)
  assert all(edited[k]==v for k,v in old.items())
  assert all(edited[k]==v for k,v in aux.items())
  for name in src.namelist():
   if common in name:assert pkg.read(Path(name).name)==src.read(name)
  report['min_clearance_mm']=clearance(edited)
  for arch in [main,remote]:
   records=rows(pkg.read(arch+'.patch_0'))
   base={(r[0],r[1]):r[5:7] for r in rows(Path('stock/'+arch).read_bytes())}
   for r in records:
    if r[1]==types['unit'] and r[:2] in base:assert base[r[:2]]==r[5:7]
  d,g=get(aux,'9d8e',8864)
  raw,g0=get(S,'9d8e',8864)
  assert raw[:5616]==d[:5616] and g[:560]==g0[:560]
  assert d[8828:]==raw[8828:]
  info=[]
  for m in offsets(d,100):
   node,_,lod,idx=u(d,m+48,4)
   if not idx:continue
   stats={};assembled=[]
   for xyz,faces,bone in readmesh(d,g,m):
    v=xyz[faces.ravel()].astype(float)
    p=368+64*26+64*node+48
    disp=np.frombuffer(d,'<f4',3,p)
    if idx==1:
     start=offsets(d,88)[lod]
     n,off,b,_=u(d,start,4)
     for k in np.unique(bone):
      # Assert the same bind-space transformation for each draw group.
      inv=np.frombuffer(d,'<f4',16,start+off+64*u(d,start+b,n).index(k)).reshape(4,4)
      pose=np.frombuffer(d,'<f4',16,368+64*26+64*int(k)).reshape(4,4)
      delta=inv@pose
      assert np.allclose(delta[:3,:3],np.eye(3),atol=1e-5)
      assert np.linalg.norm(delta[3,:3]-disp)<.00002
    for k in np.unique(bone):stats[int(k)]=int(sum(bone==k))+stats.get(int(k),0)
    assembled.append((v+disp)@Q*1000)
   if idx==1 and lod<=3:assert set(stats)=={18,20,21,22}
   v=np.vstack(assembled)
   assert np.isfinite(v).all() and np.abs(v[:,0]).max()<28 and 127<v[:,2].max()<136 and -65<v[:,2].min()<-60
   assert np.linalg.norm(v[:,:2],axis=1).max()<89
   info.append(dict(node=node,stream=idx,lod=lod,triangles=stats))
  assert len(info)==9
  report['detonator']=info
  report['v5_resources_preserved']=len(old)
  report['preview']='Compiled LOD 0, offline lighting'
  export_preview(edited,blue)
 Path('work',path.stem+'.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(tag(blue),len(old),info[-1],path.stat().st_size,report['sha256'])
def assemble(blue):
 folder.mkdir(exist_ok=True)
 source=next(Path('dist/V5').glob('*冥赤龙*.zip' if blue else '*煌黑龙*.zip'))
 title='BOM30 石焚器｜'+('冥赤龙·赤帝苍星' if blue else '煌黑龙·终结审判')+' V6 龙玉引爆器'
 path=folder/(title+'.zip')
 items=jade_records(blue)
 with zipfile.ZipFile(source) as src,zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as dest:
  meta=json.loads(src.read('manifest.json'))
  meta.update(Name=title,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/v6/'+tag(blue))),
    Description=('暗红鳞甲、金爪和苍星龙玉。'if blue else '黑紫逆鳞、冷银龙爪与冰火龙玉。')+
    '含新遥控器、随动结晶扳机和保险销。完整保留 V5 引爆特效、技能音轨与 40 米边界。停用旧版，两款选一，放在 Clear Sight 下方。')
  dest.writestr('manifest.json',json.dumps(meta,ensure_ascii=False,indent=2))
  for name in src.namelist():
   if common in name:dest.writestr(Path(name).name,src.read(name))
  current=unpack(src,main)
  assert not current.keys()&items.keys()
  for a,records in [(main,current|items),(remote,items)]:
   patch(dest,a,[(int(k,16),int(t,16),d,g)for (k,t),(d,g)in records.items()],prefix='')
 verify(path,source,blue)
if __name__=='__main__':
 for blue in [False,True]:assemble(blue)
 if Path('work/jade.png').exists():shutil.copyfile(Path('work/jade.png'),folder/'龙玉引爆器预览.png')
