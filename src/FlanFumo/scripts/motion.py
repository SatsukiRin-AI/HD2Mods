from model import *
import re
lua=next(P('lua').glob('*.lua')).read_text(encoding='utf8')
def pose(frame,pts=xyz,nms=normal,ww=weights):
 rots=[np.eye(3)];points=[pivot[0]]
 for i in range(1,K+1):
  x,y,z,r=frame[4*i-3:4*i+1] if i<=17 else [0,0,0,1]
  R=np.array([[1-2*y*y-2*z*z,2*x*y-2*r*z,2*x*z+2*r*y],[2*x*y+2*r*z,1-2*x*x-2*z*z,2*y*z-2*r*x],[2*x*z-2*r*y,2*y*z+2*r*x,1-2*x*x-2*y*y]])
  par=parent[i];rots.append(rots[par]@R);points.append(points[par]+rots[par]@(pivot[i]-pivot[par]))
 out=np.zeros_like(pts,dtype=float);norm=out.copy()
 for i in range(1,K+1):
  m=ww[:,i-1]>0
  k=ww[m,i-1,None]
  out[m]+=k*((pts[m]-pivot[i])@rots[i].T+points[i])
  norm[m]+=k*(nms[m]@rots[i].T)
 out[:,2]+=frame[0]
 return out,norm
clips={}
for mode in ['idle','run','hop']:
 a=lua.split('\n'+mode+'={\n')[1].split('\n}')[0]
 frames=[]
 for line in a.splitlines():
  fr=np.array([float(x) for x in line.strip('{},').split(',')])
  assert len(fr)==69
  for i in range(1,18):
   q=fr[4*i-3:4*i+1]
   q[:3]*=.65 if i in (6,7,8,12,13,14) else .59 if i in (9,10,11,15,16,17) else .74
   q[3]=np.sqrt(1-q[:3]@q[:3])
  fr[0]=0
  fr[0]=-pose(fr)[0][:,2].min()+(.012 if mode=='hop' else .002)
  frames.append(fr)
 clips[mode]=frames
def buildlua():
 s=lua
 def splice(a,b,rep):
  nonlocal s
  start=s.index(a);s=s[:start]+rep+s[s.index(b,start):]
 splice('-- HD2-Addon','local function createPetAddon',f'-- HD2-Addon: {ident}\n-- Flandre Fumo. Follower runtime adapted from Kaguya by 冰羽绫纱.\n')
 s=s.replace('mods/ias_port/ias_f78e1a950cea9ca0',ident).replace('9e7128eafd52f300','%016x'%key('unit')).replace('nodeCount=116','nodeCount=28')
 s=s.replace('Kaguya Chibi','Flandre Fumo').replace('Kaguya','FlanFumo').replace('KAGUYA','FLANFUMO').replace('小辉夜','Fumo').replace('辉夜','Fumo').replace('かぐや','Fumo').replace('카구야','Fumo')
 s=s.replace('author="冰羽绫纱"','author="Local port / Kaguya engine by 冰羽绫纱"')
 s=s.replace('baseStride=1.135','baseStride=0.61').replace('kneeLift=0.077','kneeLift=0.023').replace('1.05,1.95,2.65,3.45','0.95,1.55,2.35,3.20')
 s=s.replace('x+.85*r*fy','x-.85*r*fy').replace('y-.85*r*fx','y+.85*r*fx').replace('{{.85,-1.10},{-.85,-1.10}', '{{-.85,-1.10},{.85,-1.10}')
 splice('    expressions=', 'local UI_TEXT=', '''    accessories={
        {id="wings",node=21,name="fl_wing_l",extra_nodes={{node=22,name="fl_wing_r"}},default=true,label_i18n={zh="翅膀",en="Wings",ja="翼",ko="날개"}},
        {id="motion",default=true,label_i18n={zh="摆动",en="Sway",ja="揺れ",ko="흔들림"}}
    }
}

''')
 s=s.replace('F7 MiniEku   F8 Kipfel','F7 Eku   F8 Kipfel   F9 Kaguya').replace('key=="f8")','key=="f8" or key=="f9")')
 s=s.replace('"f9","f6","f10","f11"','"f10","f11","f6"').replace('hotkey="f9"','hotkey="f10"')
 splice('expr={zh=', 'acc_title=', '')
 splice('expr_1={zh=', '\n}', '')
 splice('            elseif k=="exprMode"', '            elseif k=="hotkey"', '')
 s='\n'.join(line for line in s.splitlines() if not any(p in line for p in ('exprMode','exprNodes=','Expressions.update','getExpression=','spring=Spring.new')))
 splice('idle={\n','local Accessories=', ''.join(k+'={\n'+''.join('{'+','.join(str(round(x,7)) for x in fr)+'},\n' for fr in fs)+'},\n' for k,fs in clips.items())+'}\n\n')
 s=s.replace('Spring.step(p.spring,u,t,dt)','''local strength=Cfg.data.acc.motion and 1 or 0
        local wave=math.sin(3.5*t.clock)*.055+math.sin(t.phase*6.283185)*.08*t.run+.16*t.air
        U.set_local_rotation(u,21,Q.axis_angle(V(0,1,0),strength*wave))
        U.set_local_rotation(u,22,Q.axis_angle(V(0,1,0),-strength*wave))
        U.set_local_rotation(u,23,Q.axis_angle(V(1,0,0),strength*(.06*math.sin(3*t.clock)-.22*t.run-.12*t.air)))
        U.set_local_rotation(u,24,Q.axis_angle(V(0,1,0),strength*(wave+.055*math.sin(3*t.clock))))''')
 s=s.replace('local h=expanded and 660 or 72','local h=expanded and (page.keys and 364 or 324) or 72')
 s=s.replace('14,600,120','14,324,120').replace('14,304,15','14,296,15')
 splice('        local function expressionButton','        for i,item in ipairs(SPEC.accessories) do','        rect(14,196,w-28,1,"#506070")\n')
 s=s.replace('145,404+','145,207+').replace('14,584,','14,247,').replace(',592,',',255,').replace('14,634,','14,296,')
 s=s.replace('local space=math.max(left-4','''local kag=rawget(_G,"__HD2_KAGUYA_PET_SINGLETON")
        if kag and kag.active then
            local other=kag.api and kag.api.cfg
            local a=(other and not other.data.panelOpen) and 64 or 312
            if left>=a+4 or left>=s.w-right then left=left-a-8 else right=right+a+8 end
        end
        local space=math.max(left-4''')
 s=s.replace('local w=expanded and 312 or 64','local w=expanded and 312 or 76')
 s=s.replace('Gait & Spring: 烘焙 NLERP 步态 + 缩放不变局部旋转弹簧耳/尾/发丝','Fumo stride and ground contact')
 s=s.replace('#E4C955','#EF6475').replace('#CFB84A','#F69B9D')
 return s.replace('adapted from FlanFumo','adapted from Kaguya').replace('Pet  FlanFumo','Pet  Fumo').replace('tab={zh="Fumo",en="Pet"','tab={zh="Fumo",en="Fumo"')+'\n'
if __name__=='__main__':
 P('main.lua').write_text(buildlua(),encoding='utf8')
 for mode,fs in clips.items():print(mode,len(fs),min(f[0] for f in fs),max(f[0] for f in fs))
