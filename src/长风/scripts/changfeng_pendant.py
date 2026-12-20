from collections import defaultdict
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

OLD={f'MhBone_{i}' for i in range(176,181)}
def retain(obj,indices):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.index_update()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in indices],context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def attach(parts,report):
    body=parts['Torso'][1]
    panel=parts['Hips'][1]
    before=len(body.data.polygons)+len(panel.data.polygons)
    ids={v.index for v in body.data.vertices if any(body.vertex_groups[g.group].name in OLD and g.weight>0 for g in v.groups)}
    # Include the attachment loop at the belt, also weighted to the spine.
    for f in body.data.polygons:
        if ids.intersection(f.vertices):ids.update(f.vertices)
    assert len(ids)==912,len(ids)
    assert all(len(ids.intersection(f.vertices)) in (0,3) for f in body.data.polygons)
    piece=body.copy()
    piece.data=body.data.copy()
    body.users_collection[0].objects.link(piece)
    retain(piece,ids)
    retain(body,set(range(len(body.data.vertices)))-ids)
    for name in OLD:body.vertex_groups.remove(body.vertex_groups[name])
    piece.vertex_groups.clear()
    mesh=panel.data
    coords=[v.co.copy() for v in mesh.vertices]
    faces=[tuple(f.vertices) for f in mesh.polygons if mesh.materials[f.material_index].name.startswith('wst@VFX_Standard__1')]
    tree=BVHTree.FromPolygons(coords,faces,all_triangles=True)
    axes=[Vector(t) for t in ((1,0,0),(0,1,0),(0,0,1))]
    gaps=[]
    groups=set()
    for v in piece.data.vertices:
        x,y,z=v.co
        hit,_,face,_=tree.ray_cast(Vector((x,-.55,z)),Vector((0,1,0)))
        assert face is not None and hit.y<-.07,(v.index,v.co,hit)
        tri=faces[face]
        blend=barycentric_transform(hit,*(coords[i] for i in tri),*axes)
        weights=defaultdict(float)
        for a,i in zip(blend,tri):
            for g in mesh.vertices[i].groups:
                weights[panel.vertex_groups[g.group].name]+=max(0,a)*g.weight
        best=sorted(weights.items(),key=lambda kv:-kv[1])[:4]
        total=sum(w for _,w in best)
        assert total>.94,total
        for name,w in best:
            if w<=0:continue
            groups.add(name)
            group=piece.vertex_groups.get(name) or piece.vertex_groups.new(name=name)
            group.add([v.index],w/total,'REPLACE')
        # Leave the top tucked into the sash, keep the ornament clear and draw
        # the free end back toward the apron to avoid a floating tassel.
        offset=.009*smooth((.219-z)/.042)-.042*smooth((.004-z)/.23)
        v.co.y-=offset
        if z<.198:gaps.append(hit.y-v.co.y)
    print('PENDANT',len(ids),groups,min(gaps),max(gaps),flush=True)
    assert {'wst_MhBone_152','wst_MhBone_158'}<=groups
    report['pendant']=dict(vertices=len(ids),faces=len(piece.data.polygons),groups=sorted(groups),
        min_gap_mm=1000*min(gaps),max_gap_mm=1000*max(gaps),owner='Hips',retired_chain=sorted(OLD))
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=piece
    piece.select_set(True)
    bpy.ops.object.material_slot_remove_unused()
    assert len(piece.data.materials)==1
    panel.select_set(True)
    bpy.context.view_layer.objects.active=panel
    bpy.ops.object.join()
    assert len(body.data.polygons)+len(panel.data.polygons)==before
    assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in panel.data.vertices)
