import numpy as np,struct,json,sys
from pathlib import Path
import os
sys.path.insert(0,os.environ['IAS_TOOLS'])
from pack_mod import resource_id as rid, STEM
P=Path
def read(b,o,fmt='I'):return struct.unpack_from('<'+fmt,b,o)
def ui(b,o):return read(b,o)[0]
def put(b,o,fmt,*args):struct.pack_into('<'+fmt,b,o,*args)
ref=P('ref/'+STEM).read_bytes()
gpu=P('ref/'+STEM+'.gpu_resources').read_bytes()
rows=json.loads(P('ref.json').read_bytes())['resources']
def get(i):
 r=rows[i];m=r['main_offset'];g=r['gpu_offset']
 return ref[m:m+r['main_size']],gpu[g:g+r['gpu_size']]
u,ug=get(0);bones=get(1)[0]
T,B,S,M,A=[ui(u,i) for i in (52,88,92,100,112)]
d=json.loads(P('vrm.json').read_bytes()); glb=P('flan.vrm').read_bytes();bin=glb[28+ui(glb,12):]
def view(i):
 v=d['bufferViews'][i];o=v.get('byteOffset',0);return bin[o:o+v['byteLength']]
def acc(i):
 a=d['accessors'][i];return np.frombuffer(view(a['bufferView']),{5126:'f',5125:'I',5123:'H'}[a['componentType']]).reshape(a['count'],-1)
ib,faces,crys,pos,nor,uv,j,w=map(acc,range(8))
jn=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
jp=np.linalg.inv(ib.reshape(-1,4,4))[:,3,:3]
