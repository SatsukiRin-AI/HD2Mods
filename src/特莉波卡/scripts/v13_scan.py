from pathlib import Path
import struct
def u(b,i):return struct.unpack_from('<I',b,i)[0]
def q(b,i):return struct.unpack_from('<Q',b,i)[0]
lookup={}
for p in Path('tools/HD2SDK-AQ-Edition/hashlists').glob('*.txt'):
 if p.name not in ['shadervariables.txt','texturetypes.txt']:continue
 for l in p.read_text(encoding='utf8').splitlines():
  try:n,h=l.split();lookup[int(h,16)]=n
  except:pass
def fields(b):
 t=u(b,64);n=u(b,104);a=136+t*12
 return [lookup.get(u(b,136+i*4),hex(u(b,136+i*4))) for i in range(t)],{lookup.get(u(b,j+8),hex(u(b,j+8))):a+20*n+u(b,j+12) for j in range(a,a+n*20,20)}
def scan(path):
 b=path.read_bytes()
 for i in range(u(b,8)):
  v=struct.unpack_from('<7Q6I',b,72+u(b,4)*32+i*80)
  if v[1]==0xEAC0B497876ADEDF:yield v,b[v[2]:v[2]+v[7]]
if __name__=='__main__':
 seen=set()
 for p in Path('build/stock_archives').glob('????????????????'):
  for v,b in scan(p):
   t,d=fields(b)
   if tuple(d) in seen:continue
   seen.add(tuple(d))
   if len(t)<=8 and ('Albedo' in t or any('Emiss' in s for s in t)):print(hex(v[0]),hex(q(b,24)),v[9],t,list(d)[:13])
