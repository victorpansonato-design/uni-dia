# Levantamento fotográfico da sala Certifica

## Resultado

Medidas já corrigidas pelo fator de escala **1,0766** (68%: 1,062 a 1,091). Só fotos, sem trena.

| Medida | Antes | Agora | Sigma |
| --- | ---: | ---: | ---: |
| Largura W | 6,43 m | **6,92 m** | 0,14 m |
| Comprimento L | 13,99 m | **15,06 m** | 0,23 m |
| Pé-direito na entrada, parede branca | 2,94 m | **3,17 m** | 0,08 m |
| Pé-direito antes do degrau | 2,92 m | **3,15 m** | 0,08 m |
| Pé-direito depois do degrau | 2,73 m | **2,94 m** | 0,08 m |
| Pé-direito no tijolo | 2,72 m | **2,93 m** | 0,08 m |

- Rebaixo de 0,21 m em z ≈ −11,40 m. Variações de 3 cm no pé-direito são menores que a incerteza.
- Lousa de 4,63 × 1,11 m, borda inferior a 1,00 m. Vão da porta de 1,00 × 2,21 m.
- Pilar do fundo com eixo em x ≈ −1,98 m. Pilares das janelas em z ≈ −4,94 e −10,08 m.
- Módulo de tijolo com junta de 0,257 × 0,126 m.

## Escala e incerteza

O ajuste original supôs que o aviso do pilar era uma folha A4. A razão dos lados é 1,49 a 1,50 na p16 e na p19,
o que indica placa de 30 × 20 cm. A escala agora vem de dez medidas de objetos, em `pipeline/sfm/scale.py`.
"Medido" está na escala antiga. Sigma é a incerteza relativa, com a dúvida sobre o nominal incluída.
Os sigmas são julgamento de engenharia.

| Objeto | Fotos | Medido | Nominal | Fator | Sigma | Peso | Resíduo |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Placa tátil, passo com folga | p01, p31, p35 | 0,2322 m | 0,2515 m | 1,083 | 1,3% | 49% | +0,6% |
| Tomada 2P+T, polo ao terra | p33, p34 | 9,07 mm | 9,96 mm | 1,098 | 2,7% | 10% | +1,9% |
| Tubo T8, trecho visível | 7 fotos | 1,087 m | 1,170 m | 1,077 | 3,2% | 9% | 0,0% |
| Tijolo, fiada com junta | 7 fotos | 0,1172 m | 0,125 m | 1,066 | 3,5% | 7% | −1,0% |
| Avisos, lado maior | p01, p02, p15, p16, p19 | 0,281 m | 0,300 m | 1,066 | 3,5% | 7% | −1,0% |
| Tijolo, comprimento com junta | 7 fotos | 0,2395 m | 0,250 m | 1,044 | 3,5% | 6% | −3,1% |
| Avisos, lado menor | os mesmos | 0,188 m | 0,200 m | 1,067 | 4,5% | 4% | −0,9% |
| Espelho 4×4 | p30, p33, p34 | 0,116 m | 0,120 m | 1,032 | 4,5% | 3% | −4,3% |
| Tampo da carteira | p15, p16, p19 | 0,656 m | 0,730 m | 1,112 | 5% | 3% | +3,3% |
| Split, largura | p02, p31 | 1,082 m | 1,090 m | 1,007 | 7% | 1% | −6,6% |

A fusão usa verossimilhança t de Student (3 graus de liberdade) no logaritmo do fator. Sem um objeto por vez,
o fator fica entre 1,069 (sem a placa tátil) e 1,079. O intervalo soma a isso 1% pela diferença entre as duas pontas da sala.

**Origem dos nominais**

- Placa tátil: a [NBR 16537:2024](https://www.macae.rj.gov.br/midia/uploads/NBR-16537-2024.pdf), tabela 1, recomenda 50 mm entre relevos
  (42 a 53 mm aceitos) e meia distância até a borda. Cinco relevos dão 250 mm, o formato
  [vendido no mercado](https://www.aecweb.com.br/produto/piso-tatil-alerta/39611). A folga de 1,5 mm é suposta.
- Tijolo: há bloco de [11,5 × 11,5 × 24 cm](https://www.leroymerlin.com.br/bloco-ceramico-vedacao-11,5x11,5x24cm-olaria-dois-irmaos_88364591).
  A junta de 10 mm é suposta.
- Tomada: 19 mm entre polos e terra deslocado 3 mm, por [fonte secundária](https://dimensions.com/element/type-n-plug-socket).
  O texto da NBR 14136 não foi consultado.
- Split: evaporadora Elgin de 24 e 30 mil BTU/h com 1.090 mm, por [anúncio](https://www.kabum.com.br/produto/637926/split-parede-elgin-eco-ii-inverter-30-000-btu-h-so-frio-r32-220v-1f).
- Tubo, avisos, espelho e carteira: valores típicos supostos, sem ficha do modelo.

**Quem discorda, e por quê**

- Split: modelo e capacidade não são legíveis. Com 1,16 m corrigidos, pode ser um aparelho maior.
- Espelho: é quadrado nas p33 e p34, o que descarta a linha Liz de 120 × 133 mm. Marca desconhecida.
- Tijolo, comprimento: a parede externa vista na p31 e na p35, medida em placas táteis, tem módulo perto de 258 mm.
  O bloco real deve ser um pouco maior que 24 cm. Essa conta usa a própria placa tátil e por isso não entrou na fusão.
- Carteira: altura de 0,71 m corrigida, abaixo dos 0,73 m supostos.

**Fora da fusão**

- Lousa: 4,63 m corrigidos. Os 4,00 m prováveis pediriam fator 0,931, incompatível com todos os objetos acima.
- Perfilado: furos a cada 35 a 36 mm na escala antiga. Não achei o passo nominal em catálogo.
- Notebook e microfone: não medidos. Os modelos variam demais para ajudar.

**O que ainda pode estar errado**

- A placa tátil tem metade do peso. Se o piso externo estiver 1 cm acima ou abaixo do interno, a leitura da p01 muda 0,7%.
- A ponta do tijolo pede fator menor (1,04 a 1,07) que a da entrada (1,08). Pode haver deformação de 1% a 2% ao longo da sala.
- Uma única medida física, como a largura da porta, resolveria a escala.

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
Depois, `scale.py` mede os objetos e funde (cerca de 20 s), `apply_scale.py` corrige os dois JSONs juntos e
`verify_scale.py` compara as projeções. Com `scale.applied = true`, `apply_scale.py` se recusa a rodar de novo.
Rodar `deliver.py` regrava os dados na escala antiga: aplique a escala em seguida.
Na aplicação, 878 projeções nas 40 câmeras mudaram no máximo 0,013 px. As cópias anteriores estão em `.work/sfm/before-scale-*.json`.
As marcações foram corrigidas entre iterações. Refazer o ajuste pode alterar os valores.
As mídias, bancos e logs ficam fora do git.
