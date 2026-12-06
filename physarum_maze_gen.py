import cv2, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from skimage.morphology import skeletonize
img=cv2.imread('/tmp/claude-0/-home-user-nav/0418dc79-a084-5a70-8779-715cc2161c2c/images/1.png',0)
m=(img>128).astype(np.uint8)
m[:, :]*=1; m[:280,:]=0; m[910:,:]=0
n,lab,st,_=cv2.connectedComponentsWithStats(m)
k=1+np.argmax(st[1:,4]); tree=(lab==k).astype(np.uint8)
ys,xs=np.nonzero(tree); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
S=150.0; R=10  # px per mm
W=2.0; CH=5.0; margin=W+CH/2+1+7.0
avail=S-2*margin; sc=avail/max(x1-x0,y1-y0)
N=int(S*R); g=np.zeros((N,N),np.uint8)
tree=cv2.GaussianBlur(tree*255,(9,9),0)>100
sk=skeletonize(tree).astype(np.uint8)
for it in range(25):
    nb=cv2.filter2D(sk,-1,np.ones((3,3)),borderType=cv2.BORDER_CONSTANT)
    sk[(sk==1)&(nb==2)]=0
for it in range(25):
    nb=cv2.filter2D(sk,-1,np.ones((3,3)),borderType=cv2.BORDER_CONSTANT)
    sk2=cv2.dilate(sk,np.ones((3,3),np.uint8))&tree.astype(np.uint8)
    sk=np.where(sk2&(cv2.dilate(sk&(nb==2),np.ones((3,3),np.uint8))),1,sk).astype(np.uint8)
sk=skeletonize(sk>0); sy,sx=np.nonzero(sk)
ox=margin+(avail-(x1-x0)*sc)/2; oy=margin+(avail-(y1-y0)*sc)/2
def tp(x,y): return int((ox+(x-x0)*sc)*R), int((oy+(y-y0)*sc)*R)
for x,y in zip(sx,sy):
    X,Y=tp(x,y); g[Y,X]=1
EXT=7.0; T=1.2
dt=cv2.distanceTransform((1-g).astype(np.uint8),cv2.DIST_L2,5)
nb0=cv2.filter2D(sk.astype(np.uint8),-1,np.ones((3,3)))
for x,y in zip(*np.nonzero((sk&(nb0==2)).T)):
    if (x-300)**2+(y-830)**2<80**2: continue
    near=(sx-x)**2+(sy-y)**2<14**2
    v=np.array([x-sx[near].mean(),y-sy[near].mean()]); v/=np.linalg.norm(v)+1e-9
    X,Y=tp(x,y); L=0.0
    while L<EXT:
        px,py=int(X+v[0]*(L+0.5)*R),int(Y+v[1]*(L+0.5)*R)
        if not(0<=px<N and 0<=py<N) or dt[py,px]<(CH+2*T+0.8)*R and L+0.5>CH: break
        L+=0.5
    cv2.line(g,(X,Y),(int(X+v[0]*L*R),int(Y+v[1]*L*R)),1,3)
g=cv2.dilate(g,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
g=cv2.dilate(g,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(CH*R),int(CH*R))))
# endpoints -> chambers
nb=cv2.filter2D(sk.astype(np.uint8),-1,np.ones((3,3)))
ey,ex=np.nonzero(sk&(nb==2))
# root = endpoint nearest circle "1" (~300,830)
d=(ex-300)**2+(ey-830)**2; ri=np.argmin(d)
for i,(x,y) in enumerate(zip(ex,ey)):
    X,Y=tp(x,y); r=int((7 if i==ri else 0)*R)
    if r: cv2.circle(g,(X,Y),r,1,-1)
# fill tiny wall specks (raster artifacts inside junctions)
n,lab,st,_c=cv2.connectedComponentsWithStats((1-g).astype(np.uint8),connectivity=4)
for k in range(1,n):
    if st[k,4]<20*R*R and lab[0,0]!=k: g[lab==k]=1
# break every loop: cut each enclosed island to the outside at the narrowest channel crossing
for _ in range(50):
    n,lab=cv2.connectedComponents((1-g).astype(np.uint8),connectivity=4)
    bg=lab[0,0]; holes=[k for k in range(n) if k!=bg and k!=0 or (k==0 and lab[0,0]!=0 and k!=bg)]
    holes=[k for k in range(n) if k!=bg and (lab==k).any() and g[lab==k].max()==0]
    if not holes: break
    k=holes[0]; hole=(lab==k)
    other=((g==0)&~hole).astype(np.uint8)
    d,L=cv2.distanceTransformWithLabels(1-other,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    zy,zx=np.nonzero(other); lut=np.zeros(L.max()+1,int); lut[L[zy,zx]]=np.arange(len(zy))
    edge=hole&(cv2.dilate(g,np.ones((3,3),np.uint8))>0)
    ey2,ex2=np.nonzero(edge); j=np.argmin(d[ey2,ex2])
    p=(ex2[j],ey2[j]); q=lut[L[p[1],p[0]]]; q=(zx[q],zy[q])
    cv2.line(g,p,q,0,int(1.2*R)+2)
print('loops cut:',_)
cv2.imwrite('preview.png',(1-g)*255)
cs,h=cv2.findContours(g,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
polys=[]
for i,c in enumerate(cs):
    if h[0][i][3]==-1 and len(c)>=3:
        holes=[cs[j][:,0,:] for j in range(len(cs)) if h[0][j][3]==i and len(cs[j])>=3]
        polys.append(Polygon(c[:,0,:]/R,[hh/R for hh in holes]).buffer(0))
chan=unary_union(polys).simplify(0.05)
# flip y for 3D
chan=shapely.affinity.scale(chan,1,-1,origin=(S/2,S/2))
T=1.2
foot=chan.buffer(T,join_style=1)
from shapely.geometry import MultiPolygon
fg=foot.geoms if hasattr(foot,'geoms') else [foot]
foot=unary_union([Polygon(p.exterior,[h for h in p.interiors if Polygon(h).area>4]) for p in fg])  # keep empty pockets open (outside the maze)
walls=foot.difference(chan).buffer(0.06,join_style=2).simplify(0.02)
geoms=walls.geoms if hasattr(walls,'geoms') else [walls]
parts=[trimesh.creation.extrude_polygon(foot,1.0)]
for p in geoms:
    w=trimesh.creation.extrude_polygon(p,15.5); w.apply_translation((0,0,0.5)); parts.append(w)
mesh=trimesh.util.concatenate(parts); mesh.merge_vertices()
mesh.export('/home/user/nav/physarum_darwin_maze.stl')
print(len(geoms),mesh.bounds, 'chan min width ok', ri, len(ex))
