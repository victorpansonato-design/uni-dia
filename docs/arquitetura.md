# Arquitetura

Decisões tomadas em 22/12/2026. Base: `docs/pesquisa/pilha-3d.md`.

## Fluxo

```text
fotos ─► pipeline/sfm ─► data/cameras.json, data/measurements.json ─┐
fotos ─► perito visual ─► data/inventory.json ──────────────────────┼─► data/room.spec.json
                                                                    ▼
pipeline/textures ─► pipeline/blender (geometria ─► bake) ─► pipeline/encode ─► public/assets/room/
                                                                    ▼
                                     src/ (three.js) ─► auditoria: mesma câmera da foto
```

`data/room.spec.json` é a única fonte de dimensões. O orquestrador é o único que a edita.

## Decisões

| Tema | Escolha | Motivo |
| --- | --- | --- |
| Técnica | malha paramétrica em metros, luz pré-calculada | sala vazia não existe nas fotos; os estandes precisam de geometria real |
| Exibição | three.js 0.188.0 puro, WebGL 2, TypeScript, Vite | cena estática, um só backend para validar, sem interface que justifique React |
| Luz | Cycles 5.3.1 em CPU, só difusa, HDR linear, denoise RTLightmap | resultado de path tracing a custo quase zero no navegador |
| Lightmap | KTX2 UASTC HDR 4x4 no segundo UV; EXR como referência | HDR real e pouca memória de vídeo |
| Reflexo | sonda da própria sala com projeção em caixa; reflexo planar do piso só no nível alto | o piso escuro refletindo as janelas é metade do realismo |
| Cor | saída sRGB, AgX como ponto de partida, comparado à foto | altas luzes das janelas |
| Pós | nenhum no início; MSAA nativo | oclusão já está no bake |

## Contrato `public/assets/room/manifest.json`

```jsonc
{
  "version": 1,
  "model": "room.glb",                  // uv = material, uv1 = lightmap
  "lightmaps": [                        // cada malha tem userData.lightmap = id
    { "id": "shell", "high": "shell.2k.ktx2", "low": "shell.1k.ktx2", "intensity": 1.0 }
  ],
  "probe": { "url": "probe.ktx2", "center": [0,0,0], "boxMin": [0,0,0], "boxMax": [0,0,0] },
  "exposure": 1.0
}
```

- `lightmap` guarda irradiância na convenção do three.js: `intensity` 1 se o arquivo contém E, π se contém E/π.
- Malhas com `userData.surface` em `floor`, `wall`, `glass`, `blind`, `ceiling`, `prop` recebem o tratamento daquela
  superfície na aplicação. Malhas com `userData.emissive = true` são luminárias.
- Nada de luz em tempo real nas malhas com lightmap.

## Contrato da modelagem

`pipeline/blender/build_room.py` monta a cena chamando `build(ctx)` de cada módulo em `pipeline/blender/room/`, nesta ordem:

| Módulo | Dono |
| --- | --- |
| `context`, `shell`, `ceiling`, `facade`, `windows`, `corridor`, `exterior`, `lights` | Modelador de estrutura |
| `board`, `climate`, `electrical`, `shelf`, `cabinet`, `av`, `bin` | Modelador de objetos |

Um módulo ausente é pulado com aviso, para que cada dono trabalhe sem esperar o outro. `ctx` (em `room/context.py`) oferece:

- `ctx.v`: `values` de `data/measurements.json`; `ctx.spec`: `data/room.spec.json`; `ctx.inv[id]`: item do inventário. Se medida e spec divergirem,
  vale `measurements.json`.
- `ctx.p(x, y, z)`: converte metros do projeto (Y para cima) para o Blender: `(x, -z, y)`.
- `ctx.material(name)`: material pelo nome da pasta em `assets/surfaces/`; sem a pasta, usa a cor do inventário.
- `ctx.graphic(name)`: material com a arte de `assets/graphics/`, tamanho em metros vindo do `index.json`.
- `ctx.add(obj, collection, surface, lightmap=None, emissive=False)`: põe na coleção e grava as propriedades da malha.
- `ctx.box`, `ctx.tube`, `ctx.sweep`: primitivas com bisel.

Coleções: `shell`, `ceiling`, `facade`, `windows`, `props`, `loose`, `corridor`, `exterior`. `lightmap`: `shell`, `ceiling`, `props` ou `corridor`.
`surface` é a classe que a aplicação trata (lista acima), e não o nome da textura.

## Navegação

`data/room.spec.json` traz `nav`: `area` (polígono andável em [x, z]), `obstacles`, `start` e `eyeHeight`. A aplicação não conhece
nenhuma medida além dessas.

## Orçamento

| Item | Meta |
| --- | --- |
| Primeira visita no celular | até 6 MiB para começar a andar, até 12 MiB com refinamento |
| Quadro em movimento | p95 ≤ 33 ms na GPU integrada, 16,7 ms desejável |
| Memória do pipeline | pico de 3 GB por processo enquanto a máquina tiver pouca RAM livre |
