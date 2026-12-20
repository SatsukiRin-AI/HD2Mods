"""Faceted trigger jewels and dragon-scale fittings for the two Stoneburner remotes.
All design coordinates are in millimetres in the trigger's local frame."""
from handle_info import Q,remote,lookup,seg
from build import *
from math import tau
from pathlib import Path
BODY,PLATE,TRIM,TALON,GEM,LINE,INLAY,BEVEL,EYE,ROSE,WRAP,PEARL=range(12)
def palette(blue):
 # Gem UVs use a seam-periodic equirectangular map. Metal and shell use separate insets.
 y,x=np.mgrid[:256,:256].astype('f4')/255
 p,q=(x-.5)*2,(y-.5)*2
 rng=np.random.default_rng(819 if blue else 27)
 def sat(v):return np.clip(v,0,1)
 def blend(a,b,z):return np.asarray(a)+(np.asarray(b)-np.asarray(a))*sat(z)[...,None]
 def gauss(z):return np.exp(-z*z)
 al=np.zeros((1024,1024,4),'u1');em=al.copy();nor=al.copy()
 def putmap(i,col,metal,rough,emit=(0,0,0),height=0,amount=0):
  ix=np.s_[i//4*256:i//4*256+256,i%4*256:i%4*256+256]
  al[ix]=rgba(col,x*0+metal)
  em[ix]=rgba(emit,x*0+amount)
  h=x*0+height
  dv,du=np.gradient(h)
  nor[ix]=rgba(np.stack((128-258*du,128-258*dv,232+22*sat(h)),axis=2),x*0+rough)
 n=rng.normal(size=x.shape)
 polish=.5+.27*np.sin(39*p+q*3)+.18*np.sin(123*p+q*5)+.08*n
 edge=gauss((abs(p)-.82)*15)
 pulse=[49,160,255] if blue else [117,85,255]
 base=[78,11,22]if blue else [26,17,44]
 hi=[205,43,40]if blue else [101,69,138]
 metal=[243,179,91] if blue else [173,205,236]
 dark=[30,23,38] if blue else [14,16,27]
 putmap(BODY,blend(dark,base,.45+.25*polish),90,132,height=.12*polish)
 lamina=.16+.55*(1-abs(q))+.11*polish+.19*edge+.18*y
 putmap(PLATE,blend(base,hi,lamina),94,96,height=lamina)
 putmap(TRIM,blend(np.array(metal)*.59,metal,.29+.62*polish+edge),204,78,height=.11*polish)
 putmap(TALON,blend([34,19,30] if blue else [21,17,43],metal,y**2.55+.095*polish+.12*edge),129,81,height=.35*polish)
 # Polar vortices, prismatic inclusions and electrically fractured veins.
 a=tau*x; v=np.sin(y*pi)
 noise=(np.sin(13*a+21*y)+.6*np.cos(29*a-58*y)+.4*np.sin(46*a+43*y)+.18*np.sin(93*a+147*y))*v
 if blue:
  clouds=.5+.31*np.cos(3*a+q*3+.47*noise)*v+.11*noise
  azure=blend([9,12,97],[30,130,255],clouds)
  lat=q-.17
  meridian=np.sin(2*(a+.2))
  glare=gauss(5*lat)*gauss(2.4*meridian)*v
  stars=gauss(39*lat)*gauss(1.12*meridian)+gauss(17*meridian)*gauss(2.6*lat)
  motes=gauss(14*(noise-1.66))*gauss(3*np.sin(9*a+6*y))
  gem=blend(azure,[247,106,210],motes)
  gem=blend(gem,[224,253,255],glare*1.5+stars*1.28+gauss((q-.34*np.sin(4*a+q*2)-noise*.05)*54)*.31)
  strength=124+58*sat(glare+stars)
 else:
  mix=.5+.48*np.cos(2*a+2*q+.55*noise)
  gem=blend([35,121,231],[224,40,45],mix)
  gem=blend(gem,[56,23,125],.63*gauss((mix-.5)*5)+.24*(1-v))
  lines=np.minimum(abs(np.sin(4*a+q*4+.22*noise)),abs(np.sin(3*a-5*q+.28*noise)))
  vein=gauss(lines*22)*v
  gem=blend(gem,[207,243,255],vein+.41*gauss(lines*5)*v)
  strength=112+44*vein
 putmap(GEM,gem*.86,67,39,gem,.06*noise,strength)
 putmap(LINE,pulse,30,69,np.array(pulse)*.95,amount=143)
 putmap(INLAY,blend([17,19,39],pulse,.22+.36*gauss(q*2)),76,92,np.array(pulse)*.42,amount=108)
 putmap(BEVEL,blend(dark,hi,.1+.25*polish),195,94)
 putmap(EYE,[255,185,75] if blue else [245,92,38],36,65,[255,117,31],amount=131)
 putmap(ROSE,[246,72,141] if blue else [109,186,253],50,86,[232,62,129] if blue else [92,190,255],amount=128)
 grooves=.53+.24*np.cos((12*q+3*p)*pi)+.12*n
 putmap(WRAP,blend([9,9,17],base,.21+.63*grooves),27,162,height=.26*grooves)
 putmap(PEARL,[191,219,248],85,52,[155,215,249],amount=146)
 return dict(base=al,emit=em,normal=nor,clip=np.full((16,16,4),255,'u1'))
def tag(blue):return 'safi' if blue else 'ala'
def prepare():
 for blue in (False,True):
  for name,img in palette(blue).items():
   linear=name in ('normal','clip')
   d,g=texture(img,linear)
   file='jade_'+tag(blue)+'_'+name+('_L' if linear else '_S')+'.dds'
   Path('work/raw',file).write_bytes(d[192:]+g)
if __name__=='__main__' and '--prepare' in sys.argv:prepare();sys.exit()
def norm(v):
 return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
class Forge:
 def __init__(self,detail):
  self.parts=[];self.level=detail
 def add(self,tile,mesh,bone=18,flat=False):
  v,uv,ix=mesh
  if flat:
   v,uv=v[ix.ravel()],uv[ix.ravel()]
   ix=np.arange(len(v)).reshape(-1,3)
  uv=((.06+.88*uv)+[tile%4,tile//4])*.25
  self.parts.append(((v,uv,ix),bone,tile))
 def tube(self,tile,route,r,n=10,bone=18,axis=(1,0,0),flat=False):
  # Parallel sections with indexed bevels. Close the ends independently.
  p=np.asarray(route,float)
  rad=np.asarray(r,float)
  if rad.ndim==0:rad=np.full(len(p),rad)
  if rad.ndim==1:rad=np.stack([rad,rad],axis=-1)
  if self.level>0:n=max(4,n//(2 if self.level==1 else 3))
  t=np.linspace(0,1,n+1)[None,:];s=np.linspace(0,1,len(p))[:,None]
  w=norm(np.gradient(p,axis=0))
  b=norm(np.cross(w,axis));a=np.cross(b,w)
  assert np.linalg.norm(a,axis=1).min()>.9
  v=p[:,None,:]+a[:,None,:]*(rad[:,0:1]*np.cos(t*tau))[...,None]+b[:,None,:]*(rad[:,1:2]*np.sin(t*tau))[...,None]
  m=surface(tuple(v.transpose(2,0,1)),(t,s))
  if np.linalg.norm(p[0]-p[-1])>.01:
   pieces=[m]
   for j,sign in [(0,-1),(-1,1)]:
    k=np.arange(n)
    tris=np.stack([k,k+1,k*0+n+1],axis=-1)
    pieces.append((np.vstack([v[j],p[j]]),np.full((n+2,2),[.48,.09 if j==0 else .91]),tris[:,::sign]))
   m=join(pieces)
  self.add(tile,m,bone,flat and not self.level)
 def jewel(self,tile,center,dims,bone=18,n=12,flat=False):
  n=max(6,n//(self.level+1));m=max(4,n//2)
  t=np.linspace(0,1,n+1)[None,:];s=np.linspace(0,1,m+1)[:,None]
  a=t*tau+(np.arange(m+1)[:,None]%2*pi/n if flat else 0)
  r=np.maximum(.0001,np.sin(s*pi))
  v=np.stack(np.broadcast_arrays(r*np.cos(a),r*np.sin(a),-np.cos(s*pi)),-1)*dims+center
  self.add(tile,surface(tuple(v.transpose(2,0,1)),(t,s)),bone,flat and not self.level)
 def hoop(self,tile,o,rx,ry,size,bone=18,n=24):
  a=np.linspace(0,tau,max(8,n//(self.level+1)))
  self.tube(tile,o+np.stack([rx*np.cos(a),ry*np.sin(a),a*0],1),size,7,bone,axis=(0,0,1))
def clasp(f,origin=(16.85,60.55,86.1),loose=False):
 # The same pull loop pivots on node 21 and is thrown as the detached pin.
 o=np.asarray(origin)+[6,0,0];k=18 if loose else 21
 f.tube(TRIM,o+np.array([[0,0,0],[0,-10,0],[0,-24,-1],[0,-33,-4]]),[2.2,1.85,1.45,2.15],8,k)
 a=np.linspace(0,tau,19 if not f.level else 11)
 ring=o+np.stack([a*0,-42+10*np.cos(a),-4+9*np.sin(a)],1)
 f.tube(BEVEL,ring,2.1,8,k)
 f.tube(TRIM,ring+[1.35,0,0],.93,7,k)
 f.jewel(ROSE,o+[0,-42,-4],[2.1,6.4,6],k,n=10,flat=True)
 if not f.level:
  f.tube(TRIM,o+np.array([[0,-49,-4],[0,-43,-4],[0,-34,-4]]),[.6,1.3,.6],6,k)
  f.jewel(TRIM,o+[0,-31,-4],[2.65,3.1,3.1],k,n=8)
def sculpt(blue,detail):
 f=Forge(detail);tube=f.tube;j=f.jewel;hoop=f.hoop
 # Tang and palm saddle, aligned to the original grip rather than the world axes.
 tube(WRAP,[[0,5,-58],[0,4,-50],[0,1,-33],[0,0,6],[0,-1,37],[0,0,64],[0,4,83]],
     [(8,12),(15,23),(14,18),(14.4,19),(14.5,20),(16,22),(13,19)],16)
 tube(BEVEL,[[0,6,-62],[0,5,-57],[0,5,-48],[0,4,-42]],[(5,7),(14,21),(16,25),(14,20)],12)
 hoop(TRIM,[0,5,-48],15.9,24.7,1.42)
 if detail<2:
  hoop(LINE,[0,5,-52],15.2,23.4,.77)
  hoop(BEVEL,[0,2,39],16,21,2.1)
  hoop(TRIM,[0,2,40.5],16,21,1.)
  for side in [-1,1]:
   # Imbricated scales, with the raised central keel on the face seen above the glove.
   for i in range(6):
    z=-33+13*i
    r=side*12.6
    path=np.array([[r,8,z-9],[r,-1,z],[r,-3,z+8],[r,2,z+14]])
    tube(PLATE if i%2==0 else BEVEL,path,[(.28,.45),(3.9,11.7),(3.2,12.5),(1,2)],8)
    if not detail:tube(TRIM if i in [0,5] else INLAY,path[:3]+np.outer([.12,3.85,3.03],[side,0,0]),[.16,.76,.23],6)
   j(GEM,[side*15.7,4,-47],[2.2,7.2,6],n=10,flat=True)
 # Lower and forward guard follow the finger opening.
 tube(BEVEL,[[0,14,27],[0,48,27],[0,66,29],[0,78,43],[0,79,60],[0,70,79]],
     [(6,3.7),(5,2.6),(5,3.1),(6.3,3),(7.2,4.2),(9,7)],10)
 if not detail:
  for sign in [-1,1]:
   tube(TRIM,[[sign*5,19,27],[sign*5,55,27],[sign*5,67,30],[sign*6,78,43],[sign*7,78,60],[sign*8,70,79]],[.7,.85,1.1,1.2,1.3,1.7],6)
 # Short travel crystal trigger and glowing inset, both rigidly bound to the original lever.
 tube(TRIM,[[0,64,68],[0,41,64],[0,33,59],[0,32,46],[0,36,36],[0,39,33]],
     [(5.4,3),(6,5.1),(6,4.1),(5.8,3.4),(4.1,2.7),(1,1)],10,22)
 for side in [-1,1]:
  j(BEVEL,[side*5.25,33,54],[1.6,4,7.1],22,n=10)
  j(LINE,[side*6.46,33,54],[1.2,2.63,5.4],22,n=8,flat=True)
 # Main cage and horned rear shoulder.
 tube(BODY,[[0,-18,64],[0,-7,73],[0,16,78],[0,46,75],[0,68,74],[0,78,79]],
     [(8,7),(16,21),(17,13),(15,9),(13,10),(5,6)],14)
 tube(BEVEL,[[0,40,74],[0,40,80],[0,40,85],[0,40,90]],[(14,16),(20,22),(22.5,23.5),(21,22)],16)
 hoop(TRIM,[0,40,84],22,23.3,1.35)
 hoop(LINE,[0,40,87],21.9,22.8,1.18)
 # Dragon jewel. A sapphire floats just above the seat. The other jewel has sharp cut facets.
 j(GEM,[0,40,109 if blue else 107],[19.7,19.7,19.7] if blue else [21,21,22],n=32 if blue else 16,flat=not blue)
 for h in range(4):
  angle=(h+.5)*pi/2
  front=sin(angle)>0
  rad=np.array([cos(angle),sin(angle),0]);tang=np.array([-sin(angle),cos(angle),0])
  top=(125 if front else 133) if blue else (121 if front else 131)
  shift=1 if blue else -1
  path=np.array([[0,40,zz]+r*rad+shift*w*tang for r,zz,w in [(12,74,-4),(20,83,-3),(25,97,0),(24.5,110,3),(21,top-5,5),(16.2,top,8)]])
  tube(PLATE,path[:4],[(7,6),(9.6,7),(7.9,5.2),(4.5,2.8)],10,axis=tang)
  tube(TALON,path[2:],[(6,4.8),(5.2,4.2),(3,2.8),(.24,.23)],10,axis=tang)
  if detail<2:
   line=path[1:5]+np.array([6.5,5.,4.2,2.65])[:,None]*rad
   tube(TRIM,line,[1.8,1.28,.95,.19],6,axis=tang)
   tube(ROSE if blue else LINE,line+1.6*tang,[.5,.86,.5,.1],6,axis=tang)
 for side in [-1,1]:
  # Guard crests and swept spines with a contrasting polished ridge.
  s=side
  root=np.array([[s*9,20,78],[s*12,4,87],[s*13,-8,100],[s*12,-18,115],[s*8,-23,129 if not blue else 121]])
  tube(PLATE,root,[(7,14),(9,13),(7,10),(3.9,5),(.24,.24)],12)
  if detail<2:
   tube(TRIM,root+np.array([6,8.6,6.7,3.5,.2])[:,None]*[s,0,0],[2,1.7,1.4,.85,.16],7)
   j(BEVEL,[s*18.8,2,88],[3.3,8.5,6.4],n=10)
   j(EYE if not blue else ROSE,[s*21.2,2,88],[1.6,5.5,3.5],n=10,flat=True)
   for i in range(3):
    path=np.array([[s*10,16,52],[s*15,0,62],[s*13,-14,71],[s*10,-24,85]])+[0,0,i*9]
    tube(PLATE if i%2==0 else BEVEL,path,[(3,6),(6,10),(4,7),(.2,.2)],8)
   if blue:
    for i in range(3):
     j(ROSE,[s*20,35+6*i,91+(i%2)*2],[1.1,1.1,1.1],n=6)
   else:
    # Bent, luminous seams in the side armour.
    tube(LINE,[[s*18,-2,73],[s*19,-8,75],[s*19,-6,77],[s*17,-18,80]],[.33,.8,.72,.13],6)
 if detail<2:
  tube(TRIM,[[7,60.55,86],[19,60.55,86],[24,60.55,86]],[(5,5),(5,5),(3,3)],10,20,axis=(0,0,1))
  clasp(f)
 return f.parts
def bound(d,m,v):
 # Retain the engine's node-local pivot including LOD-specific offsets.
 p=368+64*u(d,352)[0]+64*u(d,m+48)[0]+48
 return (v@Q.T)*.001-np.frombuffer(d,'<f4',3,p)
def remoteunit(blue,mat):
 raw,gpu=get(S,'9d8e',8864);d=bytearray(raw)
 output=bytearray(gpu[:560])
 meshes=[sculpt(blue,j) for j in range(3)]
 for stream_id,step in [(1,40),(2,32)]:
  vb=bytearray();ib=bytearray()
  for m in reversed(offsets(d,100)):
   _,_,lod,idx=u(d,m+48,4)
   if idx!=stream_id:continue
   # LOD 2 and 3 still animate the hinge and pin. Retain both through LOD 3.
   parts=meshes[0 if lod==0 else 1 if lod<=3 else 2]
   segments=seg(d,m)
   sets=[];maps=[];used=0
   for j,a,n,b,count,k in segments:
    slot=u(d,m+128+j*4)[0]
    # Match the static auxiliary section and keep each section's own bone palette.
    chosen=[(a1,b1) for a1,b1,c in parts if len(segments)==1 or (c in (GEM,PEARL))==(slot==0x8ad13413)]
    mesh=join([x for x,y in chosen])
    sets.append(mesh)
    if step==40:
     table=lookup(d,lod,k)
     bones=np.concatenate([np.full(len(x[0]),table.index(y if y in table else 18))for x,y in chosen])
     assert all(y in table or lod>=4 for x,y in chosen)
     maps.append(bones)
    used+=len(chosen)
   assert used==len(parts)
   v,uv,ix=join(sets)
   v=bound(d,m,v)
   assert np.isfinite(v).all() and np.isfinite(uv).all()
   vo,io=len(vb)//step,len(ib)//2
   put(d,m+8,'7f',*(v.min(0)-.001),*(v.max(0)+.001),np.linalg.norm(v,axis=1).max()+.001)
   for j,mesh in enumerate(sets):
    put(d,m+u(d,m+124)[0]+24*j+4,'4I',vo,len(v),io,mesh[2].size)
    io+=mesh[2].size
   vbuf,ibuf=vertex((v,uv,ix),np.concatenate(maps)if maps else np.zeros(len(v)))
   if step==32:vbuf=np.frombuffer(vbuf,'u1').reshape(-1,40)[:,:32].tobytes()
   vb.extend(vbuf);ib.extend(ibuf)
  output+=bytes(-len(output)%16)
  stream(d,offsets(d,92)[stream_id],vb,ib,step,len(output))
  output+=vb+ib
 put(d,8804,'3Q',mat,mat,mat)
 return bytes(d),bytes(output)
def loosepin(mat):
 f=Forge(0);clasp(f,(0,0,0),True)
 v,uv,ix=join([x for x,y,z in f.parts])
 # In the particle unit the pin runs along Z, with thickness on Y.
 v=np.stack([v[:,2]+4,v[:,0]-6,v[:,1]+26],1)*.001
 m=(v,uv,ix)
 d=bytearray(get(S,'7bf3',1408)[0]);section(d,1212,m)
 vb,ib=vertex(m,np.zeros(len(v)))
 vb=np.frombuffer(vb,'u1').reshape(-1,40)[:,4:32].tobytes()
 stream(d,752,vb,ib,28,0)
 start=(len(vb)+15)&~15
 put(d,752+424,'I',start)
 put(d,1384,'Q',mat)
 return bytes(d),vb+bytes(start-len(vb))+ib
def jade_records(blue):
 items={}
 def add(name,kind,b,g=b'',id=None):
  if id is None:id=int.from_bytes(hashlib.sha256(('jade/6/'+tag(blue)+'/'+name).encode()).digest()[:8],'little')
  k=('%016x'%id,'%016x'%types[kind])
  items[k]=(b,g)
  return id
 textures=[]
 for name in ('normal','emit','base','clip'):
  lin=name in ('normal','clip')
  path=Path('work/bc','jade_'+tag(blue)+'_'+name+('_L'if lin else '_S')+'.dds')
  data=path.read_bytes()
  assert u(data,128)[0]==(98 if lin else 99)
  textures.append(add(name,'texture',get(R,'4c65')[0][:192]+data[:148],data[148:]))
 d=bytearray(get(R,'d385')[0]);put(d,152,'4Q',*textures)
 variable(d,8,7.1)
 mat=add('lacquer','material',bytes(d))
 add('detonator','unit',*remoteunit(blue,mat),id=0x9d8eeab389e8dff4)
 add('pin','unit',*loosepin(mat),id=0x7bf3dfb2e7840b54)
 return items
def export_preview(items,blue):
 # Read the compiled unit back, including draw ranges and half-precision UVs.
 d,g=get(items,'9d8e',8864)
 vb,_,ib,_=u(d,6096+416,4)
 m=8436;_,a,n,b,_,_=seg(d,m)[0]
 xyz=np.ndarray((n,3),'<f4',g,vb+40*a+4,(40,4))
 uv=np.ndarray((n,2),'<f2',g,vb+40*a+20,(40,2)).astype(float)
 faces=np.frombuffer(g,'<u2',sum(r[4]for r in seg(d,m)),ib+2*b).reshape(-1,3)
 np.savez(Path('work',tag(blue)+'_preview.npz'),verts=xyz@Q*10,uv=uv,faces=faces)
if __name__=='__main__':
 for blue in (False,True):
  items=jade_records(blue);export_preview(items,blue);print(tag(blue),[len(g) for d,g in items.values()])
