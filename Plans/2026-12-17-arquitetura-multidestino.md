# Plano: o mesmo time em qualquer ferramenta (vault neutro + publicação por destino)

**Data:** 2026-12-17 · **Branch:** `agent` · **Decisão:** [[0004-vault-neutro-com-publicacao-por-destino]]

## Ideia

Cada agente e cada skill é escrito uma vez, no vault, em texto que não depende de ferramenta. O publicador
(`tools/publicar.py`) entrega a versão certa para cada ferramenta: OpenBot hoje, Claude Code na fase 2, outra depois.

```
Agentes/ + Skills/  (conteúdo neutro)
          │
   tools/publicar.py  →  publicador/vault.py (lê e valida)
          │
     ┌────┴─────────────┐
 openbot.py          claude.py (fase 2)
 AGENTS.md e skills  ~/.claude/agents/<slug>.md
 em cada workspace   ~/.claude/skills/<skill>/
```

## Decisões do usuário

- 2026-12-17: dados `*.local.md` sem backup.
- 2026-12-17: no Claude Code, sessão principal (Phoenix A) com Opus 5.5 esforço alto; agentes de execução com Sonnet
  5.5 esforço alto. Configuração em `Destinos/claude/`, fora das instruções.
- 2026-12-17: descartar o MCP `obsidian-brain` e tudo que dependia dele.

## Fase 1 — arrumar a casa, sem mudar comportamento (feita)

- [x] Foto do que o OpenBot recebia (12 agentes, 110 arquivos).
- [x] Skills em pastas `Skills/<grupo>/<skill>/SKILL.md`, com `name` no frontmatter.
- [x] Anexos de `Docks/` para dentro da skill dona (`referencias/`, `modelos/`, `ferramentas/`, `packs/`).
- [x] `agente/openbot/` → `Agentes/`: `instrucoes.md` + `descricao.md` + linha da matriz viram `agente.md` com ficha.
- [x] Marcadores `<!-- so:openbot -->` nos trechos só do OpenBot (`_comum.md`: seção do MCP `obsidian` e memória
  nativa; Phoenix: memória nativa).
- [x] Publicador novo: `tools/publicar.py` + `tools/publicador/{vault,openbot}.py`; mapa dos workspaces em
  `Destinos/openbot/workspaces.local.json`.
- [x] Removidos: `mcp-server/`, `mcp-config/`, `plugin/`, `tools/brain-init.mjs`, `brain-bootstrap.md`,
  `setup-environment.md`, skill-core, mcp-setup, `tools/publicar-openbot.py`, `matriz-skills.json`.
- [x] Prova: publicação nova igual à antiga (184 comparações); só mudam o cabeçalho do `AGENTS.md` e a origem no
  marcador das skills.
- [x] Publicar nos workspaces reais do OpenBot (só cabeçalho e marcador mudam) — depois do ok do usuário.

## Fase 2 — o time no Claude Code

- [x] `tools/publicador/claude.py`, a partir do rascunho `tools/publicar-claude.py` (rascunho apagado).
- [x] Ficha com capacidades neutras: `edita_projeto`, `delega`, `git` (`nenhum` | `leitura` | `commit`),
  `pre_carregar` e `reporta_a`. Tradução no Claude: `tools`/`disallowedTools` + hook `PreToolUse`
  (`tools/publicador/trava.py`), que só checa as chamadas do próprio agente.
- [x] `Destinos/claude/config.json` (modelo e esforço, ids completos) e `pastas.local.json` (caminhos, fora do git).
- [x] Marcas `{{SKILL_DIR}}`, `{{SKILL_DIR:<skill>}}` e `{{AGENT_HOME}}` em skill-varredura, skill-design-visual,
  skill-auditoria-producao (e packs) e nas instruções de Alnitak, Antares, Betelgeuse, Lunna e UY Scuti.
- [x] Frase "Regras completas no seu AGENTS.md…" sai da ficha; o destino OpenBot acrescenta (`--descricoes`).
- [x] Pré-carregar só a skill que é a função do agente; Phoenix sem `Skill` e sem `Bash`.
- [x] Phoenix como sessão principal: `.claude/settings.local.json` com `"agent": "phoenix-a"` (local, não
  `settings.json`: o agente só existe neste computador) e `CLAUDE.md` com `@AGENTS.md`, no modelo de projeto. Trechos
  `so:claude` no Phoenix (delegar com `Agent`, retomar com `SendMessage`) e no `_comum` (lista "Suas skills", trava).
- [x] Aposentar `agente/audit-code.md`, `agente/refactor-code.md` e `~/.claude/agents/pesquisa-ativo.md` (arquivados
  em `agent_workspaces/_arquivo/agentes-claude-antigos-2026-12-17/`); o útil foi para Rigel e skill-pesquisa-b3.
- [x] Teste no Claude Code 2.1.347 com projeto de teste: Phoenix no Opus 5.5 delega; Rigel barrado no `Write`;
  Sagitário A edita e commita. O CLI no PATH (2.1.142) não roda o Opus 5.5: atualizar com `claude update`.
- [x] Confirmado no app desktop (2026-12-17): sessão aberta num projeto com `"agent": "phoenix-a"` responde como
  Phoenix A, no Opus 5.5, e reconhece o projeto pela pasta.
- [x] O usuário removeu o plugin `obsidian-brain` do app do Claude (2026-12-17). Opcional: apagar a variável
  `OBSIDIAN_BRAIN_ROOT`.
- [x] Publicar no OpenBot real (mudanças previstas no ADR 0004) entre tarefas.
- [x] Decidido pelo usuário: Sirius (planos G1–G3), Rigel e UY Scuti fazem trabalho crítico e vão para o Opus 5.5
  (`por_agente` do `config.json`; esforço continua alto).

## Fase 3 — conteúdo das skills

- [x] Laravel na descrição e em `paths` (layers, back, dto-filler, front, secur, supabase, swagger-docs,
  unit-tests, postman-crud); os nomes ficam (decisão do usuário). Princípios sem stack na skill-principios-backend,
  dada a Sagitário A, Sirius e Rigel.
- [x] skill-unit-tests (694 linhas) abaixo de 500 + arquivos de referência (283 linhas; exemplos por camada e helpers
  do Pest em `referencias/`).
- [x] `description` na skill-mentor (só quando chamada), skill-postman-crud e skill-notebooklm. Mentor e notebooklm
  com `disable-model-invocation: true` (no Claude Code só abrem quando o usuário chama).
- [x] Regras úteis da antiga skill-core para o `_comum.md`: não carregar skill em tarefa mecânica; emojis das skills
  não vão para resposta, commit ou código; consultar ADR antes de propor desfazer um padrão.
- [x] Consulta a ADR sem MCP: ADR de projeto mora no projeto (pasta do Perfil; padrão `docs/adr/`, linha nova no
  modelo de `AGENTS.md`). Saíram o bloco do MCP `obsidian` do `_comum.md` e as menções em Sirius, Rigel, Antares e
  skill-memory.
- [x] O ADR 0001 (saldo de estoque) era de projeto: removido do vault a pedido do usuário (fica no histórico do git).

## Fase 4 — automação e paridade

- [x] `.githooks/` versionado (`git config core.hooksPath .githooks`): `pre-commit` roda `--validar`; `post-commit` e
  `post-merge` publicam (Claude sempre; OpenBot só sem turno rodando). O publicador lê os turnos do OpenBot e adia
  esse destino (código 3, `--forcar` ignora); os hooks não publicam com mudança não commitada no time. Testado num
  clone: commit válido publica, vault inválido barra, commit fora do time não roda, árvore suja adia, merge publica.
- [x] Script de medir tokens removido a pedido do usuário (`tools/medir-tokens-openbot.py`; fica no histórico do
  git). O custo da paridade vem do que cada ferramenta mostra.
- [x] Tarefas de referência em `tools/paridade/` (projeto montado por script, três tarefas, conferidor).
- [x] Rodada 1 de paridade (`Plans/paridade/2026-12-17.md`): nota máxima nas três tarefas nos dois destinos, mesmo
  fluxo. Ajuste que saiu dela: UY Scuti em revisão avulsa com gatilho de segurança.

## Depois do plano

- [x] 2026-12-18: o time não commita mais (decisão do usuário). Implementadores e QA com `git: leitura`; deixam as
  mudanças na branch e sugerem a mensagem; o resumo do Phoenix A traz os commits sugeridos. Publicador pula destino
  não configurado no computador (computador do trabalho sem OpenBot).
