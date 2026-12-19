import math
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
def smooth(a):
    a=max(0,min(1,a))
    return a*a*(3-2*a)
def fit(o,amount):
    slot=o['HD2BT_PartSlot']
    vm={j:o.data.materials[f.material_index].name for f in o.data.polygons for j in f.vertices}
    for v in o.data.vertices:
        m=vm.get(v.index,'')
        x,y,z=v.co
        side='r' if x>0 else 'l'
        if m.startswith('wst@') and z>1.15:
            # Preserve neckline, distribute ease down to the cape edge.
            k=smooth((z-1.15)/.14)*smooth((1.51-z)/.11)
            u=smooth((abs(x)-.068)/.135)
            v.co.x+=x*.14*u*smooth((z-1.12)/.21)
            v.co.y+=(y+.022)*.235*k
            v.co.z+=(.014+.015*u)*k
            a=.71*smooth((abs(x)-.10)/.15)*smooth((z-1.18)/.19)
            if a>.001:
                g=o.vertex_groups.get(side+'_shoulder') or o.vertex_groups.new(name=side+'_shoulder')
                spine=o.vertex_groups['spine1']
                w=sum(t.weight for t in v.groups if t.group==spine.index)
                if w*a<.001 or len(v.groups)>=4:continue
                spine.add([v.index],w*(1-a),'REPLACE')
                g.add([v.index],w*a,'REPLACE')
        if not m.startswith('body@'):continue
        if 1.21<z<1.48 and abs(x)<.32 and not m.endswith('__3'):
            k=smooth((z-1.21)/.105)*smooth((1.48-z)/.065)*smooth((.32-abs(x))/.095)
            u=smooth((abs(x)-.085)/.09)
            v.co.y-=(y+.023)*(.12+.16*u)*k
            v.co.x-=x*.045*k*u
            v.co.z-=.021*k*smooth((abs(x)-.055)/.09)
        if m.endswith('__1') and .68<z<.99:
            k=smooth((z-.68)/.095)*smooth((.99-z)/.065)
            v.co.y+=(.01-y)*.25*k
            v.co.x+=((.084 if x>0 else -.084)-x)*.16*k
def stride(torso,arm):
    m=torso.data
    skirt=[];leg=[]
    for f in m.polygons:
        mat=m.materials[f.material_index].name
        if not mat.startswith('body@') or f.center.z>1.02:continue
        if mat.endswith('__2'):skirt.append(tuple(f.vertices))
        elif mat.endswith('__1'):leg.append(tuple(f.vertices))
    verts=set(i for f in skirt+leg for i in f)
    data={i:(m.vertices[i].co.copy(),[(torso.vertex_groups[g.group].name,g.weight) for g in m.vertices[i].groups]) for i in verts}
    for a,b in [(0,0),(35,-20),(50,-25),(65,-30),(75,-35),(-30,65),(-35,75)]:
        transforms={}
        def rot(p,angle):
            return Matrix.Translation(p)@Matrix.Rotation(math.radians(angle),4,'X')@Matrix.Translation(-p)
        for side,angle in [('r',a),('l',b)]:
            thigh=side+'_thigh';knee=side+'_knee'
            transforms[thigh]=rot(arm.data.bones[thigh].head_local,angle)
            transforms[knee]=transforms[thigh]@rot(arm.data.bones[knee].head_local,-abs(angle)*1.2)
        pts=[Vector((0,0,0))]*len(m.vertices)
        for i,(p,w) in data.items():
            pts[i]=p+sum((((transforms[n]@p)-p)*v for n,v in w if n in transforms),Vector((0,0,0)))
        hits=BVHTree.FromPolygons(pts,skirt).overlap(BVHTree.FromPolygons(pts,leg))
        heights=[data[i][0].z for _,j in hits for i in leg[j]]
        print('STRIDE',a,b,len(hits),round(min(heights,default=0),3),round(max(heights,default=0),3))
