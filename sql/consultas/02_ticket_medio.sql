-- Pergunta: Qual o ticket médio por pedido, por ano e no total?
-- Valor do pedido = produtos + frete. A mediana mostra o pedido "típico", sem o peso dos caros.
-- Técnicas: CTE, ROLLUP, PERCENTILE_CONT (mediana), CASE com GROUPING.
WITH valor_pedido AS (
    SELECT
        p.id_pedido,
        EXTRACT(YEAR FROM p.comprado_em) AS ano,
        COUNT(*) AS itens,
        SUM(i.preco) AS valor_produtos,
        SUM(i.preco + i.frete) AS valor_total
    FROM pedidos AS p
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY p.id_pedido, EXTRACT(YEAR FROM p.comprado_em)
)
SELECT
    CASE WHEN GROUPING(ano) = 1 THEN 'Total' ELSE CAST(ano AS VARCHAR(4)) END AS periodo,
    COUNT(*) AS pedidos,
    ROUND(AVG(valor_total), 2) AS ticket_medio,
    ROUND(CAST(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY valor_total) AS NUMERIC), 2)
        AS ticket_mediano,
    ROUND(AVG(valor_produtos), 2) AS ticket_medio_sem_frete,
    ROUND(AVG(itens), 2) AS itens_por_pedido
FROM valor_pedido
GROUP BY ROLLUP (ano)
ORDER BY GROUPING(ano), ano;
