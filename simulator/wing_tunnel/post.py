"""Separate process. Uses Blender's bundled Python and NumPy, never bpy."""
from pathlib import Path
import sys, json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tracers import tracks
from probes import sample

def planar(d,n):
    f=np.memmap(d/f'flow_{n}_0.bin','<i2','r').reshape(1001,3*n//2,3*n,2)
    mask=np.fromfile(d/'solid.bin','u1').reshape(4*n,7*n)[5*n//4:11*n//4,3*n//2:9*n//2].astype(bool)
    return f,mask

def plane_probe(f,mask,n,x,y):
    q=(np.array([x,y])+[.5,.75])*n-.5
    i,j=np.floor(q).astype(int)
    if i<0 or j<0 or i+1>=3*n or j+1>=n*1.5 or mask[j:j+2,i:i+2].any():
        raise ValueError('Place the probe in air inside the sampled area')
    a,b=q-[i,j]
    v=(f[:,j:j+2,i:i+2]*np.outer([1-b,b],[1-a,a])[None,:,:,None]).sum((1,2))/10000
    return np.column_stack((23+np.arange(len(f))/125,v))

def plane_tracks(d,f,mask,n):
    rng=np.random.default_rng(42)
    p=rng.uniform([-.46,-.41],[2.16,.41],size=(2400,2))
    top=p[:,1]>0
    old=p.copy()
    def sample2(p,a):
        q=(p+[.5,.75])*n-.5
        i,j=np.floor(q).astype(int).T
        i=i.clip(0,3*n-2);j=j.clip(0,3*n//2-2)
        u,v=(q-np.c_[i,j]).T[:,:,None]
        return ((a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v)/10000
    frames=[]
    for k in range(1001):
        if k>=40 and k%4==0:frames.append(np.c_[p,np.zeros(len(p))].astype('f'))
        if k==1000:break
        h=p+.004*sample2(p,f[k])
        p+=.004*(sample2(h,f[k])+sample2(h,f[k+1]))
        i,j=np.floor((p+[.5,.75])*n).astype(int).T
        dead=(p[:,0]>2.22)|(p[:,0]<-.47)|(np.abs(p[:,1])>.46)|mask[j.clip(0,mask.shape[0]-1),i.clip(0,mask.shape[1]-1)]
        p[dead,0]=rng.uniform(-.47,-.415,dead.sum())
        p[dead,1]=np.where(top[dead],1,-1)*rng.uniform(.008,.41,dead.sum())
    np.savez_compressed(d/'dye.npz',xyz=frames,upper=top)

def vector_grid(d,field,n,is3,mask):
    x=np.arange(-.28,2.2,.11);y=np.arange(-.39,.40,.078)
    i,j=np.meshgrid(np.floor((x+.5)*n).astype(int),np.floor((y+.75)*n).astype(int))
    i=i.ravel();j=j.ravel()
    k=int(1.5*n)
    valid=field[0,k,j,i,3]>0 if is3 else ~mask[j,i]
    i=i[valid];j=j[valid]
    a=field[:,k,j,i,:2] if is3 else field[:,j,i,:2]
    t=np.arange(241)*.5+40 if is3 else 40+4*np.arange(241)
    l=t.astype(int);u=(t-l)[:,None,None]
    v=((1-u)*a[l]+u*a[np.minimum(l+1,len(a)-1)])/10000.
    xy=np.c_[(i+.5)/n-.5,(j+.5)/n-.75]
    np.savez_compressed(d/'vectors.npz',xy=xy,vel=v.astype('f'),span=(k+.5)/n-1.5 if is3 else 0.)

def prepare(d,c):
    n=c['cells'];is3=c['mode']=='D3'
    if is3:
        f=np.memmap(d/'velocity.bin','<i2','r').reshape(161,3*n,3*n//2,3*n,4)
        mask=None
        info=dict(c,status='complete',collision='regularized' if c['re']==600 else 'TRT')
        (d/'volume.json').write_text(json.dumps(info,indent=2))
    else:f,mask=planar(d,n)
    log=np.loadtxt(d/('checks.csv' if is3 else f'probe_{n}_0.csv'),delimiter=',',skiprows=1)
    if not np.isfinite(log).all() or log[:,1].min()<=0:raise ValueError('Invalid solver diagnostics')
    if c['csv']:
        x,y=c['probe']
        s=sample(d,x,y,0) if is3 else plane_probe(f,mask,n,x,y)
        if not np.isfinite(s).all():raise ValueError('Nonfinite probe')
        np.savetxt(d/'probe.csv',s,delimiter=',',fmt='%.8f',header='time_star,u_over_inlet,v_over_inlet'+(',w_over_inlet' if is3 else ''),comments='')
    if c['vectors']:vector_grid(d,f,n,is3,mask)
    if c['smoke']:
        if is3:tracks(d)
        else:plane_tracks(d,f,mask,n)
    print('Postprocessing complete',flush=True)
if __name__=='__main__':
    d=Path.cwd()
    prepare(d,json.loads((d/'run.json').read_text()))
