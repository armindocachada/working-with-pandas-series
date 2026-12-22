"""Build a self-contained replay scene. Never modify the input wing or its animation."""
import bpy,bmesh,numpy as np
from mathutils import Vector
from math import pi
def material(label,rgb):
    m=bpy.data.materials.new(label);m.diffuse_color=(*rgb,1.);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs:bs.inputs['Base Color'].default_value=(*rgb,1.)
    return m
def mesh(scene,name,points,faces,colors):
    me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.update()
    for c in colors:me.materials.append(c)
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
    return ob
def mesh_obj(sc,name,points,faces):
    ob=mesh(sc,name,points[:,[0,2,1]].tolist(),faces.tolist(),[material('Pearl',(.52,.72,.87))])
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    for p in ob.data.polygons:p.use_smooth=abs(p.normal.y)<.98 and abs(p.normal.x)<.996
    return ob
def keyed(obj,series):
    obj['wt_overlay']=True
    for i,coords in enumerate(series):
        k=obj.shape_key_add(name=f'Step {i+1:03}',from_mix=False)
        if not i:obj.data.shape_keys.use_relative=False
        k.interpolation='KEY_LINEAR';k.data.foreach_set('co',np.ascontiguousarray(coords,dtype=np.float32).ravel())
    keys=obj.data.shape_keys
    for fr in (1,len(series)):
        keys.eval_time=(fr-1)*10
        keys.keyframe_insert('eval_time',frame=fr)
    for layer in keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for pt in curve.keyframe_points:pt.interpolation='LINEAR'
def streaks(sc,d,is3):
    data=np.load(d/'dye.npz')
    take=np.isin(np.arange(len(data['upper']))%9,[1,2,3,4,5,7,8]) if is3 else np.ones(len(data['upper']),bool)
    p=data['xyz'][:,take,:][:,:,[0,2,1]].copy()
    top=data['upper'][take]
    if not is3:p[:,:,1]=-.005
    a=p[np.maximum(0,np.arange(len(p))-1)]
    b=p[np.minimum(len(p)-1,np.arange(len(p))+1)]
    v=b-a
    speed=np.linalg.norm(v,axis=-1)
    ok=(speed<.23)&(speed>1e-6)&(np.abs(p[:,:,1])<2)
    normal=np.stack([-v[:,:,2],np.zeros_like(speed),v[:,:,0]],axis=2)
    normal*=((.0028 if is3 else .00124)/np.maximum(np.linalg.norm(normal,axis=-1),1.e-6))[:,:,None]
    tip=p+normal;tail=p-v*(.32 if is3 else .41)
    coords=np.stack([tip,p-normal,tail-normal*.32,tail+normal*.32],axis=2)
    coords[~ok]=[0,0,0]
    verts=coords.reshape(len(p),-1,3)
    ob=mesh(sc,'Smoke trails',verts[0].tolist(),np.arange(len(top)*4).reshape(-1,4).tolist(),
            [material('Below • amber',(1.,.32,.035)),material('Above • cyan',(.06,.73,1.))])
    ob.data.polygons.foreach_set('material_index',top.astype('i'))
    keyed(ob,verts)
def arrows(sc,d,is3):
    vec=np.load(d/'vectors.npz');x,z=vec['xy'].T
    v=vec['vel'];u,w=v[:,:,0],v[:,:,1]
    s=np.maximum(np.hypot(u,w),.001);k=np.minimum(s,1.45)*.064
    shape=[(-.40,-.046),(.18,-.046),(.18,-.175),(.60,0),(.18,.175),(.18,.046),(-.40,.046)]
    pts=np.zeros((241,len(x),len(shape),3),'f')
    for idx,(a,b) in enumerate(shape):
        pts[:,:,idx,0]=x+(a*u-b*w)*k/s
        pts[:,:,idx,1]=float(vec['span']) if is3 else -.012
        pts[:,:,idx,2]=z+(a*w+b*u)*k/s
    verts=pts.reshape(241,-1,3)
    ob=mesh(sc,'Airflow arrows',verts[0].tolist(),np.arange(len(x)*7).reshape(-1,7).tolist(),
        [material('Velocity',(.47,1.,.80))])
    keyed(ob,verts)
def result(src,d,c):
    is3=c['mode']=='D3'
    sc=bpy.data.scenes.new('Replay • '+c['name']+' • '+('3D' if is3 else '2D'))
    sc.tunnel.original=src;sc.tunnel.folder=str(d)
    sc.frame_start=1;sc.frame_end=241;sc.render.fps=25
    sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.color_type='MATERIAL'
    sc.display.shading.light='STUDIO';sc.display.shading.studio_light='paint.sl'
    sc.display.shading.background_type='WORLD';sc.display.render_aa='FXAA'
    sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new('Midnight');sc.world.color=(.004,.012,.032)
    sc.render.filepath=str(d/'frames'/'wind-')
    sc.view_settings.view_transform='Standard'
    p=np.loadtxt(d/'geometry.csv',delimiter=',',skiprows=1)
    if is3:mesh_obj(sc,'Frozen wing',p,np.load(d/'triangles.npy'))
    else:mesh(sc,'Centre section',[(x,0,y) for x,y in p],[tuple(range(len(p)))],[material('Profile',(.55,.75,.91))])
    if c['smoke']:streaks(sc,d,is3)
    if c['vectors']:arrows(sc,d,is3)
    details=['3D mesh' if is3 else '2D centre slice',f"{c['cells']} cells per chord",f"Reynolds number   {c['re']}"]
    if c['csv']:
        x,h=c['probe']
        curve=bpy.data.curves.new('Probe','CURVE');curve.dimensions='3D';curve.bevel_depth=.0035;curve.bevel_resolution=2
        spline=curve.splines.new('POLY');spline.points.add(47)
        for j,v in enumerate(spline.points):v.co=(x+.028*np.cos(j*pi/24),0 if is3 else -.02,h+.028*np.sin(j*pi/24),1)
        spline.use_cyclic_u=True;curve.materials.append(material('Probe gold',(1.,.79,.05)))
        ob=bpy.data.objects.new('Probe ring',curve);sc.collection.objects.link(ob);ob['wt_overlay']=True
        csv=np.loadtxt(d/'probe.csv',delimiter=',',skiprows=1)
        details+=['probe.csv   •   '+str(len(csv))+' rows',f'Mean horizontal   {csv[:,1].mean():+.1%}']
    details+=['Velocity relative to inlet']
    sc['wt_details']='\n'.join(details)
    camera=bpy.data.cameras.new('Replay camera');camera.type='ORTHO';camera.ortho_scale=3.68 if is3 else 3.0
    ob=bpy.data.objects.new('Replay camera',camera);sc.collection.objects.link(ob);sc.camera=ob
    target=Vector((.92,0,0))
    ob.location=target+Vector((2.2,-8,4.85) if is3 else (0,-8,0))
    ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    sc.frame_set(1)
    return sc
