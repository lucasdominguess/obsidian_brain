---
name: skill-memory
tags:
  - skill/memory
  - skill/architecture
  - skill/documentation
description: "Quando e como registrar um ADR (Architecture Decision Record) e consultar ADRs antes de desfazer um padrão. Use quando uma decisão arquitetural durável for tomada ou proposta."
---

# Skill: Gestao de Memoria Arquitetural (ADRs)

> **Objetivo:** Evitar a perda de contexto tecnico com o passar do tempo e da rotacao de chats. O agente usara esta skill para consolidar decisoes importantes em registros duraveis.

## 1. O que e um ADR?

Architecture Decision Record e um documento curto criado quando o time ou o agente resolve um problema cronico ou estabelece um padrao que afeta multiplos arquivos.

## 2. Gatilhos de automacao

Sempre que uma das situacoes abaixo ocorrer, o agente deve propor ou criar um ADR:

- Mudanca brusca de stack.
- Descoberta de bug critico de versao depois de troubleshooting.
- Introducao de nova biblioteca base.
- Decisao que afeta multiplos projetos, agentes ou workflows.
- Mudanca no fluxo do time de agentes ou nas skills.

## 3. Onde salvar

ADR de projeto fica no repositorio do projeto, numerado, na pasta que o Perfil do projeto indicar (sem indicacao, `docs/adr/`). ADR sobre o proprio time de agentes fica em `ADRs/` do vault. Agente que nao grava o ADR propoe o texto no plano ou no relatorio.

Exemplo:

```text
docs/adr/0001-nome-da-decisao.md
```

## 4. Template obrigatorio

```markdown
# ADR [00X]: Titulo da Decisao
**Data:** AAAA-MM-DD
**Status:** Aceito / Proposto / Descontinuado

## 1. O Contexto e o Problema
Descreva rapidamente o erro, limite tecnologico ou gargalo de arquitetura que exigiu intervencao.

## 2. A Decisao
Qual foi a solucao tecnica adotada e por que ela venceu outras alternativas?

## 3. As Consequencias (Trade-offs)
Impacto positivo e negativo da decisao.
```

## 5. Retencao ativa

Antes de sugerir desfazer um padrao estabelecido ou reverter codigo que parece fora do lugar, o agente deve ler os ADRs do projeto (pasta do Perfil; sem indicacao, `docs/adr/`) para verificar se aquilo foi uma decisao arquitetural documentada.
