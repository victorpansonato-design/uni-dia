"""Automation bench, wired demonstration controls and a cutaway smart home."""
from math import cos, sin, pi
from random import Random
import numpy as np

from room.context import fillet

GLOW = {"signal": (.25, .5), "lamps": (.75, .5)}           # halves of glow.png


class Glow:
    """Everything that shines, in one batch and one material: `signal` blue or `lamps` amber."""

    def __init__(self, s):
        self.batch, self.sheet = s.batch("lighting"), s.picture("glow", "glow.png", 3)

    def __getattr__(self, shape):
        def draw(*args, **kw):
            uvs = self.batch.uvs
            first = len(uvs)
            tone = next(a for a in args if isinstance(a, str))
            getattr(self.batch, shape)(*[self.sheet if a is tone else a for a in args], **kw)
            for i in range(first, len(uvs)):
                uvs[i] = np.tile(GLOW[tone], (len(uvs[i]), 1))
        return draw


def controller(b, light, white, dark, bronze, blue, warm):
    """Small programmable controller on a DIN rail, wired to the demonstration board."""
    x, y, z, lean = .665, .945, .640, np.radians(-14)
    up, out = np.array((0, cos(lean), sin(lean))), np.array((0, -sin(lean), cos(lean)))
    at = lambda u, v, w: np.array((x+u, y, z)) + up*v + out*w
    turn = (-14, 0, 0)
    b.box(at(0,0,0), (.226,.146,.010), dark, .003, rotation=turn)
    for u in (-.085,.085):
        b.box((x+u,.866,.655), (.018,.010,.090), dark)
        b.tube((x+u,.871,.618), at(u,-.03,-.004), .005, bronze, 8)
    for v in (-.0155,.0155):
        b.box(at(0,v,.009), (.212,.004,.008), bronze, rotation=turn)
    b.box(at(0,0,.0065), (.212,.034,.003), bronze, rotation=turn)
    def module(u, width, height, material):
        b.box(at(u,0,.026), (width,height,.030), material, .002, rotation=turn)
        b.box(at(u,0,.044), (width,height*.52,.012), material, .002, rotation=turn)
        for v in (-.40,.40):
            b.box(at(u,v*height,.0415), (width*.9,.010,.003), dark, rotation=turn)
            for i in range(max(1,int(width/.011))):
                b.tube(at(u+(i-(int(width/.011)-1)/2)*.0108,v*height,.042), at(u+(i-(int(width/.011)-1)/2)*.0108,v*height,.0446), .0028, bronze, 8)
    module(-.088,.022,.082,white)
    module(-.064,.022,.082,white)
    for u in (-.088,-.064):
        b.box(at(u,.004,.054), (.009,.018,.010), dark, .0015, rotation=(14,0,0))
    module(0,.094,.094,white)
    b.box(at(-.012,.004,.0505), (.052,.028,.002), dark, rotation=turn)
    light.box(at(-.012,.004,.0518), (.044,.020,.0008), blue, rotation=turn)
    for i in range(4):
        light.box(at(.024+.006*(i%2),.012-.008*(i//2),.0508), (.0035,.0035,.001), blue if i else warm, rotation=turn)
    module(.078,.050,.094,dark)
    for i in range(6):
        light.box(at(.066+.012*(i%3),.010-.014*(i//3),.0508), (.0045,.0045,.001), warm if i in (0,4) else blue, rotation=turn)
    # wiring loom up to the board
    for i,(u,material) in enumerate(((-.028,white),(-.006,bronze),(.016,white))):
        a = at(u,.041,.043)
        b.sweep([a, a+up*.018+out*.010, a+up*.034-out*.012, (x+u*.8,1.012,.560), (x-.02+u*.6,1.000,.470), (x-.03+u*.5,.985,.440)], .0022, material, 6)


def canopy(b, material, rng, origin, size):
    """Tiny folded leaves around a twig, batched as closed six-vertex solids."""
    vertices, normals, faces = [], [], []
    for j in range(36):
        angle = j*2.4
        up = 2*(j+.5)/36-1
        width = (1-up*up)**.5
        axis = np.array([width*cos(angle),up,width*sin(angle)])
        tangent = np.array([-sin(angle),0,cos(angle)])
        ridge = np.cross(axis,tangent)
        base = len(vertices)
        for v in (axis,-axis,.51*tangent,.24*ridge,-.51*tangent,-.24*ridge):
            vertices.append(origin + size*(axis*.58 + v*rng.uniform(.44,.8)))
            normals.append(v/np.linalg.norm(v))
        for i in range(4):
            left, right = base+2+i, base+2+(i+1)%4
            faces.extend([(base,left,right),(base+1,right,left)])
    tone = ((int(rng.random()*4)+.5)/4,.10)
    b.mesh(vertices,normals,faces,material,[tone]*len(vertices))


def speaker(b, light, fabric, dark, white, blue):
    """Smart speaker with a knit grille, raised controls and status ring."""
    u,z = .427,.713
    profile = np.array([(.057,.873),(.071,.891),(.081,.914),(.083,.939),
                        (.077,.959),(.062,.979),(.045,.99),(.03,.995)])
    n = 64
    verts,normals,uvs,faces = [],[],[],[]
    tangent = np.gradient(profile,axis=0)
    tangent /= np.linalg.norm(tangent,axis=1,keepdims=True)
    for j,((radius,y),(dr,dy)) in enumerate(zip(profile,tangent)):
        for i in range(n+1):
            a = 2*pi*i/n
            verts.append((u+radius*sin(a),y,z-radius*cos(a)))
            normals.append((dy*sin(a),-dr,-dy*cos(a)))
            uvs.append((i/n,(.003+.275*j/(len(profile)-1))))
            if j and i:
                k = len(verts)-1
                faces.append((k-n-2,k-n-1,k,k-1))
    b.mesh(verts,normals,faces,fabric,uvs)
    for y,row,sign in [(.873,verts[:n],-1),(.995,verts[-n-1:-1],1)]:
        b.mesh(row,[(0,sign,0)]*n,[range(n)],dark)
    b.tube((u,.861,z),(u,.867,z),.054,dark,48)
    light.tube((u,.867,z),(u,.874,z),.059,blue,48)
    for x,d in [(-.018,0),(.018,0),(0,.018),(0,-.018)]:
        b.tube((u+x,.994,z+d),(u+x,.998,z+d),.007,dark,16)
        if x:
            b.box((u+x,.9984,z),(.009,.0008,.0015),white)
            if x>0:
                b.box((u+x,.9985,z),(.0015,.0009,.009),white)
        elif d<0:
            b.tube((u,.998,z+d),(u,.999,z+d),.0024,white,12)
        else:
            b.lathe((u,.998,z+d),(0,1,0),[(.003,0),(.004,0),(.004,.001),(.003,.001),(.003,0)],white,16)
            b.box((u,.9985,z+d),(.012,.001,.0015),white,rotation=(0,45,0))
    b.sweep(fillet([(u,.872,.668),(u,.866,.595),(.52,.866,.56),(.52,.866,.328)],.028),.004,dark)


def interiors(b, light, white, dark, bronze, warm):
    """Furnished rooms seen through the casements, at roughly 1:14 scale."""
    # Living room sofa with two cushions and a low round table
    b.box((1.067,.949,.411),(.212,.034,.073),bronze,.006)
    b.box((1.067,.974,.383),(.212,.059,.023),white,.005)
    for x in (1.018,1.116):
        b.box((x,.971,.42),(.091,.016,.054),white,.003)
        b.box((x,.99,.405),(.056,.03,.017),dark,.004,rotation=(-16,0,0))
    for x in (.965,1.169):
        b.box((x,.963,.419),(.016,.047,.067),white,.004)
    b.tube((1.071,.932,.474),(1.071,.969,.474),.008,dark,12)
    b.tube((1.071,.969,.474),(1.071,.976,.474),.035,bronze,22)
    # Dining area, pendant lights
    b.box((1.573,.987,.429),(.211,.008,.071),bronze)
    for x in (1.486,1.656):
        for z in (.402,.456):
            b.box((x,.959,z),(.006,.054,.006),dark)
    for x in (1.493,1.572,1.651):
        b.box((x,.963,.476),(.038,.006,.033),dark)
        b.box((x,.983,.491),(.038,.046,.005),dark)
        for dx in (-.016,.016):
            b.box((x+dx,.948,.481),(.004,.032,.008),dark)
    for x in (1.066,1.524,1.618,1.196,1.619):
        y = 1.128 if x in (1.066,1.524,1.618) else 1.349
        b.tube((x,y,.434),(x,y-.046,.434),.0017,dark,8)
        b.lathe((x,y-.065,.434),(0,1,0),[(0,0),(.024,0),(.019,.012),(.007,.02),(0,.02)],dark,16)
        light.tube((x,y-.069,.434),(x,y-.064,.434),.012,warm,12)
    # Upstairs bedroom and study
    b.box((1.246,1.196,.363),(.169,.082,.012),bronze)
    b.box((1.246,1.17,.425),(.162,.03,.139),dark)
    b.box((1.246,1.195,.425),(.162,.023,.139),white,.004)
    for x in (1.204,1.284):
        b.box((x,1.214,.388),(.066,.017,.04),white,.004)
    b.box((1.246,1.204,.458),(.164,.013,.067),bronze)
    b.box((1.621,1.207,.405),(.184,.007,.074),bronze)
    for x in (1.54,1.704):
        b.box((x,1.181,.405),(.007,.052,.062),dark)
    b.box((1.621,1.229,.396),(.008,.036,.006),dark)
    b.box((1.621,1.256,.396),(.085,.047,.007),dark)


def build(s):
    b, light = s.batch("home"), Glow(s)
    dark = s.paint("ink", "#192536", rough=.33)
    white = s.paint("porcelain", "#a9a69c", rough=.5)
    bronze = s.paint("bronze", "#b77847", rough=.35, metal=.36)
    leaves = s.picture("garden", "garden.png", rough=.95)
    blue, warm = "signal", "lamps"
    glass = s.paint("glass", "#7a5c38", rough=.04, alpha=.22)
    bulbs = s.batch("bulbs")
    # Recessed toe kick and finger-jointed front screen
    b.span((.24, 0, .18), (1.81, .11, .75), dark, .015)
    b.span((.15, .1, .135), (1.9, .802, .794), dark, .018)
    for i in range(46):
        b.box((.19+i*.037, .452, .8), (.022, .68, .028), bronze, .003)
    b.span((.09, .81, .1), (1.96, .861, .886), white, .012)
    light.box((1.025, .804, .8), (1.733, .012, .048), blue)
    light.box((1.025, .095, .75), (1.555, .009, .02), blue)
    # Bench controls: brass-jacketed lamps, banana terminals, patch cables and push buttons.
    b.box((.428, 1.236, .4), (.674, .605, .068), dark, .016)
    b.box((.428, 1.236, .435), (.652, .575, .004), bronze)
    b.box((.428, 1.236, .4375), (.644, .56, .001), dark, skip="+z")
    print_sheet = s.picture("wiring", "panel.png", rough=.7)
    b.quad((.106,.956,.438),(.75,.956,.438),(.75,1.516,.438),(.106,1.516,.438),print_sheet,
           [(0,320/1120),(1,320/1120),(1,1),(0,1)])
    for x in (.185, .67):
        b.box((x, .9, .395), (.033, .081, .046), bronze)
        b.box((x, .871, .4), (.103, .02, .23), dark)
    for x in (.225, .428, .631):
        closed = x < .6                                    # the garden circuit waits for the visitor: loose cable, lamp off
        for z, r, material in [(.438, .043, bronze), (.448, .038, dark), (.463, .032, blue)]:
            lit = material == blue and closed
            (light if lit else b).tube((x, 1.101, z), (x, 1.101, z+.018), r, material if lit or material != blue else white, 28, bevel=.002)
        for sign in [-1, 1]:
            u = x + sign*.0616
            for y in (1.1527, 1.2227):
                b.tube((u, y, .438), (u, y, .454), .009, bronze, 12)
                if closed or sign == 1 or y > 1.2:
                    b.tube((u, y, .45), (u, y, .471), .006, dark, 12)
            if not closed and sign == -1:
                hang = [(u,1.2227,.468),(u-.004,1.222,.492),(u-.014,1.200,.508),(u-.020,1.160,.508),(u-.020,1.115,.502),(u-.016,1.085,.496)]
                b.sweep(fillet(hang,.02,3), .0037, white)
                b.tube(hang[-1], (u-.015,1.058,.494), .006, dark, 12)
                b.tube((u-.015,1.058,.494), (u-.015,1.042,.494), .0032, bronze, 10)
                continue
            b.sweep([(u+.013*sign*sin(i*pi/10), 1.1877+.035*cos(i*pi/10), .467+.055*sin(i*pi/10))
                     for i in range(11)], .0037, bronze if sign==1 else white)
        b.tube((x, 1.26, .438), (x, 1.26, .49), .031, dark, 24, bevel=.004)
        for y in (1.273, 1.281, 1.289):
            b.tube((x, y, .481), (x, y+.004, .481), .021, bronze, 20)
        bulbs.lathe((x, 1.293, .481), (0, 1, 0),
                    [(.019,0), (.02,.012), (.031,.027), (.038,.042),
                     (.038,.055), (.033,.068), (.021,.079), (.01,.083), (0,.084)], glass, 28)
        # stem, posts and hairpin filament
        b.lathe((x,1.293,.481), (0,1,0), [(.017,0),(.017,.003),(.006,.008),(.004,.022),(0,.023)], white, 14)
        for side in (-1,1):
            b.tube((x+side*.003,1.312,.481), (x+side*.017,1.338,.481), .0010, bronze, 6)
        coil = [(x-.017+.0068*i, 1.338+(.024 if i%2 else 0), .481) for i in range(6)]
        (light if closed else b).sweep(coil, .0030 if closed else .0014, warm if closed else bronze, 6)
        if closed:
            s.lamp((x,1.340,.560), (x,1.325,.438), power=2.2, color="#ffb765", size=.03, angle=120)
    speaker(b,light,print_sheet,dark,white,blue)
    controller(b,light,white,dark,bronze,blue,warm)

    # Two-storey scale model. Beneath the projecting slab, each bay is independently lit.
    b.span((.8,.861,.169), (1.925,.898,.827), dark, .007)
    b.span((.807,.898,.177), (1.918,.9035,.82), dark, skip="-y")
    b.quad((.810,.905,.817),(1.915,.905,.817),(1.915,.905,.180),(.810,.905,.180), leaves, [(.002,.225),(.998,.225),(.998,.998),(.002,.998)])
    b.span((.85,.905,.207), (1.82,.932,.596), white)
    b.span((.86,.932,.232), (1.811,1.128,.337), white)
    for a,c in ((.86,.91),(1.24,1.39),(1.767,1.811)):
        b.span((a,.932,.337),(c,1.128,.505),white)
    b.span((.836,1.128,.207), (1.865,1.155,.626), white)
    b.span((1.053,1.155,.246), (1.796,1.349,.337), bronze)
    for a,c in ((1.053,1.086),(1.401,1.494),(1.753,1.796)):
        b.span((a,1.155,.337),(c,1.349,.494),bronze)
    interiors(b,light,white,dark,bronze,warm)
    b.span((1.016,1.349,.213), (1.84,1.377,.573), white)
    for x in (.858,1.827):
        b.box((x,1.031,.601), (.017,.198,.017), bronze)
    for x in (1.037,1.809):
        b.box((x,1.252,.551), (.018,.194,.018), dark)
    for x, y, z, w, count in [(.91,.932,.518,.33,4), (1.39,.932,.518,.377,5),
                                (1.086,1.155,.507,.315,4), (1.494,1.155,.507,.259,3)]:
        b.box((x+w/2,y+.096,.342), (w+.015,.192,.01), dark)
        light.box((x+w/2,y+.094,.349), (w,.174,.005), warm)
        b.box((x+w/2,y+.005,z+.011), (w,.01,.01), dark)
        b.box((x+w/2,y+.19,z+.011), (w,.01,.01), dark)
        for i in range(count+1):
            b.box((x+w*i/count,y+.096,z+.011), (.007,.192,.009), dark)
        b.box((x+w/2,y+.149,z+.011), (w,.006,.009), dark)
    # Pivot door, slats and balcony rail
    b.box((1.314,1.023,.515), (.099,.182,.02), bronze)
    b.box((1.344,1.02,.533), (.006,.072,.013), bronze)
    for i in range(7):
        b.box((1.41+i*.012,1.252,.535), (.007,.193,.044), bronze)
    for i in range(28):
        x = 1.047+i*.028
        b.box((x,1.197,.613), (.004,.084,.004), dark)
    b.box((1.425,1.24,.613), (.766,.007,.008), bronze)
    for x in (1.047,1.803):
        b.box((x,1.24,.555), (.007,.007,.117), bronze)
    # Three tilted photovoltaic modules and their roof brackets
    for x in (1.185, 1.426, 1.667):
        b.box((x,1.426,.397), (.22,.012,.262), bronze, rotation=(17,0,0))
        for dx in (-.09,.09):
            b.box((x+dx,1.413,.29),(.007,.072,.009),dark)
            b.box((x+dx,1.385,.489),(.007,.016,.009),dark)
        for i in range(5):
            for j in range(6):
                b.box((x+(i-2)*.042,1.4335-(j-2.5)*.01228,.3993+(j-2.5)*.04016),
                      (.04,.004,.04), dark, rotation=(17,0,0))
    for i in range(5):
        b.box((1.31,.918,.609+i*.045), (.15,.024,.04), white)
    for x in (1.189,1.432):
        for z in (.649,.777):
            b.tube((x,.905,z), (x,.951,z), .009, dark, 12)
            b.tube((x,.951,z), (x,.969,z), .009, white, 12)              # off, as the garden circuit is open
            b.tube((x,.969,z), (x,.972,z), .01, dark, 12)
    rng = Random(7)
    for x,z,h in [(.9,.705,.23), (1.039,.741,.13), (1.757,.731,.172), (1.861,.626,.224)]:
        b.tube((x,.905,z), (x,.905+h*.8,z), .008, bronze, 10)
        for i in range(11):
            a, r = i*2.4, h*rng.uniform(.09,.2)
            top = (x+r*cos(a),.905+h*(.56+.042*i),z+r*sin(a))
            b.tube((x,.905+h*.45,z), top, .002, bronze, 6)
            k = h*rng.uniform(.12,.212)
            canopy(b, leaves, rng, top, k)
    s.add(b)
    s.add(light.batch, lightmap=False, emissive=True, reflect=True)
    s.add(bulbs, lightmap=False)
    s.lamp((1.69, 1.98, .822), (1.42, 1.17, .54), power=8, color="#ffebce")
