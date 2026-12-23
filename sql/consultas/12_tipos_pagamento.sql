-- Pergunta: Como os clientes pagam?
-- Um pedido pode ter mais de um pagamento (ex.: voucher + cartão), então a soma de
-- pct_pedidos passa de 100%; a de pct_valor fecha em 100%.
-- Técnicas: CTE, JOIN, CASE para traduzir os códigos, percentuais com subconsulta e SUM() OVER ().
WITH pagamentos_entregues AS (
    SELECT
        pg.id_pedido,
        pg.valor,
        CASE pg.tipo
            WHEN 'credit_card' THEN 'Cartão de crédito'
            WHEN 'boleto' THEN 'Boleto'
            WHEN 'voucher' THEN 'Voucher'
            WHEN 'debit_card' THEN 'Cartão de débito'
            ELSE 'Não definido'
        END AS forma_pagamento
    FROM pagamentos AS pg
    JOIN pedidos AS p ON p.id_pedido = pg.id_pedido
    WHERE p.status = 'delivered'
)
SELECT
    forma_pagamento,
    COUNT(DISTINCT id_pedido) AS pedidos,
    ROUND(100.0 * COUNT(DISTINCT id_pedido)
          / (SELECT COUNT(DISTINCT id_pedido) FROM pagamentos_entregues), 1) AS pct_pedidos,
    SUM(valor) AS valor_total,
    ROUND(100.0 * SUM(valor) / SUM(SUM(valor)) OVER (), 1) AS pct_valor,
    ROUND(AVG(valor), 2) AS valor_medio_pagamento
FROM pagamentos_entregues
GROUP BY forma_pagamento
ORDER BY valor_total DESC;
