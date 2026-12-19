import bpy,sys,os
from mathutils import Matrix,Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
head=__file__.endswith('head.py')
os.environ.update(IAS_BUILD_FILE=str(root/'analysis/v10.blend'),IAS_OUTPUT_DIR=str(root/'build'/('v10_head' if head else 'v10_body')),IAS_PROJECT_ID='aed67d10000000000000000000000000',IAS_ARCHIVE_ID='804e40c3115e9650' if head else '85d392768bf6a259')
if not head:
    bpy.ops.wm.open_mainfile(filepath=str(root/'analysis/manuka_ias_build_ground.blend'))
    arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    meshes=[o for o in bpy.context.scene.objects if 'HD2BT_PartSlot' in o and o.type=='MESH']
    rot=Matrix.Diagonal((-1.,-1.,1.,1.))
    swap={'RightArm':'LeftArm','LeftArm':'RightArm'}
    names={b.name:('l' if b.name[0]=='r' else 'r')+b.name[1:] for b in arm.data.bones if b.name.startswith(('l_','r_'))}
    assert set(names)==set(names.values())
    groups={o:[g.name for g in o.vertex_groups] for o in meshes}
    project=arm.data['hd2pb_project']
    for c in list(project['chains'])+list(project.get('colliders',[])):
        if c.get('OwnerSlot') in swap:c['OwnerSlot']=swap[c['OwnerSlot']]
        for node in [c]+list(c.get('nodes',[])):
            for k in ('bone_name','bone_name_b','root_bone_name'):
                if node.get(k) in names:node[k]=names[node[k]]
    arm.data.transform(rot)
    for n in names:arm.data.bones[n].name='tmp_'+n
    for n,v in names.items():arm.data.bones['tmp_'+n].name=v
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='EDIT')
    for side in ('l','r'):
        toe=arm.data.edit_bones[side+'_toe']
        toe.head=toe.parent.head+Vector((0,.052,0))
        toe.tail=toe.head+Vector((0,.025,0))
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in meshes:
        o.data.transform(rot,shape_keys=True)
        for g,n in zip(o.vertex_groups,groups[o]):
            if n in names:g.name='tmp_'+n
        for g,n in zip(o.vertex_groups,groups[o]):
            if n in names:g.name=names[n]
        slot=o['HD2BT_PartSlot']
        if slot in swap:o['HD2BT_PartSlot']=swap[slot]
        if slot=='Torso':
            for i,m in enumerate(o.data.materials):
                vs={j for p in o.data.polygons if p.material_index==i for j in p.vertices}
                if vs:print('BOUNDS',m.name,len(vs),[(round(min(a),3),round(max(a),3)) for a in zip(*(o.data.vertices[j].co for j in vs))],flush=True)
    import math
    def pivot(p,ang,axis):
        return Matrix.Translation(p) @ Matrix.Rotation(math.radians(ang),4,axis) @ Matrix.Translation(-p)
    changes={}
    for side,sign in [('r',1),('l',-1)]:
        shoulder=arm.data.bones[side+'_shoulder']
        elbow=arm.data.bones[side+'_elbow']
        R=Matrix.Translation((.022*sign,0,-.003)) @ pivot(shoulder.head_local,30*sign,'Y')
        F=R @ pivot(elbow.head_local,10*sign,'Z')
        for bone in [shoulder]+shoulder.children_recursive:changes[bone.name]=R
        for bone in [elbow]+elbow.children_recursive:changes[bone.name]=F
    def smooth(x):
        x=min(1,max(0,x))
        return x*x*(3-2*x)
    def flare(p):
        t=smooth((1.01-p.z)/.30)
        return Vector((p.x*.085*t,p.y*(.18 if p.y>=0 else .105)*t,0))
    def cape_shift(p):
        t=max(0,min(1,(1.33-p.z)/.52))
        y=max(0,min(1,(-p.y-.035)/.12))
        return .115*(t*t*(3-2*t))*(y*y*(3-2*y))
    for o in meshes:
        if o['HD2BT_PartSlot']=='Hips':
            cape={i for f in o.data.polygons if o.data.materials[f.material_index].name.startswith('wst@') for i in f.vertices}
            print('CAPE',len(cape),max(cape_shift(o.data.vertices[i].co) for i in cape))
            assert len(cape)==14045
            for i in cape:
                v=o.data.vertices[i]
                v.co.y-=cape_shift(v.co)
                x,y,z=v.co
                upper=smooth((z-1.15)/.18)*smooth((1.50-z)/.085)
                v.co.x+=x*.075*upper*smooth((abs(x)-.065)/.09)
                v.co.y+=.022*smooth((y-.01)/.065)*smooth((z-1.08)/.12)*smooth((1.49-z)/.09)
        if o['HD2BT_PartSlot']=='Torso':
            skirt={i for f in o.data.polygons if o.data.materials[f.material_index].name.startswith('body@Ch_Pl_Standard_Mt__2') for i in f.vertices if o.data.vertices[i].co.z<1.01}
            print('SKIRT',len(skirt),flush=True)
            assert len(skirt)>5000
            for i in skirt:
                v=o.data.vertices[i]
                x,y,z=v.co
                v.co+=flare(v.co)
                a=.82*smooth((1.01-z)/.115)*smooth(abs(x)/.054)
                if a<.001:continue
                leg=o.vertex_groups['r_thigh' if x>0 else 'l_thigh'].index
                weights={g.group:g.weight*(1-a) for g in v.groups}
                weights[leg]=weights.get(leg,0)+a
                strongest=sorted(weights,key=weights.get,reverse=True)[:4]
                total=sum(weights[j] for j in strongest)
                for j in weights:
                    if j in strongest:o.vertex_groups[j].add([i],weights[j]/total,'REPLACE')
                    else:o.vertex_groups[j].remove([i])
                assert abs(sum(g.weight for g in v.groups)-1)<.0001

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
    for key in ['MhBone_158','wst_MhBone_159','wst_MhBone_160','wst_MhBone_161','wst_MhBone_162']:
        e=bones[key]
        e.translate(Vector((0,-cape_shift(e.head),0)))
    for first in (159,164,169,179,184):
        for i in range(first,first+5):
            e=bones['MhBone_'+str(i)]
            e.translate(flare(e.head))
    orig={k:bones[k].matrix.copy() for k in changes}
    for k,r in changes.items():bones[k].matrix=r@orig[k]
    bpy.ops.object.mode_set(mode='OBJECT')
    for side in 'lr':
        print('ARM',side,[tuple(arm.data.bones[side+'_'+n].head_local) for n in ('shoulder','elbow','hand')])
    import json
    torso=next(o for o in meshes if o['HD2BT_PartSlot']=='Torso')
    vm={j:torso.data.materials[f.material_index].name for f in torso.data.polygons for j in f.vertices}
    sample=[[vm.get(v.index),list(v.co),{torso.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0}] for v in torso.data.vertices if v.co.z<1.05]
    (root/'analysis/stride.json').write_text(json.dumps(sample))
    # Partition triangles by arm influence, keeping shared boundary vertices coincident.
    import bmesh
    parts={o['HD2BT_PartSlot']:o for o in meshes}
    masks=[]
    for v in torso.data.vertices:
        weights=[sum(g.weight for g in v.groups if torso.vertex_groups[g.group].name.startswith(side+'_') and any(k in torso.vertex_groups[g.group].name for k in ('shoulder','elbow','hand','finger'))) for side in ('l','r')]
        masks.append(weights)
    regions={'LeftArm':set(),'RightArm':set(),'Torso':set()}
    for f in torso.data.polygons:
        score=[sum(masks[i][j] for i in f.vertices)/len(f.vertices) for j in (0,1)]
        slot=('LeftArm','RightArm')[score.index(max(score))] if max(score)>.65 else 'Torso'
        regions[slot].add(f.index)
    print('PARTITION',[(k,len(v)) for k,v in regions.items()],flush=True)
    total=len(torso.data.polygons)
    for slot in ('LeftArm','RightArm','Torso'):
        obj=torso
        if slot!='Torso':
            obj=torso.copy()
            obj.data=torso.data.copy()
            torso.users_collection[0].objects.link(obj)
            obj['HD2BT_PartSlot']=slot
            obj.name='Teliboka_'+slot
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bm.faces.index_update()
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in regions[slot]],context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        assert len(obj.data.polygons)==len(regions[slot])>0
    bpy.ops.object.select_all(action='DESELECT')
    for obj in [torso,parts['LeftArm'],parts['RightArm']]:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active=torso
    total+=sum(len(parts[x].data.polygons) for x in ('LeftArm','RightArm'))
    bpy.ops.object.join()
    for c in project['chains']:
        if c.get('OwnerSlot') in swap:c['OwnerSlot']='Torso'
    final=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.get('HD2BT_PartSlot') in regions]
    assert len(final)==3 and sum(len(o.data.polygons) for o in final)==total
    from fit import fit,stride
    for o in final+[parts['Hips']]:
        fit(o,1)
        o.data.update()
    from contact import attach
    attach(final,parts['Hips'])
    stride(torso,arm)
    for o in final:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.material_slot_remove_unused()
        print('FINAL',o['HD2BT_PartSlot'],len(o.data.polygons),[m.name for m in o.data.materials],flush=True)
    print('PHYS' ,len(project['chains']),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['IAS_BUILD_FILE'])
    import blender_export_ias_v10 as export
else:
    import blender_export_head_v10 as export
export.main()
