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
- [ ] Publicar nos workspaces reais do OpenBot (só cabeçalho e marcador mudam) — depois do ok do usuário.

## Fase 2 — o time no Claude Code

- [ ] `tools/publicador/claude.py`, a partir do rascunho `tools/publicar-claude.py` (o rascunho ainda importa o
  publicador antigo e não roda).
- [ ] Ficha com capacidades neutras: `edita_projeto`, `delega`, `git` (`leitura` | `commit`) e `pre_carregar`.
  Tradução no Claude: `disallowedTools` + hook `PreToolUse` (o `Bash` também grava; tirar `Edit`/`Write` não basta).
- [ ] `Destinos/claude/config.json`: `model`/`effort` da sessão principal e dos agentes de execução.
- [ ] Marcadores `{{SKILL_DIR}}` (pasta da skill) e `{{AGENT_HOME}}` (pasta pessoal do agente) em: skill-varredura
  (caminho do script), skill-design-visual (script e `designs/`), skill-auditoria-producao (`auditoria/` e caminho do
  `varredura.py`), instruções de Alnitak, Antares, Betelgeuse, Lunna e UY Scuti ("seu workspace").
- [ ] Frase "Regras completas no seu AGENTS.md…" das descrições vira só do OpenBot.
- [ ] Pré-carregar só a skill que é a função do agente e não depende de stack; Phoenix sem a ferramenta `Skill`.
- [ ] Phoenix como sessão principal: `.claude/settings.json` com `"agent": "phoenix-a"` em cada projeto do time e
  `CLAUDE.md` com `@AGENTS.md` (no `modelos/AGENTS.md.template` da skill-planner). Na volta de correção, retomar o
  mesmo agente em vez de abrir outro.
- [ ] Aposentar `agente/audit-code.md`, `agente/refactor-code.md` e `~/.claude/agents/pesquisa-ativo.md`, levando o que
  houver de útil para Rigel, Sagitário A e Betelgeuse.
- [ ] Teste: tarefa N1 num projeto de teste (Phoenix delega, Rigel é barrado se tentar editar, script da varredura roda
  de dentro do projeto). Confirmar que o app desktop respeita o `agent` do settings do projeto.
- [ ] Usuário: desligar o plugin `obsidian-brain` no app do Claude (vem da conta); se quiser, apagar a variável
  `OBSIDIAN_BRAIN_ROOT`.
- [ ] Decidir: Sirius (planos G1–G3), Rigel e UY Scuti fazem trabalho crítico e, pela regra de modelos, ficariam em
  Sonnet. Pelas instruções, o Phoenix não planeja. Ver se o Sirius herda o Opus ou se o Phoenix passa a planejar.

## Fase 3 — conteúdo das skills

- [ ] Laravel no nome, na descrição e em `paths` (layers, back, dto-filler, front, secur, supabase, swagger-docs,
  unit-tests, postman-crud); princípios sem stack em skill própria.
- [ ] skill-unit-tests (694 linhas) abaixo de 500 + arquivos de referência.
- [ ] `description` na skill-mentor (só quando chamada), skill-postman-crud e skill-notebooklm.
- [ ] Regras úteis da antiga skill-core para o `_comum.md`: não carregar skill em tarefa mecânica; emojis das skills
  não vão para resposta, commit ou código; consultar ADR antes de propor desfazer um padrão.
- [ ] Consulta a ADR sem MCP: ADR de projeto mora no projeto. Tirar o bloco do MCP `obsidian` do `_comum.md` e as
  menções em Sirius e Rigel. O ADR 0001 (saldo de estoque) é de projeto: levar ao repositório dele.

## Fase 4 — automação e paridade

- [ ] `.githooks/` versionado (`git config core.hooksPath .githooks`): `pre-commit` roda `--validar`; `post-commit` e
  `post-merge` publicam (Claude sempre; OpenBot só sem turno rodando).
- [ ] Medir paridade: 2–3 tarefas de referência nos dois destinos; `medir-tokens` lendo também as transcrições do
  Claude Code.
