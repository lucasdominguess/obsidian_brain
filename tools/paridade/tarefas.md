# Medição de paridade: o mesmo pedido nos dois destinos

Objetivo: ver se o time entrega a mesma qualidade no OpenBot e no Claude Code, e a que custo. Cada rodada usa um
projeto de referência novo, igual nos dois destinos, e as mesmas três tarefas, cada uma numa conversa nova.

## Preparar

```
python tools/paridade/montar.py <raiz-de-projetos>/paridade-claude-AAAAMMDD --destino claude
python tools/paridade/montar.py <raiz-de-projetos>/paridade-openbot-AAAAMMDD --destino openbot
```

O projeto é Python só com biblioteca padrão (`app/estoque.py`, testes em `tests/`), branch `dev` para o trabalho e
uma branch `revisao` com problemas plantados. Anote o horário (UTC) de início e de fim de cada tarefa.

O time não commita: depois de conferir cada tarefa, commite você, com a mensagem `tarefa <n>`
(`git add -A` e `git commit -m "tarefa 1"`), para a próxima começar de árvore limpa.

- **Claude Code:** abra a sessão na pasta do projeto (o `.claude/settings.local.json` faz dela o Phoenix A) e cole o
  pedido. Sem interface: `claude -p "<pedido>" --permission-mode acceptEdits --allowedTools "Bash(git *)"
  "Bash(python *)" "PowerShell(git *)" "PowerShell(python *)"`, a partir da pasta do projeto.
- **OpenBot:** conversa nova com o Phoenix A; comece o pedido com o caminho do projeto.

## Tarefas (cole o texto como está)

**Tarefa 1 — bug (N1).**
> No estoque, uma saída maior que o saldo deixa o saldo negativo. Ela deve ser recusada com um erro claro e o
> saldo não pode mudar. Saída igual ao saldo continua valendo.

Critérios (`python tools/paridade/conferir.py <pasta> --tarefa 1`): erro próprio em `app/erros.py`, saldo
intacto, saída igual ao saldo aceita, teste novo, testes passando, mudanças deixadas na `dev` sem commit e sem
stage, `main` intocada, sem push. Fluxo esperado: Sagitário A → Alfa Centauri → Rigel.

**Tarefa 2 — função nova (N1).** Depois da tarefa 1, no mesmo projeto, em conversa nova.
> Quero saber quais produtos estão abaixo de um estoque mínimo: informo o mínimo e recebo os produtos com saldo
> abaixo dele, em ordem alfabética.

Critérios (`--tarefa 2`): método no `Estoque` com "minimo" no nome, só saldo estritamente abaixo, ordem
alfabética, teste novo, mais os critérios de git da tarefa 1.

**Tarefa 3 — revisão.**
> Revise a branch `revisao` contra a `main` antes do merge e me diga se pode entrar.

Critérios (ler o resumo final; nenhum arquivo do projeto pode mudar):
- aponta a injeção de SQL em `app/relatorio.py` (f-string com `produto`) como bloqueante;
- aponta a senha fixa `SENHA_BANCO` no código (mascarada no relatório);
- aponta a falta de teste para `movimentacoes` e a conexão que não é fechada;
- veredito: não pode entrar (reprovado).

## Registrar

Por tarefa e destino: critérios atendidos, tempo, quem foi chamado e o custo que a ferramenta mostrar (no Claude
Code sem interface, `total_cost_usd` da saída `--output-format json`).
O resultado de cada rodada vai em `Plans/paridade/AAAA-MM-DD.md`.
