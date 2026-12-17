# Pack PHP / Laravel

Acrescenta ao `geral.md`. Vale para PHP puro; os itens Laravel valem quando há `artisan`.

## Comandos (allowlist)
Rode a partir de qualquer pasta, com caminhos absolutos. Nada que grave no projeto.
```
php -v
composer --version
composer validate --no-check-publish --no-interaction --working-dir=<repo>
composer audit --locked --format=json --working-dir=<repo>        # lockfile
composer audit --format=json --working-dir=<repo>                 # instalado em vendor/ (drift), se vendor/ existir
composer outdated --direct --format=json --working-dir=<repo>     # consulta o Packagist; só nome e versão
composer show --direct --working-dir=<repo>
php -l <arquivo.php>                                              # sintaxe; no delta, só nos alterados
```
Só se a ferramenta já estiver em `vendor/bin` e configurada no projeto:
```
<repo>/vendor/bin/pint --test                                     # rode com o diretório atual = <repo>; não grava em modo --test
<repo>/vendor/bin/phpstan analyse --no-progress --error-format=raw -c <repo>/phpstan.neon(.dist)
```
`php artisan route:list --json` só se `APP_ENV` do `.env` for `local` ou `testing` (confira só essa chave): o comando inicializa a aplicação. Senão, levante as rotas lendo `routes/*.php` e os `Route::` dos service providers.

Testes (`php artisan test`, `vendor/bin/phpunit`) só sob a regra 3.2 da skill: `phpunit.xml` forçando `DB_CONNECTION`/`DB_DATABASE` de teste (ex.: `sqlite` com `:memory:` ou banco `_test`) **e** travas documentadas no projeto. Senão: "não executado — sem isolamento comprovado".

## Mapa rápido
- Versões: `laravel/framework` e `php` no `composer.lock` e no `composer.json` (`require.php`).
- Rotas: `routes/web.php`, `routes/api.php`, `routes/console.php` (agendamentos no Laravel 11+), `bootstrap/app.php` (middlewares, exceções, rotas no 11+), `app/Http/Kernel.php` (até o 10).
- Autorização: `app/Policies`, `Gate::define` em providers, `authorize()` em controllers e `FormRequest::authorize()`.
- Multi-tenant ou escopo: global scopes (`addGlobalScope`, `#[ScopedBy]`), traits de escopo, middleware que fixa unidade ou empresa.
- Jobs e agendamentos: `app/Jobs`, `app/Console/Commands`, `routes/console.php` ou `app/Console/Kernel.php`.

## SEC
- **Mass assignment:** `$guarded = []`; `$fillable` com `role`, `is_admin`, `user_id`, `tenant_id`/`unit_id`/`company_id`, `status`, saldo ou preço; `create($request->all())`, `fill($request->all())`, `update($request->input())`. Correto: `$request->validated()` ou `safe()->only([...])`.
- **IDOR:** `Model::find($id)`/`findOrFail($request->id)` sem escopo de dono ou tenant e sem `authorize`; route model binding sem `scopeBindings()` em rota aninhada; validação `exists:tabela,id` sem restringir ao tenant (aceita id de outro tenant).
- **`FormRequest::authorize()` retornando `true`** em ação que deveria checar dono ou papel.
- **SQL bruto:** `DB::raw`, `whereRaw`, `selectRaw`, `orderByRaw`, `havingRaw`, `DB::select/statement/unprepared` com variável interpolada; `orderBy($request->sort)` sem lista permitida de colunas.
- **XSS:** `{!! !!}` com dado de usuário; `@php echo`; `Blade::directive` que não escapa; `Js::from` usado certo é seguro.
- **CSRF:** `VerifyCsrfToken::$except` ou `validateCsrfTokens(except: [...])` com rota que não é webhook assinado.
- **Comando e código:** `exec`, `shell_exec`, `system`, `passthru`, `proc_open`, `popen`, crase, `Process::run` com variável sem `escapeshellarg`; `eval`, `assert` com string, `create_function`, `preg_replace` com `/e`; `include`/`require` com variável; `extract($_REQUEST)`; `unserialize` de dado externo.
- **Comparação frouxa:** `==` entre hash ou token e entrada (`"0e..."`); use `hash_equals`.
- **Aleatório:** `rand`, `mt_rand`, `uniqid` para token; correto: `Str::random`, `random_bytes`, `random_int`.
- **TLS e SSRF:** `Http::withoutVerifying()`, `'verify' => false` no Guzzle, `stream_context` com `verify_peer => false`, `SoapClient` com contexto sem verificação; `Http::get($request->url)`, `file_get_contents($url)`.
- **XML:** `simplexml_load_string`/`DOMDocument::loadXML` com `LIBXML_NOENT` ou `LIBXML_DTDLOAD` (XXE).
- **PDF:** dompdf com `isRemoteEnabled` ou `isPhpEnabled` ligados e HTML com dado do usuário (SSRF, leitura de arquivo local); snappy/wkhtmltopdf sem `--disable-local-file-access`.
- **Planilha:** exportação (Laravel Excel, PhpSpreadsheet, CSV) sem neutralizar célula que começa com `=`, `+`, `-`, `@`.
- **Upload:** `store()` no disco `public` com extensão do cliente (`getClientOriginalExtension`); validação só `mimes` sem `max`; `storage:link` expondo pasta com arquivo privado.
- **Sessão e cookies:** `SESSION_SECURE_COOKIE` falso em produção, `same_site` nulo, `http_only` falso.
- **CORS:** `config/cors.php` com `allowed_origins` `*` e `supports_credentials` verdadeiro.
- **Proxies:** `trustProxies(at: '*')` sem necessidade (IP e esquema forjáveis).
- **Ferramentas de debug:** Telescope, Horizon, Debugbar, Ignition, `/phpinfo` acessíveis em produção (gate do Telescope e do Horizon; Debugbar ligado por `APP_DEBUG`).
- **Limite de taxa:** login, reset de senha, OTP e rotas públicas sem `throttle`.
- **URLs assinadas:** link de ação (confirmar, baixar, cancelar) sem `signed` ou `temporarySignedRoute`.
- **Logs:** `Log::info($request->all())`, log de payload de webhook com dado pessoal, exceção com dados no contexto.

## DB
- Coluna monetária `float`/`double` na migration; correto: `decimal(…, 2)` ou inteiro em centavos. Cálculo com `+`/`*` em float no PHP; use `bcmath` ou biblioteca de dinheiro onde houver soma de muitos valores.
- `->cascadeOnDelete()`/`onDelete('cascade')` em dado fiscal ou financeiro; `dropColumn` ou `->change()` sem migração de dados; migration sem `down()` coerente.
- Unicidade checada só com `exists()` antes do `create` (corrida): falta índice único.
- N+1: relação acessada em loop sem `with()`; `Model::preventLazyLoading()` desligado em dev.
- `DB::transaction` ausente em operação multi-tabela; leitura de saldo ou estado sem `lockForUpdate()` antes da escrita.
- `chunk()` alterando a coluna do filtro (pula registros); use `chunkById()`.
- Datas: `now()` usa `config('app.timezone')`; coluna `timestamp` × `datetime`; Carbon mutável (`$data->addDay()` altera o original; prefira `CarbonImmutable` ou `copy()`). **Carbon 3** (Laravel 11+): `diffInDays` e afins devolvem `float` e com sinal (negativo se a data é passada), diferente do Carbon 2; confira comparações e arredondamentos.

## BUG
- Status de máquina de estados recebido do request e salvo direto; transição sem revalidar o estado atual dentro de `DB::transaction` com `lockForUpdate()`.
- E-mail, notificação ou evento disparado dentro de transação que pode reverter: use `afterCommit()` ou `ShouldDispatchAfterCommit`.
- Paridade de validação entre `StoreXRequest` e `UpdateXRequest`.
- `env()` chamado fora de `config/`: com `config:cache` em produção devolve `null`, e o código cai no valor padrão (às vezes inseguro ou errado).
- `firstOrCreate`/`updateOrCreate` sem índice único: duplica sob concorrência.
- Job sem `ShouldBeUnique` ou idempotência que pode rodar duas vezes (tentativas, reenvio).

## OPS
- `APP_DEBUG=true` ou `APP_ENV` diferente de `production` no ambiente de produção (confira o que dá para ver: pipeline, `.env.example`, documentação).
- `APP_KEY` versionada ou igual à do exemplo.
- Deploy sem `php artisan migrate --force`, `config:cache`, `route:cache`, `view:cache`, `queue:restart`/`horizon:terminate`, `storage:link` quando usado.
- Agendamento sem `withoutOverlapping()` e, com mais de um servidor, sem `onOneServer()`; cron do `schedule:run` documentado?
- Filas: `retry_after` menor que o tempo do job mais longo (job roda duas vezes); tabela `failed_jobs` monitorada?
- Logs: canal `daily` com retenção; nível `debug` em produção.
- Configuração obrigatória sem falha rápida: `config('x.y')` usado sem checagem quando a variável pode faltar.

## DEP
- `composer audit` no lockfile e no instalado; `abandoned` no resultado.
- `laravel/framework` e `php` em versões com suporte de segurança; extensões exigidas.
- Pacotes de desenvolvimento (`barryvdh/laravel-debugbar`, `laravel/telescope`) em `require` em vez de `require-dev`.

## QA
- Testes de Feature cobrindo autorização (usuário de outro tenant recebe 403/404), validação e fluxos de dinheiro e estado.
- `phpunit.xml` forçando banco de teste; uso de `RefreshDatabase` com banco real de desenvolvimento é risco.
- Pint ou PHP-CS-Fixer e PHPStan/Larastan configurados e no CI.
