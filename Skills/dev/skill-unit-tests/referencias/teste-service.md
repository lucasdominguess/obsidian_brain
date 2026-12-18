# Exemplo de teste: 3b. Service (Unit + createMock)

Parte da skill-unit-tests (seção 3). Adapte nomes, rotas e envelope ao projeto; o padrão de pasta e de runner vem do Perfil.

```php
<?php

namespace Tests\Unit\Services;

use App\Contracts\Repositories\Product\ProductRepositoryInterface;
use App\DTOs\Product\ProductDTO;
use App\DTOs\Product\ProductResponseDTO;
use App\Models\Product\Product;
use App\Services\Product\ProductService;
use Illuminate\Database\Eloquent\ModelNotFoundException;

// agrupa todos os testes do ProductService
describe('ProductService', function () {

    beforeEach(function () {
        $this->repositoryMock = $this->createMock(ProductRepositoryInterface::class);
        $this->service        = new ProductService($this->repositoryMock);
    });

    // verifica que store persiste o produto e retorna um ResponseDTO valido
    it('stores a product and returns ResponseDTO', function () {
        $dto   = ProductDTO::fromRequest(['name' => 'Teste', 'price' => 10.00]);
        $model = Product::factory()->make(['name' => 'Teste', 'price' => 10.00]);

        $this->repositoryMock
            ->expects($this->once())
            ->method('create')
            ->with($dto->toArray())
            ->willReturn($model);

        $result = $this->service->store($dto);

        expect($result)->toBeInstanceOf(ProductResponseDTO::class)
            ->and($result->name)->toBe('Teste');
    });

    // verifica que findById retorna ResponseDTO quando o produto existe
    it('returns ResponseDTO for existing product', function () {
        $model = Product::factory()->make(['id' => 1, 'name' => 'Existente']);

        $this->repositoryMock
            ->expects($this->once())
            ->method('findById')
            ->with(1)
            ->willReturn($model);

        $result = $this->service->findById(1);

        expect($result)->toBeInstanceOf(ProductResponseDTO::class);
    });

    // verifica que findById lanca exception quando o produto nao e encontrado
    it('throws ModelNotFoundException when product does not exist', function () {
        $this->repositoryMock
            ->expects($this->once())
            ->method('findById')
            ->with(999)
            ->willThrowException(new ModelNotFoundException());

        expect(fn () => $this->service->findById(999))
            ->toThrow(ModelNotFoundException::class);
    });

    // verifica que update passa os dados corretos ao repository e retorna ResponseDTO atualizado
    it('updates product and returns updated ResponseDTO', function () {
        $dto   = ProductDTO::fromRequest(['name' => 'Atualizado']);
        $model = Product::factory()->make(['id' => 1, 'name' => 'Atualizado']);

        $this->repositoryMock
            ->expects($this->once())
            ->method('update')
            ->with(1, $dto->toArray())
            ->willReturn($model);

        $result = $this->service->update(1, $dto);

        expect($result)->toBeInstanceOf(ProductResponseDTO::class)
            ->and($result->name)->toBe('Atualizado');
    });

    // verifica que destroy delega a exclusao ao repository sem retornar dados
    it('destroys product by delegating to repository', function () {
        $this->repositoryMock
            ->expects($this->once())
            ->method('delete')
            ->with(1);

        $this->service->destroy(1);
    });
});
```

**Sintaxe de referencia rapida do createMock:**

```php
// retorna um valor fixo
->expects($this->once())->method('nomeMetodo')->willReturn($valor);

// lanca uma exception
->expects($this->once())->method('nomeMetodo')->willThrowException(new MinhaException());

// aceita qualquer numero de chamadas
->expects($this->any())->method('nomeMetodo')->willReturn($valor);

// garante que o metodo NUNCA foi chamado
->expects($this->never())->method('nomeMetodo');

// retorna valores diferentes em chamadas consecutivas
->expects($this->exactly(2))->method('nomeMetodo')
    ->willReturnOnConsecutiveCalls($valor1, $valor2);
```
