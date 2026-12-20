"""Safi'jiiva: layered cobalt vapour, a condensed star, flash, shock front and embers."""
from retract import *
def textures():
 # Periodic noise (all panning materials wrap along U).
 y,x=np.mgrid[:512,:1024].astype('f4')
 y=(y+.5)/512;x=(x+.5)/1024
 rng=np.random.default_rng(104010)
 def noise(n,u=x,v=y):
  cells=rng.random((n,2*n),dtype='f4')
  i=np.floor(u*n*2).astype(int);j=np.floor(v*n).astype(int)
  a=u*n*2-i;b=v*n-j
  a=a*a*(3-2*a);b=b*b*(3-2*b)
  return (1-b)*((1-a)*cells[j%n,i%(n*2)]+a*cells[j%n,(i+1)%(2*n)])+b*((1-a)*cells[(j+1)%n,i%(2*n)]+a*cells[(j+1)%n,(i+1)%(2*n)])
 def sat(a):return np.clip(a,0,1)
 def gauss(a):return np.exp(-a*a)
 def rgb(a,b,s):return np.array(a)+sat(s)[...,None]*(np.array(b)-a)
 warp=noise(5)
 u=x+.055*warp+.033*noise(8)+.02*np.sin(y*8+warp*5)
 cloud=.46*noise(6,u,y)+.28*noise(13,u,y)+.16*noise(26,u,y)+.10*noise(51,u,y)
 shreds=noise(31,u,y*.46)
 micro=image('em104_000_BM')[:,:,1].astype('f4')/255
 micro=np.tile(micro,(1,2))
 filaments=gauss((cloud-.54)*17)
 # A three-lane atlas, all with transparent gutters. The edge follows the fire tips.
 h=.18+.61*noise(7,u,y*.31)+.14*shreds+.1*micro
 fade=sat((h-y)*4)*sat(12*y)*sat(10-10*y)
 line=gauss((y-.19-.09*(cloud-.5))/.085)
 a=fade*(.05+.44*line+.35*sat(3.5*cloud-1.1)+.13*filaments)*sat(1.37-y)
 c=rgb([26,28,119],[66,120,255],cloud*1.85-.51+line*.37)
 c+=sat((cloud-.49)*3+line*.33)[...,None]*[76,63,5]
 edge=rgba(c,255*a)
 ember=gauss((cloud-.6)*12)*(.25+.75*shreds)
 rose=rgba(rgb([105,36,163],[255,125,178],cloud*1.85-.3),210*ember*sat(1-y*1.2)*fade)
 smoke=rgba(rgb([32,32,115],[87,129,243],cloud*1.5-.34),100*sat((cloud-.29)*2.3)*np.sin(y*pi)**1.65)
 # Keep the animated fringe within its own row of a power-of-two texture.
 fringe=np.concatenate([edge,rose[::2],smoke[::2]],axis=0)
 # UV stream down the expanding breath cone and along the blast front.
 crest=gauss((y-.48)*4)
 strands=sat(.12+(cloud-.27)*1.4+.2*filaments+.28*micro)
 breath=rgba(rgb([29,39,160],[123,174,255],(cloud-.25)*1.6+filaments*.14)+
   (crest*filaments)[...,None]*[65,50,0],205*strands*np.sin(y*pi)**.94)
 burn=rgba(rgb([45,43,157],[151,194,255],cloud*1.6-.27)+
  (line*.8+filaments*.25)[...,None]*[99,58,0],235*sat(strands*.83+line*.55)*fade)
 floor=rgba(rgb([33,30,108],[83,118,250],cloud*2-.44)+
  (ember*micro)[...,None]*[160,20,0],np.sin(y*pi)**.65*(20+54*strands+36*micro))
 X=2*x-1;Y=2*y-1;r=np.hypot(X,Y)
 halo=gauss(r*2.35);light=gauss(r*6.5)
 # Thin axial glare over a round white source; no flat white screen overlay.
 rays=gauss(Y*76)*gauss(X*2.25)+gauss(X*98)*gauss(Y*3.9)
 star=rgba(rgb([37,68,238],[194,221,255],light+halo*.27+rays*.63)+
      gauss(r*13)[...,None]*[90,70,0],
      255*sat(gauss(r*11)+.6*light+.24*halo+.5*rays)*sat((1-r)*4))
 return dict(fringe=fringe,breath=breath,burn=burn,pool=floor,star=star)
def prepare():
 for name,tex in textures().items():
  d,g=texture(tex)
  Path('work/raw/sapphire_'+name+'.dds').write_bytes(d[192:]+g)
if __name__=='__main__' and '--prepare' in sys.argv:
 prepare()
 sys.exit()


def shore(i):
 # No rigid bands. The contact seam follows the circle precisely, with
 # scalloped tongues above, soft ground wash below, a few drifting embers.
 a=(i+.5)*pi/8
 anchor=np.array([40*cos(a),40*sin(a),0])
 rng=np.random.default_rng(8104+i);parts=[]
 t=np.linspace(0,1,25)[None,:]
 theta=(t+i)*pi/8
 def strip(r0,r1,z0,z1,lo,hi,repeat,phase=0):
  s=np.array([[0.],[1.]])
  r=r0+(r1-r0)*s;z=z0+(z1-z0)*s
  parts.append(surface((r*np.cos(theta)-anchor[0],r*np.sin(theta)-anchor[1],z),
     ((i+t)*repeat+phase,lo+(hi-lo)*s),both=True))
 # alpha crest is 19% up the texture. Set it close to boot height.
 rise=2.65+.49*np.sin(theta*19)+.76*np.sin(9*theta+.45)+.34*np.sin(theta*42)
 strip(40,40,-.30,rise,.008,.491,1)
 strip(40,37.1,.09,.24,.088,.487,1)
 strip(39.90,39.3,-1.68,1.94,.77,.994,1.5,.32)
 strip(39.93,39.64,-3.4,.27,.017,.493,1.25,.18)
 strip(39.84,39.36,-.22,.57+.31*np.cos(21*theta),.514,.738,1.625,.49)
 # Small local plumes and detached pink sparks, irregular rather than fence posts.
 for j in range(13):
  angle=a+rng.uniform(-.191,.191)
  r=rng.uniform(38.20,39.94)
  tang=np.array([-sin(angle),cos(angle),0])
  base=np.array([r*cos(angle),r*sin(angle),-.12])-anchor
  height=rng.uniform(.37,1.99) if j>4 else rng.uniform(1.9,4.45)
  width=rng.uniform(.17,.78)
  s=np.linspace(0,1,9)[:,None];q=np.array([[-1.,1.]])
  shift=s**1.25*rng.uniform(-.75,.75)+.14*np.sin(s*8)
  v=base+(shift+q*width*(1-.89*s))[...,None]*tang+(height*s)[...,None]*[0,0,1]
  lo,hi=(.52,.74) if j>4 else (.015,.493)
  parts.append(surface(tuple(v.transpose(2,0,1)),(rng.random()+.09*q+.07*s,lo+s*(hi-lo)),both=True))
 for j in range(25):
  q=np.array([[-1.,1.]]);s=q.T
  angle=a+rng.uniform(-.19,.19)
  z=rng.uniform(.35,3.5);r=rng.uniform(37,40)
  w=rng.uniform(.016,.049)
  parts.append(surface((r*cos(angle)-anchor[0]-q*w*sin(angle),r*sin(angle)-anchor[1]+q*w*cos(angle),
       z+2.7*w*s),(rng.random()+q*.002,.546+s*.014),both=True))
 return join(parts),tuple(anchor)

def flare(radius,axis=1,core=.063):
 # A small round centre surrounded by axial diffraction streaks.
 parts=[sphere(radius*core,(0,0,0),lambda u,v:(.5,.5),n=32,m=16)]
 t=np.linspace(-1,1,9)[None,:];s=t.T
 for a in [0,pi/3,2*pi/3]:
  parts.append(surface((radius*t*cos(a),radius*t*sin(a),s*radius*axis),((t+1)/2,(s+1)/2),both=True))
 parts.append(surface((t*radius,s*radius,0),((t+1)/2,(s+1)/2),both=True))
 return join(parts)

def exhale():
 # A narrow bright mouth opens into a ragged, translucent downward cone.
 t=np.linspace(0,1,48)[None,:];s=np.linspace(0,1,45)[:,None]
 parts=[]
 for j in range(3):
  a=t*2*pi+s*(2+j)+2.1*j
  r=(.15+(1.5+j*1.55)*s**.83)*(1+.17*np.sin(5*a+13*s)+.08*np.sin(9*a-10*s))
  z=-s*(32.8+.86*np.sin(a*6)*s)
  parts.append(surface((r*np.cos(a),r*np.sin(a),z),(3*t-1.4*s+j*.23,.02+.96*s),both=True))
 return join(parts)
def plumes():
 rng=np.random.default_rng(4104);parts=[]
 for j in range(88):
  t=np.array([[-1.,1.]])
  s=np.linspace(0,1,10)[:,None]
  a=rng.uniform(0,2*pi);r=rng.uniform(2,37)
  h=rng.uniform(.75,3.6)
  angle=a+.032*s+.018*np.sin(6*s)
  radius=r+1.7*s
  w=t*rng.uniform(.25,1.55)*(1-.7*s)
  parts.append(surface((radius*np.cos(angle)-w*sin(a),radius*np.sin(angle)+w*cos(a),-.17+s*h),
   (rng.random()+t*.14+s*.21,.01+.481*s if j%3 else .51+.226*s),both=True))
 return join(parts)
def column():
 q=np.array([[-1.,1.]])
 s=np.linspace(0,1,17)[:,None]
 parts=[]
 for a in [0,pi/2]:
  w=(.56-.33*s)*q
  parts.append(surface((w*cos(a),w*sin(a),s*33),(.50+q*.45,.5+s*.22),both=True))
 return join(parts)
def shock():
 t=np.linspace(0,1,145)[None,:];s=np.linspace(0,1,19)[:,None]
 a=2*pi*t
 r=40-4*s+np.sin(a*12)*.35*s
 z=-.68+(8+1.2*np.sin(17*a)+1.7*np.cos(9*a))*s
 return surface((r*np.cos(a),r*np.sin(a),z),(t*16+.15*s,s),both=True)
def impact():
 # White pin point, long horizontal light spikes and a scattering of smaller stars
 pieces=[flare(16,.63,.052)]
 rng=np.random.default_rng(109)
 for j in range(20):
  a=rng.uniform(0,2*pi);r=rng.uniform(1.5,12)
  v,t,ix=flare(rng.uniform(.28,1.4),.66,.044)
  pieces.append((v+[r*cos(a),r*sin(a),rng.uniform(.15,1.9)],t,ix))
 return join(pieces)


def replace_safi(items):
 # Keep the V2 private skin, animation and sound routing intact. Rebuild the VFX.
 def handle(key,kind):return ('%016x'%key,'%016x'%types[kind])
 def add(key,kind,d,g=b''):
  uid=int.from_bytes(hashlib.sha256(('Sapphire/v4/'+kind+'/'+key).encode()).digest()[:8],'little')
  assert handle(uid,kind) not in items
  items[handle(uid,kind)]=(d,g)
  return uid
 def get_id(h):
  return next(k for k in items if k[0].startswith(h) and int(k[1],16)==types['particles'])
 aid,bid=get_id('4960'),get_id('381d')
 old=systems(items[aid][0])
 # Preserve original body, wing and texture slots. Prune all obsolete V2 effects.
 keep=set()
 for sy in old[22:24]:
  uid,slot,mid=struct.unpack_from('<QQQ',sy,u(sy,252)[0]+4)
  keep.update([handle(uid,'unit'),handle(mid,'material')])
  texid=struct.unpack_from('<Q',items[handle(mid,'material')][0],140)[0]
  keep.add(handle(texid,'texture'))
 for k in list(items):
  t=int(k[1],16)
  if t==types['animation'] or t==types['particles']:continue
  if t==types['unit'] and k[0].startswith('d163'):keep.add(k)
  if t==types['material'] and len(items[k][0])==480:
   keep.add(k)
   for tid in struct.unpack_from('<4Q',items[k][0],152):keep.add(handle(tid,'texture'))
 for k in list(items):
  if k not in keep and int(k[1],16) in (types['texture'],types['unit'],types['material']):del items[k]
 textures={}
 for key in ['fringe','breath','star','burn','pool']:
  d=Path('work/bc/sapphire_'+key+'.dds').read_bytes()
  assert u(d,128)[0]==99 and u(d,28)[0]==11
  textures[key]=add(key,'texture',get(R,'4c65')[0][:192]+d[:148],d[148:])
 mats={}
 for k,tex,power,pan in [('fringe','fringe',2.8,.108),('breath','breath',1.66,.49),
    ('star','star',6.5,0),('nova','star',10.,0),('burn','burn',3.5,-.25),
    ('pool','pool',1.49,-.076),('ember','fringe',2.45,-.19)]:
  mats[k]=add(k,'material',glowmat(textures[tex],power,(pan,0)))
 units={};armed=[];burst=[]
 def make(name,mesh,style,xyz=(0,0,0),life=None,scale=None,alpha=None):
  if mesh is not None:
   assert name not in units and np.isfinite(mesh[0]).all() and np.isfinite(mesh[1]).all()
   units[name]=add(name,'unit',*skyunit(mesh,mats[style]))
  fx=emitter(units[name],mats[style],xyz,life,scale,alpha)
  (armed if life is None else burst).append(fx)
 edge=[]
 for i in range(16):
  mesh,xyz=shore(i);edge.append(xyz)
  make('shore%d'%i,mesh,'fringe',xyz)
 armed.extend(old[22:24])
 # Blue-white breath ahead of the drop. The small light source sits under the mouth.
 make('breath',exhale(),'breath',(0,0,34.25))
 make('focus',flare(3.2,1.55,.072),'star',(0,0,33.48))
 make('pool',join([ring(.25,13,.1,.15,4),ring(10,29,.17,.14,9),ring(25,39.96,.22,.1,14)]),'pool')
 make('embers',plumes(),'ember')
 make('foot',ring(2,9,-.48,2.15,5,rough=.44),'burn')
 # The air clears. Keep the dragon aloft until after impact.
 for sy in old[22:24]:
  uid,slot,mid=struct.unpack_from('<QQQ',sy,u(sy,252)[0]+4)
  burst.append(emitter(uid,mid,tuple(f(sy,168,3)),1.62,None,[(0,1),(.50,1),(1,0)]))
 make('breath',None,'breath',(0,0,34.25),.26,[(0,1),(1,.12)],[(0,.68),(.52,.15),(1,0)])
 # Off-centre mesh: continuous shrink about a point 24m below the surface.
 # At t=.78 s the star reaches z=.66. Match the flash and wave to that time.
 v,uv,ix=flare(4.25,1.22,.065)
 make('drop',(v+[0,0,57.48],uv,ix),'star',(0,0,-24),.85,
      [(0,1),(.09,.996),(.26,.947),(.49,.836),(.67,.703),(.81,.552),(.918,.429),(1,.427)],
      [(0,.90),(.10,1),(.915,1),(1,0)])
 make('trail',column(),'star',(0,0,.15),1.22,None,
      [(0,0),(.16,.12),(.58,.23),(.64,.72),(.77,.18),(1,0)])
 make('impact',impact(),'nova',(0,0,.65),1.96,
      [(0,.001),(.385,.016),(.402,.38),(.448,1.24),(.52,1.8),(1,2.1)],
      [(0,0),(.375,0),(.398,1),(.485,.92),(.635,.18),(1,0)])
 make('wave',shock(),'burn',(0,0,0),2.64,
      [(0,.003),(.29,.005),(.34,.30),(.42,.80),(.49,1),(.64,1.014),(1,1.03)],
      [(0,0),(.293,0),(.32,1),(.46,.96),(.68,.38),(1,0)])
 make('skywash',sphere(39.7,(0,0,0),lambda t,s:(t*13,s),lo=-.1,n=144,m=32,both=True),
      'breath',(0,0,0),2.3,
      [(0,.002),(.336,.005),(.38,.45),(.52,.96),(.7,1),(1,1.04)],
      [(0,0),(.332,0),(.36,.59),(.53,.36),(.69,.10),(1,0)])
 make('pool',None,'pool',(0,0,0),11.9,None,[(0,.66),(.056,.18),(.08,1),(.28,.86),(.8,.44),(1,0)])
 make('embers',None,'ember',(0,0,0),11.9,None,[(0,.22),(.064,.26),(.10,1),(.35,.87),(.8,.5),(1,0)])
 for i,xyz in enumerate(edge):
  make('shore%d'%i,None,'fringe',xyz,12.1,None,[(0,1),(.057,.53),(.10,1),(.74,.77),(.91,.46),(1,0)])
 a=event(True,armed,True)
 b=event(False,burst,True)
 # Retain moving particles and tint the stock light and cinders to match the reference.
 sy=systems(b)
 for i,p,color in [(7,1464,(185,206,255)),(10,3348,(56,78,184)),(11,3404,(201,69,136))]:
  q=bytearray(sy[i]);put(q,p,'30f',*(color*10));sy[i]=bytes(q)
 q=bytearray(sy[6]);put(q,740+0x1d8,'6f',93,128,255,25,18,74);sy[6]=bytes(q)
 items[aid]=(a,b'')
 items[bid]=(b[:80]+b''.join(sy),b'')
 assert len(sy)<=48
if __name__=='__main__':assemble(True,replace_safi)
