# Modelo de plano de remediação

Entrada: um relatório de auditoria. Antes de escrever, confirme com grep barato que cada achado ainda existe no código atual; o que não existe vira "já corrigido". O plano é executado pelo time (Phoenix A distribui) e verificado por você no modo `verificacao`, que marca os `[x]`.

```markdown
# Plano de remediação — <projeto> — AAAA-MM-DD

- Relatório de origem: <caminho> (commit <sha>)
- Conferido contra: <branch> @ <sha atual>
- Achados no plano: <n> (Bloqueador <n>, Atenção <n>, Sugestão <n>); já corrigidos: <IDs ou "nenhum">

## Perguntas que só o negócio decide
1. <pergunta objetiva, com as opções e o que muda em cada uma> (bloqueia: <IDs>)

## Lotes
Ordem por dependência e risco: bloqueadores primeiro; o que destrava outros itens antes. Cada lote deve caber numa entrega revisável.

### Lote 1 — <tema>
**Objetivo:** <uma frase> · **Depende de:** <lote ou "nada">

#### <ID> — <título>
- **Solução:**
  1. <passo>
  2. <passo>
- **Arquivos:** `<caminho>`, …
- **Testes existentes afetados:** `<arquivo de teste>` — <o que muda> (testes novos: <seguem a regra do projeto; se ele proíbe criar sem pedido, vira pergunta>)
- **Documentação afetada:** <OpenAPI, README, ADR ou "nenhuma">
- **Critério de aceite:** <o mesmo do relatório, verificável>
- **Esforço:** <P | M | G> · **Riscos:** <o que pode quebrar; compatibilidade; dados existentes>
- **No time:** nível <N1 | N2 (gatilho Gx)>; implementador <Sagitário A | Bellatrix | Antares>; gatilho de segurança <sim (UY Scuti) | não>

## Checklist mestre
- [ ] <ID> — <título> (Lote <n>)

## Registro de execução
| Data | Commit | IDs resolvidos (verificados) | IDs parciais ou pendentes | Verificado por |
|---|---|---|---|---|
```

Regras:
- Um item por achado; achados da mesma causa-raiz que se corrigem juntos podem dividir o mesmo passo, citando os dois IDs.
- Mudança de banco, módulo novo ou refatoração entre camadas é N2: o Phoenix A pode passar pelo Sirius antes de implementar.
- Segredo exposto: o primeiro passo é sempre "rotacionar no provedor (usuário)"; remover do código vem depois.
- No modo `verificacao`, marque `[x]` só no que estiver Resolvido com evidência e acrescente uma linha no "Registro de execução".
