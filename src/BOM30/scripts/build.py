from nova import *
import uuid,hashlib,sys
from collections import OrderedDict
types=dict(animation=0x931e336d7646cc26,particles=0xa8193123526fad64,material=0xeac0b497876adedf,texture=0xcd4238c6a0c69e32,unit=0xe0a48d0be9a7453f)
types['wwise_bank']=0x535a7bd3e650d799
common='9ba626afa44a3aa3'
def patch(out,archive,records,*,prefix='0/'):
 old=z.read('0/'+archive+'.patch_0')
 stock=Path('stock/'+archive)
 offsets={(r[0],r[1]):r[5:7] for r in rows(old)+(rows(stock.read_bytes()) if stock.exists() else [])}
 groups={t:[r for r in records if r[1]==t] for t in types.values()}
 groups={k:v for k,v in groups.items() if v}
 header=bytearray(old[:72]);put(header,4,'II',len(groups),len(records))
 for t,items in groups.items():header.extend(struct.pack('<3Q2I',0,t,len(items),16,64))
 base=len(header)+80*len(records)
 toc=bytearray();gpu=bytearray()
 n=0
 for group in groups.values():
  for id,t,d,g in group:
   n+=1
   gpu.extend(bytes(-len(gpu)%64))
   header.extend(struct.pack('<7Q6I',id,t,base+len(toc),0,len(gpu),*offsets.get((id,t),(0,0)),len(d),0,len(g),16,64,n))
   toc.extend(d);gpu.extend(g)
 assert len(header)==base
 name=prefix+archive+'.patch_0'
 out.writestr(name,header+toc)
 out.writestr(name+'.gpu_resources',gpu)
 out.writestr(name+'.stream',b'')
def make(id,prepare):
 safi=id=='em104'
 title='冥赤龙·赤帝苍星' if safi else '煌黑龙·终结审判'
 title='BOM30 石焚器｜'+title+' V2'
 shared=[];private=[]
 def add(name,typ,d,g=b'',local=False,stock=None):
  key=int.from_bytes(hashlib.sha256(('ElderNova/v2/'+id+'/'+typ+'/'+name).encode()).digest()[:8],'little')
  if stock:key=next(int(k,16) for k,t in S if k.startswith(stock) and int(t,16)==types[typ])
  (private if local else shared).append((key,types[typ],d,g))
  return key
 def tex(name,img,linear=False,local=False):
  d,g=texture(img,linear)
  fn=id+'_'+name+('_L' if linear else '_S')+'.dds'
  if prepare:
   Path('work/raw',fn).write_bytes(d[192:]+g)
  else:
   bc=Path('work/bc',fn).read_bytes()
   assert u(bc,128)[0]==(98 if linear else 99) and u(bc,12,2)==img.shape[:2] and u(bc,28)==u(d,220)
   d,g=d[:192]+bc[:148],bc[148:]
  return add(name,'texture',d,g,local)
 rgb,base,emit,clip,normal=atlas(id)
 scales=tex('dragon',rgb)
 mats={'scales':add('scales','material',glowmat(scales,.49 if safi else .27,
      tint=(1.,.77,.7) if safi else (.55,.51,.77)))}
 skins=[tex(name,image,linear,True) for name,image,linear in [('normal',normal,True),('emissive',emit,False),('base',base,False),('clip',clip,True)]]
 mat=add('porcelain','material',shellmat(skins),local=True)
 for name,img in fxmaps(safi).items():
  speed={'field':(.084,0),'wake':(-.21,0),'blast':(.17,-.32)}.get(name,(0,0))
  power=dict(wake=3.15,field=1.85,core=6.5,blast=3.2,bolt=4.2)[name]
  texture_id=tex(name,img)
  mats[name]=add(name,'material',glowmat(texture_id,power,speed))
  if name=='wake':
   mats['edge']=add('edge','material',glowmat(texture_id,4.5))
 if prepare:return
 dr=pose(id)
 add('orb','unit',*weapon(pose(id,True),mat),local=True,stock='d163')
 for h in ['b8bf','6c70','421b','00ac']:add(h,'animation',animation(h),local=True,stock=h)
 units={};armed=[];blast=[]
 def register(key,mesh,material,position,life=None,*params):
  if key not in units:
   units[key]=add(key,'unit',*skyunit(mesh,mats[material]))
  (armed if life is None else blast).append(emitter(units[key],mats[material],position,life,*params))
 design(safi,dr,register)
 add('armed','particles',event(True,armed,safi),stock='4960')
 add('burst','particles',event(False,blast,safi),stock='381d')
 metadata=dict(Version=1,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/stoneburner/'+id)),Name=title,Description='白色球体与龙形内芯，启动后约 40 米高空施法姿态、半径 40 米蓄能圈，遥控引爆触发'+('苍星坠落与蓝焰冲击。' if safi else '冰火能量柱与审判冲击。')+'仅修改视觉表现。同槽位请只启用一个版本。')
 metadata['Guid']=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/v2/stoneburner/'+id))
 path=Path('dist/V2',title+'.zip')
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as out:
  out.writestr('manifest.json',json.dumps(metadata,ensure_ascii=False,indent=2))
  patch(out,main,private+shared)
  patch(out,common,shared)
 print(path,path.stat().st_size,len(private),len(shared),len(armed),len(blast),flush=True)
if __name__=='__main__':
 for p in ['work/raw','work/bc','dist/V2']:Path(p).mkdir(parents=True,exist_ok=True)
 for id in ('em050','em104'):make(id,'--prepare' in sys.argv)
