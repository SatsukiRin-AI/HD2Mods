from shapes import *
def put(d,o,fmt,*args):struct.pack_into('<'+fmt,d,o,*args)
def normals(v,ix):
 a,b,c=v[ix.T]
 ns=np.cross(b-a,c-a)
 acc=np.zeros_like(v,dtype=float)
 for col in ix.T:np.add.at(acc,col,ns)
 # Octahedral XY in low 20 bits. Leave the tangent in legacy mode.
 x,y,z=(acc/np.maximum(np.abs(acc).sum(axis=1)[:,None],1e-10)).T
 a=np.where(z<0,(1-abs(y))*np.where(x>=0,1,-1),x)
 b=np.where(z<0,(1-abs(x))*np.where(y>=0,1,-1),y)
 return ((a+1)*511.5).astype('<u4')+(((b+1)*511.5).astype('<u4')<<10)+(511<<20)
def vertex(mesh,bones=None):
 v,uv,idx=mesh
 assert len(v)<65536 and idx.min()>=0 and idx.max()<len(v)
 dtype=[('color','u4'),('pos','3f'),('n','u4'),('uv',('f4' if bones is None else 'f2'),(3,2))]
 if bones is not None:dtype+=[('w','f4'),('b','u4')]
 arr=np.zeros(len(v),dtype)
 arr['color']=0xffffffff;arr['pos']=v;arr['n']=normals(v,idx)
 arr['uv']=uv[:,None,:]
 if bones is not None:arr['w']=1;arr['b']=bones
 return arr.tobytes(),idx.astype('<u2').tobytes()
def section(d,m,mesh,vo=0,io=0):
 v,uv,ix=mesh
 put(d,m+8,'7f',*(v.min(0)-.03),*(v.max(0)+.03),np.linalg.norm(v,axis=1).max()+.05)
 put(d,m+136,'4I',vo,len(v),io,ix.size)
def stream(d,p,vb,ib,step,start):
 assert len(vb)%step==0
 put(d,p+352,'I',len(vb)//step)
 put(d,p+392,'I',len(ib)//2)
 put(d,p+416,'4I',start,len(vb),start+len(vb),len(ib))
def skyunit(mesh,material):
 d=bytearray(get(R,'554a')[0])
 vb,ib=vertex(mesh)
 stream(d,752,vb,ib,44,0)
 section(d,1212,mesh)
 put(d,1376,'Q',material)
 return bytes(d),vb+ib
def weapon(dr,mat):
 d,g=get(S,'d163',13680);d=bytearray(d)
 # Preserve transform nodes, section identifiers, rig, events and LOD lookup.
 # Keep the proxy inside the lower shell.
 gg=bytearray(g[:560]);proxy=np.ndarray((24,3),'<f4',gg,0,(20,4))
 proxy[:]=np.sign(proxy)*[.12,.12,.07]+[0,0,-.20]
 vb=bytearray();ib=bytearray()
 parts=[orb(dr,coarse) for coarse in [False,True]]
 cache={}
 for m in reversed(offsets(d,100)):
  lod=u(d,m+56)[0]
  if lod==0xffffffff:continue
  p=offsets(d,88)[lod]
  n,_,real,remap=u(d,p,4);off,count=u(d,p+remap+4,2)
  lookup=[u(d,p+real,n)[j] for j in u(d,p+remap+off,count)]
  lower,upper=lookup.index(10),lookup.index(12)
  coarse=lod>1
  key=(coarse,lower,upper)
  if key not in cache:
   base,top=parts[coarse]
   mesh=join([base,top])
   bones=np.repeat([lower,upper],[len(base[0]),len(top[0])])
   v,i=vertex(mesh,bones)
   cache[key]=(mesh,len(vb)//40,len(ib)//2)
   vb.extend(v);ib.extend(i)
  section(d,m,*cache[key])
 stream(d,11520,vb,ib,40,560)
 put(d,13632,'Q',mat)
 return bytes(d),bytes(gg+vb+ib)
def animation(h):
 src=get(S,h)[0]
 tracks=[]
 for k in (0,len(src)//2):
  half=bytearray(src[k:k+len(src)//2])
  assert u(half,len(half)-4)[0]==len(half)-4 and half[26:32]==bytes.fromhex('ffffffff0f00')
  # Stock idle rotates the lid 90 degrees relative to the binding matrix.
  # Use the bind-aligned quaternion for every key and both copies.
  half[118:122]=get(S,'421b')[0][118:122]
  if h=='6c70':
   p=224
   while half[p:p+2]!=b'\x03\x00':
    a,b,t=struct.unpack_from('<BBH',half,p);kind=b>>6
    assert kind
    if a>>4==5 and kind==3:half[p+4:p+8]=half[118:122]
    p+=8 if kind==3 else 10
   # scale keys, grouped before rotation and translation keys
   half[224:224]=b''.join(struct.pack('<BBH3H',0x50,0x40,t,s,s,s) for t,s in [(1030,36043),(1650,32768)])
   put(half,len(half)-4,'I',len(half)-4)
  elif h!='b8bf':
   put(half,122,'3H',32768,32768,32768)
  tracks.append(half)
 out=tracks[0]+tracks[1];put(out,12,'I',len(out))
 return bytes(out)
def variable(d,i,*values):
 n,c=u(d,64)[0],u(d,104)[0]
 p=136+12*n;offset=u(d,p+i*20+12)[0]
 assert u(d,p+i*20)[0]+1==len(values)
 put(d,p+20*c+offset,str(len(values))+'f',*values)
def glowmat(tex,emission,scroll=(0,0),tint=(1.,1.,1.)):
 d=bytearray(get(R,'ca84')[0]);put(d,140,'Q',tex)
 variable(d,9,*tint);variable(d,14,emission);variable(d,25,*scroll)
 return bytes(d)
def shellmat(textures):
 d=bytearray(get(R,'5636')[0]);put(d,152,'4Q',*textures)
 variable(d,0,.32);variable(d,8,9.)
 return bytes(d)
