from mathutils.bvhtree import BVHTree
obj=meshes['Hips']
m=obj.data
pendant=[tuple(p.vertices) for p in m.polygons if m.materials[p.material_index].name.startswith('body@')]
cloth=[tuple(p.vertices) for p in m.polygons if m.materials[p.material_index].name.startswith('wst@')]
assert len(pendant)==1284
ids={i for tri in pendant for i in tri}
assert len(ids)==912
# Exclude only the cord end sewn into the sash.
exposed=[tri for tri in pendant if max(m.vertices[i].co.z for i in tri)<1.245]
check={i for tri in exposed for i in tri}
results=[]
for name,bend,twist,left,right in [
    ('pendant',0,0,0,0),('forward',-25,0,5,5),('lean',18,0,12,12),
    ('swing',-12,18,24,6),('turn',-12,-18,6,24),('stride',0,0,32,32),
    ('inward',0,0,-10,-10),('twist',-27,23,15,-5)]:
    for b in arm.pose.bones:b.matrix_basis=Matrix.Identity(4)
    for bone,x,z in [('spine1',bend,twist),('wst_MhBone_152',left,0),('wst_MhBone_158',right,0),
                   ('wst_MhBone_153',left*.35,0),('wst_MhBone_159',right*.35,0)]:
        b=arm.pose.bones[bone]
        a=b.bone.matrix_local.to_3x3()
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=(a.inverted()@Matrix.Rotation(math.radians(x),3,'X')@Matrix.Rotation(math.radians(z),3,'Z')@a).to_quaternion()
    bpy.context.view_layer.update()
    q=[v.co.copy() for v in obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    surface=BVHTree.FromPolygons(q,cloth,all_triangles=True)
    ornament=BVHTree.FromPolygons(q,exposed,all_triangles=True)
    crossing=surface.overlap(ornament)
    dist=min(surface.find_nearest(q[i])[3] for i in check)
    result=dict(pose=name,checked_faces=len(exposed),checked_vertices=len(check),crossings=len(crossing),closest_vertex_mm=1000*dist)
    print('CONTACT',result,flush=True)
    results.append(result)
    if name in ['pendant','swing']:
        cam.data.ortho_scale=.65
        target=Vector((0,.16,1.047))
        cam.location=target+Vector((.18 if name=='pendant' else 1.4,3,.39))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(r/('analysis/'+name+'.png'))
        bpy.ops.render.render(write_still=True)
(r/'analysis/pendant_check.json').write_text(json.dumps(results,indent=2))
