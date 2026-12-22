"""Run in Blender 5.3 with -- smooth-folder blunt-folder destination.blend"""
import bpy,sys,numpy as np,math,json
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from mesh_wing import MeshWing
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[2]).resolve()
assert not out.exists()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=False
sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100;sc.render.fps=25
sc.frame_start=1;sc.frame_end=241;sc.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('Deep blue');world.use_nodes=True
sc.world=world;world.node_tree.nodes['Background'].inputs[0].default_value=(.003,.010,.027,1)
def add(name,data):
 ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);return ob
def mat(name,rgb,strength=1):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
 tree=m.node_tree;tree.nodes.clear();emit=tree.nodes.new('ShaderNodeEmission');emit.inputs[0].default_value=(*rgb,1);emit.inputs[1].default_value=strength
 out=tree.nodes.new('ShaderNodeOutputMaterial');out.location=(330,0);tree.links.new(emit.outputs[0],out.inputs[0]);return m
cyan=mat('Upper dye • cyan',(.035,.72,1),1.7);amber=mat('Lower dye • amber',(1,.34,.05),1.55)
foil=mat('Section • pearl',(.65,.81,.96))
nt=foil.node_tree
normal=nt.nodes.new('ShaderNodeNewGeometry');normal.location=(-810,0)
light=nt.nodes.new('ShaderNodeVectorMath');light.operation='DOT_PRODUCT';light.inputs[1].default_value=(-.35,-.49,.8);light.location=(-590,0)
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-335,0)
ramp.color_ramp.elements[0].color=(.023,.07,.17,1);ramp.color_ramp.elements[1].color=(.78,.93,1,1)
nt.links.new(normal.outputs['Normal'],light.inputs[0]);nt.links.new(light.outputs['Value'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],nt.nodes.get('Emission').inputs[0])
cam=add('Matching orthographic view',bpy.data.cameras.new('Lab camera'))
sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=7.55
cam.location=(1.39,-8,1.71)
cam.rotation_euler=(Vector((.8,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
right=cam.rotation_euler.to_matrix()@Vector((1,0,0))
for f,angle in [(1,.31),(55,.31),(137,.041),(241,.041)]:
 cam.location=Vector((.8,0,0))+Vector((.59*math.cos(angle),-8*math.cos(angle),8.022*math.sin(angle)))
 cam.rotation_euler=(Vector((.8,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
def dots(ob,m):
 gn=bpy.data.node_groups.new(ob.name+' • marker size','GeometryNodeTree')
 gn.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 gn.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 def node(kind,x,y):
  v=gn.nodes.new(kind);v.location=(x,y);return v
 a=node('NodeGroupInput',-580,240);b=node('NodeGroupOutput',340,240)
 ball=node('GeometryNodeMeshIcoSphere',-580,0);ball.inputs['Radius'].default_value=.0067;ball.inputs['Subdivisions'].default_value=1
 paint=node('GeometryNodeSetMaterial',-320,0);paint.inputs['Material'].default_value=m
 inst=node('GeometryNodeInstanceOnPoints',15,240)
 link=gn.links.new
 link(ball.outputs[0],paint.inputs[0]);link(paint.outputs[0],inst.inputs['Instance']);link(a.outputs[0],inst.inputs['Points']);link(inst.outputs[0],b.inputs[0])
 inst.inputs['Scale'].default_value=(1.65,1,1)
 ob.modifiers.new('Show computed dye positions','NODES').node_group=gn
for k,case in enumerate(args[:2]):
 folder=Path(case).resolve();p=np.loadtxt(folder/'geometry.csv',delimiter=',',skiprows=1)
 info=json.loads((folder/'volume.json').read_text())
 name=info['name'].capitalize()
 shift=right*((k-.5)*3.775)
 # A flat end cap and two rings. Each cross-section is convex in the provided examples.
 if p.shape[1]==3:
  verts=p[:,[0,2,1]].tolist()
  faces=np.load(folder/'triangles.npy').tolist()
 else:
  pts=p.tolist()
  if len(p)==4097 and name=='Blunt':pts=np.vstack((p[:2048:12],p[2048:2050],p[2050::12])).tolist()
  if len(p)==4096 and name=='Smooth':pts=np.vstack((p[:2048:12],p[2048],p[2049::12])).tolist()
  if pts[-1]==pts[0]:pts.pop()
  count=len(pts)
  verts=[(x,z,y) for z in (-info['span']/2,info['span']/2) for x,y in pts]
  faces=[list(reversed(range(count))),list(range(count,count*2))]
  for i in range(count):
   j=(i+1)%count;faces.append((i,j,j+count,i+count))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 ob=add(name+' • wing',mesh);mesh.materials.append(foil)
 import bmesh
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
 for poly in mesh.polygons:poly.use_smooth=len(poly.vertices)==4 and not (k and all(abs(mesh.vertices[i].co.x-.5)<1e-5 for i in poly.vertices))
 bpy.context.view_layer.update()
 test=MeshWing.from_blender(ob)
 actual=test.volume_mask(info['cells'])
 original=np.fromfile(folder/'body.bin',np.uint8).reshape(actual.shape)
 print('Geometry check',name,'3D differences',int((actual!=original).sum()),flush=True)
 assert np.array_equal(actual,original)
 ob.location=shift
 ob['lab_offset']=tuple(shift)
 data=np.load(folder/'dye.npz')
 path=data['xyz'];upper=data['upper']
 for top in [True,False]:
  m=cyan if top else amber
  selected=np.isin(np.arange(len(upper))%9,[0,2,3,4,6,7])
  coords=path[:,(upper==top)&selected][:,:,[0,2,1]].copy()
  coords[coords[:,:,1]<-40]=[-99,0,0]
  me=bpy.data.meshes.new(name+' positions');me.from_pydata(coords[0].tolist(),[],[])
  cloud=add(name+' • '+m.name,me);cloud.location=shift
  for idx,arr in enumerate(coords):
   key=cloud.shape_key_add(name='Step %03d'%(idx+1),from_mix=False)
   if idx==0:me.shape_keys.use_relative=False
   key.interpolation='KEY_LINEAR';key.data.foreach_set('co',np.ascontiguousarray(arr).ravel())
  keys=me.shape_keys
  keys.eval_time=0;keys.keyframe_insert('eval_time',frame=1)
  keys.eval_time=2400;keys.keyframe_insert('eval_time',frame=241)
  for layer in keys.animation_data.action.layers:
   for strip in layer.strips:
    for channelbag in strip.channelbags:
     for curve in channelbag.fcurves:
      for pt in curve.keyframe_points:pt.interpolation='LINEAR'
  dots(cloud,m)
  sc.frame_set(120);assert abs(keys.eval_time-1190)<.01
sc.frame_set(1)
info=bpy.data.texts.new('Read first')
info.write('3D pilot, 25 fps. The two wings have a finite span.\nComputed positions are stored as absolute shape keys. The Geometry Nodes modifiers place small markers at those positions. Shaders set the colours.\nThe scene places the cases apart for comparison. Clear a wing object location before exporting it to the lab. Axes are X downstream, Y span, Z up.\nUse integer frames only. Particle lifetimes and colours are display choices. See the accompanying lab notes for limitations.')
sc.render.filepath='//frames/flow-'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
