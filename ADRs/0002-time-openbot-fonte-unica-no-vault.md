# ADR 0002: Time de agentes do OpenBot com fonte única no vault e publicação por script

**Data:** 2026-12-02
**Status:** Aceito; "Modelos por papel" e as notas em `agente/memoria/` foram substituídos pelo [[0003-time-openbot-projetos-isolados-e-licoes]]
**Projeto:** time de desenvolvimento no OpenBot (Phoenix A, Sirius, Sagitário A, Bellatrix, Alfa Centauri, Vega, Rigel)
**Relacionado:** [[2026-12-02-reestruturacao-time-openbot]]

## 1. O Contexto e o Problema

Cada agente tinha uma Descrição de até 2000 caracteres no OpenBot, que mandava ler as instruções completas numa nota
do Obsidian (`agente/openbot/bot-*.md`) pelo MCP, e as skills também eram lidas do Obsidian. Isso gastava chamadas e
contexto em toda tarefa, dependia do Obsidian aberto e citava o MCP `obsidian-brain-mcp`, que não existe no OpenBot.
Havia cópias divergentes das instruções em três lugares. Na tarefa de referência (legenda do Telegram), 98% do custo
veio dos dois agentes em Opus, e o orquestrador gastou mais que o implementador porque lia código.

Teste feito em 2026-12-02: o `AGENTS.md` na raiz do workspace do agente é o item "Instruções" do perfil. O OpenBot o
injeta inteiro na primeira mensagem da conversa, sem o limite de 2000, e reenvia só quando o arquivo muda. Skills
copiadas para `.claude/skills/` do workspace aparecem na lista de skills do agente.

## 2. A Decisão

- **Fonte única no vault (git):** `agente/openbot/_comum.md` (regras do time), `<agente>/instrucoes.md`,
  `<agente>/descricao.md` (até 400 caracteres, colada à mão) e `matriz-skills.json` (skills de cada agente).
- **Publicação por script:** `tools/publicar-openbot.py` gera o `AGENTS.md` de cada workspace e copia só as skills da
  matriz para `.claude/skills/` e `.agents/skills/`, com `name` e `description` no frontmatter. Nunca toca nas skills
  do próprio OpenBot. `--check` acusa edição feita pela interface. Rodar entre tarefas.
- **Sem obsidian-brain no OpenBot.** O MCP `obsidian` nativo fica só para consultar `ADRs/` (leitura) e para o
  Phoenix A criar notas novas em `agente/memoria/`. O obsidian-brain continua no Claude Code.
- **Fluxo proporcional ao risco:** N0 trivial (só o implementador), N1 padrão (implementador → QA → [doc] → revisão),
  N2 estrutural (plano do Sirius nos gatilhos G1/G2/G3). O orquestrador não lê código.
- **Modelos por papel:** Phoenix A e Sagitário A em Sonnet 5.5; Sirius em Opus 5.5; Bellatrix em Sonnet 5.5 medium;
  Alfa Centauri e Vega em Haiku 5.5; Rigel no Copilot com modelo fixo.
- **TON-618 passa a se chamar Phoenix A.**

Alternativas descartadas: manter as instruções no Obsidian lidas a cada tarefa (custo e dependência do app aberto);
editar as instruções direto na interface do OpenBot (sem histórico no git e sujeito a divergência).

## 3. As Consequências (Trade-offs)

- **Positivas:** uma fonte versionada; instruções entram uma vez por conversa, sem chamadas ao Obsidian; cada agente vê
  só as próprias skills; edição pela interface é detectada; o orquestrador para de gastar lendo código.
- **Negativas:** é preciso lembrar de rodar o script depois de editar o vault; a Descrição ainda é colada à mão; o mapa
  slug → workspace (`tools/openbot-agentes.local.json`) é por computador; o Rigel no Copilot ainda não confirmou que lê
  o `AGENTS.md` inteiro.
- **Medição:** `tools/medir-tokens-openbot.py` (deduplica por id da resposta). Linha de base corrigida: US$ 4,79 em
  equivalente de API na tarefa de referência; meta: corte de pelo menos 50%.
