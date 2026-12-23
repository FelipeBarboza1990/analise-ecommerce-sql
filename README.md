# Análise de e-commerce em SQL (base Olist)

Um loader em Python carrega a base pública de e-commerce da Olist (99.441 pedidos de 2016 a 2018) em um banco DuckDB. Em cima dele, 14 consultas SQL respondem perguntas de negócio: receita, ticket, categorias, atraso de entrega, avaliação, recompra, RFM, frete, vendedores e pagamento. Um comando roda tudo e grava cada resultado em `reports/` e os gráficos em `docs/`. Este README funciona como uma prova de SQL: para cada pergunta, mostro um trecho da consulta, o resultado e o que ele quer dizer.

**Problema.** A base vem em 9 CSVs separados, com nomes em inglês. Nenhum indicador vem pronto: atraso, nota por pedido e cliente recorrente precisam ser montados. Alguns detalhes mudam o resultado se forem ignorados. O mesmo cliente aparece com um `customer_id` diferente em cada pedido, há pedidos com mais de uma avaliação e a data prevista de entrega não tem hora. O objetivo é responder às perguntas que um time comercial ou de operações faria, com números conferíveis e consultas que outra pessoa consiga ler.

![Nota média da avaliação por atraso na entrega](docs/01_nota_vs_atraso.png)

## Stack

- Python 3.12: pandas (leitura e padronização dos CSVs), requests (download), matplotlib (gráficos)
- DuckDB como banco local, sem servidor. As consultas de `sql/` usam SQL padrão e funções que também existem no PostgreSQL (`DATE_TRUNC`, `EXTRACT`, `INTERVAL`, `PERCENTILE_CONT ... WITHIN GROUP`, `ROLLUP`). Não rodei em um PostgreSQL.
- SQL: CTEs encadeadas, JOIN de até 4 tabelas, `CASE`, window functions (`LAG`, `NTILE`, `ROW_NUMBER`, `RANK`, soma acumulada, percentual do total)
- pytest: 16 testes, sem acesso à rede

## Fonte dos dados

| Dado | Origem | Link exato |
|---|---|---|
| Brazilian E-Commerce Public Dataset by Olist (original) | Kaggle, publicado pela Olist (exige login para baixar) | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Os mesmos CSVs, usados no projeto | Repositório público da Olist no GitHub (`olist/work-at-olist-data`), fixado no commit `d9e4980` | https://github.com/olist/work-at-olist-data/tree/d9e49802f3e92d09ee94ab9ccc5e457f207a8959/datasets |

Data da coleta: 23/12/2026. O `src/extract.py` baixa 7 arquivos de `https://raw.githubusercontent.com/olist/work-at-olist-data/d9e49802f3e92d09ee94ab9ccc5e457f207a8959/datasets/<arquivo>.csv`: clientes, vendedores, produtos, pedidos, itens, pagamentos e avaliações. O de geolocalização (61 MB) fica de fora porque nenhuma pergunta usa. Os 7 arquivos somam 64 MB e não vão para o Git; o download leva poucos segundos. O arquivo de pedidos tem 99.441 linhas, uma por pedido.

Os dados são reais e anonimizados pela própria Olist: clientes, vendedores e produtos aparecem como hashes.

## Arquitetura

```mermaid
flowchart LR
    A[GitHub da Olist<br>7 CSVs] --> E[extract.py]
    E --> R[(data/raw)]
    R --> L[load.py<br>renomeia colunas,<br>converte datas e CEPs]
    S[sql/schema.sql] --> L
    L --> D[(DuckDB<br>data/olist.duckdb)]
    D --> Q[analises.py<br>sql/consultas/01..14]
    Q --> M[reports/*.md e *.csv]
    M --> G[graficos.py]
    G --> I[docs/*.png]
```

Modelo (`sql/schema.sql`), com nomes em português e chaves primárias e estrangeiras:

| Tabela | Linhas | Chave |
|---|---:|---|
| `clientes` | 99.441 | `id_cliente` (um por pedido; a pessoa é o `id_cliente_unico`) |
| `vendedores` | 3.095 | `id_vendedor` |
| `produtos` | 32.951 | `id_produto` |
| `pedidos` | 99.441 | `id_pedido` |
| `itens_pedido` | 112.650 | `id_pedido` + `item` |
| `pagamentos` | 103.886 | `id_pedido` + `sequencia` |
| `avaliacoes` | 99.224 | `id_avaliacao` + `id_pedido` |

**Regra usada em todas as consultas:** só entram pedidos entregues (`status = 'delivered'`), 96.478 dos 99.441. Atraso = data de entrega menos data prevista, as duas sem hora. A data prevista vem sempre às 00:00, então comparar com a hora faria uma entrega no próprio dia contar como atraso.

## As 14 perguntas

Cada pergunta tem um arquivo em [`sql/consultas/`](sql/consultas/) e o resultado completo em [`reports/`](reports/) (Markdown para ler, CSV para reusar). Valores em reais.

### 1. Como evoluiu a receita mês a mês?

[`01_receita_mensal.sql`](sql/consultas/01_receita_mensal.sql) · [resultado](reports/01_receita_mensal.md)

```sql
ROUND(100.0 * (receita - LAG(receita) OVER (ORDER BY mes))
      / LAG(receita) OVER (ORDER BY mes), 1) AS variacao_mes_pct,
SUM(receita) OVER (ORDER BY mes ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS receita_acumulada
```

| mês | pedidos | receita | variação |
|---|---:|---:|---:|
| out/2017 | 4.478 | 648.247,65 | 6,7% |
| nov/2017 | 7.289 | 987.765,37 | 52,4% |
| dez/2017 | 5.513 | 726.033,19 | -26,5% |
| mai/2018 | 6.749 | 977.544,69 | 0,4% |
| ago/2018 | 6.351 | 838.576,64 | -3,4% |

Insight: novembro de 2017, mês da Black Friday, foi o maior da série (+52,4% sobre outubro). Em 2018 a receita estabilizou entre R$ 826 mil e R$ 978 mil por mês. De jan/2017 a ago/2018 foram R$ 13.181.027,13 em produtos.

### 2. Qual o ticket médio?

[`02_ticket_medio.sql`](sql/consultas/02_ticket_medio.sql) · [resultado](reports/02_ticket_medio.md)

```sql
ROUND(CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY valor_total) AS NUMERIC), 2) AS ticket_mediano
...
GROUP BY ROLLUP (ano)
```

| período | pedidos | ticket médio | mediana | sem frete | itens/pedido |
|---|---:|---:|---:|---:|---:|
| 2017 | 43.428 | 159,43 | 103,55 | 137,31 | 1,14 |
| 2018 | 52.783 | 160,17 | 106,78 | 136,75 | 1,14 |
| Total | 96.478 | 159,88 | 105,28 | 137,04 | 1,14 |

Insight: o ticket médio é R$ 159,88, mas metade dos pedidos fica abaixo de R$ 105,28; alguns pedidos caros puxam a média para cima. Quase todo pedido tem um item só (1,14 em média).

### 3. Quais categorias mais faturam?

[`03_top_categorias.sql`](sql/consultas/03_top_categorias.sql) · [resultado](reports/03_top_categorias.md)

```sql
ROUND(100.0 * receita / SUM(receita) OVER (), 1) AS pct_receita,
ROUND(100.0 * SUM(receita) OVER (ORDER BY receita DESC
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
      / SUM(receita) OVER (), 1) AS pct_acumulado
```

| # | categoria | pedidos | receita | % | % acum. |
|---:|---|---:|---:|---:|---:|
| 1 | beleza_saude | 8.647 | 1.233.131,72 | 9,3 | 9,3 |
| 2 | relogios_presentes | 5.495 | 1.166.176,98 | 8,8 | 18,1 |
| 3 | cama_mesa_banho | 9.272 | 1.023.434,76 | 7,7 | 25,9 |
| 10 | brinquedos | 3.804 | 471.286,48 | 3,6 | 62,4 |

Insight: as 10 maiores categorias somam 62,4% da receita. Cama, mesa e banho tem mais pedidos (9.272), mas relógios e presentes fatura quase o mesmo com 5.495, porque o preço médio é R$ 199,04 contra R$ 93,44.

### 4. Em quais estados as entregas mais atrasam?

[`04_atraso_por_uf.sql`](sql/consultas/04_atraso_por_uf.sql) · [resultado](reports/04_atraso_por_uf.md)

```sql
CAST(p.entregue_em AS DATE) - CAST(p.entrega_prevista_em AS DATE) AS dias_atraso
...
ROUND(100.0 * SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_atrasados
```

| # | UF | pedidos | dias até entregar | % atrasados |
|---:|---|---:|---:|---:|
| 1 | AL | 397 | 24,5 | 21,4 |
| 2 | MA | 717 | 21,5 | 17,4 |
| 3 | SE | 335 | 21,5 | 15,2 |
| 8 | RJ | 12.350 | 15,2 | 12,1 |
| 22 | SP | 40.494 | 8,7 | 4,5 |

Insight: o Nordeste concentra os piores índices (Alagoas atrasa 21,4% dos pedidos). O RJ é o 8º pior estado, com 12,1% de atraso e 1.495 pedidos atrasados, contra 4,5% em SP. Amazonas leva 26,4 dias para entregar, mas atrasa só 2,8%: o prazo prometido já é longo.

### 5. O atraso derruba a nota do cliente?

[`05_nota_vs_atraso.sql`](sql/consultas/05_nota_vs_atraso.sql) · [resultado](reports/05_nota_vs_atraso.md)

```sql
ROW_NUMBER() OVER (PARTITION BY id_pedido
                   ORDER BY criada_em DESC, respondida_em DESC, id_avaliacao) AS ordem
...
CASE WHEN dias_atraso <= 0 THEN 'No prazo ou antes'
     WHEN dias_atraso <= 3 THEN '1 a 3 dias de atraso' ...
```

| faixa | pedidos | nota média | % nota 1 ou 2 | % nota 5 |
|---|---:|---:|---:|---:|
| No prazo ou antes | 89.443 | 4,29 | 9,3 | 62,3 |
| 1 a 3 dias de atraso | 1.852 | 3,29 | 32,1 | 33,2 |
| 4 a 7 dias de atraso | 1.748 | 2,10 | 67,6 | 14,1 |
| 8 a 14 dias de atraso | 1.446 | 1,67 | 80,2 | 6,8 |
| 15 dias ou mais | 1.335 | 1,72 | 78,4 | 7,2 |
| Todos os atrasados | 6.381 | 2,27 | 62,4 | 16,5 |

Insight: é a relação mais forte da base. Pedidos no prazo têm nota média 4,29; atrasados, 2,27. Com 1 a 3 dias de atraso a nota já cai um ponto inteiro (3,29), e a partir de 4 dias a maioria dos clientes dá nota 1 ou 2.

### 6. Quantos clientes compram de novo?

[`06_clientes_recorrentes.sql`](sql/consultas/06_clientes_recorrentes.sql) · [resultado](reports/06_clientes_recorrentes.md)

```sql
SELECT c.id_cliente_unico, COUNT(DISTINCT p.id_pedido) AS pedidos, SUM(i.preco + i.frete) AS valor_gasto
FROM pedidos AS p
JOIN clientes AS c ON c.id_cliente = p.id_cliente   -- id_cliente muda a cada pedido
JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
```

| pedidos por cliente | clientes | % clientes | % do valor | gasto médio |
|---|---:|---:|---:|---:|
| 1 | 90.557 | 97,00 | 94,39 | 160,78 |
| 2 | 2.573 | 2,76 | 4,86 | 291,18 |
| 3 ou mais | 228 | 0,24 | 0,75 | 507,66 |

Insight: 97% dos clientes compraram uma vez só. Contar pelo `id_cliente` daria 0% de recompra, porque esse id muda a cada pedido; por isso a consulta agrupa pelo `id_cliente_unico`.

### 7. Coorte de recompra: quem estreou em cada mês voltou?

[`07_coorte_recompra.sql`](sql/consultas/07_coorte_recompra.sql) · [resultado](reports/07_coorte_recompra.md)

```sql
ROW_NUMBER() OVER (PARTITION BY c.id_cliente_unico ORDER BY p.comprado_em, p.id_pedido) AS numero_compra
...
MAX(CASE WHEN numero_compra = 1 THEN data_compra END) AS primeira_compra,
MAX(CASE WHEN numero_compra = 2 THEN data_compra END) AS segunda_compra
```

| coorte | clientes novos | voltaram em 90 dias | voltaram em 180 dias |
|---|---:|---:|---:|
| jan/2017 | 717 | 3,63% | 4,46% |
| nov/2017 | 7.060 | 2,32% | 2,80% |
| dez/2017 | 5.338 | 1,72% | 2,38% |
| fev/2018 | 6.288 | 2,99% | 3,69% |

Insight: em todas as 14 coortes com 180 dias completos de histórico (jan/2017 a fev/2018), entre 2,38% e 4,46% dos clientes voltaram em até 180 dias. A Black Friday trouxe a maior coorte (7.060 clientes novos em nov/2017), mas só 2,80% deles voltaram em 180 dias.

### 8. Segmentação RFM

[`08_segmentacao_rfm.sql`](sql/consultas/08_segmentacao_rfm.sql) · [resultado](reports/08_segmentacao_rfm.md)

```sql
NTILE(5) OVER (ORDER BY recencia_dias DESC, id_cliente_unico) AS r,
NTILE(5) OVER (ORDER BY valor, id_cliente_unico) AS m
...
CASE WHEN frequencia >= 2 AND r >= 4 THEN 'Recorrentes ativos'
     WHEN r <= 2 AND m >= 4 THEN 'Alto valor inativos' ...
```

A frequência entra por regra fixa (1 pedido ou 2 ou mais) e não por quintil: com 97% dos clientes empatados em 1 pedido, o `NTILE` separaria clientes iguais de forma arbitrária.

| segmento | clientes | % clientes | % receita | gasto médio | recência média (dias) |
|---|---:|---:|---:|---:|---:|
| Novos de alto valor | 14.410 | 15,4 | 28,2 | 302,15 | 92 |
| Alto valor inativos | 13.784 | 14,8 | 27,5 | 307,79 | 394 |
| Intermediários | 18.064 | 19,3 | 17,7 | 151,54 | 220 |
| Baixo valor inativos | 22.568 | 24,2 | 10,6 | 72,71 | 396 |
| Novos de baixo valor | 21.731 | 23,3 | 10,3 | 72,92 | 90 |
| Recorrentes esfriando | 1.600 | 1,7 | 3,1 | 298,23 | 320 |
| Recorrentes ativos | 1.201 | 1,3 | 2,5 | 322,89 | 89 |

Insight: 13.784 clientes de alto valor (gasto médio R$ 307,79) não compram há mais de um ano, em média 394 dias. Eles somam 27,5% da receita e seriam o primeiro alvo de uma campanha de reativação.

### 9. Quanto o frete pesa por região?

[`09_frete_por_regiao.sql`](sql/consultas/09_frete_por_regiao.sql) · [resultado](reports/09_frete_por_regiao.md)

```sql
CASE WHEN c.uf IN ('AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO') THEN 'Norte' ...
...
ROUND(100.0 * SUM(frete) / SUM(valor_produtos + frete), 1) AS pct_frete_no_total
```

| região | pedidos | produtos por pedido | frete por pedido | % do frete no total |
|---|---:|---:|---:|---:|
| Norte | 1.796 | 182,11 | 41,35 | 18,5 |
| Nordeste | 9.044 | 165,53 | 36,07 | 17,9 |
| Sul | 13.814 | 137,68 | 24,38 | 15,0 |
| Centro-Oeste | 5.624 | 150,60 | 26,62 | 15,0 |
| Sudeste | 66.200 | 130,64 | 19,88 | 13,2 |

Insight: no Norte o frete é 18,5% do valor pago, contra 13,2% no Sudeste, e custa o dobro por pedido (R$ 41,35 contra R$ 19,88). Os clientes do Norte e do Nordeste também compram produtos mais caros por pedido.

### 10. Quem são os maiores vendedores?

[`10_top_vendedores.sql`](sql/consultas/10_top_vendedores.sql) · [resultado](reports/10_top_vendedores.md)

```sql
ROW_NUMBER() OVER (ORDER BY receita DESC, id_vendedor) AS posicao,
...
SUBSTRING(r.id_vendedor FROM 1 FOR 8) AS vendedor
```

| # | vendedor | UF | pedidos | receita | % atrasados | nota média |
|---:|---|---|---:|---:|---:|---:|
| 1 | 4869f7a5 | SP | 1.124 | 226.987,93 | 10,5 | 4,15 |
| 2 | 53243585 | BA | 348 | 217.940,44 | 3,4 | 4,19 |
| 3 | 4a3ca931 | SP | 1.772 | 196.882,12 | 9,7 | 3,85 |
| 5 | 7c67e144 | SP | 973 | 186.570,05 | 9,1 | 3,50 |

Insight: 9 dos 10 maiores vendedores são de SP. Nenhum passa de 1,72% da receita. O 5º tem a pior nota do grupo (3,50) e 9,1% de atraso, bem acima do 2º colocado (3,4%).

### 11. A receita está concentrada em poucos vendedores?

[`11_concentracao_vendedores.sql`](sql/consultas/11_concentracao_vendedores.sql) · [resultado](reports/11_concentracao_vendedores.md)

```sql
NTILE(10) OVER (ORDER BY receita DESC, id_vendedor) AS decil
```

| decil | vendedores | % receita | % acumulado | faixa de receita por vendedor |
|---:|---:|---:|---:|---|
| 1 | 297 | 67,1 | 67,1 | 9.528,62 a 226.987,93 |
| 2 | 297 | 15,2 | 82,3 | 4.607,81 a 9.490,50 |
| 10 | 297 | 0,1 | 100,0 | 6,50 a 79,90 |

Insight: os 10% maiores vendedores (297 de 2.970) fazem 67,1% da receita, e os 20% maiores, 82,3%. A metade de baixo soma menos de 4%.

### 12. Como os clientes pagam?

[`12_tipos_pagamento.sql`](sql/consultas/12_tipos_pagamento.sql) · [resultado](reports/12_tipos_pagamento.md)

```sql
CASE pg.tipo WHEN 'credit_card' THEN 'Cartão de crédito' WHEN 'boleto' THEN 'Boleto' ... END
...
ROUND(100.0 * SUM(valor) / SUM(SUM(valor)) OVER (), 1) AS pct_valor
```

| forma | pedidos | % pedidos | % valor | valor médio |
|---|---:|---:|---:|---:|
| Cartão de crédito | 74.304 | 77,0 | 78,5 | 162,24 |
| Boleto | 19.191 | 19,9 | 18,0 | 144,33 |
| Voucher | 3.679 | 3,8 | 2,2 | 62,45 |
| Cartão de débito | 1.485 | 1,5 | 1,4 | 140,26 |

Insight: cartão de crédito está em 77% dos pedidos, mas o boleto ainda aparece em quase 1 de cada 5. A coluna de pedidos soma mais de 100% porque um pedido pode juntar voucher e cartão, por exemplo.

### 13. Em quantas parcelas o cliente divide no cartão?

[`13_parcelamento_cartao.sql`](sql/consultas/13_parcelamento_cartao.sql) · [resultado](reports/13_parcelamento_cartao.md)

```sql
ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY ordem_faixa
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
      / SUM(COUNT(*)) OVER (), 1) AS pct_acumulado
```

| parcelas | pagamentos | % | % acumulado | valor médio |
|---|---:|---:|---:|---:|
| 1x | 24.760 | 33,2 | 33,2 | 95,60 |
| 2x a 3x | 22.239 | 29,8 | 63,0 | 133,63 |
| 4x a 6x | 15.790 | 21,2 | 84,2 | 180,48 |
| 7x a 9x | 6.317 | 8,5 | 92,7 | 265,92 |
| 10x ou mais | 5.480 | 7,3 | 100,0 | 407,40 |

Insight: 2 de cada 3 pagamentos no cartão são parcelados. O valor sobe com as parcelas: R$ 95,60 à vista contra R$ 407,40 em 10x ou mais.

### 14. Vendedor do mesmo estado entrega mais rápido?

[`14_entrega_mesma_uf.sql`](sql/consultas/14_entrega_mesma_uf.sql) · [resultado](reports/14_entrega_mesma_uf.md)

```sql
MAX(CASE WHEN v.uf <> c.uf THEN 1 ELSE 0 END) AS tem_vendedor_de_fora
FROM pedidos AS p
JOIN clientes AS c ON c.id_cliente = p.id_cliente
JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
JOIN vendedores AS v ON v.id_vendedor = i.id_vendedor
```

| origem | pedidos | % | dias até entregar | frete médio | % atrasados |
|---|---:|---:|---:|---:|---:|
| Mesma UF | 34.575 | 35,8 | 7,9 | 15,40 | 4,5 |
| Outra UF | 61.895 | 64,2 | 15,1 | 26,99 | 8,0 |

Insight: quando o vendedor está no estado do cliente, a entrega leva quase metade do tempo (7,9 contra 15,1 dias), o frete é R$ 11,59 mais barato e o atraso cai de 8,0% para 4,5%.

## Principais insights

1. **Atraso destrói a avaliação.** Nota média 4,29 no prazo e 2,27 com atraso; 62,4% dos pedidos atrasados recebem nota 1 ou 2, contra 9,3% dos entregues no prazo.
2. **O cliente quase nunca volta.** 97% compraram uma vez só, e em nenhuma coorte mais de 4,46% voltou em 180 dias. Há 13.784 clientes de alto valor parados há mais de um ano, com 27,5% da receita.
3. **Logística pesa mais longe do Sudeste.** O frete é 18,5% do valor no Norte e 13,2% no Sudeste; Alagoas atrasa 21,4% dos pedidos, SP 4,5%. Vendedor do mesmo estado entrega em 7,9 dias, contra 15,1.
4. **Receita concentrada.** 10% dos vendedores fazem 67,1% da receita; 10 categorias, 62,4%.
5. **Black Friday é o pico.** Novembro de 2017 teve 7.289 pedidos e R$ 987.765,37, +52,4% sobre outubro.

## Gráficos

| | |
|---|---|
| ![Receita mensal](docs/02_receita_mensal.png) | ![Atraso por UF](docs/03_atraso_por_uf.png) |
| ![Segmentos RFM](docs/04_segmentos_rfm.png) | |

## Como executar

Pré-requisito: Python 3.12.

```bash
git clone https://github.com/FelipeBarboza1990/analise-ecommerce-sql.git
cd analise-ecommerce-sql
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# pipeline completo: baixa os CSVs, carrega no DuckDB, roda as 14 consultas e gera os gráficos
python -m src.pipeline

# ou etapa por etapa
python -m src.extract
python -m src.load
python -m src.analises
python -m src.graficos

# testes
pytest
```

Para refazer tudo sem baixar de novo: `python -m src.pipeline --sem-download`. Quem usa [uv](https://docs.astral.sh/uv/) pode rodar `uv sync` e trocar `python` por `uv run python`.

Para explorar o banco direto: `python -c "import duckdb; print(duckdb.connect('data/olist.duckdb').sql('SELECT * FROM pedidos LIMIT 5'))"`.

## Estrutura

```
analise-ecommerce-sql/
├── data/                       # gerado: CSVs baixados (raw/) e banco olist.duckdb, fora do Git
├── docs/                       # gráficos PNG gerados por src/graficos.py
├── reports/                    # resultado de cada consulta (.md para ler, .csv para reusar)
├── sql/
│   ├── schema.sql              # tabelas, chaves primárias e estrangeiras
│   └── consultas/              # 01_receita_mensal.sql ... 14_entrega_mesma_uf.sql
├── src/
│   ├── config.py               # caminhos, URL fixada no commit, lista de arquivos
│   ├── extract.py              # download dos CSVs
│   ├── load.py                 # leitura, padronização e carga no DuckDB
│   ├── analises.py             # roda as consultas e grava reports/
│   ├── graficos.py             # gera os PNG de docs/
│   └── pipeline.py             # roda tudo em ordem
└── tests/                      # pytest, sem rede
```

## Testes

`pytest` roda 16 testes, sem acesso à rede:

- `tests/test_load.py`: CSVs pequenos no formato original (aspas, colunas a mais, comentário com quebra de linha). Confere a troca de nomes para português, datas convertidas e vazias como nulas, CEP `9790` voltando a ser `09790` e erro para data fora do formato. Também confere a contagem de linhas e os valores depois da carga, que carregar duas vezes não duplica nada e que um item com produto inexistente quebra a chave estrangeira e desfaz a carga inteira.
- `tests/test_consultas.py`: banco DuckDB em memória com 5 pedidos de números conhecidos (um cancelado, um entregue às 10h do dia previsto, um com duas avaliações, um cliente com dois `id_cliente`). Testa 6 consultas: receita mensal (LAG e soma acumulada), atraso por UF, nota por faixa de atraso (avaliação mais recente), clientes recorrentes, mesma UF e formas de pagamento. Também testa a formatação da tabela Markdown.

## Limitações

- **Período e cortes:** a base vai de set/2016 a out/2018, mas 2016 tem só 267 pedidos entregues e nenhum em nov/2016, e os pedidos de set e out/2018 ainda não tinham sido entregues quando a base foi gerada. Por isso a série mensal vai de jan/2017 a ago/2018, e agosto/2018 pode estar incompleto.
- **Só pedidos entregues:** cancelados e em trânsito ficam fora; uma análise de cancelamento precisaria de outra regra.
- **Receita é o preço dos produtos:** o valor pago pode ser maior por causa de juros do parcelamento, que aparecem na tabela de pagamentos.
- **RFM com regras simples:** os cortes dos segmentos são meus e não vêm de um modelo; servem para priorizar, não para prever.
- **PostgreSQL:** as consultas foram escritas para rodar também no PostgreSQL, mas só foram executadas no DuckDB.
- **Próximos passos:** testar as consultas em um PostgreSQL, usar o texto das avaliações para entender o motivo das notas baixas e cruzar o atraso com a distância entre o CEP do vendedor e o do cliente (tabela de geolocalização, hoje fora do projeto).

## Autor

**Felipe Barboza** · [LinkedIn](https://www.linkedin.com/in/felipe-barboza) · [GitHub](https://github.com/FelipeBarboza1990)

Licença MIT.
