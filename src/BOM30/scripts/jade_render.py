import bpy, numpy as np, math, sys
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=10
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
sc.render.resolution_x=1440
sc.render.resolution_y=1000
sc.render.resolution_percentage=100
sc.render.filepath=str(root/'work'/'jade.png')
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.27,.38,1)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
def tex(t,slot):
 d=np.fromfile(root/'work/raw'/('jade_'+t+'_'+slot+'_S.dds'),dtype='u1',offset=148,count=1024*1024*4).reshape(1024,1024,4)
 a=d.astype('f4')/255
 a[:,:,:3]=np.where(a[:,:,:3]<=.04045,a[:,:,:3]/12.92,((a[:,:,:3]+.055)/1.055)**2.4)
 a[:,:,3]=1
 im=bpy.data.images.new(t+slot,1024,1024,float_buffer=True)
 im.pixels.foreach_set(a.ravel());im.update()
 return im
def obj(name,data,pos):
 ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);ob.location=pos
 return ob
def point(ob,t):
 ob.rotation_euler=(Vector(t)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(pos,energy,col,r):
 dat=bpy.data.lights.new('lamp','AREA');dat.energy=energy;dat.color=col;dat.shape='DISK';dat.size=r
 ob=obj('lamp',dat,pos);point(ob,(0,0,.24))
light((-2,-4,4.9),410,(1,.88,.76),3.4)
light((2.8,1,2.6),310,(.61,.8,1),2.4)
light((-1,2,.4),140,(.54,.48,1),1.7)
light((3,-3.2,-.6),115,(1,.6,.42),1.9)
for i,t in enumerate(['ala','safi']):
 data=np.load(root/'work'/(t+'_preview.npz'))
 mesh=bpy.data.meshes.new(t)
 mesh.from_pydata(data['verts'].tolist(),[],data['faces'].tolist())
 mesh.update()
 uv=mesh.uv_layers.new()
 uvs=data['uv'][data['faces'].ravel()]
 uv.data.foreach_set('uv',uvs.astype('f4').ravel())
 mat=bpy.data.materials.new(t);mat.use_nodes=True
 tree=mat.node_tree;bs=tree.nodes.get('Principled BSDF')
 bs.inputs['Roughness'].default_value=.34;bs.inputs['Metallic'].default_value=.33
 for slot,key in [('base','Base Color'),('emit','Emission Color')]:
  im=tree.nodes.new('ShaderNodeTexImage');im.image=tex(t,slot)
  tree.links.new(im.outputs[0],bs.inputs[key])
 bs.inputs['Emission Strength'].default_value=1.85
 mesh.materials.append(mat)
 o=obj(t,mesh,((i-.5)*1.59-.22,0,0))
 o.rotation_euler[2]=math.radians(-111 if i==0 else -65)
 for poly in mesh.polygons:
  poly.use_smooth=not(i==0 and np.all((uvs[poly.loop_start:poly.loop_start+3,0]<.25)&(uvs[poly.loop_start:poly.loop_start+3,1]>.25)&(uvs[poly.loop_start:poly.loop_start+3,1]<.5)))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.69))
pl=bpy.context.object
mat=bpy.data.materials.new('ground');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs[0].default_value=(.016,.022,.04,1);bs.inputs['Roughness'].default_value=.5
pl.data.materials.append(mat)
cam=obj('cam',bpy.data.cameras.new('cam'),(0,-7,2.35))
point(cam,(0,0,.36));cam.data.type='ORTHO';cam.data.ortho_scale=3.53;sc.camera=cam
bpy.ops.render.render(write_still=True)
