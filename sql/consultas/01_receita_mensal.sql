-- Pergunta: Como evoluiu a receita mês a mês?
-- Receita = soma do preço dos produtos (sem frete) dos pedidos entregues, pelo mês da compra.
-- A série começa em jan/2017: 2016 tem só 267 pedidos entregues e nenhum em nov/2016.
-- Técnicas: CTE, JOIN, DATE_TRUNC, LAG, soma acumulada com SUM() OVER.
WITH itens_entregues AS (
    SELECT
        CAST(DATE_TRUNC('month', p.comprado_em) AS DATE) AS mes,
        p.id_pedido,
        i.preco
    FROM pedidos AS p
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
      AND p.comprado_em >= DATE '2017-01-01'
),
receita_por_mes AS (
    SELECT
        mes,
        COUNT(DISTINCT id_pedido) AS pedidos,
        SUM(preco) AS receita
    FROM itens_entregues
    GROUP BY mes
)
SELECT
    mes,
    pedidos,
    receita,
    ROUND(100.0 * (receita - LAG(receita) OVER (ORDER BY mes))
          / LAG(receita) OVER (ORDER BY mes), 1) AS variacao_mes_pct,
    SUM(receita) OVER (ORDER BY mes ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        AS receita_acumulada
FROM receita_por_mes
ORDER BY mes;
