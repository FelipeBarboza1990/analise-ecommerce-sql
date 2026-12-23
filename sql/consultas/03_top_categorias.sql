-- Pergunta: Quais as 10 categorias que mais faturam e quanto elas concentram da receita?
-- Técnicas: CTE, JOIN de 3 tabelas, COALESCE, RANK, percentual do total e soma acumulada.
WITH receita_categoria AS (
    SELECT
        COALESCE(pr.categoria, 'sem_categoria') AS categoria,
        COUNT(DISTINCT p.id_pedido) AS pedidos,
        COUNT(*) AS itens,
        SUM(i.preco) AS receita,
        ROUND(AVG(i.preco), 2) AS preco_medio
    FROM pedidos AS p
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    JOIN produtos AS pr ON pr.id_produto = i.id_produto
    WHERE p.status = 'delivered'
    GROUP BY COALESCE(pr.categoria, 'sem_categoria')
),
ranking AS (
    SELECT
        RANK() OVER (ORDER BY receita DESC) AS posicao,
        categoria,
        pedidos,
        itens,
        receita,
        preco_medio,
        ROUND(100.0 * receita / SUM(receita) OVER (), 1) AS pct_receita,
        ROUND(100.0 * SUM(receita) OVER (ORDER BY receita DESC
                                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              / SUM(receita) OVER (), 1) AS pct_acumulado
    FROM receita_categoria
)
SELECT *
FROM ranking
WHERE posicao <= 10
ORDER BY posicao;
