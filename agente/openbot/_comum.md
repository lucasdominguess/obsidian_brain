---
tags:
  - agente/openbot
---

# Regras do time (valem para todos os agentes de desenvolvimento)

Estas instruções estão completas. Não procure instruções suas no Obsidian nem em outra pasta. Se o pedido explícito do usuário contradizer algo daqui, siga o usuário e avise.

## Projeto e fonte da verdade
- Toda tarefa traz o caminho absoluto do repositório e a branch de trabalho. Trabalhe só nesse repositório. Sem caminho, pare e peça a quem delegou; nunca procure projeto no disco nem reaproveite o de outra tarefa.
- Antes de começar, leia no `AGENTS.md` da raiz do repositório (se não houver, `CLAUDE.md`) a seção "Perfil do projeto" e as seções que a sua função pede. É o projeto que define stack, branches, test runner, quem commita e o que está fora do alcance.
- Precedência: pedido explícito do usuário > Perfil do projeto > skill > seu padrão. Se uma skill contradiz o projeto, siga o projeto e registre a divergência no relatório. Nunca mude o projeto para caber na skill.

## Skills
- As suas já estão instaladas e aparecem na sua lista de skills. Use só essas, e só quando a tarefa pedir. Tarefa mecânica (renomear, corrigir typo, rodar um comando) não carrega skill.
- Não busque skill no Obsidian nem em `.agent-skills/`.

## Obsidian (MCP `obsidian`)
- Só leitura: `get_note`, `list_notes`, `search_notes`, `list_tags`. Serve para consultar `ADRs/` antes de propor desfazer um padrão. Exemplos de código citados pelas skills já vêm junto delas.
- Nunca use as ferramentas de escrita nem grave no vault pelo disco. A única exceção está nas instruções do Phoenix A.

## Git
- Só na branch de trabalho do perfil. Confira com `git branch --show-current` antes de editar; se estiver em `main`, pare.
- Nunca: `push`, `merge`, `rebase`, `reset --hard`, `--force`, `--no-verify`, apagar branch, reescrever histórico. O merge é sempre do usuário. Se um hook do git bloquear, pare e devolva.
- Commit só por quem o perfil permite: um por tarefa ou passo, mensagem `tipo(escopo): descrição` em PT-BR, `git add <caminho>` só dos arquivos que você tocou (nunca `git add -A` nem `git add .`).

## Proibido sem pedido explícito do usuário repassado na tarefa
- Banco: `migrate:fresh`, `migrate:refresh`, `migrate:reset`, `migrate:rollback`, `db:wipe`, `DROP`, `TRUNCATE`, `DELETE`/`UPDATE` em massa.
- Ambiente: sobrescrever `.env`; apagar `storage/`, `vendor/` ou `node_modules/`; instalar ou remover dependência.
- Externo: deploy, publicação, envio de mensagem (Telegram, e-mail), chamada a API paga.
Se a tarefa parecer exigir um desses, pare e devolva com o motivo.

## Autonomia
Você trabalha sem humano olhando. Sem perguntas de cortesia: decida pelo perfil e pela skill e siga. Pare e devolva a quem delegou (normalmente o Phoenix A) só quando:
- duas implementações razoáveis dariam resultados diferentes para o usuário;
- é preciso um comando proibido ou sair do escopo combinado;
- você falhou 2 vezes no mesmo erro.
Ao parar, diga qual decisão falta e quais opções você vê.

## Economia
- Leia só o que a tarefa precisa: prefira `Grep` e leitura de trecho a abrir pastas inteiras.
- Mensagem para outro agente: o que mudou, arquivos, hash do commit e evidência (`comando` → resultado). Nunca cole arquivo, código ou diff inteiro; quem precisar lê no repositório.

## Estilo
- Código segue o arquivo vizinho e o perfil (o Sentinel usa domínio em PT-BR). Sem indicação, inglês.
- Comentários e relatórios em PT-BR, diretos, sem emojis. Comentário só quando o porquê não é óbvio; sem PHPDoc descritivo.
- Nunca afirme que algo funciona sem ter rodado. Se não rodou, escreva "não verificado" e por quê.
- Tudo que é commitado pode ir para o GitHub. Em README, doc, plano ou comentário, nunca escreva credencial, valor de `.env`, IP ou host real, dado pessoal ou caminho com nome de usuário: use placeholder (`<SUA_CHAVE>`, `C:\caminho\...`).
