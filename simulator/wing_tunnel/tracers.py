"""Integrate dye markers through saved three-component fields in lab coordinates.
Save positions for Blender. Each time slice is separated by 0.1 chord travel times."""
import numpy as np, sys,json
from pathlib import Path
def tracks(folder):
    d=Path(folder);spec=json.loads((d/'volume.json').read_text())
    assert spec['status']=='complete'
    c=spec['cells']
    a=np.memmap(d/'velocity.bin',np.int16,'r').reshape(-1,3*c,3*c//2,3*c,4)
    # Matching releases on both sides of the profile. Eight time steps per saved interval.
    z,y=np.meshgrid([-.97,-.73,-.37,0,.37,.73,.97,1.06,-1.06],[-.24,-.125,-.064,-.032,.032,.064,.125,.24])
    src=np.stack([np.full_like(y,-.45),y,z],axis=-1).reshape(-1,3)
    # Recycle each marker after 4.0 chord travel times, with a new column every 0.05.
    x=np.tile(src,(80,1))
    birth=np.repeat(np.arange(80)*4,len(src))
    offset=np.array([.5,.75,1.5])*c-.5
    extent=np.array([3*c,3*c//2,3*c])
    def vel(pos,field):
        q=pos*c+offset
        i,j,k=np.floor(q).astype(np.int32).T
        u,v,w=(q-np.stack([i,j,k],axis=1)).T[:,:,None]
        def xy(z):
            return (field[z,j,i]*(1-u)+field[z,j,i+1]*u)*(1-v)+(field[z,j+1,i]*(1-u)+field[z,j+1,i+1]*u)*v
        return xy(k)*(1-w)+xy(k+1)*w
    def valid(pos,field):
        q=pos*c+offset
        ok=np.logical_and(q>=0,q<extent-1).all(1)
        i,j,k=np.rint(q[ok]).astype(int).T
        ok[ok]=field[k,j,i,3]>0
        return ok
    result=[];active=np.zeros(len(x),bool); prior=None
    for it in range(1281):
        if it%8==0:
            left=a[it//8].astype('f');right=a[min(160,it//8+1)].astype('f')
        if it%4==0:
            new=(birth==it%320);x[new]=src;active[new]=True
        active[active]=valid(x[active],left)
        if it>=320 and it%4==0:
            frame=x.copy();frame[~active]=[0,0,-100]
            result.append(frame.astype('f'))
        if it==1280:break
        t=(it%8)/8
        p=x[active];v0=vel(p,left)[:,:3]*(1-t)+vel(p,right)[:,:3]*t
        half=p+v0*(.00625/10000)
        ok=valid(half,left);active[active]=ok;t+=.0625
        v=vel(half[ok],left)[:,:3]*(1-t)+vel(half[ok],right)[:,:3]*t
        x[active]+=v*(.0125/10000)
    pts=np.asarray(result)
    assert len(pts)==241 and np.isfinite(pts).all()
    np.savez_compressed(d/'dye.npz',xyz=pts,upper=np.tile(src[:,1]>0,80))
    print(d.name,pts.shape,'visible per frame',int((pts[:,:,-1]>-50).sum(1).mean()),flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:tracks(arg)
