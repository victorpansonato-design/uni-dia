"""Intersect image picks with the solved planes. Report details and independent scale controls."""
from fit import *
def samples(x):
    c,dim=split(x)
    g=geometry(dim)
    mat=matrix(c[:,3:6])
    def hit(i,axis,val,*xy):
        a=c[i-1]
        d=np.column_stack((np.array(xy).reshape(-1,2)-[480,640],np.ones(len(xy)//2)*a[6]))@mat[i-1]
        out=a[:3]+d*((val-a[axis])/d[:,axis])[:,None]
        print(i,np.round(out,3))
        return out
    # brick, top beam, door profiles and glass seams
    hit(16,2,dim['L'],327,216,621,205,328,667,673,172,671,204)
    hit(1,2,0,571,701,606,701,36,700,55,700,178,303,355,264,603,422,604,463,646,710)
    hit(2,2,0,353,600,415,601,482,600)
    hit(11,0,dim['W'],660,290,688,290,665,269,668,227,330,248,512,262)
    hit(26,0,dim['W'],837,377,861,375,566,417)
    hit(18,0,dim['W'],303,437,320,441,562,466)
    # Outlet plates, skirting and shelf
    hit(2,0,.008,760,902,654,755,629,721,812,513,849,613)
    hit(32,0,.008,651,718,396,593,255,522,178,485,122,463,475,415)
    hit(29,0,.008,503,1103,328,950,246,878,194,834,666,1013)
    hit(33,0,.008,406,820,495,897,421,1040,421,1075)
    hit(34,0,.008,98,849,182,879,544,666,743,567,889,499)
    hit(32,1,dim['shelfY'],365,467,623,534,834,473,550,418)
    # Approximate housing dimensions at object-centre depth.
    def local(i,key,*xy):
        a=c[i-1]
        d=np.column_stack((np.array(xy).reshape(-1,2)-[480,640],np.ones(len(xy)//2)*a[6]))
        depth=(mat[i-1]@(g[key]-a[:3]))[2]
        pts=d[:,:2]*depth/a[6]
        print(i,key,round(depth,3),np.round(np.diff(pts,axis=0),3))
    local(37,'Q',388,576,584,618)
    local(36,'R',375,527,611,629)
    local(24,'R',438,385,520,425)
    local(16,'sD',618,6,744,90)
    local(24,'sC',135,404,184,440)
    local(1,'sA',737,316,808,365)
    local(16,'box',592,570,688,631)
    # Luminous lengths and complete housings.
    for i,j,coords in [(30,4,[337,391,596,359,290,403,648,357]),(40,4,[133,408,534,267,66,425,643,237]),(25,3,[312,288,533,253,274,294,583,240]),(28,2,[317,240,521,263,268,236,563,265]),(38,3,[95,218,592,430,1,174,661,463]),(16,8,[154,95,536,72,90,102,602,65])]:
        pts=hit(i,2,dim['tray'+str(j)],*coords)
        print('lengths',np.abs(pts[1::2,0]-pts[::2,0]).round(3))
    hit(23,1,dim['Y'],143,1,345,420,503,1,477,419,951,222,629,421)
if __name__=='__main__':samples(np.load(base/'final.npy'))
