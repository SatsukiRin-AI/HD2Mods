from build import *
def pose_matrix(clip,track):
 p=32+track*16
 k=u(clip,p+6)[0]
 xyz=[(((k>>s)&1023)-512)*.75/512 for s in (2,12,22)]
 x,y,z,w=np.roll([np.sqrt(1-np.dot(xyz,xyz)),*xyz],k&3)
 M=np.eye(4)
 M[:3,:3]=[[1-2*y*y-2*z*z,2*x*y+2*w*z,2*x*z-2*w*y],
           [2*x*y-2*w*z,1-2*x*x-2*z*z,2*y*z+2*w*x],
           [2*x*z+2*w*y,2*y*z-2*w*x,1-2*x*x-2*y*y]]
 M[:3,:3]*=((np.array(struct.unpack_from('<3H',clip,p+10))-32767)/3276.7)[:,None]
 M[3,:3]=(np.array(struct.unpack_from('<3H',clip,p))-32767)/3276.7
 return M
def fit(entries):
 d,g=get(entries,'d163',13680)
 idle=get(entries,'b8bf')[0]
 for h in ('b8bf','6c70','421b','00ac'):
  a=get(entries,h)[0]
  for sub in [a[:len(a)//2],a[len(a)//2:]]:
   assert sub[118:122]==idle[118:122]
   if h in ('421b','00ac'):
    if u(d,11520+356)[0]==44:
     assert pose_matrix(sub,5)[3,2]<-.99
    else:assert np.linalg.norm(pose_matrix(sub,5)[:3,:3])<.001
 lid=pose_matrix(idle,5)@pose_matrix(idle,11)
 worst=0.
 for p in offsets(d,88):
  n,m,r,_=u(d,p,4)
  def inv(i):
   return np.frombuffer(d,'<f4',16,p+m+64*u(d,p+r,n).index(i)).reshape(4,4)
  delta=inv(12)@lid-inv(10)
  worst=max(worst,np.linalg.norm(delta[3,:3])+np.linalg.norm(delta[:3,:3])*.75)
 assert worst<.015
 return round(1000*worst,3)
def boundary_report(arr,entries):
 ends=[];radii=[]
 for sy in arr:
  uid=struct.unpack_from('<Q',sy,u(sy,252)[0]+4)[0]
  d,g=entries['%016x'%uid,'%016x'%types['unit']]
  v=np.ndarray((u(d,752+352)[0],3),'<f4',g,4,(44,4))+np.frombuffer(sy,'<f4',3,168)
  wall=v[:50]
  radii.extend(np.linalg.norm(wall[:,:2],axis=1))
  ends.append([wall[0],wall[24]])
 seam=max(np.linalg.norm(ends[i-1][1]-ends[i][0]) for i in range(16))
 assert seam<.001 and max(abs(np.array(radii)-40))<.001
 return dict(sectors=len(ends),radius_m=round(float(np.mean(radii)),4),largest_gap_mm=round(float(seam)*1000,5))
