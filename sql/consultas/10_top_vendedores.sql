-- Pergunta: Quem são os 10 vendedores que mais faturam, e como está a entrega e a nota deles?
-- O id do vendedor é um hash; mostramos só os 8 primeiros caracteres.
-- Técnicas: CTEs, JOIN de 4 tabelas, ROW_NUMBER, CASE, SUBSTRING.
WITH ultima_avaliacao AS (
    SELECT
        id_pedido,
        nota,
        ROW_NUMBER() OVER (PARTITION BY id_pedido
                           ORDER BY criada_em DESC, respondida_em DESC, id_avaliacao) AS ordem
    FROM avaliacoes
),
pedido_vendedor AS (
    -- Uma linha por pedido e vendedor (um pedido pode ter itens de mais de um vendedor).
    SELECT
        i.id_vendedor,
        p.id_pedido,
        SUM(i.preco) AS receita,
        MAX(CASE WHEN CAST(p.entregue_em AS DATE) > CAST(p.entrega_prevista_em AS DATE)
                 THEN 1 ELSE 0 END) AS atrasou
    FROM pedidos AS p
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY i.id_vendedor, p.id_pedido
),
por_vendedor AS (
    SELECT
        pv.id_vendedor,
        COUNT(*) AS pedidos,
        SUM(pv.receita) AS receita,
        ROUND(100.0 * SUM(pv.atrasou) / COUNT(*), 1) AS pct_atrasados,
        ROUND(AVG(a.nota), 2) AS nota_media
    FROM pedido_vendedor AS pv
    LEFT JOIN ultima_avaliacao AS a ON a.id_pedido = pv.id_pedido AND a.ordem = 1
    GROUP BY pv.id_vendedor
),
ranking AS (
    SELECT
        ROW_NUMBER() OVER (ORDER BY receita DESC, id_vendedor) AS posicao,
        id_vendedor,
        pedidos,
        receita,
        ROUND(100.0 * receita / SUM(receita) OVER (), 2) AS pct_receita,
        pct_atrasados,
        nota_media
    FROM por_vendedor
)
SELECT
    r.posicao,
    SUBSTRING(r.id_vendedor FROM 1 FOR 8) AS vendedor,
    v.uf,
    r.pedidos,
    r.receita,
    r.pct_receita,
    r.pct_atrasados,
    r.nota_media
FROM ranking AS r
JOIN vendedores AS v ON v.id_vendedor = r.id_vendedor
WHERE r.posicao <= 10
ORDER BY r.posicao;
