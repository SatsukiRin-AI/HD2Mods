from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from fit import smooth
import statistics

def attach(parts,cape):
    pts=[]; faces=[]; weights=[]
    for obj in parts:
        m=obj.data
        ids={}
        for f in m.polygons:
            if f.center.z<1.14 or not m.materials[f.material_index].name.startswith('body@'): continue
            for i in f.vertices:
                if i in ids:continue
                v=m.vertices[i]
                ids[i]=len(pts)
                pts.append(v.co.copy())
                weights.append({obj.vertex_groups[g.group].name:g.weight for g in v.groups})
            faces.append([ids[i] for i in f.vertices])
    surface=BVHTree.FromPolygons(pts,faces)
    tree=KDTree(len(pts))
    for i,p in enumerate(pts):tree.insert(p,i)
    tree.balance()
    mesh=cape.data
    ids={i for f in mesh.polygons if mesh.materials[f.material_index].name.startswith('wst@') for i in f.vertices}
    assert len(ids)==14045
    def snap(v):
        return (tuple(v.co),tuple((g.group,g.weight) for g in v.groups))
    lower={i:snap(mesh.vertices[i]) for i in ids if mesh.vertices[i].co.z<=1.205}
    before=[];after=[];driven=0
    for i in ids:
        v=mesh.vertices[i]
        x,y,z=v.co
        if z<=1.205:continue
        hit,normal,idx,d=surface.find_nearest(v.co)
        # Leave the rolled hood, collar rim and arm openings free.
        mask=smooth((z-1.205)/.105)*smooth((1.505-z)/.075)*smooth((y+.265)/.12)*smooth((.25-abs(x))/.066)
        mask*=smooth((.125-d)/.065)
        if mask<.001:continue
        # Low-pass the outfitted body's local skin weights, preserving the chain transition.
        side='r_shoulder' if x>0 else 'l_shoulder'
        samples=tree.find_n(v.co,24)
        kernel=[(j,1/(.00036+r*r)) for _,j,r in samples]
        arm=sum(w*weights[j].get(side,0) for j,w in kernel)/sum(w for j,w in kernel)
        arm*=smooth((abs(x)-.075)/.07)
        old={cape.vertex_groups[g.group].name:g.weight for g in v.groups}
        free=old.get(side,0)+old.get('spine1',0)
        if free>.99 and (side in old or len(old)<4):
            a=old.get(side,0)
            target=a+mask*(arm*free-a)*.82
            if abs(a-target)>.001:
                group=cape.vertex_groups.get(side) or cape.vertex_groups.new(name=side)
                group.add([i],target,'REPLACE')
                cape.vertex_groups['spine1'].add([i],free-target,'REPLACE')
                driven+=1
        # Bounded offset keeps the pleats and the original ordering of cloth layers.
        distance=max(0,d-.009)
        if distance>0:
            v.co+=(hit-v.co)*(mask*.033*distance/(.042+distance)/d)
        if mask>.55:
            before.append(d)
            after.append(surface.find_nearest(v.co)[3])
        assert len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001
    assert all(snap(mesh.vertices[i])==s for i,s in lower.items())
    assert driven and statistics.mean(after)<statistics.mean(before)
    print('CONTACT',len(before),statistics.mean(before),statistics.mean(after),'DRIVEN',driven,'LOWER_UNCHANGED',len(lower),flush=True)
    mesh.update()
    # Short outer mantle: a smooth flare shared by both cloth faces and trims.
    # Do not pull the hem towards individual nearest torso triangles.
    protected={}
    def measure():
        front=[]; outer=[]; row=[]
        for i in ids:
            x,y,z=mesh.vertices[i].co
            if 1.075<z<1.18 and y>.085:
                front.append(abs(x))
            if 1.205<z<1.275 and y>-.11:
                outer.append(abs(x))
            if 1.18<z<1.31 and .155<abs(x)<.215 and y>.015:
                row.append(y)
        print('MANTLE',min(front)*2,max(outer),statistics.mean(row),flush=True)
        return min(front),max(outer)
    gap,width=measure()
    for i in ids:
        v=mesh.vertices[i]
        x,y,z=v.co
        old={cape.vertex_groups[g.group].name:g.weight for g in v.groups}
        if z<=1.04 or y<=-.155 or any('MhBone' in n and w>0 for n,w in old.items()):
            protected[i]=snap(v)
            continue
        r=abs(x)
        sign=1 if x>0 else -1
        ease=smooth((y+.155)/.080)*smooth((1.445-z)/.177)*smooth((z-1.04)/.065)
        if ease<.0001:continue
        wing=smooth((r-.085)/.135)
        front=smooth((y-.035)/.072)
        opening=front*smooth((.116-r)/.088)*smooth((1.355-z)/.225)
        # Lower centre fronts, leave clearance above the sleeve, keep side pleats.
        v.co.x+=sign*ease*(.044*wing-min(.012,r*.40)*opening)
        v.co.y+=ease*(wing*(.33*(y+.033)+.013)+front*(1-wing)*(.154-y)*.42)
        v.co.z+=ease*(.009*wing-.022*front*(1-wing))
        # Keep a continuous shoulder gradient over the upper arm.
        name='r_shoulder' if x>0 else 'l_shoulder'
        a=old.get(name,0)
        total=old.get('spine1',0)+a
        if total>.99 and (name in old or len(old)<4):
            side=smooth((r-.117)/.114)*smooth((.145-y)/.125)
            w=a+ease*(.87*side*total-a)*.82
            if abs(w-a)>.001:
                g=cape.vertex_groups.get(name) or cape.vertex_groups.new(name=name)
                g.add([i],w,'REPLACE')
                cape.vertex_groups['spine1'].add([i],total-w,'REPLACE')
        assert len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001
    mesh.update()
    newgap,newwidth=measure()
    assert 0<newgap<gap and newwidth>width
    assert all(snap(mesh.vertices[i])==s for i,s in protected.items())
    print('UNCHANGED_REAR',len(protected),flush=True)
