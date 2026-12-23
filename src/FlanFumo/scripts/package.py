from motion import *
import hashlib,uuid,zipfile
out=P('芙兰Fumo_跟随宠物_IAS_v1.0.0.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
def create():
 script=buildlua().encode()
 P('main.lua').write_bytes(script)
 resources=[]
 def add(typ,uid,main,g=b''):
  resources.append((typ,uid,main,g))
 add(0,key('unit'),unit,gpub)
 add(1,key('bones'),bonefile)
 textures={19:'palette',51:'polished',53:'soft',58:'detail',59:'white',60:'flat'}
 for name,i in [('fabric',7),('crystal',5)]:
  mat=bytearray(get(i)[0])
  for o in range(188,292,8):
   for j,n in textures.items():
    if read(mat,o,'Q')[0]==int(rows[j]['id'],16):
     put(mat,o,'Q',key(n));break
  assert read(mat,260,'Q')[0]==key('palette')
  add(2,key(name),mat)
 for i,n in textures.items():
  m,g=get(i)
  if i==19:
   dds=P('color.dds').read_bytes()
   assert dds[:144]==m[192:336] and len(g)==len(dds)-148
   g=dds[148:]
  add(3,key(n),m,g)
 add(4,rid(ident),pack('2I',len(script),2)+script)
 nc=len(resources);main=bytearray(232+nc*80);buf=bytearray()
 put(main,0,'3I',0xf0000011,5,nc)
 for i in range(5):
  put(main,72+i*32,'QQQII',0,read(ref,80+i*32,'Q')[0],sum(r[0]==i for r in resources),16,64)
 for idx,(t,uid,dat,gd) in enumerate(resources):
  align(main);align(buf,64)
  put(main,232+idx*80,'7Q6I',uid,read(ref,80+t*32,'Q')[0],len(main),0,len(buf) if gd else 0,0,0,len(dat),0,len(gd),16,64,idx+1)
  main.extend(dat);buf.extend(gd)
 align(main);put(main,32,'QQ',len(main),len(buf))
 manifest=dict(Version=1,Guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'ias-lua-addon:'+ident)),Name='芙兰 Fumo 跟随宠物 1.0.0',Author='HD2 适配 SatsukiRin-AI · 模型来源 mdr / 冻结之都45 · 随行脚本原作 冰羽绫纱',Description='启用 IAS 引导包后导入。关闭面板时按 F10 召出或收起芙兰，按 F4 打开 Fumo 设置。支持四档跟随距离、身高、翅膀显示和动态摆动。禁止商用，借物表及配布说明见 README.txt。',IconPath='icon.png')
 guide="""芙兰 Fumo 跟随宠物   v1.0.0

安装
在 IAS 客户端按当前环境生成引导包。本次适配对应 IAS 2.1.3 / RC3.7.25。
在 Echelon 或 HD2 Arsenal 中启用引导包，再导入并启用本 ZIP，部署后重启游戏。
这是独立宠物，无需辉夜或任何特定护甲。请勿同时启用多份 IAS 引导包。

操作
默认收起。进入舰船或任务，关闭面板后按 F10 召出，再按一次收起。
按 F4 打开 IAS，在 Fumo 面板调节。已折叠时先点 Fumo。
跟随距离为 0.95、1.55、2.35、3.20 米，默认第二档。
默认身高 75%（约 66 厘米），范围 45% 至 125%，点百分比恢复默认。
翅膀按钮控制两侧水晶翼。摆动按钮控制翅膀、侧马尾、领带的附加摆动。
热键可改。若 F10 已被 IAS 占用，请在面板查看当前按键。与其他宠物共用时请分配不同按键。
配置名 IAS_Pet_FlanFumo.cfg。停用时在管理器里取消勾选并重新部署。
如果没有反应，核对实际游戏路径、部署文件数和 IAS 引导包版本，可在加载日志搜索 FlanFumoPet。

借物表
角色原作　《东方Project》芙兰朵露·斯卡蕾特，上海爱丽丝幻乐团 / ZUN
模型发布页　模之屋《芙兰朵露fumo》，发布者 mdr，2025-11-17
VRM 文件　《芙兰fumo》压缩包署名 冻结之都45，内含芙兰fumo.vrm
随行逻辑、步态、面板和材质模板　冰羽绫纱《Kaguya 缩小版跟随宠物》
运行前置　HD2 综合护甲系统（IAS）
HD2 适配　SatsukiRin-AI

配布说明
模之屋页面注明禁止商用，允许二次配布、修改模型及用于视频以外的用途，使用时需列出完整借物表。
VRM 内嵌的配布标记与页面说明不一致，文件未填写作者信息。以上为各自的来源记录。
模型页面的配布规则仅涉及模型，随行脚本和其他引用内容的使用条件请分别向原作者确认。
"""
 files={'manifest.json':json.dumps(manifest,ensure_ascii=False,indent=2).encode(),STEM:main,STEM+'.gpu_resources':buf,STEM+'.stream':b'','icon.png':P('icon.png').read_bytes(),'README.txt':guide.encode()}
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in files.items():
   f=zipfile.ZipInfo(n,(2026,12,22,0,0,0));z.writestr(f,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 print(out, out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':create()
