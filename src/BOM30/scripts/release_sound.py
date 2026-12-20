"""Map MHW's EPV sound triggers through WWEV to the underlying Wwise Vorbis clips."""
from cues import *
from model import put
EVENT=2701229814
KEY=('f425681e42571b0f','535a7bd3e650d799')
# Each row corresponds to one play action in the Stoneburner detonation.
# (MHW cue, media index in the original bank, HD2 delay in ms)
PLAN={
 'em104':[(4807,135,0),(4802,241,780),(4802,33,780),(4802,257,780),
          (4801,332,735),(4802,14,780),(4802,271,780)],
 'em050':[(4404,27,0),(4404,238,68),(4404,254,30),(4414,217,390),
          (4404,272,68),(4404,174,30),(4414,331,390)]}
def source(dr):
 root=Path('src/audio')/dr
 root.mkdir(exist_ok=True)
 for ext in ['epvsp','epv3']:
  dst=root/(dr+'_00.'+ext)
  if not dst.exists():
   raise FileNotFoundError(dst)
 fx=(root/(dr+'_00.epv3')).read_bytes()
 snd=(root/(dr+'_00.epvsp')).read_bytes()
 link={(g,k):(start,stop)for start,stop,g,k,r in struct.iter_unpack('<5I',snd[51:])}
 for fn,group,key,cue in ([('010',2006,0,4807)]if dr=='em104'else[('060',2015,1,4404),('070',2016,1,4414)]):
  assert struct.pack('<H',group)+b'vfx\\efx\\em\\'+dr.encode()+b'\\'+dr.encode()+b'_'+fn.encode() in fx
  assert link[group,key][0]==cue
 d=dict(banks())[dr+'_se']
 c=cues(dr)
 if dr=='em104':
  # 4802 also automates the sustained 4807 star sound on impact.
  g=graph(d)
  targets=lambda code:{t for p,i,di,n,li,l,e in c if i==code for a,t,op,idx in g[e]}
  assert len(targets(4802)&targets(4807))==3
 return d,c
def build_bank(dr):
 d,c=source(dr)
 m=media(d)
 old=media(D)
 ids={id:j for j,(id,w)in enumerate(old)}
 actions=graph(D)[EVENT]
 play=[a for a in actions if a[2]=='0304']
 assert len(play)==7 and len(actions)==9
 replacement={};delays={};log=[]
 for (cue,j,ms),(action,parent,op,indices) in zip(PLAN[dr],play):
  events=[e for p,i,di,n,li,t,e in c if i==cue and n=='se' and j in li]
  assert events and len(indices)==3
  id,w=m[j]
  assert w[20:22]==b'\xff\xff' and u(w,24)[0]==48000 and len(w)==u(w,4)[0]+8
  for x in indices:replacement[old[x][0]]=w
  delays[action]=ms
  log.append(dict(cue=cue,events=events,index=j,source=id,seconds=durations(w),delay_ms=ms,action=action,slots=indices))
 assert len(replacement)==21
 out=bytearray(D[:D.index(b'DATA')+8]);data=bytearray()
 for j,(id,w) in enumerate(old):
  data.extend(bytes(-len(data)%16))
  w=replacement.get(id,w)
  put(out,D.index(b'DIDX')+8+12*j,'3I',id,len(data),len(w))
  data.extend(w)
 put(out,len(out)-4,'I',len(data))
 h=bytearray(D[D.index(b'HIRC'):]);q=12
 for k,i,b in objects(D):
  if k==2 and u(b,5)[0] in replacement:
   sid=u(b,5)[0]
   assert u(b,13)[0]==len(old[ids[sid]][1])
   put(h,q+9+13,'I',len(replacement[sid]))
  if k==3 and i in delays:
   if b[7]==1:
    assert b[8]==0x3a
    put(h,q+9+9,'I',delays[i])
   else:assert b[7]==delays[i]==0
  q+=len(b)+9
 assert q==len(h)
 out+=data+h
 put(out,4,'I',len(out)-16)
 out=bytes(out)
 current=media(out)
 assert len(current)==39 and sum(x!=y for x,y in zip(old,current))==21
 assert all(w==replacement.get(i,dict(old)[i]) for i,w in current)
 assert len(out)==16+u(out,4)[0] and out.index(b'HIRC')==560+len(data)
 for (k,i,b),(t,id,v) in zip(objects(D),objects(out),strict=True):
  assert (k,i)==(t,id)
  if k==2:assert u(v,13)[0]==len(dict(current)[u(v,5)[0]]) and b[:13]+b[17:]==v[:13]+v[17:]
  elif k==3 and i in delays and delays[i]:assert u(v,9)[0]==delays[i] and b[:9]+b[13:]==v[:9]+v[13:]
  else:assert b==v
 return out,log
if __name__=='__main__':
 for dr in PLAN:
  data,log=build_bank(dr)
  print(dr,len(data),[(j['cue'],j['slots'])for j in log])
