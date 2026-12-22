# Auditoria: o modelo comparado com as fotos

```text
tools/venv-sfm/Scripts/python.exe pipeline/audit/compare.py p23 p24 --blend .work/room/room.blend
```

O render padrão é um **rascunho para cor e enquadramento**: 480 px de largura, 32 amostras adaptativas, OpenImageDenoise rápido,
6 rebatidas (difusa 4, transparente 8), sem cáusticas e com no máximo 10 s de amostragem por foto (cerca de 20 s de render). Se uma foto passar de 40 s de
render, o Blender é morto, o JSON ganha `renderTimeout` e o comando sai com código 2. `--final` renderiza em 960 px com 128
amostras e as rebatidas do `.blend`, sem limite de amostragem (bem mais lento). Arestas são sempre medidas em 960 px.

Opções: `--mode edges` (só geometria, sem Cycles), `--final`, `--samples`, `--width` (largura do render), `--out`,
`--view-transform AgX|Standard`, `--clutter-height` (1,1 m), `--no-denoise`, `--debug` (grava `pXX-matches.png`, com os pontos
da foto que entraram na medida). Vários nomes de foto usam uma só abertura do Blender.

Os modeladores regravam o `.blend` o tempo todo: para uma auditoria estável, aponte `--blend` para uma cópia na mesma
profundidade de pasta (ex.: `.work/audit/room-copy.blend`), para os caminhos de textura continuarem valendo.

## Saídas em `.work/audit/`

- `pXX-render.png`: Cycles pela câmera da foto, com a mesma distorção radial, 480 px. Exposição igualada à foto.
- `pXX-edges.png`: arestas do modelo sobre a foto. Magenta: profundidade; verde: normal; ciano: limite de material.
- `pXX-side.png`: foto e render lado a lado.
- `pXX.json`: `alignment` e, no modo completo, `surfaces`.

## Como ler o JSON

`alignment.median` e `p90` são a distância em pixels da foto de saída, medida só em arestas longas da casca acima de
`--clutter-height`. `lowEdges` resume as junções baixas, onde a foto pode mostrar um móvel no lugar da sala. `allMatches` é tudo
o que foi casado, sem filtro. Cada item de `edges` traz os extremos na foto (`from`, `to`) e no modelo (`worldFrom`, `worldTo`, em
metros) e `photoMinusModelPx`, o deslocamento `[dx, dy]` que leva a aresta do modelo à da foto. `measured: false` quer dizer que não
houve apoio coerente: aresta oculta, sem contraste ou afastada mais que `searchRadiusPx`. **Muitas rejeitadas não são aprovação.**

Em `surfaces`, cada região (superfície + material) tem a cor média na foto e no render nos mesmos pixels e o ΔE2000. Só entram os
pixels em torno da cor dominante da foto. `sampling`: `patch` usa as áreas limpas marcadas à mão em `patches.json` (hoje só piso,
em p05, p06, p07, p09, p10, p23, p30, p32, p34 e p35); `clear` usa a parte acima dos móveis; `cluttered` usa a região toda, tem
`confidence: low`, costuma pegar carteira no lugar da sala e **não entra** no ΔE do resumo por superfície (`null` se só houver
isso). Objetos `emissive` ficam fora.

## Limitações

- O número de alinhamento inclui o erro da câmera (`cameraReprojErrorPx` no JSON). Ele não separa erro do modelo de erro da pose.
- A busca pega a borda forte mais próxima na mesma direção. Uma borda paralela vizinha (trilho de cortina, calha, sombra) pode
  ser tomada pela aresta certa. Antes de mover geometria, olhe o `pXX-matches.png`.
- Móveis são mascarados por altura e cor, não por segmentação. Reflexos e manchas no piso entram na média.
- A exposição é um único ganho por foto, sem balanço de branco: um desvio de cor comum a todas as regiões aparece no ΔE.
- Com a câmera fora da sala (p01, p02), as malhas `glass` são ignoradas para se enxergar através delas.
- A casca é definida pelas coleções, `lightmap` e `surface` do contrato da modelagem; malha sem essas propriedades não é medida.

## Verificação da própria ferramenta

`pipeline/audit/selftest.py` renderiza 200 pontos pelo mesmo caminho do `compare.py` e compara o centroide de cada um com a fórmula
RADIAL (limite: 0,5 px). `testbox.py` monta uma caixa com as medidas de `data/measurements.json` para exercitar a ferramenta sem o
modelo da sala:

```text
tools/blender/blender.exe -b --factory-startup --python pipeline/audit/testbox.py -- .work/audit/testbox.blend
```
