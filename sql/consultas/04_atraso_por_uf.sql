-- Pergunta: Em quais estados (UF do cliente) as entregas mais atrasam?
-- Atraso = dias entre a data prevista e a data de entrega (datas sem hora). Positivo = atrasou.
-- Técnicas: CTE, JOIN, CASE dentro de SUM, subtração de datas, RANK.
WITH entregas AS (
    SELECT
        c.uf,
        CAST(p.entregue_em AS DATE) - CAST(p.comprado_em AS DATE) AS dias_ate_entrega,
        CAST(p.entregue_em AS DATE) - CAST(p.entrega_prevista_em AS DATE) AS dias_atraso
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    WHERE p.status = 'delivered'
      AND p.entregue_em IS NOT NULL
)
SELECT
    RANK() OVER (ORDER BY 1.0 * SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END) / COUNT(*) DESC)
        AS posicao,
    uf,
    COUNT(*) AS pedidos,
    ROUND(AVG(dias_ate_entrega), 1) AS dias_ate_entrega_media,
    SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END) AS pedidos_atrasados,
    ROUND(100.0 * SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_atrasados,
    ROUND(AVG(CASE WHEN dias_atraso > 0 THEN dias_atraso END), 1) AS atraso_medio_dos_atrasados
FROM entregas
GROUP BY uf
ORDER BY posicao, uf;
