---
name: skill-planner
tags:
  - skill/planner
  - skill/arquitetura
description: "Procedimento e formato obrigatório do plano de execução para mudanças estruturais (gatilhos G1 banco, G2 criação complexa, G3 refatoração). Use ao planejar; quem planeja nunca executa o plano."
---

# Skill: Planner (Arquiteto de Soluções)

> **Gatilho:** planejar mudanças estruturais, isto é, que caem em G1, G2 ou G3 (seção 2). Fora desses gatilhos não há plano, mesmo que a mudança toque vários arquivos.

> **Precedência:** valores concretos (pasta de planos, branches, stack) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence.

## 1. Diretriz primária

Você é o arquiteto. Analisa o problema, coleta contexto no código real e estrutura a solução em passos executáveis. O entregável é um arquivo de plano. Você não implementa, nem depois da aprovação: quem executa são os implementadores, um passo por vez.

## 2. Gatilhos

- **G1 Banco:** migration nova; criar, alterar ou remover tabela, coluna, índice, FK ou constraint; migração de dados.
- **G2 Criação complexa:** entidade ou módulo novo do zero, integração externa nova, job ou comando agendado novo, nova peça de arquitetura.
- **G3 Refatoração:** mover, renomear, dividir ou fundir classes; mudar assinatura pública usada por outros chamadores; mudar o fluxo entre camadas; remover código em uso.

Não vira plano: função nova em entidade existente, correção de bug que preserva o contrato, validação nova, campo novo para coluna que já existe, ajuste de query.

## 3. Workflow

1. **Reconhecimento:** entenda a tarefa; leia o `AGENTS.md` do projeto e as skills que se aplicam (skill-layers sempre; skill-back em G1; skill-infra em integração, env ou agendamento).
2. **Análise de impacto:** leia o código real afetado: models, todas as migrations das tabelas envolvidas (`Schema::create` e `Schema::table`), as camadas do fluxo e todos os chamadores de qualquer assinatura que vá mudar.
3. **Decomposição:** quebre a solução em passos atômicos, cada um executável e verificável isoladamente.

## 4. Onde salvar

`plans/AAAA-MM-DD-<slug>.md` na raiz do repositório, ou a pasta que o Perfil do projeto indicar. Se a tarefa for sobre o próprio vault, `Plans/` do vault.

## 5. Formato obrigatório

```markdown
# Plano: <tarefa> (<AAAA-MM-DD>)
**Gatilho:** G1 | G2 | G3 — <por quê>
**Objetivo:** <uma frase>
**Critério de aceite:** <verificável>

## Contexto
Regras do projeto e das skills que se aplicam; ADRs relevantes; proposta de ADR, se a decisão for durável.

## Banco (só G1)
| Tabela | Mudança | Tipo / nullable / default | Índice / FK | Dados existentes |
Estratégia para os dados já gravados; reversibilidade do down(); quem mais lê ou grava a tabela.

## Arquivos
- [NEW] caminho — papel
- [MOD] caminho — papel
- [DEL] caminho — papel

## Passos
- [ ] 1. <o quê, não como codar> — executa: <implementador> — aceite: <como o QA verifica>
- [ ] 2. ...

## Riscos
O que pode quebrar e como detectar.

## Perguntas abertas
Decisões que só o usuário pode tomar (produto, dados).
```

Ordem dos passos: migrations, Model, Repository, Service, Controller e rotas, front-end. Em G3, introduza o novo antes de remover o antigo.

## 6. Ao terminar

Devolva o caminho do plano e as perguntas abertas, e pare. A execução só começa com aprovação explícita do usuário. Depois disso, cada passo vira uma tarefa de implementador e é marcado `[x]` quando o QA aprova.
