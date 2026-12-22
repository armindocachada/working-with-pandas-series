bl_info={"name":"Virtual Wind Tunnel","author":"Virtual Wind Tunnel","version":(1,0,0),"blender":(5,3,0),"location":"3D Viewport > Sidebar > Tunnel","category":"3D View","description":"Compute a 2D or 3D wake locally with CUDA on Windows"}
import bpy,time,traceback,json,os
from pathlib import Path
from bpy.props import EnumProperty,PointerProperty,StringProperty,FloatProperty,BoolProperty
from . import engine
from .mesh_wing import MeshWing

job={}
def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type=='VIEW_3D':a.tag_redraw()
def finish(status,detail=''):
    c=job['config'];d=job['dir'];c['status']=status
    if detail:c['detail']=detail
    c['seconds']=round(time.monotonic()-job['started'],2)
    engine.write(d,c)
    try:
        if job['scene'].name in bpy.data.scenes:
            job['scene'].tunnel.message=detail or status.capitalize()
    except ReferenceError:pass
    job.clear();redraw()
def stop():
    if job:
        proc=job['process']
        if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
        finish('cancelled','Stopped. Partial run kept separately.')
def tick():
    if not job:return None
    d,c=job['dir'],job['config']
    try:
        proc=job['process']
        if proc.poll() is None:
            if c['status']=='solving':job['fraction']=engine.progress(d,c)
            redraw();return .25
        if proc.returncode:
            log=(d/'run.log').read_text(errors='replace').strip().splitlines()
            extra=log[-1] if log else 'See run.log and diagnostics'
            raise RuntimeError(f"{c['status']} failed ({proc.returncode}): {extra}")
        if c['status']=='solving':
            c['solver_seconds']=round(time.monotonic()-job['started'],2)
            job['fraction']=1.
            job['process']=engine.launch(d,c,True)
            redraw();return .2
        from .display import result
        src=job['scene'];win=job['window']
        new=result(src,d,c)
        if win in list(bpy.context.window_manager.windows) and win.scene==src:
            win.scene=new
            for a in win.screen.areas:
                if a.type=='VIEW_3D':
                    space=a.spaces.active
                    space.camera=new.camera
                    space.region_3d.view_perspective='ORTHO'
                    space.region_3d.view_location=(1.14,0.,0.)
                    space.region_3d.view_rotation=new.camera.rotation_euler.to_quaternion()
                    space.region_3d.view_distance=2.86 if c['mode']=='D3' else 2.58
                    space.shading.light='STUDIO'
                    space.shading.studio_light='paint.sl'
                    space.overlay.show_overlays=False
                    space.shading.type='SOLID';space.shading.color_type='MATERIAL'
                    space.shading.background_type='WORLD'
        finish('complete','Complete. See the replay scene.')
    except Exception as e:
        with (d/'run.log').open('a') as f:traceback.print_exc(file=f)
        finish('failed',str(e))
    return None

class WTSettings(bpy.types.PropertyGroup):
    wing:PointerProperty(name='Wing',type=bpy.types.Object,poll=lambda self,ob:ob.type=='MESH')
    mode:EnumProperty(name='Calculation',items=[('D2','2D section','Midspan slice'),('D3','3D wing','Complete mesh')],default='D3')
    res2:EnumProperty(name='Grid',items=[(str(n),str(n)+' cells / chord','') for n in (96,128,160)],default='96')
    res3:EnumProperty(name='Grid',items=[(str(n),str(n)+' cells / chord','') for n in (32,48)],default='32')
    re:EnumProperty(name='Reynolds',items=[('240','240','TRT'),('600','600','Regularized')],default='600')
    chord:FloatProperty(name='Reference chord',description='Blender units per full original chord. Keep fixed when cutting the wing',default=1.,min=.0001,precision=4)
    vectors:BoolProperty(name='Airflow arrows',default=True)
    smoke:BoolProperty(name='Smoke trails',default=True)
    csv:BoolProperty(name='Export probe CSV',default=True)
    px:FloatProperty(name='X',default=1.25,min=-.45,max=2.45,precision=3)
    py:FloatProperty(name='Height',default=0,min=-.7,max=.7,precision=3)
    destination:StringProperty(name='Runs',subtype='DIR_PATH',default=str(Path.home()/'Documents'/'Wind Tunnel Runs'))
    folder:StringProperty(subtype='DIR_PATH')
    message:StringProperty(default='')
    original:PointerProperty(type=bpy.types.Scene)

class WT_OT_sample(bpy.types.Operator):
    bl_idname='wt.sample';bl_label='Add test wing';bl_options={'UNDO'}
    kind:EnumProperty(items=[('Smooth','Smooth',''),('Blunt','Blunt','')])
    def execute(self,context):
        from .display import mesh_obj
        w=MeshWing.from_obj(engine.ROOT/(self.kind+'.obj'))
        scene=context.scene
        obj=mesh_obj(scene,self.kind+' wing',w.points,w.faces)
        if scene.get('wt_starter',False) and scene.tunnel.wing and scene.tunnel.wing.get('wt_example',False):
            scene.tunnel.wing.hide_set(True)
            scene.tunnel.wing.hide_render=True
        obj['wt_example']=True
        for a in context.selected_objects:a.select_set(False)
        obj.select_set(True);context.view_layer.objects.active=obj
        scene.tunnel.wing=obj;scene.tunnel.chord=1.
        return {'FINISHED'}
class WT_OT_use(bpy.types.Operator):
    bl_idname='wt.use_active';bl_label='Use selected mesh'
    def execute(self,context):
        ob=context.active_object
        if ob is None or ob.type!='MESH':
            self.report({'ERROR'},'Select a wing mesh first');return {'CANCELLED'}
        context.scene.tunnel.wing=ob
        return {'FINISHED'}
class WT_OT_run(bpy.types.Operator):
    bl_idname='wt.run';bl_label='Run Simulation';bl_description='Snapshot the selected wing and run the local CUDA solver'
    @classmethod
    def poll(cls,ctx):return not job and ctx.mode=='OBJECT' and not ctx.scene.tunnel.original
    def execute(self,context):
        scene=context.scene;s=scene.tunnel
        try:
            if not (s.smoke or s.vectors or s.csv):raise ValueError('Choose at least one output')
            ob=s.wing or context.active_object
            if not ob or ob.name not in scene.objects:raise ValueError('Choose a mesh in this scene')
            d,c=engine.prepare(ob,s)
            proc=engine.launch(d,c)
            s.message='';s.folder=str(d);s.wing=ob
            job.update(dir=d,config=c,scene=scene,window=context.window,started=time.monotonic(),process=proc,fraction=0.)
            if not bpy.app.timers.is_registered(tick):bpy.app.timers.register(tick,first_interval=.2)
            redraw();return {'FINISHED'}
        except Exception as exc:
            s.message=str(exc);self.report({'ERROR'},str(exc));return {'CANCELLED'}
class WT_OT_stop(bpy.types.Operator):
    bl_idname='wt.stop';bl_label='Stop run'
    def execute(self,context):stop();return {'FINISHED'}
class WT_OT_back(bpy.types.Operator):
    bl_idname='wt.back';bl_label='Back to setup'
    def execute(self,context):
        orig=context.scene.tunnel.original
        if not orig:return {'CANCELLED'}
        if context.screen.is_animation_playing:bpy.ops.screen.animation_cancel(restore_frame=False)
        context.window.scene=orig
        for a in context.window.screen.areas:
            if a.type=='VIEW_3D':
                v=a.spaces.active;v.camera=orig.camera
                if orig.get('wt_starter',False):
                    v.region_3d.view_perspective='ORTHO';v.region_3d.view_rotation=orig.camera.rotation_euler.to_quaternion() if orig.camera else v.region_3d.view_rotation
                    v.region_3d.view_distance=2.45;v.region_3d.view_location=(.65,0.,0.)
                else:
                    v.region_3d.view_perspective='PERSP'
                    v.overlay.show_overlays=True
        return {'FINISHED'}
class WT_OT_play(bpy.types.Operator):
    bl_idname='wt.play';bl_label='Play / pause replay'
    def execute(self,ctx):bpy.ops.screen.animation_play();return {'FINISHED'}
class WT_OT_folder(bpy.types.Operator):
    bl_idname='wt.folder';bl_label='Open run folder'
    def execute(self,ctx):
        d=Path(ctx.scene.tunnel.folder)
        if not d.is_dir() or not d.is_absolute():return {'CANCELLED'}
        bpy.ops.wm.path_open(filepath=str(d));return {'FINISHED'}
class WT_OT_table(bpy.types.Operator):
    bl_idname='wt.table';bl_label='View probe CSV'
    def execute(self,ctx):
        file=Path(ctx.scene.tunnel.folder)/'probe.csv'
        if not file.is_file():return {'CANCELLED'}
        txt=bpy.data.texts.load(str(file))
        txt.cursor_set(0,character=0)
        ctx.area.type='TEXT_EDITOR'
        ed=ctx.area.spaces.active
        ed.text=txt;ed.font_size=21;ed.show_line_numbers=True
        return {'FINISHED'}
class WT_PT_lab(bpy.types.Panel):
    bl_idname='WT_PT_lab';bl_label='Virtual Wind Tunnel';bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Tunnel'
    def draw(self,ctx):
        import textwrap
        l=self.layout;s=ctx.scene.tunnel
        l.use_property_decorate=False
        if s.original:
            l.label(text='Computed replay',icon='CHECKMARK')
            for line in ctx.scene.get('wt_details','').splitlines():l.label(text=line)
            l.operator('wt.play',icon='PLAY')
            for obj in ctx.scene.objects:
                if obj.get('wt_overlay'):
                    l.prop(obj,'hide_viewport',text=obj.name.split('.')[0],toggle=True,invert_checkbox=True)
            l.operator('wt.back',icon='BACK')
        else:
            col=l.column();col.enabled=not bool(job)
            col.prop(s,'wing')
            col.operator('wt.use_active',icon='EYEDROPPER')
            if not s.wing or ctx.scene.get('wt_starter',False):
                row=col.row(align=True)
                for k in ['Smooth','Blunt']:row.operator('wt.sample',text=k,icon='ADD').kind=k
            box=col.box();box.prop(s,'mode',expand=True)
            box.prop(s,'res3' if s.mode=='D3' else 'res2')
            if s.mode=='D3':box.prop(s,'re')
            else:box.label(text='Reynolds number     600')
            box.prop(s,'chord')
            box=col.box()
            for prop in ('vectors','smoke','csv'):box.prop(s,prop)
            if s.csv:
                row=box.row(align=True);row.prop(s,'px');row.prop(s,'py')
            col.prop(s,'destination')
            if job:
                cc=job['config']
                l.label(text='CUDA  /  '+cc['solver'],icon='SYSTEM')
                if cc['status']=='solving':
                    l.progress(factor=job['fraction'],type='BAR',text=f"Solving   {job['fraction']:.0%}")
                else:l.label(text='Building the replay…',icon='TIME')
                l.operator('wt.stop',icon='CANCEL')
            else:
                row=l.row();row.scale_y=1.55;row.operator('wt.run',icon='PLAY')
                for x in textwrap.wrap(s.message,max(23,int(ctx.region.width/9))):l.label(text=x)
        if s.folder:l.operator('wt.folder',icon='FILE_FOLDER')
        if s.original and (Path(s.folder)/'probe.csv').is_file():
            l.operator('wt.table',icon='SPREADSHEET')

classes=(WTSettings,WT_OT_sample,WT_OT_use,WT_OT_run,WT_OT_stop,WT_OT_back,WT_OT_play,WT_OT_folder,WT_OT_table,WT_PT_lab)
@bpy.app.handlers.persistent
def on_load(*args):stop()
def register():
    for c in classes:bpy.utils.register_class(c)
    bpy.types.Scene.tunnel=PointerProperty(type=WTSettings)
    bpy.app.handlers.load_pre.append(on_load)
def unregister():
    stop()
    if bpy.app.timers.is_registered(tick):bpy.app.timers.unregister(tick)
    if on_load in bpy.app.handlers.load_pre:bpy.app.handlers.load_pre.remove(on_load)
    del bpy.types.Scene.tunnel
    for c in reversed(classes):bpy.utils.unregister_class(c)
