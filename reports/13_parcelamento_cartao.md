# Em quantas parcelas o cliente divide no cartão de crédito, e o valor muda com isso?

Consulta: [`sql/consultas/13_parcelamento_cartao.sql`](../sql/consultas/13_parcelamento_cartao.sql)

| parcelas | pagamentos | pct_pagamentos | pct_acumulado | valor_medio |
| --- | ---: | ---: | ---: | ---: |
| 1x | 24.760 | 33,2 | 33,2 | 95,60 |
| 2x a 3x | 22.239 | 29,8 | 63,0 | 133,63 |
| 4x a 6x | 15.790 | 21,2 | 84,2 | 180,48 |
| 7x a 9x | 6.317 | 8,5 | 92,7 | 265,92 |
| 10x ou mais | 5.480 | 7,3 | 100,0 | 407,40 |
