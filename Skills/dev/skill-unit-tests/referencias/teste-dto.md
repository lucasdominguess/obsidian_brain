# Exemplo de teste: 3a. CommandDTO e ResponseDTO (Unit puro)

Parte da skill-unit-tests (seção 3). Adapte nomes, rotas e envelope ao projeto; o padrão de pasta e de runner vem do Perfil.

```php
<?php

namespace Tests\Unit\DTOs;

use App\DTOs\Product\ProductDTO;
use App\DTOs\Product\ProductResponseDTO;
use App\Models\Product\Product;

// agrupa todos os testes do ProductDTO
describe('ProductDTO', function () {

    // verifica que todos os campos obrigatorios sao mapeados corretamente do payload
    it('maps required fields from validated array', function () {
        $dto = ProductDTO::fromRequest([
            'name'  => 'Produto Teste',
            'price' => 29.99,
            'active' => true,
        ]);

        expect($dto->name)->toBe('Produto Teste')
            ->and($dto->price)->toBe(29.99)
            ->and($dto->active)->toBeTrue();
    });

    // verifica que campos nulos sao removidos no toArray (permite update parcial)
    it('filters null fields in toArray', function () {
        $dto = ProductDTO::fromRequest([
            'name'        => 'Produto',
            'description' => null,
        ]);

        expect($dto->toArray())->not->toHaveKey('description');
    });

    // verifica que false e 0 nao sao removidos junto com nulos no toArray
    it('keeps false and zero values in toArray', function () {
        $dto = ProductDTO::fromRequest([
            'name'   => 'Produto',
            'active' => false,
            'stock'  => 0,
        ]);

        expect($dto->toArray())
            ->toHaveKey('active')
            ->toHaveKey('stock');
    });
});

// agrupa todos os testes do ProductResponseDTO
describe('ProductResponseDTO', function () {

    // verifica que fromModel projeta os campos corretos a partir do modelo Eloquent
    it('projects fields from model', function () {
        $model = Product::factory()->make([
            'name'  => 'Produto Factory',
            'price' => 19.99,
        ]);

        $dto = ProductResponseDTO::fromModel($model);

        expect($dto->name)->toBe('Produto Factory')
            ->and($dto->price)->toBe(19.99);
    });

    // verifica que campos nulos aparecem como null no toArray (nao sao filtrados)
    it('preserves null fields in toArray', function () {
        $model = Product::factory()->make(['description' => null]);
        $dto   = ProductResponseDTO::fromModel($model);

        expect($dto->toArray())->toHaveKey('description')
            ->and($dto->toArray()['description'])->toBeNull();
    });
});
```
