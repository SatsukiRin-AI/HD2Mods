import numpy as np,struct,json,zipfile
from pathlib import Path
def u(d,i,n=1):return struct.unpack_from('<%dI'%n,d,i)
def f(d,i,n=1):return np.round(struct.unpack_from('<%df'%n,d,i),4)
def rows(d):
 t,c=u(d,4,2)
 return [struct.unpack_from('<7Q6I',d,72+t*32+i*80) for i in range(c)]
def parts(d,g):
 return {('%016x'%r[0],'%016x'%r[1]):(d[r[2]:r[2]+r[7]],g[r[4]:r[4]+r[9]]) for r in rows(d)}
z=zipfile.ZipFile(next(Path('reference').glob('*.zip')))
main='56a8b880459834b5'
def ref(k):
 fn='0/'+k+'.patch_0'
 return parts(z.read(fn),z.read(fn+'.gpu_resources'))
R=ref(main)
S=parts(Path('stock/'+main).read_bytes(),Path('stock/'+main+'.gpu_resources').read_bytes())
def get(a,h,l=None):
 return next(v for (k,t),v in a.items() if k.startswith(h) and (l is None or len(v[0])==l))
def offsets(d,i):
 p=u(d,i)[0]
 return [p+n for n in u(d,p+4,u(d,p)[0])] if p else []
def info(d,g):
 print(u(d,40,20))
 for p in offsets(d,92):
  print('stream',p,u(d,p+352,2),u(d,p+392,2),u(d,p+416,4),[u(d,p+8+j*20,3) for j in range(u(d,p+328)[0])])
 for p in offsets(d,100):
  print('mesh',p, f(d,p+8,8), u(d,p+48,4),f(d,p+64,10),u(d,p+104,2),u(d,p+120,2),[u(d,p+u(d,p+124)[0]+j*24,6) for j in range(u(d,p+120)[0])])
 for p in offsets(d,88):
  n,m,r,s=u(d,p,4)
  print('bones',p,u(d,p+r,n),[u(d,p+s+o,c) for o,c in (u(d,p+s+4+j*8,2) for j in range(u(d,p+s)[0]))])
 print(g[:80].hex(' '))
if __name__=='__main__':
 for a,h,l in [(S,'d163',13680),(R,'554a',1392)]: info(*get(a,h,l))
 print(get(S,'d163',285)[0])
 for h in ['b8bf','6c70','421b','00ac']:
  d=get(S,h)[0];print(h,u(d,0,6),d[:70].hex())
 for k in [main,'9ba626afa44a3aa3']:
  d=z.read('0/'+k+'.patch_0');print(k,d[:72].hex(),[struct.unpack_from('<QQQII',d,72+i*32) for i in range(u(d,4)[0])])
  for r in rows(d):
   if r[7]!=1392: print('%016x %016x'%(r[0],r[1]),*r[2:])
 for fn in Path('src').glob('*.glb'):
  d=fn.read_bytes(); j=json.loads(d[20:20+u(d,12)[0]])
  for m in j['meshes']:
   p=m['primitives'][0];a=j['accessors'][p['attributes']['POSITION']];print(m['name'].split('Sub_')[-1],a['count'],np.round(a['min'],1),np.round(a['max'],1))
