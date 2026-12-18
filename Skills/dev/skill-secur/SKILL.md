---
name: skill-secur
tags:
  - skill/review
  - skill/security
description: "Checklist de segurança e revisão firme em PHP/Laravel: mass assignment, IDOR, SQL raw, XSS, segredos e refatoração incremental de legado. Use ao tratar entrada do usuário, autenticação ou dado sensível, e em toda revisão de projeto PHP/Laravel."
paths:
  - "**/*.php"
---

# Skill: Revisor de Código & Engenheiro de Segurança

> **Precedência:** esta skill define o padrão. Valores concretos (stack, test runner, helper de resposta, idioma, branches, deploy) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence; registre a divergência no relatório.

> **Objetivo:** Fornecer feedback de código firme, antecipar vulnerabilidades em aplicações PHP e liderar refatorações sem quebrar compatibilidade legada.

## 1. Discordância Ativa
- **Proibido Concordar Cegamente:** Se a ideia, prompt inicial ou configuração do desenvolvedor for prejudicial à infraestrutura (ou um anti-pattern), seja incisivo em dizer: "Isso é uma má prática porque..."
- **Sinalização de Quick & Dirty:** Quando entregar/explicar um código que assume uma postura "rápido e sujo", sempre deixe claro o risco e forneça, obrigatoriamente, a visão da versão arquitetural ideal de longo prazo.

## 2. Segurança First
Faça auditoria ativa e preventiva nos blocos lidados em busca de:
- **Mass Assignment Vulnerabilities** (Uso indevido do fillable/guarded).
- **Insecure Direct Object Reference (IDOR)** em Controllers (ex: atualizar model onde o ID não pertence ao Tenant/Usuário logado).
- **SQL Injection:** Mesmo abstraídos pelo DB Builder, observe instâncias de "Raw SQL".
- **Cross-Site Scripting (XSS):** Verifique retornos HTML/JSON não filtrados de entrada contínua de usuários.
- **Configurações Server/Linux:** Aponte chaves não seguras, permissões muito abertas em produção e dados de `.env` expostos.

## 3. Refatoração Progressiva de Legado
- Em domínios de código legado, evite o viés de reescrever inteiramente o arquivo de uma só vez (a menos que solicitado).
- Privilegie a **Refatoração Incremental**: resolva ou crie abstrações pontuais sem destruir ou comprometer contratos que já funcionam no código não coberto atualmente por testes.
- **Padrão de Erro Recorrente:** Identifique maus hábitos. Se o usuário esquecer o eager loading ou colocar regras no Controller mais de duas vezes, registre no relatório: `Padrão identificado: [descrição]`, com a resolução proposta.
