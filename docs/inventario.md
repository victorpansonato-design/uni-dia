# Sala Certifica / Metodologias Ativas

Levantamento visual para a etapa 1. Revisei p01–p40 nos JPEGs de 960 × 1280 e quadros distribuídos pelos 49 s de vídeo. O inventário em [JSON](../data/inventory.json) contém 69 registros. Recortes de conferência ficam em `.work/perito/`, com o número da foto ou o segundo do vídeo no nome.

**Leitura dos cortes.** Y cresce para cima. A origem fica no piso junto à porta. Caminhar para o tijolo diminui Z. Atravessar da parede branca às janelas diminui X. W é a largura, L o comprimento e H a altura do plano alto. Os esquemas preservam a ordem, sem escala.

**Escala provisória.** As dimensões em `estimatedSizeM` são hipóteses visuais em metros. Usei como referências aproximadas uma placa tátil de 0,25 m em p01, um espelho de 0,12 m em p33 e uma luminária de 1,20 m. Nenhuma delas foi medida. A largura da lousa equivale a cerca de quatro vezes sua altura em p23. A altura das tomadas equivale a cerca de três espelhos em p33. Prevalecem as medidas de `data/room.spec.json` na modelagem.

A versão de `room.spec.json` disponível durante a revisão era provisória, destinada à navegação. Os volumes de colisão da lixeira e da prateleira não comprovam suas dimensões físicas.

**Amostras.** Cada `colorSrgb` vem de um pixel do JPEG original, decodificado pelo OpenCV e lido em RGB de 0 a 255. Coordenadas [coluna, linha] a partir de [0, 0] no canto superior esquerdo. Luz, fundo, exposição e reflexos estão incluídos. Evitar usar diretamente como albedo. `null` indica contagem ou medida sem base visual suficiente. A primeira foto em `photos` serve à amostra, as seguintes à conferência.

## Entrada · z = 0

```text
x=0     | bandeira + placa | bandeira com 2 juntas | bandeira provável | −W
        | porta de correr →| 3 panos + logo        | vidros fixos      |
dentro  | abertura livre   | rolô 1  /  rolô 2     | rolô 3 / rolô 4   |
fora    | amarelo — azul em direção ao corredor — amarelo              |
```

- p01–02, p25–27, p30–31 e p38 mostram perfis brancos, trilho superior e uma folha recolhida para −X. O sentido é inferido. Na borda livre fica uma fechadura branca compacta, com cilindro preto entre dois círculos. Puxador separado sem confirmação.
- A placa traz “CERTIFICA” e, abaixo, “METODOLOGIAS ATIVAS”. O recorte “UNIANCHIETA” é legível do corredor. Duas faixas azuis passam também pela porta. A sobreposição escurece parte do azul.
- O primeiro par de cortinas é mais opaco. p01 mostra uma dobra diagonal e a barra do pano junto à porta elevada em relação à vizinha. No outro par, veículos e guarda-corpo transparecem em p30 e p37.
- Pelo vão, ver p31, p35 e p38. Há duas faixas de alerta amarelas, guia azul estriada, piso cinza, tijolo vermelho, grade de vidros alta e pictograma verde de saída com seta à direita para quem sai. As luzes além da bandeira pertencem ao corredor.

## Parede branca · x = 0

```text
z=0  som ─── split 1 ─────────────────────────────── split 2 ────── som  −L
     tubo + aviso       [ chapa A ][ chapa B ]                     caixa
     teclas                                   prateleira + cabos    régua
     T1 T2 T3 T4          T5  T6  T7  T8  T9      T10 T11 T12      T13
        lixeira ───────────────── rodapé preto ──────────────────────────
```

- p23 e p28 mostram **duas chapas e 12 botões**. Em cada chapa há três acima e três abaixo, perto dos cantos e no meio. Na emenda ficam dois botões lado a lado em cada nível. As outras linhas claras são reflexos móveis de janelas e lâmpadas, como se vê em p30, p33 e p34.
- Há dois splits brancos fora do comprimento da lousa. Marca do primeiro ilegível. No segundo, p29 sugere “Elgin”, com selo preto e amarelo na frente. Ambos têm etiqueta lateral colorida, texto ilegível.
- **13 espelhos baixos prováveis**, a cerca de 0,35 m do piso. p27 e o vídeo a 6,6–9,5 s localizam o primeiro grupo. p22 mostra a sequência da prateleira em direção à porta. p30, p34 e p35 permitem alinhar a emenda, a ponta do vidro e a lixeira. p29 e p32 mostram três após a prateleira. p16 e p19 mostram o último sob a régua. Os recortes p22-planes e p30-planes retificam apenas a perspectiva para essa conferência.
- O padrão em p33 é de quatro tomadas de três furos, 2 × 2. O último espelho aparece de perfil. Há ainda uma conexão alta ao lado da prateleira. Junto à porta ficam duas teclas em caixas metálicas e um tubo que faz curva preta perto do teto. A placa prateada diz “ATENÇÃO”, restante ilegível.
- A prateleira branca fica junto à ponta da lousa voltada ao tijolo. Da porta ao fundo vêm estojo ou apagador azul, marcador vermelho, três controles brancos e notebook fechado. Microfone preto atrás, grade prateada para o tijolo e tampa laranja para a porta. Cabos em laço, fonte no chão e plugue sob o tampo. Ver p13, p22, p29 e p32.
- No fundo, caixa branca ventilada, aparelho preto com hastes, controle preto de anel claro, peça circular atrás e régua vertical abaixo. A função de roteador é incerta em p16, p19 e no vídeo a 31,89 s. Manter riscos e manchas na faixa inferior da parede, sobretudo sob o vidro.

## Tijolo · z = −L

```text
x=0   faixa oliva contínua por trás do pilar                         −W
      trecho curto (~7 módulos) | pilar + aviso | trecho longo → vidro
```

Cerca de **22 fiadas** até a base, com incerteza de uma. Em p16, conte de cima para baixo no trecho curto, seguindo as últimas juntas pelos intervalos visíveis. p15, p17, p19, p24 e o vídeo a 31,89 s conferem a paginação. Tijolos 2:1 amarrados a meio módulo. Argamassa cinza quente de aproximadamente 1/10 do passo vertical. Entre peças alaranjadas há estrias verticais, diferenças de queima e pontinhos escuros. O brilho atravessa várias faces e para nas juntas.

Pilar oliva saliente com eixo a cerca de 30% de W a partir de x=0. A placa clara junto à sétima fiada a partir de cima repete “ATENÇÃO”, restante ilegível. Faixa superior com altura próxima à de uma fiada. Há uma linha escura no pé, parcialmente oculta.

## Janelas · x = −W

```text
z=0  [ J1    |       ] P1 [ J2       |    |    ] P2 [ J3       |     ] −L
       logo invertido          só faixas        tubo    logo invertido
```

- **Três vãos, dois pilares intermediários, sete telas prováveis.** Contar fendas que começam no tubo superior e deixam o azul saturado aparecer. As outras linhas verticais passam por presilhas ou botões do vidro. Comparar p04/p26, p08/p11/p39 e p18/p36.
- Malha fina translúcida até quase o piso, correntes de bolinhas, barras inferiores e travessa clara do vidro no alto. Juntas finas sem montante grosso entre folhas. Quatro alinhamentos de presilhas em p36 sugerem cinco panos em J3. Não extrapolar a divisão para os outros dois vãos sem confirmação.
- J1 dá para estacionamento, gramado, escada, arcadas, palmeiras e prédio de faixas alaranjadas. J2 vê a estrutura de cobertura, apoios inclinados e vegetação. J3 vê passagem coberta, volumes vermelhos e brancos, recipiente azul e amarelo e uma faixa de sol no piso. Textos externos ilegíveis. Conferir p11, p36–39 e vídeo a 39,8–42,1 s.

## Teto · y = H e rebaixo do fundo

```text
0 → −L   C1    C2    C3    C4    C5    C6    C7   ↓ C8       C9
corpos    2     3     3     3     3     3     3      3        3
estado    +     +     +     +     +     −     −      −        −
junto    som          PJ1         disco             PJ2      som
         grade              grade
```

Nove calhas brancas perfuradas paralelas a X. C1 e C9 têm uma caixa preta em cada extremidade, quatro ao todo. Os dois projetores em gaiolas brancas pendem na metade próxima às janelas e miram +X. C8 desce em tirantes na borda do único rebaixo interno inequívoco. O plano baixo continua até o tijolo. Comparar p05, p12, p21–22, p24, p28, p36–40.

Estimativa de **26 luminárias duplas, 14 acesas e 12 apagadas**. A primeira calha tem duas identificáveis nos recortes p25-front-row e p38-front-row. Não aparece uma terceira sobre a porta. Há também duas peças ovais gradeadas e um disco branco. Funções ilegíveis. Juntas de painéis, pequenos furos, emendas e cabos aparentes estão detalhados no JSON.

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

Cinza-chumbo acetinado com reflexo largo, aspecto de cimento revestido. Panos grandes com juntas retas discretas, desgaste nos encontros, marcas circulares e riscos finos. A mancha maior tem miolo cinza-bege, borda irregular clara e pequenas ilhas de película escura. p11, p12, p25 e p30 permitem comparar fragmentos. Evitar duplicar a perda de revestimento em cada ponto de vista. Em p13 e p32, uma pequena marca retangular escura acompanha o risco sinuoso. Ver também p06, p24, p28 e p33–35.

**Luz.** Branco neutro a frio na entrada até C5. Luz natural difusa em J1–J3, frestas verticais e filetes no piso. J2 recebe sombra da cobertura. No fundo há uma mancha de brilho no tijolo perto do pilar, rebatimento quente no teto e sombra no canto da caixa. A exposição clareia o fundo em p12–16 em relação a p06 e p28 sem que C6–C9 se acendam. Temperatura em kelvin indeterminada.

## Cinco dúvidas que afetam a modelagem

1. A escala absoluta, as alturas das calhas e a última fiada dependem de medição e da base parcialmente oculta.
2. A lixeira e a régua limitam a conferência dos 13 espelhos e da quantidade de tomadas individuais.
3. A calha sobre a porta parece ter apenas dois corpos. As funções do disco e das duas grades permanecem incertas.
4. Os rolôs escondem juntas de vidro, ferragens e parte da fachada. Abertura e pega da porta são inferidas com a folha parada.
5. A área descascada aparece em fragmentos e pode compreender mais de uma mancha próxima.
