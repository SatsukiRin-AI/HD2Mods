from pipeline import *
import struct,uuid
def start(name):
 job=A/'jobs'/name
 os.chdir(job)
 sys.path.insert(0,str(job/'scripts'))
 c=json.loads(Path('job.json').read_bytes())
 cfg=json.loads(Path('profile.json').read_bytes())
 title=c['body']['display_name']+' '+cfg['title']+' IAS'
 os.environ.update(IAS_OUTPUT_DIRS='v10_body,v10_head',IAS_MODEL_NAME=title,IAS_PROJECT_ID=c['body']['appearances'][0]+'0'*24,IAS_MODEL_FILENAME='model.zip',IAS_SKELETON_FILENAME='rig.hd2irpack.zip',IAS_OUTPUT_FILENAME='converted.zip',IAS_STOCK_FILENAME=str(job/'build/offline_stock_tg122.iasstock'))
 return job,c,cfg
def materials(job,c,cfg):
 from v11_resources import unpack,pack,suffixes,TEXTURE,MATERIAL
 from convert_textures import murmur64
 with zipfile.ZipFile(Path(os.environ.get('IAS_BASE_PACKAGE',Path(__file__).resolve().parents[4]/'IAS/特莉波卡_v8_RS-89_IAS.zip'))) as z:
  orig={r[0]:r for r in unpack(*(z.read('Addon/9ba626afa44a3aa3.patch_0'+s) for s in suffixes))}
 mats=json.loads(Path('analysis/v10_export_results.json').read_bytes())['materials']
 mapping=json.loads(Path('mapping.json').read_bytes())
 tex={r['name']:int(r['id'],16) for r in json.loads(Path('analysis/texture_conversion.json').read_bytes())}
 rows={}
 ns=c['name'].lower()
 def add(row):rows[row[:2]]=row
 basic=orig[0x10f7d769473eb936][2]
 neutral=[]
 for kind,pos in [('mra',148),('normal',164)]:
  ref=orig[struct.unpack_from('<Q',basic,pos)[0]]
  ident=murmur64(f'content/{ns}/textures/neutral_{kind}'.encode())
  add((ident,*ref[1:]));neutral.append(ident)
 for key,m in mapping.items():
  n=m['base'];tid=tex[n];skin=cfg.get('skin',{}).get(n)
  stem=Path(f'build/resources/textures/{tid:016x}.texture')
  toc=bytearray(stem.read_bytes())
  if skin is not None and struct.unpack_from('<I',toc,320)[0]==99:struct.pack_into('<I',toc,320,98)
  add((tid,TEXTURE,bytes(toc),Path(str(stem)+'.gpu_resources').read_bytes(),b''))
  b=bytearray(basic if skin is None else orig[0xe3954df6111becdb][2])
  if skin is not None:struct.pack_into('<f',b,312,float(skin))
  add(orig[struct.unpack_from('<Q',b,24)[0]])
  struct.pack_into('<3Q',b,148,neutral[0],tid,neutral[1])
  add((int(mats[key],16),MATERIAL,bytes(b),b'',b''))
 for s,blob in zip(suffixes,pack(rows.values())):
  Path('build/v10_body/'+c['body']['archive']+'.patch_1'+s).write_bytes(blob)
 run(job,'pack_model','pack_skeleton')
if __name__=='__main__':
 job,c,cfg=start(sys.argv[1])
 if 'pack' in sys.argv:materials(job,c,cfg)
 if 'convert' in sys.argv:run(job,'convert_ias')
