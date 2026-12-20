from v11_resources import *
from collections import Counter
from lua_table import loads
from append_stock_units import extract_table
import sys
stock={}
for arc in ('9ba626afa44a3aa3','41203170aae394c0','fadecbde1e20ad47'):
    data=Path('build/stock_archives/'+arc).read_bytes()
    nt,n=struct.unpack_from('<II',data,4)
    for i in range(n):
        f,t,pos=struct.unpack_from('<3Q',data,72+nt*32+i*80)
        size=struct.unpack_from('<I',data,72+nt*32+i*80+56)[0]
        stock[t,f]=data[pos:pos+size]
pkg=0xAD9C6D9ED1E5E77A
unit=0xE0A48D0BE9A7453F
def deps(b):
    return set(struct.iter_unpack('<QQ',b[16:16+16*struct.unpack_from('<I',b,8)[0]]))
def read(path):
    rows={}
    with ZipFile(path) as z:
        assert z.testzip() is None
        for n in z.namelist():
            if '.patch_' not in n or not n[-1].isdigit():continue
            for row in unpack(*(z.read(n+s) for s in suffixes)):
                f,t,b,g,s=row
                assert (t,f) not in rows
                rows[t,f]=row
                if b'local model={' in b:
                    src=b[8:].decode()
                    rest=loads(extract_table(src,'poseRest'))
                    for k in ('r_hand','r_foot','r_ball','r_toe','l_foot','l_ball','l_toe'):
                        print(k,[round(x,4) for x in rest[k][1]])
                    print('hosts',len(loads(extract_table(src,'nativeMenu'))['hosts']))
    print('stock units overridden',len([k for k in rows.keys() & stock.keys() if k[0]==unit]))
    for k,r in rows.items():
        if k[0]!=pkg:continue
        d=deps(r[2])
        print(hex(k[1]),len(d),'stock',len(deps(stock[k])),'missing',d-rows.keys()-stock.keys(),'dropped',len(deps(stock[k])-d))
    return rows
if __name__=='__main__':read(sys.argv[1])
