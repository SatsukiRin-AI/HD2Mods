from maps import *
def ring(r1,r2,h1,h2,repeat=12,vertical=False,rough=0):
 t=np.linspace(0,1,241)[None,:];s=np.linspace(0,1,9)[:,None]
 a=t*2*pi
 r=r1+(r2-r1)*s
 h=h1+(h2-h1)*s+rough*(np.sin(a*17+1)+.6*np.sin(a*39)+np.sin(a*7))*s
 return surface((r*np.cos(a),r*np.sin(a),h),(t*repeat,s),both=True)
def boundary(i):
 # Independent local bounding boxes. The origin of each sector is on its arc.
 center=(i+.5)*pi/8
 anchor=np.array([40*cos(center),40*sin(center),0])
 t=np.linspace(0,1,25)[None,:]
 angle=center+(t-.5)*pi/8
 parts=[]
 def strip(r0,r1,z0,z1,v0,v1,reverse=False):
  s=np.array([[0.],[1.]])
  r=r0+(r1-r0)*s
  parts.append(surface((r*np.cos(angle)-anchor[0],r*np.sin(angle)-anchor[1],
    z0+(z1-z0)*s),(.012+t*.976,v0+(v1-v0)*s),flip=reverse))
 for inside in [False,True]:
  r=39.935 if inside else 40.
  # Separate in/out faces, a low flame curtain, two bright sight lines,
  # and an elevated trace that carries across slopes and ridges.
  strip(r,r,-3.0,7.4,0,1,inside)
  for z,width in [(-3.15,.11),(.28,.21),(1.80,.12),(5.55,.085),(8.45,.06)]:
   R=r+(-.018 if inside else .018)
   strip(R,R,z,z+width,.243,.276,inside)
  strip(r,r,-7.5,-3.2,.045,.19,inside)
 strip(40,36.5,.17,.17,.255,1.)
 strip(40,36.5,.12,.12,.255,1.,True)
 return join(parts),tuple(anchor)
def split_sky(dr):
 # Split only on existing texture islands. Preserve all original triangles.
 v,t,ix=dr
 wing=t[:,0]>.5
 assert np.all(wing[ix]==wing[ix[:,0],None])
 for k,mask in [('sky',~wing),('wings',wing)]:
  local=np.cumsum(mask)-1
  yield k,(v[mask],t[mask],local[ix[mask[ix[:,0]]]])
def star(r):
 # Star nucleus, two crossed meridians and a six-ray corona
 pieces=[sphere(r*.24,(0,0,0),lambda u,v:(.49,.49),n=32,m=16)]
 for a in np.arange(3)*pi/3:
  t=np.array([[-1.,1.]])
  s=np.array([[-1.],[1.]])
  pieces.append(surface((r*t*cos(a),r*t*sin(a),r*s),((t+1)/2,(s+1)/2),both=True))
 t=np.array([[-1.,1.]]);s=t.T
 pieces.append(surface((r*t,r*s,0),((t+1)/2,(s+1)/2),both=True))
 return join(pieces)
def streak(path,width):
 path=np.asarray(path);p=path.T
 out=[]
 for a in [0,pi/2]:
  t=np.linspace(0,1,len(path))[None,:];s=np.array([[-1.],[1.]])
  w=s*width*(1-.82*t)
  out.append(surface((p[0]+w*cos(a),p[1]+w*sin(a),p[2]+w*.24),(t,(s+1)/2),both=True))
 return join(out)
def storm(safi,violent=False):
 rng=np.random.default_rng(104 if safi else 50);parts=[]
 for i in range(46 if violent else 19):
  a=rng.uniform(0,2*pi);t=np.linspace(0,1,24)
  r=rng.uniform(2,39)
  if violent:
   R=r*(.35+t*.68)
   z=(t**1.2)*rng.uniform(6,32);width=rng.uniform(.4,1.25)
  else:
   R=r+t*rng.uniform(-4,0);z=t*rng.uniform(1,5);width=.22
  angle=a+(.23*t*t if safi else .05*rng.normal(size=t.shape))
  parts.append(streak(np.stack([R*np.cos(angle),R*np.sin(angle),z],1),width))
 return join(parts)
def breath(safi):
 rng=np.random.default_rng(94)
 parts=[]
 for i in range(10 if safi else 16):
  a=2*pi*i/(10 if safi else 16)
  t=np.linspace(0,1,32);z=t*rng.uniform(4,11)
  r=t*(2+rng.random()*8)
  b=a+t*2.8 if safi else a+.15*rng.normal(size=len(t))
  parts.append(streak(np.stack([r*np.cos(b),r*np.sin(b),z],1),.22 if safi else .38))
 return join(parts)
def fountain():
 t=np.linspace(0,1,81)[None,:];s=np.linspace(0,1,36)[:,None]
 a=2*pi*t+s*2
 r=.45+4*s**4+.32*np.sin(6*a+8*s)
 return surface((r*np.cos(a),r*np.sin(a),31*(1-s)),(t*4,s),both=True)
def curve(d,p,keys):
 assert keys[0][0]==0 and keys[-1][0]==1 and len(keys)<=10
 put(d,p,'20f',*([k[0] for k in keys]+[1e4]*(10-len(keys))+[k[1] for k in keys]+[keys[-1][1]]*(10-len(keys))))
def emitter(unit,mat,pos,life=None,growth=None,opacity=None):
 # Offsets relative to v115 system header (80-byte effect header).
 active=life is None
 d=bytearray(systems(get(R,'4960' if active else '381d')[0])[6 if active else 21])
 offset=u(d,252)[0]
 put(d,offset+4,'Q',unit);put(d,offset+20,'Q',mat)
 put(d,168,'3f',*pos);put(d,184,'f',62.)
 if not active:
  put(d,320,'2f',life,life)
  for p in [0x31c,0x36c]:curve(d,p,growth or [(0,1),(1,1)])
  for p in [0x3d0,0x420]:curve(d,p,opacity or [(0,1),(.68,1),(1,0)])
 return bytes(d)
def event(armed,extra,safi):
 orig=get(S,'4960' if armed else '381d')[0]
 head=bytearray(orig[:80]);sy=systems(orig)
 if not armed:
  # Retain local light, sparks and moving debris. Omit the stock screen flash.
  for i in [1,3,4,5,8,9,12,13,14]:sy[i]=sy[0]
  for i,p in [(7,1464),(10,3348),(11,3404)]:
   d=bytearray(sy[i]);color=([75,221,255] if safi else [255,146,65]) if i==7 else ([33,99,179] if safi else ([173,50,17] if i==10 else [67,125,200]))
   put(d,p,'30f',*(color*10));sy[i]=bytes(d)
  d=bytearray(sy[6]);put(d,740+0x1d8,'6f',*([48,195,255,9,29,67] if safi else [255,150,83,42,19,50]));sy[6]=bytes(d)
 for data in extra:
  d=bytearray(data)
  assert len(d)==(1588 if armed else 1568)
  # Each mesh emitter needs its own system reference, including the burst.
  put(d,500,'I',len(sy))
  sy.append(bytes(d))
 put(head,16,'I',48);put(head,24,'I',len(sy))
 return bytes(head)+b''.join(sy)
def design(safi,dr,make):
 # h is the suspension height of the star immediately under the dragon's jaw
 h=31.5
 sky=list(split_sky(dr))
 anchor=(0,6.05 if safi else 7.1,39.5)
 for i in range(16):
  section,origin=boundary(i)
  make('arc%02d'%i,section,'edge',origin)
 for key,mesh in sky:make(key,mesh,'scales',anchor)
 make('halo',star(4.7 if safi else 3.6),'core',(0,0,h))
 make('draw',breath(safi),'bolt',(0,0,h))
 make('floor',join([ring(1,19,.04,.12,7),ring(19,39.97,.12,.21,14)]),'field',(0,0,0))
 make('wisps',storm(safi),'bolt',(0,0,0))
 make('inner',ring(5,6,-.65,1.8,6,rough=.2),'wake',(0,0,0))
 for key,mesh in sky:make(key,None,'scales',anchor,1.2,None,[(0,1),(.38,1),(1,0)])
 if safi:
  for i in range(5):
   t=.12+i*.155
   make('drop',star(5.6),'core',(0,0,h-28*i/4),.45,None,[(0,1 if not i else 0),(t-.115,1 if not i else 0),(t,1),(t+.22,0),(1,0)])
 else:
  make('column',fountain(),'blast',(0,0,0),1.3,[(0,.3),(.17,1),(.62,1.7),(1,2.2)])
 make('flash',star(24),'core',(0,0,3),1.65,[(0,.15),(.24,.52),(.36,1),(1,.5)],[(0,.22),(.2,.45),(.29,1),(.56,.38),(1,0)])
 make('dome',sphere(40,(0,0,0),lambda t,s:(14*t,s),lo=-.14,n=144,m=40,both=True),'blast',(0,0,0),3.8,
      [(0,.016),(.086,.055),(.17,.64),(.31,.96),(.62,1),(1,1.03)],[(0,.18),(.13,1),(.29,.82),(.51,.33),(1,0)])
 make('wave',ring(36,40,-2,11,18,rough=2.5),'wake',(0,0,0),2.1,
      [(0,.01),(.15,.03),(.26,.42),(.48,.92),(.67,1),(1,1.02)])
 make('eruption',storm(safi,True),'bolt',(0,0,0),2.9,
      [(0,.03),(.11,.07),(.23,.67),(.53,1),(1,1.15)])
 make('after',ring(2,40,-.04,.35,13),'field',(0,0,0),11.8,
      [(0,.07),(.079,1),(1,1)],[(0,.45),(.09,1),(.26,.7),(.8,.45),(1,0)])
 for i in range(16):
  a=(i+.5)*pi/8
  make('arc%02d'%i,None,'edge',(40*cos(a),40*sin(a),0),12.1,None,[(0,1),(.8,.66),(1,0)])
