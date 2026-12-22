"""Writes assets/surfaces/index.json from the current measurements and the statistics of the last run."""
from common import *
from masks import views
def stats(n):
    p=work/f'{n}-stats.json';return read(p) if p.exists() else {}
def proof(n):
    p=work/f'proof-{n}.json';return {photo_id(int(k)):{a:v[a] for a in ('deltaE00_exposure','deltaE00_lightRemoved','p90','blocks')} for k,v in read(p).items()} if p.exists() else None
b,f,w,c=[stats(k) for k in ('brick','floor','wall','ceiling')];t=read(work/'tiles.json')
ids=lambda p:[photo_id(i) for i in views[p]]
planes={'brick':dict(plane='z=-L',sizeM=[W,B],origin=[-W,0,-L],u='+x',v='+y'),
 'floor':dict(plane='y=0',sizeM=[W,L],origin=[-W,0,0],u='+x',v='-z'),
 'wall':dict(plane='x=0',sizeM=[L,H],origin=[0,0,-L],u='+z',v='+y'),
 'ceiling':dict(plane='y=H',sizeM=[W,L],origin=[-W,H,0],u='+x',v='-z')}
conf={'brick':'alta até a 15ª fiada; média nas de trás das carteiras','floor':'alta no corredor junto à parede branca; média no restante','wall':'alta na faixa baixa vista; média no restante','ceiling':'média'}
photos={'brick':['p15','p16','p17','p14','p18','p19','p24'],'floor':ids('floor'),'wall':ids('wall'),'ceiling':sorted(set(ids('ceiling')+['p16','p17','p23','p37']))}
scalar={'brick':dict(metallic=0,ior=1.5,clearcoat=.55,clearcoatRoughness=.16,clearcoatMap='clearcoat.png'),'floor':dict(metallic=0,ior=1.5,clearcoat=0),'wall':dict(metallic=0,ior=1.46),'ceiling':dict(metallic=0,ior=1.46)}
synth={'brick':round(1-b['bricksObserved']/b['bricks'],3),'floor':round(1-f['observedFraction'],3),'wall':round(1-w['observedFraction'],3),'ceiling':round(1-c['observedFraction'],3)}
note={'brick':'Fração por tijolo sem cor medida. Estrias, poros, argamassa e brilho por face são sintetizados mesmo nos observados. A faixa atrás do pilar é só argamassa. Verniz só na face: use clearcoat.png.',
 'floor':'Desgaste já mesclado: falhas grandes recortadas de p11 e p25, lascas traçadas à mão em p11, p25 e p26. Fora da área vista, a textura vem de recortes do piso observado. Continuação da junta remendada até o vidro é suposição.',
 'wall':'Marcas acima de 60% da altura descartadas (eram sombras dos aparelhos).','ceiling':'Uma imagem para os dois planos do teto. O cordão das emendas (25 mm, relevo) é da geometria; aqui só a sujeira das bordas e a massa em volta, nas posições de measurements.json.'}
out={}
for k,p in planes.items():
    im=cv.imread(str(assets/k/'basecolor.png'));h_,w_=im.shape[:2];nh,nw=cv.imread(str(assets/k/'normal.png')).shape[:2]
    out[k]=dict(kind='plane',**{**p,'sizeM':[round(x,4) for x in p['sizeM']],'origin':[round(x,4) for x in p['origin']]},pixels=[w_,h_],pixelsNormalRoughness=[nw,nh],pxPerM=round(w_/p['sizeM'][0],1),scalars=scalar[k],photos=photos[k],synthesizedFraction=synth[k],confidence=conf[k],deltaE00=proof(k),note=note[k])
out['floor']['deltaE00MissingPaint']=proof('floor-with-wear')
tile={'blind':([.16,.16],dict(metallic=0,ior=1.5,openness=t['blind']['openness'],transmission=t['blind']['transmission'],opacityMap='opacity.png',transmissionMap='transmission.png',doubleSided=True),['p25','p37','p26','p36'],'média','Trama de 1,25 mm. Abertura e transmissão estimadas pelo contraste do exterior em p37.'),
 'shade':([.16,.16],dict(metallic=0,ior=1.5,openness=t['shade']['openness'],transmission=t['shade']['transmission'],opacityMap='opacity.png',transmissionMap='transmission.png',doubleSided=True),['p26','p37','p30'],'média','Mesma trama, cinza, mais fechada e acetinada: reflete as lâmpadas.'),
 'olive':([1.,1.],dict(metallic=0,ior=1.5),['p11','p16','p19','p26'],'média','Cor pela razão com a parede branca na mesma foto.'),
 'corridor-floor':([2.,2.],dict(metallic=0,ior=1.5),['p01','p31','p35','p38'],'média','Cor em p01. Juntas ficam na geometria.'),
 'corridor-brick':([round(x,4) for x in t['corridor-brick']['size']],dict(metallic=0,ior=1.5,clearcoat=.35,clearcoatRoughness=.2),['p31','p35','p38'],'média','Mesmo módulo do tijolo da sala, lote mais vermelho. Paginação sintetizada.'),
 'floor-detail':([.6,.6],dict(blend='basecolor multiplica por 2 em linear; roughness soma (r-0,5); normal combina'),['p01','p34'],'média','Microrrelevo e riscos finos, para somar ao floor de perto.'),
 'wall-detail':([.5,.5],dict(blend='basecolor multiplica por 2 em linear; roughness soma (r-0,5); normal combina'),['p33','p34'],'baixa','Textura de rolo. As fotos não resolvem o relevo.')}
for k,(s,sc,ph,cf,nt) in tile.items():
    im=cv.imread(str(assets/k/'basecolor.png'));h_,w_=im.shape[:2];out[k]=dict(kind='tile',sizeM=s,pixels=[w_,h_],pxPerM=round(w_/s[0],1),scalars=sc,photos=ph,synthesizedFraction=1.0,confidence=cf,note=nt)
out['_about']=dict(units='m',uv='u para a direita e v para cima na imagem; v=0 é a borda de baixo',basecolor='sRGB',data='linear (normal OpenGL, +Y)',generator='pipeline/textures/surfaces/build.py',externalTextures=[],deltaE00='exposure: um ganho por canal; lightRemoved: sem o gradiente suave de luz. Médias de blocos de 64 px na foto em alta.')
for v in out.values():
    d=assets/next(k for k in out if out[k] is v)
    if d.is_dir():v['files']=sorted(p.name for p in d.glob('*.png'))
(assets/'index.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8');print(len(out)-1,'superfícies')
