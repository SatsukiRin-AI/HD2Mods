from build import *
remote='1bb8a056fc409587'
d,g=get(S,'9d8e',8864)
def lookup(d,lod,k):
 p=offsets(d,88)[lod]
 n,m,r,s=u(d,p,4);off,count=u(d,p+s+4+8*k,2)
 return [u(d,p+r,n)[j] for j in u(d,p+s+off,count)]
def basis(d):
 p=offsets(d,88)[0];n,m,r,s=u(d,p,4)
 return np.frombuffer(d,'<f4',16,p+m+64*u(d,p+r,n).index(22)).reshape(4,4)[:3,:3].astype(float)
Q=basis(d)
def seg(d,m):
 return [u(d,m+u(d,m+124)[0]+24*j,6) for j in range(u(d,m+120)[0])]
def readmesh(d,g,m):
 p=offsets(d,92)[u(d,m+60)[0]];vo,_,io,_=u(d,p+416,4);step=u(d,p+356)[0]
 for j,a,n,b,count,k in seg(d,m):
  xyz=np.ndarray((n,3),'<f4',g,vo+step*a+4,(step,4))
  faces=np.frombuffer(g,'<u2',count,io+2*b).reshape(-1,3)
  if step==40:
   lookupj=lookup(d,u(d,m+56)[0],k)
   bones=np.ndarray((n,4),'u1',g,vo+step*a+36,(step,1))
   w=np.ndarray((n,2),'<f2',g,vo+step*a+32,(step,2))
   bone=np.array(lookupj)[bones[faces[:,0],0]]
  else:bone=np.full(len(faces),18)
  yield xyz,faces,bone
