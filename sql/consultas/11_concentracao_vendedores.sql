-- Pergunta: A receita está concentrada em poucos vendedores?
-- Os vendedores são divididos em 10 grupos do mesmo tamanho (decis); o decil 1 é o que mais fatura.
-- Técnicas: CTEs, NTILE(10), soma acumulada com SUM() OVER (ORDER BY ...).
WITH receita_vendedor AS (
    SELECT
        i.id_vendedor,
        SUM(i.preco) AS receita
    FROM pedidos AS p
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY i.id_vendedor
),
decis AS (
    SELECT
        id_vendedor,
        receita,
        NTILE(10) OVER (ORDER BY receita DESC, id_vendedor) AS decil
    FROM receita_vendedor
),
por_decil AS (
    SELECT
        decil,
        COUNT(*) AS vendedores,
        SUM(receita) AS receita,
        MIN(receita) AS menor_receita,
        MAX(receita) AS maior_receita
    FROM decis
    GROUP BY decil
)
SELECT
    decil,
    vendedores,
    receita,
    ROUND(100.0 * receita / SUM(receita) OVER (), 1) AS pct_receita,
    ROUND(100.0 * SUM(receita) OVER (ORDER BY decil ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / SUM(receita) OVER (), 1) AS pct_acumulado,
    menor_receita,
    maior_receita
FROM por_decil
ORDER BY decil;
