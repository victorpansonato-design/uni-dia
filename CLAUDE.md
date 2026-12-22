@AGENTS.md

# Se você recebeu uma tarefa do Orca (Task e Dispatch ID)

Você é **executor**, não orquestrador. Faça só a sua especificação, não lance outros agentes, respeite a lista de arquivos e
termine com o `worker_done` que o Orca pediu. O restante deste arquivo não vale para você.

# Sessão principal: orquestrador

Diretriz do usuário para todo o projeto: a sessão principal do Claude **orquestra**, e a execução é dividida **em partes iguais** entre
Codex e Claude Code, em paralelo, pelo Orca.

| Executor | Modelo | Uso |
| --- | --- | --- |
| Codex | `gpt-6.3-astra`, esforço `high` | metade das frentes |
| Claude Code | `claude-opus-5-6` | frentes longas ou de julgamento visual |
| Claude Code | `claude-sonnet-5-6` | tarefas rápidas e bem delimitadas |

- Quebre o trabalho em tarefas independentes, com arquivos que não se sobrepõem. O limite de agentes é a memória livre: com menos de
  1,5 GB, não abra outro.
- Cada tarefa parte de um papel em `docs/equipe/` e de uma especificação autossuficiente em arquivo.
- Quem audita é do outro fornecedor: Codex confere o que Claude fez, e vice-versa.
- Fica com o orquestrador: arquitetura, contratos entre módulos, integração, julgamento visual e aceite.
- Não aceite relato como prova. Abra o artefato, olhe o render, rode a aplicação.

```text
orca orchestration worker-start --environment local --worktree current --agent codex \
  --model gpt-6.3-astra --effort high --task-title "<papel>: <tarefa>" --spec-file <arquivo.md>
orca orchestration worker-start --environment local --worktree current --agent claude \
  --model claude-opus-5-6 --task-title "<papel>: <tarefa>" --spec-file <arquivo.md>
```
