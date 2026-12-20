"""Build the BOM30 high throw from the stock player animation archive."""
import argparse
import hashlib
import json
import struct
import zipfile
from pathlib import Path

import numpy as np

ARCHIVE = '18235e0c9ec0e636'
TOC = ARCHIVE + '.patch_0'
AVATAR = 0x4d1c334d294dfa97
ANIM = 0x931e336d7646cc26
CLIPS = {0x7d4eb218add66e07, 0xc2c1005acd104f3c}
SOCKET = 19  # attach_hand_l
META = Path(__file__).resolve().with_name('manifest.json')

def u(d,i,n=1):return struct.unpack_from('<%dI'%n,d,i)
def f(d,i,n=1):return np.round(struct.unpack_from('<%df'%n,d,i),4)
def rows(d):
 t,c=u(d,4,2)
 return [struct.unpack_from('<7Q6I',d,72+t*32+i*80) for i in range(c)]

def scan(a):
 n=u(a,4)[0];c,e=u(a,16,2)
 pos=26+(c+e)*8;end=pos+2*((3*n+15)//16)
 bits=int.from_bytes(a[pos:end],'little')
 cur=end+4*c
 for j in range(n):
  m=bits>>j*3
  cur+= (6 if m&1 else 12)+(4 if m&2 else 16)+(6 if m&4 else 12)
 while cur<len(a):
  x,y,t=struct.unpack_from('<BBH',a,cur);typ=y>>6;bone=(x>>4)+((y&63)<<4)
  if not typ:
   if x==3:break
   if x not in [2,4,5,6] or y:raise ValueError
   bone=u(a,cur+2)[0];t=f(a,cur+6)[0]
   yield cur,x,bone,t
   cur+={2:10,4:22,5:26,6:22}[x]
  else:
   yield cur,typ,bone,t*.001
   cur+=8 if typ==3 else 10

def load_rig(data):
    global unit, bones, parents, tracks, NODE, PARENT
    rig = {r[1]:data[r[2]:r[2]+r[7]] for r in rows(data) if r[0]==AVATAR}
    unit = rig[0xe0a48d0be9a7453f]
    sk = rig[0x18dead01056b72e9]
    nn=u(unit,52)[0]
    nc=u(unit,nn)[0]
    bones=nn+16
    nodes=u(unit,bones+nc*132,nc)
    parents=[i>>16 for i in u(unit,bones+nc*128,nc)]
    tracks=[nodes.index(x) for x in u(sk,32,u(sk,0)[0])]
    NODE = tracks[SOCKET]
    PARENT = parents[NODE]
    assert nodes[NODE]==0x4194399d and PARENT==tracks[16]

def vec(a,p):
    return (np.array(struct.unpack_from('<3H',a,p))-32767)/3276.7
def quat(a,p):
    k=u(a,p)[0]
    xyz=[(((k>>s)&1023)-512)*.75/512 for s in (2,12,22)]
    return np.roll([np.sqrt(1-np.dot(xyz,xyz)),*xyz],k&3)
def rot(q):
    x,y,z,w=q/np.linalg.norm(q)
    return np.array([[1-2*y*y-2*z*z,2*x*y+2*w*z,2*x*z-2*w*y],
                     [2*x*y-2*w*z,1-2*x*x-2*z*z,2*y*z+2*w*x],
                     [2*x*z+2*w*y,2*y*z-2*w*x,1-2*x*x-2*y*y]])
def at(keys,t):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            if len(x)==4 and x@y<0:y=-y
            return x+(y-x)*((t-a)/(b-a)) if b>a else y
    return keys[-1][1]
class Pose:
    def __init__(self,a):
        assert u(a,4)[0]==91 and u(a,16,2)==(0,0)
        self.length=struct.unpack_from('<f',a,8)[0]
        self.keys={}
        p=62
        bits=int.from_bytes(a[26:62],'little')
        for j,node in enumerate(tracks):
            for ch,decode,nfloat in [(0,vec,3),(1,quat,4),(2,vec,3)]:
                if bits & 1:
                    v=decode(a,p);p+=4 if ch==1 else 6
                else:
                    v=np.frombuffer(a,'<f4',nfloat,p);p+=4*nfloat
                bits>>=1
                self.keys[node,ch]=[(0,v)]
        assert next(scan(a),(p,))[0]==p
        for p,ty,k,t in scan(a):
            if ty==2 and a[p]==2:continue
            if ty>=4:
                v=np.frombuffer(a,'<f4',4 if ty==5 else 3,p+10)
                ch=ty-4
            else:
                ch={2:0,3:1,1:2}[ty]
                v=(quat if ch==1 else vec)(a,p+4)
            self.keys[tracks[k],ch].append((float(t),v))
    def world(self,t):
        result=[]
        for i,parent in enumerate(parents):
            m=np.eye(4)
            if (i,0) in self.keys:
                pos,q,sc=[at(self.keys[i,c],t) for c in range(3)]
                m[:3,:3]=rot(q)*sc[:,None]
                m[3,:3]=pos
            else:
                v=np.frombuffer(unit,'<f4',15,bones+i*64)
                m[:3,:3]=v[:9].reshape((3,3))*v[12:,None];m[3,:3]=v[9:12]
            result.append(m@result[parent] if i else m)
        return np.array(result)

def smooth(x):
    x=min(1.,max(0.,x))
    return x*x*(3.-2.*x)

LEFT_DEG=30.
FORWARD=np.array([-np.sin(np.deg2rad(LEFT_DEG)), np.cos(np.deg2rad(LEFT_DEG)), 0.])

def aim(t,end,height=20.):
    # Delay until after the normal 50 ms blend. Do not sweep the heading
    # from a wide angle to a narrow one while the hand is moving.
    distance=50.*smooth((t-.120)/.100)*smooth((end-t)/(end-.460))
    z=height*smooth((t-.090)/.080)*smooth((end-t)/(end-.510))
    return distance*FORWARD+np.array([0.,0.,z])

def series(a):
    """Return the decoder preload time and original bytes of each key."""
    keys=list(scan(a))
    prev={}
    for i,(p,ty,k,t) in enumerate(keys):
        assert ty in (1,2,3,4) and a[p]!=2
        end=keys[i+1][0] if i+1<len(keys) else len(a)//2-6
        assert end-p=={1:10,2:10,3:8,4:22}[ty]
        ch=2 if ty==4 else ty
        hist=prev.setdefault((ch,k),[0,0])
        ms=round(t*1000)
        assert ms>hist[1]
        yield hist.pop(0),ch,k,ms,a[p:end]
        hist.append(ms)

def header(a):
    size=len(a)//2
    assert a[:12]==a[size:size+12] and a[16:size]==a[size+16:]
    assert u(a,12)[0]==len(a) and u(a,size+12)[0]==0
    assert a[-6:]==struct.pack('<HI',3,size-4)
    return a[:12]+bytes(4)+a[16:next(scan(a))[0]]

def remap(a,step=4):
    pose=Pose(a)
    keys=list(series(a))
    assert keys==sorted(keys,key=lambda x:x[0])
    orig=[ms for _,ch,k,ms,_ in keys if (ch,k)==(2,SOCKET)]
    untouched=[x for x in keys if x[1:3]!=(2,SOCKET)]
    end=orig[-1]
    # Break the interpolation at parent key times, particularly the fast wrist turn.
    chain=set()
    node=PARENT
    while node:
        chain.add(node)
        node=parents[node]
    breaks={ms for _,ch,k,ms,_ in keys if ch in (1,3) and tracks[k] in chain and 35<ms<end}
    times=sorted(set(orig).union(breaks,range(35,end,step),range(210,361,2),[165,460],range(90,221,2),[510]))
    insert=next(i for i,x in enumerate(keys) if x[1:3]==(2,SOCKET))
    edited=[]
    old=[0,0]
    for ms in times:
        t=ms/1000.
        parent=pose.world(t)[PARENT,:3,:3]
        target=aim(t,end/1000.)
        delta=target@np.linalg.inv(parent)
        pos=at(pose.keys[NODE,0],t)+delta
        new=struct.pack('<HIf3f',4,SOCKET,t,*pos)
        edited.append((old.pop(0),2,SOCKET,ms,new))
        old.append(ms)
    # Native ordering is by the time of the second preceding key per channel.
    untouched[insert:insert]=edited
    untouched.sort(key=lambda x:x[0])
    half=header(a)+b''.join(x[-1] for x in untouched)+b'\x03\x00'
    half+=struct.pack('<I',len(half))
    data=bytearray(half*2)
    struct.pack_into('<I',data,12,len(data))
    return bytes(data)

def patch(src, records):
    head=bytearray(src[:72])
    struct.pack_into('<II',head,4,1,len(records))
    head.extend(struct.pack('<3Q2I',0,ANIM,len(records),16,64))
    base=len(head)+80*len(records)
    body=bytearray()
    for idx,(r,clip) in enumerate(records,1):
        body.extend(bytes(-(base+len(body))%16))
        head.extend(struct.pack('<7Q6I',r[0],ANIM,base+len(body),0,0,r[5],r[6],len(clip),0,0,16,64,idx))
        body.extend(clip)
    assert len(head)==base
    return bytes(head+body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock', type=Path, help='Extracted stock archive ' + ARCHIVE)
    parser.add_argument('--out', type=Path, default=Path('dist'))
    args = parser.parse_args()
    data = args.stock.read_bytes()
    if hashlib.sha256(data).hexdigest() != '5430010f7dcdd7080fcadb2b12a243819280e076f6281ee5b9d6e32ce99645c3':
        raise SystemExit('Stock data has changed. Check the rig and animation layout before rebuilding.')
    load_rig(data)
    clips = [r for r in rows(data) if r[1]==ANIM and r[0] in CLIPS]
    assert len(clips)==2 and {r[0] for r in clips}==CLIPS
    records=[]
    for row in clips:
        clip=data[row[2]:row[2]+row[7]]
        edited=remap(clip)
        assert header(edited)==header(clip)
        other=lambda a: [key for key in series(a) if key[1:3]!=(2,SOCKET)]
        assert other(clip)==other(edited)
        records.append((row,edited))
    blob=patch(data,records)
    manifest=META.read_text(encoding='utf-8').encode('utf-8')
    args.out.mkdir(parents=True,exist_ok=True)
    output=args.out/(json.loads(manifest)['Name']+'.zip')
    with zipfile.ZipFile(output,'w') as z:
        # Arsenal scans the root for packages without manifest options.
        for path, payload in [(TOC,blob),(TOC+'.gpu_resources',b''),(TOC+'.stream',b''),('manifest.json',manifest)]:
            z.writestr(zipfile.ZipInfo(path,(2026,12,21,0,0,0)),payload,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and z.read(TOC)==blob
    print('PATCH',hashlib.sha256(blob).hexdigest())
    print('ZIP  ',hashlib.sha256(output.read_bytes()).hexdigest(),output)

if __name__=='__main__':
    main()
