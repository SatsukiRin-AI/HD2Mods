import math
import bpy, bmesh
from mathutils import Matrix,Vector

def partition(base,parts,report):
    # Move arm skin, fingers, upper sleeves and ribbons into the sleeve units.
    bs=base.data.bones
    branches={}
    for side,slot in [('r','RightArm'),('l','LeftArm')]:
        b=bs[side+'_shoulder']
        branches[slot]={x.name for x in [b]+b.children_recursive}
    before=sum(len(o.data.polygons) for _,o in parts.values())
    for _,o in parts.values():
        for v in o.data.vertices:
            weights=list(v.groups)
            total=sum(g.weight for g in weights if g.weight>.001)
            assert total>.98
            for g in weights:
                g.weight=g.weight/total if g.weight>.001 else 0.
        for group in o.vertex_groups:
            if group.name=='root':
                group.remove([v.index for v in o.data.vertices if any(g.group==group.index for g in v.groups)])
    for origin in ['Torso','Hips']:
        obj=parts[origin][1]
        rows={k:[] for k in [*branches,origin]}
        groups=[g.name for g in obj.vertex_groups]
        scores=[sum(g.weight for g in v.groups if groups[g.group] in branches['LeftArm'] or groups[g.group] in branches['RightArm']) for v in obj.data.vertices]
        for poly in obj.data.polygons:
            slot=origin
            if sum(scores[i] for i in poly.vertices)>1.8:
                slot='RightArm' if poly.center.x>0 else 'LeftArm'
            rows[slot].append(poly.index)
        for slot,ids in rows.items():
            dest=parts[slot][1]
            piece=obj if slot==origin else obj.copy()
            if piece!=obj:
                piece.data=obj.data.copy()
                obj.users_collection[0].objects.link(piece)
            face_ids=set(ids)
            bm=bmesh.new()
            bm.from_mesh(piece.data)
            bm.faces.index_update()
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in face_ids],context='FACES')
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
            bm.to_mesh(piece.data)
            bm.free()
            piece.data.update()
            assert len(piece.data.polygons)==len(ids)>0
            if piece!=dest:
                bpy.ops.object.select_all(action='DESELECT')
                bpy.context.view_layer.objects.active=dest
                dest.select_set(True)
                piece.select_set(True)
                bpy.ops.object.join()
        report[origin+'_partition']={k:len(v) for k,v in rows.items()}
    for slot,(_,obj) in parts.items():
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.material_slot_remove_unused()
        used={g.group for v in obj.data.vertices for g in v.groups if g.weight>0}
        for group in reversed(list(obj.vertex_groups)):
            if group.index not in used:obj.vertex_groups.remove(group)
        assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in obj.data.vertices)
        print('GROUPS',slot,[g.name for g in obj.vertex_groups],flush=True)
    assert before==sum(len(o.data.polygons) for _,o in parts.values())==107764
    bpy.context.view_layer.objects.active=base

def fit(arm,meshes):
    def pivot(p,deg,axis):
        return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg),4,axis) @ Matrix.Translation(-p)
    changes={}
    for side,sign in [('r',1),('l',-1)]:
        shoulder=arm.data.bones[side+'_shoulder']
        elbow=arm.data.bones[side+'_elbow']
        upper=pivot(shoulder.head_local,30*sign,'Y')
        lower=upper @ pivot(elbow.head_local,15*sign,'Z')
        for bone in [shoulder]+shoulder.children_recursive:changes[bone.name]=upper
        for bone in [elbow]+elbow.children_recursive:changes[bone.name]=lower
    for o in meshes:
        mats={g.index:changes[g.name] for g in o.vertex_groups if g.name in changes}
        for v in o.data.vertices:
            p=v.co.copy()
            delta=Vector((0,0,0))
            for g in v.groups:
                if g.group in mats:delta+=(mats[g.group]@p-p)*g.weight
            v.co=p+delta
        o.data.update()
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    bones=arm.data.edit_bones
    originals={k:bones[k].matrix.copy() for k in changes}
    for k,r in changes.items():bones[k].matrix=r@originals[k]
    bpy.ops.object.mode_set(mode='OBJECT')
    for side in 'lr':
        print('ARM',side,[tuple(arm.data.bones[side+'_'+n].head_local) for n in ('shoulder','elbow','hand')])
