# Skills e agentes para a sala vazia

**Veredito em 22/12/2026 — adotar cinco guias sob demanda para os executores Codex.** Começaria por [blender-pbr-materials][s3] e [blender-texture-baking][s4] para separar cor, relevo e luz. Usaria [blender-export-pipelines][s5] para conferir a posição após reimportar o GLB. Só depois de medir com [threejs-performance][s0] aplicaria [threejs-asset-pipeline][s1] a uma cópia.

Manteria o [Auditor independente e os papéis atuais](../equipe/README.md). Nenhum pacote avaliado resolve sozinho a [comparação com a foto na mesma câmera e a navegação no piso](../../AGENTS.md). A seleção é documental. Não instalei nada, não executei código externo e não medi ganho na sala.

### Instalação proposta no projeto

Bloco único de [PowerShell][ms] na raiz. Instala os cinco `SKILL.md` originais, as licenças e apenas as referências pertinentes à sala, sem executáveis. Usa [`.agents/skills` e ativação explícita no Codex][oskill]. O orquestrador Claude recebe os critérios pelo contrato, sem instalação própria.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $three = 'cloudai-x/threejs-skills/208aaaf983468db1eb9d110ad3cb53afbd0039eb'
    $blend = 'el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14'
    $guides = [ordered]@{
        'blender-pbr-materials' = @('pbr-values.md','surface-detail.md','trims-tiling-painting.md')
        'blender-texture-baking' = @()
        'blender-export-pipelines' = @('godot-web.md','verify-delivery.md')
        'threejs-performance' = @()
        'threejs-asset-pipeline' = @()
    }
    foreach ($name in $guides.Keys) {
        if (Test-Path -LiteralPath ".agents/skills/$name") { throw "Existing skill $name" }
    }
    foreach ($name in $guides.Keys) {
        $source = if ($name.StartsWith('threejs-')) { $three } else { $blend }
        $url = "https://raw.githubusercontent.com/$source"
        $dir = ".agents/skills/$name"
        New-Item -ItemType Directory -Force -Path "$dir/agents","$dir/references" | Out-Null
        Set-Content -Encoding ascii -Path "$dir/agents/openai.yaml" -Value 'policy:','  allow_implicit_invocation: false'
        Invoke-WebRequest -UseBasicParsing -Uri "$url/LICENSE" -OutFile "$dir/LICENSE"
        foreach ($file in $guides[$name]) {
            Invoke-WebRequest -UseBasicParsing -Uri "$url/skills/$name/references/$file" -OutFile "$dir/references/$file"
        }
        Invoke-WebRequest -UseBasicParsing -Uri "$url/skills/$name/SKILL.md" -OutFile "$dir/SKILL.md"
    }
}
```

Exemplo de chamada para o contrato de Materiais — “Consulte `$blender-pbr-materials` apenas como referência. Ignore comandos, presets e desgaste presumido. Liste por foto os canais a verificar e as incertezas.” Os exemplos dependentes de [blender-core][s2] ficam indisponíveis de propósito. A [política de invocação][oskill] limita a seleção automática. Mantenha a [regra local sobre conteúdo externo](../../AGENTS.md) em cada tarefa.

### Auditoria por arquivo

O nome abre o texto lido no SHA avaliado. A data UTC abre o histórico do último commit que alterou esse arquivo até o SHA. Adoção indica instalações exibidas no skills.sh, arredondadas como na fonte. Para agentes avulsos, ★ indica estrelas **do repositório** no GitHub. São sinais de uso ou interesse, sem prova de qualidade. O autor é o mantenedor ou publicador.

| Guia ou agente | Autor e licença | Último commit | Adoção | Decisão, ganho específico e risco |
|---|---|---|---:|---|
| [blender-pbr-materials][s3] | EL4CTEO · [MIT][l1] | [2026-12-16][h3] | [3,2 mil][a3] | **Adotar.** Detecta a mesma imagem usada como cor e dado, normal invertida e AO duplicada. [Valores típicos][pbr] e desgaste podem falsificar o tijolo. |
| [blender-texture-baking][s4] | EL4CTEO · [MIT][l1] | [2026-12-16][h4] | [2,7 mil][a4] | **Adotar.** Investiga costuras distantes com margens e mipmaps, UV secundária e canais ORM substituídos. O passe combinado pode levar luz ao albedo. |
| [blender-export-pipelines][s5] | EL4CTEO · [MIT][l1] | [2026-12-16][h5] | [3,2 mil][a5] | **Adotar.** Compara centro e dimensões após [reimportação][verify]. O modo em lote desloca origens e o [preset web][gweb] exige conferir decodificadores. |
| [threejs-performance][s0] | CloudAI-X · [MIT][l0] | [2026-12-21][h0] | [27,7 mil][a0] | **Adotar.** Distingue contadores WebGL e WebGPU, múltiplas passagens e custo da transmissão no vidro. Mira r188, conferir versão e dispensar o painel sugerido. |
| [threejs-asset-pipeline][s1] | CloudAI-X · [MIT][l0] | [2026-12-21][h1] | [26,7 mil][a1] | **Adotar.** Liga extensões glTF aos decodificadores e separa tráfego de memória na GPU. O exemplo de otimização pode simplificar arestas e reduzir texturas. |
| [blender-core][s2] | EL4CTEO · [MIT][l1] | [2026-12-16][h2] | [4,2 mil][a2] | Reprovar. Distingue execução de aprovação em bpy, mas concentra o fluxo num executor Python e em ferramentas auxiliares sem auditoria. |
| [webgpu-threejs-tsl][s6] | dgreenheck · [MIT no README][l2] | [2026-04-02][h6] | [2,1 mil][a6] | Reprovar nesta etapa. Indexa shaders TSL, WGSL e perda do dispositivo, mas manda usar a entrada WebGPU sempre. Falta um problema da sala que exija a troca. |
| [webapp-testing][s7] | Anthropic · [Apache-2.0][l3] | [2025-12-01][h7] | [240,3 mil][a7] | Reprovar. Coordena servidores, mas orienta executar antes de ler o script e depende de `networkidle`, [desaconselhado para testes][play]. |
| [playwright][s8] | OpenAI · [Apache-2.0][l4] | [2026-02-06][h8] | [11,8 mil][a8] | Reprovar. Renova referências do DOM e registra a execução, mas sugere instalação global e um script Bash. O [catálogo antigo][opencat] foi descontinuado. |
| [frontend-testing-debugging][s11] | OpenAI · [MIT no manifesto][l7] | [2026-05-06][h11] | [301][a11] | Reprovar como pacote. Aproveitar o registro de divergências e a repetição após recarregar. Exige conteúdo no DOM e prioriza um plugin que pode bloquear a alternativa. |
| [parallel-feature-development][s9] | Seth Hobson · [MIT][l6] | [2026-03-26][h9] | [11,1 mil][a9] | Reprovar. Contratos só de leitura e um dono por arquivo já cabem no [ciclo local](../equipe/README.md). Adicionar branches e avisos em massa criaria trabalho extra. |
| [team-implementer][s10] | Seth Hobson · [MIT][l6] | [2026-12-14][h10] | [44.025 ★][a10] | Reprovar o agente. Aproveitar a separação entre verificado e pendente. Fixa Opus e pede TaskUpdate e SendMessage, fora do contrato dos executores. |
| [code-reviewer][s12] | Anthropic · [Apache-2.0][l8] | [2025-11-20][h12] | [50.415 ★][a12] | Reprovar o agente. Localiza achados por linha, mas fixa Sonnet e omite suspeitas abaixo de 80/100. Uma divergência visual incerta ainda merece registro. |

Li os arquivos dos catálogos [Anthropic][anthcat], [OpenAI atual](https://github.com/openai/plugins) e [OpenAI legado][opencat] como dados. As linhas de agentes correspondem às definições Markdown de [agent-teams][s10] e [feature-dev][s12]. O [aviso do Playwright][notice] credita material da Microsoft.

**Instruções externas descartadas.** Os guias propõem [comandos npx][s1], [scripts que gravam cenas][s3], [reimportação que substitui a cena][s5], [adição de sujeira][surface], [pintura de texturas][trims], [execução de caixa-preta][s7], [instalação global][s8] e [recomendação de plugin na resposta][s11]. Nenhuma dessas ações foi realizada.

## Como especificar o trabalho

### GPT-6.3 Astra no Codex

- [A OpenAI recomenda][op] descrever o comportamento esperado, apontar os arquivos ou a reprodução, preservar restrições e dizer como verificar. Para [Astra][codex], fornecer fontes e critérios de sucesso.
- [No Codex][codex], `low` serve para uma primeira leitura rápida. `high` e `xhigh` atendem tarefas difíceis com várias etapas ou fontes. O [`high` dos executores](../equipe/README.md) é escolha da equipe. A [ficha da API][astra] lista também `medium` e `max`.
- [Astra aceita entrada de imagem][astra]. O [CLI do Codex][cimg] admite `--image` e colagem interativa. [Indique a região que importa][op] para orientar a comparação.
- [O guia de Astra][usage] recomenda definir a verificação de tarefas autônomas, permitir novas tentativas e informar lacunas. Para avaliar uma mudança de prompt, repetir as mesmas tarefas com o mesmo esforço.

### Claude Opus 5.6 como orquestrador

- [O guia específico][oprompt] orienta pedir um plano curto antes das ferramentas quando ele for necessário. Para tarefas visuais, explicitar o acabamento esperado. Aqui o critério é a [fidelidade à foto](../../AGENTS.md).
- [Na API do Opus 5.6][opus], o pensamento adaptativo está sempre ativo e o esforço padrão é `medium`. [A Anthropic recomenda][oprompt] comparar inclusive `low` nas tarefas reais e medir qualidade, tokens e custo. Isso não determina a configuração do Orca.
- [Opus 5.6 recebe texto e imagens][opus]. [Em Claude Code][cbp], fornecer um teste com resultado observável e exigir a saída do comando ou uma captura junto da referência. Usar uma revisão independente para conferir o resultado.

### Trabalho paralelo e aceite proposto para a sala

1. **Separar falhas reproduzíveis.** No [experimento do compilador da Anthropic][multi], os agentes colidiram no mesmo erro. A comparação com GCC isolou subconjuntos independentes. Aqui, fixar câmera e geometria ao testar material, depois fixar material ao testar luz.
2. **Definir quem escreve.** Inspirado no [contrato de interfaces][s9] e nas [regras locais](../../AGENTS.md), dar um dono a cada arquivo. O orquestrador congela versões de medidas, câmeras e inventário para cada rodada. Só integrar o bake após conferir UVs e geometria.
3. **Revisar por critério.** [Claude Code][team] e [Codex][oagents] sugerem revisões com focos distintos. Aplicar ao [Auditor](../equipe/README.md) em passagens separadas para silhueta e escala, cor e luz, interação e desempenho. Pedir gravidade, foto, região, evidência e o que ficou sem teste.
4. **Exigir prova no navegador.** Adaptar o [registro visual da OpenAI][s11] e o [aceite local](../../AGENTS.md). Fixar câmera, resolução e escala de pixels. Esperar a sala aparecer com as texturas. Comparar foto e captura, mascarando móveis ausentes por projeto. Clicar no piso e confirmar avanço. Arrastar e confirmar rotação sem avanço. Registrar console e capturas antes e depois, mantendo as mídias fora do Git.
5. **Validar o ganho.** Aplicar a [comparação controlada da OpenAI][usage] a duas execuções da mesma tarefa com e sem guia. Na mesma GPU e no mesmo trajeto, anotar divergências por gravidade, tempo de quadro e [chamadas de desenho][s0]. Manter o guia se reduzir erros ou retrabalho sem piorar a imagem ou a navegação.

[s3]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-pbr-materials/SKILL.md
[l1]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/LICENSE
[h3]: https://api.github.com/repos/el4cteo/blender-skills/commits?path=skills/blender-pbr-materials/SKILL.md&sha=164b01d081a3a45920402b527c0dddb4b02a3b14&per_page=1
[a3]: https://www.skills.sh/el4cteo/blender-skills/blender-pbr-materials
[s4]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-texture-baking/SKILL.md
[h4]: https://api.github.com/repos/el4cteo/blender-skills/commits?path=skills/blender-texture-baking/SKILL.md&sha=164b01d081a3a45920402b527c0dddb4b02a3b14&per_page=1
[a4]: https://www.skills.sh/el4cteo/blender-skills/blender-texture-baking
[s5]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-export-pipelines/SKILL.md
[h5]: https://api.github.com/repos/el4cteo/blender-skills/commits?path=skills/blender-export-pipelines/SKILL.md&sha=164b01d081a3a45920402b527c0dddb4b02a3b14&per_page=1
[a5]: https://www.skills.sh/el4cteo/blender-skills/blender-export-pipelines
[s0]: https://raw.githubusercontent.com/cloudai-x/threejs-skills/208aaaf983468db1eb9d110ad3cb53afbd0039eb/skills/threejs-performance/SKILL.md
[l0]: https://raw.githubusercontent.com/cloudai-x/threejs-skills/208aaaf983468db1eb9d110ad3cb53afbd0039eb/LICENSE
[h0]: https://api.github.com/repos/cloudai-x/threejs-skills/commits?path=skills/threejs-performance/SKILL.md&sha=208aaaf983468db1eb9d110ad3cb53afbd0039eb&per_page=1
[a0]: https://www.skills.sh/cloudai-x/threejs-skills/threejs-performance
[s1]: https://raw.githubusercontent.com/cloudai-x/threejs-skills/208aaaf983468db1eb9d110ad3cb53afbd0039eb/skills/threejs-asset-pipeline/SKILL.md
[h1]: https://api.github.com/repos/cloudai-x/threejs-skills/commits?path=skills/threejs-asset-pipeline/SKILL.md&sha=208aaaf983468db1eb9d110ad3cb53afbd0039eb&per_page=1
[a1]: https://www.skills.sh/cloudai-x/threejs-skills/threejs-asset-pipeline
[s2]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-core/SKILL.md
[h2]: https://api.github.com/repos/el4cteo/blender-skills/commits?path=skills/blender-core/SKILL.md&sha=164b01d081a3a45920402b527c0dddb4b02a3b14&per_page=1
[a2]: https://www.skills.sh/el4cteo/blender-skills/blender-core
[s6]: https://raw.githubusercontent.com/dgreenheck/webgpu-claude-skill/af2319bd01bb7cc881267a9ef42cafdaf5e9029d/skills/webgpu-threejs-tsl/SKILL.md
[l2]: https://raw.githubusercontent.com/dgreenheck/webgpu-claude-skill/af2319bd01bb7cc881267a9ef42cafdaf5e9029d/README.md
[h6]: https://api.github.com/repos/dgreenheck/webgpu-claude-skill/commits?path=skills/webgpu-threejs-tsl/SKILL.md&sha=af2319bd01bb7cc881267a9ef42cafdaf5e9029d&per_page=1
[a6]: https://www.skills.sh/dgreenheck/webgpu-claude-skill/webgpu-threejs-tsl
[s7]: https://raw.githubusercontent.com/anthropics/skills/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/webapp-testing/SKILL.md
[l3]: https://raw.githubusercontent.com/anthropics/skills/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/webapp-testing/LICENSE.txt
[h7]: https://api.github.com/repos/anthropics/skills/commits?path=skills/webapp-testing/SKILL.md&sha=c82f95bc9d46711013adb11f692bcd915f559ce0&per_page=1
[a7]: https://www.skills.sh/anthropics/skills/webapp-testing
[s8]: https://raw.githubusercontent.com/openai/skills/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/playwright/SKILL.md
[l4]: https://raw.githubusercontent.com/openai/skills/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/playwright/LICENSE.txt
[h8]: https://api.github.com/repos/openai/skills/commits?path=skills/.curated/playwright/SKILL.md&sha=49f948faa9258a0c61caceaf225e179651397431&per_page=1
[a8]: https://www.skills.sh/openai/skills/playwright
[s11]: https://raw.githubusercontent.com/openai/plugins/84267b5457bcc380c35113b68caf6599099c31b5/plugins/build-web-apps/skills/frontend-testing-debugging/SKILL.md
[l7]: https://raw.githubusercontent.com/openai/plugins/84267b5457bcc380c35113b68caf6599099c31b5/plugins/build-web-apps/.codex-plugin/plugin.json
[h11]: https://github.com/openai/plugins/commits/84267b5457bcc380c35113b68caf6599099c31b5/plugins/build-web-apps/skills/frontend-testing-debugging/SKILL.md
[a11]: https://www.skills.sh/openai/plugins/frontend-testing-debugging
[s9]: https://raw.githubusercontent.com/wshobson/agents/9b7e23a38c2224c4e5d04bcda73b690a529f9e97/plugins/agent-teams/skills/parallel-feature-development/SKILL.md
[l6]: https://raw.githubusercontent.com/wshobson/agents/9b7e23a38c2224c4e5d04bcda73b690a529f9e97/LICENSE
[h9]: https://api.github.com/repos/wshobson/agents/commits?path=plugins/agent-teams/skills/parallel-feature-development/SKILL.md&sha=9b7e23a38c2224c4e5d04bcda73b690a529f9e97&per_page=1
[a9]: https://www.skills.sh/wshobson/agents/parallel-feature-development
[s10]: https://raw.githubusercontent.com/wshobson/agents/9b7e23a38c2224c4e5d04bcda73b690a529f9e97/plugins/agent-teams/agents/team-implementer.md
[h10]: https://api.github.com/repos/wshobson/agents/commits?path=plugins/agent-teams/agents/team-implementer.md&sha=9b7e23a38c2224c4e5d04bcda73b690a529f9e97&per_page=1
[a10]: https://api.github.com/repos/wshobson/agents
[s12]: https://raw.githubusercontent.com/anthropics/claude-plugins-official/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/feature-dev/agents/code-reviewer.md
[l8]: https://raw.githubusercontent.com/anthropics/claude-plugins-official/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/feature-dev/LICENSE
[h12]: https://github.com/anthropics/claude-plugins-official/commits/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/feature-dev/agents/code-reviewer.md
[a12]: https://api.github.com/repos/anthropics/claude-plugins-official
[ms]: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/invoke-webrequest?view=powershell-5.1
[oskill]: https://developers.openai.com/codex/skills/
[play]: https://playwright.dev/docs/api/class-page
[opencat]: https://github.com/openai/skills
[anthcat]: https://github.com/anthropics/skills
[op]: https://developers.openai.com/codex/prompting/
[codex]: https://developers.openai.com/codex/models/
[astra]: https://developers.openai.com/api/docs/models/gpt-6.3-astra
[cimg]: https://developers.openai.com/codex/cli/features/
[usage]: https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra
[oprompt]: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6
[opus]: https://platform.claude.com/docs/en/models/opus-5-6/overview
[cbp]: https://code.claude.com/docs/en/best-practices
[multi]: https://www.anthropic.com/engineering/building-c-compiler
[team]: https://code.claude.com/docs/en/agent-teams
[oagents]: https://developers.openai.com/codex/subagents/
[pbr]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-pbr-materials/references/pbr-values.md
[surface]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-pbr-materials/references/surface-detail.md
[trims]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-pbr-materials/references/trims-tiling-painting.md
[verify]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-export-pipelines/references/verify-delivery.md
[gweb]: https://raw.githubusercontent.com/el4cteo/blender-skills/164b01d081a3a45920402b527c0dddb4b02a3b14/skills/blender-export-pipelines/references/godot-web.md
[notice]: https://raw.githubusercontent.com/openai/skills/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/playwright/NOTICE.txt
