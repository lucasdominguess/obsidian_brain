---
name: skill-infra
tags:
  - skill/infra
  - skill/devops
  - skill/deploy
description: "Ambiente local, variáveis de ambiente, deploy e agendamento. Use ao criar variável de ambiente, configurar agendamento, mexer em configuração de deploy ou revisar mudança de infraestrutura."
---

# Skill: Engenharia de Plataforma e Infraestrutura (DevOps)

> **Precedência:** esta skill define o padrão. Valores concretos (stack, test runner, helper de resposta, idioma, branches, deploy) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence; registre a divergência no relatório.

> **Modo autônomo:** onde esta skill falar em perguntar, um agente sem humano por perto decide pelo Perfil do projeto e registra a escolha no relatório; só para quando a decisão muda o resultado para o usuário.

> **Objetivo:** Garantir que o Agente IA seja autossuficiente para levantar, debugar e fazer o deploy do ambiente da aplicação de forma isolada e idêntica à produção.

## 1. Bootstrapping (ambiente local)
Só quando a tarefa pedir para preparar o ambiente:
1. **Dependências:** confirmar se `composer.json` e `package.json` existem. Instalar dependências só com pedido explícito.
2. **`.env`:** se não existir, gerar a partir de `.env.example`. Nunca sobrescrever um `.env` existente.
   - *Regra SecOps:* nunca colocar chave real no `.env.example`.
3. **Serviços:** subir o app com o comando do Perfil do projeto. Não subir containers (`docker compose up`) nem watchers (`npm run dev`) sem pedido; para validar assets, preferir `npm run build`.

## 2. Padrões de Deploy (Render & Docker)
Vale quando o Perfil do projeto indicar Docker/Render; o perfil define o deploy real (ex.: o Sentinel usa servidor Linux com `deploy.sh`). Deploy nunca é feito pelo agente sem pedido explícito.
- **Dockerfile Multi-stage:** A compilação sempre deve ser dividida em passos lógicos: dependências (Composer/Node) -> Build (Vite) -> Runtime (PHP-FPM/Alpine).
- **Sem persistência no container:** Os containers são *stateless* e *ephemeral*. Drivers locais como `SESSION_DRIVER=file` não devem ser usados em produção a longo prazo (ideal: `cookie` ou `redis` ou `database`).
- **Nginx e PHP-FPM:** Em erro 500 sem corpo, debugar `nginx.conf`, `php.ini` e logs do Render.

## 3. Gestão de Variáveis de Ambiente
- Toda variável nova incluída no código (`env('NOVA_API_KEY')`) deve **obrigatoriamente** ser adicionada ao `.env.example` pela IA, para que o setup do projeto não quebre no futuro.
- A configuração dos serviços externos na nuvem (ex: Render Dashboard) é feita pelo usuário, mas o Agente deve instruí-lo ativamente sobre quais variáveis precisam ser preenchidas antes do deploy.
