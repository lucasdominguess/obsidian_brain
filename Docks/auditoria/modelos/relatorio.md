# Modelo de relatório de auditoria

Preencha na ordem. Seção sem conteúdo fica com "nenhum" (não apague o título). Sem emojis. Valores sempre mascarados.

```markdown
# Auditoria pré-produção — <projeto> — <modo> — AAAA-MM-DD

**Veredito:** <NO-GO | GO COM RESSALVAS | GO> — <motivo em uma linha>

| | Bloqueador | Atenção | Sugestão |
|---|---|---|---|
| SEC | n | n | n |
| DB | n | n | n |
| BUG | n | n | n |
| OPS | n | n | n |
| DEP | n | n | n |
| QA | n | n | n |
| **Total** | n | n | n |

## Contexto
- Projeto: <caminho>; remoto: <host, sem credencial>
- Branch e commit: <branch> @ <sha curto> — "<mensagem do commit>"
- Modo: <modo> — <por que: decisão do auto, pedido do usuário, base usada>
- Dimensões: <todas | lista>
- Base: <commit, relatório anterior ou "nenhuma">
- Alterações locais no início: <nenhuma | lista resumida> (entram na auditoria)
- Packs carregados: <geral, php-laravel, …>; sem pack: <stack ou "nenhuma">

## Mais urgentes
1. **<ID>** — <título> (<severidade>, <confiança>)
2. …

## Ações fora do código
- <rotacionar segredo X no provedor; conferir configuração Y no servidor; …>

## Mapa de arquitetura
- Runtime e framework: <versões do lockfile>
- Banco e conexões externas: <…>
- Autenticação e escopo (multi-tenant): <…>
- Integrações, filas e agendamentos: <…>
- Deploy: <…>
- Módulos críticos: <arquivo — por que é crítico> (um por linha)

## Verificações automatizadas
| Comando | Resultado | Detalhe |
|---|---|---|
| `<comando>` | ok / aviso / falhou / pulado | <resumo; falha de ambiente marcada como "ambiente"> |

## Status dos achados anteriores   ← só em delta e verificacao
| ID | Título | Antes | Agora | Evidência |
|---|---|---|---|---|
| SEC-001 | … | Bloqueador | Resolvido / Parcial / Persistente / Regrediu / Não verificável | `arquivo:linha` ou commit |

## Achados
Ordem: Bloqueador, Atenção, Sugestão; dentro de cada um, SEC, DB, BUG, OPS, DEP, QA.

### <ID> — <título específico>
- **Severidade:** <Bloqueador | Atenção | Sugestão> · **Confiança:** <Confirmado | Provável | A verificar> · **Categoria:** <OWASP API1:2023 / CWE-639 / LGPD art. 46 …>
- **Onde:** `arquivo:linha` (`símbolo`); `arquivo:linha` …
- **Evidência:**
  ```
  <até 6 linhas, valores mascarados>
  ```
- **Cenário:** <quem, como, o que consegue>
- **Impacto:** <…>
- **Ação obrigatória:** <o quê e em qual camada>
- **Critério de aceite:** <como provar que foi corrigido: teste, comportamento, grep que deve voltar vazio>
- **Esforço:** <P | M | G> · **Fingerprint:** `<regra>|<arquivo>|<símbolo>`

## Backlog
| ID | Título | Severidade | Esforço | Lote sugerido |
|---|---|---|---|---|

## Limitações (não verificado)
- <o que ficou de fora e por quê: ferramenta ausente, sem pack, testes sem isolamento, configuração de produção, painel de provedor>

## Apêndice — descartados
<N> candidatos descartados depois de leitura:
- `<arquivo:linha>` — <regra> — <por que não é achado>
```

Regras de preenchimento:
- Veredito pela regra da skill (Fase 4). "GO" só se não houver Bloqueador nem Atenção.
- IDs estáveis: reaproveite os do relatório anterior pelo fingerprint; novos pegam o próximo número livre do prefixo, com 3 dígitos (`SEC-007`).
- Achados da mesma causa-raiz num item só, com todas as linhas em "Onde".
- Nada de segredo, dado pessoal, IP interno ou nome de pessoa: rode o grep de autoconferência do `geral.md` antes de entregar.
