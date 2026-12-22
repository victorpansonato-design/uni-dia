"""Paired Cartesian printers and a hands-on coding station."""
import math
import numpy as np
from room.context import fillet

UP = (0, 1, 0)
FRONT = (0, 0, 1)


def vase(b, origin, mat):
    """Closed hollow print with helically shifted star-shaped cross sections."""
    n = 96
    a = np.linspace(0, math.tau, n, endpoint=False)
    def ring(t, inner=False):
        r = np.interp(t, [0,.07,.23,.42,.63,.79,1], [.078,.094,.113,.105,.071,.061,.09])
        r = r*(1+.096*np.cos(12*a)) - (.006 if inner else 0)
        return np.stack((r*np.cos(a+t*1.72), np.full(n,.298*t), r*np.sin(a+t*1.72)), axis=1)
    loops = [ring(t) for t in np.linspace(0,1,26)] + [ring(t,True) for t in np.linspace(1,.024,19)]
    v = np.array(loops)
    norms = np.cross(np.gradient(v,axis=0), np.roll(v,-1,axis=1)-np.roll(v,1,axis=1))
    norms /= np.linalg.norm(norms,axis=2,keepdims=True)
    faces = [(k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i) for k in range(0,(len(v)-1)*n,n) for i in range(n)]
    b.mesh(v+origin, norms, faces, mat)
    for shape, sign in [(v[0],-1), (v[-1],1)]:
        b.mesh(shape+origin, np.tile((0,sign,0),(n,1)), [range(n)], mat)


def build(s):
    b, e = s.batch("fabrication"), s.batch("light")
    carbon = s.paint("carbon", "#161c28", rough=.37)
    alloy = s.paint("alloy", "#a0acbf", rough=.25, metal=.68)
    white = s.paint("ceramic", "#e1e2ec", rough=.33)
    gold = s.paint("bronze", "#f4ae50", rough=.27, metal=.51)
    mint = s.paint("filament", "#40e0d0", rough=.29, metal=.12)
    led = s.paint("LED", "#838aff", glow=3.2)
    b.span((.087,.805,.136), (1.963,.855,.918), carbon, .012)
    b.span((.097,.763,.145), (1.953,.794,.907), white, .007)
    e.box((1.025,.799,.526), (1.832,.012,.744), led)
    for x in (.321,1.729):
        b.box((x,.046,.501), (.44,.092,.624), carbon, .012)
        b.box((x,.429,.501), (.392,.677,.588), white, .017)
        b.box((x,.409,.796), (.343,.592,.01), carbon)
        for j in range(18):
            b.box((x,.154+j*.03,.807),(.336,.016,.02),carbon, .003,rotation=(23,0,0))
        e.box((x,.096,.789),(.361,.01,.036),led)
    b.box((1.025,.594,.239), (1.1,.36,.07), carbon)

    def printer(x, height, large):
        # Belt-driven bed, guide rails, leadscrews, idlers, spool and Bowden tube
        z = .501
        top, bed = .855+height, .984
        # Keep each nozzle on a deposited perimeter rather than over the hollow.
        axis = x+.077 if large else x-.029
        strand = mint if large else gold
        width = .231 if large else .198
        for side in [-1,1]:
            u = x+side*width
            for d in (.331,.683):
                b.tube((u,.855,d),(u,.88,d),.022,carbon)
            b.box((u,.91,z),(.052,.064,.456),carbon,.006)
            b.box((u,.91,.73),(.042,.044,.009),strand)
            b.box((u,(top+.94)/2,z),(.041,top-.94,.048),carbon)
            for shift in (-.009,.009):
                b.box((u+shift,(top+.94)/2,z+.024),(.003,top-.94,.002),alloy)
            b.box((u,.973,z-.06),(.053,.067,.052),alloy)
            b.tube((u,1,z-.06),(u,top,z-.06),.005,alloy,12)
            b.tube((u,1,z-.06),(u,1.035,z-.06),.012,strand,12)
            b.box((u,top,z),(.051,.044,.061),strand)
            b.tube((x+.078*side,.947,.307),(x+.078*side,.947,.695),.007,alloy,12)
        b.box((x,.909,z),(2*width,.055,.39),carbon,.01)
        b.box((x,top,z),(2*width,.036,.043),carbon)
        b.box((x,top+.016,z),(.143,.031,.048),strand)
        for d in (.314,.688):
            b.box((x,.944,d),(.21,.037,.029),carbon)
        b.box((x,.961,z),(.262,.02,.277),alloy)
        b.box((x,.975,z),(.322,.014,.335),carbon)
        b.box((x,.983,z),(.307,.002,.32),alloy)
        for dx in (-.132,.132):
            for dz in (-.136,.136):
                b.tube((x+dx,.943,z+dz),(x+dx,.957,z+dz),.014,strand)
        # Sloped control panel with encoder, separate from the print bed
        b.box((x-.096,.901,.71),(.14,.033,.081),carbon)
        b.box((x-.096,.924,.744),(.165,.083,.051),carbon,.007,rotation=(-32,0,0))
        e.box((x-.122,.939,.767),(.087,.044,.002),led,rotation=(-32,0,0))
        for i in range(3):
            b.box((x-.129,.949-i*.008,.763+i*.005),(.058-i*.013,.004,.002),carbon,rotation=(-32,0,0))
        b.tube((x-.047,.938,.766),(x-.047,.947,.781),.018,alloy,20)
        # Suspended spool with flanges, visible layers and bearings.
        sy = top+.147
        b.box((x,top+.081,z-.086),(.032,.19,.02),carbon)
        b.tube((x,sy,z-.095),(x,sy,z+.066),.015,alloy)
        b.tube((x,sy,z-.036),(x,sy,z+.036),.09,strand,48)
        for j in range(-6,7):
            d = z+.005*j
            b.tube((x,sy,d),(x,sy,d+.0025),.091,strand,40)
        for d in (z-.042,z+.036):
            b.lathe((x,sy,d),FRONT,[(.08,0),(.104,0),(.104,.006),(.08,.006),(.08,0)],carbon,40)
            b.tube((x,sy,d),(x,sy,d+.009),.032,carbon,24)
            for i in range(6):
                a = i*math.pi/3
                b.box((x+.052*math.cos(a),sy+.052*math.sin(a),d+.003),(.067,.014,.006),carbon,
                      rotation=(0,0,i*60))
        # Fan shroud and brass hot end ride on a pair of rails
        y = bed+(.298 if large else .024)
        for dy in (.044,.073):
            b.tube((x-width,y+dy,z),(x+width,y+dy,z),.006,alloy)
        for u in (x-width,x+width):
            b.box((u,y+.061,z),(.061,.078,.064),strand,.006)
            for dy in (.04,.081):
                b.tube((u,y+dy,z+.03),(u,y+dy,z+.044),.008,alloy,10)
        d = z+.046
        b.box((axis,y+.061,d),(.078,.072,.066),carbon,.006)
        b.box((axis,y+.059,d+.033),(.069,.065,.009),strand)
        b.tube((axis,y+.059,d+.037),(axis,y+.059,d+.04),.027,carbon,24)
        b.tube((axis,y+.059,d+.04),(axis,y+.059,d+.042),.009,alloy)
        for i in range(-2,3):
            b.box((axis,y+.059+i*.009,d+.043),(.05,.002,.002),carbon)
        b.box((axis,y+.018,d),(.027,.017,.022),alloy)
        b.lathe((axis,y,d),UP,[(0,0),(.001,0),(.007,.008),(.007,.012),(0,.012)],gold,8)
        b.sweep(fillet([(x-.078,sy,z), (x-width-.044,top-.019,z), (x-width-.044,top-.065,z+.068),
                        (axis,top-.079,d), (axis,y+.092,d)],.055),.0036,white)
        b.sweep(fillet([(axis,y+.089,d-.01),(axis,y+.163,d-.026),
                        (x+width,y+.161,z-.04),(x+width,.93,z-.039)],.064),.006,carbon)
        if large:
            vase(b,(x,bed,z),strand)
        else:
            # Key fobs with eyelets, printed in a batch.
            for i in range(6):
                u, dep = x+(i%3-1)*.078, z+(i//3-.5)*.115
                b.lathe((u,bed,dep),UP,[(.017,0),(.033,0),(.033,.024),(.017,.024),(.017,0)],strand,24)
                b.box((u,bed+.012,dep+.038),(.023,.024,.021),strand)
                b.lathe((u,bed,dep+.055),UP,[(.005,0),(.013,0),(.013,.024),(.005,.024),(.005,0)],strand,14)
            # A finished pair at the counter edge with their steel split rings.
            for i in range(2):
                u, dep = x+.032+i*.101, .79
                b.lathe((u,.855,dep),UP,[(.017,0),(.033,0),(.033,.008),(.017,.008),(.017,0)],mint,28)
                b.box((u,.859,dep+.038),(.023,.008,.021),mint)
                b.lathe((u,.855,dep+.055),UP,[(.005,0),(.013,0),(.013,.008),(.005,.008),(.005,0)],mint,20)
                b.sweep([(u+.015*math.cos(t),.865+.009*math.cos(t),dep+.069+.015*math.sin(t))
                         for t in np.linspace(0,math.tau,28,endpoint=False)],.0018,alloy,6,
                        closed=True,up=(-.6,1,0))

    printer(.417,.605,True)
    printer(1.684,.471,False)

    # Narrow-bezel display, stand and compact chiclet keyboard
    b.box((1.067,.865,.404), (.266,.02,.207),alloy,.008)
    b.box((1.067,1.04,.344),(.061,.344,.038),alloy)
    b.box((1.067,1.256,.411),(.692,.405,.048),carbon,.009)
    s.screen("editor","editor.png",(1.067,1.261,.436),(.672,.378),glow=1.12)
    b.box((1.043,.86,.751), (.55,.009,.234),carbon)
    b.box((.982,.874,.742), (.371,.019,.14),alloy)
    for row in range(6):
        for col in range(18):
            if row == 5 and 3 <= col <= 10:
                continue
            b.box((.812+.02*col,.888,.69+row*.021),(.018,.01,.018),carbon)
    b.box((.942,.888,.795),(.156,.01,.018),carbon)
    b.box((1.242,.887,.737),(.068,.044,.107),white,.015)
    b.box((1.242,.909,.715),(.005,.006,.023),carbon)
    # Winner's cup on stepped base
    x,z = 1.368,.747
    b.box((x,.873,z),(.078,.036,.073),carbon,.005)
    b.box((x,.873,z+.037),(.051,.02,.002),gold)
    b.lathe((x,.891,z),UP,[(0,0),(.033,0),(.033,.006),(.013,.014),(.007,.038),
            (.012,.055),(.025,.063),(.037,.081),(.046,.13),(.042,.13),(.036,.095),
            (.026,.078),(0,.07)],gold,32)
    for side in (-1,1):
        b.sweep(fillet([(x+.041*side,1.009,z),(x+.067*side,1.019,z),
                        (x+.058*side,.975,z),(x+.023*side,.955,z)],.013),.0034,gold)
    s.add(b)
    s.add(e,lightmap=False,emissive=True,reflect=True)
    s.lamp((.717,1.842,.865),(.43,1.164,.493),power=18,color="#d8faff")
    for u in (.321,1.729):
        s.lamp((u,.788,1.224),(u,.399,.793),power=4,color="#8d9dff",angle=73)
