-- Pergunta: Quanto o frete pesa no valor do pedido em cada região do cliente?
-- Técnicas: CTE, CASE para agrupar as UFs em regiões, JOIN, percentual entre somas.
WITH pedidos_regiao AS (
    SELECT
        p.id_pedido,
        CASE
            WHEN c.uf IN ('AC', 'AM', 'AP', 'PA', 'RO', 'RR', 'TO') THEN 'Norte'
            WHEN c.uf IN ('AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE') THEN 'Nordeste'
            WHEN c.uf IN ('DF', 'GO', 'MS', 'MT') THEN 'Centro-Oeste'
            WHEN c.uf IN ('ES', 'MG', 'RJ', 'SP') THEN 'Sudeste'
            WHEN c.uf IN ('PR', 'RS', 'SC') THEN 'Sul'
        END AS regiao,
        SUM(i.preco) AS valor_produtos,
        SUM(i.frete) AS frete
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY p.id_pedido, c.uf
)
SELECT
    regiao,
    COUNT(*) AS pedidos,
    ROUND(AVG(valor_produtos), 2) AS produtos_por_pedido,
    ROUND(AVG(frete), 2) AS frete_por_pedido,
    ROUND(100.0 * SUM(frete) / SUM(valor_produtos + frete), 1) AS pct_frete_no_total
FROM pedidos_regiao
GROUP BY regiao
ORDER BY pct_frete_no_total DESC;
