"""From repository root run tools/venv-tex/Scripts/python pipeline/textures/graphics/graphics.py"""
import json
from pathlib import Path
import os
os.environ["OPENBLAS_NUM_THREADS"] = "2"
import cv2 as cv
import numpy as np
import resvg_py
import corridor
from sources import photo as load_photo, project, on_plane, span, FIT
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

cv.setNumThreads(3)
out, work = Path("assets/graphics"), Path(".work/graficos")
for directory in (out, work):
    directory.mkdir(exist_ok=True, parents=True)
inventory = {a["id"]: a for a in json.loads(Path("data/inventory.json").read_text("utf8"))}
index = {}
measured=json.loads(Path("data/measurements.json").read_text("utf8"))["values"]
white, navy, blue = "#ffffff", "#041160", "#1047cb"


def path(d, color=white, extra=""):
    return f'<path fill="{color}" fill-rule="evenodd" d="{d}" {extra}/>\n'


def rect(x,y,w,h,c=white,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>\n'


def circle(x,y,r,c):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>\n'


def lg(cx,cy,r,color,light):
    """Round LG emblem: disc with the eye dot and the L-shaped nose."""
    return (circle(cx,cy,r,color)+circle(cx-.34*r,cy-.3*r,.13*r,light)
            +f'<path d="M{cx+.04*r} {cy-.52*r}V{cy+.34*r}H{cx+.4*r}" fill="none" stroke="{light}" stroke-width="{.15*r}"/>\n'
            +f'<path d="M{cx} {cy-.76*r}A{.76*r} {.76*r} 0 1 0 {cx+.76*r} {cy}H{cx+.3*r}" fill="none" stroke="{light}" stroke-width="{.13*r}"/>\n')


def proof(name, img, n, q, maxwidth=760):
    # q: clockwise from upper left in local drawing coordinates, reversed for backs.
    w = min(maxwidth,round(440*img.shape[1]/img.shape[0]))
    h = round(w*img.shape[0]/img.shape[1])
    pts = np.float32([[0,0],[w,0],[w,h],[0,h]])
    image,scale=load_photo(n)
    ref = cv.warpPerspective(image,
          cv.getPerspectiveTransform(np.float32(q).reshape(4,2)*scale,pts),(w,h),flags=cv.INTER_CUBIC)
    rgba = cv.resize(img,(w,h), interpolation=cv.INTER_AREA).astype(float)
    alpha = rgba[:,:,3:] / 255
    rgb = rgba[:,:,:3]
    middle = np.uint8(rgb*alpha + 190*(1-alpha))
    overlay = np.uint8(ref*(1-alpha*.48) + rgb*alpha*.48)
    bar = np.full((h,5,3),50,np.uint8)
    panels = [ref,bar,middle,bar,overlay]
    if w > 2*h:
        bar = np.full((5,w,3),50,np.uint8)
        panels = np.vstack([ref,bar,middle,bar,overlay])
    else:
        panels = np.hstack(panels)
    cv.imwrite(str(work/f"{name}.png"),panels)


def export(name,w,h,body,palette,photos,q,confidence="alta",size=None,note="",source=None,
           scale=2,derived=False,size_source=None):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*scale}" height="{h*scale}" viewBox="0 0 {w} {h}">\n{body}</svg>\n'
    (out/f"{name}.svg").write_text(svg,encoding="utf8")
    png = resvg_py.svg_to_bytes(svg_string=svg)
    (out/f"{name}.png").write_bytes(png)
    proof(name,cv.imdecode(np.frombuffer(png,np.uint8),-1),photos[0],q)
    parent = source or name
    if size is None:
        est = inventory[parent]["estimatedSizeM"]
        size = [est["width"],est["height"]]
    index[name] = dict(svg=name+".svg",png=name+".png",sizeM=size,estimated=True,
         sizeSource="data/inventory.json#"+parent+".estimatedSizeM"+(" + proporção na foto" if derived else ""),
         colorsSrgb=palette,photos=[f"p{n:02}" for n in photos],confidence=confidence,
         proofQuadPx=np.reshape(q,(4,2)).tolist(),note=note)
    if name.startswith("ac-"):
        index[name]["sizeSource"]="data/measurements.json#values.acDepth × proporção na foto"
    if size_source:
        index[name]["sizeSource"]=size_source


# p01: verticals following seams x~198/368. The bands and baseline
# give y=651..720.5 on the left and 653..730.5 on the right.
outline = ("M3 223L26 98Q33 54 79 54H263L273 4H300Q342 4 354 53H664L674 2H696"
           "Q748 2 759 51H775L785 1H810Q860 1 873 49H952L962 2H992Q1035 2 1048 48"
           "H1199L1141 263Q1131 299 1097 299H65Q-10 299 3 223Z")
trim = ("M14 224L37 99Q43 65 80 65H274L284 16H300Q339 16 344 65H675L685 14H697"
        "Q739 14 748 63H785L796 13H810Q855 13 863 61H962L973 14H992Q1030 14 1038 60"
        "H1184L1130 260Q1124 287 1096 287H65Q2 287 14 224Z")
letters = [
"M70 92Q100 92 94 125L74 232H111L138 91Q167 92 161 124L136 261H65Q38 261 44 229Z",
"M161 233L186 90Q202 90 208 108L229 173L244 90Q272 90 266 124L243 262Q226 262 220 243L199 178L185 262Q155 262 161 233Z",
"M275 232L303 89Q333 89 326 123L301 262Q270 262 275 232Z M286 76L293 40Q321 40 315 76Z",
"M334 227L355 120Q361 89 393 89H452L425 230H1023L1049 121Q1058 86 1092 86H1154L1112 248Q1108 266 1079 266L1092 211H1059L1047 249Q1044 260 1029 260H418Q386 260 393 229L397 212H367L358 258Q328 258 334 227Z M374 184H404L416 118H405Q385 118 382 139Z M1067 182H1101L1118 116H1102Q1084 116 1080 131Z",
"M451 185L473 89Q489 89 496 101L524 146L537 89Q565 89 559 117L538 212Q523 212 516 200L489 160L478 212Q446 212 451 185Z",
"M564 184L581 115Q587 89 613 89H648Q675 89 669 117L664 141H636L641 118H618Q610 118 608 126L596 179Q595 185 602 185H653L647 212H584Q558 212 564 184Z",
"M671 183L705 41Q733 41 726 71L722 89H761Q788 89 780 119L757 212Q728 212 735 183L751 119H726Q717 119 715 128L695 212Q664 212 671 183Z",
"M783 183L806 88Q836 88 829 118L807 212Q776 212 783 183Z M817 37Q846 37 841 68Q811 68 817 37Z",
"M835 183L851 115Q858 87 884 87H923Q950 87 943 116L936 146Q932 169 909 169H867L865 178Q864 184 871 184H927L920 211H856Q828 211 835 183Z M875 140H905Q912 140 913 134L917 117H890Q881 117 879 125Z",
"M959 183L975 117H959L966 87H982L994 40Q1022 40 1016 69L1012 87Q1043 87 1037 117H1005L990 177Q989 184 996 184H1020L1013 211H978Q952 211 959 183Z"
]
logo = path(outline,navy)+path(trim,"none",'stroke="white" stroke-width="9"')+''.join(path(d) for d in letters)
export("entrance-logo",1200,300,logo,[navy,white],[1,2],[151,651,429,653,431,730.5,154,720.5],
       note="Leitura pelo corredor. Proporção de arte 4:1. Em p02 só aparece a ponta direita.",scale=3)
# Traced on p37 rectified onto the x=-W pane at 1 mm per unit, seen from inside.
# The art itself is the front (outside) view, hence the mirror transform.
tear = ("338 112 343 124 337 133 340 145 349 151 350 160 336 175 343 186 353 193 357 206 366 215 "
        "360 223 357 240 352 262 350 296 338 304 336 309 344 314 354 313 356 319 349 331 352 341 "
        "366 348 373 351 378 358 383 358 390 348 396 333 397 318 393 308 396 302 406 297 409 290 "
        "401 263 399 245 405 222 414 210 418 205 416 190 420 165 420 147 412 142 406 135 403 110 402 84 403 61")


def window_path(edge):
    return (f"M168 113 L{edge} L433 60 L445 108 L538 108 C541 80 570 56 610 55 L632 57 Q642 80 645 108 "
            "L673 108 C676 80 705 55 745 54 L763 55 Q772 80 776 106 L1108 104 C1115 75 1150 50 1190 50 "
            "L1208 52 L1217 103 L1258 103 L1262 117 Q1275 124 1290 118 C1300 108 1312 104 1325 103 L1440 102 "
            "C1475 104 1492 125 1500 150 L1533 295 C1537 345 1505 374 1465 375 L1300 378 C1285 372 1280 367 1265 366 "
            "L1255 375 L385 383 L380 376 L290 377 C258 378 238 368 228 345 C218 325 215 300 210 270 L178 135Z")


def metres(values,digits=4):
    return [round(float(v),digits) for v in values]


room = json.loads(Path("data/room.spec.json").read_text("utf8"))["room"]
window_q = [894.5,964.5,591.9,960.5,596.1,1050.4,901.9,1069.2]   # p37, art corners (front view)
window_size = metres(span(37,window_q,0,-room["width"]),3)
window_source = "projeção do recorte da p37 no plano x=-W (data/cameras.json, data/room.spec.json)"
for key,edge,photo,q,confidence,note in [
        ("window-logos",tear,37,window_q,"alta",
         "Arte vista de fora; na sala é espelhada em U. Inclui a falha rasgada de J1 (p37). Para J3 ver window-logos-intact."),
        ("window-logos-intact","403 110 403 61",36,[584,1015,214,1038,243,1150,580,1121],"média",
         "Mesmo recorte sem a falha, para J3, onde a p36 não mostra rasgo (contorno muito difuso).")]:
    export(key,1367,335,f'<g transform="translate(1535 -50) scale(-1 1)">{path(window_path(edge),blue)}</g>',
           [blue],[photo,37],q,confidence,window_size,note,"window-logos",1,size_source=window_source)
    index[key]["photos"]=list(dict.fromkeys(index[key]["photos"]))
for key,color,photo,q in [
        ("entrance-bands","#020b56",2,[417,669,478,669,478,737,417,737]),
        ("window-stripes",blue,37,[912,1008,959,1009,959,1053,912,1052])]:
    band = inventory[key]['estimatedSizeM']['bandHeight']
    export(key,400,450,rect(0,0,400,200,color)+rect(0,250,400,200,color),[color],
           [photo,1 if photo==2 else 36],q,"alta",[2*band,round(2.25*band,5)],
           "Módulo horizontal extensível. Intervalo transparente de 1/4 da altura de uma barra.",derived=True)


# Custom square glyphs traced on the rectified sign p02. Nominal 48 x 56 units.
glyphs = {
 "C":"M42 0V14H16Q14 14 14 16V40Q14 42 16 42H42V56H11Q0 56 0 45V11Q0 0 11 0Z",
 "E":"M0 0H42V14H14V21H41V35H14V42H42V56H0Z",
 "R":"M0 0H36Q46 0 46 11V20Q46 26 40 28Q46 30 46 37V56H32V36Q32 34 29 34H14V56H0Z M14 14V23H30Q32 23 32 21V16Q32 14 30 14Z",
 "T":"M0 0H42V14H28V56H14V14H0Z",
 "I":"M0 0H14V56H0Z",
 "F":"M0 0H41V14H14V22H41V35H14V56H0Z",
 "A":"M0 56V11Q0 0 11 0H35Q46 0 46 11V56H32V34H14V56Z M14 23H32V16Q32 14 30 14H16Q14 14 14 16Z",
 "M":"M0 56V0H22L29 37L37 0H58V56H45V19L37 56H22L13 19V56Z",
 "O":"M0 11Q0 0 11 0H37Q48 0 48 11V45Q48 56 37 56H11Q0 56 0 45Z M14 14H34V42H14Z",
 "D":"M0 0H36Q48 0 48 12V44Q48 56 36 56H0Z M14 14H31Q34 14 34 17V39Q34 42 31 42H14Z",
 "L":"M0 0H14V42H38V56H0Z",
 "G":"M48 0V14H14V42H34V24H48V45Q48 56 37 56H11Q0 56 0 45V11Q0 0 11 0Z",
 "S":"M46 0V14H14V22H36Q47 22 47 33V45Q47 56 36 56H0V42H33V35H11Q0 35 0 24V11Q0 0 11 0Z",
 "V":"M0 0H15L26 38L38 0H53L36 56H17Z"
}
sign = rect(0,0,1040,320,"#efeeeb")+rect(20,19,1000,278,"#aaa8a7",17)+rect(20,65,1000,186,"#0c2b5a")
for row,y,xs in [("CERTIFICA",83,[327,376,426,478,524,546,593,615,664]),
                 ("METODOLOGIASATIVAS",177,[70,135,181,227,282,337,393,436,492,547,568,620,695,745,793,811,866,920])]:
    for ch,x in zip(row,xs,strict=True):
        sign += path(glyphs[ch],white,f'transform="translate({x} {y})"')
export("room-sign",1040,320,sign,["#efeeeb","#aaa8a7","#0c2b5a",white],[2,1],
       [562,92,823,87,821,168,561,173],note="Frente pelo corredor. Verso claro liso.")


def heading(word='ATENÇÃO',left=121,baseline=59,width=138,scale=.013,color='#171819'):
    font=TTFont("C:/Windows/Fonts/arialbd.ttf")
    glyphs=font.getGlyphSet()
    x=0
    pen=SVGPathPen(glyphs)
    for c in word:
        glyph=glyphs[font.getBestCmap()[ord(c)]]
        glyph.draw(TransformPen(pen,(1,0,0,-1,x,0)))
        x+=glyph.width
    return path(pen.getCommands(),color,f'transform="translate({left} {baseline}) scale({width/x} {scale})"')


def row(x,y,w,h,c,seed=1):
    rng = np.random.default_rng(seed)
    p = ''
    end=x+w
    while x<end:
        length = min(end-x, int(rng.integers(2*h,7*h)))
        p+=rect(x,y,length,h,c,0.4)
        x+=length+max(1,round(h*.45))
    return p


def text(word,left,baseline,width,scale,color,font="arialbd"):
    face=TTFont(f"C:/Windows/Fonts/{font}.ttf")
    shapes=face.getGlyphSet()
    x=0
    pen=SVGPathPen(shapes)
    for c in word:
        glyph=shapes[face.getBestCmap()[ord(c)]]
        glyph.draw(TransformPen(pen,(1,0,0,-1,x,0)))
        x+=glyph.width
    return f'<path fill="{color}" d="{pen.getCommands()}" transform="translate({left} {baseline}) scale({width/x} {scale})"/>\n'


def scribble(x,baseline,width,xh,color,seed=1,weight=.21,opacity=1):
    """Unresolved type: soft letter-sized stains with the rhythm of words. No letter shapes on purpose."""
    rng=np.random.default_rng(seed)
    end,cursor,left=x+width,x,int(rng.integers(3,8))
    ident=f"soft{seed}_{int(x)}_{int(baseline)}"
    marks=""
    while cursor+.3*xh<=end:
        w=min(xh*float(rng.uniform(.4,.72)),end-cursor)
        top=baseline-xh*float(rng.uniform(.82,1.08))-(.38*xh if rng.random()<.16 else 0)
        low=baseline+(.3*xh if rng.random()<.08 else 0)
        # Two or three overlapping specks of random size fill one letter cell.
        for _ in range(int(rng.integers(3,6))):
            cx,cy=cursor+w*float(rng.uniform(.15,.85)),float(rng.uniform(top+.15*xh,low-.15*xh))
            marks+=(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{w*float(rng.uniform(.16,.42)):.2f}" '
                    f'ry="{xh*float(rng.uniform(.13,.36))*(.55+weight*2):.2f}" fill="{color}"/>')
        cursor+=w+xh*.12
        left-=1
        if not left:
            cursor+=xh*.5
            left=int(rng.integers(2,9))
    return (f'<filter id="{ident}" x="-5%" y="-40%" width="110%" height="180%">'
            f'<feGaussianBlur stdDeviation="{xh*.085:.2f}"/></filter>\n'
            f'<g filter="url(#{ident})" opacity="{opacity}">{marks}</g>\n')


# Measured on p19 rectified to 1140 x 780 (three times the art units).
dots=[(130,580,7,.85),(178,628,4.5,.4),(247,624,5,.55),(298,592,3.5,.3),(360,612,4.5,.5),(397,648,3.5,.3),
      (493,582,6,.5),(518,566,5,.4),(558,532,6,.6),(620,552,5.5,.55),(571,602,12,1),(597,630,4,.3),
      (725,618,4.5,.45),(773,655,8,.85),(826,620,4.5,.55),(875,587,5,.45),(930,604,7,.85),(992,622,5,.55)]
links=[(0,1),(1,2),(2,3),(3,4),(4,5),(10,6),(10,7),(10,8),(10,9),(10,11),(6,7),(12,13),(13,14),(14,15),(15,16),(16,17)]


def notice(ground):
    ink,soft="#24282b","#585c60"
    art=rect(0,0,380,260,ground,4)
    art+=text("ATENÇÃO",121,60,137,.0135,ink)
    art+=text("Não",54,99,39,.0076,ink)
    art+=text("se alimente nesse local.",102,99,221,.0076,soft,"arial")
    art+=scribble(113,135,149,5.2,soft,11,.17,.85)+scribble(102,148,171,5.2,soft,29,.17,.85)
    for a,b in links:
        art+=(f'<path d="M{dots[a][0]/3} {dots[a][1]/3}L{dots[b][0]/3} {dots[b][1]/3}" '
              f'stroke="{soft}" stroke-width=".6" stroke-opacity=".3"/>\n')
    for x,y,r,a in dots:
        art+=f'<circle cx="{x/3}" cy="{y/3}" r="{r/3}" fill="{ink}" fill-opacity="{a}"/>\n'
    art+=text("HUB",143,221,33,.0057,ink)
    art+=scribble(184,221,45,4.2,soft,7,.16,.8)
    return art


for key,photos,q,ground in [
        ("metal-notice",[2,19,1,27],[794,481,831,471,828,550,792,551],"#aaa9a5"),
        ("brick-notice",[19,16],[359.3,370.6,412.8,360.2,415,414.6,362.9,421.3],"#f4fafb")]:
    export(key,380,260,notice(ground),[ground,"#24282b"],photos,q,
           "alta" if key=="brick-notice" else "média",
           note="ATENÇÃO, 'Não se alimente nesse local.' e HUB legíveis na p19. As duas linhas pequenas e a palavra "
                "ao lado de HUB são manchas ilegíveis de propósito. Placa metálica assume a mesma arte.",scale=4)

# Split labels traced on p40/p38 (energy and data) and p05 (door side). No class, value or model is written.
paper,ink,azure,yellow = "#efeee9","#303135","#12608b","#edd135"
line = "#9a9893"
label = rect(0,0,240,330,paper,14)+f'<rect x="1" y="1" width="238" height="328" rx="13" fill="none" stroke="{line}" stroke-width="2"/>\n'
label += rect(4,4,232,64,azure,9)
label += path("M12 47L27 27L34 37L42 23L57 47Z")+scribble(14,18,42,7,white,3,.3,.7)+scribble(12,59,46,6,white,4,.25,.7)
label += rect(65,10,2,52,"#8fb4cb")
label += scribble(75,24,70,9,white,5,.25,.75)+scribble(75,42,108,9,white,6,.25,.55)+scribble(78,58,90,8,white,9,.25,.5)
for y,h in [(8,15),(27,14),(45,13)]:
    label += rect(203,y,25,h,"#dce8ee",5)
label += scribble(8,83,48,5,"#65635e",12)
for y,h,w,c in [(90,14,96,"#35602b"),(108,16,106,"#7f9a3a"),(127,15,114,"#d9bd3c"),(145,15,124,"#b87f27")]:
    label += path(f"M7 {y}h{w}l{h/2} {h/2} {-h/2} {h/2}H7Z",c)
label += path("M188 101L201 88H231V113H201Z","#141416")
label += f'<circle cx="212" cy="100" r="5" fill="none" stroke="{paper}" stroke-width="3"/>\n'
label += rect(8,183,224,2,"#b4b2ad")
label += scribble(34,212,86,8,"#77756f",14)+scribble(32,227,84,7,"#77756f",15)
label += scribble(146,221,57,16,"#2e2f2c",16,.3)+scribble(139,243,68,8,"#4c4b47",17,.24)
label += circle(27,268,11,"#55544f")+rect(23,274,8,14,"#55544f",3)
label += circle(86,260,10,"#77756f")+rect(79,264,14,5,"#77756f",2)
label += scribble(12,301,42,6,"#8b8984",18)+scribble(62,290,56,6,"#8b8984",19)
label += f'<rect x="150" y="262" width="82" height="34" rx="13" fill="none" stroke="{line}" stroke-width="2"/>\n'
label += scribble(166,283,52,7,"#8b8984",20)+scribble(10,319,212,5,"#8b8984",21)
depth = measured["acDepth"]
width = round(depth*.39,3)
for key,photos,q in [("ac-front",[31,38,27],[381.4,526,396.8,525.6,397,547.6,381.4,547.6]),
                     ("ac-rear",[40,7,29],[709.1,781.2,723.8,779,730.8,799.6,716.1,801.5])]:
    export(key+"-label",240,330,label,[paper,azure,"#35602b","#d9bd3c","#b87f27",ink],
           photos,q,"média",[width,round(width*330/240,3)],
           "Etiqueta lateral de eficiência. Cabeçalho, escala de cores e quadro medidos; textos, número e classe ilegíveis.",key,3,True)

# Door side of the first split (p05, p02).
service = rect(41,0,157,252,"#cbcac6",5)
service += ('<filter id="print"><feGaussianBlur stdDeviation="6"/></filter><g filter="url(#print)">'
            +rect(46,40,148,142,"#b0afab",3)+rect(80,52,52,48,"#bebdb9",14)+rect(84,136,72,46,"#c2c1bd",12)+'</g>\n')
service += lg(74,23,16,"#232426","#cbcac6")+text("LG",100,34,40,.016,"#2c2d30")
for y,s in [(196,23),(208,24),(220,25),(234,26)]:
    service += scribble(52,y,136,5,"#8f8e89",s,.2,.7)
service += rect(1,250,190,77,"#c5c4bf",3)+scribble(22,301,154,29,"#232427",31,.27)
export("ac-front-data",200,328,service,["#cbcac6","#232426","#b0afab"],[5,2],
       [769.3,199.7,789,194.3,788.5,224.9,769.1,229.1],"média",
       [round(depth*.2,3),round(depth*.33,3)],
       "Lateral voltada à porta: etiqueta cinza com o logotipo LG e adesivo inferior. Demais textos e códigos ilegíveis.","ac-front",4,True)

gray = rect(0,0,200,224,"#d8d6d1",3)
gray += scribble(14,29,92,16,"#34332f",33,.32)+scribble(146,29,46,16,"#34332f",34,.32)
for i,y in enumerate(range(48,200,13)):
    gray += scribble(8,y,(184,150,172,96)[i%4],6,"#85837e",40+i,.2,.65)
gray += scribble(3,220,46,7,"#4f4d49",60,.26)
export("ac-rear-data",200,224,gray,["#d8d6d1","#34332f","#85837e"],[40,29],
       [719.6,804.1,729.3,802.7,734.2,813.7,723.7,815.3],"média",
       [round(width*.68,3),round(width*.68*1.12,3)],
       "Etiqueta de dados abaixo da de eficiência (p40). Só a distribuição; texto ilegível.","ac-rear",3,True)

# Lamp seal, traced on p29 rectified onto the split front at 0.4 mm per unit.
seal = circle(78,80,76,"#eee18a")
seal += path("M38 128H118L115 190L122 388L80 350L45 388L37 190Z","#e3c82c")
seal += path("M45 168H112L113 215H43Z","#ead763")
seal += scribble(52,246,58,8,"#f0e27d",61,.2,.55)+scribble(54,284,56,8,"#f0e27d",62,.2,.45)
seal += circle(78,80,65,"#ecd013")+f'<circle cx="78" cy="80" r="63" fill="none" stroke="#6f5d04" stroke-width="4"/>\n'
seal += path("M73 15A65 65 0 0 0 82 145Z","#0f110e")
seal += f'<ellipse cx="103" cy="65" rx="6.5" ry="10.5" fill="#272005" transform="rotate(-12 103 65)"/>\n'
stroke = 'fill="none" stroke-linecap="round" stroke-width="6"'
seal += f'<path d="M49 60Q60 57 68 66" stroke="#a9aea9" {stroke}/>\n'
seal += f'<path d="M29 80C34 108 54 123 80 125" stroke="#cdd0cb" {stroke}/>\n'
seal += f'<path d="M80 125C101 123 118 107 123 86" stroke="#5c4c03" {stroke}/>\n'
seal += path("M55 172Q64 192 79 193Q92 190 99 168Z","#14140f")
seal += path("M44 130L98 124L104 168L52 177Z","#ddd6cf",'stroke="#2e2b24" stroke-width="3"')
for y in (141,152,163):
    seal += f'<path d="M48 {y+3}L100 {y-6}" stroke="#8d8780" stroke-width="3.5"/>\n'
front = -measured["acDepth"]                                     # plane of the split front
seal_q = [582.5,291.6,603,278.7,600,336.2,579.3,347.3]             # p29
export("ac-rear-seal",156,390,seal,["#0f110e","#ecd013","#e3c82c","#ddd6cf"],[29],seal_q,"alta",metres(span(29,seal_q,0,front),3),
       "Rosto completo sobre lâmpada e fita com ponta em V. Dizeres da fita ilegíveis.","ac-rear",3,True,
       size_source="projeção da p29 no plano da frente do split (cameras.json, measurements.json#values.acDepth)")
brand = heading("ELGIN",0,79,288,.0535,"#56545a")
brand_q = [543.6,345.2,557.4,337.3,557.1,342,543.3,349.8]          # p29
export("ac-rear-brand",288,80,brand,["#56545a"],[29],brand_q,"alta",metres(span(29,brand_q,0,front)),
       "ELGIN legível na p29. À esquerda do selo. Tipografia aproximada.","ac-rear",4,True,
       size_source="projeção da p29 no plano da frente do split (cameras.json, measurements.json#values.acDepth)")

# Entrance split front, p27: the mark is about 5.6 px wide against 174 px of split (both at 1500 px).
mark = lg(92,80,62,"#6e6c6e","#c9c8c6")+text("LG",178,128,196,.0655,"#77797a")
mark_q = [float(v) for v in np.array([382,658.6,387.6,658.6,387.6,661.2,382,661.2])/1.5625]
mark_width = measured["acWidth"]*5.6/174
export("ac-front-mark",400,160,mark,["#6e6c6e","#77797a"],[27,31],mark_q,"média",
       metres([mark_width,mark_width*.4]),
       "Logotipo LG da frente do split da entrada (reconhecido pelo desenho em p02, p05, p23, p27).","ac-front",2,True,
       size_source="measurements.json#values.acWidth × proporção na p27")

# Label on the blue eraser case (p32).
tag = rect(0,0,490,105,"#f1f1ee",5)+text("LAB ADM 01",100,72,292,.0262,"#2a2b2e")
tag_width = inventory["shelf-blue"]["estimatedSizeM"]["width"]*50/155   # label / body in p32
export("eraser-label",490,105,tag,["#f1f1ee","#2a2b2e"],[32],
       [698.4,430.3,730.4,433.5,730,442.5,698.2,438.4],"alta",metres([tag_width,tag_width*105/490]),
       "Etiqueta do estojo azul sobre a prateleira.","shelf-blue",2,True,
       size_source="data/inventory.json#shelf-blue.estimatedSizeM.width × proporção na p32")
green,cream="#35482a","#fff7cf"
exit_sign=rect(0,0,480,240,green)
exit_sign+=path("M38 24H196V212H38Z M256 98H356L311 54L344 26L445 120L344 214L311 185L356 141H256Z",cream)
exit_sign+=circle(134,66,16,green)
exit_sign+=path("M78 78H121L149 105H174V122H140L122 109L108 135L138 154V189H119V165L90 151L78 173H37V154H65L92 96H85L72 115L58 106Z",green)
exit_q = [679.8,334.8,704.5,335,703.3,347.1,678.7,346.8]            # p35
exit_size = span(35,exit_q,2,corridor.DEPTH*FIT)
export("exit-marker",480,240,exit_sign,[green,cream],[35,38],exit_q,
       "média",[round(exit_size[0],3),round(exit_size[0]/2,4)],"Seta para a direita na saída. Figura esquemática.",
       "brickwork",3,True,size_source="projeção da p35 na parede do corredor (data/cameras.json)")

def floor_patch(n,quad,px=1000):
    """Top view of a floor tile given by its four corners in a photo."""
    corners=np.array([on_plane(n,pixel,1,0.) for pixel in np.reshape(quad,(4,2))])
    t=(np.arange(px)+.5)/px
    u,v=np.meshgrid(t,t)
    u,v=u[:,:,None],v[:,:,None]
    world=(corners[0]*(1-u)+corners[1]*u)*(1-v)+(corners[3]*(1-u)+corners[2]*u)*v
    image,scale=load_photo(n)
    return cv.remap(image,(project(n,world)*scale).astype(np.float32),None,cv.INTER_CUBIC).astype(np.float32)


def noise(seed,cells,px=1000):
    rng=np.random.default_rng(seed)
    return cv.resize(rng.random((cells,cells)).astype(np.float32),(px,px),interpolation=cv.INTER_CUBIC)


def grime(patch,relief,seed):
    """Albedo ratio (BGR) of the real tile: dirt between reliefs, without the photo lighting."""
    hidden=cv.dilate(relief,cv.getStructuringElement(cv.MORPH_ELLIPSE,(45,45)))
    flat=(hidden==0).astype(np.float32)
    flat[:30]=flat[-30:]=0
    flat[:,:30]=flat[:,-30:]=0
    light=cv.GaussianBlur(patch*flat[:,:,None],(0,0),110)/cv.GaussianBlur(flat,(0,0),110)[:,:,None]
    ratio=np.clip(patch/np.maximum(light,1),.45,1.2)
    filled=cv.inpaint(np.uint8(ratio*200),np.uint8((flat==0)*255),9,cv.INPAINT_TELEA).astype(np.float32)/200
    # Reliefs and border have no usable photo data: mottle them like the flat areas.
    mottle=1+(noise(seed,28)-.5)*.14+(noise(seed+1,170)-.5)*.1
    weight=cv.GaussianBlur(flat,(0,0),9)[:,:,None]
    ratio=ratio*weight+filled*mottle[:,:,None]*(1-weight)
    return 1+(ratio-1)*1.15


# Tile corners on p01.
for key,base,quad,seed in [("tactile-guide","#334569",[739.4,1134.7,831.1,1154.2,872.1,1256.4,762.2,1228.8],80),
                           ("tactile-warning","#e9b044",[685.4,1057.7,761.3,1071.7,784.3,1143.2,696.4,1124.5],90)]:
    guide=key.endswith("guide")
    side=inventory[key]["estimatedSizeM"]["width" if guide else "tileSide"]
    relief=''
    if guide:
        for x in (170,500,820):
            relief+=rect(x-56,22,112,956,white,56)
    else:
        for x in range(112,900,195):
            for y in range(112,900,195):
                relief+=circle(x,y,48,white)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000">{relief}</svg>'
    mask=cv.imdecode(np.frombuffer(resvg_py.svg_to_bytes(svg_string=svg),np.uint8),-1)[:,:,3]
    color=np.array(list(bytes.fromhex(base[1:]))[::-1],np.float32)
    ratio=grime(floor_patch(1,quad),mask,seed)
    # Dirt packed against each relief, worn lighter crowns.
    near=cv.GaussianBlur(cv.dilate(mask,cv.getStructuringElement(cv.MORPH_ELLIPSE,(31,31))).astype(np.float32)/255,(0,0),6)
    inside=cv.GaussianBlur(mask.astype(np.float32)/255,(0,0),2)
    ring=np.clip(near-inside,0,1)*(.55+.9*noise(seed+2,40))
    crown=np.clip((cv.distanceTransform(mask,cv.DIST_L2,5)-12)/22,0,1)*(.6+.8*noise(seed+3,60))
    ratio=ratio*(1-(.13 if guide else .2)*ring)[:,:,None]
    albedo=color*ratio
    albedo+=((.13 if guide else .22)*crown)[:,:,None]*(np.array([215,225,235] if not guide else [190,170,150],np.float32)-albedo).clip(0)
    # Chipped, worn border and the dark joint between tiles.
    yy,xx=np.mgrid[0:1000,0:1000]
    edge=np.minimum(np.minimum(xx,999-xx),np.minimum(yy,999-yy)).astype(np.float32)
    ragged=edge+(noise(seed+4,36)-.5)*9
    bevel=np.clip(1-np.abs(ragged-19)/11,0,1)*noise(seed+5,14)
    albedo+=(.42*bevel)[:,:,None]*((160,170,180)-albedo).clip(0) if guide else (.4*bevel)[:,:,None]*((180,215,240)-albedo).clip(0)
    joint=np.clip((9-ragged)/5,0,1)
    albedo=albedo*(1-.55*joint)[:,:,None]
    albedo=np.uint8(np.clip(albedo,0,255))
    cv.imwrite(str(out/f"{key}.png"),albedo)
    (out/f"{key}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 1000 1000">\n'
        f'<image width="1000" height="1000" href="{key}.png"/>\n</svg>\n',encoding="utf8")
    z=cv.distanceTransform(mask,cv.DIST_L2,5)
    z=cv.GaussianBlur(np.clip(z/31,0,1),(0,0),3)
    cv.imwrite(str(out/f"{key}-height.png"),np.uint16(z*65535))
    dy,dx=np.gradient(z*22)
    normal=np.stack([np.ones_like(z),dy,-dx],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    cv.imwrite(str(out/f"{key}-normal.png"),np.uint8(127.5*(1+normal)))
    shade=np.clip(normal@np.array([1,.33,-.58],np.float32),0,1.6)
    img=np.uint8(np.clip(shade[:,:,None]*albedo,0,255))
    proof(key,cv.cvtColor(img,cv.COLOR_BGR2BGRA),1,quad)
    index[key]=dict(svg=key+".svg",png=key+".png",sizeM=[side,side],estimated=True,
        sizeSource="data/inventory.json#"+key+".estimatedSizeM",colorsSrgb=[base],photos=["p01","p35"],
        confidence="alta",proofQuadPx=np.reshape(quad,(4,2)).tolist(),
        note="Albedo com sujeira entre os relevos tirada da p01 retificada; bordas gastas e topos claros sintetizados. "
             "Usar height (0–1) em relevo. Altura física desconhecida.",
        height=key+"-height.png",normalOpenGL=key+"-normal.png",normalAmplitudeRatio=.022)
# Lock face only, no lettering visible. Leave the side and depth to geometry.
lock=path("M29 5H350V647H34Q-26 334 29 5Z","#dbd9d5")
lock+=path("M26 6Q-30 337 30 648H67Q8 319 68 6Z","#b1b0ab")
lock+=rect(37,21,312,8,"#fafafa")
for cy in (133,536):
    lock+=circle(186,cy,50,"#a19e98")+circle(186,cy,43,"#d2d0cb")
lock+=circle(175,333,60,"#484544")+circle(175,330,50,"#272426")+circle(173,320,26,"#181718")
export("door-lock",350,650,lock,["#dbd9d5","#a19e98","#272426"],[2,1,35],
       [448,783,481,783,480,843,448,843],"média",
       note="Apenas face externa pela p02. Nenhuma inscrição legível. Não substituir a geometria.",scale=2)
(out/"index.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n","utf8")

