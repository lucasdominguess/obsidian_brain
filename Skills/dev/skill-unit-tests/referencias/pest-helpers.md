# Helpers e hooks do Pest

Parte da skill-unit-tests (seção 5).

```php
// setup antes de cada teste no describe
beforeEach(function () {
    $this->mock = $this->createMock(MinhaInterface::class);
});

// verifica instancia
expect($result)->toBeInstanceOf(MinhaClasse::class);

// verifica array completo
expect($result->toArray())->toMatchArray(['name' => 'Teste', 'active' => true]);

// verifica chave presente / ausente
expect($array)->toHaveKey('name');
expect($array)->not->toHaveKey('password');

// verifica exception lancada
expect(fn () => $service->findById(999))->toThrow(ModelNotFoundException::class);

// verifica que relacao esta carregada no model
expect($model->relationLoaded('category'))->toBeTrue();

// testa multiplos inputs com o mesmo teste
it('rejects invalid status', function (string $status) {
    // ...
})->with(['invalido', 'pendente_x', '']);

// verifica banco
$this->assertDatabaseHas('products', ['name' => 'Produto']);
$this->assertDatabaseMissing('products', ['id' => $id]);
```
