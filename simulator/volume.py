from wind_tunnel import Wing, ROOT
from mesh_wing import MeshWing
import subprocess,json,tempfile,time
from pathlib import Path
import numpy as np
def simulate_3d(wing,*,cells=32,span=2.,until=40,folder='volumes',re=600):
    if not isinstance(wing,(Wing,MeshWing)):wing=MeshWing.from_obj(wing) if Path(wing).suffix.lower()=='.obj' else Wing.from_csv(wing)
    if cells not in (32,48) or not 0.25<=span<=2.75 or not 17<=until<=60: raise ValueError('Check cells, span and duration')
    root=Path(folder).resolve();root.mkdir(exist_ok=True,parents=True)
    d=Path(tempfile.mkdtemp(dir=root,prefix='volume-'))
    if isinstance(wing,MeshWing):
        mask=wing.volume_mask(cells);span=float(np.ptp(wing.points[:,2]))
        np.save(d/'triangles.npy',wing.faces)
    else:
        section=wing.mask(cells)
        inside=abs((np.arange(4*cells)+.5)/cells-2)<span/2
        mask=inside[:,None,None]*section[None,:,:]
    mask.tofile(d/'body.bin')
    np.savetxt(d/'geometry.csv',wing.points,delimiter=',',header='x,y,z' if isinstance(wing,MeshWing) else 'x,y',comments='')
    config=dict(name=wing.name,cells=cells,span=span,until=until,reference_Re=re,collision='regularized' if re==600 else 'TRT',status='started')
    path=d/'volume.json';path.write_text(json.dumps(config))
    print(d,flush=True);t=time.monotonic()
    try:
        subprocess.run([str(ROOT/'volume19.exe'),str(cells),str(until),'body.bin',str(re)],cwd=d,check=True)
        assert (d/'velocity.bin').stat().st_size==161*(3*cells)**3*4
        config.update(status='complete',seconds=time.monotonic()-t)
    except Exception:
        config.update(status='failed');raise
    finally:path.write_text(json.dumps(config,indent=2))
    return d
if __name__=='__main__':
    for name in ('blunt','smooth'): print(simulate_3d(name+'.csv'))
