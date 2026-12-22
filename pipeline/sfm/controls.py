"""Independent image picks for scale and small dimensions. S = -X and D = -Z."""
from fit import *
def controls(x):
    c,dim=split(x)
    mat=matrix(c[:,3:6])
    def ray(i,u,v):
        a=c[i-1]
        uv=(np.array([u,v])-[480,640])/a[6]
        k1,k2=(.10432126,-.14565952) if a[6]>700 else (-.00056527,-.00044239)
        q=uv
        for _ in range(7):
            r=q@q
            q=uv/(1+k1*r+k2*r*r)
        return a[:3],np.r_[q,1.]@mat[i-1]
    def plane(i,axis,val,*xy):
        out=[]
        for u,v in np.array(xy).reshape(-1,2):
            a,d=ray(i,u,v)
            out.append(a+d*(val-a[axis])/d[axis])
        return np.array(out)
    def tri(*obs):
        z=[];b=[]
        for i,u,v in obs:
            a,q=ray(i,u,v)
            t=np.eye(3)-np.outer(q,q)/(q@q)
            z.append(t);b.append(t@a)
        return np.linalg.lstsq(np.vstack(z),np.hstack(b),rcond=None)[0]
    desks=np.array([
        tri((15,822,684),(16,605,710),(19,772,875)),
        tri((15,864,670),(16,655,685),(19,894,819)),
        tri((15,652,674),(16,369,715),(19,426,778)),
        tri((15,544,661),(16,154,717),(19,248,718))])
    print('desks',desks.round(4))
    paper=plane(16,2,dim['L']-dim['postDepth'],193,380,262,379,197,428,264,427)
    print('paper',paper.round(4))
    bricks=plane(16,2,dim['L'],327,216,621,205,328,667,673,172,671,204)
    print('brick',bricks.round(3))
    tubes=[]
    for i,j,coords in [(30,4,[337,391,596,359]),(40,4,[133,408,534,267]),(25,3,[312,288,533,253]),(28,2,[317,240,521,263]),(38,3,[95,218,592,430]),(16,8,[154,95,536,72])]:
        pts=plane(i,2,dim['tray'+str(j)],*coords)
        tubes.append(abs(pts[1,0]-pts[0,0]))
    print('tubes',np.round(tubes,4))
    plate=plane(34,0,.008,98,849,182,879)
    print('plate',plate.round(4))
    print('shelf',plane(32,1,dim['shelfY'],365,467,623,534,834,473,550,418).round(4))
    print('door',plane(1,2,0,571,701,606,701,36,700,55,700,178,303,355,264,603,422,604,463,646,710).round(4))
    print('windows',plane(11,0,dim['W'],660,290,688,290,665,269,668,227,330,248,512,262).round(4))
    near_bin=plane(35,0,.008,532,521,488,551,420,598,276,698)
    print('outlets',near_bin.round(4))
    print('bin',plane(2,1,0,630,950,708,950,712,939).round(4))
    print('front',plane(1,0,0,802,820,720,728).round(4))
    print('joints',plane(27,1,dim['Y'],482,381,398,384,296,384,86,387).round(4))
    return dict(nearBin=near_bin[0,2],paper=np.mean([paper[0,0]-paper[1,0],paper[2,0]-paper[3,0]]),
                desk=np.median(desks[:,1]),tube=np.median(tubes),plate=plate[0,2]-plate[1,2],
                brickWidth=(bricks[0,0]-bricks[1,0])/5,brickHeight=(bricks[0,1]-bricks[2,1])/16)
if __name__=='__main__': print(controls(np.load(base/'final.npy')))
