from particles import *
from math import pi,cos,sin
def dragon(id):
 d=Path('src/'+id+'.glb').read_bytes()
 end=20+u(d,12)[0];j=json.loads(d[20:end])
 def data(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
  kind={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
  n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
  return np.frombuffer(d,kind,n*a['count'],end+8+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n)
 out=[]
 for i,m in enumerate(j['meshes']):
  if i>=(18 if id=='em050' else 22) and not (id=='em104' and i in (58,60)): continue
  if 'FakeSphere' in m['name']:continue
  pr=m['primitives'][0];at=pr['attributes']
  pos=data(at['POSITION']).copy()
  uv=data(at['TEXCOORD_0']).copy()
  tri=data(pr['indices']).astype('i4').reshape(-1,3)
  eye='FakeEye' in m['name'];wing='Mt__3' in m['name'] and not eye
  if __name__=='__main__':print(i,uv.min(0).round(2),uv.max(0).round(2))
  if wing and id=='em050':uv[:,0]-=1
  if eye:uv=uv*.23+[.01,.52]
  else:uv=np.clip(uv,.002,.998)*.5+([.5,0] if wing else [0,0])
  out.append((pos,uv,tri))
 return join(out)
def join(parts):
 v=[];t=[];ix=[];off=0
 for p,uv,idx in parts:
  v.append(p);t.append(uv);ix.append(idx+off);off+=len(p)
 return tuple(np.concatenate(a) for a in (v,t,ix))
def pose(id,mini=False):
 p,uv,ix=dragon(id)
 safi=id=='em104'
 x,y,z=p.T
 # glTF Y up, forward +Z. Roll the wings upward, pitch neck toward the epicentre.
 r=1 if not safi else 2
 y-=6 if safi else 0
 span=abs(x)/r
 # Follow a curved centreline instead of folding every point about one pivot.
 # Keep the skull rigid and blend out the neck arc before the wing tips.
 q=z-2*r
 bend=np.clip(q,0,4*r)
 radius=4*r/(-.24 if mini else 1.10)
 angle=bend/radius
 weight=np.clip((4.0-span)/2.65,0,1)
 weight=weight*weight*(3-2*weight)
 dist=q-bend
 zz=z+weight*((radius+y)*np.sin(angle)+dist*np.cos(angle)-q)
 yy=y+weight*((radius+y)*(np.cos(angle)-1)-dist*np.sin(angle))
 wing=np.clip((span-2)/10,0,1)
 yy+=r*wing*((.5 if safi else 1.7) if mini else (1.4 if safi else 3.4))
 zz-=r*wing*(9 if safi else 2)
 # curl the suspended tail back and up
 a=np.clip((-z/r-3)/10,0,1)
 xx=x+r*a*a*4
 yy+=r*a*a*3.4
 verts=np.stack([xx,-zz,yy],axis=1)
 verts*= (32 if safi else 30)/np.ptp(verts[:,0])
 return verts,uv,ix
def cluster(mesh,grid):
 v,uv,ix=mesh
 # separate UV seams, retain the best original UV from each cluster
 keys=np.column_stack([np.rint(v/grid),np.floor(uv*12)]).astype('i4')
 _,ids,re=np.unique(keys,axis=0,return_index=True,return_inverse=True)
 idx=re[ix];mask=(idx[:,0]!=idx[:,1])&(idx[:,1]!=idx[:,2])&(idx[:,2]!=idx[:,0])
 return v[ids],uv[ids],idx[mask]
def surface(P,T,flip=False,both=False):
 P=np.stack(np.broadcast_arrays(*P),-1);m,n=P.shape[:2]
 T=np.broadcast_to(np.stack(np.broadcast_arrays(*T),-1),(m,n,2))
 i=np.arange(m*n).reshape(m,n)[:-1,:-1].ravel()
 ix=np.vstack([np.stack([i,i+1,i+n],1),np.stack([i+1,i+1+n,i+n],1)])
 if flip:ix=ix[:,::-1]
 if both:ix=np.vstack([ix,ix[:,::-1]])
 return P.reshape(-1,3),T.reshape(-1,2),ix
def sphere(r,center,uv,lo=-pi/2,hi=pi/2,n=64,m=30,both=False):
 t=np.linspace(0,1,n+1)[None,:];s=np.linspace(0,1,m+1)[:,None]
 a=t*pi*2;b=lo+(hi-lo)*s
 return surface((r*np.cos(a)*np.cos(b)+center[0],r*np.sin(a)*np.cos(b)+center[1],center[2]+r*np.sin(b)),uv(t,s),both=both)
def rim(R,r,h,coord,n=80):
 t=np.linspace(0,2*pi,n+1)[None,:];s=np.linspace(0,2*pi,9)[:,None]
 return surface(((R+r*np.cos(s))*np.cos(t),(R+r*np.cos(s))*np.sin(t),h+r*np.sin(s)),coord)
def orb(dr,low=False):
 n=36 if low else 80
 base=join([sphere(.383,(0,0,0),lambda t,s:(.52+.45*t,.525+.19*s),hi=-.14,n=n,m=n//4),
  rim(.379,.011,-.054,(.35,.84),n),rim(.375,.004,-.083,(.31,.64),n),
  sphere(.38,(0,0,-.055),lambda t,s:(.34,.85),lo=-.004,hi=.003,n=n,m=2),
  sphere(.372,(0,0,-.055),lambda t,s:(.28+.16*(np.cos(t*2*pi)*np.cos(s*pi/2)+1)/2,.77+.16*(np.sin(t*2*pi)*np.cos(s*pi/2)+1)/2),lo=0,hi=pi/2,n=n,m=12) ])
 # flatten top face of bowl
 base[0][-13*(n+1):,2]=-.053
 # Thin curved silver ribs leave the head and body unobstructed.
 cap=[rim(.049,.004,.38,(.35,.84),n),rim(.376,.002,.071,(.68,.66),n)]
 s=np.linspace(-.14,1.45,n//2+1)[:,None]
 for a in np.arange(8)*pi/4:
  t=a+.28*np.sin(2*s)+np.array([[-.005,.005]])/np.maximum(.25,np.cos(s))
  cap.append(surface((.383*np.cos(t)*np.cos(s),.383*np.sin(t)*np.cos(s),.383*np.sin(s)),(.7,.66),both=True))
 v,uv,ix=cluster(dr,.32 if low else .068)
 v=v.copy();v-=.5*(v.max(0)+v.min(0))
 v[:,2]*=.85
 v*=min(.35/np.linalg.norm(v,axis=1).max(),.316/np.ptp(v[:,2]))
 v[:,2]+=-.025-v[:,2].min()
 v*=min(1,.367/np.linalg.norm(v,axis=1).max())
 # Rack attach_node maps weapon -X to world up. Centre above the four claws.
 def rack(mesh):
  v,uv,ix=mesh
  return v@np.array([[0,0,1],[0,1,0],[-1,0,0]])*1.22+[-.125,.111,-.153],uv,ix
 return rack(base),rack(join([(v,uv,ix),*cap]))
if __name__=='__main__':
 for id in ('em050','em104'):
  a=pose(id);print(id,len(a[0]),a[0].min(0),a[0].max(0),[len(cluster(a,x)[0]) for x in [.02,.04,.105,.48]])
