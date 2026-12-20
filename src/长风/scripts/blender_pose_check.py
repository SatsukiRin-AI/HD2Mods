import bpy,json,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
r=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(r/'analysis/v10.blend'))
scene=bpy.context.scene
arm=next(o for o in scene.objects if o.type=='ARMATURE')
meshes={o['HD2BT_PartSlot']:o for o in scene.objects if o.type=='MESH' and 'HD2BT_PartSlot' in o}
for o in scene.objects:o.hide_render=o not in meshes.values()
scene.render.engine='CYCLES'
scene.cycles.samples=3
scene.cycles.max_bounces=2
scene.cycles.use_denoising=False
scene.render.resolution_x=900
scene.render.resolution_y=950
scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.53,.56,.61,1)
bpy.ops.object.camera_add(location=(0,4,1.25))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,.93))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=1.98
scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(-2,3,4))
light=bpy.context.object
light.rotation_euler=(Vector((0,0,1.1))-light.location).to_track_quat('-Z','Y').to_euler()
light.data.energy=220
light.data.shape='DISK'
light.data.size=3
image=bpy.data.images.load(str(r/'build/BML.png'))
report={}
for slot,o in meshes.items():
    for mat in o.data.materials:
        if mat.get('prepped'):continue
        mat.use_nodes=True
        tree=mat.node_tree
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=image
        bs=tree.nodes.get('Principled BSDF')
        tree.links.new(tex.outputs[0],bs.inputs[0])
        bs.inputs['Roughness'].default_value=.9
        bs.inputs['Specular IOR Level'].default_value=.1
        em=tree.nodes.new('ShaderNodeEmission')
        tree.links.new(tex.outputs[0],em.inputs[0])
        tree.links.new(em.outputs[0],tree.nodes.get('Material Output').inputs[0])
        mat['prepped']=True
    for g in o.vertex_groups:assert g.name in arm.data.bones, g.name
    if 'Arm' in slot:
        side=slot[0].lower()
        assert all(not g.name.startswith(('l_' if side=='r' else 'r_')) for g in o.vertex_groups)
        assert len([g for g in o.vertex_groups if 'finger' in g.name])==15
        assert side+'_hand' in o.vertex_groups
def coords(m):
    pts=np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get('co',pts)
    return pts.reshape(-1,3)
def test(key):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    bypos={}
    report[key]={}
    for slot,o in meshes.items():
        p=coords(o.data)
        q=coords(o.evaluated_get(dg).data)
        assert np.isfinite(q).all()
        ed=np.empty(len(o.data.edges)*2,dtype=np.int32)
        o.data.edges.foreach_get('vertices',ed)
        a,b=ed.reshape(-1,2).T
        def lengths(x):return np.linalg.norm(x[a]-x[b],axis=1)
        growth=lengths(q)-lengths(p)
        report[key][slot]=dict(longest_edge_cm=float(lengths(q).max()*100),max_growth_cm=float(growth.max()*100))
        for i in np.flatnonzero((abs(p[:,0])>.07)&(p[:,2]>1.18)):
            bypos.setdefault(p[i].tobytes(),{})[slot]=q[i]
    gaps=[np.linalg.norm(v['Hips']-v[k]) for v in bypos.values() if 'Hips' in v for k in ('LeftArm','RightArm') if k in v]
    report[key]['seam_points']=len(gaps)
    report[key]['max_gap_mm']=float(max(gaps,default=0)*1000)
    print('TEST',key,report[key],flush=True)
    (r/'analysis/pose_check.json').write_text(json.dumps(report,indent=2))
    scene.render.filepath=str(r/('analysis/'+key+'.png'))
    bpy.ops.render.render(write_still=True)
test('rest')
for side,sign in [('r',1),('l',-1)]:
    for part,axis,deg in [('shoulder','Y',35),('elbow','Z',65)]:
        b=arm.pose.bones[side+'_'+part]
        R=b.bone.matrix_local.to_3x3()
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=(R.inverted()@Matrix.Rotation(math.radians(sign*deg),3,axis)@R).to_quaternion()
test('flex')
cam.data.ortho_scale=.62
cam.location=(0,4,1.54)
cam.rotation_euler=Vector((0,-1,0)).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(r/'analysis/detail.png')
bpy.ops.render.render(write_still=True)
exec((r/'scripts/pendant_test.py').read_text(encoding='utf-8-sig'))
