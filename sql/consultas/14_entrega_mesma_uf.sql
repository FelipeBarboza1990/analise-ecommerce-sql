-- Pergunta: Comprar de vendedor do mesmo estado deixa a entrega mais rápida e o frete mais barato?
-- "Mesma UF" = todos os vendedores do pedido estão na UF do cliente.
-- Técnicas: CTE, JOIN de 4 tabelas, MAX(CASE) por pedido, CASE, subtração de datas.
WITH pedidos_origem AS (
    SELECT
        p.id_pedido,
        MAX(CASE WHEN v.uf <> c.uf THEN 1 ELSE 0 END) AS tem_vendedor_de_fora,
        SUM(i.frete) AS frete,
        MAX(CAST(p.entregue_em AS DATE) - CAST(p.comprado_em AS DATE)) AS dias_ate_entrega,
        MAX(CAST(p.entregue_em AS DATE) - CAST(p.entrega_prevista_em AS DATE)) AS dias_atraso
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    JOIN vendedores AS v ON v.id_vendedor = i.id_vendedor
    WHERE p.status = 'delivered'
      AND p.entregue_em IS NOT NULL
    GROUP BY p.id_pedido
)
SELECT
    CASE WHEN tem_vendedor_de_fora = 1 THEN 'Outra UF' ELSE 'Mesma UF' END AS origem,
    COUNT(*) AS pedidos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_pedidos,
    ROUND(AVG(dias_ate_entrega), 1) AS dias_ate_entrega_media,
    ROUND(AVG(frete), 2) AS frete_medio,
    ROUND(100.0 * SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_atrasados
FROM pedidos_origem
GROUP BY CASE WHEN tem_vendedor_de_fora = 1 THEN 'Outra UF' ELSE 'Mesma UF' END
ORDER BY origem;
