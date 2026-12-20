from particles import *
from collections import Counter
import re
A=Path('work/audio')
D=get(S,'f425',2224338)[0]
REF=get(R,'f425',2250242)[0]
def media(d):
 p=d.index(b'DIDX')
 q=d.index(b'DATA')+8
 return [(i,d[q+o:q+o+n])for i,o,n in struct.iter_unpack('<III',d[p+8:p+8+u(d,p+4)[0]])]
def objects(d):
 p=d.index(b'HIRC')+8
 total=u(d,p)[0];p+=4
 for i in range(total):
  k=d[p];n,id=u(d,p+1,2)
  yield k,id,d[p+9:p+5+n]
  p+=5+n
 assert p==len(d)
def extract(name,d):
 (A/name).mkdir(exist_ok=True)
 for i,(id,b) in enumerate(media(d)):
  (A/name/('%03d.wem'%i)).write_bytes(b)
def banks():
 return [(p.stem,p.read_bytes())for p in Path('src/audio').rglob('*.nbnk')]+[('hd2',D)]
def durations(b):
 return round(u(b,44)[0]/u(b,24)[0],2)
if __name__=='__main__':
 for name,d in banks():
  extract(name,d)
  m=media(d);print(name,Counter(k for k,i,b in objects(d)))
  if name!='hd2':
   print(sorted([(durations(b),i)for i,(id,b)in enumerate(m)],reverse=True)[:20]);continue
  rm=dict(media(REF))
  print([(i,id,len(b),durations(b),b[22],rm.get(id)==b)for i,(id,b)in enumerate(m)])
  for k,id,b in objects(d):
   if k!=2:print(k,id,b[:25].hex(),len(b))
  print('first',next(b.hex() for k,id,b in objects(d) if k==2))
