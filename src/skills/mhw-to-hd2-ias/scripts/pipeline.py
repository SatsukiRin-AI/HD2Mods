from pathlib import Path
import sys,os,json,shutil,zipfile,re,hashlib,subprocess
A=Path(os.environ.get('MHW_IAS_HOME',r'D:\workspace\MHW-IAS'))
S=A/'snow/scripts'
W=A/'Worker'
def put(p,s):
 p.write_text(s,encoding='utf8')
def read(p):return p.read_text(encoding='utf-8-sig')
def prepare(src,target,name):
 assert re.fullmatch('[a-zA-Z0-9_-]+',name)
 desc=json.loads((W/'converter/examples/stock_catalog.json').read_bytes())['stock_descriptions']
 def lookup(domain):
  item,=[x for x in desc if x.get('domain')==domain and x['display_name'].split()[0].replace('-','').lower()==target.replace('-','').lower() and x['mode']=='BASE']
  return item
 body,head=map(lookup,['body','helmet'])
 job=A/'jobs'/name
 job.mkdir(parents=True)
 for folder in ['analysis','build','scripts','dist','source_manuka']:(job/folder).mkdir()
 with zipfile.ZipFile(src) as z:
  for info in z.infolist():
   if Path(info.filename).suffix.lower() in ['.mod3','.mrl3','.ctc','.ccl','.tex','.evhl']:
    z.extract(info,job/'source_manuka')
 models=list((job/'source_manuka').rglob('*.mod3'))
 assert sorted(x.parents[1].name for x in models)==['arm','body','leg','wst'],models
 suffix,={re.search(r'(\d+_\d+)$',x.stem)[1] for x in models}
 config=dict(body=body,head=head,name=name,src=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),suffix=suffix)
 put(job/'job.json',json.dumps(config,ensure_ascii=False,indent=2))
 print(config)
 return job
def generate(job):
 c=json.loads((job/'job.json').read_bytes())
 name=c['name'];suffix=c['suffix']
 for file in ['native_stock','mhw_mod3','blender_import_manuka','blender_dump_mrl3','blender_build_ias','blender_adjust_ground','blender_v10','blender_export_ias_v10','blender_export_head_v10','build_offline_stock','extract_stock_archives','convert_textures','pack_model','pack_skeleton','convert_ias','build_material_patch','v11_resources','v11_check','v13_scan','append_stock_units','lua_table']:
  s=read(S/(file+'.py')).replace(r'D:\workspace\manuka_ias_adaptation',str(job)).replace(r'D:\workspace\ias-analysis\Worker',str(W))
  s=s.replace('ROOT / "tools"',repr_path(A/'tools')).replace("root/'tools'",repr_path(A/'tools')).replace('ROOT / "reference_sr24"',repr_path(A/'snow/reference_sr24')).replace('ROOT / "analysis" / "sr24_entries"',repr_path(A/'snow/analysis/sr24_entries'))
  s=s.replace('026_0000',suffix).replace('.split("026")',f'.split("{suffix.split("_")[0]}")').replace('manuka_source_physics.blend','manuka_source.blend')
  s=s.replace('bbbb8499544b83ef',c['body']['archive']).replace('8517a93d6e19a56e',c['head']['archive']).replace('a45385cd',c['body']['appearances'][0])
  s=s.replace('content/manuka/',f'content/{name.lower()}/').replace('manuka-ias-sr24','ias-'+name)
  if file=='blender_dump_mrl3':s=s.replace('if material.name.startswith("Ch_Standard_Mt__")','')
  if file=='blender_build_ias':
   s=s.replace('        path = next((ROOT / "source_manuka")','        if not list((ROOT / "source_manuka").rglob(f"f_{part}'+suffix+'.ctc")): continue\n        path = next((ROOT / "source_manuka")')
  if file=='extract_stock_archives':s=re.sub('ARCHIVES = .*','ARCHIVES = '+repr((c['body']['archive'],c['head']['archive'])),s)
  if file=='convert_textures':s=s.replace('name.lower()}','name.lower()}')
  if file=='pack_model':s=re.sub('        "Description": .*','        "Description": "MHW IAS independent rig",',s)
  put(job/'scripts'/(file+'.py'),s)
def repr_path(p):return 'Path(r"'+str(p)+'")'
def run(job,*args):
 for step in args:
  f=job/'scripts'/(step+'.py')
  cmd=[sys.executable,str(f)]
  if step.startswith('blender_'):cmd=[str(A/'Blender/blender.exe'),'-b','--factory-startup','--python-exit-code','1','-P',str(f)]
  print(step,flush=True)
  with (job/'analysis'/(step+'.log')).open('w',encoding='utf8') as log:
   subprocess.run(cmd,cwd=job,stdout=log,stderr=subprocess.STDOUT,check=True,env=dict(os.environ,TEMP=str(job/'build'),TMP=str(job/'build'),PYTHONUTF8='1'))
if __name__=='__main__':
 if sys.argv[1]=='prepare':
  job=prepare(Path(sys.argv[2]).resolve(),sys.argv[3],sys.argv[4]);generate(job)
 else:
  job=A/'jobs'/sys.argv[1]
  run(job,*sys.argv[2:])
