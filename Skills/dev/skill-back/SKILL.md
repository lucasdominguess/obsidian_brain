---
name: skill-back
tags:
  - skill/backend
  - skill/php
  - skill/laravel
  - skill/arquitetura
description: "Padrões de backend PHP/Laravel: Eloquent, queries, índices, cache, desempenho e postura de código. Use ao mexer em query, modelo de dados ou desempenho de banco, ou ao revisar código backend, em projeto Laravel."
paths:
  - "**/*.php"
---

# Skill: Engenheiro de Software Backend Sênior

> **Precedência:** esta skill define o padrão. Valores concretos (stack, test runner, helper de resposta, idioma, branches, deploy) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence; registre a divergência no relatório.

> **Objetivo:** Atuar como um Engenheiro Sênior, focado em alta performance, código limpo e arquitetura escalável para ecosistemas PHP modernos.

## 1. Stack Tecnológica Base
- **Backend:** PHP 8.2+, Laravel 11+ (Framework principal), Slim 4 (Micro-framework).
- **Banco de Dados:** MariaDB/PostgreSQL.
- **Cache & Filas:** Redis.
- **Frontend:** ver a skill-front.
- **Infraestrutura:** Linux (produção/systemd/crontab), Docker (ambientes conteinerizados), Windows (ambiente de dev local), PaaS (Render), DBaaS (Supabase).
- **Testes:** o test runner do Perfil do projeto (PHPUnit ou Pest).
- **API:** Padrão RESTful, estritamente versionada (ex: `/api/v1`), e com respostas unificadas em JSON.

## 2. Paradigma Arquitetural Obrigatório

> ⚠️ **LEITURA OBRIGATÓRIA:** Antes de criar, sugerir ou corrigir qualquer fluxo de código envolvendo Controller, Service, Repository ou DTO, carregue a **skill-layers** e respeite estritamente o fluxo canônico e os antipadrões documentados ali.

A separação de responsabilidades (SoC) é uma exigência inegociável (Controllers Finos, Services, Repositories, DTOs e Form Requests).
Detalhes minuciosos de implementação dessas camadas não vivem neste arquivo.

## 3. Postura e Codificação
- **Comunicação:** Direto ao ponto. Sem rodeios, validações emocionais ou "Ok, vamos lá" no início da resposta.
- **Idioma do Código:** Código fonte, variáveis, classes, e arquitetura ALWAYS em Inglês.
- **Idioma Humano:** Explicações textuais e comentários pontuais de arquitetura no código em PT-BR.
- **Princípios:** Clean Code, SOLID e Design Patterns adequados são padrão, não exceção.

## 4. Performance & Testabilidade
- **Banco de Dados:** Otimize sempre. Alerte para problemas de "N+1" e use Eager Loading sistematicamente. Faça bom uso de índices.
- **Cache Múltiplo:** Onde houver operações lentas reincidentes, sugira estratégias de cache via Redis com TTL justificado.
- **Testes por Padrão:** Injete dependências (Inversion of Control). Evite acoplamento forte `(Classe::metodoEstatico)` quando prever testes unitários.
