# Levantamento fotográfico da sala Certifica

## Resultado

- Largura estimada de **6,43 m** e comprimento de **13,99 m** na escala do ajuste.
- Na parede branca, o pé-direito vai de 2,94 m na entrada a 2,92 m antes do degrau.
  Depois cai para 2,73 m e chega a 2,72 m no tijolo. Rebaixo de 0,19 m em z ≈ −10,59 m.
  As variações de 3 cm no comprimento e 1 cm entre laterais são menores que a incerteza do ajuste.
- A lousa mede cerca de 4,30 × 1,03 m, borda inferior a 0,93 m. Vão da porta de 0,93 × 2,05 m.
- O pilar do fundo tem eixo em x ≈ −1,84 m. Módulo de tijolo com junta de 0,238 × 0,117 m.
- Pilares das janelas em z ≈ −4,59 e −9,36 m. O rebaixo do teto começa depois do segundo.
- Os números servem à modelagem. As fotos não contêm uma dimensão certificada.

## Escala e incerteza

Usei os cantos do aviso no pilar como restrição A4 horizontal (297 × 210 mm), com pesos finitos.
O enquadramento, a razão das bordas e a leitura na p16 são compatíveis com essa hipótese.
A largura reprojetada sobre o plano ajustado é 289 mm. A folha participa do ajuste.
Os demais controles abaixo foram estimados sem impor suas dimensões nominais.

| Controle | Medido | Nominal suposto | Multiplicador da escala |
| --- | ---: | ---: | ---: |
| Aviso, largura na p16 | 0,289 m | 0,297 m | 1,028 |
| Espelho 4×4 na p34, largura externa | 0,109 m | 0,115 m | 1,053 |
| Vão luminoso, mediana de seis tubos | 1,084 m | 1,200 m | 1,107 |
| Tampo da carteira, quatro pontos em p15, p16 e p19 | 0,656 m | 0,750 m | 1,143 |

Os fatores do aviso e do espelho diferem 2,5%. Carteira e tubo diferem 3,2% entre si.
Os extremos diferem 11,2%. A parte iluminada exclui ponteiras e a carteira pode ser mais baixa.
Mantive a escala do ajuste com A4. Uma medida física de parede permitiria corrigir a escala comum
das dimensões e translações sem mudar rotações ou focais. Cada sigma combina em quadratura
10% comuns de escala e uma tolerância local estimada. São margens de engenharia, sem calibração estatística.

## Câmeras e validação

Extraí SIFT localmente nas 40 fotos e em 122 quadros escolhidos pela variância do laplaciano.
O PyCOLMAP verificou 868 pares em lotes de 16. Houve 34 fotos registradas em componentes
separados da primeira passagem. Após separar as lentes, usei as poses de 25 fotos do componente
principal como referências. Nesse componente, 44 quadros do vídeo e 25 fotos deram 0,56 px
de erro médio em pontos automáticos. As demais vistas foram ligadas por elementos da sala.
Ajustei conjuntamente câmeras, planos ortogonais, quinas e segmentos com perda robusta.
A etapa final reajustou cada câmera com a geometria fixa e distorção radial por grupo de lente.
As 40 fotos têm pose. As p22, p25, p26, p33, p34 e p37 dependeram de controle estrutural sem SfM.
O campo reprojErrorPx usa distância euclidiana para pontos e perpendicular para linhas.
Média das 40 médias de **5,29 px**, mediana de 4,60 px e média dos 880 controles de 5,41 px.
São resíduos de ajuste. A repetição das carteiras e dos perfis dificulta a associação automática.
Baixa confiança em p11, p32, p33, p36 e p37. Na p33 o painel é ambíguo. Nas duas últimas
a combinação de distância e zoom é pouco determinada. Há desvios locais de até cerca de 52 px,
especialmente em p36, e erros nas pontas dos splits. O piso fica oculto em muitos trechos.
Revisei as projeções, inclusive p01, p02, p05, p07, p10, p12, p15, p16, p18, p23 a p28 e p34.
Verde indica a caixa, laranja pilares e rebaixo, ciano porta e lousa, amarelo eixos das calhas.
A projeção atravessa obstáculos. As linhas representam arestas e eixos mesmo sob ocultação.

## Uso dos dados

Em cameras.json, quaternion é [x,y,z,w], câmera three.js olhando para −Z, vfov em graus.
RADIAL usa params = [f,cx,cy,k1,k2]. No sistema óptico com y para baixo e z à frente,
divida x e y por z, multiplique por f(1 + k1 r² + k2 r⁴) e some o ponto principal.
Em measurements.json, measurements traz valor, sigma, método e fotos. values preserva os
escalares do ajuste. Posições vetoriais já usam XYZ do projeto. Distâncias escalares são positivas.
A, B, C e D seguem porta, janela da entrada, janela do fundo e canto tijolo/branco.
I e J são os pilares das janelas. Q e R são projetores. X e Z são splits, na ordem entrada → fundo.
T1 é o0, T2 é outletNearBin e T3 a T13 são o1 a o11. C1 a C9 têm eixos em endpoints.
As juntas do forro são parciais. Avanços, faces das caixas e partes sob as persianas têm menor precisão.

## Reprodução local

Na raiz, execute `tools/venv-sfm/Scripts/python.exe pipeline/sfm/overlay.py` para projetar os JSONs
em `.work/sfm/overlay/`. O ambiente usa Python 3.12, PyCOLMAP 4.2.1, OpenCV 5.1, NumPy e SciPy.
A sequência experimental em pipeline/sfm foi reconstruct.py extract, match.py photo links video,
map.py refine, fit.py, align.py, fit.py guided, fit.py guided polish, export.py e deliver.py.
As marcações foram corrigidas entre iterações. Refazer o ajuste pode alterar os valores.
As mídias, bancos e logs ficam fora do git.
