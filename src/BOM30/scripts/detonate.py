"""V5. A mesh-only replacement for the complete Stoneburner explosion event."""
from sapphire import *
import release_sound as sound
from pathlib import Path
outdir=Path('dist/V5')
burstkey=('381d367a84e8e24c','a8193123526fad64')
def asset(key,kind):return ('%016x'%key,'%016x'%types[kind])
def handles(s):return struct.unpack_from('<QQQ',s,u(s,252)[0]+4)
def crown(blue):
 # Broad continuous foot, broken flame tips. Height and phase are periodic at the seam.
 s=np.linspace(0,1,24)[:,None];t=np.linspace(0,1,225)[None,:]
 pieces=[]
 for layer in [0,1]:
  q=t*pi*2+layer*.33
  ridge=(.50+.2*np.sin(q*13)+.12*np.sin(21*q+4)+.11*np.sin(37*q)+.07*np.cos(77*q))
  a=q+s**2*(.135 if blue else -.052)+.008*s*np.sin(33*q)
  r=(39.9-7.1*layer)-(4+3*layer)*s+(3*ridge-1)*s**2
  z=-1.15+s*(6+ridge*(17 if blue else 25))*(1-.22*layer)
  pieces.append(surface((r*np.cos(a),r*np.sin(a),z),
            (t*(15+layer*6)+.11*np.sin(q*7)*s,.012+.96*s),both=True))
 return join(pieces)
def spokes(blue):
 # Foreshortened streaks viewed along any azimuth, centred on the impact.
 rng=np.random.default_rng(1104 if blue else 6050)
 parts=[]
 for j in range(84):
  t=np.linspace(0,1,14)[None,:];s=np.array([[-1.],[1.]])
  q=j*2*pi/84+rng.uniform(-.09,.09)
  a=q+(.08*t*t if blue else .015*rng.normal(size=t.shape))
  r=1+t*rng.uniform(13,40)
  h=rng.uniform(2,19 if blue else 30)
  z=1+t*h*(1.2-t*.52) if blue else 2+t**1.85*h
  w=s*(.055+np.sin(t*pi)**.8*rng.uniform(.18,.86))
  # Two ribbons per ray, one visible from above and one at eye height.
  for v in [0,1]:
   uv=(.22+.61*t,.5+.066*s) if blue else (t,.5+.41*s)
   parts.append(surface((r*np.cos(a)-v*w*sin(q),r*np.sin(a)+v*w*cos(q),z+w*(1-v)),uv,both=True))
 return join(parts)
def forks():
 rng=np.random.default_rng(5067);parts=[]
 for j in range(14):
  a=j*2*pi/14
  t=np.linspace(0,1,41);radial=np.array([cos(a),sin(a),0]);side=np.array([-sin(a),cos(a),0])
  r=rng.uniform(11,38);k=np.sin(pi*t)
  v=(r*t**1.22)[:,None]*radial+np.outer(k*(2.4*np.sin(16*t+j)+rng.normal(0,.87,len(t))),side)
  v[:,2]=32*(1-t)**1.55+k*rng.uniform(2,6)*np.sin(11*t)+rng.normal(0,.54,len(t))*k
  parts.append(streak(v,1.05))
  for i in [9,17,26]:
   s=np.linspace(0,1,14)
   d=radial*rng.uniform(3,10)+side*rng.uniform(-9,9)+[0,0,-min(v[i,2],9)]
   branch=v[i]+s[:,None]*d+np.sin(pi*s)[:,None]*rng.normal(0,.49,(14,3))
   parts.append(streak(branch,.51))
 return join(parts)
def ejecta():
 rng=np.random.default_rng(10411);parts=[]
 for j in range(118):
  a=rng.uniform(0,2*pi)
  r=rng.uniform(5,38);h=rng.uniform(.8,16)*(1.2-r/70)
  s=np.linspace(0,1,7)[:,None];q=np.array([[-1.,1.]])
  w=rng.uniform(.036,.23)*(1-.81*s)*q
  rr=r-rng.uniform(.65,3.3)*(1-s);z=h-rng.uniform(.24,1.9)*(1-s)
  parts.append(surface((rr*cos(a)-w*sin(a),rr*sin(a)+w*cos(a),z),
      (rng.random()+q*.016,.633-.11*s),both=True))
 return join(parts)
def revise(entries,blue):
 old=systems(entries[burstkey][0])
 prev=old[20:-16]
 assert len(prev)==(10 if blue else 8)
 fresh=[];names=[]
 def add(name,kind,data):
  id=int.from_bytes(hashlib.sha256(('ElderNova/v5/'+str(blue)+'/'+kind+'/'+name).encode()).digest()[:8],'little')
  assert asset(id,kind) not in entries
  entries[asset(id,kind)]=data
  return id
 def layer(name,index,mesh,life,scale,alpha,z=0,custom=None):
  uid,slot,mid=handles(prev[index])
  if custom:
   tex=struct.unpack_from('<Q',entries[asset(mid,'material')][0],140)[0]
   mid=add(name,'material',(glowmat(tex,*custom),b''))
  if mesh is not None:uid=add(name,'unit',skyunit(mesh,mid))
  fresh.append(emitter(uid,mid,(0,0,z),life,scale,alpha))
  names.append(name)
 def keep(name,k):
  fresh.append(prev[k]);names.append(name)
 if blue:
  # The falling star reaches the surface at .78s. A tight blue-white flash
  # precedes the wall of rolling cobalt fire. Magenta fragments linger outside.
  layer('starburst',5,impact(),2.36,[(0,.016),(.31,.02),(.33,.43),(.38,1.92),(.48,2.28),(1,1.31)],
    [(0,.01),(.31,.04),(.331,1),(.434,.97),(.62,.33),(1,0)],1.37)
  keep('fall',3)
  layer('cobalt',6,crown(True),3.25,[(0,.01),(.233,.01),(.27,.26),(.335,.72),(.412,1),(1,1)],
    [(0,.01),(.232,.025),(.26,1),(.42,.91),(.67,.39),(1,0)])
  layer('diffraction',5,spokes(True),1.83,[(0,.01),(.42,.015),(.46,.65),(.535,1),(1,1.13)],
    [(0,.01),(.422,.01),(.44,1),(.53,.95),(.71,.18),(1,0)])
  layer('plasma',7,join([ring(4,36,.4,1.1,11),ring(32,40,1.1,.45,18)]),2.21,
    [(0,.01),(.345,.02),(.42,.65),(.56,1),(1,1)],[(0,.01),(.345,.02),(.38,.95),(.55,.72),(1,0)])
  layer('pink',9,ejecta(),3.8,[(0,.012),(.2,.02),(.33,.58),(.69,1),(1,1.04)],
    [(0,.01),(.20,.01),(.26,1),(.65,.91),(1,0)],custom=(5.9,(-.17,0),(1,.66,.89)))
  for k,name in [(4,'thread'),(7,'vault'),(2,'breath'),(8,'ground'),(9,'embers')]:keep(name,k)
 else:
  # Escaton breaks from the jaws toward the player, followed by two fronts.
  layer('judgment',3,star(27),2.22,[(0,.18),(.067,.73),(.18,1.28),(.39,.91),(.59,1.15),(1,.21)],
    [(0,.65),(.058,1),(.26,.93),(.42,.49),(.54,.78),(1,0)],6.8,
    (7.5,(0,0),(1,.89,.8)))
  layer('forks',6,forks(),1.75,None,[(0,1),(.14,.89),(.22,.08),(.25,1),(.38,.21),(.47,.9),(.64,.24),(.71,.68),(1,0)],
    custom=(6.,(0,0),(.44,.64,1)))
  # Pick up the same point as the armed halo, then expand across the wings.
  layer('release',3,star(16),1.25,[(0,.225),(.1,.59),(.24,1),(.63,1.15),(1,.7)],
    [(0,.93),(.19,1),(.34,.76),(.48,.46),(.54,.66),(1,0)],31.5,
    (6.2,(0,0),(.81,.86,1)))
  layer('inferno',5,crown(False),3.3,[(0,.072),(.099,.51),(.248,1),(.63,1),(1,1)],
    [(0,.56),(.096,1),(.29,.95),(.49,.74),(.8,.28),(1,0)],custom=(4.2,(-.39,0),(1,.57,.41)))
  layer('frost',4,join([ring(31,40,-1.5,9.5,19,rough=2.8),ring(23,39,1.8,.38,17)]),3.21,
    [(0,.011),(.116,.045),(.23,.65),(.36,1),(1,1)],[(0,.02),(.117,.12),(.19,1),(.39,.88),(.65,.37),(1,0)],
    custom=(3.85,(.23,-.13),(.39,.7,1)))
  layer('rays',6,spokes(False),1.72,[(0,.05),(.16,.68),(.34,.94),(.76,1),(1,1.05)],
    [(0,.53),(.095,1),(.24,.97),(.51,.41),(.60,.68),(1,0)])
  for k,name in [(2,'pillar'),(4,'vault'),(6,'eruption'),(7,'ground')]:keep(name,k)
 keep('body',0);keep('wings',1)
 fresh.extend(old[-16:])
 assert len(fresh)<=32
 head=bytearray(entries[burstkey][0][:80]);put(head,24,'I',len(fresh))
 for i,s in enumerate(fresh):
  b=bytearray(s);assert len(b)==1568
  put(b,500,'I',i)
  head.extend(b)
 entries[burstkey]=(bytes(head),b'')
 # Drop only obsolete mesh/material records from V4.
 refs=[handles(s)for s in systems(get(entries,'4960')[0])[6:]+fresh]
 for k in prev:
  uid,slot,mid=handles(k)
  if not any(r[0]==uid for r in refs):entries.pop(asset(uid,'unit'),None)
  if not any(r[2]==mid for r in refs):entries.pop(asset(mid,'material'),None)
 return names
def unpack(pack,ar):
 n=ar+'.patch_0'
 if n not in pack.namelist():n='0/'+n
 return parts(pack.read(n),pack.read(n+'.gpu_resources'))
def check(path,base,blue,bank,log,names):
 report=inventory(path)
 with zipfile.ZipFile(path) as packed,zipfile.ZipFile(base) as v4:
  assert packed.testzip() is None
  current=unpack(packed,main);shared=unpack(packed,common)
  old=unpack(v4,main)
  assert all(current[k]==v for k,v in shared.items())
  assert sound.KEY not in shared and current[sound.KEY]==(bank,b'')
  assert all(current[k]==old[k] for k in old.keys()-unpack(v4,common).keys())
  assert get(current,'4960')==get(old,'4960')
  report['min_clearance_mm']=clearance(current)
  report['sound']=log;report['layers']=names
  layers=systems(current[burstkey][0]);assert len(layers)==len(names)+16
  for s in layers:
   assert s not in systems(get(S,'381d')[0])
   assert len(s)==1568 and 0<f(s,320)[0]<=13
   assert handles(s)[2]==struct.unpack_from('<Q',current[asset(handles(s)[0],'unit')][0],1376)[0]
   for o in [0x31c,0x36c,0x3d0,0x420]:
    x=f(s,o,10);y=f(s,o+40,10)
    assert x[0]==0 and np.all(np.diff(x)>=0) and 1 in x and np.isfinite(y).all()
  assert sound.graph(bank)[sound.EVENT]==sound.graph(sound.D)[sound.EVENT]
  # Check all media extracted back from the completed archive, with an external decoder.
  dest=Path('work/audio')/('verify104' if blue else 'verify050')
  dest.mkdir(exist_ok=True)
  import subprocess,wave
  for i,(eid,w) in enumerate(sound.media(current[sound.KEY][0])):
   if w==sound.media(sound.D)[i][1]:continue
   pathwem=dest/('%02d.wem'%i);pathwem.write_bytes(w)
   out=pathwem.with_suffix('.wav')
   subprocess.run(['tools/vgmstream/vgmstream-cli.exe','-i','-o',str(out),str(pathwem)],check=True,stdout=subprocess.DEVNULL)
   with wave.open(str(out),'rb') as wav:
    assert wav.getframerate()==48000 and wav.getnframes()==u(w,44)[0]
    assert np.abs(np.frombuffer(wav.readframes(wav.getnframes()),'<i2')).max()>1000
 Path('work',path.stem+'.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(path.stat().st_size,len(layers),report[main][burstkey[0]]['boundary'],report['sha256'])
def build_v5(blue):
 outdir.mkdir(parents=True,exist_ok=True)
 dr='em104' if blue else 'em050'
 base=next(Path('dist/V4').glob('*冥赤龙*.zip'if blue else '*煌黑龙*.zip'))
 title='BOM30 石焚器｜'+('冥赤龙·赤帝苍星'if blue else '煌黑龙·终结审判')+' V5'
 path=outdir/(title+'.zip')
 bank,log=sound.build_bank(dr)
 with zipfile.ZipFile(base) as orig,zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as out:
  meta=json.loads(orig.read('manifest.json'))
  meta.update(Name=title,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/5/'+dr)),
   Description=('苍星下坠，触地后展开蓝白星芒、钴蓝焰墙和粉色余烬。' if blue else '落雷贯穿中心，火浪和冰蓝冲击波依次扩散。')+
    '采用 MHW 技能音轨，替换石焚器原版主爆炸。保留 40 米边界。请单独启用，并排在其他爆炸特效包下方。')
  out.writestr('manifest.json',json.dumps(meta,ensure_ascii=False,indent=2))
  for ar in [main,common]:
   items=unpack(orig,ar)
   names=revise(items,blue)
   if ar==main:items[sound.KEY]=(bank,b'')
   patch(out,ar,[(int(k,16),int(t,16),d,g)for (k,t),(d,g) in items.items()])
 check(path,base,blue,bank,log,names)
if __name__=='__main__':
 for blue in [False,True]:build_v5(blue)
