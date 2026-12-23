import bpy, math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
def smooth(t):
    t=min(1,max(t,0))
    return t*t*(3-2*t)
def data(o):
    m=o.data
    faces=[[],[],[]]
    # Link UV seams by position and identify outer panels by their chain weights.
    lookup={}
    ids=[lookup.setdefault(tuple(round(c,5) for c in v.co),v.index) for v in m.vertices]
    def find(i):
        while i!=ids[i]:
            ids[i]=ids[ids[i]]
            i=ids[i]
        return i
    for f in m.polygons:
        if '__1' in m.materials[f.material_index].name:
            i,j,k=f.vertices
            ids[find(i)]=ids[find(j)]=find(k)
    chains={g.index for g in o.vertex_groups if g.name.startswith('wst_MhBone')}
    skirt={find(v.index) for v in m.vertices if any(g.group in chains and g.weight>0 for g in v.groups)}
    for p in m.polygons:
        if p.center.z>1.21 or p.center.z<.38:continue
        n=m.materials[p.material_index].name
        k=2 if n.startswith('body@') else 0 if '__1' in n and find(p.vertices[0]) in skirt else 1
        faces[k].append(tuple(p.vertices))
    records={}
    for k,ff in enumerate(faces):
        for i in {v for f in ff for v in f}:
            v=m.vertices[i]
            records[i]=k,v.co.copy(),{o.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0}
    return faces,records
def adjust(records,strength,flare,slim,mid):
    out={}
    for i,(k,p,w) in records.items():
        x,y,z=p
        side=1 if x>0 else -1
        if k==1:
            t=slim*smooth((1.05-z)/.15)*smooth((z-.65)/.17)
            x+=(side*.086-x)*t*smooth(abs(x)/.055)
            y+=(-.018-y)*t
        else:
            t=smooth((1.06-z)/.24)
            x*=1+flare*.45*t
            y+=(y+.018)*flare*t
            if k==2:y+=.017*t
            a=strength*smooth((1.055-z)/.19)*(.46+.54*smooth((y+.08)/.20))
            if a>0:
                rw=.5+.5*side*smooth(abs(x)/mid)
                w={n:v*(1-a) for n,v in w.items()}
                for n,h in [('r_thigh',rw),('l_thigh',1-rw)]:
                    w[n]=w.get(n,0)+a*h
                w=dict(sorted(w.items(),key=lambda e:-e[1])[:4])
                total=sum(w.values())
                w={n:v/total for n,v in w.items() if v>0}
        out[i]=Vector((x,y,z)),w
    return out

def apply(o):
    faces,records=data(o)
    out=adjust(records,.755,.16,.16,.067)
    for i,(q,w) in out.items():
        v=o.data.vertices[i]
        if v.co.z>=1.055 or v.co.z<.65:continue
        v.co=q
        if records[i][0]==1:continue
        for g in list(v.groups):o.vertex_groups[g.group].remove([i])
        for name,weight in w.items():o.vertex_groups[name].add([i],weight,'REPLACE')
        assert len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<1e-5
    o.data.update()
