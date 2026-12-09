# Pack geral (qualquer stack)

Carregado em toda auditoria. Os packs de stack só acrescentam; não repetem o que está aqui.

## Comandos (allowlist)

`<repo>` é o caminho absoluto do projeto. `varredura.py` é `.claude/skills/skill-varredura-seguranca/ferramentas/varredura.py` no seu workspace (em provedor que não é Claude, `.agents/...`).

**Git (só leitura)**
```
git -C <repo> status --porcelain
git -C <repo> rev-parse --short HEAD
git -C <repo> log -1 --format="%h %ad %s" --date=short
git -C <repo> log --oneline -20
git -C <repo> remote -v
git -C <repo> ls-files | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -20     # arquivos por extensão
git -C <repo> ls-files | cut -d/ -f1 | sort | uniq -c | sort -rn                   # por pasta de topo
git -C <repo> diff --shortstat <B> HEAD ; git -C <repo> diff --name-only <B> HEAD
git -C <repo> cat-file -e <B> ; git -C <repo> merge-base --is-ancestor <B> HEAD
git -C <repo> check-ignore -q plans/_probe.md
git -C <repo> grep -n -E "<regex>" -- <caminhos>
```

**varredura.py (só leitura, valores mascarados)**
```
python varredura.py resumo --repo <repo>
python varredura.py segredos --repo <repo>                       # árvore
python varredura.py segredos --repo <repo> --modo historico      # se há remoto ou o repositório vai ser publicado
python varredura.py segredos --repo <repo> --modo diff --base <B> # delta
python varredura.py pontos-quentes --repo <repo> [--modo diff --base <B>]
python varredura.py dependencias --repo <repo>                   # osv-scanner; sem ele, composer/npm audit
```
O script faz triagem: cada candidato só vira achado depois de você ler o trecho.

**Inventário do `.env` (só nomes, nunca valores)**
```
grep -oE '^[A-Za-z0-9_]+=' <repo>/.env | sort
grep -E '^(APP_ENV|APP_DEBUG|NODE_ENV|DEBUG|ENVIRONMENT)=' <repo>/.env       # só estas chaves, que não são segredo
```

**Ferramentas opcionais (use só se já instaladas; nunca instale)**
```
gitleaks git --redact <repo>            # histórico (versão < 8.19: gitleaks detect --source <repo> --redact)
gitleaks dir --redact <repo>            # árvore
osv-scanner scan source -r <repo>
semgrep scan --metrics=off --config <arquivo de regras já existente no projeto> <repo>
trivy fs --scanners vuln,secret,misconfig <repo>      # baixa só a base de vulnerabilidades
```

## Autoconferência do relatório (antes de entregar)
Rode no próprio relatório; qualquer acerto que não seja valor mascarado é vazamento e precisa sair:
```
grep -nE "AKIA[0-9A-Z]{16}|sk_live_|ghp_|gho_|glpat-|xox[abp]-|AIza[0-9A-Za-z_-]{30}|eyJ[A-Za-z0-9_-]{10,}\.eyJ|-----BEGIN [A-Z ]*PRIVATE KEY|base64:[A-Za-z0-9+/]{30}|://[^/:@\s]+:[^@\s]{3,}@" <relatorio>
grep -nE "\b[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}\b|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\(?[0-9]{2}\)?\s?9?[0-9]{4}-?[0-9]{4}" <relatorio>
```
E-mail que aparece só como exemplo genérico (`usuario@exemplo.com`) pode ficar; e-mail, CPF ou telefone de pessoa real nunca.

## Checklist SEC — segurança

OWASP API Security Top 10 (2023), com o que procurar:
- **API1 — autorização em nível de objeto (BOLA/IDOR):** id vindo da rota ou do corpo usado para buscar registro sem filtrar por dono ou tenant na query. Teste mental do tenant B com id do tenant A.
- **API2 — autenticação quebrada:** rota sensível fora do middleware de autenticação; login e reset sem limite de tentativas; token sem validade; JWT sem verificar assinatura ou com algoritmo aceito do cabeçalho; senha com hash fraco; sessão não invalidada no logout ou na troca de senha.
- **API3 — autorização em nível de propriedade:** mass assignment (campo de papel, dono, tenant, status, saldo ou preço aceito do payload); resposta com campos além do necessário (hash de senha, tokens, dados de outros usuários, documentos).
- **API4 — consumo sem limite:** paginação sem teto, período de datas sem teto, upload sem tamanho máximo, exportação pesada sem fila, endpoint caro sem limite de taxa, regex com retrocesso catastrófico sobre entrada do usuário.
- **API5 — autorização em nível de função:** ação administrativa alcançável por usuário comum; checagem só no front; papel decidido por parâmetro.
- **API6 — fluxo de negócio sensível sem proteção:** cadastro, cupom, compra, envio de mensagem ou reserva automatizáveis em massa sem limite ou verificação.
- **API7 — SSRF:** servidor faz requisição a URL controlada pelo usuário (inclui `file://`, IP interno, endereço de metadados de nuvem); gerador de PDF que busca recurso remoto.
- **API8 — configuração insegura:** debug e stack trace em produção, CORS `*` com credenciais, cabeçalhos de segurança ausentes (CSP, HSTS, `frame-ancestors`), TLS desligado, listagem de diretório, painel de debug exposto.
- **API9 — inventário:** rotas esquecidas (versão antiga da API, rota de teste, `/debug`, `/phpinfo`), documentação OpenAPI pública com rotas internas, ambiente de homologação apontando para dados reais.
- **API10 — consumo inseguro de API de terceiros:** resposta externa usada sem validação, sem timeout, sem tratamento de erro; redirecionamento seguido às cegas; credencial da integração no código.

OWASP Top 10 (web) e outros:
- **Injeção:** SQL, comando de shell, template, LDAP/XPath, NoSQL (operador vindo do JSON), cabeçalho (CRLF), caminho de arquivo (`../`).
- **XSS:** saída sem escape, HTML do usuário sem sanitizador, SVG enviado servido inline.
- **CSRF:** formulário que muda estado sem token; lista de exceções sem motivo.
- **Upload:** tipo validado pelo conteúdo, tamanho, nome gerado pelo servidor, armazenamento fora da pasta pública executável.
- **Desserialização** de dado externo; **XXE** em parser XML com entidades externas.
- **Criptografia:** aleatório fraco para token, chave ou IV fixos, algoritmo obsoleto, segredo no código.
- **Exportação para planilha:** célula que começa com `=`, `+`, `-`, `@` (injeção de fórmula em CSV/XLSX).
- **Webhooks:** assinatura verificada com comparação de tempo constante; idempotência; reenvio.
- **Segredos:** no código, no `.env.example`, em variável pública do front, em log, em imagem Docker, no histórico do git (use `varredura.py`).

LGPD:
- Base legal e finalidade não são auditáveis no código; o que é: minimização na resposta, dado pessoal em log, mascaramento em telas e exportações, retenção (exclusão ou anonimização existe?), controle de acesso a exportações, dado real em seeder, fixture ou dump versionado, dado sensível (saúde, financeiro, documento) sem proteção extra. Dado sensível sobe um nível de severidade.

## Checklist DB — dados, banco e performance
- Tipo monetário em ponto flutuante (`float`, `double`, `real`) em vez de decimal ou inteiro em centavos.
- Migration destrutiva sem plano (drop de coluna ou tabela com dados, `change()` que trunca, rename sem compatibilidade); cascata (`ON DELETE CASCADE`) em dado fiscal, financeiro ou de auditoria.
- Constraint faltando para regra que o código assume (unicidade, FK, `NOT NULL`, check): checagem só na aplicação perde corrida.
- Índice faltando em coluna de filtro, junção ou ordenação das consultas quentes; consulta N+1 em listagem; `SELECT *` em tabela larga; paginação por `OFFSET` grande.
- Transação ausente em operação multi-tabela; lock ausente em leitura-e-escrita de saldo, estoque ou estado; transação longa segurando lock durante chamada externa.
- Datas: coluna sem fuso guardando horário de fusos diferentes; conversão na borda; comparação de data com datetime.
- Consulta sem limite em job que cresce com o tempo; exportação carregando tudo em memória.
- Backup e restauração: existe processo documentado? Migration reversível?

## Checklist BUG — regras de negócio
Aplique as hipóteses da skill (seção 6, Fase 2) e, em cada fluxo crítico:
- Estados: lista de transições válidas existe num lugar só? Cada transição revalida o estado atual dentro da transação? Status pode ser enviado pelo cliente?
- Dinheiro: arredondamento em cada passo ou só no fim? Soma usa o filtro de status certo (ex.: só pagos, sem cancelados)? Divisão por zero? Moeda e casas decimais?
- Datas: "hoje" no fuso do negócio; fim de mês; ano bissexto; dia útil × corrido; feriado; horário de verão quando aplicável; biblioteca de datas mutável.
- Idempotência: job ou webhook reexecutado gera duplicidade (cobrança, e-mail, registro)?
- Concorrência: duas requisições iguais ao mesmo tempo; unicidade só por checagem prévia.
- Valores fixos de teste esquecidos: e-mail, id, senha, `localhost`, data fixa, `if (true)`.
- Guardas comentadas; `TODO`/`FIXME` em caminho crítico; exceção engolida (`catch` vazio).
- Paridade criar × editar (validação, autorização, efeitos colaterais).

## Checklist OPS — deploy, configuração e operação
- Configuração obrigatória sem falha rápida: app sobe com variável faltando e falha só em runtime ou usa padrão inseguro.
- Debug, profiler ou painel de administração ligados ou acessíveis em produção.
- Pipeline de deploy: roda migrations? Limpa e recria caches? Reinicia workers? Tem rollback? Usa versão fixa de runtime e de imagem?
- Health check e logs: existe endpoint de saúde? Log estruturado, sem dado pessoal e sem segredo? Erro reportado a algum lugar?
- Jobs e agendamentos: rodam num servidor só (sem duplicar em vários)? Sobreposição evitada? Fila com tentativas e destino para falhas?
- Segredos fora do repositório (cofre ou variáveis do provedor); `.gitignore` cobre `.env*`, chaves e certificados.
- Arquivos enviados pelos usuários: onde ficam, backup, permissão.
- Docker e CI: imagem como root, segredo em `ENV`/`ARG`, `.dockerignore`, action sem SHA fixo, `pull_request_target`, interpolação de `${{ github.event.* }}` em `run:`.

## Checklist DEP — dependências
- Vulnerabilidade conhecida (lockfile **e** instalado): severidade, versão que corrige, se o projeto usa a parte afetada.
- Drift: lockfile diferente do instalado ou ausente; versão do runtime fora de suporte.
- Pacote abandonado, sem manutenção ou com aviso de substituição.
- Dependência recente suspeita: nome parecido com pacote famoso, mantenedor desconhecido, script de instalação.
- Faixas de versão abertas demais sem lockfile versionado.

## Checklist QA — qualidade, testes e CI
- Os fluxos críticos (autenticação, autorização, dinheiro, estados) têm teste? O teste cobre o contrato ou só a implementação?
- A suíte roda isolada (banco de teste forçado)? CI roda testes, linter e auditoria de dependências?
- Linter e análise estática configurados e passando; avisos ignorados em massa.
- Código morto e duplicação em caminho crítico; complexidade que esconde bug.

## Falsos positivos comuns (descarte depois de ler)
- Chave pública por desenho (Supabase `anon`/`publishable`, Stripe `pk_`, Firebase `apiKey` web): é Sugestão no máximo, e só se a proteção (RLS, restrição de domínio) não existir.
- Valor de exemplo em teste, fixture ou documentação claramente fictício.
- `exec`/`shell` com comando constante, sem entrada externa.
- SQL bruto com parâmetros ligados (`?`, `:nome`, `%s` com tupla).
- Endereço IP de documentação (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24) ou privado em configuração de desenvolvimento.
