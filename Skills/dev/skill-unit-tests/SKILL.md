---
name: skill-unit-tests
tags:
  - skill/qa
  - skill/tests
  - skill/laravel
  - skill/pest
  - skill/unit
description: "Como escrever testes Unit e Feature por camada no Laravel (DTO, Service com mock, Repository, Controller/FormRequest), com exemplos e tradução Pest → PHPUnit. Use sempre que escrever ou corrigir testes em projeto Laravel."
paths:
  - "**/*.php"
---

# Skill: Testes Unitarios e de Feature Laravel

> **Precedência:** esta skill define o padrão. Valores concretos (stack, test runner, helper de resposta, idioma, branches, deploy) vêm do Perfil do projeto no `AGENTS.md` do repositório. Em conflito, o projeto vence; registre a divergência no relatório.

> **Gatilho:** Use esta skill quando o usuario pedir para escrever, criar ou adicionar testes para uma camada especifica do projeto Laravel. Frases de ativacao: "escreve os testes de X", "cria os testes unitarios para Y", "adiciona testes na Service Z", "testa o Repository de W", "cobre essa camada com testes", "quero testes para esse fluxo".

## Quando NAO usar

- O usuario quer apenas **rodar** os testes existentes — execute o test runner do perfil diretamente.
- O usuario quer **refatorar** codigo sem escrever testes — use a skill-layers.
- O usuario quer entender **o que** cada camada faz — explique sem criar arquivos.
- Rename, typo ou formatacao de testes ja existentes — faca a edicao pontual sem este algoritmo.

---

## 1. Filosofia

Esta skill e operacional — define **como** testar. Para entender **por que** e **quando** aplicar TDD, consulte a skill-qa. Para entender as responsabilidades de cada camada, consulte a skill-layers.

**Regra central:** teste o **contrato publico** de cada camada, nunca sua implementacao interna.

- DTO: contrato e `fromRequest()` retornar campos corretos e `toArray()` filtrar (ou preservar) nulos.
- Service: contrato e receber DTO e retornar ResponseDTO; o Repository deve ser chamado corretamente.
- Repository: contrato e persistir e recuperar dados com relacoes carregadas.
- Controller: contrato e receber HTTP e devolver JSON com status e envelope corretos.

---

## 2. Nomenclatura e Localizacao dos Arquivos

```
tests/
  Unit/
    DTOs/          ← CommandDTO e ResponseDTO
    Services/      ← Services (mock do Repository)
  Feature/
    Repositories/  ← Repositories (banco real)
    Http/          ← Controllers e validacao de FormRequest
```

- Nome do arquivo: `{NomeDaClasse}Test.php` (ex: `ProductServiceTest.php`)
- Namespace do arquivo:
  - `Tests\Unit\DTOs`
  - `Tests\Unit\Services`
  - `Tests\Feature\Repositories`
  - `Tests\Feature\Http`

### Comentario obrigatorio acima de cada it() / test()

Todo bloco de teste deve ter um comentario de uma linha explicando o que ele verifica:

```php
// verifica que o campo name e mapeado corretamente a partir do payload validado
it('maps name from validated array', function () {
    ...
});
```

O comentario deve descrever o **comportamento verificado**, nao o nome do metodo.

---

## 3. Como Testar Cada Camada

---

### 3a. CommandDTO e ResponseDTO (Unit puro)

**Caracteristica:** classes `readonly` sem dependencias externas. Nenhum mock necessario.

**O que testar no CommandDTO:**
- `fromRequest(array $validated)` mapeia todos os campos corretamente
- `toArray()` filtra campos nulos (`array_filter`)
- `toArray()` preserva campos com valor `false` ou `0` (nao confundir com nulo)

**O que testar no ResponseDTO:**
- `fromModel(Model $model)` projeta todos os campos publicos
- `toArray()` preserva campos nulos como `null` (nao filtra)
- `fromModel()` mapeia relacoes como arrays, nao como objetos Eloquent

**Localizacao:** `tests/Unit/DTOs/ProductDTOTest.php`

Exemplo completo em `referencias/teste-dto.md`.

---

### 3b. Service (Unit + createMock)

**Caracteristica:** testa regras de negocio isoladas do banco. O Repository e substituido por um mock via `createMock()`.

**O que testar:**
- Caminho feliz: metodo retorna ResponseDTO correto
- Dependencia chamada: Repository foi chamado com os dados esperados (`expects($this->once())`)
- Caminho de erro: exception lancada quando dado nao e encontrado
- Multiplas escritas: `DB::transaction()` garante atomicidade (testar via comportamento, nao inspecao interna)

**Localizacao:** `tests/Unit/Services/ProductServiceTest.php`

Exemplo completo em `referencias/teste-service.md`.

---

### 3c. Repository (Feature + RefreshDatabase)

**Caracteristica:** testa acesso real ao banco. Usa `RefreshDatabase` para isolar cada teste.

**O que testar:**
- `create()` persiste os dados e retorna Model com relacoes carregadas
- `findById()` retorna Model correto; lanca exception para ID inexistente
- `update()` aplica as alteracoes e retorna Model atualizado com relacoes
- `delete()` remove o registro do banco

**Localizacao:** `tests/Feature/Repositories/ProductRepositoryTest.php`

Exemplo completo em `referencias/teste-repository.md`.

---

### 3d. Controller (Feature HTTP)

**Caracteristica:** testa o fluxo HTTP completo. Usa `actingAs()` para autenticacao e metodos `*Json()` para simular requests.

**O que testar:**
- POST/PUT retornam status e envelope corretos com dados validos
- POST/PUT retornam 422 com `errors` quando campos obrigatorios estao ausentes
- GET retorna lista ou item com estrutura correta
- DELETE retorna status correto e remove do banco
- Rotas protegidas retornam 401 sem autenticacao

**Localizacao:** `tests/Feature/Http/ProductControllerTest.php`

Exemplo completo em `referencias/teste-controller.md`.

---

### 3e. FormRequest (via HTTP)

**Abordagem:** teste a validacao do FormRequest por meio de requisicoes HTTP reais ao Controller, nao instanciando o FormRequest diretamente.

**Razao:** instanciar o FormRequest fora do ciclo HTTP nao garante que as regras estao registradas corretamente no Controller. O teste via HTTP e mais confiavel.

**O que testar:**
- Cada campo `required`: enviar payload sem ele e verificar `422` + chave correta em `errors`
- Campos com `in:` ou `Rule::in()`: enviar valor invalido e verificar `422`
- Campos com `unique`: enviar valor ja existente e verificar `422`
- Nao duplicar validacoes ja cobertas nos testes de Controller — use um `describe('validation')` dentro do mesmo arquivo

Exemplo completo em `referencias/teste-form-request.md`.

---

## 4. Algoritmo de Execucao Passo a Passo

### Passo 1 — Identificar a camada a testar

Infira pelo contexto (relatorio do implementador e diff): qual camada — DTO, Service, Repository, Controller?

### Passo 2 — Ler os arquivos da camada

Leia o arquivo da classe a ser testada. Identifique:
- Metodos publicos (cada um pode virar um `it()`)
- Dependencias injetadas no construtor (alvos do mock)
- Exceptions lancadas (casos de erro a cobrir)

### Passo 3 — Ler a interface do Repository (se testando Service)

A interface define o contrato exato do mock. Leia `app/Contracts/Repositories/...` antes de criar o `createMock()`.

### Passo 4 — Ler a migration e a Factory da Model

- Migration: campos, tipos, nullable, enum values
- Factory: valores padrao realistas para reuso nos testes

### Passo 5 — Definir os casos de teste

Para cada metodo publico, liste:
1. Caminho feliz (dados validos, retorno correto)
2. Caminho de validacao invalida (campo ausente, formato errado)
3. Caminho de nao encontrado (ID inexistente)
4. Caminho de erro esperado (exception especifica)

### Passo 6 — Criar o arquivo no diretorio correto

Verificar se o diretorio ja existe; criar se necessario. Definir namespace correto.

### Passo 7 — Escrever os testes

- Siga o exemplo da camada em `referencias/` (seção 3)
- Um `describe()` por classe
- Um `it()` por caso de teste
- Comentario `//` de uma linha antes de cada `it()`
- `beforeEach()` para setup compartilhado

### Passo 8 — Rodar apenas os novos testes

```bash
./vendor/bin/phpunit --filter=NomeDaClasseTest   # PHPUnit
./vendor/bin/pest --filter="NomeDaClasseTest"    # Pest
```

### Passo 9 — Corrigir falhas e rodar a suite completa

Use o test runner do perfil (`./vendor/bin/phpunit` ou `./vendor/bin/pest`), uma vez, no fim.

Corrija autonomamente falhas de tipagem ou assertiva errada no codigo do teste. Falha do codigo de producao e achado para o implementador; falha que exige decisao de negocio vai no relatorio.

---

## 5. Helpers e Hooks Pest Uteis

`beforeEach`, `expect()->toBeInstanceOf()` e os outros atalhos do Pest estão em `referencias/pest-helpers.md`. Em projeto PHPUnit, traduza pelo apêndice.

---

## 6. Checklist de Escrita

Antes de finalizar os testes:

- [ ] Arquivo no diretorio correto com namespace correto.
- [ ] `uses(RefreshDatabase::class)` presente em arquivos que tocam o banco (PHPUnit: `use RefreshDatabase;` na classe).
- [ ] Comentario `//` de uma linha acima de cada `it()` descrevendo o comportamento verificado.
- [ ] Um `describe()` por classe testada.
- [ ] `beforeEach()` usado para evitar repeticao de setup.
- [ ] Mock criado via `$this->createMock(Interface::class)`, nao `new Implementacao()`.
- [ ] Service instanciado com o mock injetado no construtor — nao via container.
- [ ] Repository testado via `app(Repository::class)` — usa o container com a binding real.
- [ ] Cada caminho de erro (nao encontrado, invalido, sem auth) tem seu proprio `it()`.
- [ ] Factories usadas para criar dados — sem arrays hardcoded de 10+ campos.
- [ ] O test runner do perfil passa sem falhas novas antes de reportar conclusao.

---

## 7. Regras Inegociaveis

- Teste o contrato publico, nunca a implementacao interna.
- Mock via `createMock(Interface::class)` — nunca `new Implementacao()` em testes de Service.
- `RefreshDatabase` obrigatorio em todo teste que escreve ou le do banco.
- Comentario `//` obrigatorio acima de cada `it()` ou `test()`.
- Factories obrigatorias para dados de teste — sem arrays hardcoded longos.
- Um `describe()` por classe; um `it()` por comportamento verificado.
- Nao testar getters e setters triviais de DTO — apenas logica de mapeamento e filtro.
- Service sempre testado com Repository mockado — nunca com banco real.
- Repository sempre testado com banco real — nunca com mock.

---

## Apendice: Pest → PHPUnit

Projeto com PHPUnit (sem `tests/Pest.php` e sem `pestphp/pest` no `composer.json`): traduza os exemplos. Nunca instale Pest.

| Pest | PHPUnit 10+ |
|---|---|
| `uses(RefreshDatabase::class)` | `use RefreshDatabase;` dentro da classe |
| `describe('X', fn)` | uma classe `XTest extends TestCase` |
| `it('faz algo', fn)` ou `test(...)` | `public function test_faz_algo(): void` (ou atributo `#[Test]`) |
| `beforeEach(fn)` | `protected function setUp(): void { parent::setUp(); ... }` |
| `expect($a)->toBe($b)` | `$this->assertSame($b, $a)` |
| `expect($a)->toEqual($b)` | `$this->assertEquals($b, $a)` |
| `expect($a)->toBeTrue()` / `toBeNull()` | `$this->assertTrue($a)` / `$this->assertNull($a)` |
| `expect($a)->toBeInstanceOf(X::class)` | `$this->assertInstanceOf(X::class, $a)` |
| `expect($arr)->toHaveKey('k')` / `not->toHaveKey` | `$this->assertArrayHasKey('k', $arr)` / `assertArrayNotHasKey` |
| `expect($arr)->toMatchArray($esperado)` | `$this->assertEquals($esperado, array_intersect_key($arr, $esperado))` |
| `expect(fn)->toThrow(E::class)` | `$this->expectException(E::class);` antes da chamada |
| `->with([...])` (dataset) | `#[DataProvider('casos')]` + metodo estatico `casos()` que devolve os casos |

O comentario `//` de uma linha vai acima de cada metodo de teste, como iria acima de cada `it()`.

## Banco de teste

- O banco de teste vem do `phpunit.xml` (`DB_CONNECTION`, `DB_DATABASE`). Se ele nao isola o banco (aponta para dev ou producao), pare e reporte; nunca rode testes assim.
- SQLite em memoria nao executa SQL especifico do Postgres (`date_trunc`, `NULLS LAST`, `ILIKE`). Teste que dependa disso entra no relatorio como limitacao do ambiente, nao como falha do codigo.
