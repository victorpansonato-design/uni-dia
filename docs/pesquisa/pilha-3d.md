# Pilha 3D para a sala Certifica vazia

Pesquisa de 22/12/2026 · Etapa 1 · Windows x64, Intel integrada e celular.

**Decisão** — manter a malha paramétrica em metros, Cycles offline, glTF 2.0 e three.js puro.
Usar as fotos para recuperar câmera, detalhes e materiais, com máscaras para carteiras, cadeiras e suas sombras.
Toda dimensão e o volume navegável vêm de `data/room.spec.json`. Registrar lacunas como suposições.
Os orçamentos abaixo são propostas para teste. A pesquisa foi documental, sem instalação, execução de código externo ou benchmark.

## Teste da hipótese

O tamanho de 960 × 1280 px sozinho não inviabiliza Gaussian Splatting. O [Gaussian Grouping](https://raw.githubusercontent.com/lkeab/gaussian-grouping/main/docs/edit_removal_inpaint.md)
mostra remoção de objetos e usa LaMa para preencher regiões nunca vistas ([código principal Apache-2.0](https://raw.githubusercontent.com/lkeab/gaussian-grouping/main/LICENSE)).
Esse é o limite para esta entrega. Um preenchimento convincente pode errar juntas, reflexos e sombras. Também seria preciso recuperar a escala e um piso para colisão.
Para testar a objeção, reprojetar as vistas mascaradas e os quadros úteis do vídeo na malha. Mapear texels sem observação e comparar vistas reservadas.
Onde houver cobertura, aproveitar detalhes retificados, retirando a iluminação antes de aplicar o bake. Onde faltar, extrapolar apenas padrões verificados e documentar.
Reconsiderar splats se houver captura vazia com paralaxe e erro menor nas mesmas câmeras, dentro do orçamento móvel.
Panoramas ligados por cliques preservam fotos reais, mas restringem posições e aqui preservariam a mobília.

## 1. Aplicação e renderizador

**[three.js r188](https://raw.githubusercontent.com/mrdoob/three.js/r188/package.json) com TypeScript, [WebGLRenderer](https://threejs.org/docs/pages/WebGLRenderer.html) e WebGL 2.**
Uma cena estática permite renderizar sob demanda durante carga, movimento, arrasto e redimensionamento. Começar com DPR limitado a 1,5 e baixar até 1 sob carga.
Medir tempo de quadro no aparelho real. Meta inicial de p95 ≤ 33 ms em movimento, com 16,7 ms desejáveis na integrada.

O [WebGPURenderer](https://threejs.org/manual/pages/webgpurenderer.html) já recua para WebGL 2. TSL oferece
[reflexo com rugosidade](https://raw.githubusercontent.com/mrdoob/three.js/r188/examples/webgpu_reflection_roughness.html)
e [LightMapper](https://threejs.org/docs/pages/LightMapper.html), bons motivos para reavaliar a escolha.
Calcular a luz no dispositivo repetiria trabalho estático. Aqui pesam a validação em dois backends e a incompatibilidade dos ajustes GLSL via
[`onBeforeCompile`](https://threejs.org/docs/pages/Material.html) com o caminho TSL. Isolar o ajuste de reflexos em um módulo.
Reabrir a decisão se um protótipo TSL simplificar esse módulo e igualar tempos e imagem também no backend WebGL 2.

[React Three Fiber](https://raw.githubusercontent.com/pmndrs/react-three-fiber/master/readme.md) ([9.8.2, MIT](https://registry.npmjs.org/@react-three/fiber/9.8.2)) é útil para composição declarativa com React.
Sem interface, manter câmera, seleção por raio e ciclo de renderização independentes. Interatividade futura por si só não exige React. Adiar os estandes.

## 2. Lightmaps e segundo UV

1. No [bake do Cycles](https://docs.blender.org/manual/en/5.3/render/cycles/baking.html), usar Diffuse com Direct + Indirect e Color desligado.
   Preservar os materiais nos rebotes. Excluir brilho especular e transformações de exibição. Guardar matriz OpenEXR RGB half linear, com compressão sem perdas.
2. Exportar UV de material primeiro, atlas de luz depois, com [export_texcoords](https://raw.githubusercontent.com/blender/blender/v5.3.1/scripts/addons_core/io_scene_gltf2/__init__.py).
   Validar `TEXCOORD_0 → uv` e `TEXCOORD_1 → uv1` no [GLTFLoader r188](https://raw.githubusercontent.com/mrdoob/three.js/r188/examples/jsm/loaders/GLTFLoader.js).
   Associar o atlas externo a IDs estáveis em extras ou manifesto. O carregador não liga automaticamente o bake ao material.
3. Em [MeshStandardMaterial](https://threejs.org/docs/pages/MeshStandardMaterial.html), definir `lightMap = atlas`,
   [`atlas.channel = 1`](https://threejs.org/docs/pages/Texture.html), `flipY = false` e `colorSpace = LinearSRGBColorSpace`.
   Conferir orientação com padrão assimétrico antes de comprimir. Marcar `material.needsUpdate` se o mapa entrar após a compilação.
4. Calibrar em placa difusa com luz conhecida. O [shader](https://raw.githubusercontent.com/mrdoob/three.js/r188/src/renderers/shaders/ShaderChunk/lights_fragment_maps.glsl.js)
   soma irradiância e a [BRDF](https://raw.githubusercontent.com/mrdoob/three.js/r188/src/renderers/shaders/ShaderChunk/lights_physical_pars_fragment.glsl.js) inclui 1/π.
   Usar intensidade 1 se o arquivo contém E, π se contém E/π. Comparar valores lineares antes de ajustar exposição.
   Desligar luzes difusas duplicadas e suprimir a parcela `getIBLIrradiance` do ambiente nos materiais com bake, preservando a especular.

**Entrega preferida** — KTX2 UASTC **HDR 4×4**, mipmaps lineares e Zstd, fora do GLB. O
[`KTX2Loader.detectSupport(renderer)`](https://threejs.org/docs/pages/KTX2Loader.html) da
[r188](https://raw.githubusercontent.com/mrdoob/three.js/r188/examples/jsm/loaders/KTX2Loader.js) aproveita ASTC HDR compatível,
transcodifica para BC6H unsigned com BPTC ou expande para RGBA half. Testar o perfil HDR, pois ASTC LDR sozinho não basta.
Um atlas 2048² com mipmaps ocupa cerca de 5,33 MiB a 8 bits/texel ou 42,67 MiB em RGBA16F. Oferecer 1024² no último caso, cerca de 10,67 MiB.
BC6H direto restringiria os aparelhos. EXR é a referência para comparar manchas de bloco e gradientes, com custo maior de transferência e memória decodificada.

RGBM exige decodificação antes da iluminação, alcance definido e cuidados com filtragem e alfa. O shader padrão lê apenas RGB.
AVIF/WebP em 8 bits economizam rede, mas podem degradar penumbras e expandem em memória. Reservar para cores LDR se compensar.
Não declarar o atlas HDR como [KHR_texture_basisu](https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/2.0/Khronos/KHR_texture_basisu/README.md) de um material glTF.

**Costuras** — ilhas únicas em [0,1], densidade coerente, cortes em quinas, margem inicial de 16 texels por lado em 2K e separação ≥ 32.
Dilatar após denoise e gerar cada mip com máscara de ilha, evitando mistura de regiões distantes. Inspecionar cantos, rodapés e piso rasante em vários níveis.
Para conter faixas, manter HDR linear até a saída, testar dithering na conversão final para 8 bits e comparar ao EXR. Dithering não corrige blocos do codec.

## 3. Blender portátil, CPU e denoise

**Blender 5.3.1** no [índice oficial](https://download.blender.org/release/Blender5.3/), ZIP x64 de 08/12/2026.
Conferi o cabeçalho do arquivo e a linha do manifesto oficial. O binário não foi baixado nem verificado localmente.

- [blender-5.3.1-windows-x64.zip](https://download.blender.org/release/Blender5.3/blender-5.3.1-windows-x64.zip) · 425.321.584 bytes
- [blender-5.3.1.sha256](https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256) · `7545c1e6e505297e8ba63d2cd6939daeba6c90c91946a8f6b7ef741e334b8005`

Validar o hash antes de extrair em `tools/`. Usar [modo sem interface](https://docs.blender.org/manual/en/5.3/advanced/command_line/arguments.html)
com `--background --factory-startup --threads 6 --python-exit-code 1` antes do script e Cycles em CPU como base reprodutível.
[bpy 5.3.1](https://pypi.org/pypi/bpy/5.3.1/json) tem wheel win_amd64 para CPython 3.13. Serve para testes em ambiente virtual compatível.
Preferir o ZIP pelo Python incluído e pelo conjunto de exportadores da distribuição. Validar a presença do exportador glTF se migrar para bpy.

O [125U](https://www.intel.com/content/www/us/en/products/sku/237330/intel-core-ultra-5-processor-125u-12m-cache-up-to-4-30-ghz/specifications.html)
tem Intel Graphics, 4 Xe-cores. O [manual 5.3](https://docs.blender.org/manual/en/5.3/render/cycles/gpu_rendering.html) lista Arc A/B para oneAPI.
**Sem garantia oficial nesta iGPU.** O [filtro real](https://raw.githubusercontent.com/blender/blender/v5.3.1/intern/cycles/device/oneapi/device_impl.cpp)
avalia Level Zero, unidades de execução, threads por unidade, recursos e driver. O nome comercial sozinho não prevê a enumeração.
Com o driver local 32.0.101.8991, consultar [`get_devices_for_type('ONEAPI')`](https://raw.githubusercontent.com/blender/blender/v5.3.1/intern/cycles/blender/addon/properties.py),
filtrar por `device.type == 'ONEAPI'` para excluir a CPU e testar um recorte idêntico em CPU e GPU se a integrada aparecer.
Só adotar GPU após conferir dispositivo efetivo, tempo total, estabilidade e ruído em várias execuções.

A [RAM é compartilhada](https://www.intel.com/content/www/us/en/support/articles/000020962/graphics.html).
Um buffer RGBA float32 4096² custa 256 MiB, sem BVH, texturas, cópias e denoise. Fazer um atlas por vez, começar em 2K e medir pico do processo.
Em 15,5 GB, propor teto inicial de 9 GiB para o pipeline e reduzir resolução ou dividir o bake se houver paginação.

Aplicar [Open Image Denoise RTLightmap](https://raw.githubusercontent.com/RenderKit/oidn/v2.5.1/README.md) ao HDR antes da compressão.
Usar [oidnDenoise](https://raw.githubusercontent.com/RenderKit/oidn/v2.5.1/apps/oidnDenoise.cpp) com `--filter RTLightmap --hdr` e `--threads 6`,
via PFM linear se necessário. Proteger bordas com preenchimento e comparar com recorte de mais amostras. Evitar filtro LDR ou confiar no denoise da câmera.

## 4. Reflexos do piso e do vidro

**Híbrido por qualidade** — começar com uma sonda HDR estática da própria sala e habilitar um único planar no piso apenas se a foto e o tempo de quadro justificarem.

| Técnica | Custo e qualidade | Aplicação |
| --- | --- | --- |
| Cubemap local com [PMREM](https://threejs.org/docs/pages/PMREMGenerator.html) e [projeção em caixa](https://raw.githubusercontent.com/mrdoob/three.js/r188/src/nodes/functions/material/getParallaxCorrectNormal.js) | Seis vistas uma vez, interseção raio/caixa e amostra filtrada por rugosidade por fragmento. Erra oclusões e objetos afastados das paredes. | Piso móvel e vidro com Fresnel. Usar a caixa da especificação, subtrair o centro da sonda do ponto atingido e adaptar a referência TSL a GLSL. |
| [Planar](https://threejs.org/docs/pages/Reflector.html) | Redesenha a cena por plano visível. Meia largura e altura cortam os pixels a ¼, mantendo custo de geometria. Boa paralaxe até fora da tela. | Câmera espelhada, recorte no piso, sem recursão, mip/blur pela rugosidade. Integrar ao especular PBR, pois o addon puro gera um espelho. |
| [SSR](https://threejs.org/docs/pages/SSRNode.html) | Busca por pixel com cor, profundidade e normais. Perde janelas fora da tela e falha nas bordas e transparências. | Descartar. Ainda precisaria da sonda e de passes extras. |

Evitar reflexo duplo somando planar e sonda integralmente. No vidro plano testar transparência simples com reflexo angular antes de pagar por transmissão com refração.
Validar o deslocamento e a largura dos reflexos das janelas ao andar, com duas câmeras separadas.

## 5. Cor e pós-processamento

**Começar com AgX**, exposição fixa por condição de luz e [saída sRGB](https://threejs.org/manual/pages/color-management.html).
AgX comprime altas luzes de janelas e pode dessaturar o tijolo. [Neutral](https://raw.githubusercontent.com/KhronosGroup/ToneMapping/main/PBR_Neutral/README.md)
é a alternativa se preservar melhor os tons médios. Incluir ACES Filmic no teste pelo contraste, monitorando mudanças de matiz.
As [três curvas da r188](https://raw.githubusercontent.com/mrdoob/three.js/r188/src/renderers/shaders/ShaderChunk/tonemapping_pars_fragment.glsl.js)
não reproduzem automaticamente o processamento local de um celular.

Alinhar câmera e balanço de branco, igualar a luminância de uma região fosca e comparar erro de cor em parede, tijolo e piso, além de pixels saturados nas janelas.
Conferir em fotos reservadas sem mobília nas áreas amostradas. Não aplicar a curva do Blender no EXR e de novo no navegador.
Sem SSAO inicial, pois a oclusão está no bake. Sem bloom até observar halo nas fotos. Começar com MSAA do canvas (`antialias: true`) sem compositor.
Se pesar no celular, comparar com FXAA, que suaviza também detalhes. Com compositor, usar [OutputPass](https://threejs.org/docs/pages/OutputPass.html) uma vez, antes de FXAA.

## 6. Compressão e entrega

**[glTF Transform CLI](https://gltf-transform.dev/cli)** — inspecionar GLB de origem, aplicar
[`meshopt --quantize-position 16 --quantize-texcoord 16`](https://raw.githubusercontent.com/donmccurdy/glTF-Transform/v4.5.1/packages/cli/src/cli.ts)
e inspecionar de novo. Evitar `optimize` indiscriminado. [Prune](https://raw.githubusercontent.com/donmccurdy/glTF-Transform/v4.5.1/packages/functions/src/prune.ts)
pode remover UV sem consumidor glTF. Se usado, passar `--keep-attributes`. Reprovar perda de `uv1`, IDs ou desvio visível de juntas.
Usar [GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html) com `setMeshoptDecoder` e `setKTX2Loader`. Servir transcoder e WASM da mesma r188 localmente.
Para malha simples, manter GLB puro se o ganho líquido de Meshopt com decoder for mínimo. Evitar incluir também Draco.

KTX2 ETC1S para cores tolerantes a perdas, UASTC LDR + Zstd para normais e detalhes, dados de rugosidade sem sRGB.
Usar [basisu](https://raw.githubusercontent.com/BinomialLLC/basis_universal/v2_50/basisu_tool.cpp) em série com `-ktx2 -max_threads 6`,
selecionando `-etc1s`, `-uastc` ou `-uastc_hdr_4x4` conforme o mapa. Vincular os KTX2 LDR com KHR_texture_basisu.
Evitar os padrões de [compressão em lote do CLI](https://raw.githubusercontent.com/donmccurdy/glTF-Transform/v4.5.1/packages/cli/src/transforms/toktx.ts).
O parâmetro `--jobs` controla processos e não assegura o limite de seis threads dentro do encoder.
Aplicar Brotli ou gzip em JS, WASM e GLB, cache por hash e carga progressiva. Nunca publicar originais de `reference/`.

**Meta de transferência a frio** — até 6 MiB para navegar no celular, com 1 MiB para aplicação e decoders, 0,5 para geometria,
2,5 para materiais, 1,5 para luz 1K e 0,5 para sonda. Até 12 MiB cumulativos com refinamento 2K.
Medir bytes reais na rede, tempo até o primeiro movimento e memória após transcodificação. Liberar texturas substituídas.

## 7. Visitas abertas com navegação por clique

| Referência e licença do código | O que aproveitar |
| --- | --- |
| Occult House · [index.html](https://raw.githubusercontent.com/helenn-szn/occult-house/785d2e21e56098c230bc90ccff1b2c764f8584db/index.html) · [MIT](https://raw.githubusercontent.com/helenn-szn/occult-house/785d2e21e56098c230bc90ccff1b2c764f8584db/LICENSE) | Interior em three.js. `walkToScreen`, raio contra piso e destino por toque. Ignorar jogo, interface e ativos protegidos. |
| Vesper · [catedral e controles](https://raw.githubusercontent.com/jennofrie/Vesper/7e6226a85d02f2c5610031d3c6ec21bf6624bd40/README.md) · [bundle](https://raw.githubusercontent.com/jennofrie/Vesper/7e6226a85d02f2c5610031d3c6ec21bf6624bd40/assets/index-BNaWXp55.js) · [MIT](https://raw.githubusercontent.com/jennofrie/Vesper/7e6226a85d02f2c5610031d3c6ec21bf6624bd40/LICENSE) | Clique para andar até um ponto. Referência de comportamento e teste por diferença de quadros. Código minificado, marcas e mídias à parte. |
| Virtual Room · [PanoramaViewer](https://raw.githubusercontent.com/tuananhfr/virtual-room/b23f7486b4a0eab013e5df884a9444364f9a5f39/src/components/viewer/PanoramaViewer.tsx) · [MIT](https://raw.githubusercontent.com/tuananhfr/virtual-room/b23f7486b4a0eab013e5df884a9444364f9a5f39/LICENSE) | Visita 360° entre salas por pontos clicáveis. Aproveitar distinção clique/arrasto e transição. Descartar marcadores e posições fixas. |

Para a sala, lançar raio no clique curto, aceitar apenas piso visível e limitar o percurso à região livre. Arrastar só gira a câmera.
Conferir futuramente em mouse e touch, inclusive cancelamento do movimento, bordas, colisão e ausência de sobreposições na tela.

## 8. Materiais CC0

Usar como fontes de microtextura após confronto com as fotos. Escala dos arquivos é referência de amostragem, nunca medida da sala.

| Superfície | Página e licença | Limite de uso visual |
| --- | --- | --- |
| Piso preto | [Rubber 002](https://ambientcg.com/view?id=Rubber002) · [ambientCG CC0](https://docs.ambientcg.com/license/) | Borracha de academia. Testar normal e rugosidade suaves. Não conclui se o piso real é vinílico ou borracha. |
| Tijolo pintado | [Painted Brick](https://polyhaven.com/a/painted_brick) · [Poly Haven CC0](https://polyhaven.com/license) | Descartar azul e descascados. Preferir juntas medidas e cor das fotos. Aproveitar relevo apenas se compatível. |
| Reboco | [White Plaster 02](https://polyhaven.com/a/white_plaster_02) · [Poly Haven CC0](https://polyhaven.com/license) | Normal GL e rugosidade fina. Remover manchas alheias e evitar granulação visível à distância. |

## Versões exatas a fixar e riscos

Fixar dependências sem intervalos e registrar transitivas no lockfile. Referências de navegação acima estão fixadas por commit.

| Componente | Versão e licença | Risco ou verificação |
| --- | --- | --- |
| [three](https://registry.npmjs.org/three/0.188.0) e [tipos](https://registry.npmjs.org/@types/three/0.188.0) | 0.188.0 para ambos, MIT | Testar ajuste GLSL e KTX2 a cada atualização. |
| [TypeScript](https://registry.npmjs.org/typescript/7.1.2) | 7.1.2, Apache-2.0 | Conferir compatibilidade do build e tipos. |
| Blender / Cycles | 5.3.1 x64, [GNU GPL](https://raw.githubusercontent.com/blender/blender/v5.3.1/COPYING) | CPU em seis threads. oneAPI depende de prova local. |
| [Open Image Denoise](https://raw.githubusercontent.com/RenderKit/oidn/v2.5.1/README.md) | 2.5.1, Apache-2.0 | Verificar vazamento entre ilhas. |
| [@gltf-transform/cli](https://registry.npmjs.org/@gltf-transform/cli/4.5.1) | 4.5.1, MIT | Node ≥ 20. Validar segundo UV no artefato final. |
| [Meshopt no CLI](https://registry.npmjs.org/meshoptimizer/1.2.0) / [decoder do three](https://raw.githubusercontent.com/mrdoob/three.js/r188/examples/jsm/libs/meshopt_decoder.module.js) | 1.2.0 / 1.3 da r188, MIT | Usar o decoder incluído. Conferir GLB após decodificação. |
| [Basis Universal](https://raw.githubusercontent.com/BinomialLLC/basis_universal/v2_50/basisu_tool.cpp) | v2_50, Apache-2.0 | Verificar HDR 4×4 contra EXR em BPTC, ASTC HDR e RGBA16F. |
