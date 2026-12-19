from pipeline import *
def patch(job):
 c=json.loads((job/'job.json').read_bytes())
 cfg=json.loads((job/'profile.json').read_bytes())
 generate(job)
 def edit(file,func):
  p=job/'scripts'/(file+'.py');put(p,func(read(p)))
 edit('blender_import_manuka',lambda s:s.replace('        summary[part] = {','''        for obj in objects:
            for mat in obj.data.materials:
                if not mat.name.startswith(part+'@'):
                    mat.name=part+'@'+mat.name
        summary[part] = {'''))
 edit('blender_dump_mrl3',lambda s:s.replace('        mrl3.parser(hashes)','''        hashes={zlib.crc32(n.encode())^0xffffffff:n for a in json.loads((ROOT/'analysis/manuka_source_summary.json').read_bytes()).values() for n in a['materials']}
        mrl3.parser(hashes)'''))
 if cfg.get('arm_whole'):
  def whole(s):
   start=s.index('    arms = join_meshes');end=s.index('    leg_group',start)
   return s[:start]+'''    group_a = [m for m in sources["arm"]["meshes"] if m.materials[0].name.split('@')[-1].split('.')[0] in '''+repr(cfg['arm_whole'])+''']
    group_b = [m for m in sources["arm"]["meshes"] if m not in group_a]
    assert group_a and group_b
    right_arm = join_meshes(group_a, "WholeA", collection)
    left_arm = join_meshes(group_b, "WholeB", collection)
'''+s[end:]
  edit('blender_build_ias',whole)
 edit('blender_v10',lambda s:s.replace("head='head' in sys.argv","head=__file__.endswith('head.py')").replace("print('PHYS',len(project['chains']),str(project['chains'][0].to_dict())[:400],flush=True)","print('PHYS',len(project['chains']),flush=True)"))
 shutil.copy2(job/'scripts/blender_v10.py',job/'scripts/blender_runhead.py')
 def exporter(s):
  s=s[:s.index('MATERIAL_MAP =')]+"MATERIAL_MAP=json.loads((ROOT/'mapping.json').read_bytes())\n"+s[s.index('DEFAULT_NORMAL ='):]
  return s.replace('ROOT / "analysis" / "reference_materials.json"',repr_path(A/'snow/analysis/reference_materials.json')).replace('ManukaSnowSakura',c['name'])
 edit('blender_export_ias_v10',exporter)
 edit('blender_export_head_v10',lambda s:s.replace('"Ch_Standard_Mt__6"',"""next(iter(json.loads((ROOT/'mapping.json').read_bytes())))""").replace('ManukaSnowSakura',c['name']))
 for p in (A/'stock').glob('9ba*'):
  t=job/'build/stock_archives'/p.name
  if not t.exists():shutil.copy2(p,t)
def mapping(job):
 d=json.loads((job/'analysis/mrl3_materials.json').read_bytes())
 report=json.loads((job/'analysis/ias_build_report.json').read_bytes())
 used={re.sub(r'\.\d{3}$','',m) for p in report['parts'].values() for m in p['materials']}
 tex={x['name'].lower():x['name'] for x in json.loads((job/'analysis/texture_conversion.json').read_bytes())}
 mapping={}
 for p,ms in d.items():
  part=re.search('_(body|leg|arm|wst)',p)[1]
  for m in ms:
   key=part+'@'+m['name']
   if key not in used:continue
   value=next(r['value'] for s,r in m['resources'].items() if s.startswith('tAlbedoMap'))
   n=tex[value.split(chr(92))[-1].lower()]
   mapping[key]=dict(base=n,rmt=n,normal=None,template='7d300be623246b16')
 assert used==mapping.keys(),used-mapping.keys()
 put(job/'mapping.json',json.dumps(mapping,indent=2))
 print(mapping)
if __name__=='__main__':
 job=A/'jobs'/sys.argv[1]
 if 'patch' in sys.argv:patch(job)
 if 'model' in sys.argv:
  run(job,'blender_import_manuka','blender_dump_mrl3','blender_build_ias','blender_adjust_ground')
  mapping(job)
 if 'export' in sys.argv:run(job,'blender_v10','blender_runhead')
