---
name: skill-pesquisa-b3
tags:
  - skill/fin
description: "Pesquisa factual de ativos da B3 (ações, FIIs, FIAGROs, ETFs): fontes oficiais por tipo de ativo e atalhos que funcionam (Fundos.NET, CVM Dados Abertos, CVM RAD, B3, RI, gestora), hierarquia de fontes, selos confirmado/divergente/não verificado, datas com/ex/pagamento, checklist de indicadores por tipo e as contas (DY, P/VP, variação). Use em toda pesquisa de ticker."
---

# skill-pesquisa-b3 — fontes e método

## 1. Hierarquia de fontes

**Nível 1 — primária** (documento do emissor, arquivado na CVM ou na B3, ou publicado por ele):
- **FII e FIAGRO:** Fundos.NET (avisos aos cotistas, informe mensal, relatório gerencial, fatos relevantes); CVM Dados Abertos (informe mensal); site da gestora ou administradora.
- **Ação:** CVM RAD (DFP, ITR, fatos relevantes, avisos aos acionistas); site de RI da companhia; CVM Dados Abertos (DFP, ITR, cadastro).
- **ETF:** site da gestora (lâmina, regulamento, carteira, taxa); página do fundo na B3; metodologia do índice no provedor (B3 Índices, S&P, MSCI).
- **B3:** proventos, eventos corporativos (desdobramento, grupamento), cotação oficial de fechamento.

**Nível 2 — agregadores:** Status Invest, Investidor10, Fundamentus, Funds Explorer, FIIs.com.br, Clube FII, Yahoo Finance. Servem para localizar e cruzar; nunca são a única fonte de um número.

**Nível 3 — notícias** (Valor, InfoMoney, Money Times, Suno e afins): explicam o porquê (corte de rendimento, troca de gestão). Nunca dão número.

## 2. Atalhos que funcionam

### FII e FIAGRO — Fundos.NET (comece por aqui)
1. Descubra o CNPJ do fundo (agregador serve; confirme no documento).
2. Liste os documentos, mais recentes primeiro (JSON):
   `https://fnet.bmfbovespa.com.br/fnet/publico/pesquisarGerenciadorDocumentosDados?d=0&s=0&l=100&o[0][dataEntrega]=desc&cnpjFundo={CNPJ_SÓ_DÍGITOS}`
3. Documento estruturado (aviso de rendimento, informe mensal, ata) abre em HTML:
   `https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id={id}`
4. PDF (relatório gerencial, fato relevante):
   `https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id={id}`. PDF longo que não abrir: se houver `pdftotext`, extraia o texto para a sua pasta pessoal (nunca para um projeto) e leia o `.txt`; senão, vira lacuna declarada ("relatório gerencial não lido").

Documentos mais úteis: **Aviso aos Cotistas - Estruturado** (rendimento: valor por cota, data-base, data de pagamento), **Informe Mensal Estruturado** (PL, VP por cota, cotas emitidas, cotistas), **Relatório Gerencial** (carteira, vacância, contratos, CRIs, resultado, comentário da gestão), **Fato Relevante**.

### FII e FIAGRO — CVM Dados Abertos
Informe mensal de todos os fundos, um zip de CSVs por ano; filtre pelo CNPJ (precisa conseguir abrir zip):
- FII: `https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_AAAA.zip`
- FIAGRO: `https://dados.cvm.gov.br/dados/FIAGRO/DOC/INF_MENSAL/DADOS/`

### Ações
- **RI da companhia:** central de resultados (release, ITR, DFP, apresentação) e avisos aos acionistas (proventos). Costuma ser o caminho mais fácil.
- **CVM Dados Abertos:** cadastro `https://dados.cvm.gov.br/dados/CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv`; DFP `https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/`; ITR `https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/`.
- **CVM RAD:** `https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx`. É dinâmico e costuma não abrir por fetch; use o RI, os dados abertos ou um site que republica os documentos da CVM (ex.: a página de documentos do fundo no brfiis.com.br), dizendo que é espelho.

### ETFs
Página do ETF no site da gestora (índice, taxa de administração, patrimônio, carteira, política de distribuição) e regulamento. Para o índice, a metodologia no provedor.

### Cotação
- `https://query1.finance.yahoo.com/v8/finance/chart/{TICKER}.SA?range=1y&interval=1d` — série de fechamentos diários (nível 2).
- Fundamentus — segunda fonte nível 2.
- Sem fonte oficial de cotação, o selo máximo é `[confirmado: 2 fontes nível 2, sem fonte oficial]`.

### Fontes que costumam falhar por fetch
Status Invest (bloqueia, HTTP 403), páginas `sistemaswebb3-listados` da B3 (JavaScript ou HTTP 500), COTAHIST (zip grande), CVM RAD. Uma tentativa só; depois registre a falha e siga pelo atalho.

## 3. Selos
- `[confirmado]`: veio de fonte nível 1, **ou** duas fontes nível 2 independentes concordam e nenhuma nível 1 contradiz.
- `[divergente]`: fontes discordam. Mostre cada versão ("Fonte A: X · Fonte B: Y"). Documento oficial decide; diga qual prevaleceu e por quê.
- `[não verificado]`: só uma fonte nível 2, ou não encontrado.

**Duas fontes nível 1 em conflito:** marque `[divergente]`, mostre as duas e diga qual usou. Padrão: **informe mensal** para PL, VP por cota, cotas e cotistas (tem data-base formal); **relatório gerencial** para carteira, CRIs, resultado e comentários; **aviso aos cotistas** para proventos. Se um deles parecer desatualizado (número repetido do mês anterior), diga.

## 4. Datas e proventos
- Diferencie **data com** (último dia com direito), **data ex** (primeiro dia sem direito) e **data de pagamento**. No aviso estruturado do Fundos.NET, a "data-base" é a data com. Yahoo e Investing mostram data ex.
- Ações: separe dividendo e JCP; informe o valor bruto do aviso e, se o aviso trouxer, o líquido.
- Provento anunciado e ainda não pago entra na tabela dos últimos 12, marcado "anunciado".
- Cotação: diga se é fechamento oficial do pregão (com a data) ou intradiária. Preço de tela, não ajustado.

## 5. Contas (sempre mostre os valores usados)
- **DY 12 meses** = soma dos proventos com data com nos últimos 12 meses ÷ fechamento de referência × 100.
- **P/VP** = fechamento ÷ VP por cota (ou por ação), com a data-base do VP.
- **Variação 12 meses** = fechamento de referência ÷ fechamento de 12 meses antes − 1. Só preço; retorno total (com proventos) vai em linha separada, rotulado.
- **Cobertura** (FII de papel e híbrido) = resultado por cota ÷ rendimento distribuído, mês a mês. Distribuição acima do resultado é ponto de atenção.
- Pares: mesmo segmento (FII: classificação do segmento; ação: setor), mesma data de referência.

## 6. Checklist por tipo

**Todo FII e FIAGRO:** DY 12 meses, P/VP, PL, VP por cota, cotistas, liquidez média diária, histórico de rendimentos (estabilidade), emissões nos últimos 12 meses, taxa de administração e de performance, resultado acumulado ou reserva.

**FII de tijolo e laje:** vacância física e financeira, contratos típicos e atípicos, prazo médio dos contratos, vencimentos e revisionais próximos, concentração por inquilino e por imóvel, localização e padrão dos imóveis, alavancagem e obrigações por aquisição de imóveis.

**FII de papel e FIAGRO:** indexadores (IPCA, CDI), taxa média da carteira, LTV, garantias, concentração por devedor, eventos de crédito e inadimplência, cobertura.

**FII de fundos (FOF) e híbrido:** composição por segmento, ganho de capital na distribuição, dependência de venda de cotas para pagar rendimento.

**Ação:** receita, lucro líquido, margem líquida, ROE, dívida líquida/EBITDA, payout, proventos dos últimos 5 anos, P/L e P/VP frente aos pares (diga o trimestre do ITR ou DFP), segmento de listagem (Novo Mercado, N1, N2), controle e governança, fatos relevantes.

**ETF:** índice de referência e sua metodologia, taxa de administração, diferença de rentabilidade frente ao índice, patrimônio, liquidez, 10 maiores posições, política de distribuição (distribui ou reinveste).

## 7. Eventos dos últimos 12 meses
Fatos relevantes, emissões de cotas ou ações, desdobramentos e grupamentos, troca de gestor ou administrador, mudança na política de distribuição, venda ou compra de ativos relevantes, eventos de crédito.
