# Luz no Windows x64

## Binários portáteis

ZIP em `tools/downloads` e SHA-256, na ordem de extração. Verifique com `Get-FileHash` antes de extrair.

- [Blender 5.3.1 x64](https://download.blender.org/release/Blender5.3/blender-5.3.1-windows-x64.zip) · `7545c1e6e505297e8ba63d2cd6939daeba6c90c91946a8f6b7ef741e334b8005`
- [OIDN 2.5.1 x64](https://github.com/RenderKit/oidn/releases/download/v2.5.1/oidn-2.5.1.x64.windows.zip) · `f11f91bc072a5e3a564515724cb72ab8fcfbc445c84a84c197ff9b16cc01396f`
- [Basis Universal v2_50](https://codeload.github.com/BinomialLLC/basis_universal/zip/refs/tags/v2_50) · `9e7cbd1c1662e0e45dd071069bb220a17f7d520dd4f800c7cbd30f51d34f45d7`
- `tools/basisu/bin/basisu.exe` compilado localmente · `23a6aac0d15ba11f29fc880a241d146d9e2cb1ac2e6b15498e8fc2d29af92d8a`

Blender e OIDN conferidos com os hashes oficiais. No [lançamento v2_50](https://github.com/BinomialLLC/basis_universal/releases/tag/v2_50)
não há EXE Windows. Compilei o projeto MSVC oficial (tag `9bebe16726b3a61c8c213eeee3b7cffb462ef34e`).
O hash do EXE depende do build. O arquivo de origem do Basis tem hash aferido localmente.

## Preparação única em PowerShell, na raiz

```powershell
New-Item -ItemType Directory -Force tools/blender,tools/oidn,tools/basisu
tar.exe -xf tools/downloads/blender-5.3.1-windows-x64.zip -C tools/blender --strip-components 1
tar.exe -xf tools/downloads/oidn-2.5.1.x64.windows.zip -C tools/oidn --strip-components 1
tar.exe -xf tools/downloads/basis-v2_50.zip -C tools/basisu --strip-components 1
$msbuild=(Get-ChildItem 'C:/Program Files*/Microsoft Visual Studio/18/BuildTools/MSBuild/Current/Bin/MSBuild.exe').FullName
& $msbuild tools/basisu/basisu.vcxproj /m:1 /p:Configuration=Release /p:Platform=x64 /p:CL_MPCount=2 /p:MultiProcessorCompilation=false /p:SolutionDir="$pwd\tools\basisu"
python -m venv tools/venv-light
tools/venv-light/Scripts/python.exe -m pip install --only-binary=:all: numpy==2.5.5 scipy==1.18.1 OpenEXR==3.5.5 pillow==13.0.0 psutil==7.2.2
```

Usados Python 3.14, Node 24, npm e Chrome instalados na máquina. Sem instalação global.
O verificador copia a página para `.work/luz/viewer/` e executa npm ci lá com three 0.188.0 e playwright-core 1.66.1.

## Reprodução

```powershell
tools/venv-light/Scripts/python.exe pipeline/run.py --profile draft --verify
```

Gera a caixa sintética 4 × 6 × 3 m e a entrega em `.work/luz/delivery/`. A caixa não representa medidas da sala real.
O teste usa WebGL2 e fecha o servidor de loopback e o Chrome. Veja `timing.json`, `metrics.json`, `high.png`, `low.png` e `atlas.png`
na pasta de trabalho. Imagens da esquerda para a direita mostram Cycles e three.js, ou atlas bruto e filtrado.
`--profile final --blend caminho.blend --probe caixa.json --work .work/luz/real` usa 2048/1024, 128 amostras e sonda 1024×512.
A entrada JSON contém `center`, `boxMin` e `boxMax` em coordenadas glTF, em metros, extraídas da especificação.
Malhas estáticas renderizáveis com UV de material primeiro, materiais com nós e propriedade de objeto `lightmap` com o ID do atlas.
`--size` e `--samples` substituem o perfil. `--verify` é exclusivo da caixa sintética.
Aguarda 1,2 GiB livres antes de cada processo pesado. Cycles CPU, seis threads. Um atlas por vez.

## Método

Bake DIFFUSE, DIRECT + INDIRECT sem COLOR, EXR RGB half ZIP linear e máscara alfa separada.
Packing AABB com margem de 4 px por lado em 512 e 16 em 2048. RTLightmap HDR por componente da máscara,
borda refletida e dilatação por vizinho válido mais próximo. Cada bloco 2×2 vota na ilha dominante e só amostra essa ilha.
Em mips muito pequenos, ilhas menores desaparecem e a filtragem da GPU ainda pode cruzar limites.
DDS RGBA16F leva os mips ao Basis em UASTC HDR 4×4 + Zstd. GLB puro, extras e dois UVs conferidos também no navegador.
A sonda equiretangular é decodificada à parte, sem iluminar a comparação. Tecido com emissivo equivalente ao céu uniforme no GLB.

## Prova linear na Intel Graphics

Mesmo GLB com câmera 640×400. Cycles 64 amostras, Combined − (Glossy Direct + Glossy Indirect) × Glossy Color.
No Chrome, BC6H unsigned, `channel=1`, `flipY=false`, `LinearSRGBColorSpace`, sem tone mapping nem luz adicional.
Leitura RGBA32F antes da saída sRGB. Médias de Y Rec.709 em retângulos interiores fixos de `compare.py`.
A textura contém E/π. Usar `lightMapIntensity = Math.PI` para todos os materiais e exposição 1.

| Região | Cycles | 512 | Δ | 256 | Δ |
|---|---:|---:|---:|---:|---:|
| Placa 18% | 0,18484 | 0,18433 | −0,28% | 0,18427 | −0,31% |
| Laranja | 0,26352 | 0,26165 | −0,71% | 0,26173 | −0,68% |
| Branca | 0,92775 | 0,93580 | +0,87% | 0,93564 | +0,85% |
| Piso | 0,07516 | 0,07594 | +1,03% | 0,07594 | +1,03% |
| Teto | 1,12069 | 1,12429 | +0,32% | 1,12637 | +0,51% |

Trocar o piso da referência por um difuso puro deu −12,7% por perder a atenuação de Fresnel. Mantive o BRDF original.
No atlas, repetir bordas ruidosas gerou manchas. Refletir os limites corrigiu as mais fortes. Resta faixa tênue sob a janela.
Sem vazamento ou costura forte visível nessa vista. Há ruído no Cycles bruto. PNG recorta realces, a medição usa HDR.
O recorte central 192×200, 32 amostras, deu Y 0,243099 na CPU e 0,243104 em oneAPI (diferença 0,0023%).
`reference.py --crop --device CPU` ou `ONEAPI`, com `--samples 32 --out .work/luz` no test.blend.
Render CPU 6,11 s e GPU 66,63/4,95 s. Total com inicialização 8,70 s e 70,23/8,67 s. Mantida CPU.

## Custo medido em draft, execução limpa em `.work/luz/repro`

Tempo e maior pico de memória residente por processo, amostrado via psutil (sem somar subprocessos).
- Cena 1,43 s / 177 MiB, bake 31,70 s / 245 MiB, GLB 3,27 s / 179 MiB, sonda 4,57 s / 268 MiB.
- Codificação 6,72 s / 73 MiB, incluindo OIDN 3,06 s / 54 MiB. KTX2 512, 256 e sonda com 253562, 65162 e 27200 bytes.
- npm 9 s / 142 MiB, referência 84,26 s / 215 MiB, Chrome 20,74 s / 198 MiB e análise 4,03 s / 86 MiB.
  Total das etapas 165,72 s. A entrega sem prova levou 47,69 s.
- Três bakes puros de 512², 206775 texels válidos e 32 amostras levaram 29,78–31,75 s.
  Para quatro atlas de 2048² a 128 amostras, multiplicar por 4 × 16 × 4 resulta em 2,12–2,26 h só de bake.
  É uma projeção com ocupação e materiais equivalentes. Faltam cena real, custo real em 2K, ASTC HDR e fallback RGBA16F.

# Entrega web

```powershell
node pipeline/encode/model.mjs .work/luz/v2/room.glb public/assets/room/room.glb
```

Copie antes os mapas e o `manifest.json` da luz para a pasta de destino: o script acrescenta `bytes` (total da barra de carregamento) e
`nav`, se houver `nav.json`. Texturas codificadas ficam em `.work/ktx` por conteúdo, e a segunda execução só codifica o que mudou.

## Texturas

Teto de 3000 texels por metro para cor e 1500 para dados: a 0,35 m da parede a tela mostra cerca de 2700 pixels por metro. A rua fica
em 90. Com a luz pré-calculada, normal e rugosidade só ficam onde o reflexo tem forma (tijolo, piso, atlas de objetos). Nas demais a
rugosidade vira a média. UASTC em normais, recortes, letras e na rua, ETC1S q255 no resto. As duas viram BC7 no computador, 1 byte por texel.

| Textura | Tamanho | texel/m | KTX2 |
|---|---|---:|---:|
| tijolo, cor | 4096×1660 | 592 | 823 KiB |
| tijolo, normal | 2048×832 | 296 | 1112 KiB |
| piso, cor | 2048×4456 | 296 | 818 KiB |
| parede branca, cor | 4096×864 | 272 | 126 KiB |
| forro, cor | 1536×3344 | 222 | 169 KiB |
| corredor, parede | 2112×1584 | 409 | 382 KiB |
| telas | 492×492 | 3000 | 190 e 206 KiB |

Sala: 11,54 MiB sem o código (modelo 9,08, luz e sonda 2,46) e 72,5 MiB de memória de vídeo em texturas do modelo. A resolução de origem
limita piso, parede e forro: mais perto que isso só com textura nova.

## Campos opcionais do manifesto

- `exposure`: número é a base da adaptação (0,6 a 1,7 vezes). Par `[min, max]` são os limites absolutos.
- `nav`: arquivo com a forma de `nav` em `data/room.spec.json`.
- `screens`: `{id: arquivo}` para malhas com `userData.screen`. O material precisa de imagem emissiva. Tocam no máximo dois.
- `userData.reflect = false` tira a malha do reflexo do piso.

## Medição de quadros

`node tests/bench.mjs [url]` mostra o custo de cada parte com temporizador da GPU. `node tests/walk.mjs [url]` mostra o ritmo andando em
1920×1080, e `--empty` repete com a cena vazia: se os dois forem iguais, quem limita é a máquina. Meça sem Blender aberto.
`DIST=<pasta>` faz `tests/browser.mjs` e `tests/event.mjs` usarem outra compilação.
