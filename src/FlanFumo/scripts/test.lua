-- Minimal fake Stingray and IAS panel for exercising packaged scripts.
local function id(x) return x end
local function noop() end
local function yes() return true end
local V=setmetatable({to_elements=unpack},{__call=function(_,...)return {...} end})
local Q={axis_angle=function(v,a) assert(a==a) return {v,a} end,to_elements=unpack}
local actor={pos={0,0,1}}
local key,mouse,pet,open,click
local bus={panelKey='f4',lifeScan={cameraActor=function()return actor end}}
local canvas
local panel={update=function()canvas=open and true or nil end,close=function()canvas=nil end}
local labels={}
local gui={open=function()return {screen=function() return {w=1920,h=1080,scale=1,pixelHeight=1080,mouseX=1,mouseY=1} end,
begin=noop,finish=noop,rect=noop,text=function(_,txt,x,y)labels[txt]={x,1080-y,0} end,destroy=noop} end}
for k,v in pairs({panel=panel,registry=bus,native_gui=gui}) do package.loaded['mods/lc/ias_appearance/'..k]=v end
local count=0
stingray={Application={main_world=function()return 1 end, can_get=yes},IdString64={from_hex=id,to_hex=id},Vector3=V,Quaternion=Q,
Mouse={button_id=id,axis_id=id,axis=function()return mouse or {0,0,0} end,button=function()return click or false end},
Window={has_focus=yes},Keyboard={button_id=id,button=function(k)return k==key end},
World={spawn_unit=function(_,name,pos) assert(not pet) pet={name=name,pos=pos,scales={},rot={}} return pet end,
destroy_unit=function(_,u)assert(pet==u) pet=nil end,update_unit=function()count=count+1 end},
Unit={alive=function(u)return u==actor or u==pet end,has_animation_state_machine=yes,
world_position=function(u)return u.pos end,world_rotation=function()return {0,0,0,1} end,
name_hash=function(u)return u.name end,set_unit_visibility=function(u,x)u.show=x end,
set_local_position=function(u,i,v)assert(i==1) u.pos=v end,
set_local_rotation=function(u,i,q)assert(i>=1 and i<=24) u.rot[i]=q end,
set_local_scale=function(u,i,s)u.scales[i]=s end}}
local mod=dofile(arg[1] or 'main.lua')
local ctx={log=print}
io=nil
mod.on_enable(ctx)
local api=__HD2_FLANFUMO_PET_SINGLETON.api
assert(api.isDrivenByPanel() and api.cfg.data.hotkey=='f10')
local function tick()panel.update(.016) mod.on_update(ctx,.016)end
local function press(k)key=k tick() key=nil tick() end
local function button(t)mouse=assert(labels[t],t) click=true tick() click=false tick() end
press('f10')
assert(pet and pet.show and pet.scales[1][1]==.75 and pet.rot[24])
for i=1,500 do actor.pos={i*.026,math.sin(i*.016),1} tick() end
assert(pet.pos[1]>10 and pet.pos[1]<13 and count>450)
open=true tick()
button('+ 翅膀') assert(pet.scales[21][1]==.001 and pet.scales[22][1]==.001)
button('+ 摆动') assert(pet.rot[23][2]==0)
button('+') assert(pet.scales[1][1]==.8)
button('适中') assert(api.cfg.data.distIdx==3)
button('全部复位') assert(pet.scales[21][1]==1 and pet.scales[1][1]==.75)
button('热键设置 F10') button('F11') assert(api.cfg.data.hotkey=='f11')
open=false tick() press('f11') assert(not pet)
press('f11') assert(pet)
mod.on_disable(ctx)
assert(not pet and not __HD2_FLANFUMO_PET_SINGLETON)
print('PASS simulation',count)
