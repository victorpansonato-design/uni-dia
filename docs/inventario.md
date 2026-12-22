# Sala Certifica / Metodologias Ativas

Levantamento visual para a etapa 1. A primeira passada usou os JPEGs de 960 × 1280 e quadros dos 49 s de vídeo. A segunda abriu p01–p40 em 1500 × 2000 (`reference/photos-hd/`), com recortes ampliados e vistas retificadas pelas câmeras de `data/cameras.json`. O inventário em [JSON](../data/inventory.json) contém 77 registros. Recortes de conferência ficam em `.work/perito/`.

Posições em x, y e z citadas aqui seguem o sistema de `AGENTS.md` e têm cerca de ±0,15 m.

**Leitura dos cortes.** Y cresce para cima. A origem fica no piso junto à porta. Caminhar para o tijolo diminui Z. Atravessar da parede branca às janelas diminui X. W é a largura, L o comprimento e H a altura do plano alto. Os esquemas preservam a ordem, sem escala.

**Escala provisória.** As dimensões em `estimatedSizeM` são estimativas em metros, sem trena. Onde a segunda passada encontrou valor medido em `data/measurements.json` (porta, lousa, prateleira, splits, tomadas, teclas, tijolo, pilares, degrau, projetores), o inventário foi alinhado a ele. **A escala mudou durante a segunda passada** (fator 1,0766, `scale` em `measurements.json`): as medidas e posições dessa passada já estão convertidas; as estimativas antigas que não foram revistas continuam na escala anterior, cerca de 8% menores. Na modelagem prevalecem `data/room.spec.json` e `data/measurements.json`.

**Amostras.** Cada `colorSrgb` vem de um pixel do JPEG original, decodificado pelo OpenCV e lido em RGB de 0 a 255. Coordenadas [coluna, linha] no JPEG de 960 × 1280 (`reference/photos/`), a partir de [0, 0] no canto superior esquerdo. Luz, fundo, exposição e reflexos estão incluídos. Evitar usar diretamente como albedo. `null` indica contagem ou medida sem base visual suficiente. A primeira foto em `photos` serve à amostra, as seguintes à conferência.

## Entrada · z = 0

```text
x=0     | bandeira + placa | bandeira com 2 juntas | bandeira provável | −W
        | porta de correr →| 3 panos + logo        | vidros fixos      |
dentro  | abertura livre   | rolô 1  /  rolô 2     | rolô 3 / rolô 4   |
fora    | amarelo — azul em direção ao corredor — amarelo              |
```

- p01–02, p25–27, p30–31 e p38 mostram perfis brancos, trilho superior e uma folha recolhida para −X. O sentido é inferido. Na borda livre fica uma fechadura branca compacta, com cilindro preto entre dois círculos, em x ≈ −0,93 e y ≈ 1,02 m. Do corredor (p31, p35) ela lembra uma tomada, mas os raios de quatro fotos caem no plano da porta: **não há tomada na parede do corredor nesse ponto**. Puxador separado sem confirmação.
- A placa traz “CERTIFICA” e, abaixo, “METODOLOGIAS ATIVAS”. O recorte “UNIANCHIETA” é legível do corredor. Duas faixas azuis passam também pela porta. A sobreposição escurece parte do azul.
- O primeiro par de cortinas é mais opaco. p01 mostra uma dobra diagonal e a barra do pano junto à porta elevada em relação à vizinha. No outro par, veículos e guarda-corpo transparecem em p30 e p37.
- Pelo vão, ver p31, p35 e p38. Há duas faixas de alerta amarelas, guia azul estriada, piso cinza, tijolo vermelho, grade de vidros alta e pictograma verde de saída com seta à direita para quem sai. As luzes além da bandeira pertencem ao corredor.

## Parede branca · x = 0

```text
z=0  som ─── split LG ────────────────────────────── split ELGIN ── som  −L
     tubo + aviso       [ chapa A ][ chapa B ]                     caixa
     teclas                                   prateleira + placa    filtro de linha
     T1 T2 T3 T4          T5  T6  T7  T8  T9      T10 T11 T12      T13
        lixeira ───────────────── rodapé preto ──────────────── 3 furos no piso
```

- **Duas chapas e 12 botões**, confirmados em p23: três em cima e três embaixo por chapa, com dois lado a lado na emenda. As outras linhas claras são reflexos.
- Split da frente **LG** (logotipo pequeno na frente e redondo na etiqueta lateral). Split do fundo **ELGIN**, legível em p29, com selo preto e amarelo. Modelos ilegíveis.
- **13 espelhos baixos**, 2 × 2 (quatro tomadas de três furos), centro a y ≈ 0,45 m, em z ≈ −1,00; −2,0; −3,1; −4,1; −5,45; −6,5; −7,46; −8,58; −9,78; −10,80; −11,97; −13,11; −14,23.
- Junto à porta, duas caixas galvanizadas com uma tecla cada (y ≈ 1,47 m) e eletroduto que termina em curva preta no teto.
- Os dois avisos dizem “ATENÇÃO / Não se alimente nesse local.”. As duas linhas menores são ilegíveis. A assinatura do grafismo parece começar por “HUB” (incerto).
- Na prateleira: apagador azul com etiqueta “LAB ADM 01”, marcador vermelho, três controles brancos, microfone preto e notebook “ThinkPad”. Acima do tampo há uma **placa creme com um cabo preto** (`shelf-wall-port`, z ≈ −10,29; y ≈ 1,00), provável tomada de rede ou de sinal.
- Na caixa branca do fundo: grade oblonga na frente, ranhuras laterais, aparelho preto com **duas antenas** (suposição: receptor do microfone), controle preto com anel branco e, abaixo, filtro de linha vertical com adaptadores e luz vermelha.
- Manter riscos e manchas na faixa inferior da parede, sobretudo sob o vidro.

## Tijolo · z = −L

```text
x=0   faixa oliva contínua por trás do pilar                         −W
      trecho curto (~7 módulos) | pilar + aviso | trecho longo → vidro
```

Cerca de **22 fiadas** até a base, com incerteza de uma. O passo vertical é 0,126 m e o módulo horizontal 0,256 m. A altura livre até a viga (≈ 2,83 m) dá 22,5 passos: modelar de cima para baixo e cortar a última fiada no piso. Em p16, conte de cima para baixo no trecho curto, seguindo as últimas juntas pelos intervalos visíveis. p15, p17, p19, p24 e o vídeo a 31,89 s conferem a paginação. Tijolos 2:1 amarrados a meio módulo. Argamassa cinza quente de aproximadamente 1/10 do passo vertical. Entre peças alaranjadas há estrias verticais, diferenças de queima e pontinhos escuros. O brilho atravessa várias faces e para nas juntas.

Pilar oliva saliente de 0,43 m, com eixo em x ≈ −1,98. A placa clara junto à sétima fiada a partir de cima repete o aviso da entrada. Faixa superior com altura próxima à de uma fiada. Há uma linha escura no pé, parcialmente oculta.

## Janelas · x = −W

```text
z=0  [ J1  |          ] P1 [ J2          |     |    ] P2 [ J3          |     ] −L
         −2,0                        −7,5  −8,7                    −13,0
       logo invertido          só faixas, puxador      módulos   logo invertido
```

- **Três vãos, dois pilares (z ≈ −5,0 e −10,08), sete telas:** 2 + 3 + 2, confirmadas em vistas retificadas. As fendas estão nas posições do esquema.
- Malha fina translúcida até quase o piso, correntes de bolinhas claras em laço, barras inferiores e travessa clara do vidro no alto. Juntas finas sem montante grosso. No alto de J3, quatro peças cilíndricas claras, uma por junta (p36).
- Em J2 há um puxador claro perto de P2 (z ≈ −9,8; y ≈ 1,1) e um fecho na fenda das telas (z ≈ −7,60; y ≈ 0,90). Suposição: indicam folhas que abrem (`window-hardware`).
- Na face de P2 junto a J2, um eletroduto metálico desce da faixa superior e termina em **três módulos escuros** pequenos (y ≈ 1,53). Função não identificada.
- Logos azuis invertidos em J1 (z ≈ −2,3 a −3,3) e J3 (z ≈ −11,8 a −13,2). J2 só tem as faixas.
- J1 dá para estacionamento, gramado, escada, arcadas, palmeiras e prédio de faixas alaranjadas. J2 vê a estrutura de cobertura, apoios inclinados e vegetação. J3 vê passagem coberta, volumes vermelhos e brancos, recipiente azul e amarelo e uma faixa de sol no piso. Textos externos ilegíveis. Conferir p11, p36–39 e vídeo a 39,8–42,1 s.

## Teto · y = H e rebaixo do fundo

```text
0 → −L   C1    C2    C3    C4    C5    C6    C7   ↓ C8       C9
corpos    2     3     3     3     3     3     3      3        3
estado    +     +     +     +     +     −     −      −        −
junto    som          PJ1         disco             PJ2      som
         grade              grade
```

Nove linhas paralelas a X. Todas são perfis brancos perfurados na lateral, inclusive C1 (furos visíveis na p02 e na p26). C1 leva duas luminárias, a grade oval e uma caixinha, e segue até as caixas de som. C1 e C9 têm uma caixa preta em cada extremidade, quatro ao todo. Os dois projetores **EPSON**, em gaiolas brancas, pendem na metade próxima às janelas e miram +X. Comparar p05, p12, p21–22, p24, p27–28, p36–40.

**26 luminárias duplas, 14 acesas e 12 apagadas.** C1 tem duas (x ≈ −6,4 a −5,2 e −3,6 a −2,2), sem terceira sobre a porta. C2–C9 têm três cada, em x −6,5 a −5,22, −4,1 a −2,8 e −1,7 a −0,4. Cada uma mede cerca de 1,56 m com as ponteiras curvas, com 1,16 m de tubo aparente.

Itens do teto acrescentados ou detalhados na segunda passada:

- `ceiling-duct`: canaleta fechada branca em x ≈ −5,4, da C6 até a face do rebaixo (p14, p36, p39).
- `tray-wall-run`: cantoneira perfurada junto à parede branca, de C6 a C7 (p40).
- `tray-hangers`: C8 pende de três tirantes finos (x ≈ −6,4; −4,2; −2,2) e uma mão francesa à parede.
- `ceiling-guards`: duas arandelas com grade de arame (C1 e C4, x ≈ −4,7). Função não comprovada.
- `ceiling-disc`: disco na linha C5 (x ≈ −2,4). Suposição: ponto de acesso Wi-Fi.
- `ceiling-cover`: marca circular no teto baixo, canto do tijolo (só p16).
- Juntas do forro paralelas a X em passo de cerca de 1,00 m (z ≈ −1,0; −1,9; −3,1; −5,1; −6,0; −8,0; −9,0). Suposição: as que faltam ficam atrás das calhas.
- Cabos pretos soltos sobre as janelas, nos projetores, em C4 e no canto C6/C7.

### Estado observado por foto

Números indicam fileiras C, incluindo trechos parciais. A identificação nas vistas distantes usa a sequência das vistas opostas. Traço significa sem observação direta classificável. Nenhuma mudança de estado foi identificada. A tabela exclui reflexos e luzes do corredor.

| Foto | Acesas | Apagadas | Limite ou referência |
|---|---|---|---|
| p01 | 3–5 | 6–9 | verga e reflexos, fundo comprimido |
| p02 | 3–5 | 6–9 | fio em V em C4 |
| p03 | 1–5 | 6–9 | vista oblíqua, fundo pequeno |
| p04 | 1–3 | — | C3 parcial |
| p05 | 2–5 | 6–9 | C2 cortada no alto |
| p06 | 4–5 | 6–9 | C4 cortada |
| p07 | 4–5 | 6–9 | C4 cortada |
| p08 | 3–5 | 6–9 | C3 e C9 parciais |
| p09 | 4–5 | 6–9 | C4 parcial |
| p10 | 5 | 6–9 | disco em C5 |
| p11 | 5 | 6–8 | C8 parcial |
| p12 | — | 6–9 | C6 parcial |
| p13 | — | 8–9 | lado branco |
| p14 | — | 6–9 | lado janelas |
| p15 | — | 9 | fileira junto ao tijolo |
| p16 | — | 9 | extremidade x=0 |
| p17 | — | 9 | extremidade x=−W |
| p18 | — | 6–9 | C6 parcial |
| p19 | — | — | sem corpo visível |
| p20 | 2–5 | 6–9 | entrada parcialmente cortada |
| p21 | 1–5 | 6–8 | C8 corta a vista superior |
| p22 | 1–5 | 6–8 | três linhas escuras antes do disco |
| p23 | 3–5 | 6–8 | ponta de perfil adicional na borda direita |
| p24 | — | 7–9 | C7 no alto |
| p25 | 1–4 | — | C4 com grade |
| p26 | 1–4 | — | C4 na borda |
| p27 | 1–4 | — | C4 parcial |
| p28 | 3–5 | 6–9 | C3 no alto |
| p29 | — | 7–9 | pedaço de C7 no alto |
| p30 | 1–5 | — | C5 com disco |
| p31 | 1–5 | — | C1 parcial |
| p32 | — | — | sem corpo visível |
| p33 | — | — | reflexos sem identificação |
| p34 | — | — | apenas reflexos claros na lousa |
| p35 | 1–2 | — | C1 e C2 parciais |
| p36 | — | 7–9 | C7 e C9 nas bordas |
| p37 | 1–4 | — | C4 cortada, trecho luminoso no alto |
| p38 | 1–4 | — | C1 acima dos rolôs |
| p39 | 4–5 | 6–9 | C9 na borda do fundo |
| p40 | 5 | 6–9 | C5 no alto |

## Piso · y = 0

```text
0 → −L    faixa de acesso → risco reto → junta → risco sinuoso + fonte
centro    lascas esparsas → área descascada diante de J2 → fundo escuro
−W        raspado estreito junto a J1 → lascas junto aos pilares
```

Cinza-chumbo acetinado com reflexo largo, aspecto de cimento revestido. Panos grandes com juntas retas discretas, desgaste nos encontros, marcas circulares e riscos finos.

- Uma área descascada principal em x ≈ −2,2; z ≈ −7,3 (p11, p12 e p30 caem no mesmo ponto), com miolo cinza-bege, borda clara e ilhas de película. Lasca separada perto das janelas (x ≈ −6,1; z ≈ −6,9).
- Faixa larga de trinca remendada da parede até x ≈ −1,1 em z ≈ −7,0.
- Junta transversal em z ≈ −10,04 e trinca fina sinuosa de z ≈ −10,0 a −11,47, perto da parede branca.
- `floor-tape`: retângulo escuro de fita em x ≈ −0,78; z ≈ −10,42, com marca mais fraca ao lado.
- `floor-holes`: três furos pequenos com aro claro junto ao rodapé, z ≈ −8,3 (p33).
- Risco reto claro de 0,4 m em x ≈ −0,36; z ≈ −6,0 a −6,5.

**Luz.** Branco neutro a frio na entrada até C5. Luz natural difusa em J1–J3, frestas verticais e filetes no piso. J2 recebe sombra da cobertura. No fundo há uma mancha de brilho no tijolo perto do pilar, rebatimento quente no teto e sombra no canto da caixa. A exposição clareia o fundo em p12–16 em relação a p06 e p28 sem que C6–C9 se acendam. Temperatura em kelvin indeterminada.

## Dúvidas que ainda afetam a modelagem

1. A escala absoluta depende de trena. A última fiada e o rodapé do tijolo ficam parcialmente ocultos.
2. Só os espelhos próximos mostram o 2 × 2; nos distantes é presumido. T2 está parcialmente atrás da lixeira e T13 aparece de perfil.
3. Funções não comprovadas: arandelas gradeadas, disco do teto, três módulos do pilar P2, placa acima da prateleira, aparelho com antenas e o objeto atrás dele.
4. Os rolôs escondem juntas de vidro, o tipo de abertura das folhas e o número total de ferragens.
5. Textos ilegíveis: linhas menores dos avisos, modelos dos splits e projetores, inscrições externas.
6. A tabela de estado por foto é da primeira passada e não foi refeita.
