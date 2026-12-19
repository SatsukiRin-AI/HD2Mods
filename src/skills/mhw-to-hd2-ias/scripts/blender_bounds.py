import bpy,collections
bpy.ops.wm.open_mainfile(filepath=str(__import__('pathlib').Path.cwd()/'analysis/manuka_source.blend'))
for o in bpy.data.objects:
 if o.type=='MESH':
  print(o.parent.name,o.data.materials[0].name,len(o.data.vertices),[tuple(round(x,3) for x in c) for c in [o.bound_box[0],o.bound_box[6]]],collections.Counter(o.vertex_groups[g.group].name for v in o.data.vertices for g in v.groups if g.weight>.2).most_common(5))
