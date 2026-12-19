"""Run with a fresh job name. Reuse only the named job for explicit recovery."""
from stages import patch,mapping
from pipeline import *
from finish import start,materials
import argparse
here=Path(__file__).resolve().parent
def inspect_ready(job):
 p=job/'analysis/validation.json'
 report=json.loads(p.read_bytes())
 assert Path(report['file']).resolve().parent==job/'dist'
 assert hashlib.sha256(Path(report['file']).read_bytes()).hexdigest()==report['sha256']
 r=subprocess.run([str(W/'runtime/python.exe'),'-B','-X','utf8',str(W/'inspect_inputs.py')],cwd=W,input=json.dumps([report['file']]),text=True,encoding='utf8',capture_output=True,check=True)
 result=json.loads(r.stdout.strip().splitlines()[-1])
 if result.get('kind')!='ready':raise RuntimeError(result)
 report['ias']=result
 put(p,json.dumps(report,ensure_ascii=False,indent=2))
 print(result)
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('source',type=Path)
 ap.add_argument('target')
 ap.add_argument('job')
 ap.add_argument('--profile',type=Path)
 ap.add_argument('--resume',choices=['stock','model','export','pack','convert','validate','inspect'])
 ap.add_argument('--probe',action='store_true')
 args=ap.parse_args()
 assert re.fullmatch('[A-Za-z0-9_-]+',args.job)
 src=args.source.resolve()
 if not args.resume:
  job=prepare(src,args.target,args.job)
  digest=json.loads((job/'job.json').read_bytes())['sha256']
  if args.profile:profile=json.loads(args.profile.read_bytes())
  elif digest=='de41b14937b0a21783e701ab5c440a835de8d12409f0d847e68fe637dad39894':
   profile=json.loads((here.parent/'references/teliboka.json').read_bytes())
  else:profile={'title':args.job,'skin':{}}
  if not re.fullmatch(r'[\w .-]+',profile['title']):raise ValueError('Invalid profile title')
  put(job/'profile.json',json.dumps(profile,ensure_ascii=False))
  (job/'build/stock_archives').mkdir()
  patch(job)
 else:
  job=A/'jobs'/args.job
  saved=json.loads((job/'job.json').read_bytes())
  assert saved['sha256']==hashlib.sha256(src.read_bytes()).hexdigest()
  assert saved['body']['display_name'].split()[0].lower().replace('-','')==args.target.lower().replace('-','')
 if args.probe:
  shutil.copy2(here/'blender_bounds.py',job/'scripts/blender_bounds.py')
  run(job,'blender_import_manuka','blender_bounds','blender_dump_mrl3')
  print(job/'analysis/blender_bounds.log')
  return
 steps=['stock','model','export','pack','convert','validate','inspect']
 for step in steps[steps.index(args.resume or 'stock'):]:
  print('Stage',step,flush=True)
  if step=='stock':run(job,'convert_textures','extract_stock_archives','build_offline_stock')
  if step=='model':
   run(job,'blender_import_manuka','blender_dump_mrl3','blender_build_ias','blender_adjust_ground')
   mapping(job)
  if step=='export':run(job,'blender_v10','blender_runhead')
  if step=='pack':materials(*start(args.job))
  if step=='convert':
   start(args.job)
   run(job,'convert_ias')
  if step=='validate':subprocess.run([sys.executable,str(here/'validate.py'),args.job],check=True)
  if step=='inspect':inspect_ready(job)
if __name__=='__main__':main()
