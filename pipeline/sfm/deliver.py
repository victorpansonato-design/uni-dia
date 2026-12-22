"""Package the survey and preserve the scalar keys read by the room builder."""
import json
from controls import controls
from fit import base, geometry, split, np, Path, Rotation, matrix, tags

def clean(x):
    a=np.asarray(x).round(5)
    return a.tolist()
def photo(ids):
    return [f'p{i:02d}' for i in sorted(set(ids))]
def save(name,items):
    Path('data',name+'.json').write_text(json.dumps(items,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
x=np.load(base/'final.npy')
cams,d=split(x)
g=geometry(d)
ctrl=controls(x)
cameras=json.loads((base/'camera-fit.json').read_text())
main=set(range(1,20))|{24,29,32,36,39,40}
separate={20,21,23,27,28,30,31,35,38}
for i,(row,camera) in enumerate(zip(cams,cameras,strict=True),1):
    camera['method']='SfM + ajuste estrutural' if i in main else 'Ajuste estrutural'
    camera['registeredBySfM']=i in main|separate
    if i in (11,32,33,36,37): camera['confidence']='low'
    local=Rotation.from_quat(camera['quaternion']).as_matrix()
    conversion=np.diag([-1,1,-1])@matrix(row[None,3:6])[0].T@np.diag([1,-1,-1])
    assert np.max(np.abs(conversion-local))<1e-7
    assert np.linalg.norm(camera['position']-row[:3]*[-1,1,-1])<1e-5
    assert abs(camera['vfov']-np.degrees(2*np.arctan(640/camera['params'][0])))<.0001
assert len(cameras)==40
checks={}
def check(name,nominal,ids,method):
    raw=ctrl[name]
    checks[name]=dict(value=clean(raw),nominalGuess=nominal,scaleFactor=clean(nominal/raw),photos=photo(ids),method=method)
check('paper',.297,[16],'Largura média das bordas sobre a face do pilar, com hipótese A4 incorporada ao ajuste.')
check('desk',.75,[15,16,19],'Mediana de quatro cantos de tampos triangulados. Altura nominal aproximada.')
check('tube',1.2,[16,25,28,30,38,40],'Mediana do vão luminoso sobre o plano de cada calha. As ponteiras cobrem parte dos tubos.')
check('plate',.115,[34],'Largura do espelho 4×4 no plano da parede. Dimensão externa nominal suposta.')
out={}
def add(key,value,err,method,ids):
    # Add a correlated relative uncertainty; a shared scale change affects all axes.
    assert ids and key not in out,key
    out[key]=dict(value=clean(value),sigma=clean(np.hypot(err,np.asarray(value)*.10)),method=method,photos=photo(ids))
def raw(keys,err,method,ids):
    for k in keys.split():add(k,d[k],err,method,ids)
def picks(k):
    return sorted({i+1 for i,tag,*_ in tags if k in tag.split('-')})
def xyz(key):return np.array(g[key])*[-1,1,-1]
wide=[1,2,3,5,6,7,9,10,12,13,15,16,18,21,22,23,24,25,26,27,28,30,31,40]
raw('W L Y',.1,'Ajuste conjunto dos planos ortogonais, do piso e dos cantos. Y no canto da porta.',wide)
raw('tilt slope',.06,'Variação total ajustada de altura em direção às janelas e ao fundo, sem o degrau. Compatível com zero.',wide)
raw('beamZ rearStep',.075,'Ajuste dos extremos da face vertical do rebaixo e da borda inferior.',[11,12,14,20,21,23,24,29,36,39,40])
for key,label in [('A','entranceDoor'),('B','entranceWindows'),('C','brickWindows'),('D','brickWhite'),('beam','stepLowWhite'),('beamW','stepLowWindows')]:
    add('height.'+label,g[key][1],.065,'Plano de teto local nos cantos e no degrau.',wide)
for i in ('beam','beamW'):
    add('height.'+i+'High',g[i][1]+d['rearStep'],.065,'Aresta superior do rebaixo.',[12,23,24,29,36,40])
for key in ['I','J']:
    raw(key,.055,'Distância à fachada do eixo do pilar das janelas.',picks(key))
    add('windowPier.'+key+'.width',.21 if key=='J' else .17,.04,'Interseção das bordas com o plano das janelas, parcialmente cobertas por persianas.',[11,18] if key=='J' else [4,26])
add('windowBeamHeight',.26,.045,'Faixa entre topo da persiana e teto no segundo pilar.',[11,26])
raw('post postWidth postDepth notice',.035,'Eixo desde a parede branca, largura, avanço e cota do aviso no pilar do tijolo.',[6,7,12,13,15,16,19,24,28,40])
add('brickBeamHeight',.119,.02,'Separação vertical do forro até a primeira fiada no plano do fundo.',[16])
add('brickWidth',ctrl['brickWidth'],.009,'Média sobre cinco módulos horizontais com junta.',[16])
add('brickHeight',ctrl['brickHeight'],.006,'Média sobre dezesseis fiadas com junta.',[16])
add('brickJoint',.012,.004,'Espessura visual de cerca de três pixels para 29 pixels de fiada.',[16])
raw('door head jamb',.025,'Vão livre, altura de verga e distância da ombreira à parede branca.',[1,2,22,25,30,31,35,38])
raw('U',.045,'Montante intermediário da fachada, distância à parede branca.',[1,25,26,30,38])
raw('V',.09,'Fenda entre persianas na metade próxima às janelas. Perfil estrutural não confirmado.',[25,26,30,38])
add('doorOuterPost',d['door']+d['jamb']+.063,.03,'Eixo estimado do perfil do lado da folha recolhida.',[1,2])
add('frameWidth',.127,.014,'Perfis da porta e montante central no plano de entrada.',[1,2])
add('transomFrameHeight',.147,.025,'Face aparente do conjunto verga e trilho.',[1,2])
add('glassSeamsFromWhite',[1.926,2.798],.045,'Interseção das emendas visíveis com a fachada.',[1])
add('doorGlassEdge',.82,.035,'Posição em planta da borda do vidro na abertura observada.',[1,2])
raw('boardStart boardWidth boardY boardHeight',.04,'Cantos e junta das duas chapas no plano da lousa. Distância inicial medida desde a fachada.',[2,5,6,7,9,10,12,20,21,22,23,27,28,30,31,32,34,35])
add('boardOffset',.035,.02,'Hipótese para afastamento do vidro com fixadores, pouco visível de perfil.',[7,32,34])
raw('acX acZ acWidth acDrop acH acDepth',.055,'Centros longitudinais dos splits, dimensões compartilhadas e distância do centro ao teto. Ajuste pela face frontal.',[2,5,7,12,22,23,27,29,30,31])
for key in ('X','Z'):
    add('ac.'+key+'.center',xyz(key)+[d['acDepth']/2,0,0],.065,'Centro volumétrico aproximado entre a face e a parede.',[2,5,22,23,27,30,31] if key=='X' else [7,12,21,22,23,29])
raw('shelfY shelfZ',.04,'Altura do tampo e centro em profundidade na parede branca.',[7,12,13,22,23,28,32])
add('shelfDepth',.39,.045,'Borda livre projetada no plano ajustado da prateleira.',[13,32])
add('shelfWidth',.59,.06,'Comprimento da aresta frontal da prateleira.',[13,32])
raw('boxY boxZ',.05,'Centro da caixa de equipamentos, altura e afastamento do fundo.',[12,13,15,16,19,24,29,32])
add('cabinetFrontSize',[.37,.23],.05,'Vão aparente da face da caixa no plano paralelo ao fundo.',[16])
raw('switchY switchZ signY signZ',.04,'Centro das teclas e placa na parede da porta.',[1,2,25,27])
raw('outletY',.025,'Cota média compartilhada dos espelhos baixos.',[1,2,6,7,13,16,22,23,27,29,30,31,32,34,35])
for i in range(12):
    k='o'+str(i)
    raw(k,.08,'Distância do eixo da tomada à fachada. Índice começa em zero. Não inclui a possível tomada encoberta pela lixeira.',picks(k))
add('outletNearBin',ctrl['nearBin'],.18,'Distância à fachada de T2, parcialmente visível na borda da lixeira. Interseção com a parede branca. Identificação incerta.',[35])
add('outletPlateSize',[ctrl['plate'],.107],.012,'Diferença entre cantos opostos do espelho junto à emenda da lousa.',[34])
add('shelfOutletCenter',[0,.93,-9.56],.045,'Interseção do ponto de energia acima da prateleira com a parede.',[29,32])
for s in 'ABCD':
    p=picks('s'+s)
    raw('speaker'+s+' ss'+s,.09,'Distâncias do centro à parede de extremidade e à parede lateral mais próximas.',p)
    add('speaker.'+s+'.center',xyz('s'+s),.08,'Centro aparente da caixa, ajustado pelas vistas cruzadas.',p)
raw('speakerDrop',.05,'Queda comum dos centros das caixas em relação ao teto local.',[1,4,12,15,16,17,20,24,25,27])
add('speakerFrontSize',[.32,.22],.055,'Ordem de grandeza da face visível pela profundidade dos centros. Orientação oblíqua.',[1,16,24])
for key in 'QR':
    ids=picks(key)
    raw(key+'x '+key+'z '+key+'drop',.085,'Centro do projetor medido desde a parede branca e a entrada, e queda desde o teto alto.',ids)
    add('projector.'+key+'.center',xyz(key),.08,'Centro da caixa suspensa ajustado com o eixo do suporte.',ids)
    add('projector.'+key+'.size',[.32,.16,.34],.065,'Estimativa das faces da gaiola pela diagonal aparente e altura. Largura e profundidade pouco separáveis.',[28,37] if key=='Q' else [24,36])
for j in range(9):
    k=str(j)
    ids=picks('L'+k)
    raw('tray'+k+' drop'+k,.055,'Distância do eixo à entrada e queda no plano de referência. C8 e C9 usam o plano rebaixado.',ids)
    add('C'+str(j+1)+'.endpoints',[xyz('L'+k),xyz('W'+k)],.065,'Extremos do eixo transversal nas paredes branca e das janelas. Coordenadas XYZ.',ids)
for j in range(2,6):
    raw('seam'+str(j),.14,'Interseção de juntas visíveis com o forro alto, identificação aproximada entre perfis.',picks('s'+str(j)))
add('frontSeams',[.92,1.84,2.95],.14,'Prolongamento das juntas até a parede branca em p27. Sequência parcial.',[27])
for name,ids,err in [('paper',[16],.012),('tube',[16,25,28,30,38,40],.06),('desk',[15,16,19],.055)]:
    add(name,ctrl[name],err,checks[name]['method'],ids)
assert set(d)<=set(out)
result=dict(status='estimated',units='m',source='pipeline/sfm/deliver.py',
    convention='Escalares de posição em distâncias positivas desde x=0 ou z=0, salvo afastamentos locais indicados. Vetores XYZ no sistema do AGENTS.md.',
    scale=dict(note='A4 como restrição de escala. Sem dimensão certificada. Sigma combina incerteza local estimada com 10% de escala comum.',checks=checks),
    values={k:round(float(v),4) for k,v in d.items()},measurements=out)
save('cameras',cameras)
save('measurements',result)
print(len(out),'measurements',sum(o['controlCount'] for o in cameras),'controls')
print('weighted',np.average([o['reprojErrorPx'] for o in cameras],weights=[o['controlCount'] for o in cameras]))
