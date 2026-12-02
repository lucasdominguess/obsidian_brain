# Plano: reestruturação do time de agentes no OpenBot

- Data: 2026-12-02
- Situação: aprovado e executado em 2026-12-02. O que foi feito e o que falta está na seção 13.
- Escopo: Phoenix A (antigo TON-618, renomeado na execução), Sirius, Sagitário A, Bellatrix, Alfa Centauri, Vega e Rigel. Lunna e Betelgeuse ficam
  como estão; só o Phoenix A passa a saber que eles existem e ainda não estão prontos.
- Destino deste arquivo: na fase 1 ele vai para o vault (`Plans/`), que é a fonte versionada no git.

## 1. Objetivo e critério de sucesso

1. **Qualidade igual ou melhor.** Na tarefa de calibração (fase 6), o Rigel acha os bugs plantados e os
   testes do Alfa Centauri pegam o bug de lógica.
2. **Custo pelo menos 50% menor** numa tarefa comparável à da legenda do Telegram, medido pelo script da
   fase 3 sobre as sessões dos agentes.
3. **Fonte única.** Instruções, skills e decisões moram no vault, que fica no git. Nada é editado à mão no
   OpenBot, exceto Descrição, modelo e configurações.

## 2. Linha de base (medida em 2026-12-02)

Tarefa de referência: legenda do Telegram com só data e hora, sem plano. Valores em equivalente de preço
de API; é uma régua, porque no plano de assinatura o que conta é o limite de uso, que pesa mais para o Opus.

| Agente | Modelo | Chamadas | Cache lido | Cache escrito (TTL 1 h) | Saída | Equivalente |
|---|---|---|---|---|---|---|
| Phoenix A (então TON-618) | Opus 5.5 high | 43 | 3,30 M | 139 mil | 43 mil | US$ 2,63 |
| Sagitário A | Opus 5.5 high | 41 | 3,38 M | 105 mil | 28 mil | US$ 2,07 |
| Alfa Centauri | Haiku 5.5 xhigh | 25 | 2,48 M | 132 mil | 61 mil | US$ 0,08 |
| Rigel | Copilot auto | não medido | | | | fora do plano Claude |
| **Total Claude** | | 109 | | | | **US$ 4,79** |

**Correção (2026-12-02, na execução):** a primeira medição deu US$ 11,85 porque contava cada resposta várias
vezes: o Claude Code grava uma linha por bloco da resposta, todas com o mesmo id e o mesmo uso. O script
`tools/medir-tokens-openbot.py` deduplica por id. As proporções não mudam: 98% do custo vem dos dois agentes em
Opus. E toda escrita de cache foi com TTL de 1 h (2x o preço de entrada), não de 5 min.

O que os números mostram:
- **98% do custo vem dos dois agentes em Opus.** O orquestrador gastou mais que o implementador: leu código
  (9 Read e 4 Grep) e ficou esperando com o contexto crescendo.
- **O Haiku em xhigh é barato.** O Haiku 5.5 custa US$ 0,10 por milhão de tokens de entrada e US$ 0,50 de
  saída, 40 vezes menos que o Opus. Corrijo o que eu disse antes: o xhigh do Haiku não é problema de custo.
  Se houver problema, é de qualidade, e isso a fase 6 mede.
- **Cada chamada começa com uns 30 mil tokens fixos.** Quase tudo é o prompt e as ferramentas do próprio
  Claude Code, que não controlamos. O Computer Use soma uns 1.500 caracteres de instruções; desligá-lo é
  ganho de segurança, não de token.
- **O que dá para cortar:** o modelo do Phoenix A e do Sagitário, o número de voltas, o contexto que cresce (o
  `AGENTS.md` do Sentinel tem 17 KB e fica no contexto de todo agente durante a tarefa inteira) e o fluxo
  completo de 4 agentes aplicado a mudanças triviais.

Preços de referência por milhão de tokens: Opus 5.5 US$ 4 entrada, US$ 20 saída e US$ 0,20 cache lido;
Sonnet 5.5 US$ 2, US$ 10 e US$ 0,10; Haiku 5.5 US$ 0,10 e US$ 0,50.

## 3. Arquitetura alvo: onde cada coisa mora

| O quê | Fonte (vault, git) | Como chega ao agente | Quando entra no contexto |
|---|---|---|---|
| Descrição curta (quem sou, quando me chamar) | `agente/openbot/<agente>/descricao.md` | colada no perfil do OpenBot | prompt do sistema do próprio agente e lista do time do Phoenix A |
| Instruções completas | `agente/openbot/_comum.md` + `agente/openbot/<agente>/instrucoes.md` | o script gera o `AGENTS.md` no workspace do agente | 1ª mensagem da conversa e de novo só se o arquivo mudar |
| Skills técnicas | `Skills/dev/*.md` (com `description` no frontmatter) | o script copia para `.claude/skills/` e `.agents/skills/` do agente, só as da matriz | só nome e descrição até o agente usar |
| Perfil do projeto | `AGENTS.md` do repositório (ex.: Sentinel) | o agente lê no início da tarefa | durante a tarefa |
| Fatos curtos e estáveis do agente | memória nativa do OpenBot | automático | toda conversa (até 8 KB) |
| Decisões, ADRs, aprendizado | `ADRs/` e `agente/memoria/` no vault | MCP `obsidian` nativo, sob demanda | só quando consultado |

Testado em 2026-12-02 com a Lunna: o `AGENTS.md` do workspace é o item "Instruções" do perfil. Chega
inteiro, com 5,8 mil caracteres e sem o limite de 2000, e é reenviado inteiro quando muda. A Descrição vai no
prompt do sistema.

Fluxo de mudança: editar no vault → commit → rodar `publicar-openbot` **entre tarefas**. Uma edição no meio
de uma tarefa reenvia o arquivo inteiro para a conversa.

Exemplo completo: Sagitário A.

```
FONTE (vault, git, só aqui se edita)            CÓPIA PUBLICADA (gerada pelo script, nunca editar)
Obsidian-LD/                                     OpenBot/Agents/agent-79a01167.../
  agente/openbot/_comum.md        ─┐               AGENTS.md  (= _comum.md + instrucoes.md)
  agente/openbot/sagitario-a/      ├─ script ─▶     .claude/skills/skill-layers/SKILL.md
    instrucoes.md                 ─┘               .claude/skills/skill-back/SKILL.md
    descricao.md  ─ colada à mão no perfil          .claude/skills/skill-dto-filler/SKILL.md  ...
  Skills/dev/skill-layers.md      ─ script ─▶     .agents/skills/...  (mesmas skills, para outros provedores)
  Skills/dev/skill-back.md        ─ script ─▶
```

As instruções citam as skills pelo nome e pelo momento de uso, sem copiar o conteúdo. Trecho do
`instrucoes.md` do Sagitário A:

```
## Skills (já instaladas na sua lista; não procure no Obsidian)
- skill-layers: obrigatória antes de criar ou alterar qualquer fluxo backend.
- skill-back: ao mexer em query, índice ou desempenho de banco.
- skill-dto-filler: ao preencher DTO ou FormRequest.
- skill-secur: ao tratar entrada do usuário ou autenticação.
- skill-infra: ao criar variável de ambiente nova.
```

Há dois arquivos com o mesmo nome e papéis diferentes:
- **`AGENTS.md` do agente** (em `OpenBot/Agents/<id>/`): quem ele é e como trabalha. O OpenBot injeta sozinho.
- **`AGENTS.md` do projeto** (em `sentinel/`): stack, branch e padrões daquele projeto. O agente lê no início
  de cada tarefa.

A confirmar na F3: que o Claude Code lista as skills copiadas pelo script, e não só as instaladas pelo
OpenBot, e que o OpenBot não apaga essas cópias. Plano B: publicar pela biblioteca de skills do OpenBot,
com a mesma fonte no vault.

Estrutura no vault:

```
agente/openbot/
  _comum.md                    regras de todo agente de dev: git, comandos proibidos, autonomia, relatório
  phoenix-a/descricao.md         até 400 caracteres
  phoenix-a/instrucoes.md
  sirius/ ... rigel/           mesmo par de arquivos por agente
  matriz-skills.json           agente -> skills instaladas
Skills/dev/*.md                skills atuais, com "description:" acrescentado no frontmatter
tools/publicar-openbot.py      publica no OpenBot (sem dependências, Python 3.11)
tools/medir-tokens-openbot.py  mede uso por agente e por tarefa
tools/openbot-agentes.local.json   nome -> pasta do workspace NESTE computador (fora do git)
```

O mapa nome → workspace fica fora do git porque os ids mudam de computador para computador, e você já
pensou em instalar o time num segundo PC.

## 4. Agentes: papel, modelo e esforço

| Agente | Hoje | Proposta | Por quê |
|---|---|---|---|
| Phoenix A | Opus 5.5 · high | **Sonnet 5.5 · high** | Triagem, critério de aceite e roteamento. Deixa de ler código, o que reduz o trabalho dele. Corta pela metade o agente que mais gastou. Se a triagem piorar, volta para Opus 5.5 · medium. |
| Sirius | Opus 5.5 · high | **Opus 5.5 · high** (mantém) | Roda raramente e só em mudança estrutural, onde um erro custa caro. |
| Sagitário A | Opus 5.5 · high | **Sonnet 5.5 · high** | O Sonnet 5.5 é a linha indicada para codificação do dia a dia. O trabalho difícil das mudanças estruturais vem no plano do Sirius, que fica em Opus. Na fase 6, testar medium. |
| Bellatrix | Haiku 5.5 · xhigh | **Sonnet 5.5 · medium** | Front-end (Blade, Vue com tipos, acessibilidade) pede mais julgamento que o Haiku entrega. Ainda custa metade do Opus. |
| Alfa Centauri | Haiku 5.5 · xhigh | **Haiku 5.5 · xhigh** (mantém) | Custo irrisório (US$ 0,27 por tarefa). Troca só se falhar na calibração. |
| Vega | Haiku 5.5 · xhigh | **Haiku 5.5 · xhigh** (mantém) | Trabalho mecânico e preciso, que roda pouco. |
| Rigel | Copilot · auto | **Copilot · modelo fixo, o mais forte da lista** | Último portão de qualidade não pode rodar num modelo imprevisível. No Copilot não gasta o plano Claude. De preferência uma família diferente da do implementador, para pegar outro tipo de erro. Se falhar na calibração: Opus 5.5 · medium. |
| Lunna, Betelgeuse | | sem mudança | Fora do escopo. |

Estimativa: só a troca de modelo do Phoenix A e do Sagitário leva a tarefa de referência de US$ 4,79 para cerca
de US$ 2,50. O resto do corte vem das seções 5 e 6.

## 5. Fluxo proporcional ao risco

Hoje toda mudança passa por 4 agentes. Proposta de três níveis, que o Phoenix A decide na triagem:

| Nível | Quando | Fluxo |
|---|---|---|
| **N0 Trivial** | texto ou cópia, configuração sem lógica, renomear algo local; nada de comportamento testável muda | Sagitário A (ou Bellatrix) implementa, roda `php -l` e os testes existentes do que tocou → resumo. Sem Alfa e sem Rigel. |
| **N1 Padrão** | muda comportamento, sem gatilho G1/G2/G3 | implementador → Alfa Centauri → [Vega, se mudou contrato de API] → Rigel → resumo |
| **N2 Estrutural** | gatilho G1 banco, G2 criação complexa ou G3 refatoração | Sirius → sua aprovação → passos → Alfa → [Vega] → Rigel → resumo |

Regras de economia que entram no `_comum.md` e nas instruções do Phoenix A:
- **O Phoenix A não lê código nem roda comandos.** Monta a tarefa a partir do pedido e da seção "Perfil do
  projeto". Quem precisa explorar o código é o implementador ou o Sirius.
- **Mensagens entre agentes:** o que mudou, arquivos, hash e evidência. Nunca colar arquivo ou diff inteiro.
- **Na volta de correção,** o Alfa roda só os testes afetados e o Rigel revisa só o delta. Continua o máximo
  de 2 voltas.
- **O Alfa roda primeiro os testes afetados** e a suíte inteira uma vez no final.
- **Skills:** usar só as instaladas. Não buscar skill no Obsidian. Não carregar skill em tarefa mecânica.

## 6. Skills

Matriz de instalação (cada agente recebe só as suas, o que diminui a lista que entra no contexto):

| Skill | Sirius | Sagitário A | Bellatrix | Alfa | Vega | Rigel |
|---|---|---|---|---|---|---|
| skill-planner | x | | | | | |
| skill-layers | x | x | | | | x |
| skill-back | x | x | | | | x |
| skill-dto-filler | | x | | | | |
| skill-secur | | x | | | | x |
| skill-infra | x | x | | | | x |
| skill-memory | x | | | | | |
| skill-front | | | x | | | x |
| skill-qa | | | | x | | x |
| skill-unit-tests | | | | x | | |
| skill-swagger-docs | | | | | x | x |
| skill-supabase (só se o perfil do projeto indicar Supabase) | x | x | | x | | |

O Phoenix A não recebe skills técnicas. Elas ficam com quem executa.

Antes de publicar:
1. Aplicar os ajustes **P1** já levantados em `ajustes-skills.md`:
   - a skill-qa impõe Pest;
   - há perguntas conversacionais que travam bot autônomo (skill-qa, skill-dto-filler, skill-secur);
   - a skill-swagger-docs tem a reescrita pronta em `skills-propostas/`;
   - a skill-infra sobe container sem pedir;
   - a skill-unit-tests não diz como trabalhar com PHPUnit;
   - a skill-planner usa o critério "> 3 arquivos" em vez dos gatilhos G1, G2 e G3.
2. Acrescentar `description:` no frontmatter de cada skill (até 300 caracteres, dizendo quando usar). O
   caminho dos arquivos não muda, então o que o Claude Code usa continua funcionando.
3. Tirar das skills publicadas as referências a `obsidian-brain-mcp`, `read_section`, `search_brain`,
   `brain_status` e `.agent-skills/`.
4. Desligar o **"skill learning" automático** no OpenBot, para nenhuma skill nascer fora do git.

## 7. Memória

- **Memória nativa:** só fatos curtos e estáveis sobre o trabalho do próprio agente. Limpar das 17 atuais as
  que duplicam ou contradizem o `AGENTS.md`:
  - os caminhos e a branch do Sentinel, que contradizem "nunca use pasta fixa";
  - "a descrição é enviada a cada tarefa com limite de 2000", que ficou desatualizada.
- **Revisão automática de memória:** passar de 20 para 40 turnos. É configuração do computador inteiro e
  consome tokens em segundo plano.
- **Obsidian:**
  - decisões e ADRs ficam em `ADRs/`;
  - aprendizado de tarefa fica em `agente/memoria/AAAA-MM-DD-<tema>.md`;
  - só o Phoenix A grava, só nessa pasta e só criando nota nova, nunca editando ou apagando;
  - os outros agentes não usam as ferramentas de escrita.
- **Git do vault:** hoje ninguém comita o que um agente grava (não há plugin de git no Obsidian). Proposta:
  você comita, ou eu comito quando você pedir.
- **Perfil do projeto:** fica no `AGENTS.md` do repositório, seções "Perfil do projeto" e "Pendências
  conhecidas".

## 8. Obsidian e obsidian_brain

- **No OpenBot:**
  - sai toda referência ao `obsidian-brain-mcp`;
  - fica só o MCP `obsidian` nativo, para consultar ADRs e para o Phoenix A gravar memória;
  - instruções e skills deixam de depender do Obsidian aberto.
- **Fora do OpenBot:** os agentes `audit-code` e `refactor-code` do Claude Code, o plugin e as pastas
  `mcp-server/`, `plugin/` e `mcp-config/` do vault. Lá o MCP funciona e não custa nada ao OpenBot.
  Recomendo manter por ora e decidir à parte.

## 9. Segurança e configurações do OpenBot

| Item | Hoje | Proposta |
|---|---|---|
| Computer Use | ligado nos 9 | desligado nos 7 de dev |
| Acesso | full em todos | mantém (a autonomia depende disso) |
| Proteção real no git | só texto no prompt | hooks locais no clone do Sentinel: `pre-push` bloqueia push e `pre-commit` bloqueia commit na `main`. Você passa por cima com `--no-verify`. |
| Skill learning | automático | desligado |
| Cache do prompt | a configuração diz 5 min, mas as transcrições mostram escrita com TTL de 1 h | nada a testar; conferir na F6 se o custo de escrita cai com o Phoenix A sem ler código |
| OpenCode "preferido" | grátis, sem conta | conferir se algum agente cai nele como reserva |
| Codex | com erro | corrigir só se for usar |
| Chave do Obsidian (Local REST API) | gravada em texto puro no banco do OpenBot | opcional: gerar uma nova e atualizar no OpenBot |

## 10. Limpeza de duplicatas

Depois que o vault tiver a estrutura nova:
- `agent_workspaces/openbot-agents/`: rascunhos. O que servir vai para o vault; a pasta é arquivada.
- `OpenBot/Shared/instrucoes-base-agentes.md`: obsoleto, apagar.
- `sentinel/bootstrap/ton-618.md`: sobra antiga, ignorada pelo git, que cita `.agent-skills/`. Apagar.
- `agente/openbot/bot-*.md` no vault: substituídos pela estrutura nova.
- `AGENTS.md` do Sentinel, de 17 KB para cerca de 8 KB:
  - sair: "Obsidian Brain", "Quando consultar o Brain", "Quando NÃO consultar o Brain" e "Agentes", que
    repetem o que está no vault;
  - ficar: "Perfil do projeto", "Padrões inegociáveis", "Pendências" e o essencial dos comandos.

## 11. Fases de execução

| Fase | O que | Quem | Resultado verificável |
|---|---|---|---|
| F0 | Segurança e linha de base: desligar Computer Use dos 7 de dev, desligar skill learning, guardar a medição da seção 2 | você na interface (ou eu, com sua permissão) | configurações conferidas nas telas |
| F1 | Vault: `_comum.md`, `descricao.md` e `instrucoes.md` por agente. Inclui Bellatrix alinhada ao time, Lunna e Betelgeuse avisados no Phoenix A, níveis N0/N1/N2, sem obsidian-brain. Este plano vai para `Plans/`. | eu | arquivos no vault; descrições com até 400 caracteres |
| F2 | Skills: ajustes P1 e `description` no frontmatter | eu | diff no vault |
| F3 | Scripts `publicar-openbot.py` (com `--dry-run` e `--check`, que acusa quem editou pela interface) e `medir-tokens-openbot.py`; primeira publicação | eu | `AGENTS.md` e skills em cada workspace; relatório de tamanhos |
| F4 | Descrições curtas e modelos/esforço da seção 4 | você na interface (ou eu) | perfis conferidos |
| F5 | Memórias nativas, limpeza da seção 10, `AGENTS.md` do Sentinel enxuto, hooks do git | eu; o commit no Sentinel é seu | memórias revisadas; arquivos removidos |
| F6 | Validação (ver abaixo) | eu disparo, você acompanha | números contra a linha de base |
| F7 | ADR no vault com as decisões finais e commit no vault | eu escrevo, você comita | ADR no git |

Validação (F6):
1. **Injeção:** cada agente responde, sem ferramentas, quais regras e skills tem. Inclui o Rigel no Copilot,
   que ainda não foi testado.
2. **Calibração:** branch descartável com 3 bugs plantados (lógica, segurança e teste faltando), passando pelo
   fluxo N1. O Rigel precisa achar os 3 e os testes do Alfa precisam pegar o de lógica.
3. **Custo:** uma tarefa do tamanho da legenda, medida contra a linha de base. A meta é pelo menos 50% de corte.
4. **Cache de 1 h:** dispensado. As transcrições mostram que o cache já é gravado com TTL de 1 h.
5. **Conversa contínua:** conferir se tarefas seguidas se acumulam na mesma conversa do agente. Se sim,
   avaliar começar conversa nova por tarefa.

Regras de execução: nada de push; commit no vault e no Sentinel só com sua ordem; cada fase termina com o
resultado verificável antes da próxima.

## 12. Decisões que preciso de você

1. **Níveis N0/N1/N2:** aceita o N0 sem Alfa e sem Rigel, com o implementador rodando os testes existentes do
   que tocou? Isso muda a regra atual de que "testes são do Alfa". Recomendo sim.
2. **Modelos:** Phoenix A e Sagitário para Sonnet 5.5, Bellatrix para Sonnet 5.5. Recomendo sim, com volta para Opus
   se a calibração falhar.
3. **Rigel:** quais modelos o Copilot oferece na lista? Escolho o mais forte de família diferente.
4. **Memória no Obsidian:** só o Phoenix A grava em `agente/memoria/`? E o commit do vault é seu ou meu (quando você
   pedir)?
5. **Hooks no clone do Sentinel:** colocar `pre-push` e `pre-commit`?
6. **obsidian_brain no Claude Code:** manter por ora (recomendo) ou aposentar junto?
7. **Configurações na interface (F0 e F4):** você faz ou eu faço com o Computer Use?

## 13. Execução (2026-12-02)

Feito:
- **F1:** `agente/openbot/_comum.md`, `<agente>/instrucoes.md` e `<agente>/descricao.md` (329 a 364 caracteres)
  para os 7 agentes; `matriz-skills.json`. As notas `bot-*.md` saíram (recuperáveis pelo git). O Sirius ganhou
  a skill-secur, que as instruções antigas já citavam.
- **F2:** ajustes P1 e `description:` nas 12 skills publicadas; skill-planner reescrita com G1/G2/G3; apêndice
  Pest → PHPUnit e regra do banco de teste na skill-unit-tests. Os snippets de `Docks/code-snippets/` vão junto
  da skill-layers publicada (pasta `referencias/`), então nenhum agente precisa do Obsidian para usar skill.
- **F3:** `tools/publicar-openbot.py` e `tools/medir-tokens-openbot.py`; mapa local em
  `tools/openbot-agentes.local.json` (fora do git, com `.example`). Primeira publicação feita.
- **Teste de injeção:** a Vega (Claude) recebeu o `AGENTS.md` inteiro e a skill na lista, conferido na
  transcrição. O Rigel (Copilot, modelo "Auto") recebeu as 7 skills e citou um trecho que só existe nas
  instruções novas, mas disse não conhecer o Phoenix A: resultado inconclusivo, repetir com modelo fixo.
- **F5 (parte):** `AGENTS.md` do Sentinel de 17,4 KB para 13,8 KB (as seções do Brain foram para o `CLAUDE.md`,
  que só o Claude Code lê; a tabela de agentes saiu; a Bellatrix entrou em "Commit pelos bots"). Mantive o
  "Mapa rápido" porque poupa exploração. Hooks `pre-push` e `pre-commit` no clone do Sentinel; o push do
  `origin` já estava desativado (`DISABLED`).
- **Limpeza:** rascunhos arquivados em `agent_workspaces/_arquivo/2026-12-02-openbot-antigo/`.

Falta (manual, na interface do OpenBot): renomear TON-618 para Phoenix A; colar as descrições; modelos e
esforço da seção 4; Computer Use desligado nos 7; skill learning desligado; revisão de memória em 40; limpar as
memórias nativas; escolher o modelo fixo do Rigel. Depois: commits no vault e no Sentinel, e a F6.
