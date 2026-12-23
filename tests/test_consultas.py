"""Testes das consultas de sql/consultas/ em um DuckDB em memória com números conhecidos."""

import pandas as pd
import pytest

from src.analises import Consulta, executar, ler_consulta, ler_consultas, tabela_markdown
from src.load import carregar_tabelas, conectar

# 4 pessoas, 5 pedidos. u1 comprou duas vezes (id_cliente c1 e c2, como na Olist).
#   o1: c1 (RJ), entregue 5 dias antes do previsto, nota 5, vendedor do RJ
#   o2: c2 (RJ), entregue 10 dias depois do previsto, duas avaliações (vale a mais recente: 1)
#   o3: c3 (SP), entregue no dia previsto (às 10h; a previsão é sempre 00:00), nota 4
#   o4: c4 (AM), entregue 2 dias depois do previsto, nota 2
#   o5: c5 (SP), cancelado: fica fora de todas as contas


def ts(texto: str) -> pd.Timestamp:
    return pd.Timestamp(texto)


def tabelas_fixture() -> dict[str, pd.DataFrame]:
    clientes = pd.DataFrame(
        {
            "id_cliente": ["c1", "c2", "c3", "c4", "c5"],
            "id_cliente_unico": ["u1", "u1", "u2", "u3", "u4"],
            "cep_prefixo": ["26210", "26210", "01001", "69000", "01001"],
            "cidade": ["nova iguacu", "nova iguacu", "sao paulo", "manaus", "sao paulo"],
            "uf": ["RJ", "RJ", "SP", "AM", "SP"],
        }
    )
    vendedores = pd.DataFrame(
        {
            "id_vendedor": ["v1", "v2"],
            "cep_prefixo": ["01001", "20000"],
            "cidade": ["sao paulo", "rio de janeiro"],
            "uf": ["SP", "RJ"],
        }
    )
    produtos = pd.DataFrame(
        {"id_produto": ["p1", "p2"], "categoria": ["beleza_saude", None], "peso_g": [500, 1000]}
    )
    pedidos = pd.DataFrame(
        {
            "id_pedido": ["o1", "o2", "o3", "o4", "o5"],
            "id_cliente": ["c1", "c2", "c3", "c4", "c5"],
            "status": ["delivered", "delivered", "delivered", "delivered", "canceled"],
            "comprado_em": [ts("2017-01-10 08:00"), ts("2017-03-05 12:00"), ts("2017-01-15 09:00"),
                            ts("2017-02-01 20:00"), ts("2017-02-10 10:00")],
            "aprovado_em": [ts("2017-01-10 09:00")] * 5,
            "enviado_em": [ts("2017-01-11 09:00")] * 4 + [pd.NaT],
            "entregue_em": [ts("2017-01-20 15:00"), ts("2017-03-30 18:00"), ts("2017-01-17 10:00"),
                            ts("2017-02-03 11:00"), pd.NaT],
            "entrega_prevista_em": [ts("2017-01-25"), ts("2017-03-20"), ts("2017-01-17"),
                                    ts("2017-02-01"), ts("2017-02-28")],
        }
    )
    itens = pd.DataFrame(
        {
            "id_pedido": ["o1", "o1", "o2", "o3", "o4", "o5"],
            "item": [1, 2, 1, 1, 1, 1],
            "id_produto": ["p1", "p1", "p2", "p1", "p2", "p1"],
            "id_vendedor": ["v2", "v2", "v1", "v1", "v1", "v1"],
            "preco": [100.0, 100.0, 50.0, 30.0, 80.0, 999.0],
            "frete": [10.0, 10.0, 20.0, 5.0, 40.0, 1.0],
        }
    )
    pagamentos = pd.DataFrame(
        {
            "id_pedido": ["o1", "o2", "o3", "o4", "o5"],
            "sequencia": [1, 1, 1, 1, 1],
            "tipo": ["credit_card", "boleto", "credit_card", "voucher", "credit_card"],
            "parcelas": [3, 1, 1, 1, 10],
            "valor": [220.0, 70.0, 35.0, 120.0, 1000.0],
        }
    )
    avaliacoes = pd.DataFrame(
        {
            "id_avaliacao": ["r1", "r2a", "r2b", "r3", "r4"],
            "id_pedido": ["o1", "o2", "o2", "o3", "o4"],
            "nota": [5, 4, 1, 4, 2],
            "criada_em": [ts("2017-01-21"), ts("2017-03-31"), ts("2017-04-02"), ts("2017-01-18"),
                          ts("2017-02-04")],
            "respondida_em": [ts("2017-01-22")] * 5,
        }
    )
    return {
        "clientes": clientes,
        "vendedores": vendedores,
        "produtos": produtos,
        "pedidos": pedidos,
        "itens_pedido": itens,
        "pagamentos": pagamentos,
        "avaliacoes": avaliacoes,
    }


@pytest.fixture(scope="module")
def conexao():
    banco = conectar(":memory:")
    carregar_tabelas(banco, tabelas_fixture())
    yield banco
    banco.close()


@pytest.fixture(scope="module")
def consultas() -> dict[str, Consulta]:
    return {consulta.nome: consulta for consulta in ler_consultas()}


def test_todas_as_consultas_tem_pergunta_e_numero(consultas):
    assert len(consultas) == 14
    assert all(nome[:2].isdigit() and consulta.pergunta for nome, consulta in consultas.items())


def test_receita_mensal_exclui_cancelado_e_acumula(conexao, consultas):
    resultado = executar(conexao, consultas["01_receita_mensal"])
    resultado["mes"] = resultado["mes"].dt.strftime("%Y-%m")
    por_mes = resultado.set_index("mes")

    # jan = o1 (200) + o3 (30); fev = só o4 (o5 foi cancelado); mar = o2.
    assert por_mes["receita"].tolist() == [230, 80, 50]
    assert por_mes.loc["2017-01", "pedidos"] == 2
    assert pd.isna(por_mes.loc["2017-01", "variacao_mes_pct"])
    assert por_mes.loc["2017-02", "variacao_mes_pct"] == pytest.approx(-65.2)
    assert por_mes.loc["2017-03", "receita_acumulada"] == 360


def test_atraso_por_uf_compara_datas_sem_hora(conexao, consultas):
    resultado = executar(conexao, consultas["04_atraso_por_uf"]).set_index("uf")

    # o3 chegou às 10h do dia previsto: não conta como atraso.
    assert resultado.loc["SP", "pedidos_atrasados"] == 0
    assert resultado.loc["RJ", "pct_atrasados"] == pytest.approx(50.0)
    assert resultado.loc["RJ", "atraso_medio_dos_atrasados"] == pytest.approx(10.0)
    assert resultado.loc["AM", "posicao"] == 1
    assert resultado.loc["RJ", "dias_ate_entrega_media"] == pytest.approx(17.5)  # (10 + 25) / 2


def test_nota_vs_atraso_usa_a_avaliacao_mais_recente(conexao, consultas):
    resultado = executar(conexao, consultas["05_nota_vs_atraso"]).set_index("faixa")

    assert resultado.loc["No prazo ou antes", "pedidos"] == 2
    assert resultado.loc["No prazo ou antes", "nota_media"] == pytest.approx(4.5)
    assert resultado.loc["1 a 3 dias de atraso", "nota_media"] == pytest.approx(2.0)
    assert resultado.loc["8 a 14 dias de atraso", "nota_media"] == pytest.approx(1.0)  # não 4
    assert resultado.loc["Todos os atrasados", "pedidos"] == 2
    assert resultado.loc["Todos os atrasados", "pct_nota_1_ou_2"] == pytest.approx(100.0)
    assert "4 a 7 dias de atraso" not in resultado.index  # faixa sem pedidos não aparece


def test_clientes_recorrentes_agrupa_pelo_id_unico(conexao, consultas):
    resultado = executar(conexao, consultas["06_clientes_recorrentes"]).set_index(
        "pedidos_por_cliente"
    )

    assert resultado.loc["1", "clientes"] == 2  # u2 e u3; u4 só tem pedido cancelado
    assert resultado.loc["2", "clientes"] == 1  # u1, com c1 e c2
    assert resultado.loc["2", "valor_gasto"] == 290  # o1 (220) + o2 (70)
    assert resultado["pct_clientes"].sum() == pytest.approx(100.0)


def test_entrega_mesma_uf_classifica_pelo_vendedor(conexao, consultas):
    resultado = executar(conexao, consultas["14_entrega_mesma_uf"]).set_index("origem")

    assert resultado.loc["Mesma UF", "pedidos"] == 2  # o1 (RJ-RJ) e o3 (SP-SP)
    assert resultado.loc["Outra UF", "pedidos"] == 2  # o2 (SP->RJ) e o4 (SP->AM)
    assert resultado.loc["Mesma UF", "frete_medio"] == pytest.approx(12.5)  # (20 + 5) / 2
    assert resultado.loc["Outra UF", "pct_atrasados"] == pytest.approx(100.0)


def test_tipos_pagamento_traduz_e_ignora_cancelado(conexao, consultas):
    resultado = executar(conexao, consultas["12_tipos_pagamento"]).set_index("forma_pagamento")

    assert resultado.loc["Cartão de crédito", "valor_total"] == 255  # 220 + 35, sem o5
    assert resultado.loc["Cartão de crédito", "pct_pedidos"] == pytest.approx(50.0)
    assert resultado["pct_valor"].sum() == pytest.approx(100.0)


def test_ler_consulta_exige_pergunta_no_cabecalho(tmp_path):
    caminho = tmp_path / "99_sem_pergunta.sql"
    caminho.write_text("SELECT 1;\n", encoding="utf-8")

    with pytest.raises(ValueError):
        ler_consulta(caminho)


def test_tabela_markdown_formata_numeros_no_padrao_brasileiro():
    resultado = pd.DataFrame(
        {"uf": ["SP", "RJ"], "pedidos": [40494, 12350], "pct": [4.5, 12.1], "nota": [4.29, None]}
    )

    linhas = tabela_markdown(resultado).splitlines()

    assert linhas[1] == "| --- | ---: | ---: | ---: |"
    assert linhas[2] == "| SP | 40.494 | 4,5 | 4,29 |"
    assert linhas[3] == "| RJ | 12.350 | 12,1 |  |"
