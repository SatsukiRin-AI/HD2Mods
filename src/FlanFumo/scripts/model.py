from base import *
def pack(fmt,*a):return struct.pack('<'+fmt,*a)
def align(b,n=16):b.extend(bytes(-len(b)%n))
def h(s):return rid(s)>>32
ident='mods/localpet/flandre_fumo'
def key(s):return rid(ident+'/'+s)
def coord(x):return x[..., [0,2,1]]*np.array([1,-1,1])
# First 17 joints match gait channels. Additional joints use Fumo pivots.
names=bones[520:].decode().split('\0')[:18]+['fl_hand_l','fl_hand_r','fl_wing_l','fl_wing_r','fl_ponytail','fl_tie','fl_pet_shadow','fl_pet_LOD2','fl_pet_LOD1','fl_pet']
parent=[0,0,1,2,3,4,3,6,7,1,9,10,3,12,13,1,15,16,8,14,3,3,5,3,1,1,1,1]
source=[0,1,71,72,73,74,269,270,271,2,3,4,293,294,295,6,7,8,272,296,320,328,87,316,1,1,1,1]
N=len(names);K=N-5
assert len(parent)==len(source)==N==28
pivot=coord(jp[source]);pivot[0]=0
zmin=pos[:,1].min();pivot[1:,2]-=zmin
idmap={v:k for k,v in enumerate(source[:24])}
def mapnode(i):
 if i in idmap:return idmap[i]
 if 11<=i<71:return 1
 if 75<=i<=86 or 99<=i<=266:return 5
 if 87<=i<=98:return 22
 if 316<=i<=319:return 23
 if 320<=i<=335:return 20+(i>=328)
 raise ValueError(i)
weights=np.zeros((len(pos),K))
for i in np.unique(j[w>0]):
 weights[:,mapnode(int(i))-1]+=(w*(j==i)).sum(1)
assert np.allclose(weights.sum(1),1)
bw=np.argsort(-weights,axis=1)[:,:4];wt=np.take_along_axis(weights,bw,axis=1)
bw[wt==0]=0
def matrix(v):
 a=np.eye(4,dtype='f');a[3,:3]=v;return a.tobytes()
hashes=pack(str(N)+'I',*map(h,names))
bonefile=pack('I',N)+bones[4:32]+hashes+pack('6I',*[N]*6)+b''.join(s.encode()+b'\0' for s in names)
unit=bytearray(u[:T]);unit.extend(pack('4I',N,0,0,0))
for i in range(N):unit.extend(pack('16f',1,0,0,0,1,0,0,0,1,*(pivot[i]-pivot[parent[i]]),1,1,1,0))
unit.extend(b''.join(matrix(p) for p in pivot))
unit.extend(b''.join(pack('HH',int(i!=0),p) for i,p in enumerate(parent)))
unit.extend(hashes)
# Skinning tables with an identical local palette for each draw.
bb=len(unit);put(unit,88,'I',bb)
unit.extend(pack('5I',4,0,0,0,0))
for i in range(4):
 put(unit,bb+4+4*i,'I',len(unit)-bb)
 unit.extend(pack('4I',K,16,16+64*K,16+68*K))
 unit.extend(b''.join(matrix(-v) for v in pivot[1:K+1]))
 unit.extend(pack(str(K)+'I',*range(1,K+1)))
 cnt=1 if i==3 else 2
 unit.extend(pack('I',cnt))
 for n in range(cnt):unit.extend(pack('II',4+8*cnt+4*K*n,K))
 unit.extend(pack(str(K)+'I',*range(K))*cnt)
align(unit)
# Build vertex buffer and local 16-bit triangle indices
xyz=coord(pos);xyz[:,2]-=zmin
normal=coord(nor);normal/=np.abs(normal).sum(1,keepdims=True).clip(1.e-9)
octa=np.where(normal[:,2:]<0,(1-abs(normal[:,1::-1]))*np.where(normal[:,:2]<0,-1,1),normal[:,:2])
word=np.rint((octa+1)*511.5).astype('I')@np.array([1,1024],'I')
vd=np.zeros(len(pos),dtype=[('c','u4'),('p','3f'),('n','u4'),('uv','6f'),('w','4e'),('j','4B')])
vd['c']=0xffffffff;vd['p']=xyz;vd['n']=word;vd['uv']=np.tile(uv,(1,3));vd['w']=wt;vd['j']=bw
assert vd.itemsize==56
vbuf=bytearray();ibuf=bytearray();sections=[]
for i,inds in enumerate([faces,crys]):
 ids,idx=np.unique(inds.ravel(),return_inverse=True)
 sections.append(pack('6I',i,len(vbuf)//56,len(ids),len(ibuf)//2,len(idx),i))
 vbuf.extend(vd[ids].tobytes());ibuf.extend(idx.astype('H').tobytes())
nv=len(vbuf)//56;ni=len(ibuf)//2
assert nv<65536 and ni==67848
sb=len(unit);put(unit,92,'I',sb)
streams=bytearray(u[S:M])
meshhash=[ui(u,M+24)]+list(map(h,names[-4:]))
put(streams,12,'II',*meshhash[:2])
gpub=bytearray()
for i,(vtx,idx,stride) in enumerate([(vbuf,ibuf,56),(ug[9084608:9085664],ug[9085696:9085768],44)]):
 o=ui(streams,4+4*i)
 put(streams,o+352,'I',len(vtx)//stride);put(streams,o+392,'I',len(idx)//2)
 put(streams,o+416,'II',len(gpub),len(vtx));gpub.extend(vtx);align(gpub,64)
 put(streams,o+424,'II',len(gpub),len(idx));gpub.extend(idx);align(gpub,64)
unit.extend(streams)
mb=len(unit);put(unit,100,'I',mb)
unit.extend(pack('11I',5,0,0,0,0,0,*meshhash))
slots=[h('flan_fabric'),h('flan_crystal')]
for i in range(5):
 put(unit,mb+4+4*i,'I',len(unit)-mb)
 orig=M+ui(u,M+4+4*i)
 hdr=bytearray(u[orig:orig+128]);num=1 if i<2 else 2
 put(hdr,40,'I',meshhash[i]);put(hdr,48,'I',1 if not i else K+i)
 put(hdr,104,'IIQII',num,128,0,num,128+4*num)
 unit.extend(hdr);unit.extend(pack(str(num)+'I',*slots[:num]))
 if i==0:unit.extend(pack('6I',0,0,24,0,36,0))
 elif i==1:unit.extend(pack('6I',0,0,nv,0,ni,0))
 else:unit.extend(b''.join(sections))
# Shadow needs global indices. Provide a separate contiguous triangle list.
# The shadow has a single section, so its indices cannot restart at the crystal.
aa=len(unit);put(unit,112,'I',aa)
unit.extend(pack('3I2Q',2,*slots,key('fabric'),key('crystal')))
align(unit);put(unit,96,'I',len(unit));unit.extend(u[-16:]);put(unit,8,'Q',key('bones'))
# All levels reuse the same 22,616 triangles. Duplicate shadow indices only.
idx0=ui(unit,sb+24+424)
newix=np.concatenate([np.frombuffer(ibuf,'H').astype('I'),np.frombuffer(ibuf,'H').astype('I')])
newix[ni+len(faces):]+=ui(sections[1],4)
gpub=bytearray(vbuf);align(gpub,64);assert len(gpub)==idx0
gpub.extend(newix.astype('H').tobytes());align(gpub,64)
put(unit,sb+24+392,'I',2*ni);put(unit,sb+24+428,'I',4*ni)
put(unit,mb+ui(unit,mb+8)+132+12,'I',ni)
put(unit,sb+480+416,'I',len(gpub));gpub.extend(ug[9084608:9085664]);align(gpub,64)
put(unit,sb+480+424,'I',len(gpub));gpub.extend(ug[9085696:9085768]);align(gpub,64)
if __name__=='__main__':print(names,len(unit),len(gpub),[read(s,0,'6I') for s in sections],np.unique(bw[wt>0]))
