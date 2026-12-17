# Exemplo de teste: 3d. Controller (Feature HTTP)

Parte da skill-unit-tests (seção 3). Adapte nomes, rotas e envelope ao projeto; o padrão de pasta e de runner vem do Perfil.

```php
<?php

namespace Tests\Feature\Http;

use App\Models\Accout\User;
use App\Models\Product\Product;
use Illuminate\Foundation\Testing\RefreshDatabase;

uses(RefreshDatabase::class);

// agrupa todos os testes dos endpoints de produto
describe('Product endpoints', function () {

    // verifica que POST /product cria o produto e retorna 201 com os dados no envelope
    it('creates a product and returns 201', function () {
        $user = User::factory()->create();

        $response = $this->actingAs($user)
            ->postJson('/api/v1/product', [
                'name'  => 'Produto Novo',
                'price' => 29.99,
            ]);

        $response->assertStatus(201)
            ->assertJsonPath('success', true)
            ->assertJsonPath('data.name', 'Produto Novo');

        $this->assertDatabaseHas('products', ['name' => 'Produto Novo']);
    });

    // verifica que POST /product retorna 422 quando o campo name esta ausente
    it('returns 422 when name is missing on create', function () {
        $user = User::factory()->create();

        $this->actingAs($user)
            ->postJson('/api/v1/product', ['price' => 10.00])
            ->assertStatus(422)
            ->assertJsonPath('success', false)
            ->assertJsonStructure(['errors' => ['name']]);
    });

    // verifica que GET /product lista todos os produtos com estrutura de paginacao
    it('lists products with pagination structure', function () {
        $user = User::factory()->create();
        Product::factory()->count(3)->create();

        $this->actingAs($user)
            ->getJson('/api/v1/product')
            ->assertStatus(200)
            ->assertJsonPath('success', true)
            ->assertJsonStructure(['data' => ['items', 'pagination']]);
    });

    // verifica que GET /product/:id retorna os dados do produto correto
    it('returns correct product on show', function () {
        $user    = User::factory()->create();
        $product = Product::factory()->create(['name' => 'Detalhado']);

        $this->actingAs($user)
            ->getJson("/api/v1/product/{$product->id}")
            ->assertStatus(200)
            ->assertJsonPath('data.name', 'Detalhado');
    });

    // verifica que GET /product/:id retorna 404 para produto inexistente
    it('returns 404 for nonexistent product', function () {
        $user = User::factory()->create();

        $this->actingAs($user)
            ->getJson('/api/v1/product/99999')
            ->assertStatus(404)
            ->assertJsonPath('success', false);
    });

    // verifica que PUT /product/:id atualiza o produto e retorna os dados novos
    it('updates product and returns updated data', function () {
        $user    = User::factory()->create();
        $product = Product::factory()->create(['name' => 'Antigo']);

        $this->actingAs($user)
            ->putJson("/api/v1/product/{$product->id}", ['name' => 'Atualizado'])
            ->assertStatus(200)
            ->assertJsonPath('data.name', 'Atualizado');

        $this->assertDatabaseHas('products', ['id' => $product->id, 'name' => 'Atualizado']);
    });

    // verifica que DELETE /product/:id remove o produto e retorna sucesso
    it('deletes product and returns success', function () {
        $user    = User::factory()->create();
        $product = Product::factory()->create();

        $this->actingAs($user)
            ->deleteJson("/api/v1/product/{$product->id}")
            ->assertStatus(200)
            ->assertJsonPath('success', true);

        $this->assertDatabaseMissing('products', ['id' => $product->id]);
    });

    // verifica que rotas protegidas retornam 401 sem autenticacao
    it('returns 401 when unauthenticated', function () {
        $this->getJson('/api/v1/product')->assertStatus(401);
    });
});
```
