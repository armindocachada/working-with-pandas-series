"""Two-dimensional lab. Units use the original chord and the inlet speed."""
from pathlib import Path
import numpy as np, csv, json, subprocess, tempfile
from dataclasses import dataclass
ROOT=Path(__file__).resolve().parent
@dataclass
class Wing:
    points:object
    name:str='profile'
    @classmethod
    def from_csv(cls,path):
        with open(path,encoding='utf-8-sig',newline='') as f:
            return cls([(float(p['x']),float(p['y'])) for p in csv.DictReader(f)],Path(path).stem)
    def mask(self,n):
        p=np.array(self.points,dtype=float)
        if p.ndim!=2 or p.shape[1]!=2 or len(p)<3 or not np.isfinite(p).all():raise ValueError('Supply an ordered, simple, closed x,y outline')
        if p[:,0].min()<-.25 or not .01<=p[:,0].max()<=1.95 or abs(p[:,1]).max()>.68:raise ValueError('Centre the section near (0.5,0) in original chord units')
        x,y=p.T;X,Y=np.roll(p,-1,axis=0).T
        m=np.zeros((4*n,7*n),np.uint8); cols=(np.arange(7*n)+.5)/n-2
        for i,cy in enumerate((np.arange(4*n)+.5)/n-2):
            a=(y>cy)!=(Y>cy)
            crossing=np.sort(x[a]+(cy-y[a])*(X[a]-x[a])/(Y[a]-y[a]))
            m[i]=np.searchsorted(crossing,cols,side='right')%2
        if m.sum()<16:raise ValueError('Profile is too small for this grid')
        return m
