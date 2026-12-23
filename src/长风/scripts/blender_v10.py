import bpy,sys,os
from mathutils import Matrix,Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
head=__file__.endswith('head.py')
os.environ.update(IAS_BUILD_FILE=str(root/'analysis/v10.blend'),IAS_OUTPUT_DIR=str(root/'build'/('v10_head' if head else 'v10_body')),IAS_PROJECT_ID='d52bb413000000000000000000000000',IAS_ARCHIVE_ID='fadecbde1e20ad47' if head else '41203170aae394c0')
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
    from changfeng_fit import fit
    fit(arm,meshes)
    from stride_fit import apply
    apply(next(o for o in meshes if o["HD2BT_PartSlot"]=="Hips"))
    print('PHYS',len(project['chains']),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['IAS_BUILD_FILE'])
    import blender_export_ias_v10 as export
else:
    import blender_export_head_v10 as export
export.main()
