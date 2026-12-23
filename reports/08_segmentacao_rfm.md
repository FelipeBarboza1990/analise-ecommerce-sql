# Como os clientes se dividem por recência, frequência e valor (RFM)?

Consulta: [`sql/consultas/08_segmentacao_rfm.sql`](../sql/consultas/08_segmentacao_rfm.sql)

| segmento | clientes | pct_clientes | receita | pct_receita | gasto_medio | recencia_media_dias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Novos de alto valor | 14.410 | 15,4 | 4.353.931,32 | 28,2 | 302,15 | 92 |
| Alto valor inativos | 13.784 | 14,8 | 4.242.637,86 | 27,5 | 307,79 | 394 |
| Intermediários | 18.064 | 19,3 | 2.737.477,74 | 17,7 | 151,54 | 220 |
| Baixo valor inativos | 22.568 | 24,2 | 1.640.838,08 | 10,6 | 72,71 | 396 |
| Novos de baixo valor | 21.731 | 23,3 | 1.584.624,03 | 10,3 | 72,92 | 90 |
| Recorrentes esfriando | 1.600 | 1,7 | 477.166,88 | 3,1 | 298,23 | 320 |
| Recorrentes ativos | 1.201 | 1,3 | 387.787,74 | 2,5 | 322,89 | 89 |
