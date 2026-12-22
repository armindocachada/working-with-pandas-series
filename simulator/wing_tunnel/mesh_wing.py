"""Slice a triangulated, watertight mesh. Lab axes: X downstream, Y up, Z span."""
import numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from .wind_tunnel import Wing
class MeshWing:
    def __init__(self,points,faces,name='mesh'):
        self.name=name
        self.points=p=np.asarray(points,float)
        self.faces=f=np.asarray(faces,int)
        if p.ndim!=2 or p.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(p).all() or f.min()<0 or f.max()>=len(p):raise ValueError('Use finite vertices and indexed triangles')
        if p[:,0].min()<-.25 or p[:,0].max()>1.95 or np.abs(p[:,1]).max()>.68 or np.abs(p[:,2]).max()>1.45:raise ValueError('Check units and orientation in README')
        edges=Counter(tuple(sorted((a,b))) for face in f for a,b in zip(face,np.roll(face,-1)))
        if set(edges.values())!={2}:raise ValueError('Weld vertices and close the mesh before export')
        self.tri=p[f]
    @classmethod
    def from_obj(cls,path):
        points=[];faces=[]
        for row in Path(path).read_text(encoding='utf-8-sig').splitlines():
            a=row.split('#')[0].split()
            if not a:continue
            if a[0]=='v':points.append(list(map(float,a[1:4])))
            if a[0]=='f':
                if len(a)!=4:raise ValueError('Triangulate faces on export')
                for_i=[int(s.split('/')[0]) for s in a[1:]]
                faces.append([i-1 if i>0 else len(points)+i for i in for_i])
        return cls(points,faces,Path(path).stem)
    @classmethod
    def from_blender(cls,obj):
        """In Blender Python, use X downstream, Z up, Y span, scale applied in world units."""
        import bpy
        ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ob.to_mesh()
        try:
            mesh.calc_loop_triangles()
            points=[(v.x,v.z,v.y) for v in (ob.matrix_world @ vert.co for vert in mesh.vertices)]
            return cls(points,[tuple(tri.vertices) for tri in mesh.loop_triangles],obj.name)
        finally:ob.to_mesh_clear()
    def segments(self,z):
        z=float(z)+1e-10
        tri=self.tri
        above=tri[:,:,2]>z
        m=above.any(1)&~above.all(1)
        if not m.any():return np.empty((0,2,2))
        t=tri[m];a=above[m];cross=a!=np.roll(a,1,axis=1)
        p=t[cross];q=np.roll(t,1,axis=1)[cross]
        pts=p[:,:2]+(q[:,:2]-p[:,:2])*((z-p[:,2])/(q[:,2]-p[:,2]))[:,None]
        return pts.reshape(-1,2,2)
    def section(self,z=0):
        adj=defaultdict(list)
        for seg in self.segments(z):
            a,b=map(tuple,np.round(seg,9))
            if a==b:continue
            adj[a].append(b);adj[b].append(a)
        if not adj or any(len(v)!=2 for v in adj.values()):raise ValueError('Choose a slice that intersects a single closed outline')
        loop=[min(adj)];prev=None
        while len(loop)<=len(adj):
            nxt=next(x for x in adj[loop[-1]] if x!=prev)
            if nxt==loop[0]:break
            prev=loop[-1];loop.append(nxt)
        if len(loop)!=len(adj):raise ValueError('Use one connected section for 2D')
        return Wing(loop,self.name)
    def volume_mask(self,n):
        m=np.zeros((4*n,4*n,7*n),np.uint8)
        cols=(np.arange(7*n)+.5)/n-2
        for k,z in enumerate((np.arange(4*n)+.5)/n-2):
            seg=self.segments(z)
            if len(seg)==0:continue
            x,y=seg[:,0].T;X,Y=seg[:,1].T
            for i,cy in enumerate((np.arange(4*n)+.5)/n-2):
                a=(y>cy)!=(Y>cy)
                crossing=np.sort(x[a]+(cy-y[a])*(X[a]-x[a])/(Y[a]-y[a]))
                if len(crossing)%2:raise ValueError('Open contour')
                m[k,i]=np.searchsorted(crossing,cols,side='right')%2
        if m.sum()<100:raise ValueError('No resolved solid')
        return m
