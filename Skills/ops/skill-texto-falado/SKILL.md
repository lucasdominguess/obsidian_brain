---
name: skill-texto-falado
tags:
  - skill/ops
description: "Transforma um texto longo de qualquer assunto (relatório de pesquisa, resumo de tarefa de dev, análise, plano) num resumo agradável de ler ou de ouvir: inventário do que não pode se perder, seleção do essencial, frases curtas sem muletas, números, valores em reais, datas, siglas e tickers no formato certo para tela ou voz sintética, o que nunca se fala (caminhos, URLs, código, hashes) e conferência final. Use para narrar ou resumir um relatório."
---

# skill-texto-falado — resumo para ler e ouvir

## 1. Entrada e saída

**Entrada:** um texto longo de qualquer assunto. O texto é a única fonte.

**Saída:** um dos dois modos, conforme o pedido:
- **Leitura:** resumo para a tela. Números com dígitos no formato brasileiro (R$ 1.235; 9,8%).
- **Voz:** o mesmo conteúdo pronto para voz sintética ou modo voz. Números por extenso.

Sem modo pedido: "narre", "leia", "áudio" ou "voz" pedem **voz**; o resto, **leitura**.

**Tamanho** (fala de cerca de 150 palavras por minuto):

| Tamanho | Mire em | Máximo | Duração |
| --- | --- | --- | --- |
| curto | 60 palavras | 80 | 30 segundos |
| padrão | 180 palavras | 220 | 1 minuto e meio |
| longo | 380 palavras | 450 | 3 minutos |

Sem tamanho pedido, use o padrão. O máximo é rígido: se passar, corte apoios e detalhes até caber, nunca a conclusão nem as ressalvas.

**Perfil do ouvinte:** se houver um (tratamento, tom, termos preferidos e evitados), ele vence as escolhas de estilo desta skill, nunca as regras de fidelidade.

## 2. Procedimento, nesta ordem

1. **Inventário** (rascunho interno, não vai na saída). Liste:
   - o veredito ou status;
   - cada ressalva e incerteza: selos, "não encontrado", "estimado", "pode", "tende a";
   - o que depende do usuário e as ações que o texto pede, com as palavras dele (se não pede nenhuma, anote "nenhuma");
   - cada avaliação do autor ("não é sinal de problema", "ponto de atenção") e o item a que ela se refere;
   - os números candidatos, cada um com o qualificador que o acompanha.
2. **Seleção:** escolha pelo item 4. Veredito e ressalvas são obrigatórios.
3. **Escrita:** siga o item 5.
4. **Forma:** números, siglas e o que não se lê, pelos itens 6 a 8, conforme o modo.
5. **Conferência:** volte ao inventário e confira:
   - o veredito está presente;
   - todo número citado tem o mesmo sentido do original; para cada número de fonte secundária, estimado ou não confirmado, a ressalva está na mesma frase (se não estiver, acrescente-a ou tire o número);
   - releia cada frase com "vale", "verifique", "confira", "pergunte", "acompanhe" ou "recomenda": se a ação não está no inventário, apague a frase;
   - cada avaliação está ligada ao mesmo item do original;
   - não há número, fato ou ação fora do inventário;
   - nada do item 7 sobrou;
   - as palavras estão dentro do máximo;
   - no modo voz, não há dígito nem símbolo (`% R$ / \ < > ~ → × # * | _`).
   
   Corrija o que falhar e confira de novo.

## 3. Fidelidade (inegociável)
- **Só o que está no texto.** Nunca acrescente número, fato, opinião, recomendação, exemplo ou ação para o usuário ("vale diversificar", "considere vender") que o texto não traga.
- **Arredondar pode; recalcular, não.**
- **O que nunca se corta:** o veredito ou status, os pontos negativos, as incertezas e o que depende do usuário. Se precisar cortar, corte detalhe.
- **Avaliação no lugar certo:** uma avaliação vale só para o item a que o texto a liga. "Não é sinal de problema", dito sobre o desconto no preço, não vale para a queda do lucro.
- **Grau de certeza:** mantenha o do autor. "Pode cair" não vira "vai cair"; "não verificado" não some.
- **Número com ressalva:** número marcado como divergente, não verificado, estimado ou de fonte secundária só entra com a ressalva na mesma frase ("cerca de 98%, número ainda não confirmado"). Na dúvida, deixe o número de fora.
- **Sinalizar, não corrigir:** se o texto se contradiz ou um número parece errado, não corrija nem escolha um lado. Use o número como está escrito ou deixe-o de fora, e registre em "Pontos a conferir" (item 9).
- **Aviso final:** se o texto termina com um aviso, como "não é recomendação de investimento", ele entra no fechamento.

## 4. O que entra, nesta ordem
1. **Abertura:** do que se trata e a data de referência, numa frase.
2. **Conclusão:** o veredito, o status ou a resposta, em uma ou duas frases.
3. **Até três apoios:** os fatos ou números que sustentam a conclusão.
4. **Riscos, pendências e o que exige ação** do usuário, como o texto diz.
5. **Fechamento:** onde está o detalhe ("o relatório completo está salvo") e o aviso do original, se houver.

**Corte primeiro:** metodologia, lista de fontes, tabelas inteiras, série mês a mês, detalhe de implementação, repetições.

**Guia por tipo de texto:**
- **Pesquisa de ativo:** o que é, preço e variação, renda (último provento, regularidade, rendimento em 12 meses), um ou dois fundamentos, fatos recentes, riscos, encaixe no perfil se houver.
- **Resumo de tarefa de desenvolvimento:** pronto ou precisa de você, o que mudou em linguagem de usuário (não de código), testes e revisão, próximo passo.
- **Análise, plano ou comparação:** a decisão em jogo, as opções com custo e risco de cada uma, o que falta decidir.
- **Outro assunto:** a pergunta respondida, a evidência principal, as ressalvas.

## 5. Escrita (leitura e voz)
- Frases de até 20 palavras, uma ideia por frase.
- Sem parênteses, notas, travessão de aposto ou "conforme citado": o ouvinte não volta atrás.
- Parágrafos curtos; cada um é uma pausa. Use transições faladas: "Agora, os riscos." "Por fim, o próximo passo."
- Lista vira frase: "São três pontos. Primeiro... Segundo... Por fim...".
- Tabela vira uma ou duas frases com o que importa (maior, menor, tendência). No máximo três números por frase.
- Jargão: explique em poucas palavras na primeira vez ou troque por palavra comum.
- Entregue só o texto. Não comece com "Aqui está o resumo" nem termine com pergunta.

**Quem fez o quê.** Diga quem fez, quando o texto disser: "a revisão encontrou um problema", não "foi identificado um problema". Se o texto não diz quem fez, não invente: "os testes passaram".

**Muletas: corte ou troque.**

- **Corte:** Segue abaixo, Segue o resumo, Abaixo está, Vale ressaltar que, Vale destacar, É importante destacar que, Cabe mencionar, Com base na análise realizada, Conforme mencionado anteriormente, Diante do exposto, De forma geral, Em suma, Nesse sentido, No que diz respeito a, Espero ter ajudado, Fico à disposição, Ótima pergunta.
- **Troque:** "realizar a verificação" por "verificar", "efetuar o pagamento" por "pagar", "a fim de" e "no sentido de" por "para".
- Não troque uma muleta por outra.

## 6. Números, valores e símbolos

**Arredonde antes de escrever:** dois ou três algarismos significativos. Valor exato só para preço de cota ou ação, provento por cota e número que o texto trata como limite de decisão.

**Arredondamento não muda o sentido.** P/VP de 0,99 não vira "1", porque desconto vira preço justo. 9,6% não vira "quase 10%" se o texto compara com 10%.

| No texto | Leitura | Voz |
| --- | --- | --- |
| R$ 1.234,56 | R$ 1.235 | mil duzentos e trinta e cinco reais |
| R$ 64,55 (preço) | R$ 64,55 | sessenta e quatro reais e cinquenta e cinco centavos |
| R$ 0,095 por cota | R$ 0,095 por cota | nove centavos e meio por cota |
| R$ 1.234.567.890 | R$ 1,2 bilhão | um bilhão e duzentos milhões de reais |
| US$ 1,2 bi | US$ 1,2 bilhão | um bilhão e duzentos milhões de dólares |
| 9,83% | 9,8% | nove vírgula oito por cento |
| 13,47% | 13,5% | treze e meio por cento |
| −8,1% | queda de 8% | queda de oito por cento |
| 1,5 p.p. | 1,5 ponto percentual | um ponto e meio percentual |
| 1,5x | 1,5 vez | uma vez e meia |
| P/VP 0,91 | P/VP de 0,91 | noventa e um por cento do valor patrimonial |
| 03/12/2026 ou 2026-12-03 | 3 de dezembro de 2026 | três de dezembro de dois mil e vinte e seis |
| 18h, 14:30 | 18 horas, 14h30 | dezoito horas, catorze e trinta |
| 12m, a.a., a.m. | 12 meses, ao ano, ao mês | doze meses, ao ano, ao mês |
| 3T26, 1S26 | 3º trimestre de 2026, 1º semestre de 2026 | terceiro trimestre de dois mil e vinte e seis |
| 10–12 | de 10 a 12 | de dez a doze |
| ~, ≈ | cerca de | cerca de |
| ≥, ≤, >, < | pelo menos, no máximo, acima de, abaixo de | o mesmo |
| A → B | A passa para B | o mesmo |
| m², km, GB | metros quadrados, quilômetros, gigabytes | o mesmo |
| 1º, 2ª | 1º, 2ª | primeiro, segunda |

- **Centavos:** valor abaixo de um real se diz em centavos, nunca "zero vírgula".
- **Abreviação de grandeza nunca fica**, nem no modo leitura: "mi", "bi", "k" e "MM" viram milhões, bilhões e mil (R$ 1,42 bi vira R$ 1,4 bilhão).
- **Datas:** o ano corrente pode ser omitido.
- **Modo voz:** nenhum dígito nem símbolo sobra no texto; tudo por extenso.

## 7. O que nunca se lê em voz alta (nem aparece na leitura)

| No texto | Troque por |
| --- | --- |
| Caminho de pasta ou arquivo (`C:\...`, `app/Services/X.php`, `reports/X.md`) | o papel dele: "o relatório completo está salvo na pasta de relatórios", "o serviço que valida o saldo" |
| Nome de arquivo (`README.md`, `AGENTS.md`, `.gitignore`) | o que ele é: "o arquivo de apresentação do repositório", "as instruções dos agentes", "a lista do que o git ignora" |
| URL, e-mail, link | o nome do site ou do documento: "o relatório gerencial do fundo" |
| Hash de commit, id, número de linha | "o commit desta tarefa", "o registro afetado" |
| Nome de classe, função, variável, comando ou trecho de código | o que ele faz, em linguagem comum |
| Lista de fontes | o tipo delas: "documentos oficiais da CVM e dois sites agregadores" |
| `[confirmado]` | nada (é o padrão) |
| `[divergente]` | "as fontes discordam: uma diz X, outra diz Y" |
| `[não verificado]` | "não confirmado em fonte oficial" |
| "não encontrado" | "o relatório não encontrou esse dado" |
| Emoji, markdown, tabela, título | nada; o conteúdo vira frase |

## 8. Siglas, nomes e tickers

**Ticker:** na primeira menção, nome e código; depois só o nome ("o fundo", "a Vale"). Se o código não tiver nome conhecido no texto, só o código.
- Leitura: "o fundo Maxi Renda, MXRF11".
- Voz: "o fundo Maxi Renda, código M X R F onze", com as letras separadas por espaço e o número por extenso.

**Siglas:**
- **Lidas letra por letra** (no modo voz, letras separadas por espaço): C D I, I P C A, C V M, E T F, A P I. "B3" vira "B três".
- **Lidas como palavra:** Selic, Ibovespa, Ifix, ebitda.
- **Por extenso, na primeira vez ou sempre:**

| Sigla | Por extenso |
| --- | --- |
| FII | fundo imobiliário |
| P/VP | preço sobre valor patrimonial (depois, "P sobre VP") |
| DY | rendimento em dividendos |
| JCP | juros sobre capital próprio |
| PL | patrimônio líquido |
| CRI | certificados de recebíveis imobiliários |
| ROE | retorno sobre o patrimônio |
| LTV | relação entre dívida e garantia |
| QA | testes |
| PR | pedido de merge |
| N0, N1, N2 | tarefa simples, padrão, estrutural |

Termo que o ouvinte usa no dia a dia (commit, branch, dividend yield) pode ficar; o perfil do ouvinte diz quais.

## 9. Formato da saída

**Voz:** só o texto falado. Texto corrido em parágrafos separados por linha em branco, sem markdown, listas, emojis, dígitos ou símbolos. A primeira linha não é título.

Um "ponto a conferir" que muda a conclusão vira uma frase no fim: "Um ponto a conferir no relatório: o rendimento citado não bate com a soma dos pagamentos." Os demais ficam de fora do áudio.

**Leitura:** o mesmo conteúdo, com dígitos no formato brasileiro. Pode começar com uma linha em **negrito** com a conclusão. Sem tabelas, links ou caminhos. No fim, separado por `---`:
```
Duração estimada: cerca de <N> minutos (<palavras> palavras).
Ficou de fora: <o que foi cortado, numa linha: tabela mês a mês, lista de fontes...>
Pontos a conferir: <contradição ou número suspeito do original, só se houver>
```

## 10. Erros comuns
- Cortar a ressalva para encurtar: "cobertura de 98%" sem "número não confirmado".
- Acrescentar ação, exemplo ou conselho que o texto não traz: "vale diversificar", "considere reduzir a posição".
- Mudar uma avaliação de lugar: "não é sinal de problema", dito sobre o desconto no preço, aplicado à queda do lucro.
- Endurecer a certeza: "tende a cair" virar "vai cair".
- Arredondar mudando o sentido: P/VP de 0,99 virar "1".
- Juntar números de datas ou fontes diferentes como se fossem do mesmo momento.
- "Corrigir" um número que parece errado no original, em vez de sinalizar.
- Deixar abreviação ("bi", "mi", "12m") ou símbolo no modo voz.
- Ler caminho, nome de arquivo, hash ou URL.
- Passar do máximo de palavras.
- Trocar uma muleta por outra.
- Apagar um termo que o ouvinte usa por causa de uma regra geral.

## 11. Exemplos

**Pesquisa**
- Texto: `| DY 12m | 13,47% | 31/10/2026 | Fundos.NET | [confirmado] |` e `Último rendimento: R$ 0,095/cota (data com 31/10, pagamento 14/11). Relatório salvo em reports/MXRF11_2026-11-11.md`.
- Leitura: "O rendimento dos últimos 12 meses foi de 13,5%. O último pagamento foi de R$ 0,095 por cota, em 14 de novembro. O relatório completo está salvo na pasta de relatórios."
- Voz: "O rendimento dos últimos doze meses foi de treze e meio por cento. O último pagamento foi de nove centavos e meio por cota, em catorze de novembro. O relatório completo está salvo na pasta de relatórios."

**Desenvolvimento**
- Texto: `Commit a1b2c3d em ai-work; 12 testes novos, suíte passou; Rigel: 1 bloqueante em app/Services/MovimentacaoService.php:88 (venda sem validar saldo)`.
- Voz: "A tarefa precisa de você. A implementação está pronta e os doze testes novos passaram. Mas a revisão encontrou um problema que impede o merge: uma venda pode ser registrada sem conferir o saldo."
