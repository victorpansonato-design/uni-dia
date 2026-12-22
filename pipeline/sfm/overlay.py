"""Plot edges directly in the distorted original photographs."""
from fit import *
def edges():
    yield 'A B topW beamW C D beam top A','a b c d a','A a','B b','C c','D d'
    yield 'I i','J j','K k','N n','beam beamW','top topW'
    yield 'G H h g G','M m','E F f e E','tF F','tE E','tU u'
    yield 'Xlt Xrt Xrb Xlb Xlt','Zlt Zrt Zrb Zlb Zlt','Q tQ','R tR','Pl Pr pr pl Pl'
    yield tuple('L%d W%d'%(j,j) for j in range(9))
colors=[(65,255,95),(15,165,255),(255,245,0),(255,130,210),(0,230,255)]
def overlay(x,show=False,trays=False,records=None):
    cams,dim=split(x)
    points=geometry(dim)
    if records is not None:
        points['oBin']=(.008,dim['outletY'],survey['measurements']['outletNearBin']['value']/K)
    for k,t in [('beam','top'),('beamW','topW')]:
        points[t]=np.array(points[k])+[0,dim['rearStep'],0]
    out=base/'overlay'
    out.mkdir(exist_ok=True)
    for i,row in enumerate(cams):
        name=f'p{i+1:02d}.jpg'
        im=cv2.imread('reference/photos/'+name)
        m=matrix(row[None,3:6])[0]
        def view(k):return m@(points[k]-row[:3])
        k1,k2=(.10432126,-.14565952) if row[6]>700 else (-.00056527,-.00044239)
        if records is not None:
            rec=records[i]
            assert rec['id']==name[:-4] and rec['model']=='RADIAL'
            assert im.shape[:2]==(rec['height'],rec['width'])
            m=np.diag([1,-1,-1])@Rotation.from_quat(rec['quaternion']).as_matrix().T@np.diag([-1,1,-1])
            k1,k2=rec['params'][3:]
        def uv(a):
            u=a[..., :2]/a[...,2:]
            r2=np.minimum((u*u).sum(axis=-1,keepdims=True),1.2 if row[6]>700 else 2.6)
            return np.rint(u*(1+k1*r2+k2*r2*r2)*row[6]+[480,640]).astype(np.int32)
        def line(a,b,color):
            if max(a[2],b[2])<.04:return
            if a[2]<.04:a=a+(b-a)*(.04-a[2])/(b[2]-a[2])
            if b[2]<.04:b=b+(a-b)*(.04-b[2])/(a[2]-b[2])
            t=np.linspace(0.,1.,60)[:,None]
            curve=(1-t)*(a/a[2])+t*(b/b[2])
            cv2.polylines(im,[uv(curve)],False,color,2,cv2.LINE_AA)
        for j,group in enumerate(edges()):
            if not trays and j==4:continue
            for path in group:
                path=path.split()
                for a,b in zip(path,path[1:]):line(view(a),view(b),colors[j])
        for k in [key for key in points if key.startswith('o')]+['S','box','Q','R','sA','sB','sC','sD']:
            if view(k)[2]>.1:cv2.circle(im,uv(view(k)),5,(0,100,255),2)
        if show:
            for k,u,v in data[i][1]:
                cv2.circle(im,(int(u),int(v)),4,(0,0,255),-1)
        cv2.imwrite(str(out/name),im,[1,93])
if __name__=='__main__':
    import json
    records=json.loads(Path('data/cameras.json').read_text(encoding='utf8'))
    survey=json.loads(Path('data/measurements.json').read_text(encoding='utf8'))
    # geometry() has fixed offsets in the units of the fit, so go back to them: projection ignores a common factor
    K=survey['scale']['factor'] if survey['scale'].get('applied') else 1.
    x=initial.copy()
    cameras,_=split(x)
    for row,rec in zip(cameras,records,strict=True):
        row[:3]=np.array(rec['position'])*[-1,1,-1]/K
        row[6]=rec['params'][0]
    x[280:]=[survey['measurements'][k]['value']/K for k in keys]
    overlay(x,'marks' in sys.argv,True,records)
