"""Retraction by translation on track 5 with the in-game bind matrices."""
from alignment import pose_matrix
from build import *
from inventory import inventory
ORIGIN=np.array([-.125,.111,-.153])
DIST=.61
def retract_clip(h):
 source=get(S,h)[0]
 result=bytearray()
 for start in (0,len(source)//2):
  b=bytearray(source[start:start+len(source)//2])
  b[118:122]=get(S,'421b')[0][118:122]
  closed=b[112:118]
  tucked=bytearray(closed)
  put(tucked,4,'H',struct.unpack_from('<H',closed,4)[0]-round(DIST*3276.7))
  if h=='6c70':
   p=224;positions=[]
   while b[p:p+2]!=b'\x03\x00':
    a,code,t=struct.unpack_from('<BBH',b,p);kind=code>>6
    assert kind
    if a>>4==5:
     if kind==3:b[p+4:p+8]=b[118:122]
     if kind==2:positions.append(p)
    p+=8 if kind==3 else 10
   assert len(positions)==1
   p=positions[0]
   b[p:p+10]=struct.pack('<BBH',80,128,985)+closed+struct.pack('<BBH',80,128,1666)+tucked
   put(b,len(b)-4,'I',len(b)-4)
  else:b[112:118]=tucked
  result+=b
 put(result,12,'I',len(result))
 return bytes(result)

def indices(d,lod):
 p=offsets(d,88)[lod]
 n,m,r,s=u(d,p,4);offset,count=u(d,p+s+4,2)
 lookup=[u(d,p+r,n)[j] for j in u(d,p+s+offset,count)]
 return lookup.index(10),lookup.index(12)

def convert_orb(data,g):
 # Use the existing V2/V3 mesh topology, material, rig and level selection.
 d=bytearray(data);p=11520
 start,size,io,ilen=u(d,p+416,4)
 assert u(d,p+356)[0]==40 and u(d,p+128,2)==(7,0)
 a=np.frombuffer(g,'u1',size,start).reshape(-1,40)
 out=np.zeros((len(a),44),'u1');out[:,:32]=a[:,:32]
 pos=np.ndarray((len(a),3),'<f4',out,4,(44,4))
 weights=np.ndarray((len(a),4),'<f2',out,32,(44,2))
 done=set()
 for m in offsets(d,100):
  lod=u(d,m+56)[0]
  if lod==0xffffffff:continue
  vo,vc=u(d,m+136,2);base,lid=indices(d,lod)
  if vo in done:continue
  done.add(vo)
  I=np.arange(vo,vo+vc)
  mask=a[I,36]==lid
  assert set(a[I,36])=={base,lid}
  uv=np.ndarray((len(a),2),'<f2',out,20,(44,2))[I]
  ribs=mask & (uv[:,1]>=.5) & (uv[:,0]>.25)
  dragon=mask & ~ribs
  assert np.count_nonzero(dragon)>5000
  # Limit only the cage cross section, so each rib fits under the opaque lip.
  J=I[ribs]
  local=pos[J]-ORIGIN
  local[:,1:]*=np.minimum(1,.426/np.maximum(1e-6,np.linalg.norm(local[:,1:],axis=1)))[:,None]
  pos[J]=ORIGIN+local
  w=np.zeros(vc)
  w[dragon]=.334/DIST
  w[ribs]=(.097-local[:,0])/DIST
  assert w.min()>=0 and w.max()<=1
  weights[I,0]=1-w;weights[I,1]=w
  out[I,40]=base;out[I,41]=lid
 assert np.allclose(weights.astype(float).sum(1),1,atol=.0005)
 put(d,p+132,'I',35) # vec4_half
 put(d,p+356,'I',44)
 stream(d,p,out.tobytes(),g[io:io+ilen],44,start)
 return bytes(d),g[:start]+out.tobytes()+g[io:io+ilen]

def patch_orb(entries):
 for k in list(entries):
  if k[0].startswith('d163') and int(k[1],16)==types['unit']:entries[k]=convert_orb(*entries[k])
  if int(k[1],16)==types['animation'] and k[0][:4] in ('6c70','421b','00ac'):entries[k]=(retract_clip(k[0][:4]),b'')

def clearance(entries):
 d,g=get(entries,'d163',13680)
 assert u(d,11520+356)[0]==44
 arm=get(entries,'6c70')[0]
 margin=1.
 for h in ('421b','00ac'):
  clip=get(entries,h)[0]
  for b in (clip[:len(clip)//2],clip[len(clip)//2:]):
   assert struct.pack('<BBH',80,128,1666)+b[112:118] in arm
   for lod in range(9):
    m=next(p for p in offsets(d,100) if u(d,p+56)[0]==lod)
    vo,vc=u(d,m+136,2)
    p=offsets(d,88)[lod];n,mat,real,_=u(d,p,4)
    def inv(bone):
     return np.frombuffer(d,'<f4',16,p+mat+64*u(d,p+real,n).index(bone)).reshape(4,4)
    transform=inv(12)@pose_matrix(b,5)@pose_matrix(b,11)@np.linalg.inv(inv(10))
    ptr=560+vo*44
    weights=np.ndarray((vc,2),'<f2',g,ptr+32,(44,2)).astype(float)
    bones=np.ndarray((vc,2),'u1',g,ptr+40,(44,1))
    assert (bones==indices(d,lod)).all()
    moving=weights[:,1]>0
    v=np.ndarray((vc,3),'<f4',g,ptr+4,(44,4))[moving]
    t=weights[moving]
    final=t[:,0:1]*v+t[:,1:2]*(v@transform[:3,:3]+transform[3,:3])-ORIGIN
    margin=min(margin,final[:,0].min()-.053*1.22,.383*1.22-np.linalg.norm(final,axis=1).max())
 assert margin>.010,margin
 return round(float(margin*1000),2)

outdir=Path('dist/V4')
def assemble(safi,revise=None):
 outdir.mkdir(exist_ok=True)
 base=next(Path('dist/V2' if safi else 'dist/V3').glob('*冥赤龙*.zip' if safi else '*煌黑龙*.zip'))
 title='BOM30 石焚器｜'+('冥赤龙·赤帝苍星 V4' if safi else '煌黑龙·终结审判 V3.1 雷界')
 target=outdir/(title+'.zip')
 with zipfile.ZipFile(base) as src,zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as dest:
  meta=json.loads(src.read('manifest.json'))
  meta.update(Name=title,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/retract/'+title)),
   Description=('深蓝吐息、苍星下坠与白色星爆，半径 40 米以低伏焰锋和余烬表示。' if safi else '沿用 V3 的雷界和终结审判。')+'球内小龙随启动动作收入底座。与其他石焚器模组互斥。')
  dest.writestr('manifest.json',json.dumps(meta,ensure_ascii=False,indent=2))
  for archive in [main,common]:
   name='0/'+archive+'.patch_0'
   items=parts(src.read(name),src.read(name+'.gpu_resources'))
   if archive==main:patch_orb(items)
   if revise:revise(items)
   patch(dest,archive,[(int(k,16),int(t,16),d,g) for (k,t),(d,g) in items.items()])
 report=inventory(target)
 with zipfile.ZipFile(target) as packed,zipfile.ZipFile(base) as original:
  name='0/'+main+'.patch_0'
  current=parts(packed.read(name),packed.read(name+'.gpu_resources'))
  report['min_clearance_mm']=clearance(current)
  if not safi:
   old=parts(original.read(name),original.read(name+'.gpu_resources'))
   assert old.keys()==current.keys() and {k[0][:4] for k in old if old[k]!=current[k]}=={'d163','6c70','421b','00ac'}
   assert all(packed.read(n)==original.read(n) for n in packed.namelist() if n.startswith('0/'+common))
 Path('work',title+'.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print(target.stat().st_size,report['min_clearance_mm'],report['sha256'])
if __name__=='__main__':assemble(False)
