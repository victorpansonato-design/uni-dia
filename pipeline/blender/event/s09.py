"""Moot court lectern, turned hardwood gavel and graduation portrait station."""
from math import sin, cos, pi
import numpy as np

from room.context import fillet


def cloth(b, mat, rings):
    """Pleated, tapering closed garment surfaces. Rings run upwards from the hem."""
    pts = np.asarray(rings)
    count = pts.shape[1]
    across = np.roll(pts, -1, axis=1) - np.roll(pts, 1, axis=1)
    normal = np.cross(np.gradient(pts, axis=0), across)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-10)
    faces = [(k+j, k+(j+1)%count, k+count+(j+1)%count, k+count+j)
             for k in range(0, (len(pts)-1)*count, count) for j in range(count)]
    b.mesh(pts, normal, faces, mat)
    for row, sign in [(pts[0], -1), (pts[-1], 1)]:
        b.mesh(row, np.tile((0, sign, 0),(count,1)), [range(count)], mat)


def regalia(b, black, red, ivory, brass):
    x, z = 1.548, .443
    up = (0, 1, 0)
    b.lathe((x,0,z),up,[(0,0),(.254,0),(.254,.017),(.23,.04),(.064,.047),(.041,.076),(0,.076)],black,48)
    b.tube((x,.021,z),(x,.029,z),.252,brass,48)
    b.tube((x,.04,z),(x,1.888,z),.018,brass,20)
    # Academic gown hung on a tailored bust, with channel pleats gathered beneath the yoke.
    shape = [(.303,.287,.204), (.32,.286,.204), (.61,.262,.18), (.811,.236,.156),
             (1.026,.211,.143), (1.068,.194,.138), (1.156,.191,.138),
             (1.19,.204,.141), (1.34,.215,.151), (1.498,.219,.143),
             (1.546,.237,.123), (1.598,.244,.112), (1.64,.191,.098), (1.68,.087,.079)]
    def drape(y, w, depth, a):
        k = np.interp(y,[.3,1.03,1.14,1.44,1.68],[.024,.012,.005,.013,.002])
        fold = k*(.78*np.sin(19*a+.36*y+.54*np.sin(3*a))+.22*np.cos(31*a-y))
        dy = .019*np.cos(6*a+.7)*max(0,1.04-y)
        return np.stack((x+(w+fold)*np.cos(a), y+dy, z+(depth+fold)*np.sin(a)),axis=1)

    a = np.linspace(0,2*pi,120,endpoint=False)
    cloth(b, black, [drape(y,w,h,a) for y,w,h in shape])
    # Sash, piping and twin folds of the long hanging ribbon
    cloth(b, red, [drape(y,w,h,a) for y,w,h in [(1.053,.217,.151),(1.075,.214,.148),
                                                (1.134,.209,.147),(1.161,.215,.152)]])
    for side in (-1,1):
        # Broad bell sleeves open into a folded, red-lined cuff.
        def sleeve(y, offset, width, thickness):
            t = a[::2]
            k = .009*np.cos(9*t+.42*np.sin(4*t)+y*2.5)
            return np.stack((x+side*offset+(width+k)*np.cos(t),
                             y-.055*np.sin(t)*max(0,1.42-y),
                             z+.081*(1.6-y)+(thickness+k)*np.sin(t)),axis=1)
        cloth(b,black,[sleeve(*row) for row in [
            (.883,.326,.102,.159),(.924,.327,.099,.153),(1.12,.299,.092,.136),
            (1.24,.305,.083,.112),(1.452,.259,.079,.104),(1.538,.224,.074,.098),
            (1.59,.215,.059,.079),(1.615,.197,.031,.04)]])
        cloth(b,red,[sleeve(*row) for row in [(.884,.326,.106,.163),(.924,.327,.104,.157)]])
        piping = sleeve(.931,.326,.104,.157)[::2]
        slope = .055*(1.42-.931)/.157
        piping[:,1] = .931 - slope*(piping[:,2]-z-.081*(1.6-.931))
        b.sweep(piping,.0028,brass,6,closed=True,up=(0,1,slope))
        # Stole with gold edging, extending over the chest and shoulders
        path = [(x+side*u,y,z+d) for u,y,d in [
            (.099,1.622,-.08),(.119,1.681,-.014),(.146,1.657,.086),
            (.132,1.56,.149),(.108,1.41,.163),(.074,1.236,.16),(.062,1.143,.137)]]
        b.sweep(path,material=red,profile=[(-.006,-.042),(.006,-.042),(.006,.042),(-.006,.042)],up=(1,0,0))
        for sign in (-1,1):
            b.sweep([(u+sign*.039,y,d+.006) for u,y,d in path],.0024,brass,6)
        b.sweep([(x+side*.009,y,z+d) for y,d in [(.316,.223),(.61,.195),(.84,.175),(1.06,.158)]],.004,black)
    for i in range(2):
        path = [(x-.143,1.134,.567), (x-.17,1.042,.571), (x-.155-.047*i,.81,.612), (x-.193-.049*i,.54+.065*i,.638)]
        b.sweep(path,material=red,profile=[(-.006,-.025),(.006,-.025),(.006,.025),(-.006,.025)],up=(1,0,0))
    # Pleated white neck bands
    b.lathe((x,1.611,z),up,[(0,0),(.107,0),(.092,.098),(.077,.098),(.076,.055),(0,.055)],ivory,36)
    for i in range(-5,6):
        b.sweep([(x+.009*i,1.668,z+.094), (x+.011*i,1.581,z+.161),
                 (x+.014*i,1.461+.0017*i*i,z+.177)],material=ivory,
                profile=[(-.009,-.008),(.004,0),(-.009,.008)],up=(1,0,0))
    b.tube((x,1.626,z+.13), (x,1.626,z+.16), .022,brass,24,bevel=.003)
    # Mortarboard displayed on the same pole, with braided silk tassel
    a, r = np.radians([14, 35])
    tilt = np.array([[1,0,0], [0,cos(a),-sin(a)], [0,sin(a),cos(a)]])
    yaw = np.array([[cos(r),0,sin(r)], [0,1,0], [-sin(r),0,cos(r)]])
    pivot = np.array((x,1.922,z))
    axis = tilt[:,1]
    b.lathe(pivot-.11*axis,axis,[(0,0),(.091,0),(.1,.009),(.117,.105),(0,.105)],black,48)
    b.tube(pivot-.096*axis,pivot-.067*axis,.105,red,48)
    b.box(pivot,(.316,.016,.316),black,.003,rotation=tilt @ yaw)
    b.tube(pivot+.008*axis,pivot+.017*axis,.014,brass,16)
    b.sweep(fillet([(x,1.934,z), (x+.17,1.921,z+.062), (x+.178,1.769,z+.079)],.012),.004,brass)
    b.lathe((x+.178,1.664,z+.079),up,[(0,0),(.021,0),(.012,.067),(.008,.084),(.013,.096),(.007,.108),(0,.11)],brass,16)
    for i in range(14):
        a = i*2*pi/14
        b.tube((x+.178+.022*cos(a),1.659,z+.079+.022*sin(a)),(x+.178+.011*cos(a),1.731,z+.079+.011*sin(a)),.002,brass,6)


def build(s):
    b = s.batch("court")
    walnut = s.picture("walnut", "walnut.png", rough=.33)
    for node in walnut.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.extension = "REPEAT"
    black = s.paint("wool", "#212131", rough=.61)
    brass = s.paint("gilt", "#e2a747", rough=.26, metal=.65)
    red = s.paint("silk", "#a70e29", rough=.39)
    ivory = s.paint("ivory", "#efe7d6", rough=.51)
    cards = s.picture("roles", "cards.png")
    regalia(b, black, red, ivory, brass)

    b.box((.612,1.393,.132),(.954,.553,.068),black,.012)
    b.box((.612,1.393,.159),(.946,.547,.012),brass)
    s.screen("legal","video.png",(.612,1.393,.167),(.929,.523),glow=1.13)
    # Paneled walnut lectern with reed moulding, inset writing pad and gilt edges
    b.span((.151,0,.226),(1.083,.085,.833),black,.01)
    b.span((.108,.085,.191),(1.126,.149,.875),walnut,.012)
    b.span((.143,.149,.216),(1.091,.807,.84),walnut,.009)
    b.box((.617,.479,.844),(.617,.52,.017),black)
    for x in (.286,.948):
        b.box((x,.48,.856),(.015,.562,.014),brass)
    for y in (.198,.758):
        b.box((.617,y,.856),(.676,.015,.014),brass)
    for i in range(5):
        for x in (.163+.024*i,1.071-.024*i):
            b.tube((x,.149,.844),(x,.806,.844),.011,walnut,10)
    b.span((.099,.805,.186),(1.134,.862,.892),walnut,.009)
    b.span((.076,.863,.157),(1.157,.91,.927),walnut,.01)
    b.box((.617,.912,.566),(.991,.005,.619),black)
    for y in (.148,.804,.86):
        b.box((.617,y,.872 if y<.2 else .89), (1.003,.007,.012),brass)
    # Scales in brass relief on the front of the lectern
    z = .864
    b.tube((.617,.322,z),(.617,.65,z),.008,brass,16)
    b.tube((.532,.322,z),(.702,.322,z),.009,brass,14)
    b.tube((.617,.637,z-.01),(.617,.637,z+.01),.021,brass,20)
    for side in (-1,1):
        x = .617+.169*side
        b.tube((.617,.61,z),(x,.564,z),.007,brass,12)
        for end in (-1,1):
            b.tube((x,.565,z),(x+end*.068,.441,z),.0035,brass,8)
        b.lathe((x,.396,z), (0,1,0), [(0,0),(.043,.011),(.063,.03),(.071,.045),(0,.045)],brass,24)
    # Sound block and brass-banded gavel on a velvet-lined rest
    x,z = .864,.552
    b.lathe((x,.915,z),(0,1,0),[(0,0),(.147,0),(.153,.006),(.153,.022),(.14,.03),(.136,.044),
            (.144,.053),(.144,.061),(.134,.069),(0,.069)],walnut,56)
    b.tube((x,.944,z),(x,.95,z),.142,brass,56)
    center = np.array((x,1.039,z))
    axis = np.array((.744,0,.668))
    axis /= np.linalg.norm(axis)
    handle = np.array((-.668,-.189,.744))
    handle /= np.linalg.norm(handle)
    profile = [(0,-.104),(.046,-.104),(.055,-.099),(.055,-.081),(.046,-.074),
               (.043,-.064),(.053,-.055),(.053,-.043),(.046,-.038),(.046,0)]
    b.lathe(center,axis,profile+[(r,-t) for r,t in reversed(profile[:-1])],walnut,48)
    b.tube(center-axis*.034,center+axis*.034,.047,brass,48,bevel=.001)
    for t in [-.089,-.053,.053,.089]:
        b.tube(center+axis*(t-.002),center+axis*(t+.002),.0555,brass,40)
    b.lathe(center,handle,[(0,.036),(.023,.036),(.027,.068),(.019,.084),(.014,.119),
            (.014,.229),(.021,.25),(.021,.261),(.018,.269),(.026,.307),(.027,.354),
            (.022,.398),(.027,.418),(.026,.429),(.018,.437),(0,.441)],walnut,28)
    for t,r in [(.055,.027),(.077,.024),(.254,.022),(.416,.028)]:
        b.tube(center+handle*t, center+handle*(t+.006), r, brass,24)
    b.box((.597,.928,.849),(.067,.027,.056),red,.006)
    # Slotted card rack. Three UV regions share one print sheet.
    b.box((.457,.941,.416),(.55,.053,.088),walnut,.009)
    b.box((.457,.948,.461),(.534,.006,.005),brass)
    for i in range(3):
        x = .283+.174*i
        b.box((x,1.05,.411),(.153,.21,.01),ivory,rotation=(-12,0,0),skip="+z")
        lo, hi = (i+.002)/3,(i+.998)/3
        angle = pi/15
        pts = [(x+.0765*u,1.05+.105*v*cos(angle)+.005*sin(angle),.411+.005*cos(angle)-.105*v*sin(angle))
               for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        b.quad(*pts,cards,[(lo,92/582),(hi,92/582),(hi,1),(lo,1)])

    # Brass perimeter and camera sign mark the portrait position for visitors.
    b.box((1.556,.002,1.03),(.706,.004,.399),black)
    frame = fillet([(1.22,.005,.844),(1.892,.005,.844),(1.892,.005,1.216),(1.22,.005,1.216)],
                   .034,closed=True)
    b.sweep(frame,.004,brass,8,closed=True)
    b.box((1.556,.0045,1.03),(.62,.001,.188),black,skip="+y")
    b.quad((1.246,.005,1.124),(1.866,.005,1.124),(1.866,.005,.936),(1.246,.005,.936),
           cards,[(0,0),(.56,0),(.56,90/582),(0,90/582)])

    s.add(b)
    s.lamp((1.207,2.073,1.18),(1.572,1.38,.421),power=19,color="#ffebd4",angle=65)
    s.lamp((1.94,1.952,.202),(1.532,1.388,.434),power=21,color="#ffc66f",angle=74)
    s.lamp((.515,.627,1.289),(.617,.455,.855),power=8,color="#ffdfbf",angle=110)
    s.lamp((1.655,1.022,1.215),(1.556,.01,1.03),power=14,color="#ffe6c9",angle=56)
