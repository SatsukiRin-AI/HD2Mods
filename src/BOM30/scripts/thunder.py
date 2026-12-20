"""Alatreon V3. Mesh ribbons driven by one scrolling HD2 colour/opacity lookup.
The MHW effect tracks are a design reference. No MT Framework data is executed.
"""
from nova import *
from build import types,patch,main,common
import hashlib,uuid,sys

root=Path('src/thunder')
def lookup():
 # U is time over a single period. Each lane in V is a cross section.
 # Separate the continuous tracers from the strike, return stroke, fork and impact.
 d=(root/'cm_elec_900.uvs').read_bytes()
 assert d[:4]==b'UVS\0' and b'cm_elec_901_BM' in d
 assert b'LIGHTNING_main' in (root/'em050_041.efx').read_bytes()
 nframes=sum(u(d,0x38+j*64)[0] for j in range(4))
 w,h=1024,128
 t=(np.arange(w)[None,:]+.5)/w
 y=(np.arange(h)[:,None]+.5)/h*2-1
 def pulse(t0,rise,fall):
  dt=(t-t0+.5)%1-.5
  return np.exp(-np.abs(dt)/np.where(dt<0,rise,fall))
 def sq(a):return np.exp(-a*a)
 # White core, violet secondary corona, blue ionisation tails.
 lanes=[]
 for lane in range(8):
  charge=pulse(.30,.068,.018)
  hit=pulse(.32,.004,.032)
  echo=pulse(.382,.008,.028)
  tremor=.83+.10*np.cos(2*pi*t*7)+.07*np.cos(2*pi*t*max(9,nframes//3))
  if lane==0: # main ground filament
   power=.69+.28*np.cos(2*pi*t*2.0)**8+.27*hit
   drift=.095*np.sin(2*pi*t*5)+.037*np.cos(2*pi*t*21)
  elif lane==1: # second streamer
   power=.26+.55*pulse(.68,.08,.05)+.45*echo+.3*hit
   drift=.24*np.sin(2*pi*t*3)+.06*np.sin(2*pi*t*15)
  elif lane==2: # leader descending
   power=.035+.23*charge+1.23*hit+.84*echo
   drift=.04*np.sin(2*pi*t*9)
  elif lane==3: # forks
   power=.018+.13*charge+.99*hit+.28*echo+.32*pulse(.56,.008,.024)
   drift=.10*np.sin(2*pi*t*11)
  elif lane==4: # fanning ground discharge
   power=.16+.35*charge+.7*hit+.6*echo
   drift=.07*np.sin(2*pi*t*6)
  elif lane==5: # scattered charge above rock faces
   power=.09+.58*pulse(.18,.033,.04)+.40*hit+.22*echo
   drift=.095*np.sin(2*pi*t*4)
  elif lane==6: # impact bloom
   power=.028+.26*charge+.85*hit+.32*echo
   drift=0
  else: # offbeat return current
   power=.025+.60*echo+.45*pulse(.89,.01,.035)
   drift=.02*np.sin(2*pi*t*23)
  z=y-drift
  core=sq(z/(.095 if lane!=6 else .19))
  glow=sq(z/.34)
  violet=np.array([89,49,241]) if lane in (1,3,5,7) else np.array([71,59,242])
  c=violet+(np.array([80,190,255])-violet)*glow[...,None]+np.array([179,78,12])*core[...,None]
  a=(.75*core+.36*glow+.13*sq(z/.60))*power*tremor
  if lane==6:a=(core+.33*sq(y/.54))*power
  lanes.append(rgba(c,255*a*np.clip((1-abs(y))*8,0,1)))
 return np.concatenate(lanes)

raw=Path('work/raw/em050_thunder_S.dds')
bc=Path('work/bc/em050_thunder_S.dds')
if __name__=='__main__' and '--prepare' in sys.argv:
 header,data=texture(lookup())
 raw.write_bytes(header[192:]+data)
 print(raw,raw.stat().st_size)
 sys.exit(0)

def sector(i):
 rng=np.random.default_rng(50040+i)
 center=(i+.5)*pi/8
 radial=np.array([cos(center),sin(center),0.])
 tangent=np.array([-sin(center),cos(center),0.])
 up=np.array([0.,0.,1.]);origin=40*radial
 parts=[]
 def point(s,z,r=40):
  a=(np.asarray(s)-.5)*pi/8
  return ((r*np.cos(a)-40)[...,None]*radial+(r*np.sin(a))[...,None]*tangent+np.asarray(z)[...,None]*up)
 def ribbon(path,side,width,phase,lane,reverse=False):
  # Double winding to keep arcs visible from both sides. Each strand tapers.
  side=np.asarray(side)
  offset=np.asarray(width)[...,None]*side
  p=np.stack([path-offset,path+offset])
  v=(lane+np.array([[.032],[.968]]))/8.
  parts.append(surface(tuple(p.transpose(2,0,1)),(phase,v),both=True))
 def fork(path,width,lane,phase,delta=.006,axis=tangent,cross=False):
  t=np.linspace(0,1,len(path))
  w=width*(1-t**1.5*.90)
  ribbon(path,axis,w,phase+delta*t,lane)
  if cross:ribbon(path,radial,w*.72,phase+delta*t,lane)
 def broken(start,end,n=17,scale=.14):
  p=np.linspace(start,end,n)
  # Recursive midpoint displacement, with the end points kept welded.
  step=n-1
  while step>1:
   for j in range(0,n-1,step):
    p[j+step//2]=(p[j]+p[j+step])/2+rng.normal(size=3)*np.linalg.norm(p[j+step]-p[j])*scale
   step//=2
  return p
 # 16 independent, continuous 22.5 degree arc meshes at radius 40.
 # The first 50 outer vertices are also the reference edge for the inventory.
 t=np.linspace(0,1,25)
 h=.69+np.sin(pi*t)*rng.uniform(-.31,.36,len(t))
 phase0=(i+t)*.25
 ribbon(point(t,h),up,.51,phase0,0)
 # A second, horizontal ribbon stays legible when the diver looks down.
 side=np.cos((t-.5)*pi/8)[:,None]*radial+np.sin((t-.5)*pi/8)[:,None]*tangent
 ribbon(point(t,.16),side,.39,phase0,0)
 for j,(z,amp,width,lane) in enumerate([(1.84,.98,.35,1),(3.85,1.57,.36,5),(-1.8,1.1,.40,1),(-4.9,1.0,.40,5)]):
  s=np.linspace(0,1,49)
  # Sparse secondary arcs bend around the perimeter rather than stacking straight bands.
  b=(i+s)*pi/8
  zline=z+amp*(.57*np.sin((13+j*3)*b+j)+.19*np.sin(52*b)+np.sin(pi*s)*rng.uniform(-.37,.37,len(s)))
  line=point(s,zline)
  ribbon(line,up,width,(i+s)*.375+j*.132,lane)
  if j==0:
   for k in (8,22,39):
    end=point(s[k]+rng.uniform(-.13,.13),.63)
    fork(broken(line[k],end,9),.21,1,i*.25+s[k]*.25,axis=tangent)
 # Ground contact points. Leader and fork paths share the same impact phase.
 strike=.5+rng.uniform(-.205,.205)
 foot=point(strike,.13)
 phase=(.32-(i*3%16)/16)%1
 height=rng.uniform(11,17) if i%3 else rng.uniform(19,24)
 head=point(strike+rng.uniform(-.14,.14),height,rng.uniform(34,40))
 path=broken(foot,head,65,.094)
 s=np.linspace(0,1,65)
 w=(.72+.13*np.cos(16*s))*(1-.88*s**3)
 # At the upper end the leader reaches peak intensity first.
 ribbon(path,tangent,w,phase+s*.026,2)
 ribbon(path,radial,w*.79,phase+s*.026,2)
 for j in [7,15,27,34,44,54]:
  end=path[j]+tangent*rng.choice([-1,1])*rng.uniform(1.4,3.8)+radial*rng.uniform(-1.1,1.1)-up*rng.uniform(1.7,4.7)
  twig=broken(path[j],end,17,.124)
  fork(twig,.32,3,phase+s[j]*.026,-.01,cross=True)
  tip=twig[8]+tangent*rng.uniform(-1.8,1.8)-up*1.4
  fork(broken(twig[8],tip,9),.17,7,phase+s[j]*.026,.005)
 # Discharge below nominal ground level and at the feet of the strikes.
 fork(broken(foot,foot-6.4*up,17,.06),.69,2,phase,-.015,cross=True)
 for j in range(7):
  a=(j+rng.random())*2*pi/7
  direction=radial*cos(a)+tangent*sin(a)
  end=foot+direction*rng.uniform(1.35,4.1)
  path=broken(foot,end,17,.11);path[:,2]=np.clip(path[:,2],.04,.55)
  fork(path,.29,4,phase,-.035,axis=np.cross(direction,up))
  fork(path,.25,4,phase,-.035,axis=up)
 for j in range(6):
  end=foot+tangent*rng.uniform(-1.9,1.9)+radial*rng.uniform(-1,1)+up*rng.uniform(.7,2.9)
  fork(broken(foot,end,9,.12),.17,7,phase,-.04)
 # Soft contact bloom and a narrow horizontal flash.
 t=np.linspace(-1,1,15)
 for axis in [tangent,radial]:
  ribbon(foot+t[:,None]*axis*1.94+up*.2,up,1.42*(1-t*t)+.004,phase+0*t,6)
  ribbon(foot+t[:,None]*axis*3.47+up*.25,up,.26*(1-t*t)+.005,phase+0*t,2)
 mesh=join(parts)
 assert np.isfinite(mesh[0]).all() and np.isfinite(mesh[1]).all()
 return mesh,tuple(origin)

def build_thunder():
 base=next(Path('dist/V2').glob('*煌黑龙*V2.zip'))
 title='BOM30 石焚器｜煌黑龙·终结审判 V3 雷界'
 destination=Path('dist/V3',title+'.zip')
 def key(name):return int.from_bytes(hashlib.sha256(('ElderNova/v3/em050/'+name).encode()).digest()[:8],'little')
 def handle(id,typ):return ('%016x'%id,'%016x'%types[typ])
 texid=key('discharge')
 d=bc.read_bytes()
 assert u(d,128)[0]==99 and u(d,12,2)==(1024,1024)
 prefix=get(R,'4c65')[0][:192]
 thunder_tex=(prefix+d[:148],d[148:])
 segments=[sector(i) for i in range(16)]
 with zipfile.ZipFile(base) as src, zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as out:
  meta=json.loads(src.read('manifest.json'))
  meta.update(Name=title,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ElderNova/v3/stoneburner/em050/thunder')),
              Description='启动后在半径 40 米处形成蓝紫色分叉雷弧和错时落雷。保留 V2 的煌黑龙、球体和终结审判，仅改变视觉。请单独启用。')
  out.writestr('manifest.json',json.dumps(meta,ensure_ascii=False,indent=2))
  for archive in [main,common]:
   file='0/'+archive+'.patch_0'
   assets=parts(src.read(file),src.read(file+'.gpu_resources'))
   armed=systems(get(assets,'4960')[0])
   burst=systems(get(assets,'381d')[0])
   assets[handle(texid,'texture')]=thunder_tex
   for i,(mesh,origin) in enumerate(segments):
    a,b=armed[6+i],burst[-16+i]
    refs=lambda sy:struct.unpack_from('<QQQ',sy,u(sy,252)[0]+4)
    unit,slot,mat=refs(a)
    assert refs(b)==refs(a) and slot==0x21189d2b and np.allclose(f(a,168,3),origin,atol=.0001)
    assets[handle(unit,'unit')]=skyunit(mesh,mat)
    assets[handle(mat,'material')]=(glowmat(texid,5.6,(.293,0)),b'')
   patch(out,archive,[(int(k,16),int(t,16),d,g)for (k,t),(d,g)in assets.items()])
 print(destination,destination.stat().st_size)
if __name__=='__main__':build_thunder()
