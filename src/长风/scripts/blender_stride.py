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

import sys
sys.path.insert(0,str(r/'scripts'))
import stride_fit
from mathutils.bvhtree import BVHTree
o=meshes['Hips']
faces,records=stride_fit.data(o)
faces[2]=[f for f in faces[2] if max(records[i][1].z for i in f)<1.245]
result=[]
for a,b in [(0,0),(25,-15),(40,-20),(50,-25),(55,-30),(60,-30),(65,-30),(70,-32),(75,-35)]:
 for mirror in [1,-1]:
  for swing in (0,-15,15):
    for pb in arm.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    angles=[]
    for side,angle in zip(('r','l'),(a,b) if mirror==1 else (b,a)):
        angles.extend([(side+'_thigh',angle),(side+'_knee',-max(15,abs(angle)*1.16))])
    angles.extend([('wst_MhBone_'+str(i),swing) for i in (152,158,164,170,176,182)])
    for bone,angle in angles:
        pb=arm.pose.bones[bone]
        R=pb.bone.matrix_local.to_3x3()
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=(R.inverted()@Matrix.Rotation(math.radians(angle),3,'X')@R).to_quaternion()
    bpy.context.view_layer.update()
    pts=[v.co.copy() for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    skirt,legs,charm=[BVHTree.FromPolygons(pts,f,all_triangles=True) for f in faces]
    h=skirt.overlap(legs)
    c=charm.overlap(skirt)
    result.append([a,b,mirror,swing,len(h),len(c)])
    if h or c:
        hitpts=[records[i][1] for j,_ in h for i in faces[0][j]]
        print('HIT',result[-1],[(round(min(t),3),round(max(t),3))for t in zip(*hitpts)],flush=True)
    if a in [55,75] and mirror==1 and swing==0:
        cam.data.ortho_scale=1.17
        target=Vector((0,.12,.84))
        cam.location=target+Vector((1.15,3,.35))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(r/('analysis/run'+str(a)+'.png'))
        bpy.ops.render.render(write_still=True)
(r/'analysis/run.json').write_text(json.dumps(result))
