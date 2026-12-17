---
name: skill-design-visual
tags:
  - skill/design
  - skill/ui
description: "Design visual de telas, banners, posts e artes gráficas: briefing, direções criativas, composição, tipografia, cor, repertório criativo, ferramentas (HTML/SVG para PNG, Pillow, ffmpeg) e autocrítica com o script design.py. Use ao criar, ajustar ou revisar layout, banner, arte, mockup ou identidade visual."
---

# Skill: design visual

> **Precedência:** a marca e as regras do projeto (tokens, fontes, cores, motor de render) vencem esta skill. Pedido explícito do usuário vence os dois.

Objetivo: peças que comunicam uma coisa só, rápido, para quem vai ver, com uma ideia visual própria. Bonito é consequência; o critério é o objetivo cumprido.

## 1. Briefing (antes de desenhar)
Tire do pedido, ou do arquivo atual quando for ajuste:
- **Objetivo:** o que a pessoa deve entender, sentir ou fazer depois de ver.
- **Onde aparece:** canal, tamanho, tela de quem vê (celular, monitor), fundo claro ou escuro ao redor.
- **Mensagem principal** em uma frase e **texto obrigatório** (título, apoio, chamada, dados, data).
- **Marca:** cores, fontes, logo, tom. Em projeto, leia os tokens e a peça atual antes.
- **Restrições técnicas:** motor de render, fontes disponíveis no destino, peso máximo do arquivo.

Faltou canal/tamanho, texto obrigatório ou marca, e isso muda o resultado: pergunte numa pergunta só. O resto, assuma e diga o que assumiu.

## 2. Formatos de referência
Se o pedido trouxer outra medida, ela vence.

| Peça | Tamanho (px) | Cuidado |
|---|---|---|
| Instagram retrato | 1080×1350 | Formato que mais ocupa o feed. Na grade do perfil aparece recortado em 3:4: essencial no centro. |
| Instagram quadrado | 1080×1080 | |
| Story, Reels, Status | 1080×1920 | Deixe ~250 px livres em cima e embaixo (interface do app). |
| LinkedIn | 1200×627, 1080×1080 ou 1080×1350 | Retrato ocupa mais o feed. |
| Prévia de link (OG) | 1200×630 | Pode ser recortada em quadrado: título longe das bordas. |
| Miniatura do YouTube | 1280×720 | Canto inferior direito tem a duração do vídeo. |
| X (Twitter) | 1600×900 | |
| Imagem em conversa (Telegram, WhatsApp) | 1080 de largura | Aparece com ~1/3 do tamanho no celular. |
| Banner de site (hero) | 1440×600 a 1440×800, e versão 390 de largura | Texto não pode depender da imagem de fundo para ser lido. |
| Cabeçalho de e-mail | 600 de largura (exporte 1200) | Muitos clientes bloqueiam imagem: o texto essencial vai no HTML. |
| Tela de app | 390×844 | Tablet 834×1194; desktop 1440×900. |
| Ícone | 512×512 | Tem de ser reconhecível em 32×32. |

Em peça social com 1080 de largura, texto de leitura com 32 px ou mais; nada abaixo de 24 px.

## 3. Processo
1. **Briefing** (seção 1).
2. **Conceito:** escreva a mensagem e 3 adjetivos do clima (ex.: "calmo, técnico, confiável"). Escolha a ideia visual antes de cor e fonte: que imagem, forma ou contraste traduz a mensagem?
3. **Direções:**
   - Pedido aberto (arte nova, sem referência fechada): 3 direções realmente diferentes, com o mesmo texto: uma tipográfica, uma gráfica ou ilustrativa, e uma ousada que quebra uma convenção do canal. Renderize as três e junte com `folha`. Apresente com uma linha de porquê cada.
   - Pedido fechado (ajuste, nova versão de peça existente, tela com padrão definido): uma direção só, coerente com o que existe.
   - Sem o usuário olhando (tarefa delegada): escolha a direção que melhor cumpre o objetivo e cite as outras em uma linha no relatório.
4. **Alta fidelidade:** grid, tipografia, cor e conteúdo real.
5. **Render e autocrítica** (seção 9), no mínimo 2 rodadas. A primeira sempre tem problema.
6. **Entrega** (seção 11).

## 4. Composição
- Um ponto focal. No máximo 3 níveis de hierarquia (título, apoio, detalhe). Teste de relance: o que se vê primeiro tem de ser a mensagem principal.
- Espaçamento em múltiplos de 8 (4 para ajuste fino). Margem externa de peça social: 64 a 96 px em 1080.
- Poucas linhas-guia de alinhamento. Texto com mais de 2 linhas, alinhado à esquerda. Centralizar tudo é a saída preguiçosa.
- Agrupe por significado: proximidade e espaço vazio antes de linha ou caixa.
- Contraste de escala decidido: título 4 a 8 vezes o texto de apoio. Diferença tímida (24 contra 28) parece erro.
- Peça social carrega no máximo ~20 palavras. O resto vai na legenda.

## 5. Tipografia
- No máximo 2 famílias: uma com personalidade para títulos, uma neutra para leitura. Peso e tamanho fazem a hierarquia.
- Escala modular: razão 1,25 em tela; 1,333 a 1,5 em peça gráfica.
- Altura de linha: 0,9 a 1,1 em título grande; 1,4 a 1,6 em texto corrido. Linha de 45 a 75 caracteres.
- Título grande: espaçamento entre letras levemente negativo. Caixa-alta pequena: positivo (0,05 a 0,12em).
- Números em painel ou tabela: `font-variant-numeric: tabular-nums`.
- Tela de app ou site: corpo com 16 px ou mais; legenda com 12 px ou mais.
- Fontes do Windows, sem instalar nada:
  - neutras: Segoe UI Variable (Display para títulos, Text para leitura);
  - condensada geométrica, boa para títulos e números: Bahnschrift;
  - serifadas: Georgia, Cambria, Sitka;
  - humanistas: Candara, Corbel;
  - mono: Consolas;
  - de impacto e decorativas, só com intenção: Impact, Gabriola.
- Web fonts (Google Fonts) só se o projeto já usa ou o usuário aprovar. Numa peça que vira PNG, o render espera a fonte carregar; confira na imagem se ela de fato apareceu.

## 6. Cor
- Parta da marca. Sem marca: 1 cor de destaque, neutros levemente tingidos por ela e cores de função (sucesso, erro, alerta) só onde houver significado.
- Proporção 60-30-10: fundo, superfícies e texto, destaque.
- Contraste medido com `contraste`, não no olho:
  - texto normal: 4,5:1 ou mais;
  - texto grande (24 px, ou 19 px em negrito) e ícone: 3:1 ou mais.
- Cor nunca é o único sinal: alta e queda levam seta ou sinal, além de verde e vermelho.
- Modo escuro:
  - fundo entre #0b0c10 e #16181d, não preto puro;
  - texto longo em ~#e4e4e7, não branco puro;
  - destaque menos saturado que no claro.
- Gradiente entre cores vizinhas ou do mesmo matiz. Duas cores opostas viram lama no meio.

## 7. Repertório criativo
Use 1 ou 2 por peça, não todos.
- **Tipografia como imagem:** palavra-chave enorme, cortada pela borda, sobreposta a uma forma; contraste entre peso fino e preto.
- **Grid quebrado:** um elemento sai da grade ou sangra para fora do quadro.
- **Geometria e padrão por código:** SVG `pattern`, grade de pontos, arcos, repetição com variação.
- **Textura:** granulado (`feTurbulence` em SVG ou ruído com Pillow) sobre gradiente, para tirar o aspecto de plástico.
- **Dado como herói:** o número ou o gráfico é a peça (barra, anel, sparkline), não um enfeite ao lado.
- **Metáfora visual:** um objeto simples que traduz a ideia (escudo é proteção, degrau é progresso), desenhado em vetor.
- **Foto tratada** (só a que o usuário enviar): duotone, recorte em forma, véu de cor, fundo desfocado.
- **Cor inesperada dentro da marca:** inverter fundo e destaque, ou peça monocromática.
- **Ritmo:** um módulo repetido com uma variação que puxa o olho.

Evite, porque parece genérico ou amador:
- gradiente roxo e azul sem relação com a marca;
- vidro fosco (glassmorphism) sem motivo;
- bolhas 3D;
- emoji como ícone;
- sombra pesada;
- mais de 3 cores de destaque;
- tudo centralizado;
- texto sobre foto sem véu ou gradiente;
- ícones de famílias diferentes;
- lorem ipsum ou "Seu título aqui" na entrega.

## 8. Ferramentas

| Para | Use |
|---|---|
| Tela, banner, post com texto | HTML + CSS com `html, body` no tamanho exato da peça e `overflow: hidden`; PNG pelo `design.py render`. |
| Vetor, ícone, ilustração, peça gerada por servidor | SVG à mão, com `viewBox`. Se a produção converte SVG com rsvg ou resvg, teste também nesse conversor e com as fontes do servidor: sem script, sem `foreignObject`, sem imagem externa. |
| Foto, textura, recorte, duotone, conversão | Python com Pillow. |
| Animação curta | Quadros em PNG e `ffmpeg` (abaixo). |
| Wireframe e fluxo entre telas | MCP `excalidraw`, se estiver na sua lista; se não, HTML em tons de cinza. |
| Protótipo navegável | HTML, CSS e JS sem framework numa pasta. Hospedar com `openbot-site-hosting` só com ordem explícita do usuário: a hospedagem é pública. |
| Ícones | SVG próprio (grade 24, traço 2, pontas arredondadas, uma família) ou o pacote que o projeto já usa. |

- **Não há gerador de imagem por IA.** Ilustração é vetor feito por você; foto vem do usuário.
- **Foto de banco** (Unsplash, Pexels): sugira termos de busca e deixe o usuário escolher e enviar. Nunca use imagem achada em busca sem licença, nem logo ou marca de terceiros.

Script de apoio: `.claude/skills/skill-design-visual/ferramentas/design.py` no seu workspace (em provedor que não é Claude, troque `.claude` por `.agents`). Python 3.10+ com Pillow; o `render` usa Edge ou Chrome sem janela. Nos comandos abaixo, `design.py` é esse caminho completo.

```
python design.py render peca.html --tamanho 1080x1350 [--escala 2] [--transparente] [-o peca.png]
python design.py render arte.svg                       # tamanho lido do próprio SVG
python design.py folha a.png b.png c.png --rotulos "A tipográfica,B geométrica,C ousada" -o direcoes.png
python design.py revisar peca.png                      # reduzida, desfocada, cinza e miniatura lado a lado; mede as margens
python design.py contraste "#e4e4e7" "#0e0f13" "#a78bfa" "#0e0f13"   # pares texto fundo
python design.py paleta referencia.png --cores 6       # cores exatas dominantes de um logo ou tela
python design.py exportar peca.png --larguras 1080,540 --formatos png,webp,jpg --pasta export
```

Animação com `ffmpeg`, a partir de `quadro_001.png`, `quadro_002.png`…:
```
ffmpeg -framerate 12 -i quadro_%03d.png -vf "split[a][b];[a]palettegen[p];[b][p]paletteuse" banner.gif
ffmpeg -framerate 30 -i quadro_%03d.png -pix_fmt yuv420p banner.mp4
```

## 9. Autocrítica (obrigatória antes de entregar)
Renderize e **olhe o PNG**: não julgue pelo código. Rode `revisar` e confira:
1. **Hierarquia:** na versão desfocada, a mancha mais forte é a mensagem principal, e não um enfeite?
2. **Leitura no tamanho de uso:** na reduzida e na miniatura, título e chamada ainda se leem?
3. **Contraste:** cada par de texto e fundo medido com `contraste`; na versão cinza, texto e fundo se separam.
4. **Integridade:** nada cortado, sobreposto ou encostado na borda; zonas seguras respeitadas; enfeite não cobre texto. O `revisar` mede as margens e avisa abaixo de 6% da largura: título grande costuma estourar a margem direita. Não afirme margem que não mediu.
5. **Alinhamento:** bordas na mesma linha-guia e espaçamentos repetidos iguais.
6. **Casos extremos** (quando a peça recebe dados): título longo, nome longo, número grande e negativo, lista vazia. Renderize esses casos.
7. **Texto:** ortografia e acentos certos, sem lorem ipsum, dado de exemplo rotulado como exemplo.
8. **Pedido:** tamanho, canal, texto obrigatório e marca conferem.

Corrija e renderize de novo. Só diga que ficou bom depois de ver a imagem final.

## 10. Telas (interface)
- Comece pela tarefa da pessoa na tela e pelo conteúdo real. Wireframe em cinza antes de cor.
- Celular primeiro (390 de largura), depois desktop (1440). Alvo de toque com 44×44 px ou mais.
- Desenhe pelo menos os estados vazio e erro; quando couber, também carregando, conteúdo longo e sem permissão.
- Componentes repetidos idênticos (botão, campo, card); um único botão primário por tela.
- Tokens como variáveis CSS (`--cor-*`, `--espaco-*`, `--raio-*`, `--fonte-*`), prontos para o `global.css` do projeto.
- Spec para quem implementa: medidas, tokens usados, estados e o comportamento em telas menores.

## 11. Entrega
- Arte avulsa: pasta `designs/AAAA-MM-DD_<tema>/` no seu workspace com:
  - o arquivo-fonte editável (`.html` ou `.svg`);
  - o PNG final, e também @2x quando for tela ou web;
  - a folha de direções, quando houver;
  - `notas.md` com paleta (hex), fontes, medidas e decisões.
- Projeto: só os arquivos de visual citados na tarefa; os renders de teste ficam fora do repositório.
- Na resposta: a imagem final (ou o caminho do PNG); o conceito e as decisões em 3 a 5 linhas; o que verificou (contrastes, casos extremos); o que ficou sem verificar.

## 12. Erros comuns
- **Enfeite por cima do texto:** elemento com `position: absolute` é pintado sobre o texto que vem antes dele. Dê `position: relative; z-index: 1` ao conteúdo.
- **Fonte trocada sem aviso:** a fonte não carregou e o render caiu na padrão. Confira na imagem.
- **PNG em tamanho errado:** barra de rolagem ou `body` maior que a peça. Confira as dimensões que o `render` imprime.
- **Sombra e brilho para salvar contraste ruim:** resolva com cor e tamanho.
- **Bonito no monitor, ilegível no celular:** sempre olhe a versão reduzida.
- **Muito texto na arte:** corte até a mensagem principal caber num relance.
- **Direções que são a mesma ideia com outra cor:** direção diferente muda o conceito, não só a paleta.
