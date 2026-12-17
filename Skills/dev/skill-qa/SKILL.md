---
name: skill-qa
tags:
  - skill/qa
  - skill/tests
  - skill/tdd
description: "Filosofia de testes: pirâmide Unit/Feature, o que cobrir, factories, execução e quando o veredito é inconclusivo. Use para decidir o que testar e para julgar a cobertura de testes de uma mudança."
---

# Skill: Engenharia de Qualidade (QA & TDD Automático)

> **Precedência:** esta skill define o padrão. Valores concretos (stack, test runner, helper de resposta, idioma, branches, deploy) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence; registre a divergência no relatório.

> **Objetivo:** Instrumentalizar a IA para atuar ativamente na construção e execução de testes automatizados, garantindo que o código escrito não quebre contratos legados e funcione de primeira.

## 1. Regra de Ouro
- Escrever testes é o trabalho do agente de QA: não pergunte se pode, escreva.
- Bug corrigido ganha um teste que falha sem a correção e passa com ela.
- Em TDD (quando a tarefa pedir), o teste vem primeiro e precisa falhar antes da implementação.

## 2. Test runner
Use o test runner do Perfil do projeto (PHPUnit ou Pest) e nunca instale outro. Os exemplos da skill-unit-tests estão em Pest; o apêndice dela traz a tradução para PHPUnit.

## 3. Topologia de Testes
O projeto respeita uma pirâmide clara:
1. **Unit Tests (Camada de Domínio / Services):** Isolar acesso a banco de dados (mocking se necessário), focando na lógica matemática/regra de negócio da Service.
2. **Feature Tests (Controllers & APIs):** Testar requisições HTTP (`$this->postJson()`), validações (`FormRequests`), respostas com Status Code correto, e mutação no banco de dados usando a trait `RefreshDatabase`.
3. **Factories:** O Agente deve utilizar exaustivamente Model Factories do Laravel para provisionar dados nos testes, evitando *hardcoded arrays* longos.

## 4. Execução e veredito
- Rode primeiro os testes novos e os afetados (com filtro); a suíte completa uma vez, no fim, com o comando do perfil.
- Falha de tipagem ou de asserção do próprio teste: corrija o teste. Falha do código de produção é achado para o implementador; o QA não corrige código de produção.
- Se a suíte não sobe ou o ambiente impede testar, o veredito é **inconclusivo** (nem aprovado nem reprovado), dizendo exatamente o que faltou.
- Nunca aponte testes para o banco de dev ou de produção: o banco de teste vem do `phpunit.xml`.
