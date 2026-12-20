from build import *
from alignment import fit,boundary_report
def inventory(path):
 with zipfile.ZipFile(path) as pack:
  result={'manifest':json.loads(pack.read('manifest.json'))}
  remote='1bb8a056fc409587'
  folder='' if main+'.patch_0' in pack.namelist() else '0/'
  archives=[main,common]+([remote] if folder+remote+'.patch_0' in pack.namelist() else [])
  assert len(pack.namelist())==1+3*len(archives)
  for ar in archives:
   prefix=folder+ar+'.patch_0'
   d=pack.read(prefix);g=pack.read(prefix+'.gpu_resources')
   assert not pack.read(prefix+'.stream')
   entries=parts(d,g)
   if ar==main:result['idle_alignment_upper_bound_mm']=fit(entries)
   assert len(entries)==len(rows(d))
   ids={int(k,16):int(t,16) for k,t in entries}
   report={}
   for r in rows(d):
    assert r[2]+r[7]<=len(d) and r[4]+r[9]<=len(g)
    assert r[4]%64==0
    key='%016x'%r[0]
    data,gpu=entries[key,'%016x'%r[1]]
    kind=next(name for name,v in types.items() if v==r[1])
    item=dict(kind=kind,bytes=len(data),gpu=len(gpu))
    if kind=='unit':
     streams=offsets(data,92)
     for p in streams:
      o,s,i,l=u(data,p+416,4)
      assert s==np.prod(u(data,p+352,2)) and o+s<=len(gpu) and i+l<=len(gpu)
     for m in offsets(data,100):
      p=streams[u(data,m+60)[0]]
      for j in range(u(data,m+120)[0]):
       _,vo,vc,io,ic,_=u(data,m+u(data,m+124)[0]+j*24,6)
       assert vo+vc<=u(data,p+352)[0] and io+ic<=u(data,p+392)[0]
       assert np.frombuffer(gpu,'<u2',ic,u(data,p+424)[0]+2*io).max()<vc
     slots,n=(8804,3) if key.startswith('9d8e') else (1384,1) if key.startswith('7bf3') else (13632,1) if key.startswith('d163') else (1376,1)
     for mat in struct.unpack_from('<%dQ'%n,data,slots):assert ids[mat]==types['material']
    if kind=='material':
     n=u(data,64)[0]
     for texid in struct.unpack_from('<%dQ'%n,data,136+4*n):assert ids[texid]==types['texture']
    if kind=='particles':
     arr=systems(data)
     item['systems']=len(arr)
     start=6 if key.startswith('4960') else (0 if len(arr[0])==1568 else 20)
     item['boundary']=boundary_report(arr[6:22] if start==6 else arr[-16:],entries)
     for index,sy in enumerate(arr[start:],start):
      assert u(sy,500)[0]==index
      p=u(sy,252)[0];uid,slot,mid=struct.unpack_from('<QQQ',sy,p+4)
      assert slot==0x21189d2b and ids[uid]==types['unit'] and ids[mid]==types['material']
    if kind=='texture':
     h,w=u(data,204,2)
     assert sum(max(1,(h>>i)//4)*max(1,(w>>i)//4)*16 for i in range(u(data,220)[0]))==len(gpu)
    report[key]=item
   result[ar]=report
 result['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
 return result
if __name__=='__main__':
 for folder in ('V2','V3'):
  for p in Path('dist',folder).glob('*.zip'):
   r=inventory(p);Path('work',p.stem+'.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),encoding='utf8')
   print(r['sha256'],p.stat().st_size)
