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
  nas instruções, como pede o ADR 0003. No OpenBot o modelo continua escolhido na interface.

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
  edição; até a fase 2 do plano, descrições e instruções ainda têm frases do OpenBot ("Regras completas no seu
  AGENTS.md", "seu workspace", MCP `obsidian`); sem backup, um `*.local.md` perdido precisa ser refeito do modelo.
- **Verificação da fase 1:** a publicação nova para o OpenBot gerou o mesmo conteúdo da antiga (184 comparações em 12
  agentes); só mudaram a linha de cabeçalho do `AGENTS.md` e o caminho de origem no marcador das skills.
