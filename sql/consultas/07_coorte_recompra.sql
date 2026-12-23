-- Pergunta: Dos clientes que estrearam em cada mês, quantos voltaram a comprar em 90 e 180 dias?
-- Coortes de jan/2017 em diante (2016 tem só 267 pedidos entregues) e só as que têm
-- 180 dias completos de histórico, para todos os clientes do mês, até a última compra da base.
-- Técnicas: CTEs, ROW_NUMBER para numerar as compras, pivô com MAX(CASE), subtração de datas.
WITH compras AS (
    SELECT
        c.id_cliente_unico,
        CAST(p.comprado_em AS DATE) AS data_compra,
        ROW_NUMBER() OVER (PARTITION BY c.id_cliente_unico
                           ORDER BY p.comprado_em, p.id_pedido) AS numero_compra
    FROM pedidos AS p
    JOIN clientes AS c ON c.id_cliente = p.id_cliente
    WHERE p.status = 'delivered'
),
primeira_e_segunda AS (
    SELECT
        id_cliente_unico,
        MAX(CASE WHEN numero_compra = 1 THEN data_compra END) AS primeira_compra,
        MAX(CASE WHEN numero_compra = 2 THEN data_compra END) AS segunda_compra
    FROM compras
    GROUP BY id_cliente_unico
),
ultima_data AS (
    SELECT MAX(data_compra) AS data_final FROM compras
),
coortes AS (
    SELECT
        CAST(DATE_TRUNC('month', primeira_compra) AS DATE) AS coorte,
        segunda_compra - primeira_compra AS dias_ate_voltar
    FROM primeira_e_segunda
)
SELECT
    co.coorte,
    COUNT(*) AS clientes_novos,
    SUM(CASE WHEN co.dias_ate_voltar <= 90 THEN 1 ELSE 0 END) AS voltaram_90d,
    ROUND(100.0 * SUM(CASE WHEN co.dias_ate_voltar <= 90 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_90d,
    SUM(CASE WHEN co.dias_ate_voltar <= 180 THEN 1 ELSE 0 END) AS voltaram_180d,
    ROUND(100.0 * SUM(CASE WHEN co.dias_ate_voltar <= 180 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_180d
FROM coortes AS co
CROSS JOIN ultima_data AS u
WHERE co.coorte >= DATE '2017-01-01'
  -- último dia do mês da coorte = primeiro dia do mês seguinte - 1
  AND u.data_final - (CAST(co.coorte + INTERVAL '1' MONTH AS DATE) - 1) >= 180
GROUP BY co.coorte
ORDER BY co.coorte;
