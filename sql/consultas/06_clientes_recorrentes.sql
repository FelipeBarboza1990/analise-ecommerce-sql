-- Pergunta: Quantos clientes compram mais de uma vez e quanto eles pesam na receita?
-- O cliente é o id_cliente_unico: o id_cliente muda a cada pedido.
-- Técnicas: CTE, JOIN, CASE para faixas, percentual com SUM() OVER ().
WITH pedidos_cliente AS (
    SELECT
        c.id_cliente_unico,
        COUNT(DISTINCT p.id_pedido) AS pedidos,
        SUM(i.preco + i.frete) AS valor_gasto
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY c.id_cliente_unico
),
por_faixa AS (
    SELECT
        CASE WHEN pedidos >= 3 THEN '3 ou mais' ELSE CAST(pedidos AS VARCHAR(1)) END AS pedidos_por_cliente,
        COUNT(*) AS clientes,
        SUM(valor_gasto) AS valor_gasto
    FROM pedidos_cliente
    GROUP BY CASE WHEN pedidos >= 3 THEN '3 ou mais' ELSE CAST(pedidos AS VARCHAR(1)) END
)
SELECT
    pedidos_por_cliente,
    clientes,
    ROUND(100.0 * clientes / SUM(clientes) OVER (), 2) AS pct_clientes,
    valor_gasto,
    ROUND(100.0 * valor_gasto / SUM(valor_gasto) OVER (), 2) AS pct_valor,
    ROUND(valor_gasto / clientes, 2) AS gasto_medio_por_cliente
FROM por_faixa
ORDER BY pedidos_por_cliente;
