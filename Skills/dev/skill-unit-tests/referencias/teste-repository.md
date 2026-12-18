# Exemplo de teste: 3c. Repository (Feature + RefreshDatabase)

Parte da skill-unit-tests (seção 3). Adapte nomes, rotas e envelope ao projeto; o padrão de pasta e de runner vem do Perfil.

```php
<?php

namespace Tests\Feature\Repositories;

use App\Models\Product\Product;
use App\Repositories\Product\ProductRepository;
use Illuminate\Database\Eloquent\ModelNotFoundException;
use Illuminate\Foundation\Testing\RefreshDatabase;

uses(RefreshDatabase::class);

// agrupa todos os testes do ProductRepository
describe('ProductRepository', function () {

    beforeEach(function () {
        $this->repository = app(ProductRepository::class);
    });

    // verifica que create persiste o produto e retorna o model com relacoes carregadas
    it('creates a product and returns model with relations loaded', function () {
        $data   = ['name' => 'Produto Repo', 'price' => 19.99, 'active' => true];
        $result = $this->repository->create($data);

        expect($result)->toBeInstanceOf(Product::class)
            ->and($result->name)->toBe('Produto Repo');

        $this->assertDatabaseHas('products', ['name' => 'Produto Repo']);
    });

    // verifica que findById retorna o model correto para um ID existente
    it('returns correct model for existing id', function () {
        $product = Product::factory()->create(['name' => 'Buscavel']);

        $result = $this->repository->findById($product->id);

        expect($result)->toBeInstanceOf(Product::class)
            ->and($result->id)->toBe($product->id);
    });

    // verifica que findById lanca exception para ID que nao existe no banco
    it('throws ModelNotFoundException for nonexistent id', function () {
        expect(fn () => $this->repository->findById(99999))
            ->toThrow(ModelNotFoundException::class);
    });

    // verifica que update aplica as alteracoes e retorna model com os novos valores
    it('updates product fields and returns updated model', function () {
        $product = Product::factory()->create(['name' => 'Antigo']);

        $result = $this->repository->update($product->id, ['name' => 'Novo']);

        expect($result->name)->toBe('Novo');
        $this->assertDatabaseHas('products', ['id' => $product->id, 'name' => 'Novo']);
    });

    // verifica que delete remove o registro do banco de dados
    it('deletes product from database', function () {
        $product = Product::factory()->create();

        $this->repository->delete($product->id);

        $this->assertDatabaseMissing('products', ['id' => $product->id]);
    });
});
```
