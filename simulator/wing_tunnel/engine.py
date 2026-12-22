"""Take a frozen geometry snapshot, rasterise and dispatch a local CUDA process."""
import bpy,sys,time,subprocess,shutil,tempfile,json
from pathlib import Path
import numpy as np
from .mesh_wing import MeshWing
ROOT=Path(__file__).resolve().parent

def write(d,c):
    (d/'run.json').write_text(json.dumps(c,indent=2))

def snapshot(obj,settings):
    if not obj or obj.type!='MESH' or obj.mode!='OBJECT':raise ValueError('Select a closed mesh in Object Mode')
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        if not len(m.loop_triangles):raise ValueError('The wing has no faces')
        p=np.array([tuple(ev.matrix_world @ v.co) for v in m.vertices])[:,[0,2,1]]
        f=[tuple(tr.vertices) for tr in m.loop_triangles]
    finally:ev.to_mesh_clear()
    origin=np.array([p[:,0].min(),ev.matrix_world.translation.z,(p[:,2].min()+p[:,2].max())/2])
    p=(p-origin)/settings.chord
    w=MeshWing(p,f,obj.name)
    return w,origin.tolist()

def prepare(obj,s):
    wing,origin=snapshot(obj,s)
    three=s.mode=='D3';n=int(s.res3 if three else s.res2)
    duration=48 if three else 31
    re=int(s.re) if three else 600
    if three:
        mask=wing.volume_mask(n);geo=wing.points
        exe='volume19.exe';body='body.bin';args=[n,duration,body,re]
    else:
        section=wing.section(0.)
        mask=section.mask(n);geo=np.asarray(section.points)
        exe='tunnel.exe';body='solid.bin';args=[n,float(geo[:,0].max()),23,duration,body]
    if s.csv:
        q=(np.array([s.px,s.py])+[2,2])*n-.5
        i,j=np.floor(q).astype(int)
        if not (1.5*n<=i<4.5*n-1 and 1.25*n<=j<2.75*n-1):raise ValueError('Probe outside recorded area')
        patch=mask[2*n-1:2*n+1,j:j+2,i:i+2] if three else mask[j:j+2,i:i+2]
        if patch.any():raise ValueError('Probe touches the wing. Move it farther into the air.')
    if not s.destination.strip():raise ValueError('Choose a local output folder')
    parent=Path(bpy.path.abspath(s.destination)).expanduser().resolve()
    parent.mkdir(parents=True,exist_ok=True)
    space=161*108*n**3 if three else 1001*18*n*n
    if shutil.disk_usage(parent).free<space+310000000:raise ValueError('Insufficient space for velocities and replay')
    d=Path(tempfile.mkdtemp(prefix=time.strftime('%Y%m%d-%H%M%S-'),dir=parent))
    c=dict(name=obj.name,mode=s.mode,cells=n,re=re,until=duration,mask=body,origin=origin,chord=s.chord,
           span=float(np.ptp(wing.points[:,2])),csv=s.csv,smoke=s.smoke,vectors=s.vectors,
           probe=[s.px,s.py],solid_cells=int(mask.sum()),total_cells=int(mask.size),solver=exe,
           args=list(map(str,args)),status='prepared',axes='x downstream, y up, z span',inlet_lattice=.064)
    np.savetxt(d/'geometry.csv',geo,delimiter=',',header='x,y,z' if three else 'x,y',comments='',fmt='%.17g')
    if three:np.save(d/'triangles.npy',wing.faces)
    mask.tofile(d/body)
    write(d,c)
    return d,c

def launch(d,c,post=False):
    if post:
        py=Path(sys.prefix)/'bin'/'python.exe'
        if not py.is_file():raise FileNotFoundError('Blender bundled Windows Python was not found')
        command=[str(py),'-I',str(ROOT/'post.py')]
    else:
        command=[str(ROOT/c['solver']),*c['args']]
    c['status']='processing' if post else 'solving'
    write(d,c)
    with (d/'run.log').open('ab') as log:
        return subprocess.Popen(command,cwd=d,stdout=log,stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)

def progress(d,c):
    path=d/('checks.csv' if c['mode']=='D3' else 'probe_%d_0.csv'%c['cells'])
    try:
        return min(1.,float(path.read_text().splitlines()[-1].split(',')[0])/c['until'])
    except (ValueError,OSError,IndexError):return 0.
