# Secretaria: Central de Atendimento ao Aluno, reformada

Segunda sala do repositório, em `?sala=secretaria`. É projeto, não a sala como está hoje: design 2, "Madeira e azul", com o pilar mantido.

| O quê | Onde |
| --- | --- |
| Medidas e posições | `data/office.plan.json` (metros, Y para cima, x da entrada ao fundo) |
| Modelo | `pipeline/blender/office/`: `shell` arquitetura e marcenaria, `chairs`, `gear` equipamentos e planta, `base` materiais |
| Texturas | `pipeline/textures/office.py` (CC0, ver `assets/office/credits.json`) e `office_art.py` (desenhos) |
| Tudo, do modelo ao navegador | `tools/venv-light/Scripts/python pipeline/office.py` |
| Teste | `node tests/office.mjs`: fotos dos quatro cantos, caminhada por toda a sala, tempo de quadro |

## O que é medido e o que é suposição

- Medidas estimadas de um panorama 360, com erro de poucos centímetros. Conferir em obra antes de comprar qualquer móvel.
- Tijolo, cobogó, testeira, porta, fachada de vidro, viga inclinada e teto baixo da espera existem hoje. O tijolo usa a textura fotografada na sala do evento, com a mesma fiada.
- Suposições: o pé-direito alto sobre o antigo quartinho depende do que há em cima dele e de laudo de engenheiro; as salas do outro lado do corredor
  são figurativas; a linha de LED no teto da espera não estava na imagem aprovada, entrou para a espera não ficar escura.
- As TVs mostram "Senha 000, Guichê 00": é o lugar da chamada, não uma chamada real.

## Luz

- Cycles na placa de vídeo do notebook (`pipeline/run.py --gpu`), cerca de quatro vezes mais rápido que o processador, com o mesmo resultado.
- `pipeline/encode/planes.py` limpa o ruído por superfície inteira (parede, painel ripado, fila de portas), não por pedaço do mapa. Ripa a ripa,
  cada uma guardava a sua mancha. Texel coberto por outro objeto não entra na conta, para não sujar a emenda.
- Lâmpada de linha acompanha a inclinação do teto. Na horizontal, metade ficava enterrada e estourava em pontos claros.
