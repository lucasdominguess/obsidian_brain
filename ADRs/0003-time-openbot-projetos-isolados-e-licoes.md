# ADR 0003: Time do OpenBot com projetos isolados, conversa por tarefa e lições com triagem

**Data:** 2026-12-10
**Status:** Aceito; pastas e publicação reorganizadas e modelo no Claude Code definido pelo [[0004-vault-neutro-com-publicacao-por-destino]]
**Projeto:** time de agentes do OpenBot (todos os agentes de `agente/openbot/`)
**Relacionado:** [[0002-time-openbot-fonte-unica-no-vault]] (este ADR substitui a parte "Modelos por papel" e a gravação
de notas em `agente/memoria/`)

## 1. O Contexto e o Problema

Medição de 02/12 a 09/12/2026 (banco do OpenBot e transcrições): US$ 59,20 em 1.094 turnos, 44% no Phoenix A. O
Phoenix usou uma única conversa a semana inteira, com mediana de 195 mil a 319 mil tokens de contexto por chamada; 10
retomadas depois de mais de 1 hora parado regravaram 1,94 milhão de tokens de cache. Houve 10 voltas ao implementador
por achados "aprovado com ressalvas" sem bloqueante, e o UY Scuti foi chamado em paralelo com o QA 6 vezes.

Memória: das 58 memórias nativas, só 6 eram úteis; o resto era estado de tarefa, cópia do `AGENTS.md` do projeto,
fato obsoleto ou dado pessoal. A pasta `agente/memoria/` nunca foi criada. O skill learning criou uma skill fora do
vault, no agente errado. Os modelos foram trocados várias vezes por limite de uso, então o modelo fixo por papel do
ADR 0002 não se sustentou. As instruções citavam um projeto e uma stack (Laravel), e o trabalho da semana foi em outra.

## 2. A Decisão

- **Projetos isolados.** Cada projeto do time é uma pasta própria numa raiz de projetos (ex.:
  `C:\caminho\agent_workspaces\<projeto>`). A raiz fica em `agente/openbot/phoenix-a/projetos.local.md`, fora do git. O
  usuário diz o projeto em cada pedido e puxa depois para o repositório dele o que quiser aproveitar.
- **Planos e relatórios no projeto**, em `plans/`, que fica no `.gitignore`. O UY Scuti salva em `plans/seguranca/` e
  o Alnitak em `plans/auditoria/`. Projeto novo nasce pelo Sirius, com `AGENTS.md` do modelo
  `Docks/templates/AGENTS.md.template` (anexo da skill-planner).
- **Instruções sem projeto.** Stack, test runner e comandos de validação vêm só do "Perfil do projeto". Skills de
  PHP/Laravel só valem quando o Perfil indica essa stack.
- **Uma tarefa por conversa**, e uma conversa por fase em plano N2 longo. O estado da tarefa mora no plano.
- **Modelo e provedor de cada agente são escolha do usuário**, na interface, conforme limite de uso e complexidade.
  Nenhuma instrução cita modelo.
- **Ressalvas no fim.** Só o que bloqueia volta na hora; as ressalvas viram uma rodada única antes do resumo final.
  O UY Scuti entra depois do QA, nunca em paralelo; em N2, uma vez por fase. Decisões do usuário entram no plano pelo
  Phoenix (seção "Decisões"), sem acionar o Sirius.
- **Memória e aprendizado.** Memória nativa só para preferência estável do usuário. Revisão automática de memória e
  skill learning desligados. No lugar de `agente/memoria/`: cada relatório pode fechar com uma linha `Lição:`, o
  Phoenix junta as lições no resumo, e o usuário faz a triagem semanal (lição repetida 2 vezes ou que custou uma volta).
  A lição aprovada vira regra no lugar certo (`_comum.md`, instrução, skill, `AGENTS.md` do projeto ou ADR); o Claude
  Code edita, commita e roda `tools/publicar-openbot.py` depois do "aprovado" do usuário, nunca com push.
- **Phoenix sem o bloco comum** (`"comum": null`): ele não programa nem usa git; as poucas regras que valem para ele
  estão nas instruções dele. `AGENTS.md` do Phoenix: de 14,9 KB para 8,8 KB.
- **`publicar-openbot.py --check`** passa a acusar skill sem marcador nenhum (nem do vault, nem do OpenBot).

## 3. As Consequências (Trade-offs)

- **Positivas:** contexto do Phoenix deixa de crescer por dias; menos voltas e revarreduras; o que um agente aprende
  passa por triagem e chega ao vault versionado; as instruções servem a qualquer stack.
- **Negativas:** perde-se a captura automática de preferências (era 6 em 44); o aprendizado depende da triagem
  semanal; abrir conversa nova é hábito do usuário; ressalvas ficam no código até o fim da tarefa.
- **Como medir:** comparar as próximas tarefas com o banner N1 (US$ 3,19, 55% no Phoenix) e o Pulsar N2 (US$ 1,72 por
  passo). Meta: Phoenix com no máximo 25% do custo de cada tarefa.
