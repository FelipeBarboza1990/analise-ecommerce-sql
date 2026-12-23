-- Pergunta: O atraso na entrega derruba a nota que o cliente dá?
-- Usa a avaliação mais recente de cada pedido (alguns pedidos têm mais de uma).
-- Técnicas: CTEs encadeadas, ROW_NUMBER para deduplicar, CASE para faixas, UNION ALL.
WITH ultima_avaliacao AS (
    SELECT
        id_pedido,
        nota,
        ROW_NUMBER() OVER (PARTITION BY id_pedido
                           ORDER BY criada_em DESC, respondida_em DESC, id_avaliacao) AS ordem
    FROM avaliacoes
),
entregas AS (
    SELECT
        a.nota,
        CAST(p.entregue_em AS DATE) - CAST(p.entrega_prevista_em AS DATE) AS dias_atraso
    FROM pedidos AS p
    JOIN ultima_avaliacao AS a ON a.id_pedido = p.id_pedido AND a.ordem = 1
    WHERE p.status = 'delivered'
      AND p.entregue_em IS NOT NULL
),
com_faixa AS (
    SELECT
        nota,
        dias_atraso,
        CASE
            WHEN dias_atraso <= 0 THEN 1
            WHEN dias_atraso <= 3 THEN 2
            WHEN dias_atraso <= 7 THEN 3
            WHEN dias_atraso <= 14 THEN 4
            ELSE 5
        END AS ordem_faixa,
        CASE
            WHEN dias_atraso <= 0 THEN 'No prazo ou antes'
            WHEN dias_atraso <= 3 THEN '1 a 3 dias de atraso'
            WHEN dias_atraso <= 7 THEN '4 a 7 dias de atraso'
            WHEN dias_atraso <= 14 THEN '8 a 14 dias de atraso'
            ELSE '15 dias ou mais de atraso'
        END AS faixa
    FROM entregas
),
resumo AS (
    SELECT ordem_faixa, faixa, nota FROM com_faixa
    UNION ALL
    -- Linha extra com todos os atrasados juntos, para comparar com "no prazo".
    SELECT 6, 'Todos os atrasados', nota FROM com_faixa WHERE dias_atraso > 0
)
SELECT
    faixa,
    COUNT(*) AS pedidos,
    ROUND(AVG(nota), 2) AS nota_media,
    ROUND(100.0 * SUM(CASE WHEN nota <= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_nota_1_ou_2,
    ROUND(100.0 * SUM(CASE WHEN nota = 5 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_nota_5
FROM resumo
GROUP BY ordem_faixa, faixa
ORDER BY ordem_faixa;
