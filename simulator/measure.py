from pathlib import Path
import json,numpy as np
def measure(folder):
    d=Path(folder)
    info=json.loads((d/'volume.json').read_text())
    if info['status']!='complete':raise ValueError('Incomplete calculation')
    n=info['cells']
    a=np.memmap(d/'velocity.bin','<i2',mode='r').reshape(-1,n*3,n*3//2,n*3,4)
    k=3*n//2;j=3*n//4;i=7*n//4
    samples=a[:,k-1:k+1,j-1:j+1,i-1:i+1,:]
    if not np.all(samples[:,:,:, :,3]):raise ValueError('Probe overlaps solid')
    v=samples[:,:,:,:,1].mean((1,2,3))/10000
    t=np.arange(len(v))*.1+info['until']-16
    np.savetxt(d/'centre.csv',np.stack([t,v],1),header='chord_travel_time,vertical_over_inlet',comments='',delimiter=',',fmt='%.8f')
    crosses=np.where((v[1:]>=0)&(v[:-1]<0))[0];tt=t[crosses]-.1*v[crosses]/(v[crosses+1]-v[crosses])
    checks=np.genfromtxt(d/'checks.csv',names=True,delimiter=',')[-32:]
    stats=dict(profile=info['name'],cells_per_chord=n,min_v=float(v.min()),max_v=float(v.max()),std_last_8=float(v[-80:].std()),frequency_per_travel_time=round(float(1/np.diff(tt).mean()),5) if len(tt)>3 and v.std()>.005 else None,peak_mach=float(max(checks['max_mach'])),flux_mismatch_pct=100*abs(1-checks['outflow'].mean()/checks['inflow'].mean()),seconds=info['seconds'])
    (d/'summary.json').write_text(json.dumps(stats,indent=2));print(stats)
    return v
if __name__=='__main__':
    import sys
    for folder in sys.argv[1:]:measure(folder)
