---
name: skill-swagger-docs
tags:
  - skill/backend
  - skill/laravel
  - skill/swagger
  - skill/openapi
  - skill/documentacao
description: "Documentação OpenAPI/Swagger de endpoints Laravel a partir do código real: descoberta do padrão do projeto, regras de request, response e security, e padrão base. Use ao criar, atualizar, revisar ou remover doc de API em projeto Laravel."
paths:
  - "**/*.php"
  - "storage/api-docs/**"
---

# Skill: Documentação de API (Swagger / OpenAPI) — Laravel

> **Gatilho:** criar, atualizar, revisar ou remover documentação OpenAPI de endpoints de API em um
> projeto Laravel. Frases: "documenta a rota X", "adiciona swagger para Y", "gera a documentação da
> API", "a doc está desatualizada?", ou quando uma rota de API nova/alterada precisa de doc.

## Quando NÃO usar

- O usuário quer só **entender** um endpoint — responda sem criar arquivos.
- O pedido é revisar o **código** da rota, não a documentação.
- Correção de typo/formatação num arquivo de doc existente — edição pontual, sem o algoritmo.
- Rotas web (Blade/HTML) — não se documentam em OpenAPI.

## 0. Princípios

1. **O projeto define o padrão, esta skill define o método.** Ferramenta, pasta, estilo, envelope,
   nomes e convenções vêm do que já existe no projeto. Esta skill só impõe um padrão (seção 6) quando
   o projeto ainda não tem nenhuma documentação.
2. **A documentação segue o código.** Nunca documente campo, status code, relação ou exemplo que não
   foi confirmado nos arquivos do fluxo. Se o código parece errado, documente o que ele faz e registre
   a divergência — não "corrija" o contrato na doc nem no código.
3. **Nada de valor fixo de outro projeto.** Prefixo (`/api/v1`), nome do esquema de segurança
   (`bearerAuth`), envelope (`success`/`data`), pasta (`app/Docs/Swagger`): tudo é descoberto.

## 1. Descoberta (obrigatória, antes de escrever qualquer coisa)

Se o `AGENTS.md`/`CLAUDE.md` tiver um Perfil do projeto com a linha de Swagger, use como ponto de
partida e confirme cada item abaixo no código.

| # | Descobrir | Onde olhar |
| --- | --- | --- |
| 1.1 | **Ferramenta e versão** | `composer.json`/`composer.lock`: `darkaonline/l5-swagger` + `zircote/swagger-php` (atributos PHP `#[OA\...]` exigem swagger-php 4+; projetos antigos usam docblock `@OA\...`), `dedoc/scramble` (gera sozinho a partir do código), `knuckleswtf/scribe` (docblocks `@bodyParam`…), ou arquivo estático `openapi.yaml`/`.json` |
| 1.2 | **Onde a ferramenta lê** | L5-Swagger: `config/l5-swagger.php` → `documentations.*.paths.annotations`. Doc fora desses caminhos não entra na geração. Scribe: `config/scribe.php`. |
| 1.3 | **Documentação existente e seu estilo** | `grep -r "#\[OA\\\\"` e `grep -r "@OA\\\\"`: pasta usada, granularidade (classe por endpoint, por recurso, ou atributos no próprio controller), nomes de classe, schemas reutilizáveis (`OA\Schema` em components) ou inline, convenção de `operationId`, idioma do `summary`. Leia 2–3 arquivos da mesma área. |
| 1.4 | **Config global** | `grep` por `OA\Info`, `OA\Server`, `OA\SecurityScheme`, `OA\Tag` — onde ficam e quais tags/esquemas já existem. |
| 1.5 | **Envelope de sucesso** | O que os controllers de API chamam: helper de resposta próprio (leia o arquivo e copie as chaves exatas, inclusive da paginação), `JsonResource`/`ResourceCollection` (wrap `data`, `withoutWrapping()`, `links`/`meta`), ou `response()->json` cru. |
| 1.6 | **Envelope de erro** | Renderização de exceções: `bootstrap/app.php` → `withExceptions()` (Laravel 11+) ou `app/Exceptions/Handler.php` (≤10); `failedValidation()` sobrescrito em FormRequest base. Descubra o corpo real de 422, 404, 401/403 e 500 — costumam divergir do envelope de sucesso. |
| 1.7 | **Paths e métodos** | `php artisan route:list --json` (ou `--path=<prefixo>`): path final com prefixo, método, nome, middleware. Nunca assumir o prefixo. |
| 1.8 | **Autenticação** | Middleware de cada rota (`auth:sanctum`, `auth:api`, `jwt.auth`…). Só documente `security` se a rota estiver protegida, usando o **nome do esquema declarado no projeto**. Pacote de auth instalado sem middleware na rota = rota pública. |

Feche a descoberta com um resumo de 3–5 linhas — **Padrão detectado** — e mantenha-o no relatório.

**Se nenhuma ferramenta de documentação estiver instalada:** não instale. Pare e reporte — escolher a
ferramenta é decisão do projeto.

**Se a ferramenta for Scramble:** ela infere a doc do código. Não crie anotações paralelas; ajuste só
o que a ferramenta não infere (via os atributos/docblocks dela) e valide com o comando de export.

## 2. Leitura por endpoint

Para cada endpoint, siga o fluxo real, abrindo cada arquivo:

```text
Rota → Controller → FormRequest → CommandDTO → Service/Repository → Model → ResponseDTO/Resource → helper de resposta
                                                                    ↘ Migration / Factory / Seeder (tipos, nullable, exemplos)
```

- Service/Repository só importam quando mudam o que sai: filtros, paginação, relações carregadas,
  exceções lançadas (ex.: `ModelNotFoundException` → 404, exceção de domínio → status específico).
- Route model binding (`{product}`) → path param + 404 automático.

## 3. Como derivar campos

### Request body e query params (do FormRequest)

| Regra | OpenAPI |
| --- | --- |
| `required` | entra em `required` |
| `nullable` | `nullable: true` |
| `string`, CPF/CNPJ, enums textuais, IDs tratados como texto | `type: string` |
| `integer` | `type: integer` |
| `numeric`, decimal monetário | `type: number, format: float` |
| `boolean` | `type: boolean` |
| `date`, `date_format:Y-m-d` | `type: string, format: date` |
| `date_format` com hora, timestamps | `type: string, format: date-time` |
| `email` | `format: email` |
| senha | `format: password` |
| `array` | `type: array` com `items` obrigatório |
| `file`, `image`, `mimes` | `multipart/form-data`, `type: string, format: binary` |
| `min`/`max`/`size`/`digits`/`between` | `minimum`/`maximum` ou `minLength`/`maxLength` conforme o tipo |
| `in:a,b`, `Rule::in`, `Rule::enum` | `type: string` (ou integer) + `enum: [...]` |

- Normalização em `prepareForValidation()` muda o que é aceito (ex.: CPF com máscara é aceito e
  limpo) — descreva no `description` do campo.
- GET de listagem: query params vêm do FormRequest do index ou da leitura de `$request->query()`.
- Nunca use `type: 'enum'` — não existe em OpenAPI 3.

```php
#[OA\Property(property: 'status', type: 'string', enum: ['active', 'inactive'], example: 'active')]
```

### Response (do ResponseDTO / Resource + helper)

- ResponseDTO/Resource vence a Model como contrato público.
- `$hidden` da Model nunca aparece.
- `$casts` definem o tipo (boolean, integer, decimal → number, date/datetime → string com format).
- Relação só aparece se for carregada **e** projetada na saída.
- Campo que pode vir `null` → `nullable: true`.
- Envolva o objeto no envelope real descoberto em 1.5 — item único e lista paginada são schemas
  diferentes; não misture.

## 4. Status codes

Documente só os que o fluxo realmente gera:

| Situação no código | Status |
| --- | --- |
| Método do helper / `response()->json(..., N)` / `JsonResource` em store | o status que o código devolve (201 só se o código devolve 201) |
| Resposta sem corpo (`noContent`, `response()->noContent()`) | 204 |
| Endpoint com FormRequest | 422, com o corpo real de 1.6 |
| Route model binding, `findOrFail`, `firstOrFail` | 404, com o corpo real de 1.6 |
| Middleware de auth | 401 |
| `authorize()` que pode negar, Policy, Gate | 403 |
| 500 | só se o projeto já documenta 500 nos endpoints existentes |

## 5. Escrita

- **Siga o estilo detectado em 1.3**: mesma pasta, granularidade, nomes, schemas reutilizáveis ou
  inline, idioma do `summary`, convenção de `operationId`.
- Regras OpenAPI que valem sempre:
  - `path` e método exatamente como em `route:list`;
  - `summary` curto em todo endpoint;
  - `operationId` presente e único na API inteira;
  - toda `tag` usada existe na config global (crie lá se faltar);
  - `parameters` para path e query; `requestBody` para POST/PUT/PATCH;
  - arrays com `items`.
- **Endpoint alterado:** edite a doc existente no lugar. **Endpoint removido:** apague a doc e os
  schemas que ficaram sem uso.

## 6. Padrão padrão (só quando o projeto não tem nenhuma documentação)

Use apenas se a descoberta não achou doc existente e a ferramenta é L5-Swagger/swagger-php com
suporte a atributos. A partir da primeira entrega, este passa a ser o padrão do projeto.

- **Pasta:** `app/Docs/Swagger/<Recurso>/` — confirme que está dentro de um caminho de 1.2.
- **Config global:** `app/Docs/Swagger/OpenApiSpec.php` com `OA\Info` (título = nome do projeto,
  versão), `OA\Tag` por recurso e `OA\SecurityScheme` **só** se alguma rota exigir auth.
- **Endpoints:** uma classe por recurso (`ProductDoc`), um método vazio por endpoint com o atributo.
- **Schemas:** `ProductResponse` (o ResponseDTO) e os envelopes descobertos em 1.5/1.6 como
  `OA\Schema` reutilizáveis, referenciados por `ref`.
- **operationId:** `list<Recurso>`, `show<Recurso>`, `create<Recurso>`, `update<Recurso>`,
  `delete<Recurso>`; ações extras `<verbo><Recurso><Ação>` em camelCase.
- **summary:** PT-BR.

```php
namespace App\Docs\Swagger\Product;

use OpenApi\Attributes as OA;

class ProductDoc
{
    #[OA\Get(
        path: '/api/product/{product}',
        operationId: 'showProduct',
        summary: 'Exibe um produto',
        tags: ['Product'],
        parameters: [new OA\Parameter(name: 'product', in: 'path', required: true, schema: new OA\Schema(type: 'integer'))],
        responses: [
            new OA\Response(response: 200, description: 'Produto encontrado', content: new OA\JsonContent(ref: '#/components/schemas/ProductItemEnvelope')),
            new OA\Response(response: 404, description: 'Não encontrado', content: new OA\JsonContent(ref: '#/components/schemas/ErrorEnvelope')),
        ]
    )]
    public function show(): void {}
}
```

O path, os nomes de envelope e os status acima são ilustrativos — use os descobertos.

## 7. Validação final (obrigatória)

1. `php -l` em todo arquivo PHP criado/alterado.
2. Comando de geração da ferramenta, na raiz do projeto:
   L5-Swagger `php artisan l5-swagger:generate` · Scribe `php artisan scribe:generate` ·
   Scramble `php artisan scramble:export` · arquivo estático: validar o YAML/JSON com um linter OpenAPI.
3. Abra o arquivo gerado e confira: cada operação documentada está lá, nenhum `operationId`
   repetido, nenhuma `tag` órfã.
4. Falhou → corrija e rode de novo. Não conseguiu rodar (dependência, ambiente) → diga exatamente o
   motivo e o próximo passo.
5. Não suba servidor nem abra o Swagger UI — a validação é a leitura dos arquivos reais + a geração.

## 8. Checklist

- [ ] Descoberta feita e "Padrão detectado" registrado.
- [ ] Path e método batem com `route:list`.
- [ ] `summary` e `operationId` (único) em todo endpoint; convenção do projeto respeitada.
- [ ] Tags existem na config global.
- [ ] `security` só em rota com middleware de auth, com o nome de esquema do projeto.
- [ ] Request segue o FormRequest (required, nullable, tipos, enums, limites, normalização).
- [ ] Response segue ResponseDTO/Resource + envelope real; item × paginado corretos.
- [ ] Erros com o corpo real da renderização de exceções.
- [ ] Só status codes que o fluxo gera.
- [ ] Exemplos coerentes com factory/seeder/migration.
- [ ] Endpoints removidos sem doc órfã.
- [ ] `php -l` e comando de geração passaram.

## Relacionados

- `skill-layers` — fluxo canônico; ResponseDTO como contrato público.
- `skill-postman-crud` — coleção Postman do mesmo CRUD.
