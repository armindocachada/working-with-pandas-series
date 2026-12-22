import bpy,sys,os,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import wing_tunnel as wt
def create():
    if not hasattr(bpy.types.Scene,'tunnel'):wt.register()
    sc=bpy.context.scene;sc.name='Experiment';sc['wt_starter']=True
    # Only called at startup of the separate, clean demonstration session.
    for item in list(sc.objects):sc.collection.objects.unlink(item) if item.name in sc.collection.objects else [c.objects.unlink(item) for c in list(item.users_collection)]
    bpy.ops.wt.sample(kind='Blunt')
    sc.world=bpy.data.worlds.new('Night');sc.world.color=(.004,.012,.032)
    sc.view_settings.view_transform='Standard';sc.render.fps=25
    cop=bpy.data.cameras.new('Setup');cop.type='ORTHO';cop.ortho_scale=3.68
    cam=bpy.data.objects.new('Setup camera',cop);sc.collection.objects.link(cam);sc.camera=cam
    cam.location=Vector((.56,0,0))+Vector((2.2,-8,4.85))
    cam.rotation_euler=(Vector((.56,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
    return sc
def panel(area,sc):
    v=area.spaces.active;v.show_region_ui=True
    v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='MATERIAL'
    v.shading.light='STUDIO';v.shading.studio_light='paint.sl';v.shading.background_type='WORLD'
    v.camera=sc.camera;r=v.region_3d
    r.view_location=(.65,0,0);r.view_rotation=sc.camera.rotation_euler.to_quaternion();r.view_distance=2.45
    r.view_perspective='ORTHO';area.tag_redraw()
def tab(area):
    reg=next(r for r in area.regions if r.type=='UI')
    with bpy.context.temp_override(area=area,region=reg):
        reg.active_panel_category='Tunnel'
    area.tag_redraw()
def start():
    sc=create()
    a=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    panel(a,sc)
    bpy.app.timers.register(lambda:tab(a),first_interval=.85)
if __name__=='__main__':
    if bpy.context.blend_data.filepath or '--factory-startup' not in sys.argv:raise RuntimeError('Use the supplied launcher in a fresh Blender session')
    bpy.context.preferences.view.show_splash=False
    bpy.app.timers.register(start,first_interval=.45)
