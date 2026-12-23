-- Pergunta: Em quantas parcelas o cliente divide no cartão de crédito, e o valor muda com isso?
-- Técnicas: CTE, CASE para faixas de parcelas, percentual e percentual acumulado com SUM() OVER.
WITH pagamentos_cartao AS (
    SELECT
        pg.valor,
        CASE
            WHEN pg.parcelas <= 1 THEN 1
            WHEN pg.parcelas <= 3 THEN 2
            WHEN pg.parcelas <= 6 THEN 3
            WHEN pg.parcelas <= 9 THEN 4
            ELSE 5
        END AS ordem_faixa,
        CASE
            WHEN pg.parcelas <= 1 THEN '1x'
            WHEN pg.parcelas <= 3 THEN '2x a 3x'
            WHEN pg.parcelas <= 6 THEN '4x a 6x'
            WHEN pg.parcelas <= 9 THEN '7x a 9x'
            ELSE '10x ou mais'
        END AS parcelas
    FROM pagamentos AS pg
    JOIN pedidos AS p ON p.id_pedido = pg.id_pedido
    WHERE p.status = 'delivered'
      AND pg.tipo = 'credit_card'
)
SELECT
    parcelas,
    COUNT(*) AS pagamentos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_pagamentos,
    ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY ordem_faixa ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / SUM(COUNT(*)) OVER (), 1) AS pct_acumulado,
    ROUND(AVG(valor), 2) AS valor_medio
FROM pagamentos_cartao
GROUP BY ordem_faixa, parcelas
ORDER BY ordem_faixa;
