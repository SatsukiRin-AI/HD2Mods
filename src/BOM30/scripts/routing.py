from banks import *
def graph(d):
 m=media(d);source={id:i for i,(id,b) in enumerate(m)}
 obs={oid:(typ,payload)for typ,oid,payload in objects(d)}
 def find(oid,seen):
  if oid in seen or oid not in obs:return []
  seen.add(oid)
  typ,b=obs[oid]
  if typ==2:return [source.get(u(b,5)[0],-1)]
  if typ==3:return find(u(b,2)[0],seen)
  if typ==4:ids=u(b,1 if d[16:20]==b'BKHD' else 4,b[0])
  else:ids=[i for i,(k,v) in obs.items() if k in [2,5,6,7,9] and len(v)>=30 and u(v,(26 if d[16:20]==b'BKHD' else 21) if k==2 else (8 if d[16:20]==b'BKHD' else 7))[0]==oid]
  return sum([find(i,seen)for i in ids],[])
 result={}
 for oid,(typ,b) in obs.items():
  if typ==4:
   ids=u(b,1 if d[16:20]==b'BKHD' else 4,b[0]);result[oid]=[]
   for i in ids:
    k,v=obs[i]
    result[oid].append((i,u(v,2)[0],v[:2].hex(),find(i,set())))
 return result
if __name__=='__main__':
 for name,d in banks():
  m=media(d)
  print(name)
  if name=='hd2':
   print(*graph(d).items(),sep='\n')
   for k,i,b in objects(d):
    if k==2:
     print(i,next(j for j,(x,y)in enumerate(m)if x==u(b,5)[0]),u(b,9)[0],u(b,26)[0],b[:16].hex())
   continue
  g=graph(d);json.dump(g,open(A/(name+'.json'),'w'))
  print([(i,[(j,[x for x in a])for _,j,_,a in l]) for i,l in g.items() if any(x>=0 and durations(m[x][1])>6.1 for _,_,_,a in l for x in a)][:16])
