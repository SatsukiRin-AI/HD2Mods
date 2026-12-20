from routing import *
def cues(dr):
 b=next(Path('src/audio').rglob(dr+'.wwev')).read_bytes()
 out=[]
 for n,d in banks():
  if not n.startswith(dr):continue
  m=media(d)
  for i,actions in graph(d).items():
   for match in re.finditer(re.escape(struct.pack('<I',i)),b):
    p=match.start()
    id,dist=struct.unpack_from('<HH',b,p-4)
    idx=list(dict.fromkeys(j for a,t,op,li in actions if op=='0304' for j in li))
    out.append((p,id,dist,n[-2:],idx,[durations(m[j][1])for j in idx],i))
 return sorted(out)
if __name__=='__main__':
 for dr in ['em104','em050']:
  c=cues(dr)
  Path('work/audio/'+dr+'.txt').write_text('\n'.join('%5d %5d %4d %s %s %s %d'%r for r in c))
  print(dr,len(c))
  for p,id,di,n,idx,t,i in c:
   if n=='se' and idx and (max(t)>5.1 or di>=500) and len(idx)<15:print(p,id,di,idx,t)
