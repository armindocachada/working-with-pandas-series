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
def simulate(wing,*,cells=96,folder='runs',record_from=24,until=40):
    if not isinstance(wing,Wing):wing=Wing.from_csv(wing)
    if cells not in (64,96,128,160,192) or not (isinstance(until,int) and isinstance(record_from,int) and 1<=record_from<until<=100):raise ValueError('Unsupported grid or times')
    mask=wing.mask(cells)
    root=Path(folder).resolve();root.mkdir(exist_ok=True,parents=True)
    d=Path(tempfile.mkdtemp(prefix='wake-',dir=root))
    mask.tofile(d/'solid.bin');end=float(np.max(np.asarray(wing.points)[:,0]))
    config=dict(name=wing.name,cells=cells,record_from=record_from,until=until,reference_Re=600,inlet_speed_lattice=.064,units='original chord and inlet speed',status='started')
    np.savetxt(d/'geometry.csv',wing.points,delimiter=',',header='x,y',comments='',fmt='%.17g')
    log=d/'run.json';log.write_text(json.dumps(config,indent=2))
    try:
        with (d/'solver.log').open('w') as out:
            subprocess.run([str(ROOT/'tunnel.exe'),str(cells),str(end),str(record_from),str(until),'solid.bin'],cwd=d,check=True,stdout=out,stderr=subprocess.STDOUT)
        run=Run(d)
        if len(run.field)!=(until-record_from)*125+1 or not np.isfinite(np.loadtxt(run.probes,skiprows=1,delimiter=',')).all():raise ValueError('Incomplete or nonfinite result')
        config['status']='complete'
    except Exception:
        config['status']='failed';raise
    finally:log.write_text(json.dumps(config,indent=2))
    return run
class Run:
    def __init__(self,folder):
        self.folder=Path(folder); info=json.loads((self.folder/'run.json').read_text())
        self.n=n=info['cells']; self.name=info['name']
        self.probes=self.folder/f'probe_{n}_0.csv'
        self.field=np.memmap(self.folder/f'flow_{n}_0.bin',dtype='<i2',mode='r').reshape(-1,n*3//2,n*3,2)
    def animate(self,file):
        from PIL import Image,ImageDraw,ImageFont
        n=self.n
        mask=np.fromfile(self.folder/'solid.bin',dtype=np.uint8).reshape(4*n,7*n)[5*n//4:11*n//4,3*n//2:9*n//2].astype(bool)
        font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
        cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','25','-i','-','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(file)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            j,i=np.mgrid[4:1.5*n:complex(0,27),4:3*n:complex(0,54)].astype(int)
            i=np.minimum(i,n*3-1);j=np.minimum(j,3*n//2-1)
            for frame in self.field[::5]:
                v=frame[:,:,1].astype(float)/10000
                a=np.minimum(np.abs(v)*1.7,1)[:,:,None]
                bg=(np.array([9,24,48])*(1-a)+np.where((v>0)[:,:,None],[24,166,203],[223,106,39])*a).astype('uint8')
                bg[mask]=[230,241,248]
                im=Image.new('RGB',(1280,720),'#091830');im.paste(Image.fromarray(bg[::-1]).resize((1280,640),Image.Resampling.BILINEAR),(0,40))
                draw=ImageDraw.Draw(im)
                draw.text((28,4),self.name+'    /    Vertical velocity      •      cyan up      •      orange down',fill='white',font=font)
                draw.text((28,681),'2D velocity field      /      arrows show local flow      /      inlet from left',fill='white',font=font)
                xy=np.stack([(i+.5)*1280/(3*n),680-(j+.5)*1280/(3*n)],-1)
                dv=frame[j,i]*[.0014,-.0014]
                for (x,y),(u,w) in zip(xy.reshape(-1,2),dv.reshape(-1,2)):
                    if u*u+w*w<.6:continue
                    draw.line((x,y,x+u,y+w),fill='#c1daef',width=1)
                    draw.polygon([(x+u,y+w),(x+.72*u-.15*w,y+.72*w+.15*u),(x+.72*u+.15*w,y+.72*w-.15*u)],fill='#ecf7ff')
                proc.stdin.write(im.tobytes())
        if proc.returncode:raise RuntimeError('FFmpeg export failed')
