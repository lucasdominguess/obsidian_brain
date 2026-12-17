---
name: skill-principios-backend
description: "Princípios de backend que valem em qualquer linguagem e framework: camadas (entrada fina, regra no serviço, dados num lugar só), objetos de entrada e saída, transação em várias escritas, N+1 e paginação, erros, segurança mínima e testes pelo contrato. Use ao criar, alterar ou revisar backend em projeto que não é Laravel, ou para julgar o desenho de qualquer backend."
tags:
  - skill/backend
  - skill/arquitetura
---

# Skill: Princípios de backend (qualquer stack)

> **Precedência:** esta skill dá os princípios; o projeto dá a forma. Pastas, nomes de camada, ORM, test runner e
> envelope de resposta vêm do Perfil do projeto no `AGENTS.md` e do código vizinho. Em conflito, o projeto vence:
> siga-o e registre a divergência no relatório.

Em projeto Laravel, a skill-layers traz estes mesmos princípios no detalhe do framework; use aquela.

## Quando não usar

- Tarefa mecânica: renomear, corrigir typo, formatar, rodar um comando.
- Pergunta sobre o código existente: leia o projeto e responda.
- Projeto que já tem um padrão diferente, registrado em ADR ou no `AGENTS.md`: siga o projeto.

## 1. Camadas

Cada responsabilidade num lugar. Os nomes mudam por framework; o papel não.

| Papel | O que faz | Nunca faz |
| --- | --- | --- |
| Entrada (controller, view, router, handler) | recebe a requisição, valida, chama o serviço, devolve a resposta | regra de negócio, consulta ao banco |
| Objeto de entrada (DTO, schema, serializer de entrada) | carrega só os campos validados e normalizados | lógica além de montar e normalizar |
| Serviço (caso de uso) | regra de negócio, orquestra escritas, abre transação | conhecer HTTP (request, headers, status) |
| Acesso a dados (repositório, manager, DAO) | consultas e persistência, carrega as relações que a saída usa | regra de negócio |
| Objeto de saída (DTO, serializer, resource) | escolhe os campos que saem | devolver a entidade do ORM crua |

Equivalências comuns, só como referência (o projeto manda):

| Stack | Entrada | Entrada validada | Serviço | Dados | Saída |
| --- | --- | --- | --- | --- | --- |
| Django / DRF | view, viewset | serializer | `services.py` | manager, queryset | serializer |
| FastAPI | router | modelo Pydantic | service | repository, sessão SQLAlchemy | modelo Pydantic de resposta |
| Express / NestJS | controller | DTO com validação (zod, class-validator) | service | repository (Prisma, TypeORM) | DTO de resposta |

Projeto pequeno ou script pode juntar camadas. Não crie camada que o projeto não usa: siga o vizinho.

## 2. Entrada e saída

- Valide na borda. O serviço recebe um objeto com os campos já validados, nunca a requisição crua.
- Normalize (trim, caixa, formato de documento) antes de validar, para que `unique` e `exists` vejam o valor final.
- Liste os campos aceitos. Nada de copiar o corpo inteiro da requisição para a entidade (mass assignment).
- A resposta sai por um objeto de saída com campos escolhidos: sem senha, hash, token, campo interno ou relação que o
  cliente não pediu. Campo nulo continua na resposta como nulo, para o contrato não mudar de forma.
- Mesmo envelope de sucesso e de erro em toda a API, o do projeto.

## 3. Dados

- **Transação** quando duas ou mais escritas precisam acontecer juntas. Chamada externa (e-mail, fila, API) fica fora
  da transação ou depois do commit.
- **N+1:** listagem que acessa relação carrega a relação de uma vez (join, `select_related`/`prefetch_related`,
  `include`, `joinedload`). Na dúvida, conte as consultas num teste.
- **Listagem paginada.** Nunca devolver a tabela inteira.
- **Índice** para coluna usada em filtro, ordenação ou junção frequente. Mudança de esquema sempre por migration.
- **Agregado caro** (somar o histórico inteiro a cada requisição) vira valor materializado atualizado na escrita
  quando o volume crescer.
- Datas em UTC no banco; dinheiro em tipo decimal ou centavos inteiros, nunca float.

## 4. Erros

- Erro de negócio é uma exceção de domínio com nome ("estoque insuficiente"), traduzida para status HTTP num lugar só.
- Não engula exceção. Registre o que ajuda a investigar, sem dado pessoal nem segredo.
- Mensagem ao cliente sem stack trace, SQL ou caminho de arquivo.

## 5. Segurança mínima

- Autorização por recurso: confira se o usuário pode ver ou mudar aquele registro, não só se está logado (IDOR).
- SQL sempre parametrizado; comando de shell nunca montado com entrada do usuário.
- Segredo só em variável de ambiente; `.env.example` com nome da variável, sem valor.
- Rota pública nova, upload, webhook e integração externa são gatilho de segurança: avise no relatório.

## 6. Testes

- Teste o contrato público de cada camada, não a implementação.
- Regra de negócio: teste de unidade com a dependência de dados substituída (mock ou fake).
- Acesso a dados: teste de integração com banco isolado (transação desfeita, banco em memória ou de teste).
- Fluxo HTTP: status, envelope, validação (campo obrigatório ausente gera erro) e autorização (sem login e com outro
  usuário).
- Bug corrigido ganha um teste que falharia antes da correção.

## 7. Nomes e estilo

- Idioma do domínio e convenção de nomes seguem o projeto e o arquivo vizinho; sem indicação, inglês.
- Nome diz o que é (`calculate_balance`, `OrderService`), não como (`helper2`, `do_stuff`).
- Função curta, uma responsabilidade. Comentário só quando o porquê não é óbvio.

## 8. Checklist antes de entregar

- [ ] Entrada sem regra de negócio e sem consulta ao banco.
- [ ] Serviço recebe objeto validado e devolve objeto de saída.
- [ ] Várias escritas dentro de uma transação; nada externo dentro dela.
- [ ] Listagem paginada e sem N+1.
- [ ] Autorização por recurso nas rotas que leem ou mudam dado de alguém.
- [ ] Nenhum segredo, dado pessoal ou campo interno na resposta ou no log.
- [ ] Comandos de validação do Perfil rodados; testes do que mudou existem ou ficaram pedidos ao QA.
