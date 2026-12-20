from model import *
def image(stem):
 d=next(Path('src/rgba').glob('*'+stem+'.dds')).read_bytes()
 return np.frombuffer(d,'u1',offset=148).reshape(*u(d,12,2),4).astype('f4')
def rgba(col,alpha):
 a=np.asarray(alpha);c=np.broadcast_to(np.asarray(col),(*a.shape,3))
 return np.clip(np.concatenate([c,a[...,None]],-1),0,255).astype('u1')
def texture(img,linear=False):
 d=bytearray(get(R,'4c65')[0]);h,w=img.shape[:2]
 put(d,204,'3I',h,w,4*w);put(d,220,'I',max(h,w).bit_length())
 put(d,320,'I',28 if linear else 29)
 data=[]
 while True:
  data.append(img.tobytes())
  if h==w==1:break
  if h==1:img=np.repeat(img,2,axis=0)
  if w==1:img=np.repeat(img,2,axis=1)
  h=max(1,h//2);w=max(1,w//2)
  img=((img[::2,::2].astype('u2')+img[1::2,::2]+img[::2,1::2]+img[1::2,1::2]+2)//4).astype('u1')
 return bytes(d),b''.join(data)
def atlas(id):
 safi=id=='em104'
 rgb=np.zeros((2048,2048,4),'u1')
 tint=np.array([1.52,1.16,1.08] if safi else [1.07,1.15,1.51])
 for i,name in enumerate(['','wing_','eye_']):
  raw=image(id+'_00_'+name+'BML')
  a=raw[:,:,3];c=raw[:,:,:3]
  adj=c*tint+([13,2,4] if safi else [4,6,13])
  if i==2:
   adj=c*2.3+[60,34,3];rgb[1024:1536,:512]=rgba(adj,a)[::2,::2]
  else:rgb[:1024,i*1024:i*1024+1024]=rgba(adj,a)
 gold=[252,198,119] if safi else [150,202,255]
 rgb[1024:,512:1024]=[*gold,255]
 Y,X=np.mgrid[0:512,0:1024]/512
 vein=np.power(.5+.5*np.cos(X*24*pi+4*np.sin(Y*3)),7)
 base=(.68+.32*np.sin(pi*Y*.8)+.055*vein)
 rgb[1024:1536,1024:]=rgba(base[:,:,None]*[238,246,255],Y*0+255)
 # diamond fret, transparent between etched strokes. Preserve negative space at small mips.
 arch=np.abs(np.sin(24*pi*X+2*np.sin(Y*6))*np.sin(12*pi*Y))
 cover=(arch<.046)|(abs(Y-.08)<.006)|(Y>.923)
 rgb[1536:,1024:]=rgba([194,230,255],cover*255)
 albedo=rgb.copy();albedo[:,:,3]=0
 emissive=rgb[::2,::2].copy();emissive[:512,:,:3]//=7
 emissive[512:,:,:3]//=4;emissive[512:,256:512,:3]//=2
 emissive[:,:,3]=100
 clip=np.repeat(rgb[:,:,3,None],4,axis=2)
 normal=np.full((16,16,4),[128,128,255,142],'u1')
 return rgb,albedo,emissive,clip,normal
def fxmaps(safi):
 y,x=np.mgrid[:512,:512]/512.
 def noise(n,seed):
  grid=np.random.default_rng(seed).random((n,n));i=(x*n).astype(int);j=(y*n).astype(int)
  s=x*n-i;t=y*n-j
  return (1-t)*((1-s)*grid[j,i]+s*grid[j,(i+1)%n])+t*((1-s)*grid[(j+1)%n,i]+s*grid[(j+1)%n,(i+1)%n])
 n=.56*noise(8,1)+.29*noise(18,3)+.15*noise(48,9)
 ice=image('ice1_02_BML')[:,:,2]/255;lava=image('lava2_01_BML')[:,:,0]/255
 dragon=image('em104_000_BM')[:,:,1]/255 if safi else image('em050_700_BML')[:,:,2]/255
 light=image('light_017_BM')[:,:,3]/255
 hot=np.array([74,227,255] if safi else [255,107,48])
 cool=np.array([28,55,244] if safi else [115,193,255])
 k=(.5+.5*np.cos(x*4*pi+n*7+dragon*2))[...,None]
 mix=hot*k+cool*(1-k)
 # Translucent wake with white-hot contour and tongues.
 h=(.15+.68*n+.18*dragon)
 ridge=np.exp(-((y-.26)/.038)**2)
 tongues=np.maximum(0,1-y/h)**1.6
 a=(.65*ridge+(.28+.53*dragon)*tongues+.12*np.exp(-((y-.3)/.21)**2))*np.clip(y*14,0,1)
 wake=rgba(mix+ridge[...,None]*120,238*a)
 r=np.hypot(x-.5,y-.5)*2
 spark=np.maximum(0,1-r)**2
 core=rgba(hot+(np.exp(-r*6)*185)[:,:,None],255*np.maximum(spark,np.minimum(light,.8)*np.maximum(0,1-r)))
 fissure=(np.clip(lava*2.5+ice*.24,0,1) if not safi else np.clip(dragon**2+.18*ice,0,1))
 field=rgba(mix+fissure[...,None]*95, np.sin(y*pi)**.5*(22+155*fissure+55*np.maximum(0,n-.45)))
 plume=np.clip((n+.19*dragon-.26)*1.7,0,1)
 blast=rgba(mix+np.power(plume,3)[...,None]*150,plume*200*np.sin(pi*y)**.7)
 return dict(wake=wake,field=field,core=core,blast=blast,bolt=rgba(hot+(190*np.exp(-((y-.5)/.08)**2))[...,None],255*np.exp(-abs(y-.5)*8)))
