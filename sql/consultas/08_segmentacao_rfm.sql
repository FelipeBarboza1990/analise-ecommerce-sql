-- Pergunta: Como os clientes se dividem por recência, frequência e valor (RFM)?
-- R e M em quintis (NTILE(5), 5 = melhor). F por regra fixa, porque 97% compram uma vez só
-- e quintis de frequência separariam clientes empatados de forma arbitrária.
-- Data de referência: dia seguinte à última compra da base.
-- Técnicas: CTEs, NTILE, CASE para os segmentos, percentual com SUM() OVER ().
WITH valor_pedido AS (
    SELECT
        p.id_pedido,
        c.id_cliente_unico,
        p.comprado_em,
        SUM(i.preco + i.frete) AS valor
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    JOIN itens_pedido AS i ON i.id_pedido = p.id_pedido
    WHERE p.status = 'delivered'
    GROUP BY p.id_pedido, c.id_cliente_unico, p.comprado_em
),
referencia AS (
    SELECT CAST(MAX(comprado_em) AS DATE) + 1 AS data_ref FROM valor_pedido
),
base_rfm AS (
    SELECT
        v.id_cliente_unico,
        r.data_ref - CAST(MAX(v.comprado_em) AS DATE) AS recencia_dias,
        COUNT(*) AS frequencia,
        SUM(v.valor) AS valor
    FROM valor_pedido AS v
    CROSS JOIN referencia AS r
    GROUP BY v.id_cliente_unico, r.data_ref
),
notas_rfm AS (
    SELECT
        id_cliente_unico,
        recencia_dias,
        frequencia,
        valor,
        NTILE(5) OVER (ORDER BY recencia_dias DESC, id_cliente_unico) AS r,
        NTILE(5) OVER (ORDER BY valor, id_cliente_unico) AS m
    FROM base_rfm
),
segmentos AS (
    SELECT
        *,
        CASE
            WHEN frequencia >= 2 AND r >= 4 THEN 'Recorrentes ativos'
            WHEN frequencia >= 2 THEN 'Recorrentes esfriando'
            WHEN r >= 4 AND m >= 4 THEN 'Novos de alto valor'
            WHEN r >= 4 THEN 'Novos de baixo valor'
            WHEN r <= 2 AND m >= 4 THEN 'Alto valor inativos'
            WHEN r <= 2 THEN 'Baixo valor inativos'
            ELSE 'Intermediários'
        END AS segmento
    FROM notas_rfm
)
SELECT
    segmento,
    COUNT(*) AS clientes,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_clientes,
    SUM(valor) AS receita,
    ROUND(100.0 * SUM(valor) / SUM(SUM(valor)) OVER (), 1) AS pct_receita,
    ROUND(AVG(valor), 2) AS gasto_medio,
    ROUND(AVG(recencia_dias), 0) AS recencia_media_dias
FROM segmentos
GROUP BY segmento
ORDER BY receita DESC;
