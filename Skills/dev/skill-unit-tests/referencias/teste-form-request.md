# Exemplo de teste: 3e. FormRequest (via HTTP)

Parte da skill-unit-tests (seção 3). Adapte nomes, rotas e envelope ao projeto; o padrão de pasta e de runner vem do Perfil.

```php
// agrupa os testes de validacao do FormRequest de criacao de produto
describe('ProductRequest validation', function () {

    // verifica que price e obrigatorio ao criar produto
    it('requires price on create', function () {
        $user = User::factory()->create();

        $this->actingAs($user)
            ->postJson('/api/v1/product', ['name' => 'Produto sem preco'])
            ->assertStatus(422)
            ->assertJsonStructure(['errors' => ['price']]);
    });

    // verifica que status invalido e rejeitado pelo FormRequest
    it('rejects invalid status value', function () {
        $user = User::factory()->create();

        $this->actingAs($user)
            ->postJson('/api/v1/product', [
                'name'   => 'Produto',
                'price'  => 10.00,
                'status' => 'invalido',
            ])
            ->assertStatus(422)
            ->assertJsonStructure(['errors' => ['status']]);
    });
});
```
