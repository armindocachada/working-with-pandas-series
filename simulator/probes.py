"""Read a saved velocity history at a physical location in the lab volume."""
import json,numpy as np
from pathlib import Path
def sample(folder, x=1.25, y=0, z=0):
    d=Path(folder)
    info=json.loads((d/'volume.json').read_text())
    if info['status']!='complete': raise ValueError('Incomplete run')
    n=info['cells']
    data=np.memmap(d/'velocity.bin','<i2',mode='r').reshape(-1,3*n,3*n//2,3*n,4)
    q=(np.array([x,y,z])+[.5,.75,1.5])*n-.5
    lower=np.floor(q).astype(int)
    if (lower<0).any() or (lower+1>=[3*n,3*n//2,3*n]).any():raise ValueError('Sample outside recorded window')
    result=np.zeros((len(data),3))
    for offset in np.ndindex(2,2,2):
        weight=np.prod(np.where(offset,q-lower,1-q+lower))
        if not weight:continue
        i,j,k=lower+offset; u=data[:,k,j,i,:]
        if not u[:,3].all():raise ValueError('Probe crosses wing')
        result+=u[:,:3]*(weight/10000)
    return np.column_stack([np.arange(len(data))*.1+info['until']-16,result])
def export(folder,path):
    a=sample(folder); b=sample(folder,1.65)
    np.savetxt(path,np.column_stack([a[:,0],a[:,2],b[:,2]]),delimiter=',',header='time,near,far',comments='',fmt='%.8f')
if __name__=='__main__':
    import sys
    export(sys.argv[1],sys.argv[2])
