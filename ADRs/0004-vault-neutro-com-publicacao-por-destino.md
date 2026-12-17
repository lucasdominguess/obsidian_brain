# ADR 0004: Vault neutro com publicação por destino (OpenBot, Claude Code e os próximos)

**Data:** 2026-12-17
**Status:** Aceito
**Projeto:** time de agentes e skills do vault
**Relacionado:** [[0002-time-openbot-fonte-unica-no-vault]], [[0003-time-openbot-projetos-isolados-e-licoes]],
[[2026-12-17-arquitetura-multidestino]]

## 1. O Contexto e o Problema

O time (Phoenix A e os outros 11 agentes) só existia no OpenBot. A fonte ficava em `agente/openbot/`, com nome de
ferramenta, e as instruções citavam coisas do OpenBot (memória nativa, MCP `obsidian`, "seu workspace"). Os anexos de
cada skill moravam longe dela, em `Docks/`, e o publicador precisava de uma tabela de anexos para juntar e reescrever
caminhos. O Claude Code lia as skills por um servidor MCP próprio (`obsidian-brain`), que precisava estar rodando, de
plugin e de variável de ambiente, e tinha dois agentes antigos fora do time (`audit-code`, `refactor-code`).

Objetivo: o mesmo time, com as mesmas skills e o mesmo comportamento, em qualquer ferramenta e modelo (OpenBot hoje,
Claude Code agora, outra depois), com tudo versionado no git do vault.

## 2. A Decisão

- **Conteúdo neutro no vault.** `Agentes/<slug>/agente.md` guarda a ficha no frontmatter (`nome`, `descricao`,
  `skills`, `regras_do_time`) e as instruções no corpo; `Agentes/_comum.md` guarda as regras do time. Cada skill é uma
  pasta `Skills/<grupo>/<skill>/` no formato Agent Skills (`SKILL.md` com `name` e `description`), com os anexos dentro
  (`referencias/`, `modelos/`, `ferramentas/`, `packs/`). A `matriz-skills.json` e a pasta `Docks/` deixam de existir.
- **Trecho de uma ferramenta só** fica entre `<!-- so:<destino> -->` e `<!-- /so -->`, cada marcador sozinho na
  linha. O publicador tira os marcadores e só leva o trecho aos destinos listados.
- **Configuração de cada destino** neste computador fica em `Destinos/<ferramenta>/` (`*.local.json`, fora do git).
- **Um publicador, um arquivo por destino.** `tools/publicar.py` valida o vault (`tools/publicador/vault.py`:
  descrição, nome igual à pasta, anexo citado que não existe, marcadores) e chama cada destino
  (`tools/publicador/openbot.py`). Ferramenta nova é um arquivo de destino novo; agentes e skills não mudam.
- **MCP `obsidian-brain` descartado:** servidor, plugin, `mcp-config/`, `brain-init.mjs`, roteiros de bootstrap, a
  skill-core (índice do MCP) e o `mcp-setup`. Os agentes não leem o vault: recebem tudo publicado.
- **Dados pessoais** (`*.local.md`) continuam fora do git e sem backup. Decisão do usuário.
- **Modelo no Claude Code:** a sessão principal, onde o usuário pergunta ou delega (Phoenix A), usa Opus 5.5 com
  esforço alto, para planejar e pensar com mais crítica; os agentes de execução chamados por ela usam Sonnet 5.5 com
  esforço alto, porque executam trabalho já planejado. Isso fica na configuração do destino (`Destinos/claude/`), nunca
  nas instruções, como pede o ADR 0003. No OpenBot o modelo continua escolhido na interface. Os ids vão completos
  (`claude-opus-5-5`, `claude-sonnet-5-5`): o alias `sonnet` resolveu para `claude-sonnet-4-6` num Claude Code antigo.
- **Capacidades na ficha, sem nome de ferramenta** (fase 2): `edita_projeto`, `delega`, `git` (`nenhum` | `leitura` |
  `commit`), `pre_carregar` e `reporta_a`. Cada destino traduz. No Claude Code: `delega` vira `tools: Agent(<time>)`
  (os outros têm `disallowedTools: Agent`); `pre_carregar` vira `skills:`; `git` e `edita_projeto` viram um hook
  `PreToolUse` (`tools/publicador/trava.py`), porque tirar `Write`/`Edit` não basta (o terminal também grava).
- **A trava só checa as chamadas do próprio agente.** Com o Phoenix A como sessão principal, o hook dele roda também
  nas chamadas dos subagentes; a entrada do hook traz `agent_type`, e cada trava ignora as chamadas de outro agente.
- **Marcas de caminho** `{{SKILL_DIR}}`, `{{SKILL_DIR:<skill>}}` e `{{AGENT_HOME}}` no lugar de "no seu workspace". Cada
  destino troca pelo caminho absoluto dele; no Claude Code a pasta pessoal fica fora de `~/.claude`.
- **A descrição da ficha é neutra.** A frase "Regras completas no seu AGENTS.md…" é do OpenBot e o destino a acrescenta
  conforme `delega` e `reporta_a`.
- **Modo time por projeto:** `.claude/settings.local.json` com `"agent": "phoenix-a"` (local porque o agente só existe
  neste computador). Sem ele, o projeto abre no Claude Code comum, com o time disponível como subagentes.
- **Agentes antigos aposentados:** `audit-code` (o útil foi para o modo auditoria do Rigel), `refactor-code` (já
  coberto por Sagitário A e pelo `_comum`) e `pesquisa-ativo` (o útil foi para a skill-pesquisa-b3). As cópias do
  `~/.claude/agents` foram arquivadas fora do vault.

- **Fase 3 (conteúdo).** ADR de projeto mora no repositório do projeto, na pasta que o Perfil indicar (padrão
  `docs/adr/`); `ADRs/` do vault fica para decisões sobre o próprio time. Skills de Laravel mantêm o nome e dizem a
  stack na `description` e em `paths` (o Claude Code só as oferece sozinho quando há arquivo PHP); o que vale em
  qualquer stack fica na skill-principios-backend. Campos extras do frontmatter (`paths`,
  `disable-model-invocation`) vão só ao Claude Code; o OpenBot recebe `name` e `description`.

- **Fase 4 (automação e paridade).** Hooks do git versionados em `.githooks/`: `pre-commit` valida; `post-commit` e
  `post-merge` publicam só o que está commitado. O destino OpenBot não grava com turno rodando (lido no banco do
  OpenBot, só leitura); o adiamento não bloqueia os outros destinos. A paridade se mede com um projeto de referência
  montado por script e três tarefas fixas, com critérios objetivos conferidos por script; o custo vem do que cada
  ferramenta mostra (o script de medir tokens saiu a pedido do usuário).

Alternativas descartadas:
- Ler o vault pelo caminho absoluto (um `CLAUDE.md` apontando para o arquivo): perde a descoberta automática da skill
  pela descrição.
- Link simbólico de `~/.claude/skills` para o vault: o frontmatter do Obsidian (`tags`) não é aceito em todo destino, e
  cada ferramenta precisa de caminhos e campos próprios.
- MCP para carregar skill: depende de servidor rodando e não usa a descoberta nativa de skills.
- Bloco `"claude"` na matriz com nomes de ferramenta: põe detalhe de uma ferramenta na fonte neutra.

## 3. As Consequências (Trade-offs)

- **Positivas:** cada skill completa num lugar só; o Obsidian mostra a ficha do agente como Propriedades; erro de
  skill ou de marcador é barrado antes de publicar; uma ferramenta nova não toca no conteúdo; sem servidor para manter.
- **Negativas:** vários arquivos `SKILL.md` no Obsidian (a pasta diz qual é qual); os marcadores aparecem no modo de
  edição; sem backup, um `*.local.md` perdido
  precisa ser refeito do modelo. A trava lê comando de terminal por heurística: pega o descuido, não quem quer
  contornar (`python -c` passa). As 21 skills ficam visíveis em toda sessão do Claude Code, inclusive para agentes que
  não as usam (as de Laravel só se oferecem sozinhas com arquivo PHP); as instruções dizem para usar só as suas. No
  OpenBot, `disable-model-invocation` não existe: lá a skill-mentor e a skill-notebooklm só não são instaladas em
  nenhum agente.
- **Verificação da fase 1:** a publicação nova para o OpenBot gerou o mesmo conteúdo da antiga (184 comparações em 12
  agentes); só mudaram a linha de cabeçalho do `AGENTS.md` e o caminho de origem no marcador das skills.
- **Verificação da fase 2:** a trava acertou 60 de 60 chamadas de exemplo (git leitura e commit, escrita fora de
  `plans/`, redirecionamento, instalação de pacote, chamada de outro agente). No Claude Code 2.1.347, num projeto de
  teste com `"agent": "phoenix-a"`: a sessão abriu como Phoenix A no Opus 5.5 com só as ferramentas dele; ele delegou
  pelo `Agent`; o Rigel (Sonnet 5.5) foi barrado ao tentar o `Write` e rodou o `git status`; o Sagitário A (Sonnet 5.5)
  corrigiu o arquivo e commitou sem bloqueio. No OpenBot mudaram só os trechos previstos (caminhos com marca, a frase
  das skills dividida em dois itens, o modo auditoria do Rigel e o modelo de projeto).
- **Verificação da fase 3:** `--validar` passou (12 agentes, 21 skills, nenhuma sem descrição); `--check` deu os dois
  destinos iguais ao vault depois de publicar; a saída gerada foi conferida (frontmatter com `paths` e
  `disable-model-invocation` no Claude, `referencias/` da skill-unit-tests publicada, skill nova nos workspaces do
  OpenBot de Sagitário A, Sirius e Rigel).
