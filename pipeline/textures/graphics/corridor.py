"""Opposite wall of the corridor, seen through the door. No mirroring anywhere.

From the project root: tools/venv-tex/Scripts/python pipeline/textures/graphics/corridor.py
p35 is rectified onto the wall plane; bricks, grid cells and ceiling bands come from it and are
laid out on a regular module. Lamps, exit sign, outlet and door vinyl are never copied.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS","2")
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from sources import photo,project,FIT

work,out = Path(".work/graficos"),Path("assets/exterior")
# Lengths below are in the fit frame (see sources.FIT); multiply by FIT for metres.
DEPTH = 4.45                      # z of the wall plane
WIDTH,HEIGHT = 4.8,3.6
SRC,PPM = 300,440                 # sampling and output resolution, px per fit unit

# All positions below are pixels of the rectification: x = WIDTH/2 - u/SRC, y = HEIGHT - v/SRC.
BRICK_TOP,COURSE = 590,33.22
BRICK_LENGTH,BRICK_PHASE = 71.0,23.0
GRID_TOP,RAIL_TOP,RAIL_BOTTOM,SILL_TOP = 232,450,470,578
CELL_WIDTH,CELL_PHASE = 62.6,632.0
# Areas of p35 covered by vinyl, sign, outlet or glass reflection: never used as brick samples.
BLOCKED = [(796,585,892,632),(890,830,950,900),(895,715,1440,800)]


def rectified(n=35):
    u,v = np.meshgrid((np.arange(int(WIDTH*SRC))+.5)/SRC,(np.arange(int(HEIGHT*SRC))+.5)/SRC)
    world = FIT*np.stack([WIDTH/2-u,HEIGHT-v,np.full_like(u,DEPTH)],-1)
    image,scale = photo(n)
    uv = (project(n,world)*scale).astype(np.float32)
    return cv.remap(image,uv[...,0],uv[...,1],cv.INTER_CUBIC)


def px(v):
    return int(round(v*PPM/SRC))


def courses():
    """Yields (row, column, left, top, right, bottom) in rectified pixels."""
    for row in range(int(np.ceil((HEIGHT*SRC-BRICK_TOP)/COURSE))):
        top = BRICK_TOP+row*COURSE
        phase = BRICK_PHASE+(row%2)*BRICK_LENGTH/2
        first = -int(np.ceil(phase/BRICK_LENGTH))
        for column in range(first,int((WIDTH*SRC-phase)/BRICK_LENGTH)+1):
            left = phase+column*BRICK_LENGTH
            yield row,column,left,top,left+BRICK_LENGTH,top+COURSE


def brickwork(canvas,ref,rng):
    bricks,observed = [],{}
    for row,column,left,top,right,bottom in courses():
        inside = 658<=left and right<=900 and bottom<=HEIGHT*SRC
        hidden = any(left<x1 and right>x0 and top<y1 and bottom>y0 for x0,y0,x1,y1 in BLOCKED)
        if inside and not hidden:
            face = ref[int(round(top))+4:int(round(bottom))-3,int(round(left))+5:int(round(right))-4]
            observed[row,column] = len(bricks)
            bricks.append(face.copy())
    if len(bricks)<20:
        raise RuntimeError(f"only {len(bricks)} clean bricks found")
    # Even out the slow lighting of the doorway so copies do not form bands.
    medians = np.array([np.median(b.reshape(-1,3),axis=0) for b in bricks])
    common = np.median(medians,axis=0)
    bricks = [np.clip(b.astype(np.float32)*((common+(m-common)*.7)/m),0,255) for b,m in zip(bricks,medians)]
    joints = []
    for row,column,left,top,right,bottom in courses():
        if (row,column) in observed:
            joints.append(ref[int(round(top))-3:int(round(top))+4,int(left)+8:int(right)-8].reshape(-1,3))
    joints = np.concatenate(joints).astype(np.float32)
    pale = joints[:,1]/(joints[:,2]+1)
    mortar = np.median(joints[pale>=np.quantile(pale,.8)],axis=0)
    grain = cv.resize(rng.normal(0,1,(canvas.shape[0]//3,canvas.shape[1]//3)).astype(np.float32),
                      (canvas.shape[1],canvas.shape[0]))
    y0 = px(BRICK_TOP)
    canvas[y0:] = mortar+grain[y0:,:,None]*5
    used = {}
    for row,column,left,top,right,bottom in courses():
        index = observed.get((row,column))
        if index is None:
            near = {used.get((row,column-1)),used.get((row,column-2)),
                    used.get((row-1,column-1)),used.get((row-1,column)),used.get((row-1,column+1))}
            index = int(rng.choice([i for i in range(len(bricks)) if i not in near]))
        used[row,column] = index
        gain = 1 if (row,column) in observed else rng.uniform(.95,1.05)
        a,b,c,d = px(left)+2,px(top)+2,px(right)-2,px(bottom)-2
        face = cv.resize(bricks[index],(c-a,d-b),interpolation=cv.INTER_CUBIC)*gain
        alpha = np.zeros((d-b,c-a),np.float32)
        alpha[1:-1,1:-1] = 1
        alpha = cv.GaussianBlur(alpha,(0,0),.9)
        ca,cb,cc,cd = max(a,0),max(b,0),min(c,canvas.shape[1]),min(d,canvas.shape[0])
        if cc<=ca or cd<=cb:
            continue
        face,alpha = face[cb-b:cd-b,ca-a:cc-a],alpha[cb-b:cd-b,ca-a:cc-a,None]
        canvas[cb:cd,ca:cc] = canvas[cb:cd,ca:cc]*(1-alpha)+face*alpha
    return len(bricks)


def band(canvas,ref,top,bottom,columns=(540,600)):
    """Horizontal element: its vertical profile from a lamp-free strip, repeated across the wall."""
    profile = np.median(ref[top:bottom,columns[0]:columns[1]],axis=1).astype(np.float32)
    height = px(bottom)-px(top)
    canvas[px(top):px(bottom)] = cv.resize(profile[:,None],(1,height),interpolation=cv.INTER_CUBIC)


def glazing(canvas,ref,rng):
    rows = [(GRID_TOP+i*(RAIL_TOP-GRID_TOP)/4,GRID_TOP+(i+1)*(RAIL_TOP-GRID_TOP)/4) for i in range(4)]
    rows += [(RAIL_BOTTOM+i*(SILL_TOP-RAIL_BOTTOM)/2,RAIL_BOTTOM+(i+1)*(SILL_TOP-RAIL_BOTTOM)/2) for i in range(2)]
    cells = [CELL_PHASE+CELL_WIDTH*i for i in range(-1,4)]     # fully visible through the door
    profiles = np.concatenate([ref[475:575,int(x)-4:int(x)+5].reshape(-1,3) for x in cells]).astype(np.float32)
    greenness = profiles[:,1]-(profiles[:,0]+profiles[:,2])/2
    green = np.median(profiles[greenness>=np.quantile(greenness,.8)],axis=0)
    canvas[px(GRID_TOP):px(SILL_TOP)] = green*.72
    for r,(top,bottom) in enumerate(rows):
        # The two highest rows hide behind the door head in p35; they repeat the dark pane above the rail.
        source = rows[max(r,2)]
        a,b = int(source[0])+(13 if r<4 else 9),int(source[1])-5    # below the lit top edge
        stack = np.stack([ref[a:b,int(x)+7:int(x)+55] for x in cells])
        # The median across panes drops the lamp reflections.
        profile = np.median(stack,axis=(0,2)).astype(np.float32)
        if r<2:
            profile = profile*.95+4
        for column in range(-12,14):
            left = CELL_PHASE+CELL_WIDTH*column
            x0,x1 = max(px(left)+5,0),min(px(left+CELL_WIDTH)-5,canvas.shape[1])
            if x0>=4 and x1>x0:
                canvas[px(top):px(bottom),max(px(left)-1,0):px(left)+1] = green*1.1
            y0,y1 = px(top)+5,px(bottom)-4
            if x1<=x0:
                continue
            pane = cv.resize(profile[:,None],(x1-x0,y1-y0),interpolation=cv.INTER_CUBIC)
            mottle = cv.resize(rng.normal(0,1,(5,7)).astype(np.float32),(x1-x0,y1-y0),interpolation=cv.INTER_CUBIC)
            pane = pane*rng.uniform(.9,1.1)+mottle[:,:,None]*2.5
            canvas[y0:y1,x0:x1] = pane
            cv.rectangle(canvas,(x0-1,y0-1),(x1,y1),(green*.35).tolist(),2)      # gasket
            canvas[y1+2:y1+3,x0-3:x1+3] = green*1.15


def build():
    for folder in work,out:
        folder.mkdir(parents=True,exist_ok=True)
    rng = np.random.default_rng(4450)
    ref = rectified()
    canvas = np.zeros((int(HEIGHT*PPM),int(WIDTH*PPM),3),np.float32)
    band(canvas,ref,0,GRID_TOP)                                # slab, cable tray, beam
    glazing(canvas,ref,rng)
    band(canvas,ref,RAIL_TOP,RAIL_BOTTOM,(600,880))
    samples = brickwork(canvas,ref,rng)
    band(canvas,ref,SILL_TOP,BRICK_TOP,(660,780))
    # Narrow light line at the foot of the wall (p31).
    low = rectified(31)
    foot = np.median(low[1066:1074,600:880].reshape(-1,3),axis=0)
    canvas[-px(6):] = canvas[-px(6):]*.45+foot*.55
    ceiling = canvas[:px(GRID_TOP)]
    ceiling += cv.resize(rng.normal(0,1,(90,200)).astype(np.float32),(canvas.shape[1],len(ceiling)))[:,:,None]*1.6
    image = np.uint8(np.clip(canvas,0,255))
    cv.imwrite(str(out/"corridor.png"),image)
    proof(image,ref)
    print("clean bricks sampled:",samples)
    metres = lambda *values: [round(float(v)*FIT,4) for v in values]
    return dict(file="corridor.png",plane="z",normal=[0,0,-1],right=[-1,0,0],
        centerM=metres(0,HEIGHT/2,DEPTH),sizeM=metres(WIDTH,HEIGHT),estimated=True,photos=["p35","p31","p38"],
        confidence="média",exitMarkerCenterM=metres(-.411,1.573,DEPTH-.005),
        brickModuleM=metres(BRICK_LENGTH/SRC,COURSE/SRC),gridCellM=metres(CELL_WIDTH/SRC,54.5/SRC),
        assumptions="Visto nas fotos só o trecho atrás do vão (cerca de 1,6 m de largura). Fora dele, continuação regular do mesmo "
            "módulo de tijolo, da grade, da travessa, da viga e do forro, com tijolos sorteados entre os fotografados: suposição. "
            "As duas fiadas de vidro mais altas repetem a cor da fiada escura visível.",
        note="Parede oposta do corredor, sem espelhamento. Sem luminárias (geometria), placa de saída (exit-marker à parte), "
            "fechadura nem vinil da porta. O retângulo claro visto pela bandeira em p31/p35 não se mantém entre as câmeras "
            "(reflexo ou objeto em outra profundidade) e ficou de fora.")


def proof(image,ref):
    """Rectified p35 next to the plate, then the plate seen by the p35 camera next to the photo."""
    plate = cv.resize(image,(ref.shape[1],ref.shape[0]),interpolation=cv.INTER_AREA)
    cv.imwrite(str(work/"corridor-rectified.png"),np.hstack([ref[:,450:1050],plate[:,450:1050]]))
    picture,scale = photo(35)
    y,x = np.mgrid[:picture.shape[0],:picture.shape[1]].astype(np.float32)
    # Invert the camera numerically: find where each plate point lands, then draw the covering pixels.
    u,v = np.meshgrid((np.arange(image.shape[1])+.5)/PPM,(np.arange(image.shape[0])+.5)/PPM)
    world = FIT*np.stack([WIDTH/2-u,HEIGHT-v,np.full_like(u,DEPTH)],-1)
    uv = project(35,world)*scale
    seen = picture.copy()
    valid = (uv[...,0]>=0)&(uv[...,0]<picture.shape[1]-1)&(uv[...,1]>=0)&(uv[...,1]<picture.shape[0]-1)
    at = np.rint(uv[valid]).astype(int)
    seen[at[:,1],at[:,0]] = image[valid]
    exit_at = np.rint(project(35,FIT*np.array([-.411,1.573,DEPTH]))*scale).astype(int)
    cx,cy = exit_at
    a,b = max(cx-230,0),max(cy-330,0)
    cv.imwrite(str(work/"corridor-camera.png"),
               np.hstack([picture[b:b+600,a:a+420],seen[b:b+600,a:a+420]]))


if __name__=="__main__":
    entry = build()
    index = json.loads((out/"index.json").read_text("utf8"))
    index["planes"]["corridor"] = entry
    (out/"index.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n","utf8")
