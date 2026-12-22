# Equipe

A sessão principal do Claude orquestra. Cada papel abaixo é um chat aberto pelo Orca com uma especificação própria, dividido em
partes iguais entre Codex (`gpt-6.3-astra`, esforço `high`) e Claude Code (Opus 5.6 nas frentes longas, Sonnet 5.6 nas rápidas). Um papel é uma responsabilidade com dono e critério de aceite, não uma persona.

| Papel | Responde por | Entrega | Aceite |
| --- | --- | --- | --- |
| **Curador de ferramentas** | escolher e auditar skills, bibliotecas e referências | `docs/pesquisa/` | fonte primária, versão, licença e veredito por item |
| **Agrimensor** | câmeras e medidas reais a partir das fotos | `data/cameras.json`, `data/measurements.json` | erro de reprojeção e escala conferida por 2 objetos independentes |
| **Perito visual** | o que existe na sala, onde, quantos e de que cor | `data/inventory.json` | cada item cita as fotos em que aparece |
| **Modelador** | geometria paramétrica no Blender | `pipeline/blender/` | arestas do modelo caem sobre as arestas das fotos |
| **Materiais** | texturas PBR e elementos gráficos | `pipeline/textures/` | cor e escala comparadas à foto |
| **Iluminação** | bake de luz global por path tracing | lightmaps em `public/assets/` | sem ruído, costura ou vazamento de luz |
| **Tempo real** | aplicação three.js, navegação e desempenho | `src/` | fluido na GPU integrada, sem interface na tela |
| **Auditor** | tentar reprovar o resultado | relatório de divergências | não participou da construção do que avalia e é do outro fornecedor |

## Ciclo

1. O orquestrador escreve o contrato: arquivos, formatos e critério de aceite.
2. Os agentes executam em paralelo, sem arquivos em comum.
3. O Auditor compara render e foto e lista as divergências por gravidade.
4. O orquestrador decide o que volta para correção e aceita ou recusa.
